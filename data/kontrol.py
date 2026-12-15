"""Kullanım: python kontrol.py [SupplyChainOS.sqlite3]"""
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

path = Path(sys.argv[1] if len(sys.argv)>1 else "SupplyChainOS.sqlite3")
db = sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)
assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
assert not db.execute("PRAGMA foreign_key_check").fetchall()
totals = defaultdict(Counter)
for line,date,warehouse,sku,quantity,created in db.execute("""
 SELECT l.kalem_id,s.istenen_tarih,k.depo_kodu,l.sku,l.istenen_miktar,s.kayit_zamani
 FROM siparis_kalemleri l JOIN siparisler s USING(siparis_id) JOIN kafeler k USING(kafe_id)
"""):
    assert created[:10]<=date
    totals["talep"][date,warehouse,sku] += quantity
for due,shipped,w,p,q in db.execute("""
 SELECT s.istenen_tarih,v.sevk_tarihi,k.depo_kodu,l.sku,v.miktar
 FROM sevkiyatlar v JOIN siparis_kalemleri l USING(kalem_id)
 JOIN siparisler s USING(siparis_id) JOIN kafeler k USING(kafe_id)"""):
    assert shipped>=due
    totals["zamaninda_sevk" if due==shipped else "gecmis_siparise_sevk"][shipped,w,p] += q
for date,w,p,q in db.execute("""SELECT m.tarih,a.depo_kodu,a.sku,m.miktar FROM mal_kabul m JOIN satin_almalar a USING(alim_id)"""):
    totals["tedarik_girisi"][date,w,p] += q
for date,eta,received,src,dst,p,q in db.execute("""SELECT t.cikis_tarihi,t.beklenen_tarih,k.giris_tarihi,t.kaynak,t.hedef,t.sku,t.miktar
FROM transferler t LEFT JOIN transfer_kabulleri k USING(transfer_id)"""):
    assert src!=dst and eta>date
    totals["transfer_cikisi"][date,src,p] += q
    if received:
        assert received==eta
        totals["transfer_girisi"][received,dst,p] += q
stock, backlog = {}, Counter()
db.row_factory = sqlite3.Row
for r in db.execute("SELECT * FROM gunluk_veri ORDER BY tarih,depo_kodu,sku"):
    date,w,p = r["tarih"],r["depo_kodu"],r["sku"]
    for field,values in totals.items():
        assert r[field]==values[date,w,p], (field,date,w,p)
    if (w,p) in stock:
        assert r["acilis_stoku"]==stock[w,p]
    stock[w,p] = r["acilis_stoku"]+r["transfer_girisi"]+r["tedarik_girisi"]-r["transfer_cikisi"]-r["zamaninda_sevk"]-r["gecmis_siparise_sevk"]
    backlog[w,p] += r["talep"]-r["zamaninda_sevk"]-r["gecmis_siparise_sevk"]
    assert stock[w,p]==r["kapanis_stoku"]>=0 and backlog[w,p]==r["gun_sonu_bekleyen"]>=0
assert db.execute("SELECT COUNT(*) FROM gunluk_veri").fetchone()[0]==365*4*24
assert not db.execute("""SELECT l.kalem_id FROM siparis_kalemleri l JOIN sevkiyatlar v USING(kalem_id)
GROUP BY l.kalem_id HAVING SUM(v.miktar)>l.istenen_miktar""").fetchall()
assert not db.execute("""SELECT a.alim_id FROM satin_almalar a JOIN mal_kabul m USING(alim_id)
GROUP BY a.alim_id HAVING SUM(m.miktar)>a.miktar""").fetchall()
print("OK: 35.040 günlük satır, sipariş ve sevk miktarları, transfer ve satın alma girişleri, stok ve açık sipariş dengeleri.")
