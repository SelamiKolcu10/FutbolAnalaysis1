"""Örneklem uzayı: benzerlik yöntemlerinin ortak girdisi.

Örneklem = bir oyuncunun bir maç grubundaki verisi. Tek grup (ad "") → anahtar = oyuncu kimliği.
Birden çok grup (ör. sezonun iki yarısı) → anahtar = "oyuncu@grup"; aynı oyuncunun yarıları
ayrı düğümdür ve bölge düğümleri ortaktır (kendi kendini bulma testi bunu kullanır).
"""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import cached_property

import numpy as np

from nf_core import DEFAULT_GRID, ActionType, MatchData, PitchGrid
from nf_engines.common import PhaseGroup, PlayerSummary, eligible_players, phases_of
from nf_graph.builders import build
from nf_graph.graph import Edge, Graph, GraphCard, Node
from nf_graph.metrics.matrix import Matrix

RELATIONS = ("pass_origin", "reception", "defensive")


def sample_key(player_id: str, group: str) -> str:
    return player_id if group == "" else f"{player_id}@{group}"


# (oyuncu, bölge) → ilişki sayıları + toplam ağırlık ("" anahtarı)
_ZoneCounts = dict[tuple[str, str], dict[str, float]]


def _edge_row(attrs: Mapping[str, object], weight: float) -> dict[str, float]:
    row = {rel: float(attrs.get(rel, 0) or 0) for rel in RELATIONS}  # type: ignore[arg-type]
    row[""] = weight
    return row


@dataclass
class PoolDigest:
    """Benzerliğin maç verisinden kullandığı toplanabilir özet (Faz 8b): oyuncu dakikası, mevki ve
    takım-dakika sayaçları, faz grubu başına oyuncu–bölge ilişki sayıları, maç kimlikleri. Ligler
    ayrı ayrı özetlenip `merge` ile birleştirilir; maç nesneleri bellekte tutulmaz. Birleştirme
    sırası tek havuzdaki maç sırasıyla aynı olmalı (`Counter` eşitlikte ilk ekleneni seçer)."""

    match_ids: list[str] = field(default_factory=list)
    minutes: dict[str, float] = field(default_factory=dict)
    positions: dict[str, Counter[str]] = field(default_factory=dict)
    team_minutes: dict[str, Counter[str]] = field(default_factory=dict)
    zones: dict[PhaseGroup, _ZoneCounts] = field(default_factory=dict)
    grid: PitchGrid = DEFAULT_GRID

    @classmethod
    def of(
        cls,
        matches: Sequence[MatchData],
        groups: Iterable[PhaseGroup] = tuple(PhaseGroup),
        grid: PitchGrid = DEFAULT_GRID,
    ) -> "PoolDigest":
        d = cls(match_ids=[md.match.match_id for md in matches], grid=grid)
        for md in matches:
            for a in md.appearances:
                d.minutes[a.player_id] = d.minutes.get(a.player_id, 0.0) + a.minutes_played
                if a.position:
                    d.positions.setdefault(a.player_id, Counter())[a.position] += 1
                d.team_minutes.setdefault(a.player_id, Counter())[a.team_id] += a.minutes_played
        for group in groups:
            g = build("player_zone", matches, team_id=None, phases=phases_of(group), grid=grid)
            d.zones[group] = {(e.source, e.target): _edge_row(e.attrs, e.weight) for e in g.edges}
        return d

    @classmethod
    def merge(cls, digests: Sequence["PoolDigest"]) -> "PoolDigest":
        out = cls(grid=digests[0].grid if digests else DEFAULT_GRID)
        for d in digests:
            if d.grid != out.grid:
                raise ValueError("özetler farklı saha ızgarasıyla kurulmuş")
            out.match_ids += d.match_ids
            for pid, m in d.minutes.items():
                out.minutes[pid] = out.minutes.get(pid, 0.0) + m
            for pid, c in d.positions.items():
                out.positions.setdefault(pid, Counter()).update(c)
            for pid, c in d.team_minutes.items():
                out.team_minutes.setdefault(pid, Counter()).update(c)
            for group, counts in d.zones.items():
                merged = out.zones.setdefault(group, {})
                for key, row in counts.items():
                    acc = merged.setdefault(key, dict.fromkeys(row, 0.0))
                    for k, v in row.items():
                        acc[k] = acc.get(k, 0.0) + v
        return out

    def position(self) -> dict[str, str | None]:
        return {
            pid: (self.positions[pid].most_common(1)[0][0] if pid in self.positions else None)
            for pid in self.minutes
        }

    def team(self) -> dict[str, str]:
        return {pid: c.most_common(1)[0][0] for pid, c in self.team_minutes.items()}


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

    _digest: PoolDigest | None = None

    @classmethod
    def from_digest(
        cls,
        digest: PoolDigest,
        phase_group: PhaseGroup,
        *,
        min_minutes: float = 0.0,
        exclude_goalkeepers: bool = True,
        expand_relations: bool = True,
    ) -> "SampleSpace":
        """Tek gruplu (ad "") uzay, maç nesneleri olmadan özetten. İstatistik vektörü kurulamaz."""
        if phase_group not in digest.zones:
            raise ValueError(f"özette {phase_group.value} faz grubu yok")
        space = cls({}, phase_group, grid=digest.grid, expand_relations=expand_relations)
        space._digest = digest
        team = digest.team()
        players = eligible_players(
            digest.minutes, digest.position(), min_minutes, exclude_goalkeepers=exclude_goalkeepers
        )
        space._eligible[""] = players
        for pid in players:
            space.player_of[pid] = pid
            space.group_of[pid] = ""
            space.team_of[pid] = team[pid]
            space.minutes_of[pid] = digest.minutes[pid]
        space.keys = sorted(space.player_of)
        space.index = {k: i for i, k in enumerate(space.keys)}
        return space

    def _zone_weights(self) -> dict[tuple[str, str], float]:
        """Örneklem–bölge ağırlıkları (90 dk başına); maçlardan ya da özetten."""
        phases = phases_of(self.phase_group)
        weights: dict[tuple[str, str], float] = {}

        def add(name: str, edges: Iterable[tuple[str, str, Mapping[str, float]]]) -> None:
            eligible = set(self._eligible[name])
            for source, target, row in edges:
                if source not in eligible:
                    continue
                key = sample_key(source, name)
                scale = 90.0 / self.minutes_of[key]
                if self.expand_relations:
                    for rel in RELATIONS:
                        count = row.get(rel, 0)
                        if count:
                            weights[(key, f"{target}:{rel}")] = count * scale
                else:
                    weights[(key, target)] = row[""] * scale

        if self._digest is not None:
            add("", ((s, t, row) for (s, t), row in self._digest.zones[self.phase_group].items()))
        for name, ms in self.groups.items():
            g = build("player_zone", ms, team_id=None, phases=phases, grid=self.grid)
            add(name, ((e.source, e.target, _edge_row(e.attrs, e.weight)) for e in g.edges))
        return weights

    def keys_in(self, group: str) -> list[str]:
        return [k for k in self.keys if self.group_of[k] == group]

    @cached_property
    def graph(self) -> Graph:
        """Örneklem ↔ bölge (ilişki ayrılmışsa bölge:ilişki) yönsüz ağı; ağırlık = 90 dk başına."""
        phases = phases_of(self.phase_group)
        weights = self._zone_weights()
        zones = sorted({z for _, z in weights})
        samples = sorted({k for k, _ in weights})
        return Graph(
            card=GraphCard(
                kind="sample_zone",
                builder_version="1.0.0",
                scope="matches",
                phases=tuple(sorted(phases)),
                weight="per90",
                params={
                    "expand_relations": self.expand_relations,
                    "groups": list(self.groups) or [""],
                },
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
        if self._digest is not None:
            raise ValueError("istatistik vektörü özetten kurulamaz (maç verisi gerekir)")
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
