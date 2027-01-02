"""Arm's Length Lane, drawn with the pen of the rooms behind it: the front of
Sybil & Associates, the stair head, the fire escape, the legs of the billboard
and the brokerage next door (`business_associates_props`).

All of it is in the coordinates of the room `business_arms_length_lane`. The
rooms stand ledges on the lines that these functions take: the roof, the canopy,
the landings, the sill and the balcony. Keep them.
"""
from __future__ import annotations

import math

from . import _furniture as F
from ._furniture import (BRASS, BRASS_DARK, BRASS_LIGHT, CHROME, CHROME_DARK, CHROME_LIGHT, CREAM, INKY, LEAF, LEAF_DARK, LILAC_DARK, MARI, OAK, OAK_DARK, OAK_LIGHT,
                         PLUM, PLUM_DARK, PLUM_DEEP, PLUM_LIGHT)
from ._toon_pen import arch, blend, box as rect, oval, poly

WALL = (114, 72, 116)
COURSE = blend(WALL, PLUM_DARK, .32)
STONE, STONE_DARK, STONE_LIGHT = (74, 48, 84), (52, 34, 62), (108, 76, 116)
GLOW, GLOW_TOP, GLOW_LOW = (255, 220, 146), (255, 238, 196), (236, 172, 96)
NIGHT, NIGHT_SKY = (54, 50, 88), (112, 104, 156)
MARI_DARK, MARI_LIGHT = (186, 112, 36), (255, 206, 104)
RENDER, RENDER_DARK, RENDER_LIGHT = (196, 180, 188), (146, 128, 146), (232, 220, 222)
IRON, IRON_LIGHT = (84, 76, 104), (146, 138, 168)


def _drape(p, x, y, w, h, side, tone=PLUM):
    """Half a pair of curtains, tied back at two thirds."""
    o = x if side < 0 else x + w
    f = lambda u: o - side * u * w
    p.shape(f"M {f(-.1)},{y} L {f(.34)},{y} Q {f(.36)},{y + h * .42} {f(.08)},{y + h * .66} Q {f(.2)},{y + h * .84} {f(.2)},{y + h} L {f(-.1)},{y + h} Z", tone, ink=1.1, shade=0, lit=0,
            marks=lambda: [p.line(f"M {f(u)},{y} Q {f(u)},{y + h * .4} {f(u * .3)},{y + h * .66} L {f(u * .6)},{y + h}", 1.2, blend(tone, INKY, .4)) for u in (.08, .18, .27)])
    p.line(f"M {f(-.02)},{y + h * .66} L {f(.1)},{y + h * .67}", 2.2, MARI)


def _inside(p, x, y, w, h, what, lit):
    """What a window shows: a lit room with one thing in it, or a dark one."""
    p.fill(rect(x, y, x + w, y + h), GLOW if lit else NIGHT)
    if lit:
        p.fill(rect(x, y, x + w, y + h * .30), GLOW_TOP)
        p.fill(rect(x, y + h * .78, x + w, y + h), GLOW_LOW)
    else:
        p.fill(poly([(x, y), (x + w * .8, y), (x, y + h * .7)]), NIGHT_SKY, .55)
    m, foot = x + w / 2, y + h
    if what == "drapes":
        for s in (-1, 1):
            _drape(p, x, y, w, h, s, PLUM if lit else PLUM_DARK)
    elif what in ("blind", "low blind"):
        deep = h * (.44 if what == "blind" else .74)
        p.fill(rect(x, y, x + w, y + deep), LILAC_DARK if lit else blend(LILAC_DARK, NIGHT, .55))
        for k in range(1, int(deep / 5) + 1):
            p.line(f"M {x},{y + 5 * k} L {x + w},{y + 5 * k}", .9, blend(LILAC_DARK, PLUM_DARK, .5))
        p.line(f"M {x + w * .8},{y + deep} l 0,7", 1)
    elif what == "plant":
        for dx, dy, tone in ((-9, -22, LEAF_DARK), (9, -23, LEAF_DARK), (-4, -31, LEAF), (5, -29, LEAF), (-12, -12, LEAF), (12, -13, LEAF)):
            p.shape(f"M {m},{foot - 8} Q {m + dx - 5},{foot + dy * .5 - 8} {m + dx},{foot + dy - 8} Q {m + dx + 5},{foot + dy * .6 - 6} {m},{foot - 8} Z", tone, ink=1.1, shade=0, lit=0)
        p.shape(poly([(m - 8, foot - 11), (m + 8, foot - 11), (m + 5.6, foot + 1), (m - 5.6, foot + 1)]), MARI, ink=1.3, shade=(3, 0), lit=0, dark=MARI_DARK)
    elif what == "lamp":
        p.fill(oval(m, foot - 20, w * .46, 20), (255, 248, 220), .6)
        p.line(f"M {m},{foot} L {m},{foot - 18}", 3)
        p.line(f"M {m},{foot} L {m},{foot - 18}", 1.2, BRASS)
        p.shape(poly([(m - 6, foot - 29), (m + 6, foot - 29), (m + 11, foot - 15), (m - 11, foot - 15)]), MARI, ink=1.4, shade=0, lit=(2, 0), light=MARI_LIGHT)
    elif what == "picture":
        p.shape(rect(m - 9, y + h * .34, m + 9, y + h * .34 + 21), BRASS_DARK, ink=1.2, shade=0, lit=0)
        p.fill(rect(m - 6, y + h * .34 + 3, m + 6, y + h * .34 + 18), PLUM_LIGHT)


def sash(p, x, y, w, h, what="", lit=True, top="flat"):
    """A window in its surround. `top`: "flat" with a drip mould, "arch" with a
    fanlight and a keystone, or "small"."""
    edge = 4 if top == "small" else 6
    if top == "arch":
        rise, spring = w * .46, y + w * .46
        hole = arch(x, x + w, spring, y + h, rise)
        frame = arch(x - edge, x + w + edge, spring, y + h + 2, rise + edge)
    else:
        hole, frame = rect(x, y, x + w, y + h), rect(x - edge, y - edge, x + w + edge, y + h + 2, 1)
    p.shape(frame, CREAM, ink=1.9, shade=(2.4, 0), lit=0, dark=LILAC_DARK)
    p.within(hole, lambda: _inside(p, x, y, w, h, what, lit))
    bar = y + h * (.36 if top != "arch" else .40)
    n = 1 if w < 60 else 3
    lines = [f"M {x + w * k / (n + 1)},{bar if top == 'arch' else y} L {x + w * k / (n + 1)},{y + h}" for k in range(1, n + 1)] + [f"M {x},{bar} L {x + w},{bar}"]
    if top == "arch":
        m = x + w / 2
        lines += [f"M {m},{bar} L {m + math.cos(a) * w * .5:.1f},{bar - math.sin(a) * (bar - y) * 1.0:.1f}" for a in (math.pi / 4, math.pi / 2, math.pi * 3 / 4)]
    p.within(hole, lambda: ([p.line(d, 3.6) for d in lines], [p.line(d, 1.6, CREAM) for d in lines],
                            p.fill(poly([(x + w * .08, y + h), (x + w * .2, y + h), (x + w * .74, y), (x + w * .62, y)]), (255, 255, 250), .22)))
    p.line(hole, 1.5)
    if top == "arch":
        m = x + w / 2
        p.shape(poly([(m - 7, y - edge - 5), (m + 7, y - edge - 5), (m + 4.6, y + 7), (m - 4.6, y + 7)]), CREAM, ink=1.7, shade=(3, 0), lit=0, dark=LILAC_DARK)
    elif top == "flat":
        p.shape(rect(x - edge - 5, y - edge - 7, x + w + edge + 5, y - edge, 1.4), CREAM, ink=1.7, shade=(0, 3), lit=0, dark=LILAC_DARK)
    over = 3 if top == "small" else 7
    p.fill(rect(x - edge - over, y + h + 8, x + w + edge + over, y + h + 13), INKY, .28)
    p.shape(rect(x - edge - over, y + h + 1, x + w + edge + over, y + h + 9, 1.4), CREAM, ink=1.7, shade=(0, 3), lit=0, dark=LILAC_DARK)
    if top == "flat":
        for bx in (x - 1, x + w - 5):
            p.shape(rect(bx, y + h + 9, bx + 6, y + h + 15, 1.4), CREAM, ink=1.4, shade=(2, 0), lit=0, dark=LILAC_DARK)


def _courses(p, x0, y0, x1, y1, tone, line, high=16, wide=46):
    """Stones in courses, some of them a little lighter."""
    for r in range(math.ceil((y1 - y0) / high)):
        y = y0 + r * high
        for n, x in enumerate(range(int(x0) - wide, int(x1), wide)):
            a = x + (wide // 2) * (r % 2)
            if (n * 7 + r * 5) % 6 == 0:
                p.fill(rect(max(x0, a), y, min(x1, a + wide), min(y1, y + high)), tone)
            if (n * 5 + r * 3) % 4 == 0 and a > x0:
                p.line(f"M {a},{y + 1} l 0,{high - 3}", 1.1, line)
        if (r * 5) % 3 != 1:
            p.line(f"M {x0 + 20 + (r * 61) % 120},{y} L {min(x1, x0 + 130 + (r * 61) % 120)},{y}", 1.1, line)


def _pilaster(p, x, top, foot, w=22):
    """A fluted pilaster: a cream base and a capital with two scrolls."""
    half = w / 2
    p.shape(rect(x - half, top, x + half, foot), PLUM_LIGHT, ink=1.9, shade=(4, 0), lit=(2, 0), dark=PLUM, light=blend(PLUM_LIGHT, CREAM, .35),
            marks=lambda: [p.fill(rect(x + d - 1.3, top + 24, x + d + 1.3, foot - 20, 1), PLUM) for d in (-4.6, 0, 4.6)])
    p.shape(rect(x - half - 4, foot - 13, x + half + 4, foot, 1.4), CREAM, ink=1.8, shade=(0, 4), lit=0, dark=LILAC_DARK)
    p.shape(rect(x - half - 2, top + 11, x + half + 2, top + 18, 1.4), BRASS, ink=1.6, shade=(0, 2.4), lit=0, dark=BRASS_DARK)
    p.shape(rect(x - half - 6, top, x + half + 6, top + 11, 1.4), CREAM, ink=1.9, shade=(0, 4), lit=0, dark=LILAC_DARK)
    for s in (-1, 1):
        p.shape(oval(x + s * (half + 1), top + 13, 4.2), CREAM, ink=1.5, shade=0, lit=0)
        p.fill(oval(x + s * (half + 1), top + 13, 1.3), INKY)


def _belt(p, x0, x1, y, deep=12):
    """A belt course, and the shadow that it puts on the wall."""
    p.fill(rect(x0, y, x1, y + 8), COURSE)
    p.shape(rect(x0 - 5, y - deep, x1 + 5, y, 1.4), CREAM, ink=1.9, shade=(0, 4), lit=0, dark=LILAC_DARK)


def _shop_window(p, x0, x1, top, foot):
    """The wall round a shop window and the lobby's paper behind the glass."""
    p.shape(rect(x0 - 10, top - 8, x1 + 10, foot + 9, 2), OAK, ink=2, shade=(4, 0), lit=(0, 2), dark=OAK_DARK, light=OAK_LIGHT)

    def paper():
        for x in range(int(x0) + 14, int(x1), 40):
            p.fill(rect(x, top, x + 10, foot), (232, 206, 200))
        for r, y in enumerate((top + 18, top + 46)):
            for x in range(int(x0) + (39 if r else 19), int(x1), 40):
                p.fill(poly([(x, y - 5), (x + 3.4, y), (x, y + 5), (x - 3.4, y)]), (216, 180, 186))
        p.fill(rect(x0, foot - 26, x1, foot), PLUM)
        p.fill(rect(x0, foot - 30, x1, foot - 25), CREAM)
        p.fill(oval((x0 + x1) / 2, top + 20, 90, 46), (255, 244, 206), .55)
    p.shape(rect(x0, top, x1, foot), (246, 224, 206), ink=1.7, shade=0, lit=0, marks=paper)


def _shop_glass(p, x0, x1, top, foot):
    """In front of the things in the window: drapes, bars and a shine."""
    hole = rect(x0, top, x1, foot)

    def over():
        for s in (-1, 1):
            o = x0 if s < 0 else x1
            _drape(p, o if s < 0 else o - 74, top, 74, foot - top, s)
        p.shape(" ".join(("M", f"{x0 - 2},{top - 2} L {x1 + 2},{top - 2} L {x1 + 2},{top + 9}", *(f"Q {x1 - 11 - 22 * k},{top + 20} {x1 - 22 * (k + 1)},{top + 9}" for k in range(math.ceil((x1 - x0) / 22))), "Z")),
                PLUM, ink=1.4, shade=0, lit=0)
        for k in (.1, .16, .62):
            a, w = x0 + (x1 - x0) * k, 16 if k != .16 else 6
            p.fill(poly([(a, foot), (a + w, foot), (a + w + 46, top), (a + 46, top)]), (255, 255, 250), .17)
    p.within(hole, over)
    for k in (1, 2):
        x = x0 + (x1 - x0) * k / 3
        p.line(f"M {x},{top} L {x},{foot}", 5)
        p.line(f"M {x},{top} L {x},{foot}", 2.4, BRASS)
    p.line(hole, 1.7)
    p.shape(rect(x0 - 15, foot + 7, x1 + 15, foot + 15, 1.6), CREAM, ink=1.8, shade=(0, 3), lit=0, dark=LILAC_DARK)


def _door_leaf(p, x0, x1, top, foot, hinge):
    """A brass door with one long pane, a kick plate and a pull."""
    p.shape(rect(x0, top, x1, foot), BRASS, ink=1.9, shade=(2, 0), lit=(1.6, 0), dark=BRASS_DARK, light=BRASS_LIGHT)
    a, b = x0 + 6, x1 - 6

    def pane():
        p.fill(rect(a, top, b, top + 26), GLOW_TOP)
        p.fill(rect(a, foot - 36, b, foot), PLUM)
        p.fill(poly([(a, foot - 30), (a + 9, foot - 30), (b + 8, top), (b - 1, top)]), (255, 255, 250), .4)
    p.shape(rect(a, top + 7, b, foot - 20, 2), GLOW, ink=1.5, shade=0, lit=0, marks=pane)
    p.shape(rect(a - 1, foot - 15, b + 1, foot - 4, 1), BRASS_DARK, ink=1.3, shade=0, lit=(0, 1.8), light=BRASS)
    h = b - 2 if hinge == "left" else a + 2
    mid = (top + foot) / 2 + 6
    p.line(f"M {h},{mid - 13} L {h},{mid + 13}", 5)
    p.line(f"M {h},{mid - 13} L {h},{mid + 13}", 2.4, CREAM)


def front_wall(p, x0, x1, roof, storeys, street):
    """The whole front but the things in the shop windows and the canopy."""
    ground = storeys[-1]
    p.fill(rect(x0, roof, x1, ground), WALL)
    _courses(p, x0, roof + 30, x1, ground, blend(WALL, PLUM_LIGHT, .16), COURSE)
    # The middle bay stands forward.
    a, b = 1098, 1382
    p.fill(rect(a, roof, b, ground), blend(WALL, PLUM_LIGHT, .22))
    _courses(p, a, roof + 38, b, ground, blend(WALL, PLUM_LIGHT, .36), blend(WALL, PLUM_DARK, .18))
    p.fill(rect(b, roof, b + 20, ground), COURSE)
    for y in storeys[1:-1]:
        _belt(p, x0, x1, y, 9)
    # Small pairs under the cornice, plain sashes in the middle, arches below.
    left, mid, right = (x0 + 24 + 152, 1240, x1 - 24 - 152)
    top = storeys[0]
    shows = iter(("lamp", "", "drapes", "picture", "blind", "", "plant", "drapes", "", "picture", "lamp", "blind", "", "drapes", "plant", "", "low blind", "lamp"))
    for m, gap in ((left, 98), (mid, 84), (right, 98)):
        for k in (-1, 0, 1):
            for d in (-16, 16):
                what = next(shows)
                sash(p, m + k * gap + d - 11, top + 62, 22, 56, what, lit=what != "" or k == 0, top="small")
    plain = {(1, 0): "plant drapes blind", (1, 1): "lamp drapes lamp", (1, 2): "low blind|picture|drapes",
             (2, 0): "drapes blind lamp", (2, 1): "plant picture plant", (2, 2): "drapes plant blind",
             (3, 0): "blind picture drapes", (3, 1): "drapes lamp drapes", (3, 2): "lamp drapes plant"}
    dark = {(1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 2, 2), (3, 0, 0), (3, 1, 2)}
    for (s, bay), names in plain.items():
        names = names.split("|") if "|" in names else names.split()
        m = (left, mid, right)[bay]
        for k in range(3):
            w = (66 if k == 1 else 42) if bay == 1 else 52
            gap = 84 if bay == 1 else 98
            sash(p, m + (k - 1) * gap - w / 2, storeys[s] + 30, w, 84, names[k], lit=(s, bay, k) not in dark)
    y = storeys[4]
    for m, names in ((left, ("drapes", "lamp", "drapes")), (right, ("plant", "drapes", "low blind"))):
        for k in range(3):
            sash(p, m + (k - 1) * 98 - 31, y + 22, 62, 100, names[k], lit=(m, k) != (right, 2), top="arch")
    # A niche over the canopy for the mark, with a brass moulding.
    p.shape(arch(1186, 1294, y + 62, ground - 12, 46), CREAM, ink=2, shade=(4, 0), lit=0, dark=LILAC_DARK)
    p.shape(arch(1194, 1286, y + 62, ground - 18, 38), PLUM, ink=1.8, shade=(-7, -7), lit=0, dark=PLUM_DARK)
    p.fill(rect(x0, roof + 36, x1, roof + 52), PLUM_DARK, .55)
    for x in (x0 + 13, 1098, 1382, x1 - 13):
        _pilaster(p, x, roof + 36, ground - 9)
    # The cornice: a plum frieze with cut stones, brackets, and a deep shelf.
    p.shape(rect(x0 - 2, roof + 20, x1 + 2, roof + 38), PLUM_DARK, ink=1.9, shade=0, lit=0,
            marks=lambda: [p.fill(poly([(x, roof + 23.5), (x + 3.4, roof + 29), (x, roof + 34.5), (x - 3.4, roof + 29)]), MARI) for x in range(int(x0) + 30, int(x1), 30)])
    for x in range(int(x0) + 8, int(x1), 30):
        p.shape(f"M {x},{roof + 12} L {x + 14},{roof + 12} L {x + 14},{roof + 20} Q {x + 11},{roof + 30} {x + 7},{roof + 34} Q {x + 3},{roof + 30} {x},{roof + 20} Z", CREAM, ink=1.5, shade=(4, 0), lit=0, dark=LILAC_DARK)
    p.shape(rect(x0 - 3, roof + 8, x1 + 3, roof + 15, 1.4), LILAC_DARK, ink=1.7, shade=0, lit=0)
    p.shape(rect(x0 - 10, roof, x1 + 10, roof + 9, 1.6), CREAM, ink=2, shade=(0, 3), lit=0, dark=LILAC_DARK)
    # The ground floor: blocks of dark stone on a plinth.
    p.fill(rect(x0, ground, x1, street), STONE)
    for r, y in enumerate(range(ground, street - 20, 25)):
        for x in range(int(x0) - 40 + 40 * (r % 2), int(x1), 80):
            a, b = max(x0, x), min(x1, x + 80)
            p.shape(rect(a + .6, y + .6, b - .6, y + 24.4, 2), STONE_LIGHT if (x // 40 + r * 3) % 7 == 0 else STONE, ink=1.5, shade=(0, 3), lit=(1.6, 1.6), dark=STONE_DARK, light=STONE_LIGHT)
    p.shape(rect(x0 - 4, street - 20, x1 + 4, street, 1), STONE_DARK, ink=1.9, shade=0, lit=(0, 3), light=STONE_LIGHT)
    _belt(p, x0, x1, ground, 13)
    for a, b in SHOPS:
        _shop_window(p, a, b, *SHOP_LINES)
    # The entrance: a plum reveal, brass and glass.
    p.shape(rect(1184, 1234, 1296, street), CREAM, ink=2, shade=(4, 0), lit=0, dark=LILAC_DARK)
    p.shape(rect(1194, 1234, 1286, street), PLUM_DEEP, ink=1.7, shade=0, lit=0)
    for a, b, hinge in ((1200, 1240, "left"), (1240, 1280, "right")):
        _door_leaf(p, a, b, 1252, street, hinge)
    p.fill(rect(1194, street - 2.4, 1286, street), BRASS_DARK)


SHOPS = ((798, 1062), (1418, 1682))
SHOP_LINES = (1226, 1306)


def front_over(p, x0, x1, canopy):
    """The glass of the shop windows, and the canopy on its two rods."""
    for a, b in SHOPS:
        _shop_glass(p, a, b, *SHOP_LINES)
    # The shade that the canopy puts on the wall and the doors.
    p.fill(poly([(1106, canopy + 20), (1374, canopy + 20), (1374, canopy + 44), (1106, canopy + 44)]), INKY, .30)
    for x, up in ((1112, 1130), (1368, 1350)):
        p.line(f"M {x},{canopy + 2} L {up},{canopy - 52}", 5)
        p.line(f"M {x},{canopy + 2} L {up},{canopy - 52}", 2.4, BRASS)
        p.shape(oval(up, canopy - 54, 5.4), BRASS, ink=1.6, shade=(1.6, 1.6), lit=(1.2, 1.2), dark=BRASS_DARK, light=BRASS_LIGHT)
    a, b, n = 1100, 1380, 14
    w = (b - a) / n
    d = f"M {a},{canopy + 5} L {b},{canopy + 5} L {b},{canopy + 24} " + " ".join(f"Q {b - w * (k + .5)},{canopy + 38} {b - w * (k + 1)},{canopy + 24}" for k in range(n)) + " Z"

    def folds():
        for k in range(0, n, 2):
            p.fill(rect(a + w * k, canopy, a + w * (k + 1), canopy + 40), blend(MARI, MARI_DARK, .42))
        p.fill(rect(a, canopy + 21, b, canopy + 24), CREAM)
    p.shape(d, MARI, ink=2, shade=0, lit=0, marks=folds)
    p.shape(rect(a - 3, canopy, b + 3, canopy + 8, 1.6), BRASS, ink=1.9, shade=(0, 2.6), lit=(0, 1.6), dark=BRASS_DARK, light=BRASS_LIGHT)


def iron_walk(p, x0, x1, y, thick=9):
    """The edge of a grating that a person walks on."""
    p.shape(rect(x0, y, x1, y + thick, 1.4), IRON, ink=1.7, shade=(0, 3), lit=(0, 2), dark=INKY, light=IRON_LIGHT)
    for x in range(int(x0) + 7, int(x1) - 3, 10):
        p.fill(rect(x, y + 4, x + 4, y + 6.4), INKY)


def iron_rail(p, x0, x1, y, high=21):
    for x in range(int(x0) + 4, int(x1) - 1, 12):
        p.line(f"M {x},{y} L {x},{y - high}", 2.2)
    p.line(f"M {x0},{y - high} L {x1},{y - high}", 4.6)
    p.line(f"M {x0},{y - high} L {x1},{y - high}", 2, IRON_LIGHT)


def fire_escape(p, x0, x1, roof, foot, landings):
    for x in (x0 + 6, x1 - 8):
        p.shape(rect(x - 3, roof + 40, x + 3, foot + 4), IRON, ink=1.6, shade=(2, 0), lit=0, dark=INKY)
    for n, y in enumerate(landings):
        lower = landings[n - 1] if n else foot
        a, b = (x0 + 20, x1 - 24) if n % 2 else (x1 - 24, x0 + 20)
        top = y + 9
        for d in (-4, 4):
            p.line(f"M {a + d},{lower} L {b + d},{top}", 4.6)
            p.line(f"M {a + d},{lower} L {b + d},{top}", 2, IRON)
        for k in range(1, 7):
            f = k / 7
            sx, sy = a + (b - a) * f, lower + (top - lower) * f
            p.line(f"M {sx - 7},{sy} L {sx + 7},{sy}", 3.8)
            p.line(f"M {sx - 7},{sy} L {sx + 7},{sy}", 1.6, IRON_LIGHT)
        iron_rail(p, x0, x1 - 6, y)
        iron_walk(p, x0, x1, y)


def roof_hut(p, roof):
    """The stair head: the plum of the wall, a cream cap and a boarded door."""
    p.shape(rect(800, 374, 904, roof), WALL, ink=2, shade=(6, 0), lit=(2, 0), dark=PLUM_DARK, light=PLUM_LIGHT)
    _courses(p, 803, 384, 898, roof, blend(WALL, PLUM_LIGHT, .2), COURSE, 16, 34)
    p.shape(rect(798, roof - 9, 906, roof, 1), STONE, ink=1.7, shade=0, lit=(0, 2), light=STONE_LIGHT)
    p.fill(rect(802, 378, 902, 385), PLUM_DARK)
    p.shape("M 788,379 L 916,379 L 909,363 L 795,363 Z", CREAM, ink=2, shade=(0, 5), lit=0, dark=LILAC_DARK)
    p.shape(rect(820, 388, 884, roof), CREAM, ink=1.8, shade=(3, 0), lit=0, dark=LILAC_DARK)
    hut_door(p, roof)


def hut_door(p, roof):
    p.shape(rect(828, 395, 876, roof), OAK, ink=1.8, shade=(3, 0), lit=(2, 0), dark=OAK_DARK, light=OAK_LIGHT,
            marks=lambda: [p.line(f"M {x},395 L {x},{roof}", 1.2, OAK_DARK) for x in (840, 852, 864)])
    for y in (408, 462):
        p.shape(rect(829, y, 866, y + 5, 1), BRASS_DARK, ink=1.3, shade=0, lit=(0, 1.4), light=BRASS)
    p.shape(oval(869, 440, 2.8), BRASS, ink=1.3, shade=0, lit=0)


def board_frame(p, board, catwalk, roof, legs, rungs):
    """All of the billboard but its face: the legs, the walk, the lamps, the
    frame of the board and the painter's rungs."""
    x0, y0, x1, y1 = board
    for a, b in zip(legs, legs[1:]):
        for u, v in ((a, b), (b, a)):
            p.line(f"M {u},{catwalk + 8} L {v},{roof - 4}", 4.4)
            p.line(f"M {u},{catwalk + 8} L {v},{roof - 4}", 1.9, IRON_LIGHT)
    for x in legs:
        p.shape(rect(x - 4.4, y1, x + 4.4, roof), IRON, ink=1.8, shade=(3, 0), lit=(1.4, 0), dark=INKY, light=IRON_LIGHT)
        p.shape(rect(x - 11, roof - 6, x + 11, roof, 1), STONE, ink=1.6, shade=0, lit=(0, 1.6), light=STONE_LIGHT)
    p.shape(rect(x0 - 8, y0, x1 + 8, y1 + 8, 3), PLUM_DEEP, ink=2.2, shade=0, lit=(2, 2), light=PLUM_LIGHT)
    p.shape(rect(x0 - 1, y0 + 7, x1 + 1, y1 + 1, 2), MARI, ink=1.9, shade=(3, 3), lit=(2, 2), dark=MARI_DARK, light=MARI_LIGHT)
    for x in (x0 + 3.2, x1 - 3.2):
        for y in (y0 + 11.4, y1 - 3.4):
            p.fill(oval(x, y, 1.6), INKY)
    iron_walk(p, 944, 1664, catwalk)
    for x in range(1010, 1640, 146):
        p.shape(rect(x - 2.4, catwalk - 13, x + 2.4, catwalk), IRON, ink=1.4, shade=0, lit=0)
        p.shape(poly([(x - 12, catwalk - 25), (x + 12, catwalk - 25), (x + 7, catwalk - 11), (x - 7, catwalk - 11)]), BRASS_DARK, ink=1.7, shade=(4, 0), lit=0, dark=OAK_DARK)
        p.shape(oval(x, catwalk - 25, 12, 3), MARI_LIGHT, ink=1.5, shade=0, lit=0)
    for x in (1670, 1734):
        p.shape(rect(x - 2.6, y0 + 6, x + 2.6, roof), IRON, ink=1.6, shade=(2, 0), lit=0, dark=INKY)
    for y in rungs:
        p.shape(poly([(1658, y + 7), (1690, y + 7), (1658, y + 25)]), IRON, ink=1.6, shade=0, lit=0)
        iron_walk(p, 1656, 1740, y)


def brokerage(p, x0, x1, roof, street, awning, sill, balcony):
    """The neighbour: pale render, shut for the day. Its awning, its sill and its
    balcony are the way up to the fire escape."""
    p.shape(rect(x0, roof, x1, street), RENDER, ink=2, shade=(6, 0), lit=0, dark=RENDER_DARK)
    _courses(p, x0 + 14, roof + 20, x1 - 16, 1236, RENDER_LIGHT, RENDER_DARK, 24, 64)
    for s, a in ((1, x0), (-1, x1)):  # quoins
        for r, y in enumerate(range(roof + 14, street - 18, 24)):
            w = 24 if r % 2 else 15
            p.shape(rect(min(a, a + s * w), y, max(a, a + s * w), y + 23, 1), RENDER_LIGHT, ink=1.4, shade=(0, 3), lit=0, dark=RENDER_DARK)
    for x, what in ((140, "low blind"), (236, "blind"), (412, "low blind"), (508, "drapes")):
        sash(p, x, 1012, 44, 78, what, lit=False, top="small")
    # The shop, its shutters down.
    p.shape(rect(126, 1238, 562, 1336, 1), OAK_DARK, ink=2, shade=0, lit=(0, 2), light=OAK)
    for a, b in ((136, 326), (396, 552)):
        def slats():
            for y in range(1246, 1328, 8):
                p.fill(rect(a, y, b, y + 3), CHROME_LIGHT)
                p.line(f"M {a},{y + 7.4} L {b},{y + 7.4}", 1.1, CHROME_DARK)
        p.shape(rect(a, 1246, b, 1328), CHROME, ink=1.7, shade=(4, 4), lit=0, dark=CHROME_DARK, marks=slats)
        p.shape(rect((a + b) / 2 - 8, 1319, (a + b) / 2 + 8, 1325, 2), BRASS, ink=1.3, shade=0, lit=0)
    p.shape(rect(x0 - 3, street - 14, x1 + 3, street, 1), STONE, ink=1.8, shade=0, lit=(0, 2), light=STONE_LIGHT)
    p.shape(rect(335, 1238, 387, street), OAK_DARK, ink=1.8, shade=0, lit=0)
    p.shape(rect(343, 1246, 379, street), LEAF_DARK, ink=1.7, shade=(2, 0), lit=(1.6, 0), dark=INKY, light=LEAF)
    for y, y1 in ((1252, 1290), (1298, 1336)):
        p.shape(rect(348.5, y, 373.5, y1, 1), blend(LEAF_DARK, LEAF, .4), ink=1.2, shade=0, lit=(-1.6, -1.6), light=LEAF_DARK)
    p.shape(oval(374, 1294, 2.4), BRASS, ink=1.2, shade=0, lit=0)
    # The awning.
    p.fill(rect(122, awning + 22, 560, awning + 40), INKY, .28)
    w, n = 22, 20
    d = f"M 120,{awning + 3} L 560,{awning + 3} L 565,{awning + 24} " + " ".join(f"Q {565 - 22.5 * (k + .5)},{awning + 36} {565 - 22.5 * (k + 1)},{awning + 24}" for k in range(n)) + " Z"
    p.shape(d, CREAM, ink=1.9, shade=0, lit=0, marks=lambda: [p.fill(poly([(120 + w * k, awning), (142 + w * k, awning), (115 + 22.5 * (k + 1), awning + 24), (115 + 22.5 * (k + 1), awning + 40), (115 + 22.5 * k, awning + 40), (115 + 22.5 * k, awning + 24)]), LEAF) for k in range(0, n, 2)])
    p.shape(rect(117, awning, 563, awning + 6, 1.4), BRASS, ink=1.7, shade=(0, 2), lit=0, dark=BRASS_DARK)
    # The sill and the balcony, on their brackets.
    for a, b, y, at in ((116, 316, sill, (136, 276)), (368, 580, balcony, (392, 536))):
        p.fill(rect(a + 8, y + 12, b - 8, y + 19), RENDER_DARK)
        for x in at:
            p.shape(f"M {x},{y + 11} L {x + 20},{y + 11} Q {x + 17},{y + 27} {x + 3},{y + 31} L {x},{y + 31} Z", RENDER_LIGHT, ink=1.6, shade=(4, 0), lit=0, dark=RENDER_DARK)
        p.shape(rect(a, y, b, y + 13, 1.4), RENDER_LIGHT, ink=1.9, shade=(0, 5), lit=0, dark=RENDER_DARK)
    iron_rail(p, 372, 576, balcony)
    # The cornice.
    p.fill(rect(x0 + 2, roof + 15, x1 - 2, roof + 22), RENDER_DARK)
    for x in range(int(x0) + 4, int(x1) - 8, 16):
        p.shape(rect(x, roof + 7, x + 8, roof + 15), RENDER_LIGHT, ink=1.2, shade=(2, 0), lit=0, dark=RENDER_DARK)
    p.shape(rect(x0 - 8, roof, x1 + 8, roof + 9, 1.6), RENDER_LIGHT, ink=2, shade=(0, 3), lit=0, dark=RENDER_DARK)


__all__ = ["SHOPS", "SHOP_LINES", "board_frame", "brokerage", "fire_escape", "front_over", "front_wall", "roof_hut", "sash"]
