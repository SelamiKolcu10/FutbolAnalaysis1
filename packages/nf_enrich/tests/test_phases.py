from nf_core import Action, Capability, Match, MatchData, Phase
from nf_enrich.phases import (
    PhaseRules,
    PossessionStart,
    assign_possessions,
    enrich_match,
    label_phases,
)
from nf_enrich.registry import enrichers

H, A = "t1", "t2"
P = Phase


def _seq(*specs: tuple[object, ...]) -> list[Action]:
    """specs: (takım, zaman, tür[, sonuç[, x[, dönem]]])"""
    actions = []
    for i, spec in enumerate(specs):
        team, t, kind, *rest = spec
        result = rest[0] if len(rest) > 0 else "success"
        x = rest[1] if len(rest) > 1 else 60.0
        period = rest[2] if len(rest) > 2 else 1
        actions.append(
            Action(
                action_id=i,
                match_id="m1",
                period_id=period,  # type: ignore[arg-type]
                time_seconds=t,  # type: ignore[arg-type]
                team_id=team,  # type: ignore[arg-type]
                player_id="p",
                action_type=kind,  # type: ignore[arg-type]
                result=result,  # type: ignore[arg-type]
                bodypart="foot",
                start_x=x,  # type: ignore[arg-type]
                start_y=34.0,
                end_x=x,  # type: ignore[arg-type]
                end_y=34.0,
            )
        )
    return actions


def _ids(actions: list[Action]) -> list[int]:
    return [p.possession_id for p in assign_possessions(actions)]


def test_possession_switches_on_team_change() -> None:
    acts = _seq((H, 0.0, "pass"), (H, 2.0, "pass"), (A, 4.0, "interception"), (A, 5.0, "pass"))
    infos = assign_possessions(acts)
    assert [p.possession_id for p in infos] == [0, 0, 1, 1]
    assert [p.team_id for p in infos] == [H, H, A, A]
    assert infos[0].kind is PossessionStart.PERIOD_START
    assert infos[2].kind is PossessionStart.REGAIN


def test_failed_challenge_and_foul_do_not_end_possession() -> None:
    acts = _seq(
        (H, 0.0, "pass"),
        (A, 1.0, "tackle", "fail"),
        (H, 2.0, "pass"),
        (A, 3.0, "foul", "fail"),
        (H, 20.0, "freekick_short"),
    )
    infos = assign_possessions(acts)
    assert [p.possession_id for p in infos] == [0, 0, 0, 0, 1]
    assert infos[3].team_id == H  # faul ev sahibinin possession'ı içinde
    assert infos[4].kind is PossessionStart.RESTART


def test_period_change_starts_new_possession() -> None:
    acts = _seq((H, 2700.0, "pass", "success", 60.0, 1), (H, 0.0, "pass", "success", 60.0, 2))
    assert _ids(acts) == [0, 1]


def test_corner_window_is_set_piece() -> None:
    acts = _seq(
        (H, 0.0, "pass"),
        (H, 100.0, "corner_crossed"),
        (H, 103.0, "shot"),
        (H, 110.0, "pass", "success", 80.0),
    )
    assert label_phases(acts) == [P.ATTACK, P.SET_PIECE, P.SET_PIECE, P.ATTACK]


def test_throw_in_itself_is_set_piece_only() -> None:
    acts = _seq((H, 0.0, "throw_in", "success", 30.0), (H, 2.0, "pass", "success", 30.0))
    assert label_phases(acts) == [P.SET_PIECE, P.BUILD_UP]


def test_regain_then_transition_build_up_attack() -> None:
    acts = _seq(
        (H, 0.0, "pass"),  # santra possession'ı: açık oyunda kazanılmadı
        (A, 5.0, "interception"),  # top kazanma; rakip possession santrayla başladı → savunma
        (A, 8.0, "pass", "success", 40.0),  # kazanmadan 3 sn sonra
        (A, 20.0, "pass", "success", 40.0),
        (A, 21.0, "pass", "success", 70.0),
    )
    assert label_phases(acts) == [
        P.ATTACK,
        P.DEFENCE,
        P.TRANSITION_TO_ATTACK,
        P.BUILD_UP,
        P.ATTACK,
    ]


def test_counter_press_vs_settled_defence() -> None:
    acts = _seq(
        (H, 0.0, "pass"),
        (A, 5.0, "interception"),  # A topu kazandı (açık oyun)
        (H, 8.0, "foul", "fail"),  # A possession'ı 3 sn → karşı-pres
        (A, 9.0, "pass"),
        (H, 30.0, "tackle", "fail"),  # A possession'ı 25 sn → yerleşik savunma
        (H, 31.0, "tackle"),  # H topu kazandı; A possession'ı 26 sn → savunma
    )
    phases = label_phases(acts)
    assert phases[2] is P.TRANSITION_TO_DEFENCE
    assert phases[4] is P.DEFENCE
    assert phases[5] is P.DEFENCE


def test_quick_regain_is_counter_press() -> None:
    acts = _seq(
        (H, 0.0, "pass"),
        (A, 5.0, "interception"),
        (H, 9.0, "tackle"),  # A possession'ı 4 sn önce kazanılmıştı → karşı-pres
        (H, 25.0, "pass", "success", 30.0),
    )
    assert label_phases(acts)[2:] == [P.TRANSITION_TO_DEFENCE, P.BUILD_UP]


def test_rules_are_parameters() -> None:
    acts = _seq((H, 0.0, "pass"), (A, 5.0, "interception"), (A, 12.0, "pass", "success", 40.0))
    assert label_phases(acts)[2] is P.BUILD_UP  # varsayılan pencere 5 sn
    assert label_phases(acts, PhaseRules(transition_seconds=10.0))[2] is P.TRANSITION_TO_ATTACK


def test_uncontrolled_touch_does_not_switch_possession() -> None:
    """Rakibin tek başarısız dokunuşundan sonra top hemen geri dönerse possession sürer."""
    acts = _seq(
        (H, 0.0, "pass", "fail"),
        (A, 1.0, "clearance", "fail"),  # kontrolsüz; top H'ye döner
        (H, 2.0, "pass"),
        (A, 3.0, "pass", "fail"),  # kontrolsüz; ardından H taç atar
        (H, 9.0, "throw_in"),
        (H, 10.0, "pass", "fail"),
        (A, 11.0, "pass", "fail"),  # sonrasında yine A oynuyor → A kontrol etti
        (A, 12.0, "pass"),
    )
    assert _ids(acts) == [0, 0, 0, 0, 1, 1, 2, 2]
    assert label_phases(acts)[1] is P.DEFENCE


def test_enrich_match_sets_fields_and_is_registered() -> None:
    match = Match(match_id="m1", competition_id="c", season_id="s", home_team_id=H, away_team_id=A)
    acts = _seq((H, 0.0, "pass"), (A, 4.0, "interception"))
    md = MatchData(match=match, capabilities=frozenset({Capability.EVENTS}), actions=tuple(acts))
    out = enrich_match(md)
    assert [(a.possession_id, a.phase) for a in out.actions] == [(0, P.ATTACK), (1, P.DEFENCE)]
    entry = enrichers.get("possession_phase")
    assert entry.obj is enrich_match and entry.version == "1.0.0"
    assert entry.requires == frozenset({Capability.EVENTS})
