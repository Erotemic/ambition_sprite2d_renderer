"""Oiler's building in the Western capital, in pieces: the shop below, the
family's rooms on the loft above it, and the stair between them.

The room places each piece at its own box (``workshop`` in
``generators/frontier/capital_home.py``). The walls are bays that repeat; they
are quiet and have no contour. A window is an opening in its bay: the city
behind the room shows in it.
"""

from __future__ import annotations

import math
import random

from ._ink_svg import INK, InkPen, box, ink_targets, oval, poly

IRON, IRON_LIT, IRON_SHADE, IRON_DEEP = "#35605f", "#5f9590", "#23464a", "#182f35"
OAK, OAK_LIT, OAK_SHADE, OAK_DEEP = "#a9713f", "#d29a5b", "#7d4f2c", "#4a2d1e"
BRASS, BRASS_LIT, BRASS_SHADE = "#d9a441", "#f8e09a", "#94652a"
STEEL, STEEL_LIT, STEEL_SHADE = "#8f9a9a", "#d5dcd6", "#59666b"
BRICK, BRICK_LIT, BRICK_SHADE, MORTAR = "#6f4238", "#7d4d40", "#61382f", "#573229"
SAGE, SAGE_LIT, SAGE_SHADE = "#71866a", "#93a886", "#4f644f"
PAPER, PAPER_MARK, CREAM, CREAM_SHADE = "#c7a678", "#b99467", "#f1e2bf", "#cbb285"
RED, RED_LIT, RED_SHADE = "#a8483a", "#cf6a4f", "#77302b"
BLUE, BLUE_LIT, BLUE_SHADE = "#3f6a86", "#6f9bb0", "#2b4a63"
GLOW, CHARGE = "#ffd58a", "#6fe3da"


def _bar(p: InkPen, path: str, color: str, width: float, lit: str = "", ink: float = 1.5) -> None:
    """A rod or a leg: its contour, its colour, and an edge to the light."""
    p.line(path, INK, width + 2 * ink)
    p.line(path, color, width)
    if lit:
        p.line(path, lit, width * 0.32, 0.9)


def _bolt(p: InkPen, x: float, y: float, r: float = 1.5, color: str = IRON_LIT) -> None:
    p.fill(oval(x, y, r), color)
    p.fill(oval(x + r * .3, y + r * .3, r * .6), IRON_DEEP, opacity=0.6)


# The shop's walls.

def _bricks(p: InkPen, w: float, y0: float, y1: float, seed: int) -> None:
    rng = random.Random(seed)
    p.fill(box(0, y0, w, y1), BRICK)
    row, y = 0, y0
    while y < y1:
        shift = 0 if row % 2 else -16
        for i in range(int(w // 32) + 2):
            x, tone = shift + i * 32, rng.random()
            # The bricks at the two sides are the same, so the bay repeats.
            if tone < 0.22 and 0 <= x and x + 32 <= w:
                p.fill(box(x + 1, y + 1, x + 31, y + 13), BRICK_LIT if tone < 0.12 else BRICK_SHADE)
        p.line(f"M 0,{y} L {w},{y}", MORTAR, 1.0, 0.75)
        for i in range(int(w // 32) + 2):
            x = shift + i * 32
            if 0 <= x < w:
                p.line(f"M {x},{y} L {x},{min(y + 14, y1)}", MORTAR, 1.0, 0.6)
        y += 14
        row += 1


def _shop_wall(p: InkPen, seed: int = 5) -> None:
    w, h = 192, 528
    _bricks(p, w, 0, h, seed)
    p.fill(box(0, 0, w, 90), p.fall("#2a1a1c", BRICK), opacity=0.55)
    # A lime wash up to a man's height, worn at the floor, and the iron skirting.
    p.fill(f"M 0,{h - 118} L {w},{h - 118} L {w},{h - 10} L 0,{h - 10} Z", "#8a6353", opacity=0.55)
    p.line(f"M 0,{h - 118} L {w},{h - 118}", "#a27a66", 1.6, 0.7)
    p.fill(box(0, h - 12, w, h), IRON_DEEP)
    p.fill(box(0, h - 12, w, h - 10), IRON)


def shop_wall_bay(p: InkPen) -> None:
    """192 x 528: brick over a limewashed foot. It repeats."""
    _shop_wall(p)


#: The opening of a shop window in its bay, and of a window of the loft.
SHOP_LIGHT = box(38, 150, 154, 318)
HOME_LIGHT = box(58, 250, 134, 366)


def shop_window_bay(p: InkPen) -> None:
    _shop_wall(p, 11)
    # A flat arch of bricks on end over the opening.
    p.fill(box(30, 132, 162, 150), BRICK_SHADE)
    for x in range(30, 163, 11):
        p.line(f"M {x},132 L {96 + (x - 96) * .96},150", MORTAR, 1.2)
    p.opening(SHOP_LIGHT)


def shop_column(p: InkPen) -> None:
    """24 x 528: an iron column that covers a joint of the wall."""
    p.fill(box(5, 0, 19, 528), p.fall(IRON, IRON_SHADE, across=True), 1.2)
    p.line("M 8.4,30 L 8.4,500", IRON_LIT, 1.3, 0.8)
    for y0, y1 in ((0, 16), (26, 31), (258, 266), (498, 503), (512, 528)):
        p.fill(box(1, y0 + .8, 23, y1, 2), IRON, 1.2)
        p.line(f"M 3.4,{y0 + 3} L 20,{y0 + 3}", IRON_LIT, 1.0)
    for y in (8, 262, 520):
        _bolt(p, 7, y)
        _bolt(p, 17, y)


def shop_window(p: InkPen) -> None:
    """132 x 184: the steel frame of a shop window, four lights by three. The
    glass is a piece of its own."""
    p.ring(box(0.9, 0.9, 131, 176, 2), box(8, 8, 124, 176), IRON, 1.6)
    p.line("M 4,172 L 4,4 L 127,4", IRON_LIT, 1.3)
    for x in (37, 66, 95):
        _bar(p, f"M {x},8 L {x},176", IRON, 2.2, IRON_LIT, 1.0)
    for y in (62, 118):
        _bar(p, f"M 8,{y} L 124,{y}", IRON, 2.2, IRON_LIT, 1.0)
    p.fill(box(0.9, 173, 131.1, 183, 2), OAK_SHADE, 1.6)
    p.line("M 4,175.8 L 128,175.8", OAK_LIT, 1.3)


def _glass(p: InkPen, w: float, h: float, lean: float) -> None:
    glass = box(0, 0, w, h)
    p.fill(glass, "#cfe6e2", opacity=0.14)
    with p.inside(glass):
        for x, wide, strength in ((.2, .16, 0.22), (.46, .05, 0.17), (.86, .1, 0.16)):
            p.fill(poly([(x * w, 0), ((x + wide) * w, 0), ((x + wide) * w - lean, h), (x * w - lean, h)]), "#ffffff", opacity=strength)


def shop_pane(p: InkPen) -> None:
    _glass(p, 116, 168, 52)


# The family's walls.

def _home_wall(p: InkPen) -> None:
    w, h, dado = 192, 496, 398
    p.fill(box(0, 0, w, h), p.fall("#7c5f46", PAPER, middle="#b08e64"))
    # A paper of small wheels and sprigs, faint.
    for row in range(12):
        for col in range(5):
            x, y = col * 48 + (24 if row % 2 else 0), 44 + row * 30
            if y > dado - 12:
                continue
            p.line(oval(x, y, 4.2), PAPER_MARK, 1.2, 0.8)
            for i in range(4):
                a = i * math.pi / 4
                p.line(f"M {x - 4 * math.cos(a)},{y - 4 * math.sin(a)} L {x + 4 * math.cos(a)},{y + 4 * math.sin(a)}", PAPER_MARK, 0.8, 0.8)
            for d in (-1, 1):
                p.line(f"M {x},{y + 7} C {x + d * 2},{y + 11} {x + d * 7},{y + 11} {x + d * 9},{y + 6}", PAPER_MARK, 1.2, 0.8)
    p.fill(box(0, 0, w, 14), OAK_DEEP)
    p.fill(box(0, 14, w, 17), OAK_SHADE)
    # Painted boards under a rail with pegs.
    p.fill(box(0, dado, w, h), SAGE_SHADE)
    for x in range(0, w, 16):
        p.fill(box(x + 1, dado, x + 15, h), "#5d7359")
        p.line(f"M {x + 1.6},{dado + 8} L {x + 1.6},{h}", "#738b6c", 0.9, 0.7)
    p.fill(box(0, dado - 5, w, dado + 4), SAGE)
    p.line(f"M 0,{dado - 4} L {w},{dado - 4}", SAGE_LIT, 1.3)
    p.fill(box(0, dado + 4, w, dado + 6.5), "#3e4f40")
    p.fill(box(0, h - 13, w, h), "#4a5c49")
    p.line(f"M 0,{h - 12} L {w},{h - 12}", SAGE, 1.3)


def home_wall_bay(p: InkPen) -> None:
    """192 x 496: the paper and the painted boards of the loft. It repeats."""
    _home_wall(p)


def home_window_bay(p: InkPen) -> None:
    _home_wall(p)
    p.opening(HOME_LIGHT)


def home_window(p: InkPen) -> None:
    """92 x 132: a sash window with a seat of oak. Its glass is another piece."""
    p.ring(box(0.9, 0.9, 91, 126, 2), box(8, 8, 84, 124), CREAM_SHADE, 1.7)
    p.line("M 4.2,122 L 4.2,4.2 L 87,4.2", CREAM, 1.7)
    _bar(p, "M 46,8 L 46,124", CREAM_SHADE, 2.0, CREAM, 1.1)
    _bar(p, "M 8,64 L 84,64", CREAM_SHADE, 3.4, CREAM, 1.2)
    p.fill(box(41, 60, 51, 63.4, 1), BRASS, 0.9)
    p.fill(box(0.9, 122, 91.1, 131, 2), OAK, 1.7)
    p.line("M 4,124.8 L 88,124.8", OAK_LIT, 1.4)


def home_pane(p: InkPen) -> None:
    _glass(p, 76, 116, 38)


def curtain(p: InkPen) -> None:
    """36 x 142: one side of a cotton curtain, on its rod."""
    cloth = "M 3,8 L 34,8 C 33,46 27,74 15,92 C 17,106 21,122 21,138 C 14,141 8,137 3,139 Z"
    p.fill(cloth, RED, 1.6)
    with p.inside(cloth, 1.6):
        for x, foot in ((9, 6), (17, 11), (26, 17)):
            p.line(f"M {x},8 C {x},44 {5 + x * .3},78 {4 + x * .3},92 C {4 + x * .3},110 {foot},124 {foot},142", RED_SHADE, 3.0)
            p.line(f"M {x + 3},8 C {x + 3},44 {7 + x * .3},76 {6 + x * .3},90", RED_LIT, 1.3)
        for y in range(16, 140, 13):
            for x in range(4, 36, 9):
                p.fill(oval(x + (y % 2) * 4, y, 1.1), CREAM, opacity=0.75)
    p.fill("M 2,88 C 8,93 13,93 17,89 L 17,96 C 12,100 7,99 2,95 Z", CREAM, 1.2)
    _bar(p, "M 0,6 L 36,6", BRASS, 2.2, BRASS_LIT, 1.0)
    for x in (6, 14, 22, 30):
        p.line(oval(x, 7.4, 2.4), INK, 1.8)
        p.line(oval(x, 7.4, 2.4), BRASS, 0.9)


# The loft's edge and the stair.

def loft_edge(p: InkPen) -> None:
    """192 x 34: the front of the loft: boards, an iron beam and its rivets.
    It repeats."""
    p.fill(box(-2, 0.8, 194, 8), OAK, 1.4)
    p.line("M 0,2.8 L 192,2.8", OAK_LIT, 1.3)
    for x in (30, 76, 128, 170):
        p.line(f"M {x},1.6 L {x},7.4", OAK_DEEP, 1.0)
    p.fill(box(-2, 8, 194, 33), p.fall(IRON, IRON_SHADE), 1.4)
    p.fill(box(0, 9, 192, 13), IRON_LIT, opacity=0.65)
    p.fill(box(0, 27, 192, 32), IRON_DEEP, opacity=0.55)
    for x in range(12, 192, 24):
        _bolt(p, x, 20, 1.9)


#: The stair: its run and its rise, in world units, and its rail over them.
RUN, RISE, RAIL = 680, 560, 44


def stair(p: InkPen) -> None:
    """The stair from the shop's floor (right) up to the loft (left): iron
    strings, oak treads, and a rail that Galwah has been told not to slide on."""
    w, h, top = RUN, RISE, RAIL
    steps = 24
    tread, step = w / steps, h / steps
    at = lambda x: top + x * h / w
    # The far string, the treads, the near string.
    p.fill(poly([(0, at(0) + 6), (w, at(w) + 6), (w, at(w) + 20), (0, at(0) + 20)]), IRON_DEEP)
    for i in range(steps):
        x, y = i * tread, top + (i + .5) * step
        p.fill(box(x - 2, y, x + tread + 3, y + 5.4, 1), OAK, 1.3)
        p.line(f"M {x},{y + 1.7} L {x + tread},{y + 1.7}", OAK_LIT, 1.2)
        p.fill(box(x, y + 6, x + tread, y + 8.6), OAK_DEEP, opacity=0.7)
    string = poly([(0, at(0) + 17), (w - 6, at(w) + 6), (w, at(w) + 6), (w, h + top), (w - 26, h + top), (0, at(0) + 33)])
    p.fill(string, p.fall(IRON, IRON_SHADE), 1.6)
    p.line(f"M 2,{at(0) + 19.6} L {w - 10},{at(w) + 9}", IRON_LIT, 1.6, 0.9)
    for i in range(1, steps, 2):
        _bolt(p, i * tread, at(i * tread) + 22, 1.7)
    # The rail: posts, a middle bar and a brass-capped hand rail.
    for i in range(0, steps + 1, 3):
        x = min(max(i * tread, 4), w - 5)
        _bar(p, f"M {x},{at(x) - top + 6} L {x},{at(x) + 12}", IRON, 2.6, IRON_LIT, 1.1)
    for lift, wide in ((22, 1.8),):
        _bar(p, f"M 4,{at(4) - lift} L {w - 5},{at(w - 5) - lift}", IRON, wide, IRON_LIT, 1.0)
    _bar(p, f"M 4,{at(4) - top + 5} L {w - 5},{at(w - 5) - top + 5}", OAK, 4.0, OAK_LIT, 1.4)
    for x in (4, w - 5):
        p.fill(oval(x, at(x) - top + 4.4, 4.2), BRASS, 1.3)
        p.fill(oval(x - 1.2, at(x) - top + 3.2, 1.4), BRASS_LIT)


def gantry(p: InkPen) -> None:
    """352 x 40: a riveted walk that hangs under the loft."""
    p.fill(box(1, 1, 351, 9, 2), IRON, 1.6)
    p.line("M 5,3.6 L 347,3.6", IRON_LIT, 1.6)
    for x in range(8, 340, 28):
        _bar(p, f"M {x},9 L {x + 14},33 L {x + 28},9", IRON_SHADE, 2.4, IRON, 1.0)
    p.fill(box(6, 31, 346, 38, 2), IRON_SHADE, 1.6)
    p.line("M 10,33.4 L 342,33.4", IRON, 1.2)
    for x in range(22, 346, 28):
        _bolt(p, x, 34.6, 1.6)


def bracket_shelf(p: InkPen) -> None:
    """160 x 36: a plank on two iron brackets, wide enough to stand on."""
    p.fill(box(1, 1, 159, 9, 1.5), OAK, 1.6)
    p.line("M 4,3.4 L 156,3.4", OAK_LIT, 1.5)
    for x, d in ((20, 1), (140, -1)):
        _bar(p, f"M {x},9 L {x},34 M {x},33 L {x + d * 22},10", IRON, 2.6, IRON_LIT, 1.2)


# The shop's work.

def oiler_bench(p: InkPen) -> None:
    """168 x 92: Oiler's lathe on its bench: a pulley, a chuck, a long bed and
    the sleeve he is turning."""
    for x in (12, 148):
        p.fill(box(x - 6, 48, x + 8, 91), p.fall(OAK, OAK_SHADE, across=True), 1.6)
    p.fill(box(20, 74, 142, 81), OAK_SHADE, 1.5)
    p.fill(box(22, 60, 84, 73), p.fall("#6b4427", OAK_DEEP), 1.3)
    for x in (31, 52, 73):
        p.fill(oval(x, 66.6, 2.2), BRASS, 0.8)
    p.fill(box(100, 58, 138, 74, 1), RED, 1.4)
    p.line("M 103,60.8 L 135,60.8 M 110,58 L 110,54 L 128,54 L 128,58", RED_LIT, 1.5)
    p.fill(box(1, 42, 167, 50, 1.5), OAK, 1.7)
    p.line("M 4,44.4 L 164,44.4", OAK_LIT, 1.5)
    # The lathe.
    p.fill(box(16, 34, 154, 42, 1), IRON, 1.6)
    p.line("M 20,36.4 L 150,36.4", IRON_LIT, 1.4)
    p.fill("M 18,34 L 18,14 C 18,7 25,5 32,5 L 44,8 L 46,34 Z", IRON, 1.7)
    p.line("M 21.6,30 L 21.6,15 C 21.6,10 27,8.4 33,8.4", IRON_LIT, 1.6)
    p.fill(oval(30, 20, 11), BRASS, 1.6)
    p.line(oval(30, 20, 6.6), BRASS_SHADE, 1.8)
    p.fill(oval(30, 20, 2.6), INK)
    p.line("M 21.6,16 C 23,12.4 26,10.6 30,10.8", BRASS_LIT, 1.6)
    p.fill(box(46, 13, 54, 28, 1), STEEL_SHADE, 1.4)
    p.fill(box(54, 15, 88, 26, 1), p.fall(STEEL_LIT, STEEL_SHADE, middle=STEEL), 1.4)
    for x in (62, 70, 78):
        p.line(f"M {x},15.6 L {x},25.4", STEEL_SHADE, 0.9)
    p.fill(poly([(88, 20.5), (104, 18), (104, 23)]), STEEL_LIT, 1.1)
    p.fill("M 104,13 L 122,13 L 126,34 L 102,34 Z", IRON, 1.6)
    p.line("M 107,15.6 L 119,15.6", IRON_LIT, 1.4)
    p.line(oval(131, 21, 5.6), INK, 4.4)
    p.line(oval(131, 21, 5.6), STEEL, 2.2)
    p.fill(poly([(64, 34), (66, 28), (78, 28), (80, 34)]), STEEL_SHADE, 1.3)
    # Curls of steel under the tool.
    for x, y in ((62, 40), (70, 41), (76, 39.6)):
        p.line(f"M {x},{y} c 2,-3 5,-1 3,1 c -2,1 -3,-1 -1,-2", STEEL_LIT, 1.0)


def fia_bench(p: InkPen) -> None:
    """176 x 96: Fia's bench: a wheel set on a trolley's roller, her spool of
    wire, a lamp on a long arm, and a drawing under a wrench."""
    for path in ("M 16,52 L 10,95", "M 34,52 L 40,95", "M 142,52 L 136,95", "M 160,52 L 166,95"):
        _bar(p, path, OAK_SHADE, 4.0, OAK)
    _bar(p, "M 13,80 L 163,80", OAK_SHADE, 3.0, OAK)
    p.fill(box(1, 46, 175, 54, 1.5), OAK, 1.7)
    p.line("M 4,48.4 L 172,48.4", OAK_LIT, 1.5)
    # The wheel, half taken apart.
    p.fill(oval(46, 24, 21), IRON_SHADE, 1.8)
    p.fill(oval(46, 24, 16), STEEL, 1.3)
    p.line("M 33.6,17 C 37,10.6 43,8.6 49,9.2", STEEL_LIT, 2.0)
    for i in range(6):
        a = i * math.tau / 6 + .3
        p.fill(oval(46 + 10.4 * math.cos(a), 24 + 10.4 * math.sin(a), 2.9), IRON_DEEP)
    p.fill(oval(46, 24, 4.6), BRASS, 1.2)
    p.fill(box(24, 43, 68, 47, 1), IRON, 1.3)
    # The spool.
    p.fill(box(84, 25, 108, 43), RED, 1.4)
    for y in range(28, 43, 3):
        p.line(f"M 85,{y} L 107,{y}", RED_LIT, 1.0)
    for x in (82, 106):
        p.fill(box(x, 21, x + 5, 46, 1.5), OAK, 1.4)
    # The drawing, and the lamp over it.
    p.fill(poly([(116, 45), (120, 40), (158, 40), (164, 45)]), CREAM, 1.2)
    p.line("M 130,43.4 L 137,41 M 143,43.6 L 152,41.4", BLUE, 1.0)
    _bar(p, "M 166,46 L 170,20 L 148,8", IRON, 2.0, IRON_LIT, 1.1)
    p.fill(poly([(140, 14), (146, 3), (155, 7), (156, 20)]), SAGE, 1.5)
    p.line("M 143.6,12.4 L 148,5.4", SAGE_LIT, 1.4)
    p.glow(146, 27, 20, GLOW, 0.4, 16)


def _hung(p: InkPen, x: float, y: float, kind: int) -> None:
    """A tool on its nail, from ``y`` down."""
    p.fill(oval(x, y - 1.6, 1.3), BRASS_LIT)
    if kind == 0:  # a spanner
        _bar(p, f"M {x},{y + 5} L {x},{y + 30}", STEEL, 2.8, STEEL_LIT, 1.0)
        for d in (0, 31):
            p.line(oval(x, y + 3 + d, 3.4), INK, 4.0)
            p.line(oval(x, y + 3 + d, 3.4), STEEL, 2.2)
    elif kind == 1:  # a hammer
        _bar(p, f"M {x},{y + 4} L {x},{y + 34}", OAK, 2.8, OAK_LIT, 1.0)
        p.fill(box(x - 8, y, x + 8, y + 8, 1.5), STEEL_SHADE, 1.3)
        p.line(f"M {x - 6},{y + 2} L {x + 6},{y + 2}", STEEL_LIT, 1.2)
    elif kind == 2:  # a saw
        p.fill(poly([(x - 4, y + 4), (x + 5, y + 4), (x + 9, y + 38), (x - 4, y + 38)]), STEEL, 1.2)
        p.fill(box(x - 6, y - 1, x + 7, y + 8, 3), OAK, 1.3)
    elif kind == 3:  # pliers
        _bar(p, f"M {x - 1},{y + 10} C {x - 6},{y + 18} {x - 5},{y + 24} {x - 4},{y + 30}", RED, 2.6, RED_LIT, 1.0)
        _bar(p, f"M {x + 1},{y + 10} C {x + 6},{y + 18} {x + 5},{y + 24} {x + 4},{y + 30}", RED, 2.6, RED_LIT, 1.0)
        p.fill(poly([(x - 3, y), (x + 3, y), (x + 4, y + 11), (x - 4, y + 11)]), STEEL, 1.2)
    else:  # a square
        _bar(p, f"M {x},{y + 2} L {x},{y + 28} L {x + 15},{y + 28}", BRASS, 3.0, BRASS_LIT, 1.0)


def tool_wall(kinds: tuple, label: bool):
    def draw(p: InkPen) -> None:
        """112 x 72: tools on a board, each on its own nail."""
        p.fill(box(1, 1, 111, 71, 2), p.fall("#8a6440", "#74512f"), 1.5)
        p.line("M 4,4 L 108,4", OAK_LIT, 1.1, 0.8)
        for i, kind in enumerate(kinds):
            _hung(p, 14 + i * 84 / (len(kinds) - 1), 14, kind)
        if label:  # one nail is empty, and has a painted outline
            p.line("M 98,56 l 6,0 M 92,60 l 12,0", CREAM, 1.2, 0.7)
    return draw


def hoist_pump(p: InkPen) -> None:
    """96 x 286: a carriage pump on a chain hoist, half way to the bench."""
    p.fill(box(26, 0, 70, 12, 2), IRON, 1.6)
    p.line("M 30,3 L 66,3", IRON_LIT, 1.4)
    p.fill(oval(48, 20, 11), BRASS, 1.6)
    p.fill(oval(48, 20, 4), INK)
    p.line("M 40,16 C 42,12.6 45,11 48.6,11.4", BRASS_LIT, 1.6)
    for x0 in (38.4, 57.6):
        for y in range(24, 180, 9):
            p.line(oval(x0, y, 1.9, 4.6), INK, 2.6)
            p.line(oval(x0, y, 1.9, 4.6), STEEL, 1.2)
    p.line("M 38.4,180 C 38.4,196 57.6,196 57.6,180", INK, 4.4)
    p.line("M 38.4,180 C 38.4,196 57.6,196 57.6,180", STEEL, 2.0)
    _bar(p, "M 48,192 L 48,204 M 48,204 L 24,222 M 48,204 L 72,222", STEEL, 2.6, STEEL_LIT, 1.2)
    # The pump: a barrel, two flanges, a bent pipe.
    p.fill(box(18, 226, 78, 262, 6), p.fall(IRON_LIT, IRON_SHADE, middle=IRON), 1.8)
    for x in (12, 74):
        p.fill(box(x, 220, x + 10, 268, 2), IRON, 1.6)
        for y in (227, 244, 261):
            _bolt(p, x + 5, y, 1.7)
    p.line("M 26,231 L 70,231", "#a9d0c8", 1.8, 0.8)
    p.fill(oval(48, 246, 9), BRASS, 1.5)
    p.line("M 48,246 L 53,240", INK, 1.6)
    p.line("M 42,241 C 44,238.8 46.4,238 49,238.4", BRASS_LIT, 1.3)
    _bar(p, "M 30,263 L 30,274 C 30,281 38,282 44,281", BRASS, 5.0, BRASS_LIT, 1.5)


def parts_shelf(p: InkPen) -> None:
    """128 x 176: worn housings, gears, springs and drawers of bolts."""
    p.fill(box(2, 2, 126, 175, 1.5), OAK_DEEP, 1.7)
    for y in (2, 46, 90, 134):
        p.fill(box(1, y, 127, y + 6, 1), OAK, 1.5)
        p.line(f"M 4,{y + 1.8} L 124,{y + 1.8}", OAK_LIT, 1.1)
    for x in (1, 121):
        p.fill(box(x, 1, x + 6, 175.4), OAK_SHADE, 1.5)

    def gear(x, y, r, color, lit):
        n = 10
        p.fill(poly([(x + (r if (i // 2) % 2 else r - 2.6) * math.cos(i * math.pi / n), y + (r if (i // 2) % 2 else r - 2.6) * math.sin(i * math.pi / n)) for i in range(2 * n)]), color, 1.4)
        p.fill(oval(x, y, r * .3), OAK_DEEP, 1.0)
        p.line(f"M {x - r * .6},{y - r * .3} C {x - r * .4},{y - r * .64} {x},{y - r * .7} {x + r * .2},{y - r * .66}", lit, 1.4)

    gear(24, 33, 12.6, BRASS, BRASS_LIT)
    gear(52, 35, 10.6, STEEL, STEEL_LIT)
    p.fill(box(70, 20, 114, 46, 3), IRON, 1.5)
    p.fill(oval(92, 33, 8.6), IRON_DEEP, 1.3)
    p.line("M 74,23.4 L 110,23.4", IRON_LIT, 1.4)
    for x in (16, 32, 48):
        p.line(f"M {x},88 c -5,-3 11,-5 0,-7 c -5,-3 11,-5 0,-7 c -5,-3 11,-5 0,-7 c -5,-3 11,-5 0,-7", INK, 3.4)
        p.line(f"M {x},88 c -5,-3 11,-5 0,-7 c -5,-3 11,-5 0,-7 c -5,-3 11,-5 0,-7 c -5,-3 11,-5 0,-7", STEEL_LIT, 1.6)
    p.fill(box(68, 66, 90, 90, 1), RED, 1.4)
    p.fill(box(71, 72, 87, 81), CREAM, 0.8)
    p.fill("M 96,90 L 98,68 L 102,64 L 108,64 L 112,68 L 114,90 Z", BLUE, 1.4)
    p.line("M 100,86 L 101.4,70", BLUE_LIT, 1.5)
    for row in range(1):
        for i in range(4):
            x = 10 + i * 28
            p.fill(box(x, 99, x + 24, 132, 1), OAK_SHADE, 1.3)
            p.fill(box(x + 4, 104, x + 20, 112), CREAM_SHADE, 0.8)
            p.fill(oval(x + 12, 121, 2.4), BRASS, 0.9)
    p.fill(box(12, 146, 60, 173, 1), OAK, 1.5)
    p.line("M 12,155 L 60,155 M 12,164 L 60,164", OAK_SHADE, 1.3)
    p.fill(oval(88, 158, 15), IRON_SHADE, 1.6)
    p.fill(oval(88, 158, 9), OAK_DEEP, 1.3)
    p.line("M 77,151 C 80,145.6 85,144 90,144.8", IRON_LIT, 1.6)


#: How large the stove and the range are of their first drawing: a hob is as
#: high as the hip of who cooks on it (`docs/authoring/level-design-guide.md`, Scale).
STOVE, RANGE = .62, .555


def shop_stove(p: InkPen) -> None:
    """40 x 526: the pot stove, its pipe up to the loft, and the kettle."""
    p.out.append(f'<g transform="translate(0 {526 - 200 * STOVE}) scale({STOVE})">')
    p.fill(box(26, -660, 38, 126), p.fall(STEEL_SHADE, IRON_DEEP, across=True), 1.5)
    p.line("M 29,-660 L 29,118", STEEL, 1.4, 0.8)
    for y in (-570, -410, -250, -90, 40, 92):
        p.fill(box(24, y, 40, y + 5, 1), STEEL_SHADE, 1.2)
    body = "M 10,136 C 6,152 6,168 12,182 L 52,182 C 58,168 58,152 54,136 Z"
    p.fill(body, p.fall("#4c4a4e", "#2b2a30", across=True), 1.8)
    p.line("M 14,140 C 11,152 11,166 15,178", "#7d7b80", 1.8)
    p.fill(box(6, 124, 58, 137, 3), "#4c4a4e", 1.7)
    p.line("M 10,127 L 54,127", "#8b898d", 1.4)
    p.fill(box(20, 146, 44, 170, 3), "#241d20", 1.5)
    p.fill(box(23, 149, 41, 167, 2), "#e8752f")
    p.fill("M 25,167 C 23,159 29,158 28,152 C 34,155 33,160 37,157 C 41,162 39,167 38,167 Z", GLOW)
    for x in (24, 30, 36):
        p.line(f"M {x},147 L {x},169", INK, 1.8)
    for x in (13, 51):
        p.fill(poly([(x - 4, 182), (x + 4, 182), (x + 2, 199), (x - 5 if x < 30 else x - 1, 199)]), "#3a383d", 1.4)
    # The kettle, on the cold side of the plate.
    p.fill("M 8,124 C 6,112 12,107 19,107 C 26,107 31,112 30,124 Z", BLUE, 1.6)
    p.line("M 11,120 C 11,113 14,110 18,109.8", BLUE_LIT, 1.6)
    p.line("M 29.6,117 C 34,116 34,111 37,110", INK, 4.6)
    p.line("M 29.6,117 C 34,116 34,111 37,110", BLUE, 2.2)
    p.line("M 10,109 C 10,99 28,99 28,109", INK, 3.4)
    p.line("M 10,109 C 10,99 28,99 28,109", OAK, 1.7)
    p.out.append("</g>")


def pendant_lamp(p: InkPen) -> None:
    """56 x 240: an enamel shade on a long cord."""
    p.out.append('<g transform="translate(0 152)">')
    p.glow(28, 76, 28, GLOW, 0.55, 12)
    p.line("M 28,-152 L 28,44", INK, 2.2)
    p.fill(box(23, 42, 33, 54, 2), BRASS, 1.3)
    p.fill("M 3,74 C 6,60 16,52 28,52 C 40,52 50,60 53,74 Z", IRON, 1.7)
    p.line("M 9,70 C 12,62 18,57 26,56", IRON_LIT, 1.8)
    p.fill(oval(28, 74, 25, 3.6), "#fff0c4", 1.4)
    p.out.append("</g>")


def street_door(p: InkPen) -> None:
    """96 x 132: the shop's front door: two leaves with glass, and a bell."""
    p.fill(box(1, 1, 95, 131), OAK_SHADE, 1.7)
    p.fill(box(1, 1, 95, 12, 1), OAK, 1.5)
    p.line("M 4,4 L 92,4", OAK_LIT, 1.4)
    for x in (9, 49):
        p.fill(box(x, 17, x + 38, 131), p.fall(IRON, IRON_SHADE), 1.5)
        p.line(f"M {x + 2.6},128 L {x + 2.6},20 L {x + 35},20", IRON_LIT, 1.2)
        p.fill(box(x + 7, 26, x + 31, 72, 2), "#e7c98a", 1.4)
        with p.inside(box(x + 7, 26, x + 31, 72, 2)):
            p.fill(poly([(x + 14, 26), (x + 22, 26), (x + 8, 72), (x, 72)]), "#fff3cf", opacity=0.75)
        p.fill(box(x + 7, 82, x + 31, 118, 1), IRON_SHADE, 1.2)
        p.line(f"M {x + 9.6},116 L {x + 29},116 L {x + 29},85", IRON_LIT, 0.9, 0.7)
    for x in (43.4, 52.6):
        p.fill(oval(x, 80, 2.6), BRASS, 1.0)
    _bar(p, "M 60,8 C 66,8 68,10 68,14", BRASS, 1.4, "", 0.9)
    p.fill("M 63,21 C 64,16 66,14 68,14 C 70,14 72,16 73,21 Z", BRASS, 1.1)


def bay_door(p: InkPen) -> None:
    """116 x 140: the loading bay's sliding door, on its rail."""
    _bar(p, "M 2,8 L 114,8", STEEL_SHADE, 4.0, STEEL, 1.4)
    p.fill(box(8, 14, 108, 139), OAK, 1.7)
    with p.inside(box(8, 14, 108, 139), 1.7):
        for i, x in enumerate(range(8, 108, 14)):
            p.fill(box(x, 14, x + 13, 139), OAK if i % 2 else "#9c6638")
            p.line(f"M {x + 13.4},14 L {x + 13.4},139", OAK_DEEP, 1.2)
    for path in ("M 14,24 L 102,24", "M 14,130 L 102,130", "M 16,126 L 100,28"):
        _bar(p, path, OAK_SHADE, 8.0, "", 1.5)
    p.line("M 14,21.6 L 102,21.6 M 14,127.6 L 102,127.6", OAK_LIT, 1.2)
    for x in (26, 90):
        p.fill(box(x - 4, 4, x + 4, 28, 1), IRON, 1.4)
        p.fill(oval(x, 7, 4.4), STEEL, 1.3)
    p.fill(box(92, 70, 98, 92, 2), IRON, 1.4)


# The family's things.

def kitchen_range(p: InkPen) -> None:
    """60 x 496: the range and its pipe up to the roof, with supper on it."""
    p.out.append(f'<g transform="translate(0 {496 - 216 * RANGE}) scale({RANGE})">')
    p.fill(box(68, -700, 82, 118), p.fall(STEEL_SHADE, IRON_DEEP, across=True), 1.5)
    p.line("M 71.6,-700 L 71.6,112", STEEL, 1.3, 0.8)
    for y in (-600, -430, -260, -90, 60):
        p.fill(box(66, y, 84, y + 5, 1), STEEL_SHADE, 1.2)
    p.fill(box(3, 142, 105, 212, 2), p.fall("#494a50", "#2d2d34"), 1.8)
    p.fill(box(1, 136, 107, 145, 2), "#5a5b61", 1.7)
    p.line("M 5,138.6 L 103,138.6", "#9a9ba0", 1.4)
    p.fill(box(60, 116, 100, 137, 2), "#494a50", 1.6)
    for x0, x1 in ((10, 52), (58, 98)):
        p.fill(box(x0, 152, x1, 184, 2), "#3a3a41", 1.4)
        p.line(f"M {x0 + 3},155 L {x1 - 3},155", "#75767c", 1.1)
        p.fill(box(x0 + 10, 160, x1 - 10, 163.4, 1), BRASS, 0.9)
    p.fill(box(16, 168, 46, 178, 1), "#e8752f", 1.1)
    for x in range(20, 46, 6):
        p.line(f"M {x},168 L {x},178", INK, 1.5)
    p.fill(box(10, 190, 98, 204, 1), "#3a3a41", 1.3)
    for x in (12, 96):
        p.fill(box(x - 6, 208, x + 6, 215, 1), "#2d2d34", 1.3)
    # A stew pot and a pan.
    p.fill("M 10,136 L 12,116 L 48,116 L 50,136 Z", RED, 1.7)
    p.line("M 15,132 L 16.4,119", RED_LIT, 1.8)
    p.fill(box(8, 111, 52, 117, 2), RED_SHADE, 1.5)
    p.fill(oval(30, 109, 3.4), OAK, 1.2)
    p.line("M 6,122 L 10,122 M 50,122 L 54,122", INK, 3.0)
    for x, s in ((22, 1), (36, -1)):
        p.line(f"M {x},104 c {s * 4},-6 {-s * 5},-10 0,-17 c {s * 3},-5 {-s * 2},-8 0,-12", CREAM, 2.0, 0.35)
    p.out.append("</g>")


def dresser(p: InkPen) -> None:
    """104 x 164: the dresser without its crockery."""
    p.fill(box(4, 6, 100, 98), p.fall("#5b4128", OAK_DEEP), 1.6)
    p.fill("M 1,10 C 1,3 6,1 12,1 L 92,1 C 98,1 103,3 103,10 Z", SAGE, 1.6)
    p.line("M 6,6 C 8,4 10,3.6 13,3.6 L 90,3.6", SAGE_LIT, 1.4)
    for x in (3, 94):
        p.fill(box(x, 9, x + 7, 98), SAGE, 1.5)
    for y in (38, 66):
        p.fill(box(8, y, 96, y + 5), SAGE, 1.3)
        p.line(f"M 10,{y + 1.6} L 94,{y + 1.6}", SAGE_LIT, 1.0)
    p.fill(box(0.9, 96, 103.1, 104, 1.5), OAK, 1.7)
    p.line("M 4,98.6 L 100,98.6", OAK_LIT, 1.4)
    p.fill(box(4, 104, 100, 158), SAGE, 1.7)
    for x in (9, 54):
        p.fill(box(x, 109, x + 41, 122, 1), SAGE_LIT, 1.3)
        p.fill(oval(x + 20.5, 115.5, 2.4), BRASS, 0.9)
        p.fill(box(x, 126, x + 41, 153, 1), SAGE_SHADE, 1.3)
        p.line(f"M {x + 3},150 L {x + 38},150 L {x + 38},129", SAGE_LIT, 1.0)
    for x in (8, 90):
        p.fill(box(x, 157, x + 7, 163.4), SAGE_SHADE, 1.3)


def plates(p: InkPen) -> None:
    """84 x 27: four plates on their edges, each from a different set."""
    for i, (rim, dish) in enumerate(((BLUE, "#e9e6d6"), (RED, "#efe0c4"), ("#e2c676", "#f2ead2"), (SAGE_SHADE, "#e5ead9"))):
        x = 13 + i * 19.4
        p.fill(oval(x, 14, 11.6, 12.4), rim, 1.3)
        p.fill(oval(x, 14, 8, 8.7), dish)
        p.line(f"M {x - 7.6},8.6 C {x - 5},4.4 {x - 1},3.2 {x + 2},3.6", "#ffffff", 1.3, 0.7)


def mugs(p: InkPen) -> None:
    """84 x 24: three mugs and a jug. One mug has the name of a tractor."""
    for x, c, lit in ((4, RED, RED_LIT), (24, CREAM_SHADE, CREAM), (44, BLUE, BLUE_LIT)):
        p.line(f"M {x + 12},10 C {x + 18},9 {x + 18},18 {x + 12},17.6", INK, 3.6)
        p.line(f"M {x + 12},10 C {x + 18},9 {x + 18},18 {x + 12},17.6", c, 1.6)
        p.fill(box(x, 6, x + 13, 23, 1.5), c, 1.4)
        p.line(f"M {x + 2.8},9 L {x + 2.8},20", lit, 1.8)
    p.fill("M 65,23 C 61,14 66,10 66,3 L 78,2 C 78,10 83,14 79,23 Z", SAGE_LIT, 1.4)
    p.line("M 67,19 C 65.6,14 68.6,10 68.6,6", "#dbe6cd", 1.6)


def supper_table(p: InkPen) -> None:
    """92 x 30: a table for four, under a runner of cloth."""
    for path in ("M 12,9 L 9,29", "M 22,9 L 22,29", "M 70,9 L 70,29", "M 80,9 L 83,29"):
        _bar(p, path, OAK_SHADE, 2.8, OAK, 1.1)
    p.fill(box(7, 7, 85, 11.5), OAK_SHADE, 1.1)
    p.fill(box(1, 2, 91, 7.6, 1.4), OAK, 1.3)
    p.line("M 3,3.6 L 89,3.6", OAK_LIT, 1.0)
    p.fill("M 27,1.6 L 65,1.6 L 66,11 L 62,13.6 L 58,11 L 54,13.6 L 50,11 L 46,13.6 L 42,11 L 38,13.6 L 34,11 L 30,13.6 L 26,11 Z", CREAM, 1.1)
    p.line("M 26.6,8.4 L 65.6,8.4", RED, 1.2)


def supper(p: InkPen) -> None:
    """120 x 26: bowls, a loaf on its board, and a cup of machine oil."""
    for x in (12, 100):
        p.fill(f"M {x - 11},14 L {x + 11},14 C {x + 10},22 {x + 5},25 {x},25 C {x - 5},25 {x - 10},22 {x - 11},14 Z", BLUE, 1.4)
        p.fill(oval(x, 14, 11, 2.8), "#b0673a", 1.2)
        p.line(f"M {x - 7},18 C {x - 6},21 {x - 4},22.6 {x - 2},23", BLUE_LIT, 1.4)
    p.fill(box(34, 21, 74, 25.2, 1), OAK_SHADE, 1.3)
    p.fill("M 37,21 C 34,12 42,8 53,8 C 64,8 72,11 70,21 Z", "#c98a45", 1.5)
    p.line("M 42,14 C 45,11 50,10.4 55,10.6", "#efc27c", 1.8)
    for x in (47, 54, 61):
        p.line(f"M {x},12 L {x + 3},17", "#8b5526", 1.4)
    p.fill(box(79, 12, 88, 25, 1.5), STEEL, 1.3)
    p.line("M 81.4,14.6 L 81.4,22", STEEL_LIT, 1.4)
    p.fill(oval(83.5, 12.4, 4.4, 1.5), "#33291f", 0.9)


def _bed(p: InkPen, quilt: tuple, frame: tuple, patches: bool) -> None:
    """108 x 54: a bed from its side, its head at the left."""
    cloth, lit, shade = quilt
    wood, wood_lit, wood_shade = frame
    for x in (8, 97):
        p.fill(box(x, 34, x + 6, 53.2), wood_shade, 1.4)
    p.fill(box(5, 30, 103, 40, 1.5), wood, 1.6)
    p.line("M 8,32.4 L 100,32.4", wood_lit, 1.2)
    p.fill("M 1,46 L 1,8 C 1,3 9,3 9,8 L 9,46 Z", wood, 1.7)
    p.line("M 3.6,42 L 3.6,9", wood_lit, 1.4)
    p.fill("M 99,46 L 99,19 C 99,15 107,15 107,19 L 107,46 Z", wood, 1.7)
    p.fill("M 10,31 L 10,24 C 24,22 80,22 98,24 L 98,31 Z", CREAM, 1.4)
    p.fill("M 11,24 C 10,17 15,15 23,15.6 C 32,16 34,19 33,24 Z", "#f7efdc", 1.5)
    p.line("M 14.6,20 C 16,17.8 20,17.6 24,18", "#ffffff", 1.5)
    cover = "M 38,23 C 56,18.6 82,19 98,22 L 98.4,37 C 80,35.6 60,38 40,36.4 Z"
    p.fill(cover, cloth, 1.6)
    with p.inside(cover, 1.6):
        if patches:
            for i in range(6):
                p.fill(box(40 + i * 10, 18 + (i % 2) * 9, 50 + i * 10, 27 + (i % 2) * 9), lit if i % 2 else CREAM_SHADE, opacity=0.85)
        else:
            for x in range(46, 100, 10):
                p.line(f"M {x},18 L {x},38", shade, 2.0, 0.7)
        p.line("M 38,24.6 C 56,20.4 82,20.6 99,23.6", lit, 1.8, 0.8)


def bed_fia(p: InkPen) -> None:
    _bed(p, (BLUE, BLUE_LIT, BLUE_SHADE), (OAK, OAK_LIT, OAK_SHADE), True)


def bed_galwah(p: InkPen) -> None:
    """108 x 74: Fia's bed, with Galwah in it. His coat is over the foot."""
    with p.moved(0, 20):
        bed_fia(p)
    skin, shade, hair = "#e9c3a4", "#cf9f82", "#2c2126"
    p.fill("M 11,41 C 9,35 14,30 24,30.6 C 34,31 36,37 34,43 C 26,47 16,46 11,41 Z", CREAM, 1.5)
    p.fill("M 14,40 C 10,34 14,27 21,27.6 L 19,24.6 L 25,27 L 28,23.6 L 30,28 C 35,29 35,34 33,37 L 26,42 Z", hair, 1.4)
    p.fill("M 20,41 C 18,35 22,31.6 28,32 C 32,32.4 34,34.6 34,37 L 38,39 L 34.4,41 C 33,45 24,46 20,41 Z", skin, 1.3)
    p.fill("M 20,41 C 23,44 30,45 34,41 L 33,43.6 C 29,46.4 22,45 20,41 Z", shade)
    p.line("M 28.4,36.6 C 29.6,37.6 31,37.6 32,36.8", INK, 1.1)
    p.line("M 27.6,34.4 L 32,34", hair, 1.2)
    p.fill("M 33,53 C 30,45 38,41 48,41 L 88,44 C 99,45 103,50 103,57 L 33,58 Z", BLUE, 1.7)
    p.fill("M 34,50 C 34,45 39,42.4 48,42.6 L 60,43.4 L 58,49 C 50,47 42,47 34,50 Z", CREAM, 1.2)
    p.line("M 62,45.6 C 74,46 88,47 97,50", BLUE_LIT, 1.6)
    p.line("M 64,56 C 72,52 80,54 88,51", BLUE_SHADE, 1.3)
    p.fill("M 48,47 C 52,44.6 60,45 62,47.6 C 60,50 52,50 48,47 Z", skin, 1.1)
    p.fill("M 82,44 C 90,42 101,45 104,51 L 105,66 L 95,68 L 91,52 L 82,49 Z", "#2c5446", 1.5)
    p.line("M 88,46 C 94,47 99,51 100,64", "#4a7d68", 1.4)
    for y in (53, 59):
        p.fill(oval(96, y, 1.2), BRASS_LIT)


def _bag_rope(p: InkPen) -> None:
    p.line("M 22,0 L 22,16", INK, 4.4)
    p.line("M 22,0 L 22,16", OAK_LIT, 2.2)
    p.fill(oval(22, 16, 4.2), IRON, 1.3)


def sandbag(p: InkPen) -> None:
    """44 x 104: a sack of sand on a rope, with a face that Fia chalked on it."""
    _bag_rope(p)
    p.fill("M 14,18 C 6,24 4,40 5,64 C 5,86 10,98 22,98 C 34,98 39,86 39,64 C 40,40 38,24 30,18 Z", CREAM_SHADE, 1.7)
    p.fill("M 14,20 C 9,28 7,44 8,64 C 8,80 11,90 16,94 C 13,74 13,42 19,20 Z", CREAM)
    p.line("M 7,34 C 16,38 28,38 37,34 M 6,78 C 16,83 28,83 38,78", OAK_SHADE, 1.6)
    p.line("M 14,48 L 19,53 M 19,48 L 14,53 M 26,48 L 31,53 M 31,48 L 26,53", INK, 1.5)
    p.line("M 16,64 C 20,60 26,60 30,64", INK, 1.5)


def sandbag_split(p: InkPen) -> None:
    """44 x 104: what is left of it: a clean edge, and the sand on the floor."""
    _bag_rope(p)
    p.fill("M 14,18 C 6,24 4,36 5,50 L 39,40 C 39,30 36,22 30,18 Z", CREAM_SHADE, 1.7)
    p.fill("M 14,20 C 9,27 7,36 8,49 L 14,47 C 13,38 15,28 19,20 Z", CREAM)
    p.line("M 5,50 L 39,40", INK, 2.6)
    p.line("M 7,34 C 16,37 28,36 37,32", OAK_SHADE, 1.6)
    p.fill("M 0.8,103 C 6,92 14,86 22,85 C 31,86 38,93 43.2,103 Z", "#d9b878", 1.6)
    p.line("M 9,99 C 14,92 19,90 24,89", "#f1d9a4", 1.5)


def sovereign(p: InkPen) -> None:
    """42 x 34: what Oiler made for the gate: brass, oak and one plain switch."""
    p.fill(box(2, 9, 40, 31, 3), OAK, 1.7)
    p.line("M 4,12 L 38,12", OAK_LIT, 1.6)
    p.fill(box(6, 14, 23, 28, 2), BRASS, 1.3)
    p.line(oval(14.5, 21, 4.6), BRASS_SHADE, 1.6)
    for n in range(9):
        a = n * math.tau / 9
        p.line(f"M 14.5,21 L {14.5 + 4.6 * math.sin(a):.2f},{21 - 4.6 * math.cos(a):.2f}", BRASS_SHADE, 0.8)
    p.fill(box(27, 15, 36, 27, 1.5), IRON, 1.2)
    p.line("M 31.5,21 L 34,4", INK, 4)
    p.line("M 31.5,21 L 34,4", STEEL_LIT, 1.8)
    p.fill(oval(34, 4, 3), RED, 1.2)
    for x in (5, 37):
        p.fill(box(x - 3, 29, x + 3, 33, 1), IRON_SHADE, 1.0)


def doctor_case(p: InkPen) -> None:
    """44 x 32: the doctor's case: URGENT is on each side of it."""
    p.line("M 15,8 C 15,1.6 29,1.6 29,8", INK, 4.4)
    p.line("M 15,8 C 15,1.6 29,1.6 29,8", STEEL_LIT, 1.9)
    p.fill(box(2, 7, 42, 31, 3), "#f4f1e8", 1.6)
    p.fill(box(3, 24, 41, 30, 2), "#cfd0c6")
    p.line("M 3,13 L 41,13", "#b9bcb4", 1.2)
    p.fill(box(19.6, 14.6, 24.4, 27.4), "#3f7d5c")
    p.fill(box(15.6, 18.6, 28.4, 23.4), "#3f7d5c")
    p.fill(box(30.6, 15, 39, 22, 1), "#e4c56a", 0.9)
    p.line("M 32,17.4 L 37.4,17.4 M 32,19.8 L 36,19.8", INK, 0.8)
    for x in (9, 35):
        p.fill(box(x - 2.4, 11, x + 2.4, 15, 1), STEEL, 0.9)


def declaration(p: InkPen) -> None:
    """64 x 52: two pages and nine names, copied and put up on a wall."""
    for path, tone in (("M 4,8 L 30,5 L 32,45 L 6,48 Z", CREAM), ("M 34,6 L 60,9 L 57,49 L 31,46 Z", "#f7ecd0")):
        p.fill(path, tone, 1.5)
    p.line("M 9,14 L 26,12", INK, 1.8)
    p.line("M 39,13 L 55,15", INK, 1.4)
    for i in range(7):
        p.line(f"M 9,{19 + i * 3.6} L {27 - i % 3 * 4},{17 + i * 3.6}", "#6b5a4c", 0.8)
    for i in range(4):
        for x in (38, 48):
            y = 21 + i * 6.4 + (x - 38) * .1
            p.line(f"M {x},{y} c 1.6,-3 2.4,2 4,-0.6 c 1.4,-2 2,1.6 3,0.4", ("#33465f", INK, "#6b3a34")[(i + x) % 3], 1.0)
    p.line("M 42,46 c 2,-3 3,2 5,-0.6", "#8b8378", 1.0)
    for x, y in ((17, 7), (47, 8.4)):
        p.fill(oval(x, y, 2), BRASS, 0.9)


def keep_declaration(p: InkPen) -> None:
    """24 x 26: the first copy, folded. It has a boot mark on it."""
    p.fill("M 4,3 L 20,2 L 21.4,24 L 3,24.4 Z", CREAM, 1.3)
    p.line("M 3.6,13.4 L 20.8,12.8", CREAM_SHADE, 1.2)
    p.line("M 7,6.6 L 17,6", INK, 1.4)
    p.line("M 7,10 L 16,9.6 M 7,17 L 17,16.6 M 7,20 L 14,19.8", "#6b5a4c", 0.8)
    p.fill("M 12,13 C 16,11 20,15 19,20 C 16,22 12,19 12,13 Z", "#8b7a66", opacity=0.45)


def bed_oiler(p: InkPen) -> None:
    _bed(p, (SAGE, SAGE_LIT, SAGE_SHADE), (IRON, IRON_LIT, IRON_SHADE), False)


def scout_cot(p: InkPen) -> None:
    """108 x 74: Scout's cot: a carriage seat on wagon springs. A lead comes
    down from a meter on a post, and the lamp on it is lit."""
    _bar(p, "M 6,72 L 6,8", IRON, 3.4, IRON_LIT, 1.4)
    p.fill(box(1, 4, 25, 24, 3), BRASS, 1.6)
    p.fill(oval(13, 14, 7), CREAM, 1.2)
    p.line("M 13,14 L 17,10", RED, 1.5)
    p.line("M 4,6.8 L 21,6.8", BRASS_LIT, 1.2)
    p.fill(oval(19, 2.8, 2.6), CHARGE, 0.9)
    p.glow(19, 3, 11, CHARGE, 0.55)
    p.line("M 16,24 C 14,36 24,34 22,42", INK, 3.4)
    p.line("M 16,24 C 14,36 24,34 22,42", RED, 1.6)
    for x in (22, 86):
        p.line(f"M {x},64 c -8,-1.6 10,-3 0,-4.6 c -8,-1.6 10,-3 0,-4.6", INK, 3.6)
        p.line(f"M {x},64 c -8,-1.6 10,-3 0,-4.6 c -8,-1.6 10,-3 0,-4.6", STEEL_LIT, 1.7)
    p.fill(box(12, 64, 100, 71, 1.5), IRON, 1.6)
    p.line("M 15,66 L 97,66", IRON_LIT, 1.2)
    p.fill(box(8, 45, 105, 56, 5), RED, 1.7)
    p.line("M 13,48 L 100,48", RED_LIT, 1.8)
    for x in range(24, 100, 15):
        p.fill(oval(x, 51.6, 1.3), RED_SHADE)
    p.fill("M 12,45 C 10,38 16,36 24,36.6 C 33,37 35,40 34,45 Z", CREAM, 1.5)
    p.line("M 15.6,41 C 17,39 21,38.8 25,39.2", "#ffffff", 1.4)
    p.fill("M 100,56 C 104,50 107,42 104,34 C 101,30 97,33 98,38 L 97,46 Z", RED_SHADE, 1.6)
    # A folded blanket at the foot: someone thought that a robot could be cold.
    p.fill(box(70, 38, 97, 45, 2), BLUE, 1.4)
    p.line("M 73,40.4 L 94,40.4 M 73,43 L 94,43", BLUE_LIT, 1.1)


def rug(p: InkPen) -> None:
    """176 x 10: a rag rug, seen along the floor."""
    p.fill("M 6,2 L 170,2 L 175,9 L 1,9 Z", RED_SHADE, 1.3)
    p.line("M 6,4 L 171,4", CREAM_SHADE, 1.6)
    p.line("M 4,6.6 L 173,6.6", BLUE, 1.6)


def chalk_ring(p: InkPen) -> None:
    """150 x 118: Fia's slate: a ring with a piece cut out of it, turned
    through its positions. The broken ring is how she signs her work."""
    p.fill(box(1, 1, 149, 117, 2), OAK, 1.6)
    p.line("M 4,4 L 146,4", OAK_LIT, 1.3)
    p.fill(box(7, 7, 143, 111), "#2c3a3a", 1.2)

    def broken(x, y, r, turn, color, width):
        a0, a1 = turn + .45, turn + math.tau - .45
        p.line(f"M {x + r * math.cos(a0)},{y + r * math.sin(a0)} A {r},{r} 0 1 1 {x + r * math.cos(a1)},{y + r * math.sin(a1)}", color, width, 0.92)

    broken(52, 58, 34, -0.7, "#e9eee2", 2.4)
    broken(52, 58, 22, 1.4, "#9fd8cc", 1.8)
    p.line("M 52,58 L 78,36 M 52,58 L 52,18", "#e9eee2", 1.1, 0.8)
    p.fill(oval(52, 58, 2), "#e9eee2")
    for i in range(3):
        broken(112, 28 + i * 30, 9, i * 2.1, "#e9eee2", 1.7)
    p.line("M 98,28 l -6,0 M 98,58 l -6,0 M 98,88 l -6,0", "#e3b27c", 1.5)
    p.line("M 14,103 l 26,0 M 14,98 l 16,0", "#e9eee2", 1.1, 0.7)


def coat_pegs(p: InkPen) -> None:
    """96 x 84: a duster, a green coat and a hat on their pegs."""
    p.fill(box(1, 6, 95, 13, 1.5), OAK, 1.5)
    p.line("M 4,8 L 92,8", OAK_LIT, 1.1)
    p.fill("M 14,14 C 8,18 6,30 5,76 L 33,80 C 34,44 32,22 26,14 Z", "#c0a06e", 1.6)
    p.line("M 20,18 L 19,76 M 10,30 L 9,70", "#93733f", 1.5)
    p.line("M 12,24 C 10,34 9.6,48 9,64", "#e3c999", 1.4)
    p.fill("M 46,14 C 40,19 39,34 38,66 L 62,69 C 63,42 62,22 57,14 Z", "#4f7a4c", 1.6)
    p.line("M 52,18 L 51,64", "#335635", 1.5)
    p.line("M 44,24 C 42.4,34 42,44 41.6,56", "#7ea873", 1.4)
    p.fill("M 66,24 C 72,28 86,28 93,23 C 90,20 86,20 85,18 C 85,10 80,9 78,11 C 74,9 72,12 72,19 C 70,20 67,21 66,24 Z", OAK_SHADE, 1.5)
    p.line("M 73,19 L 84.6,18.4", RED_LIT, 1.8)


def keepsake_shelf(p: InkPen) -> None:
    """120 x 22: an empty shelf over the cot."""
    p.fill(box(1, 1, 119, 8, 1.5), OAK, 1.6)
    p.line("M 4,3.4 L 116,3.4", OAK_LIT, 1.4)
    for x in (16, 104):
        p.fill(f"M {x - 3},8 L {x + 3},8 L {x + 3},14 C {x + 3},19 {x - 3},21 {x - 3},21 Z", IRON, 1.3)


def keep_coal(p: InkPen) -> None:
    """22 x 18: a lump of the coal from Cinder Reach."""
    p.fill(poly([(2, 17), (3, 8), (9, 2), (17, 4), (20.6, 11), (19, 17)]), "#33313a", 1.4)
    p.fill(poly([(5, 9), (9.6, 4.4), (12, 8), (8, 12)]), "#6d6a78")
    p.fill(poly([(13, 7), (17, 6.4), (18, 11), (14, 12)]), "#4d4a57")


def keep_star(p: InkPen) -> None:
    """20 x 22: a deputy's tin star, for one day."""
    star = [(10 + (9 if i % 2 == 0 else 4) * math.sin(i * math.pi / 5), 11 - (9 if i % 2 == 0 else 4) * math.cos(i * math.pi / 5)) for i in range(10)]
    p.fill(poly(star), BRASS, 1.3)
    p.fill(oval(10, 11, 2.8), BRASS_LIT, 0.8)


def keep_card(p: InkPen) -> None:
    """20 x 24: a card from the table at the Wet Whistle, with a bite in it."""
    card = "M 5,2 L 18,4 L 15.6,22 L 2.6,20 C 7,18 6,14 3.6,13.4 Z"
    p.fill(card, "#fbf6e6", 1.3)
    p.fill("M 11.4,8 C 13.6,5.6 16,8.6 11,14 C 7.6,8.8 9.6,6 11.4,8 Z", RED)


def keep_damper(p: InkPen) -> None:
    """24 x 20: the rusted pin of the damper that hummed."""
    _bar(p, "M 4,15 L 20,5", "#a4552f", 5.0, "#d98a55", 1.4)
    p.line(oval(18.6, 6, 3.6), INK, 4.2)
    p.line(oval(18.6, 6, 3.6), STEEL, 2.0)


BED = (("approach", (54, 54)), ("pillow", (21, 21)), ("foot", (94, 24)))
COT = (("approach", (56, 74)), ("pillow", (22, 41)), ("foot", (94, 44)))

TARGETS = ink_targets({
    "workshop_wall_bay": ("Workshop Wall", 192, 528, shop_wall_bay, 2.0),
    "workshop_window_bay": ("Workshop Wall with a Window", 192, 528, shop_window_bay, 2.0),
    "workshop_column": ("Workshop Column", 24, 528, shop_column, 2.0),
    "workshop_window": ("Workshop Window", 132, 184, shop_window, 2.0),
    "workshop_pane": ("Window Glass", 116, 168, shop_pane, 2.0),
    "workshop_home_wall_bay": ("Loft Wall", 192, 496, home_wall_bay, 2.0),
    "workshop_home_window_bay": ("Loft Wall with a Window", 192, 496, home_window_bay, 2.0),
    "workshop_home_window": ("Loft Window", 92, 132, home_window),
    "workshop_home_pane": ("Window Glass", 76, 116, home_pane),
    "workshop_curtain": ("Curtain", 36, 142, curtain),
    "workshop_loft_edge": ("Loft", 192, 34, loft_edge, 2.0),
    "workshop_stair": ("Workshop Stair", RUN, RISE + RAIL, stair, 2.0),
    "workshop_gantry": ("Workshop Gantry", 352, 40, gantry, 2.0),
    "workshop_bracket_shelf": ("Shelf", 160, 36, bracket_shelf),
    "workshop_oiler_bench": ("Oiler's Bench", 168, 92, oiler_bench),
    "workshop_fia_bench": ("Fia's Bench", 176, 96, fia_bench),
    "workshop_tools_oiler": ("Tools", 112, 72, tool_wall((1, 0, 2, 4, 0), False)),
    "workshop_tools_fia": ("Tools", 112, 72, tool_wall((3, 0, 0, 1), True)),
    "workshop_hoist_pump": ("Carriage Pump", 96, 286, hoist_pump),
    "workshop_parts_shelf": ("Parts Shelf", 128, 176, parts_shelf),
    "workshop_stove": ("Workshop Stove", 40, 526, shop_stove, 4.0),
    "workshop_pendant_lamp": ("Workshop Lamp", 56, 240, pendant_lamp),
    "workshop_street_door": ("Workshop Door", 96, 132, street_door),
    "workshop_bay_door": ("Loading Bay", 116, 140, bay_door),
    "workshop_range": ("Kitchen Range", 60, 496, kitchen_range, 4.0),
    "workshop_dresser": ("Dresser", 104, 164, dresser),
    "workshop_plates": ("Plates", 84, 27, plates),
    "workshop_mugs": ("Mugs", 84, 24, mugs),
    "workshop_supper_table": ("Supper Table", 92, 30, supper_table),
    "workshop_supper": ("Supper", 120, 26, supper),
    "workshop_bed_fia": ("Fia's Bed", 108, 54, bed_fia, 3.0, BED),
    "workshop_bed_oiler": ("Oiler's Bed", 108, 54, bed_oiler, 3.0, BED),
    "workshop_scout_cot": ("Scout's Cot", 108, 74, scout_cot, 3.0, COT),
    "workshop_rug": ("Rag Rug", 176, 10, rug),
    "workshop_chalk_ring": ("Fia's Slate", 150, 118, chalk_ring),
    "workshop_coat_pegs": ("Coat Pegs", 96, 84, coat_pegs),
    "workshop_keepsake_shelf": ("Shelf", 120, 22, keepsake_shelf),
    "workshop_keep_coal": ("Coal from Cinder Reach", 22, 18, keep_coal),
    "workshop_keep_star": ("Tin Star", 20, 22, keep_star),
    "workshop_keep_card": ("Card from the Whistle", 20, 24, keep_card),
    "workshop_keep_declaration": ("Galwah's Declaration", 24, 26, keep_declaration),
    "workshop_bed_galwah": ("Galwah in Bed", 108, 74, bed_galwah),
    "workshop_sandbag": ("A Sandbag on a Rope", 44, 104, sandbag),
    "workshop_sandbag_split": ("Half a Sandbag", 44, 104, sandbag_split),
    "workshop_sovereign": ("Oiler's Controller", 42, 34, sovereign),
    "workshop_doctor_case": ("The Doctor's Case", 44, 32, doctor_case),
    "frontier_declaration": ("Copies of the Declaration", 64, 52, declaration),
    "workshop_keep_damper": ("Damper Pin", 24, 20, keep_damper),
})

__all__ = ["TARGETS"]
