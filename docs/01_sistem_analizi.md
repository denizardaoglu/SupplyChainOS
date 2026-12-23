# 1. Sistem Analizi ve Gereksinimler

## 1.1 İş Problemi ve Alan Kurgusu
SupplyChainOS, 4 bölgesel depo (**İzmir**, **İstanbul Avrupa**, **İstanbul Anadolu**, **Ankara**), 16 kafe (her depoda 4 farklı sipariş profili), 3 tedarikçi ve 24 üründen (6 Premium kahve, 6 Standart kahve, 12 Ambalaj/Sarf) oluşan kurgusal bir kahve dağıtım şirketinin envanter ve karar destek sistemidir.

- **Tedarikçi yapısı:**
  - `T1` (Premium kahve): 6 gün teslim süresi, 60 TL sabit teslimat ücreti, 120–155 TL/paket.
  - `T2` (Standart kahve): 2 gün hızlı teslim süresi, 70 TL sabit teslimat ücreti, 95–130 TL/paket.
  - `T3` (Ambalaj ve sarf): 3 gün teslim süresi, 50 TL sabit teslimat ücreti, 28–61 TL/paket.
- **Talep dinamikleri:** Hafta içi (özellikle Pazartesi ve Cuma) talep yükselir, günlerin yaklaşık yarısında sıfır talep görülür (aralıklı talep) ve yaz aylarında (Haziran–Ağustos) soğuk demleme ürünlerinde mevsimsel artış yaşanır.
- **Temel karar ikilemi:** Bir depoda stok açığı oluştuğunda veya öngörüldüğünde; başka bir depodan transfer mi yapılmalı, tedarikçiden yeni satın alma mı geçilmeli, yoksa mevcut teslimat mı beklenmeli?

## 1.2 Sistem Kapsamı ve Temel Tasarım İlkeleri
SupplyChainOS, operasyonel stok yönetimi ile talep tahminini tek bir çatı altında toplayan sade ve tutarlı bir mimari üzerine kuruludur:

- **Rol ve Depo Bazlı Yetkilendirme:** Kullanıcılar `KULLANICI.rol` alanında tanımlanan dört rolden (Satış, Depo, Satın Alma, Yönetici) birine atanır ve işlemlerini kendi rolleri ile sorumlu oldukları depo kapsamında gerçekleştirir.
- **Muadil Ürün ve Sansürsüz Talep Kaydı:** Muadil ürün ilişkisi `URUN.muadil_urun_id` alanında, müşterinin muadil tercihi ise sipariş kalemindeki `muadil_kabul` (Evet/Hayır) alanında tutulur. Muadil ürün sevk edilse dahi talep geçmişi müşterinin başlangıçta istediği orijinal ürün üzerinden kaydedilir.
- **Otomatik Transfer Limitleri:** Depolar arası otomatik transfer kuralları ile rota bazlı miktar ve maliyet eşikleri doğrudan `TRANSFER_ROTASI` tablosu üzerinde yönetilir.
- **Tam Sevkiyat ve Stok Korunumu:** Uygulama içi sevkiyat ve mal kabul süreçleri tam teslimat esasına göre işlenir. Tüm sipariş, transfer ve teslimat adımlarında fiziksel, ayrılmış ve yoldaki stok toplamının korunumu temel tutarlılık kuralı olarak uygulanır.

## 1.3 Fonksiyonel Gereksinimler (FR)
- **FR-01 (Sipariş Kaydı):** Satış sorumlusu kafe adına sipariş oluşturur; sistem adrese göre sorumlu depoyu atar.
- **FR-02 (Stok Ayırma ve Açık Tespiti):** Mevcut kullanılabilir stok siparişe ayrılır; yetersiz miktar stok açığı olarak işaretlenir.
- **FR-03 (Çözüm Simülasyonu):** Sistem transfer, satın alma ve mevcut akışı bekleme seçeneklerini önce zamanında karşılama, ardından toplam maliyet ve kaynak depo güvenliği kriterleriyle karşılaştırır.
- **FR-04 (Erken Stok Uyarısı):** Günlük talep tahmini, kesin siparişler ve yoldaki teslimatlar üzerinden `max(tahmin, kesin_sipariş)` kuralıyla olası açıkları önceden bildirir.
- **FR-05 (Otomatik / Onaylı Karar Akışı):** Bir transfer yalnızca şu koşulların tümü sağlanırsa otomatik başlatılır: (1) açık kesin siparişten kaynaklanır, (2) transfer ihtiyaç tarihine yetişir, (3) rotanın miktar ve maliyet limitleri aşılmaz, (4) kaynak depoda taahhütler ve güvenlik stoku korunur. Tahmine dayalı açıklar ve diğer tüm planlar, "mevcut akışı bekle" seçeneğiyle birlikte gerekçeli olarak karar vericiye sunulur.
- **FR-06 (Tedarik ve Transfer Takibi):** Onaylanan plan adımları satın alma emri veya transfer emrine dönüşür; gönderim ve teslim alma ile stok güncellenir.
- **FR-07 (Sansürsüz Talep Tahmini):** Tahmin modelleri fiilî sevkiyatı değil, müşterilerin talep ettiği gerçek miktarı öğrenir.
- **FR-08 (Parametre Yönetimi):** Tedarikçi fiyatları, teslim süreleri, rota maliyetleri ve güvenlik stoku limitleri güncellenebilir.
- **FR-09 (Sevkiyat ve İptal):** Sevkiyatta stok düşer; iptal edilen siparişlerde ayrılmış stok serbest bırakılır.
- **FR-10 (Muadil Onayı):** Müşterinin standart kahve muadilini kabul etmesi durumunda stok ayırma ve simülasyon güncellenir.

## 1.4 Fonksiyonel Olmayan Gereksinimler (NFR)
- **NFR-01 (Eşzamanlılık ve Stok Tutarlılığı):** Eşzamanlı sipariş ve stok hareketlerinde aynı stok iki kez ayrılamaz; kritik stok güncellemeleri atomik veri tabanı işlemleri (transaction) içinde yürütülür.
- **NFR-02 (Yetkilendirme):** Kullanıcılar yalnızca kendi rollerinin ve atandıkları deponun işlemlerini yapabilir.
- **NFR-03 (İzlenebilirlik):** Tüm stok hareketleri ve simülasyon kararları değiştirilemez zaman damgalı kayıtlarla saklanır.
- **NFR-04 (Tekrarlanabilirlik / Idempotency):** Aynı uyarı veya tahminin gün içinde tekrar çalışması mükerrer transfer/satın alma emri üretmez.

## 1.5 İptal ve Gecikme Kuralları
| Durum | Sistem Davranışı |
|---|---|
| Sipariş sevk öncesi iptal edilirse | Ayrılmış stok serbest bırakılır, ilgili açık yeniden hesaplanır. |
| Transfer gönderim öncesi iptal edilirse | Kaynak depodaki ayırma kaldırılır, açık yeniden değerlendirilir. |
| Transfer gönderildikten sonra | İptal edilemez; teslim alınana kadar "Yolda" veya "Gecikti" durumunda kalır. |
| Transfer veya tedarik gecikirse | Beklenen tarih güncellenir, erken uyarı aynı gün yeniden hesaplanır. |

## 1.6 Kullanım Senaryoları (Use Case)

```mermaid
flowchart LR
    SATIS["Satış Sorumlusu"]
    SATINALMA["Satın Alma Sorumlusu"]
    DEPO["Depo Sorumlusu"]
    YONETICI["Yönetici"]
    SISTEM["Zamanlayıcı / Sistem"]

    subgraph SupplyChainOS
        UC1(["UC-01: Kafe Siparişi Oluşturma"])
        UC2(["UC-02: Stok Açığı İçin Çözüm Seçme"])
        UC3(["UC-03: Erken Uyarı ve Transfer Değerlendirme"])
        UC4(["UC-04: Depo Transferi Gönderme ve Teslim Alma"])
        UC5(["UC-05: Tedarikçi Mal Kabulü ve Gecikme Güncelleme"])
        UC6(["UC-06: Muadil Ürün Onayı Kaydetme"])
        UC7(["UC-07: Kafe Siparişini Sevk Etme"])
    end

    SATIS --- UC1
    SATIS --- UC6
    SATINALMA --- UC2
    SATINALMA --- UC5
    YONETICI --- UC2
    YONETICI --- UC3
    SISTEM --- UC3
    DEPO --- UC4
    DEPO --- UC5
    DEPO --- UC7
```

| Kod | Senaryo | Temel Kabul Ölçütü |
|---|---|---|
| **UC-01** | Kafe siparişi oluşturma | 10 istenen / 6 stok durumunda tek siparişte 10 talep, 6 ayrılan, 4 açık kaydedilir. |
| **UC-02** | Çözüm seçme | 6 gün teslim süreli tedarik, 7 gün vadede "zamanında", 3 gün vadede "gecikmeli" görünür. |
| **UC-03** | Erken uyarı & transfer | Aynı gün ikinci kez çalıştırıldığında açık transfer hesaba katılır, ikinci emir açılmaz. |
| **UC-04** | Transfer gönderme/teslim | Gönderim ve teslim boyunca `kaynak_fiziksel + yolda + hedef_fiziksel` toplamı sabit kalır. |
| **UC-05** | Mal kabul & gecikme | Tedarikçi teslim tarihi ileri alındığında erken uyarı aynı gün yeniden hesaplanır. |
| **UC-06** | Muadil onayı | Muadil sevk edilse bile talep geçmişinde orijinal ürün talebi korunur. |
| **UC-07** | Sipariş sevki | Fiilî çıkışta fiziksel ve ayrılmış stok birlikte düşer, hareket kaydı yazılır. |