# Faz 5g — Üç lig ve lig seçici (dal `faz5g-lig-secici`, `faz5f-piyasa-degeri`'nden)

Faz 5f'nin önerdiği sonraki dilim: doğrulanmış özellikleri (rol kartı, senaryo, olası yedek)
Almanya ve İspanya'ya genişletmek. Kanonik depoda üç lig var (`wyscout:364/426/795`, 2017/18),
sonuç katmanında yalnızca İngiltere. Transfer önerisine dokunulmaz (Faz 5f: yeni veri gelene
kadar ayar yok).

## Kararlar (önerilen varsayılanlar — açık karar olarak listelenir)

- **`build_profiles` birden çok lig:** `--competition` tekrarlanabilir; verilmezse kanonik
  depodaki tüm ligler. Her lig ayrı hesaplanır (motorlar yalnız o ligin maçlarını görür),
  koleksiyonlar tek seferde yazılır. Neden: `write` koleksiyonu yeniler; lig lig çalıştırmak
  öncekini silerdi.
- **`teams` satırına `country`** (kanonik `Competition.country`); `TeamOut.country: str | None`
  (eski belgeler geçerli kalır). API 0.5.0. Yeni uç nokta yok: istemci ligleri `/v1/teams`'ten
  türetir (~58 satır). `?competition_id=` filtresi gerekirse sonra.
- **`domain`:** saf `leaguesOf(teams)` (lig kimliği, ad, ülke, sezon, takım sayısı; Türkçe ülke
  adına göre sıralı) ve `countryLabel` (England → İngiltere, Germany → Almanya, Spain → İspanya;
  bilinmeyen olduğu gibi).
- **Ekran:** Takımlar sayfasında lig seçici (`Tüm ligler` + her lig), seçim URL'de `?lig=`.
  Varsayılan `Tüm ligler`: lig başlıklı gruplar; arama seçili kapsamda. Tek lig varsa seçici
  gösterilmez. Takım/senaryo/oyuncu kırıntısındaki "Takımlar" takımın ligine döner.
- **Yayın:** üç lig Parquet'e üretilir, sayılar kontrol edilir, Atlas'a yayınlanır (bağlan+yaz
  yetkisi var), canlı API ile doğrulanır.

## Görevler

1. `build_profiles`: çoklu lig + `country` (+ testler).
2. `TeamOut.country`, API 0.5.0, OpenAPI dışa aktarım (+ test).
3. `api-client` tip üretimi; `domain`: `leaguesOf`, `countryLabel` (+ testler).
4. `apps/web`: lig seçici, gruplar, kırıntı dönüşü (+ test).
5. Üç ligi üret (Parquet), Atlas'a yayınla, canlı API kontrolü.
6. Doğrulama: Python + JS testleri, tip, derleme, 390/1440 px açık/koyu ekran görüntüsü. Sonuçlar.
