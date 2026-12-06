"""Motorların ortak parçaları: kayıt defteri, faz grupları, oyuncu dakika/mevki/takım özetleri."""

import hashlib
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from enum import StrEnum
from functools import cached_property
from typing import Any

from nf_core import PITCH_WIDTH, MatchData, Phase, Registry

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
    return data_version_of_ids(md.match.match_id for md in matches)


def data_version_of_ids(match_ids: Iterable[str]) -> str:
    """`data_version_of` ile aynı kimlik, yalnız maç kimliklerinden (özet yolları için)."""
    ids = sorted(match_ids)
    digest = hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest()[:12]
    return f"matches:{len(ids)}:{digest}"


def eligible_players(
    minutes: Mapping[str, float],
    position: Mapping[str, str | None],
    min_minutes: float,
    *,
    exclude_goalkeepers: bool = False,
) -> list[str]:
    """Uygun oyuncular: dakika > 0 ve ≥ eşik, istenirse kaleci hariç (sıralı)."""
    return sorted(
        pid
        for pid, m in minutes.items()
        if m > 0 and m >= min_minutes and not (exclude_goalkeepers and position.get(pid) == "GK")
    )


def team_matches(matches: Sequence[MatchData], team_id: str) -> list[MatchData]:
    return [md for md in matches if team_id in (md.match.home_team_id, md.match.away_team_id)]


class PositionLevel(StrEnum):
    """Mevki ayrıntısı. `coarse`: GK/DF/MD/FW. `fine`: alan oyuncuları merkez (-C) / kenar (-W)."""

    COARSE = "coarse"
    FINE = "fine"


# Kenar eşiği (m), kaba mevki başına: aksiyonların ortalama |y − saha ortası|. Gerçek veride
# (İngiltere/Almanya/İspanya 2017/18, ≥ 900 dk; docs/plans/2026-12-06-faz4b-ince-mevki.md):
# DF iki tepeli (stoper ~13, bek ~25), çukur 20–22. MD ve FW tek tepeli; eşik bilinen oyuncularla
# seçildi (MD: Kanté 12.9, De Bruyne 18.2 merkez · Zaha 19.2, Mahrez 19.4 kenar; FW: Kane 14.0,
# Firmino 16.7 merkez · Mané 17.8, Salah 18.3, Sterling 19.8 kenar). MD/FW sınırı gürültülü.
WIDE_THRESHOLD_M: dict[str, float] = {"DF": 20.0, "MD": 18.5, "FW": 17.5}


class PlayerSummary:
    """Maç kümesi üzerinden oyuncu başına dakika, en sık mevki, ince mevki (tembel) ve en çok dakika
    aldığı takım."""

    def __init__(self, matches: Sequence[MatchData], team_id: str | None = None) -> None:
        self._matches = matches
        self._team_id = team_id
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

    @cached_property
    def fine_position(self) -> dict[str, str | None]:
        """Kaba mevki + yanal konum. Kanonik yönde saha y = PITCH_WIDTH/2 etrafında simetrik
        sayılır; kaleci ve aksiyonu olmayan oyuncu kaba mevkide kalır."""
        mid = PITCH_WIDTH / 2
        total: dict[str, float] = {}
        count: dict[str, int] = {}
        for md in self._matches:
            for a in md.actions:
                if a.player_id is None or (
                    self._team_id is not None and a.team_id != self._team_id
                ):
                    continue
                total[a.player_id] = total.get(a.player_id, 0.0) + abs(a.start_y - mid)
                count[a.player_id] = count.get(a.player_id, 0) + 1
        out: dict[str, str | None] = {}
        for pid, pos in self.position.items():
            if pos not in WIDE_THRESHOLD_M or pid not in count:
                out[pid] = pos  # kaleci, bilinmeyen mevki veya aksiyonsuz oyuncu
            else:
                wide = total[pid] / count[pid] >= WIDE_THRESHOLD_M[pos]
                out[pid] = f"{pos}-{'W' if wide else 'C'}"
        return out

    def positions(self, level: PositionLevel | str) -> dict[str, str | None]:
        """İstenen ayrıntıdaki mevki sözlüğü."""
        level = PositionLevel(level)
        return self.fine_position if level is PositionLevel.FINE else self.position

    def eligible(self, min_minutes: float, *, exclude_goalkeepers: bool = False) -> list[str]:
        return eligible_players(
            self.minutes, self.position, min_minutes, exclude_goalkeepers=exclude_goalkeepers
        )


def per90(value: float, minutes: float) -> float:
    return value / minutes * 90.0 if minutes > 0 else 0.0
