"""Matris tabanlı SimRank ve motif yardımcıları."""

import networkx as nx
import numpy as np
import pytest

from nf_graph.graph import Graph
from nf_graph.metrics import compute
from nf_graph.metrics.matrix import adjacency_matrix, simrank_matrix
from nf_graph.metrics.motifs import top_links, triangles_of


def _toy_graphs() -> list[Graph]:
    directed = Graph.from_edges(
        [("a", "b", 1.0), ("a", "c", 1.0), ("b", "d", 1.0), ("c", "d", 1.0), ("d", "a", 1.0)]
    )
    bipartite = Graph.from_edges(
        [("p1", "z1", 1.0), ("p1", "z2", 1.0), ("p2", "z2", 1.0), ("p3", "z3", 1.0),
         ("p2", "z1", 1.0), ("p3", "z2", 1.0)],
        directed=False,
    )  # fmt: skip
    return [directed, bipartite]


@pytest.mark.parametrize("graph", _toy_graphs())
def test_simrank_matrix_matches_networkx_unweighted(graph: Graph) -> None:
    ids, sim = simrank_matrix(graph, importance_factor=0.8, tolerance=1e-8)
    expected = nx.simrank_similarity(graph.to_networkx(), importance_factor=0.8, tolerance=1e-8)
    assert isinstance(expected, dict)
    for i, u in enumerate(ids):
        for j, v in enumerate(ids):
            assert sim[i, j] == pytest.approx(expected[u][v], abs=1e-4), (u, v)


def test_simrank_matrix_uses_weights() -> None:
    # p1 ve p2 aynı bölge dağılımına sahip; p3 ağırlığını başka bölgeye koyuyor
    g = Graph.from_edges(
        [("p1", "z1", 9.0), ("p1", "z2", 1.0), ("p2", "z1", 18.0), ("p2", "z2", 2.0),
         ("p3", "z1", 1.0), ("p3", "z2", 9.0)],
        directed=False,
    )  # fmt: skip
    ids, sim = simrank_matrix(g)
    i = {n: k for k, n in enumerate(ids)}
    assert np.allclose(np.diag(sim), 1.0)
    assert sim[i["p1"], i["p2"]] > sim[i["p1"], i["p3"]]
    assert np.allclose(sim, sim.T)


def test_simrank_weighted_registered_as_pair_metric() -> None:
    g = _toy_graphs()[1]
    pairs = compute("simrank_weighted", g)
    assert pairs[("p1", "p1")] == pytest.approx(1.0)
    assert pairs[("p1", "p2")] == pytest.approx(pairs[("p2", "p1")])


def test_adjacency_matrix_undirected_is_symmetric() -> None:
    ids, adj = adjacency_matrix(Graph.from_edges([("a", "b", 2.0)], directed=False))
    assert ids == ["a", "b"]
    assert adj.tolist() == [[0.0, 2.0], [2.0, 0.0]]


def _triangle_plus_tail() -> Graph:
    return Graph.from_edges(
        [("a", "b", 4.0), ("b", "a", 2.0), ("a", "c", 1.0), ("b", "c", 8.0), ("c", "d", 3.0)]
    )


def test_top_links_merges_directions() -> None:
    assert top_links(_triangle_plus_tail(), "a", k=2) == [("b", 6.0), ("c", 1.0)]
    assert top_links(_triangle_plus_tail(), "c", k=1) == [("b", 8.0)]
    assert top_links(_triangle_plus_tail(), "x", k=3) == []


def test_triangles_of_scores_geometric_mean() -> None:
    tri = triangles_of(_triangle_plus_tail(), "a")
    assert len(tri) == 1
    b, c, score = tri[0]
    assert (b, c) == ("b", "c")
    # (6 · 1 · 8)^(1/3) / max ağırlık 8
    assert score == pytest.approx(48 ** (1 / 3) / 8)
    assert triangles_of(_triangle_plus_tail(), "d") == []


def test_local_clustering_metric() -> None:
    values = compute("local_clustering", _triangle_plus_tail())
    assert values["d"] == 0.0
    assert values["a"] > 0.0


def test_normalized_simrank_removes_concentration_bias() -> None:
    # q yalnız z1'de; r, p ile aynı dağılımda. Ham SimRank q'yu, normalize r'yi öne koyar.
    g = Graph.from_edges(
        [("p", "z1", 6.0), ("p", "z2", 4.0), ("r", "z1", 6.0), ("r", "z2", 4.0), ("q", "z1", 1.0),
         ("x", "z1", 1.0), ("x", "z2", 1.0)],
        directed=False,
    )  # fmt: skip
    ids, raw = simrank_matrix(g)
    _, norm = simrank_matrix(g, normalized=True)
    i = {n: k for k, n in enumerate(ids)}
    assert norm[i["p"], i["r"]] == pytest.approx(1.0)
    assert norm[i["p"], i["r"]] > norm[i["p"], i["q"]]
    assert np.allclose(np.diag(norm), 1.0)
    assert np.allclose(norm, norm.T)
    assert raw[i["p"], i["q"]] > raw[i["p"], i["r"]]  # ham: yoğunlaşma yanlılığı
