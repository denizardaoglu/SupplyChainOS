-- SupplyChainOS.sqlite3 üzerinde çalıştırılır. Yalnızca aşağıdaki tarihi değiştir.
-- Kesim anı bu günün kapanışı, hedef ertesi takvim gününün sevkiyatıdır.
WITH ayar(kapanis) AS (VALUES ('2025-02-09')),
gun AS (
    SELECT kapanis, date(kapanis, '+1 day') AS hedef FROM ayar
),
kesin_siparis AS (
    SELECT k.depo_kodu, l.sku, SUM(l.istenen_miktar) AS miktar
    FROM siparisler s
    JOIN kafeler k USING (kafe_id)
    JOIN siparis_kalemleri l USING (siparis_id)
    CROSS JOIN gun
    WHERE s.istenen_tarih = gun.hedef AND s.kayit_zamani < gun.hedef
    GROUP BY k.depo_kodu, l.sku
),
-- Kesim anına kadar bildirilen son varış tarihi ve o zamana kadar kabul edilen miktar.
acik_alim AS (
    SELECT a.depo_kodu, a.sku,
           COALESCE((
               SELECT u.yeni_beklenen_tarih FROM teslimat_guncellemeleri u
               WHERE u.alim_id = a.alim_id AND u.bildirim_tarihi <= gun.kapanis
               ORDER BY u.bildirim_tarihi DESC LIMIT 1
           ), a.ilk_beklenen_tarih) AS beklenen_tarih,
           a.miktar - COALESCE((
               SELECT SUM(m.miktar) FROM mal_kabul m
               WHERE m.alim_id = a.alim_id AND m.tarih <= gun.kapanis
           ), 0) AS kalan
    FROM satin_almalar a CROSS JOIN gun
    WHERE a.siparis_tarihi <= gun.kapanis
),
tedarik AS (
    SELECT depo_kodu, sku, SUM(kalan) AS miktar
    FROM acik_alim CROSS JOIN gun
    WHERE beklenen_tarih = gun.hedef AND kalan > 0
    GROUP BY depo_kodu, sku
),
transfer AS (
    SELECT t.hedef AS depo_kodu, t.sku, SUM(t.miktar) AS miktar
    FROM transferler t CROSS JOIN gun
    WHERE t.cikis_tarihi <= gun.kapanis AND t.beklenen_tarih = gun.hedef
      AND NOT EXISTS (
          SELECT 1 FROM transfer_kabulleri tk
          WHERE tk.transfer_id = t.transfer_id AND tk.giris_tarihi <= gun.kapanis
      )
    GROUP BY t.hedef, t.sku
),
ozet AS (
    SELECT gun.hedef AS sevk_gunu, g.depo_kodu, g.sku, g.kapanis_stoku,
           g.gun_sonu_bekleyen AS devreden_talep,
           COALESCE(k.miktar, 0) AS yeni_kesin_talep,
           COALESCE(a.miktar, 0) AS beklenen_tedarik,
           COALESCE(t.miktar, 0) AS beklenen_transfer
    FROM gunluk_veri g JOIN gun ON g.tarih = gun.kapanis
    LEFT JOIN kesin_siparis k USING (depo_kodu, sku)
    LEFT JOIN tedarik a USING (depo_kodu, sku)
    LEFT JOIN transfer t USING (depo_kodu, sku)
),
gecmis AS (
    SELECT g.depo_kodu, g.sku, COUNT(*) AS gecmis_gun,
           SUM(g.talep) AS toplam
    FROM gunluk_veri g CROSS JOIN gun
    WHERE g.tarih BETWEEN date(gun.kapanis, '-13 days') AND gun.kapanis
    GROUP BY g.depo_kodu, g.sku
),
tahmin AS (
    SELECT o.*, h.gecmis_gun,
           CASE WHEN h.gecmis_gun = 14 THEN ROUND(h.toplam / 14.0, 2) END AS ortalama_talep,
           -- Pozitif kesirli talebi tam pakete yukarı yuvarla.
           CASE WHEN h.gecmis_gun = 14 THEN (h.toplam + 13) / 14 END AS tahmin_paket
    FROM ozet o JOIN gecmis h USING (depo_kodu, sku)
),
plan AS (
    SELECT *, MAX(yeni_kesin_talep, COALESCE(tahmin_paket, 0)) AS planlanan_talep,
           kapanis_stoku + beklenen_tedarik + beklenen_transfer AS mevcut_ve_beklenen
    FROM tahmin
)
SELECT *,
       MAX(0, devreden_talep + yeni_kesin_talep - mevcut_ve_beklenen) AS kesin_acik,
       MAX(0, devreden_talep + planlanan_talep - mevcut_ve_beklenen) AS tahmini_acik
FROM plan
ORDER BY tahmini_acik DESC, depo_kodu, sku;
