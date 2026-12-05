"""RoleProfile: oyuncak maçta elle hesaplanan profil, faz filtresi, dakika normalizasyonu."""

import pytest

from nf_core import Capability, MatchData
from nf_engines import PhaseGroup, engines
from nf_engines.role import RoleRequest, role_profiles

IN, OUT = PhaseGroup.IN_POSSESSION, PhaseGroup.OUT_OF_POSSESSION


def _by_player(md: MatchData, group: PhaseGroup, **kw: float) -> dict:  # type: ignore[type-arg]
    result = role_profiles([md], RoleRequest(team_id="t1", phase_group=group, **kw))
    return {p.player_id: p for p in result.profiles}


def test_registered() -> None:
    entry = engines.get("role_profile")
    assert entry.requires == frozenset({Capability.EVENTS, Capability.LINEUPS})


def test_in_possession_profile_by_hand(toy_match: MatchData) -> None:
    result = role_profiles([toy_match], RoleRequest(team_id="t1", phase_group=IN))
    p1 = {p.player_id: p for p in result.profiles}["p1"]
    assert p1.position == "MD"
    assert p1.minutes == 90
    assert p1.actions_per90 == 3  # 3 pas; savunmaya geçişteki top çalma bu grupta değil
    share = dict(zip(result.zones, p1.zone_share, strict=True))
    assert share == pytest.approx(
        {z: {"z0_0": 0.25, "z3_2": 0.5, "z3_1": 0.25}.get(z, 0.0) for z in result.zones}
    )
    assert [(link.player_id, link.weight) for link in p1.top_links] == [("p2", 4.0)]
    assert p1.triangles == ()
    assert p1.xt_per90 == pytest.approx(0.10)
    assert p1.xt_net_per90 == pytest.approx(0.10)
    assert p1.press_out_per90 == 0.0
    assert result.provenance.algorithm == "role_profile"
    assert result.provenance.params["phase_group"] == "in_possession"


def test_average_position_uses_zone_touches(toy_match: MatchData) -> None:
    profiles = _by_player(toy_match, IN)
    # p1: pas başlangıcı (10,10) (60,40) (60,30) + pas alma (60,40); top kesme OUT fazında
    assert (profiles["p1"].avg_x, profiles["p1"].avg_y) == pytest.approx((47.5, 30.0))
    # p2: pas başlangıcı (30,30) (80,20) + pas alma (30,30) (80,20) (70,30); top sürme/şut sayılmaz
    assert (profiles["p2"].avg_x, profiles["p2"].avg_y) == pytest.approx((58.0, 26.0))
    assert profiles["p3"].avg_x is None and profiles["p3"].avg_y is None


def test_out_of_possession_press_and_per90(toy_match: MatchData) -> None:
    profiles = _by_player(toy_match, OUT)
    # p3 45 dakikada 1 pres → 90'da 2; p1 90 dakikada 1 kazanım → 1
    assert profiles["p3"].press_out_per90 == pytest.approx(2.0)
    assert profiles["p1"].press_in_per90 == pytest.approx(1.0)
    assert profiles["p1"].actions_per90 == 1
    assert profiles["p1"].xt_per90 == 0.0


def test_failed_move_counts_only_in_net_xt(toy_match: MatchData) -> None:
    actions = tuple(
        a.model_copy(update={"xt": -0.2}) if a.action_id == 3 else a for a in toy_match.actions
    )
    p2 = _by_player(toy_match.model_copy(update={"actions": actions}), IN)["p2"]
    assert p2.xt_per90 == pytest.approx(0.05)  # başarılı pas 0.01 + top sürme 0.04
    assert p2.xt_net_per90 == pytest.approx(-0.15)


def test_players_without_actions_and_minutes_filter(toy_match: MatchData) -> None:
    profiles = _by_player(toy_match, IN)
    assert set(profiles) == {"p1", "p2", "p3", "p4"}
    assert sum(profiles["p4"].zone_share) == 0.0
    assert set(_by_player(toy_match, IN, min_minutes=60)) == {"p1", "p2"}
