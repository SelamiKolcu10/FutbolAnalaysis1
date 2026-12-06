# Faz 6a — Bağımlılık güvenliği (dal `faz6a-bagimlilik-guvenligi`, `main`'den)

Kullanıcı yönergesi (2026-12-06): "dünkü gibi sen devam et, planı yap devam et" → Faz 5j'de önerilen
sonraki dilim (Dependabot açık uyarıları) önerilen varsayılanlarla yapılır; kararlar sonda listelenir.

Açık uyarılar (GitHub Dependabot, 30 adet): tinypool ×2 kritik (vitest 3 üzerinden), pyarrow yüksek,
lxml yüksek (socceraction üzerinden), vitest / @vitest/mocker orta ×3, pnpm (kök devDependency)
22 adet yüksek/orta.

## Kararlar (önerilen varsayılanlar)

- **pyarrow** `>=17,<21` → `>=23.0.1,<24` (yamalı en küçük ana sürüm; değişiklik yüzeyi küçük).
  `pyarrow-stubs` `>=20,<21` (yeni stub çizgisi yok; mypy geçerse kalır).
- **lxml** 4.9.4 → `>=6.1.0`: socceraction 1.5.3 `lxml<5` sabitliyor ama yalnız Opta/StatsBomb XML
  yükleyicilerinde kullanıyor; biz yalnız `socceraction.spadl.wyscout` kullanıyoruz. Kök
  `[tool.uv] override-dependencies` ile zorlanır; gerçek veri testleri (wyscout dönüşümü) korur.
- **vitest** `^3.1.2` → `^4.1.12` (dört paket). tinypool 1.x vitest 3'ten geliyor; vitest 4 ile
  ya kalkar ya ≥2.1.2 olur. 5.x yerine 4.x: tüm uyarıları kapatan en küçük ana sürüm atlaması.
- **pnpm** 9.15.4 → 10.34.9 (`packageManager` + kök devDependency + CLAUDE.md komutları). 9.x
  çizgisinde yama yok; 11/12 yerine 10: en küçük ana sürüm atlaması, kilit dosyası biçimi (v9) aynı.
  pnpm 10 bağımlılık derleme betiklerini varsayılan olarak çalıştırmaz → gerekirse
  `pnpm.onlyBuiltDependencies`.

## Görevler

1. Python: pyarrow + stubs + lxml zorlaması, `uv lock`; pytest, `-m real_data`, ruff, mypy,
   lint-imports.
2. JS: vitest 4; kilitte tinypool / @vitest/mocker sürümlerini doğrula; test, typecheck, build.
3. pnpm 10: `packageManager`, devDependency, CLAUDE.md, yeniden kurulum; test, typecheck, build.
4. Belgeler; `main`'e ff-birleştirme + gönderme; Dependabot uyarılarının kapandığını doğrula.

## İlerleme

- [x] 1: pyarrow 20.0.0 → 23.0.1, lxml 4.9.4 → 6.2.1 (`[tool.uv] override-dependencies`),
  pyarrow-stubs 20.0.0.20260819 kaldı. pytest 323 geçti, `-m real_data` 13 geçti (wyscout dönüşümü
  lxml 6 ile çalışıyor), ruff, mypy (111 dosya), lint-imports 10/10.
- [x] 2: vitest 3.2.7 → 4.1.12, @vitest/mocker 4.1.12; tinypool kilitten tamamen kalktı. JS testleri
  (design-tokens 10, api-client 8, domain 41, web 20), tip denetimi, derleme; yapılandırma değişmedi.
- [x] 3: pnpm 10.34.9 (`packageManager`, kök devDependency, CLAUDE.md). Kilit biçimi v9 aynı.
  pnpm 10 esbuild kurulum betiğini engelledi → `pnpm.onlyBuiltDependencies: ["esbuild"]` (pnpm 9
  davranışı). Test/tip/derleme geçti, `gen:api` şemada fark üretmedi, `dev` 200 döndü.
  Not: komutsuz ortamda (TTY yok) `node_modules` yeniden kurulumu `CI=true … install` ister.
- [x] 4: `main`'e birleştirildi ve gönderildi.

Açık kararlar: pnpm 11/12 ve vitest 5'e geçiş (şimdilik en küçük yamalı ana sürümler seçildi);
socceraction'ın `lxml<5` sabitlemesi zorlanıyor → socceraction yükseltmesi/yerine geçmesi ileride;
Dependabot'un açtığı iki PR dalı (pnpm, pyarrow) bu birleştirmeyle gereksizleşti.
