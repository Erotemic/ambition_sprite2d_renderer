"""Draw the coal moon: a small moon of coal that is moored over the High Belt,
with a mine through it, and the works that take its coal to the freight.

The heights are those of `frontier_line_train` (the rail is at y 720). The walk
lines are in `high_belt.py`: the tower's x is from 8000 in the room, the
belt's from 8850 and the moon's from 9000.
"""

from __future__ import annotations

import math
import random

from ...authoring import western_toon as west
from ._district_props import Piece, targets
from .frontier_high_belt import DEEP, IRON, IRON_LIGHT, LAMP, PAL, beam, lantern, rivets, toon

COAL, COAL_DARK, COAL_LIGHT = (92, 76, 120), (52, 38, 70), (140, 122, 168)
HOLE, HOLE_BACK = (36, 25, 50), (54, 40, 70)
GLINT = (128, 214, 222)
#: The tower: the two sides of its bucket chain, the chain's top and foot, and
#: the bin's rim, which is the top deck.
CHAIN, CHAIN_TOP, CHAIN_FOOT, RIM = (290, 362), 130, 424, 162


def boards(p, x0, x1, y, high=14):
    def joints():
        for x in range(int(x0) + 38, int(x1), 38):
            p.line(f"M {x},{y} V {y + high}", 2)
    p.shape(west.box(x0, y, x1, y + high, 2), west.WOOD, 3, (0, 5), (0, 3), joints)


def lump(p, x, y, r, seed=0):
    """A lump of coal."""
    rng = random.Random(seed)
    points = [(x + r * dx * rng.uniform(.86, 1.1), y + r * dy * rng.uniform(.86, 1.1))
              for dx, dy in ((-1, .1), (-.6, -.8), (.2, -1), (.9, -.5), (1, .4), (.4, .9), (-.6, .8))]
    p.shape(west.poly(points), COAL_DARK, max(1.6, r * .2), (r * .4, 0), r * .2)
    p.fill(west.poly([(x - r * .4, y - r * .5), (x + r * .15, y - r * .65), (x - r * .1, y - r * .15)]), COAL_LIGHT)


def tower(p):
    """The way up from the halt: three landings, then a chain of buckets to the
    rim of the bin."""
    for a, b in (((30, 640), (246, 470)), ((246, 640), (30, 470)), ((246, 700), (440, 480)), ((440, 700), (246, 480)), ((246, 440), (440, 250)), ((440, 440), (246, 250))):
        beam(p, a, b, 7, DEEP, 2.4)
    for x, top in ((30, 420), (246, 112), (440, 112)):
        beam(p, (x, top), (x, 716), 13)
        p.shape(west.box(x - 20, 706, x + 20, 720, 2), IRON, 3, (0, 4), 0)
    beam(p, (236, 118), (450, 118), 13)
    # The chain and its wheels.
    mid = sum(CHAIN) / 2
    for x in CHAIN:
        p.line(f"M {x},{CHAIN_TOP + 36} V {CHAIN_FOOT - 36}", 7)
        p.line(f"M {x},{CHAIN_TOP + 36} V {CHAIN_FOOT - 36}", 3, IRON_LIGHT)
        for y in range(CHAIN_TOP + 46, CHAIN_FOOT - 36, 16):
            p.fill(west.oval(x, y, 2.4), west.INK)
    p.line(f"M {mid},118 V {CHAIN_TOP + 36} M 246,{CHAIN_FOOT - 36} H 440", 7, west.INK)
    for y in (CHAIN_TOP + 36, CHAIN_FOOT - 36):
        p.shape(west.oval(mid, y, 38), IRON, 3.4, (8, 5), 3)
        p.shape(west.oval(mid, y, 25), DEEP, 2.6, 0, 0)
        for dx, dy in ((1, 0), (0, 1)):
            p.line(f"M {mid - 25 * dx},{y - 25 * dy} L {mid + 25 * dx},{y + 25 * dy}", 5, IRON_LIGHT)
        p.shape(west.oval(mid, y, 8), west.GOLD, 2.6, 2, 0)
    # The halt goes on under the tower.
    p.shape(west.box(0, 632, 200, 648), IRON, 3, (0, 6), (0, 3))
    boards(p, 0, 200, 620)
    boards(p, 140, 246, 556)
    boards(p, 24, 130, 492)
    boards(p, 140, 246, 428)
    boards(p, 400, 500, RIM)
    lantern(p, 30, 406, 11)
    lantern(p, 440, 96, 11)


def bucket(p):
    """One bucket of the chain. Its rim, at y 12, is what a traveler stands on."""
    p.line("M 48,12 V 0", 5)
    p.shape(west.poly([(16, 14), (80, 14), (72, 58), (62, 66), (34, 66), (24, 58)]), west.CORAL, 3.4, (12, 4), (4, 3),
            lambda: p.fill(west.box(10, 34, 86, 41), west.GOLD))
    p.shape(west.box(12, 11, 84, 21, 3), IRON_LIGHT, 3, (0, 4), (0, 2))
    rivets(p, (20, 76), 16, 1.8)


def belt(p, t):
    """The belt that brings the coal to the bin: 56 to the left in one loop."""
    p.shape(west.box(4, 178, 606, 192, 3), IRON, 3, (0, 5), (0, 3))
    rivets(p, range(24, 600, 48), 185, 2)
    for n in range(12):
        x = 602 - 56 * t - 56 * n
        if 10 < x < 600:
            lump(p, x, 153, 10, 3)
        if 34 < x + 26 < 600:
            lump(p, x + 26, 156, 6, 5)
    p.shape(west.box(6, 162, 604, 175, 6), (62, 48, 76), 3, (0, 4), 0)
    for n in range(23):
        x = 628 - 28 * ((t * 2) % 1) - 28 * n
        if 12 < x < 598:
            p.line(f"M {x},163 V 174", 2.6, COAL_LIGHT)
    for x in (14, 596):
        p.shape(west.oval(x, 169, 11), IRON_LIGHT, 3, 3, 2)
        p.fill(west.oval(x, 169, 3), west.INK)


def pour(p, t):
    """The coal that falls from the chute, and its dust on the load."""
    rng = random.Random(11)
    p.fill(west.poly([(36, 448), (64, 448), (69, 514), (31, 514)]), COAL_DARK, .8)
    for n in range(15):
        fall = (n / 15 + t) % 1
        lump(p, 50 + rng.uniform(-15, 15) * (.6 + fall * .5), 446 + 66 * (fall * .55 + fall * fall * .45), rng.uniform(4.4, 7.4), n)
    for n in range(8):
        age = (n / 8 + t * (1 if n % 2 else 2)) % 1
        side = -1 if n % 2 else 1
        p.fill(west.oval(50 + side * (12 + 34 * age), 511 - 13 * age, 5 + 8 * age), COAL_LIGHT, .62 * (1 - age))


#: The hollows of the mine: (x0, y0, x1, y1).
HALLS = ((54, 20, 990, 162), (860, -140, 990, 30), (290, -140, 990, -10), (290, -176, 400, -130))


def moon(p):
    """The moon, with its mine cut open."""
    for a, b in (((330, 330), (290, 716)), ((420, 340), (460, 716)), ((880, 340), (840, 716)), ((980, 330), (1020, 716))):
        beam(p, a, b, 13)
    for a, b in (((322, 420), (452, 660)), ((428, 420), (298, 660)), ((872, 420), (1012, 660)), ((988, 420), (848, 660))):
        beam(p, a, b, 8, DEEP, 2.4)
    outline = [(56, 164), (56, 214), (112, 268), (250, 332), (420, 362), (600, 388), (770, 354), (940, 374), (1110, 322), (1214, 204),
               (1250, 62), (1228, -84), (1172, -160), (1146, -180), (112, -180), (84, -116), (40, -40), (30, 20), (56, 40)]

    def marks():
        rng = random.Random(4)
        # Seams of coal go through it on a slope.
        for k, (y, thick) in enumerate(((-150, 26), (-60, 40), (60, 24), (190, 46), (290, 30))):
            top = [(x, y + x * .07 + 9 * ((x // 90) % 2) - 4) for x in range(-10, 1290, 45)]
            low = [(x, v + thick + 7 * ((x // 45) % 2)) for x, v in reversed(top)]
            p.fill(west.poly([*top, *low]), COAL_DARK if k % 2 else west.blend(COAL, COAL_DARK, .5))
        for x, y, r in ((160, 236, 30), (1130, 150, 40), (1172, -20, 24), (690, 262, 34), (520, 318, 20), (930, 296, 26), (190, -96, 22), (1080, 262, 16)):
            p.fill(west.oval(x, y, r, r * .72), COAL_DARK)
            p.fill(west.oval(x + r * .12, y + r * .16, r * .82, r * .52), west.blend(COAL, west.INK, .28))
            p.line(f"M {x - r * .8},{y + r * .5} Q {x},{y + r * .98} {x + r * .8},{y + r * .5}", 3, COAL_LIGHT)
        for _ in range(46):
            x, y = rng.uniform(80, 1210), rng.uniform(-150, 340)
            r = rng.uniform(2.6, 5.4)
            p.fill(west.poly([(x, y - r * 1.7), (x + r, y), (x, y + r * 1.7), (x - r, y)]), GLINT if rng.random() < .55 else west.WARM, .85)
    p.shape(west.poly(west.soft([*outline, outline[0]], 60, 3.0, 9)[:-1]), COAL, 6, (30, 16), (6, 7), marks)
    # The mine: one ink line round all its hollows, then the dark in them.
    for x0, y0, x1, y1 in HALLS:
        p.fill(west.box(x0 - 5, y0 - 5, x1 + 5, y1 + 5, 8), west.INK)
    for x0, y0, x1, y1 in HALLS:
        p.fill(west.box(x0, y0, x1, y1, 4), HOLE)
    # The shaft is open to the sky, with a collar of timber.
    p.fill(west.box(290, -188, 400, -172), HOLE)
    for x in (282, 396):
        p.shape(west.box(x, -194, x + 12, -140, 2), west.WOOD, 2.8, (4, 0), 2)
    rng = random.Random(8)
    for x0, y0, x1, y1 in HALLS[:1] + HALLS[2:3]:
        for x in range(x0 + 70, x1 - 60, 118):
            h = rng.uniform(24, 46)
            p.fill(west.poly([(x - 40, y1), (x - 22, y1 - h), (x + 8, y1 - h * 1.25), (x + 34, y1 - h * .7), (x + 48, y1)]), HOLE_BACK)
        for _ in range(11):
            x, y, r = rng.uniform(x0 + 20, x1 - 20), rng.uniform(y0 + 16, y1 - 40), rng.uniform(2.2, 4)
            p.fill(west.poly([(x, y - r * 1.7), (x + r, y), (x, y + r * 1.7), (x - r, y)]), GLINT, .8)
    # Pit props hold the roof.
    for xs, y0, y1 in (((112, 300, 480, 660, 840), 20, 162), ((430, 600, 770), -140, -10)):
        for x in xs:
            p.shape(west.box(x - 6, y0 + 10, x + 6, y1), west.WOOD, 2.8, (4, 0), 2)
            p.shape(west.box(x - 34, y0, x + 34, y0 + 12, 2), west.WOOD, 2.8, (0, 4), (0, 2))
    boards(p, 610, 990, 162, 10)
    boards(p, 290, 860, -10, 10)
    boards(p, 930, 990, 104, 11)
    boards(p, 870, 924, 46, 11)
    boards(p, 290, 342, -66, 11)
    boards(p, 348, 400, -123, 11)
    for x, y in ((206, 58), (570, 58), (750, 58), (515, -102), (685, -102), (925, -102)):
        p.line(f"M {x},{y - 38} V {y - 14}", 3)
        lantern(p, x, y, 10)
    # On top: the miners' hut, the pole of their `banner`, and what they have dug.
    p.puffs([(890, -190, 17), (918, -200, 21), (950, -193, 18), (974, -187, 11)], (74, 58, 92), 3.4, 2, .16)
    p.shape(west.box(560, -262, 690, -180), west.WOOD, 3.6, (12, 0), (4, 0),
            lambda: [p.line(f"M {x},-262 V -180", 2) for x in range(582, 690, 22)])
    p.shape(west.poly([(544, -258), (625, -304), (706, -258)]), west.CORAL, 3.6, (0, 7), (0, 4))
    p.shape(west.box(608, -240, 642, -180, 3), DEEP, 3, 0, 0)
    p.shape(west.box(656, -238, 680, -214, 2), LAMP, 3, 0, 0)
    p.line("M 760,-180 V -290", 7)
    p.line("M 760,-180 V -290", 3, IRON_LIGHT)


def banner(p, t):
    """The miners' flag, which waves from its pole at x 763."""
    def wave(share, y):
        return 763 + 70 * share, y + 6.5 * share * math.sin(math.tau * (share * .9 - t))
    top = [wave(n / 8, -288 + 5 * n / 8) for n in range(9)]
    low = [wave(n / 8, -244 - 5 * n / 8) for n in range(9)]
    p.shape(west.poly([*top, wave(.74, -266), *reversed(low)]), west.GOLD, 3.2, (0, 7), (0, 3))
    x, y = wave(.36, -266)
    p.shape(west.oval(x, y, 9), COAL_DARK, 2.2, 2, 1)


#: Each has its frame as its body: the map puts floors and walls on the art.
PIECES = {
    "frontier_coal_tower": Piece((0, 72, 500, 720), toon(tower), px=2.0, body=(0, 72, 500, 720)),
    "frontier_coal_bucket": Piece((0, 0, 96, 72), toon(bucket), px=2.0),
    "frontier_coal_belt": Piece((0, 138, 610, 200), toon(belt), px=2.0, frames=8, frame_ms=70, body=(0, 138, 610, 200)),
    "frontier_coal_pour": Piece((0, 442, 100, 522), toon(pour), px=2.0, frames=8, frame_ms=60, body=(0, 442, 100, 522)),
    "frontier_coal_banner": Piece((756, -304, 844, -228), toon(banner), px=2.0, frames=8, frame_ms=110, body=(756, -304, 844, -228)),
    "frontier_coal_moon": Piece((0, -312, 1260, 720), toon(moon), px=1.5, body=(0, -312, 1260, 720)),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
