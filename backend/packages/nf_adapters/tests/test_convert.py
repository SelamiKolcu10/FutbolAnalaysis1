from datetime import UTC, date, datetime
from typing import Any

import pytest

from nf_adapters.wyscout.convert import (
    convert_match,
    decode_text,
    to_actions,
    to_appearances,
    to_competition,
    to_match,
    to_player,
    to_season,
    to_team,
)
from nf_adapters.wyscout.ids import wyscout_id
from nf_core import ActionType, Capability, MatchData


def test_ids_are_provider_prefixed() -> None:
    assert wyscout_id(364) == "wyscout:364"


def test_decode_double_escaped_unicode() -> None:
    assert decode_text("Mesut \\u00d6zil") == "Mesut Özil"
    assert decode_text("Harun Tekin") == "Harun Tekin"


def test_to_competition_team_player() -> None:
    comp = to_competition(
        {"name": "English first division", "wyId": 364, "area": {"name": "England"}}
    )
    assert comp.competition_id == "wyscout:364" and comp.country == "England"
    assert comp.external_ids == {"wyscout": "364"}

    team = to_team({"name": "Arsenal", "wyId": 1609, "officialName": "Arsenal FC"})
    assert (team.team_id, team.name) == ("wyscout:1609", "Arsenal")

    player = to_player(
        {
            "wyId": 7,
            "firstName": "Mesut",
            "lastName": "\\u00d6zil",
            "shortName": "M. \\u00d6zil",
            "birthDate": "1988-10-15",
        }
    )
    assert player.name == "Mesut Özil"
    assert player.short_name == "M. Özil"  # görüntü adı (saha etiketi); tam ad eşleştirme için
    assert player.birth_date == date(1988, 10, 15)


def test_player_without_names_falls_back_to_short_name() -> None:
    player = to_player({"wyId": 8, "firstName": "", "lastName": "", "shortName": "Ze"})
    assert player.name == "Ze"
    assert to_player({"wyId": 9, "firstName": "A", "lastName": "B"}).short_name is None


def test_season_name_from_match_dates() -> None:
    kickoffs = [datetime(2017, 8, 11, tzinfo=UTC), datetime(2018, 5, 13, tzinfo=UTC)]
    season = to_season(181150, 364, kickoffs)
    assert season.season_id == "wyscout:181150"
    assert season.competition_id == "wyscout:364"
    assert season.name == "2017/2018"
    assert to_season(1, 2, [datetime(2018, 6, 14, tzinfo=UTC)]).name == "2018"


def test_to_match(raw_match: dict[str, Any]) -> None:
    m = to_match(raw_match)
    assert m.match_id == "wyscout:1000"
    assert (m.home_team_id, m.away_team_id) == ("wyscout:1", "wyscout:2")
    assert (m.home_score, m.away_score) == (1, 0)
    assert m.kickoff == datetime(2017, 8, 11, 18, 45, tzinfo=UTC)


def test_appearances_minutes(raw_match: dict[str, Any], raw_events: list[Any]) -> None:
    apps = {a.player_id: a for a in to_appearances(raw_match, raw_events, roles={11: "GK"})}
    span = {pid: (a.minute_in, a.minute_out) for pid, a in apps.items()}
    assert span == {
        "wyscout:11": (0, 91),
        "wyscout:12": (0, 61),  # 60. dk değişiklik + 1. yarı 1 dk uzatma
        "wyscout:13": (0, 91),
        "wyscout:14": (61, 91),
        "wyscout:21": (0, 91),
        "wyscout:22": (0, 81),  # 80. dk kırmızı kart (+1 uzatma)
    }
    assert apps["wyscout:11"].position == "GK"
    assert apps["wyscout:14"].is_starter is False
    assert apps["wyscout:22"].team_id == "wyscout:2"


def test_appearances_without_substitutions_field(raw_match: dict[str, Any]) -> None:
    raw_match["teamsData"]["1"]["formation"].pop("substitutions")
    apps = to_appearances(raw_match, [])
    assert {a.player_id for a in apps} >= {"wyscout:11", "wyscout:12", "wyscout:13"}


def test_actions_are_spadl_on_canonical_pitch(
    raw_match: dict[str, Any], raw_events: list[Any]
) -> None:
    actions = to_actions(raw_events, match_id="wyscout:1000", home_team_id=1)
    types = {a.action_type for a in actions}
    assert ActionType.PASS in types and ActionType.SHOT in types
    first = actions[0]
    assert first.team_id == "wyscout:1" and first.player_id == "wyscout:11"
    assert first.start_x == pytest.approx(52.5)
    assert first.period_id == 1 and first.time_seconds == pytest.approx(2.0)
    assert [a.action_id for a in actions] == list(range(len(actions)))


def test_every_team_attacks_left_to_right(raw_events: list[Any]) -> None:
    """Wyscout konumları aksiyonu yapan takımın bakışından; kanonikte de öyle kalmalı.
    Deplasmanın (10, 50) noktasından pası kendi kalesine yakın: x ≈ 10.5, y ≈ 34."""
    actions = to_actions(raw_events, match_id="wyscout:1000", home_team_id=1)
    away_first = next(a for a in actions if a.team_id == "wyscout:2")
    assert away_first.start_x == pytest.approx(10.5)
    home_shot = next(a for a in actions if a.action_type is ActionType.SHOT)
    assert home_shot.start_x > 52.5


def test_missing_substitution_is_repaired(raw_match: dict[str, Any], raw_events: list[Any]) -> None:
    """Ham veride değişikliği kayıtlı olmayan ama aksiyon yapan oyuncuya kadro kaydı açılır."""
    extra = dict(raw_events[6], id=99, playerId=15, eventSec=600.0)  # 2. yarı 10. dk
    md = convert_match(raw_match, [*raw_events[:7], extra, raw_events[7]])
    app = next(a for a in md.appearances if a.player_id == "wyscout:15")
    assert (app.team_id, app.is_starter) == ("wyscout:1", False)
    assert (app.minute_in, app.minute_out) == (56, 91)  # 1. yarı 46 dk + 10


# --- Adaptör sözleşme testleri: her adaptörün MatchData çıktısı bunları sağlamalı ---


@pytest.fixture
def match_data(raw_match: dict[str, Any], raw_events: list[Any]) -> MatchData:
    return convert_match(raw_match, raw_events)


def test_contract_capabilities(match_data: MatchData) -> None:
    assert match_data.capabilities == frozenset({Capability.EVENTS, Capability.LINEUPS})


def test_contract_has_actions_for_both_teams(match_data: MatchData) -> None:
    assert len(match_data.actions) > 0
    teams = {a.team_id for a in match_data.actions}
    assert teams == {match_data.match.home_team_id, match_data.match.away_team_id}


def test_contract_every_acting_player_has_appearance(match_data: MatchData) -> None:
    on_pitch = {(a.team_id, a.player_id) for a in match_data.appearances}
    acting = {(a.team_id, a.player_id) for a in match_data.actions if a.player_id is not None}
    assert acting <= on_pitch


def test_contract_starters_start_at_zero(match_data: MatchData) -> None:
    assert all(a.minute_in == 0 for a in match_data.appearances if a.is_starter)
