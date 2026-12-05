"""SimilarityService: `similar` koleksiyonundaki oyuncunun faz grubu başına benzer oyuncuları."""

from pathlib import Path

from nf_services import SimilarityService
from nf_storage.results import ResultParquetStore


def _row(player: str, phase: str, similar: list[str]) -> dict[str, object]:
    return {
        "player_id": player,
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
