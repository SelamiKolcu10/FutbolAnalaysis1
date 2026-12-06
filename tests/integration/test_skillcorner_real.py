"""Gerçek SkillCorner açık verisiyle (A-League 2024/25, 1 fps) uçtan uca kontroller.

Çalıştırma: `uv run pytest -m real_data`. Önce:
    uv run python -m nf_adapters.skillcorner.download
    uv run python -m nf_pipelines.load_skillcorner_open
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nf_storage.canonical import CanonicalParquetStore

CANONICAL = Path("data/canonical")
TENANT = "skillcorner_open"

pytestmark = [
    pytest.mark.real_data,
    pytest.mark.skipif(
        not (CANONICAL / TENANT / "tracking").exists(), reason="SkillCorner verisi yüklenmemiş"
    ),
]

Query = Callable[[str], list[tuple[Any, ...]]]


@pytest.fixture(scope="module")
def q() -> Query:
    con = CanonicalParquetStore(CANONICAL, tenant_id=TENANT).connect()
    return lambda sql: con.execute(sql).fetchall()


def test_all_matches_loaded_with_tracking(q: Query) -> None:
    ((matches, tracked),) = q(
        "select (select count(*) from matches), (select count(distinct match_id) from tracking)"
    )
    assert matches == 20 and tracked == 20


def test_about_22_players_per_frame(q: Query) -> None:
    ((median_players,),) = q(
        "select median(n) from (select match_id, period_id, frame, count(*) n from tracking"
        " where player_id is not null group by all)"
    )
    assert 20 <= median_players <= 22


def test_keepers_guard_their_own_goal_in_both_periods(q: Query) -> None:
    """Maç çerçevesi: ev sahibi iki dönemde de soldan sağa hücum eder."""
    rows = q(
        "select m.home_team_id = t.team_id home, t.period_id, avg(t.x)"
        " from tracking t join appearances a using (match_id, player_id)"
        " join matches m using (match_id) where a.position = 'GK' group by all"
    )
    for home, _period, mean_x in rows:
        assert (mean_x < 30) if home else (mean_x > 75)


def test_every_tracked_player_in_lineup_and_possession_mostly_known(q: Query) -> None:
    ((orphans, known),) = q(
        "select (select count(*) from tracking t anti join appearances a"
        "   using (match_id, player_id) where t.player_id is not null),"
        " (select avg((possession_team_id is not null)::int) from tracking where player_id is null)"
    )
    assert orphans == 0
    assert known > 0.6


def test_marking_plausibility_on_sample_matches() -> None:
    """Faz 6j: savunan DF'ler en çok rakip FW'yi, FW'ler rakip DF'yi tutar; eşleşmeler kalıcı."""
    from nf_pipelines.validate_marking import evaluate

    store = CanonicalParquetStore(CANONICAL, tenant_id=TENANT)
    ids = [md.match.match_id for md in store.read_all_match_data()][:3]
    r = evaluate(store.read_match_data(i) for i in ids)
    assert r["passed"] is True
    assert r["all"]["persistence"] > 3 * r["all"]["persistence_baseline"]
