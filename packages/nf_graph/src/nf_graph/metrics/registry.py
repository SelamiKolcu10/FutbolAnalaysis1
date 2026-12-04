"""Metrik kayıt defteri. Her metrik saf bir fonksiyondur: `fn(graph, **params) -> sonuç`.

Sonuç tipi düzeye göre:
- node: dict[düğüm, float]
- pair: dict[(düğüm, düğüm), float]
- graph: float
- distribution: dict[ad, float]
- community: dict[düğüm, int]
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from nf_core import Registry
from nf_graph.graph import Graph

MetricFn = Callable[..., Any]


class MetricLevel(StrEnum):
    NODE = "node"
    PAIR = "pair"
    GRAPH = "graph"
    DISTRIBUTION = "distribution"
    COMMUNITY = "community"


class MetricError(Exception):
    pass


@dataclass(frozen=True)
class MetricSpec:
    name: str
    level: MetricLevel
    fn: MetricFn
    directed_only: bool = False
    graph_kinds: frozenset[str] | None = None  # None = tüm graf türleri


metrics: Registry[MetricSpec] = Registry[MetricSpec]("metric")


def register_metric(
    name: str,
    *,
    level: MetricLevel,
    version: str = "1.0.0",
    directed_only: bool = False,
    graph_kinds: Iterable[str] | None = None,
) -> Callable[[MetricFn], MetricFn]:
    def decorator(fn: MetricFn) -> MetricFn:
        kinds = frozenset(graph_kinds) if graph_kinds is not None else None
        spec = MetricSpec(name, level, fn, directed_only, kinds)
        metrics.register(name, version=version)(spec)
        return fn

    return decorator


def compute(name: str, graph: Graph, **params: Any) -> Any:
    """Kayıtlı metriği çalıştırır; graf türü veya yönlülük uygun değilse `MetricError`."""
    spec = metrics.get(name).obj
    if spec.directed_only and not graph.directed:
        raise MetricError(f"'{name}' yönsüz grafı desteklemiyor")
    if spec.graph_kinds is not None and graph.card.kind not in spec.graph_kinds:
        raise MetricError(f"'{name}' '{graph.card.kind}' graf türünü desteklemiyor")
    return spec.fn(graph, **params)
