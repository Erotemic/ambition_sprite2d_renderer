"""Draw the parcel works of the Capital Freight Line: the sorting hall under
the viaduct, its bins, its press and its overhead trays, the Dead Letter Office
under the road, and the pneumatic tube.

Each piece is in its own coordinates, its top left at (0, 0). The sizes are
those of `generators/frontier/post_works.py`. The tray, the press's head and
the capsule are the moving platforms that `platform_looks.ron` lays them on.

A window of the hall is an opening: the viaduct and the city show through it.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, scale
from .frontier_slice_props import PAL, PLANK, PLANK_DARK

INK = (34, 28, 36)
GREEN, GREEN_LIGHT, GREEN_DARK = (46, 92, 80), (92, 146, 122), (26, 54, 52)
TILE, TILE_LIGHT, TILE_DARK = (214, 204, 176), (240, 232, 208), (160, 142, 118)
BRASS, BRASS_LIGHT, BRASS_DARK = (204, 152, 66), (250, 216, 132), (128, 84, 42)
RED, RED_LIGHT, RED_DARK = (184, 52, 48), (226, 104, 82), (108, 30, 38)
KRAFT, KRAFT_LIGHT, KRAFT_DARK = (190, 142, 92), (222, 180, 128), (132, 92, 62)
PAPER, PAPER_DARK, STRING = (246, 238, 218), (206, 190, 164), (240, 226, 188)
BRICK, BRICK_DARK = (150, 86, 70), (96, 52, 52)
LAMP, LAMP_CORE = (255, 212, 134), (255, 246, 216)
STONE, STONE_DARK = (96, 84, 92), (54, 46, 58)
BLUE = (74, 108, 160)

#: The hall: its height, and where its overhead rail is.
HALL = 464
RAIL = 52
#: A tray: its frame, and its top `(x0, x1, y)`.
TRAY = (104, 112)
TRAY_TOP = (8, 96, 88)
#: The head of the press, and its top.
HEAD = (112, 48)
HEAD_TOP = (8, 104, 6)
#: The capsule, and its top.
CAPSULE = (96, 80)
CAPSULE_TOP = (8, 88, 6)


def _slab(c, x0, y0, x1, y1, colour, edge=1.6, shade=.26):
    """A box with a contour, a light top and a dark foot."""
    c.put(c.mask(box(x0 - edge, y0 - edge, x1 + edge, y1 + edge)), INK)
    face = c.mask(box(x0, y0, x1, y1))
    c.put(face, colour)
    c.put(c.mask(box(x0, y0, x1, min(y1, y0 + max(1.4, (y1 - y0) * .16)))), scale(colour, 1.28))
    c.put(c.mask(box(x0, max(y0, y1 - (y1 - y0) * .26), x1, y1)), scale(colour, 1 - shade))
    return face


def _outlined(c, points, colour, edge=3.0):
    c.put(c.mask(lambda p: p.line([*points, points[0]], edge)), INK)
    face = c.mask(lambda p: p.poly(points))
    c.put(face, colour)
    return face


def _column(c, x, y0, y1, w=16):
    """An iron column with a collar at its head and a foot."""
    _slab(c, x - w / 2, y0, x + w / 2, y1, GREEN)
    c.put(c.mask(box(x - w * .28, y0 + 4, x - w * .06, y1 - 4)), GREEN_LIGHT)
    for y, wide in ((y0 + 16, 5), (y0 + 26, 3), (y1 - 14, 5)):
        _slab(c, x - w / 2 - wide, y, x + w / 2 + wide, y + 5, BRASS, 1.2)


def _lampshade(c, x, y, drop, glow=100):
    """A lamp with a green shade, on a rod."""
    c.light(c.mask(lambda p: p.ellipse(x, y + drop + 26, glow, glow * .7), blur=glow * .3), LAMP, .34)
    c.put(c.mask(lambda p: p.line([(x, y), (x, y + drop)], 2.4)), INK)
    shade = [(x - 5, y + drop - 3), (x + 5, y + drop - 3), (x + 24, y + drop + 13), (x - 24, y + drop + 13)]
    c.put(c.mask(lambda p: p.ellipse(x, y + drop + 14, 8)), LAMP_CORE)
    face = _outlined(c, shade, GREEN)
    c.tone(face * np.clip((c.x - x) / 22, -.6, 1), -.24)
    c.put(c.mask(box(x - 24, y + drop + 11, x + 24, y + drop + 14)), LAMP)


def _letter(c, x, y, w, a, colour=PAPER, seal=RED):
    """An envelope with its middle at (x, y), turned by `a`."""
    h = w * .64
    at = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
    corner = [at(-w / 2, -h / 2), at(w / 2, -h / 2), at(w / 2, h / 2), at(-w / 2, h / 2)]
    c.put(c.mask(lambda p: p.line([*corner, corner[0]], max(1.1, w * .07))), INK)
    c.put(c.mask(lambda p: p.poly(corner)), colour)
    c.put(c.mask(lambda p: p.line([corner[0], at(0, h * .08), corner[1]], max(.9, w * .05))), KRAFT_DARK, .8)
    if seal:
        c.put(c.mask(lambda p: p.ellipse(*at(0, h * .1), w * .09)), seal)


def _parcel(c, x0, y0, x1, y1, tag):
    """A parcel in brown paper with string, a label and a stamp."""
    rng = c.rand("parcel", tag)
    paper = (KRAFT, scale(KRAFT, .88), (176, 150, 116), (160, 118, 84))[rng.randrange(4)]
    face = _slab(c, x0 + 1.5, y0 + 1.5, x1 - 1.5, y1 - 1.5, paper, 1.5)
    w, h = x1 - x0, y1 - y0
    c.tone(face * (c.noise(("paper", tag), 5, 4, 3) - .5), .22)
    c.tone(face * np.clip((c.x - x0) / w - .55, 0, 1), -.4)
    sx, sy = x0 + w * rng.uniform(.28, .42), y0 + h * rng.uniform(.3, .42)
    for width, colour in ((3.4, KRAFT_DARK), (1.7, STRING)):
        c.put(c.mask(lambda p: [p.line([(sx, y0 + 2), (sx, y1 - 2)], width), p.line([(x0 + 2, sy), (x1 - 2, sy)], width)]), colour)
    c.put(c.mask(lambda p: [p.ellipse(sx - 4, sy - 3, 4, 2.6), p.ellipse(sx + 4, sy - 3, 4, 2.6)]), KRAFT_DARK)
    c.put(c.mask(lambda p: [p.ellipse(sx - 4, sy - 3, 2.8, 1.5), p.ellipse(sx + 4, sy - 3, 2.8, 1.5)]), STRING)
    lx, ly = x0 + w * .54, y0 + h * .56
    lw, lh = w * .36, h * .28
    c.put(c.mask(box(lx - 1, ly - 1, lx + lw + 1, ly + lh + 1)), KRAFT_DARK)
    c.put(c.mask(box(lx, ly, lx + lw, ly + lh)), PAPER)
    c.put(c.mask(lambda p: [p.line([(lx + 2, ly + lh * k), (lx + lw * e, ly + lh * k)], 1) for k, e in ((.3, .6), (.56, .82), (.8, .5))]), INK, .7)
    c.put(c.mask(box(lx + lw - lh * .5, ly + 1, lx + lw - 1, ly + lh * .5)), (RED, BLUE, GREEN)[rng.randrange(3)])


def parcel(tag):
    return lambda c, _kit: _parcel(c, 0, 0, 64, 64, tag)


def hall(w, tag, windows, columns, lamps):
    """A part of the hall's far wall: green dado, cream tile, tall windows that
    are open to the arches, iron columns, the roof beam and the tray rail."""

    def draw(c, _kit):
        h = HALL
        rng = c.rand("hall", tag)
        panes = lambda p: [p.arch(x - 46, 92, x + 46, 268) for x in windows]
        frames = lambda p: [p.arch(x - 54, 84, x + 54, 276) for x in windows]
        holes = c.mask(panes)
        wall = c.mask(box(0, 0, w, h)) * (1 - holes)
        c.put(wall, TILE)
        # The tiles: a running bond, with some that are newer.
        courses = [(y, 14 if n % 2 else 0) for n, y in enumerate(range(16, 306, 14))]
        c.put(wall * c.mask(lambda p: [p.line([(0, y), (w, y)], 1) for y, _ in courses]), TILE_DARK, .5)
        c.put(wall * c.mask(lambda p: [p.line([(x + o, y), (x + o, y + 14)], 1) for y, o in courses for x in range(0, w + 28, 28)]), TILE_DARK, .4)
        spots = [(rng.randrange(0, w // 28) * 28 + (14 if n % 2 else 0), 16 + 14 * n) for n in range(20) for _ in range(w // 160)]
        c.put(wall * c.mask(lambda p: [p.rect(x + 1, y + 1, x + 27, y + 13) for x, y in spots]), TILE_LIGHT, .5)
        c.tone(wall * (c.noise("soot", w / 120, h / 90, 3) - .5), .22)
        c.tone(wall * np.clip(1 - c.y / 130, 0, 1), -.42)
        # A frieze, the dado, and a brass rail between them.
        c.put(c.mask(box(0, 306, w, h)), GREEN_DARK)
        c.put(c.mask(box(0, 312, w, h)), GREEN)
        c.put(c.mask(lambda p: [p.rect(x + 7, 326, x + 57, h - 24) for x in range(0, w, 64)]), GREEN_DARK)
        c.put(c.mask(lambda p: [p.rect(x + 9, 329, x + 55, h - 26) for x in range(0, w, 64)]), scale(GREEN, .88))
        c.put(c.mask(box(0, h - 16, w, h)), GREEN_DARK)
        c.put(c.mask(box(0, 303, w, 311)), INK)
        c.put(c.mask(box(0, 304.5, w, 309)), BRASS)
        c.put(c.mask(box(0, 304.5, w, 306)), BRASS_LIGHT)
        # The windows: a stone frame, then the bars over the opening.
        c.put(c.mask(frames) * (1 - holes), INK)
        c.put(c.mask(lambda p: [p.arch(x - 52, 86, x + 52, 274) for x in windows]) * (1 - holes), GREEN)
        bars = lambda p, wide: [p.line(line, wide) for x in windows for line in (
            [(x, 92), (x, 268)], [(x - 23, 100), (x - 23, 268)], [(x + 23, 100), (x + 23, 268)], [(x - 46, 138), (x + 46, 138)],
            [(x - 46, 182), (x + 46, 182)], [(x - 46, 226), (x + 46, 226)])]
        c.put(c.mask(lambda p: bars(p, 4.4)) * holes, INK)
        c.put(c.mask(lambda p: bars(p, 2)) * holes, GREEN_LIGHT)
        for x in windows:
            _slab(c, x - 60, 268, x + 60, 276, TILE_LIGHT)
        # Iron: the roof beam and its brackets, the columns, the tray rail.
        for x in columns:
            c.put(c.mask(lambda p: [p.line([(x, 78), (x + e * 26, 40), (x + e * 60, 18)], 8) for e in (-1, 1)]), INK)
            c.put(c.mask(lambda p: [p.line([(x, 78), (x + e * 26, 40), (x + e * 60, 18)], 4.6) for e in (-1, 1)]), GREEN)
            _column(c, x, 16, h)
        c.put(c.mask(box(0, 0, w, 20)), INK)
        c.put(c.mask(box(0, 2, w, 17)), GREEN)
        c.put(c.mask(lambda p: [p.ellipse(x, 9.5, 2.1) for x in range(12, w, 24)]), BRASS)
        c.put(c.mask(lambda p: [p.line([(x, 18), (x, RAIL)], 4) for x in range(64, w, 128)]), INK)
        c.put(c.mask(box(0, RAIL - 5, w, RAIL + 5)), INK)
        c.put(c.mask(box(0, RAIL - 3, w, RAIL + 2.4)), BRASS)
        c.put(c.mask(box(0, RAIL - 3, w, RAIL - 1)), BRASS_LIGHT)
        for x in lamps:
            _lampshade(c, x, 18, 74)

    return draw


def clock(c, _kit):
    """The hall's clock. It gives the time in eleven cities and is right in none."""
    c.put(c.mask(lambda p: p.ellipse(48, 48, 46)), INK)
    c.put(c.mask(lambda p: p.ellipse(48, 48, 43)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(48, 48, 36)), INK)
    c.put(c.mask(lambda p: p.ellipse(48, 48, 34)), PAPER)
    ticks = [math.tau * n / 11 for n in range(11)]
    c.put(c.mask(lambda p: [p.line([(48 + 27 * math.sin(a), 48 - 27 * math.cos(a)), (48 + 32 * math.sin(a), 48 - 32 * math.cos(a))], 2.6) for a in ticks]), INK)
    c.put(c.mask(lambda p: [p.line([(48, 48), (62, 34)], 4), p.line([(48, 48), (38, 22)], 2.8)]), INK)
    c.put(c.mask(lambda p: p.line([(48, 48), (34, 60)], 1.8)), RED)
    c.put(c.mask(lambda p: p.ellipse(48, 48, 3.6)), BRASS_DARK)


def bins(c, _kit):
    """The bank of bins. Each opening is over a shaft to the office below."""
    w, h = 736, 256
    openings = [96 + 160 * n for n in range(4)]
    cabinets = [(0, 96), *((x + 96, x + 160) for x in openings[:-1]), (672, 736)]
    for x in openings:
        _slab(c, x, 0, x + 96, h, (30, 26, 36), 0)
        c.put(c.mask(lambda p: [p.poly([(x, y), (x + 96, y), (x + 86, y + 10), (x + 10, y + 10)]) for y in range(26, h, 58)]), STONE_DARK)
        c.tone(c.mask(box(x, 0, x + 96, h)) * np.clip(c.y / h, 0, 1), -.7)
    for n, (x0, x1) in enumerate(cabinets):
        face = _slab(c, x0 + 2, 10, x1 - 2, h, GREEN, 2)
        c.tone(face * np.clip((c.x - x0) / (x1 - x0) - .5, 0, 1), -.4)
        rng = c.rand("cabinet", n)
        columns = max(2, round((x1 - x0) / 24))
        wide = (x1 - x0 - 12) / columns
        for row in range(7):
            for col in range(columns):
                x, y = x0 + 6 + col * wide, 58 + row * 27
                c.put(c.mask(box(x + 1.4, y, x + wide - 1.4, y + 22)), INK)
                c.put(c.mask(box(x + 3, y + 1.8, x + wide - 3, y + 20.4)), GREEN_DARK)
                for k in range(rng.randrange(0, 4)):
                    c.put(c.mask(box(x + 4, y + 17 - 4 * k, x + wide - 4 - rng.uniform(0, 4), y + 19.6 - 4 * k)), (PAPER, PAPER_DARK, KRAFT_LIGHT)[rng.randrange(3)])
        c.put(c.mask(box(x0 - 3, 0, x1 + 3, 13)), INK)
        c.put(c.mask(box(x0 - 1, 0, x1 + 1, 10)), BRASS)
        c.put(c.mask(box(x0 - 1, 0, x1 + 1, 3)), BRASS_LIGHT)
    # Over each opening's foot, the enamel plate for its word.
    for x in openings:
        c.put(c.mask(box(x + 6, 196, x + 90, 228)), INK)
        c.put(c.mask(box(x + 8, 198, x + 88, 226)), scale(BLUE, .62))
        c.put(c.mask(lambda p: [p.ellipse(x + e, 212, 1.8) for e in (13, 83)]), BRASS_LIGHT)


def mouth(c, _kit):
    """The sorting engine, where the trays go in and come out."""
    w, h = 128, 160
    _slab(c, 12, 8, w - 12, h - 14, GREEN, 2.4)
    c.put(c.mask(box(24, 34, w - 24, h - 34)), INK)
    flaps = [28 + 12 * n for n in range(6)]
    c.put(c.mask(lambda p: [p.poly([(x, 36), (x + 11, 36), (x + 11 + (n % 2), h - 38), (x + n % 2, h - 38)]) for n, x in enumerate(flaps)]), RED_DARK)
    c.put(c.mask(lambda p: [p.rect(x + 1.4, 36, x + 4, h - 40) for x in flaps]), RED)
    for x, y, r in ((30, 14, 17), (w - 32, 20, 13)):
        c.put(c.mask(lambda p: p.ellipse(x, y, r)), INK)
        c.put(c.mask(lambda p: p.ellipse(x, y, r - 2.4)), BRASS)
        c.put(c.mask(lambda p: p.ellipse(x, y, r - 6)), PAPER)
        c.put(c.mask(lambda p: p.line([(x, y), (x + r * .3, y - r * .42)], 2)), RED)
    for x in range(20, w - 14, 11):
        c.put(c.mask(lambda p: [p.ellipse(x, 30, 1.8), p.ellipse(x, h - 24, 1.8)]), BRASS_LIGHT)
    c.put(c.mask(lambda p: p.line([(w - 14, 60), (w - 4, 60), (w - 4, h - 4), (60, h - 4)], 7)), INK)
    c.put(c.mask(lambda p: p.line([(w - 14, 60), (w - 4, 60), (w - 4, h - 4), (60, h - 4)], 4)), BRASS)


def tray(c, _kit):
    """A tray of the overhead rail: a trolley, two rods and the tray, with a
    sack of letters under it."""
    x0, x1, y = TRAY_TOP
    mid = (x0 + x1) / 2
    c.put(c.mask(lambda p: [p.line([(mid, 6), (x, 24), (x, y)], 5) for x in (x0 + 3, x1 - 3)]), INK)
    c.put(c.mask(lambda p: [p.line([(mid, 6), (x, 24), (x, y)], 2.4) for x in (x0 + 3, x1 - 3)]), BRASS)
    for x in (mid - 11, mid + 11):
        c.put(c.mask(lambda p: p.ellipse(x, 6, 6)), INK)
        c.put(c.mask(lambda p: p.ellipse(x, 6, 3.8)), BRASS_LIGHT)
    sack = [(x0 + 14, y + 6), (x1 - 14, y + 6), (x1 - 20, y + 21), (x0 + 20, y + 21)]
    _outlined(c, sack, KRAFT_LIGHT)
    _slab(c, x0, y, x1, y + 8, RED, 1.8)


def press_frame(c, _kit):
    """The frame of the postmark press: two iron columns, its wheel, its bed
    and the parcel on it."""
    w, h = 144, 404
    for x in (10, w - 10):
        _column(c, x, 60, h, 12)
    _slab(c, 2, 40, w - 2, 64, GREEN, 2)
    c.put(c.mask(lambda p: p.ellipse(w / 2, 40, 34)), INK)
    c.put(c.mask(lambda p: p.ring(w / 2, 40, 31, 7)), RED)
    c.put(c.mask(lambda p: [p.line([(w / 2, 40), (w / 2 + 27 * math.cos(a), 40 + 27 * math.sin(a))], 5) for a in np.linspace(0, math.tau, 6)[:-1]]), RED_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(w / 2, 40, 7)), BRASS)
    _slab(c, 14, h - 16, w - 14, h, STONE, 2)
    _parcel(c, 44, h - 44, 100, h - 16, "pressed")


def press_head(c, _kit):
    """The head of the press: a plate to stand on, and a rubber die."""
    x0, x1, y = HEAD_TOP
    die = [(x0 + 16, y + 12), (x1 - 16, y + 12), (x1 - 10, y + 32), (x0 + 10, y + 32)]
    _outlined(c, die, GREEN)
    _slab(c, x0 + 8, y + 31, x1 - 8, y + 38, RED_DARK, 1.6)
    _slab(c, x0, y, x1, y + 12, BRASS, 2)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 7, 1.7) for x in range(x0 + 8, x1 - 4, 16)]), BRASS_DARK)


def gallery(c, _kit):
    """The gallery that the press goes to: an iron floor on brackets from the
    hall's end. Its top is 8 down."""
    w = 144
    for x in (18, 74, 126):
        line = [(x + 14, 20), (x, 32), (x, 60)] if x < 100 else [(x - 14, 20), (x, 32), (x, 60)]
        c.put(c.mask(lambda p: p.line(line, 6)), INK)
        c.put(c.mask(lambda p: p.line(line, 3)), GREEN_LIGHT)
    _slab(c, 1, 9, w - 1, 22, GREEN, 2)
    c.put(c.mask(lambda p: [p.ellipse(x, 16.5, 1.8) for x in range(12, w, 20)]), BRASS)


def end_wall(c, _kit):
    """An end of the hall, over its door: brick, a stone lintel and a lamp."""
    w, h = 64, 368
    wall = c.mask(box(8, 0, w - 8, h))
    c.put(c.mask(box(6, 0, w - 6, h)), INK)
    c.put(wall, BRICK)
    c.tone(wall * (c.noise("brick", 4, 26, 3) - .5), .3)
    c.put(wall * c.mask(lambda p: [p.line([(0, y), (w, y)], 1.2) for y in range(8, h, 10)] + [p.line([(x + (9 if n % 2 else 0), y), (x + (9 if n % 2 else 0), y + 10)], 1.2) for n, y in enumerate(range(8, h, 10)) for x in range(0, w, 18)]), BRICK_DARK, .7)
    _slab(c, 2, h - 24, w - 2, h - 2, TILE)
    c.put(c.mask(lambda p: [p.line([(x, h - 23), (x, h - 3)], 1.4) for x in (22, 42)]), TILE_DARK)


def cornice(c, _kit):
    """A length of the hall's roof: a stone lip, a gutter and glass over it."""
    w, h = 480, 48
    c.put(c.mask(box(0, 6, w, h - 8)), INK)
    c.put(c.mask(box(0, 8, w, 22)), TILE)
    c.put(c.mask(box(0, 8, w, 11)), TILE_LIGHT)
    c.put(c.mask(box(0, 22, w, h - 10)), BRICK)
    c.put(c.mask(lambda p: [p.rect(x, 22, x + 12, 34) for x in range(6, w, 24)]), TILE_DARK)
    c.put(c.mask(lambda p: [p.rect(x, 22, x + 9, 31) for x in range(6, w, 24)]), TILE)


def _glyph(p, letter, x0, y0, x1, y1, t):
    """A capital made of bars `t` wide."""
    ym = (y0 + y1) / 2
    if letter == "P":
        p.rect(x0, y0, x0 + t, y1)
        for box_ in ((x0, y0, x1, y0 + t), (x0, ym - t * .3, x1, ym + t * .7), (x1 - t, y0, x1, ym + t * .7)):
            p.rect(*box_)
    elif letter == "O":
        for box_ in ((x0, y0, x1, y0 + t), (x0, y1 - t, x1, y1), (x0, y0, x0 + t, y1), (x1 - t, y0, x1, y1)):
            p.rect(*box_)
    elif letter == "S":
        for box_ in ((x0, y0, x1, y0 + t), (x0, ym - t / 2, x1, ym + t / 2), (x0, y1 - t, x1, y1), (x0, y0, x0 + t, ym), (x1 - t, ym, x1, y1)):
            p.rect(*box_)
    elif letter == "T":
        p.rect(x0, y0, x1, y0 + t)
        p.rect((x0 + x1 - t) / 2, y0, (x0 + x1 + t) / 2, y1)


def roof_letter(letter, h):
    """A letter of the sign on the roof, on its legs, with its bulbs."""

    def draw(c, _kit):
        if h > 64:
            legs = (20, 76)
            c.put(c.mask(lambda p: [p.line([(x, 60), (x, h)], 7) for x in legs] + [p.line([(legs[0], y), (legs[1], min(h, y + 40))], 5) for y in range(66, h - 12, 40)]), INK)
            c.put(c.mask(lambda p: [p.line([(x, 60), (x, h)], 3.6) for x in legs] + [p.line([(legs[0], y), (legs[1], min(h, y + 40))], 2.4) for y in range(66, h - 12, 40)]), GREEN)
        c.put(c.mask(lambda p: _glyph(p, letter, 8, 2, 88, 64, 22)), INK)
        c.put(c.mask(lambda p: _glyph(p, letter, 10.4, 4.4, 85.6, 61.6, 17.2)), RED)
        c.put(c.mask(box(0, 0, 96, 6)), INK)
        c.put(c.mask(box(2, 1.6, 94, 4.6)), BRASS)
        spots = {"P": [(19, y) for y in (17, 29, 41, 53)] + [(x, 13) for x in (34, 48, 62, 77)] + [(77, 27)] + [(x, 38) for x in (34, 48, 62, 77)],
                 "O": [(19, y) for y in (17, 29, 41, 53)] + [(77, y) for y in (17, 29, 41, 53)] + [(x, y) for x in (34, 48, 62) for y in (13, 53)],
                 "S": [(x, y) for x in (19, 34, 48, 62, 77) for y in (13, 33, 53)] + [(19, 23), (77, 43)],
                 "T": [(x, 13) for x in (19, 34, 48, 62, 77)] + [(48, y) for y in (26, 39, 52)]}[letter]
        c.light(c.mask(lambda p: [p.ellipse(x, y, 6) for x, y in spots], blur=3), LAMP, .5)
        c.put(c.mask(lambda p: [p.ellipse(x, y, 2.7) for x, y in spots]), LAMP_CORE)

    return draw


def office(w, tag, lamps):
    """A part of the Dead Letter Office: a wall of pigeonholes that are full,
    under a brick vault. `lamps` has those near its ends too, so that the
    light goes on from one part to the next."""

    def draw(c, _kit):
        h = 320
        rng = c.rand("office", tag)
        wall = c.mask(box(0, 0, w, h))
        c.put(wall, scale(BRICK_DARK, .62))
        c.put(wall * c.mask(lambda p: [p.line([(0, y), (w, y)], 1) for y in range(0, h, 12)]), INK, .6)
        c.put(c.mask(box(0, 84, w, h)), INK)
        c.put(c.mask(box(0, 88, w, h - 6)), PLANK_DARK)
        size = 40
        for y in range(94, h - 40, size):
            for x in range(0, w, size):
                c.put(c.mask(box(x + 2, y, x + size - 2, y + size - 5)), (30, 22, 28))
                kind = rng.random()
                if kind < .16:
                    continue
                if kind < .74:
                    count = rng.randrange(2, 7)
                    sheets = [(x + 4 + rng.uniform(0, 5), y + size - 8.6 - 4.2 * k, x + size - 4 - rng.uniform(0, 7)) for k in range(count)]
                    for n, (a, yy, b) in enumerate(sheets):
                        c.put(c.mask(box(a, yy, b, yy + 3)), (PAPER, PAPER_DARK, KRAFT_LIGHT, PAPER)[(n + count) % 4])
                elif kind < .9:
                    c.put(c.mask(lambda p: [p.poly([(x + 6 + 5 * k, y + size - 6), (x + 9 + 5 * k, y + 9 + k % 3), (x + 12.4 + 5 * k, y + 9 + k % 3), (x + 9.4 + 5 * k, y + size - 6)]) for k in range(5)]), PAPER_DARK)
                else:
                    _parcel(c, x + 7, y + 10, x + size - 7, y + size - 6, (tag, x, y))
        c.put(c.mask(box(0, 82, w, 93)), INK)
        c.put(c.mask(box(0, 84, w, 90)), PLANK)
        c.put(c.mask(box(0, h - 7, w, h)), INK)
        # The vault's ribs, then the lamps, then what the lamps do not reach.
        for x in range(40, w + 1, 200):
            c.put(c.mask(lambda p: [p.rect(x - 9, 0, x + 9, h), p.poly([(x - 60, 0), (x + 60, 0), (x + 9, 58), (x - 9, 58)])]), INK)
            c.put(c.mask(lambda p: [p.rect(x - 6.5, 0, x + 6.5, h), p.poly([(x - 52, 0), (x + 52, 0), (x + 6.5, 52), (x - 6.5, 52)])]), STONE)
            c.put(c.mask(box(x + 1, 30, x + 6.5, h)), STONE_DARK)
        lit = np.zeros_like(np.asarray(wall), dtype=np.float32)
        for x in lamps:
            lit = np.maximum(lit, np.exp(-(((c.x - x) / 170) ** 2 + ((c.y - 120) / 130) ** 2)))
        c.tint(wall * (1 - lit), (22, 26, 44), .66)
        for x in lamps:
            _lampshade(c, x, 0, 74, 120)
        webs = [(rng.uniform(20, w - 20), 0) for _ in range(w // 260)]
        for x, y in webs:
            c.put(c.mask(lambda p: [p.line([(x, y), (x + 34 * math.cos(a), y + 34 * math.sin(a))], .8) for a in np.linspace(.3, math.pi - .3, 5)]
                         + [p.line([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(.3, math.pi - .3, 5)], .8) for r in (12, 22, 31)]), PAPER, .5)

    return draw


def shaft(c, _kit):
    """The back of a shaft from the hall to the office."""
    w, h = 96, 128
    wall = c.mask(box(0, 0, w, h))
    c.put(wall, STONE_DARK)
    c.put(wall * c.mask(lambda p: [p.line([(0, y), (w, y)], 1.3) for y in range(6, h, 14)] + [p.line([(x + (12 if n % 2 else 0), y), (x + (12 if n % 2 else 0), y + 14)], 1.3) for n, y in enumerate(range(6, h, 14)) for x in range(0, w, 24)]), INK, .6)
    c.tone(wall * np.clip(c.y / h, 0, 1), -.3)
    c.tone(wall * np.clip(abs(c.x - w / 2) / (w / 2) - .5, 0, 1), -.5)


def heap(c, _kit):
    """All the letters that nobody could deliver. Its flat top is 24 down."""
    w, h, top = 752, 120, 24
    skin = [(16, h), (110, 78), (192, top), (560, top), (650, 78), (736, h)]
    c.put(c.mask(lambda p: p.line(skin, 5)), INK)
    c.put(c.mask(lambda p: p.poly(skin)), PAPER_DARK)
    rng = c.rand("heap")
    def height(x):
        return float(np.interp(x, [p[0] for p in skin], [p[1] for p in skin]))
    for y in range(h + 4, top - 4, -9):
        spots = [x for x in range(20, w - 16, 15) if height(x) < y - 3]
        rng.shuffle(spots)
        for x in spots:
            colour = (PAPER, PAPER, PAPER_DARK, KRAFT_LIGHT, (232, 196, 186), (196, 208, 214))[rng.randrange(6)]
            _letter(c, x + rng.uniform(-5, 5), max(y + rng.uniform(-3, 3), height(x) + 9), rng.uniform(20, 30), rng.uniform(-.5, .5), colour, (RED, None, BLUE, None)[rng.randrange(4)])
    body = c.mask(lambda p: p.poly(skin))
    c.tone(body * np.clip((c.y - 50) / 80, 0, 1), -.3)


def tube(c, _kit):
    """The pneumatic tube, from the office up to the rails: glass with brass
    collars, and a horn at the top."""
    w, h = 128, 1168
    x0, x1 = 16, 112
    glass = c.mask(box(x0, 30, x1, h))
    c.put(glass, (176, 214, 208), .22)
    c.put(c.mask(lambda p: [p.rect(x0 + 8, 34, x0 + 15, h), p.rect(x0 + 19, 34, x0 + 21, h)]), (240, 252, 246), .5)
    c.put(c.mask(box(x1 - 13, 34, x1 - 4, h)), (56, 96, 100), .32)
    for x in (x0, x1):
        c.put(c.mask(box(x - 3.4, 30, x + 3.4, h)), INK)
        c.put(c.mask(box(x - 1.6, 30, x + 1.6, h)), GREEN_LIGHT)
    for y in range(120, h - 40, 156):
        _slab(c, x0 - 9, y, x1 + 9, y + 16, BRASS, 2)
        c.put(c.mask(lambda p: [p.ellipse(x, y + 9, 2.2) for x in range(x0, x1 + 1, 16)]), BRASS_DARK)
    horn = [(2, 4), (126, 4), (x1 + 5, 40), (x0 - 5, 40)]
    c.put(c.mask(lambda p: [p.line([horn[0], horn[3]], 6), p.line([horn[1], horn[2]], 6)]), INK)
    c.put(c.mask(lambda p: [p.line([horn[0], horn[3]], 3), p.line([horn[1], horn[2]], 3)]), BRASS_LIGHT)
    _slab(c, x0 - 9, 38, x1 + 9, 50, BRASS, 2)


def capsule(c, _kit):
    """The capsule of the tube. A traveler stands on its lid."""
    x0, x1, y = CAPSULE_TOP
    body = _slab(c, x0 + 3, y + 8, x1 - 3, y + 62, RED, 2.2)
    c.tone(body * np.clip((c.x - 48) / 40, -.5, 1), -.34)
    c.put(c.mask(box(x0 + 10, y + 12, x0 + 17, y + 58)), RED_LIGHT)
    _letter(c, 48, y + 34, 34, 0)
    for yy in (y, y + 58):
        _slab(c, x0, yy, x1, yy + 10, BRASS, 2)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 5.4, 1.7) for x in range(x0 + 7, x1 - 3, 11)]), BRASS_DARK)


def _roller(c, x, y, r=5.4):
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 1.4)), INK)
    c.put(c.mask(lambda p: p.ellipse(x, y, r)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(x - 1.2, y - 1.2, r * .4)), BRASS_LIGHT)


def ramp(c, _kit):
    """The loading ramp: a belt on rollers that goes from the road up to the
    gantry. Its foot is at (8, 208) and its head at (392, 16)."""
    a, b, h = (8, 208), (392, 16), 208
    slope = (b[1] - a[1]) / (b[0] - a[0])
    at = lambda x: a[1] + (x - a[0]) * slope
    for x in range(120, 392, 88):
        c.put(c.mask(box(x - 7, at(x), x + 7, h)), INK)
        c.put(c.mask(box(x - 5, at(x), x + 5, h)), GREEN)
        c.put(c.mask(box(x + 1, at(x), x + 5, h)), GREEN_DARK)
    c.put(c.mask(lambda p: [p.line([(x, h - 4), (x + 88, at(x + 88) + 24)], 5) for x in range(120, 300, 88)]), INK)
    side = [(a[0], a[1]), b, (b[0], b[1] + 20), (a[0] + 40, a[1])]
    face = _outlined(c, side, GREEN, 4)
    c.tone(face, -.06)
    for x in range(28, 392, 20):
        _roller(c, x, at(x) + 9)
    c.put(c.mask(lambda p: p.line([a, b], 6)), INK)
    c.put(c.mask(lambda p: p.line([(a[0], a[1] - .4), (b[0], b[1] - .4)], 3)), RED_DARK)


def gantry(c, _kit):
    """The flat of the loading gantry, 16 down, between the two ramps."""
    w, h = 256, 208
    for x in (24, 128, 232):
        c.put(c.mask(box(x - 8, 20, x + 8, h)), INK)
        c.put(c.mask(box(x - 6, 20, x + 6, h)), GREEN)
        c.put(c.mask(box(x + 1, 20, x + 6, h)), GREEN_DARK)
    c.put(c.mask(lambda p: [p.line([(x + 8 * e, 80), (x + 46 * e, 38)], 7) for x, e in ((24, 1), (128, -1), (128, 1), (232, -1))]), INK)
    c.put(c.mask(lambda p: [p.line([(x + 8 * e, 80), (x + 46 * e, 38)], 3.6) for x, e in ((24, 1), (128, -1), (128, 1), (232, -1))]), GREEN_LIGHT)
    _slab(c, 0, 18, w, 38, GREEN, 2)
    for x in range(10, w, 20):
        _roller(c, x, 27)
    c.put(c.mask(box(0, 13, w, 19)), INK)
    c.put(c.mask(box(0, 14, w, 17.4)), RED_DARK)


def coach(c, _kit):
    """The mail coach, with its lamps and the post's horn on its door."""
    w, h = 256, 144
    body = [(26, 20), (230, 20), (238, 34), (232, 92), (196, 108), (58, 108), (22, 92), (18, 34)]
    face = _outlined(c, body, RED, 5)
    c.tone(face * np.clip((c.y - 62) / 46, 0, 1), -.34)
    c.put(c.mask(box(22, 62, 234, 68)), BRASS)
    for x0, x1 in ((34, 82), (174, 222)):
        c.put(c.mask(box(x0 - 2, 30, x1 + 2, 58)), INK)
        c.put(c.mask(box(x0, 32, x1, 56)), (246, 206, 134))
        c.put(c.mask(lambda p: p.poly([(x0, 32), (x0 + 16, 32), (x0 + 6, 56), (x0, 56)])), RED_DARK)
    c.put(c.mask(box(98, 24, 158, 106)), INK)
    c.put(c.mask(box(101, 27, 155, 103)), scale(RED, 1.12))
    c.put(c.mask(box(107, 32, 149, 58)), (246, 206, 134))
    c.put(c.mask(lambda p: [p.ring(126, 82, 12, 4), p.line([(126, 70), (142, 72), (150, 66)], 4)]), BRASS_LIGHT)
    _slab(c, 14, 10, 242, 20, GREEN_DARK, 2)
    for x, y, r in ((62, 112, 30), (196, 112, 30)):
        c.put(c.mask(lambda p: p.ellipse(x, y, r)), INK)
        c.put(c.mask(lambda p: p.ring(x, y, r - 2.4, 6)), BRASS)
        c.put(c.mask(lambda p: [p.line([(x, y), (x + (r - 6) * math.cos(a), y + (r - 6) * math.sin(a))], 4) for a in np.linspace(.2, .2 + math.tau, 11)[:-1]]), BRASS)
        c.put(c.mask(lambda p: p.ellipse(x, y, 7)), RED)
    for x in (10, 246):
        c.light(c.mask(lambda p: p.ellipse(x, 44, 16), blur=8), LAMP, .6)
        _slab(c, x - 5, 36, x + 5, 52, BRASS, 1.6)
        c.put(c.mask(box(x - 2.8, 39, x + 2.8, 49)), LAMP_CORE)


def board(w, h=176):
    """A blue enamel board on two iron legs, for the words of a sign."""

    def draw(c, _kit):
        for x in (w * .2, w * .8):
            c.put(c.mask(box(x - 5, 6, x + 5, h)), INK)
            c.put(c.mask(box(x - 3, 6, x + 3, h)), GREEN)
        c.put(c.mask(box(2, 2, w - 2, 38)), INK)
        c.put(c.mask(box(4.4, 4.4, w - 4.4, 35.6)), PAPER)
        c.put(c.mask(box(7, 7, w - 7, 33)), scale(BLUE, .62))

    return draw


def fragile(c, _kit):
    """A crate that says to be careful with it."""
    w, h = 64, 56
    _slab(c, 3, 3, w - 3, h - 1, PLANK, 2.4)
    c.put(c.mask(lambda p: [p.line([(4, y), (w - 4, y)], 1.6) for y in (19, 36)]), PLANK_DARK)
    c.put(c.mask(lambda p: [p.rect(4, 4, 11, h - 2), p.rect(w - 11, 4, w - 4, h - 2)]), PLANK_DARK)
    c.put(c.mask(box(17, 10, 47, 47)), INK)
    c.put(c.mask(box(18.6, 11.6, 45.4, 45.4)), PAPER)
    c.put(c.mask(lambda p: [p.poly([(25, 15), (39, 15), (37, 27), (32, 30), (27, 27)]), p.line([(32, 28), (32, 40)], 2.6), p.line([(26, 41), (38, 41)], 3)]), RED)
    c.put(c.mask(lambda p: p.line([(33, 15), (30, 20), (34, 23), (31, 28)], 1.6)), PAPER)


PIECES = {
    "frontier_post_hall_west": Piece((0, 0, 944, HALL), hall(944, "west", (124, 524, 700), (16, 420, 612, 928), (330, 780))),
    "frontier_post_hall_east": Piece((0, 0, 976, HALL), hall(976, "east", (180, 348, 740), (88, 264, 440, 632, 848), (536, 900))),
    "frontier_post_clock": Piece((0, 0, 96, 96), clock),
    "frontier_post_bins": Piece((0, 0, 736, 256), bins),
    "frontier_post_mouth": Piece((0, 0, 128, 160), mouth),
    "frontier_post_tray": Piece((0, 0, *TRAY), tray, px=2.0),
    "frontier_post_press": Piece((0, 0, 144, 404), press_frame),
    "frontier_post_press_head": Piece((0, 0, *HEAD), press_head, px=2.0),
    "frontier_post_gallery": Piece((0, 0, 144, 72), gallery),
    "frontier_post_end_wall": Piece((0, 0, 64, 368), end_wall),
    "frontier_post_cornice": Piece((0, 0, 480, 48), cornice),
    **{f"frontier_post_letter_{letter.lower()}": Piece((0, 0, 96, h), roof_letter(letter, h)) for letter, h in (("P", 64), ("O", 112), ("S", 160), ("T", 176))},
    **{f"frontier_post_parcel_{n}": Piece((0, 0, 64, 64), parcel(n)) for n in (1, 2, 3, 4)},
    "frontier_post_office_west": Piece((0, 0, 880, 320), office(880, "west", (140, 540, 940))),
    "frontier_post_office_east": Piece((0, 0, 880, 320), office(880, "east", (-340, 60, 460, 700))),
    "frontier_post_shaft": Piece((0, 0, 96, 128), shaft),
    "frontier_post_heap": Piece((0, 0, 752, 120), heap),
    "frontier_post_tube": Piece((0, 0, 128, 1168), tube),
    "frontier_post_capsule": Piece((0, 0, *CAPSULE), capsule, px=2.0),
    "frontier_post_ramp": Piece((0, 0, 400, 208), ramp),
    "frontier_post_gantry": Piece((0, 0, 256, 208), gantry),
    "frontier_post_coach": Piece((0, 0, 256, 144), coach),
    **{f"frontier_post_board_{w}": Piece((0, 0, w, 176), board(w)) for w in (176, 304)},
    "frontier_post_fragile": Piece((0, 0, 64, 56), fragile),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import scene_assets, scene_frame

SCENE_ASSETS = scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return scene_frame(PIECES, PAL, target, row, index, density)
