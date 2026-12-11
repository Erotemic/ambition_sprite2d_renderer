"""Draw the bluff, the hotel helix, and the public stairs."""

from __future__ import annotations

import math
from functools import partial

import numpy as np

from ...authoring.common_draw import Canvas
from ._district_props import Piece, targets
from ._hotel_surfaces import infinity_path
from ._town_kit import mix, scale
from .math_town_terraces import PAL

STONE = (188, 164, 128)
CREAM = (239, 216, 166)
COPPER = (169, 104, 62)
BRASS = (225, 178, 103)
TEAL = (59, 108, 108)
GREEN = (88, 146, 130)
INK = (45, 48, 64)
CLARET = (128, 54, 64)

TOWER_W, TOWER_H = 448, 456
HELIX_HALF_WIDTH, HELIX_HALF_DEPTH = 176, 132
HELIX_PITCH, HELIX_TURNS = 61, 7
STAIR_START, STAIR_END = .294, .426
BLUFF_W, BLUFF_H = 712, 186
STAIR_W, STAIR_H = 528, 762
PAVILION_W, PAVILION_H = 260, 200

COMMONS_WALK = ((0, 196), (178, 32), (782, 32), (930, 196))
GARDEN_WALK = ((0, 185), (104, 129), (294, 129), (372, 80), (596, 80),
               (684, 32), (978, 32), (1066, 80), (1412, 80), (1528, 185))


def rectangle(c, x0, y0, x1, y1, fill):
    c.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, None)


def arch(c, x, top, bottom, radius, fill):
    rim = [(x + radius * math.cos(t), top + radius * (1 + math.sin(t)))
           for t in np.linspace(math.pi, math.tau, 25)]
    c.poly([(x - radius, bottom), *rim, (x + radius, bottom)], fill, None)


def paint(c, size, draw):
    """Paint the architecture at the prop's sample scale."""
    art = Canvas(size, super_scale=c.W // size[0])
    draw(art)
    pixels = np.asarray(art.image)
    c.rgb[:] = pixels[:, :, :3]
    c.alpha[:] = pixels[:, :, 3] / 255


def rise(turn):
    """Keep the floor level until it reaches the east stairs."""
    floor = math.floor(turn)
    flight = (turn - floor - STAIR_START) / (STAIR_END - STAIR_START)
    return HELIX_PITCH * (floor + min(1., max(0., flight)))


def gallery_point(turn, inset=0, elevation=0):
    """Place a point on one repeated turn of the gallery."""
    half = HELIX_HALF_WIDTH - inset
    depth = HELIX_HALF_DEPTH - inset
    stops = (0., .225, .250, .475, .500, .725, .750, .975, 1.)
    xs = (-half + 14, half - 84, half - 68, half, half - 14,
          -half + 14, -half, -half, -half + 14)
    zs = (depth, depth, depth - 15, -depth + 24, -depth,
          -depth, -depth + 15, depth - 15, depth)
    phase = turn % 1
    x, z = np.interp(phase, stops, xs), np.interp(phase, stops, zs)
    return x, rise(turn) + elevation, z


def helix_point(turn, inset=0, elevation=0):
    """Project the gallery from the front."""
    x, height, z = gallery_point(turn, inset, elevation)
    return TOWER_W / 2 + x, 420 - height + .085 * z


def gallery_face(start, end, high, low):
    return [helix_point(start, 0, high), helix_point(end, 0, high),
            helix_point(end, 0, low), helix_point(start, 0, low)]


def gallery_segment(c, turn, end):
    phase = (turn + end) / 2 % 1
    light = .98 if phase < .25 else .82 if phase < .50 else .63
    c.poly(gallery_face(turn, end, 45, -11), scale(STONE, light), None)
    c.poly(gallery_face(turn, end, 39, 5), scale(TEAL, light), None)
    c.poly(gallery_face(turn, end, 5, -6), scale(TEAL, light * .78), None)
    c.poly(gallery_face(turn, end, -6, -11), scale(INK, .8), None)
    c.poly([helix_point(turn, 0, 45), helix_point(end, 0, 45),
            helix_point(end, 41, 45), helix_point(turn, 41, 45)], scale(GREEN, light), None)
    c.poly(gallery_face(turn, end, 46, 42), scale(CREAM, light), None)
    c.poly(gallery_face(turn, end, 8, 6), scale(BRASS, light), None)


def gallery_windows(c, floor):
    """Light the six bays and the windows on the stair flight."""
    for i in range(6):
        start = floor + .008 + i * .0355
        end = start + .0295
        c.poly(gallery_face(start, end, 37, 10), scale(INK, .90), None)
        c.poly(gallery_face(start + .002, end - .002, 34, 13), (128, 116, 89), None)
        c.poly(gallery_face(start + .004, end - .005, 32, 17), (179 + (i % 3) * 11, 139, 87), None)
        c.poly(gallery_face(start + .004, end - .005, 32, 29), CREAM, None)
        mid = (start + end) / 2
        c.line([helix_point(mid, 0, 33), helix_point(mid, 0, 14)], scale(COPPER, .7), 1.6)
    for start, end in ((.257, .312), (.319, .379), (.386, .445), (.452, .470)):
        c.poly(gallery_face(floor + start, floor + end, 37, 10), (40, 61, 68), None)
        c.poly(gallery_face(floor + start + .003, floor + end - .003, 34, 14), (104, 122, 109), None)
        c.line([helix_point(floor + start + .003, 0, 33),
                helix_point(floor + end - .003, 0, 33)], scale(CREAM, .8), 1.8)
    for i in range(9):
        a = floor + STAIR_START + i * (STAIR_END - STAIR_START) / 9
        b = a + (STAIR_END - STAIR_START) / 9
        riser = rise(b) - rise(a)
        tread = [helix_point(a, 0, 25), helix_point(b, 0, 25 - riser),
                 helix_point(b, 0, 25)]
        c.line(tread, CLARET, 3.5)
        c.line(tread, BRASS, 1.1)


def gallery_number(c, floor):
    """Mark the number of complete turns beside the stair."""
    x, y = helix_point(floor + .240, 0, 24)
    rectangle(c, x - 8, y - 10, x + 8, y + 10, scale(COPPER, .83))
    rectangle(c, x - 6.5, y - 8.5, x + 6.5, y + 8.5, INK)
    points = [(-3, -5), (3, -5), (3, 0), (3, 5), (-3, 5), (-3, 0)]
    strokes = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 0), (5, 2)]
    digits = ("abcdef", "bc", "abged", "abgcd", "fbgc", "afgcd", "afgecd")
    for stroke in digits[floor]:
        a, b = strokes[ord(stroke) - ord("a")]
        c.line([(x + points[a][0], y + points[a][1]),
                (x + points[b][0], y + points[b][1])], CREAM, 1.3)


def gallery_turn(c, floor, *, front):
    start = floor if front else floor + .5
    step = 1 / 120
    for i in range(60):
        gallery_segment(c, start + i * step, start + (i + 1) * step)
    if front:
        gallery_windows(c, floor)
        gallery_number(c, floor)


def lightwell(c):
    """Draw the stone piers and the windows between them."""
    x = TOWER_W / 2
    shape = 67
    for tier in range(HELIX_TURNS + 1):
        y = 435 - HELIX_PITCH * tier
        c.poly([(x - shape, y), (x - shape, y - 67),
                (x + shape, y - 67), (x + shape, y)], INK, None)
        c.poly([(x - shape + 3, y - 2), (x - shape + 3, y - 67),
                (x + shape - 8, y - 67), (x + shape - 8, y - 2)], scale(STONE, .69), None)
        for i in (-1, 0, 1):
            wx = x + i * shape * .49
            arch(c, wx, y - 52, y - 12, shape * .18, scale(TEAL, .58))
            arch(c, wx - 1, y - 48, y - 16, shape * .13, (207, 157, 94))
            c.line([(wx, y - 44), (wx, y - 16)], scale(COPPER, .56), 1.8)
        c.line([(x - shape, y - 5), (x + shape, y - 5)], CREAM, 3)
        c.line([(x - shape + 3, y - 9), (x - shape + 3, y - 64)], STONE, 3.5)


def helix(c, _kit):
    def draw(art):
        for floor in range(HELIX_TURNS):
            gallery_turn(art, floor, front=False)
        lightwell(art)
        for floor in range(HELIX_TURNS):
            gallery_turn(art, floor, front=True)
        rectangle(art, 192, 412, 255, 455, scale(TEAL, .75))
        art.line([(194, 420), (252, 420)], BRASS, 3)
    paint(c, (TOWER_W, TOWER_H), draw)
    c.alpha *= np.clip((c.y - 6) / 30, 0, 1)


def bluff(c, _kit):
    def draw(art):
        crest = [(0, 170), (144, 90), (584, 90), (712, 170)]
        art.poly([*crest, (712, BLUFF_H - 1), (0, BLUFF_H - 1)], (115, 103, 94), None)
        for i, (a, b) in enumerate(zip(crest, crest[1:])):
            art.poly([a, b, (b[0], b[1] + 13), (a[0], a[1] + 13)], scale(STONE, .85 - i * .04), None)
        for x in range(2, BLUFF_W, 17):
            y = max(91, 170 - x * 80 / 144, 90 + (x - 584) * 80 / 128)
            art.line([(x, y + 15), (x + 6, y + 25), (x - 4, BLUFF_H - 1)], scale(STONE, .70 + .09 * (x % 3)), 3)
        art.line(crest, CREAM, 3)
        for x in (178, 220, 512, 554):
            arch(art, x, 31, 90, 16, scale(STONE, .74))
            arch(art, x, 36, 88, 12, scale(TEAL, .65))
            arch(art, x - 1, 40, 87, 9, (213, 164, 99))
        rectangle(art, 249, 40, 479, 90, STONE)
        art.poly([(238, 42), (253, 23), (476, 23), (490, 42)], TEAL, INK, 2)
        for x in range(255, 476, 18):
            art.line([(x, 24), (x - 8, 40)], GREEN, 1.4)
        rectangle(art, 247, 39, 481, 47, COPPER)
        arch(art, 364, 43, 90, 28, INK)
        arch(art, 364, 45, 90, 25, BRASS)
        arch(art, 364, 49, 90, 21, scale(TEAL, .67))
        art.line([(364, 52), (364, 88)], CREAM, 1.6)
        art.line([(346, 76), (381, 62)], GREEN, 1.4)
        art.oval((364, 16), 35, 13, INK, COPPER, 2)
        art.line(infinity_path(364, 16, 23, 7), BRASS, 2)
        for x in (263, 465):
            art.line([(x, 48), (x, 90)], CREAM, 6)
    paint(c, (BLUFF_W, BLUFF_H), draw)


def stair(c, _kit):
    def draw(art):
        for x in (35, 492):
            rectangle(art, x, 17, x + 11, STAIR_H - 1, scale(STONE, .68))
            art.line([(x + 2, 17), (x + 2, STAIR_H - 2)], STONE, 2.2)
        for i in range(5):
            left_y, right_y = STAIR_H - 1 - i * 144, STAIR_H - 1 - (i + 1) * 144
            if i % 2 == 0:
                left_y, right_y = right_y, left_y
            course = [(36, left_y), (72, left_y), (452, right_y), (503, right_y)]
            art.poly([*course, *[(x, y + 9) for x, y in course[::-1]]], scale(STONE, .69), None)
            art.line(course, CREAM, 2.8)
            art.line([(x, y - 31) for x, y in course], scale(TEAL, .64), 3)
            for j in range(16):
                f = j / 15
                x = 72 + f * 380
                y = left_y + (right_y - left_y) * f
                art.line([(x, y), (x, y - 31)], scale(TEAL, .80), 1.5)
                art.disk((x, y - 31), 2.0, BRASS, None)
            for x, y in (course[0], course[-1]):
                art.line([(x, y), (x, y - 38)], COPPER, 3.2)
                art.oval((x, y - 40), 4.8, 5.7, BRASS, None)
    paint(c, (STAIR_W, STAIR_H), draw)


def pavilion(c, _kit):
    def draw(art):
        rectangle(art, 8, 184, 252, 199, scale(STONE, .73))
        for i in range(4):
            x = 37 + i * 62
            rectangle(art, x - 5, 67, x + 5, 183, STONE)
            art.line([(x - 4, 68), (x - 4, 180)], CREAM, 2)
            rectangle(art, x - 11, 176, x + 11, 184, scale(STONE, .78))
        art.poly([(7, 73), (31, 37), (229, 37), (253, 73)], TEAL, INK, 2)
        for row, y in enumerate((40, 50, 60)):
            for x in range(33 + row * 3, 235 - row * 3, 10):
                art.poly([(x, y), (x + 5, y + 10), (x - 5, y + 10)], mix(TEAL, GREEN, .46), None)
        rectangle(art, 10, 70, 250, 80, COPPER)
        for x in (66, 128, 190):
            art.poly([(x, 21), (x + 15, 29), (x + 15, 45), (x, 54),
                      (x - 15, 45), (x - 15, 29)], TEAL, BRASS, 2)
            art.disk((x, 37), 4, CREAM, None)
            art.line([(x, 79), (x, 104)], COPPER, 1.8)
            art.oval((x, 108), 5.8, 8.5, CREAM, COPPER, 1.6)
    paint(c, (PAVILION_W, PAVILION_H), draw)


def walkway(c, _kit, *, course, rail, steps=()):
    """Draw the deck at the same height as its collision chain."""
    def draw(art):
        for (x0, y0), (x1, y1) in zip(course, course[1:]):
            art.poly([(x0, y0), (x1, y1), (x1, y1 + 16), (x0, y0 + 16)], scale(STONE, .77), None)
            for x in range(x0 + 12, x1, 24):
                y = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
                art.line([(x, y + 5), (x - 5, y + 15)], scale(STONE, .59), 1.4)
                if y > course[-1][1] - 12:
                    continue
                art.line([(x, y), (x, y - rail)], scale(TEAL, .89), 2.4)
                art.disk((x, y - rail), 2, BRASS, None)
        art.line(course, CREAM, 3.5)
        art.line([(x, y - rail) for x, y in course], scale(TEAL, .75), 3)
        for x, y, width in steps:
            rectangle(art, x, y, x + width, y + 9, scale(STONE, .70))
            art.line([(x, y), (x + width, y)], CREAM, 3)
    paint(c, (course[-1][0], course[-1][1] + 18), draw)


PIECES = {
    "math_hotel_helix": Piece((0, 0, TOWER_W, TOWER_H), helix),
    "math_hotel_bluff": Piece((0, 0, BLUFF_W, BLUFF_H), bluff),
    "math_gate_bluff_stair": Piece((0, 0, STAIR_W, STAIR_H), stair),
    "math_tessellation_pavilion": Piece((0, 0, PAVILION_W, PAVILION_H), pavilion),
    "math_commons_walkway": Piece((0, 0, 930, 214), partial(
        walkway, course=COMMONS_WALK, rail=29, steps=((122, 113, 75), (778, 113, 80)),
    )),
    "math_garden_walkway": Piece((0, 0, 1528, 203), partial(walkway, course=GARDEN_WALK, rail=22)),
}
TARGETS = targets(PIECES, PAL)
