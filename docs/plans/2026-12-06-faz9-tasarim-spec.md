# Faz 9 — Panelin yeniden tasarımı (tasarım belgesi)

Kullanıcı isteği: panel daha özenli, profesyonel ve göze çekici olmalı; analist ne yapacağını ve
nasıl analiz edeceğini ekrandan anlamalı; takım rozetleri ve renk paletleri. Kararlar görsel
eşlikçide kullanıcıyla seçildi (2026-12-06).

## Kullanıcı kararları

- **Kullanıcı:** kulüp analisti / antrenör — futbolu bilir, ağ analizi, xT, PageRank gibi
  kavramları bilmez.
- **Görsel yön "Maç gecesi":** koyu, yayın grafiği havası; takım sayfası başlığında kulüp rengi
  degrade, sarı vurgu (`#f6c344` yönünde), parlayan saha düğümleri, Barlow Condensed büyük harf
  başlıklar. **Koyu + açık tema** (sistem tercihi); açık tema aynı kulüp rengi mantığıyla.
- **Rozet:** gerçek arma yok (tescilli marka). Kalkan şeklinde rozet: kulübün 3 harfli kodu, ana
  ve ikinci renk.
- **Ana sayfa "önce soru":** "Bugün neyi analiz ediyorsun?" → 4 analiz yolu, sonra takım seçimi;
  altta lig lig rozet ızgarası ("ya da doğrudan takım").
- **Rehber kutusu:** her ekranda "Bu ekran ne söylüyor?" — açık başlar, kapatılabilir (ekran
  başına hatırlanır); sonunda "Sıradaki adım" bağlantıları.
- **Terimler:** kesikli alt çizgi, üzerine gelince / dokununca kısa tanım; ayrıca `/sozluk`.
- **Takım renkleri sunucudan** (veri olarak), web ve ileride mobil aynı veriyi kullanır.

## Analiz yolları

| Yol | Açıklama | Takım seçince |
|---|---|---|
| Rakibi tanı | Oyunu kim kuruyor, tehlike nereden geliyor, kimi kapatmalı? | `/teams/:id/report` |
| Oyuncu giderse ne olur? | Yapı nasıl bozulur, yerine kim oynar? | `/teams/:id/scenario` |
| Maçı incele | Sezon normaline göre ne farklıydı, maç içinde nasıl aktı? | `/teams/:id/matches` |
| Benzer oyuncu bul | Aynı rolü oynayanlar, kendi liginde ve diğer liglerde | `/teams/:id` (kadro → oyuncu) |

Yol seçimi URL'de tutulur (`/?yol=rakip`); takım seçici aynı sayfada açılır, lig sekmeleri
(`?lig=`) korunur.

## Mimari

### Takım kimliği (arka uç)

- `nf_adapters/wyscout/team_identity.json`: Wyscout takım kimliği → `{code, primary, secondary}`
  (3 lig, 58 takım, elle hazırlanır). Okuyucu `nf_adapters.wyscout.team_identity` (G/Ç adaptörde).
- `teams` sonuç koleksiyonuna `code`, `primary_color`, `secondary_color` alanları; yalnız bu
  koleksiyonu yeniden yazan hafif yol `nf_pipelines.build_teams [--backend mongo]` (tam
  `build_profiles` bellek ağır). `build_profiles` da aynı alanları yazar.
- Eksik takım: kod = adın ilk 3 harfi (büyük, İngilizce kuralı), renk = addan türetilmiş sabit
  ton (aynı ad her zaman aynı renk). Test: 3 ligin tüm takımlarının dosyada kaydı var.
- `TeamOut` + API küçük sürüm artışı; `openapi_export` + `gen:api`.

### Ön uç

- `@nf/design-tokens`: "maç gecesi" koyu paleti + açık eşi (`dark`/`light`), sarı vurgu, yüzey
  katmanları, parıltı gölgeleri. Mevcut rol adları korunur; yeni roller eklenir. Veri renkleri
  dataviz doğrulayıcısından geçer.
- `@nf/domain` (saf, RN uyumlu):
  - `teamTheme(team, scheme)`: kulüp rengini zemine göre okunur hale getirir (metin ≥ 4.5:1,
    grafik öğesi ≥ 3:1; gerekirse açar/koyulaştırır), degrade uçları, rozet ön plan rengi.
  - `content/`: rehber kutusu metinleri (ekran başına "ne söylüyor / nasıl okunur / sıradaki
    adım"), sözlük girdileri, analiz yolları. Metin tek yerde, bileşenlerde gömülü metin yok.
- `frontend/web` bileşenleri: `TeamCrest`, `TeamHero` (degrade başlık), `GuideBox`
  (kapatılabilir; kapalılık durumu küçük bir depolama sarmalayıcısıyla, `localStorage` doğrudan
  kullanılmaz), `Term` (alt çizgi + açılır tanım; klavye ve dokunma), `StatTile`, `PathCard`.
  Sayfa: `GlossaryPage` (`/sozluk`), yeni `HomePage` (`/`).
- Takım sayfalarında kulüp rengi CSS değişkeni olarak (`--team-primary` …) üst öğeye verilir.

## Dilimler

- **9a · Kimlik ve tema:** kimlik dosyası + `build_teams` + API; yeni belirteçler (koyu + açık);
  `teamTheme`; `TeamCrest`, `TeamHero`; takım listesi ve takım sayfası başlığı yeni stilde.
- **9b · Yönlendirme:** analiz yolları ana sayfası, `GuideBox` + "Sıradaki adım" tüm ekranlarda,
  `Term` + `/sozluk`, içerik dosyası.
- **9c · Ekranların yeni stili:** takım, oyuncu, senaryo, rakip raporu, maç listesi, maç raporu:
  `StatTile`, parlayan saha düğümleri, kulüp rengi vurgular.

## Doğrulama

- Birim: `teamTheme` kontrast (tüm 58 takım, iki tema), kimlik dosyası kapsaması, `build_teams`,
  `GuideBox` kapatma, `Term` erişilebilirliği, yol → takım → doğru ekran yönlendirmesi.
- Görsel (her dilim sonunda): 390 px + masaüstü, koyu + açık, yatay taşma denetimi
  (`web-visual-verification` kurulumu).
- CI yeşil (`pytest`, `ruff`, `mypy`, `lint-imports`, web test/typecheck/build, şema kayması).

## Kapsam dışı

Gerçek armalar, ilk giriş turu, kullanıcı başına ayar sunucuda, yeni analiz motoru.
