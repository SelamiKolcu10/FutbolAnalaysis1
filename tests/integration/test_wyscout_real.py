"""Gerçek Wyscout açık verisiyle uçtan uca kontroller.

Çalıştırma: `uv run pytest -m real_data`. Önce veriyi indir ve kanonik katmanı yükle:
    uv run python -m nf_adapters.wyscout.download
    uv run python -m nf_pipelines.load_wyscout_open --area England
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nf_storage.canonical import CanonicalParquetStore

CANONICAL = Path("data/canonical")

pytestmark = [
    pytest.mark.real_data,
    pytest.mark.skipif(
        not (CANONICAL / "public" / "matches").exists(), reason="kanonik veri yüklenmemiş"
    ),
]

Query = Callable[[str], list[tuple[Any, ...]]]


@pytest.fixture(scope="module")
def q() -> Query:
    con = CanonicalParquetStore(CANONICAL, tenant_id="public").connect()
    return lambda sql: con.execute(sql).fetchall()


def test_england_season_complete(q: Query) -> None:
    assert q("select count(*) from matches where competition_id = 'wyscout:364'") == [(380,)]
    # Depoda başka ligler de olabilir; yalnız İngiltere maçlarının aksiyonları sayılır
    ((n_actions,),) = q(
        "select count(*) from actions where match_id in"
        " (select match_id from matches where competition_id = 'wyscout:364')"
    )
    assert 400_000 < n_actions < 700_000


def test_every_acting_player_has_appearance(q: Query) -> None:
    orphans = q(
        "select count(*) from actions a"
        " left join appearances p using (match_id, team_id, player_id)"
        " where a.player_id is not null and p.player_id is null"
    )
    assert orphans == [(0,)]


def test_eleven_starters_per_team(q: Query) -> None:
    counts = q(
        "select distinct c from (select match_id, team_id, count(*) c from appearances"
        " where is_starter group by 1, 2)"
    )
    assert counts == [(11,)]


def test_every_action_has_phase_and_possession(q: Query) -> None:
    missing = q("select count(*) from actions where phase is null or possession_id is null")
    assert missing == [(0,)]
    ((n_phases,),) = q("select count(distinct phase) from actions")
    assert n_phases == 6


def test_possessions_per_match_plausible(q: Query) -> None:
    ((lo, hi),) = q(
        "select min(n), max(n) from"
        " (select match_id, count(distinct possession_id) n from actions group by 1)"
    )
    assert lo >= 150 and hi <= 450


def test_every_team_attacks_left_to_right(q: Query) -> None:
    """Kanonik yön sözleşmesi: hem ev sahibi hem deplasman şutları rakip kaleye yakın."""
    rows = q(
        "select a.team_id = m.home_team_id, avg(start_x) from actions a"
        " join matches m using (match_id) where action_type = 'shot' group by 1"
    )
    assert len(rows) == 2 and all(avg_x > 80 for _, avg_x in rows)


def test_xt_model_increases_towards_goal() -> None:
    import json

    path = Path("data/models/xt/public/wyscout_364__wyscout_181150.json")
    values = json.loads(path.read_text(encoding="utf-8"))["values"]
    col_means = [sum(col) / len(col) for col in values]
    assert col_means[-1] > 5 * col_means[0]
    assert col_means == sorted(col_means)
