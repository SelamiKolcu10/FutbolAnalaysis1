from collections.abc import Callable

import pytest

from nf_core import Capability, Registry, RegistryError


def _registry() -> Registry[Callable[[], str]]:
    return Registry[Callable[[], str]]("builder")


def test_register_and_get() -> None:
    reg = _registry()

    @reg.register("pass_network", requires={Capability.EVENTS}, version="1.2.0")
    def build() -> str:
        return "ok"

    entry = reg.get("pass_network")
    assert entry.obj is build and entry.obj() == "ok"
    assert entry.requires == frozenset({Capability.EVENTS})
    assert entry.version == "1.2.0"


def test_duplicate_name_rejected() -> None:
    reg = _registry()
    reg.register("a")(lambda: "1")
    with pytest.raises(RegistryError, match="zaten kayıtlı"):
        reg.register("a")(lambda: "2")


def test_unknown_name_lists_known() -> None:
    reg = _registry()
    reg.register("a")(lambda: "1")
    with pytest.raises(RegistryError, match=r"\['a'\]"):
        reg.get("b")


def test_available_filters_by_capability() -> None:
    reg = _registry()
    reg.register("pass_network", requires={Capability.EVENTS})(lambda: "")
    cover_requires = {Capability.EVENTS, Capability.FREEZE_FRAMES}
    reg.register("cover_network", requires=cover_requires)(lambda: "")

    caps = {Capability.EVENTS, Capability.LINEUPS}
    assert reg.names() == ["cover_network", "pass_network"]
    assert reg.available(caps) == ["pass_network"]
    assert reg.unavailable(caps) == {"cover_network": frozenset({Capability.FREEZE_FRAMES})}
