# Faz 2 — Rol Parmak İzi ve Benzerlik Motorları (PLAN — onay bekliyor)

> Gece yol haritası Blok 7. Bu plan sabah onayına sunulur, uygulanmadı.
> Mimari: `docs/mimari.md` → "Analiz motorları" (1. RoleProfile, 3. Similarity) ve "Doğrulama".

**Amaç:** "Bu oyuncu takımda ne iş görüyor?" ve "Ona en çok kim benziyor?" sorularını faz faz cevaplamak.

**Çıkış koşulu (mimari):** "Kendi kendini bulma" testinde SimRank, temel modellerden (istatistik vektörü, Node2Vec) iyi veya eşit sonuç veriyor.

## Senin kararın gereken 3 nokta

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
