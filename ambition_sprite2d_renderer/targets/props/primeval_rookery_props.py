"""The birdwatcher's hide in the rookery (`primeval_rookery`, the jungle
dimension), on a deck (x 1472..1680, y 416) between the second
nest and the second palm.

Drawn in room coordinates (`_district_props`) on the level's own numbers
(edited in place: `tools/ambition_ldtk_tools/specs/scenery_overlay.py`).

- `rookery_hide`: a hide of poles and green canvas, palm fronds over it, a
  viewing slit with a long lens poking out; by it a camp stool, a thermos,
  the field notebook open on the tally (penguins: far too many).

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .pirate_port_props import deck_edge, planks, post
from .primeval_props import LEAF, LEAF_LIGHT, PAL

#: The deck under the hide (x 1472..1680).
G = 416
TRAIL = 480
CANVAS = (96, 110, 70)
CANVAS_DARK = (64, 76, 48)
POLE = (110, 82, 52)


def hide(c, k):
    rng = c.rand("hide")
    for x in (1488, 1580, 1664):
        post(c, x, G + 9, TRAIL, 10, POLE)
    # Braces terminate on a post and the original deck beam.
    c.put(c.mask(lambda p: [p.line([(x, G + 43), (x + dx, G + 11)], 6) for x, dx in ((1488, 27), (1580, -27), (1580, 27), (1664, -27))]), scale(POLE, .78))
    planks(c, k, 1472, G, 1680, G + 11, POLE, step=9, vertical=True, tag="hide_deck")
    deck_edge(c, 1472, 1680, G, (155, 126, 79))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.5) for x in (1488, 1580, 1664) for y in (G + 6, G + 42)]), (197, 175, 126))
    x0, x1 = 1490, 1610
    body = c.mask(lambda p: p.poly([(x0, G), (x0, G - 84), (x0 + 30, G - 90), (x1 - 30, G - 88), (x1, G - 84), (x1, G)]))
    c.put(body, CANVAS)
    c.tone(body * (c.noise("hide_canvas", 10, 6, 2) - .5), .26)
    c.put(body * c.mask(lambda p: [p.poly([(x, G - 89), (x + 7, G - 89), (x + 1, G)]) for x in (1500, 1530, 1570, 1598)]), CANVAS_DARK, .52)
    c.put(body * c.mask(lambda p: [p.rect(x, G - 90, x + 1, G) for x in (1530, 1570)]), (141, 150, 99), .65)
    c.put(c.mask(lambda p: [p.rect(x - 2, G - 96, x + 2, G) for x in (x0, x1)]), POLE)
    c.put(c.mask(lambda p: [p.line([(x, G - 7), (x + dx, G - 20)], 2) for x, dx in ((x0, -9), (x1, 9))]), (169, 148, 104))
    c.put(c.mask(lambda p: [p.ellipse(x, G - 6, 1.4) for x in range(x0 + 8, x1, 13)]), (185, 169, 111))
    # Branches and individual pointed leaflets cover the canvas roof.
    stems, leaflets = [], []
    for i in range(7):
        fx = x0 - 6 + i * 22
        pts = [(fx + t * 38, G - 90 - (12 + rng.uniform(-.4, .4)) * math.sin(math.pi * t) + 4 * t) for t in np.linspace(0, 1, 13)]
        stems.append(pts)
        for j, (x, y) in enumerate(pts[2:-1], 2):
            length = 10 * math.sin(math.pi * j / 13) + 2
            leaflets.append([(x - 1.8, y), (x + 3, y + length * .6), (x + 7, y + length), (x + 4, y + 1)])
    c.put(c.mask(lambda p: [p.line(q, 4) for q in stems]), LEAF)
    c.put(c.mask(lambda p: [p.poly(q) for q in leaflets]), LEAF)
    c.put(c.mask(lambda p: [p.poly(q) for q in leaflets[::3]]), LEAF_LIGHT)
    c.put(c.mask(lambda p: [p.line(q, 1) for q in stems]), (156, 169, 86))
    # A stitched viewing slit and barrelled telephoto lens.
    c.put(c.mask(box(x0 + 17, G - 65, x1 - 17, G - 49)), CANVAS_DARK)
    c.put(c.mask(box(x0 + 20, G - 62, x1 - 20, G - 52)), (24, 26, 20))
    c.put(c.mask(lambda p: [p.line([(x, yy), (x + 1.8, yy)], .7) for x in range(x0 + 19, x1 - 18, 5) for yy in (G - 64, G - 50)]), (156, 159, 111))
    c.put(c.mask(lambda p: p.poly([(x0 + 1, G - 63), (x0 + 13, G - 63), (x0 + 24, G - 60), (x0 + 46, G - 60), (x0 + 46, G - 54), (x0 + 24, G - 54), (x0 + 13, G - 51), (x0 + 1, G - 51)])), (38, 44, 41))
    c.put(c.mask(lambda p: [p.rect(x0 + x, G - 62, x0 + x + 2, G - 52) for x in (4, 9, 23)]), (105, 111, 100))
    c.put(c.mask(lambda p: p.ellipse(x0 + 2, G - 57, 2, 4.5)), (111, 166, 180))
    c.put(c.mask(lambda p: p.ellipse(x0 + 1.5, G - 59, .7, 1.4)), (219, 236, 218))
    sx = 1640
    c.put(c.mask(lambda p: (p.line([(sx - 10, G), (sx + 10, G - 22)], 3), p.line([(sx + 10, G), (sx - 10, G - 22)], 3))), POLE)
    c.put(c.mask(lambda p: p.ellipse(sx, G - 11, 1.5)), (204, 176, 121))
    c.put(c.mask(box(sx - 12, G - 24, sx + 12, G - 20)), (150, 60, 50))
    c.put(c.mask(lambda p: (p.poly([(sx - 10, G - 35), (sx, G - 33), (sx + 10, G - 35), (sx + 10, G - 24), (sx, G - 22), (sx - 10, G - 24)]), p.line([(sx, G - 33), (sx, G - 22)], .8))), (224, 217, 192))
    c.put(c.mask(lambda p: [p.rect(sx + dx, G - 31, sx + dx + .7, G - 26) for dx in (-8, -6, -4, 3, 5, 7)]), (45, 49, 39))
    c.put(c.mask(box(1662, G - 22, 1670, G)), (60, 100, 140))
    c.put(c.mask(box(1663, G - 20, 1665, G - 2)), (111, 155, 183))
    c.put(c.mask(box(1661, G - 25, 1671, G - 21)), (40, 40, 44))


PIECES: Dict[str, Piece] = {
    "rookery_hide": Piece((1470, G - 110, 1690, TRAIL), hide),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
