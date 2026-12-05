# Faz 5f — Piyasa değeri filtresi deneyi (UYGULANDI — 2026-12-05, dal `faz5f-piyasa-degeri`, `faz5e-olasi-yedek`'ten)

## Neden

Faz 4 bulgu 1a: öneri sırası rastgele düzeyinde, listenin başında gerçekçi olmayan yıldızlar var
(küçük kulübe Griezmann). Faz 4b ince mevkiyi denedi, işe yaramadı. Transfermarkt değerleri artık
yüklü (kesmeden önce değeri olan oyuncu: düzenli oyuncuların %88'i; İngiltere %92, Almanya %94,
İspanya %78). Değerler motorda vardı ama backtest'e hiç bağlanmamıştı. Bu dilim, ürünleştirmeden
önce, değerin gerçek transferleri daha iyi sıralayıp sıralamadığını ölçer.

## Kararlar (önerilen varsayılanlar — açık karar olarak listelenir)

- **Bütçe bandı kuralları** (yalnızca kesmeden önceki bilgi, gelen oyuncunun kimliği kullanılmaz):
  - `none`: filtre yok (Faz 4 sonucunu birebir yeniden üretmeli).
  - `squad_max`: tavan = hedef takımın düzenli oyuncularının (kesmeden önce o takımda ≥ 450 dk)
    kesmeden önceki son değerlerinin en büyüğü. "Kulüp en değerli oyuncusundan pahalısını almaz."
  - `slot_band`: boşluk oyuncusunun değerinin 1/3'ü ile 3 katı arası. "Benzer fiyat düzeyinde
    yedek alınır." Çarpan 3 deneyden önce sabitlendi, ayarlanmayacak.
- Değeri bilinmeyen aday filtreyi geçer (motorun mevcut davranışı), gerekçeye yazılır.
- Filtre **kısa listeden önce** uygulanır (şimdiye kadar yalnızca kısa listede sona itiyordu, bu
  yüzden etkisi yoktu). Yaş filtresi de aynı yere taşınır.
- **Değer yakınlığı sıralayıcısı** (tanı amaçlı, ürüne girmez): havuzu boşluğun değerine log
  uzaklığa göre sıralar. Yalnızca fiyat bilgisinin benzerliğe karşı ne kadar açıkladığını gösterir.
- Transfermarkt transfer kayıtları market motorunun transfer katmanına bu dilimde bağlanmaz
  (ayrı değişken; Faz 4 karşılaştırmasını bozmasın).

### Önceden konan karar kuralı (koşudan önce yazıldı)

Birincil çerçeve `need` (26 sorgu; gelenlerin hepsi kaba mevki havuzunda). Bir kural öneri
motorunun varsayılanı olur, ancak `need` çerçevesinde:

1. havuzda kalan gerçek transfer sayısı `none`'a göre en fazla 2 düşerse (26'da ≤ 2 kayıp),
2. benzerlik sıralamasının (filtreli havuzda) Hit@40 ve MRR'si `none`'dan düşük değilse ve en az
   biri yüksekse,
3. ve `departure` çerçevesinde benzerlik MRR'si düşmezse.

İki kural da geçerse `need` MRR'si yüksek olan seçilir. Hiçbiri geçmezse varsayılan `none` kalır,
kurallar kullanıcı seçeneği olarak durur. 26 olay az: sorgu başına "iyileşen / kötüleşen / düşen"
sayıları da raporlanır.

## Görevler

1. `nf_engines/market/value.py`: `ValueRule`, `ValueBand` (`admits`), `latest_values`,
   `squad_values`, `value_band`, `value_distance`; market motoru bunu kullanır ve `min_value_eur`
   alır (1.1.0); testler.
2. Öneri motoru 1.2.0: `value_rule`, `min_value_eur`; yaş ve değer filtresi kısa listeden önce;
   `filtered_out`, `value_band` sonuçta; testler.
3. Transfer backtest: `context`, `value_rule`; filtreli havuz, değer sıralayıcısı, yeni ölçüler
   (`in_pool`, `pool_retention`, `value_hit@k`, `value_mrr`); testler.
4. `validate_transfers --value-rule`: depodan `MarketContext` (oyuncular + değerler), rapor, deney
   kaydı; üç kuralla koş, sonuçlar ve karar burada.

## Sonuçlar (2026-12-05) — UYGULANDI, varsayılan `squad_max`

Uygulanan: `nf_engines/market/value.py` (`ValueRule`, `ValueBand`, `latest_values`,
`squad_values`, `value_band`, `value_distance`), market 1.1.0 (`min_value_eur`), öneri 1.2.0
(filtreler kısa listeden önce, `filtered_out`, `value_band`) ve 1.3.0 (varsayılan `squad_max`),
backtest `context` + `value_rule` + değer sıralayıcısı + `compare_queries` + `value_rule_verdict`,
`validate_transfers --value-rule all` (rapor `data/out/validation/transfers/coarse/<kural>/`,
karşılaştırma `…/coarse/value_rules.md`; üç koşu deney kaydında), vaka çalışması değerleri
kullanıyor ve bütçe satırı yazıyor. `none` koşusu Faz 4 sayılarını birebir yeniden üretti.

**Veri hatası bulundu ve düzeltildi (koşu sırasında):** vaka çıktılarında Laporte, Coutinho ve
Aubameyang'ın değeri "bilinmiyor" çıktı. Neden: ligler arası transfer yapan oyuncu kanonik
`players` tablosunda her lig yüklemesinde bir kez var (aynı kimlik); `match_players` bu kopyaları
iki aday sayıp eşlemeyi belirsiz diye atlıyordu — yani tam da ligler arası transferi yapılan
oyuncular sistematik olarak değersiz kalıyordu. Düzeltme + regresyon testi (`nf_adapters`),
Transfermarkt yeniden yüklendi: eşlenen oyuncu 1334 → 1350; düzenli oyuncularda değer kapsamı
İngiltere %92, Almanya %95, İspanya %79. Aşağıdaki sayılar düzeltilmiş veriyle; karar kuralı
değişmedi. (İlk koşuda `squad_max` 1 transfer düşürüp yine geçmişti.)

Kesme 2018-01-01, kaba mevki, 3 lig (hücreler: Hit@10 / Hit@40 / MRR):

| Kural | Çerçeve | Gerçek transfer havuzda | Havuz payı (medyan) | Benzerlik | Rastgele Hit@40 | Değer yakınlığı Hit@40 / MRR | iyileşen / aynı / kötüleşen / düşen |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| none | ihtiyaç (26) | 26 | 1.00 | 0.077 / 0.231 / 0.024 | 0.168 | 0.269 / 0.043 | — |
| **squad_max** | ihtiyaç | 24 | 0.85 | 0.077 / 0.231 / **0.031** | 0.222 | 0.269 / 0.042 | 19 / 5 / 0 / 2 |
| slot_band | ihtiyaç | 20 | 0.67 | 0.115 / 0.308 / 0.034 | 0.362 | 0.269 / 0.041 | 18 / 2 / 0 / 6 |
| none | ayrılan (17) | 10 | 1.00 | 0.000 / 0.118 / 0.010 | 0.161 | 0.059 / 0.012 | — |
| squad_max | ayrılan | 10 | 0.78 | 0.000 / 0.118 / 0.012 | 0.204 | 0.059 / 0.012 | 9 / 8 / 0 / 0 |
| slot_band | ayrılan | 7 | 0.63 | 0.059 / 0.118 / 0.014 | 0.299 | 0.059 / 0.011 | 6 / 8 / 0 / 3 |

**Karar kuralı:** `squad_max` GEÇTİ, sınırda (düşen 2 = sınır; ihtiyaç Hit@40 aynı, MRR 0.024 →
0.031; ayrılan MRR 0.010 → 0.012) → öneri varsayılanı (1.3.0; bağlamda değer yoksa etkisiz).
Düşen ikisi: Rémy → Getafe (9 M€, Getafe'nin tavanı 4 M€; kiralık olarak bilinir, Transfermarkt'ta
kaydı yok) ve Bartra → Betis (değer 15 M€, bonservis 10,5 M€, tavan 8 M€). `slot_band` geçmedi: 6 gerçek transferi düşürüyor (ör. Wagner
→ Bayern: Lewandowski'nin 9 M€'luk yedeği, bant 26.7–240; Íñigo Martínez → Athletic: kulüp
rekoru, Bóveda 3 M€'luk bantta 1–9).

**Bulgular (dürüst okuma):**

1. **Kazanç havuzun küçülmesinden, sıralama iyileşmiyor.** Gerçek transferin havuz içindeki
   yüzdelik sırası değişmiyor (ihtiyaç medyanı 0.354 → 0.364). `squad_max` gerçek transferi
   havuzun geneline göre ancak biraz daha sık tutuyor (havuzda kalma / havuz payı: ihtiyaç 1.08,
   ayrılan 1.28); `slot_band` 1.15 / 1.12. Rastgele taban da yükseliyor: `squad_max`'te benzerlik
   Hit@40 rastgeleyle neredeyse aynı (0.231'e karşı 0.222), `slot_band`'de altında (0.308'e karşı
   0.362).
2. **Önceden konan kuralın eksiği:** rastgeleyle karşılaştırma içermiyordu; `slot_band`'in
   rastgelenin altına düşmesi bunu gösteriyor. Sonraki kurallar "filtreli havuzda rastgeleyi geç"
   şartını da içermeli; `squad_max` bu şartı ancak kıl payı geçerdi (0.231'e karşı 0.222).
3. **Yalnız fiyat > benzerlik (bu örneklemde).** Değer yakınlığı sıralayıcısı (futbol verisi
   kullanmadan) ihtiyaç çerçevesinde benzerliği geçiyor: Hit@40 0.269'a karşı 0.231, MRR 0.043'e
   karşı 0.024. Katkının çoğu birkaç sorgudan: Mkhitaryan ↔ Sánchez takası (değerde 3. ve 5.,
   benzerlikte 180. ve 157.), Coutinho (9. / 104.). Ayrılan çerçevesinde fark yok. Benzerlik,
   fiyatın ötesinde transfer kararını açıklayan bilgi eklemiyor.
4. **Asıl sınır örneklem:** 26 olay, tek sezon. Bu backtest üzerinde daha fazla ayar aşırı uyum
   olur; sıralama iddiası için ek sezon verisi gerekiyor (Wyscout açık veri yalnızca 2017/18).

Vaka çalışmaları (yeni varsayılan, düzeltilmiş değerler): Aubameyang 14 → **9** (Arsenal'in
tavanı 65 M€ havuzdan 8 adayı çıkardı; Aubameyang'ın değeri tam tavanda, 65 M€ — kıl payı),
Laporte 9 (değişmedi; Man City tavanı 75 M€, havuzdan çıkan yok), van Dijk / Coutinho / Sánchez
kısa listede yine yok. Vaka metinleri artık bütçe satırı içeriyor.

Açık kararlar:
- `squad_max` varsayılanı kurala uyularak alındı ama sınırda ve etkisi küçük; ürün dilinde
  "kulübün bütçesine uygun adaylar" olarak sunulabilir, sıralama iyileşmesi olarak değil. Geri
  almak: `value_rule="none"`.
- Kiralıklar: Transfermarkt transferlerinde bonservis bilgisi var; kiralıkları tavandan muaf tutmak
  denenmedi.
- Transfermarkt transfer kayıtları market motorunun transfer katmanına hâlâ bağlı değil (ayrı
  değişken). Eşlenmeyen 2 kulüpten biri Real Betis (`transfermarkt:150` olarak kalıyor).
- Öneri motoru API'de değil. Sıralaması rastgele düzeyinde olduğu için ürüne "Kimi almalı?"
  ekranı olarak koymayı önermiyorum; doğrulanmış özellikler (senaryo, olası yedek) önde.

Sonraki dilim önerisi: Almanya/İspanya sonuçlarını Atlas'a yayınlayıp takım listesine lig seçici
eklemek (doğrulanmış özellikleri genişletir); transfer önerisi için yeni veri gelene kadar ayar yok.
