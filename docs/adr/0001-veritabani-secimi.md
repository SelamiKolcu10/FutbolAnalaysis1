# ADR 0001 — Veritabanı seçimi: MongoDB + Parquet/DuckDB

- **Tarih:** 2026-12-05
- **Durum:** Kabul edildi

## Bağlam

Mimari dokümanı uygulama ve sonuç katmanları için PostgreSQL öngörüyordu. Ekip MongoDB kullanmak istiyor. Platformda iki farklı türde veri var:

1. **Analitik veri:** maç event'leri, kanonik tablolar, graf kenar listeleri. Milyonlarca satır, sütun bazlı toplu sorgular (filtre, gruplama, birleştirme).
2. **Uygulama ve sonuç verisi:** kullanıcılar, kulüpler, kayıtlı aramalar, raporlar, oyuncu profilleri, metrik çıktıları. Belge biçimine uygun, iç içe yapılar, API üzerinden tek tek okunur.

## Karar

- **MongoDB:** Uygulama katmanı (kullanıcı, kulüp, rapor, kayıtlı arama) ve sonuç katmanı (metrik, profil, benzerlik, uyum çıktıları).
- **Parquet + DuckDB:** Ham sonrası kanonik katman ve graf katmanı. Dosya tabanlı kalır, analitik sorgular DuckDB ile yapılır.
- Ham veri değişmeden yerel disk / S3 uyumlu depoda durur.
- Tüm depo erişimi `nf_storage` paketindeki arayüzlerin arkasındadır. Çekirdek paketler MongoDB'yi veya DuckDB'yi doğrudan bilmez.
- Çok kiracılık: MongoDB'de her belgede `tenant_id` alanı ve bu alanı içeren indeksler. Sorgular kiracı filtresi olmadan çalıştırılamaz (depo katmanında zorunlu).
- Bağlantı bilgileri ortam değişkeninden (`MONGODB_URI`) okunur, depoya girmez.

## Gerekçe

- MongoDB, sonuç ve uygulama verisinin iç içe, sık değişen yapısına uygun. Şema evrimi kolay.
- Büyük analitik taramalarda MongoDB'nin aggregation pipeline'ı sütun bazlı motorlardan (DuckDB) belirgin şekilde yavaş ve pahalı. Bu katmanlar zaten yeniden üretilebilir olduğu için dosya tabanlı kalmaları sorun değil.

## Sonuçlar

- İki depolama teknolojisi işletilecek. `nf_storage` arayüzleri bu karmaşıklığı gizler.
- İlişkisel bütünlük (yabancı anahtar) veritabanı tarafından sağlanmaz. Gerekli tutarlılık kontrolleri servis katmanında ve testlerde yapılır.
- Sonuç katmanında ileride ağır analitik sorgu ihtiyacı doğarsa ilgili sonuçlar Parquet'e de yazılabilir.
