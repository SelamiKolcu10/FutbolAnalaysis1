"""netfootball çekirdeği: kanonik model, sözleşmeler, registry. G/Ç yapmaz."""

__version__ = "0.1.0"

from nf_core.capabilities import Capability, missing_capabilities
from nf_core.match_clock import expanded_minutes
from nf_core.models import (
    PITCH_LENGTH,
    PITCH_WIDTH,
    Action,
    ActionResult,
    ActionType,
    Appearance,
    BodyPart,
    CanonicalModel,
    Competition,
    DataLicense,
    DatasetRecord,
    FreezeFramePlayer,
    LicenseSummary,
    MarketValue,
    Match,
    MatchData,
    Phase,
    Player,
    Season,
    Team,
    TrackingPoint,
    Transfer,
    combine_licenses,
)
from nf_core.pitch import DEFAULT_GRID, PitchGrid
from nf_core.provenance import Provenance
from nf_core.registry import Registry, RegistryEntry, RegistryError

__all__ = [
    "expanded_minutes",
    "PITCH_LENGTH",
    "PITCH_WIDTH",
    "DEFAULT_GRID",
    "Action",
    "ActionResult",
    "ActionType",
    "Appearance",
    "BodyPart",
    "CanonicalModel",
    "Capability",
    "Competition",
    "DataLicense",
    "DatasetRecord",
    "FreezeFramePlayer",
    "TrackingPoint",
    "LicenseSummary",
    "MarketValue",
    "Match",
    "MatchData",
    "Phase",
    "PitchGrid",
    "Player",
    "Provenance",
    "Registry",
    "RegistryEntry",
    "RegistryError",
    "Season",
    "Team",
    "Transfer",
    "__version__",
    "combine_licenses",
    "missing_capabilities",
]
