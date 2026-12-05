"""build_profiles yardımcıları: takım satırları profil satırlarından türetilir."""

from nf_pipelines.build_profiles import team_rows


def test_team_rows_counts_distinct_players_and_names() -> None:
    profiles = [
        {"team_id": "wyscout:1", "player_id": "p1"},
        {"team_id": "wyscout:1", "player_id": "p1"},  # aynı oyuncu, başka faz grubu
        {"team_id": "wyscout:1", "player_id": "p2"},
        {"team_id": "wyscout:9", "player_id": "p3"},
    ]
    league = {"competition_id": "c", "competition_name": "Lig", "season": "2017/2018"}
    rows = team_rows(profiles, {"wyscout:1": "Arsenal"}, league)
    assert rows == [
        {"team_id": "wyscout:1", "name": "Arsenal", **league, "players": 2},
        # ad bilinmiyorsa kimlik görünür
        {"team_id": "wyscout:9", "name": "wyscout:9", **league, "players": 1},
    ]
