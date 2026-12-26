"""Slop Solutions, the most respected corporation of Capital: its campus and
its works (`docs/planning/game/business-dimension.md`; the rooms are
`slop.py` of the Business generator).

The firm makes slop, in quantity, and its customers decide what is good. The
slop has the bands of the Ai Slop creature: violet, orchid, pink and peach.
All slop here flows, so each piece of it has frames.
"""
from __future__ import annotations

from ._business_kit import *  # noqa: F403
from ._business_kit import _steps
from ._district_props import targets
from .art_props import STILL, _publisher
from ..characters import _art_cast_kit as K

VIOLET, ORCHID, PINK, PEACH = (112, 74, 206), (186, 88, 204), (244, 118, 168), (255, 176, 132)
BANDS = (VIOLET, ORCHID, PINK, PEACH)
GLOSS = (255, 228, 236)
DEEP, NIGHT, MIST = (64, 42, 118), (40, 28, 78), (198, 184, 236)
WHITE = (246, 242, 255)

#: The campus: its paving, the tower, the tank farm, the pipe, the fountain.
G = 1344
TOWER, TOWER_TOP = (900, 1700), 384
PODIUM = 1088
TANKS = ((150, 1088), (370, 1024), (590, 1088))
PIPE_Y = 960
FOUNTAIN = (1900, 2320)


def wave(x, t, k=1., n=2, phase=0.):
    return k * math.sin(math.tau * (x + n * t + phase))


def swoosh(b, cx, cy, r):
    """The mark of the firm: a drop that is also an arrow that goes up."""
    b.oval(cx, cy + r * .2, r * 1.02, r, INKY); b.poly([(cx - r * .98, cy), (cx + r * .55, cy - r * 1.75), (cx + r * .98, cy)], INKY)
    b.oval(cx, cy + r * .2, r * .88, r * .86, VIOLET); b.poly([(cx - r * .82, cy), (cx + r * .47, cy - r * 1.48), (cx + r * .82, cy)], VIOLET)
    b.oval(cx + r * .16, cy + r * .28, r * .66, r * .66, ORCHID); b.oval(cx + r * .28, cy + r * .36, r * .46, r * .48, PINK); b.oval(cx + r * .38, cy + r * .44, r * .26, r * .3, PEACH)
    b.oval(cx - r * .4, cy - r * .06, r * .13, r * .22, GLOSS)


def tower(b):
    """The headquarters: twenty storeys of the same office."""
    x0, x1 = TOWER
    b.rect(x0 + 96, TOWER_TOP, x1 - 96, PODIUM, INKY); b.rect(x0 + 100, TOWER_TOP + 4, x1 - 100, PODIUM, DEEP)
    rng = b.c.rand("tower")
    for r, y in enumerate(_steps(TOWER_TOP + 26, PODIUM - 20, 32)):
        cells = [(x, y, x + 32, y + 22) for x in _steps(x0 + 114, x1 - 130, 38)]
        lit = [c for c in cells if rng.random() < .62]
        b.rects(cells, (132, 128, 206)); b.rects([(a + 3, y0, a + 12, y1) for a, y0, _, y1 in cells], (168, 166, 232)); b.rects(lit, (255, 214, 150)); b.rects([(a + 3, y0, a + 12, y1) for a, y0, _, y1 in lit], (255, 236, 196))
    b.rects([(x0 + 100, TOWER_TOP + 4, x0 + 108, PODIUM), (x1 - 108, TOWER_TOP + 4, x1 - 100, PODIUM)], MIST)
    # The mark hangs over eight storeys.
    b.oval(1300, 640, 116, 116, INKY); b.oval(1300, 640, 111, 111, WHITE); swoosh(b, 1300, 660, 66)
    b.block(x0 + 84, TOWER_TOP - 12, x1 - 84, TOWER_TOP + 8, MIST, 4)
    b.rect(1296, 300, 1304, TOWER_TOP - 10, INKY); b.oval(1300, 298, 7, 7, INKY); b.oval(1300, 298, 5, 5, PINK)
    # The podium, with its doors, and its name on the edge of the roof.
    b.rect(x0, PODIUM, x1, G, INKY); b.rect(x0 + 4, PODIUM + 4, x1 - 4, G, (92, 66, 160))
    for x in (930, 1040, 1440, 1550):
        b.glass(x, 1200, x + 92, 1316, True, (1, 1), NIGHT)
    b.rects([(x, 1186, x + 12, G) for x in (914, 1146, 1424, 1674)], MIST); b.rects([(x + 9, 1186, x + 12, G) for x in (914, 1146, 1424, 1674)], (150, 134, 200))
    b.block(1190, 1196, 1410, G, WHITE, 5); b.rect(1206, 1212, 1394, G, NIGHT)
    for x in (1212, 1306):
        b.glass(x, 1222, x + 82, G - 4, True, (0, 0), NIGHT); b.rect(x + (70 if x < 1300 else 6), 1274, x + (76 if x < 1300 else 12), 1306, GOLD_LIGHT)
    b.block(x0 + 10, 1112, x1 - 10, 1176, WHITE, 5); b.text("SLOP SOLUTIONS", 1300, 1126, 36, VIOLET, PINK)
    b.block(x0 - 12, PODIUM, x1 + 12, PODIUM + 16, MIST, 4)
    b.block(1176, 1184, 1424, 1200, PINK, 3)


def tanks(b):
    """The tank farm. A person can stand on each lid."""
    for n, (x, top) in enumerate(TANKS):
        b.rect(x - 3, top + 6, x + 183, G, INKY); b.rect(x, top + 8, x + 180, G, WHITE)
        b.rect(x + 128, top + 8, x + 180, G, MIST); b.rect(x + 160, top + 8, x + 180, G, (160, 146, 208)); b.rect(x + 12, top + 24, x + 24, G - 12, (255, 255, 255))
        b.rects([(x, y, x + 180, y + 4) for y in (top + 60, G - 70)], (160, 146, 208))
        b.rect(x, G - 40, x + 180, G - 14, BANDS[n]); swoosh(b, x + 90, top + 128, 34)
        b.block(x - 8, top, x + 188, top + 14, MIST, 3)
        b.lines([[(x + 150, top + 14), (x + 150, G)], [(x + 166, top + 14), (x + 166, G)]], 2.4, INKY); b.rects([(x + 150, y, x + 166, y + 2.4) for y in range(top + 26, G, 14)], INKY)
    b.rects([(x, 1280, x + 40, 1292) for x in (330, 550)], INKY); b.rects([(x, 1282, x + 40, 1290) for x in (330, 550)], ORCHID)


def pipe(b):
    """The main from the tanks to the tower: the high road of the campus."""
    for x in (330, 790):
        b.block(x, PIPE_Y + 34, x + 20, G, STEEL_DARK, 4)
    b.rect(240, PIPE_Y - 3, 1010, PIPE_Y + 38, INKY); b.rect(240, PIPE_Y, 1010, PIPE_Y + 35, ORCHID); b.rect(240, PIPE_Y + 24, 1010, PIPE_Y + 35, VIOLET); b.rect(240, PIPE_Y + 4, 1010, PIPE_Y + 10, PINK)
    for x in range(260, 1000, 104):
        b.block(x, PIPE_Y - 2, x + 16, PIPE_Y + 38, MIST, 3)
    b.rect(446, PIPE_Y + 34, 480, 1024, INKY); b.rect(449, PIPE_Y + 34, 477, 1024, ORCHID); b.rect(468, PIPE_Y + 34, 477, 1024, VIOLET)


def fall(b, x0, x1, y0, y1, t, wob=5.):
    """Slop that falls: four bands, and lumps that go down in them."""
    n, w = len(BANDS), x1 - x0
    ys = _steps(y0, y1, 12) + [y1]
    edge = lambda k, y: x0 + w * k / n + (wave(y / 150, -t, wob, 2, k * .23) if 0 < k < n else wave(y / 110, -t, wob * .5, 2, k * .4))
    b.poly([(edge(0, y) - 2.6, y) for y in ys] + [(edge(n, y) + 2.6, y) for y in reversed(ys)], INKY)
    for k, col in enumerate(BANDS):
        b.poly([(edge(k, y), y) for y in ys] + [(edge(k + 1, y), y) for y in reversed(ys)], col)
    # The lumps go the full way in one loop, so the last frame meets the first.
    count = max(3, int((y1 - y0) / 60))
    for j in range(count):
        y = y0 + (y1 - y0) * ((j / count + t) % 1.)
        if y0 + 10 < y < y1 - 10:
            b.oval(x0 + w * (.2 + .15 * ((j * 7) % 5)), y, w * .06, 11, GLOSS)


def pool(b, x0, x1, top, foot, t):
    """A surface of slop: bands that roll, and bubbles that come up."""
    xs = _steps(x0, x1, 10) + [x1]
    level = lambda x, k: top + 7 + (foot - top - 7) * k / 4 + wave((x - x0) / 160, t, 4.5 if k == 0 else 7, 1 if k % 2 == 0 else -1, k * .31)
    b.poly([(x, level(x, 0) - 2.6) for x in xs] + [(x1, foot), (x0, foot)], INKY)
    for k, col in enumerate(reversed(BANDS)):
        b.poly([(x, level(x, k)) for x in xs] + [(x1, foot), (x0, foot)], col)
    b.lines([[(x, level(x, 0) + 4), (x + 22, level(x + 22, 0) + 4)] for x in range(int(x0) + 14, int(x1) - 30, 78)], 3, GLOSS)
    for j in range(int((x1 - x0) // 70)):
        u = (t + j * .37) % 1.
        x, r = x0 + 34 + 70 * j, 7 * min(1, u * 2.2)
        if u < .8:
            y = level(x, 0); b.oval(x, y, r + 1.8, r + 1.8, INKY); b.oval(x, y, r, r, PINK); b.oval(x - r * .3, y - r * .4, r * .3, r * .3, GLOSS)


def fountain(b, t):
    """A fountain. Other firms have water."""
    def basin(q):
        q.poly([(10, 128), (410, 128), (384, 172), (36, 172)], INKY); q.poly([(14, 131), (406, 131), (381, 169), (39, 169)], MIST); q.poly([(14, 131), (406, 131), (401, 140), (19, 140)], WHITE)
        q.block(186, 60, 234, 130, MIST, 4); q.oval(210, 62, 74, 12, INKY); q.oval(210, 60, 70, 9, WHITE)
    b.c.still("basin", lambda q: basin(Pen(q)))
    for s in (-1, 1):
        for j, (r, h) in enumerate(((52, 48), (112, 40))):
            pts = [(210 + s * r * u, 56 - h * 4 * u * (1 - u) + (10 if j == 0 else 72) * u * u) for u in [i / 14 for i in range(15)]]
            b.line(pts, 15 - 2 * j, INKY); b.line(pts, 10.5 - 2 * j, BANDS[1 + j])
            for q in range(3):
                u = ((q / 3 + t * 2 / 3 * 1.5) % 1.) * .96
                b.oval(210 + s * r * u, 56 - h * 4 * u * (1 - u) + (10 if j == 0 else 72) * u * u, 3.4, 2.6, GLOSS)
    pool(b, 26, 394, 112, 134, t)


def lorry(b):
    """A tanker of the firm: DELIVERING QUANTITY."""
    b.rect(60, 34, 292, 104, INKY); b.oval(62, 69, 30, 35, INKY); b.oval(290, 69, 26, 35, INKY)
    b.rect(62, 37, 290, 101, WHITE); b.oval(62, 69, 27, 32, WHITE); b.oval(290, 69, 23, 32, MIST); b.rect(62, 82, 290, 101, MIST); b.rect(62, 60, 290, 72, PINK); b.rect(62, 72, 290, 79, ORCHID); swoosh(b, 176, 66, 19)
    b.poly([(322, 46), (366, 46), (386, 78), (386, 116), (322, 116)], INKY); b.poly([(325, 49), (364, 49), (383, 79), (383, 113), (325, 113)], VIOLET); b.poly([(340, 55), (361, 55), (374, 78), (340, 78)], (164, 194, 222))
    b.rect(36, 104, 388, 116, INKY); b.rect(376, 92, 386, 101, LAMP)
    for x in (76, 112, 246, 282, 356):
        b.oval(x, 120, 17, 17, INKY); b.oval(x, 120, 8, 8, STEEL_LIGHT)


# ---------------------------------------------------------------------------
# The works
# ---------------------------------------------------------------------------

def hall_wall(b):
    """One bay of the atrium: white panels, a violet stripe, a tall light."""
    w, h = 304, 460
    b.rect(0, 0, w, h, WHITE); b.rects([(x, 0, x + 2, h) for x in (0, 152)], MIST); b.rects([(0, y, w, y + 2) for y in (110, 230, 350)], MIST)
    b.rect(0, 384, w, 402, VIOLET); b.rect(0, 402, w, 408, PINK); b.rect(0, h - 12, w, h, NIGHT)
    b.block(60, 60, 92, 330, (255, 236, 196), 3); b.block(212, 60, 244, 330, (255, 236, 196), 3); b.rect(0, 0, w, 14, DEEP); b.rect(0, 14, w, 17, INKY)


def works_wall(b):
    """One bay of the works: violet plates, bolts, a dark window."""
    w, h = 320, 448
    b.rect(0, 0, w, h, (78, 58, 128)); b.rects([(4, 4, 156, 216), (164, 4, 316, 216), (4, 228, 156, 440), (164, 228, 316, 440)], (90, 68, 146))
    b.rects([(4, 4, 156, 8), (164, 4, 316, 8), (4, 228, 156, 232), (164, 228, 316, 232)], (118, 94, 178))
    b.ovals([(x, y, 2.6, 2.6) for x in (14, 146, 174, 306) for y in (18, 206, 242, 430)], INKY); b.block(0, 214, w, 230, (60, 42, 104), 3)


def vat(b):
    """A vat of 1,000 tonnes. Its slop is a piece of its own."""
    b.poly([(0, 40), (300, 40), (276, 296), (24, 296)], INKY); b.poly([(4, 43), (296, 43), (273, 293), (27, 293)], MIST); b.poly([(210, 43), (296, 43), (273, 293), (204, 293)], (160, 146, 208)); b.poly([(18, 56), (32, 56), (46, 282), (36, 282)], WHITE)
    b.rects([(10, y, 290, y + 9) for y in (110, 220)], DEEP); b.ovals([(x, y + 4.5, 2.4, 2.4) for y in (110, 220) for x in range(24, 290, 24)], MIST)
    b.block(-6, 34, 306, 50, WHITE, 3); b.oval(150, 168, 38, 38, INKY); b.oval(150, 168, 35, 35, WHITE); swoosh(b, 150, 174, 20)
    b.rects([(40, 296, 62, 320), (238, 296, 260, 320)], INKY); b.rects([(43, 296, 59, 318), (241, 296, 257, 318)], STEEL)


def vat_slop(b, t):
    pool(b, 6, 294, 0, 40, t)


def slop_fall(b, t):
    fall(b, 12, 76, 0, 320, t)


def spout(b):
    b.rect(12, 0, 88, 44, INKY); b.rect(16, 0, 84, 40, MIST); b.rect(64, 0, 84, 40, (160, 146, 208)); b.block(4, 34, 96, 52, WHITE, 3)


def pool_front(b, t):
    pool(b, 0, 320, 0, 64, t)


def heap(b, t):
    """The output. It is delivered to the consumer, who evaluates it."""
    xs = _steps(0, 420, 12) + [420]
    hill = lambda x, k: 200 - (182 - 24 * k) * (1 - abs((x - 214) / 214) ** 1.8) * (1 if k == 0 else 1 - .17 * k) + wave(x / 130, t, 3., 1, k * .27)
    b.poly([(x, hill(x, 0) - 2.8) for x in xs] + [(420, 200), (0, 200)], INKY)
    for k, col in enumerate(BANDS):
        b.poly([(x, min(200, hill(x, k))) for x in xs] + [(420, 200), (0, 200)], col)
    # What is in it: six fingers, a page of nothing, a tick, a face that is almost one.
    dy = wave(0, t, 2.)
    b.block(120, 118 + dy, 164, 172 + dy, PAPER, 2); b.lines([[(127, 130 + 9 * j + dy), (127 + (30, 24, 31, 16)[j], 130 + 9 * j + dy)] for j in range(4)], 3, STEEL)
    for j in range(6):
        x = 238 + 8.6 * j; b.line([(258 + (j - 2.5) * 5, 96 - dy), (x, 64 - abs(j - 2.5) * -3 - dy)], 10, INKY); b.line([(258 + (j - 2.5) * 5, 96 - dy), (x, 64 + abs(j - 2.5) * 3 - dy)], 6.4, (250, 200, 170))
    b.oval(258, 100 - dy, 20, 14, INKY); b.oval(258, 101 - dy, 17, 12, (250, 200, 170)); b.poly([(230, 104 - dy), (288, 104 - dy), (300, 124 - dy), (220, 124 - dy)], ORCHID)
    b.oval(330, 158 + dy, 15, 12, INKY); b.oval(330, 158 + dy, 12, 9.4, WHITE); b.oval(334, 159 + dy, 4.6, 5.4, INKY); b.oval(66, 172 - dy, 10, 13, INKY); b.oval(66, 172 - dy, 7.6, 10.6, WHITE); b.oval(63, 168 - dy, 3.6, 4, INKY)


def reception(b):
    b.block(4, 22, 236, 84, WHITE, 4); b.rects([(4, 54, 232, 62)], PINK); b.rects([(4, 62, 232, 66)], ORCHID); b.block(0, 16, 240, 25, DEEP, 2); swoosh(b, 120, 43, 9)
    b.block(26, 0, 60, 16, NIGHT, 2); b.rect(30, 3, 55, 12, PEACH); b.block(180, 6, 206, 16, MIST, 2)


def metrics(b, t):
    """OUTPUT goes up. The other needle has not moved since the day it was put in."""
    def board(q):
        q.block(0, 0, 340, 190, NIGHT, 5); q.rect(10, 10, 326, 36, VIOLET); q.text("OUTPUT", 168, 15, 16, WHITE)
        q.lines([[(26, 170), (222, 170)], [(26, 50), (26, 170)]], 3, MIST); q.lines([[(28, y), (222, y)] for y in (80, 110, 140)], 1.2, DEEP)
        q.oval(280, 124, 42, 42, INKY); q.oval(280, 124, 38, 38, WHITE); q.rect(238, 126, 322, 168, NIGHT); q.text("GOOD", 280, 140, 13, MIST); q.line([(280, 124), (250, 118)], 4, RED); q.oval(280, 124, 5, 5, INKY)
    b.c.still("board", lambda q: board(Pen(q)))
    for j in range(8):
        h = 18 + 11.5 * j + 6 * math.sin(math.tau * (t * 2 + j * .19)); b.rect(34 + 23 * j, 168 - h, 50 + 23 * j, 168, BANDS[j % 4])
    # The digits of the tonnes: the last ones are too fast to read.
    for j in range(7):
        x = 240 + 12 * j; b.rect(x, 50, x + 10, 70, INKY); k = int(t * 24 * (1 if j == 6 else .5 if j == 5 else 0) + j * 3) % 4; b.rects([(x + 2.4, 53 + 4 * i, x + 7.6, 55.4 + 4 * i) for i in range(4) if i != k], PEACH)


def belt(b, t):
    """The line of evaluation: what comes along goes on. Nobody stands here."""
    def bed(q):
        q.rect(0, 40, 480, 62, INKY); q.rect(2, 42, 478, 60, STEEL_DARK); q.rects([(x, 62, x + 14, 104) for x in (30, 226, 430)], INKY); q.rects([(x + 3, 62, x + 11, 102) for x in (30, 226, 430)], STEEL)
    b.c.still("bed", lambda q: bed(Pen(q)))
    a = math.tau * t * 2
    for x in range(14, 480, 32):
        b.oval(x, 51, 7, 7, STEEL_LIGHT); b.line([(x - 5 * math.cos(a), 51 - 5 * math.sin(a)), (x + 5 * math.cos(a), 51 + 5 * math.sin(a))], 2, INKY)
    b.rect(0, 36, 480, 42, INKY); b.rects([((x + 120 * t) % 480, 37.6, (x + 120 * t) % 480 + 12, 40.4) for x in range(0, 480, 24)], STEEL)
    for j in range(4):
        x = (120 * j + 120 * t) % 480; col = BANDS[j % 4] if False else (ORCHID, PINK, ORCHID, PINK)[0]
        for x in (x, x - 480):
            b.poly([(x + 4, 37), (x + 8, 20), (x + 22, 8), (x + 40, 12), (x + 50, 26), (x + 56, 37)], INKY); b.poly([(x + 7, 36), (x + 11, 21), (x + 23, 11), (x + 38, 15), (x + 47, 27), (x + 52, 36)], col); b.poly([(x + 24, 36), (x + 28, 24), (x + 40, 24), (x + 47, 30), (x + 51, 36)], PINK); b.oval(x + 19, 19, 3, 4, GLOSS)


def manager_office(b):
    """The office of the assistant regional manager. The chair has its wrap on."""
    w, h = 360, 176
    b.rect(0, 0, w, h, (108, 84, 164)); b.rect(0, 118, w, h, DEEP); b.rect(0, 112, w, 118, PEACH); b.rect(0, h - 6, w, h, INKY)
    b.glass(214, 26, 336, 96, True, (2, 0), NIGHT); b.block(24, 26, 108, 88, WHITE, 3); b.lines([[(36, 74), (54, 62), (70, 66), (94, 40)]], 4, PINK); b.poly([(98, 36), (96, 50), (84, 40)], PINK)
    b.block(142, 16, 192, 46, GOLD, 2.4); b.rects([(150, 24, 184, 27), (154, 32, 180, 35)], WOOD_DARK)
    b.rect(196, 74, 226, 130, INKY); b.rect(199, 77, 223, 130, (150, 190, 220)); b.rects([(203, 80, 206, 126), (214, 80, 216, 126)], (214, 238, 248)); b.rect(208, 130, 214, 160, INKY); b.line([(194, 164), (211, 156), (228, 164)], 4, INKY)


def manager_desk(b):
    b.block(0, 14, 170, 24, WOOD_LIGHT, 2); b.block(8, 24, 162, 64, WOOD, 3); b.rects([(20, 32, 76, 56), (92, 32, 148, 56)], WOOD_DARK)
    b.block(58, 4, 112, 14, GOLD, 1.6); b.rects([(66, 7.6, 104, 10.6)], WOOD_DARK); b.block(18, 8, 44, 14, PAPER, 1.4)


PIECES = {
    "business_slop_tower": place((884, 288, 1716, 1344), tower, px=2), "business_slop_tanks": place((138, 1012, 784, 1344), tanks, px=2.5), "business_slop_pipe": place((236, 952, 1014, 1344), pipe, px=2.5),
    "business_slop_fountain": thing(420, 176, fountain, px=2, ink=0, frames=20, frame_ms=90), "business_slop_lorry": thing(396, 138, lorry),
    "business_slop_hall_wall": thing(304, 460, hall_wall, px=2, ink=0), "business_slop_works_wall": thing(320, 448, works_wall, px=2, ink=0),
    "business_slop_vat": Piece((-8, 0, 308, 320), pen(vat), px=3, ink=INK), "business_slop_vat_slop": thing(300, 44, vat_slop, px=2, ink=0, frames=20, frame_ms=90),
    "business_slop_fall": thing(88, 320, slop_fall, px=2, ink=0, frames=20, frame_ms=70), "business_slop_spout": thing(100, 54, spout),
    "business_slop_pool": thing(320, 64, pool_front, px=2, ink=0, frames=20, frame_ms=90), "business_slop_heap": thing(420, 200, heap, px=2, ink=0, frames=20, frame_ms=110),
    "business_slop_reception": thing(240, 84, reception), "business_slop_metrics": thing(340, 190, metrics, px=2, ink=0, frames=24, frame_ms=90),
    "business_slop_belt": thing(480, 104, belt, px=2, ink=0, frames=20, frame_ms=80), "business_slop_office": thing(360, 176, manager_office, px=3), "business_slop_office_desk": thing(170, 64, manager_desk),
}
TARGETS = targets(PIECES, PAL)

# A skip on a rail, for the works (`platform_looks.ron`).
SKIP_FRAME, SKIP_SPAN, SKIP_TOP = (176, 128), (16., 160.), 76.


def _draw_skip():
    f = K.Frame(SKIP_FRAME)
    a = lambda c: (*c, 255)
    for x in (30, 146):
        f.ink([(x, 6), (x, SKIP_TOP)], 4., a(STEEL_DARK)); f.poly([(x - 10, 0), (x + 10, 0), (x + 10, 12), (x - 10, 12)], a(MIST))
    f.poly([(20, SKIP_TOP + 8), (156, SKIP_TOP + 8), (138, 122), (38, 122)], a(ORCHID)); f.poly([(96, SKIP_TOP + 8), (156, SKIP_TOP + 8), (138, 122), (92, 122)], a(VIOLET), body=False)
    f.poly([(16, SKIP_TOP), (160, SKIP_TOP), (160, SKIP_TOP + 10), (16, SKIP_TOP + 10)], a(WHITE)); f.poly([(16, SKIP_TOP + 7), (160, SKIP_TOP + 7), (160, SKIP_TOP + 10), (16, SKIP_TOP + 10)], a(MIST), body=False)
    return f.finish(width=1.4)


TARGETS["business_slop_skip"] = _publisher("business_slop_skip", "Slop Skip", STILL, SKIP_FRAME, lambda anim, i, n: _draw_skip(), {"top": (88., SKIP_TOP)}, "Scenery", ["prop", "platform", "business"])

__all__ = ["PAL", "PIECES", "TARGETS"]
