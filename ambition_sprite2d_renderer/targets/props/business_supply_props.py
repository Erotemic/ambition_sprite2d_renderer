"""Supply Row and Surprise Supplies, the office-supply distributor of Capital
(`docs/planning/game/business-dimension.md`; the rooms are `supplies.py` of
the Business generator, and the street pieces are in its coordinates).

The firm's colours are kraft brown, orange and teal. Its sign is a carton with
its goods in the air, and they go up and down.
"""
from __future__ import annotations

from ._business_kit import *  # noqa: F403
from ._business_kit import _steps
from ._district_props import DoorLeaf, split_door, targets
from .art_props import STILL, _publisher
from ..characters import _art_cast_kit as K

ORANGE, ORANGE_D, ORANGE_L = (232, 132, 48), (170, 80, 34), (255, 184, 104)
TEAL, TEAL_D, TEAL_L = (42, 120, 124), (26, 74, 86), (96, 176, 170)
BRICK, BRICK_D = (178, 98, 78), (120, 62, 58)

#: Supply Row: the paving, the warehouse, the shop.
G = 1088
WARE, SHOP, ROOF = (820, 1400), (1400, 1960), 576
SHOP_ROOF = 704
DOOR_X = 1580


def crates(b):
    """The stacks of the yard: each top is a step (`supplies.YARD`)."""
    for x, y, w in ((200, 1024, 150), (350, 960, 130), (480, 896, 140)):
        n = max(1, (G - y) // 64)
        for r in range(n):
            foot = G - 64 * r
            b.block(x, foot - 64, x + w, foot, (188, 142, 88) if (r + x // 100) % 2 else (204, 158, 98), 4)
            b.rects([(x + 5, foot - 44, x + w - 6, foot - 42), (x + 5, foot - 23, x + w - 6, foot - 21)], WOOD_DARK)
            b.polys([[(x + 5, foot - 6), (x + 14, foot - 6), (x + w - 6, foot - 58), (x + w - 15, foot - 58)]], (150, 104, 62))
            b.rects([(x + 2, foot - 62, x + 10, foot - 3), (x + w - 12, foot - 62, x + w - 4, foot - 3)], (222, 180, 118))
    b.carton(212, 1024, 44, 34); b.carton(262, 1024, 30, 24, CARD_L)


def crane(b):
    """The gantry over the yard: its beam carries the trolley of the lift."""
    for x in (150, 720):
        b.block(x, 700, x + 22, G, ORANGE, 4)
        b.lines([[(x + 3, y + 40), (x + 19, y)] for y in range(712, G - 44, 48)], 3, ORANGE_D)
        b.block(x - 14, G - 14, x + 36, G, STEEL_DARK)
    b.block(120, 668, 806, 700, ORANGE, 5)
    b.rects([(x, 676, x + 26, 692) for x in range(140, 790, 44)], ORANGE_D)
    b.rect(120, 700, 806, 705, INKY)


def front(b):
    """The warehouse with its roller doors, and the shop with its awning."""
    (w0, w1), (s0, s1) = WARE, SHOP
    b.bricks(w0, ROOF, w1, G, BRICK)
    b.rects([(x, ROOF, x + 20, G) for x in (w0, 1010, 1200, w1 - 20)], BRICK_D)
    b.rects([(x + 3, ROOF, x + 8, G) for x in (w0, 1010, 1200, w1 - 20)], scale(BRICK, 1.15))
    for x in (858, 1048, 1238):
        b.glass(x, 640, x + 118, 704, lit=x != 1048, bars=(3, 1), frame=TEAL_D)
    for n, x in enumerate((850, 1040, 1230)):
        b.rect(x - 6, 868, x + 142, G, INKY)
        b.rect(x, 874, x + 136, G, TEAL_L)
        b.rects([(x, y, x + 136, y + 4) for y in range(884, G, 15)], TEAL)
        b.rects([(x, y + 4, x + 136, y + 6) for y in range(884, G, 15)], TEAL_D)
        b.block(x - 8, 852, x + 144, 872, ORANGE, 3)
        b.oval(x + 68, 940, 26, 26, CREAM); b.text("ABC"[n], x + 68, 926, 28, TEAL_D)
    b.rects([(x, G - 26, x + 18, G) for x in (840, 984, 1030, 1174, 1220, 1364)], (52, 44, 56)); b.rects([(x + 2, G - 22, x + 16, G - 16) for x in (840, 984, 1030, 1174, 1220, 1364)], GOLD)
    # The shop: cream render, a tall window, the door, the shelf of its name.
    b.rect(s0, SHOP_ROOF, s1, G, (244, 226, 190)); b.rects([(s0, SHOP_ROOF, s0 + 16, G), (s1 - 16, SHOP_ROOF, s1, G)], ORANGE_D)
    b.rects([(s0 + 16, y, s1 - 16, y + 3) for y in (882, 890)], ORANGE)
    b.glass(1432, 990, 1530, 1062, True, (2, 0), TEAL_D); b.glass(1652, 990, 1912, 1062, True, (4, 0), TEAL_D)
    b.rect(s0 + 16, 1066, s1 - 16, G, TEAL_D)
    # What is in the window: goods, on stands.
    for x, h, col in ((1446, 30, RED), (1470, 44, TEAL), (1496, 24, ORANGE), (1668, 40, TEAL), (1700, 26, RED), (1734, 50, ORANGE), (1772, 34, (108, 92, 170)), (1812, 46, TEAL), (1850, 28, RED), (1880, 42, ORANGE)):
        b.block(x, 1060 - h, x + 18, 1060, col, 2)
    b.rect(1548, 982, 1622, G, INKY); b.block(1553, 987, 1617, G, TEAL, 4); b.glass(1563, 998, 1607, 1046, True, (0, 0), TEAL_D); b.oval(1608, 1056, 3, 3, GOLD_LIGHT)
    n = 18
    for k in range(n):
        x = 1420 + 520 * k / n
        b.poly([(x, 960), (x + 520 / n, 960), (x + 520 / n + (k - 8) * .8, 984), (x + (k - 9) * .8, 984)], ORANGE if k % 2 else CREAM)
        b.oval(x + 14.4 + (k - 8.5) * .8, 984, 14.6, 7, ORANGE if k % 2 else CREAM)
    b.rect(1416, 956, 1944, 962, INKY); b.rect(1418, 957, 1942, 960, ORANGE_L)
    b.block(1424, 800, 1936, 872, TEAL, 5); b.text("SURPRISE SUPPLIES", 1680, 818, 34, CREAM, TEAL_D)
    b.rect(1416, 796, 1944, 802, ORANGE_L)
    for x in (1450, 1600, 1810):
        b.glass(x, 728, x + 60, 776, True, (1, 0), ORANGE_D)
    for x0, x1, y in ((w0 - 8, w1 + 4, ROOF), (s0, s1 + 8, SHOP_ROOF)):
        b.block(x0, y, x1, y + 16, CREAM, 4)
    # The hut of the roof stair.
    b.bricks(1168, 480, 1268, ROOF, scale(BRICK, .92)); b.block(1160, 468, 1276, 484, CREAM, 3)
    b.rect(1188, 498, 1240, ROOF, INKY); b.block(1192, 502, 1236, ROOF, TEAL, 3)


def sign_box(b):
    """The carton on the shop's roof, open."""
    b.lines([[(40, 190), (64, 226)], [(300, 190), (276, 226)]], 7, STEEL_DARK)
    b.poly([(38, 112), (302, 112), (286, 222), (54, 222)], INKY); b.poly([(42, 115), (298, 115), (283, 219), (57, 219)], CARD)
    b.poly([(170, 115), (298, 115), (283, 219), (170, 219)], CARD_D)
    b.poly([(42, 115), (6, 84), (100, 92), (150, 115)], INKY); b.poly([(45, 112), (16, 88), (98, 95), (140, 112)], CARD_L)
    b.poly([(298, 115), (334, 84), (240, 92), (190, 115)], INKY); b.poly([(295, 112), (324, 88), (242, 95), (200, 112)], CARD_L)
    b.poly([(156, 115), (184, 115), (181, 219), (159, 219)], TAPE)
    b.block(74, 150, 136, 196, CREAM, 3); b.lines([[(82, 162), (126, 162)], [(82, 172), (118, 172)], [(82, 182), (124, 182)]], 3, STEEL_DARK)


def sign_goods(b, t):
    """The goods over the carton: they jump, hang and fall in again."""
    def hop(phase, h):
        u = (t + phase) % 1.
        return h * (1 - (2 * u - 1) ** 2), math.sin(math.tau * u)

    def turn(x, y, a, pts):
        s, k = math.sin(a), math.cos(a)
        return [(x + p * k - q * s, y + p * s + q * k) for p, q in pts]
    foot = 164
    up, s = hop(0., 126); x, y, a = 84, foot - up, -.35 + .25 * s
    for pts, col in (([(-13, -50), (13, -50), (13, 34), (0, 60), (-13, 34)], INKY), ([(-10, -47), (10, -47), (10, 33), (-10, 33)], (248, 196, 60)), ([(-10, -47), (10, -47), (10, -36), (-10, -36)], (232, 128, 140)),
                     ([(-10, -36), (10, -36), (10, -30), (-10, -30)], STEEL_LIGHT), ([(-10, 33), (10, 33), (0, 54)], CARD_L), ([(-3, 47), (3, 47), (0, 55)], INKY), ([(4, -30), (10, -30), (10, 33), (4, 33)], (206, 148, 34))):
        b.poly(turn(x, y, a, pts), col)
    up, s = hop(.38, 134); x, y, a = 172, foot - up, .2 * s
    jaw = .16 + .14 * max(0., s)
    b.poly(turn(x, y + 14, a, [(-44, -3), (40, -3), (44, 9), (-44, 9)]), INKY); b.poly(turn(x, y + 14, a, [(-41, 0), (38, 0), (40, 6), (-41, 6)]), STEEL)
    b.poly(turn(x - 38, y + 10, a - jaw, [(-7, -18), (70, -14), (82, -6), (80, 2), (-7, 3)]), INKY); b.poly(turn(x - 38, y + 10, a - jaw, [(-4, -15), (68, -11), (78, -4), (76, -1), (-4, 0)]), RED)
    b.poly(turn(x - 38, y + 10, a - jaw, [(-1, -13), (60, -10), (60, -7), (-1, -9)]), (255, 150, 130))
    up, s = hop(.70, 118); x, y, a = 258, foot - up, .5 + .35 * s
    clip = [(0, 30), (0, -26), (4, -33), (12, -36), (20, -33), (24, -26), (24, 26), (21, 32), (14, 34), (8, 31), (6, 26), (6, -16), (9, -21), (14, -21), (18, -16), (18, 18)]
    b.line(turn(x - 12, y, a, clip), 8, INKY); b.line(turn(x - 12, y, a, clip), 4.6, TEAL_L)


def forklift(b):
    b.block(26, 34, 86, 66, ORANGE, 4); b.rect(30, 40, 60, 46, ORANGE_L)
    b.lines([[(34, 36), (40, 4)], [(80, 36), (76, 4)]], 5, INKY); b.block(34, 1, 82, 7, STEEL_DARK, 2); b.block(44, 24, 66, 36, TEAL_D, 2); b.line([(70, 34), (66, 22)], 3, INKY)
    b.rects([(91, 0, 96, 74), (100, 0, 105, 74)], INKY); b.rects([(92.5, 1, 94.5, 74), (101.5, 1, 103.5, 74)], STEEL_LIGHT)
    b.poly([(104, 70), (148, 74), (148, 78), (100, 78)], INKY)
    b.ovals([(40, 68, 12, 12), (80, 68, 12, 12)], INKY); b.ovals([(40, 68, 6, 6), (80, 68, 6, 6)], STEEL_LIGHT)


def street_lamp(b):
    b.block(14, 128, 30, 136, INKY, 1); b.rect(19, 24, 25, 130, INKY); b.rect(20.5, 26, 22.5, 130, STEEL)
    b.poly([(8, 8), (36, 8), (31, 28), (13, 28)], INKY); b.poly([(11, 10), (33, 10), (29, 26), (15, 26)], LAMP); b.poly([(4, 8), (22, 0), (40, 8)], INKY)


# ---------------------------------------------------------------------------
# Indoors
# ---------------------------------------------------------------------------

def shop_wall(b):
    """One bay of the shop: cream boards, a teal dado, a high window."""
    w, h = 256, 420
    b.rect(0, 0, w, h, (246, 230, 196)); b.rects([(x, 0, x + 2, h) for x in range(0, w, 32)], (222, 200, 160))
    b.rect(0, 300, w, h, TEAL); b.rects([(x + 8, 316, x + 56, 402) for x in range(0, w, 64)], TEAL_D); b.rects([(x + 11, 319, x + 56, 402) for x in range(0, w, 64)], scale(TEAL, 1.12))
    b.rect(0, 294, w, 302, ORANGE); b.rect(0, 302, w, 304, INKY); b.rect(0, h - 10, w, h, INKY)
    b.opening(72, 60, 184, 130, (3, 0), TEAL_D); b.rect(0, 0, w, 12, ORANGE_D); b.rect(0, 12, w, 15, INKY)


def ware_wall(b, dado=True):
    """One bay of the warehouse: brick, an iron post, a strip of light."""
    w, h = 256, 528
    b.bricks(0, 0, w, h, scale(BRICK, .80))
    if dado:
        b.rect(0, h - 120, w, h, scale(TEAL_D, .95)); b.rect(0, h - 124, w, h - 120, ORANGE)
    b.block(0, 0, 18, h, STEEL_DARK, 4); b.ovals([(9, y, 2.4, 2.4) for y in range(16, h, 40)], STEEL_LIGHT)
    b.opening(64, 40, 212, 92, (4, 0), STEEL_DARK)


def shelves(b):
    """The shop's shelf, with more of each thing than a person can need."""
    w, h = 240, 176
    b.block(0, 0, w, h, WOOD_DARK, 4); b.rect(6, 6, w - 6, h - 6, (92, 58, 52))
    rng = b.c.rand("shelves")
    for r, y in enumerate((46, 88, 130, 170)):
        x = 10
        while x < w - 26:
            q, t = rng.choice((10, 14, 20)), rng.choice((18, 24, 30))
            col = rng.choice((RED, TEAL_L, ORANGE, CREAM, (118, 100, 178), GOLD, CARD))
            if (r + int(x)) % 3 == 0:
                b.block(x, y - t, x + q, y, col, 1.8)
            else:
                b.rects([(x, y - k * 5 - 4.4, x + 24, y - k * 5) for k in range(int(t // 5))], col); b.rects([(x, y - k * 5 - 5, x + 24, y - k * 5 - 4.2) for k in range(int(t // 5))], INKY); q = 24
            x += q + rng.choice((3, 4, 6))
        b.rect(4, y, w - 4, y + 5, WOOD_LIGHT); b.rect(4, y + 5, w - 4, y + 7, INKY)


def counter(b):
    """The counter: a till, a bell and a jar of free pens on a chain."""
    b.block(4, 36, 206, 78, ORANGE, 4); b.rects([(x, 46, x + 40, 70) for x in (14, 62, 110, 158)], ORANGE_D); b.rects([(x + 3, 49, x + 40, 70) for x in (14, 62, 110, 158)], scale(ORANGE, 1.1))
    b.block(0, 29, 210, 38, WOOD_LIGHT, 2)
    b.block(20, 10, 60, 29, TEAL_D, 2.4); b.poly([(24, 10), (30, 0), (56, 0), (56, 10)], INKY); b.poly([(28, 9), (32, 2), (54, 2), (54, 9)], (150, 230, 190))
    b.oval(150, 27, 11, 8, INKY); b.oval(150, 27, 9, 6.4, GOLD); b.rect(138, 27, 162, 30, INKY); b.rect(149, 16, 151, 20, INKY)
    b.lines([[(180, 24), (176, 8)], [(184, 24), (185, 5)], [(187, 24), (193, 9)]], 2.6, RED); b.block(177, 16, 191, 29, STEEL_LIGHT, 2)


def janet_desk(b):
    """A desk with a cake under a cover, a plant and a card that all have
    signed."""
    b.block(6, 34, 164, 40, WOOD_LIGHT, 2); b.block(14, 40, 60, 74, TEAL, 3); b.rects([(20, 46, 54, 56), (20, 60, 54, 70)], TEAL_D); b.rects([(34, 50, 40, 52), (34, 64, 40, 66)], GOLD)
    b.block(148, 40, 156, 74, TEAL, 2)
    b.block(66, 8, 100, 30, CREAM, 2.4); b.rect(69, 11, 97, 26, (110, 190, 196)); b.rect(80, 30, 86, 34, INKY)
    b.oval(130, 34, 19, 3.4, INKY); b.rect(116, 20, 144, 33, (250, 220, 226)); b.rect(116, 25, 144, 28, (226, 90, 120)); b.ovals([(x, 20, 3, 2.4) for x in (119, 125, 131, 137, 142)], (255, 246, 240)); b.oval(130, 16, 2.6, 2.6, RED)
    b.block(18, 24, 32, 34, ORANGE_D, 2); b.polys([[(25, 26), (12, 14), (20, 12)], [(25, 26), (24, 6), (30, 10)], [(25, 26), (38, 14), (34, 10)]], (74, 142, 84))


def rack(b):
    """A pallet rack, 288 wide: three beams that a person can stand on."""
    w, h = 288, 384
    for x in (0, 136, 272):
        b.block(x, 0, x + 16, h, TEAL, 3); b.lines([[(x + 3, y + 26), (x + 13, y)] for y in range(6, h - 26, 32)], 2.4, TEAL_D)
    rng = b.c.rand("rack")
    for y in (0, 128, 256):
        foot = y + 128 if y + 128 < h else h
        for x0 in (20, 156):
            x = x0
            while x < x0 + 88:
                cw, ch = rng.choice((28, 36, 46)), rng.choice((34, 48, 62, 76))
                cw = min(cw, x0 + 112 - x)
                b.carton(x, foot, cw - 2, ch, rng.choice((CARD, CARD_L, (190, 140, 92))))
                x += cw + 2
    for y in (0, 128, 256):
        b.block(0, y, w, y + 14, ORANGE, 3); b.rects([(x, y + 4, x + 10, y + 10) for x in range(24, w - 20, 26)], ORANGE_D)


def closet_wall(b):
    """The closet: boards, hooks, brooms and boxes with holes in them."""
    w, h = 608, 368
    b.rect(0, 0, w, h, (92, 76, 104)); b.rects([(x, 0, x + 3, h) for x in range(0, w, 38)], (68, 54, 82)); b.rect(0, h - 10, w, h, INKY)
    for y, xs in ((79, (44, 170, 296, 422, 548)), (189, (44, 140, 236, 404, 564))):
        for x in xs:
            b.poly([(x - 10, y), (x + 10, y), (x + 10, y + 8), (x + 4, y + 24), (x - 4, y + 24), (x - 10, y + 8)], INKY); b.poly([(x - 6.6, y), (x + 6.6, y), (x + 6.6, y + 7), (x + 2, y + 20), (x - 2, y + 20), (x - 6.6, y + 7)], WOOD_LIGHT)
    b.block(20, 70, 588, 80, WOOD, 3); b.block(20, 180, 260, 190, WOOD, 3); b.block(380, 180, 588, 190, WOOD, 3)
    rng = b.c.rand("closet")
    for foot, xs in ((70, range(30, 560, 62)), (180, (30, 86, 150, 200, 392, 452, 520))):
        for x in xs:
            q, t = rng.choice((36, 46)), rng.choice((30, 42, 54)); b.carton(x, foot, q, t, rng.choice((CARD, CARD_L)))
            b.ovals([(x + 8 + 8 * j, foot - t + 10, 2.2, 2.2) for j in range(3)], INKY)
    for x, col in ((300, RED), (326, TEAL_L), (350, ORANGE)):
        b.line([(x, 96), (x + 4, 300)], 6, INKY); b.line([(x, 96), (x + 4, 300)], 3, WOOD_LIGHT); b.poly([(x - 12, 340), (x - 4, 296), (x + 12, 296), (x + 22, 340)], INKY); b.poly([(x - 9, 337), (x - 2, 299), (x + 10, 299), (x + 18, 337)], col)
    b.rect(288, 92, 372, 98, STEEL_DARK)


def bunting(b):
    """Paper flags on a string, for the birthday of someone."""
    pts = [(4 + 292 * i / 24, 6 + 22 * (1 - (2 * i / 24 - 1) ** 2)) for i in range(25)]
    b.line(pts, 1.8, INKY)
    for i, col in zip(range(1, 24, 2), (RED, TEAL_L, GOLD, ORANGE, CREAM, (150, 126, 200)) * 2):
        x, y = pts[i]
        b.poly([(x - 9, y), (x + 9, y), (x, y + 21)], INKY); b.poly([(x - 6.6, y + 1.4), (x + 6.6, y + 1.4), (x, y + 16.6)], col)


def pegboard(b):
    """The rota: a tile for each job, and one hook with nothing on it."""
    b.block(0, 0, 120, 84, CREAM, 3); b.rect(5, 5, 115, 18, TEAL); b.rects([(10, 9, 74, 13)], CREAM)
    for r in range(3):
        for k in range(4):
            x, y = 10 + 27 * k, 25 + 19 * r
            if (r, k) == (1, 2):
                b.oval(x + 11, y + 4, 2, 2, INKY)
            else:
                b.block(x, y, x + 22, y + 13, ((236, 170, 90), (130, 190, 180), (226, 120, 110))[(r + k) % 3], 1.4)


def dock_door(b):
    """A roller door of the loading dock, 232 wide, with its rubber bumpers
    and a lamp. The trucks are on the other side."""
    w, h = 232, 264
    b.block(0, 0, w, 34, TEAL_D, 4)
    b.rects([(x, 10, x + 20, 24) for x in range(12, w - 20, 34)], TEAL)
    b.block(8, 34, 26, h, STEEL_DARK, 3); b.block(w - 26, 34, w - 8, h, STEEL_DARK, 3)
    b.rect(26, 34, w - 26, h, INKY)
    b.rects([(29, y, w - 29, y + 15) for y in range(38, h - 22, 18)], (206, 148, 74))
    b.rects([(29, y + 11, w - 29, y + 15) for y in range(38, h - 22, 18)], (162, 104, 52))
    b.block(26, h - 20, w - 26, h, ORANGE_D, 3)
    b.polys([[(x, h - 3), (x + 9, h - 3), (x + 19, h - 17), (x + 10, h - 17)] for x in range(32, w - 48, 26)], GOLD)
    b.block(w / 2 - 20, h - 36, w / 2 + 20, h - 27, STEEL, 2)
    for x in (0, w - 22):
        b.block(x, h - 76, x + 22, h - 14, (52, 48, 62), 3); b.rects([(x + 5, h - 70, x + 9, h - 20)], (92, 88, 104))
    b.oval(w / 2, 17, 11, 11, INKY); b.oval(w / 2, 17, 8, 8, RED); b.oval(w / 2 - 2.4, 14, 2.6, 2.6, CREAM)


PIECES = {
    "business_supply_crates": place((190, 890, 630, 1088), crates), "business_supply_crane": place((116, 664, 812, 1088), crane),
    "business_supply_front": place((808, 464, 1972, 1088), front),
    "business_supply_sign_box": thing(340, 228, sign_box), "business_supply_sign_goods": thing(340, 200, sign_goods, px=3, frames=24, frame_ms=90),
    "business_supply_forklift": thing(150, 80, forklift), "business_street_lamp": thing(44, 136, street_lamp),
    "business_supply_shop_wall": bay(256, 420, shop_wall), "business_supply_ware_wall": bay(256, 528, ware_wall), "business_supply_ware_high": bay(256, 528, lambda b: ware_wall(b, False)),
    "business_supply_shelves": thing(240, 176, shelves), "business_supply_counter": thing(210, 78, counter), "business_supply_janet_desk": thing(170, 74, janet_desk),
    "business_supply_rack": thing(288, 384, rack, px=3), "business_supply_closet_wall": thing(608, 368, closet_wall, px=2, ink=0),
    "business_supply_bunting": thing(300, 52, bunting), "business_supply_rota": thing(120, 84, pegboard),
    "business_supply_dock_door": thing(232, 264, dock_door),
}
# The doors to the street, which open: each is a piece that its room places.
split_door(PIECES, "business_supply_front", "business_supply_shop_door", (DoorLeaf((1553, 997, 1617, G)),))
split_door(PIECES, "business_supply_front", "business_supply_roof_door", (DoorLeaf((1192, 502, 1236, ROOF)),))
TARGETS = targets(PIECES, PAL)

# The lift of the yard and the warehouse: a pallet on chains (`platform_looks.ron`).
LIFT_FRAME, LIFT_SPAN, LIFT_TOP = (160, 112), (12., 148.), 84.


def _draw_lift():
    f = K.Frame(LIFT_FRAME)
    x0, x1 = LIFT_SPAN
    a = lambda c: (*c, 255)
    for x in (x0 + 8, x1 - 8):
        f.ink([(80, 6), (x, LIFT_TOP)], 2.6, a(STEEL_DARK))
    f.poly([(72, 0), (88, 0), (88, 12), (72, 12)], a(ORANGE))
    f.poly([(x0, LIFT_TOP), (x1, LIFT_TOP), (x1, LIFT_TOP + 8), (x0, LIFT_TOP + 8)], a(WOOD_LIGHT))
    for x in (x0, 72, x1 - 16):
        f.poly([(x, LIFT_TOP + 8), (x + 16, LIFT_TOP + 8), (x + 16, LIFT_TOP + 16), (x, LIFT_TOP + 16)], a(WOOD))
    f.poly([(x0, LIFT_TOP + 16), (x1, LIFT_TOP + 16), (x1, LIFT_TOP + 21), (x0, LIFT_TOP + 21)], a(WOOD_DARK))
    return f.finish(width=1.4)


TARGETS["business_supply_lift"] = _publisher("business_supply_lift", "Pallet Lift", STILL, LIFT_FRAME, lambda anim, i, n: _draw_lift(), {"top": (80., LIFT_TOP)}, "Scenery", ["prop", "platform", "business"])

__all__ = ["PAL", "PIECES", "TARGETS"]
