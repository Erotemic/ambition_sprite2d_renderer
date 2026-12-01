"""Round preview recipes for the side-view cast."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from importlib import import_module
from threading import RLock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .._round_cast import Round


class RoundLooks(Mapping[str, "Round"]):
    """Build a round preview once when a caller selects its look."""

    def __init__(self, factories: Mapping[str, Callable[[], Round]]):
        self._factories = dict(factories)
        self._looks: dict[str, Round] = {}
        self._lock = RLock()

    def __getitem__(self, name: str) -> Round:
        with self._lock:
            if name not in self._looks:
                self._looks[name] = self._factories[name]()
            return self._looks[name]

    def __iter__(self) -> Iterator[str]:
        return iter(self._factories)

    def __len__(self) -> int:
        return len(self._factories)

    def __contains__(self, name: object) -> bool:
        return name in self._factories


def round_preview(package: str, character: str, *, looks: RoundLooks | None = None):
    """Load the round recipe when the caller reads `ROUND`."""
    def get_attribute(name: str):
        if name == "ROUND":
            if looks is not None:
                return looks[character]
            return import_module(f"{package}._round_looks.{character}").ROUND
        raise AttributeError(f"module {package + '.' + character!r} has no attribute {name!r}")

    return get_attribute
