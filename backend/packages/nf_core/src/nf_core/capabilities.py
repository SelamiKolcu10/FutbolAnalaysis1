"""Veri yetenekleri: bir veri setinin ne içerdiği ve bir modülün neye ihtiyaç duyduğu."""

from collections.abc import Iterable
from enum import StrEnum


class Capability(StrEnum):
    EVENTS = "events"
    LINEUPS = "lineups"
    FREEZE_FRAMES = "freeze_frames"
    TRACKING = "tracking"
    TRANSFERS = "transfers"
    MARKET_VALUES = "market_values"


def missing_capabilities(
    required: Iterable[Capability], available: Iterable[Capability]
) -> frozenset[Capability]:
    """`required` içinde olup `available` içinde olmayan yetenekler."""
    return frozenset(required) - frozenset(available)
