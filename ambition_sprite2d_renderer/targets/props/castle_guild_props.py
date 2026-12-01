"""The Guild's room (`castle_godwin_guild_room`, the Evil dimension): behind
a false wall at the kitchens' west end, under the gatehouse, where the
Henchpersons' Guild, Local 666, meets in secret.

The room uses the dimensions in the map generator
`castle_kitchens/make_specs.py`.

- `castle_guild_room`: a low cellar lit by candles; rows of mismatched
  chairs facing a lectern; the Guild's banner (a ladle and a spanner
  crossed); the list of demands chalked on a slate (three lines, the third
  underlined twice); a ballot box with its slot; the strike fund's jar,
  three coins in it; a kettle on a brazier, because nothing is decided
  without tea.

Animations: ``idle``, 1 frame. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from . import castle_godwin as CG
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

W, FLOOR, CEILING = 960, 512, 48
PAL = {"stone": CG.STONE, "stone_light": CG.STONE_LIGHT, "dark": (22, 18, 26), "lamp": (255, 200, 120)}
STONE, STONE_DARK = CG.STONE, CG.STONE_DARK
WOOD = (110, 74, 50)
WOOD_DARK = (70, 46, 32)
CLOTH = (60, 90, 70)
GOLD = (220, 180, 80)
SLATE = (40, 44, 46)
CHALK = (236, 236, 228)
CANDLE = (255, 210, 130)
BRASS = (190, 150, 70)
GLASS = (190, 220, 230)


def platform(c, x0, x1, y):
    for x in (x0 + 14, x1 - 26):
        c.put(c.mask(box(x, y + 14, x + 12, FLOOR)), WOOD_DARK)
        c.put(c.mask(lambda p: p.line([(x + 6, y + 46), (x + 26, y + 14)], 7)), WOOD_DARK)
    c.put(c.mask(box(x0, y, x1, y + 16)), WOOD_DARK)
    c.put(c.mask(box(x0, y, x1, y + 4)), mix(WOOD, GOLD, 0.32))
    c.put(c.mask(lambda p: [p.ellipse(x, y + 10, 1.5) for x in range(x0 + 10, x1, 26)]), BRASS)


def room(c, k):
    g = FLOOR
    wall = c.mask(box(16, CEILING, W - 16, g))
    c.put(wall, mix(STONE, (60, 40, 30), 0.35))
    c.put(wall * c.mask(lambda p: [p.rect(16, y, W - 16, y + 1.4) for y in range(CEILING, g, 24)]), STONE_DARK, 0.6)
    c.tone(wall * (c.noise("guild_wall", 12, 6, 3) - 0.5), 0.15)
    c.tone(wall * np.clip((240 - c.y) / 190, 0, 1), -0.45)
    # Staggered mortar joints and warm stone faces, clipped to the cellar wall.
    c.put(wall * c.mask(lambda p: [p.rect(x, y, x + 1.5, y + 24) for row, y in enumerate(range(CEILING, g, 24)) for x in range(16 + (row % 2) * 33, W - 16, 66)]), STONE_DARK, .54)
    c.put(wall * c.mask(lambda p: [p.rect(18, y + 2, W - 18, y + 3) for y in range(CEILING, g, 24)]), (120, 110, 106), .24)
    c.put(c.mask(box(16, 48, W - 16, 62)), STONE_DARK)
    c.put(c.mask(box(16, 59, W - 16, 63)), (90, 84, 85))
    # Candles in the wall niches, their light.
    for x in (120, 420, 720):
        niche = c.mask(lambda p: p.arch(x - 23, 165, x + 23, 234))
        c.put(niche, (100, 90, 85))
        c.put(c.mask(lambda p: p.arch(x - 18, 171, x + 18, 230)), STONE_DARK)
        c.put(c.mask(lambda p: [p.line([(x - 23, y), (x - 18, y)], 1.4) for y in (193, 212, 226)]), (54, 48, 49))
        c.put(c.mask(box(x - 27, 230, x + 27, 235)), (116, 103, 96))
        c.put(c.mask(lambda p: (p.ellipse(x, 227, 8, 2), p.rect(x - 3, 208, x + 3, 226))), (210, 188, 142))
        c.put(c.mask(lambda p: p.line([(x, 206), (x, 209)], 1)), (60, 42, 36))
        c.put(c.mask(lambda p: p.poly([(x, 195), (x + 3.4, 203), (x + 1.5, 207), (x - 2.5, 206), (x - 3, 202)])), (255, 170, 66))
        c.put(c.mask(lambda p: p.ellipse(x, 203, 1.5, 3)), (255, 237, 179))
        c.light(c.mask(lambda p: p.ellipse(x, 210, 110, 90), blur=20), CANDLE, 0.25)
    # The banner: a ladle and a spanner crossed, on green.
    bx = 520
    banner = c.mask(lambda p: p.poly([(bx - 70, 80), (bx + 70, 80), (bx + 70, 250), (bx, 280), (bx - 70, 250)]))
    c.put(c.mask(lambda p: p.line([(bx - 78, 76), (bx + 78, 76)], 6)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, 76, 4.5) for x in (bx - 80, bx + 80)]), BRASS)
    c.put(banner, CLOTH)
    c.tone(banner * np.sin((c.x - bx) / 13), .12)
    c.put(banner * c.mask(lambda p: p.line([(bx - 63, 86), (bx + 63, 86), (bx + 63, 246), (bx, 272), (bx - 63, 246), (bx - 63, 86)], 2)), GOLD, .8)
    # Crossed ladle and open-ended spanner, with actual tool silhouettes.
    c.put(c.mask(lambda p: (p.line([(bx - 38, 116), (bx + 35, 211)], 7), p.ellipse(bx + 39, 219, 13, 9))), GOLD)
    c.put(c.mask(lambda p: p.ellipse(bx + 38, 217, 9, 5)), (154, 112, 52))
    c.put(c.mask(lambda p: (p.line([(bx + 35, 120), (bx - 39, 220)], 8), p.ring(bx - 42, 224, 9, 4),
        p.poly([(bx + 30, 125), (bx + 30, 110), (bx + 41, 101), (bx + 44, 108), (bx + 38, 116), (bx + 45, 121), (bx + 52, 113), (bx + 57, 117), (bx + 48, 131), (bx + 38, 132)]))), mix(GOLD, CHALK, .25))
    c.put(c.mask(lambda p: [p.rect(bx - 60 + i * 20, 236, bx - 52 + i * 20, 246) for i in range(7)]), GOLD)
    c.put(c.mask(box(390, 287, 650, 347)), WOOD_DARK)
    c.put(c.mask(box(396, 292, 644, 342)), scale(WOOD_DARK, 0.72))
    c.put(c.mask(lambda p: [p.ellipse(x, 317, 2) for x in (398, 642)]), BRASS)
    c.put(c.mask(box(676, 241, 884, 357)), WOOD_DARK)
    c.put(c.mask(box(684, 247, 876, 351)), SLATE)
    c.put(c.mask(lambda p: [p.rect(740, y, 820, y + 1.5) for y in (342, 346)]), CHALK, 0.55)
    # Raised trim around both game-supplied text panels; keep their interiors clear.
    c.put(c.mask(lambda p: (p.rect(392, 288, 648, 291), p.rect(678, 242, 882, 245))), (154, 111, 70))
    c.put(c.mask(lambda p: (p.rect(676, 353, 884, 357), p.rect(758, 349, 772, 351))), WOOD)
    # Rows of mismatched chairs facing the lectern.
    rng = c.rand("guild_chairs")
    for i, x in enumerate(range(110, 430, 56)):
        h = rng.uniform(46, 60)
        col = mix(WOOD, (40, 30, 30), rng.uniform(0, 0.5))
        c.put(c.mask(lambda p: (p.rect(x, g - 30, x + 34, g - 24), p.rect(x + 28, g - h, x + 34, g - 24), p.rect(x + 2, g - 24, x + 7, g), p.rect(x + 28, g - 24, x + 33, g))), WOOD_DARK)
        c.put(c.mask(lambda p: p.rect(x + 1, g - 30, x + 33, g - 27)), col)
        c.put(c.mask(lambda p: p.rect(x + 4, g - 13, x + 31, g - 10)), col)
        c.put(c.mask(lambda p: p.rect(x + 28, g - h, x + 34, g - h + 3)), mix(col, GOLD, .28))
        c.put(c.mask(lambda p: p.rect(x + 29, g - h + 5, x + 31, g - 26)), mix(col, GOLD, .2))
        if i % 3 == 0:
            c.put(c.mask(lambda p: p.rect(x + 2, g - 33, x + 29, g - 30)), CLOTH)
        elif i % 3 == 1:
            c.put(c.mask(lambda p: p.line([(x + 7, g - 24), (x + 28, g - 7)], 2.5)), col)
    platform(c, 432, 608, 448)
    platform(c, 704, 864, 448)
    c.put(c.mask(lambda p: p.poly([(522, 448), (532, 386), (564, 386), (576, 448)])), WOOD_DARK)
    c.put(c.mask(box(541, 386, 558, 447)), WOOD)
    c.put(c.mask(lambda p: p.poly([(518, 386), (580, 386), (586, 371), (524, 371)])), WOOD)
    c.put(c.mask(box(523, 371, 586, 374)), BRASS)
    c.put(c.mask(lambda p: (p.rect(530, 442, 568, 447), p.rect(537, 400, 561, 436))), mix(WOOD, GOLD, .17))
    c.put(c.mask(box(541, 404, 557, 432)), WOOD_DARK)
    c.put(c.mask(lambda p: p.poly([(540, 380), (561, 380), (566, 373), (545, 373)])), CHALK)
    c.put(c.mask(box(762, 401, 850, 410)), WOOD)
    c.put(c.mask(lambda p: [p.rect(x, 410, x + 6, 448) for x in (766, 839)]), WOOD_DARK)
    c.put(c.mask(lambda p: (p.rect(768, 396, 792, 401), p.rect(772, 393, 799, 396))), CHALK)
    c.put(c.mask(box(808, 376, 842, 401)), WOOD)
    c.put(c.mask(box(816, 376, 834, 379)), WOOD_DARK)
    c.put(c.mask(box(808, 398, 842, 401)), BRASS)
    c.put(c.mask(box(811, 382, 839, 397)), mix(WOOD, GOLD, .23))
    c.put(c.mask(lambda p: (p.rect(818, 391, 832, 394), p.ring(825, 394, 3, 1))), BRASS)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.2) for x in (813, 837) for y in (384, 396)]), WOOD_DARK)
    c.put(c.mask(lambda p: p.rect(769, 420, 844, 424)), WOOD_DARK)
    # Strike fund: glass jar on a supported shelf, exactly three coins.
    jar = c.mask(lambda p: (p.rect(250, 304, 290, 342), p.ellipse(270, 304, 20, 5), p.ellipse(270, 341, 20, 3)))
    c.put(jar, GLASS, .26)
    c.put(c.mask(lambda p: (p.rect(251, 306, 254, 340), p.rect(286, 308, 289, 340), p.ellipse(270, 304, 20, 3))), GLASS, .65)
    c.put(c.mask(box(249, 298, 291, 303)), BRASS)
    c.put(c.mask(box(257, 312, 283, 326)), (181, 161, 119))
    c.put(c.mask(lambda p: [p.rect(260, y, 280, y + 1) for y in (316, 320)]), WOOD_DARK, .65)
    c.put(c.mask(lambda p: [p.ellipse(262 + i * 8, 338 - (i % 2) * 3, 5, 2.4) for i in range(3)]), GOLD)
    c.put(c.mask(box(240, 344, 300, 350)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.line([(x, 350), (x, 365), (x + 10, 350)], 3) for x in (246, 285)]), WOOD_DARK)
    # Tea kettle on an iron brazier with burning coals and a hinged bail.
    c.put(c.mask(lambda p: (p.rect(40, g - 30, 90, g - 22), p.line([(44, g), (52, g - 22)], 4), p.line([(86, g), (78, g - 22)], 4))), (48, 45, 49))
    c.put(c.mask(lambda p: p.poly([(42, g - 30), (88, g - 30), (80, g - 16), (50, g - 16)])), (69, 61, 59))
    c.put(c.mask(lambda p: [p.ellipse(56 + i * 9, g - 32, 4, 3) for i in range(4)]), (255, 140, 60))
    kettle = c.mask(lambda p: p.ellipse(65, g - 48, 18, 14))
    c.put(kettle, BRASS)
    c.tone(kettle * np.clip((c.x - 65) / 18, -1, 1), -.31)
    c.put(c.mask(lambda p: (p.line([(53, g - 56), (53, g - 71), (77, g - 71), (77, g - 56)], 2.5), p.ellipse(65, g - 59, 12, 3), p.ellipse(65, g - 63, 3, 2))), WOOD_DARK)
    c.put(c.mask(lambda p: p.poly([(79, g - 50), (84, g - 53), (96, g - 63), (99, g - 61), (89, g - 48), (80, g - 43)])), BRASS)
    c.put(c.mask(lambda p: p.line([(48, g - 46), (53, g - 38), (65, g - 36)], 1.5)), GOLD, .8)


PIECES: Dict[str, Piece] = {
    "castle_guild_room": Piece((16, CEILING, W - 16, FLOOR), room),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
