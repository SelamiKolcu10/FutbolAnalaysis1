import pytest

from nf_graph.graph import Graph
from nf_graph.transforms import (
    merge_layers,
    normalize_per_90,
    null_model,
    remove_nodes,
    threshold,
    time_windows,
)


def _g() -> Graph:
    return Graph.from_edges([("a", "b", 5.0), ("b", "c", 1.0), ("c", "a", 3.0)], kind="pn")


def test_threshold_drops_weak_edges_keeps_nodes() -> None:
    g = threshold(_g(), min_weight=3.0)
    assert {(e.source, e.target) for e in g.edges} == {("a", "b"), ("c", "a")}
    assert g.node_ids() == ["a", "b", "c"]
    assert g.card.params["threshold"] == 3.0


def test_remove_nodes_drops_incident_edges() -> None:
    g = remove_nodes(_g(), ["b"])
    assert g.node_ids() == ["a", "c"]
    assert [(e.source, e.target) for e in g.edges] == [("c", "a")]


def test_remove_unknown_node_rejected() -> None:
    with pytest.raises(KeyError):
        remove_nodes(_g(), ["zz"])


def test_normalize_per_90_uses_pair_minutes() -> None:
    minutes = {("a", "b"): 45.0, ("b", "c"): 90.0, ("c", "a"): 30.0}
    g = normalize_per_90(_g(), minutes)
    w = {(e.source, e.target): e.weight for e in g.edges}
    assert w == {("a", "b"): 10.0, ("b", "c"): 1.0, ("c", "a"): 9.0}


def test_normalize_drops_pairs_without_shared_minutes() -> None:
    g = normalize_per_90(_g(), {("a", "b"): 90.0})
    assert [(e.source, e.target) for e in g.edges] == [("a", "b")]


def test_merge_layers_weighted_sum_with_layer_attrs() -> None:
    attack = Graph.from_edges([("a", "b", 2.0)], kind="pn")
    defence = Graph.from_edges([("a", "b", 1.0), ("b", "c", 4.0)], kind="dc")
    m = merge_layers({"attack": attack, "defence": defence}, weights={"defence": 0.5})
    w = {(e.source, e.target): e for e in m.edges}
    assert w[("a", "b")].weight == 2.5
    assert w[("a", "b")].attrs == {"attack": 2.0, "defence": 1.0}
    assert w[("b", "c")].weight == 2.0
    assert m.card.kind == "multilayer"


def test_null_model_preserves_degrees_and_total_weight() -> None:
    edges = [(f"n{i}", f"n{(i + k) % 8}", float(i + k)) for i in range(8) for k in (1, 2, 3)]
    g = Graph.from_edges(edges)
    r = null_model(g, seed=7)
    nx_g, nx_r = g.to_networkx(), r.to_networkx()
    assert dict(nx_g.in_degree()) == dict(nx_r.in_degree())
    assert dict(nx_g.out_degree()) == dict(nx_r.out_degree())
    assert r.total_weight() == pytest.approx(g.total_weight())
    assert {(e.source, e.target) for e in r.edges} != {(e.source, e.target) for e in g.edges}
    assert null_model(g, seed=7) == r  # tohum → aynı sonuç


def test_time_windows() -> None:
    assert time_windows(0, 30, size=15, step=15) == [(0, 15), (15, 30)]
    assert time_windows(0, 30, size=20, step=10) == [(0, 20), (10, 30)]
    with pytest.raises(ValueError):
        time_windows(0, 30, size=0, step=10)
