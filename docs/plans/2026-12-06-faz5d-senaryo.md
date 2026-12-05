# Faz 5d — Ortalama konum + "Giderse ne olur?" senaryo ekranı (dal `faz5d-senaryo`, `faz5c-web`'den)

Faz 5c'nin önerdiği sonraki dilim: (1) ağ düğümleri bölge ağırlık merkezinde saha ortasına
sıkışıyordu → rol motoruna gerçek ortalama konum; (2) vazgeçilmezlik motoru (Faz 3) için sonuç
koleksiyonu, API ucu ve web ekranı.

## Kararlar (önerilen varsayılanlar — açık karar olarak listelenir)

- **Ortalama konum = bölge paylarıyla aynı temaslar:** `player_zone` kurucusu oyuncu
  düğümlerine `x`, `y` (seçili ilişkilerdeki temasların ortalaması: pas başlangıcı, pas alma
  noktası, savunma aksiyonu) ekler (kurucu 1.1.0). `RoleProfile.avg_x/avg_y: float | None`
  (rol motoru 1.2.0); eski satırlar `None` ile geçerli kalır. Arayüzde "ortalama temas
  konumu"; değer yoksa bölge ağırlık merkezine düşer.
- **Etki sonuçları önceden hesaplanır:** `build_profiles` ayrıca `impacts` koleksiyonu yazar
  (takım × düzenli oyuncu; yalnızca hücum fazı — Faz 3 doğrulaması bu fazda yapıldı). Satırda
  simüle düşüş (4 metrik), gözlenen etki (`n_absent`, `n_present`, metrik → etki) ya da `None`,
  takımın sezon taban değerleri. API isteğe bağlı hesap yapmaz (kanonik veriye erişmez).
- **Ürün dili (Faz 3 bulgusu, Spearman +0.16):** simüle etki "yapısal bağımlılık" (ağdan
  çıkarınca ne kadar bozuluyor), gözlenen etki "yokken gerçekte" ve her zaman maç sayısıyla; iki
  sayı yan yana, tek "vazgeçilmezlik skoru" yok. Gözlenen etki yoksa nedeni yazılır (< 3 yok maçı).
- **Varsayılan sıralama metriği `global_efficiency`** (yapısal; `pass_volume` yalnızca oyuncunun
  pas payını ölçer). Seçici ile değişir; metrik adları ve açıklamaları `domain`'de.
- **Ekran:** `/teams/:teamId/scenario?oyuncu=…&metrik=…` (durum URL'de; seçim yoksa en büyük yapısal düşüş). Saha: pas ağı, seçili
  oyuncu soluk + bağlantıları kesik; liste: düzenli oyuncular seçili metriğe göre; kart: dört
  metrik için simüle/gözlenen yan yana. Giriş: takım ekranında sekme bağlantısı, oyuncu
  kartında "Giderse ne olur?".
- **API:** `GET /v1/teams/{team_id}/impact` → `TeamImpactOut` (404: sonuç yok).

## Görevler

1. `player_zone` düğüm konumu + `RoleProfile.avg_x/avg_y` (+ testler).
2. `impact_rows` (nf_pipelines) + `build_profiles` yazımı (+ test).
3. `nf_services.ImpactService` + `GET /v1/teams/{id}/impact` + OpenAPI dışa aktarım (+ testler).
4. `api-client` tip üretimi; `domain`: etki metrikleri, sıralama, ağdan düğüm çıkarma, hook
   (+ testler); ağ düğümü ortalama konumdan.
5. `apps/web`: senaryo ekranı + giriş bağlantıları (+ test).
6. Doğrulama: Python + JS testleri, tip kontrol, derleme, yerel Parquet ve Atlas'a yayın,
   390/1440 px açık/koyu ekran görüntüsü. Sonuçlar.

## Sonuçlar (2026-12-05) — UYGULANDI

- **Ortalama konum:** `player_zone` 1.1.0 oyuncu düğümüne `x`, `y`, `touches`; rol motoru 1.2.0
  `avg_x/avg_y` (1587 profilin 1553'ünde; temassız profillerde `None`). Ağ ve ısı haritası
  bunu kullanır; eski satırda bölge ağırlık merkezine düşer. Gerçek konumla da ağ orta saha
  çizgisi çevresinde toplanıyor: hücum fazı temas ortalaması bu — artık yaklaşım hatası değil.
- **Etki:** `build_profiles` `impacts` yazar (İngiltere: 285 satır, 20 takım, 211'inde gözlenen
  etki; akış ≈ 2,5 dk). `ImpactService`, `GET /v1/teams/{id}/impact` (API 0.3.0).
- **Web:** `/teams/:id/scenario?oyuncu=&metrik=` — oyuncu çıkarılmış ağ (kopan bağlantılar
  kesik), ölçüt seçici, düzenli oyuncular yapısal düşüşe göre, kartta yapısal/gerçekte yan yana
  (ortak ölçek, ±%25'te kırpma çentikli, gözlenen etki maç sayısıyla ya da nedeniyle). Giriş:
  takım ekranı başlığı ("Senaryo") ve seçili oyuncu kartı ("Giderse ne olur?").
- **Doğrulama:** Python 254 test + ruff + mypy + 10 import sözleşmesi; JS 45 test + 4 tip
  kontrolü; derleme 130 kB gzip. Edge + `playwright-core` ile 390/1440 px açık/koyu, hem
  Parquet hem Atlas API'sine karşı: yatay taşma 0, konsol hatası yok. Atlas'a `role_profiles`
  (1587), `teams` (20), `impacts` (285) yayınlandı; derin sağlık, 200, başka kiracı 404.
- **Görsel doğrulamada bulunan:** (1) tek uç gözlenen değer (Lovren, ağın bütünlüğü +%55) kart
  çubuklarını eziyordu → ortak ölçek ±%25 kırpma (`changeDomain`); (2) iki yönlü çubukta sıfır
  ortadaydı, pozitifler genişliğin yarısını kullanıyordu → sıfır orantılı; (3) çıkarılan
  oyuncunun etiketi komşu noktayla çakışıp çizilmiyordu → öncelikli etiket.

**Bulgu (ürün için önemli):** ligin en büyük yapısal bağımlılıkları (topun dolaşımı: Doucouré
%36, Mooy %25, Xhaka %24, Azpilicueta %23, Matić %20) hiç ya da neredeyse hiç maç kaçırmayan
oyuncular — gözlenen etkileri bu yüzden ölçülemiyor. "Gerçekte" sütunu tam da en önemli
oyuncularda boş; bu bir veri hatası değil, hocanın onları dinlendirmemesinin sonucu. Ekran
bunu açıkça yazıyor.

Açık kararlar:
- Varsayılan ölçüt `global_efficiency`; kırpma sınırı ±%25; senaryo yalnızca hücum fazı.
- "Yerine kim oynar?" henüz yok. Faz 3'te en iyi tahminci "aynı mevki + en çok dakika"
  (Hit@1 ≈ 0,5) — ucuz ve dürüst; sonraki dilimde senaryo kartına "olası yedek" olarak eklenebilir.
- Oyuncu rol kartı sayfasından senaryoya doğrudan bağlantı yok (takım ekranından var).
- 5c'den devam: tasarım yönü onayı, kimlik doğrulama, profiller yalnızca İngiltere.

Sonraki dilim önerisi: senaryo kartına olası yedek (mevki + dakika) → aday listesi/karşılaştırma
(benzerlik + piyasa değeri filtresi; veri yüklü, bağlanmadı).
