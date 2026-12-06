"""Eklenti kayıt defteri: builder, metrik, motor ve adaptörler dekoratörle kaydolur."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from nf_core.capabilities import Capability


class RegistryError(Exception):
    pass


@dataclass(frozen=True)
class RegistryEntry[T]:
    name: str
    obj: T
    requires: frozenset[Capability]
    version: str


class Registry[T]:
    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._entries: dict[str, RegistryEntry[T]] = {}

    def register(
        self, name: str, *, requires: Iterable[Capability] = (), version: str = "0.1.0"
    ) -> Callable[[T], T]:
        def decorator(obj: T) -> T:
            if name in self._entries:
                raise RegistryError(f"{self.kind} '{name}' zaten kayıtlı")
            self._entries[name] = RegistryEntry(name, obj, frozenset(requires), version)
            return obj

        return decorator

    def get(self, name: str) -> RegistryEntry[T]:
        try:
            return self._entries[name]
        except KeyError:
            raise RegistryError(
                f"{self.kind} '{name}' bulunamadı. Kayıtlı: {self.names()}"
            ) from None

    def names(self) -> list[str]:
        return sorted(self._entries)

    def available(self, capabilities: Iterable[Capability]) -> list[str]:
        caps = frozenset(capabilities)
        return [n for n in self.names() if self._entries[n].requires <= caps]

    def unavailable(self, capabilities: Iterable[Capability]) -> dict[str, frozenset[Capability]]:
        caps = frozenset(capabilities)
        return {
            n: self._entries[n].requires - caps
            for n in self.names()
            if not self._entries[n].requires <= caps
        }
