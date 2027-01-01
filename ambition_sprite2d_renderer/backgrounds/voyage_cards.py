"""The sky of the Voyage of the Beagle: high over the sea, and the parrots'
island. Each card tiles, so that a room can scroll it (`sky_scroll`).

They are drawn with the cartoon pen, as the ships and the island are
(`targets/props/voyage_*_props.py`), with thin pale lines: a far thing has the
colour of the air. No ship is on a card. A ship moves, and a card does not.
"""
from __future__ import annotations

import math
import random

import numpy as np

from ..authoring.toon_pen import Toon, blend, oval, path, poly

N = 1000.0
AIR, DEEP = (190, 226, 238), (38, 118, 190)
SEA, SEA_LIGHT, SEA_DEEP = (62, 166, 196), (148, 216, 218), (36, 118, 168)
CLOUD, SHADE = (255, 252, 240), (170, 196, 226)
INK = (74, 96, 142)
LAND, LAND_LIGHT = (112, 180, 146), (176, 214, 160)


def _layer(art, pen, opaque=False):
    layer = np.asarray(pen.image(0, 0, N, N, (art.n, art.n)), np.float32).copy()
    layer[..., 3] = 1.0 if opaque else layer[..., 3] / 255.0
    return layer


def _pen(ink=INK, name="v"):
    return Toon(ink, SHADE, (255, 255, 250), name)


def _wrapped(x, reach):
    """`x`, and its copies on the panels to the sides that reach this one."""
    return [x + k * N for k in (-1, 0, 1) if -reach < x + k * N < N + reach]


def _heap(p, x, y, w, seed, ink=2.0, tone=CLOUD, tall=1.0):
    """A heap cloud with a flat foot at `y`."""
    rng = random.Random(seed)
    n = 8
    tufts = []
    for i in range(n):
        t = (i + .5) / n
        r = w * (.085 + .075 * math.sin(math.pi * t)) * rng.uniform(.86, 1.2)
        tufts.append((x - w / 2 + w * t, y - r * .5, r))
    for _ in range(4):
        t = rng.uniform(.3, .7)
        r = w * rng.uniform(.10, .15)
        tufts.append((x - w / 2 + w * t, y - w * .13 * tall * rng.uniform(.8, 1.4), r))
    key = p._key()
    p.out.append(f'<clipPath id="{key}"><path d="{poly([(x - w, y - w * 1.4), (x + w, y - w * 1.4), (x + w, y), (x - w, y)])}"/></clipPath><g clip-path="url(#{key})">')
    p.puffs(tufts, tone, ink, 0, .5)
    p.out.append("</g>")
    # The line goes round the foot, so that a cloud alone in the sky is whole.
    (x0, _, r0), (x1, _, r1) = tufts[0], tufts[n - 1]
    p.line(f"M {x0 - .84 * r0},{y - ink * .3} H {x1 + .84 * r1}", ink)


def voyage_high_sky(art):
    """Blue morning over open sea. The horizon is at the place that the
    other scenes have it (`parts.HORIZON`)."""
    p = _pen()
    p.fill(poly([(0, 0), (N, 0), (N, 602), (0, 602)]), p.fall(DEEP, (62, 148, 214), (112, 190, 228), (178, 222, 232), (240, 240, 214), (255, 232, 190)))
    # Bands of high cloud with hard edges.
    for k, (y, a) in enumerate(((330, .30), (420, .34), (498, .42))):
        crest = [(x, y + (10 + 4 * k) * math.sin(x * math.tau / N + 1.9 * k) + 5 * math.sin(3 * x * math.tau / N + k)) for x in range(0, 1001, 20)]
        low = [(x, yy + 16 + 9 * math.sin(2 * x * math.tau / N + k)) for x, yy in crest]
        p.fill(poly(crest + low[::-1]), (255, 252, 238), a)
    for x, y, w, seed in ((160, 384, 190, 3), (520, 330, 150, 5), (800, 420, 230, 8), (380, 520, 260, 11), (930, 536, 180, 14), (640, 560, 200, 17)):
        for xx in _wrapped(x, w):
            _heap(p, xx, y, w, seed, 1.6, blend(CLOUD, AIR, .22 + .3 * (y > 500)))
    p.fill(poly([(0, 600), (N, 600), (N, N), (0, N)]), p.fall(SEA_LIGHT, SEA, SEA, SEA_DEEP, SEA_DEEP))
    p.line(f"M 0,600 H {N}", 1.6, (255, 252, 236))
    rng = random.Random("waves")
    for _ in range(170):
        y = 606 + 300 * rng.random() ** 1.7
        w = 5 + (y - 600) * rng.uniform(.10, .26)
        x = rng.uniform(w, N - w)
        p.line(f"M {x - w},{y} q {w * .5},{-w * .16} {w},0 q {w * .5},{w * .10} {w},0", 1.0 + (y - 600) / 170, SEA_LIGHT if rng.random() < .7 else (255, 255, 246), .8)
    # The shadows of the clouds on the water.
    for x, y, w in ((210, 648, 130), (560, 690, 190), (850, 640, 120), (330, 770, 230), (780, 800, 240)):
        for xx in _wrapped(x, w):
            p.fill(oval(xx, y, w * .5, w * .055), SEA_DEEP, .32)
    return _layer(art, p, True)


def voyage_cloud_floor(art):
    """The tops of clouds that lie under a ship, with the sea between them."""
    p = _pen(blend(INK, AIR, .35), "f")
    for y, tone, spots in ((662, blend(CLOUD, AIR, .5), ((90, 220, 21), (420, 270, 22), (760, 240, 23))),
                           (742, blend(CLOUD, AIR, .3), ((250, 300, 31), (620, 330, 32), (960, 280, 33))),
                           (850, blend(CLOUD, AIR, .12), ((60, 380, 41), (470, 420, 42), (840, 380, 43)))):
        for x, w, seed in spots:
            for xx in _wrapped(x, w):
                _heap(p, xx, y, w, seed, 2.0, tone, .8)
    return _layer(art, p)


def voyage_cloud_race(art):
    """The near clouds that go past a ship: a few, low and high, so that the
    decks have clear air behind them."""
    p = _pen(blend(INK, AIR, .2), "r")
    for x, y, w, seed in ((170, 800, 360, 51), (610, 772, 300, 52), (900, 850, 400, 53), (420, 900, 420, 54), (300, 268, 200, 55), (790, 240, 260, 56)):
        for xx in _wrapped(x, w):
            _heap(p, xx, y, w, seed, 2.6, blend(CLOUD, AIR, .06))
    return _layer(art, p)


def voyage_far_isles(art):
    """Green islands on the horizon, with their cliffs and a thin surf."""
    p = _pen(blend(INK, AIR, .3), "i")
    for x, w, h, seed, air in ((80, 150, 34, 1, .55), (330, 260, 92, 2, .34), (610, 130, 40, 3, .55), (840, 300, 74, 4, .26)):
        rng = random.Random(f"isle{seed}")
        for xx in _wrapped(x, w):
            top = [(xx - w / 2, 604.0)]
            for i in range(1, 8):
                t = i / 8
                top.append((xx - w / 2 + w * t, 604 - h * math.sin(math.pi * t) ** .7 * rng.uniform(.62, 1.1)))
            top.append((xx + w / 2, 604.0))
            green, rock = blend(LAND, AIR, air), blend((222, 192, 160), AIR, air)
            p.shape(path(top) + " Z", rock, 1.8, (w * .05, 0), 1.4, lambda top=top, green=green, h=h: (
                p.fill(path([(a, b) for a, b in top]) + " L " + " L ".join(f"{a:.1f},{b + h * .34 + 5 * math.sin(a / 9):.1f}" for a, b in top[::-1]) + " Z", green),
                [p.fill(oval(a, b + h * .08, h * .15, h * .10), blend(LAND_LIGHT, AIR, air), .8) for a, b in top[2:-2]]))
            p.line(f"M {xx - w * .56},606 q {w * .28},5 {w * .56},1 t {w * .56},0", 2.6, (255, 255, 250), .85)
            rng = random.Random(f"isle{seed}")
    return _layer(art, p)


def voyage_lagoon(art):
    """The near sea of the island: sand bars, rocks and surf, with clear water
    over all of them."""
    p = _pen(blend(INK, AIR, .12), "l")
    crest = [(x, 672 + 5 * math.sin(x * math.tau / N * 2 + 1)) for x in range(0, 1001, 20)]
    p.fill(poly(crest + [(N, N), (0, N)]), p.fall((112, 206, 204), (78, 184, 198), (52, 150, 186)))
    p.line(path(crest), 3, (240, 255, 250), .9)
    for x, y, w in ((180, 716, 330), (720, 748, 420)):
        for xx in _wrapped(x, w):
            p.fill(oval(xx, y, w * .5, w * .055), (240, 255, 246), .8)
            p.fill(oval(xx, y - 2, w * .46, w * .042), (250, 228, 176))
    for x, y, w, h in ((110, 712, 60, 46), (250, 716, 40, 26), (650, 746, 78, 64), (790, 744, 46, 34), (880, 748, 26, 18)):
        d = path([(x - w / 2, y), (x - w * .42, y - h * .5), (x - w * .16, y - h), (x + w * .22, y - h * .84), (x + w * .44, y - h * .4), (x + w / 2, y)]) + " Z"
        p.shape(d, blend((186, 158, 146), AIR, .22), 2.4, (w * .18, 0), 2.4, lambda x=x, y=y, w=w, h=h: p.fill(oval(x, y - h * .95, w * .5, h * .3), blend(LAND, AIR, .12)))
        p.line(f"M {x - w * .7},{y + 1} q {w * .35},6 {w * .7},0 t {w * .7},0", 3, (250, 255, 252))
    rng = random.Random("lagoon")
    for _ in range(60):
        x, y = rng.uniform(40, 960), rng.uniform(690, 960)
        w = rng.uniform(12, 34)
        p.line(f"M {x - w},{y} q {w * .5},{-w * .2} {w},0 q {w * .5},{w * .14} {w},0", 2, (206, 244, 236), .7)
    return _layer(art, p)


def voyage_upper_air(art):
    """First stars above the curve of the sea. The two edges meet in the loop."""
    p = _pen((23, 37, 89), "upper")
    rng = random.Random(1404)
    p.fill(poly([(0, 0), (N, 0), (N, N), (0, N)]),
           p.fall((4, 7, 23), (8, 14, 48), (19, 30, 86), (28, 71, 147), (66, 172, 229)))
    for _ in range(330):
        x, y = rng.uniform(6, 994), rng.uniform(5, 608)
        r = .6 + 1.9 * rng.random() ** 5
        colour = rng.choice([(255, 236, 199), (203, 241, 255), (244, 246, 255)])
        p.fill(oval(x, y, r), colour, .95 - .62 * (y / 610) ** 3)
        if r > 2:
            p.fill(oval(x, y, 5 * r), colour, .08)
            p.fill(poly([(x, y - 5 * r), (x + r, y), (x, y + 5 * r), (x - r, y)]), colour, .76)
            p.fill(poly([(x - 3 * r, y), (x, y - r), (x + 3 * r, y), (x, y + r)]), colour, .76)

    def horizon(x):
        return 591 + 98 * math.cos(math.pi * x / N) ** 2

    edge = [(x, horizon(x)) for x in range(0, 1001, 5)]
    for height, colour, opacity in ((64, (77, 170, 249), .13), (31, (86, 198, 253), .31),
                                    (14, (130, 241, 255), .78), (6, (255, 252, 224), 1.0)):
        band = [(x, y - height) for x, y in edge]
        p.fill(poly(band + edge[::-1]), colour, opacity)
    p.fill(poly(edge + [(N, N), (0, N)]),
           p.fall((117, 206, 240), (44, 120, 192), (25, 57, 129), (15, 33, 80)))
    for y, tone in [(57, (174, 218, 243)), (134, (103, 164, 220)), (218, (62, 115, 185))]:
        for x in range(0, 1000, 50):
            width = rng.uniform(45, 167)
            offset = horizon(x) + y + rng.uniform(-14, 25)
            for xx in _wrapped(x, width):
                _heap(p, xx, offset, width, x + y, 1.2, tone, .48)
    return _layer(art, p, opaque=True)
