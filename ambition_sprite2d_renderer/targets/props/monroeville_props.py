"""Monroeville, the town of the Dinosaur dimension
(`docs/planning/game/monroeville.md`).

It is an ordinary small town with a fence, and no two of the people in it are
the same size. So a wall here has a door for each of them, a bench has three
seats, and a street of finches is one post. The houses come from the town kit
of the Art dimension (`art_town_props.house`) in clapboard and pale paint.

Still pieces only: nothing alive, and nothing that moves. Animations:
``idle``, one frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict, Tuple

from ._district_props import Piece, targets
from ._toon_pen import arch, blend, box, oval, path, poly
from .art_town_props import (CONTOUR, GLASS, GOLD, IRON, LEAF, LEAF_DARK, PAL, PAPER, STOREY, WARM, WOOD, WOOD_DARK, House, Style, Walk, _awning, _house_piece,
                             _window, fg, slab)

MINT, CREAM, PEACH, SKY = (176, 212, 188), (252, 244, 222), (240, 190, 158), (164, 198, 222)
BRICK, SLATE, MOSS = (176, 94, 74), (92, 106, 122), (110, 134, 78)
CONCRETE, CONCRETE_DARK = (206, 202, 190), (160, 156, 148)

MINT_HOUSE = Style(MINT, CREAM, SLATE, "plates", "gable", "sash", (CREAM, (222, 108, 92)), GLASS, (72, 118, 108))
PEACH_HOUSE = Style(PEACH, CREAM, (132, 78, 66), "plates", "gable", "sash", (CREAM, (84, 138, 168)), GLASS, (112, 70, 66))
SKY_HOUSE = Style(SKY, CREAM, (78, 86, 110), "plates", "gable", "sash", (CREAM, (236, 172, 76)), GLASS, (70, 92, 130))
HALL = Style(BRICK, CREAM, SLATE, "brick", "pediment", "sash", (CREAM, (70, 110, 84)), GLASS)


def _boards(p, x0, y0, x1, y1, colour):
    for y in range(int(y0) + 20, int(y1), 20):
        p.line(f"M {x0},{y} H {x1}", 1.5, blend(colour, CONTOUR, .22), .7)


def _door(p, x, w, h, colour, knob=1):
    """A panelled door for a body `h` tall."""
    p.shape(box(x - w / 2 - 6, -h - 7, x + w / 2 + 6, 0, 2), CREAM, 2.4, 3, 2)
    p.shape(box(x - w / 2, -h, x + w / 2, 0, 1), colour, 2.2, 5, 2)
    for a, b in ((.1, .46), (.54, .92)):
        p.shape(box(x - w * .34, -h * b, x + w * .34, -h * a, 1), blend(colour, CONTOUR, .14), 1.7, 2, 1)
    p.shape(oval(x + knob * w * .38, -h * .48, max(2.4, w * .045)), GOLD, 1.6, 1, .6)


#: The bungalow of a very large family: one floor, as high as three.
GIANT_HALF, GIANT_HIGH = 304, 400


def giant_house(p):
    h, top = GIANT_HALF, -GIANT_HIGH
    p.shape(poly([(-h - 40, top + 8), (-h + 84, top - 116), (h - 84, top - 116), (h + 40, top + 8)]), SLATE, 3.2, 12, 4, lambda: [
        p.line(f"M {-h - 40},{y} H {h + 40}", 1.8, blend(SLATE, CONTOUR, .35)) for y in range(top - 96, top, 20)])
    p.shape(box(-h, top, h, 0, 2), SKY, 3.2, 14, 4, lambda: _boards(p, -h, top, h, 0, SKY))
    slab(p, -h - 48, top, h + 48, top + 18, CREAM, 5, 3)
    # The window of a person who is twelve feet tall.
    p.shape(box(60, top + 66, 244, -96, 3), CREAM, 2.8, 5, 3)
    p.shape(box(72, top + 78, 232, -108, 1), p.fall(*GLASS), 2.2, 0, 0, lambda: p.fill(poly([(72, -108), (72, -180), (232, top + 90), (232, top + 150), (120, -108)]), WARM, .4))
    p.line(f"M 152,{top + 78} V -108 M 72,{(top - 30) / 2} H 232", 3)
    slab(p, 48, -98, 256, -82, CREAM, 4, 2.6)
    # The great door. The portal in its foot is for everybody else.
    p.shape(box(-214, -330, -42, 0, 3), CREAM, 2.8, 6, 3)
    p.shape(box(-202, -318, -54, 0, 2), (72, 104, 148), 2.6, 9, 3)
    for y0, y1 in ((-300, -214), (-198, -124)):
        p.shape(box(-184, y0, -72, y1, 2), blend((72, 104, 148), CONTOUR, .14), 2, 4, 2)
    p.shape(oval(-72, -150, 8), GOLD, 2, 2, 1.2)
    p.shape(arch(-166, -90, -92, 0, 38), CREAM, 2.6, 4, 2)
    p.shape(arch(-157, -99, -88, 0, 29), blend(SLATE, CONTOUR, .7), 2.2, 0, 0)
    slab(p, -h - 10, -16, h + 10, 0, CONCRETE, 3, 2.6)


#: The floors of the finch terrace: homes for eleven families on one post.
PERCHES = (96, 176, 256)


def finch_terrace(p):
    p.shape(box(-9, -330, 9, 0, 2), WOOD_DARK, 2.6, 3, 1.4)
    for n, up in enumerate(PERCHES):
        for i, x in enumerate((-88, -44, 44, 88) if n < 2 else (-44, 44)):
            colour = (MINT, PEACH, SKY, CREAM)[(i + n) % 4]
            p.shape(box(x - 19, -up - 50, x + 19, -up, 1), colour, 2.2, 4, 1.6)
            p.shape(poly([(x - 25, -up - 48), (x, -up - 72), (x + 25, -up - 48)]), (BRICK, SLATE, MOSS)[(i + n) % 3], 2.2, 3, 1.4)
            p.shape(arch(x - 7, x + 7, -up - 24, -up - 2, 7), blend(colour, CONTOUR, .62), 1.8, 0, 0)
            p.shape(oval(x, -up - 38, 4.4), GLASS[0], 1.6, 0, 0)
        half = 124 if n < 2 else 76
        slab(p, -half, -up, half, -up + 9, CREAM, 3, 2.4)
        p.line(f"M {-half * .6},{-up + 9} L -6,{-up + 40} M {half * .6},{-up + 9} L 6,{-up + 40}", 3.4)
    p.shape(poly([(-20, -326), (0, -346), (20, -326)]), GOLD, 2.2, 3, 1.4)


def gate(p):
    """The gate of the town, in a fence that is to keep the wild ones out."""
    for x in (-150, 150):
        p.shape(box(x - 17, -330, x + 17, 0, 2), CONCRETE, 3, 6, 2.4)
        slab(p, x - 24, -342, x + 24, -326, CREAM, 4, 2.6)
        p.shape(oval(x, -354, 13), (255, 236, 170), 2.4, 3, 1.4)
    p.shape(path([(-150, -300), (0, -346), (150, -300), (150, -262), (0, -306), (-150, -262)], False) + " Z", MOSS, 2.8, 7, 2.6)
    for x in range(-122, 130, 27):
        p.line(f"M {x},-226 V -6", 7)
        p.line(f"M {x},-226 V -6", 3.4, blend(IRON, SKY, .25))
    for y in (-214, -118, -22):
        slab(p, -134, y, 134, y + 11, IRON, 2, 2.4)
    p.shape(box(-46, -176, 46, -132, 3), PAPER, 2.4, 3, 1.4)


def fence(p):
    for x in (-112, 0, 112):
        p.shape(box(x - 9, -236, x + 9, 0, 2), CONCRETE, 2.6, 4, 1.8)
        p.line(f"M {x},-234 l -24,-26", 7)
        p.line(f"M {x},-234 l -24,-26", 3.4, CONCRETE)
    for y in range(-222, -10, 30):
        p.line(f"M -128,{y} H 128", 3.4)
        p.line(f"M -128,{y} H 128", 1.4, CONCRETE_DARK)


def hedge(p):
    """A hedge that somebody cuts with a level."""
    p.shape(box(-104, -68, 104, 0, 7), LEAF_DARK, 2.8, 8, 3, lambda: [p.fill(oval(x, y, 7), blend(LEAF_DARK, LEAF, .55)) for x, y in
            [(-90 + (i * 47) % 186, -58 + (i * 29) % 52) for i in range(26)]])


def letter_boxes(p):
    """Three letter boxes: for a hand, for a beak, and for a neck."""
    for x, h, w, colour in ((-52, 172, 42, SKY), (4, 78, 30, PEACH), (48, 34, 18, MINT)):
        p.shape(box(x - 3.5, -h + 8, x + 3.5, 0, 1), WOOD_DARK, 2, 2, 1)
        p.shape(f"M {x - w / 2},{-h + 12} V {-h - w * .3} A {w / 2},{w / 2} 0 0 1 {x + w / 2},{-h - w * .3} V {-h + 12} Z", colour, 2.4, 3, 1.6)
        p.line(f"M {x - w * .28},{-h - w * .1} h {w * .56}", 2.4)
        p.shape(box(x + w / 2, -h - w * .5, x + w / 2 + 4, -h, 0), (214, 84, 70), 1.4, 0, 0)


def bench(p):
    """A park bench with a seat for each size."""
    for x0, x1, seat, back in ((-150, -6, 70, 128), (2, 84, 38, 74), (92, 142, 17, 35)):
        for x in (x0 + 9, x1 - 9):
            p.shape(box(x - 4, -back, x + 4, 0, 1), IRON, 2, 2, 1)
        for k in range(2):
            y = -back + 4 + k * (back - seat) * .42
            slab(p, x0, y, x1, y + (back - seat) * .28, MOSS, 2, 2.2)
        slab(p, x0 - 3, -seat, x1 + 3, -seat + 9, MOSS, 3, 2.4)


def park_sign(p):
    for x in (-88, 88):
        p.shape(box(x - 7, -148, x + 7, 0, 2), WOOD, 2.4, 3, 1.6)
    p.shape(box(-108, -140, 108, -66, 5), MOSS, 2.8, 6, 2.4)
    p.shape(box(-99, -131, 99, -75, 3), blend(MOSS, CREAM, .8), 1.8, 0, 0)


def bird_bath(p):
    p.shape(path([(-15, 0), (-7, -14), (-6, -48), (6, -48), (7, -14), (15, 0)], True), CONCRETE, 2.4, 4, 1.6)
    p.shape(f"M -46,-62 H 46 Q 30,-42 0,-42 Q -30,-42 -46,-62 Z", CONCRETE, 2.6, 5, 2)
    p.shape(oval(0, -62, 44, 7), (150, 196, 218), 2, 0, 0)


def notice_board(p):
    """The board of the homeowners' association. It is full."""
    for x in (-66, 66):
        p.shape(box(x - 5, -138, x + 5, 0, 1), WOOD_DARK, 2.2, 2, 1)
    p.shape(box(-80, -136, 80, -40, 3), WOOD, 2.8, 5, 2)
    p.shape(box(-71, -127, 71, -49, 1), (196, 160, 112), 2, 0, 0)
    for i, (x, y, w, h) in enumerate(((-64, -122, 30, 36), (-30, -124, 26, 28), (0, -121, 34, 40), (38, -123, 28, 30), (-60, -82, 36, 28), (-20, -91, 28, 36), (12, -78, 24, 24), (40, -88, 26, 34))):
        p.shape(box(x, y, x + w, y + h, 1), (PAPER, (250, 232, 150), (246, 204, 192))[i % 3], 1.6, 0, 0)
        for k in range(3):
            p.line(f"M {x + 4},{y + 9 + k * 7} h {w - 9 - (k * 5) % 9}", 1.5, blend(SLATE, PAPER, .2))


def street_lamp(p):
    p.shape(box(-11, -12, 11, 0, 2), SLATE, 2.2, 3, 1.4)
    p.shape(box(-3.5, -188, 3.5, -10, 1), SLATE, 2, 2, 1)
    p.shape(path([(-4, -184), (10, -204), (34, -204), (34, -198), (12, -196), (4, -180)], True), SLATE, 2, 2, 1)
    p.shape(path([(20, -200), (48, -200), (42, -186), (26, -186)], True), CREAM, 2.2, 2, 1)
    p.shape(oval(34, -185, 9, 5), (255, 236, 170), 1.8, 0, 0)


def table_row(p):
    """The counter of the diner, at three heights."""
    for x0, x1, up, colour in ((-190, -70, 104, BRICK), (-62, 78, 58, MINT), (86, 190, 26, SKY)):
        p.shape(box(x0 + 6, -up + 6, x1 - 6, 0, 1), colour, 2.6, 6, 2, lambda x0=x0, x1=x1, up=up, colour=colour: [
            p.line(f"M {x},{-up} V 0", 1.6, blend(colour, CONTOUR, .3)) for x in range(x0 + 22, x1 - 6, 18)])
        slab(p, x0, -up, x1, -up + 10, CREAM, 3, 2.6)


HOUSES: Dict[str, House] = {
    "house_mint": House(MINT_HOUSE, 128, 2, -1), "house_peach": House(PEACH_HOUSE, 112, 2, 1),
    "duckling_house": House(PEACH_HOUSE, 144, 2, -1, portal=0, board=True), "diner": House(MINT_HOUSE, 176, 1, -1, portal=0, board=True, top="tiles"),
    "hall": House(HALL, 176, 2, 1, portal=0, board=True),
}

PIECES: Dict[str, Piece] = {f"monroeville_{name}": _house_piece(name, w) for name, w in HOUSES.items()}
PIECES |= {
    "monroeville_giant_house": fg((-360, -524, 360, 0), giant_house),
    "monroeville_finch_terrace": fg((-132, -352, 132, 0), finch_terrace),
    "monroeville_gate": fg((-184, -372, 184, 0), gate),
    "monroeville_fence": fg((-148, -268, 132, 0), fence),
    "monroeville_hedge": fg((-112, -76, 112, 0), hedge),
    "monroeville_letter_boxes": fg((-84, -208, 72, 0), letter_boxes),
    "monroeville_bench": fg((-160, -136, 152, 0), bench),
    "monroeville_park_sign": fg((-116, -156, 116, 0), park_sign),
    "monroeville_bird_bath": fg((-54, -76, 54, 0), bird_bath),
    "monroeville_notice_board": fg((-88, -144, 88, 0), notice_board),
    "monroeville_street_lamp": fg((-20, -212, 56, 0), street_lamp),
    "monroeville_counter": fg((-198, -112, 198, 0), table_row),
}

WALKS: Dict[str, Tuple[Walk, ...]] = {f"monroeville_{name}": w.walks() for name, w in HOUSES.items()}
WALKS |= {
    "monroeville_giant_house": ((-352, 352, GIANT_HIGH),),
    "monroeville_finch_terrace": ((-128, 128, PERCHES[0]), (-128, 128, PERCHES[1]), (-80, 80, PERCHES[2])),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["HOUSES", "PIECES", "TARGETS", "WALKS"]
