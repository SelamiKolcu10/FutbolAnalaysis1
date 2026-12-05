"""Transfermarkt açık veri seti (dcaribou/transfermarkt-datasets, CC0) CSV okuyucuları.

Dosyalar düz veya gzip'li (`.csv.gz`) olabilir. Kimlikler `transfermarkt:<id>` önekini alır
(ADR 0002). Boş hücre → None.
"""

import csv
import gzip
from collections.abc import Iterator
from datetime import date, datetime
from pathlib import Path

from nf_core import MarketValue, Player, Team, Transfer

PROVIDER = "transfermarkt"


def tm_id(value: str) -> str:
    return f"{PROVIDER}:{value}"


def _rows(path: Path) -> Iterator[dict[str, str]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def _date(value: str | None) -> date | None:
    if not value:
        return None
    return datetime.fromisoformat(value.strip()).date()


def _float(value: str | None) -> float | None:
    return float(value) if value not in (None, "") else None


def load_players(path: Path) -> list[Player]:
    return [
        Player(
            player_id=tm_id(r["player_id"]),
            name=r["name"],
            birth_date=_date(r.get("date_of_birth")),
            external_ids={PROVIDER: r["player_id"]},
        )
        for r in _rows(path)
    ]


def load_clubs(path: Path) -> list[Team]:
    return [
        Team(team_id=tm_id(r["club_id"]), name=r["name"], external_ids={PROVIDER: r["club_id"]})
        for r in _rows(path)
    ]


def load_transfers(path: Path) -> list[Transfer]:
    result = []
    for r in _rows(path):
        when = _date(r["transfer_date"])
        if when is None or not r.get("to_club_id") or r.get("from_club_id") == r["to_club_id"]:
            continue  # tarihsiz, hedefsiz veya aynı kulübe iç kayıt
        result.append(
            Transfer(
                player_id=tm_id(r["player_id"]),
                from_team_id=tm_id(r["from_club_id"]) if r.get("from_club_id") else None,
                to_team_id=tm_id(r["to_club_id"]),
                date=when,
                source=PROVIDER,
                fee_eur=_float(r.get("transfer_fee")),
                market_value_eur=_float(r.get("market_value_in_eur")),
            )
        )
    return result


def load_valuations(path: Path) -> list[MarketValue]:
    result = []
    for r in _rows(path):
        when, value = _date(r["date"]), _float(r.get("market_value_in_eur"))
        if when is None or value is None:
            continue
        club = r.get("current_club_id")
        result.append(
            MarketValue(
                player_id=tm_id(r["player_id"]),
                date=when,
                value_eur=value,
                team_id=tm_id(club) if club else None,
            )
        )
    return result
