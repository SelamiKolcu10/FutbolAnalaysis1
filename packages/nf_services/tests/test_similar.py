"""SimilarityService: `similar` koleksiyonundaki oyuncunun faz grubu başına benzer oyuncuları."""

from pathlib import Path

from nf_services import SimilarityService
from nf_storage.results import ResultParquetStore


def _row(player: str, phase: str, similar: list[str], league: str = "c:1") -> dict[str, object]:
    return {
        "player_id": player,
        "competition_id": league,
        "phase_group": phase,
        "method": "simrank",
        "ranking": [
            {
                "rank": i,
                "player_id": s,
                "team_id": "t9",
                "player_name": s.upper(),
                "player_short_name": None,
                "score": 1.0 - i / 100,
            }
            for i, s in enumerate(similar, start=1)
        ],
        "data_version": "dv",
        "algorithm_version": "1.0.0+1.1.0",
        "provenance_key": "k",
    }


def test_player_similar_in_phase_group_order(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write(
        "similar",
        [
            _row("p1", "set_piece", ["p3"]),
            _row("p1", "in_possession", ["p2", "p3"]),
            _row("p2", "in_possession", ["p1"]),
        ],
    )
    found = SimilarityService(store).player_similar("p1")
    assert [s.phase_group for s in found] == ["in_possession", "set_piece"]
    assert [(r.rank, r.player_id, r.player_name) for r in found[0].ranking] == [
        (1, "p2", "P2"),
        (2, "p3", "P3"),
    ]


def test_player_similar_empty_when_not_eligible_or_not_published(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    assert SimilarityService(store).player_similar("p1") == []
    store.write("similar", [_row("p2", "in_possession", ["p1"])])
    assert SimilarityService(store).player_similar("p1") == []


def test_player_similar_keeps_one_entry_per_league(tmp_path: Path) -> None:
    # sezon içinde lig değiştiren oyuncu (ör. Aubameyang) iki lig havuzunda da sıralanır
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write(
        "similar",
        [_row("p1", "in_possession", ["p3"], "c:2"), _row("p1", "in_possession", ["p2"], "c:1")],
    )
    found = SimilarityService(store).player_similar("p1")
    assert [(s.competition_id, s.ranking[0].player_id) for s in found] == [
        ("c:1", "p2"),
        ("c:2", "p3"),
    ]


def test_player_similar_other_leagues_reads_its_own_collection(tmp_path: Path) -> None:
    store = ResultParquetStore(tmp_path, tenant_id="club_a")
    store.write("similar", [_row("p1", "in_possession", ["p2"])])
    service = SimilarityService(store)
    assert service.player_similar_other_leagues("p1") == []  # yayınlanmamış: boş
    store.write(
        "similar_other_leagues",
        [
            _row("p1", "set_piece", ["d9"], "c:1"),
            _row("p1", "in_possession", ["e8"], "c:2"),
            _row("p1", "in_possession", ["d7"], "c:1"),
        ],
    )
    found = service.player_similar_other_leagues("p1")
    assert [(s.phase_group, s.competition_id, s.ranking[0].player_id) for s in found] == [
        ("in_possession", "c:1", "d7"),
        ("in_possession", "c:2", "e8"),
        ("set_piece", "c:1", "d9"),
    ]
    assert service.player_similar("p1")[0].ranking[0].player_id == "p2"  # ayrı koleksiyon
