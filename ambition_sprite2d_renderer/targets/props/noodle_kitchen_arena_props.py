"""Draw the Kitchen Arena of Brothlehem: the hall, its gallery and its stove,
and the parts that move in a contest (`rhai/kitchen_arena.rhai`).

The coordinates are the room's (`noodle_village/make_specs.py`,
``kitchen_arena``). The colours are those of the curry house next door, with
the red and the gold of a stage.
"""

import math

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box

W, H = 1360, 672
FLOOR = 592
#: The gallery where the metal cooks sit, and the steps up to it.
GALLERY = (496, 1080, FLOOR - 288)
STEPS = ((312, 392, FLOOR - 72), (368, 448, FLOOR - 144), (416, 496, FLOOR - 216),
         (1184, 1264, FLOOR - 72), (1128, 1208, FLOOR - 144), (1080, 1160, FLOOR - 216))
DAIS = (128, 288, FLOOR - 48)
STOVE_X = 788
DIAL = (900, FLOOR - 118)
#: The score gauge, on the wall west of the stage. A full score climbs 288.
GAUGE = (372, 44, 446, 360)

WALNUT = (75, 50, 49)
WOOD = (145, 91, 59)
BRICK = (152, 84, 65)
GOLD = (233, 181, 104)
CREAM = (248, 217, 153)
PALE = (255, 240, 205)
TEAL = (65, 121, 102)
RED = (164, 47, 45)
DEEP = (112, 28, 36)
STEEL = (126, 138, 146)
STEEL_DARK = (72, 80, 90)
STEEL_LIGHT = (186, 197, 202)
GREEN = (126, 182, 90)
#: The four metals of the cooks, west to east: iron, aluminium, gold, titanium.
METALS = ((107, 114, 123), (195, 206, 214), (226, 168, 46), (89, 97, 111))


def beam(c, left, right, top, deep=12):
    """The edge of a walk: walnut under a line of gold."""
    c.put(c.mask(box(left, top, right, top + deep)), WALNUT)
    c.put(c.mask(box(left, top, right, top + 3)), GOLD)


def curtain(c, x0, x1, top, bottom, folds):
    """A drawn curtain: folds of red, darker in their valleys."""
    step = (x1 - x0) / folds
    for i in range(folds):
        a = x0 + i * step
        c.put(c.mask(box(a, top, a + step, bottom)), RED)
        c.put(c.mask(box(a, top, a + step * 0.34, bottom)), DEEP)
        c.put(c.mask(box(a + step * 0.62, top, a + step * 0.72, bottom)), (196, 72, 60))


def pelmet(c, x0, x1, top, drops):
    """Swags along the top of the stage, with gold fringe."""
    step = (x1 - x0) / drops
    for i in range(drops):
        cx = x0 + (i + 0.5) * step
        c.put(c.mask(lambda p: p.ellipse(cx, top, step * 0.54, 44)) * c.mask(box(x0, top, x1, top + 60)), GOLD)
        c.put(c.mask(lambda p: p.ellipse(cx, top, step * 0.54, 38)) * c.mask(box(x0, top, x1, top + 60)), RED)
        c.put(c.mask(lambda p: p.ellipse(cx, top, step * 0.40, 22)) * c.mask(box(x0, top, x1, top + 60)), DEEP)
    c.put(c.mask(box(x0, top - 14, x1, top + 4)), WALNUT)
    c.put(c.mask(box(x0, top + 1, x1, top + 4)), GOLD)


def hall(c, kit):
    # The wall: warm plaster over a wainscot of tile.
    c.paint(c.mask(box(16, 32, W - 16, FLOOR)), c.ramp([(32, (120, 62, 60)), (330, (152, 88, 72)), (FLOOR, (112, 66, 60))]))
    for y in range(FLOOR - 120, FLOOR - 12, 24):
        for i in range(56):
            x = 16 + i * 24 + (12 if (y // 24) % 2 else 0)
            c.put(c.mask(box(x + 1, y + 1, min(x + 23, W - 17), y + 23)), (214, 196, 160), 0.30)
    c.put(c.mask(box(16, FLOOR - 124, W - 16, FLOOR - 119)), GOLD)
    c.put(c.mask(box(16, FLOOR - 12, W - 16, FLOOR)), WALNUT)
    # The door out.
    c.put(c.mask(lambda p: p.arch(23, FLOOR - 140, 104, FLOOR)), WALNUT)
    # The stage behind the gallery: a gold frame, and curtains drawn to it.
    left, right, deck = GALLERY
    c.put(c.mask(box(left - 24, 74, right + 24, deck + 4)), WALNUT)
    c.paint(c.mask(box(left - 12, 86, right + 12, deck)), c.ramp([(86, (72, 24, 34)), (deck, (128, 44, 42))]))
    curtain(c, left - 12, left + 32, 86, deck, 3)
    curtain(c, right - 32, right + 12, 86, deck, 3)
    pelmet(c, left - 24, right + 24, 74, 8)
    # Four medallions, one for each metal, over the four seats.
    for x, metal in zip((560, 668, 776, 884), METALS):
        c.put(c.mask(lambda p: p.ellipse(x, 160, 25, 25)), GOLD)
        c.put(c.mask(lambda p: p.ellipse(x, 160, 21, 21)), metal)
        c.put(c.mask(lambda p: p.ellipse(x - 5, 154, 11, 11)), tuple(min(255, v + 38) for v in metal), 0.7)
        # A bowl and two chopsticks, struck in the metal.
        dark = tuple(int(v * 0.5) for v in metal)
        c.put(c.mask(lambda p: p.poly([(x - 12, 160), (x + 12, 160), (x + 7, 171), (x - 7, 171)])), dark)
        c.put(c.mask(lambda p: (p.line([(x - 4, 159), (x + 5, 145)], 1.8), p.line([(x + 1, 159), (x + 10, 147)], 1.8))), dark)
    # The front of the gallery, and the posts that hold it up.
    for x in (left + 6, 640, 936, right - 18):
        c.put(c.mask(box(x, deck + 12, x + 12, FLOOR)), WALNUT)
        c.put(c.mask(box(x + 2, deck + 12, x + 5, FLOOR)), WOOD)
    c.put(c.mask(box(left, deck + 10, right, deck + 40)), RED)
    for i in range(20):
        a = left + i * (right - left) / 20
        c.put(c.mask(lambda p: p.poly([(a, deck + 40), (a + 29.2, deck + 40), (a + 14.6, deck + 52)])), GOLD if i % 2 else RED)
    beam(c, left, right, deck)
    # The rival's counter, at the east end of the gallery.
    c.put(c.mask(box(1006, deck - 34, 1072, deck)), STEEL)
    c.put(c.mask(box(1006, deck - 34, 1072, deck - 29)), STEEL_LIGHT)
    c.put(c.mask(box(1012, deck - 22, 1066, deck - 20)), STEEL_DARK)
    # The steps up.
    for x0, x1, y in STEPS:
        c.put(c.mask(box(x0 + 8, y + 12, x0 + 15, FLOOR)), WALNUT)
        c.put(c.mask(box(x1 - 15, y + 12, x1 - 8, FLOOR)), WALNUT)
        beam(c, x0, x1, y)
    # The chairman's dais.
    x0, x1, y = DAIS
    c.put(c.mask(box(x0, y, x1, FLOOR)), DEEP)
    for i in range(8):
        a = x0 + 4 + i * 19.6
        c.put(c.mask(box(a, y + 12, a + 12, FLOOR - 4)), RED)
    beam(c, x0, x1, y)
    c.put(c.mask(lambda p: p.ellipse(208, 420, 62, 62)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(208, 420, 55, 55)), DEEP)
    for i in range(12):
        a = i * math.tau / 12
        c.put(c.mask(lambda p: p.line([(208 + 18 * math.cos(a), 420 + 18 * math.sin(a)), (208 + 50 * math.cos(a), 420 + 50 * math.sin(a))], 3)), GOLD, 0.7)
    # The score gauge: a tall glass between two brass rules.
    gx0, gy0, gx1, gy1 = GAUGE
    c.put(c.mask(box(gx0, gy0, gx1, gy1)), WALNUT)
    c.put(c.mask(box(gx0 + 4, gy0 + 4, gx1 - 4, gy1 - 4)), GOLD)
    c.put(c.mask(box(gx0 + 8, gy0 + 8, gx1 - 8, gy1 - 8)), (54, 36, 42))
    for i in range(9):
        y = gy1 - 14 - i * 36
        long = i % 2 == 0
        c.put(c.mask(box(gx0 + (26 if long else 31), y - 1, gx1 - (26 if long else 31), y + 1)), PALE if long else GOLD)


def stove(c, kit):
    """The great stove of the arena, and the pot on it. The fire is the
    engine's (`ignition_looks.ron`), in the mouth under the pot."""
    x, top = STOVE_X, FLOOR - 74
    c.put(c.mask(box(x - 84, top, x + 84, FLOOR)), STEEL_DARK)
    c.put(c.mask(box(x - 84, top, x + 84, top + 6)), STEEL_LIGHT)
    c.put(c.mask(box(x - 78, top + 12, x + 78, FLOOR - 6)), STEEL)
    c.put(c.mask(lambda p: p.arch(x - 50, top + 16, x + 50, FLOOR - 8)), (34, 24, 28))
    for i in range(6):
        bx = x - 42 + i * 17
        c.put(c.mask(box(bx, FLOOR - 16, bx + 3, FLOOR - 8)), STEEL_DARK)
    for side in (-66, 66):
        c.put(c.mask(lambda p: p.ellipse(x + side, top + 26, 6, 6)), STEEL_DARK)
        c.put(c.mask(lambda p: p.ellipse(x + side, top + 25, 3.5, 3.5)), GOLD)
    # The pot.
    pot = c.mask(box(x - 58, top - 74, x + 58, top)) * c.mask(lambda p: p.poly([(x - 58, top - 74), (x + 58, top - 74), (x + 52, top), (x - 52, top)]))
    c.paint(pot, c.ramp([(top - 74, (206, 136, 78)), (top, (134, 74, 52))]))
    c.put(pot * c.mask(box(x - 46, top - 74, x - 34, top)), (238, 176, 112), 0.7)
    c.put(c.mask(box(x - 62, top - 78, x + 62, top - 70)), (222, 154, 92))
    for side in (-1, 1):
        c.put(c.mask(lambda p: p.ellipse(x + side * 60, top - 50, 9, 12)), WALNUT)
        c.put(c.mask(lambda p: p.ellipse(x + side * 61, top - 50, 4.5, 7)), BRICK)
    c.put(c.mask(lambda p: p.ellipse(x, top - 36, 17, 17)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(x, top - 36, 13, 13)), (150, 84, 56))
    c.put(c.mask(lambda p: (p.line([(x - 8, top - 38), (x - 3, top - 41), (x + 3, top - 38), (x + 8, top - 41)], 1.8),
                            p.line([(x - 8, top - 32), (x - 3, top - 35), (x + 3, top - 32), (x + 8, top - 35)], 1.8))), PALE)


def dial(c, kit):
    """The dial of the stove. The good heat is the green part of its arc."""
    x, y = DIAL
    c.put(c.mask(box(x - 4, y, x + 4, FLOOR)), WALNUT)
    c.put(c.mask(lambda p: p.ellipse(x, y, 37, 37)), WALNUT)
    c.put(c.mask(lambda p: p.ellipse(x, y, 34, 34)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(x, y, 30, 30)), PALE)

    def arc(a0, a1, color):
        pts = [(x, y)] + [(x + 27 * math.sin(math.radians(a0 + (a1 - a0) * i / 12)), y - 27 * math.cos(math.radians(a0 + (a1 - a0) * i / 12)))
                          for i in range(13)]
        c.put(c.mask(lambda p: p.poly(pts)), color)

    arc(-120, -15, (126, 172, 190))
    arc(-15, 45, GREEN)
    arc(45, 120, (206, 84, 52))
    c.put(c.mask(lambda p: p.ellipse(x, y, 16, 16)), PALE)


def needle(c, kit):
    """It turns round the middle of what is drawn, so the rim of the glass is
    drawn with it: the rim is the same at each angle."""
    c.put(c.mask(lambda p: p.ellipse(32, 32, 30, 30)) * (1 - c.mask(lambda p: p.ellipse(32, 32, 28.5, 28.5))), GOLD)
    c.put(c.mask(lambda p: p.poly([(28.5, 32), (32, 4), (35.5, 32)])), DEEP)
    c.put(c.mask(lambda p: p.ellipse(32, 32, 6, 6)), WALNUT)
    c.put(c.mask(lambda p: p.ellipse(32, 32, 3, 3)), GOLD)


def marker(color, right):
    """A pointer of the score gauge: Scout's comes from the west side."""
    def draw(c, kit):
        pts = [(2, 3), (18, 3), (30, 12), (18, 21), (2, 21)]
        inner = [(5, 6), (17, 6), (25, 12), (17, 18), (5, 18)]
        if right:
            pts, inner = [[(32 - x, y) for x, y in side] for side in (pts, inner)]
        c.put(c.mask(lambda p: p.poly(pts)), WALNUT)
        c.put(c.mask(lambda p: p.poly(inner)), color)
    return draw


def timer(c, kit):
    """One long noodle over a rail: it is drawn up as the time goes."""
    c.put(c.mask(lambda p: p.line([(10 + 3.2 * math.sin(y / 11), y) for y in range(4, 236, 4)], 6.5)), (176, 128, 70))
    c.put(c.mask(lambda p: p.line([(10 + 3.2 * math.sin(y / 11), y) for y in range(4, 236, 4)], 4.4)), CREAM)
    c.put(c.mask(lambda p: p.line([(9 + 3.2 * math.sin(y / 11), y) for y in range(6, 234, 4)], 1.4)), PALE)


def timer_box(c, kit):
    """The box that takes the noodle up."""
    c.put(c.mask(box(2, 2, 58, 34)), WALNUT)
    c.put(c.mask(box(5, 5, 55, 31)), GOLD)
    c.put(c.mask(box(8, 8, 52, 28)), RED)
    c.put(c.mask(lambda p: p.ellipse(30, 18, 8, 8)), PALE)
    c.put(c.mask(lambda p: (p.line([(30, 18), (30, 12)], 1.6), p.line([(30, 18), (34, 20)], 1.6))), WALNUT)


def lamp(c, kit):
    """A judge is ready for a bowl: a paper lantern, lit."""
    c.put(c.mask(lambda p: p.ellipse(24, 26, 22, 22)), CREAM, 0.28)
    c.put(c.mask(box(23, 0, 25, 12)), WALNUT)
    c.put(c.mask(lambda p: p.ellipse(24, 26, 14, 13)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(24, 26, 9, 12)), PALE)
    c.put(c.mask(box(17, 11, 31, 15)), RED)
    c.put(c.mask(box(17, 37, 31, 41)), RED)


def bowl(c, kit, t):
    """The dish: a bowl of udon, with steam."""
    c.put(c.mask(lambda p: p.poly([(4, 22), (44, 22), (38, 35), (32, 40), (16, 40), (10, 35)])), WALNUT)
    c.put(c.mask(lambda p: p.poly([(7, 24), (41, 24), (36, 34), (31, 38), (17, 38), (12, 34)])), RED)
    c.put(c.mask(box(9, 28, 39, 30)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(24, 22, 19, 6)), WOOD)
    for x in (13, 20, 27, 34):
        c.put(c.mask(lambda p: p.line([(x - 5, 22), (x - 1, 18), (x + 3, 22)], 2.6)), PALE)
    c.put(c.mask(lambda p: p.ellipse(31, 19, 5, 3.4)), (236, 120, 120))

    def steam(pen, t):
        for x, start in ((17, 0.0), (28, .43)):
            TL.smoke(pen, (t + start) % 1, (x, 16), (2.5, -14), (1.4, 2.6), count=4, look=((150, 126, 112), PALE), ink=.7, seed=int(x), wobble=.18)

    TL.loop(steam)(c, kit, t)


def entrance(c, kit):
    """The way in from the market: a red arch with a pot over the door."""
    c.put(c.mask(box(8, 60, 152, 224)), DEEP)
    c.put(c.mask(box(14, 66, 146, 224)), RED)
    for x in (14, 132):
        c.put(c.mask(box(x, 60, x + 14, 224)), GOLD)
        c.put(c.mask(box(x + 3, 60, x + 11, 224)), WALNUT)
    c.put(c.mask(lambda p: p.arch(46, 112, 114, 224)), WALNUT)
    c.put(c.mask(lambda p: p.poly([(0, 64), (80, 26), (160, 64)])), WALNUT)
    c.put(c.mask(lambda p: p.poly([(12, 60), (80, 31), (148, 60)])), GOLD)
    c.put(c.mask(lambda p: p.ellipse(80, 82, 20, 20)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(80, 82, 16, 16)), DEEP)
    c.put(c.mask(lambda p: p.poly([(68, 82), (92, 82), (87, 92), (73, 92)])), PALE)
    c.put(c.mask(lambda p: (p.line([(76, 81), (84, 68)], 2), p.line([(81, 81), (89, 69)], 2))), PALE)


def fritter(state):
    """A falafel in the oil: raw, golden, or burnt. The state has to read from
    across the room, so the golden one has a ring of light."""
    crust, light, dark = {"raw": ((196, 184, 128), (222, 212, 160), (150, 140, 92)),
                          "gold": ((226, 150, 46), (255, 208, 96), (160, 92, 34)),
                          "burnt": ((62, 46, 44), (96, 76, 70), (34, 26, 28))}[state]

    def draw(c, kit):
        if state == "gold":
            c.put(c.mask(lambda p: p.ellipse(24, 25, 21, 18.5)) * (1 - c.mask(lambda p: p.ellipse(24, 25, 18.4, 16.2))), PALE)
        c.put(c.mask(lambda p: p.ellipse(24, 26, 15, 14)), dark)
        c.put(c.mask(lambda p: p.ellipse(24, 25, 13.5, 12.5)), crust)
        for x, y, r in ((18, 20, 3.4), (27, 18, 2.6), (31, 25, 3.0), (22, 28, 2.8), (29, 33, 2.2), (16, 29, 2.0)):
            c.put(c.mask(lambda p: p.ellipse(x, y, r, r * 0.8)), light)
            c.put(c.mask(lambda p: p.ellipse(x + 1, y + 1.6, r * 0.7, r * 0.4)), dark)
        if state == "burnt":
            for x, h in ((17, 0), (25, 3), (32, 1)):
                c.put(c.mask(lambda p: p.line([(x, 11 - h), (x + 3, 7 - h), (x, 3)], 2.2)), (110, 104, 108), 0.85)
    return draw


def gold_leaf(c, kit):
    """A leaf of gold, curled as it falls."""
    c.put(c.mask(lambda p: p.poly([(3, 12), (12, 3), (25, 6), (29, 16), (19, 25), (7, 22)])), (150, 92, 30))
    c.put(c.mask(lambda p: p.poly([(5, 12), (13, 5), (24, 8), (26, 16), (18, 22), (8, 20)])), (246, 194, 62))
    c.put(c.mask(lambda p: p.poly([(8, 12), (14, 7), (22, 9), (13, 17)])), (255, 236, 150))
    c.put(c.mask(lambda p: p.line([(11, 19), (17, 14), (24, 13)], 1.4)), (190, 128, 36))


def soot(c, kit):
    """A flake of burnt crust: it has a red edge, so it does not look like gold."""
    c.put(c.mask(lambda p: p.poly([(4, 10), (11, 3), (17, 7), (26, 5), (28, 15), (22, 25), (13, 21), (6, 24)])), (206, 62, 44))
    c.put(c.mask(lambda p: p.poly([(6, 11), (12, 6), (17, 10), (24, 8), (25, 15), (21, 22), (13, 18), (8, 21)])), (40, 32, 36))
    c.put(c.mask(lambda p: p.line([(10, 12), (15, 14), (21, 12)], 1.6)), (92, 78, 80))


def post(c, kit):
    """A post for pulled noodles, with a peg on each side."""
    c.put(c.mask(box(16, 8, 28, 176)), WALNUT)
    c.put(c.mask(box(18, 8, 23, 176)), WOOD)
    c.put(c.mask(box(4, 168, 40, 180)), WALNUT)
    c.put(c.mask(box(4, 168, 40, 171)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(22, 9, 9, 8)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(20, 7, 3.4, 3)), PALE)
    c.put(c.mask(box(6, 60, 38, 66)), WALNUT)
    c.put(c.mask(box(6, 60, 38, 62)), GOLD)


#: The noodle posts: their middles. The strands hang from peg to peg.
POSTS = (470, 1000)


def strands(first, count):
    """Some of the strands between the posts. Each drawing adds to the last."""
    def draw(c, kit):
        width = POSTS[1] - POSTS[0]
        for k in range(first, first + count):
            # The strands fan down from the peg, and each sags a little more.
            y0, sag = 6 + (k * 7) % 41, 16 + (k * 5) % 23
            pts = [(width * i / 40, y0 + sag * 4 * (i / 40) * (1 - i / 40) + 1.2 * math.sin(i * 0.9 + k)) for i in range(41)]
            c.put(c.mask(lambda p: p.line(pts, 4.4)), (176, 128, 70))
            c.put(c.mask(lambda p: p.line(pts, 2.8)), CREAM if k % 2 else PALE)
    return draw


def skein(c, kit):
    """The end of the noodle that the cook carries: a loop of dough."""
    for r, w, color in ((13, 8, (176, 128, 70)), (13, 5.4, CREAM), (12, 1.6, PALE)):
        c.put(c.mask(lambda p: p.line([(20 + r * math.cos(a / 20 * math.tau), 18 + r * 0.8 * math.sin(a / 20 * math.tau)) for a in range(21)], w)), color)


def cheese(c, kit):
    """A wheel of hard cheese, on its edge: it rolls along the floor."""
    c.put(c.mask(lambda p: p.ellipse(24, 24, 22, 22)), (120, 74, 34))
    c.put(c.mask(lambda p: p.ellipse(24, 24, 20, 20)), (214, 148, 54))
    c.put(c.mask(lambda p: p.ellipse(24, 24, 16, 16)), (246, 208, 118))
    c.put(c.mask(lambda p: p.poly([(24, 24), (40, 17), (40, 31)])), (120, 74, 34))
    c.put(c.mask(lambda p: p.poly([(28, 24), (39, 19), (39, 29)])), (255, 234, 170))
    for x, y in ((17, 16), (14, 28), (24, 34), (25, 13)):
        c.put(c.mask(lambda p: p.ellipse(x, y, 2.6, 2.2)), (214, 148, 54))


#: The cake: how wide and how high a layer is.
LAYER = (116, 24)


def layer(kind):
    """A layer of the cake: sponge in coffee, cream, or cocoa."""
    def draw(c, kit):
        w, h = LAYER
        base, top, low = {"sponge": ((196, 138, 84), (224, 174, 116), (138, 88, 56)),
                          "cream": ((250, 238, 208), (255, 250, 234), (214, 192, 152)),
                          "cocoa": ((112, 66, 48), (150, 94, 66), (72, 42, 38))}[kind]
        c.put(c.mask(lambda p: p.poly([(3, 1), (w - 3, 1), (w, 5), (w, h - 4), (w - 3, h), (3, h), (0, h - 4), (0, 5)])), low)
        c.put(c.mask(box(2, 3, w - 2, h - 4)), base)
        c.put(c.mask(box(2, 2, w - 2, 7)), top)
        if kind == "sponge":
            for i in range(11):
                c.put(c.mask(lambda p: p.ellipse(9 + i * 10, 13 + (i * 5) % 5, 1.8, 1.4)), low)
        elif kind == "cream":
            for i in range(6):
                c.put(c.mask(lambda p: p.ellipse(12 + i * 18.5, h - 4, 7, 4.4)), base)
        else:
            for i in range(17):
                c.put(c.mask(lambda p: p.ellipse(6 + i * 6.5, 9 + (i * 7) % 9, 1.3, 1.1)), top)
        # A mark in the middle, to line it up.
        c.put(c.mask(lambda p: p.poly([(w / 2 - 4, 2), (w / 2 + 4, 2), (w / 2, 9)])), RED)
    return draw


def cake_stand(c, kit):
    """The stand under the cake, with the same mark in the middle."""
    c.put(c.mask(lambda p: p.poly([(58, 12), (82, 12), (92, 30), (48, 30)])), STEEL_DARK)
    c.put(c.mask(box(0, 2, 140, 13)), STEEL_DARK)
    c.put(c.mask(box(2, 2, 138, 9)), STEEL_LIGHT)
    c.put(c.mask(box(2, 7, 138, 11)), STEEL)
    c.put(c.mask(lambda p: p.poly([(65, 3), (75, 3), (70, 11)])), RED)


def rail(c, kit):
    """The rail that a layer swings along, under the gallery."""
    c.put(c.mask(box(0, 4, 380, 12)), STEEL_DARK)
    c.put(c.mask(box(0, 4, 380, 7)), STEEL_LIGHT)
    for x in (6, 366):
        c.put(c.mask(box(x, 0, x + 8, 16)), GOLD)


def order_board(c, kit):
    """The board that shows what the chairman asks for."""
    for x in (18, 66):
        c.put(c.mask(box(x, 0, x + 3, 16)), WALNUT)
    c.put(c.mask(box(0, 14, 88, 98)), WALNUT)
    c.put(c.mask(box(4, 18, 84, 94)), GOLD)
    c.put(c.mask(box(8, 22, 80, 90)), PALE)
    c.put(c.mask(box(8, 22, 80, 27)), RED)


PIECES = {
    "noodle_arena_hall": Piece((16, 32, W - 16, FLOOR), hall, px=1.5),
    "noodle_arena_stove": Piece((STOVE_X - 88, FLOOR - 156, STOVE_X + 88, FLOOR), stove, px=2.0),
    "noodle_arena_dial": Piece((DIAL[0] - 40, DIAL[1] - 40, DIAL[0] + 40, FLOOR), dial, px=2.0),
    "noodle_arena_needle": Piece((0, 0, 64, 64), needle, px=2.0),
    "noodle_arena_marker_cook": Piece((0, 0, 32, 24), marker((72, 196, 214), False), px=2.0),
    "noodle_arena_marker_rival": Piece((0, 0, 32, 24), marker(GOLD, True), px=2.0),
    "noodle_arena_timer": Piece((0, 0, 20, 240), timer, px=2.0),
    "noodle_arena_timer_box": Piece((0, 0, 60, 36), timer_box, px=2.0),
    "noodle_arena_lamp": Piece((0, 0, 48, 52), lamp, px=2.0),
    "noodle_arena_bowl": Piece((0, 0, 48, 42), bowl, px=2.0, frames=14, frame_ms=110, body=(4, 2.5, 44.5, 40.5)),
    "noodle_arena_entrance": Piece((0, 0, 160, 224), entrance, px=2.0),
    **{f"noodle_arena_fritter_{state}": Piece((0, 0, 48, 44), fritter(state), px=2.0) for state in ("raw", "gold", "burnt")},
    "noodle_arena_gold_leaf": Piece((0, 0, 32, 28), gold_leaf, px=2.0),
    "noodle_arena_soot": Piece((0, 0, 32, 28), soot, px=2.0),
    "noodle_arena_post": Piece((0, 0, 44, 180), post, px=2.0),
    **{f"noodle_arena_strands_{n + 1}": Piece((0, 0, POSTS[1] - POSTS[0], 96), strands(first, count), px=1.5)
       for n, (first, count) in enumerate(((0, 1), (1, 1), (2, 2), (4, 4), (8, 8), (16, 16)))},
    "noodle_arena_skein": Piece((0, 0, 40, 36), skein, px=2.0),
    "noodle_arena_cheese_wheel": Piece((0, 0, 48, 48), cheese, px=2.0),
    **{f"noodle_arena_layer_{kind}": Piece((0, 0, *LAYER), layer(kind), px=2.0) for kind in ("sponge", "cream", "cocoa")},
    "noodle_arena_cake_stand": Piece((0, 0, 140, 30), cake_stand, px=2.0),
    "noodle_arena_rail": Piece((0, 0, 380, 16), rail, px=2.0),
    "noodle_arena_order_board": Piece((0, 0, 88, 100), order_board, px=2.0),
}
TARGETS = targets(PIECES, {"accent": GOLD})
