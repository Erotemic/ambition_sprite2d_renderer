"""The charcoal burner's camp in the cedar forest (`ninja_village_forest`,
PvN dimension): between the first two cedars, on the forest floor.

Drawn in room coordinates (`_district_props`) on the numbers of
`ninja_village_props` (the forest's floor, y 832; cedar 0's trunk at x 312,
cedar 1's at x 680).

- `forest_kiln_smoke`: the smoke of the kiln's three vents, over the camp.
- `forest_kiln_camp`: an earth kiln, its stoking mouth
  glowing; cedar billets stacked to season; a lean-to of bark and poles
  against cedar 1, a straw mat and a kettle on a little fire in it; bales of
  charcoal in straw (tawara) by the door; an axe in a stump.

Everyday mountain things, drawn with care: no costume and no joke at the
culture's cost. Animations: ``idle``, 1 frame, and the smoke's loop. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import Batch
from .ninja_village_props import BARK, CEDAR, CEDAR_LIGHT, FOREST_FLOOR, PAL, TIMBER

G = FOREST_FLOOR
EARTH = (118, 92, 70)
EARTH_DARK = (84, 64, 50)
STRAW = (196, 170, 108)
STRAW_DARK = (150, 124, 74)
EMBER = (255, 140, 60)
#: The kiln's vents.
VENTS = ((384, G - 52), (430, G - 74), (468, G - 50))


def kiln_smoke(pen, t):
    """Wood smoke from the three vents, the wind from the west."""
    for n, (x, y) in enumerate(VENTS):
        TL.smoke(pen, (t + n * .29) % 1, (x, y + 1), (30, -(92 - n % 2 * 16)), (5.5, 11), count=7, look=TL.WOOD, ink=1.4, seed=20 + n, wobble=.08)


def camp(c, k):
    # The kiln: an earth dome, its mouth glowing. The smoke of its vents
    # moves: `forest_kiln_smoke`.
    kx = 424
    dome = c.mask(lambda p: (p.ellipse(kx, G, 74, 78), p.rect(kx - 74, G - 10, kx + 74, G)))
    c.put(dome * (c.y <= G), EARTH)
    c.tone(dome * (c.y <= G) * np.clip((c.x - kx) / 74, -1, 1), -0.25)
    c.put(dome * (c.y <= G) * c.mask(lambda p: [p.line([(kx - 70 + i * 3, G - 6 - i * 13), (kx + 70 - i * 3, G - 6 - i * 13)], 1.2) for i in range(5)]), EARTH_DARK, 0.7)
    mouth = c.mask(lambda p: (p.ellipse(kx - 20, G - 16, 16, 16), p.rect(kx - 36, G - 16, kx - 4, G)))
    c.put(mouth, (40, 20, 14))
    # A bed of coals. The fires here and under the kettle are the engine's
    # (`data/ignition_looks.ron`, `forest_kiln_camp`).
    c.put(c.mask(lambda p: [p.ellipse(kx - 31 + i * 2.8, G - 2.6 - (i * 5 % 3) * 0.9, 2.3, 1.7) for i in range(9)]), (92, 44, 32))
    c.put(c.mask(lambda p: [p.ellipse(kx - 30 + i * 4.2, G - 3.4, 1.7, 1.1) for i in range(6)]), EMBER)
    c.light(c.mask(lambda p: p.ellipse(kx - 20, G - 10, 40, 24), blur=10), EMBER, 0.35)
    vents = VENTS
    c.put(c.mask(lambda p: [p.ellipse(x, y, 5, 3) for x, y in vents]), (36, 26, 20))
    # Cedar billets stacked to season, ends out.
    b = Batch(c)
    for row in range(4):
        for col in range(4 - row % 2):
            x, y = 516 + col * 15 + (row % 2) * 7, G - 7 - row * 13
            b.add(CEDAR, 1.0, lambda p, x=x, y=y: p.ellipse(x, y, 7))
            b.add(CEDAR_LIGHT, 1.0, lambda p, x=x, y=y: p.ellipse(x, y, 4.4))
            b.add(scale(CEDAR, 0.7), 1.0, lambda p, x=x, y=y: p.ellipse(x, y, 1.2))
    b.draw()
    # The lean-to against cedar 1: bark slabs on a pole frame, open west.
    lx0, lx1, ridge = 586, 672, G - 104
    c.put(c.mask(lambda p: (p.line([(lx0 + 4, G), (lx0 + 4, G - 58)], 4), p.line([(lx0 - 6, G - 56), (lx1, ridge)], 4))), TIMBER)
    roof = c.mask(lambda p: p.poly([(lx0 - 14, G - 52), (lx1 + 2, ridge - 8), (lx1 + 2, ridge + 4), (lx0 - 12, G - 44)]))
    # Under the roof, the shade inside; then the roof over it.
    c.put(c.mask(lambda p: p.poly([(lx0 + 8, G), (lx0 + 8, G - 44), (lx1, ridge + 6), (lx1, G)])), (40, 30, 24))
    c.put(roof, BARK)
    c.put(roof * c.mask(lambda p: [p.line([(lx0 - 12 + i * 12, G - 50 - i * 6.3), (lx0 - 4 + i * 12, G - 42 - i * 6.3)], 1) for i in range(7)]), scale(BARK, 0.7))
    c.put(c.mask(lambda p: p.poly([(lx0 + 10, G), (lx1 - 4, G), (lx1 - 8, G - 5), (lx0 + 14, G - 5)])), STRAW)
    # The kettle on a little fire, in the lean-to's mouth.
    fx = lx0 + 30
    c.put(c.mask(lambda p: (p.line([(fx - 12, G), (fx, G - 30)], 2), p.line([(fx + 12, G), (fx, G - 30)], 2), p.line([(fx, G - 30), (fx, G - 22)], 1))), TIMBER)
    c.put(c.mask(lambda p: (p.ellipse(fx, G - 14, 8, 7), p.rect(fx - 3, G - 23, fx + 3, G - 20))), (50, 48, 52))
    c.put(c.mask(lambda p: (p.line([(fx - 8, G - 1), (fx + 8, G - 3)], 2.2), p.line([(fx - 8, G - 3), (fx + 8, G - 1)], 2.2))), (84, 54, 38))
    c.put(c.mask(lambda p: [p.ellipse(fx + dx, G - 1, 1.6, 0.9) for dx in (-4, 0, 4)]), EMBER)
    # Bales of charcoal in straw by the lean-to, tied twice.
    for x, y in ((694, G), (722, G), (708, G - 22)):
        bale = c.mask(lambda p: (p.ellipse(x, y - 11, 13, 11), p.rect(x - 13, y - 11, x + 13, y)))
        c.put(bale * (c.y <= y), STRAW)
        c.put(bale * (c.y <= y) * c.mask(lambda p: [p.rect(xx, y - 22, xx + 2, y) for xx in (x - 6, x + 5)]), STRAW_DARK)
        c.put(c.mask(lambda p: [p.ellipse(x + dx, y - 11 + dy, 1.8) for dx, dy in ((-3, -1), (2, -2), (0, 2), (4, 2))]), (40, 38, 38))
    # An axe in a stump.
    sx = 560
    c.put(c.mask(box(sx - 12, G - 18, sx + 12, G)), CEDAR)
    c.put(c.mask(lambda p: p.ellipse(sx, G - 18, 12, 3)), CEDAR_LIGHT)
    c.put(c.mask(lambda p: p.line([(sx - 2, G - 20), (sx + 14, G - 44)], 2.4)), (150, 112, 74))
    c.put(c.mask(lambda p: p.poly([(sx - 6, G - 24), (sx + 2, G - 16), (sx + 6, G - 22), (sx, G - 28)])), (120, 124, 130))


PIECES: Dict[str, Piece] = {
    "forest_kiln_camp": Piece((330, G - 200, 740, G), camp, body=(350, 662.333, 735.333, 832)),
    "forest_kiln_smoke": TL.body((364, 654, 524, 788), TL.loop(kiln_smoke), px=3, frames=16, frame_ms=120),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
