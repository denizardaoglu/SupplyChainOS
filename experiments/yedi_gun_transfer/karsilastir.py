"""Kullanım: python karsilastir.py SupplyChainOS.sqlite3 [cikti_klasoru]"""
import csv
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

db = sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True)
db.row_factory = sqlite3.Row
out = Path(sys.argv[2]) if len(sys.argv)>2 else Path(".")
out.mkdir(exist_ok=True, parents=True)
start = date(2025,10,31)
end = date(2025,12,31)
daily = {(r["tarih"],r["depo_kodu"],r["sku"]):r for r in db.execute("SELECT * FROM gunluk_veri")}
keys = sorted((w,p) for d,w,p in daily if d == start.isoformat())
routes = {(r["kaynak"],r["hedef"]):r for r in db.execute("SELECT * FROM rotalar")}
donors = {dst:src for (src,dst),r in routes.items() if r["sure_gun"]==1}
assert len(donors)==4 and sum(r["sure_gun"]==1 for r in routes.values())==4
known = {(r[0],r[1],r[2]):r[3] for r in db.execute("""
SELECT s.istenen_tarih,k.depo_kodu,l.sku,SUM(l.istenen_miktar) FROM siparisler s
JOIN kafeler k USING(kafe_id) JOIN siparis_kalemleri l USING(siparis_id)
WHERE s.kayit_zamani < s.istenen_tarih GROUP BY 1,2,3""")}
orders = list(db.execute("SELECT * FROM satin_almalar"))
notices = defaultdict(list)
accepts = defaultdict(list)
for r in db.execute("SELECT * FROM teslimat_guncellemeleri ORDER BY bildirim_tarihi"):
    notices[r["alim_id"]].append((r["bildirim_tarihi"],r["yeni_beklenen_tarih"]))
for r in db.execute("SELECT * FROM mal_kabul"):
    accepts[r["alim_id"]].append((r["tarih"],r["miktar"]))
# Yalnızca kapanışa kadar alınmış siparişleri ileri günler için biriktir.
known_at = Counter()
for row in db.execute("""
    SELECT substr(s.kayit_zamani,1,10) AS kayit, s.istenen_tarih AS teslim,
           k.depo_kodu AS depo, l.sku AS sku, SUM(l.istenen_miktar) AS miktar
    FROM siparisler s JOIN kafeler k USING(kafe_id) JOIN siparis_kalemleri l USING(siparis_id)
    GROUP BY 1,2,3,4"""):
    delivery = date.fromisoformat(row["teslim"])
    for steps in range(1,8):
        cutoff = (delivery-timedelta(days=steps)).isoformat()
        if row["kayit"] <= cutoff:
            known_at[cutoff,row["teslim"],row["depo"],row["sku"]] += row["miktar"]

expected = Counter()
for offset in range((end-start).days):
    cut = (start+timedelta(days=offset)).isoformat()
    horizon_end = (start+timedelta(days=offset+7)).isoformat()
    for po in orders:
        if po["siparis_tarihi"]>cut:
            continue
        eta=po["ilk_beklenen_tarih"]
        for notice,new_eta in notices[po["alim_id"]]:
            if notice<=cut:
                eta=new_eta
        if cut < eta <= horizon_end:
            remaining=po["miktar"]-sum(q for d,q in accepts[po["alim_id"]] if d<=cut)
            expected[cut,eta,po["depo_kodu"],po["sku"]]+=remaining
regular = defaultdict(list)
initial_transit = Counter()
for r in db.execute("SELECT * FROM transferler ORDER BY transfer_id"):
    if r["cikis_tarihi"]<=start.isoformat()<r["beklenen_tarih"]:
        initial_transit[r["beklenen_tarih"],r["hedef"],r["sku"]]+=r["miktar"]
    if r["cikis_tarihi"]>start.isoformat():
        regular[r["cikis_tarihi"]].append(r)

def projected_backlog(day, warehouse, sku, starting_balance, mean, pipeline):
    # Negatif net bakiye ertesi güne devreden karşılanmamış miktardır.
    cutoff = day.isoformat()
    balance = starting_balance
    package_days = 0
    for step in range(1,8):
        target = (day+timedelta(days=step)).isoformat()
        balance += expected[cutoff,target,warehouse,sku] + pipeline[target,warehouse,sku]
        balance -= max(known_at[cutoff,target,warehouse,sku],mean)
        package_days += max(-balance,0)
    return package_days

def replay(mode):
    extra = mode != "referans"
    stock={k:daily[(start.isoformat(),*k)]["kapanis_stoku"] for k in keys}
    backlog={k:daily[(start.isoformat(),*k)]["gun_sonu_bekleyen"] for k in keys}
    pipeline=initial_transit.copy()
    result=[]
    for offset in range((end-start).days+1):
        day=start+timedelta(days=offset)
        d=day.isoformat()
        t=(day+timedelta(days=1)).isoformat()
        dispatched=Counter()
        metrics=Counter()
        if offset:
            for w,p in keys:
                k=(w,p)
                obs=daily[d,w,p]
                stock[k]+=obs["tedarik_girisi"]+pipeline[d,w,p]
                late=min(stock[k],backlog[k])
                backlog[k]-=late
                stock[k]-=late
                served=min(stock[k],obs["talep"])
                stock[k]-=served
                backlog[k]+=obs["talep"]-served
                metrics["talep"]+=obs["talep"]
                metrics["zamaninda_sevk"]+=served
                metrics["acik_paket_gun"]+=backlog[k]
                metrics["acik_urun_depo_gun"]+=int(backlog[k]>0)
                if not extra:
                    assert served==obs["zamaninda_sevk"] and backlog[k]==obs["gun_sonu_bekleyen"]
            for r in regular[d]:
                src,dst,p=r["kaynak"],r["hedef"],r["sku"]
                q=min(stock[src,p],r["miktar"])
                metrics["gerceklesmeyen_normal_transfer_paketi"]+=r["miktar"]-q
                stock[src,p]-=q
                dispatched[src,dst]+=q
                pipeline[r["beklenen_tarih"],dst,p]+=q
            if not extra:
                assert all(stock[k]==daily[(d,*k)]["kapanis_stoku"] for k in keys)
        if extra and day<end:
            # Rota kararları aynı kapanış fotoğrafıyla alınır.
            plans=[]
            means={}
            for w,p in keys:
                total=sum(daily[(day-timedelta(days=i)).isoformat(),w,p]["talep"] for i in range(14))
                means[w,p]=(total+13)//14
            for w,p in keys:
                available=stock[w,p]+expected[d,t,w,p]+pipeline[t,w,p]
                firm=backlog[w,p]+known.get((t,w,p),0)
                predicted=backlog[w,p]+max(known.get((t,w,p),0),means[w,p])
                if firm>available or predicted<=available:
                    continue
                src=donors[w]
                reserve=backlog[src,p]+max(known.get((t,src,p),0),means[src,p])
                q=min(predicted-available,max(0,stock[src,p]-reserve))
                if q and mode == "yedi_gun":
                    # Bir günlük rotada alıcıya ek paket ilk sabah ulaşır.
                    def waiting(warehouse, delta):
                        net = stock[warehouse,p] - backlog[warehouse,p] + delta
                        return projected_backlog(day,warehouse,p,net,means[warehouse,p],pipeline)
                    if waiting(src,-q) > waiting(src,0) or waiting(w,q) >= waiting(w,0):
                        continue
                if q:
                    plans.append((src,w,p,q))
            for src,dst,p,q in plans:
                assert stock[src,p]>=q
                stock[src,p]-=q
                pipeline[t,dst,p]+=q
                dispatched[src,dst]+=q
                metrics["ek_transfer_paketi"]+=q
        # Başlangıç gününde normal transferler zaten stokta işlenmiştir.
        # Birleştirilmiş navlun hesabında bu sevkiyatların sabit maliyeti her iki kola eklenir.
        if not offset:
            for r in db.execute("SELECT * FROM transferler WHERE cikis_tarihi=?",(d,)):
                dispatched[r["kaynak"],r["hedef"]]+=r["miktar"]
        metrics["tasima_tl"]=sum(routes[route]["sabit_tl"]+q*routes[route]["paket_basi_tl"] for route,q in dispatched.items() if q)
        metrics["gun_sonu_acik"]=sum(backlog.values())
        result.append((d,metrics))
    return result

columns=["talep","zamaninda_sevk","acik_paket_gun","acik_urun_depo_gun","ek_transfer_paketi","gerceklesmeyen_normal_transfer_paketi","tasima_tl","gun_sonu_acik"]
with (out/"gunluk_sonuclar.csv").open("w",encoding="utf-8-sig",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["tarih","politika",*columns])
    for mode in ("referans","ek_transfer","yedi_gun"):
        rows=replay(mode)
        counts=Counter()
        for d,m in rows:
            writer.writerow([d,mode,*[m[col] for col in columns]])
            counts.update(m)
        print(mode, {c:counts[c] for c in columns[:-1]}, "son_gun_acik",rows[-1][1]["gun_sonu_acik"])
