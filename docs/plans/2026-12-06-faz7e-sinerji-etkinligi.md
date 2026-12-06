# Faz 7e — Sinerji etkinliği: birlikte sahadayken takım daha mı tehlikeli? (dal `faz7e-sinerji-etkinlik`)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Faz 7d: hücum sinerjisi (paslaşma oranı) ikiliye
özgü ve kalıcı, ama bu etkileşim **hacmi**. Ürünün "bu ikili birlikte iyi çalışıyor" diyebilmesi
için etkinlik sınanmalı.

## Kararlar (ölçümden önce sabit)

- **Birlikte / ayrı dakikalar:** her maçta iki oyuncunun sahada kaldığı aralıklar (kadro
  `minute_in/out`). Birlikte = ikisi de sahada; ayrı = yalnız biri sahada.
- **Etki:** takımın standart xT'si (yalnız başarılı hareketler) 90 dk başına, birlikte − ayrı.
  Aksiyon dakikası = önceki dönemlerin oynanan süresi + dönem içi süre (adaptörlerin kadro kuralıyla
  aynı); bu hesap `nf_core.expanded_minutes`'e taşınır (zenginleştirme de onu kullanır).
- **İkililer:** hücum sinerjisi ikilileri (ortak ≥ 270 dk), ayrı dakika ≥ 270.
- **Önceden konan kural:** birleşik üç ligde Spearman(sinerji skoru, etki) > 0 ve %95 bootstrap alt
  sınırı > 0 → sinerji etkinlikle ilişkili; ürüne "birlikte iyi" diliyle girebilir. Geçmezse ürün
  dili "en çok etkileşen ikililer" olur (etkinlik iddiası yok).
- **Sınırlama (önceden yazılı):** oyun durumu (skor, rakip) ve rotasyon nedenleri kontrol edilmez;
  "ayrı" dakikalar çoğunlukla oyuncu değişikliği / sakatlık dakikalarıdır.

## Görevler

1. `nf_core.expanded_minutes` (taşıma; `nf_enrich` onu kullanır) (+ test).
2. `nf_validation.synergy_effect` (birlikte/ayrı dakika, xT oranları, korelasyon) (+ testler).
3. `nf_pipelines.validate_synergy --effect` ya da ayrı `validate_synergy_effect` (+ test), gerçek veri.
4. Doğrulama, `main`'e ff-merge + push.

## İlerleme

- [x] 1: `nf_core.match_clock.expanded_minutes` (zenginleştirme aynı adı yeniden dışa aktarır) + test.
- [x] 2: `nf_validation.synergy_effect` (sahada aralıkları, xT önek toplamı, bootstrap); 3 test.
- [x] 3: `validate_synergy_effect` (+ test), gerçek veri (70 sn).
- [x] 4: pytest, ruff, mypy, lint-imports; `main`'e ff-merge + push.

## Sonuçlar ve bulgular

| küme | ikili | ρ(skor, birlikte − ayrı xT/90) [%95] | ort. fark: skor ≥ 0,75 | skor ≤ 0,25 |
|---|---|---|---|---|
| birleşik | 10 129 | **−0,039** [−0,059, −0,020] | −0,015 | +0,006 |
| İngiltere | 3 386 | −0,049 [−0,084, −0,017] | −0,016 | +0,015 |
| Almanya | 3 015 | +0,017 [−0,019, +0,052] | +0,007 | −0,006 |
| İspanya | 3 728 | −0,077 [−0,110, −0,045] | −0,032 | +0,007 |

- **Kural geçmedi (dürüst negatif sonuç):** sinerji (etkileşim hacmi) yüksek ikililer birlikte
  sahadayken takımın xT/90'ı, yalnız biri sahadayken olandan yüksek değil; birleşikte hafif ters.
- **Çekinceler:** ikililer bağımsız değil (aynı oyuncu/takım çok ikilide) → bootstrap aralığı fazla
  dar; "ayrı" dakikalar çoğunlukla geç oyuncu değişikliği (oyun durumu: önde olan takım tempo düşürür)
  ve sakatlık/rotasyon — karıştırıcı kontrol edilmedi. Sonuç "pozitif ilişki kanıtı yok" olarak
  okunmalı, "sinerji zararlı" olarak değil.
- **Önceden yazılan sonuç uygulandı:** ürün dili "en çok etkileşen ikililer"; "birlikte iyi
  çalışıyor" iddiası yok (Faz 7d kalıcılık sonucu geçerli).

Açık kararlar:
- Oyun durumu dengelenmiş bir tasarım (aynı skor durumunda karşılaştırma, maç sabit etkili model)
  ayrı ve önceden kayıtlı deney olur; tek sezonla güç sınırlı.
