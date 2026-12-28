"""The cellars under customs (`pirate_customs_cellars`, PvN dimension): under
the Pirate Port's gate plaza, where the ring's freight is declared, the
freight that is not goes by, down the plaza's old well.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/pirate_port/make_specs.py` (`plaza`,
`cellars`): the plaza's floor (y 704) and its well (x 16..80, against
the plaza's west wall, off the low road); the cellars' floor (y 576), their
vault (to y 64), the shaft down from the well (x 16..80), the barrel rack
(walked on, y 480).

- `plaza_well`: the old well in the plaza: its stone curbs, posts and
  shingle roof, the winch and its rope, a bucket left on the curb, and the
  shaft going down dark (its ladder is the room's `Climbable`, which the
  engine draws).
- `cellars_vault`: a brick vault on pillars, lanterns; the shaft (its ladder
  the engine's) in its fall of daylight at the west end; the desk where the customs stamps
  are forged; a thing under a sheet, plainly cursed, that glows at the hem; a crate of
  straw, its undeclared birds gone; crates with customs tags left blank; the barrels,
  racked; the still; the arch to the sea, its bricks knocked through: the
  smugglers' tunnel east.

Animations: ``idle``, 1 frame. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from ._finish import curve, rod, smooth, solid
from .pirate_port_props import PAL, PLANK, PLANK_DARK, ROPE, SAIL, TAV_INK, TIMBER, tavern_plank

PLAZA_FLOOR, PLAZA_H = 704, 832
WELL = (16, 80)
W, FLOOR, CEIL = 1600, 576, 64
BARRELS = (920, 1140, 480)
BRICK = (132, 84, 64)
BRICK_DARK = (92, 58, 46)
MORTAR = (170, 150, 128)
STONE = (150, 140, 124)
STONE_DARK = (98, 92, 84)
SHINGLE = (120, 70, 50)
COPPER = (196, 112, 64)
IRON = (92, 94, 102)
CURSE = (120, 230, 140)
STAMP_RED = (190, 50, 44)
HAY = (206, 178, 100)
LAMP = (255, 206, 130)


def well(c, k):
    x0, x1 = WELL
    g = PLAZA_FLOOR
    # The shaft going down, dark, its stones.
    shaft = c.mask(box(x0, g, x1, PLAZA_H))
    c.put(shaft, STONE_DARK)
    c.put(shaft * c.mask(lambda p: [p.rect(x0, y, x1, y + 1.2) for y in range(g + 14, PLAZA_H, 14)]), scale(STONE_DARK, 0.7))
    c.tone(shaft * np.clip((c.y - g) / 120, 0, 1), -0.55)
    # The curbs either side of the hole, and their stones.
    # The west curb is in the wall.
    for a, b in ((x1, x1 + 24),):
        curb = c.mask(box(a, g - 26, b, g))
        c.put(curb, STONE)
        c.put(curb * c.mask(lambda p: (p.rect(a, g - 14, b, g - 13), p.rect((a + b) / 2, g - 26, (a + b) / 2 + 1, g - 14))), STONE_DARK)
        c.put(c.mask(box(a, g - 28, b, g - 24)), mix(STONE, (255, 255, 255), 0.3))
    # The posts, the roof, the winch and its rope.
    c.put(c.mask(lambda p: [p.rect(x, 620, x + 7, g - 26) for x in (x0, x1 + 11)]), TIMBER)
    roof = c.mask(lambda p: p.poly([(x0, 614), ((x0 + x1) / 2 + 8, 602), (x1 + 36, 626), (x1 + 30, 632), ((x0 + x1) / 2 + 8, 610), (x0, 622)]))
    c.put(roof, SHINGLE)
    c.put(roof * c.mask(lambda p: [p.line([(x, 600), (x - 4, 634)], 1) for x in range(x0 - 30, x1 + 36, 9)]), scale(SHINGLE, 0.7))
    c.put(c.mask(lambda p: p.rect(x0, 644, x1 + 18, 652)), PLANK_DARK)
    c.put(c.mask(lambda p: p.ellipse(x1 + 30, 648, 6)), TIMBER)
    c.put(c.mask(lambda p: p.line([(x1 + 30, 648), (x1 + 40, 636)], 2)), TIMBER)
    c.put(c.mask(lambda p: [p.ellipse(x, 648, 2, 5) for x in range(x0 + 10, x1 + 16, 5)]), ROPE)
    c.put(c.mask(lambda p: p.line([((x0 + x1) / 2 + 20, 652), ((x0 + x1) / 2 + 20, g + 30)], 1.6)), ROPE)
    # The bucket, left on the east curb.
    c.put(c.mask(lambda p: p.poly([(x1 + 2, g - 46), (x1 + 22, g - 46), (x1 + 19, g - 26), (x1 + 5, g - 26)])), PLANK)
    c.put(c.mask(lambda p: [p.rect(x1 + 2, y, x1 + 22, y + 2) for y in (g - 42, g - 32)]), (70, 70, 76))
    c.put(c.mask(box(x1, g - 60, x1 + 24, g - 46)) * c.mask(lambda p: p.ring(x1 + 12, g - 46, 9, 1.2)), (70, 70, 76))


def inked(c, m, colour, light=0.22, shade=0.3):
    """Fill `m` lit from above, in a dark contour."""
    solid(c, m, colour, ink=TAV_INK, ink_width=1.0, light=light, shade=shade, lip=0, foot=0)


def barrel(c, x, y, r):
    """A barrel end-on, at (x, y), radius r: its hoop, the boards of its head,
    and the tap."""
    inked(c, c.mask(lambda p: p.ellipse(x, y, r)), IRON)
    head = c.mask(lambda p: p.ellipse(x, y, r - 3))
    inked(c, head, PLANK)
    c.tone(head * (c.noise(("cask", x, y), 3, 20, 2) - .5), .4)
    c.put(head * c.mask(lambda p: [p.line([(x + d, y - r), (x + d, y + r)], .9) for d in (-11, -4, 4, 11)]), TAV_INK, .75)
    bar = c.mask(box(x - r + 4, y - 3, x + r - 4, y + 3)) * head
    inked(c, bar, PLANK_DARK)
    inked(c, c.mask(lambda p: p.ellipse(x, y + 10, 2.6)), COPPER)


def crate(c, left, top, right, bottom, tag=True):
    """A crate: boards, a frame round them, a cross-brace, and a blank tag."""
    m = c.mask(box(left + 1, top + 1, right - 1, bottom - .6))
    inked(c, m, PLANK)
    c.put(m * c.mask(lambda p: [p.line([(left, y), (right, y)], .9) for y in np.arange(top + 14, bottom - 6, 11)]), TAV_INK, .6)
    c.tone(m * (c.noise(("crate", left, top), 22, 2.4, 3) - .5), .4)
    brace = c.mask(lambda p: p.line([(left + 5, bottom - 5), (right - 5, top + 5)], 7))
    inked(c, brace, PLANK_DARK)
    for x in (left + 1, right - 8):
        tavern_plank(c, x, top + 1, x + 7, bottom - .8, PLANK_DARK)
    for y in (top + 1, bottom - 8.6):
        tavern_plank(c, left + 1, y, right - 1, y + 7.6, PLANK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.1) for x in (left + 4.5, right - 4.5) for y in (top + 4.8, bottom - 4.8)]), TAV_INK)
    if tag:
        x = (left + right) / 2
        c.put(c.mask(lambda p: p.line([(x, top + 7), (x, top + 22)], 1.2)), ROPE)
        inked(c, c.mask(lambda p: p.poly([(x - 9, top + 25), (x - 4, top + 20), (x + 4, top + 20), (x + 9, top + 25), (x + 9, top + 40), (x - 9, top + 40)])), SAIL, shade=.12)


def cargo_route(c):
    """Draw crate tops and inspection decks at their landing heights."""
    for left, right, top, bottom in ((704, 784, 512, FLOOR), (784, 864, 512, FLOOR), (736, 832, 448, 512)):
        crate(c, left, top, right, bottom)

    for left, right, top in ((1168, 1296, 432), (1344, 1504, 480)):
        # The second deck goes over the mouth of the tunnel: its east knee is
        # on the jamb of the arch.
        for x, side in ((left + 10, 1), (min(right - 10, 1438), 1 if right > 1438 else -1)):
            rod(c, curve([(x + side * 3, top + 58), (x + side * 11, top + 34), (x + side * 30, top + 13)], closed=False), 4.4, PLANK_DARK, ink=TAV_INK, ink_width=1.0)
            low = FLOOR - .6 if left == 1168 else top + 63
            tavern_plank(c, min(x, x + side * 6), top + 12, max(x, x + side * 6), low, TIMBER)
        tavern_plank(c, left + 1, top + .8, right - 1, top + 13, PLANK, joint=26)
        c.put(c.mask(box(left + 1.6, top + 1.4, right - 1.6, top + 3.6)), mix(PLANK, SAIL, 0.4))

    tavern_plank(c, 346, 376, 674, 407, TIMBER)
    c.put(c.mask(box(350, 376, 670, 379)), PLANK)


def still_fire(pen, t):
    """The fire under the still's pot."""
    TL.fire(pen, t, [(x, FLOOR - 31, high, 9, phase) for x, high, phase in ((1230, 17, .2), (1245, 13, 3.1), (1260, 12, 1.6), (1275, 13, 5.0), (1290, 18, 2.3))], ink=1.5)


def vault(c, k):
    rng = c.rand("cellars")
    wall = c.mask(box(16, CEIL, W - 16, FLOOR))
    c.put(wall, BRICK)
    # Brick courses, staggered.
    c.put(wall * c.mask(lambda p: [p.rect(16, y, W - 16, y + 1.4) for y in range(CEIL, FLOOR, 12)]), MORTAR, 0.8)
    c.put(wall * c.mask(lambda p: [p.rect(x + (12 if (y // 12) % 2 else 0), y, x + 1.4 + (12 if (y // 12) % 2 else 0), y + 12)
                                   for y in range(CEIL, FLOOR, 12) for x in range(16, W, 24)]), MORTAR, 0.7)
    c.tone(wall * (c.noise("cellars_bricks", 40, 12, 2) - 0.5), 0.22)
    c.put(wall * (c.noise("cellars_damp", 12, 4, 3) > 0.7), BRICK_DARK, 0.3)
    # The vault's stone over the arches.
    ceiling = c.mask(box(16, 16, W - 16, CEIL))
    c.put(ceiling, STONE_DARK)
    c.put(ceiling * c.mask(lambda p: [p.rect(x, 16, x + 1.2, CEIL) for x in range(16, W, 40)]), scale(STONE_DARK, 0.75))
    # The vault: arches on pillars, the bays darker under them.
    for px in range(16, W, 320):
        if px + 320 < W:
            cx, spring = px + 14 + 160, CEIL + 163
            upper = c.mask(box(px, CEIL, px + 330, spring))
            c.put(upper * c.mask(lambda p: p.ring(cx, spring, 161, 18)), TAV_INK)
            c.put(upper * c.mask(lambda p: p.ring(cx, spring, 160, 16)), STONE)
            ring = upper * c.mask(lambda p: p.ring(cx, spring, 160, 16))
            c.put(ring * c.mask(lambda p: [p.line([(cx, spring), (cx + 200 * np.cos(t), spring - 200 * np.sin(t))], 1.1)
                                           for t in np.linspace(0, np.pi, 18)[1:-1]]), STONE_DARK)
        pillar = c.mask(box(px, CEIL + (0 if px == 16 else 100), px + 28, FLOOR - 24))
        inked(c, pillar, STONE, light=.1, shade=.15)
        c.put(pillar * c.mask(lambda p: [p.rect(px, y, px + 28, y + 1.3) for y in range(CEIL + 163, FLOOR - 24, 29)]), STONE_DARK)
        inked(c, c.mask(box(px - (0 if px == 16 else 4), CEIL + 155, px + 32, CEIL + 163)), mix(STONE, SAIL, .2))
        inked(c, c.mask(box(px - (0 if px == 16 else 5), FLOOR - 24, px + 33, FLOOR - .6)), STONE_DARK)
    c.tone(wall * np.clip((CEIL + 140 - c.y) / 90, 0, 1), -0.35)
    # Lanterns on the pillars.
    for px in (350, 670, 990, 1310):
        c.put(c.mask(lambda p: (p.rect(px - 6, 250, px + 6, 268), p.rect(px - 2, 240, px + 2, 250))), (40, 40, 44))
        c.put(c.mask(lambda p: p.rect(px - 4, 252, px + 4, 266)), LAMP)
        c.light(c.mask(lambda p: p.ellipse(px, 262, 90, 70), blur=18), LAMP, 0.22)

    # The still, at the east end: a copper pot on its coals, the coil, a jug.
    # The flames move: `cellars_still_fire`.
    for x, foot in ((1222, 1214), (1298, 1306)):
        rod(c, [(x, FLOOR - 70), (foot, FLOOR - 31)], 4.4, IRON, ink=TAV_INK, ink_width=1.0)
    inked(c, c.mask(lambda p: p.rect(1200, FLOOR - 30, 1320, FLOOR)), STONE_DARK)
    c.put(c.mask(lambda p: (p.line([(1201, FLOOR - 15), (1319, FLOOR - 15)], 1), [p.line([(x, FLOOR - 30 + 15 * k), (x, FLOOR - 15 + 15 * k)], 1) for k in (0, 1) for x in range(1220 + 12 * k, 1318, 24)])), TAV_INK, .6)
    c.put(c.mask(lambda p: [p.ellipse(x, FLOOR - 31, 7, 2.6) for x in range(1222, 1304, 13)]), (196, 78, 34))
    c.put(c.mask(lambda p: [p.ellipse(x, FLOOR - 32, 4, 1.4) for x in range(1222, 1304, 13)]), (255, 168, 72))
    inked(c, c.mask(lambda p: p.ellipse(1260, FLOOR - 84, 52, 48)), COPPER, shade=.45)
    c.put(c.mask(lambda p: p.ellipse(1260, FLOOR - 84, 52, 48)) * c.mask(box(1200, FLOOR - 88, 1320, FLOOR - 82)), scale(COPPER, .6))
    c.put(c.mask(lambda p: [p.ellipse(x, FLOOR - 85, 1.3) for x in range(1212, 1312, 12)]), mix(COPPER, SAIL, .6))
    c.put(c.mask(lambda p: p.ellipse(1244, FLOOR - 102, 18, 14)), mix(COPPER, (255, 255, 255), 0.35))
    inked(c, c.mask(lambda p: p.poly([(1246, FLOOR - 129), (1274, FLOOR - 129), (1266, FLOOR - 166), (1254, FLOOR - 166)])), COPPER)
    rod(c, curve([(1260, FLOOR - 165), (1284, FLOOR - 184), (1330, FLOOR - 172), (1372, FLOOR - 146)], closed=False), 5, COPPER, ink=TAV_INK, ink_width=1.0)
    for j in range(5):
        y = FLOOR - 138 + j * 17
        rod(c, curve([(1372, y - 8), (1388, y - 3), (1372, y + 4), (1356, y + 1), (1372, y + 9)], closed=False), 3.6, COPPER, ink=TAV_INK, ink_width=0.9)
    # The tub that the coil goes down into.
    tub = c.mask(lambda p: p.poly([(1352, FLOOR - 62), (1392, FLOOR - 62), (1388, FLOOR - .6), (1356, FLOOR - .6)]))
    inked(c, tub, PLANK)
    c.put(tub * c.mask(lambda p: [p.line([(x, FLOOR - 62), (x, FLOOR)], .9) for x in (1361, 1372, 1383)]), TAV_INK, .7)
    c.put(tub * c.mask(lambda p: [p.rect(1350, y, 1394, y + 4) for y in (FLOOR - 52, FLOOR - 14)]), IRON)
    inked(c, c.mask(lambda p: (p.ellipse(1416, FLOOR - 18.6, 14, 18), p.rect(1410, FLOOR - 44, 1422, FLOOR - 30))), (150, 120, 80))

    # The barrels, racked (their top walked on), and the rack.
    x0, x1, top = BARRELS
    for x in (x0, x1 - 8):
        tavern_plank(c, x, top + 8, x + 8, FLOOR - .6, TIMBER)
    tavern_plank(c, x0 + 6, FLOOR - 47, x1 - 6, FLOOR - 42, PLANK_DARK)
    tavern_plank(c, x0, top + .8, x1, top + 9, PLANK, joint=44)
    c.put(c.mask(box(x0 + .6, top + 1.2, x1 - .6, top + 3)), mix(PLANK, SAIL, 0.4))
    for row, y in enumerate((FLOOR - 22, FLOOR - 66)):
        for x in np.arange(x0 + 32 + row * 0, x1 - 20, 46):
            barrel(c, x, y, 21)

    # An empty livestock crate: slats and straw. A chicken is a character;
    # the room can put one here.
    hx0, hx1, hy = 520, 650, FLOOR - 70
    inked(c, c.mask(box(hx0 + 2, hy + 2, hx1 - 2, FLOOR - .6)), scale(TIMBER, .7))
    c.put(c.mask(lambda p: [p.ellipse(x, FLOOR - 12, 11, 5) for x in range(hx0 + 12, hx1 - 6, 14)]), HAY)
    c.put(c.mask(lambda p: [p.line([(x, FLOOR - 13), (x + (7 if x % 4 else -6), FLOOR - 22)], 1.4) for x in range(hx0 + 13, hx1 - 8, 9)]), HAY)
    c.put(c.mask(lambda p: [p.line([(x, FLOOR - 9), (x + 9, FLOOR - 15)], .9) for x in range(hx0 + 10, hx1 - 14, 8)]), scale(HAY, .65))
    for x in range(hx0 + 22, hx1 - 14, 18):
        tavern_plank(c, x, hy + 4, x + 6, FLOOR - 6, PLANK)
    for y in (hy + .8, hy + 32, FLOOR - 9.6):
        tavern_plank(c, hx0, y, hx1, y + 8, PLANK)
    for x in (hx0, hx1 - 8):
        tavern_plank(c, x, hy, x + 8, FLOOR - .6, PLANK_DARK)

    # What stands under the sheet, on its block of stone. It glows at the hem.
    ix = 420
    inked(c, c.mask(lambda p: p.rect(ix - 38, FLOOR - 40, ix + 38, FLOOR - .6)), STONE)
    c.put(c.mask(lambda p: (p.line([(ix - 37, FLOOR - 20), (ix + 37, FLOOR - 20)], 1.1), p.line([(ix - 8, FLOOR - 40), (ix - 8, FLOOR - 20)], 1.1), p.line([(ix + 14, FLOOR - 20), (ix + 14, FLOOR)], 1.1))), STONE_DARK)
    c.put(c.mask(lambda p: p.ellipse(ix, FLOOR - 42, 32, 4)), CURSE)
    sheet = smooth(c, [(ix - 12, FLOOR - 126), (ix + 9, FLOOR - 127), (ix + 21, FLOOR - 108), (ix + 24, FLOOR - 82), (ix + 33, FLOOR - 58), (ix + 35, FLOOR - 43),
                       (ix + 24, FLOOR - 49), (ix + 15, FLOOR - 42), (ix + 3, FLOOR - 48), (ix - 9, FLOOR - 42), (ix - 20, FLOOR - 49), (ix - 34, FLOOR - 42),
                       (ix - 33, FLOOR - 58), (ix - 25, FLOOR - 82), (ix - 24, FLOOR - 108)])
    inked(c, sheet, SAIL, light=.1, shade=.3)
    for line in ([(-8, -118), (-16, -90), (-22, -52)], [(6, -120), (3, -88), (-8, -50)], [(14, -108), (15, -80), (15, -50)], [(20, -84), (26, -66), (28, -52)]):
        c.put(sheet * c.mask(lambda p: p.line(curve([(ix + u, FLOOR + v) for u, v in line], closed=False), 1.5)), scale(SAIL, .66))
    rod(c, curve([(ix - 26, FLOOR - 84), (ix, FLOOR - 78), (ix + 25, FLOOR - 84)], closed=False), 2.6, ROPE, ink=TAV_INK, ink_width=.8)
    c.light(c.mask(lambda p: p.ellipse(ix, FLOOR - 46, 62, 34), blur=14), CURSE, 0.34)

    # The forger's desk: the lamp, the stamps, the ledger, a stamped sheet.
    dx0, dx1 = 150, 300
    for x in (dx0 + 5, dx1 - 13):
        tavern_plank(c, x, FLOOR - 41, x + 8, FLOOR - .6, PLANK_DARK)
    tavern_plank(c, dx0 + 12, FLOOR - 14, dx1 - 12, FLOOR - 9, PLANK_DARK)
    tavern_plank(c, dx0 + 8, FLOOR - 42, dx1 - 8, FLOOR - 28, PLANK_DARK)
    c.put(c.mask(lambda p: (p.line([(dx0 + 75, FLOOR - 42), (dx0 + 75, FLOOR - 28)], 1), p.ellipse(dx0 + 42, FLOOR - 35, 2.2), p.ellipse(dx0 + 108, FLOOR - 35, 2.2))), COPPER)
    tavern_plank(c, dx0, FLOOR - 47.4, dx1, FLOOR - 40, PLANK)
    inked(c, c.mask(lambda p: (p.rect(dx0 + 14, FLOOR - 68, dx0 + 20, FLOOR - 48), p.poly([(dx0 + 4, FLOOR - 68), (dx0 + 30, FLOOR - 68), (dx0 + 22, FLOOR - 80), (dx0 + 12, FLOOR - 80)]))), (60, 90, 70))
    c.light(c.mask(lambda p: p.ellipse(dx0 + 18, FLOOR - 50, 50, 20), blur=10), LAMP, 0.3)
    for j, sx in enumerate((dx0 + 46, dx0 + 62, dx0 + 78)):
        inked(c, c.mask(lambda p: (p.rect(sx - 4, FLOOR - 58, sx + 4, FLOOR - 48), p.ellipse(sx, FLOOR - 62, 4))), PLANK_DARK)
    inked(c, c.mask(lambda p: p.rect(dx0 + 92, FLOOR - 54, dx0 + 130, FLOOR - 48)), (130, 40, 36))
    c.put(c.mask(lambda p: p.poly([(dx0 + 96, FLOOR - 48), (dx0 + 132, FLOOR - 48), (dx0 + 128, FLOOR - 44), (dx0 + 92, FLOOR - 44)])), SAIL)
    c.put(c.mask(lambda p: p.ring(dx0 + 112, FLOOR - 58, 6, 1.4)), STAMP_RED)
    for sy in (FLOOR - 140, FLOOR - 120):
        inked(c, c.mask(lambda p: p.rect(dx0 + 20, sy, dx0 + 120, sy + 14)), SAIL, light=.05, shade=.12)
        c.put(c.mask(lambda p: [p.ring(dx0 + 40 + i * 30, sy + 7, 5, 1.2) for i in range(3)]), STAMP_RED)
        c.put(c.mask(lambda p: [p.rect(x, sy - 4, x + 3, sy) for x in (dx0 + 24, dx0 + 114)]), (70, 70, 76))

    # The shaft from the well: its gap in the vault, daylight down it.
    s0, s1 = WELL
    c.put(c.mask(box(s0, 16, s1, CEIL)), STONE_DARK)
    c.light(c.mask(lambda p: p.poly([(s0, 16), (s1, 16), (s1 + 30, FLOOR), (s0 - 30, FLOOR)]), blur=10), (250, 244, 220), 0.22)

    # The arch to the sea, its bricks knocked through: the smugglers' tunnel
    # beyond, dark, going east; the bricks on the floor, the grate leant by.
    ax = 1500
    c.put(c.mask(lambda p: (p.ellipse(ax, FLOOR - 120, 60), p.rect(ax - 60, FLOOR - 120, ax + 60, FLOOR))), STONE)
    inner = c.mask(lambda p: (p.ellipse(ax, FLOOR - 120, 50), p.rect(ax - 50, FLOOR - 120, ax + 50, FLOOR)))
    c.put(inner, (34, 24, 22))
    c.tone(inner * np.clip((c.x - (ax - 50)) / 100, 0, 1), -0.4)
    # What is left of the bricking at its edges.
    c.put(inner * c.mask(lambda p: [p.rect(ax - 50, y, ax - 50 + 8 + (y * 7) % 22, y + 9) for y in range(FLOOR - 170, FLOOR, 10)]), BRICK_DARK)
    for i in range(8):
        if i % 3 == 1:
            inked(c, c.mask(box(ax - 66 + i * 17, FLOOR - 14.4, ax - 52 + i * 17, FLOOR - 8)), BRICK)
        inked(c, c.mask(box(ax - 72 + i * 17, FLOOR - 7.4, ax - 57 + i * 17, FLOOR - .6)), BRICK)
    for i in (0, 9, 18, 27):
        rod(c, [(ax + 62 + i, FLOOR - 1.4), (ax + 50 + i, FLOOR - 60)], 2.4, IRON, ink=TAV_INK, ink_width=.7)
    for v, u in ((FLOOR - 58, 49), (FLOOR - 12, 58)):
        rod(c, [(ax + u, v), (ax + u + 30, v)], 2.8, IRON, ink=TAV_INK, ink_width=.7)
    cargo_route(c)


PIECES: Dict[str, Piece] = {
    "plaza_well": Piece((WELL[0], 596, WELL[1] + 48, PLAZA_H), well),
    "cellars_vault": Piece((16, 16, W - 16, FLOOR), vault),
    "cellars_still_fire": TL.body((1216, 520, 1304, 548), TL.loop(still_fire, TL.FIRE[0]), px=4, frames=12, frame_ms=80),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
