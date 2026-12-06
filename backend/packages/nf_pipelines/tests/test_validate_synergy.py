from nf_engines import PhaseGroup
from nf_pipelines.validate_synergy import evaluate, league_pairs, markdown


def test_evaluate_shapes_on_empty_league() -> None:
    r = evaluate({"c": []})
    assert set(r) == {"in_possession", "out_of_possession", "passed"}
    assert r["in_possession"]["pooled"]["verdict"] == "inconclusive"
    assert r["passed"] == {"in_possession": False, "out_of_possession": False}
    assert "birleşik" in markdown(r)
    assert league_pairs([], PhaseGroup.IN_POSSESSION) == []
