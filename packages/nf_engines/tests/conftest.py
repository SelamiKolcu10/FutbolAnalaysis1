"""Oyuncak maç: t1 (p1, p2, p3, p4) - t2 (q1). Faz ve possession etiketleri elle verildi."""

import pytest

from nf_core import Action, Appearance, Capability, Match, MatchData

# (takım, oyuncu, tür, sonuç, başlangıç, bitiş, faz, possession, xT)
SPECS = [
    ("t1", "p1", "pass", "success", (10, 10), (30, 30), "build_up", 0, 0.02),  # → p2
    ("t1", "p2", "pass", "success", (30, 30), (60, 40), "build_up", 0, 0.01),  # → p1
    ("t1", "p1", "pass", "success", (60, 40), (80, 20), "attack", 0, 0.05),  # → p2
    ("t1", "p2", "pass", "fail", (80, 20), (95, 30), "attack", 0, None),
    ("t2", "q1", "interception", "success", (10, 38), (10, 38), "defence", 1, None),
    ("t2", "q1", "pass", "success", (12, 38), (40, 30), "transition_to_attack", 1, None),
    ("t1", "p3", "tackle", "fail", (65, 38), (65, 38), "transition_to_defence", 1, None),  # pres
    ("t1", "p1", "interception", "success", (60, 30), (60, 30), "transition_to_defence", 2, None),
    ("t1", "p1", "pass", "success", (60, 30), (70, 30), "transition_to_attack", 2, 0.03),  # → p2
    ("t1", "p2", "dribble", "success", (70, 30), (80, 30), "transition_to_attack", 2, 0.04),
    ("t1", "p2", "shot", "fail", (90, 34), (105, 34), "attack", 2, None),
]
SPANS = {"p1": (0, 90, "MD"), "p2": (0, 90, "FW"), "p3": (0, 45, "DF"), "p4": (45, 90, "GK")}


@pytest.fixture
def toy_match() -> MatchData:
    actions = tuple(
        Action(
            action_id=i,
            match_id="m1",
            period_id=1,
            time_seconds=2.0 * i,
            team_id=team,
            player_id=player,
            action_type=kind,  # type: ignore[arg-type]
            result=result,  # type: ignore[arg-type]
            bodypart="foot",
            start_x=start[0],
            start_y=start[1],
            end_x=end[0],
            end_y=end[1],
            phase=phase,  # type: ignore[arg-type]
            possession_id=poss,
            xt=xt,
        )
        for i, (team, player, kind, result, start, end, phase, poss, xt) in enumerate(SPECS)
    )
    apps = tuple(
        Appearance(
            match_id="m1",
            team_id="t1",
            player_id=p,
            is_starter=s == 0,
            minute_in=s,
            minute_out=e,
            position=pos,
        )
        for p, (s, e, pos) in SPANS.items()
    ) + (
        Appearance(
            match_id="m1", team_id="t2", player_id="q1", is_starter=True, minute_in=0, minute_out=90
        ),
    )
    return MatchData(
        match=Match(
            match_id="m1", competition_id="c", season_id="s", home_team_id="t1", away_team_id="t2"
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=actions,
    )
