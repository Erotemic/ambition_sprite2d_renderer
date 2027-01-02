"""The old city of Goodhart, the capital of Administration
(`docs/planning/game/administration-dimension.md`).

The Gateport ate most of the old city. What is left is crooked: ochre plaster,
green glazed tiles, and the long snouts of the gators who laid out the first
streets. The houses come from the town kit of the Art dimension
(`art_town_props.house`) in a style of their own, so a building is a climb
here too, and `WALKS` gives the top of each awning, balcony and cornice.

The lower city has the records facility, with its tubes on the outside, the
prison, and the old street under the port. The shore has rocks and two huts.

What only this city has is drawn here: the house that the Gateport cut
through, the stalls, the cultivation tank, the stone crocodile and the wall of
the Gateport itself.

Animations: ``idle``, one frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict, Tuple

from ._district_props import Piece, targets
from ._toon_pen import blend, box, oval, path, poly
from .art_town_props import (CONTOUR, GOLD, IRON, LAMPLIT, PAL, PAPER, STOREY, WARM, WOOD, WOOD_DARK, House, Style, Walk, _awning, _fabric, _house_piece,
                             _window, fg, slab)

OCHRE, CREAM, GLAZE = (226, 190, 128), (248, 232, 198), (46, 116, 96)
CLAY, MOSS, TEAL = (198, 120, 86), (112, 138, 84), (58, 142, 140)
STONE, STONE_DARK = (206, 204, 190), (150, 152, 146)
#: The Gateport: the same pale slab everywhere.
PORT, PORT_LINE = (222, 230, 242), (168, 184, 210)
ALGAE, GLASS_EDGE = (88, 176, 92), (196, 232, 220)

OLD = Style(OCHRE, CREAM, GLAZE, cloth=(CREAM, GLAZE), shutter=(70, 128, 108))
CLAY_HOUSE = Style(CLAY, CREAM, (84, 92, 70), "brick", "gable", "sash", (CREAM, (176, 74, 58)), LAMPLIT, (84, 110, 84))
CIVIC = Style((222, 216, 196), (246, 242, 226), GLAZE, "ashlar", "pediment", "arch", (CREAM, TEAL))


def snout(p, x, y, k, colour=GOLD, side=1):
    """The sign of the old city: a crocodile's head from the side, `k` long."""
    q = lambda a, b: (x + side * a * k, y + b * k)
    p.shape(path([q(-.42, .02), q(-.40, -.16), q(-.24, -.26), q(-.12, -.18), q(.20, -.10), q(.46, -.12), q(.52, -.02), q(.10, .04), q(-.2, .06)], True), colour, 2.2, k * .05, k * .03)
    p.shape(path([q(-.40, .08), q(.08, .10), q(.48, .04), q(.44, .14), q(.04, .20), q(-.34, .22)], True), blend(colour, CONTOUR, .12), 2.0, k * .04, 0)
    for i in range(5):
        a, b = q(.04 + i * .09, .03), q(.08 + i * .09, .03)
        p.fill(poly([a, b, ((a[0] + b[0]) / 2, a[1] + k * .06)]), PAPER)
    p.fill(oval(*q(-.22, -.14), k * .035), CONTOUR)


def gatehouse(p, name, w: House):
    """The hall of the first keepers, with their sign in its pediment."""
    from .art_town_props import house
    house(p, name, w)
    p.fill(oval(0, -w.height - 32, 24), blend(w.look.wall, CONTOUR, .12))
    snout(p, -4, -w.height - 26, 92)


#: The half of the house that is left, and where its floors end.
CUT_W, CUT_FLOORS = 176, 3


def cut_house(p):
    """A house that the Gateport cut through. Its east half is gone: each floor
    has the wallpaper of the room that was there."""
    h = CUT_FLOORS * STOREY
    papers = ((232, 196, 196), (186, 208, 222), (224, 214, 160))
    for k, paper in enumerate(papers):
        y = -k * STOREY
        rough = [(-8, y), (-8, y - STOREY), (84 - k * 16, y - STOREY), (92 - k * 14, y - STOREY * .6), (78 - k * 12, y - STOREY * .3), (96 - k * 14, y)]
        p.shape(poly(rough), paper, 2.4, 6, 0, lambda y=y, paper=paper: [
            p.fill(oval(x, yy, 4), blend(paper, CONTOUR, .22)) for x in range(4, 96, 18) for yy in range(int(y) - 146, int(y) - 8, 24)])
        # Where a picture was, the paper kept its colour.
        p.shape(box(18, y - 112, 52, y - 74, 1), blend(paper, WARM, .55), 1.6, 0, 0)
        slab(p, -12, y - 9, 92 - k * 14, y, WOOD, 2, 2.4)
    # The stair that goes up to a room that is not there.
    for i in range(6):
        p.shape(box(54 + i * 7, -2 * STOREY - 14 - i * 13, 70 + i * 7, -2 * STOREY - 2 - i * 13, 1), WOOD_DARK, 2, 2, 1)
    p.shape(box(-CUT_W + 16, -h + 4, 0, -2, 2), OLD.wall, 3, 10, 3, lambda: _fabric(p, OLD, -CUT_W, -h, 0, 0, "cut"))
    for k in range(CUT_FLOORS):
        for x in (-122, -48):
            _window(p, OLD, x, -(k + 1) * STOREY + 46, 44, 72, flowers=(k, x) == (1, -122))
    p.shape(poly([(-CUT_W - 2, -h + 2), (-CUT_W + 40, -h - 70), (6, -h - 74), (20, -h - 30), (8, -h + 2)]), GLAZE, 3, 8, 3, lambda: [
        p.line(f"M {x},{y} a 9,9 0 0 0 18,0", 1.6, blend(GLAZE, CONTOUR, .45)) for y in range(-h - 62, -h, 14) for x in range(-CUT_W - 10 + (y % 28) // 3, 30, 18)])
    slab(p, -CUT_W, -h, 16, -h + 16, CREAM, 5, 3)
    slab(p, -CUT_W + 8, -17, 4, 0, blend(CREAM, CONTOUR, .14), 3, 2.4)


def port_wall(p):
    """The edge of the Gateport: one pale slab, and the line where it stops."""
    p.shape(box(-128, -448, 128, 0, 0), PORT, 3, 10, 3, lambda: [
        *[p.line(f"M -128,{y} H 128", 1.6, PORT_LINE) for y in range(-384, 0, 64)], *[p.line(f"M {x},-448 V 0", 1.6, PORT_LINE) for x in (-64, 0, 64)]])
    p.shape(box(-128, -300, 128, -276, 0), (64, 96, 168), 2, 3, 1)
    slab(p, -136, -448, 136, -430, (246, 248, 252), 2, 2.8)


def _stall(cloth, goods):
    def draw(p):
        for x in (-84, 84):
            p.shape(box(x - 4, -112, x + 4, 0, 1), WOOD_DARK, 2.2, 2, 1)
        p.shape(box(-80, -44, 80, -2, 2), WOOD, 2.6, 6, 2, lambda: [p.line(f"M {x},-44 V 0", 1.6, WOOD_DARK) for x in range(-60, 80, 20)])
        goods(p)
        slab(p, -86, -48, 86, -38, blend(WOOD, WARM, .3), 2, 2.4)
        _awning(p, -96, 96, -128, cloth, 22)
    return draw


def _fruit(p):
    for i, x in enumerate(range(-66, 72, 22)):
        c = ((214, 92, 70), (240, 184, 70), (132, 172, 78))[i % 3]
        p.puffs([(x + dx, -52 - dy, 8) for dx, dy in ((-7, 0), (7, 0), (0, 10))], c, 1.8, 1.2)


def _jars(p):
    for i, x in enumerate(range(-64, 70, 26)):
        p.shape(box(x - 9, -76, x + 9, -46, 4), ((88, 176, 92), (206, 150, 80), (166, 90, 120))[i % 3], 2, 2.4, 1.4)
        p.shape(box(x - 7, -82, x + 7, -75, 1), PAPER, 1.8, 1, .6)


def _dumplings(p):
    for x in (-46, 0, 46):
        p.shape(box(x - 20, -70, x + 20, -46, 3), (214, 176, 116), 2.2, 3, 1.4, lambda x=x: p.line(f"M {x - 20},-58 h 40", 1.8, WOOD_DARK))
        p.puffs([(x + d, -73, 7) for d in (-11, 0, 11)], CREAM, 1.8, 1)


def tank(p):
    """A cultivation tank: the city's own food grows in it."""
    p.shape(box(-64, -212, 64, -24, 10), GLASS_EDGE, 3, 6, 3)
    p.shape(box(-55, -186, 55, -30, 7), ALGAE, 2, 10, 4, lambda: [p.fill(oval(x, y, r), blend(ALGAE, WARM, .32)) for x, y, r in ((-30, -60, 9), (12, -96, 12), (34, -50, 7), (-14, -140, 8), (30, -152, 6))])
    p.fill(poly([(-46, -180), (-34, -180), (-34, -40), (-46, -40)]), WARM, .35)
    for y in (-216, -118, -28):
        slab(p, -72, y, 72, y + 13, IRON, 3, 2.4)
    p.shape(box(-80, -14, 80, 0, 2), STONE_DARK, 2.6, 4, 1.6)
    p.line("M 72,-196 H 92 V 0", 8, CONTOUR)
    p.line("M 72,-196 H 92 V 0", 4, GOLD)


def crocodile(p):
    """The first street-layer, in stone, worn by everybody who sat on it."""
    p.shape(box(-112, -46, 112, 0, 2), STONE, 2.8, 8, 2.4, lambda: [p.line(f"M {x},-46 V 0", 1.6, STONE_DARK) for x in (-40, 36)])
    p.shape(path([(-104, -50), (-88, -66), (-40, -84), (10, -86), (42, -96), (64, -92), (110, -78), (112, -66), (70, -60), (48, -48), (-20, -46), (-70, -46)], True), blend(STONE, MOSS, .35), 2.8, 8, 2.6)
    for x in range(-72, 30, 17):
        p.shape(poly([(x, -74 - (x + 72) * .1), (x + 8, -88 - (x + 72) * .1), (x + 16, -76 - (x + 72) * .1)]), blend(STONE, MOSS, .5), 1.8, 1.6, 0)
    p.line("M 62,-72 H 108", 2.2)
    p.fill(oval(56, -84, 3.6), CONTOUR)
    for x in (-52, 22):
        p.shape(path([(x, -54), (x + 20, -56), (x + 30, -46), (x - 6, -46)], True), blend(STONE, MOSS, .35), 2.2, 2, 1)


def lamp(p):
    """A lamp of the old city. The bracket is a long snout."""
    p.shape(box(-13, -14, 13, 0, 3), IRON, 2.4, 3, 1.4)
    p.shape(box(-4, -150, 4, -12, 2), IRON, 2.2, 2, 1)
    snout(p, 12, -148, 44, (96, 122, 104))
    p.shape(poly([(14, -138), (38, -138), (34, -108), (18, -108)]), (255, 236, 170), 2.4, 2, 0)
    slab(p, 11, -142, 41, -135, IRON, 2, 2)


def planter(p):
    p.shape(poly([(-44, -34), (44, -34), (36, 0), (-36, 0)]), CLAY, 2.6, 6, 2)
    p.puffs([(x, -44 - abs(x) % 9, 14) for x in range(-34, 40, 17)], MOSS, 2.2, 1.4)
    for x in (-24, 4, 26):
        p.shape(oval(x, -58, 4.5), (232, 120, 96), 1.4, .8, .8)


# ------------------------------------------------- the lower city and the shore

BRASS, BRASS_LIT = (196, 150, 74), (236, 204, 132)
#: The inside of a pneumatic tube, and a paper on its way through it.
TUBE_GLASS = (206, 232, 234)
FILE_COLOURS = ((206, 176, 120), (176, 142, 92), (120, 148, 132), (186, 110, 88))
SEA_ROCK, SEA_ROCK_DARK, WEED = (112, 120, 132), (74, 82, 98), (78, 124, 96)


def _tube(p, x, y0, y1, r=13):
    """A glass tube that goes up, with its brass rings."""
    p.shape(box(x - r, y0, x + r, y1, 0), TUBE_GLASS, 2.6, 3, 1.4)
    p.fill(box(x - r + 4, y0 + 2, x - r + 8, y1 - 2), WARM, .5)
    for y in range(int(y0) + 10, int(y1), 96):
        p.shape(box(x - r - 5, y - 7, x + r + 5, y + 7, 2), BRASS, 2.2, 2, 1)


def _carrier(p, x, y):
    p.shape(box(x - 8, y - 17, x + 8, y + 17, 6), (176, 74, 58), 2, 2, 1)
    p.fill(box(x - 8, y - 4, x + 8, y + 4), CREAM)


def records_front(p, name, w: House):
    """The records facility: a civic hall with its tubes on the outside."""
    from .art_town_props import house
    for x in (-w.half - 26, w.half + 26):
        _tube(p, x, -w.height - 54, 0)
        _carrier(p, x, -w.height * (.42 if x < 0 else .7))
    house(p, name, w)
    p.shape(box(-60, -w.height - 50, 60, -w.height - 14, 3), CREAM, 2.4, 4, 1.4)
    for i in range(4):
        p.shape(box(-52 + i * 27, -w.height - 44, -30 + i * 27, -w.height - 20, 2), FILE_COLOURS[i], 1.8, 2, 1)


PRISON_W, PRISON_H = 224, 400


def prison_front(p):
    """The city prison: old, plain and dull. It has a window box."""
    a, h = PRISON_W, PRISON_H
    p.shape(box(-a, -h, a, 0, 2), STONE, 3.2, 14, 3, lambda: [
        *[p.line(f"M {-a},{y} H {a}", 1.6, blend(STONE, STONE_DARK, .6)) for y in range(-h + 36, 0, 36)],
        *[p.line(f"M {x + (18 if k % 2 else -18)},{y} v 36", 1.6, blend(STONE, STONE_DARK, .6)) for k, y in enumerate(range(-h, 0, 36)) for x in range(-a + 40, a, 76)]])
    for x in (-150, -76, 76, 150):
        for y in (-h + 70, -h + 196):
            p.shape(box(x - 22, y, x + 22, y + 62, 2), (62, 72, 92), 2.6, 4, 0)
            for d in (-11, 0, 11):
                p.line(f"M {x + d},{y + 2} V {y + 60}", 3.4, IRON)
            slab(p, x - 28, y + 62, x + 28, y + 70, CREAM, 2, 2)
    # Somebody on the second floor has geraniums.
    p.puffs([(-76 + d, -h + 254, 8) for d in (-16, 0, 16)], MOSS, 1.8, 1)
    for d in (-14, 3, 17):
        p.fill(oval(-76 + d, -h + 250, 3.4), (214, 80, 76))
    p.shape(path([(-46, 0), (-46, -104), (0, -138), (46, -104), (46, 0)], False) + " Z", (58, 54, 60), 3, 5, 1)
    p.shape(box(-64, -186, 64, -152, 3), CREAM, 2.6, 5, 2)
    for x in (-a, a):
        p.shape(box(x - 22, -h - 34, x + 22, 0, 2), blend(STONE, WARM, .2), 3, 8, 3)
        slab(p, x - 28, -h - 42, x + 28, -h - 28, CREAM, 3, 2.6)
    slab(p, -a - 4, -h - 10, a + 4, -h + 6, CREAM, 3, 3)


def cell(p):
    """A cell with its front of bars. The bed is behind them."""
    p.shape(box(-92, -148, 92, 0, 1), blend(STONE, CONTOUR, .28), 2.6, 8, 2, lambda: [p.line(f"M -92,{y} H 92", 1.4, blend(STONE, CONTOUR, .42)) for y in range(-118, 0, 30)])
    p.shape(box(-30, -128, 18, -92, 2), (150, 190, 218), 2.2, 3, 0)
    for x in (-18, -6, 6):
        p.line(f"M {x},-128 V -92", 2.6, IRON)
    p.shape(box(-80, -34, 16, -22, 2), (222, 214, 196), 2.2, 3, 1)
    p.shape(box(-78, -42, -52, -32, 4), CREAM, 2, 2, 1)
    for x in (-72, 8):
        p.line(f"M {x},-22 V -2", 4, IRON)
    p.shape(box(48, -40, 76, -2, 3), blend(STONE, WARM, .5), 2.2, 3, 1)
    for x in range(-86, 92, 17):
        p.line(f"M {x},-146 V -2", 6, CONTOUR)
        p.line(f"M {x},-146 V -2", 3, (128, 138, 152))
    for y in (-150, -76, -6):
        slab(p, -96, y, 96, y + 8, IRON, 2, 2.2)


def visiting(p):
    """The table of the visiting room: a low glass across it, and two stools."""
    for x in (-62, 62):
        p.shape(box(x - 13, -30, x + 13, -24, 2), WOOD, 2.2, 2, 1)
        p.line(f"M {x},-24 V -1", 5, CONTOUR)
    slab(p, -44, -46, 44, -37, WOOD, 2, 2.4)
    for x in (-34, 34):
        p.line(f"M {x},-37 V -1", 5, CONTOUR)
    p.shape(box(-4, -96, 4, -46, 1), TUBE_GLASS, 2.2, 2, 1)
    p.shape(box(-34, -51, -16, -46, 1), PAPER, 1.6, 0, 0)


def files(p):
    """A stack of files as high as the ladder that goes up it."""
    p.shape(box(-76, -232, 76, 0, 2), WOOD_DARK, 3, 8, 2.4)
    for r in range(5):
        y, x, i = -218 + r * 44, -68, 0
        while x < 60:
            wide = (11, 15, 9, 18)[(i + r * 3) % 4]
            if (i * 7 + r * 5) % 11 != 3:
                tall = (30, 34, 27)[(i + r) % 3]
                p.shape(box(x, y + 35 - tall, min(x + wide, 68), y + 35, 1), FILE_COLOURS[(i + r) % 4], 1.8, 2, .8)
                p.fill(box(x + 2, y + 35 - tall * .7, min(x + wide, 68) - 2, y + 35 - tall * .45), PAPER)
            x += wide + 1
            i += 1
        slab(p, -74, y + 35, 74, y + 42, WOOD, 1.5, 2)


def computer(p):
    """A cabinet with two reels. It holds a tenth of one of the stacks."""
    p.shape(box(-46, -176, 46, 0, 4), (150, 170, 184), 3, 8, 3)
    p.shape(box(-38, -166, 38, -78, 3), (54, 66, 84), 2.4, 4, 0)
    for x in (-19, 19):
        p.shape(oval(x, -126, 16), (214, 220, 224), 2.2, 2, 1)
        for a, b in ((0, -8), (7, 5), (-7, 5)):
            p.fill(oval(x + a, -126 + b, 3.6), (54, 66, 84))
        p.fill(oval(x, -126, 2.6), CONTOUR)
    p.line("M -19,-108 Q 0,-92 19,-108", 2, WOOD_DARK)
    for i, c in enumerate(((236, 90, 70), (240, 196, 80), (112, 200, 120), (240, 196, 80))):
        p.shape(oval(-27 + i * 18, -62, 4.4), c, 1.6, 1, 0)
    p.shape(box(-36, -48, 36, -12, 2), (122, 142, 158), 2, 3, 1, lambda: [p.line(f"M -28,{y} H 28", 2, (84, 100, 118)) for y in (-40, -31, -22)])


def sorter(p):
    """Where the tubes come down: three mouths over a tray."""
    for x in (-44, 0, 44):
        _tube(p, x, -214, -92, 12)
        p.shape(poly([(x - 14, -94), (x + 14, -94), (x + 20, -72), (x - 20, -72)]), BRASS, 2.4, 3, 1)
    _carrier(p, 0, -150)
    p.shape(box(-74, -46, 74, 0, 3), WOOD, 2.8, 7, 2.2, lambda: [p.line(f"M {x},-40 V -4", 1.8, WOOD_DARK) for x in (-37, 0, 37)])
    slab(p, -82, -56, 82, -44, blend(WOOD, WARM, .3), 2, 2.4)
    for x in (-50, 32):
        p.shape(box(x, -66, x + 22, -56, 1), PAPER, 1.8, 1, .6)


def tubes(p):
    """A bank of tubes that goes up a wall."""
    for x in (-32, 0, 32):
        _tube(p, x, -320, 0, 12)
    _carrier(p, -32, -90)
    _carrier(p, 32, -236)


def old_arch(p):
    """An arch that held a street up. The port's own pillar goes through it."""
    p.shape("M -128,0 V -256 H 128 V 0 H 84 V -96 A 84,84 0 0 0 -84,-96 V 0 Z", blend(OCHRE, CONTOUR, .3), 3, 12, 3, lambda: [
        p.line(f"M -128,{y} H 128", 1.6, blend(OCHRE, CONTOUR, .46)) for y in range(-232, 0, 26)])
    for i in range(9):
        t = -1.57 + (i - 4) * .36
        p.line(f"M {math.cos(t) * 86:.1f},{-96 + math.sin(t) * 86:.1f} L {math.cos(t) * 112:.1f},{-96 + math.sin(t) * 112:.1f}", 2, blend(OCHRE, CONTOUR, .5))
    snout(p, 0, -222, 60, blend(GOLD, CONTOUR, .25))


def street_plate(p):
    """The name of a street that is under the port now, and a front door with no house."""
    p.shape(box(-34, -112, 34, 0, 2), blend(GLAZE, CONTOUR, .2), 2.8, 5, 2, lambda: [p.shape(box(-24, y, 24, y + 38, 1), blend(GLAZE, CONTOUR, .32), 1.8, 2, 0) for y in (-100, -52)])
    p.fill(oval(22, -56, 3.4), BRASS_LIT)
    slab(p, -44, -122, 44, -110, blend(CREAM, CONTOUR, .2), 2, 2.4)
    slab(p, -46, -6, 46, 2, STONE_DARK, 2, 2)


def _rock(points, weed):
    def draw(p):
        p.shape(path(points, True), SEA_ROCK, 3, 10, 3.4)
        low = max(y for _x, y in points)
        for x, y in points[1:-1:2]:
            p.line(f"M {x * .8},{y * .7} q 9,12 3,26", 2, SEA_ROCK_DARK)
        p.puffs([(x, low - 7, 9) for x in weed], WEED, 1.8, 1)
    return draw


def bathing_hut(p):
    p.shape(box(-46, -112, 46, -12, 1), CREAM, 2.8, 7, 2.4, lambda: [p.fill(box(x, -112, x + 12, -12), TEAL) for x in range(-46, 46, 24)])
    p.shape(box(-17, -88, 17, -12, 2), WOOD, 2.4, 4, 1.6)
    p.fill(oval(11, -48, 2.6), BRASS_LIT)
    p.shape(poly([(-58, -108), (0, -158), (58, -108)]), (176, 74, 58), 2.8, 6, 2.2)
    for x in (-32, 32):
        p.shape(oval(x, -10, 10), WOOD_DARK, 2.4, 2, 1)
    p.shape(box(-52, -18, 52, -10, 2), WOOD, 2.2, 2, 1)


def deck_chair(p):
    p.line("M -30,-2 L 22,-52", 5, CONTOUR)
    p.line("M 24,-2 L -20,-34", 5, CONTOUR)
    p.shape(path([(-28, -24), (-8, -18), (24, -54), (18, -60), (-10, -28), (-26, -32)], True), (214, 92, 70), 2.2, 3, 1.4)


HOUSES: Dict[str, House] = {
    "house_a": House(OLD, 128, 2, -1), "house_b": House(CLAY_HOUSE, 112, 3, 1), "house_c": House(CLAY_HOUSE, 128, 1, -1),
    "rooms": House(OLD, 176, 3, 1, portal=0, board=True), "kitchen": House(CLAY_HOUSE, 160, 2, -1, portal=0, board=True, top="tiles"),
    "gatehouse": House(CIVIC, 176, 2, 1, portal=0),
    "records": House(CIVIC, 208, 2, -1, portal=0, board=True), "home": House(OLD, 144, 2, 1, portal=0), "house_d": House(CLAY_HOUSE, 112, 2, -1),
}

def _wider(frame, side, top):
    x0, y0, x1, y1 = frame
    return (x0 - side, y0 - top, x1 + side, y1)


PIECES: Dict[str, Piece] = {f"goodhart_{name}": _house_piece(name, w) for name, w in HOUSES.items() if name not in ("gatehouse", "records")}
_gate = HOUSES["gatehouse"]
PIECES |= {
    "goodhart_gatehouse": fg(_house_piece("gatehouse", _gate).frame, lambda p: gatehouse(p, "gatehouse", _gate)),
    "goodhart_cut_house": fg((-192, -572, 112, 0), cut_house),
    "goodhart_port_wall": fg((-140, -452, 140, 0), port_wall),
    "goodhart_stall_fruit": fg((-104, -132, 104, 0), _stall((CREAM, (176, 74, 58)), _fruit)),
    "goodhart_stall_jars": fg((-104, -132, 104, 0), _stall((CREAM, GLAZE), _jars)),
    "goodhart_stall_dumplings": fg((-104, -132, 104, 0), _stall((CREAM, (214, 150, 64)), _dumplings)),
    "goodhart_tank": fg((-88, -224, 100, 0), tank),
    "goodhart_crocodile": fg((-120, -104, 120, 0), crocodile),
    "goodhart_lamp": fg((-24, -172, 48, 0), lamp),
    "goodhart_planter": fg((-52, -76, 52, 0), planter),
    "goodhart_records": fg(_wider(_house_piece("records", HOUSES["records"]).frame, 50, 20), lambda p: records_front(p, "records", HOUSES["records"])),
    "goodhart_prison": fg((-256, -448, 256, 0), prison_front),
    "goodhart_cell": fg((-100, -154, 100, 0), cell),
    "goodhart_visiting": fg((-80, -100, 80, 0), visiting),
    "goodhart_files": fg((-82, -238, 82, 0), files),
    "goodhart_computer": fg((-52, -182, 52, 0), computer),
    "goodhart_sorter": fg((-88, -220, 88, 0), sorter),
    "goodhart_tubes": fg((-54, -324, 54, 0), tubes),
    "goodhart_old_arch": fg((-134, -262, 134, 0), old_arch),
    "goodhart_lost_door": fg((-52, -128, 52, 4), street_plate),
    "goodhart_rock_low": fg((-84, -52, 84, 0), _rock([(-76, 0), (-62, -24), (-26, -42), (14, -36), (48, -44), (74, -14), (78, 0)], (-50, 10, 56))),
    "goodhart_rock_high": fg((-68, -124, 68, 0), _rock([(-60, 0), (-52, -46), (-28, -96), (-4, -116), (20, -88), (44, -50), (60, 0)], (-40, 30))),
    "goodhart_bathing_hut": fg((-64, -164, 64, 2), bathing_hut),
    "goodhart_deck_chair": fg((-38, -66, 34, 0), deck_chair),
}

WALKS: Dict[str, Tuple[Walk, ...]] = {f"goodhart_{name}": w.walks() for name, w in HOUSES.items()}
WALKS |= {
    "goodhart_cut_house": ((0, 80, STOREY), (0, 64, 2 * STOREY), (-176, 16, 3 * STOREY)),
    "goodhart_prison": ((-PRISON_W, PRISON_W, PRISON_H + 10),),
    **{f"goodhart_stall_{kind}": ((-96, 96, 128),) for kind in ("fruit", "jars", "dumplings")},
}

TARGETS = targets(PIECES, PAL)

__all__ = ["HOUSES", "PIECES", "TARGETS", "WALKS"]
