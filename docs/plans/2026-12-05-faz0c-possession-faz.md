# Faz 0c — Possession ve Faz Etiketleme

> Gece yol haritası Blok 3. Üst plan: `docs/plans/2026-12-05-gece-yol-haritasi.md`.

**Amaç:** Her kanonik aksiyona `possession_id` ve `phase` atamak. Kural tabanlı, saf, parametreli ve versiyonlu bir zenginleştirici olacak. Mimari: "Faz etiketleme kanonik katmanda bir kez yapılır, tüm modüller aynı tanımı kullanır."

**Paket:** `packages/nf_enrich/` (→ yalnızca `nf_core`). Modüller: `nf_enrich/registry.py` (`enrichers = Registry(...)("enricher")`) ve `nf_enrich/phases.py`.

## Kurallar (v1.0.0, `PhaseRules` ile parametreli)

**Possession (topa sahip olma zinciri),** maç içinde 0'dan artan sayaçla atanır. Yeni possession şu durumlarda başlar:
1. Dönem değişince (`period_id`).
2. Duran top başlangıcında, aynı takım olsa bile. Duran top türleri: `throw_in, freekick_*, corner_*, goalkick, shot_freekick, shot_penalty`.
3. Diğer takım aksiyon yapınca. **İstisna:** topu almayan müdahaleler possession'ı bitirmez. Bunlar `foul` ve sonucu `fail` olan `tackle / interception / bad_touch / take_on`. Bu aksiyonlar rakibin süren possession'ına dahil edilir.

**Faz,** aksiyonu yapan takımın gözünden belirlenir. İlk uyan kural geçerlidir:
1. **SET_PIECE:**
   - Duran top aksiyonunun kendisi.
   - Korner veya serbest vuruşla başlayan possession'da, başlangıçtan sonraki `set_piece_seconds` (7 sn) içindeki aksiyonlar.
2. **Savunma tarafı:** aksiyon rakibin possession'ı içinde (istisna müdahaleler) veya top kazanma aksiyonu ise (yeni possession'ı başlatan savunma türü: `tackle, interception, clearance, keeper_*`). Bu aksiyonlar rakip possession'ının yaşına göre ayrılır:
   - **TRANSITION_TO_DEFENCE:** rakip possession'ı açık oyunda top kazanılarak başlamış ve yaşı ≤ `transition_seconds` (10 sn). Bu, topu kaybettikten hemen sonraki karşı-prestir.
   - **DEFENCE:** diğer durumlar.
3. **TRANSITION_TO_ATTACK:** possession açık oyunda top kazanılarak başlamış ve aksiyon başlangıçtan sonraki `transition_seconds` içinde.
4. **BUILD_UP:** aksiyonun başlangıç noktası kendi yarı sahasında (`start_x < 52.5`; her takım soldan sağa hücum eder).
5. **ATTACK:** diğer durumlar.

Dönem başlangıcındaki (santra) possession açık oyunda kazanılmış sayılmaz.

## Arayüz

- `assign_possessions(actions) -> list[PossessionInfo]`: her aksiyon için possession kimliği, sahibi, başlangıç türü ve zamanı.
- `label_phases(actions, rules) -> list[Phase]`
- `enrich_match(md, rules=PhaseRules()) -> MatchData`: kayıtlı ad `possession_phase`, sürüm 1.0.0.
- `nf_pipelines.load_wyscout_open` yazmadan önce `enrich_match` uygular.

## Testler

- Oyuncak aksiyon dizileri her kuralı ayrı ayrı test eder: takım değişimi, başarısız müdahale istisnası, faul, duran top, dönem değişimi, geçiş penceresi, karşı-pres, yarı saha sınırı.
- **Gerçek veri makullük kontrolü:** her aksiyonun fazı ve possession'ı dolu; maç başına possession sayısı makul (~150–350); hiçbir faz %0 değil.
- import-linter: `nf_enrich` → yalnızca `nf_core` (adaptör, depo ve iş akışı import edilmez).

## Sonuç (uygulama sonunda doldurulur)

**Durum: tamamlandı (2026-12-05 gece).** Uygulama sırasında gerçek veriye göre iki kural değişti:

1. **Kontrolsüz tek dokunuş possession'ı bitirmez.** Rakibin başarısız aksiyonundan hemen sonra top yine possession sahibindeyse (duran top dahil) possession sürer.
   - Bu kural olmadan maç başına ~350 possession vardı, tek aksiyonlu possession oranı %34'tü.
   - Kural eklenince: maç başına ort. 282 possession (205–351), ort. 4,5 aksiyon, medyan süre 4,8 sn, tek aksiyonlu oranı %20.
2. **Geçiş penceresi 10 sn yerine 5 sn** (karşı-pres "5 saniye kuralı"). 10 sn'de aksiyonların %40'ı hücuma geçiş sayılıyordu.

Premier Lig 17/18 faz dağılımı (v1.0.0). Faz 1c'deki yön düzeltmesinden sonra yeniden ölçüldü; ilk ölçümde deplasman aksiyonları ters yöndeydi, bu yüzden build_up %25,6, attack %28,2 çıkmıştı:

| Faz | Pay |
| --- | --- |
| attack | %31,7 |
| transition_to_attack | %24,7 |
| build_up | %22,1 |
| set_piece | %10,2 |
| defence | %9,3 |
| transition_to_defence | %2,0 |

**Not:** Savunma fazlarının payı düşük, çünkü olay verisinde savunma aksiyonu az (top kesme, müdahale, faul). Hücuma geçiş payı ise kısa possession'lar yüzünden hâlâ yüksek. Bu parametreler Faz 3 doğrulama altyapısıyla kalibre edilmeli.
