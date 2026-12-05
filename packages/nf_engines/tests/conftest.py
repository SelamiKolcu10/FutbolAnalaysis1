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


# Rol → (pas başlangıcı, savunma aksiyonu konumu). Pas bir sonraki rolün konumuna gider.
ROLES = {
    "cb": ((15.0, 34.0), (12.0, 30.0)),
    "lb": ((25.0, 5.0), (22.0, 8.0)),
    "cm": ((50.0, 34.0), (48.0, 40.0)),
    "st": ((92.0, 34.0), (85.0, 30.0)),
}
ORDER = ["cb", "lb", "cm", "st"]


def _role_match(match_id: str, home: str, away: str, rounds: int) -> MatchData:
    specs: list[tuple[str, str, str, str, tuple[float, float], tuple[float, float], str, int]] = []
    poss = 0
    for team, prefix in ((home, home[-1]), (away, away[-1])):
        for _ in range(rounds):
            for i, role in enumerate(ORDER):
                start = ROLES[role][0]
                if role == "st":
                    specs.append((team, f"{prefix}_{role}", "shot", "fail", start, (105, 34),
                                  "attack", poss))  # fmt: skip
                else:
                    nxt = ROLES[ORDER[i + 1]][0]
                    specs.append((team, f"{prefix}_{role}", "pass", "success", start, nxt,
                                  "attack", poss))  # fmt: skip
            poss += 1
            for role in ORDER:
                spot = ROLES[role][1]
                specs.append((team, f"{prefix}_{role}", "interception", "success", spot, spot,
                              "defence", poss))  # fmt: skip
            poss += 1
    actions = tuple(
        Action(
            action_id=i,
            match_id=match_id,
            period_id=1,
            time_seconds=3.0 * i,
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
            possession_id=p,
        )
        for i, (team, player, kind, result, start, end, phase, p) in enumerate(specs)
    )
    apps = tuple(
        Appearance(
            match_id=match_id,
            team_id=team,
            player_id=f"{team[-1]}_{role}",
            is_starter=True,
            minute_in=0,
            minute_out=90,
            position="FW" if role == "st" else "MD",
        )
        for team in (home, away)
        for role in ORDER
    )
    return MatchData(
        match=Match(
            match_id=match_id,
            competition_id="c",
            season_id="s",
            home_team_id=home,
            away_team_id=away,
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=actions,
    )


@pytest.fixture
def role_league() -> list[MatchData]:
    """İki maç: ta (a_*) - tb (b_*), her takımda aynı dört rol."""
    return [_role_match("r1", "ta", "tb", rounds=3), _role_match("r2", "tb", "ta", rounds=2)]


# (oyuncu, giriş dk, çıkış dk, mevki); giriş 0 = ilk 11
LineupSpec = list[tuple[str, int, int, str]]


def make_lineup_match(
    match_id: str,
    day: int,
    home: str,
    away: str,
    lineups: dict[str, LineupSpec],
    chains: dict[str, list[list[str]]],
    score: tuple[int, int] = (0, 0),
) -> MatchData:
    """Kadro ve pas zincirlerinden maç: zincirdeki her oyuncu sıradakine başarılı pas verir,
    son oyuncunun pası başarısızdır. Konum, oyuncunun kadrodaki sırasından türetilir."""
    from datetime import UTC, datetime, timedelta

    order = {p: i for spec in lineups.values() for i, (p, *_rest) in enumerate(spec)}
    specs: list[tuple[str, str, str, int]] = []
    poss = 0
    for team, team_chains in chains.items():
        for chain in team_chains:
            for i, player in enumerate(chain):
                specs.append((team, player, "success" if i < len(chain) - 1 else "fail", poss))
            poss += 1
    actions = tuple(
        Action(
            action_id=i,
            match_id=match_id,
            period_id=1,
            time_seconds=2.0 * i,
            team_id=team,
            player_id=player,
            action_type="pass",
            result=result,  # type: ignore[arg-type]
            bodypart="foot",
            start_x=10.0 + 8.0 * (order.get(player, 0) % 11),
            start_y=34.0,
            end_x=50.0,
            end_y=34.0,
            phase="build_up",
            possession_id=p,
        )
        for i, (team, player, result, p) in enumerate(specs)
    )
    apps = tuple(
        Appearance(
            match_id=match_id,
            team_id=team,
            player_id=p,
            is_starter=s == 0,
            minute_in=s,
            minute_out=e,
            position=pos,
        )
        for team, spec in lineups.items()
        for p, s, e, pos in spec
    )
    return MatchData(
        match=Match(
            match_id=match_id,
            competition_id="c",
            season_id="s",
            home_team_id=home,
            away_team_id=away,
            kickoff=datetime(2017, 8, 1, tzinfo=UTC) + timedelta(days=day),
            home_score=score[0],
            away_score=score[1],
        ),
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=actions,
    )


@pytest.fixture
def lineup_match() -> object:
    return make_lineup_match
