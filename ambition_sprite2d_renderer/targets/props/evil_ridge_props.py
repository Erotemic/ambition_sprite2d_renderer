"""The Searchlight Ridge (`evil_searchlight_ridge`, the Evil dimension): high
over the moor and the allotments, the line of searchlights the moor is named
for, reached up the moor's watchtower; at its west end a gap in the ridge
drops onto the allotments' greenhouse roof, and a plank bridge over it
goes on west to Gallows Hill.

Use the room dimensions in `evil_moor/make_specs.py`.

- `ridge_west`: the broken end of the ridge over the gap, its edge fallen
  away; the plank bridge over it, planks missing, on ropes to posts; the
  stub of rock beyond, the way on west; barbed wire; a searchlight
  emplacement, its beam sweeping the sky.
- `ridge_east`: the sentry hut; two more searchlights, their beams; a line
  of cable on poles between them; the top of the watchtower coming up
  through the ridge.

Silhouettes against the red sky, lit on their left by it, as the moor.
Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box
from .evil_forest_props import NEAR_BLACK, PAL, rim

W, G, FOOT = 3600, 480, 544
GAP = (70, 450)
TOWER = (3100, 3220)
ROCK = (46, 34, 38)
ROCK_LIGHT = (90, 60, 62)
IRON = (40, 36, 40)
LAMP = (255, 236, 190)
BEAM = (255, 240, 200)
WIRE = (110, 100, 104)
TIMBER = (34, 26, 24)
WINDOW = (255, 170, 80)
WALK_EDGE = (170, 110, 77)
WALK_BEAM = (73, 47, 44)


def ground(c, x0, x1):
    """The ridge's rock from `x0` to `x1`, its crest at G."""
    crest = [(x, G + 3 * math.sin(x / 37.0)) for x in np.linspace(x0, x1, 100)]
    m = c.mask(lambda p: p.poly([(x0, FOOT), *crest, (x1, FOOT)]))
    c.put(m, ROCK)
    c.tone(m * np.sin(c.x / 83 + c.y / 9) * np.sin(c.x / 119 - c.y / 13), .16)
    rng = c.rand('ridge_rock', x0, x1)
    seams = [[(x, G + rng.uniform(7, 23)), (x + rng.uniform(-17, 18), G + 32), (x + rng.uniform(-12, 23), FOOT)] for x in np.arange(x0 + 29, x1, 65)]
    c.put(m * c.mask(lambda p: [p.line(path, 2) for path in seams]), (31, 26, 31), .78)
    c.put(m * c.mask(lambda p: [p.line([(x + 1.6, y) for x, y in path], 1.1) for path in seams]), (94, 65, 68), .55)
    c.put(m * c.mask(lambda p: p.line([(x, y + 9 + 2 * math.sin(x / 17)) for x, y in crest], 2)), (79, 55, 58), .8)
    c.put(c.mask(lambda p: p.line(crest, 3)), ROCK_LIGHT)
    rim(c, m, .3)


def searchlight(c, x, sweep, floor=G):
    steel, edge, dark = (73, 69, 73), (141, 116, 113), (28, 27, 32)
    # Bolted footing and trunnion-mounted lamp. The beam points along the
    # lamp axis and retains its original sweep and floor coordinate.
    c.put(c.mask(box(x - 24, floor - 6, x + 24, floor)), dark)
    c.put(c.mask(box(x - 22, floor - 6, x + 22, floor - 3)), edge)
    c.put(c.mask(lambda p: p.poly([(x - 17, floor - 6), (x + 17, floor - 6), (x + 6, floor - 31), (x + 6, floor - 66), (x - 6, floor - 66), (x - 6, floor - 31)])), dark)
    c.put(c.mask(lambda p: p.poly([(x - 12, floor - 6), (x + 12, floor - 6), (x + 3, floor - 31), (x + 3, floor - 65), (x - 4, floor - 65), (x - 4, floor - 31)])), steel)
    c.put(c.mask(lambda p: (p.line([(x - 12, floor - 6), (x - 4, floor - 31), (x - 4, floor - 65)], 1.6), [p.ellipse(x + dx, floor - 3, 1.7) for dx in (-18, 18)])), edge)
    cy = floor - 82
    c.put(c.mask(lambda p: p.line([(x - 14, cy), (x - 14, floor - 65), (x + 14, floor - 65), (x + 14, cy)], 4.5)), steel)
    c.put(c.mask(lambda p: p.ellipse(x, cy, 18, 16)), dark)
    c.put(c.mask(lambda p: p.ellipse(x, cy, 15, 13)), steel)
    c.put(c.mask(lambda p: p.ellipse(x - 4, cy - 4, 10, 7)), (95, 88, 90))
    dx, dy = math.sin(sweep), -math.cos(sweep)
    lx, ly = x + 12 * dx, cy + 12 * dy
    c.put(c.mask(lambda p: p.line([(lx - 10 * -dy, ly - 10 * dx), (lx + 10 * -dy, ly + 10 * dx)], 6)), dark)
    c.put(c.mask(lambda p: p.line([(lx - 8 * -dy, ly - 8 * dx), (lx + 8 * -dy, ly + 8 * dx)], 3.5)), (231, 223, 206))
    c.put(c.mask(lambda p: p.ellipse(x, cy + 5, 4)), dark)
    c.put(c.mask(lambda p: p.ellipse(x, cy + 5, 2.1)), edge)
    tip = (x + 700 * dx, floor - 84 + 700 * dy)
    side = (-dy * 60, dx * 60)
    beam = c.mask(lambda p: p.poly([(lx + 7 * -dy, ly + 7 * dx), (lx - 7 * -dy, ly - 7 * dx), (tip[0] - side[0], tip[1] - side[1]), (tip[0] + side[0], tip[1] + side[1])]), blur=8)
    c.put(beam * np.clip((c.y - 4) / 164, 0, 1), BEAM, .16)


def wire(c, x0, x1, y):
    coils = list(np.arange(x0 + 3, x1 - 2, 14))
    c.put(c.mask(lambda p: [p.ring(x, y - 12, 12, 1.7) for x in coils]), (89, 81, 86))
    c.put(c.mask(lambda p: [p.line([(x - 2, y - 24), (x + 2, y - 20)], 1.2) for x in coils] + [p.line([(x + 10, y - 10), (x + 14, y - 14)], 1.2) for x in coils]), (147, 125, 119))
    posts = list(np.arange(x0, x1, 120))
    c.put(c.mask(lambda p: [p.rect(x - 1, y - 31, x + 5, y) for x in posts]), (46, 33, 32))
    c.put(c.mask(lambda p: [p.rect(x, y - 30, x + 1.5, y) for x in posts]), (119, 77, 57))


def west(c, k):
    g0, g1 = GAP
    # The stub of rock west of the gap (the way on to the hill), and the
    # broken end of the ridge falling away into the gap.
    stub = c.mask(lambda p: p.poly([(16, FOOT), (16, G), (g0, G), (g0 + 10, G + 40), (g0 - 10, FOOT)]))
    c.put(stub, ROCK)
    rim(c, stub, 0.35)
    # The plank bridge over the gap: planks on two ropes, some missing (it is
    # dropped through), a post at each end.
    c.put(c.mask(lambda p: [p.rect(x - 2, G - 50, x + 10, G + 6) for x in (g0 - 14, g1 + 6)]), (49, 32, 30))
    c.put(c.mask(lambda p: [p.rect(x, G - 50, x + 3, G + 6) for x in (g0 - 14, g1 + 6)]), (136, 85, 58))
    c.put(c.mask(lambda p: [p.rect(x - 2, G - 46, x + 10, G - 41) for x in (g0 - 14, g1 + 6)]), (117, 104, 95))
    c.put(c.mask(lambda p: [p.line([(g0 - 10, G - 46), ((g0 + g1) / 2, G - 20), (g1 + 10, G - 46)], 1.4),
                            p.line([(g0, G + 2), (g1, G + 2)], 1.4)]), WIRE)
    missing = {3, 4, 9, 13, 14, 15}
    c.put(c.mask(lambda p: [p.rect(x, G, x + 16, G + 6) for i, x in enumerate(range(g0, g1 - 8, 20)) if i not in missing]), (120, 92, 70))
    planks = [x for i, x in enumerate(range(g0, g1 - 8, 20)) if i not in missing]
    c.put(c.mask(lambda p: [p.rect(x, G, x + 16, G + 1.8) for x in planks]), (171, 126, 89))
    c.put(c.mask(lambda p: [p.ellipse(x + 3, G + 4, 1.1) for x in planks]), (61, 47, 40))
    ground(c, g1, TOWER[0])
    c.put(c.mask(lambda p: p.poly([(g1, G), (g1 - 30, G + 30), (g1 - 10, FOOT), (g1 + 10, FOOT)])), ROCK)
    wire(c, g1 + 40, g1 + 400, G)
    c.put(c.mask(lambda p: [p.rect(x, 374, x + 4, G) for x in (471, 590)]), TIMBER)
    c.put(c.mask(box(420, 342, 644, 379)), WALK_BEAM)
    c.put(c.mask(box(425, 347, 639, 374)), TIMBER)
    searchlight(c, 900, -0.5)
    wire(c, 1200, 1700, G)


def gantry(c, x0, x1, y, posts):
    steel, edge, dark = (66, 58, 61), (127, 91, 78), (28, 25, 30)
    c.put(c.mask(lambda p: [p.rect(x - 7, y + 12, x + 7, G) for x in posts]), dark)
    c.put(c.mask(lambda p: [p.rect(x - 4, y + 12, x + 4, G) for x in posts]), steel)
    c.put(c.mask(lambda p: [p.rect(x - 4, y + 12, x - 2, G) for x in posts]), edge)
    c.put(c.mask(lambda p: [p.line([(x, y + 42), (x + 23, y + 12)], 7) for x in posts]), dark)
    c.put(c.mask(lambda p: [p.line([(x, y + 42), (x + 23, y + 12)], 3.5) for x in posts]), steel)
    c.put(c.mask(lambda p: [p.rect(x - 12, G - 4, x + 12, G) for x in posts]), steel)
    c.put(c.mask(box(x0, y, x1, y + 16)), dark)
    c.put(c.mask(box(x0, y + 4, x1, y + 13)), WALK_BEAM)
    c.put(c.mask(box(x0, y, x1, y + 4)), WALK_EDGE)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 9, 1.7) for x in range(x0 + 11, x1 - 5, 27)]), (162, 127, 105))


def east(c, k):
    t0, t1 = TOWER
    ground(c, GAP[1], t0)
    ground(c, t1, W - 16)
    # The top of the watchtower, coming up through the ridge: its posts and
    # its ladder (the engine draws the ladder; the posts are here).
    c.put(c.mask(lambda p: [p.rect(x, G - 40, x + 8, FOOT) for x in (t0, t1 - 8)]), TIMBER)
    c.put(c.mask(lambda p: p.rect(t0 - 6, G - 44, t1 + 6, G - 38)), TIMBER)
    # The sentry hut: planks, a lit window, a tin roof.
    h0, h1 = 2300, 2460
    hut = c.mask(box(h0, 342, h1, G))
    c.put(hut, TIMBER)
    c.put(hut * c.mask(lambda p: [p.rect(x, 342, x + 1.4, G) for x in range(h0, h1, 12)]), NEAR_BLACK, 0.6)
    c.put(c.mask(box(h0 + 30, G - 80, h0 + 70, G - 50)), WINDOW)
    c.light(c.mask(lambda p: p.ellipse(h0 + 50, G - 65, 50, 30), blur=10), WINDOW, 0.25)
    c.put(hut * c.mask(lambda p: [p.rect(x + 2, 342, x + 3.5, G) for x in range(h0, h1, 12)]), (109, 70, 53), .8)
    c.put(c.mask(box(h0 + 25, G - 85, h0 + 75, G - 45)), (79, 53, 45))
    c.put(c.mask(box(h0 + 30, G - 80, h0 + 70, G - 50)), WINDOW)
    c.put(c.mask(lambda p: (p.rect(h0 + 48, G - 80, h0 + 51, G - 50), p.rect(h0 + 30, G - 65, h0 + 70, G - 62))), TIMBER)
    c.put(c.mask(box(h0 + 101, G - 80, h0 + 146, G)), (45, 32, 32))
    c.put(c.mask(box(h0 + 106, G - 75, h0 + 141, G - 4)), (82, 53, 42))
    c.put(c.mask(lambda p: [p.rect(h0 + 109, y, h0 + 138, y + 2) for y in range(G - 70, G - 5, 13)]), (50, 34, 31))
    c.put(c.mask(lambda p: p.ellipse(h0 + 133, G - 35, 2.2)), (159, 116, 65))
    rim(c, hut, .4)
    c.put(c.mask(lambda p: p.line([(2000, 347), (2130, 384), (2310, 379), (2602, 408), (2800, 394)], 2)), NEAR_BLACK)
    gantry(c, 1824, 1920, 416, (1848, 1882))
    gantry(c, 1920, 2240, 352, (1944, 2020, 2112, 2200))
    gantry(c, 2288, 2480, 336, ())
    gantry(c, 2512, 2656, 368, (2540, 2614))
    gantry(c, 2688, 2832, 400, (2712, 2800))
    gantry(c, 2880, 2960, 432, (2910, 2932))
    poles = [(2000, 347, 352), (2130, 384, G), (2310, 379, G), (2602, 408, G), (2800, 394, 400)]
    c.put(c.mask(lambda p: [p.rect(x - 2, top, x + 2, bottom) for x, top, bottom in poles]), IRON)
    c.put(c.mask(lambda p: [p.rect(x - 4, top - 3, x + 4, top + 3) for x, top, bottom in poles]), (108, 101, 96))
    searchlight(c, 2000, 0.35, floor=352)
    searchlight(c, 2800, -0.25, floor=400)
    c.put(c.mask(lambda p: [p.rect(x, 277, x + 5, 336) for x in (2304, 2456)]), IRON)
    c.put(c.mask(box(2264, 223, 2504, 287)), WALK_BEAM)
    c.put(c.mask(box(2270, 229, 2498, 281)), (45, 34, 35))
    wire(c, 3260, 3560, G)


PIECES: Dict[str, Piece] = {
    "ridge_west": Piece((16, 0, 1816, FOOT), west),
    "ridge_east": Piece((1784, 0, W - 16, FOOT), east),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
