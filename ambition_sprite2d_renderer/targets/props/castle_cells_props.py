"""The cells under Castle Godwin (`castle_godwin_cells`, the Evil dimension):
the dungeon between the Complaints Department and the lab tower, where the
complaints end up, and the people who made them.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/castle_kitchens/make_specs.py` (`cells`):
the floor (y 512), the ceiling (to y 48), the ways west to the Complaints
Department and east into the tower, both at the floor.

- `castle_cells_room`: a low stone vault; three cells behind iron bars
  along the back wall (a cot, a bucket, a tally of days scratched on the
  stone; the middle cell's door open, its trusty out); the chute from the
  Complaints Department's suggestions box, and under it the heap of every
  suggestion ever made; the jailer's desk, its ring of keys, its stamp.

Animations: ``idle``, 1 frame. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from . import castle_godwin as CG
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

W, FLOOR, CEILING = 720, 512, 48
PAL = {"stone": CG.STONE, "stone_light": CG.STONE_LIGHT, "dark": (22, 18, 26), "lamp": (255, 200, 120)}
STONE, STONE_DARK, STONE_LIGHT = CG.STONE, CG.STONE_DARK, CG.STONE_LIGHT
IRON = (46, 46, 52)
IRON_LIGHT = (96, 96, 104)
WOOD = (96, 64, 44)
WOOD_DARK = (60, 40, 30)
STRAW = (170, 140, 80)
PAPER = (220, 210, 186)
RED = CG.RED
LAMP = (255, 200, 120)
CELLS = ((60, 240), (260, 440), (460, 640))


def room(c, k):
    g = FLOOR
    wall = c.mask(box(16, CEILING, W - 16, g))
    c.put(wall, STONE)
    c.put(wall * c.mask(lambda p: [p.rect(16, y, W - 16, y + 1.4) for y in range(CEILING, g, 22)]), STONE_DARK, 0.8)
    c.put(wall * c.mask(lambda p: [p.rect(x + (22 if (y // 22) % 2 else 0), y, x + 1.4 + (22 if (y // 22) % 2 else 0), y + 22)
                                   for y in range(CEILING, g, 22) for x in range(16, W, 44)]), STONE_DARK, 0.7)
    c.tone(wall * (c.noise("cells_damp", 14, 8, 3) - 0.5), 0.18)
    c.tone(wall * np.clip((200 - c.y) / 150, 0, 1), -0.4)
    # Dark recessed stone bays with squared lintels, cot frames and iron doors.
    for i, (x0, x1) in enumerate(CELLS):
        inside = c.mask(box(x0, 150, x1, g))
        c.put(inside, (30, 31, 40))
        c.put(inside * c.mask(lambda p: [p.rect(x0, y, x1, y + 1) for y in range(154, g, 22)]), (49, 49, 58), .7)
        c.put(inside * c.mask(lambda p: [p.rect(x, y, x + 1, y + 22) for y in range(154, g, 22) for x in range(x0 + 8 + ((y // 22) % 2) * 22, x1, 44)]), (48, 48, 57), .65)
        c.put(c.mask(box(x0, 150, x0 + 7, g)), (58, 61, 73))
        c.put(c.mask(box(x1 - 6, 150, x1, g)), (20, 22, 29))
        # Cot: keep the original height and extent.
        c.put(c.mask(lambda p: (p.rect(x0 + 14, g - 34, x0 + 90, g - 26), p.rect(x0 + 17, g - 26, x0 + 22, g), p.rect(x0 + 81, g - 26, x0 + 86, g), p.rect(x0 + 20, g - 13, x0 + 83, g - 9))), WOOD_DARK)
        c.put(c.mask(box(x0 + 15, g - 33, x0 + 89, g - 29)), WOOD)
        c.put(c.mask(box(x0 + 14, g - 40, x0 + 90, g - 34)), STRAW)
        c.put(c.mask(lambda p: [p.line([(x, g - 39), (x + 4, g - 35)], .9) for x in range(x0 + 16, x0 + 85, 6)]), (204, 177, 113))
        c.put(c.mask(lambda p: p.ellipse(x0 + 25, g - 40, 10, 3.8)), (150, 144, 130))
        # A dented metal bucket instead of a flat trapezoid.
        bx = x1 - 34
        c.put(c.mask(lambda p: p.poly([(bx - 16, g - 26), (bx + 16, g - 26), (bx + 12, g - 2), (bx - 12, g - 2)])), (98, 101, 109))
        c.put(c.mask(lambda p: p.ellipse(bx, g - 26, 16, 3.8)), (34, 34, 42))
        c.put(c.mask(lambda p: p.line([(bx - 15, g - 24), (bx - 9, g - 37), (bx + 9, g - 37), (bx + 15, g - 24)], 1.4)), (146, 148, 152))
        c.put(c.mask(lambda p: p.line([(bx - 11, g - 23), (bx - 8, g - 5)], 2)), (163, 166, 172), .7)
        c.put(c.mask(lambda p: [p.rect(x0 + 30 + j * 6 + (j // 5) * 6, 220, x0 + 32 + j * 6 + (j // 5) * 6, 250) for j in range(5 + i * 7)]), STONE_LIGHT, .8)
        c.put(c.mask(lambda p: [p.line([(x0 + 28 + q * 36, 248), (x0 + 58 + q * 36, 222)], 1.4) for q in range((5 + i * 7) // 5)]), STONE_LIGHT, .8)
        # Upper and lower rails, recessed fasteners and a visible hinged leaf.
        c.put(c.mask(lambda p: (p.rect(x0 - 6, 140, x1 + 6, 150), p.rect(x0 - 6, g - 6, x1 + 6, g))), IRON)
        c.put(c.mask(lambda p: (p.rect(x0 - 5, 141, x1 + 5, 143), p.rect(x0 - 5, g - 5, x1 + 5, g - 3))), IRON_LIGHT)
        bars = [x for x in range(x0 + 8, x1, 18)]
        if i == 1:
            # The middle leaf is folded against the jamb; keep the passage open.
            bars = [x for x in bars if x < x0 + 60 or x > x1 - 60]
            c.put(c.mask(box(x1 - 49, 150, x1 - 43, g - 6)), IRON)
            for yy in (174, 324, 480):
                c.put(c.mask(box(x1 - 54, yy, x1 - 39, yy + 8)), (86, 85, 90))
        else:
            for xx in (x0 + 58, x1 - 58):
                c.put(c.mask(box(xx - 2, 150, xx + 4, g - 6)), IRON)
                c.put(c.mask(box(xx - 1, 150, xx + .6, g - 6)), IRON_LIGHT)
            c.put(c.mask(box(x1 - 77, 320, x1 - 55, 337)), (52, 51, 56))
            c.put(c.mask(box(x1 - 75, 322, x1 - 57, 335)), (120, 106, 77))
            c.put(c.mask(lambda p: (p.ellipse(x1 - 66, 327, 2), p.rect(x1 - 67, 328, x1 - 65, 332))), (26, 24, 26))
        c.put(c.mask(lambda p: [p.rect(x, 150, x + 4, g - 6) for x in bars]), IRON)
        c.put(c.mask(lambda p: [p.rect(x, 150, x + 1.4, g - 6) for x in bars]), IRON_LIGHT)
        c.put(c.mask(lambda p: [p.ellipse(x + 2, y, 1.2) for x in bars for y in (145, g - 3)]), (144, 139, 136))
    # The chute from the suggestions box, and the heap under it.
    c.put(c.mask(lambda p: p.poly([(16, 80), (60, 80), (110, 120), (80, 132)])), IRON)
    c.put(c.mask(lambda p: p.poly([(70, 120), (120, 120), (130, 140), (64, 140)])), IRON_LIGHT)
    c.put(c.mask(lambda p: p.line([(17, 83), (59, 83), (106, 121)], 2)), (161, 157, 156))
    c.put(c.mask(lambda p: p.line([(68, 139), (129, 139)], 3)), (37, 35, 40))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.5) for x, y in ((24, 87), (59, 92), (89, 118), (118, 132))]), (174, 168, 156))
    rng = c.rand("suggestions")
    # Individually placed forms, offset stacks and visible curled corners.
    heap = c.mask(lambda p: p.poly([(40, g), (80, g - 56), (130, g - 60), (180, g - 47), (210, g)]))
    c.put(heap * c.mask(box(16, 140, 230, g)), mix(PAPER, (110, 93, 74), .52))
    for i in range(55):
        x = rng.uniform(46, 192)
        y = g - rng.uniform(3, 58) * max(.12, 1 - abs(x - 123) / 90)
        w = rng.uniform(11, 24)
        h = rng.uniform(5, 13)
        slant = rng.uniform(-3, 3)
        shape = [(x, y), (x + w, y + slant), (x + w - 2, min(g, y + h + slant)), (x - 2, min(g, y + h))]
        c.put(c.mask(lambda p: p.poly(shape)), mix(PAPER, (124, 109, 91), rng.uniform(.05, .45)))
        if y < g - 5:
            c.put(c.mask(lambda p: p.line([(x + 3, y + 3), (x + w - 4, y + 3 + slant)], .8)), (98, 90, 81), .75)
    # The jailer's desk: its ring of keys, its stamp, a lamp.
    d0, d1 = 544, 688
    c.put(c.mask(lambda p: (p.rect(d0, g - 48, d1, g - 40), p.rect(d0 + 8, g - 40, d0 + 14, g), p.rect(d1 - 14, g - 40, d1 - 8, g))), WOOD)
    c.put(c.mask(box(d0 + 1, g - 47, d1 - 1, g - 44)), (145, 102, 70))
    c.put(c.mask(box(d0 + 5, g - 40, d1 - 5, g - 31)), WOOD_DARK)
    c.put(c.mask(box(d0 + 11, g - 31, d0 + 51, g - 7)), WOOD_DARK)
    c.put(c.mask(box(d0 + 13, g - 29, d0 + 49, g - 18)), WOOD)
    c.put(c.mask(box(d0 + 13, g - 16, d0 + 49, g - 9)), WOOD)
    c.put(c.mask(lambda p: [p.ring(d0 + 31, y, 2, 1) for y in (g - 24, g - 13)]), (181, 146, 82))
    c.put(c.mask(lambda p: p.ring(d0 + 40, g - 56, 9, 2)), IRON_LIGHT)
    c.put(c.mask(lambda p: [p.line([(d0 + 40 + dx, g - 50), (d0 + 42 + dx, g - 38)], 1.6) for dx in (-6, -2, 3, 7)]), IRON_LIGHT)
    c.put(c.mask(lambda p: (p.rect(d0 + 80, g - 58, d0 + 90, g - 48), p.ellipse(d0 + 85, g - 60, 6, 3))), RED)
    c.put(c.mask(lambda p: (p.rect(d1 - 40, g - 70, d1 - 26, g - 48), p.poly([(d1 - 46, g - 70), (d1 - 20, g - 70), (d1 - 33, g - 82)]))), IRON)
    c.put(c.mask(box(d1 - 39, g - 69, d1 - 27, g - 51)), (134, 105, 70))
    c.put(c.mask(box(d1 - 36, g - 68, d1 - 30, g - 54)), LAMP)
    c.put(c.mask(lambda p: p.line([(d1 - 46, g - 70), (d1 - 33, g - 82), (d1 - 20, g - 70)], 1.4)), (150, 146, 139))
    c.light(c.mask(lambda p: p.ellipse(d1 - 33, g - 60, 60, 40), blur=12), LAMP, 0.3)
    filing_walk(c)


def filing_walk(c):
    """Draw the filing shelves and the boards for the room's signs."""
    c.put(c.mask(lambda p: (
        p.rect(35, 68, 171, 130),
        p.rect(446, 110, 594, 146),
        p.rect(445, 272, 699, 330),
    )), WOOD_DARK)
    c.put(c.mask(lambda p: [
        p.ellipse(x, y, 1.6) for x, y in ((42, 76), (164, 76), (452, 116), (588, 116), (452, 278), (692, 278))
    ]), (159, 128, 83))
    c.put(c.mask(box(96, 448, 160, FLOOR)), WOOD)
    c.put(c.mask(lambda p: p.line([(100, 507), (156, 456)], 3)), (146, 102, 67))
    c.put(c.mask(box(96, 448, 160, 450)), (164, 130, 92))
    c.put(c.mask(lambda p: [
        p.line([(x - 10, 411), (x, 435), (x + 10, 411)], 3)
        for x in (246, 354, 461, 542)
    ]), IRON)
    c.put(c.mask(box(224, 400, 560, 412)), WOOD_DARK)
    c.put(c.mask(box(224, 400, 560, 402)), (166, 129, 91))
    c.put(c.mask(lambda p: [p.rect(x, 403, x + 2, 410) for x in range(236, 560, 29)]), (110, 76, 50))
    c.put(c.mask(lambda p: [
        p.rect(x, 399 - 4 * (i + 1), x + width, 401 - 4 * (i + 1))
        for x, width, count in ((272, 28, 5), (379, 44, 8), (508, 30, 4))
        for i in range(count)
    ]), PAPER)


PIECES: Dict[str, Piece] = {
    "castle_cells_room": Piece((16, CEILING, W - 16, FLOOR), room),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
