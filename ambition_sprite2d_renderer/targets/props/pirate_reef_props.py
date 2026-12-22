"""The Wreckers' Reef (`pirate_wreckers_reef`, PvN dimension): out of the
Pirate Port, east of the docks: a galleon broken on the reef, and the
wreckers who lured her there with a false light.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/pirate_port/make_specs.py` (`reef`): the
shore (y 768, x ..420), the reef's rocks (x 500..580 top 740, 700..780 top
720), the boarding net (x 800..880, y 680), the stern section (x 880..1480,
deck y 616, its aft castle y 520 from x 1320), the bow section (x 1760..2300,
deck y 672), the mast stump's top (x 1960..2060, y 440), the east rocks
(x 2380.., top 640); the sea from y 784 to the bed at 928.

- The shore, each its own prop: `reef_sandbank`, `reef_rock` (one stack,
  set twice), `reef_false_light` (the wreckers' lantern and mirror on a
  spar, lit to look like a harbour). The salvage is `dockside_cargo`.
- `reef_wreck`: the galleon in two: the stern with its windows and aft
  castle, the main mast fallen across the gap, a torn sail; the bow with its
  figurehead (a lion) and bowsprit, the foremast's stump and its broken
  top; the rocks at the east end.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from . import _cargo
from ._finish import bump, contour, curve, relief, rod, shift, smooth, solid
from ._town_kit import box, mix, scale
from .eureka_props import Batch, edge_line
from .pirate_port_props import HULL, HULL_BAND, HULL_DARK, PAL, PLANK, PLANK_DARK, PLANK_LIGHT, ROPE, SAIL, TIMBER, planks

DECK, SEA, BED = 768, 784, 928
NET = (800, 880, 680)
STERN = (880, 1480, 616)
AFT = (1320, 1480, 520)
BOW = (1760, 2300, 672)
STUMP = (1960, 2060, 440)
EAST_ROCKS = (2380, 2544, 640)
SPAR = ((1456, 608), (1488, 608), (1760, 672), (1784, 672))
SAND = (206, 186, 140)
ROCK = (92, 96, 96)
LAMP = (255, 214, 140)


def rock(c, x0, x1, top, bottom=BED, tag="rock"):
    m = c.mask(lambda p: p.poly([(x0, bottom), (x0 + 6, top + 10), (x0 + (x1 - x0) * 0.4, top), (x1 - 8, top + 4), (x1, bottom)]))
    c.put(m, ROCK)
    c.tone(m * (c.noise(("reef", tag, x0), 4, 6, 3) - 0.5), 0.35)
    c.put(m * c.mask(box(x0, top, x1, top + 4)), mix(ROCK, (255, 255, 255), 0.3))
    c.put(m * np.clip((c.noise(("weed", x0), 8, 4, 2) - 0.55) * 4, 0, 1) * (c.y > SEA - 10), (60, 96, 60))


def sandbank(c, k):
    """The beach: rippled sand with a wrack line of weed and shells, wet and
    dark where it runs down into the sea."""
    ink = (92, 74, 52)
    top = curve([(-10, DECK), (120, DECK), (260, DECK), (380, DECK + 0.6), (424, DECK + 5), (446, DECK + 42), (462, DECK + 100), (484, BED + 2)], closed=False)
    sand = c.mask(lambda p: p.poly([*top, (0, BED + 2), (-10, BED + 2)]))
    c.paint(sand, c.ramp([(DECK, (232, 210, 160)), (DECK + 22, (214, 190, 140)), (SEA + 22, (176, 150, 108)), (BED, (112, 100, 84))]))
    ripple = np.sin(c.y * 0.62 + np.sin(c.x * 0.045) * 2.2 + c.noise("dunes", 7, 4, 2) * 6.0)
    c.tone(sand * np.clip((c.y - DECK - 5) / 12, 0, 1) * ripple, 0.055)
    c.tone(sand * (c.noise("grit", 240, 90, 2) - 0.5), 0.16)
    c.put(np.clip(sand - shift(c, sand, dy=1.6), 0, 1), (252, 238, 200), 0.8)
    c.put(np.clip(sand - shift(c, sand, dx=-2.4), 0, 1) * (c.x > 380), ink, 0.5)
    rng = c.rand("beach")
    pebbles = [(rng.uniform(4, 440), rng.uniform(DECK + 8, BED - 8), rng.uniform(1.2, 3.4)) for _ in range(120)]
    c.put(c.mask(lambda p: [p.ellipse(x, y + 0.7, r, r * 0.62) for x, y, r in pebbles]) * sand, (104, 88, 68), 0.8)
    for t in range(3):
        tone = ((186, 178, 164), (150, 134, 116), (222, 208, 182))[t]
        c.put(c.mask(lambda p, t=t: [p.ellipse(x, y, r, r * 0.6) for x, y, r in pebbles[t::3]]) * sand, tone)
    # The wrack line.
    for x in np.arange(20, 420, 9.0):
        x = x + rng.uniform(-4, 4)
        frond = curve([(x, DECK + 1.6), (x + rng.uniform(2, 6), DECK - rng.uniform(0.4, 2.2)), (x + rng.uniform(8, 14), DECK + 1.4)], closed=False)
        if rng.random() < 0.55:
            c.put(c.mask(lambda p, frond=frond: p.line(frond, 1.5)), rng.choice([(66, 74, 48), (84, 70, 44), (52, 62, 46)]))
    for x, r in ((58, 3.0), (162, 2.4), (258, 3.4), (338, 2.6)):
        shell = c.mask(lambda p, x=x, r=r: p.poly([(x, DECK + 2)] + [(x + r * math.cos(t), DECK + 2 + r * 1.1 * math.sin(t)) for t in np.linspace(math.pi, math.tau, 10)]))
        contour(c, shell, ink, 0.4)
        c.put(shell, (246, 226, 208))
        c.put(c.mask(lambda p, x=x, r=r: [p.line([(x, DECK + 2), (x + r * math.cos(t), DECK + 2 + r * math.sin(t))], 0.35) for t in np.linspace(math.pi * 1.15, math.pi * 1.85, 5)]), (196, 142, 124))


def reef_rock(c, k):
    """One stack of the reef: faceted slabs, a dry pale crown, barnacles at
    the waterline, weed hanging below it. A room sets as many as it wants,
    mirrored or not."""
    w, g = 84, 210
    ink = (30, 34, 38)
    outline = [(4, g), (2, 160), (9, 118), (6, 84), (15, 50), (14, 24), (25, 7), (40, 1.6), (58, 4), (70, 13), (73, 44), (80, 78), (76, 122), (82, 166), (80, g)]
    m = c.mask(lambda p: p.poly(outline))
    contour(c, m, ink, 0.9)
    c.paint(m, c.ramp([(0, (150, 152, 146)), (52, (112, 116, 114)), (76, (74, 82, 84)), (g, (40, 52, 58))]))
    # Facets: each plane turned to the light by its own amount.
    planes = (([(25, 7), (40, 1.6), (46, 30), (34, 56), (14, 24)], 0.26), ([(40, 1.6), (58, 4), (70, 13), (62, 38), (46, 30)], 0.05), ([(70, 13), (73, 44), (62, 38)], -0.28),
              ([(14, 24), (34, 56), (26, 96), (6, 84), (15, 50)], 0.12), ([(34, 56), (46, 30), (62, 38), (58, 84), (40, 104), (26, 96)], -0.04), ([(62, 38), (73, 44), (80, 78), (76, 122), (58, 84)], -0.34),
              ([(6, 84), (26, 96), (30, 150), (2, 160), (9, 118)], 0.10), ([(26, 96), (40, 104), (58, 84), (60, 146), (30, 150)], -0.12), ([(58, 84), (76, 122), (82, 166), (60, 146)], -0.36),
              ([(2, 160), (30, 150), (34, g), (4, g)], 0.04), ([(30, 150), (60, 146), (62, g), (34, g)], -0.16), ([(60, 146), (82, 166), (80, g), (62, g)], -0.36))
    for pts, turn in planes:
        c.tone(c.mask(lambda p, pts=pts: p.poly(pts)) * m, turn)
    for pts, _turn in planes:
        c.put(c.mask(lambda p, pts=pts: p.line([*pts, pts[0]], 0.7)) * m, ink, 0.35)
        c.put(c.mask(lambda p, pts=pts: p.line([(x + 0.8, y + 0.8) for x, y in pts[:3]], 0.6)) * m, (214, 218, 210), 0.35)
    c.tone(m * (c.noise("stack", 16, 34, 4) - 0.5), 0.4)
    # Gulls have whitened the crown.
    c.put(m * np.clip(1 - (c.y - 3) / 16, 0, 1) * (c.noise("guano", 12, 26, 3) > 0.52), (236, 236, 226), 0.7)
    rng = c.rand("barnacles")
    shells = [(rng.uniform(4, 78), rng.gauss(72, 8), rng.uniform(1.0, 2.1)) for _ in range(110)]
    c.put(c.mask(lambda p: [p.ellipse(x, y + 0.4, r + 0.4, r * 0.86 + 0.4) for x, y, r in shells]) * m, ink, 0.8)
    c.put(c.mask(lambda p: [p.ellipse(x, y, r, r * 0.86) for x, y, r in shells]) * m, (206, 200, 182))
    c.put(c.mask(lambda p: [p.ellipse(x, y, r * 0.4, r * 0.32) for x, y, r in shells]) * m, (72, 70, 66))
    # Bladderwrack hangs in clumps from the waterline down.
    for i in range(26):
        rx, ry = rng.uniform(4, 80), 78 + 84 * rng.random() ** 1.5
        colour = ((58, 82, 46), (78, 96, 50), (48, 70, 50), (96, 98, 50))[i % 4]
        blades = []
        for _ in range(7):
            n, lean, wide = rng.uniform(14, 34), rng.uniform(-8, 8), rng.uniform(1.0, 1.7)
            mid = (rx + lean * 0.7 + rng.uniform(-1.4, 1.4), ry + n * 0.5)
            blades.append(curve([(rx, ry), (rx, ry), (mid[0] + wide, mid[1]), (rx + lean, ry + n), (rx + lean, ry + n), (mid[0] - wide, mid[1])], n=5))
        c.put(c.mask(lambda p, blades=blades: [p.line([*b, b[0]], 1.0) for b in blades]) * m, (24, 34, 30), 0.8)
        for k, b in enumerate(blades):
            c.put(c.mask(lambda p, b=b: p.poly(b)) * m, scale(colour, 0.82 + 0.09 * (k % 4)))
        c.put(c.mask(lambda p, blades=blades: [p.ellipse(*b[len(b) // 3], 0.8, 0.9) for b in blades]) * m, (150, 150, 84), 0.8)


def false_light(c, k):
    """The wreckers' false light: a ship's lantern in a tarred crow's box,
    backed by a dented mirror, on a braced and laddered spar."""
    px, g = 300, DECK
    ink, spar = (28, 20, 18), (112, 78, 54)
    for d in (-1, 1):
        rod(c, [(px + d * 34, g), (px + d * 3, g - 122)], 5.0, scale(spar, 0.8), ink=ink, ink_width=0.8)
    rod(c, [(px - 22, g - 48), (px + 22, g - 48)], 3.4, scale(spar, 0.7), ink=ink)
    solid(c, c.mask(box(px - 4.5, g - 196, px + 4.5, g)), spar, ink=ink, light=0.2, shade=0.3, lip=0, foot=0, grain=0.24, grain_tag="spar", vertical=True)
    c.put(c.mask(box(px - 3.6, g - 196, px - 2.2, g)), (180, 134, 96), 0.7)
    for y in range(int(g - 176), int(g - 14), 18):
        rod(c, [(px - 12, y), (px + 12, y - 0.6)], 2.6, (146, 104, 70), ink=ink, ink_width=0.5)
        c.put(c.mask(lambda p, y=y: [p.line([(px - 4, y - 2.4 + u), (px + 4, y + 1.6 + u)], 0.9) for u in (0, 1.6)]), ROPE)
    for y in (g - 124, g - 60):
        c.put(c.mask(lambda p, y=y: [p.line([(px - 6.5, y + u), (px + 6.5, y + u + 1.8)], 2.0) for u in (0, 2.8, 5.6)]), ink)
        c.put(c.mask(lambda p, y=y: [p.line([(px - 6, y + u), (px + 6, y + u + 1.8)], 1.3) for u in (0, 2.8, 5.6)]), ROPE)
    # The platform, and the mirror behind the lamp, turned to the sea.
    solid(c, c.mask(box(px - 21, g - 201, px + 21, g - 195)), spar, ink=ink, light=0.3, shade=0.35, lip=0.9, foot=0.6, grain=0.2, grain_tag="platform")
    for d in (-1, 1):
        rod(c, [(px + d * 17, g - 195), (px + d * 4, g - 180)], 2.6, scale(spar, 0.86), ink=ink, ink_width=0.5)
    c.light(c.mask(lambda p: p.ellipse(px, g - 216, 40, 36), blur=14), LAMP, 0.5)
    mirror = smooth(c, [(px - 20, g - 240), (px - 13, g - 245), (px - 11, g - 218), (px - 13, g - 203), (px - 20, g - 206), (px - 23.6, g - 222)])
    contour(c, mirror, ink, 0.8)
    relief(c, mirror, bump(c, px - 12, g - 222, 13, 26, 4), ((58, 60, 70), (124, 130, 142), (188, 194, 202), (240, 232, 206), (255, 250, 232)))
    rod(c, [(px - 15, g - 201), (px - 15, g - 205)], 2.4, (96, 98, 106), ink=ink, ink_width=0.5)
    _cargo.lantern(c, px + 2, g - 238, 2.35, lit=0.8, hook=4)
    rod(c, curve([(px + 2, g - 242), (px + 10, g - 250), (px + 17, g - 244), (px + 17, g - 200)], closed=False), 2.0, (96, 98, 106), ink=ink, ink_width=0.5)


def wreck(c, k):
    rng = c.rand("wreck")
    # The stern section: hull planks, gunports, stern windows, aft castle.
    s0, s1, sd = STERN
    hull = c.mask(lambda p: p.poly([(s0, sd), (s1, sd - 10), (s1 + 20, AFT[2]), (s1, BED), (s0 + 40, BED), (s0 - 10, sd + 60)]))
    c.put(hull, HULL)
    c.put(hull * c.mask(lambda p: [p.rect(s0 - 10, y, s1 + 20, y + 1.2) for y in range(sd + 12, BED, 14)]), HULL_DARK)
    c.put(hull * c.mask(box(s0 - 10, sd + 30, s1 + 20, sd + 38)), HULL_BAND)
    c.put(c.mask(lambda p: [p.rect(x, sd + 50, x + 22, sd + 66) for x in range(s0 + 40, s1 - 60, 90)]), (30, 22, 18))
    planks(c, k, AFT[0], AFT[2], s1 + 20, sd, HULL, step=12, tag="aft")
    c.put(c.mask(lambda p: [p.rect(x, AFT[2] + 30, x + 18, AFT[2] + 56) for x in range(AFT[0] + 20, s1, 40)]), (220, 200, 120), 0.7)
    edge_line(c, AFT[0], AFT[1], AFT[2], PLANK, 5)
    c.put(c.mask(lambda p: (p.rect(AFT[0], AFT[2] - 26, AFT[1], AFT[2] - 23), [p.rect(x, AFT[2] - 26, x + 3, AFT[2]) for x in range(AFT[0] + 2, AFT[1], 20)])), TIMBER)
    edge_line(c, s0, AFT[0], sd, PLANK, 5)
    # The broken end of the stern, splintered, toward the gap.
    c.put(c.mask(lambda p: p.poly([(s1, sd - 10), (s1 + 8, sd + 20), (s1 - 6, sd + 50), (s1 + 10, sd + 90), (s1, BED)])), HULL_DARK)
    # The torn sail hangs under the top edge of the fallen mast.
    sail = c.mask(lambda p: p.poly([(s1 - 20, sd - 4), (s1 + 140, sd + 30), (s1 + 120, SEA + 10), (s1 + 40, SEA - 10), (s1, sd + 60)]))
    c.put(sail, SAIL, 0.9)
    c.put(sail * c.mask(lambda p: [p.line([(s1 + 10 + i * 20, sd + 10 + i * 4), (s1 + 20 + i * 18, SEA)], 0.8) for i in range(6)]), (180, 170, 150))
    # The bow section: hull, figurehead, bowsprit, the foremast's stump.
    b0, b1, bd = BOW
    bow = c.mask(lambda p: p.poly([(b0, bd + 10), (b1 - 40, bd), (b1 + 30, bd - 40), (b1 + 10, BED), (b0 + 20, BED), (b0 - 10, bd + 80)]))
    c.put(bow, HULL)
    c.put(bow * c.mask(lambda p: [p.rect(b0 - 10, y, b1 + 30, y + 1.2) for y in range(bd + 12, BED, 14)]), HULL_DARK)
    c.put(bow * c.mask(box(b0 - 10, bd + 30, b1 + 30, bd + 38)), HULL_BAND)
    edge_line(c, b0, b1, bd, PLANK, 5)
    _, (spar_left, spar_top), (spar_right, spar_bottom), _ = SPAR
    beam = c.mask(lambda p: p.poly([*SPAR, (1784, 686), (spar_right, 686),
                                  (spar_left, spar_top + 18), (1448, spar_top + 18)]))
    c.put(beam, PLANK)
    c.tone(beam * (c.noise("fallen_mast", 4, 1, 2) - 0.5), 0.2)
    c.put(c.mask(lambda p: p.line([(x, y + 8) for x, y in SPAR], 2)), PLANK_DARK)
    for x in (1502, 1526, 1706, 1730):
        y = spar_top + (x - spar_left) * (spar_bottom - spar_top) / (spar_right - spar_left)
        c.put(c.mask(lambda p: p.line([(x, y + 1), (x - 5, y + 14)], 2.8)), ROPE)
    c.put(c.mask(lambda p: p.line(SPAR, 1.8)) * beam, PLANK_LIGHT)
    c.put(c.mask(lambda p: p.line([(b1 + 10, bd - 30), (b1 + 120, bd - 130)], 8)), (112, 80, 52))
    lx, ly = b1 + 28, bd - 30
    lion = c.mask(lambda p: (p.ellipse(lx, ly, 16, 18), p.ellipse(lx + 10, ly + 2, 10, 8)))
    c.put(lion, (210, 170, 70))
    c.put(c.mask(lambda p: [p.line([(lx, ly), (lx + 22 * math.cos(a), ly + 22 * math.sin(a))], 3) for a in np.linspace(math.pi * 0.6, math.pi * 1.6, 9)]), (170, 120, 40))
    c.put(c.mask(lambda p: p.ellipse(lx + 8, ly - 3, 2)), (40, 30, 20))
    x0, x1, top = STUMP
    mx = (x0 + x1) / 2
    c.put(c.mask(box(mx - 9, top, mx + 9, bd)), (112, 80, 52))
    c.put(c.mask(lambda p: p.poly([(mx - 9, top), (mx - 2, top - 26), (mx + 4, top - 8), (mx + 9, top - 20), (mx + 9, top)])), (112, 80, 52))
    planks(c, k, x0, top, x1, top + 10, PLANK, step=5, vertical=True, tag="stump_top")
    edge_line(c, x0, x1, top, PLANK, 4)
    c.put(c.mask(lambda p: (p.line([(mx, top + 20), (b0 + 20, bd)], 1.2), p.line([(mx, top + 20), (b1 - 30, bd)], 1.2))), ROPE)
    # The rocks at the east end.
    rock(c, EAST_ROCKS[0], EAST_ROCKS[1], EAST_ROCKS[2], tag="east")


PIECES: Dict[str, Piece] = {
    "reef_sandbank": Piece((0, DECK - 8, 488, BED), sandbank),
    "reef_rock": Piece((0, 0, 84, 210), reef_rock),
    "reef_false_light": Piece((256, DECK - 256, 344, DECK), false_light),
    "reef_wreck": Piece((860, 280, 2560, BED + 32), wreck),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
