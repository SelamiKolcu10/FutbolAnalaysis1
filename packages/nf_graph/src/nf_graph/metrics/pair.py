"""Düğüm çifti metrikleri: benzerlik ve bağlantı tahmini temelleri."""

import itertools
import math
from collections.abc import Iterable

import networkx as nx

from nf_graph.graph import Graph
from nf_graph.metrics.registry import MetricLevel, register_metric

Pair = tuple[str, str]
PairValues = dict[Pair, float]
PAIR = MetricLevel.PAIR


@register_metric("simrank", level=PAIR)
def simrank(graph: Graph, importance_factor: float = 0.8, max_iterations: int = 100) -> PairValues:
    """SimRank: benzer düğümlerden bağlantı alan düğümler benzerdir (yönlüde giriş komşuları)."""
    sim = nx.simrank_similarity(
        graph.to_networkx(), importance_factor=importance_factor, max_iterations=max_iterations
    )
    assert isinstance(sim, dict)  # kaynak düğüm verilmediğinde tüm çiftler döner
    return {(str(u), str(v)): float(s) for u, row in sim.items() for v, s in row.items()}


def _pairs(graph: Graph, pairs: Iterable[Pair] | None) -> list[Pair]:
    if pairs is not None:
        return list(pairs)
    return list(itertools.combinations(graph.node_ids(), 2))


def _neighbours(graph: Graph) -> dict[str, set[str]]:
    g = graph.undirected().to_networkx()
    return {n: set(g.neighbors(n)) for n in g.nodes}


@register_metric("common_neighbors", level=PAIR)
def common_neighbors(graph: Graph, pairs: Iterable[Pair] | None = None) -> PairValues:
    nb = _neighbours(graph)
    return {(u, v): float(len(nb[u] & nb[v])) for u, v in _pairs(graph, pairs)}


@register_metric("jaccard", level=PAIR)
def jaccard(graph: Graph, pairs: Iterable[Pair] | None = None) -> PairValues:
    nb = _neighbours(graph)
    result: PairValues = {}
    for u, v in _pairs(graph, pairs):
        union = nb[u] | nb[v]
        result[(u, v)] = len(nb[u] & nb[v]) / len(union) if union else 0.0
    return result


@register_metric("adamic_adar", level=PAIR)
def adamic_adar(graph: Graph, pairs: Iterable[Pair] | None = None) -> PairValues:
    """Ortak komşuların 1 / log(derece) toplamı: az bağlantılı ortak komşu daha anlamlı."""
    nb = _neighbours(graph)
    return {
        (u, v): sum(1.0 / math.log(len(nb[w])) for w in nb[u] & nb[v] if len(nb[w]) > 1)
        for u, v in _pairs(graph, pairs)
    }
