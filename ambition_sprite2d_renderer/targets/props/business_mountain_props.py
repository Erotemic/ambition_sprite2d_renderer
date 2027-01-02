"""The mountain of the Perpetual Summit (`docs/planning/game/business-dimension.md`).

A conference that goes up. Each false summit has a pavilion, a flag and a board;
the top has a cairn with a book in it. The rock is the room's own ground.

Animations: ``idle``, one frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

from ._district_props import Piece, targets
from ._toon_pen import blend, box, oval, path, poly
from .art_town_props import CONTOUR, GOLD, IRON, PAL, PAPER, WARM, WOOD, WOOD_DARK, fg, slab

WINE, NAVY, CREAM = (142, 42, 66), (44, 52, 92), (250, 240, 218)
PINE, PINE_DARK, SNOW = (64, 118, 98), (38, 78, 74), (240, 246, 250)
ROCK, ROCK_DARK = (150, 150, 166), (104, 102, 124)


def pine(p):
    p.shape(box(-7, -44, 7, 0, 2), WOOD_DARK, 2.4, 3, 1.4)
    for n, (half, y, up) in enumerate(((58, -30, 74), (46, -78, 68), (32, -124, 60))):
        p.shape(poly([(-half, y), (0, y - up), (half, y), (half * .3, y - 8), (-half * .3, y - 8)]), blend(PINE, PINE_DARK, .3 * (2 - n) / 2), 2.6, 7, 2.4)
        p.fill(poly([(-half * .42, y - up * .42), (0, y - up + 3), (half * .36, y - up * .5), (half * .1, y - up * .46), (-half * .14, y - up * .34)]), SNOW)


def flag(p):
    p.shape(box(-4, -184, 4, 0, 1), IRON, 2.2, 2, 1)
    p.shape(path([(4, -180), (44, -174), (88, -180), (82, -152), (88, -126), (44, -120), (4, -126)], False) + " Z", WINE, 2.6, 7, 2.4)
    p.shape(poly([(22, -136), (36, -162), (46, -148), (54, -156), (68, -136)]), GOLD, 1.8, 2, 1)
    p.shape(oval(0, -188, 7), GOLD, 2, 2, 1)


def board(p):
    for x in (-112, 112):
        p.shape(box(x - 6, -132, x + 6, 0, 2), WOOD, 2.4, 3, 1.4)
    p.shape(box(-132, -128, 132, -68, 3), NAVY, 2.8, 5, 2)
    p.shape(box(-123, -119, 123, -77, 2), CREAM, 1.8, 0, 0)


def pavilion(p):
    """Where a lanyard is given out, and a view is taken in."""
    for x in (-118, 118):
        p.shape(box(x - 5, -128, x + 5, 0, 1), GOLD, 2.4, 2, 1.2)
    p.shape(box(-112, -50, 112, -2, 2), WINE, 2.8, 6, 2.4, lambda: [p.line(f"M {x},-50 V 0", 1.6, blend(WINE, CONTOUR, .3)) for x in range(-84, 100, 28)])
    slab(p, -120, -54, 120, -42, CREAM, 3, 2.4)
    for i, x in enumerate(range(-92, 100, 23)):
        p.line(f"M {x},-54 v -22 h 11 v 22", 2, blend(NAVY, WARM, .2))
        p.shape(box(x - 2, -60, x + 13, -52, 1), (CREAM, GOLD)[i % 2], 1.4, 0, 0)
    for i in range(6):
        a = -132 + i * 44
        p.shape(f"M {a},-130 h 44 v 22 a 22,12 0 0 1 -44,0 Z", (CREAM, WINE)[i % 2], 2, 2, 0)
    p.shape(poly([(-140, -128), (0, -196), (140, -128)]), CREAM, 2.8, 8, 2.6)
    p.shape(poly([(-46, -128), (0, -196), (46, -128)]), WINE, 2.2, 4, 1.6)
    p.shape(oval(0, -200, 7), GOLD, 2, 2, 1)


def register(p):
    """The cairn at the top, and the book in it."""
    for x, y, a, b in ((-44, -18, 34, 18), (10, -20, 38, 20), (52, -14, 26, 14), (-22, -50, 32, 17), (28, -52, 30, 17), (2, -82, 27, 16)):
        p.shape(oval(x, y, a, b), blend(ROCK, ROCK_DARK, abs(x) % 5 / 6), 2.6, 6, 2.4)
    p.fill(path([(-20, -92), (2, -99), (24, -91), (8, -88), (-8, -89)], True), SNOW)
    p.shape(box(-32, -124, 32, -94, 2), WOOD, 2.4, 3, 1.4)
    p.shape(path([(-27, -130), (-13, -137), (0, -131), (13, -137), (27, -130), (27, -116), (13, -122), (0, -116), (-13, -122), (-27, -116)], False) + " Z", PAPER, 2, 2, 1)
    for x in (-22, 5):
        for k in range(2):
            p.line(f"M {x},{-127 + k * 5} h 15", 1.3, IRON)


PIECES: Dict[str, Piece] = {
    "business_mountain_pine": fg((-66, -192, 66, 0), pine), "business_mountain_flag": fg((-14, -202, 96, 0), flag),
    "business_mountain_board": fg((-140, -140, 140, 0), board), "business_mountain_pavilion": fg((-148, -214, 148, 0), pavilion),
    "business_mountain_register": fg((-86, -146, 86, 0), register),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
