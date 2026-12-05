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
