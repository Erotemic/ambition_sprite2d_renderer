"""The Wet Whistle in Dry Dock, in pieces: the wall, the bar and its back bar,
the gallery's rail and posts, the stage's curtains and boards, the lamps, the
tables and what hangs on the walls.

The room places each piece at its own box (`wet_whistle` in
``generators/frontier/make_specs.py``), so a piece can move, repeat or go to
another room. The wall is a bay that repeats. It is quiet and has no contour,
and the furniture has one, so the people and the furniture stand off the wall.
"""

from __future__ import annotations

import math
import random

from . import _toon_loops as TL
from ._ink_svg import INK, InkPen, arch, box, ink_targets, oval, poly

# Walnut, brass, plaster red, velvet, and the coolant's blue.
WALNUT, WALNUT_LIT, WALNUT_SHADE, WALNUT_DEEP = "#6e4334", "#96604a", "#523026", "#38201d"
OAK, OAK_LIT, OAK_SHADE = "#a9713f", "#d29a5b", "#7d4f2c"
BRASS, BRASS_LIT, BRASS_SHADE = "#d9a441", "#f8e09a", "#94652a"
VELVET, VELVET_LIT, VELVET_SHADE, VELVET_DEEP = "#a32a35", "#cf4a4c", "#74202e", "#4d1624"
WALL, WALL_MARK, WALL_LIT = "#5c3036", "#653539", "#70403f"
CREAM, CREAM_SHADE = "#f1e2bf", "#cbb285"
COOLANT, GLOW = "#6fe3da", "#ffd58a"


def _panel(p: InkPen, x0, y0, x1, y1, face, lit, shade, bevel=2.4) -> None:
    """A raised panel in a frame, lit from the upper left."""
    p.fill(box(x0, y0, x1, y1), shade)
    p.fill(poly([(x0, y1), (x0 + bevel, y1 - bevel), (x1 - bevel, y1 - bevel), (x1 - bevel, y0 + bevel), (x1, y0), (x1, y1)]), lit)
    p.fill(box(x0 + bevel, y0 + bevel, x1 - bevel, y1 - bevel), face)


def _damask(p: InkPen, x, y, s, color) -> None:
    """One figure of the wallpaper: a thistle between two leaves."""
    p.fill(f"M {x},{y - 13 * s} C {x + 6 * s},{y - 6 * s} {x + 5 * s},{y} {x},{y + 3 * s} C {x - 5 * s},{y} {x - 6 * s},{y - 6 * s} {x},{y - 13 * s} Z", color)
    for d in (-1, 1):
        p.fill(f"M {x},{y + 4 * s} C {x + d * 9 * s},{y + 3 * s} {x + d * 13 * s},{y - 3 * s} {x + d * 11 * s},{y - 9 * s} "
               f"C {x + d * 17 * s},{y - 1 * s} {x + d * 12 * s},{y + 9 * s} {x},{y + 11 * s} Z", color)
        p.fill(f"M {x},{y + 11 * s} C {x + d * 5 * s},{y + 11 * s} {x + d * 7 * s},{y + 15 * s} {x + d * 5 * s},{y + 18 * s} C {x + d * 3 * s},{y + 15 * s} {x},{y + 15 * s} {x},{y + 11 * s} Z", color)
    p.fill(oval(x, y + 20 * s, 1.6 * s), color)


def wall_bay(p: InkPen) -> None:
    """192 x 480: the cornice, the paper, the rail and the boards. It repeats
    from left to right."""
    w, h, dado = 192, 480, 366
    p.fill(box(0, 0, w, h), p.fall("#472630", WALL, middle="#5f333a"))
    for row in range(8):
        y = 46 + row * 40
        for col in range(5):
            _damask(p, col * 48 + (24 if row % 2 else 0), y, 0.95, WALL_MARK if y < 300 else WALL_LIT)
    # The cornice: three steps and a row of teeth.
    for y0, y1, c in ((0, 9, WALNUT_DEEP), (9, 15, WALNUT_SHADE), (15, 18, WALNUT), (26, 29, WALNUT_SHADE)):
        p.fill(box(0, y0, w, y1), c)
    p.fill(box(0, 18, w, 26), WALNUT_DEEP)
    for x in range(0, w, 12):
        p.fill(box(x + 2, 18, x + 9, 25), WALNUT_SHADE)
    p.fill(box(0, 15, w, 16), WALNUT_LIT, opacity=0.55)
    # The boards under the rail: two raised panels in a bay.
    p.fill(box(0, dado, w, h), WALNUT_SHADE)
    p.fill(box(0, dado - 3, w, dado + 6), WALNUT)
    p.fill(box(0, dado - 3, w, dado - 1.4), WALNUT_LIT, opacity=0.8)
    p.fill(box(0, dado + 6, w, dado + 9), WALNUT_DEEP, opacity=0.8)
    for x in (0, 96):
        _panel(p, x + 10, dado + 18, x + 86, h - 24, "#5d382c", "#6f4636", WALNUT_DEEP, 3)
        _panel(p, x + 20, dado + 28, x + 76, h - 34, "#54322a", WALNUT_DEEP, "#70483a", 2)
    p.fill(box(0, h - 14, w, h), WALNUT_DEEP)
    p.fill(box(0, h - 14, w, h - 12), WALNUT)


#: The glass of a window: 60 x 96 in its frame, 8 from the frame's left and top.
def _light(x: float, y: float) -> str:
    return arch(x, x + 60, y + 28, y + 96, 28)


def wall_window_bay(p: InkPen) -> None:
    """The bay with a window's opening in its middle. The land behind the room
    shows in it."""
    wall_bay(p)
    p.opening(_light(66, 172))


def pilaster(p: InkPen) -> None:
    """26 x 480: a flat column that covers a joint of the wall."""
    p.fill(box(3, 0, 23, 480), p.fall(WALNUT, WALNUT_SHADE, across=True), 1.0)
    for x in (8, 13, 18):
        p.line(f"M {x},56 L {x},350", WALNUT_DEEP, 1.6)
        p.line(f"M {x + 1.2},56 L {x + 1.2},350", WALNUT_LIT, 0.6, 0.7)
    for y0, y1 in ((0, 14), (30, 38), (360, 372), (462, 480)):
        p.fill(box(0.8, y0 + .8, 25.2, y1, 1.5), WALNUT, 1.0)
        p.line(f"M 3,{y0 + 3} L 23,{y0 + 3}", WALNUT_LIT, 1.0)
    p.fill(oval(13, 22, 5.5), BRASS_SHADE, 0.9)
    p.fill(oval(12.4, 21.2, 3.2), BRASS)
    _panel(p, 6, 386, 20, 452, WALNUT_SHADE, WALNUT_LIT, WALNUT_DEEP, 2)


def _bottle(p: InkPen, x, floor, h, w, color, lit, label, shape) -> None:
    """A bottle on a shelf: ``shape`` 0 has a long neck, 1 square shoulders,
    2 is a round flask."""
    neck, top = w * .2, floor - h
    if shape == 2:
        r = w * .62
        body = (f"M {x - neck},{top} L {x + neck},{top} L {x + neck},{floor - 2 * r + 2} A {r},{r} 0 1 1 {x - neck},{floor - 2 * r + 2} Z")
    else:
        shoulder = floor - h * (.52 if shape == 0 else .68)
        bend = h * (.18 if shape == 0 else .05)
        body = (f"M {x - neck},{top} L {x + neck},{top} L {x + neck},{shoulder - bend} C {x + neck},{shoulder - bend * .3} {x + w / 2},{shoulder - bend * .4} {x + w / 2},{shoulder} "
                f"L {x + w / 2},{floor} L {x - w / 2},{floor} L {x - w / 2},{shoulder} C {x - w / 2},{shoulder - bend * .4} {x - neck},{shoulder - bend * .3} {x - neck},{shoulder - bend} Z")
    p.fill(body, color)
    with p.inside(body, 1.0):
        p.fill(box(x - w / 2, top, x - w * .2, floor), lit, opacity=0.75)
        if label:
            p.fill(box(x - w, floor - h * .36, x + w, floor - h * .13), label)
            p.line(f"M {x - w * .2},{floor - h * .24} L {x + w * .25},{floor - h * .24}", WALNUT, 0.7)
    p.fill(box(x - neck - .5, top - 2.2, x + neck + .5, top + 1), OAK_SHADE, 0.7)


GLASS = (("#3f7a4b", "#6fb072"), ("#8c4a22", "#c67c3c"), ("#b9c7bd", "#edf3e6"), ("#7c2636", "#b94c56"), ("#2f6f86", "#62a9b8"))


def back_bar(p: InkPen) -> None:
    """232 x 262: a mirror between carved columns, a clock over it, and three
    shelves at each side. The mirror and the bottles are pieces of their own. The bar hides its foot."""
    w, h = 232, 262
    body = f"M 6,{h} L 6,52 L 48,52 L 48,40 C 70,40 76,14 116,12 C 156,14 162,40 184,40 L 184,52 L 226,52 L 226,{h} Z"
    p.fill(body, p.fall(WALNUT, WALNUT_SHADE), 1.8)
    with p.inside(body, 1.8):
        p.fill(box(0, 52, w, 58), WALNUT_LIT)
        p.fill(box(0, 58, w, 61), WALNUT_DEEP)
        for x in (12, 62, 170, 220):
            p.line(f"M {x},64 L {x},{h}", WALNUT_DEEP, 0.8, 0.7)
    # The scroll of the top, and a clock that has stopped at noon.
    for d in (-1, 1):
        p.line(f"M {116 + d * 24},38 C {116 + d * 40},24 {116 + d * 56},34 {116 + d * 52},43 C {116 + d * 48},49 {116 + d * 40},45 {116 + d * 44},39", WALNUT_LIT, 2.2)
    p.fill(oval(116, 31, 15), BRASS, 1.5)
    p.fill(oval(116, 31, 11.6), CREAM, 1.0)
    for i in range(12):
        a = i * math.tau / 12
        p.line(f"M {116 + 9 * math.sin(a)},{31 - 9 * math.cos(a)} L {116 + 10.2 * math.sin(a)},{31 - 10.2 * math.cos(a)}", INK, 0.9)
    p.line("M 116,31 L 116,23 M 116,31 L 117.2,25.6", INK, 1.5)
    p.line("M 105,25 C 108,20 113,17 118,17", BRASS_LIT, 1.2)
    # The gilt frame of the mirror, and the boards behind the glass.
    p.fill(arch(63, 169, 92, 203, 31), BRASS, 1.6)
    p.line("M 66,196 L 66,92 C 66,78 90,65 116,65", BRASS_LIT, 1.4)
    p.fill(arch(70, 162, 92, 196, 24), WALNUT_DEEP, 1.2)
    for x in (88, 107, 126, 145):
        p.line(f"M {x},74 L {x},195", WALNUT_SHADE, 1.0)
    # The columns.
    for x in (61, 171):
        p.fill(box(x - 6, 76, x + 6, 204), p.fall(WALNUT_LIT, WALNUT_SHADE, across=True), 1.3)
        for d in (-2.5, 1.2):
            p.line(f"M {x + d},84 L {x + d},196", WALNUT_DEEP, 1.0)
        for y in (72, 200):
            p.fill(box(x - 8, y, x + 8, y + 7, 1.5), BRASS, 1.2)
            p.line(f"M {x - 5},{y + 2.4} L {x + 5},{y + 2.4}", BRASS_LIT, 1.0)
    # The shelves at the sides, dark behind.
    for x0, x1 in ((13, 53), (179, 219)):
        bay = arch(x0, x1, 82, 204, 12)
        p.fill(bay, WALNUT_DEEP, 1.4)
        with p.inside(bay, 1.4):
            p.glow((x0 + x1) / 2, 204, 34, COOLANT if x0 > 100 else GLOW, 0.28, 70)
        for shelf in (122, 162, 202):
            p.fill(box(x0 - 1, shelf - 1, x1 + 1, shelf + 3), OAK, 1.0)
            p.line(f"M {x0 + 1},{shelf} L {x1 - 1},{shelf}", OAK_LIT, 0.9)
    # The shelf over the foot, with clean glasses.
    p.fill(box(3, 207, w - 3, 215, 1.5), OAK, 1.6)
    p.line(f"M 6,209.4 L {w - 6},209.4", OAK_LIT, 1.4)
    for i in range(5):
        x = 74 + i * 8.6
        p.fill(poly([(x - 3, 196), (x + 3, 196), (x + 2.3, 206.6), (x - 2.3, 206.6)]), "#dfe9e4", 0.8, 0.85)
        p.line(f"M {x - 1.3},198 L {x - 1},205", "#ffffff", 0.9)
    _panel(p, 18, 224, 74, 256, WALNUT_SHADE, WALNUT_LIT, WALNUT_DEEP)
    _panel(p, 88, 224, 144, 256, WALNUT_SHADE, WALNUT_LIT, WALNUT_DEEP)
    _panel(p, 158, 224, 214, 256, WALNUT_SHADE, WALNUT_LIT, WALNUT_DEEP)


def till(p: InkPen) -> None:
    """32 x 32: the till, which says what you owe."""
    body = "M 2,31 L 2,17 C 2,11 8,7 16,7 C 24,7 30,11 30,17 L 30,31 Z"
    p.fill(body, BRASS, 1.4)
    with p.inside(body, 1.4):
        p.fill(box(0, 24, 32, 32), BRASS_SHADE)
        p.line("M 5,17 C 6,11 12,9.6 17,9.6", BRASS_LIT, 1.4)
    p.fill(box(9, 1, 23, 8, 1), CREAM, 1.0)
    p.line("M 12,4.6 L 20,4.6", VELVET, 1.4)
    for i in range(4):
        p.fill(oval(8 + i * 5.4, 19, 1.7), CREAM, 0.6)


def mirror(p: InkPen) -> None:
    """92 x 128: the glass of the back bar."""
    glass = arch(0.6, 91.4, 24, 127.4, 23.4)
    p.fill(glass, p.fall("#8fa5a2", "#4c3b42", middle="#7d7a78"), 1.2)
    with p.inside(glass, 1.2):
        p.glow(46, 128, 60, "#d98a4a", 0.4, 40)
        for x, wide in ((4, 15), (28, 6), (64, 22)):
            p.fill(poly([(x + 44, -8), (x + 44 + wide, -8), (x - 26 + wide, 132), (x - 26, 132)]), "#ffffff", opacity=0.15)


def bottles(seed: int, coolant: bool = False):
    """40 x 34: what stands on one shelf of the back bar."""
    def draw(p: InkPen) -> None:
        rng, x = random.Random(seed), 5.6
        while x < 36:
            wide = rng.uniform(7.0, 9.4)
            if coolant:
                color, lit, label, shape = "#2fb3ae", "#a6fff2", "", 1
            else:
                (color, lit), label = rng.choice(GLASS), rng.choice((CREAM, CREAM, "", "#c8843a"))
                shape = rng.choice((0, 0, 1, 1, 2))
            _bottle(p, x, 33.2, rng.uniform(23, 30), wide, color, lit, label, shape)
            x += wide + 1.8
    return draw


def bar_counter(p: InkPen) -> None:
    """216 x 48: a long top, carved brackets, panels and a brass foot rail."""
    w, h = 216, 48
    body = box(6, 10, w - 6, h - 1)
    p.fill(body, WALNUT, 1.8)
    with p.inside(body, 1.8):
        p.fill(box(0, 10, w, 15), WALNUT_DEEP)
        p.fill(box(0, 40, w, h), WALNUT_SHADE)
    for i in range(4):
        x = 16 + i * 48
        _panel(p, x, 17, x + 38, 37, WALNUT_SHADE, WALNUT_LIT, WALNUT_DEEP, 3)
        mid = x + 19
        p.fill(poly([(mid, 20.6), (mid + 9, 27), (mid, 33.4), (mid - 9, 27)]), WALNUT, 1.0)
        p.line(f"M {mid},21.6 L {mid - 8},27", WALNUT_LIT, 1.0)
        p.fill(oval(mid, 27, 2), BRASS, 0.8)
    for i in range(5):
        x = 11 + i * 48.5
        bracket = f"M {x - 4},14 L {x + 4},14 C {x + 5},20 {x + 2.6},22 {x + 2.6},26 L {x + 2.6},41 L {x - 2.6},41 L {x - 2.6},26 C {x - 2.6},22 {x - 5},20 {x - 4},14 Z"
        p.fill(bracket, WALNUT_LIT, 1.2)
        p.line(f"M {x},27 L {x},39", WALNUT, 1.6)
        p.line(f"M {x - 1.4},16 C {x + 2.4},17 {x + 1.4},21 {x - 1.2},20.6", WALNUT_DEEP, 1.0)
    top = box(1, 1, w - 1, 11, 3)
    p.fill(top, OAK, 1.8)
    with p.inside(top, 1.8):
        p.fill(box(0, 0, w, 4.4), OAK_LIT)
        p.fill(box(0, 8.6, w, 12), OAK_SHADE)
        for x in (24, 70, 128, 176):
            p.line(f"M {x},6.6 C {x + 9},5.6 {x + 18},7.4 {x + 28},6.4", OAK_SHADE, 0.8)
    p.line(f"M 6,41 L {w - 6},41", INK, 4.6)
    p.line(f"M 6,41 L {w - 6},41", BRASS, 2.8)
    p.line(f"M 8,40.2 L {w - 8},40.2", BRASS_LIT, 0.9)
    for x in (30, 108, 186):
        p.fill(box(x - 2.4, 38.6, x + 2.4, 47.4, 1), BRASS_SHADE, 1.0)


def beer_tap(p: InkPen) -> None:
    """28 x 30: the tap on its tray."""
    p.fill(box(1, 26, 27, 29.4, 1), WALNUT, 1.0)
    p.fill(box(12, 8, 18, 27, 2), BRASS, 1.2)
    p.fill("M 14,12 L 3,12 L 3,18 L 6,18 L 6,15 L 14,15 Z", BRASS, 1.1)
    p.fill("M 13,8 L 13,2 C 13,0.8 17,0.8 17,2 L 17,8 Z", VELVET, 1.1)
    p.line("M 13.8,11 L 13.8,25", BRASS_LIT, 1.0)


def mug(p: InkPen) -> None:
    """16 x 21: a mug of beer."""
    p.line("M 10,9 C 15,8 15,16 10,15", INK, 2.6)
    p.line("M 10,9 C 15,8 15,16 10,15", "#cfd9d6", 1.1)
    p.fill(box(2, 5, 10, 20.4, 1), "#c9822f", 1.1)
    p.fill(box(3.2, 7, 4.8, 18), "#efbf62")
    p.fill("M 1,6 C 0.6,2 4,1 5,2.6 C 7,0.6 11,1.6 10.8,6 Z", "#fbf6e6", 0.9)


def egg_jar(p: InkPen) -> None:
    """20 x 27: pickled eggs. Nobody has asked whose."""
    jar = box(2, 4.6, 18, 26.4, 3)
    p.fill(jar, "#a9c7bd", 1.2, 0.95)
    with p.inside(jar, 1.2):
        for x, y in ((6, 22.4), (13, 23.4), (9, 16.4), (15, 16.4), (6, 11)):
            p.fill(oval(x, y, 3.8, 3.1), CREAM, 0.7)
        p.fill(box(3.4, 4, 5, 27), "#ffffff", opacity=0.6)
    p.fill(box(1, 1, 19, 5.4, 1), OAK_SHADE, 1.0)


def window(p: InkPen) -> None:
    """76 x 116: the frame and the bars of a tall window. The glass is a piece
    of its own, and the view is the room's backdrop."""
    p.ring(arch(1, 75, 35, 108, 34), _light(8, 8), WALNUT, 1.7)
    p.line("M 4.4,104 L 4.4,35 C 4.4,15 19,4.4 38,4.4", WALNUT_LIT, 1.4)
    for path in ("M 38,8 L 38,104", "M 8,40 L 68,40", "M 8,72 L 68,72"):
        p.line(path, INK, 4.0)
        p.line(path, WALNUT, 2.4)
    p.fill(box(0.9, 104, 75.1, 114, 1.5), WALNUT, 1.7)
    p.line("M 4,106.6 L 72,106.6", WALNUT_LIT, 1.4)


def pane(p: InkPen) -> None:
    """60 x 96: the old glass of a window: a tint, and the light across it."""
    glass = _light(0, 0)
    p.fill(glass, "#cfe6e2", opacity=0.13)
    with p.inside(glass):
        for x, wide, strength in ((14, 11, 0.24), (36, 4, 0.18)):
            p.fill(poly([(x, 0), (x + wide, 0), (x + wide - 26, 96), (x - 26, 96)]), "#ffffff", opacity=strength)


def drape(p: InkPen) -> None:
    """64 x 270: one side of the stage curtain, tied back. The other side is
    the same piece, turned over."""
    edge = "M 1,1 L 63,1 C 61,54 48,102 22,146 C 20,156 21,166 25,176 C 30,204 32,236 32,264 L 1,268 Z"
    p.fill(edge, VELVET, 1.8)
    with p.inside(edge, 1.8):
        for i, (x, foot) in enumerate(((10, 6), (20, 12), (30, 18), (41, 23), (53, 29))):
            fold = f"M {x},0 C {x},60 {8 + i * 2.6},110 {5 + i * 3.4},148 C {6 + i * 3.4},180 {foot},220 {foot},270"
            p.line(fold, VELVET_SHADE, 4.6)
            p.line(fold, VELVET_DEEP, 1.6)
            p.line(f"M {x + 4.4},0 C {x + 4.4},60 {11 + i * 2.6},110 {7.4 + i * 3.4},146", VELVET_LIT, 1.5)
            p.line(f"M {8 + i * 3.4},166 C {9 + i * 3.6},200 {foot + 3},230 {foot + 3},270", VELVET_LIT, 1.4)
        p.fill(box(0, 258, 64, 270), BRASS_SHADE)
        for x in range(0, 40, 3):
            p.line(f"M {x},259 L {x},269", BRASS, 1.6)
    p.fill("M 1,142 C 10,150 18,151 24,146 L 25,154 C 18,160 9,159 1,152 Z", BRASS, 1.4)
    p.line("M 3,146 C 11,152 18,153 23,149.4", BRASS_LIT, 1.0)
    p.fill("M 20,153 L 27,153 L 28.6,172 L 18.6,172 Z", BRASS, 1.2)
    for x in (21, 23.6, 26.2):
        p.line(f"M {x},159 L {x},171", BRASS_SHADE, 0.9)


def valance(p: InkPen) -> None:
    """264 x 66: the pelmet over the stage: a gilt board and three swags."""
    for i in range(3):
        x0, x1 = 4 + i * 85.4, 4 + (i + 1) * 85.4
        mid = (x0 + x1) / 2
        swag = f"M {x0},16 L {x1},16 C {x1 - 6},46 {mid + 20},58 {mid},58 C {mid - 20},58 {x0 + 6},46 {x0},16 Z"
        p.fill(swag, VELVET, 1.7)
        with p.inside(swag, 1.7):
            for k in range(1, 5):
                y = 16 + k * 9.6
                p.line(f"M {x0 + 1},{12 + k * 2} C {x0 + 16},{y + 1} {mid - 16},{y + 4} {mid},{y + 4} C {mid + 16},{y + 4} {x1 - 16},{y + 1} {x1 - 1},{12 + k * 2}", VELVET_SHADE, 2.6)
                p.line(f"M {x0 + 5},{16 + k * 2} C {x0 + 20},{y + 4} {mid - 16},{y + 6.4} {mid},{y + 6.4}", VELVET_LIT, 1.1)
        hem = f"M {x0 + 3},27 C {x0 + 12},49 {mid - 18},57 {mid},57 C {mid + 18},57 {x1 - 12},49 {x1 - 3},27"
        p.line(hem, INK, 6.0)
        p.line(hem, BRASS, 4.0)
        p.line(hem, BRASS_LIT, 0.9)
    for i in range(4):
        x = 4 + i * 85.4 if i else 9
        x = 255 if i == 3 else x
        p.fill(f"M {x - 5},16 L {x + 5},16 L {x + 6.6},40 L {x},46 L {x - 6.6},40 Z", VELVET_SHADE, 1.4)
        p.line(f"M {x - 6},40 L {x},45 L {x + 6},40", BRASS, 2.2)
    board = box(1, 3, 263, 18, 2)
    p.fill(board, OAK, 1.8)
    with p.inside(board, 1.8):
        p.fill(box(0, 2, 264, 6.4), OAK_LIT)
        p.fill(box(0, 14.6, 264, 19), OAK_SHADE)
        for x in range(12, 262, 16):
            p.fill(poly([(x, 7.6), (x + 5, 10.6), (x, 13.6), (x - 5, 10.6)]), BRASS)
    whistle = "M 120,2 L 144,2 L 144,9 L 137,9 C 139,18 133,24 127,24 C 120,24 116,18 118,11 Z"
    p.fill(whistle, BRASS, 1.5)
    p.line("M 121,5 L 140,5 M 121,14 C 121,18 124,21 127,21", BRASS_LIT, 1.2)
    p.fill(oval(127.6, 15.6, 3), WALNUT_DEEP, 0.8)


def stage_front(p: InkPen) -> None:
    """264 x 50: the boards of the stage, its panels, and shell footlights."""
    w = 264
    p.fill(box(1, 8, w - 1, 49), WALNUT, 1.8)
    for i in range(4):
        x = 8 + i * 63
        _panel(p, x, 16, x + 57, 43, "#7a3035", "#9d4a46", WALNUT_DEEP, 3)
        mid = x + 28.5
        p.line(f"M {mid - 18},29.5 C {mid - 10},21 {mid - 6},38 {mid},29.5 C {mid + 6},21 {mid + 10},38 {mid + 18},29.5", BRASS, 1.8)
        p.fill(oval(mid, 29.5, 2.4), BRASS_LIT, 0.8)
    top = box(0.9, 1, w - 0.9, 10, 1.5)
    p.fill(top, OAK, 1.8)
    with p.inside(top, 1.8):
        p.fill(box(0, 0, w, 4), OAK_LIT)
        for x in range(22, w, 22):
            p.line(f"M {x},0 L {x},10", OAK_SHADE, 1.0)


def footlight(p: InkPen) -> None:
    """16 x 12: a shell of brass with a flame behind it."""
    p.glow(8, 5, 8, GLOW, 0.9, 5)
    p.fill("M 1,11 C 1,3 4,1 8,1 C 12,1 15,3 15,11 Z", BRASS, 1.1)
    for x in (4.6, 8, 11.4):
        p.line(f"M 8,11 L {x},3", BRASS_SHADE, 0.8)


def wheel_lamp(p: InkPen, t: float) -> None:
    """160 x 108: a wagon wheel on chains with oil lamps on its rim."""
    mid = 80
    p.line("M 80,0 L 80,24", INK, 3.4)
    p.line("M 80,0 L 80,24", BRASS_SHADE, 1.6)
    for x in (34, 80, 126):
        p.line(f"M 80,24 L {x},60", INK, 2.4)
        p.line(f"M 80,24 L {x},60", "#8d8078", 1.0)
    p.fill(oval(mid, 24, 4), BRASS, 1.2)
    p.line(oval(mid, 64, 54, 9), INK, 8.2)
    p.line(oval(mid, 64, 54, 9), WALNUT, 5.8)
    for x0, y0 in ((26, 64), (48, 57), (112, 57), (134, 64), (52, 72), (108, 72)):
        p.line(f"M {x0},{y0} L {mid},64", INK, 3.6)
        p.line(f"M {x0},{y0} L {mid},64", WALNUT, 2.0)
    p.fill(oval(mid, 64, 8, 4), WALNUT_LIT, 1.4)
    p.line("M 27,67 C 42,75.6 118,75.6 133,67", WALNUT_LIT, 1.3)
    for n, (x, y) in enumerate(((29, 64), (55, 71), (105, 71), (131, 64))):
        p.glow(x, y - 12, 27, GLOW, 0.6, 26)
        p.fill(box(x - 5, y - 4, x + 5, y + 2, 1), BRASS, 1.1)
        chimney = f"M {x - 3},{y - 4} C {x - 7},{y - 11} {x - 3},{y - 15} {x - 2.6},{y - 21} L {x + 2.6},{y - 21} C {x + 3},{y - 15} {x + 7},{y - 11} {x + 3},{y - 4} Z"
        p.fill(chimney, "#fff0c4", 1.0, 0.95)
        p.toon(lambda pen: TL.fire(pen, t, [(x, y - 4.6, 11.5, 2.5, n * 1.7)], look=TL.LAMP_FIRE, ink=.45))


def price_board(p: InkPen) -> None:
    """660 x 44: a slate in an oak frame. The label writes on it."""
    p.fill(box(1, 1, 659, 43, 3), OAK, 1.9)
    p.line("M 5,4 L 655,4", OAK_LIT, 1.6)
    slate = box(8, 8, 652, 36)
    p.fill(slate, "#27322f", 1.4)
    with p.inside(slate, 1.4):
        rng = random.Random(7)
        for _ in range(16):
            x, y = rng.uniform(20, 620), rng.uniform(12, 32)
            p.line(f"M {x},{y} C {x + 14},{y - 3} {x + 26},{y + 3} {x + 44},{y - 1}", "#5e6d67", 3.4, 0.18)
    for x in (5, 655):
        p.fill(oval(x, 22, 2), BRASS, 0.8)


def notice(p: InkPen) -> None:
    """248 x 30: the notice over the piano, in cream paint, with two holes."""
    p.fill("M 2,4 L 246,1.6 L 247,27 L 1.6,29 Z", CREAM_SHADE, 1.8)
    p.fill("M 5,7 L 243,4.8 L 244,24 L 4.6,26 Z", "#473030", 1.0)
    for x, y in ((14, 21), (236, 10), (229, 21)):
        for a in range(5):
            p.line(f"M {x},{y} L {x + 5 * math.cos(a * 1.3)},{y + 5 * math.sin(a * 1.3)}", CREAM_SHADE, 0.9)
        p.fill(oval(x, y, 2.3), "#120c0c", 0.6)


def departures(p: InkPen) -> None:
    """88 x 62: a brass screen of the day's ships, by the door."""
    p.fill(box(1.2, 1.2, 86.8, 60.8, 6), BRASS, 1.9)
    p.line("M 6,5 L 78,5", BRASS_LIT, 1.8)
    screen = box(8, 9, 80, 53, 4)
    p.fill(screen, "#10272d", 1.6)
    with p.inside(screen, 1.6):
        p.glow(44, 30, 46, COOLANT, 0.28, 28)
        for i, (a, b) in enumerate(((20, 14), (26, 9), (16, 15), (22, 12))):
            y = 17 + i * 9.4
            c = "#ff9b6a" if i == 2 else COOLANT
            p.line(f"M 14,{y} L {14 + a},{y}", c, 2.6)
            p.line(f"M 48,{y} L {48 + b},{y}", c, 2.6, 0.75)
            p.fill(oval(74, y, 1.7), c)
        p.fill(poly([(10, 8), (30, 8), (12, 54), (-8, 54)]), "#ffffff", opacity=0.09)
    for x in (5, 83):
        for y in (6, 56):
            p.fill(oval(x, y, 1.5), BRASS_SHADE, 0.6)


def marshal_portrait(p: InkPen) -> None:
    """54 x 68: the Marshal, as he asked to be painted."""
    p.fill(box(1.2, 1.2, 52.8, 66.8, 2), BRASS, 1.9)
    p.line("M 4.4,62 L 4.4,4.4 L 48,4.4", BRASS_LIT, 1.4)
    view = oval(27, 33, 18.6, 25)
    p.fill(box(7, 7, 47, 61), WALNUT, 1.1)
    p.fill(view, p.fall("#5b7d78", "#30413f"), 1.4)
    with p.inside(view, 1.4):
        p.fill("M 6,62 C 8,48 18,45 27,45 C 36,45 46,48 48,62 Z", "#3f3436", 1.2)
        p.fill("M 21,46 C 19,36 20,30 25,27 C 32,25 36,30 35,37 L 34,47 C 30,51 25,51 21,46 Z", "#e9dcc4", 1.2)
        p.fill("M 34,33 L 42,36 L 34,39 Z", "#e2a13a", 1.0)
        p.fill("M 32,39 C 35,41 35,46 32,47 C 29,45 29,41 32,39 Z", VELVET_LIT, 0.9)
        p.fill(oval(30.4, 33, 1.7), INK)
        p.line("M 27.6,30.6 L 33,31.2", INK, 1.3)
        p.fill("M 14,27 C 22,24 34,24 42,27 C 40,30 16,30 14,27 Z", "#2b2430", 1.1)
        p.fill("M 20,26 C 20,17 23,15 27,17 C 32,15 35,17 35,26 Z", "#2b2430", 1.1)
        p.line("M 20.6,24.4 L 34.6,24.4", VELVET, 1.6)
        p.fill(poly([(18 + (3.6 if i % 2 == 0 else 1.5) * math.sin(i * math.pi / 5), 54 - (3.6 if i % 2 == 0 else 1.5) * math.cos(i * math.pi / 5)) for i in range(10)]), BRASS, 0.7)


def card_table(p: InkPen) -> None:
    """92 x 42: a round table, its green cloth, cards, chips and a glass."""
    p.fill("M 41,14 L 51,14 L 50,32 C 58,33 66,37 68,41 L 24,41 C 26,37 34,33 42,32 Z", WALNUT, 1.6)
    p.line("M 44,17 L 44.6,31 C 38,33 32,36 30,39", WALNUT_LIT, 1.3)
    p.fill(oval(46, 12, 44, 7.6), OAK, 1.7)
    p.fill("M 2.4,12 C 4,20 24,22 46,22 C 68,22 88,20 89.6,12 C 84,18.6 66,19.6 46,19.6 C 26,19.6 8,18.6 2.4,12 Z", OAK_SHADE, 1.2)
    p.fill(oval(46, 11.2, 38, 5.4), "#2f6a4d", 1.0)
    p.line("M 12,9.6 C 22,6.4 40,5.8 54,6.4", "#5b9a72", 1.1)
    for x, y, t in ((30, 10, -3), (36, 9.4, 1), (56, 12.6, 3)):
        p.fill(poly([(x - 4, y - 1.6), (x + 4, y - 1.6 + t * .2), (x + 5, y + 1.8), (x - 3, y + 1.6)]), "#fbf6e6", 0.7)
    for x, c, n in ((66, VELVET_LIT, 3), (71.6, "#f1e2bf", 2)):
        for i in range(n):
            p.fill(oval(x, 9.6 - i * 1.7, 2.9, 1.3), c, 0.6)


def chair(p: InkPen) -> None:
    """30 x 46: a bentwood chair, from its side."""
    for path in ("M 6,24 L 3,45", "M 24,25 L 27,45", "M 10,25 L 12,44", "M 5,36 L 25.6,36"):
        p.line(path, INK, 4.0)
        p.line(path, OAK_SHADE, 2.0)
    back = "M 6,24 C 3,16 1.6,8 4,3.6 C 6,1 9,2.6 8.6,6"
    p.line(back, INK, 4.6)
    p.line(back, OAK, 2.6)
    p.line("M 5.6,22 C 3.6,15 2.8,9 4.4,5", OAK_LIT, 0.9)
    p.fill(box(3.4, 22.6, 27, 27, 2), VELVET_SHADE, 1.4)
    p.line("M 6,24 L 24,24", VELVET_LIT, 1.1)


def spittoon(p: InkPen) -> None:
    """20 x 16: brass, and clean: Mae sees to it."""
    pot = "M 3,2 L 17,2 L 13,6 C 19,8 18,15 14,15 L 6,15 C 2,15 1,8 7,6 Z"
    p.fill(pot, BRASS, 1.4)
    p.line("M 6,9 C 5,11 5.4,13 6.6,13.4 M 6,3.6 L 13,3.6", BRASS_LIT, 1.3)


def post(p: InkPen) -> None:
    """16 x 160: a turned post under the gallery."""
    p.fill(box(3.4, 1, 12.6, 159), p.fall(WALNUT_LIT, WALNUT_SHADE, across=True), 1.5)
    for y0, y1 in ((1, 10), (17, 22), (122, 128), (150, 159)):
        p.fill(box(1.2, y0, 14.8, y1, 1.5), WALNUT, 1.4)
        p.line(f"M 3.4,{y0 + 2.4} L 12,{y0 + 2.4}", WALNUT_LIT, 1.1)


def knee(p: InkPen) -> None:
    """34 x 34: a scrolled bracket from a post to the gallery."""
    p.fill("M 1,1 L 33,1 L 33,5 C 22,5 24,16 17,17 C 9,18 6,24 5,33 L 1,33 Z", WALNUT, 1.6)
    p.line("M 4,4 L 29,4 M 4,5 L 4,28", WALNUT_LIT, 1.2)
    p.line("M 9,16 C 7,11 12,7 16,9 C 19,11 16,15 13.6,13", WALNUT_DEEP, 1.4)


def rail(p: InkPen) -> None:
    """128 x 34: turned balusters under a hand rail. It repeats."""
    p.fill(box(0, 28, 128, 33), WALNUT, 1.4)
    for i in range(8):
        x = 8 + i * 16
        p.fill(f"M {x - 1.8},6 L {x + 1.8},6 C {x + 1.8},12 {x + 4.4},14 {x + 4},19 C {x + 3.6},23 {x + 1.8},24 {x + 1.8},29 L {x - 1.8},29 C {x - 1.8},24 {x - 3.6},23 {x - 4},19 C {x - 4.4},14 {x - 1.8},12 {x - 1.8},6 Z", WALNUT_LIT, 1.1)
        p.line(f"M {x + 1.6},15 C {x + 2.4},19 {x + 1},23 {x + .8},27", WALNUT_SHADE, 1.2)
    p.fill(box(-3, 1, 131, 7, 2), OAK, 1.6)
    p.line("M 0,2.8 L 128,2.8", OAK_LIT, 1.2)


TARGETS = ink_targets({
    "saloon_wall_bay": ("Saloon Wall", 192, 480, wall_bay, 2.0),
    "saloon_wall_window_bay": ("Saloon Wall with a Window", 192, 480, wall_window_bay, 2.0),
    "saloon_pilaster": ("Saloon Pilaster", 26, 480, pilaster, 2.0),
    "saloon_back_bar": ("Saloon Back Bar", 232, 262, back_bar),
    "saloon_bar_counter": ("Saloon Bar", 216, 48, bar_counter),
    "saloon_till": ("Till", 32, 32, till),
    "saloon_mirror": ("Saloon Mirror", 92, 128, mirror),
    "saloon_bottles_rye": ("Bottles", 40, 34, bottles(1872)),
    "saloon_bottles_gin": ("Bottles", 40, 34, bottles(41)),
    "saloon_bottles_port": ("Bottles", 40, 34, bottles(7)),
    "saloon_bottles_coolant": ("Coolant", 40, 34, bottles(3, coolant=True)),
    "saloon_beer_tap": ("Beer Tap", 28, 30, beer_tap),
    "saloon_mug": ("Mug", 16, 21, mug),
    "saloon_egg_jar": ("Pickled Eggs", 20, 27, egg_jar),
    "saloon_window": ("Saloon Window", 76, 116, window),
    "saloon_pane": ("Window Glass", 60, 96, pane),
    "saloon_drape": ("Saloon Stage Curtain", 64, 270, drape),
    "saloon_valance": ("Saloon Stage Pelmet", 264, 66, valance),
    "saloon_stage_front": ("Saloon Stage", 264, 50, stage_front),
    "saloon_footlight": ("Saloon Footlight", 16, 12, footlight),
    "saloon_wheel_lamp": ("Wagon Wheel Lamp", 160, 108, wheel_lamp, 3.0, (), (10, 90), (23, 0, 434, 239)),
    "saloon_price_board": ("Saloon Price Board", 660, 44, price_board, 2.0),
    "saloon_notice": ("Saloon Notice", 248, 30, notice),
    "saloon_departures": ("Saloon Departures", 88, 62, departures),
    "saloon_marshal_portrait": ("Portrait of the Marshal", 54, 68, marshal_portrait),
    "saloon_card_table": ("Saloon Card Table", 92, 42, card_table),
    "saloon_chair": ("Saloon Chair", 30, 46, chair),
    "saloon_spittoon": ("Saloon Spittoon", 20, 16, spittoon),
    "saloon_post": ("Saloon Post", 16, 160, post),
    "saloon_knee": ("Saloon Bracket", 34, 34, knee),
    "saloon_rail": ("Saloon Gallery Rail", 128, 34, rail),
})

__all__ = ["TARGETS"]
