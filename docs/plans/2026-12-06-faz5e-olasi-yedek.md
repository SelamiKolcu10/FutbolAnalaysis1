# Faz 5e — "Yerine kim oynar?" olası yedek (dal `faz5e-olasi-yedek`, `faz5d-senaryo`'dan)

Faz 5d'nin önerdiği sonraki dilim: senaryo kartına kadro içi yedek. Faz 3'te hocanın gerçek
yedeğini en iyi bilen kural "aynı mevki + en çok dakika" (Hit@1 PL 0.51 / BL 0.47 / LL 0.49,
rastgele ≈ 0.09). Transfer adayı önerisi (benzerlik) rastgeleye yakın kaldığı için bu dilime
girmez; piyasa değeri filtresi ayrı bir deney.

## Kararlar (önerilen varsayılanlar — açık karar olarak listelenir)

- **Yeni motor `replacement` 1.0.0** (`nf_engines/replacement/`). Gözlenen yedek olayları
  (`ReplacementEvent`, `replacement_events`) `nf_validation.backtest`'ten motora taşınır,
  doğrulama yeniden dışa aktarır (davranış aynı). Kural fonksiyonu tek yerde: motor ve
  doğrulama aynı skoru kullanır.
- **Kural (Faz 3 havuzu):** aday = takımda oynamış, oyuncunun son ilk 11'inde olmayan oyuncular;
  skor = önce aynı mevki, sonra sezon dakikası; ilk 3. Kaleci için yalnızca kaleciler (Faz 3'te
  kaleci yoklukları ölçülmedi; yedek kaleci seçimi bariz).
- **Güncellik filtresi:** sezon sonunda kurala göre ≥ 450 dk oynayanların ~%11'i takımın son
  10 maçında hiç yok (ayrılan / uzun sakat) ve dakikaları yüzünden listenin başına çıkardı.
  Saha oyuncusu adayı takımın son N maçında oynamış olmalı. Önceden konan karar kuralı: N = 10;
  backtest'te 5, 10'u üç ligde de MRR'de geçerse 5. Filtre, MRR'yi `position_minutes`'a göre
  bir ligde bile 0.01'den fazla düşürürse ürüne girmez (yalnızca rapor).
- **Gözlenen yedek** de gösterilir: oyuncunun yok olduğu maçlarda ilk 11'e giren (maç sayısıyla)
  ve belirlenemeyen yokluk sayısı. Tahmin ve gerçek yan yana; tek isim dayatılmaz.
- **Sonuç ayrı koleksiyon `replacements`** (takım × düzenli oyuncu, kendi provenance'ı);
  `ImpactService` oyuncu satırına `replacement` ekler (satır yoksa `None`), API tek çağrı kalır
  (0.4.0).
- **Ekran:** senaryo kartında "Yerine kim oynar?": olası yedek (sıra, mevki, dakika, rol kartı
  bağlantısı) + "Yokken gerçekte" (maç sayısı); altta doğrulama cümlesi (Hit@1 / Hit@3).

## Görevler

1. `nf_engines.replacement`: olay taşıma + kural skoru + motor (+ testler).
2. `nf_validation.manager_replacement`: `recent5/recent10_position_minutes`; üç ligde koşu, karar.
3. `replacement_rows` + `build_profiles` yazımı (+ test).
4. `ImpactService` + API 0.4.0 + OpenAPI dışa aktarım (+ testler).
5. `api-client` tip üretimi; `domain`: yedek görünümü (+ testler).
6. `apps/web`: senaryo kartında "Yerine kim oynar?" (+ test).
7. Doğrulama: Python + JS testleri, tip, derleme, Parquet + Atlas yayını, 390/1440 px açık/koyu
   ekran görüntüsü. Sonuçlar.
