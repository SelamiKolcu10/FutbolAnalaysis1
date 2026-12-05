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
    normalized: bool = False,
) -> tuple[list[str], Matrix]:
    """Ağırlıklı SimRank: S ← C · Wᵀ S W, köşegen 1; W giriş ağırlıklarıyla sütun-normalize.

    Ağırlıksız grafta `nx.simrank_similarity` ile aynı sonucu verir. Ağırlıklıda iki düğümün
    giriş komşuları ağırlık paylarıyla eşleşir (ör. oyuncunun bölge dağılımı).

    `normalized=True`: K = C · Wᵀ S W (köşegen sıfırlanmadan) ve K[u,v] / √(K[u,u] · K[v,v]).
    Ham SimRank bir iç çarpım gibidir: komşuluğu tek noktada yoğunlaşan düğüm herkese yüksek
    skor alır. Öz-benzerliğe bölmek bunu giderir (SimRank çekirdeğinde kosinüs). Giriş komşusu
    olmayan düğümün satırı 0, köşegeni 1'dir.
    """
    if not 0 < importance_factor < 1:
        raise ValueError("importance_factor (0, 1) aralığında olmalı")
    ids, adj = adjacency_matrix(graph)
    w = column_stochastic(adj)
    sim = np.eye(len(ids))
    for _ in range(max_iterations):
        new = importance_factor * (w.T @ sim @ w)
        np.fill_diagonal(new, 1.0)
        converged = np.allclose(new, sim, atol=tolerance)
        sim = new
        if converged:
            break
    if not normalized:
        return ids, sim
    kernel = importance_factor * (w.T @ sim @ w)
    diag = np.diag(kernel)
    scale = np.where(diag > 0, 1.0 / np.sqrt(np.where(diag > 0, diag, 1.0)), 0.0)
    result: Matrix = kernel * scale[:, None] * scale[None, :]
    np.fill_diagonal(result, 1.0)
    return ids, result


@register_metric("simrank_weighted", level=MetricLevel.PAIR)
def simrank_weighted(
    graph: Graph, importance_factor: float = 0.8, max_iterations: int = 100
) -> dict[tuple[str, str], float]:
    """`simrank_matrix`'in tüm çiftler sözlüğü (küçük graflar için; büyükte matrisi kullan)."""
    ids, sim = simrank_matrix(graph, importance_factor, max_iterations)
    return {(u, v): float(sim[i, j]) for i, u in enumerate(ids) for j, v in enumerate(ids)}
