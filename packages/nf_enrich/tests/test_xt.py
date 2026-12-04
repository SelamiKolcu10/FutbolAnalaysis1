"""İki hücreli oyuncak saha: A (x < 52.5) ve B (x ≥ 52.5).

B'de: 2 şut (1 gol), B→B 2 başarılı hareket → s=.5, m=.5, g=.5, T_BB=1 → xT_B = .25 + .5·xT_B = 0.5
A'da: 4 hareket, ikisi A→B başarılı, ikisi başarısız → T_AB=.5 → xT_A = .5·xT_B = 0.25
"""

import pytest

from nf_core import Action, Capability, Match, MatchData, PitchGrid
from nf_enrich.registry import enrichers
from nf_enrich.xt import XTModel, apply_xt, fit_xt

GRID = PitchGrid(columns=2, rows=1)
A_X, B_X = 20.0, 80.0


def _a(i: int, kind: str, result: str, sx: float, ex: float) -> Action:
    return Action(
        action_id=i,
        match_id="m1",
        period_id=1,
        time_seconds=float(i),
        team_id="t1",
        player_id="p1",
        action_type=kind,  # type: ignore[arg-type]
        result=result,  # type: ignore[arg-type]
        bodypart="foot",
        start_x=sx,
        start_y=34.0,
        end_x=ex,
        end_y=34.0,
    )


def _actions() -> list[Action]:
    return [
        _a(0, "shot", "success", B_X, 105.0),
        _a(1, "shot", "fail", B_X, 105.0),
        _a(2, "pass", "success", B_X, B_X + 5),
        _a(3, "dribble", "success", B_X, B_X + 5),
        _a(4, "pass", "success", A_X, B_X),
        _a(5, "cross", "success", A_X, B_X),
        _a(6, "pass", "fail", A_X, B_X),
        _a(7, "pass", "fail", A_X, B_X),
        _a(8, "interception", "success", A_X, A_X),  # hareket değil, şut değil
    ]


def test_fit_toy_values() -> None:
    model = fit_xt(_actions(), grid=GRID, data_version="toy")
    assert model.value_at(B_X, 34.0) == pytest.approx(0.5, abs=1e-4)
    assert model.value_at(A_X, 34.0) == pytest.approx(0.25, abs=1e-4)
    assert model.fitted_on == "toy" and model.version == "1.0.0"


def test_rate_moves() -> None:
    model = fit_xt(_actions(), grid=GRID)
    acts = _actions()
    assert model.rate(acts[4]) == pytest.approx(0.25, abs=1e-4)  # başarılı A→B
    assert model.rate(acts[6]) == pytest.approx(-0.25, abs=1e-4)  # başarısız: başlangıç kaybı
    assert model.rate(acts[0]) == 0.0  # şut hareket değil
    assert model.rate(acts[8]) == 0.0


def test_model_json_round_trip() -> None:
    model = fit_xt(_actions(), grid=GRID)
    assert XTModel.model_validate_json(model.model_dump_json()) == model


def test_apply_xt_sets_only_xt_and_is_registered() -> None:
    model = fit_xt(_actions(), grid=GRID)
    match = Match(
        match_id="m1", competition_id="c", season_id="s", home_team_id="t1", away_team_id="t2"
    )
    md = MatchData(
        match=match, capabilities=frozenset({Capability.EVENTS}), actions=tuple(_actions())
    )
    out = apply_xt(md, model)
    assert out.actions[4].xt == pytest.approx(0.25, abs=1e-4)
    assert out.actions[4].model_copy(update={"xt": None}) == md.actions[4]
    assert enrichers.get("xt").version == "1.0.0"


def test_empty_cells_are_zero() -> None:
    model = fit_xt([_a(0, "pass", "success", A_X, A_X)], grid=PitchGrid(columns=4, rows=2))
    assert model.value_at(100.0, 60.0) == 0.0
