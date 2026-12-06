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
