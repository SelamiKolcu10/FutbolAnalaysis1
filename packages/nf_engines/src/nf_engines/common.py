"""Motorların ortak parçaları: kayıt defteri, faz grupları, oyuncu dakika/mevki/takım özetleri."""

import hashlib
from collections import Counter
from collections.abc import Callable, Sequence
from enum import StrEnum
from typing import Any

from nf_core import MatchData, Phase, Registry

# Motor: (maçlar, istek sözleşmesi) → sonuç sözleşmesi (Pydantic)
EngineFn = Callable[..., Any]
engines: Registry[EngineFn] = Registry[EngineFn]("engine")


class PhaseGroup(StrEnum):
    """Profil blokları. Fazlar aksiyonu yapan takımın bakış açısındandır (nf_enrich.phases)."""

    IN_POSSESSION = "in_possession"  # hücum: kurulum + hücum + hücuma geçiş
    OUT_OF_POSSESSION = "out_of_possession"  # savunma: savunma + savunmaya geçiş
    SET_PIECE = "set_piece"  # duran top ayrı blok


PHASES: dict[PhaseGroup, frozenset[Phase]] = {
    PhaseGroup.IN_POSSESSION: frozenset({Phase.BUILD_UP, Phase.ATTACK, Phase.TRANSITION_TO_ATTACK}),
    PhaseGroup.OUT_OF_POSSESSION: frozenset({Phase.DEFENCE, Phase.TRANSITION_TO_DEFENCE}),
    PhaseGroup.SET_PIECE: frozenset({Phase.SET_PIECE}),
}


def phases_of(group: PhaseGroup) -> frozenset[Phase]:
    return PHASES[group]


def data_version_of(matches: Sequence[MatchData]) -> str:
    """Maç kümesinin kararlı kimliği: sayı + sıralı maç kimliklerinin özeti."""
    ids = sorted(md.match.match_id for md in matches)
    digest = hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest()[:12]
    return f"matches:{len(ids)}:{digest}"


def team_matches(matches: Sequence[MatchData], team_id: str) -> list[MatchData]:
    return [md for md in matches if team_id in (md.match.home_team_id, md.match.away_team_id)]


class PlayerSummary:
    """Maç kümesi üzerinden oyuncu başına dakika, en sık mevki ve en çok dakika aldığı takım."""

    def __init__(self, matches: Sequence[MatchData], team_id: str | None = None) -> None:
        self.minutes: dict[str, float] = {}
        positions: dict[str, Counter[str]] = {}
        team_minutes: dict[str, Counter[str]] = {}
        for md in matches:
            for a in md.appearances:
                if team_id is not None and a.team_id != team_id:
                    continue
                pid = a.player_id
                self.minutes[pid] = self.minutes.get(pid, 0.0) + a.minutes_played
                if a.position:
                    positions.setdefault(pid, Counter())[a.position] += 1
                team_minutes.setdefault(pid, Counter())[a.team_id] += a.minutes_played
        self.position: dict[str, str | None] = {
            pid: (positions[pid].most_common(1)[0][0] if pid in positions else None)
            for pid in self.minutes
        }
        self.team: dict[str, str] = {pid: c.most_common(1)[0][0] for pid, c in team_minutes.items()}

    def eligible(self, min_minutes: float, *, exclude_goalkeepers: bool = False) -> list[str]:
        return sorted(
            pid
            for pid, m in self.minutes.items()
            if m > 0
            and m >= min_minutes
            and not (exclude_goalkeepers and self.position.get(pid) == "GK")
        )


def per90(value: float, minutes: float) -> float:
    return value / minutes * 90.0 if minutes > 0 else 0.0
