"""The grotto behind the falls of the Bamboo Pass (`ninja_falls_grotto`, PvN
dimension), and the hollow stump in the cedar forest where it comes out.

Drawn in room coordinates (`_district_props`) on the numbers of
`ambition_content/generators/ninja_village/make_specs.py` (`grotto`): the
floor (y 512), the roof (to y 48), the pool (x 464..816, bed y 560) with its stones, and
the ledges (LEDGES: x0, x1, y) up to the shelf where the river leaves things.

- `grotto_cave`: the rock, the roots of the stump at the west end, the ledges
  with moss on them, small lights that grow on the wall, and the light that
  comes through the falls.
- `grotto_curtain`: the falls from behind. The water moves.
- `grotto_lost_property`: a shelf of what came over the falls: sandals, all of
  them left ones, a practice sword, a hat and an umbrella.
- `forest_hollow_stump`: the stump of an old cedar, with a way in.

No drop shadows.
"""

from __future__ import annotations

import math
import random
from typing import Dict

from ._district_props import Piece, targets
from ._toon_pen import blend, box, oval, path, poly, toon
from .ninja_village_props import PAL

W, FLOOR, CEIL = 1280, 512, 48
POOL, BED = (464, 816), 560
STONES = ((528, 576), (624, 672), (720, 768))
LEDGES = ((336, 432, 448), (432, 528, 384), (528, 608, 320), (640, 832, 288))
#: The falls, seen from behind: where a body goes out.
CURTAIN = (1144, 1256)
STUMP = (1560, 1704, 832)
STUMP_DOOR = (1608, 1656)

INK, COOL, WARM = (30, 28, 40), (34, 50, 82), (222, 240, 214)
ROCK, ROCK_DARK, ROCK_LIGHT = (92, 104, 106), (62, 74, 82), (134, 146, 136)
MOSS, MOSS_LIGHT = (92, 134, 76), (150, 184, 98)
ROOT, ROOT_LIGHT = (112, 76, 54), (160, 114, 78)
WATER, WATER_LIGHT, FOAM = (92, 172, 196), (164, 220, 228), (236, 250, 250)
STRAW, CLOTH, LACQUER = (214, 182, 112), (52, 74, 122), (178, 58, 48)
GLOW = (170, 236, 206)


def art(draw):
    return toon(draw, INK, COOL, WARM)


def _moss(p, x0, x1, y, seed):
    rng = random.Random(seed)
    x = x0
    pts = [(x0, y + 1)]
    while x < x1:
        step = rng.uniform(9, 17)
        pts += [(min(x + step / 2, x1), y + rng.uniform(6, 13)), (min(x + step, x1), y + rng.uniform(3, 5))]
        x += step
    p.shape(poly([(x0, y - 2), *pts, (x1, y - 2)]), MOSS, 1.8, 0, 0)
    p.line(f"M {x0 + 3},{y} H {x1 - 3}", 2.0, MOSS_LIGHT)


def _hanging(p, x, length, half):
    """A tooth of rock that hangs from the roof."""
    p.shape(path([(x - half, CEIL - 6), (x - half * .5, CEIL + length * .5), (x, CEIL + length), (x + half * .55, CEIL + length * .45), (x + half, CEIL - 6)]) + " Z", ROCK, 2.6, (half * .4, 0), 2)


def cave(p):
    p.fill(box(16, CEIL - 8, W - 16, FLOOR), ROCK_DARK)
    # Big flat faces of the rock at the back, the near ones lighter.
    rng = random.Random("grotto")
    for row, (y, tone) in enumerate(((120, .10), (232, .18), (352, .26))):
        for n in range(8):
            x = 40 + n * 164 + (row % 2) * 70 + rng.uniform(-18, 18)
            w, h = rng.uniform(74, 104), rng.uniform(44, 66)
            face = path([(x - w, y + h * .3), (x - w * .6, y - h * .8), (x + w * .3, y - h), (x + w * .95, y - h * .2), (x + w * .5, y + h * .9), (x - w * .5, y + h)], True)
            p.fill(face, blend(ROCK_DARK, ROCK, tone * 2.4))
            p.line(path([(x - w * .6, y - h * .8), (x + w * .3, y - h), (x + w * .95, y - h * .2)]), 1.6, blend(ROCK_DARK, ROCK_LIGHT, .38))
    # The light of the falls comes in from the east, in steps.
    for k, reach in enumerate((460, 320, 190)):
        p.fill(poly([(W - 16, CEIL), (W - 40 - reach * .7, CEIL), (W - 16 - reach, FLOOR), (W - 16, FLOOR)]), blend(ROCK_DARK, WATER_LIGHT, .55), .20)
    for x, length, half in ((250, 60, 20), (300, 34, 14), (520, 78, 24), (572, 40, 15), (850, 66, 22), (905, 96, 24), (1040, 44, 18)):
        _hanging(p, x, length, half)
    # Small lights that grow in the cracks.
    for x, y in ((286, 262), (308, 276), (402, 214), (690, 176), (716, 188), (742, 172), (936, 300), (958, 316), (1012, 252)):
        p.fill(oval(x, y, 13), GLOW, .16)
        p.line(f"M {x},{y + 9} V {y + 3}", 2, (210, 226, 200))
        p.shape(path([(x - 6, y + 3), (x - 4, y - 4), (x + 4, y - 4), (x + 6, y + 3)]) + " Z", GLOW, 1.6, 0, 0)
    _roots(p)
    # The pool's far bank.
    a, b = POOL
    p.shape(path([(a - 30, FLOOR), (a + 10, FLOOR - 13), (a + 96, FLOOR - 9), (a + 190, FLOOR - 16), (b - 60, FLOOR - 8), (b + 26, FLOOR)]) + " Z", ROCK, 2.4, (0, 4), 1.6)
    # The pool: its dark water at the back, and the stones that stand in it.
    p.fill(box(a, FLOOR + 2, b, BED), (40, 62, 74))
    p.fill(poly([(a, FLOOR + 2), (b, FLOOR + 2), (b - 40, FLOOR + 20), (a + 60, FLOOR + 16)]), WATER, .30)
    for n, (x0, x1) in enumerate(STONES):
        p.shape(path([(x0, FLOOR), (x0 - 3, FLOOR + 14), (x0 - 10, BED), (x1 + 9, BED), (x1 + 4, FLOOR + 18), (x1, FLOOR)]) + " Z", ROCK, 2.8, (8, 0), 2)
        p.line(f"M {x0},{FLOOR + 1} H {x1}", 4.0)
        _moss(p, x0, x1, FLOOR, f"stone {n}")
    for n, (x0, x1, y) in enumerate(LEDGES):
        w = x1 - x0
        p.shape(path([(x0, y), (x0 + 5, y + 15), (x0 + w * .26, y + 25), (x0 + w * .52, y + 40), (x0 + w * .76, y + 23), (x1 - 4, y + 13), (x1, y)]) + " Z", ROCK, 3.0, (0, 9), 2,
                lambda x0=x0, w=w, y=y: p.line(f"M {x0 + w * .3},{y + 12} l {w * .12},14 M {x0 + w * .66},{y + 10} l {w * -.05},16", 1.6, ROCK_DARK))
        p.line(f"M {x0},{y + 1} H {x1}", 4.4)
        _moss(p, x0, x1, y, n)


def _roots(p):
    """The way up into the stump: roots round a hole, and rungs in it."""
    p.fill(path([(34, FLOOR), (30, 420), (44, 372), (74, 356), (106, 372), (118, 420), (116, FLOOR)]) + " Z", (24, 18, 22))
    p.fill(poly([(58, FLOOR), (66, 380), (84, 380), (94, FLOOR)]), (250, 226, 176), .30)
    for y in (410, 436, 462, 488):
        p.line(f"M 52,{y} H 100", 7)
        p.line(f"M 52,{y} H 100", 3.4, ROOT_LIGHT)
    for pts, w in ((((96, 40), (128, 150), (112, 270), (130, 390), (124, 514)), 17), (((40, 40), (26, 180), (40, 300), (26, 420), (30, 514)), 19),
                   (((150, 40), (176, 130), (160, 220), (190, 300)), 10), (((70, 40), (78, 170), (64, 300), (80, 356)), 13), (((206, 40), (214, 96), (232, 150)), 7)):
        p.line(path(list(pts)), w + 5)
        p.line(path(list(pts)), w, ROOT)
        p.line(path([(x - w * .2, y) for x, y in pts]), w * .22, ROOT_LIGHT)


def curtain(p, t):
    """The falls from behind: a sheet of light with threads in it."""
    x0, x1 = CURTAIN
    p.fill(poly([(x0 - 18, CEIL), (x1 + 8, CEIL), (x1 + 14, FLOOR), (x0 - 26, FLOOR)]), WATER_LIGHT, .30)
    p.fill(poly([(x0, CEIL), (x1, CEIL), (x1 + 5, FLOOR), (x0 - 7, FLOOR)]), WATER_LIGHT, .86)
    rng = random.Random("curtain")
    for n in range(26):
        x, phase, length = rng.uniform(x0 + 4, x1 - 5), rng.random(), rng.uniform(46, 120)
        y = CEIL + ((phase + t) % 1.0) * (FLOOR - CEIL + length) - length
        a, b = max(CEIL, y), min(FLOOR - 4, y + length)
        if b - a > 6:
            p.line(f"M {x},{a} L {x + 1},{b}", rng.uniform(2.0, 4.6), FOAM if n % 3 else WATER, .85)
    for n in range(9):
        x = x0 - 8 + n * (x1 - x0 + 18) / 8
        r = 9 + 3.2 * math.sin(math.tau * (t + n * .37))
        p.shape(oval(x, FLOOR - 4, r, r * .7), FOAM, 1.8, 0, 0)
    # The rock on each side of it.
    p.shape(path([(x0 - 34, CEIL - 6), (x0 - 12, 130), (x0 - 24, 240), (x0 - 10, 350), (x0 - 28, 450), (x0 - 20, FLOOR), (x0 - 52, FLOOR), (x0 - 48, 300), (x0 - 60, CEIL - 6)]) + " Z", ROCK, 3.0, (-6, 0), 2)
    p.shape(path([(x1 + 20, CEIL - 6), (x1 - 2, 160), (x1 + 8, 330), (x1 - 2, 440), (x1 + 4, FLOOR), (x1 + 30, FLOOR), (x1 + 30, CEIL - 6)]) + " Z", ROCK, 3.0, (6, 0), 2)


def _sandal(p, x, y, strap):
    """A straw sandal, seen from over the foot: a left one."""
    p.shape(path([(x - 6, y), (x - 7, y - 12), (x - 3, y - 23), (x + 4, y - 24), (x + 7, y - 14), (x + 5, y - 3), (x + 1, y + 2)], True), STRAW, 1.8, 2, 1)
    p.line(f"M {x + 2},{y - 19} L {x - 5},{y - 9} M {x + 2},{y - 19} L {x + 5},{y - 9}", 2.4, strap)


def lost_property(p):
    """880..1080, on the floor (y 512)."""
    for x in (892, 1068):
        p.shape(box(x - 5, 386, x + 5, FLOOR, 2), ROOT, 2.6, 3, 1.6)
    for y in (430, 474):
        p.shape(box(878, y, 1082, y + 8, 2), ROOT_LIGHT, 2.6, (0, 3), 1.6)
    for n in range(7):
        _sandal(p, 912 + n * 23, 427, (LACQUER, CLOTH, (60, 44, 40))[n % 3])
    for n in range(3):
        _sandal(p, 912 + n * 23, 471, (CLOTH, LACQUER, CLOTH)[n])
    # A hat, a conch with no owner, and a wooden sword.
    p.shape(path([(986, 471), (1012, 446), (1038, 471)]) + " Q 1012,477 986,471 Z", STRAW, 2.2, (6, 0), 1.6, lambda: p.line("M 1012,446 L 1000,473 M 1012,446 L 1024,473", 1.4, (168, 134, 76)))
    p.shape(path([(1050, 471), (1046, 462), (1054, 452), (1064, 458), (1064, 469)], True), (236, 196, 170), 2.0, 2, 1)
    p.shape(poly([(1092, 512), (1098, 512), (1090, 398), (1085, 396), (1085, 402)]), ROOT_LIGHT, 2.2, 2, 1)
    p.shape(box(1086, 478, 1102, 483, 1), ROOT, 1.8, 0, 0)
    # An umbrella, open, on the floor.
    p.shape(path([(886, 512), (890, 492), (918, 480), (946, 492), (950, 512)]) + " Z", LACQUER, 2.6, (6, 0), 2, lambda: p.line("M 918,480 L 904,512 M 918,480 L 932,512", 1.6, (120, 36, 36)))
    # The board over the shelf. The room writes on it.
    p.shape(box(862, 356, 1098, 388, 3), ROOT, 2.8, (0, 5), 2)
    p.line("M 870,361 H 1090", 1.6, ROOT_LIGHT)


def hollow_stump(p):
    x0, x1, g = STUMP
    a, b = STUMP_DOOR
    # The roots, the trunk and its broken top.
    p.shape(path([(x0 - 4, g), (x0 + 16, g - 16), (x0 + 26, g - 58), (x0 + 24, g - 100)]) + f" L {x0 + 34},{g - 112} L {x0 + 46},{g - 98} L {x0 + 60},{g - 118} L {x0 + 78},{g - 101} L {x0 + 94},{g - 115} L {x0 + 108},{g - 100} L {x0 + 122},{g - 105} "
            f"C {x1 - 26},{g - 70} {x1 - 20},{g - 24} {x1 + 4},{g} Z", ROOT, 3.2, (12, 0), 3,
            lambda: [p.line(path([(x0 + q, g - 98), (x0 + q - 3, g - 60), (x0 + q - (72 - q) * .16, g - 4)]), 2.0, blend(ROOT, INK, .45)) for q in (36, 52, 94, 108, 120)])
    p.shape(path([(a - 3, g), (a - 5, g - 48), (a + 8, g - 82), (a + 24, g - 90), (b - 8, g - 80), (b + 5, g - 46), (b + 3, g)]) + " Z", (24, 18, 22), 3.0, 0, 0)
    p.fill(path([(a + 6, g), (a + 10, g - 26), (b - 10, g - 26), (b - 6, g)]) + " Z", (250, 226, 176), .10)
    _moss(p, x0 + 28, x0 + 60, g - 97, "stump")
    _moss(p, x1 - 38, x1 - 8, g - 22, "stump foot")
    for x, y in ((x1 - 28, g - 62), (x1 - 22, g - 50), (x1 - 30, g - 40)):
        p.shape(path([(x - 8, y), (x - 4, y - 7), (x + 7, y - 6), (x + 10, y)]) + " Z", (228, 190, 132), 1.8, 1, 1)


PIECES: Dict[str, Piece] = {
    "grotto_cave": Piece((16, CEIL, W - 16, BED), art(cave)),
    "grotto_curtain": Piece((1080, CEIL, W - 16, FLOOR), art(curtain), frames=10, frame_ms=80),
    "grotto_lost_property": Piece((856, 350, 1108, FLOOR), art(lost_property)),
    "forest_hollow_stump": Piece((STUMP[0] - 8, STUMP[2] - 134, STUMP[1] + 8, STUMP[2]), art(hollow_stump)),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
