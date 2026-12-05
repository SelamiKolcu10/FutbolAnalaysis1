"""Matris tabanlı metrikler: lig ölçeğindeki graflarda (yüzlerce düğüm) saf Python döngüleri
yerine NumPy. Düğüm sırası her zaman `graph.node_ids()` sırasıdır."""

import numpy as np
import numpy.typing as npt

from nf_graph.graph import Graph
from nf_graph.metrics.registry import MetricLevel, register_metric

Matrix = npt.NDArray[np.float64]


def adjacency_matrix(graph: Graph) -> tuple[list[str], Matrix]:
    """A[i, j] = i → j kenar ağırlığı; yönsüz grafta simetrik."""
    ids = graph.node_ids()
    index = {n: k for k, n in enumerate(ids)}
    adj = np.zeros((len(ids), len(ids)))
    for e in graph.edges:
        i, j = index[e.source], index[e.target]
        adj[i, j] += e.weight
        if not graph.directed and i != j:
            adj[j, i] += e.weight
    return ids, adj


def column_stochastic(adj: Matrix) -> Matrix:
    """Her sütunu toplamına böler (giriş komşularına göre normalize); boş sütun sıfır kalır."""
    sums = adj.sum(axis=0)
    safe = np.where(sums > 0, sums, 1.0)
    result: Matrix = adj / safe
    return result


def simrank_matrix(
    graph: Graph,
    importance_factor: float = 0.8,
    max_iterations: int = 100,
    tolerance: float = 1e-4,
) -> tuple[list[str], Matrix]:
    """Ağırlıklı SimRank: S ← C · Wᵀ S W, köşegen 1; W giriş ağırlıklarıyla sütun-normalize.

    Ağırlıksız grafta `nx.simrank_similarity` ile aynı sonucu verir. Ağırlıklıda iki düğümün
    giriş komşuları ağırlık paylarıyla eşleşir (ör. oyuncunun bölge dağılımı).
    """
    if not 0 < importance_factor < 1:
        raise ValueError("importance_factor (0, 1) aralığında olmalı")
    ids, adj = adjacency_matrix(graph)
    w = column_stochastic(adj)
    sim = np.eye(len(ids))
    for _ in range(max_iterations):
        new = importance_factor * (w.T @ sim @ w)
        np.fill_diagonal(new, 1.0)
        if np.allclose(new, sim, atol=tolerance):
            return ids, new
        sim = new
    return ids, sim


@register_metric("simrank_weighted", level=MetricLevel.PAIR)
def simrank_weighted(
    graph: Graph, importance_factor: float = 0.8, max_iterations: int = 100
) -> dict[tuple[str, str], float]:
    """`simrank_matrix`'in tüm çiftler sözlüğü (küçük graflar için; büyükte matrisi kullan)."""
    ids, sim = simrank_matrix(graph, importance_factor, max_iterations)
    return {(u, v): float(sim[i, j]) for i, u in enumerate(ids) for j, v in enumerate(ids)}
