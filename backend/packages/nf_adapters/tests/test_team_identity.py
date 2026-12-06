import re

from nf_adapters.wyscout.team_identity import TeamIdentity, identity_for, team_identities

# 3 ligin (İngiltere, Almanya, İspanya 2017/18) profili olan takımları.
ENGLAND = [1659, 1609, 1651, 1646, 1610, 1628, 1623, 1673, 1631, 1612,
           1625, 1611, 1613, 1619, 1639, 10531, 1624, 1644, 1627, 1633]  # fmt: skip
GERMANY = [2481, 2446, 2444, 2447, 2454, 2462, 2453, 2450, 2455, 2457,
           2482, 2463, 2460, 2975, 2449, 2445, 2443, 2451]  # fmt: skip
SPAIN = [678, 679, 676, 692, 696, 677, 701, 691, 698, 756,
         714, 712, 695, 683, 684, 675, 687, 680, 674, 682]  # fmt: skip


def test_every_profiled_team_has_identity() -> None:
    ids = team_identities()
    expected = {f"wyscout:{t}" for t in ENGLAND + GERMANY + SPAIN}
    assert expected <= set(ids)
    assert len(expected) == 58


def test_codes_unique_and_colors_valid() -> None:
    ids = team_identities()
    codes = [i.code for i in ids.values()]
    assert len(codes) == len(set(codes))
    for i in ids.values():
        assert re.fullmatch(r"[A-Z0-9]{3}", i.code)
        assert re.fullmatch(r"#[0-9a-f]{6}", i.primary_color)
        assert re.fullmatch(r"#[0-9a-f]{6}", i.secondary_color)


def test_known_identity() -> None:
    assert identity_for("wyscout:1612", "Liverpool") == TeamIdentity(
        code="LIV", primary_color="#c8102e", secondary_color="#ffffff"
    )


def test_fallback_is_deterministic_ascii() -> None:
    a = identity_for("x:1", "Köln Süd")
    b = identity_for("x:2", "Köln Süd")
    assert a == b
    assert a.code == "KOL"
    assert re.fullmatch(r"#[0-9a-f]{6}", a.primary_color)
    assert identity_for("x:3", "Another Club").primary_color != a.primary_color


def test_fallback_short_name() -> None:
    assert identity_for("x:4", "Ab").code == "AB"
