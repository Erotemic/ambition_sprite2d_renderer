"""Colors and drawing functions for the Gate Administration props."""

import math

import numpy as np

from ...gate_administration_mark import PLAIN, Mark, mark_points

SMALLEST_MARK = 5.0                 # with a smaller radius its bar and feet cannot be seen

PAL = {
    "stone": (214, 206, 220), "stone_light": (240, 234, 244), "trim": (226, 184, 92), "dark": (24, 26, 40),
    "glass_top": (170, 214, 250), "glass_low": (60, 80, 120), "lamp": (255, 222, 160), "wood": (120, 80, 56),
    "leaf": (90, 140, 90), "iron": (40, 46, 70), "brass": (226, 184, 92), "glaze": (230, 200, 150),
}

STONE = (214, 206, 220)
STONE_LIGHT = (240, 234, 244)
NAVY = (40, 50, 96)
NAVY_LIGHT = (80, 96, 160)
GOLD = (226, 184, 92)
GOLD_LIGHT = (255, 226, 150)
STEEL = (70, 84, 120)
STEEL_LIGHT = (120, 136, 176)
STEEL_DARK = (36, 44, 70)
IRON = (40, 46, 70)
GLASS = (170, 214, 250)
WOOD = (130, 86, 56)
WOOD_DARK = (80, 50, 34)
MAROON = (118, 40, 62)
PAPER = (240, 234, 220)
PLAZA_INK = (61, 51, 69)
STONE_MID = (182, 173, 190)
STONE_SHADE = (116, 110, 136)
BRONZE = (154, 113, 63)
BRONZE_DARK = (101, 76, 54)


def rivet(p, x, y, r=1.8):
    p.ellipse(x, y, r, r, STEEL_DARK)
    p.ellipse(x - .4, y - .5, r * .53, r * .53, STEEL_LIGHT)


def paint_layer(c, draw):
    """Paint one opaque layer at the town canvas resolution."""
    from PIL import Image, ImageDraw
    from ._town_kit import Pen

    layer = Image.new('RGBA', (c.W, c.H))
    # Opaque source-over shapes can be replaced directly; no translucent
    # brush strokes or erasure on the shared Canvas are performed here.
    draw(Pen(ImageDraw.Draw(layer), c.k, o=c.o))  # raw-draw-ok: opaque local layer
    a = np.asarray(layer)
    c.paint(a[:, :, 3].astype(np.float32) / 255., a[:, :, :3])


def outline(p, pts, color, edge=PLAZA_INK, width=2.):
    p.poly(pts, color)
    p.line(pts + [pts[0]], width, edge)


def triangle(p, x, y, r, color=GOLD):
    """The mark of the Gate Administration (``gate_administration_mark``). Where it is very small it is only its delta."""
    for q in mark_points((x, y), r, Mark() if r >= SMALLEST_MARK else PLAIN): p.poly(q, color)

