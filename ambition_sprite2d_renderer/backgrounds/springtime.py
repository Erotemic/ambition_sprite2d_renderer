"""The scene of Springtime, the capital of the Evil dimension.

Over the rest of the dimension the sky is old blood under a lid of ash. Here it
is a fine spring morning, pale blue and peach, and it always is: the Ministry
of Seasons sees to it. The city is white and clean and in full bloom, and each
line in it goes to one dome: the rays of the sky are those of a poster. It
must be pretty; that is what is wrong with it.

It is a cartoon, as the street is (`authoring.toon_pen`): ink, flat colour and
a hard shade. The ink is paler the farther a thing is, so the street is seen
first.

A satire of a regime that is proud of its taste. The marks are the invented
ones of `evil_faction_mark`; no real symbol is drawn here.
"""

from __future__ import annotations

import math
import random

import numpy as np

from ..authoring.toon_pen import Toon, blend, box, oval, path, poly
from ..evil_faction_mark import mark_points
from .artkit import Art
from .parts import HORIZON, fog, vignette

#: The pen's units across the panel.
N = 1000.0
BASE = HORIZON * N

SKY = ((96, 176, 222), (150, 208, 232), (206, 230, 232), (255, 232, 206))
CLOUD = (255, 246, 240)
FAR = (226, 212, 228)
NEAR = (250, 236, 222)
ROOF = (214, 128, 142)
RED = (196, 34, 44)
GOLD = (240, 186, 78)
PINK = (250, 158, 188)
HEDGE = (104, 164, 118)
WINDOW = (255, 214, 150)


def _layer(art: Art, pen: Toon) -> np.ndarray:
    layer = np.asarray(pen.image(0, 0, N, N, (art.n, art.n)), np.float32).copy()
    layer[:, :, 3] /= 255.0
    return layer


def _cloud(pen: Toon, x, y, s, tag):
    rng = random.Random(f"cloud {tag}")
    row = [(x + (i - 3) * 15 * s, y - (3 - abs(i - 3)) * rng.uniform(3, 6) * s, rng.uniform(9, 13) * s + (3 - abs(i - 3)) * 2 * s) for i in range(7)]
    key = pen._key()
    pen.out.append(f'<clipPath id="{key}"><path d="{box(x - 130 * s, y - 90 * s, x + 130 * s, y + 4 * s)}"/></clipPath><g clip-path="url(#{key})">')
    pen.puffs(row, CLOUD, 1.5, 1.2)
    pen.out.append("</g>")
    pen.line(f"M {row[0][0] - 9 * s},{y + 4 * s} H {row[-1][0] + 9 * s}", 1.8)


def _dome(pen: Toon, x, base, s):
    """The Hall of the People: a dome too large for the people."""
    pen.shape(box(x - s * .64, base - s * .17, x + s * .64, base + 24, 1), FAR, 1.7, s * .05, 1.2)
    for i in range(-9, 10):
        if abs(i) > 5:
            pen.fill(box(x + i * s * .066 - s * .012, base - s * .12, x + i * s * .066 + s * .012, base - s * .02), blend(FAR, pen.ink, .45))
    pen.shape(box(x - s * .42, base - s * .36, x + s * .42, base, 1), FAR, 1.7, s * .06, 1.2)
    for i in range(-5, 6):
        pen.shape(box(x + i * s * .074 - s * .016, base - s * .31, x + i * s * .074 + s * .016, base - s * .02, 1), blend(FAR, (255, 255, 250), .4), 1, 1, 0)
    pen.shape(box(x - s * .46, base - s * .40, x + s * .46, base - s * .34, 2), FAR, 1.7, 1.4, 1)
    dome = f"M {x - s * .37},{base - s * .40} C {x - s * .39},{base - s * .62} {x - s * .22},{base - s * .80} {x},{base - s * .81} C {x + s * .22},{base - s * .80} {x + s * .39},{base - s * .62} {x + s * .37},{base - s * .40} Z"
    def ribs():
        for k in (-.7, -.36, 0, .36, .7):
            pen.line(f"M {x + k * s * .37},{base - s * .40} Q {x + k * s * .36},{base - s * .66} {x},{base - s * .82}", 1.2, blend(ROOF, pen.ink, .5))
    pen.shape(dome, blend(ROOF, FAR, .25), 1.9, (s * .09, 0), 1.6, ribs)
    pen.shape(box(x - s * .05, base - s * .90, x + s * .05, base - s * .79, 1), FAR, 1.5, 1.6, .8)
    pen.shape(f"M {x - s * .065},{base - s * .89} Q {x - s * .03},{base - s * .97} {x},{base - s * 1.04} Q {x + s * .03},{base - s * .97} {x + s * .065},{base - s * .89} Z", GOLD, 1.5, 1.6, .8)


def _house(pen: Toon, x, base, w, h, tag, tone=FAR, roof=ROOF, ink=1.5):
    """A house of the far city: a front, a roof and lit windows."""
    rng = random.Random(f"house {tag}")
    pen.shape(box(x, base - h, x + w, base + 20, 1), blend(tone, (255, 222, 206), rng.uniform(0, .5)), ink, w * .16, 1)
    kind = rng.random()
    if kind < .5:
        pen.shape(poly([(x - 2, base - h), (x + w * .5, base - h - w * .42), (x + w + 2, base - h)]), roof, ink, w * .1, 1)
    elif kind < .8:
        pen.shape(poly([(x - 2, base - h), (x + w * .18, base - h - w * .3), (x + w * .82, base - h - w * .3), (x + w + 2, base - h)]), roof, ink, w * .1, 1)
    else:
        pen.shape(box(x - 2, base - h - 3, x + w + 2, base - h + 2, 1), tone, ink, 1, .8)
    step = w / 3
    for j in range(max(1, int(h / 11))):
        for i in range(2):
            pen.fill(box(x + step * (i + .7), base - h + 5 + j * 10, x + step * (i + .7) + step * .5, base - h + 10 + j * 10), WINDOW if rng.random() < .7 else blend(tone, pen.ink, .4))


def _sky(art: Art) -> np.ndarray:
    pen = Toon((148, 118, 160), (150, 130, 184), (255, 255, 250))
    top = pen.fall(*SKY)
    pen.fill(box(0, 0, N, BASE + 4), top)
    # The rays of a poster stand on the dome.
    for i in range(-9, 10):
        a = i * math.pi / 19
        for k, tone in ((.034, .20), (.017, .16)):
            p0, p1 = a - k, a + k
            pen.fill(poly([(500, BASE)] + [(500 + math.sin(p) * 1100, BASE - math.cos(p) * 1100) for p in (p0, p1)]), (255, 252, 232), tone)
    for x, y, s, tag in ((120, 236, 1.0, 1), (322, 172, .8, 2), (706, 196, 1.05, 3), (892, 270, .85, 4), (246, 356, .7, 5), (782, 372, .66, 6), (520, 108, .6, 7), (60, 420, .5, 8), (944, 432, .5, 9)):
        _cloud(pen, x, y, s, tag)
    # The far city steps up to the dome.
    rng = random.Random("springtime city")
    for depth, tone in ((0, blend(FAR, SKY[2], .5)), (1, FAR)):
        for side in (-1, 1):
            u = 62.0 if depth else 84.0
            while u < 520:
                w = rng.uniform(15, 27)
                h = 14 + (18 if depth else 34) * max(0.0, 1 - u / 470) + rng.uniform(0, 13) + (0 if depth else 9)
                _house(pen, 500 + side * u - (w if side < 0 else 0), BASE + 6, w, h, (depth, side, round(u)), tone, blend(ROOF, tone, .25 if depth else .55), 1.4 if depth else 1.1)
                u += w + rng.uniform(1, 5)
    _dome(pen, 500, BASE + 6, 150)
    pen.puffs([(x, BASE + 9 + (i % 3), 7.5) for i, x in enumerate(range(-6, 1010, 10))], blend(PINK, FAR, .25), 1.4, 0)
    pen.fill(box(0, BASE + 11, N, N), pen.fall(blend(HEDGE, FAR, .45), blend(HEDGE, (40, 80, 80), .5)))
    layer = _layer(art, pen)
    layer[:, :, 3] = 1.0
    return layer


def _colonnades(art: Art) -> np.ndarray:
    """Two long colonnades with red banners. The middle is open to the dome."""
    pen = Toon((112, 72, 116), (150, 118, 170), (255, 253, 244))
    foot, top = 690.0, 612.0
    for u0, u1 in ((4, 120), (150, 270), (300, 420), (580, 700), (730, 850), (880, 996)):
        # Trees look over the roof.
        for i, x in enumerate(np.linspace(u0 + 14, u1 - 14, 5)):
            pen.puffs([(x + dx, top - 18 - dy, r) for dx, dy, r in ((-8, 0, 7.5), (8, 0, 7.5), (0, 6, 8.5))], blend(PINK, FAR, .2), 1.5, 0)
        pen.shape(box(u0 + 4, top, u1 - 4, foot + 46), (186, 142, 170), 1.7, 0, 0, lambda: pen.fill(box(u0, top - 2, u1, top + 13), (120, 82, 126)))
        xs = np.linspace(u0 + 8, u1 - 8, 9)
        for k in (1, 3, 5, 7):
            x = (xs[k] + xs[k - 1]) / 2
            cloth = poly([(x - 5, top + 4), (x + 5, top + 4), (x + 5.4, top + 50), (x, top + 45), (x - 5.4, top + 50)])
            pen.shape(cloth, RED, 1.3, 1.8, .8)
            pen.shape(oval(x, top + 22, 3.7), NEAR, .9, 0, 0)
            pen.fill(poly(mark_points((x, top + 22), 2.9)), (40, 20, 36))
        for x in xs:
            pen.shape(f"M {x - 2.6},{top} C {x - 3.8},{top + 40} {x - 3.4},{foot - 18} {x - 3},{foot - 3} L {x + 3},{foot - 3} C {x + 3.4},{foot - 18} {x + 3.8},{top + 40} {x + 2.6},{top} Z", NEAR, 1.4, 2, .8)
            pen.shape(box(x - 4.6, top - 1, x + 4.6, top + 4, 1.4), NEAR, 1.2, 1, .6)
            pen.shape(box(x - 4.8, foot - 6, x + 4.8, foot, 1.4), NEAR, 1.2, 1, .6)
        pen.shape(box(u0 - 1, top - 10, u1 + 1, top + .5, 1.6), NEAR, 1.7, 2, 1.2)
        pen.shape(box(u0 - 4, top - 16, u1 + 4, top - 8.6, 2.6), NEAR, 1.7, 2, 1.2)
        pen.shape(box(u0 - 3, foot - 1, u1 + 3, foot + 50, 1), blend(NEAR, FAR, .5), 1.7, 3, 1.2)
        pen.line(f"M {u0},{foot + 9} H {u1}", 1.2)
    return _layer(art, pen)


def _parade(art: Art) -> np.ndarray:
    """Clipped trees in a rank, all the same, and a clipped hedge."""
    pen = Toon((84, 40, 78), (128, 84, 146), (255, 252, 240))
    for k in range(20):
        x = 12 + k * 51.4
        # The rank opens in the middle, for the dome.
        if abs(x - 500) <= 120:
            continue
        pen.shape(f"M {x - 4.4},736 C {x - 2.4},716 {x - 2.4},700 {x - 1.8},680 L {x + 1.8},680 C {x + 2.4},700 {x + 2.4},716 {x + 4.4},736 Z", (150, 98, 104), 1.7, 1.4, .8)
        for y in (716, 709, 702):
            pen.line(f"M {x - 2.6},{y} l 5.2,-2", 1.2, (238, 236, 244))
        pen.puffs([(x + dx, 670 - dy, r) for dx, dy, r in ((-13, -4, 9), (13, -4, 9), (-9, 9, 10.5), (9, 9, 10.5), (0, 18, 10), (0, 0, 12))], PINK, 1.9, 1.3)
    rng = random.Random("parade hedge")
    pen.shape(box(-20, 727, 1020, 1020, 3), HEDGE, 2, 0, 3)
    for k in range(20):
        x = 37.7 + k * 51.4
        pen.shape(oval(x, 723, 9), HEDGE, 1.9, 3, 1.4)
        pen.fill(oval(x - 2, 720, 1.6), (255, 226, 236))
        pen.fill(oval(x + 3, 724, 1.6), (255, 226, 236))
    for _ in range(260):
        x, y = rng.uniform(4, 990), rng.uniform(738, 830)
        pen.line(f"M {x:.1f},{y:.1f} q 2.4,-3.4 4.8,0", 1.2, blend(HEDGE, (40, 84, 84), .5) if rng.random() < .7 else blend(HEDGE, (255, 255, 230), .35))
    pen.fill(box(0, 830, N, N), blend(HEDGE, (40, 84, 84), .4))
    return _layer(art, pen)


def springtime(layer_key: str, art: Art) -> np.ndarray:
    if layer_key == "sky":
        return _sky(art)
    if layer_key == "far_backplate":
        return _colonnades(art)
    if layer_key == "near_background":
        return _parade(art)
    # The air: a faint rose haze over the lawn. The petals are motes of the
    # engine.
    layer = art.blank()
    art.put(layer, fog(art, "rose haze", .72, .10), PINK, .12)
    vignette(art, layer, (110, 90, 150), .10)
    return layer
