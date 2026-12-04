"""Graf düzeyi metrikler ve dağılımlar (motif frekansları)."""

import networkx as nx
import numpy as np

from nf_graph.graph import Graph
from nf_graph.metrics.node import _largest_eigenvalue
from nf_graph.metrics.registry import MetricLevel, compute, register_metric

GRAPH = MetricLevel.GRAPH


@register_metric("density", level=GRAPH)
def density(graph: Graph) -> float:
    return float(nx.density(graph.to_networkx()))


@register_metric("clustering", level=GRAPH)
def clustering(graph: Graph) -> float:
    """Ağırlıklı ortalama kümelenme (yönsüz kopyada): takımda üçgen paslaşma eğilimi."""
    g = graph.undirected().to_networkx()
    if g.number_of_nodes() == 0:
        return 0.0
    return float(nx.average_clustering(g, weight="weight"))


@register_metric("global_efficiency", level=GRAPH)
def global_efficiency(graph: Graph) -> float:
    """Sıralı düğüm çiftleri üzerinden 1 / en kısa mesafe ortalaması (mesafe = 1 / ağırlık)."""
    g = graph.to_networkx()
    n = g.number_of_nodes()
    if n < 2:
        return 0.0
    total = 0.0
    for source, dists in nx.all_pairs_dijkstra_path_length(g, weight="distance"):
        total += sum(1.0 / d for target, d in dists.items() if target != source and d > 0)
    return total / (n * (n - 1))


@register_metric("algebraic_connectivity", level=GRAPH)
def algebraic_connectivity(graph: Graph) -> float:
    """Laplasyenin ikinci en küçük özdeğeri: ağın tek parça kalma direnci. Kopuksa 0."""
    g = graph.undirected().to_networkx()
    if g.number_of_nodes() < 2 or not nx.is_connected(g):
        return 0.0
    lap = nx.laplacian_matrix(g, weight="weight").toarray()
    return float(np.sort(np.linalg.eigvalsh(lap))[1])


@register_metric("largest_eigenvalue", level=GRAPH)
def largest_eigenvalue(graph: Graph) -> float:
    """Ağırlıklı komşuluk matrisinin spektral yarıçapı."""
    return _largest_eigenvalue(graph)


def gini_coefficient(values: list[float]) -> float:
    """0 = tam eşit dağılım; (n-1)/n = tek düğümde toplanmış."""
    arr = np.asarray(values, dtype=float)
    if arr.size == 0 or arr.sum() == 0:
        return 0.0
    diffs = np.abs(arr[:, None] - arr[None, :]).sum()
    return float(diffs / (2 * arr.size**2 * arr.mean()))


@register_metric("gini", level=GRAPH)
def gini(graph: Graph, centrality: str = "pagerank") -> float:
    """Bir düğüm metriğinin dağılımındaki eşitsizlik: takım tek oyuncuya ne kadar bağımlı."""
    return gini_coefficient(list(compute(centrality, graph).values()))


@register_metric("triad_census", level=MetricLevel.DISTRIBUTION, directed_only=True)
def triad_census(graph: Graph) -> dict[str, float]:
    """Yönlü 16 triad türünün sayıları (motif frekansları). Ağırlıksız."""
    g = graph.to_networkx()
    assert isinstance(g, nx.DiGraph)  # directed_only: compute yönsüz grafı reddeder
    census = nx.triadic_census(g)
    return {k: float(v) for k, v in census.items()}
