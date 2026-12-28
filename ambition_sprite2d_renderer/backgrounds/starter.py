"""The scene of the theme `starter`, the one that a new game has: a clear
morning over soft green hills.

It says nothing about the game that is played in front of it: no building, no
sign, no path. It is a cartoon, as the ground is (`terrain/starter_skin.py`):
flat colour, a hard shade, and ink that is paler the farther a thing is. The
hills lean to blue and are paler than the ground, so the ground is seen first.

Each layer meets itself at the left and the right edge of its panel: a hill is
a sum of whole waves, and a tree stays away from the edge.
"""

from __future__ import annotations

import math
import random

import numpy as np

from ..authoring.toon_pen import Toon, blend, box, oval, path
from .artkit import Art
from .parts import HORIZON

#: The pen's units across the panel.
N = 1000.0
BASE = HORIZON * N

SKY = ((58, 142, 214), (92, 176, 232), (166, 218, 240), (252, 242, 212))
CLOUD = (255, 253, 246)
CLOUD_SHADE = (206, 226, 240)
SUN = (255, 244, 196)
#: From far to near: (colour of the hill, colour of its lit top).
MOUNTAIN = ((158, 200, 222), (188, 220, 232))
FAR = ((150, 206, 178), (184, 226, 186))
MIDDLE = ((124, 192, 146), (164, 216, 154))
NEAR = ((92, 166, 122), (130, 194, 130))
#: What the ink leans to at each distance.
AIR = (132, 176, 196)


def _layer(art: Art, pen: Toon) -> np.ndarray:
    layer = np.asarray(pen.image(0, 0, N, N, (art.n, art.n)), np.float32).copy()
    layer[:, :, 3] /= 255.0
    return layer


def _crest(level: float, *waves):
    """The top of a range of hills. A wave is (whole waves across the panel, height, phase)."""
    return lambda x: level - sum(h * math.sin(math.tau * (n * x / N) + p) for n, h, p in waves)


def _hills(pen: Toon, crest, tones, ink: float, lit: float) -> None:
    """A range: its body, a lit band along its top, and its line."""
    top = [(x, crest(x)) for x in range(-20, 1021, 10)]
    pen.fill(path(top) + f" L 1020,{N} L -20,{N} Z", tones[1])
    pen.fill(path([(x, y + lit + lit * .5 * math.sin(math.tau * 3 * x / N)) for x, y in top]) + f" L 1020,{N} L -20,{N} Z", tones[0])
    pen.line(path(top), ink)


def _cloud(pen: Toon, x: float, y: float, s: float, tag: int) -> None:
    """A cloud on a flat foot."""
    rng = random.Random(f"starter cloud {tag}")
    lumps = [(x + (i - 2.5) * 19 * s, y - (2.6 - abs(i - 2.5)) * rng.uniform(6, 10) * s, (11 + (2.6 - abs(i - 2.5)) * 5) * s) for i in range(6)]
    key = pen._key()
    pen.out.append(f'<clipPath id="{key}"><path d="{box(x - 120 * s, y - 120 * s, x + 120 * s, y + 5 * s)}"/></clipPath><g clip-path="url(#{key})">')
    for tone, dx, dy, k in ((CLOUD_SHADE, 0, 0, 1.0), (CLOUD, -2.4 * s, -4.4 * s, .94)):
        pen.fill(" ".join(oval(a + dx, b + dy, r * k) for a, b, r in lumps), tone, turn=' fill-rule="nonzero"')
    pen.out.append("</g>")


def _tree(pen: Toon, x: float, foot: float, s: float, tone, ink: float) -> None:
    """A round tree of three tufts on a short trunk."""
    trunk = blend((150, 112, 84), AIR, .35)
    pen.shape(box(x - 2.4 * s, foot - 15 * s, x + 2.4 * s, foot + 3 * s, 1), trunk, ink, 1.4 * s, 0)
    pen.puffs([(x - 9 * s, foot - 21 * s, 9 * s), (x + 9 * s, foot - 21 * s, 9 * s), (x, foot - 32 * s, 12 * s), (x, foot - 22 * s, 10 * s)], tone, ink, 0, .16)


def _sky(art: Art) -> np.ndarray:
    pen = Toon(blend((60, 90, 130), AIR, .6), (120, 160, 200), (255, 255, 250))
    pen.fill(box(0, 0, N, N), SKY[-1])
    pen.fill(box(0, 0, N, BASE + 40), pen.fall(*SKY))
    for r, a in ((92, .22), (66, .35)):
        pen.fill(oval(690, 352, r), SUN, a)
    pen.fill(oval(690, 352, 42), SUN)
    for x, y, s, tag in ((170, 340, 1.0, 1), (452, 288, .72, 2), (868, 424, .8, 3), (330, 452, .55, 4), (590, 462, .46, 5), (300, 196, .8, 6), (780, 178, 1.0, 7), (560, 96, .7, 8), (120, 96, .8, 9)):
        _cloud(pen, x, y, s, tag)
    _hills(pen, _crest(BASE - 4, (2, 26, .4), (3, 15, 2.1), (5, 7, 1.0)), MOUNTAIN, 1.6, 17)
    layer = _layer(art, pen)
    layer[:, :, 3] = 1.0
    return layer


def _far(art: Art) -> np.ndarray:
    pen = Toon(blend((44, 82, 92), AIR, .45), (96, 150, 168), (255, 255, 226))
    back, front = _crest(BASE + 18, (2, 20, 2.6), (3, 13, .3), (7, 3, 1.4)), _crest(BASE + 52, (1, 16, 1.2), (3, 14, 3.4), (5, 6, .2))
    _hills(pen, back, FAR, 1.8, 12)
    rng = random.Random("starter far trees")
    for x0, count in ((96, 4), (372, 3), (618, 5), (852, 3)):
        for i in range(count):
            x = x0 + i * rng.uniform(17, 25)
            _tree(pen, x, back(x) + 3, rng.uniform(.62, .9), blend(FAR[0], (70, 140, 130), .35), 1.5)
    _hills(pen, front, MIDDLE, 2.0, 13)
    return _layer(art, pen)


def _near(art: Art) -> np.ndarray:
    pen = Toon(blend((30, 58, 66), AIR, .22), (56, 116, 126), (248, 255, 206))
    crest = _crest(BASE + 66, (1, 14, 4.2), (2, 20, .9), (5, 6, 2.0))
    for x, s in ((74, 1.75), (128, 1.3), (398, 1.5), (640, 1.25), (692, 1.9), (752, 1.4), (928, 1.35)):
        _tree(pen, x, crest(x) + 6, s, (82, 158, 118), 2.3)
    _hills(pen, crest, NEAR, 2.4, 13)
    rng = random.Random("starter bushes")
    for x0 in (204, 304, 520, 842):
        y = crest(x0) + 16
        pen.puffs([(x0 + (i - 1.5) * 15, y - (6 if i in (1, 2) else 0) - rng.uniform(0, 3), 11 + (3 if i in (1, 2) else 0)) for i in range(4)], (102, 176, 122), 2.2, 0, .16)
        lump = path([(x0 - 44, y + 9), (x0 - 20, y + 5), (x0 + 20, y + 5), (x0 + 44, y + 9)])
        pen.fill(lump + f" L {x0 + 44},{y + 34} L {x0 - 44},{y + 34} Z", NEAR[0]); pen.line(lump, 1.4, blend(NEAR[0], pen.ink, .5))
    for _ in range(46):                                             # short strokes of grass on the slope
        x = rng.uniform(16, 984); y = crest(x) + rng.uniform(30, 170)
        pen.line(f"M {x - 4:.1f},{y:.1f} q 2,-5 3.4,-7 M {x:.1f},{y:.1f} q .4,-6 2.4,-9", 1.5, blend(NEAR[0], (40, 104, 100), .4))
    return _layer(art, pen)


def _air(art: Art) -> np.ndarray:
    """The last of the morning mist: flat streaks low over the hills."""
    pen = Toon(AIR, AIR, CLOUD)
    for x, y, half, thick in ((168, 612, 104, 7), (246, 625, 70, 5), (505, 604, 92, 6), (585, 618, 118, 7), (838, 609, 110, 7), (772, 622, 62, 5)):
        pen.fill(path([(x - half, y), (x - half * .5, y - thick), (x + half * .2, y - thick * .7), (x + half * .6, y - thick), (x + half, y),
                       (x + half * .5, y + thick * .8), (x - half * .3, y + thick * .6)], True), CLOUD, .3)
    return _layer(art, pen)


def starter(layer_key: str, art: Art) -> np.ndarray:
    if layer_key == "sky":
        return _sky(art)
    if layer_key == "far_backplate":
        return _far(art)
    if layer_key == "near_background":
        return _near(art)
    return _air(art)
