"""The paving of Springtime, drawn with the cartoon pen.

The fill is mauve and quiet, and the walk is cream: the top of the ground is
what a player must see first. Each joint and each edge has ink.
"""

from __future__ import annotations

import random

from PIL import Image

from ..authoring.toon_pen import Toon, blend, box, path, poly

PX = 2
INK, COOL, WARM = (52, 20, 40), (92, 52, 104), (255, 252, 236)
STONE = (176, 142, 160)
JOINT = (112, 74, 100)
CREAM = (250, 236, 216)
RED = (196, 34, 44)
GOLD = (240, 186, 78)


def _pen() -> Toon:
    return Toon(INK, COOL, WARM)


def _out(pen: Toon, w: int, h: int) -> Image.Image:
    return pen.image(0, 0, w, h, (w * PX, h * PX))


def fill() -> Image.Image:
    """64 by 64, repeats each way: large blocks with round corners."""
    pen, rng = _pen(), random.Random("springtime paving")
    pen.fill(box(-1, -1, 65, 65), JOINT)
    for row, cuts in enumerate(((0, 30, 64), (14, 46, 78), (0, 38, 64))):
        y0, y1 = (0, 22, 43, 64)[row], (0, 22, 43, 64)[row + 1]
        for a, b in zip(cuts, cuts[1:]):
            tone = blend(STONE, WARM if rng.random() < .5 else COOL, rng.uniform(.02, .12))
            for wrap in ((0, -64) if b > 64 else (0,)):
                x0, x1 = a + wrap + 1.1, b + wrap - 1.1
                pen.shape(box(x0, y0 + 1.1, x1, y1 - 1.1, 3.4), tone, 0, 2.2, 1.3)
                if row != 1:
                    pen.line(f"M {x0 + 7},{y0 + 8} h 6 m 3,0 h 2", 1.0, blend(tone, COOL, .4))
    pen.line("M 52,28 l 2,4 l -2,2 l 3,4", 1.0, JOINT)
    pen.line("M 22,50 l -2,3 l 2,3", 1.0, JOINT)
    return _out(pen, 64, 64)


def cap() -> Image.Image:
    """64 by 20: a cream kerb. The walk is 4 units below the top."""
    pen = _pen()
    pen.fill(box(-1, 4, 65, 17), INK)
    for x in (0, 32):
        pen.shape(box(x + .7, 5.3, x + 31.3, 15.6, 2.6), CREAM, 0, 2.4, 1.5)
        pen.shape(poly([(x + 16, 7.6), (x + 19.4, 10.6), (x + 16, 13.6), (x + 12.6, 10.6)]), RED, .9, 0, 0)
        pen.line(f"M {x + 5},10.8 h 4 M {x + 23},10.8 h 4", 1.1, GOLD)
    return _out(pen, 64, 20)


def under() -> Image.Image:
    """64 by 16: the lower edge is 4 units below the top."""
    pen = _pen()
    pen.fill(box(-1, 0, 65, 4), COOL, .28)
    pen.fill(box(-1, 2.8, 65, 5.2), INK)
    return _out(pen, 64, 16)


def side() -> Image.Image:
    """16 by 64: ink at the edge and a hard shade in it."""
    pen = _pen()
    pen.fill(box(0, -1, 6, 65), COOL, .28)
    pen.fill(box(0, -1, 1.6, 65), INK)
    return _out(pen, 16, 64)


def oneway() -> Image.Image:
    """64 by 16: a marble shelf on scrolled brackets."""
    pen = _pen()
    for x in (16, 48):
        pen.shape(path([(x - 7, 7), (x - 5, 12), (x, 15), (x + 5, 12), (x + 7, 7)]) + " Z", GOLD, 1.5, 2, 1)
    pen.fill(box(-1, 0, 65, 9.4), INK)
    for x in (0, 32):
        pen.shape(box(x + .5, 1.4, x + 31.5, 8, 2.4), CREAM, 0, 1.8, 1.4)
    pen.line("M 0,5.4 h 0", .1, CREAM)
    return _out(pen, 64, 16)
