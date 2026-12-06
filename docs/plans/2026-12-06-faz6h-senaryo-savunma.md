# Faz 6h — Senaryo ekranına savunma bloğu (dal `faz6h-senaryo-savunma`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Faz 6g kuralı geçti (pres zinciri hacmi, birleşik
ρ +0,148 [+0,072, +0,221]) → önerilen sonraki dilim: "Giderse ne olur?" ekranında savunma görünümü.

## Kararlar (önerilen varsayılanlar)

- **Veri:** `build_profiles` her takım için ikinci vazgeçilmezlik sonucu üretir:
  `network=defensive_chain`, `phase_group=out_of_possession`, yalnız `pass_volume` (kuralı geçen tek
  metrik; yapı metrikleri sinyalsiz, gösterilmez). `impacts` satırlarına `network` alanı. Satırlar
  zaten `(team_id, phase_group)` ile ayrılıyor; hücum satırları değişmez.
- **API 0.10.0:** `GET /v1/teams/{id}/impact?phase_group=out_of_possession` (varsayılan
  `in_possession`, geriye uyumlu); `TeamImpactOut.network`. Şema dışa aktarımı + `gen:api`.
- **Web:** senaryo sayfasında "Hücum (pas ağı) / Savunma (pres zinciri)" seçici, URL `?faz=savunma`.
  Savunmada metrik etiketi "Pres zinciri", yardım metni zincirin anlamı ve doğrulama
  (ρ ≈ +0,15); yedek paneli ve rol profilleri hücum fazında kalır. `@nf/domain`: ağa göre etiket,
  savunma varsayılan metriği `pass_volume`.
- **Yayın:** `build_profiles --backend mongo` (3 lig) → Atlas `impacts`; canlı API doğrulaması.

## Görevler

1. `build_profiles`: savunma sonuçları + `network` (+ test).
2. `nf_services` + API: `phase_group` sorgusu, `network`, sürüm 0.10.0 (+ testler); OpenAPI + istemci.
3. `@nf/domain` + `@nf/api-client` + `ScenarioPage`: seçici (+ vitest); görsel doğrulama.
4. Parquet + Atlas yeniden üretim; canlı API.
5. Doğrulama (pytest, ruff, mypy, lint-imports, pnpm test/typecheck/build), `main`'e ff-merge + push.

## İlerleme

- [x] 1: `team_impact_requests` (hücum + savunma), `impact_rows.network` (+ test).
- [x] 2: `ImpactService` faz grubu + `network` (Parquet birleşik yapısında olmayan metrik `None`
  gelir → atılır); API 0.10.0 `?phase_group=` (422 geçersiz); OpenAPI + `gen:api`.
- [x] 3: `@nf/api-client` `teamImpact(teamId, phaseGroup)`, `@nf/domain` görünüm yardımcıları ve ağa
  göre metrik etiketi, `ImpactViewTabs` (PhaseTabs deseni), `ScenarioPage` (`?faz=savunma`); 2 domain
  + 1 web testi. Edge ile 1280 px açık / 390 px koyu: taşma 0.
- [x] 4: `build_profiles` (4 dk, 3 lig): `impacts` 1648 satır (824 hücum + 824 savunma; diğer
  koleksiyon sayıları değişmedi) → yalnız `impacts` Atlas'a yayınlandı (1648 belge); servis
  katmanından Atlas okuması doğrulandı.
- [x] 5: pytest, real_data, ruff, mypy, lint-imports, pnpm test/typecheck/build; `main`'e ff-merge +
  push.

## Sonuçlar ve bulgular

- Ekran: "Giderse ne olur?" sayfasında Hücum / Savunma sekmesi. Savunmada ölçüt "Pres zinciri",
  başlıkta sezonun zincir sayısı, figür yalnız konum bağlamı (kopan bağlantı vurgusu ve lejantı
  kapalı), alt not ağa göre (Spearman ≈ 0,15 / 0,16). Yedek paneli hücum fazında kalır.
- **Bulgu — seyreklik:** pres zinciri tabanı takım başına sezonda 20–46 (medyan 33,5; pas ağında
  ~10 000). Liverpool'da 27 zincir; Milner'ın simüle payı −%30, gözlenen −%58 (5 yokluk maçı).
  Birleşik doğrulama geçti ama takım içi yüzdeler küçük sayımlara dayanıyor → yardım metnine ve
  başlığa sayı eklendi. Wyscout SPADL'de ikili mücadelelerin çoğu `tackle` gelmediği için zincir az
  (Faz 1b notu); ticari veri (pres olayları) ile zincir yoğunlaşır.

Açık kararlar:
- Savunma görünümünde figür pas ağı (konum bağlamı); pres zinciri ağının kendisini çizmek ayrı dilim
  (seyrek: takım başına ~30 kenar).
- Atlas'ta API anahtarı yok (pilot için kullanıcı üretmeli); canlı HTTP doğrulaması yerel Parquet
  API ile yapıldı, Atlas verisi servis katmanından okundu.
