"""Düğüm merkezli motif yardımcıları: en güçlü bağlantılar ve üçgenler.

Yön birleştirilir (a→b ve b→a toplanır): rol profili "kiminle birlikte oynuyor" sorusunu sorar.
"""

import networkx as nx

from nf_graph.graph import Graph
from nf_graph.metrics.registry import MetricLevel, register_metric


def _merged(graph: Graph) -> dict[str, dict[str, float]]:
    nb: dict[str, dict[str, float]] = {n: {} for n in graph.node_ids()}
    for e in graph.undirected().edges:
        if e.source == e.target:
            continue
        nb[e.source][e.target] = e.weight
        nb[e.target][e.source] = e.weight
    return nb


def top_links(graph: Graph, node: str, k: int = 3) -> list[tuple[str, float]]:
    """Düğümün en güçlü k bağlantısı (komşu, iki yönün toplam ağırlığı); eşitlikte kimlik sırası."""
    links = _merged(graph).get(node, {})
    return sorted(links.items(), key=lambda kv: (-kv[1], kv[0]))[:k]


def triangles_of(graph: Graph, node: str, k: int | None = None) -> list[tuple[str, str, float]]:
    """Düğümün içinde olduğu üçgenler: (b, c, yoğunluk), yoğunluğa göre azalan.

    Yoğunluk = üç kenar ağırlığının geometrik ortalaması / graftaki en büyük ağırlık (Onnela).
    """
    nb = _merged(graph)
    if node not in nb:
        return []
    max_w = max((w for links in nb.values() for w in links.values()), default=0.0)
    if max_w <= 0:
        return []
    mine = nb[node]
    result = []
    others = sorted(mine)
    for i, b in enumerate(others):
        for c in others[i + 1 :]:
            w_bc = nb[b].get(c)
            if w_bc:
                score = (mine[b] * mine[c] * w_bc) ** (1 / 3) / max_w
                result.append((b, c, score))
    result.sort(key=lambda t: (-t[2], t[0], t[1]))
    return result if k is None else result[:k]


@register_metric("local_clustering", level=MetricLevel.NODE)
def local_clustering(graph: Graph) -> dict[str, float]:
    """Ağırlıklı yerel kümelenme (Onnela, yönler birleşik): komşular da birbiriyle oynuyor mu?"""
    g = graph.undirected().to_networkx()
    values = nx.clustering(g, weight="weight")
    assert isinstance(values, dict)
    return {str(k): float(v) for k, v in values.items()}
