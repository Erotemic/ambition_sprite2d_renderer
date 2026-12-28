"""The items that the people of history hold (``chargen/toon/heirlooms.py``).

The far end points to the right, and the hand is at the ``grip`` pivot
(``held_item_art.ron`` states the same place as a part of the length).
"""

from __future__ import annotations

from ...authoring.toon_pen import Toon
from ...chargen.toon.heirlooms import HELD, THINGS, extent, item_name
from ...chargen.toon.stage import COOL, INK, WARM
from .art_props import _publisher

#: Pixels for one centimetre.
SCALE = 2.5


def _target(person: str) -> dict:
    x0, x1, half = extent(person)
    size = round((x1 - x0) * SCALE), round(2 * half * SCALE)

    def draw(*_):
        pen = Toon(INK, COOL, WARM)
        THINGS[item_name(person)](pen, lambda s, w: (s, w), 1.0)
        return pen.image(x0, -half, x1 - x0, 2 * half, size)
    return _publisher(item_name(person), HELD[person][1], [("idle", 1, 1000)], size, draw, {"grip": (-x0 * SCALE, half * SCALE)}, "Pickup", ["held"])


TARGETS = {item_name(person): _target(person) for person in HELD}

__all__ = ["SCALE", "TARGETS"]
