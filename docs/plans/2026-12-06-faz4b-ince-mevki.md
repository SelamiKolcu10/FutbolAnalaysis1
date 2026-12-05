# Faz 4b — İnce mevki (dal `faz4b-ince-mevki`, `faz4-uyum-oneri`'den)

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

## Sonuçlar

(doldurulacak)
