"""The two towns of Science (`docs/planning/game/two-towns.md`).

Two towns are the same to the last brick, because one of them is the control
group of a very old study and nobody was told which. One kit draws both: the
rooms place the same pieces at the same places. The houses come from the town
kit of the Art dimension (`art_town_props.house`) in white board, pale blue and
brass, with an instrument on each roof.

Animations: ``idle``, one frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict, Tuple

from ._district_props import Piece, targets
from ._toon_pen import blend, box, oval, path, poly
from .art_town_props import CONTOUR, GLASS, GOLD, IRON, PAL, PAPER, WARM, WOOD, WOOD_DARK, House, Style, Walk, _house_piece, fg, house, slab

WHITE, FROST, TEAL, INDIGO = (240, 242, 238), (196, 216, 226), (58, 124, 128), (64, 78, 128)
ORANGE, LAWN, LAWN_DARK = (232, 138, 72), (120, 176, 96), (62, 120, 88)

BOARD = Style(WHITE, FROST, TEAL, "plates", "gable", "sash", (PAPER, TEAL), GLASS, TEAL)
ROUND = Style(FROST, WHITE, INDIGO, "plates", "barrel", "round", (PAPER, ORANGE), GLASS)
CIVIC = Style(WHITE, FROST, INDIGO, "ashlar", "pediment", "sash", (PAPER, INDIGO), GLASS)


def _vane(p, x, y):
    """A cup-and-vane mast, the thing that every roof here has."""
    p.line(f"M {x},{y} V {y - 62}", 6)
    p.line(f"M {x},{y} V {y - 62}", 3, GOLD)
    p.line(f"M {x - 24},{y - 56} H {x + 24}", 3.4)
    for side in (-1, 1):
        p.shape(path([(x + side * 24, y - 64), (x + side * 24, y - 48), (x + side * 36, y - 56)], True), ORANGE, 2, 1.4, .8)


#: How far over the cornice a mast stands, for each kind of roof.
MAST = {"gable": 90, "tiles": 104, "barrel": 84, "pediment": 30}


def _with_vane(w: House):
    def draw(p, name):
        _vane(p, w.half * .55, -w.height - MAST[w.top or w.look.top])
        house(p, name, w)
    return draw


def study_hut(p):
    """Where the study is watched from: a box with one wide dark window."""
    for x in (-88, 88):
        p.shape(box(x - 7, -130, x + 7, 0, 1), IRON, 2.4, 3, 1.4)
    p.line("M -84,-20 L 84,-118 M 84,-20 L -84,-118", 3.4)
    p.shape(box(-112, -262, 112, -128, 4), FROST, 3, 9, 3)
    p.shape(box(-94, -236, 94, -172, 3), (44, 54, 82), 2.6, 0, 0, lambda: p.fill(poly([(-94, -172), (-60, -236), (-28, -236), (-62, -172)]), WARM, .2))
    slab(p, -128, -132, 128, -118, TEAL, 3, 2.6)
    slab(p, -128, -276, 128, -260, INDIGO, 4, 2.8)


def line_post(p):
    """A post of the line between the towns."""
    p.shape(box(-7, -96, 7, 0, 2), WHITE, 2.4, 3, 1.4)
    for y in (-88, -56, -24):
        p.fill(box(-5.6, y, 5.6, y + 15, 0), ORANGE)
    p.shape(oval(0, -102, 9), GOLD, 2.2, 2, 1.2)


def town_sign(p):
    for x in (-84, 84):
        p.shape(box(x - 6, -152, x + 6, 0, 2), WOOD, 2.4, 3, 1.4)
    p.shape(box(-108, -146, 108, -72, 6), INDIGO, 2.8, 6, 2.4)
    p.shape(box(-99, -137, 99, -81, 3), PAPER, 1.8, 0, 0)


def weather_box(p):
    """A louvred box on legs, for a thermometer that somebody reads at nine."""
    for a, b in ((-30, -24), (30, 24)):
        p.line(f"M {a},0 L {b},-62", 6)
        p.line(f"M {a},0 L {b},-62", 2.8, WOOD)
    p.shape(box(-38, -126, 38, -58, 2), WHITE, 2.6, 5, 2, lambda: [p.line(f"M -30,{y} H 30", 3, blend(WHITE, CONTOUR, .32)) for y in range(-116, -62, 10)])
    p.shape(poly([(-48, -124), (0, -144), (48, -124)]), TEAL, 2.6, 3, 1.4)


def lamp(p):
    p.shape(box(-11, -12, 11, 0, 2), INDIGO, 2.2, 3, 1.4)
    p.shape(box(-3.5, -164, 3.5, -10, 1), INDIGO, 2, 2, 1)
    p.shape(oval(0, -178, 19), (255, 238, 176), 2.4, 3, 1.4)
    slab(p, -12, -164, 12, -157, GOLD, 2, 2)


def planter(p):
    p.shape(box(-52, -30, 52, 0, 3), TEAL, 2.6, 5, 2)
    for i, x in enumerate(range(-40, 48, 16)):
        # One stem is measured, in each box.
        p.line(f"M {x},-28 V {-48 - (i % 3) * 7}", 3, LAWN_DARK)
        p.shape(oval(x, -52 - (i % 3) * 7, 7), (ORANGE, PAPER, LAWN)[i % 3], 2, 1.4, .8)
    p.shape(box(36, -74, 42, -28, 0), PAPER, 1.6, 0, 0)
    for y in range(-70, -32, 8):
        p.line(f"M 36,{y} h 4", 1.2)


def bench(p):
    for x in (-50, 50):
        p.shape(box(x - 4, -66, x + 4, 0, 1), IRON, 2, 2, 1)
    for y, hh in ((-66, 10), (-52, 9), (-34, 9)):
        slab(p, -62, y, 62, y + hh, WOOD, 2, 2.2)


HOUSES: Dict[str, House] = {
    "house": House(BOARD, 128, 2, -1), "round_house": House(ROUND, 112, 1, 1), "cafe": House(BOARD, 160, 1, -1, portal=0, board=True, top="tiles"),
    "hall": House(CIVIC, 160, 2, 1, portal=0, board=True),
}

PIECES: Dict[str, Piece] = {}
for _name, _w in HOUSES.items():
    _f = _house_piece(_name, _w).frame
    PIECES[f"study_{_name}"] = fg((_f[0], min(_f[1], -_w.height - 176), _f[2], _f[3]), lambda p, name=_name, w=_w: _with_vane(w)(p, name))
PIECES |= {
    "study_study_hut": fg((-136, -284, 136, 0), study_hut),
    "study_line_post": fg((-16, -116, 16, 0), line_post),
    "study_town_sign": fg((-116, -160, 116, 0), town_sign),
    "study_weather_box": fg((-56, -152, 56, 0), weather_box),
    "study_lamp": fg((-28, -204, 28, 0), lamp),
    "study_planter": fg((-60, -84, 60, 0), planter),
    "study_bench": fg((-72, -76, 72, 0), bench),
}

WALKS: Dict[str, Tuple[Walk, ...]] = {f"study_{name}": w.walks() for name, w in HOUSES.items()}
WALKS |= {"study_study_hut": ((-128, 128, 132), (-128, 128, 276))}

TARGETS = targets(PIECES, PAL)

__all__ = ["HOUSES", "PIECES", "TARGETS", "WALKS"]
