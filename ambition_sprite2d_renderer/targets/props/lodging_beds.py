"""The plain beds of a lodging: a folding cot, and a futon on the floor.

A bed for the people of a town who lodge where they work: the sail loft, the
livery, the dojo, the lecture hall. Each is a side view with the head at the
left, and its contacts tell the game where a sleeper stands, puts its head
and points its feet.

- `lodging_cot_{canvas,slate,rust,plum,moss}`: 104 x 42.
- `lodging_futon_{indigo,rose}`: 112 x 20.
"""

from __future__ import annotations

from functools import partial
from typing import Dict

from ._district_props import INK, Piece, targets
from ._town_kit import box, mix, scale

ASH = (168, 124, 80)
TICKING = (232, 224, 204)
WHITE = (246, 242, 232)

#: The blanket, and the stripe in it.
BLANKETS = {
    "canvas": ((196, 176, 136), (150, 62, 54)),
    "slate": ((92, 108, 130), (206, 200, 180)),
    "rust": ((168, 88, 56), (232, 190, 120)),
    "plum": ((112, 66, 98), (214, 180, 150)),
    "moss": ((96, 116, 74), (222, 206, 154)),
}
QUILTS = {"indigo": ((58, 78, 128), (222, 226, 232)), "rose": ((178, 88, 104), (246, 224, 214))}


def _pillow(c, x, y, w=22.0, h=8.0):
    c.put(c.mask(lambda p: p.ellipse(x, y, w / 2, h / 2)), scale(TICKING, .86))
    c.put(c.mask(lambda p: p.ellipse(x, y - .7, w / 2 - .8, h / 2 - .9)), WHITE)
    c.put(c.mask(lambda p: p.line([(x - 5, y + 1), (x, y - .2), (x + 5, y + 1)], .7)), scale(TICKING, .8))


def _blanket(c, pts, colour, stripe, x0, x1, top, bottom):
    """The cloth in `pts`, with a stripe near each end and its folds."""
    cloth = c.mask(lambda p: p.poly(pts))
    c.paint(cloth, c.ramp([(top, scale(colour, 1.18)), ((top + bottom) / 2, colour), (bottom, scale(colour, .7))]))
    for x in (x0 + 9, x1 - 13):
        c.put(c.mask(box(x, top - 3, x + 4, bottom + 3)) * cloth, stripe, .85)
    for x in range(int(x0) + 20, int(x1) - 14, 12):
        c.put(c.mask(lambda p, x=x: p.line([(x, top + 3), (x + 1.4, bottom)], .9)) * cloth, scale(colour, .66), .6)
    # The sheet, turned back over the blanket.
    c.put(c.mask(box(x0, top - 3, x0 + 6, bottom + 3)) * cloth, WHITE)


def cot(c, _k, *, kind: str):
    """104 x 42: ash legs that fold, a rail, a thin mattress, a blanket."""
    colour, stripe = BLANKETS[kind]
    for x0, x1 in ((12, 30), (30, 12), (74, 92), (92, 74)):
        c.put(c.mask(lambda p, x0=x0, x1=x1: p.line([(x0, 25), (x1, 40.2)], 3.0)), scale(ASH, .74 if x0 > x1 else .95))
    for x in (21, 83):
        c.put(c.mask(lambda p, x=x: p.ellipse(x, 33, 1.4, 1.4)), (74, 70, 72))
    c.put(c.mask(box(2, 22, 102, 27)), ASH)
    c.put(c.mask(box(2, 22, 102, 23.2)), mix(ASH, WHITE, .4))
    c.put(c.mask(lambda p: (p.rect(5, 15, 99, 22.4), p.ellipse(5, 18.7, 2.4, 3.7), p.ellipse(99, 18.7, 2.4, 3.7))), TICKING)
    for x in range(8, 36, 5):
        c.put(c.mask(box(x, 16, x + 1.2, 22.2)), (124, 138, 164), .7)
    _pillow(c, 17, 13.4)
    _blanket(c, [(33, 14), (60, 12.8), (99, 13.8), (101.4, 17), (101.4, 27.6), (90, 29), (76, 27.8), (62, 29), (47, 27.8), (33, 28.8)],
             colour, stripe, 33, 101, 14, 28)


def futon(c, _k, *, kind: str):
    """112 x 20: a futon laid out on the mats, and its quilt."""
    colour, stripe = QUILTS[kind]
    c.put(c.mask(lambda p: (p.rect(4, 11, 108, 20), p.ellipse(4, 15.5, 3, 4.5), p.ellipse(108, 15.5, 3, 4.5))), TICKING)
    c.put(c.mask(box(4, 17.6, 108, 20)), scale(TICKING, .78))
    _pillow(c, 19, 8.8, 24, 8)
    _blanket(c, [(36, 9.6), (62, 7.8), (100, 8.4), (111, 12), (111.4, 19.4), (96, 20), (36, 20)], colour, stripe, 36, 111, 9, 20)
    # Its pattern: small rings, as of rain on water.
    cloth = c.mask(box(58, 9.5, 96, 18.6))
    for i in range(5):
        c.put(c.mask(lambda p, i=i: p.ring(62 + i * 8, 12.2 + (i % 2) * 3.4, 1.8, .7)) * cloth, stripe, .8)


COT_CONTACTS = (("approach", (52, 42)), ("pillow", (18, 12)), ("foot", (94, 13)))
FUTON_CONTACTS = (("approach", (54, 20)), ("pillow", (20, 7)), ("foot", (102, 9)))

PIECES: Dict[str, Piece] = {
    **{f"lodging_cot_{kind}": Piece.foreground((0, 0, 104, 42), partial(cot, kind=kind), contacts=COT_CONTACTS, ink=INK) for kind in BLANKETS},
    **{f"lodging_futon_{kind}": Piece.foreground((0, 0, 112, 20), partial(futon, kind=kind), contacts=FUTON_CONTACTS, ink=INK) for kind in QUILTS},
}

TARGETS = targets(PIECES, {})

__all__ = ["PIECES", "TARGETS"]
