"""StatsBomb açık veri deposu yerleşimindeki yerel ham dosyaları okur.

Beklenen klasör: `competitions.json`, `matches/<c>/<s>.json`, `events/<m>.json`,
`lineups/<m>.json`, isteğe bağlı `three-sixty/<m>.json`.
"""

import json
from pathlib import Path
from typing import Any

RawRecord = dict[str, Any]


class StatsBombOpenData:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def _load(self, rel: str) -> Any:
        with (self.root / rel).open(encoding="utf-8") as f:
            return json.load(f)

    def matches(self, competition_id: int, season_id: int) -> list[RawRecord]:
        return list(self._load(f"matches/{competition_id}/{season_id}.json"))

    def events(self, match_id: int) -> list[RawRecord]:
        return list(self._load(f"events/{match_id}.json"))

    def lineups(self, match_id: int) -> list[RawRecord]:
        return list(self._load(f"lineups/{match_id}.json"))

    def frames(self, match_id: int) -> list[RawRecord]:
        """360 kareleri; maçta 360 yoksa boş liste."""
        path = self.root / "three-sixty" / f"{match_id}.json"
        return list(self._load(f"three-sixty/{match_id}.json")) if path.exists() else []
