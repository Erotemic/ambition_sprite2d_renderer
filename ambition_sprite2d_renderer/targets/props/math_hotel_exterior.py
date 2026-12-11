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

TOWER_W, TOWER_H = 448, 486
# The gallery runs round a stadium: a straight front, a round east bend, a
# straight back and a round west bend. The front (one floor) and the back are
# level; each bend climbs half a pitch (the stairs in the game).
RUN, BEND = 120, 56          # half front run; bend radius
DEPTH = 30                   # gallery depth, outer wall to core
PITCH, BAND = 108, 50        # turn height; gallery wall height
TILT = .32                   # view from above: near points lower
BASE = 470                   # screen y of turn 0's floor
TURNS = 4
_ARCS = (2 * RUN, math.pi * BEND, 2 * RUN, math.pi * BEND)
_STOPS = np.cumsum((0., *_ARCS)) / sum(_ARCS)
LEVEL = _STOPS[1]            # the level part of a turn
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


def stadium(phase, inset=0.):
    """Return (x, z, normal) on the gallery's outer wall, `inset` inward."""
    radius = BEND - inset
    if phase < _STOPS[1]:
        f = phase / _STOPS[1]
        return -RUN + 2 * RUN * f, radius, (0., 1.)
    if phase < _STOPS[2]:
        a = math.pi * (phase - _STOPS[1]) / (_STOPS[2] - _STOPS[1])
        return RUN + radius * math.sin(a), radius * math.cos(a), (math.sin(a), math.cos(a))
    if phase < _STOPS[3]:
        f = (phase - _STOPS[2]) / (_STOPS[3] - _STOPS[2])
        return RUN - 2 * RUN * f, -radius, (0., -1.)
    a = math.pi * (phase - _STOPS[3]) / (1 - _STOPS[3])
    return -RUN - radius * math.sin(a), -radius * math.cos(a), (-math.sin(a), -math.cos(a))


def height(turn):
    """Level along the front and the back; each bend climbs half a pitch."""
    floor = math.floor(turn)
    phase = turn - floor
    climb = (np.interp(phase, _STOPS[1:3], (0., .5))
             + np.interp(phase, (_STOPS[3], 1.), (0., .5)))
    return PITCH * (floor + climb)


def point(turn, up=0., inset=0.):
    x, z, _ = stadium(turn % 1, inset)
    return TOWER_W / 2 + x, BASE - height(turn) - up + TILT * z


def wall(a, b, top, bottom, inset=0.):
    return [point(a, top, inset), point(b, top, inset),
            point(b, bottom, inset), point(a, bottom, inset)]


def shade(turn):
    """Light from the upper west; walls facing away stay dark."""
    _, _, (nx, nz) = stadium(turn % 1)
    return .50 + .50 * max(0., -.55 * nx + .84 * nz)


def gallery(c, a, b, *, front):
    light = shade((a + b) / 2)
    if not front:
        # Seen from inside: the far wall and its windows, in shadow.
        c.poly(wall(a, b, BAND, -8, DEPTH), scale(STONE, .42), None)
        c.poly(wall(a, b, BAND - 10, 12, DEPTH), scale(TEAL, .36), None)
        return
    c.poly(wall(a, b, BAND + 4, -10), scale(STONE, light), None)
    c.poly(wall(a, b, BAND - 6, 4), scale(TEAL, light), None)
    c.poly(wall(a, b, -2, -10), scale(INK, .85), None)
    c.poly([point(a, BAND + 4), point(b, BAND + 4),
            point(b, BAND + 4, DEPTH), point(a, BAND + 4, DEPTH)], scale(GREEN, light), None)
    c.poly(wall(a, b, BAND + 5, BAND + 1), scale(CREAM, light), None)
    c.poly(wall(a, b, 6, 3), scale(BRASS, light), None)


def windows(c, floor):
    """Six lit bays along the level front; a rail climbs the east bend."""
    run = LEVEL / 6
    for i in range(6):
        a = floor + i * run + run * .14
        b = floor + (i + 1) * run - run * .14
        c.poly(wall(a, b, BAND - 10, 12), scale(INK, .9), None)
        c.poly(wall(a + .002, b - .002, BAND - 13, 15), (179 + (i % 3) * 11, 139, 87), None)
        c.poly(wall(a + .002, b - .002, BAND - 13, BAND - 22), CREAM, None)
        mid = (a + b) / 2
        c.line([point(mid, BAND - 13), point(mid, 15)], scale(COPPER, .7), 1.6)
    # Tall stair windows round the east bend, stepping up with the treads.
    for i in range(3):
        a = floor + _STOPS[1] + (i + .25) * (_STOPS[2] - _STOPS[1]) / 6
        b = a + (_STOPS[2] - _STOPS[1]) / 10
        c.poly([point(a, BAND - 8), point(b, BAND - 8), point(b, 10), point(a, 10)],
               scale((150, 120, 80), shade(a)), None)
    for a, b in ((LEVEL - .02, (_STOPS[1] + _STOPS[2]) / 2),
                 ((_STOPS[3] + 1) / 2, 1.)):
        rail = [point(floor + t, 26) for t in np.linspace(a, b, 24)]
        c.line(rail, CLARET, 3.4)
        c.line(rail, BRASS, 1.2)


def core(c):
    """The stone core seen between the turns, with its own windows."""
    x0, x1 = TOWER_W / 2 - RUN - BEND + DEPTH, TOWER_W / 2 + RUN + BEND - DEPTH
    top, bottom = 0, BASE + 4
    c.poly([(x0, top), (x1, top), (x1, bottom), (x0, bottom)], scale(STONE, .58), None)
    for x in np.linspace(x0, x1, 9):
        c.line([(x, top), (x, bottom)], scale(STONE, .48), 3)
    for i in range(TURNS + 1):
        y = BASE - PITCH * (i + .5) - 12
        for j in range(8):
            x = x0 + (j + .5) * (x1 - x0) / 8
            arch(c, x, y - 18, y + 14, 7, scale(INK, .8))
            arch(c, x, y - 15, y + 12, 5, (200, 150, 92))
    # Round the core's edges so it reads as a drum, not a slab.
    for k, f in enumerate(np.linspace(0, 1, 10)):
        d = 1 - .45 * f
        w = 3 + 2 * k
        c.poly([(x0, top), (x0 + w, top), (x0 + w, bottom), (x0, bottom)], scale(STONE, .58 * d), None)
        c.poly([(x1 - w, top), (x1, top), (x1, bottom), (x1 - w, bottom)], scale(STONE, .50 * d), None)


def helix(c, _kit):
    steps = 240

    def segments(front):
        for floor in range(-1, TURNS):
            for i in range(steps):
                a, b = floor + i / steps, floor + (i + 1) / steps
                _, z, _ = stadium(((a + b) / 2) % 1)
                if (z >= 0) == front:
                    yield floor, a, b

    def draw(art):
        for _, a, b in segments(front=False):
            gallery(art, a, b, front=False)
        core(art)
        # Higher turns first, so each bend passes in front of the turn above.
        for floor, a, b in sorted(segments(front=True), key=lambda s: -s[1]):
            gallery(art, a, b, front=True)
        for floor in range(-1, TURNS):
            windows(art, floor)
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
