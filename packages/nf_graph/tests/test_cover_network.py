import pytest

from nf_core import Action, Appearance, Capability, FreezeFramePlayer, Match, MatchData
from nf_graph.builders import build, builders
from nf_graph.builders.cover_network import cover_engagements

H, A = "t1", "t2"
MATCH = Match(match_id="m1", competition_id="c", season_id="s", home_team_id=H, away_team_id=A)
CAPS = frozenset({Capability.EVENTS, Capability.LINEUPS, Capability.FREEZE_FRAMES})
LINEUP = (("g1", H, "GK"), ("a", H, "DF"), ("b", H, "DF"), ("c", A, "FW"))

Row = tuple[bool, bool, bool, float, float]  # teammate, actor, keeper, x, y


def _md(*events: tuple[str, str, str, float, float, tuple[Row, ...]]) -> MatchData:
    """events: (oyuncu, takım, tür, x, y, kare satırları)."""
    actions, frames = [], []
    for i, (pid, team, kind, x, y, rows) in enumerate(events):
        actions.append(
            Action(
                action_id=i,
                match_id="m1",
                period_id=1,
                time_seconds=float(i),
                team_id=team,
                player_id=pid,
                action_type=kind,  # type: ignore[arg-type]
                result="success",
                bodypart="foot",
                start_x=x,
                start_y=y,
                end_x=x,
                end_y=y,
            )
        )
        frames += [
            FreezeFramePlayer(
                match_id="m1",
                action_id=i,
                teammate=tm,
                actor=ac,
                keeper=kp,
                x=fx,
                y=fy,
            )
            for tm, ac, kp, fx, fy in rows
        ]
    return MatchData(
        match=MATCH,
        capabilities=CAPS,
        appearances=tuple(
            Appearance(
                match_id="m1",
                team_id=t,
                player_id=p,
                is_starter=True,
                minute_in=0,
                minute_out=90,
                position=pos,
            )
            for p, t, pos in LINEUP
        ),
        actions=tuple(actions),
        freeze_frames=tuple(frames),
    )


ACTOR = (True, True, False, 40.0, 34.0)  # örtme noktası C = (32, 34)


def test_teammate_near_cover_point_covers() -> None:
    md = _md(("a", H, "tackle", 40, 34, (ACTOR, (True, False, False, 30.0, 36.0))))
    (e,) = cover_engagements(md, H)
    assert (e.player_id, e.covered) == ("a", True)
    assert e.distance == pytest.approx((4 + 4) ** 0.5)
    assert e.cover_zone == "z1_2"


def test_far_teammate_keeper_and_opponent_do_not_cover() -> None:
    rows = (
        ACTOR,
        (True, False, False, 32.0, 45.0),  # 11 m
        (True, False, True, 32.0, 34.0),  # kaleci örtme sayılmaz
        (False, False, False, 32.0, 34.0),  # rakip
    )
    (e,) = cover_engagements(_md(("a", H, "interception", 40, 34, rows)))
    assert e.covered is False
    assert e.distance == pytest.approx(11.0)
    assert e.cover_zone is None


def test_no_visible_teammate_is_uncovered() -> None:
    (e,) = cover_engagements(_md(("a", H, "foul", 40, 34, (ACTOR,))))
    assert (e.covered, e.distance) == (False, None)


def test_skips_non_defensive_near_goal_keeper_and_other_team() -> None:
    md = _md(
        ("a", H, "pass", 40, 34, (ACTOR,)),
        ("a", H, "clearance", 8, 34, ((True, True, False, 8.0, 34.0),)),  # kaleye < 12 m
        ("g1", H, "tackle", 40, 34, (ACTOR,)),  # kaleci
        ("c", A, "tackle", 40, 34, (ACTOR,)),
        ("b", H, "tackle", 60, 34, ()),  # karesiz
    )
    assert cover_engagements(md, H) == []
    assert [e.player_id for e in cover_engagements(md, A)] == ["c"]


def test_builder_graph_edges_and_player_attrs() -> None:
    covered = (ACTOR, (True, False, False, 30.0, 36.0))
    md = _md(
        ("a", H, "tackle", 40, 34, covered),
        ("a", H, "tackle", 40, 34, covered),
        ("a", H, "foul", 40, 34, (ACTOR,)),
    )
    assert builders.get("cover_network").requires == CAPS
    g = build("cover_network", [md], team_id=H)
    assert [(e.source, e.target, e.weight) for e in g.edges] == [("a", "z1_2", 2.0)]
    node = next(n for n in g.nodes if n.node_id == "a")
    assert node.kind == "player"
    assert node.attrs["engagements"] == 3
    assert node.attrs["covered"] == 2
    assert node.attrs["cover_rate"] == pytest.approx(2 / 3)
    assert g.card.params["cover_back_m"] == 8.0
