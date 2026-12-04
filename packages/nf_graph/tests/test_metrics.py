import pytest

from nf_graph.graph import Graph
from nf_graph.metrics import MetricError, MetricLevel, compute, metrics


def _star(n: int = 4) -> Graph:
    """Yapraklar merkeze pas veriyor: l0..l{n-1} → c."""
    return Graph.from_edges([(f"l{i}", "c", 1.0) for i in range(n)])


def _path() -> Graph:
    return Graph.from_edges([("a", "b", 1.0), ("b", "c", 1.0)], directed=False)


def _complete(n: int) -> Graph:
    ids = [f"n{i}" for i in range(n)]
    return Graph.from_edges([(a, b, 1.0) for a in ids for b in ids if a < b], directed=False)


def _argmax(values: dict[str, float]) -> str:
    return max(values, key=lambda k: values[k])


def test_every_metric_declares_level() -> None:
    names = metrics.names()
    assert {"pagerank", "simrank", "density", "louvain", "triad_census"} <= set(names)
    assert all(isinstance(metrics.get(n).obj.level, MetricLevel) for n in names)


def test_unknown_graph_kind_rejected() -> None:
    g = Graph.from_edges([("a", "b", 1.0)], kind="club_transfer")
    with pytest.raises(MetricError, match="desteklemiyor"):
        compute("triad_census", g.undirected())


# --- Düğüm düzeyi ---


def test_star_center_dominates() -> None:
    g = _star()
    for name in ("pagerank", "in_degree", "authority", "strength"):
        assert _argmax(compute(name, g)) == "c", name
    assert compute("in_degree", g)["c"] == 4
    assert compute("out_degree", g)["l0"] == 1
    assert compute("hub", g)["l0"] > compute("hub", g)["c"]


def test_pagerank_sums_to_one_and_respects_weights() -> None:
    g = Graph.from_edges([("a", "b", 9.0), ("a", "c", 1.0), ("b", "a", 1.0), ("c", "a", 1.0)])
    pr = compute("pagerank", g)
    assert sum(pr.values()) == pytest.approx(1.0)
    assert pr["b"] > pr["c"]


def test_personalized_pagerank_biased_to_seed() -> None:
    g = Graph.from_edges([("a", "b", 1.0), ("b", "c", 1.0), ("c", "d", 1.0), ("d", "a", 1.0)])
    ppr = compute("personalized_pagerank", g, personalization={"a": 1.0})
    assert _argmax(ppr) == "a"


def test_path_middle_is_most_between() -> None:
    g = _path()
    bc = compute("betweenness", g)
    assert bc["b"] == pytest.approx(1.0) and bc["a"] == 0.0
    assert _argmax(compute("flow_centrality", g)) == "b"
    assert _argmax(compute("closeness", g)) == "b"


def test_betweenness_uses_inverse_weight_distance() -> None:
    # a→c doğrudan zayıf (mesafe 1), a→b→c güçlü (mesafe 0.1 + 0.1): yol b'den geçmeli
    g = Graph.from_edges([("a", "c", 1.0), ("a", "b", 10.0), ("b", "c", 10.0)])
    assert compute("betweenness", g, normalized=False)["b"] == 1.0


def test_symmetric_cycle_equal_eigenvector_and_katz() -> None:
    g = Graph.from_edges([("a", "b", 1.0), ("b", "c", 1.0), ("c", "a", 1.0)], directed=False)
    for name in ("eigenvector", "katz"):
        vals = list(compute(name, g).values())
        assert max(vals) == pytest.approx(min(vals)), name


# --- Düğüm çifti ---


def test_simrank_self_one_and_symmetric_pair_equal() -> None:
    g = _star()
    sim = compute("simrank", g)
    assert sim[("c", "c")] == pytest.approx(1.0)
    assert sim[("l0", "l1")] == pytest.approx(sim[("l2", "l3")])


def test_neighbourhood_pair_scores() -> None:
    # u ve v'nin komşuları: u={a,b}, v={b,c}; b'nin derecesi 2
    g = Graph.from_edges(
        [("u", "a", 1.0), ("u", "b", 1.0), ("v", "b", 1.0), ("v", "c", 1.0)], directed=False
    )
    pair = [("u", "v")]
    assert compute("common_neighbors", g, pairs=pair)[("u", "v")] == 1.0
    assert compute("jaccard", g, pairs=pair)[("u", "v")] == pytest.approx(1 / 3)
    assert compute("adamic_adar", g, pairs=pair)[("u", "v")] == pytest.approx(
        1 / 0.6931471805599453
    )


# --- Graf düzeyi ---


def test_complete_graph_level_values() -> None:
    g = _complete(4)
    assert compute("density", g) == pytest.approx(1.0)
    assert compute("clustering", g) == pytest.approx(1.0)
    assert compute("global_efficiency", g) == pytest.approx(1.0)
    assert compute("largest_eigenvalue", g) == pytest.approx(3.0)


def test_algebraic_connectivity_of_path() -> None:
    assert compute("algebraic_connectivity", _path()) == pytest.approx(1.0)


def test_gini_of_centrality() -> None:
    assert compute("gini", _complete(4), centrality="degree") == pytest.approx(0.0)
    hub = Graph.from_edges([("c", f"l{i}", 1.0) for i in range(4)], directed=False)
    # yalnız merkezin değeri pozitif olacak bir metrik: betweenness
    assert compute("gini", hub, centrality="betweenness") == pytest.approx(4 / 5)


def test_triad_census_counts_transitive_triad() -> None:
    g = Graph.from_edges([("a", "b", 1.0), ("b", "c", 1.0), ("a", "c", 1.0)])
    census = compute("triad_census", g)
    assert census["030T"] == 1 and sum(census.values()) == 1


# --- Topluluk ---


def _two_cliques() -> Graph:
    left = [("a", "b"), ("a", "c"), ("b", "c")]
    right = [("x", "y"), ("x", "z"), ("y", "z")]
    edges = [(s, t, 5.0) for s, t in left + right] + [("c", "x", 1.0)]
    return Graph.from_edges(edges, directed=False)


def test_louvain_finds_two_cliques_reproducibly() -> None:
    comm = compute("louvain", _two_cliques(), seed=1)
    assert comm["a"] == comm["b"] == comm["c"]
    assert comm["x"] == comm["y"] == comm["z"] != comm["a"]
    assert compute("louvain", _two_cliques(), seed=1) == comm
    assert compute("modularity", _two_cliques(), seed=1) > 0.3
