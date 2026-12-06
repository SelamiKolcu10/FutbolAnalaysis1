"""Uyum: t'de d bir hub (a ↔ d ↔ b). s'deki c aynı işi yapıyor (s1 ↔ c ↔ s2; s1 a'nın, s2 b'nin
bölgesinde). u'daki c2 kenarda kalan bir oyuncu. e, t'nin kendi yedeği (kadro içi aday)."""

from typing import Any

import pytest

from nf_core import MatchData
from nf_engines.fit import FitRequest, fit

SPOTS = {
    "a": (20.0, 30.0),
    "s1": (21.0, 31.0),
    "u1": (22.0, 30.0),
    "d": (50.0, 30.0),
    "c": (51.0, 31.0),
    "e": (49.0, 30.0),
    "c2": (100.0, 60.0),
    "b": (85.0, 30.0),
    "s2": (86.0, 31.0),
    "u2": (86.0, 30.0),
    "o1": (50.0, 60.0),
    "o2": (60.0, 60.0),
}
OPP = [("o1", 0, 90, "MD"), ("o2", 0, 90, "MD")]


def _team_match(make: Any, mid: str, day: int, team: str, lineup: Any, chains: Any) -> MatchData:
    return make(
        mid,
        day,
        team,
        "o",
        {team: lineup, "o": OPP},
        {team: chains, "o": [["o1", "o2"]]},
        spots=SPOTS,
    )


@pytest.fixture
def league(lineup_match: Any) -> list[MatchData]:
    t_lineup = [("a", 0, 90, "DF"), ("d", 0, 90, "MD"), ("b", 0, 90, "FW"), ("e", 70, 90, "MD")]
    s_lineup = [("s1", 0, 90, "DF"), ("c", 0, 90, "MD"), ("s2", 0, 90, "FW")]
    u_lineup = [("u1", 0, 90, "DF"), ("c2", 0, 90, "MD"), ("u2", 0, 90, "FW")]
    ms = []
    for i in range(2):
        ms.append(
            _team_match(
                lineup_match,
                f"t{i}",
                i,
                "t",
                t_lineup,
                [["a", "d", "b", "d", "a"]] * 4 + [["a", "e", "b"]],
            )
        )
        ms.append(
            _team_match(
                lineup_match, f"s{i}", 10 + i, "s", s_lineup, [["s1", "c", "s2", "c", "s1"]] * 4
            )
        )
        ms.append(
            _team_match(
                lineup_match,
                f"u{i}",
                20 + i,
                "u",
                u_lineup,
                [["u1", "u2", "u1"]] * 4 + [["u1", "c2"]],
            )
        )
    return ms


def test_like_for_like_candidate_restores_network(league: list[MatchData]) -> None:
    r = fit(
        league,
        FitRequest(
            target_team_id="t",
            departing_player_id="d",
            candidate_player_id="c",
            mapping_min_minutes=90,
        ),
    )
    assert r.source_team_id == "s"
    assert r.mapping == {"s1": "a", "s2": "b"}
    assert r.recovery["pass_volume"] == pytest.approx(1.0, rel=0.05)
    assert r.score > 0.9
    assert {link.player_id for link in r.restored_links} == {"a", "b"}
    assert r.broken_links == ()
    assert {link.player_id for link in r.formed_links} == {"a", "b"}


def test_peripheral_candidate_leaves_links_broken(league: list[MatchData]) -> None:
    good = fit(
        league,
        FitRequest(
            target_team_id="t",
            departing_player_id="d",
            candidate_player_id="c",
            mapping_min_minutes=90,
        ),
    )
    weak = fit(
        league,
        FitRequest(
            target_team_id="t",
            departing_player_id="d",
            candidate_player_id="c2",
            mapping_min_minutes=90,
        ),
    )
    assert weak.score < good.score
    assert weak.recovery["pass_volume"] < 0.2
    assert {link.player_id for link in weak.broken_links} == {"a", "b"}


def test_internal_candidate_uses_identity_mapping(league: list[MatchData]) -> None:
    r = fit(
        league,
        FitRequest(
            target_team_id="t",
            departing_player_id="d",
            candidate_player_id="e",
            mapping_min_minutes=90,
        ),
    )
    assert r.source_team_id == "t"
    assert r.mapping == {"a": "a", "b": "b"}
    assert r.recovery["pass_volume"] > 0


def test_departing_player_must_belong_to_target(league: list[MatchData]) -> None:
    with pytest.raises(ValueError, match="hedef"):
        fit(
            league,
            FitRequest(
                target_team_id="t",
                departing_player_id="s1",
                candidate_player_id="c",
                mapping_min_minutes=90,
            ),
        )


def test_placement_exposes_networks(league: list[MatchData]) -> None:
    from nf_engines.fit import placement

    req = FitRequest(
        target_team_id="t", departing_player_id="d", candidate_player_id="c", mapping_min_minutes=90
    )
    placed = placement(league, req)
    assert "d" in placed.full.node_ids() and "d" not in placed.with_candidate.node_ids()
    assert "c" in placed.with_candidate.node_ids()
    assert placed.source_team_id == "s"


def test_metrics_without_material_drop_are_ignored(league: list[MatchData]) -> None:
    # e ağın kenarında: çıkınca kümelenme ve verimlilik anlamlı düşmüyor → oran hesaplanmaz
    r = fit(
        league,
        FitRequest(
            target_team_id="t",
            departing_player_id="e",
            candidate_player_id="c",
            mapping_min_minutes=90,
            min_relative_gap=0.5,
        ),
    )
    assert set(r.recovery) | set(r.ignored_metrics) == set(
        FitRequest.model_fields["metrics"].default
    )
    assert "pass_volume" in r.ignored_metrics  # e'nin payı 2/18 < %50
    assert 0.0 <= r.score <= 1.0


def test_candidate_plays_departing_players_minute_share(
    league: list[MatchData], lineup_match: Any
) -> None:
    # t'nin üçüncü maçında d yok: d'nin maç başı payı 2/3. Birebir aday c de 2/3 pay oynar.
    extra = _team_match(
        lineup_match, "t9", 30, "t", [("a", 0, 90, "DF"), ("b", 0, 90, "FW")], [["a", "b"]]
    )
    r = fit(
        [*league, extra],
        FitRequest(
            target_team_id="t",
            departing_player_id="d",
            candidate_player_id="c",
            mapping_min_minutes=90,
        ),
    )
    assert r.recovery["pass_volume"] == pytest.approx(1.0, rel=0.05)
