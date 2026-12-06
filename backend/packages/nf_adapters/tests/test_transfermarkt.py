"""Transfermarkt açık veri seti (dcaribou/transfermarkt-datasets) CSV şeması sözleşmesi."""

import gzip
from datetime import date
from pathlib import Path

from nf_adapters.transfermarkt import (
    load_clubs,
    load_players,
    load_transfers,
    load_valuations,
    match_players,
    match_teams,
    remap_transfers,
)
from nf_core import Player, Team

PLAYERS = """player_id,first_name,last_name,name,date_of_birth,position,market_value_in_eur
3366,Virgil,van Dijk,Virgil van Dijk,1991-07-08 00:00:00,Defender,70000000
40433,Alexis,Sánchez,Alexis Sánchez,1988-12-19 00:00:00,Attack,
999,Ali,Veli,Ali Veli,,Midfield,1000
"""
CLUBS = """club_id,club_code,name,domestic_competition_id
31,fc-liverpool,Liverpool Football Club,GB1
180,fc-southampton,Southampton FC,GB1
"""
TRANSFERS = (
    (
        "player_id,transfer_date,transfer_season,from_club_id,to_club_id,from_club_name,"
        "to_club_name,transfer_fee,market_value_in_eur,player_name\n"
        "3366,2018-01-01,17/18,180,31,Southampton,Liverpool,84650000.0,40000000.0,Virgil van Dijk\n"
    )
    + """40433,2018-01-22,17/18,11,985,Arsenal,Man Utd,0.0,,Alexis Sánchez
40433,2011-07-20,11/12,,11,Without Club,Arsenal,,,Alexis Sánchez
"""
)
VALUATIONS = """player_id,date,market_value_in_eur,current_club_id
3366,2017-12-21,40000000,180
40433,2018-01-05,65000000,11
"""


def _write(tmp: Path, name: str, text: str, gz: bool = False) -> Path:
    if gz:
        path = tmp / f"{name}.csv.gz"
        with gzip.open(path, "wt", encoding="utf-8") as f:
            f.write(text)
        return path
    path = tmp / f"{name}.csv"
    path.write_text(text, encoding="utf-8")
    return path


def test_load_players_and_clubs(tmp_path: Path) -> None:
    players = load_players(_write(tmp_path, "players", PLAYERS, gz=True))
    assert players[0] == Player(
        player_id="transfermarkt:3366",
        name="Virgil van Dijk",
        birth_date=date(1991, 7, 8),
        external_ids={"transfermarkt": "3366"},
    )
    assert players[2].birth_date is None
    clubs = load_clubs(_write(tmp_path, "clubs", CLUBS))
    assert clubs[0] == Team(
        team_id="transfermarkt:31",
        name="Liverpool Football Club",
        external_ids={"transfermarkt": "31"},
    )


def test_load_transfers_and_valuations(tmp_path: Path) -> None:
    transfers = load_transfers(_write(tmp_path, "transfers", TRANSFERS))
    vvd = transfers[0]
    assert (vvd.from_team_id, vvd.to_team_id) == ("transfermarkt:180", "transfermarkt:31")
    assert vvd.fee_eur == 84650000.0 and vvd.market_value_eur == 40000000.0
    assert vvd.source == "transfermarkt" and vvd.date == date(2018, 1, 1)
    assert transfers[2].from_team_id is None  # kulüpsüz
    values = load_valuations(_write(tmp_path, "player_valuations", VALUATIONS))
    assert values[1].value_eur == 65e6 and values[1].team_id == "transfermarkt:11"


def test_match_players_by_birth_date_and_name_tokens() -> None:
    wyscout = [
        Player(player_id="wyscout:1", name="Virgil van Dijk", birth_date=date(1991, 7, 8)),
        Player(
            player_id="wyscout:2",
            name="Alexis Alejandro Sánchez Sánchez",
            birth_date=date(1988, 12, 19),
        ),
        Player(player_id="wyscout:3", name="Someone Else", birth_date=date(1988, 12, 19)),
        Player(player_id="wyscout:4", name="Ali Veli", birth_date=None),
    ]
    tm = load_players_from_text()
    mapping = match_players(wyscout, tm)
    assert mapping == {"transfermarkt:3366": "wyscout:1", "transfermarkt:40433": "wyscout:2"}


def test_match_players_ignores_duplicate_canonical_records() -> None:
    """Ligler arası transfer yapan oyuncu her lig yüklemesinde bir kez yazılır (aynı kimlik);
    bu kopyalar belirsizlik sayılmamalı."""
    van_dijk = Player(player_id="wyscout:1", name="Virgil  van Dijk", birth_date=date(1991, 7, 8))
    mapping = match_players([van_dijk, van_dijk.model_copy()], load_players_from_text())
    assert mapping == {"transfermarkt:3366": "wyscout:1"}


def load_players_from_text() -> list[Player]:
    return [
        Player(player_id="transfermarkt:3366", name="Virgil van Dijk", birth_date=date(1991, 7, 8)),
        Player(
            player_id="transfermarkt:40433", name="Alexis Sánchez", birth_date=date(1988, 12, 19)
        ),
        Player(player_id="transfermarkt:999", name="Ali Veli", birth_date=None),
    ]


def test_match_teams_by_normalized_name() -> None:
    wyscout = [
        Team(team_id="wyscout:1612", name="Liverpool"),
        Team(team_id="wyscout:1619", name="Southampton"),
    ]
    tm = [
        Team(team_id="transfermarkt:31", name="Liverpool Football Club"),
        Team(team_id="transfermarkt:180", name="Southampton FC"),
        Team(team_id="transfermarkt:5", name="AC Milan"),
    ]
    assert match_teams(wyscout, tm) == {
        "transfermarkt:31": "wyscout:1612",
        "transfermarkt:180": "wyscout:1619",
    }


def test_remap_transfers_keeps_unmapped_ids(tmp_path: Path) -> None:
    transfers = load_transfers(_write(tmp_path, "transfers", TRANSFERS))
    out = remap_transfers(
        transfers[:1],
        players={"transfermarkt:3366": "wyscout:1"},
        teams={"transfermarkt:31": "wyscout:1612"},
    )
    assert out[0].player_id == "wyscout:1"
    assert (out[0].from_team_id, out[0].to_team_id) == ("transfermarkt:180", "wyscout:1612")


def test_same_club_rows_are_skipped(tmp_path: Path) -> None:
    # Gerçek veride 8 satır: aynı kulübe "transfer" (iç kayıt); kanonik model bunu reddeder.
    text = TRANSFERS + "688605,2019-07-01,19/20,42366,42366,FC Basel Yth.,FC Basel Yth.,,,Tim P\n"
    transfers = load_transfers(_write(tmp_path, "transfers", text))
    assert len(transfers) == 3 and all(t.from_team_id != t.to_team_id for t in transfers)
