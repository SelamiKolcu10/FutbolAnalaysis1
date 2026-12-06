"""Expected Threat (xT), Karun Singh (2019). Saf; numpy ile.

Hücre başına:
    s = şut / (şut + hareket),  m = hareket / (şut + hareket),  g = gol / şut
    T[x→z] = x'ten başlayıp z'de biten başarılı hareket / x'ten başlayan tüm hareketler
    xT = s·g + m·Σ_z T[x→z]·xT_z   (yinelemeli çözüm)
Koordinatlar kanonik (her takım soldan sağa hücum eder), böylece tek bir matris tüm takımlara uyar.
"""

from collections.abc import Iterable

import numpy as np
from pydantic import Field

from nf_core import (
    Action,
    ActionResult,
    ActionType,
    CanonicalModel,
    Capability,
    MatchData,
    PitchGrid,
)
from nf_enrich.registry import enrichers

VERSION = "1.0.0"
T = ActionType

MOVE_TYPES = frozenset(
    {
        T.PASS,
        T.CROSS,
        T.DRIBBLE,
        T.THROW_IN,
        T.FREEKICK_SHORT,
        T.FREEKICK_CROSSED,
        T.CORNER_SHORT,
        T.CORNER_CROSSED,
        T.GOALKICK,
    }
)
SHOT_TYPES = frozenset({T.SHOT, T.SHOT_FREEKICK, T.SHOT_PENALTY})


class XTModel(CanonicalModel):
    """Fit edilmiş xT matrisi: `values[col][row]`."""

    columns: int = Field(gt=0)
    rows: int = Field(gt=0)
    values: list[list[float]]
    version: str = VERSION
    fitted_on: str = ""  # veri sürümü (köken için)
    iterations: int = 0

    @property
    def grid(self) -> PitchGrid:
        return PitchGrid(columns=self.columns, rows=self.rows)

    def value_at(self, x: float, y: float) -> float:
        col, row = self.grid.cell(x, y)
        return self.values[col][row]

    def rate(self, action: Action) -> float:
        """Hareketin xT katkısı: başarılı → bitiş − başlangıç; başarısız → −başlangıç; diğer 0."""
        if action.action_type not in MOVE_TYPES:
            return 0.0
        start = self.value_at(action.start_x, action.start_y)
        if action.result is ActionResult.SUCCESS:
            return self.value_at(action.end_x, action.end_y) - start
        return -start


def fit_xt(
    actions: Iterable[Action],
    grid: PitchGrid | None = None,
    *,
    data_version: str = "",
    max_iter: int = 50,
    tol: float = 1e-5,
) -> XTModel:
    grid = grid or PitchGrid(columns=16, rows=12)
    shape = (grid.columns, grid.rows)
    n_cells = grid.columns * grid.rows
    shots = np.zeros(shape)
    goals = np.zeros(shape)
    moves = np.zeros(shape)
    transitions = np.zeros((n_cells, n_cells))

    for a in actions:
        c, r = grid.cell(a.start_x, a.start_y)
        if a.action_type in SHOT_TYPES:
            shots[c, r] += 1
            if a.result is ActionResult.SUCCESS:
                goals[c, r] += 1
        elif a.action_type in MOVE_TYPES:
            moves[c, r] += 1
            if a.result is ActionResult.SUCCESS:
                ec, er = grid.cell(a.end_x, a.end_y)
                transitions[c * grid.rows + r, ec * grid.rows + er] += 1

    total = shots + moves
    with np.errstate(divide="ignore", invalid="ignore"):
        p_shot = np.where(total > 0, shots / total, 0.0)
        p_move = np.where(total > 0, moves / total, 0.0)
        p_goal = np.where(shots > 0, goals / shots, 0.0)
        flat_moves = moves.reshape(n_cells, 1)
        trans = np.where(flat_moves > 0, transitions / flat_moves, 0.0)

    shot_value = (p_shot * p_goal).reshape(n_cells)
    move_prob = p_move.reshape(n_cells)
    xt = np.zeros(n_cells)
    iterations = 0
    for iterations in range(1, max_iter + 1):  # noqa: B007 — son değer kaydediliyor
        new = shot_value + move_prob * (trans @ xt)
        converged = bool(np.max(np.abs(new - xt)) < tol)
        xt = new
        if converged:
            break

    return XTModel(
        columns=grid.columns,
        rows=grid.rows,
        values=xt.reshape(shape).tolist(),
        fitted_on=data_version,
        iterations=iterations,
    )


@enrichers.register("xt", requires={Capability.EVENTS}, version=VERSION)
def apply_xt(md: MatchData, model: XTModel) -> MatchData:
    """Aksiyonlara `xt` yazar; diğer alanlar değişmez."""
    actions = tuple(a.model_copy(update={"xt": model.rate(a)}) for a in md.actions)
    return md.model_copy(update={"actions": actions})
