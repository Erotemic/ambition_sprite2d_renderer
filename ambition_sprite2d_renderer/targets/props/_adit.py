"""The cliff by the workshop, from the waterfall to the salt adit."""

import math

import numpy as np

from ._district_props import Piece
from ._town_kit import box, scale
from ._workshop import Paint


def _rock(p, x, y, width, height, color):
    """Split a shelf at a slant. Keep the upper face in daylight."""
    a = x + width * .22
    b = x + width * .86
    p.shape([(x, y), (a, y - height * .82), (b, y - height), (x + width, y - height * .4),
             (b, y), (x + width * .5, y - 1)], color)
    p.shape([(x, y), (a, y - height * .82), (b, y - height), (a + width * .12, y - height * .6)],
            scale(color, 1.28))
    p.shape([(b, y - height), (x + width, y - height * .4), (b, y), (b - width * .12, y - height * .25)],
            scale(color, .72))


def _timber(p, x, y):
    from .hill_village_props import _street_beam
    c = p.c
    oak = (110, 69, 43)
    _street_beam(c, (x, y + 8), (x - 4, 256), 15, oak)
    _street_beam(c, (x - 2, y + 59), (x - 54, y + 8), 10, oak, pegs=True)
    _street_beam(c, (x - 208, y + 8), (x + 18, y + 8), 16, oak, pegs=True)
    for z in (y + 20, y + 59, 235):
        a = x - (3 if z == 235 else 1)
        p.rect(a - 8, z, a + 8, z + 7, (42, 43, 42))
        p.rect(a - 8, z, a + 8, z + 1, (156, 140, 105))
        p.stud(a + 3, z + 3)
    # A sprung iron hook and a chain carry the light.
    cx = x - 78
    p.line([(cx, y + 10), (cx, y + 51)], 1.4, (29, 27, 31))
    for cy in range(y + 18, y + 51, 6):
        p.oval(cx, cy, 2, 3.8, (31, 30, 34))
        p.oval(cx, cy, .8, 2.4, (158, 128, 80))
    cy = y + 58
    d = ((c.x - cx) / 75) ** 2 + ((c.y - cy) / 80) ** 2
    c.light(np.exp(-d * 2.5), (242, 144, 68), .46)
    p.rect(cx - 8, cy - 10, cx + 8, cy + 12, (54, 39, 36))
    p.rect(cx - 6, cy - 7, cx + 6, cy + 9, (250, 156, 50))
    p.oval(cx, cy + 3, 4, 6, (255, 241, 167))
    for dy in (-10, 10):
        p.rect(cx - 10, cy + dy, cx + 10, cy + dy + 3, (69, 52, 42))
        p.rect(cx - 9, cy + dy, cx + 9, cy + dy + .8, (238, 179, 95))


def _gallery(c, width):
    p = Paint(c)
    tunnel = c.mask(box(0, 96, width, 256))
    c.put(tunnel, (30, 30, 41))
    rng = c.rand("strata")
    # Bands of salt run behind the supports.
    for i in range(9):
        y = 105 + i * 18
        points = [(x, y + 4 * math.sin(x / 43 + i * .33) + rng.uniform(-3, 3)) for x in range(-20, width + 21, 20)]
        c.put(c.mask(lambda pen: pen.line(points, 14)) * tunnel, (48, 45, 53))
        c.put(c.mask(lambda pen: pen.line(points, 1.6)) * tunnel, (111, 91, 88))
    c.tone(tunnel * (c.noise("rock", 24, 16, 3) - .5), .66)
    _timber(p, 171, 96)
    _timber(p, 371, 96)
    for x in (0, 165, 364):
        _rock(p, x, 256, 26, 13, (77, 66, 65))


def gallery(c, _k):
    _gallery(c, 400)


def mouth(c, _k):
    p = Paint(c)
    _gallery(c, 400)
    # The dark passage ends where the meadow catches sunlight.
    clipped = c.mask(box(0, 96, 400, 256))
    c.put(np.clip((c.x - 156) / 240, 0, 1) * clipped, (227, 177, 115), .18)
    for x, y, w, h in ((231, 100, 98, 39), (278, 82, 107, 64), (344, 100, 94, 60),
                        (315, 91, 65, 38), (355, 52, 56, 47), (390, 83, 41, 29)):
        _rock(p, x, y, w, h, (103, 92, 71))
    for x, y, w in ((289, 33, 64), (369, 14, 36), (343, 58, 68)):
        p.line([(x, y), (x + w, y - 7)], 4, (101, 132, 60))
        p.line([(x, y - 1), (x + w, y - 9)], 1, (162, 176, 89))
    for x, w, h in ((361, 50, 28), (396, 25, 16), (415, 14, 10), (340, 33, 14)):
        _rock(p, x, 256, w, h, (116, 106, 90))
    # Keep the name in the room so the normal text system can draw it.
    p.rect(480, 190, 490, 256, (76, 55, 42))
    p.rect(481, 190, 483, 256, (162, 116, 68))
    p.shape([(420, 207), (441, 189), (556, 189), (556, 226), (441, 226)], (52, 37, 33))
    p.shape([(424, 207), (442, 192), (553, 192), (553, 223), (442, 223)], (110, 67, 41))
    p.line([(424, 207), (442, 192), (553, 192)], 1.7, (238, 186, 101))
    p.line([(442, 199), (433, 207), (442, 215)], 3, (255, 213, 140))
    for x in (451, 547):
        p.stud(x, 207)


def falls(c, _k):
    """The far valleys show through the notch beside the cascade."""
    p = Paint(c)
    rng = c.rand("falls")
    p.rect(0, 0, 576, 352, (154, 199, 210))
    c.put(np.clip(c.y / 212, 0, 1), (238, 228, 191), .76)
    for x, y, r in ((434, 68, 71), (501, 65, 60), (495, 49, 37), (560, 68, 46)):
        p.oval(x, y, r, 11, (247, 239, 207))
    for i, color in enumerate(((139, 165, 168), (102, 145, 149), (76, 120, 118))):
        points = [(x, 116 + i * 60 + 29 * math.sin(.022 * x + i) + rng.uniform(-14, 14))
                  for x in range(0, 601, 24)]
        p.shape(points + [(600, 352), (0, 352)], color)
    p.shape([(0, 0), (306, 0), (322, 44), (300, 110), (354, 168), (398, 184),
             (383, 246), (417, 310), (0, 338)], (63, 81, 79))
    for i in range(7):
        y = 303 - i * 52
        for j in range(4):
            x = j * 83 - 36 - i * 4 + rng.uniform(-26, 12)
            width = rng.uniform(118, 160)
            height = rng.uniform(65, 94)
            rim = y + rng.uniform(-15, 8)
            _rock(p, x, rim, width, height, scale((78, 97, 93), rng.uniform(.86, 1.07)))
            if rng.random() > .48:
                p.line([(x + width * .22, rim - height * .82), (x + width * .76, rim - height * .97)],
                       rng.uniform(2, 7), (111, 139, 81))
    for i in range(17):
        x = 368 + 15 * i
        y = 315 + rng.uniform(-8, 10)
        h = rng.uniform(42, 122)
        for t in range(3):
            top = y - h + t * h / 5
            w = h * (.15 + t * .03)
            p.shape([(x, top), (x - w, top + h * .54), (x + w, top + h * .54)], (44, 83, 74))
    p.shape([(0, 295), (237, 288), (320, 303), (576, 292), (576, 352), (0, 352)], (66, 143, 146))
    for i in range(42):
        x = rng.uniform(0, 570)
        y = rng.uniform(305, 348)
        p.line([(x, y), (x + rng.uniform(14, 78), y)], 1.1, (127, 196, 184))
    # Two ribbons split at the lip and meet in spray above the pool.
    for x, width in ((162, 38), (226, 68)):
        p.shape([(x, 0), (x + width, 0), (x + width + 15, 302), (x - 14, 302)], (96, 173, 188))
        for j in range(15):
            u = rng.random()
            dx = x + width * u
            y = rng.uniform(-80, 20)
            p.line([(dx, y), (dx + u * 5, 92), (dx + u * 18 - 9, 235), (dx + u * 33 - 14, 298)],
                   rng.uniform(1, 6), (170, 218, 218) if j % 2 else (126, 191, 204))
        for j in range(42):
            dx = x + width * rng.random()
            y = rng.uniform(0, 300)
            p.line([(dx, y), (dx, min(y + rng.uniform(4, 38), 299))], rng.uniform(.7, 2.5), (218, 238, 228))
        for j in range(18):
            p.oval(x + rng.uniform(-19, width + 14), 299 + rng.uniform(-5, 9), rng.uniform(9, 27),
                   rng.uniform(3, 10), (218, 238, 228))
    for x in range(-32, 600, 59):
        _rock(p, x, 352, 81, rng.uniform(18, 49), (57, 77, 69))
    c.tone((c.noise("falls", 24, 44, 4) - .5), .15)


PIECES = {
    "hill_salt_gallery": Piece((0, 96, 400, 256), gallery),
    "hill_salt_mouth": Piece((0, 0, 576, 256), mouth),
    "hill_western_falls": Piece((0, 0, 576, 352), falls),
}
