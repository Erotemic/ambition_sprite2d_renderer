"""Draw the gallery signs and stonework of the Noodly Nave."""

from ._district_props import Piece, targets
from ._town_kit import box

STONE = (95, 67, 72)
SHADOW = (57, 41, 53)
MORTAR = (79, 56, 64)
BRONZE = (160, 108, 72)
GOLD = (221, 168, 92)
WATER = (152, 208, 220)
OFFERING = (169, 199, 126)
SILVER = (218, 214, 221)


def sign(c, x, y, post, floor, color, emblem):
    """Draw a sign where the route enters the main hall."""
    c.put(c.mask(lambda p: p.line([(post, floor), (post, y - 19), (x, y - 19)], 4)), STONE)
    c.put(c.mask(box(post - 8, floor - 6, post + 8, floor)), BRONZE)
    c.put(c.mask(lambda p: p.poly([(x - 35, y - 17), (x + 35, y - 17),
                                    (x + 35, y + 17), (x, y + 28), (x - 35, y + 17)])), SHADOW)
    c.put(c.mask(box(x - 35, y - 19, x + 35, y - 16)), BRONZE)
    c.put(c.mask(lambda p: [p.ellipse(px, y + 11, 2) for px in (x - 28, x + 28)]), BRONZE)
    emblem(c, x, y + 1, color)


def wheel(c, x, y, color):
    c.put(c.mask(lambda p: p.ring(x, y, 13, 3)), color)
    c.put(c.mask(lambda p: (p.line([(x - 12, y), (x + 12, y)], 2),
                            p.line([(x, y - 12), (x, y + 12)], 2), p.ellipse(x, y, 4))), color)


def bell(c, x, y, color):
    c.put(c.mask(lambda p: p.poly([(x - 6, y - 11), (x + 6, y - 11), (x + 9, y + 6),
                                    (x + 14, y + 10), (x - 14, y + 10), (x - 9, y + 6)])), color)
    c.put(c.mask(lambda p: p.ellipse(x, y + 13, 3)), color)


def vessel(c, x, y, color):
    c.put(c.mask(box(x - 14, y - 11, x + 14, y - 8)), color)
    c.put(c.mask(lambda p: p.poly([(x - 11, y - 6), (x + 11, y - 6), (x + 7, y + 4),
                                    (x + 2, y + 7), (x + 2, y + 11), (x + 7, y + 13),
                                    (x - 7, y + 13), (x - 2, y + 11), (x - 2, y + 7), (x - 7, y + 4)])), color)


def colander(c, x, y, color):
    c.put(c.mask(box(x - 22, y - 7, x + 22, y - 4)), color)
    c.put(c.mask(lambda p: p.poly([(x - 15, y - 3), (x + 15, y - 3), (x + 10, y + 9),
                                    (x + 6, y + 12), (x - 6, y + 12), (x - 10, y + 9)])), color)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, y + 2, 1.4) for dx in (-7, 0, 7)]), SHADOW)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, y + 7, 1.4) for dx in (-4, 4)]), SHADOW)


def nave(c, kit):
    for top, bottom in ((192, 624), (624, 1008), (1008, 1648)):
        for x in (736, 864):
            c.put(c.mask(box(x - 12, top, x + 12, bottom)), SHADOW)
            c.put(c.mask(box(x - 9, top, x - 4, bottom)), STONE)
            for y in range(top + 32, bottom - 16, 48):
                c.put(c.mask(box(x - 12, y, x + 12, y + 2)), MORTAR)
            c.put(c.mask(box(x - 16, bottom - 12, x + 16, bottom)), BRONZE)
        c.put(c.mask(box(732, top, 868, top + 8)), STONE)
    sign(c, 400, 90, 405, 192, GOLD, bell)
    sign(c, 400, 906, 405, 1008, WATER, wheel)
    sign(c, 1200, 90, 1195, 192, SILVER, colander)
    sign(c, 1101, 906, 1096, 1008, OFFERING, vessel)


PIECES = {"noodly_nave_fixtures": Piece((16, 16, 1584, 1648), nave, px=1.25)}
TARGETS = targets(PIECES, {"accent": GOLD})
