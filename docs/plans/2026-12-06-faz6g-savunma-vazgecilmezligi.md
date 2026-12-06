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

- [ ] 1
- [ ] 2
- [ ] 3
- [ ] 4

## Sonuçlar ve bulgular

(faz sonunda)
