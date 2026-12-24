"""Burdock's farm, east of Hobford (`hobford_east_farm`), and the river under the valley.

The wind pump lifts the pond's water to the fields. Its tower is still and its
wheel turns, so they are two props. The scarecrow's coat moves in the wind and
a crow sits on its arm. A fish leaps in the pond now and then.

Each piece is drawn from its own top left and stands on the bottom of its
frame. The boards a body stands on are at the heights that the room uses
(`generators/intro/make_specs.py`: `PUMP_BOARDS`, `WAGON_TOP`, `BARN_*`). No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import INK, Piece, targets
from ._town_kit import box, mix, scale
from .hill_village_props import _street_stone, _street_thatch

OAK = (142, 98, 60)
OAK_DARK = (98, 66, 42)
IRON = (74, 80, 86)
TIN = (176, 188, 192)
RED = (178, 70, 54)
HAY = (222, 184, 88)
HAY_DARK = (176, 134, 58)
CLOTH = (94, 112, 146)
STRAW = (232, 200, 116)


def beam(c, a, b, width, colour=OAK):
    (x0, y0), (x1, y1) = a, b
    c.put(c.mask(lambda p: p.line([a, b], width)), scale(colour, .72))
    c.put(c.mask(lambda p: p.line([(x0 - .4, y0 - .4), (x1 - .4, y1 - .4)], width * .66)), colour)
    c.put(c.mask(lambda p: p.line([(x0 - width * .2, y0 - width * .2), (x1 - width * .2, y1 - width * .2)], max(.6, width * .16))),
          mix(colour, (255, 255, 255), .28))


def board(c, x0, x1, y):
    c.put(c.mask(box(x0, y, x1, y + 8)), OAK_DARK)
    c.put(c.mask(box(x0, y, x1, y + 5.4)), OAK)
    c.put(c.mask(box(x0, y, x1, y + 1.6)), mix(OAK, (255, 255, 255), .32))
    c.put(c.mask(lambda p: [p.ellipse(x, y + 4, .9) for x in (x0 + 5, (x0 + x1) / 2, x1 - 5)]), IRON)


PUMP_W, PUMP_H = 128, 268
#: Each board: x0, x1 in the frame, and its height over the bank.
PUMP_BOARDS = ((16, 80, 64), (48, 112, 128), (16, 80, 192))


def pump_tower(c, k):
    g = PUMP_H
    top = g - 236
    left = lambda y: 14 + (g - y) * .115
    right = lambda y: 114 - (g - y) * .115
    # The rod and the pipe run down the middle to the pump.
    c.put(c.mask(box(62.6, top, 65.4, g - 20)), IRON)
    for y0, y1 in ((g - 4, g - 64), (g - 64, g - 128), (g - 128, g - 192), (g - 192, top + 4)):
        beam(c, (left(y0), y0), (right(y1), y1), 3.4, OAK_DARK)
        beam(c, (right(y0), y0), (left(y1), y1), 3.4, OAK_DARK)
        beam(c, (left(y1), y1), (right(y1), y1), 4, OAK)
    beam(c, (left(g), g), (left(top), top), 7.4)
    beam(c, (right(g), g), (right(top), top), 7.4)
    for x0, x1, up in PUMP_BOARDS:
        board(c, x0, x1, g - up)
    c.put(c.mask(box(left(top) - 5, top - 4, right(top) + 5, top + 3)), OAK)
    c.put(c.mask(box(60, top - 24, 68, top - 2)), IRON)
    # The pump, its spout and the trough.
    c.put(c.mask(box(57, g - 40, 71, g)), RED)
    c.put(c.mask(box(57, g - 40, 60, g)), mix(RED, (255, 255, 255), .3))
    c.put(c.mask(box(54, g - 43, 74, g - 38)), IRON)
    beam(c, (70, g - 30), (88, g - 26), 5, IRON)
    c.put(c.mask(lambda p: p.poly([(74, g - 15), (124, g - 15), (120, g), (78, g)])), OAK_DARK)
    c.put(c.mask(lambda p: p.poly([(74, g - 15), (124, g - 15), (122.4, g - 9), (75.6, g - 9)])), OAK)
    c.put(c.mask(box(78, g - 17, 120, g - 14)), (120, 184, 198))


def pump_wheel(c, k, t):
    """Twelve tin blades. One loop is one blade, so the wheel does not jump."""
    cx, cy, r = 64, 64, 56
    turn = t * math.tau / 12
    # The tail is behind the wheel.
    beam(c, (cx, cy), (cx + 66, cy + 2), 3, IRON)
    c.put(c.mask(lambda p: p.poly([(112, 44), (146, 38), (146, 90), (112, 84), (120, 64)])), RED)
    c.put(c.mask(lambda p: p.poly([(116, 58), (146, 57), (146, 71), (116, 70), (120, 64)])), (236, 226, 204))
    for i in range(12):
        a = turn + i * math.tau / 12
        at = lambda d, o: (cx + d * math.cos(a) - o * math.sin(a), cy + d * math.sin(a) + o * math.cos(a))
        lit = .82 + .24 * math.cos(a + 2.2)
        c.put(c.mask(lambda p: p.poly([at(17, -3), at(r, -10), at(r + 2, 5), at(17, 3)])), scale(TIN, lit))
        c.put(c.mask(lambda p: p.poly([at(17, 1), at(r + 1, 1), at(r + 2, 5), at(17, 3)])), scale(TIN, lit * .72))
        c.put(c.mask(lambda p: p.line([at(6, 0), at(r - 4, 0)], 1.5)), IRON)
    c.put(c.mask(lambda p: [p.ring(cx, cy, r - 14, 1.8), p.ring(cx, cy, 20, 1.6)]), IRON)
    c.put(c.mask(lambda p: p.ellipse(cx, cy, 8)), IRON)
    c.put(c.mask(lambda p: p.ellipse(cx, cy, 5.4)), RED)
    c.put(c.mask(lambda p: p.ellipse(cx - 1.4, cy - 1.6, 1.8)), (240, 206, 190))


WAGON_W, WAGON_H, WAGON_TOP = 152, 96, 64


def hay_wagon(c, k):
    g = WAGON_H
    rng = c.rand("hay")
    bed = g - 34
    # The load: two courses of bales and a loose top. The top is the board.
    for x, y, w, h in ((18, g - 64 + 4, 38, 26), (58, g - 64 + 4, 38, 26), (98, g - 64 + 4, 36, 26)):
        bale = c.mask(box(x, y, x + w, y + h))
        c.put(bale, HAY)
        c.tone(bale * np.clip((c.y - y) / h, 0, 1), -.2)
        c.put(bale * c.mask(lambda p: [p.line([(a, b), (a + rng.uniform(5, 11), b + rng.uniform(-1.4, 1.4))], .8)
                                       for a, b in ((rng.uniform(x, x + w), rng.uniform(y, y + h)) for _ in range(26))]), HAY_DARK, .8)
        c.put(c.mask(box(x + w * .28, y, x + w * .28 + 1.8, y + h)), OAK_DARK)
        c.put(c.mask(box(x + w * .7, y, x + w * .7 + 1.8, y + h)), OAK_DARK)
    c.put(c.mask(lambda p: [p.ellipse(20 + i * 7.3, g - 62 + 2 * math.sin(i * 1.7), 7, 4) for i in range(16)]), HAY)
    c.put(c.mask(lambda p: [p.line([(x, g - 61), (x + rng.uniform(-6, 6), g - 61 - rng.uniform(3, 9))], 1) for x in range(18, 134, 4)]), STRAW)
    for x in (12, 140):
        beam(c, (x, bed + 4), (x + (-6 if x < 70 else 6), g - 72), 4.4)
    c.put(c.mask(box(6, bed, 146, bed + 9)), OAK_DARK)
    c.put(c.mask(box(6, bed, 146, bed + 6)), OAK)
    c.put(c.mask(box(6, bed, 146, bed + 1.6)), mix(OAK, (255, 255, 255), .3))
    for x, r in ((34, 16), (116, 19)):
        y = g - r
        c.put(c.mask(lambda p: p.ring(x, y, r, 4.6)), OAK_DARK)
        c.put(c.mask(lambda p: p.ring(x, y, r - .8, 2.6)), OAK)
        for a in np.arange(0, math.tau, math.tau / 8):
            c.put(c.mask(lambda p: p.line([(x, y), (x + (r - 3) * math.cos(a), y + (r - 3) * math.sin(a))], 2.2)), OAK)
        c.put(c.mask(lambda p: p.ring(x, y, r, 1.4)), IRON)
        c.put(c.mask(lambda p: p.ellipse(x, y, 4)), IRON)
    # The shafts rest on the grass.
    beam(c, (8, bed + 7), (0, g - 3), 4)


#: The hay barn on the pond's west bank. Its walls are x 16..240 of the frame.
#: Heights over the bank: the two stacks a body climbs, the loft and the eave.
BARN_W, BARN_H = 256, 300
BARN_STACKS = ((176, 232, 64), (112, 168, 128))
BARN_LOFT, BARN_EAVE = 176, 240
BARN_RED = (150, 66, 50)
BARN_INSIDE = (66, 46, 38)


def _bale(c, x, y, w, h, rng):
    m = c.mask(box(x, y, x + w, y + h))
    c.put(m, HAY)
    c.tone(m * np.clip((c.y - y) / h, 0, 1), -.26)
    c.put(m * c.mask(lambda p: [p.line([(a, b), (a + rng.uniform(4, 10), b + rng.uniform(-1.4, 1.4))], .8)
                                for a, b in ((rng.uniform(x, x + w), rng.uniform(y, y + h)) for _ in range(int(w * h / 34)))]), HAY_DARK, .8)
    c.put(c.mask(box(x, y, x + w, y + 1.5)), STRAW)
    c.put(c.mask(lambda p: [p.line([(x + w * u, y), (x + w * u, y + h)], 1.6) for u in (.28, .7)]), OAK_DARK)
    c.put(c.mask(lambda p: [p.line([(x + .5, y + h), (x + w - .5, y + h)], 1.2), p.line([(x + w - .5, y), (x + w - .5, y + h)], 1)]), scale(HAY_DARK, .7))


def hay_barn(c, k):
    """An open barn: a stone foot, a loft full of hay, a thatched roof. The
    front is open, so what is in it is seen, and a body goes through."""
    g, x0, x1 = BARN_H, 16, 240
    loft, eave = g - BARN_LOFT, g - BARN_EAVE
    rng = c.rand("barn")
    # The back wall, inside: dark boards with light between some of them.
    c.put(c.mask(box(x0, eave, x1, g)), BARN_INSIDE)
    edges = list(np.arange(x0, x1, 11.2))
    c.put(c.mask(lambda p: [p.line([(x, eave), (x, g)], 1.3) for x in edges]), scale(BARN_INSIDE, .58))
    for x in edges:
        c.tone(c.mask(box(x + 1, eave, x + 10.4, g)), rng.uniform(-.12, .16))
    slits = [(x, y, rng.uniform(16, 40)) for x in edges[1::3] for y in (eave + rng.uniform(8, 20), loft + rng.uniform(20, 70))]
    c.put(c.mask(lambda p: [p.line([(x, y), (x, min(y + h, g - 24))], 1.1) for x, y, h in slits]), (236, 206, 140), .8)
    c.put(c.mask(lambda p: [p.poly([(x, y), (x, y + h), (x - 30, y + h + 34), (x - 24, y + 30)]) for x, y, h in slits], blur=2.4)
          * c.mask(box(x0, eave, x1, g)), (236, 206, 140), .1)
    c.tone(c.mask(box(x0, eave, x1, eave + 26), blur=6) * c.mask(box(x0, eave, x1, g)), -.5)
    c.tone(c.mask(box(x0, loft, x1, loft + 30), blur=7) * c.mask(box(x0, loft, x1, g)), -.45)
    # Tools on the wall below: a fork, a rake and a lantern.
    beam(c, (52, g - 104), (46, g - 34), 2.6)
    c.put(c.mask(lambda p: [p.line([(46 + d, g - 34), (45 + d * 1.2, g - 18)], 1.3) for d in (-5, 0, 5)] + [p.line([(40.4, g - 34), (52, g - 33)], 1.4)]), IRON)
    beam(c, (74, g - 108), (76, g - 30), 2.6)
    c.put(c.mask(lambda p: [p.line([(66, g - 30), (86, g - 29)], 2.4)] + [p.line([(x, g - 30), (x, g - 23)], 1.2) for x in range(67, 87, 4)]), OAK_DARK)
    # Hay at the back of the loft, in a heap under the roof.
    heap = [(x0 + 8, loft), (x0 + 14, loft - 24), (x0 + 40, loft - 40), (x0 + 76, loft - 34), (x0 + 104, loft - 14), (x0 + 118, loft)]
    m = c.mask(lambda p: p.poly(heap))
    c.put(m, scale(HAY, .74))
    c.put(m * c.mask(lambda p: [p.line([(a, b), (a + rng.uniform(-7, 7), b + rng.uniform(2, 7))], 1) for a, b in
                                ((rng.uniform(x0 + 8, x0 + 118), rng.uniform(loft - 42, loft)) for _ in range(150))]), scale(HAY_DARK, .8), .85)
    for x, y in ((166, loft - 24), (202, loft - 24), (184, loft - 48)):
        _bale(c, x, y, 34, 24, rng)
    # The two stacks: whole bales to the ground, in shade under the upper one.
    for a, b, up in BARN_STACKS:
        for row in range(up // 32):
            shift = 0 if row % 2 else 28
            y = g - up + row * 32
            for x in np.arange(a - shift, b, 56):
                lo, hi = max(a, x), min(b, x + 56)
                if hi - lo > 6:
                    _bale(c, lo, y, hi - lo, 32, rng)
        c.put(c.mask(lambda p: [p.line([(x, g - up + .5), (x + rng.uniform(-5, 5), g - up - rng.uniform(1.5, 4))], .9) for x in range(int(a) + 3, int(b), 5)]), STRAW)
    # The loft's floor and the frame. The side posts have boards on them.
    c.put(c.mask(box(x0, loft, x1, loft + 9)), OAK_DARK)
    c.put(c.mask(box(x0, loft, x1, loft + 6)), OAK)
    c.put(c.mask(box(x0, loft, x1, loft + 1.7)), mix(OAK, (255, 255, 255), .34))
    c.put(c.mask(lambda p: [p.line([(x, loft + 1.8), (x, loft + 6)], .9) for x in range(x0 + 12, x1, 24)]), OAK_DARK)
    for a, b in ((x0, x0 + 13), (x1 - 13, x1)):
        # Each wall stops at the loft: the way through is open there.
        for lo, hi in ((loft + 9, g - 26),):
            side = c.mask(box(a, lo, b, hi))
            c.put(side, BARN_RED)
            c.tone(side * (c.noise(("side", a), 14, 40, 3) - .5), .34)
            c.put(c.mask(lambda p: p.line([((a + b) / 2, lo), ((a + b) / 2, hi)], 1.1)), scale(BARN_RED, .55))
            c.put(c.mask(box(a, lo, a + 1.4, hi)), mix(BARN_RED, (255, 226, 190), .4))
    for x in (x0 + 5, 104, x1 - 5):
        beam(c, (x, g), (x, eave + 2), 7.4)
        beam(c, (x + (15 if x < 200 else -15), loft - 1), (x, loft - 22), 3.6, OAK_DARK)
        beam(c, (x + (17 if x < 200 else -17), loft + 9), (x, loft + 28), 4, OAK_DARK)
    beam(c, (x0, eave + 7), (x1, eave + 7), 7)
    # The low red doors stand open against the ends.
    for a, b, d in ((x0 - 14, x0 + 1, 1), (x1 - 1, x1 + 14, -1)):
        top = loft + 34
        leaf = c.mask(lambda p: p.poly([(a, top + (5 if d > 0 else 0)), (b, top + (0 if d > 0 else 5)), (b, g - 2), (a, g - 2)]))
        c.put(leaf, scale(BARN_RED, 1.08))
        c.put(leaf * c.mask(lambda p: [p.line([(a + (b - a) * u, top), (a + (b - a) * u, g)], .9) for u in (.33, .66)]), scale(BARN_RED, .6))
        for y in (top + 14, g - 20):
            c.put(leaf * c.mask(box(a, y, b, y + 4.4)), (222, 206, 176))
        c.put(leaf * c.mask(lambda p: p.line([(a, g - 20), (b, top + 18)], 3)), (222, 206, 176))
    for a, b in ((x0 - 2, x0 + 15), (x1 - 15, x1 + 2)):
        _street_stone(c, a, g - 26, b, g, LIMESTONE, ("barn foot", a), course=9, span=13)
    _street_thatch(c, x0 + 4, x1 - 4, eave, 8, "barn thatch")
    # A round owl hole in the thatch.
    c.put(c.mask(lambda p: p.ellipse(128, eave - 20, 9, 8)), scale(HAY_DARK, .6))
    c.put(c.mask(lambda p: p.ellipse(128, eave - 19.4, 7, 6.2)), (36, 26, 24))


#: The hay sling and the rope it runs on, over the pond: the rope goes from
#: the barn's roof to the top of the wind pump.
SLING_W, SLING_H, SLING_TOP = 128, 124, 84
ROPE_W, ROPE_H = 424, 40


def hay_sling(c, k):
    """Two bales on a plank bed under a pulley. The bed's hay is the floor."""
    rng = c.rand("sling")
    x0, x1, y = 16, 112, SLING_TOP
    for x in (x0 + 4, x1 - 4):
        c.put(c.mask(lambda p: p.line([(64, 15), (x, y + 24)], 2.2)), scale(STRAW, .5))
        c.put(c.mask(lambda p: p.line([(64, 15), (x, y + 24)], 1.2)), STRAW)
    c.put(c.mask(lambda p: p.ring(64, 8, 7, 3)), IRON)
    c.put(c.mask(lambda p: p.ellipse(64, 8, 2.4)), mix(IRON, (255, 255, 255), .4))
    c.put(c.mask(box(61.6, 8, 66.4, 19)), IRON)
    for x in (x0, 64):
        _bale(c, x, y, 48, 23, rng)
    c.put(c.mask(lambda p: [p.line([(x, y + .5), (x + rng.uniform(-5, 5), y - rng.uniform(1, 3.4))], .9) for x in range(x0 + 2, x1, 4)]), STRAW)
    c.put(c.mask(box(x0 - 3, y + 23, x1 + 3, y + 30)), OAK_DARK)
    c.put(c.mask(box(x0 - 3, y + 23, x1 + 3, y + 27.6)), OAK)
    c.put(c.mask(lambda p: [p.line([(x, y + 30), (x + d, y + 30 + h)], .9) for x, d, h in ((26, -2, 6), (41, 1, 8), (70, 2, 5), (88, -1, 9), (101, 2, 6))]), STRAW)


def sling_rope(c, k):
    """The rope is straight: the sling keeps one height."""
    y = 30
    beam(c, (0, 18), (18, y - 2), 5)
    beam(c, (2, 38), (16, y), 4, OAK_DARK)
    beam(c, (ROPE_W - 5, ROPE_H), (ROPE_W - 5, 14), 6)
    beam(c, (ROPE_W - 24, ROPE_H), (ROPE_W - 6, 22), 3.6, OAK_DARK)
    c.put(c.mask(lambda p: p.line([(12, y), (ROPE_W - 5, y)], 2.6)), scale(STRAW, .46))
    c.put(c.mask(lambda p: p.line([(12, y - .4), (ROPE_W - 5, y - .4)], 1.4)), STRAW)
    for x in (14, ROPE_W - 6):
        c.put(c.mask(lambda p: p.ring(x, y, 5, 2.4)), IRON)


def scarecrow(c, k, t):
    g = 118
    wind = math.sin(math.tau * t)
    beam(c, (48, g), (48, 22), 5)
    beam(c, (8, 46), (88, 42), 4.4)
    s, q = 3.2 * wind, 2.2 * math.sin(math.tau * (t - .2))
    coat = [(28, 38), (68, 37), (66, 60), (72 + s, 92 + q), (58 + s, 88), (49 + s, 95 - q), (38 + s, 88), (24 + s, 92 + q), (31, 60)]
    c.put(c.mask(lambda p: p.poly(coat)), CLOTH)
    c.put(c.mask(lambda p: p.poly([(48, 38), (68, 37), (66, 60), (72 + s, 92 + q), (58 + s, 88), (49 + s, 95 - q)])), scale(CLOTH, .84))
    for x0, x1, y, w in ((8, 32, 45, wind), (66, 88, 42, -wind)):
        c.put(c.mask(lambda p: p.poly([(x0, y - 6), (x1, y - 7), (x1, y + 9), (x0 + 2, y + 11 + w)])), CLOTH)
    for x, d in ((9, -1), (91, 1)):
        c.put(c.mask(lambda p: [p.line([(x, 43), (x + d * 7, 38 + i * 3.4 + wind)], 1.3) for i in range(5)]), STRAW)
    c.put(c.mask(lambda p: p.poly([(40, 66), (50, 65), (51, 75), (41, 76)])), RED)
    c.put(c.mask(lambda p: [p.line([(x, 65), (x + .4, 68)], .8) for x in (42, 45.5, 49)]), STRAW)
    # The head is a sack; the hat is Burdock's old one.
    c.put(c.mask(lambda p: p.ellipse(48, 25, 13, 13.6)), (222, 200, 156))
    c.put(c.mask(lambda p: p.ellipse(52, 27, 9, 11)), (204, 180, 134), .6)
    for x in (43, 53):
        c.put(c.mask(lambda p: [p.line([(x - 2, 21), (x + 2, 25)], 1.3), p.line([(x + 2, 21), (x - 2, 25)], 1.3)]), (60, 46, 38))
    c.put(c.mask(lambda p: p.line([(41, 31), (45, 33), (51, 33), (55, 30.5)], 1.4)), (60, 46, 38))
    c.put(c.mask(lambda p: p.poly([(28, 15), (68, 13), (66, 18), (30, 20)])), HAY_DARK)
    c.put(c.mask(lambda p: p.poly([(37, 16), (40, 2), (55, 1), (59, 14)])), HAY)
    c.put(c.mask(lambda p: p.poly([(37.4, 14), (58.6, 12), (59, 15), (37, 17)])), RED)
    # The crow is not afraid of it. It bobs, and looks about once a loop.
    look = 1 if .35 < t < .7 else -1
    y = 27 + (1.2 if .5 < (t * 4) % 1 else 0)
    c.put(c.mask(lambda p: p.poly([(70, y + 6), (80, y - 1), (89, y + 7), (98, y + 14), (84, y + 15), (75, y + 14)])), (44, 46, 58))
    c.put(c.mask(lambda p: p.poly([(80, y + 3), (91, y + 11), (81, y + 12)])), (72, 76, 98))
    hx = 77 if look < 0 else 80
    c.put(c.mask(lambda p: p.ellipse(hx, y, 5.6, 5)), (44, 46, 58))
    c.put(c.mask(lambda p: p.poly([(hx + look * 4, y - 1.6), (hx + look * 12, y + .8), (hx + look * 4, y + 2.4)])), (226, 170, 70))
    c.put(c.mask(lambda p: p.ellipse(hx + look * 1.8, y - 1, 1.3)), (246, 244, 232))
    for x in (80, 84):
        c.put(c.mask(lambda p: p.line([(x, y + 13), (x, 43)], 1.1)), (226, 170, 70))


def fish_leap(c, k, t):
    """A trout goes over in an arc. Most of the loop is only still water."""
    w = 104
    surface = 66
    u = t / .34
    if u < 1:
        x, y = 16 + 72 * u, surface - 50 * 4 * u * (1 - u)
        a = math.atan2(-50 * 4 * (1 - 2 * u), 72)
        ca, sa = math.cos(a), math.sin(a)
        at = lambda dx, dy: (x + dx * ca - dy * sa, y + dx * sa + dy * ca)
        flick = 3 * math.sin(math.tau * u * 3)
        body = [at(d, s * h) for s in (1, -1) for d, h in
                (((13, 0), (8, 4), (0, 5.4), (-8, 3), (-12, 1)) if s > 0 else ((-12, 1), (-8, 3), (0, 5.4), (8, 4), (13, 0)))]
        keep = c.mask(box(0, 0, w, surface))
        c.put(keep * c.mask(lambda p: p.poly([at(-10, 0), at(-20, -6 + flick), at(-17, flick), at(-20, 6 + flick)])), (150, 112, 74))
        c.put(keep * c.mask(lambda p: p.poly(body)), (134, 146, 96))
        c.put(keep * c.mask(lambda p: p.poly([at(12, 1), at(4, 4.6), at(-8, 2.8), at(-11, .6)])), (238, 214, 170))
        c.put(keep * c.mask(lambda p: p.poly([at(2, -4), at(-5, -9), at(-6, -3)])), (150, 112, 74))
        c.put(keep * c.mask(lambda p: [p.ellipse(*at(d, h), .9) for d, h in ((-6, -1), (-2, -2.4), (2, -1), (5, -2.4))]), RED)
        c.put(keep * c.mask(lambda p: p.ellipse(*at(8.6, -1.2), 1.2)), (30, 30, 36))
    for x, start in ((17, 0.), (88, .33)):
        v = (t - start) / .34
        if 0 <= v < 1:
            for i in range(7):
                d = (i - 3) * (3 + 4 * v)
                y = surface - 4 - (13 + (i % 3) * 5) * 4 * v * (1 - v) * (1 - abs(i - 3) * .16)
                if v < .8:
                    c.put(c.mask(lambda p: p.ellipse(x + d, y, 1.9 * (1 - v * .6))), (222, 242, 244), .95)
            c.put(c.mask(lambda p: p.ellipse(x, surface + 1, 5 + 13 * v, 1.6 + 1.4 * v)) , (222, 242, 244), .8 * (1 - v))


# ---------------------------------------------------------- the canyon river
#
# Landmarks for the long reaches under the valley (`river_reach`).

MOSS = (104, 136, 76)
LIMESTONE = (168, 166, 150)
BARGE_W, BARGE_H, BARGE_DECK = 272, 128, 64
BRIDGE_W, BRIDGE_H, BRIDGE_DECK = 336, 208, 160


def _moss(c, clip, tag, spots, spread):
    rng = c.rand(tag, "moss")
    for x, y in spots:
        blobs = [(x + rng.uniform(-spread, spread), y + rng.uniform(-2, 3), rng.uniform(4, 10)) for _ in range(7)]
        c.put(c.mask(lambda p: [p.ellipse(a, b, r, r * .45) for a, b, r in blobs]) * clip, MOSS, .92)
        c.put(c.mask(lambda p: [p.ellipse(a - 1, b - 1.6, r * .6, r * .22) for a, b, r in blobs]) * clip, (150, 178, 96), .9)


def barge(c, k):
    """An old flour barge, aground since the flood. Its deck is a board."""
    g = BARGE_H
    y = g - BARGE_DECK
    hull = [(4, y - 14), (26, y), (238, y), (268, y - 18), (258, y + 28), (232, g - 4), (44, g), (16, y + 30)]
    m = c.mask(lambda p: p.poly(hull))
    c.put(m, OAK_DARK)
    for i in range(6):
        yy = y + 2 + i * 10.5
        c.put(m * c.mask(box(0, yy, 272, yy + 8.6)), mix(OAK, OAK_DARK, .15 + .12 * (i % 3)))
        c.put(m * c.mask(box(0, yy, 272, yy + 1.4)), mix(OAK, (255, 255, 255), .22))
    c.put(m * c.mask(lambda p: [p.ellipse(x, y + 7 + i * 10.5, 1.1) for i in range(6) for x in range(30 + (i % 2) * 14, 250, 38)]), IRON)
    # The hole that ended her work.
    c.put(m * c.mask(lambda p: p.poly([(150, y + 24), (170, y + 18), (188, y + 27), (182, y + 44), (164, y + 40), (154, y + 47)])), (30, 26, 28))
    for x in (161, 175):
        beam(c, (x, y + 20), (x - 2, y + 45), 3.4, OAK_DARK)
    c.put(c.mask(lambda p: p.line([(4, y - 14), (26, y), (238, y), (268, y - 18)], 4.4)), OAK)
    board(c, 26, 240, y)
    # The cabin roof is gone; two walls and the mast stand.
    for x in (58, 104):
        beam(c, (x, y), (x + 1, y - 38), 5)
    c.put(c.mask(box(60, y - 24, 104, y)), OAK_DARK)
    c.put(c.mask(lambda p: [p.rect(x, y - 24 + (x % 3) * 2, x + 6, y) for x in range(61, 102, 8)]), OAK)
    beam(c, (196, y), (212, 4), 6)
    beam(c, (190, 34), (230, 26), 3.4, OAK_DARK)
    c.put(c.mask(lambda p: p.line([(212, 8), (244, y - 10)], 1.1)), (150, 128, 92))
    _moss(c, m, "hull", ((40, g - 12), (110, g - 8), (210, g - 14), (236, y + 26)), 16)


def broken_bridge(c, k):
    """One arch of the old mill road. The deck is a board to stand on."""
    g, y = BRIDGE_H, BRIDGE_H - BRIDGE_DECK
    shape_ = c.mask(lambda p: p.poly([(6, y), (292, y), (306, y + 12), (298, y + 26), (318, y + 40), (300, y + 58), (292, g), (6, g)]))
    cx, r = 150, 92
    hole = c.mask(lambda p: [p.ellipse(cx, g - 26, r, r), p.rect(cx - r, g - 26, cx + r, g)])
    wall = shape_ * (1 - np.asarray(hole))
    c.put(wall, scale(LIMESTONE, .8))
    rng = c.rand("bridge")
    for row, yy in enumerate(np.arange(y + 12, g, 17)):
        x = -20. + (row % 2) * 16
        while x < 330:
            w = rng.uniform(26, 40)
            tone = scale(LIMESTONE, rng.uniform(.78, 1.02))
            c.put(wall * c.mask(box(x + .9, yy + .9, x + w - .9, yy + 16)), tone)
            c.put(wall * c.mask(box(x + .9, yy + .9, x + w - .9, yy + 2.6)), mix(tone, (255, 255, 255), .25))
            x += w
    for i in range(13):
        a, b = math.pi + i * math.pi / 13 + .02, math.pi + (i + 1) * math.pi / 13 - .02
        q = [(cx + d * math.cos(t), g - 26 + d * math.sin(t)) for d, t in ((r, a), (r + 17, a), (r + 17, b), (r, b))]
        c.put(c.mask(lambda p: p.poly(q)), scale(LIMESTONE, 1.0 + .06 * (i % 2)))
    c.put(c.mask(lambda p: p.poly([(0, y), (296, y), (292, y + 11), (4, y + 11)])), LIMESTONE)
    c.put(c.mask(box(0, y, 296, y + 2.6)), (214, 212, 196))
    c.put(c.mask(lambda p: [p.rect(x, y + 2.6, x + 1.2, y + 11) for x in range(34, 290, 36)]), scale(LIMESTONE, .66))
    # What is left of the parapet, and ivy on it.
    for x, w, h in ((0, 42, 30), (44, 26, 18), (230, 24, 14)):
        c.put(c.mask(box(x, y - h, x + w, y)), scale(LIMESTONE, .92))
        c.put(c.mask(box(x - 2, y - h - 4, x + w + 2, y - h + 1)), LIMESTONE)
    _moss(c, wall, "arch", ((24, y + 14), (90, y + 13), (230, y + 14), (30, g - 10), (270, g - 8), (290, y + 50)), 18)
    for x, d in ((60, 46), (76, 66), (236, 54), (250, 34)):
        c.put(c.mask(lambda p: p.line([(x, y + 6), (x + 3, y + d * .5), (x - 2, y + d)], 1.4)), (78, 106, 60))
        c.put(c.mask(lambda p: [p.ellipse(x + 3 * math.sin(i), y + 8 + i * 6, 3.4, 2.6) for i in range(d // 6)]), MOSS)


def fireflies(c, k, t):
    """Lights over the water. Each goes round its own small path once a loop."""
    rng = c.rand("fireflies")
    for i in range(11):
        x, y, a, b, h = rng.uniform(20, 200), rng.uniform(18, 92), rng.uniform(5, 15), rng.uniform(4, 10), rng.uniform(0, 1)
        u = math.tau * (t + h)
        px, py = x + a * math.sin(u), y + b * math.sin(2 * u)
        glow = max(0, math.sin(u * 2 + i)) ** 1.5
        if glow > .04:
            c.put(c.mask(lambda p: p.ellipse(px, py, 5.4), blur=1.6), (206, 238, 120), .42 * glow)
            c.put(c.mask(lambda p: p.ellipse(px, py, 1.5)), (246, 255, 196), glow)


PIECES: Dict[str, Piece] = {
    "river_barge": Piece.foreground((0, 0, BARGE_W, BARGE_H), barge, ink=INK),
    "river_broken_bridge": Piece.foreground((0, 0, BRIDGE_W, BRIDGE_H), broken_bridge, ink=INK),
    "river_fireflies": Piece((0, 0, 220, 110), fireflies, px=2, frames=24, frame_ms=140),
    "farm_pump_tower": Piece.foreground((0, 0, PUMP_W, PUMP_H), pump_tower, ink=INK),
    "farm_pump_wheel": Piece((0, 0, 150, 128), pump_wheel, px=3, frames=10, frame_ms=70, ink=INK),
    "farm_hay_wagon": Piece.foreground((0, 0, WAGON_W, WAGON_H), hay_wagon, ink=INK),
    "farm_hay_barn": Piece.foreground((0, 0, BARN_W, BARN_H), hay_barn, ink=INK),
    "farm_hay_sling": Piece((0, 0, SLING_W, SLING_H), hay_sling, px=4, ink=INK),
    "farm_sling_rope": Piece.foreground((0, 0, ROPE_W, ROPE_H), sling_rope, ink=INK),
    "farm_scarecrow": Piece((0, 0, 102, 118), scarecrow, px=3, frames=14, frame_ms=150, ink=INK),
    "farm_fish_leap": Piece((0, 0, 104, 70), fish_leap, px=3, frames=36, frame_ms=85),
}

TARGETS = targets(PIECES, {})

__all__ = ["PIECES", "TARGETS"]
