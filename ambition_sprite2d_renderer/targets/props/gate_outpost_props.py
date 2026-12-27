"""The Gate Administration's outpost on the meadow over Hobford.

The maintainer's sketch (story repo, `hobford-sketches/valley-sketch-2.webp`)
puts the triangular gate between two watchtowers on stilts, over the lower
meadow. These pieces are that outpost: the towers, the fence, a checkpoint
arch over each barrier, the paved yard, the lift, the freight hoist, the rest
shelter for travellers, and what the lower meadow sees of it from below
(piers and hanging catwalks).

One kit for all: navy steel, pale stone, gold marks. Each piece is drawn from
its own top left (0, 0) and stands on the bottom of its frame. The boards a
body stands on are at the heights that the rooms use
(`generators/intro/make_specs.py`: `TOWER_LANDINGS`, `HOIST_TOPS`,
`CATWALK_DECK`). No drop shadows.
"""

from __future__ import annotations

import math
from functools import partial
from typing import Dict

import numpy as np

from ._authority_props_kit import (
    GOLD, GOLD_LIGHT, IRON, NAVY, NAVY_LIGHT, PAL, STEEL, STEEL_DARK, STEEL_LIGHT, STONE, STONE_LIGHT, STONE_MID,
    STONE_SHADE,
)
from ._district_props import INK, DoorLeaf, Piece, targets
from ._town_kit import box, mix, scale

YELLOW = (222, 180, 58)
BLACK = (38, 38, 46)
CANVAS = (232, 224, 204)
WINDOW = (176, 208, 224)
ROPE = (150, 118, 76)
LAMP = (255, 226, 158)


def bar(c, a, b, width, colour=STEEL):
    """A steel member: its lit edge is on the upper left."""
    (x0, y0), (x1, y1) = a, b
    c.put(c.mask(lambda p: p.line([a, b], width)), scale(colour, .72))
    c.put(c.mask(lambda p: p.line([(x0 - .5, y0 - .5), (x1 - .5, y1 - .5)], width * .62)), colour)
    c.put(c.mask(lambda p: p.line([(x0 - width * .22, y0 - width * .22), (x1 - width * .22, y1 - width * .22)],
                                  max(.6, width * .18))), mix(colour, (255, 255, 255), .38))


def post(c, x0, x1, y0, y1, colour=STEEL):
    c.put(c.mask(box(x0, y0, x1, y1)), colour)
    c.put(c.mask(box(x0 + 1, y0, x0 + 1 + (x1 - x0) * .22, y1)), mix(colour, (255, 255, 255), .35))
    c.put(c.mask(box(x1 - (x1 - x0) * .28, y0, x1, y1)), scale(colour, .7))


def rivets(c, points, r=1.1):
    c.put(c.mask(lambda p: [p.ellipse(x, y, r) for x, y in points]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x - .3, y - .35, r * .5) for x, y in points]), STEEL_LIGHT)


def deck(c, x0, x1, y, depth=9, toe=True):
    """A grated board. A body stands on `y`."""
    c.put(c.mask(box(x0, y, x1, y + depth)), STEEL_DARK)
    c.put(c.mask(box(x0, y, x1, y + 2.6)), STEEL_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, y + 3.6, x + 3.4, y + depth - 2) for x in np.arange(x0 + 3, x1 - 4, 6.5)]), STEEL)
    if toe:
        hazard(c, x0, x1, y + depth - 1, 2.6)


def hazard(c, x0, x1, y, h):
    band = c.mask(box(x0, y, x1, y + h))
    c.put(band, YELLOW)
    c.put(band * c.mask(lambda p: [p.poly([(x, y), (x + 4, y), (x + 4 - h, y + h), (x - h, y + h)])
                                   for x in np.arange(x0, x1 + h, 9)]), BLACK)


def mark(c, x, y, r):
    """The Administration's gold triangle on a navy disc."""
    c.put(c.mask(lambda p: p.ellipse(x, y, r)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * .86)), NAVY)
    t = r * .62
    tri = [(x, y - t), (x + t * .9, y + t * .56), (x - t * .9, y + t * .56), (x, y - t), (x + t * .9, y + t * .56)]
    c.put(c.mask(lambda p: p.line(tri, max(1.2, r * .15))), GOLD_LIGHT)


def panel(c, x0, y0, x1, y1, colour=STONE, seam=26):
    """Painted sheet panels in a steel frame."""
    wall = c.mask(box(x0, y0, x1, y1))
    c.put(wall, colour)
    c.tone(wall * np.clip((c.y - y0) / max(1, y1 - y0), 0, 1), -.12)
    c.put(c.mask(lambda p: [p.rect(x, y0, x + 1.2, y1) for x in np.arange(x0 + seam, x1 - 4, seam)]), scale(colour, .76))
    c.put(c.mask(lambda p: [p.rect(x + 1.2, y0, x + 2, y1) for x in np.arange(x0 + seam, x1 - 4, seam)]), STONE_LIGHT)


def stone(c, x0, y0, x1, y1, tag, course=16, span=34):
    """Dressed stone in courses."""
    wall = c.mask(box(x0, y0, x1, y1))
    c.put(wall, STONE_MID)
    rng = c.rand(tag)
    for row, y in enumerate(np.arange(y0, y1, course)):
        x = x0 - (span / 2 if row % 2 else 0)
        while x < x1:
            a, b = max(x0, x) + .9, min(x1, x + span) - .9
            if b > a:
                tone = mix(STONE_MID, STONE if rng.random() < .6 else STONE_SHADE, rng.uniform(.1, .5))
                c.put(c.mask(box(a, y + .9, b, min(y1, y + course) - .9)), tone)
                c.put(c.mask(box(a, y + .9, b, y + 2.3)), mix(tone, (255, 255, 255), .3))
            x += span
    c.tone(wall * np.clip((c.x - x0) / (x1 - x0), 0, 1), -.16)


def lamp(c, x, y, r=4.4):
    """A caged lamp under a hood."""
    c.put(c.mask(lambda p: p.poly([(x - r * 1.7, y), (x + r * 1.7, y), (x + r * .8, y - r), (x - r * .8, y - r)])), NAVY)
    c.put(c.mask(lambda p: p.ellipse(x, y + r * .7, r, r)), LAMP)
    c.put(c.mask(lambda p: p.ellipse(x - r * .3, y + r * .5, r * .42)), (255, 248, 226))


def rail(c, x0, x1, y, h=25, gaps=22):
    """A handrail behind the body that walks the board at `y`."""
    for x in np.linspace(x0 + 2, x1 - 2, max(2, round((x1 - x0) / gaps) + 1)):
        bar(c, (x, y - h), (x, y), 2.2, STEEL)
    bar(c, (x0, y - h), (x1, y - h), 2.8, STEEL_LIGHT)
    bar(c, (x0, y - h * .5), (x1, y - h * .5), 1.5, STEEL)


# ---------------------------------------------------------- the watchtower

TOWER_W, TOWER_H = 176, 392
#: Each board: x0, x1 in the frame, and its height over the ground.
TOWER_LANDINGS = ((10, 90, 64), (90, 170, 128), (10, 90, 192), (4, 172, 256))


def watchtower(c, k):
    g = TOWER_H
    cabin = g - 256
    legs = (14, 162)
    # The far legs and their braces, darker: the tower has depth.
    for x in (40, 136):
        post(c, x - 3, x + 3, cabin, g - 10, STEEL_DARK)
    for y0, y1 in ((g - 14, g - 128), (g - 128, cabin + 6)):
        bar(c, (40, y0), (136, y1), 2.4, STEEL_DARK)
        bar(c, (136, y0), (40, y1), 2.4, STEEL_DARK)
    for y0, y1 in ((g - 14, g - 128), (g - 128, cabin + 6)):
        bar(c, (legs[0], y0), (legs[1], y1), 4, NAVY_LIGHT)
        bar(c, (legs[1], y0), (legs[0], y1), 4, NAVY_LIGHT)
        c.put(c.mask(lambda p: p.ellipse(88, (y0 + y1) / 2, 6)), STEEL_DARK)
        rivets(c, [(88, (y0 + y1) / 2)], 2.2)
    for y in (g - 128, cabin + 6):
        bar(c, (legs[0], y), (legs[1], y), 5, NAVY_LIGHT)
    for x in legs:
        post(c, x - 6, x + 6, cabin, g - 10, NAVY_LIGHT)
        rivets(c, [(x, y) for y in range(cabin + 20, g - 20, 24)], 1.2)
        stone(c, x - 13, g - 18, x + 13, g, f"foot{x}", course=9, span=16)
    # Rails end where the next board is reached.
    for (x0, x1, up), (a, b) in zip(TOWER_LANDINGS[:3], ((10, 60), (120, 170), (10, 60))):
        rail(c, a, b, g - up, 22, 18)
        deck(c, x0, x1, g - up)
    # The cabin: the back wall and its long window. The front is open.
    top = cabin - 92
    panel(c, 12, top, 164, cabin, STONE)
    c.put(c.mask(box(20, top + 12, 156, top + 54)), STEEL_DARK)
    glass = c.mask(box(23, top + 15, 153, top + 51))
    c.paint(glass, c.ramp([(top + 15, mix(WINDOW, (255, 255, 255), .45)), (top + 51, WINDOW)]))
    c.put(glass * c.mask(lambda p: [p.poly([(x, top + 51), (x + 14, top + 15), (x + 21, top + 15), (x + 7, top + 51)])
                                    for x in (30, 74, 118)]), (236, 246, 250), .5)
    for x in (64, 108):
        post(c, x - 2, x + 2, top + 13, top + 53, STEEL)
    c.put(c.mask(box(12, cabin - 32, 164, cabin)), NAVY)
    c.put(c.mask(box(12, cabin - 32, 164, cabin - 29)), GOLD)
    mark(c, 88, cabin - 15, 11)
    for x in (12, 164):
        post(c, x - 5, x + 5, top - 2, cabin, NAVY_LIGHT)
    deck(c, 4, 172, cabin, 11)
    # The roof, its lamp and its pennant.
    roof = [(0, top + 2), (176, top + 2), (148, top - 26), (28, top - 26)]
    c.put(c.mask(lambda p: p.poly(roof)), NAVY)
    c.put(c.mask(lambda p: [p.line([(x, top + 2), (88 + (x - 88) * .7, top - 26)], 1.4) for x in range(14, 176, 15)]), NAVY_LIGHT)
    c.put(c.mask(box(0, top - 1, 176, top + 4)), GOLD)
    c.put(c.mask(box(24, top - 30, 152, top - 25)), STEEL_LIGHT)
    lamp(c, 46, top + 6)
    lamp(c, 130, top + 6)
    # Its pennant moves, so it is its own prop (`ga_pennant`).
    bar(c, (88, 2), (88, top - 28), 2.6, STEEL_LIGHT)


# --------------------------------------------------- the fence and the yard

FENCE_W, FENCE_H = 160, 124


def fence(c, k):
    top = 26
    mesh = c.mask(box(0, top + 4, FENCE_W, FENCE_H - 14))
    lines = c.mask(lambda p: [p.line([(x, top), (x + FENCE_H, top + FENCE_H)], .8) for x in range(-FENCE_H, FENCE_W, 8)]
                   + [p.line([(x, top), (x - FENCE_H, top + FENCE_H)], .8) for x in range(0, FENCE_W + FENCE_H, 8)])
    c.put(mesh * lines, STEEL_LIGHT, .9)
    # Coiled wire between the arms.
    c.put(c.mask(lambda p: [p.ring(x, 13, 8, 1.1) for x in range(0, FENCE_W + 8, 8)]), STEEL, .95)
    for y in (6, 20):
        bar(c, (0, y), (FENCE_W, y), 1.1, STEEL_LIGHT)
    bar(c, (0, top + 3), (FENCE_W, top + 3), 3.4, NAVY_LIGHT)
    bar(c, (0, 72), (FENCE_W, 72), 2.2, NAVY_LIGHT)
    c.put(c.mask(box(0, FENCE_H - 16, FENCE_W, FENCE_H)), STONE_MID)
    c.put(c.mask(box(0, FENCE_H - 16, FENCE_W, FENCE_H - 13)), STONE_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, FENCE_H - 13, x + 1.2, FENCE_H) for x in (40, 80, 120)]), STONE_SHADE)
    for x in (0, 80, 160):
        post(c, x - 4, x + 4, 2, FENCE_H, NAVY_LIGHT)
        c.put(c.mask(box(x - 5, 0, x + 5, 4)), GOLD)
    c.put(c.mask(box(22, 44, 58, 68)), NAVY)
    c.put(c.mask(lambda p: p.line([(40, 47), (50, 64), (30, 64), (40, 47), (50, 64)], 1.8)), GOLD_LIGHT)
    rivets(c, [(25, 47), (55, 47), (25, 65), (55, 65)], .9)


def paving(c, k):
    c.put(c.mask(box(0, 0, 248, 14)), STONE_MID)
    c.put(c.mask(box(0, 0, 248, 3)), STONE_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, 3, x + 1.6, 14) for x in (0, 62, 124, 186)]), STONE_SHADE)
    c.put(c.mask(box(0, 11.5, 248, 14)), STONE_SHADE)
    rng = c.rand("chips")
    c.put(c.mask(lambda p: [p.ellipse(rng.uniform(4, 244), rng.uniform(5, 10), rng.uniform(.5, 1.2)) for _ in range(34)]), STONE_SHADE, .7)


ARCH_W, ARCH_H = 188, 252


def checkpoint_arch(c, k):
    """The barrier leaf goes up between the two posts, into the head."""
    g = ARCH_H
    for x0, x1 in ((58, 78), (110, 130)):
        post(c, x0, x1, 60, g - 34, NAVY_LIGHT)
        stone(c, x0 - 7, g - 36, x1 + 7, g, f"foot{x0}", course=12, span=20)
        hazard(c, x0 - 7, x1 + 7, g - 39, 4)
        rivets(c, [(x, y) for x in (x0 + 4, x1 - 4) for y in range(82, g - 44, 22)], 1.2)
    for s in (-1, 1):
        x = 94 + s * 36
        bar(c, (x, 112), (94 + s * 78, 64), 5, STEEL)
    c.put(c.mask(box(0, 6, ARCH_W, 66)), GOLD)
    c.put(c.mask(box(2.5, 8.5, ARCH_W - 2.5, 63.5)), NAVY)
    c.put(c.mask(box(5, 11, ARCH_W - 5, 12.4)), NAVY_LIGHT)
    c.put(c.mask(box(0, 0, ARCH_W, 7)), STEEL)
    c.put(c.mask(box(0, 0, ARCH_W, 2)), STEEL_LIGHT)
    rivets(c, [(x, y) for x in (7, ARCH_W - 7) for y in (16, 58)], 1.4)
    for x in (28, 160):
        lamp(c, x, 72, 4)


# ------------------------------------------------------ the lift, the hoist

LIFT_W = 148


def lift_house(c, g, tag):
    """The enclosure at each landing: a door goes over its middle."""
    top = g - 122
    stone(c, 4, g - 16, 144, g, tag, course=8, span=22)
    panel(c, 8, top + 8, 140, g - 16, STONE, 22)
    c.put(c.mask(box(8, g - 40, 140, g - 16)), NAVY)
    c.put(c.mask(box(8, g - 41, 140, g - 38.5)), GOLD)
    for x in (10, 138):
        post(c, x - 6, x + 6, top, g - 12, NAVY_LIGHT)
        rivets(c, [(x, y) for y in range(top + 12, g - 20, 18)], 1.1)
    c.put(c.mask(box(0, top - 2, LIFT_W, top + 8)), NAVY)
    c.put(c.mask(box(0, top - 2, LIFT_W, top + 1)), GOLD)
    # The call box.
    c.put(c.mask(box(110, g - 78, 126, g - 52)), STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(118, g - 71, 3.2)), (122, 220, 170))
    c.put(c.mask(lambda p: p.ellipse(118, g - 60, 3.2)), (214, 90, 70))


def lift_doors(c, k):
    """The doors of the lift: two steel leaves in a navy frame, with a window
    in each and a hazard band across them. They slide."""
    c.put(c.mask(box(0, 0, 68, 104)), NAVY)
    c.put(c.mask(box(0, 0, 68, 2.5)), GOLD)
    c.put(c.mask(box(5, 7, 63, 104)), STEEL_DARK)
    for x0, x1 in ((6, 33.4), (34.6, 62)):
        leaf = c.mask(box(x0, 8, x1, 103))
        c.put(leaf, STEEL)
        c.put(leaf * c.mask(box(x0, 8, x0 + 2, 103)), STEEL_LIGHT)
        c.put(c.mask(box(x0 + 6, 18, x1 - 6, 42)), STEEL_DARK)
        c.put(c.mask(box(x0 + 7.5, 19.5, x1 - 7.5, 40.5)), (255, 214, 140))
        band = c.mask(box(x0, 58, x1, 68))
        c.put(band, GOLD)
        c.put(band * c.mask(lambda p: [p.poly([(x, 68), (x + 5, 68), (x + 11, 58), (x + 6, 58)]) for x in range(-2, 66, 10)]), NAVY)
        c.put(c.mask(box(x0 + 3, 78, x1 - 3, 97)), STEEL_DARK, .45)


def lift_shaft(c, k):
    """From below: the shaft goes up to the precinct over the meadow."""
    g, top = 512, 512 - 122
    for x in (26, 122):
        post(c, x - 5, x + 5, 0, top, NAVY_LIGHT)
    for n, y in enumerate(range(0, top, 65)):
        bar(c, (26, y), (122, y), 4, STEEL)
        a, b = (26, 122) if n % 2 else (122, 26)
        bar(c, (a, y), (b, min(top, y + 65)), 3, STEEL)
    for x in (66, 72, 78):
        c.put(c.mask(lambda p, x=x: p.line([(x, 0), (x, top)], 1.2)), IRON)
    lift_house(c, g, "low")


def lift_head(c, k):
    g = 208
    top = g - 122
    bar(c, (30, top), (74, 22), 6, NAVY_LIGHT)
    bar(c, (118, top), (74, 22), 6, NAVY_LIGHT)
    bar(c, (48, 56), (100, 56), 4, STEEL)
    c.put(c.mask(lambda p: p.ring(74, 26, 24, 5)), STEEL_DARK)
    c.put(c.mask(lambda p: p.ring(74, 26, 22.5, 1.6)), STEEL_LIGHT)
    for dx, dy in ((22, 0), (0, 22), (15.5, 15.5), (15.5, -15.5)):
        bar(c, (74 - dx, 26 - dy), (74 + dx, 26 + dy), 2.4, STEEL)
    c.put(c.mask(lambda p: p.ellipse(74, 26, 6)), GOLD)
    c.put(c.mask(lambda p: [p.line([(x, 26), (x, top)], 1.2) for x in (51.5, 96.5)]), IRON)
    lift_house(c, g, "high")


HOIST_W, HOIST_H = 296, 512
#: The boards of the climb: x0 from the hoist's middle, and the y of the top.
HOIST_BOARDS = ((-112, 448), (16, 384), (-112, 320), (16, 256), (-112, 192), (-48, 128))
BOARD_W = 96


def hoist_frame(c, k):
    """The freight hoist, from the lower meadow to the precinct's yard."""
    g, mid = HOIST_H, HOIST_W / 2
    west, east = 20, HOIST_W - 20
    for x in (west + 26, east - 26):
        post(c, x - 3, x + 3, 0, g - 8, STEEL_DARK)
    for n, y in enumerate(range(0, g - 20, 128)):
        y1 = min(g - 16, y + 128)
        bar(c, (west, y), (east, y1), 3.6, STEEL)
        bar(c, (east, y), (west, y1), 3.6, STEEL)
        bar(c, (west, y + 2), (east, y + 2), 5, NAVY_LIGHT)
    for x in (west, east):
        post(c, x - 7, x + 7, 0, g - 14, NAVY_LIGHT)
        rivets(c, [(x, y) for y in range(12, g - 24, 24)], 1.3)
        stone(c, x - 18, g - 22, x + 18, g, f"foot{x}", course=11, span=18)
    for dx, y in HOIST_BOARDS:
        x0 = mid + dx
        if dx != -48:
            edge = west if dx < 0 else east
            bar(c, (edge, y + 30), (x0 + (BOARD_W * .6 if dx < 0 else BOARD_W * .4), y + 7), 3, STEEL)
        deck(c, x0, x0 + BOARD_W, y)
    for x in (mid - 48, mid + 48):
        c.put(c.mask(lambda p, x=x: p.line([(x, 0), (x, 130)], 2)), STEEL_LIGHT)


def hoist_head(c, k):
    """Over the hatch in the yard: the winch on its trestle."""
    w, g = 256, 196
    for x, s in ((24, 1), (232, -1)):
        bar(c, (x - s * 10, g - 8), (x + s * 14, 34), 8, NAVY_LIGHT)
        bar(c, (x + s * 34, g - 8), (x + s * 14, 34), 6, NAVY_LIGHT)
        bar(c, (x - s * 3, 120), (x + s * 24, 120), 4, STEEL)
        stone(c, x - 20 if s > 0 else x - 44, g - 14, x + 44 if s > 0 else x + 20, g, f"foot{x}", course=7, span=16)
    post(c, 22, 234, 24, 38, NAVY_LIGHT)
    c.put(c.mask(box(16, 22, 240, 26)), GOLD)
    hazard(c, 22, 234, 36, 4)
    rivets(c, [(x, 31) for x in range(32, 232, 16)], 1.3)
    c.put(c.mask(box(104, 4, 152, 24)), STEEL_DARK)
    c.put(c.mask(box(110, 6, 146, 22)), ROPE)
    c.put(c.mask(lambda p: [p.rect(x, 6, x + 1, 22) for x in range(113, 146, 4)]), scale(ROPE, .72))
    c.put(c.mask(lambda p: p.ring(160, 14, 10, 2.6)), STEEL_LIGHT)
    for x in (122, 134):
        c.put(c.mask(lambda p, x=x: p.line([(x, 38), (x, g)], 1.8)), ROPE)
    lamp(c, 60, 46)
    lamp(c, 196, 46)


# ---------------------------------------------------- the travellers' shelter

SHELTER_W, SHELTER_H = 212, 142


def shelter(c, k):
    """A rest for those the gate has made sick, on the road to the inn."""
    g = SHELTER_H
    c.put(c.mask(box(14, 34, 198, g - 6)), CANVAS)
    wall = c.mask(box(14, 34, 198, g - 6))
    c.tone(wall * np.clip((c.y - 34) / 100, 0, 1), -.10)
    c.put(c.mask(lambda p: [p.line([(x, 56), (x + 3, g - 6)], 1) for x in range(36, 196, 27)]), scale(CANVAS, .84))
    # A shelf with cups and a kettle.
    c.put(c.mask(box(128, 88, 188, 92)), (132, 92, 60))
    for x, col in ((136, STONE_LIGHT), (147, NAVY_LIGHT), (158, STONE_LIGHT)):
        c.put(c.mask(box(x, 80, x + 7, 88)), col)
        c.put(c.mask(lambda p, x=x: p.ring(x + 8, 84, 2.6, 1)), col)
    c.put(c.mask(lambda p: p.ellipse(178, 81, 7, 7)), GOLD)
    c.put(c.mask(lambda p: p.line([(172, 80), (166, 75)], 2.2)), GOLD)
    c.put(c.mask(lambda p: p.ring(178, 74, 4.5, 1.4)), IRON)
    for x in (12, 200):
        post(c, x - 5, x + 5, 20, g, NAVY_LIGHT)
        c.put(c.mask(box(x - 8, g - 6, x + 8, g)), STONE_MID)
    # The striped awning, and the board under it.
    awn = c.mask(lambda p: p.poly([(20, 4), (192, 4), (SHELTER_W, 30), (0, 30)]))
    c.put(awn, NAVY)
    n = 10
    c.put(awn * c.mask(lambda p: [p.poly([(20 + 172 * i / n, 4), (20 + 172 * (i + 1) / n, 4), (SHELTER_W * (i + 1) / n, 30),
                                          (SHELTER_W * i / n, 30)]) for i in range(1, n, 2)]), STONE_LIGHT)
    for i in range(n):
        a, b = SHELTER_W * i / n, SHELTER_W * (i + 1) / n
        c.put(c.mask(lambda p, a=a, b=b: p.ellipse((a + b) / 2, 30, (b - a) / 2, 6)), STONE_LIGHT if i % 2 else NAVY)
    c.put(c.mask(box(18, 38, 194, 60)), GOLD)
    c.put(c.mask(box(20, 40, 192, 58)), NAVY)


# ------------------------------------------------------ seen from below

PIER_W, PIER_H = 112, 480


def pier(c, k):
    """A pier of the precinct, footed in the lower meadow."""
    g = PIER_H
    stone(c, 24, 54, 88, g - 40, "shaft", 22, 36)
    c.put(c.mask(lambda p: p.poly([(24, 60), (88, 60), (112, 22), (0, 22)])), STONE_MID)
    c.put(c.mask(lambda p: p.poly([(0, 22), (24, 60), (32, 60), (12, 22)])), STONE_LIGHT)
    c.put(c.mask(lambda p: p.poly([(88, 60), (112, 22), (98, 22), (78, 60)])), STONE_SHADE)
    c.put(c.mask(box(0, 0, PIER_W, 24)), STONE)
    c.put(c.mask(box(0, 0, PIER_W, 4)), STONE_LIGHT)
    c.put(c.mask(box(0, 20, PIER_W, 24)), STONE_SHADE)
    c.put(c.mask(box(24, 150, 88, 206)), NAVY)
    for y in (148, 204):
        c.put(c.mask(box(22, y, 90, y + 4)), GOLD)
    mark(c, 56, 178, 19)
    stone(c, 10, g - 44, 102, g, "foot", 22, 40)
    c.put(c.mask(box(10, g - 46, 102, g - 41)), STONE_LIGHT)
    # Moss where the meadow is damp.
    rng = c.rand("moss")
    c.put(c.mask(lambda p: [p.ellipse(rng.uniform(12, 100), g - rng.uniform(0, 34) ** 1.0, rng.uniform(3, 9), rng.uniform(2, 5))
                            for _ in range(24)]) * c.mask(box(10, g - 44, 102, g)), (104, 138, 74), .8)


CATWALK_W, CATWALK_DECK = 240, 120


def catwalk(c, k):
    """A riggers' walk hung under the precinct."""
    y = CATWALK_DECK
    for x in (14, 120, 226):
        bar(c, (x, 0), (x, y), 2.6, STEEL)
        c.put(c.mask(box(x - 5, y - 4, x + 5, y + 12)), STEEL_DARK)
    rail(c, 2, CATWALK_W - 2, y, 26, 26)
    deck(c, 0, CATWALK_W, y, 10)
    for a, b in ((14, 60), (120, 74), (120, 166), (226, 180)):
        bar(c, (a, y + 10), (b, y + 24), 2.4, STEEL)
    bar(c, (52, y + 24), (188, y + 24), 3, NAVY_LIGHT)


# ------------------------------------------------------ the access panel

PANEL_W, PANEL_H = 44, 92
RED, GREEN = (226, 74, 62), (104, 220, 140)


def access_panel(c, k, *, cleared):
    """A credential reader on a post. The two looks have one frame, so a room
    puts the cleared one over the other when the gate is open."""
    g = PANEL_H
    lit = GREEN if cleared else RED
    c.put(c.mask(box(8, g - 7, 36, g)), STONE_MID)
    c.put(c.mask(box(8, g - 7, 36, g - 4.5)), STONE_LIGHT)
    post(c, 16, 28, 48, g - 6, NAVY_LIGHT)
    hazard(c, 16, 28, g - 14, 5)
    # The head: a hooded case that leans to the reader.
    c.put(c.mask(lambda p: p.poly([(3, 6), (41, 6), (41, 52), (3, 52)])), STEEL_DARK)
    c.put(c.mask(box(5, 8, 39, 50)), NAVY)
    c.put(c.mask(box(5, 8, 39, 10)), NAVY_LIGHT)
    c.put(c.mask(lambda p: p.poly([(0, 7), (44, 7), (39, 0), (5, 0)])), STEEL)
    c.put(c.mask(box(5, 0, 39, 1.8)), STEEL_LIGHT)
    # The screen: a barred road, or an open one.
    c.put(c.mask(box(8, 12, 36, 31)), (18, 26, 38))
    c.put(c.mask(box(9.5, 13.5, 34.5, 29.5)), scale(lit, .26))
    c.put(c.mask(lambda p: p.line([(22, 15.5), (30, 27.5), (14, 27.5), (22, 15.5), (30, 27.5)], 1.6)), lit)
    if cleared:
        c.put(c.mask(lambda p: p.line([(18.4, 23.4), (21.4, 26), (26.4, 19.6)], 2)), (226, 255, 234))
    else:
        c.put(c.mask(box(18, 22, 26, 24.4)), (255, 226, 220))
    # The slot for the card, and its lamp.
    c.put(c.mask(box(9, 35, 28, 46)), STEEL)
    c.put(c.mask(box(9, 35, 28, 36.4)), STEEL_LIGHT)
    c.put(c.mask(box(11.5, 39, 25.5, 41.4)), BLACK)
    c.put(c.mask(lambda p: p.ellipse(33.4, 40.5, 3.6)), STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(33.4, 40.5, 2.7)), lit)
    c.put(c.mask(lambda p: p.ellipse(32.6, 39.6, .9)), (255, 255, 246))


# ----------------------------------------------------------- the barracks

BARRACKS_W, BARRACKS_H = 384, 262
#: The gallery that a body stands on: x0, x1 and its height over the ground.
BARRACKS_GALLERY = (32, 336, 128)


def _window(c, x, y, w, h, lit=False):
    c.put(c.mask(box(x - 3, y - 3, x + w + 3, y + h + 3)), NAVY_LIGHT)
    pane = c.mask(box(x, y, x + w, y + h))
    tone = (250, 220, 156) if lit else WINDOW
    c.paint(pane, c.ramp([(y, mix(tone, (255, 255, 255), .4)), (y + h, tone)]))
    c.put(c.mask(box(x + w / 2 - 1, y, x + w / 2 + 1, y + h)), NAVY_LIGHT)
    c.put(c.mask(box(x, y + h * .5 - 1, x + w, y + h * .5 + 1)), NAVY_LIGHT)
    c.put(c.mask(box(x - 5, y + h + 3, x + w + 5, y + h + 7)), STONE_LIGHT)


def barracks(c, k):
    """The garrison's house: two floors, a gallery, and the stove's pipe."""
    g, w = BARRACKS_H, BARRACKS_W
    roof = 62
    # The stove's pipe is behind the roof.
    post(c, 306, 318, 8, 60, STEEL)
    c.put(c.mask(lambda p: p.poly([(300, 10), (324, 10), (318, 3), (306, 3)])), STEEL_DARK)
    stone(c, 12, g - 22, w - 12, g, "plinth", course=11, span=30)
    panel(c, 16, roof - 4, w - 16, g - 22, STONE, 32)
    c.put(c.mask(box(16, g - 50, w - 16, g - 22)), NAVY)
    c.put(c.mask(box(16, g - 51, w - 16, g - 48.5)), GOLD)
    for x in (18, 128, 256, w - 18):
        post(c, x - 5, x + 5, roof, g - 20, NAVY_LIGHT)
        rivets(c, [(x, y) for y in range(roof + 12, g - 28, 26)], 1.1)
    # Below: two windows and the lit door bay (the room puts the door there).
    _window(c, 48, g - 104, 52, 38, lit=True)
    _window(c, 290, g - 104, 52, 38)
    c.put(c.mask(box(148, g - 108, 236, g - 92)), GOLD)
    c.put(c.mask(box(150, g - 106, 234, g - 94)), NAVY)
    # Above: the bunk rooms.
    for x, lit in ((44, False), (150, True), (196, False), (288, False)):
        _window(c, x, roof + 16, 36, 34, lit)
    mark(c, 114, roof + 32, 9)
    # The gallery: a board on brackets, with its rail. The washing on it is
    # `ga_washing`.
    x0, x1, up = BARRACKS_GALLERY
    y = g - up
    for x in (56, 128, 256, 312):
        bar(c, (x, y + 32), (x + (14 if x < 192 else -14), y + 9), 4, STEEL)
    rail(c, x0, x1, y, 26, 28)
    deck(c, x0, x1, y, 10)
    # The roof.
    c.put(c.mask(lambda p: p.poly([(0, roof), (w, roof), (w - 34, 20), (34, 20)])), NAVY)
    c.put(c.mask(lambda p: [p.line([(x, roof), (w / 2 + (x - w / 2) * .82, 20)], 1.4) for x in range(12, w, 18)]), NAVY_LIGHT)
    c.put(c.mask(box(0, roof - 3, w, roof + 4)), GOLD)
    c.put(c.mask(box(30, 16, w - 30, 22)), STEEL_LIGHT)
    for x in (140, 244):
        lamp(c, x, g - 100, 4)


def flagpole(c, k):
    g = 236
    stone(c, 2, g - 12, 34, g, "foot", course=6, span=12)
    post(c, 16, 20, 6, g - 10, STEEL_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(18, 5, 4.4)), GOLD)


# ------------------------------------------------------ things that move
#
# Each is apart from the still art it hangs on. `t` is the loop time, 0 to 1.


def _wave(u, t, size):
    """How far cloth is moved at `u` of its length: not at all at the pole."""
    return size * u * math.sin(math.tau * (u * 1.2 - t))


def flag(c, k, t):
    """The Administration's flag. Its hoist is at x 2."""
    us = [i / 16 for i in range(17)]
    top = [(2 + 66 * u, 8 + _wave(u, t, 6)) for u in us]
    low = [(x, y + 42) for x, y in top]
    cloth = c.mask(lambda p: p.poly(top + low[::-1]))
    c.put(cloth, NAVY)
    c.put(cloth * c.mask(lambda p: p.poly(top + [(x, y + 5.5) for x, y in top[::-1]])), GOLD)
    for i, u in enumerate(us[:-1]):
        lit = math.cos(math.tau * (u * 1.2 - t)) * min(1, u * 3)
        if abs(lit) > .25:
            strip = cloth * c.mask(lambda p: p.poly([top[i], top[i + 1], low[i + 1], low[i]]))
            c.put(strip, NAVY_LIGHT if lit > 0 else scale(NAVY, .6), .5 * abs(lit))
    x, y = 34, 8 + _wave(.5, t, 6) + 24
    mark(c, x, y, 12)


def pennant(c, k, t):
    us = [i / 8 for i in range(9)]
    top = [(1 + 34 * u, 4 + 6 * u + _wave(u, t, 3.4)) for u in us]
    low = [(1 + 34 * u, 18 - 7 * u + _wave(u, t, 3.4)) for u in us]
    c.put(c.mask(lambda p: p.poly(top + low[::-1])), GOLD)
    c.put(c.mask(lambda p: p.line([(x, y + 1.4) for x, y in top], 1.4)), GOLD_LIGHT)


def washing(c, k, t):
    """The garrison's washing, on a line by the gallery."""
    line = [(0, 3), (36, 7), (72, 3)]
    c.put(c.mask(lambda p: p.line(line, 1)), ROPE)
    for n, (x, col, tall) in enumerate(((6, NAVY_LIGHT, 19), (26, CANVAS, 14), (46, NAVY_LIGHT, 19))):
        s = 2.6 * math.sin(math.tau * (t + n * .17))
        y = 5 if n != 1 else 6.4
        c.put(c.mask(lambda p: p.poly([(x, y), (x + 15, y + .6), (x + 14.5 + s, y + tall), (x + .5 + s, y + tall)])), col)
        c.put(c.mask(lambda p: p.line([(x + 5, y + 2), (x + 5 + s * .8, y + tall - 2)], 1)), scale(col, .78))
        for px in (x + 1.6, x + 12):
            c.put(c.mask(box(px, y - 2.6, px + 1.6, y + 2.4)), (178, 134, 86))


LOAD_W, LOAD_H = 104, 300


def hoist_load(c, k, t):
    """A crate on the hoist's rope. It swings a little from the top."""
    swing = math.radians(2.2) * math.sin(math.tau * t)
    ca, sa = math.cos(swing), math.sin(swing)
    at = lambda x, y: (LOAD_W / 2 + x * ca - y * sa, x * sa + y * ca)
    for x in (-3, 3):
        c.put(c.mask(lambda p: p.line([at(x, 0), at(x, 214)], 1.8)), ROPE)
    c.put(c.mask(lambda p: p.line([at(-26, 240), at(0, 214), at(26, 240)], 2)), ROPE)
    c.put(c.mask(lambda p: p.poly([at(-30, 240), at(30, 240), at(30, 284), at(-30, 284)])), (150, 108, 66))
    for y in (254, 269):
        c.put(c.mask(lambda p: p.line([at(-30, y), at(30, y)], 1.4)), (104, 72, 44))
    for x in (-27, 27):
        c.put(c.mask(lambda p: p.line([at(x, 240), at(x, 284)], 6)), (178, 134, 86))
    mark(c, *at(0, 262), 11)


# --------------------------------------------------- inside the barracks

BUNK_CONTACTS = (("approach", (60, 104)), ("pillow", (22, 72)), ("foot", (106, 76)))


def bunk(c, k):
    """A steel double bunk. A body uses the lower bed."""
    g = 104
    for x in (5, 115):
        post(c, x - 4, x + 4, 2, g, NAVY_LIGHT)
        c.put(c.mask(lambda p, x=x: p.ellipse(x, 3, 4.6)), GOLD)
    for y, blanket in ((30, NAVY_LIGHT), (76, (150, 66, 60))):
        c.put(c.mask(box(5, y + 10, 115, y + 17)), STEEL_DARK)
        c.put(c.mask(box(5, y + 10, 115, y + 12)), STEEL_LIGHT)
        c.put(c.mask(box(9, y, 111, y + 10)), CANVAS)
        c.put(c.mask(lambda p, y=y: p.poly([(42, y - 2), (111, y - 2), (111, y + 13), (42, y + 13)])), blanket)
        c.put(c.mask(box(42, y - 2, 111, y + .4)), mix(blanket, (255, 255, 255), .3))
        c.put(c.mask(box(42, y - 2, 48, y + 13)), STONE_LIGHT)
        c.put(c.mask(lambda p, y=y: p.ellipse(23, y - 1.5, 12, 4.6)), (246, 242, 234))
    for y in (50, 64):
        bar(c, (100, y), (115, y), 2, STEEL)


def lockers(c, k):
    g = 96
    for n, x in enumerate((0, 32, 64)):
        c.put(c.mask(box(x + .5, 4, x + 31.5, g - 4)), NAVY_LIGHT)
        c.put(c.mask(box(x + 2.5, 7, x + 29.5, g - 7)), mix(NAVY_LIGHT, NAVY, .35))
        c.put(c.mask(box(x + 2.5, 7, x + 4, g - 7)), mix(NAVY_LIGHT, (255, 255, 255), .3))
        c.put(c.mask(lambda p, x=x: [p.rect(x + 9, y, x + 23, y + 1.6) for y in (13, 17, 21)]), NAVY)
        c.put(c.mask(box(x + 23, 46, x + 26, 56)), GOLD)
        c.put(c.mask(box(x + 9, 28, x + 23, 35)), CANVAS)
        c.put(c.mask(box(x + 11, 31, x + 17 + n * 2, 32.4)), BLACK)
    c.put(c.mask(box(0, 0, 96, 5)), STEEL)
    c.put(c.mask(box(2, g - 5, 94, g)), STEEL_DARK)
    c.put(c.mask(box(66, 60, 92, 63)), (178, 60, 56))


def roster(c, k):
    """The duty roster: six names, which is the whole garrison."""
    c.put(c.mask(box(0, 0, 104, 72)), (120, 84, 54))
    c.put(c.mask(box(4, 4, 100, 68)), (196, 158, 108))
    c.put(c.mask(box(10, 9, 62, 63)), (246, 242, 230))
    c.put(c.mask(box(10, 9, 62, 17)), NAVY)
    for n in range(6):
        y = 21 + n * 7
        c.put(c.mask(box(14, y, 32 + n % 3 * 4, y + 2)), BLACK)
        for m in range(3):
            c.put(c.mask(box(44 + m * 6, y - 1, 47.6 + m * 6, y + 2.6)), GREEN if (n + m) % 3 else (206, 200, 186))
    c.put(c.mask(lambda p: p.poly([(68, 12), (94, 10), (95, 36), (69, 38)])), (226, 236, 240))
    c.put(c.mask(lambda p: p.line([(72, 30), (79, 21), (84, 26), (91, 17)], 1.6)), (96, 132, 88))
    c.put(c.mask(lambda p: p.poly([(70, 43), (92, 44), (91, 62), (69, 61)])), (250, 226, 150))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.6) for x, y in ((36, 10), (81, 13), (80, 45))]), RED)


def radio_desk(c, k):
    g = 84
    c.put(c.mask(box(2, 40, 126, 46)), (150, 106, 66))
    c.put(c.mask(box(2, 40, 126, 41.8)), (190, 144, 96))
    for x0, x1 in ((6, 40), (112, 122)):
        c.put(c.mask(box(x0, 46, x1, g)), (118, 82, 52))
        c.put(c.mask(box(x0, 46, x0 + 2, g)), (156, 112, 72))
    for y in (52, 66):
        c.put(c.mask(box(10, y, 36, y + 11)), (134, 94, 60))
        c.put(c.mask(box(20, y + 4, 26, y + 6)), GOLD)
    c.put(c.mask(box(14, 10, 70, 40)), STEEL_DARK)
    c.put(c.mask(box(16, 12, 68, 38)), NAVY_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(31, 25, 10)), NAVY)
    c.put(c.mask(lambda p: [p.rect(23, y, 39, y + 1.2) for y in (20, 24, 28)]), STEEL_LIGHT)
    c.put(c.mask(box(46, 15, 64, 24)), LAMP)
    c.put(c.mask(box(54, 15, 55.4, 24)), RED)
    for x in (49, 57, 64):
        c.put(c.mask(lambda p, x=x: p.ellipse(x, 31, 2.6)), GOLD)
    bar(c, (62, 11), (74, 0), 1.4, STEEL_LIGHT)
    c.put(c.mask(lambda p: p.poly([(82, 40), (108, 40), (105, 36), (85, 36)])), (246, 242, 230))
    c.put(c.mask(lambda p: p.ring(116, 36, 3.4, 1.4)), STONE_LIGHT)
    c.put(c.mask(box(109, 31, 116, 40)), STONE_LIGHT)


def wall_bay(c, k):
    """The wall of a GA room: painted panels over a navy dado."""
    panel(c, 0, 0, 192, 304, (206, 204, 206), 48)
    c.put(c.mask(box(0, 212, 192, 304)), mix(NAVY, NAVY_LIGHT, .35))
    c.put(c.mask(lambda p: [p.rect(x, 218, x + 1.4, 296) for x in range(0, 192, 24)]), NAVY)
    c.put(c.mask(box(0, 208, 192, 213)), GOLD)
    c.put(c.mask(box(0, 296, 192, 304)), STEEL_DARK)
    c.put(c.mask(box(0, 0, 192, 7)), NAVY_LIGHT)
    rivets(c, [(x, y) for x in (4, 52, 100, 148) for y in (18, 200)], 1.2)


INK_LINE = (28, 28, 40)


def window_bay(c, k):
    """A bay of the GA wall with an open window: a steel frame, square."""
    # One unit more on each side, under the bays beside it.
    for top, bottom, colour in ((0, 208, (200, 198, 200)), (208, 213, GOLD), (213, 304, NAVY)):
        c.put(c.mask(box(-1, top, 1, bottom)), colour)
    wall_bay(c, k)
    x0, y0, x1, y1 = 34, 48, 126, 150
    c.put(c.mask(box(x0 - 7, y0 - 7, x1 + 7, y1 + 7)), INK_LINE)
    c.put(c.mask(box(x0 - 5, y0 - 5, x1 + 5, y1 + 5)), NAVY_LIGHT)
    c.put(c.mask(box(x0 - 5, y0 - 5, x1 + 5, y0 - 3.4)), STONE_LIGHT)
    c.put(c.mask(box(x0, y0, x1, y1)), INK_LINE)
    hole = c.mask(box(x0 + 1.6, y0 + 4, x1 - 1.6, y1 - 1.6))
    c.cut(hole)
    for left, wide in ((8, 11), (25, 4)):
        c.put(c.mask(lambda p: p.poly([(x0 + left + 34, y0), (x0 + left + 34 + wide, y0), (x0 + left + wide, y1), (x0 + left, y1)])) * hole,
              (255, 255, 255), .16)
    for spread, colour in ((2.6, INK_LINE), (1.4, STEEL_LIGHT)):
        for x in (x0 + 31, x0 + 61):
            c.put(c.mask(box(x - spread, y0 + 1, x + spread, y1 - 1)), colour)
        c.put(c.mask(box(x0 + 1, y0 + 50 - spread, x1 - 1, y0 + 50 + spread)), colour)
    c.put(c.mask(box(x0 - 11, y1 + 4, x1 + 11, y1 + 14)), INK_LINE)
    c.put(c.mask(box(x0 - 9.4, y1 + 5.6, x1 + 9.4, y1 + 12.4)), STONE_LIGHT)
    rivets(c, [(x, y) for x in (x0 - 2.5, x1 + 2.5) for y in (y0 + 8, y0 + 50, y1 - 8)], 1.1)


def _piece(w, h, draw, **kw):
    return Piece.foreground((0, 0, w, h), draw, ink=INK, **kw)


PIECES: Dict[str, Piece] = {
    "ga_access_panel": _piece(PANEL_W, PANEL_H, partial(access_panel, cleared=False)),
    "ga_access_panel_cleared": _piece(PANEL_W, PANEL_H, partial(access_panel, cleared=True)),
    "ga_barracks": _piece(BARRACKS_W, BARRACKS_H, barracks),
    "ga_flagpole": _piece(36, 236, flagpole),
    "ga_flag": Piece((0, 0, 72, 62), flag, px=4, frames=14, frame_ms=85, ink=INK),
    "ga_pennant": Piece((0, 0, 38, 24), pennant, px=4, frames=10, frame_ms=85, ink=INK),
    "ga_washing": Piece((0, 0, 72, 28), washing, px=4, frames=12, frame_ms=120, ink=INK),
    "ga_hoist_load": Piece((0, 0, LOAD_W, LOAD_H), hoist_load, px=3, frames=16, frame_ms=140, ink=INK),
    "ga_bunk": _piece(120, 104, bunk, contacts=BUNK_CONTACTS),
    "ga_lockers": _piece(96, 96, lockers),
    "ga_roster": _piece(104, 72, roster),
    "ga_radio_desk": _piece(128, 84, radio_desk),
    "ga_interior_bay": Piece((0, 0, 192, 304), wall_bay),
    "ga_interior_window_bay": Piece((-1, 0, 161, 304), window_bay, body=(0, 0, 160, 304)),
    "ga_watchtower": _piece(TOWER_W, TOWER_H, watchtower),
    "ga_fence": _piece(FENCE_W, FENCE_H, fence),
    "ga_paving": Piece.foreground((0, 0, 248, 14), paving),
    "ga_checkpoint_arch": _piece(ARCH_W, ARCH_H, checkpoint_arch),
    "ga_lift_shaft": _piece(LIFT_W, 512, lift_shaft),
    "ga_lift_head": _piece(LIFT_W, 208, lift_head),
    "ga_lift_doors": Piece((0, 0, 68, 104), lift_doors, ink=INK,
                           leaves=(DoorLeaf((6, 8, 34, 103), slides=True), DoorLeaf((34, 8, 62, 103), hinge="right", slides=True))),
    "ga_hoist_frame": _piece(HOIST_W, HOIST_H, hoist_frame),
    "ga_hoist_head": _piece(256, 196, hoist_head),
    "ga_rest_shelter": _piece(SHELTER_W, SHELTER_H, shelter),
    "ga_pier": _piece(PIER_W, PIER_H, pier),
    "ga_catwalk": _piece(CATWALK_W, CATWALK_DECK + 28, catwalk),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
