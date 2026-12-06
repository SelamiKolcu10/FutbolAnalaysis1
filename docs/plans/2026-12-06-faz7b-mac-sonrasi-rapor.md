# Faz 7b — Otomatik maç sonrası raporu (dal `faz7b-mac-raporu`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Mimari Faz 7 maddesi "otomatik maç sonrası raporu".
Haftalık canlı akış yok; aynı motor geçmiş Wyscout maçlarında çalışır, pilot kulübün verisi gelince
maç yüklendiği anda koşar.

## Kararlar (önerilen varsayılanlar)

- **Motor `match_report`** (`nf_engines`, saf): bir maç × takım için göstergeler ve takımın **kendi
  sezon dağılımına** göre sapma (diğer maçlar; ortalama, standart sapma, z). Göstergeler:
  - `passes` — başarılı pas sayısı;
  - `action_share` — maçtaki aksiyonların takım payı (topa sahip olma vekili);
  - `xt` — toplam xT katkısı (zenginleştirme değeri);
  - `shots` — şut sayısı;
  - `pass_efficiency` — maç pas ağının küresel verimliliği (topun dolaşımı);
  - `press_chains` — pres zinciri sayısı (Faz 6g; seyrek).
  Sezon tabanı en az 5 başka maç ister; yoksa z tanımsız. **Dikkat çeken** = |z| ≥ 1,5 (sabit,
  betimsel; bir maçta 6 göstergede rastlantıyla ~%13 olasılıkla en az biri işaretlenir — raporda
  yazılır).
- Oyuncular: maçta en çok xT katkısı yapan 3 oyuncu ve maç pas ağında PageRank'i en yüksek oyuncu.
- **İş akışı `match_report --match <id>`**: maçın liginin tüm maçlarını okur, iki takım için rapor,
  `data/out/match_reports/<maç>.md` + ekrana; `--team <id> --last N` ile takımın son N maçı.
  Deney değil, betimleme: deney kaydı yok. Panel/API sonraki dilim (maç listesi uç noktası gerekir).

## Görevler

1. `nf_engines.match_report` (+ testler).
2. `nf_pipelines.match_report` (+ test), gerçek veri örneği.
3. Doğrulama, CLAUDE.md, `main`'e ff-merge + push.

## İlerleme

- [x] 1: `nf_engines.match_report` (6 gösterge, z, dikkat çeken, öne çıkanlar, pas ağı merkezi);
  5 test.
- [x] 2: `nf_pipelines.match_report` (`--match` / `--team --last N`, markdown) + test; gerçek
  örnek (~20 sn, lig okuma dahil).
- [x] 3: pytest, ruff, mypy, lint-imports; CLAUDE.md; `main`'e ff-merge + push.

## Sonuçlar ve bulgular

Örnek — Liverpool 4–0 Brighton (2018-05-13), `data/out/match_reports/wyscout_2500092.md`:
Liverpool xT 3,31 (sezon ort. 1,99, z +2,1 **dikkat**), başarılı pas 679 (540, +1,1); öne çıkanlar
Alexander-Arnold, Henderson, Salah; pas ağının merkezi Henderson. Brighton: pas 218 (331, −1,6),
aksiyon payı %33 (%45, −1,7), şut 2 (10, −2,1) — üçü de dikkat çeken.

- **Hata yakalandı:** ilk sürüm ham `Action.xt`'yi topluyordu (başarısız hareketin cezası dahil, net
  değer) → Liverpool sezon ortalaması −0,20 çıktı. Rol profillerindeki standart xT ile aynı tanım
  (yalnız başarılı hareketler) kullanılıyor; test eklendi.
- "Dikkat çeken" oranı (~%13) göstergeler bağımsız ve normal dağılımlı varsayımıyla; göstergeler
  ilişkili (pas–aksiyon payı–ağ verimi) olduğu için gerçek oran farklıdır — raporda betimsel olduğu
  yazılı.

Açık kararlar / sonraki dilim:
- Panel/API: maç listesi uç noktası (`/v1/teams/{id}/matches`) ve maç raporu sayfası; sonuçların
  önceden hesaplanıp yayınlanması (1140 maç × 2 takım) ya da istek anında hesap (API kanonik veriye
  erişmez → önceden hesap gerekir).
- Haftalık otomatik koşu: yeni maç yüklendiğinde rapor üretimi (zamanlayıcı/iş kuyruğu) pilot veri
  akışına bağlı.
