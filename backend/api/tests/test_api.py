"""API sözleşmesi: /v1 uçları, erişim anahtarı → kiracı, hata biçimleri (depo: geçici Parquet)."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from nf_api.app import create_app
from nf_services import SessionOut
from nf_storage.results import ResultParquetStore

SESSIONS = {
    "nf_test_a": SessionOut(tenant_id="club_a", label="A analist"),
    "nf_test_b": SessionOut(tenant_id="club_b", label="B scout"),
}


def authenticate(raw: str | None) -> SessionOut | None:
    return SESSIONS.get(raw or "")


BASE = {
    "position": "MD",
    "minutes": 900.0,
    "actions_per90": 50.0,
    "zone_share": [0.5, 0.5],
    "hub": 0.1,
    "authority": 0.1,
    "betweenness": 0.0,
    "clustering": 0.2,
    "top_links": [],
    "triangles": [],
    "press_out_per90": 1.0,
    "press_in_per90": 1.0,
    "xt_per90": 0.1,
    "xt_net_per90": 0.05,
    "data_version": "matches:1:abc",
    "algorithm_version": "1.0.0",
    "provenance_key": "k",
}


def _row(player: str, team: str, group: str, pagerank: float) -> dict[str, Any]:
    return BASE | {
        "player_id": player,
        "team_id": team,
        "phase_group": group,
        "pagerank": pagerank,
        "player_name": player.upper(),
    }


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    ResultParquetStore(tmp_path, tenant_id="club_a").write(
        "role_profiles",
        [
            _row("wyscout:1", "wyscout:10", "in_possession", 0.2),
            _row("wyscout:2", "wyscout:10", "in_possession", 0.4),
            _row("wyscout:1", "wyscout:10", "out_of_possession", 0.3),
        ],
    )
    ResultParquetStore(tmp_path, tenant_id="club_b").write(
        "role_profiles", [_row("wyscout:9", "wyscout:90", "in_possession", 0.1)]
    )
    app = create_app(
        lambda tenant: ResultParquetStore(tmp_path, tenant_id=tenant),
        authenticate,
        ping=lambda: True,
    )
    return TestClient(app)


A = {"Authorization": "Bearer nf_test_a"}
B = {"Authorization": "Bearer nf_test_b"}


def test_health(client: TestClient) -> None:
    assert client.get("/v1/health").json() == {"status": "ok"}
    assert client.get("/v1/health", params={"deep": True}).json() == {"status": "ok", "store": "ok"}


def test_team_profiles(client: TestClient) -> None:
    r = client.get("/v1/teams/wyscout:10/profiles", headers=A)
    assert r.status_code == 200
    body = r.json()
    assert [p["player_id"] for p in body] == ["wyscout:2", "wyscout:1", "wyscout:1"]
    r = client.get(
        "/v1/teams/wyscout:10/profiles", headers=A, params={"phase_group": "out_of_possession"}
    )
    assert [p["phase_group"] for p in r.json()] == ["out_of_possession"]
    assert r.json()[0]["player_name"] == "WYSCOUT:1"


def test_player_profiles_and_404(client: TestClient) -> None:
    r = client.get("/v1/players/wyscout:1/profiles", headers=A)
    assert [p["phase_group"] for p in r.json()] == ["in_possession", "out_of_possession"]
    r = client.get("/v1/players/wyscout:404/profiles", headers=A)
    assert r.status_code == 404 and "wyscout:404" in r.json()["detail"]


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer nf_yanlis"},
        {"Authorization": "Basic nf_test_a"},  # yalnızca Bearer
        {"X-Tenant-Id": "club_a"},  # eski başlık artık kimlik değildir
    ],
)
def test_data_endpoints_require_key(client: TestClient, headers: dict[str, str]) -> None:
    for path in ("/v1/teams", "/v1/players/wyscout:1/profiles", "/v1/me"):
        r = client.get(path, headers=headers)
        assert r.status_code == 401, path
        assert r.headers["www-authenticate"] == "Bearer"
        assert "anahtar" in r.json()["detail"]


def test_tenant_comes_from_key_only(client: TestClient) -> None:
    # club_b'nin anahtarı, club_a başlığı gönderse bile club_a'nın oyuncusunu göremez
    other = client.get("/v1/players/wyscout:1/profiles", headers=B | {"X-Tenant-Id": "club_a"})
    assert other.status_code == 404
    assert client.get("/v1/players/wyscout:9/profiles", headers=B).status_code == 200


def test_me_returns_session(client: TestClient) -> None:
    assert client.get("/v1/me", headers=A).json() == {"tenant_id": "club_a", "label": "A analist"}


def test_invalid_phase_group(client: TestClient) -> None:
    r = client.get("/v1/teams/wyscout:10/profiles", headers=A, params={"phase_group": "x"})
    assert r.status_code == 422


def test_openapi_is_typed(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    assert {"RoleProfileOut", "TeamOut", "MetaOut"} <= set(schema["components"]["schemas"])
    assert {"/v1/teams", "/v1/meta", "/v1/teams/{team_id}/profiles"} <= set(schema["paths"])


def test_teams_list_is_tenant_scoped(client: TestClient, tmp_path: Path) -> None:
    ResultParquetStore(tmp_path, tenant_id="club_a").write(
        "teams",
        [
            {
                "team_id": "wyscout:10",
                "name": "Ten FC",
                "competition_id": "c",
                "competition_name": "L",
                "season": "s",
                "players": 2,
            }
        ],
    )
    teams = client.get("/v1/teams", headers=A).json()
    assert [t["name"] for t in teams] == ["Ten FC"]
    # Faz 9 öncesi satır: kimlik alanları boş döner
    assert teams[0]["code"] is None and teams[0]["primary_color"] is None
    assert client.get("/v1/teams", headers=B).json() == []


def test_team_impact_and_404(client: TestClient, tmp_path: Path) -> None:
    row = {
        "team_id": "wyscout:10",
        "phase_group": "in_possession",
        "player_id": "wyscout:1",
        "player_name": "Hub",
        "player_short_name": "H.",
        "simulated": {"pass_volume": 0.3},
        "observed": None,
        "baseline": {"pass_volume": 500.0},
        "data_version": "dv",
        "algorithm_version": "1.0.0",
        "provenance_key": "k",
    }
    ResultParquetStore(tmp_path, tenant_id="club_a").write("impacts", [row])
    body = client.get("/v1/teams/wyscout:10/impact", headers=A).json()
    assert body["metrics"] == ["pass_volume"] and body["baseline"] == {"pass_volume": 500.0}
    assert body["players"] == [
        {
            "player_id": "wyscout:1",
            "player_name": "Hub",
            "player_short_name": "H.",
            "simulated": {"pass_volume": 0.3},
            "observed": None,
            "replacement": None,
        }
    ]
    assert body["replacement_algorithm_version"] is None
    assert client.get("/v1/teams/wyscout:99/impact", headers=A).status_code == 404
    # başka kiracı aynı takımı görmez
    assert client.get("/v1/teams/wyscout:10/impact", headers=B).status_code == 404
    # savunma (pres zinciri) satırı yok → 404; yanlış faz grubu → 422
    url = "/v1/teams/wyscout:10/impact?phase_group="
    assert client.get(url + "out_of_possession", headers=A).status_code == 404
    assert client.get(url + "nope", headers=A).status_code == 422


def test_team_impact_includes_replacement(client: TestClient, tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    base = {"team_id": "wyscout:10", "player_id": "wyscout:1"}
    meta = {"data_version": "dv", "algorithm_version": "1.0.0", "provenance_key": "k"}
    store.write(
        "impacts",
        [
            {
                **base,
                **meta,
                "phase_group": "in_possession",
                "player_name": "Hub",
                "player_short_name": None,
                "simulated": {"pass_volume": 0.3},
                "observed": None,
                "baseline": {"pass_volume": 500.0},
            }
        ],
    )
    candidate = {"player_id": "wyscout:2", "player_name": "Yedek", "player_short_name": None}
    store.write(
        "replacements",
        [
            {
                **base,
                **meta,
                "position": "MD",
                "likely": [{**candidate, "position": "MD", "minutes": 600.0}],
                "observed": [{**candidate, "matches": 3}],
                "ambiguous": 1,
            }
        ],
    )
    body = client.get("/v1/teams/wyscout:10/impact", headers=A).json()
    assert body["replacement_algorithm_version"] == "1.0.0"
    assert body["players"][0]["replacement"] == {
        "likely": [{**candidate, "position": "MD", "minutes": 600.0}],
        "observed": [{**candidate, "matches": 3}],
        "ambiguous": 1,
    }


def test_meta_describes_pitch_and_grid(client: TestClient) -> None:
    meta = client.get("/v1/meta").json()  # anahtarsız: kiracıdan bağımsız sabitler
    assert meta["pitch"] == {"length": 105.0, "width": 68.0}
    assert meta["grid"] == {"columns": 6, "rows": 4}
    assert meta["phase_groups"] == ["in_possession", "out_of_possession", "set_piece"]


def test_cors_only_for_configured_origins(tmp_path: Path) -> None:
    app = create_app(
        lambda tenant: ResultParquetStore(tmp_path, tenant_id=tenant),
        authenticate,
        cors_origins=["http://localhost:5173"],
    )
    c = TestClient(app)
    ok = c.get("/v1/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    other = c.get("/v1/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in other.headers
    preflight = c.options(
        "/v1/teams",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert preflight.status_code == 200
    assert "authorization" in preflight.headers["access-control-allow-headers"].lower()


def test_player_similar(client: TestClient, tmp_path: Path) -> None:
    ranking = [
        {
            "rank": 1,
            "player_id": "p2",
            "team_id": "wyscout:20",
            "player_name": "İki",
            "player_short_name": "İ. İki",
            "score": 0.97,
        }
    ]
    ResultParquetStore(tmp_path, tenant_id="club_a").write(
        "similar",
        [
            {
                "player_id": "p1",
                "phase_group": "in_possession",
                "method": "simrank",
                "ranking": ranking,
                "data_version": "dv",
                "algorithm_version": "1.0.0",
                "provenance_key": "k",
            }
        ],
    )
    body = client.get("/v1/players/p1/similar", headers=A).json()
    assert [(s["phase_group"], s["ranking"][0]["player_id"]) for s in body] == [
        ("in_possession", "p2")
    ]
    # uygun olmayan (dakika az / kaleci) ya da başka kiracı: boş liste, 404 değil
    assert client.get("/v1/players/p9/similar", headers=A).json() == []
    assert client.get("/v1/players/p1/similar", headers=B).json() == []


def test_player_similar_other_leagues(client: TestClient, tmp_path: Path) -> None:
    row = {
        "player_id": "p1",
        "competition_id": "wyscout:364",
        "phase_group": "in_possession",
        "method": "simrank",
        "ranking": [
            {
                "rank": 1,
                "player_id": "d1",
                "team_id": "wyscout:2444",
                "player_name": "Dört",
                "player_short_name": None,
                "score": 0.9,
            }
        ],
        "data_version": "dv",
        "algorithm_version": "1.0.0",
        "provenance_key": "k",
    }
    ResultParquetStore(tmp_path, tenant_id="club_a").write("similar_other_leagues", [row])
    body = client.get("/v1/players/p1/similar/other-leagues", headers=A).json()
    assert [(s["competition_id"], s["ranking"][0]["player_id"]) for s in body] == [
        ("wyscout:364", "d1")
    ]
    assert client.get("/v1/players/p1/similar", headers=A).json() == []  # ayrı koleksiyon
    assert client.get("/v1/players/p9/similar/other-leagues", headers=A).json() == []
    other = client.get("/v1/players/p1/similar/other-leagues", headers=B)
    assert other.json() == []


def test_sources_are_tenant_scoped_and_summarised(client: TestClient, tmp_path: Path) -> None:
    from nf_core import DataLicense, DatasetRecord

    lic = DataLicense(
        license_id="CC-BY-4.0",
        name="CC BY",
        commercial_use=True,
        redistribution=True,
        attribution="W",
    )
    ResultParquetStore(tmp_path, tenant_id="club_a").write(
        "sources", [DatasetRecord.of(lic, dataset_id="w:1", source="w").model_dump(mode="json")]
    )
    assert client.get("/v1/sources").status_code == 401
    body = client.get("/v1/sources", headers=A).json()
    assert [d["dataset_id"] for d in body["datasets"]] == ["w:1"]
    assert body["summary"] == {
        "commercial_use": True,
        "redistribution": True,
        "license_ids": ["CC-BY-4.0"],
        "attributions": ["W"],
    }
    assert client.get("/v1/sources", headers=B).json()["datasets"] == []


def test_team_report_and_404(client: TestClient, tmp_path: Path) -> None:
    profile = {
        "player_id": "wyscout:1",
        "team_id": "wyscout:10",
        "phase_group": "in_possession",
        "position": "MD",
        "minutes": 2000.0,
        "actions_per90": 50.0,
        "zone_share": [1.0],
        "pagerank": 0.2,
        "hub": 0.1,
        "authority": 0.1,
        "betweenness": 0.0,
        "clustering": 0.1,
        "top_links": [],
        "triangles": [],
        "press_out_per90": 1.0,
        "press_in_per90": 1.0,
        "xt_per90": 0.1,
        "xt_net_per90": 0.05,
        "player_name": "Hub",
        "player_short_name": "H.",
        "data_version": "dv",
        "algorithm_version": "1.2.0",
        "provenance_key": "k",
    }
    ResultParquetStore(tmp_path, tenant_id="club_a").write("role_profiles", [profile])
    body = client.get("/v1/teams/wyscout:10/report", headers=A).json()
    assert [s["key"] for s in body["sections"]] == [
        "build_up",
        "threat",
        "press",
        "dependency_attack",
        "dependency_defence",
    ]
    assert body["sections"][0]["players"][0]["player_short_name"] == "H."
    assert body["key_link"] is None
    assert client.get("/v1/teams/wyscout:99/report", headers=A).status_code == 404
    assert client.get("/v1/teams/wyscout:10/report", headers=B).status_code == 404


def test_team_matches_and_match_report(client: TestClient, tmp_path: Path) -> None:
    def row(team: str, opp: str, home: bool) -> dict[str, object]:
        return {
            "match_id": "wyscout:5",
            "competition_id": "c",
            "kickoff": "2018-05-13T14:00:00+00:00",
            "team_id": team,
            "team_name": team,
            "opponent_id": opp,
            "opponent_name": opp,
            "home": home,
            "goals_for": 1,
            "goals_against": 0,
            "indicators": [
                {
                    "key": "passes",
                    "value": 500.0,
                    "season_mean": 450.0,
                    "season_sd": 50.0,
                    "z": 1.0,
                    "n_matches": 37,
                }
            ],
            "notable": [],
            "standouts": [],
            "hub_player_id": None,
            "hub_player_name": None,
            "data_version": "dv",
            "algorithm_version": "1.0.0",
            "provenance_key": "k",
        }

    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write(
        "match_reports",
        [row("wyscout:10", "wyscout:11", True), row("wyscout:11", "wyscout:10", False)],
    )
    listing = client.get("/v1/teams/wyscout:10/matches", headers=A).json()
    assert [m["match_id"] for m in listing] == ["wyscout:5"] and listing[0]["home"] is True
    body = client.get("/v1/matches/wyscout:5/report", headers=A).json()
    assert body["home"]["team_id"] == "wyscout:10" and body["away"]["team_id"] == "wyscout:11"
    assert client.get("/v1/matches/wyscout:6/report", headers=A).status_code == 404
    assert client.get("/v1/teams/wyscout:10/matches", headers=B).json() == []
