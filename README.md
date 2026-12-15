# SupplyChainOS

Çok depolu ve çok tedarikçili dağıtım ağları için talep tahmini, erken stok uyarısı ve maliyet/süre duyarlı transfer–satın alma karar destek bilgi sistemi.

![SupplyChainOS Veri Analizi](docs/Veri_Analizi.png)

## Problem ve Kapsam
- **Dağıtım Ağı:** 4 depo (`IZM`, `IST-AVR`, `IST-ANA`, `ANK`), 16 kafe, 3 tedarikçi (`T1` Premium, `T2` Standart, `T3` Ambalaj) ve 24 ürün (SKU).
- **Veri Seti:** 2025 yılına ait 35.040 günlük gözlem (Eğitim: Oca–Ağu, Doğrulama: Eyl–Eki, Test: Kas–Ara); deterministik tohumlarla (`2209` / `2210`) tamamen tekrar üretilebilir ve 0 muhasebe hatasıyla doğrulanmıştır.
- **Karar Motoru:** Stok tükenmeden açıkları öngörür; depolar arası transfer, tedarikçiden satın alma ve mevcut akışı bekleme seçeneklerini zamanında karşılama, toplam maliyet ve kaynak depo güvenliği açısından karşılaştırır.

## Dokümantasyon
- [01 — Sistem Analizi, Kapsam ve Kullanım Senaryoları](docs/01_sistem_analizi.md)
- [02 — ER, DFD, Aktivite Diyagramları, Mimari ve Ön Deney Bulguları](docs/02_tasarim_ve_diyagramlar.md)
- [Sentetik Veri Seti Sözlüğü ve Üretim Detayları](data/OKU.md)

## Proje Yapısı
- `docs/`: Sistem analizi, diyagramlar (Mermaid) ve veri görselleştirmeleri
- `data/`: Sentetik veri üretici (`uret.py`) ve tutarlılık doğrulayıcı (`kontrol.py`)
- `sql/`: Kesin sipariş ve 14 günlük tahmin tabanlı erken uyarı SQL sorguları
- `experiments/`: Kasım–Aralık 2025 alarm isabeti ve 1/7 günlük kronolojik transfer simülasyonu deneyleri
- `backend/`: FastAPI + SQLAlchemy tabanlı karar destek servisi
- `tests/`: Kabul senaryoları ve stok korunumu testleri

## Hızlı Başlangıç (Veriyi Yeniden Üretme ve Doğrulama)
```bash
python data/uret.py data/uretilen
python data/kontrol.py data/uretilen/SupplyChainOS.sqlite3
```

## Karar Destek API'sini ve Testleri Çalıştırma
```bash
pip install -r requirements.txt
python -m pytest -v
uvicorn backend.main:app --reload
```
Sunucu açıldıktan sonra interaktif arayüz için tarayıcıda `http://127.0.0.1:8000/docs` adresini açabilirsiniz.