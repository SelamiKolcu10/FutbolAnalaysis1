"""Gerçek StatsBomb açık verisiyle (Bundesliga 2023/24, 360) uçtan uca kontroller.

Çalıştırma: `uv run pytest -m real_data`. Önce veriyi indir ve kanonik katmanı yükle:
    uv run python -m nf_adapters.statsbomb.download --competition 9 --season 281
    uv run python -m nf_pipelines.load_statsbomb_open --competition 9 --season 281
"""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from nf_core import Capability
from nf_storage.canonical import CanonicalParquetStore

CANONICAL = Path("data/canonical")
TENANT = "statsbomb_open"

pytestmark = [
    pytest.mark.real_data,
    pytest.mark.skipif(
        not (CANONICAL / TENANT / "freeze_frames").exists(), reason="StatsBomb verisi yüklenmemiş"
    ),
]

Query = Callable[[str], list[tuple[Any, ...]]]


@pytest.fixture(scope="module")
def q() -> Query:
    con = CanonicalParquetStore(CANONICAL, tenant_id=TENANT).connect()
    return lambda sql: con.execute(sql).fetchall()


def test_leverkusen_season_complete(q: Query) -> None:
    assert q("select count(*) from matches where competition_id = 'statsbomb:9'") == [(34,)]
    ((n_actions,),) = q("select count(*) from actions")
    assert 60_000 < n_actions < 100_000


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


def test_every_team_attacks_left_to_right(q: Query) -> None:
    """Kanonik yön sözleşmesi: hem ev sahibi hem deplasman şutları rakip kaleye yakın."""
    rows = q(
        "select a.team_id = m.home_team_id, avg(start_x) from actions a"
        " join matches m using (match_id) where action_type = 'shot' group by 1"
    )
    assert len(rows) == 2 and all(avg_x > 80 for _, avg_x in rows)


def test_right_footed_corners_from_the_right_start_near_y_zero(q: Query) -> None:
    """y = 0 hücum edenin sağ taç çizgisi: kornerler y ≈ 0 veya y ≈ 68'den, x ≈ 105'ten atılır."""
    rows = q(
        "select min(start_x), sum((start_y < 5)::int), sum((start_y > 63)::int), count(*)"
        " from actions where action_type in ('corner_crossed', 'corner_short')"
    )
    ((min_x, near_zero, near_width, total),) = rows
    assert min_x > 100 and near_zero + near_width == total and near_zero > 0.3 * total


def test_freeze_frame_actor_is_at_action_start(q: Query) -> None:
    """Kare koordinatları aksiyonla aynı çerçevede: aktör aksiyonun başladığı yerde."""
    ((median, p99, n),) = q(
        "select median(d), quantile_cont(d, 0.99), count(*) from ("
        " select sqrt((f.x - a.start_x) ^ 2 + (f.y - a.start_y) ^ 2) d from freeze_frames f"
        " join actions a using (match_id, action_id) where f.actor)"
    )
    assert n > 50_000 and median < 0.2 and p99 < 1.0


def test_opponent_keeper_guards_the_attacked_goal(q: Query) -> None:
    ((own_x, opp_x),) = q(
        "select avg(x) filter (where teammate), avg(x) filter (where not teammate)"
        " from freeze_frames where keeper"
    )
    assert own_x < 30 and opp_x > 75


def test_frames_capability_follows_content() -> None:
    store = CanonicalParquetStore(CANONICAL, tenant_id=TENANT)
    with_frames = sum(
        Capability.FREEZE_FRAMES in md.capabilities for md in store.read_all_match_data()
    )
    assert with_frames == 31  # 3 maçta sağlayıcının 360 sürümü olaylarla eşleşmiyor


def test_frame_anchors_carry_identity(q: Query) -> None:
    """Faz 6e çapaları: aktör satırı aksiyonun oyuncusu, kaleci satırları sahadaki kaleci."""
    ((frames, anchored, wrong, keepers, keeper_ok),) = q(
        "select count(distinct (f.match_id, f.action_id)) filter (where f.actor),"
        " count(*) filter (where f.actor and f.player_id is not null),"
        " count(*) filter (where f.actor and f.player_id is distinct from a.player_id"
        "   and f.player_id is not null),"
        " count(*) filter (where f.keeper and not f.actor),"
        " count(*) filter (where f.keeper and not f.actor and f.player_id is not null)"
        " from freeze_frames f join actions a using (match_id, action_id)"
    )
    # sağlayıcı nadiren iki satırı aktör işaretler: kare başına tam bir çapa
    assert frames > 50_000 and anchored == frames and wrong == 0
    assert keeper_ok / keepers > 0.99


def test_cover_network_engagements_and_rates() -> None:
    """Faz 6f: kimliksiz örtme — çıkış sayısı ve örtme oranı makul aralıkta; stoper son hat
    olduğundan orta sahadan daha az örtülür."""
    from nf_graph.builders import build

    store = CanonicalParquetStore(CANONICAL, tenant_id=TENANT)
    matches = [md for md in store.read_all_match_data() if md.freeze_frames]
    leverkusen = "statsbomb:904"
    g = build("cover_network", matches, team_id=leverkusen)
    attrs = {n.node_id: n.attrs for n in g.nodes if n.kind == "player"}
    total = sum(int(a["engagements"]) for a in attrs.values())  # type: ignore[arg-type]
    covered = sum(int(a["covered"]) for a in attrs.values())  # type: ignore[arg-type]
    assert total > 1000 and 0.4 < covered / total < 0.75
    tah, xhaka = "statsbomb:8221", "statsbomb:3500"
    assert attrs[tah]["cover_rate"] < attrs[xhaka]["cover_rate"]  # type: ignore[operator]
