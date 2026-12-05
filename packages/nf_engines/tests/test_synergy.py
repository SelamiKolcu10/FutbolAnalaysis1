"""İkili uyum: a-b-c üçgen paslaşıyor; d yalnızca a ile ve az paslaşıyor."""

from typing import Any

import pytest

from nf_engines.synergy import SynergyRequest, synergy


def test_triangle_pairs_outscore_peripheral_pair(lineup_match: Any) -> None:
    lineup = [("a", 0, 90, "MD"), ("b", 0, 90, "MD"), ("c", 0, 90, "MD"), ("d", 45, 90, "MD")]
    opp = [("o1", 0, 90, "MD"), ("o2", 0, 90, "MD")]
    chains = [["a", "b", "c", "a"]] * 5 + [["d", "a"]]
    ms = [lineup_match(f"m{i}", i, "t", "o", {"t": lineup, "o": opp},
                       {"t": chains, "o": [["o1", "o2"]]}) for i in range(2)]  # fmt: skip
    r = synergy(ms, SynergyRequest(team_id="t", min_pair_minutes=0))
    by = {p.players: p for p in r.pairs}
    assert set(by) == {("a", "b"), ("a", "c"), ("b", "c"), ("a", "d")}
    assert by[("a", "b")].shared_minutes == 180
    assert by[("a", "b")].passes_per90 == pytest.approx(5.0)  # maç başı 5 a→b
    assert by[("a", "d")].passes_per90 == pytest.approx(2.0)  # 2 pas / 90 ortak dk
    assert by[("a", "d")].triangles_per90 == 0.0
    assert by[("a", "b")].score > by[("a", "d")].score
    assert r.pairs[0].score >= r.pairs[-1].score  # skora göre azalan


def test_min_pair_minutes_filters(lineup_match: Any) -> None:
    lineup = [("a", 0, 90, "MD"), ("d", 80, 90, "MD")]
    md = lineup_match("m0", 0, "t", "o", {"t": lineup, "o": [("o1", 0, 90, "MD")]},
                      {"t": [["d", "a"]]})  # fmt: skip
    assert synergy([md], SynergyRequest(team_id="t", min_pair_minutes=30)).pairs == ()
