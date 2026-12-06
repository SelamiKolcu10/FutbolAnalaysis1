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

- [ ] 1
- [ ] 2
- [ ] 3

## Sonuçlar ve bulgular

(faz sonunda)
