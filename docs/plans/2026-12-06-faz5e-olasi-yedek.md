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

## Sonuçlar (2026-12-05) — UYGULANDI

- **Motor `replacement` 1.0.0:** `nf_engines/replacement/` (`events` taşındı, `rule_scores`,
  `recent_players`). `nf_validation.backtest` yeniden dışa aktarır; `position_minutes` artık
  motorun kuralını çağırıyor ve Faz 3 sayılarını üç ligde birebir yeniden üretti.
- **Güncellik filtresi doğrulaması** (kesmeli backtest, kaleci yoklukları hariç, havuz dışı
  gerçek yedek ıska; Hit@1 / Hit@3 / MRR):

| Yöntem | PL (752) | BL (623) | LL (798) | Olay ağırlıklı (2173) |
| --- | --- | --- | --- | --- |
| position_minutes | 0.511 / 0.868 / 0.692 | 0.470 / 0.839 / 0.666 | 0.492 / 0.855 / 0.680 | 0.492 / 0.855 / 0.680 |
| recent10 | 0.533 / 0.875 / 0.706 | 0.488 / 0.848 / 0.677 | 0.515 / 0.858 / 0.694 | 0.514 / 0.861 / 0.693 |
| **recent5** | 0.544 / 0.862 / 0.708 | 0.509 / 0.854 / 0.688 | 0.538 / 0.881 / 0.710 | **0.532 / 0.867 / 0.703** |

  Önceden konan kural sağlandı (5, 10'u üç ligde de MRR'de geçti) → motor varsayılanı 5. Ekrandaki
  cümle: "ilk sırada %53, ilk üçte %87 (3 lig)".
- **Sonuç:** `build_profiles` `replacements` yazar (İngiltere 285 satır; ortalama 2,8 aday; 5
  satırda aday yok — hepsi kaleci, yedek kalecisi ligde hiç oynamamış; 13 satırda ilk aday başka
  mevkiden; 228 satırda gözlenen yedek). Belirsiz yokluk 1025 (Faz 3 ile aynı): yoklukların
  yarıdan fazlasında ilk 11'de birden çok değişiklik olduğu için yerine geçen tek kişi belli değil.
- **API 0.4.0:** `TeamImpactOut.players[].replacement` (olası + gözlenen + belirsiz),
  `replacement_algorithm_version`; satır yoksa `None` (eski veriyle geriye uyumlu).
- **Web:** senaryo kartında "Yerine kim oynar?" — sıra, mevki · dakika, rol kartı bağlantısı,
  "Gerçekte N maç" etiketi; başka mevkiden aday soluk; "Yokken gerçekte" satırı ve neden notu;
  kuralın sınırları ve doğruluğu altta.
- **Doğrulama:** Python 264 test + ruff + mypy + 10 import sözleşmesi; JS 49 test + 4 tip
  kontrolü; derleme 131 kB gzip. Edge + `playwright-core`, 390/1440 px açık/koyu, Parquet ve Atlas
  API'sine karşı: yatay taşma 0, konsol hatası yok. Atlas'a `replacements` (285) yayınlandı;
  derin sağlık 200, başka kiracı 404.

**Bulgu (ürün için):** liste tanım gereği "son ilk 11 dışından". Salah için Firmino/Mané zaten
sahada → Ings (285 dk), Woodburn (8 dk): Liverpool'un ön üçlüsünün kadroda gerçek yedeği yok, kart
bunu dürüstçe gösteriyor. Lacazette'de filtre Ocak'ta ayrılan Sánchez ve Giroud'yu listeden
çıkarıyor; gerçekte en sık yerine geçen Aubameyang (4 maç) bugün ilk 11'de olduğu için olası
listede değil, "Yokken gerçekte" satırında görünüyor.

Açık kararlar:
- Pencere 5 maç: iki aday arasından aynı veride seçildi (hafif aşırı uyum riski; fark üç ligde
  tutarlı).
- Başka mevkiden aday gösterilsin mi (şu an sıranın sonunda, soluk) yoksa yalnızca aynı mevki mi?
- Belirsiz yokluklar (≈ %58) ileride ince mevki ya da giriş-çıkış dakikasıyla çözülebilir.
- Rol kartı sayfasında yedek yok (yalnızca senaryo kartında).
- 5c/5d'den devam: tasarım yönü onayı, kimlik doğrulama, profiller yalnızca İngiltere, Atlas ağ
  erişimi 0.0.0.0/0.

Sonraki dilim önerisi: transfer önerisi için piyasa değeri filtresi deneyi (backtest'e
`MarketContext` değerlerini bağla; ürünleştirmeden önce doğrula) ya da Almanya/İspanya
sonuçlarını Atlas'a yayınlayıp takım listesine lig seçici eklemek.
