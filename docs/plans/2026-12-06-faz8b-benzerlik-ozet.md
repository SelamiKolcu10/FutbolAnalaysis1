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

- [x] 1 `PoolDigest` (`of`, `merge`), `SampleSpace.from_digest`, `similar_players_many_digest`;
  `nf_engines.common.eligible_players` / `data_version_of_ids` (ortak); eşdeğerlik testleri.
- [x] 2 `build_profiles`: lig işlendikten sonra özet, maç nesneleri bırakılır; `similar_results` ve
  `other_league_results` maç alan sarmalayıcı olarak kaldı (testler yeni yolu sınar).
- [x] 3 gerçek veri + bellek, `main`'e birleştirme.

## Sonuçlar

Gerçek veri (ligler tek tek yüklenip özetlendi, mevcut yayınla satır satır karşılaştırma):

| koleksiyon | özet yolu | eski yol | sonuç |
|---|---|---|---|
| `similar` | 2 736 | 2 736 | **aynı** |
| `similar_other_leagues` | 2 775 | 2 775 | **aynı** |

Benzerlik hesabı (3 lig) tepe belleği **1,53 GB**; önceki yolda yalnız üç ligin maç nesneleri
~3,7 GB kalıcı tutuluyordu. Faz 8a (okuma tepe belleği −%64) ile birlikte `build_profiles` artık
tek ligin belleğiyle çalışır.

Ek (Faz 8c): `build_profiles.main` için uçtan uca test (sentetik iki lig): tüm koleksiyonlar yazılır,
özet yolundan gelen `similar` satırları doğrudan maç yoluyla birebir aynı. Gerçek verinin tam
koşusu otomatik izin denetiminde engellendi (daha önce sistemce durdurulmuş işi yeniden başlatma);
kullanıcı onayı bekliyor.
