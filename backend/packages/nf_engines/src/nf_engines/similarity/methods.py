"""Benzerlik yöntemleri: `fn(space, **params) -> S`, S[i, j] = space.keys[i] ile [j] benzerliği.

Graf yöntemleri `space.graph` (örneklem ↔ bölge), temel model istatistik vektörünü kullanır.
Grafta düğümü olmayan örneklemin (o fazda aksiyonu yok) benzerliği 0'dır.
"""

from collections.abc import Callable
from typing import Any

import numpy as np

from nf_core import Registry
from nf_engines.similarity.space import SampleSpace
from nf_graph.metrics.matrix import Matrix, adjacency_matrix, column_stochastic, simrank_matrix

MethodFn = Callable[..., Matrix]
methods: Registry[MethodFn] = Registry[MethodFn]("similarity_method")


def _restrict(space: SampleSpace, ids: list[str], full: Matrix) -> Matrix:
    """Graf düğüm sırasındaki matristen örneklem satır/sütunlarını alır; eksikler 0."""
    pos = {n: i for i, n in enumerate(ids)}
    present = [k for k in space.keys if k in pos]
    rows = [space.index[k] for k in present]
    src = [pos[k] for k in present]
    out = np.zeros((len(space.keys), len(space.keys)))
    out[np.ix_(rows, rows)] = full[np.ix_(src, src)]
    return out


def cosine(x: Matrix) -> Matrix:
    norms = np.linalg.norm(x, axis=1)
    safe = np.where(norms > 0, norms, 1.0)
    unit = x / safe[:, None]
    result: Matrix = unit @ unit.T
    return result


@methods.register("simrank", version="1.1.0")
def simrank(
    space: SampleSpace,
    importance_factor: float = 0.8,
    max_iterations: int = 100,
    normalized: bool = True,
) -> Matrix:
    """Ağırlıklı SimRank: benzer bölgelerde (ağırlık payıyla) oynayan oyuncular benzerdir.

    v1.1.0: varsayılan öz-benzerlikle normalize (bkz. `simrank_matrix`). Ham SimRank kendi
    kendini bulma testinde hücumda MRR 0.19, normalize 0.51 (Faz 2 planı, sonuçlar).
    """
    ids, sim = simrank_matrix(space.graph, importance_factor, max_iterations, normalized=normalized)
    return _restrict(space, ids, sim)


@methods.register("ppr", version="1.0.0")
def personalized_pagerank(space: SampleSpace, alpha: float = 0.85) -> Matrix:
    """Personalized PageRank, aday ağırlıklı derecesine bölünmüş: π_s(t) / d(t).

    Bölme hacim yanlılığını (çok aksiyonlu oyuncu herkese yakın) giderir ve yönsüz grafta
    simetriktir. Tüm tohumlar için kapalı form: Π = (1 − α)(I − αP)⁻¹. SimRank'teki gibi
    öz-benzerlikle normalize etmek burada sonucu kötüleştirdi (köşegeni yeniden başlama
    kütlesi belirliyor), uygulanmaz.
    """
    ids, adj = adjacency_matrix(space.graph)
    if not ids:
        return np.zeros((len(space.keys), len(space.keys)))
    p = column_stochastic(adj)
    pi = (1 - alpha) * np.linalg.inv(np.eye(len(ids)) - alpha * p)  # sütun s = π_s
    degree = adj.sum(axis=0)
    safe = np.where(degree > 0, degree, 1.0)
    score: Matrix = pi.T / safe[None, :]  # satır s, sütun t
    return _restrict(space, ids, score)


@methods.register("stats_vector", version="1.0.0")
def stats_vector(space: SampleSpace) -> Matrix:
    """Temel model: 90 dk başına aksiyon türü × bölge vektörlerinin kosinüs benzerliği."""
    return cosine(space.features)


@methods.register("netmf", version="1.0.0")
def netmf(space: SampleSpace, window: int = 10, negative: float = 1.0, dim: int = 32) -> Matrix:
    """Temel model: Node2Vec/DeepWalk karşılığı NetMF (Qiu ve ark. 2018), p = q = 1.

    DeepWalk'un örtük olarak çarpanlarına ayırdığı matris kapalı formda kurulur:
    M = vol(G) / (b·T) · (Σ_{r=1..T} Pʳ) D⁻¹, P = D⁻¹A; gömme = log(max(M, 1))'in kesik SVD'si.
    Rastgele yürüyüş örneklemesi yok, sonuç deterministik; yeni bağımlılık gerekmez.
    """
    ids, adj = adjacency_matrix(space.graph)
    if not ids:
        return np.zeros((len(space.keys), len(space.keys)))
    degree = adj.sum(axis=1)
    inv_d = np.where(degree > 0, 1.0 / np.where(degree > 0, degree, 1.0), 0.0)
    p = adj * inv_d[:, None]
    acc = np.zeros_like(p)
    power = np.eye(len(ids))
    for _ in range(window):
        power = power @ p
        acc += power
    m = adj.sum() / (negative * window) * acc * inv_d[None, :]
    log_m = np.log(np.maximum(m, 1.0))
    u, s, _ = np.linalg.svd(log_m)
    k = min(dim, len(s))
    emb = u[:, :k] * np.sqrt(s[:k])
    return _restrict(space, ids, cosine(emb))


def similarity_matrix(space: SampleSpace, method: str, **params: Any) -> Matrix:
    return methods.get(method).obj(space, **params)
