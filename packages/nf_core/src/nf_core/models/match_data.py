"""Bir adaptörün tek maç için ürettiği kanonik paket."""

from typing import Self

from pydantic import model_validator

from nf_core.capabilities import Capability
from nf_core.models.action import Action
from nf_core.models.base import CanonicalModel
from nf_core.models.entities import Match
from nf_core.models.lineup import Appearance


class MatchData(CanonicalModel):
    match: Match
    capabilities: frozenset[Capability]
    appearances: tuple[Appearance, ...] = ()
    actions: tuple[Action, ...] = ()

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.actions and Capability.EVENTS not in self.capabilities:
            raise ValueError("aksiyon var ama 'events' yeteneği beyan edilmemiş")
        if self.appearances and Capability.LINEUPS not in self.capabilities:
            raise ValueError("kadro var ama 'lineups' yeteneği beyan edilmemiş")

        match_id = self.match.match_id
        records = (*self.actions, *self.appearances)
        if any(r.match_id != match_id for r in records):
            raise ValueError("tüm kayıtlar aynı maça ait olmalı")

        teams = {self.match.home_team_id, self.match.away_team_id}
        if any(r.team_id not in teams for r in records):
            raise ValueError("kayıttaki takım bu maçta oynamıyor")

        ids = [a.action_id for a in self.actions]
        if any(b <= a for a, b in zip(ids, ids[1:], strict=False)):
            raise ValueError("action_id'ler kesin artan sırada olmalı")
        return self
