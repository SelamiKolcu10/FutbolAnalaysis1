"""Kurucudan bağımsız graf dönüşümleri. Hepsi saf: yeni `Graph` döner, girdiyi değiştirmez."""

import random
from collections.abc import Iterable, Mapping

import networkx as nx

from nf_graph.graph import Edge, Graph, GraphCard, Node

TRANSFORM_VERSION = "1.0.0"


def _with(graph: Graph, *, edges: Iterable[Edge] | None = None, **params: object) -> Graph:
    card = graph.card.model_copy(update={"params": {**graph.card.params, **params}})
    return graph.model_copy(
        update={"card": card, "edges": tuple(graph.edges if edges is None else edges)}
    )


def threshold(graph: Graph, min_weight: float) -> Graph:
    """`min_weight` altındaki kenarları atar; düğümler kalır."""
    kept = [e for e in graph.edges if e.weight >= min_weight]
    return _with(graph, edges=kept, threshold=min_weight)


def remove_nodes(graph: Graph, node_ids: Iterable[str]) -> Graph:
    """Düğümleri ve onlara bağlı kenarları çıkarır (vazgeçilmezlik simülasyonunun temeli)."""
    drop = set(node_ids)
    unknown = drop - set(graph.node_ids())
    if unknown:
        raise KeyError(f"grafta olmayan düğüm(ler): {sorted(unknown)}")
    return Graph(
        card=graph.card.model_copy(
            update={"params": {**graph.card.params, "removed": sorted(drop)}}
        ),
        nodes=tuple(n for n in graph.nodes if n.node_id not in drop),
        edges=tuple(e for e in graph.edges if e.source not in drop and e.target not in drop),
        directed=graph.directed,
    )


def normalize_per_90(graph: Graph, pair_minutes: Mapping[tuple[str, str], float]) -> Graph:
    """Kenar ağırlığını iki oyuncunun birlikte sahada kaldığı 90 dakikaya böler.

    `pair_minutes` iki yönden de aranır. Ortak dakikası olmayan çiftin kenarı atılır.
    """

    def minutes(s: str, t: str) -> float:
        return pair_minutes.get((s, t), pair_minutes.get((t, s), 0.0))

    edges = [
        e.model_copy(update={"weight": e.weight * 90.0 / minutes(e.source, e.target)})
        for e in graph.edges
        if minutes(e.source, e.target) > 0
    ]
    return _with(graph, edges=edges, per_90=True)


def merge_layers(layers: Mapping[str, Graph], weights: Mapping[str, float] | None = None) -> Graph:
    """Birden çok grafı tek katmanlı ağa birleştirir: ağırlıklı toplam.

    Her kenarın `attrs` alanı katman başına ham ağırlığı taşır. Katman ağırlığı varsayılan 1.
    """
    if not layers:
        raise ValueError("en az bir katman gerekli")
    directed = {g.directed for g in layers.values()}
    if len(directed) != 1:
        raise ValueError("katmanlar aynı yönlülükte olmalı")
    weights = weights or {}

    nodes: dict[str, Node] = {}
    totals: dict[tuple[str, str], float] = {}
    per_layer: dict[tuple[str, str], dict[str, float]] = {}
    match_ids: dict[str, None] = {}
    for name, g in layers.items():
        for n in g.nodes:
            nodes.setdefault(n.node_id, n)
        for m in g.card.match_ids:
            match_ids.setdefault(m)
        for e in g.edges:
            key = (e.source, e.target)
            totals[key] = totals.get(key, 0.0) + e.weight * weights.get(name, 1.0)
            per_layer.setdefault(key, {})[name] = e.weight

    first = next(iter(layers.values()))
    card = GraphCard(
        kind="multilayer",
        builder_version=TRANSFORM_VERSION,
        scope=first.card.scope,
        match_ids=tuple(match_ids),
        team_id=first.card.team_id,
        weight="weighted_sum",
        params={"layers": list(layers), "weights": dict(weights)},
    )
    return Graph(
        card=card,
        nodes=tuple(nodes.values()),
        edges=tuple(
            Edge(source=s, target=t, weight=w, attrs=dict(per_layer[(s, t)]))
            for (s, t), w in totals.items()
        ),
        directed=directed.pop(),
    )


def null_model(graph: Graph, seed: int, swaps_per_edge: int = 10) -> Graph:
    """Derece korumalı rastgele ağ: kenar takası + ağırlıkların rastgele yeniden dağıtımı.

    Giriş/çıkış dereceleri ve ağırlık dağılımı (dolayısıyla toplam ağırlık) korunur.
    """
    edges = [(e.source, e.target) for e in graph.edges]
    nswap = swaps_per_edge * len(edges)
    pairs: list[tuple[str, str]]
    if graph.directed:
        dg: nx.DiGraph[str] = nx.DiGraph()
        dg.add_nodes_from(graph.node_ids())
        dg.add_edges_from(edges)
        if nswap:
            nx.directed_edge_swap(dg, nswap=nswap, max_tries=100 * nswap, seed=seed)
        pairs = sorted(dg.edges())
    else:
        ug: nx.Graph[str] = nx.Graph()
        ug.add_nodes_from(graph.node_ids())
        ug.add_edges_from(edges)
        if nswap:
            nx.double_edge_swap(ug, nswap=nswap, max_tries=100 * nswap, seed=seed)
        pairs = sorted(ug.edges())
    edge_weights = sorted(e.weight for e in graph.edges)
    random.Random(seed).shuffle(edge_weights)
    return _with(
        graph,
        edges=[
            Edge(source=s, target=t, weight=w)
            for (s, t), w in zip(pairs, edge_weights, strict=True)
        ],
        null_model_seed=seed,
    )


def time_windows(start: float, end: float, size: float, step: float) -> list[tuple[float, float]]:
    """[start, end] aralığında kayan pencereler (maç içi dinamik için)."""
    if size <= 0 or step <= 0:
        raise ValueError("pencere boyu ve adımı pozitif olmalı")
    windows = []
    s = start
    while s + size <= end:
        windows.append((s, s + size))
        s += step
    return windows
