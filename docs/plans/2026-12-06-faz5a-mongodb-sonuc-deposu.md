# Faz 5a — MongoDB sonuç deposu (dal `faz5a-mongodb`, `faz4b-ince-mevki`'den)

Faz 5'in (ürünleştirme) ilk dilimi. ADR 0001: sonuç + uygulama katmanı MongoDB; kanonik ve graf
Parquet + DuckDB'de kalır. Kullanıcı Atlas bağlantısı (`.env`: `MONGODB_URI`, `MONGODB_DB`) ve
yazma izni verdi (2026-12-05); Atlas ağ erişimi `0.0.0.0/0`.

## Kararlar (önerilen varsayılanlar)

- `nf_storage.mongo`: `MongoSettings.from_env()` (`.env` küçük okuyucu, yeni bağımlılık yok),
  `ResultMongoStore` — `ResultParquetStore` ile aynı `write/read` arayüzü (`ResultStore` protokolü).
  - Koleksiyon adı `results_<ad>`; her belgede `tenant_id`; tüm sorgular depo içinde kiracıyla
    filtrelenir (dışarıdan kiracısız sorgu yolu yok).
  - `write` Parquet'teki gibi "yenile" anlamında: yalnızca o kiracının o koleksiyondaki belgeleri
    silinip yeniden yazılır. Başka kiracıya/koleksiyona dokunulmaz; `drop` yok.
  - İndeks: `(tenant_id)` + koleksiyona özgü anahtarlar (ör. `player_id`, `team_id`).
- Bağımlılık: `pymongo` (nf_storage); test için `mongomock` (dev).
- Gerçek Atlas testi `real_db` işaretiyle (varsayılan koşuda atlanır): ping, rastgele test kiracısına
  yaz/oku, yalnızca o kiracının belgelerini temizle.
- `nf_pipelines.publish_results`: Parquet sonuçlarını (şimdilik `role_profiles`) Mongo'ya taşır;
  `build_profiles --backend parquet|mongo`.

## Görevler

1. Bağımlılıklar + `MongoSettings` + `.env` okuyucu; testler.
2. `ResultStore` protokolü, `ResultMongoStore` (mongomock testleri: kiracı izolasyonu, yenileme,
   ad doğrulama, `_id` dışarı sızmaz).
3. `real_db` testi; Atlas'a gerçek bağlantı.
4. `publish_results` + `build_profiles --backend`; Atlas'a yaz, doğrula.
5. Sonuçlar + sonraki dilim (5b: API) notu.

## Sonuçlar (2026-12-05) — UYGULANDI

- `nf_storage.mongo`: `MongoSettings` (repr'de URI yok), `ResultMongoStore`, `ping`;
  `nf_storage.results.ResultStore` protokolü (Parquet ve Mongo ikisi de uyuyor).
- Kiracı güvenliği: yazmada ayrılmış alan (`tenant_id`, `_id`, `_seq`) reddedilir; okumada
  filtrede `tenant_id` reddedilir, `$or` gibi iç içe denemeler kiracı koşuluyla VE'lenir (testli).
- `real_db` testi Atlas'ta geçti (ping, yaz/oku, izolasyon; test kiracıları silindi).
- `publish_results`: 1587 rol profili (`wyscout:364`, İngiltere) Atlas'ta `results_role_profiles`;
  geri okunan veri Parquet ile birebir aynı. İndeksler: `(tenant_id, _seq)`, `(tenant_id, player_id)`,
  `(tenant_id, team_id)`.

Açık kararlar:
- Atlas ağ erişimi `0.0.0.0/0` (kullanıcı açtı): geliştirme için tamam, pilot öncesi sabit IP /
  VPC peering ile daraltılmalı.
- `build_profiles` tek lig yazıyor ve koleksiyonu yeniliyor; çok lig için ya tek koşuda tüm ligler
  ya da (kiracı, lig) bazında yenileme gerekecek (5b'de API ihtiyacına göre).
- Atlas'ta boş `results_healthcheck` koleksiyonu kalır (testin çalışma alanı).

Sonraki dilim: **5b — API** (`apps/api`, FastAPI, `nf_services`), sonuç deposundan okur.
