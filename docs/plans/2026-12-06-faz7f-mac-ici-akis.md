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
- [x] 4: Tam `build_profiles` koşusu bellek darlığında Claude Code tarafından durdurulmuştu (sonuç
  dosyaları bozulmadı). Hafif yol eklendi: `build_match_reports` (yalnız `match_reports`, lig lig;
  rol/benzerlik yok) — bellek ölçüldü (5,3 GB boş), ön planda 2 dk 36 sn: 2 132 satır, her biri 7
  dönem; Atlas'a 2 132 belge. Edge 1280 / 390 px: taşma 0. Doğrulama + `main`'e ff-merge + push.

## Sonuçlar ve bulgular

- Örnek (Liverpool 4–0 Brighton): Liverpool 15–45 arası baskın (xT 1,10 ve 1,04), Brighton'ın en
  yüksek dönemi 30–45 (0,15).
- Not: birinci yarı uzatması 45–60 dönemine düşer (genişletilmiş dakika); sayfada yazılı.
