"""Sentetik depo: t'den d ayrılır, s'den c gelir (bkz. nf_validation transfer backtest testi)."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from nf_core import MarketValue, MatchData, Player, Team
from nf_pipelines import case_study, validate_transfers
from nf_storage.canonical import CanonicalParquetStore

SPOTS = {
    "a": (20.0, 30.0),
    "s1": (21.0, 31.0),
    "u1": (22.0, 30.0),
    "d": (50.0, 30.0),
    "c": (51.0, 31.0),
    "x": (52.0, 30.0),
    "c2": (100.0, 60.0),
    "b": (85.0, 30.0),
    "s2": (86.0, 31.0),
    "u2": (86.0, 30.0),
    "o1": (50.0, 60.0),
    "o2": (60.0, 60.0),
}
OPP = [("o1", 0, 90, "MD"), ("o2", 0, 90, "MD")]


def _hub(left: str, mid: str, right: str) -> tuple[Any, Any]:
    lineup = [(left, 0, 90, "DF"), (mid, 0, 90, "MD"), (right, 0, 90, "FW")]
    return lineup, [[left, mid, right, mid, left]] * 4


@pytest.fixture
def store(tmp_path: Path, lineup_match: Any) -> Path:
    before = {
        "t": _hub("a", "d", "b"),
        "s": _hub("s1", "c", "s2"),
        "u": _hub("u1", "c2", "u2"),
    }
    after = {"t": _hub("a", "c", "b"), "s": _hub("s1", "x", "s2"), "u": before["u"]}
    ms: list[MatchData] = []
    for phase, teams, day0 in (("p", before, 0), ("q", after, 10)):
        for i in range(2):
            for k, (team, (lineup, chains)) in enumerate(teams.items()):
                ms.append(
                    lineup_match(
                        f"{phase}{team}{i}",
                        day0 + 3 * i + k / 10,
                        team,
                        "o",
                        {team: lineup, "o": OPP},
                        {team: chains, "o": [["o1", "o2"]]},
                        spots=SPOTS,
                    )
                )
    root = tmp_path / "canonical"
    st = CanonicalParquetStore(root, tenant_id="public")
    st.write_match_data("all", ms)
    st.write("players", "all", [Player(player_id=p, name=f"Oyuncu {p.upper()}") for p in SPOTS])
    st.write("teams", "all", [Team(team_id=t, name=f"Takım {t.upper()}") for t in "tsuo"])
    return root


def test_validate_transfers_writes_report_and_logs(store: Path, tmp_path: Path) -> None:
    out, exp = tmp_path / "out", tmp_path / "exp"
    args = [
        "--canonical",
        str(store),
        "--as-of",
        "2017-08-06",
        "--out",
        str(out),
        "--experiments",
        str(exp),
        "--min-minutes-before",
        "90",
    ]
    assert validate_transfers.main(args) == 0
    report = out / "coarse" / "none"
    data = json.loads((report / "transfer_backtest.json").read_text(encoding="utf-8"))
    assert data["queries"][0]["best_arrival"] == "c"
    assert "Oyuncu D" in (report / "transfer_backtest.md").read_text(encoding="utf-8")
    assert (exp / "public" / "runs.jsonl").exists()


def test_validate_transfers_all_value_rules_with_comparison(store: Path, tmp_path: Path) -> None:
    st = CanonicalParquetStore(store, tenant_id="public")
    day = date(2017, 7, 1)
    eur = {"a": 1e6, "d": 1e7, "b": 3e7, "c": 2e7, "c2": 1e9}
    st.write(
        "market_values",
        "tm",
        [MarketValue(player_id=p, date=day, value_eur=v) for p, v in eur.items()],
    )
    out, exp = tmp_path / "out", tmp_path / "exp"
    args = ["--canonical", str(store), "--as-of", "2017-08-06", "--out", str(out)]
    args += ["--experiments", str(exp), "--min-minutes-before", "90", "--value-rule", "all"]
    assert validate_transfers.main(args) == 0
    for rule in ("none", "squad_max", "slot_band"):
        data = json.loads((out / "coarse" / rule / "transfer_backtest.json").read_text("utf-8"))
        assert data["value_rule"] == rule and data["queries"][0]["best_arrival"] == "c"
    text = (out / "coarse" / "value_rules.md").read_text(encoding="utf-8")
    assert "squad_max" in text and "slot_band" in text and "düşen" in text
    runs = (exp / "public" / "runs.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(runs) == 3 and all('"value_rule"' in r for r in runs)


def test_case_study_writes_markdown_and_figures(store: Path, tmp_path: Path) -> None:
    out = tmp_path / "cases"
    args = [
        "--player",
        "oyuncu c",
        "--canonical",
        str(store),
        "--as-of",
        "2017-08-06",
        "--out",
        str(out),
        "--min-minutes-before",
        "90",
    ]
    assert case_study.main(args) == 0
    case = out / "oyuncu-c"
    text = (case / "vaka.md").read_text(encoding="utf-8")
    assert "Oyuncu C" in text and "(gerçek transfer)" in text and "Oyuncu D" in text
    assert (case / "once.png").stat().st_size > 0 and (case / "sonra.png").stat().st_size > 0
    assert "Bütçe" in text and "değer verisi yok" in text  # depoda değer yok


@pytest.mark.parametrize(("c_value", "listed"), [(2e7, True), (5e8, False)])
def test_case_study_applies_budget_cap(
    store: Path, tmp_path: Path, c_value: float, listed: bool
) -> None:
    eur = {"a": 1e6, "d": 1e7, "b": 3e7, "c": c_value}
    CanonicalParquetStore(store, tenant_id="public").write(
        "market_values",
        "tm",
        [MarketValue(player_id=p, date=date(2017, 7, 1), value_eur=v) for p, v in eur.items()],
    )
    out = tmp_path / "cases"
    args = ["--player", "oyuncu c", "--canonical", str(store), "--as-of", "2017-08-06"]
    assert case_study.main([*args, "--out", str(out), "--min-minutes-before", "90"]) == 0
    text = (out / "oyuncu-c" / "vaka.md").read_text(encoding="utf-8")
    assert "Bütçe tavanı 30.0 M€" in text  # t'nin en değerli düzenli oyuncusu b
    assert ("(gerçek transfer)" in text) is listed
    assert ("kısa listede **yok**" in text) is not listed
