"""Vazgeçilmezlik: oyuncak sezon. t1'de h (hub) her pasın ortasında; h yokken e oynar ve
takım daha az pas yapar. x: yalnızca ilk 11'e girdiği ama az pas aldığı bir kenar oyuncusu."""

from collections.abc import Callable
from typing import Any

import pytest

from nf_core import MatchData
from nf_engines import PhaseGroup
from nf_engines.irreplaceability import (
    IrreplaceabilityRequest,
    Status,
    availability,
    irreplaceability,
    regulars,
)

FULL = [("a", 0, 90, "DF"), ("h", 0, 90, "MD"), ("b", 0, 90, "FW"), ("x", 0, 90, "DF")]
NO_HUB = [("a", 0, 90, "DF"), ("e", 0, 90, "MD"), ("b", 0, 90, "FW"), ("x", 0, 90, "DF")]
OPP = [("q", 0, 90, "MD"), ("r", 0, 90, "MD")]


def _season(make: Callable[..., MatchData]) -> list[MatchData]:
    """10 maç: 1–6 ve 9–10 h var (8 pas zinciri), 7–8 h yok (e ile 3 zincir)."""
    ms = []
    for i in range(10):
        absent = i in (6, 7)
        lineup = NO_HUB if absent else FULL
        chain = ["a", "e", "b"] if absent else ["a", "h", "b", "h", "a"]
        n = 3 if absent else 8
        chains = {"t1": [chain] * n + [["x", "a"]], "t2": [["q", "r"]] * 2}
        home, away = ("t1", "t2") if i % 2 == 0 else ("t2", "t1")
        lineups = {"t1": lineup, "t2": OPP}
        ms.append(make(f"m{i}", i, home, away, lineups, chains, (1, 0)))
    return ms


@pytest.fixture
def season(lineup_match: Any) -> list[MatchData]:
    return _season(lineup_match)


def test_regulars_by_share_and_minutes(season: list[MatchData]) -> None:
    assert regulars(season, "t1", min_share=0.5, min_minutes=0) == ["a", "b", "h", "x"]
    assert regulars(season, "t1", min_share=0.5, min_minutes=800) == ["a", "b", "x"]
    assert regulars(season, "t1", min_share=0.1, min_minutes=0) == ["a", "b", "e", "h", "x"]


def test_availability_window_and_status(lineup_match: Any) -> None:
    ms = _season(lineup_match)
    status = availability(ms, "t1", "h", present_min_minutes=60)
    assert status["m6"] is Status.ABSENT and status["m7"] is Status.ABSENT
    assert status["m0"] is Status.PRESENT and len(status) == 10
    # e yalnızca 7–8. maçlarda: pencere bu iki maçla sınırlı
    assert availability(ms, "t1", "e", present_min_minutes=60) == {
        "m6": Status.PRESENT,
        "m7": Status.PRESENT,
    }


def test_partial_appearance_is_neither_present_nor_absent(lineup_match: Any) -> None:
    lineups = {"t1": [("h", 30, 90, "MD"), ("a", 0, 90, "DF")], "t2": OPP}
    md = lineup_match("p0", 0, "t1", "t2", lineups, {"t1": [["a", "h"]]})
    assert availability([md], "t1", "h", present_min_minutes=60) == {"p0": Status.PARTIAL}


def test_simulated_impact_of_hub_exceeds_peripheral(season: list[MatchData]) -> None:
    result = irreplaceability(
        season,
        IrreplaceabilityRequest(team_id="t1", min_share=0.5, min_minutes=0, min_matches=2),
    )
    by = {p.player_id: p for p in result.players}
    assert set(by) == {"a", "b", "h", "x"}
    assert by["h"].simulated["pass_volume"] > by["x"].simulated["pass_volume"] > 0
    # sezon: 8 maç × 33 pas + 2 maç × 7 pas = 278; h'nin kenarları 8 × 32 = 256, x'in 10 × 1
    assert result.baseline["pass_volume"] == pytest.approx(278)
    assert by["h"].simulated["pass_volume"] == pytest.approx(256 / 278)
    assert by["x"].simulated["pass_volume"] == pytest.approx(10 / 278)
    for p in by.values():
        assert set(p.simulated) == set(result.metrics)
    assert result.phase_group is PhaseGroup.IN_POSSESSION
    assert result.provenance.algorithm == "irreplaceability"


def test_observed_impact_detects_drop_when_hub_absent(season: list[MatchData]) -> None:
    result = irreplaceability(
        season,
        IrreplaceabilityRequest(
            team_id="t1", min_share=0.5, min_minutes=0, min_matches=2, metrics=("pass_volume",)
        ),
    )
    h = next(p for p in result.players if p.player_id == "h")
    assert h.observed is not None
    assert (h.observed.n_absent, h.observed.n_present) == (2, 8)
    # h varken maç başı 8·4 + 1 = 33 pas, yokken 3·2 + 1 = 7; ev/deplasman dengeli → düşüş 26/33
    assert h.observed.effect["pass_volume"] == pytest.approx(26 / ((33 * 8 + 7 * 2) / 10), rel=0.05)
    a = next(p for p in result.players if p.player_id == "a")
    assert a.observed is None  # a hiç eksik değil: gözlenen etki tanımsız


def test_unknown_metric_rejected() -> None:
    with pytest.raises(ValueError, match="bilinmeyen"):
        IrreplaceabilityRequest(team_id="t1", metrics=("nope",))


def test_default_network_is_pass_network(season: list[MatchData]) -> None:
    result = irreplaceability(season, IrreplaceabilityRequest(team_id="t1", min_minutes=0))
    assert result.network == "pass_network"


def test_defensive_chain_network_is_built_with_requested_phases(
    season: list[MatchData], monkeypatch: pytest.MonkeyPatch
) -> None:
    import nf_engines.irreplaceability.engine as engine

    calls: list[tuple[str, frozenset[object]]] = []
    real_build = engine.build

    def spy(name: str, matches: Any, **params: Any) -> Any:
        calls.append((name, frozenset(params.get("phases", ()))))
        return real_build(name, matches, **params)

    monkeypatch.setattr(engine, "build", spy)
    result = irreplaceability(
        season,
        IrreplaceabilityRequest(
            team_id="t1",
            network="defensive_chain",
            phase_group=PhaseGroup.OUT_OF_POSSESSION,
            min_minutes=0,
        ),
    )
    from nf_engines.common import phases_of

    assert {name for name, _ in calls} == {"defensive_chain"}
    assert all(p == phases_of(PhaseGroup.OUT_OF_POSSESSION) for _, p in calls)
    assert result.network == "defensive_chain"
    # oyuncak sezonda savunma aksiyonu yok → zincir boş, simüle düşüş 0
    assert all(p.simulated["pass_volume"] == 0.0 for p in result.players)


def test_unknown_network_rejected() -> None:
    with pytest.raises(ValueError):
        IrreplaceabilityRequest(team_id="t1", network="nope")  # type: ignore[arg-type]
