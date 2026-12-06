import pytest
from pydantic import ValidationError

from nf_core import Phase
from nf_graph.graph import Edge, Graph, GraphCard, Node


def test_from_edges_builds_nodes_and_card() -> None:
    g = Graph.from_edges([("a", "b", 2.0), ("b", "c", 1.0)], kind="pass_network")
    assert g.node_ids() == ["a", "b", "c"]
    assert g.card.kind == "pass_network" and g.directed
    assert g.total_weight() == 3.0


def test_edges_must_reference_nodes() -> None:
    card = GraphCard(kind="x", builder_version="1.0.0")
    with pytest.raises(ValidationError, match="düğüm"):
        Graph(card=card, nodes=(Node(node_id="a"),), edges=(Edge(source="a", target="z"),))


def test_duplicate_edges_and_nodes_rejected() -> None:
    card = GraphCard(kind="x", builder_version="1.0.0")
    with pytest.raises(ValidationError, match="tekrarlanan kenar"):
        Graph(
            card=card,
            nodes=(Node(node_id="a"), Node(node_id="b")),
            edges=(Edge(source="a", target="b"), Edge(source="a", target="b")),
        )
    with pytest.raises(ValidationError, match="tekrarlanan düğüm"):
        Graph(card=card, nodes=(Node(node_id="a"), Node(node_id="a")))


def test_negative_weight_rejected() -> None:
    with pytest.raises(ValidationError):
        Edge(source="a", target="b", weight=-1.0)


def test_card_carries_scope_and_phases() -> None:
    card = GraphCard(
        kind="pass_network",
        builder_version="1.0.0",
        scope="season",
        match_ids=("m1", "m2"),
        team_id="t1",
        phases=(Phase.BUILD_UP,),
        weight="count",
        params={"min_passes": 3},
    )
    assert card.phases == (Phase.BUILD_UP,) and card.params["min_passes"] == 3


def test_to_networkx_and_undirected() -> None:
    g = Graph.from_edges([("a", "b", 2.0), ("b", "a", 3.0), ("b", "c", 1.0)])
    nxg = g.to_networkx()
    assert nxg.is_directed() and nxg["a"]["b"]["weight"] == 2.0
    u = g.undirected()
    assert not u.directed
    assert {(e.source, e.target): e.weight for e in u.edges} == {("a", "b"): 5.0, ("b", "c"): 1.0}
