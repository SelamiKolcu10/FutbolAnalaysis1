"""MarkingBipartite akla yatkınlık doğrulaması (Faz 6j, önceden konan kural).

Gerçek "kim kimi tutuyordu" etiketi yok; yüz geçerliliği: kaba mevki çiftlerine göre tutma süresi
payları. Kural: savunan DF'lerin en çok tuttuğu rakip mevki FW ve pay(DF→FW) ≥ 2 × pay(DF→DF);
savunan FW'lerin en çok tuttuğu rakip mevki DF. docs/plans/2026-12-06-faz6j-marking-bipartite.md
"""

from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from typing import Any

from nf_graph.builders.marking import Mark

MIN_RATIO = 2.0


def position_shares(
    marks: Sequence[Mark], position: Mapping[str, str | None]
) -> dict[str, dict[str, float]]:
    """Savunan kaba mevki → hücumcu kaba mevki → tutma süresi payı (satır toplamı 1)."""
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for m in marks:
        d, a = position.get(m.defender), position.get(m.attacker)
        if d and a:
            counts[d][a] += 1
    return {
        d: {a: n / sum(c.values()) for a, n in c.most_common()} for d, c in sorted(counts.items())
    }


def _top(row: Mapping[str, float]) -> str | None:
    return max(row, key=lambda k: row[k]) if row else None


def plausibility(shares: Mapping[str, Mapping[str, float]]) -> dict[str, Any]:
    df, fw = shares.get("DF", {}), shares.get("FW", {})
    df_df = df.get("DF", 0.0)
    ratio = df.get("FW", 0.0) / df_df if df_df else float("inf")
    df_top, fw_top = _top(df), _top(fw)
    return {
        "df_top": df_top,
        "fw_top": fw_top,
        "df_fw_over_df": ratio,
        "passed": df_top == "FW" and ratio >= MIN_RATIO and fw_top == "DF",
    }


def persistence(marks: Sequence[Mark]) -> tuple[float, float]:
    """(P(aynı savunan, ardışık örnek karede | hücumcu iki karede de tutuluyor), rastgele taban
    = ortalama 1 / sonraki karedeki tutma çifti sayısı)."""
    frames = sorted({(m.match_id, m.period_id, m.frame) for m in marks})
    gaps = [
        b[2] - a[2]
        for a, b in zip(frames, frames[1:], strict=False)
        if a[:2] == b[:2] and b[2] > a[2]
    ]
    if not gaps:
        return 0.0, 0.0
    step = min(gaps)
    by_frame: dict[tuple[str, int, int], dict[str, str]] = defaultdict(dict)
    for m in marks:
        by_frame[(m.match_id, m.period_id, m.frame)][m.attacker] = m.defender
    same = total = 0
    base = 0.0
    for key, pairs in by_frame.items():
        nxt = by_frame.get((key[0], key[1], key[2] + step))
        if not nxt:
            continue
        for attacker, defender in pairs.items():
            if attacker in nxt:
                total += 1
                same += nxt[attacker] == defender
                base += 1 / len(nxt)
    return (same / total, base / total) if total else (0.0, 0.0)
