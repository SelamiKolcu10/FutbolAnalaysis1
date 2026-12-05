"""Transfer geriye dönük testi (Faz 4 çıkış koşulu): devre arası transferleri, sistemin kesme
anındaki önerileriyle karşılaştırır.

Kullanım:
    uv run python -m nf_pipelines.validate_transfers --as-of 2018-01-01

Çıktı: `<out>/<coarse|fine>/transfer_backtest.{md,json}` ve deney kaydına bir satır.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from nf_engines.common import PositionLevel, data_version_of
from nf_engines.recommendation.engine import VERSION as REC_VERSION
from nf_pipelines.names import load_names
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.experiments import ExperimentLog
from nf_validation.transfer_backtest import TransferBacktest, transfer_backtest


def report(bt: TransferBacktest, names: dict[str, str], teams: dict[str, str]) -> str:
    def n(pid: str | None) -> str:
        return names.get(pid, pid) if pid else "—"

    s = bt.summary
    ks = sorted({int(k.split("@")[1]) for k in s if "_recommendation_hit@" in k})
    lines = [
        f"## Transfer geriye dönük testi (kesme {bt.as_of.date()}, mevki: {bt.position_level})",
        "",
        f"Gelen oyuncu: {s['arrivals']:.0f} · sorgu: ayrılan çerçevesi "
        f"{s.get('departure_queries', 0):.0f}, ihtiyaç çerçevesi {s.get('need_queries', 0):.0f}",
        "",
        "| Çerçeve | Ölçüt | " + " | ".join(f"Hit@{k}" for k in ks) + " | MRR | Medyan yüzdelik |",
        "| --- | --- | " + " | ".join("---:" for _ in ks) + " | ---: | ---: |",
    ]
    for framing, title in (("departure", "Ayrılanın yerine"), ("need", "Mevki ihtiyacı")):
        if not s.get(f"{framing}_queries"):
            continue
        for kind, label in (
            ("recommendation", "Öneri (kısa liste)"),
            ("similarity", "Benzerlik"),
            ("random", "Rastgele"),
        ):
            hits = " | ".join(f"{s.get(f'{framing}_{kind}_hit@{k}', 0.0):.3f}" for k in ks)
            mrr = s.get(f"{framing}_{kind}_mrr")
            pct = s.get(f"{framing}_similarity_median_percentile") if kind == "similarity" else None
            lines.append(
                f"| {title} | {label} | {hits} | "
                f"{'—' if mrr is None else f'{mrr:.3f}'} | {'—' if pct is None else f'{pct:.3f}'} |"
            )
    lines += [
        "",
        "| Çerçeve | Takım | Boşluk | Gelen(ler) | En iyi gelen | Benzerlik sırası / havuz "
        "| Öneri sırası |",
        "| --- | --- | --- | --- | --- | ---: | ---: |",
    ]
    for q in bt.queries:
        sim = f"{q.similarity_rank} / {q.pool_size}" if q.similarity_rank else f"— / {q.pool_size}"
        lines.append(
            f"| {q.framing} | {teams.get(q.team_id, q.team_id)} | {n(q.departing_player_id)} | "
            f"{', '.join(n(a) for a in q.arrivals)} | {n(q.best_arrival)} | {sim} | "
            f"{q.recommendation_rank or 'ıska'} |"
        )
    lines += [
        "",
        "### Uyum skoru ve sonraki performans",
        "",
        "| Gelen | Takım | Boşluk | Uyum | Benzerlik | Dakika payı | Göreli PageRank |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for a in sorted(bt.arrivals, key=lambda a: -a.fit_score):
        lines.append(
            f"| {n(a.player_id)} | {teams.get(a.to_team_id, a.to_team_id)} | "
            f"{n(a.slot_player_id)} | {a.fit_score:.2f} | {a.similarity_to_slot:.3f} | "
            f"{a.minutes_share_after:.2f} | {a.pagerank_rel_after:.2f} |"
        )
    lines += [
        "",
        "| Spearman | Dakika payı | Göreli PageRank |",
        "| --- | ---: | ---: |",
        f"| Uyum skoru | {s['spearman_fit_minutes_share']:+.3f} | "
        f"{s['spearman_fit_pagerank_rel']:+.3f} |",
        f"| Benzerlik (boşluğa) | {s['spearman_similarity_minutes_share']:+.3f} | "
        f"{s['spearman_similarity_pagerank_rel']:+.3f} |",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--as-of", default="2018-01-01")
    parser.add_argument("--out", type=Path, default=Path("data/out/validation/transfers"))
    parser.add_argument("--experiments", type=Path, default=Path("data/experiments"))
    parser.add_argument("--min-minutes-before", type=float, default=450.0)
    parser.add_argument("--shortlist", type=int, default=40)
    parser.add_argument(
        "--position-level", choices=[x.value for x in PositionLevel], default="coarse"
    )
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    matches = store.read_all_match_data()
    as_of = datetime.fromisoformat(args.as_of).replace(tzinfo=UTC)
    bt = transfer_backtest(
        matches,
        as_of=as_of,
        min_minutes_before=args.min_minutes_before,
        shortlist=args.shortlist,
        position_level=args.position_level,
    )
    _, names, teams = load_names(store)
    text = report(bt, names, teams)
    out = args.out / args.position_level
    out.mkdir(parents=True, exist_ok=True)
    (out / "transfer_backtest.md").write_text(text + "\n", encoding="utf-8")
    (out / "transfer_backtest.json").write_text(
        json.dumps(bt.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(text)
    ExperimentLog(args.experiments, tenant_id=args.tenant).log(
        "transfer_backtest",
        data_version=data_version_of(matches),
        versions={"recommendation": REC_VERSION},
        params={
            "as_of": args.as_of,
            "min_minutes_before": args.min_minutes_before,
            "shortlist": args.shortlist,
            "position_level": args.position_level,
        },
        metrics=bt.summary,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
