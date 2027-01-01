"""The ship of Commodore Thermidor (`pvn_voyage_rival`, PvN dimension): a low,
red, plated ship with the shape of a lobster, under one sail of table linen.

Drawn in room coordinates (`_district_props`) on the numbers of the room's
generator (`generators/voyage/make_specs.py`, `rival`): the main deck (y 624),
the stern deck (y 528, x ..336), the plank (y 560, x 1936..), the yard (y 432,
x 960..1280), and the hold (floor y 816, x 640..1680) under the hatch
(x 1360..1440). She faces east.

- `voyage_rival_hull_aft`, `_mid` and `_bow` are windows on one drawing.
- `voyage_rival_tail` stands up over the stern, `voyage_rival_claws` hold the
  plank, and `voyage_rival_legs` are under the keel. An iron basket at the end
  of each leg holds the fire that she flies on (`ignition_looks.ron`).
- `voyage_rival_pot` is her boiler, and she has a ladle for a catapult.
- `voyage_rival_grapple` is what the captain's ship sees of her: the claw that
  holds on to its stern (`pvn_voyage_ship`, x 0..).

No drop shadows. Each piece is still.
"""

from __future__ import annotations

import math
import random
from typing import Dict

from ._district_props import Piece, targets
from ._toon_pen import arch, blend, box, oval, path, poly, toon
from .pirate_port_props import PAL

INK, COOL, WARM = (40, 20, 34), (70, 30, 92), (255, 226, 176)
SHELL, SHELL_DARK, SHELL_LIGHT = (210, 54, 50), (150, 34, 48), (246, 118, 84)
COPPER, BRASS, IRON = (216, 132, 76), (240, 186, 84), (72, 74, 92)
TAR, TAR_LIGHT, TEAL = (52, 62, 78), (92, 108, 122), (46, 142, 134)
LINEN, CHECK, ROPE = (255, 246, 226), (226, 74, 66), (204, 166, 108)
LEMON, BUTTER, CREEL = (250, 214, 74), (255, 230, 140), (178, 128, 78)

DECK, STERN, PLANK, HOLD, KEEL = 624, 528, 560, 816, 944
STERN_END, BOW = 336, 2000
HOLD_X, HATCH = (640, 1680), (1360, 1440)


def art(draw):
    return toon(draw, INK, COOL, WARM)


def edge(p, x0, x1, y, thick=10, colour=TAR_LIGHT):
    """The walked edge of a deck: its top is at `y`."""
    p.shape(box(x0, y, x1, y + thick, 2), colour, 2.2, (0, 4), (0, 2.4))


def rivets(p, pts, r=3.0):
    for x, y in pts:
        p.shape(oval(x, y, r), BRASS, 1.4, 1, .8)


# --- the hull ---------------------------------------------------------------

def _plates(p, x0, x1, y0, y1, step=150):
    """Bands of shell, each one over the next."""
    n = int(math.ceil((x1 - x0) / step))
    for i in reversed(range(n)):
        a = x0 + i * step
        d = (f"M {a},{y0} L {a + step + 26},{y0} C {a + step + 40},{y0 + (y1 - y0) * .5} {a + step + 18},{y0 + (y1 - y0) * .8} {a + step - 24},{y1} "
             f"Q {a + step * .5},{y1 + 16} {a - 24},{y1} Z")
        p.shape(d, SHELL, 3.2, (16, 10), (0, 4))
        p.line(f"M {a + step + 6},{y0 + 14} C {a + step + 18},{y0 + (y1 - y0) * .5} {a + step},{y0 + (y1 - y0) * .8} {a + step - 34},{y1 - 14}", 3.0, SHELL_LIGHT)
        rivets(p, [(a + step - 2 - 26 * (t / 3) ** 2, y0 + 30 + (y1 - y0 - 60) * t / 3) for t in range(4)], 3.4)


def _hull(p):
    outline = ("M -10,624 L 2004,624 C 2060,640 2076,690 2054,740 C 2020,816 1930,900 1790,934 Q 1000,962 260,940 C 120,926 40,850 14,760 L -10,700 Z")
    p.shape(outline, SHELL, 4.4, (0, 18), 0, lambda: _plates(p, -60, 2100, 640, 950, 156))
    # The strake along her side, of verdigris copper.
    p.shape("M -10,640 H 2030 V 662 H -10 Z", TEAL, 2.6, (0, 6), (0, 3))
    rivets(p, [(x, 651) for x in range(18, 2010, 52)], 3.6)
    # The belly lines, paler.
    p.line("M 60,850 Q 1000,922 1960,836", 4.0, SHELL_DARK)
    for i, x in enumerate(range(150, 620, 156)):
        p.shape(oval(x, 748, 30), COPPER, 3.4, 5, 3)
        p.shape(oval(x, 748, 20), (255, 206, 118), 2.4, (7, 0), 3)
        p.line(f"M {x - 20},748 H {x + 20} M {x},728 V 768", 2.4)


def _hold(p):
    """The hold is cut open: ribs, a stove-black floor, and other people's things."""
    a, b = HOLD_X
    p.shape(box(a, 640, b, HOLD + 6), (74, 44, 62), 4.0, 0, 0, lambda: [p.line(f"M {x},640 V 820", 1.6, (54, 32, 52)) for x in range(a + 20, b, 26)])
    for x in range(a + 52, b, 130):
        p.shape(f"M {x - 11},820 C {x - 20},760 {x - 20},700 {x - 5},646 H {x + 15} C {x + 2},700 {x + 2},760 {x + 11},820 Z", SHELL_DARK, 2.6, (6, 0), 2)
    # Shelves of jars, and rolls of linen.
    for x0, x1 in ((880, 1070), (1470, 1640)):
        edge(p, x0, x1, 724, 8, COPPER)
        rng = random.Random(f"jars{x0}")
        x = x0 + 16
        while x < x1 - 12:
            w, h = rng.uniform(8, 12), rng.uniform(18, 32)
            p.shape(box(x - w, 724 - h, x + w, 724, 4), rng.choice([BUTTER, LEMON, TEAL, (232, 128, 110)]), 2.2, (4, 0), 2)
            p.shape(box(x - w + 1, 718 - h, x + w - 1, 725 - h, 2), LINEN, 1.8, 1.4, 0)
            x += w * 2 + 6
    # The booty: chests of others, a bust, a rolled carpet, a harp.
    for x, w, h, tone in ((960, 86, 48, CREEL), (1040, 62, 38, TAR_LIGHT), (1560, 96, 50, CREEL)):
        p.shape(box(x - w / 2, HOLD - h, x + w / 2, HOLD, 3), tone, 2.8, (8, 0), 2.4, lambda x=x, w=w: p.line(f"M {x - w / 2},{HOLD - 16} h {w}", 1.8))
        p.shape(box(x - w / 2 - 3, HOLD - h - 5, x + w / 2 + 3, HOLD - h + 10, 4), tone, 2.8, (0, 4), 2.4)
        p.shape(box(x - 6, HOLD - h + 2, x + 6, HOLD - h + 18, 2), BRASS, 2.2, 2, 1)
    p.shape("M 1226,816 C 1220,770 1240,740 1262,718 C 1280,734 1300,744 1308,740 L 1312,816 Z", BRASS, 3.0, (6, 0), 2)
    p.fill("M 1238,806 C 1236,776 1250,752 1264,738 C 1278,750 1292,756 1298,754 L 1300,806 Z", (74, 44, 62))
    for k in range(6):
        p.line(f"M {1246 + k * 9},806 V {758 - 6 * math.sin(k * .7)}", 1.8, LINEN)
    for x in (1140, 1620, 830):
        p.line(f"M {x},646 V 668", 2.4)
        p.shape(poly([(x - 9, 670), (x + 9, 670), (x + 7, 690), (x - 7, 690)]), (255, 214, 122), 2.4, (3, 0), 2)
        p.shape(poly([(x - 11, 671), (x, 662), (x + 11, 671)]), COPPER, 2.2, 2, 1)
    edge(p, a, b, HOLD, 12)


def _deck(p):
    a, b = HATCH
    edge(p, STERN_END - 6, a, DECK, 14)
    edge(p, b, BOW + 6, DECK, 14)
    # The hatch: a grating, and its two coamings.
    p.shape(box(a, DECK, b, DECK + 9), COPPER, 2.4, (0, 3), (0, 2), lambda: [p.line(f"M {x},{DECK} v 10", 2.4) for x in range(a + 10, b, 10)])
    for x in (a, b):
        p.shape(box(x - 7, DECK - 8, x + 7, DECK + 14, 2), BRASS, 2.4, (3, 3), 1.6)


def hull_aft(p):
    _hull(p)
    # The stern deck stands on the first bands.
    p.shape(f"M -10,{STERN} H {STERN_END} V {DECK + 8} H -10 Z", SHELL, 3.6, (0, 12), 0, lambda: _plates(p, -110, 340, STERN - 10, DECK + 4, 112))
    p.shape(box(336, 580, 416, DECK, 2), TAR, 2.8, (0, 8), 2, lambda: p.line("M 336,602 H 416", 2.0, INK))
    edge(p, 330, 420, 576)
    edge(p, -10, STERN_END + 4, STERN, 13)
    _deck(p)


def hull_mid(p):
    _hull(p)
    _hold(p)
    _deck(p)


def hull_bow(p):
    _hull(p)
    _hold(p)
    # Her face: the horn of the shell, a visor, and two lamps on stalks.
    p.shape("M 1760,624 C 1790,560 1868,520 1936,524 C 1984,528 2030,560 2062,612 C 2100,640 2150,644 2196,630 C 2160,676 2096,690 2050,684 C 2004,712 1900,690 1840,660 Z",
            SHELL, 4.2, (0, 14), (0, 5), lambda: (p.line("M 1800,618 C 1850,570 1930,552 2000,580", 4, SHELL_LIGHT), p.line("M 1830,650 C 1900,630 1990,640 2050,664", 4, SHELL_DARK)))
    rivets(p, [(1830 + 34 * k, 604 - 26 * math.sin(k * .62)) for k in range(6)], 4)
    for x, y in ((1880, 474), (1950, 468)):
        p.line(f"M {x},530 V {y}", 12)
        p.line(f"M {x},530 V {y}", 6.5, COPPER)
        p.shape(oval(x, y - 14, 19), BRASS, 3.4, 5, 3)
        p.shape(oval(x + 4, y - 14, 12), (255, 224, 140), 2.4, (4, 0), 2.4)
    # The feelers: two long whips of brass, laid back.
    for d in ("M 1990,560 C 2060,440 2010,330 1880,250", "M 2004,566 C 2100,470 2090,360 2000,270"):
        p.line(d, 8.0)
        p.line(d, 3.6, SHELL_LIGHT)
    _deck(p)


def tail(p):
    """The tail curls up over the stern, and its fan is the ship's rudder."""
    spine = [(226, 566), (206, 474), (190, 396), (180, 316), (180, 236)]
    for i, (a, b) in reversed(list(enumerate(zip(spine, spine[1:])))):
        w = 92 - i * 13
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        nx, ny = -math.sin(ang), math.cos(ang)
        e = 12
        ax, ay, bx, by = a[0] - math.cos(ang) * e, a[1] - math.sin(ang) * e, b[0] + math.cos(ang) * e, b[1] + math.sin(ang) * e
        w2 = w - 13
        d = (f"M {ax + nx * w},{ay + ny * w} Q {(ax + bx) / 2 + nx * (w + 12)},{(ay + by) / 2 + ny * (w + 12)} {bx + nx * w2},{by + ny * w2} "
             f"Q {bx + math.cos(ang) * 14},{by + math.sin(ang) * 14} {bx - nx * w2},{by - ny * w2} Q {(ax + bx) / 2 - nx * (w + 12)},{(ay + by) / 2 - ny * (w + 12)} {ax - nx * w},{ay - ny * w} Z")
        if i == 3:
            _fan(p, b)
        p.shape(d, SHELL, 3.8, (14, 6), 4)
        p.line(f"M {bx + nx * w2 * .8 - math.cos(ang) * 12},{by + ny * w2 * .8 - math.sin(ang) * 12} Q {bx},{by} {bx - nx * w2 * .8 - math.cos(ang) * 12},{by - ny * w2 * .8 - math.sin(ang) * 12}", 3, SHELL_LIGHT)
        rivets(p, [(ax + nx * w * .8, ay + ny * w * .8), (ax - nx * w * .8, ay - ny * w * .8)], 4)


def _fan(p, at):
    x, y = at
    for ang, long, wide in ((-168, 128, 34), (-16, 150, 36), (-140, 146, 38), (-44, 160, 38), (-92, 160, 42)):
        a = math.radians(ang)
        cx, cy, nx, ny = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
        at2 = lambda u, v: (x + cx * u + nx * v, y + cy * u + ny * v)
        d = path([at2(10, -10), at2(long * .5, -wide), at2(long * .92, -wide * .8), at2(long, 0), at2(long * .92, wide * .8), at2(long * .5, wide), at2(10, 10)]) + " Z"
        a0, a1 = at2(20, 0), at2(long * .9, 0)
        p.shape(d, SHELL_LIGHT if ang == -92 else SHELL, 3.6, (9, 5), 3, lambda a0=a0, a1=a1: p.line(f"M {a0[0]},{a0[1]} L {a1[0]},{a1[1]}", 4, SHELL_DARK))


def _claw(p, x, y, s, tone=SHELL, open_=1.0):
    """A claw that points east, its joint at `x`, `y`."""
    q = lambda u, v: (x + u * s, y + v * s)
    # The moving finger is over the fixed one.
    p.shape(path([q(60, -26), q(120, -64 * open_), q(190, -70 * open_), q(240, -30 * open_), q(196, -36 * open_), q(140, -22), q(100, -4)], True), tone, 3.8, (0, 9 * s), 4)
    p.shape(path([q(-6, -18), q(40, -52), q(96, -44), q(118, -12), q(176, -4), q(244, -14), q(214, 34), q(140, 58), q(50, 50), q(-2, 22)], True), tone, 4.2, (0, 13 * s), 5,
            lambda: p.line(path([q(20, -24), q(60, -30), q(96, -20)]), 4, SHELL_LIGHT))
    for u in (134, 158, 182, 206):
        a, b, c = q(u - 9, -6 - (u - 134) * .06), q(u + 9, -7 - (u - 134) * .06), q(u, -20 - (u - 134) * .06)
        p.shape(poly([a, b, c]), LINEN, 2.0, 0, 0)
    rivets(p, [q(24, 26), q(70, 36), q(116, 40)], 4.4 * s)


def claws(p):
    # The arm that carries the plank.
    p.shape(path([(1946, 720), (1990, 640), (2050, 612), (2100, 622), (2100, 664), (2050, 672), (2010, 734)]) + " Z", SHELL, 4.0, (0, 12), 4)
    _claw(p, 2092, 636, .98)
    p.shape(oval(2096, 640, 24), COPPER, 3.4, 6, 3)
    # The claw supports the first part. The free span bends six pixels.
    def deck(x):
        t = max(0, min(1, (x - 2144) / 160))
        return PLANK + 24 * t * (1 - t)

    boards = [1936, 1996, 2058, 2120, 2144, 2184, 2224, 2264, 2304]
    top = [(x, deck(x)) for x in boards]
    bottom = [(x, y + 15) for x, y in reversed(top)]
    p.shape(path(top + bottom) + " Z", CREEL, 3.0, (0, 6), (0, 3),
            lambda: [p.line(f"M {x},{y} v 15", 2) for x, y in top[1:-1]])
    for x in (1944, 2300):
        p.line(f"M {x},{PLANK - 1} v 17", 7)
        p.line(f"M {x},{PLANK - 1} v 17", 3.4, ROPE)
    p.shape(box(1940, PLANK + 14, 1956, DECK, 2), TAR, 2.6, 4, 1.6)


def shields(p):
    """The captain chains his shields together across the end of the plank."""
    for x in (14, 50):
        p.line(f"M {x},0 V 1216", 8, INK)
        p.line(f"M {x},0 V 1216", 4, IRON)
    for i in range(19):
        y = 64 * i
        rim = [(3, y + 10), (32, y + 3), (61, y + 10), (58, y + 39),
               (48, y + 53), (32, y + 61), (16, y + 53), (6, y + 39)]
        p.shape(path(rim) + " Z", BRASS, 3.5, 5, 3)
        inset = [(32 + .78 * (x - 32), y + 32 + .78 * (v - y - 32)) for x, v in rim]
        p.shape(path(inset) + " Z", SHELL if i % 2 else TEAL, 2.5, 5, 2)
        p.shape(oval(32, y + 29, 10), COPPER, 2.5, 4, 2)
        rivets(p, [(15, y + 17), (49, y + 17), (32, y + 48)], 2.6)


def grapple(p):
    """0..150 by 0..150: a claw that has the taffrail, from out of the view."""
    p.shape(path([(-30, 30), (10, 26), (40, 40), (40, 92), (8, 104), (-30, 104)]) + " Z", SHELL, 4.0, (0, 12), 4)
    _claw(p, 26, 72, .52, open_=1.25)
    p.shape(oval(30, 72, 17), COPPER, 3.2, 5, 3)


LEGS = ((440, 372), (640, 590), (860, 830), (1180, 1212), (1400, 1452), (1620, 1692))
FOOT = 1040


def legs(p):
    for x, fx in LEGS:
        d = 1 if fx > x else -1
        knee = (x + d * 88, 948)
        for a, b, w in (((x, 916), knee, 26), (knee, (fx, FOOT - 6), 18)):
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", w + 7)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", w, SHELL)
            p.line(f"M {a[0]},{a[1] - w * .24} L {b[0]},{b[1] - w * .24}", w * .22, SHELL_LIGHT)
        p.shape(oval(*knee, 17), COPPER, 3.2, 5, 3)
        p.shape(poly([(fx - 25, FOOT - 8), (fx + 25, FOOT - 8), (fx + 15, FOOT + 16), (fx - 15, FOOT + 16)]), IRON, 3.2, (8, 0), 3, lambda fx=fx: p.line(f"M {fx - 8},{FOOT - 8} V {FOOT + 16} M {fx + 8},{FOOT - 8} V {FOOT + 16}", 2.4))


# --- the sail and the deck --------------------------------------------------

def rig(p):
    """One lugsail of checked table linen, with the ship's arms on it: a
    lobster's claw that holds a fork."""
    x0, x1, top, foot = 846, 1420, 96, 424
    d = f"M {x0 + 70},{top + 62} L {x1 - 40},{top} C {x1 + 40},{top + 110} {x1 + 46},{top + 230} {x1 - 6},{foot} Q 1130,{foot - 46} {x0},{foot} C {x0 + 60},{top + 260} {x0 + 72},{top + 150} {x0 + 70},{top + 62} Z"

    def gingham():
        n = 13
        for k in range(0, n, 2):
            a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
            p.fill(f"M {a},{top - 20} C {a + 50},{top + 110} {a + 50},{top + 230} {a},{foot + 20} L {b},{foot + 20} C {b + 50},{top + 230} {b + 50},{top + 110} {b},{top - 20} Z", CHECK, .55)
        for k in range(0, 9, 2):
            a = top - 30 + k * 44
            p.fill(f"M {x0 - 40},{a + 40} Q 1130,{a - 6} {x1 + 60},{a - 14} V {a + 30} Q 1130,{a + 38} {x0 - 40},{a + 84} Z", CHECK, .55)

    p.shape(d, LINEN, 4.0, (17, 0), 4, gingham)
    # The bib of the arms.
    p.shape(path([(1010, 190), (1130, 172), (1250, 176), (1254, 280), (1206, 346), (1132, 372), (1058, 350), (1010, 290)], True), LINEN, 3.6, (9, 6), 3)
    _claw(p, 1060, 290, .56, open_=1.3)
    for o in (0, 9, 18):
        p.line(f"M {1184 + o},{198} V 232", 6.4)
        p.line(f"M {1184 + o},{198} V 232", 3.0, BRASS)
    p.line("M 1184,232 Q 1193,248 1202,232 M 1193,242 V 330", 8.4)
    p.line("M 1184,232 Q 1193,248 1202,232 M 1193,242 V 330", 4.6, BRASS)
    # Battens.
    for a, b in ((190, 150), (280, 246), (362, 346)):
        p.line(f"M {x0 + 66},{a} Q 1130,{(a + b) / 2 - 12} {x1 + 24},{b}", 6)
        p.line(f"M {x0 + 66},{a} Q 1130,{(a + b) / 2 - 12} {x1 + 24},{b}", 2.6, ROPE)
    p.line(f"M {x0 + 50},{top + 66} L {x1 - 22},{top - 5}", 15)
    p.line(f"M {x0 + 50},{top + 66} L {x1 - 22},{top - 5}", 8.6, TAR_LIGHT)
    # The mast is a tarred post, with a brass bell of a cap.
    p.shape(poly([(1105, DECK), (1110, 60), (1130, 60), (1135, DECK)]), TAR, 3.2, (8, 0), 2.4)
    for y in (420, 520, 590, 150):
        p.shape(box(1102, y, 1138, y + 12, 2), BRASS, 2.4, (0, 5), 2)
    p.shape(path([(1100, 62), (1106, 44), (1120, 36), (1134, 44), (1140, 62)]) + " Z", BRASS, 3.0, (7, 0), 2)
    for a, b in (((1112, 80), (700, DECK)), ((1128, 80), (1560, DECK))):
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 5)
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 2.2, ROPE)
    # The lower yard: its top is walked on.
    p.shape(path([(960, 432), (960, 441), (990, 448), (1250, 448), (1280, 441), (1280, 432)]) + " Z", TAR_LIGHT, 3.0, (0, 6), (0, 3))
    for x in (960, 1280):
        p.shape(box(x - 6, 430, x + 6, 443, 3), BRASS, 2.4, 2, 1.4)


def pot(p):
    """0..260 by 0..230: the ship's boiler, a stockpot on a brick hearth."""
    for x in (30, 218):
        p.shape(box(x - 14, 176, x + 14, 230, 2), IRON, 3.0, (6, 0), 2)
    p.shape(box(10, 214, 238, 230, 2), TAR, 3.0, (0, 5), 2)
    p.shape("M 20,62 L 26,164 Q 28,182 52,182 H 196 Q 220,182 222,164 L 228,62 Z", COPPER, 4.0, (34, 0), 6, lambda: (
        p.fill("M 50,70 L 56,170 H 74 L 68,70 Z", (250, 190, 130), .9), p.line("M 20,104 H 230 M 22,140 H 230", 2.4, blend(COPPER, INK, .4))))
    rivets(p, [(30 + 27 * k, 122) for k in range(8)], 4)
    for d, x in ((-1, 18), (1, 230)):
        p.line(f"M {x},84 q {d * 26},4 {d * 24},22 q {-d * 2},14 {-d * 22},14", 12)
        p.line(f"M {x},84 q {d * 26},4 {d * 24},22 q {-d * 2},14 {-d * 22},14", 6, BRASS)
    p.shape(box(8, 50, 240, 68, 7), BRASS, 3.4, (0, 7), 3)
    # The lid is clamped down, and it leans.
    p.shape("M 18,48 C 40,16 90,2 134,4 C 184,6 222,24 236,50 Z", COPPER, 3.8, (24, 6), 5)
    p.shape(oval(130, 2, 15, 9), IRON, 3.0, 4, 2)
    p.shape(box(92, 88, 156, 120, 4), LINEN, 2.8, 3, 2)
    p.line("M 104,104 Q 124,92 144,104 M 104,112 H 144", 3.0, SHELL)


def ladle(p):
    """0..230 by 0..150: a catapult that was a soup ladle."""
    p.shape(poly([(40, 146), (60, 104), (150, 104), (176, 146)]), TAR, 3.2, (0, 10), 2.4)
    for x in (58, 158):
        p.shape(oval(x, 136, 13), CREEL, 3.0, 4, 2.4)
        p.shape(oval(x, 136, 4), IRON, 2.0, 0, 0)
    p.line("M 176,122 L 62,36", 15)
    p.line("M 176,122 L 62,36", 8.6, IRON)
    p.shape("M 4,16 C 0,56 28,74 58,62 C 74,54 82,40 80,26 Z", IRON, 3.6, (13, 4), 4)
    p.shape(oval(42, 20, 39, 10), (48, 44, 62), 3.0, 0, 0)
    p.puffs([(30, 12, 12), (52, 13, 12), (42, 4, 11)], LEMON, 2.6, 0, .6)
    p.shape(oval(112, 78, 11), BRASS, 3.0, 3, 2)
    p.shape(poly([(98, 104), (108, 74), (118, 74), (130, 104)]), CREEL, 2.8, (6, 0), 2)
    p.line("M 176,122 Q 196,126 206,146", 6)
    p.line("M 176,122 Q 196,126 206,146", 2.8, ROPE)


def creels(p):
    """0..150 by 0..100: lobster pots, all of them empty. It is a principle."""
    def one(x, y, w, h):
        p.shape(f"M {x},{y} V {y - h * .5} Q {x},{y - h} {x + w / 2},{y - h} Q {x + w},{y - h} {x + w},{y - h * .5} V {y} Z", (92, 62, 54), 3.0, 0, 0,
                lambda: ([p.line(f"M {x + k * w / 6},{y - h} V {y}", 3.6, CREEL) for k in range(1, 6)], [p.line(f"M {x},{y - k * h / 5} H {x + w}", 2.4, ROPE) for k in range(1, 5)]))
        p.shape(oval(x + w / 2, y - h * .42, w * .17), (52, 34, 44), 2.8, 0, 0)
        p.shape(box(x - 3, y - 7, x + w + 3, y, 2), CREEL, 2.6, (0, 3), 1.6)
        # The door has no bar.
        p.line(f"M {x + w * .72},{y - h * .3} l {w * .18},{h * .16}", 3, BRASS)
    one(4, 98, 70, 48)
    one(78, 98, 68, 46)
    one(40, 50, 68, 46)


def lemons(p):
    p.puffs([(16, 22, 11), (36, 18, 12), (56, 21, 11), (27, 10, 10), (46, 9, 10)], LEMON, 2.6, 1.4, .6)
    p.shape(box(0, 24, 72, 60, 2), CREEL, 3.0, (0, 8), 2, lambda: [p.line(f"M 0,{y} H 72", 2) for y in (36, 48)])
    for x in (5, 67):
        p.shape(box(x - 5, 22, x + 5, 60, 1.5), TAR_LIGHT, 2.4, 2, 1.4)


def butter(p):
    p.shape("M 6,58 C -2,40 0,24 6,10 H 48 C 54,24 56,40 48,58 Z", TAR_LIGHT, 3.0, (12, 0), 2.4, lambda: [p.line(f"M {x},8 V 60", 1.8) for x in (16, 27, 38)])
    for y in (18, 46):
        p.shape(box(1, y - 3, 53, y + 4, 2), BRASS, 2.2, (9, 0), 1.4)
    p.shape(path([(4, 12), (8, 2), (24, -4), (42, -1), (50, 11)]) + " Z", BUTTER, 2.8, (6, 3), 2)


def rail(p):
    """0..224 by 0..46: posts and a rope with net floats on it."""
    for x in (8, 112, 216):
        p.shape(path([(x - 6, 46), (x - 7, 30), (x - 4, 14), (x + 4, 14), (x + 7, 30), (x + 6, 46)]) + " Z", TAR, 2.6, (4, 0), 1.6)
        p.shape(oval(x, 9, 7.5), BRASS, 2.6, 2.4, 1.6)
    for a, b in ((8, 112), (112, 216)):
        d = f"M {a + 6},16 Q {(a + b) / 2},36 {b - 6},16"
        p.line(d, 5.4)
        p.line(d, 2.6, ROPE)
        for t, tone in ((.3, SHELL_LIGHT), (.5, LINEN), (.7, TEAL)):
            x, y = a + 6 + (b - a - 12) * t, 16 + 40 * t * (1 - t)
            p.shape(oval(x, y, 6.5, 7.5), tone, 2.4, 2.4, 1.6)


PIECES: Dict[str, Piece] = {
    "voyage_rival_legs": Piece((300, 896, 1770, 1064), art(legs)),
    "voyage_rival_tail": Piece((0, 60, 420, 640), art(tail)),
    "voyage_rival_rig": Piece((680, 30, 1580, 630), art(rig)),
    "voyage_rival_pot": Piece((-12, -10, 262, 232), art(pot)),
    "voyage_rival_hull_aft": Piece((0, 512, 640, 960), art(hull_aft)),
    "voyage_rival_hull_mid": Piece((640, 610, 1360, 960), art(hull_mid)),
    "voyage_rival_hull_bow": Piece((1360, 230, 2210, 960), art(hull_bow)),
    "voyage_rival_shields": Piece((0, 0, 64, 1216), art(shields)),
    "voyage_rival_claws": Piece((1920, 540, 2304, 750), art(claws)),
    "voyage_rival_grapple": Piece((0, 0, 160, 120), art(grapple)),
    "voyage_rival_ladle": Piece((-4, -14, 214, 150), art(ladle)),
    "voyage_rival_creels": Piece((-2, 0, 152, 100), art(creels)),
    "voyage_rival_lemons": Piece((-4, -6, 76, 62), art(lemons)),
    "voyage_rival_butter": Piece((-4, -8, 60, 60), art(butter)),
    "voyage_rival_rail": Piece((-2, -2, 226, 46), art(rail)),
}

TARGETS = targets(PIECES, PAL)
