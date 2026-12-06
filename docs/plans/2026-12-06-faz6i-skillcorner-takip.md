# Faz 6i — SkillCorner açık takip verisi adaptörü (dal `faz6i-skillcorner-takip`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Faz 6 çıkış koşulunun ikinci yarısı: "açık takip
verisinde pilot analiz". Lisans taraması: Metrica örnek verisinde lisans yok (tüm hakları saklı →
kullanılmaz); **SkillCorner Open Data MIT lisanslı** (atıf rica ediliyor), A-League 2024/25'ten 20 maç
yayın görüntüsü takip verisi, 10 fps, oyuncu kimlikli (~%97 doğru kimlik, sağlayıcı notu). Bu fazda
adaptör + kanonik takip tablosu; MarkingBipartite (kim kimi tutuyor) sonraki dilim (6j).

## Kararlar (önerilen varsayılanlar)

- **Ham veri:** `data/raw/skillcorner/` (depo yerleşimi: `matches.json`,
  `matches/<id>/<id>_match.json`, `..._tracking_extrapolated.jsonl`). Takip dosyaları Git LFS
  (~90 MB/maç); `media.githubusercontent.com`'dan indirilir, LFS işaretçisindeki sha256 ile
  doğrulanır. Olay dosyaları (dynamic events, phases of play) bu fazda alınmaz.
- **Kanonik model `TrackingPoint`:** `match_id, frame, period_id, time_seconds` (dönem içi sn,
  `Action` ile aynı), `player_id` (None = top), `team_id`, `x, y`, `detected`,
  `possession_team_id`. Tablo `tracking`, `MatchData.tracking`, yetenek `TRACKING`.
- **Çerçeve:** maç çerçevesi = **ev sahibi soldan sağa hücum eder** (iki dönemde de;
  `home_team_side` ile çevrilir), y = 0 ev sahibinin sağ taç çizgisi; saha 105 × 68'e ölçeklenir.
  Deplasman takımının kendi çerçevesi için x → 105 − x, y → 68 − y (tüketici çevirir). Takip
  karesinde iki takım birlikte olduğu için olaylardaki "her takım kendi çerçevesinde" kuralı yerine
  tek maç çerçevesi seçildi.
- **Örnekleme:** 1 fps (dönem başından itibaren her 10. kare) — MarkingBipartite için yeterli,
  depolama ~140 bin satır/maç. `--fps` ile değiştirilebilir (1, 2, 5, 10).
- **Kadro:** `match.json` oyuncuları → `Appearance` (başlangıç/bitiş saatinden genişletilmiş
  dakika; mevki `player_role.position_group` → GK/DF/MD/FW); takip satırındaki her oyuncu kadroda
  olmalı.
- **Kimlik:** `skillcorner:<id>` (ADR 0002). **Kiracı:** `skillcorner_open`.
- **Lisans:** MIT → ticari ✓, yeniden dağıtım ✓, atıf "SkillCorner Open Data
  (github.com/SkillCorner/opendata)".
- **Bellek:** maçlar tek tek dönüştürülür ve maç başına parça yazılır (önceki koşuda sistem belleği
  azalmıştı).

## Görevler

1. `nf_core`: `TrackingPoint` + `MatchData.tracking` doğrulaması (+ testler).
2. `nf_storage`: `tracking` tablosu, okuma, yetenek içerikten (+ testler).
3. `nf_adapters.skillcorner`: `ids`, `license`, `raw`, `convert`, `download` (+ sentetik testler:
   yön çevirme, ölçek, örnekleme, kadro).
4. `nf_pipelines.load_skillcorner_open` (+ test).
5. Gerçek veri: indir, yükle; gerçek veri testleri (maç sayısı, kare başına ~22 oyuncu, kaleciler
   kendi kalelerinde: ev sahibi kalecisi x < 30, deplasman kalecisi x > 75 iki dönemde de,
   sahiplik takımı payı, kadro sözleşmesi).
6. Doğrulama, CLAUDE.md, `main`'e ff-merge + push.

## İlerleme

- [x] 1: `TrackingPoint` (top = `player_id` None; takımsız oyuncu / takımlı top reddedilir),
  `MatchData.tracking` (yetenek, aynı maç, takım maçta, oyuncu kadroda).
- [x] 2: `tracking` tablosu; `read_match_data` dahil eder, `read_all_match_data(with_tracking=True)`
  isteğe bağlı.
- [x] 3: `nf_adapters.skillcorner` (`ids`, `license`, `raw`, `convert`, `download` + sha256); 4 test.
- [x] 4: `load_skillcorner_open` (maç başına parça; takım/oyuncu bir kez) + 2 test.
- [x] 5: 20 maç indirildi (1,7 GB, ~0,9 MB/s), yüklendi (33 sn): 623 kadro kaydı, 2 022 160 takip
  satırı (1 fps). `test_skillcorner_real.py` 4 test geçti.
- [x] 6: pytest, real_data, ruff, mypy, lint-imports; CLAUDE.md; `main`'e ff-merge + push.

## Sonuçlar ve bulgular

- **Yön sözleşmesi tutuyor:** ev sahibi kalecisi iki yarıda da ort. x ≈ 13,6, deplasman ≈ 91,1
  (maç çerçevesi). Kare başına medyan 22 oyuncu.
- **Kalite:** oyuncu konumlarının %57'si görüntüde algılanmış, %43'ü sağlayıcı tahmini (yayın
  görüntüsü dışı); sahiplik takımı karelerin %71'inde biliniyor. Sağlayıcı: kimliklerin ~%97'si doğru.
- **Sağlayıcı biçim farkı:** bazı maçlarda `playing_time.sequences` yok, yalnız `by_period` →
  ikisi de destekleniyor (ilk gerçek deneme kadroyu boş çıkarmıştı).
- **y yönü varsayımı:** standart eksen (+y, +x'e hücum edenin solu) varsayıldı; olayla doğrulanmadı
  (bu fazda SkillCorner olayları alınmadı). Kaleci/x sözleşmesi doğrulandı.
- **Lisans:** Metrica örnek verisinde lisans yok → kullanılmadı.

Açık kararlar / sonraki dilim:
- **Önerilen 6j:** MarkingBipartite (kim kimi tutuyor) — rakip sahipken savunma oyuncusu ↔ en yakın
  hücum oyuncusu (Macar), saniye ağırlıklı iki parçalı ağ, el değiştirmeler; önceden konan
  akla yatkınlık kuralı (ör. stoperlerin en çok tuttuğu rakip forvet/kanat). Sadece algılanan
  (`detected`) konumlarla duyarlılık.
- SkillCorner dinamik olayları (pas, pres) ayrı adaptör dilimi; y yönünü de doğrular.
