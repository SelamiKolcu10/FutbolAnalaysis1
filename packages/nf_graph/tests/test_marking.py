from nf_core import Appearance, Capability, Match, MatchData, TrackingPoint
from nf_graph.builders import build, builders
from nf_graph.builders.marking import marking_assignments

H, A = "t1", "t2"
MATCH = Match(match_id="m1", competition_id="c", season_id="s", home_team_id=H, away_team_id=A)
LINEUP = {
    "g1": (H, "GK"),
    "d1": (H, "DF"),
    "d2": (H, "DF"),
    "g2": (A, "GK"),
    "f1": (A, "FW"),
    "f2": (A, "FW"),
}

# kare → (sahip takım, {oyuncu: (x, y, algılandı)})
Frame = tuple[str | None, dict[str, tuple[float, float, bool]]]


def _md(frames: dict[int, Frame]) -> MatchData:
    points = []
    for frame, (owner, pos) in frames.items():
        for pid, (x, y, det) in pos.items():
            points.append(
                TrackingPoint(
                    match_id="m1",
                    frame=frame,
                    period_id=1,
                    time_seconds=frame / 10,
                    player_id=pid,
                    team_id=LINEUP[pid][0],
                    x=x,
                    y=y,
                    detected=det,
                    possession_team_id=owner,
                )
            )
    return MatchData(
        match=MATCH,
        capabilities=frozenset({Capability.LINEUPS, Capability.TRACKING}),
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
            for p, (t, pos) in LINEUP.items()
        ),
        tracking=tuple(points),
    )


BASE = {
    "g1": (5.0, 34.0, True),
    "g2": (100.0, 34.0, True),
    "d1": (30.0, 20.0, True),
    "d2": (30.0, 50.0, True),
    "f1": (27.0, 22.0, True),
    "f2": (28.0, 47.0, True),
}


def test_assignment_only_when_opponent_has_ball_and_within_radius() -> None:
    far = dict(BASE, f2=(60.0, 47.0, True))  # d2 ile 30 m: tutmuyor
    md = _md({10: (A, BASE), 20: (H, BASE), 30: (None, BASE), 40: (A, far)})
    marks = marking_assignments(md, H)
    assert [(m.frame, m.defender, m.attacker) for m in marks] == [
        (10, "d1", "f1"),
        (10, "d2", "f2"),
        (40, "d1", "f1"),
    ]
    assert all(m.defender not in ("g1",) and m.attacker != "g2" for m in marks)


def test_detected_only_drops_extrapolated_positions() -> None:
    hidden = dict(BASE, f2=(28.0, 47.0, False))
    md = _md({10: (A, hidden)})
    assert len(marking_assignments(md, H)) == 2
    assert [(m.defender, m.attacker) for m in marking_assignments(md, H, detected_only=True)] == [
        ("d1", "f1")
    ]


def test_builder_edges_and_handovers() -> None:
    swap = dict(BASE, f1=(30.0, 47.0, True), f2=(29.0, 21.0, True))  # forvetler yer değiştirdi
    md = _md({10: (A, BASE), 20: (A, BASE), 30: (A, swap)})
    assert builders.get("marking").requires == {Capability.LINEUPS, Capability.TRACKING}
    g = build("marking", [md], team_id=H)
    edges = {(e.source, e.target): e.weight for e in g.edges}
    assert edges == {("d1", "f1"): 2.0, ("d2", "f2"): 2.0, ("d1", "f2"): 1.0, ("d2", "f1"): 1.0}
    attrs = {n.node_id: n.attrs for n in g.nodes}
    # f1'i 20'de d1, 30'da d2 tuttu → d1 el verdi; f2 için tersi
    assert attrs["d1"]["handovers_out"] == 1 and attrs["d2"]["handovers_out"] == 1
    assert attrs["d1"]["marking_frames"] == 3 and attrs["d1"]["marked_players"] == 2
    assert attrs["f1"]["side"] == "attacker" and attrs["d1"]["side"] == "defender"
    assert g.card.params["radius_m"] == 10.0
