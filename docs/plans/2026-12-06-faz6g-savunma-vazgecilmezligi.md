# Faz 6g — Savunma vazgeçilmezliği (dal `faz6g-savunma-vazgecilmezligi`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Mimari Faz 6'nın son maddesi: "savunma uyumu ve
savunma vazgeçilmezliği". 360 yolu tek takım-sezonla sınırlı (6e/6f); savunma vazgeçilmezliği ise
olay verisindeki pres zinciriyle (`defensive_chain`, Faz 1b) üç Wyscout liginde ölçülebilir.

## Kararlar (önerilen varsayılanlar, ölçümden önce sabit)

- **Motor:** `IrreplaceabilityRequest.network` = `pass_network` (varsayılan, mevcut sonuçlar
  değişmez) | `defensive_chain`. Pres zincirinde `phases` pres aksiyonunun fazına uygulanır; savunma
  için faz grubu `out_of_possession`. Takım metrikleri aynı (`pass_volume` = ağın toplam ağırlığı,
  zincirde "pres zinciri sayısı"). Sürüm 1.1.0.
- **Doğrulama (Faz 3 ile aynı tasarım, karşılaştırılabilir):** oyuncu başına simüle düşüş ↔ gözlenen
  yokluk etkisi (OLS: iç saha + rakip gücü kontrollü), Spearman + 2000 bootstrap %95 aralığı; üç lig
  ayrı ve birleşik. `validate_irreplaceability`'ye `--network`, `--phase-group`, çoklu
  `--competition` ve `--skip-replacement` (teknik direktör yedeği yavaş ve bu soruyla ilgisiz).
- **Önceden konan kural:** birleşik üç ligde `pass_volume` için Spearman %95 alt sınırı > 0 →
  savunma vazgeçilmezliği "sinyal taşıyor" (sonraki dilimde senaryo ekranına ikinci blok adayı).
  Alt sınır ≤ 0 → yayımlanmaz, rapor edilir. Diğer metrikler bilgi amaçlı.
- **Sınırlama (önceden yazılı):** gözlenen etki de aynı ağ tanımından (maç başı pres zinciri) geliyor;
  bu, "takımın savunma sonucu" değil "pres yapısı" etkisidir. Rakibe yaratılan tehlike (xT) ile ölçüm
  ayrı bir deney.

## Görevler

1. `nf_engines.irreplaceability`: `network` alanı (+ testler: varsayılan değişmez, zincir kullanılır).
2. `validate_irreplaceability`: `--network`, `--phase-group`, çoklu lig + birleşik, `--skip-replacement`
   (+ test).
3. Gerçek veri: üç lig savunma koşusu; kural; sonuçlar.
4. Doğrulama (pytest, ruff, mypy, lint-imports), CLAUDE.md, `main`'e ff-merge + push.

## İlerleme

- [x] 1: `IrreplaceabilityRequest.network` (+ 3 test; API şeması değişmedi).
- [x] 2: `validate_irreplaceability` genişletildi (+ 2 test).
- [ ] 3: **yarıda kaldı** — üç lig koşusu sistem belleği azaldığı için Claude Code tarafından
  durduruldu (komut hatası değil). Yalnız İngiltere bitti. Yeniden koşmak için:
  `PYTHONIOENCODING=utf-8 uv run python -m nf_pipelines.validate_irreplaceability --network
  defensive_chain --phase-group out_of_possession --competition all --skip-replacement`
  (bellek dar ise ligleri tek tek koşmak birleşik satırı üretmez; birleşik için `all` gerekir).
- [ ] 4

## Sonuçlar ve bulgular

Kısmi (yalnız İngiltere, 211 oyuncu; kural birleşik üç lige bağlı, henüz karar yok):

| metrik | Spearman | %95 aralık |
|---|---|---|
| pass_volume (pres zinciri sayısı) | +0,175 | [+0,037, +0,306] |
| global_efficiency | +0,002 | [−0,142, +0,141] |
| clustering | +0,055 | [−0,069, +0,182] |
| algebraic_connectivity | +0,076 | [−0,063, +0,212] |

Hacim metriği Faz 3 hücum sonucuyla aynı büyüklükte (+0,17); yapı metrikleri savunmada sinyalsiz.
