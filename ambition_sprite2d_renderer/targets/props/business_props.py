"""Scenery of the Business dimension (gate address DEALINGS): Capital, the
city where everyone is doing business
(`docs/planning/game/business-dimension.md`).

The rooms are written by
`game/ambition_map_assets/ambition_content/generators/business/make_specs.py`.
Each piece is drawn in its room's coordinates (`_district_props`): where the
room places a walk line (the café's awning, its balcony, the fountain's rim,
the Founder's pedestal, the College's tiers), the piece draws the light top
edge of the thing that is walked on at that y. The numbers here are the
generator's; change them together.

- Founders' Plaza (floor y 640): the café (awning y 520, balcony y 392),
  the Founder's fountain (rim y 592, pedestal y 528), the picket line, the
  portico of the Business College with its doorway (x 2276 to 2332).
- Records & Processing (floor y 960): the conveyor, the APPROVED press over
  it, the shredder in its pit (x 1280 to 1440), the clerk's desk on the
  high catwalk (y 448), the track of the folder carrier. The service steps
  and the archive stairs are the room's Structure cells.
- The Business College's lecture hall (floor y 576): the board, the
  lectern's stage, the desks and the aisle under the tiers.

Also ``business_folder_carrier``, the look of the hanging carriage that
carries folders over the shredder: a platform look (`platform_looks.ron`),
its top bar the platform (`CARRIER_SPAN`, `CARRIER_TOP`).

Nothing here is writing: the words of the rooms are their signs.

Animations: ``idle``. The founder fountain has a looping water animation,
and the shredder has a short cutter-and-paper loop; other pieces have one
frame.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict

import numpy as np

from ...authoring.sheet_build import build_sheet
from ..characters import _art_cast_kit as K
from ._district_props import Piece, draw, frame_size, targets
from ._finish import solid
from ._town_kit import Canvas, box, mix, scale
from .art_props import STILL, _publisher

PAL = {
    "stone": (204, 190, 182), "stone_light": (240, 230, 220), "trim": (226, 214, 200), "dark": (40, 32, 40),
    "glass_top": (176, 196, 226), "glass_low": (70, 72, 96), "lamp": (255, 214, 140), "wood": (110, 66, 44),
    "leaf": (70, 110, 84), "iron": (52, 48, 60), "brass": (214, 170, 90), "glaze": (226, 190, 110),
}

STONE = (204, 190, 182)
STONE_LIGHT = (240, 230, 220)
STONE_DARK = (132, 118, 124)
GOLD = (236, 190, 84)
GOLD_LIGHT = (255, 232, 156)
GOLD_DARK = (150, 106, 40)
WINE = (132, 36, 54)
WINE_DARK = (84, 22, 36)
CREAM = (246, 236, 220)
GLASS = (150, 176, 214)
GLASS_DARK = (60, 66, 92)
LAMP = (255, 214, 140)
LEAF = (70, 110, 84)
LEAF_DARK = (40, 70, 62)
WATER = (150, 200, 236)
STEEL = (110, 108, 124)
STEEL_DARK = (58, 56, 70)
STEEL_LIGHT = (176, 174, 190)
HAZARD = (232, 186, 52)
PAPER = (244, 240, 230)
PAPER_SHADE = (206, 200, 190)
RED = (178, 52, 62)
WOOD = (110, 66, 44)
WOOD_LIGHT = (160, 106, 70)
WOOD_DARK = (64, 38, 28)
BOARD = (232, 236, 236)

#: Founders' Plaza (`make_specs.py`).
PLAZA_FLOOR = 640
AWNING = 512
BALCONY = 384
RIM = 592
PEDESTAL = 528
DOORWAY = (2276, 2332)
#: Records & Processing.
RECORDS_FLOOR = 960
PIT = (1280, 1440)
DESK_WALK = 448
#: The lecture hall.
HALL_FLOOR = 576
STAGE = 544
TIERS = ((720, 880, 512), (880, 1040, 480), (1040, 1200, 432), (1200, 1584, 384))

CARRIER_FRAME = (320, 96)
CARRIER_SPAN = (16.0, 304.0)
CARRIER_TOP = 40.0


# ---------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------


def cornice(c, x0, x1, y, colour=STONE, depth=8):
    """A moulded cornice: a lit top edge, a shadowed underside, dentils."""
    c.put(c.mask(box(x0 - 6, y - depth, x1 + 6, y)), colour)
    c.put(c.mask(box(x0 - 6, y - depth, x1 + 6, y - depth + 1.5)), STONE_LIGHT)
    c.put(c.mask(box(x0 - 4, y, x1 + 4, y + 3)), scale(colour, 0.7))
    c.put(c.mask(lambda p: [p.rect(x, y + 3, x + 3, y + 7) for x in np.arange(x0, x1 - 2, 8)]), scale(colour, 0.78))


def column(c, x, top, bottom, w=14, colour=STONE):
    """A column: a shaft with flutes and its round shade, a capital, a base."""
    m = c.mask(box(x - w / 2, top + 8, x + w / 2, bottom - 6))
    c.put(m, colour)
    c.tone(m * np.clip((c.x - x) / (w / 2), -1, 1), -0.28)
    c.put(c.mask(lambda p: [p.rect(xx, top + 10, xx + 0.8, bottom - 8) for xx in np.arange(x - w / 2 + 3, x + w / 2 - 2, 3)]), scale(colour, 0.82), 0.6)
    c.put(c.mask(box(x - w / 2 - 4, top, x + w / 2 + 4, top + 8)), STONE_LIGHT)
    c.put(c.mask(box(x - w / 2 - 3, bottom - 6, x + w / 2 + 3, bottom)), scale(colour, 0.85))


def banner(c, x, top, bottom, w=22):
    """A long wine banner, swallowtailed, with a gold tie on it."""
    c.put(c.mask(box(x - w * 0.7, top - 3, x + w * 0.7, top)), GOLD_DARK)
    m = c.mask(lambda p: p.poly([(x - w / 2, top), (x + w / 2, top), (x + w / 2, bottom), (x, bottom - w * 0.6), (x - w / 2, bottom)]))
    c.put(m, WINE)
    c.tone(m * np.clip((c.x - x) / (w / 2), -1, 1), -0.18)
    mid = top + (bottom - top) * 0.42
    s = w * 0.5
    c.put(c.mask(lambda p: p.poly([(x - s * 0.28, mid - s * 1.6), (x + s * 0.28, mid - s * 1.6), (x + s * 0.18, mid - s * 1.1), (x + s * 0.4, mid + s * 1.8),
                                   (x, mid + s * 2.5), (x - s * 0.4, mid + s * 1.8), (x - s * 0.18, mid - s * 1.1)])), GOLD)


def window(c, x0, y0, x1, y1, lit=True, arch=False):
    """A tall window: its glass (lit warm or holding the sky), its bars."""
    if arch:
        glass = c.mask(lambda p: (p.rect(x0, y0 + (x1 - x0) / 2, x1, y1), p.ellipse((x0 + x1) / 2, y0 + (x1 - x0) / 2, (x1 - x0) / 2)))
    else:
        glass = c.mask(box(x0, y0, x1, y1))
    c.put(glass, mix(LAMP, (255, 236, 200), 0.3) if lit else GLASS)
    c.paint(glass, c.ramp([(y0, (255, 230, 180) if lit else (200, 214, 236)), (y1, LAMP if lit else GLASS_DARK)]), 0.6)
    c.put(c.mask(lambda p: (p.rect((x0 + x1) / 2 - 0.8, y0, (x0 + x1) / 2 + 0.8, y1), p.rect(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2 + 1.4))), STEEL_DARK)
    c.put(c.mask(box(x0 - 2, y1, x1 + 2, y1 + 3)), STONE_LIGHT)


def awning(c, x0, x1, top, depth=26, stripes=(WINE, CREAM)):
    """A striped awning whose top edge is at `top` (the walk line), its
    scalloped valance under it."""
    m = c.mask(lambda p: p.poly([(x0, top), (x1, top), (x1 + 8, top + depth), (x0 - 8, top + depth)]))
    n = max(4, int((x1 - x0) / 22))
    for k in range(n):
        sx0 = x0 - 8 + (x1 - x0 + 16) * k / n
        sx1 = x0 - 8 + (x1 - x0 + 16) * (k + 1) / n
        c.put(m * c.mask(box(sx0, top, sx1, top + depth + 12)), stripes[k % 2])
    c.tone(m * np.clip((c.y - top) / depth, 0, 1), -0.18)
    c.put(c.mask(lambda p: [p.ellipse(x0 - 8 + (x1 - x0 + 16) * (k + 0.5) / n, top + depth, (x1 - x0 + 16) / n / 2, 5) for k in range(n)]),
          WINE_DARK)
    c.put(c.mask(box(x0, top, x1, top + 1.6)), mix(CREAM, (255, 255, 255), 0.4))


def railing(c, x0, x1, walk, h=22, colour=GOLD_DARK):
    """A railing on a walk: a top rail and balusters."""
    c.put(c.mask(box(x0, walk - h, x1, walk - h + 3)), colour)
    c.put(c.mask(lambda p: [p.rect(x, walk - h + 3, x + 2, walk) for x in np.arange(x0 + 2, x1, 9)]), scale(colour, 0.8))


def hazard_stripe(c, x0, x1, y0, y1):
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, (40, 36, 40))
    c.put(m * c.mask(lambda p: [p.poly([(x, y1), (x + 8, y1), (x + 8 + (y1 - y0), y0), (x + (y1 - y0), y0)]) for x in np.arange(x0 - 20, x1, 16)]), HAZARD)


def stack_of_paper(c, x, foot, n, w=26, tag="stack"):
    rng = c.rand(tag)
    for k in range(n):
        off = rng.uniform(-2, 2)
        y = foot - (k + 1) * 3.2
        c.put(c.mask(box(x - w / 2 + off, y, x + w / 2 + off, y + 3.0)), PAPER if k % 2 else PAPER_SHADE)
    c.put(c.mask(box(x - 1, foot - n * 3.2, x + 1, foot)), RED, 0.8)


# ---------------------------------------------------------------------------
# Founders' Plaza
# ---------------------------------------------------------------------------


def _plaza_ashlar(c, k, x0, y0, x1, y1, tag):
    """Large dressed limestone courses, with batched joints and subtle block variation.

    Use the existing wall surface painter; group the masonry marks by tone
    instead of allocating a canvas-sized mask per small block.
    """
    k.wall(x0, y0, x1, y1, STONE, "plaster", tag)
    rng = c.rand(tag, "ashlar")
    blocks = [[], [], []]
    joints = []
    for row, y in enumerate(range(y0, y1, 20)):
        for x in range(x0 - (24 if row % 2 else 0), x1, 48):
            left, right = max(x0, x), min(x1, x + 48)
            if right <= left:
                continue
            blocks[rng.randrange(3)].append((left + 1, y + 1, right - 1, min(y1, y + 20) - 1))
            if x0 < x < x1:
                joints.append((x, y, x + 0.9, min(y1, y + 20)))
    for cells, tone in zip(blocks, (-0.045, 0.015, 0.055)):
        c.tone(c.mask(lambda p: [p.rect(*r) for r in cells]), tone)
    c.put(c.mask(lambda p: [p.rect(*r) for r in joints] +
                           [p.rect(x0, y, x1, y + 0.9) for y in range(y0 + 20, y1, 20)]), STONE_DARK, 0.4)
    c.put(c.mask(lambda p: [p.rect(x0, y + 1, x1, y + 2) for y in range(y0 + 20, y1, 20)]), STONE_LIGHT, 0.48)


def cafe_front(c, k):
    """Draw the café and the approaches to its balcony."""
    g = PLAZA_FLOOR
    x0, x1 = 620, 1184
    _plaza_ashlar(c, k, x0, 300, x1, g, "cafe")
    # Painted pilasters and base molding frame the old shop without moving it.
    c.put(c.mask(lambda p: [p.rect(x, 307, x + 13, g) for x in (624, 1167)]), (116, 102, 98))
    c.put(c.mask(lambda p: [p.rect(x + 2, 307, x + 8, g - 5) for x in (624, 1167)]), STONE_LIGHT)
    c.put(c.mask(box(640, 312, 1167, 318)), STONE_DARK, 0.55)
    cornice(c, x0, x1, 300)
    for x in (650, 740, 830):
        # Recessed arched stone surround and dark-painted sash.
        c.put(c.mask(lambda p: p.arch(x - 7, 323, x + 53, 423)), STONE_DARK)
        c.put(c.mask(lambda p: p.arch(x - 4, 326, x + 50, 422)), STONE_LIGHT)
        c.put(c.mask(lambda p: p.arch(x - 1, 329, x + 47, 420)), WOOD_DARK)
        window(c, x, 330, x + 46, 420, lit=True, arch=True)
        c.put(c.mask(lambda p: (p.poly([(x + 2, 356), (x + 14, 348), (x + 17, 396), (x + 2, 415)]),
                                p.poly([(x + 44, 356), (x + 32, 348), (x + 29, 396), (x + 44, 415)]))), WINE, 0.82)
        c.put(c.mask(box(x - 8, 420, x + 54, 424)), STONE_LIGHT)
    c.put(c.mask(box(1005, 320, 1067, 366)), STONE_DARK)
    c.put(c.mask(box(1008, 323, 1064, 364)), STONE_LIGHT)
    window(c, 1010, 326, 1062, 362, lit=True)
    c.put(c.mask(box(960, BALCONY, x1, BALCONY + 10)), STONE_LIGHT)
    c.put(c.mask(box(960, BALCONY + 10, x1, BALCONY + 14)), STONE_DARK)
    railing(c, 962, x1 - 2, BALCONY)
    c.put(c.mask(lambda p: [p.rect(x - 2, BALCONY - 24, x + 3, BALCONY) for x in (964, 1036, 1108, 1180)]), GOLD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, BALCONY - 24, 3.5, 3.5) for x in (964, 1036, 1108, 1180)]), GOLD_LIGHT)
    c.put(c.mask(lambda p: [p.line([(x, BALCONY + 14), (x - 15, BALCONY + 30), (x - 15, BALCONY + 14)], 3) for x in (982, 1082, 1160)]), STONE_DARK)
    c.put(c.mask(box(864, 448, 1008, 456)), STONE_LIGHT)
    c.put(c.mask(box(868, 456, 1004, 466)), STONE_DARK)
    for x in (882, 972):
        c.put(c.mask(box(x, 436, x + 22, 448)), WOOD)
        c.put(c.mask(lambda p: p.poly([(x - 1, 436), (x + 23, 436), (x + 19, 448), (x + 3, 448)])), (156, 82, 52))
        c.put(c.mask(box(x - 1, 436, x + 23, 439)), (207, 121, 77))
        c.put(c.mask(lambda p: [p.ellipse(x + dx, 432 - dy, 4, 6) for dx, dy in ((3, 1), (9, 7), (15, 2), (20, 4))]), LEAF_DARK)
        c.put(c.mask(lambda p: [p.ellipse(x + dx, 429 - dy, 2.7, 4.5) for dx, dy in ((3, 1), (9, 7), (15, 2), (20, 4))]), LEAF)
    # A small relief coffee-cup emblem, on the east bay, clear of the room-supplied cafe sign.
    c.put(c.mask(lambda p: p.ellipse(1090, 453, 25, 19)), WOOD_DARK)
    c.put(c.mask(lambda p: p.ring(1090, 453, 17, 1.5)), GOLD)
    c.put(c.mask(lambda p: (p.poly([(1081, 449), (1099, 449), (1096, 459), (1084, 459)]),
                            p.ring(1100, 453, 4, 1.5), p.line([(1080, 461), (1101, 461)], 1.5))), CREAM)
    c.put(c.mask(lambda p: p.line([(1088, 447), (1086, 443), (1090, 439)], 1.4)), CREAM)
    # A string course over the shop.
    c.put(c.mask(box(x0, AWNING - 30, x1, AWNING - 24)), STONE_LIGHT)
    # The shop front: glass, the door, lamps.
    glass = c.mask(box(650, AWNING + 26, 990, g - 18))
    c.put(glass, mix(LAMP, (255, 236, 200), 0.2))
    c.paint(glass, c.ramp([(AWNING, (255, 232, 190)), (g, LAMP)]), 0.5)
    for x in (735, 820, 905):
        c.put(c.mask(box(x, AWNING + 26, x + 3, g - 18)), WOOD_DARK)
    c.put(c.mask(box(650, g - 18, 990, g)), WOOD)
    # Shelves of cups and a counter seen through the glass.
    c.put(c.mask(lambda p: [p.rect(670, y, 970, y + 2) for y in (AWNING + 54, AWNING + 76)]), WOOD_DARK, 0.6)
    c.put(c.mask(lambda p: [p.ellipse(x, AWNING + 50, 3, 3.5) for x in np.arange(680, 960, 14)]), CREAM, 0.7)
    # Distinct merchandise and espresso equipment behind the glazing.
    c.put(c.mask(box(650, AWNING + 26, 990, AWNING + 30)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.rect(x, AWNING + 31, x + 2, g - 18) for x in (652, 734, 819, 904, 988)]), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, g - 18, x + 74, g - 4) for x in (656, 740, 825, 910)]), (86, 52, 38))
    c.put(c.mask(lambda p: [p.rect(x + 4, g - 15, x + 70, g - 7) for x in (656, 740, 825, 910)]), WOOD_LIGHT)
    c.put(c.mask(box(750, 609, 810, 622)), WOOD_DARK)
    c.put(c.mask(box(748, 609, 812, 613)), WOOD_LIGHT)
    c.put(c.mask(box(755, 584, 801, 609)), STEEL_DARK)
    c.put(c.mask(box(759, 587, 797, 604)), STEEL_LIGHT)
    c.put(c.mask(lambda p: (p.rect(764, 604, 791, 609), p.ellipse(779, 588, 6, 6))), GOLD_DARK)
    c.put(c.mask(lambda p: [p.rect(x, 581, x + 8, 588) for x in (918, 932, 946, 960)]), (111, 68, 47))
    c.put(c.mask(lambda p: [p.rect(x, 581, x + 8, 583) for x in (918, 932, 946, 960)]), CREAM)
    awning(c, 640, 1008, AWNING)
    c.put(c.mask(lambda p: [p.line([(x, AWNING + 2), (x, AWNING + 22)], 0.75) for x in np.arange(662, 1005, 22)]), WINE_DARK, 0.3)
    # The east bay: a pier of stone with a lamp.
    c.put(c.mask(box(1010, AWNING - 20, 1170, g)), scale(STONE, 0.92))
    c.put(c.mask(box(1034, AWNING + 4, 1146, g - 24)), WOOD_DARK)
    window(c, 1040, AWNING + 10, 1140, g - 30, lit=False)
    c.put(c.mask(lambda p: [p.rect(1041, y, 1139, y + 2) for y in range(AWNING + 16, g - 36, 9)]), (111, 126, 153), 0.65)
    c.put(c.mask(box(1030, g - 29, 1150, g - 24)), STONE_LIGHT)
    c.put(c.mask(lambda p: (p.line([(1000, 553), (1000, 562), (1008, 562)], 3), p.rect(994, 562, 1006, 581))), GOLD_DARK)
    c.put(c.mask(lambda p: p.poly([(996, 564), (1004, 564), (1002, 578), (998, 578)])), LAMP)
    c.put(c.mask(box(992, 560, 1008, 565)), WOOD_DARK)
    c.light(c.mask(lambda p: p.ellipse(1000, AWNING + 50, 30, 30), blur=8), LAMP, 0.4)
    for x, top in ((1152, 464), (1168, 528)):
        c.put(c.mask(lambda p: p.poly([(1180, top + 9), (x + 72, top + 9),
                                      (1180, top + 35)])), STEEL_DARK)
        c.put(c.mask(box(x, top, x + 80, top + 3)), STEEL_LIGHT)
        c.put(c.mask(box(x, top + 3, x + 80, top + 10)), STEEL)
        railing(c, 1186, x + 78, top, h=18, colour=STEEL_DARK)
    c.put(c.mask(box(554, 583, 562, g)), STEEL_DARK)
    c.put(c.mask(box(606, 583, 614, g)), STEEL_DARK)
    c.put(c.mask(box(544, 576, 624, 580)), WOOD_LIGHT)
    c.put(c.mask(box(544, 580, 624, 587)), WOOD)
    c.put(c.mask(lambda p: (p.line([(558, 609), (606, 609)], 4), p.line([(558, 609), (574, 586)], 3), p.line([(606, 609), (590, 586)], 3))), WOOD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, 584, 1.4) for x in (558, 608)]), GOLD)
    # Tables and chairs out front, a coffee on one.
    for tx in (700, 860):
        c.put(c.mask(lambda p: (p.ellipse(tx, g - 26, 18, 3), p.rect(tx - 1.5, g - 26, tx + 1.5, g - 2), p.rect(tx - 9, g - 3, tx + 9, g))), STEEL_DARK)
        for side in (-1, 1):
            cx = tx + side * 28
            c.put(c.mask(lambda p: (p.rect(cx - 8, g - 18, cx + 8, g - 15), p.rect(cx + side * 6, g - 34, cx + side * 8, g - 15),
                                    p.rect(cx - 7, g - 15, cx - 5, g), p.rect(cx + 5, g - 15, cx + 7, g))), STEEL_DARK)
        c.put(c.mask(lambda p: (p.ellipse(tx, g - 27, 17, 2), p.ellipse(tx, g - 3, 9, 1.5))), GOLD_DARK)
        c.put(c.mask(lambda p: (p.ellipse(tx, g - 27, 6, 1.5), p.poly([(tx - 4, g - 35), (tx + 4, g - 35), (tx + 3, g - 28), (tx - 3, g - 28)]), p.ring(tx + 5, g - 32, 2.5, 1))), CREAM)
        c.put(c.mask(lambda p: p.ellipse(tx, g - 35, 3.5, 1.2)), WOOD_DARK)
    c.put(c.mask(box(x0, g - 4, x1, g)), STONE_DARK, 0.5)


# The two spouts on each side discharge into the rear and front of the basin.
# (start x, start y, end x, end y, arc height, depth).
FOUNDER_JETS = (
    (1381, 545, 1333, 575, 21, 0),
    (1499, 545, 1547, 575, 21, 0),
    (1378, 557, 1306, 586, 25, 1),
    (1502, 557, 1574, 586, 25, 1),
)
FOUNDER_ROWS = [("idle", 10, 80)]
# Draw just the moving water in this window. The statue and stone are static.
FOUNDER_WATER_FRAME = (1280, 520, 1600, RIM)


def _founder_sculpture(c, cx, top):
    """Draw the gilt figure in a tailored suit, looking east and up."""
    edge = (91, 59, 31)
    shade = (135, 94, 43)
    middle = (190, 137, 57)
    gold = (218, 169, 77)
    light = (247, 211, 127)
    shine = (255, 233, 170)

    def pts(points):
        return [(cx + x, top + y) for x, y in points]

    def poly(points, colour):
        c.put(c.mask(lambda p: p.poly(pts(points))), colour)

    def line(points, width, colour):
        c.put(c.mask(lambda p: p.line(pts(points), width)), colour)

    def oval(x, y, rx, ry, colour):
        c.put(c.mask(lambda p: p.ellipse(cx + x, top + y, rx, ry)), colour)

    # Rear leg and shoe. The front leg carries the figure's weight.
    poly([(-17, -84), (5, -84), (1, -45), (-5, -7), (4, -3),
          (4, 0), (-26, 0), (-27, -5), (-22, -14), (-20, -46)], edge)
    poly([(-16, -81), (1, -80), (-3, -46), (-9, -12), (-20, -13),
          (-17, -47)], middle)
    poly([(-16, -79), (-9, -80), (-12, -46), (-17, -15), (-20, -15)], light)
    line([(-25, -4), (-12, -4), (0, -2)], 1.5, gold)
    poly([(1, -87), (24, -83), (23, -43), (20, -10), (29, -5),
          (31, -2), (30, 0), (4, 0), (0, -4), (5, -12), (3, -43)], edge)
    poly([(4, -82), (20, -81), (19, -43), (16, -13), (7, -12), (7, -44)], gold)
    poly([(14, -82), (20, -81), (19, -43), (16, -13), (13, -13), (15, -46)], shade)
    line([(7, -76), (9, -45), (8, -16)], 2, light)
    poly([(6, -10), (18, -10), (26, -5), (28, -3), (4, -3)], middle)
    line([(7, -9), (17, -8), (23, -5)], 1.3, light)

    # Far arm. The hand holds the handle of the briefcase.
    poly([(18, -153), (29, -150), (35, -137), (39, -115), (41, -99),
          (30, -96), (25, -115), (19, -136)], edge)
    poly([(23, -151), (30, -143), (34, -119), (38, -101), (31, -101),
          (26, -119), (23, -136)], middle)
    line([(29, -142), (31, -124), (35, -105)], 2, gold)
    poly([(29, -104), (39, -106), (41, -100), (31, -98)], light)
    line([(35, -95), (35, -102), (44, -102), (48, -96)], 3.5, edge)
    line([(35, -97), (36, -101), (43, -101), (46, -97)], 1.2, light)
    oval(36, -99, 5, 5, gold)
    line([(38, -100), (40, -97)], 1, shade)
    # Briefcase: a front panel, side face, flap and two clasps.
    poly([(23, -95), (53, -98), (59, -93), (59, -66), (26, -63), (21, -68)], edge)
    poly([(25, -93), (51, -95), (52, -68), (24, -66)], middle)
    poly([(52, -95), (57, -92), (57, -68), (53, -68)], shade)
    poly([(25, -92), (51, -94), (51, -85), (38, -81), (24, -83)], gold)
    line([(25, -92), (50, -94)], 1.4, light)
    line([(25, -83), (38, -81), (51, -85)], 1.3, edge)
    for x, y in [(30, -82), (45, -84)]:
        poly([(x-2, y-2), (x+2, y-2), (x+2, y+3), (x-2, y+3)], shine)

    # Coat silhouette and its separate front panels.
    poly([(-10, -162), (8, -163), (26, -154), (30, -145), (23, -122),
          (23, -100), (29, -77), (11, -72), (0, -79), (-10, -72),
          (-28, -76), (-23, -108), (-27, -141), (-23, -153)], edge)
    poly([(-10, -159), (4, -159), (24, -151), (25, -142), (19, -120),
          (20, -100), (25, -80), (12, -76), (0, -82), (-11, -76),
          (-24, -79), (-19, -108), (-23, -142), (-20, -151)], gold)
    poly([(10, -153), (24, -151), (25, -142), (19, -120), (20, -100),
          (25, -80), (12, -76), (4, -105)], middle)
    poly([(-20, -151), (-10, -157), (-7, -143), (-12, -118),
          (-16, -91), (-24, -81), (-19, -108), (-23, -142)], light)
    # Collar, tie and angular lapels.
    poly([(-10, -158), (8, -160), (12, -145), (1, -117), (-11, -145)], shade)
    poly([(-8, -156), (7, -158), (9, -146), (1, -125), (-8, -146)], shine)
    poly([(-2, -149), (3, -150), (5, -146), (3, -142), (5, -129),
          (1, -124), (-3, -129), (0, -142), (-4, -146)], shade)
    poly([(-10, -158), (-20, -151), (-13, -143), (-17, -138), (0, -116), (-7, -145)], light)
    poly([(8, -160), (19, -152), (14, -144), (18, -140), (1, -116), (10, -146)], gold)
    line([(-17, -138), (0, -116), (1, -96), (0, -83)], 1.3, shade)
    line([(18, -140), (1, -116)], 1.3, edge)
    for y in (-111, -100, -90):
        oval(2, y, 1.7, 1.7, shade)
        oval(1.5, y-0.4, 0.6, 0.6, shine)
    line([(14, -108), (21, -109)], 2.2, edge)
    line([(14, -110), (21, -111)], 1.4, light)
    # Bent near arm with a hand on the lapel.
    poly([(-22, -152), (-30, -147), (-35, -132), (-39, -116), (-32, -108),
          (-20, -110), (-6, -131), (-13, -139), (-25, -125), (-24, -140)], edge)
    poly([(-23, -149), (-28, -144), (-32, -130), (-35, -117), (-31, -112),
          (-22, -114), (-10, -132), (-14, -135), (-26, -121), (-25, -139)], middle)
    poly([(-24, -148), (-28, -144), (-31, -131), (-34, -119), (-30, -116),
          (-24, -119), (-13, -133), (-15, -135), (-28, -125)], light)
    line([(-29, -119), (-26, -115), (-20, -120)], 1.5, shade)
    poly([(-14, -135), (-9, -139), (-3, -132), (-9, -127)], shine)
    poly([(-8, -139), (-3, -145), (2, -144), (4, -141), (1, -136),
          (-3, -132), (-8, -133)], gold)
    line([(-5, -138), (-1, -141), (2, -141)], 1.1, shade)
    line([(-5, -135), (-1, -138)], 1.1, light)

    # Neck, face and swept-back hair. The nose and brow point up and east.
    poly([(-8, -177), (8, -178), (10, -161), (3, -153), (-8, -160)], edge)
    poly([(-7, -176), (7, -176), (8, -162), (2, -156), (-6, -162)], middle)
    line([(-6, -173), (-5, -163), (1, -159)], 2, light)
    poly([(-15, -193), (-11, -204), (0, -208), (12, -205), (19, -198),
          (20, -191), (26, -185), (24, -182), (20, -181), (20, -174),
          (15, -168), (4, -167), (-6, -173), (-11, -181), (-16, -185)], edge)
    poly([(-12, -192), (-9, -202), (1, -205), (11, -202), (16, -197),
          (17, -190), (23, -185), (19, -184), (17, -181), (17, -175),
          (13, -171), (5, -170), (-4, -175), (-9, -183)], gold)
    poly([(-9, -198), (0, -204), (10, -201), (14, -194), (9, -189),
          (12, -183), (6, -178), (-3, -179), (-9, -185)], light)
    poly([(17, -181), (17, -175), (13, -171), (5, -170), (0, -174),
          (10, -176), (12, -181)], middle)
    oval(-8, -185, 4.5, 5.5, middle)
    line([(-9, -188), (-6, -187), (-7, -183)], 1.3, light)
    line([(10, -192), (14, -194), (17, -194)], 1.8, shade)
    line([(11, -190), (15, -191)], 1.5, edge)
    line([(16, -190), (19, -185), (22, -185)], 1.2, shine)
    line([(12, -179), (16, -180), (18, -180)], 1.2, shade)
    line([(9, -173), (14, -174)], 1.1, light)
    # Hair has sculpted ridges, not a separate hat.
    poly([(-15, -183), (-18, -193), (-15, -203), (-7, -209), (4, -211),
          (16, -207), (20, -201), (16, -197), (11, -200), (3, -199),
          (-5, -195), (-8, -187), (-11, -187), (-11, -182)], shade)
    poly([(-15, -194), (-13, -202), (-6, -207), (4, -208), (14, -205),
          (17, -201), (10, -203), (0, -202), (-8, -198), (-11, -190)], middle)
    line([(-12, -198), (-6, -204), (3, -206), (12, -204)], 1.7, gold)
    line([(-10, -194), (-4, -200), (4, -202), (12, -201)], 1.2, gold)


def founder_statue(c, k):
    """Draw the static statue, pedestal and stone basin in room coordinates."""
    g, cx = PLAZA_FLOOR, 1440
    # Rear of the pool. The front rim has its walk surface at y 592.
    c.put(c.mask(lambda p: p.ellipse(cx, RIM - 10, 160, 32)), STONE_DARK)
    c.put(c.mask(lambda p: p.ellipse(cx, RIM - 12, 160, 29)), STONE_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(cx, RIM - 10, 150, 23)), (65, 84, 105))
    pool = c.mask(lambda p: p.ellipse(cx, RIM - 6, 145, 19))
    c.paint(pool, c.ramp([(RIM - 25, (65, 119, 159)),
                          (RIM, (118, 193, 215))]))
    c.put(pool * c.mask(lambda p: p.line([(1302, 582), (1334, 572),
                                          (1363, 570)], 1.6)), (196, 230, 236), 0.55)
    c.put(pool * c.mask(lambda p: p.line([(1517, 570), (1547, 573),
                                          (1578, 583)], 1.6)), (196, 230, 236), 0.55)
    # The pedestal uses the existing 112-unit walk span.
    c.put(c.mask(box(1384, PEDESTAL, 1496, RIM)), STONE_DARK)
    body = c.mask(box(1389, PEDESTAL + 9, 1491, RIM - 7))
    c.paint(body, c.ramp([(PEDESTAL + 8, STONE_LIGHT), (RIM, STONE)]))
    c.tone(body * np.clip((c.x - cx) / 56, -1, 1), -0.12)
    c.put(c.mask(box(1384, PEDESTAL, 1496, PEDESTAL + 4)), STONE_LIGHT)
    c.put(c.mask(box(1384, PEDESTAL + 4, 1496, PEDESTAL + 9)), STONE)
    c.put(c.mask(box(1387, PEDESTAL + 9, 1493, PEDESTAL + 12)), STONE_DARK)
    c.put(c.mask(box(1384, RIM - 9, 1496, RIM - 5)), STONE_LIGHT)
    c.put(c.mask(box(1384, RIM - 5, 1496, RIM)), STONE)
    # Recessed bronze plaque. Its inscription is a separate room sign.
    c.put(c.mask(box(1409, 547, 1471, 579)), (93, 77, 72))
    c.put(c.mask(box(1411, 549, 1469, 577)), GOLD_DARK)
    plaque = c.mask(box(1414, 552, 1466, 574))
    c.paint(plaque, c.ramp([(552, GOLD_LIGHT), (574, (181, 130, 55))]))
    for x in (1416, 1464):
        for y in (554, 572):
            c.put(c.mask(lambda p: p.ellipse(x, y, 1.0)), GOLD_DARK)
    # The plaque has a raised rising-chart emblem, not more writing.
    c.put(c.mask(lambda p: [p.rect(1428 + i * 7, 569 - h, 1433 + i * 7, 569)
                            for i, h in enumerate((5, 9, 14, 18))]), GOLD_DARK)
    # The nozzles extend from the pedestal wall. The water starts at each lip.
    for sx, sy, _ex, _ey, _h, depth in FOUNDER_JETS:
        side = -1 if sx < cx else 1
        radius = 4 if depth else 3
        c.put(c.mask(lambda p: p.line([(sx - side * 12, sy + 2), (sx, sy)], radius * 2)), GOLD_DARK)
        c.put(c.mask(lambda p: p.line([(sx - side * 10, sy), (sx, sy - 1)], radius)), GOLD)
        c.put(c.mask(lambda p: p.ellipse(sx, sy, radius, radius + 1)), GOLD_LIGHT)
        c.put(c.mask(lambda p: p.ellipse(sx, sy, radius - 1.5, radius - 0.5)), (69, 63, 59))
    _founder_sculpture(c, cx, PEDESTAL)
    # Front wall, with a flush top lip at the collision surface.
    front = c.mask(box(1280, RIM, 1600, g))
    c.paint(front, c.ramp([(RIM, STONE), (RIM + 8, (178, 163, 160)),
                           (g - 6, (156, 140, 139)), (g, STONE_DARK)]))
    c.put(c.mask(box(1280, RIM, 1600, RIM + 5)), STONE_LIGHT)
    c.put(c.mask(box(1280, RIM + 5, 1600, RIM + 10)), STONE)
    c.put(c.mask(box(1280, RIM + 10, 1600, RIM + 12)), STONE_DARK)
    for x in range(1293, 1560, 50):
        c.put(c.mask(box(x, RIM + 15, x + 40, g - 9)), STONE_DARK, 0.65)
        c.put(c.mask(box(x + 2, RIM + 17, x + 38, g - 11)), STONE, 0.8)
        c.put(c.mask(box(x + 3, RIM + 18, x + 37, RIM + 20)), STONE_LIGHT, 0.55)
    c.put(c.mask(box(1280, g - 7, 1600, g - 4)), STONE_LIGHT)
    c.put(c.mask(box(1280, g - 4, 1600, g)), STONE_DARK)


def _founder_water(phase, px):
    """Paint four continuous jets, travelling highlights and expanding ripples."""
    x0, y0, x1, y1 = FOUNDER_WATER_FRAME
    c = Canvas("founder_water", x1 - x0, y1 - y0, origin=(x0, y0), ppu=px)
    for j, (sx, sy, ex, ey, height, depth) in enumerate(FOUNDER_JETS):
        def point(t):
            # A ballistic arc with a fixed outlet and landing point.
            return (sx + (ex - sx) * t,
                    sy + (ey - sy) * t - 4 * height * t * (1 - t))

        samples = [point(t / 28) for t in range(29)]
        width = 2.8 if depth else 1.9
        c.put(c.mask(lambda p: p.line(samples, width + 1.0)), (65, 134, 177), 0.82)
        c.put(c.mask(lambda p: p.line(samples, width)), (147, 210, 234), 0.88)
        # Flow travels from the spout to the basin. Stagger the four jets.
        travel = (phase + j * 0.19) % 1.0
        for i in range(3):
            t = (travel + i / 3) % 1.0
            t1 = min(1.0, t + 0.10)
            seg = [point(t + (t1 - t) * k / 5) for k in range(6)]
            c.put(c.mask(lambda p: p.line(seg, width * 0.62)), (226, 250, 255), 0.92)
        # Splashes and concentric ripples are born and fade in place.
        for i in range(2):
            t = (travel + 0.5 * i) % 1.0
            rx = 2.0 + 10.0 * t
            ry = 0.7 + 2.0 * t
            rim = [(ex + rx * math.cos(a * math.tau / 32),
                    ey + ry * math.sin(a * math.tau / 32)) for a in range(33)]
            c.put(c.mask(lambda p: p.line(rim, 0.9)), (217, 248, 250), 0.75 * (1 - t))
        for i in range(4):
            t = (travel + i / 4) % 1.0
            dx = (i - 1.5) * (2 + 5 * t)
            dy = 12 * t * (1 - t)
            c.put(c.mask(lambda p: p.ellipse(ex + dx, ey - dy, 0.8, 1.3)),
                  (228, 250, 255), 0.8 * (1 - t))
    return c.image()


def _publish_founder(out_dir, **opts):
    """Publish a short baked loop for the flowing water, with fixed stone art."""
    del opts
    name = "business_founder_statue"
    piece = PIECES[name]
    fw, fh = frame_size(piece)
    x0, y0, _, _ = piece.frame
    wx, wy, _, _ = FOUNDER_WATER_FRAME
    offset = (int((wx - x0) * piece.px), int((wy - y0) * piece.px))
    # Reuse one rendered statue. Only the much smaller water window is redrawn.
    static = draw(name, piece, PAL)

    def render_frame(anim, i, n):
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        frame = static.copy()
        frame.alpha_composite(_founder_water(i / n, piece.px), offset)
        return frame

    def frame_meta(anim, i, n):
        return {"anchors": {"foot": {"x": fw / 2, "y": float(fh)}},
                "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

    outputs = build_sheet(target=name, rows=FOUNDER_ROWS, render_fn=render_frame,
                          out_dir=Path(out_dir), frame_size=(fw, fh),
                          frame_meta_fn=frame_meta, auto_crop=False,
                          actor_metadata=TARGETS[name]["actor_metadata"])
    return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet",
                                     "yaml", "ron", "actor", "preview")]


def picket_line(c, k):
    """The picket line of the clerks' union: a sawhorse barricade, placards
    on sticks (blank faces: the words are the room's signs), a thermos and a
    stack of leaflets on a crate, a brazier for the cold mornings."""
    g = PLAZA_FLOOR
    # The sawhorse.
    for x in (1730, 1990):
        c.put(c.mask(lambda p: (p.line([(x - 14, g), (x, g - 40)], 4), p.line([(x + 14, g), (x, g - 40)], 4))), WOOD_DARK)
    c.put(c.mask(lambda p: [p.line([(x - 10, g - 9), (x + 10, g - 9)], 3) for x in (1730, 1990)]), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.line([(x - 12, g - 2), (x, g - 40)], 1.2) for x in (1730, 1990)]), WOOD_LIGHT)
    bar = c.mask(box(1716, g - 46, 2004, g - 34))
    c.put(bar, CREAM)
    c.put(bar * c.mask(lambda p: [p.poly([(x, g - 34), (x + 14, g - 34), (x + 26, g - 46), (x + 12, g - 46)]) for x in np.arange(1700, 2010, 28)]), RED)
    c.put(c.mask(box(1716, g - 35, 2004, g - 34)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, g - 40, 1.7) for x in (1730, 1990)]), STEEL_DARK)
    # The placards on their sticks, leaned and planted.
    rng = c.rand("placards")
    for x, lean, colour in ((1760, -4, CREAM), (1830, 3, (240, 214, 120)), (1900, -2, CREAM), (1960, 5, (214, 226, 236))):
        c.put(c.mask(lambda p: p.line([(x, g), (x + lean, g - 96)], 3)), WOOD)
        face = c.mask(lambda p: p.poly([(x + lean - 26, g - 140), (x + lean + 26, g - 138), (x + lean + 24, g - 92), (x + lean - 28, g - 94)]))
        c.put(face, WOOD_DARK)
        inset = c.mask(lambda p: p.poly([(x + lean - 24, g - 138), (x + lean + 24, g - 136), (x + lean + 22, g - 94), (x + lean - 26, g - 96)]))
        c.put(inset, colour)
        c.put(c.mask(lambda p: p.line([(x, g - 92), (x, g - 4)], 0.9)), WOOD_LIGHT)
        c.tone(face * (c.noise(("placard", x), 3, 3, 2) - 0.5), 0.12)
        c.put(face * c.mask(lambda p: [p.rect(x + lean - 18, y, x + lean + rng.uniform(4, 18), y + 3) for y in (g - 128, g - 118, g - 108)]), RED, 0.85)
    # The crate with the leaflets and the thermos.
    c.put(c.mask(box(2010, g - 30, 2050, g)), WOOD)
    c.put(c.mask(lambda p: [p.rect(2010, y, 2050, y + 1.5) for y in (g - 20, g - 10)]), WOOD_DARK)
    stack_of_paper(c, 2024, g - 30, 4, w=16, tag="leaflets")
    c.put(c.mask(lambda p: [p.rect(x, g - 30, x + 4, g) for x in (2010, 2046)]), WOOD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1) for x in (2012, 2048) for y in (g - 25, g - 5)]), STEEL_LIGHT)
    c.put(c.mask(box(2038, g - 51, 2049, g - 30)), WINE_DARK)
    c.put(c.mask(box(2040, g - 49, 2047, g - 32)), RED)
    c.put(c.mask(box(2038, g - 52, 2049, g - 48)), STEEL_LIGHT)
    c.put(c.mask(box(2040, g - 36, 2047, g - 34)), GOLD_LIGHT)
    # An enamel mug sits on the crate beside the handbills.
    c.put(c.mask(lambda p: (p.rect(2030, g - 36, 2036, g - 30), p.ring(2037, g - 33, 2, 0.9))), CREAM)
    c.put(c.mask(lambda p: p.ellipse(2033, g - 36, 3, 1)), WOOD_DARK)


def college_front(c, k):
    """The portico of Capital Business College: a pediment with a tie in it
    over six columns, banners, tall lit windows, and the doorway of bronze
    doors (x 2276 to 2332) at the top of no steps: the plaza is level."""
    g = PLAZA_FLOOR
    x0, x1 = 2080, 2528
    _plaza_ashlar(c, k, x0, 240, x1, g, "college")
    cornice(c, x0 + 6, x1 - 6, 248, depth=8)
    c.put(c.mask(box(x0, 478, x1, 484)), STONE_LIGHT)
    c.put(c.mask(box(x0, g - 12, x1, g)), STONE_DARK)
    for x in (2100, 2440):
        c.put(c.mask(lambda p: p.arch(x - 6, 292, x + 66, 474)), STONE_DARK)
        c.put(c.mask(lambda p: p.arch(x - 3, 296, x + 63, 473)), STONE_LIGHT)
        window(c, x, 300, x + 60, 470, lit=True, arch=True)
        c.put(c.mask(lambda p: [p.rect(x, y, x + 60, y + 1.6) for y in (350, 390, 430)]), GOLD_DARK)
        c.put(c.mask(box(x - 7, 494, x + 67, 605)), STONE_DARK)
        window(c, x, 500, x + 60, 600, lit=True)
        c.put(c.mask(box(x - 9, 601, x + 69, 606)), STONE_LIGHT)
    # The pediment.
    ped = c.mask(lambda p: p.poly([(2150, 230), (2458, 230), (2304, 150)]))
    c.put(ped, STONE)
    c.put(c.mask(lambda p: p.poly([(2168, 224), (2440, 224), (2304, 160)])), scale(STONE, 0.86))
    c.put(c.mask(lambda p: p.poly([(2297, 178), (2311, 178), (2309, 186), (2316, 214), (2304, 222), (2292, 214), (2299, 186)])), GOLD)
    # A carved border and paired laurel sprays surround the existing tie relief.
    c.put(c.mask(lambda p: p.line([(2152, 229), (2304, 151), (2456, 229)], 4)), STONE_LIGHT)
    c.put(c.mask(lambda p: p.line([(2172, 225), (2304, 161), (2436, 225)], 2)), STONE_DARK)
    for side in (-1, 1):
        c.put(c.mask(lambda p: p.line([(2304 + side * 18, 214), (2304 + side * 33, 213), (2304 + side * 52, 201)], 1.8)), GOLD_DARK)
        c.put(c.mask(lambda p: [p.ellipse(2304 + side * (24 + i * 6), 210 - i * 2, 2.6, 4.5) for i in range(5)]), GOLD)
    cornice(c, 2150, 2458, 240)
    # The porch: its ceiling in shade, the columns, the doorway.
    c.put(c.mask(box(2160, 250, 2448, g)), scale(STONE, 0.66))
    # The upper central bay holds a tall, framed office window above the entrance.
    c.put(c.mask(lambda p: p.arch(2273, 285, 2335, 424)), STONE_DARK)
    c.put(c.mask(lambda p: p.arch(2277, 289, 2331, 422)), STONE_LIGHT)
    window(c, 2281, 293, 2327, 418, lit=False, arch=True)
    c.put(c.mask(lambda p: [p.rect(2281, y, 2327, y + 1.5) for y in (338, 378)]), GOLD_DARK)
    c.put(c.mask(box(2269, 418, 2339, 424)), STONE_LIGHT)
    # Tall recessed wall panels distinguish the porch from the columns.
    for x in (2193, 2245, 2343, 2395):
        c.put(c.mask(box(x, 265, x + 42, g - 12)), STONE_DARK)
        c.put(c.mask(box(x + 3, 269, x + 39, g - 16)), (145, 132, 132))
        c.put(c.mask(box(x + 5, 271, x + 37, g - 18)), (152, 140, 137))
    for x in (2172, 2228, 2380, 2436):
        column(c, x, 250, g, w=18)
        c.put(c.mask(box(x - 14, 251, x + 14, 255)), STONE_DARK)
        c.put(c.mask(box(x - 13, g - 10, x + 13, g - 7)), STONE_LIGHT)
    # The doorway: a frame of stone round the bronze doors that the game
    # draws in it, and a fanlight over it.
    c.put(c.mask(box(DOORWAY[0] - 12, g - 128, DOORWAY[1] + 12, g)), STONE_LIGHT)
    c.put(c.mask(box(DOORWAY[0] - 4, g - 112, DOORWAY[1] + 4, g)), (30, 24, 30))
    fan = c.mask(lambda p: p.ellipse((DOORWAY[0] + DOORWAY[1]) / 2, g - 112, 30, 14))
    c.put(fan * c.mask(box(DOORWAY[0] - 6, g - 130, DOORWAY[1] + 6, g - 112)), LAMP)
    # Nested half-ellipses make the fanlight without painting the doorway.
    fan_top = g - 112
    for rx, ry, colour in ((44, 37, STONE_DARK), (40, 33, STONE_LIGHT),
                           (35, 28, GOLD_DARK), (31, 25, LAMP)):
        upper = c.mask(lambda p: p.ellipse(2304, fan_top, rx, ry))
        c.put(upper * c.mask(box(2304 - rx - 1, fan_top - ry - 1, 2304 + rx + 1, fan_top)), colour)
    c.put(c.mask(lambda p: [p.line([(2304, fan_top - 1), (2304 + 29 * math.cos(a), fan_top - 1 + 23 * math.sin(a))], 1.5) for a in np.linspace(math.pi, 2 * math.pi, 7)]), GOLD_DARK)
    # Wall-mounted brass lanterns flank the unobstructed doorway.
    for x in (2250, 2358):
        c.put(c.mask(lambda p: (p.rect(x - 4, g - 96, x + 4, g - 68), p.line([(x, g - 94), (x, g - 101)], 2))), GOLD_DARK)
        c.put(c.mask(lambda p: p.poly([(x - 7, g - 93), (x + 7, g - 93), (x + 4, g - 73), (x - 4, g - 73)])), GOLD_DARK)
        c.put(c.mask(lambda p: p.poly([(x - 4, g - 90), (x + 4, g - 90), (x + 2, g - 76), (x - 2, g - 76)])), LAMP)
        c.put(c.mask(box(x - 8, g - 95, x + 8, g - 92)), GOLD_LIGHT)
    banner(c, 2200, 270, 420)
    banner(c, 2408, 270, 420)
    c.light(c.mask(lambda p: p.ellipse(2304, g - 60, 70, 60), blur=14), LAMP, 0.2)


# ---------------------------------------------------------------------------
# Records & Processing
# ---------------------------------------------------------------------------


def records_conveyor(c, k):
    """A steel roller conveyor carrying bundled forms to the stamp press."""
    g = RECORDS_FLOOR
    x0, x1 = 170, 1170
    # Keep the belt and support feet at their authored heights. Recess the
    # rollers between two continuous frame rails, rather than floating them.
    c.put(c.mask(box(x0, g - 34, x1, g - 18)), STEEL_DARK)
    c.put(c.mask(box(x0 + 3, g - 31, x1 - 3, g - 23)), (29, 27, 34))
    c.put(c.mask(lambda p: [p.ellipse(x, g - 27, 5.5, 5.5)
                           for x in np.arange(x0 + 10, x1 - 4, 25)]), STEEL)
    c.put(c.mask(lambda p: [p.ellipse(x, g - 28, 2, 2)
                           for x in np.arange(x0 + 10, x1 - 4, 25)]), STEEL_LIGHT)
    c.put(c.mask(box(x0, g - 34, x1, g - 32)), STEEL_LIGHT)
    c.put(c.mask(box(x0, g - 23, x1, g - 18)), STEEL)
    hazard_stripe(c, x0, x1, g - 22, g - 18)
    # Braced legs and footplates. The motor and gearbox are tucked below
    # the belt, without occupying the form-transport surface.
    legs = list(np.arange(x0 + 20, x1 - 5, 120))
    c.put(c.mask(lambda p: [p.rect(x - 2, g - 18, x + 6, g - 2) for x in legs]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.rect(x, g - 17, x + 2, g - 3) for x in legs]), STEEL_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x - 6, g - 3, x + 10, g) for x in legs]), STEEL)
    c.put(c.mask(lambda p: [p.line([(x + 5, g - 7), (x + 20, g - 18)], 3) for x in legs]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, g - 20, 1.2, 1.2) for x in np.arange(x0 + 8, x1 - 5, 47)]), STEEL_LIGHT)
    c.put(c.mask(box(x1 - 73, g - 18, x1 - 13, g - 4)), STEEL_DARK)
    c.put(c.mask(box(x1 - 68, g - 16, x1 - 35, g - 6)), STEEL)
    c.put(c.mask(lambda p: [p.rect(x, g - 15, x + 1.4, g - 7) for x in range(x1 - 65, x1 - 36, 5)]), STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(x1 - 23, g - 11, 8, 7)), STEEL)
    c.put(c.mask(lambda p: p.ellipse(x1 - 23, g - 11, 3, 3)), GOLD_DARK)


#: The line moves by one pitch, stops, and the press comes down on the form
#: that is under it. A form is under the press each time the line stops.
FORM_PITCH = 125.0
PRESS_X = 710


def _line_step(t):
    u = min(1.0, t / 0.46)
    return u * u * (3 - 2 * u)


def _press_down(t):
    if t < 0.56:
        return 0.0
    if t < 0.64:
        return ((t - 0.56) / 0.08) ** 2
    return 1.0 if t < 0.72 else max(0.0, 1.0 - (t - 0.72) / 0.22)


def records_forms(c, _k, t):
    """The forms on the line. Each one past the press has its red tick."""
    g = RECORDS_FLOOR
    turn = FORM_PITCH * _line_step(t) / 5.5
    c.put(c.mask(lambda p: [p.ellipse(x + 3 * math.cos(turn), g - 27 + 3 * math.sin(turn), 1.8, 1.8) for x in np.arange(180, 1166, 25)]), STEEL_LIGHT)
    for n in range(-5, 5):
        x = PRESS_X + FORM_PITCH * (n - 1 + _line_step(t))
        if not 186 < x < 1156:
            continue
        # The forms repeat with the pitch, so the last frame meets the first.
        stack_of_paper(c, x, g - 34, 3, w=30, tag="form")
        # Form 0 comes under the press with this step, and the press comes down.
        if n > 0 or (n == 0 and t > 0.62):
            c.put(c.mask(lambda p: p.line([(x - 9, g - 46), (x - 3, g - 43), (x + 9, g - 49)], 2.4)), RED)


def stamp_ram(c, _k, t):
    """The ram of the press and its stamp."""
    g, cx = RECORDS_FLOOR, PRESS_X
    dark, y = (46, 42, 53), 52.0 * _press_down(t)
    c.put(c.mask(box(cx - 10, 752, cx + 10, 802 + y)), STEEL)
    c.put(c.mask(box(cx - 7, 752, cx - 2, 802 + y)), STEEL_LIGHT)
    c.put(c.mask(box(cx - 28, 745, cx + 28, 758)), STEEL_DARK)
    c.put(c.mask(box(cx - 17, 792 + y, cx + 17, 804 + y)), dark)
    at = lambda pts: [(cx + a, b + y) for a, b in pts]
    c.put(c.mask(lambda p: p.poly(at([(-48, 850), (-48, 822), (-37, 808), (-17, 800), (17, 800), (37, 808), (48, 822), (48, 850)]))), WINE_DARK)
    c.put(c.mask(lambda p: p.poly(at([(-43, 847), (-43, 823), (-34, 812), (-16, 805), (16, 805), (34, 812), (43, 823), (43, 847)]))), RED)
    c.put(c.mask(lambda p: p.line(at([(-42, 823), (-33, 813), (-15, 807)]), 2)), (228, 112, 108))
    c.put(c.mask(box(cx - 50, 846 + y, cx + 50, 854 + y)), dark)
    c.put(c.mask(box(cx - 46, 854 + y, cx + 46, 864 + y)), (45, 37, 42))


def stamp_press(c, k):
    """The APPROVED press: cast frame, guided hydraulic ram and rubber stamp."""
    g = RECORDS_FLOOR
    cx = 710
    dark = (46, 42, 53)
    cast = (93, 88, 108)
    edge = (156, 151, 169)
    # The two posts straddle the conveyor, and retain their original spans.
    c.put(c.mask(lambda p: [p.rect(x, 660, x + 24, g - 22) for x in (600, 800)]), dark)
    c.put(c.mask(lambda p: [p.rect(x + 3, 666, x + 21, g - 22) for x in (600, 800)]), cast)
    c.put(c.mask(lambda p: [p.rect(x + 4, 700, x + 7, g - 25) for x in (600, 800)]), edge)
    c.put(c.mask(lambda p: [p.rect(x + 12, 716, x + 19, g - 34) for x in (600, 800)]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.rect(x - 6, g - 30, x + 30, g - 22) for x in (600, 800)]), dark)
    c.put(c.mask(lambda p: [p.rect(x - 4, g - 30, x + 28, g - 27) for x in (600, 800)]), edge)
    # Heavy cast crown with a recessed inspection plate and removable cover.
    crown = c.mask(lambda p: p.poly([(590, 698), (590, 646), (610, 625), (655, 613), (769, 613), (814, 625), (834, 646), (834, 698)]))
    c.put(crown, dark)
    c.put(c.mask(lambda p: p.poly([(595, 693), (595, 648), (613, 630), (656, 618), (768, 618), (811, 630), (829, 648), (829, 693)])), cast)
    c.put(c.mask(lambda p: p.line([(596, 648), (614, 632), (657, 620), (768, 620), (810, 632), (828, 648)], 2)), edge)
    c.put(c.mask(box(590, 692, 834, 702)), dark)
    c.put(c.mask(box(595, 693, 829, 696)), edge)
    c.put(c.mask(box(639, 637, 781, 682)), STEEL_DARK)
    c.put(c.mask(box(643, 640, 777, 678)), (124, 118, 138))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 3, 3) for x in (607, 817) for y in (653, 682)]), STEEL_LIGHT)
    # Gauge, ready lamp and a compact ventilation grille.
    c.put(c.mask(lambda p: p.ellipse(665, 659, 13, 13)), dark)
    c.put(c.mask(lambda p: p.ellipse(665, 659, 10, 10)), CREAM)
    c.put(c.mask(lambda p: (p.line([(665, 659), (670, 652)], 1.6), p.ellipse(665, 659, 2))), dark)
    c.put(c.mask(lambda p: [p.line([(665 + 7 * math.cos(a), 659 + 7 * math.sin(a)), (665 + 9 * math.cos(a), 659 + 9 * math.sin(a))], 1)
                           for a in (3.6, 4.3, 5.0, 5.7)]), STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(cx, 652, 11, 11)), dark)
    c.put(c.mask(lambda p: p.ellipse(cx, 652, 7, 7)), (90, 240, 140))
    c.light(c.mask(lambda p: p.ellipse(cx, 652, 16, 16), blur=5), (90, 240, 140), 0.3)
    c.put(c.mask(lambda p: [p.rect(740, y, 770, y + 2) for y in range(647, 673, 5)]), dark)
    # Cylinder housing, ram, packing gland, and a connected pressure pipe.
    c.put(c.mask(lambda p: p.line([(768, 682), (768, 712), (736, 712), (736, 734)], 7)), dark)
    c.put(c.mask(lambda p: p.line([(768, 682), (768, 712), (736, 712), (736, 734)], 3)), GOLD_DARK)
    c.put(c.mask(box(cx - 27, 702, cx + 27, 752)), dark)
    c.put(c.mask(box(cx - 22, 705, cx + 22, 748)), cast)
    c.put(c.mask(box(cx - 18, 705, cx - 12, 748)), edge)
    # The ram moves, so it is a piece of its own (`stamp_ram`).


SHREDDER_ROWS = [("idle", 8, 90)]
SHREDDER_MOTION_FRAME = (1264, 878, 1456, 1088)


def _shredder_static(c):
    """Draw the fixed shredder body, pit and hopper casing."""
    g = RECORDS_FLOOR
    x0, x1 = PIT
    bottom = 1072
    # The pit: lined steel walls, a shadowed throat and lip plates flush with the floor.
    shell = c.mask(box(x0, g, x1, bottom + 16))
    c.paint(shell, c.ramp([(g, (42, 38, 48)), (g + 18, (30, 26, 34)), (bottom + 12, (18, 16, 22))]))
    for xx in (x0 + 12, x1 - 14):
        c.put(c.mask(box(xx, g + 14, xx + 4, bottom + 8)), STEEL_LIGHT, 0.45)
    c.put(c.mask(box(x0 - 2, g, x1 + 2, g + 6)), STEEL_LIGHT)
    c.put(c.mask(box(x0, g + 6, x1, g + 11)), STEEL_DARK)
    c.put(c.mask(box(x0 + 12, g + 18, x1 - 12, g + 22)), (58, 52, 64), 0.85)
    c.put(c.mask(box(x0 + 12, bottom - 54, x1 - 12, bottom - 50)), (16, 14, 18), 0.9)
    hazard_stripe(c, x0 - 16, x0, g - 6, g + 60)
    hazard_stripe(c, x1, x1 + 16, g - 6, g + 60)
    for xx in (x0 - 10, x1 + 2):
        c.put(c.mask(box(xx, g + 8, xx + 8, g + 56)), STEEL_DARK)
        c.put(c.mask(box(xx + 1, g + 9, xx + 3, g + 55)), STEEL_LIGHT, 0.45)
    # Pipe and suspension.
    c.put(c.mask(box(1356, 812, 1364, 880)), STEEL_DARK)
    c.put(c.mask(box(1357, 812, 1360, 880)), STEEL_LIGHT, 0.35)
    c.put(c.mask(box(1332, 834, 1388, 842)), STEEL)
    c.put(c.mask(lambda p: [p.ellipse(x, 838, 2.0, 2.0) for x in (1340, 1380)]), STEEL_LIGHT)
    # Hopper shell: a blunt wedge with framed panels, chute throat and service hatch.
    hop = c.mask(lambda p: p.poly([(1294, 878), (1426, 878), (1412, 930), (1308, 930)]))
    c.put(hop, (138, 136, 148))
    c.tone(hop * np.clip((c.x - 1360) / 62, -1, 1), -0.24)
    c.put(c.mask(box(1294, 878, 1426, 884)), STEEL_LIGHT)
    c.put(c.mask(box(1298, 886, 1422, 890)), (84, 80, 92), 0.55)
    throat = c.mask(lambda p: p.poly([(1320, 930), (1400, 930), (1392, 946), (1328, 946)]))
    c.put(throat, (82, 78, 92))
    c.put(c.mask(box(1326, 944, 1394, 948)), STEEL_LIGHT, 0.35)
    side = c.mask(lambda p: p.poly([(1426, 878), (1444, 888), (1430, 938), (1412, 930)]))
    c.put(side, (110, 106, 118))
    c.put(c.mask(lambda p: p.poly([(1310, 892), (1378, 892), (1372, 918), (1316, 918)])), (150, 148, 160), 0.65)
    c.put(c.mask(lambda p: p.poly([(1386, 892), (1408, 892), (1402, 914), (1388, 914)])), (88, 84, 96), 0.8)
    for x, y in ((1316, 898), (1370, 898), (1319, 912), (1367, 912), (1392, 898), (1401, 909)):
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 1.6, 1.6)), STEEL_LIGHT)
    c.put(c.mask(box(1416, 888, 1426, 904)), (92, 90, 104))
    c.put(c.mask(box(1419, 891, 1423, 901)), RED, 0.6)
    c.put(c.mask(box(1414, 906, 1428, 910)), STEEL_DARK)
    for sx in (1311, 1405):
        c.put(c.mask(lambda p, sx=sx: p.poly([(sx, 930), (sx + 8, 930), (sx + 14, 948), (sx + 6, 948)])), STEEL_DARK)


def _draw_shredder_motion(c, phase):
    """Paint the moving shreds, cutter teeth and warning lamp on `c`."""
    g = RECORDS_FLOOR
    pit0, pit1 = PIT
    bottom = 1072
    # Feed strips emerging from the throat.
    drift = phase * 16.0
    for idx, x in enumerate(np.arange(1326, 1394, 8)):
        length = 10 + 6 * ((idx % 3) / 2)
        offset = (idx * 2.4 + drift) % 14.0
        top = 932 + offset
        c.put(c.mask(lambda p, x=x, top=top, length=length: p.rect(x, top, x + 2, min(946, top + length))), PAPER, 0.92)
        c.put(c.mask(lambda p, x=x, top=top, length=length: p.rect(x, top, x + 0.8, min(946, top + length))), (255, 252, 246), 0.7)
    # Counter-rotating cutter rows.
    for row, y in enumerate((bottom - 26, bottom - 10)):
        c.put(c.mask(box(pit0, y, pit1, y + 12)), STEEL_DARK)
        shift = (phase * 8.0 * (1 if row == 0 else -1)) % 8.0
        teeth = []
        for x in np.arange(pit0 - 8, pit1 + 8, 8):
            xx = x + shift
            teeth.append([(xx, y), (xx + 8, y), (xx + 4, y - 10)])
        c.put(c.mask(lambda p, teeth=teeth: [p.poly(t) for t in teeth]), STEEL_LIGHT)
        c.put(c.mask(lambda p, teeth=teeth: [p.line([t[0], t[2], t[1]], 1.2) for t in teeth]), (208, 206, 220), 0.45)
        for x in np.arange(pit0 + 14, pit1 - 8, 24):
            cx = x + ((phase * 24.0 * (1 if row == 0 else -1)) % 24.0)
            c.put(c.mask(lambda p, cx=cx, y=y: p.ellipse(cx, y + 6, 2.0, 2.0)), (130, 128, 146), 0.55)
    # Falling shredded paper in lanes.
    depth = bottom - (g + 30)
    for j in range(36):
        lane = (j * 17.0 + 11.0) % (pit1 - pit0 - 8)
        x = pit0 + 4 + lane + 2.2 * math.sin(math.tau * (phase + j * 0.113))
        y = g + 24 + ((j * 13.0 + phase * 170.0) % depth)
        h = 5.0 + (j % 5)
        tilt = 0.6 * math.sin(math.tau * (phase * 1.4 + j * 0.07))
        c.put(c.mask(lambda p, x=x, y=y, h=h, tilt=tilt: p.poly([(x, y), (x + 1.4, y + tilt), (x + 1.6, y + h + tilt), (x + 0.2, y + h)])), PAPER, 0.82)
    # A few curled confetti bits lower in the pit.
    for j in range(10):
        x = pit0 + 18 + (j * 11) % (pit1 - pit0 - 36)
        y = g + 82 + ((j * 19 + phase * 90.0) % (bottom - g - 130))
        c.put(c.mask(lambda p, x=x, y=y: p.line([(x, y), (x + 3, y + 1.4), (x + 5, y - 0.6)], 1.2)), PAPER_SHADE, 0.7)
    # Warning lamp pulse.
    lamp = 0.45 + 0.55 * max(0.0, math.sin(math.tau * phase))
    c.put(c.mask(lambda p: p.ellipse(1421, 896, 4.5, 4.5)), (255, 76, 76), 0.55 + lamp * 0.35)
    c.light(c.mask(lambda p: p.ellipse(1421, 896, 15, 15), blur=6), (255, 60, 60), 0.18 + lamp * 0.45)



def _shredder_motion(phase, px):
    """Return only the moving region of the shredder for baked animation."""
    x0, y0, x1, y1 = SHREDDER_MOTION_FRAME
    c = Canvas("shredder_motion", x1 - x0, y1 - y0, origin=(x0, y0), ppu=px)
    _draw_shredder_motion(c, phase)
    return c.image()


def shredder(c, k):
    """The shredder over its pit: a suspended hopper above animated cutters,
    with a warning lamp and falling paper shreds."""
    _shredder_static(c)
    _draw_shredder_motion(c, 0.0)


def records_desk(c, k):
    """The clerk's pedestal desk: two banks of drawers either side of a
    knee hole, a leather writing top and a brass rail at its feet."""
    g = DESK_WALK
    ink = scale(WOOD_DARK, 0.5)

    def grain(x0, y0, x1, y1, tag):
        rng = c.rand("desk", tag)
        for _ in range(max(2, int((y1 - y0) / 2.5))):
            y = rng.uniform(y0 + 1, y1 - 1)
            a = rng.uniform(x0, x1 - 8)
            b_ = min(x1, a + rng.uniform(8, 30))
            c.put(c.mask(lambda p: p.line([(a, y), ((a + b_) / 2, y + rng.uniform(-.6, .6)), (b_, y)], 0.6)), WOOD_DARK, 0.4)

    # The back panel in the knee hole, and the modesty board's two fields.
    solid(c, c.mask(box(618, g - 32, 702, g - 7)), scale(WOOD_DARK, 0.75), ink=ink)
    for x in (624, 662):
        solid(c, c.mask(box(x, g - 27, x + 34, g - 11)), scale(WOOD, 0.72), ink=ink, ink_width=0.5)
        grain(x + 2, g - 26, x + 32, g - 12, f"panel{x}")
    for n, x0 in enumerate((568, 698)):
        x1 = x0 + 54
        solid(c, c.mask(box(x0, g - 32, x1, g - 3)), WOOD, ink=ink)
        # A deep drawer under a shallow one, each with a cock bead and a pull.
        for y0, y1 in ((g - 30, g - 20), (g - 18, g - 5)):
            solid(c, c.mask(box(x0 + 4, y0, x1 - 4, y1)), WOOD_LIGHT, ink=ink, ink_width=0.6, light=0.18, shade=0.3)
            grain(x0 + 6, y0 + 1, x1 - 6, y1 - 1, f"drawer{x0}{y0}")
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - 1
            c.put(c.mask(lambda p: [p.ellipse(mx + s * 7, my, 1.8, 1.8) for s in (-1, 1)]), GOLD_DARK)
            c.put(c.mask(lambda p: p.line([(mx - 7, my), (mx - 5, my + 3), (mx + 5, my + 3), (mx + 7, my)], 1.8)), GOLD_DARK)
            c.put(c.mask(lambda p: p.line([(mx - 5, my + 2.4), (mx + 5, my + 2.4)], 0.8)), GOLD_LIGHT)
        # The keyhole of the drawer that is always locked.
        c.put(c.mask(lambda p: p.ellipse(x1 - 9, g - 26, 1.2, 1.6)), GOLD_LIGHT)
        c.put(c.mask(box(x1 - 9.4, g - 26, x1 - 8.6, g - 24)), ink)
        # Bracket feet.
        for s, fx in ((1, x0 - 1), (-1, x1 + 1)):
            solid(c, c.mask(lambda p: p.poly([(fx, g - 5), (fx + s * 13, g - 5), (fx + s * 8, g - 2.5), (fx + s * 6, g), (fx, g)])), WOOD_DARK, ink=ink, ink_width=0.5)
    # The top: a moulded edge, tooled green leather let into it.
    solid(c, c.mask(box(560, g - 38, 760, g - 32)), WOOD_LIGHT, ink=ink)
    c.put(c.mask(box(562, g - 34, 758, g - 33)), WOOD_DARK, 0.6)
    c.put(c.mask(box(592, g - 38, 728, g - 36.4)), (46, 92, 70))
    c.put(c.mask(lambda p: [p.rect(x, g - 38, x + 1.5, g - 36.4) for x in (592, 726.5)]), GOLD_LIGHT)


def records_lamp(c, _k):
    g = DESK_WALK
    # Banker's lamp, with brass stem, shade rim and a pull chain.
    c.put(c.mask(lambda p: (p.ellipse(662, g - 40, 10, 2.5), p.rect(660, g - 57, 664, g - 40))), GOLD_DARK)
    c.put(c.mask(lambda p: p.line([(662, g - 55), (662, g - 61)], 2)), GOLD_LIGHT)
    c.put(c.mask(lambda p: p.poly([(644, g - 54), (648, g - 63), (676, g - 63), (680, g - 54)])), (28, 72, 55))
    c.put(c.mask(lambda p: p.poly([(647, g - 56), (650, g - 61), (674, g - 61), (677, g - 56)])), (70, 150, 110))
    c.put(c.mask(box(644, g - 55, 680, g - 53)), GOLD_LIGHT)
    c.put(c.mask(lambda p: (p.line([(674, g - 54), (674, g - 45)], 0.9), p.ellipse(674, g - 45, 1.3))), GOLD_DARK)
    c.light(c.mask(lambda p: p.ellipse(662, g - 44, 25, 11), blur=6), LAMP, 0.23)


def records_pneumatic(c, _k):
    g = DESK_WALK
    # A sealed brass and glass pneumatic tube, capsule and latch.
    c.put(c.mask(box(820, 330, 836, g - 60)), GOLD_DARK)
    c.put(c.mask(box(823, 330, 833, g - 60)), GLASS_DARK)
    c.put(c.mask(box(824, 330, 827, g - 60)), GLASS)
    c.put(c.mask(lambda p: [p.rect(817, y, 839, y + 4) for y in (330, 352, 374)]), GOLD)
    c.put(c.mask(box(806, g - 66, 850, g - 20)), STEEL_DARK)
    c.put(c.mask(box(809, g - 63, 847, g - 23)), GOLD_DARK)
    c.put(c.mask(box(814, g - 58, 842, g - 30)), GLASS_DARK)
    c.put(c.mask(lambda p: (p.ellipse(828, g - 50, 6, 4), p.rect(822, g - 50, 834, g - 38), p.ellipse(828, g - 38, 6, 4))), GOLD)
    c.put(c.mask(box(822, g - 47, 834, g - 41)), PAPER)
    c.put(c.mask(box(816, g - 56, 818, g - 32)), GLASS, 0.65)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.5) for x in (811, 845) for y in (g - 60, g - 26)]), GOLD_LIGHT)
    c.put(c.mask(box(842, g - 48, 847, g - 40)), STEEL_LIGHT)
    c.put(c.mask(box(812, g - 20, 844, g)), STEEL_DARK)
    c.put(c.mask(box(815, g - 17, 841, g - 3)), STEEL)
    c.put(c.mask(lambda p: [p.rect(819, y, 837, y + 1.5) for y in range(g - 14, g - 4, 4)]), STEEL_DARK)



def records_tray(x, sheets, tag):
    def draw(c, _k):
        g = DESK_WALK
        stack_of_paper(c, x, g - 39, sheets, w=30, tag=tag)
        c.put(c.mask(lambda p: p.line([(x - 18, g - 48), (x - 18, g - 39), (x + 18, g - 39), (x + 18, g - 48)], 2)), STEEL_DARK)
        c.put(c.mask(box(x - 12, g - 41, x + 12, g - 38)), STEEL)

    return draw


# ---------------------------------------------------------------------------
def records_catwalk(c, left, right, y):
    """Draw a steel shelf with wall brackets."""
    c.put(c.mask(lambda p: [
        p.poly([(x, y + 10), (x + 27, y + 10), (x, y + 33)])
        for x in range(left + 12, right - 32, 64)
    ]), STEEL_DARK)
    railing(c, left + 4, right - 4, y, h=19, colour=GOLD)
    c.put(c.mask(box(left, y, right, y + 12)), STEEL_DARK)
    c.put(c.mask(box(left, y, right, y + 2)), STEEL_LIGHT)
    c.put(c.mask(lambda p: [
        p.ellipse(x, y + 7, 1.5) for x in range(left + 10, right - 5, 25)
    ]), STEEL_LIGHT, 0.8)


# ---------------------------------------------------------------------------
# The Business College's lecture hall
# ---------------------------------------------------------------------------


def lecture_room(c, k):
    """The lecture hall: panelled walls, tall windows, a whiteboard with a
    chart that only goes up, a lectern on its stage (y 544), the front of a
    row of desks on each tier, a clock and an aisle under the seats."""
    g = HALL_FLOOR
    k.wall(16, 32, 1584, g, (186, 160, 136), "plaster", "lecture wall")
    # Panelling to the dado, in the warm wood of an old college.
    pan = c.mask(box(16, 360, 1584, g))
    c.put(pan, WOOD)
    c.put(c.mask(lambda p: [p.rect(x, 376, x + 72, g - 15) for x in np.arange(30, 1510, 90)]), WOOD_DARK)
    c.put(c.mask(lambda p: [p.rect(x + 3, 379, x + 69, g - 18) for x in np.arange(30, 1510, 90)]), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x + 7, 383, x + 65, g - 22) for x in np.arange(30, 1510, 90)]), WOOD)
    c.put(c.mask(box(16, g - 12, 1584, g)), WOOD_DARK)
    c.put(c.mask(box(16, 363, 1584, 367)), WOOD_LIGHT)
    c.put(c.mask(box(16, 36, 1584, 44)), STONE_LIGHT, 0.6)
    c.put(c.mask(box(16, 44, 1584, 47)), STONE_DARK, 0.55)
    c.put(c.mask(box(16, 356, 1584, 362)), WOOD_DARK)
    for x in (840, 1040, 1240, 1440):
        c.put(c.mask(lambda p: p.arch(x - 9, 80, x + 79, 306)), WOOD_DARK)
        c.put(c.mask(lambda p: p.arch(x - 5, 85, x + 75, 304)), STONE_LIGHT)
        c.cut(c.mask(lambda p: p.arch(x, 90, x + 70, 300)))
        c.put(c.mask(lambda p: p.arch(x, 90, x + 70, 300)) * c.mask(lambda p: [p.poly([(x + a, 300), (x + b, 300), (x + b + 44, 90), (x + a + 44, 90)]) for a, b in ((-4, 18), (24, 30))]), (255, 250, 232), .2)
        c.put(c.mask(lambda p: (p.rect(x + 34, 90, x + 36, 300), p.rect(x, 104, x + 70, 105.4))), STEEL_DARK)
        c.put(c.mask(lambda p: [p.rect(x, y, x + 70, y + 1.6) for y in (150, 205, 255)]), GOLD_DARK)
        c.put(c.mask(box(x - 12, 302, x + 82, 307)), WOOD_LIGHT)
    # The whiteboard and its chart: an arrow that only goes up.
    c.put(c.mask(box(196, 110, 724, 330)), STEEL)
    c.put(c.mask(box(200, 114, 720, 326)), STEEL_LIGHT)
    c.put(c.mask(box(204, 118, 716, 322)), BOARD)
    # A clean graph grid, axis and baseline make the upward trend readable.
    c.put(c.mask(lambda p: [p.line([(222, y), (695, y)], 0.8) for y in (150, 180, 210, 240, 270, 300)]), (176, 187, 190), 0.65)
    c.put(c.mask(lambda p: p.line([(224, 132), (224, 303), (698, 303)], 1.8)), STEEL_DARK)
    c.put(c.mask(lambda p: [p.rect(240 + i * 60, 300 - h, 280 + i * 60, 300) for i, h in enumerate((30, 50, 74, 100, 130, 168))]), (90, 130, 200), 0.85)
    c.put(c.mask(lambda p: p.line([(240, 280), (330, 250), (420, 220), (510, 170), (600, 140), (660, 128)], 3)), RED)
    c.put(c.mask(lambda p: p.poly([(660, 120), (676, 128), (660, 138)])), RED)
    c.put(c.mask(box(196, 330, 724, 336)), STEEL_DARK)
    c.put(c.mask(box(211, 326, 265, 330)), WOOD_LIGHT)
    c.put(c.mask(box(678, 327, 699, 329)), RED)
    c.put(c.mask(box(651, 327, 671, 329)), STEEL_DARK)
    # The clock.
    c.put(c.mask(lambda p: p.ellipse(780, 120, 22, 22)), CREAM)
    c.put(c.mask(lambda p: p.ring(780, 120, 22, 3)), WOOD_DARK)
    c.put(c.mask(lambda p: (p.line([(780, 120), (780, 104)], 2), p.line([(780, 120), (792, 124)], 2))), (30, 30, 30))
    c.put(c.mask(lambda p: [p.line([(780 + 17 * math.cos(a), 120 + 17 * math.sin(a)), (780 + 20 * math.cos(a), 120 + 20 * math.sin(a))], 1) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]), WOOD_DARK)
    # The stage and the lectern.
    c.put(c.mask(box(176, STAGE, 576, STAGE + 4)), WOOD_LIGHT)
    lect = c.mask(lambda p: p.poly([(420, STAGE), (470, STAGE), (476, STAGE - 60), (414, STAGE - 60)]))
    c.put(lect, WOOD_DARK)
    c.put(c.mask(lambda p: p.poly([(426, STAGE - 5), (464, STAGE - 5), (469, STAGE - 55), (421, STAGE - 55)])), WOOD)
    c.put(c.mask(lambda p: p.poly([(430, STAGE - 10), (460, STAGE - 10), (464, STAGE - 50), (426, STAGE - 50)])), WOOD_LIGHT, 0.68)
    c.put(c.mask(box(414, STAGE - 6, 476, STAGE)), WOOD_DARK)
    c.put(c.mask(box(408, STAGE - 66, 482, STAGE - 58)), WOOD_LIGHT)
    c.put(c.mask(lambda p: (p.rect(416, STAGE - 70, 436, STAGE - 66), p.line([(472, STAGE - 66), (472, STAGE - 83), (463, STAGE - 90)], 2.2), p.ellipse(462, STAGE - 90, 4, 2.3))), STEEL_DARK)
    c.put(c.mask(box(418, STAGE - 71, 434, STAGE - 68)), PAPER)
    c.put(c.mask(lambda p: p.poly([(438, STAGE - 44), (452, STAGE - 44), (450, STAGE - 30), (445, STAGE - 26), (440, STAGE - 30)])), GOLD)
    # The aisle runs between the supports. The lamps mark its floor.
    for left, right, top in TIERS:
        c.put(c.mask(box(left, top + 12, right, g)), scale(WOOD_DARK, 0.84))
        c.put(c.mask(box(left, g - 5, right, g)), WOOD_LIGHT)
        c.put(c.mask(lambda p: [p.rect(x, top + 10, x + 7, g) for x in (left + 12, right - 18)]), WOOD)
        centre = (left + right) // 2
        c.put(c.mask(box(centre - 12, g - 39, centre + 12, g - 33)), LAMP)
        c.light(c.mask(lambda p: p.ellipse(centre, g - 29, 31, 18), blur=9), LAMP, 0.27)
        c.put(c.mask(box(left, top, right, top + 12)), WOOD)
        c.put(c.mask(box(left, top, right, top + 3)), WOOD_LIGHT)
        # The back row leaves space for the ladder.
        desk_end = min(right - 12, 1500)
        c.put(c.mask(box(left + 36, top - 26, desk_end, top - 22)), WOOD_LIGHT)
        c.put(c.mask(box(left + 42, top - 22, desk_end, top - 8)), scale(WOOD, 0.9))
        c.put(c.mask(lambda p: [p.rect(x, top - 8, x + 3, top) for x in range(left + 46, desk_end, 72)]), WOOD_DARK)
        # Individual desk fronts, books and inkwells. The right-side ladder
        # lane remains free; no ladder art belongs in this backdrop.
        xs = list(range(left + 42, desk_end - 30, 62))
        c.put(c.mask(lambda p: [p.rect(x + 3, top - 20, min(x + 52, desk_end - 2), top - 10) for x in xs]), WOOD_LIGHT, 0.65)
        c.put(c.mask(lambda p: [p.rect(x + 7, top - 17, min(x + 48, desk_end - 3), top - 13) for x in xs]), WOOD_DARK, 0.65)
        c.put(c.mask(lambda p: [p.rect(x + 6, top - 30, x + 25, top - 26) for x in xs]), WINE_DARK)
        c.put(c.mask(lambda p: [p.rect(x + 7, top - 29, x + 24, top - 27) for x in xs]), PAPER)
        c.put(c.mask(lambda p: [p.rect(x + 29, top - 33, x + 34, top - 26) for x in xs]), STEEL_DARK)
        c.put(c.mask(lambda p: [p.rect(x + 29, top - 33, x + 34, top - 31) for x in xs]), GOLD_LIGHT)
        c.put(c.mask(lambda p: [p.rect(x, top + 3, x + 1.5, top + 9) for x in range(left + 12, right - 8, 22)]), GOLD_DARK)
    banner(c, 120, 60, 260, w=30)
    banner(c, 1540, 60, 260, w=30)


# ---------------------------------------------------------------------------
# The folder carrier (a platform look)
# ---------------------------------------------------------------------------


def _draw_carrier():
    f = K.Frame(CARRIER_FRAME)
    x0, x1 = CARRIER_SPAN
    top = CARRIER_TOP
    steel = (110, 108, 124, 255)
    # The two cables up to the track out of sight.
    for x in (x0 + 40.0, x1 - 40.0):
        f.ink([(x, 0.0), (x, top)], 3.0, (40, 38, 48, 255))
        f.ink([(x - 0.5, 1.0), (x - 0.5, top - 6.0)], 0.8, (176, 174, 190, 255))
        f.poly([(x - 5, top - 7), (x + 5, top - 7), (x + 5, top), (x - 5, top)], steel)
        f.ink([(x - 3, top - 5), (x + 3, top - 5)], 1.0, (200, 198, 210, 255))
    # The bar: hazard paint on its face, arrows of the way it runs.
    f.poly([(x0, top), (x1, top), (x1, top + 14.0), (x0, top + 14.0)], (40, 36, 40, 255))
    for x in range(int(x0) - 12, int(x1), 18):
        a, b = max(x0, x), min(x1, x + 9.0)
        if b > a:
            f.poly([(a, top + 14.0), (b, top + 14.0), (min(x1, b + 6.0), top + 3.0), (min(x1, a + 6.0), top + 3.0)], (232, 186, 52, 255), body=False)
    f.ink([(x0, top + 1.0), (x1, top + 1.0)], 1.6, (200, 198, 210, 255))
    for x in ((x0 + x1) / 2.0 - 30.0, (x0 + x1) / 2.0 + 10.0):
        f.poly([(x, top + 4.0), (x + 12.0, top + 7.5), (x, top + 11.0)], (90, 230, 240, 255), body=False)
    # The hanging folders under it, their tabs up.
    colours = ((236, 196, 92, 255), (214, 176, 80, 255), (236, 196, 92, 255), (200, 160, 70, 255))
    for k, x in enumerate(range(int(x0) + 24, int(x1) - 30, 54)):
        f.poly([(x, top + 14.0), (x + 46.0, top + 14.0), (x + 44.0, top + 50.0), (x + 2.0, top + 50.0)], colours[k % 4])
        f.poly([(x + 6.0, top + 10.0), (x + 18.0, top + 10.0), (x + 18.0, top + 14.0), (x + 6.0, top + 14.0)], colours[(k + 1) % 4], body=False)
        # Folded lower seam, enclosed paper and a small file label.
        f.poly([(x + 4, top + 16), (x + 42, top + 16), (x + 42, top + 23), (x + 4, top + 23)], (246, 240, 230, 255), body=False)
        f.ink([(x + 5, top + 19), (x + 41, top + 19)], 0.8, (164, 152, 135, 255))
        f.poly([(x + 3, top + 22), (x + 43, top + 22), (x + 41, top + 48), (x + 5, top + 48)], colours[k % 4], body=False)
        f.ink([(x + 5, top + 46), (x + 41, top + 46)], 1.1, (142, 105, 49, 255))
        f.poly([(x + 10, top + 26), (x + 30, top + 26), (x + 30, top + 34), (x + 10, top + 34)], (246, 240, 230, 255), body=False)
        f.ink([(x + 13, top + 29), (x + 27, top + 29)], 0.8, (104, 97, 96, 255))
        f.ink([(x + 13, top + 32), (x + 22, top + 32)], 0.8, (104, 97, 96, 255))
    return f.finish(width=1.4)


#: Every piece: its frame in its room, and how it is drawn.
def carrier_track(c, _kit):
    """The suspended I-beam track and its bolted hangers."""
    c.put(c.mask(box(1520, 548, 2128, 555)), STEEL_DARK)
    c.put(c.mask(box(1520, 548, 2128, 550)), STEEL_LIGHT)
    c.put(c.mask(box(1522, 551, 2126, 553)), STEEL)
    c.put(c.mask(box(1520, 554, 2128, 556)), STEEL_DARK)
    xs = (1530, 1680, 1830, 1980, 2118)
    c.put(c.mask(lambda p: [p.rect(x - 9, 527, x + 9, 531) for x in xs]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.rect(x - 3, 530, x + 3, 548) for x in xs]), STEEL)
    c.put(c.mask(lambda p: [p.rect(x - 7, 544, x + 7, 550) for x in xs]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, 546, 1.3) for x in xs for dx in (-4, 4)]), STEEL_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x - 1, 549, x + 1, 555) for x in (1605, 1755, 1905, 2055)]), STEEL_LIGHT)


PIECES: Dict[str, Piece] = {
    "business_carrier_track": Piece((1512, 524, 2136, 560), carrier_track),
    # business_founders_plaza
    "business_cafe_front": Piece((528, 290, 1264, 640), cafe_front),
    "business_founder_statue": Piece((1260, 300, 1620, 640), founder_statue),
    "business_picket_line": Piece((1690, 480, 2060, 640), picket_line),
    "business_college_front": Piece((2060, 140, 2544, 640), college_front),
    # business_records_processing
    "business_records_conveyor": Piece((160, 900, 1180, 960), records_conveyor),
    "business_records_forms": Piece((170, 904, 1170, 944), records_forms, px=2, frames=24, frame_ms=120),
    "business_stamp_ram": Piece((654, 740, 766, 922), stamp_ram, px=2, frames=24, frame_ms=120),
    "business_stamp_press": Piece((580, 600, 850, 960), stamp_press),
    "business_shredder": Piece((1250, 800, 1470, 1088), shredder),
    "business_records_in_tray": Piece((568, DESK_WALK - 76, 612, DESK_WALK - 37), records_tray(590, 9, "in tray")),
    "business_records_out_tray": Piece((712, DESK_WALK - 50, 756, DESK_WALK - 37), records_tray(734, 2, "out tray")),
    "business_records_lamp": Piece((627, DESK_WALK - 76, 697, DESK_WALK - 27), records_lamp),
    "business_records_pneumatic": Piece((803, 329, 853, DESK_WALK), records_pneumatic),
    "business_records_desk": Piece((540, 320, 860, 448), records_desk),
    # business_college_lecture_hall
    "business_lecture_room": Piece((16, 32, 1584, 576), lecture_room),
}

TARGETS = targets(PIECES, PAL)
TARGETS["business_founder_statue"].update(render=_publish_founder, rows=FOUNDER_ROWS)


def _publish_shredder(out_dir, **opts):
    """Publish a short loop for the shredder's cutters, paper and warning lamp."""
    del opts
    name = "business_shredder"
    piece = PIECES[name]
    fw, fh = frame_size(piece)
    x0, y0, _, _ = piece.frame
    wx, wy, _, _ = SHREDDER_MOTION_FRAME
    offset = (int((wx - x0) * piece.px), int((wy - y0) * piece.px))
    static = draw(name, piece, PAL)

    def render_frame(anim, i, n):
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        frame = static.copy()
        frame.alpha_composite(_shredder_motion(i / n, piece.px), offset)
        return frame

    def frame_meta(anim, i, n):
        return {"anchors": {"foot": {"x": fw / 2, "y": float(fh)}},
                "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

    outputs = build_sheet(target=name, rows=SHREDDER_ROWS, render_fn=render_frame,
                          out_dir=Path(out_dir), frame_size=(fw, fh),
                          frame_meta_fn=frame_meta, auto_crop=False,
                          actor_metadata=TARGETS[name]["actor_metadata"])
    return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet",
                                     "yaml", "ron", "actor", "preview")]


TARGETS["business_shredder"].update(render=_publish_shredder, rows=SHREDDER_ROWS)
TARGETS["business_folder_carrier"] = _publisher(
    "business_folder_carrier", "Folder Carrier", STILL, CARRIER_FRAME, lambda anim, i, n: _draw_carrier(),
    {"top": ((CARRIER_SPAN[0] + CARRIER_SPAN[1]) / 2.0, CARRIER_TOP)}, "Scenery", ["prop", "platform", "business"])

__all__ = ["PAL", "PIECES", "TARGETS"]
