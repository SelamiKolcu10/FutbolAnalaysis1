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

## Sonuçlar (2026-12-05) — UYGULANDI

- **`build_profiles`:** `--competition` tekrarlanabilir, verilmezse tüm ligler; lig lig hesaplanıp
  tek seferde yazılır (`league_collections`, `merge_collections`). Bilinmeyen lig hata verir
  (boş koleksiyon yazıp yayını silmesin). `teams` satırında `country`.
- **API 0.5.0:** `TeamOut.country` (eski belgelerde `None`); OpenAPI + istemci tipleri.
- **`domain`:** `leaguesOf`, `countryLabel`, `findLeague` (+ 4 test).
- **Web:** Takımlar sayfasında lig seçici (`Tüm ligler / Almanya / İngiltere / İspanya`, sekme
  deseni, ok tuşları), seçim `?lig=`; tüm ligler görünümünde lig başlıklı gruplar, arama ligler
  arası, seçili ligde eşleşme yoksa "Tüm liglerde ara". Takım / senaryo / oyuncu kırıntısındaki
  "Takımlar" takımın ligine döner (+ 3 test).
- **Yayın:** 58 takım (İngiltere 20, Almanya 18, İspanya 20), 4758 rol profili, 824 etki,
  824 yedek satırı Parquet'e ve Atlas'a. İngiltere satırları Atlas'taki önceki yayınla köken
  anahtarı düzeyinde birebir aynı. Canlı API (Atlas) 58 takımı ülkeleriyle, Bayern senaryosunu
  kısa adlarla döndürdü.
- **Doğrulama:** Python testleri, `-m real_data`, ruff, mypy, lint-imports (10/10), JS testleri
  (domain 26, web 14), tip, derleme; 390 px koyu + 1440 px açık ekran görüntüsü (Takımlar tüm /
  Almanya, Bayern, Bayern senaryo): yatay taşma yok, seçici 390 px'te sığıyor, ok tuşu URL'yi
  değiştiriyor, kırıntı `/?lig=wyscout%3A426`.

**Veri hatası bulundu ve düzeltildi:** Almanya ve İspanya'nın kanonik `players` dosyaları
`short_name` alanı eklenmeden (Faz 5c) önce yazılmıştı; yalnız İngiltere yeniden yüklenmişti →
DE/ES profillerinin ~%98'inde kısa ad yoktu (saha etiketleri soyadına düşerdi). İki lig
`load_wyscout_open` ile yeniden yüklendi; eski/yeni tablolar karşılaştırıldı: aksiyon, kadro, maç,
takım tabloları satır satır aynı, tek fark yeni `short_name` sütunu. Ders: kanonik modele alan
eklenince tüm lig parçaları yeniden yüklenmeli (parçalar arası şema farkı sessizce `null` okunur).

Açık kararlar:
- Lig sırası Türkçe ülke adına göre (Almanya, İngiltere, İspanya); varsayılan görünüm tüm ligler.
- `?competition_id=` API filtresi eklenmedi (58 satır istemcide gruplanıyor).
- Kanonik parçalar arası şema farkını yakalayan bir kontrol yok (yukarıdaki hata); istenirse
  `CanonicalParquetStore` okurken eksik sütunlu parçayı uyarabilir.
- Faz 5b'den kalanlar sürüyor: kimlik doğrulama yok, Atlas ağ erişimi 0.0.0.0/0.

Sonraki dilim önerisi: doğrulanmış özellikleri derinleştirmek — oyuncu sayfasında ligler arası
"benzer oyuncular" (benzerlik motoru var, API'de yok; Faz 2 doğrulaması zayıf-orta olduğundan
dürüst bir güven notuyla) ya da pilot öncesi sertleştirme (kimlik doğrulama, Atlas ağ kısıtı).
