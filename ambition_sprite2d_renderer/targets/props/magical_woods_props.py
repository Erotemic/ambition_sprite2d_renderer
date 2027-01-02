"""The Low Wood of the Magical dimension, under the lily pond
(`game/ambition_map_assets/ambition_content/generators/magical/woods.py`).

The trees are those of the Fantasy woods. Drawn here is what only this wood
has: the leaves that close over it (`woods_canopy`, one length of 512 that
repeats), the roots of the pond that hang down through them (`woods_pond_roots`),
and three stars that fell in the pond and went on falling. Each star sleeps in
a way of its own. No toadstools or mushrooms.

Animations: ``idle``, one frame each. No drop shadows.
"""

from __future__ import annotations

import math
from random import Random
from typing import Dict

from ._district_props import Piece, targets
from ._toon_pen import blend, oval, path, poly
from .art_town_props import CONTOUR, GOLD, PAL, PAPER, fg

LEAF, LEAF_DEEP, LEAF_LIT = (70, 124, 112), (38, 74, 84), (132, 178, 132)
PINK, MINT, ROOT = (240, 152, 186), (132, 212, 190), (110, 82, 92)
#: One length of the canopy. The leaves of its east edge go on at its west edge.
CANOPY_W = 512


def _star(x, y, r, tilt, inner=.58):
    points = []
    for i in range(10):
        a = math.radians(-90 + tilt + i * 36)
        k = r if i % 2 == 0 else r * inner
        points.append((x + math.cos(a) * k, y + math.sin(a) * k))
    d = []
    for i, (px, py) in enumerate(points):
        qx, qy = points[(i + 1) % 10]
        mx, my = (px + qx) / 2, (py + qy) / 2
        d.append(f"{'M' if i == 0 else 'L'} {mx:.1f},{my:.1f}" if i == 0 else f"Q {px:.1f},{py:.1f} {mx:.1f},{my:.1f}")
    px, py = points[0]
    sx, sy = points[1]
    d.append(f"Q {px:.1f},{py:.1f} {(px + sx) / 2:.1f},{(py + sy) / 2:.1f} Z")
    return " ".join(d)


def sleeper(colour, tilt, extra):
    """A star asleep on the ground, 56 across."""
    def draw(p):
        p.shape(_star(0, -27, 31, tilt), colour, 3, 7, 3)
        for x in (-9, 9):
            p.line(f"M {x - 5},-28 q 5,5 10,0", 2.2, CONTOUR)
            p.fill(oval(x * 1.5, -20, 3.4), blend(colour, (226, 84, 110), .5))
        p.line("M -3,-19 q 3,3 6,0", 2, CONTOUR)
        extra(p, colour)
    return draw


def _leaf_quilt(p, colour):
    p.shape(path([(-32, 0), (-28, -14), (-8, -12), (14, -15), (31, -8), (34, 0)], True), LEAF, 2.4, 5, 2)
    p.line("M -26,-6 Q 2,-9 30,-4", 1.6, LEAF_DEEP)


def _nightcap(p, colour):
    p.shape(path([(-15, -46), (-4, -66), (16, -70), (34, -56), (18, -60), (13, -44)], True), (124, 108, 176), 2.4, 4, 2)
    p.shape(oval(35, -54, 5), PAPER, 2, 2, 0)


def _acorn(p, colour):
    """It holds on to an acorn."""
    p.shape(oval(17, -10, 10, 11), (186, 136, 82), 2.4, 4, 2)
    p.shape(path([(6, -14), (10, -24), (24, -24), (28, -14)], True), (122, 84, 58), 2.4, 2, 1)
    p.shape(oval(6, -10, 6), colour, 2, 1, 1)


def _clump(x, y, rx, ry, turn, lobes=9):
    """A clump of leaves: an oval with a scalloped edge."""
    at = [(x + math.cos(turn + i * math.tau / lobes) * rx, y + math.sin(turn + i * math.tau / lobes) * ry) for i in range(lobes)]
    d = [f"M {at[0][0]:.1f},{at[0][1]:.1f}"]
    for i in range(lobes):
        a = turn + (i + .5) * math.tau / lobes
        qx, qy = at[(i + 1) % lobes]
        d.append(f"Q {x + math.cos(a) * rx * 1.34:.1f},{y + math.sin(a) * ry * 1.34:.1f} {qx:.1f},{qy:.1f}")
    return " ".join(d) + " Z"


def canopy(p):
    """Dark against the sky it hides, and lit from under at its edge."""
    rng = Random(41)
    half = CANOPY_W / 2
    p.fill(poly([(-half - 1, -200), (half + 1, -200), (half + 1, -84), (-half - 1, -84)]), LEAF_DEEP)
    for row, (y, tone, size, n) in enumerate(((-88, LEAF_DEEP, 50, 8), (-66, blend(LEAF_DEEP, LEAF, .6), 42, 9), (-38, LEAF, 32, 10))):
        for i in range(n):
            x = -half + (i + .5 * (row % 2) + rng.uniform(-.2, .2)) * CANOPY_W / n
            r, dy, turn = size * rng.uniform(.75, 1.1), rng.uniform(-16, 8), rng.uniform(0, 1)
            sprigs = [(rng.uniform(-.6, .6) * r, rng.uniform(-.2, .5) * r) for _ in range(4)]
            for at in (x, x + CANOPY_W, x - CANOPY_W):
                if abs(at) < half + 80:
                    p.shape(_clump(at, y + dy, r, r * .66, turn), tone, 2.2, 7, 2)
                    for u, v in sprigs:
                        p.shape(path([(at + u - 6, y + dy + v), (at + u, y + dy + v - 4), (at + u + 7, y + dy + v + 2), (at + u, y + dy + v + 4)], True), blend(tone, LEAF_LIT, .45), 0, 0, 0)


def pond_roots(p):
    """The roots of the lilies, and the drip that the wood drinks."""
    rng = Random(7)
    for i in range(11):
        x = -150 + i * 30
        long = 120 + 110 * math.sin(i * 1.9) ** 2
        bend = rng.uniform(-22, 22)
        p.line(f"M {x},-300 C {x + bend:.1f},{-300 + long * .4:.1f} {x - bend:.1f},{-300 + long * .7:.1f} {x + bend * .5:.1f},{-300 + long:.1f}", 9 - i % 3 * 2, CONTOUR)
        p.line(f"M {x},-300 C {x + bend:.1f},{-300 + long * .4:.1f} {x - bend:.1f},{-300 + long * .7:.1f} {x + bend * .5:.1f},{-300 + long:.1f}", 5.4 - i % 3 * 1.4, ROOT)
        if i % 3 == 1:
            p.shape(path([(x + bend * .5 - 5, -292 + long), (x + bend * .5, -304 + long), (x + bend * .5 + 5, -292 + long), (x + bend * .5, -286 + long)], True), (150, 214, 226), 1.6, 1, 1)


PIECES: Dict[str, Piece] = {
    "woods_star_gold": fg((-38, -64, 38, 2), sleeper(GOLD, -8, _leaf_quilt)),
    "woods_star_pink": fg((-38, -78, 44, 2), sleeper(PINK, 12, _nightcap)),
    "woods_star_mint": fg((-38, -64, 38, 2), sleeper(MINT, 20, _acorn)),
    "woods_canopy": fg((-CANOPY_W // 2, -176, CANOPY_W // 2, 0), canopy),
    "woods_pond_roots": fg((-180, -300, 180, 0), pond_roots),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["CANOPY_W", "PIECES", "TARGETS"]
