"""Inside the houses of the Math town: the furniture and the fittings of its rooms.

Jon, 2026-10-22: "Add more game world content to math town", and of what I
offered, "Enterable interiors". Three rooms, each its own LDtk level in the
theme `math_interior` (whitewashed plaster, a wainscot of hexagonal tiles,
timber under the ceiling: `backgrounds/math_town.interior`):

- The café on the first terrace, "The Convergent Series": a counter with a
  brass espresso machine, a chalkboard menu, marble tables, a shelf of jars,
  windows onto the terrace, lamps.
- The Surveyor's Office on the second terrace: the great map of the town on
  the wall (whose street runs off its right edge and comes back on its left),
  a drafting table, a cabinet of map drawers, a theodolite, and a gallery of
  rolled maps up a ladder.
- The Observatory on the summit: the inside of the dome with its slit open
  on the night, the brass telescope on its pier, its platform, a star chart
  (the same stars at both of its edges) and the astronomer's desk.

Each is an LDtk `Prop` (decoration, no collision). Where the art draws a top
a body stands on (the counter, the gallery, the platform), the room places a
still one-way platform. Drawn with `_town_kit` in world units at `PX` pixels
to the unit; each piece is its own target, so a room names the piece it wants
by its `kind`. No rings or round emblems (Jon, 2026-10-14).

Animations:

- ``idle``: 1 frame.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image

from ...authoring.sheet_build import build_sheet
from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._finish import contour, curve, gloss, rod, smooth, solid
from ._town_kit import Canvas, Kit, box, mix, scale
from .castle_godwin import GLYPHS

#: Pixels of the frame to one world unit.
PX = 2

PAL = {
    "stone": (214, 206, 190), "stone_light": (246, 240, 226), "trim": (246, 242, 232), "dark": (40, 52, 70),
    "glass_top": (110, 170, 214), "glass_low": (50, 90, 130), "lamp": (255, 210, 140), "wood": (96, 70, 52),
    "leaf": (70, 128, 80), "iron": (36, 48, 64), "brass": (200, 150, 70), "glaze": (226, 180, 70),
}
WOOD = (120, 84, 58)
WOOD_DARK = (74, 50, 36)
WOOD_LIGHT = (168, 124, 86)
BRASS = (204, 156, 72)
BRASS_LIGHT = (246, 214, 140)
IRON = (40, 46, 56)
MARBLE = (236, 232, 222)
SLATE = (46, 58, 54)
CHALK = (240, 240, 230)
CHALK_DIM = (190, 196, 186)
PAPER = (236, 224, 196)
PAPER_DARK = (196, 178, 140)
INK = (60, 70, 96)
TILE = (70, 112, 170)
TERRACOTTA = (184, 100, 70)
LAMP = (255, 214, 150)
NIGHT = (22, 30, 58)
NIGHT_LOW = (44, 58, 100)
STAR = (250, 246, 226)
LIMESTONE = (228, 216, 192)

# ---- Lettering -------------------------------------------------------------------

#: The glyphs of the castle's signs (`castle_godwin.GLYPHS`), and the ones a
#: menu and a map need that they lack. A grid 4 wide and 6 high.
EXTRA_GLYPHS: Dict[str, List[List[Tuple[float, float]]]] = {
    "J": [[(4, 0), (4, 5.4), (3.4, 6), (0.6, 6), (0, 5.4)]],
    "Q": [[(0.6, 0), (3.4, 0), (4, 0.6), (4, 5.4), (3.4, 6), (0.6, 6), (0, 5.4), (0, 0.6), (0.6, 0)], [(2.4, 4.2), (4, 6.4)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
    "4": [[(3, 6), (3, 0), (0, 4), (4, 4)]],
    "6": [[(4, 0), (0.6, 0), (0, 0.6), (0, 5.4), (0.6, 6), (3.4, 6), (4, 5.4), (4, 3.4), (3.4, 2.8), (0, 2.8)]],
    "8": [[(0.6, 0), (3.4, 0), (4, 0.6), (4, 2.4), (3.4, 3), (0.6, 3), (0, 3.6), (0, 5.4), (0.6, 6), (3.4, 6), (4, 5.4), (4, 3.6), (3.4, 3), (0.6, 3), (0, 2.4), (0, 0.6), (0.6, 0)]],
    "9": [[(4, 3.2), (0.6, 3.2), (0, 2.6), (0, 0.6), (0.6, 0), (3.4, 0), (4, 0.6), (4, 5.4), (3.4, 6), (0, 6)]],
    ".": [[(2, 5.4), (2, 6)]],
    "-": [[(0.8, 3), (3.2, 3)]],
    "+": [[(0.6, 3), (3.4, 3)], [(2, 1.4), (2, 4.6)]],
    "=": [[(0.6, 2.2), (3.4, 2.2)], [(0.6, 3.8), (3.4, 3.8)]],
    "/": [[(4, 0), (0, 6)]],
    "?": [[(0, 1), (0.8, 0), (3.2, 0), (4, 1), (4, 2.2), (2, 3.6), (2, 4.4)], [(2, 5.4), (2, 6)]],
    "'": [[(2, 0), (2, 1.6)]],
    # pi: a bar and two legs.
    "π": [[(0, 1), (4, 1)], [(1.2, 1), (1.2, 6)], [(3, 1), (3, 5.4), (3.6, 6)]],
    # the square root: a tick and its roof.
    "√": [[(0, 3.6), (0.8, 3), (1.8, 6), (2.8, 0), (4.4, 0)]],
    # aleph, as a surveyor's clerk writes it: an X with two hooks.
    "ℵ": [[(0.4, 0), (3.6, 6)], [(3.4, 0), (3.4, 2), (2.4, 2.6)], [(0.6, 6), (0.6, 4), (1.6, 3.4)]],
}
LETTERS = {**GLYPHS, **EXTRA_GLYPHS}


def letters(c: Canvas, text: str, x: float, top: float, h: float, ink, width: float = 1.0, centre: bool = False) -> float:
    """`text` in block capitals `h` high from `x` (or centred on it), drawn
    as strokes `width` of a letter's unit thick. Returns its width."""
    unit = h / 6.0
    adv = unit * 5.4
    total = adv * len(text) - unit * 1.4
    if centre:
        x -= total / 2
    strokes = []
    for ch in text:
        for path in LETTERS.get(ch, []):
            strokes.append([(x + px * unit, top + py * unit) for px, py in path])
        x += adv
    c.put(c.mask(lambda p: [p.line(s, unit * width) for s in strokes]), ink)
    return total


# ---- Pieces that several rooms share ---------------------------------------------


def wood_box(c: Canvas, x0, y0, x1, y1, colour=WOOD, tag="wood") -> np.ndarray:
    """A box of planed wood: grain, a light top edge, a dark foot."""
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, colour)
    grain = c.noise((tag, "grain"), 3, 30, 2)
    c.tone(m * (grain - 0.5), 0.22)
    c.put(m * c.mask(box(x0, y0, x1, y0 + 1.6)), mix(colour, (255, 240, 210), 0.45))
    c.put(m * c.mask(box(x0, y1 - 1.6, x1, y1)), scale(colour, 0.55))
    c.put(c.mask(lambda p: p.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], 0.7)), WOOD_DARK, 0.8)
    return m


def pendant_lamp(c: Canvas, cx, top, drop, lit=0.9) -> None:
    """A lamp on a chain from the ceiling: a brass cap, a glass shade, its glow."""
    c.put(c.mask(lambda p: p.line([(cx, top), (cx, top + drop)], 0.8)), IRON)
    y = top + drop
    c.put(c.mask(lambda p: p.poly([(cx - 3, y), (cx + 3, y), (cx + 10, y + 9), (cx - 10, y + 9)])), BRASS)
    c.put(c.mask(lambda p: p.poly([(cx - 3, y), (cx + 3, y), (cx + 10, y + 9), (cx - 10, y + 9)])) * c.mask(box(cx - 10, y, cx, y + 9)), BRASS_LIGHT, 0.35)
    glow = c.mask(lambda p: p.ellipse(cx, y + 11, 6, 3.5), blur=0.4)
    c.put(glow, LAMP)
    c.light(c.mask(lambda p: p.ellipse(cx, y + 14, 26, 18), blur=6.0), LAMP, 0.55 * lit)


def window_view(c: Canvas, x0, y0, x1, y1) -> None:
    """An arched window in a deep plaster reveal: the glazing bars, the sill.
    It is an opening on what stands behind the room."""
    open_ = c.mask(lambda p: p.arch(x0, y0, x1, y1))
    reveal = c.mask(lambda p: p.arch(x0 - 4, y0 - 4, x1 + 4, y1 + 2))
    c.put(reveal, (226, 210, 186))
    c.tone(reveal * c.mask(box(x0 - 4, y0 - 4, x0, y1)), -0.18)
    c.cut(open_)
    c.put(open_ * c.mask(lambda p: [p.poly([(x0 + a, y1), (x0 + b, y1), (x0 + b + 40, y0), (x0 + a + 40, y0)]) for a, b in ((4, 20), (28, 34))]), (255, 252, 238), .22)
    # The glazing bars: a cross, and the arch's own bar.
    w = x1 - x0
    bars = c.mask(lambda p: [p.line([((x0 + x1) / 2, y0 + w / 2), ((x0 + x1) / 2, y1)], 1.2), p.line([(x0, y0 + w / 2 + (y1 - y0 - w / 2) * 0.45), (x1, y0 + w / 2 + (y1 - y0 - w / 2) * 0.45)], 1.2)])
    c.put(bars * open_, (236, 230, 216))
    c.put(c.mask(box(x0 - 6, y1, x1 + 6, y1 + 4)), (240, 232, 214))
    c.put(c.mask(box(x0 - 6, y1 + 3, x1 + 6, y1 + 4)), (170, 150, 120))


def night_view(c: Canvas, m: np.ndarray, x0, y0, x1, y1) -> None:
    """The night through the slit of the dome: dark blue, many stars."""
    c.paint(m, c.ramp([(y0, NIGHT), (y1, NIGHT_LOW)]))
    rng = c.rand("stars", x0, y0)
    stars = c.mask(lambda p: [p.ellipse(rng.uniform(x0, x1), rng.uniform(y0, y1), r, r) for r in [rng.choice([0.5, 0.6, 0.8, 1.1]) for _ in range(int((x1 - x0) * (y1 - y0) / 60))]])
    c.put(stars * m, STAR)


# ---- The café ----------------------------------------------------------------------


def cafe_steam(pen, t: float) -> None:
    """The steam of the espresso machine, in the units of the counter."""
    TL.smoke(pen, t, (220 * 0.62, 112 - COUNTER_H - 45), (7, -27), (1.7, 4.2), count=6, look=TL.STEAM, ink=.9, seed=7, wobble=.2)


def cafe_counter(c: Canvas, k: Kit, w: float, h: float) -> None:
    """The counter: a marble top over a front of blue tiles, the brass
    espresso machine and a row of cups on it. Its top is at `TOP`."""
    top = h - COUNTER_H
    # The front: tiles in a wooden frame.
    wood_box(c, 0, top + 4, w, h, WOOD, "counter")
    face = c.mask(box(6, top + 10, w - 6, h - 6))
    c.put(face, TILE)
    tiles = c.mask(lambda p: [p.rect(x, y, x + 9, y + 9) for x in np.arange(7, w - 7, 10) for y in np.arange(top + 11, h - 7, 10)])
    c.put(tiles * face, mix(TILE, (255, 255, 255), 0.12))
    c.put(c.mask(lambda p: [p.rect(x, y, x + 9, y + 9) for i, x in enumerate(np.arange(7, w - 7, 10)) for j, y in enumerate(np.arange(top + 11, h - 7, 10)) if (i * 3 + j * 5) % 7 == 0]) * face, (214, 170, 84))
    # The marble top.
    c.put(c.mask(box(-2, top, w + 2, top + 5)), MARBLE)
    c.put(c.mask(box(-2, top + 4, w + 2, top + 5)), (180, 174, 164))
    # The espresso machine: a brass drum with a dome and an eagle-less top.
    mx = w * 0.62
    body = c.mask(lambda p: p.rect(mx - 16, top - 34, mx + 16, top))
    c.paint(body, c.ramp([(top - 34, BRASS_LIGHT), (top, BRASS)]))
    c.tone(body * c.mask(box(mx + 6, top - 34, mx + 16, top)), -0.25)
    c.put(c.mask(lambda p: p.ellipse(mx, top - 34, 16, 6)), BRASS_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(mx, top - 40, 6, 6)), BRASS)
    c.put(c.mask(lambda p: p.rect(mx - 22, top - 18, mx - 14, top - 14)), IRON)
    c.put(c.mask(lambda p: p.rect(mx + 14, top - 18, mx + 22, top - 14)), IRON)
    # Cups, stacked and set out.
    for i, cx in enumerate(np.arange(16, w * 0.45, 14)):
        cup = c.mask(lambda p: p.poly([(cx - 4, top - 7), (cx + 4, top - 7), (cx + 3, top), (cx - 3, top)]))
        c.put(cup, (246, 244, 236))
        c.put(c.mask(lambda p: p.rect(cx - 6, top - 1, cx + 6, top)), (230, 226, 216))
        if i % 2:
            c.put(c.mask(lambda p: p.ellipse(cx, top - 7, 3.6, 1.0)), (90, 56, 36))


def cafe_menu(c: Canvas, k: Kit, w: float, h: float) -> None:
    """The chalkboard menu on the wall, in a wooden frame."""
    wood_box(c, 0, 0, w, h, WOOD_DARK, "menu frame")
    board = c.mask(box(4, 4, w - 4, h - 4))
    c.put(board, SLATE)
    c.tone(board * (c.noise("slate", 6, 4, 2) - 0.5), 0.25)
    letters(c, "MENU", w / 2, 9, 9, CHALK, 1.1, centre=True)
    rows = [("π PIE", "3.14"), ("E-SPRESSO", "2.72"), ("√ROOT BEER", "1.41"), ("GOLDEN TEA", "1.62")]
    for i, (name, price) in enumerate(rows):
        y = 26 + i * 13
        letters(c, name, 9, y, 6.5, CHALK_DIM, 1.0)
        letters(c, price, w - 9 - (6.5 / 6 * 5.4 * len(price) - 6.5 / 6 * 1.4), y, 6.5, CHALK, 1.0)
    letters(c, "REFILLS: ℵ0", w / 2, h - 16, 6.0, (232, 210, 150), 1.0, centre=True)


def cafe_table(c: Canvas, k: Kit, w: float, h: float) -> None:
    """A round marble table: a brass-bound top on a cast-iron pedestal with
    three scrolled feet; a cup of coffee and a sugar bowl on it."""
    cx, top = w / 2, h - 31
    ink = (28, 26, 32)
    for d in (-1, 1):
        rod(c, curve([(cx, h - 11), (cx + d * 5, h - 6.4), (cx + d * 10.6, h - 1.4), (cx + d * 13, h - 1.6), (cx + d * 13, h - 3.6)], closed=False), 2.0, IRON, ink=ink, ink_width=0.4)
    rod(c, [(cx, h - 11), (cx, h - 1.4)], 2.0, IRON, ink=ink, ink_width=0.4)
    stem = smooth(c, [(cx - 1.4, top + 3), (cx + 1.4, top + 3), (cx + 1.2, top + 8), (cx + 2.6, top + 11), (cx + 1.2, top + 14), (cx + 1.6, h - 10),
                      (cx - 1.6, h - 10), (cx - 1.2, top + 14), (cx - 2.6, top + 11), (cx - 1.2, top + 8)])
    solid(c, stem, mix(IRON, (120, 130, 150), 0.2), ink=ink, ink_width=0.5, light=0.3, shade=0.3, lip=0, foot=0)
    slab = c.mask(lambda p: (p.ellipse(cx, top, 18, 2.4), p.rect(cx - 18, top, cx + 18, top + 1.6), p.ellipse(cx, top + 1.6, 18, 2.4)))
    contour(c, slab, ink, 0.5)
    c.put(slab, BRASS)
    c.put(c.mask(lambda p: p.line([(cx - 17, top + 2.6), (cx - 6, top + 3.6)], 0.6)), BRASS_LIGHT)
    face = c.mask(lambda p: p.ellipse(cx, top - 0.2, 17.4, 2.1))
    c.put(face, MARBLE)
    c.tone(face * (c.noise("marble", 18, 40, 3) - 0.5), 0.3)
    # The cup on its saucer, and the sugar.
    c.put(c.mask(lambda p: p.ellipse(cx - 5, top - 0.6, 5, 1.1)), (176, 172, 168))
    c.put(c.mask(lambda p: p.ellipse(cx - 5, top - 1.0, 4.8, 0.9)), (250, 248, 242))
    c.put(c.mask(lambda p: p.ring(cx - 1.6, top - 4, 1.5, 0.6)), (206, 202, 198))
    cup = smooth(c, [(cx - 8.4, top - 6.4), (cx - 8.4, top - 6.4), (cx - 1.8, top - 6.4), (cx - 1.8, top - 6.4), (cx - 2.8, top - 2.6), (cx - 4, top - 1.2), (cx - 6.2, top - 1.2), (cx - 7.4, top - 2.6)])
    solid(c, cup, (246, 244, 238), ink=ink, ink_width=0.35, light=0.2, shade=0.2, lip=0, foot=0)
    c.put(c.mask(lambda p: p.ellipse(cx - 5.1, top - 6.4, 2.8, 0.6)), (92, 56, 34))
    c.put(c.mask(box(cx - 7.8, top - 4.6, cx - 2.4, top - 4.0)), TILE)
    pot = smooth(c, [(cx + 4, top - 1), (cx + 3.4, top - 4), (cx + 5, top - 6), (cx + 9, top - 6), (cx + 10.6, top - 4), (cx + 10, top - 1)])
    solid(c, pot, TILE, ink=ink, ink_width=0.35, light=0.35, shade=0.3, lip=0, foot=0)
    c.put(c.mask(lambda p: p.ellipse(cx + 7, top - 7, 1.0, 0.9)), BRASS)


def cafe_chair(c: Canvas, k: Kit, w: float, h: float) -> None:
    """A bentwood cafe chair, its back to the west: one steamed beech rod
    makes the back leg and the hoop, a second loop inside it, a cane seat."""
    ink, wood = (44, 26, 20), (134, 82, 50)
    seat = h - 25
    far = scale(wood, 0.7)
    rod(c, curve([(w - 9, seat + 2), (w - 9.4, h - 12), (w - 7.8, h - 0.8)], closed=False), 1.8, far, ink=ink, ink_width=0.4)
    rod(c, curve([(10, seat + 2), (10.4, h - 12), (9, h - 0.8)], closed=False), 1.8, far, ink=ink, ink_width=0.4)
    rod(c, curve([(6, h - 12), (w / 2, h - 10.6), (w - 5, h - 12)], closed=False), 1.3, far, ink=ink, ink_width=0.35)
    outer = curve([(3.0, h - 0.8), (5.4, h - 14), (6, seat), (4.6, seat - 16), (5.2, seat - 26.6), (9, seat - 30), (12.6, seat - 26), (12.8, seat - 14), (11.4, seat)], closed=False)
    inner = curve([(7.2, seat), (6.8, seat - 14), (7.6, seat - 22.6), (9.2, seat - 24.6), (10.6, seat - 22.4), (10.6, seat - 13), (9.6, seat)], closed=False)
    rod(c, inner, 1.2, wood, ink=ink, ink_width=0.35)
    rod(c, outer, 2.1, wood, ink=ink, ink_width=0.45)
    rod(c, curve([(w - 5, seat + 1), (w - 4.6, h - 12), (w - 2.6, h - 0.8)], closed=False), 2.1, wood, ink=ink, ink_width=0.45)
    ring = smooth(c, [(4, seat), (6, seat - 2.2), (w / 2 + 2, seat - 2.8), (w - 4, seat - 1.8), (w - 2, seat + 0.4), (w - 5, seat + 2.4), (w / 2 + 2, seat + 3), (6, seat + 2.4)])
    solid(c, ring, wood, ink=ink, ink_width=0.5, light=0.4, shade=0.3, lip=0.6, foot=0)
    cane = c.mask(lambda p: p.ellipse(w / 2 + 1, seat - 0.6, w / 2 - 6, 1.3))
    c.put(cane, (222, 190, 132))
    c.put(cane * (np.abs(np.sin(c.x * 2.4)) < 0.35), (150, 110, 66), 0.8)


def cafe_shelf(c: Canvas, k: Kit, w: float, h: float) -> None:
    """A shelf on two brackets: jars of beans with numbers on them, a plant."""
    shelf_y = h - 8
    wood_box(c, 0, shelf_y, w, shelf_y + 5, WOOD, "shelf")
    for x in (10, w - 14):
        c.put(c.mask(lambda p: p.poly([(x, shelf_y + 5), (x + 4, shelf_y + 5), (x + 4, h)])), WOOD_DARK)
    for i, x in enumerate(np.arange(14, w - 30, 22)):
        jar = c.mask(box(x, shelf_y - 20, x + 15, shelf_y))
        c.put(jar, (230, 236, 232), 0.85)
        beans = c.mask(box(x + 1, shelf_y - 13 + (i % 3) * 2, x + 14, shelf_y - 1))
        c.put(beans, (96, 60, 40))
        c.put(c.mask(box(x - 1, shelf_y - 23, x + 16, shelf_y - 20)), (176, 108, 78))
        c.put(c.mask(box(x + 3, shelf_y - 11, x + 12, shelf_y - 5)), PAPER)
        letters(c, str((2, 3, 5, 7, 11, 13)[i % 6]), x + 7.5, shelf_y - 10.4, 4.4, INK, 1.0, centre=True)
    pot = w - 22
    c.put(c.mask(lambda p: p.poly([(pot - 7, shelf_y - 12), (pot + 7, shelf_y - 12), (pot + 5, shelf_y), (pot - 5, shelf_y)])), TERRACOTTA)
    c.put(c.mask(lambda p: [p.ellipse(pot + dx, shelf_y - 18 + dy, 5, 3) for dx, dy in ((-5, 0), (4, -2), (0, -7), (-3, -12), (5, -10))]), (80, 140, 90))


def cafe_window(c: Canvas, k: Kit, w: float, h: float) -> None:
    """A window onto the terrace, with a box of flowers under it."""
    window_view(c, 10, 8, w - 10, h - 14)
    box_m = c.mask(box(6, h - 12, w - 6, h - 4))
    c.put(box_m, TERRACOTTA)
    c.put(c.mask(lambda p: [p.ellipse(x, h - 14, 3, 3) for x in np.arange(10, w - 8, 6)]), (90, 140, 90))
    c.put(c.mask(lambda p: [p.ellipse(x, h - 16, 1.8, 1.8) for x in np.arange(12, w - 8, 9)]), (240, 200, 80))


def cafe_wall(c: Canvas, _k: Kit, w: float = 960, h: float = 392) -> None:
    """The back wall of the café: plaster, posts, and a low band of tiles that
    keeps its triangles. It is open where `math_cafe_window` hangs."""
    ink, rail = (62, 42, 38), 292
    wall = c.mask(box(0, 0, w, h))
    c.paint(wall, c.ramp([(20, (226, 204, 168)), (120, (246, 230, 200)), (rail, (238, 218, 184))]))
    trowel = c.rand("cafe", "trowel")
    for i in range(46):
        x, y, long = trowel.uniform(0, w - 60), trowel.uniform(60, rail - 20), trowel.uniform(28, 74)
        c.tone(c.mask(lambda p: p.poly([(x, y), (x + long * .5, y - 5), (x + long, y - 2), (x + long * .8, y + 6), (x + long * .2, y + 7)])), .03 if i % 2 else -.03)
    # The tiles: rows of triangles in three glazes.
    c.put(c.mask(box(0, rail, w, h)), (232, 224, 206))
    side, high = 24, 21
    for colour, turn in (((62, 134, 138), 0), ((206, 112, 76), 1), ((238, 184, 84), 2)):
        c.put(c.mask(lambda p: [p.poly([(x + 1, y + high - 1), (x + side - 1, y + high - 1), (x + side / 2, y + 2)])
                                for r, y in enumerate(range(rail + 12, int(h), high))
                                for n, x in enumerate(np.arange(-(r % 2) * side / 2, w, side)) if (n + r) % 3 == turn]), colour, .72)
    for y0, y1, colour in ((rail - 4, rail + 10, ink), (rail - 2, rail + 8, TERRACOTTA), (rail - 2, rail, (226, 146, 106))):
        c.put(c.mask(box(0, y0, w, y1)), colour)
    # The posts and the beam.
    for x in (0, 280, 476, 620, 790, 960):
        for grow, colour in ((9, ink), (7, WOOD), (0, WOOD_DARK)):
            c.put(c.mask(box(x - grow, 24, x + (grow or 7), h) if grow else box(x + 3, 24, x + 7, h)), colour)
        c.put(c.mask(box(x - 6, 24, x - 4, h)), WOOD_LIGHT)
        if 0 < x < w:
            for s in (-1, 1):
                for grow, colour in ((2, ink), (0, WOOD)):
                    c.put(c.mask(lambda p: p.poly([(x + s * 6, 92 + grow), (x + s * 6, 78 - grow), (x + s * 34, 46 - grow), (x + s * (46 + grow), 46)])), colour)
    for y0, y1, colour in ((20, 50, ink), (20, 48, WOOD), (45, 48, WOOD_DARK), (32, 34, WOOD_LIGHT)):
        c.put(c.mask(box(0, y0, w, y1)), colour)
    for x in CAFE_WINDOWS:
        c.cut(c.mask(lambda p: p.arch(x - 2, 94, x + 78, 226)))


#: Where the openings of the two windows are along `cafe_wall`.
CAFE_WINDOWS = (146, 506)


def cafe_lamp(c: Canvas, k: Kit, w: float, h: float) -> None:
    """One pendant lamp on its chain: a brass gallery over a green glass
    shade, white inside, and the bulb. The room hangs as many as it wants."""
    cx, y = w / 2, h - 21
    ink = (28, 26, 32)
    solid(c, c.mask(lambda p: p.poly([(cx - 5, 0), (cx + 5, 0), (cx + 2, 3), (cx - 2, 3)])), BRASS, ink=ink, ink_width=0.4, light=0.3, shade=0.3, lip=0, foot=0)
    links = np.arange(4.4, y - 3, 3.0)
    c.put(c.mask(lambda p: [p.ellipse(cx, v, 1.3 if i % 2 else 0.6, 2.1) for i, v in enumerate(links)]), ink)
    c.put(c.mask(lambda p: [p.ellipse(cx, v, 0.9 if i % 2 else 0.35, 1.7) for i, v in enumerate(links)]), BRASS)
    c.put(c.mask(lambda p: [p.ellipse(cx, v, 0.35, 1.0) for i, v in enumerate(links) if i % 2]), ink)
    c.light(c.mask(lambda p: p.ellipse(cx, h - 7, 15, 5), blur=3.0), LAMP, 0.5)
    cap = smooth(c, [(cx - 2, y - 3), (cx + 2, y - 3), (cx + 4, y + 1.4), (cx + 4.4, y + 4), (cx - 4.4, y + 4), (cx - 4, y + 1.4)])
    solid(c, cap, BRASS, ink=ink, ink_width=0.5, light=0.45, shade=0.35, lip=0, foot=0)
    bulb = c.mask(lambda p: p.ellipse(cx, h - 8.4, 4.4, 4.4))
    c.put(bulb, (255, 244, 206))
    lining = c.mask(lambda p: p.ellipse(cx, h - 8, 14.6, 2.6))
    contour(c, lining, ink, 0.5)
    c.put(lining, (252, 238, 200))
    c.put(c.mask(lambda p: p.ellipse(cx, h - 7.2, 4.4, 3.4)), (255, 252, 236))
    glass = (38, 104, 84)
    shade = c.mask(lambda p: p.poly(curve([(cx - 4.4, y + 3.4), (cx - 4.4, y + 3.4), (cx + 4.4, y + 3.4), (cx + 4.4, y + 3.4), (cx + 11, y + 7.6), (cx + 14.8, h - 8), (cx + 14.8, h - 8),
                                              (cx + 8, h - 9.4), (cx, h - 9.9), (cx - 8, h - 9.4), (cx - 14.8, h - 8), (cx - 14.8, h - 8), (cx - 11, y + 7.6)])))
    solid(c, shade, glass, ink=ink, ink_width=0.5, light=0.42, shade=0.05, lip=0.7, foot=0)
    gloss(c, smooth(c, [(cx - 9.6, y + 9), (cx - 6, y + 5.6), (cx - 5, y + 7), (cx - 8, y + 10.4)]), (236, 255, 240), 0.8, 0.5)


def office_map(c: Canvas, k: Kit, w: float, h: float) -> None:
    """The great map of the town: the street, the terraces in section, the
    aqueduct over them, the passage under the first terrace. The street runs
    off the right edge with an arrow, and an arrow brings it back on the
    left: a surveyor's question mark beside each."""
    wood_box(c, 0, 0, w, h, WOOD_DARK, "map frame")
    sheet = c.mask(box(5, 5, w - 5, h - 5))
    c.put(sheet, PAPER)
    c.tone(sheet * (c.noise("map paper", 5, 4, 3) - 0.5), 0.18)
    # Its edges are browned.
    edge = np.clip(1 - np.minimum(np.minimum(c.x - 5, w - 5 - c.x), np.minimum(c.y - 5, h - 5 - c.y)) / 14, 0, 1)
    c.tone(sheet * edge, -0.25)
    # The grid of the survey.
    grid = c.mask(lambda p: [p.line([(x, 8), (x, h - 8)], 0.35) for x in np.arange(12, w - 8, 16)] + [p.line([(8, y), (w - 8, y)], 0.35) for y in np.arange(14, h - 8, 16)])
    c.put(grid * sheet, (176, 160, 130))
    # The town in section: the street, then the terraces stepping up.
    base = h - 20
    x_street, x_t1, x_t2, x_top = 14, w * 0.48, w * 0.66, w * 0.80
    ground = [(14, base), (x_t1, base), (x_t1, base - 22), (x_t2, base - 22), (x_t2, base - 42), (x_top, base - 42), (x_top, base - 62), (w - 14, base - 62)]
    c.put(c.mask(lambda p: p.line(ground, 1.6)), INK)
    # The aqueduct across the top, its arches.
    deck = base - 66
    c.put(c.mask(lambda p: [p.line([(14, deck), (x_top, deck)], 1.2)] + [p.line([(x, deck), (x, base - (0 if x < x_t1 else 22 if x < x_t2 else 42))], 0.8) for x in np.arange(30, x_top, 24)]), INK)
    # The houses as small blocks.
    rng = c.rand("map houses")
    blocks = c.mask(lambda p: [p.rect(x, gy - rng.uniform(6, 12), x + rng.uniform(6, 10), gy) for x, gy in [(x, base) for x in np.arange(24, x_t1 - 12, 18)] + [(x, base - 22) for x in np.arange(x_t1 + 6, x_t2 - 8, 16)] + [(x, base - 42) for x in np.arange(x_t2 + 6, x_top - 8, 16)]])
    c.put(blocks, (176, 108, 78), 0.85)
    # The passage under the first terrace, dashed.
    c.put(c.mask(lambda p: [p.line([(x, base - 6), (x + 6, base - 6)], 0.9) for x in np.arange(x_t1 + 2, w - 18, 10)]), INK)
    # The street goes off the right edge... and comes back on the left.
    c.put(c.mask(lambda p: [p.line([(w - 30, base - 6), (w - 10, base - 6)], 1.4), p.poly([(w - 10, base - 10), (w - 4, base - 6), (w - 10, base - 2)])]), (176, 52, 52))
    c.put(c.mask(lambda p: [p.line([(4, base - 6), (24, base - 6)], 1.4), p.poly([(24, base - 10), (30, base - 6), (24, base - 2)])]), (176, 52, 52))
    letters(c, "?", w - 20, base - 24, 9, (176, 52, 52), 1.2, centre=True)
    letters(c, "?", 16, base - 24, 9, (176, 52, 52), 1.2, centre=True)
    letters(c, "EUCLID STREET AND TERRACES", w / 2, 12, 8, INK, 1.0, centre=True)
    letters(c, "SURVEYED BY G. CANTER", w / 2, 24, 5, mix(INK, PAPER, 0.3), 1.0, centre=True)
    # The compass rose of a mapmaker: four points, no circle.
    cx, cy = w - 26, 44
    c.put(c.mask(lambda p: [p.poly([(cx, cy - 12), (cx + 3, cy), (cx, cy + 12), (cx - 3, cy)]), p.poly([(cx - 12, cy), (cx, cy - 3), (cx + 12, cy), (cx, cy + 3)])]), INK)
    letters(c, "N", cx, cy - 22, 6, INK, 1.0, centre=True)


def office_drafting(c: Canvas, k: Kit, w: float, h: float) -> None:
    """A drafting table: a tilted board on a trestle, a sheet pinned on it, a
    T-square and a pair of compasses; a stool."""
    board_top, board_low = h - 64, h - 44
    # The trestle.
    c.put(c.mask(lambda p: [p.line([(14, h), (w * 0.45, board_low)], 2.2), p.line([(w - 14, h), (w * 0.55, board_low)], 2.2), p.line([(22, h - 14), (w - 22, h - 14)], 1.8)]), WOOD_DARK)
    # The board, tilted toward the room.
    board = c.mask(lambda p: p.poly([(6, board_low), (w - 6, board_top), (w - 4, board_top + 5), (8, board_low + 5)]))
    c.put(board, WOOD_LIGHT)
    sheet = c.mask(lambda p: p.poly([(14, board_low - 2), (w - 16, board_top + 1), (w - 15, board_top + 4), (15, board_low + 1)]))
    c.put(sheet, PAPER)
    # A line ruled on it.
    c.put(c.mask(lambda p: p.line([(26, board_low - 3.5), (w * 0.6, board_low - 3.5 - (board_low - board_top) * 0.56)], 0.5)), INK)
    # The T-square along its edge, and the compasses standing open.
    c.put(c.mask(lambda p: p.line([(10, board_low + 2), (w * 0.7, board_low + 2 - (board_low - board_top) * 0.68)], 1.6)), (220, 190, 120))
    cx = w * 0.55
    c.put(c.mask(lambda p: p.line([(cx - 5, board_top + 8), (cx, board_top - 8), (cx + 6, board_top + 6)], 1.0)), (190, 196, 206))
    # The stool.
    sx = w * 0.22
    c.put(c.mask(lambda p: [p.line([(sx - 8, h), (sx - 4, h - 20)], 1.6), p.line([(sx + 8, h), (sx + 4, h - 20)], 1.6)]), WOOD_DARK)
    c.put(c.mask(box(sx - 9, h - 23, sx + 9, h - 19)), WOOD)


def office_cabinet(c: Canvas, k: Kit, w: float, h: float) -> None:
    """A cabinet of flat map drawers, each with a brass pull and a label:
    aleph-null, aleph-one, and so on up to drawers that say only "...". The
    top drawer is open, and a smaller cabinet is in it."""
    wood_box(c, 0, 0, w, h, WOOD, "cabinet")
    rows = 7
    dh = (h - 10) / rows
    labels = ["ℵ0", "ℵ1", "ℵ2", "ℵ3", "ℵ4", "...", "..."]
    for i in range(rows):
        y = 5 + i * dh
        d = c.mask(box(5, y + 1, w - 5, y + dh - 1))
        c.put(d, mix(WOOD, WOOD_LIGHT, 0.25))
        c.put(c.mask(box(5, y + dh - 2, w - 5, y + dh - 1)), WOOD_DARK)
        c.put(c.mask(box(w / 2 - 7, y + dh / 2 - 1, w / 2 + 7, y + dh / 2 + 1.5)), BRASS)
        c.put(c.mask(box(10, y + dh / 2 - 4, 26, y + dh / 2 + 4)), PAPER)
        letters(c, labels[i], 18, y + dh / 2 - 2.4, 4.8, INK, 1.0, centre=True)
    # The open top drawer sticks out, and a little cabinet stands in it.
    c.put(c.mask(box(w - 4, 4, w + 10, 5 + dh)), WOOD_LIGHT)
    c.put(c.mask(box(w - 2, -10, w + 8, 6)), WOOD)
    for j in range(3):
        c.put(c.mask(box(w - 1, -9 + j * 5, w + 7, -6 + j * 5)), mix(WOOD, WOOD_LIGHT, 0.4))


def office_theodolite(c: Canvas, k: Kit, w: float, h: float) -> None:
    """A surveyor's theodolite on a tripod: a brass telescope on a turntable."""
    cx = w / 2
    head = h - 70
    c.put(c.mask(lambda p: [p.line([(cx, head + 8), (cx - 18, h)], 1.8), p.line([(cx, head + 8), (cx + 18, h)], 1.8), p.line([(cx, head + 8), (cx + 4, h)], 1.8)]), WOOD)
    c.put(c.mask(box(cx - 9, head + 4, cx + 9, head + 9)), BRASS)
    c.put(c.mask(lambda p: [p.line([(cx - 6, head + 4), (cx - 5, head - 6)], 1.4), p.line([(cx + 6, head + 4), (cx + 5, head - 6)], 1.4)]), BRASS)
    scope = c.mask(lambda p: p.line([(cx - 14, head - 4), (cx + 14, head - 10)], 4.0))
    c.put(scope, BRASS)
    c.put(scope * c.mask(box(0, 0, w, head - 8)), BRASS_LIGHT, 0.4)
    c.put(c.mask(lambda p: p.ellipse(cx + 14, head - 10, 1.4, 2.6)), (120, 170, 214))


def office_map_shelves(c: Canvas, k: Kit, w: float, h: float) -> None:
    """The shelves of rolled maps over the surveyors' gallery: the gallery,
    its posts and rail are the room's cells, its ladder a Climbable. The
    gallery's floor is at `GALLERY_FLOOR` from the frame's top."""
    floor = GALLERY_FLOOR
    # Shelves of rolled maps behind the rail.
    for i, y in enumerate((floor - 70, floor - 44)):
        wood_box(c, 40, y, w - 10, y + 4, WOOD, f"map shelf {i}")
        rng = c.rand("rolls", i)
        for x in np.arange(46, w - 20, 9):
            r = rng.uniform(3, 4.2)
            c.put(c.mask(lambda p: p.rect(x, y - 2 * r, x + 7, y)), mix(PAPER, PAPER_DARK, rng.uniform(0, 1)))
            c.put(c.mask(lambda p: p.ellipse(x + 3.5, y - r, 3.2, r * 0.9)), PAPER_DARK)


# ---- The Observatory ---------------------------------------------------------------


def obs_dome(c: Canvas, k: Kit, w: float, bottom: float) -> None:
    """The inside of the dome over the drum: its ribs, the panels between
    them, and its slit open on the night from the crown down to the drum."""
    cx = w / 2
    h = 260
    # The top of the drum's wall in the corners beside the dome, in shadow.
    c.put(c.mask(box(0, 0, w, h)), (150, 130, 108))
    c.tone(c.mask(box(0, 0, w, h)) * np.clip(1 - c.y / h, 0, 1), -0.35)
    shell = c.mask(lambda p: p.ellipse(cx, h, w / 2, h)) * c.mask(box(0, 0, w, h))
    c.paint(shell, c.ramp([(0, (120, 128, 140)), (h, (196, 200, 206))]))
    c.tone(shell * (c.noise("dome panels", 8, 4, 2) - 0.5), 0.08)
    # The ribs follow the meridians of the dome.
    for angle in (-70, -45, -22, 22, 45, 70):
        radius = math.sin(math.radians(angle)) * cx
        arc = [(cx + radius * math.cos(t), h * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, 32)]
        for width, colour in ((5, (78, 90, 112)), (1, (208, 212, 220))):
            c.put(c.mask(lambda p: p.line(arc, width)) * shell, colour)
    c.put(c.mask(box(0, h - 7, w, h)), (226, 220, 206))
    c.put(c.mask(box(0, h - 2, w, h)), (150, 140, 124))

    # The axis of the telescope crosses the drum at x = 594. The
    # shutters open below the drum so the observer can see the stars.
    left = [(cx - 22, 0), (436, 100), (438, h), (382, bottom - 30), (398, bottom - 8)]
    right = [(cx + 22, 0), (578, 52), (692, 121), (706, h), (647, bottom - 30), (620, bottom - 8)]
    opening = left + right[::-1]
    visible = np.maximum(shell, c.mask(box(0, h - 1, w, bottom)))
    sky = c.mask(lambda p: p.poly(opening)) * visible
    night_view(c, sky, 370, 0, 710, bottom)
    for x, y, radius in ((538, 146, 6), (597, 194, 4), (516, 335, 5), (565, 361, 3), (612, 307, 4)):
        c.put(c.mask(lambda p: [p.line([(x - radius, y), (x + radius, y)], 1),
                                p.line([(x, y - radius), (x, y + radius)], 1)]), STAR)

    for width, colour in ((15, (55, 60, 76)), (10, BRASS), (5, (114, 78, 43)), (2, BRASS_LIGHT)):
        c.put(c.mask(lambda p: p.line(opening, width)) * visible, colour)


#: The dark contour of the observatory's instruments.
CONTOUR = (30, 26, 34)


def inked(c: Canvas, m, colour, width: float = 1.0, light: float = .25, shade: float = .35) -> None:
    solid(c, m, colour, ink=CONTOUR, ink_width=width, light=light, shade=shade, lip=0, foot=0)


def obs_telescope(c: Canvas, k: Kit, w: float, h: float) -> None:
    """The great brass refractor on its iron pier, pointing up through the
    slit: its fork and gear, a finder, the focus wheel, a counterweight."""
    x, head = w * 0.42, h - 120
    # The pier: a cast column on a bolted foot, with fluting.
    pier = c.mask(lambda p: p.poly([(x - 17, h - 9), (x + 17, h - 9), (x + 9, head + 14), (x - 9, head + 14)]))
    inked(c, pier, (78, 90, 108))
    c.put(pier * c.mask(lambda p: [p.line([(x + d * 1.7, h - 12), (x + d, head + 24)], 1.4) for d in (-5, 0, 5)]), (46, 54, 68))
    c.put(pier * c.mask(lambda p: p.line([(x - 13, h - 12), (x - 7, head + 22)], 1.8)), (142, 156, 172))
    inked(c, c.mask(box(x - 25, h - 9, x + 25, h - .8)), (62, 72, 88))
    inked(c, c.mask(box(x - 13, head + 12, x + 13, head + 20)), (92, 104, 122))
    c.put(c.mask(lambda p: [p.ellipse(x + d, h - 5, 1.6) for d in (-20, -10, 0, 10, 20)]), BRASS_LIGHT)
    # Along the tube (`t`, 0 at the eyepiece), and across it (`d`, + is up).
    ax, ay, bx, by = x - 48, head + 52, x + 74, head - 78
    size = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / size, (by - ay) / size

    def at(t, d):
        return ax + ux * t + uy * d, ay + uy * t - ux * d

    def band(t0, t1, r0, r1=None):
        r1 = r0 if r1 is None else r1
        return c.mask(lambda p: p.poly([at(t0, r0), at(t1, r1), at(t1, -r1), at(t0, -r0)]))

    # The counterweight on its shaft, under the fork.
    rod(c, [(x, head + 4), (x + 29, head + 29)], 3.4, (120, 130, 146), ink=CONTOUR, ink_width=.9)
    inked(c, c.mask(lambda p: p.poly([(x + 20, head + 34), (x + 32, head + 20), (x + 42, head + 29), (x + 30, head + 43)])), (70, 80, 98))
    # The tube: the drawtube, the barrel in three lengths with its rings, the dew cap.
    inked(c, band(-15, 6, 3.4), (96, 106, 122))
    inked(c, band(-22, -14, 5), (52, 58, 72))
    barrel = band(2, 152, 7.4, 10)
    inked(c, barrel, BRASS, shade=.2)
    c.put(barrel * c.mask(lambda p: p.line([at(4, 3.4), at(150, 5)], 3)), BRASS_LIGHT)
    c.put(barrel * c.mask(lambda p: p.line([at(4, -5.6), at(150, -8)], 3)), (150, 104, 46))
    inked(c, band(150, size + 4, 12.4), BRASS)
    c.put(band(151, size + 3, 12) * c.mask(lambda p: p.line([at(150, 6), at(size + 4, 6)], 3)), BRASS_LIGHT)
    for t, r in ((3, 9), (40, 9.6), (78, 10.4), (116, 11.2), (150, 13.6)):
        inked(c, band(t - 2.6, t + 2.6, r), (176, 124, 56))
    glass = c.mask(lambda p: p.poly([at(size + 4, 11), at(size + 8, 8), at(size + 9.4, 0), at(size + 8, -8), at(size + 4, -11)]))
    inked(c, glass, (126, 180, 220))
    # The finder on two feet, and the focus wheel.
    for t in (20, 48):
        rod(c, [at(t, 8), at(t, 16)], 2.2, (120, 130, 146), ink=CONTOUR, ink_width=.8)
    inked(c, c.mask(lambda p: p.poly([at(8, 14.4), at(60, 14), at(60, 20), at(8, 19.6)])), (190, 140, 62))
    inked(c, c.mask(lambda p: p.ellipse(*at(13, -11), 5.4)), (176, 124, 56))
    c.put(c.mask(lambda p: p.ellipse(*at(13, -11), 1.8)), CONTOUR)
    # The fork and its gear.
    inked(c, c.mask(lambda p: p.ellipse(x, head + 1, 15)), (92, 104, 122))
    c.put(c.mask(lambda p: [p.line([(x + 11 * math.cos(v), head + 1 + 11 * math.sin(v)), (x + 14 * math.cos(v), head + 1 + 14 * math.sin(v))], 1.4)
                            for v in np.arange(0, math.tau, math.tau / 20)]), CONTOUR)
    inked(c, c.mask(lambda p: p.ellipse(x, head + 1, 7.4)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(x, head + 1, 2.2)), CONTOUR)


def obs_platform(c: Canvas, k: Kit, w: float, h: float) -> None:
    """The observing platform on iron legs, with a rail; a stair of open
    treads up to it from the floor at its left. Its floor is `PLATFORM_FLOOR`
    from the frame's top."""
    floor, iron = PLATFORM_FLOOR, (74, 86, 104)
    x1 = w * STAIR_RUN
    legs = (x1 + 20, w - 10)
    for x, s in ((legs[0], 1), (legs[1], -1)):
        rod(c, curve([(x, floor + 46), (x + s * 9, floor + 22), (x + s * 34, floor + 11)], closed=False), 3.4, iron, ink=CONTOUR, ink_width=.9)
        inked(c, c.mask(box(x - 4, floor + 9, x + 4, h - 5)), iron)
        c.put(c.mask(box(x - 2.4, floor + 14, x - .8, h - 8)), (136, 150, 168))
        inked(c, c.mask(box(x - 10, h - 6, x + 10, h - .8)), (60, 70, 86))
    inked(c, c.mask(box(x1 + 2, floor + 6, w - 2, floor + 12)), iron)
    c.put(c.mask(lambda p: [p.ellipse(x, floor + 9, 1.2) for x in np.arange(x1 + 10, w - 4, 16)]), BRASS_LIGHT)
    deck = c.mask(box(x1 - 2, floor + .4, w - 1, floor + 7))
    inked(c, deck, WOOD)
    c.put(deck * c.mask(lambda p: [p.line([(x, floor), (x, floor + 7)], .9) for x in np.arange(x1 + 14, w, 22)]), CONTOUR, .7)
    c.put(c.mask(box(x1 - 1, floor + .8, w - 2, floor + 2.4)), WOOD_LIGHT)
    # The rail: balusters, a brass handrail and a ball on each end post.
    c.put(c.mask(lambda p: [p.line([(x, floor), (x, floor - 21)], 1.8) for x in np.arange(x1 + 14, w - 8, 12)]), iron)
    for x in (x1 + 4, w - 7):
        inked(c, c.mask(box(x - 2, floor - 24, x + 2, floor)), iron)
        inked(c, c.mask(lambda p: p.ellipse(x, floor - 26, 3.2)), BRASS)
    rod(c, [(x1 + 4, floor - 22), (w - 7, floor - 22)], 3, BRASS, ink=CONTOUR, ink_width=.8)
    # The stair: two stringers, thick treads, and a handrail on balusters.
    x0 = 6.0
    steps = int((h - floor) / 12)
    at = [(x0 + (x1 - x0) * i / steps, h - (h - floor) * i / steps) for i in range(steps + 1)]
    rod(c, [(x0 + 6, h - 2), (x1 + 2, floor + 9)], 5, iron, ink=CONTOUR, ink_width=1.0)
    c.put(c.mask(lambda p: [p.line([(x, y), (x, y - 24)], 1.6) for x, y in at[1:-1:2]]), iron)
    for x, y in at[1:]:
        inked(c, c.mask(box(x - 9, y + .4, x + 7, y + 5)), WOOD)
        c.put(c.mask(box(x - 8.4, y + .8, x + 6.4, y + 2)), WOOD_LIGHT)
    inked(c, c.mask(box(x0 + 1, h - 32, x0 + 5, h - .8)), iron)
    rod(c, [(x0 + 3, h - 32), (x1 + 4, floor - 22)], 3, BRASS, ink=CONTOUR, ink_width=.8)
    inked(c, c.mask(lambda p: p.ellipse(x0 + 3, h - 33, 3.2)), BRASS)


def obs_chart(c: Canvas, k: Kit, w: float, h: float) -> None:
    """A star chart on the wall: the stars and the lines of their figures on
    blue paper. The figure at the left edge is cut by the edge, and the same
    figure comes back cut at the right edge."""
    wood_box(c, 0, 0, w, h, WOOD_DARK, "chart frame")
    sheet = c.mask(box(4, 4, w - 4, h - 4))
    c.put(sheet, (36, 52, 92))
    c.tone(sheet * (c.noise("chart", 4, 3, 2) - 0.5), 0.15)
    rng = c.rand("chart stars")
    stars = c.mask(lambda p: [p.ellipse(rng.uniform(6, w - 6), rng.uniform(14, h - 6), r, r) for r in [rng.choice([0.5, 0.7, 0.9]) for _ in range(70)]])
    c.put(stars * sheet, (200, 210, 230))
    # One figure, a kite of five stars, cut by each edge: its right half at
    # the left edge, its left half at the right edge.
    fig = [(0, 0), (12, -10), (22, 0), (12, 14), (0, 0), (-12, 6)]
    for ox, part in ((4 - 8, "right"), (w - 4 + 8 - 22, "left")):
        pts = [(ox + x, h * 0.55 + y) for x, y in fig]
        clip = sheet
        c.put(c.mask(lambda p: p.line(pts, 0.6)) * clip, (150, 170, 220))
        c.put(c.mask(lambda p: [p.ellipse(x, y, 1.6, 1.6) for x, y in pts]) * clip, (250, 246, 226))
    letters(c, "THE SKY OF THE TOWN", w / 2, 8, 5, (220, 210, 170), 1.0, centre=True)


def obs_desk(c: Canvas, k: Kit, w: float, h: float) -> None:
    """The astronomer's desk: an open logbook, a lamp with a green shade, a
    stack of books, a chair pushed back."""
    top = h - 34
    wood_box(c, 0, top, w, top + 6, WOOD, "desk")
    for x in (4, w - 10):
        c.put(c.mask(box(x, top + 6, x + 6, h)), WOOD_DARK)
    wood_box(c, w - 46, top + 6, w - 10, h - 6, WOOD, "desk drawers")
    # The logbook, open.
    c.put(c.mask(lambda p: p.poly([(10, top), (34, top - 3), (58, top), (34, top + 1)])), PAPER)
    c.put(c.mask(lambda p: [p.line([(14 + i * 3, top - 1), (30, top - 2.6 + i * 0.3)], 0.3) for i in range(3)]), INK)
    # The lamp.
    lx = w - 28
    c.put(c.mask(lambda p: p.line([(lx, top), (lx, top - 22)], 1.4)), BRASS)
    c.put(c.mask(lambda p: p.poly([(lx - 12, top - 20), (lx + 12, top - 20), (lx + 7, top - 28), (lx - 7, top - 28)])), (70, 130, 90))
    c.light(c.mask(lambda p: p.ellipse(lx, top - 8, 30, 14), blur=4.0), LAMP, 0.5)
    # Books.
    for i, colour in enumerate(((150, 60, 60), (60, 90, 140), (180, 150, 80))):
        c.put(c.mask(box(lx - 40 + i * 2, top - 6 - i * 5, lx - 18 + i * 2, top - 1 - i * 5)), colour)


#: The heights the rooms place a walk on (world units from the frame's top
#: or its bottom). The numbers are the art's: change them with it.
COUNTER_H = 40
GALLERY_FLOOR = 90
PLATFORM_FLOOR = 60
#: How far across the platform's frame its stair reaches the platform.
STAIR_RUN = 0.55

#: Each piece: (width, height) in world units, and how it is drawn.
PIECES: Dict[str, Tuple[float, float, Callable]] = {
    "math_cafe_counter": (220, 112, cafe_counter),
    "math_cafe_menu": (130, 96, cafe_menu),
    "math_cafe_shelf": (160, 48, cafe_shelf),
    "math_cafe_window": (96, 150, cafe_window),
    "math_office_map": (320, 170, office_map),
    "math_office_drafting": (120, 90, office_drafting),
    "math_office_cabinet": (70, 120, office_cabinet),
    "math_office_theodolite": (60, 90, office_theodolite),
    "math_office_map_shelves": (380, 300, office_map_shelves),
    "math_obs_dome": (800, 416, obs_dome),
    "math_obs_telescope": (240, 300, obs_telescope),
    "math_obs_platform": (420, 260, obs_platform),
    "math_obs_chart": (140, 100, obs_chart),
    "math_obs_desk": (130, 70, obs_desk),
}

#: Room round each piece in the frame, so a stroke on its edge is not cut.
MARGIN = 6


def _small(w: float, h: float, paint: Callable, contacts=()) -> Piece:
    """A small piece, at the density of the hotel's furniture."""
    return Piece((-MARGIN, -MARGIN, w + MARGIN, h + MARGIN), lambda c, k: paint(c, k, w, h), contacts=contacts)


#: The cafe's loose furniture: each stands or hangs alone, so the room lays
#: out as many as it wants.
CAFE_FURNITURE: Dict[str, Piece] = {
    "math_cafe_wall": Piece((0, 24, 960, 392), cafe_wall, px=2),
    "math_cafe_table": _small(44, 40, cafe_table),
    "math_cafe_chair": _small(30, 58, cafe_chair, (("seat", (15, 30)), ("front", (30, 30)),)),
    "math_cafe_lamp": _small(34, 132, cafe_lamp),
}


def _frame_size(name: str) -> Tuple[int, int]:
    w, h, _ = PIECES[name]
    return (int((w + 2 * MARGIN) * PX), int((h + 2 * MARGIN) * PX))


#: What moves on a piece: how it is drawn over the piece, frames, ms of each.
MOVING: Dict[str, Tuple[Callable, int, int]] = {"math_cafe_counter": (cafe_steam, 14, 110)}
#: The body boxes (pixels) of the pieces whose first frame does not measure it.
BODIES = {"math_cafe_counter": (8, 15, 448, 222)}


def _body(name: str):
    if name not in BODIES:
        return None
    x, y, w, h = BODIES[name]
    feet = x + (w - 1) / 2.0, y + h - 1.0
    return lambda fw, fh: {"body_pixel_bbox": {"x": x, "y": y, "w": w, "h": h}, "feet_pixel": {"x": feet[0], "y": feet[1]},
                           "feet_anchor_norm": {"x": round(feet[0] / fw - 0.5, 6), "y": round(0.5 - feet[1] / fh, 6)}}


def _draw(name: str, t: float = 0.0) -> Image.Image:
    w, h, draw = PIECES[name]
    c = Canvas(name, w + 2 * MARGIN, h + 2 * MARGIN, origin=(-MARGIN, -MARGIN), ppu=PX)
    k = Kit(c, PAL, sun=-1)
    k.ground = h
    draw(c, k, w, h)
    if name in MOVING:
        TL.loop(MOVING[name][0])(c, k, t)
    return c.image()


def _renderer(name: str):
    def render_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        return _draw(name, frame_idx / nframes)

    def frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
        del anim, frame_idx, nframes
        fw, fh = _frame_size(name)
        return {"anchors": {"foot": {"x": fw / 2, "y": float(fh - MARGIN * PX)}}, "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

    def render(out_dir: str | Path, **opts) -> List[Path]:
        del opts
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=name,
            rows=[("idle", *(MOVING[name][1:] if name in MOVING else (1, 400)))],
            render_fn=render_frame,
            out_dir=out_dir,
            frame_size=_frame_size(name),
            frame_meta_fn=frame_meta,
            auto_crop=False,
            actor_metadata=_actor(name),
            body_metrics_fn=_body(name),
        )
        return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

    return render


def _actor(name: str) -> dict:
    return {
        "actor": {"character_id": f"prop_{name}", "display_name": name.replace("_", " ").title()},
        "body": {"body_plan": "Prop", "body_kind": "Scenery", "mass_class": "Heavy", "locomotion_hint": "Static", "traits": ["prop", "furniture", "scenery"]},
        "brain": {"default_preset": "stand_still"},
        "actions": {"default_preset": "peaceful"},
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
        "tags": ["prop", "furniture", "scenery"],
    }


TARGETS = {**{name: {"render": _renderer(name), "actor_metadata": _actor(name)} for name in PIECES},
           **targets(CAFE_FURNITURE, PAL)}

__all__ = ["COUNTER_H", "GALLERY_FLOOR", "MARGIN", "PIECES", "PLATFORM_FLOOR", "PX", "TARGETS"]
