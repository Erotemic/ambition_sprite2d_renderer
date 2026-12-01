"""The Searchlight Moor (`evil_searchlight_moor`, Evil dimension): out of
town, west of the gate forest, under Castle Godwin's searchlights.

Use the room dimensions in `evil_moor/make_specs.py`.

- `moor_watchtower`: a ruined watchtower of black timber, its landings the
  room's ledges, a searchlight on top throwing a beam.
- `moor_statue`: the castle's founder in bronze, toppled on his face off his
  plinth, his arm on the ground still pointing; his back is walked on.
- `moor_wire`: barbed wire on stakes along the moor.
- `moor_bog`: the bog's murky water, reeds, a drowned cart, mist.

Near-black under the red sky, with a red rim; the searchlight's beam is the
one cold light. Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box
from .eureka_props import edge_line
from .evil_forest_props import NEAR_BLACK, PAL, rim

FLOOR = 656
TOWER_LANDINGS = ((1488, 1632, 560), (1536, 1664, 464), (1488, 1632, 368),
                  (1520, 1680, 272))
BOG_WALKS = ((496, 592, 608), (592, 720, 560), (752, 896, 560),
             (928, 1088, 560), (1104, 1264, 608))
TOWER_STEPS = ((1248, 1408, 544), (1408, 1504, 512), (1456, 1552, 416),
               (1600, 1728, 320), (1600, 1712, 416), (1648, 1760, 464),
               (1728, 1824, 512), (1776, 1872, 560))
STATUE_BACK = (1880, 2200, 600)
BOG = (592, 1104, 640)
BRONZE = (70, 60, 44)
TIMBER = (34, 26, 24)
BEAM = (200, 220, 255)
PLANK = (89, 55, 40)
CAP = (166, 115, 71)


def deck(c, x0, x1, y):
    # Deck top remains on the authored walk line.
    c.put(c.mask(box(x0, y, x1, y + 12)), (43, 29, 29))
    c.put(c.mask(box(x0 + 1, y + 3, x1 - 1, y + 10)), (102, 66, 48))
    c.put(c.mask(box(x0, y, x1, y + 3)), CAP)
    c.put(c.mask(lambda p: [p.line([(x, y + 3), (x + 1, y + 10)], 1.2) for x in range(x0 + 22, x1 - 5, 28)]), (55, 34, 32))
    c.put(c.mask(lambda p: [p.ellipse(x, y + 7, 1.6) for x in range(x0 + 8, x1 - 4, 19)]), (48, 43, 42))
    c.put(c.mask(lambda p: [p.ellipse(x - .3, y + 6.7, .7) for x in range(x0 + 8, x1 - 4, 19)]), (158, 129, 100))


def board(c, x0, x1, y0, y1, base):
    for x in (x0 + 10, x1 - 15):
        c.put(c.mask(box(x - 1, y1 - 6, x + 7, base)), (49, 34, 33))
        c.put(c.mask(box(x, y1 - 6, x + 2, base)), (104, 68, 54))
    c.put(c.mask(box(x0, y0, x1, y1)), (48, 32, 30))
    c.put(c.mask(box(x0 + 2, y0 + 2, x1 - 2, y1 - 2)), (106, 69, 49))
    c.put(c.mask(box(x0 + 5, y0 + 5, x1 - 5, y1 - 5)), (43, 31, 30))
    c.put(c.mask(lambda p: p.line([(x0 + 2, y1 - 2), (x0 + 2, y0 + 2), (x1 - 2, y0 + 2)], 1.2)), CAP)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.7) for x in (x0 + 3.5, x1 - 3.5) for y in (y0 + 3.5, y1 - 3.5)]), (176, 134, 87))


def watchtower(c, k):
    g = FLOOR
    oak, light, dark = (74, 48, 40), (133, 84, 61), (31, 24, 26)
    steel, rivet = (59, 55, 58), (151, 126, 107)
    # Substantial framing follows the same landings and step positions.
    posts = [[(1508, g), (1512, 250)], [(1672, g), (1668, 250)],
             [(1518, 272), (1526, 0)], [(1604, 272), (1594, 0)]]
    braces = [[(1510, y), (1670, y + 90)] for y in range(300, g - 90, 90)]
    braces += [[(1670, y), (1510, y + 90)] for y in range(300, g - 90, 90)]
    braces += [[(1521, 176), (1599, 111)], [(1599, 111), (1523, 59)], [(1523, 59), (1594, 7)]]
    c.put(c.mask(lambda p: [p.line(path, 8) for path in braces]), dark)
    c.put(c.mask(lambda p: [p.line(path, 5) for path in braces]), oak)
    c.put(c.mask(lambda p: [p.line([(x, y - 2) for x, y in path], 1.2) for path in braces]), light)
    m = c.mask(lambda p: [p.line(path, 14) for path in posts])
    c.put(m, dark)
    c.put(c.mask(lambda p: [p.line(path, 10) for path in posts]), oak)
    c.put(c.mask(lambda p: [p.line([(x - 4, y) for x, y in path], 2) for path in posts]), light)
    c.tone(m * (c.noise('watch_oak', 20, 48, 2) - .5), .22)
    c.put(c.mask(lambda p: [p.rect(x - 14, g - 15, x + 14, g) for x in (1508, 1672)]), (76, 60, 60))
    c.put(c.mask(lambda p: [p.rect(x - 14, g - 15, x + 14, g - 12) for x in (1508, 1672)]), (124, 95, 83))
    upper_y = (49, 124, 189, 246)
    c.put(c.mask(lambda p: (p.rect(1508, 1, 1612, 11), [p.rect(1518, y, 1603, y + 8) for y in upper_y])), dark)
    c.put(c.mask(lambda p: (p.rect(1509, 1, 1611, 8), [p.rect(1518, y, 1603, y + 5) for y in upper_y])), oak)
    c.put(c.mask(lambda p: [p.rect(1518, y, 1603, y + 2) for y in upper_y]), light)
    joints = [(x, y) for x in (1510, 1670) for y in (300, 390, 480, 570)] + [(x, y + 4) for x in (1523, 1600) for y in upper_y]
    c.put(c.mask(lambda p: [p.rect(x - 5, y - 5, x + 5, y + 5) for x, y in joints]), steel)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 2.1) for x, y in joints]), rivet)
    for x0, x1, y in TOWER_LANDINGS:
        c.put(c.mask(lambda p: p.rect(x0 + 5, y + 10, x1 - 5, y + 16)), dark)
        deck(c, x0, x1, y)
    supports = [(1280, 552), (1376, 552), (1448, 520), (1752, 519), (1812, 570), (1849, 570)]
    c.put(c.mask(lambda p: [p.rect(x - 1, top, x + 8, g) for x, top in supports]), dark)
    c.put(c.mask(lambda p: [p.rect(x, top, x + 5, g) for x, top in supports]), oak)
    c.put(c.mask(lambda p: [p.rect(x, top, x + 1.5, g) for x, top in supports]), light)
    # Each brace terminates on a real upright; no dangling decorative struts.
    brace_posts = ((1283, 1379), (1451, 1451), (1510, 1510), (1670, 1670),
                   (1670, 1670), (1670, 1755), (1755, 1815), (1815, 1852))
    post_top = {1283: 552, 1379: 552, 1451: 520, 1510: 250,
                1670: 250, 1755: 519, 1815: 570, 1852: 570}
    for (x0, x1, y), destinations in zip(TOWER_STEPS, brace_posts):
        for x, xp in zip((x0 + 8, x1 - 8), destinations):
            yp = min(g - 8, max(y + 43, post_top[xp] + 4))
            c.put(c.mask(lambda p: p.line([(x, y + 10), (xp, yp)], 7)), dark)
            c.put(c.mask(lambda p: p.line([(x, y + 10), (xp, yp)], 3.5)), oak)
        deck(c, x0, x1, y)
    board(c, 1244, 1456, 459, 520, 544)
    # Ruined hut: retain gaps and red-lit window, but give the cladding a
    # broken roof, framing and a proper window casing.
    hx0, hx1 = 1520, 1680
    rng = c.rand('hut')
    planks = [(x, x + rng.uniform(12, 18), 272 - rng.uniform(54, 66)) for x in np.arange(hx0, hx1 - 8, 20)]
    hut = c.mask(lambda p: [p.rect(x, top, xr, 272) for x, xr, top in planks])
    c.put(hut, oak)
    c.tone(hut * (c.noise('hut_grain', 8, 3, 2) - .5), .36)
    c.put(c.mask(lambda p: [p.line([(x + 2, top + 1), (x + 2, 270)], 1.5) for x, xr, top in planks]), light)
    c.put(c.mask(lambda p: (p.rect(hx0, 214, hx0 + 8, 272), p.rect(hx1 - 8, 210, hx1, 272), p.rect(hx0, 236, hx1, 242))), dark)
    c.put(c.mask(box(1606, 218, 1650, 253)), (32, 23, 24))
    c.put(c.mask(box(1610, 222, 1646, 248)), (174, 46, 30))
    c.put(c.mask(box(1610, 222, 1646, 229)), (240, 97, 48))
    c.put(c.mask(lambda p: (p.rect(1626, 222, 1629, 248), p.rect(1610, 233, 1646, 236))), dark)
    c.put(c.mask(lambda p: (p.line([(hx0 - 8, 214), (1580, 198), (1590, 202)], 8), p.line([(1640, 196), (hx1 + 10, 210)], 8), p.line([(1596, 204), (1614, 226)], 5))), dark)
    c.put(c.mask(lambda p: (p.line([(hx0 - 8, 212), (1580, 196), (1590, 200)], 3), p.line([(1640, 194), (hx1 + 10, 208)], 3))), (111, 78, 70))
    rim(c, hut, .3)
    # Lamp body and trunnion support, mounted on the roof beam.
    sx, sy = 1600, 196
    c.put(c.mask(box(sx - 4, 209, sx + 4, 272)), dark)
    c.put(c.mask(box(sx - 3, 211, sx, 270)), oak)
    c.put(c.mask(lambda p: (p.rect(sx - 9, sy + 8, sx + 9, 214), p.line([(sx - 9, sy + 10), (sx + 9, sy + 10), (sx + 15, sy - 4)], 4))), steel)
    c.put(c.mask(lambda p: p.ellipse(sx, sy - 6, 20, 14)), (30, 29, 34))
    c.put(c.mask(lambda p: p.ellipse(sx + 1, sy - 6, 17, 11)), (85, 81, 86))
    c.put(c.mask(lambda p: p.ellipse(sx - 13, sy - 9, 6, 10)), (171, 177, 183))
    c.put(c.mask(lambda p: p.ellipse(sx - 14, sy - 9, 4, 8)), (240, 250, 255))
    c.put(c.mask(lambda p: p.ellipse(sx + 8, sy - 2, 3)), rivet)
    beam = c.mask(lambda p: p.poly([(sx - 16, sy - 17), (sx - 10, sy - 2), (sx - 300, 40), (sx - 380, 0)]), blur=8)
    c.put(beam, BEAM, .22)


def statue(c, k):
    g = FLOOR
    x0, x1, back = STATUE_BACK
    shadow, metal, lit = (34, 36, 33), (91, 81, 57), (159, 135, 89)
    # Empty plinth, its cap and fracture preserved at the walk ledge.
    plinth = c.mask(lambda p: p.poly([(x1 + 14, g), (x1 + 80, g), (x1 + 76, g - 86), (x1 + 18, g - 92)]))
    c.put(plinth, (72, 64, 69))
    c.tone(plinth * (c.noise('plinth', 8, 2, 2) - .5), .3)
    c.put(plinth * c.mask(lambda p: (p.rect(x1 + 14, g - 12, x1 + 80, g - 9), p.line([(x1 + 29, g - 86), (x1 + 30, g - 13)], 2))), (48, 42, 47))
    c.put(c.mask(lambda p: p.line([(x1 + 40, g - 90), (x1 + 50, g - 60), (x1 + 44, g - 40), (x1 + 56, g - 21)], 2)), (32, 28, 33))
    c.put(c.mask(box(x1 + 29, g - 53, x1 + 67, g - 33)), (38, 31, 27))
    c.put(c.mask(box(x1 + 31, g - 51, x1 + 65, g - 35)), (147, 112, 63))
    c.put(c.mask(lambda p: (p.rect(x1 + 34, g - 47, x1 + 62, g - 46), p.rect(x1 + 37, g - 43, x1 + 60, g - 42), p.rect(x1 + 40, g - 39, x1 + 58, g - 38))), (78, 64, 45))
    c.put(c.mask(box(2208, 560, 2272, 575)), (95, 81, 76))
    c.put(c.mask(box(2208, 560, 2272, 564)), (154, 121, 86))
    # Horizontal figure: a coat-clad body and distinct trousers, boots, arm
    # and head, instead of one uninterrupted rectangular mass. The back
    # still reaches the exact original walk line from x0 to x1.
    far_leg = [(x0 + 192, back + 20), (x1 - 14, back + 24), (x1 + 2, g - 5), (x0 + 183, g - 3)]
    c.put(c.mask(lambda p: p.poly(far_leg)), shadow)
    coat = c.mask(lambda p: p.poly([(x0 - 4, g - 5), (x0 + 2, back + 12), (x0 + 29, back + 1), (x0 + 60, back), (x0 + 180, back), (x0 + 211, back + 6), (x0 + 226, back + 25), (x0 + 200, g - 5), (x0 + 85, g - 2), (x0 + 32, g - 4)]))
    c.put(coat, metal)
    c.tone(coat * np.clip((back + 24 - c.y) / 24, -1, 1), .42)
    c.put(coat * c.mask(lambda p: p.line([(x0 + 30, back + 10), (x0 + 80, back + 7), (x0 + 154, back + 13), (x0 + 206, back + 16)], 2.3)), lit)
    # Trousers and heel of the near boot.
    leg = c.mask(lambda p: p.poly([(x0 + 192, back + 5), (x0 + 240, back + 8), (x1 - 10, back + 8), (x1, back + 14), (x1, g - 6), (x0 + 205, g - 9), (x0 + 194, g - 19)]))
    c.put(leg, (78, 70, 50))
    c.put(leg * c.mask(lambda p: p.line([(x0 + 221, back + 19), (x0 + 264, back + 18), (x1 - 7, back + 22)], 2)), lit, .6)
    for yoff in (6, -16):
        boot = c.mask(lambda p: p.poly([(x1 - 19, g - 5), (x1 - 16, back + yoff + 3), (x1 - 7, back + yoff), (x1 + 14, back + yoff), (x1 + 16, g - 6), (x1 + 5, g - 4)]))
        c.put(boot, (48, 45, 35))
        c.put(boot * c.mask(box(x1 + 10, back + yoff, x1 + 16, g)), (31, 31, 28))
        c.put(boot * c.mask(lambda p: p.line([(x1 - 16, back + yoff + 5), (x1 + 9, back + yoff + 2)], 2)), (127, 109, 72))
    # Belt, coat tails, collar, folds and epaulette.
    c.put(coat * c.mask(lambda p: (p.poly([(x0 + 147, back), (x0 + 160, back), (x0 + 165, g), (x0 + 151, g)]), p.line([(x0 + 162, back + 26), (x0 + 205, back + 34)], 2.8), p.poly([(x0 + 15, back + 9), (x0 + 39, back + 5), (x0 + 47, back + 21), (x0 + 26, back + 31)]))), (50, 43, 32))
    c.put(coat * c.mask(lambda p: (p.line([(x0 + 150, back + 2), (x0 + 155, g - 7)], 1.5), p.line([(x0 + 35, back + 13), (x0 + 42, back + 21)], 2), p.line([(x0 + 168, back + 28), (x0 + 201, back + 36)], 1.5))), lit)
    # Fallen head, facing down: ear, hairline, nose and closed jaw in profile.
    head = c.mask(lambda p: p.poly([(x0 + 8, g - 24), (x0 + 1, g - 39), (x0 - 12, g - 48), (x0 - 30, g - 46), (x0 - 40, g - 36), (x0 - 39, g - 18), (x0 - 32, g - 9), (x0 - 28, g - 2), (x0 - 21, g - 5), (x0 - 17, g - 2), (x0 - 5, g - 4), (x0 + 6, g - 14)]))
    c.put(head, (113, 96, 65))
    c.put(head * c.mask(lambda p: p.poly([(x0 + 4, g - 25), (x0 + 2, g - 43), (x0 - 12, g - 48), (x0 - 32, g - 46), (x0 - 40, g - 34), (x0 - 27, g - 31), (x0 - 17, g - 37), (x0 - 7, g - 25)])), (64, 60, 43))
    c.put(c.mask(lambda p: (p.ellipse(x0 - 12, g - 25, 5, 7), p.line([(x0 - 29, g - 12), (x0 - 23, g - 9)], 1.5))), (142, 120, 81))
    c.put(c.mask(lambda p: p.ellipse(x0 - 12, g - 25, 2.3, 4)), (65, 59, 43))
    # Bent pointing arm and articulated hand, partially underneath the head.
    sleeve = c.mask(lambda p: p.poly([(x0 + 36, back + 15), (x0 + 49, back + 26), (x0 + 32, g - 6), (x0 - 37, g - 5), (x0 - 73, g - 8), (x0 - 75, g - 18), (x0 - 38, g - 24), (x0 + 3, g - 21)]))
    c.put(sleeve, (83, 73, 51))
    c.put(sleeve * c.mask(lambda p: p.line([(x0 + 37, back + 20), (x0 + 9, g - 18), (x0 - 37, g - 20), (x0 - 72, g - 16)], 2.4)), lit)
    c.put(c.mask(lambda p: p.poly([(x0 - 72, g - 18), (x0 - 93, g - 17), (x0 - 103, g - 14), (x0 - 122, g - 15), (x0 - 122, g - 11), (x0 - 100, g - 10), (x0 - 98, g - 6), (x0 - 83, g - 5), (x0 - 72, g - 8)])), (116, 98, 65))
    c.put(c.mask(lambda p: p.line([(x0 - 100, g - 9), (x0 - 91, g - 10), (x0 - 86, g - 7)], 1.5)), shadow)
    # Oxidation follows the cast contours; retain a bronze rather than cloth read.
    figure = np.maximum.reduce([coat, leg, sleeve, head])
    c.tone(figure * (c.noise('bronze', 10, 3, 2) - .5), .2)
    rng = c.rand('verdigris')
    patina = c.mask(lambda p: [p.line([(x, back + 4), (x + rng.uniform(-3, 3), back + rng.uniform(16, 48))], rng.uniform(2, 6)) for x in [rng.uniform(x0, x1) for _ in range(20)]], blur=1.4)
    c.put(patina * figure, (61, 111, 87), .48)
    edge_line(c, x0 + 30, x0 + 182, back, lit, 2)
    rim(c, figure, .32)
    board(c, 1938, 2158, 485, 544, 600)
    board(c, 2129, 2367, 396, 433, 560)


def wire(c, k):
    g = FLOOR
    for xa, xb in ((360, 560), (1150, 1460)):
        stakes = list(np.arange(xa, xb + 1, 60))
        c.put(c.mask(lambda p: [p.poly([(x - 3, g), (x + 4, g), (x + 7, g - 44), (x + 3, g - 49), (x, g - 44)]) for x in stakes]), (54, 38, 34))
        c.put(c.mask(lambda p: [p.line([(x - 1, g - 1), (x + 2, g - 43)], 1.7) for x in stakes]), (111, 72, 50))
        for h in (14, 28, 40):
            pts = [(x, g - h + 2.8 * math.sin(math.pi * (x - xa) / 60) ** 2) for x in np.linspace(xa + 4, xb, 100)]
            c.put(c.mask(lambda p: p.line(pts, 2.1)), (38, 36, 40))
            c.put(c.mask(lambda p: p.line([(x, y - .5) for x, y in pts], 1)), (125, 112, 109))
            c.put(c.mask(lambda p: [p.line([(x - 3, y - 3), (x + 3, y + 3)], 1.1) for x, y in pts[::7]] + [p.line([(x + 3, y - 3), (x - 3, y + 3)], 1.1) for x, y in pts[::7]]), (136, 123, 117))
            c.put(c.mask(lambda p: [p.ellipse(x + 4 * h / 44, g - h, 1.9) for x in stakes]), (163, 136, 110))
    board(c, 267, 515, 475, 535, g)


def bog(c, k):
    x0, x1, top = BOG
    rng = c.rand("reeds")
    reeds = [x for x in list(np.arange(x0 - 30, x0 + 40, 6)) + list(np.arange(x1 - 40, x1 + 30, 6))]
    c.put(c.mask(lambda p: [p.line([(x, FLOOR + 10), (x + rng.uniform(-6, 6), FLOOR - rng.uniform(20, 46))], 1.4) for x in reeds]), (40, 46, 34))
    c.put(c.mask(lambda p: [p.ellipse(x + rng.uniform(-6, 6), FLOOR - rng.uniform(30, 46), 2, 6) for x in reeds[::3]]), (60, 40, 30))
    # A partially submerged wooden cart with a broken sideboard, iron tyre
    # and axle. Its waterline and the platforms are unchanged.
    c.put(c.mask(lambda p: p.poly([(810, top + 9), (816, top - 8), (884, top - 16), (921, top - 5), (909, top + 10)])), (58, 42, 32))
    c.put(c.mask(lambda p: p.line([(815, top - 7), (884, top - 15), (920, top - 4)], 2)), (121, 85, 55))
    c.put(c.mask(lambda p: [p.line([(x, top - 7), (x + 1, top + 6)], 1.4) for x in range(827, 908, 17)]), (32, 28, 25))
    c.put(c.mask(lambda p: p.ring(860, top + 4, 24, 5)) * (c.y < top + 8), (83, 76, 66))
    # The drowned cart: a wheel and a shaft out of the water.
    c.put(c.mask(lambda p: (p.ring(860, top + 4, 24, 3), [p.line([(860, top + 4), (860 + 24 * math.cos(a), top + 4 + 24 * math.sin(a))], 1.6) for a in np.linspace(math.pi, 2 * math.pi, 5)])) * (c.y < top + 8), TIMBER)
    c.put(c.mask(lambda p: p.line([(900, top + 6), (960, top - 30)], 4)), TIMBER)
    # The water, murky (the room's water is the murky kind, and has no
    # picture of its own): brown-green, scum on it, a bubble or two.
    water = c.mask(box(x0, top, x1, 720))
    c.put(water, (44, 40, 26), 0.88)
    c.tone(water * np.clip((c.y - top) / 60, 0, 1), -0.4)
    edge_line(c, x0, x1, top, (96, 96, 60), 2)
    c.put(c.mask(lambda p: [p.ellipse(rng.uniform(x0 + 20, x1 - 20), top + 2, rng.uniform(10, 30), 2.5) for _ in range(9)]), (80, 96, 44), 0.8)
    c.put(c.mask(lambda p: [p.ring(x, top - 2, 3, 0.8) for x in (700, 1010, 1040)]), (120, 120, 80), 0.8)
    for _ in range(10):
        fx, fw = rng.uniform(x0, x1), rng.uniform(40, 120)
        c.put(c.mask(lambda p: p.ellipse(fx, top - 4, fw, 10), blur=8), (150, 140, 150), 0.14)
    # Small algae patches and interrupted ripples, not a solid flat water strip.
    rng = c.rand('bog_surface')
    marks = [(rng.uniform(x0 + 8, x1 - 8), rng.uniform(top + 4, top + 25), rng.uniform(5, 24)) for _ in range(25)]
    c.put(c.mask(lambda p: [p.line([(x - w, y), (x, y + .8), (x + w, y)], 1.0) for x, y, w in marks]) * water, (92, 91, 57), .33)
    for left, right, y in BOG_WALKS:
        footing = 720 if x0 <= (left + right) // 2 < x1 else FLOOR
        for x in (left + 13, right - 18):
            c.put(c.mask(box(x - 1, y + 8, x + 8, footing)), (43, 31, 29))
            c.put(c.mask(box(x, y + 8, x + 5, footing)), (95, 61, 43))
            c.put(c.mask(box(x, y + 8, x + 1.5, footing)), (137, 91, 56))
            c.put(c.mask(lambda p: p.line([(x + 3, y + 44), (x + 24, y + 8)], 7)), (43, 31, 29))
            c.put(c.mask(lambda p: p.line([(x + 3, y + 44), (x + 24, y + 8)], 3.5)), PLANK)
        deck(c, left, right, y)
        c.put(c.mask(lambda p: [p.rect(x, y - 7, x + 3, y + 11)
                                for x in (left + 3, right - 6)]), (131, 108, 79))
    board(c, 714, 934, 475, 535, 560)


PIECES: Dict[str, Piece] = {
    "moor_watchtower": Piece((1180, 0, 1888, FLOOR), watchtower),
    "moor_statue": Piece((1740, 390, 2380, FLOOR), statue),
    "moor_wire": Piece((200, 460, 1480, FLOOR), wire),
    "moor_bog": Piece((480, 460, 1272, 720), bog),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
