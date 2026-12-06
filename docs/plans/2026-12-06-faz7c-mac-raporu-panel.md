# Faz 7c — Maç sonrası raporu panelde (dal `faz7c-mac-raporu-panel`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Faz 7b raporu CLI'da üretiyor; Faz 7 çıkışı
"kulüp her hafta rakip raporunu panelden alıyor". API kanonik veriye erişmez → raporlar önceden
hesaplanıp sonuç koleksiyonuna yazılır.

## Kararlar (önerilen varsayılanlar)

- **Toplu motor `match_reports(matches)`:** her (maç, takım) göstergesi bir kez hesaplanır, sezon
  tabanı önbellekten (tek tek `match_report` ile aynı sonuç — test eder). 3 lig ≈ 2 280 rapor.
- **Koleksiyon `match_reports`** (maç × takım satırı; adlarla): `build_profiles`'a eklenir (diğer
  koleksiyonlarla aynı yayın yolu; Parquet + `--backend mongo` / `publish_results`).
- **Servis + API 0.12.0:** `GET /v1/teams/{id}/matches` (tarih, rakip, skor, iç saha, dikkat çeken
  sayısı; yeni → eski) ve `GET /v1/matches/{id}/report` (iki takımın raporu; yoksa 404).
- **Web:** takım sayfasında "Maçlar" bağlantısı → `/teams/:id/matches` listesi; `/matches/:id`
  maç raporu sayfası (iki takım yan yana / mobilde alt alta; gösterge tablosu, z, dikkat işareti,
  öne çıkanlar). Betimsel uyarı metni sayfada.
- Atlas'a yayın: yalnız `match_reports`.

## Görevler

1. `match_reports` toplu motor (+ eşdeğerlik testi).
2. `build_profiles` → `match_reports` satırları (+ test).
3. `nf_services` + API (+ testler), OpenAPI + `gen:api`.
4. `@nf/domain` + web sayfaları (+ vitest), görsel doğrulama.
5. Üretim (Parquet + Atlas), doğrulama, `main`'e ff-merge + push.

## İlerleme

- [ ] 1
- [ ] 2
- [ ] 3
- [ ] 4
- [ ] 5

## Sonuçlar ve bulgular

(faz sonunda)
