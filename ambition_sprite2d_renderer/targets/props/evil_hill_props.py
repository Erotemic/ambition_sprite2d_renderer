"""Gallows Hill and Lower Godwin's bell tower (the Evil dimension): the hill
over the hamlet, climbed to up the bell tower, east along it to the
Searchlight Ridge.

Use the room dimensions in `evil_moor/make_specs.py`.

- `hamlet_belltower`: a tall timber tower from the hamlet's ground to the
  top of the room: four posts braced, a roofed belfry at the top, the bell.
- `hill_west`: the hill's turf over rock; wind-bent trees; the paupers'
  graves, crooked boards in a row; the top of the bell tower coming up
  through the hill, its hatch.
- `hill_east`: the gibbet (empty; a notice on it, a crow on its arm); the
  founder's billboard, his face pasted over twice; a dry-stone wall; the
  path on east to the ridge.

Silhouettes against the red sky, lit on their left by it, as the moor.
Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix
from .evil_forest_props import NEAR_BLACK, PAL, rim

HAMLET_G = 656
TOWER = (1040, 1160)
HILL_W, HILL_G, HILL_FOOT = 2800, 480, 544
TERRACE = ((1328, HILL_G), (1584, 384), (1856, 384), (2112, 352), (2368, 352), (2688, HILL_G))
TIMBER = (34, 26, 24)
TIMBER_LIGHT = (70, 52, 44)
BRONZE = (150, 110, 60)
TURF = (40, 30, 32)
ROCK = (46, 34, 38)
ROCK_LIGHT = (90, 60, 62)
PAPER = (200, 186, 150)
RED = (150, 30, 30)


def belltower(c, k):
    t0, t1 = TOWER
    g = HAMLET_G
    # Uprights and diagonal bracing remain in the same tower footprint.
    oak, lit, dark = (81, 53, 40), (140, 93, 63), (31, 24, 26)
    iron, bolt = (51, 47, 49), (133, 119, 110)
    posts = c.mask(lambda p: [p.rect(x, 60, x + 14, g) for x in (t0 + 2, t1 - 16)])
    c.put(posts, oak)
    c.put(posts * c.mask(lambda p: [p.rect(x + 1, 60, x + 4, g) for x in (t0 + 2, t1 - 16)]), lit)
    c.put(posts * c.mask(lambda p: [p.rect(x + 10, 60, x + 14, g) for x in (t0 + 2, t1 - 16)]), dark)
    c.tone(posts * (c.noise('tower_oak', 9, 45, 2) - .5), .27)
    for y in range(140, g - 60, 160):
        c.put(c.mask(lambda p: (p.line([(t0 + 9, y), (t1 - 9, y + 80)], 8), p.line([(t1 - 9, y), (t0 + 9, y + 80)], 8))), dark)
        c.put(c.mask(lambda p: (p.line([(t0 + 9, y - 1), (t1 - 9, y + 79)], 4), p.line([(t1 - 9, y - 1), (t0 + 9, y + 79)], 4))), oak)
        c.put(c.mask(lambda p: (p.line([(t0 + 9, y - 2), (t1 - 9, y + 78)], 1.4), p.line([(t1 - 9, y - 2), (t0 + 9, y + 78)], 1.4))), lit)
        c.put(c.mask(lambda p: [p.ellipse(x, yy, 2.4) for x in (t0 + 9, t1 - 9) for yy in (y, y + 80)]), iron)
        c.put(c.mask(lambda p: [p.ellipse(x - .5, yy - .5, 1.2) for x in (t0 + 9, t1 - 9) for yy in (y, y + 80)]), bolt)
    for y in range(140, g, 160):
        c.put(c.mask(box(t0, y, t1, y + 8)), dark)
        c.put(c.mask(box(t0 + 1, y + 1, t1 - 1, y + 5)), oak)
        c.put(c.mask(box(t0 + 1, y + 1, t1 - 1, y + 2.3)), lit)
    for x in (t0 + 2, t1 - 16):
        c.put(c.mask(box(x - 3, g - 13, x + 17, g)), (83, 72, 71))
        c.put(c.mask(box(x - 3, g - 13, x + 17, g - 10)), (138, 109, 97))
    # Roofed belfry: timber gable, overlapping roof tiles and suspended cast bell.
    cx = (t0 + t1) / 2
    roof = c.mask(lambda p: p.poly([(t0 - 16, 64), (cx, 4), (t1 + 16, 64)]))
    c.put(roof, (71, 48, 42))
    c.put(roof * c.mask(lambda p: [p.rect(t0 - 16, y, t1 + 16, y + 1.8) for y in range(16, 64, 9)]), dark)
    c.put(roof * c.mask(lambda p: [p.rect(x, y, x + 1, y + 9) for row, y in enumerate(range(7, 64, 9)) for x in range(t0 - 16 + (row % 2) * 7, t1 + 16, 14)]), (43, 31, 31))
    c.put(roof * np.clip((cx - c.x) / 76, 0, 1), lit, .35)
    c.put(c.mask(lambda p: p.line([(t0 - 16, 64), (cx, 4), (t1 + 16, 64)], 4)), dark)
    c.put(c.mask(lambda p: p.line([(t0 - 14, 62), (cx, 6), (t1 + 14, 62)], 1.6)), lit)
    c.put(c.mask(box(t0 - 12, 61, t1 + 12, 67)), oak)
    c.put(c.mask(box(t0 + 8, 68, t1 - 8, 75)), dark)
    c.put(c.mask(lambda p: p.ring(cx, 76, 4, 2)), iron)
    bell = c.mask(lambda p: (p.poly([(cx - 12, 77), (cx + 12, 77), (cx + 13, 92), (cx + 20, 104), (cx - 20, 104), (cx - 13, 92)]), p.ellipse(cx, 77, 12, 5)))
    c.put(bell, BRONZE)
    c.tone(bell * np.clip((c.x - cx) / 20, -1, 1), -.34)
    c.put(c.mask(lambda p: (p.ellipse(cx, 104, 20, 4), p.line([(cx, 105), (cx, 112)], 2))), (186, 135, 70))
    c.put(c.mask(lambda p: (p.ellipse(cx, 104, 15, 2.3), p.ellipse(cx, 112, 3))), (67, 44, 34))
    c.put(c.mask(lambda p: p.line([(cx + 12, 100), (t1 - 6, 140), (t1 - 6, g - 40)], 1.4)), (151, 120, 83))


def turf(c, x0, x1):
    crest = [(x, HILL_G + 2 * math.sin(x / 41.0)) for x in np.linspace(x0, x1, 84)]
    m = c.mask(lambda p: p.poly([(x0, HILL_FOOT), *crest, (x1, HILL_FOOT)]))
    c.put(m, ROCK)
    c.put(m * (c.y < HILL_G + 14), TURF)
    c.tone(m * np.sin(c.x / 71 + c.y / 8) * np.sin(c.x / 117 - c.y / 17), .16)
    rng = c.rand('hill_rock', x0, x1)
    seams = [[(x, HILL_G + rng.uniform(17, 26)), (x + rng.uniform(-16, 16), HILL_G + 39), (x + rng.uniform(-17, 20), HILL_FOOT)] for x in np.arange(x0 + 30, x1, 78)]
    c.put(m * c.mask(lambda p: [p.line(path, 2) for path in seams]), (30, 25, 30), .8)
    c.put(m * c.mask(lambda p: [p.line([(x + 1.6, y) for x, y in path], 1.1) for path in seams]), ROCK_LIGHT, .5)
    blades = [(x, rng.uniform(3, 8), rng.uniform(-6, 6)) for x in np.arange(x0 + 4, x1, 17)]
    c.put(c.mask(lambda p: [p.line([(x, HILL_G + 2), (x + lean, HILL_G - h)], 1.3) for x, h, lean in blades]), (75, 57, 47), .82)
    rim(c, m, .35)


def bent_tree(c, x, h, lean):
    root = (x, HILL_G)
    knots = [(x + lean * .22, HILL_G - h * .28), (x + lean * .3, HILL_G - h * .5), (x + lean * .65, HILL_G - h * .77), (x + lean, HILL_G - h)]
    # Tapering trunk, with natural forked branches rather than uniform strokes.
    c.put(c.mask(lambda p: p.poly([(x - 12, HILL_G), (x - 4, HILL_G - 12), (knots[0][0] - 5, knots[0][1]), (knots[1][0] - 4, knots[1][1]), (knots[2][0] - 3, knots[2][1]), (knots[3][0], knots[3][1]), (knots[2][0] + 4, knots[2][1] + 2), (knots[1][0] + 6, knots[1][1]), (knots[0][0] + 8, knots[0][1]), (x + 8, HILL_G - 9), (x + 17, HILL_G)])), (39, 28, 30))
    c.put(c.mask(lambda p: p.line([(x - 4, HILL_G - 3), (knots[0][0] - 2, knots[0][1]), (knots[1][0] - 2, knots[1][1]), (knots[2][0] - 1, knots[2][1]), knots[3]], 2)), (93, 62, 51))
    for i, (bx, by) in enumerate(knots[:-1]):
        dx = lean * (.72 if i % 2 == 0 else -.44)
        tip = (bx + dx, by - 32 - i * 8)
        joint = (bx + dx * .48, by - 18)
        c.put(c.mask(lambda p: p.poly([(bx - 2, by + 5), (joint[0] - 1, joint[1] + 2), tip, (joint[0] + 3, joint[1] - 1), (bx + 3, by - 3)])), (41, 29, 30))
        c.put(c.mask(lambda p: (p.line([joint, (tip[0] - dx * .32, tip[1] - 13)], 2), p.line([(joint[0], joint[1] - 2), tip], 1.2))), (82, 55, 47))


def terrace(c):
    xs, ys = zip(*TERRACE)
    for x in (1512, 1672, 1872, 2096, 2240, 2400, 2536):
        top = float(np.interp(x, xs, ys))
        foot = HILL_G
        pier = c.mask(lambda p: p.poly([(x - 11, foot), (x + 13, foot), (x + 11, top + 9), (x - 8, top + 9)]))
        c.put(pier, (62, 47, 48))
        c.put(pier * c.mask(lambda p: [p.rect(x - 11, y, x + 13, y + 2) for y in range(382, foot, 17)]), (44, 35, 37))
        c.put(pier * c.mask(lambda p: [p.rect(x + (3 if i % 2 else -4), y, x + (5 if i % 2 else -2), y + 17) for i, y in enumerate(range(382, foot, 17))]), (44, 35, 37))
        c.put(pier * c.mask(lambda p: p.rect(x - 10, top + 10, x - 6, foot)), (112, 76, 68), .8)
    slab = c.mask(lambda p: p.poly([*TERRACE, *((x, y + 15) for x, y in reversed(TERRACE))]))
    cap = c.mask(lambda p: p.poly([*TERRACE, *((x, y + 3) for x, y in reversed(TERRACE))]))
    c.put(slab, (99, 75, 66))
    c.put(cap, (161, 119, 91))
    c.put(slab * c.mask(lambda p: [p.rect(x, 356, x + 2, 493) for x in range(1360, 2670, 34)]), (71, 50, 48), 0.7)


def notice(c, x0, x1, y0, y1):
    c.put(c.mask(box(x0, y0, x1, y1)), (45, 30, 30))
    c.put(c.mask(box(x0 + 2, y0 + 2, x1 - 2, y1 - 2)), (106, 71, 53))
    c.put(c.mask(box(x0 + 5, y0 + 5, x1 - 5, y1 - 5)), (48, 34, 35))
    c.put(c.mask(lambda p: p.line([(x0 + 2, y1 - 2), (x0 + 2, y0 + 2), (x1 - 2, y0 + 2)], 1.5)), (148, 97, 64))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.6) for x in (x0 + 3.5, x1 - 3.5) for y in (y0 + 3.5, y1 - 3.5)]), BRONZE)


def hill_west(c, k):
    t0, t1 = TOWER
    turf(c, 16, t0)
    turf(c, t1, HILL_W)
    bent_tree(c, 300, 180, 90)
    bent_tree(c, 760, 140, 70)
    # The paupers' graves: crooked boards in a row, one with a wreath.
    rng = c.rand("hill_graves")
    for i, x in enumerate(range(420, 700, 46)):
        lean = rng.uniform(-0.15, 0.15)
        c.put(c.mask(lambda p: (p.line([(x, HILL_G), (x + 40 * lean, HILL_G - 44)], 4),
                                p.line([(x - 12 + 30 * lean, HILL_G - 30), (x + 12 + 30 * lean, HILL_G - 32)], 3))), TIMBER_LIGHT)
    # Weathered headstones share the grave row with simple wooden markers.
    for x, h, w in ((466, 32, 13), (604, 25, 15), (650, 29, 12)):
        stone = c.mask(lambda p: (p.rect(x - w, HILL_G - h + 7, x + w, HILL_G), p.ellipse(x, HILL_G - h + 7, w, 7)))
        c.put(stone, (77, 64, 64))
        c.put(stone * c.mask(lambda p: p.line([(x - w + 2, HILL_G), (x - w + 2, HILL_G - h + 6), (x, HILL_G - h + 1)], 1.5)), (139, 104, 92))
        c.put(stone * c.mask(lambda p: [p.rect(x - 7, HILL_G - h + y, x + 7, HILL_G - h + y + 1) for y in (13, 18)]), (48, 39, 42))
    c.put(c.mask(lambda p: p.ring(512, HILL_G - 20, 8, 2.4)), (60, 70, 40))
    c.put(c.mask(lambda p: [p.ellipse(512 + 7 * math.cos(a), HILL_G - 20 + 7 * math.sin(a), 1.7, 1.2) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]), (126, 90, 63))
    c.put(c.mask(lambda p: [p.ellipse(x, HILL_G + 1, 22, 5) for x in range(420, 700, 46)]), mix(TURF, (0, 0, 0), 0.3))
    c.put(c.mask(lambda p: [p.rect(x, 397, x + 5, HILL_G) for x in (443, 675)]), TIMBER)
    notice(c, 410, 710, 370, 406)
    # The top of the bell tower through the hill, its hatch.
    c.put(c.mask(lambda p: [p.rect(x, HILL_G - 40, x + 10, HILL_FOOT) for x in (t0 + 4, t1 - 14)]), TIMBER)
    c.put(c.mask(box(t0, HILL_G, t1, HILL_G + 8)), TIMBER_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, HILL_G, x + 2, HILL_G + 8) for x in range(t0 + 10, t1, 18)]), TIMBER)
    terrace(c)
    c.put(c.mask(lambda p: [p.rect(x, 339, x + 6, y) for x, y in ((1280, HILL_G), (1516, 410))]), TIMBER)
    notice(c, 1250, 1550, 282, 350)


def hill_east(c, k):
    turf(c, TOWER[1], HILL_W)
    # The gibbet, empty; a sign on it.
    gx = 1800
    c.put(c.mask(lambda p: (p.rect(gx, HILL_G - 200, gx + 10, HILL_G), p.rect(gx, HILL_G - 200, gx + 90, HILL_G - 190),
                            p.line([(gx + 10, HILL_G - 150), (gx + 50, HILL_G - 190)], 5))), TIMBER)
    c.put(c.mask(lambda p: p.line([(gx + 80, HILL_G - 190), (gx + 80, HILL_G - 120)], 1.4)), (120, 100, 70))
    c.put(c.mask(lambda p: p.ring(gx + 80, HILL_G - 112, 8, 1.6)), (120, 100, 70))
    c.put(c.mask(lambda p: (p.rect(gx + 1, HILL_G - 199, gx + 4, HILL_G), p.rect(gx, HILL_G - 199, gx + 89, HILL_G - 196))), (122, 78, 55))
    c.put(c.mask(lambda p: (p.rect(gx - 2, HILL_G - 190, gx + 12, HILL_G - 183), p.ellipse(gx + 6, HILL_G - 193, 2.1), p.ellipse(gx + 46, HILL_G - 193, 2.1))), (103, 88, 81))
    # A crow on its arm.
    c.put(c.mask(lambda p: (p.ellipse(gx + 40, HILL_G - 210, 10, 7), p.ellipse(gx + 50, HILL_G - 216, 5, 5),
                            p.poly([(gx + 54, HILL_G - 217), (gx + 62, HILL_G - 215), (gx + 54, HILL_G - 213)]),
                            p.poly([(gx + 32, HILL_G - 210), (gx + 20, HILL_G - 204), (gx + 30, HILL_G - 206)]))), NEAR_BLACK)
    c.put(c.mask(lambda p: [p.line([(gx + dx, HILL_G - 204), (gx + dx - 1, HILL_G - 200), (gx + dx + 3, HILL_G - 200)], 1.4) for dx in (38, 44)]), NEAR_BLACK)
    notice(c, 1618, 1926, 294, 332)
    # The founder's billboard, his face pasted over twice.
    bx0, bx1 = 2200, 2460
    c.put(c.mask(lambda p: [p.rect(x, 195, x + 10, HILL_G) for x in (bx0 + 20, bx1 - 30)]), TIMBER)
    board = c.mask(box(bx0, 158, bx1, 296))
    c.put(board, RED)
    c.put(c.mask(lambda p: p.ellipse((bx0 + bx1) / 2, 226, 47, 54)), PAPER)
    c.put(c.mask(lambda p: p.poly([(2300, 201), (2380, 188), (2369, 269), (2325, 274), (2290, 259)])), mix(PAPER, (0, 0, 0), 0.15))
    # A weathered stylized founder portrait, with the defacing strip kept.
    c.put(c.mask(lambda p: p.poly([(2298, 267), (2290, 278), (2269, 290), (2391, 290), (2374, 278), (2358, 267), (2341, 273), (2317, 273)])) * board, (62, 48, 45))
    c.put(c.mask(lambda p: p.poly([(2300, 218), (2300, 205), (2308, 196), (2321, 192), (2347, 194), (2358, 203), (2363, 215), (2358, 233), (2354, 247), (2345, 254), (2330, 258), (2317, 250), (2310, 239), (2306, 229)])), (173, 146, 111))
    c.put(c.mask(lambda p: p.poly([(2299, 218), (2299, 202), (2313, 192), (2342, 191), (2361, 201), (2364, 216), (2355, 210), (2340, 207), (2318, 211)])), (62, 49, 43))
    c.put(c.mask(lambda p: (p.line([(2332, 226), (2329, 240), (2338, 240)], 1.6), p.line([(2322, 248), (2343, 248)], 2.1))), (98, 71, 54))
    c.put(c.mask(box(2310, 220, 2354, 226)), NEAR_BLACK)
    c.put(c.mask(lambda p: [p.rect(x, 162, x + 2, 292) for x in (2204, 2454)]), (89, 56, 46))
    c.put(c.mask(lambda p: p.line([(2202, 159), (2458, 159)], 3)), (111, 75, 53))
    rim(c, board, 0.4)
    bent_tree(c, 2600, 160, -80)
    terrace(c)
    step = c.mask(lambda p: p.poly([(1968, 416), (2080, 416), (2068, HILL_G), (1979, HILL_G)]))
    c.put(step, (71, 54, 53))
    c.put(step * c.mask(lambda p: [p.rect(1968, y, 2080, y + 1.4) for y in (434, 449, 464)]), (49, 39, 40))
    c.put(c.mask(box(1968, 416, 2080, 420)), ROCK_LIGHT)


PIECES: Dict[str, Piece] = {
    "hamlet_belltower": Piece((TOWER[0] - 20, 0, TOWER[1] + 20, HAMLET_G), belltower),
    "hill_west": Piece((16, 200, 1616, HILL_FOOT), hill_west),
    "hill_east": Piece((1584, 140, HILL_W, HILL_FOOT), hill_east),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
