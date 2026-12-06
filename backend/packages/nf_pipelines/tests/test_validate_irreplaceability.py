from pathlib import Path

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


def test_pool_from_files_reads_saved_league_results(tmp_path: Path) -> None:
    import json

    from nf_pipelines.validate_irreplaceability import load_saved_results

    name = output_name("defensive_chain", PhaseGroup.OUT_OF_POSSESSION)
    for league, team in (("l_1", "a"), ("l_2", "b")):
        out = tmp_path / league
        out.mkdir()
        result = _result(team, [(0.1, 0.2)])
        payload = {"teams": [result.model_dump(mode="json")]}
        (out / f"{name}.json").write_text(json.dumps(payload), encoding="utf-8")
    loaded = load_saved_results(tmp_path, ["l:1", "l:2"], name)
    assert [r.team_id for rs in loaded.values() for r in rs] == ["a", "b"]
