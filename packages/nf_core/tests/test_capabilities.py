from nf_core import Capability, missing_capabilities


def test_capability_values_are_stable_strings() -> None:
    assert Capability.EVENTS == "events"
    assert Capability("freeze_frames") is Capability.FREEZE_FRAMES


def test_missing_capabilities_none_missing() -> None:
    got = missing_capabilities([Capability.EVENTS], [Capability.EVENTS, Capability.LINEUPS])
    assert got == frozenset()


def test_missing_capabilities_reports_gap() -> None:
    got = missing_capabilities([Capability.EVENTS, Capability.TRACKING], [Capability.EVENTS])
    assert got == frozenset({Capability.TRACKING})
