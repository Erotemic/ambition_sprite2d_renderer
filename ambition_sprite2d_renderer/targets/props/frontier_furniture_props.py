"""The furniture of the Western's rooms, in pieces at the size of the people
(`docs/authoring/level-design-guide.md`, "Scale": 40 units are a metre).

The capital's lobbies and shops, the Lie-Down Inn and Bell's Livery all place
these (`capital_lobbies.py` and `make_specs.py` in `generators/frontier/`).
The walls are bays that repeat; they are quiet and have no contour, and a
window is an opening in its bay.
"""

from __future__ import annotations

import math
import random

from ._ink_svg import INK, InkPen, arch, box, ink_targets, oval, poly
from . import _toon_loops as TL
from .frontier_workshop_props import (
    BLUE, BLUE_LIT, BLUE_SHADE, BRASS, BRASS_LIT, BRASS_SHADE, CREAM, CREAM_SHADE, GLOW, IRON, IRON_DEEP, IRON_LIT,
    IRON_SHADE, OAK, OAK_DEEP, OAK_LIT, OAK_SHADE, RED, RED_LIT, RED_SHADE, SAGE, SAGE_LIT, SAGE_SHADE, STEEL,
    STEEL_LIT, STEEL_SHADE, _bar, _bolt,
)

STRAW, STRAW_LIT, STRAW_SHADE = "#d3a94e", "#f0d283", "#a67c32"
CLAY, CLAY_LIT, CLAY_SHADE = "#b8683f", "#dc9463", "#84452c"
STONE, STONE_LIT, STONE_SHADE = "#b7a48c", "#ded0b7", "#877763"
LINEN = "#f4ecd8"


def _lit_box(p: InkPen, x0, y0, x1, y1, color, lit, r=1.0, ink=1.4) -> None:
    """A block with a contour and an edge to the light."""
    p.fill(box(x0, y0, x1, y1, r), color, ink)
    p.line(f"M {x0 + 2.4},{y1 - 2.6} L {x0 + 2.4},{y0 + 2.4} L {x1 - 2.6},{y0 + 2.4}", lit, 1.0, 0.85)


def _top(p: InkPen, x0, y0, x1, y1) -> None:
    """The top of a table, a counter or a chest."""
    p.fill(box(x0, y0, x1, y1, 1.6), OAK, 1.5)
    p.line(f"M {x0 + 3},{y0 + 1.9} L {x1 - 3},{y0 + 1.9}", OAK_LIT, 1.3)


def _panel(p: InkPen, x0, y0, x1, y1, color, lit, shade) -> None:
    p.fill(box(x0, y0, x1, y1, 1), shade, 1.0)
    p.fill(box(x0 + 2.6, y0 + 2.6, x1 - 2.6, y1 - 2.6, 1), color)
    p.line(f"M {x0 + 3.4},{y1 - 3.6} L {x1 - 3.4},{y1 - 3.6} L {x1 - 3.4},{y0 + 3.6}", lit, 0.9, 0.7)


# Walls.

BAY, HALL = 176, 432
#: The opening of a window: its frame and its glass are those of Oiler's loft.
LIGHT = (50, 176, 126, 292)


def _hall_wall(p: InkPen, w: float, h: float, wall: tuple, foot: tuple, tiles: bool) -> None:
    top, middle, bottom, mark = wall
    base, lit, shade = foot
    dado = h - 92
    p.fill(box(0, 0, w, h), p.fall(top, bottom, middle=middle))
    if tiles:
        # Plaster: the marks of the float, and a painted band under the cornice.
        for i, (x, y) in enumerate(((20, 96), (104, 150), (58, 236), (128, 300), (24, 322))):
            p.line(f"M {x},{y} C {x + 14},{y - 7} {x + 26},{y + 5} {x + 38 - i * 2},{y - 2}", mark, 1.6, 0.35)
        p.fill(box(0, 34, w, 46), shade, opacity=0.5)
    else:
        for i in range(int(w // 22)):
            x = 11 + i * 22
            p.line(f"M {x},40 L {x},{dado - 6}", mark, 1.2, 0.5)
            for y in range(66 + (i % 2) * 20, int(dado) - 14, 40):
                p.fill(poly([(x, y - 5), (x + 3.4, y), (x, y + 5), (x - 3.4, y)]), mark, opacity=0.55)
    p.fill(box(0, 0, w, 18), OAK_DEEP)
    p.fill(box(0, 18, w, 26), OAK_SHADE)
    p.line(f"M 0,19 L {w},19", OAK, 1.4)
    p.fill(box(0, dado, w, h), base)
    if tiles:
        for row in range(5):
            y, shift = dado + 6 + row * 15, 0 if row % 2 else 11
            for i in range(-1, int(w // 22) + 1):
                x = i * 22 + shift
                if (i * 7 + row * 3) % 5 == 0 and x >= 0 and x + 22 <= w:
                    p.fill(box(x + 1, y + 1, x + 21, y + 14), lit, opacity=0.4)
                p.line(f"M {x},{y} L {x},{y + 15}", shade, 1.0, 0.7)
            p.line(f"M 0,{y} L {w},{y}", shade, 1.0, 0.7)
    else:
        step = w / round(w / 44)
        for i in range(round(w / step)):
            x = 4 + i * step
            p.fill(box(x, dado + 12, x + step - 8, h - 16), shade)
            p.fill(box(x + 2, dado + 14, x + step - 10, h - 18), base)
            p.line(f"M {x + 3},{h - 19} L {x + step - 11},{h - 19} L {x + step - 11},{dado + 15}", lit, 0.9, 0.7)
    p.fill(box(0, dado - 4, w, dado + 5), lit)
    p.line(f"M 0,{dado + 5.6} L {w},{dado + 5.6}", shade, 1.6)
    p.fill(box(0, h - 11, w, h), shade)
    p.line(f"M 0,{h - 10} L {w},{h - 10}", lit, 1.2, 0.8)


SKINS = {
    # wall (top, middle, bottom, mark), foot (base, lit, shade), tiles
    "public": (("#6d5a4a", "#b59a76", "#c9b08a", "#a1865f"), ("#4f7a70", "#7fa898", "#33564f"), True),
    "paper": (("#463d4b", "#6d6474", "#807582", "#94879a"), ("#7a4c30", "#a56c42", "#4f2f22"), False),
    "clay": (("#5c3a30", "#a4694a", "#b97c57", "#8f5a40"), ("#7d3f33", "#ad6247", "#55291f"), True),
    "inn": (("#6a5a46", "#b7a27c", "#c8b48d", "#9d8862"), ("#5d6f5a", "#8ba183", "#3f4f40"), False),
}


def wall(skin: str, w: float, h: float, light: bool = False):
    def draw(p: InkPen) -> None:
        _hall_wall(p, w, h, *SKINS[skin])
        if light:
            x0, y0, x1, y1 = LIGHT
            dx, dy = (w - BAY) / 2, h - HALL
            p.opening(box(x0 + dx, y0 + dy, x1 + dx, y1 + dy))
    return draw


def barn_wall(p: InkPen) -> None:
    """136 x 480: the livery's boards on their frame. It repeats."""
    rng = random.Random(9)
    p.fill(box(0, 0, 136, 480), "#74402f")
    for i in range(8):
        x = i * 17
        p.fill(box(x, 0, x + 16, 480), ("#7b4533", "#6e3c2d", "#804a36", "#734030")[(i * 3) % 4])
        p.line(f"M {x + 16.5},0 L {x + 16.5},480", "#46251d", 1.5, 0.9)
        y = rng.uniform(60, 420)
        p.line(f"M {x + 5},{y} C {x + 3},{y + 18} {x + 8},{y + 30} {x + 6},{y + 52}", "#5a2f24", 1.1, 0.7)
        p.fill(oval(x + 8, rng.uniform(80, 440), 2.0, 3.2), "#55291f", opacity=0.6)
    p.fill(box(0, 0, 136, 110), p.fall("#22120f", "#74402f"), opacity=0.6)
    for y in (150, 330):
        p.fill(box(0, y, 136, y + 12), "#5b3325")
        p.line(f"M 0,{y + 1} L 136,{y + 1}", "#8f5a43", 1.2)
        p.fill(box(0, y + 12, 136, y + 15), "#3b1f18", opacity=0.6)
        for x in (8, 76):
            p.fill(oval(x, y + 6, 1.4), "#3b1f18")
    p.fill(box(0, 464, 136, 480), "#4a2a20")
    p.line("M 0,465 L 136,465", "#7e4e3a", 1.2)


# Stairs, galleries and doors.

def gallery(p: InkPen) -> None:
    """176 x 30: the front of a gallery: boards on a beam. It repeats."""
    p.fill(box(0, 0, 176, 8), OAK)
    p.line("M 0,1.2 L 176,1.2", OAK_LIT, 1.8)
    p.line("M 0,8 L 176,8", INK, 1.4)
    for x in range(22, 176, 44):
        p.line(f"M {x},2 L {x},8", OAK_SHADE, 1.2)
    p.fill(box(0, 9, 176, 25), OAK_SHADE)
    p.line("M 0,11 L 176,11", OAK, 1.3)
    for x in range(22, 176, 44):
        p.fill(oval(x, 17, 2.2), BRASS_SHADE)
        p.fill(oval(x - .5, 16.5, 1.1), BRASS_LIT)
    p.line("M 0,25 L 176,25 M 0,.6 L 176,.6", INK, 1.2)
    p.fill(box(0, 26, 176, 29.4), OAK_DEEP)


def rail(p: InkPen) -> None:
    """88 x 34: turned balusters under a hand rail. It repeats."""
    for x in range(5, 88, 11):
        p.fill(f"M {x - 1.4},5 L {x + 1.4},5 L {x + 2.6},14 L {x + 1.2},20 L {x + 2},33 L {x - 2},33 L {x - 1.2},20 L {x - 2.6},14 Z", OAK_SHADE, 1.0)
        p.line(f"M {x - .6},8 L {x - 1.4},14", OAK_LIT, 0.8)
    p.fill(box(0, 1, 88, 6), OAK)
    p.line("M 0,2.2 L 88,2.2", OAK_LIT, 1.2)
    p.line("M 0,.8 L 88,.8 M 0,6 L 88,6", INK, 1.2)


def post(p: InkPen) -> None:
    """14 x 120: a chamfered post with a bracket at its head."""
    p.fill(box(3, 8, 11, 119), p.fall(OAK, OAK_SHADE, across=True), 1.3)
    p.line("M 5,14 L 5,112", OAK_LIT, 1.1, 0.8)
    p.fill(box(1, 1, 13, 9, 1), OAK, 1.3)
    p.fill(box(1, 110, 13, 119, 1), OAK_SHADE, 1.3)


STAIR_RUN, STAIR_RISE, STAIR_RAIL = 224, 144, 34


def stair(p: InkPen) -> None:
    """A stair from the floor (left) up to a gallery (right), 224 along and 144
    up, with a rail of 34 over it."""
    n, r = 14, STAIR_RAIL
    run, rise = STAIR_RUN / n, STAIR_RISE / n
    at = lambda x: r + STAIR_RISE - x * STAIR_RISE / STAIR_RUN
    wall_under = poly([(0, r + STAIR_RISE), (STAIR_RUN, r), (STAIR_RUN, r + STAIR_RISE)])
    with p.inside(wall_under):
        p.fill(wall_under, OAK_DEEP)
        for x in range(0, STAIR_RUN, 14):
            p.line(f"M {x},{r} L {x},{r + STAIR_RISE}", "#5d3a26", 1.4)
    # A cupboard under the stair.
    _panel(p, 150, 118, 212, 172, OAK_SHADE, OAK, OAK_DEEP)
    p.fill(oval(204, 146, 2.2), BRASS, 0.9)
    for i in range(n):
        x, y = i * run, r + STAIR_RISE - (i + 1) * rise
        p.fill(box(x, y + 3, x + run + 1, y + rise + 5), CREAM_SHADE)
        p.fill(box(x - 1.5, y, x + run + 1, y + 3.6), OAK, 1.0)
        p.line(f"M {x},{y + 1.2} L {x + run},{y + 1.2}", OAK_LIT, 0.9)
    p.fill(poly([(0, r + STAIR_RISE - 1), (6, r + STAIR_RISE - 1), (STAIR_RUN, r + 13), (STAIR_RUN, r + 3)]), OAK_SHADE, 1.3)
    for i in range(1, n * 2):
        x = i * run / 2
        p.line(f"M {x},{at(x) - 1} L {x},{at(x) - 27}", INK, 2.6)
        p.line(f"M {x},{at(x) - 1} L {x},{at(x) - 27}", OAK, 1.2)
    _bar(p, f"M 6,{at(6) - 28} L {STAIR_RUN - 1},{at(STAIR_RUN) - 28}", OAK, 3.6, OAK_LIT, 1.2)
    _lit_box(p, 1, 132, 9, 177, OAK, OAK_LIT)
    p.fill(oval(5, 129, 4.6), OAK, 1.3)


def flat_door(color: str, lit: str, shade: str):
    def draw(p: InkPen) -> None:
        """64 x 104: the door of somebody's flat."""
        p.fill(box(1, 1, 63, 103.4), OAK_SHADE, 1.5)
        p.line("M 3.4,102 L 3.4,3.6 L 60,3.6", OAK, 1.3)
        p.fill(box(8, 8, 56, 103.4), color, 1.5)
        p.line("M 10.4,101 L 10.4,10.4 L 53,10.4", lit, 1.2)
        for y0, y1 in ((16, 50), (60, 94)):
            for x in (14, 34):
                _panel(p, x, y0, x + 16, y1, color, lit, shade)
        p.fill(oval(32, 21, 5.6, 4.2), BRASS, 1.0)
        p.line("M 29,20.6 L 35,20.6", BRASS_SHADE, 1.0)
        p.fill(oval(51, 57, 2.6), BRASS, 1.0)
        p.fill(box(24, 53, 40, 57, 1), BRASS_SHADE, 0.9)
    return draw


# A hall.

def bench(p: InkPen) -> None:
    """96 x 36: a hall bench with a back of slats."""
    for x in (8, 84):
        _bar(p, f"M {x},35 L {x},3", OAK_SHADE, 3.2, OAK, 1.1)
    for y in (4, 10.5):
        _lit_box(p, 3, y, 93, y + 4.4, OAK, OAK_LIT, 1, 1.2)
    for x in (14, 78):
        _bar(p, f"M {x},35 L {x},20", OAK_SHADE, 3.2, OAK, 1.1)
    _top(p, 1, 17, 95, 21.6)
    p.line("M 12,29 L 82,29", INK, 3.0)
    p.line("M 12,29 L 82,29", OAK_SHADE, 1.4)


def letter_boxes(p: InkPen) -> None:
    """88 x 60: a brass letter box for each flat; one has too many letters."""
    p.fill(box(1, 1, 87, 59, 2), OAK_SHADE, 1.6)
    p.line("M 4,56 L 4,4 L 84,4", OAK, 1.3)
    for row in range(3):
        for col in range(4):
            x, y = 7 + col * 19, 8 + row * 16.4
            p.fill(box(x, y, x + 16.6, y + 14, 1), BRASS, 1.1)
            p.line(f"M {x + 1.8},{y + 12} L {x + 1.8},{y + 1.8} L {x + 14},{y + 1.8}", BRASS_LIT, 0.9)
            p.fill(box(x + 3.4, y + 4, x + 13.2, y + 6.2), BRASS_SHADE)
            p.fill(oval(x + 8.3, y + 10, 1.2), INK)
    for dx, dy, turn in ((0, 0, -3), (3, -2, 1.5), (6, 1, 4)):
        p.fill(poly([(66 + dx, 25 + dy), (75 + dx, 24 + dy + turn), (76 + dx, 33 + dy + turn), (67 + dx, 34 + dy)]), LINEN, 0.9)


def desk(p: InkPen) -> None:
    """128 x 44: the desk of a hall or an inn: panels under a wide top."""
    p.fill(box(5, 6, 123, 43.4), OAK_SHADE, 1.6)
    for i in range(3):
        _panel(p, 10 + i * 37, 11, 44 + i * 37, 38, OAK_SHADE, OAK, OAK_DEEP)
        mid = 27 + i * 37
        p.fill(poly([(mid, 17), (mid + 7, 24.5), (mid, 32), (mid - 7, 24.5)]), OAK, 0.9)
    _top(p, 1, 1, 127, 7)


def desk_things(p: InkPen) -> None:
    """52 x 26: a lamp, the book of guests, and a bell."""
    p.glow(10, 12, 13, GLOW, 0.6)
    p.fill(box(5, 22.6, 15, 25.4, 1), BRASS, 1.0)
    p.line("M 10,23 L 10,12", INK, 3.0)
    p.line("M 10,23 L 10,12", BRASS, 1.4)
    p.fill("M 2,13 L 6,3 L 14,3 L 18,13 Z", "#f3cf86", 1.2)
    p.fill(poly([(21, 23), (30, 21), (39, 23), (39, 25.4), (21, 25.4)]), RED, 1.0)
    p.fill("M 22,22.6 C 25,20 28,20 30,21.6 C 32,20 35,20 38,22.6 Z", LINEN, 0.9)
    p.fill("M 42,24 C 42,18 50,18 50,24 Z", BRASS, 1.1)
    p.fill(box(41, 23.6, 51, 25.4), BRASS_SHADE, 0.9)
    p.fill(oval(46, 18, 1.3), BRASS_LIT, 0.8)


def keys(p: InkPen) -> None:
    """72 x 54: a key for each room on its peg. Two are out."""
    _lit_box(p, 1, 1, 71, 53, OAK, OAK_LIT, 2, 1.5)
    p.fill(box(5, 5, 67, 49), OAK_DEEP)
    for i in range(12):
        x, y = 13 + (i % 4) * 15.4, 11 + (i // 4) * 14
        p.fill(box(x - 4.4, y - 3.6, x + 4.4, y - .8), CREAM_SHADE)
        if i in (5, 10):
            p.fill(oval(x, y + 2, 1), OAK)
            continue
        p.line(oval(x, y + 2.4, 1.9), BRASS, 1.3)
        p.line(f"M {x},{y + 4.4} L {x},{y + 9} L {x + 2.2},{y + 9} M {x},{y + 7} L {x + 1.8},{y + 7}", BRASS, 1.2)


def tall_clock(p: InkPen, t: float) -> None:
    """28 x 92: a long clock. It is right, which is rare on this line."""
    p.fill(box(4, 26, 24, 80), OAK, 1.4)
    p.fill(box(1, 78, 27, 91.4, 1), OAK_SHADE, 1.4)
    p.fill("M 1,28 L 1,10 C 1,2 27,2 27,10 L 27,28 Z", OAK, 1.5)
    p.line("M 3.4,25 L 3.4,11 C 4,6.6 10,5 14,5", OAK_LIT, 1.1)
    p.fill(oval(14, 16, 8.6), CREAM, 1.2)
    p.line("M 14,16 L 14,10 M 14,16 L 18,18", INK, 1.2)
    p.fill(box(8, 34, 20, 73, 1), "#33231d", 1.1)
    x, y = 14 + 2.6 * math.sin(math.tau * t), 64 - .3 * math.sin(math.tau * t) ** 2
    p.line(f"M 14,34 L {x:.2f},{y:.2f}", BRASS, 1.1)
    p.fill(oval(round(x, 2), round(y, 2), 3.6), BRASS, 1.0)
    p.line("M 9.8,71 L 9.8,36", "#ffffff", 0.9, 0.3)


def notices(p: InkPen) -> None:
    """72 x 50: a cork board: a lost cat, a dance, a room to let."""
    _lit_box(p, 1, 1, 71, 49, OAK_SHADE, OAK, 1.5, 1.5)
    p.fill(box(5, 5, 67, 45), "#bd8c56")
    for x0, y0, x1, y1, c, t in ((9, 9, 27, 33, LINEN, -1), (31, 8, 48, 26, "#e9c1a0", 1.4), (51, 12, 64, 30, "#cfdcc6", -1.6), (32, 30, 52, 42, LINEN, 1)):
        p.fill(poly([(x0, y0 + t), (x1, y0), (x1 + t, y1), (x0 + t, y1 + t)]), c, 0.8)
        for y in range(int(y0) + 5, int(y1) - 2, 4):
            p.line(f"M {x0 + 3},{y} L {x1 - 3},{y}", "#8c7a68", 0.8, 0.8)
        p.fill(oval((x0 + x1) / 2, y0 + 2, 1.3), RED, 0.6)
    p.fill(oval(18, 24, 4.4, 3.6), "#5b4a42")
    p.fill(poly([(14.4, 22.4), (15, 17.6), (18, 20.8), (21, 17.6), (21.6, 22.4)]), "#5b4a42")


def palm(p: InkPen) -> None:
    """44 x 84: a palm in a glazed pot."""
    for i, (x, y, bend) in enumerate(((3, 28, -8), (10, 8, -5), (22, 1, 0), (34, 7, 5), (42, 26, 8), (6, 46, -4), (38, 45, 4))):
        stem = f"M 22,62 C {22 + bend * .4},{(62 + y) / 2} {(22 + x) / 2},{y - 2} {x},{y + 6}"
        p.line(stem, INK, 3.2)
        p.line(stem, SAGE_SHADE, 1.6)
        for k in range(7):
            t = 0.35 + k * 0.105
            u = 1 - t
            px = u**3 * 22 + 3 * u * u * t * (22 + bend * .4) + 3 * u * t * t * (22 + x) / 2 + t**3 * x
            py = u**3 * 62 + 3 * u * u * t * (62 + y) / 2 + 3 * u * t * t * (y - 2) + t**3 * (y + 6)
            for d in (-1, 1):
                size = 7.5 - abs(k - 3) * .8
                tip = (px + d * size * .75 + (x - 22) * .06, py + size * .75)
                p.fill(f"M {px},{py} Q {px + d * size * .7},{py} {tip[0]},{tip[1]} Q {px + d * 1.4},{py + size * .5} {px},{py} Z",
                       (SAGE, "#5f8257", SAGE_LIT)[(i + k) % 3], 0.7)
    p.fill("M 8,62 L 36,62 L 32,83 L 12,83 Z", BLUE, 1.5)
    p.line("M 12,66 L 15,80", BLUE_LIT, 1.8)
    p.fill(box(6, 58, 38, 64, 1.6), BLUE, 1.4)
    p.line("M 9,60 L 34,60", BLUE_LIT, 1.1)


def umbrellas(p: InkPen) -> None:
    """24 x 46: three umbrellas in a stand. It has not rained this year."""
    for x, c, top in ((7, RED, 3), (12, BLUE, 1), (17, "#4b4650", 6)):
        p.line(f"M {x},{top + 8} L {x},{top + 3} C {x},{top - 1} {x + 5},{top - 1} {x + 5},{top + 3}", INK, 3.0)
        p.line(f"M {x},{top + 8} L {x},{top + 3} C {x},{top - 1} {x + 5},{top - 1} {x + 5},{top + 3}", OAK, 1.4)
        p.fill(poly([(x - 1.4, top + 7), (x + 1.4, top + 7), (x + 3, 40), (x - 3, 40)]), c, 1.0)
    p.fill(box(2, 24, 22, 45.4, 2), IRON, 1.4)
    p.line("M 4.4,42 L 4.4,27", IRON_LIT, 1.2)
    for y in (29, 40):
        p.line(f"M 2,{y} L 22,{y}", BRASS, 1.4)


def pram(p: InkPen) -> None:
    """54 x 44: a pram parked under the letter boxes."""
    p.line("M 6,14 C 2,12 1,8 3,5", INK, 3.4)
    p.line("M 6,14 C 2,12 1,8 3,5", OAK, 1.6)
    p.fill("M 6,15 L 48,15 C 48,27 41,32 30,32 L 20,32 C 11,32 6,26 6,15 Z", BLUE_SHADE, 1.5)
    p.fill("M 26,15 C 26,4 36,1 44,3 C 49,5 50,10 48,15 Z", BLUE, 1.5)
    p.line("M 30,14 C 31,8 36,5 42,5.4 M 38,14.6 C 38,10 41,7 45,7", BLUE_SHADE, 1.0)
    p.line("M 9,18 C 10,24 13,28 19,29", BLUE_LIT, 1.4)
    p.fill("M 8,15 C 12,10 20,10 25,15 Z", LINEN, 1.1)
    for x in (15, 40):
        p.line(oval(x, 36, 6.4), INK, 3.0)
        p.line(oval(x, 36, 6.4), STEEL, 1.1)
        for a in range(4):
            c, s = math.cos(a * math.pi / 4), math.sin(a * math.pi / 4)
            p.line(f"M {x - 6 * c},{36 - 6 * s} L {x + 6 * c},{36 + 6 * s}", STEEL_SHADE, 0.7)


def bicycle(p: InkPen) -> None:
    """70 x 44: somebody's way to the early shift."""
    for x in (15, 55):
        p.line(oval(x, 30, 12), INK, 3.6)
        p.line(oval(x, 30, 12), "#6d6468", 1.6)
        for a in range(6):
            c, s = math.cos(a * math.pi / 6), math.sin(a * math.pi / 6)
            p.line(f"M {x - 11 * c},{30 - 11 * s} L {x + 11 * c},{30 + 11 * s}", STEEL_SHADE, 0.6)
    frame = "M 15,30 L 26,14 L 49,14 L 33,31 L 15,30 M 26,14 L 33,31 M 55,30 L 48,9"
    p.line(frame, INK, 4.4)
    p.line(frame, RED, 2.2)
    p.line("M 48,9 C 50,5 55,5 57,8", INK, 3.4)
    p.line("M 48,9 C 50,5 55,5 57,8", STEEL, 1.6)
    p.line("M 26,14 L 24.6,9", INK, 2.6)
    p.fill("M 18,8.6 C 18,5.4 30,5.6 31,8.6 C 27,11 22,11 18,8.6 Z", OAK_SHADE, 1.1)
    p.fill(oval(33, 31, 4.4), STEEL, 1.1)


def sconce(p: InkPen) -> None:
    """24 x 34: a gas lamp on a brass arm."""
    p.glow(12, 13, 12, GLOW, 0.75)
    p.fill(oval(12, 28, 4.2, 5.2), BRASS, 1.1)
    p.line("M 12,26 L 12,20", INK, 3.0)
    p.line("M 12,26 L 12,20", BRASS, 1.5)
    p.fill("M 6,20 C 3,12 6,5 12,4 C 18,5 21,12 18,20 Z", "#ffe7ae", 1.2)
    p.line("M 8,16 C 7,12 8.4,8.6 10.6,7", "#ffffff", 1.4, 0.9)
    p.fill(box(6, 19, 18, 22, 1), BRASS, 1.0)


def board(p: InkPen) -> None:
    """240 x 32: a painted board. The room writes on it."""
    p.fill(box(1, 1, 239, 31, 2), OAK, 1.5)
    p.line("M 4,3.4 L 236,3.4", OAK_LIT, 1.2)
    p.fill(box(5, 5.4, 235, 26.6, 1), "#2f4a47", 1.1)
    for x in (12, 228):
        _bolt(p, x, 16, 1.6, BRASS_LIT)


# A shop.

def counter(p: InkPen) -> None:
    """144 x 44: a shop counter with drawers for what is sold by weight."""
    p.fill(box(4, 6, 140, 43.4), SAGE, 1.6)
    p.fill(box(4, 37, 140, 43.4), SAGE_SHADE)
    for row in range(2):
        for col in range(6):
            x, y = 9 + col * 21.4, 10 + row * 13.4
            p.fill(box(x, y, x + 18.8, y + 11, 1), SAGE_LIT, 1.0)
            p.line(f"M {x + 1.8},{y + 9.6} L {x + 17},{y + 9.6}", SAGE_SHADE, 1.0)
            p.fill(box(x + 6, y + 3, x + 13, y + 6.6), LINEN)
            p.fill(oval(x + 9.4, y + 8.4, 1.4), BRASS, 0.7)
    p.line("M 4,43.4 L 4,6 M 140,6 L 140,43.4", INK, 1.6)
    _top(p, 1, 1, 143, 7)


def scales(p: InkPen) -> None:
    """32 x 32: the scales, with a pound on one side and nuts on the other."""
    p.fill(box(9, 28, 23, 31.4, 1), BRASS_SHADE, 1.0)
    p.line("M 16,28 L 16,6", INK, 3.4)
    p.line("M 16,28 L 16,6", BRASS, 1.8)
    p.line("M 5,9 L 27,7", INK, 3.2)
    p.line("M 5,9 L 27,7", BRASS, 1.6)
    p.fill(oval(16, 5, 2.4), BRASS_LIT, 1.0)
    for x, y in ((5, 9), (27, 7)):
        p.line(f"M {x},{y} L {x - 4},{y + 10} M {x},{y} L {x + 4},{y + 10}", BRASS_SHADE, 0.8)
        p.fill(f"M {x - 5},{y + 10} L {x + 5},{y + 10} C {x + 4},{y + 14} {x - 4},{y + 14} {x - 5},{y + 10} Z", BRASS, 1.0)
    p.fill(box(3, 14, 7.4, 19), STEEL_SHADE, 0.9)
    for x in (25, 28, 26.6):
        p.fill(oval(x, 16.2 - (x == 26.6) * 1.8, 1.6), OAK_SHADE, 0.7)


def _shelves(p: InkPen, w: float, h: float, rows: list, color=OAK_SHADE, lit=OAK) -> None:
    p.fill(box(2, 2, w - 2, h - 1), p.fall("#4d3324", "#2f1d17"), 1.5)
    for y in rows:
        p.fill(box(3, y, w - 3, y + 3.6), color, 1.0)
        p.line(f"M 5,{y + 1.2} L {w - 5},{y + 1.2}", lit, 0.9)
    for x in (1, w - 6):
        p.fill(box(x, 1, x + 5, h - .6), color, 1.3)
        p.line(f"M {x + 1.6},4 L {x + 1.6},{h - 4}", lit, 0.9)
    p.fill(box(0.8, 0.8, w - .8, 5.4, 1), lit, 1.3)


def tins(p: InkPen) -> None:
    """96 x 100: tins, jars and packets."""
    rows = [31, 60, 92]
    _shelves(p, 96, 100, rows)
    rng = random.Random(4)
    for r, y in enumerate(rows):
        x = 9.0
        while x < 82:
            kind = rng.random()
            if kind < 0.45:
                w, h, c = 9.4, rng.choice((13, 16)), rng.choice((RED, BLUE, "#d9b253", SAGE))
                p.fill(box(x, y - h, x + w, y, 1), c, 0.9)
                p.fill(box(x, y - h * .72, x + w, y - h * .3), LINEN)
                p.fill(oval(x + w / 2, y - h * .5, 1.8), c)
                p.line(f"M {x + 1.4},{y - 1.6} L {x + 1.4},{y - h + 1.6}", "#ffffff", 0.9, 0.5)
            elif kind < 0.75:
                w, h, c = 9.0, 15, rng.choice(("#b0673a", "#8f3b45", "#c9a14a"))
                p.fill(box(x, y - h + 3, x + w, y, 2), c, 0.9)
                p.fill(box(x + .6, y - h, x + w - .6, y - h + 3.8, 1), BRASS, 0.8)
                p.line(f"M {x + 2},{y - 3} L {x + 2},{y - h + 6}", "#ffffff", 1.1, 0.6)
            else:
                w, h, c = 11.5, rng.choice((17, 20)), rng.choice(("#cfae7a", "#b8c4b4", "#d8a58d"))
                p.fill(poly([(x, y), (x, y - h + 2), (x + 2, y - h), (x + w - 2, y - h), (x + w, y - h + 2), (x + w, y)]), c, 0.9)
                p.fill(box(x + 2.4, y - h * .62, x + w - 2.4, y - h * .28), OAK_SHADE, opacity=0.75)
            x += w + 1.6


def _crate(p: InkPen) -> None:
    p.fill(box(1, 11, 47, 31.4), OAK_SHADE, 1.4)
    for y in (12, 18.6, 25.2):
        p.fill(box(2, y, 46, y + 5.4), OAK, 0.9)
        p.line(f"M 4,{y + 1.3} L 44,{y + 1.3}", OAK_LIT, 0.8)
    for x in (2, 41):
        p.fill(box(x, 10.6, x + 5, 31.4), OAK_SHADE, 1.0)


def fruit(color: str, lit: str, leaf: bool):
    def draw(p: InkPen) -> None:
        """48 x 32: a crate, heaped."""
        rng = random.Random(len(color) + int(leaf) * 5)
        for row, n in ((0, 6), (1, 5), (2, 3)):
            for i in range(n):
                x = 24 + (i - (n - 1) / 2) * 7.4 + rng.uniform(-.8, .8)
                y = 12 - row * 4.2 + rng.uniform(-.6, .6)
                p.fill(oval(x, y, 4.4, 4.0), color, 0.9)
                p.fill(oval(x - 1.4, y - 1.4, 1.2), lit)
                if leaf:
                    p.line(f"M {x},{y - 3.6} C {x - 2},{y - 7} {x + 1},{y - 8} {x + 3},{y - 7}", SAGE, 1.4)
        _crate(p)
    return draw


def barrel(p: InkPen) -> None:
    """34 x 44: a barrel of pickles, with its tongs."""
    body = "M 5,5 C 1,16 1,30 5,43.2 L 29,43.2 C 33,30 33,16 29,5 Z"
    p.fill(body, p.fall(OAK, OAK_SHADE, across=True), 1.5)
    for x in (10, 17, 24):
        p.line(f"M {x},6 C {x + (x - 17) * .3},18 {x + (x - 17) * .3},30 {x},42", OAK_DEEP, 0.9, 0.8)
    p.line("M 7,8 C 4,18 4,28 7,40", OAK_LIT, 1.3)
    for y, d in ((11, 1.6), (34, 1.4)):
        p.fill(box(4.6 - d, y, 29.4 + d, y + 3.4), STEEL_SHADE, 1.0)
    p.fill(oval(17, 5, 12.4, 3.6), OAK_DEEP, 1.3)
    p.fill(oval(17, 5.4, 9.6, 2.2), "#6f8a45")
    for x in (12, 18, 22):
        p.fill(oval(x, 4.8, 2.6, 1.2), "#98b35f", 0.6)


def hams(p: InkPen) -> None:
    """88 x 52: hams, sausages and garlic on a rail from the ceiling."""
    _bar(p, "M 2,5 L 86,5", STEEL_SHADE, 2.4, STEEL, 1.0)
    for x in (14, 66):
        p.line(f"M {x},6 L {x},14", INK, 1.4)
        p.fill(f"M {x - 2},14 C {x - 3},20 {x - 9},24 {x - 9},34 C {x - 9},44 {x + 9},44 {x + 9},34 C {x + 9},24 {x + 3},20 {x + 2},14 Z", "#a4523f", 1.4)
        p.line(f"M {x - 5.6},36 C {x - 6},30 {x - 3},26 {x - 1.6},21", "#dc8c6c", 1.8)
        p.fill(oval(x, 15, 2.2, 2.8), LINEN, 0.9)
    for i in range(4):
        x = 32 + i * 6
        p.line(f"M {x},6 C {x - 1},18 {x + 1},30 {x},{42 - (i % 2) * 6}", INK, 5.0)
        p.line(f"M {x},6 C {x - 1},18 {x + 1},30 {x},{42 - (i % 2) * 6}", "#8c3d34", 3.0)
        for y in (17, 28):
            p.line(f"M {x - 1.6},{y} L {x + 1.6},{y}", LINEN, 1.0)
    p.line("M 80,6 L 80,38", STRAW_SHADE, 1.6)
    for i in range(6):
        p.fill(oval(80 + (-2.6 if i % 2 else 2.6), 14 + i * 5, 3.6, 3.2), LINEN, 0.8)


def sacks(p: InkPen) -> None:
    """62 x 36: flour, and beans that are open."""
    p.fill("M 26,35.2 C 24,22 28,12 33,10 L 52,10 C 58,12 62,24 60,35.2 Z", "#d8c49a", 1.5)
    p.fill("M 33,10 C 30,5 34,2 37,5 L 42,3 L 47,5 C 51,2 55,5 52,10 Z", "#d8c49a", 1.3)
    p.line("M 32,10 L 53,10", OAK_SHADE, 1.8)
    p.line("M 29,31 C 28,22 30,17 33,14", "#f3e5c1", 1.6)
    p.fill(oval(44, 23, 6.4, 5.2), BLUE, 0.0, 0.7)
    p.fill("M 2,35.2 C 0,25 3,18 6,17 L 27,17 C 31,19 32,28 31,35.2 Z", "#c5a874", 1.5)
    p.fill(oval(16.5, 17, 11.6, 3.6), "#a88a58", 1.3)
    p.fill(oval(16.5, 16.4, 9, 2.4), "#6b3f2b")
    for x in (11, 15, 19, 22):
        p.fill(oval(x, 15.8, 1.6, 1.1), "#9a6242")


def jars(p: InkPen) -> None:
    """66 x 22: jars of sweets."""
    for i, colors in enumerate(((RED_LIT, LINEN), ("#e2b64e", "#f4dc92"), ("#5f9a72", "#a9d3a4"), ("#7b5fa0", "#c3a7dd"))):
        x = 2 + i * 16
        p.fill(box(x, 6, x + 13.6, 21.4, 2.4), "#dcebe6", 1.1)
        rng = random.Random(i)
        for k in range(14):
            p.fill(oval(x + 2.6 + (k % 5) * 2.1, 19.2 - (k // 5) * 3.2 + rng.uniform(-.5, .5), 1.35), colors[k % 2])
        p.line(f"M {x + 2},18 L {x + 2},9", "#ffffff", 1.2, 0.9)
        p.fill(box(x + 1, 3.6, x + 12.6, 7, 1), BRASS, 1.0)
        p.fill(oval(x + 6.8, 2.6, 1.8), BRASS_LIT, 0.8)


def papers(p: InkPen) -> None:
    """44 x 60: the news, in a wire rack."""
    for x in (4, 40):
        _bar(p, f"M {x},59 L {x},2", IRON, 2.0, IRON_LIT, 1.0)
    for row in range(3):
        y = 5 + row * 17
        for i, x in enumerate((7, 23)):
            c = (LINEN, "#e7d6b4", "#efe5cc")[(row + i) % 3]
            p.fill(poly([(x, y + 1), (x + 14, y), (x + 14, y + 15), (x, y + 15)]), c, 0.9)
            p.fill(box(x + 1.6, y + 2, x + 12.4, y + 4.4), "#4a4248")
            p.fill(box(x + 1.6, y + 6, x + 6.6, y + 11), "#9c8d7c")
            for d in (6.6, 8.8, 11):
                p.line(f"M {x + 8},{y + d} L {x + 12.4},{y + d}", "#8c7a68", 0.7)
        _bar(p, f"M 4,{y + 14} L 40,{y + 14}", IRON, 1.8, IRON_LIT, 0.9)


# The clothier.

def _dress(p: InkPen, x: float, y: float, c: str, lit: str, long: float, wide: float) -> None:
    p.line(f"M {x},{y - 5} C {x + 2},{y - 8} {x + 3},{y - 4} {x},{y - 1}", STEEL_SHADE, 1.0)
    p.fill(f"M {x - 5},{y} L {x + 5},{y} L {x + 6},{y + 14} L {x + wide},{y + long} L {x - wide},{y + long} L {x - 6},{y + 14} Z", c, 1.1)
    p.line(f"M {x - 3.4},{y + 3} L {x - 4},{y + 15} L {x - wide + 2},{y + long - 2}", lit, 1.2)


def garments(p: InkPen) -> None:
    """96 x 76: coats and dresses on a rail with wheels."""
    for x in (5, 91):
        _bar(p, f"M {x},72 L {x},5", STEEL_SHADE, 2.2, STEEL, 1.0)
        p.fill(oval(x, 73, 2.4), "#3f3a40", 0.9)
    _bar(p, "M 5,5 L 91,5", STEEL_SHADE, 2.4, STEEL, 1.0)
    p.line("M 5,68 L 91,68", INK, 3.0)
    p.line("M 5,68 L 91,68", STEEL_SHADE, 1.4)
    for i, (c, lit, long) in enumerate(((RED, RED_LIT, 50), ("#d1b36c", "#f0dca2", 42), (BLUE, BLUE_LIT, 54), ("#6d4f78", "#a07fab", 47), (SAGE, SAGE_LIT, 52), (CLAY, CLAY_LIT, 40))):
        _dress(p, 14 + i * 13.6, 10, c, lit, long, 8.4)


def dress_form(p: InkPen) -> None:
    """32 x 70: a dress that is nearly done, on its form."""
    p.line("M 16,46 L 16,64 M 7,69 L 16,63 L 25,69", INK, 3.4)
    p.line("M 16,46 L 16,64 M 7,69 L 16,63 L 25,69", OAK, 1.6)
    p.fill("M 13,4 L 19,4 L 20,9 C 26,10 27,15 25,20 C 23,26 22,27 23,31 L 9,31 C 10,27 9,26 7,20 C 5,15 6,10 12,9 Z", "#d9c09a", 1.4)
    p.fill(oval(16, 3.4, 3.4, 2.4), OAK, 1.1)
    p.fill("M 9,27 C 13,30 19,30 23,27 L 31,58 C 22,63 10,63 1,58 Z", BLUE, 1.5)
    for x, d in ((8, -2.6), (16, 0), (24, 2.6)):
        p.line(f"M {x + d * -.6},33 L {x + d},58", BLUE_SHADE, 1.1)
    p.line("M 9.6,31 L 4,56", BLUE_LIT, 1.4)
    p.line("M 9,20 C 12,22 14,27 13,30", BRASS_LIT, 1.6)


def cloth(p: InkPen) -> None:
    """92 x 96: bolts of cloth on their shelves."""
    rows = [30, 58, 88]
    _shelves(p, 92, 96, rows)
    colors = ((RED, RED_LIT), (BLUE, BLUE_LIT), ("#d1b36c", "#f0dca2"), (SAGE, SAGE_LIT), ("#6d4f78", "#a07fab"), (CLAY, CLAY_LIT), (LINEN, "#ffffff"))
    for r, y in enumerate(rows):
        for layer in range(3 if r else 2):
            for side in range(2):
                c, lit = colors[(r * 5 + layer * 2 + side * 3) % 7]
                x0, y0 = 8 + side * 39 + layer * 1.5, y - 7.4 * (layer + 1)
                p.fill(box(x0, y0, x0 + 36 - layer * 2, y0 + 7.2, 2.6), c, 0.9)
                p.line(f"M {x0 + 3},{y0 + 2.2} L {x0 + 31 - layer * 2},{y0 + 2.2}", lit, 1.1)
                p.fill(oval(x0 + 3.6, y0 + 3.7, 1.7), OAK, 0.6)


def looking_glass(p: InkPen) -> None:
    """36 x 84: a long glass that tips on its stand."""
    for x in (4, 32):
        _bar(p, f"M {x},82 L {x},30", OAK_SHADE, 2.6, OAK, 1.1)
    _bar(p, "M 1,82 L 9,82 M 27,82 L 35,82", OAK_SHADE, 2.6, "", 1.0)
    p.fill(oval(18, 38, 13.6, 36), OAK, 1.5)
    glass = oval(18, 38, 10.6, 32.6)
    p.fill(glass, "#a9c6c6", 1.1)
    with p.inside(glass):
        p.fill(poly([(12, 0), (22, 0), (8, 76), (-2, 76)]), "#e6f4f0", opacity=0.7)
        p.fill(poly([(27, 0), (30, 0), (16, 76), (13, 76)]), "#e6f4f0", opacity=0.6)


def sewing(p: InkPen) -> None:
    """64 x 52: a treadle machine, with a sleeve under the needle."""
    p.line("M 12,26 L 8,50 M 52,26 L 56,50 M 12,26 L 56,50 M 52,26 L 8,50", INK, 3.6)
    p.line("M 12,26 L 8,50 M 52,26 L 56,50 M 12,26 L 56,50 M 52,26 L 8,50", IRON, 1.7)
    p.line(oval(45, 38, 7.6), INK, 3.2)
    p.line(oval(45, 38, 7.6), IRON_LIT, 1.2)
    _top(p, 3, 23, 61, 28)
    p.fill("M 16,23 L 16,19 L 40,19 L 40,13 C 34,9 26,9 22,11 L 22,17 L 17,17 L 17,7 C 24,3 44,3 47,9 L 47,23 Z", "#38343c", 1.4)
    p.line("M 19,14 L 19,9 C 26,5.6 40,5.6 44,9.6", "#7d7885", 1.4)
    p.line("M 25,8.4 L 38,8.4", BRASS, 1.2)
    p.line(oval(50, 13, 4.6), INK, 3.0)
    p.line(oval(50, 13, 4.6), STEEL, 1.2)
    p.line("M 19,17 L 19,23", STEEL_LIT, 1.0)
    p.fill("M 4,22.6 C 8,18 14,20 24,20.6 L 24,23.6 L 12,24 C 10,30 7,33 3,33 Z", RED, 1.1)


# The metal shop, and the shop of the mason.

def pans(p: InkPen) -> None:
    """104 x 62: pans and ladles on hooks."""
    _bar(p, "M 2,5 L 102,5", IRON, 3.0, IRON_LIT, 1.1)
    for i, (x, r, c, lit) in enumerate(((14, 10, CLAY, CLAY_LIT), (38, 8, STEEL_SHADE, STEEL), (60, 11, CLAY, CLAY_LIT), (84, 9, "#4a474d", "#85828a"))):
        y = 28 + (i % 2) * 7
        p.line(f"M {x},6 L {x},{y - r}", INK, 3.8)
        p.line(f"M {x},6 L {x},{y - r}", IRON, 1.8)
        p.fill(oval(x, y, r), c, 1.3)
        p.fill(oval(x, y, r * .74), lit, opacity=0.5)
        p.line(f"M {x - r * .6},{y + 1} C {x - r * .6},{y - r * .4} {x - r * .2},{y - r * .7} {x + 1},{y - r * .7}", "#ffffff", 1.2, 0.6)
    for x in (26, 72, 97):
        p.line(f"M {x},6 L {x},34", INK, 2.8)
        p.line(f"M {x},6 L {x},34", STEEL, 1.3)
        p.fill(f"M {x - 4},34 L {x + 4},34 C {x + 4},41 {x - 4},41 {x - 4},34 Z", STEEL, 1.0)


def pipes(p: InkPen) -> None:
    """88 x 104: pipe and bar, on end in a rack."""
    rng = random.Random(3)
    for i in range(11):
        x, top = 9 + i * 7, 4 + rng.uniform(0, 30)
        c, lit = ((STEEL_SHADE, STEEL_LIT), (CLAY, CLAY_LIT), (IRON, IRON_LIT))[i % 3]
        p.fill(box(x - 2.4, top, x + 2.4, 100), c, 1.1)
        p.line(f"M {x - 1},{top + 3} L {x - 1},97", lit, 1.0)
        p.fill(oval(x, top, 2.4, 1.1), "#2a2427", 0.8)
    for y in (46, 84):
        _lit_box(p, 1, y, 87, y + 8, OAK_SHADE, OAK, 1, 1.3)
    _lit_box(p, 1, 97, 87, 103.4, OAK_SHADE, OAK, 1, 1.3)


def anvil(p: InkPen) -> None:
    """56 x 42: an anvil on its block, and a hammer on it."""
    p.fill("M 14,24 L 42,24 L 45,41.4 L 11,41.4 Z", OAK, 1.5)
    for x in (20, 28, 36):
        p.line(f"M {x},26 L {x + (x - 28) * .1},40", OAK_SHADE, 1.1)
    p.line("M 12.6,31 L 43.6,31", IRON, 2.2)
    p.fill("M 1,10 C 8,8 12,9 16,9 L 45,9 L 45,15 L 36,17 C 34,20 36,22 40,22 L 40,25 L 17,25 L 17,22 C 21,21 21,18 18,17 C 10,16 5,14 1,10 Z", "#4d5257", 1.5)
    p.line("M 5,10.6 C 10,10 13,11 17,11 L 43,11", STEEL, 1.4)
    p.line("M 30,7 L 52,4", INK, 3.6)
    p.line("M 30,7 L 52,4", OAK, 1.8)
    p.fill(poly([(27, 2.6), (33, 1.8), (34, 8.4), (28, 9.2)]), STEEL_SHADE, 1.2)


def wares(p: InkPen) -> None:
    """96 x 100: kettles, lamps and cans, all from one sheet of tin."""
    rows = [33, 63, 92]
    _shelves(p, 96, 100, rows, IRON, IRON_LIT)
    for i, x in enumerate((18, 47, 76)):
        c, lit = ((CLAY, CLAY_LIT), (STEEL_SHADE, STEEL_LIT), (BLUE, BLUE_LIT))[i]
        p.line(f"M {x - 6},21 C {x - 6},11 {x + 6},11 {x + 6},21", INK, 2.6)
        p.line(f"M {x - 6},21 C {x - 6},11 {x + 6},11 {x + 6},21", OAK, 1.2)
        p.line(f"M {x + 7},27 C {x + 11},26 {x + 11},22 {x + 13},21", INK, 3.6)
        p.line(f"M {x + 7},27 C {x + 11},26 {x + 11},22 {x + 13},21", c, 1.8)
        p.fill(f"M {x - 9},33 C {x - 10},24 {x - 6},20 {x},20 C {x + 6},20 {x + 10},24 {x + 9},33 Z", c, 1.1)
        p.line(f"M {x - 6},30 C {x - 6.4},26 {x - 4},23 {x - 1},22.6", lit, 1.4)
    for x in (16, 34, 62, 80):
        p.line(f"M {x - 4},44 C {x - 4},38 {x + 4},38 {x + 4},44", STEEL, 1.0)
        p.fill(box(x - 5, 60, x + 5, 63), BRASS_SHADE, 0.9)
        p.fill(box(x - 3.8, 47, x + 3.8, 60, 2), "#ffe2a0", 1.0)
        p.fill(poly([(x - 5, 47), (x - 3, 43), (x + 3, 43), (x + 5, 47)]), BRASS, 0.9)
        p.line(f"M {x},47 L {x},60", INK, 0.8)
    for x, h in ((14, 17), (31, 20), (50, 15), (67, 20), (83, 17)):
        p.fill(box(x - 6, 92 - h, x + 6, 92, 1), STEEL, 1.0)
        p.line(f"M {x - 6},{92 - h * .3} L {x + 6},{92 - h * .3} M {x - 6},{92 - h * .7} L {x + 6},{92 - h * .7}", STEEL_SHADE, 1.0)
        p.line(f"M {x - 3.8},90 L {x - 3.8},{94 - h}", STEEL_LIT, 1.4)


def capital_stone(p: InkPen) -> None:
    """54 x 44: the head of a column, with leaves, on its pallet."""
    p.fill(box(2, 37, 52, 40, 1), OAK, 1.0)
    for x in (4, 23, 43):
        p.fill(box(x, 39.6, x + 7, 43.4), OAK_SHADE, 0.9)
    p.fill("M 13,37 L 15,20 C 12,14 9,12 7,10 L 47,10 C 45,12 42,14 39,20 L 41,37 Z", STONE, 1.5)
    p.fill(box(3, 3, 51, 10, 1), STONE, 1.4)
    p.line("M 5.6,5 L 48,5", STONE_LIT, 1.3)
    for x in (18, 27, 36):
        p.fill(f"M {x},36 C {x - 7},30 {x - 5},20 {x},15 C {x + 5},20 {x + 7},30 {x},36 Z", STONE_LIT, 1.0)
        p.line(f"M {x},34 L {x},19 M {x},29 L {x - 3},26 M {x},29 L {x + 3},26", STONE_SHADE, 0.9)
    for d in (-1, 1):
        x = 27 + d * 18
        p.line(f"M {27 + d * 12},19 C {x},19 {x + d * 5},14 {x + d * 1},12 C {x - d * 3},11 {x - d * 3},15 {x},15.4", STONE_SHADE, 1.5)


def blocks(p: InkPen) -> None:
    """64 x 48: dressed blocks, one with a mark that is not in English."""
    for x0, y0, x1, y1, c in ((2, 25, 34, 47, STONE), (35, 25, 62, 47, "#a8937a"), (14, 3, 48, 24.4, STONE)):
        _lit_box(p, x0, y0, x1, y1, c, STONE_LIT, 1.5, 1.4)
        for i in range(5):
            x, y = x0 + 5 + (i * 37 % int(x1 - x0 - 10)), y0 + 6 + (i * 23 % int(y1 - y0 - 10))
            p.line(f"M {x},{y} L {x + 3},{y + 2}", STONE_SHADE, 1.0)
    p.line("M 25,18 L 31,9 L 37,18 M 27.6,14.4 L 34.4,14.4", STONE_SHADE, 1.8)


def stone_head(p: InkPen) -> None:
    """40 x 56: a lion for a gutter, half out of its block."""
    _lit_box(p, 4, 44, 36, 55.4, STONE, STONE_LIT, 1, 1.4)
    p.fill("M 20,2 C 30,2 37,9 37,20 C 37,32 31,43 20,44 C 9,43 3,32 3,20 C 3,9 10,2 20,2 Z", STONE_SHADE, 1.5)
    for i in range(11):
        a = math.pi * (0.92 + i * 0.116)
        x, y = 20 + 15 * math.cos(a), 21 + 16 * math.sin(a)
        p.line(f"M {20 + 9 * math.cos(a)},{20 + 10 * math.sin(a)} Q {x},{y - 3} {x},{y + 3}", STONE, 2.6)
    p.fill("M 20,8 C 27,8 30,14 29,22 C 28,31 25,37 20,38 C 15,37 12,31 11,22 C 10,14 13,8 20,8 Z", STONE, 1.2)
    p.line("M 13.6,19 C 15,16.6 17,17 18,19 M 22,19 C 23,17 25,16.6 26.4,19", INK, 1.5)
    p.fill(poly([(17, 24), (23, 24), (20, 27.4)]), STONE_SHADE, 0.9)
    p.fill("M 15,30 C 18,28.4 22,28.4 25,30 C 24,35 16,35 15,30 Z", "#3d322d", 1.0)
    p.line("M 14,15 C 15.6,11.6 18,10.6 20,10.6", STONE_LIT, 1.5)


def work_bench(p: InkPen) -> None:
    """112 x 44: a plain bench, with a vice, a mallet and chisels."""
    for x in (10, 96):
        _bar(p, f"M {x},43 L {x},14", OAK_SHADE, 6.0, OAK, 1.2)
    _lit_box(p, 8, 29, 100, 34, OAK_SHADE, OAK, 1, 1.2)
    _top(p, 1, 9, 111, 16)
    p.fill(box(88, 3, 105, 9.6, 1), "#4d5257", 1.2)
    p.line("M 92,0.9 L 92,20 M 86,18 L 98,18", STEEL_SHADE, 1.8)
    p.fill(box(22, 1.4, 35, 9, 1.6), OAK_LIT, 1.2)
    p.line("M 35,5.6 L 50,7", INK, 3.6)
    p.line("M 35,5.6 L 50,7", OAK, 1.9)
    for x in (58, 66, 74):
        p.line(f"M {x},7.4 L {x + 6},7.4", INK, 3.0)
        p.line(f"M {x},7.4 L {x + 3},7.4", RED, 1.6)
        p.line(f"M {x + 3},7.4 L {x + 6},7.4", STEEL_LIT, 1.4)


def pots(p: InkPen) -> None:
    """96 x 100: pots from the wheel: raw, fired and glazed."""
    rows = [32, 62, 92]
    _shelves(p, 96, 100, rows)
    glazes = ((CLAY, CLAY_LIT), (BLUE, BLUE_LIT), (SAGE, SAGE_LIT), ("#d6c4a3", LINEN), ("#8f3b45", "#cf6a6a"))
    for r, y in enumerate(rows):
        for i, x in enumerate((16, 37, 59, 80)):
            c, lit = glazes[(i * 2 + r * 3) % 5]
            shape = (i + r) % 3
            if shape == 0:
                path = f"M {x - 4},{y - 21} L {x + 4},{y - 21} C {x + 3},{y - 16} {x + 9},{y - 14} {x + 8},{y - 7} C {x + 7},{y - 2} {x + 5},{y} {x + 4},{y} L {x - 4},{y} C {x - 5},{y} {x - 7},{y - 2} {x - 8},{y - 7} C {x - 9},{y - 14} {x - 3},{y - 16} {x - 4},{y - 21} Z"
            elif shape == 1:
                path = f"M {x - 9},{y - 11} L {x + 9},{y - 11} C {x + 8},{y - 4} {x + 5},{y} {x + 3},{y} L {x - 3},{y} C {x - 5},{y} {x - 8},{y - 4} {x - 9},{y - 11} Z"
            else:
                path = f"M {x - 5},{y - 16} L {x + 5},{y - 16} L {x + 6.4},{y} L {x - 6.4},{y} Z"
            p.fill(path, c, 1.1)
            with p.inside(path):
                p.line(f"M {x - 4.4},{y} C {x - 6},{y - 6} {x - 5},{y - 12} {x - 2.6},{y - 20}", lit, 2.0, 0.9)
                p.line(f"M {x - 10},{y - 6} L {x + 10},{y - 6}", lit, 1.0, 0.7)


def wheel(p: InkPen) -> None:
    """50 x 46: a potter's wheel, with a bowl that is nearly a bowl."""
    for x in (6, 44):
        _bar(p, f"M {x},45 L {x + (25 - x) * .25},16", OAK_SHADE, 3.0, OAK, 1.1)
    _lit_box(p, 4, 18, 46, 22.6, OAK, OAK_LIT, 1, 1.2)
    p.line("M 25,20 L 25,40", INK, 3.4)
    p.line("M 25,20 L 25,40", STEEL_SHADE, 1.6)
    p.fill(oval(25, 40, 16, 3.6), STONE_SHADE, 1.3)
    p.line("M 11,39.4 C 16,37.4 24,37 32,37.6", STONE_LIT, 1.1)
    p.fill(oval(25, 16.6, 11, 2.6), STEEL, 1.1)
    p.fill("M 14,5 L 36,3.6 C 35,11 31,15.6 29,16 L 21,16 C 18,15.6 15,11 14,5 Z", CLAY, 1.3)
    p.line("M 17,7 C 18,11 20,13.6 22,14.4", CLAY_LIT, 1.6)


# The courtyard.

def laundry(p: InkPen, t: float) -> None:
    """176 x 74: the washing of four families on one line. It swings."""
    p.line("M 0,3 C 44,12 132,12 176,3", INK, 2.0)
    p.line("M 0,3 C 44,12 132,12 176,3", CREAM_SHADE, 1.0)

    def swung(n: int, points, sway: float, high: float) -> str:
        at = TL.hanging(t, n * 1.3, 0, 8, sway, high)
        return poly([at(x, y - 8) for x, y in points])

    def seam(n: int, points, sway: float, high: float) -> str:
        return swung(n, points, sway, high)[:-2]

    p.fill(swung(0, [(14, 6), (48, 9), (48, 26), (47.6, 42), (47, 58), (30, 57), (13, 56), (13.4, 40), (13.8, 22)], 3.4, 50), LINEN, 1.3)
    for x in (24, 37):
        p.line(seam(0, [(x, 9), (x - 1, 26), (x + 1, 40), (x, 55)], 3.4, 50), CREAM_SHADE, 1.2)
    p.fill(swung(1, [(58, 9), (70, 10), (82, 9.6), (90, 18), (85, 23), (81, 20), (81.4, 32), (82, 44), (59, 44), (59.6, 32), (60, 20), (56, 23), (51, 18)], 2.8, 36), BLUE, 1.3)
    p.line(seam(1, [(62, 13), (62, 28), (62, 41)], 2.8, 36), BLUE_LIT, 1.3)
    p.fill(swung(2, [(98, 10), (118, 9.6), (119, 28), (120, 48), (110, 48), (109, 36), (108, 24), (107, 36), (106, 48), (96, 48), (97, 28)], 3, 40), RED, 1.3)
    p.line(seam(2, [(100.4, 13), (99.4, 30), (98.6, 45)], 3, 40), RED_LIT, 1.3)
    for n, x in ((3, 127), (4, 137)):
        p.fill(swung(n, [(x, 9), (x + 7, 8.6), (x + 7, 22), (x + 9.6, 25), (x + 8.4, 28.2), (x + 5, 28), (x, 25), (x, 16)], 2, 20), STRAW, 1.0)
    p.fill(swung(5, [(149, 7), (168, 4.6), (168.6, 20), (169, 34), (149, 36), (149, 20)], 2.4, 28), SAGE_LIT, 1.3)
    for y in (14, 28):
        p.line(seam(5, [(149.4, y), (168.4, y - 2)], 2.4, 28), LINEN, 1.8)
    for x, y in ((16, 6), (46, 9), (60, 9.6), (80, 10), (100, 10), (116, 9.6), (130, 9), (140, 8.6), (151, 7), (166, 4.8)):
        p.fill(box(x - 1, y - 4, x + 1, y + 3), OAK_LIT, 0.7)


def wash_tub(p: InkPen) -> None:
    """52 x 40: a tub, a wash board and suds."""
    p.fill(poly([(27, 1), (43, 4), (38, 30), (22, 27)]), OAK, 1.2)
    p.fill(poly([(29, 6), (40, 8), (36.6, 24), (26, 22)]), STEEL, 0.9)
    for i in range(6):
        p.line(f"M {28.6 - i * .5},{9 + i * 2.6} L {39.4 - i * .5},{10.6 + i * 2.6}", STEEL_SHADE, 1.0)
    for x, y, r in ((12, 18, 4.6), (18, 16, 5), (25, 18, 4), (40, 18, 4)):
        p.fill(oval(x, y, r), "#eef6f5", 0.9)
    p.fill("M 2,19 L 50,19 L 46,39 L 6,39 Z", STEEL, 1.5)
    p.line("M 6,22 L 9,36", STEEL_LIT, 1.6)
    p.line("M 3,24 L 49,24 M 5,34 L 47,34", STEEL_SHADE, 1.4)


def hand_pump(p: InkPen) -> None:
    """36 x 66: the pump of the court, and its stone."""
    _lit_box(p, 4, 57, 32, 65.4, STONE, STONE_LIT, 1, 1.3)
    p.fill(box(12, 18, 22, 58), p.fall(IRON, IRON_SHADE, across=True), 1.4)
    p.line("M 14.6,22 L 14.6,54", IRON_LIT, 1.3)
    p.fill(box(9, 13, 25, 20, 2), IRON, 1.3)
    p.fill("M 12,13 C 12,6 22,6 22,13 Z", IRON, 1.3)
    p.line("M 21,26 C 28,26 32,28 32,34", INK, 6.4)
    p.line("M 21,26 C 28,26 32,28 32,34", IRON, 3.8)
    p.line("M 17,8 C 10,2 4,6 3,28", INK, 4.0)
    p.line("M 17,8 C 10,2 4,6 3,28", STEEL, 2.0)


# The inn.

def inn_cot(quilt: tuple):
    def draw(p: InkPen) -> None:
        """108 x 54: an iron cot from its side, its head at the left."""
        cloth_, lit, shade = quilt
        for x, top in ((5, 6), (103, 20)):
            _bar(p, f"M {x},53 L {x},{top}", IRON, 2.8, IRON_LIT, 1.1)
            p.fill(oval(x, top - 2, 3), BRASS, 1.1)
        _bar(p, "M 5,14 L 5,14 M 5,41 L 103,41", IRON, 2.8, IRON_LIT, 1.1)
        p.fill("M 8,40 L 8,29 C 30,26.6 80,26.6 100,29 L 100,40 Z", LINEN, 1.3)
        p.fill("M 9,29 C 8,20 13,17 22,17.6 C 32,18 35,22 34,29 Z", "#ffffff", 1.4)
        p.line("M 13,25 C 15,21.6 19,21 24,21.4", CREAM_SHADE, 1.3)
        cover = "M 38,28 C 56,24 82,24.4 101,27 L 102,45 C 82,43 60,46 40,44 Z"
        p.fill(cover, cloth_, 1.5)
        with p.inside(cover, 1.5):
            p.line("M 38,30 C 56,26 82,26 102,29", lit, 2.0, 0.9)
            for x in (54, 70, 86):
                p.line(f"M {x},24 C {x + 2},32 {x - 2},38 {x + 1},46", shade, 1.6, 0.7)
        p.fill("M 37,27.6 C 42,26.4 48,25.8 54,25.4 L 54,31 C 48,31 42,32 38,33 Z", LINEN, 1.0)
    return draw


def bucket(p: InkPen) -> None:
    """18 x 22: the bucket that comes with each cot."""
    p.line("M 3,9 C 3,-1 15,-1 15,9", INK, 2.4)
    p.line("M 3,9 C 3,-1 15,-1 15,9", STEEL, 1.1)
    p.fill("M 1.6,8 L 16.4,8 L 14,21.2 L 4,21.2 Z", STEEL, 1.3)
    p.fill(oval(9, 8, 7.4, 1.8), "#4d5a5e", 1.0)
    p.line("M 4.4,11 L 6,19", STEEL_LIT, 1.3)


def screen(p: InkPen) -> None:
    """44 x 88: a curtain between two cots, on its rail."""
    _bar(p, "M 2,3 L 42,3", STEEL_SHADE, 2.0, STEEL, 0.9)
    cloth_ = "M 6,5 L 38,5 C 40,30 38,60 41,85 C 34,88 28,83 22,86 C 16,88 10,83 4,86 C 6,60 5,30 6,5 Z"
    p.fill(cloth_, "#8fb0ae", 1.4)
    with p.inside(cloth_):
        for x, d in ((12, 0), (20, 1), (28, -1), (35, 1)):
            p.line(f"M {x},5 C {x + d * 2},32 {x - 2},58 {x + d},86", "#6c908f", 2.2)
            p.line(f"M {x + 3},5 C {x + 3 + d * 2},32 {x + 1},58 {x + 3 + d},86", "#c0d8d2", 1.2)
    for x in (9, 17, 26, 35):
        p.line(oval(x, 4, 1.6), BRASS, 1.0)


def linen_chest(p: InkPen) -> None:
    """80 x 64: a linen press. Its top is a step."""
    p.fill(box(4, 5, 76, 60), OAK_SHADE, 1.5)
    for x in (8, 42):
        _panel(p, x, 11, x + 30, 55, OAK_SHADE, OAK, OAK_DEEP)
    for x in (36, 44):
        p.fill(oval(x, 33, 2), BRASS, 0.9)
    for x in (6, 68):
        p.fill(box(x, 59, x + 6, 63.4), OAK_DEEP, 1.1)
    _top(p, 1, 1, 79, 7)


def towels(p: InkPen) -> None:
    """84 x 34: a rack of clean towels."""
    for x in (6, 78):
        _bar(p, f"M {x},33 L {x},14", OAK_SHADE, 2.6, OAK, 1.0)
    _top(p, 1, 12, 83, 16.6)
    _lit_box(p, 4, 24, 80, 27.4, OAK_SHADE, OAK, 1, 1.0)
    for x, c, lit in ((8, BLUE_LIT, "#b8d3dc"), (32, LINEN, "#ffffff"), (56, CLAY_LIT, "#f3c6a4")):
        for i in range(2):
            p.fill(box(x, 6.6 - i * 5, x + 20, 12 - i * 5, 2), c, 1.0)
            p.line(f"M {x + 2.6},{8.4 - i * 5} L {x + 17},{8.4 - i * 5}", lit, 1.2)


# The livery.

def stall(p: InkPen) -> None:
    """104 x 92: the front of a stall: a half door and its board."""
    for x in (3, 95):
        p.fill(box(x, 1, x + 7, 91.4), OAK, 1.4)
        p.line(f"M {x + 2},4 L {x + 2},88", OAK_LIT, 1.1)
    for i in range(5):
        y = 40 + i * 10.2
        p.fill(box(10, y, 95, y + 9), OAK if i % 2 else "#9c6638", 1.1)
        p.line(f"M 13,{y + 1.8} L 92,{y + 1.8}", OAK_LIT, 0.8, 0.8)
    _bar(p, "M 16,86 L 88,46", OAK_SHADE, 6.0, OAK, 1.2)
    p.fill(box(8, 36, 97, 41, 1), OAK, 1.3)
    p.fill(box(82, 56, 92, 62, 1), IRON, 1.0)
    p.fill(box(20, 44, 50, 55, 1), LINEN, 1.1)
    p.line("M 25,49.6 L 45,49.6", OAK_SHADE, 1.8)
    p.fill(box(8, 1, 97, 5.4, 1), OAK_SHADE, 1.2)


def collar_post(leather: str, lit: str, cloth: str):
    def draw(p: InkPen) -> None:
        """54 x 66: a collar and a bridle on a post behind the half door of a
        stall. The door hides its foot. No animal: a real one stands there."""
        p.fill(box(24, 4, 31, 65, 1.4), OAK, 1.4)
        p.line("M 26,8 L 26,63", OAK_LIT, 1.2)
        _bar(p, "M 14,12 L 44,8", OAK_SHADE, 3.4, OAK, 1.1)
        # The collar: thick leather, its cloth lining and two brass hames.
        ring = "M 20,16 C 8,24 5,42 13,52 C 18,57 25,57 29,52 C 37,42 33,24 22,16 Z"
        p.line(ring, INK, 11.6)
        p.line(ring, leather, 8.8)
        p.line("M 17,21 C 9,29 8,42 14,50", lit, 1.8)
        p.line("M 21,22 C 14,28 11,41 17,48 C 20,51 23,51 25,48 C 31,40 28,28 21,22 Z", INK, 2.6)
        p.line("M 21,22 C 14,28 11,41 17,48 C 20,51 23,51 25,48 C 31,40 28,28 21,22 Z", cloth, 1.4)
        for x in (13, 29):
            p.fill(oval(x, 17, 2.2), BRASS, 1.0)
        # The bridle on the other end of the arm.
        for path in ("M 41,9 C 36,22 37,34 42,44 C 47,34 48,22 43,9", "M 38,26 L 46,26", "M 42,44 C 40,52 46,58 50,63"):
            p.line(path, INK, 3.6)
            p.line(path, leather, 1.9)
        p.line(oval(42, 45, 3), BRASS, 1.4)
        p.fill(oval(38.4, 26, 1.5), BRASS, .7)
    return draw


def bale(p: InkPen) -> None:
    """48 x 32: a bale of hay. Its top is a step."""
    body = box(1, 1, 47, 31.2, 3)
    p.fill(body, STRAW, 1.5)
    rng = random.Random(2)
    with p.inside(body, 1.5):
        p.fill(box(0, 0, 48, 6), STRAW_LIT)
        p.fill(box(0, 25, 48, 32), STRAW_SHADE, opacity=0.7)
        for _ in range(34):
            x, y = rng.uniform(1, 44), rng.uniform(5, 29)
            p.line(f"M {x},{y} L {x + rng.uniform(3, 8)},{y + rng.uniform(-2, 2)}", rng.choice((STRAW_LIT, STRAW_SHADE)), 0.9, 0.9)
    for x in (13, 34):
        p.line(f"M {x},1.6 L {x},31", OAK_SHADE, 1.8)


def loose_hay(p: InkPen) -> None:
    """72 x 14: hay on the floor."""
    p.fill("M 1,13.4 C 8,8 14,9 20,6 C 28,1 40,3 46,6 C 54,7 62,8 71,13.4 Z", STRAW, 1.2)
    rng = random.Random(8)
    for _ in range(22):
        x = rng.uniform(6, 64)
        y = 12 - (1 - abs(x - 35) / 36) * rng.uniform(1, 8)
        p.line(f"M {x},{y} L {x + rng.uniform(-6, 6)},{y + rng.uniform(-3, 2)}", rng.choice((STRAW_LIT, STRAW_SHADE)), 1.0)


def harness(p: InkPen) -> None:
    """60 x 66: a collar, a halter and reins on their pegs."""
    _lit_box(p, 1, 3, 59, 9, OAK, OAK_LIT, 1, 1.2)
    for x in (13, 32, 49):
        p.fill(oval(x, 6, 2.6), OAK_SHADE, 1.0)
    p.line(oval(14, 27, 9, 17), INK, 8.0)
    p.line(oval(14, 27, 9, 17), "#6d3f2a", 5.4)
    p.line("M 6.6,20 C 7.6,14 10,11 13,10.4", "#a8694a", 1.6)
    for path in ("M 32,7 C 27,24 29,40 34,52 C 38,40 37,22 32,7", "M 49,7 C 44,22 46,50 50,63 C 55,48 54,22 49,7"):
        p.line(path, INK, 3.4)
        p.line(path, "#8a5236", 1.8)
    p.line(oval(34, 54, 3), BRASS, 1.5)
    p.fill(box(45, 28, 54, 31), BRASS, 0.8)


def saddle(p: InkPen) -> None:
    """52 x 44: a pack saddle on its stand."""
    p.line("M 16,43 L 20,22 M 36,43 L 32,22 M 14,34 L 38,34", INK, 4.4)
    p.line("M 16,43 L 20,22 M 36,43 L 32,22 M 14,34 L 38,34", OAK, 2.2)
    p.fill("M 4,30 C 4,18 14,14 26,14 C 38,14 48,18 48,30 C 40,34 38,26 26,26 C 14,26 12,34 4,30 Z", BLUE, 1.3)
    p.line("M 6,28 C 9,20 16,18 24,17.6", BLUE_LIT, 1.4)
    p.fill("M 10,18 C 8,8 10,3 14,3 C 17,8 22,11 28,11 C 35,11 38,7 42,6 C 44,10 43,15 41,19 C 32,23 18,23 10,18 Z", "#7a4630", 1.4)
    p.line("M 12.6,8 C 15,13 22,15 30,14", "#b87a55", 1.5)


def trough(p: InkPen) -> None:
    """84 x 28: a water trough."""
    p.fill(oval(42, 7, 38, 3.6), "#7fb0b4", 1.0)
    p.fill("M 1,6 L 83,6 L 78,24 L 6,24 Z", OAK_SHADE, 1.5)
    p.line("M 5,9.4 L 79,9.4", OAK, 1.6)
    p.line("M 6,16 L 78,16", OAK_DEEP, 1.0)
    p.fill(box(2, 4, 82, 7.4, 1), OAK, 1.2)
    for x in (12, 64):
        p.fill(box(x, 23, x + 8, 27.4), OAK_DEEP, 1.1)


def lantern(p: InkPen, t: float) -> None:
    """20 x 40: a lantern on a hook."""
    p.glow(10, 28, 10, GLOW, 0.8)
    p.line("M 10,0 L 10,12", INK, 1.6)
    p.line("M 5,18 C 5,10 15,10 15,18", STEEL_SHADE, 1.3)
    p.fill(box(5.4, 20, 14.6, 34, 2), "#ffe2a0", 1.1)
    p.toon(lambda pen: TL.fire(pen, t, [(10, 33.2, 8.4, 2.2, .4)], look=TL.LAMP_FIRE, ink=.45))
    p.fill(poly([(4, 20), (7, 16), (13, 16), (16, 20)]), IRON, 1.1)
    p.fill(box(3.6, 33.4, 16.4, 37, 1), IRON, 1.1)
    p.line("M 10,20 L 10,34", IRON_DEEP, 0.9)


def tack_box(p: InkPen) -> None:
    """48 x 64: two boxes of tack. The top is a step."""
    for y in (1, 33):
        p.fill(box(1, y, 47, y + 30.4, 1), OAK, 1.5)
        for d in (10, 20):
            p.line(f"M 2,{y + d} L 46,{y + d}", OAK_DEEP, 1.0)
        for x in (2, 40):
            p.fill(box(x, y + .6, x + 6, y + 30), OAK_SHADE, 1.0)
        p.line(f"M 4,{y + 2} L 44,{y + 2}", OAK_LIT, 1.2)
    p.fill(box(17, 44, 31, 53), LINEN, 0.9)
    p.line("M 20,48.4 L 28,48.4", OAK_SHADE, 1.4)


BED = (("approach", (54, 54)), ("pillow", (21, 24)), ("foot", (95, 28)))


def _bays(name: str, skin: str, w: float, h: float) -> dict:
    return {f"western_{name}_wall": ("Wall", w, h, wall(skin, w, h), 2.0),
            f"western_{name}_window_wall": ("Wall with a Window", w, h, wall(skin, w, h, True), 2.0)}


TARGETS = ink_targets({
    **_bays("public", "public", BAY, HALL),
    **_bays("paper", "paper", BAY, HALL),
    **_bays("clay", "clay", BAY, HALL),
    **_bays("inn", "inn", 208, 480),
    "western_barn_wall": ("Barn Wall", 136, 480, barn_wall, 2.0),
    "western_gallery": ("Gallery", 176, 30, gallery),
    "western_rail": ("Rail", 88, 34, rail),
    "western_post": ("Post", 14, 120, post),
    "western_stair": ("Stair", STAIR_RUN, STAIR_RISE + STAIR_RAIL, stair),
    "western_flat_door_blue": ("Flat", 64, 104, flat_door(BLUE, BLUE_LIT, BLUE_SHADE)),
    "western_flat_door_red": ("Flat", 64, 104, flat_door(RED, RED_LIT, RED_SHADE)),
    "western_flat_door_green": ("Flat", 64, 104, flat_door(SAGE, SAGE_LIT, SAGE_SHADE)),
    "western_bench": ("Bench", 96, 36, bench, 3.0, (("seat", (28, 17)), ("seat_2", (68, 17)),)),
    "western_letter_boxes": ("Letter Boxes", 88, 60, letter_boxes),
    "western_desk": ("Desk", 128, 44, desk),
    "western_desk_things": ("Lamp, Book and Bell", 52, 26, desk_things, 4.0),
    "western_keys": ("Keys", 72, 54, keys),
    "western_tall_clock": ("Clock", 28, 92, tall_clock, 3.0, (), (16, 110), (0, 9, 84, 267)),
    "western_notices": ("Notices", 72, 50, notices),
    "western_palm": ("Palm", 44, 84, palm),
    "western_umbrellas": ("Umbrellas", 24, 46, umbrellas, 4.0),
    "western_pram": ("Pram", 54, 44, pram),
    "western_bicycle": ("Bicycle", 70, 44, bicycle),
    "western_sconce": ("Gas Lamp", 24, 34, sconce, 4.0),
    "western_board": ("Board", 240, 32, board),
    "western_counter": ("Counter", 144, 44, counter),
    "western_scales": ("Scales", 32, 32, scales, 4.0),
    "western_tins": ("Tins", 96, 100, tins),
    "western_crate_apples": ("Apples", 48, 32, fruit("#b8433a", "#f0927a", True)),
    "western_crate_roots": ("Potatoes", 48, 32, fruit("#b48a55", "#dfbf88", False)),
    "western_crate_oranges": ("Oranges", 48, 32, fruit("#e08a35", "#ffd08a", False)),
    "western_barrel": ("Barrel", 34, 44, barrel),
    "western_hams": ("Hams", 88, 52, hams),
    "western_sacks": ("Sacks", 62, 36, sacks),
    "western_jars": ("Sweets", 66, 22, jars, 4.0),
    "western_papers": ("Newspapers", 44, 60, papers),
    "western_garments": ("Clothes", 96, 76, garments),
    "western_dress_form": ("Dress", 32, 70, dress_form),
    "western_cloth": ("Cloth", 92, 96, cloth),
    "western_looking_glass": ("Looking Glass", 36, 84, looking_glass),
    "western_sewing": ("Sewing Machine", 64, 52, sewing),
    "western_pans": ("Pans", 104, 62, pans),
    "western_pipes": ("Pipes", 88, 104, pipes),
    "western_anvil": ("Anvil", 56, 42, anvil),
    "western_wares": ("Tin Wares", 96, 100, wares),
    "western_capital_stone": ("Carved Stone", 54, 44, capital_stone),
    "western_blocks": ("Dressed Stone", 64, 48, blocks),
    "western_stone_head": ("Stone Lion", 40, 56, stone_head),
    "western_work_bench": ("Work Bench", 112, 44, work_bench),
    "western_pots": ("Pots", 96, 100, pots),
    "western_wheel": ("Potter's Wheel", 50, 46, wheel),
    "western_laundry": ("Laundry", 176, 74, laundry, 3.0, (), (14, 110), (0, 1, 528, 175)),
    "western_wash_tub": ("Wash Tub", 52, 40, wash_tub),
    "western_hand_pump": ("Pump", 36, 66, hand_pump),
    "western_cot_blue": ("Cot", 108, 54, inn_cot((BLUE, BLUE_LIT, BLUE_SHADE)), 3.0, BED),
    "western_cot_green": ("Cot", 108, 54, inn_cot((SAGE, SAGE_LIT, SAGE_SHADE)), 3.0, BED),
    "western_cot_clay": ("Cot", 108, 54, inn_cot((CLAY, CLAY_LIT, CLAY_SHADE)), 3.0, BED),
    "western_bucket": ("Bucket", 18, 22, bucket, 4.0),
    "western_screen": ("Curtain", 44, 88, screen),
    "western_linen_chest": ("Linen Press", 80, 64, linen_chest),
    "western_towels": ("Towels", 84, 34, towels),
    "western_stall": ("Stall", 104, 92, stall),
    "western_mule_brown": ("Collar on its Post", 54, 66, collar_post("#7a4630", "#b87a55", RED), 3.0, (), (1, 1000), (6, 1, 155, 197)),
    "western_mule_grey": ("Collar on its Post", 54, 66, collar_post("#4c494f", "#8d8a8c", BLUE), 3.0, (), (1, 1000), (6, 1, 155, 197)),
    "western_bale": ("Hay Bale", 48, 32, bale),
    "western_hay": ("Hay", 72, 14, loose_hay),
    "western_harness": ("Harness", 60, 66, harness),
    "western_saddle": ("Pack Saddle", 52, 44, saddle),
    "western_trough": ("Trough", 84, 28, trough),
    "western_lantern": ("Lantern", 20, 40, lantern, 4.0, (), (10, 90), (6, 0, 68, 151)),
    "western_tack_box": ("Tack Boxes", 48, 64, tack_box),
})

__all__ = ["TARGETS"]
