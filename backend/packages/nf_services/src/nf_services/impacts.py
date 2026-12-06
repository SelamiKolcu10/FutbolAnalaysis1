"""Senaryo ("giderse ne olur?"): sonuç katmanındaki `impacts` koleksiyonunu
(`nf_pipelines.build_profiles`) takım görünümü olarak sunar.

Simüle etki yapısal bağımlılıktır (oyuncu sezon pas ağından çıkarılınca metriğin göreli düşüşü);
gözlenen etki oyuncunun gerçekten yok olduğu maçlardan, maç sayısıyla birlikte okunmalıdır
(Faz 3: ikisi arasında Spearman ≈ +0.16). İkisi tek skora indirgenmez.

Faz grupları: `in_possession` = pas ağı (Faz 3), `out_of_possession` = pres zinciri hacmi (savunma
vazgeçilmezliği, Faz 6g; Spearman ≈ +0,15). `network` hangi ağın kullanıldığını söyler.

Her oyuncuya `replacements` koleksiyonundan (replacement motoru) "yerine kim oynar?" eklenir:
kurala göre olası yedek ve gözlenen gerçek yedek. Satır yoksa `None`.
"""

from typing import Any

from pydantic import BaseModel

from nf_engines import PhaseGroup
from nf_engines.irreplaceability import TEAM_METRICS, PlayerImpact
from nf_storage.protocols import ResultStore

COLLECTION = "impacts"
REPLACEMENTS = "replacements"


class NamedPlayer(BaseModel):
    player_id: str
    player_name: str
    player_short_name: str | None = None


class ReplacementCandidateOut(NamedPlayer):
    position: str | None
    minutes: float  # takımdaki sezon dakikası


class ObservedReplacementOut(NamedPlayer):
    matches: int  # oyuncu yokken ilk 11'e girdiği maç


class ReplacementOut(BaseModel):
    likely: list[ReplacementCandidateOut]  # kural sırası: aynı mevki, sonra dakika
    observed: list[ObservedReplacementOut]  # çok maçtan aza
    ambiguous: int  # yedeği belirlenemeyen yokluk maçı


class PlayerImpactOut(PlayerImpact):
    player_name: str
    player_short_name: str | None = None
    replacement: ReplacementOut | None = None


class TeamImpactOut(BaseModel):
    team_id: str
    phase_group: PhaseGroup
    network: str = "pass_network"  # pass_network | defensive_chain
    metrics: list[str]  # motorun TEAM_METRICS sırası
    baseline: dict[str, float]  # takımın sezon ağında metrik değerleri
    players: list[PlayerImpactOut]  # düzenli oyuncular, ada göre (sıralama istemcide, metriğe göre)
    data_version: str
    algorithm_version: str
    replacement_algorithm_version: str | None = None  # yedek satırı yoksa None


class ImpactService:
    def __init__(self, store: ResultStore) -> None:
        self.store = store

    def team_impact(
        self, team_id: str, phase_group: PhaseGroup = PhaseGroup.IN_POSSESSION
    ) -> TeamImpactOut | None:
        rows = self.store.read(COLLECTION, {"team_id": team_id, "phase_group": phase_group.value})
        if not rows:
            return None
        first = rows[0]
        baseline: dict[str, float] = _present(first["baseline"])
        replacements = {
            r["player_id"]: r for r in self.store.read(REPLACEMENTS, {"team_id": team_id})
        }
        players = sorted(
            (
                PlayerImpactOut.model_validate(
                    {
                        **_player_fields(r),
                        "replacement": _replacement_fields(replacements.get(r["player_id"])),
                    }
                )
                for r in rows
            ),
            key=lambda p: (p.player_name, p.player_id),
        )
        return TeamImpactOut(
            team_id=team_id,
            phase_group=phase_group,
            network=first.get("network") or "pass_network",
            metrics=[m for m in TEAM_METRICS if m in baseline],
            baseline=baseline,
            players=players,
            data_version=first["data_version"],
            algorithm_version=first["algorithm_version"],
            replacement_algorithm_version=next(
                (r["algorithm_version"] for r in replacements.values()), None
            ),
        )


def _present(values: dict[str, Any] | None) -> dict[str, Any]:
    """Parquet, faz grupları arasında farklı metrik kümelerini ortak yapıya birleştirir; olmayan
    metrik None gelir ve atılır."""
    return {k: v for k, v in (values or {}).items() if v is not None}


def _player_fields(row: dict[str, Any]) -> dict[str, Any]:
    keys = ("player_id", "player_name", "player_short_name")
    fields = {k: row.get(k) for k in keys}
    fields["simulated"] = _present(row.get("simulated"))
    observed = row.get("observed")
    fields["observed"] = (
        None if observed is None else {**observed, "effect": _present(observed.get("effect"))}
    )
    return fields


def _replacement_fields(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {k: row.get(k) for k in ("likely", "observed", "ambiguous")}
