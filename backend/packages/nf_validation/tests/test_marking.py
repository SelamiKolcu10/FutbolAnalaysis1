from nf_graph.builders.marking import Mark
from nf_validation.marking import persistence, plausibility, position_shares


def _m(frame: int, d: str, a: str) -> Mark:
    return Mark("m", 1, frame, d, a, 3.0)


POS = {"cb": "DF", "fb": "DF", "st": "FW", "w": "FW", "ocb": "DF", "cm": "MD", "f9": "FW"}


def test_shares_and_rule_pass() -> None:
    marks = [_m(i, "cb", "st") for i in range(6)] + [_m(i, "fb", "ocb") for i in range(2)]
    marks += [_m(i, "f9", "ocb") for i in range(3)] + [_m(i, "f9", "cm") for i in range(1)]
    shares = position_shares(marks, POS)
    assert shares["DF"] == {"FW": 0.75, "DF": 0.25}
    verdict = plausibility(shares)
    assert verdict["df_top"] == "FW" and verdict["fw_top"] == "DF"
    assert verdict["df_fw_over_df"] == 3.0
    assert verdict["passed"] is True


def test_rule_fails_when_defenders_mostly_mark_defenders() -> None:
    marks = [_m(i, "cb", "ocb") for i in range(5)] + [_m(i, "f9", "ocb") for i in range(3)]
    assert plausibility(position_shares(marks, POS))["passed"] is False


def test_persistence_against_random_baseline() -> None:
    # iki savunan iki hücumcu; 10→20 aynı, 20→30 takas
    marks = [_m(10, "cb", "st"), _m(10, "fb", "w"), _m(20, "cb", "st"), _m(20, "fb", "w")]
    marks += [_m(30, "cb", "w"), _m(30, "fb", "st")]
    p, base = persistence(marks)
    assert p == 0.5 and base == 0.5
