from nf_pipelines.validate_synergy_effect import evaluate, markdown


def test_evaluate_empty_league_does_not_pass() -> None:
    r = evaluate({"c": []})
    assert r["pooled"]["n"] == 0 and r["passed"] is False
    assert "GEÇMEDİ" in markdown(r)
