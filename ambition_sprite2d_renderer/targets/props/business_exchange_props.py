"""Exchange Street and the buildings on it: the Exchange, the insurer's
kiosk, the Patent Office with its court, and the hotel of the Perpetual Summit
(`docs/planning/game/business-dimension.md`; the rooms are `exchange.py` of
the Business generator, and the street pieces are in its coordinates).
"""
from __future__ import annotations

from ._business_kit import *  # noqa: F403
from ._business_kit import _steps
from ._district_props import DoorLeaf, split_door, targets
from .art_props import STILL, _publisher
from ..characters import _art_cast_kit as K

SAND, SAND_D, SAND_L = (226, 206, 166), (176, 148, 112), (250, 238, 208)
MOSS, MOSS_D, MOSS_L = (54, 104, 82), (32, 66, 62), (108, 160, 122)
NAVY, NAVY_D, SKY = (44, 62, 112), (26, 36, 72), (150, 190, 228)
ROSE, ROSE_D, ROSE_L = (170, 52, 82), (112, 30, 62), (232, 110, 124)
UP, DOWN = (118, 220, 130), (244, 104, 92)

#: Exchange Street: the paving; the Exchange; the Patent Office; the hotel.
G = 1344
EXCHANGE, EX_ROOF, EX_STEP = (240, 1100), 832, 1280
PATENT, PAT_ROOF = (1640, 2180), 768
HOTEL, HOT_ROOF = (2330, 2990), 448


def pillar(b, x, top, foot, w, col=SAND_L):
    b.rect(x - w / 2 - 1.6, top, x + w / 2 + 1.6, foot, INKY); b.rect(x - w / 2, top, x + w / 2, foot, col)
    b.rects([(x - w / 2 + w * k, top, x - w / 2 + w * k + w * .08, foot) for k in (.2, .42, .64)], scale(col, .84)); b.rect(x + w * .3, top, x + w / 2, foot, scale(col, .74))
    b.block(x - w * .72, top - 2, x + w * .72, top + 12, col, 2.4); b.block(x - w * .72, foot - 12, x + w * .72, foot, col, 2.4)


def exchange(b):
    """The Exchange: columns, a pediment with an arrow, and steps."""
    x0, x1 = EXCHANGE
    b.rect(x0 + 20, EX_ROOF, x1 - 20, EX_STEP, SAND_D)
    for x in (300, 430, 850, 980):
        b.glass(x, 1040, x + 62, 1180, True, (1, 2), WOOD_DARK)
    b.rect(590, 1030, 752, EX_STEP, INKY); b.rect(596, 1036, 746, EX_STEP, WOOD_DARK); b.block(602, 1044, 668, EX_STEP, WOOD, 4); b.block(674, 1044, 740, EX_STEP, WOOD, 4); b.ovals([(660, 1170, 4, 6), (682, 1170, 4, 6)], GOLD)
    for x in (272, 400, 536, 806, 942, 1068):
        pillar(b, x, 1000, EX_STEP, 40)
    # The beam that has the ticker, then the pediment.
    b.block(x0 - 4, 928, x1 + 4, 1000, SAND_L, 5); b.rect(x0 + 10, 940, x1 - 10, 988, NAVY_D)
    b.poly([(x0 - 14, 928), (670, 836), (x1 + 14, 928)], INKY); b.poly([(x0 + 4, 924), (670, 842), (x1 - 4, 924)], SAND_L); b.poly([(x0 + 60, 918), (670, 854), (x1 - 60, 918)], SAND)
    b.lines([[(560, 912), (622, 892), (660, 902), (756, 868)]], 9, INKY); b.lines([[(560, 912), (622, 892), (660, 902), (756, 868)]], 5.4, GOLD); b.poly([(776, 858), (742, 860), (760, 884)], INKY); b.poly([(771, 861), (749, 863), (760, 878)], GOLD)
    b.rect(620, EX_ROOF, 720, 842, INKY); b.block(612, EX_ROOF, 728, EX_ROOF + 12, SAND_L, 3)
    for k in range(4):
        # The top step holds each column.
        b.block(x0 - 2 - 6 * k, EX_STEP + 16 * k, x1 + 2 + 6 * k, EX_STEP + 16 * (k + 1), (STONE_LIGHT, STONE)[k % 2], 3)


def ticker(b, t):
    """The band of the Exchange: marks go by, up and down, and none is a word."""
    w = 840
    b.rect(0, 0, w, 48, NAVY_D)
    marks = "UDUUDUDUUUDD"
    step = w / len(marks)
    for j, m in enumerate(marks):
        for base in (0, w):
            x = base + j * step - w * t
            if x < -step or x > w:
                continue
            col = UP if m == "U" else DOWN
            b.rects([(x + 6 + 9 * i, 14 + (i * j) % 3 * 4, x + 11 + 9 * i, 34) for i in range(3)], (196, 210, 236))
            b.poly([(x + 38, 32), (x + 60, 32), (x + 49, 13)] if m == "U" else [(x + 38, 15), (x + 60, 15), (x + 49, 34)], col)
    b.rects([(x, 0, x + 1.4, 48) for x in range(0, w, 14)], (16, 22, 50), .55)


def kiosk(b):
    """The insurer's kiosk: a net below the net."""
    b.block(12, 132, 168, 176, MOSS, 4); b.rects([(22, 142, 86, 168), (94, 142, 158, 168)], MOSS_D); b.block(4, 124, 176, 136, WOOD_LIGHT, 2)
    b.rects([(18, 30, 24, 126), (156, 30, 162, 126)], INKY); b.rects([(19.4, 30, 22.6, 126), (157.4, 30, 160.6, 126)], WOOD)
    for k in range(7):
        x = -2 + 184 * k / 7; col = MOSS_L if k % 2 else CREAM
        b.poly([(x + (90 - x) * .28, 6), (x + 26.3 + (90 - x - 26.3) * .28, 6), (x + 26.3, 32), (x, 32)], col); b.oval(x + 13, 32, 13, 6, col)
    b.block(50, 0, 130, 8, MOSS, 2)
    b.poly([(76, 142), (90, 135), (104, 142), (104, 154), (90, 168), (76, 154)], INKY); b.poly([(79, 144), (90, 138), (101, 144), (101, 153), (90, 164), (79, 153)], GOLD); b.line([(84, 150), (89, 156), (97, 144)], 3, INKY)
    b.lines([[(24, 38), (48, 46), (72, 40), (110, 40), (134, 46), (156, 38)]], 1.6, INKY)
    b.block(128, 110, 150, 124, PAPER, 1.6)


def patent_office(b):
    """The Patent Office: a green dome, and drawers in place of bricks."""
    x0, x1 = PATENT
    b.rect(x0, PAT_ROOF, x1, G, INKY); b.rect(x0 + 4, PAT_ROOF + 4, x1 - 4, G, SAND)
    for y in _steps(PAT_ROOF + 40, 1130, 44):
        for x in _steps(x0 + 26, x1 - 60, 62):
            b.block(x, y, x + 54, y + 36, SAND_L if (int(x + y) // 7) % 5 else SAND_D, 3); b.rect(x + 14, y + 8, x + 40, y + 18, PAPER); b.rect(x + 22, y + 24, x + 32, y + 27, GOLD_DARK)
    for x in (1690, 2060):
        b.glass(x, 1180, x + 76, 1300, True, (1, 2), MOSS_D)
    b.rect(1850, 1168, 1972, G, INKY); b.block(1856, 1174, 1966, G, MOSS, 4); b.glass(1872, 1190, 1950, 1262, True, (1, 0), MOSS_D); b.oval(1952, 1284, 4, 4, GOLD)
    b.block(x0 + 24, 1112, x1 - 24, 1162, MOSS, 4); b.text("PATENT OFFICE", 1910, 1124, 26, CREAM, MOSS_D)
    b.block(x0 - 10, PAT_ROOF, x1 + 10, PAT_ROOF + 18, SAND_L, 4)
    b.poly([(1800 + 110 - 112 * math.cos(math.pi * k / 24), PAT_ROOF - 2 - 104 * math.sin(math.pi * k / 24)) for k in range(25)], INKY); b.poly([(1910 - 107 * math.cos(math.pi * k / 24), PAT_ROOF - 2 - 99 * math.sin(math.pi * k / 24)) for k in range(25)], MOSS)
    b.lines([[(1910 - 107 * f * math.cos(math.pi * k / 24), PAT_ROOF - 2 - 99 * math.sin(math.pi * k / 24)) for k in range(0, 13)] for f in (.8, .4)], 3, MOSS_L)
    b.rect(1905, 634, 1915, 666, INKY); b.oval(1910, 632, 9, 9, INKY); b.oval(1910, 632, 6.4, 6.4, GOLD)


def hotel(b):
    """The hotel of the Summit. Each floor has a conference on it."""
    x0, x1 = HOTEL
    b.rect(x0, HOT_ROOF, x1, G, INKY); b.rect(x0 + 4, HOT_ROOF + 4, x1 - 4, G, ROSE); b.rects([(x0 + 4, HOT_ROOF + 4, x0 + 30, G), (x1 - 30, HOT_ROOF + 4, x1 - 4, G)], ROSE_D)
    rng = b.c.rand("hotel")
    for y in _steps(HOT_ROOF + 40, 1040, 88):
        b.rect(x0 + 4, y + 66, x1 - 4, y + 74, ROSE_D); b.rect(x0 + 4, y + 64, x1 - 4, y + 67, ROSE_L)
        for x in _steps(x0 + 52, x1 - 90, 84):
            b.glass(x, y, x + 50, y + 54, rng.random() < .7, (1, 0), ROSE_D)
    b.glass(x0 + 50, 1140, x0 + 200, 1320, True, (2, 1), ROSE_D); b.glass(x1 - 200, 1140, x1 - 50, 1320, True, (2, 1), ROSE_D)
    b.rect(2570, 1130, 2750, G, INKY); b.block(2578, 1138, 2742, G, GOLD, 5); b.glass(2590, 1150, 2656, G - 4, True, (0, 0), ROSE_D); b.glass(2664, 1150, 2730, G - 4, True, (0, 0), ROSE_D)
    for k in range(10):
        x = 2510 + 30 * k; b.poly([(x, 1088), (x + 30, 1088), (x + 30 + (k - 4) * 2.4, 1120), (x + (k - 5) * 2.4, 1120)], GOLD if k % 2 else ROSE_D); b.oval(x + 15 + (k - 4.5) * 2.4, 1120, 16, 7, GOLD if k % 2 else ROSE_D)
    b.rect(2504, 1084, 2816, 1090, INKY)
    b.block(2450, 1012, 2870, 1066, NAVY_D, 4); b.text("THE PERPETUAL SUMMIT", 2660, 1028, 22, GOLD_LIGHT)
    b.block(x0 - 12, HOT_ROOF, x1 + 12, HOT_ROOF + 20, SAND_L, 4)


def stair_shaft(b):
    """The hole under the rail: a tiled shaft with its stair, so the street has
    ground behind it and not the city. The hole is 128 wide, from 16: the rest
    is behind the paving."""
    w, h = 160, 128
    b.bricks(0, 0, w, h, (70, 58, 86), course=12, long=24); b.rect(0, 0, w, 8, (48, 38, 62)); b.rect(0, 60, w, 66, MOSS_D)
    steps = [(20 + 20 * i, 30 + 16 * i) for i in range(7)]
    b.poly([(0, 30), *[q for x, y in steps for q in ((x, y), (x + 20, y))], (w, h), (0, h)], INKY)
    treads = [(0 if i == 0 else x, y + 2, x + 18) for i, (x, y) in enumerate(steps)]
    b.rects([(x0, y, x1, h) for x0, y, x1 in treads], (104, 92, 118)); b.rects([(x0, y, x1, y + 3) for x0, y, x1 in treads], (176, 164, 184))
    b.lines([[(24, 6), (136, 96)]], 5, INKY); b.lines([[(24, 6), (136, 96)]], 2.4, MOSS_L)
    b.rects([(x - 1.6, 6 + (x - 24) * .804, x + 1.6, 34 + (x - 24) * .8) for x in (44, 84, 124)], INKY)


def subway(b):
    """The head of the stair to the Write-Off: a rail round a hole."""
    b.rects([(0, 0, 150, 6), (0, 24, 150, 28)], INKY); b.rects([(0, 1.4, 150, 4.4)], MOSS_L); b.rects([(x, 0, x + 6, 60) for x in (0, 48, 96, 144)], INKY); b.rects([(x + 1.6, 1, x + 4.4, 60) for x in (0, 48, 96, 144)], MOSS)


# ---------------------------------------------------------------------------
# The Patent Office and its court
# ---------------------------------------------------------------------------

def drawer_wall(b):
    """One bay, 256 wide, of filed ideas."""
    w, h = 256, 512
    b.rect(0, 0, w, h, WOOD_DARK)
    for y in _steps(8, h - 80, 44):
        for x in _steps(6, w - 40, 62):
            b.block(x, y, x + 56, y + 38, WOOD_LIGHT if (x * 3 + y) % 5 else (188, 132, 88), 3); b.rect(x + 13, y + 8, x + 43, y + 19, PAPER); b.rect(x + 22, y + 26, x + 34, y + 29.4, GOLD)
    b.rect(0, h - 64, w, h, MOSS_D); b.rect(0, h - 68, w, h - 62, GOLD_DARK); b.rects([(x + 8, h - 54, x + 120, h - 14) for x in (0, 128)], MOSS); b.rect(0, h - 8, w, h, INKY)


def court_wall(b):
    """One bay, 256 wide, of the court: green cloth between dark posts."""
    w, h = 256, 512
    b.rect(0, 0, w, h, MOSS); b.rects([(x, 0, x + 26, h) for x in range(26, w, 60)], scale(MOSS, .9)); b.block(0, 0, 24, h, WOOD, 4); b.block(0, 0, w, 22, WOOD_DARK, 4)
    b.rect(24, h - 130, w, h, WOOD); b.rects([(36 + 74 * k, h - 114, 98 + 74 * k, h - 18) for k in range(3)], WOOD_DARK); b.rects([(39 + 74 * k, h - 111, 98 + 74 * k, h - 18) for k in range(3)], scale(WOOD, 1.12)); b.rect(24, h - 136, w, h - 128, GOLD_DARK); b.rect(0, h - 8, w, h, INKY)


def bench(b):
    """The bench of the court. The judge is at lunch; the wig is not."""
    b.block(16, 56, 224, 148, WOOD, 5); b.rects([(30, 72, 110, 134), (130, 72, 210, 134)], WOOD_DARK); b.rects([(34, 76, 110, 134), (134, 76, 210, 134)], scale(WOOD, 1.15)); b.block(0, 44, 240, 58, WOOD_LIGHT, 3)
    b.oval(120, 30, 20, 14, INKY); b.oval(120, 30, 17.4, 11.4, CREAM); b.rects([(100, 30, 106, 46), (134, 30, 140, 46)], CREAM); b.lines([[(108, 26), (132, 26)], [(106, 32), (134, 32)]], 2, STONE_DARK)
    b.line([(170, 40), (196, 22)], 5, INKY); b.line([(170, 40), (194, 24)], 2.4, WOOD_LIGHT); b.poly([(186, 14), (202, 10), (208, 28), (192, 32)], INKY); b.poly([(189, 16.4), (200, 13.4), (204.6, 26.4), (194, 29)], WOOD)
    b.block(40, 34, 76, 44, PAPER, 1.6)


def scales(b, t):
    """The scales over the ring. They swing, and they do not settle."""
    a = .22 * math.sin(math.tau * t)
    b.block(92, 0, 108, 46, GOLD_DARK, 2)
    l, r = (100 - 84 * math.cos(a), 46 - 84 * math.sin(a)), (100 + 84 * math.cos(a), 46 + 84 * math.sin(a))
    b.line([l, r], 8, INKY); b.line([l, r], 4.6, GOLD); b.oval(100, 46, 8, 8, INKY); b.oval(100, 46, 5.4, 5.4, GOLD_LIGHT)
    for (x, y), k in ((l, -1), (r, 1)):
        y2 = y + 56; b.lines([[(x, y), (x - 24, y2)], [(x, y), (x + 24, y2)]], 1.8, INKY)
        b.poly([(x - 30, y2), (x + 30, y2), (x + 18, y2 + 14), (x - 18, y2 + 14)], INKY); b.poly([(x - 27, y2 + 2), (x + 27, y2 + 2), (x + 16, y2 + 11.6), (x - 16, y2 + 11.6)], GOLD)
        if k < 0:
            b.block(x - 14, y2 - 13, x + 12, y2 - 1, PAPER, 1.6)
        else:
            b.ovals([(x - 6, y2 - 5, 6, 6), (x + 6, y2 - 5, 6, 6), (x, y2 - 13, 6, 6)], INKY); b.ovals([(x - 6, y2 - 5, 4.4, 4.4), (x + 6, y2 - 5, 4.4, 4.4), (x, y2 - 13, 4.4, 4.4)], GOLD_LIGHT)


def clerk_window(b):
    """The clerk's counter: a grille, a stamp, an apple, a small train."""
    b.block(6, 78, 194, 116, MOSS, 4); b.rects([(18, 88, 92, 108), (108, 88, 182, 108)], MOSS_D); b.block(0, 70, 200, 82, WOOD_LIGHT, 2.4)
    b.oval(34, 62, 8, 8, INKY); b.oval(34, 62, 6, 6, RED); b.line([(34, 55), (37, 50)], 2, WOOD_DARK)
    b.block(150, 58, 166, 70, WOOD, 1.6); b.oval(158, 54, 6, 5, INKY); b.oval(158, 54, 4.4, 3.6, WOOD_LIGHT)
    b.rects([(172, 64, 190, 67.4), (174, 60.4, 188, 63.6)], PAPER)


def queue_board(b, t):
    """NOW SERVING: a number that goes up, and a very long way to go."""
    b.c.still("board", still_board)
    k = int(t * 12) % 12
    for j, x in enumerate((26, 54, 82)):
        d = (k // 10, k % 10, (k * 7) % 10)[j]
        on = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc", 7: "abc", 8: "abcdefg", 9: "abcdfg"}[d]
        seg = {"a": (3, 0, 17, 3.4), "g": (3, 14, 17, 17.4), "d": (3, 28, 17, 31.4), "f": (0, 3, 3.4, 15), "b": (16.6, 3, 20, 15), "e": (0, 17, 3.4, 29), "c": (16.6, 17, 20, 29)}
        b.rects([(x + s[0], 16 + s[1], x + s[2], 16 + s[3]) for q, s in seg.items() if q in on], DOWN)


def still_board(q):
    b = Pen(q)
    b.block(0, 6, 128, 58, NAVY_D, 3); b.rects([(20, 0, 24, 8), (104, 0, 108, 8)], INKY)


def ring_rail(b):
    """The rail of the ring where a claim is tried."""
    b.rects([(0, 8, 320, 14), (0, 28, 320, 33)], INKY); b.rects([(0, 9.6, 320, 12.4), (0, 29.4, 320, 31.6)], ROSE_L)
    for x in (0, 104, 208, 312):
        b.block(x, 0, x + 8, 48, GOLD, 2)


# ---------------------------------------------------------------------------
# The Perpetual Summit
# ---------------------------------------------------------------------------

def ballroom_wall(b):
    """One bay, 288 wide: navy drapes, gold posts, and a pattern of handshakes
    that is only two circles."""
    w, h = 288, 512
    b.rect(0, 0, w, h, NAVY); b.rects([(x, 0, x + 14, h) for x in range(30, w, 28)], scale(NAVY, 1.18)); b.rect(0, 0, w, 40, GOLD_DARK); b.rect(0, 0, w, 32, GOLD); b.ovals([(x, 40, 24, 16) for x in range(24, w, 48)], ROSE); b.rect(0, 30, w, 40, ROSE_D)
    b.rect(0, h - 96, w, h, ROSE_D); b.rect(0, h - 100, w, h - 94, GOLD); b.block(0, 32, 22, h, GOLD, 4); b.rect(0, h - 8, w, h, INKY)
    b.ovals([(x, h - 50, 15, 15) for x in (78, 98, 206, 226)], GOLD_DARK); b.ovals([(x, h - 50, 11, 11) for x in (78, 98, 206, 226)], ROSE_D)


def stage(b):
    """The stage: a screen, two flags, a lectern."""
    b.block(0, 212, 640, 256, WOOD, 5); b.rects([(x, 226, x + 56, 250) for x in range(12, 620, 72)], WOOD_DARK); b.block(-0, 204, 640, 216, WOOD_LIGHT, 3)
    b.block(150, 0, 490, 176, NAVY_D, 6); b.rect(162, 12, 474, 162, (228, 238, 250)); b.rects([(300, 176, 308, 206), (334, 176, 342, 206)], INKY)
    for x, col in ((60, ROSE), (560, MOSS)):
        # Indoors there is no wind: the cloth hangs down its pole in folds.
        b.rect(x, 40, x + 5, 206, INKY); b.poly([(x + 3, 42), (x + 14, 47), (x + 24, 66), (x + 30, 120), (x + 26, 140), (x + 16, 134), (x + 8, 144), (x + 3, 136)], INKY)
        b.poly([(x + 5, 46), (x + 13, 50), (x + 21, 67), (x + 27, 119), (x + 24, 135), (x + 16, 130), (x + 8, 139), (x + 5, 134)], col)
        b.poly([(x + 11, 52), (x + 14, 54), (x + 17, 128), (x + 13, 132)], scale(col, .68)); b.poly([(x + 20, 72), (x + 22, 74), (x + 26, 122), (x + 23, 131)], scale(col, .68))
        b.poly([(x + 5, 122), (x + 27, 114), (x + 27, 119), (x + 5, 128)], GOLD); b.oval(x + 2.5, 38, 5, 5, GOLD)


def slide(b, t):
    """The slide on the screen. It has one arrow, and each slide has more."""
    w, h = 312, 150
    n = int(t * 4) % 4
    b.rect(0, 0, w, h, (228, 238, 250)); b.rect(14, 12, 150 + 20 * n, 24, NAVY)
    if n == 0:
        b.lines([[(24, 128), (90, 100), (150, 110), (280, 46)]], 9, ROSE); b.poly([(300, 36), (266, 40), (284, 66)], ROSE)
    elif n == 1:
        for k in range(3):
            a = math.tau * k / 3; b.oval(156 + 46 * math.cos(a), 86 + 38 * math.sin(a), 28, 24, INKY); b.oval(156 + 46 * math.cos(a), 86 + 38 * math.sin(a), 25, 21, (ROSE_L, GOLD, MOSS_L)[k])
    elif n == 2:
        for k in range(5):
            b.block(24 + 54 * k, 128 - 18 * k, 64 + 54 * k, 136, (ROSE, GOLD, MOSS, NAVY, ROSE_L)[k], 2)
    else:
        for k in range(6):
            a = math.tau * k / 6; b.line([(156, 86), (156 + 92 * math.cos(a), 86 + 44 * math.sin(a))], 5, NAVY); b.oval(156 + 92 * math.cos(a), 86 + 44 * math.sin(a), 13, 13, GOLD)
        b.oval(156, 86, 24, 24, ROSE)


def lectern(b):
    b.block(8, 16, 56, 58, WOOD, 3); b.poly([(0, 18), (4, 6), (60, 2), (64, 16)], INKY); b.poly([(3, 16), (6, 8.4), (58, 4.6), (61, 14)], WOOD_LIGHT); b.line([(46, 4), (52, -0), (58, 2)], 2, INKY); b.oval(32, 37, 10, 10, GOLD); b.oval(32, 37, 6.4, 6.4, ROSE)


def badge_desk(b):
    """The desk of the badges: HELLO MY NAME IS, and two hundred of them left."""
    b.block(4, 24, 196, 72, ROSE, 4); b.rects([(4, 34, 192, 38), (4, 60, 192, 64)], GOLD); b.block(0, 18, 200, 28, CREAM, 2)
    for k in range(9):
        x = 14 + 20 * k; b.block(x, 8 + (k % 2) * 2, x + 15, 18, PAPER, 1.2); b.rect(x, 8 + (k % 2) * 2, x + 15, 11.4 + (k % 2) * 2, RED if k % 3 else NAVY)


def table(b):
    """A round table for lunch: cloth, a number, glasses, a very small salad."""
    b.poly([(6, 22), (134, 22), (126, 66), (14, 66)], INKY); b.poly([(9, 24), (131, 24), (123, 63), (17, 63)], CREAM); b.polys([[(20 + 28 * k, 63), (24 + 28 * k, 26), (30 + 28 * k, 26), (28 + 28 * k, 63)] for k in range(4)], PAPER_SHADE); b.oval(70, 22, 66, 6, INKY); b.oval(70, 21, 64, 4.6, PAPER)
    b.rect(69, 2, 71, 20, INKY); b.block(60, 0, 80, 12, GOLD, 1.4)
    for x in (28, 104):
        b.oval(x, 18, 13, 3, INKY); b.oval(x, 17.4, 11, 2.2, CREAM); b.ovals([(x - 3, 15.4, 4, 2.6), (x + 3, 15, 4, 2.8)], (96, 170, 90))
    for x in (46, 90):
        b.poly([(x - 4, 6), (x + 4, 6), (x + 2, 14), (x - 2, 14)], INKY); b.poly([(x - 2.8, 8), (x + 2.8, 8), (x + 1.4, 12.6), (x - 1.4, 12.6)], ROSE_L); b.rect(x - .8, 13, x + .8, 19, INKY)


def chandelier(b, t):
    """A chandelier: its lights go round."""
    b.rect(118, 0, 122, 30, INKY); b.poly([(20, 58), (120, 26), (220, 58), (214, 68), (26, 68)], INKY); b.poly([(26, 58), (120, 30), (214, 58), (210, 65), (30, 65)], GOLD); b.poly([(60, 68), (180, 68), (130, 96), (110, 96)], INKY); b.poly([(66, 69), (174, 69), (128, 93), (112, 93)], GOLD_DARK)
    for k in range(9):
        x = 28 + 23 * k; on = (k + int(t * 6)) % 3; b.poly([(x - 5, 68), (x + 5, 68), (x, 86)], INKY); b.poly([(x - 3.4, 69), (x + 3.4, 69), (x, 82)], (255, 244, 196) if on else (238, 190, 100))


PIECES = {
    "business_exchange_front": place((220, 828, 1120, 1344), exchange, px=2.5), "business_exchange_ticker": thing(840, 48, ticker, px=1.5, ink=0, frames=36, frame_ms=110),
    "business_insurance_kiosk": Piece((-8, 0, 188, 176), pen(kiosk), px=4, ink=INK), "business_patent_front": place((1626, 620, 2194, 1344), patent_office, px=2.5),
    "business_hotel_front": place((2316, 444, 3004, 1344), hotel, px=2.5), "business_stair_rail": thing(150, 60, subway), "business_stair_shaft": bay(160, 128, stair_shaft),
    "business_patent_drawers": bay(256, 512, drawer_wall), "business_patent_court_wall": bay(256, 512, court_wall), "business_patent_bench": thing(240, 148, bench),
    "business_patent_scales": Piece((-20, 0, 220, 140), pen(scales), px=2.5, frames=24, frame_ms=100), "business_patent_window": thing(200, 116, clerk_window), "business_patent_queue": thing(128, 60, queue_board, px=3, ink=0, frames=12, frame_ms=900), "business_patent_ring": thing(320, 48, ring_rail, px=3),
    "business_summit_wall": bay(288, 512, ballroom_wall), "business_summit_stage": thing(640, 256, stage, px=2.5), "business_summit_slide": thing(312, 150, slide, px=2, ink=0, frames=4, frame_ms=3200),
    "business_summit_lectern": thing(64, 58, lectern), "business_summit_badges": thing(200, 72, badge_desk), "business_summit_table": thing(140, 66, table), "business_summit_chandelier": thing(240, 98, chandelier, px=3, frames=6, frame_ms=220),
}
# The doors to the street, which open: each is a piece that its room places.
split_door(PIECES, "business_exchange_front", "business_exchange_doors", (DoorLeaf((599, 1040, 671, EX_STEP)), DoorLeaf((671, 1040, 743, EX_STEP), hinge="right")))
split_door(PIECES, "business_patent_front", "business_patent_door", (DoorLeaf((1856, 1174, 1966, G)),))
split_door(PIECES, "business_hotel_front", "business_hotel_doors", (DoorLeaf((2578, 1138, 2660, G)), DoorLeaf((2660, 1138, 2742, G), hinge="right")))
TARGETS = targets(PIECES, PAL)

# The glass lift of the hotel (`platform_looks.ron`).
LIFT_FRAME, LIFT_SPAN, LIFT_TOP = (144, 136), (16., 128.), 108.


def _draw_lift():
    f = K.Frame(LIFT_FRAME)
    a = lambda c: (*c, 255)
    for x in (17, 121):
        f.poly([(x, 14), (x + 6, 14), (x + 6, LIFT_TOP), (x, LIFT_TOP)], a(GOLD))
    f.poly([(12, 4), (132, 4), (132, 15), (12, 15)], a(ROSE)); f.poly([(66, 0), (78, 0), (78, 5), (66, 5)], a(INKY))
    f.poly([(16, LIFT_TOP), (128, LIFT_TOP), (128, LIFT_TOP + 16), (16, LIFT_TOP + 16)], a(ROSE_D)); f.poly([(16, LIFT_TOP), (128, LIFT_TOP), (128, LIFT_TOP + 5), (16, LIFT_TOP + 5)], a(GOLD), body=False)
    return f.finish(width=1.4)


TARGETS["business_summit_lift"] = _publisher("business_summit_lift", "Summit Lift", STILL, LIFT_FRAME, lambda anim, i, n: _draw_lift(), {"top": (72., LIFT_TOP)}, "Scenery", ["prop", "platform", "business"])

__all__ = ["PAL", "PIECES", "TARGETS"]
