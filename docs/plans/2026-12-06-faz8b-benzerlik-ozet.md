# Faz 8b — Benzerlik için lig özeti: üç ligi bellekte tutmadan (dal `faz8b-benzerlik-ozet`)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Faz 8a sonrası `build_profiles` hâlâ üç ligin maç
nesnelerini (~1,2 GB/lig) ligler arası benzerlik için birlikte tutuyor.

## Kararlar

- Benzerlik (SimRank, varsayılan) maç verisinden yalnız toplanabilir şeyler kullanır: oyuncu dakikası,
  takım/mevki sayaçları, oyuncu–bölge ilişki sayıları (faz grubu başına), maç kimlikleri (veri
  sürümü). → `PoolDigest.of(maçlar)` + `PoolDigest.merge` (lig sırası korunur: `Counter` eşitlik
  sırası aynı kalır), `SampleSpace.from_digest`, `similar_players_many_digest`.
- `build_profiles`: her lig işlendikten sonra özeti alınır, maç nesneleri bırakılır; lig içi ve
  ligler arası benzerlik özetlerden. İstatistik vektörü yöntemi (`stats`) özetten kurulamaz →
  açık hata (üretim SimRank kullanır).
- **Doğruluk koşulu:** özet yolu, maç yoluyla birebir aynı sonuç vermeli (sentetik iki lig testi +
  gerçek veride iki lig karşılaştırması).

## İlerleme

- [ ] 1 `PoolDigest` + `SampleSpace.from_digest` + eşdeğerlik testleri
- [ ] 2 `build_profiles` özet yolu
- [ ] 3 gerçek veri eşdeğerliği + bellek ölçümü, `main`'e birleştirme

## Sonuçlar

(faz sonunda)
