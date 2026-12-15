"""SupplyChainOS eğitim verisi. Python 3.10+; yalnızca standart kütüphane."""
import csv
import math
import random
import sqlite3
import sys
from collections import defaultdict, deque
from datetime import date, timedelta
from pathlib import Path

YEAR = 2025
START = date(YEAR, 1, 1)
DAYS = (date(YEAR + 1, 1, 1) - START).days
SEED = 2209
demand_rng = random.Random(SEED)
supply_rng = random.Random(SEED + 1)
out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("uretilen_veri")
out.mkdir(parents=True, exist_ok=True)
db_path = out / "SupplyChainOS.sqlite3"
if db_path.exists():
    sys.exit("Çıktı veritabanı zaten var. Yeni bir klasör seçin.")
db = sqlite3.connect(db_path)
db.execute("PRAGMA foreign_keys=ON")
db.executescript("""
CREATE TABLE depolar(depo_kodu TEXT PRIMARY KEY, depo_adi TEXT NOT NULL, sehir TEXT NOT NULL);
CREATE TABLE kafeler(kafe_id INTEGER PRIMARY KEY, kafe_adi TEXT, depo_kodu TEXT REFERENCES depolar, profil TEXT);
CREATE TABLE tedarikciler(tedarikci_id TEXT PRIMARY KEY, tur TEXT, normal_sure_gun INTEGER, teslimat_ucreti_tl INTEGER);
CREATE TABLE urunler(sku TEXT PRIMARY KEY, urun_adi TEXT, birim TEXT, paket_icerigi TEXT, tedarikci_id TEXT REFERENCES tedarikciler, birim_fiyat_tl INTEGER);
CREATE TABLE muadiller(istenen_sku TEXT REFERENCES urunler, alternatif_sku TEXT REFERENCES urunler, PRIMARY KEY(istenen_sku,alternatif_sku));
CREATE TABLE rotalar(kaynak TEXT REFERENCES depolar, hedef TEXT REFERENCES depolar, sure_gun INTEGER, sabit_tl INTEGER, paket_basi_tl INTEGER, PRIMARY KEY(kaynak,hedef));
CREATE TABLE siparisler(siparis_id INTEGER PRIMARY KEY, kafe_id INTEGER REFERENCES kafeler, kayit_zamani TEXT, istenen_tarih TEXT);
CREATE TABLE siparis_kalemleri(kalem_id INTEGER PRIMARY KEY, siparis_id INTEGER REFERENCES siparisler, sku TEXT REFERENCES urunler, istenen_miktar INTEGER CHECK(istenen_miktar>0), UNIQUE(siparis_id,sku));
CREATE TABLE satin_almalar(alim_id INTEGER PRIMARY KEY, depo_kodu TEXT REFERENCES depolar, sku TEXT REFERENCES urunler, siparis_tarihi TEXT, ilk_beklenen_tarih TEXT, miktar INTEGER CHECK(miktar>0));
CREATE TABLE teslimat_guncellemeleri(alim_id INTEGER REFERENCES satin_almalar, bildirim_tarihi TEXT, yeni_beklenen_tarih TEXT, PRIMARY KEY(alim_id,bildirim_tarihi));
CREATE TABLE mal_kabul(kabul_id INTEGER PRIMARY KEY, alim_id INTEGER REFERENCES satin_almalar, tarih TEXT, miktar INTEGER CHECK(miktar>0));
CREATE TABLE transferler(transfer_id INTEGER PRIMARY KEY, kaynak TEXT, hedef TEXT, sku TEXT REFERENCES urunler, cikis_tarihi TEXT, beklenen_tarih TEXT, miktar INTEGER CHECK(miktar>0), maliyet_tl INTEGER, FOREIGN KEY(kaynak,hedef) REFERENCES rotalar);
CREATE TABLE transfer_kabulleri(transfer_id INTEGER PRIMARY KEY REFERENCES transferler, giris_tarihi TEXT);
CREATE TABLE sevkiyatlar(sevk_id INTEGER PRIMARY KEY, kalem_id INTEGER REFERENCES siparis_kalemleri, sevk_tarihi TEXT, miktar INTEGER CHECK(miktar>0));
CREATE TABLE gunluk_veri(tarih TEXT, depo_kodu TEXT REFERENCES depolar, sku TEXT REFERENCES urunler, donem TEXT, acilis_stoku INTEGER, tedarik_girisi INTEGER, transfer_girisi INTEGER, transfer_cikisi INTEGER, talep INTEGER, zamaninda_sevk INTEGER, gecmis_siparise_sevk INTEGER, gun_sonu_bekleyen INTEGER, kapanis_stoku INTEGER CHECK(kapanis_stoku>=0), PRIMARY KEY(tarih,depo_kodu,sku));
""")
def iso(day):
    return (START + timedelta(days=day)).isoformat()

def insert(table, *values):
    placeholders = ",".join("?" for _ in values)
    db.execute(f"INSERT INTO {table} VALUES ({placeholders})", values)

warehouses = ["IZM", "IST-AVR", "IST-ANA", "ANK"]
for w, name, city in zip(warehouses, ["İzmir", "İstanbul Avrupa", "İstanbul Anadolu", "Ankara"], ["İzmir","İstanbul","İstanbul","Ankara"]):
    insert("depolar", w, name + " Deposu", city)
for row in [("T1","Premium kahve",6,60),("T2","Standart kahve",2,70),("T3","Ambalaj ve sarf",3,50)]:
    insert("tedarikciler", *row)
coffees = ["Filtre kahve","Espresso harmanı","Kolombiya çekirdeği","Brezilya çekirdeği","Kafeinsiz çekirdek","Soğuk demleme harmanı"]
packaging = ["Karton bardak 8 oz","Karton bardak 12 oz","Karton bardak 16 oz","Kapak 8 oz","Kapak 12 oz","Kapak 16 oz","Peçete","Bardak kılıfı","Tahta karıştırıcı","Kahve filtresi","Taşıma çantası","Bardak taşıyıcı"]
skus = []
lead = {}
for index in range(24):
    group = index // 6
    prefix, supplier, days = ("PR","T1",6) if group == 0 else ("ST","T2",2) if group == 1 else ("AM","T3",3)
    n = index % 6 if index < 12 else index - 12
    sku = f"{prefix}-{n+1:02d}"
    skus.append(sku)
    name = (("Premium " if group == 0 else "Standart ") + coffees[n]) if index < 12 else packaging[n]
    price = (120 if group == 0 else 95) + n * 7 if index < 12 else 28 + n * 3
    insert("urunler",sku,name,"paket","1 kg" if index < 12 else "50 adet",supplier,price)
    lead[sku] = days
for i in range(6):
    insert("muadiller",skus[i],skus[6+i])
route = {}
for source in warehouses:
    for dest in warehouses:
        if source == dest:
            continue
        if source.startswith("IST") and dest.startswith("IST"):
            data = (1,90,4)
        elif {source,dest} == {"ANK","IZM"}:
            data = (1,180,6)
        else:
            data = (2,130,8)
        route[source,dest] = data
        insert("rotalar",source,dest,*data)

due = defaultdict(list)
order_no = line_no = 0
profiles = ["Hafta içi düzenli", "İki haftalık toplu", "Hafta sonu ağırlıklı", "Sık küçük sepet"]
for wi,w in enumerate(warehouses):
    for ci,profile in enumerate(profiles):
        cafe = 4*wi + ci+1
        insert("kafeler",cafe,f"{w} Kafe {ci+1}",w,profile)
        favorite = demand_rng.sample(skus[:12],5) + demand_rng.sample(skus[12:],5)
        for day in range(DAYS):
            dt = START + timedelta(days=day)
            wd = dt.weekday()
            probability = [0.84 if wd in (0,2,4) else 0.12,
                           0.94 if wd==0 and (day//7)%2==0 else 0.05,
                           0.85 if wd in (3,4,5,6) else 0.17,
                           0.70 if wd < 6 else 0.36][ci]
            if demand_rng.random() >= probability:
                continue
            order_no += 1
            advance = demand_rng.choices([0,1,2,3],weights=[1,4,3,2])[0]
            hour = 8 if advance==0 else demand_rng.randint(8,18)
            created = f"{iso(day-advance)} {hour:02d}:{demand_rng.randrange(60):02d}"
            insert("siparisler",order_no,cafe,created,iso(day))
            size = demand_rng.randint(6,10)
            factors = [(3.5 if p in favorite else 1) * (1.35 if p in ("ST-06","PR-06") and dt.month in (6,7,8) else 1) for p in skus]
            chosen = sorted(zip(skus,factors),key=lambda x: demand_rng.random() ** (1/x[1]),reverse=True)[:size]
            for sku,_ in chosen:
                line_no += 1
                quantity = demand_rng.randint(2,6) * (2 if ci==1 else 1)
                if sku in ("PR-06","ST-06") and dt.month in (6,7,8):
                    quantity += 3
                insert("siparis_kalemleri",line_no,order_no,sku,quantity)
                due[day,w,sku].append((line_no,quantity))

keys = [(w,p) for w in warehouses for p in skus]
stock = {(w,p): supply_rng.randint(8,30) for w,p in keys}
for w,qty in zip(warehouses,[28,24,20,24]):
    stock[w,skus[0]] = qty
history = {k:deque(maxlen=14) for k in keys}
queues = {k:deque() for k in keys}
backlog = defaultdict(int)
pipeline = defaultdict(int)
arrivals = defaultdict(list)
transit = defaultdict(list)
purchase_no = receipt_no = shipment_no = transfer_no = 0

def buy(day,w,p,qty):
    global purchase_no
    purchase_no += 1
    eta = day + lead[p]
    insert("satin_almalar",purchase_no,w,p,iso(day),iso(eta),qty)
    extra = supply_rng.choices([0,1,2,3],weights=[82,7,8,3])[0]
    notice = eta-1
    if extra and notice < DAYS:
        insert("teslimat_guncellemeleri",purchase_no,iso(notice),iso(eta+extra))
    actual = eta + extra
    first = qty if supply_rng.random() > 0.15 else max(1,qty*3//4)
    arrivals[actual].append((purchase_no,w,p,first))
    if first < qty:
        arrivals[actual+2].append((purchase_no,w,p,qty-first))
    pipeline[w,p] += qty

buy(-3,"IST-AVR",skus[0],18)
for day in range(DAYS):
    opening = stock.copy()
    received, tin, tout, ontime, late = (defaultdict(int) for _ in range(5))
    for po,w,p,qty in arrivals[day]:
        receipt_no += 1
        insert("mal_kabul",receipt_no,po,iso(day),qty)
        received[w,p] += qty
        stock[w,p] += qty
        pipeline[w,p] -= qty
    for tid,w,p,qty in transit[day]:
        insert("transfer_kabulleri",tid,iso(day))
        tin[w,p] += qty
        stock[w,p] += qty
        pipeline[w,p] -= qty
    for w,p in keys:
        k = (w,p)
        demand = sum(q for _,q in due[day,w,p])
        history[k].append(demand)
        backlog[k] += demand
        for lid,qty in due[day,w,p]:
            queues[k].append((day,lid,qty))
        while queues[k] and stock[k]:
            due_day,lid,qty = queues[k].popleft()
            take = min(stock[k],qty)
            shipment_no += 1
            insert("sevkiyatlar",shipment_no,lid,iso(day),take)
            stock[k] -= take
            backlog[k] -= take
            counter = ontime if due_day==day else late
            counter[k] += take
            if take < qty:
                queues[k].appendleft((due_day,lid,qty-take))
    # Gün sonu politika örneği: donörün kendi talebine pay bırak; eksikse satın al.
    for w,p in keys:
        k = (w,p)
        avg = max(1, sum(history[k])/len(history[k]))
        if backlog[k] > pipeline[k]:
            for src in sorted((s for s in warehouses if s!=w),key=lambda s:route[s,w]):
                donor = (src,p)
                reserve = math.ceil(max(1,sum(history[donor])/len(history[donor]))*(lead[p]+1))
                qty = min(backlog[k]-pipeline[k],stock[donor]-reserve)
                if qty <= 0:
                    continue
                transfer_no += 1
                duration,fee,variable = route[src,w]
                insert("transferler",transfer_no,src,w,p,iso(day),iso(day+duration),qty,fee+qty*variable)
                transit[day+duration].append((transfer_no,w,p,qty))
                tout[donor] += qty
                stock[donor] -= qty
                pipeline[k] += qty
                if pipeline[k] >= backlog[k]:
                    break
        position = stock[k] + pipeline[k] - backlog[k]
        if position <= math.ceil(avg*lead[p]):
            buy(day,w,p,max(1, math.ceil(avg*(lead[p]+5))-position))
    month = (START+timedelta(days=day)).month
    split = "egitim" if month<=8 else "dogrulama" if month<=10 else "test"
    for w,p in keys:
        k = (w,p)
        assert stock[k]==opening[k]+received[k]+tin[k]-tout[k]-ontime[k]-late[k]
        insert("gunluk_veri",iso(day),w,p,split,opening[k],received[k],tin[k],tout[k],history[k][-1],ontime[k],late[k],backlog[k],stock[k])
db.execute("CREATE INDEX siparis_tarihi ON siparisler(istenen_tarih,kafe_id)")
db.execute("CREATE INDEX sevk_kalemi ON sevkiyatlar(kalem_id)")
db.commit()
assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
assert not db.execute("PRAGMA foreign_key_check").fetchall()
folder = out / "csv"
folder.mkdir(exist_ok=True)
for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    query = db.execute(f'SELECT * FROM {table} ORDER BY rowid')
    with (folder / f"{table}.csv").open("w", encoding="utf-8-sig",newline="") as f:
        writer = csv.writer(f)
        writer.writerow([col[0] for col in query.description])
        writer.writerows(query)
db.close()
