from nf_core import Provenance
from nf_engines import PhaseGroup
from nf_engines.irreplaceability import IrreplaceabilityResult
from nf_engines.irreplaceability.engine import ObservedImpact, PlayerImpact
from nf_pipelines.validate_irreplaceability import output_name, pooled_reports


def _result(team: str, pairs: list[tuple[float, float]]) -> IrreplaceabilityResult:
    return IrreplaceabilityResult(
        team_id=team,
        network="defensive_chain",
        phase_group=PhaseGroup.OUT_OF_POSSESSION,
        metrics=("pass_volume",),
        baseline={"pass_volume": 10.0},
        players=tuple(
            PlayerImpact(
                player_id=f"{team}{i}",
                simulated={"pass_volume": s},
                observed=ObservedImpact(n_absent=3, n_present=10, effect={"pass_volume": o}),
            )
            for i, (s, o) in enumerate(pairs)
        ),
        provenance=Provenance(
            data_version="dv", algorithm="irreplaceability", algorithm_version="1.1.0", params={}
        ),
    )


def test_output_name_keeps_faz3_default() -> None:
    assert output_name("pass_network", PhaseGroup.IN_POSSESSION) == "irreplaceability"
    assert (
        output_name("defensive_chain", PhaseGroup.OUT_OF_POSSESSION)
        == "irreplaceability_defensive_chain_out_of_possession"
    )


def test_pooled_reports_use_all_leagues() -> None:
    increasing = [(0.1 * i, 0.1 * i) for i in range(4)]
    pooled = pooled_reports(
        {
            "l1": [_result("a", increasing)],
            "l2": [_result("b", [(1.0 + s, 1.0 + o) for s, o in increasing])],
        }
    )
    report = next(r for r in pooled if r.metric == "pass_volume")
    assert report.n == 8
    assert report.spearman == 1.0
