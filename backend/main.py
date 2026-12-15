from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from backend.db import engine
from backend.engine import (
    ertesi_gun_aciklari_hesapla,
    karar_simule_et,
    stok_durumu_getir,
)

app = FastAPI(
    title="SupplyChainOS Karar Destek API",
    version="0.1.0",
    description=(
        "Cok depolu dagitim agi icin stok izleme, erken stok uyarisi "
        "ve transfer / satin alma karar simulasyonu servisi."
    ),
)


@app.get("/", tags=["Sistem"])
def saglik_kontrolu():
    return {
        "servis": "SupplyChainOS",
        "durum": "calisiyor",
        "dokumantasyon": "/docs",
    }


@app.get("/api/stok", tags=["Stok"])
def stok_listele(
    tarih: str = Query(default="2025-01-05", description="Kapanis tarihi (YYYY-AA-GG)"),
    depo_kodu: Optional[str] = Query(default=None, description="IZM, IST-AVR, IST-ANA veya ANK"),
    sku: Optional[str] = Query(default=None, description="Urun kodu (ornek: PR-01)"),
):
    try:
        with engine.connect() as conn:
            veriler = stok_durumu_getir(conn, tarih=tarih, depo_kodu=depo_kodu, sku=sku)
        return {"tarih": tarih, "kayit_sayisi": len(veriler), "veriler": veriler}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Gecersiz tarih veya parametre: {exc}")


@app.get("/api/uyarilar", tags=["Erken Uyari"])
def uyarilari_getir(
    kapanis_tarihi: str = Query(default="2025-01-05", description="Incelenen gun kapanisi (YYYY-AA-GG)"),
    tahmin_kullan: bool = Query(default=False, description="True ise 14 gunluk ortalama tahmini eklenir"),
    sadece_aciklar: bool = Query(default=True, description="True ise sadece acik beklenen urunleri dondurur"),
    depo_kodu: Optional[str] = Query(default=None),
    sku: Optional[str] = Query(default=None),
):
    try:
        with engine.connect() as conn:
            sonuclar = ertesi_gun_aciklari_hesapla(
                conn, kapanis_tarihi=kapanis_tarihi, depo_kodu=depo_kodu, sku=sku
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Gecersiz tarih formati: {exc}")

    acik_alani = "tahmini_acik" if tahmin_kullan else "kesin_acik"
    if sadece_aciklar:
        sonuclar = [s for s in sonuclar if s[acik_alani] > 0]

    sonuclar.sort(key=lambda x: (-x[acik_alani], x["depo_kodu"], x["sku"]))

    return {
        "kapanis_tarihi": kapanis_tarihi,
        "yontem": "kesin_siparis + 14_gun_ortalama" if tahmin_kullan else "yalnizca_kesin_siparis",
        "uyari_sayisi": len(sonuclar),
        "uyarilar": sonuclar,
    }


@app.get("/api/simulasyon", tags=["Karar Simulasyonu"])
def simulasyon_calistir(
    kapanis_tarihi: str = Query(default="2025-01-05", description="Karar verilen gun kapanisi (YYYY-AA-GG)"),
    hedef_depo: str = Query(default="IZM", description="Acik yasanan depo kodu (IZM, IST-AVR, IST-ANA, ANK)"),
    sku: str = Query(default="PR-01", description="Urun kodu (ornek: PR-01)"),
    guvenlik_stoku: int = Query(default=0, ge=0, description="Kaynak depoda birakilacak minimum yedek paket"),
    tahmin_kullan: bool = Query(default=False, description="True ise 14 gunluk ortalama tahmini hesaba katilir"),
):
    try:
        with engine.connect() as conn:
            return karar_simule_et(
                conn,
                kapanis_tarihi=kapanis_tarihi,
                hedef_depo=hedef_depo,
                sku=sku,
                guvenlik_stoku=guvenlik_stoku,
                tahmin_kullan=tahmin_kullan,
            )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))