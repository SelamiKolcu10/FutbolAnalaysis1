"""Servis katmanı: kullanım senaryoları. G/Ç yapmaz; depo arayüzü (`nf_storage.results.ResultStore`)
dışarıdan verilir. API (`backend/api`) yalnızca bu paketi çağırır."""

from nf_services.auth import AuthService, IssuedKey, SessionOut, hash_api_key
from nf_services.impacts import (
    ImpactService,
    ObservedReplacementOut,
    PlayerImpactOut,
    ReplacementCandidateOut,
    ReplacementOut,
    TeamImpactOut,
)
from nf_services.matches import MatchReportOut, MatchService, MatchSummaryOut
from nf_services.profiles import ProfileService, RoleProfileOut
from nf_services.report import ReportLink, ReportPlayer, ReportSection, ReportService, TeamReportOut
from nf_services.similar import SimilarityService, SimilarOut, SimilarPlayerOut
from nf_services.sources import SourceService, SourcesOut
from nf_services.teams import MetaOut, TeamOut, TeamService, meta

__all__ = [
    "AuthService",
    "ImpactService",
    "IssuedKey",
    "MatchReportOut",
    "MatchService",
    "MatchSummaryOut",
    "MetaOut",
    "ObservedReplacementOut",
    "PlayerImpactOut",
    "ProfileService",
    "ReplacementCandidateOut",
    "ReplacementOut",
    "ReportLink",
    "ReportPlayer",
    "ReportSection",
    "ReportService",
    "RoleProfileOut",
    "SessionOut",
    "SimilarOut",
    "SimilarPlayerOut",
    "SimilarityService",
    "SourceService",
    "SourcesOut",
    "TeamImpactOut",
    "TeamOut",
    "TeamReportOut",
    "TeamService",
    "hash_api_key",
    "meta",
]
