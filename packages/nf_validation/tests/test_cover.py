from nf_graph.builders.cover_network import Engagement
from nf_validation.cover import Verdict, describe, split_half_reliability


def _e(match: str, player: str, covered: bool, x: float = 50.0) -> Engagement:
    return Engagement(
        match_id=match,
        action_id=0,
        team_id="t1",
        player_id=player,
        x=x,
        y=34.0,
        covered=covered,
        distance=3.0 if covered else 9.0,
        cover_zone="z1_1" if covered else None,
    )


def _season(rates: dict[str, tuple[float, float]], n: int = 20) -> dict[str, list[Engagement]]:
    """İki yarı için oyuncu başına örtme oranı → maç başına çıkışlar (m0 tek, m1 çift yarı)."""
    out: dict[str, list[Engagement]] = {"m0": [], "m1": []}
    for player, (r0, r1) in rates.items():
        for match, rate in (("m0", r0), ("m1", r1)):
            k = round(rate * n)
            out[match] += [_e(match, player, i < k) for i in range(n)]
    return out


def test_consistent_player_rates_are_stable() -> None:
    rates = {f"p{i}": (0.1 * i, 0.1 * i + 0.02) for i in range(9)}
    r = split_half_reliability(_season(rates), ["m0", "m1"])
    assert r.players == 9
    assert r.rho is not None and r.rho > 0.95
    assert r.verdict is Verdict.STABLE


def test_reversed_rates_are_exploratory_and_few_players_inconclusive() -> None:
    rates = {f"p{i}": (0.1 * i, 0.9 - 0.1 * i) for i in range(9)}
    assert split_half_reliability(_season(rates), ["m0", "m1"]).verdict is Verdict.EXPLORATORY
    few = {f"p{i}": (0.1 * i, 0.1 * i) for i in range(5)}
    r = split_half_reliability(_season(few), ["m0", "m1"])
    assert (r.players, r.verdict) == (5, Verdict.INCONCLUSIVE)


def test_players_below_minimum_per_half_are_excluded() -> None:
    rates = {f"p{i}": (0.1 * i, 0.1 * i) for i in range(9)}
    r = split_half_reliability(_season(rates, n=10), ["m0", "m1"])
    assert r.players == 0 and r.rho is None


def test_describe_by_third() -> None:
    es = [
        _e("m", "a", True, 20),
        _e("m", "a", False, 20),
        _e("m", "a", True, 50),
        _e("m", "a", False, 90),
    ]
    d = describe(es)
    assert d["engagements"] == 4 and d["cover_rate"] == 0.5
    assert d["by_third"] == {
        "defensive": {"n": 2, "cover_rate": 0.5},
        "middle": {"n": 1, "cover_rate": 1.0},
        "attacking": {"n": 1, "cover_rate": 0.0},
    }
