"""The props of the Art dimension (`art.ldtk`).

The keys and the doors of the colour gate, and the scenery of the plaza and
the garden, drawn in the cel style of the dimension's cast
(`targets/characters/_art_cast_kit.py`).

- ``art_pigment_<colour>``: a key. A jar of pigment that glows, with a cork
  and a paper label; a `PickupSpawn` draws its ``idle`` row (a slow bob
  and a glint across the glass). Cyan, magenta and yellow are the three
  primaries a painter mixes every other colour from.
- ``art_colour_gate_<colour>``: a door (the look of a `LockWall` of 32 by
  128 world units, drawn at 3 to 1). A slab of canvas in a gold frame,
  painted in its colour, with a stencil cut through it: the shape of the
  jar of that colour's label.
- ``art_drain_grate``: the look of the plaza's drain (a `LockWall` of 64 by
  64 world units, drawn at 3 to 1): an iron grate in the floor, stained with
  the ink that comes up through it.
- ``art_palette_lift``: the look of a lift (a `MovingPlatform` whose
  ``visual`` it is): a painter's palette seen from its edge, with blobs of
  paint on its top. Its top surface is row ``PALETTE_TOP`` of the frame
  (`data/platform_looks.ron`).
- ``art_easel_fruit``, ``art_easel_fruit_begun``, ``art_easel_block``,
  ``art_fruit_stand``: a still-life class, its sitter, and one pupil from the
  Life field.
- ``art_easel``, ``art_giant_crayon``, ``art_paint_pots``: scenery (a
  `Prop`): an easel with a canvas on it that somebody has started, a crayon
  as tall as a door, a heap of pots of paint with paint run out of them.

Animations: ``idle``. No drop shadows: the game draws them.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Dict, List, Tuple

from ...authoring.sheet_build import build_sheet
from ..characters import _art_cast_kit as K
from ._district_props import Piece, targets
from . import _held_prop_common as hp

#: Each primary: its colour, its light, its dark, and the shape of its stencil.
PRIMARIES = {
    "cyan": (K.CYAN, K.CYAN_LIGHT, (16, 120, 160, 255), "circle"),
    "magenta": (K.MAGENTA, K.MAGENTA_LIGHT, (140, 20, 104, 255), "star"),
    "yellow": (K.YELLOW, (255, 240, 160, 255), (196, 140, 10, 255), "triangle"),
}

KEY_FRAME = (96, 96)
KEY_ROWS: List[Tuple[str, int, int]] = [("idle", 8, 110)]
DOOR_FRAME = (96, 384)
STILL: List[Tuple[str, int, int]] = [("idle", 1, 1000)]


def _stencil(shape: str, cx: float, cy: float, r: float) -> List[Tuple[float, float]]:
    if shape == "circle":
        return K.ellipse_points(cx, cy, r, r, 28)
    if shape == "triangle":
        return [(cx, cy - r), (cx + r * 0.95, cy + r * 0.7), (cx - r * 0.95, cy + r * 0.7)]
    pts = []
    for k in range(10):
        a = -math.pi / 2.0 + k * math.pi / 5.0
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


# ---------------------------------------------------------------------------
# Keys: jars of pigment.
# ---------------------------------------------------------------------------


def _draw_pigment(colour: str, i: int, n: int):
    base, light, dark, shape = PRIMARIES[colour]
    t = i / float(n)
    f = K.Frame(KEY_FRAME)
    cx, cy = 48.0, 50.0 + 3.0 * math.sin(math.tau * t)
    # The glow of the pigment round the jar.
    f.glow(cx, cy + 4.0, 26.0, K.alpha(base, 0.30))
    # The jar: round shoulders, a neck, a cork.
    jar = [(cx - 15.0, cy + 18.0), (cx + 15.0, cy + 18.0), (cx + 17.0, cy + 2.0), (cx + 13.0, cy - 10.0), (cx + 7.0, cy - 14.0),
           (cx - 7.0, cy - 14.0), (cx - 13.0, cy - 10.0), (cx - 17.0, cy + 2.0)]
    f.poly(jar, K.alpha((230, 240, 255, 255), 1.0))
    f.poly([(cx - 15.0, cy + 18.0), (cx + 15.0, cy + 18.0), (cx + 16.6, cy - 2.0), (cx - 16.6, cy - 2.0)], base, body=False)
    f.poly([(cx + 8.0, cy + 18.0), (cx + 15.0, cy + 18.0), (cx + 16.6, cy - 2.0), (cx + 10.0, cy - 2.0)], dark, body=False)
    f.ellipse(cx, cy - 2.0, 16.6, 3.0, light, body=False)
    f.poly([(cx - 7.0, cy - 14.0), (cx + 7.0, cy - 14.0), (cx + 7.0, cy - 19.0), (cx - 7.0, cy - 19.0)], (230, 240, 255, 255))
    f.poly([(cx - 6.0, cy - 18.0), (cx + 6.0, cy - 18.0), (cx + 5.0, cy - 25.0), (cx - 5.0, cy - 25.0)], K.WOOD)
    f.ink([(cx - 5.0, cy - 21.0), (cx + 5.0, cy - 21.0)], 0.7, K.WOOD_DARK)
    # A paper label with the shape of its colour's stencil on it.
    f.poly([(cx - 10.0, cy + 2.0), (cx + 8.0, cy + 2.0), (cx + 8.0, cy + 13.0), (cx - 10.0, cy + 13.0)], K.PAPER, body=False)
    f.poly(_stencil(shape, cx - 1.0, cy + 7.5, 4.2), K.INK, body=False)
    # The glint that goes across the glass.
    gx = cx - 18.0 + 36.0 * t
    if abs(gx - cx) < 16.0:
        f.ink([(gx - 2.0, cy + 14.0), (gx + 3.0, cy - 8.0)], 1.6, K.alpha(K.WHITE, 0.85))
    f.ink([(cx - 12.0, cy - 6.0), (cx - 13.0, cy + 6.0)], 1.4, K.alpha(K.WHITE, 0.7))
    return f.finish(width=1.4)


# ---------------------------------------------------------------------------
# Doors: the colour gate.
# ---------------------------------------------------------------------------


def _draw_gate(colour: str):
    base, light, dark, shape = PRIMARIES[colour]
    w, h = DOOR_FRAME
    f = K.Frame(DOOR_FRAME)
    # The gold frame, from the top of the box to its foot: no gap at either end.
    f.poly([(4.0, 0.0), (w - 4.0, 0.0), (w - 4.0, h), (4.0, h)], K.GOLD)
    f.poly([(w - 14.0, 0.0), (w - 4.0, 0.0), (w - 4.0, h), (w - 14.0, h)], K.GOLD_DARK, body=False)
    for y in (24.0, h - 24.0):
        f.ink([(4.0, y), (w - 4.0, y)], 1.4, K.GOLD_DARK)
        for x in (16.0, w / 2.0, w - 16.0):
            f.ellipse(x, y - 10.0, 3.6, 3.6, K.shade(K.GOLD, 1.2), body=False)
    # The canvas in the frame, painted in its colour, darker to the foot.
    f.poly([(14.0, 30.0), (w - 14.0, 30.0), (w - 14.0, h - 30.0), (14.0, h - 30.0)], base, body=False)
    f.poly([(w - 30.0, 30.0), (w - 14.0, 30.0), (w - 14.0, h - 30.0), (w - 30.0, h - 30.0)], dark, body=False)
    # Brush strokes on the paint: the marks of a hand, not a machine.
    for k in range(7):
        y = 50.0 + k * 42.0
        f.ink([(20.0, y), (40.0, y - 6.0), (66.0, y + 2.0)], 2.2, K.alpha(light, 0.7))
    # Paint that has run down from the head of the canvas.
    for k, (x, length) in enumerate(((22.0, 46.0), (36.0, 22.0), (52.0, 64.0), (68.0, 30.0))):
        f.limb([(x, 30.0), (x, 30.0 + length)], 4.0, light, body=False)
    # The stencil: its shape cut through the canvas, dark, with a lit rim,
    # the lock that the jar of this colour opens.
    cy = h / 2.0
    hole = _stencil(shape, w / 2.0, cy, 24.0)
    f.poly(K.grow(hole, 4.0), K.GOLD, body=False)
    f.poly(hole, K.INK, body=False)
    f.glow_poly(K.grow(hole, -6.0), K.alpha(base, 0.55))
    return f.finish(width=1.6, glow_blur=2.0)


# ---------------------------------------------------------------------------
# Scenery.
# ---------------------------------------------------------------------------

EASEL_FRAME = (128, 176)
CRAYON_FRAME = (64, 256)
POTS_FRAME = (144, 96)


GRATE_FRAME = (192, 192)


def _draw_grate():
    w, h = GRATE_FRAME
    # A margin inside the frame: the outline is drawn round the grate, and
    # art that touches the edge of the frame is cut.
    m = 6.0
    f = K.Frame(GRATE_FRAME)
    iron, iron_dark = (96, 92, 118, 255), (54, 50, 74, 255)
    f.poly([(m, m), (w - m, m), (w - m, h - m), (m, h - m)], iron_dark)
    for k in range(6):
        x = m + 10.0 + k * 31.0
        f.poly([(x, m), (x + 13.0, m), (x + 13.0, h - m), (x, h - m)], iron, body=False)
        f.ink([(x + 2.0, m), (x + 2.0, h - m)], 1.4, K.shade(iron, 1.3))
    for y in (m + 6.0, h - m - 18.0):
        f.poly([(m, y), (w - m, y), (w - m, y + 12.0), (m, y + 12.0)], iron, body=False)
    # Ink that came up through the bars and dried on them.
    for x, length in ((40.0, 60.0), (104.0, 96.0), (150.0, 40.0)):
        f.limb([(x, 24.0), (x, 24.0 + length)], 6.0, K.MAGENTA, body=False)
    f.glow(w / 2.0, h / 2.0, 60.0, K.alpha(K.MAGENTA, 0.18))
    return f.finish(width=1.6, glow_blur=3.0)


PALETTE_FRAME = (192, 64)
#: The platform's top: the row of the frame the palette's top is on, and the
#: span of its width (`data/platform_looks.ron` repeats these numbers).
PALETTE_TOP = 20.0
PALETTE_SPAN = (16.0, 176.0)


def _draw_palette():
    w, h = PALETTE_FRAME
    f = K.Frame(PALETTE_FRAME)
    x0, x1 = PALETTE_SPAN
    top = PALETTE_TOP
    # The board: thick at its middle, thin at its ends, with the hole for a
    # thumb at its left.
    board = [(x0, top), (x1, top), (x1 + 6.0, top + 6.0), (x1 - 8.0, top + 16.0), (x0 + 30.0, top + 18.0), (x0 - 6.0, top + 8.0)]
    f.poly(board, K.WOOD)
    f.poly([(x0 + 30.0, top + 12.0), (x1 - 8.0, top + 10.0), (x1 - 8.0, top + 16.0), (x0 + 30.0, top + 18.0)], K.WOOD_DARK, body=False)
    f.ink([(x0, top + 1.2), (x1, top + 1.2)], 1.2, K.shade(K.WOOD, 1.35))
    f.ellipse(x0 + 18.0, top + 8.0, 6.0, 3.6, K.INK, body=False)
    # Blobs of paint along its top, standing a little over the surface.
    for k, colour in enumerate((K.MAGENTA, K.YELLOW, K.CYAN, K.WHITE, K.VIOLET, (255, 130, 60, 255))):
        x = x0 + 40.0 + k * 21.0
        f.ellipse(x, top + 1.0, 7.0, 3.4, colour, body=False)
        f.ellipse(x - 2.0, top - 0.4, 2.6, 1.2, K.alpha(K.WHITE, 0.7), body=False)
    # A brush laid across it.
    f.limb([(x0 + 26.0, top - 2.0), (x1 - 40.0, top - 6.0)], 2.6, K.WOOD_DARK)
    f.ellipse(x1 - 36.0, top - 6.4, 4.0, 2.4, K.MAGENTA)
    return f.finish(width=1.4)


def _picture_portal(f):
    """A picture that somebody started, of the plaza's portal."""
    f.poly([(26.0, 74.0), (102.0, 74.0), (102.0, 110.0), (26.0, 110.0)], K.alpha((180, 220, 240, 255), 1.0), body=False)
    f.ellipse(64.0, 62.0, 18.0, 22.0, K.MAGENTA_LIGHT, body=False)
    f.ellipse(64.0, 62.0, 11.0, 14.0, K.CYAN_LIGHT, body=False)
    f.ellipse(64.0, 62.0, 5.0, 6.0, K.YELLOW, body=False)
    f.ink([(30.0, 96.0), (50.0, 90.0), (72.0, 98.0), (98.0, 92.0)], 2.0, K.alpha(K.VIOLET, 0.8))
    # Unfinished: a corner of the canvas is still pencil.
    for k in range(4):
        f.ink([(80.0 + k * 5.0, 28.0), (100.0, 46.0 - k * 4.0)], 0.6, K.alpha(K.INK, 0.4))


#: The fruit in the bowl: (x, y, radius, colour), from the bowl's middle.
FRUIT = ((-15.0, -9.0, 8.5, (206, 58, 52, 255)), (14.0, -9.0, 8.5, (232, 142, 40, 255)), (0.0, -10.0, 9.0, (120, 168, 62, 255)),
         (-7.0, -20.0, 7.5, (238, 196, 66, 255)))


def _fruit_bowl(f, cx, cy, s, bowl):
    """A bowl of fruit, its rim's middle at (cx, cy)."""
    at = lambda x, y: (cx + x * s, cy + y * s)
    # A bunch of grapes over the edge, behind the apples.
    for x, y in ((17.0, -17.0), (22.0, -12.0), (24.0, -5.0), (18.0, -9.0), (12.0, -20.0)):
        f.ellipse(*at(x, y), 4.2 * s, 4.2 * s, (112, 62, 142, 255), body=False)
        f.ellipse(*at(x - 1.2, y - 1.4), 1.3 * s, 1.3 * s, (176, 130, 204, 255), body=False)
    for x, y, r, col in FRUIT:
        f.ellipse(*at(x, y), r * s, r * s, K.shade(col, 0.72), body=False)
        f.ellipse(*at(x - 0.8, y - 0.9), r * 0.86 * s, r * 0.86 * s, col, body=False)
        f.ellipse(*at(x - r * 0.35, y - r * 0.4), r * 0.26 * s, r * 0.2 * s, K.shade(col, 1.45), body=False)
        f.ink([at(x, y - r * 0.8), at(x + 1.5, y - r - 3.0)], 1.1 * s, K.WOOD_DARK)
    f.poly([at(-28, -2), at(28, -2), at(21, 12), at(9, 18), at(-9, 18), at(-21, 12)], bowl, body=False)
    f.poly([at(6, -2), at(28, -2), at(21, 12), at(9, 18), at(2, 18)], K.shade(bowl, 0.78), body=False)
    f.poly([at(-12, 18), at(12, 18), at(15, 23), at(-15, 23)], K.shade(bowl, 0.86), body=False)
    f.limb([at(-28, -2), at(28, -2)], 3.0 * s, K.shade(bowl, 1.2), body=False)


def _picture_ground(f, wall, cloth):
    f.poly([(26.0, 24.0), (102.0, 24.0), (102.0, 110.0), (26.0, 110.0)], wall, body=False)
    f.poly([(26.0, 86.0), (102.0, 82.0), (102.0, 110.0), (26.0, 110.0)], cloth, body=False)
    # The weight of a hand in the paint.
    for k in range(5):
        f.ink([(30.0 + k * 14.0, 34.0 + (k % 3) * 9.0), (39.0 + k * 13.0, 31.0 + (k % 3) * 9.0)], 1.6, K.alpha(K.shade(wall, 1.12), 0.8))
        f.ink([(30.0 + k * 14.0, 104.0 - (k % 2) * 6.0), (42.0 + k * 13.0, 102.0 - (k % 2) * 6.0)], 1.4, K.alpha(K.shade(cloth, 1.14), 0.8))


def _picture_fruit(f):
    """A still life: the bowl of fruit, as it is."""
    _picture_ground(f, (112, 92, 84, 255), (196, 176, 146, 255))
    _fruit_bowl(f, 64.0, 74.0, 1.05, (86, 122, 158, 255))


def _picture_fruit_begun(f):
    """The same bowl by a slower hand: its outline, and one apple done."""
    x, y, s = 62.0, 72.0, 1.15
    at = lambda u, v: (x + u * s, y + v * s)
    for u, v, r, col in FRUIT:
        ring = K.ellipse_points(*at(u, v), r * s, r * s, 24)
        f.ink([*ring, ring[0]], 0.9, K.alpha(K.INK, 0.55))
    u, v, r, col = FRUIT[0]
    f.ellipse(*at(u, v), r * s, r * s, col, body=False)
    f.ink([at(-28, -2), at(28, -2), at(21, 12), at(9, 18), at(-9, 18), at(-21, 12), at(-28, -2)], 1.0, K.alpha(K.INK, 0.6))
    f.ink([(28.0, 98.0), (100.0, 95.0)], 0.8, K.alpha(K.INK, 0.4))


def _picture_block(f):
    """A still life: the block of the Life field, two cells by two."""
    _picture_ground(f, (34, 40, 58, 255), (62, 70, 92, 255))
    for k in range(1, 6):
        f.ink([(26.0 + 12.7 * k, 24.0), (26.0 + 12.7 * k, 110.0)], 0.5, K.alpha((120, 140, 170, 255), 0.35))
        f.ink([(26.0, 24.0 + 14.3 * k), (102.0, 24.0 + 14.3 * k)], 0.5, K.alpha((120, 140, 170, 255), 0.35))
    for i in (0, 1):
        for j in (0, 1):
            x0, y0 = 43.0 + 22.0 * i, 45.0 + 22.0 * j
            f.poly([(x0, y0), (x0 + 20.0, y0), (x0 + 20.0, y0 + 20.0), (x0, y0 + 20.0)], (121, 220, 255, 255), body=False)
            f.poly([(x0 + 14.0, y0), (x0 + 20.0, y0), (x0 + 20.0, y0 + 20.0), (x0, y0 + 20.0), (x0, y0 + 15.0), (x0 + 14.0, y0 + 15.0)],
                   (78, 160, 196, 255), body=False)
            f.ink([(x0 + 3.0, y0 + 4.0), (x0 + 11.0, y0 + 3.0)], 1.6, (226, 250, 255, 255))
            f.poly([(x0 + 6.0, y0 + 6.5), (x0 + 13.0, y0 + 6.5), (x0 + 13.0, y0 + 13.5), (x0 + 6.0, y0 + 13.5)], (30, 32, 64, 255), body=False)


BOWL_FRAME = (96, 160)


def _draw_fruit_stand():
    """The sitter: a bowl of fruit on a stand under a cloth."""
    w, h = BOWL_FRAME
    f = K.Frame(BOWL_FRAME)
    foot = h - 5.0
    for x in (20.0, 76.0):
        f.limb([(x, foot), (x + (6.0 if x < 48 else -6.0), 84.0)], 5.0, K.WOOD_DARK)
    cloth = [(12.0, 72.0), (84.0, 72.0), (88.0, 116.0), (78.0, 108.0), (68.0, 122.0), (56.0, 110.0), (44.0, 126.0), (32.0, 110.0), (20.0, 120.0), (8.0, 108.0)]
    f.poly(cloth, K.PAPER)
    for x, y in ((24.0, 112.0), (44.0, 120.0), (62.0, 113.0), (76.0, 106.0)):
        f.ink([(x, 76.0), (x + 1.5, y)], 1.6, K.PAPER_SHADE)
    f.poly([(12.0, 72.0), (84.0, 72.0), (85.0, 78.0), (11.0, 78.0)], K.WHITE, body=False)
    f.poly([(20.0, 46.0), (76.0, 46.0), (66.0, 66.0), (62.0, 71.0), (34.0, 71.0), (30.0, 66.0)], (86, 122, 158, 255))
    for x, y, r, _col in FRUIT:
        f.ellipse(48.0 + x, 48.0 + y, r, r, _col)
    _fruit_bowl(f, 48.0, 48.0, 1.0, (86, 122, 158, 255))
    return f.finish(width=1.6)


def _draw_easel(picture=_picture_portal):
    w, h = EASEL_FRAME
    f = K.Frame(EASEL_FRAME)
    foot = h - 6.0
    # The three legs and the ledge the canvas stands on.
    f.limb([(30.0, foot), (62.0, 14.0)], 5.0, K.WOOD)
    f.limb([(98.0, foot), (66.0, 14.0)], 5.0, K.WOOD)
    f.limb([(64.0, 14.0), (78.0, foot - 4.0)], 4.0, K.WOOD_DARK)
    f.limb([(30.0, 112.0), (98.0, 112.0)], 4.0, K.WOOD)
    # The canvas and the picture on it.
    f.poly([(26.0, 24.0), (102.0, 24.0), (102.0, 110.0), (26.0, 110.0)], K.PAPER)
    picture(f)
    f.ink([(26.0, 24.0), (102.0, 24.0), (102.0, 110.0), (26.0, 110.0), (26.0, 24.0)], 1.4, K.PAPER_SHADE)
    # A brush on the ledge.
    f.limb([(70.0, 108.0), (96.0, 104.0)], 2.2, K.WOOD_DARK)
    f.ellipse(98.0, 104.0, 3.0, 2.0, K.MAGENTA)
    return f.finish(width=1.6)


def _draw_crayon():
    w, h = CRAYON_FRAME
    f = K.Frame(CRAYON_FRAME)
    foot, top, tip = h - 4.0, 50.0, 6.0
    body = [(10.0, foot), (54.0, foot), (54.0, top), (40.0, tip + 10.0), (32.0, tip), (24.0, tip + 10.0), (10.0, top)]
    f.poly(body, K.MAGENTA)
    f.poly([(40.0, foot), (54.0, foot), (54.0, top), (40.0, tip + 10.0), (34.0, tip + 4.0), (40.0, top)], K.shade(K.MAGENTA, 0.75), body=False)
    # The paper wrapper with its bands and its name.
    f.poly([(10.0, 90.0), (54.0, 90.0), (54.0, 200.0), (10.0, 200.0)], K.PAPER, body=False)
    for y in (96.0, 194.0):
        f.limb([(10.0, y), (54.0, y)], 3.0, K.MAGENTA, body=False)
    f.ink([(18.0, 120.0), (18.0, 170.0)], 3.0, K.alpha(K.VIOLET, 0.7))
    f.ink([(26.0, 130.0), (34.0, 130.0), (30.0, 160.0)], 1.4, K.alpha(K.INK, 0.5))
    f.poly([(40.0, 90.0), (54.0, 90.0), (54.0, 200.0), (40.0, 200.0)], K.alpha(K.PAPER_SHADE, 1.0), body=False)
    # Its point is worn flat on one side: somebody used it.
    f.poly([(24.0, tip + 10.0), (32.0, tip), (34.0, tip + 14.0)], K.MAGENTA_LIGHT, body=False)
    return f.finish(width=1.8)


def _draw_pots():
    w, h = POTS_FRAME
    f = K.Frame(POTS_FRAME)
    foot = h - 9.0
    # The paint that has run out on the ground, under the pots.
    f.ellipse(96.0, foot - 2.0, 40.0, 5.0, K.CYAN)
    f.ellipse(40.0, foot - 2.0, 26.0, 4.0, K.MAGENTA)
    for x, y, r, colour in ((30.0, foot, 18.0, K.YELLOW), (66.0, foot, 22.0, K.MAGENTA), (48.0, foot - 36.0, 15.0, K.CYAN)):
        top = y - r * 2.0
        f.poly([(x - r, y), (x + r, y), (x + r, top), (x - r, top)], K.STEEL)
        f.poly([(x + r * 0.4, y), (x + r, y), (x + r, top), (x + r * 0.4, top)], K.STEEL_SHADE, body=False)
        f.ellipse(x, top, r, r * 0.3, K.shade(K.STEEL, 0.8))
        f.ellipse(x, top, r * 0.82, r * 0.22, colour, body=False)
        for k in range(3):
            dx = x - r * 0.6 + k * r * 0.5
            f.limb([(dx, top), (dx, top + 6.0 + 5.0 * k)], 3.0, colour, body=False)
        f.ink([(x - r, top + r * 0.6), (x + r, top + r * 0.6)], 1.0, K.STEEL_SHADE)
    # One pot on its side, its paint run out across the ground.
    f.poly([(96.0, foot), (136.0, foot), (136.0, foot - 22.0), (96.0, foot - 22.0)], K.STEEL)
    f.ellipse(96.0, foot - 11.0, 5.0, 11.0, K.shade(K.STEEL, 0.8))
    f.ellipse(96.0, foot - 11.0, 3.6, 8.4, K.CYAN, body=False)
    return f.finish(width=1.6)


def _plaza_paintings(c, _kit):
    """The two paintings on the gallery's high table: the tables are the
    room's walks and Structure cells."""
    dark, light = (89, 53, 83), (229, 164, 108)
    for x, sky, hills in (
        (2025, (249, 218, 172), (169, 98, 175)),
        (2094, (191, 230, 233), (89, 166, 162)),
    ):
        c.put(c.mask(lambda p: p.rect(x - 4, 818, x + 49, 858)), dark)
        c.put(c.mask(lambda p: p.rect(x - 2, 820, x + 47, 856)), light)
        c.put(c.mask(lambda p: p.rect(x + 2, 824, x + 43, 852)), sky)
        c.put(c.mask(lambda p: p.poly([(x + 2, 852), (x + 14, 835), (x + 28, 847),
                                     (x + 39, 831), (x + 43, 837), (x + 43, 852)])), hills)
        c.put(c.mask(lambda p: p.ellipse(x + 25, 831, 4)), (253, 241, 190))
        c.put(c.mask(lambda p: p.rect(x + 19, 858, x + 23, 864)), dark)


def _cliffs_fold(c, _kit):
    ink = (82, 81, 108)
    edge = [(2368, 896), (2592, 896), (2580, 910), (2564, 908), (2546, 919),
            (2506, 915), (2474, 922), (2434, 914), (2400, 919), (2380, 907)]
    c.put(c.mask(lambda p: p.poly(edge)), (234, 222, 191))
    c.put(c.mask(lambda p: p.poly([(2368, 896), (2486, 896), (2474, 922), (2434, 914),
                                 (2400, 919), (2380, 907)])), (252, 245, 219))
    c.put(c.mask(lambda p: p.poly([(2525, 896), (2592, 896), (2580, 910), (2564, 908),
                                 (2546, 919)])), (192, 220, 226))
    c.put(c.mask(lambda p: p.line(edge + edge[:1], 1.5)), ink)
    c.put(c.mask(lambda p: p.line([(2486, 896), (2474, 922)], 1.6)), (166, 144, 127))
    c.put(c.mask(lambda p: [p.line([(x, 902), (x + 10, 911)], 1) for x in range(2392, 2465, 12)]), (138, 163, 187))
    c.put(c.mask(lambda p: p.line([(2498, 903), (2514, 908), (2532, 908)], 1.2)), (138, 163, 187))


def _garden_bust(c, _kit):
    """The bust on the scaffold's top deck: the scaffold is the room's walks
    and Structure cells."""
    stone = [(1473, 696), (1477, 682), (1471, 671), (1474, 661), (1484, 651),
             (1502, 655), (1510, 666), (1506, 678), (1498, 684), (1503, 696)]
    c.put(c.mask(lambda p: p.poly(stone)), (216, 211, 221))
    c.put(c.mask(lambda p: p.line(stone + stone[:1], 1.4)), (116, 104, 132))
    c.put(c.mask(lambda p: p.poly([(1492, 653), (1502, 655), (1510, 666),
                                 (1506, 678), (1498, 684), (1503, 696), (1493, 696)])), (185, 172, 198))
    c.put(c.mask(lambda p: p.rect(1468, 696, 1508, 704)), (165, 152, 181))


def _caverns_cork(c, _kit):
    x, y = 2928, 928
    c.put(c.mask(lambda p: p.rect(x, y + 6, x + 48, y + 32)), (37, 23, 75))
    c.put(c.mask(lambda p: p.rect(x + 4, y + 9, x + 44, y + 31)), (86, 48, 114))
    c.put(c.mask(lambda p: p.rect(x + 10, y + 15, x + 31, y + 29)), (224, 201, 177))
    c.put(c.mask(lambda p: p.poly([(x + 21, y + 17), (x + 17, y + 23), (x + 18, y + 26),
                                 (x + 23, y + 26), (x + 24, y + 23)])), (107, 43, 107))
    c.put(c.mask(lambda p: p.line([(x + 39, y + 11), (x + 39, y + 26)], 2)), (102, 159, 197))
    c.put(c.mask(lambda p: p.rect(x, y, x + 48, y + 9)), (196, 139, 100))
    c.put(c.mask(lambda p: p.rect(x, y, x + 48, y + 2)), (246, 200, 140))
    c.put(c.mask(lambda p: p.rect(x, y + 7, x + 48, y + 9)), (137, 86, 83))
    for dx, dy in ((7, 4), (18, 3), (27, 5), (37, 4), (42, 5)):
        c.put(c.mask(lambda p: p.ellipse(x + dx, y + dy, 1.3, 0.8)), (137, 86, 83))


def _staging_sketches(c, _kit):
    """The three sketches propped on the staging's decks: the decks are the
    room's walks and Structure cells."""
    shade = (99, 65, 99)
    for x, y, colour in ((553, 454, (203, 131, 170)), (869, 390, (104, 177, 186)),
                         (1108, 454, (232, 179, 95))):
        c.put(c.mask(lambda p: p.rect(x, y, x + 57, y + 24)), shade)
        c.put(c.mask(lambda p: p.rect(x + 3, y + 3, x + 54, y + 21)), (245, 228, 203))
        path = [(x + 10, y + 16), (x + 20, y + 9), (x + 29, y + 12), (x + 39, y + 7), (x + 49, y + 11)]
        c.put(c.mask(lambda p: p.line(path, 3.0)), colour)


# ---------------------------------------------------------------------------
# Publication.
# ---------------------------------------------------------------------------


def _actor(target_name: str, display: str, body_kind: str, tags: List[str]) -> dict:
    return {
        "actor": {"character_id": f"prop_{target_name}", "display_name": display},
        "body": {"body_plan": "Prop", "body_kind": body_kind, "mass_class": "Heavy" if body_kind == "Door" else "Light",
                 "locomotion_hint": "Static", "traits": list(tags)},
        "brain": {"default_preset": "stand_still"},
        "actions": {"default_preset": "peaceful"},
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
        "sockets": {},
        "tags": list(tags),
    }


def _publisher(target_name: str, display: str, rows, frame_size, draw: Callable, anchors: Dict[str, Tuple[float, float]], body_kind: str, tags: List[str], forward=None, body=None):
    """`body` is the body box (x, y, w, h) in pixels. State it when it is not
    what the art of the first frame measures."""
    def body_metrics(fw, fh):
        x, y, w, h = body
        feet = x + (w - 1) / 2.0, y + h - 1.0
        return {"body_pixel_bbox": {"x": x, "y": y, "w": w, "h": h}, "feet_pixel": {"x": feet[0], "y": feet[1]},
                "feet_anchor_norm": {"x": round(feet[0] / fw - 0.5, 6), "y": round(0.5 - feet[1] / fh, 6)}}

    def render(out_dir: str | Path, **opts) -> List[Path]:
        del opts
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        meta = (lambda anim, i, n: hp.anchor_meta(anchors, forward=forward)) if forward else (lambda anim, i, n: hp.anchor_meta(anchors))
        outputs = build_sheet(target=target_name, rows=rows, render_fn=draw, out_dir=out_dir, frame_size=frame_size,
                              frame_meta_fn=meta, auto_crop=False, actor_metadata=_actor(target_name, display, body_kind, tags),
                              body_metrics_fn=body_metrics if body else None)
        return [outputs[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

    return {"render": render, "rows": rows, "actor_metadata": _actor(target_name, display, body_kind, tags)}


TARGETS: Dict[str, dict] = {}
for _colour in PRIMARIES:
    TARGETS[f"art_pigment_{_colour}"] = _publisher(
        f"art_pigment_{_colour}", f"{_colour.title()} Pigment", KEY_ROWS, KEY_FRAME,
        (lambda c: lambda anim, i, n: _draw_pigment(c, i, n))(_colour), {"middle": (48.0, 48.0)}, "Pickup", ["prop", "key", "pickup", "art"])
    TARGETS[f"art_colour_gate_{_colour}"] = _publisher(
        f"art_colour_gate_{_colour}", f"{_colour.title()} Gate", STILL, DOOR_FRAME,
        (lambda c: lambda anim, i, n: _draw_gate(c))(_colour), {"foot": (48.0, 384.0)}, "Door", ["prop", "door", "lock", "art"], forward=(0.0, -1.0))
TARGETS["art_drain_grate"] = _publisher("art_drain_grate", "Drain Grate", STILL, GRATE_FRAME, lambda anim, i, n: _draw_grate(), {"foot": (96.0, 192.0)}, "Door", ["prop", "door", "grate", "art"], forward=(0.0, -1.0))
TARGETS["art_palette_lift"] = _publisher("art_palette_lift", "Palette Lift", STILL, PALETTE_FRAME, lambda anim, i, n: _draw_palette(), {"top": (96.0, PALETTE_TOP)}, "Scenery", ["prop", "platform", "art"])
TARGETS["art_easel"] = _publisher("art_easel", "Easel", STILL, EASEL_FRAME, lambda anim, i, n: _draw_easel(), {"foot": (64.0, 176.0)}, "Scenery", ["prop", "scenery", "art"])
for _name, _title, _picture in (("fruit", "Easel: Still Life with Fruit", _picture_fruit), ("fruit_begun", "Easel: Fruit, Begun", _picture_fruit_begun),
                                ("block", "Easel: Still Life", _picture_block)):
    TARGETS[f"art_easel_{_name}"] = _publisher(f"art_easel_{_name}", _title, STILL, EASEL_FRAME, lambda anim, i, n, p=_picture: _draw_easel(p), {"foot": (64.0, 176.0)}, "Scenery", ["prop", "scenery", "art"])
TARGETS["art_fruit_stand"] = _publisher("art_fruit_stand", "Bowl of Fruit", STILL, BOWL_FRAME, lambda anim, i, n: _draw_fruit_stand(), {"foot": (48.0, 160.0)}, "Scenery", ["prop", "scenery", "art"])
TARGETS["art_giant_crayon"] = _publisher("art_giant_crayon", "Giant Crayon", STILL, CRAYON_FRAME, lambda anim, i, n: _draw_crayon(), {"foot": (32.0, 256.0)}, "Scenery", ["prop", "scenery", "art"])
TARGETS["art_paint_pots"] = _publisher("art_paint_pots", "Paint Pots", STILL, POTS_FRAME, lambda anim, i, n: _draw_pots(), {"foot": (72.0, 96.0)}, "Scenery", ["prop", "scenery", "art"])
TARGETS.update(targets({
    "art_plaza_paintings": Piece((2016, 816, 2148, 864), _plaza_paintings),
    "art_cliffs_fold": Piece((2364, 892, 2596, 928), _cliffs_fold),
    "art_garden_bust": Piece((1464, 648, 1512, 704), _garden_bust),
    "art_caverns_cork": Piece((2928, 928, 2976, 960), _caverns_cork),
    "art_staging_sketches": Piece((552, 388, 1168, 480), _staging_sketches),
}, {}))
