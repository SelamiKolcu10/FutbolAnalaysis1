# Faz 3 — Vazgeçilmezlik ve Doğrulama Altyapısı (UYGULANDI — 2026-12-06, dal `faz3-vazgecilmezlik`)

> Kullanıcı: "Faz 3 ve Faz 4'ü de aynı şekilde başla ve yap" (2026-12-06). Gece yol haritasının
> kuralları geçerli: dal başına iş, görev başına commit, push yok, takılırsam makul varsayılan +
> not. Mimari: `docs/mimari.md` → "Analiz motorları" (2. Irreplaceability) ve "Doğrulama".

**Amaç:** "Giderse ne bozulur?" sorusunu iki yoldan cevaplamak (simüle ve gözlenen etki) ve
motorları geçmişe dönük, sızıntısız test eden altyapıyı kurmak.

**Çıkış koşulu (mimari):** Simüle ve gerçek yokluk etkisi korelasyonu raporlanıyor; teknik
direktör yedeği Hit@k ölçülüyor.

## Kararlar (önerilen varsayılanlar uygulandı; değiştirmek istersen söyle)

1. **Yokluk tanımı.** Sakatlık/ceza verisi yok (Wyscout açık veri). "Düzenli oyuncu" = takımın
   maçlarının ≥ %50'sinde oynamış ve ≥ 900 dk. Bir maçta **yok** = o maçta hiç oynamadı ve maç,
   oyuncunun takımdaki ilk ve son maçı arasında (transfer öncesi/sonrası sayılmaz). **Var** = ilk
   11 ve ≥ 60 dk. Aradaki durumlar (yedekten girdi, erken çıktı) iki gruba da girmez.
   Rotasyon da "yokluk" sayılır; bu, gözlenen etkiyi gürültülü yapar ve rapora not edilir.
2. **Takım metrikleri.** Oyuncu faz grubunun pas ağından çıkarılır. Ölçülen takım metrikleri
   (hepsi 90 dk başına ağ üzerinde):
   - `pass_volume`: toplam başarılı pas (ağ ağırlığı) — **birincil metrik**;
   - `global_efficiency`, `clustering`, `algebraic_connectivity`.
   Simüle etki = (M(G) − M(G − oyuncu)) / M(G).
3. **Gözlenen etki.** Takımın maç başına metriği için OLS: `y = a + b·yok + c·iç_saha + d·rakip_gücü`.
   Etki = −b / ortalama(y) (pozitif = yokken düşüş). Rakip gücü = rakibin sezon maç başı gol
   farkı (kontrol değişkeni; sezon içi sızıntı burada kabul edilebilir). En az 3 yok ve 3 var maç.
4. **Teknik direktör yedeği (gerçek).** Oyuncu yokken: o maçın ilk 11'i ile oyuncunun ilk 11'de
   olduğu bir önceki maçın ilk 11'i karşılaştırılır. Yeni giren tek oyuncu varsa o yedektir.
   Birden çoksa oyuncuyla aynı mevkideki tek yeni oyuncu alınır; değilse olay belirsiz sayılıp
   atlanır. Sıralama, **yalnızca o maçtan önceki veriyle** (backtest kesmesi) kadro içi yapılır.
   Yöntemler: `simrank`, `stats_vector` (benzerlik motoru) ve iki taban (aynı mevki + en çok
   dakika; yalnızca en çok dakika).
5. **Deney kaydı.** MLflow yerine hafif JSONL kaydı (yeni ağır bağımlılık yok):
   `data/experiments/<kiracı>/runs.jsonl`. Her satır: çalışma kimliği, zaman, deney adı, veri
   sürümü, motor sürümleri, parametreler, metrikler. Gerekirse sonra MLflow'a taşınır.

## Paket ve sınırlar

- `nf_engines/irreplaceability/`: motor (simüle + gözlenen). `nf_graph`, `nf_core`, `numpy`.
- `nf_validation/backtest.py`: tarih kesmesi (`history`, `future`), `AbsenceEvent` ve gerçek yedek
  tespiti. `nf_validation/irreplaceability_check.py`: Spearman + bootstrap aralığı.
  `nf_validation/manager_replacement.py`: Hit@k ve MRR.
- `nf_storage`: `read_all_match_data(..., before=)` (kesme veri katmanında) ve `ExperimentLog`.
- `nf_pipelines/validate_irreplaceability.py`: üç lig, `data/out/validation/<lig>/` + deney kaydı.

## Görevler

- [x] 1. `nf_storage`: tarih kesmeli okuma + `ExperimentLog` (JSONL)
- [x] 2. `nf_validation/backtest.py`: `history`/`future` kesmesi, düzenli oyuncu, yokluk olayları, gerçek yedek
- [x] 3. `nf_engines/irreplaceability`: simüle etki (düğüm çıkarma, 4 takım metriği)
- [x] 4. `nf_engines/irreplaceability`: gözlenen etki (OLS, iç saha + rakip gücü kontrolü)
- [x] 5. `nf_validation`: simüle ↔ gözlenen Spearman (bootstrap aralığı)
- [x] 6. `nf_validation`: teknik direktör yedeği Hit@k / MRR (backtest kesmesiyle)
- [x] 7. İş akışı `validate_irreplaceability` + deney kaydı; üç ligde çalıştır, sonuçları buraya yaz

## Riskler

- Rotasyon ≠ yokluk; az örnek (oyuncu başına 3–10 yok maçı) → oyuncu düzeyinde gözlenen etki
  çok gürültülü. Korelasyonun zayıf çıkması beklenen ve dürüstçe raporlanacak bir sonuç.
- Faz etiketleri kural tabanlı (fit yok), benzerlik xT kullanmıyor → backtest'te sızıntı yok.

## Sonuçlar (2026-12-06)

### Uygulanan

| Görev | Nerede |
| --- | --- |
| Tarih kesmesi, deney kaydı | `nf_storage/canonical.py` (`read_all_match_data(before=)`), `nf_storage/experiments.py` (`data/experiments/<kiracı>/runs.jsonl`) |
| Vazgeçilmezlik motoru | `nf_engines/irreplaceability/` (müsaitlik, simüle + gözlenen etki) |
| Backtest, gerçek yedek | `nf_validation/backtest.py` |
| Simülasyon ↔ gerçek | `nf_validation/irreplaceability_check.py` |
| Teknik direktör yedeği | `nf_validation/manager_replacement.py` |
| İş akışı | `uv run python -m nf_pipelines.validate_irreplaceability --competition wyscout:364` → `data/out/validation/<lig>/irreplaceability.{md,json}` |

### Simüle ↔ gözlenen yokluk etkisi (hücum fazı, Spearman)

Düzenli oyuncular (≥ maçların %50'si, ≥ 900 dk), en az 3 yok ve 3 var maçı. Oyuncu başına
medyan 7 yokluk maçı.

| Lig | Oyuncu | pass_volume | global_efficiency | clustering | algebraic_connectivity |
| --- | ---: | --- | --- | --- | --- |
| Premier League | 211 | +0.17 [+0.04, +0.31] | +0.18 [+0.06, +0.32] | +0.13 [−0.00, +0.27] | +0.16 [+0.02, +0.29] |
| Bundesliga | 201 | +0.08 [−0.07, +0.22] | +0.07 [−0.09, +0.21] | +0.12 [−0.02, +0.25] | +0.10 [−0.04, +0.24] |
| La Liga | 232 | +0.23 [+0.10, +0.36] | +0.22 [+0.10, +0.35] | +0.04 [−0.11, +0.17] | +0.02 [−0.11, +0.15] |
| **Üçü birlikte** | 644 | **+0.16 [+0.08, +0.24]** | **+0.15 [+0.07, +0.23]** | +0.09 [+0.01, +0.17] | +0.10 [+0.03, +0.18] |

**Çıkış koşulu (korelasyon raporlanıyor): sağlandı.** Korelasyon pozitif ve birleşik örneklemde
anlamlı (p < 0.001), ama zayıf. Simülasyon "kim önemli"yi kabaca sıralıyor; tek oyuncunun gerçek
etkisini tahmin etmek için güvenilir değil. Nedenler: yokluğun çoğu rotasyon (zayıf rakiplere karşı
dinlendirme), yokluk maçı az (medyan 7), simülasyon yedeğin geldiğini hesaba katmıyor (yedek
etkisi Faz 4 Fit motorunun işi). Ürün dilinde: simüle etki "potansiyel bağımlılık" olarak
sunulmalı, gerçekleşen etki iddiası olarak değil.

### Teknik direktör yedeği (kesmeli; havuz = son ilk 11 dışındaki oyuncular)

| Yöntem | PL Hit@1 / MRR | Bundesliga Hit@1 / MRR | La Liga Hit@1 / MRR |
| --- | --- | --- | --- |
| simrank | 0.352 / 0.540 | 0.263 / 0.440 | 0.318 / 0.496 |
| stats_vector | 0.339 / 0.540 | 0.260 / 0.443 | 0.335 / 0.510 |
| position_simrank (önce mevki, sonra benzerlik) | 0.467 / 0.666 | 0.459 / 0.649 | 0.424 / 0.631 |
| minutes (taban) | 0.162 / 0.380 | 0.212 / 0.400 | 0.189 / 0.394 |
| position_minutes (taban) | **0.511 / 0.692** | **0.470 / 0.666** | **0.492 / 0.680** |
| rastgele | 0.099 | 0.089 | 0.088 |

Olay sayısı 752 / 623 / 798; belirsiz olaylar (birden çok yeni oyuncu, mevkiyle çözülemeyen) atlandı.
**Çıkış koşulu (Hit@k ölçülüyor): sağlandı.**

### Önemli bulgular

1. **Hocalar mevki ve hiyerarşiyle değiştiriyor.** "Aynı mevki + en çok dakika" tabanı en iyi
   sonuç veriyor. Mevki içinde benzerlik, dakikadan biraz daha kötü (MRR farkı ≈ 0.02–0.05).
   Rol benzerliği mevkisiz tek başına rastgeleden 3–4 kat iyi, ama hocanın kararını açıklamakta
   mevki bilgisinden zayıf. Bu test "hocayı tahmin etmeyi" ölçüyor, "en iyi yedeği" değil.
   Sonuç: kadro içi yedek önerisinde mevki filtresi ve kadro hiyerarşisi (dakika) birinci
   sinyal olmalı; benzerlik/uyum bunun üstüne açıklama ve sıralama katmanı (Faz 4 öneri
   orkestrasyonu varsayılan olarak aynı mevki filtresiyle çalışır).
2. **İlk ölçüm hatası düzeltildi.** İlk sürümde aday havuzu önceki ilk 11'i de içeriyordu; gerçek
   yedek tanım gereği onlardan biri olamayacağı için dakika tabanı haksız biçimde cezalanıyordu
   (Hit@1 0.004). Havuz "son ilk 11 dışındakiler" yapıldı (bilgi maçtan önce belli, sızıntı yok).
3. **Sızıntı.** Benzerlik ve vazgeçilmezlik xT kullanmıyor, faz etiketleri kural tabanlı; tek
   sızıntı gözlenen etkideki rakip gücü (sezon gol farkı) — kontrol değişkeni olarak kabul edildi.
4. **Deney kaydı** çalışıyor: her doğrulama `data/experiments/public/runs.jsonl`'a satır ekler.
