"""The set dressing of the rooms of Castle Godwin (Evil dimension).

Jon (2026-10-15): "the Nazi banners are fine for a room, but we need more
than that." Each room gets things of its own: a guard post, posters, a
searchlight, the barracks (a bunk bed, lockers, a mess table), the rally
hall (a podium), the lab (a tesla coil, a specimen vat, an operating table)
and the throne room (Wolfenstein's iron throne). Wolfenstein's bench is the
slab he sleeps on under a sheet before he wakes.

Every one is scenery (an LDtk `Prop`, no collision), drawn as
``castle_godwin`` draws: world units at `PX` pixels to the unit, the bottom
of the frame on the floor, the blue-grey stone, black iron and red of the
castle, and a dark line round each part, as the characters have. No drop
shadow is drawn.

The posters and props carry the fictional faction's mark.

The bunk bed lines up with the room's one-way platforms: the top of its
lower mattress is 112 units over the floor and the top of its upper one 224.

Animations: ``idle``, 1 frame; the tesla coil and the specimen vat have 6
(the arc crackles; the bubbles rise).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageFilter

from ...authoring.sheet_build import build_sheet
from . import castle_godwin as CG
from ._town_kit import Canvas, box, mix, scale

#: Pixels of the frame to one world unit.
PX = 2

INK = (22, 18, 26)
STONE = CG.STONE
STONE_LIGHT = CG.STONE_LIGHT
STONE_DARK = CG.STONE_DARK
IRON = (70, 72, 84)
IRON_DARK = (40, 40, 50)
IRON_LIGHT = (128, 132, 146)
RIVET = (170, 174, 184)
RED = CG.RED
RED_DARK = CG.RED_DARK
RED_LIGHT = (196, 44, 46)
WHITE = CG.WHITE
BLACK = CG.BLACK
PAPER = (222, 210, 176)
PAPER_DARK = (176, 160, 122)
WOOD = (96, 64, 44)
WOOD_DARK = (60, 40, 30)
WOOD_LIGHT = (140, 100, 70)
UNIFORM = (98, 110, 92)
UNIFORM_DARK = (66, 76, 64)
BLANKET = (112, 114, 118)
BLANKET_DARK = (78, 80, 86)
MATTRESS = (190, 182, 160)
LEATHER = (110, 70, 44)
LEATHER_DARK = (70, 44, 30)
BRASS = (196, 150, 70)
BRASS_DARK = (130, 94, 40)
BRASS_LIGHT = (240, 206, 130)
COPPER = (190, 104, 60)
COPPER_DARK = (120, 60, 36)
LAMP = (255, 236, 170)
GLOW = (255, 220, 130)
FLUID = (90, 220, 110)
FLUID_DARK = (30, 120, 60)
ARC = (220, 200, 255)
ARC_CORE = (255, 255, 255)
ROBOT = (244, 244, 246)
ROBOT_SHADE = (200, 202, 210)
VISOR = (22, 22, 30)
CYAN = (60, 230, 240)
PURPLE = (190, 70, 220)
STEEL = (180, 184, 192)


# ---------------------------------------------------------------------------
# Drawing in the castle's line
# ---------------------------------------------------------------------------


def grow(c: Canvas, m: np.ndarray, w: float) -> np.ndarray:
    """`m` grown by `w` world units all round: the dark line of a part."""
    n = max(1, int(round(w * c.k)))
    img = Image.fromarray(np.clip(m * 255, 0, 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(2 * n + 1))
    return np.asarray(img, np.float32) / 255.0


def solid(c: Canvas, shape, colour, dark=None, y0: float = 0.0, y1: float = 0.0, w: float = 0.8) -> np.ndarray:
    """A part with a dark line round it: `shape` is a mask or a draw for
    one. With `dark`, the part goes from `colour` at `y0` to `dark` at
    `y1`. Returns its mask."""
    m = shape if isinstance(shape, np.ndarray) else c.mask(shape)
    if w > 0:
        c.put(grow(c, m, w), INK)
    if dark is None:
        c.put(m, colour)
    else:
        c.paint(m, c.ramp([(y0, colour), (y1, dark)]))
    return m


def edge(c: Canvas, m: np.ndarray, side: str, colour, width: float = 1.4, a: float = 0.6) -> None:
    """Light (or shade) the `side` edge of part `m`: 'top', 'bottom',
    'left' or 'right'."""
    n = max(1, int(round(width * c.k)))
    if side == "top":
        inner = np.roll(m, n, axis=0)
    elif side == "bottom":
        inner = np.roll(m, -n, axis=0)
    elif side == "left":
        inner = np.roll(m, n, axis=1)
    else:
        inner = np.roll(m, -n, axis=1)
    c.put(np.clip(m - inner, 0, 1), colour, a)


def rivets(c: Canvas, pts, r: float = 1.1) -> None:
    c.put(c.mask(lambda p: [p.ellipse(x, y, r + 0.5) for x, y in pts]), INK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, r) for x, y in pts]), RIVET)
    c.put(c.mask(lambda p: [p.ellipse(x - r * 0.3, y - r * 0.3, r * 0.4) for x, y in pts]), WHITE, 0.8)


def mark(c: Canvas, cx: float, cy: float, r: float, ring: float = 0.0) -> None:
    """Draw the mark with a border and an optional red ring."""
    if ring > 0:
        c.put(c.mask(lambda p: p.ellipse(cx, cy, r + ring + 0.7)), INK)
        c.put(c.mask(lambda p: p.ellipse(cx, cy, r + ring)), RED)
    c.put(c.mask(lambda p: p.ellipse(cx, cy, r + 0.6)), INK)
    CG.emblem(c, cx, cy, r)


def words(c: Canvas, text: str, cx: float, top: float, h: float, ink=INK, light=None) -> None:
    CG.lettering(c, text, cx, top, h, ink, light)


def text_width(text: str, h: float) -> float:
    unit = h / 6.0
    return unit * 5.4 * len(text) - unit * 1.4


# ---------------------------------------------------------------------------
# 1. The guard post
# ---------------------------------------------------------------------------


def _guard_post(c: Canvas) -> None:
    w, h = 160, 112
    g = h
    top = g - 30
    # The sign on its post: PAPERS.
    solid(c, box(14, 30, 18, g), IRON, IRON_DARK, 30, g)
    board = solid(c, box(2, 10, 58, 34), PAPER, PAPER_DARK, 10, 34)
    c.put(board * c.mask(box(2, 10, 58, 13)), RED)
    words(c, "PAPERS", 30, 17, 10, ink=(30, 20, 20))
    rivets(c, [(5, 31), (55, 31)], 0.9)
    c.put(board * c.mask(lambda p: (p.line([(3.5, 14), (3.5, 32), (56.5, 32), (56.5, 14)], 0.7))), PAPER_DARK)
    solid(c, box(9, g - 4, 23, g), IRON_DARK, w=0.6)
    solid(c, box(12, g - 10, 20, g - 4), IRON, w=0.5)
    # The desk: a top, a front panel with the mark, legs.
    for x in (36, 144):
        solid(c, box(x, top + 4, x + 6, g), WOOD_DARK)
    front = solid(c, box(46, top + 4, 140, g - 6), WOOD, WOOD_DARK, top, g)
    edge(c, front, "top", WOOD_LIGHT, 1.2, 0.5)
    for a, b in ((50, 77), (109, 136)):
        panel = solid(c, box(a, top + 9, b, g - 10), WOOD_DARK, w=0.45)
        edge(c, panel, "bottom", WOOD_LIGHT, 0.9, 0.8)
        solid(c, box(a + 2, top + 11, b - 2, g - 12), WOOD, WOOD_DARK, top + 11, g - 12, w=0.35)
    for x in (36, 144):
        c.put(c.mask(box(x + 0.8, top + 6, x + 2.1, g - 1)), WOOD_LIGHT, 0.65)
        solid(c, box(x - 1, g - 4, x + 7, g), IRON_DARK, w=0.5)
    # The square and circular emblem share their center on the desk face.
    cx, cy = 93, (top + 4 + g - 6) / 2
    half = 9
    c.put(c.mask(box(cx - half, cy - half, cx + half, cy + half)), INK)
    c.put(c.mask(box(cx - half + 1, cy - half + 1, cx + half - 1, cy + half - 1)), RED)
    mark(c, cx, cy, 6.5)
    deck = solid(c, box(30, top, 152, top + 5), WOOD_LIGHT, WOOD, top, top + 5)
    edge(c, deck, "top", (190, 150, 110), 1.0, 0.7)
    # A stack of papers, a stamp on its pad.
    for k, (x0, x1) in enumerate(((84, 112), (85, 111), (83, 112), (86, 110))):
        y = top - 2.2 * (k + 1)
        solid(c, box(x0, y, x1, y + 2.2), PAPER if k % 2 else mix(PAPER, WHITE, 0.4), w=0.5)
    solid(c, box(60, top - 3, 76, top), (30, 30, 36), w=0.6)
    solid(c, box(62, top - 4, 74, top - 2), RED_DARK, w=0.5)
    solid(c, lambda p: (p.rect(66, top - 14, 70, top - 4), p.ellipse(68, top - 16, 4.5, 4)), WOOD_LIGHT, WOOD, top - 20, top - 4, w=0.6)
    # The lamp: a heavy base, an arm, a green shade, lit.
    solid(c, box(126, top - 4, 144, top), IRON, IRON_DARK, top - 4, top, w=0.6)
    solid(c, lambda p: p.line([(136, top - 3), (140, top - 30), (126, top - 40)], 2.2), IRON, w=0.6)
    shade = solid(c, lambda p: p.poly([(112, top - 34), (130, top - 44), (136, top - 36), (120, top - 26)]), (40, 92, 60), (20, 52, 34), top - 44, top - 26)
    edge(c, shade, "top", (100, 160, 110), 1.0, 0.6)
    bulb = c.mask(lambda p: p.poly([(116, top - 29), (122, top - 26), (124, top - 28), (118, top - 32)]))
    c.put(bulb, LAMP)
    c.light(c.mask(lambda p: p.ellipse(110, top - 6, 30, 10), blur=6.0) * (c.alpha > 0.5), GLOW, 0.35)
    # The wire runs from the lamp base down the back of the desk.
    c.put(c.mask(lambda p: p.line([(140, top - 1), (148, top - 1), (150, top + 6), (150, g - 5), (154, g - 2)], 1.3)), IRON_DARK)
    rivets(c, [(33, top + 2.5), (149, top + 2.5)], 0.7)
    # A ledger and pencil occupy the empty left-hand end of the desk.
    solid(c, box(38, top - 4.8, 54, top - 0.6), UNIFORM_DARK, w=0.4)
    c.put(c.mask(box(39, top - 4, 53, top - 1.6)), PAPER_DARK)
    c.put(c.mask(lambda p: p.line([(40, top - 6.4), (53, top - 7.1)], 1.0)), BRASS)


# ---------------------------------------------------------------------------
# 2. The wanted poster
# ---------------------------------------------------------------------------


def _paper(c: Canvas, x0, y0, x1, y1, colour=PAPER, dark=PAPER_DARK, torn: bool = True) -> np.ndarray:
    """A sheet pinned to the wall: a little crooked, a torn corner, nails."""
    pts = [(x0, y0), (x1, y0 + 1), (x1 - 0.6, y1), (x0 + 0.8, y1 - 0.6)]
    if torn:
        pts = [(x0, y0), (x1, y0 + 1), (x1 - 0.6, y1 - 6), (x1 - 4, y1 - 3), (x1 - 6, y1), (x0 + 0.8, y1 - 0.6)]
    m = solid(c, lambda p: p.poly(pts), colour, dark, y0, y1)
    stain = c.noise(("stain", x0, y0), 3, 4, 3)
    c.tone(m * np.clip(stain - 0.55, 0, 1), -0.5)
    rivets(c, [(x0 + 3, y0 + 3), (x1 - 3, y0 + 4)], 0.9)
    return m


def _robot_head(c: Canvas, cx: float, cy: float, r: float) -> None:
    """The player robot, drawn on a poster: a white round head with a black
    visor, two cyan eyes, and the purple antenna ball on its left."""
    # The antenna and its ball, on the left.
    solid(c, lambda p: p.line([(cx - r * 0.95, cy - r * 0.2), (cx - r * 1.05, cy - r * 1.35)], r * 0.12), ROBOT_SHADE, w=0.6)
    solid(c, lambda p: p.ellipse(cx - r * 1.05, cy - r * 1.5, r * 0.26), PURPLE, w=0.6)
    solid(c, lambda p: p.ellipse(cx - r * 0.98, cy + r * 0.05, r * 0.3, r * 0.42), PURPLE, w=0.6)
    head = solid(c, lambda p: p.ellipse(cx, cy, r, r * 0.88), ROBOT, ROBOT_SHADE, cy - r, cy + r)
    visor = solid(c, lambda p: p.ellipse(cx + r * 0.12, cy, r * 0.66, r * 0.5), VISOR, w=0.5)
    del head, visor
    for dx in (-0.12, 0.34):
        c.put(c.mask(lambda p: p.ellipse(cx + r * dx, cy, r * 0.1, r * 0.22)), CYAN)
    # Its shoulders, under the head.
    solid(c, lambda p: p.ellipse(cx, cy + r * 1.55, r * 0.9, r * 0.6), ROBOT, ROBOT_SHADE, cy + r, cy + r * 2.0, w=0.6)
    c.put(c.mask(lambda p: p.rect(cx - r * 0.12, cy + r * 1.3, cx + r * 0.16, cy + r * 1.58)), CYAN)


def _wanted_poster(c: Canvas) -> None:
    w, h = 48, 64
    _paper(c, 2, 2, w - 2, h - 2)
    words(c, "WANTED", w / 2, 6, 6, ink=(60, 16, 16))
    c.put(c.mask(box(7, 14, w - 7, 15)), (60, 16, 16))
    c.put(c.mask(box(9, 17, w - 9, 43)), PAPER_DARK, 0.5)
    _robot_head(c, w / 2 + 1, 27, 7.4)
    words(c, "REWARD", w / 2, 46, 4.2)
    words(c, "5000 GEARS", w / 2, 53, 4.2, ink=(60, 16, 16))


# ---------------------------------------------------------------------------
# 3. The posters of the regime
# ---------------------------------------------------------------------------


def _poster_frame(c: Canvas, colour, dark) -> np.ndarray:
    w, h = 48, 72
    return _paper(c, 2, 2, w - 2, h - 2, colour, dark, torn=False)


def _poster_a(c: Canvas) -> None:
    """Draw the OBEY poster with the mark over red rays."""
    m = _poster_frame(c, RED_LIGHT, RED_DARK)
    rays = c.mask(lambda p: [p.poly([(24, 28), (24 + 40 * math.cos(a - 0.1), 28 + 40 * math.sin(a - 0.1)), (24 + 40 * math.cos(a + 0.1), 28 + 40 * math.sin(a + 0.1))])
                             for a in [math.tau * k / 12 for k in range(12)]])
    c.put(rays * m * c.mask(box(4, 4, 44, 52)), RED_DARK, 0.6)
    mark(c, 24, 28, 15)
    c.put(m * c.mask(box(2, 50, 46, 70)), BLACK)
    words(c, "OBEY", 24, 55, 10, ink=WHITE)


def _poster_b(c: Canvas) -> None:
    """ORDER IS FREEDOM: a raised fist on black, a red disc behind it."""
    w, h = 48, 72
    m = _poster_frame(c, (40, 38, 44), (20, 18, 24))
    c.put(m * c.mask(lambda p: p.ellipse(24, 26, 17)), RED)
    # The forearm, the fist, the cuff of a uniform.
    solid(c, lambda p: p.poly([(18, 50), (30, 50), (29, 32), (19, 32)]), UNIFORM, UNIFORM_DARK, 32, 50, w=0.7)
    solid(c, box(17.5, 30, 30.5, 34), RED, w=0.6)
    fist = solid(c, lambda p: (p.rect(15, 14, 33, 31), p.ellipse(24, 15, 9, 4)), (230, 196, 170), (190, 150, 124), 10, 31, w=0.8)
    for x in (19.5, 24, 28.5):
        c.put(c.mask(lambda p: p.line([(x, 12), (x, 20)], 0.7)) * fist, (150, 110, 94))
    solid(c, lambda p: p.poly([(15, 20), (12, 26), (16, 30), (20, 25)]), (220, 184, 158), w=0.6)
    c.put(m * c.mask(box(2, 52, 46, 70)), RED_DARK)
    words(c, "ORDER IS", w / 2, 54, 5.0, ink=WHITE)
    words(c, "FREEDOM", w / 2, 62, 5.0, ink=WHITE)
    del h


def _poster_c(c: Canvas) -> None:
    """PAPERS, PLEASE: three jackboots marching on cream, a red band."""
    w, h = 48, 72
    m = _poster_frame(c, PAPER, PAPER_DARK)
    c.put(m * c.mask(box(2, 8, 46, 14)), RED)
    for k, x in enumerate((5, 19, 33)):
        # A jackboot in step: the shaft, a round toe, a heel, the sole; the
        # middle one is up off the ground.
        lift = 4.0 if k == 1 else 0.0
        tilt = -8.0 if k == 1 else 0.0
        a = math.radians(tilt)

        def t(px, py, x=x, lift=lift, a=a):
            px, py = px * 0.78, py * 0.78
            return (x + px * math.cos(a) - py * math.sin(a), 41 - lift + px * math.sin(a) + py * math.cos(a))

        boot = solid(c, lambda p: (p.poly([t(0.6, -22), t(8.6, -22), t(7.6, -14), t(8.4, -6), t(13, -5), t(13.4, 0), t(0, 0), t(-0.6, -12)]), p.ellipse(*t(11.6, -2.6), 2.2, 2.2)),
                     (44, 42, 48), (16, 14, 20), 18, 42, w=0.6)
        edge(c, boot, "left", (130, 130, 146), 0.9, 0.7)
        c.put(c.mask(lambda p: p.line([t(0.4, -0.6), t(13.4, -0.6)], 1.2)), (12, 10, 14))
        c.put(c.mask(lambda p: p.poly([t(0, -3), t(3, -3), t(3, 0), t(0, 0)])), (12, 10, 14))
        c.put(c.mask(lambda p: p.poly([t(-0.6, -25), t(8.6, -25), t(8.4, -21), t(-0.4, -21)])), UNIFORM_DARK)
    c.put(m * c.mask(lambda p: [p.line([(x, 46.4), (x + 6, 46.4)], 0.8) for x in (6, 20, 34)]), PAPER_DARK)
    c.put(m * c.mask(box(4, 44, 44, 45.0)), INK)
    words(c, "PAPERS,", w / 2, 51, 5.4)
    words(c, "PLEASE", w / 2, 60, 5.4, ink=RED_DARK)
    del h


# ---------------------------------------------------------------------------
# 4. The searchlight
# ---------------------------------------------------------------------------


def _searchlight(c: Canvas) -> None:
    w, h = 64, 80
    g = h
    # The tripod.
    for foot in (8, 56, 34):
        solid(c, lambda p: p.line([(32, 44), (foot, g - 1.5)], 2.6), IRON, w=0.7)
    for foot in (8, 56, 34):
        solid(c, box(foot - 3.7, g - 3.8, foot + 3.7, g - 0.8), IRON_DARK, w=0.55)
    solid(c, lambda p: p.line([(19, 61), (32, 54), (44, 61)], 1.5), IRON, w=0.5)
    solid(c, box(27, 41, 37, 49), IRON_DARK, w=0.7)
    rivets(c, [(30, 44), (34, 44)], 0.65)
    # The yoke, and the drum tilted up toward the right.
    solid(c, lambda p: p.line([(22, 40), (22, 28), (42, 28), (42, 40)], 2.6), IRON, w=0.7)
    a = math.radians(-24)
    ca, sa = math.cos(a), math.sin(a)

    def t(x, y):
        return (32 + x * ca - y * sa, 26 + x * sa + y * ca)

    drum = solid(c, lambda p: p.poly([t(-16, -11), t(12, -12), t(12, 12), t(-16, 11)]), IRON_LIGHT, IRON_DARK, 10, 40, w=0.8)
    edge(c, drum, "top", (190, 194, 206), 1.2, 0.6)
    for x in (-10, -4):
        c.put(c.mask(lambda p: p.line([t(x, -11), t(x, 11)], 0.8)) * drum, IRON_DARK)
    solid(c, lambda p: p.poly([t(-20, -7), t(-16, -9), t(-16, 9), t(-20, 7)]), IRON_DARK, w=0.7)
    # Rear vents and a cast pivot, attached to the yoke rather than floating.
    for yy in (-6, -2, 2, 6):
        c.put(drum * c.mask(lambda p: p.line([t(-14, yy), t(-8, yy)], 0.85)), INK)
    solid(c, lambda p: p.ellipse(*t(0, 1.5), 5.1), IRON_DARK, w=0.6)
    solid(c, lambda p: p.ellipse(*t(0, 1.5), 3.3), IRON_LIGHT, IRON, 23, 33, w=0.45)
    rivets(c, [t(0, 1.5)], 1.1)
    solid(c, lambda p: p.line([t(-18, 6), (19, 49), (24, 55)], 1.4), IRON_DARK, w=0.4)
    # The lens: lit, a rim of brass.
    lens = solid(c, lambda p: p.poly([t(12, -13.4), t(16, -13), t(16, 13), t(12, 13.4)]), BRASS, BRASS_DARK, 10, 40, w=0.8)
    del lens
    face = c.mask(lambda p: p.poly([t(13, -11.4), t(15.4, -11), t(15.4, 11), t(13, 11.4)]))
    c.put(face, LAMP)
    c.light(c.mask(lambda p: p.ellipse(*t(14, 0), 9, 13), blur=3.0) * (c.alpha > 0.5), GLOW, 0.8)
    for k in range(3):
        c.put(c.mask(lambda p: p.line([t(17, -8 + 8 * k), t(26, -12 + 12 * k)], 1.2), blur=0.4), LAMP, 0.7)
    del w


# ---------------------------------------------------------------------------
# 5. The bunk bed
# ---------------------------------------------------------------------------

BUNK_W, BUNK_H = 224, 240
BUNK_FRAME_W = 280
#: The tops of the two mattresses, over the floor: where the room's one-way
#: platforms are.
BUNK_LOWER_TOP, BUNK_UPPER_TOP = 112, 224


def _mattress(c: Canvas, x0: float, x1: float, top: float, tag) -> None:
    """A mattress on iron springs, its top at `top`, a grey blanket over it
    and a pillow at the left."""
    solid(c, box(x0, top + 12, x1, top + 16), IRON_DARK, w=0.8)
    c.put(c.mask(lambda p: [p.line([(x, top + 12), (x + 4, top + 16)], 0.8) for x in np.arange(x0 + 2, x1 - 4, 6)]), IRON_LIGHT, 0.5)
    solid(c, box(x0, top, x1, top + 12), MATTRESS, scale(MATTRESS, 0.8), top, top + 12, w=0.8)
    c.put(c.mask(lambda p: [p.line([(x, top + 3), (x, top + 9)], 0.5) for x in np.arange(x0 + 8, x1 - 4, 12)]), scale(MATTRESS, 0.7), 0.7)
    pillow = solid(c, lambda p: p.poly([(x0 + 3, top - 1), (x0 + 6, top - 5), (x0 + 12, top - 6), (x0 + 29, top - 6), (x0 + 33, top - 3), (x0 + 31, top + 3), (x0 + 8, top + 4)]), WHITE, scale(WHITE, 0.74), top - 6, top + 4, w=0.7)
    c.put(pillow * c.mask(lambda p: p.line([(x0 + 6, top - 1), (x0 + 10, top + 1), (x0 + 29, top + 1)], 0.7)), scale(WHITE, 0.70))
    c.put(c.mask(lambda p: p.line([(x0 + 2, top + 10), (x1 - 2, top + 10)], 1.2)), scale(MATTRESS, 0.70))
    rng = c.rand(tag)
    blanket = [(x0 + 34, top - 0.6), (x1 - 2, top - 0.6), (x1 + 1, top + 14), (x1 - 8, top + 24), (x1 - 20, top + 18), (x1 - 34, top + 22)]
    x = x1 - 46
    while x > x0 + 40:
        blanket.append((x, top + 12 + rng.uniform(-1.5, 2.5)))
        x -= rng.uniform(14, 22)
    blanket.append((x0 + 34, top + 10))
    m = solid(c, lambda p: p.poly(blanket), BLANKET, BLANKET_DARK, top, top + 24, w=0.8)
    for k in range(4):
        fx = x0 + 60 + k * 32
        c.put(m * c.mask(lambda p: p.line([(fx, top + 1), (fx + 4, top + 12)], 0.8)), BLANKET_DARK, 0.7)
    c.put(m * c.mask(box(x0 + 34, top - 0.6, x1, top + 1.4)), mix(BLANKET, WHITE, 0.3), 0.7)
    # A folded-back edge and a stitched institutional stripe, following the fabric.
    c.put(m * c.mask(box(x0 + 34, top, x0 + 45, top + 14)), mix(BLANKET, WHITE, 0.22))
    c.put(m * c.mask(box(x0 + 45, top + 1, x0 + 47, top + 15)), BLANKET_DARK)
    c.put(m * c.mask(lambda p: p.line([(x0 + 48, top + 7), (x1 - 42, top + 7), (x1 - 20, top + 12), (x1 - 7, top + 17)], 1.5)), (147, 150, 145), 0.8)
    c.put(m * c.mask(lambda p: p.line([(x0 + 48, top + 10), (x1 - 42, top + 10), (x1 - 20, top + 15), (x1 - 7, top + 20)], 0.7)), (48, 50, 56), 0.7)



def _bunk_bed(c: Canvas) -> None:
    w, h = BUNK_W, BUNK_H
    g = h
    lower, upper = g - BUNK_LOWER_TOP, g - BUNK_UPPER_TOP
    # The far posts first, then the bunks, then the near posts and rails.
    for x in (6, w - 14):
        solid(c, box(x, upper - 10, x + 8, g), IRON, IRON_DARK, upper, g)
    # End braces under each mattress support the long rail without obstructing the bed.
    for y in (upper, lower):
        for a, b in ((14, 42), (w - 14, w - 42)):
            solid(c, lambda p: p.line([(a, y + 39), (b, y + 19)], 3.8), IRON_DARK, w=0.7)
            c.put(c.mask(lambda p: p.line([(a, y + 38), (b, y + 18)], 1.0)), IRON_LIGHT, 0.6)
        solid(c, box(10, y + 19, w - 10, y + 23), IRON_DARK, w=0.6)
    _mattress(c, 14, w - 14, lower, "lower")
    _mattress(c, 14, w - 14, upper, "upper")
    for y in (lower + 16, upper + 16):
        solid(c, box(6, y, w - 6, y + 4), IRON, w=0.8)
    for x in (6, w - 14):
        post = c.mask(box(x, upper - 10, x + 8, g))
        edge(c, post, "left", IRON_LIGHT, 1.6, 0.6)
        rivets(c, [(x + 4, upper + 18), (x + 4, lower + 18)], 1.2)
        solid(c, lambda p: p.ellipse(x + 4, upper - 11, 5.5, 3.2), IRON_LIGHT, IRON_DARK, upper - 14, upper - 8)
    # The ladder brackets meet the climbable cells beside the bed.
    for y in (upper - 4, lower - 4):
        solid(c, box(6, y, 14, y + 2), IRON, w=0.6)
    for y in (upper + 23, lower + 21, g - 27):
        solid(c, box(w - 11, y, w + 51, y + 5), IRON_DARK, w=0.7)
        rivets(c, [(w - 7, y + 2.5), (w + 34, y + 2.5)])
    # A footlocker under the lower bunk.
    lock = solid(c, box(70, g - 30, 150, g), (70, 82, 64), (46, 54, 42), g - 30, g, w=0.9)
    edge(c, lock, "top", (120, 134, 108), 1.4, 0.6)
    for x in (72, 146):
        solid(c, box(x - 1, g - 30, x + 3, g), IRON_DARK, w=0.5)
    solid(c, box(70, g - 22, 150, g - 19), IRON_DARK, w=0.5)
    solid(c, box(106, g - 24, 114, g - 15), BRASS, BRASS_DARK, g - 24, g - 15, w=0.6)
    c.put(c.mask(box(84, g - 14, 136, g - 6)), PAPER, 0.85)
    words(c, "1207", 110, g - 13.2, 6.0, ink=INK)
    for x in (77, 143):
        solid(c, box(x - 3, g - 9, x + 3, g - 1), IRON, IRON_DARK, g - 9, g, w=0.45)
        rivets(c, [(x, g - 6)], 0.8)
    rivets(c, [(74, g - 26), (146, g - 26)], 0.75)
    del w


# ---------------------------------------------------------------------------
# 6. The lockers
# ---------------------------------------------------------------------------


def _locker_row(c: Canvas) -> None:
    w, h = 128, 96
    g = h
    for k, x in enumerate((4, 44, 84)):
        body = solid(c, box(x, 4, x + 40, g - 3), (88, 100, 92), (56, 64, 60), 4, g, w=0.9)
        edge(c, body, "top", (140, 152, 142), 1.2, 0.6)
        for lx in (x + 3, x + 33):
            solid(c, box(lx, g - 4, lx + 4, g), IRON_DARK, w=0.5)
        if k == 1:
            # Open: the dark inside, a uniform on a hook, a cap on the shelf.
            c.put(c.mask(box(x + 3, 7, x + 37, g - 6)), (24, 26, 30))
            c.put(c.mask(box(x + 3, 22, x + 37, 24)), IRON_DARK)
            solid(c, lambda p: p.poly([(x + 11, 18), (x + 13, 13), (x + 25, 13), (x + 30, 18), (x + 26, 20), (x + 12, 20)]), UNIFORM, UNIFORM_DARK, 13, 20, w=0.6)
            solid(c, box(x + 12, 18, x + 28, 20.2), BLACK, w=0.4)
            solid(c, lambda p: p.ellipse(x + 20, 20.4, 8.5, 1.5), BLACK, w=0.35)
            solid(c, lambda p: p.line([(x + 20, 25), (x + 20, 30), (x + 10, 34), (x + 30, 34), (x + 20, 30)], 1.0), WOOD_LIGHT, w=0.4)
            for a, b in ((7, 13), (27, 33)):
                solid(c, lambda p: p.poly([(x + a, 34), (x + b, 34), (x + b, 59), (x + a - 1, 58)]), UNIFORM_DARK, w=0.6)
            coat = solid(c, lambda p: p.poly([(x + 13, 32), (x + 27, 32), (x + 30, 40), (x + 27, 60), (x + 29, 72), (x + 11, 72), (x + 13, 60), (x + 10, 40)]), UNIFORM, UNIFORM_DARK, 30, 72, w=0.7)
            solid(c, lambda p: p.poly([(x + 13, 32), (x + 20, 40), (x + 27, 32), (x + 25, 43), (x + 20, 45), (x + 15, 43)]), UNIFORM_DARK, w=0.4)
            c.put(coat * c.mask(lambda p: (p.rect(x + 13, 46, x + 18, 48), p.rect(x + 22, 46, x + 27, 48), p.rect(x + 13, 62, x + 18, 64), p.rect(x + 22, 62, x + 27, 64))), IRON_DARK)
            c.put(coat * c.mask(lambda p: p.line([(x + 20, 32), (x + 20, 76)], 0.8)), UNIFORM_DARK)
            for by in (40, 50, 60, 70):
                c.put(c.mask(lambda p: p.ellipse(x + 21.6, by, 0.9)), RIVET)
            solid(c, box(x + 6, 40, x + 11, 47), RED, w=0.5)
            c.put(c.mask(box(x + 6, 76, x + 34, 78)), UNIFORM_DARK)
            for dx in (11, 23):
                solid(c, lambda p: p.poly([(x + dx, 80), (x + dx + 6, 80), (x + dx + 6, 86), (x + dx + 9, 87), (x + dx + 9, 90), (x + dx, 90)]), IRON_DARK, w=0.45)
                c.put(c.mask(box(x + dx + 1, 81, x + dx + 5, 82)), LEATHER)
            solid(c, box(x + 3, 91, x + 37, 93), IRON, w=0.45)
            # The door, swung out, seen almost edge on.
            door = solid(c, lambda p: p.poly([(x + 37, 5), (x + 46, 3), (x + 46, g - 1), (x + 37, g - 6)]), (104, 116, 108), (64, 72, 68), 4, g, w=0.8)
            edge(c, door, "right", (150, 160, 152), 1.0, 0.5)
            continue
        c.put(body * c.mask(lambda p: p.line([(x + 3, 7), (x + 37, 7), (x + 37, g - 6), (x + 3, g - 6), (x + 3, 7)], 0.6)), INK, 0.8)
        c.put(c.mask(lambda p: [p.rect(x + 10, y, x + 30, y + 1.4) for y in (12, 16, 20)]), (36, 40, 40))
        c.put(c.mask(lambda p: [p.rect(x + 10, y, x + 30, y + 1.4) for y in (g - 20, g - 16)]), (36, 40, 40))
        for yy in (12, 16, 20, g - 20, g - 16):
            c.put(c.mask(box(x + 10, yy + 1.5, x + 30, yy + 2.2)), (128, 139, 129), 0.65)
        for yy in (24, g - 27):
            solid(c, box(x + 1, yy, x + 5, yy + 5), IRON_DARK, w=0.45)
            rivets(c, [(x + 3, yy + 2.5)], 0.6)
        solid(c, box(x + 30, 42, x + 35, 58), IRON_DARK, w=0.45)
        solid(c, box(x + 31, 44, x + 34, 56), IRON_LIGHT, w=0.5)
        c.put(c.mask(lambda p: p.ellipse(x + 32.5, 61, 1)), INK)
        solid(c, box(x + 13, 28, x + 27, 36), PAPER, w=0.5)
        words(c, str(k + 1), x + 20, 29.4, 5.0)
    del w


# ---------------------------------------------------------------------------
# 7. The mess table
# ---------------------------------------------------------------------------


def _mess_table(c: Canvas) -> None:
    w, h = 160, 48
    g = h
    top = g - 30
    for x in (14, 140):
        solid(c, box(x, top + 4, x + 6, g), WOOD_DARK, w=0.8)
    solid(c, box(16, g - 7, 144, g - 3), WOOD_DARK, w=0.6)
    for x in (14, 140):
        c.put(c.mask(box(x + 0.7, top + 5, x + 2, g - 1)), WOOD_LIGHT, 0.5)
    apron = solid(c, box(12, top + 4, 148, top + 11), WOOD, WOOD_DARK, top + 4, top + 11, w=0.6)
    edge(c, apron, "bottom", WOOD_LIGHT, 0.65, 0.55)
    rivets(c, [(17, top + 8), (143, top + 8)], 0.8)
    deck = solid(c, box(6, top, 154, top + 5), WOOD_LIGHT, WOOD, top, top + 5, w=0.8)
    edge(c, deck, "top", (180, 140, 104), 1.0, 0.7)
    # Tin plates and mugs, a loaf.
    for x in (26, 62, 98, 134):
        solid(c, lambda p: p.ellipse(x, top - 0.8, 9, 2.2), STEEL, scale(STEEL, 0.75), top - 3, top + 1, w=0.6)
        c.put(c.mask(lambda p: p.ellipse(x, top - 1.2, 5.4, 1.1)), scale(STEEL, 0.82))
        c.put(c.mask(lambda p: p.line([(x - 7, top - 2.6), (x + 2, top - 2.6)], 0.6)), WHITE, 0.75)
        solid(c, lambda p: p.line([(x - 12, top - 0.5), (x - 9, top - 4)], 0.85), STEEL, w=0.3)
        mx = x + 13
        solid(c, box(mx - 3, top - 8, mx + 3, top), STEEL, scale(STEEL, 0.7), top - 8, top, w=0.6)
        solid(c, lambda p: p.ring(mx + 4.2, top - 4, 2.4, 1.1), STEEL, w=0.5)
        c.put(c.mask(lambda p: p.ellipse(mx, top - 8, 3, 1.0)), IRON_DARK)
        c.put(c.mask(lambda p: p.line([(mx - 2, top - 6.5), (mx - 2, top - 2)], 0.55)), WHITE, 0.65)
    solid(c, lambda p: p.ellipse(80, top - 3.6, 8, 4), (196, 140, 80), (150, 96, 50), top - 8, top, w=0.6)
    c.put(c.mask(lambda p: [p.line([(x, top - 6.4), (x + 2, top - 4.5)], 0.75) for x in (76, 80, 84)]), WOOD_DARK)
    # The bench in front.
    for x in (22, 132):
        solid(c, box(x, g - 14, x + 5, g), WOOD_DARK, w=0.7)
    bench = solid(c, box(12, g - 18, 148, g - 13), WOOD, WOOD_DARK, g - 18, g - 13, w=0.8)
    edge(c, bench, "top", WOOD_LIGHT, 1.0, 0.7)
    rivets(c, [(25, g - 15.5), (135, g - 15.5)], 0.65)
    del w


# ---------------------------------------------------------------------------
# 8. The rally podium
# ---------------------------------------------------------------------------


def _microphone(c: Canvas, foot: Tuple[float, float], head: Tuple[float, float]) -> None:
    solid(c, lambda p: p.line([foot, head], 1.4), IRON_DARK, w=0.5)
    mic = solid(c, lambda p: p.ellipse(head[0], head[1] - 3, 3.4, 4.4), STEEL, IRON, head[1] - 7, head[1] + 1, w=0.6)
    c.put(mic * c.mask(lambda p: [p.line([(head[0] - 3, head[1] - 3 + d), (head[0] + 3, head[1] - 3 + d)], 0.5) for d in (-2, 0, 2)]), IRON_DARK, 0.8)
    solid(c, box(head[0] - 3.6, head[1] - 0.6, head[0] + 3.6, head[1] + 1.4), BRASS, w=0.4)


def _rally_podium(c: Canvas) -> None:
    w, h = 128, 96
    g = h
    # The stage: two steps of stone.
    for y0, x0, x1 in ((g - 8, 4, 124), (g - 16, 14, 114)):
        m = solid(c, box(x0, y0, x1, y0 + 8), STONE, STONE_DARK, y0, y0 + 8, w=0.8)
        edge(c, m, "top", STONE_LIGHT, 1.2, 0.7)
    # The microphones, behind the lectern.
    for foot, head in (((52, 40), (40, 18)), ((64, 40), (64, 12)), ((76, 40), (88, 18))):
        _microphone(c, foot, head)
    # The lectern: a slanted top, a front of red cloth with the mark.
    front = solid(c, lambda p: p.poly([(36, 40), (92, 40), (88, g - 16), (40, g - 16)]), RED_LIGHT, RED_DARK, 40, g - 16, w=0.9)
    folds = 0.5 + 0.5 * np.sin((c.x - 64) / 56 * math.pi * 4.0)
    c.tone(front * folds * c.mask(box(36, 56, 92, g - 16)), -0.18)
    c.put(front * c.mask(box(36, g - 22, 92, g - 18)), BRASS, 0.9)
    mark(c, 64, 56, 11)
    top = solid(c, lambda p: p.poly([(32, 34), (96, 34), (94, 41), (34, 41)]), WOOD_LIGHT, WOOD, 34, 41, w=0.8)
    edge(c, top, "top", (190, 150, 110), 1.0, 0.7)
    del w


# ---------------------------------------------------------------------------
# 9. The tesla coil
# ---------------------------------------------------------------------------


def _tesla_coil(c: Canvas, frame: int = 0) -> None:
    w, h = 64, 176
    g = h
    # The base, and the stack of insulators.
    base = solid(c, box(6, g - 23, 58, g - 2), IRON, IRON_DARK, g - 23, g - 2, w=0.85)
    edge(c, base, "top", IRON_LIGHT, 1.2, 0.8)
    solid(c, box(3, g - 4, 61, g), IRON_DARK, w=0.5)
    solid(c, box(12, g - 19, 37, g - 6), IRON_DARK, w=0.5)
    for x in range(15, 35, 4):
        c.put(c.mask(box(x, g - 17, x + 1.4, g - 8)), INK)
        c.put(c.mask(box(x + 1.4, g - 17, x + 2.2, g - 8)), IRON_LIGHT, 0.6)
    solid(c, box(41, g - 18, 53, g - 7), IRON_DARK, w=0.45)
    c.put(c.mask(lambda p: p.ellipse(47, g - 14.7, 2.1)), (110, 225, 170))
    c.put(c.mask(box(44, g - 11, 50, g - 9.5)), BRASS)
    rivets(c, [(9, g - 20), (55, g - 20), (9, g - 6), (55, g - 6)], 0.85)
    # The glazed porcelain sheds sit on a dark steel stem. The thick upper
    # and lower flanges join the transformer and winding mechanically.
    solid(c, box(27, g - 49, 37, g - 20), IRON_DARK, w=0.6)
    for k in range(3):
        y = g - 25 - k * 7.3
        ins = solid(c, lambda p: p.poly([(21, y - 2), (25, y - 5.3), (39, y - 5.3), (43, y - 2), (41, y + 1), (23, y + 1)]), (238, 232, 216), (153, 157, 156), y - 5.3, y + 1, w=0.6)
        edge(c, ins, "top", WHITE, 0.85, 0.9)
    for y in (g - 47, g - 24):
        flange = solid(c, box(20, y, 44, y + 3.6), BRASS, BRASS_DARK, y, y + 3.6, w=0.5)
        edge(c, flange, "top", BRASS_LIGHT, 0.6, 0.8)

    # The coil: copper wound round a tube.
    tube = solid(c, box(21, 53, 43, g - 46), (60, 44, 34), w=0.8)
    c.put(tube * c.mask(lambda p: [p.line([(21, y + 0.7), (26, y), (38, y), (43, y + 0.7)], 1.8) for y in np.arange(55, g - 47, 3.0)]), COPPER)
    c.put(tube * c.mask(box(21, 53, 26, g - 46)), COPPER_DARK, 0.65)
    c.put(tube * c.mask(box(29, 53, 33, g - 46)), (247, 179, 124), 0.5)
    c.put(tube * c.mask(box(40, 53, 43, g - 46)), COPPER_DARK, 0.5)
    for y in (51, 90, g - 49):
        collar = solid(c, box(18, y, 46, y + 4), IRON_LIGHT, IRON_DARK, y, y + 4, w=0.6)
        edge(c, collar, "top", STEEL, 0.7, 0.8)
        rivets(c, [(21, y + 2), (43, y + 2)], 0.65)

    # The sphere at the top.
    sphere = solid(c, lambda p: p.ellipse(32, 36, 17, 16), STEEL, IRON, 20, 52, w=0.9)
    c.put(sphere * c.mask(lambda p: p.ellipse(26, 30, 6, 4.6), blur=1.2), WHITE, 0.8)
    # Two spun metal halves with a narrow equatorial seam.
    c.put(sphere * c.mask(lambda p: p.line([(15, 36), (22, 37.5), (32, 38), (42, 37.5), (49, 36)], 0.65)), IRON_DARK, 0.65)
    c.put(sphere * c.mask(lambda p: p.line([(17, 35.2), (25, 36.6), (39, 36.6), (47, 35.2)], 0.65)), STEEL, 0.65)
    solid(c, box(26, 49, 38, 54), IRON_DARK, w=0.5)
    solid(c, box(28, 50, 36, 52), BRASS, w=0.4)

    # The arc: a crackle off the sphere, a new one each frame.
    rng = c.rand("arc", frame)
    arcs = []
    for _ in range(2 if frame % 3 else 3):
        a = rng.uniform(-2.9, -0.25)
        x, y = 32 + 16 * math.cos(a), 36 + 15 * math.sin(a)
        pts = [(x, y)]
        for _k in range(rng.randint(4, 6)):
            a += rng.uniform(-0.6, 0.6)
            step = rng.uniform(3.5, 6.0)
            x = min(max(x + step * math.cos(a), 6.0), w - 6.0)
            y = min(max(y + step * math.sin(a), 6.0), 60.0)
            pts.append((x, y))
        arcs.append(pts)
    c.put(c.mask(lambda p: [p.line(pts, 3.2) for pts in arcs], blur=1.0), ARC, 0.6)
    c.put(c.mask(lambda p: [p.line(pts, 1.2) for pts in arcs]), ARC_CORE)
    c.light(sphere * c.mask(lambda p: [p.ellipse(*pts[0], 6) for pts in arcs], blur=2.0), ARC, 0.6)


# ---------------------------------------------------------------------------
# 10. The specimen vat
# ---------------------------------------------------------------------------

#: The inside of the vat's glass, in world units.
VAT_GLASS = (14, 22, 66, 116)


def _vat_back(c: Canvas, frame: int) -> None:
    del frame
    w, h = 80, 144
    g = h
    x0, y0, x1, y1 = VAT_GLASS
    base = solid(c, box(6, y1, 74, g - 2), BRASS, BRASS_DARK, y1, g - 2, w=0.9)
    edge(c, base, "top", BRASS_LIGHT, 1.4, 0.8)
    solid(c, box(3, g - 4, 77, g), IRON_DARK, w=0.6)
    for x in (10, 70):
        solid(c, box(x - 2, y1 + 4, x + 2, g - 4), IRON, IRON_DARK, y1 + 4, g - 4, w=0.5)
    solid(c, box(15, y1 + 6, 65, g - 6), IRON, IRON_DARK, y1 + 6, g - 6, w=0.6)
    rivets(c, [(18, y1 + 9), (62, y1 + 9), (18, g - 9), (62, g - 9)], 0.65)
    # Pressure dial, status lamps and a numbered identification plate.
    solid(c, lambda p: p.ellipse(27, y1 + 14, 6.8), BRASS, w=0.5)
    solid(c, lambda p: p.ellipse(27, y1 + 14, 5.2), PAPER, w=0.35)
    c.put(c.mask(lambda p: [p.line([(27 + 3.5 * math.cos(a), y1 + 14 + 3.5 * math.sin(a)), (27 + 4.7 * math.cos(a), y1 + 14 + 4.7 * math.sin(a))], 0.55) for a in np.linspace(-2.65, 0.1, 6)]), INK)
    c.put(c.mask(lambda p: p.line([(27, y1 + 14), (30.5, y1 + 11)], 0.7)), RED_DARK)
    solid(c, box(38, y1 + 9, 58, y1 + 18), IRON_DARK, w=0.45)
    for k, colour in enumerate(((240, 70, 60), (90, 230, 110), (240, 200, 70))):
        x = 42 + k * 6
        solid(c, lambda p: p.ellipse(x, y1 + 13.5, 2.1), BRASS_DARK, w=0.35)
        c.put(c.mask(lambda p: p.ellipse(x, y1 + 13.5, 1.4)), colour)
    solid(c, box(35, y1 + 1.2, 45, y1 + 4.5), IRON_DARK, w=0.3)

    glass = solid(c, box(x0 - 2, y0, x1 + 2, y1), FLUID, FLUID_DARK, y0, y1, w=0.9)
    c.light(glass * c.mask(lambda p: p.ellipse(40, (y0 + y1) / 2, 22, 40), blur=8.0), (180, 255, 170), 0.5)
    # A thin meniscus and glass thickness behind the suspended prototype.
    c.put(glass * c.mask(box(x0, y0 + 5, x1, y0 + 7)), (130, 241, 153), 0.75)
    c.put(glass * c.mask(box(x0, y0 + 7, x1, y0 + 8)), FLUID_DARK, 0.5)
    c.put(glass * c.mask(box(x0, y0 + 9, x0 + 5, y1 - 4)), FLUID_DARK, 0.4)
    c.put(glass * c.mask(box(x1 - 5, y0 + 9, x1, y1 - 4)), FLUID_DARK, 0.4)
    del w


def _vat_front(c: Canvas, frame: int) -> None:
    w, h = 80, 144
    x0, y0, x1, y1 = VAT_GLASS
    # Bubbles, rising: each frame a sixth of the way on.
    rng = c.rand("bubbles")
    bubbles = []
    for _ in range(9):
        bx, speed, r = rng.uniform(x0 + 4, x1 - 4), rng.uniform(10, 18), rng.uniform(0.9, 2.2)
        y = y1 - 4 - ((rng.uniform(0, 90) + speed * frame) % (y1 - y0 - 8))
        bubbles.append((bx + 1.2 * math.sin(frame + bx), y, r))
    c.put(c.mask(lambda p: [p.ring(x, y, r, 0.6) for x, y, r in bubbles]), (220, 255, 220), 0.9)
    c.put(c.mask(lambda p: [p.ellipse(x - r * 0.3, y - r * 0.3, r * 0.3) for x, y, r in bubbles]), WHITE, 0.9)
    # The light on the glass, and its line.
    c.put(c.mask(box(x0 + 3, y0 + 4, x0 + 6, y1 - 6), blur=0.6), WHITE, 0.45)
    c.put(c.mask(box(x1 - 6, y0 + 4, x1 - 4.6, y1 - 6), blur=0.4), WHITE, 0.3)
    # Narrow side stanchions hold the cap and lower seal together. They
    # flank the original glass bounds and leave the specimen visible.
    for x in (x0 - 3, x1 + 3):
        post = solid(c, box(x - 1.6, y0 + 1, x + 1.6, y1 - 1), IRON, IRON_DARK, y0, y1, w=0.6)
        edge(c, post, "left", IRON_LIGHT, 0.8, 0.85)
        for y in (y0 + 4, y1 - 6):
            solid(c, box(x - 3, y, x + 3, y + 3.5), BRASS, BRASS_DARK, y, y + 3.5, w=0.45)
    for y in (y0 + 1.5, y1 - 3):
        seal = solid(c, box(x0 - 3, y, x1 + 3, y + 3.0), IRON_DARK, w=0.55)
        edge(c, seal, "top", IRON_LIGHT, 0.65, 0.85)
    # The cap, its pipes and compression fittings.
    cap = solid(c, box(8, y0 - 14, 72, y0 + 2), BRASS, BRASS_DARK, y0 - 14, y0 + 2, w=0.9)
    edge(c, cap, "top", BRASS_LIGHT, 1.2, 0.8)
    solid(c, box(12, y0 - 11, 68, y0 - 2), IRON_DARK, w=0.45)
    solid(c, box(30, y0 - 10, 50, y0 - 3), BRASS, BRASS_DARK, y0 - 10, y0 - 3, w=0.45)
    words(c, "07", 40, y0 - 9, 5.0, ink=INK)
    rivets(c, [(15, y0 - 6), (22, y0 - 6), (58, y0 - 6), (65, y0 - 6)], 0.8)
    solid(c, lambda p: p.line([(26, y0 - 14), (26, y0 - 18), (8, y0 - 18)], 3.0), COPPER, w=0.6)
    solid(c, lambda p: p.line([(56, y0 - 14), (56, 5), (72, 5)], 3.0), COPPER, w=0.6)
    solid(c, box(3, y0 - 20, 9, y0 - 16), COPPER_DARK, w=0.5)
    for x in (26, 56):
        solid(c, box(x - 3.5, y0 - 16.5, x + 3.5, y0 - 13), BRASS, BRASS_DARK, y0 - 16.5, y0 - 13, w=0.45)
    solid(c, box(71, 2.5, 77, 7.5), COPPER_DARK, w=0.45)
    c.put(c.mask(lambda p: p.line([(12, y0 - 18.8), (23, y0 - 18.8)], 0.75)), BRASS_LIGHT, 0.8)
    c.put(c.mask(lambda p: p.line([(59, 4.2), (71, 4.2)], 0.75)), BRASS_LIGHT, 0.8)
    del w, h


def _prototype_in_the_vat() -> Image.Image:
    """The Failed Prototype as he floats: a frame of his own sheet, sunk in
    green, at the vat's frame scale."""
    from ..characters import evil_failed_prototype as fp

    img = fp._render_frame("fall", 2, 6)
    a = img.getchannel("A")
    img = img.crop(a.getbbox())
    # His sheet is about 0.75 px to the cm; the vat is PX px to a world unit
    # (2.58 cm): he is 130 cm, about 50 units, and the vat is 52 wide.
    k = (46.0 * PX) / img.size[1]
    img = img.resize((max(1, round(img.size[0] * k)), max(1, round(img.size[1] * k))), Image.Resampling.LANCZOS)
    rgb = np.asarray(img, np.float32)
    green = np.array([40, 150, 70], np.float32)
    rgb[:, :, :3] = rgb[:, :, :3] * 0.35 + green * 0.65 * (0.5 + 0.5 * rgb[:, :, :3].mean(axis=2, keepdims=True) / 255.0)
    rgb[:, :, 3] *= 0.8
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGBA")


def _specimen_vat_frame(name: str, frame: int) -> Image.Image:
    w, h = PROPS[name][0], PROPS[name][1]
    back = Canvas(name, w, h, origin=(0.0, 0.0), ppu=PX)
    _vat_back(back, frame)
    out = back.image()
    body = _prototype_in_the_vat().rotate(-8.0 + 4.0 * math.sin(frame * math.tau / 6.0), resample=Image.Resampling.BICUBIC, expand=True)
    x0, y0, x1, y1 = VAT_GLASS
    bob = 2.0 * math.sin(frame * math.tau / 6.0)
    at = (int(round(((x0 + x1) / 2.0) * PX - body.size[0] / 2.0)), int(round(((y0 + y1) / 2.0 + 2.0 + bob) * PX - body.size[1] / 2.0)))
    out.alpha_composite(body, at)
    front = Canvas(name + " front", w, h, origin=(0.0, 0.0), ppu=PX)
    _vat_front(front, frame)
    out.alpha_composite(front.image())
    return out


# ---------------------------------------------------------------------------
# 11. The operating table
# ---------------------------------------------------------------------------


def _operating_table(c: Canvas) -> None:
    w, h = 176, 72
    g = h
    # The lamp: a stand at the left, an arm over the table, a dome.
    solid(c, box(3, g - 4, 24, g), IRON_DARK, w=0.7)
    solid(c, box(8, g - 12, 17, g - 4), IRON, IRON_DARK, g - 12, g, w=0.6)
    mast = solid(c, box(10, 8, 14, g - 9), IRON, IRON_DARK, 8, g, w=0.7)
    edge(c, mast, "left", STEEL, 0.85, 0.7)
    # Two connected segments and a counterbalanced articulated lamp head.
    solid(c, lambda p: p.line([(12, 9), (46, 4.5), (84, 9)], 3.8), IRON, w=0.7)
    c.put(c.mask(lambda p: p.line([(15, 7.9), (46, 3.6), (80, 7.9)], 0.85)), STEEL)
    for x, y in ((12, 9), (46, 4.5), (84, 9)):
        solid(c, lambda p: p.ellipse(x, y, 2.8), IRON_LIGHT, w=0.55)
        rivets(c, [(x, y)], 0.85)
    solid(c, lambda p: p.line([(84, 9), (88, 14)], 2.4), IRON, w=0.6)
    solid(c, box(83, 11, 93, 14), BRASS, w=0.45)
    dome = solid(c, lambda p: p.poly([(70, 22), (74, 17), (80, 13), (96, 13), (102, 17), (106, 22)]), IRON_LIGHT, IRON_DARK, 12, 22, w=0.8)
    edge(c, dome, "top", STEEL, 1, 0.8)
    solid(c, box(69, 21, 107, 23), IRON_DARK, w=0.45)
    for x in (77, 88, 99):
        c.put(c.mask(lambda p: p.ellipse(x, 23, 4.2, 1.1)), LAMP)

    c.light(c.mask(lambda p: p.ellipse(88, 30, 30, 12), blur=6.0) * (c.alpha > 0.5), GLOW, 0.3)
    # The cables: off the right end, down to the floor.
    solid(c, lambda p: p.line([(150, 40), (160, 50), (164, 62), (170, 70)], 1.8), (30, 30, 34), w=0.5)
    solid(c, lambda p: p.line([(146, 42), (150, 60), (158, 68), (166, 70)], 1.6), RED_DARK, w=0.5)
    # The table: an iron pedestal, a top, a sheet, straps.
    # Hydraulic column and foot-operated lift; no change to the deck height.
    solid(c, box(76, 46, 100, 54), IRON, IRON_DARK, 46, 54, w=0.65)
    solid(c, box(82, 49, 94, 63), STEEL, IRON_LIGHT, 49, 63, w=0.6)
    solid(c, box(77, 58, 99, g - 5), IRON, IRON_DARK, 58, g, w=0.75)
    solid(c, box(75, 58, 101, 61), IRON_LIGHT, w=0.45)
    solid(c, box(57, g - 5, 119, g), IRON_DARK, w=0.7)
    solid(c, lambda p: p.line([(98, 64), (112, 64), (118, 60)], 1.8), IRON_LIGHT, w=0.5)
    solid(c, box(115, 59, 124, 61.4), IRON_DARK, w=0.4)
    rivets(c, [(62, g - 2.5), (114, g - 2.5)], 0.75)
    deck = solid(c, box(22, 38, 154, 46), IRON_LIGHT, IRON_DARK, 38, 46, w=0.9)
    edge(c, deck, "bottom", IRON_DARK, 1.2, 0.8)
    rivets(c, [(28, 42), (148, 42), (88, 42)], 1.0)
    for x in (28, 146):
        solid(c, box(x - 3, 44, x + 3, 49), IRON_DARK, w=0.45)
    sheet = solid(c, lambda p: p.poly([(26, 35), (150, 35), (152, 44), (146, 54), (134, 48), (120, 56), (104, 47), (60, 50), (44, 46), (28, 54), (24, 44)]),
                  WHITE, (180, 180, 176), 35, 56, w=0.7)
    c.put(sheet * c.mask(lambda p: [p.line([(x, 37), (x + 3, 50)], 0.7) for x in (48, 84, 116, 140)]), (170, 170, 168), 0.7)
    # Folded hem and deeper fabric folds where the sheet droops.
    c.put(sheet * c.mask(lambda p: p.line([(28, 52), (44, 44), (60, 48), (104, 45), (120, 54), (134, 46), (146, 52)], 1.1)), (142, 145, 148), 0.75)
    c.put(sheet * c.mask(box(60, 40, 76, 50), blur=1.0), (160, 40, 40), 0.25)
    for x in (44, 92, 132):
        strap = solid(c, box(x, 33, x + 7, 47), LEATHER, LEATHER_DARK, 33, 47, w=0.6)
        del strap
        solid(c, box(x + 0.8, 38, x + 6.2, 42), BRASS, BRASS_DARK, 38, 42, w=0.4)
        c.put(c.mask(box(x + 2, 39, x + 5, 41)), LEATHER_DARK)
        c.put(c.mask(box(x + 3, 38.7, x + 3.8, 41.3)), BRASS_LIGHT)

    del deck, w


# ---------------------------------------------------------------------------
# 11b. Wolfenstein's bench
# ---------------------------------------------------------------------------
#
# Jon (2026-11-11): Wolfenstein "should likely be on a bench with a sheet
# covering him to start". The slab of the lab he was made on: a long top of
# riveted iron on two heavy iron trestles, a gutter along its edge, leather
# straps with brass buckles hanging off it. Its top is `BENCH_TOP` units over
# the floor: his rows `bench_sleep` and `bench_wake` (`wolfenstein`) draw him
# lying on it, and sitting on its edge, when its middle is under his feet
# anchor. It stays when he gets up.

BENCH_W, BENCH_H = 176, 40
#: The top of the slab, units over the floor (his rows' ``BENCH_UP``).
BENCH_TOP = 37.6


def _wolfenstein_bench(c: Canvas) -> None:
    w, h = BENCH_W, BENCH_H
    g = h
    top = g - BENCH_TOP
    # The trestles: two splayed iron legs at each end, a riveted bar between.
    for x in (22, w - 22):
        for dx in (-7, 7):
            solid(c, lambda p, x=x, dx=dx: p.poly([(x + dx * 0.4 - 2.4, top + 8), (x + dx * 0.4 + 2.4, top + 8), (x + dx + 2.4, g - 1.5),
                                                   (x + dx - 2.4, g - 1.5)]), IRON, IRON_DARK, top + 8, g, w=0.8)
            solid(c, box(x + dx - 4, g - 2.5, x + dx + 4, g), IRON_DARK, w=0.6)
    for x in (22, w - 22):
        mount = solid(c, box(x - 10, top + 7.5, x + 10, top + 12.5), IRON_LIGHT, IRON_DARK, top + 7.5, top + 12.5, w=0.55)
        edge(c, mount, "bottom", IRON_DARK, 0.7, 0.8)
        solid(c, lambda p: p.poly([(x - 5, top + 12), (x + 5, top + 12), (x + 9, g - 15), (x - 9, g - 15)]), IRON, IRON_DARK, top + 12, g - 15, w=0.55)
        rivets(c, [(x - 6, top + 10), (x + 6, top + 10)], 0.8)
        for dx in (-7, 7):
            c.put(c.mask(lambda p: p.line([(x + dx * 0.65, top + 14), (x + dx, g - 4)], 0.7)), IRON_LIGHT, 0.7)
    bar = solid(c, box(22, g - 15, w - 22, g - 11), IRON, IRON_DARK, g - 15, g - 11, w=0.8)
    edge(c, bar, "top", IRON_LIGHT, 1.0, 0.5)
    rivets(c, [(x, g - 13) for x in (30, 60, 88, 116, w - 30)], 0.9)
    # The slab: the top face, a little of it seen, and its thick front edge.
    face = solid(c, lambda p: p.poly([(3, top + 1.5), (6, top), (w - 6, top), (w - 3, top + 1.5)]), IRON_LIGHT, IRON, top, top + 1.5, w=0.6)
    del face
    slab = solid(c, box(2, top + 1.5, w - 2, top + 9), IRON, IRON_DARK, top + 1.5, top + 9, w=0.9)
    edge(c, slab, "top", IRON_LIGHT, 1.2, 0.6)
    # The gutter along its front, and its drain spout at the foot end.
    c.put(slab * c.mask(lambda p: p.line([(6, top + 4.2), (w - 6, top + 4.2)], 1.0)), IRON_DARK, 0.9)
    c.put(slab * c.mask(lambda p: p.line([(6, top + 4.9), (w - 6, top + 4.9)], 0.6)), IRON_LIGHT, 0.7)
    solid(c, lambda p: p.poly([(w - 10, top + 8), (w - 4, top + 8), (w - 6, top + 13), (w - 9, top + 13)]), IRON_DARK, w=0.6)
    rivets(c, [(x, top + 6.6) for x in range(10, w - 6, 18)], 0.9)
    # Old stains on it, and the marks of claws.
    c.put(slab * c.mask(lambda p: p.ellipse(70, top + 6, 9, 2.2), blur=1.2), RED_DARK, 0.35)
    c.put(slab * c.mask(lambda p: p.ellipse(126, top + 5, 6, 1.6), blur=1.0), RED_DARK, 0.3)
    _claw_marks(c, 96, top + 2.5, 5.0)
    # The straps: hanging off its edge, each with a brass buckle.
    for x, drop in ((40, 14), (84, 11), (128, 15)):
        solid(c, lambda p, x=x, drop=drop: p.poly([(x, top + 8), (x + 5, top + 8), (x + 5.5, top + 8 + drop), (x + 0.5, top + 8 + drop)]),
              LEATHER, LEATHER_DARK, top + 8, top + 8 + drop, w=0.6)
        solid(c, box(x - 0.5, top + 11, x + 6, top + 15), BRASS, BRASS_DARK, top + 11, top + 15, w=0.4)
        c.put(c.mask(box(x + 1.0, top + 12, x + 4.5, top + 14)), LEATHER_DARK)
        c.put(c.mask(box(x + 2.3, top + 11.6, x + 3, top + 14.6)), BRASS_LIGHT)
        for y in np.arange(top + 17, top + 8 + drop - 1, 2.7):
            c.put(c.mask(lambda p: p.ellipse(x + 2.7, y, 0.55)), LEATHER_DARK)

    del w


# ---------------------------------------------------------------------------
# 12. The iron throne
# ---------------------------------------------------------------------------


def _claw_marks(c: Canvas, x: float, y: float, length: float) -> None:
    c.put(c.mask(lambda p: [p.line([(x + k * 3.0, y), (x + k * 3.0 + length * 0.35, y + length)], 1.0) for k in range(3)]), (18, 16, 22))
    c.put(c.mask(lambda p: [p.line([(x + k * 3.0 + 0.8, y), (x + k * 3.0 + 0.8 + length * 0.35, y + length)], 0.5) for k in range(3)]), IRON_LIGHT, 0.8)


def _chain(c: Canvas, pts) -> None:
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        steps = max(2, int(math.dist((ax, ay), (bx, by)) / 4.0))
        links = [(ax + (bx - ax) * k / steps, ay + (by - ay) * k / steps) for k in range(steps)]
        c.put(c.mask(lambda p: [p.ring(x, y, 2.2 if k % 2 else 1.6, 1.2) for k, (x, y) in enumerate(links)]), INK)
        c.put(c.mask(lambda p: [p.ring(x, y, 2.2 if k % 2 else 1.6, 0.6) for k, (x, y) in enumerate(links)]), IRON_LIGHT)


def _iron_throne(c: Canvas) -> None:
    w, h = 160, 192
    g = h
    # The back: a tall riveted plate with spikes, the mark on it.
    for k, x in enumerate((36, 52, 68, 80, 92, 108, 124)):
        tall = 13 if k == 3 else 10 if k in (2, 4) else 7
        solid(c, lambda p: p.poly([(x - 5, 16), (x, 16 - tall), (x + 5, 16)]), IRON, IRON_DARK, 16 - tall, 16, w=0.7)
    back = solid(c, lambda p: p.poly([(28, 16), (132, 16), (128, 120), (32, 120)]), IRON, IRON_DARK, 16, 120, w=1.0)
    edge(c, back, "left", IRON_LIGHT, 1.8, 0.5)
    c.put(back * c.mask(lambda p: [p.line([(30, y), (130, y)], 0.8) for y in (40, 68, 96)]), IRON_DARK, 0.9)
    rivets(c, [(x, y) for y in (21, 44, 72, 100) for x in (36, 124)] + [(x, 21) for x in (60, 80, 100)], 1.3)
    mark(c, 80, 56, 20, ring=4)
    # The seat, a red cushion.
    solid(c, box(20, 118, 140, 130), IRON, IRON_DARK, 118, 130, w=1.0)
    cushion = solid(c, lambda p: p.poly([(34, 108), (126, 108), (130, 120), (30, 120)]), RED_LIGHT, RED_DARK, 108, 120, w=0.8)
    edge(c, cushion, "top", (226, 96, 90), 1.0, 0.6)
    # The arms, with the marks of claws, and chains off them.
    for x0, x1 in ((10, 40), (120, 150)):
        arm = solid(c, box(x0, 88, x1, 128), IRON, IRON_DARK, 88, 128, w=1.0)
        edge(c, arm, "top", IRON_LIGHT, 1.6, 0.7)
        solid(c, lambda p: p.ellipse((x0 + x1) / 2, 88, (x1 - x0) / 2 + 2, 5), IRON_LIGHT, IRON, 83, 93, w=0.8)
        rivets(c, [(x0 + 5, 100), (x1 - 5, 100), (x0 + 5, 120), (x1 - 5, 120)], 1.1)
        _claw_marks(c, x0 + 8, 95, 16)
    _chain(c, [(14, 112), (8, 140), (16, 166)])
    _chain(c, [(146, 112), (152, 146), (144, 170)])
    # The block under it, and its step.
    block = solid(c, box(18, 130, 142, g - 12), IRON_DARK, (24, 24, 30), 130, g, w=1.0)
    c.put(block * c.mask(lambda p: [p.line([(18, y), (142, y)], 0.8) for y in (150, 168)]), INK, 0.7)
    rivets(c, [(x, y) for x in (26, 80, 134) for y in (140, 160)], 1.2)
    step = solid(c, box(6, g - 12, 154, g), STONE, STONE_DARK, g - 12, g, w=0.9)
    edge(c, step, "top", STONE_LIGHT, 1.4, 0.7)
    del w


# ---------------------------------------------------------------------------
# 15. The old drain: its cracked wall, its cracked floor, and the breach
# ---------------------------------------------------------------------------
#
# Jon (2026-10-25): "Do a cracked stone look" for the secret passage under
# the castle. A weak place in the castle's own stone: the blocks of the
# castle walls, split by a crack that runs through them, chips out of their
# edges, a block pushed out of its course, grit at the foot. Shut, it is a
# `LockWall` look (it fills the box of its wall); broken through, what is
# left is the breach: rubble and the broken ends of the courses.

CRACK = (12, 12, 18)
CRACK_EDGE = (176, 188, 208)


def _crack_path(rng, x0: float, y0: float, x1: float, y1: float, steps: int, wander: float):
    """A crack from (x0, y0) to (x1, y1): a zigzag that wanders `wander`
    world units to each side."""
    pts = [(x0, y0)]
    for k in range(1, steps):
        t = k / steps
        pts.append((x0 + (x1 - x0) * t + rng.uniform(-wander, wander), y0 + (y1 - y0) * t + rng.uniform(-wander, wander) * 0.4))
    pts.append((x1, y1))
    return pts


def _cracks(c: Canvas, wall: np.ndarray, paths, width: float) -> None:
    """Cracks along `paths`, cut into `wall`: black, with a light lip on
    their upper edge where the stone breaks."""
    lip = c.mask(lambda p: [p.line([(x, y - width * 0.6) for x, y in pts], width * 0.7) for pts in paths])
    c.put(lip * wall, CRACK_EDGE, 0.55)
    deep = c.mask(lambda p: [p.line(pts, width) for pts in paths])
    c.put(deep * wall, CRACK)


def _cracked_masonry(c: Canvas, w: float, h: float, tag: str, upright: bool) -> None:
    """Castle blocks over `w` by `h`, split by cracks; a block chipped and
    one pushed out of its course."""
    rng = c.rand(tag, "cracks")
    wall = CG.blocks(c, 0, 0, w, h, (tag, "wall"), row_h=16.0 if not upright else 24.0)
    paths = []
    if upright:
        # One crack down the whole height, and its branches out to the sides.
        trunk = _crack_path(rng, w * 0.55, 0, w * 0.4, h, 14, w * 0.18)
        paths.append(trunk)
        for k in (3, 6, 9, 12):
            x, y = trunk[k]
            side = -1 if k % 2 else 1
            paths.append(_crack_path(rng, x, y, x + side * w * rng.uniform(0.35, 0.55), y + rng.uniform(6, 16), 4, 2.0))
    else:
        # Across its top, where it is walked on, and down from that into it.
        trunk = _crack_path(rng, 0, 9.0, w, 7.0, 12, 3.0)
        paths.append(trunk)
        for k in (3, 6, 10):
            x, y = trunk[k]
            paths.append(_crack_path(rng, x, y, x + rng.uniform(-14, 14), h * rng.uniform(0.55, 0.95), 6, 4.0))
    _cracks(c, wall, paths, 1.6)
    # Chips out of the block edges along the crack: the mortar shows.
    chips = c.mask(lambda p: [p.poly([(x - 2.4, y), (x + rng.uniform(-0.6, 0.6), y - rng.uniform(1.6, 2.6)), (x + 2.4, y)]) for pts in paths[:1] for x, y in pts[2:-1:3]])
    c.put(chips * wall, CRACK, 0.85)
    # A block pushed out of its course: lit on its edge, a dark gap behind.
    if upright:
        bx, by = w * 0.2, h * 0.62
        c.put(c.mask(box(bx - 1.0, by - 1.0, bx + 18.0, by + 13.0)), CRACK)
        solid(c, box(bx + 1.5, by, bx + 19.5, by + 12.0), scale(STONE, 1.06), w=0.6)
        c.put(c.mask(box(bx + 1.5, by, bx + 19.5, by + 2.5)), STONE_LIGHT, 0.8)
    # Its outline, as every part of the castle has.
    outline = grow(c, wall, 0.9) - wall
    c.put(np.clip(outline, 0, 1), INK)


def _cracked_wall(c: Canvas) -> None:
    _cracked_masonry(c, 64, 160, "drain_wall", upright=True)
    # Grit at its foot, fallen out of the crack.
    rng = c.rand("drain_wall", "grit")
    grit = c.mask(lambda p: [p.ellipse(rng.uniform(4, 60), 160 - rng.uniform(1.0, 3.0), rng.uniform(1.0, 2.4), rng.uniform(0.8, 1.6)) for _ in range(11)])
    solid(c, grit, STONE_DARK, w=0.4)


def _cracked_floor(c: Canvas) -> None:
    """The drain's mouth in a floor, shut: a block of the floor's masonry,
    cracked across where it is walked on and down into it."""
    _cracked_masonry(c, 96, 96, "drain_floor", upright=False)


def _cracked_niche(c: Canvas) -> None:
    """The cage of the drain's lever: a niche of the same cracked stone,
    walled up over the lever until the Inugami is dead."""
    _cracked_masonry(c, 56, 64, "drain_niche", upright=True)


#: How a cracked stone look breaks when its lock wall opens (Jon,
#: 2026-10-25: the wall "CRUMBLES when it opens"): its row `break`. The first
#: frame draws it already broken, its blocks parted with dark between them,
#: because the way is open from that frame; then they fall and tip and land
#: at the foot of the frame, and fade into the breach the room draws behind.
BREAK_FRAMES, BREAK_MS, BREAK_FADE = 14, 45, 4


def _chunks(img: Image.Image, course_px: int, tag: str):
    """`img` cut into blocks along its courses, each `course_px` tall and
    two or three across: (crop, left, top)."""
    import random as _random

    rng = _random.Random(tag)
    w, h = img.size
    out = []
    y = h
    row = 0
    while y > 0:
        top = max(0, y - course_px)
        cuts = sorted({0, w, *[rng.randint(int(w * 0.25), int(w * 0.75)) for _ in range(1 if w < 150 else 2)]})
        if row % 2:
            cuts = sorted({0, w, *[c + rng.randint(-8, 8) for c in cuts[1:-1]]})
        for x0, x1 in zip(cuts, cuts[1:]):
            if x1 - x0 > 4:
                out.append((img.crop((x0, top, x1, y)), x0, top))
        y = top
        row += 1
    return out


def _break_frame(name: str, frame: int, n: int, course_world: float) -> Image.Image:
    """Frame `frame` of the `break` row of the cracked look `name`."""
    return break_frame(draw(name, 0), name, frame, n, int(round(course_world * PX)))


def break_frame(whole: Image.Image, name: str, frame: int, n: int, course_px: int) -> Image.Image:
    """Frame `frame` of `n` as the picture `whole` breaks into blocks
    `course_px` high and falls to the foot of its frame."""
    import random as _random

    w, h = whole.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rng = _random.Random(f"{name}:break")
    pieces = _chunks(whole, course_px, name)
    t = frame * BREAK_MS / 1000.0
    fade_from = (n - BREAK_FADE) * BREAK_MS / 1000.0
    alpha = 1.0 if t < fade_from else max(0.0, 1.0 - (t - fade_from) / (BREAK_FADE * BREAK_MS / 1000.0))
    g = 3600.0  # frame px / s / s
    for crop, x0, y0 in pieces:
        cw, ch = crop.size
        cx = x0 + cw / 2.0
        # Out from the crack, a little up, and a turn.
        # Out from the crack, but within the opening: the frame is the box
        # of the wall, and what goes past it is cut.
        vx = (cx - w / 2.0) * rng.uniform(0.5, 0.9) + rng.uniform(-12, 12)
        vy = -rng.uniform(20, 90) * (1.0 - y0 / h)
        spin = rng.uniform(-300, 300)
        # From the first frame the blocks are parted.
        t0 = t + 0.035
        x = x0 + vx * t0
        y = y0 + vy * t0 + 0.5 * g * t0 * t0
        rest = h - ch - rng.uniform(0, 4)
        landed = y >= rest
        if landed:
            y = rest
        angle = spin * min(t0, 0.25) * (0.3 if landed else 1.0)
        piece = crop.rotate(angle, resample=Image.BICUBIC, expand=True)
        if alpha < 1.0:
            a = piece.getchannel("A").point(lambda v: int(v * alpha))
            piece.putalpha(a)
        px = int(round(min(max(x, 0.0), w - cw) - (piece.width - cw) / 2))
        py = int(round(y - (piece.height - ch) / 2))
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        layer.paste(piece, (px, py), piece)
        out = Image.alpha_composite(out, layer)
    return out


#: The cracked looks that break, and the height of a course of each (world
#: units: the cut follows the courses of its blocks).
BREAKS = {"castle_cracked_wall": 24.0, "castle_cracked_floor": 16.0, "castle_cracked_niche": 24.0}


def _drain_breach(c: Canvas) -> None:
    """The wall broken through: a heap of its blocks at the foot of the
    opening, and the broken ends of the courses at its sides. As wide as
    the wall and a little more: the shut wall is drawn over it and hides it."""
    w, h = 72, 48
    rng = c.rand("drain_breach")
    # The broken ends of the courses, low, at each side: blocks in steps,
    # the top one snapped off.
    for side in (0, 1):
        for k, (bw, bh) in enumerate(((12.0, 12.0), (9.0, 12.0), (5.0, 10.0))):
            x0 = 0.0 if side == 0 else w - bw
            x1 = x0 + bw
            y1 = h - 12.0 * k
            snap = rng.uniform(1.0, 3.0) if k == 2 else 0.0
            pts = [(x0, y1), (x0, y1 - bh + (snap if side else 0.0)), (x1, y1 - bh + (0.0 if side else snap)), (x1, y1)]
            m = solid(c, lambda p: p.poly(pts), scale(STONE, rng.uniform(0.9, 1.05)), w=0.7)
            edge(c, m, "top", STONE_LIGHT, 1.0, 0.6)
    # The heap: blocks of the wall, fallen and tipped, the biggest at the
    # bottom, smaller ones over them.
    for k in range(9):
        bw = rng.uniform(9, 16) * (1.0 if k < 4 else 0.7)
        bh = bw * rng.uniform(0.45, 0.65)
        cx = rng.uniform(15, w - 15)
        cy = h - bh * 0.5 - (0.0 if k < 4 else rng.uniform(4, 12))
        a = math.radians(rng.uniform(-25, 25))
        ca, sa = math.cos(a), math.sin(a)
        pts = [(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca) for dx, dy in ((-bw / 2, -bh / 2), (bw / 2, -bh / 2), (bw / 2, bh / 2), (-bw / 2, bh / 2))]
        m = solid(c, lambda p: p.poly(pts), scale(STONE, rng.uniform(0.85, 1.08)), w=0.7)
        edge(c, m, "top", STONE_LIGHT, 1.0, 0.7)
        edge(c, m, "bottom", STONE_DARK, 1.2, 0.5)
    grit = c.mask(lambda p: [p.ellipse(rng.uniform(2, w - 2), h - rng.uniform(0.6, 2.4), rng.uniform(0.8, 2.0), rng.uniform(0.6, 1.4)) for _ in range(14)])
    solid(c, grit, STONE_DARK, w=0.3)


# ---------------------------------------------------------------------------
# The targets
# ---------------------------------------------------------------------------

#: name: (width, height, draw, frames, ms, tags). `draw(c, frame)` paints a
#: frame on a canvas, or `None` for a prop that makes its own frames.
PROPS: Dict[str, Tuple[float, float, Callable, int, int, List[str]]] = {
    "castle_guard_post": (160, 112, lambda c, f: _guard_post(c), 1, 400, ["prop", "scenery", "castle", "furniture"]),
    "castle_wanted_poster": (48, 64, lambda c, f: _wanted_poster(c), 1, 400, ["prop", "scenery", "castle", "poster"]),
    "castle_propaganda_poster_a": (48, 72, lambda c, f: _poster_a(c), 1, 400, ["prop", "scenery", "castle", "poster"]),
    "castle_propaganda_poster_b": (48, 72, lambda c, f: _poster_b(c), 1, 400, ["prop", "scenery", "castle", "poster"]),
    "castle_propaganda_poster_c": (48, 72, lambda c, f: _poster_c(c), 1, 400, ["prop", "scenery", "castle", "poster"]),
    "castle_searchlight": (64, 80, lambda c, f: _searchlight(c), 1, 400, ["prop", "scenery", "castle", "light"]),
    "castle_bunk_bed": (BUNK_FRAME_W, BUNK_H, lambda c, f: _bunk_bed(c), 1, 400, ["prop", "scenery", "castle", "furniture", "barracks"]),
    "castle_locker_row": (128, 96, lambda c, f: _locker_row(c), 1, 400, ["prop", "scenery", "castle", "furniture", "barracks"]),
    "castle_mess_table": (160, 48, lambda c, f: _mess_table(c), 1, 400, ["prop", "scenery", "castle", "furniture", "barracks"]),
    "castle_rally_podium": (128, 96, lambda c, f: _rally_podium(c), 1, 400, ["prop", "scenery", "castle", "furniture"]),
    "castle_tesla_coil": (64, 176, _tesla_coil, 6, 70, ["prop", "scenery", "castle", "lab", "animated"]),
    "castle_specimen_vat": (80, 144, None, 6, 140, ["prop", "scenery", "castle", "lab", "animated"]),
    "castle_operating_table": (176, 72, lambda c, f: _operating_table(c), 1, 400, ["prop", "scenery", "castle", "lab", "furniture"]),
    "castle_iron_throne": (160, 192, lambda c, f: _iron_throne(c), 1, 400, ["prop", "scenery", "castle", "throne_room", "furniture"]),
    # Wolfenstein lies on it under his sheet until he wakes (`wolfenstein`'s
    # `bench_sleep` and `bench_wake`).
    "wolfenstein_bench": (BENCH_W, BENCH_H, lambda c, f: _wolfenstein_bench(c), 1, 400, ["prop", "scenery", "castle", "lab", "furniture"]),
    # The old drain: a `LockWall` look of each way it is shut, and what is
    # left when it is broken through.
    "castle_cracked_wall": (64, 160, lambda c, f: _cracked_wall(c), 1, 400, ["prop", "door", "castle", "secret"]),
    "castle_cracked_floor": (96, 96, lambda c, f: _cracked_floor(c), 1, 400, ["prop", "door", "castle", "secret"]),
    "castle_cracked_niche": (56, 64, lambda c, f: _cracked_niche(c), 1, 400, ["prop", "door", "castle", "secret"]),
    "castle_drain_breach": (72, 48, lambda c, f: _drain_breach(c), 1, 400, ["prop", "scenery", "castle", "rubble"]),
}


def _frame_size(name: str) -> Tuple[int, int]:
    w, h = PROPS[name][0], PROPS[name][1]
    return (int(w * PX), int(h * PX))


def draw(name: str, frame: int = 0) -> Image.Image:
    """One frame of the prop `name`."""
    w, h, paint = PROPS[name][0], PROPS[name][1], PROPS[name][2]
    if paint is None:
        return _specimen_vat_frame(name, frame)
    c = Canvas(name, w, h, origin=(0.0, 0.0), ppu=PX)
    paint(c, frame)
    return c.image()


def _renderer(name: str):
    frames, ms = PROPS[name][3], PROPS[name][4]

    def render_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
        if anim == "break" and name in BREAKS:
            return _break_frame(name, frame_idx, nframes, BREAKS[name])
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        return draw(name, frame_idx)

    def frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
        del anim, frame_idx, nframes
        fw, fh = _frame_size(name)
        return {"anchors": {"foot": {"x": fw / 2, "y": float(fh)},
                            **{f"contact:{seat}": {"x": x * PX / fw, "y": y * PX / fh} for seat, (x, y) in SEATS.get(name, {}).items()}}, "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

    def render(out_dir: str | Path, **opts) -> List[Path]:
        del opts
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=name,
            rows=[("idle", frames, ms)] + ([("break", BREAK_FRAMES, BREAK_MS)] if name in BREAKS else []),
            render_fn=render_frame,
            out_dir=out_dir,
            frame_size=_frame_size(name),
            frame_meta_fn=frame_meta,
            auto_crop=False,
            actor_metadata=_actor(name),
        )
        return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

    return render


def _actor(name: str) -> dict:
    tags = PROPS[name][5]
    return {
        "actor": {"character_id": f"prop_{name}", "display_name": name.replace("_", " ").title()},
        "body": {"body_plan": "Prop", "body_kind": "Scenery", "mass_class": "Heavy", "locomotion_hint": "Static", "traits": tags},
        "brain": {"default_preset": "stand_still"},
        "actions": {"default_preset": "peaceful"},
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
        "tags": tags,
    }


#: The places of a prop that a body sits at, in its own units.
SEATS = {"wolfenstein_bench": {"seat": (22, 3), "seat_2": (66, 3), "seat_3": (110, 3), "seat_4": (154, 3)}}

TARGETS = {name: {"render": _renderer(name), "actor_metadata": _actor(name)} for name in PROPS}

__all__ = ["PROPS", "PX", "BENCH_TOP", "BUNK_LOWER_TOP", "BUNK_UPPER_TOP", "TARGETS", "draw"]
