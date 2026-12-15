from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_saglik_kontrolu():
    res = client.get("/")
    assert res.status_code == 200
    assert res.json()["durum"] == "calisiyor"


def test_izmir_10_paket_acik_ve_transfer():
    """5 Ocak kapanisinda Izmir PR-01 icin 10 paket acik ve Ankara'dan 240 TL transfer."""
    res = client.get(
        "/api/simulasyon",
        params={
            "kapanis_tarihi": "2025-01-05",
            "hedef_depo": "IZM",
            "sku": "PR-01",
            "guvenlik_stoku": 0,
        },
    )
    assert res.status_code == 200
    veri = res.json()
    assert veri["hesaplanan_acik"] == 10
    assert veri["onerilen_plan"]["tip"] == "TRANSFER"
    assert veri["onerilen_plan"]["kaynak_depo"] == "ANK"
    assert veri["onerilen_plan"]["karsilanan_paket"] == 10
    assert veri["onerilen_plan"]["toplam_maliyet_tl"] == 240
    assert veri["onerilen_plan"]["kaynak_sonrasi_yedek"] == 0


def test_guvenlik_stoku_duyarliligi():
    """Ankara icin 3 paket guvenlik stoku konuldugunda transfer 10'dan 7 pakete duser."""
    res = client.get(
        "/api/simulasyon",
        params={
            "kapanis_tarihi": "2025-01-05",
            "hedef_depo": "IZM",
            "sku": "PR-01",
            "guvenlik_stoku": 3,
        },
    )
    assert res.status_code == 200
    veri = res.json()
    assert veri["hesaplanan_acik"] == 10
    assert veri["onerilen_plan"]["karsilanan_paket"] == 7
    assert veri["onerilen_plan"]["kalan_acik"] == 3
    assert veri["onerilen_plan"]["toplam_maliyet_tl"] == 222
    assert veri["onerilen_plan"]["kaynak_sonrasi_yedek"] == 3


def test_yoldaki_teslimat_gereksiz_transferi_onler():
    """31 Mart Ankara PR-01'de ertesi sabah 12 paket gelecegi icin acik 0 cikar."""
    res = client.get(
        "/api/simulasyon",
        params={
            "kapanis_tarihi": "2025-03-31",
            "hedef_depo": "ANK",
            "sku": "PR-01",
        },
    )
    assert res.status_code == 200
    veri = res.json()
    assert veri["hedef_ozet"]["beklenen_tedarik"] == 12
    assert veri["hesaplanan_acik"] == 0
    assert veri["onerilen_plan"]["tip"] == "BEKLE"
    assert veri["onerilen_plan"]["toplam_maliyet_tl"] == 0


def test_14_gunluk_tahmin_ek_uyari_yakalar():
    """9 Subat Ankara PR-03 kesin sipariste 0, 14 gunluk tahminde 1 paket acik verir."""
    res = client.get(
        "/api/uyarilar",
        params={
            "kapanis_tarihi": "2025-02-09",
            "depo_kodu": "ANK",
            "sku": "PR-03",
            "tahmin_kullan": True,
            "sadece_aciklar": True,
        },
    )
    assert res.status_code == 200
    veri = res.json()
    assert veri["uyari_sayisi"] == 1
    kayit = veri["uyarilar"][0]
    assert kayit["kesin_acik"] == 0
    assert kayit["tahmini_acik"] == 1
    assert kayit["ortalama_14g_talep"] == 2.43
    assert kayit["tahmin_paket"] == 3


def test_gecersiz_tarih_400_doner():
    res = client.get("/api/stok", params={"tarih": "gecersiz-tarih"})
    assert res.status_code == 400