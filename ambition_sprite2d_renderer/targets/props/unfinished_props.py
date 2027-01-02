"""Scenery of the Unfinished dimension, the one the Boss's agents are still
building (gate address INSTALLING, `docs/planning/game/unfinished-dimension.md`).

The rooms are written by
`game/ambition_map_assets/ambition_content/generators/unfinished/make_specs.py`.
Each piece is drawn in its room's coordinates (`_district_props`): where the
room places a walk line, the piece draws the light
top edge of it at that y. The numbers here are the generator's; change them
together.

Held down in colour (Jon found the concept sheets too colourful): unpainted
greys and browns, blueprint ink for what is only drawn, one accent, the
yellow of a hard hat.

- The Staging Area (floor y 640): the site cabin; the survey post (the
  easel and the theodolite); three trees, painted on one side and still a
  drawing on the other; what the scaffold carries (its hazard board, a hard
  hat, a lamp). The scaffold, its decks at y 512 and 384, is the room's
  Structure cells.
- The Draft (the built ground's floor y 640, the void under it): the
  ground's torn edge and the water that runs off it; the cranes' cables
  down to the slabs and the painter's platform, and the outlines of the
  platforms not built yet.
- The Site Office (floor y 512): the three gauges, GRAVITY, WEATHER and
  LAYERS; the backlog board and the desk with the spec on it.

Nothing here is writing: the words of the rooms are their signs.

Animations: ``idle``, 1 frame each.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix

PAL = {
    "stone": (170, 164, 158), "stone_light": (210, 206, 200), "trim": (232, 190, 70), "dark": (30, 28, 30),
    "glass_top": (180, 200, 220), "glass_low": (70, 80, 100), "lamp": (255, 224, 160), "wood": (120, 90, 60),
    "leaf": (110, 132, 96), "iron": (60, 62, 70), "brass": (200, 170, 90), "glaze": (210, 200, 180),
}

INK = (120, 140, 176)
INK_LIGHT = (170, 190, 220)
PAPER = (226, 228, 232)
BLUEPRINT = (70, 96, 140)
STEEL = (74, 78, 90)
STEEL_LIGHT = (120, 124, 138)
STEEL_DARK = (44, 46, 54)
HAT = (232, 190, 70)
WOOD = (120, 90, 60)
WOOD_DARK = (76, 56, 40)
CABIN = (150, 96, 84)
CABIN_DARK = (100, 64, 58)
LEAF = (110, 132, 96)
LEAF_DARK = (80, 98, 72)
BARK = (100, 78, 60)
WATER = (170, 196, 220)
WATER_LIGHT = (230, 238, 246)
GLASS = (180, 200, 220)
LAMP = (255, 224, 160)
NOTE = (236, 226, 170)
DIAL = (40, 42, 50)
LIQUIDS = ((120, 160, 190), (200, 170, 90), (150, 120, 170))

#: The Staging Area.
FLOOR = 640
DECKS = (512, 384)
SCAFFOLD = (1800, 2040)
SCAFFOLD_STEPS = ((1648, 1760, 576), (2032, 2144, 448), (2128, 2240, 512), (2208, 2320, 576))
#: The Draft.
SLABS = ((700, 860, 640), (960, 1120, 576), (1220, 1380, 640), (1740, 1900, 640), (2000, 2160, 576))
PAINTER = (1460, 1640, 560)
UNBUILT = ((870, 950, 720), (1500, 1580, 738), (1910, 1990, 700))
VOID_TOP = 1120
#: The Site Office.
OFFICE_FLOOR = 512
OFFICE_WORKTOP = 432


def walk_top(c, x0, x1, y, colour):
    c.put(c.mask(box(x0, y, x1, y + 3)), mix(colour, (255, 255, 240), 0.5))


def wire_box(c, x0, y0, x1, y1, w=1.5, colour=INK):
    """The outline of a thing that is only drawn so far, its grid in it."""
    c.put(c.mask(lambda p: p.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], w)), colour, 0.9)
    c.put(c.mask(lambda p: ([p.line([(x, y0), (x, y1)], w * 0.5) for x in np.arange(x0 + 16, x1, 16)],
                            [p.line([(x0, y), (x1, y)], w * 0.5) for y in np.arange(y0 + 16, y1, 16)])), colour, 0.45)
    c.light(c.mask(box(x0, y0, x1, y1), blur=6), INK_LIGHT, 0.12)


def crate(c, x0, y1, w, h):
    """An unpacked shipping crate, built from separate boards."""
    y0, x1 = y1 - h, x0 + w
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, WOOD_DARK)
    c.put(c.mask(box(x0 + 1, y0 + 1, x1 - 1, y1 - 1)), (151, 118, 85))
    c.put(c.mask(lambda p: [p.rect(x, y0 + 3, x + 1, y1 - 3) for x in np.arange(x0 + 7, x1 - 3, 8)]), WOOD_DARK, .65)
    c.put(c.mask(lambda p: (p.rect(x0 + 1, y0 + 1, x1 - 1, y0 + 4), p.rect(x0 + 1, y1 - 4, x1 - 1, y1 - 1), p.line([(x0 + 3, y1 - 3), (x1 - 3, y0 + 3)], 4))), (108, 80, 56))
    c.put(c.mask(lambda p: (p.line([(x0 + 3, y1 - 5), (x1 - 5, y0 + 3)], .8), p.rect(x0 + 2, y0 + 1, x1 - 2, y0 + 1.8))), (178, 146, 108))
    c.put(c.mask(lambda p: [p.ellipse(x, y, .8) for x in (x0 + 3, x1 - 3) for y in (y0 + 2.5, y1 - 2.5)]), STEEL_DARK)


def stripes(c, x0, y0, x1, y1):
    """Hazard stripes, yellow and dark, on a band."""
    band = c.mask(box(x0, y0, x1, y1))
    c.put(band, STEEL_DARK)
    c.put(band * ((((c.x - c.y) // 10) % 2) == 0), HAT)


# ---------------------------------------------------------------------------
# The Staging Area
# ---------------------------------------------------------------------------


def site_cabin(c, k):
    """A temporary site office, with an unpainted metal roof and boarded walls."""
    x0, x1, g = 600, 880, FLOOR
    wall = c.mask(box(x0, 500, x1, g))
    c.put(wall, CABIN)
    c.tone(wall * (c.noise("cabin planks", 12, 48, 2) - .5), .18)
    c.put(c.mask(lambda p: [p.rect(x0, y, x1, y + 1.8) for y in np.arange(506, g, 14)]) * wall, CABIN_DARK)
    c.put(c.mask(lambda p: [p.rect(x0, y + 2, x1, y + 2.8) for y in np.arange(506, g, 14)]) * wall, (174, 119, 103), .7)
    c.put(c.mask(lambda p: [p.rect(x, y + 2, x + .9, min(y + 14, g)) for i, y in enumerate(np.arange(506, g, 14)) for x in np.arange(x0 + 27 + (i % 2) * 28, x1 - 10, 62)]), CABIN_DARK, .75)
    c.tone(c.mask(box(x1 - 30, 500, x1, g)), -.15)
    c.put(c.mask(lambda p: (p.rect(x0, 505, x0 + 8, g), p.rect(x1 - 8, 505, x1, g), p.rect(x0, g - 8, x1, g))), WOOD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1) for x in (x0 + 4, x1 - 4) for y in range(518, 637, 14)]), STEEL_LIGHT)
    roof = c.mask(lambda p: p.poly([(x0 - 16, 504), (x1 + 16, 504), ((x0 + x1) / 2, 450)]))
    c.put(roof, (76, 81, 90))
    c.tone(roof * (c.noise("roof sheet", 18, 8, 2) - .5), .15)
    c.put(c.mask(lambda p: [p.line([(x, 450), (x, 504)], 1.7) for x in range(592, 896, 23)]) * roof, STEEL_DARK, .75)
    c.put(c.mask(lambda p: [p.line([(x + 2, 450), (x + 2, 504)], .8) for x in range(592, 896, 23)]) * roof, STEEL_LIGHT, .8)
    c.put(c.mask(lambda p: p.line([(585, 503), (740, 451), (895, 503)], 2)) * roof, STEEL_LIGHT)
    c.put(c.mask(box(x0 - 16, 500, x1 + 16, 508)), (90, 94, 104))
    c.put(c.mask(box(x0 - 16, 505, x1 + 16, 508)), STEEL_DARK)
    # Door artwork remains a separate room entity. Frame only the window.
    c.put(c.mask(box(786, 536, 854, 594)), WOOD_DARK)
    c.put(c.mask(box(790, 540, 850, 590)), (173, 143, 106))
    glass = c.mask(box(795, 545, 845, 585))
    c.paint(glass, c.ramp([(545, LAMP), (585, mix(LAMP, CABIN, .4))]))
    c.put(c.mask(lambda p: (p.poly([(796, 546), (805, 546), (813, 584), (797, 584)]), p.poly([(844, 546), (835, 546), (829, 584), (844, 584)]))) * glass, (163, 145, 114), .9)
    c.put(c.mask(lambda p: (p.rect(818, 545, 822, 585), p.rect(795, 563, 845, 567))), WOOD_DARK)
    c.put(c.mask(box(784, 589, 856, 594)), (161, 124, 86))
    c.light(c.mask(lambda p: p.ellipse(820, 565, 60, 40), blur=16), LAMP, .25)
    c.put(c.mask(lambda p: (p.rect(736, 518, 744, 524), p.poly([(728, 524), (752, 524), (746, 532), (734, 532)]))), STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(740, 532, 5, 2)), LAMP)
    c.light(c.mask(lambda p: p.ellipse(740, 534, 30, 18), blur=10), LAMP, .5)


def survey_post(c, k):
    """A dimension surveyor's working drawing and transit on a timber tripod."""
    g = FLOOR
    # Sturdy easel, with a clamped drawing board.
    legs = [(950, g), (972, 540), (1010, g), (988, 540), (980, 540), (996, g)]
    c.put(c.mask(lambda p: [p.line(legs[i:i + 2], 4) for i in range(0, 6, 2)]), WOOD_DARK)
    c.put(c.mask(lambda p: (p.line([(952, g - 1), (973, 543)], 1), p.line([(1009, g - 1), (988, 543)], 1), p.line([(957, 619), (1003, 619)], 3))), (147, 113, 78))
    board = c.mask(box(940, 540, 1020, 600))
    c.put(board, WOOD_DARK)
    c.put(c.mask(box(943, 543, 1017, 598)), BLUEPRINT)
    c.put(c.mask(lambda p: ([p.rect(943, y, 1017, y + .65) for y in np.arange(546, 598, 8)], [p.rect(x, 543, x + .65, 598) for x in np.arange(946, 1017, 8)])), INK_LIGHT, .36)
    # Elevation, dimension lines and registration crosses; no baked labels.
    c.put(c.mask(lambda p: (p.line([(967, 591), (993, 591)], .9), p.line([(980, 591), (980, 567)], 1.5), p.line([(980, 583), (970, 573)], 1), p.line([(980, 580), (990, 571)], 1), p.ring(980, 564, 12, 1.2), p.ring(970, 572, 7, 1.1), p.ring(990, 572, 7, 1.1), p.line([(956, 550), (956, 591)], .9), p.line([(953, 550), (959, 550)], .9), p.line([(953, 591), (959, 591)], .9), p.line([(963, 595), (998, 595)], .9), p.line([(963, 592), (963, 597)], .9), p.line([(998, 592), (998, 597)], .9))), PAPER, .9)
    c.put(c.mask(lambda p: (p.rect(936, 600, 1024, 606), p.rect(976, 540, 984, 544))), WOOD_DARK)
    c.put(c.mask(box(938, 600, 1022, 602)), (174, 138, 95))
    crate(c, 1028, g, 32, 26)
    # Rolled plans have paper curls and bindings instead of solid sticks.
    for dx in (0, 8, 16):
        c.put(c.mask(lambda p: p.line([(1034 + dx, g - 26), (1030 + dx, g - 48)], 5)), PAPER)
        c.put(c.mask(lambda p: (p.ellipse(1030 + dx, g - 48, 2.4, 1.6), p.line([(1030 + dx, g - 37), (1035 + dx, g - 38)], 1.5))), INK)
    tx = 1110
    c.put(c.mask(lambda p: (p.line([(tx, 586), (tx - 18, g)], 2.5), p.line([(tx, 586), (tx + 18, g)], 2.5), p.line([(tx, 586), (tx + 2, g)], 2.5))), WOOD_DARK)
    c.put(c.mask(lambda p: (p.line([(tx - 2, 592), (tx - 16, g - 5)], 1), p.line([(tx + 2, 592), (tx + 16, g - 5)], 1), p.line([(tx + 1, 593), (tx + 2, g - 5)], 1))), (171, 133, 89))
    c.put(c.mask(lambda p: (p.rect(tx - 10, 580, tx + 10, 588), p.ellipse(tx, 579, 9, 3), p.rect(tx - 6, 572, tx + 6, 580))), STEEL_DARK)
    c.put(c.mask(lambda p: (p.rect(tx - 4, 566, tx + 16, 576), p.rect(tx - 8, 568, tx - 4, 574))), HAT)
    c.put(c.mask(lambda p: (p.rect(tx + 5, 566, tx + 9, 576), p.rect(tx - 4, 566, tx - 2, 576), p.ellipse(tx + 16, 571, 3, 4))), STEEL_DARK)
    c.put(c.mask(lambda p: (p.ellipse(tx + 16, 571, 1.5, 2.6), p.ellipse(tx, 579, 2), p.rect(tx - 8, 583, tx + 8, 584))), GLASS)


def half_trees(c, k):
    """Painted crowns and their matching east-side construction drawings."""
    g = FLOOR
    for tx, h, r in ((1260, 250, 70), (1440, 300, 86), (1620, 230, 64)):
        cy = g - h + r
        trunk = c.mask(lambda p: p.poly([(tx - 10, g), (tx + 10, g), (tx + 6, cy + r * .5), (tx - 6, cy + r * .5)]))
        crown = c.mask(lambda p: (p.ellipse(tx, cy, r, r * .9), p.ellipse(tx - r * .55, cy + r * .35, r * .6, r * .5), p.ellipse(tx + r * .55, cy + r * .3, r * .6, r * .5)))
        west = (c.x < tx + 2).astype(np.float32)
        east = 1.0 - west
        c.put(trunk * west, BARK)
        c.put(c.mask(lambda p: (p.line([(tx - 6, g - 1), (tx - 3, cy + r * .65)], 2), p.line([(tx - 1, g - 2), (tx - 4, cy + r * .9)], 1))) * trunk * west, WOOD_DARK, .8)
        c.paint(crown * west, c.ramp([(cy - r, mix(LEAF, PAPER, .15)), (cy + r, LEAF_DARK)]))
        # Dense clumps defined by overlapping lobes, clipped to the same crown.
        rng = c.rand("crown clusters", tx)
        lobes = [(tx + rng.uniform(-r * .98, r * .95), cy + rng.uniform(-r * .75, r * .72), rng.uniform(r * .14, r * .28), rng.uniform(r * .13, r * .24)) for _ in range(37)]
        # Each foliage mass combines several overlapping lobes; a darker rim
        # below the lighter mass suggests its layered, rather than spherical, form.
        for subset, col in ((lobes[::3], LEAF_DARK), (lobes[1::3], LEAF), (lobes[2::3], mix(LEAF, PAPER, .10))):
            def clusters(p):
                for x, y, a, b in subset:
                    p.ellipse(x, y, a, b)
                    p.ellipse(x - a * .58, y + b * .08, a * .66, b * .75)
                    p.ellipse(x + a * .49, y - b * .31, a * .68, b * .73)
            c.put(c.mask(clusters) * crown * west, col, .72)
        c.tone(crown * west * (c.noise(("leaves", tx), 30, 26, 2) - .5), .15)
        # The construction skeleton uses the same branch junctions as the paint.
        branches = [[(tx, cy + r * .80), (tx - r * .28, cy + r * .35), (tx - r * .74, cy - r * .05)], [(tx, cy + r * .80), (tx + r * .34, cy + r * .27), (tx + r * .8, cy - r * .12)], [(tx, cy + r * .63), (tx, cy - r * .25), (tx + r * .12, cy - r * .66)], [(tx + r * .32, cy + r * .30), (tx + r * .77, cy + r * .42)]]
        c.put(c.mask(lambda p: [p.line(b, 2.5) for b in branches]) * crown * west, LEAF_DARK, .8)
        edge = np.clip(crown - c.soften(crown, 2.0), 0, 1) * 3.0
        tedge = np.clip(trunk - c.soften(trunk, 2.0), 0, 1) * 3.0
        c.put(np.clip(edge + tedge, 0, 1) * east, INK)
        grid = ((np.abs(((c.x - tx) % 14) - 7) < .6) | (np.abs(((c.y - cy) % 14) - 7) < .6)).astype(np.float32)
        c.put(crown * east * grid, INK, .26)
        c.put(c.mask(lambda p: ([p.line(b, 1.3) for b in branches], [p.ring(x, y, min(a, b), .8) for x, y, a, b in lobes[::3]])) * crown * east, INK, .70)
        c.put(c.mask(lambda p: [p.ellipse(x, y, 1.7) for b in branches for x, y in b]) * crown * east, INK_LIGHT, .9)
        c.put(c.mask(box(tx, cy - r - 4, tx + 2, g)) * np.clip(crown + trunk, 0, 1), HAT, .8)


# ---------------------------------------------------------------------------
# The Draft
# ---------------------------------------------------------------------------


def spill(c, k, t):
    """The stream runs off the world's unfinished edge."""
    g = FLOOR
    c.still("edge", lambda q: spill_edge(q, k))
    fall = c.mask(box(604, g - 6, 636, VOID_TOP))
    rng = c.rand("flow streaks")
    high = VOID_TOP - g
    lines = []
    for _ in range(48):
        x, y, n, w = rng.uniform(606, 632), rng.uniform(0, high), rng.uniform(16, 48), rng.uniform(.8, 1.8)
        top = g - 6 + (y + t * high) % high
        lines += [(x, top, n, w), (x, top - high, n, w)]
    c.put(c.mask(lambda p: [p.line([(x, y), (x + .8, y + n * .4), (x - .4, y + n)], w) for x, y, n, w in lines]) * fall, WATER_LIGHT, .7)
    c.put(c.mask(lambda p: [p.line([(573 + (x + t * 9), g - 5), (580 + (x + t * 9), g - 3)], .9) for x in range(0, 54, 9)]), WATER_LIGHT, .7)
    rng = c.rand("spray")
    drops = [((t + rng.random()) % 1, rng.uniform(-30, 30), rng.uniform(16, 44)) for _ in range(20)]
    c.put(c.mask(lambda p: [p.ellipse(620 + dx * (.3 + .7 * u), VOID_TOP - 4 * high_ * u * (1 - u), 2.3 * (1 - .6 * u)) for u, dx, high_ in drops]), WATER_LIGHT, .8)


def spill_edge(c, k):
    """The body of the water and the loose voxels round it."""
    g = FLOOR
    rng = c.rand("edge cubes")
    solid = []
    outlines = []
    for _ in range(18):
        x = rng.uniform(560, 660)
        y = rng.uniform(g + 20, g + 260)
        s = rng.uniform(8, 20)
        if x > 600 or rng.random() < .5:
            outlines.append((x, y, s))
        else:
            solid.append((x, y, s))
    for x, y, s in outlines:
        wire_box(c, x, y, x + s, y + s, 1.2)
    c.put(c.mask(lambda p: [p.rect(x, y, x + s, y + s) for x, y, s in solid]), (92, 80, 72))
    c.put(c.mask(lambda p: [(p.rect(x, y, x + s, y + 2), p.rect(x, y + 2, x + 1.4, y + s)) for x, y, s in solid]), (141, 124, 108))
    c.put(c.mask(lambda p: [p.rect(x + s - 2, y + 2, x + s, y + s) for x, y, s in solid]), WOOD_DARK)
    fall = c.mask(box(604, g - 6, 636, VOID_TOP))
    c.paint(fall, c.ramp([(g, WATER_LIGHT), (g + 130, WATER), (VOID_TOP, mix(WATER, (40, 42, 64), .6))]))
    c.put(fall * ((np.sin(c.x * .74 + np.sin(c.y * .031) * .8) > .72).astype(np.float32)), WATER_LIGHT, .43)
    c.put(c.mask(box(570, g - 6, 640, g)), WATER, .9)


# The rig of one slab is a trolley on the ceiling, a cable of any length (the
# room stretches it) and the rigging, which is drawn over the slab's middle
# with the slab's top at y = 0.
def crane_trolley(c, _k):
    c.put(c.mask(box(0, 0, 44, 5)), STEEL_DARK)
    c.put(c.mask(box(1, 1, 43, 2.4)), STEEL_LIGHT)
    c.put(c.mask(lambda p: p.poly([(8, 5), (36, 5), (31, 17), (13, 17)])), STEEL_DARK)
    c.put(c.mask(lambda p: p.poly([(10.5, 6), (33.5, 6), (29.5, 15.5), (14.5, 15.5)])), HAT)
    c.put(c.mask(lambda p: [p.ellipse(x, 5, 4) for x in (12, 32)]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, 5, 2) for x in (12, 32)]), STEEL_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(22, 12.5, 4.5)), STEEL_DARK)
    c.put(c.mask(lambda p: p.ring(22, 12.5, 3.4, 1.2)), STEEL_LIGHT)


def crane_cable(c, _k):
    """Uniform along its length, so that a prop can stretch it."""
    c.put(c.mask(box(0, 0, 3, 64)), STEEL_DARK)
    c.put(c.mask(box(.5, 0, 1.8, 64)), STEEL_LIGHT)


def slab_rigging(c, _k):
    # The bridle, from the hook to the ends of the spreader bar.
    c.put(c.mask(lambda p: p.line([(-62, -42), (0, -66), (62, -42)], 2.6)), STEEL_DARK)
    c.put(c.mask(lambda p: p.line([(-62, -42), (0, -66), (62, -42)], 1.2)), STEEL_LIGHT)
    # The two drops from the bar to the slab, and their shoes.
    for x in (-60.5, 60.5):
        c.put(c.mask(box(x - 1.4, -38, x + 1.4, -8)), STEEL_DARK)
        c.put(c.mask(box(x - .7, -38, x + .5, -8)), STEEL_LIGHT)
        c.put(c.mask(lambda p: p.poly([(x - 5, 0), (x - 3.5, -10), (x + 3.5, -10), (x + 5, 0)])), STEEL_DARK)
        c.put(c.mask(lambda p: p.poly([(x - 3.6, -1.2), (x - 2.4, -8.6), (x + 2.4, -8.6), (x + 3.6, -1.2)])), HAT)
        c.put(c.mask(lambda p: p.ellipse(x, -4, 1.4)), STEEL_DARK)
    c.put(c.mask(box(-66, -44, 66, -36)), STEEL_DARK)
    c.put(c.mask(box(-65, -43, 65, -41.4)), STEEL_LIGHT)
    c.put(c.mask(box(-65, -41.4, 65, -37)), mix(STEEL_DARK, STEEL_LIGHT, .35))
    stripes(c, -16, -41.4, 16, -37)
    c.put(c.mask(lambda p: [p.ellipse(x, -40, 2) for x in (-60.5, -30, 30, 60.5)]), STEEL_LIGHT)
    # The hook block.
    c.put(c.mask(lambda p: p.ring(0, -64, 4.6, 2.2)), STEEL_DARK)
    c.put(c.mask(lambda p: p.poly([(-9, -88), (9, -88), (10, -84), (7, -69), (-7, -69), (-10, -84)])), STEEL_DARK)
    c.put(c.mask(lambda p: p.poly([(-7.6, -86.6), (7.6, -86.6), (8.4, -84), (5.8, -70.4), (-5.8, -70.4), (-8.4, -84)])), HAT)
    c.put(c.mask(lambda p: p.ellipse(0, -79, 4.6)), STEEL_DARK)
    c.put(c.mask(lambda p: p.ring(0, -79, 3.6, 1.2)), STEEL_LIGHT)


def painter_cradle(c, _k):
    """The rail and the edge of the painter's platform. Its walk is y = 0."""
    w = PAINTER[1] - PAINTER[0]
    posts = (8, w / 2, w - 11)
    c.put(c.mask(lambda p: ([p.rect(x, -36, x + 3.4, 0) for x in posts], p.rect(6, -37, w - 6, -32), p.rect(8, -20, w - 8, -17))), STEEL_DARK)
    c.put(c.mask(lambda p: ([p.rect(x + .5, -35, x + 1.8, 0) for x in posts], p.rect(7, -36, w - 7, -34.4), p.rect(9, -19.6, w - 9, -18.6))), STEEL_LIGHT)
    # The winch at each end, where the cable comes in.
    for x in (10, w - 10):
        c.put(c.mask(box(x - 6, -42, x + 6, -30)), STEEL_DARK)
        c.put(c.mask(box(x - 4.8, -40.8, x + 4.8, -31.2)), HAT)
        c.put(c.mask(lambda p: p.ellipse(x, -36, 3)), STEEL_DARK)
        c.put(c.mask(lambda p: p.ellipse(x, -36, 1.4)), STEEL_LIGHT)
    stripes(c, 0, 18, w, 26)
    c.put(c.mask(lambda p: (p.rect(0, 18, w, 19), p.rect(0, 25, w, 26))), STEEL_LIGHT)


def paint_can(colour):
    def draw(c, _k):
        c.put(c.mask(lambda p: p.line([(2, 8), (3.4, 1.4), (9, .8), (14.6, 1.4), (16, 8)], 1.1)), STEEL_LIGHT)
        c.put(c.mask(box(1, 5, 17, 23)), STEEL_DARK)
        c.put(c.mask(box(2, 8, 16, 21.4)), mix(STEEL_DARK, STEEL_LIGHT, .55))
        c.put(c.mask(box(2, 11, 16, 18)), colour)
        c.put(c.mask(box(3, 8, 4.6, 21.4)), (240, 242, 246), .5)
        c.put(c.mask(lambda p: (p.rect(0, 5, 18, 8), p.rect(1, 21, 17, 23))), STEEL_LIGHT)
        # What ran down the side.
        c.put(c.mask(lambda p: (p.rect(1, 4.4, 17, 6), [(p.rect(x, 5, x + 2, y), p.ellipse(x + 1, y, 1)) for x, y in ((5, 13), (8.4, 9), (12, 16))])), colour)
    return draw


def platform_outline(c, _k):
    """A platform that is only drawn so far."""
    wire_box(c, 0, 0, 80, 24)
    c.put(c.mask(lambda p: (p.line([(2, 22), (78, 2)], .7), p.line([(2, 2), (78, 22)], .7))), INK, .5)
    c.put(c.mask(lambda p: [p.line(pts, 2.2) for pts in (
        [(0, 7), (0, 0), (7, 0)], [(73, 0), (80, 0), (80, 7)], [(0, 17), (0, 24), (7, 24)], [(73, 24), (80, 24), (80, 17)])]), INK_LIGHT)


def painted_platform(c, _k):
    """The same platform when somebody has painted it: planks, and wet blue."""
    c.put(c.mask(lambda p: p.rect(0, 0, 80, 24)), (150, 116, 84))
    c.put(c.mask(lambda p: [p.rect(x, 9, x + 1.2, 24) for x in (20, 41, 61)]), (104, 78, 58))
    c.put(c.mask(lambda p: [p.rect(0, 0, 80, 9), *[p.rect(x, 8, x + w, 8 + d) for x, w, d in ((6, 4, 8), (26, 5, 5), (48, 4, 11), (69, 5, 6))]]), (126, 158, 204))
    c.put(c.mask(lambda p: p.rect(0, 0, 80, 2.4)), (206, 222, 240))


# ---------------------------------------------------------------------------
# The Site Office
# ---------------------------------------------------------------------------


def office_wall(c, k):
    """Timber panels and two windows. The windows show the site."""
    windows = ((46, 152, 164, 304), (984, 52, 1190, 142))
    wall = 1 - c.mask(lambda p: [p.rect(*rect) for rect in windows])
    c.put(wall, (103, 91, 83))
    for y in range(36, OFFICE_FLOOR, 34):
        c.put(c.mask(box(0, y, 1280, y + 2)) * wall, (78, 67, 63))
        c.put(c.mask(box(0, y + 2, 1280, y + 3)) * wall, (125, 109, 96))
    c.put(c.mask(lambda p: [p.rect(x, 32, x + 14, OFFICE_FLOOR) for x in (28, 174, 900, 1228)]) * wall, WOOD_DARK)
    c.put(c.mask(box(0, 32, 1280, 44)), WOOD_DARK)
    c.put(c.mask(box(0, OFFICE_FLOOR - 10, 1280, OFFICE_FLOOR)), WOOD_DARK)
    for left, top, right, bottom in windows:
        centre = (left + right) // 2
        c.put(c.mask(lambda p: (
            p.rect(left - 6, top - 6, right + 6, top + 5),
            p.rect(left - 6, top, left + 5, bottom),
            p.rect(right - 5, top, right + 6, bottom),
            p.rect(centre - 2, top, centre + 2, bottom),
            p.rect(left - 10, bottom - 3, right + 10, bottom + 8),
        )), WOOD_DARK)
        walk_top(c, left - 10, right + 10, bottom - 3, WOOD)

    # Plank end joints and nail heads, drawn in batches and clipped to the wall.
    joints = [(x, y) for i, y in enumerate(range(44, OFFICE_FLOOR - 34, 34)) for x in range(65 + (i % 2) * 92, 1228, 184)]
    c.put(c.mask(lambda p: [p.rect(x, y, x + 1.4, y + 24) for x, y in joints]) * wall, WOOD_DARK, .7)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, y + 5, 1.1) for x, y in joints for dx in (-4, 5)]) * wall, STEEL_DARK, .7)
    c.tone(wall * (c.noise("office timber", 14, 60, 2) - .5), .16)
    # Casing trim is applied to existing jambs, leaving both windows transparent.
    c.put(c.mask(lambda p: [(p.rect(l - 6, t - 6, r + 6, t - 3), p.rect(l - 6, t, l - 3, b), p.rect(r + 3, t, r + 6, b), p.rect(l - 10, b + 5, r + 10, b + 8)) for l, t, r, b in windows]), (154, 129, 104))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.3) for l, t, r, b in windows for x in (l - 3, r + 3) for y in (t, b - 7)]), STEEL_DARK)


def gauges(c, k):
    """The three gauges of the dimension, on a console: GRAVITY (arrows down
    and up), WEATHER (a cloud and its rain) and LAYERS (a stack of sheets).
    Pipes run up out of them; a tube of liquid beside each."""
    g = OFFICE_FLOOR
    c.put(c.mask(box(200, OFFICE_WORKTOP, 888, g)), STEEL)
    c.put(c.mask(box(192, OFFICE_WORKTOP, 896, OFFICE_WORKTOP + 12)), STEEL_DARK)
    walk_top(c, 192, 896, OFFICE_WORKTOP, STEEL_LIGHT)
    for n, (x, colour) in enumerate(zip((300, 540, 780), LIQUIDS)):
        c.put(c.mask(box(x - 96, 450, x + 96, 503)), STEEL_LIGHT)
        c.put(c.mask(box(x - 92, 454, x + 92, 499)), STEEL)
        c.put(c.mask(box(x - 24, 461, x + 24, 466)), STEEL_DARK)
        c.put(c.mask(lambda p: (p.rect(x - 8, 32, x + 8, 177), p.rect(x - 12, 124, x + 12, 136))), STEEL_DARK)
        c.put(c.mask(lambda p: p.ellipse(x, 270, 96, 96)), STEEL_LIGHT)
        c.put(c.mask(lambda p: p.ellipse(x, 270, 84, 84)), DIAL)
        c.put(c.mask(lambda p: p.ring(x, 270, 74, 2)), mix(colour, PAPER, 0.4))
        c.put(c.mask(lambda p: [p.line([(x + 66 * math.cos(a), 270 + 66 * math.sin(a)), (x + 74 * math.cos(a), 270 + 74 * math.sin(a))], 2) for a in np.linspace(math.pi * 0.8, math.pi * 2.2, 9)]), PAPER, 0.8)
        if n == 0:
            c.put(c.mask(lambda p: (p.poly([(x - 8, 230), (x + 8, 230), (x, 246)]), p.rect(x - 2, 210, x + 2, 232), p.poly([(x - 8, 310), (x + 8, 310), (x, 294)]), p.rect(x - 2, 308, x + 2, 330))), mix(colour, PAPER, 0.5))
        elif n == 1:
            c.put(c.mask(lambda p: (p.ellipse(x - 10, 240, 16, 10), p.ellipse(x + 8, 236, 18, 12), p.rect(x - 24, 238, x + 24, 250))), PAPER, 0.9)
            c.put(c.mask(lambda p: [p.line([(x + d, 258), (x + d - 4, 272)], 2) for d in (-14, -2, 10)]), mix(colour, PAPER, 0.5))
        else:
            for j in range(3):
                y = 236 + j * 14
                c.put(c.mask(lambda p: p.poly([(x - 24, y), (x, y - 8), (x + 24, y), (x, y + 8)])), mix(colour, PAPER, 0.2 + 0.25 * j))
        a = math.radians(-60 + 50 * n)
        c.put(c.mask(lambda p: p.line([(x, 270), (x + 56 * math.cos(a), 270 + 56 * math.sin(a))], 4)), HAT)
        c.put(c.mask(lambda p: p.ellipse(x, 270, 7)), STEEL_LIGHT)
        # The tube beside it.
        tx = x + 104
        c.put(c.mask(box(tx - 9, 200, tx + 9, 380)), STEEL_DARK)
        c.put(c.mask(box(tx - 6, 260 - 20 * n, tx + 6, 376)), colour, 0.85)
        c.put(c.mask(box(tx - 6, 204, tx + 6, 376)), GLASS, 0.2)

    # Bench panel seams, recessed instrument faces and bolts. Keep signs above
    # the bench clear; the labels belong to the room rather than this prop.
    c.put(c.mask(lambda p: [(p.rect(x - 96, 450, x + 96, 452), p.rect(x - 96, 501, x + 96, 503), p.rect(x - 96, 452, x - 94, 501), p.rect(x + 94, 452, x + 96, 501)) for x in (300, 540, 780)]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, y, 2.4) for x in (300, 540, 780) for dx in (-86, 86) for y in (460, 494)]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x + dx - .6, y - .6, .9) for x in (300, 540, 780) for dx in (-86, 86) for y in (460, 494)]), STEEL_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x - 67 + j * 5, 475, x - 65 + j * 5, 488) for x in (300, 540, 780) for j in range(8)]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.rect(x + 18 + j * 10, 478, x + 25 + j * 10, 486) for x in (300, 540, 780) for j in range(4)]), DIAL)
    c.put(c.mask(lambda p: [p.ellipse(x + 21.5, 482, 2.4) for x in (300, 540, 780)]), HAT, .9)
    for n, (x, colour) in enumerate(zip((300, 540, 780), LIQUIDS)):
        # A bevel drawn inside the original circular housing. Never paint over
        # the existing arrows, cloud, layer stack or their needles.
        c.put(c.mask(lambda p: (p.ring(x, 270, 95, 3), p.ring(x, 270, 86, 2))), STEEL_DARK)
        c.put(c.mask(lambda p: p.ring(x, 270, 91, 1.6)), mix(STEEL_LIGHT, PAPER, .25))
        c.put(c.mask(lambda p: [p.ellipse(x + 90 * math.cos(a), 270 + 90 * math.sin(a), 2.3) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)]), STEEL_DARK)
        c.put(c.mask(lambda p: (p.ring(x, 270, 7, 1.2), p.ellipse(x - 1.5, 268.5, 1.5))), STEEL_DARK)
        c.put(c.mask(lambda p: (p.rect(x - 7, 34, x - 4, 123), p.rect(x - 7, 137, x - 4, 174), p.rect(x - 12, 126, x + 12, 129), p.rect(x - 12, 132, x + 12, 134))), STEEL_LIGHT)
        tx = x + 104
        c.put(c.mask(lambda p: (p.rect(tx - 9, 200, tx + 9, 207), p.rect(tx - 9, 373, tx + 9, 380))), STEEL_LIGHT)
        c.put(c.mask(lambda p: (p.rect(tx - 4, 208, tx - 2.8, 372), [p.rect(tx + 3, y, tx + 7, y + 1) for y in range(218, 372, 12)])), PAPER, .72)
        c.put(c.mask(lambda p: p.rect(tx - 6, 260 - 20 * n, tx + 6, 261 - 20 * n)), mix(colour, PAPER, .5))


def backlog(c, k):
    """The backlog: a board of notes (the room's signs are its words), and a
    desk under it with the spec on it in a stack, a hard hat beside it."""
    g = OFFICE_FLOOR
    c.put(c.mask(box(940, 170, 1220, 340)), WOOD_DARK)
    c.put(c.mask(box(946, 176, 1214, 334)), (119, 94, 73))
    rng = c.rand("notes")
    notes = []
    for col in range(6):
        x, y = 958 + col * 42 + rng.uniform(-3, 3), 292 + rng.uniform(-4, 4)
        tilt = rng.uniform(-2, 2)
        notes.append((x, y))
        c.put(c.mask(lambda p: p.poly([(x, y), (x + 30, y + tilt), (x + 30, y + 28), (x, y + 28)])), NOTE, 0.95)
        c.put(c.mask(lambda p: p.ellipse(x + 15, y + 4, 3)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.rect(x, OFFICE_WORKTOP, x + 10, g) for x in (954, 1212)]), WOOD_DARK)
    c.put(c.mask(box(944, OFFICE_WORKTOP, 1232, OFFICE_WORKTOP + 12)), WOOD)
    walk_top(c, 944, 1232, OFFICE_WORKTOP, WOOD)
    for j in range(9):
        band = OFFICE_WORKTOP - 4 * j
        offset = (j % 2) * 3
        c.put(c.mask(box(1100 + offset, band - 4, 1170 + offset, band - 1)), PAPER)
    c.put(c.mask(box(1100, OFFICE_WORKTOP - 38, 1170, OFFICE_WORKTOP - 34)), (200, 60, 60))
    c.put(c.mask(lambda p: (
        p.poly([(1186, OFFICE_WORKTOP), (1222, OFFICE_WORKTOP), (1218, OFFICE_WORKTOP - 12),
                (1206, OFFICE_WORKTOP - 18), (1192, OFFICE_WORKTOP - 12)]),
        p.rect(1182, OFFICE_WORKTOP - 2, 1226, OFFICE_WORKTOP),
    )), HAT)

    # Joinery and individual pinned cards. The upper board is
    # reserved for the three map-supplied TODO signs.
    c.put(c.mask(lambda p: (p.rect(940, 170, 1220, 173), p.rect(940, 337, 1220, 340), p.rect(940, 173, 943, 337), p.rect(1217, 173, 1220, 337))), (158, 126, 91))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 2) for x in (944, 1216) for y in (174, 336)]), STEEL_DARK)
    # Reuse the actual card coordinates for their ink strokes.
    c.put(c.mask(lambda p: [(p.line([(x+5,y+12),(x+24,y+12)], .8), p.line([(x+5,y+16),(x+21,y+16)], .8), p.line([(x+5,y+20),(x+17,y+20)], .8)) for x,y in notes]), WOOD_DARK, .75)
    c.put(c.mask(lambda p: (p.rect(964, OFFICE_WORKTOP + 12, 1212, OFFICE_WORKTOP + 20), p.rect(964, g - 17, 1212, g - 11), p.rect(970, OFFICE_WORKTOP + 20, 1058, OFFICE_WORKTOP + 46))), WOOD_DARK)
    c.put(c.mask(box(976, OFFICE_WORKTOP + 25, 1052, OFFICE_WORKTOP + 41)), (149, 115, 78))
    c.put(c.mask(lambda p: (p.rect(1005, OFFICE_WORKTOP + 31, 1023, OFFICE_WORKTOP + 34), p.ellipse(1005, OFFICE_WORKTOP + 32.5, 1.3), p.ellipse(1023, OFFICE_WORKTOP + 32.5, 1.3))), STEEL_DARK)
    c.put(c.mask(lambda p: (p.rect(946, OFFICE_WORKTOP + 7, 1230, OFFICE_WORKTOP + 9), p.rect(956, OFFICE_WORKTOP + 14, 958, g - 1), p.rect(1214, OFFICE_WORKTOP + 14, 1216, g - 1))), (157, 120, 83))
    # Spine, ruled page edges and a proper molded hard-hat ridge.
    c.put(c.mask(lambda p: [p.rect(1103 + (j % 2)*3, OFFICE_WORKTOP - 4*j - 2, 1167 + (j % 2)*3, OFFICE_WORKTOP - 4*j - 1) for j in range(9)]), INK, .55)
    c.put(c.mask(lambda p: (p.poly([(1187, OFFICE_WORKTOP - 3), (1193, OFFICE_WORKTOP - 12), (1206, OFFICE_WORKTOP - 18), (1203, OFFICE_WORKTOP - 10), (1200, OFFICE_WORKTOP - 3)]), p.rect(1182, OFFICE_WORKTOP - 2, 1226, OFFICE_WORKTOP))), mix(HAT, WOOD, .22))


#: Every piece: its frame in its room, and how it is drawn.
def scaffold_dressing(c, k):
    """What the scaffold carries: the hazard board hung under its top deck, a
    hard hat left on that deck, and a lamp under the lower one. The scaffold
    is the room's Structure cells."""
    x0, x1 = SCAFFOLD
    stripes(c, x0 + 20, DECKS[1] + 30, x1 - 20, DECKS[1] + 38)
    c.put(c.mask(lambda p: p.poly([(x1 - 50, DECKS[1]), (x1 - 20, DECKS[1]), (x1 - 24, DECKS[1] - 10), (x1 - 35, DECKS[1] - 16), (x1 - 46, DECKS[1] - 10)])), HAT)
    c.put(c.mask(lambda p: p.ellipse(x1 - 2, DECKS[0] + 24, 5)), STEEL_DARK)
    c.light(c.mask(lambda p: p.ellipse(x1 - 2, DECKS[0] + 34, 40, 30), blur=12), LAMP, 0.4)

    # Add fasteners inside the hazard board and a molded ridge on the hard hat.
    c.put(c.mask(lambda p: (p.rect(x0 + 20, DECKS[1] + 30, x1 - 20, DECKS[1] + 31), p.rect(x0 + 20, DECKS[1] + 37, x1 - 20, DECKS[1] + 38))), STEEL_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, DECKS[1] + 34, 1.7) for x in (x0 + 24, x1 - 24)]), STEEL_DARK)
    c.put(c.mask(lambda p: (p.poly([(x1 - 50, DECKS[1]), (x1 - 46, DECKS[1] - 10), (x1 - 35, DECKS[1] - 16), (x1 - 39, DECKS[1] - 8), (x1 - 40, DECKS[1])]), p.rect(x1 - 50, DECKS[1] - 2, x1 - 20, DECKS[1]))), mix(HAT, WOOD, .24))
    c.put(c.mask(lambda p: p.ellipse(x1 - 2, DECKS[0] + 25, 3.5, 2.5)), LAMP)


PIECES: Dict[str, Piece] = {
    "unfinished_scaffold_dressing": Piece((SCAFFOLD[0], DECKS[1] - 20, SCAFFOLD[1] + 44, DECKS[0] + 68), scaffold_dressing),
    # The Staging Area.
    "unfinished_shipping_crate": Piece((0, 0, 44, 36), lambda c, _: crate(c, 0, 36, 44, 36)),
    "unfinished_small_crate": Piece((0, 0, 30, 24), lambda c, _: crate(c, 0, 24, 30, 24)),
    "unfinished_site_cabin": Piece((580, 440, 900, 640), site_cabin),
    "unfinished_survey_post": Piece((920, 520, 1140, 640), survey_post),
    "unfinished_half_trees": Piece((1170, 330, 1700, 640), half_trees),
    # The Draft.
    "unfinished_spill": Piece((540, 590, 700, 1136), spill, px=2.0, frames=12, frame_ms=90, body=(567.5, 634, 669.5, 1121.5)),
    "unfinished_crane_trolley": Piece((0, 0, 44, 18), crane_trolley, px=2.5),
    "unfinished_crane_cable": Piece((0, 0, 3, 64), crane_cable, px=2.0),
    "unfinished_slab_rigging": Piece((-68, -90, 68, 0), slab_rigging, px=2.5),
    "unfinished_painter_cradle": Piece((-2, -44, PAINTER[1] - PAINTER[0] + 2, 28), painter_cradle, px=2.5),
    "unfinished_paint_can_blue": Piece((0, 0, 18, 24), paint_can((126, 158, 204)), px=2.5),
    "unfinished_paint_can_white": Piece((0, 0, 18, 24), paint_can((232, 234, 238)), px=2.5),
    "unfinished_platform_outline": Piece((-2, -2, 82, 26), platform_outline, px=2.5),
    "unfinished_painted_platform": Piece((-2, -2, 82, 26), painted_platform, px=2.5),
    # The Site Office.
    "unfinished_office_wall": Piece((0, 0, 1280, 512), office_wall),
    "unfinished_gauges": Piece((180, 32, 900, 512), gauges),
    "unfinished_backlog": Piece((920, 160, 1240, 512), backlog),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
