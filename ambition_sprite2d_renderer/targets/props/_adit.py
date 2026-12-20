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
        # Match the height and slope of each vein at both ends of a bay.
        points = [(x, y + 4 * math.sin(math.tau * x / width + i * .33)
                   + (rng.uniform(-3, 3) if 20 < x < width - 20 else 0))
                  for x in range(-20, width + 21, 20)]
        c.put(c.mask(lambda pen: pen.line(points, 14)) * tunnel, (48, 45, 53))
        c.put(c.mask(lambda pen: pen.line(points, 1.6)) * tunnel, (111, 91, 88))
    # The two painters use different noise fields. Fade to the base stone
    # at the joint and carry the next lamp's light into this bay.
    edge = np.minimum(c.x, width - c.x)
    c.tone(tunnel * np.clip(edge / 27, 0, 1) * (c.noise("rock", 24, 16, 3) - .5), .66)
    for lamp in (-107, width + 93):
        d = ((c.x - lamp) / 75) ** 2 + ((c.y - 154) / 80) ** 2
        c.light(np.exp(-d * 2.5), (242, 144, 68), .46)
    from .hill_village_props import _street_beam
    _street_beam(c, (0, 104), (width, 104), 16, (110, 69, 43))
    for x in (0, 200, width):
        p.rect(max(0, x-8), 96, min(width, x+8), 112, (45, 41, 39))
        p.rect(max(0, x-8), 97, min(width, x+8), 98, (142, 131, 107))
        for dx in (-4, 4):
            if 0 < x+dx < width:
                p.stud(x+dx, 104)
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


def rail(c, _k):
    """Keep the fence on the yard floor as the camera moves."""
    p = Paint(c)
    rng = c.rand("rail")
    # A grassy bank and split rail separate the dry yard from the river.
    p.shape([(0,310), (120,315), (250,331), (410,320), (576,306), (576,352), (0,352)], (77,113,71))
    for x in range(0, 580, 7):
        y = 309 + 19*math.sin(x/180)
        p.line([(x,y+5),(x+rng.uniform(-5,4),y-rng.uniform(2,9))],2,(114,143,76))
    for y in (298,321):
        p.rect(0,y,576,y+7,(95,67,45))
        p.rect(0,y,576,y+1.5,(186,142,86))
    for x in range(25,576,109):
        p.rect(x,288,x+12,352,(89,57,42))
        p.rect(x+1,289,x+9,352,(130,87,55))
        p.rect(x-1,287,x+13,290,(197,149,94))
        for y in (301,324):
            p.stud(x+5,y)
    for x in range(-32,600,65):
        _rock(p,x,352,54,rng.uniform(8,19),(74,86,62))
    c.tone((c.noise("rail", 24, 44, 4) - .5), .15)


PIECES = {
    "hill_salt_gallery": Piece((0, 96, 400, 256), gallery),
    "hill_salt_mouth": Piece((0, 0, 576, 256), mouth),
    "hill_yard_rail": Piece((0, 272, 576, 352), rail),
}
