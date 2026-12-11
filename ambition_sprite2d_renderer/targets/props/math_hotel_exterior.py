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

TOWER_W, TOWER_H = 560, 486
HALF_WIDTH, HALF_DEPTH = 232, 112
GALLERY_DEPTH = 36
PITCH, BAND = 79, 50
TILT = .12
BASE = 470
TURNS = 6
STAIR_START, STAIR_END = .895, .976
TURN_PHASE = (0., .28, .325, .425, .50, .75, .793, .875, .895, .959, 1.)
TURN_X = (-159, 180, 232, 232, 180, -159, -232, -232, -217, -187, -159)
TURN_Z = (112, 112, 76, -76, -112, -112, -76, 43, 61, 96, 112)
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


def height(turn):
    """Raise each turn in the stair bay at the west bend."""
    floor = math.floor(turn)
    flight = (turn - floor - STAIR_START) / (STAIR_END - STAIR_START)
    return PITCH * (floor + min(1., max(0., flight)))


def point(turn, up=0., inset=0.):
    """Project a point on the gallery wall or roof."""
    phase = turn % 1
    x = np.interp(phase, TURN_PHASE, TURN_X) * (1 - inset / HALF_WIDTH)
    z = depth(turn) * (HALF_DEPTH - inset)
    return (TOWER_W / 2 + x, BASE - height(turn) - up + TILT * z)


def depth(turn):
    return np.interp(turn % 1, TURN_PHASE, TURN_Z) / HALF_DEPTH


def shade(turn):
    """Use one light level for each wall face."""
    phase = turn % 1
    if phase < .28:
        return .96
    if phase < .50:
        return .64
    if phase < STAIR_START:
        return .70
    return .83


def wall(a, b, top, bottom, inset=0.):
    return [point(a, top, inset), point(b, top, inset),
            point(b, bottom, inset), point(a, bottom, inset)]


def back_gallery(c, a, b):
    """Show the inner wall of the return beside the core."""
    c.poly(wall(a, b, BAND + 4, -10), scale(TEAL, .47), None)
    c.poly(wall(a, b, BAND + 4, BAND + 1), scale(STONE, .66), None)
    c.poly(wall(a, b, BAND + 4, -10, GALLERY_DEPTH), scale(TEAL, .66), None)
    c.poly(wall(a, b, 6, 2, GALLERY_DEPTH), scale(BRASS, .76), None)
    c.poly(wall(a, b, -2, -10, GALLERY_DEPTH), scale(INK, .8), None)
    roof(c, a, b)


def roof(c, a, b):
    """The roof faces up, so one light holds all the way round."""
    c.poly([point(a, BAND + 4), point(b, BAND + 4),
            point(b, BAND + 4, GALLERY_DEPTH), point(a, BAND + 4, GALLERY_DEPTH)], scale(GREEN, .80), None)


def front_gallery(c, a, b):
    light = shade((a + b) / 2)
    roof(c, a, b)
    c.poly(wall(a, b, BAND + 4, -10), scale(STONE, light), None)
    c.poly(wall(a, b, BAND - 6, 4), scale(TEAL, light), None)
    c.poly(wall(a, b, -2, -10), scale(INK, .85), None)
    c.poly(wall(a, b, BAND + 5, BAND + 1), scale(CREAM, light), None)
    c.poly(wall(a, b, 6, 3), scale(BRASS, light), None)
    phase = (a + b) / 2 % 1
    if STAIR_START < phase < STAIR_END:
        c.poly(wall(a, b, BAND - 10, 9), scale(INK, .88), None)
        c.poly(wall(a, b, BAND - 13, 12), mix(TEAL, INK, .35), None)
        c.poly(wall(a, b, BAND - 13, BAND - 16), scale(CREAM, .63), None)


def hall_windows(c, turn):
    """Place six window bays on the level hall."""
    for i in range(6):
        a = turn + .012 + .044 * i
        b = a + .033
        glow = (174 + i % 3 * 7, 137, 88)
        c.poly(wall(a, b, BAND - 10, 12), scale(INK, .9), None)
        c.poly(wall(a + .002, b - .002, BAND - 13, 15), glow, None)
        c.poly(wall(a + .002, b - .002, BAND - 13, BAND - 21), mix(CREAM, glow, .22), None)
        mid = (a + b) / 2
        c.line([point(mid, BAND - 13), point(mid, 15)], scale(COPPER, .72), 1.3)
    for a, b in ((.286, .3), (.305, .318)):
        c.poly(wall(turn + a, turn + b, BAND - 10, 12), scale(INK, .93), None)
        c.poly(wall(turn + a + .002, turn + b - .002, BAND - 13, 15), (128, 105, 75), None)


def stair_glazing(c, turn):
    """Divide the west stair window into three panes."""
    for part in (1 / 3, 2 / 3):
        mullion = turn + STAIR_START + part * (STAIR_END - STAIR_START)
        c.line([point(mullion, BAND - 12), point(mullion, 12)], scale(STONE, .74), 1.7)


def core(c):
    """Draw the stone core between the galleries."""
    x = TOWER_W / 2
    rectangle(c, x - 155, 0, x + 155, TOWER_H, scale(STONE, .61))
    rectangle(c, x - 155, 0, x - 132, TOWER_H, scale(STONE, .47))
    rectangle(c, x + 132, 0, x + 155, TOWER_H, scale(STONE, .52))
    for floor in range(TURNS + 2):
        y = BASE - PITCH * (floor - .55)
        for offset in (-112, -56, 0, 56, 112):
            arch(c, x + offset, y - 47, y, 9, scale(INK, .85))
            arch(c, x + offset, y - 44, y - 2, 6, (148, 116, 78))


def helix(c, _kit):
    horizon = [a - (b - a) * z0 / (z1 - z0)
               for (a, b), (z0, z1) in zip(zip(TURN_PHASE, TURN_PHASE[1:]), zip(TURN_Z, TURN_Z[1:]))
               if z0 * z1 < 0]
    phases = sorted({*TURN_PHASE, *horizon, STAIR_END})
    spans = [(f + a, f + b)
             for f in range(-1, TURNS + 1) for a, b in zip(phases, phases[1:])]
    back = [s for s in spans if depth(sum(s) / 2) < 0]
    front = [s for s in spans if depth(sum(s) / 2) >= 0]

    def draw(art):
        for a, b in sorted(back, key=lambda s: depth(sum(s) / 2)):
            back_gallery(art, a, b)
        core(art)
        # Far to near, so each turn passes in front where it comes round.
        for a, b in sorted(front, key=lambda s: depth(sum(s) / 2)):
            front_gallery(art, a, b)
        for turn in range(-1, TURNS + 1):
            hall_windows(art, turn)
            stair_glazing(art, turn)
    paint(c, (TOWER_W, TOWER_H), draw)
    c.alpha *= np.clip((c.y - 4) / 90, 0, 1)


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
