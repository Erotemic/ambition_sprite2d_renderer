"""The timbers at the mine door and the roots in the brine cavern."""

from ._district_props import Piece, targets
from ._town_kit import box
from .math_town_terraces import PAL

INK = (46, 26, 38)
BARK = (114, 55, 37)
WOOD = (171, 94, 48)
SUN = (248, 187, 91)
IRON = (76, 77, 95)
EDGE = (149, 170, 181)
SALT = (239, 250, 239)


def polygon(c, ink, *points):
    c.put(c.mask(lambda p: p.poly(points)), ink)


def board(c, x, y, w, h, ink):
    c.put(c.mask(box(x, y, x + w, y + h)), ink)


def boss_door_frame(c, kit):
    """The clear opening is 48 by 96. The door carries the chain."""
    for x in (2, 64):
        board(c, x, 34, 14, 106, INK)
        board(c, x + 2, 35, 10, 103, BARK)
        board(c, x + 3, 35, 7, 103, WOOD)
        board(c, x + 3, 40, 1, 94, SUN)
        for y in (64, 102):
            polygon(c, BARK, (x+6, y-14), (x+8, y), (x+6, y+13), (x+7, y))
        for y in (46, 81, 124):
            board(c, x - 1, y, 16, 12, INK)
            board(c, x, y+2, 14, 8, IRON)
            board(c, x, y+2, 14, 1, EDGE)
            for rad, color, dy in ((3, INK, 0), (2, SUN, -1)):
                c.put(c.mask(lambda p: p.ellipse(x+7, y+6+dy, rad)), color)
    polygon(c, INK, (0, 19), (80, 19), (78, 44), (2, 44))
    board(c, 3, 22, 74, 20, BARK)
    board(c, 3, 23, 74, 12, WOOD)
    board(c, 3, 22, 74, 2, SUN)
    for x in (8, 60):
        for y in (26, 34):
            polygon(c, BARK, (x, y), (x+13, y+2), (x+4, y+3))
    # The salt cutters carve a crystal between two pick heads.
    for side in (-1, 1):
        def shape(ink, points):
            polygon(c, ink, *((40 + side*x, y) for x, y in points))
        shape(INK, [(6, 23), (19, 8), (34, 7), (24, 14), (21, 28), (17, 17), (12, 27)])
        shape(EDGE, [(9, 23), (20, 10), (28, 9), (22, 13), (21, 20), (18, 14), (11, 25)])
    polygon(c, INK, (23, 21), (40, 0), (57, 21), (40, 46))
    polygon(c, SUN, (26, 21), (40, 4), (54, 21), (40, 41))
    polygon(c, INK, (29, 21), (40, 8), (51, 21), (40, 37))
    polygon(c, (72, 166, 177), (32, 21), (40, 11), (48, 21), (40, 33))
    polygon(c, SALT, (32, 21), (40, 11), (40, 23))


def root(c, height, tip):
    """The cut is at a ring in the root. The lower part can fall."""
    end = 1 if tip else 12
    widths = [(0, 12), (height*.28, 13), (height*.62, 11), (height*.78, 10), (height, end)]
    for pad, color, dx in ((0, INK, 0), (2, (191, 61, 25), 0), (4, (249, 110, 28), -1)):
        sides = [(15 + dx + s*max(0.5, w-pad), y) for s in (1, -1)
                 for y, w in (widths if s == 1 else reversed(widths))]
        polygon(c, color, *sides)
    for n, y in enumerate(range(6, height-10, 14)):
        x = 15 - (9 if n % 2 else -9) * (1-y/height if tip else 1)
        polygon(c, (149, 44, 31), (x, y), (15, y+2), (x, y+3))
        polygon(c, (255, 193, 70), (x, y+3), (15, y+3), (x, y+5))
        if n % 3 == 0:
            polygon(c, SUN, (x, y), (1, y+8), (x, y+2))
        if n % 3 == 1:
            polygon(c, SALT, (22, y), (24, y-4), (27, y), (24, y+2))
    if tip:
        board(c, 5, 0, 20, 3, SUN)


PIECES = {
    "boss_door_frame": Piece((0, 0, 80, 140), boss_door_frame, px=2),
    "salt_carrot_root": Piece((0, 0, 30, 262), lambda c, k: root(c, 262, False), px=2),
    "salt_carrot_tip": Piece((0, 0, 30, 90), lambda c, k: root(c, 90, True), px=2),
}
TARGETS = targets(PIECES, PAL)
