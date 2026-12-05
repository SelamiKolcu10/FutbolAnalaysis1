# Faz 3 — Vazgeçilmezlik ve Doğrulama Altyapısı (dal `faz3-vazgecilmezlik`)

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

- [ ] 1. `nf_storage`: tarih kesmeli okuma + `ExperimentLog` (JSONL)
- [ ] 2. `nf_validation/backtest.py`: `history`/`future` kesmesi, düzenli oyuncu, yokluk olayları, gerçek yedek
- [ ] 3. `nf_engines/irreplaceability`: simüle etki (düğüm çıkarma, 4 takım metriği)
- [ ] 4. `nf_engines/irreplaceability`: gözlenen etki (OLS, iç saha + rakip gücü kontrolü)
- [ ] 5. `nf_validation`: simüle ↔ gözlenen Spearman (bootstrap aralığı)
- [ ] 6. `nf_validation`: teknik direktör yedeği Hit@k / MRR (backtest kesmesiyle)
- [ ] 7. İş akışı `validate_irreplaceability` + deney kaydı; üç ligde çalıştır, sonuçları buraya yaz

## Riskler

- Rotasyon ≠ yokluk; az örnek (oyuncu başına 3–10 yok maçı) → oyuncu düzeyinde gözlenen etki
  çok gürültülü. Korelasyonun zayıf çıkması beklenen ve dürüstçe raporlanacak bir sonuç.
- Faz etiketleri kural tabanlı (fit yok), benzerlik xT kullanmıyor → backtest'te sızıntı yok.
