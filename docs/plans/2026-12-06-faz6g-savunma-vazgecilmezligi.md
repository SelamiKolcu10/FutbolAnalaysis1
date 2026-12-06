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
- [x] 3: İlk `--competition all` koşusu, sistem belleği azaldığı için Claude Code tarafından
  durduruldu (yalnız İngiltere yazılmıştı; komut hatası değil). Bellek ölçüldü (6,1 GB boş), ligler
  tek tek ön planda koşuldu (lig başına ~22 sn), birleşik sonuç kayıtlı dosyalardan
  (`--pool-from-files`, yeni seçenek) hesaplandı.
- [x] 4: pytest, real_data, ruff, mypy, lint-imports; CLAUDE.md; `main`'e ff-merge + push.

## Sonuçlar ve bulgular

Pres zinciri (savunma fazları), simüle ↔ gözlenen yokluk etkisi, Spearman [%95 bootstrap]:

| lig | oyuncu | pass_volume (zincir sayısı) | global_efficiency | clustering | algebraic_conn. |
|---|---|---|---|---|---|
| İngiltere | 211 | +0,175 [+0,037, +0,306] | +0,002 | +0,055 | +0,076 |
| Almanya | 201 | +0,124 [−0,011, +0,254] | +0,052 | 0,000 | −0,002 |
| İspanya | 232 | +0,145 [+0,012, +0,268] | +0,140 [+0,007, +0,271] | +0,053 | +0,062 |
| **birleşik** | 644 | **+0,148 [+0,072, +0,221]** | +0,064 [−0,016, +0,139] | +0,045 | +0,045 |

- **Kural geçti:** birleşik `pass_volume` alt sınırı +0,072 > 0 → savunma vazgeçilmezliği (pres
  zinciri hacmi) sinyal taşıyor. Büyüklük Faz 3 hücum sonucuyla aynı (+0,16): zayıf ama gerçek.
- Yapı metrikleri (verim, kümelenme, cebirsel bağlantı) savunmada sinyalsiz: pres zinciri seyrek ve
  çoğunlukla ağaç biçimli (Almanya'da kümelenme her takımda 0 → korelasyon tanımsız, 0 yazıldı).
- Sınırlama (önceden yazılmıştı): gözlenen etki de maç başı pres zinciri sayısı; "takım daha çok gol
  yedi" değil "pres yapısı zayıfladı" etkisi.

Açık kararlar / sonraki dilim:
- **Önerilen:** senaryo ekranına ("Giderse ne olur?") savunma bloğu — `impacts` koleksiyonuna
  `network=defensive_chain` sonuçları, yalnız `pass_volume` (kural geçen tek metrik) gösterilir.
  API şeması değişir (sürüm artışı) → ayrı dilim.
- Sonuç metriği olarak rakibe yaratılan tehlike (xT) ile ayrı, önceden kayıtlı deney.
