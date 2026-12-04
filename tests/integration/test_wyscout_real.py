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
    ((n_actions,),) = q("select count(*) from actions")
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
