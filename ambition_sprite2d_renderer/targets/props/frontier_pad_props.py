"""The loading walks at Pad Three. Its service steps are the room's
Structure cells."""

from __future__ import annotations

from ._district_props import Piece, targets
from ._town_kit import box
from .frontier_props import (
    HAZARD, HULL, HULL_ORANGE, MACHINE_EDGE, MACHINE_INK, NEON_TEAL,
    PAL, STEEL_DARK, STEEL_LIGHT, deck_edge, girder, machine_bolts,
    machine_panel, x_brace,
)


STREET = 640


def loading_deck(c, left, right, top):
    """A steel deck whose upper surface is the authored ledge."""
    c.put(c.mask(box(left, top, right, top + 14)), MACHINE_INK)
    c.put(c.mask(box(left + 2, top + 3, right - 2, top + 10)), STEEL_DARK)
    c.put(c.mask(box(left + 2, top + 4, right - 2, top + 5.5)), MACHINE_EDGE)
    deck_edge(c, left, right, top, STEEL_LIGHT)
    machine_bolts(c, [(left + 9, top + 7), (right - 9, top + 7)], 1.5)
    c.put(c.mask(lambda p: [p.rect(x, top + 10, x + 4, top + 13)
                           for x in (left + 3, right - 7)]), HAZARD)


def loading_support(c, left, right, top, ground):
    """Braced trestle under the platform, not an additional walk surface."""
    xa, xb = left + 8, right - 8
    for x in (xa, xb):
        girder(c, x, top + 10, ground, 7)
        c.put(c.mask(box(x - 7, ground - 4, x + 7, ground)), MACHINE_INK)
    x_brace(c, xa, xb, top + 16, ground - 7, STEEL_DARK, 3.2)
    machine_bolts(c, [(x, y) for x in (xa, xb)
                      for y in (top + 17, ground - 7)], 1.2)


def loading_rail(c, left, right, top):
    """Rear rail with a clear route on both sides of the ledge."""
    xa, xb = left + 23, right - 18
    c.put(c.mask(lambda p: (p.line([(xa, top), (xa, top - 24),
                                     (xb, top - 24), (xb, top)], 3.6),
                            p.line([(xa, top - 12), (xb, top - 12)], 2))), STEEL_DARK)
    c.put(c.mask(box(xa + 2, top - 24, xb - 2, top - 22.5)), HULL)
    machine_bolts(c, [(xa, top - 3), (xb, top - 3)], 1.1)


def loading_walk(c, _kit):
    """Industrial scale and supported loading walks beside the arrivals booth."""
    # The weighing scale has its own platform, with a recessed indicator.
    machine_panel(c, 552, 584, 632, STREET, (77, 109, 119))
    machine_panel(c, 565, 598, 619, 620, (51, 67, 68), bolts=False)
    c.put(c.mask(box(572, 603, 600, 614)), (29, 44, 42))
    c.put(c.mask(lambda p: [p.rect(x, 606, x + 2, 611)
                           for x in (576, 581, 586, 591)]), NEON_TEAL)
    c.put(c.mask(lambda p: p.ellipse(610, 609, 2)), HAZARD)
    loading_deck(c, 544, 640, 576)
    # One deck stands on the apron; the other rests on the red cargo case.
    for left, right, top, ground in ((848, 976, 528, STREET),
                                     (1200, 1296, 512, 576)):
        loading_support(c, left, right, top, ground)
        loading_rail(c, left, right, top)
        loading_deck(c, left, right, top)


TARGETS = targets({
    "frontier_pad_loading_walk": Piece((530, 482, 1304, 642), loading_walk),
}, PAL)
