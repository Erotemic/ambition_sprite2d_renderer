"""The old city of Goodhart, the capital of Administration
(`docs/planning/game/administration-dimension.md`).

The Gateport ate most of the old city. What is left is crooked: ochre plaster,
green glazed tiles, and the long snouts of the gators who laid out the first
streets. The houses come from the town kit of the Art dimension
(`art_town_props.house`) in a style of their own, so a building is a climb
here too, and `WALKS` gives the top of each awning, balcony and cornice.

What only this city has is drawn here: the house that the Gateport cut
through, the stalls, the cultivation tank, the stone crocodile and the wall of
the Gateport itself.

Animations: ``idle``, one frame each. No drop shadows.
"""

from __future__ import annotations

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


HOUSES: Dict[str, House] = {
    "house_a": House(OLD, 128, 2, -1), "house_b": House(CLAY_HOUSE, 112, 3, 1), "house_c": House(CLAY_HOUSE, 128, 1, -1),
    "rooms": House(OLD, 176, 3, 1, portal=0, board=True), "kitchen": House(CLAY_HOUSE, 160, 2, -1, portal=0, board=True, top="tiles"),
    "gatehouse": House(CIVIC, 176, 2, 1, portal=0),
}

PIECES: Dict[str, Piece] = {f"goodhart_{name}": _house_piece(name, w) for name, w in HOUSES.items() if name != "gatehouse"}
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
}

WALKS: Dict[str, Tuple[Walk, ...]] = {f"goodhart_{name}": w.walks() for name, w in HOUSES.items()}
WALKS |= {
    "goodhart_cut_house": ((0, 80, STOREY), (0, 64, 2 * STOREY), (-176, 16, 3 * STOREY)),
    **{f"goodhart_stall_{kind}": ((-96, 96, 128),) for kind in ("fruit", "jars", "dumplings")},
}

TARGETS = targets(PIECES, PAL)

__all__ = ["HOUSES", "PIECES", "TARGETS", "WALKS"]
