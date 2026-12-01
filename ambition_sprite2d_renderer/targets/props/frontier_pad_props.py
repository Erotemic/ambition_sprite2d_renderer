"""The loading walks at Pad Three. Its service steps are the room's
Structure cells."""

from __future__ import annotations

from ._district_props import Piece, targets
from ._town_kit import box
from .frontier_props import (
    HAZARD, NEON_TEAL, STEEL, STEEL_DARK, STEEL_LIGHT, MACHINE_INK,
    PAL, machine_panel, machine_bolts,
)


STREET = 640


def weighing_scale(c, _kit):
    """The industrial scale beside the arrivals booth: its deck and the
    loading walks are the room's cells, with Structure posts and railings."""
    # The Structure ledge at y576 is above this prop's frame. Bring the
    # scale's own deck up to the frame edge to meet its supporting cells.
    c.put(c.mask(box(552,584,632,STREET)),MACHINE_INK)
    c.put(c.mask(box(555,587,629,STREET-3)),(80,111,119))
    c.put(c.mask(box(555,STREET-9,629,STREET-3)),STEEL_DARK)
    # Fitted load platform, with load cells and tread bars below the ledge.
    c.put(c.mask(box(548,580,636,589)),MACHINE_INK)
    c.put(c.mask(box(549,580,635,583)),STEEL_LIGHT)
    c.put(c.mask(lambda p:[p.rect(x,583,x+2,587) for x in range(551,634,6)]),STEEL)
    machine_bolts(c,[(x,y) for x in (559,625) for y in (593,STREET-7)],1.3)
    # Instrument face: illuminated segment display, control buttons and vent.
    machine_panel(c,565,598,619,620,(51,67,68),bolts=False)
    c.put(c.mask(box(569,602,602,615)),(29,44,42))
    c.put(c.mask(lambda p:[p.rect(x,606,x+2,611) for x in (573,579,585,591)]),NEON_TEAL)
    c.put(c.mask(lambda p:(p.ellipse(610,605,2.5),p.ellipse(610,613,2.5))),STEEL_DARK)
    c.put(c.mask(lambda p:p.ellipse(610,605,1.4)),HAZARD)
    c.put(c.mask(lambda p:p.ellipse(610,613,1.4)),NEON_TEAL)
    c.put(c.mask(lambda p:[p.rect(x,625,x+3,628) for x in range(568,617,6)]),MACHINE_INK)


TARGETS = targets({
    "frontier_pad_weighing_scale": Piece((548, 580, 636, 642), weighing_scale),
}, PAL)
