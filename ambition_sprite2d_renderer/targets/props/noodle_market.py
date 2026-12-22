"""Drying noodles, their crates and the curry house entrance in Brothlehem."""

import math

import numpy as np

from ._cargo import crate
from ._district_props import Piece, targets
from ._finish import bump, rod, solid
from ._town_kit import box, mix, scale

FLOOR = 576
WALNUT = (82, 54, 43)
INK = (52, 30, 22)
PASTA = (250, 214, 134)
PASTA_DEEP = (226, 164, 84)
PASTA_INK = (140, 82, 40)
BAMBOO = (170, 158, 88)
ROPE = (190, 156, 104)
WHEAT = (70, 42, 26)
CLOTH = (41, 103, 96)
CLOTH_LIGHT = (91, 159, 134)
PLASTER = (176, 99, 71)
COPPER = (227, 163, 90)


def hank(kind, strands, width, drop, *, frill=0.0):
    """Noodles folded over a bamboo rod to dry: a far fall in shade, a near
    fall in front, and the fold over the rod. The racks they hang from are
    cells of the room, so one hank is one prop."""

    def draw(c, _kit):
        rng = c.rand("hank", kind)
        rod_y, x0, x1 = 9.0, 7.0, 45.0
        for x in (x0 - 1, x1 + 1):  # the loops the rod hangs in
            c.put(c.mask(lambda p, x=x: p.line([(x, 0), (x, rod_y + 1)], 2.4)), INK)
            c.put(c.mask(lambda p, x=x: p.line([(x, 0), (x, rod_y + 1)], 1.3)), ROPE)
        gap = (x1 - x0 - 6) / (strands - 1)

        def fall(x, length, sway, tone, turn=0.0):
            steps = max(6, int(length / 7))
            pts = [(x + sway * (t / steps) ** 1.6 * 4 + frill * math.sin(t * 1.9 + turn), rod_y + length * t / steps)
                   for t in range(steps + 1)]
            c.put(c.mask(lambda p: p.line(pts, width + 1.1)), PASTA_INK)
            c.put(c.mask(lambda p: p.line(pts, width)), tone)
            lit = [(px - width * 0.22, py) for px, py in pts]
            c.put(c.mask(lambda p: p.line(lit, max(0.35, width * 0.28))), mix(tone, (255, 250, 222), 0.6), 0.85)

        for i in range(strands - 1):
            fall(x0 + 3 + gap * (i + 0.45), drop * rng.uniform(0.72, 0.86), rng.uniform(-1, 1), scale(PASTA, 0.70), i)
        rod(c, [(1.5, rod_y), (50.5, rod_y)], 4.2, BAMBOO, ink=INK)
        for x in (4.5, 47.5):
            c.put(c.mask(box(x - 0.6, rod_y - 2.4, x + 0.6, rod_y + 2.4)), scale(BAMBOO, 0.55))
        order = list(range(strands))
        rng.shuffle(order)
        for i in order:
            tone = mix(PASTA, PASTA_DEEP, rng.uniform(0.0, 0.55))
            fall(x0 + 3 + gap * i, drop * rng.uniform(0.86, 1.0), rng.uniform(-1, 1), tone, i * 1.3)
        fold = c.mask(box(x0 + 2 - width / 2, rod_y - 3.6, x1 - 2 + width / 2, rod_y + 3))
        ridge = np.zeros_like(fold)
        for i in range(strands):
            ridge = np.maximum(ridge, c.mask(lambda p, i=i: p.ellipse(x0 + 3 + gap * i, rod_y, max(width * 0.5, gap * 0.42), 3.6)))
        solid(c, ridge * fold, PASTA, ink=PASTA_INK, ink_width=0.45, light=0.4, shade=0.3, lip=0.7, foot=0)
        # The hank turns away at its sides, and its foot dries darkest.
        whole = c.mask(box(x0, rod_y + 3, x1, rod_y + drop + 4))
        c.tone(whole * np.clip(np.abs(c.x - 25) / 19 - 0.45, 0, 1), -0.28)

    return draw


def noodle_crate(c, _kit):
    """A packing crate of dried noodles, a wheat ear stencilled on its side."""

    def wheat(x, y):
        c.put(c.mask(lambda p: p.line([(x, y + 17), (x, y - 12)], 1.6)), WHEAT, 0.85)
        ear = np.zeros_like(c.x)
        for i in range(5):
            for side in (-1, 1):
                ear = np.maximum(ear, bump(c, x + side * 3.6, y - 12 + i * 4.6, 4.2, 1.7, angle=-side * 0.9))
        ear = np.maximum(ear, bump(c, x, y - 17, 1.8, 4.2))
        c.put(np.clip(ear * 4, 0, 1), WHEAT, 0.85)

    crate(c, 1, 1, 95, 64, stencil=wheat, tag="noodle")


def curry_entrance(c, _kit):
    """Frame the working door under a cloth awning."""
    c.put(c.mask(box(1272, 382, 1544, FLOOR)), PLASTER)
    c.put(c.mask(lambda p: [
        p.rect(1274, y, 1542, y + 2) for y in range(398, FLOOR, 24)
    ]), WALNUT, 0.3)
    c.put(c.mask(box(1272, 382, 1544, 393)), WALNUT)
    c.put(c.mask(box(1351, 475, 1417, FLOOR)), WALNUT)
    c.put(c.mask(box(1356, 479, 1412, FLOOR)), COPPER)
    c.put(c.mask(box(1360, 480, 1408, FLOOR)), WALNUT)
    c.put(c.mask(lambda p: p.poly([(1283, 411), (1533, 411), (1552, 444), (1264, 444)])), CLOTH)
    c.put(c.mask(lambda p: [
        p.poly([(x, 412), (x + 13, 412), (x + 16, 444), (x, 444)])
        for x in range(1295, 1530, 32)
    ]), CLOTH_LIGHT)
    c.put(c.mask(box(1264, 443, 1552, 450)), CLOTH)
    c.put(c.mask(lambda p: p.poly([(1372, 430), (1400, 430), (1394, 439), (1378, 439)])), COPPER)
    c.put(c.mask(lambda p: [p.line([(x, 427), (x + 2, 423), (x, 420)], 1.5) for x in (1380, 1386, 1392)]), COPPER)


PIECES = {
    "noodle_hank_spaghetti": Piece((0, 0, 52, 112), hank("spaghetti", 13, 1.5, 96)),
    "noodle_hank_linguine": Piece((0, 0, 52, 96), hank("linguine", 9, 2.7, 80)),
    "noodle_hank_lasagne": Piece((0, 0, 52, 80), hank("lasagne", 4, 7.0, 62, frill=0.8)),
    "noodle_crate": Piece((0, 0, 96, 64), noodle_crate),
    "noodle_market_curry_entrance": Piece((1264, 382, 1552, FLOOR), curry_entrance),
}
PAL = {}
TARGETS = targets(PIECES, PAL)
