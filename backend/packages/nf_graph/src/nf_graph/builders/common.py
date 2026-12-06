"""Kurucuların ortak yardımcıları: kayıt defteri, aksiyon filtreleri, alıcı tespiti, kart."""

from collections.abc import Callable, Iterable, Iterator, Sequence
from itertools import combinations
from typing import Any

from pydantic import JsonValue

from nf_core import Action, ActionResult, ActionType, MatchData, Phase, Registry
from nf_graph.graph import Graph, GraphCard

T = ActionType

BuilderFn = Callable[..., Graph]
builders: Registry[BuilderFn] = Registry[BuilderFn]("builder")

PASS_TYPES = frozenset(
    {
        T.PASS,
        T.CROSS,
        T.THROW_IN,
        T.FREEKICK_SHORT,
        T.FREEKICK_CROSSED,
        T.CORNER_SHORT,
        T.CORNER_CROSSED,
        T.GOALKICK,
    }
)
DEFENSIVE_TYPES = frozenset(
    {
        T.TACKLE,
        T.INTERCEPTION,
        T.CLEARANCE,
        T.FOUL,
        T.KEEPER_SAVE,
        T.KEEPER_CLAIM,
        T.KEEPER_PUNCH,
        T.KEEPER_PICK_UP,
    }
)
RESTART_TYPES = frozenset(
    {
        T.THROW_IN,
        T.FREEKICK_SHORT,
        T.FREEKICK_CROSSED,
        T.CORNER_SHORT,
        T.CORNER_CROSSED,
        T.GOALKICK,
        T.SHOT_FREEKICK,
        T.SHOT_PENALTY,
    }
)


def build(name: str, matches: Sequence[MatchData], **params: Any) -> Graph:
    """Kayıtlı kurucuyu çalıştırır."""
    return builders.get(name).obj(matches, **params)


def in_phases(action: Action, phases: frozenset[Phase]) -> bool:
    return not phases or action.phase in phases


def sorted_actions(md: MatchData) -> list[Action]:
    return sorted(md.actions, key=lambda a: a.action_id)


def successful_passes(md: MatchData) -> Iterator[tuple[Action, Action]]:
    """(pas, alıcının sonraki aksiyonu) çiftleri. SPADL kuralı: başarılı pastan sonraki aksiyonu
    aynı dönemde aynı takımdan başka bir oyuncu yapıyorsa o oyuncu alıcıdır."""
    actions = sorted_actions(md)
    for a, nxt in zip(actions, actions[1:], strict=False):
        if (
            a.action_type in PASS_TYPES
            and a.result is ActionResult.SUCCESS
            and a.player_id is not None
            and nxt.player_id is not None
            and nxt.team_id == a.team_id
            and nxt.period_id == a.period_id
            and nxt.player_id != a.player_id
        ):
            yield a, nxt


def possession_owners(md: MatchData) -> dict[int, str]:
    """possession_id → sahibi (possession'ın ilk aksiyonunu yapan takım)."""
    owners: dict[int, str] = {}
    for a in sorted_actions(md):
        if a.possession_id is None:
            raise ValueError("possession etiketi yok; önce nf_enrich zenginleştirmesi gerekli")
        owners.setdefault(a.possession_id, a.team_id)
    return owners


def make_card(
    kind: str,
    version: str,
    matches: Sequence[MatchData],
    team_id: str | None,
    phases: Iterable[Phase],
    *,
    weight: str = "count",
    params: dict[str, JsonValue] | None = None,
) -> GraphCard:
    ids = tuple(md.match.match_id for md in matches)
    return GraphCard(
        kind=kind,
        builder_version=version,
        scope="match" if len(ids) == 1 else "matches",
        match_ids=ids,
        team_id=team_id,
        phases=tuple(sorted(set(phases))),
        weight=weight,
        params=params or {},
    )


def pair_minutes(matches: Sequence[MatchData], team_id: str) -> dict[tuple[str, str], float]:
    """İki oyuncunun aynı anda sahada kaldığı toplam dakika (anahtar sıralı çift)."""
    result: dict[tuple[str, str], float] = {}
    for md in matches:
        apps = sorted(
            (a for a in md.appearances if a.team_id == team_id), key=lambda a: a.player_id
        )
        for a, b in combinations(apps, 2):
            overlap = min(a.minute_out, b.minute_out) - max(a.minute_in, b.minute_in)
            if overlap > 0:
                key = (a.player_id, b.player_id)
                result[key] = result.get(key, 0.0) + float(overlap)
    return result
