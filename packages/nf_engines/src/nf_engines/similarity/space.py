"""Örneklem uzayı: benzerlik yöntemlerinin ortak girdisi.

Örneklem = bir oyuncunun bir maç grubundaki verisi. Tek grup (ad "") → anahtar = oyuncu kimliği.
Birden çok grup (ör. sezonun iki yarısı) → anahtar = "oyuncu@grup"; aynı oyuncunun yarıları
ayrı düğümdür ve bölge düğümleri ortaktır (kendi kendini bulma testi bunu kullanır).
"""

from collections.abc import Mapping, Sequence
from functools import cached_property

import numpy as np

from nf_core import DEFAULT_GRID, ActionType, MatchData, PitchGrid
from nf_engines.common import PhaseGroup, PlayerSummary, phases_of
from nf_graph.builders import build
from nf_graph.graph import Edge, Graph, GraphCard, Node
from nf_graph.metrics.matrix import Matrix

RELATIONS = ("pass_origin", "reception", "defensive")


def sample_key(player_id: str, group: str) -> str:
    return player_id if group == "" else f"{player_id}@{group}"


class SampleSpace:
    def __init__(
        self,
        groups: Mapping[str, Sequence[MatchData]],
        phase_group: PhaseGroup,
        *,
        min_minutes: float = 0.0,
        exclude_goalkeepers: bool = True,
        grid: PitchGrid = DEFAULT_GRID,
        expand_relations: bool = True,
    ) -> None:
        self.groups = {name: list(ms) for name, ms in groups.items()}
        self.phase_group = phase_group
        self.grid = grid
        self.expand_relations = expand_relations
        self.player_of: dict[str, str] = {}
        self.group_of: dict[str, str] = {}
        self.team_of: dict[str, str] = {}
        self.minutes_of: dict[str, float] = {}
        self._eligible: dict[str, list[str]] = {}
        for name, ms in self.groups.items():
            summary = PlayerSummary(ms)
            players = summary.eligible(min_minutes, exclude_goalkeepers=exclude_goalkeepers)
            self._eligible[name] = players
            for pid in players:
                key = sample_key(pid, name)
                self.player_of[key] = pid
                self.group_of[key] = name
                self.team_of[key] = summary.team[pid]
                self.minutes_of[key] = summary.minutes[pid]
        self.keys: list[str] = sorted(self.player_of)
        self.index = {k: i for i, k in enumerate(self.keys)}

    def keys_in(self, group: str) -> list[str]:
        return [k for k in self.keys if self.group_of[k] == group]

    @cached_property
    def graph(self) -> Graph:
        """Örneklem ↔ bölge (ilişki ayrılmışsa bölge:ilişki) yönsüz ağı; ağırlık = 90 dk başına."""
        phases = phases_of(self.phase_group)
        weights: dict[tuple[str, str], float] = {}
        for name, ms in self.groups.items():
            eligible = set(self._eligible[name])
            g = build("player_zone", ms, team_id=None, phases=phases, grid=self.grid)
            for e in g.edges:
                if e.source not in eligible:
                    continue
                key = sample_key(e.source, name)
                scale = 90.0 / self.minutes_of[key]
                if self.expand_relations:
                    for rel in RELATIONS:
                        count = e.attrs.get(rel, 0)
                        assert isinstance(count, int)
                        if count:
                            weights[(key, f"{e.target}:{rel}")] = count * scale
                else:
                    weights[(key, e.target)] = e.weight * scale
        zones = sorted({z for _, z in weights})
        samples = sorted({k for k, _ in weights})
        return Graph(
            card=GraphCard(
                kind="sample_zone",
                builder_version="1.0.0",
                scope="matches",
                phases=tuple(sorted(phases)),
                weight="per90",
                params={"expand_relations": self.expand_relations, "groups": list(self.groups)},
            ),
            nodes=tuple(Node(node_id=k, kind="player") for k in samples)
            + tuple(Node(node_id=z, kind="zone") for z in zones),
            edges=tuple(
                Edge(source=s, target=t, weight=w) for (s, t), w in sorted(weights.items())
            ),
            directed=False,
        )

    @cached_property
    def features(self) -> Matrix:
        """İstatistik vektörü: 90 dk başına aksiyon türü × bölge sayıları (satır = `keys`)."""
        phases = phases_of(self.phase_group)
        types = list(ActionType)
        type_index = {t: i for i, t in enumerate(types)}
        zones = self.grid.zones()
        zone_index = {z: i for i, z in enumerate(zones)}
        feats = np.zeros((len(self.keys), len(types) * len(zones)))
        for name, ms in self.groups.items():
            for md in ms:
                for a in md.actions:
                    if a.player_id is None or a.phase not in phases:
                        continue
                    row = self.index.get(sample_key(a.player_id, name))
                    if row is None:
                        continue
                    col = (
                        type_index[a.action_type] * len(zones)
                        + zone_index[self.grid.zone_of(a.start_x, a.start_y)]
                    )
                    feats[row, col] += 1.0
        minutes = np.array([self.minutes_of[k] for k in self.keys])
        result: Matrix = feats * (90.0 / minutes)[:, None]
        return result
