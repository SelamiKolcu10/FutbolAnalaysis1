import pytest

from nf_core import Provenance
from nf_engines import PhaseGroup
from nf_engines.irreplaceability import IrreplaceabilityResult, ObservedImpact, PlayerImpact
from nf_validation.irreplaceability_check import correlate, correlation_table


def _result(team: str, pairs: list[tuple[float, float | None]]) -> IrreplaceabilityResult:
    players = tuple(
        PlayerImpact(
            player_id=f"{team}{i}",
            simulated={"pass_volume": sim},
            observed=None
            if obs is None
            else ObservedImpact(n_absent=3, n_present=10, effect={"pass_volume": obs}),
        )
        for i, (sim, obs) in enumerate(pairs)
    )
    return IrreplaceabilityResult(
        team_id=team,
        phase_group=PhaseGroup.IN_POSSESSION,
        metrics=("pass_volume",),
        baseline={"pass_volume": 100.0},
        players=players,
        provenance=Provenance(
            data_version="d", algorithm="irreplaceability", algorithm_version="1"
        ),
    )


def test_monotone_relation_gives_rank_correlation_one() -> None:
    results = [
        _result("t", [(0.1, 0.01), (0.3, 0.02), (0.2, None)]),
        _result("u", [(0.5, 0.2), (0.4, 0.1)]),
    ]
    report = correlate(results, "pass_volume", n_boot=200)
    assert report.n == 4
    assert report.spearman == pytest.approx(1.0)
    assert report.ci_low <= report.spearman <= report.ci_high
    assert 0.0 <= report.p_value <= 1.0
    assert "pass_volume" in correlation_table([report])


def test_too_few_pairs_gives_nan_free_empty_report() -> None:
    report = correlate([_result("t", [(0.1, 0.2), (0.2, None)])], "pass_volume")
    assert report.n == 1 and report.spearman == 0.0 and report.p_value == 1.0
