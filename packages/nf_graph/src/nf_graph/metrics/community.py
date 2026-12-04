"""Topluluk tespiti (yönsüz kopyada, ağırlıklı)."""

import networkx as nx

from nf_graph.graph import Graph
from nf_graph.metrics.registry import MetricLevel, register_metric


def _louvain_sets(graph: Graph, seed: int, resolution: float) -> list[set[str]]:
    g = graph.undirected().to_networkx()
    comms = nx.community.louvain_communities(g, weight="weight", resolution=resolution, seed=seed)
    # kararlı numaralandırma: en küçük düğüm kimliğine göre sırala
    return sorted((set(map(str, c)) for c in comms), key=min)


@register_metric("louvain", level=MetricLevel.COMMUNITY)
def louvain(graph: Graph, seed: int = 0, resolution: float = 1.0) -> dict[str, int]:
    """Düğüm → topluluk numarası. Aynı tohum aynı sonucu verir."""
    return {n: i for i, comm in enumerate(_louvain_sets(graph, seed, resolution)) for n in comm}


@register_metric("modularity", level=MetricLevel.GRAPH)
def modularity(graph: Graph, seed: int = 0, resolution: float = 1.0) -> float:
    """Louvain topluluklarının modülerliği: takım ne kadar alt gruplara ayrışmış."""
    sets = _louvain_sets(graph, seed, resolution)
    g = graph.undirected().to_networkx()
    if g.number_of_edges() == 0:
        return 0.0
    return float(nx.community.modularity(g, sets, weight="weight", resolution=resolution))
