import pytest

from nf_validation.synergy_stability import PairRate, Verdict, residualize, stability


def _pairs(values: list[tuple[str, float, float]]) -> list[PairRate]:
    return [PairRate("t", (f"a{i}", f"b{i}"), pos, a, b) for i, (pos, a, b) in enumerate(values)]  # type: ignore[arg-type]


def test_residuals_remove_position_pair_mean() -> None:
    pairs = _pairs([("DF-DF", 10.0, 12.0), ("DF-DF", 20.0, 18.0), ("DF-MD", 5.0, 5.0)])
    res = residualize(pairs)
    assert res == [(-5.0, -3.0), (5.0, 3.0), (0.0, 0.0)]


def test_position_driven_stability_is_not_pair_specific() -> None:
    # oranlar tamamen mevki çiftinden: ham ρ yüksek, artık gürültü
    import random

    rng = random.Random(1)
    values = []
    for pos, level in (("DF-DF", 30.0), ("DF-MD", 15.0), ("MD-FW", 5.0)):
        for _ in range(30):
            values.append((pos, level + rng.gauss(0, 1), level + rng.gauss(0, 1)))
    s = stability(_pairs(values))
    assert s.raw_rho > 0.8
    assert abs(s.residual_rho) < 0.3
    assert s.verdict is Verdict.NOT_PAIR_SPECIFIC


def test_pair_specific_signal_passes() -> None:
    values = [("DF-DF", 10.0 + i, 10.0 + i + 0.5) for i in range(40)]
    s = stability(_pairs(values))
    assert s.residual_rho == pytest.approx(1.0)
    assert s.ci_low > 0 and s.verdict is Verdict.PAIR_SPECIFIC
