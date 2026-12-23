"""Publish the animated pictures in the Museum of Superseded Things."""

from ...museum import EXHIBITS
from ...museum.morning import EXHIBITS as MORNING
from ...museum.wing import EXHIBITS as WING
from ...museum.procession import EXHIBITS as PROCESSION
from .art_props import _publisher

TARGETS = {
    key: _publisher(
        key,
        title,
        [("idle", count, ms)],
        size,
        draw,
        {"middle": (size[0] / 2, size[1] / 2)},
        "Scenery",
        ["prop", "art", "museum"],
    )
    for key, (title, count, ms, size, draw) in (EXHIBITS | PROCESSION | MORNING | WING).items()
}
