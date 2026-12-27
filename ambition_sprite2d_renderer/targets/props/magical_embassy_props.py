"""Squelch's embassy in the Magical dimension's gate garden: a lemonade stand
that is also an embassy (Jon, 2026-12-14: "Squelch is a peaceful NPC though.
They want to be a diplomat"; the lemonade-stand embassy is the pitch in
ambition_story `worlds/magic.md`).

`garden_squelch_embassy` is drawn in its own 170 x 150 frame, its feet on the
frame's bottom; the room places it on the garden's floor (y 640) by
`generators/magical/make_specs.py`. The words are the room's sign, not the
art's. A wooden counter with a lilac front and a gold star, a pink and cream
striped awning on two poles, a jug of lemonade and two cups on the counter,
and a little pennant.

Animations: ``idle``, the pennant in the wind. No drop shadows: form shade on its own faces.
"""

from __future__ import annotations

from typing import Dict

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .magical_square_props import CREAM, GOLD, GOLD_DARK, INK, LILAC, LILAC_DARK, PINK, PINK_DARK, WOOD, star

W, H = 170, 150
COUNTER_TOP = 78
WOOD_DARK = scale(WOOD, 0.72)
WOOD_LIGHT = mix(WOOD, CREAM, 0.35)
LEMON = (250, 222, 92)
LEMON_LIGHT = (255, 244, 170)
GLASS = (214, 236, 244)
EDGE = mix(INK, WOOD_DARK, 0.4)
PAL = {"stone": LILAC, "stone_light": CREAM, "dark": INK, "lamp": GOLD}


def embassy(c, _k, t):
    """The stand, with the little pennant that flies on its right pole."""
    c.still("stand", lambda q: stand(q, None))

    def pennant(pen, t):
        TL.Cloth(t, 156, 1.5, -20, 14, wave=1.6, taper=.92).draw(pen, [(0, 0), (1, 0), (1, 1), (0, 1)], LILAC, ink=1.2)

    TL.loop(pennant, LILAC_DARK)(c, None, t)


def stand(c, _k):
    """The stand, back to front: poles, awning, counter, its wares."""
    # The two poles that hold the awning up.
    for x in (14, 150):
        c.put(c.mask(box(x, 18, x + 6, H)), WOOD_DARK)
        c.put(c.mask(box(x, 18, x + 2, H)), WOOD_LIGHT, 0.6)
    # The awning: pink and cream stripes, a scalloped edge.
    c.put(c.mask(lambda p: p.poly([(4, 30), (20, 6), (150, 6), (166, 30)])), EDGE)
    for n in range(8):
        x0 = 6 + n * 20
        colour = PINK if n % 2 == 0 else CREAM
        c.put(c.mask(lambda p, x0=x0: p.poly([(x0, 29), (x0 + 13, 8), (x0 + 33, 8), (x0 + 20, 29)])), colour)
    c.put(c.mask(lambda p: [p.ellipse(10 + n * 20, 30, 10, 6) for n in range(8)]), PINK_DARK)
    c.put(c.mask(lambda p: [p.ellipse(10 + n * 20, 29, 9, 4.6) for n in range(8)]), PINK)
    # The counter: a lilac front with a gold star, a plank top.
    c.put(c.mask(box(8, COUNTER_TOP, 162, H)), EDGE)
    c.put(c.mask(box(11, COUNTER_TOP + 8, 159, H - 2)), LILAC)
    c.put(c.mask(box(11, COUNTER_TOP + 8, 159, COUNTER_TOP + 14)), LILAC_DARK, 0.6)
    c.put(c.mask(box(11, H - 10, 159, H - 2)), LILAC_DARK, 0.5)
    star(c, 85, 117, 16, GOLD)
    star(c, 85, 117, 10, LEMON_LIGHT)
    c.put(c.mask(box(4, COUNTER_TOP, 166, COUNTER_TOP + 8)), WOOD)
    c.put(c.mask(box(4, COUNTER_TOP, 166, COUNTER_TOP + 2)), WOOD_LIGHT)
    # The jug of lemonade, and two cups.
    c.put(c.mask(lambda p: p.poly([(36, COUNTER_TOP), (34, 50), (40, 44), (58, 44), (62, 50), (60, COUNTER_TOP)])), EDGE)
    c.put(c.mask(lambda p: p.poly([(38, COUNTER_TOP - 2), (36, 52), (41, 47), (57, 47), (60, 52), (58, COUNTER_TOP - 2)])), GLASS)
    c.put(c.mask(box(37.5, 56, 58.5, COUNTER_TOP - 2)), LEMON)
    c.put(c.mask(box(40, 58, 44, COUNTER_TOP - 6)), LEMON_LIGHT, 0.8)
    c.put(c.mask(lambda p: p.line([(60, 52), (68, 56), (66, 68), (59, 70)], 2.2)), EDGE)
    for x in (92, 114):
        c.put(c.mask(lambda p, x=x: p.poly([(x, COUNTER_TOP), (x - 2, 62), (x + 14, 62), (x + 12, COUNTER_TOP)])), EDGE)
        c.put(c.mask(lambda p, x=x: p.poly([(x + 1, COUNTER_TOP - 1), (x, 64), (x + 12, 64), (x + 11, COUNTER_TOP - 1)])), GLASS)
        c.put(c.mask(box(x + 1, 67, x + 11, COUNTER_TOP - 1)), LEMON)
    # A slice of lemon on the rim of the first cup.
    c.put(c.mask(lambda p: p.ellipse(105, 62, 5, 4)), LEMON_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(105, 62, 3, 2.4)), GOLD_DARK, 0.4)


PIECES: Dict[str, Piece] = {
    "garden_squelch_embassy": Piece((0, 0, W, H), embassy, frames=12, frame_ms=90, body=(0, 0, 170, 150)),
}

TARGETS = targets(PIECES, PAL)
