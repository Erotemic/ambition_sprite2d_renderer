"""The trading floor of the Exchange, and the Loop, where four firms of
consultants consult for each other (`docs/planning/game/business-dimension.md`;
the rooms are `floors.py` of the Business generator).
"""
from __future__ import annotations

from ._business_kit import *  # noqa: F403
from ._business_kit import _steps
from ._district_props import targets
from .art_props import STILL, _publisher
from .business_exchange_props import DOWN, NAVY, NAVY_D, SAND, SAND_D, SAND_L, UP, pillar
from ..characters import _art_cast_kit as K

#: The colours of the four firms, in the order in which they consult.
FIRMS = ((198, 83, 63), (217, 154, 46), (63, 138, 106), (74, 98, 176))


def hall(b):
    """One bay, 320 wide, of the trading hall: marble, a pillar, a gallery."""
    w, h = 320, 544
    b.rect(0, 0, w, h, SAND); b.rects([(x, 0, x + 2, h) for x in range(40, w, 40)], SAND_D, .5); b.rects([(0, y, w, y + 2) for y in range(34, h, 68)], SAND_D, .5)
    # A tall window with a round head, open on the city.
    def head(wide, high):
        return [(160 - wide * math.cos(math.pi * k / 24), 62 - high * math.sin(math.pi * k / 24)) for k in range(25)]
    b.poly(head(58, 46), INKY); b.poly(head(56, 44), WOOD_DARK); b.opening(108, 66, 212, 250, (1, 2), WOOD_DARK)
    b.poly(head(52, 38), INKY); b.c.cut(b.c.mask(lambda p: p.poly(head(50, 36)))); b.rect(159.2, 24, 160.8, 60, INKY)
    b.rect(0, h - 120, w, h, (112, 72, 66)); b.rects([(x + 10, h - 104, x + 70, h - 18) for x in (0, 80, 160, 240)], (86, 52, 54)); b.rect(0, h - 126, w, h - 118, GOLD); b.rect(0, h - 8, w, h, INKY)
    pillar(b, 0, 20, h - 8, 44); pillar(b, w, 20, h - 8, 44); b.block(0, 0, w, 22, SAND_L, 4)


def wall_of_prices(b, t):
    """The board: columns of marks that turn over, and one line that goes up,
    or down, and always comes back to where it was."""
    w, h = 720, 210
    def frame(q):
        q.block(0, 0, w, h, (24, 30, 58), 6); q.rects([(14 + 88 * k, 16, 94 + 88 * k, h - 18) for k in range(4)], (16, 20, 42)); q.rect(376, 16, w - 18, h - 18, (16, 20, 42)); q.rects([(376, y, w - 18, y + 1.6) for y in range(50, h - 20, 34)], (44, 54, 92))
    b.c.still("frame", lambda q: frame(Pen(q)))
    step = int(t * 24)
    for k in range(4):
        for r in range(8):
            v = (r * 7 + k * 5 + (step // (2 + (r + k) % 3)) * (2 + (r + k) % 3)) % 24
            v = (r * 7 + k * 5 + v) % 11; up = (v * 3 + r) % 5 > 1; y = 24 + 20 * r
            b.rects([(22 + 88 * k + 10 * i, y + (v * (i + 2)) % 5, 29 + 88 * k + 10 * i, y + 12) for i in range(4)], (178, 192, 226))
            b.poly([(68 + 88 * k, y + 12), (84 + 88 * k, y + 12), (76 + 88 * k, y)] if up else [(68 + 88 * k, y), (84 + 88 * k, y), (76 + 88 * k, y + 12)], UP if up else DOWN)
    f = lambda x: 104 - 34 * math.sin(math.tau * (x / 326 + t)) - 18 * math.sin(math.tau * (2 * x / 326 + 2 * t) + 1.) - 9 * math.sin(math.tau * (5 * x / 326 + 3 * t))
    pts = [(376 + x, f(x)) for x in range(0, 324, 6)]
    b.line(pts, 7, (60, 40, 30)); b.line(pts, 4, GOLD_LIGHT); b.oval(pts[-1][0], pts[-1][1], 7, 7, GOLD)


def pit(b):
    """The pit: steps down to where the shouting is, with telephones."""
    for n in range(3):
        x, y = 60 * n, 48 * n
        b.block(x, y, 560 - x, y + 48 if n < 2 else 144, (150 - 16 * n, 96 - 10 * n, 74 - 6 * n), 4); b.rect(x + 6, y + 14, 554 - x, y + 18, GOLD_DARK)
        for k in range(4 - n):
            px = x + 60 + k * ((440 - 2 * x) / max(1, 3 - n)); b.block(px - 11, y + 22, px + 11, y + 42, INKY, 1); b.block(px - 9, y + 24, px + 9, y + 40, RED if (k + n) % 2 else (70, 120, 110), 2); b.oval(px, y + 34, 4, 4, CREAM)


def bell(b, t):
    """The bell that opens the day. The day has been open for some time."""
    a = .30 * math.sin(math.tau * t)
    b.block(8, 0, 112, 12, WOOD_DARK, 2); b.rects([(12, 12, 20, 120), (100, 12, 108, 120)], INKY); b.rects([(14, 12, 18, 120), (102, 12, 106, 120)], WOOD)
    q = lambda x, y: (60 + x * math.cos(a) - y * math.sin(a), 12 + x * math.sin(a) + y * math.cos(a))
    c = q(18 * math.sin(math.tau * t - .8) * -.6, 74); b.line([q(0, 30), c], 4, INKY); b.oval(*c, 7, 7, INKY); b.oval(*c, 5, 5, GOLD_DARK)
    shape = [(-8, 4), (8, 4), (17, 16), (20, 42), (32, 62), (-32, 62), (-20, 42), (-17, 16)]
    b.poly([q(x * 1.07, y * 1.03 - 1) for x, y in shape], INKY); b.poly([q(x, y) for x, y in shape], GOLD); b.poly([q(x, y) for x, y in ((6, 6), (15, 17), (18, 42), (30, 60), (16, 60), (9, 40))], GOLD_DARK); b.poly([q(x, y) for x, y in ((-12, 16), (-6, 14), (-9, 44), (-15, 46))], GOLD_LIGHT)
    b.block(0, 118, 120, 130, WOOD, 2)


def slips(b):
    """A floor of torn slips: yesterday."""
    rng = b.c.rand("slips")
    for col in (PAPER, CREAM, (246, 206, 196), (206, 226, 220)):
        for _ in range(26):
            x, y, a = rng.uniform(8, 312), rng.uniform(8, 18), rng.uniform(-.5, .5); b.poly([(x + p * math.cos(a) - q * math.sin(a), y + p * math.sin(a) + q * math.cos(a)) for p, q in ((-6, -1.7), (6, -1.7), (6, 1.7), (-6, 1.7))], col)


# ---------------------------------------------------------------------------
# The Loop
# ---------------------------------------------------------------------------

def loop_wall(b):
    """One bay, 256 wide: pale boards and a rail that goes all the way round."""
    w, h = 256, 384
    b.rect(0, 0, w, h, (234, 226, 214)); b.rects([(x, 0, x + 2, h) for x in range(0, w, 64)], (206, 194, 180)); b.rect(0, h - 90, w, h, (120, 104, 112)); b.rects([(x + 8, h - 76, x + 56, h - 16) for x in range(0, w, 64)], (98, 84, 94)); b.rect(0, h - 96, w, h - 88, GOLD); b.rect(0, h - 8, w, h, INKY); b.block(0, 0, w, 14, (120, 104, 112), 3)
    b.opening(76, 70, 180, 170, (1, 1), (98, 84, 94))


def ring(b, t):
    """The mark in the middle of the house: four arrows, each of which gives to
    the next. It turns, and nothing goes in or comes out."""
    c = 150
    b.oval(c, c, 146, 146, INKY); b.oval(c, c, 141, 141, (250, 246, 238)); b.oval(c, c, 62, 62, INKY); b.oval(c, c, 57, 57, (234, 226, 214))
    for k, col in enumerate(FIRMS):
        a0 = math.tau * (k + 4 * t) / 4
        arc = [a0 + (math.tau / 4 - .42) * j / 12 for j in range(13)]
        p = lambda r, a: (c + r * math.cos(a), c + r * math.sin(a))
        body = [p(118, a) for a in arc] + [p(82, a) for a in reversed(arc)]; tip = [p(132, arc[-1] - .02), p(100, arc[-1] + .36), p(68, arc[-1] - .02)]
        b.poly([p(121.5, a) for a in arc] + [p(78.5, a) for a in reversed(arc)], INKY); b.poly([p(137, arc[-1] - .05), p(100, arc[-1] + .41), p(63, arc[-1] - .05)], INKY); b.poly(body, col); b.poly(tip, col)
        b.line([p(112, a) for a in arc[1:]], 3, mix(col, (255, 250, 235), .5))
    b.block(c - 26, c - 17, c + 26, c + 19, PAPER, 2); b.lines([[(c - 18, c - 8 + 8 * j), (c + (18, 10, 16)[j], c - 8 + 8 * j)] for j in range(3)], 2.6, STEEL)


def loop_desk(col):
    def draw(b):
        b.block(0, 28, 150, 38, WOOD_LIGHT, 2); b.block(8, 38, 142, 76, col, 4); b.rects([(18, 46, 132, 50)], CREAM); b.poly([(64, 56), (82, 56), (82, 52), (94, 61), (82, 70), (82, 66), (64, 66)], CREAM)
        b.block(98, 2, 138, 26, (52, 46, 60), 2); b.rect(101, 5, 135, 21, mix(col, (255, 255, 255), .6)); b.rect(115, 26, 121, 29, INKY)
        for k in range(5):
            b.rect(14 + (k % 2) * 2, 24 - 5 * k, 46 + (k % 2) * 2, 28 - 5 * k, INKY); b.rect(15 + (k % 2) * 2, 24.6 - 5 * k, 45 + (k % 2) * 2, 27.6 - 5 * k, PAPER if k % 2 else mix(col, (255, 255, 255), .55))
    return draw


PIECES = {
    "business_floor_hall": thing(320, 544, hall, px=2, ink=0), "business_floor_board": thing(720, 210, wall_of_prices, px=1.5, ink=0, frames=24, frame_ms=140), "business_floor_pit": thing(560, 144, pit, px=3),
    "business_floor_bell": thing(120, 130, bell, px=3, frames=24, frame_ms=70), "business_floor_slips": thing(320, 22, slips, px=3),
    "business_loop_wall": thing(256, 384, loop_wall, px=2, ink=0), "business_loop_ring": thing(300, 300, ring, px=2, ink=0, frames=24, frame_ms=160),
    **{f"business_loop_desk_{k + 1}": thing(150, 76, loop_desk(col)) for k, col in enumerate(FIRMS)},
}
TARGETS = targets(PIECES, PAL)

# The tray that carries the report round the Loop (`platform_looks.ron`).
TRAY_FRAME, TRAY_SPAN, TRAY_TOP = (128, 64), (12., 116.), 26.


def _draw_tray():
    f = K.Frame(TRAY_FRAME)
    a = lambda c: (*c, 255)
    f.poly([(12, TRAY_TOP), (116, TRAY_TOP), (108, TRAY_TOP + 16), (20, TRAY_TOP + 16)], a((120, 104, 112))); f.poly([(12, TRAY_TOP), (116, TRAY_TOP), (116, TRAY_TOP + 5), (12, TRAY_TOP + 5)], a(GOLD), body=False)
    for k, col in enumerate(FIRMS):
        f.poly([(26 + 20 * k, TRAY_TOP + 18), (42 + 20 * k, TRAY_TOP + 18), (40 + 20 * k, TRAY_TOP + 32), (28 + 20 * k, TRAY_TOP + 32)], a(col))
    return f.finish(width=1.4)


TARGETS["business_loop_tray"] = _publisher("business_loop_tray", "Loop Tray", STILL, TRAY_FRAME, lambda anim, i, n: _draw_tray(), {"top": (64., TRAY_TOP)}, "Scenery", ["prop", "platform", "business"])

__all__ = ["PAL", "PIECES", "TARGETS"]
