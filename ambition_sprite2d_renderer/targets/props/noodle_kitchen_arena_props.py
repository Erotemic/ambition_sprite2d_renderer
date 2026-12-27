"""Draw the Kitchen Arena of Brothlehem: the hall, its gallery and its stove,
and the parts that move in a contest (`rhai/kitchen_arena.rhai`).

The coordinates are the room's (`noodle_village/make_specs.py`,
``kitchen_arena``). The colours are those of the curry house next door, with
the red and the gold of a stage.
"""

import math

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box
from ._toon_pen import blend, box as rect, oval, path, poly

W, H = 1360, 672
FLOOR = 592
#: The gallery where the metal cooks sit, and the steps up to it.
GALLERY = (496, 1080, FLOOR - 288)
STEPS = ((312, 392, FLOOR - 72), (368, 448, FLOOR - 144), (416, 496, FLOOR - 216),
         (1184, 1264, FLOOR - 72), (1128, 1208, FLOOR - 144), (1080, 1160, FLOOR - 216))
DAIS = (128, 288, FLOOR - 48)
STOVE_X = 788
DIAL = (900, FLOOR - 118)
#: The score gauge, on the wall west of the stage. A full score climbs 288.
GAUGE = (372, 44, 446, 360)

WALNUT = (75, 50, 49)
WOOD = (145, 91, 59)
GOLD = (233, 181, 104)
CREAM = (248, 217, 153)
PALE = (255, 240, 205)
RED = (164, 47, 45)
DEEP = (112, 28, 36)
STEEL = (126, 138, 146)
STEEL_DARK = (72, 80, 90)
STEEL_LIGHT = (186, 197, 202)
GREEN = (126, 182, 90)
#: The four metals of the cooks, west to east: iron, aluminium, gold, titanium.
METALS = ((107, 114, 123), (195, 206, 214), (226, 168, 46), (89, 97, 111))


#: The ink of the hall, the wall behind it, and its timber. The wall is dull and
#: has no contour, so that the walks and the people are seen first.
INK = (44, 24, 34)
WALL, WALL_MARK, WALL_LOW = (142, 84, 76), (156, 97, 84), (122, 70, 68)
TIMBER, TIMBER_DARK, TIMBER_LIGHT = (134, 82, 56), (92, 54, 46), (182, 120, 78)
VELVET, VELVET_DARK, VELVET_LIGHT = (176, 48, 50), (118, 28, 42), (214, 86, 72)
BRASS, BRASS_DARK, BRASS_LIGHT = (236, 180, 84), (176, 112, 52), (255, 226, 150)
COPPER, COPPER_DARK, COPPER_LIGHT = (206, 124, 74), (142, 74, 58), (246, 178, 118)


def T(draw):
    return TL.loop(lambda p, _t=0.0: draw(p), INK)


def plank(p, left, right, top, deep=12, nose=True):
    """The edge of a walk: thick boards end on, under a line of brass."""
    def ends():
        for n in range(1, int((right - left) // 30) + 1):
            x = left + n * 30
            p.line(f"M {x},{top + 3} L {x},{top + deep}", 1.4, TIMBER_DARK)
    p.shape(rect(left, top, right, top + deep, 2), TIMBER, ink=2.2, shade=(0, 4), lit=0, marks=ends, dark=TIMBER_DARK)
    if nose:
        p.shape(rect(left - 1, top, right + 1, top + 4.2, 1.6), BRASS, ink=1.6, shade=0, lit=0)


def leg(p, x, top, foot, wide=9):
    p.shape(rect(x - wide / 2, top, x + wide / 2, foot), TIMBER, ink=2, shade=(3, 0), lit=0, dark=TIMBER_DARK)
    p.shape(rect(x - wide / 2 - 2, foot - 7, x + wide / 2 + 2, foot, 1.5), TIMBER_DARK, ink=1.8, shade=0, lit=0)


def bench(p, x0, x1, y):
    """One step of the way up: a tall kitchen bench, braced like a trestle."""
    a, b = x0 + 12, x1 - 12
    for u, v in ((a, b), (b, a)):
        p.line(f"M {u},{y + 22} L {v},{min(FLOOR - 12, y + 92)}", 6.4)
        p.line(f"M {u},{y + 22} L {v},{min(FLOOR - 12, y + 92)}", 3, TIMBER_DARK)
    leg(p, a, y + 10, FLOOR)
    leg(p, b, y + 10, FLOOR)
    plank(p, x0, x1, y)


def drape(p, x0, x1, top, bottom, folds):
    """A drawn curtain, with the dark of each fold."""
    step = (x1 - x0) / folds

    def creases():
        for n in range(folds):
            a = x0 + n * step
            p.fill(poly([(a, top), (a + step * .34, top), (a + step * .26, bottom), (a, bottom)]), VELVET_DARK)
            p.fill(poly([(a + step * .60, top), (a + step * .74, top), (a + step * .72, bottom), (a + step * .62, bottom)]), VELVET_LIGHT)
    hem = " ".join(f"Q {x1 - (n + .5) * step},{bottom + 6} {x1 - (n + 1) * step},{bottom}" for n in range(folds))
    p.shape(f"M {x0},{top} L {x1},{top} L {x1},{bottom} {hem} Z", VELVET, ink=2, shade=0, lit=0, marks=creases)


def swags(p, x0, x1, top, drops):
    """The swags along the top of the stage, with a brass fringe."""
    step = (x1 - x0) / drops
    for n in range(drops):
        a, b = x0 + n * step, x0 + (n + 1) * step
        m = (a + b) / 2

        def folds():
            for k in (.34, .62):
                p.line(f"M {a + 6},{top} Q {m},{top + 74 * k} {b - 6},{top}", 2.6, VELVET_DARK)
        p.shape(f"M {a - 3},{top} Q {m},{top + 84} {b + 3},{top} Z", BRASS, ink=2.2, shade=0, lit=0)
        p.shape(f"M {a},{top} Q {m},{top + 71} {b},{top} Z", VELVET, ink=1.4, shade=(0, 5), lit=0, marks=folds, dark=VELVET_DARK)
        p.shape(f"M {a - 5},{top} L {a + 5},{top} L {a + 3},{top + 22} L {a - 3},{top + 22} Z", BRASS, ink=1.8, shade=(2, 0), lit=0, dark=BRASS_DARK)
    p.shape(rect(x0 - 4, top - 14, x1 + 4, top + 5, 3), TIMBER, ink=2.4, shade=(0, 5), lit=(0, 2), dark=TIMBER_DARK, light=TIMBER_LIGHT)


def hung(p, x, top, what):
    """A tool of the kitchen on its hook, from the beam over the door."""
    p.line(f"M {x},{top - 10} L {x},{top}", 2.4)
    if what == "ladle":
        p.shape(rect(x - 2.4, top, x + 2.4, top + 50, 2), STEEL_LIGHT, ink=1.8, shade=(2, 0), lit=0, dark=STEEL)
        p.shape(f"M {x - 14},{top + 48} L {x + 14},{top + 48} Q {x + 12},{top + 66} {x},{top + 66} Q {x - 12},{top + 66} {x - 14},{top + 48} Z", STEEL, ink=2, shade=(5, 3), lit=0, dark=STEEL_DARK)
    elif what == "pan":
        p.shape(rect(x - 3, top, x + 3, top + 32, 2), TIMBER, ink=1.8, shade=0, lit=0)
        p.shape(oval(x, top + 52, 23, 23), (82, 74, 86), ink=2.2, shade=(4, 4), lit=0, dark=(58, 50, 64))
        p.shape(oval(x, top + 52, 16, 16), (108, 98, 112), ink=1.4, shade=0, lit=(3, 3), light=(140, 130, 142))
    elif what == "cleaver":
        p.shape(rect(x - 3.4, top, x + 3.4, top + 24, 2), TIMBER, ink=1.8, shade=0, lit=0)
        p.shape(poly([(x - 5, top + 24), (x + 17, top + 26), (x + 17, top + 62), (x - 5, top + 62)]), STEEL_LIGHT, ink=2, shade=(0, 0), lit=0)
        p.fill(poly([(x + 11, top + 27), (x + 16, top + 27), (x + 16, top + 61), (x + 11, top + 61)]), (232, 240, 242))
    elif what == "sieve":
        p.shape(rect(x - 2.4, top, x + 2.4, top + 34, 2), TIMBER, ink=1.8, shade=0, lit=0)
        p.shape(oval(x, top + 50, 17, 17), BRASS, ink=2.2, shade=0, lit=0, dark=BRASS_DARK)
        p.shape(oval(x, top + 50, 12, 12), WALL_LOW, ink=1.4, shade=0, lit=0,
                marks=lambda: [p.line(d, 1.1, BRASS_LIGHT) for k in range(-10, 11, 5) for d in (f"M {x + k},{top + 36} L {x + k},{top + 64}", f"M {x - 14},{top + 50 + k} L {x + 14},{top + 50 + k}")])
    elif what == "chillies":
        for n in range(6):
            s = -1 if n % 2 else 1
            y = top + 6 + n * 9
            p.shape(f"M {x},{y} Q {x + s * 13},{y + 2} {x + s * 11},{y + 17} Q {x + s * 4},{y + 11} {x},{y + 5} Z", VELVET, ink=1.6, shade=0, lit=(0, 1.6), light=VELVET_LIGHT)
        p.line(f"M {x},{top} L {x},{top + 60}", 2, (92, 116, 70))


def crest(p, x, y, r, metal):
    """A medallion: a bowl and two chopsticks, struck in the metal."""
    dark = blend(metal, INK, .62)
    p.shape(oval(x, y, r, r), BRASS, ink=2.2, shade=(2, 2), lit=0, dark=BRASS_DARK)
    p.shape(oval(x, y, r * .82, r * .82), metal, ink=1.6, shade=(3, 3), lit=(2.4, 2.4), dark=blend(metal, INK, .3), light=blend(metal, (255, 255, 255), .5))
    k = r / 25
    for a, b in (((-4, 0), (5, -15)), ((2, 0), (11, -13))):
        p.line(f"M {x + a[0] * k},{y + a[1] * k} L {x + b[0] * k},{y + b[1] * k}", 2.4 * k, dark)
    p.fill(f"M {x - 13 * k},{y} L {x + 13 * k},{y} Q {x + 11 * k},{y + 12 * k} {x},{y + 12 * k} Q {x - 11 * k},{y + 12 * k} {x - 13 * k},{y} Z", dark)


def hall(p):
    left, right, deck = GALLERY
    # The wall: painted plaster with a small pattern of bowls, over tile.
    p.fill(rect(16, 32, W - 16, FLOOR), WALL)
    for row, y in enumerate(range(92, FLOOR - 130, 44)):
        for n in range(-1, 25):
            x = 44 + n * 56 + (28 if row % 2 else 0)
            if 24 < x < W - 24:
                p.fill(f"M {x - 7},{y} L {x + 7},{y} Q {x + 6},{y + 7} {x},{y + 7} Q {x - 6},{y + 7} {x - 7},{y} Z", WALL_MARK)
                p.line(f"M {x - 5},{y - 3} Q {x - 2.5},{y - 6} {x},{y - 3} Q {x + 2.5},{y} {x + 5},{y - 3}", 1.4, WALL_MARK)
    p.fill(rect(16, 32, W - 16, 62), WALL_LOW)
    tile, grout = (190, 158, 134), (142, 106, 98)
    p.fill(rect(16, FLOOR - 120, W - 16, FLOOR), grout)
    rows = {tile: [], (176, 142, 122): [], (106, 128, 116): []}
    for r, y in enumerate(range(FLOOR - 118, FLOOR - 12, 26)):
        for n in range(-1, 52):
            x = 16 + n * 26 + (13 if r % 2 else 0)
            a, b = max(17, x + 1), min(W - 17, x + 25)
            if b - a > 3:
                rows[(106, 128, 116) if r == 1 and n % 4 == 0 else (176, 142, 122) if (n * 7 + r * 3) % 5 == 0 else tile].append(rect(a, y, b, y + 24, 2) if b - a > 6 else rect(a, y, b, y + 24))
    for tone, cells in rows.items():
        p.fill(" ".join(cells), tone)
    p.shape(rect(12, FLOOR - 126, W - 12, FLOOR - 117), TIMBER, ink=1.8, shade=(0, 3), lit=0, dark=TIMBER_DARK)
    p.shape(rect(12, FLOOR - 12, W - 12, FLOOR + 4), TIMBER_DARK, ink=1.8, shade=0, lit=(0, 2), light=TIMBER)
    # The beam under the ceiling, and what hangs from it.
    p.shape(rect(10, 40, W - 10, 60), TIMBER, ink=2.4, shade=(0, 6), lit=(0, 2), dark=TIMBER_DARK, light=TIMBER_LIGHT)
    for x, what in ((50, "chillies"), (118, "pan"), (166, "ladle"), (204, "cleaver"), (240, "sieve"), (1150, "chillies"), (1248, "ladle"), (1286, "sieve")):
        hung(p, x, 72, what)
    # The way out.
    p.shape(f"M 21,{FLOOR} L 21,{FLOOR - 100} Q 21,{FLOOR - 142} 63.5,{FLOOR - 142} Q 106,{FLOOR - 142} 106,{FLOOR - 100} L 106,{FLOOR} Z", TIMBER_DARK, ink=2.4, shade=0, lit=(3, 3), light=TIMBER)
    # The stage of the judges: its frame, its back and its curtains.
    p.shape(rect(left - 24, 76, right + 24, deck + 6), TIMBER, ink=2.6, shade=(6, 0), lit=(3, 0), dark=TIMBER_DARK, light=TIMBER_LIGHT)

    def rays():
        for n in range(15):
            a, b = math.pi + n * math.pi / 15, math.pi + (n + .5) * math.pi / 15
            p.fill(poly([(788, deck + 20), (788 + 420 * math.cos(a), deck + 20 + 420 * math.sin(a)), (788 + 420 * math.cos(b), deck + 20 + 420 * math.sin(b))]), (104, 38, 48))
    p.shape(rect(left - 12, 86, right + 12, deck), (88, 30, 42), ink=2, shade=0, lit=0, marks=rays)
    drape(p, left - 12, left + 34, 86, deck - 2, 3)
    drape(p, right - 34, right + 12, 86, deck - 2, 3)
    swags(p, left - 24, right + 24, 76, 8)
    for x, metal in zip((560, 668, 776, 884), METALS):
        crest(p, x, 160, 25, metal)
    # The posts under the gallery, with their brackets.
    for x in (left + 12, 646, 942, right - 12):
        for s in ((1,) if x < left + 20 else (-1,) if x > right - 20 else (-1, 1)):
            p.shape(f"M {x + s * 5},{deck + 46} L {x + s * 34},{deck + 46} Q {x + s * 10},{deck + 56} {x + s * 5},{deck + 84} Z", TIMBER_DARK, ink=2, shade=0, lit=0)
        leg(p, x, deck + 12, FLOOR, 13)
    # The front of the gallery: velvet, and a brass fringe in points.
    n = 20
    step = (right - left) / n
    points = " ".join(f"L {right - (k + .5) * step},{deck + 54} L {right - (k + 1) * step},{deck + 40}" for k in range(n))
    p.shape(f"M {left},{deck + 8} L {right},{deck + 8} L {right},{deck + 40} {points} Z", BRASS, ink=2.2, shade=0, lit=0)

    def pleats():
        for k in range(n):
            p.fill(rect(left + k * step, deck + 8, left + k * step + 9, deck + 40), VELVET_DARK)
    p.shape(rect(left, deck + 8, right, deck + 38), VELVET, ink=1.8, shade=0, lit=0, marks=pleats)
    plank(p, left, right, deck)
    # The rival's counter, at the east end of the gallery: a steel bench with a
    # drawer, a board, and a radish that is half cut.
    top = deck - 34
    for x in (1012, 1066):
        p.shape(rect(x - 3, top + 4, x + 3, deck), STEEL_DARK, ink=1.8, shade=0, lit=0)
    p.shape(rect(1010, top + 5, 1068, top + 19), STEEL, ink=2, shade=(0, 4), lit=0, dark=STEEL_DARK)
    p.shape(rect(1031, top + 9, 1047, top + 13, 1.5), STEEL_LIGHT, ink=1.4, shade=0, lit=0)
    p.shape(rect(1011, deck - 9, 1067, deck - 4), STEEL, ink=1.8, shade=0, lit=0)
    p.shape(rect(1003, top, 1075, top + 6, 2), STEEL_LIGHT, ink=2.2, shade=(0, 2), lit=0, dark=STEEL)
    p.shape(rect(1016, top - 4, 1052, top, 1), TIMBER_LIGHT, ink=1.6, shade=0, lit=0)
    p.shape(rect(1021, top - 12, 1037, top - 4, 3.6), PALE, ink=1.6, shade=(0, 2), lit=0)
    for x in (1041, 1046):
        p.shape(oval(x, top - 6.4, 2, 3), PALE, ink=1.2, shade=0, lit=0)
    # The way up, on both sides.
    for x0, x1, y in sorted(STEPS, key=lambda step: step[2]):
        bench(p, x0, x1, y)
    # The place of the chairman.
    x0, x1, y = DAIS
    drape(p, x0, x1, y + 8, FLOOR - 6, 8)
    p.shape(rect(x0, FLOOR - 8, x1, FLOOR, 1), BRASS, ink=1.8, shade=(0, 3), lit=0, dark=BRASS_DARK)
    plank(p, x0, x1, y)
    p.shape(oval(208, 420, 63, 63), BRASS, ink=2.6, shade=(5, 5), lit=(3, 3), dark=BRASS_DARK, light=BRASS_LIGHT)

    def sun():
        for k in range(12):
            a = k * math.tau / 12
            p.line(path([(208 + r * math.cos(a + .10 * math.sin(r / 5)), 420 + r * math.sin(a + .10 * math.sin(r / 5))) for r in range(20, 53, 4)]), 4, BRASS)
    p.shape(oval(208, 420, 53, 53), VELVET_DARK, ink=2, shade=0, lit=0, marks=sun)
    # The score gauge: a dark glass in a frame, with brass at its ends.
    gx0, gy0, gx1, gy1 = GAUGE
    p.shape(rect(gx0, gy0, gx1, gy1, 5), TIMBER, ink=2.6, shade=(5, 0), lit=(3, 0), dark=TIMBER_DARK, light=TIMBER_LIGHT)
    p.shape(rect(gx0 + 9, gy0 + 9, gx1 - 9, gy1 - 9, 3), (58, 38, 50), ink=2, shade=0, lit=0,
            marks=lambda: p.fill(rect(gx0 + 13, gy0 + 9, gx0 + 18, gy1 - 9), (86, 60, 72)))
    for y in (gy0 + 1, gy1 - 13):
        p.shape(rect(gx0 - 4, y, gx1 + 4, y + 12, 3), BRASS, ink=2.2, shade=(0, 4), lit=(0, 2), dark=BRASS_DARK, light=BRASS_LIGHT)
    for k in range(9):
        y = gy1 - 14 - k * 36
        inset = 25 if k % 2 == 0 else 31
        p.line(f"M {gx0 + inset},{y} L {gx1 - inset},{y}", 3 if k % 2 == 0 else 2.2, PALE if k % 2 == 0 else BRASS)


def stove(p):
    """The great stove of the arena, and the pot on it. The fire is the
    engine's (`ignition_looks.ron`), in the mouth under the pot."""
    x, top = STOVE_X, FLOOR - 74
    iron, iron_dark, iron_light = (96, 96, 112), (66, 62, 80), (142, 146, 158)
    for side in (-70, 70):
        p.shape(rect(x + side - 7, FLOOR - 10, x + side + 7, FLOOR, 2), iron_dark, ink=2, shade=0, lit=0)
    p.shape(rect(x - 82, top + 2, x + 82, FLOOR - 5, 6), iron, ink=2.8, shade=(8, 5), lit=(3, 0), dark=iron_dark, light=iron_light)
    p.shape(f"M {x - 57},{FLOOR - 6} L {x - 57},{top + 52} Q {x - 55},{top + 10} {x},{top + 9} Q {x + 55},{top + 10} {x + 57},{top + 52} L {x + 57},{FLOOR - 6} Z", BRASS, ink=2.2, shade=(4, 3), lit=0, dark=BRASS_DARK)
    p.shape(f"M {x - 50},{FLOOR - 7} L {x - 50},{top + 54} Q {x - 48},{top + 17} {x},{top + 16} Q {x + 48},{top + 17} {x + 50},{top + 54} L {x + 50},{FLOOR - 7} Z", (38, 24, 30), ink=2, shade=0, lit=0)
    for i in range(6):
        bx = x - 41 + i * 16.6
        p.shape(rect(bx - 2, FLOOR - 17, bx + 2, FLOOR - 7), iron, ink=1.4, shade=0, lit=0)
    for side in (-69, 69):
        p.shape(oval(x + side, top + 24, 6, 6), BRASS, ink=1.8, shade=(2, 2), lit=0, dark=BRASS_DARK)
        for y in (top + 42, top + 52):
            p.line(f"M {x + side - 6},{y} L {x + side + 6},{y}", 2.4, iron_dark)
    p.shape(rect(x - 86, top - 1, x + 86, top + 8, 2.5), iron_light, ink=2.4, shade=(0, 4), lit=0, dark=iron)
    # The pot.
    for side in (-1, 1):
        p.line(f"M {x + side * 53},{top - 58} Q {x + side * 73},{top - 60} {x + side * 70},{top - 46} Q {x + side * 66},{top - 36} {x + side * 52},{top - 40}", 8.6)
        p.line(f"M {x + side * 53},{top - 58} Q {x + side * 73},{top - 60} {x + side * 70},{top - 46} Q {x + side * 66},{top - 36} {x + side * 52},{top - 40}", 4.6, COPPER_DARK)

    def shine():
        p.fill(poly([(x - 48, top - 74), (x - 37, top - 74), (x - 35, top), (x - 44, top)]), COPPER_LIGHT)
        p.fill(poly([(x - 32, top - 74), (x - 29, top - 74), (x - 28, top), (x - 30, top)]), COPPER_LIGHT)
        for k in range(5):
            p.fill(oval(x - 40 + k * 20, top - 6, 2, 2), COPPER_DARK)
    p.shape(f"M {x - 58},{top - 72} L {x + 58},{top - 72} L {x + 54},{top - 8} Q {x + 53},{top - 1} {x + 45},{top - 1} L {x - 45},{top - 1} Q {x - 53},{top - 1} {x - 54},{top - 8} Z",
            COPPER, ink=2.8, shade=(12, 4), lit=0, marks=shine, dark=COPPER_DARK)
    p.shape(rect(x - 63, top - 79, x + 63, top - 69, 4), COPPER_LIGHT, ink=2.4, shade=(0, 4), lit=0, dark=COPPER)
    p.shape(oval(x, top - 35, 18, 18), BRASS, ink=2, shade=(2, 2), lit=0, dark=BRASS_DARK)
    p.shape(oval(x, top - 35, 13.4, 13.4), COPPER_DARK, ink=1.4, shade=0, lit=0)
    for y in (top - 38, top - 31):
        p.line(f"M {x - 8},{y} Q {x - 4},{y - 5} {x},{y} Q {x + 4},{y + 5} {x + 8},{y}", 2.6, PALE)


def dial(p):
    """The dial of the stove. The good heat is the green part of its arc."""
    x, y = DIAL
    p.shape(rect(x - 5, y + 30, x + 5, FLOOR - 4), BRASS, ink=2.2, shade=(3, 0), lit=0, dark=BRASS_DARK)
    p.shape(rect(x - 13, FLOOR - 8, x + 13, FLOOR, 2), TIMBER, ink=2.2, shade=(0, 3), lit=0, dark=TIMBER_DARK)
    p.shape(oval(x, y, 37, 37), BRASS, ink=2.6, shade=(3, 3), lit=(2, 2), dark=BRASS_DARK, light=BRASS_LIGHT)
    p.shape(oval(x, y, 30, 30), PALE, ink=1.8, shade=0, lit=0)
    at = lambda r, a: (x + r * math.sin(math.radians(a)), y - r * math.cos(math.radians(a)))

    def arc(a0, a1, colour):
        turn = [a0 + (a1 - a0) * i / 14 for i in range(15)]
        p.shape(poly([at(28, a) for a in turn] + [at(17, a) for a in reversed(turn)]), colour, ink=1.4, shade=0, lit=0)
    arc(-120, -15, (112, 166, 194))
    arc(-15, 45, GREEN)
    arc(45, 120, (216, 86, 56))


def needle(c, kit):
    """It turns round the middle of what is drawn, so the rim of the glass is
    drawn with it: the rim is the same at each angle."""
    c.put(c.mask(lambda p: p.ellipse(32, 32, 30, 30)) * (1 - c.mask(lambda p: p.ellipse(32, 32, 28.5, 28.5))), GOLD)
    c.put(c.mask(lambda p: p.poly([(28.5, 32), (32, 4), (35.5, 32)])), DEEP)
    c.put(c.mask(lambda p: p.ellipse(32, 32, 6, 6)), WALNUT)
    c.put(c.mask(lambda p: p.ellipse(32, 32, 3, 3)), GOLD)


def marker(color, right):
    """A pointer of the score gauge: Scout's comes from the west side."""
    def draw(c, kit):
        pts = [(2, 3), (18, 3), (30, 12), (18, 21), (2, 21)]
        inner = [(5, 6), (17, 6), (25, 12), (17, 18), (5, 18)]
        if right:
            pts, inner = [[(32 - x, y) for x, y in side] for side in (pts, inner)]
        c.put(c.mask(lambda p: p.poly(pts)), WALNUT)
        c.put(c.mask(lambda p: p.poly(inner)), color)
    return draw


def timer(c, kit):
    """One long noodle over a rail: it is drawn up as the time goes."""
    c.put(c.mask(lambda p: p.line([(10 + 3.2 * math.sin(y / 11), y) for y in range(4, 236, 4)], 6.5)), (176, 128, 70))
    c.put(c.mask(lambda p: p.line([(10 + 3.2 * math.sin(y / 11), y) for y in range(4, 236, 4)], 4.4)), CREAM)
    c.put(c.mask(lambda p: p.line([(9 + 3.2 * math.sin(y / 11), y) for y in range(6, 234, 4)], 1.4)), PALE)


def timer_box(p):
    """The box that takes the noodle up."""
    p.shape(rect(3, 3, 57, 33, 5), VELVET, ink=2.6, shade=(0, 5), lit=(2, 2), dark=VELVET_DARK, light=VELVET_LIGHT)
    p.shape(oval(30, 18, 11, 11), BRASS, ink=2, shade=0, lit=0)
    p.shape(oval(30, 18, 8, 8), PALE, ink=1.4, shade=0, lit=0)
    p.line("M 30,12.6 L 30,18 L 34,20", 2)
    for x in (10, 50):
        p.shape(oval(x, 18, 3, 3), BRASS, ink=1.4, shade=0, lit=0)


def lamp(p):
    """A judge is ready for a bowl: a paper lantern, lit."""
    p.fill(oval(24, 26, 22, 22), CREAM, .28)
    p.line("M 24,0 L 24,12", 2)

    def ribs():
        p.fill(oval(24, 26, 8.4, 13), PALE)
        for x in (-9, 0, 9):
            p.line(f"M 24,13 Q {24 + x * 1.7},26 24,39", 1.2, BRASS_DARK)
    p.shape(oval(24, 26, 14.4, 13), BRASS_LIGHT, ink=2, shade=0, lit=0, marks=ribs)
    for y in (11, 37):
        p.shape(rect(16.5, y, 31.5, y + 4.4, 1.4), VELVET, ink=1.6, shade=0, lit=0)


def bowl(c, kit, t):
    """The dish: a bowl of udon, with steam."""
    c.put(c.mask(lambda p: p.poly([(4, 22), (44, 22), (38, 35), (32, 40), (16, 40), (10, 35)])), WALNUT)
    c.put(c.mask(lambda p: p.poly([(7, 24), (41, 24), (36, 34), (31, 38), (17, 38), (12, 34)])), RED)
    c.put(c.mask(box(9, 28, 39, 30)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(24, 22, 19, 6)), WOOD)
    for x in (13, 20, 27, 34):
        c.put(c.mask(lambda p: p.line([(x - 5, 22), (x - 1, 18), (x + 3, 22)], 2.6)), PALE)
    c.put(c.mask(lambda p: p.ellipse(31, 19, 5, 3.4)), (236, 120, 120))

    def steam(pen, t):
        for x, start in ((17, 0.0), (28, .43)):
            TL.smoke(pen, (t + start) % 1, (x, 16), (2.5, -14), (1.4, 2.6), count=4, look=((150, 126, 112), PALE), ink=.7, seed=int(x), wobble=.18)

    TL.loop(steam)(c, kit, t)


def entrance(p):
    """The way in from the market: a red gate with a copper pot over the door."""
    p.shape(rect(10, 60, 150, 224), VELVET, ink=2.6, shade=(6, 0), lit=0, dark=VELVET_DARK,
            marks=lambda: [p.fill(rect(30 + k * 18, 60, 36 + k * 18, 224), VELVET_DARK) for k in range(6)])
    for x in (20, 140):
        p.shape(rect(x - 9, 60, x + 9, 224, 2), TIMBER, ink=2.4, shade=(4, 0), lit=(2, 0), dark=TIMBER_DARK, light=TIMBER_LIGHT)
        for y in (74, 210):
            p.shape(rect(x - 11, y, x + 11, y + 9, 2), BRASS, ink=1.8, shade=(0, 3), lit=0, dark=BRASS_DARK)
    p.shape("M 44,224 L 44,148 Q 44,112 80,112 Q 116,112 116,148 L 116,224 Z", TIMBER_DARK, ink=2.4, shade=0, lit=(3, 3), light=TIMBER)

    def tiles():
        for k in range(1, 9):
            p.line(f"M {80 + (k - 4.5) * 8},30 L {80 + (k - 4.5) * 19},66", 2, VELVET_DARK)
    p.shape("M 1,66 Q 40,56 62,28 L 98,28 Q 120,56 159,66 L 156,75 Q 80,62 4,75 Z", VELVET, ink=2.8, shade=(0, 6), lit=(2, 3), marks=tiles, dark=VELVET_DARK, light=VELVET_LIGHT)
    p.shape(rect(58, 22, 102, 31, 3), BRASS, ink=2.2, shade=(0, 3), lit=0, dark=BRASS_DARK)
    crest(p, 80, 88, 20, COPPER)


def fritter(state):
    """A falafel in the oil: raw, golden, or burnt. The state has to read from
    across the room, so the golden one has a ring of light."""
    crust, light, dark = {"raw": ((200, 188, 130), (230, 220, 168), (150, 138, 92)),
                          "gold": ((232, 152, 44), (255, 214, 104), (170, 94, 36)),
                          "burnt": ((66, 50, 50), (104, 84, 78), (40, 30, 34))}[state]

    def draw(p):
        if state == "gold":
            p.line(oval(24, 25, 19.6, 17.2), 2.4, PALE)
        n = 12
        edge = [(24 + (14.6 + .5 * (-1) ** k) * math.cos(k * math.tau / n), 25.6 + (13.4 + .5 * (-1) ** k) * math.sin(k * math.tau / n)) for k in range(n)]

        def crumbs():
            for x, y, r in ((18, 20, 3.2), (27, 18, 2.4), (31, 25, 2.8), (22, 28, 2.6), (29, 32, 2.0), (16, 29, 1.8)):
                p.fill(oval(x + .8, y + 1.2, r, r * .8), dark)
                p.fill(oval(x, y, r, r * .74), light)
        p.shape(path(edge, close=True), crust, ink=2, shade=(3, 3), lit=0, marks=crumbs, dark=dark)
        if state == "burnt":
            for x, h in ((17, 0), (25, 3), (32, 1)):
                d = f"M {x},{11 - h} L {x + 3},{7 - h} L {x},{3.4}"
                p.line(d, 3.4)
                p.line(d, 1.6, (150, 142, 146))
    return T(draw)


def gold_leaf(c, kit):
    """A leaf of gold, curled as it falls."""
    c.put(c.mask(lambda p: p.poly([(3, 12), (12, 3), (25, 6), (29, 16), (19, 25), (7, 22)])), (150, 92, 30))
    c.put(c.mask(lambda p: p.poly([(5, 12), (13, 5), (24, 8), (26, 16), (18, 22), (8, 20)])), (246, 194, 62))
    c.put(c.mask(lambda p: p.poly([(8, 12), (14, 7), (22, 9), (13, 17)])), (255, 236, 150))
    c.put(c.mask(lambda p: p.line([(11, 19), (17, 14), (24, 13)], 1.4)), (190, 128, 36))


def soot(c, kit):
    """A flake of burnt crust: it has a red edge, so it does not look like gold."""
    c.put(c.mask(lambda p: p.poly([(4, 10), (11, 3), (17, 7), (26, 5), (28, 15), (22, 25), (13, 21), (6, 24)])), (206, 62, 44))
    c.put(c.mask(lambda p: p.poly([(6, 11), (12, 6), (17, 10), (24, 8), (25, 15), (21, 22), (13, 18), (8, 21)])), (40, 32, 36))
    c.put(c.mask(lambda p: p.line([(10, 12), (15, 14), (21, 12)], 1.6)), (92, 78, 80))


def post(p):
    """A post for pulled noodles, with a peg on each side."""
    p.shape(rect(5, 169, 39, 179, 2), TIMBER_DARK, ink=2.2, shade=0, lit=(0, 2), light=TIMBER)
    p.shape(rect(15.5, 10, 28.5, 172), TIMBER, ink=2.2, shade=(4, 0), lit=(2, 0), dark=TIMBER_DARK, light=TIMBER_LIGHT)
    for y in (24, 158):
        p.shape(rect(13.5, y, 30.5, y + 8, 2), BRASS, ink=1.8, shade=(0, 3), lit=0, dark=BRASS_DARK)
    p.shape(rect(6, 59, 38, 67, 3), BRASS, ink=2.2, shade=(0, 3), lit=0, dark=BRASS_DARK)
    p.shape(oval(22, 9.6, 8.6, 8), BRASS, ink=2.2, shade=(2, 2), lit=(2, 2), dark=BRASS_DARK, light=BRASS_LIGHT)


#: The noodle posts: their middles. The strands hang from peg to peg.
POSTS = (470, 1000)


def strands(first, count):
    """Some of the strands between the posts. Each drawing adds to the last."""
    def draw(c, kit):
        width = POSTS[1] - POSTS[0]
        for k in range(first, first + count):
            # The strands fan down from the peg, and each sags a little more.
            y0, sag = 6 + (k * 7) % 41, 16 + (k * 5) % 23
            pts = [(width * i / 40, y0 + sag * 4 * (i / 40) * (1 - i / 40) + 1.2 * math.sin(i * 0.9 + k)) for i in range(41)]
            c.put(c.mask(lambda p: p.line(pts, 4.4)), (176, 128, 70))
            c.put(c.mask(lambda p: p.line(pts, 2.8)), CREAM if k % 2 else PALE)
    return draw


def skein(c, kit):
    """The end of the noodle that the cook carries: a loop of dough."""
    for r, w, color in ((13, 8, (176, 128, 70)), (13, 5.4, CREAM), (12, 1.6, PALE)):
        c.put(c.mask(lambda p: p.line([(20 + r * math.cos(a / 20 * math.tau), 18 + r * 0.8 * math.sin(a / 20 * math.tau)) for a in range(21)], w)), color)


def cheese(c, kit):
    """A wheel of hard cheese, on its edge: it rolls along the floor."""
    c.put(c.mask(lambda p: p.ellipse(24, 24, 22, 22)), (120, 74, 34))
    c.put(c.mask(lambda p: p.ellipse(24, 24, 20, 20)), (214, 148, 54))
    c.put(c.mask(lambda p: p.ellipse(24, 24, 16, 16)), (246, 208, 118))
    c.put(c.mask(lambda p: p.poly([(24, 24), (40, 17), (40, 31)])), (120, 74, 34))
    c.put(c.mask(lambda p: p.poly([(28, 24), (39, 19), (39, 29)])), (255, 234, 170))
    for x, y in ((17, 16), (14, 28), (24, 34), (25, 13)):
        c.put(c.mask(lambda p: p.ellipse(x, y, 2.6, 2.2)), (214, 148, 54))


#: The cake: how wide and how high a layer is.
LAYER = (116, 24)


def layer(kind):
    """A layer of the cake: sponge in coffee, cream, or cocoa."""
    def draw(c, kit):
        w, h = LAYER
        base, top, low = {"sponge": ((196, 138, 84), (224, 174, 116), (138, 88, 56)),
                          "cream": ((250, 238, 208), (255, 250, 234), (214, 192, 152)),
                          "cocoa": ((112, 66, 48), (150, 94, 66), (72, 42, 38))}[kind]
        c.put(c.mask(lambda p: p.poly([(3, 1), (w - 3, 1), (w, 5), (w, h - 4), (w - 3, h), (3, h), (0, h - 4), (0, 5)])), low)
        c.put(c.mask(box(2, 3, w - 2, h - 4)), base)
        c.put(c.mask(box(2, 2, w - 2, 7)), top)
        if kind == "sponge":
            for i in range(11):
                c.put(c.mask(lambda p: p.ellipse(9 + i * 10, 13 + (i * 5) % 5, 1.8, 1.4)), low)
        elif kind == "cream":
            for i in range(6):
                c.put(c.mask(lambda p: p.ellipse(12 + i * 18.5, h - 4, 7, 4.4)), base)
        else:
            for i in range(17):
                c.put(c.mask(lambda p: p.ellipse(6 + i * 6.5, 9 + (i * 7) % 9, 1.3, 1.1)), top)
        # A mark in the middle, to line it up.
        c.put(c.mask(lambda p: p.poly([(w / 2 - 4, 2), (w / 2 + 4, 2), (w / 2, 9)])), RED)
    return draw


def cake_stand(p):
    """The stand under the cake, with the same mark in the middle."""
    p.shape("M 57,12 Q 66,20 49,27 L 47,29.4 L 93,29.4 L 91,27 Q 74,20 83,12 Z", STEEL, ink=2, shade=(5, 0), lit=0, dark=STEEL_DARK)
    p.shape(rect(1.2, 3, 138.8, 12.6, 3), STEEL_LIGHT, ink=2.2, shade=(0, 3.4), lit=0, dark=STEEL)
    p.shape(poly([(65, 3.4), (75, 3.4), (70, 11)]), RED, ink=1.2, shade=0, lit=0)


def rail(p):
    """The rail that a layer swings along, under the gallery."""
    p.shape(rect(1, 4, 379, 12, 2), STEEL, ink=2, shade=(0, 3), lit=(0, 2), dark=STEEL_DARK, light=STEEL_LIGHT)
    for x in (4, 366):
        p.shape(rect(x, 1, x + 10, 15, 2), BRASS, ink=2, shade=(3, 0), lit=0, dark=BRASS_DARK)


def order_board(p):
    """The board that shows what the chairman asks for."""
    for x in (20, 68):
        p.line(f"M {x},1 L {x},18", 3)
    p.shape(rect(1.4, 14, 86.6, 97.6, 4), TIMBER, ink=2.6, shade=(3, 3), lit=(2, 2), dark=TIMBER_DARK, light=TIMBER_LIGHT)
    p.shape(rect(9, 21, 79, 90, 2), PALE, ink=2, shade=0, lit=0, marks=lambda: p.fill(rect(9, 21, 79, 28), VELVET))
    for x, y in ((5.4, 18), (82.6, 18), (5.4, 93.6), (82.6, 93.6)):
        p.fill(oval(x, y, 1.8, 1.8), BRASS)


PIECES = {
    "noodle_arena_hall": Piece((16, 32, W - 16, FLOOR), T(hall), px=2.0, body=(16, 32, W - 16, FLOOR)),
    "noodle_arena_stove": Piece((STOVE_X - 88, FLOOR - 156, STOVE_X + 88, FLOOR), T(stove), px=2.0, body=(STOVE_X - 84, FLOOR - 152, STOVE_X + 84, FLOOR)),
    "noodle_arena_dial": Piece((DIAL[0] - 40, DIAL[1] - 40, DIAL[0] + 40, FLOOR), T(dial), px=2.0, body=(DIAL[0] - 37, DIAL[1] - 37, DIAL[0] + 37, FLOOR)),
    "noodle_arena_needle": Piece((0, 0, 64, 64), needle, px=2.0),
    "noodle_arena_marker_cook": Piece((0, 0, 32, 24), marker((72, 196, 214), False), px=2.0, ink=1.3),
    "noodle_arena_marker_rival": Piece((0, 0, 32, 24), marker(GOLD, True), px=2.0, ink=1.3),
    "noodle_arena_timer": Piece((0, 0, 20, 240), timer, px=2.0),
    "noodle_arena_timer_box": Piece((0, 0, 60, 36), T(timer_box), px=2.0),
    "noodle_arena_lamp": Piece((0, 0, 48, 52), T(lamp), px=2.0),
    "noodle_arena_bowl": Piece((0, 0, 48, 42), bowl, px=2.0, frames=14, frame_ms=110, body=(4, 2.5, 44.5, 40.5)),
    "noodle_arena_entrance": Piece((0, 0, 160, 224), T(entrance), px=2.0, body=(0, 26, 160, 224)),
    **{f"noodle_arena_fritter_{state}": Piece((0, 0, 48, 44), fritter(state), px=2.0, body={"raw": (9, 12, 39, 40), "gold": (3, 6, 45, 44), "burnt": (9, 2, 39, 40)}[state]) for state in ("raw", "gold", "burnt")},
    "noodle_arena_gold_leaf": Piece((0, 0, 32, 28), gold_leaf, px=2.0, ink=1.3),
    "noodle_arena_soot": Piece((0, 0, 32, 28), soot, px=2.0),
    "noodle_arena_post": Piece((0, 0, 44, 180), T(post), px=2.0),
    **{f"noodle_arena_strands_{n + 1}": Piece((0, 0, POSTS[1] - POSTS[0], 96), strands(first, count), px=1.5)
       for n, (first, count) in enumerate(((0, 1), (1, 1), (2, 2), (4, 4), (8, 8), (16, 16)))},
    "noodle_arena_skein": Piece((0, 0, 40, 36), skein, px=2.0),
    "noodle_arena_cheese_wheel": Piece((0, 0, 48, 48), cheese, px=2.0, ink=1.3),
    **{f"noodle_arena_layer_{kind}": Piece((0, 0, *LAYER), layer(kind), px=2.0, ink=1.3) for kind in ("sponge", "cream", "cocoa")},
    "noodle_arena_cake_stand": Piece((0, 0, 140, 30), T(cake_stand), px=2.0),
    "noodle_arena_rail": Piece((0, 0, 380, 16), T(rail), px=2.0),
    "noodle_arena_order_board": Piece((0, 0, 88, 100), T(order_board), px=2.0, body=(0, 0, 88, 98)),
}
TARGETS = targets(PIECES, {"accent": GOLD})
