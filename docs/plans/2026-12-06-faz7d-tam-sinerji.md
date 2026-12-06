# Faz 7d — Tam sinerji: savunma bileşeni ve kalıcılık sınaması (dal `faz7d-sinerji`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Faz 7 maddesi "tam sinerji motoru". Temel motor
(Faz 4) yalnız hücum ikililerini (paslaşma + üçgen, ortak 90 dk başına) ölçüyor; docstring savunma
kenarlarını bu faza bırakmış. Sinerji iddiası "bu ikili birlikte iyi çalışıyor" → önce ölçünün
**ikiliye özgü ve kalıcı** olup olmadığı sınanmalı.

## Kararlar (önerilen varsayılanlar, ölçümden önce sabit)

- **Motor 1.1.0:** `PairSynergy.press_per90` (varsayılan 0). `phase_group=out_of_possession` →
  ikililer pres zincirinden (`defensive_chain`, iki yön toplamı, ortak 90 dk başına), skor = takım
  içi yüzdelik. Hücum davranışı değişmez.
- **Kalıcılık sınaması** (`validate_synergy`): her takımın maçları tarih sırasıyla tek/çift iki
  yarıya ayrılır; her yarıda sinerji (ortak ≥ 270 dk). İki yarıda da bulunan ikililerde ham oranın
  (hücum: `passes_per90`, savunma: `press_per90`) yarı-yarı Spearman ρ'su, üç lig birleşik.
- **Mevki karıştırıcısı:** stoper–stoper doğal olarak çok paslaşır → ham ρ mevkiden şişer. Asıl
  ölçü **mevki çifti artığı**: her yarıda ikilinin oranından aynı kaba mevki çiftinin (ör. DF–MD)
  ortalaması çıkarılır.
- **Önceden konan kural (bileşen başına):** artık ρ ≥ 0,30 ve %95 bootstrap alt sınırı > 0 →
  "ikiliye özgü kalıcı" (ürüne aday). Geçmezse bileşen yalnız betimsel kalır. Ham ρ bilgi amaçlı.

## Görevler

1. `nf_engines.synergy` savunma bileşeni (+ testler).
2. `nf_validation.synergy_stability` (artık, ρ, bootstrap) (+ testler).
3. `nf_pipelines.validate_synergy` (+ test), gerçek veri koşusu, kural.
4. Doğrulama, CLAUDE.md, `main`'e ff-merge + push.

## İlerleme

- [ ] 1
- [ ] 2
- [ ] 3
- [ ] 4

## Sonuçlar ve bulgular

(faz sonunda)
