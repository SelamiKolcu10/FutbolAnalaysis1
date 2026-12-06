from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from nf_core import Action, Appearance, Capability, FreezeFramePlayer, Match, MatchData, Player
from nf_storage.canonical import CanonicalParquetStore, StorageError


def _match_data(match_id: str, n_actions: int = 3) -> MatchData:
    match = Match(
        match_id=match_id,
        competition_id="wyscout:364",
        season_id="wyscout:181150",
        home_team_id="wyscout:1",
        away_team_id="wyscout:2",
        kickoff=datetime(2017, 8, 11, 18, 45, tzinfo=UTC),
        home_score=1,
        away_score=0,
        external_ids={"wyscout": match_id.split(":")[1]},
    )
    actions = tuple(
        Action(
            action_id=i,
            match_id=match_id,
            period_id=1,
            time_seconds=float(i),
            team_id="wyscout:1" if i % 2 == 0 else "wyscout:2",
            player_id="wyscout:11" if i % 2 == 0 else None,
            action_type="pass",
            result="success",
            bodypart="foot",
            start_x=10.0,
            start_y=20.0,
            end_x=30.5,
            end_y=40.0,
        )
        for i in range(n_actions)
    )
    apps = (
        Appearance(
            match_id=match_id,
            team_id="wyscout:1",
            player_id="wyscout:11",
            is_starter=True,
            minute_in=0,
            minute_out=90,
            position="GK",
        ),
    )
    return MatchData(
        match=match,
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=actions,
    )


def test_match_data_round_trip(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    originals = [_match_data("wyscout:1000"), _match_data("wyscout:1001", n_actions=5)]
    store.write_match_data("wyscout:364/wyscout:181150", originals)

    got = store.read_match_data("wyscout:1001")
    assert got == originals[1]


def test_write_entities_and_read_back(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    players = [Player(player_id="wyscout:11", name="Özil", birth_date=date(1988, 10, 15))]
    path = store.write("players", "wyscout:364", players)
    assert ":" not in path.name and path.exists()
    assert store.read("players") == players


def test_duckdb_views(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    store.write_match_data("p", [_match_data("wyscout:1000"), _match_data("wyscout:1001", 5)])
    con = store.connect()
    assert con.execute("select count(*) from matches").fetchone() == (2,)
    assert con.execute("select count(*) from actions").fetchone() == (8,)


def test_tenants_are_isolated(tmp_path: Path) -> None:
    CanonicalParquetStore(tmp_path, tenant_id="club_a").write_match_data(
        "p", [_match_data("wyscout:1000")]
    )
    other = CanonicalParquetStore(tmp_path, tenant_id="club_b")
    assert other.read("matches") == []
    with pytest.raises(StorageError, match="bulunamadı"):
        other.read_match_data("wyscout:1000")


@pytest.mark.parametrize("bad", ["", "../x", "a/b", "a:b"])
def test_invalid_tenant_rejected(tmp_path: Path, bad: str) -> None:
    with pytest.raises(StorageError, match="kiracı"):
        CanonicalParquetStore(tmp_path, tenant_id=bad)


def test_unknown_table_rejected(tmp_path: Path) -> None:
    with pytest.raises(StorageError, match="tablo"):
        CanonicalParquetStore(tmp_path, tenant_id="public").read("nope")


def test_read_all_match_data_groups_by_match(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    originals = [_match_data("wyscout:1000"), _match_data("wyscout:1001", n_actions=5)]
    store.write_match_data("p", originals)
    got = store.read_all_match_data()
    assert sorted(got, key=lambda m: m.match.match_id) == originals
    assert store.read_all_match_data(competition_id="wyscout:999") == []


def test_read_all_match_data_before_cutoff_excludes_later_and_undated(tmp_path: Path) -> None:
    """Backtest kesmesi veri katmanında: başlama saati kesmeden önce olmayan maç okunmaz."""
    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    early = _match_data("wyscout:1000")
    late = _match_data("wyscout:1001")
    late = late.model_copy(
        update={
            "match": late.match.model_copy(update={"kickoff": datetime(2018, 1, 1, tzinfo=UTC)})
        }
    )
    undated = _match_data("wyscout:1002")
    undated = undated.model_copy(
        update={"match": undated.match.model_copy(update={"kickoff": None})}
    )
    store.write_match_data("p", [early, late, undated])
    cutoff = datetime(2018, 1, 1, tzinfo=UTC)
    got = store.read_all_match_data(before=cutoff)
    assert [m.match.match_id for m in got] == ["wyscout:1000"]
    assert len(store.read_all_match_data()) == 3


def test_transfers_and_market_values_round_trip(tmp_path: Path) -> None:
    from nf_core import MarketValue, Transfer

    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    transfers = [
        Transfer(
            player_id="wyscout:1",
            from_team_id=None,
            to_team_id="wyscout:2",
            date=date(2018, 1, 31),
            source="transfermarkt",
            fee_eur=7.5e7,
        ),
    ]
    values = [MarketValue(player_id="wyscout:1", date=date(2018, 1, 1), value_eur=5e7)]
    store.write("transfers", "tm", transfers)
    store.write("market_values", "tm", values)
    assert store.read("transfers") == transfers
    assert store.read("market_values") == values


def test_datasets_round_trip(tmp_path: Path) -> None:
    from nf_core import DataLicense, DatasetRecord

    lic = DataLicense(license_id="CC0-1.0", name="CC0", commercial_use=True, redistribution=True)
    rec = DatasetRecord.of(lic, dataset_id="x:p", source="x", competition_id="c1")
    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    store.write("datasets", "p", [rec])
    assert store.read("datasets") == [rec]


def _with_frames(md: MatchData) -> MatchData:
    frames = tuple(
        FreezeFramePlayer(
            match_id=md.match.match_id,
            action_id=a.action_id,
            teammate=teammate,
            actor=teammate,
            keeper=False,
            x=50.0 + a.action_id,
            y=30.0,
            player_id=a.player_id if teammate else None,
        )
        for a in md.actions
        for teammate in (True, False)
    )
    return md.model_copy(
        update={
            "capabilities": md.capabilities | {Capability.FREEZE_FRAMES},
            "freeze_frames": frames,
        }
    )


def test_freeze_frames_round_trip(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path, tenant_id="statsbomb_open")
    originals = [_with_frames(_match_data("sb:1")), _with_frames(_match_data("sb:2", 4))]
    store.write_match_data("p", originals)

    assert store.read_match_data("sb:2") == originals[1]
    got = sorted(store.read_all_match_data(), key=lambda m: m.match.match_id)
    assert got == originals
    assert Capability.FREEZE_FRAMES in got[0].capabilities


def test_match_without_frames_has_no_freeze_frame_capability(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    store.write_match_data("p", [_match_data("wyscout:1000")])
    assert Capability.FREEZE_FRAMES not in store.read_match_data("wyscout:1000").capabilities


def _with_tracking(md: MatchData) -> MatchData:
    from nf_core import TrackingPoint

    pid = md.appearances[0].player_id
    team = md.appearances[0].team_id
    points = tuple(
        TrackingPoint(
            match_id=md.match.match_id,
            frame=f,
            period_id=1,
            time_seconds=f / 10,
            player_id=player,
            team_id=team if player else None,
            x=50.0,
            y=30.0,
            detected=True,
            possession_team_id=team,
        )
        for f in (10, 20)
        for player in (pid, None)
    )
    return md.model_copy(
        update={"capabilities": md.capabilities | {Capability.TRACKING}, "tracking": points}
    )


def test_tracking_round_trip_and_opt_in_bulk_read(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path, tenant_id="skillcorner_open")
    original = _with_tracking(_match_data("sc:1"))
    store.write_match_data("p", [original])

    assert store.read_match_data("sc:1") == original
    assert Capability.TRACKING in store.read_match_data("sc:1").capabilities
    (bulk,) = store.read_all_match_data()
    assert bulk.tracking == () and Capability.TRACKING not in bulk.capabilities
    (full,) = store.read_all_match_data(with_tracking=True)
    assert full == original
    no_track = store.read_match_data("sc:1", with_tracking=False)
    assert no_track.tracking == ()


def test_bulk_read_of_one_competition_ignores_other_competitions_rows(tmp_path: Path) -> None:
    store = CanonicalParquetStore(tmp_path, tenant_id="public")
    a, b = _match_data("w:1"), _match_data("w:2", 4)
    b = b.model_copy(update={"match": b.match.model_copy(update={"competition_id": "other"})})
    store.write_match_data("p1", [a])
    store.write_match_data("p2", [b])
    (got,) = store.read_all_match_data(a.match.competition_id)
    assert got == a
    assert {m.match.match_id for m in store.read_all_match_data()} == {"w:1", "w:2"}
