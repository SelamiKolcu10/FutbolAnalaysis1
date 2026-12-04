"""Possession ve oyun fazı etiketleme (v1.0.0).

Kurallar: docs/plans/2026-12-05-faz0c-possession-faz.md

Saf fonksiyonlar; girdi bir maçın `action_id` sırasındaki aksiyonlarıdır. Faz, aksiyonu yapan
takımın gözündendir. Koordinatlar kanonik: her takım soldan sağa hücum eder.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from nf_core import PITCH_LENGTH, Action, ActionResult, ActionType, Capability, MatchData, Phase
from nf_enrich.registry import enrichers

VERSION = "1.0.0"

T = ActionType

# Ölü toptan oyunu yeniden başlatan aksiyonlar
RESTART_TYPES = frozenset(
    {
        T.THROW_IN,
        T.FREEKICK_CROSSED,
        T.FREEKICK_SHORT,
        T.CORNER_CROSSED,
        T.CORNER_SHORT,
        T.GOALKICK,
        T.SHOT_FREEKICK,
        T.SHOT_PENALTY,
    }
)
# Bu duran toplardan sonraki kısa pencere de duran top fazıdır
SET_PIECE_WINDOW_TYPES = frozenset(
    {
        T.FREEKICK_CROSSED,
        T.FREEKICK_SHORT,
        T.CORNER_CROSSED,
        T.CORNER_SHORT,
        T.SHOT_FREEKICK,
        T.SHOT_PENALTY,
    }
)
# Topu kazanınca yeni possession başlatan savunma aksiyonları
DEFENSIVE_TYPES = frozenset(
    {
        T.TACKLE,
        T.INTERCEPTION,
        T.CLEARANCE,
        T.KEEPER_SAVE,
        T.KEEPER_CLAIM,
        T.KEEPER_PUNCH,
        T.KEEPER_PICK_UP,
    }
)
# Başarısızsa topu el değiştirmeyen müdahaleler
_FAILED_CHALLENGE_TYPES = frozenset({T.TACKLE, T.INTERCEPTION, T.BAD_TOUCH, T.TAKE_ON})


class PossessionStart(StrEnum):
    PERIOD_START = "period_start"  # dönem başı (santra)
    RESTART = "restart"  # duran top
    REGAIN = "regain"  # açık oyunda top kazanma


@dataclass(frozen=True)
class PhaseRules:
    # top kazanma/kaybı sonrası geçiş penceresi ("5 saniye karşı-pres kuralı"); Wyscout'ta
    # possession'lar kısa olduğundan 10 sn aksiyonların ~%40'ını geçiş sayıyordu
    transition_seconds: float = 5.0
    set_piece_seconds: float = 7.0  # korner/serbest vuruş sonrası duran top penceresi
    build_up_max_x: float = PITCH_LENGTH / 2  # bu çizginin gerisi kurulum


@dataclass(frozen=True)
class PossessionInfo:
    possession_id: int
    team_id: str  # possession'ın sahibi
    kind: PossessionStart
    start_time: float
    start_type: ActionType


def _keeps_possession(action: Action, following: Action | None, owner: str) -> bool:
    """Rakibin bu aksiyonu topu el değiştirmez.

    - faul ve başarısız müdahale (top kazanılamadı);
    - kontrolsüz tek dokunuş: başarısız aksiyondan hemen sonra top yine sahibinde.
    """
    if action.action_type is T.FOUL:
        return True
    if action.result is not ActionResult.FAIL:
        return False
    if action.action_type in _FAILED_CHALLENGE_TYPES:
        return True
    return (
        following is not None
        and following.period_id == action.period_id
        and following.team_id == owner
    )


def assign_possessions(actions: Sequence[Action]) -> list[PossessionInfo]:
    infos: list[PossessionInfo] = []
    current: PossessionInfo | None = None
    prev_period: int | None = None
    next_id = 0
    for i, a in enumerate(actions):
        following = actions[i + 1] if i + 1 < len(actions) else None
        kind: PossessionStart | None = None
        if current is None or a.period_id != prev_period:
            kind = PossessionStart.PERIOD_START
        elif a.action_type in RESTART_TYPES:
            kind = PossessionStart.RESTART
        elif a.team_id != current.team_id and not _keeps_possession(a, following, current.team_id):
            kind = PossessionStart.REGAIN
        if kind is not None:
            current = PossessionInfo(next_id, a.team_id, kind, a.time_seconds, a.action_type)
            next_id += 1
        assert current is not None
        infos.append(current)
        prev_period = a.period_id
    return infos


def _defensive_phase(opponent: PossessionInfo, now: float, rules: PhaseRules) -> Phase:
    """Rakip possession'ına karşı yapılan aksiyon: yeni kaybedilen top → karşı-pres."""
    fresh = now - opponent.start_time <= rules.transition_seconds
    if opponent.kind is PossessionStart.REGAIN and fresh:
        return Phase.TRANSITION_TO_DEFENCE
    return Phase.DEFENCE


def label_phases(actions: Sequence[Action], rules: PhaseRules | None = None) -> list[Phase]:
    rules = rules or PhaseRules()
    infos = assign_possessions(actions)
    phases: list[Phase] = []
    previous: PossessionInfo | None = None  # şu anki possession'dan önceki possession
    for i, (a, info) in enumerate(zip(actions, infos, strict=True)):
        starts_possession = i == 0 or infos[i - 1].possession_id != info.possession_id
        if starts_possession and i > 0:
            previous = infos[i - 1]
        elapsed = a.time_seconds - info.start_time

        if a.action_type in RESTART_TYPES or (
            a.team_id == info.team_id
            and info.start_type in SET_PIECE_WINDOW_TYPES
            and elapsed <= rules.set_piece_seconds
        ):
            phase = Phase.SET_PIECE
        elif a.team_id != info.team_id:
            phase = _defensive_phase(info, a.time_seconds, rules)
        elif (
            starts_possession
            and info.kind is PossessionStart.REGAIN
            and a.action_type in DEFENSIVE_TYPES
            and previous is not None
        ):
            phase = _defensive_phase(previous, a.time_seconds, rules)
        elif info.kind is PossessionStart.REGAIN and elapsed <= rules.transition_seconds:
            phase = Phase.TRANSITION_TO_ATTACK
        elif a.start_x < rules.build_up_max_x:
            phase = Phase.BUILD_UP
        else:
            phase = Phase.ATTACK
        phases.append(phase)
    return phases


@enrichers.register("possession_phase", requires={Capability.EVENTS}, version=VERSION)
def enrich_match(md: MatchData, rules: PhaseRules | None = None) -> MatchData:
    """Aksiyonlara `possession_id` ve `phase` yazar; diğer alanlar değişmez."""
    actions = sorted(md.actions, key=lambda a: a.action_id)
    infos = assign_possessions(actions)
    phases = label_phases(actions, rules)
    enriched = tuple(
        a.model_copy(update={"possession_id": info.possession_id, "phase": phase})
        for a, info, phase in zip(actions, infos, phases, strict=True)
    )
    return md.model_copy(update={"actions": enriched})
