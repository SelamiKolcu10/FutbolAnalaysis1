"""Ortak graf nesnesi: tüm kurucular bunu döner, tüm metrik ve dönüşümler bunu alır."""

from collections.abc import Iterable
from typing import Self

import networkx as nx
from pydantic import Field, JsonValue, model_validator

from nf_core import CanonicalModel, Phase


class GraphCard(CanonicalModel):
    """Üst veri kartı: grafın ne olduğu, neyi kapsadığı ve nasıl kurulduğu."""

    kind: str  # kurucu adı, örn. "pass_network"
    builder_version: str
    scope: str = "match"  # match | matches | season | window
    match_ids: tuple[str, ...] = ()
    team_id: str | None = None
    phases: tuple[Phase, ...] = ()  # boş = tüm fazlar
    weight: str = "count"  # kenar ağırlığının anlamı: count, xt, vaep...
    params: dict[str, JsonValue] = Field(default_factory=dict)


class Node(CanonicalModel):
    node_id: str
    kind: str = "node"  # player | zone | club ...
    attrs: dict[str, JsonValue] = Field(default_factory=dict)


class Edge(CanonicalModel):
    source: str
    target: str
    weight: float = Field(default=1.0, ge=0)
    attrs: dict[str, JsonValue] = Field(default_factory=dict)


def _edge_key(edge: Edge, directed: bool) -> tuple[str, str]:
    if directed:
        return (edge.source, edge.target)
    a, b = sorted((edge.source, edge.target))
    return (a, b)


class Graph(CanonicalModel):
    card: GraphCard
    nodes: tuple[Node, ...] = ()
    edges: tuple[Edge, ...] = ()
    directed: bool = True

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        ids = [n.node_id for n in self.nodes]
        if len(ids) != len(set(ids)):
            raise ValueError("tekrarlanan düğüm kimliği")
        known = set(ids)
        if any(e.source not in known or e.target not in known for e in self.edges):
            raise ValueError("kenar, grafta olmayan bir düğüme bağlanıyor")
        keys = [_edge_key(e, self.directed) for e in self.edges]
        if len(keys) != len(set(keys)):
            raise ValueError("tekrarlanan kenar; ağırlıklar kurucuda toplanmalı")
        return self

    @classmethod
    def from_edges(
        cls,
        edges: Iterable[tuple[str, str, float]],
        *,
        kind: str = "custom",
        directed: bool = True,
        node_kind: str = "node",
        builder_version: str = "0.0.0",
    ) -> "Graph":
        """Kenar listesinden graf; düğümler ilk görülme sırasıyla."""
        edge_list = [Edge(source=s, target=t, weight=w) for s, t, w in edges]
        order: dict[str, None] = {}
        for e in edge_list:
            order.setdefault(e.source)
            order.setdefault(e.target)
        return cls(
            card=GraphCard(kind=kind, builder_version=builder_version),
            nodes=tuple(Node(node_id=n, kind=node_kind) for n in order),
            edges=tuple(edge_list),
            directed=directed,
        )

    def node_ids(self) -> list[str]:
        return [n.node_id for n in self.nodes]

    def total_weight(self) -> float:
        return sum(e.weight for e in self.edges)

    def to_networkx(self) -> nx.Graph:  # type: ignore[type-arg]
        """NetworkX grafı. Kenarlarda `weight` ve en kısa yol için `distance = 1 / weight`."""
        g: nx.Graph = nx.DiGraph() if self.directed else nx.Graph()  # type: ignore[type-arg]
        for n in self.nodes:
            g.add_node(n.node_id, kind=n.kind, **n.attrs)
        for e in self.edges:
            distance = 1.0 / e.weight if e.weight > 0 else float("inf")
            g.add_edge(e.source, e.target, weight=e.weight, distance=distance)
        return g

    def undirected(self) -> "Graph":
        """Yönsüz kopya: a→b ve b→a ağırlıkları toplanır."""
        if not self.directed:
            return self
        merged: dict[tuple[str, str], float] = {}
        for e in self.edges:
            key = _edge_key(e, directed=False)
            merged[key] = merged.get(key, 0.0) + e.weight
        return Graph(
            card=self.card,
            nodes=self.nodes,
            edges=tuple(Edge(source=a, target=b, weight=w) for (a, b), w in merged.items()),
            directed=False,
        )
