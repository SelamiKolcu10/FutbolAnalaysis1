# Faz 1b — Graf Kurucular

> Gece yol haritası Blok 5. Üst plan: `docs/plans/2026-12-05-gece-yol-haritasi.md`.

**Amaç:** Kanonik `MatchData` listesinden ortak `Graph` üreten, registry'ye kayıtlı dört kurucu yazmak ve bunları gerçek ligde çalıştırmak.

## Kararlar

- **Saha grid'i `nf_core/pitch.py`'de** (plan `nf_enrich` diyordu). Gerekçe: import kuralları `nf_graph → nf_enrich`'i yasaklıyor. Grid, farklı takımlardaki oyuncuları karşılaştırmayı sağlayan ortak dil; çekirdeğe ait, saf bir kavram.
  - `PitchGrid(columns=6, rows=4)` (≈17,5 × 17 m hücreler) ve `zone_of(x, y) -> "z{col}_{row}"`.
  - Kanonik yön soldan sağa olduğu için bölge her takım için "kendi kalesinden uzaklık" anlamı taşır.
- **Kurucu imzası:** `build(matches: Sequence[MatchData], *, team_id: str | None, phases: Iterable[Phase] = (), **params) -> Graph`.
  - Kayıt: `@builders.register(ad, requires={...}, version=...)`.
  - Kart; kapsamı (`match` veya `matches`), maç kimliklerini, takımı, fazları, ağırlık tanımını ve parametreleri taşır.
- **Pas türü aksiyonlar:** `pass, cross, throw_in, freekick_short, freekick_crossed, corner_short, corner_crossed, goalkick`.
  - **Alıcı:** sonucu `success` olan pastan sonraki ilk aksiyonu aynı dönemde aynı takımdan yapan oyuncu (SPADL kuralı).
- **Faz filtresi:** aksiyonun `phase` alanı. Aksiyonu yapan takımın gözünden.

## Kurucular (`packages/nf_graph/src/nf_graph/builders/`)

| Ad | Düğüm | Kenar | Ağırlık |
| --- | --- | --- | --- |
| `pass_network` | oyuncu (öznitelik: ort. konum, aksiyon sayısı, pas sayısı) | passer → alıcı | başarılı pas sayısı |
| `player_zone` | oyuncu + bölge, yönsüz, iki parçalı | oyuncu – bölge | seçilen ilişkilerin toplamı (`pass_origin`, `reception`, `defensive`); öznitelikte ilişki başına sayı |
| `defensive_chain` | oyuncu | A → B: A, rakip possession'ında savunma aksiyonu yaptı ve `window_seconds` (5 sn) içinde takım arkadaşı B topu kazandı | zincir sayısı |
| `zone_flow` | bölge | topun bölgeden bölgeye taşınması (başarılı pas + top sürme) | sayı |

- **Yardımcı:** `pair_minutes(matches, team_id)` iki oyuncunun birlikte sahada kaldığı dakikaları verir; `normalize_per_90` için kullanılır.
- **Depo:** `CanonicalParquetStore.iter_match_data()` tabloları bir kez okur ve maç başına gruplar. Böylece 380 maçta tek tek filtre gerekmez.

## Testler

- Oyuncak `MatchData` üzerinde her kurucu için elle sayılmış kenarlar, faz filtresi, takım filtresi ve kart alanları.
- `pair_minutes` için örtüşen dakikalar.
- Gerçek veri (`real_data`): 20 takımın sezonluk pas ağı kurulur; her takımda ≥ 11 düğüm; kenar ağırlık toplamı başarılı pas sayısıyla tutarlı.

## Sonuç (uygulama sonunda doldurulur)

**Durum: tamamlandı (2026-12-05 gece).** 11 birim test + 3 gerçek veri testi.

- Premier Lig 17/18'de 20 takımın sezonluk pas ağı kuruluyor. Her takımda ≥ 11 oyuncu düğümü var; kenar toplamı başarılı pasların %80–100'ü (alıcısı bulunamayan paslar hariç). Lig çapında `player_zone` grafında 400+ oyuncu ve 24 bölge var.
- `read_all_match_data`: tüm lig (380 maç, 484 bin aksiyon) 5,7 sn'de okunuyor.
- **Pres zinciri seyrek:** takım başına sezonda 26–58 zincir.
  - Neden: socceraction'ın Wyscout → SPADL dönüşümü savunma ikili mücadelelerinin çoğunu düşürüyor (sezonda yalnızca 3.350 `tackle`, 33.869 `interception`).
  - Ara çözüm: rakip possession'ı içinde kalma şartı kaldırıldı (ikinci top kazanmaları da sayılıyor).
  - Kalıcı çözüm (sonraki iş): Wyscout adaptöründe "Ground defending duel" olaylarını `tackle` olarak korumak veya 360/takip verisi (Faz 6).
