"""Transfer geriye dönük testi (Faz 4 çıkış koşulu): devre arası transferleri, sistemin kesme
anındaki önerileriyle karşılaştırır. Faz 5f: bütçe bandı kuralları (`--value-rule`).

Kullanım:
    uv run python -m nf_pipelines.validate_transfers --as-of 2018-01-01 --value-rule all

Çıktı: `<out>/<coarse|fine>/<kural>/transfer_backtest.{md,json}`, birden çok kural koşulursa
`<out>/<coarse|fine>/value_rules.md` (karşılaştırma ve önceden konan karar kuralı) ve her koşu
için deney kaydına bir satır.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from nf_core import MarketValue
from nf_engines.common import PositionLevel, data_version_of
from nf_engines.market import MarketContext, ValueRule
from nf_engines.market.engine import VERSION as MARKET_VERSION
from nf_engines.recommendation.engine import VERSION as REC_VERSION
from nf_pipelines.names import load_names, load_teams
from nf_storage.canonical import CanonicalParquetStore
from nf_storage.experiments import ExperimentLog
from nf_validation.transfer_backtest import (
    TransferBacktest,
    compare_queries,
    transfer_backtest,
    value_rule_verdict,
)

FRAMINGS = (("departure", "Ayrılanın yerine"), ("need", "Mevki ihtiyacı"))


def _eur(value: float | None) -> str:
    return "—" if value is None else f"{value / 1e6:.1f}"


def report(bt: TransferBacktest, names: dict[str, str], teams: dict[str, str]) -> str:
    def n(pid: str | None) -> str:
        return names.get(pid, pid) if pid else "—"

    s = bt.summary
    ks = sorted({int(k.split("@")[1]) for k in s if "_recommendation_hit@" in k})
    lines = [
        f"## Transfer geriye dönük testi (kesme {bt.as_of.date()}, mevki: {bt.position_level}, "
        f"bütçe: {bt.value_rule})",
        "",
        f"Gelen oyuncu: {s['arrivals']:.0f} · sorgu: ayrılan çerçevesi "
        f"{s.get('departure_queries', 0):.0f}, ihtiyaç çerçevesi {s.get('need_queries', 0):.0f}",
        "",
        "| Çerçeve | Ölçüt | " + " | ".join(f"Hit@{k}" for k in ks) + " | MRR | Medyan yüzdelik |",
        "| --- | --- | " + " | ".join("---:" for _ in ks) + " | ---: | ---: |",
    ]
    for framing, title in FRAMINGS:
        if not s.get(f"{framing}_queries"):
            continue
        for kind, label in (
            ("recommendation", "Öneri (kısa liste)"),
            ("similarity", "Benzerlik"),
            ("value", "Değer yakınlığı"),
            ("random", "Rastgele"),
        ):
            hits = " | ".join(f"{s.get(f'{framing}_{kind}_hit@{k}', 0.0):.3f}" for k in ks)
            mrr = s.get(f"{framing}_{kind}_mrr")
            pct = s.get(f"{framing}_similarity_median_percentile") if kind == "similarity" else None
            lines.append(
                f"| {title} | {label} | {hits} | "
                f"{'—' if mrr is None else f'{mrr:.3f}'} | {'—' if pct is None else f'{pct:.3f}'} |"
            )
    lines.append("")
    for framing, title in FRAMINGS:
        if s.get(f"{framing}_queries"):
            lines.append(
                f"- {title}: gerçek transfer havuzda %{100 * s[f'{framing}_in_pool']:.0f}; "
                f"havuzun kalan payı (medyan) %{100 * s[f'{framing}_pool_retention']:.0f}; "
                f"boşluğun değeri bilinen sorgu %{100 * s[f'{framing}_slot_value_known']:.0f}"
            )
    lines += [
        "",
        "| Çerçeve | Takım | Boşluk | Gelen(ler) | En iyi gelen | Benzerlik sırası / havuz "
        "| Öneri sırası | Değer sırası | Boşluk / gelen (M€) | Bant (M€) |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for q in bt.queries:
        sim = f"{q.similarity_rank} / {q.pool_size}" if q.similarity_rank else f"— / {q.pool_size}"
        band = f"{_eur(q.band_min_eur)}–{_eur(q.band_max_eur)}"
        lines.append(
            f"| {q.framing} | {teams.get(q.team_id, q.team_id)} | {n(q.departing_player_id)} | "
            f"{', '.join(n(a) for a in q.arrivals)} | {n(q.best_arrival)} | {sim} | "
            f"{q.recommendation_rank or 'ıska'} | {q.value_rank or '—'} | "
            f"{_eur(q.slot_value_eur)} / {_eur(q.arrival_value_eur)} | {band} |"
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


def compare_report(runs: dict[str, TransferBacktest]) -> str:
    """Kuralların yan yana özeti ve `none`'a göre önceden konan karar kuralı."""
    base = runs[ValueRule.NONE]
    lines = [
        "## Bütçe bandı kuralları",
        "",
        "| Kural | Çerçeve | Havuzda | Havuz payı | Benzerlik Hit@10 / Hit@40 / MRR "
        "| Rastgele Hit@40 | Değer Hit@40 / MRR | Öneri Hit@40 / MRR "
        "| iyileşen / aynı / kötüleşen / düşen |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for rule, bt in runs.items():
        s = bt.summary
        diff = compare_queries(base, bt)
        for framing, title in FRAMINGS:
            if not s.get(f"{framing}_queries"):
                continue
            c = diff.get(framing, {})
            moves = (
                f"{c.get('improved', 0)} / {c.get('same', 0)} / "
                f"{c.get('worse', 0)} / {c.get('dropped', 0)}"
            )
            lines.append(
                f"| {rule} | {title} | {s[f'{framing}_in_pool']:.2f} | "
                f"{s[f'{framing}_pool_retention']:.2f} | "
                f"{s[f'{framing}_similarity_hit@10']:.3f} / "
                f"{s[f'{framing}_similarity_hit@40']:.3f} / {s[f'{framing}_similarity_mrr']:.3f} | "
                f"{s[f'{framing}_random_hit@40']:.3f} | "
                f"{s[f'{framing}_value_hit@40']:.3f} / {s[f'{framing}_value_mrr']:.3f} | "
                f"{s[f'{framing}_recommendation_hit@40']:.3f} / "
                f"{s[f'{framing}_recommendation_mrr']:.3f} | {moves} |"
            )
    lines += ["", "### Önceden konan karar kuralı", ""]
    for rule, bt in runs.items():
        if rule == ValueRule.NONE:
            continue
        ok, reasons = value_rule_verdict(base, bt)
        lines.append(f"- **{rule}: {'GEÇTİ' if ok else 'geçmedi'}** — " + "; ".join(reasons))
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
    parser.add_argument(
        "--value-rule", choices=[*(x.value for x in ValueRule), "all"], default="none"
    )
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    matches = store.read_all_match_data()
    as_of = datetime.fromisoformat(args.as_of).replace(tzinfo=UTC)
    players, names, teams = load_names(store)
    values = [v for v in store.read("market_values") if isinstance(v, MarketValue)]
    ctx = MarketContext(
        players=tuple(players), teams=tuple(load_teams(store)), values=tuple(values)
    )
    rules = list(ValueRule) if args.value_rule == "all" else [ValueRule(args.value_rule)]
    log = ExperimentLog(args.experiments, tenant_id=args.tenant)

    runs: dict[str, TransferBacktest] = {}
    for rule in rules:
        bt = transfer_backtest(
            matches,
            as_of=as_of,
            min_minutes_before=args.min_minutes_before,
            shortlist=args.shortlist,
            position_level=args.position_level,
            context=ctx,
            value_rule=rule,
        )
        runs[rule] = bt
        text = report(bt, names, teams)
        out = args.out / args.position_level / rule
        out.mkdir(parents=True, exist_ok=True)
        (out / "transfer_backtest.md").write_text(text + "\n", encoding="utf-8")
        (out / "transfer_backtest.json").write_text(
            json.dumps(bt.model_dump(mode="json"), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(text)
        log.log(
            "transfer_backtest",
            data_version=data_version_of(matches),
            versions={"recommendation": REC_VERSION, "market": MARKET_VERSION},
            params={
                "as_of": args.as_of,
                "min_minutes_before": args.min_minutes_before,
                "shortlist": args.shortlist,
                "position_level": args.position_level,
                "value_rule": rule.value,
                "market_values": len(values),
            },
            metrics=bt.summary,
        )
    if ValueRule.NONE in runs and len(runs) > 1:
        text = compare_report(runs)
        (args.out / args.position_level / "value_rules.md").write_text(
            text + "\n", encoding="utf-8"
        )
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
