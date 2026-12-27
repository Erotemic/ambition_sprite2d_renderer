"""Scenery of Sybil & Associates, the discreet-services firm of Capital
(`docs/planning/game/business-dimension.md`).

The rooms are `game/ambition_map_assets/ambition_content/generators/business/associates.py`.

The street pieces (`Piece` frames with room numbers) are drawn in the
coordinates of `business_arms_length_lane`, over its walk lines. The indoor
pieces are single things in frames of their own: the floor is the bottom of
the frame, and the rooms place each one as often as they need it.

The firm's colours are plum and marigold. Its mark is a cut stone of
gold. The billboard is the one piece here with writing. No piece has a person
in it: the firm's people are characters, placed in the rooms.
"""

from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache
from typing import Dict

import numpy as np
from PIL import Image

from . import _toon_loops as TL
from . import _furniture as F
from ._district_props import DoorLeaf, INK, Piece, draw, split_door, targets
from ._finish import ornate_frame
from ._furniture import BRASS, BRASS_DARK, BRASS_LIGHT, INKY, OAK, OAK_DARK, OAK_LIGHT, T
from ._ink_svg import InkPen
from ._toon_pen import blend, box as rect, oval, poly
from ._town_kit import box, mix, scale
from .art_props import STILL, _publisher
from .business_props import (CREAM, GLASS_DARK, GOLD, GOLD_DARK, GOLD_LIGHT, LAMP, LEAF, LEAF_DARK, PAL, PAPER, RED, STEEL,
                             STEEL_DARK, STEEL_LIGHT, STONE, STONE_DARK, STONE_LIGHT, WOOD, WOOD_DARK, WOOD_LIGHT, cornice, railing, stack_of_paper,
                             window)

PLUM = (104, 66, 106)
PLUM_DARK = (62, 38, 70)
PLUM_DEEP = (40, 26, 50)
PLUM_LIGHT = (156, 112, 154)
LILAC = (214, 196, 214)
LILAC_DARK = (182, 160, 186)
MARI = (240, 168, 48)
MARI_LIGHT = (255, 214, 124)
MARI_DARK = (170, 100, 30)

#: The lane (`associates.py`): its paving, the roofs and the walks.
LANE = 1344
ROOF = 480
STOREYS = (480, 624, 768, 912, 1056, 1200)
FRONT = (760, 1720)
DOOR_X = 1240
CANOPY = 1216
BROKER_ROOF = 976
BROKER = (88, 600)
BROKER_AWNING = 1216
BROKER_SILL = 1136
BROKER_BALCONY = 1056
ESCAPE = (896, 832, 752, 688, 608, 544)
CATWALK = 416
BOARD = (960, 144, 1648, 392)
RUNGS = (352, 288, 224, 160)

# ---------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------

#: Block capitals as strokes in a cell 4 wide and 6 high.
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    "B": [[(0, 0), (0, 6), (2.8, 6), (4, 5.2), (4, 3.9), (2.8, 3), (0, 3)], [(0, 0), (2.6, 0), (3.6, 0.7), (3.6, 2.2), (2.6, 3)]],
    "C": [[(4, 1.1), (3, 0), (1, 0), (0, 1.1), (0, 4.9), (1, 6), (3, 6), (4, 4.9)]],
    "D": [[(0, 0), (0, 6), (2.6, 6), (4, 4.6), (4, 1.4), (2.6, 0), (0, 0)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "I": [[(2, 0), (2, 6)]],
    "L": [[(0, 0), (0, 6), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1, 0), (3, 0), (4, 1.1), (4, 4.9), (3, 6), (1, 6), (0, 4.9), (0, 1.1), (1, 0)]],
    "P": [[(0, 6), (0, 0), (2.8, 0), (4, 0.9), (4, 2.5), (2.8, 3.4), (0, 3.4)]],
    "R": [[(0, 6), (0, 0), (2.8, 0), (4, 0.9), (4, 2.3), (2.8, 3.2), (0, 3.2)], [(2, 3.2), (4, 6)]],
    "S": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 2.1), (1, 3), (3, 3), (4, 3.9), (4, 5), (3, 6), (1, 6), (0, 5)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "&": [[(4, 6), (0.7, 1.9), (0.7, 0.8), (1.5, 0), (2.5, 0), (3.1, 0.8), (3.1, 1.6), (0, 4.1), (0, 5.2), (1, 6), (2.4, 6), (4, 3.9)]],
}
NARROW = {"I": 0.3, " ": 0.62}


def lettering(c, text, cx, top, h, ink, weight=1.0, gap=1.55, under=None):
    """`text` in block capitals `h` high with its middle at `cx`. `under`
    is the colour of a drop edge down and right of each stroke."""
    unit = h / 6.0
    advance = [unit * (4.0 * NARROW.get(ch, 1.0) + gap) for ch in text]
    x = cx - (sum(advance) - unit * gap) / 2
    strokes = []
    for ch, step in zip(text, advance):
        shift = -unit * 1.4 if ch == "I" else 0.0
        strokes += [[(x + shift + a * unit, top + b * unit) for a, b in path] for path in GLYPHS.get(ch, [])]
        x += step
    w = unit * weight
    round_ends = lambda p, dx, dy: [p.line([(a + dx, b + dy) for a, b in s], w) for s in strokes] + [p.ellipse(a + dx, b + dy, w / 2) for s in strokes for a, b in s]
    if under is not None:
        c.put(c.mask(lambda p: round_ends(p, unit * 0.42, unit * 0.42)), under)
    c.put(c.mask(lambda p: round_ends(p, 0, 0)), ink)


def mark(c, x, y, r):
    """The firm's mark: a cut stone of gold, one face in many facets."""
    edge = [(0.0, -1.3), (0.42, -0.62), (0.86, 0.0), (0.42, 0.62), (0.0, 1.3), (-0.42, 0.62), (-0.86, 0.0), (-0.42, -0.62)]
    at = lambda u, v, k=1.0: (x + r * u * k, y + r * v * k)
    line = max(1.0, r * 0.055)
    c.put(c.mask(lambda p: p.poly([at(u, v, 1.17) for u, v in edge[::2]])), PLUM_DEEP)
    c.put(c.mask(lambda p: p.poly([at(u, v, 1.08) for u, v in edge[::2]])), MARI)
    c.put(c.mask(lambda p: p.poly([at(u, v, 0.93) for u, v in edge[::2]])), PLUM_DEEP)
    core = (0.0, -0.16)
    for n, tone in enumerate((MARI_LIGHT, MARI, MARI_DARK, MARI, MARI_DARK, MARI, CREAM, MARI_LIGHT)):
        a, b = edge[n], edge[(n + 1) % 8]
        c.put(c.mask(lambda p: p.poly([at(*a, 0.86), at(*b, 0.86), at(*core)])), tone)
    c.put(c.mask(lambda p: [p.line([at(*q, 0.86), at(*core)], line) for q in edge]), PLUM_DEEP)


# ---------------------------------------------------------------------------
# Arm's Length Lane
# ---------------------------------------------------------------------------


def associates_front(c, k):
    """Five storeys of offices in plum render with cream trim, a marigold
    canopy over the door, and the lights on."""
    x0, x1 = FRONT
    m = c.mask(box(x0, ROOF, x1, LANE))
    c.put(m, PLUM)
    c.tone(m * c.ramp([(ROOF, (255, 0, 0)), (LANE, (0, 0, 0))])[:, :, 0] / 255.0, 0.16)
    # The bays: the middle one stands forward under the canopy.
    c.put(c.mask(box(1104, ROOF, 1376, LANE)), scale(PLUM, 1.1))
    c.put(c.mask(lambda p: [p.rect(x, ROOF, x + 10, LANE) for x in (x0, 1094, 1376, x1 - 10)]), CREAM)
    c.put(c.mask(lambda p: [p.rect(x + 7, ROOF, x + 10, LANE) for x in (x0, 1094, 1376, x1 - 10)]), STONE_DARK, 0.55)
    # Belt courses on each storey, thick black-plum under a cream edge.
    for y in STOREYS[1:]:
        c.put(c.mask(box(x0, y - 7, x1, y)), CREAM)
        c.put(c.mask(box(x0, y, x1, y + 4)), PLUM_DEEP)
    # The windows: one size, one spacing, floor after floor.
    xs = (802, 876, 950, 1024, 1128, 1214, 1300, 1410, 1484, 1558, 1632)
    dark = {(0, 5), (1, 2), (1, 7), (2, 0), (2, 8), (3, 3), (3, 10), (4, 6), (4, 0)}
    for s, y in enumerate(STOREYS[:-1]):
        for n, x in enumerate(xs):
            if s == 4 and 1104 < x < 1376:
                continue
            lit = (s, n) not in dark
            c.put(c.mask(box(x - 6, y + 28, x + 54, y + 118)), PLUM_DEEP)
            c.put(c.mask(box(x - 3, y + 31, x + 51, y + 115)), CREAM)
            glass = c.mask(box(x, y + 34, x + 48, y + 112))
            c.put(glass, MARI_LIGHT if lit else GLASS_DARK)
            c.put(c.mask(box(x, y + 34, x + 48, y + 52)), (255, 236, 186) if lit else (84, 92, 124))
            if lit and (s * 5 + n * 3) % 4 == 0:  # a blind half down
                c.put(c.mask(lambda p: [p.rect(x, y + 34 + j * 6, x + 48, y + 38 + j * 6) for j in range(6)]), LILAC)
            c.put(c.mask(lambda p: (p.rect(x + 23, y + 34, x + 25, y + 112), p.rect(x, y + 71, x + 48, y + 73))), PLUM_DEEP)
            c.put(c.mask(box(x - 9, y + 115, x + 57, y + 121)), CREAM)
            c.put(c.mask(box(x - 9, y + 121, x + 57, y + 123)), PLUM_DEEP)
    # The ground floor: panes with the blinds closed, and a dark plinth.
    for left, right in ((790, 1070), (1400, 1690)):
        c.put(c.mask(box(left - 6, 1222, right + 6, 1318)), PLUM_DEEP)
        c.put(c.mask(box(left, 1228, right, 1312)), LILAC)
        c.put(c.mask(lambda p: [p.rect(left, y, right, y + 2.2) for y in range(1234, 1312, 8)]), LILAC_DARK)
        c.put(c.mask(lambda p: [p.rect(left + (right - left) * f - 2, 1228, left + (right - left) * f + 2, 1312) for f in (1 / 3, 2 / 3)]), PLUM_DEEP)
    c.put(c.mask(box(x0, 1322, x1, LANE)), PLUM_DEEP)
    c.put(c.mask(box(x0, 1320, x1, 1324)), CREAM)
    # The entrance: a cream surround, the mark over the door, two lamps.
    c.put(c.mask(box(1176, 1226, 1304, LANE)), PLUM_DEEP)
    c.put(c.mask(box(1181, 1230, 1299, LANE)), CREAM)
    c.put(c.mask(box(1194, 1240, 1286, LANE)), PLUM_DARK)
    c.put(c.mask(box(1200, 1246, 1280, LANE)), WOOD_DARK)
    for x in (1152, 1328):
        c.put(c.mask(lambda p: (p.rect(x - 2, 1262, x + 2, 1272), p.poly([(x - 8, 1272), (x + 8, 1272), (x + 6, 1296), (x - 6, 1296)]))), PLUM_DEEP)
        c.put(c.mask(lambda p: p.poly([(x - 5.5, 1274), (x + 5.5, 1274), (x + 4, 1293), (x - 4, 1293)])), LAMP)
    c.put(c.mask(box(1100, CANOPY, 1380, CANOPY + 5)), MARI_LIGHT)
    c.put(c.mask(box(1100, CANOPY + 5, 1380, CANOPY + 18)), MARI)
    c.put(c.mask(lambda p: [p.ellipse(1100 + 14 + 28 * j, CANOPY + 18, 14, 6) for j in range(10)]), MARI_DARK)
    c.put(c.mask(lambda p: [p.line([(x, CANOPY + 2), (x2, CANOPY - 44)], 2) for x, x2 in ((1112, 1130), (1368, 1350))]), PLUM_DEEP)
    c.put(c.mask(box(1186, 1118, 1294, 1190)), PLUM_DARK)
    mark(c, 1240, 1152, 25)
    cornice(c, x0, x1, ROOF + 10, CREAM, 10)


def associates_escape(c, _k):
    """The fire escape in the gap: a landing for each jump, stairs between."""
    x0, x1 = 640, 760
    c.put(c.mask(lambda p: [p.rect(x, ROOF + 40, x + 4, BROKER_ROOF + 4) for x in (x0 + 4, x1 - 10)]), STEEL_DARK)
    for n, y in enumerate(ESCAPE):
        lower = ESCAPE[n - 1] if n else BROKER_ROOF
        a, b = (x0 + 20, x1 - 24) if n % 2 else (x1 - 24, x0 + 20)
        c.put(c.mask(lambda p: [p.line([(a, lower), (b, y + 8)], 5)]), PLUM_DEEP)
        c.put(c.mask(lambda p: [p.line([(a + (b - a) * f - 5, lower + (y + 8 - lower) * f), (a + (b - a) * f + 5, lower + (y + 8 - lower) * f)], 2) for f in np.linspace(0.12, 0.88, 6)]), STEEL_LIGHT)
        railing(c, x0, x1 - 6, y, h=20, colour=STEEL)
        c.put(c.mask(box(x0, y, x1, y + 3)), STEEL_LIGHT)
        c.put(c.mask(box(x0, y + 3, x1, y + 9)), STEEL_DARK)


def associates_hut(c, _k):
    """The stair head on the roof, with its door frame."""
    c.put(c.mask(box(800, 372, 904, ROOF)), PLUM_DARK)
    c.put(c.mask(box(800, 372, 812, ROOF)), PLUM)
    c.put(c.mask(lambda p: p.poly([(790, 374), (914, 374), (908, 362), (796, 362)])), CREAM)
    c.put(c.mask(box(790, 374, 914, 379)), PLUM_DEEP)
    c.put(c.mask(box(820, 382, 884, ROOF)), PLUM_DEEP)
    c.put(c.mask(box(824, 386, 880, ROOF)), WOOD_DARK)
    c.put(c.mask(lambda p: (p.ellipse(893, 398, 4, 5), p.rect(890, 390, 896, 393))), LAMP)


def associates_billboard(c, _k):
    """The billboard: SYBIL & ASSOCIATES, DISCRETE OPERATIONS. The words stand
    on a row of dots, each as far from the next as the last."""
    x0, y0, x1, y1 = BOARD
    # Its frame on the roof, with the walk along the foot of the board.
    legs = (1000, 1140, 1304, 1468, 1608)
    c.put(c.mask(lambda p: [p.rect(x - 4, y1, x + 4, ROOF) for x in legs]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.line([(a, CATWALK + 8), (b, ROOF)], 3) for a, b in zip(legs, legs[1:])] + [p.line([(b, CATWALK + 8), (a, ROOF)], 3) for a, b in zip(legs, legs[1:])]), STEEL)
    c.put(c.mask(lambda p: [p.rect(x - 9, ROOF - 5, x + 9, ROOF) for x in legs]), PLUM_DEEP)
    # The board.
    c.put(c.mask(box(x0 - 8, y0 - 0, x1 + 8, y1 + 8)), PLUM_DEEP)
    c.put(c.mask(box(x0 - 8, y0, x1 + 8, y0 + 3)), STEEL_LIGHT)
    c.put(c.mask(box(x0, y0 + 8, x1, y1)), MARI)
    c.put(c.mask(box(x0 + 7, y0 + 15, x1 - 7, y1 - 7)), PLUM_DARK)
    c.put(c.mask(lambda p: p.poly([(x0 + 7, y0 + 15), (x0 + 300, y0 + 15), (x0 + 120, y1 - 7), (x0 + 7, y1 - 7)])), PLUM, 0.6)
    mark(c, x0 + 100, y0 + 126, 66)
    lettering(c, "SYBIL &", 1384, y0 + 29, 54, CREAM, 1.12, under=PLUM_DEEP)
    lettering(c, "ASSOCIATES", 1384, y0 + 100, 54, CREAM, 1.12, gap=1.45, under=PLUM_DEEP)
    c.put(c.mask(lambda p: [p.ellipse(1158 + 22.6 * j, y0 + 176, 3.6) for j in range(21)]), MARI)
    lettering(c, "DISCRETE OPERATIONS", 1384, y0 + 194, 27, MARI_LIGHT, 1.15, gap=1.6)
    # The lamps along the walk look up at it.
    c.put(c.mask(box(944, CATWALK, 1664, CATWALK + 3)), STEEL_LIGHT)
    c.put(c.mask(box(944, CATWALK + 3, 1664, CATWALK + 9)), STEEL_DARK)
    for x in range(1010, 1640, 146):
        c.put(c.mask(lambda p: (p.rect(x - 2, CATWALK - 12, x + 2, CATWALK), p.poly([(x - 11, CATWALK - 24), (x + 11, CATWALK - 24), (x + 7, CATWALK - 12), (x - 7, CATWALK - 12)]))), PLUM_DEEP)
        c.put(c.mask(box(x - 10, CATWALK - 26, x + 10, CATWALK - 22)), MARI_LIGHT)
    # The painter's rungs up its east side.
    c.put(c.mask(lambda p: [p.rect(x, y0 + 6, x + 4, ROOF) for x in (1668, 1732)]), STEEL_DARK)
    for y in RUNGS:
        c.put(c.mask(lambda p: p.poly([(1658, y + 9), (1690, y + 9), (1658, y + 24)])), STEEL_DARK)
        c.put(c.mask(box(1656, y, 1740, y + 3)), STEEL_LIGHT)
        c.put(c.mask(box(1656, y + 3, 1740, y + 9)), STEEL)


def lane_brokerage(c, _k):
    """The neighbour: a small brokerage, shut for the day. Its awning, sills
    and balcony are the way up to the fire escape."""
    x0, x1 = BROKER
    c.put(c.mask(box(x0, BROKER_ROOF, x1, LANE)), STONE)
    c.put(c.mask(lambda p: [p.rect(x0, y, x1, y + 1.6) for y in range(BROKER_ROOF + 24, LANE, 24)]), STONE_DARK, 0.4)
    c.put(c.mask(lambda p: [p.rect(x, BROKER_ROOF + 24 * r, x + 1.6, BROKER_ROOF + 24 * r + 24) for r in range(15) for x in range(x0 + 30 + 32 * (r % 2), x1, 64)]), STONE_DARK, 0.4)
    c.put(c.mask(lambda p: [p.rect(x, BROKER_ROOF, x + 12, LANE) for x in (x0, x1 - 12)]), STONE_LIGHT)
    for x in (140, 236, 412, 508):
        c.put(c.mask(box(x - 6, 1008, x + 50, BROKER_SILL - 38)), WOOD_DARK)
        window(c, x, 1014, x + 44, 1092, lit=False)
    # The shop front, its shutters down.
    c.put(c.mask(box(130, 1240, 558, 1330)), STEEL_DARK)
    for left, right in ((136, 326), (396, 552)):
        c.put(c.mask(box(left, 1246, right, 1326)), STEEL)
        c.put(c.mask(lambda p: [p.rect(left, y, right, y + 2.4) for y in range(1252, 1326, 9)]), STEEL_DARK)
        c.put(c.mask(lambda p: [p.rect(left, y + 2.4, right, y + 3.6) for y in range(1252, 1322, 9)]), STEEL_LIGHT)
    c.put(c.mask(box(338, 1240, 384, LANE)), WOOD_DARK)
    c.put(c.mask(box(343, 1246, 379, LANE)), WOOD)
    c.put(c.mask(lambda p: [p.rect(348, y, 374, y + 34) for y in (1254, 1298)]), WOOD_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(373, 1294, 2.4)), GOLD)
    # The awning, sill and balcony: each a jump over the last.
    stripes = (LEAF_DARK, CREAM)
    for j in range(20):
        c.put(c.mask(lambda p: p.poly([(120 + 22 * j, BROKER_AWNING), (142 + 22 * j, BROKER_AWNING), (142 + 22 * j + (j - 9) * 0.6, BROKER_AWNING + 26), (120 + 22 * j + (j - 10) * 0.6, BROKER_AWNING + 26)])), stripes[j % 2])
    c.put(c.mask(box(120, BROKER_AWNING, 560, BROKER_AWNING + 3)), STONE_LIGHT)
    c.put(c.mask(box(116, BROKER_SILL, 316, BROKER_SILL + 4)), STONE_LIGHT)
    c.put(c.mask(box(120, BROKER_SILL + 4, 312, BROKER_SILL + 12)), STONE_DARK)
    c.put(c.mask(lambda p: [p.poly([(x, BROKER_SILL + 12), (x + 16, BROKER_SILL + 12), (x + 3, BROKER_SILL + 28), (x, BROKER_SILL + 28)]) for x in (140, 280)]), STONE_DARK)
    railing(c, 372, 576, BROKER_BALCONY, h=22, colour=PLUM_DEEP)
    c.put(c.mask(box(368, BROKER_BALCONY, 580, BROKER_BALCONY + 4)), STONE_LIGHT)
    c.put(c.mask(box(372, BROKER_BALCONY + 4, 576, BROKER_BALCONY + 14)), STONE_DARK)
    c.put(c.mask(lambda p: [p.poly([(x, BROKER_BALCONY + 14), (x + 20, BROKER_BALCONY + 14), (x + 4, BROKER_BALCONY + 36), (x, BROKER_BALCONY + 36)]) for x in (396, 540)]), STONE_DARK)
    cornice(c, x0, x1, BROKER_ROOF + 9, STONE_LIGHT, 9)


# ---------------------------------------------------------------------------
# Indoors: the walls
# ---------------------------------------------------------------------------


PLASTER, PLASTER_LINE, PLASTER_MARK = (216, 198, 216), (204, 184, 206), (194, 172, 198)


@lru_cache(None)
def _borrowed(what):
    """The picture of a good piece that another place has, drawn by its own code."""
    from .art_picture_palace_props import _draw_chair
    from .art_stage_props import _draw_spotlight
    from . import business_props, frontier_furniture_props, math_hotel_furniture
    if what == "wall light":
        pen = InkPen(24, 34, 4.0)
        frontier_furniture_props.sconce(pen)
        return pen.image()
    if what == "chair":
        image = _draw_chair((*F.VELVET, 255), (*F.VELVET_DARK, 255)).transpose(Image.FLIP_LEFT_RIGHT)
    elif what == "spotlight":
        image = _draw_spotlight(beam=False)
    elif what == "telephone":
        image = draw(what, replace(math_hotel_furniture.PIECES["math_hotel_telephone"], px=6), math_hotel_furniture.PAL)
    else:  # "desk", "desk lamp"
        name = {"desk": "business_records_desk", "desk lamp": "business_records_lamp"}[what]
        image = draw(name, replace(business_props.PIECES[name], px=4), PAL)
    return image.crop(image.getbbox())


def _panelled(p, w, h, dado, holes=()):
    """Lilac paper with a small cut stone on it, over a plum dado. A hole is a
    window: what is seen in it is the city behind the room."""
    cut = " ".join(rect(x, y, x + a, y + b) for x, y, a, b in holes)
    p.fill(rect(-1, 0, w + 1, h - dado) + " " + cut, PLASTER, turn=' fill-rule="evenodd"')
    clear = lambda x, y, m: all(not (hx - m < x < hx + hw + m and hy - m < y < hy + hh + m) for hx, hy, hw, hh in holes)
    for x in range(10, w, 40):
        a, b = x, x + 10
        spans = [(0, h - dado)]
        for hx, hy, hw, hh in holes:
            if a < hx + hw and b > hx:
                spans = [(0, hy), (hy + hh, h - dado)]
        for y0, y1 in spans:
            p.fill(rect(a, y0, b, y1), PLASTER_LINE)
    for row, y in enumerate(range(26, h - dado - 12, 34)):
        for x in range(35 if row % 2 else 15, w, 40):
            if clear(x, y, 12):
                p.fill(poly([(x, y - 5), (x + 3.4, y), (x, y + 5), (x - 3.4, y)]), PLASTER_MARK)
    top = h - dado
    p.fill(rect(-1, top, w + 1, h), PLUM)
    n = round(w / 75)
    step = w / n
    for k in range(n):
        a = k * step + 8
        p.shape(rect(a, top + 17, a + step - 16, h - 18, 2), blend(PLUM, PLUM_LIGHT, .22), ink=1.6, shade=0, lit=(-2.4, -2.4), light=PLUM_DARK)
        p.shape(rect(a + 6, top + 23, a + step - 22, h - 24, 1.5), blend(PLUM, PLUM_LIGHT, .10), ink=1, shade=0, lit=(1.6, 1.6), light=PLUM_LIGHT)
    p.fill(rect(-1, h - 11, w + 1, h), PLUM_DEEP)
    p.fill(rect(-1, h - 11, w + 1, h - 8.6), PLUM_LIGHT)
    p.fill(rect(-1, top - 7, w + 1, top + 3.6), INKY)
    p.fill(rect(-1, top - 5.6, w + 1, top + .6), CREAM)
    p.fill(rect(-1, top - 2, w + 1, top + .6), LILAC_DARK)


def _sconce(c, x, y):
    """The Frontier's wall light, with its glow on the paper."""
    c.light(c.mask(lambda p: p.ellipse(x, y - 8, 38, 44), blur=12), LAMP, 0.26)
    F.stamp(c, _borrowed("wall light"), x - 13, y - 21, x + 13, y + 15.8)


def _window(p, x, y, w, h, drapes=True):
    """The frame of a window. The view is behind the wall: nothing is painted in
    the opening but a glint on the glass."""
    for a, b in ((.10, .20), (.26, .30)):
        p.fill(poly([(x + w * a, y + h), (x + w * b, y + h), (x + w * (b + .42), y), (x + w * (a + .42), y)]), (255, 250, 246), .13)
    bar = lambda d, wide: (p.line(d, wide + 2.6), p.line(d, wide, CREAM))
    bar(f"M {x + w / 2},{y} L {x + w / 2},{y + h}", 2.6)
    bar(f"M {x},{y + h * .36} L {x + w},{y + h * .36}", 2.6)
    ring = rect(x - 6, y - 6, x + w + 6, y + h + 5, 1.5) + " " + rect(x, y, x + w, y + h)
    p.fill(ring, CREAM, turn=' fill-rule="evenodd"')
    p.fill(poly([(x + w, y), (x + w + 6, y - 6), (x + w + 6, y + h + 5), (x + w, y + h)]), LILAC_DARK)
    p.line(rect(x - 6, y - 6, x + w + 6, y + h + 5, 1.5), 1.8)
    p.line(rect(x, y, x + w, y + h), 1.6)
    if drapes:
        for s in (-1, 1):
            o = x if s < 0 else x + w
            f = lambda u: o - s * u
            d = (f"M {f(-13)},{y - 9} L {f(17)},{y - 9} Q {f(17)},{y + h * .42} {f(-4)},{y + h * .64} L {f(-4)},{y + h * .70} Q {f(4)},{y + h * .86} {f(5)},{y + h + 3} "
                 f"L {f(-14)},{y + h + 3} Z")
            p.shape(d, PLUM, ink=1.8, shade=0, lit=0, marks=lambda: [p.line(f"M {f(u)},{y - 9} Q {f(u)},{y + h * .4} {f(-8 + u * .12)},{y + h * .66} L {f(-13 + (u + 8) * .8)},{y + h + 4}", 2, PLUM_DARK) for u in (-7, 1, 9)])
            p.line(f"M {f(-14)},{y + h * .66} L {f(-1.6)},{y + h * .67}", 4.6)
            p.line(f"M {f(-14)},{y + h * .66} L {f(-1.6)},{y + h * .67}", 2.4, MARI)
        p.shape(rect(x - 20, y - 15, x + w + 20, y - 7, 3), BRASS, ink=1.8, shade=(0, 3), lit=0, dark=BRASS_DARK)
    p.shape(rect(x - 13, y + h + 5, x + w + 13, y + h + 12, 1.6), CREAM, ink=1.8, shade=(0, 3), lit=0, dark=LILAC_DARK)


def _bay(w, h, dado, windows, lights, extra=None):
    def draw(c, k):
        T(lambda p: (_panelled(p, w, h, dado, windows), extra and extra(p, w, h)))(c, k)
        T(lambda p: [_window(p, *hole) for hole in windows])(c, k)
        for x, y in lights:
            _sconce(c, x, y)
    return draw


def _columns(p, w, h):
    for x in (12, 288):
        p.fill(rect(x - 13, 0, x + 14, h - 9), PLUM)
        for a, b, tone in ((-12, -9.6, INKY), (-6, -3, PLUM_DARK), (-3, 3, PLUM_LIGHT), (5, 8, PLUM_DARK), (10.6, 13, INKY)):
            p.fill(rect(x + a, 24, x + b, h - 24), tone)
        for y in (13, h - 25):
            p.shape(rect(x - 16, y, x + 17, y + 13, 2), BRASS, ink=1.8, shade=(0, 5), lit=(0, 2), dark=BRASS_DARK, light=BRASS_LIGHT)
    p.fill(rect(-1, 0, w + 1, 16), INKY)
    p.fill(rect(-1, 0, w + 1, 13.6), CREAM)
    p.fill(rect(-1, 9, w + 1, 13.6), LILAC_DARK)


def _cornice(deep):
    def draw(p, w, h):
        p.fill(rect(-1, 0, w + 1, deep + 2.4), INKY)
        p.fill(rect(-1, 0, w + 1, deep), CREAM if deep > 9 else PLUM_DEEP)
        if deep > 9:
            p.fill(rect(-1, deep - 4, w + 1, deep), LILAC_DARK)
    return draw


lobby_bay = _bay(301, 544, 150, ((92, 78, 116, 236),), ((48, 250), (253, 250)), _columns)


office_bay = _bay(300, 296, 92, ((178, 56, 82, 108),), ((78, 102),), _cornice(8))


top_bay = _bay(300, 240, 92, ((110, 34, 80, 88),), ((62, 84), (238, 84)), _cornice(12))


def private_wall(c, _k):
    """The room behind the bookcase: no window, dark tile."""
    w, h = 608, 352
    c.put(c.mask(box(0, 0, w, h)), PLUM_DEEP)
    c.put(c.mask(lambda p: [p.rect(x + 2 + 19 * (r % 2), 2 + 22 * r, min(w, x + 37 + 19 * (r % 2)), 21 + 22 * r) for r in range(17) for x in range(-38, w, 38)]), PLUM_DARK)
    c.put(c.mask(lambda p: [p.rect(x + 2 + 19 * (r % 2), 2 + 22 * r, min(w, x + 37 + 19 * (r % 2)), 5 + 22 * r) for r in range(17) for x in range(-38, w, 38)]), PLUM, 0.5)


def slab(c, _k):
    """The edge of an office floor: boards on a plum beam."""
    w = 600
    c.put(c.mask(box(0, 0, w, 24)), PLUM_DEEP)
    c.put(c.mask(box(0, 0, w, 9)), WOOD)
    c.put(c.mask(box(0, 0, w, 3)), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, 3, x + 1.4, 9) for x in range(36, w, 60)]), WOOD_DARK)
    c.put(c.mask(box(0, 11, w, 20)), PLUM)
    c.put(c.mask(lambda p: [p.ellipse(x, 15.5, 2) for x in range(20, w, 40)]), MARI)


def shaft(p):
    """A length of the lift's shaft: open to the floors, its guides and its two
    chains. A length meets the next one."""
    w, h = 304, 320
    p.fill(rect(0, 0, w, h), PLUM_DEEP)
    for r in range(16):
        for i in range(-1, 8):
            x = 14 + 37 * i + 18 * (r % 2)
            a, b = max(14, x + 1.4), min(290, x + 35.6)
            if b - a > 4:
                p.fill(rect(a, r * 20 + 1.4, b, r * 20 + 18.6, 1.5), PLUM_DARK if (i * 5 + r * 3) % 7 else blend(PLUM_DARK, PLUM, .35))
    for x in (0, 145, 290):
        p.fill(rect(x, 0, x + 14, h), INKY)
        p.fill(rect(x + 1.6, 0, x + 12.4, h), BRASS)
        p.fill(rect(x + 1.6, 0, x + 4.4, h), BRASS_LIGHT)
        p.fill(rect(x + 9, 0, x + 12.4, h), BRASS_DARK)
        for y in range(20, h, 40):
            p.shape(rect(x - 1 if x else x, y - 6, x + 15 if x < 290 else x + 14, y + 6, 1), BRASS_DARK, ink=1.4, shade=0, lit=(0, 1.6), light=BRASS_LIGHT)
            for d in (4, 10):
                p.fill(oval(x + d, y + .6, 1.3), INKY)
    for x in (72, 232):
        F.chain(p, x, 0, h)


# ---------------------------------------------------------------------------
# Indoors: the things. The floor is the bottom of each frame.
# ---------------------------------------------------------------------------


def reception(c, k):
    w, h = 220, 76

    def front(p):
        p.shape(rect(6, 34, w - 6, h - 1), PLUM, ink=2, shade=0, lit=0)
        for x in (13, 82, 151):
            wide = 56
            p.shape(rect(x, 43, x + wide, h - 11, 2), blend(PLUM, PLUM_LIGHT, .25), ink=1.5, shade=0, lit=(-2.4, -2.4), light=PLUM_DARK)
            for u in range(8, wide, 8):
                if x != 82:
                    p.line(f"M {x + u},47 L {x + u},{h - 15}", 1.2, PLUM_DARK)
        for x in (75.5, 144.5):
            p.shape(rect(x - 3.4, 38, x + 3.4, h - 4), BRASS, ink=1.4, shade=(2, 0), lit=0, dark=BRASS_DARK)
        p.shape(rect(3, h - 7, w - 3, h - .8, 1.5), BRASS_DARK, ink=1.6, shade=0, lit=(0, 1.6), light=BRASS)
        p.shape(rect(1, 29.6, w - 1, 38, 3), (250, 242, 232), ink=2, shade=(0, 3), lit=0, dark=LILAC_DARK,
                marks=lambda: [p.line(f"M {x},30 q 5,3 3,8", .8, LILAC_DARK) for x in (22, 58, 106, 150, 199)])
    T(front)(c, k)
    mark(c, 110, 55, 8)

    def things(p):
        # The bell: a dome on a foot, with the button on top.
        p.shape(rect(17, 26.4, 39, 30, 1.4), OAK, ink=1.4, shade=0, lit=0)
        p.shape("M 19.4,26.6 Q 20,15.6 28,15.6 Q 36,15.6 36.6,26.6 Z", BRASS, ink=1.6, shade=(3, 0), lit=0, dark=BRASS_DARK, marks=lambda: p.line("M 23.4,24 Q 23.6,19.4 26.6,18.4", 1.8, BRASS_LIGHT))
        p.line("M 28,15 L 28,12.6", 2)
        p.shape(oval(28, 11.6, 3, 1.7), BRASS_LIGHT, ink=1.3, shade=0, lit=0)
        # The visitors' book, open, with its ribbon and a pen.
        p.shape("M 46,30 L 48.6,22.6 Q 58,18.6 66.4,22.6 Q 75,18.6 84.4,22.6 L 87,30 Z", (150, 40, 58), ink=1.6, shade=0, lit=0)
        p.shape("M 49,28.6 L 51,22 Q 59,18.6 66.4,22.4 L 66.4,28.8 Q 58,25.6 49,28.6 Z", (255, 250, 238), ink=1.2, shade=0, lit=0)
        p.shape("M 84,28.6 L 82,22 Q 74,18.6 66.4,22.4 L 66.4,28.8 Q 75,25.6 84,28.6 Z", (240, 230, 222), ink=1.2, shade=0, lit=0)
        for y in (23.4, 25.6):
            p.line(f"M 54,{y} L 62,{y - .6}", .8, PLUM_LIGHT)
            p.line(f"M 71,{y - .6} L 79,{y}", .8, PLUM_LIGHT)
        p.line("M 90,29 L 97,15", 2.6)
        p.line("M 90.4,28 L 97,15", 1.2, MARI)
    T(things)(c, k)
    for x in (128, 161, 194):
        F.stamp(c, _borrowed("telephone"), x - 15, 6.4, x + 15, 30.6)


def stairwell(p):
    """The lobby's stair: four landings up to the way on, with turned brass
    rails. Frame: 976 to 1520 across, 296 to 576 down."""
    steps = ((976, 1104, 512), (1104, 1232, 448), (1232, 1360, 384), (1360, 1520, 320))
    for x, x1, y in steps:
        p.shape(rect(x, y + 12, x1, 576), PLUM, ink=2, shade=0, lit=0)
        p.shape(rect(x + 12, y + 28, x1 - 12, 560, 2), blend(PLUM, PLUM_LIGHT, .22), ink=1.6, shade=0, lit=(-2.6, -2.6), light=PLUM_DARK)
        m = (x + x1) / 2
        for q in range(y + 62, 545, 64):
            p.fill(poly([(m, q - 11), (m + 7, q), (m, q + 11), (m - 7, q)]), PLUM_DARK)
            p.fill(poly([(m, q - 7), (m + 4.4, q), (m, q + 7), (m - 4.4, q)]), BRASS_DARK)
        p.shape(rect(x - 5, y, x1, y + 14, 2), OAK, ink=2, shade=(0, 5), lit=(0, 3), dark=OAK_DARK, light=OAK_LIGHT)
    for x, x1, y in steps:
        F.brass_rail(p, x + 4, x1 - 3, y)
        p.shape(rect(x, y - 26, x + 9, y, 1.4), OAK, ink=1.8, shade=(3, 0), lit=0, dark=OAK_DARK)
        p.shape(oval(x + 4.5, y - 30, 4.6), BRASS, ink=1.7, shade=(1.6, 1.6), lit=(1.2, 1.2), dark=BRASS_DARK, light=BRASS_LIGHT)
    p.fill(rect(976, 567, 1520, 576), PLUM_DEEP)


def spotlight(c, _k):
    """The stage light of the Art dimension, not lit."""
    F.stamp(c, _borrowed("spotlight"), 1, 2, 47, 104)


def risers(c, k):
    """A practice audience's seats: three tiers of folding seats, a lighting
    bar over the middle. Frame: 944 to 1520 across, 960 to 1232 down."""
    tiers = ((960, 1120, 1168), (1120, 1280, 1104), (1280, 1504, 1040))

    def stands(p):
        for x0, x1, y in tiers:
            def pleats():
                for x in range(x0, x1, 16):
                    p.fill(poly([(x, y), (x + 6, y), (x + 4, 1232), (x - 1, 1232)]), PLUM_DEEP)
                    p.fill(poly([(x + 10, y), (x + 12.4, y), (x + 13, 1232), (x + 10, 1232)]), PLUM)
            p.shape(rect(x0 + 2, y + 10, x1 - 2, 1231), PLUM_DARK, ink=2, shade=0, lit=0, marks=pleats)
            p.shape(rect(x0 + 1, 1224, x1 - 1, 1232), OAK_DARK, ink=1.6, shade=0, lit=0)

            def ends():
                for x in range(x0 + 32, x1, 32):
                    p.line(f"M {x},{y + 4} L {x},{y + 14}", 1.2, OAK_DARK)
            p.shape(rect(x0, y, x1, y + 14, 1.5), OAK, ink=2, shade=(0, 4), lit=(0, 3), marks=ends, dark=OAK_DARK, light=OAK_LIGHT)
    T(stands)(c, k)
    for x0, x1, y in tiers:
        for x in range(x0 + 22, x1 - 12, 44):
            F.stamp(c, _borrowed("chair"), x - 14, y - 41, x + 14, y + 1)
    T(lambda p: F.lamp_bar(p, 1136, 1256, 976, (1160, 1196, 1232), {1151.5: 962, 1241.5: 962}))(c, k)


def cabinets(c, _k):
    """The files: a stair of cabinets up the west wall. Frame: 16 to 496
    across, 640 to 912 down."""
    for x0, x1, y in ((16, 120, 656), (120, 240, 720), (240, 360, 784), (360, 480, 848)):
        c.put(c.mask(box(x0, y, x1, 912)), PLUM_DEEP)
        rows = int((912 - y - 4) // 31)
        tall = (912 - y - 4) / rows
        for r in range(rows):
            for q in range(2):
                a = x0 + 3 + (x1 - x0 - 3) / 2 * q
                b = a + (x1 - x0 - 3) / 2 - 3
                t = y + 4 + tall * r
                c.put(c.mask(box(a, t, b, t + tall - 3)), LILAC_DARK)
                c.put(c.mask(box(a, t, b, t + 3)), LILAC)
                c.put(c.mask(box((a + b) / 2 - 10, t + 7, (a + b) / 2 + 10, t + 14)), PAPER)
                c.put(c.mask(box((a + b) / 2 - 8, t + tall - 11, (a + b) / 2 + 8, t + tall - 8)), GOLD_DARK)
        c.put(c.mask(box(x0, y, x1, y + 4)), CREAM)
    stack_of_paper(c, 440, 848, 7, tag="files")
    stack_of_paper(c, 60, 656, 4, tag="files top")


def queue_window(c, _k):
    """A counter window with its shutter down."""
    w, h = 120, 132
    c.put(c.mask(box(4, 0, 116, h)), PLUM_DEEP)
    c.put(c.mask(box(9, 6, 111, h)), PLUM_DARK)
    c.put(c.mask(box(16, 20, 104, 80)), STEEL)
    c.put(c.mask(lambda p: [p.rect(16, y, 104, y + 2.2) for y in range(26, 80, 8)]), STEEL_DARK)
    c.put(c.mask(lambda p: [p.rect(16, y + 2.2, 104, y + 3.4) for y in range(26, 76, 8)]), STEEL_LIGHT)
    c.put(c.mask(box(0, 80, w, 86)), CREAM)
    c.put(c.mask(box(2, 86, 118, 90)), MARI_DARK)
    # A clock over it, a little before four.
    c.put(c.mask(lambda p: p.ellipse(60, 10, 9)), CREAM)
    c.put(c.mask(lambda p: p.ring(60, 10, 9, 2)), MARI_DARK)
    c.put(c.mask(lambda p: (p.line([(60, 10), (54.5, 6)], 1.4), p.line([(60, 10), (64, 12.4)], 1.6))), PLUM_DEEP)


def rope(p):
    """A length of queue rope on two posts: Springtime's, at the size of this room."""
    F.rope_on_posts(p, 8, 72, 42, 37, sag=16, s=.62, cloth=RED)


def dinner(c, _k, t):
    """Sunday dinner, laid for a family: a table, a joint, four plates and
    two candles that burn."""
    c.still("table", laid_table)
    TL.loop(lambda pen, u: TL.fire(pen, u, [(52, 11.6, 9, 1.9, .3), (140, 11.6, 9, 1.9, 2.7)], look=TL.LAMP_FIRE, ink=.7))(c, _k, t)


def laid_table(c):
    w, h = 190, 58
    c.put(c.mask(lambda p: [p.rect(x, 34, x + 6, h) for x in (20, 164)]), WOOD_DARK)
    for x in (8, 170):
        c.put(c.mask(lambda p: (p.rect(x, 38, x + 14, 42), p.rect(x + (0 if x < 90 else 11), 14, x + (3 if x < 90 else 14), 42), p.rect(x, 42, x + 2.4, h), p.rect(x + 11.6, 42, x + 14, h))), WOOD)
    c.put(c.mask(lambda p: p.poly([(14, 26), (176, 26), (180, 46), (170, 41), (160, 46), (150, 41), (140, 46), (130, 41), (120, 46), (110, 41), (100, 46), (90, 41), (80, 46), (70, 41), (60, 46), (50, 41), (40, 46), (30, 41), (20, 46), (10, 46)])), CREAM)
    c.put(c.mask(box(14, 26, 176, 29)), (255, 252, 244))
    c.put(c.mask(lambda p: [p.ellipse(x, 25, 9, 2.4) for x in (36, 66, 126, 156)]), LILAC)
    c.put(c.mask(lambda p: (p.ellipse(96, 24, 20, 3), p.ellipse(96, 17, 13, 8))), (160, 88, 52))
    c.put(c.mask(lambda p: p.ellipse(92, 14, 7, 3)), (206, 134, 84))
    c.put(c.mask(lambda p: [p.rect(x - 1.3, 12, x + 1.3, 25) for x in (52, 140)]), CREAM)


def home_flat(c, k):
    """A wall of somebody's dining room, on a frame: a stage flat. Its window is
    a hole in the board: the wall of the office is behind it."""
    def flat(p):
        for x, s in ((14, -1), (246, 1)):
            p.line(f"M {x},20 L {x + s * 10},174", 6)
            p.line(f"M {x},20 L {x + s * 10},174", 3.2, OAK_LIGHT)
        hole = rect(42, 28, 94, 90)
        p.fill(rect(10, 1, 250, 170) + " " + hole, INKY, turn=' fill-rule="evenodd"')
        p.fill(rect(11.6, 2.6, 248.4, 168.4) + " " + hole, OAK_LIGHT, turn=' fill-rule="evenodd"')
        p.fill(rect(15, 6, 245, 122) + " " + hole, (244, 218, 164), turn=' fill-rule="evenodd"')
        for r in range(7):
            for x in range(24, 240, 18):
                a, y = x + 9 * (r % 2), 14 + 16 * r
                if not (32 < a < 106 and 16 < y < 100):
                    p.fill(oval(a, y, 2.8), (226, 144, 116))
                    p.fill(oval(a - .8, y - .8, 1), (255, 226, 196))
        p.fill(rect(15, 122, 245, 168), (146, 176, 150))
        for x in range(20, 236, 32):
            p.shape(rect(x, 130, x + 27, 162, 1.5), (164, 192, 164), ink=1.2, shade=0, lit=(-1.8, -1.8), light=(112, 144, 122))
        p.shape(rect(13, 117.4, 247, 123.4, 1), CREAM, ink=1.5, shade=0, lit=0)
        for d in ("M 68,28 L 68,90", "M 42,54 L 94,54"):
            p.line(d, 4.4)
            p.line(d, 2, CREAM)
        p.line(hole, 5.4)
        p.line(hole, 2.8, CREAM)
        for s, o in ((1, 34), (-1, 102)):
            f = lambda u: o + s * u
            p.shape(f"M {f(-3)},22 L {f(24)},22 Q {f(21)},60 {f(6)},74 L {f(9)},98 L {f(-3)},98 Z", (196, 62, 66), ink=1.7, shade=0, lit=0, marks=lambda: [p.line(f"M {f(u)},22 Q {f(u - 2)},60 {f(u * .3)},76 L {f(u * .4)},98", 1.6, (142, 36, 50)) for u in (5, 13)])
        p.line("M 28,21.4 L 108,21.4", 5)
        p.line("M 28,21.4 L 108,21.4", 2.4, BRASS)
    T(flat)(c, k)
    # Where the family's portrait hangs, the firm's mark.
    ornate_frame(c, (138, 22, 224, 94), lambda x0, y0, x1, y1: c.put(c.mask(box(x0, y0, x1, y1)), (200, 218, 216)), width=7.6)
    mark(c, 181, 58, 16)


def set_flats(c, _k):
    """Behind the set: a sideboard, a props shelf, a braced flat and a bar
    of lamps, one jump each. Frame: 960 to 1500 across, 320 to 592 down."""
    c.put(c.mask(box(976, 528, 1104, 592)), WOOD)
    c.put(c.mask(lambda p: [p.rect(x, 538, x + 36, 584) for x in (982, 1022, 1062)]), WOOD_DARK)
    c.put(c.mask(lambda p: [p.rect(x + 3, 541, x + 36, 584) for x in (982, 1022, 1062)]), WOOD_LIGHT, 0.7)
    c.put(c.mask(box(972, 528, 1108, 533)), CREAM)
    c.put(c.mask(lambda p: [p.rect(x, 464, x + 5, 592) for x in (1108, 1206)]), STEEL_DARK)
    for y in (464, 506, 548):
        c.put(c.mask(box(1104, y, 1216, y + 5)), STEEL_LIGHT)
    for n, (x, y) in enumerate(((1126, 506), (1158, 506), (1190, 506), (1140, 548), (1180, 548))):  # wigs and hats on the shelf
        col = (MARI, RED, LILAC, LEAF, GOLD)[n]
        c.put(c.mask(lambda p: (p.ellipse(x, y - 11, 11, 9), p.rect(x - 12, y - 4, x + 12, y))), col)
        c.put(c.mask(lambda p: p.rect(x - 12, y - 6, x + 12, y - 4)), scale(col, 0.6))
    c.put(c.mask(box(1228, 400, 1332, 592)), WOOD_LIGHT)
    c.put(c.mask(box(1235, 408, 1325, 586)), (226, 204, 170))
    c.put(c.mask(lambda p: [p.line([(1235, 586), (1325, 408)], 5), p.line([(1235, 408), (1325, 586)], 5), p.rect(1235, 494, 1325, 499)]), WOOD_LIGHT)
    c.put(c.mask(box(1224, 400, 1336, 404)), CREAM)
    c.put(c.mask(lambda p: [p.rect(x, 340, x + 4, 592) for x in (1356, 1476)]), STEEL_DARK)
    F.T(F.lamp_bar, 1344, 1488, 336, (1384, 1416, 1448), {})(c, _k)


def print_of_mark(c, _k):
    """The firm's mark in the carved frame of the hotel's paintings."""
    ornate_frame(c, (0, 0, 80, 74), lambda x0, y0, x1, y1: c.put(c.mask(box(x0, y0, x1, y1)), (250, 242, 226)), width=8.0)
    mark(c, 40, 37, 15)


def owner_desk(c, k):
    """Her desk: the pedestal desk of Records & Processing, with its lamp. On it
    are the diary, with four names in each hour, and the contracts."""
    F.stamp(c, _borrowed("desk"), -15, 34, 185, 72)
    F.stamp(c, _borrowed("desk lamp"), 6, 11, 42, 35.6)

    def things(p):
        p.out.append('<g transform="translate(0,4.8)">')
        # The diary.
        p.shape("M 58,30 L 62,21 Q 74,16.6 85,21.4 Q 96,16.6 108,21 L 112,30 Z", (120, 44, 64), ink=1.6, shade=0, lit=0)
        p.shape("M 62,28.6 L 64.6,20.6 Q 75,16.8 85,21 L 85,28.8 Q 73,24.8 62,28.6 Z", (255, 250, 238), ink=1.2, shade=0, lit=0)
        p.shape("M 108,28.6 L 105.4,20.6 Q 95,16.8 85,21 L 85,28.8 Q 97,24.8 108,28.6 Z", (240, 230, 222), ink=1.2, shade=0, lit=0)
        for j in range(3):
            for i in range(2):
                p.line(f"M {68 + 8 * i},{21.6 + 2.2 * j - i * .5} l 5,-.4", 1, PLUM)
                p.line(f"M {90 + 8 * i},{20.6 + 2.2 * j + i * .5} l 5,.4", 1, PLUM)
        # The contracts, tied, and her pen.
        for k in range(5):
            p.shape(rect(130 + (k * 3) % 4, 26.4 - k * 2.9, 154 + (k * 5) % 4, 29.4 - k * 2.9, .8), (255, 250, 238) if k % 2 else (236, 224, 212), ink=1.1, shade=0, lit=0)
        p.line("M 142.6,14 L 142.6,29.4", 2.2, (176, 48, 60))
        p.line("M 160,29 L 165,12", 3)
        p.line("M 160.4,27.6 L 164,15.6", 1.3, MARI)
        p.out.append("</g>")
    T(things)(c, k)


def water_cooler(c, k, t):
    """The cooler of the top floor. A bubble goes up in the bottle."""
    c.still("cooler", lambda q: T(F.water_cooler_case)(q, k))
    for x, start, r in ((20, 0.0, 2.6), (23, 0.12, 1.6), (18, 0.2, 1.2)):
        u = ((t - start) % 1.0) * 2.4
        if 0 <= u < 1:
            c.put(c.mask(lambda p: p.ellipse(x + math.sin(u * 9), 28 - 22 * u, r)), (226, 246, 255))


def bookcase(c, _k):
    """The case files on the west wall of her office: it breaks (`associates.py`)."""
    w, h = 32, 112
    c.put(c.mask(box(0, 0, w, h)), WOOD_DARK)
    rng = c.rand("spines")
    for y in (6, 32, 58, 84):
        c.put(c.mask(box(3, y, w - 3, y + 23)), PLUM_DEEP)
        x = 4.0
        while x < w - 6:
            t = rng.choice((3.4, 4.4, 5.2))
            top = y + rng.uniform(1, 6)
            c.put(c.mask(box(x, top, min(w - 3.5, x + t), y + 23)), rng.choice((MARI, PLUM, LILAC, RED, LEAF, CREAM)))
            x += t + 0.6
    c.put(c.mask(box(0, 0, w, 4)), WOOD_LIGHT)


#: The tank of the private room, in its frame: its water, and where the cables
#: go into her hair. There is one tank in the game. Who floats in it is a
#: character (`npc_sybil_tank`). What stands still is two pieces, one behind her
#: and one before her. Each thing that moves is a small piece of its own: the
#: light in the water with the cables, the lights in the cables to the ceiling,
#: the bubbles and the lamps.
TANK_BACK, TANK_FRONT = (-34, -122, 254, 230), (38, 4, 182, 230)
WATER = (50, 46, 170, 180)
#: The cables to the ceiling: x at the ceiling, x at the lid, width, colour.
TO_CEILING = ((58, 92, 6, GOLD_DARK), (84, 102, 5, PLUM_LIGHT), (110, 110, 9, GOLD), (138, 119, 5, PLUM_LIGHT), (166, 128, 6, GOLD_DARK))
CROWN = (110, 93)
WATER_LIGHT, WATER_MID, WATER_DEEP = (186, 250, 232), (84, 188, 188), (38, 104, 136)
CELL = (150, 246, 224)


def _arc(x0, x1, y, sag, n=16):
    """The near edge of a ring round the glass."""
    return [(x0 + (x1 - x0) * i / n, y + sag * math.sin(math.pi * i / n)) for i in range(n + 1)]


def _hoop(q, x0, x1, y, h, sag, tones=(GOLD_LIGHT, GOLD, GOLD_DARK)):
    """A ring of metal round a cylinder, `h` high."""
    band = lambda a, b, e=0: [*_arc(x0 + e, x1 - e, y + a, sag), *reversed(_arc(x0 + e, x1 - e, y + b, sag))]
    q.put(q.mask(lambda p: p.poly(band(-2.4, h + 2.4, -2.4))), PLUM_DEEP)
    q.put(q.mask(lambda p: p.poly(band(0, h))), tones[1])
    q.put(q.mask(lambda p: p.poly(band(0, h * 0.26))), tones[0])
    q.put(q.mask(lambda p: p.poly(band(h * 0.74, h))), tones[2])


def _cable(q, points, wide, tone):
    q.put(q.mask(lambda p: p.line(points, wide + 3.2)), PLUM_DEEP)
    q.put(q.mask(lambda p: p.line(points, wide)), tone)
    q.put(q.mask(lambda p: p.line([(x - wide * 0.22, y) for x, y in points], wide * 0.26)), mix(tone, CREAM, 0.55))


def _bend(a, b, c, d, n=18):
    """A curve from `a` to `d` that `b` and `c` pull."""
    at = lambda u, k: (1 - u) ** 3 * a[k] + 3 * u * (1 - u) ** 2 * b[k] + 3 * u * u * (1 - u) * c[k] + u ** 3 * d[k]
    return [(at(i / n, 0), at(i / n, 1)) for i in range(n + 1)]


def tank_back(c, _k):
    """Behind her: a round of light on the wall, the cables to the ceiling and
    the water, brightest in the middle."""
    x0, y0, x1, y1 = WATER
    for r, tone in ((136, (72, 46, 82)), (113, (84, 56, 96)), (90, (100, 70, 114))):
        c.put(c.mask(lambda p: p.ellipse(110, 106, r)), tone)
    top = TANK_BACK[1]
    for a, b, wide, tone in TO_CEILING:
        _cable(c, _bend((a, top), (a, top + 60), (b, -40), (b, 14)), wide, tone)
    c.put(c.mask(box(98, top + 34, 122, top + 42)), PLUM_DEEP)
    c.put(c.mask(box(100, top + 36, 120, top + 40)), GOLD_LIGHT)
    glass = c.mask(box(x0, y0 - 6, x1, y1 + 6))
    c.put(c.mask(box(x0 - 5, y0 - 6, x1 + 5, y1 + 6)), PLUM_DEEP)
    c.put(glass, WATER_MID)
    c.put(glass * c.mask(lambda p: p.poly([*_arc(x0, x1, y1 - 26, 7), (x1, y1 + 8), (x0, y1 + 8)])), WATER_DEEP, 0.55)
    c.put(glass * c.mask(lambda p: p.poly([*_arc(x0, x1, y1 - 11, 7), (x1, y1 + 8), (x0, y1 + 8)])), WATER_DEEP)
    for x in (x0, x1 - 9):
        c.put(c.mask(box(x, y0, x + 9, y1)), WATER_DEEP, 0.35)


def _lights(c, points, u, size=1.0):
    """A light that runs along a cable, with a tail."""
    for back, r, tone in ((0.10, 0.7, CELL), (0.05, 1.0, CELL), (0.0, 1.5, (240, 255, 250))):
        if 0 <= u - back < 1:
            at = (u - back) * (len(points) - 1)
            n = int(at)
            (ax, ay), (bx, by) = points[n], points[min(n + 1, len(points) - 1)]
            x, y = ax + (bx - ax) * (at - n), ay + (by - ay) * (at - n)
            c.put(c.mask(lambda p: p.ellipse(x, y, (r + 0.7) * size)), (70, 170, 176))
            c.put(c.mask(lambda p: p.ellipse(x, y, r * size)), tone)


def tank_feed(c, _k, t):
    """The lights that come down the cables from the ceiling."""
    top = TANK_BACK[1]
    for j, (a, b, wide, _tone) in enumerate(TO_CEILING):
        points = _bend((a, top), (a, top + 60), (b, -40), (b, 14))
        for lag in (0.0, 0.5):
            _lights(c, points, (t + lag + j * 0.29) % 1.0, 0.9 + wide * 0.08)


def tank_bubbles(c, _k, t):
    """The shine of the glass, two strings of bubbles from the floor, and a
    few that come up alone."""
    x0, y0, x1, y1 = WATER
    glass = c.mask(box(x0, y0, x1, y1 + 2))
    # The shine of the glass: thin, so that it does not hide the water.
    c.put(c.mask(lambda p: [p.poly([(x, y0 + 10), (x + w, y0 + 11), (x + w - 1, low), (x, low)]) for x, w, low in ((x0 + 5, 3.4, y1 - 40), (x0 + 11, 1.4, y1 - 78), (x1 - 7, 1.8, y1 - 22))]), (206, 250, 238))
    for j, (x, start) in enumerate(((61, .00), (64, .22), (59, .41), (63, .63), (60, .86), (156, .10), (159, .35), (154, .52), (158, .78), (74, .47), (146, .92), (149, .69))):
        rise = (t + start) % 1.0
        # A bubble grows as it comes up.
        r = (1.3 + (j % 3) * 0.7) * (0.8 + 0.45 * rise)
        bx, by = x + 2.4 * math.sin(2 * math.pi * (2 * rise + j * 0.27)), y1 - (y1 - y0) * rise
        c.put(glass * c.mask(lambda p: p.ellipse(bx, by, r + 0.9)), WATER_DEEP)
        c.put(glass * c.mask(lambda p: p.ellipse(bx, by, r)), (214, 252, 240))
        c.put(glass * c.mask(lambda p: p.ellipse(bx + r * 0.25, by + r * 0.25, r * 0.55)), WATER_LIGHT)


def tank_lamps(c, _k, t):
    """Six lamps along the lower ring; the lit one goes round."""
    lit = int(t * 6) % 6
    for n in range(6):
        x = 59 + n * 20.4
        y = 186 + 6 * math.sin(math.pi * (x - 42) / 136)
        c.put(c.mask(lambda p: p.ellipse(x, y, 3.4)), PLUM_DEEP)
        c.put(c.mask(lambda p: p.ellipse(x, y, 2.3)), (244, 255, 250) if n == lit else CELL if (n + 1) % 6 == lit or (n - 1) % 6 == lit else (72, 140, 146))


def tank_slot(c, _k, t):
    """The slot in the lid: a light goes from end to end and back."""
    c.put(c.mask(box(92, 13, 128, 19)), PLUM_DEEP)
    c.put(c.mask(box(94, 14.5, 126, 17.5)), (72, 160, 160))
    x = 101 + 18 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
    c.put(c.mask(box(x - 7, 14.5, x + 7, 17.5)), CELL)
    c.put(c.mask(box(x - 3.5, 14.5, x + 3.5, 17.5)), (244, 255, 250))


def tank_wires(c, _k, t):
    """The light in the water, the cables from the lid into her hair, and two
    from the foot to her back. All of it sways, and lights run along the
    cables to her."""
    turn = 2 * math.pi * t
    wx0, wy0, wx1, wy1 = WATER
    water = c.mask(box(wx0, wy0, wx1, wy1 - 20))
    for a, b, d, e, lag in ((72, 88, 54, 90, 0.0), (130, 146, 128, 164, 2.1)):
        sway = 5 * math.sin(turn + lag)
        c.put(water * c.mask(lambda p: p.poly([(a, wy0), (b, wy0), (e + sway, wy1 - 20), (d + sway, wy1 - 20)])), mix(WATER_MID, WATER_LIGHT, 0.30))
    breath = 1.0 + 0.035 * math.sin(turn)
    c.put(water * c.mask(lambda p: p.ellipse(110, 108, 45 * breath, 70 * breath)), mix(WATER_MID, WATER_LIGHT, 0.42))
    c.put(water * c.mask(lambda p: p.ellipse(110, 104, 31 * breath, 53 * breath)), mix(WATER_MID, WATER_LIGHT, 0.66))
    for n, y in enumerate((wy0 + 8, wy0 + 15)):
        # The net of light under the surface.
        wave = [(wx0 + 6 * i, y + 2.2 * math.sin(turn + i * 0.9 + n * 1.8)) for i in range(21)]
        c.put(water * c.mask(lambda p: p.line(wave, 1.5 - 0.4 * n)), WATER_LIGHT)
    hx, hy = CROWN
    x0, _y0, x1, y1 = WATER
    ways = [(_bend((a, 40), (a + 1.5 * math.sin(turn + j), 58), (hx + (b - hx) * 2.3 + 2.4 * math.sin(turn + j * 1.3), hy - 26), (b, hy)), w, tone)
            for j, (a, b, w, tone) in enumerate(((62, 106, 3.0, (150, 92, 190)), (80, 107, 2.4, GOLD), (97, 109, 3.4, (112, 70, 160)), (123, 111, 3.4, (112, 70, 160)), (140, 113, 2.4, GOLD), (158, 114, 3.0, (150, 92, 190))))]
    ways += [(_bend((a, y1 + 4), (a + 3 * math.sin(turn + j), y1 - 34), (hx + s * 30, 150), (hx + s * 5, 132)), 2.8, (112, 70, 160)) for j, (a, s) in enumerate(((x0 + 14, -1), (x1 - 14, 1)))]
    for points, wide, tone in ways:
        _cable(c, points, wide, tone)
    for j, (points, _wide, _tone) in enumerate(ways):
        for lag in (0.0, 0.5):
            _lights(c, points, (t + lag + j * 0.37) % 1.0)


def tank_front(q, _k):
    """Before her: the lid and the foot."""
    # The lid: a stepped cap with a lit slot.
    q.put(q.mask(lambda p: p.poly([(80, 6), (140, 6), (150, 20), (166, 24), (170, 40), (50, 40), (54, 24), (70, 20)])), PLUM_DEEP)
    q.put(q.mask(lambda p: p.poly([(82, 8.5), (138, 8.5), (147, 22), (164, 26), (167, 38), (53, 38), (56, 26), (73, 22)])), PLUM)
    q.put(q.mask(lambda p: p.poly([(82, 8.5), (100, 8.5), (90, 22), (76, 26), (72, 38), (53, 38), (56, 26), (73, 22)])), PLUM_LIGHT)
    _hoop(q, 42, 178, 31, 13, 5)
    # The foot: two steps, a grille on each side and the firm's mark.
    q.put(q.mask(lambda p: p.poly([(46, 190), (174, 190), (182, 230), (38, 230)])), PLUM_DEEP)
    q.put(q.mask(lambda p: p.poly([(49, 192), (171, 192), (178, 227.5), (42, 227.5)])), PLUM)
    q.put(q.mask(lambda p: p.poly([(49, 192), (66, 192), (60, 227.5), (42, 227.5)])), PLUM_LIGHT, 0.6)
    q.put(q.mask(lambda p: [p.rect(x, y, x + 24, y + 2.6) for x in (62, 134) for y in (213, 218, 223)]), PLUM_DEEP)
    _hoop(q, 42, 178, 179, 14, 6)
    mark(q, 110, 215, 9)


def readout(c, _k, t):
    """A stand with a screen: one large trace, and under it a small one for
    each of her other bodies. They all beat at the same time."""
    def beat(u):
        u %= 1.0
        return 1.0 if 0.44 < u < 0.48 else -0.45 if 0.48 <= u < 0.52 else 0.22 if 0.60 < u < 0.68 else 0.0

    def still(q):
        q.put(q.mask(lambda p: (p.rect(37, 70, 47, 116), p.poly([(18, 126), (24, 112), (60, 112), (66, 126)]))), PLUM_DEEP)
        q.put(q.mask(lambda p: (p.rect(39.5, 72, 44.5, 114), p.poly([(21.5, 124), (26, 114.5), (58, 114.5), (62.5, 124)]))), GOLD)
        q.put(q.mask(lambda p: p.poly([(21.5, 124), (22.6, 121), (61.4, 121), (62.5, 124)])), GOLD_DARK)
        q.put(q.mask(box(0, 0, 84, 78)), PLUM_DEEP)
        q.put(q.mask(box(2.5, 2.5, 81.5, 75.5)), GOLD)
        q.put(q.mask(box(2.5, 71, 81.5, 75.5)), GOLD_DARK)
        q.put(q.mask(box(7, 7, 77, 69)), (34, 30, 58))
        q.put(q.mask(lambda p: [p.rect(9 + 17.2 * i, 40 + 9.6 * j, 24.2 + 17.2 * i, 47.6 + 9.6 * j) for i in range(4) for j in range(3) if i + 4 * j < 11]), (52, 48, 86))
    c.still("stand", still)

    def trace(x, y, w, h, n, wide):
        now = int(t * n)
        points = [(x + w * i / n, y - h * beat(i / n)) for i in range(n + 1)]
        c.put(c.mask(lambda p: p.line(points, wide)), (58, 128, 140))
        # The bright part goes off one end and comes in at the other.
        c.put(c.mask(lambda p: [p.line([points[m % n], points[m % n + 1]], wide * 1.25) for m in range(now - n // 3, now + 1)]), CELL)
        c.put(c.mask(lambda p: p.ellipse(*points[min(n, now + 1)], wide * 1.1)), (244, 255, 250))
    trace(10, 27, 64, 15, 48, 1.7)
    for n in range(11):
        trace(10 + 17.2 * (n % 4), 45 + 9.6 * (n // 4), 13.2, 3.6, 24, 0.9)


PIECES: Dict[str, Piece] = {
    "business_lane_brokerage": Piece((60, 952, 628, 1344), lane_brokerage),
    "business_associates_front": Piece((744, 464, 1736, 1344), associates_front),
    "business_associates_fire_escape": Piece((632, 512, 768, 984), associates_escape),
    "business_associates_roof_hut": Piece((784, 356, 920, 480), associates_hut),
    "business_associates_billboard": Piece((936, 136, 1744, 480), associates_billboard),
    "business_associates_lobby_bay": Piece((-1, 0, 302, 544), lobby_bay, body=(0, 0, 301, 544)),
    "business_associates_office_bay": Piece((-1, 0, 301, 296), office_bay, body=(0, 0, 300, 296)),
    "business_associates_top_bay": Piece((-1, 0, 301, 240), top_bay, body=(0, 0, 300, 240)),
    "business_associates_private_wall": Piece((0, 0, 608, 352), private_wall),
    "business_associates_slab": Piece((0, 0, 600, 24), slab),
    "business_associates_shaft": Piece((0, 0, 304, 320), T(shaft)),
    "business_associates_stairwell": Piece((968, 280, 1520, 576), T(stairwell), body=(972, 285.5, 1520, 576)),
    "business_associates_risers": Piece((944, 956, 1520, 1232), risers, body=(960, 966, 1504, 1232)),
    "business_associates_cabinets": Piece((16, 640, 496, 912), cabinets),
    "business_associates_set_flats": Piece((960, 320, 1500, 592), set_flats, body=(972, 336, 1488, 592)),
}
#: The single things: name, frame, how it is drawn, and the box that the rooms
#: place it by, when the art is larger than that box.
THINGS = (
    ("reception", (0, 0, 220, 76), reception, (0, 12.5, 220, 76)),
    ("sofa", (-3, -2, 135, 44), T(F.button_sofa), (0, 4, 132, 44)),
    ("plant", (-20, -12, 76, 96), T(F.broadleaf_plant), (0, 5, 56, 96)),
    ("coat_rack", (-4, -2, 56, 92), T(F.coat_stand), (1, 1, 51.25, 92)),
    ("spotlight", (0, 0, 48, 104), spotlight, (4.75, 0, 46.25, 104)),
    ("rope", (-2, 0, 82, 42), T(rope), (1, 1, 79, 42)),
    ("home_flat", (-2, -2, 262, 176), home_flat, (1.5, 0, 258.5, 176)),
    ("desk", (-16, 0, 186, 72), owner_desk, (0, 3, 170, 72)),
    ("microphone", (0, 0, 84, 74), T(F.singers_microphone), (5, .5, 80, 74)),
    ("print", (0, 0, 80, 74), print_of_mark, None),
)
PIECES.update({f"business_associates_{name}": Piece(frame, how, px=4, body=body) for name, frame, how, body in THINGS})
PIECES.update({f"business_associates_{name}": Piece((0, 0, w, h), how, px=4, ink=INK) for name, w, h, how in (("counter_window", 120, 132, queue_window), ("bookcase", 32, 112, bookcase))})
PIECES["business_associates_dinner"] = Piece((0, 0, 190, 58), dinner, px=4, ink=INK, frames=8, frame_ms=95, body=(8, 5.75, 184, 58))
PIECES["business_associates_water_cooler"] = Piece((0, 0, 34, 84), water_cooler, px=4, frames=24, frame_ms=110, body=(3, 2, 31, 84))
PIECES["business_associates_tank_back"] = Piece(TANK_BACK, tank_back, px=4, ink=INK)
PIECES["business_associates_tank_front"] = Piece(TANK_FRONT, tank_front, px=4, ink=INK)
#: Where each moving part of the tank is in its frame.
MOVING = {"wires": (50, 46, 170, 184), "feed": (50, -122, 170, 14), "bubbles": (50, 46, 170, 182), "lamps": (54, 182, 166, 198), "slot": (92, 13, 128, 19)}
for _name, _draw in (("wires", tank_wires), ("feed", tank_feed), ("bubbles", tank_bubbles), ("lamps", tank_lamps), ("slot", tank_slot)):
    PIECES[f"business_associates_tank_{_name}"] = Piece(MOVING[_name], _draw, px=3, frames=24, frame_ms=85)
PIECES["business_associates_readout"] = Piece((0, 0, 84, 126), readout, px=3, frames=24, frame_ms=70)

#: Three people fit on the sofa.
PIECES["business_associates_sofa"] = replace(PIECES["business_associates_sofa"], contacts=(("seat", (31, 24)), ("seat_2", (66, 24)), ("seat_3", (100, 24)),))

# The doors to the street, which open: each is a piece that its room places.
split_door(PIECES, "business_lane_brokerage", "business_lane_door", (DoorLeaf((343, 1246, 379, LANE)),))
TARGETS = targets(PIECES, PAL)

# ---------------------------------------------------------------------------
# The paternoster's car (a platform look, `platform_looks.ron`)
# ---------------------------------------------------------------------------

CAR_FRAME = (144, 128)
CAR_SPAN = (16.0, 128.0)
CAR_TOP = 104.0


TARGETS["business_paternoster_car"] = _publisher(
    "business_paternoster_car", "Paternoster Car", STILL, CAR_FRAME, lambda anim, i, n: F.open_car(CAR_FRAME, CAR_SPAN, CAR_TOP),
    {"top": ((CAR_SPAN[0] + CAR_SPAN[1]) / 2.0, CAR_TOP)}, "Scenery", ["prop", "platform", "business"])

__all__ = ["PAL", "PIECES", "TARGETS"]
