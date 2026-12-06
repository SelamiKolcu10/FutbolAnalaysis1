# Faz 6d — StatsBomb açık veri adaptörü ve 360 donmuş kareleri (dal `faz6d-statsbomb-360`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Pilot maddeleri (giriş/rol, CORS, Atlas ağı,
ticari adaptör) kullanıcı kararı bekliyor. Mimarinin sıradaki fazı **Faz 6 — Savunma derinliği**
(360 ve takip verisi adaptörleri → CoverNetwork, MarkingBipartite). İlk adım karar gerektirmiyor:
açık StatsBomb 360 verisini kanonik katmana almak (`FreezeFrame` mimaride isteğe bağlı varlık,
`Capability.FREEZE_FRAMES` zaten var ama hiçbir adaptör üretmiyor).

## Kararlar (önerilen varsayılanlar)

- **Veri:** StatsBomb açık verisi, 1. Bundesliga 2023/24 (yarışma 9, sezon 281): Leverkusen'in 34
  maçı, hepsinde 360. Kulüp sezonu olduğu için pilot senaryosuna en yakın açık 360 verisi (Dünya
  Kupası 2022 / Euro 2020-24 de var, sonra aynı komutla yüklenebilir). Ham: `data/raw/statsbomb/`
  (açık veri deposu yerleşimi), indirme `nf_adapters.statsbomb.download`.
- **Kanonik model:** `FreezeFramePlayer` (match_id, action_id, teammate, actor, keeper, x, y) —
  karedeki her oyuncu bir satır, tablo `freeze_frames`. Koordinatlar aksiyonu yapan takımın
  çerçevesinde (kanonik yön: o takım soldan sağa, y = 0 sağ taç çizgisi); `teammate` aksiyonu yapan
  takıma göre. `MatchData.freeze_frames`; doğrulama: yetenek beyanı, aynı maç, var olan action_id.
- **360 anonimdir:** karede oyuncu kimliği yok (yalnız teammate/actor/keeper). Oyuncu başına
  CoverNetwork için kimlik çıkarımı (ör. kadro yuvalarına eşleme) ayrı bir araştırma dilimi —
  bu fazda yapılmaz. `visible_area` (görünür alan çokgeni) şimdilik saklanmaz.
- **Kare ↔ aksiyon:** SPADL dönüşümü (socceraction) olayları aksiyonlara çevirir; kare, olayın
  ilk aksiyonuna (`original_event_id`) bağlanır. Aksiyona dönüşmeyen olayların (Ball Receipt,
  Pressure, Carry dışı vb.) kareleri düşer.
- **Kadro:** StatsBomb `lineups` pozisyon aralıklarından (dönem + saat) genişletilmiş maç dakikası;
  Wyscout ile aynı kural: dönem uzunlukları son olaydan, normal süre (45/45/15/15) üstü eklenir.
  Mevki: maçta en uzun oynanan pozisyonun kaba sınıfı (GK/DF/MD/FW).
- **Kimlik:** `statsbomb:<id>` (ADR 0002). Saat dilimi bilinmiyor → `kickoff` yerel saat UTC
  işaretli (backtest kesmesinde saat farkı önemsiz).
- **Lisans:** StatsBomb Public Data User Agreement — atıf zorunlu; ticari kullanım ve yeniden
  dağıtım hukukçu onayına kadar **kapalı** (Transfermarkt ile aynı ihtiyat).
- **Kiracı:** `statsbomb_open` (ayrı). Kiracı lisans izolasyon birimi: `public` kiracısının ticari ✓
  özeti ve mevcut sonuçlar/Atlas değişmez; `build_profiles` varsayılanı ("tüm ligler") etkilenmez.

## Görevler

1. `nf_core`: `FreezeFramePlayer` + `MatchData.freeze_frames` doğrulaması (+ testler).
2. `nf_storage`: `freeze_frames` tablosu; `write_match_data` / okuma / yetenek türetme (+ testler).
3. `nf_adapters.statsbomb`: `ids`, `license`, `raw` (yerel okuyucu), `convert` (yarışma, sezon,
   takım, oyuncu, maç, kadro, aksiyon, kare), `download` (+ sentetik ham veriyle testler).
4. `nf_pipelines.load_statsbomb_open`: dönüştür, faz/possession + xT, `statsbomb_open`'a yaz,
   `datasets` kaydı (+ test).
5. Gerçek veri: yükleme + `tests/integration/test_statsbomb_real.py` (34 maç, kadro sözleşmesi,
   yön sözleşmesi, kare aktörü ≈ aksiyon başlangıcı, rakip kaleci hücum edilen kalede).
6. Doğrulama (pytest, ruff, mypy, lint-imports), CLAUDE.md komut satırı, `main`'e ff-merge + push.

## İlerleme

- [x] 1: `nf_core.FreezeFramePlayer` (aktör takım arkadaşı olmalı, saha sınırları);
  `MatchData.freeze_frames` yetenek / maç / var olan aksiyon doğrulaması.
- [x] 2: `freeze_frames` tablosu; okuma iki yolda da kareleri getirir, `FREEZE_FRAMES` içerikten.
- [x] 3: `nf_adapters.statsbomb` (`ids`, `license`, `raw`, `convert`, `download`); sentetik ham
  maçla 9 test (dakika genişletme, kaba mevki, yön, kare ↔ aksiyon).
- [x] 4: `nf_pipelines.load_statsbomb_open` (+ `frame_coverage`).
- [x] 5: Gerçek veri yüklendi: 34 maç, 1049 kadro kaydı, 80 213 aksiyon, 1 026 201 kare satırı
  (62 140 kareli aksiyon, kare başına ort. 16,5 oyuncu). `test_statsbomb_real.py` 8 test geçti.
- [x] 6: pytest 355 + real_data 21 (Wyscout 13'ü dahil, gerileme yok), ruff, mypy (123),
  lint-imports 10/10.

## Sonuçlar ve bulgular

- **Yön sözleşmesi tutuyor:** aktörün kare konumu ile aksiyon başlangıcı arasındaki fark medyan ve
  p99'da 0,061 m (yalnız StatsBomb hücre merkezi kayması) → kare ve aksiyon aynı çerçevede.
  Rakip kaleci ort. x = 99,9, kendi kalecisi 7,6; iki takımın şutları ort. x > 80; kornerler
  y ≈ 0 (185) ve y ≈ 68 (157) kenarlarından.
- **Sağlayıcı sürüm uyumsuzluğu:** 3/34 maçta (3895158, 3895266, 3895309; 360 dosyası 2025-09-07'de
  yeniden üretilmiş) 360 olay kimlikleri olay dosyasıyla hiç eşleşmiyor. Bu maçlar karesiz yüklendi,
  yetenekleri `freeze_frames` içermiyor, hat uyarı veriyor. Konum + zaman ile bulanık eşleme mümkün
  ama bu fazda yapılmadı.
- **360 anonim:** karede oyuncu kimliği yok. Oyuncu başına CoverNetwork / MarkingBipartite için önce
  **kimlik çıkarımı** gerekir: aktör kimliği olaydan bilinir; diğerleri için kadro yuvalarına eşleme
  (ör. maç içi ortalama konuma Macar algoritması) + gerçek veriyle doğruluk ölçümü (olayı yapan
  oyuncunun başka karelerde doğru eşlenip eşlenmediği — etiketli doğrulama kümesi bedava).

Açık kararlar / sonraki dilim:
- **Önerilen sonraki dilim (Faz 6e):** 360 kimlik çıkarımı + doğrulama kuralı (önceden konacak eşik,
  ör. aktör dışı takım arkadaşı eşleme doğruluğu), ardından CoverNetwork kurucusu.
- StatsBomb lisansı ihtiyatlı (ticari ✗, dağıtım ✗); veri ayrı `statsbomb_open` kiracısında. Hukukçu
  onayıyla `nf_adapters/statsbomb/license.py` güncellenir.
- `visible_area` saklanmıyor; örtme analizinde "görünmeyen alan" ayrımı gerekirse eklenir.
- Dünya Kupası 2022 / Euro 2020-24 360 verisi aynı komutlarla (`--competition 43 --season 106` vb.)
  yüklenebilir; şimdilik yalnız Bundesliga 2023/24.
