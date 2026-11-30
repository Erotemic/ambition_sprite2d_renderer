"""The loading walks at Pad Three. Its service steps are the room's
Structure cells."""

from __future__ import annotations

from ._district_props import Piece, targets
from ._town_kit import box
from .frontier_props import (
    HAZARD, NEON_TEAL,
    PAL, machine_panel,
)


STREET = 640


def weighing_scale(c, _kit):
    """The industrial scale beside the arrivals booth: its deck and the
    loading walks are the room's cells, with Structure posts and railings."""
    machine_panel(c, 552, 584, 632, STREET, (77, 109, 119))
    machine_panel(c, 565, 598, 619, 620, (51, 67, 68), bolts=False)
    c.put(c.mask(box(572, 603, 600, 614)), (29, 44, 42))
    c.put(c.mask(lambda p: [p.rect(x, 606, x + 2, 611)
                           for x in (576, 581, 586, 591)]), NEON_TEAL)
    c.put(c.mask(lambda p: p.ellipse(610, 609, 2)), HAZARD)


TARGETS = targets({
    "frontier_pad_weighing_scale": Piece((548, 580, 636, 642), weighing_scale),
}, PAL)
