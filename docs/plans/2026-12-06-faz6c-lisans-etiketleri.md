# Faz 6c — Lisans etiketleri (dal `faz6c-lisans-etiketleri`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Kalan pilot maddeleri (kullanıcı başına giriş/rol,
üretim CORS kökleri, Atlas ağ kısıtı, ticari adaptör) kullanıcı kararı bekliyor. Mimarinin Faz 5
listesinde olup kodda hiç olmayan, karar gerektirmeyen tek madde **lisans etiketleri**
(`docs/mimari.md` "Çok kiracılık ve lisans izolasyonu"): her veri setinin etiketi (kaynak, kullanım
hakkı, atıf zorunluluğu) vardır, sonuç girdilerinin kısıtlarını miras alır.

## Kararlar (önerilen varsayılanlar)

- **Model (`nf_core.models.dataset`):** `DataLicense` (license_id, name, url, commercial_use,
  redistribution, attribution, notes) ve düz `DatasetRecord` (dataset_id, source, description,
  competition_id?, season_id? + lisans alanları; Parquet şeması iç içe model desteklemiyor →
  düz). `DatasetRecord.of(license, …)` kurucu, `.license` geri verir.
- **Miras kuralı (saf, `nf_core`):** `combine_licenses` → `LicenseSummary`: ticari kullanım ve
  yeniden dağıtım = hepsinin VE'si (en kısıtlayıcı kazanır), atıflar ve lisans kimlikleri =
  sıralı benzersiz birleşim. Girdi yoksa izin yok (False) — bilinmeyen köken serbest sayılmaz.
- **Adaptörler etiketini kendisi bildirir:** `nf_adapters.wyscout.LICENSE` — Wyscout açık verisi
  (Pappalardo vd. 2019, figshare) CC BY 4.0: ticari ✓, dağıtım ✓, atıf zorunlu.
  `nf_adapters.transfermarkt.LICENSE` — HF aynası CC0 olarak etiketli, ama kaynak Transfermarkt
  sitesinden kazınmış → **ihtiyatlı varsayılan: ticari ✗, dağıtım ✗**, `notes` gerekçeyi yazar
  (hukukçu onayı açık soru, mimari "Açık sorular").
- **Depolama:** kanonik `datasets` tablosu (`TABLES`'a eklenir), parça = yükleme parçası
  (`<lig>__<sezon>`, `transfermarkt`). Yükleme hatları kayıtlarını yazar.
- **Sonuçlara miras:** `build_profiles` işlenen liglerin `datasets` kayıtlarını `sources` sonuç
  koleksiyonuna yazar (kiracı alanında, diğer sonuçlarla aynı yerde). Etiketi olmayan lig →
  uyarı + "unknown" kaydı (ticari ✗) — sessizce serbest sayılmaz.
- **API 0.9.0:** `GET /v1/sources` (anahtar ister) → `SourcesOut(datasets, summary)`; servis
  `nf_services.sources`, özet `combine_licenses` ile.
- **Web:** kabukta altbilgi "Veri kaynakları: <atıflar>"; ticari kullanım kapalıysa
  "Ticari kullanım: izin yok" uyarısı. Veri `@nf/api-client` + `@nf/domain` hook'unda (mobilde aynı).

## Görevler

1. `nf_core`: `DataLicense`, `DatasetRecord`, `LicenseSummary`, `combine_licenses` (+ testler).
2. `nf_adapters`: wyscout ve transfermarkt `LICENSE` sabitleri (+ test).
3. `nf_storage` `datasets` tablosu; `load_wyscout_open` ve `load_transfermarkt` kayıt yazar (+ testler).
4. `build_profiles` → `sources` koleksiyonu (+ test).
5. `nf_services.sources` + API 0.9.0 `/v1/sources` + OpenAPI dışa aktarımı (+ testler).
6. Web: `gen:api`, api-client `sources()`, domain hook, kabuk altbilgisi (+ testler).
7. Gerçek veri: kanonik `datasets` geri doldurma (yeniden yükleme), `build_profiles`, canlı API
   denetimi; Atlas'a `sources` yayını.
8. Doğrulama (pytest, ruff, mypy, lint-imports, pnpm test/typecheck/build), `main`'e ff-merge + push.

## İlerleme

- [x] 1–2: `nf_core.DataLicense/DatasetRecord/LicenseSummary/combine_licenses`; adaptör etiketleri
  (`nf_adapters.wyscout.license`, `nf_adapters.transfermarkt.license`).
- [x] 3: kanonik `datasets` tablosu; `load_wyscout_open` (`dataset_record`) ve `load_transfermarkt`
  kayıt yazar.
- [x] 4: `build_profiles` → `sources` koleksiyonu (`source_rows`, etiketsiz lig → `unknown`, uyarı).
- [x] 5: `nf_services.sources.SourceService`, API 0.9.0 `GET /v1/sources`, OpenAPI + TS tipleri.
- [x] 6: `api.sources()`, `@nf/domain` `useSources` + saf `sourceNotice`; altbilgi oturumda kiracı
  atfını ve ticari kısıt uyarısını gösterir, oturumsuz genel açık veri atfı.
- [x] 7: Gerçek veri: kanonik `datasets` yeniden yükleme yerine yükleyicilerin yazacağı kayıtlarla
  geri dolduruldu (3 Wyscout parçası + transfermarkt). `sources` (3 satır) Parquet ve Atlas'a
  yazıldı (diğer koleksiyonlar değişmedi). Canlı API: anahtarsız 401, anahtarlı 200; özet
  CC-BY-4.0, ticari ✓, atıf Pappalardo vd. (2019). Geçici anahtar dosyası silindi.
- [x] 8: pytest 336 + real_data 13, ruff, mypy (115), lint-imports 10/10, pnpm test (84)/typecheck/
  build geçti.

Açık kararlar:
- Transfermarkt etiketi ihtiyatlı (ticari ✗). Şu an sonuçlar Transfermarkt'ı kullanmadığından
  panel özeti etkilenmiyor; transfer/öneri çıktıları yayına girerse kısıt miras kalır. Hukukçu
  onayıyla `nf_adapters/transfermarkt/license.py` güncellenir.
- Wyscout açık verisi CC BY 4.0 → ticari kullanım lisans metnine göre serbest, atıf zorunlu;
  mimarinin "Açık sorular"ı (hukukçu) yine geçerli.
- Etiket şu an sonuç kümesi düzeyinde (kiracının tüm sonuçları); satır düzeyinde köken (hangi
  sonuç hangi veri setinden) gerekirse `provenance`'a veri seti kimlikleri eklenebilir.
- Ticari sağlayıcı adaptörü geldiğinde kendi `LICENSE` sabitini (sözleşmeye göre, ticari ✓,
  dağıtım ✗) bildirir; kiracı izolasyonu zaten var.
