"""Otomatik maç sonrası raporu (Faz 7b): iki takım için göstergeler, sezon tabanına göre sapma.

Kullanım:
    uv run python -m nf_pipelines.match_report --match wyscout:2500089
    uv run python -m nf_pipelines.match_report --team wyscout:1612 --last 3

Maçın liginin tüm maçları okunur (sezon tabanı = takımın diğer maçları). Çıktı:
`<out>/<maç>.md` ve ekrana. Betimseldir; |z| ≥ 1,5 "dikkat çeken" (rastlantıyla da olur).
"""

import argparse
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from nf_core import MatchData
from nf_engines.match_report import NOTABLE_Z, MatchReport, MatchReportRequest, match_report
from nf_pipelines.names import load_names
from nf_storage.canonical import CanonicalParquetStore

LABELS = {
    "passes": "Başarılı pas",
    "action_share": "Aksiyon payı",
    "xt": "xT katkısı",
    "shots": "Şut",
    "pass_efficiency": "Topun dolaşımı (ağ verimi)",
    "press_chains": "Pres zinciri",
}


def _fmt(key: str, value: float | None) -> str:
    if value is None:
        return "—"
    if key == "action_share":
        return f"%{value * 100:.0f}"
    if key in ("xt", "pass_efficiency"):
        return f"{value:.2f}"
    return f"{value:.0f}" if key != "press_chains" else f"{value:.1f}"


def team_section(report: MatchReport, names: Mapping[str, str]) -> str:
    def name(pid: str | None) -> str:
        return names.get(pid, pid) if pid else "—"

    lines = [
        f"### {name(report.team_id)} ({'iç saha' if report.home else 'deplasman'})",
        "",
        "| gösterge | bu maç | sezon ort. | z |",
        "|---|---|---|---|",
    ]
    for i in report.indicators:
        flag = " **dikkat**" if i.key in report.notable else ""
        z = "—" if i.z is None else f"{i.z:+.1f}"
        lines.append(
            f"| {LABELS.get(i.key, i.key)} | {_fmt(i.key, i.value)} | "
            f"{_fmt(i.key, i.season_mean)} | {z}{flag} |"
        )
    standouts = ", ".join(
        f"{name(s.player_id)} ({s.xt:.2f} xT, {s.passes} pas)" for s in report.standouts
    )
    lines += [
        "",
        f"- Öne çıkanlar (xT): {standouts or '—'}",
        f"- Pas ağının merkezi: {name(report.hub_player_id)}",
    ]
    return "\n".join(lines)


def match_markdown(md: MatchData, reports: Sequence[MatchReport], names: Mapping[str, str]) -> str:
    m = md.match
    score = (
        f"{m.home_score}–{m.away_score}"
        if m.home_score is not None and m.away_score is not None
        else "–"
    )
    date = m.kickoff.date().isoformat() if m.kickoff else "tarih yok"
    header = [
        f"## {names.get(m.home_team_id, m.home_team_id)} {score} "
        f"{names.get(m.away_team_id, m.away_team_id)} · {date}",
        "",
        f"Sezon tabanı: takımın aynı ligdeki diğer maçları. |z| ≥ {NOTABLE_Z} dikkat çeken "
        "sayılır; sık görülür (bu veride takım-maçların %45'inde en az biri). Betimseldir, "
        "neden göstermez.",
        "",
    ]
    return "\n".join(header + [team_section(r, names) + "\n" for r in reports])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--out", type=Path, default=Path("data/out/match_reports"))
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--match")
    target.add_argument("--team")
    parser.add_argument("--last", type=int, default=1)
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    if args.match:
        competition = store.read_match_data(args.match).match.competition_id
        league = store.read_all_match_data(competition)
        chosen = [md for md in league if md.match.match_id == args.match]
    else:
        everything = store.read_all_match_data()
        own = [
            md for md in everything if args.team in (md.match.home_team_id, md.match.away_team_id)
        ]
        if not own:
            print(f"takım bulunamadı: {args.team}")
            return 1
        competition = own[-1].match.competition_id
        league = [md for md in everything if md.match.competition_id == competition]
        chosen = own[-args.last :]
    _, players, teams = load_names(store)
    names = {**players, **teams}
    args.out.mkdir(parents=True, exist_ok=True)
    for md in chosen:
        m = md.match
        reports = [
            match_report(league, MatchReportRequest(match_id=m.match_id, team_id=t))
            for t in (m.home_team_id, m.away_team_id)
        ]
        text = match_markdown(md, reports, names)
        (args.out / f"{m.match_id.replace(':', '_')}.md").write_text(text, encoding="utf-8")
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
