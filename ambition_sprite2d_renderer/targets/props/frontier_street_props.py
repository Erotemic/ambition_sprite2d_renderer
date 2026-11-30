"""The service walks from Bell's Livery to the water tower."""

from __future__ import annotations

from ._district_props import Piece, targets
from .frontier_props import HULL_ORANGE, PAL, PLANK, PLANK_LIGHT, STEEL_DARK, crate, deck_edge


def tower_pump_pipe(canvas, _kit):
    """The pump pipe down from the water tower's walks: the walks are the
    room's cells, and their posts and railings are Structure cells."""
    pipe = [(1440, 419), (1484, 423), (1560, 423), (1578, 442),
            (1578, 518), (1606, 542), (1606, 608)]
    canvas.put(canvas.mask(lambda pen: pen.line(pipe, 9)), STEEL_DARK)
    canvas.put(canvas.mask(lambda pen: pen.line(pipe, 4)), HULL_ORANGE)


def boardwalk_crate(canvas, _kit):
    """The crate on the boardwalk under the water tower: its top is a walk."""
    crate(canvas, 1620, 544, 1708, 608, PLANK)
    deck_edge(canvas, 1616, 1712, 544, PLANK_LIGHT)


TARGETS = targets({
    "frontier_water_tower_pump_pipe": Piece((1432, 412, 1614, 612), tower_pump_pipe),
    "frontier_boardwalk_crate": Piece((1612, 538, 1716, 612), boardwalk_crate),
}, PAL)
