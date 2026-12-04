"""Saha bölgeleri (grid). Bölgeler takımlar arası ortak dildir: farklı takımlardaki oyuncuları
aynı grafta karşılaştırmayı sağlar. Kanonik yönde (soldan sağa hücum) sütun 0 kendi kalesidir.
"""

from pydantic import Field

from nf_core.models.action import PITCH_LENGTH, PITCH_WIDTH
from nf_core.models.base import CanonicalModel


class PitchGrid(CanonicalModel):
    columns: int = Field(default=6, gt=0)  # boyuna (x) bölme
    rows: int = Field(default=4, gt=0)  # enine (y) bölme

    def cell(self, x: float, y: float) -> tuple[int, int]:
        """(sütun, satır); saha dışına taşan koordinatlar kenar hücreye sıkıştırılır."""
        col = min(int(x / (PITCH_LENGTH / self.columns)), self.columns - 1)
        row = min(int(y / (PITCH_WIDTH / self.rows)), self.rows - 1)
        return max(col, 0), max(row, 0)

    def zone_of(self, x: float, y: float) -> str:
        col, row = self.cell(x, y)
        return f"z{col}_{row}"

    def zones(self) -> list[str]:
        return [f"z{c}_{r}" for c in range(self.columns) for r in range(self.rows)]

    def center(self, zone: str) -> tuple[float, float]:
        col, row = (int(v) for v in zone[1:].split("_"))
        return (
            (col + 0.5) * PITCH_LENGTH / self.columns,
            (row + 0.5) * PITCH_WIDTH / self.rows,
        )


DEFAULT_GRID = PitchGrid()
