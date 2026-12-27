"""Draw the hotel front, entrance pavilion, and aqueduct at Hotel Square."""

from __future__ import annotations

import math

from ._district_props import DoorLeaf, Piece, split_door, targets
from ._hotel_surfaces import infinity_path
from ._town_kit import mix, scale
from .math_hotel_exterior import paint, rectangle
from .math_town_interiors import letters
from .math_town_terraces import PAL

FRONT_W, FRONT_H = 1256, 472
PORTICO_W, PORTICO_H = 420, 224
ORANGERY_W, ORANGERY_H = 252, 166
SPAN_W, SPAN_H = 320, 720

LIMESTONE = (189, 179, 147)
CREAM = (239, 221, 175)
SHADE = (81, 88, 81)
BRASS = (211, 160, 81)
COPPER = (72, 132, 124)
PATINA_LIGHT = (119, 168, 143)
GLASS = (49, 89, 98)
INK = (27, 49, 57)
AMBER = (237, 174, 95)


def trim(c, left, right, y, depth=7):
    rectangle(c, left, y, right, y + depth, LIMESTONE)
    rectangle(c, left, y, right, y + 2, CREAM)
    rectangle(c, left, y + depth, right, y + depth + 3, SHADE)


def wall(c, left, top, right, foot, color, course=18):
    rectangle(c, left, top, right, foot, color)
    for i, y in enumerate(range(top + course, foot, course)):
        c.line([(left, y), (right, y)], mix(color, SHADE, .31), 1.)
        for x in range(left + (15 if i % 2 else 39), right, 52):
            c.line([(x, y - course + 3), (x, y - 1)], mix(color, SHADE, .24), 1.)


def chamfer(left, top, right, bottom, cut):
    return [(left + cut, top), (right - cut, top), (right, top + cut),
            (right, bottom - cut), (right - cut, bottom), (left + cut, bottom),
            (left, bottom - cut), (left, top + cut)]


def beveled_glass(c, left, top, right, bottom, cut, color):
    c.poly(chamfer(left - 4, top - 4, right + 4, bottom + 4, cut + 2), SHADE, None)
    c.poly(chamfer(left, top, right, bottom, cut), color, INK, 1.5)
    c.line([(left + 2, bottom - cut), (left + 2, top + cut), (left + cut, top + 2),
            (right - cut, top + 2)], mix(color, CREAM, .47), 1.5)


def copper_roof(c, left, right, top, base, inset):
    c.poly([(left, base), (left + inset, top), (right - inset, top), (right, base)], COPPER, INK, 2)
    c.poly([(left + inset, top), (right - inset, top), (right, base),
            (right - inset * 1.7, base)], scale(COPPER, .77), None)
    for i in range(1, 8):
        offset = i / 8
        x0 = left + (right - left) * offset
        x1 = left + inset + (right - left - 2 * inset) * offset
        c.line([(x0, base), (x1, top)], scale(COPPER, .70), 2.2)
        c.line([(x0 + 2, base - 2), (x1 + 2, top + 1)], PATINA_LIGHT, 1.3)
    c.line([(left + inset, top), (right - inset, top)], PATINA_LIGHT, 3)
    trim(c, left - 3, right + 3, base, 5)


def buttress(c, x, top, foot, width):
    c.poly([(x - width / 2 + 8, top + 14), (x - width / 2 + 17, top),
            (x + width / 2 - 4, top), (x + width / 2 + 4, foot),
            (x - width / 2 - 4, foot)], LIMESTONE, SHADE, 1.7)
    c.poly([(x - width / 2 - 4, foot), (x - width / 2 + 8, top + 14),
            (x - width / 2 + 17, top), (x - width / 2 + 6, foot)], CREAM, None)
    c.poly([(x + width / 2 - 4, top), (x + width / 2 + 4, foot),
            (x + width / 2 - 4, foot), (x + width / 2 - 11, top)], scale(LIMESTONE, .76), None)
    for y in range(top + 31, foot, 29):
        c.line([(x - width / 2 + 6, y), (x + width / 2 - 4, y)], scale(LIMESTONE, .80), 1.25)


def window_band(c, left, top, right, height, count, seed):
    bottom = top + height
    beveled_glass(c, left, top, right, bottom, 9, GLASS)
    bay = (right - left) / count
    for i in range(count):
        x = left + i * bay
        lit = (i * 5 + seed * 3) % 11 < 5
        color = AMBER if lit else (81, 132, 133)
        x0, x1 = x + (10 if i == 0 else 4), x + bay - (10 if i == count - 1 else 3)
        rectangle(c, x0, top + 5, x1, bottom - 5, color)
        c.poly([(x0, bottom - 5), (x1 - 9, top + 5), (x1, top + 5),
                (x1, bottom - 5)], scale(color, .75), None)
        if i:
            c.line([(x, top + 2), (x, bottom - 2)], INK, 2.5)
            c.line([(x + 2, top + 3), (x + 2, bottom - 3)], BRASS, 1.2)
    c.line([(left + 11, bottom - 12), (right - 11, bottom - 12)], INK, 1.3)
    trim(c, left - 6, right + 6, bottom + 4, 4)


def lantern_window(c, x, y):
    c.poly(chamfer(x - 68, y - 68, x + 68, y + 68, 25), SHADE, INK, 2)
    c.poly(chamfer(x - 62, y - 62, x + 62, y + 62, 25), CREAM, None)
    beveled_glass(c, x - 53, y - 53, x + 53, y + 53, 21, GLASS)
    c.poly([(x - 52, y + 28), (x + 26, y - 51), (x + 51, y - 32),
            (x + 51, y + 3), (x + 4, y + 51), (x - 30, y + 51)], COPPER, None)
    c.poly([(x, y - 38), (x + 38, y), (x, y + 38), (x - 38, y)], INK, BRASS, 2.5)
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        c.line([(x + dx * 38, y + dy * 38), (x + dx * 52, y + dy * 52)], BRASS, 3)
    c.line(infinity_path(x, y, 25, 10), CREAM, 3.6)


def frontage(c, _kit):
    def draw(art):
        wall(art, 24, 293, 1232, 465, scale(LIMESTONE, .83), 20)
        copper_roof(art, 24, 1232, 268, 295, 38)
        window_band(art, 45, 316, 1210, 45, 19, 3)
        window_band(art, 45, 387, 1210, 54, 19, 5)

        wall(art, 147, 119, 490, 465, LIMESTONE)
        copper_roof(art, 147, 490, 84, 119, 27)
        wall(art, 64, 166, 321, 465, mix(LIMESTONE, COPPER, .18))
        copper_roof(art, 64, 321, 145, 166, 23)
        for row, y in enumerate((188, 256, 325, 391)):
            window_band(art, 86, y, 299, 43, 4, row)
        for row, y in enumerate((146, 206, 267, 328, 391)):
            window_band(art, 341, y, 468, 36, 3, row + 2)
        for x, top, width in ((82, 170, 25), (320, 122, 31), (484, 120, 27)):
            buttress(art, x, top, 461, width)

        wall(art, 765, 195, 1049, 465, LIMESTONE)
        copper_roof(art, 752, 1049, 166, 195, 28)
        wall(art, 970, 244, 1199, 465, mix(LIMESTONE, COPPER, .19))
        copper_roof(art, 970, 1199, 220, 244, 22)
        for row, y in enumerate((220, 282, 344, 405)):
            window_band(art, 787, y, 958, 36, 3, row + 1)
        for row, y in enumerate((269, 337, 405)):
            window_band(art, 992, y, 1176, 38, 4, row + 6)
        for x, top, width in ((772, 194, 26), (973, 246, 33), (1194, 245, 26)):
            buttress(art, x, top, 461, width)

        wall(art, 507, 127, 753, 466, mix(LIMESTONE, SHADE, .17))
        art.poly([(493, 145), (493, 98), (553, 39), (707, 39), (767, 98),
                  (767, 145)], COPPER, INK, 2)
        art.poly([(630, 39), (707, 39), (767, 98), (767, 145),
                  (719, 145), (719, 108)], scale(COPPER, .71), None)
        art.line([(493, 98), (553, 39), (707, 39), (767, 98)], PATINA_LIGHT, 4)
        for left, right in ((548, 522), (579, 565), (615, 605),
                            (645, 655), (681, 695), (712, 738)):
            rim_y = 39 + max(553 - left, left - 707, 0)
            art.line([(left, rim_y + 1), (right, 119)], mix(COPPER, PATINA_LIGHT, .56), 1.9)
        trim(art, 488, 772, 126, 7)
        beveled_glass(art, 545, 159, 715, 317, 28, INK)
        lantern_window(art, 630, 238)
        for x in (523, 737):
            buttress(art, x, 135, 451, 32)
        for x in (542, 718):
            art.line([(x, 145), (x, 289), (x + (15 if x < 630 else -15), 311)], BRASS, 2)
        trim(art, 24, 1232, 460, 10)
    paint(c, (FRONT_W, FRONT_H), draw)


def portico(c, _kit):
    def draw(art):
        outer = [(59, 200), (59, 102), (116, 50), (163, 40), (257, 40),
                 (304, 50), (361, 102), (361, 200)]
        art.poly(outer, LIMESTONE, SHADE, 2)
        art.poly([(59, 200), (59, 102), (116, 50), (163, 40), (151, 52), (73, 111),
                  (73, 200)], CREAM, None)
        art.poly([(257, 40), (304, 50), (361, 102), (361, 200), (339, 200),
                  (339, 109), (272, 56)], scale(LIMESTONE, .73), None)
        art.line([(79, 105), (124, 62), (160, 53), (260, 53), (296, 62),
                  (341, 105)], COPPER, 6)
        art.poly([(106, 200), (106, 109), (149, 75), (271, 75),
                  (314, 109), (314, 200)], SHADE, INK, 2)
        art.poly([(124, 200), (124, 118), (157, 92), (263, 92),
                  (296, 118), (296, 200)], INK, None)
        art.poly([(125, 119), (157, 92), (263, 92), (295, 119), (268, 132),
                  (248, 109), (172, 109), (151, 132)], scale(COPPER, .77), None)
        art.poly([(124, 118), (151, 132), (151, 185), (124, 200)], scale(LIMESTONE, .56), None)
        art.poly([(296, 118), (269, 132), (269, 185), (296, 200)], scale(LIMESTONE, .43), None)
        beveled_glass(art, 151, 112, 269, 193, 14, GLASS)
        for x in (157, 211):
            art.poly([(x, 132), (x + 50, 132), (x + 50, 186), (x, 186)],
                     COPPER, BRASS, 1.5)
            art.poly([(x + 3, 159), (x + 23, 135), (x + 45, 135), (x + 3, 181)],
                     PATINA_LIGHT, None)
        art.line([(210, 116), (210, 191)], INK, 3)
        for x in (203, 217):
            art.line([(x, 165), (x, 175)], CREAM, 2.8)
        art.poly([(151, 194), (269, 194), (285, 199), (135, 199)], BRASS, None)
        for x in (97, 323):
            c0 = chamfer(x - 8, 126, x + 8, 163, 5)
            art.poly(c0, INK, BRASS, 1.7)
            rectangle(art, x - 4, 133, x + 4, 156, AMBER)
        art.poly(chamfer(124, 58, 296, 77, 6), INK, BRASS, 1.5)
        trim(art, 98, 322, 197, 6)
        for i, (left, right) in enumerate(((102, 318), (89, 331), (77, 343), (64, 356))):
            trim(art, left, right, 200 + i * 6, 4)
    paint(c, (PORTICO_W, PORTICO_H), draw)
    letters(c, "HYLBERT'S HOTEL", 210, 62, 10, CREAM, width=1.4, centre=True)


def orangery(c, _kit):
    def draw(art):
        wall(art, 11, 93, 241, 160, LIMESTONE, 14)
        silhouette = [(11, 144), (11, 73), (55, 38), (197, 38), (241, 73), (241, 144)]
        art.poly(silhouette, GLASS, INK, 3)
        for left in (16, 60, 104, 148, 192):
            top = 42 + max(0, 56 - left - 16, left + 34 - 196) * .66
            art.poly([(left, 138), (left, top + 8), (left + 16, top),
                      (left + 41, top), (left + 41, 138)], scale(COPPER, .86), None)
            art.poly([(left, 138), (left, top + 7), (left + 38, top),
                      (left + 41, top + 17)], PATINA_LIGHT, None)
            art.line([(left, top + 8), (left, 138)], BRASS, 2.5)
        art.line(silhouette[1:5], CREAM, 3)
        art.line([(10, 76), (242, 76)], INK, 5)
        art.line([(10, 73), (242, 73)], BRASS, 2)
        for x, h in ((43, 17), (80, 28), (123, 21), (159, 32), (202, 25)):
            art.oval((x, 132 - h * .46), 12, h, (52, 90, 65), None)
            art.oval((x - 3, 130 - h * .58), 6, h * .7, (95, 133, 79), None)
            rectangle(art, x - 8, 131, x + 8, 139, BRASS)
        trim(art, 6, 246, 140)
        trim(art, 6, 246, 156)
    paint(c, (ORANGERY_W, ORANGERY_H), draw)


def aqueduct(c, _kit):
    def vault(art, radius, top, bottom, fill):
        spring = 148
        rim = [(177 + radius * math.cos(t), spring + (spring - top) * math.sin(t))
               for t in (math.pi + i * math.pi / 32 for i in range(33))]
        art.poly([(177 - radius, bottom), *rim, (177 + radius, bottom)], fill, None)

    def draw(art):
        stone = (179, 166, 152)
        wall(art, 0, 16, SPAN_W, 162, stone, 12)
        wall(art, 0, 106, 36, SPAN_H, scale(stone, .88), 15)
        wall(art, 303, 106, SPAN_W, SPAN_H, scale(stone, .88), 15)
        art.poly([(36, 155), (53, 168), (53, SPAN_H), (36, SPAN_H)], scale(stone, .67), None)
        vault(art, 135, 48, 163, scale(stone, .74))
        vault(art, 126, 57, 165, (0, 0, 0, 0))
        for angle in range(16, 179, 15):
            t = math.radians(angle)
            art.line([(177 - 129 * math.cos(t), 162 - 106 * math.sin(t)),
                      (177 - 138 * math.cos(t), 162 - 114 * math.sin(t))], scale(stone, .57), 1.8)
        trim(art, 0, SPAN_W, 17, 8)
        trim(art, 0, 57, 163, 8)
        trim(art, 300, SPAN_W, 163, 8)
        trim(art, 0, 57, SPAN_H - 13, 12)
        trim(art, 300, SPAN_W, SPAN_H - 13, 12)
        rectangle(art, 0, 0, SPAN_W, 12, scale(stone, .92))
        art.line([(0, 1), (SPAN_W, 1)], CREAM, 2.3)
        for x in range(6, SPAN_W, 18):
            art.line([(x, 3), (x, 9)], scale(stone, .74), 2)
    paint(c, (SPAN_W, SPAN_H), draw)


PIECES = {
    "math_grand_hotel_front": Piece((0, 0, FRONT_W, FRONT_H), frontage),
    "math_grand_hotel_portico": Piece((0, 0, PORTICO_W, PORTICO_H), portico),
    "math_grand_hotel_orangery": Piece((0, 0, ORANGERY_W, ORANGERY_H), orangery),
    "math_grand_hotel_aqueduct": Piece((0, 0, SPAN_W, SPAN_H), aqueduct),
}
# The doors to the street, which open: each is a piece that its room places.
split_door(PIECES, "math_grand_hotel_portico", "math_grand_hotel_doors", (DoorLeaf((155, 132, 210, 194)), DoorLeaf((210, 132, 265, 194), hinge="right")))
TARGETS = targets(PIECES, PAL)
