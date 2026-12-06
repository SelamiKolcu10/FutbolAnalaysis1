"""Bir adaptörün tek maç için ürettiği kanonik paket."""

from typing import Self

from pydantic import model_validator

from nf_core.capabilities import Capability
from nf_core.models.action import Action
from nf_core.models.base import CanonicalModel
from nf_core.models.entities import Match
from nf_core.models.freeze_frame import FreezeFramePlayer
from nf_core.models.lineup import Appearance
from nf_core.models.tracking import TrackingPoint


class MatchData(CanonicalModel):
    match: Match
    capabilities: frozenset[Capability]
    appearances: tuple[Appearance, ...] = ()
    actions: tuple[Action, ...] = ()
    freeze_frames: tuple[FreezeFramePlayer, ...] = ()
    tracking: tuple[TrackingPoint, ...] = ()

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.actions and Capability.EVENTS not in self.capabilities:
            raise ValueError("aksiyon var ama 'events' yeteneği beyan edilmemiş")
        if self.appearances and Capability.LINEUPS not in self.capabilities:
            raise ValueError("kadro var ama 'lineups' yeteneği beyan edilmemiş")
        if self.freeze_frames and Capability.FREEZE_FRAMES not in self.capabilities:
            raise ValueError("donmuş kare var ama 'freeze_frames' yeteneği beyan edilmemiş")
        if self.tracking and Capability.TRACKING not in self.capabilities:
            raise ValueError("takip verisi var ama 'tracking' yeteneği beyan edilmemiş")

        # (match_id, team_id) çiftleri: aksiyonlar ve kadro aynı kurallara tabi
        keys = [(a.match_id, a.team_id) for a in self.actions]
        keys += [(p.match_id, p.team_id) for p in self.appearances]
        keys += [(t.match_id, t.team_id) for t in self.tracking if t.team_id is not None]
        if any(t.match_id != self.match.match_id for t in self.tracking if t.team_id is None):
            raise ValueError("tüm kayıtlar aynı maça ait olmalı")
        if any(m != self.match.match_id for m, _ in keys):
            raise ValueError("tüm kayıtlar aynı maça ait olmalı")

        teams = {self.match.home_team_id, self.match.away_team_id}
        if any(t not in teams for _, t in keys):
            raise ValueError("kayıttaki takım bu maçta oynamıyor")

        ids = [a.action_id for a in self.actions]
        if any(b <= a for a, b in zip(ids, ids[1:], strict=False)):
            raise ValueError("action_id'ler kesin artan sırada olmalı")

        if any(f.match_id != self.match.match_id for f in self.freeze_frames):
            raise ValueError("tüm kayıtlar aynı maça ait olmalı")
        known = set(ids)
        if any(f.action_id not in known for f in self.freeze_frames):
            raise ValueError("donmuş kare var olmayan bir aksiyona bağlı")

        identified = [(f.action_id, f.player_id) for f in self.freeze_frames if f.player_id]
        if len(identified) != len(set(identified)):
            raise ValueError("bir oyuncu aynı karede iki kez yer alamaz")
        if self.appearances:
            lineup = {p.player_id for p in self.appearances}
            if any(pid not in lineup for _, pid in identified):
                raise ValueError("karedeki oyuncu kimliği maç kadrosunda yok")
        if self.tracking and self.appearances:
            lineup = {p.player_id for p in self.appearances}
            tracked = {t.player_id for t in self.tracking if t.player_id is not None}
            if tracked - lineup:
                raise ValueError("takip verisindeki oyuncu maç kadrosunda yok")
        return self
