# Faz 5f — Piyasa değeri filtresi deneyi (dal `faz5f-piyasa-degeri`, `faz5e-olasi-yedek`'ten)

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

## Sonuçlar

(koşudan sonra doldurulacak)
