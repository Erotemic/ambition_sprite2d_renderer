"""The laboratory of Dr. Tad Small, in the crags past the Bamboo Pass: its front,
the laboratory and the hangar of his robot (the rooms are the `tad_lab` generator).

Tad is 99 cm tall and builds in his own image. His front has two horns, goggles
and a moustache; everything he uses has a step in front of it; everything he
makes is too large. The colours are the robot's (`scripts/svg_art/tad_large_art.py`):
black steel, bare steel, hazard yellow, the red of the engine-heart. The walls
are quieter than what stands in front of them.

What moves is a piece with frames. Nobody is painted here.
"""
from __future__ import annotations

from ._business_kit import *  # noqa: F403
from ._business_kit import GLYPHS, _steps
from ._district_props import DoorLeaf, split_door, targets

BLACK, BLACK_HI, BLACK_LO = (38, 41, 49), (66, 72, 86), (23, 24, 29)
IRON, IRON_HI, IRON_LO, IRON_DK = (142, 148, 158), (207, 212, 218), (92, 97, 107), (65, 69, 77)
HAZARD, HAZARD_LO = (226, 182, 48), (164, 122, 34)
HEART, HEART_HI, HEART_LO, HEART_HOT = (216, 56, 26), (255, 138, 61), (143, 31, 14), (255, 217, 138)
TEAL, TEAL_HI = (79, 143, 138), (159, 216, 207)
WALL, WALL_HI, WALL_LO = (84, 94, 108), (104, 116, 130), (62, 70, 84)
CHALK, BLUEPRINT, BLUEPRINT_LINE = (226, 232, 226), (44, 78, 128), (186, 212, 240)
ROCK, ROCK_HI, ROCK_LO = (92, 84, 88), (128, 118, 116), (60, 54, 62)

GLYPHS.update({
    "0": [[(1, 0), (3, 0), (4, 1.1), (4, 4.9), (3, 6), (1, 6), (0, 4.9), (0, 1.1), (1, 0)]],
    "1": [[(.6, 1.4), (2, 0), (2, 6)], [(.6, 6), (3.4, 6)]],
    "9": [[(4, 2.6), (3, 3.4), (1, 3.4), (0, 2.4), (0, 1.1), (1, 0), (3, 0), (4, 1.1), (4, 4.6), (3, 6), (.8, 6)]],
    "!": [[(2, 0), (2, 4)], [(2, 5.8), (2, 6)]],
    ".": [[(2, 5.8), (2, 6)]],
})


def hazard(b, x0, y0, x1, y1, step=16):
    """A band of yellow and black."""
    m = b.c.mask(box(x0, y0, x1, y1))
    b.c.put(m, HAZARD)
    h = y1 - y0
    b.c.put(m * b.c.mask(lambda p: [p.poly([(x, y1), (x + step * .5, y1), (x + step * .5 + h, y0), (x + h, y0)]) for x in _steps(x0 - h - step, x1 + step, step)]), BLACK)


def rivets(b, pts, r=2.2, col=IRON_HI):
    b.ovals([(x, y, r + 1, r + 1) for x, y in pts], INKY); b.ovals([(x, y, r, r) for x, y in pts], col)


def plate(b, x0, y0, x1, y1, col=BLACK, edge=3.5):
    b.block(x0, y0, x1, y1, col, edge)


def horn(b, base, tip, bend, width, col=BLACK, lit=BLACK_HI):
    """The horn of hair, which he puts on what he is proud of."""
    (bx, by), (tx, ty) = base, tip
    n = 14
    mid = ((bx + tx) / 2 + bend, (by + ty) / 2)
    q = lambda u: ((1 - u) ** 2 * bx + 2 * u * (1 - u) * mid[0] + u * u * tx, (1 - u) ** 2 * by + 2 * u * (1 - u) * mid[1] + u * u * ty)
    side = lambda s, o: [(q(u)[0] + s * (width / 2 * (1 - u) ** .8 + o), q(u)[1] - (o if u > .98 else 0)) for u in (i / n for i in range(n + 1))]
    b.poly(side(-1, 2.6) + side(1, 2.6)[::-1], INKY); b.poly(side(-1, 0) + side(1, 0)[::-1], col)
    b.line([(q(u)[0] - width * .16 * (1 - u), q(u)[1]) for u in (i / n for i in range(1, n - 1))], max(2, width * .09), lit)


def moustache(b, cx, y, w, h, col=BLACK, lit=BLACK_HI, over=0.0):
    """His moustache: two plates that curl up at their ends."""
    for s in (-1, 1):
        half = lambda o: [(cx - s * o, y - o), (cx + s * w * .22, y - o), (cx + s * w * .38, y - h * .10 - o), (cx + s * (w * .50 + o), y - h * .62 - o),
                          (cx + s * (w * .49 + o), y + h * .02), (cx + s * w * .40, y + h * .34 + o), (cx + s * w * .22, y + h * .46 + o), (cx - s * o, y + h * .36 + o)]
        b.poly(half(over + 3), INKY)
    for s in (-1, 1):
        b.poly([(cx, y), (cx + s * w * .22, y), (cx + s * w * .38, y - h * .10), (cx + s * w * .50, y - h * .62), (cx + s * w * .49, y + h * .02), (cx + s * w * .40, y + h * .34), (cx + s * w * .22, y + h * .46), (cx, y + h * .36)], col)
        b.line([(cx + s * w * .04, y + h * .10), (cx + s * w * .22, y + h * .11), (cx + s * w * .38, y + h * .02), (cx + s * w * .46, y - h * .28)], max(2.4, h * .09), lit)


def step_stool(b, x, foot, w=46, h=24):
    """There is one in front of everything."""
    b.block(x, foot - h, x + w, foot - h + 7, HEART, 2); b.rects([(x + 4, foot - h + 8, x + 10, foot), (x + w - 10, foot - h + 8, x + w - 4, foot)], INKY)
    b.block(x - 14, foot - h * .5, x + 8, foot - h * .5 + 6, HEART, 2); b.rect(x - 11, foot - h * .5 + 7, x - 6, foot, INKY)


# ---------------------------------------------------------------------------
# The front, in the coordinates of `tad_crag`. The floor is at 832.
# ---------------------------------------------------------------------------
G = 832
FRONT, FRONT_TOP = (760, 1440), 420
#: The places where a person can stand on it (the generator puts a ledge on each).
AWNING, GOGGLE_LINE = (930, 1270, 612), (860, 1340, 500)
DOOR = (1064, 1136, 716)


def front(b):
    """The front is his face: a dome of steel plates in the rock, with two horns
    that attract lightning, goggles for windows, and a moustache over the door."""
    x0, x1 = FRONT
    cx = (x0 + x1) / 2
    # The horns, behind the dome.
    horn(b, (874, 480), (806, 216), -56, 92); horn(b, (1326, 480), (1394, 216), 56, 92)
    for x, y in ((806, 214), (1394, 214)):
        b.oval(x, y, 11, 11, INKY); b.oval(x, y, 8, 8, HAZARD)
    dome = lambda o: [(x0 - o, G)] + [(cx + (340 + o) * math.cos(math.pi * (1 - i / 40)), 560 - (190 + o) * math.sin(math.pi * i / 40)) for i in range(41)] + [(x1 + o, G)]
    b.poly(dome(4), INKY); b.poly(dome(0), IRON)
    m = b.c.mask(lambda p: p.poly(dome(-3)))
    b.c.put(m * b.c.mask(box(x0, 300, x0 + 118, G)), IRON_LO); b.c.put(m * b.c.mask(box(x1 - 150, 300, x1 - 96, G)), mix(IRON, IRON_HI, .5))
    b.c.put(m * b.c.mask(lambda p: [p.line([(x, 340), (x, G)], 2.4) for x in (878, 990, 1210, 1322)] + [p.line([(x0, y), (x1, y)], 2.4) for y in (560, 668)]), IRON_DK)
    b.c.put(m * b.c.mask(lambda p: [p.ellipse(x + d, y, 2.6, 2.6) for x in (878, 990, 1210, 1322) for d in (-9, 9) for y in (590, 640, 700, 760, 810)]), IRON_DK)
    # The goggles: a strap, and two windows that are lit.
    for y0, y1, col in ((484, 520, INKY), (487, 517, BLACK)):
        b.c.put(b.c.mask(lambda p: p.poly(dome(4))) * b.c.mask(box(x0 - 10, y0, x1 + 10, y1)), col)
    for gx in (1000, 1200):
        b.oval(gx, 502, 84, 84, INKY); b.oval(gx, 502, 80, 80, IRON_LO); b.oval(gx - 3, 499, 74, 74, IRON_HI); b.oval(gx, 502, 66, 66, INKY)
        b.oval(gx, 502, 61, 61, TEAL)
        g = b.c.mask(lambda p: p.ellipse(gx, 502, 61, 61))
        b.c.put(g * b.c.mask(lambda p: p.poly([(gx - 70, 540), (gx - 44, 566), (gx + 40, 440), (gx + 6, 430)])), TEAL_HI)
        rivets(b, [(gx + 73 * math.cos(a), 502 + 73 * math.sin(a)) for a in (math.tau * i / 8 + .2 for i in range(8))], 2.6, IRON_DK)
    b.block(1074, 478, 1126, 500, IRON_LO, 3)
    # The door, in a frame of black steel. It has two handles: one is for him.
    d0, d1, top = DOOR
    plate(b, d0 - 26, top - 24, d1 + 26, G, BLACK, 5); hazard(b, d0 - 18, top - 16, d1 + 18, top - 4)
    b.rect(d0 - 2, top - 2, d1 + 2, G, INKY); b.rect(d0, top, d1, G, HEART); b.rect(d1 - 8, top, d1, G, HEART_LO); b.rect(d0, top, d1, top + 4, HEART_HI)
    b.rects([(d0 + 8, top + 12, d1 - 14, top + 46), (d0 + 8, top + 54, d1 - 14, G - 10)], HEART_LO); b.rects([(d0 + 11, top + 15, d1 - 17, top + 44), (d0 + 11, top + 57, d1 - 17, G - 12)], HEART)
    b.ovals([(d1 - 11, top + 52, 5, 5), (d1 - 11, G - 22, 5, 5)], INKY); b.ovals([(d1 - 11, top + 52, 3.4, 3.4), (d1 - 11, G - 22, 3.4, 3.4)], HAZARD)
    # The moustache is an awning, and it is wide enough to stand on.
    moustache(b, cx, 622, 420, 78, BLACK, BLACK_HI)
    b.rect(AWNING[0], AWNING[2], AWNING[1], AWNING[2] + 12, INKY); b.rect(AWNING[0] + 2, AWNING[2] + 2, AWNING[1] - 2, AWNING[2] + 9, BLACK_HI)
    # The plate with his name, which is larger than the door.
    b.block(1160, 704, 1372, 760, BLACK, 4); b.text("DR TAD SMALL", 1266, 713, 18, HAZARD); b.text("GENIUS", 1266, 739, 13, CHALK)
    # The slot for deliveries is at the height of his chest.
    b.block(960, 782, 1024, 800, IRON_DK, 2); b.rect(968, 788, 1016, 793, INKY)


def boulder(b, pts, lit, dark):
    """A block of rock: three flat tones in one contour. `lit` and `dark` are the
    indexes of the corners of each face, and `None` is the middle."""
    cx, cy = sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts)
    b.poly([(x + (3.4 if x > cx else -3.4), y + (3.4 if y > cy else -3.4)) for x, y in pts], INKY)
    b.poly(pts, ROCK)
    for face, col in ((lit, ROCK_HI), (dark, ROCK_LO)):
        b.poly([(cx, cy) if i is None else pts[i] for i in face], col)


def front_rocks(b):
    """The crag that the front is built in: it leans on both sides of the dome."""
    boulder(b, [(664, 640), (700, 500), (756, 420), (816, 404), (850, 470), (806, 600), (790, G), (690, G)], (0, 1, 2, None), (4, 5, 6, None))
    boulder(b, [(1536, 610), (1508, 480), (1448, 410), (1384, 396), (1352, 470), (1396, 600), (1410, G), (1510, G)], (2, 3, 4, None), (7, 0, 1, None))
    boulder(b, [(640, 740), (676, 664), (742, 650), (796, 716), (812, G), (632, G)], (0, 1, 2, None), (3, 4, None))
    boulder(b, [(1398, 730), (1446, 656), (1520, 668), (1562, 748), (1572, G), (1392, G)], (0, 1, 2, None), (3, 4, None))
    boulder(b, [(704, 790), (740, 752), (800, 764), (834, G), (690, G)], (0, 1, 2, None), (2, 3, None))
    b.lines([[(748, 470), (760, 540), (738, 600)], [(1444, 470), (1432, 540), (1462, 600)], [(1476, 700), (1490, 770)]], 3, ROCK_LO)


def no_pirates(b):
    """A sign: NO PIRATES. NO NINJAS."""
    b.block(56, 96, 68, 176, WOOD, 2.4)
    b.block(0, 0, 124, 98, HAZARD, 3); b.rect(5, 5, 118, 92, INKY); b.rect(8, 8, 115, 89, HAZARD)
    b.text("NO", 62, 13, 20, INKY); b.text("PIRATES", 62, 42, 15, INKY); b.text("NINJAS", 62, 66, 15, INKY)


def keep_out(b):
    """The next sign, for those who read the first one."""
    b.block(64, 80, 76, 150, WOOD, 2.4)
    b.poly([(0, 14), (134, 2), (140, 76), (6, 86)], INKY); b.poly([(3, 17), (131, 5), (137, 73), (9, 83)], CHALK)
    b.text("THE OTHER", 70, 16, 14, HEART); b.text("KIND ALSO", 70, 36, 14, HEART); b.line([(20, 66), (120, 58)], 4, HEART)


def lightning(b, t):
    """Now and then a spark goes up the horn."""
    u = t * 3 % 1.0
    if t * 3 >= 2:
        return
    y = 250 - 230 * u
    rng = b.c.rand("bolt", int(t * 12))
    pts = [(30 + rng.uniform(-14, 14), y + 11 * i) for i in range(5)]
    b.line(pts, 7, (120, 214, 255), .55); b.line(pts, 3, (240, 252, 255))


# ---------------------------------------------------------------------------
# Walls
# ---------------------------------------------------------------------------
BAY_W, BAY_H = 256, 368


def lab_wall(b, windows=False):
    w, h = BAY_W, BAY_H
    b.rect(0, 0, w, h, WALL)
    b.rects([(6, 6, w / 2 - 3, h - 44), (w / 2 + 3, 6, w - 6, h - 44)], mix(WALL, WALL_HI, .34)); b.rects([(6, 6, w / 2 - 3, 9), (w / 2 + 3, 6, w - 6, 9)], WALL_HI)
    b.rects([(0, 0, 3, h), (w / 2 - 3, 0, w / 2 + 3, h), (w - 3, 0, w, h), (0, h - 44, w, h - 38)], WALL_LO)
    b.ovals([(x, y, 2.2, 2.2) for x in (16, w / 2 - 13, w / 2 + 13, w - 16) for y in (18, 116, 214, h - 58)], WALL_LO)
    # A pipe goes along the foot, with a red band at each joint.
    b.rect(0, h - 32, w, h - 12, WALL_LO); b.rect(0, h - 30, w, h - 14, IRON_DK); b.rect(0, h - 28, w, h - 24, IRON_LO)
    b.rects([(x, h - 34, x + 12, h - 10) for x in (58, 186)], WALL_LO); b.rects([(x + 2, h - 32, x + 10, h - 12) for x in (58, 186)], HEART_LO)
    if windows:
        for gx in (74, 182):
            b.oval(gx, 150, 55, 55, INKY); b.oval(gx, 150, 51, 51, IRON_DK); b.oval(gx - 2, 148, 46, 46, IRON_LO); b.oval(gx, 150, 41, 41, INKY)
            m = b.c.mask(lambda p: p.ellipse(gx, 150, 38, 38))
            b.c.cut(m)
            b.c.put(m * b.c.mask(lambda p: p.poly([(gx - 40, 176), (gx - 26, 190), (gx + 24, 108), (gx + 6, 102)])), (210, 240, 240), .2)
            b.c.put(b.c.mask(lambda p: p.line([(gx, 112), (gx, 188)], 4)) * b.c.mask(lambda p: p.ellipse(gx, 150, 40, 40)), INKY)
        b.rect(118, 142, 138, 158, INKY); b.rect(118, 145, 138, 155, IRON_DK)


HANGAR_BAY = (256, 496)


def hangar_wall(b, low=True):
    """The hangar is lighter than the laboratory: the robot in it is black."""
    w, h = HANGAR_BAY
    base, lit, dark = (126, 134, 142), (146, 154, 160), (98, 106, 116)
    b.rect(0, 0, w, h, base)
    b.rects([(x, 0, x + 32, h) for x in _steps(0, w, 64)], mix(base, lit, .55)); b.rects([(x + 32, 0, x + 35, h) for x in _steps(0, w, 64)], dark)
    # A frame of girders.
    for x in (0, w - 12):
        b.rect(x, 0, x + 12, h, dark)
    b.rect(0, 0, w, 16, dark); b.rect(0, 13, w, 16, mix(dark, INKY, .4)); b.ovals([(x, 7, 2.2, 2.2) for x in range(16, w, 32)], mix(dark, INKY, .4))
    if low:
        b.rect(0, h - 58, w, h - 40, dark); hazard(b, 0, h - 55, w, h - 43, 32)
        b.rect(0, h - 14, w, h, mix(dark, INKY, .3))


# ---------------------------------------------------------------------------
# The laboratory: things on the floor (each has its own frame, floor at its foot)
# ---------------------------------------------------------------------------

def coil(b, t):
    """A coil that he has for the look of it: the arc goes round the ball."""
    def body(q):
        q.block(14, 300, 126, 340, BLACK, 4); hazard(q, 22, 312, 118, 324, 16); q.block(30, 284, 110, 302, IRON_LO, 3)
        q.rect(45, 92, 95, 286, INKY); q.rect(48, 92, 92, 284, HEART_LO)
        q.rects([(48, y, 92, y + 5) for y in _steps(96, 284, 9)], (206, 112, 62)); q.rects([(52, y, 62, y + 5) for y in _steps(96, 284, 9)], (250, 172, 110))
        q.rect(62, 62, 78, 94, INKY); q.rect(65, 62, 75, 94, IRON)
        q.oval(70, 48, 58, 25, INKY); q.oval(70, 48, 54, 21, IRON); q.oval(70, 54, 50, 14, IRON_LO); q.oval(58, 39, 26, 6, IRON_HI)
    b.c.still("coil", lambda c: body(Pen(c)))
    rng = b.c.rand("arc", int(t * 12))
    for n in range(2):
        a = rng.uniform(0, math.tau)
        x, y = 70 + 54 * math.cos(a), 48 + 21 * math.sin(a)
        dx, dy = 44 * math.cos(a), -20 + 26 * math.sin(a)
        pts = [(x + dx * i / 4 + (rng.uniform(-7, 7) if i else 0), y + dy * i / 4 + (rng.uniform(-7, 7) if i else 0)) for i in range(5)]
        b.line(pts, 6.4, (110, 206, 255), .5); b.line(pts, 2.4, (238, 252, 255))


def blueprint(b):
    """The plan of the robot. The arrow says HIM and points to the head."""
    b.block(0, 0, 300, 214, IRON_LO, 4); b.rect(10, 10, 288, 202, INKY); b.rect(12, 12, 286, 200, BLUEPRINT)
    b.lines([[(12, y), (286, y)] for y in range(36, 200, 24)] + [[(x, 12), (x, 200)] for x in range(36, 286, 24)], .8, mix(BLUEPRINT, BLUEPRINT_LINE, .22))
    L = BLUEPRINT_LINE
    x = 118
    b.lines([[(x - 17, 46), (x - 26, 22), (x - 10, 38)], [(x + 17, 46), (x + 26, 22), (x + 10, 38)], [(x - 18, 46), (x - 14, 66), (x, 72), (x + 14, 66), (x + 18, 46), (x, 36), (x - 18, 46)],
             [(x - 14, 60), (x - 4, 56), (x, 58), (x + 4, 56), (x + 14, 60)], [(x - 44, 96), (x - 40, 82), (x - 16, 76), (x + 16, 76), (x + 40, 82), (x + 44, 96)],
             [(x - 30, 84), (x - 26, 122), (x + 26, 122), (x + 30, 84)], [(x - 14, 126), (x + 14, 126)], [(x - 22, 132), (x + 22, 132), (x + 18, 146), (x - 18, 146), (x - 22, 132)],
             [(x - 44, 96), (x - 50, 124), (x - 42, 146)], [(x + 44, 96), (x + 52, 122), (x + 50, 144)], [(x - 14, 146), (x - 14, 170), (x - 28, 190), (x, 190), (x - 6, 170)], [(x + 14, 146), (x + 14, 170), (x + 2, 190), (x + 30, 190), (x + 20, 170)],
             [(x + 50, 144), (x + 42, 156)], [(x + 50, 144), (x + 51, 158)], [(x + 50, 144), (x + 60, 156)]], 2.6, L)
    b.oval(x - 43, 154, 9, 9, L); b.oval(x, 102, 15, 15, L); b.oval(x, 102, 12, 12, BLUEPRINT); b.oval(x, 102, 6, 6, HEART_HI)
    b.line([(206, 48), (148, 50)], 2.6, HEART_HI); b.line([(158, 43), (147, 50), (158, 57)], 2.6, HEART_HI); b.text("ME", 226, 40, 16, HEART_HI)
    b.line([(206, 102), (142, 102)], 2, L); b.text("HEART", 240, 95, 13, L); b.line([(210, 146), (182, 150)], 2, L); b.text("CLAW", 238, 138, 13, L)
    # The first size of it is crossed out.
    b.text("BIG", 238, 163, 11, L); b.line([(216, 169), (260, 168)], 2.6, HEART_HI); b.text("BIGGER", 238, 181, 11, HEART_HI)


def bench(b):
    """The bench, with what a genius needs."""
    b.rects([(16, 62, 30, 120), (226, 62, 240, 120), (24, 96, 232, 104)], INKY); b.rects([(19, 62, 27, 118), (229, 62, 237, 118), (27, 98, 229, 102)], IRON_LO)
    b.block(4, 50, 252, 64, WOOD_LIGHT, 3)
    # A vice with a moustache in it, half filed.
    b.block(30, 28, 44, 50, IRON_LO, 2); b.block(82, 28, 96, 50, IRON_LO, 2); b.line([(14, 40), (30, 40)], 5, INKY); b.line([(14, 40), (30, 40)], 2.4, IRON_HI)
    moustache(b, 63, 24, 74, 20)
    b.block(120, 34, 150, 50, HEART, 2); b.rect(126, 38, 144, 43, HEART_LO); b.line([(128, 34), (132, 27), (138, 27), (142, 34)], 3, INKY)
    b.line([(164, 48), (194, 38)], 6.4, INKY); b.line([(164, 48), (194, 38)], 3.4, IRON_HI); b.oval(197, 37, 7.4, 7.4, INKY); b.oval(197, 37, 4.6, 4.6, IRON)
    b.ovals([(210, 44, 6, 6), (224, 44, 6, 6), (217, 34, 6, 6)], INKY); b.ovals([(210, 44, 4, 4), (224, 44, 4, 4), (217, 34, 4, 4)], HAZARD)
    step_stool(b, 104, 120, 48, 26)


def heart_tank(b, t):
    """The first engine-heart, in a tank. It beats."""
    def case(q):
        q.block(10, 190, 170, 236, BLACK, 4); hazard(q, 18, 202, 162, 214, 18); q.block(20, 6, 160, 26, BLACK, 4)
        q.rect(24, 26, 156, 190, INKY); q.rect(27, 26, 153, 190, (52, 74, 88)); q.rect(27, 40, 153, 190, (70, 104, 112))
        q.line([(90, 26), (90, 70)], 7, INKY); q.line([(90, 26), (90, 70)], 3.6, IRON)
    b.c.still("case", lambda c: case(Pen(c)))
    beat = max(0.0, math.sin(math.tau * t)) ** 3 * .10 + max(0.0, math.sin(math.tau * (t - .18))) ** 3 * .06
    cx, cy, r = 90, 116, 44 * (1 + beat)
    b.oval(cx, cy, r * 1.36, r * 1.26, HEART_HI, .16 + 1.2 * beat); b.oval(cx, cy, r + 3, r * .92 + 3, INKY); b.oval(cx, cy, r, r * .92, HEART)
    b.oval(cx + 4, cy - 4, r * .64, r * .54, HEART_HI); b.oval(cx + 6, cy - 7, r * .32, r * .26, HEART_HOT)
    for k in (-1, 0, 1):
        b.line([(cx - r - 4, cy + k * 22 - 4), (cx, cy + k * 22 + 5), (cx + r + 4, cy + k * 22 - 4)], 8.4, INKY); b.line([(cx - r - 4, cy + k * 22 - 4), (cx, cy + k * 22 + 5), (cx + r + 4, cy + k * 22 - 4)], 5, IRON)
    for j in range(5):
        u = (t + j * .37) % 1.0
        b.oval(42 + 24 * j + 3 * math.sin(math.tau * (u + j * .3)), 184 - 138 * u, 3.4 + j % 2, 3.4 + j % 2, (176, 222, 220), .8 * min(1, 4 * (1 - u)))
    b.poly([(36, 186), (36, 44), (48, 44), (48, 186)], (190, 226, 226), .34)


def spare_fist(b):
    """A spare fist. It is on its knuckles, and it is taller than he is."""
    b.block(0, 158, 168, 176, BLACK, 4); hazard(b, 8, 163, 160, 171, 18)
    b.poly([(26, 160), (20, 74), (34, 38), (136, 32), (150, 74), (146, 160)], INKY); b.poly([(30, 157), (24, 75), (37, 42), (133, 36), (146, 75), (142, 157)], IRON); b.poly([(30, 157), (24, 75), (37, 42), (54, 41), (48, 157)], IRON_LO)
    b.block(40, 4, 130, 40, BLACK, 4); hazard(b, 46, 20, 124, 32, 18)
    for k in range(4):
        x = 32 + 28 * k
        b.rect(x - 2, 104, x + 28, 160, INKY); b.rect(x + 1, 107, x + 25, 157, IRON); b.rect(x + 18, 107, x + 25, 157, IRON_LO); b.rect(x + 4, 110, x + 15, 115, IRON_HI)
    b.oval(148, 92, 17, 32, INKY); b.oval(148, 92, 13.6, 28, IRON_LO); b.line([(146, 76), (152, 92)], 4, IRON_HI)


def spare_horns(b):
    """The rack of spare horns, and of spare moustaches in three sizes."""
    b.block(0, 10, 200, 22, WOOD, 3); b.block(0, 88, 200, 100, WOOD, 3); b.rects([(8, 0, 18, 150), (182, 0, 192, 150)], INKY); b.rects([(10, 0, 16, 150), (184, 0, 190, 150)], WOOD_LIGHT)
    for x, w, d in ((42, 28, -8), (84, 32, 8), (130, 24, -7), (166, 20, 6)):
        horn(b, (x, 86), (x + d * 1.6, 34 + (32 - w)), d, w)
    moustache(b, 52, 120, 72, 20); moustache(b, 118, 122, 48, 14); moustache(b, 164, 122, 30, 10)


def height_chart(b):
    """His height. The first mark was corrected, by him."""
    b.block(0, 0, 60, 196, PAPER, 2.4)
    for i in range(11):
        y = 186 - 16 * i
        b.rect(6, y, 30 if i % 5 == 0 else 20, y + 2.4, INKY)
    b.line([(4, 94), (56, 94)], 2.4, STEEL); b.text("99", 44, 98, 10, STEEL); b.line([(34, 104), (54, 101)], 2, HEART)
    b.line([(4, 26), (56, 26)], 4, HEART); b.text("190", 40, 31, 12, HEART)


def boot_rack(b):
    """His boots, from the everyday ones to the ones for guests."""
    b.block(0, 88, 210, 96, WOOD, 2)
    x = 10
    for sole in (14, 24, 38, 56):
        top = 88 - sole - 24
        b.poly([(x - 2, 90), (x - 2, top), (x + 20, top), (x + 23, top + 12), (x + 38, top + 18), (x + 40, 90)], INKY); b.poly([(x, 88), (x, top + 2), (x + 18, top + 2), (x + 21, top + 14), (x + 35, top + 20), (x + 37, 88)], HEART)
        b.rect(x, 88 - sole, x + 37, 88, HEART_LO); b.rects([(x, y, x + 37, y + 2) for y in _steps(88 - sole + 7, 86, 9)], (190, 90, 84)); b.rect(x, top + 2, x + 18, top + 6, (240, 110, 96))
        x += 50


def console(b, t):
    """The desk of the robot. It has forty lamps, and one button."""
    def desk(q):
        q.poly([(0, 120), (0, 52), (26, 30), (214, 30), (214, 120)], INKY); q.poly([(4, 117), (4, 54), (28, 33), (211, 33), (211, 117)], BLACK); q.poly([(4, 54), (28, 33), (211, 33), (211, 56), (4, 60)], BLACK_HI)
        hazard(q, 4, 96, 211, 108, 20)
        q.block(40, 0, 156, 32, IRON_LO, 3); q.rect(46, 5, 149, 26, (26, 48, 50))
        q.oval(184, 40, 22, 11, INKY); q.oval(184, 39, 19, 9, HAZARD); q.oval(184, 35, 14, 9, INKY); q.oval(184, 33, 11.6, 7.6, HEART); q.oval(181, 30, 4, 2.4, HEART_HI)
        q.rects([(16 + 12 * i, 64 + 9 * j, 23 + 12 * i, 69 + 9 * j) for i in range(15) for j in range(3)], BLACK_LO)
        step_stool(q, 120, 120, 48, 24)
    b.c.still("desk", lambda c: desk(Pen(c)))
    f = int(t * 12)
    rng = b.c.rand("lamps", f // 2)
    on = [(16 + 12 * i, 64 + 9 * j, 23 + 12 * i, 69 + 9 * j) for i in range(15) for j in range(3) if rng.random() < .4 and not (108 < 16 + 12 * i < 176 and j == 2)]
    for k, col in enumerate((HAZARD, HEART_HI, TEAL_HI)):
        b.rects(on[k::3], col)
    # The trace of the heart: it goes once over the screen in a loop.
    pts = [(48 + 2 * i, 16 - (9 if i % 24 == 11 else -5 if i % 24 == 13 else 0)) for i in range(50)]
    head = int(t * 50)
    b.line(pts[max(0, head - 26):head + 2], 2.4, TEAL_HI)


def drums(b):
    """Fuel. The label is honest."""
    for x, y in ((0, 96), (74, 96), (37, 0)):
        b.block(x, y + 4, x + 68, y + 92, HEART if y else BLACK, 5); b.rects([(x, y + 28, x + 68, y + 32), (x, y + 62, x + 68, y + 66)], HEART_LO if y else BLACK_LO)
        hazard(b, x + 6, y + 38, x + 60, y + 56, 16)


# ---------------------------------------------------------------------------
# The hangar
# ---------------------------------------------------------------------------

def cradle(b):
    """The frame that the robot stands in: two masts, an arm to each shoulder, and a
    platform with a step for him."""
    w, h = 460, 420
    for x in (16, w - 52):
        b.rect(x - 3, 20, x + 39, h - 26, INKY); b.rect(x, 22, x + 36, h - 26, IRON_LO); b.rect(x, 22, x + 9, h - 26, IRON)
        b.lines([[(x + 4, y), (x + 32, y + 34)] for y in range(30, h - 70, 36)] + [[(x + 32, y), (x + 4, y + 34)] for y in range(30, h - 70, 36)], 3.4, IRON_DK)
        b.block(x - 8, 8, x + 44, 26, BLACK, 4)
    # The arms come from behind; the clamps are open.
    for s, x in ((1, 52), (-1, w - 52)):
        b.block(min(x, x + s * 70), 118, max(x, x + s * 70), 136, IRON_DK, 3); b.block(min(x + s * 60, x + s * 84), 104, max(x + s * 60, x + s * 84), 150, HAZARD, 3)
    b.rects([(52, 60, w - 52, 66)], IRON_DK)
    b.block(0, h - 26, w, h, BLACK, 5); hazard(b, 8, h - 18, w - 8, h - 7, 26)


def hoses(b):
    """Two hoses that hang from the roof, with their plugs."""
    for x0, x1, y, col in ((14, 60, 300, INKY), (74, 34, 240, INKY)):
        pts = [(x0 + (x1 - x0) * u + 22 * math.sin(math.pi * u * 1.4), y * u) for u in (i / 20 for i in range(21))]
        b.line(pts, 13, col); b.line(pts, 8.4, BLACK_HI if x0 < 50 else HEART_LO)
        b.block(pts[-1][0] - 9, y - 4, pts[-1][0] + 9, y + 22, IRON, 3); b.rects([(pts[-1][0] - 5, y + 22, pts[-1][0] - 1, y + 30), (pts[-1][0] + 1, y + 22, pts[-1][0] + 5, y + 30)], INKY)


def crane(b):
    """The hook of the crane, on its rail."""
    b.block(0, 0, 150, 16, IRON_DK, 3); b.block(44, 14, 106, 40, HAZARD, 3)
    b.lines([[(66, 40), (66, 150)], [(84, 40), (84, 150)]], 5, INKY); b.lines([[(66, 40), (66, 150)], [(84, 40), (84, 150)]], 2, IRON_HI)
    b.block(54, 146, 96, 172, BLACK, 3); b.line([(75, 172), (75, 188), (92, 196), (96, 212), (80, 226), (60, 218), (58, 206)], 14, INKY); b.line([(75, 172), (75, 188), (92, 196), (96, 212), (80, 226), (60, 218), (58, 206)], 8.6, IRON)


def hatch(b):
    """The doors in the roof that the robot leaves by."""
    b.block(0, 0, 420, 40, IRON_DK, 4); hazard(b, 6, 24, 414, 36, 30); b.rects([(207, 0, 213, 40)], INKY); b.block(20, 4, 190, 20, IRON_LO, 3); b.block(230, 4, 400, 20, IRON_LO, 3)


def hangar_sign(b):
    """TAD LARGE, over the place where it stands."""
    b.lines([[(40, 0), (40, 30)], [(320, 0), (320, 30)]], 5, INKY)
    b.block(0, 28, 360, 92, BLACK, 4); hazard(b, 8, 34, 352, 42, 24); b.text("TAD LARGE", 180, 50, 32, HAZARD, HAZARD_LO)


def beacon(b, t):
    """A lamp that turns."""
    b.block(4, 40, 44, 52, IRON_DK, 2); u = .5 + .5 * math.cos(math.tau * t)
    b.oval(24, 28, 17, 19, INKY); b.rect(7, 28, 41, 42, INKY); b.oval(24, 28, 14, 16, mix(HEART_LO, HEART, u)); b.rect(10, 28, 38, 40, mix(HEART_LO, HEART, u))
    x = 24 + 9 * math.sin(math.tau * t)
    b.oval(x, 28, 6, 9, mix(HEART, HEART_HOT, u))


def chute(b):
    """The scrap chute: a wide pipe out of the wall, with its flap up."""
    b.oval(44, 58, 47, 50, INKY); b.rect(-3, 58, 91, 112, INKY); b.oval(44, 58, 44, 47, IRON_LO); b.rect(0, 58, 88, 112, IRON_LO)
    b.oval(41, 55, 40, 43, IRON); b.rect(1, 55, 81, 112, IRON); b.oval(44, 60, 34, 37, INKY); b.rect(10, 60, 78, 112, INKY)
    b.oval(44, 62, 31, 34, BLACK_LO); b.rect(13, 62, 75, 112, BLACK_LO)
    rivets(b, [(44 + 39 * math.cos(a), 57 + 42 * math.sin(a)) for a in (math.pi * (1 + i / 6) for i in range(7))] + [(5, 86), (83, 86)], 2.2, IRON_HI)
    b.poly([(8, 10), (80, 10), (92, 28), (-4, 28)], INKY); b.poly([(10, 12), (78, 12), (88, 26), (0, 26)], HAZARD)
    b.polys([[(x, 26), (x + 8, 26), (x + 4 + (x - 40) * -.12, 12), (x - 3 + (x - 40) * -.12, 12)] for x in (10, 28, 46, 64)], BLACK)


def walk(b):
    """A walk of the hangar and of the laboratory: a grating with a yellow edge."""
    b.rect(0, 0, 64, 18, INKY); b.rect(0, 1.6, 64, 7, IRON); b.rect(0, 1.6, 64, 3.2, IRON_HI); hazard(b, 0, 8.4, 64, 13.4, 16); b.rect(0, 14.4, 64, 16.6, BLACK)


def item(w, h, draw, px=4, over=4, **kw):
    """A single thing, with room round it for its contour. Its floor is at `h`."""
    return Piece((-over, -over, w + over, h), pen(draw), px=px, ink=kw.pop("ink", INK), **kw)


PIECES = {
    "tad_front": place((728, 196, 1472, G), front, px=2.5), "tad_front_rocks": place((632, 372, 1568, G), front_rocks, px=2.5),
    "tad_sign_no": item(126, 176, no_pirates), "tad_sign_other": item(142, 150, keep_out),
    "tad_horn_spark": thing(60, 300, lightning, px=2, ink=0, frames=12, frame_ms=90, body=(0, 0, 60, 300)),
    "tad_lab_wall": bay(BAY_W, BAY_H, lab_wall), "tad_lab_wall_goggles": bay(BAY_W, BAY_H, lambda b: lab_wall(b, True)),
    "tad_hangar_wall": bay(*HANGAR_BAY, hangar_wall), "tad_hangar_wall_high": bay(*HANGAR_BAY, lambda b: hangar_wall(b, False)),
    "tad_coil": item(140, 340, coil, px=2.5, ink=0, frames=12, frame_ms=80, body=(10, 20, 130, 340)), "tad_blueprint": item(300, 214, blueprint), "tad_bench": item(256, 120, bench),
    "tad_heart_tank": item(180, 236, heart_tank, px=2.5, ink=0, frames=20, frame_ms=70), "tad_spare_fist": item(170, 176, spare_fist), "tad_spare_horns": item(202, 150, spare_horns),
    "tad_height_chart": item(62, 198, height_chart), "tad_boot_rack": item(212, 98, boot_rack), "tad_console": item(216, 122, console, px=3, ink=0, frames=24, frame_ms=90),
    "tad_drums": item(144, 190, drums), "tad_cradle": item(460, 420, cradle, px=3), "tad_hoses": item(110, 336, hoses), "tad_crane": item(152, 236, crane), "tad_hatch": item(422, 42, hatch),
    "tad_hangar_sign": item(362, 94, hangar_sign), "tad_beacon": item(48, 54, beacon, ink=0, frames=12, frame_ms=80), "tad_chute": item(88, 112, chute), "tad_walk": thing(64, 18, walk, ink=0),
}
# The door of the front opens, so it is a piece that the room places.
split_door(PIECES, "tad_front", "tad_front_door", (DoorLeaf((DOOR[0], DOOR[2], DOOR[1], G)),))
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
