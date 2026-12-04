"""Wyscout açık veri setinin (Pappalardo vd. 2019) yerel ham dosyalarını okur.

Beklenen klasör: `competitions.json`, `teams.json`, `players.json`,
`matches_<Bölge>.json`, `events_<Bölge>.json` (örn. Bölge = England).
"""

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

RawRecord = dict[str, Any]


class WyscoutOpenData:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def _load(self, name: str) -> Any:
        with (self.root / name).open(encoding="utf-8") as f:
            return json.load(f)

    def areas(self) -> list[str]:
        """Maç dosyası bulunan bölgeler (örn. England, Italy, World_Cup)."""
        prefix = "matches_"
        return sorted(p.stem[len(prefix) :] for p in self.root.glob(f"{prefix}*.json"))

    def matches(self, area: str) -> list[RawRecord]:
        return list(self._load(f"matches_{area}.json"))

    def events_by_match(self, area: str) -> dict[int, list[RawRecord]]:
        """Bölgenin tüm olayları, dosya sırası korunarak maç kimliğine göre gruplanmış."""
        grouped: dict[int, list[RawRecord]] = defaultdict(list)
        for event in self._load(f"events_{area}.json"):
            grouped[int(event["matchId"])].append(event)
        return dict(grouped)

    def players(self) -> list[RawRecord]:
        return list(self._load("players.json"))

    def teams(self) -> list[RawRecord]:
        return list(self._load("teams.json"))

    def competitions(self) -> list[RawRecord]:
        return list(self._load("competitions.json"))

    def roles(self) -> dict[int, str]:
        """Oyuncu kimliği → genel rol kodu (GK/DF/MD/FW); rolü olmayanlar atlanır."""
        result: dict[int, str] = {}
        for p in self.players():
            code = (p.get("role") or {}).get("code2")
            if code:
                result[int(p["wyId"])] = str(code)
        return result
