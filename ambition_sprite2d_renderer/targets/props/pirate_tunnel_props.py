"""The smugglers' tunnel under the Pirate Port's waterfront (PvN dimension):
east from the cellars under customs, through the arch they knocked through,
to the drain in the waterfront's street; behind a plank wall at its east
end, the hoard.

Drawn in room coordinates (`_district_props`) on the numbers of
`ambition_content/generators/pirate_port/make_specs.py` (`waterfront`,
`tunnel`, `hoard`): the waterfront's street (y 768, the room's foot 896) and
its drain (x 1696..1760); the tunnel's floor (y 576), vault (to y 64), the
drain's shaft (x 1696..1760; its ladder the engine's); the hoard's floor and
vault the tunnel's.

- `port_drain_shaft`: the drain's hole in the street: its stone kerb, the
  shaft going down dark (seen once its grate is open).
- `port_drain_grate`: the iron grate over the drain (the look of the lock
  wall the tunnel's lever opens).
- `tunnel_west`: a brick tunnel, its rails; a handcart of undeclared goods
  (a crate of parrots, a rolled carpet, a harp); lanterns on hooks; the
  chute from the Drowned Compass's cellar.
- `tunnel_east`: the drain's shaft up in its fall of street light, the
  lever by it; the smugglers' chalk tally of runs (and of near things);
  the plank wall at the end, a draught and a light through its gaps.
- `tunnel_freight_cut` has the flooded channel, loading docks, and cable.
- `pirate_tunnel_freight_carrier` moves along the cable.
- `hoard_room`: the hoard behind the planks: coin heaped, a figurehead, a
  painting of somebody's grandmother, candlesticks, a crown on a skull;
  the last smuggler, sat against the chest, who kept it.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from ._cargo import crate
from ._district_props import INK, Piece, targets
from ._finish import ornate_frame
from ._town_kit import box, mix, scale
from .pirate_cellars_props import BRICK, BRICK_DARK, COPPER, LAMP, MORTAR, STONE, STONE_DARK
from .pirate_port_props import PAL, PLANK, PLANK_DARK, ROPE, SAIL, TIMBER

STREET, WATERFRONT_H = 768, 896
DRAIN = (1696, 1760)
W, FLOOR, CEIL = 2048, 576, 64
HOARD_W = 512
IRON = (64, 64, 70)
IRON_LIGHT = (120, 120, 128)
RAIL = (90, 84, 80)
GOLD = (232, 190, 70)
GOLD_DARK = (176, 132, 40)
BONE = (226, 216, 190)
CHALK = (236, 232, 220)
DAYLIGHT = (250, 244, 220)
CUT = (688, 1344)
BED = 704
DOCK_TOP = 544
LOADING_DOCKS = ((624, 752), (1280, 1440))


def bricks(c, x0, x1, top, g, seed):
    wall = c.mask(box(x0, top, x1, g))
    c.put(wall, BRICK)
    c.put(wall * c.mask(lambda p: [p.rect(x0, y, x1, y + 1.4) for y in range(top, g, 12)]), MORTAR, 0.8)
    c.put(wall * c.mask(lambda p: [p.rect(x + (12 if (y // 12) % 2 else 0), y, x + 1.4 + (12 if (y // 12) % 2 else 0), y + 12)
                                   for y in range(top, g, 12) for x in range(x0, x1, 24)]), MORTAR, 0.7)
    c.tone(wall * (c.noise(seed, 40, 12, 2) - 0.5), 0.22)
    c.put(wall * (c.noise(seed + "_damp", 12, 4, 3) > 0.7), BRICK_DARK, 0.3)
    c.tone(wall * np.clip((CEIL + 160 - c.y) / 120, 0, 1), -0.45)
    vault = c.mask(box(x0, 16, x1, top))
    c.put(vault, STONE_DARK)
    c.put(vault * c.mask(lambda p: [p.rect(x, 16, x + 1.2, top) for x in range(x0, x1, 40)]), scale(STONE_DARK, 0.75))
    return wall


def ribs(c, x0, x1):
    """Stone ribs of the vault on their piers, every 400."""
    for px in range(int(x0) + 280, int(x1) - 60, 400):
        c.put(c.mask(box(px, CEIL, px + 26, FLOOR)), STONE)
        c.put(c.mask(box(px - 4, FLOOR - 20, px + 30, FLOOR)), STONE_DARK)
        c.put(c.mask(box(px - 4, CEIL, px + 30, CEIL + 14)), STONE_DARK)


def lantern(c, x, y):
    c.put(c.mask(lambda p: (p.rect(x - 6, y, x + 6, y + 18), p.rect(x - 1, y - 14, x + 1, y))), (40, 40, 44))
    c.put(c.mask(lambda p: p.rect(x - 4, y + 2, x + 4, y + 16)), LAMP)
    c.light(c.mask(lambda p: p.ellipse(x, y + 10, 90, 70), blur=18), LAMP, 0.22)


def rails(c, x0, x1):
    c.put(c.mask(lambda p: [p.rect(x, FLOOR - 4, x + 10, FLOOR) for x in range(int(x0), int(x1), 28)]), PLANK_DARK)
    c.put(c.mask(lambda p: p.rect(x0, FLOOR - 6, x1, FLOOR - 4)), RAIL)


def drain_shaft(c, k):
    x0, x1 = DRAIN
    shaft = c.mask(box(x0, STREET, x1, WATERFRONT_H))
    c.put(shaft, STONE_DARK)
    c.put(shaft * c.mask(lambda p: [p.rect(x0, y, x1, y + 1.2) for y in range(STREET + 14, WATERFRONT_H, 14)]), scale(STONE_DARK, 0.7))
    c.tone(shaft * np.clip((c.y - STREET) / 100, 0, 1), -0.6)
    c.put(c.mask(lambda p: [p.rect(x, STREET - 6, x + 14, STREET) for x in (x0 - 14, x1)]), STONE)
    c.put(c.mask(lambda p: [p.rect(x, STREET - 6, x + 14, STREET - 4) for x in (x0 - 14, x1)]), mix(STONE, (255, 255, 255), 0.3))


def drain_grate(c, k):
    x0, x1 = DRAIN
    c.put(c.mask(box(x0, STREET, x1, STREET + 10)), IRON)
    c.put(c.mask(lambda p: [p.rect(x, STREET + 1, x + 4, STREET + 9) for x in range(x0 + 6, x1 - 4, 10)]), (20, 20, 24))
    c.put(c.mask(box(x0, STREET, x1, STREET + 2)), IRON_LIGHT)
    # The street's stone under it, so the closed drain reads as street.
    c.put(c.mask(box(x0, STREET + 10, x1, WATERFRONT_H)), STONE_DARK)
    c.put(c.mask(lambda p: [p.rect(x0, y, x1, y + 1.2) for y in range(STREET + 24, WATERFRONT_H, 16)]), scale(STONE_DARK, 0.7))


def handcart(c, x):
    """The handcart of undeclared goods on the rails: a crate for parrots with
    straw in it (the parrots are characters), a rolled carpet and a harp."""
    ink, bed = (38, 26, 22), FLOOR - 40
    c.put(c.mask(lambda p: p.line([(x + 172, bed + 6), (x + 232, bed - 34)], 7)), ink)
    c.put(c.mask(lambda p: p.line([(x + 172, bed + 6), (x + 231, bed - 33)], 4.4)), PLANK)
    c.put(c.mask(lambda p: p.line([(x + 226, bed - 38), (x + 238, bed - 28)], 5)), ink)
    # The harp behind the carpet: a post, a neck in a curve, a sound box.
    post, foot, tip = (x + 116, FLOOR - 172), (x + 128, bed - 4), (x + 176, FLOOR - 150)
    bend = [post, (x + 130, FLOOR - 184), (x + 148, FLOOR - 176), (x + 160, FLOOR - 158), tip]
    for wide, colour in ((9, ink), (6, GOLD_DARK), (2.4, GOLD)):
        c.put(c.mask(lambda p: (p.line([post, foot], wide), p.line(bend, wide), p.line([tip, foot], wide + 2.4))), colour)
    c.put(c.mask(lambda p: [p.line([(post[0] + 8 + i * 7, FLOOR - 172 + i * 2.6), (post[0] + 14 + i * 4.8, bed - 12 - i * 11)], 0.9) for i in range(7)]), CHALK)
    c.put(c.mask(lambda p: p.ellipse(post[0], post[1] - 3, 6)), ink)
    c.put(c.mask(lambda p: p.ellipse(post[0], post[1] - 3, 4.2)), GOLD)
    # The crate with an open front.
    crate(c, x + 6, FLOOR - 118, x + 78, bed, PLANK, tag="parrots")
    c.put(c.mask(box(x + 18, FLOOR - 107, x + 66, bed - 11)), ink)
    straws = [(x + 21 + i * 3.6, bed - 11, (i % 3 - 1) * 4, 7 + i % 4 * 3) for i in range(13)]
    c.put(c.mask(lambda p: [p.line([(a, y), (a + lean, y - high)], 1.8) for a, y, lean, high in straws]), (206, 174, 100))
    c.put(c.mask(lambda p: [p.rect(a, FLOOR - 107, a + 2.4, bed - 11) for a in (x + 30, x + 42, x + 54)]), scale(PLANK, 1.1))
    # The carpet, rolled: its pile, two cords and the spiral of its end.
    a0, a1, y0, y1 = x + 82, x + 170, bed - 26, bed
    c.put(c.mask(lambda p: (p.rect(a0, y0, a1, y1), p.ellipse(a1, (y0 + y1) / 2, 9, 13), p.ellipse(a0, (y0 + y1) / 2, 6, 13))), ink)
    c.put(c.mask(lambda p: (p.rect(a0, y0 + 1.6, a1, y1 - 1.6), p.ellipse(a0, (y0 + y1) / 2, 4.4, 11.4))), (150, 50, 60))
    c.put(c.mask(lambda p: [p.rect(a0 - 2, y, a1, y + 2) for y in (y0 + 6, y1 - 9)]), (206, 156, 92))
    c.put(c.mask(box(a0, y1 - 7, a1, y1 - 1.6)), (112, 34, 46), 0.7)
    c.put(c.mask(lambda p: p.ellipse(a1, (y0 + y1) / 2, 7.4, 11.4)), (206, 156, 92))
    c.put(c.mask(lambda p: (p.ring(a1, (y0 + y1) / 2, 5.6, 1.4), p.ellipse(a1, (y0 + y1) / 2, 1.8, 2.4))), (150, 50, 60))
    c.put(c.mask(lambda p: [p.rect(q, y0 - 1, q + 4, y1) for q in (a0 + 16, a1 - 24)]), ROPE)
    # The bed: two boards in an iron band, over spoked wheels.
    c.put(c.mask(box(x - 2, bed - 1, x + 182, bed + 20)), ink)
    for i, y in enumerate((bed + 1, bed + 10)):
        c.put(c.mask(box(x, y, x + 180, y + 8)), scale(PLANK, 1.05 - i * 0.12))
        c.put(c.mask(box(x, y, x + 180, y + 1.4)), mix(PLANK, SAIL, 0.4))
    c.put(c.mask(lambda p: [p.rect(q, bed, q + 6, bed + 19) for q in (x + 8, x + 87, x + 166)]), IRON)
    for wx in (x + 36, x + 144):
        wy, r = FLOOR - 21, 15
        c.put(c.mask(lambda p: p.ellipse(wx, wy, r + 1.4)), ink)
        c.put(c.mask(lambda p: p.ring(wx, wy, r - 1.6, 3.4)), IRON_LIGHT)
        c.put(c.mask(lambda p: [p.line([(wx - (r - 3) * np.cos(q), wy - (r - 3) * np.sin(q)), (wx + (r - 3) * np.cos(q), wy + (r - 3) * np.sin(q))], 2.2) for q in np.arange(0, np.pi, np.pi / 4)]), PLANK)
        c.put(c.mask(lambda p: p.ellipse(wx, wy, 3.6)), IRON_LIGHT)


def west(c, k):
    bricks(c, 16, 1024, CEIL, FLOOR, "tunnel_w")
    rails(c, 16, CUT[0])
    ribs(c, 16, 1024)
    for x in (200, 620, 980):
        lantern(c, x, 200)
    handcart(c, 420)
    # The chute from the Drowned Compass's cellar, a barrel stuck in it.
    cx = 760
    c.put(c.mask(lambda p: p.poly([(cx, 16), (cx + 80, 16), (cx + 120, 300), (cx + 40, 300)])), PLANK_DARK)
    c.put(c.mask(lambda p: [p.line([(cx + 4 + i * 0.0, 16), (cx + 44, 300)], 1.2) for i in range(1)]), PLANK)
    c.put(c.mask(box(cx + 20, 60, cx + 120, 82)), SAIL)
    c.put(c.mask(lambda p: [p.rect(x, 68, x + 6, 74) for x in range(cx + 28, cx + 112, 10)]), (40, 30, 30))


def east(c, k):
    bricks(c, 1024, W - 16, CEIL, FLOOR, "tunnel_e")
    rails(c, CUT[1], 1600)
    ribs(c, 1024, 1700)
    lantern(c, 1300, 200)
    # The drain's shaft, in its fall of street light.
    s0, s1 = DRAIN
    c.put(c.mask(box(s0, 16, s1, CEIL)), STONE_DARK)
    c.light(c.mask(lambda p: p.poly([(s0, 16), (s1, 16), (s1 + 30, FLOOR), (s0 - 30, FLOOR)]), blur=10), DAYLIGHT, 0.2)
    # The chalk tally of runs (and of near things).
    tx = 1120
    c.put(c.mask(lambda p: [p.rect(tx + i * 10 + (i // 5) * 8, 300, tx + i * 10 + (i // 5) * 8 + 2, 340) for i in range(23)]), CHALK)
    c.put(c.mask(lambda p: [p.line([(tx - 2 + g * 58, 336), (tx + 46 + g * 58, 302)], 1.6) for g in range(4)]), CHALK)
    c.put(c.mask(lambda p: [p.ring(tx + 20 + i * 40, 370, 8, 1.6) for i in range(3)]), CHALK)
    c.put(c.mask(lambda p: [p.line([(tx + 12 + i * 40, 362), (tx + 28 + i * 40, 378)], 1.6) for i in range(3)]), CHALK)
    # Coils of rope by the shaft.
    c.put(c.mask(lambda p: [p.ring(1500, FLOOR - 14 - j * 6, 26 - j * 2, 3) for j in range(4)]), ROPE)
    # The plank wall at the end: boards, gaps, a draught and a light through.
    px0 = W - 140
    planks = c.mask(box(px0, CEIL, W - 16, FLOOR))
    c.put(planks, PLANK_DARK)
    c.put(c.mask(lambda p: [p.rect(px0, y, W - 16, y + 30) for y in range(CEIL + 4, FLOOR, 36)]), PLANK)
    c.put(c.mask(lambda p: [p.rect(px0, y + 30, W - 16, y + 36) for y in range(CEIL + 4, FLOOR, 36)]), (24, 18, 16))
    c.light(c.mask(lambda p: [p.rect(px0 + 10, y + 31, W - 26, y + 34) for y in range(CEIL + 4, FLOOR, 72)]), GOLD, 0.6)
    c.put(c.mask(lambda p: [p.line([(px0 - 6, y), (px0 - 40, y - 6)], 1) for y in (300, 380, 460)]), (200, 200, 200), 0.35)


def freight_cut(c, k):
    """Draw the flooded brick cut and both loading docks."""
    left, right = CUT
    wet = c.mask(box(left, FLOOR, right, BED))
    c.paint(wet, c.ramp([(FLOOR, (67, 112, 113)), (BED, (28, 57, 65))]))
    c.put(wet * c.mask(lambda p: [p.rect(left, y, right, y + 1) for y in range(FLOOR + 16, BED, 16)]),
          (26, 53, 58), 0.52)
    c.put(wet * c.mask(lambda p: [p.rect(x, y, x + 2, y + 16)
                                  for y in range(FLOOR, BED, 16)
                                  for x in range(left + (y // 16 % 2) * 16, right, 32)]), (26, 53, 58), 0.48)
    c.put(c.mask(box(left, FLOOR, right, FLOOR + 2)), (133, 186, 180), 0.65)
    c.put(c.mask(lambda p: [p.line([(x, FLOOR + 5), (x + 26, FLOOR + 5)], 1)
                            for x in range(left + 46, right - 40, 79)]), (158, 194, 175), 0.4)
    for x in (644, 1412):
        c.put(c.mask(box(x, 384, x + 14, FLOOR)), TIMBER)
        c.put(c.mask(box(x - 7, 393, x + 21, 414)), IRON)
        c.put(c.mask(lambda p: p.ellipse(x + 7, 403, 7)), IRON_LIGHT)
    c.put(c.mask(box(651, 399, 1419, 403)), IRON)
    c.put(c.mask(box(651, 399, 1419, 400)), IRON_LIGHT)
    for x0, x1 in LOADING_DOCKS:
        c.put(c.mask(box(x0, DOCK_TOP, x1, DOCK_TOP + 4)), mix(PLANK, SAIL, 0.28))
        c.put(c.mask(box(x0, DOCK_TOP + 4, x1, DOCK_TOP + 16)), PLANK)
        c.put(c.mask(box(x0, DOCK_TOP + 16, x1, DOCK_TOP + 20)), IRON)
        c.put(c.mask(lambda p: [p.rect(x, DOCK_TOP + 4, x + 2, DOCK_TOP + 16)
                                for x in range(x0 + 32, x1, 32)]), PLANK_DARK)


def freight_carrier(c, k):
    """Draw the pulley, cables, and cargo deck."""
    for x, foot in ((34, 18), (126, 142)):
        c.put(c.mask(lambda p: p.ellipse(x, 20, 9)), IRON)
        c.put(c.mask(lambda p: p.ellipse(x, 20, 4)), IRON_LIGHT)
        c.put(c.mask(lambda p: p.line([(x, 27), (foot, 164)], 2.4)), ROPE)
        c.put(c.mask(box(foot - 3, 158, foot + 3, 169)), IRON)
    c.put(c.mask(box(8, 164, 152, 169)), mix(PLANK, SAIL, 0.28))
    c.put(c.mask(box(8, 169, 152, 180)), PLANK)
    c.put(c.mask(box(8, 180, 152, 183)), IRON)
    c.put(c.mask(lambda p: [p.ellipse(x, 174, 2) for x in (14, 43, 80, 117, 146)]), IRON_LIGHT)


def coin_pile(c):
    """Draw the top of the pile at the height of the walk line."""
    top = [(112, 576), (144, 576), (200, 552), (244, 520), (280, 496),
           (384, 496), (436, 532), (496, 576)]
    heap = c.mask(lambda p: p.poly(top))
    c.put(heap, GOLD_DARK)
    c.tone(heap * (c.noise("coin_pile", 17, 8, 3) - 0.5), 0.4)
    rng = c.rand("hoard_coins")
    for color in (GOLD, mix(GOLD, LAMP, 0.35), scale(GOLD_DARK, 0.75)):
        coins = [(rng.uniform(112, 496), rng.uniform(496, 580), rng.uniform(2.0, 5.3), rng.uniform(0.9, 2.6))
                 for _ in range(460)]
        c.put(heap * c.mask(lambda p: [p.ellipse(*coin) for coin in coins]), color, 0.76)
    c.put(c.mask(lambda p: p.line(top, 2)) * heap, GOLD)


def hoard(c, k):
    bricks(c, 16, HOARD_W - 16, CEIL, FLOOR, "hoard")
    lantern(c, 260, 160)
    c.put(c.mask(box(16, 480, 84, FLOOR)), TIMBER)
    c.put(c.mask(box(16, 490, 66, FLOOR)), (39, 30, 32))
    c.put(c.mask(lambda p: p.line([(20, 481), (81, 481), (81, FLOOR)], 3)), PLANK)
    c.put(c.mask(box(93, 329, 419, 361)), TIMBER)
    c.put(c.mask(box(97, 329, 415, 332)), PLANK)


def hoard_figurehead(c, _k):
    """The billethead of a ship: a carved and gilt scroll on its stem, in a
    timber cradle."""
    ink, x, y = (38, 26, 22), 114, 452
    stem = [(100, 560), (102, 520), (96, 488), (100, 462), (114, 450), (130, 456), (136, 478), (130, 504), (136, 532), (138, 560)]
    c.put(c.mask(lambda p: p.poly([(a + (-2 if a < 118 else 2), b - 1) for a, b in stem])), ink)
    c.put(c.mask(lambda p: p.poly(stem)), COPPER)
    c.put(c.mask(lambda p: p.poly([(122, 560), (120, 520), (124, 498), (128, 470), (136, 478), (130, 504), (136, 532), (138, 560)])), scale(COPPER, 0.72))
    turns = [(x + (4 + q * 3.4) * np.cos(q + 2.2), y + (4 + q * 3.4) * np.sin(q + 2.2)) for q in np.linspace(0, 6.6, 60)]
    c.put(c.mask(lambda p: p.ellipse(x + 1, y, 27)), ink)
    c.put(c.mask(lambda p: p.ellipse(x + 1, y, 25)), GOLD_DARK)
    for wide, colour in ((8.4, ink), (6, GOLD), (1.8, mix(GOLD, (255, 255, 240), 0.6))):
        c.put(c.mask(lambda p: p.line(turns, wide)), colour)
    c.put(c.mask(lambda p: p.ellipse(x, y, 4.6)), GOLD)
    # Carved leaves down the stem.
    for i, (ly, side) in enumerate(((490, 1), (508, -1), (526, 1), (542, -1))):
        leaf = [(118, ly + 9), (118 + side * 7, ly - 5), (118 + side * 19, ly - 9), (118 + side * 13, ly + 5)]
        c.put(c.mask(lambda p: p.line(leaf + leaf[:1], 2.6)), ink)
        c.put(c.mask(lambda p: p.poly(leaf)), GOLD if i % 2 == 0 else GOLD_DARK)
    c.put(c.mask(box(90, 548, 146, FLOOR)), ink)
    for x0, y0, x1, y1 in ((92, 550, 144, 558), (94, 558, 104, FLOOR), (132, 558, 142, FLOOR), (92, 567, 144, 573)):
        c.put(c.mask(box(x0, y0, x1, y1)), PLANK)
        c.put(c.mask(box(x0, y0, x1, y0 + 1.6)), mix(PLANK, SAIL, 0.4))


def hoard_portrait(c, _k):
    """A stolen portrait in a gilt frame, on its cord: an old owner in spectacles."""
    x, ink = 350, (40, 24, 22)

    def sitter(x0, y0, x1, y1):
        c.put(c.mask(box(x0, y0, x1, y1)), (74, 88, 84))
        c.light(c.mask(lambda p: p.ellipse(x, 200, 34, 42), 12), (150, 160, 120), .4)
        for grow, coat, cloth, skin, hair in ((1.6, ink, ink, ink, ink), (0, (112, 44, 52), (238, 230, 212), (214, 162, 130), (232, 230, 236))):
            c.put(c.mask(lambda p: p.poly([(x0, y1), (x0 + 3, 240 - grow), (x - 14, 226 - grow), (x + 14, 226 - grow), (x1 - 3, 240 - grow), (x1, y1)])), coat)
            c.put(c.mask(lambda p: p.poly([(x - 11 - grow, 224), (x + 11 + grow, 224), (x + 6 + grow, 250 + grow), (x - 6 - grow, 250 + grow)])), cloth)
            c.put(c.mask(lambda p: [p.ellipse(x + dx, dy, r + grow) for dx, dy, r in ((-19, 192, 9), (19, 192, 9), (-20, 206, 8), (20, 206, 8), (-9, 180, 10), (9, 180, 10))]), hair)
            c.put(c.mask(lambda p: p.ellipse(x, 202, 18 + grow, 22 + grow)), skin)
        face = c.mask(lambda p: p.ellipse(x, 202, 18, 22))
        c.put(face * (c.x > x + 8), (178, 120, 104))
        # A hard mouth, a nose, and brows over the spectacles.
        for points, width in (([(x - 6, 216), (x + 1, 214.4), (x + 7, 216)], 1.6), ([(x, 201), (x + 3, 208), (x - 1, 209)], 1.4),
                              ([(x - 14, 193), (x - 4, 195.4)], 2.2), ([(x + 14, 193), (x + 4, 195.4)], 2.2), ([(x - 3, 201), (x + 3, 201)], 1.3)):
            c.put(c.mask(lambda p: p.line(points, width)), ink)
        c.put(c.mask(lambda p: [p.ellipse(x + dx, 202, 5.4) for dx in (-8, 8)]), (226, 234, 226))
        c.put(c.mask(lambda p: [p.ring(x + dx, 202, 5.6, 1.5) for dx in (-8, 8)]), ink)
        c.put(c.mask(lambda p: [p.ellipse(x + dx, 203, 1.6) for dx in (-7, 9)]), ink)
        c.put(c.mask(lambda p: [p.line([(x + s * 14, 230), (x + s * 5, y1)], 1.6) for s in (-1, 1)]), ink)

    c.put(c.mask(lambda p: p.line([(320, 154), (350, 127), (380, 154)], 3.4)), ink)
    c.put(c.mask(lambda p: p.line([(320, 154), (350, 127), (380, 154)], 1.8)), ROPE)
    c.put(c.mask(lambda p: p.ellipse(350, 127, 2.6)), ink)
    ornate_frame(c, (299, 148, 401, 272), sitter, width=9.0)


def hoard_candle(c, _k):
    """A tallow candle run down over its brass dish. Its flame is the
    engine's (`data/ignition_looks.ron`)."""
    x, y = 26, 63
    c.put(c.mask(lambda p: p.poly([(x - 9, y - 5), (x + 9, y - 5), (x + 6, y), (x - 6, y)])), GOLD_DARK)
    c.put(c.mask(box(x - 9, y - 5, x + 9, y - 3.6)), GOLD)
    c.put(c.mask(lambda p: p.ring(x + 10, y - 3, 3, 1.2)), GOLD_DARK)
    wax = c.mask(lambda p: p.poly([(x - 3.6, y - 27), (x - 1, y - 28.4), (x + 2, y - 27.6), (x + 3.6, y - 28.6),
                                   (x + 4, y - 5), (x - 4, y - 5)]))
    c.put(wax, BONE)
    c.tone(wax * np.clip((c.x - x) / 4, 0, 1), -0.25)
    c.put(c.mask(lambda p: [p.line([(x + dx, y - 26), (x + dx, y - 26 + n)], 2) for dx, n in ((-3.6, 9), (3.8, 13), (-1.4, 5))]), BONE)
    c.put(c.mask(lambda p: p.line([(x, y - 28), (x + 0.6, y - 31)], 1.1)), (58, 44, 36))


def _skull(c, x, y, s=1.0):
    ink = (38, 28, 26)
    c.put(c.mask(lambda p: (p.ellipse(x, y, 12.6 * s, 12 * s), p.rect(x - 7.6 * s, y + 6 * s, x + 7.6 * s, y + 16.4 * s))), ink)
    c.put(c.mask(lambda p: (p.ellipse(x, y, 11 * s, 10.4 * s), p.rect(x - 6 * s, y + 6 * s, x + 6 * s, y + 14.8 * s))), BONE)
    c.put(c.mask(lambda p: p.ellipse(x + 5 * s, y + 1 * s, 6 * s, 8.6 * s)), scale(BONE, 0.84), 0.7)
    c.put(c.mask(lambda p: ([p.ellipse(x + dx * s, y + 2 * s, 3.3 * s, 3.6 * s) for dx in (-4.8, 4.8)], p.poly([(x, y + 4.6 * s), (x - 1.8 * s, y + 8 * s), (x + 1.8 * s, y + 8 * s)]))), ink)
    c.put(c.mask(lambda p: ([p.rect(x + dx * s - 0.45, y + 10.4 * s, x + dx * s + 0.45, y + 14.8 * s) for dx in (-3.4, 0, 3.4)], p.rect(x - 6 * s, y + 11.8 * s, x + 6 * s, y + 12.7 * s))), ink)


def hoard_crown(c, _k):
    _skull(c, 261, 495, 1.0)
    crown = [(248, 489), (247, 473), (254.5, 480), (261, 470), (267.5, 480), (275, 473), (274, 489)]
    c.put(c.mask(lambda p: (p.poly(crown), p.line(crown + crown[:1], 3))), (38, 28, 26))
    c.put(c.mask(lambda p: p.poly(crown)), GOLD)
    c.put(c.mask(box(248, 484, 274, 489)), GOLD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, 486.5, 1.7) for x in (253, 261, 269)]), (176, 44, 52))


def hoard_smuggler(c, _k):
    """The last smuggler sits beside the chest. Each bone has a line round it."""
    ink = (38, 28, 26)
    spine, hip, knee, foot = [(404, 472), (402, 486), (400, 502)], (400, 503), (419, 497), (427, 527)
    arm = [(406, 479), (392, 490), (380, 486)]
    limbs = ((spine, 4.2), ([hip, knee], 4.6), ([knee, foot], 4.2), ([foot, (431, 529)], 4), (arm, 3.6))
    ribs = [[(394 + i, 478 + i * 5), (403, 475 + i * 5), (412 - i, 478 + i * 5)] for i in range(4)]
    for grow, colour in ((2.4, ink), (0, BONE)):
        c.put(c.mask(lambda p: ([p.line(points, wide + grow) for points, wide in limbs], [p.line(points, 2.2 + grow) for points in ribs],
                                [p.ellipse(a, b, 3 + grow / 2) for a, b in (hip, knee, (392, 490), (380, 486))], p.poly([(393 - grow / 2, 500 - grow / 2), (408 + grow / 2, 500 - grow / 2), (405 + grow / 2, 508 + grow / 2), (396 - grow / 2, 508 + grow / 2)]))), colour)
    _skull(c, 403, 457, 0.95)
    hat = [(381, 453), (386, 444), (396, 441), (400, 440.4), (410, 441), (421, 444), (426, 453), (403, 448)]
    c.put(c.mask(lambda p: p.poly(hat)), (44, 34, 36))
    c.put(c.mask(lambda p: p.line([(383, 451.6), (403, 447), (424, 451.6)], 1.4)), GOLD)


PIECES: Dict[str, Piece] = {
    "port_drain_shaft": Piece((DRAIN[0] - 14, STREET - 6, DRAIN[1] + 14, WATERFRONT_H), drain_shaft),
    "port_drain_grate": Piece((DRAIN[0], STREET, DRAIN[1], WATERFRONT_H), drain_grate),
    "tunnel_west": Piece((16, 16, 1024, FLOOR), west),
    "tunnel_east": Piece((1024, 16, W - 16, FLOOR), east),
    "tunnel_freight_cut": Piece((624, 380, 1440, BED), freight_cut),
    "pirate_tunnel_freight_carrier": Piece((0, 0, 160, 184), freight_carrier),
    "pirate_hoard_figurehead": Piece((88, 422, 147, 576), hoard_figurehead),
    "pirate_hoard_portrait": Piece((297, 124, 403, 273), hoard_portrait),
    "pirate_hoard_candle": Piece((0, 0, 52, 64), hoard_candle),
    "pirate_hoard_crown": Piece((244, 468, 279, 512), hoard_crown),
    "pirate_hoard_smuggler": Piece((374, 439, 436, 534), hoard_smuggler),
    "pirate_hoard_coin_pile": Piece((110, 492, 500, 576), lambda c, _: coin_pile(c)),
    "hoard_room": Piece((16, 16, HOARD_W - 16, FLOOR), hoard),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
