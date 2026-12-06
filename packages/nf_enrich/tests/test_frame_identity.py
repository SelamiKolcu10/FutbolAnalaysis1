from nf_core import (
    Action,
    Appearance,
    Capability,
    FreezeFramePlayer,
    Match,
    MatchData,
    Phase,
)
from nf_enrich.frame_identity import (
    IdentityVariant,
    expanded_minutes,
    identify_frames,
)
from nf_enrich.registry import enrichers

H, A = "t1", "t2"
MATCH = Match(match_id="m1", competition_id="c", season_id="s", home_team_id=H, away_team_id=A)
CAPS = frozenset({Capability.EVENTS, Capability.LINEUPS, Capability.FREEZE_FRAMES})

# (oyuncu, takım, mevki, giriş, çıkış)
LINEUP = [
    ("g1", H, "GK", 0, 90),
    ("a", H, "DF", 0, 90),
    ("b", H, "MD", 0, 90),
    ("e", H, "FW", 0, 60),
    ("s", H, "FW", 60, 90),  # e'nin yerine 60. dakikada
    ("g2", A, "GK", 0, 90),
    ("c", A, "DF", 0, 90),
    ("d", A, "FW", 0, 90),
]


def _app(pid: str, team: str, pos: str, m_in: int, m_out: int) -> Appearance:
    return Appearance(
        match_id="m1",
        team_id=team,
        player_id=pid,
        is_starter=m_in == 0,
        minute_in=m_in,
        minute_out=m_out,
        position=pos,
    )


class _Builder:
    def __init__(self) -> None:
        self.actions: list[Action] = []
        self.frames: list[FreezeFramePlayer] = []
        self.t = 0.0

    def act(
        self,
        player: str,
        team: str,
        x: float,
        y: float,
        *,
        phase: Phase | None = None,
        t: float | None = None,
        period: int = 1,
    ) -> int:
        self.t = t if t is not None else self.t + 10.0
        aid = len(self.actions)
        self.actions.append(
            Action(
                action_id=aid,
                match_id="m1",
                period_id=period,
                time_seconds=self.t,
                team_id=team,
                player_id=player,
                action_type="pass",
                result="success",
                bodypart="foot",
                start_x=x,
                start_y=y,
                end_x=x,
                end_y=y,
                phase=phase,
            )
        )
        return aid

    def frame(self, aid: int, *rows: tuple[bool, bool, bool, float, float]) -> None:
        """rows: (teammate, actor, keeper, x, y) — aktör takımının çerçevesinde."""
        for teammate, actor, keeper, x, y in rows:
            self.frames.append(
                FreezeFramePlayer(
                    match_id="m1",
                    action_id=aid,
                    teammate=teammate,
                    actor=actor,
                    keeper=keeper,
                    x=x,
                    y=y,
                )
            )

    def build(self) -> MatchData:
        return MatchData(
            match=MATCH,
            capabilities=CAPS,
            appearances=tuple(_app(*row) for row in LINEUP),
            actions=tuple(self.actions),
            freeze_frames=tuple(self.frames),
        )


def _priors(b: _Builder) -> None:
    """Her oyuncuya kendi bölgesinde birkaç aksiyon (kendi takımının çerçevesinde)."""
    spots = {
        "a": (20.0, 10.0),
        "b": (60.0, 30.0),
        "e": (75.0, 30.0),
        "c": (30.0, 20.0),
        "d": (70.0, 50.0),
        "g1": (5.0, 34.0),
        "g2": (5.0, 34.0),
    }
    team = {p: t for p, t, *_ in LINEUP}
    for _ in range(3):
        for pid, (x, y) in spots.items():
            b.act(pid, team[pid], x, y)


def _ids(md: MatchData, aid: int) -> list[str | None]:
    return [f.player_id for f in md.freeze_frames if f.action_id == aid]


def test_registered_with_requirements() -> None:
    entry = enrichers.get("frame_identity")
    assert entry.requires == {Capability.EVENTS, Capability.LINEUPS, Capability.FREEZE_FRAMES}


def test_anchors_and_inferred_teammates_and_flipped_opponents() -> None:
    b = _Builder()
    _priors(b)
    aid = b.act("a", H, 20.0, 10.0)
    b.frame(
        aid,
        (True, True, False, 20.0, 10.0),  # aktör → a
        (True, False, True, 5.0, 34.0),  # kendi kalecisi → g1
        (True, False, False, 61.0, 31.0),  # → b
        (False, False, False, 105 - 30.0, 68 - 20.0),  # rakip çerçevesinde (30, 20) → c
        (False, False, True, 100.0, 34.0),  # rakip kaleci → g2
    )
    md = identify_frames(b.build())
    assert _ids(md, aid) == ["a", "g1", "b", "c", "g2"]


def test_infer_false_writes_only_anchors() -> None:
    b = _Builder()
    _priors(b)
    aid = b.act("a", H, 20.0, 10.0)
    b.frame(aid, (True, True, False, 20.0, 10.0), (True, False, False, 61.0, 31.0))
    md = identify_frames(b.build(), infer=False)
    assert _ids(md, aid) == ["a", None]


def test_hidden_actor_is_inferred_like_any_row() -> None:
    b = _Builder()
    _priors(b)
    aid = b.act("b", H, 22.0, 11.0)  # b, a'nın bölgesinde: gizlenince a'ya atanır
    b.frame(aid, (True, True, False, 22.0, 11.0))
    assert _ids(identify_frames(b.build()), aid) == ["b"]
    assert _ids(identify_frames(b.build(), anchor_actor=False), aid) == ["a"]


def test_only_players_on_pitch_are_candidates() -> None:
    b = _Builder()
    _priors(b)
    b.act("s", H, 75.0, 30.0, t=65 * 60.0)  # s'nin öncülü e ile aynı yer
    early = b.act("a", H, 20.0, 10.0, t=10 * 60.0 + 1)
    late = b.act("a", H, 20.0, 10.0, t=70 * 60.0)
    for aid in (early, late):
        b.frame(aid, (True, True, False, 20.0, 10.0), (True, False, False, 75.0, 30.0))
    md = identify_frames(b.build())
    assert _ids(md, early) == ["a", "e"]
    assert _ids(md, late) == ["a", "s"]


def test_out_of_possession_priors_used_when_actor_defends() -> None:
    b = _Builder()
    _priors(b)
    for _ in range(5):  # b savunmada geride, e savunmada önde
        b.act("b", H, 40.0, 34.0, phase=Phase.DEFENCE)
        b.act("e", H, 70.0, 34.0, phase=Phase.DEFENCE)
    aid = b.act("a", H, 20.0, 10.0, phase=Phase.DEFENCE)
    b.frame(aid, (True, True, False, 20.0, 10.0), (True, False, False, 42.0, 34.0))
    assert _ids(identify_frames(b.build()), aid) == ["a", "b"]


def test_shift_variant_follows_team_translation() -> None:
    b = _Builder()
    _priors(b)
    aid = b.act("a", H, 32.0, 10.0)  # aktör öncülünden 12 m ileride → takım ötelenmiş
    b.frame(aid, (True, True, False, 32.0, 10.0), (True, False, False, 72.0, 30.0))
    md = b.build()
    assert _ids(identify_frames(md, IdentityVariant.PRIOR), aid) == ["a", "e"]
    assert _ids(identify_frames(md, IdentityVariant.PRIOR_SHIFT), aid) == ["a", "b"]


def test_more_rows_than_candidates_leaves_extra_unknown() -> None:
    b = _Builder()
    _priors(b)
    aid = b.act("a", H, 20.0, 10.0)
    b.frame(
        aid,
        (True, True, False, 20.0, 10.0),
        (True, False, False, 60.0, 30.0),
        (True, False, False, 75.0, 30.0),
        (True, False, False, 90.0, 60.0),  # e, b ve a zaten atanmış; aday kalmadı
    )
    assert _ids(identify_frames(b.build()), aid) == ["a", "b", "e", None]


def test_expanded_minutes_add_previous_period_length() -> None:
    b = _Builder()
    b.act("a", H, 20.0, 10.0, t=47 * 60.0, period=1)  # ilk yarı 47 dk sürdü
    b.act("a", H, 20.0, 10.0, t=60.0, period=2)
    minutes = expanded_minutes(b.actions)
    assert minutes[0] == 47.0
    assert minutes[1] == 48.0


def test_track_variant_follows_recent_position() -> None:
    b = _Builder()
    _priors(b)
    first = b.act("b", H, 70.0, 30.0, t=500.0)  # b öncülünden ileride görüldü
    b.frame(first, (True, True, False, 70.0, 30.0))
    second = b.act("a", H, 20.0, 10.0, t=500.2)  # 0,2 sn sonra: satır hâlâ b
    b.frame(second, (True, True, False, 20.0, 10.0), (True, False, False, 71.0, 30.0))
    md = b.build()
    assert _ids(identify_frames(md, IdentityVariant.PRIOR_SHIFT), second) == ["a", "e"]
    assert _ids(identify_frames(md, IdentityVariant.TRACK), second) == ["a", "b"]


def test_keeper_actor_listed_after_keeper_row_is_not_duplicated() -> None:
    b = _Builder()
    _priors(b)
    aid = b.act("g1", H, 6.0, 34.0)  # kaleci aktör; sağlayıcı kaleci satırını ayrıca vermiş
    b.frame(aid, (True, False, True, 5.0, 34.0), (True, True, False, 6.0, 34.0))
    assert _ids(identify_frames(b.build()), aid) == [None, "g1"]


def test_duplicate_actor_rows_anchor_only_the_nearest() -> None:
    b = _Builder()
    _priors(b)
    aid = b.act("a", H, 20.0, 10.0)
    b.frame(aid, (True, True, False, 60.0, 30.0), (True, True, False, 20.5, 10.0))
    assert _ids(identify_frames(b.build()), aid) == [None, "a"]
