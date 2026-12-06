from datetime import date
from pathlib import Path

from nf_core import Player, Team, Transfer
from nf_pipelines.load_transfermarkt import main
from nf_storage.canonical import CanonicalParquetStore


def test_loads_and_maps_to_canonical_ids(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "players.csv").write_text(
        "player_id,name,date_of_birth\n3366,Virgil van Dijk,1991-07-08 00:00:00\n7,X Y,\n",
        encoding="utf-8",
    )
    (raw / "clubs.csv").write_text(
        "club_id,name\n31,Liverpool Football Club\n180,Southampton FC\n", encoding="utf-8"
    )
    (raw / "transfers.csv").write_text(
        "player_id,transfer_date,from_club_id,to_club_id,transfer_fee,market_value_in_eur\n"
        "3366,2018-01-01,180,31,84650000,40000000\n7,2018-01-01,1,2,,\n",
        encoding="utf-8",
    )
    (raw / "player_valuations.csv").write_text(
        "player_id,date,market_value_in_eur,current_club_id\n3366,2017-12-21,40000000,180\n",
        encoding="utf-8",
    )
    store = CanonicalParquetStore(tmp_path / "canonical", tenant_id="public")
    store.write(
        "players",
        "w",
        [Player(player_id="wyscout:1", name="Virgil van Dijk", birth_date=date(1991, 7, 8))],
    )
    store.write(
        "teams",
        "w",
        [
            Team(team_id="wyscout:1612", name="Liverpool"),
            Team(team_id="wyscout:1619", name="Southampton"),
        ],
    )
    assert main(["--raw", str(raw), "--canonical", str(tmp_path / "canonical")]) == 0
    assert store.read("transfers") == [
        Transfer(
            player_id="wyscout:1",
            from_team_id="wyscout:1619",
            to_team_id="wyscout:1612",
            date=date(2018, 1, 1),
            source="transfermarkt",
            fee_eur=84650000.0,
            market_value_eur=40000000.0,
        )
    ]
    values = store.read("market_values")
    assert len(values) == 1 and values[0].player_id == "wyscout:1"  # type: ignore[attr-defined]
    (dataset,) = store.read("datasets")
    assert dataset.source == "transfermarkt"  # type: ignore[attr-defined]
    assert dataset.commercial_use is False  # type: ignore[attr-defined]
