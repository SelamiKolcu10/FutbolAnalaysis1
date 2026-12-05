"""Vaka çalışması üretici: gerçek bir devre arası transferi için "sistem o gün ne derdi?"

Kullanım:
    uv run python -m nf_pipelines.case_study --player "van Dijk" --as-of 2018-01-01

Çıktı: `<out>/<slug>/vaka.md`, `once.png` (hedef takımın kesme öncesi hücum ağı) ve `sonra.png`
(oyuncunun boşluğa simüle yerleşimi). Sistem yalnızca kesmeden önceki maçları görür; "sonra ne
oldu" bölümü kesmeden sonraki gerçek veridir.
"""

import argparse
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from nf_core import MarketValue
from nf_engines.common import PlayerSummary, PositionLevel
from nf_engines.fit import FitRequest, fit, placement
from nf_engines.market import MarketContext, MarketRequest, market
from nf_engines.recommendation import RecommendationRequest, recommend
from nf_engines.similarity import SimilarityRequest, similar_players_many
from nf_graph.graph import Graph
from nf_pipelines.names import fold, load_names, load_teams, short, unique_labels
from nf_pipelines.plots import draw_network
from nf_storage.canonical import CanonicalParquetStore
from nf_validation.backtest import history
from nf_validation.transfer_backtest import need_slot, performance_after, window_moves

METRIC_TR = {
    "pass_volume": "pas hacmi",
    "global_efficiency": "küresel verimlilik",
    "clustering": "kümelenme",
    "algebraic_connectivity": "cebirsel bağlantılılık",
}


def _strength(graph: Graph) -> dict[str, float]:
    out: dict[str, float] = {}
    for e in graph.edges:
        out[e.source] = out.get(e.source, 0.0) + e.weight
        out[e.target] = out.get(e.target, 0.0) + e.weight
    return out


def _positions(graph: Graph) -> dict[str, tuple[float, float]]:
    pos = {}
    for node in graph.nodes:
        x, y = node.attrs.get("x"), node.attrs.get("y")
        if isinstance(x, int | float) and isinstance(y, int | float):
            pos[node.node_id] = (float(x), float(y))
    return pos


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--player", required=True, help="ad parçası (aksan duyarsız)")
    parser.add_argument("--canonical", type=Path, default=Path("data/canonical"))
    parser.add_argument("--tenant", default="public")
    parser.add_argument("--as-of", default="2018-01-01")
    parser.add_argument("--out", type=Path, default=Path("data/out/case_studies"))
    parser.add_argument("--min-minutes-before", type=float, default=450.0)
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument(
        "--position-level", choices=[x.value for x in PositionLevel], default="coarse"
    )
    args = parser.parse_args(argv)

    store = CanonicalParquetStore(args.canonical, tenant_id=args.tenant)
    matches = store.read_all_match_data()
    as_of = datetime.fromisoformat(args.as_of).replace(tzinfo=UTC)
    players, names, teams = load_names(store)
    team_models = load_teams(store)
    arrivals, departures = window_moves(
        matches, as_of=as_of, min_minutes_before=args.min_minutes_before
    )
    needle = fold(args.player)
    found = [a for a in arrivals if needle in fold(names.get(a.player_id, a.player_id))]
    if len(found) != 1:
        options = ", ".join(names.get(a.player_id, a.player_id) for a in arrivals)
        print(f"'{args.player}' için tek gelen oyuncu bulunamadı. Gelenler: {options}")
        return 1
    arr = found[0]
    signing, team = arr.player_id, arr.to_team_id
    past = history(matches, as_of)

    def n(pid: str) -> str:
        return names.get(pid, pid)

    def t(tid: str) -> str:
        return teams.get(tid, tid)

    # Benzerlik: gelen oyuncu ve hedef takımın tüm oyuncuları tek seferde
    template = SimilarityRequest(
        query_player_id="", min_minutes=args.min_minutes_before, top_n=100_000
    )
    team_players = {a.player_id for md in past for a in md.appearances if a.team_id == team}
    sims = similar_players_many(
        past,
        [
            template.model_copy(update={"query_player_id": p})
            for p in sorted(team_players | {signing})
        ],
    )
    found_slot = need_slot(arr, departures, past, args.min_minutes_before, args.position_level)
    if found_slot is None or found_slot not in sims:
        print("boşluk bulunamadı (o mevkide düzenli oyuncu yok)")
        return 1
    slot = found_slot
    left = any(d.player_id == slot and d.team_id == team for d in departures)
    position = PlayerSummary(past).positions(args.position_level)
    values = [v for v in store.read("market_values") if isinstance(v, MarketValue)]
    ctx = MarketContext(players=tuple(players), teams=tuple(team_models), values=tuple(values))
    rec = recommend(
        past,
        RecommendationRequest(
            target_team_id=team,
            departing_player_id=slot,
            min_minutes=args.min_minutes_before,
            shortlist=40,
            top_n=40,
            as_of=as_of.date(),
            position_level=args.position_level,
        ),
        context=ctx,
        similarity=sims[slot],
    )
    in_list = {c.player_id: c for c in rec.candidates}
    pool = [
        s.player_id
        for s in sims[slot].ranking
        if s.team_id != team and position.get(s.player_id) == position.get(slot)
    ]
    request = FitRequest(target_team_id=team, departing_player_id=slot, candidate_player_id=signing)
    own_fit = in_list[signing].fit if signing in in_list else fit(past, request)
    own_market = (
        in_list[signing].market
        if signing in in_list
        else market(
            past,
            MarketRequest(
                target_team_id=team,
                candidate_player_ids=(signing,),
                as_of=as_of.date(),
                max_value_eur=rec.value_band.max_eur if rec.value_band else None,
                min_value_eur=rec.value_band.min_eur if rec.value_band else None,
            ),
            context=ctx,
        ).candidates[0]
    )
    cap = rec.value_band.max_eur if rec.value_band else None
    if not values:
        budget_text = "Bütçe: değer verisi yok, filtre uygulanmadı."
    elif cap is None:
        budget_text = "Bütçe: kadronun değeri bilinmiyor, tavan uygulanmadı."
    else:
        own_value = own_market.market_value_eur
        budget_text = (
            f"Bütçe tavanı {cap / 1e6:.1f} M€ (kulübün en değerli düzenli oyuncusu); havuzdan "
            f"{rec.filtered_out} aday çıktı. Gelen oyuncunun kesme öncesi değeri: "
            + ("bilinmiyor" if own_value is None else f"{own_value / 1e6:.1f} M€")
            + "."
        )
    share, pr = performance_after(matches, arr)

    slug = re.sub(r"[^a-z0-9]+", "-", fold(n(signing))).strip("-")
    out = args.out / slug
    placed = placement(past, request)
    pos = _positions(placed.full)
    if slot in pos:
        pos[signing] = pos[slot]  # aday giden oyuncunun ortalama konumuna yerleşir
    labels = unique_labels({p: n(p) for p in pos})
    draw_network(
        placed.full,
        pos,
        _strength(placed.full),
        labels,
        f"{t(team)} — kesme öncesi hücum ağı",
        f"{args.as_of} öncesi lig maçları · maç başı başarılı pas · boşluk: {n(slot)}",
        out / "once.png",
    )
    draw_network(
        placed.with_candidate,
        pos,
        _strength(placed.with_candidate),
        labels,
        f"{t(team)} — {short(n(signing))} yerleştirilmiş (simülasyon)",
        f"{n(signing)}'in {t(arr.from_team_id)}'daki 90 dk başı pas bağlantıları, "
        "hedef kadroda rolü en yakın oyunculara eşlendi",
        out / "sonra.png",
    )

    rank_text = (
        f"**{in_list[signing].rank}.** sırada (kısa liste {len(rec.candidates)} aday)"
        if signing in in_list
        else "kısa listede **yok**"
    )
    sim_rank = next((i + 1 for i, p in enumerate(pool) if p == signing), None)
    lines = [
        f"# Vaka: {n(signing)} — {t(arr.from_team_id)} → {t(team)}",
        "",
        f'*Sistem {args.as_of} tarihini "bugün" sayar ve yalnızca o tarihten önceki '
        f"{len(past)} lig maçını görür. {n(signing)} {t(team)} formasıyla ilk maçına "
        f"{arr.first_kickoff.date()} tarihinde çıktı.*",
        "",
        "## Boşluk",
        "",
        f"{n(slot)} — "
        + (
            f"{t(team)}'dan transfer döneminde ayrıldı; kulübün aradığı mevkide "
            f"({position.get(slot)}) ayrılan oyuncu."
            if left
            else f"{t(team)}'dan bu mevkide ({position.get(slot)}) ayrılan yok; boşluk olarak o "
            "mevkide kesme öncesi en çok dakika alan oyuncu alındı. Sistem gelen oyuncunun "
            "kimliğini değil, yalnızca aranan mevkiyi bilir."
        ),
        "",
        f"## Sistemin o gün önerdiği ilk {min(args.top, len(rec.candidates))} isim",
        "",
        "| Sıra | Oyuncu | Takım | Skor | Benzerlik sırası | Uyum | Pazar | Gerekçe |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for c in rec.candidates[: args.top]:
        mark = " **(gerçek transfer)**" if c.player_id == signing else ""
        lines.append(
            f"| {c.rank} | {n(c.player_id)}{mark} | {t(c.team_id)} | {c.score:.2f} | "
            f"{c.similarity_rank} | {c.fit_score:.2f} | {c.market_proximity:.2f} | "
            f"{c.explanation.replace('|', '/')} |"
        )
    lines += [
        "",
        "## Gerçek transfer sistemde nerede?",
        "",
        f"- Öneri listesinde {rank_text}.",
        f"- {n(slot)}'e benzerlikte, aynı mevkideki {len(pool)} aday içinde "
        + (f"**{sim_rank}.** sırada." if sim_rank else "havuzda yok (mevki veya dakika filtresi)."),
        f"- Uyum skoru **{own_fit.score:.2f}** (1 = boşluk tamamen kapanıyor). Toparlanma: "
        + ", ".join(f"{METRIC_TR.get(k, k)} %{100 * v:.0f}" for k, v in own_fit.recovery.items())
        + ".",
        "- Onarılan bağlantılar: "
        + (", ".join(n(x.player_id) for x in own_fit.restored_links) or "yok")
        + "; kopuk kalanlar: "
        + (", ".join(n(x.player_id) for x in own_fit.broken_links) or "yok")
        + ".",
        "- Kurulacak en güçlü bağlantılar: "
        + ", ".join(f"{n(x.player_id)} ({x.weight:.1f} pas/maç)" for x in own_fit.formed_links)
        + ".",
        "- Pazar: " + "; ".join(own_market.reasons) + ".",
        f"- {budget_text}",
        "",
        "![Kesme öncesi ağ](once.png)",
        "",
        "![Simüle yerleşim](sonra.png)",
        "",
        "## Sonra ne oldu? (kesme sonrası gerçek veri)",
        "",
        f"- {t(team)}'in {n(signing)} sonrası maçlarında dakika payı: **%{100 * share:.0f}**.",
        f"- Takımın hücum pas ağında göreli PageRank: **{pr:.2f}** (1 = takım ortalaması).",
        "",
        "## Yöntem ve sınırlar",
        "",
        "- Benzerlik: oyuncu–bölge ağında normalize SimRank (Faz 2). Uyum: adayın eski "
        "takımındaki pas bağlantıları hedef kadroya rol benzerliğiyle eşlenir (Faz 4). "
        "Pazar: kulüp stil benzerliği + transfer ağı yakınlığı.",
        "- Öneri skoru aday listesi içindeki yüzdelik dilimlerin ağırlıklı ortalamasıdır "
        "(benzerlik 0.4, uyum 0.4, pazar 0.2); mutlak bir olasılık değildir.",
        "- Bütçe: kulübün kesme öncesi en değerli düzenli oyuncusunun değeri tavan sayılır "
        "(Transfermarkt; değeri bilinmeyen aday elenmez). Kiralıklar bu kuralla kaçabilir. "
        "Bonservis, sözleşme, sakatlık ve oyuncunun isteği modelde yok.",
        "- Veri: Wyscout açık veri seti 2017/18 (İngiltere, Almanya, İspanya ligleri).",
    ]
    out.mkdir(parents=True, exist_ok=True)
    (out / "vaka.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(
        f"yazıldı: {out / 'vaka.md'} · öneri sırası: "
        f"{in_list[signing].rank if signing in in_list else 'yok'}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
