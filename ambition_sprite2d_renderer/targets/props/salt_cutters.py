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


def chalk_lunch(c, kit):
    """A chalk mark on the gallery wall shows where to put the root."""
    import math

    def stroke(ink, *points):
        for (x, y), (u, v) in zip(points, points[1:]):
            scale = 1.45 / math.hypot(u-x, v-y)
            a, b = (y-v)*scale, (u-x)*scale
            polygon(c, ink, (x+a, y+b), (u+a, v+b), (u-a, v-b), (x-a, y-b))

    orange = (255, 165, 72)
    stroke(orange, (6, 32), (23, 9), (32, 16), (6, 32))
    stroke(orange, (23, 19), (19, 15))
    stroke(SALT, (26, 11), (28, 3))
    stroke(SALT, (28, 14), (36, 5))
    stroke(SALT, (30, 14), (39, 13))
    stroke(SALT, (41, 22), (63, 21), (55, 14))
    stroke(SALT, (64, 21), (55, 28))
    stroke(SALT, (72, 31), (72, 21), (78, 16), (86, 18), (90, 24),
           (103, 23), (115, 31), (71, 32))
    stroke(SALT, (75, 19), (70, 7), (67, 5))
    stroke(SALT, (84, 18), (86, 7), (90, 4))


def salt_spring(c, kit):
    """Intergrown halite cubes with a broad top for a bounce."""
    edge = (65, 54, 99)
    white = (255, 253, 243)
    violet = (152, 127, 185)
    rose = (245, 195, 202)
    mint = (128, 223, 204)

    def cube(x, y, r, h, shade, face):
        left, right, end = x - r, x + r, y + h
        d = r * 0.32
        polygon(c, edge, (left, y+d), (x, y), (right, y+d),
                (right, end-d), (x, end), (left, end-d))
        polygon(c, face, (left+1, y+d), (x, y+1), (right-1, y+d),
                (right-1, end-d-1), (x, end-1), (left+1, end-d-1))
        polygon(c, shade, (x, y+2*d), (right-1, y+d), (right-1, end-d-1), (x, end-1))
        polygon(c, white, (left+1, y+d), (x, y+1), (right-1, y+d), (x, y+2*d))
        # Thin square terraces on the front face.
        if r >= 9:
            polygon(c, white, (left+2, y+d+2), (x-2, y+2*d+1),
                    (left+4, y+d+4), (left+2, end-d-2))
            polygon(c, SALT, (x+2, y+2*d+1), (x+4, y+2*d), (x+2, end-3))
            polygon(c, shade, (left+4, end-d-2), (x-2, end-5), (x-2, end-3))

    cube(14, 9, 13, 30, violet, rose)
    cube(50, 7, 13, 30, violet, rose)
    cube(32, 0, 19, 46, (96, 164, 189), (203, 250, 235))
    cube(12, 28, 12, 22, (103, 153, 187), mint)
    cube(50, 27, 14, 24, violet, (226, 209, 238))
    cube(31, 36, 10, 18, violet, rose)
    polygon(c, edge, (22, 25), (32, 16), (42, 25), (42, 31), (32, 23), (22, 31))
    polygon(c, white, (23, 25.5), (32, 17.5), (41, 25.5), (41, 29), (32, 21.5), (23, 29))


PIECES = {
    "salt_spring": Piece((0, 0, 64, 54), salt_spring, px=4),
    "salt_chalk_lunch": Piece((0, 0, 118, 36), chalk_lunch, px=2),
    "boss_door_frame": Piece((0, 0, 80, 140), boss_door_frame, px=2),
    "salt_carrot_root": Piece((0, 0, 30, 262), lambda c, k: root(c, 262, False), px=2),
    "salt_carrot_tip": Piece((0, 0, 30, 90), lambda c, k: root(c, 90, True), px=2),
}
TARGETS = targets(PIECES, PAL)
