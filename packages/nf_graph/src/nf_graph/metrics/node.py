"""Düğüm düzeyi metrikler. En kısa yol tabanlılar `distance = 1 / weight` kullanır."""

from collections.abc import Mapping

import networkx as nx
import numpy as np

from nf_graph.graph import Graph
from nf_graph.metrics.registry import MetricError, MetricLevel, register_metric

NodeValues = dict[str, float]
NODE = MetricLevel.NODE


def _floats(values: Mapping[str, float]) -> NodeValues:
    return {str(k): float(v) for k, v in values.items()}


@register_metric("degree", level=NODE)
def degree(graph: Graph) -> NodeValues:
    """Toplam bağlantı sayısı (ağırlıksız; yönlüde giriş + çıkış)."""
    return _floats(dict(graph.to_networkx().degree()))


@register_metric("in_degree", level=NODE, directed_only=True)
def in_degree(graph: Graph) -> NodeValues:
    return _floats(dict(graph.to_networkx().in_degree()))  # type: ignore[attr-defined]


@register_metric("out_degree", level=NODE, directed_only=True)
def out_degree(graph: Graph) -> NodeValues:
    return _floats(dict(graph.to_networkx().out_degree()))  # type: ignore[attr-defined]


@register_metric("strength", level=NODE)
def strength(graph: Graph) -> NodeValues:
    """Ağırlıklı derece: düğüme değen kenar ağırlıklarının toplamı."""
    return _floats(dict(graph.to_networkx().degree(weight="weight")))


@register_metric("pagerank", level=NODE)
def pagerank(graph: Graph, alpha: float = 0.85) -> NodeValues:
    return _floats(nx.pagerank(graph.to_networkx(), alpha=alpha, weight="weight"))


@register_metric("personalized_pagerank", level=NODE)
def personalized_pagerank(
    graph: Graph, personalization: Mapping[str, float], alpha: float = 0.85
) -> NodeValues:
    """Rastgele yürüyüş tohum düğümlere geri döner; tohuma 'yakınlık' ölçer."""
    return _floats(
        nx.pagerank(
            graph.to_networkx(),
            alpha=alpha,
            personalization=dict(personalization),
            weight="weight",
        )
    )


def _hits(graph: Graph) -> tuple[NodeValues, NodeValues]:
    g = graph.to_networkx()
    if g.number_of_edges() == 0:
        zero = dict.fromkeys(graph.node_ids(), 0.0)
        return zero, dict(zero)
    hubs, authorities = nx.hits(g, max_iter=1000, normalized=True)
    return _floats(hubs), _floats(authorities)


@register_metric("hub", level=NODE)
def hub(graph: Graph) -> NodeValues:
    """HITS hub: iyi 'dağıtıcılara' pas veren düğüm."""
    return _hits(graph)[0]


@register_metric("authority", level=NODE)
def authority(graph: Graph) -> NodeValues:
    """HITS authority: iyi dağıtıcılardan pas alan düğüm."""
    return _hits(graph)[1]


@register_metric("betweenness", level=NODE)
def betweenness(graph: Graph, normalized: bool = True) -> NodeValues:
    """Köprülük: en kısa yolların ne kadarı bu düğümden geçiyor."""
    g = graph.to_networkx()
    return _floats(nx.betweenness_centrality(g, weight="distance", normalized=normalized))


@register_metric("closeness", level=NODE)
def closeness(graph: Graph) -> NodeValues:
    """Yakınlık (yönlüde düğüme gelen mesafelerle)."""
    return _floats(nx.closeness_centrality(graph.to_networkx(), distance="distance"))


@register_metric("eigenvector", level=NODE)
def eigenvector(graph: Graph) -> NodeValues:
    g = graph.to_networkx()
    if g.number_of_edges() == 0:
        return dict.fromkeys(graph.node_ids(), 0.0)
    try:
        values = nx.eigenvector_centrality_numpy(g, weight="weight")
    except (nx.NetworkXException, ArithmeticError) as exc:
        raise MetricError(f"özvektör merkeziliği hesaplanamadı: {exc}") from exc
    return {k: abs(v) for k, v in _floats(values).items()}


def _largest_eigenvalue(graph: Graph) -> float:
    g = graph.to_networkx()
    if g.number_of_nodes() == 0:
        return 0.0
    adj = nx.to_numpy_array(g, nodelist=graph.node_ids(), weight="weight")
    return float(np.max(np.abs(np.linalg.eigvals(adj))))


@register_metric("katz", level=NODE)
def katz(graph: Graph, alpha_ratio: float = 0.85, beta: float = 1.0) -> NodeValues:
    """Katz merkeziliği; alpha = alpha_ratio / λmax (ağırlık ölçeğinden bağımsız, yakınsak)."""
    lam = _largest_eigenvalue(graph)
    alpha = alpha_ratio / lam if lam > 0 else 0.1
    return _floats(nx.katz_centrality_numpy(graph.to_networkx(), alpha=alpha, beta=beta))


@register_metric("flow_centrality", level=NODE)
def flow_centrality(graph: Graph) -> NodeValues:
    """Akım-akışı arasındalığı (yönsüz). Top akışı tek en kısa yoldan değil tüm yollardan
    yayılır varsayımı. 3'ten küçük bileşenlerdeki düğümler 0 alır."""
    g = graph.undirected().to_networkx()
    result = dict.fromkeys(graph.node_ids(), 0.0)
    for comp in nx.connected_components(g):
        if len(comp) >= 3:
            sub = g.subgraph(comp)
            result.update(_floats(nx.current_flow_betweenness_centrality(sub, weight="weight")))
    return result
