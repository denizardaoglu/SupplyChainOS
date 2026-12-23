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

    DEPO {
        int depo_id PK
        string ad
        string sehir
    }
    KULLANICI {
        int kullanici_id PK
        int depo_id FK
        string ad
        string rol
    }
    DEPO_STOKU {
        int depo_id PK, FK
        int urun_id PK, FK
        int fiziksel
        int ayrilmis
        int guvenlik_stoku
    }
    URUN {
        int urun_id PK
        int muadil_urun_id FK
        string ad
        string grup
        string birim
    }
    KAFE {
        int kafe_id PK
        string ad
        string adres
    }
    SIPARIS {
        int siparis_id PK
        int kafe_id FK
        int depo_id FK
        int kullanici_id FK
        datetime kayit_zamani
        date istenen_tarih
        string durum
    }
    SIPARIS_KALEMI {
        int kalem_id PK
        int siparis_id FK
        int urun_id FK
        int istenen
        int ayrilan
        int acik
        boolean muadil_kabul
    }
    TEDARIKCI {
        int tedarikci_id PK
        string ad
        decimal teslimat_ucreti
    }
    TEDARIKCI_URUNU {
        int tedarikci_id PK, FK
        int urun_id PK, FK
        decimal birim_fiyat
        int teslim_suresi_gun
    }
    SATIN_ALMA_SIPARISI {
        int alim_id PK
        int tedarikci_id FK
        int depo_id FK
        int urun_id FK
        int kullanici_id FK
        int miktar
        date beklenen_tarih
        string durum
    }
    TRANSFER_ROTASI {
        int rota_id PK
        int cikis_depo_id FK
        int varis_depo_id FK
        int sure_gun
        decimal sabit_maliyet
        decimal paket_maliyet
        int oto_max_miktar
        decimal oto_max_maliyet
    }
    DEPO_TRANSFERI {
        int transfer_id PK
        int rota_id FK
        int urun_id FK
        int miktar
        date cikis_tarihi
        date beklenen_tarih
        string durum
    }
    STOK_HAREKETI {
        int hareket_id PK
        int depo_id FK
        int urun_id FK
        string tur
        int miktar
        datetime zaman
    }
    TALEP_TAHMINI {
        int tahmin_id PK
        int depo_id FK
        int urun_id FK
        date hedef_tarih
        decimal miktar
        string yontem
        datetime uretim_zamani
    }
    STOK_UYARISI {
        int uyari_id PK
        int depo_id FK
        int urun_id FK
        date ilk_acik_tarihi
        int eksik_miktar
        string durum
    }
    SIMULASYON {
        int simulasyon_id PK
        int uyari_id FK
        int kalem_id FK
        int kullanici_id FK
        int secilen_plan_id FK
        datetime zaman
    }
    COZUM_PLANI {
        int plan_id PK
        int simulasyon_id FK
        int karsilanan
        decimal maliyet
        date varis_tarihi
        string gerekce
    }
    PLAN_ADIMI {
        int adim_id PK
        int plan_id FK
        int transfer_id FK
        int alim_id FK
        string tip
        int miktar
    }
```

> **Not:** Bu model hedef uygulama tasarımıdır. Mevcut prototip ve deneyler, sentetik veri için hazırlanmış daha sade bir şema (`gunluk_veri`, `siparisler`, `satin_almalar`, `transferler` vb.) kullanır.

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

### Karar Simülasyonu
```mermaid
flowchart TD
    A["Açık bildirimi: sipariş kalemi veya stok uyarısı"] --> B["Açık miktarını ve ihtiyaç tarihini belirle"]
    B --> C["Seçenekleri üret: bekle, transfer, satın alma"]
    C --> D["Her seçenek için varış tarihi, karşılanan miktar ve maliyeti hesapla"]
    D --> E["Kaynak depoda taahhüt ve güvenlik stokunu kontrol et"]
    E --> F{"Zamanında yetişen seçenek var mı?"}
    F -->|Hayır| G["Gecikecek miktarı ve seçenekleri karar vericiye sun"]
    F -->|Evet| H["Sırala: önce karşılanan miktar, sonra maliyet"]
    H --> I{"Otomatik transfer koşulları sağlanıyor mu? (FR-05)"}
    I -->|Evet| J["Transfer emri oluştur"]
    I -->|Hayır| K["Gerekçeli öneriyi bekleme seçeneğiyle sun"]
    G --> L{"Karar verici bir plan onayladı mı?"}
    K --> L
    L -->|Evet| M["Transfer veya satın alma emri oluştur"]
    L -->|Hayır| N["Mevcut akışı sürdür"]
    J --> O["Simülasyon ve kararı kaydet"]
    M --> O
    N --> O
```

### Transfer Yaşam Döngüsü
```mermaid
stateDiagram-v2
    state "Emir oluşturuldu, stok ayrıldı" as Olusturuldu
    state "Yolda" as Yolda
    state "Gecikti" as Gecikti
    state "Teslim alındı" as Teslim
    state "İptal edildi, ayırma kaldırıldı" as Iptal
    [*] --> Olusturuldu
    Olusturuldu --> Yolda: kaynak depo gönderdi
    Olusturuldu --> Iptal: gönderim öncesi iptal
    Yolda --> Gecikti: beklenen tarih aşıldı
    Yolda --> Teslim: hedef depo teslim aldı
    Gecikti --> Teslim: hedef depo teslim aldı
    Teslim --> [*]
    Iptal --> [*]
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