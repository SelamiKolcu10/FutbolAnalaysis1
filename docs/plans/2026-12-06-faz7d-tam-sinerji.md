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

- [x] 1: `synergy` 1.1.0 savunma bileşeni (`press_per90`); 2 test.
- [x] 2: `nf_validation.synergy_stability` (mevki çifti artığı, ρ, bootstrap); 3 test.
- [x] 3: `validate_synergy` (+ test), gerçek veri (71 sn, 3 lig).
- [x] 4: pytest, ruff, mypy, lint-imports; CLAUDE.md; `main`'e ff-merge + push.

## Sonuçlar ve bulgular

| bileşen | ikili | ham ρ | artık ρ (kaba mevki) [%95] | karar |
|---|---|---|---|---|
| hücum (paslaşma) | 6 450 | +0,88 | **+0,80** [+0,78, +0,81] | ikiliye özgü kalıcı |
| savunma (pres zinciri) | 120 | +0,60 | **+0,54** [+0,38, +0,67] | ikiliye özgü kalıcı |

Lig lig de üçü geçiyor (savunmada İspanya sınırda: +0,39 [+0,05, +0,65]).

- **Kural geçti, iki bileşende.** Mevki çifti çıkarıldıktan sonra da ikililerin etkileşim oranı
  sezonun iki yarısında tutarlı.
- **Sonradan teşhis (karar değişmez):** ince mevki (merkez/kenar) çifti çıkarıldığında hücum +0,75
  [+0,73, +0,76], savunma +0,48 [+0,31, +0,63] — artığın çoğu kaba/ince rolden gelmiyor. Sol/sağ
  kanat ayrımı yapılmadı (aynı kanattaki bek–kanat ikilileri hâlâ karışabilir).
- **Sınırlama:** kalıcılık, ikilinin **ne kadar etkileştiğini** ölçer; "birlikte iyi oynuyor"
  (etkinlik, sonuç) iddiası değildir. Savunma örneklemi küçük (120 ikili; pres zinciri seyrek).

Açık kararlar / sonraki dilim:
- Ürün: oyuncu/rol kartına "en güçlü ikilileri" (hücum + pres) eklemek; etkinlik iddiası için
  ayrı, önceden kayıtlı deney (ikili birlikte sahadayken takım xT'si vs ayrıyken, dakika
  dengelenmiş).
