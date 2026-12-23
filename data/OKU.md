# SupplyChainOS · Sentetik tez veri seti

## Başlangıç

2025 takvim yılı için 4 depo, 16 kafe, 3 tedarikçi ve 24 ürün içerir. Tüm şirketler, siparişler, maliyetler ve hareketler kurgusaldır. Günlük tablo 365 × 4 × 24 = 35.040 satırdır. Siparişsiz günler sıfırla temsil edilir. CSV ve SQLite aynı kayıtları taşır. CSV dosyaları virgülle ayrılmış UTF-8 BOM biçimindedir. Miktar birimi pakettir. Kahve paketi 1 kg, her ambalaj ürününün paketi 50 adettir. Tutarlar deney amaçlı TL değerleridir.

İlk olarak csv/gunluk_veri.csv dosyasını aç. Aynı veriye SQLite üzerinden ulaşmak için SupplyChainOS.sqlite3 dosyasında şu sorguyu çalıştır.

```sql
SELECT tarih, talep, zamaninda_sevk, gun_sonu_bekleyen, kapanis_stoku
FROM gunluk_veri
WHERE depo_kodu = 'IZM' AND sku = 'PR-01'
ORDER BY tarih
LIMIT 14;
```

## Günlük tablonun sözlüğü

| Alan | Anlamı |
| --- | --- |
| tarih, depo_kodu, sku | Tek bir takvim günü, depo ve ürün. Üçü birlikte birincil anahtardır. |
| donem | Ocak–ağustos egitim (23.328 satır), eylül–ekim dogrulama (5.856), kasım–aralık test (5.856). |
| talep | Teslim tarihi o güne düşen sipariş kalemlerinde istenen paket toplamı. Talep tahmininin hedefidir. |
| acilis_stoku | Gün başında depoda bulunan fiziksel paket. 1 Ocak değerleri başlangıç stokudur. |
| tedarik_girisi, transfer_girisi | O sabah fiilen teslim alınan paketler. |
| transfer_cikisi | Gün sonunda başka depoya gönderilen paketler. |
| zamaninda_sevk | O gün için talep edilip o gün kafeye sevk edilen miktar. |
| gecmis_siparise_sevk | Daha önceki bir teslim gününden açık kalan siparişler için bugün yapılan sevk. |
| gun_sonu_bekleyen | Gün sonu itibarıyla karşılanmayı bekleyen kümülatif talep. |
| kapanis_stoku | Açılış + tedarik ve transfer girişleri − transfer çıkışları − iki tür müşteri sevki. |

Zamanında sevk oranı, toplam zamanında sevkin toplam talebe bölümüdür. Gecikmeli sevkler kendi işlem günlerinde görünür. Dönem sonunda 23 paket açık kalır. Raporlanan sevk tarihi müşteriye fiziksel teslim edildiği günü göstermez.

## Kaynak tablolar ve bağlantılar

| Tablolar | İçerik ve bağlantı |
| --- | --- |
| depolar, kafeler | İzmir, Ankara, İstanbul Avrupa ve İstanbul Anadolu. Her kafe depo_kodu ile hizmet veren depoya bağlıdır. |
| urunler, tedarikciler, muadiller | 6 premium, 6 standart kahve ve 12 sarf ürünü. T1 premium kahveyi 6 günde, T2 standart kahveyi 2 günde, T3 ise sarf ürünlerini 3 günde sağlar. 6 yönlü ürün eşlemesi muadil senaryolarında kullanılabilir. |
| rotalar | Kaynak ve hedefi farklı 12 yönlü rota. Maliyet = sabit ücret + miktar × paket başı ücret. Varış süresi takvim günüdür. |
| siparisler, siparis_kalemleri | Başlıkta kafe, sisteme kayıt zamanı ve istenen teslim tarihi yer alır. Kalemler siparis_id ile başlığa bağlanır. |
| sevkiyatlar | Sipariş kalemine bağlı fiilî müşteri sevkleri. Bir kalem, stok başlangıçta yetersiz kaldığında (yeni stok geldikçe) birden fazla günde tamamlanabilir. |
| satin_almalar, teslimat_guncellemeleri, mal_kabul | Her alım tek ürün kalemidir. Alım kimliği ilk taahhüdü, sonradan bildirilen tarih değişikliklerini ve bir veya daha çok fiilî kabulü bağlar. Tedarikçi ve fiyat urunler üzerinden bulunur. |
| transferler, transfer_kabulleri | Transferin çıkışı, yönü, miktarı, maliyeti ve beklenen varışı ile gerçekleşen kabul tarihi. Transferler aynı ürün kodu üzerinden gerçekleşir. |

## Nasıl üretildi?

Talep stoktan bağımsız üretilmiştir. Dört kafe profili düzenli hafta içi, iki haftada bir toplu, hafta sonu ağırlıklı ve sık küçük sepet davranışları gösterir. Kafelerin farklı favori ürünleri vardır. Soğuk demleme ürünlerinde yaz talebi artar. Her sipariş bir teslim gününe aittir. Bazı siparişler birkaç gün önceden kayda girer. 1 Ocak öncesi kayıt tarihi, yıl içindeki teslimat veya açılıştaki yoldaki sipariş için mümkündür.

Günlük işleyişte sabah kabulleri, müşteri sevki ve gün sonunda ikmal sırası izlenir. Eski açık siparişler önce karşılanır. Açık miktar ve donör depodaki stok payı uygunsa transfer denenir. Satın alma politikası son en fazla 14 günün talebini, eldeki stoğu, yoldaki miktarı ve açık siparişleri kullanır. Bazı satın almalarda gecikme bildirimi ve kısmi teslimat vardır. Yıl sonunu aşan beklenen teslimatların fiilî kabulü gözlem dönemi dışındadır.

Sevkiyatlar bu örnek politikanın sonuçlarıdır. Talep satırları, ürün kataloğu ve rotalar farklı karar yöntemlerini aynı koşullarda sınamak için yeniden kullanılabilir. Muadil kataloğu sistem tasarımına doğrudan girdi olarak yer alır. Bu veri seti tarihsel talep, stok, tedarik ve transfer kayıtlarını kapsar; kullanıcı hesapları, müşteri muadil onayları ve simülasyon karar kayıtları ise uygulama akışı sırasında oluşur. Tarihsel sevkler istenen ürün üzerinden yapılmıştır. Farklı politikaları karşılaştırırken her politikanın kendi stok, açık sipariş, satın alma ve transfer akışını ayrı yürüt.

## Tahmin ve zaman bilgisi

7 günlük tahmin için her hedef günün gerçek talebini gunluk_veri.talep alanından al. Geçmiş özellikleri tahmin anından önceki günlerle oluştur. Aynı günün kapanış stoku, sevkiyatı ve açık miktarı gün sonunda bilinir. Siparişleri o sırada bilinen kesin talep olarak kullanacaksan kayit_zamani ile filtrele. Teslimat tahminlerinde yalnızca tahmin anına kadar bildirilmiş tarih güncellemelerini kullan. Tarih alanlarındaki tedarikçi bildirimleri gün seviyesindedir; saati belirsiz bir gün içi kesitte önceki gün sonuna kadar bildirilen bilgiyi kullan. Yedi günlük hedef penceresi dönem sınırını aşıyorsa eğitim ve doğrulama etiketlerini sonraki dönemden alma.

## Tekrar üretme ve kontrol

Python 3.10+ ile standart kütüphane yeterlidir. Tohumlar talep için 2209, ikmal için 2210'dur. Aynı Python sürümüyle yeniden üretmek için yeni bir klasör kullan.

```text
python uret.py yeni_veri
python kontrol.py yeni_veri/SupplyChainOS.sqlite3
```

Doğrudan paketteki veriyi kontrol etmek için aynı klasörde `python kontrol.py SupplyChainOS.sqlite3` çalıştır. Kontrol programı günlük talebi, iki türlü müşteri sevkini, tedarik ve transfer hareketlerini ham tablolardan yeniden toplar. Açık sipariş ve fiziksel stok bakiyelerini, yabancı anahtarları ve satır sayısını denetler.
