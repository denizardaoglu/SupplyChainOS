# 2. Sistem Tasarımı, Diyagramlar ve Ön Deney Bulguları

## 2.1 Veri Modeli (ER Diyagramı — 18 Tablo)

```mermaid
erDiagram
    direction TB

    DEPO ||--o{ KULLANICI : "gorev_yeri"
    DEPO ||--o{ DEPO_STOKU : "tutar"
    URUN ||--o{ DEPO_STOKU : "stoklanir"
    URUN |o--o{ URUN : "muadili"

    KAFE ||--o{ SIPARIS : "verir"
    DEPO ||--o{ SIPARIS : "karsilar"
    KULLANICI ||--o{ SIPARIS : "kaydeder"
    SIPARIS ||--|{ SIPARIS_KALEMI : "icerir"
    URUN ||--o{ SIPARIS_KALEMI : "istenir"

    TEDARIKCI ||--o{ TEDARIKCI_URUNU : "sunar"
    URUN ||--o{ TEDARIKCI_URUNU : "tedarik_edilir"
    TEDARIKCI ||--o{ SATIN_ALMA_SIPARISI : "alir"
    DEPO ||--o{ SATIN_ALMA_SIPARISI : "teslim_alir"
    URUN ||--o{ SATIN_ALMA_SIPARISI : "siparis_edilir"
    KULLANICI ||--o{ SATIN_ALMA_SIPARISI : "olusturur"

    DEPO ||--o{ TRANSFER_ROTASI : "cikis_deposu"
    DEPO ||--o{ TRANSFER_ROTASI : "varis_deposu"
    TRANSFER_ROTASI ||--o{ DEPO_TRANSFERI : "kullanir"
    URUN ||--o{ DEPO_TRANSFERI : "aktarilir"

    DEPO ||--o{ STOK_HAREKETI : "kaydeder"
    URUN ||--o{ STOK_HAREKETI : "hareket_gorur"

    DEPO ||--o{ TALEP_TAHMINI : "tahmin_edilir"
    URUN ||--o{ TALEP_TAHMINI : "tahmin_edilir"
    DEPO ||--o{ STOK_UYARISI : "uyari_alir"
    URUN ||--o{ STOK_UYARISI : "uyari_alir"

    STOK_UYARISI |o--o{ SIMULASYON : "tetikler"
    SIPARIS_KALEMI |o--o{ SIMULASYON : "tetikler"
    KULLANICI ||--o{ SIMULASYON : "karar_verir"
    SIMULASYON ||--o{ COZUM_PLANI : "degerlendirir"
    COZUM_PLANI ||--|{ PLAN_ADIMI : "icerir"
    PLAN_ADIMI |o--o| DEPO_TRANSFERI : "baslatir"
    PLAN_ADIMI |o--o| SATIN_ALMA_SIPARISI : "baslatir"
```

## 2.2 Veri Akış Diyagramı (DFD — Seviye 1)
Sistemin dış aktörleri, temel süreçleri (1.0–5.0) ve kalıcı veri depoları (D1–D5) arasındaki veri akışı aşağıda gösterilmektedir:

```mermaid
flowchart TD
    SATIS["Satış Sorumlusu"]
    DEPO_S["Depo Sorumlusu"]
    SATINALMA["Satın Alma Sorumlusu"]
    YONETICI["Yönetici"]

    P1(("1.0 Sipariş Yönetimi"))
    P2(("2.0 Stok ve Hareket Takibi"))
    P3(("3.0 Talep Tahmini ve Erken Uyarı"))
    P4(("4.0 Simülasyon ve Karar"))
    P5(("5.0 Satın Alma ve Transfer Takibi"))

    D1[("D1 Siparişler")]
    D2[("D2 Depo Stokları ve Hareketler")]
    D3[("D3 Tahminler ve Uyarılar")]
    D4[("D4 Simülasyon ve Kararlar")]
    D5[("D5 Tedarik, Rotalar ve Emirler")]

    SATIS -->|"Kafe siparişi, muadil onayı"| P1
    P1 -->|"Sipariş durumu, stok açığı"| SATIS

    DEPO_S -->|"Sevkiyat ve mal kabul kaydı"| P2
    P2 -->|"Güncel stok durumu"| DEPO_S
    P3 -->|"Erken stok uyarıları"| DEPO_S
    P5 -->|"Transfer ve hazırlama emirleri"| DEPO_S

    SATINALMA -->|"Tedarikçi koşulları, satın alma onayı"| P5
    P4 -->|"Karşılaştırılan tedarik seçenekleri"| SATINALMA
    P5 -->|"Beklenen ve geciken teslimatlar"| SATINALMA

    YONETICI -->|"Oto-transfer limitleri"| P5
    YONETICI -->|"Plan seçimi"| P4
    P4 -->|"Plan maliyetleri ve gerekçeler"| YONETICI

    P1 <-->|"Sipariş ve talep geçmişi"| D1
    P1 -->|"Stok ayırma talebi"| P2
    P2 <-->|"Fiziksel/ayrılmış stok, hareket"| D2

    D1 -->|"Geçmiş ve açık siparişler"| P3
    D2 -->|"Anlık stoklar"| P3
    D5 -->|"Yoldaki teslimatlar"| P3
    P3 -->|"Günlük tahmin ve uyarılar"| D3

    D1 -->|"Açık sipariş kalemi"| P4
    D2 -->|"Kullanılabilir stoklar"| P4
    D3 -->|"Tahmin ve açık uyarısı"| P4
    D5 -->|"Tedarik ve rota koşulları"| P4
    P4 -->|"Planlar ve nihai karar"| D4

    D4 -->|"Onaylanan plan adımları"| P5
    P5 <-->|"Satın alma ve transfer emirleri"| D5
    P2 -->|"Fiilî gönderim/teslim bildirimi"| P5
```

## 2.3 Kritik İş Akışları (Aktivite Diyagramları)

### Erken Stok Uyarısı (Tam Planlama Penceresi)
Erken uyarı mekanizması 7 günlük planlama penceresinin tamamını tarayarak hem ilk açık gününü (aciliyet) hem de pencere boyunca oluşacak toplam açık miktarını hesaplar; mevcut bir açık kapandığında ilgili uyarıyı otomatik olarak kapatır.

```mermaid
flowchart TD
    A["Depo ve ürün için fiziksel stoku al"] --> B["7 günlük planlama penceresini başlat"]
    B --> C["Güne ait beklenen teslimatları ekle"]
    C --> D["İhtiyaç = max(tahmin, kesin sipariş) + planlı çıkış"]
    D --> E{"Stok ihtiyacı karşılıyor mu?"}
    E -->|Evet| F["Kalan stoku ertesi güne devret"]
    E -->|Hayır| G["İlk açık gününü (yoksa) işaretle ve eksik miktarı topla"]
    G --> H["Kalan stoku 0 yap ve sonraki güne geç"]
    F --> I{"Pencere sonuna ulaşıldı mı?"}
    H --> I
    I -->|Hayır| C
    I -->|Evet| J{"Toplam açık > 0 mı?"}
    J -->|Evet| K["Uyarıyı oluştur/güncelle ve 4.0 Simülasyona ilet"]
    J -->|Hayır| L["Varsa eski açık uyarıyı 'Çözüldü' olarak kapat"]
```

### Transfer Yaşam Döngüsü
```mermaid
flowchart LR
    A["Transfer Emri Oluşturuldu"] --> B["Kaynak Depoda Stok Ayrıldı"]
    B --> C["Kaynak Depo Gönderdi (Yolda)"]
    C --> D["Hedef Depo Teslim Aldı (Tamamlandı)"]
```

## 2.4 Uygulama Mimarisi
- **Backend:** Python + FastAPI (modüler monolit: `sipariş/stok`, `tahmin/uyarı`, `simülasyon/karar`).
- **Veritabanı Katmanı:** SQLAlchemy ORM katmanı üzerinden **SQLite** veritabanı kullanılmaktadır. ORM soyutlaması sayesinde veri erişim katmanı standart SQL işlemleriyle yürütülür ve kritik stok güncellemeleri atomik işlemler (transaction) içinde korunur (NFR-01).
- **Tetikleme Modeli:** Talep tahmini günlük toplu (batch), stok açığı hesabı ise yeni sipariş veya teslim tarihi güncellemesinde olay bazlı (event-driven) çalışır.

## 2.5 Sentetik Veri ve Doğrulanmış Ön Deney Bulguları (Kasım–Aralık 2025 Test Dönemi)

![SupplyChainOS 2025 Veri Analizi](Veri_Analizi.png)

35.040 satırlık 2025 veri seti üzerinde (Kasım–Aralık test dönemi: 5.856 depo–ürün–gün gözlemi, 766 gerçekleşen açık, 13.667 paket talep) yapılan doğrulanmış deney sonuçları:

### A) Erken Uyarı İsabeti (Kesin Sipariş vs. 14 Günlük Ortalama)
| Ölçüt | Yalnızca Kesin Sipariş | Kesin Sipariş + 14 Günlük Ortalama |
|---|---:|---:|
| Doğru alarm | 727 | 739 |
| Yanlış alarm | 15 | 222 |
| Kaçırılan açık | 39 | 27 |
| Gerçek açıkları yakalama (Recall) | %94,9 | %96,5 |
| Alarm isabet oranı (Precision) | %98,0 | %76,9 |

- **Maliyet başabaş noktası:** 12 ek açığı yakalamak için 207 ek yanlış alarm üretildi ($207 / 12 = 17{,}25$). Yani 14 günlük düz ortalama yalnızca kaçırılan açık maliyeti, yanlış alarm maliyetinin 17,25 katından büyükse avantajlıdır.

### B) Kronolojik Transfer Simülasyonu (13.667 Paket Talep)
| Politika | Ek Transfer (Paket) | Zamanında Sevk (Paket) | Bekleme Yükü (Paket-Gün) | Toplam Taşıma Maliyeti |
|---|---:|---:|---:|---:|
| Mevcut akış (Referans) | 0 | 11.491 | 4.011 | 8.664 TL |
| 1 günlük kuralla ek transfer | 237 | 11.378 | 4.400 | 19.180 TL |
| 7 günlük kontrolle ek transfer | 38 | 11.485 | 4.036 | 11.180 TL |

### Temel Tasarım Çıkarımları
1. **Karşılaştırmalı Öneri Yaklaşımı:** 7 günlük ufuk kontrolü gereksiz ek transferi %84 azaltmış (237 → 38 paket), ancak 14 günlük düz ortalamaya dayalı otomatik transfer mevcut akışı yenememiştir. Bu nedenle tahmine dayalı öneriler karar vericiye *"Transfer et vs. Mevcut akışı bekle"* karşılaştırmasıyla sunulacaktır.
2. **ML Tahmininin Gerekçesi:** 14 günlük düz ortalama, haftanın günü desenini (Pazartesi/Cuma zirveleri) ve sıfır talep günlerini (%52) öğrenemediği için 207 yanlış alarm üretmiştir. Bir sonraki aşamada makine öğrenmesi modelleri (Random Forest / Gradient Boosting) bu yanlış alarm yükünü düşürmek için değerlendirilecektir.
3. **Premium Kahve Fırsatı:** Mevcut baz politikada PR grubunda hizmet düzeyi %80,9 ile en düşüktür; PR açığı oluşan anların %91,5'inde başka bir depoda en az 10 paket stok bulunması karar destek motorunun en yüksek iyileştirme potansiyelini göstermektedir.