# Faz 4b — İnce mevki (UYGULANDI — 2026-12-06, dal `faz4b-ince-mevki`, `faz4-uyum-oneri`'den)

## Neden

Faz 4 bulgu 1c: kaba mevki (GK/DF/MD/FW) bek ile stoperi, kanat ile santrforu ayırmıyor; öneri
havuzu ve "mevki ihtiyacı" boşluğu bu yüzden gürültülü. Dış veri gerektirmeyen tek iyileştirme bu
(değer filtresi Transfermarkt CSV'lerini, Faz 5 MongoDB bilgilerini bekliyor).

## Kararlar (önerilen varsayılanlar)

- İnce mevki = kaba mevki + yanal konum: oyuncunun aksiyonlarının ortalama `|y − 34|` değeri
  (kanonik yönde saha simetrik, taraf gerekmez). Eşiği geçen `-W` (kanat/bek), geçmeyen `-C`
  (merkez). GK ve aksiyonu olmayan oyuncu kaba mevkide kalır.
- Eşik gerçek veri dağılımından seçilir (bimodallik arası), sabit olarak kodda belgelenir.
- `PlayerSummary.fine_position` tembel hesaplanır (yalnızca isteyen öder).
- `RecommendationRequest.position_level` ve `transfer_backtest(position_level=...)`:
  `coarse` | `fine`. Varsayılan, backtest sonucuna göre seçilir (açık karar olarak listelenir).

## Görevler

1. `nf_engines.common`: `PositionLevel`, `PlayerSummary.fine_position`, `positions(level)`; testler.
2. Öneri motoru `position_level`; test.
3. Transfer backtest + `need_slot` + vaka çalışması `position_level`; test.
4. `validate_transfers --position-level`; iki seviyede çalıştır, deney kaydı, sonuçlar burada.

## Sonuçlar (2026-12-06) — UYGULANDI, varsayılan `coarse` kaldı

Uygulanan: `nf_engines.common` (`PositionLevel`, `WIDE_THRESHOLD_M`, `fine_position`,
`positions()`), öneri `position_level` (sürüm 1.1.0), `transfer_backtest`/`need_slot`/vaka
çalışması `position_level`, `validate_transfers --position-level` (rapor
`data/out/validation/transfers/<seviye>/`). İki koşu da deney kaydında.

Eşik verisi (3 lig, ≥ 900 dk, ortalama |y − 34|): DF iki tepeli (stoper ~13, bek ~25, çukur
20–22) → 20. MD ve FW tek tepeli → bilinen oyuncularla 18.5 / 17.5 (sınırda hatalar var:
Willian merkez, Diego Costa kenar çıkıyor).

| Çerçeve | Seviye | Sorgu | Gelen havuzda | Medyan havuz | Benzerlik Hit@40 | Rastgele Hit@40 | Medyan yüzdelik |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ayrılanın yerine | coarse | 17 | 10 | 329 | 0.118 | 0.161 | 0.605 |
| | fine | 17 | 7 | 152 | 0.118 | 0.305 | 0.518 |
| Mevki ihtiyacı | coarse | 26 | 26 | 329 | 0.231 | 0.168 | **0.363** |
| | fine | 24 | 24 | 131 | 0.292 | 0.331 | 0.556 |

(coarse satırları Faz 4 sonucunu birebir yeniden üretiyor.)

**Bulgu: ince mevki benzerliğe bilgi eklemiyor.** Havuz yarıya iniyor ama elenen kenar/merkez
oyuncuları benzerlik zaten gerçek transferin altına koyuyordu; bu yüzden fine'da Hit@40 rastgelenin
altına düşüyor, medyan yüzdelik 0.36 → 0.56 kötüleşiyor. SimRank yanal rolü zaten yakalıyor.
Ayrılan çerçevesinde fine, gelenlerin 3'ünü havuzdan atıyor (kulüpler mevkiyi birebir korumuyor;
ör. bek yerine stoper). 2 gelen için ince mevkide boşluk bulunamıyor.

Karar (önerilen, açık): varsayılan `coarse` kalır; `fine` seçenek olarak durur (ürün arayüzünde
kullanıcı "yalnızca bek" gibi daraltmak isterse). Öneri kalitesini artırmak için sıradaki aday
yine **piyasa değeri filtresi** (Transfermarkt CSV'leri gerekiyor).
