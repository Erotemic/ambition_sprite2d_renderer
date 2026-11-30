"""Draw the telescope and display on the viewing walk along the observation
deck window: the walk itself is cells and a SurfaceChain."""

from __future__ import annotations

from ._district_props import Piece, targets
from ._town_kit import box
from .orbital_station import AMBER, CYAN, HULL, HULL_LIGHT, INK, STEEL, STEEL_DARK, STEEL_LIGHT

FLOOR = 704
PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}


def scope(c):
    c.put(c.mask(box(814, 549, 826, 584)), STEEL_DARK)
    c.put(c.mask(box(803, 579, 837, 584)), STEEL_LIGHT)
    c.put(c.mask(lambda p: p.line([(802, 560), (840, 531)], 14)), STEEL)
    c.put(c.mask(lambda p: p.line([(805, 556), (839, 530)], 3)), STEEL_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(802, 560, 6, 8)), INK)
    c.put(c.mask(lambda p: p.ellipse(841, 530, 7, 8)), STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(843, 529, 4.2, 5.5)), CYAN)


def viewing_scope(c, _):
    """The telescope on the viewing walk, the display under its flat deck and
    the bench: the walk is its SurfaceChain, with Structure posts."""
    for x in (778, 849):
        c.put(c.mask(box(x, 665, x + 5, FLOOR)), STEEL_DARK)
    c.put(c.mask(box(768, 656, 864, 668)), STEEL_DARK)
    c.put(c.mask(box(768, 656, 864, 659)), STEEL_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, 664, 1.4) for x in (781, 816, 851)]), AMBER)
    c.put(c.mask(box(727, 597, 920, 637)), STEEL)
    c.put(c.mask(box(731, 601, 916, 633)), (27, 44, 54))
    c.put(c.mask(lambda p: [p.ellipse(x, 605, 1.8) for x in (736, 911)]), AMBER)
    scope(c)


TARGETS = targets({
    "orbital_viewing_scope": Piece((722, 524, 926, FLOOR), viewing_scope),
}, PAL)
