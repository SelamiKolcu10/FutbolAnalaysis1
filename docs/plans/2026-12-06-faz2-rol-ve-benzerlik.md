# Faz 2 — Rol Parmak İzi ve Benzerlik Motorları (UYGULANDI — 2026-12-05/06, dal `faz2-rol-benzerlik`)

> Gece yol haritası Blok 7. Kullanıcı "Faz 2'ye başla" dedi; 3 karar için plandaki önerilen
> seçenekler uygulandı (aşağıda). Sonuçlar dosyanın sonunda.
> Mimari: `docs/mimari.md` → "Analiz motorları" (1. RoleProfile, 3. Similarity) ve "Doğrulama".

**Amaç:** "Bu oyuncu takımda ne iş görüyor?" ve "Ona en çok kim benziyor?" sorularını faz faz cevaplamak.

**Çıkış koşulu (mimari):** "Kendi kendini bulma" testinde SimRank, temel modellerden (istatistik vektörü, Node2Vec) iyi veya eşit sonuç veriyor.

## Kararlar (önerilen seçenekler uygulandı; değiştirmek istersen söyle)

1. **Faz grupları.** Önerim iki grup:
   - **hücum** = `build_up + attack + transition_to_attack`
   - **savunma** = `defence + transition_to_defence`

   `set_piece` ayrı tutulur ve profilde ayrı bir blok olur. Alternatif: 5 fazın her biri ayrı profil. Olay verisinde savunma fazları seyrek olduğu için ayrı profiller gürültülü olur.
2. **Node2Vec temel modeli.** Seçenekler:
   - **(a)** Kendi rastgele yürüyüşlerimiz + PPMI matrisinin SVD'si (NetMF yaklaşımı). Yeni ağır bağımlılık yok. **Önerim bu.**
   - **(b)** `gensim` ile klasik Node2Vec. Ağır bağımlılık getirir, NumPy 1.x kısıtıyla çakışma riski var.
3. **Oyuncu filtresi.** Benzerlik ve doğrulama için yarım sezonda ≥ 900 dakika öneriyorum. Daha az oynayanların profili gürültülü olur.

## Paket ve sınırlar

- `packages/nf_engines/`: `role/`, `similarity/`. Bağımlılıklar: `nf_graph`, `nf_core`, `numpy`, `scipy`.
- import-linter: motorlar adaptör, depo, zenginleştirme ve iş akışlarını import etmez. `nf_graph` ve `nf_core` motorları import etmez (katman sözleşmesi).
- **Motor registry'si:** `engines = Registry[...]("engine")`.
  - Her motorun girdi ve çıktısı Pydantic sözleşmesidir.
  - Çıktılar `Provenance` taşır: veri sürümü, motor sürümü, parametreler.
- Doğrulama kodu: `packages/nf_validation/` (→ `nf_engines`).
  - Motorlar doğrulamayı bilmez.
  - Burada yalnızca "kendi kendini bulma" testi var; tam backtest düzeneği Faz 3'te.

## Görevler

1. **`nf_graph` ek metrikleri**
   - `simrank_matrix`: seyrek matris tabanlı, ağırlıklı SimRank. `S = C · Wᵀ S W`, köşegen 1.
     - Neden: networkx'in saf Python SimRank'i lig ölçeğinde (~520 düğüm, 270 bin çift) yavaş.
     - Test: oyuncak graflarda `nx.simrank_similarity` ile eşitlik (ağırlıksız durumda).
   - `triangles_of` (düğümün içinde olduğu üçgenler) ve `top_links` (en güçlü k kenar).
2. **RoleProfile motoru** (`nf_engines/role/`)
   - Girdi: bir takımın maç listesi, faz grubu, oyuncu dakikaları.
   - Çıktı: `RoleProfile(player_id, team_id, phase_group, minutes, zone_share[24], pagerank, hub, authority, betweenness, top_links[3], triangles, press_out, press_in, xt_per90, provenance)`.
     - Bölge payları `player_zone`'dan normalize edilir.
     - Merkezilikler faz filtreli `pass_network`'ten hesaplanır.
     - Pres değerleri `defensive_chain`'den gelir.
     - Sayılar 90 dakikaya normalize edilir.
   - Testler: oyuncak maçta elle hesaplanan profil; faz filtresi; dakika normalizasyonu.
3. **Similarity motoru** (`nf_engines/similarity/`)
   - Lig çapında, faz grubu filtreli `player_zone` grafı üzerinde:
     - (i) `simrank_matrix`;
     - (ii) Personalized PageRank (tohum = oyuncu);
     - (iii) temel model: istatistik vektörü (90 dk başına aksiyon türü × bölge, kosinüs);
     - (iv) temel model: Node2Vec karşılığı (karar 2).
   - Çıktı: `SimilarityResult(query_player, method, phase_group, ranking[(player, skor)], provenance)`. Kadro içi ve lig çapı filtre seçenekleri var.
   - Faz faz benzerlik: aynı aday hücumda %90, savunmada %40 benzer çıkabilir.
4. **Kendi kendini bulma testi** (`nf_validation/self_retrieval.py`)
   - Sezon tarihle ikiye bölünür (ilk 19 hafta / son 19 hafta).
   - Her iki yarıda ≥ 900 dk oynayan oyuncuların ilk yarı profili, ikinci yarıdaki tüm oyuncular arasında sıralanır.
   - Ölçütler: Hit@1, Hit@5, Hit@10 ve MRR. Yöntem ve faz grubu başına tablo.
   - Sonuç `docs/plans/` altındaki planın sonuna ve `data/out/validation/` altına yazılır.
5. **İş akışı:** `nf_pipelines.build_profiles` lig profillerini üretir.
   - Sonuç katmanı MongoDB'de olacak (ADR 0001), ama MongoDB bağlantısı yok. Bu yüzden şimdilik Parquet'e (`data/results/`) yazılır.
   - MongoDB depo uygulaması, bağlantı bilgisi gelince `nf_storage`'a eklenir.

## Riskler ve notlar

- **Sızıntı:** xT ve faz etiketleri tüm sezondan üretiliyor. Kendi kendini bulma testinde bu kabul edilebilir (aynı oyuncu iki yarıda). Transfer backtest'inde (Faz 4) tarih kesmeli fit şart.
- **Pres verisi seyrek** (Faz 1b sonucu). Savunma profili zayıf kalabilir; adaptörde ikili mücadeleleri korumak Faz 2 öncesi veya sırasında ele alınabilir.
- **Mevki karışması:** SimRank doğal olarak aynı bölgedeki oyuncuları benzer bulur; bu istenen davranış. Kaleciler ayrı tutulmalı (`position == "GK"` filtresi).

## Tahmini iş

~6–8 görev; gece oturumu ölçeğinde bir tam iş.

## Sonuçlar (2026-12-06)

### Uygulanan

| Görev | Nerede |
| --- | --- |
| Ek metrikler | `nf_graph/metrics/matrix.py` (`simrank_matrix`, `normalized=`), `metrics/motifs.py` (`top_links`, `triangles_of`, `local_clustering`) |
| RoleProfile | `nf_engines/role/profile.py`: faz grubu başına bölge payı, PageRank, hub/authority, köprülük, kümelenme, en güçlü 3 bağlantı, 3 üçgen, pres çıkış/giriş, xT (90 dk başına) |
| Similarity | `nf_engines/similarity/`: `simrank`, `ppr`, `stats_vector`, `netmf`; kadro içi / lig çapı |
| Kendi kendini bulma | `nf_validation/self_retrieval.py` + eşleştirilmiş bootstrap karşılaştırması |
| İş akışları | `build_profiles` (→ `data/results/public/role_profiles.parquet`), `validate_similarity`, `similar_players` |

### Kendi kendini bulma — Premier League 17/18

İlk 190 maç ile son 190 maç karşılaştırıldı. 133 sorgu vardı: iki yarıda da ≥ 900 dk oynayan, kaleci olmayan oyuncular. Aday havuzu 197 oyuncuydu.

| Faz grubu | Yöntem | Hit@1 | Hit@5 | Hit@10 | MRR |
| --- | --- | ---: | ---: | ---: | ---: |
| in_possession | **simrank** | 0.368 | 0.662 | 0.812 | **0.509** |
| in_possession | stats_vector | 0.368 | 0.669 | 0.820 | 0.511 |
| in_possession | netmf | 0.218 | 0.496 | 0.722 | 0.353 |
| in_possession | ppr | 0.060 | 0.331 | 0.511 | 0.198 |
| out_of_possession | **simrank** | 0.083 | 0.301 | 0.489 | **0.208** |
| out_of_possession | stats_vector | 0.075 | 0.286 | 0.474 | 0.189 |
| out_of_possession | netmf | 0.068 | 0.241 | 0.368 | 0.168 |
| out_of_possession | ppr | 0.023 | 0.203 | 0.361 | 0.130 |
| set_piece | **simrank** | 0.233 | 0.489 | 0.647 | **0.365** |
| set_piece | stats_vector | 0.165 | 0.489 | 0.662 | 0.323 |
| set_piece | netmf | 0.105 | 0.331 | 0.496 | 0.227 |
| set_piece | ppr | 0.068 | 0.316 | 0.526 | 0.200 |

SimRank − taban MRR farkı, %95 bootstrap aralığıyla verildi. "eşit" = aralık 0'ı içeriyor.

| Faz grubu | Karşılaştırma | Fark | %95 aralık | Sonuç |
| --- | --- | ---: | --- | --- |
| in_possession | − stats_vector | −0.002 | [−0.030, +0.026] | eşit |
| in_possession | − netmf | +0.157 | [+0.091, +0.223] | iyi |
| out_of_possession | − stats_vector | +0.019 | [−0.019, +0.055] | eşit |
| out_of_possession | − netmf | +0.041 | [−0.006, +0.088] | eşit |
| set_piece | − stats_vector | +0.043 | [−0.015, +0.105] | eşit |
| set_piece | − netmf | +0.138 | [+0.062, +0.214] | iyi |

**Çıkış koşulu: sağlandı.** SimRank hiçbir faz grubunda tabanlardan anlamlı biçimde kötü değil.

### Önemli bulgular

1. **Ham SimRank başarısızdı, normalize edildi.** İlk çalıştırmada SimRank hücumda MRR 0.19 aldı ve en kötü yöntemdi. Ham SimRank bir iç çarpım gibi çalışıyor: tek bölgede yoğunlaşan aday herkese yüksek skor alıyor. Öz-benzerliğe bölünce (çekirdek kosinüsü) MRR 0.51'e çıktı. Diğer iki hipotez çürütüldü:
   - Bilgi eksikliği değil: graf özelliklerinin kosinüsü, istatistik vektörü kadar iyi.
   - C parametresi etkisiz.

   Aynı normalizasyon PPR'yi kötüleştirdi, bu yüzden PPR'ye uygulanmadı. Deney betikleri commit'lenmedi.
2. **Ayar riski.** Normalizasyon kararı İngiltere test sonuçları görülerek verildi. Bu yüzden görülmemiş liglerde (Almanya, İspanya) de doğrulandı; sonuçlar aşağıda.
3. **xT tanımı.** `nf_enrich.xt` başarısız harekete −başlangıç cezası veriyor. Bu yüzden net xT'de De Bruyne'nin sezonu ≈ 0 çıkıyor ve sıralamanın başında stoperler var. Profilde iki alan var:
   - `xt_per90`: standart tanım, yalnızca başarılı hareketler. Bu tanımla De Bruyne, Sánchez, Özil başta.
   - `xt_net_per90`: cezalı tanım.

   **Karar senin:** nf_enrich'in varsayılanı standart tanıma çekilsin mi?
4. **Skorlar kalibre değil.** Normalize SimRank skorları 0.95–0.99 aralığına sıkışıyor. Sıralama için doğru, ama "%90 benzer" gibi yüzde olarak gösterilmemeli. Arayüzde lig içi yüzdelik dilim kullanılmalı (Faz 5).
5. **Savunma profili zayıf.** Savunma fazında Hit@10 ≈ 0.49. Olay verisinde savunma aksiyonu seyrek, bu beklenen bir sonuç (Faz 1b notu). İkili mücadeleleri adaptörde korumak bu sonucu iyileştirebilir.
6. **Sezon içinde takım değiştiren oyuncular** (ör. Sánchez, Ocak'ta Arsenal'den Man United'a) rol profilinde iki takımda ayrı satır olarak görünüyor. Benzerlik motorunda ise tek örneklem olarak, en çok dakika aldığı takımla yer alıyor.

### Görülmemiş liglerde doğrulama (normalizasyon kararından sonra, ayar yapılmadan)

| Lig | Sorgu / aday | SimRank MRR (hücum / savunma / duran top) | stats_vector MRR | netmf MRR | Çıkış koşulu |
| --- | --- | --- | --- | --- | --- |
| Bundesliga 17/18 (wyscout:426) | 109 / 154 | 0.454 / 0.220 / 0.389 | 0.465 / 0.188 / 0.325 | 0.310 / 0.184 / 0.226 | sağlandı |
| La Liga 17/18 (wyscout:795) | 141 / 200 | 0.475 / 0.205 / 0.395 | 0.474 / 0.236 / 0.365 | 0.330 / 0.177 / 0.229 | sağlandı |

Her iki ligde de aynı örüntü var:
- SimRank, istatistik vektörüyle istatistiksel olarak eşit.
- Hücumda ve duran topta NetMF'ten anlamlı biçimde iyi.
- La Liga savunma fazında SimRank − stats_vector farkı −0.031 [−0.071, +0.005]. Sınırda olsa da aralık 0'ı içerdiği için "eşit" sayılıyor.

Normalizasyon kararı İngiltere'ye özgü bir ayar değil. Ayrıntılar `data/out/validation/wyscout_<id>/` altında.
