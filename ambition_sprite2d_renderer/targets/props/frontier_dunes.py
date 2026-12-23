"""Draw the East Dunes: a grand hotel that the sand has buried to its eaves,
the sand yacht that goes over the far dune, and what lies out there.

Each piece is in its own coordinates, its top left at (0, 0). The sizes are
those of `generators/frontier/east_dunes.py`. The hotel is one picture, cut
through from its attic to its lobby: its floors are drawn where the room has
its hidden solids.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, scale
from .frontier_slice_props import _RAIL_GLYPHS as GLYPHS, PAL, PLANK, PLANK_DARK, RAIL_IRON

SAND, SAND_LIGHT, SAND_DARK = (214, 170, 116), (242, 212, 160), (150, 106, 70)
INK = (38, 30, 32)
PAPER, PAPER_DARK, WAINSCOT = (122, 50, 52), (92, 38, 44), (84, 54, 40)
BOARD, BOARD_LIGHT = (132, 90, 56), (186, 138, 88)
CREAM, GOLD, GOLD_DARK = (232, 214, 178), (222, 172, 84), (146, 100, 46)
CARPET = (58, 88, 96)
VOID = (40, 32, 40)
BONE, BONE_DARK = (232, 220, 192), (168, 146, 116)
CANVAS, CANVAS_DARK = (226, 206, 168), (178, 72, 50)

#: The hotel, in its own coordinates. The heights are the tops of its floors.
HOTEL = (912, 512)
ROOF, ATTIC, UPPER, LOBBY = 0, 144, 320, 512
SLAB = 16
#: The holes in the floors, and the lift's shaft at the east wall.
ROOF_HOLE, ATTIC_HOLE, UPPER_HOLE = (160, 240), (528, 608), (96, 176)
SHAFT = (768, 880)
EAST_WALL = 880


def _words(c, text, x, y, size, width, colour, back=INK):
    """Letters of a sign, `size` high from `y`, from `x`."""
    lines, at = [], x
    for letter in text:
        for stroke in GLYPHS.get(letter, []):
            lines.append([(at + px * size, y + py * size) for px, py in stroke])
        at += size * (.92 if letter != " " else .55)
    c.put(c.mask(lambda p: [p.line(line, width + 2.4) for line in lines]), back)
    c.put(c.mask(lambda p: [p.line(line, width) for line in lines]), colour)


def _drift(c, x0, x1, foot, high, tag, lean=.5, blunt=1.6):
    """A heap of blown sand: its top at `lean` of the way from x0 to x1."""
    rng = c.rand("drift", tag)
    top = x0 + (x1 - x0) * lean
    ridge = [(x0, foot)]
    for n in range(1, 12):
        x = x0 + (x1 - x0) * n / 12
        k = (x - x0) / (top - x0) if x < top else (x1 - x) / (x1 - top)
        ridge.append((x, foot - high * math.sin(max(0, k) * math.pi / 2) ** blunt + rng.uniform(-1, 1)))
    ridge.append((x1, foot))
    heap = c.mask(lambda p: p.poly(ridge))
    c.put(c.mask(lambda p: p.line(ridge, 2.4)), SAND_DARK)
    c.put(heap, SAND)
    c.tone(heap * np.clip((c.y - foot + high) / max(high, 1), 0, 1), -.24)
    c.put(heap * c.mask(lambda p: [p.line([(x, y + 5 + 7 * n) for x, y in ridge], 1.2) for n in range(int(high / 7) + 1)]), SAND_DARK, .3)
    c.put(c.mask(lambda p: p.line(ridge[1:-1], 1.6)), SAND_LIGHT)


def _fall(c, x, y0, y1, w):
    """Sand that runs in a thin stream from a crack."""
    stream = [(x - w / 2, y0), (x + w / 2, y0), (x + w * .8, y1), (x - w * .8, y1)]
    c.put(c.mask(lambda p: p.poly(stream), blur=.8), SAND_LIGHT, .72)
    c.put(c.mask(lambda p: [p.line([(x + d, y0), (x + d * 1.5, y1)], .8) for d in (-w * .3, w * .1, w * .35)]), SAND_DARK, .5)


def _wall(c, x0, y0, x1, y1, tag, colour):
    """Striped wallpaper over a wainscot, with a rail between them."""
    face = c.mask(box(x0, y0, x1, y1))
    c.put(face, colour)
    c.put(face * c.mask(lambda p: [p.rect(x, y0, x + 9, y1) for x in range(x0, x1, 26)]), scale(colour, .82))
    c.put(face * c.mask(lambda p: [p.ellipse(x + 17, y, 2.2, 3.4) for x in range(x0, x1, 26) for y in range(y0 + 14, y1, 24)]), GOLD_DARK, .6)
    rail = y1 - 44
    c.put(c.mask(box(x0, rail, x1, y1)), WAINSCOT)
    c.put(c.mask(lambda p: [p.rect(x + 4, rail + 10, x + 32, y1 - 7) for x in range(x0, x1 - 30, 38)]), scale(WAINSCOT, .76))
    c.put(c.mask(lambda p: [p.line([(x + 4, y1 - 7), (x + 32, y1 - 7), (x + 32, rail + 10)], 1.4) for x in range(x0, x1 - 30, 38)]), scale(WAINSCOT, 1.4))
    c.put(c.mask(box(x0, rail - 2, x1, rail + 4)), BOARD_LIGHT)
    c.put(c.mask(box(x0, rail + 3, x1, rail + 5)), INK, .6)
    c.tone(face * (c.noise(("damp", tag), 7, 4, 3) - .5), .34)


def _door(c, x, foot, number):
    """A guest's door, 44 by 92."""
    c.put(c.mask(box(x - 5, foot - 97, x + 49, foot)), INK)
    c.put(c.mask(box(x - 3, foot - 95, x + 47, foot)), BOARD_LIGHT)
    c.put(c.mask(box(x, foot - 92, x + 44, foot)), BOARD)
    for y0, y1 in ((foot - 86, foot - 50), (foot - 42, foot - 8)):
        c.put(c.mask(lambda p: [p.rect(x + 6, y0, x + 19, y1), p.rect(x + 25, y0, x + 38, y1)]), PLANK_DARK)
    c.put(c.mask(lambda p: p.ellipse(x + 38, foot - 46, 2.6)), GOLD)
    plate = c.mask(box(x + 11, foot - 82, x + 33, foot - 68))
    c.put(plate, GOLD)
    wide = 7 * len(number)
    _words(c, number, x + 22 - wide / 2, foot - 79, 8, 1.3, INK, GOLD)


def _lamp(c, x, y, lit=True):
    """A gas lamp on the wall, and its light."""
    c.put(c.mask(lambda p: p.line([(x, y + 12), (x, y + 4)], 3)), GOLD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x, y, 7, 8)), INK)
    c.put(c.mask(lambda p: p.ellipse(x, y, 5.4, 6.4)), (255, 224, 150) if lit else (120, 116, 110))
    if lit:
        c.light(np.clip(1 - np.hypot(c.x - x, (c.y - y) * 1.1) / 105, 0, 1) ** 1.6, (255, 176, 92), .5)


def _window(c, x, y, w, h):
    """A window that looks on sand: panes, and a slope of it inside."""
    c.put(c.mask(box(x - 4, y - 4, x + w + 4, y + h + 4)), BOARD_LIGHT)
    c.put(c.mask(box(x, y, x + w, y + h)), SAND_DARK)
    c.put(c.mask(lambda p: p.poly([(x, y + h * .3), (x + w, y + h * .12), (x + w, y + h), (x, y + h)])), SAND)
    c.put(c.mask(lambda p: [p.line([(x, y + h * k), (x + w, y + h * (k - .18))], 1.2) for k in (.45, .62, .8, .97)]), SAND_DARK, .6)
    c.put(c.mask(lambda p: [p.rect(x + w / 2 - 1.5, y, x + w / 2 + 1.5, y + h), p.rect(x, y + h / 2 - 1.5, x + w, y + h / 2 + 1.5)]), BOARD_LIGHT)


def _slab(c, x0, x1, y, deep=SLAB):
    """The cut end of a floor: boards on joists."""
    c.put(c.mask(box(x0, y, x1, y + deep)), INK)
    c.put(c.mask(box(x0, y, x1, y + 5)), BOARD_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, y, x + 1.3, y + 5) for x in range(int(x0) + 14, int(x1), 23)]), PLANK_DARK)
    c.put(c.mask(lambda p: [p.rect(x, y + 6.5, min(x + 13, x1), y + deep - 1.5) for x in range(int(x0) + 3, int(x1) - 4, 25)]), BOARD)


def _piano(c, x, foot):
    c.put(c.mask(lambda p: [p.rect(x, foot - 58, x + 86, foot - 4), p.rect(x - 4, foot - 62, x + 90, foot - 56), p.rect(x - 2, foot - 34, x + 88, foot - 24)]), INK)
    c.put(c.mask(lambda p: [p.rect(x + 2, foot - 55, x + 84, foot - 36), p.rect(x + 4, foot - 23, x + 82, foot - 6)]), (84, 46, 34))
    c.put(c.mask(box(x + 1, foot - 32, x + 85, foot - 28)), CREAM)
    c.put(c.mask(lambda p: [p.rect(x + 4 + 6 * n, foot - 32, x + 7 + 6 * n, foot - 29.5) for n in range(13) if n % 7 not in (2, 6)]), INK)
    c.put(c.mask(lambda p: [p.poly([(x + 28, foot - 52), (x + 58, foot - 52), (x + 58, foot - 38), (x + 28, foot - 38)])]), CREAM, .8)


def _desk(c, x, foot):
    """The clerk's desk, the bell on it and the keys behind."""
    c.put(c.mask(box(x + 8, foot - 134, x + 132, foot - 66)), INK)
    c.put(c.mask(box(x + 11, foot - 131, x + 129, foot - 66)), BOARD)
    for row in range(3):
        for col in range(8):
            kx, ky = x + 15 + col * 14.2, foot - 127 + row * 20
            c.put(c.mask(box(kx, ky, kx + 11, ky + 16)), INK, .75)
            if (row * 8 + col) % 3:
                c.put(c.mask(lambda p: [p.ellipse(kx + 5.5, ky + 4, 2), p.line([(kx + 5.5, ky + 5), (kx + 5.5, ky + 12)], 1.5)]), GOLD)
    c.put(c.mask(lambda p: [p.rect(x, foot - 54, x + 142, foot), p.rect(x - 5, foot - 60, x + 147, foot - 52)]), INK)
    c.put(c.mask(box(x + 2, foot - 51, x + 140, foot - 2)), WAINSCOT)
    c.put(c.mask(lambda p: [p.rect(x + 8 + 34 * n, foot - 45, x + 34 + 34 * n, foot - 8) for n in range(4)]), BOARD)
    c.put(c.mask(box(x - 4, foot - 59, x + 146, foot - 54)), BOARD_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x + 104, foot - 60, 8, 7)]) * (c.y < foot - 59), GOLD)
    c.put(c.mask(lambda p: p.poly([(x + 30, foot - 60), (x + 66, foot - 60), (x + 62, foot - 65), (x + 34, foot - 65)])), CREAM)


def hotel(c, _kit):
    w, h = HOTEL
    # The attic, under the roof's beams.
    # The street's door and the balcony's, in the east wall, are left open.
    inside = EAST_WALL
    c.put(c.mask(box(0, ROOF, inside, ATTIC)), (92, 66, 52))
    c.put(c.mask(lambda p: [p.rect(0, y, inside, y + 1.4) for y in range(12, ATTIC, 13)]), PLANK_DARK)
    c.put(c.mask(lambda p: [part for x in range(20, w, 124) for part in (p.poly([(x, 32), (x + 12, 32), (x + 12, ATTIC), (x, ATTIC)]), p.line([(x + 6, 74), (x + 44, 32)], 8), p.line([(x + 6, 74), (x - 32, 32)], 8))]), INK)
    c.put(c.mask(lambda p: [part for x in range(20, w, 124) for part in (p.poly([(x + 2, 32), (x + 10, 32), (x + 10, ATTIC), (x + 2, ATTIC)]), p.line([(x + 6, 74), (x + 44, 32)], 5), p.line([(x + 6, 74), (x - 32, 32)], 5))]), BOARD)
    c.tone(c.mask(box(0, ROOF, w, ATTIC)) * np.clip(1 - c.y / ATTIC, 0, 1), -.42)
    # Trunks that nobody sent for.
    for x, tw, th, tone in ((286, 62, 38, (112, 62, 44)), (300, 40, 26, (70, 88, 92)), (398, 54, 32, (134, 92, 52)), (668, 66, 42, (92, 58, 50)), (676, 44, 24, (150, 112, 66))):
        foot = ATTIC if th > 30 else ATTIC - (38 if x == 300 else 42)
        c.put(c.mask(box(x, foot - th, x + tw, foot)), INK)
        c.put(c.mask(box(x + 2, foot - th + 2, x + tw - 2, foot - 2)), tone)
        c.put(c.mask(lambda p: [p.rect(x + 10, foot - th, x + 14, foot), p.rect(x + tw - 14, foot - th, x + tw - 10, foot), p.rect(x, foot - th * .66, x + tw, foot - th * .66 + 2)]), GOLD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(478, 84, 19, 25)]), GOLD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(478, 84, 15.5, 21)]), (150, 166, 168))
    c.put(c.mask(lambda p: [p.line([(470, 92), (484, 70)], 3), p.line([(478, 98), (488, 82)], 1.6)]), CREAM, .7)
    # The upper floor: the guests' doors.
    top = ATTIC + SLAB
    _wall(c, 0, top, inside, UPPER, "upper", PAPER)
    for n, x in enumerate((214, 330, 446, 562, 678)):
        _door(c, x, UPPER, f"2{n + 1}")
        _lamp(c, x + 80, top + 46, lit=n not in (1, 4))
    _window(c, 22, top + 28, 50, 66)
    c.put(c.mask(box(182, UPPER - 5, SHAFT[0], UPPER)), CARPET)
    c.put(c.mask(box(182, UPPER - 5, SHAFT[0], UPPER - 3.6)), GOLD)
    # The lobby: the windows, the desk, the clock and the piano.
    top = UPPER + SLAB
    _wall(c, 0, top, inside, LOBBY, "lobby", PAPER_DARK)
    for x in (186, 262):
        _window(c, x, top + 24, 56, 84)
    for x in (174, 344, 566, 744):
        c.put(c.mask(box(x - 9, top, x + 9, LOBBY)), INK)
        c.put(c.mask(box(x - 7, top, x + 7, LOBBY)), CREAM)
        c.tone(c.mask(box(x + 1, top, x + 7, LOBBY)), -.28)
        c.put(c.mask(lambda p: [p.rect(x - 13, top, x + 13, top + 8), p.rect(x - 12, LOBBY - 12, x + 12, LOBBY)]), GOLD_DARK)
    _desk(c, 384, LOBBY)
    _piano(c, 626, LOBBY)
    c.put(c.mask(lambda p: [p.ellipse(670, top + 34, 17), ]), INK)
    c.put(c.mask(lambda p: p.ellipse(670, top + 34, 14.5)), CREAM)
    c.put(c.mask(lambda p: [p.line([(670, top + 34), (670, top + 24)], 2), p.line([(670, top + 34), (677, top + 38)], 2)]), INK)
    for x in (92, 456, 716):
        _lamp(c, x, top + 40, lit=x != 716)
    # The chandelier hangs over the middle of the lobby.
    c.put(c.mask(lambda p: p.line([(480, top), (480, top + 16)], 2.4)), GOLD_DARK)
    # The lift's shaft: dark, with the two rails of the car.
    x0, x1 = SHAFT
    c.put(c.mask(box(x0, 32, x1, LOBBY)), VOID)
    c.put(c.mask(lambda p: [p.rect(x, 32, x + 5, LOBBY) for x in (x0 + 9, x1 - 14)]), RAIL_IRON)
    c.put(c.mask(lambda p: [p.rect(x0, y, x1, y + 3) for y in range(56, LOBBY, 48)]), scale(RAIL_IRON, .7))
    c.put(c.mask(lambda p: [p.line([((x0 + x1) / 2 + d, 32), ((x0 + x1) / 2 + d, LOBBY)], 1.4) for d in (-5, 5)]), (150, 140, 126), .8)
    # The slabs, with their holes.
    c.put(c.mask(lambda p: [p.rect(ATTIC_HOLE[0], ATTIC, ATTIC_HOLE[1], ATTIC + SLAB), p.rect(UPPER_HOLE[0], UPPER, UPPER_HOLE[1], UPPER + SLAB)]), VOID)
    _slab(c, 0, ROOF_HOLE[0], ROOF, 32)
    _slab(c, ROOF_HOLE[1], w, ROOF, 32)
    _slab(c, 0, ATTIC_HOLE[0], ATTIC)
    _slab(c, ATTIC_HOLE[1], x0, ATTIC)
    _slab(c, 0, UPPER_HOLE[0], UPPER)
    _slab(c, UPPER_HOLE[1], x0, UPPER)
    # The east wall, with the balcony's door and the street's.
    for y0, y1 in ((ROOF, 224), (UPPER, 416)):
        c.put(c.mask(box(EAST_WALL, y0, w, y1)), INK)
        c.put(c.mask(box(EAST_WALL + 2, y0 + 2, w - 2, y1 - 2)), CREAM)
        c.put(c.mask(lambda p: [p.rect(EAST_WALL + 2, y, w - 2, y + 1.4) for y in range(int(y0) + 10, int(y1), 10)]), SAND_DARK, .7)
        c.put(c.mask(box(EAST_WALL, y1 - 9, w, y1)), GOLD_DARK)
    # Daylight comes in at the two doors.
    for y0, y1 in ((224, UPPER), (416, LOBBY)):
        c.light(c.mask(lambda p: p.poly([(EAST_WALL, y0), (EAST_WALL, y1), (EAST_WALL - 150, y1), (EAST_WALL - 60, y0 + 40)]), blur=6), (255, 206, 140), .28)
    # The sand that is in already.
    _drift(c, 0, 150, ATTIC, 66, "attic", .02)
    _drift(c, 246, 296, ATTIC, 16, "attic hole")
    _drift(c, 0, 92, UPPER, 58, "upper", .02)
    _drift(c, 178, 372, LOBBY, 62, "lobby", .3)
    _drift(c, 0, 90, LOBBY, 86, "lobby west", .02)
    _drift(c, 566, 636, LOBBY, 12, "lobby east")
    _fall(c, 236, top + 104, LOBBY - 54, 7)
    _fall(c, 46, 32, ATTIC - 50, 6)
    _fall(c, 420, top - 16, LOBBY - 60, 3)


def cupola(c, _kit):
    """The bell cupola over the hole in the roof: now it is the front door."""
    w, foot = 128, 112
    posts = (10, 40, 82, 112)
    c.put(c.mask(lambda p: [p.rect(x - 1, 44, x + 7, foot) for x in posts]), INK)
    c.put(c.mask(lambda p: [p.rect(x + 1, 44, x + 5, foot) for x in posts]), CREAM)
    c.put(c.mask(lambda p: [p.poly([(2, 46), (126, 46), (98, 20), (30, 20)]), p.poly([(26, 22), (102, 22), (64, 2)]), p.rect(4, 44, 124, 52)]), INK)
    c.put(c.mask(lambda p: [p.poly([(8, 44), (120, 44), (96, 22), (32, 22)]), p.poly([(34, 20), (94, 20), (64, 5)])]), (70, 100, 96))
    c.put(c.mask(lambda p: [p.line([(8 + 14 * n, 44), (32 + 8 * n, 22)], 1.4) for n in range(1, 8)]), (44, 66, 68))
    c.put(c.mask(box(6, 45, 122, 50)), GOLD)
    c.put(c.mask(lambda p: [p.line([(64, 50), (64, 58)], 2.4), p.poly([(56, 74), (72, 74), (69, 60), (59, 60)]), p.ellipse(64, 76, 3)]), INK)
    c.put(c.mask(lambda p: p.poly([(58.5, 72), (69.5, 72), (67, 62), (61, 62)])), GOLD)
    _drift(c, 0, 40, foot, 20, "west", .1)
    _drift(c, 96, 128, foot, 12, "east", .8)


def letters(c, _kit):
    """The sign on the roof. Two of its letters have slipped."""
    w, h = 448, 84
    c.put(c.mask(lambda p: [*(p.rect(x, 8, x + 5, h) for x in range(8, w, 66)), p.rect(4, 18, w - 4, 22), p.rect(4, 64, w - 4, 68),
                            *(p.line([(x + 2, 66), (x + 66, 20)], 2.2) for x in range(8, w - 66, 66))]), INK)
    c.put(c.mask(lambda p: [*(p.rect(x + 1, 9, x + 4, h) for x in range(8, w, 66)), p.rect(5, 19, w - 5, 21), p.rect(5, 65, w - 5, 67)]), RAIL_IRON)
    x = 10
    for n, letter in enumerate("LAST RESORT"):
        drop, lean = {3: (10, .16), 7: (6, -.12)}.get(n, (0, 0))
        size = 50
        lines = [[(x + px * size - (py - .5) * size * lean, 16 + drop + py * size + (px - .35) * size * lean) for px, py in stroke] for stroke in GLYPHS.get(letter, [])]
        c.put(c.mask(lambda p: [p.line(line, 11.5) for line in lines]), INK)
        c.put(c.mask(lambda p: [p.line(line, 8.4) for line in lines]), (196, 72, 50))
        bulbs = [((a[0] + (b[0] - a[0]) * k), (a[1] + (b[1] - a[1]) * k)) for line in lines for a, b in zip(line, line[1:]) for k in (.15, .5, .85)]
        c.put(c.mask(lambda p: [p.ellipse(bx, by, 1.5) for bx, by in bulbs]), (255, 226, 150))
        x += 41 if letter != " " else 16


def tank(c, _kit):
    """The hotel's water tank, and the crate beside it. The way to the rails."""
    foot = 128
    c.put(c.mask(lambda p: [p.poly([(x, 62), (x + 9, 62), (x + 9 + d, foot), (x + d, foot)]) for x, d in ((78, -6), (150, 6))] + [p.line([(76, foot - 6), (158, 70)], 4), p.line([(160, foot - 6), (80, 70)], 4)]), INK)
    c.put(c.mask(lambda p: [p.poly([(x + 2, 62), (x + 7, 62), (x + 7 + d, foot), (x + 2 + d, foot)]) for x, d in ((78, -6), (150, 6))]), PLANK)
    c.put(c.mask(box(66, 0, 170, 70)), INK)
    c.put(c.mask(box(69, 7, 167, 67)), PLANK)
    for n, x in enumerate(range(69, 167, 14)):
        c.tone(c.mask(box(x, 7, x + 14, 67)), (-.12, .1, -.04, .06)[n % 4])
        c.put(c.mask(box(x, 7, x + 1.4, 67)), PLANK_DARK)
    c.tone(c.mask(box(69, 7, 167, 67)) * np.clip((c.x - 118) / 50, -1, 1), -.3)
    c.put(c.mask(lambda p: [p.rect(66, y, 170, y + 4) for y in (18, 40, 60)]), RAIL_IRON)
    c.put(c.mask(box(64, 0, 172, 7)), INK)
    c.put(c.mask(box(65, 1, 171, 5)), BOARD_LIGHT)
    c.put(c.mask(lambda p: [p.rect(124, 66, 129, 86), p.rect(122, 84, 131, 90)]), GOLD_DARK)
    c.put(c.mask(box(0, 64, 64, foot)), INK)
    c.put(c.mask(box(2.5, 66.5, 61.5, foot - 2)), PLANK)
    c.put(c.mask(lambda p: [p.line([(6, foot - 6), (58, 71)], 7)]), PLANK_DARK)
    c.put(c.mask(lambda p: [p.rect(2.5, 66.5, 61.5, 74), p.rect(2.5, foot - 10, 61.5, foot - 2), p.rect(2.5, 66.5, 9, foot - 2), p.rect(55, 66.5, 61.5, foot - 2)]), BOARD_LIGHT)
    _drift(c, 100, 178, foot, 14, "tank")


#: The fire escape's landings: `(x, y)`, each 80 wide.
LANDINGS = tuple((8 if n % 2 == 0 else 104, 448 - 64 * n) for n in range(8))


def fire_escape(c, _kit):
    w, h = 192, 512
    iron, light = RAIL_IRON, scale(RAIL_IRON, 1.7)
    c.put(c.mask(lambda p: [p.rect(x, 0, x + 4, h) for x in (6, 92, 184)]), INK)
    for (xa, ya), (xb, yb) in zip(((104, 512), *LANDINGS), LANDINGS):
        a, b = (xa + 6, ya), (xb + 74, yb)
        if xb > xa:
            a, b = (xa + 74, ya), (xb + 6, yb)
        c.put(c.mask(lambda p: p.line([a, b], 7)), INK)
        c.put(c.mask(lambda p: p.line([a, b], 4)), iron)
        c.put(c.mask(lambda p: [p.line([(a[0] + (b[0] - a[0]) * k - 5, a[1] + (b[1] - a[1]) * k - 2), (a[0] + (b[0] - a[0]) * k + 5, a[1] + (b[1] - a[1]) * k - 2)], 1.8) for k in (.15, .3, .45, .6, .75, .9)]), light)
    for x, y in LANDINGS:
        c.put(c.mask(box(x - 1, y, x + 81, y + 9)), INK)
        c.put(c.mask(box(x, y + 1, x + 80, y + 4)), light)
        c.put(c.mask(lambda p: [p.rect(x + 4 + 8 * n, y + 5, x + 8 + 8 * n, y + 8) for n in range(10)]), iron)
        rail = x + 78 if x > 50 else x
        c.put(c.mask(lambda p: [p.rect(rail - 1, y - 34, rail + 3, y)]), INK)


def cellar(tag):
    """The cellar's far wall: stone, with casks or racks along it."""

    def draw(c, _kit):
        w, h = 416, 160
        wall = c.mask(box(0, 0, w, h))
        rng = c.rand("cellar", tag)
        c.put(wall, (78, 66, 62))
        for row in range(9):
            y = row * 18
            x = -rng.uniform(0, 30)
            while x < w:
                step = rng.uniform(26, 46)
                c.tone(c.mask(box(x + 1, y + 1, x + step - 1, y + 17), blur=.4), rng.uniform(-.05, .28))
                x += step
        c.tone(wall * (c.noise("damp", 6, 3, 3) - .5), .3)
        c.tone(wall * np.clip(1 - (c.y - 28) / 70, 0, 1), -.4)
        foot = h
        if tag == "casks":
            for x in (62, 146, 230):
                c.put(c.mask(lambda p: p.ellipse(x, foot - 42, 39)), INK)
                c.put(c.mask(lambda p: p.ellipse(x, foot - 42, 36)), BOARD)
                c.put(c.mask(lambda p: p.ring(x, foot - 42, 36, 4)), RAIL_IRON)
                c.put(c.mask(lambda p: [p.line([(x + d, foot - 76), (x + d, foot - 8)], 1.5) for d in (-22, -11, 0, 11, 22)]), PLANK_DARK)
                c.put(c.mask(lambda p: [p.rect(x - 3, foot - 22, x + 3, foot - 10)]), GOLD)
                c.put(c.mask(lambda p: p.poly([(x - 34, foot), (x - 26, foot - 16), (x - 14, foot)])), INK)
                c.put(c.mask(lambda p: p.poly([(x + 34, foot), (x + 26, foot - 16), (x + 14, foot)])), INK)
            _drift(c, 276, 416, foot, 34, "casks", .7)
        else:
            c.put(c.mask(box(50, foot - 104, 254, foot)), INK)
            for row in range(5):
                y = foot - 100 + row * 20
                c.put(c.mask(box(54, y, 250, y + 17)), (52, 38, 34))
                c.put(c.mask(box(52, y + 16, 252, y + 20)), BOARD)
                for col in range(13):
                    if rng.random() < .72:
                        x = 62 + col * 15
                        tone = rng.choice(((58, 92, 70), (120, 44, 48), (74, 90, 110)))
                        c.put(c.mask(lambda p: p.ellipse(x, y + 9, 6)), tone)
                        c.put(c.mask(lambda p: p.ellipse(x - 1.6, y + 7, 1.8)), scale(tone, 1.9))
            _drift(c, 230, 380, foot, 40, "racks", .6)
        for x in (322, 28):
            _lamp(c, x, 62, lit=x == 322)

    return draw


def shut(c, _kit):
    """Boards that hold back the sand, with a word of advice on them."""
    w, h = 48, 128
    c.put(c.mask(box(5, 0, 43, h)), INK)
    for n in range(7):
        y = 2 + n * 18
        c.put(c.mask(lambda p: p.poly([(7, y + (n % 2) * 2), (41, y + 2 - (n % 2) * 2), (41, y + 15), (7, y + 16)])), BOARD if n % 2 else PLANK)
        c.put(c.mask(lambda p: [p.ellipse(x, y + 8, 1.3) for x in (11, 37)]), INK)
        c.put(c.mask(lambda p: p.line([(10, y + 6), (38, y + 5)], .9)), PLANK_DARK)
    c.put(c.mask(lambda p: [p.line([(24 + dx, 17.5 + 18 * n), (22 + dx, 20 + 18 * n)], 2) for n in range(6) for dx in (-9, 3, 11)]), SAND_LIGHT)
    _drift(c, 0, 48, h, 14, "shut")


#: The lift's car: its frame, and its floor `(x0, x1, y)`.
LIFT = (128, 128)
LIFT_FLOOR = (16, 112, 112)


def lift(c, _kit):
    x0, x1, y = LIFT_FLOOR
    c.put(c.mask(lambda p: [p.rect(x0, 10, x0 + 5, y), p.rect(x1 - 5, 10, x1, y), p.rect(x0 - 2, 8, x1 + 2, 16), p.line([(x0 + 6, 9), (64, 1), (x1 - 6, 9)], 4)]), INK)
    c.put(c.mask(lambda p: [p.rect(x0 + 1.4, 16, x0 + 3.6, y), p.rect(x1 - 3.6, 16, x1 - 1.4, y), p.rect(x0, 10, x1, 14)]), GOLD)
    c.put(c.mask(lambda p: [p.line([(x, 16), (x, 34)], 1.6) for x in range(x0 + 10, x1 - 4, 9)] + [p.line([(x0 + 4, 34), (x1 - 4, 34)], 2)]), GOLD_DARK)
    c.put(c.mask(box(x0 - 1, y, x1 + 1, y + 12)), INK)
    c.put(c.mask(box(x0, y + 1, x1, y + 4)), GOLD)
    c.put(c.mask(box(x0 + 2, y + 5, x1 - 2, y + 10)), (150, 48, 48))


#: The sand yacht: its frame, its deck `(x0, x1, y)`, and the height of the
#: deck over the sand.
YACHT = (256, 272)
DECK = (48, 208, 188)
RIDE = 72


def yacht(c, _kit, t):
    x0, x1, y = DECK
    ground = y + RIDE
    belly = 5 * math.sin(t * math.tau)
    # The mast and the sail, full of wind from the west.
    c.put(c.mask(lambda p: [p.line([(112, y), (118, 6)], 8), p.line([(112, y - 26), (206, y - 32)], 6)]), INK)
    c.put(c.mask(lambda p: [p.line([(112, y), (118, 7)], 4.6), p.line([(112, y - 26), (205, y - 32)], 3)]), BOARD_LIGHT)
    leech = [(203, y - 35), (196 + belly, y - 78), (168 + belly, 60), (121, 12)]
    sail = [(119, 12), *reversed(leech), (117, y - 30)]
    sail = [(121, 12), (168 + belly, 60), (196 + belly, y - 78), (203, y - 35), (117, y - 31)]
    c.put(c.mask(lambda p: p.line([*sail, sail[0]], 4)), INK)
    cloth = c.mask(lambda p: p.poly(sail))
    c.put(cloth, CANVAS)
    c.put(cloth * c.mask(lambda p: [p.poly([(100, k), (230, k + 26), (230, k + 48), (100, k + 22)]) for k in (52, 104)]), CANVAS_DARK)
    c.tone(cloth * np.clip((c.x - 150 - belly) / 60, -1, 1), -.18)
    jib = [(115, 26), (112, y - 28), (26, y - 6), (70 + belly, y - 70)]
    c.put(c.mask(lambda p: p.line([*jib, jib[0]], 4)), INK)
    c.put(c.mask(lambda p: p.poly(jib)), CANVAS)
    c.tone(c.mask(lambda p: p.poly(jib)) * np.clip((90 - c.x) / 60, 0, 1), -.2)
    c.put(c.mask(lambda p: p.poly([(118, 7), (118, 19), (142, 10 + belly * .6)])), CANVAS_DARK)
    # The hull: a boat's, on axles.
    hull = [(x0 - 24, y - 6), (x0, y), (x1, y), (x1 + 16, y - 8), (x1 + 2, y + 26), (x0 + 12, y + 26)]
    c.put(c.mask(lambda p: p.line([*hull, hull[0]], 4)), INK)
    body = c.mask(lambda p: p.poly(hull))
    c.put(body, (64, 104, 110))
    c.tone(body * np.clip((c.y - y) / 26, 0, 1), -.3)
    c.put(body * c.mask(lambda p: [p.rect(0, y + 9, 256, y + 12)]), CREAM)
    c.put(c.mask(box(x0, y, x1, y + 4)), BOARD_LIGHT)
    c.put(c.mask(lambda p: [p.line([(x0 + 30, y + 26), (x0 + 22, ground - 22)], 5), p.line([(x1 - 34, y + 26), (x1 - 26, ground - 22)], 5)]), INK)
    for x in (x0 + 22, x1 - 26):
        hub = (x, ground - 23)
        c.put(c.mask(lambda p: p.ring(*hub, 23, 6)), INK)
        c.put(c.mask(lambda p: p.ring(*hub, 21.6, 3)), BOARD)
        turn = t * math.tau / 4
        c.put(c.mask(lambda p: [p.line([(hub[0] - 19 * math.cos(turn + n * math.pi / 4), hub[1] - 19 * math.sin(turn + n * math.pi / 4)),
                                        (hub[0] + 19 * math.cos(turn + n * math.pi / 4), hub[1] + 19 * math.sin(turn + n * math.pi / 4))], 2.4) for n in range(4)]), BOARD)
        c.put(c.mask(lambda p: p.ellipse(*hub, 5)), INK)


#: The sea beast: its frame, and the top of its backbone `(x0, x1, y)`.
BONES = (424, 208)
SPINE = (96, 304, 24)


def bones(c, _kit):
    """What swam here, when there was a sea."""
    w, h = BONES
    x0, x1, y = SPINE
    arch = lambda x: y + 6 + 20 * max(0.0, (abs(x - (x0 + x1) / 2) - (x1 - x0) / 2) / 60) ** 1.7 * 2.2
    ribs = []
    for n in range(8):
        x = x0 + 8 + n * 27
        reach = 1 - abs(n - 3.5) * .07
        ribs.append([(x, y + 8), (x - 24 * reach, y + 60), (x - 28 * reach, y + 118), (x - 10, h)])
    for shade, dx in ((BONE_DARK, 12), (BONE, 0)):
        c.put(c.mask(lambda p: [p.line([(px + dx, py) for px, py in rib], 11) for rib in ribs]), INK)
        c.put(c.mask(lambda p: [p.line([(px + dx, py) for px, py in rib], 7.6) for rib in ribs]), shade)
    back = [(x, arch(x)) for x in range(20, w - 40, 6)]
    c.put(c.mask(lambda p: p.line(back, 21)), INK)
    c.put(c.mask(lambda p: p.line(back, 14)), BONE_DARK)
    for x in range(26, w - 44, 22):
        c.put(c.mask(lambda p: p.ellipse(x + 8, arch(x + 8), 10.5, 9.5)), INK)
        c.put(c.mask(lambda p: p.ellipse(x + 8, arch(x + 8), 8.6, 7.6)), BONE)
    c.put(c.mask(box(x0, y, x1, y + 5)), BONE)
    c.put(c.mask(box(x0, y - 1, x1, y + 1)), INK, .5)
    # The skull lies at the east end, its long jaw in the sand.
    skull = [(318, 122), (344, 98), (376, 104), (398, 146), (414, 192), (398, 200), (352, 188), (322, 164)]
    c.put(c.mask(lambda p: p.line([(330, 60), (338, 104)], 16)), INK)
    c.put(c.mask(lambda p: p.line([(330, 60), (338, 104)], 11)), BONE)
    c.put(c.mask(lambda p: p.line([*skull, skull[0]], 5)), INK)
    c.put(c.mask(lambda p: p.poly(skull)), BONE)
    c.put(c.mask(lambda p: p.ellipse(348, 132, 11, 13)), INK)
    c.put(c.mask(lambda p: p.poly([(388, 170), (398, 178), (390, 184)])), INK)
    c.put(c.mask(lambda p: [p.poly([(350 + 9 * n, 188 + n * 1.6), (357 + 9 * n, 190 + n * 1.6), (352 + 9 * n, 203)]) for n in range(5)]), CREAM)
    _drift(c, 0, 230, h, 26, "bones west", .4)
    _drift(c, 200, 416, h, 20, "bones east", .75)


def bear_hole(c, _kit):
    """Where Papa Bear came down: the shape of a bear, in a bank of sand."""
    w, h = 208, 144
    _drift(c, 0, w, h, 134, "bank", .5, .55)
    cx, cy = 104, 76
    shape = lambda p, r: [p.ellipse(cx, cy + 10, 27 + r, 31 + r), p.ellipse(cx, cy - 24, 17 + r, 15 + r),
                          p.ellipse(cx - 14, cy - 37, 6.5 + r), p.ellipse(cx + 14, cy - 37, 6.5 + r),
                          p.line([(cx - 18, cy - 4), (cx - 52, cy - 24)], 15 + 2 * r), p.ellipse(cx - 53, cy - 25, 9 + r),
                          p.line([(cx + 18, cy - 4), (cx + 52, cy - 24)], 15 + 2 * r), p.ellipse(cx + 53, cy - 25, 9 + r),
                          p.line([(cx - 13, cy + 32), (cx - 28, cy + 56)], 17 + 2 * r), p.line([(cx + 13, cy + 32), (cx + 28, cy + 56)], 17 + 2 * r)]
    c.put(c.mask(lambda p: shape(p, 3)), SAND_LIGHT)
    hole = c.mask(lambda p: shape(p, 0))
    c.put(hole, (74, 50, 42))
    c.tone(hole * np.clip((cy - 6 - c.y) / 40, 0, 1), -.5)
    rng = c.rand("spray")
    c.put(c.mask(lambda p: [p.ellipse(cx + 78 * math.cos(a) * r, cy + 70 * math.sin(a) * r, s) for a, r, s in ((rng.uniform(-3.1, 0), rng.uniform(.8, 1.05), rng.uniform(.8, 2.2)) for _ in range(30))]), SAND_LIGHT)
    # What was in his pocket.
    c.put(c.mask(lambda p: [p.ellipse(172, 134, 7), p.ellipse(182, 137, 5)]), INK)
    c.put(c.mask(lambda p: [p.ellipse(172, 133, 4.6), p.ellipse(182, 136, 3)]), (72, 70, 76))


def verse(c, _kit):
    """A board by the road, with room for one line. Its posts go into the sand."""
    c.put(c.mask(lambda p: [p.poly([(x, 40), (x + 11, 40), (x + 12, 200), (x - 1, 200)]) for x in (34, 187)]), INK)
    c.put(c.mask(lambda p: [p.rect(x + 2, 40, x + 9, 200) for x in (34, 187)]), PLANK)
    c.put(c.mask(lambda p: p.poly([(1, 4), (231, 1), (229, 55), (3, 57)])), INK)
    face = c.mask(lambda p: p.poly([(3.5, 6.5), (228.5, 3.5), (226.5, 52.5), (5.5, 54.5)]))
    c.put(face, (74, 52, 44))
    c.tone(face * (c.noise("grain", 5, 40, 2) - .5), .3)
    c.put(face * c.mask(lambda p: [p.line([(0, y), (232, y - 2)], 1.6) for y in (21, 38)]), INK)
    c.put(face * c.mask(lambda p: p.line([(8, 11), (224, 8), (222, 48), (10, 50), (8, 11)], 2)), GOLD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.8) for x in (40, 193) for y in (15, 45)]), RAIL_IRON)


PIECES = {
    "frontier_dunes_hotel": Piece((0, 0, *HOTEL), hotel),
    "frontier_dunes_cupola": Piece((0, 0, 128, 112), cupola),
    "frontier_dunes_letters": Piece((0, 0, 448, 84), letters),
    "frontier_dunes_tank": Piece((0, 0, 178, 128), tank),
    "frontier_dunes_fire_escape": Piece((0, 0, 192, 512), fire_escape),
    **{f"frontier_dunes_cellar_{tag}": Piece((0, 0, 416, 160), cellar(tag)) for tag in ("casks", "racks")},
    "frontier_dunes_boards": Piece((0, 0, 48, 128), shut),
    "frontier_dunes_lift": Piece((0, 0, *LIFT), lift, px=2.0),
    "frontier_dunes_yacht": Piece((0, 0, *YACHT), yacht, px=2.0, frames=8, frame_ms=90),
    "frontier_dunes_verse": Piece((0, 0, 232, 200), verse),
    "frontier_dunes_bones": Piece((0, 0, *BONES), bones),
    "frontier_dunes_bear_hole": Piece((0, 0, 208, 144), bear_hole),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import scene_assets, scene_frame

SCENE_ASSETS = scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return scene_frame(PIECES, PAL, target, row, index, density)
