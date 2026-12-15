import math
from datetime import date, timedelta
from typing import Optional
from sqlalchemy import text
from sqlalchemy.engine import Connection


def stok_durumu_getir(
    conn: Connection,
    tarih: str,
    depo_kodu: Optional[str] = None,
    sku: Optional[str] = None,
) -> list[dict]:
    """Belirli bir gun kapanisindaki depo stoklarini ve gunluk ozetleri getirir."""
    date.fromisoformat(tarih)  # Gecersiz tarih formatini yakala

    filtreler = ["g.tarih = :tarih"]
    params: dict = {"tarih": tarih}

    if depo_kodu:
        filtreler.append("g.depo_kodu = :depo_kodu")
        params["depo_kodu"] = depo_kodu
    if sku:
        filtreler.append("g.sku = :sku")
        params["sku"] = sku

    where_sql = " AND ".join(filtreler)
    sorgu = text(f"""
        SELECT g.tarih,
               g.depo_kodu,
               d.depo_adi,
               g.sku,
               u.urun_adi,
               g.acilis_stoku,
               g.tedarik_girisi,
               g.transfer_girisi,
               g.transfer_cikisi,
               g.talep,
               g.zamaninda_sevk,
               g.gecmis_siparise_sevk,
               g.gun_sonu_bekleyen,
               g.kapanis_stoku
        FROM gunluk_veri g
        JOIN depolar d ON d.depo_kodu = g.depo_kodu
        JOIN urunler u ON u.sku = g.sku
        WHERE {where_sql}
        ORDER BY g.depo_kodu, g.sku
    """)
    return [dict(row) for row in conn.execute(sorgu, params).mappings().all()]


def ertesi_gun_aciklari_hesapla(
    conn: Connection,
    kapanis_tarihi: str,
    depo_kodu: Optional[str] = None,
    sku: Optional[str] = None,
) -> list[dict]:
    """
    Kapanis gunu itibariyla yalnizca o ana kadar bilinen siparis, gecikme bildirimi,
    kismi mal kabul ve yoldaki transferlerle ertesi gunun stok acigini hesaplar.
    """
    kapanis_dt = date.fromisoformat(kapanis_tarihi)
    hedef_tarih = (kapanis_dt + timedelta(days=1)).isoformat()
    gecmis_baslangic = (kapanis_dt - timedelta(days=13)).isoformat()

    filtreler = ["g.tarih = :kapanis"]
    params: dict = {
        "kapanis": kapanis_tarihi,
        "hedef": hedef_tarih,
        "gecmis_baslangic": gecmis_baslangic,
    }
    if depo_kodu:
        filtreler.append("g.depo_kodu = :depo_kodu")
        params["depo_kodu"] = depo_kodu
    if sku:
        filtreler.append("g.sku = :sku")
        params["sku"] = sku

    where_sql = " AND ".join(filtreler)

    sorgu = text(f"""
        WITH kesin_siparis AS (
            SELECT k.depo_kodu, l.sku, SUM(l.istenen_miktar) AS miktar
            FROM siparisler s
            JOIN kafeler k ON k.kafe_id = s.kafe_id
            JOIN siparis_kalemleri l ON l.siparis_id = s.siparis_id
            WHERE s.istenen_tarih = :hedef
              AND s.kayit_zamani < :hedef
            GROUP BY k.depo_kodu, l.sku
        ),
        acik_alim AS (
            SELECT a.depo_kodu, a.sku,
                   COALESCE((
                       SELECT u.yeni_beklenen_tarih
                       FROM teslimat_guncellemeleri u
                       WHERE u.alim_id = a.alim_id
                         AND u.bildirim_tarihi <= :kapanis
                       ORDER BY u.bildirim_tarihi DESC
                       LIMIT 1
                   ), a.ilk_beklenen_tarih) AS beklenen_tarih,
                   a.miktar - COALESCE((
                       SELECT SUM(m.miktar)
                       FROM mal_kabul m
                       WHERE m.alim_id = a.alim_id
                         AND m.tarih <= :kapanis
                   ), 0) AS kalan
            FROM satin_almalar a
            WHERE a.siparis_tarihi <= :kapanis
        ),
        tedarik AS (
            SELECT depo_kodu, sku, SUM(kalan) AS miktar
            FROM acik_alim
            WHERE beklenen_tarih = :hedef AND kalan > 0
            GROUP BY depo_kodu, sku
        ),
        transfer AS (
            SELECT t.hedef AS depo_kodu, t.sku, SUM(t.miktar) AS miktar
            FROM transferler t
            WHERE t.cikis_tarihi <= :kapanis
              AND t.beklenen_tarih = :hedef
              AND NOT EXISTS (
                  SELECT 1 FROM transfer_kabulleri tk
                  WHERE tk.transfer_id = t.transfer_id
                    AND tk.giris_tarihi <= :kapanis
              )
            GROUP BY t.hedef, t.sku
        ),
        gecmis AS (
            SELECT g.depo_kodu, g.sku,
                   COUNT(*) AS gecmis_gun,
                   SUM(g.talep) AS toplam_talep
            FROM gunluk_veri g
            WHERE g.tarih BETWEEN :gecmis_baslangic AND :kapanis
            GROUP BY g.depo_kodu, g.sku
        )
        SELECT g.depo_kodu,
               g.sku,
               u.urun_adi,
               g.kapanis_stoku,
               g.gun_sonu_bekleyen AS devreden_talep,
               COALESCE(k.miktar, 0) AS yeni_kesin_talep,
               COALESCE(a.miktar, 0) AS beklenen_tedarik,
               COALESCE(t.miktar, 0) AS beklenen_transfer,
               COALESCE(h.gecmis_gun, 0) AS gecmis_gun,
               COALESCE(h.toplam_talep, 0) AS gecmis_toplam
        FROM gunluk_veri g
        JOIN urunler u ON u.sku = g.sku
        LEFT JOIN kesin_siparis k ON k.depo_kodu = g.depo_kodu AND k.sku = g.sku
        LEFT JOIN tedarik a ON a.depo_kodu = g.depo_kodu AND a.sku = g.sku
        LEFT JOIN transfer t ON t.depo_kodu = g.depo_kodu AND t.sku = g.sku
        LEFT JOIN gecmis h ON h.depo_kodu = g.depo_kodu AND h.sku = g.sku
        WHERE {where_sql}
        ORDER BY g.depo_kodu, g.sku
    """)

    rows = conn.execute(sorgu, params).mappings().all()
    sonuclar = []

    for r in rows:
        mevcut_ve_beklenen = (
            r["kapanis_stoku"] + r["beklenen_tedarik"] + r["beklenen_transfer"]
        )
        kesin_acik = max(
            0, r["devreden_talep"] + r["yeni_kesin_talep"] - mevcut_ve_beklenen
        )

        # 14 gunluk gecmis dolduysa yukari yuvarlanmis ortalama tahmini ekle
        if r["gecmis_gun"] == 14:
            ortalama = round(r["gecmis_toplam"] / 14.0, 2)
            tahmin_paket = math.ceil(r["gecmis_toplam"] / 14.0)
        else:
            ortalama = None
            tahmin_paket = 0

        # Kesin siparis ile tahminin buyuk olanini al (cift sayimi onler)
        planlanan_talep = max(r["yeni_kesin_talep"], tahmin_paket)
        tahmini_acik = max(
            0, r["devreden_talep"] + planlanan_talep - mevcut_ve_beklenen
        )

        sonuclar.append({
            "kapanis_tarihi": kapanis_tarihi,
            "sevk_gunu": hedef_tarih,
            "depo_kodu": r["depo_kodu"],
            "sku": r["sku"],
            "urun_adi": r["urun_adi"],
            "kapanis_stoku": r["kapanis_stoku"],
            "devreden_talep": r["devreden_talep"],
            "yeni_kesin_talep": r["yeni_kesin_talep"],
            "beklenen_tedarik": r["beklenen_tedarik"],
            "beklenen_transfer": r["beklenen_transfer"],
            "ortalama_14g_talep": ortalama,
            "tahmin_paket": tahmin_paket,
            "kesin_acik": kesin_acik,
            "tahmini_acik": tahmini_acik,
        })

    return sonuclar


def karar_simule_et(
    conn: Connection,
    kapanis_tarihi: str,
    hedef_depo: str,
    sku: str,
    guvenlik_stoku: int = 0,
    tahmin_kullan: bool = False,
) -> dict:
    """
    Bir depo-urun acigi icin 'Bekle', 'Depolar Arasi Transfer' ve 'Tedarikciden Satin Alma'
    seceneklerini zamaninda yetisme, maliyet ve kaynak depo guvenligi acisindan karsilastirir.
    """
    tum_depolar = ertesi_gun_aciklari_hesapla(conn, kapanis_tarihi, sku=sku)
    depo_haritasi = {d["depo_kodu"]: d for d in tum_depolar}

    if hedef_depo not in depo_haritasi:
        raise ValueError(
            f"Kayit bulunamadi: tarih={kapanis_tarihi}, depo={hedef_depo}, sku={sku}"
        )

    hedef = depo_haritasi[hedef_depo]
    acik = hedef["tahmini_acik"] if tahmin_kullan else hedef["kesin_acik"]

    kapanis_dt = date.fromisoformat(kapanis_tarihi)
    hedef_tarih = (kapanis_dt + timedelta(days=1)).isoformat()

    rotalar = conn.execute(
        text("""
            SELECT kaynak, hedef, sure_gun, sabit_tl, paket_basi_tl
            FROM rotalar
            WHERE hedef = :hedef_depo
            ORDER BY sure_gun, sabit_tl
        """),
        {"hedef_depo": hedef_depo},
    ).mappings().all()

    urun_tedarik = conn.execute(
        text("""
            SELECT u.sku, u.urun_adi, u.birim_fiyat_tl,
                   t.tedarikci_id, t.tur, t.normal_sure_gun, t.teslimat_ucreti_tl
            FROM urunler u
            JOIN tedarikciler t ON t.tedarikci_id = u.tedarikci_id
            WHERE u.sku = :sku
        """),
        {"sku": sku},
    ).mappings().first()

    # 1) Referans secenek: Ek islem yapmadan mevcut akisi bekle
    secenekler = [
        {
            "tip": "BEKLE",
            "aciklama": "Ek transfer veya acil alim yapma (mevcut akis)",
            "varis_tarihi": hedef_tarih,
            "zamaninda_yetisir": acik == 0,
            "karsilanan_paket": 0,
            "kalan_acik": acik,
            "toplam_maliyet_tl": 0,
            "uyari": None if acik == 0 else f"Hedefte {acik} paket acik kalir.",
        }
    ]

    if acik > 0:
        # 2) Depolar arasi transfer secenekleri
        for r in rotalar:
            kaynak = depo_haritasi[r["kaynak"]]
            kaynak_taahhut = kaynak["devreden_talep"] + (
                max(kaynak["yeni_kesin_talep"], kaynak["tahmin_paket"])
                if tahmin_kullan
                else kaynak["yeni_kesin_talep"]
            )
            aktarilabilir = max(
                0, kaynak["kapanis_stoku"] - kaynak_taahhut - guvenlik_stoku
            )
            gonderilecek = min(acik, aktarilabilir)
            varis_tarihi = (kapanis_dt + timedelta(days=r["sure_gun"])).isoformat()
            zamaninda = r["sure_gun"] <= 1
            maliyet = (
                r["sabit_tl"] + gonderilecek * r["paket_basi_tl"]
                if gonderilecek > 0
                else 0
            )
            kaynak_yedek = kaynak["kapanis_stoku"] - kaynak_taahhut - gonderilecek

            uyari = None
            if not zamaninda:
                uyari = f"Transfer suresi {r['sure_gun']} gun; {hedef_tarih} sevkiyatina yetismez."
            elif gonderilecek == 0:
                uyari = "Kaynak depoda guvenlik stoku sonrasi aktarilabilir fazlalik yok."
            elif kaynak_yedek == 0:
                uyari = f"{r['kaynak']} deposunda kendi siparisleri sonrasi 0 paket yedek kalir."

            secenekler.append({
                "tip": "TRANSFER",
                "kaynak_depo": r["kaynak"],
                "aciklama": f"{r['kaynak']} -> {hedef_depo} ({gonderilecek} paket transfer)",
                "sure_gun": r["sure_gun"],
                "varis_tarihi": varis_tarihi,
                "zamaninda_yetisir": zamaninda and gonderilecek > 0,
                "kaynak_fiziksel_stok": kaynak["kapanis_stoku"],
                "kaynak_kendi_taahhudu": kaynak_taahhut,
                "aktarilabilir_max": aktarilabilir,
                "karsilanan_paket": gonderilecek if zamaninda else 0,
                "kalan_acik": acik - (gonderilecek if zamaninda else 0),
                "kaynak_sonrasi_yedek": (
                    kaynak_yedek if gonderilecek > 0 else kaynak["kapanis_stoku"] - kaynak_taahhut
                ),
                "toplam_maliyet_tl": maliyet,
                "uyari": uyari,
            })

        # 3) Tedarikciden dogrudan satin alma secenegi
        ted_varis = (
            kapanis_dt + timedelta(days=urun_tedarik["normal_sure_gun"])
        ).isoformat()
        ted_maliyet = (
            urun_tedarik["teslimat_ucreti_tl"] + acik * urun_tedarik["birim_fiyat_tl"]
        )
        ted_yetisir = urun_tedarik["normal_sure_gun"] <= 1

        secenekler.append({
            "tip": "SATIN_ALMA",
            "tedarikci_id": urun_tedarik["tedarikci_id"],
            "aciklama": f"{urun_tedarik['tedarikci_id']} tedarikcisinden {acik} paket satin alma",
            "sure_gun": urun_tedarik["normal_sure_gun"],
            "varis_tarihi": ted_varis,
            "zamaninda_yetisir": ted_yetisir,
            "karsilanan_paket": acik if ted_yetisir else 0,
            "kalan_acik": 0 if ted_yetisir else acik,
            "toplam_maliyet_tl": ted_maliyet,
            "uyari": (
                None
                if ted_yetisir
                else f"Tedarik suresi {urun_tedarik['normal_sure_gun']} gun; {hedef_tarih} sevkiyatina yetismez."
            ),
        })

    # Karar kurali: Acik yoksa BEKLE; varsa once zamaninda en cok paketi karsilayan, sonra en ucuz plan
    if acik == 0:
        oneri = secenekler[0]
        gerekce = (
            f"{hedef_depo} deposunda {hedef_tarih} icin stok acigi yok "
            f"(mevcut stok + beklenen teslimat yeterli). Ek islem gerekmez."
        )
    else:
        uygunlar = [
            s for s in secenekler
            if s["tip"] != "BEKLE" and s["zamaninda_yetisir"] and s["karsilanan_paket"] > 0
        ]
        if uygunlar:
            oneri = sorted(
                uygunlar, key=lambda x: (-x["karsilanan_paket"], x["toplam_maliyet_tl"])
            )[0]
            gerekce = (
                f"{hedef_depo} icin {acik} paketlik acikta zamaninda yetisen en iyi secenek: "
                f"{oneri['aciklama']} (Maliyet: {oneri['toplam_maliyet_tl']} TL, "
                f"karsilanan: {oneri['karsilanan_paket']}/{acik} paket)."
            )
            if oneri.get("uyari"):
                gerekce += f" Not: {oneri['uyari']}"
        else:
            oneri = secenekler[0]
            gerekce = (
                f"{hedef_tarih} sevkiyatina zamaninda yetisen ek transfer veya tedarik secenegi "
                f"bulunamadi; acik takipte tutulmalidir."
            )

    return {
        "hedef_ozet": hedef,
        "hesaplanan_acik": acik,
        "guvenlik_stoku": guvenlik_stoku,
        "tahmin_kullanildi": tahmin_kullan,
        "onerilen_plan": oneri,
        "gerekce": gerekce,
        "tum_secenekler": secenekler,
    }