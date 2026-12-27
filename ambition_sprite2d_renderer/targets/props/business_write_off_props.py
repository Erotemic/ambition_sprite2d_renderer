"""The Write-Off, the low quarter under Exchange Street, its pawn shop, and
the Paper Trail, the tunnel that comes to it under Records & Processing
(`docs/planning/game/business-dimension.md`; the rooms are `write_off.py` of
the Business generator, and the street pieces are in its coordinates).

What the city above has no more use for comes down here and is used again.
Its water drips, its linen moves and its lights are not steady, so those are
pieces with frames.
"""
from __future__ import annotations

from ._business_kit import *  # noqa: F403
from ._business_kit import _steps
from ._district_props import DoorLeaf, split_door, targets

SOOT, SOOT_D, SOOT_L = (92, 84, 112), (58, 52, 78), (138, 128, 158)
RUST, RUST_D, RUST_L = (176, 92, 62), (114, 58, 50), (224, 142, 92)
MOULD, MOULD_D = (98, 124, 104), (62, 84, 80)
NEON, NEON_D = (255, 206, 92), (128, 92, 62)
PINKN = (255, 118, 150)

#: The Write-Off: the ground, the pawn shop, the tenements.
G = 1024
PAWN, PAWN_ROOF = (560, 1080), 640
LEFT, LEFT_ROOF = (120, 480), 448
RIGHT, RIGHT_ROOF = (1700, 2260), 384


def _tenement(b, x0, x1, roof, col, tag, door_x):
    b.bricks(x0, roof, x1, G, col); b.rects([(x0, roof, x0 + 14, G), (x1 - 14, roof, x1, G)], scale(col, .72))
    rng = b.c.rand("tenement", tag)
    for y in _steps(roof + 48, G - 200, 112):
        for x in _steps(x0 + 44, x1 - 70, 92):
            k = rng.random()
            if k < .22:
                b.rect(x - 4, y - 4, x + 52, y + 66, INKY); b.rect(x, y, x + 48, y + 62, SOOT_D); b.polys([[(x - 6, y + 10 + 24 * j), (x + 54, y + 4 + 24 * j), (x + 54, y + 16 + 24 * j), (x - 6, y + 22 + 24 * j)] for j in range(3)], WOOD_LIGHT)
            else:
                b.glass(x, y, x + 48, y + 62, k < .62, (1, 1), INKY)
            b.block(x - 8, y + 66, x + 56, y + 74, STONE, 2)
    b.rect(door_x - 4, G - 104, door_x + 64, G, INKY); b.block(door_x, G - 100, door_x + 60, G, MOULD, 4); b.rects([(door_x + 10, G - 88, door_x + 50, G - 54), (door_x + 10, G - 44, door_x + 50, G - 10)], MOULD_D); b.oval(door_x + 50, G - 49, 3.4, 3.4, GOLD)
    b.block(x0 - 8, roof, x1 + 8, roof + 16, STONE, 4)


def tenement_west(b):
    _tenement(b, *LEFT, LEFT_ROOF, (134, 92, 104), "west", 380)
    b.block(180, 392, 260, 448, WOOD, 3); b.poly([(172, 394), (220, 366), (268, 394)], INKY); b.poly([(178, 392), (220, 369), (262, 392)], RUST); b.rects([(186, 448, 192, 452), (248, 448, 254, 452)], INKY)


def tenement_east(b):
    _tenement(b, *RIGHT, RIGHT_ROOF, (112, 104, 132), "east", 2040)
    b.rect(1790, 330, 1800, 384, INKY); b.lines([[(1770, 340), (1822, 340)], [(1778, 354), (1814, 354)]], 3.4, INKY)


def pawn_front(b):
    """The pawn shop: a shutter, a window of other people's things, a door."""
    x0, x1 = PAWN
    b.bricks(x0, PAWN_ROOF, x1, G, (106, 86, 96)); b.block(x0 - 8, PAWN_ROOF, x1 + 8, PAWN_ROOF + 16, STONE, 4)
    for x in (610, 800, 960):
        b.glass(x, 690, x + 64, 760, x != 800, (1, 1), INKY); b.block(x - 8, 764, x + 72, 772, STONE, 2)
    b.rect(x0 + 6, 850, x1 - 6, G, INKY); b.rect(x0 + 10, 854, x1 - 10, G, (38, 92, 96))
    b.block(x0 + 10, 800, x1 - 10, 850, (30, 74, 82), 4); b.text("PAWN", 820, 812, 28, NEON, NEON_D)
    # The window and its bars.
    b.rect(590, 876, 860, 982, INKY); b.rect(595, 881, 855, 977, (255, 214, 140)); b.rect(595, 960, 855, 977, WOOD_DARK)
    guitar = [(640, 958), (628, 946), (631, 932), (637, 926), (633, 916), (640, 908), (652, 908), (659, 916), (655, 926), (661, 932), (664, 946), (652, 958)]
    b.poly(guitar, INKY); b.poly([(646 + (x - 646) * .84, 934 + (y - 934) * .88) for x, y in guitar], RUST_L); b.rect(643, 884, 649, 912, INKY); b.oval(646, 936, 6, 6, INKY)
    b.block(680, 926, 730, 960, STEEL, 2); b.rect(685, 931, 715, 954, GLASS_DARK); b.ovals([(722, 936, 2.6, 2.6), (722, 946, 2.6, 2.6)], INKY); b.lines([[(700, 926), (690, 906)], [(708, 926), (720, 908)]], 2.4, INKY)
    b.oval(764, 930, 20, 22, INKY); b.oval(764, 930, 16, 18, CREAM); b.lines([[(764, 930), (764, 918)], [(764, 930), (772, 934)]], 2.4, INKY); b.poly([(748, 960), (780, 960), (774, 948), (754, 948)], INKY)
    b.poly([(806, 960), (802, 920), (812, 908), (832, 908), (842, 920), (838, 960)], INKY); b.poly([(809, 958), (805.6, 921), (813, 911), (831, 911), (838.4, 921), (835, 958)], STEEL_LIGHT); b.rect(808, 926, 836, 932, INKY); b.poly([(814, 908), (822, 886), (830, 908)], RED)
    b.rects([(x, 881, x + 3.4, 977) for x in range(618, 850, 26)], INKY)
    b.rect(916, 888, 996, G, INKY); b.block(921, 893, 991, G, RUST, 4); b.glass(934, 908, 978, 962, True, (0, 0), INKY); b.rects([(x, 908, x + 3, 962) for x in (946, 958, 970)], INKY); b.oval(982, 972, 3.6, 3.6, GOLD)
    b.poly([(1010, 1000), (1050, 1000), (1050, G), (1010, G)], INKY); b.block(1014, 972, 1046, G, STEEL_DARK, 3)


def three_balls(b, t):
    """The sign of the trade, in neon. The third one is not well."""
    on = [True, True, (int(t * 16) in (0, 1, 2, 3, 4, 5, 6, 9, 10, 11, 12, 14))]
    b.rect(0, 8, 74, 14, INKY); b.rect(66, 0, 74, 40, INKY)
    for (x, y), lit in zip(((14, 46), (54, 46), (34, 76)), on):
        b.line([(x, 12), (x, y - 14)], 3, INKY)
        if lit:
            b.c.light(b.c.mask(lambda p: p.ellipse(x, y, 20, 20), blur=6), NEON, .5)
        b.oval(x, y, 14, 14, INKY); b.oval(x, y, 11, 11, NEON if lit else NEON_D); b.oval(x - 3.6, y - 4, 3, 3.6, (255, 246, 214) if lit else (170, 130, 90))


def linen(b, t):
    """A line of washing over the street, in the draught."""
    w = 420
    sag = lambda x: 8 + 30 * (1 - (2 * x / w - 1) ** 2)
    b.line([(x, sag(x)) for x in range(0, w + 1, 14)], 2, INKY)
    for j, (x, q, h, col) in enumerate(((30, 44, 60, CREAM), (92, 40, 46, RED), (150, 58, 70, (122, 168, 196)), (226, 30, 52, GOLD), (274, 50, 62, CREAM), (344, 42, 50, MOULD))):
        s = lambda k: 7 * k * math.sin(math.tau * (t + j * .17 + k * .2))
        top, r = sag(x), x + q
        rows = [i / 5 for i in range(6)]
        L, R = [(x + s(k), top + h * k) for k in rows], [(r + s(k), sag(r) + h * k) for k in rows]
        b.poly([(L[0][0] - 1.6, L[0][1] - 1.6)] + [(a - 1.8, c) for a, c in L] + [(L[-1][0] - 1.8, L[-1][1] + 2), (R[-1][0] + 1.8, R[-1][1] + 2)] + [(a + 1.8, c) for a, c in reversed(R)], INKY); b.poly(L + R[::-1], col)
        b.poly([((a + c) / 2 + (c - a) * .26, y) for (a, y), (c, _) in zip(L, R)] + R[::-1], scale(col, .82)); b.rects([(x + 3, top - 5, x + 7, top + 5), (r - 7, sag(r) - 5, r - 3, sag(r) + 5)], WOOD_LIGHT)


def drip(b, t):
    """A pipe of the city above, and what comes out of it."""
    def pipe(q):
        q.rect(0, 10, 56, 32, INKY); q.rect(0, 13, 54, 29, RUST); q.rect(0, 14, 54, 18, RUST_L); q.block(46, 7, 58, 35, RUST_D, 2); q.block(0, 2, 9, 40, RUST_D, 2); q.rects([(3, y, 6, y + 3) for y in (7, 32)], RUST_L)
    b.c.still("pipe", lambda q: pipe(Pen(q)))
    for k in (0., .5):
        u = (t + k) % 1.
        if u < .22:
            r = 5 * u / .22; b.oval(52, 36 + r * .6, r + 1.4, r + 1.4, INKY); b.oval(52, 36 + r * .6, r, r, (134, 200, 190))
        elif u < .62:
            y = 40 + 146 * ((u - .22) / .40) ** 2; b.poly([(52, y - 13), (46, y), (52, y + 6.6), (58, y)], INKY); b.poly([(52, y - 9), (48, y), (52, y + 4.6), (56, y)], (134, 200, 190))
        else:
            v = (u - .62) / .38; b.lines([[(52 + s * (4 + 15 * v), 188 - 13 * math.sin(math.pi * v)), (52 + s * (7 + 17 * v), 184 - 13 * math.sin(math.pi * v))] for s in (-1, 1)], 3 * (1 - v) + .6, (134, 200, 190))


def shack(b):
    """A shop made from filing cabinets, a door and a billboard."""
    b.block(10, 50, 70, 176, STEEL, 3); b.rects([(16, y, 64, y + 32) for y in (58, 97, 136)], STEEL_LIGHT); b.rects([(34, y + 13, 46, y + 17) for y in (58, 97, 136)], INKY)
    b.block(150, 66, 210, 176, STEEL, 3); b.rects([(156, y, 204, y + 28) for y in (74, 108, 142)], STEEL_LIGHT); b.rects([(174, y + 11, 186, y + 15) for y in (74, 108, 142)], INKY)
    b.rect(70, 90, 150, 176, (46, 34, 54)); b.block(60, 118, 160, 130, WOOD_LIGHT, 2); b.block(74, 130, 146, 176, WOOD, 3)
    b.poly([(-2, 60), (4, 22), (212, 34), (222, 74)], INKY); b.poly([(2, 57), (7, 25), (209, 37), (217, 70)], (232, 132, 48)); b.poly([(60, 56), (64, 32), (150, 37), (158, 64)], CREAM); b.lines([[(74, 42), (138, 46)], [(74, 50), (120, 53)]], 3.4, INKY)
    b.line([(120, 90), (120, 100)], 2, INKY); b.poly([(110, 100), (130, 100), (126, 114), (114, 114)], INKY); b.poly([(113, 102), (127, 102), (124, 112), (116, 112)], LAMP)
    for x, col in ((78, RED), (96, GOLD), (134, MOULD)):
        b.block(x, 106, x + 12, 118, col, 1.6)


def rubbish(b):
    """Forms, a broken chair, a sack: written off."""
    b.poly([(20, 60), (30, 24), (56, 14), (82, 26), (92, 60)], INKY); b.poly([(24, 58), (33, 27), (56, 18), (79, 28), (88, 58)], SOOT); b.poly([(56, 18), (79, 28), (88, 58), (62, 58)], SOOT_D); b.poly([(48, 16), (56, 4), (64, 16)], INKY)
    b.polys([[(x, 60), (x + 4, 54 - h), (x + 26, 52 - h), (x + 28, 60)] for x, h in ((92, 0), (110, 8), (0, 2))], INKY); b.polys([[(x + 2, 58), (x + 6, 56 - h), (x + 24, 54 - h), (x + 26, 58)] for x, h in ((92, 0), (110, 8), (0, 2))], PAPER)
    b.lines([[(146, 60), (158, 20)], [(180, 60), (164, 34)], [(142, 36), (186, 30)]], 7, INKY); b.lines([[(146, 60), (158, 20)], [(180, 60), (164, 34)], [(142, 36), (186, 30)]], 3.6, WOOD_LIGHT)


# ---------------------------------------------------------------------------
# The Paper Trail
# ---------------------------------------------------------------------------

def tunnel_wall(b):
    """One bay, 320 wide: a ring of old brick, and the tubes along it."""
    w, h = 320, 416
    b.bricks(0, 0, w, h, SOOT_D, course=20, long=44); b.rects([(0, 0, 26, h)], SOOT); b.rects([(3, 0, 7, h)], SOOT_L); b.rect(22, 0, 26, h, INKY); b.rects([(0, y, 26, y + 2.4) for y in range(24, h, 34)], INKY)
    for y, col in ((70, RUST), (106, MOULD)):
        b.rect(0, y - 2.6, w, y + 22.6, INKY); b.rect(0, y, w, y + 20, scale(col, .62)); b.rect(0, y + 2, w, y + 6, scale(col, 1.25)); b.block(150, y - 5, 164, y + 25, GOLD_DARK, 2)
    b.block(92, 176, 126, 214, INKY, 1); b.poly([(97, 182), (121, 182), (117, 208), (101, 208)], LAMP)
    b.rect(0, h - 40, w, h, SOOT); b.rect(0, h - 44, w, h - 38, INKY); b.rect(0, h - 38, w, h - 34, SOOT_L)


def tubes(b, t):
    """The capsules in the tubes: each has a form in it, and is late."""
    w = 640
    for y, s, n in ((10, 1, 2), (46, -1, 3)):
        for j in range(n):
            x = (w * (j / n + s * t)) % w
            for x in (x, x - w, x + w):
                if -40 < x < w + 40:
                    b.block(x - 20, y - 7, x + 20, y + 7, GOLD, 2); b.rect(x - 11, y - 4, x + 11, y + 4, PAPER); b.rects([(x - 25, y - 8, x - 19, y + 8), (x + 19, y - 8, x + 25, y + 8)], RED)


def shreds(b, t):
    """What the shredder of Records & Processing makes. It falls all day."""
    w, h = 200, 352
    rng = b.c.rand("shreds")
    for j in range(46):
        x, u = rng.uniform(22, 178), (rng.random() + t * rng.choice((1, 1, 2))) % 1.
        y = -14 + (h + 28) * u; a = .9 * math.sin(math.tau * (t * 2 + j * .13)); x += 7 * math.sin(math.tau * (t + j * .29))
        d = (4.4 * math.sin(a), 11 * math.cos(a)); b.line([(x - d[0], y - d[1]), (x + d[0], y + d[1])], 5.4, INKY); b.line([(x - d[0], y - d[1]), (x + d[0], y + d[1])], 3, (PAPER, PAPER, CREAM, (246, 196, 190))[j % 4])


def shred_heap(b):
    w, h = 300, 104
    hill = lambda x: h - 88 * (1 - abs(x / 150 - 1) ** 1.7)
    xs = _steps(0, w, 10) + [w]
    b.poly([(x, hill(x) - 2.6 - (4 if (x // 10) % 2 else 0)) for x in xs] + [(w, h), (0, h)], INKY); b.poly([(x, hill(x) - (4 if (x // 10) % 2 else 0)) for x in xs] + [(w, h), (0, h)], PAPER_SHADE)
    rng = b.c.rand("heap")
    for tone in (PAPER, CREAM, (246, 196, 190), STONE):
        for _ in range(34):
            x = rng.uniform(16, w - 16); y = rng.uniform(hill(x) + 8, h - 4) if hill(x) + 8 < h - 4 else h - 6; a = rng.uniform(0, math.pi); b.line([(x, y), (x + 11 * math.cos(a), y - 7 * math.sin(a))], 3, tone)


def handcart(b):
    b.block(18, 14, 146, 46, WOOD, 3); b.rects([(24, 24, 140, 27), (24, 35, 140, 38)], WOOD_DARK); b.line([(146, 30), (182, 12)], 6, INKY); b.line([(146, 30), (182, 12)], 3, WOOD_LIGHT)
    b.ovals([(50, 56, 15, 15), (116, 56, 15, 15)], INKY); b.ovals([(50, 56, 11, 11), (116, 56, 11, 11)], WOOD_LIGHT); b.ovals([(50, 56, 4, 4), (116, 56, 4, 4)], INKY)
    b.rects([(26 + 20 * k, 2 + 3 * (k % 2), 44 + 20 * k, 14) for k in range(6)], INKY); b.rects([(27.4 + 20 * k, 3.4 + 3 * (k % 2), 42.6 + 20 * k, 14) for k in range(6)], PAPER)


# ---------------------------------------------------------------------------
# The pawn shop
# ---------------------------------------------------------------------------

def pawn_wall(b):
    """One bay, 288 wide: green paper that was good once, and dark wood."""
    w, h = 288, 496
    b.rect(0, 0, w, h, (52, 98, 92)); b.rects([(x, 0, x + 18, h) for x in range(0, w, 36)], (44, 84, 82)); b.ovals([(x, y, 4, 6) for x in range(27, w, 36) for y in range(24, h - 110, 44)], (112, 142, 104))
    b.rect(0, h - 104, w, h, WOOD_DARK); b.rects([(x + 8, h - 90, x + 88, h - 16) for x in (0, 96, 192)], WOOD); b.rect(0, h - 110, w, h - 102, WOOD_LIGHT); b.rect(0, h - 8, w, h, INKY); b.block(0, 0, w, 18, WOOD, 3)
    b.poly([(196, 18), (240, 18), (228, 74), (212, 110), (206, 62)], (40, 74, 76))


def pawn_shelves(b):
    """What people left here, each with its ticket."""
    w, h = 300, 236
    b.block(0, 0, w, h, WOOD_DARK, 4); b.rect(8, 8, w - 8, h - 8, (54, 34, 38))
    for y in (78, 152, 226):
        b.rect(4, y, w - 4, y + 6, WOOD_LIGHT); b.rect(4, y + 6, w - 4, y + 8, INKY)
    # A gramophone, a trophy, a globe.
    b.block(24, 58, 70, 78, WOOD, 2); b.poly([(48, 58), (56, 40), (84, 16), (92, 48), (60, 50)], INKY); b.poly([(51, 55), (58, 42), (82, 20), (88, 46), (60, 47)], GOLD); b.oval(87, 32, 7, 16, INKY); b.oval(87, 32, 4.4, 13, GOLD_DARK)
    b.poly([(120, 26), (156, 26), (148, 54), (128, 54)], INKY); b.poly([(123, 29), (153, 29), (146, 51), (130, 51)], GOLD); b.rects([(135, 52, 141, 68), (124, 66, 152, 78)], INKY); b.rects([(126, 68, 150, 76)], WOOD); b.lines([[(121, 32), (110, 38), (126, 48)], [(155, 32), (166, 38), (150, 48)]], 3.4, INKY)
    b.oval(222, 42, 25, 25, INKY); b.oval(222, 42, 22, 22, (112, 164, 200)); b.polys([[(208, 32), (224, 26), (230, 38), (216, 46)], [(226, 48), (238, 44), (236, 56), (226, 60)]], MOULD); b.line([(196, 20), (250, 66)], 2.4, INKY); b.rects([(219, 66, 225, 74), (206, 73, 238, 78)], INKY)
    # A sword with a cork on it, a top hat, a typewriter, a boot.
    b.line([(22, 146), (96, 100)], 9, INKY); b.line([(22, 146), (96, 100)], 5, STEEL_LIGHT); b.line([(30, 128), (46, 150)], 6, INKY); b.line([(31, 129), (45, 148)], 3, GOLD); b.oval(98, 99, 6, 6, (196, 140, 88))
    b.oval(142, 146, 30, 6.4, INKY); b.oval(142, 145, 27, 4, NAVYISH); b.poly([(121, 146), (124, 108), (160, 108), (163, 146)], INKY); b.poly([(124, 143), (127, 111), (157, 111), (160, 143)], NAVYISH); b.rect(123.6, 131, 160.4, 139, RED); b.rect(131, 113, 136, 129, (74, 92, 140))
    b.block(190, 122, 258, 152, STEEL_DARK, 3); b.block(198, 108, 250, 124, STEEL, 2); b.rect(204, 92, 244, 110, PAPER); b.rects([(200 + 9 * k, 134 + 7 * r, 206 + 9 * k, 139 + 7 * r) for k in range(6) for r in range(2)], CREAM)
    b.poly([(270, 104), (286, 104), (286, 138), (292, 152), (262, 152), (270, 138)], INKY)
    # A gate dial, a lamp, books, and one shoe that is new.
    b.oval(48, 196, 29, 29, INKY); b.oval(48, 196, 26, 26, STEEL); b.oval(48, 196, 16, 16, NAVYISH); b.lines([[(48 + 19 * math.cos(math.tau * k / 9), 196 + 19 * math.sin(math.tau * k / 9)), (48 + 24 * math.cos(math.tau * k / 9), 196 + 24 * math.sin(math.tau * k / 9))] for k in range(9)], 3, GOLD_LIGHT)
    for k, (q, tall, col) in enumerate(((11, 46, RED), (9, 40, GOLD), (13, 50, MOULD), (10, 44, (106, 90, 168)), (12, 38, RUST))):
        x = 96 + 14 * k; b.block(x, 226 - tall, x + q, 226, col, 1.6)
    b.poly([(192, 190), (228, 190), (220, 170), (200, 170)], INKY); b.poly([(195, 188), (225, 188), (218, 172.6), (202, 172.6)], PINKN); b.rects([(207, 190, 213, 218), (198, 218, 222, 226)], INKY)
    b.poly([(246, 226), (244, 204), (256, 200), (264, 210), (284, 214), (288, 226)], INKY); b.poly([(249, 222), (247, 206), (255, 203), (263, 212.6), (282, 216.6), (284, 222)], (240, 236, 228)); b.rect(247, 221, 286, 225, RED)
    b.rects([(x, y, x + 9, y + 12) for x, y in ((40, 62), (134, 60), (216, 62), (60, 130), (138, 134), (220, 140), (44, 208), (208, 206), (262, 214))], INKY); b.rects([(x + 1.2, y + 1.2, x + 7.8, y + 10.8) for x, y in ((40, 62), (134, 60), (216, 62), (60, 130), (138, 134), (220, 140), (44, 208), (208, 206), (262, 214))], (250, 222, 130))


def pawn_wall_goods(b):
    """What hangs behind the counter: a bicycle, two guitars, a picture of
    someone's hero, and a crew's oars."""
    def guitar(x, y, col):
        body = [(x - 6, y + 72), (x - 19, y + 60), (x - 16, y + 45), (x - 10, y + 39), (x - 14, y + 29), (x - 7, y + 21), (x + 7, y + 21), (x + 14, y + 29), (x + 10, y + 39), (x + 16, y + 45), (x + 19, y + 60), (x + 6, y + 72)]
        b.poly(body, INKY); b.poly([(x + (a - x) * .84, y + 47 + (c - y - 47) * .88) for a, c in body], col); b.rect(x - 4, y - 24, x + 4, y + 26, INKY); b.rect(x - 2, y - 22, x + 2, y + 26, WOOD_LIGHT); b.block(x - 6, y - 34, x + 6, y - 22, WOOD_DARK, 1.4); b.oval(x, y + 42, 6.4, 6.4, INKY); b.rect(x - 8, y + 58, x + 8, y + 62, INKY)
    b.rect(20, 6, 300, 12, INKY); b.rect(20, 7.4, 300, 10.6, GOLD)
    guitar(210, 48, RUST_L); guitar(262, 60, (70, 130, 142)); b.lines([[(210, 11), (210, 16)], [(262, 11), (262, 28)]], 2.4, INKY)
    # The bicycle.
    for x in (52, 146):
        b.oval(x, 78, 34, 34, INKY); b.oval(x, 78, 29, 29, (52, 98, 92)); b.lines([[(x - 28 * math.cos(a), 78 - 28 * math.sin(a)), (x + 28 * math.cos(a), 78 + 28 * math.sin(a))] for a in (0.2, .99, 1.78, 2.56)], 1.2, STEEL_LIGHT); b.oval(x, 78, 5, 5, INKY)
    frame = [[(52, 78), (76, 38), (128, 38), (96, 80), (52, 78)], [(76, 38), (96, 80)], [(146, 78), (126, 28)]]
    b.lines(frame, 8, INKY); b.lines(frame, 4.6, RED); b.line([(66, 28), (88, 28)], 8, INKY); b.line([(76, 30), (76, 38)], 4, INKY); b.line([(126, 28), (112, 22)], 6, INKY); b.oval(96, 80, 8, 8, INKY); b.oval(96, 80, 4.6, 4.6, STEEL_LIGHT); b.lines([[(74, 12), (80, 40)], [(126, 12), (124, 40)]], 2, INKY)
    # A pair of oars, crossed, on the board of the crew that lost them.
    b.block(24, 142, 156, 192, WOOD, 3)
    for x0, y0, x1, y1 in ((32, 150, 148, 184), (32, 184, 148, 150)):
        b.line([(x0, y0), (x1, y1)], 7, INKY); b.line([(x0, y0), (x1, y1)], 3.6, WOOD_LIGHT)
        u = ((x1 - x0) / 121, (y1 - y0) / 121); n = (-u[1], u[0])
        for grow, col in ((2.4, INKY), (0, RED)):
            b.poly([(x1 - 34 * u[0] - grow * u[0], y1 - 34 * u[1] - grow * u[1]), (x1 - 24 * u[0] + (8 + grow) * n[0], y1 - 24 * u[1] + (8 + grow) * n[1]), (x1 + (7 + grow) * n[0] + grow * u[0], y1 + (7 + grow) * n[1] + grow * u[1]),
                    (x1 - (7 + grow) * n[0] + grow * u[0], y1 - (7 + grow) * n[1] + grow * u[1]), (x1 - 24 * u[0] - (8 + grow) * n[0], y1 - 24 * u[1] - (8 + grow) * n[1])], col)
    b.block(74, 182, 106, 189, GOLD, 1.4)


NAVYISH = (40, 52, 88)


def pawn_counter(b):
    """The counter: glass, and trays of rings behind it."""
    b.block(6, 34, 294, 80, WOOD, 4); b.rect(16, 42, 284, 70, INKY); b.rect(19, 45, 281, 67, (166, 206, 214)); b.rect(19, 57, 281, 67, ROSEWOOD); b.polys([[(x, 67), (x + 12, 67), (x + 24, 45), (x + 12, 45)] for x in (60, 180)], (208, 234, 238))
    b.ovals([(x, 56, 5, 5) for x in range(34, 280, 24)], GOLD); b.ovals([(x, 56, 2.6, 2.6) for x in range(34, 280, 24)], ROSEWOOD); b.block(0, 28, 300, 38, WOOD_LIGHT, 2.4)
    b.block(232, 4, 278, 28, GOLD_DARK, 2.4); b.block(238, -0, 272, 6, GOLD, 1.4); b.rects([(240 + 10 * k, 12, 246 + 10 * k, 18) for k in range(4)], CREAM); b.block(18, 20, 50, 28, PAPER, 1.4)


ROSEWOOD = (112, 38, 52)


def pawn_clock(b, t):
    """Nine clocks came in as a lot. They go; they do not agree."""
    for j, (x, y, r) in enumerate(((26, 28, 22), (76, 24, 18), (124, 30, 24), (30, 78, 19), (78, 72, 24), (128, 82, 20))):
        b.oval(x, y, r + 2.4, r + 2.4, INKY); b.oval(x, y, r, r, (GOLD, WOOD_LIGHT, STEEL_LIGHT)[j % 3]); b.oval(x, y, r * .78, r * .78, CREAM)
        a, c = math.tau * (t + j * .37), math.tau * (j * .21 + .1)
        b.line([(x, y), (x + r * .42 * math.cos(c), y + r * .42 * math.sin(c))], 3, INKY); b.line([(x, y), (x + r * .66 * math.cos(a), y + r * .66 * math.sin(a))], 2, RED if j % 2 else INKY); b.oval(x, y, 2, 2, INKY)


def undercity(b, n=0):
    """The far side of the quarter: the piers that hold the city up, the backs
    of the houses between them, and pipes. Above is the floor of the street."""
    w, h = 640, 992
    far, mid, near = (58, 48, 86), (74, 60, 104), (92, 76, 122)
    b.rect(0, 0, w, h, far)
    rng = b.c.rand("undercity", n)
    # Two rows of houses, the farther one paler in its light.
    for row, (col, light, low, high) in enumerate((((66, 54, 96), (150, 122, 120), 420, 640), (mid, (232, 178, 112), 220, 400))):
        x = -20
        while x < w:
            q, top = rng.choice((90, 110, 140)), h - rng.randint(low, high)
            b.rect(x, top, x + q - 6, h, col); b.rect(x - 4, top, x + q - 2, top + 8, scale(col, 1.18))
            b.rects([(x + 14 + 26 * i, y, x + 26 + 26 * i, y + 17) for i in range((q - 20) // 26) for y in range(top + 26, h - 60, 44) if rng.random() < .42], light)
            x += q
    # The piers and the arch between them.
    for x in (0, 320):
        b.rect(x, 0, x + 54, h, INKY); b.rect(x + 4, 0, x + 50, h, near); b.rect(x + 38, 0, x + 50, h, scale(near, .78)); b.rects([(x + 4, y, x + 50, y + 3) for y in range(150, h, 70)], scale(near, .7))
        b.block(x - 8, 118, x + 62, 138, near, 4)
        pts = [(x + 54 + 133 - 133 * math.cos(math.pi * k / 20), 132 - 92 * math.sin(math.pi * k / 20)) for k in range(21)]
        b.poly([(x + 50, 0), (x + 324, 0), (x + 324, 132)] + pts[::-1] + [(x + 50, 132)], INKY); b.poly([(x + 50, 0), (x + 324, 0), (x + 324, 126)] + [(a, c - 5) for a, c in pts[::-1]] + [(x + 50, 126)], near)
        b.line([(a, c - 12) for a, c in pts], 4, scale(near, 1.25))
    for y, col in ((176, RUST_D), (196, MOULD_D)):
        b.rect(0, y - 2, w, y + 12, INKY); b.rect(0, y, w, y + 10, col); b.rect(0, y + 1.4, w, y + 3.8, scale(col, 1.4)); b.rects([(x, y - 4, x + 8, y + 14) for x in (150, 470)], INKY)


PIECES = {
    "business_slum_back": thing(640, 992, undercity, px=1.5, ink=0),
    "business_slum_west": place((108, 362, 492, 1024), tenement_west, px=2.5), "business_slum_east": place((1688, 326, 2272, 1024), tenement_east, px=2.5),
    "business_pawn_front": place((548, 636, 1092, 1024), pawn_front, px=3), "business_pawn_sign": Piece((-10, 0, 84, 104), pen(three_balls), px=3, frames=16, frame_ms=110),
    "business_slum_linen": Piece((-10, 0, 430, 112), pen(linen), px=2, frames=20, frame_ms=100), "business_slum_drip": thing(80, 196, drip, px=2.5, ink=0, frames=24, frame_ms=80),
    "business_slum_shack": Piece((-4, 16, 224, 176), pen(shack), px=4, ink=INK), "business_slum_rubbish": thing(192, 60, rubbish),
    "business_trail_wall": bay(320, 416, tunnel_wall), "business_trail_tubes": thing(640, 56, tubes, px=2, ink=0, frames=24, frame_ms=70),
    "business_trail_shreds": thing(200, 352, shreds, px=1.5, ink=0, frames=20, frame_ms=80), "business_trail_heap": thing(300, 104, shred_heap, px=3), "business_trail_cart": thing(186, 72, handcart),
    "business_pawn_wall": bay(288, 496, pawn_wall), "business_pawn_shelves": thing(300, 236, pawn_shelves), "business_pawn_wall_goods": thing(304, 200, pawn_wall_goods), "business_pawn_counter": thing(300, 80, pawn_counter), "business_pawn_clocks": thing(154, 108, pawn_clock, px=3, ink=0, frames=24, frame_ms=250),
}
# The doors to the street, which open: each is a piece that its room places.
split_door(PIECES, "business_pawn_front", "business_pawn_door", (DoorLeaf((921, 893, 991, G)),))
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
