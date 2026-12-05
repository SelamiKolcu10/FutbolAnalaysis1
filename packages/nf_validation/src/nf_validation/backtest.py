"""Geriye dönük test düzeneği: "bugün" sayılan tarihe göre geçmiş/gelecek ayrımı ve gerçek
olaylar (teknik direktörün yokluktaki gerçek yedeği).

Kesme kuralı: başlama saati kesmeden önce olan maç geçmiştir; saati bilinmeyen maç sızıntı
olmadığı kanıtlanamadığı için geçmişe girmez. Depodaki karşılığı:
`CanonicalParquetStore.read_all_match_data(before=...)`.

Gerçek yedek tanımı ürünle ortak olduğu için `nf_engines.replacement`'ta durur; burada yeniden
dışa aktarılır.
"""

from collections.abc import Sequence
from datetime import datetime

from nf_core import MatchData
from nf_engines.replacement import ReplacementEvent, replacement_events

__all__ = ["ReplacementEvent", "future", "history", "replacement_events"]


def history(matches: Sequence[MatchData], as_of: datetime) -> list[MatchData]:
    return [md for md in matches if md.match.kickoff is not None and md.match.kickoff < as_of]


def future(matches: Sequence[MatchData], as_of: datetime) -> list[MatchData]:
    return [md for md in matches if md.match.kickoff is not None and md.match.kickoff >= as_of]
