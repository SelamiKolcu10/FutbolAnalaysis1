"""Yerel SkillCorner Open Data okuyucu (indirme `download` modülünde). G/Ç yalnızca burada."""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

RawRecord = dict[str, Any]


class SkillCornerOpenData:
    def __init__(self, root: Path) -> None:
        self.root = root

    def matches(self) -> list[RawRecord]:
        data: list[RawRecord] = json.loads((self.root / "matches.json").read_text(encoding="utf-8"))
        return data

    def _base(self, match_id: int) -> Path:
        return self.root / "matches" / str(match_id) / str(match_id)

    def meta(self, match_id: int) -> RawRecord:
        path = Path(f"{self._base(match_id)}_match.json")
        data: RawRecord = json.loads(path.read_text(encoding="utf-8"))
        return data

    def tracking(self, match_id: int) -> Iterator[RawRecord]:
        """Kareler, dosya sırasıyla; satır satır okunur (dosya ~90 MB, belleğe alınmaz)."""
        path = Path(f"{self._base(match_id)}_tracking_extrapolated.jsonl")
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)
