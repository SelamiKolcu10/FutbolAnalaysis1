"""Paketler arası paylaşılan test yardımcıları (pytest kök conftest)."""

import pytest

from nf_core import Action, Appearance, Capability, Match, MatchData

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
    spots: dict[str, tuple[float, float]] | None = None,
) -> MatchData:
    """Kadro ve pas zincirlerinden maç: zincirdeki her oyuncu sıradakine başarılı pas verir,
    son oyuncunun pası başarısızdır. Konum `spots`'tan, yoksa kadrodaki sıradan türetilir."""
    from datetime import UTC, datetime, timedelta

    order = {p: i for spec in lineups.values() for i, (p, *_rest) in enumerate(spec)}

    def spot(player: str) -> tuple[float, float]:
        if spots and player in spots:
            return spots[player]
        return (10.0 + 8.0 * (order.get(player, 0) % 11), 34.0)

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
            start_x=spot(player)[0],
            start_y=spot(player)[1],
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
