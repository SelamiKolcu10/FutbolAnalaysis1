# Faz 0b — Wyscout Açık Veri Adaptörü, Kanonik Depo ve İçe Aktarma Kuralları

> Gece yol haritası Blok 2. Üst plan: `docs/plans/2026-12-05-gece-yol-haritasi.md`. Görevler TDD ile; her görev sonunda `ruff`, `mypy`, `pytest`, `lint-imports` yeşil ve commit.

**Amaç:** Wyscout açık veri setini (Pappalardo vd. 2019, CC BY 4.0) kanonik modele çevirmek, kanonik katmanı Parquet'e yazmak, DuckDB ile sorgulanabilir kılmak ve paketler arası bağımlılık kurallarını `import-linter` ile otomatik denetlemek.

**Çıkış koşulu (mimari Faz 0'ın veri kısmı):** İngiltere 2017/18 (380 maç) kanonik Parquet'te; DuckDB ile maç = 380, aksiyon sayısı makul (~600 bin), tüm aksiyon koordinatları sahada; adaptör sözleşme testleri geçiyor.

## Kararlar (ADR 0002'ye yazılır)

- **Kimlikler sağlayıcı önekli:** kanonik kimlik `"wyscout:<id>"`, orijinal değer `external_ids["wyscout"]`. Farklı sağlayıcıların sayısal kimlikleri çakışmaz; sağlayıcılar arası kimlik eşleme ayrı modüle (sonraki faz) kalır.
- **Toplu taşıma biçimi:** Tablo başına Parquet; Arrow şeması Pydantic modelinden otomatik türetilir (şemanın tek kaynağı `nf_core`). Yerleşim: `data/canonical/<tenant>/<tablo>/<competition>__<season>.parquet` (Windows'ta `:` geçersiz olduğu için dosya adında `_`). Tablolar: `competitions, seasons, teams, players, matches, appearances, actions`.
- **Kiracı zorunlu:** `CanonicalParquetStore(root, tenant_id)`; açık veri `tenant_id="public"`.
- **SPADL dönüşümü** `socceraction==1.5.3` ile (`socceraction.spadl.wyscout.convert_to_actions`). `pandera` uyumsuzluğu nedeniyle `multimethod<2` sabitlenir. Ham olay → socceraction olay tablosu eşlemesi (loader'ın özel `_convert_events` fonksiyonunun karşılığı) bizde, küçük ve test edilir.
- **Kadro dakikaları** ham `teamsData`'dan saf fonksiyonla: ilk 11 `minute_in=0`; oyuncu değişikliği ve kırmızı kart dakikaları uzatma süreleriyle genişletilir (socceraction `_get_minutes_played` mantığı); `minute_out` maç süresiyle sınırlanır. `position` = oyuncunun Wyscout genel rolü (`GK/DF/MD/FW`) — maç içi gerçek pozisyon değil, belgelenmiş yaklaşım.
- **Oyuncu adları:** Wyscout JSON'undaki çift kaçışlı `\uXXXX` dizileri çözülür.

## Paketler ve dosyalar

```text
packages/nf_adapters/            # → nf_core, pandas, socceraction  (G/Ç yalnızca raw.py, download.py)
  src/nf_adapters/wyscout/
    ids.py          # wyscout_id(n) -> "wyscout:n"
    raw.py          # WyscoutOpenData(root): matches(area), events_by_match(area), players(), teams(), competitions()
    convert.py      # saf: to_competition, to_season, to_team, to_player, to_match, to_appearances, to_actions, convert_match
    download.py     # figshare URL'leri + indirme/açma (testsiz, ağ)
  tests/
    conftest.py     # sentetik mini maç (ham JSON sözlükleri)
    test_convert.py # birim + adaptör sözleşme testleri
packages/nf_storage/             # → nf_core, pyarrow, duckdb
  src/nf_storage/
    arrow_schema.py # arrow_schema(model_cls) -> pa.Schema
    canonical.py    # CanonicalParquetStore: write_tables(...), read_match_data(match_id), connect() (DuckDB görünümleri)
  tests/test_arrow_schema.py, tests/test_canonical.py
packages/nf_pipelines/           # → hepsi
  src/nf_pipelines/load_wyscout_open.py   # CLI: ham → kanonik Parquet, özet sayılar
tests/integration/test_wyscout_real.py    # @pytest.mark.real_data; varsayılan çalıştırmada atlanır
docs/adr/0002-kanonik-toplu-bicim.md
```

## Görevler

1. **Araç zinciri:** `import-linter`, `pandas-stubs`, `pyarrow`, `duckdb` bağımlılıkları; mypy için `socceraction` `ignore_missing_imports`; pytest `real_data` işareti (varsayılan `-m "not real_data"`), `testpaths` += `tests`. İçe aktarma sözleşmeleri:
   - `nf_core` → hiçbir `nf_*` paketini ve `pandas/pyarrow/duckdb/socceraction/networkx` kütüphanelerini import etmez.
   - `nf_adapters` ve `nf_storage` birbirinden bağımsız.
2. **`nf_adapters.wyscout.convert`** (TDD, sentetik maç): kimlikler, varlıklar, sezon adı (maç tarihlerinden `2017/2018`), kadro dakikaları (ilk 11, oyuncu değişikliği, kırmızı kart, `"null"` değişiklik listesi), aksiyonlar (SPADL adları, `player_id` yoksa `None`, koordinat sınırlama), `convert_match` → `MatchData`.
   - **Sözleşme testleri:** aksiyon sayısı > 0; her iki takım da aksiyonlarda var; aksiyonu olan her oyuncunun kadro kaydı var; ilk 11'ler `minute_in=0`; `action_id` kesin artan.
3. **`nf_adapters.wyscout.raw` + `download`:** dosya okuma, olayları `matchId`'ye göre gruplama. Test: geçici klasörde mini JSON dosyaları.
4. **`nf_storage`:** Pydantic → Arrow şeması (str, int, float, bool, date, datetime, StrEnum, `X | None`, `dict[str,str]`); Parquet yazma; `read_match_data` ile gidiş-dönüş eşitliği; `connect()` ile DuckDB görünümleri; kiracı klasör izolasyonu testi.
5. **`nf_pipelines.load_wyscout_open`:** ligi yükler, özet basar. Gerçek veride çalıştırılır; DuckDB ile çıkış koşulu sayıları doğrulanır. Gerçek veri testi (`real_data`) ilk maçın dönüşümünü kontrol eder.
6. **ADR 0002**, `CLAUDE.md` komut güncellemesi (`uv run lint-imports`), CI'ya `lint-imports` adımı.

## Sonuç (uygulama sonunda doldurulur)

**Durum: tamamlandı (2026-12-05 gece).**

- Premier Lig 2017/18 kanonik Parquet'te: 380 maç, 483.899 aksiyon, 10.448 kadro kaydı, 20 takım, 515 oyuncu. Koordinatlar [0,105]×[0,68]. Her maçta takım başına 11 ilk oyuncu.
- En sık aksiyonlar: pas 324.697, top kesme 33.869, top sürme 33.228, taç 16.980, orta 12.251. 3.037 aksiyonun oyuncusu yok (Wyscout'ta oyuncusuz olaylar).
- Planlanmamış iki bulgu:
  - Wyscout ham verisinde 5 maçta oyuncu değişikliği kaydı eksik. Adaptör, aksiyon yapan ama kadroda olmayan oyuncuya yedek kaydı açıyor; testi var.
  - Bağımlılık çakışması: socceraction → NumPy 1.x. Bu yüzden `pyarrow<21` ve `multimethod<2` sabitlendi (ADR 0002).
- Yükleme süresi ~5 dk (380 maç). Darboğaz socceraction dönüşümü. Şimdilik yeterli.
- Testler: 57 birim/sözleşme testi + 3 gerçek veri testi (`-m real_data`). import-linter: 3 sözleşme korunuyor.

- **Sonradan bulunan hata (Faz 1c'de düzeltildi):** socceraction SPADL'inde deplasman sağdan sola hücum ediyor. Kanonik "her takım soldan sağa" kuralı için `play_left_to_right` eksikti. xT matrisi U şeklinde çıkınca fark edildi. Düzeltildi; birim testi ve gerçek veri sözleşme testi (`test_every_team_attacks_left_to_right`) eklendi.
