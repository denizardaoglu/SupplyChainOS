# SupplyChainOS

Çok depolu ve çok tedarikçili dağıtım ağları için talep tahmini, erken stok uyarısı ve transfer/satın alma karar destek bilgi sistemi.

## Problem Tanımı
4 depo (İzmir, İstanbul Avrupa, İstanbul Anadolu, Ankara), 16 kafe, 3 tedarikçi ve 24 üründen oluşan kurgusal kahve/ambalaj dağıtım ağında; stok tükenmeden önce açıkları öngörmek ve depolar arası transfer ile tedarikçiden satın alma seçeneklerini maliyet, süre ve kaynak depo güvenliği açısından karşılaştırmak.

## Proje Yapısı
- `docs/`: Sistem analizi, gereksinimler, ER, DFD ve Use Case dokümantasyonu
- `data/`: Tekrar üretilebilir 2025 sentetik veri üreteci (`uret.py`) ve doğrulayıcı (`kontrol.py`)
- `sql/`: Kesin sipariş ve 14 günlük tahmin tabanlı erken uyarı SQL sorguları
- `experiments/`: Alarm doğruluğu ve 1 günlük / 7 günlük kronolojik transfer simülasyonu deneyleri
- `backend/`: FastAPI tabanlı karar destek ve stok yönetim servisi
- `tests/`: Kabul senaryoları ve tutarlılık testleri

## Sentetik Veriyi Yeniden Üretme ve Doğrulama
```bash
python data/uret.py data/uretilen
python data/kontrol.py data/uretilen/SupplyChainOS.sqlite3