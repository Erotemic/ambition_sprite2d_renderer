"""Steady State, the town under the tree of the Automaton dimension
(`docs/planning/game/automaton-dimension.md`).

Everything here is made of cells of one size. A house is a block of them, and
its lit cells are a pattern of Conway's Life that holds still: a loaf, a
beehive, a tub, a boat. The tree branches by one rule, all the way up, and the
room ends before it does.

Animations: ``idle``, one frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict, Tuple

from ._district_props import Piece, targets
from ._toon_pen import blend, box, oval, poly
from .art_town_props import CONTOUR, PAL, WARM, Walk, _awning, fg

#: The side of a cell, and of a cell of the tree.
CELL = 40
DEEP, NIGHT, TEAL, LIME = (52, 46, 88), (38, 34, 66), (62, 178, 168), (190, 232, 96)
VIOLET, GOLD, CREAM = (136, 96, 190), (240, 188, 84), (244, 238, 214)
BARK, BARK_LIGHT = (92, 74, 120), (128, 104, 160)

#: The still lifes, as the rows of their cells.
STILL = {
    "loaf": (".##.", "#..#", ".#.#", "..#."), "hive": (".##.", "#..#", ".##."), "tub": (".#.", "#.#", ".#."),
    "boat": ("##.", "#.#", ".#."), "block": ("##", "##"), "pond": (".##.", "#..#", "#..#", ".##."),
}


def _cell(p, x, y, colour, side=CELL, lit=False):
    p.shape(box(x, y, x + side, y + side, side * .12), colour, 2.2, side * .1, side * .06)
    if lit:
        p.shape(box(x + side * .2, y + side * .2, x + side * .8, y + side * .8, side * .1), blend(colour, WARM, .5), 1.6, 0, 0)


#: Each house: its columns from the middle, from the west, in cells of height.
SHAPES = {
    "loaf": ((2, 4, 6, 6, 6, 4), "loaf", LIME), "hive": ((4, 6, 8, 8, 6, 4), "hive", GOLD), "tub": ((2, 4, 4, 4, 4, 2), "tub", TEAL),
    "boat": ((4, 4, 6, 6, 8, 8), "boat", VIOLET),
}


def cell_house(shape):
    columns, pattern, colour = SHAPES[shape]
    left = -len(columns) * CELL // 2

    def draw(p):
        for i, high in enumerate(columns):
            for k in range(high):
                shade = blend(DEEP, VIOLET, .12 + .1 * ((i + k) % 2))
                _cell(p, left + i * CELL, -(k + 1) * CELL, blend(colour, DEEP, .5) if k == high - 1 else shade)
        # The pattern, in half cells, over the door.
        rows, side = STILL[pattern], CELL / 2
        x0, y0 = -len(rows[0]) * side / 2, -min(columns[2], columns[3]) * CELL + (CELL * .6 if min(columns) < 4 else CELL * 1.1)
        for r, row in enumerate(rows):
            for q, cell in enumerate(row):
                if cell == "#":
                    _cell(p, x0 + q * side, y0 + r * side, colour, side, True)
    return draw


def house_walks(shape) -> Tuple[Walk, ...]:
    """The top of each run of columns of one height."""
    columns, left, out = SHAPES[shape][0], -len(SHAPES[shape][0]) * CELL // 2, []
    start = 0
    for i in range(1, len(columns) + 1):
        if i == len(columns) or columns[i] != columns[start]:
            out.append((left + start * CELL, left + i * CELL, columns[start] * CELL))
            start = i
    return tuple(out)


#: The tree: how high the room shows it, and the step between two branches.
TREE_HIGH, BRANCH = 1536, 80
BRANCHES = tuple((1 if n % 2 else -1, BRANCH * (n + 1)) for n in range(1, 17))


def tree_branches() -> Tuple[Walk, ...]:
    return tuple((-240, -64, up) if side < 0 else (64, 240, up) for side, up in BRANCHES)


def tree(p):
    for x, w in ((-64, 128), (-104, 40), (64, 40)):
        high = TREE_HIGH if w == 128 else 120
        for y in range(0, high, CELL):
            for q in range(w // CELL if w > 40 else 1):
                side = w / 3 if w == 128 else CELL
                _cell(p, x + q * side, -y - CELL, blend(BARK, BARK_LIGHT, ((q * 5 + y // CELL * 3) % 7) / 8), CELL if w == 40 else side)
    for n, (side, up) in enumerate(BRANCHES):
        # Each branch is the rule once more, at half the size.
        for i in range(4):
            a = 64 + i * 44 if side > 0 else -64 - (i + 1) * 44
            _cell(p, a, -up, BARK_LIGHT if i % 2 else BARK, 44 if i < 3 else 40)
        tip = side * 232
        for dx, dy, c in ((-20, -4, TEAL), (20, 4, LIME), (0, 36, TEAL), (-38, 30, LIME), (40, 40, TEAL)):
            _cell(p, tip + dx - 13, -up + dy + 14, blend(c, DEEP, .15 * (n % 3)), 26, (n + dx) % 3 == 0)


def lamp(p):
    _cell(p, -14, -28, DEEP, 28)
    p.shape(box(-4, -150, 4, -26, 1), VIOLET, 2, 2, 1)
    for x, y in ((-20, -170), (0, -170), (-20, -190), (0, -190)):
        _cell(p, x, y, GOLD, 20, True)


def bench(p):
    for x in (-60, 40):
        _cell(p, x, -20, DEEP, 20)
    for i in range(6):
        _cell(p, -72 + i * 24, -44, TEAL if i % 2 else VIOLET, 24)


def bread_stall(p):
    """The loaves are loaves."""
    for x in (-84, 84):
        p.shape(box(x - 4, -116, x + 4, 0, 1), VIOLET, 2.2, 2, 1)
    for i in range(7):
        _cell(p, -84 + i * 24, -24, DEEP, 24), _cell(p, -84 + i * 24, -48, blend(DEEP, VIOLET, .3), 24)
    for x in (-56, 0, 56):
        for r, row in enumerate(STILL["loaf"]):
            for q, cell in enumerate(row):
                if cell == "#":
                    _cell(p, x - 18 + q * 9, -86 + r * 9, GOLD, 9)
    _awning(p, -96, 96, -128, (CREAM, TEAL), 20)


def sign_post(p):
    p.shape(box(-5, -150, 5, 0, 1), VIOLET, 2.2, 2, 1)
    p.shape(box(-112, -144, 112, -84, 4), NIGHT, 2.8, 5, 2)
    p.shape(box(-104, -136, 104, -92, 2), blend(NIGHT, TEAL, .25), 1.6, 0, 0)


PIECES: Dict[str, Piece] = {
    **{f"steady_house_{n}": fg((-124, -max(s[0]) * CELL - 6, 124, 0), cell_house(n)) for n, s in SHAPES.items()},
    "steady_tree": fg((-300, -TREE_HIGH, 300, 0), tree), "steady_lamp": fg((-28, -196, 28, 0), lamp), "steady_bench": fg((-80, -52, 80, 0), bench),
    "steady_bread_stall": fg((-104, -132, 104, 0), bread_stall), "steady_sign_post": fg((-118, -156, 118, 0), sign_post),
}
WALKS: Dict[str, Tuple[Walk, ...]] = {f"steady_house_{n}": house_walks(n) for n in SHAPES}
WALKS |= {"steady_tree": tree_branches(), "steady_bread_stall": ((-96, 96, 128),)}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS", "WALKS"]
