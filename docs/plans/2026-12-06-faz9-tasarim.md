# Faz 9 — Panelin yeniden tasarımı: uygulama planı (dal `faz9-tasarim`, `main`'den)

> Tasarım belgesi: `docs/plans/2026-12-06-faz9-tasarim-spec.md`. Adımlar `- [ ]`; her görev TDD +
> kendi commit'i. Yürütme: satır içi (kullanıcı `/goal` ile "plan + kod, Opus" dedi).

**Amaç:** "Maç gecesi" görsel dili (koyu + açık), kulüp renkli kalkan rozetleri (veri sunucudan),
analiz yolu ana sayfası, rehber kutusu + sıradaki adım, terim sözlüğü.

**Mimari:** Takım kimliği arka uçta veri (`nf_adapters` JSON → `teams` koleksiyonu → API).
Renk/kontrast hesabı ve metin içeriği `@nf/domain` içinde saf fonksiyon/veri (RN uyumlu). Web
yalnızca bileşen + CSS; kulüp rengi CSS değişkeni (`--team-*`) olarak üst öğeye verilir.

**Teknoloji:** Python 3.12 / pydantic / FastAPI; React 19 + TS strict, Vitest, RTL; pnpm 10.34.9.

## Genel kısıtlar

- Kod tanımlayıcıları İngilizce, metinler/yorumlar Türkçe. Tasarım değerleri yalnız
  `frontend/packages/design-tokens`.
- `localStorage` doğrudan kullanılmaz: `web/src/platform/` altında sarmalayıcı.
- Metin kontrastı ≥ 4.5:1, grafik öğesi ≥ 3:1 (iki temada, 58 takım).
- API değişince `uv run python -m nf_api.openapi_export` + `corepack pnpm@10.34.9 gen:api`.
- Doğrulama: `uv run pytest -q`, `uv run ruff check .`, `uv run mypy`, `uv run lint-imports`,
  `corepack pnpm@10.34.9 test|typecheck|build`; görsel 390 px + masaüstü, koyu + açık.

---

## 9a — Kimlik ve tema

### Görev 1: Takım kimliği dosyası + okuyucu (arka uç)

**Dosyalar:** oluştur `backend/packages/nf_adapters/src/nf_adapters/wyscout/team_identity.json`,
`.../wyscout/team_identity.py`; test `backend/packages/nf_adapters/tests/test_team_identity.py`.

**Arayüz (üretir):**
```python
class TeamIdentity(BaseModel):  # frozen
    code: str            # 3 büyük harf, ör. "LIV"
    primary_color: str   # "#rrggbb"
    secondary_color: str
def team_identities() -> dict[str, TeamIdentity]          # anahtar kanonik team_id "wyscout:1612"
def identity_for(team_id: str, name: str) -> TeamIdentity # yoksa yedek: ad → kod + sabit ton
```
- [ ] Test: 58 takımın (3 lig; kimlikler planın başındaki DuckDB listesinden) hepsi dosyada;
  kodlar benzersiz ve `^[A-Z]{3}$`; renkler `^#[0-9a-f]{6}$`; yedek kimlik deterministik
  (aynı ad → aynı renk) ve kodu adın ilk 3 harfi (`"Köln"` → `"KÖL"` değil, ASCII'ye indirgenmiş
  `"KOL"`).
- [ ] Uygula (JSON `importlib.resources` ile okunur; yedek renk = ad SHA-256 → HSL ton, s 55 %, l 42 %).
- [ ] `uv run pytest backend/packages/nf_adapters/tests/test_team_identity.py -q` → geçer; commit.

### Görev 2: `teams` koleksiyonuna kimlik + `build_teams` + API

**Dosyalar:** değiştir `nf_pipelines/build_profiles.py` (`team_rows`), `nf_services/teams.py`
(`TeamOut`: `code: str | None = None`, `primary_color: str | None = None`,
`secondary_color: str | None = None`), `backend/api/src/nf_api/app.py` (sürüm 0.13.0 → 0.14.0);
oluştur `nf_pipelines/build_teams.py`; testler mevcut `build_profiles` / API testlerine ek +
`nf_pipelines/tests/test_build_teams.py`.

- [ ] Test: `team_rows` satırları `code/primary_color/secondary_color` içerir; `build_teams`
  mevcut `teams` koleksiyonunu okur, kimliği ekleyip yazar (diğer alanlar aynı); API `/v1/teams`
  yeni alanları döndürür; eski satırda (alan yok) `None`.
- [ ] Uygula; `build_teams` CLI: `--results data/results --tenant public --backend parquet|mongo`.
- [ ] `openapi_export` + `gen:api`; `uv run pytest -q` ilgili paketler; commit.
- [ ] Gerçek veri: `uv run python -m nf_pipelines.build_teams` (Parquet) ve `--backend mongo`.

### Görev 3: Belirteçler — "maç gecesi" koyu + açık eşi

**Dosyalar:** `frontend/packages/design-tokens/src/tokens.ts`, `css.ts`, `tests/tokens.test.ts`.
- Koyu: `page #070b16`, `surface #0f1526`, `sunken #151d33`, `raised #1b2440`, `hairline #222c48`,
  `border #33406a`, `ink #eef1f8`, `inkSecondary #b8c0d6`, `inkMuted #8f99b5`, `accent #f6c344`
  (sarı), `accentText #f6c344`, `onAccent #0b1020`, `highlight #ff6b4a`, `pitch #0d2a20`,
  `pitchLine #2c5a46`, `glow` (rgba sarı).
- Açık: `page #f4f5f8`, `surface #ffffff`, `sunken #eceef3`, `raised #ffffff`, `ink #0b1020`,
  `accent #b7860b` (grafik), `accentText #8a6408`, `pitch #e9f1ec`, `pitchLine #9fbcae`.
- Yeni roller: `raised`, `pitch`, `glow`. `font.display` aynı. Yeni `shadow` ölçeği.
- [ ] Test: iki temada `ink`/`inkSecondary`/`inkMuted`/`accentText` metin kontrastı ≥ 4.5 (page
  ve surface üzerinde), `accent`/`highlight` ≥ 3; tüm roller iki temada tanımlı.
- [ ] Uygula; `pnpm test` (design-tokens) geçer; commit.

### Görev 4: `teamTheme` (domain, saf)

**Dosyalar:** oluştur `frontend/packages/domain/src/teamTheme.ts`, `tests/teamTheme.test.ts`;
dışa aktar `index.ts`.

**Arayüz:**
```ts
export type Scheme = "light" | "dark";
export interface TeamTheme { code: string; primary: string; secondary: string;
  accent: string;   // zemine göre ≥ 3:1'e ayarlanmış kulüp rengi (grafik/çizgi)
  accentText: string; // ≥ 4.5:1 (metin)
  crestFg: string;  // rozet içi yazı: primary üzerinde ≥ 4.5:1 (secondary uygunsa o, yoksa beyaz/siyah)
  heroFrom: string; heroTo: string; }
export function contrastRatio(a: string, b: string): number;
export function teamTheme(team: Pick<TeamOut,"name"|"code"|"primary_color"|"secondary_color">, scheme: Scheme, ground: string): TeamTheme;
```
- [ ] Test: Tottenham (`#132257`) koyu zeminde `accent` açılır (≥ 3); Man City açık mavi açık
  zeminde koyulaşır; alanlar yoksa yedek (ad tabanlı) çalışır; `crestFg` ≥ 4.5.
- [ ] Uygula (HSL açıklık adımlarıyla ikili arama); commit.

### Görev 5: `TeamCrest` + `TeamHero` + takım listesi ve takım başlığı

**Dosyalar:** oluştur `web/src/components/TeamCrest.tsx`, `TeamHero.tsx`,
`web/src/platform/scheme.ts` (`useColorScheme(): Scheme`, `matchMedia` sarmalayıcı),
`web/src/styles/brand.css` (main.tsx'e eklenir); değiştir `TeamsPage.tsx` (rozetli kart ızgarası),
`TeamPage.tsx`, `ScenarioPage.tsx`, `ReportPage.tsx`, `TeamMatchesPage.tsx` (başlık → `TeamHero`);
test `web/tests/brand.test.tsx`.
- `TeamCrest({ team, size })`: SVG kalkan (`clip-path` yerine SVG yol; RN'e taşınabilir), `role="img"`,
  `aria-label` = takım adı.
- `TeamHero({ team, eyebrow, title, children })`: kulüp rengi degrade şerit, rozet, büyük başlık;
  `--team-accent`, `--team-accent-text` değişkenlerini kapsayıcıya koyar.
- [ ] Test: rozet kodu ve erişilebilir adı; hero değişkenleri; takım listesi rozetleri.
- [ ] Uygula; `pnpm test && pnpm typecheck`; commit.

### Görev 6: Kabuk ve genel bileşenlerin yeni stili

**Dosyalar:** `web/src/styles/base.css`, `app.css` (üst çubuk, kartlar/paneller, segmentli
sekmeler, düğmeler, saha zemini `--color-pitch`, ağ düğümü parıltısı), `AppShell.tsx` (menü:
"Analiz", "Takımlar", "Sözlük"), `platform/theme.ts` (koyu önce değil: sistem tercihi korunur).
- [ ] Görsel doğrulama (390 + 1280, koyu + açık): Takımlar, takım sayfası. Taşma yok. Commit.

## 9b — Yönlendirme

### Görev 7: İçerik dosyası (domain)

**Dosyalar:** oluştur `frontend/packages/domain/src/content/{paths,guides,glossary}.ts`,
`content/index.ts`; test `tests/content.test.ts`.
```ts
export type PathId = "rakip" | "senaryo" | "mac" | "benzer";
export interface AnalysisPath { id: PathId; title: string; question: string; steps: string[]; href(teamId: string): string; }
export const analysisPaths: AnalysisPath[];
export type ScreenId = "teams"|"team"|"player"|"scenario"|"report"|"matches"|"match";
export interface Guide { title: string; says: string; howToRead: string[]; next: { label: string; screen: ScreenId }[] }
export const guides: Record<ScreenId, Guide>;
export interface GlossaryEntry { id: string; term: string; short: string; long: string }
export const glossary: GlossaryEntry[];
export function glossaryEntry(id: string): GlossaryEntry | undefined;
```
Sözlük girdileri: xt, pagerank, betweenness, pass-network, zone-share, irreplaceability,
press-chain, replacement, similar-role, synergy, z-score, phase-group, possession-phase.
- [ ] Test: her yolun `href` doğru rota; her `next.screen` var; sözlük kimlikleri benzersiz ve
  `guides` metinlerinde geçen `[[kimlik]]` işaretleri sözlükte var.
- [ ] Uygula; commit.

### Görev 8: `GuideBox`, `Term`, `/sozluk`

**Dosyalar:** oluştur `web/src/components/GuideBox.tsx`, `Term.tsx`, `RichText.tsx`
(`[[kimlik|metin]]` → `Term`), `web/src/pages/GlossaryPage.tsx`,
`web/src/platform/dismissals.ts` (try/catch'li `localStorage` sarmalayıcı);
rota `/sozluk`; test `web/tests/guide.test.tsx`.
- `GuideBox({ screen, teamId? })`: açık başlar, "Gizle" ile kapanır (ekran başına hatırlanır),
  kapalıyken küçük "Nasıl okunur?" düğmesi; "Sıradaki adım" bağlantıları `teamId` ile çözülür.
- `Term({ id, children })`: kesikli alt çizgili `button`, `aria-expanded`, tıklama/odak ile
  açılır tanım, Esc kapatır; tanımda "Sözlükte aç" bağlantısı.
- [ ] Test: kapat → yeniden yüklemede kapalı; Term açılır/Esc; sözlük sayfası tüm terimler.
- [ ] Uygula; commit.

### Görev 9: Analiz yolu ana sayfası + her ekrana rehber

**Dosyalar:** oluştur `web/src/pages/HomePage.tsx`; `routes.tsx` (`/` → HomePage, takım
listesi `/takimlar` → TeamsPage; eski `/?lig=` bağlantıları `teamsHref` üzerinden yeni adrese);
her sayfaya `<GuideBox screen=… />`; test `web/tests/app.test.tsx` güncellenir.
- HomePage: "Bugün neyi analiz ediyorsun?" + 4 yol kartı; yol seçilince (`?yol=`) aynı sayfada
  lig sekmeli rozet ızgarası "Hangi takım?"; rozete tıklayınca `path.href(teamId)`. Altta "ya da
  doğrudan takım" rozet ızgarası.
- [ ] Test: yol → takım → doğru rota; `?yol=` derin bağlantı.
- [ ] Uygula; görsel doğrulama; commit.

## 9c — Ekranların yeni stili

### Görev 10: `StatTile` + takım ve oyuncu ekranları

- `StatTile({ label, value, tone?, term? })` (etiket büyük harf küçük, değer Barlow büyük).
- Takım sayfası: hero altında 3 kutucuk (oyun kurucu = en yüksek PageRank, en güçlü bağlantı,
  oyuncu sayısı); saha düğümleri kulüp rengi + seçili sarı parıltı. Oyuncu sayfası: hero (kulüp
  rengi), metrik şeritleri `Term`'li.
- [ ] Test (mevcut testler + kutucuk değerleri); görsel doğrulama; commit.

### Görev 11: Senaryo, rakip raporu, maç listesi, maç raporu

- Rakip raporu bölümleri kart + kutucuk; senaryo değişim çubukları kulüp rengi; maç listesi
  satırlarında iki rozet + skor; maç raporu başlığı iki takım rengiyle bölünmüş hero.
- Terimler `Term`/`RichText` ile.
- [ ] Testler; görsel doğrulama (tüm ekranlar, 390 + 1280, koyu + açık, taşma); commit.

### Görev 12: Kapanış

- [ ] Tüm doğrulama komutları + CI; sonuçlar bu dosyanın sonuna; `main`'e ff-merge + push
  (hafıza kuralı); Atlas'a `build_teams --backend mongo`.

---

## Sonuçlar (2026-12-06)

Tüm görevler yapıldı (satır içi, Opus). Doğrulama: `uv run pytest` / `ruff` / `mypy` /
`lint-imports` temiz (Görev 2 sonrası; sonra arka uç değişmedi); web 134 test (design-tokens 12,
api-client 8, domain 76, web 38), `typecheck` ve `build` temiz. Görsel: Edge + playwright-core,
390 px ve 1280 px, koyu ve açık; tüm ekranlarda yatay taşma 0.

- **Kimlik:** 58 takımın kodu + kulüp renkleri `nf_adapters/wyscout/team_identity.json`;
  `teams` koleksiyonu Parquet + Atlas'ta güncellendi (`build_teams`, saniyeler). API 0.14.0.
- **Tema:** maç gecesi paleti (koyu `#070b16` + projektör sarısı `#f6c344`; açık eşi lacivert
  mürekkep + koyu altın). `teamTheme` kulüp rengini kontrasta göre ayarlar (Tottenham koyu
  zeminde açılır, Swansea beyazı kenar alır). Takım ekranlarında düğüm, çubuk ve başlık şeridi
  kulüp renginde; seçili oyuncu turuncu-kırmızı parıltı.
- **Yönlendirme:** `/` analiz yolları (Rakibi tanı, Oyuncu giderse, Maçı incele, Benzer oyuncu)
  → takım seçimi; takım listesi `/takimlar`; her ekranda kapatılabilir rehber + sıradaki adım;
  13 terimlik sözlük (`/sozluk`), metinde kesikli alt çizgili terimler.
- **Ekranlar:** takım ve rakip raporunda özet kutucukları, maç listesinde rakip rozeti + G/B/M
  rozeti, maç raporunda iki kulüp renkli başlık.

Bulgular (görsel doğrulamayla): (1) çalışan uvicorn yeni `TeamOut` alanlarını düşürüyordu →
model değişince API'yi yeniden başlat (bilinen tuzak); (2) saha zemini çizgi katmanındaydı, ısı
haritasını örtüyordu → ayrı en alt katman; (3) `.team-row svg` kuralı rozeti 18 px'e indiriyordu;
(4) 390 px'te üst çubuk 103 px taşıyordu → yazı işareti 520 px altında gizli.

Açık kararlar: rozet renkleri elle (yeni lig = JSON'a satır; eksikse addan türetilen renk);
rehber metinleri `@nf/domain/content` içinde, kulüp/analist geri bildirimiyle düzenlenmeli;
gerçek armalar kapsam dışı (lisans).
