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

- [x] 1: `nf_graph.builders.cover_network` + `cover_engagements`; 5 sentetik test.
- [x] 2: `nf_validation.cover` (yarı-yarı ρ, karar, üçte bir betimlemesi); 4 test.
- [x] 3: `nf_pipelines.validate_cover` (+ 2 test); gerçek veri koşusu; gerçek veri testi.
- [x] 4: pytest, real_data, ruff, mypy, lint-imports; CLAUDE.md; `main`'e ff-merge + push.

## Sonuçlar ve bulgular

Gerçek veri (31 kareli maç, iki takımın tüm çıkışları; odak Leverkusen):

| küme | çıkış | örtme | savunma 1/3 | orta 1/3 | hücum 1/3 |
|---|---|---|---|---|---|
| tümü | 2780 | 0,58 | 0,59 (1296) | 0,59 (1112) | 0,53 (372) |
| Leverkusen | 1199 | 0,56 | 0,55 | 0,57 | 0,56 |
| rakipler | 1581 | 0,59 | 0,61 | 0,60 | 0,50 |

- **Kural geçti:** her yarıda ≥ 15 çıkışı olan 13 oyuncu, `cover_rate` yarı-yarı ρ = **0,85** →
  `stable`.
- **Önemli karıştırıcı (yorum):** oran büyük ölçüde **hat derinliğini** ölçüyor. Stoperler son hat
  olduğu için az örtülüyor (Tah 0,30, Tapsoba 0,38, Kossonou 0,43, Hincapié 0,45, Stanišić 0,33),
  orta saha ve hücumcular çok (Xhaka 0,73, Palacios 0,71, Wirtz 0,76, Hofmann 0,80). Kural
  kararlılığı sınıyor, "mevkiden öte oyuncuya özgü" olup olmadığını değil (kural tasarımı eksikti).
- **Sonradan teşhis (karar değişmez):** kaba mevki (DF/MD) ortalaması her yarıda çıkarıldıktan sonra
  ρ = 0,74 (13 oyuncu: 7 DF, 6 MD). Ama kaba DF stoper ile kanat bekini (Grimaldo 0,62, Frimpong
  0,59) birlikte tutuyor, yani artığın bir kısmı hâlâ rol derinliği.
- Hücum üçte birinde örtme rakiplerde düşük (0,50; önde çıkan oyuncunun arkası daha az kapalı),
  Leverkusen'de düşmüyor (0,56): önde baskıda arkası daha sık kapalı — takım düzeyinde tek ilginç fark,
  ama tek takımla genellenemez.

Açık kararlar / sonraki dilim:
- **API/panel yayını yok:** StatsBomb lisansı (ticari ✗) ve karıştırıcı nedeniyle. Kulübün kendi
  360/takip verisi gelirse aynı kurucu çalışır.
- **Önerilen sonraki deney (önceden kayıtlı):** "beklenene göre örtme" (cover over expected): çıkış
  konumu + ince mevki (merkez/kenar, Faz 4b) için beklenen oran; artığın yarı-yarı ρ'su ≥ 0,30 ve
  ince mevki başına ≥ 3 oyuncu. Ancak tek takım-sezonla oyuncu sayısı küçük (13) → asıl sınır veri.
- MarkingBipartite takip verisi ister (360'ta rakip kimliği de yok) → pilot kulübün sağlayıcısına
  bağlı.
