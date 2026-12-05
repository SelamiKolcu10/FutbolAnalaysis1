"""Oyuncak maç: t1 (p1, p2, p3, p4) - t2 (q1). Beklenen kenarlar elle sayıldı."""

import pytest

from nf_core import Action, Appearance, Capability, Match, MatchData, Phase
from nf_graph.builders import build, builders, pair_minutes

MATCH = Match(
    match_id="m1", competition_id="c", season_id="s", home_team_id="t1", away_team_id="t2"
)

# (takım, oyuncu, tür, sonuç, başlangıç, bitiş, faz, possession)
SPECS = [
    ("t1", "p1", "pass", "success", (10, 10), (30, 30), "build_up", 0),  # → p2
    ("t1", "p2", "pass", "success", (30, 30), (60, 40), "build_up", 0),  # → p1
    ("t1", "p1", "pass", "success", (60, 40), (80, 20), "attack", 0),  # → p2
    ("t1", "p2", "pass", "fail", (80, 20), (95, 30), "attack", 0),
    ("t2", "q1", "interception", "success", (10, 38), (10, 38), "defence", 1),
    ("t2", "q1", "pass", "success", (12, 38), (40, 30), "transition_to_attack", 1),
    ("t1", "p3", "tackle", "fail", (65, 38), (65, 38), "transition_to_defence", 1),  # pres
    ("t1", "p1", "interception", "success", (60, 30), (60, 30), "transition_to_defence", 2),
    ("t1", "p1", "pass", "success", (60, 30), (70, 30), "transition_to_attack", 2),  # → p2
    ("t1", "p2", "dribble", "success", (70, 30), (80, 30), "transition_to_attack", 2),
    ("t1", "p2", "shot", "fail", (90, 34), (105, 34), "attack", 2),
]


def _match_data() -> MatchData:
    actions = tuple(
        Action(
            action_id=i,
            match_id="m1",
            period_id=1,
            time_seconds=2.0 * i,
            team_id=team,
            player_id=player,
            action_type=kind,  # type: ignore[arg-type]
            result=result,  # type: ignore[arg-type]
            bodypart="foot",
            start_x=start[0],
            start_y=start[1],
            end_x=end[0],
            end_y=end[1],
            phase=phase,  # type: ignore[arg-type]
            possession_id=poss,
        )
        for i, (team, player, kind, result, start, end, phase, poss) in enumerate(SPECS)
    )
    spans = {"p1": (0, 90), "p2": (0, 90), "p3": (0, 45), "p4": (45, 90)}
    apps = tuple(
        Appearance(
            match_id="m1",
            team_id="t1",
            player_id=p,
            is_starter=s == 0,
            minute_in=s,
            minute_out=e,
        )
        for p, (s, e) in spans.items()
    )
    return MatchData(
        match=MATCH,
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=apps,
        actions=actions,
    )


def _weights(graph) -> dict[tuple[str, str], float]:  # type: ignore[no-untyped-def]
    return {(e.source, e.target): e.weight for e in graph.edges}


def test_registered_builders() -> None:
    assert {"pass_network", "player_zone", "defensive_chain", "zone_flow"} <= set(builders.names())
    assert builders.get("pass_network").requires == frozenset({Capability.EVENTS})


def test_pass_network_counts_and_card() -> None:
    g = build("pass_network", [_match_data()], team_id="t1")
    assert _weights(g) == {("p1", "p2"): 3.0, ("p2", "p1"): 1.0}
    assert g.card.kind == "pass_network" and g.card.team_id == "t1"
    assert g.card.match_ids == ("m1",) and g.card.scope == "match"
    nodes = {n.node_id: n for n in g.nodes}
    assert set(nodes) == {"p1", "p2"} and nodes["p1"].kind == "player"
    assert nodes["p1"].attrs["passes"] == 3


def test_pass_network_phase_filter() -> None:
    g = build("pass_network", [_match_data()], team_id="t1", phases=[Phase.BUILD_UP])
    assert _weights(g) == {("p1", "p2"): 1.0, ("p2", "p1"): 1.0}
    assert g.card.phases == (Phase.BUILD_UP,)


def test_pass_network_other_team_has_no_receivers() -> None:
    g = build("pass_network", [_match_data()], team_id="t2")
    assert g.edges == ()


def test_defensive_chain() -> None:
    g = build("defensive_chain", [_match_data()], team_id="t1")
    assert _weights(g) == {("p3", "p1"): 1.0}
    assert build("defensive_chain", [_match_data()], team_id="t1", window_seconds=1.0).edges == ()


def test_player_zone_all_relations() -> None:
    g = build("player_zone", [_match_data()], team_id="t1")
    assert not g.directed
    edges = {(e.source, e.target): e for e in g.edges}
    assert edges[("p2", "z4_1")].weight == 3.0
    assert edges[("p2", "z4_1")].attrs == {"pass_origin": 1, "reception": 2, "defensive": 0}
    assert edges[("p1", "z3_2")].weight == 2.0
    kinds = {n.node_id: n.kind for n in g.nodes}
    assert kinds["p1"] == "player" and kinds["z4_1"] == "zone"


def test_player_zone_defensive_only() -> None:
    g = build("player_zone", [_match_data()], team_id="t1", relations=["defensive"])
    assert _weights(g) == {("p3", "z3_2"): 1.0, ("p1", "z3_1"): 1.0}
    nodes = {n.node_id: n.attrs for n in g.nodes if n.kind == "player"}
    assert nodes["p3"] == {"x": 65.0, "y": 38.0, "touches": 1}


def test_player_zone_average_touch_location() -> None:
    g = build("player_zone", [_match_data()], team_id="t1")
    p1 = next(n for n in g.nodes if n.node_id == "p1")
    # pas başlangıcı (10,10) (60,40) (60,30) + pas alma (60,40) + top kesme (60,30)
    assert p1.attrs == {"x": pytest.approx(50.0), "y": pytest.approx(30.0), "touches": 5}


def test_zone_flow() -> None:
    g = build("zone_flow", [_match_data()], team_id="t1")
    assert _weights(g) == {
        ("z0_0", "z1_1"): 1.0,
        ("z1_1", "z3_2"): 1.0,
        ("z3_2", "z4_1"): 1.0,
        ("z3_1", "z4_1"): 1.0,
        ("z4_1", "z4_1"): 1.0,
    }


def test_pair_minutes() -> None:
    minutes = pair_minutes([_match_data(), _match_data()], team_id="t1")
    assert minutes[("p1", "p2")] == 180.0
    assert minutes[("p1", "p3")] == 90.0
    assert ("p3", "p4") not in minutes


def test_multi_match_scope() -> None:
    md2 = _match_data().model_copy(update={"match": MATCH.model_copy(update={"match_id": "m2"})})
    g = build("pass_network", [_match_data(), md2], team_id="t1")
    assert g.card.scope == "matches"


def test_unknown_builder() -> None:
    with pytest.raises(Exception, match="bulunamadı"):
        build("nope", [_match_data()], team_id="t1")


def test_pass_network_xt_weight_sums_positive_threat() -> None:
    md = _match_data()
    xts = {0: 0.1, 1: -0.05, 2: 0.2, 8: 0.03}
    actions = tuple(a.model_copy(update={"xt": xts.get(a.action_id, 0.0)}) for a in md.actions)
    g = build(
        "pass_network", [md.model_copy(update={"actions": actions})], team_id="t1", weight="xt"
    )
    w = _weights(g)
    assert w[("p1", "p2")] == pytest.approx(0.33)
    assert w[("p2", "p1")] == 0.0
    assert g.card.weight == "xt"


def test_pass_network_xt_requires_enrichment() -> None:
    with pytest.raises(ValueError, match="xT"):
        build("pass_network", [_match_data()], team_id="t1", weight="xt")
