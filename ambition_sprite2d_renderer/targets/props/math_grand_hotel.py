"""Draw the hotel front, entrance pavilion, and aqueduct at Hotel Square."""

from __future__ import annotations

import math

from ._district_props import Piece, targets
from ._hotel_surfaces import infinity_path
from ._town_kit import mix, scale
from .math_hotel_exterior import arch, paint, rectangle
from .math_town_interiors import letters
from .math_town_terraces import PAL

FRONT_W, FRONT_H = 1256, 472
PORTICO_W, PORTICO_H = 420, 224
ORANGERY_W, ORANGERY_H = 252, 166
SPAN_W, SPAN_H = 320, 720

ROSE = (193, 133, 141)
BLUSH = (219, 163, 166)
STONE = (218, 188, 149)
CREAM = (249, 222, 179)
BRASS = (215, 162, 79)
SHADE = (112, 72, 92)
INK = (47, 40, 60)
SLATE = (70, 73, 97)
TEAL = (60, 96, 96)


def trim(c, left, right, y, depth=7):
    rectangle(c, left, y, right, y + depth, STONE)
    rectangle(c, left, y, right, y + 2, CREAM)
    rectangle(c, left, y + depth, right, y + depth + 3, SHADE)


def pilaster(c, x, top, bottom, width=16):
    rectangle(c, x - width / 2, top, x + width / 2, bottom, STONE)
    rectangle(c, x - width / 2 + 1, top, x - width / 2 + 4, bottom, CREAM)
    rectangle(c, x + width / 2 - 4, top, x + width / 2, bottom, scale(STONE, .78))
    for y in range(round(top) + 14, round(bottom), 19):
        c.line([(x - width / 2 + 2, y), (x + width / 2 - 1, y)], scale(STONE, .86), 1.)
    trim(c, x - width / 2 - 3, x + width / 2 + 3, top, 6)
    trim(c, x - width / 2 - 3, x + width / 2 + 3, bottom - 6, 6)


def wall(c, left, top, right, foot, color, course=18):
    rectangle(c, left, top, right, foot, color)
    for i, y in enumerate(range(top + course, foot, course)):
        c.line([(left, y), (right, y)], mix(color, SHADE, .25), 1.)
        for x in range(left + (15 if i % 2 else 39), right, 52):
            c.line([(x, y - course + 3), (x, y - 1)], mix(color, SHADE, .20), 1.)


def window(c, x, top, bottom, width, *, lit, balcony=False):
    r = width / 2
    arch(c, x + 2, top + 2, bottom + 4, r + 5, SHADE)
    arch(c, x, top, bottom, r + 3, STONE)
    arch(c, x, top + 4, bottom - 1, r, INK)
    glass = (221, 166, 99) if lit else (109, 110, 129)
    arch(c, x, top + 6, bottom - 4, r - 2.6, glass)
    c.poly([(x - r + 4, top + 15), (x - 3, top + 8), (x - 5, bottom - 5),
            (x - r + 4, bottom - 5)], (159, 96, 119) if lit else (90, 78, 107), None)
    c.poly([(x + r - 4, top + 15), (x + 4, top + 9), (x + 6, bottom - 5),
            (x + r - 4, bottom - 5)], (167, 108, 119) if lit else (83, 76, 106), None)
    for y in (top + 16, bottom - 13):
        c.line([(x - r + 3, y), (x + r - 3, y)], scale(STONE, .86), 1.5)
    c.line([(x, top + 7), (x, bottom - 4)], scale(STONE, .91), 1.5)
    trim(c, x - r - 7, x + r + 7, bottom, 4)
    if balcony:
        c.line([(x - r - 8, bottom - 14), (x + r + 8, bottom - 14)], SLATE, 1.7)
        for i in range(-3, 4):
            xx = x + i * (r + 6) / 3
            c.line([(xx, bottom - 14), (xx, bottom)], INK, 1.3)


def mansard(c, left, right, top, eave, inset):
    c.poly([(left, eave), (left + inset, top), (right - inset, top), (right, eave)], SLATE, None)
    for y in range(top + 4, eave, 7):
        edge = inset * (eave - y) / (eave - top)
        c.line([(left + edge, y), (right - edge, y)], scale(SLATE, .79), 1.2)
        for x in range(round(left + edge) + ((y // 7) % 2) * 6 + 7, round(right - edge), 13):
            c.line([(x, y), (x - 1, min(eave, y + 5))], scale(SLATE, .88), .8)
    c.line([(left + inset, top), (right - inset, top)], scale(CREAM, .78), 2.4)
    trim(c, left - 4, right + 4, eave, 6)


def crown(c, center, top, base, radius):
    ribs = [(center - radius, base), (center - radius * .89, top + 15), (center - radius * .39, top + 2),
            (center, top), (center + radius * .39, top + 2), (center + radius * .89, top + 15),
            (center + radius, base)]
    c.poly(ribs, SLATE, None)
    for x in (-.75, -.42, 0, .42, .75):
        c.line([(center + x * radius * .47, top + 2), (center + x * radius, base)], scale(SLATE, 1.27), 2.1)
    c.line([(center, top), (center, top - 25)], BRASS, 2.8)
    c.disk((center, top - 13), 4.7, CREAM, None)
    trim(c, center - radius - 4, center + radius + 4, base, 7)


def frontage(c, _kit):
    def draw(art):
        wall(art, 30, 149, 1226, 462, ROSE)
        mansard(art, 28, 1228, 109, 146, 45)
        for x in (298, 361, 424, 487, 769, 832, 895, 958):
            window(art, x, 114, 139, 15, lit=False)
        for center in (152, 1104):
            wall(art, center - 82, 105, center + 82, 462, BLUSH)
            crown(art, center, 37, 105, 80)
            for x in (center - 76, center + 76):
                pilaster(art, x, 119, 458, 18)
            for r, y in enumerate((129, 204, 280, 355)):
                window(art, center - 29, y, y + 48, 29, lit=r % 3 != 1, balcony=r == 1)
                window(art, center + 29, y, y + 48, 29, lit=r % 3 != 2, balcony=r == 1)
        for x in (260, 468, 788, 996):
            pilaster(art, x, 149, 462, 19)
        for i, x in enumerate((299, 365, 431, 825, 891, 957)):
            for j, y in enumerate((168, 235, 304, 377)):
                window(art, x, y, y + 48, 31, lit=(i * 3 + j * 5) % 7 != 2, balcony=j == 1)
        for y in (194, 269, 345, 432, 455):
            trim(art, 58, 1198, y, 6)
        wall(art, 471, 136, 785, 465, BLUSH)
        mansard(art, 461, 795, 94, 135, 39)
        art.poly([(469, 138), (511, 113), (557, 111), (628, 65), (699, 111), (745, 113),
                  (787, 138)], STONE, SHADE, 2)
        art.line([(477, 130), (556, 104), (628, 71), (700, 104), (779, 130)], CREAM, 4)
        art.oval((628, 112), 25, 18, SLATE, CREAM, 3)
        art.line(infinity_path(628, 112, 15, 5), BRASS, 2.3)
        for x in (488, 566, 690, 768):
            pilaster(art, x, 153, 451, 19)
        for x in (530, 726):
            for i, y in enumerate((160, 233, 306, 380)):
                window(art, x, y, y + 49, 31, lit=i != 2, balcony=i == 1)
        for y in (158, 240, 327):
            window(art, 628, y, y + 58, 63, lit=True, balcony=y == 240)
        for y in (222, 296, 445):
            trim(art, 476, 780, y, 7)
        trim(art, 24, 1232, 460, 11)
    paint(c, (FRONT_W, FRONT_H), draw)


def portico(c, _kit):
    def draw(art):
        wall(art, 93, 68, 327, 199, mix(ROSE, SHADE, .45), 15)
        art.poly([(83, 80), (116, 55), (155, 53), (210, 20), (265, 53), (304, 55), (337, 80)],
                 STONE, SHADE, 2)
        art.line([(88, 75), (156, 49), (210, 24), (264, 49), (332, 75)], CREAM, 4)
        art.oval((210, 47), 23, 13, SLATE, CREAM, 2)
        art.line(infinity_path(210, 47, 13, 4.8), BRASS, 1.9)
        arch(art, 210, 75, 200, 73, SHADE)
        arch(art, 210, 77, 200, 66, STONE)
        arch(art, 210, 84, 200, 58, INK)
        arch(art, 210, 92, 199, 49, (119, 105, 100))
        arch(art, 210, 99, 197, 42, TEAL)
        art.poly([(170, 174), (250, 174), (260, 199), (160, 199)], (119, 66, 77), None)
        art.line([(169, 176), (251, 176)], BRASS, 1.5)
        for x in (189, 210, 231):
            art.line([(x, 116 if x != 210 else 102), (x, 178)], BRASS, 2.4)
        for y in (120, 153):
            art.line([(170, y), (250, y)], BRASS, 2)
        for x in (110, 139, 281, 310):
            pilaster(art, x, 80, 200, 13)
        for x in (119, 301):
            art.line([(x, 127), (x, 144)], SLATE, 2.3)
            art.oval((x, 150), 6, 8, (238, 177, 97), BRASS, 1.5)
        trim(art, 78, 342, 77, 8)
        rectangle(art, 142, 58, 278, 75, SLATE)
        trim(art, 98, 322, 197, 6)
        for i, (left, right) in enumerate(((102, 318), (89, 331), (77, 343), (64, 356))):
            trim(art, left, right, 200 + i * 6, 4)
    paint(c, (PORTICO_W, PORTICO_H), draw)
    letters(c, "HYLBERT'S HOTEL", 210, 62, 9, CREAM, width=1.25, centre=True)


def orangery(c, _kit):
    def draw(art):
        wall(art, 11, 45, 241, 160, STONE, 14)
        mansard(art, 4, 248, 22, 45, 38)
        for i, x in enumerate((37, 81, 126, 171, 215)):
            window(art, x, 59, 149, 29, lit=i % 2 == 0)
        for x in (15, 59, 104, 149, 194, 237):
            pilaster(art, x, 54, 157, 10)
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
TARGETS = targets(PIECES, PAL)
