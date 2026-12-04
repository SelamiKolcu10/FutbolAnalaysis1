# Faz 1a — Ortak Graf Nesnesi, Dönüşümler ve Metrik Kütüphanesi

> Gece yol haritası Blok 4. Üst plan: `docs/plans/2026-12-05-gece-yol-haritasi.md`.

**Amaç:** Tüm graf kurucuların döneceği ortak `Graph` nesnesi, kurucudan bağımsız dönüşümler ve registry'ye kayıtlı, oyuncak graflarla test edilmiş metrik kütüphanesi. Futbola dair yorum yok; aynı kod pas ağında da kulüp ağında da çalışır.

**Paket:** `packages/nf_graph/`
- Bağımlılıklar: `nf_core`, `networkx`, `numpy`, `scipy`.
- import-linter: `nf_graph` adaptör, depo, zenginleştirme ve iş akışlarını import etmez; `pandas/pyarrow/duckdb/socceraction` da yasak.

## Tasarım

- **`graph.py`**
  - `GraphCard`: üst veri kartı. Alanlar: `kind` (kurucu adı), `builder_version`, `scope` (`match | matches | season | window`), `match_ids`, `team_id`, `phases` (boş = tüm fazlar), `weight` (`count`, `xt` …), `params`.
  - `Node(node_id, kind, attrs)` ve `Edge(source, target, weight ≥ 0, attrs)`.
  - `Graph(card, nodes, edges, directed=True)`. Doğrulama: kenar uçları düğümlerde var, düğüm kimlikleri tekil, kenar çiftleri tekil.
  - Yardımcılar: `to_networkx`, `undirected` (iki yönlü ağırlıklar toplanır).
- **Mesafe:** En kısa yol tabanlı metrikler (betweenness, closeness, verimlilik) `mesafe = 1 / ağırlık` kullanır. Daha çok pas, daha yakın demektir.
- **`metrics/`**
  - `MetricLevel` (`node | pair | graph | distribution | community`) ve `MetricSpec`.
  - `@register_metric(ad, level=…, graph_kinds=None, version=…)` ve `compute(ad, graph, **params)`. `compute`, metriğin desteklemediği graf türünde `MetricError` verir.
  - **Düğüm:** `degree, in_degree, out_degree, strength, pagerank, personalized_pagerank, hub, authority, betweenness, closeness, eigenvector, katz, flow_centrality`. `flow_centrality` yönsüz grafta akım-akışı arasındalığıdır; olay dizisi tabanlı "flow centrality" motor katmanında ele alınacak.
  - **Düğüm çifti:** `simrank, jaccard, adamic_adar, common_neighbors`.
  - **Graf:** `density, clustering, global_efficiency, algebraic_connectivity, largest_eigenvalue, gini` (parametre: düğüm metriği, varsayılan PageRank), `modularity`.
  - **Dağılım:** `triad_census` (yönlü 16 triad türü, motif frekansları).
  - **Topluluk:** `louvain` (tohumlu, tekrar üretilebilir).
  - Node2Vec ve GraphWave Faz 2'de benzerlik temel modelleriyle birlikte yazılacak.
- **`transforms.py`:** `threshold`, `remove_nodes`, `normalize_per_90(pair_minutes)`, `merge_layers` (ağırlıklı toplam, katman başına kenar özniteliği), `null_model` (derece korumalı kenar takası, tohumlu), `time_windows(start, end, size, step)`.

## Testler (oyuncak graflar, sonuç elle bilinir)

- **Yıldız:** merkezin PageRank'i, giriş derecesi ve authority değeri en yüksek.
- **Yol a–b–c:** b'nin arasındalığı ve akış merkeziliği en yüksek; cebirsel bağlantılılık 1.
- **K3 / K4:** yoğunluk 1, kümelenme 1, verimlilik 1, en büyük özdeğer n−1.
- **Gini:** eşit dağılım 0; tek düğüm hepsi → (n−1)/n.
- **SimRank:** öz-benzerlik 1, simetrik düğümler eşit. **Jaccard / Adamic-Adar / ortak komşu:** elle hesaplanan değerler.
- **Louvain:** iki klik + köprü → 2 topluluk.
- **Triad census:** 3 düğümlü elle kurulan graf.
- **Dönüşümler:** eşik, düğüm çıkarma, normalleştirme, katman birleştirme, null model (giriş/çıkış dereceleri ve toplam ağırlık korunur), pencereler.

## Sonuç (uygulama sonunda doldurulur)

**Durum: tamamlandı (2026-12-05 gece).** 29 test (graf nesnesi 6, dönüşüm 9, metrik 14), 5 import-linter sözleşmesi.

- 26 kayıtlı metrik:
  - **Düğüm (13):** degree, in/out_degree, strength, pagerank, personalized_pagerank, hub, authority, betweenness, closeness, eigenvector, katz, flow_centrality
  - **Çift (4):** simrank, jaccard, adamic_adar, common_neighbors
  - **Graf (8):** density, clustering, global_efficiency, algebraic_connectivity, largest_eigenvalue, gini, modularity; dağılım: triad_census
  - **Topluluk:** louvain
- Katz'ın `alpha` değeri λmax'a göre ölçeklenir (`alpha_ratio=0.85`). Böylece ağırlık ölçeği ne olursa olsun yakınsar.
- Not: networkx 3.7 (types-networkx ile tipli). Büyük graflarda SimRank O(n²) bellek ister; PlayerZoneGraph lig ölçeğinde Faz 2'de ölçülecek.
