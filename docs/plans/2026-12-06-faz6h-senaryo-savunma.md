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

- [ ] 1
- [ ] 2
- [ ] 3
- [ ] 4
- [ ] 5

## Sonuçlar ve bulgular

(faz sonunda)
