"""Crumb's bakery inside (`evil_crumbs_bakery`, the Evil dimension), in
Lower Godwin: two ovens for two breads, and behind the flour, the press.

Use the room dimensions in `evil_moor/make_specs.py`.

- `bakery_room`: whitewash and timber; the door out; the castle's oven
  (black iron, the crest on its door, its loaves black and stamped) and the
  hamlet's (brick, glowing, its loaves round and soft); shelves of both;
  the counter; flour sacks stacked high, and behind them a printing press,
  a line of wet sheets pegged up to dry, a stack of the Lower Godwin
  Gazette.

Animations: ``idle``, 1 frame. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .evil_forest_props import PAL

W, FLOOR, CEIL = 1024, 384, 32
WHITEWASH = (214, 204, 186)
TIMBER = (60, 44, 34)
BRICK = (150, 76, 56)
IRON = (40, 38, 42)
CREST = (150, 30, 30)
FIRE = (255, 150, 60)
LOAF = (196, 140, 80)
BLACK_LOAF = (52, 44, 40)
SACK = (200, 186, 150)
PAPER = (230, 222, 200)
INK = (30, 28, 30)
BEAM = (91, 58, 41)
EDGE = (185, 122, 74)


def board(c, x0, x1, y0, y1):
    c.put(c.mask(box(x0, y0, x1, y1)), BEAM)
    c.put(c.mask(box(x0 + 3, y0 + 3, x1 - 3, y1 - 3)), TIMBER)


def shelf(c, x0, x1, y, legs):
    for x in legs:
        c.put(c.mask(lambda p: p.poly([(x - 4, y + 14), (x + 14, y + 14), (x + 3, y + 35), (x - 4, y + 35)])), TIMBER)
    c.put(c.mask(box(x0, y, x1, y + 16)), BEAM)
    c.put(c.mask(box(x0, y, x1, y + 4)), EDGE)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 9, 1.3) for x in range(x0 + 9, x1, 26)]), TIMBER)


def room(c, k):
    rng = c.rand("bakery")
    wall = c.mask(box(16, CEIL, W - 16, FLOOR))
    c.put(wall, WHITEWASH)
    c.tone(wall * (c.noise("bakery_wash", 20, 8, 2) - 0.5), 0.1)
    c.put(c.mask(box(16, CEIL, W - 16, CEIL + 14)), TIMBER)
    c.put(c.mask(lambda p: [p.rect(x, CEIL, x + 10, FLOOR) for x in (16, 400, 700, W - 26)]), TIMBER)
    c.put(c.mask(box(16, FLOOR - 20, W - 16, FLOOR)), mix(WHITEWASH, TIMBER, 0.4))
    c.put(c.mask(box(704, 46, 998, FLOOR)), (163, 139, 120))
    c.put(c.mask(lambda p: (p.rect(720, 178, 991, FLOOR), p.ellipse(855.5, 178, 135.5, 64))), (96, 71, 58))
    c.put(c.mask(box(720, 178, 728, FLOOR)), BEAM)
    c.put(c.mask(box(983, 178, 991, FLOOR)), BEAM)
    # Worn plaster, timber pegs and a course of skirting stones.
    c.put(wall * c.mask(lambda p: [p.rect(x, FLOOR - 20, x + 1.5, FLOOR) for x in range(16, W - 16, 29)]), TIMBER, .4)
    c.put(c.mask(lambda p: [p.rect(x + 2, CEIL + 16, x + 3.4, FLOOR - 20) for x in (16, 400, 700, W - 26)]), EDGE, .5)
    c.put(c.mask(lambda p: [p.ellipse(x + 5, y, 1.7) for x in (16, 400, 700, W - 26) for y in (60, 190, 310)]), (36, 29, 27))
    c.put(c.mask(lambda p: p.line([(720, 178), (729, 153), (765, 128), (810, 116), (855, 114), (901, 116), (946, 128), (982, 153), (991, 178)], 6)), BEAM)
    # The door out (the room's door zone, x 40..88).
    c.put(c.mask(box(34, FLOOR - 104, 94, FLOOR)), TIMBER)
    c.put(c.mask(box(40, FLOOR - 96, 88, FLOOR)), (90, 64, 44))
    c.put(c.mask(lambda p: p.ellipse(80, FLOOR - 50, 2.4)), (190, 160, 90))
    c.put(c.mask(lambda p: [p.rect(x, FLOOR - 95, x + 1.1, FLOOR) for x in range(45, 88, 8)]), TIMBER)
    c.put(c.mask(lambda p: [p.rect(40, y, 88, y + 3) for y in (FLOOR - 87, FLOOR - 18)]), BEAM)
    c.put(c.mask(lambda p: [p.rect(41, y, 52, y + 4) for y in (FLOOR - 85, FLOOR - 20)]), IRON)
    # The castle's oven: black iron, the crest, its loaves black and stamped.
    o0, o1 = 130, 250
    c.put(c.mask(box(o0, FLOOR - 120, o1, FLOOR)), IRON)
    c.put(c.mask(box(o0 + 3, FLOOR - 117, o1 - 3, FLOOR - 4)), (63, 62, 67))
    c.put(c.mask(box(o0 + 7, FLOOR - 109, o1 - 7, FLOOR - 100)), (104, 100, 100))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 2) for x in (o0 + 9, o1 - 9) for y in (FLOOR - 111, FLOOR - 31, FLOOR - 9)]), (143, 138, 129))
    c.put(c.mask(box(o0 + 17, FLOOR - 94, o1 - 17, FLOOR - 37)), (23, 22, 25))
    c.put(c.mask(box(o0 + 20, FLOOR - 90, o1 - 20, FLOOR - 40)), (47, 46, 50))
    c.put(c.mask(lambda p: p.poly([(190, FLOOR - 84), (204, FLOOR - 78), (200, FLOOR - 56), (190, FLOOR - 48), (180, FLOOR - 56), (176, FLOOR - 78)])), CREST)
    c.put(c.mask(lambda p: (p.rect(o0 + 19, FLOOR - 86, o0 + 27, FLOOR - 81), p.rect(o0 + 19, FLOOR - 49, o0 + 27, FLOOR - 44), p.rect(o1 - 30, FLOOR - 74, o1 - 23, FLOOR - 60))), (143, 135, 127))
    c.put(c.mask(box(o0 + 18, FLOOR - 26, o1 - 18, FLOOR - 9)), (25, 24, 27))
    c.put(c.mask(lambda p: [p.rect(x, FLOOR - 22, x + 3, FLOOR - 13) for x in range(o0 + 24, o1 - 22, 7)]), (114, 107, 103))
    c.put(c.mask(box(o0 + 40, FLOOR - 150, o0 + 60, FLOOR - 120)), IRON)
    c.put(c.mask(box(173, 46, 187, 234)), scale(IRON, 1.18))
    c.put(c.mask(lambda p: [p.rect(170, y, 190, y + 4) for y in (62, 108, 154, 200, 230)]), (102, 99, 98))
    c.put(c.mask(box(175, 46, 177, 234)), (116, 110, 104), .55)
    # The hamlet's oven: brick, its mouth glowing.
    h0, h1 = 260, 390
    oven = c.mask(lambda p: (p.rect(h0, FLOOR - 100, h1, FLOOR), p.ellipse((h0 + h1) / 2, FLOOR - 100, (h1 - h0) / 2, 30)))
    c.put(oven, BRICK)
    c.put(oven * c.mask(lambda p: [p.rect(h0, y, h1, y + 1.4) for y in range(FLOOR - 120, FLOOR, 10)]), scale(BRICK, 0.7))
    c.put(oven * c.mask(lambda p: [p.rect(x, y, x + 1.4, y + 10) for row, y in enumerate(range(FLOOR - 120, FLOOR, 10)) for x in range(h0 + (row % 2) * 12, h1, 24)]), (78, 48, 41), .7)
    c.tone(oven * np.clip((c.x - h0) / (h1 - h0), 0, 1), -.2)
    # Refractory voussoirs around the oven opening, before painting its mouth.
    c.put(c.mask(lambda p: (p.rect(h0 + 26, FLOOR - 57, h1 - 26, FLOOR - 15), p.ellipse((h0 + h1)/2, FLOOR - 57, 39, 21))), (210, 151, 94))
    mouth = c.mask(lambda p: (p.rect(h0 + 34, FLOOR - 56, h1 - 34, FLOOR - 20), p.ellipse((h0 + h1) / 2, FLOOR - 56, (h1 - h0) / 2 - 34, 12)))
    c.put(mouth, (60, 20, 10))
    # Glowing logs and curved, overlapping flame shapes within the mouth.
    c.put(mouth * c.mask(lambda p: [p.line([(x - 8, FLOOR - 25), (x + 8, FLOOR - 28)], 5) for x in range(h0 + 43, h1 - 35, 10)]), (99, 45, 28))
    for x in range(h0 + 43, h1 - 39, 10):
        height = rng.uniform(16, 24)
        c.put(mouth * c.mask(lambda p: p.poly([(x - 6, FLOOR - 24), (x - 5, FLOOR - 32), (x - 1, FLOOR - 24 - height * .67), (x - 2, FLOOR - 24 - height), (x + 5, FLOOR - 24 - height * .66), (x + 7, FLOOR - 32), (x + 7, FLOOR - 24)])), FIRE)
        c.put(mouth * c.mask(lambda p: p.poly([(x - 3, FLOOR - 24), (x, FLOOR - 35), (x + 4, FLOOR - 30), (x + 5, FLOOR - 24)])), (255, 218, 127))
    c.light(c.mask(lambda p: p.ellipse((h0 + h1) / 2, FLOOR - 40, 70, 40), blur=14), FIRE, 0.4)
    c.put(c.mask(box(310, 46, 336, 253)), scale(BRICK, 0.65))
    c.put(c.mask(lambda p: [p.rect(310, y, 336, y + 1.5) for y in range(61, 253, 14)]), scale(BRICK, 0.48))
    # Peel and flour paddle hanging above the ovens, well clear of the deck.
    c.put(c.mask(box(209, 112, 288, 117)), BEAM)
    c.put(c.mask(lambda p: (p.line([(226, 118), (226, 182)], 3), p.poly([(218, 180), (234, 180), (237, 198), (215, 198)]), p.line([(269, 118), (269, 178)], 3), p.ellipse(269, 184, 9, 11))), (142, 98, 61))
    c.put(c.mask(lambda p: [p.ellipse(x, 115, 2) for x in (218, 280)]), IRON)
    # Shelves of both breads, the counter.
    for y in (120, 170):
        c.put(c.mask(lambda p: p.rect(430, y, 680, y + 6)), TIMBER)
    c.put(c.mask(lambda p: [p.rect(x, 104, x + 22, 120) for x in range(440, 540, 26)]), BLACK_LOAF)
    c.put(c.mask(lambda p: [p.rect(x + 4, 110, x + 18, 113) for x in range(440, 540, 26)]), CREST)
    c.put(c.mask(lambda p: [p.ellipse(x, 160, 14, 10) for x in range(570, 680, 28)]), LOAF)
    c.put(c.mask(lambda p: [p.ellipse(x, 160, 14, 10) for x in range(450, 560, 28)]), LOAF)
    c.put(c.mask(lambda p: [p.line([(x - 6, 156), (x + 6, 154)], 1) for x in range(450, 680, 28)]), scale(LOAF, 0.7))
    # Baked crust, score marks and pressed red stamps on the black loaves.
    c.put(c.mask(lambda p: [p.line([(x + 2, 105), (x + 20, 105)], 1.5) for x in range(440, 540, 26)]), (112, 90, 65))
    c.put(c.mask(lambda p: [p.line([(x - 7, 154), (x - 4, 158), (x + 5, 156)], 1.7) for x in (*range(450, 560, 28), *range(570, 680, 28))]), (241, 188, 110))
    c.put(c.mask(box(436, 344, 668, FLOOR)), TIMBER)
    c.put(c.mask(lambda p: [p.rect(x, 352, x + 62, FLOOR - 5) for x in (443, 514, 585)]), BEAM)
    c.put(c.mask(lambda p: [p.rect(x + 4, 356, x + 58, FLOOR - 9) for x in (443, 514, 585)]), (123, 84, 56))
    c.put(c.mask(lambda p: [p.ring(x, 361, 3, 1.2) for x in (474, 545, 616)]), (193, 157, 92))
    c.put(c.mask(lambda p: [p.ellipse(x, 330, 14, 8) for x in (470, 520)]), LOAF)
    board(c, 448, 648, 73, 102)
    board(c, 448, 648, 121, 150)
    c.put(c.mask(lambda p: [p.rect(x, 333, x + 6, FLOOR) for x in (103, 165)]), TIMBER)
    shelf(c, 96, 176, 320, ())
    shelf(c, 192, 400, 256, (217, 378))
    shelf(c, 416, 688, 240, (436, 530, 667))
    shelf(c, 432, 672, 336, ())
    # Cast-iron screw press with a real platen, type bed and screw handle.
    px0, px1 = 860, 980
    c.put(c.mask(lambda p: (p.rect(px0, FLOOR - 70, px1, FLOOR - 60), [p.rect(x, FLOOR - 60, x + 9, FLOOR) for x in (px0 + 4, px1 - 13)])), IRON)
    c.put(c.mask(lambda p: [p.line([(x, FLOOR - 58), (x + dx, FLOOR - 12)], 5) for x, dx in ((px0 + 9, 26), (px1 - 9, -26))]), (56, 52, 54))
    for x in (px0 + 17, px1 - 22):
        c.put(c.mask(box(x, FLOOR - 143, x + 6, FLOOR - 78)), IRON)
        c.put(c.mask(box(x + 1, FLOOR - 141, x + 2.5, FLOOR - 81)), (120, 112, 105))
    c.put(c.mask(box(px0 + 9, FLOOR - 154, px1 - 9, FLOOR - 142)), IRON)
    c.put(c.mask(box(px0 + 12, FLOOR - 153, px1 - 12, FLOOR - 150)), (118, 109, 104))
    c.put(c.mask(box(px0 + 53, FLOOR - 143, px0 + 65, FLOOR - 93)), (91, 86, 83))
    c.put(c.mask(lambda p: [p.line([(px0 + 53, y + 3), (px0 + 65, y)], 1.5) for y in range(FLOOR - 141, FLOOR - 95, 5)]), IRON)
    c.put(c.mask(lambda p: (p.line([(px0 + 29, FLOOR - 127), (px1 - 4, FLOOR - 117)], 4), p.ellipse(px0 + 29, FLOOR - 127, 4), p.ellipse(px1 - 4, FLOOR - 117, 4))), (142, 125, 96))
    c.put(c.mask(box(px0 + 29, FLOOR - 94, px1 - 28, FLOOR - 83)), IRON)
    c.put(c.mask(box(px0 + 24, FLOOR - 83, px1 - 23, FLOOR - 79)), (112, 106, 101))
    c.put(c.mask(box(px0 + 10, FLOOR - 78, px1 - 10, FLOOR - 70)), PAPER)
    c.put(c.mask(lambda p: [p.rect(px0 + 34, y, px1 - 31, y + 1) for y in range(FLOOR - 77, FLOOR - 71, 2)]), INK)
    # The Gazette drying on a line, and stacked.
    c.put(c.mask(lambda p: p.line([(752, 94), (988, 101)], 1)), TIMBER)
    for x in range(771, 984, 46):
        c.put(c.mask(box(x, 100, x + 30, 137)), PAPER)
        c.put(c.mask(lambda p: (p.rect(x + 3, 104, x + 27, 109), [p.rect(x + 3, y, x + 27, y + 1) for y in range(112, 134, 4)])), INK, 0.7)
        c.put(c.mask(lambda p: p.rect(x + 13, 95, x + 17, 103)), TIMBER)
    board(c, 746, 982, 141, 176)
    c.put(c.mask(lambda p: (p.rect(966, 185, 978, 204), p.ellipse(972, 183, 4, 6))), (255, 194, 100))
    c.light(c.mask(lambda p: p.ellipse(969, 211, 55, 73), blur=16), (255, 190, 110), 0.25)
    c.put(c.mask(lambda p: [p.rect(870, y, 920, y + 3) for y in range(FLOOR - 96, FLOOR - 72, 4)]), PAPER)
    for x, y in ((731, FLOOR), (770, FLOOR), (810, FLOOR), (849, FLOOR),
                 (751, 352), (790, 352), (838, 352), (765, 320)):
        c.put(c.mask(lambda p: (p.ellipse(x, y - 17, 22, 17), p.rect(x - 22, y - 17, x + 22, y))), SACK)
        bag = c.mask(lambda p: (p.ellipse(x, y - 17, 22, 17), p.rect(x - 22, y - 17, x + 22, y)))
        c.tone(bag * np.clip((c.x - x) / 22, -1, 1), -.20)
        c.put(c.mask(lambda p: (p.line([(x - 7, y - 27), (x - 15, y - 16), (x - 14, y - 5)], 1.3), p.line([(x + 12, y - 15), (x + 8, y - 5)], 1.1))), (128, 106, 79), .6)
        c.put(c.mask(lambda p: p.poly([(x - 8, y - 32), (x + 8, y - 32), (x + 5, y - 23), (x - 5, y - 23)])), SACK)
        c.put(c.mask(box(x - 7, y - 25, x + 7, y - 22)), (120, 100, 80))
        c.put(c.mask(lambda p: p.line([(x - 5, y - 24), (x - 11, y - 20), (x - 5, y - 19)], 1)), (120, 100, 80))
    shelf(c, 704, 800, 304, (718, 777))
    shelf(c, 832, 912, 352, (845, 887))


PIECES: Dict[str, Piece] = {
    "bakery_room": Piece((16, CEIL, W - 16, FLOOR), room),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
