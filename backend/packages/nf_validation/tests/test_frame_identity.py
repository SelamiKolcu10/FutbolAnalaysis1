from nf_core import Action, Appearance, Capability, FreezeFramePlayer, Match, MatchData
from nf_validation.frame_identity import (
    FrameLabel,
    IdentityScore,
    actor_labels,
    offball_labels,
    score,
)

H, A = "t1", "t2"
MATCH = Match(match_id="m1", competition_id="c", season_id="s", home_team_id=H, away_team_id=A)
CAPS = frozenset({Capability.EVENTS, Capability.LINEUPS, Capability.FREEZE_FRAMES})


def _act(aid: int, player: str, team: str, x: float, y: float, t: float, period: int = 1) -> Action:
    return Action(
        action_id=aid,
        match_id="m1",
        period_id=period,
        time_seconds=t,
        team_id=team,
        player_id=player,
        action_type="pass",
        result="success",
        bodypart="foot",
        start_x=x,
        start_y=y,
        end_x=x,
        end_y=y,
    )


def _row(
    aid: int,
    teammate: bool,
    x: float,
    y: float,
    *,
    actor: bool = False,
    keeper: bool = False,
    pid: str | None = None,
) -> FreezeFramePlayer:
    return FreezeFramePlayer(
        match_id="m1",
        action_id=aid,
        teammate=teammate,
        actor=actor,
        keeper=keeper,
        x=x,
        y=y,
        player_id=pid,
    )


def _app(pid: str, team: str, pos: str = "MD", m_in: int = 0, m_out: int = 90) -> Appearance:
    return Appearance(
        match_id="m1",
        team_id=team,
        player_id=pid,
        is_starter=True,
        minute_in=m_in,
        minute_out=m_out,
        position=pos,
    )


APPS = (
    _app("g1", H, "GK"),
    _app("a", H),
    _app("b", H),
    _app("e", H),
    _app("g2", A, "GK"),
    _app("c", A),
    _app("d", A),
)


def _md(actions: list[Action], frames: list[FreezeFramePlayer]) -> MatchData:
    return MatchData(
        match=MATCH,
        capabilities=CAPS,
        appearances=APPS,
        actions=tuple(actions),
        freeze_frames=tuple(frames),
    )


def test_next_actor_close_to_unique_row_labels_it() -> None:
    actions = [_act(0, "a", H, 20, 10, 100.0), _act(1, "b", H, 50, 30, 100.8)]
    frames = [
        _row(0, True, 20, 10, actor=True),
        _row(0, True, 51, 31),  # b'nin 1. aksiyon başlangıcına 1,4 m → etiket
        _row(0, True, 70, 50),
    ]
    assert offball_labels(_md(actions, frames)) == [FrameLabel(0, 1, "b")]


def test_opponent_next_actor_is_flipped_into_frame() -> None:
    actions = [_act(0, "a", H, 20, 10, 100.0), _act(1, "c", A, 30, 20, 100.5)]
    frames = [
        _row(0, True, 20, 10, actor=True),
        _row(0, False, 105 - 30, 68 - 20),  # c, a'nın çerçevesinde
        _row(0, True, 105 - 30, 68 - 21),  # takım arkadaşı yakında ama başka taraf
    ]
    assert offball_labels(_md(actions, frames)) == [FrameLabel(0, 1, "c")]


def test_no_label_when_ambiguous_far_late_same_player_or_keeper() -> None:
    base = [_row(0, True, 20, 10, actor=True)]
    cases = [
        # ikinci en yakın satır 5 m'den yakın → belirsiz
        ([_act(1, "b", H, 50, 30, 100.5)], [_row(0, True, 50, 30), _row(0, True, 53, 30)]),
        # en yakın satır 2 m'den uzak
        ([_act(1, "b", H, 50, 30, 100.5)], [_row(0, True, 54, 30)]),
        # 1 sn'den geç
        ([_act(1, "b", H, 50, 30, 101.5)], [_row(0, True, 50, 30)]),
        # aynı oyuncu (aktör çapası zaten)
        ([_act(1, "a", H, 50, 30, 100.5)], [_row(0, True, 50, 30)]),
        # en yakın satır kaleci (çapa, çıkarım değil)
        ([_act(1, "g1", H, 5, 34, 100.5)], [_row(0, True, 5, 34, keeper=True)]),
        # farklı dönem
        ([_act(1, "b", H, 50, 30, 0.5, period=2)], [_row(0, True, 50, 30)]),
    ]
    for nxt, rows in cases:
        md = _md([_act(0, "a", H, 20, 10, 100.0), *nxt], base + rows)
        assert offball_labels(md) == []


def test_actor_labels_skip_keeper_actor() -> None:
    actions = [_act(0, "a", H, 20, 10, 1.0), _act(1, "g1", H, 5, 34, 2.0)]
    frames = [
        _row(0, True, 70, 50),
        _row(0, True, 20, 10, actor=True),
        _row(1, True, 5, 34, actor=True, keeper=True),
    ]
    assert actor_labels(_md(actions, frames)) == [FrameLabel(0, 1, "a")]


def test_score_accuracy_and_random_baseline() -> None:
    actions = [_act(0, "a", H, 20, 10, 60.0)]
    frames = [
        _row(0, True, 20, 10, actor=True, pid="a"),
        _row(0, True, 50, 30, pid="b"),
        _row(0, True, 70, 50, pid="e"),
        _row(0, False, 30, 30, pid=None),
    ]
    md = _md(actions, frames)
    labels = [FrameLabel(0, 1, "b"), FrameLabel(0, 2, "b"), FrameLabel(0, 3, "c")]
    s = score(md, labels, minutes={0: 1.0})
    assert (s.n, s.correct, s.unknown) == (3, 1, 1)
    assert s.accuracy == 1 / 3
    # H: alan oyuncusu a, b, e; aktör çapası a → havuz 2. A: c, d → havuz 2
    assert s.random_baseline == 0.5
    assert (s + IdentityScore()).n == 3
