# Faz 7f — Maç içi akış: 15 dakikalık dönemler (dal `faz7f-mac-ici-akis`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Faz 7'nin kalan maddesi "maç içi dinamik". İlk,
betimsel dilim: maç sonrası raporuna dönem dönem akış — hangi bölümde kim baskın?

## Kararlar (önerilen varsayılanlar)

- **Motor `match_report` 1.1.0:** `windows` — 15 dakikalık dönemler (0–15 … 75–90, son dönem
  90+ uzatmaları kapsar), her biri takımın standart xT'si ve başarılı pas sayısı. Dakika
  `nf_core.expanded_minutes` (birinci yarı uzatması 45–60 dönemine düşer; raporda yazılır).
- **Koleksiyon / API:** `match_reports` satırlarına `windows`; `TeamMatchReportOut.windows`
  (API 0.13.0, şema + istemci).
- **Web:** maç raporu sayfasında "Maç içi akış" tablosu: dönem × (ev xT, deplasman xT, ev pas,
  deplasman pas); dönemin baskın tarafı (xT'si büyük olan) vurgulu. Grafik yok (tablo yeterli).
- Yeniden üretim + Atlas'a yalnız `match_reports`.

## Görevler

1. Motor `windows` (+ test).
2. `build_profiles` satırı, servis modeli, API sürümü, şema + istemci (+ testler).
3. Web tablosu (+ vitest), görsel kontrol.
4. Yeniden üretim, yayın, doğrulama, `main`'e ff-merge + push.

## İlerleme

- [x] 1: motor 1.1.0 `windows` (+ test).
- [x] 2: satır, servis (`WindowOut`; eski satırda alan yoksa boş liste), API 0.13.0, şema + istemci.
- [x] 3: `flowRows` / `windowLabel` (+ test), "Maç içi akış" tablosu (+ web testi); tablo yalnız
  `windows` doluysa görünür.
- [ ] 4: **yeniden üretim bekliyor** — `build_profiles` koşusu sistem belleği azaldığı için Claude Code
  tarafından durduruldu (komut hatası değil; sonuç dosyaları bozulmadı, önceki üretim duruyor).
  Kod `main`'e birleştirildi (geriye uyumlu). Yapılacak:
  `PYTHONIOENCODING=utf-8 uv run python -m nf_pipelines.build_profiles` →
  `uv run python -m nf_pipelines.publish_results --collection match_reports`.

## Sonuçlar ve bulgular

- Kod tamam ve testli; panelde akış tablosu yeniden üretimden sonra görünecek.
- Not: birinci yarı uzatması 45–60 dönemine düşer (genişletilmiş dakika); sayfada yazılı.
