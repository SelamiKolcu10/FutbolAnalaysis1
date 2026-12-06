# Faz 6f — Kimliksiz CoverNetwork (dal `faz6f-cover-network`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Faz 6e kuralı geçmedi (kare kimliği sınama 0,592 <
0,70) → önceden yazılan sonuç: CoverNetwork oyuncu başına örtme kenarıyla **kurulmaz**; rakibe çıkan
oyuncu (savunma aksiyonunun aktörü, çapa) bilinir, örtme anonim takım arkadaşı + bölge düzeyinde
ölçülür.

## Kararlar (önerilen varsayılanlar, ölçümden önce sabit)

- **Çıkış (engagement):** takım T'nin oyuncusu A'nın `tackle`, `interception`, `foul` veya
  `clearance` aksiyonu; karesi ve aktör satırı var; A kaleci değil (kadro mevkii GK). Konum = aktör
  satırı (T'nin çerçevesi: kendi kalesi x = 0, y = 34).
- **Bıraktığı alan (örtme noktası) C:** A'dan kendi kale merkezine (0, 34) doğru 8 m geride. A kaleye
  12 m'den yakınsa çıkış sayılmaz (ceza sahası içi savunma ayrı bir durum).
- **Örtme:** C'ye en yakın görünen takım arkadaşı (aktör ve kaleci hariç) ≤ 6 m ise çıkış örtülü.
  Görünmeyen takım arkadaşı örtmüyor sayılır (360 görüş alanı saklanmıyor → ihtiyatlı yön).
- **Graf (`cover_network`, `requires={events, lineups, freeze_frames}`):** iki parçalı, düğümler
  oyuncu (çıkan A) + bölge (`DEFAULT_GRID`); kenar A → örtenin bulunduğu bölge, ağırlık = örtülü
  çıkış sayısı. Oyuncu düğümü öznitelikleri: `engagements`, `covered`, `cover_rate`,
  `median_cover_distance`. Kart parametreleri: 8 m / 6 m / 12 m.
- **Doğrulama (önceden konan kural):** metrik gürültü değil, oyuncuya özgü bir şey ölçüyor mu?
  Tarihe göre tek/çift maç ayrımı; her yarıda ≥ 15 çıkışı olan oyuncularda `cover_rate` yarı-yarı
  Spearman ρ. Kural: oyuncu sayısı ≥ 8 ve ρ ≥ 0,30 → "kararlı" (sonraki dilimde API/panel adayı);
  ρ < 0,30 → "keşif" (yalnız takım düzeyi betimleme raporlanır); oyuncu < 8 → "sonuçsuz".
  Betimleme: genel örtme oranı, çıkış bölgesine göre (savunma / orta / hücum üçte biri).
- **Kapsam:** yalnız `statsbomb_open` (Leverkusen sezonu); sonuç dosyası
  `data/out/validation/faz6f/`, deney kaydı. API/Atlas yayını yok (lisans ticari ✗, kural sonucu
  bekleniyor).

## Görevler

1. `nf_graph.builders.cover_network` (+ sentetik testler: örtülü/örtülmemiş, kaleye yakın atlanır,
   kaleci aktör atlanır, görünmeyen = örtülmemiş, bölge kenarı).
2. `nf_validation.cover`: yarı-yarı güvenilirlik + kural + betimleme (+ testler).
3. `nf_pipelines.validate_cover` (+ test), gerçek veri koşusu, gerçek veri testi (çıkış sayısı,
   örtme oranı aralığı).
4. Doğrulama (pytest, ruff, mypy, lint-imports), CLAUDE.md, `main`'e ff-merge + push.

## İlerleme

- [ ] 1
- [ ] 2
- [ ] 3
- [ ] 4

## Sonuçlar ve bulgular

(faz sonunda)
