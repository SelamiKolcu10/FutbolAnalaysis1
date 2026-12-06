"""360 kare kimliği doğrulaması: etiketler ve puanlama (docs/plans/2026-12-06-faz6e-360-kimlik.md).

Kimlik çıkarımı zenginleştirmededir (`nf_enrich.frame_identity`); burada yalnız etiket üretimi ve
puanlama vardır, iş akışı ikisini birleştirir.

- **Top dışı sözde etiket (birincil):** kare *t*'den ≤ 1 sn sonra, aynı dönemde, başka bir oyuncu Q
  sıradaki aksiyonu yapıyorsa, Q'nun takımının satırlarından Q'nun başlangıç konumuna en yakını
  ≤ 2 m ve ikinci en yakını ≥ 5 m ise o satır Q'dur. Aktör ve kaleci satırları (çapalar)
  etiketlenmez.
- **Aktör etiketi (ikincil):** aktör satırı = aksiyonun oyuncusu; aktör gizlenerek çıkarım yapılır.
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from nf_core import PITCH_LENGTH, PITCH_WIDTH, FreezeFramePlayer, MatchData

LABEL_MAX_DT_S = 1.0
LABEL_MAX_DIST_M = 2.0
LABEL_MIN_SECOND_M = 5.0
LINEUP_TOLERANCE_MIN = 1.0  # zenginleştiriciyle aynı aday penceresi
_GOALKEEPER = "GK"


@dataclass(frozen=True)
class FrameLabel:
    action_id: int
    slot: int  # karedeki satır sırası (MatchData.freeze_frames içinde aksiyon başına)
    player_id: str


@dataclass(frozen=True)
class IdentityScore:
    n: int = 0
    correct: int = 0
    unknown: int = 0  # atanmamış (None) satırlar; yanlış sayılır
    baseline_sum: float = 0.0  # Σ 1 / havuz büyüklüğü (rastgele atamanın beklenen doğrusu)

    def __add__(self, other: "IdentityScore") -> "IdentityScore":
        return IdentityScore(
            self.n + other.n,
            self.correct + other.correct,
            self.unknown + other.unknown,
            self.baseline_sum + other.baseline_sum,
        )

    @property
    def accuracy(self) -> float:
        return self.correct / self.n if self.n else 0.0

    @property
    def random_baseline(self) -> float:
        return self.baseline_sum / self.n if self.n else 0.0


def _frames(md: MatchData) -> dict[int, list[FreezeFramePlayer]]:
    frames: dict[int, list[FreezeFramePlayer]] = defaultdict(list)
    for f in md.freeze_frames:
        frames[f.action_id].append(f)
    return frames


def offball_labels(md: MatchData) -> list[FrameLabel]:
    frames = _frames(md)
    actions = sorted(md.actions, key=lambda a: a.action_id)
    labels: list[FrameLabel] = []
    for a, nxt in zip(actions, actions[1:], strict=False):
        rows = frames.get(a.action_id)
        if not rows or nxt.player_id is None or nxt.player_id == a.player_id:
            continue
        dt = nxt.time_seconds - a.time_seconds
        if nxt.period_id != a.period_id or not 0 <= dt <= LABEL_MAX_DT_S:
            continue
        same_side = nxt.team_id == a.team_id
        tx, ty = (
            (nxt.start_x, nxt.start_y)
            if same_side
            else (PITCH_LENGTH - nxt.start_x, PITCH_WIDTH - nxt.start_y)
        )
        side = [
            (((f.x - tx) ** 2 + (f.y - ty) ** 2) ** 0.5, slot, f)
            for slot, f in enumerate(rows)
            if f.teammate == same_side and not f.actor
        ]
        if not side:
            continue
        side.sort(key=lambda d: d[0])
        dist, slot, row = side[0]
        if dist > LABEL_MAX_DIST_M or row.keeper:
            continue
        if len(side) > 1 and side[1][0] < LABEL_MIN_SECOND_M:
            continue
        labels.append(FrameLabel(a.action_id, slot, nxt.player_id))
    return labels


def actor_labels(md: MatchData) -> list[FrameLabel]:
    """Aktör satırları (kaleci aktörler hariç: gizlense de kaleci çapasıyla bulunur)."""
    by_action = {a.action_id: a for a in md.actions}
    labels: list[FrameLabel] = []
    for action_id, rows in _frames(md).items():
        pid = by_action[action_id].player_id
        for slot, f in enumerate(rows):
            if f.actor and not f.keeper and pid is not None:
                labels.append(FrameLabel(action_id, slot, pid))
    return labels


def score(
    identified: MatchData,
    labels: Sequence[FrameLabel],
    minutes: Mapping[int, float],
    *,
    actor_anchored: bool = True,
) -> IdentityScore:
    """Etiketli satırlarda doğruluk ve rastgele taban. Havuz = o takımın o dakikada sahadaki alan
    oyuncuları − aynı taraftaki aktör çapası. `minutes`: aksiyon → genişletilmiş maç dakikası."""
    frames = _frames(identified)
    by_action = {a.action_id: a for a in identified.actions}
    result = IdentityScore()
    for label in labels:
        rows = frames[label.action_id]
        row = rows[label.slot]
        action = by_action[label.action_id]
        teams = (identified.match.home_team_id, identified.match.away_team_id)
        other = teams[1] if action.team_id == teams[0] else teams[0]
        team = action.team_id if row.teammate else other
        m = minutes[label.action_id]
        pool = {
            p.player_id
            for p in identified.appearances
            if p.team_id == team
            and p.position != _GOALKEEPER
            and p.minute_in - LINEUP_TOLERANCE_MIN <= m <= p.minute_out + LINEUP_TOLERANCE_MIN
        }
        if actor_anchored and row.teammate:
            pool.discard(action.player_id or "")
        result = result + IdentityScore(
            n=1,
            correct=int(row.player_id == label.player_id),
            unknown=int(row.player_id is None),
            baseline_sum=1 / max(len(pool), 1),
        )
    return result
