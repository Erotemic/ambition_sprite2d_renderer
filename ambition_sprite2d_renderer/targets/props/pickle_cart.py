"""The hand cart of Paradise Lost Pickles, where Dill sells what the factory
makes. It stands in the market of Brothlehem. The name is a sign of the room.

The piece is in world units: the ground is y = 0 and the cart is 112 wide.
"""
from __future__ import annotations

from typing import Dict

from ._district_props import Piece, targets
from ._toon_pen import box, oval, path, poly, toon

PAL = {
    "stone": (196, 178, 164), "stone_light": (234, 220, 200), "trim": (150, 112, 96), "dark": (34, 26, 40),
    "glass_top": (255, 236, 186), "glass_low": (236, 176, 116), "lamp": (255, 226, 160), "wood": (150, 100, 66),
    "leaf": (92, 140, 84), "iron": (70, 62, 74), "brass": (226, 168, 82), "glaze": (240, 228, 206),
}
INK, COOL, WARM = (34, 26, 40), (70, 50, 100), (255, 248, 226)
WOOD, WOOD_DARK, WOOD_LIGHT = (188, 128, 78), (120, 74, 54), (218, 164, 106)
GREEN, GREEN_DARK, PAPER, RUST = (156, 188, 112), (100, 138, 84), (250, 240, 218), (226, 104, 62)
JAR, SHINE, PICKLE, IRON = (188, 220, 190), (236, 248, 230), (96, 142, 62), (84, 80, 98)


def jar(p, x, foot, w, h, lid=RUST):
    """A jar of pickles that stands on a shelf."""
    def inside():
        for k in range(3):
            a = x-w/2+w*(k+.5)/3
            p.fill(oval(a, foot-h*.42, w*.15, h*.36), PICKLE)
    p.shape(box(x-w/2, foot-h, x+w/2, foot, 3), JAR, ink=2.4, shade=0, lit=0, marks=inside)
    p.line(f"M {x-w*.34},{foot-h*.78} L {x-w*.34},{foot-h*.4}", 1.6, SHINE)
    p.shape(box(x-w*.42, foot-h-5, x+w*.42, foot-h+1, 1.6), lid, ink=2.2, shade=0, lit=0)


def cart(p):
    # The awning is on two poles.
    for x in (12, 100):
        p.line(f"M {x},-44 L {x},-100", 3+4)
        p.line(f"M {x},-44 L {x},-100", 3, WOOD_LIGHT)
    # The jars on the counter, and the handle at the end.
    for x, w, h, lid in ((28, 17, 20, RUST), (48, 14, 15, PAPER), (67, 17, 22, RUST), (86, 13, 14, PAPER)):
        jar(p, x, -46, w, h, lid)
    p.line("M 104,-34 L 120,-40", 4+4)
    p.line("M 104,-34 L 120,-40", 4, WOOD_LIGHT)
    p.shape(box(6, -42, 106, -14, 3), WOOD, ink=3, shade=(-4, 4), lit=0, dark=WOOD_DARK)
    p.line("M 8,-28 L 104,-28", 1.6, WOOD_DARK)
    p.shape(box(1, -48, 111, -40, 3), WOOD_LIGHT, ink=3, shade=(0, 3), lit=0, dark=WOOD)
    p.line("M 98,-14 L 98,-3", 4+4)
    p.line("M 98,-14 L 98,-3", 4, WOOD_DARK)
    p.shape(oval(30, -14, 13.4), WOOD_LIGHT, ink=3, shade=0, lit=0)
    p.fill(oval(30, -14, 8.6), WOOD_DARK)
    p.line("M 30,-22.6 L 30,-5.4 M 21.4,-14 L 38.6,-14", 3, WOOD_LIGHT)
    p.shape(oval(30, -14, 3.6), IRON, ink=2, shade=0, lit=0)
    # The awning, in stripes with round ends.
    n, a, b = 6, 0, 112
    s = (b-a)/n
    top = [(a+9, -118), (b-9, -118)]
    for i in range(n):
        x0, x1 = a+i*s, a+(i+1)*s
        t0, t1 = (top[0][0]+(top[1][0]-top[0][0])*k/n for k in (i, i+1))
        p.shape(f"M {t0:.1f},-118 L {t1:.1f},-118 L {x1:.1f},-98 Q {(x0+x1)/2:.1f},-88 {x0:.1f},-98 Z", GREEN if i % 2 == 0 else PAPER, ink=2.8, shade=0, lit=0)


PIECES: Dict[str, Piece] = {"dill_pickle_cart": Piece((-6, -124, 126, 2), toon(cart, INK, COOL, WARM))}
TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
