"""The hall of the Shadow Clan (`ninja_dojo`, PvN dimension): the clan's dojo,
between the village forest and the Mockingbird's arena.

Drawn in the room's coordinates (`_district_props`): the floor (y 608), the
practice floor (y 512, x 384..672), the doors (to
the hub x 56, to the village forest x 720, to the arena x 1180).

- `dojo_wall_bay`: one bay of the hall, 160 wide: a lit shoji screen between
  two halves of a post. The room is eight of them side by side.
- `dojo_practice_floor` and its two steps; racks of practice swords and of
  staffs; a gong; a shrine and its bonsai; a paper lantern; a hanging scroll
  of brush strokes, and the scroll the Mockingbird "corrected": bird
  footprints across its kata; feathers, for the arena's door.

Everyday architecture, drawn with care: no costume and no joke at the
culture's cost (the joke is the bird's). Animations: ``idle``, 1 frame. No
drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import edge_line
from .ninja_village_props import PAL

W, FLOOR = 1280, 608
PRACTICE_FLOOR = (384, 672, 512)
STEPS = ((288, 384, 560), (672, 720, 560))
TIMBER = (44, 30, 24)
TIMBER_LIGHT = (96, 66, 46)
PAPER = (238, 226, 196)
INK = (30, 26, 28)
RED = (176, 40, 36)
GOLD = (210, 170, 80)
TATAMI = (170, 166, 110)


LACQUER = (24, 20, 24)
STEEL = (206, 210, 220)
LEAF = (62, 108, 62)


def wall_bay(c, _k):
    g = FLOOR
    c.put(c.mask(box(0, 0, 160, g)), (30, 22, 20))
    # The transom between the two beams: thin slats, crossed.
    transom = c.mask(box(8, 58, 152, 158))
    c.put(transom, (46, 33, 27))
    c.put(transom * c.mask(lambda p: ([p.line([(x, 58), (x + 100, 158)], 1.6) for x in range(-92, 152, 20)],
                                      [p.line([(x + 100, 58), (x, 158)], 1.6) for x in range(-92, 152, 20)])), (70, 49, 37))
    c.put(transom * c.mask(lambda p: (p.rect(8, 58, 152, 61), p.rect(8, 155, 152, 158), p.rect(8, 58, 11, 158), p.rect(149, 58, 152, 158))), TIMBER_LIGHT)
    # The screen: paper with the lamp's light behind it, in a double frame.
    x0, y0, x1, y1 = 10, 180, 150, g - 80
    paper = c.mask(box(x0, y0, x1, y1))
    c.paint(paper, c.ramp([(y0, (226, 208, 170)), ((y0 + y1) / 2, (250, 236, 206)), (y1, (232, 208, 164))]))
    c.light(paper * c.mask(lambda p: p.ellipse(80, 350, 60, 120), blur=22), (255, 238, 200), .3)
    fibres = c.rand("washi")
    c.put(paper * c.mask(lambda p: [p.line([(fx, fy), (fx + fibres.uniform(-7, 7), fy + fibres.uniform(-5, 5))], .6)
                                    for fx, fy in ((fibres.uniform(x0, x1), fibres.uniform(y0, y1)) for _ in range(46))]), (190, 164, 120), .5)
    c.put(c.mask(lambda p: ([p.rect(x - .9, y0, x + .9, y1) for x in (31, 55, 105, 129)],
                            [p.rect(x0, y - .9, x1, y + .9) for y in np.arange(y0 + 29, y1, 29)])), (74, 52, 40))
    c.put(c.mask(lambda p: (p.rect(x0, y0, x1, y0 + 5), p.rect(x0, y1 - 5, x1, y1), p.rect(x0, y0, x0 + 4, y1), p.rect(x1 - 4, y0, x1, y1),
                            p.rect(77, y0, 83, y1))), TIMBER)
    c.put(c.mask(lambda p: (p.rect(79.6, y0, 80.4, y1), p.rect(x0 + 1, y0 + 5, x0 + 1.8, y1 - 5))), TIMBER_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, 372, 2.2, 5) for x in (74, 86)]), LACQUER)
    # The low wall of boards, and the edge of the mats on the floor.
    c.put(c.mask(box(0, g - 80, 160, g)), (60, 42, 32))
    c.put(c.mask(lambda p: [p.rect(x, g - 74, x + 1.4, g - 6) for x in range(24, 150, 28)]), (40, 28, 23))
    c.put(c.mask(lambda p: [p.rect(x + 1.4, g - 74, x + 2.2, g - 6) for x in range(24, 150, 28)]), (82, 58, 43))
    c.put(c.mask(box(0, g - 82, 160, g - 75)), TIMBER)
    c.put(c.mask(box(0, g - 82, 160, g - 80.6)), TIMBER_LIGHT)
    c.put(c.mask(box(0, g - 6, 160, g)), TATAMI)
    c.put(c.mask(lambda p: (p.rect(0, g - 6, 160, g - 4.8), p.rect(78.5, g - 6, 81.5, g))), (60, 60, 40))
    # The two beams and the halves of the posts, with their nail covers.
    for y, h in ((40, 18), (160, 20)):
        c.put(c.mask(box(0, y, 160, y + h)), TIMBER)
        c.put(c.mask(box(0, y, 160, y + 1.6)), TIMBER_LIGHT)
        c.put(c.mask(box(0, y + h - 2, 160, y + h)), (28, 19, 16))
    c.put(c.mask(lambda p: (p.rect(0, 0, 8, g), p.rect(152, 0, 160, g))), TIMBER)
    c.put(c.mask(box(152, 0, 153.6, g)), TIMBER_LIGHT)
    c.put(c.mask(box(6.4, 0, 8, g)), (28, 19, 16))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 5) for x in (0, 160) for y in (49, 170)]), LACQUER)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 3.6) for x in (0, 160) for y in (49, 170)]), GOLD)


def practice_floor(c, _k):
    left, right, top = PRACTICE_FLOOR
    middle = (left + right) / 2
    for x, lean in ((left + 16, 1), (middle, 1), (middle, -1), (right - 16, -1)):
        c.put(c.mask(lambda p: p.line([(x, top + 48), (x + 30 * lean, top + 16)], 5)), TIMBER)
    for x in (left + 16, middle, right - 16):
        c.put(c.mask(box(x - 5, top + 10, x + 5, FLOOR)), TIMBER)
        c.put(c.mask(box(x - 5, top + 19, x - 3.6, FLOOR)), TIMBER_LIGHT)
        c.put(c.mask(box(x - 8, FLOOR - 5, x + 8, FLOOR)), LACQUER)
    c.put(c.mask(box(left, top, right, top + 19)), TIMBER_LIGHT)
    grain = c.rand("grain")
    c.put(c.mask(lambda p: [p.rect(x, y, x + grain.uniform(14, 40), y + .8) for x, y in
                            ((grain.uniform(left, right - 40), grain.uniform(top + 7, top + 15)) for _ in range(20))]), (74, 50, 35))
    edge_line(c, left, right, top, TATAMI, 4)
    c.put(c.mask(lambda p: [p.rect(x, top, x + 2, top + 5) for x in range(left + 48, right, 48)]), (97, 98, 64))
    c.put(c.mask(box(left, top + 16, right, top + 19)), TIMBER)


def floor_step(width):
    def draw(c, _k):
        c.put(c.mask(lambda p: [p.rect(x, 8, x + 7, 48) for x in (8, width - 15)]), TIMBER)
        c.put(c.mask(lambda p: [p.rect(x, 12, x + 1.4, 48) for x in (8, width - 15)]), TIMBER_LIGHT)
        c.put(c.mask(box(8, 30, width - 8, 34)), TIMBER)
        c.put(c.mask(box(0, 0, width, 12)), TIMBER_LIGHT)
        c.put(c.mask(box(0, 10, width, 12)), TIMBER)
        c.put(c.mask(box(5, 6, width - 5, 6.9)), (74, 50, 35))
        edge_line(c, 0, width, 0, (145, 111, 74), 3)
    return draw


def rack_frame(c, rests):
    """Two posts on feet. The rests hold the arms one over the other."""
    for x in (12, 92):
        c.put(c.mask(lambda p: p.poly([(x - 11, 124), (x - 8, 117), (x + 8, 117), (x + 11, 124)])), LACQUER)
        c.put(c.mask(box(x - 4, 0, x + 4, 119)), TIMBER)
        c.put(c.mask(box(x - 4, 0, x - 2.6, 119)), TIMBER_LIGHT)
        c.put(c.mask(lambda p: p.poly([(x - 5.5, 3), (x, -1), (x + 5.5, 3)])), LACQUER)
    c.put(c.mask(box(12, 106, 92, 112)), TIMBER_LIGHT)
    c.put(c.mask(box(12, 110, 92, 112)), TIMBER)
    for y in rests:
        c.put(c.mask(lambda p: [p.line([(x - 6, y - 3), (x - 4, y + 3), (x + 4, y + 3), (x + 6, y - 3)], 3) for x in (12, 92)]), LACQUER)


def sword_rack(c, _k):
    """Three swords in their scabbards, edge up, with their cords."""
    rests = (24, 54, 84)
    rack_frame(c, rests)
    for y, lacquer, wrap in zip(rests, (LACQUER, (110, 28, 30), (32, 44, 70)), ((226, 218, 200), (40, 34, 38), (178, 146, 82))):
        bow = lambda x: y - 2.6 - 5.0 * (1 - ((x - 58) / 56) ** 2)
        scabbard = [(x, bow(x)) for x in np.linspace(34, 114, 24)]
        hilt = [(x, bow(x)) for x in np.linspace(4, 32, 10)]
        c.put(c.mask(lambda p: p.line(scabbard, 5.2)), LACQUER)
        c.put(c.mask(lambda p: p.line(scabbard, 3.8)), lacquer)
        c.put(c.mask(lambda p: p.line([(x, v - 1.1) for x, v in scabbard], .8)), mix(lacquer, (255, 255, 255), .45))
        c.put(c.mask(lambda p: p.line(hilt, 5)), LACQUER)
        c.put(c.mask(lambda p: [p.poly([(x - 2, bow(x)), (x, bow(x) - 2), (x + 2, bow(x)), (x, bow(x) + 2)]) for x in np.arange(7, 31, 4.6)]), wrap)
        c.put(c.mask(lambda p: (p.ellipse(33, bow(33), 1.8, 5), p.ellipse(113.5, bow(113.5), 1.8, 2.8), p.ellipse(4, bow(4), 1.8, 2.8))), GOLD)
        c.put(c.mask(lambda p: (p.line([(44, bow(44)), (47, y + 6), (53, y + 9), (58, y + 4), (56, bow(56))], 1.3), p.line([(53, y + 9), (52, y + 15)], 1.3))), wrap)


def staff_rack(c, _k):
    """Staffs of pale oak, longer than the rack, gripped dark at the middle."""
    rests = (24, 46, 68, 90)
    rack_frame(c, rests)
    for n, y in enumerate(rests):
        x0, x1, v = 1 + n % 2 * 3, 106 - n % 3 * 2, y - 1
        c.put(c.mask(box(x0, v - 3, x1, v + 3)), (104, 72, 44))
        c.put(c.mask(box(x0 + .6, v - 2.2, x1 - .6, v + 1.8)), (206, 166, 108))
        c.put(c.mask(box(x0 + 1, v - 2, x1 - 1, v - .8)), (238, 208, 156))
        c.put(c.mask(box(42, v - 3, 64, v + 3)), (66, 44, 38))
        c.put(c.mask(lambda p: [p.line([(x, v + 2.8), (x + 3, v - 2.8)], .8) for x in range(42, 62, 4)]), (128, 90, 66))
        c.put(c.mask(lambda p: (p.rect(x0, v - 3, x0 + 3, v + 3), p.rect(x1 - 3, v - 3, x1, v + 3))), LACQUER)


def gong(c, _k):
    """The gong in its gate, on red cords, with the beater on a hook."""
    g = 212
    for x in (16, 112):
        c.put(c.mask(lambda p: p.poly([(x - 14, g), (x - 11, g - 9), (x + 11, g - 9), (x + 14, g)])), LACQUER)
        c.put(c.mask(lambda p: p.poly([(x - 9, g - 9), (x, g - 40), (x + 9, g - 9)])), TIMBER)
        c.put(c.mask(box(x - 4, 14, x + 4, g - 8)), TIMBER)
        c.put(c.mask(box(x - 4, 14, x - 2.6, g - 8)), TIMBER_LIGHT)
    c.put(c.mask(box(12, 142, 116, 149)), TIMBER); c.put(c.mask(box(12, 142, 116, 143.4)), TIMBER_LIGHT)
    c.put(c.mask(box(12, 26, 116, 32)), TIMBER)
    c.put(c.mask(lambda p: p.poly([(0, 6), (4, 2), (64, 8), (124, 2), (128, 6), (125, 14), (64, 18), (3, 14)])), LACQUER)
    c.put(c.mask(lambda p: p.poly([(3, 6), (6, 4), (64, 9.6), (122, 4), (125, 6), (64, 11.4)])), RED)
    gx, gy, r = 64, 84, 38
    c.put(c.mask(lambda p: [p.line([(gx + d, 30), (gx + d * .92, gy - 27)], 2.6) for d in (-26, 26)]), RED)
    c.put(c.mask(lambda p: [p.ellipse(gx + d, 31, 3.4) for d in (-26, 26)]), RED)
    c.put(c.mask(lambda p: p.ellipse(gx, gy, r)), (92, 58, 28))
    disc = c.mask(lambda p: p.ellipse(gx, gy, r - 1.4))
    c.put(disc, (176, 122, 50))
    c.put(disc * c.mask(lambda p: p.ellipse(gx - 5, gy - 6, r - 6), blur=5), (212, 162, 80), .8)
    rng = c.rand("hammered")
    dents = [(gx + d * math.cos(a), gy + d * math.sin(a)) for d, a in ((rng.uniform(15, 32), rng.uniform(0, math.tau)) for _ in range(70))]
    c.put(disc * c.mask(lambda p: [p.ellipse(x, y, 1.6, 1.2) for x, y in dents]), (150, 100, 42), .55)
    c.put(disc * c.mask(lambda p: [p.ellipse(x - .5, y - .6, .7) for x, y in dents]), (240, 204, 128), .6)
    c.put(disc * c.mask(lambda p: [p.ring(gx, gy, q, 1.4) for q in (13, 33)]), (126, 82, 36))
    c.put(c.mask(lambda p: p.ellipse(gx, gy, 10)), (196, 142, 62))
    c.put(c.mask(lambda p: p.ellipse(gx - 2.6, gy - 3, 5.5), blur=1.6), (255, 226, 160), .8)
    c.light(c.mask(lambda p: p.ellipse(gx - 15, gy - 17, 11, 7), blur=4), (255, 236, 190), .45)
    c.put(c.mask(lambda p: p.line([(112, 154), (112, 182)], 3)), (128, 92, 62))
    c.put(c.mask(lambda p: p.ellipse(112, 187, 6.5, 8)), (188, 60, 52))
    c.put(c.mask(lambda p: p.ellipse(110, 184, 2.2, 3)), (226, 116, 98))
    c.put(c.mask(lambda p: p.ring(112, 151, 3, 1.2)), GOLD)


def shrine(c, _k):
    """The cabinet of the clan's shrine."""
    c.put(c.mask(lambda p: [p.rect(x, 52, x + 12, 66) for x in (10, 74)]), LACQUER)
    c.put(c.mask(box(8, 6, 88, 60)), TIMBER)
    for x in (12, 49):
        c.put(c.mask(box(x, 13, x + 35, 56)), TIMBER_LIGHT)
        c.put(c.mask(box(x + 3, 16, x + 32, 53)), (74, 50, 36))
        c.put(c.mask(lambda p: ([p.rect(q, 16, q + 1.3, 53) for q in range(x + 9, x + 32, 6)], [p.rect(x + 3, q, x + 32, q + 1.3) for q in (28, 41)])), TIMBER_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, 35, 2.6) for x in (44.5, 51.5)]), GOLD)
    c.put(c.mask(box(0, 0, 96, 7)), LACQUER)
    c.put(c.mask(box(1, 0, 95, 1.6)), TIMBER_LIGHT)
    # A cloth over the edge, with the clan's mark: a ring and a slash.
    cloth = [(30, 0), (66, 0), (66, 20), (57, 26), (48, 20), (39, 26), (30, 20)]
    c.put(c.mask(lambda p: p.poly(cloth)), RED)
    c.put(c.mask(lambda p: p.line([(66, 20), (57, 26), (48, 20), (39, 26), (30, 20)], 1.4)), GOLD)
    c.put(c.mask(lambda p: (p.ring(48, 10, 5.4, 1.5), p.line([(43, 14), (53, 6)], 1.5))), PAPER)


def bonsai(c, _k):
    c.put(c.mask(lambda p: [p.rect(x, 71, x + 7, 75) for x in (22, 45)]), (52, 32, 28))
    c.put(c.mask(lambda p: p.poly([(15, 59), (59, 59), (54, 72), (20, 72)])), (52, 32, 28))
    c.put(c.mask(lambda p: p.poly([(17.4, 61), (56.6, 61), (52.6, 70.6), (21.4, 70.6)])), (54, 84, 104))
    c.put(c.mask(lambda p: p.line([(20, 63), (53, 63)], 1.2)), (128, 160, 176))
    c.put(c.mask(box(13, 57, 61, 61)), (40, 64, 82))
    c.put(c.mask(lambda p: p.ellipse(37, 57.5, 20, 3.6)), (82, 104, 54))
    trunk = [(34, 58), (30, 50), (33, 42), (43, 36), (45, 28), (39, 20)]
    c.put(c.mask(lambda p: (p.poly([(29, 58), (32, 50), (41, 58)]), p.line(trunk, 5.6), p.line([(34, 43), (24, 37), (16, 36)], 3.4), p.line([(44, 32), (54, 30)], 3)), ), (52, 34, 26))
    c.put(c.mask(lambda p: (p.line([(x - 1, y) for x, y in trunk], 2.2), p.line([(32, 42), (24, 36), (17, 35)], 1.2))), (124, 88, 60))
    pads = ((15, 32, 14, 6.5), (57, 27, 14, 6.5), (37, 14, 17, 8))
    rng = c.rand("needles")
    for x, y, rx, ry in pads:
        lumps = [(x + rx * .72 * u, y + ry * .2 * abs(u) - ry * .25 * (1 - u * u)) for u in np.linspace(-1, 1, 6)]
        c.put(c.mask(lambda p: ([p.ellipse(q, v, rx * .36, ry * .72) for q, v in lumps], p.ellipse(x, y + 1, rx, ry * .55))), (30, 58, 40))
        c.put(c.mask(lambda p: [p.ellipse(q, v - 1.2, rx * .3, ry * .55) for q, v in lumps]), LEAF)
        c.put(c.mask(lambda p: [p.ellipse(q - 1, v - 2.6, rx * .18, ry * .26) for q, v in lumps]), (116, 158, 88))
        c.put(c.mask(lambda p: [p.line([(q, v), (q + rng.uniform(-1.6, 1.6), v - 2.4)], .7) for q, v in
                                ((x + rng.uniform(-rx, rx) * .8, y + rng.uniform(-ry, ry * .3) * .8) for _ in range(18))]), (150, 184, 110), .8)


def scroll(tag, footprints=False):
    """A hanging scroll, 46 by 140, in its cloth mounting."""
    def draw(c, _k):
        w, h = 46, 140
        x, top = 6, 16
        c.put(c.mask(lambda p: p.line([(x + 5, top - 3), (x + w / 2, 3), (x + w - 5, top - 3)], 1.1)), RED)
        c.put(c.mask(lambda p: p.ellipse(x + w / 2, 3, 2)), LACQUER)
        c.put(c.mask(box(x, top - 2, x + w, top + h + 2)), (84, 96, 104) if footprints else (110, 58, 52))
        rng = c.rand("brush", tag)
        c.put(c.mask(lambda p: [p.ellipse(x + 4 + 8 * i + (j % 2) * 4, top + 3 + j * 6, .9) for j in range(23) for i in range(6)]), GOLD, .5)
        c.put(c.mask(box(x + 4, top + 9, x + w - 4, top + h - 11)), PAPER)
        c.put(c.mask(box(x + 4, top + 9, x + w - 4, top + 10)), GOLD)
        # Each figure of the kata: one stroke that is wide where the brush pressed.
        for i in range(5):
            y = top + 22 + i * 21
            start, bend, end = (x + 11 + rng.uniform(-2, 2), y), (x + w / 2 + rng.uniform(-6, 6), y + rng.uniform(4, 9)), (x + w - 11, y + rng.uniform(-4, 5))
            press = rng.uniform(1.6, 2.8)
            t = np.linspace(0, 1, 26)
            path = [((1 - u) ** 2 * start[0] + 2 * u * (1 - u) * bend[0] + u * u * end[0], (1 - u) ** 2 * start[1] + 2 * u * (1 - u) * (bend[1] + 6) + u * u * end[1], press * (1.1 - u) + .4) for u in t]
            c.put(c.mask(lambda p: [p.ellipse(a, b, r) for a, b, r in path]), INK)
            if i % 2:
                c.put(c.mask(lambda p: p.line([(bend[0] + 3, y - 6), (bend[0] - 1, y + 12)], press * .9)), INK)
        c.put(c.mask(box(x + w - 13, top + h - 24, x + w - 7, top + h - 17)), RED)
        if footprints:
            for j in range(7):
                fx, fy = x + 9 + j * 4.6, top + 22 + j * 14 + j % 2 * 4
                c.put(c.mask(lambda p: [p.line([(fx, fy), (fx + 6 * math.cos(a), fy - 6 * math.sin(a))], 1.3) for a in (math.radians(q) for q in (50, 90, 130, 270))]), (70, 92, 128))
        for y in (top - 4, top + h + 1):
            c.put(c.mask(box(x - 4, y, x + w + 4, y + 5)), TIMBER)
            c.put(c.mask(box(x - 4, y, x + w + 4, y + 1.4)), TIMBER_LIGHT)
            c.put(c.mask(lambda p: [p.ellipse(q, y + 2.5, 2.4, 3.4) for q in (x - 4, x + w + 4)]), GOLD)
    return draw


def lantern(c, _k):
    """A paper lantern on its cord. The cord's top is y = 0."""
    c.light(c.mask(lambda p: p.ellipse(0, 54, 40), blur=14), (255, 180, 100), .3)
    c.put(c.mask(box(-.8, 0, .8, 33)), INK)
    body = c.mask(lambda p: p.ellipse(0, 53, 15, 18))
    c.put(body, RED)
    c.light(body * c.mask(lambda p: p.ellipse(0, 55, 10, 12), blur=5), (255, 206, 128), .75)
    c.put(body * c.mask(lambda p: [p.line([(-15, y), (-7, y + 1.8), (0, y + 2.4), (7, y + 1.8), (15, y)], .9) for y in range(38, 70, 5)]), (112, 20, 22), .7)
    c.put(body * c.mask(lambda p: p.ellipse(-7, 47, 2.4, 6), blur=1), (255, 214, 170), .6)
    c.put(c.mask(lambda p: (p.rect(-7, 32, 7, 36.5), p.rect(-6, 69.5, 6, 73))), LACQUER)
    c.put(c.mask(lambda p: (p.rect(-7, 32, 7, 33.2), p.rect(-6, 69.5, 6, 70.4))), GOLD)
    c.put(c.mask(lambda p: (p.ellipse(0, 75, 2), [p.line([(0, 76), (d, 86)], .9) for d in (-2, 0, 2)])), GOLD)


def feathers(c, _k):
    """What the Mockingbird left behind."""
    rng = c.rand("feathers")
    for n in range(7):
        x, y, a = 10 + n * 20 + rng.uniform(-4, 4), rng.uniform(9, 27), rng.uniform(-.7, .7)
        ca, sa = math.cos(a), math.sin(a)
        at = lambda t, w: (x + ca * t * 11 - sa * w, y + sa * t * 11 + ca * w)
        vane = [at(t, w) for t, w in ((-.9, 0), (-.6, 2.6), (.1, 3.6), (.7, 2.6), (1, 0), (.7, -1.8), (0, -2.8), (-.6, -2))]
        grey = (196, 202, 212) if n % 3 else (112, 122, 140)
        c.put(c.mask(lambda p: p.poly(vane)), scale(grey, .66))
        c.put(c.mask(lambda p: p.poly([(x + (q - x) * .86, y + (v - y) * .8) for q, v in vane])), grey)
        c.put(c.mask(lambda p: p.line([at(-1.25, 0), at(.8, 0)], .9)), (246, 246, 240))
        c.put(c.mask(lambda p: p.line([at(.2, 3), at(0, .5)], .8)), scale(grey, .66))


PIECES: Dict[str, Piece] = {
    "dojo_wall_bay": Piece((0, 0, 160, FLOOR), wall_bay),
    "dojo_practice_floor": Piece((PRACTICE_FLOOR[0], PRACTICE_FLOOR[2], PRACTICE_FLOOR[1], FLOOR), practice_floor),
    "dojo_step_wide": Piece((0, 0, 96, 48), floor_step(96)),
    "dojo_step_narrow": Piece((0, 0, 48, 48), floor_step(48)),
    "dojo_sword_rack": Piece((0, -2, 118, 124), sword_rack, px=2.5),
    "dojo_staff_rack": Piece((0, -2, 108, 124), staff_rack, px=2.5),
    "dojo_gong": Piece((0, 0, 128, 212), gong),
    "dojo_shrine": Piece((0, 0, 96, 66), shrine, px=2.5),
    "dojo_bonsai": Piece((0, 0, 74, 76), bonsai, px=2.5),
    "dojo_kata_scroll": Piece((0, 0, 58, 164), scroll("kata"), px=2.5),
    "dojo_corrected_scroll": Piece((0, 0, 58, 164), scroll("mocked", footprints=True), px=2.5),
    "dojo_paper_lantern": Piece((-48, 0, 48, 100), lantern, px=2.5),
    "dojo_feathers": Piece((0, 0, 148, 36), feathers, px=2.5),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
