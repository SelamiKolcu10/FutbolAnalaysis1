# Faz 5c — Web paneli (dal `faz5c-web`, `faz5b-api`'den)

Mimari: "Arayüz: web paneli (React + TypeScript), baştan mobil uyumlu. API istemcisi, tipler, veri
hook'ları ve iş mantığı DOM'a bağlı olmayan ortak paketlerde (`js-packages/`) durur, uygulamalar
yalnızca ekran ve stil içerir." Bu dilim salt okunur: takım ağı + oyuncu rol kartı. Senaryo
("giderse ne olur"), aday listesi, rakip raporu sonraki dilimler (motor uçları gerekir).

Skill'ler: frontend-design (ana), ui-ux-pro-max (referans; `--design-system` çıktısı yalnızca
yoğunluk/tabular rakam/durum kuralları için alındı), dataviz (saha grafikleri).

## Kararlar (önerilen varsayılanlar — açık karar olarak listelenir)

- **Tasarım yönü "taktik tahtası":** sıcak nötr kâğıt yüzeyler (açık `#f9f9f7`/`#fcfcfb`, koyu
  `#0d0d0d`/`#1a1a19`, dataviz krom değerleri), tek vurgu rengi (mavi, dataviz sıralı ramp'inin
  500/350 adımı), seçili oyuncu için turuncu. Saha çizimi ekranın kahramanı. Başlık ve büyük
  rakamlar **Barlow Condensed**, gövde **IBM Plex Sans** (tabular rakam tablolarda), yerel
  barındırma (`@fontsource`, CDN yok). Açık + koyu tema (sistem tercihi). İkon: Lucide.
- **Mobil tasarlanır, küçültülmez:** telefonda saha dikey (hücum yukarı), liste kart olarak altta;
  masaüstünde saha yatay + yan tablo. Kırılımlar 375 / 768 / 1024 / 1440.
- **Backend eksikleri (bu dilimde):** `build_profiles` ayrıca `teams` sonuç koleksiyonu yazar
  (`team_id`, `name`, `competition_id`, `players`); `nf_services.TeamService`;
  `GET /v1/teams`, `GET /v1/meta` (saha boyu/eni, ızgara sütun/satır, faz grupları — TS'de sabit
  kopyalanmaz); CORS izinli kökenler `NF_CORS_ORIGINS` (virgüllü, varsayılan boş).
- **Ağ düğüm konumu:** gerçek ortalama konum sonuçta yok; düğüm = bölge paylarının ağırlık
  merkezi (`zone_share` × bölge merkezi). Arayüzde "bölge ağırlık merkezi" diye adlandırılır.
  Kenarlar = oyuncuların en güçlü 3 bağlantısının birleşimi (ağırlık simetrik).
- **JS araçları:** `pnpm` (corepack, `packageManager` alanı), Vite, TypeScript strict, Vitest,
  React Testing Library. `api-client`: OpenAPI şeması `nf_api`'den dışa aktarılır
  (`openapi.json`, depoya girer) → `openapi-typescript` tipleri + `openapi-fetch`.
  `domain`: saf fonksiyonlar + TanStack Query hook'ları (RN'de de çalışır). `design-tokens`: TS
  nesnesi (RN) + web için CSS değişkeni üretici.
- Kiracı: `VITE_TENANT_ID` (varsayılan `public`), API kökü `VITE_API_BASE` (geliştirmede Vite
  proxy `/v1` → `127.0.0.1:8000`, CORS gerekmez).

## Görevler

1. Backend: `teams` satırları + `TeamService` + `/v1/teams`, `/v1/meta`, CORS; testler; yerel
   Parquet ve Atlas'a yayın.
2. JS çalışma alanı: `pnpm-workspace.yaml`, kök `package.json`, ortak `tsconfig`.
3. `js-packages/design-tokens` (+ test).
4. `js-packages/api-client`: şema dışa aktarma betiği, tip üretimi, istemci (+ test).
5. `js-packages/domain`: saha geometrisi, ağ, biçimlendirme, hook'lar (+ test).
6. `apps/web`: kabuk, takımlar, takım ağı, oyuncu rol kartı; durumlar (yükleniyor/boş/hata).
7. Doğrulama: tip kontrol, testler, derleme, gerçek API'ye karşı 375 ve 1440 px ekran görüntüsü
   (açık/koyu). Sonuçlar.

## Sonuçlar (2026-12-05) — UYGULANDI

- **Backend:** `GET /v1/teams` (lig adı + sezon), `GET /v1/meta`, `NF_CORS_ORIGINS`;
  `nf_api.openapi_export` + depodaki `openapi.json`'un güncelliği testle korunur.
  `Player.short_name` (Wyscout `shortName`) → profillerde `player_short_name`.
- **js-packages:** `design-tokens` (kontrast testli, koyu temada ters sıralı ramp),
  `api-client` (OpenAPI tipli, DOM'suz), `domain` (saha geometrisi, ağ, metrikler, TR
  biçimlendirme/arama, TanStack Query hook'ları). **apps/web:** takımlar, takım pas ağı (seçim,
  ipucu, çakışmasız etiket, ilk 11 / tüm kadro), oyuncu rol kartı (bölge ısı haritası, takım içi
  metrik şeritleri, bağlantılar/üçgenler); tüm durum URL'de.
- **Doğrulama:** Python testleri + ruff + mypy + 10 import sözleşmesi; JS 34 test + 4 paket tip
  kontrolü; üretim derlemesi (JS 127 kB gzip). Kurulu Edge + `playwright-core` (scratchpad)
  ile 390 ve 1440 px, açık/koyu ekran görüntüleri: yatay taşma 0 px, konsol hatası yok.
  Atlas'a `role_profiles` (1587) + `teams` (20) yayınlandı; API Atlas'a karşı uçtan uca
  doğrulandı (derin sağlık, takımlar, kısa ad, başka kiracı 404).
- **Bulgular (görsel doğrulamayla yakalandı):** (1) kanonik y = 0 hücum edenin **sağ** taç
  çizgisi (SPADL) — saha ve bölge adları ayna görüntüsüydü, testle sabitlendi; (2) `lang="tr"`
  altında `uppercase` İngilizce adları "LİVERPOOL" yapıyordu → veri adlarına `lang="en"`;
  (3) tam ad etiketleri ("Oliveira", "Ghaly") yanıltıcıydı → sağlayıcı kısa adı; (4) koyu
  temada ramp'in düşük ucu geri çekilmiyordu → düşük paylara opaklık rampası.

Açık kararlar:
- **Tasarım yönü** ("taktik tahtası", Barlow Condensed + IBM Plex Sans, mavi + turuncu)
  kullanıcı onayı bekliyor; tüm değerler `js-packages/design-tokens`'ta, değişim tek yerden.
- **Düğüm konumu** bölge ağırlık merkezi olduğu için ağ saha ortasına sıkışıyor (6×4 ızgara
  ortalamaya çeker). Öneri: rol motoruna gerçek ortalama konum (`avg_x`, `avg_y`) eklemek.
- Kimlik doğrulama yok (5b'den devam); profiller yalnızca İngiltere.
- pnpm sistemde yok: `corepack pnpm@9.15.4 …` ya da bir kez `corepack enable`.

Sonraki dilim önerisi: ortalama konum (motor) → "giderse ne olur" senaryo ekranı (vazgeçilmezlik
motoru için API ucu) → aday listesi/karşılaştırma.
