from pathlib import Path

from nf_graph.graph import Graph
from nf_pipelines.plots import draw_network


def test_draw_network_writes_png(tmp_path: Path) -> None:
    g = Graph.from_edges([("a", "b", 10.0), ("b", "a", 4.0), ("b", "c", 1.0)], kind="pass_network")
    out = draw_network(
        g,
        positions={"a": (20.0, 30.0), "b": (50.0, 40.0), "c": (80.0, 20.0)},
        node_sizes={"a": 30.0, "b": 50.0, "c": 5.0},
        labels={"a": "A", "b": "B", "c": "C"},
        title="Test — pas ağı",
        subtitle="oyuncak",
        path=tmp_path / "x" / "net.png",
    )
    assert out.exists() and out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_draw_empty_graph(tmp_path: Path) -> None:
    g = Graph.from_edges([], kind="defensive_chain")
    out = draw_network(g, {}, {}, {}, "boş", "", tmp_path / "e.png")
    assert out.exists()
