# ADR 0002 — Kanonik katmanın toplu taşıma biçimi ve kimlikler

- **Tarih:** 2026-12-05
- **Durum:** Kabul edildi

## Bağlam

Faz 0b'de ilk adaptör (Wyscout açık veri) yazıldı. Bir sezon ~500 bin aksiyon içeriyor. Kanonik tiplerin tek kaynağı `nf_core`'daki Pydantic modelleri. Bu modellerin diske nasıl yazılacağına ve sağlayıcı kimliklerinin nasıl temsil edileceğine karar vermek gerekiyordu.

## Karar

- **Biçim:** Tablo başına Parquet. Arrow şeması Pydantic modelinden otomatik türetilir (`nf_storage.arrow_schema`). Ayrıca elle yazılmış bir şema yoktur.
- **Yerleşim:** `data/canonical/<tenant_id>/<tablo>/<parça>.parquet`.
  - Parça bir yarışma ve sezondur, örneğin `wyscout_364__wyscout_181150`. Windows'ta `:` dosya adında geçersiz olduğu için `_` ile değiştirilir.
  - Tablolar: `competitions, seasons, teams, players, matches, appearances, actions`.
- **Kiracı:** `CanonicalParquetStore(root, tenant_id)` kiracıyı zorunlu tutar. Açık veri `public` kiracısındadır. Kiracı kimliği yalnızca `[A-Za-z0-9_-]` içerebilir, böylece klasör dışına çıkılamaz.
- **Sorgu:** DuckDB, kiracının dolu tabloları üzerinde görünüm (view) olarak çalışır (`store.connect()`). Tek maçlık okuma `read_match_data` ile yapılır ve `MatchData` döner. Yetenekler saklanmaz, içerikten türetilir.
- **Kimlikler:** Kanonik kimlik sağlayıcı öneklidir, örneğin `wyscout:364`. Orijinal değer `external_ids` içinde tutulur. Sağlayıcılar arası kimlik eşleme ayrı bir modülün işidir.
- **Bağımlılık kısıtı:** `socceraction 1.5.3` → `pandera 0.17` zinciri NumPy 1.x ve `multimethod<2` gerektiriyor. Bu yüzden `pyarrow<21` sabitlendi. socceraction güncellenince bu kısıtlar gözden geçirilir.

## Gerekçe

- Şemanın tek kaynağı olması, model ile disk arasında sessiz uyumsuzluğu önler.
- Sezon başına tek dosya, yeniden yüklemeyi atomik ve basit tutar. Aynı parça yeniden yazılınca dosya yenilenir. Kanonik katman ham veriden her zaman yeniden üretilebilir.
- Önekli kimlik, farklı sağlayıcıların sayısal kimlik çakışmasını yapısal olarak engeller.

## Sonuçlar

- `teams` ve `players` parça başına yazılır. Aynı oyuncu birden çok parçada tekrar edebilir, sorgular `distinct` ile çalışmalıdır.
- Wyscout verisindeki eksik oyuncu değişiklikleri adaptörde onarılır (aksiyon yapan ama kadroda olmayan oyuncu, ilk aksiyon dakikasından itibaren yedek sayılır).
- `Appearance.position`, Wyscout'un genel oyuncu rolüdür (GK/DF/MD/FW), maç içi pozisyon değildir.
