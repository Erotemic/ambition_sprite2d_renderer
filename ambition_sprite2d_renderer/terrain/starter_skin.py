"""The ground of the theme `starter`, the one that a new game has, drawn with the cartoon pen.

Warm earth under bright grass, with ink on each edge. The earth is quiet and
the grass has the one light line, so the top of the ground is what a player
sees first. It agrees with the tileset of the first map (`targets/tiles/
starter_tileset.py`), which has the same earth, grass and planks in pixels.

The things on the ground and the door are here too. All sizes are world units.
"""

from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from ..authoring.toon_pen import Toon, blend, box, oval, path, poly

PX = 2
INK, COOL, WARM = (38, 30, 48), (72, 48, 92), (255, 250, 222)
EARTH = (158, 106, 72)
EARTH_DARK = (133, 86, 60)
EARTH_LIGHT = (178, 126, 86)
STONE = (188, 178, 170)
GRASS = (110, 190, 82)
GRASS_DARK = (70, 146, 70)
GRASS_LIGHT = (176, 226, 112)
WOOD = (214, 160, 96)
WOOD_DARK = (170, 116, 70)
BLOOM, BLOOM_EYE = (255, 246, 236), (255, 204, 84)
BRASS = (255, 207, 90)

#: Where the grass ends below the walk, tuft by tuft, over 64 units: (width, how low).
FRINGE = ((9, 5.5), (7, 3.6), (10, 6.4), (8, 4.2), (6, 3.0), (9, 5.8), (8, 3.8), (7, 5.0))
#: How far the walk of a cap is below the top of the picture (`skins.CAP_SURFACE`).
WALK = 4.0


def _pen() -> Toon:
    return Toon(INK, COOL, WARM)


def _out(pen: Toon, w: int, h: int) -> Image.Image:
    return pen.image(0, 0, w, h, (w * PX, h * PX))


def fill() -> Image.Image:
    """64 by 64, repeats each way: earth with flat clods and a few stones."""
    pen = _pen()
    pen.fill(box(-1, -1, 65, 65), EARTH)
    wrapped = lambda x, y, r: [(x + a, y + b) for a in (-64, 0, 64) for b in (-64, 0, 64) if -r < x + a < 64 + r and -r < y + b < 64 + r]
    for x, y, rx, ry, tone in ((12, 12, 11, 4.6, EARTH_DARK), (45, 24, 13, 5, EARTH_DARK), (18, 43, 12, 4.4, EARTH_DARK), (54, 54, 10, 4, EARTH_DARK),
                               (33, 8, 6, 2.2, EARTH_LIGHT), (4, 29, 7, 2.4, EARTH_LIGHT), (37, 38, 6, 2.2, EARTH_LIGHT), (30, 57, 7, 2.4, EARTH_LIGHT)):
        for u, v in wrapped(x, y, rx):
            pen.fill(oval(u, v, rx, ry), tone, .55)
    for x, y, r in ((23, 27, 3.0), (54, 19, 2.2), (8, 53, 2.5), (47, 43, 3.2)):
        for u, v in wrapped(x, y, 5):
            pen.shape(path([(u - r, v + r * .5), (u - r * .7, v - r * .5), (u + r * .2, v - r * .8), (u + r, v), (u + r * .6, v + r * .7)], True), blend(STONE, EARTH, .35), 1.1, 1.0, .7)
    return _out(pen, 64, 64)


def cap() -> Image.Image:
    """64 by 20: a turf that hangs over the edge in round tufts, with short blades on it."""
    pen = _pen()
    x, marks = 0.0, [(-FRINGE[-1][0] / 2, FRINGE[-1][1])]
    for wide, low in FRINGE:
        marks.append((x + wide / 2, low)); x += wide
    marks.append((64 + FRINGE[0][0] / 2, FRINGE[0][1]))
    base, edge = WALK + 5.0, []
    for (a, la), (b, lb) in zip(marks, marks[1:]):
        half = (b - a) / 2
        edge += [(a, base + la), (a + half * .62, base + la * .72), (a + half, base + .6), (b - half * .62, base + lb * .72)]
    edge.append((marks[-1][0], base + marks[-1][1]))
    turf = path(edge) + f" L {marks[-1][0]},{WALK} L {marks[0][0]},{WALK} Z"
    pen.fill(path([(p[0], p[1] + 2.4) for p in edge]) + f" L {marks[-1][0]},{WALK} L {marks[0][0]},{WALK} Z", EARTH_DARK)
    pen.shape(turf, GRASS, 0, 0, 0, lambda: (pen.fill(path([(p[0], p[1] - 2.6) for p in edge]) + f" L {marks[-1][0]},30 L {marks[0][0]},30 Z", GRASS_DARK),
                                            pen.fill(box(-9, WALK, 73, WALK + 2.6), GRASS_LIGHT)))
    pen.line(path(edge), 1.5)
    for u, h, lean in ((5.4, 3.2, -1), (8.6, 3.8, .8), (27.4, 3.4, .7), (45.4, 3.7, -.9), (48.4, 3.0, .8)):
        pen.shape(path([(u - 1.9, WALK + .4), (u - 1.1 + lean * .5, WALK - h * .5), (u + lean * 1.6, WALK - h), (u + lean * .5 + 1.4, WALK - h * .4), (u + 2.0, WALK + .4)]) + " Z", GRASS_LIGHT, .8, 0, 0)
    pen.fill(box(-1, WALK - .8, 65, WALK + .7), INK)
    return _out(pen, 64, 20)


def under() -> Image.Image:
    """64 by 16: the lower edge, 4 units below the top, in low clods."""
    pen = _pen()
    line = path([(x, 3.0 + (1.6 if k % 2 else .2)) for k, x in enumerate(range(-8, 81, 8))])
    pen.fill(line + " L 72,-1 L -8,-1 Z", EARTH_DARK)
    pen.line(line, 1.6)
    return _out(pen, 64, 16)


def side() -> Image.Image:
    """16 by 64: ink at the edge, and one hard shade in it."""
    pen = _pen()
    pen.fill(path([(4.0 + (1.6 if k % 2 else 0), y) for k, y in enumerate(range(-8, 81, 8))]) + " L -1,72 L -1,-8 Z", EARTH_DARK)
    pen.fill(box(-1, -1, 1.6, 65), INK)
    return _out(pen, 16, 64)


def oneway() -> Image.Image:
    """64 by 16: a walk of planks on two brackets."""
    pen = _pen()
    for x in (16, 48):
        pen.shape(poly([(x - 3, 8), (x + 3, 8), (x + 2, 14), (x - 2, 14)]), WOOD_DARK, 1.4, 1.2, 0)
    pen.fill(box(-1, 0, 65, 9.6), INK)
    for x in (0, 32):
        pen.shape(box(x + .7, 1.5, x + 31.3, 8.1, 1.6), WOOD, 0, 1.8, 1.4)
        pen.line(f"M {x + 7},4.8 h 7 M {x + 18},5.4 h 5", .9, WOOD_DARK)
        for u in (3.2, 28.8):
            pen.fill(oval(x + u, 4.8, .8), INK)
    return _out(pen, 64, 16)


# ---------------------------------------------------------------------------
# What stands on the ground: drawn on a cell of 24 units, with its foot at 24
# ---------------------------------------------------------------------------


def _on(tile, pen: Toon) -> None:
    """Lay the drawing of `pen` on a `skins.Tile`."""
    data = np.asarray(pen.image(0, 0, tile.w, tile.h, (tile.W, tile.H)), np.float32)
    tile.put(data[..., 3] / 255.0, data[..., :3])


def _blades(pen: Toon, x: float, sizes) -> None:
    for u, h, lean in sizes:
        pen.shape(path([(x + u - 2.1, 24.8), (x + u - 1.4 + lean * .3, 24 - h * .5), (x + u + lean, 24 - h), (x + u + lean * .5 + 1.7, 24 - h * .45), (x + u + 2.2, 24.8)]) + " Z", GRASS, 1.0, (1.1, 0), 0)


def _stone(pen: Toon, x: float, w: float, h: float) -> None:
    pen.shape(path([(x - w, 25), (x - w * .9, 24 - h * .5), (x - w * .35, 24 - h), (x + w * .4, 24 - h * .9), (x + w * .95, 24 - h * .4), (x + w, 25)]) + " Z", STONE, 1.4, (1.8, 1.0), 1.1)


def tuft(tile, _c) -> None:
    pen = _pen(); _blades(pen, 12, ((-4, 5, -2.4), (4, 5.6, 2.6), (-1.6, 8.4, -1), (1.6, 7.4, 1.4))); _on(tile, pen)


def daisies(tile, _c) -> None:
    pen = _pen()
    for x, h in ((7.4, 9), (13, 13), (17.6, 7.4)):
        pen.line(f"M {x},25 Q {x + .8},{24 - h * .5} {x},{24 - h}", 1.7); pen.line(f"M {x},25 Q {x + .8},{24 - h * .5} {x},{24 - h}", .8, GRASS_DARK)
        petals = " ".join(oval(x + math.cos(a) * 1.9, 24 - h + math.sin(a) * 1.9, 1.35) for a in (math.tau * k / 6 for k in range(6)))
        pen.line(petals, 1.6); pen.fill(petals, BLOOM); pen.fill(oval(x, 24 - h, 1.25), BLOOM_EYE)
    _blades(pen, 12, ((-6, 3.6, -1.4), (0, 4.4, 1), (6.4, 3.4, 1.6))); _on(tile, pen)


def stone(tile, _c) -> None:
    pen = _pen(); _stone(pen, 10.6, 6.2, 7.2); _stone(pen, 17.6, 3.4, 3.8); _on(tile, pen)


def bush(tile, _c) -> None:
    pen = _pen(); pen.puffs(((5.6, 20.2, 3.8), (18.4, 20.4, 3.6), (9.4, 16.4, 4.6), (15, 16.8, 4.4), (12, 20.4, 4.8)), GRASS_DARK, 1.3, 0, .35)
    tile_floor = tile.y < 24.0; _on(tile, pen); tile.alpha *= tile_floor


def pebbles(tile, _c) -> None:
    pen = _pen(); _stone(pen, 8, 2.6, 2.8); _stone(pen, 14.6, 3.2, 3.6); _blades(pen, 19, ((0, 3.6, 1),)); _on(tile, pen)


def sprig(tile, _c) -> None:
    pen = _pen(); _blades(pen, 12, ((-2.4, 4.0, -1.4), (2.4, 4.4, 1.6), (0, 6.0, .4))); _on(tile, pen)


THINGS = (tuft, daisies, stone, sprig, bush, pebbles)


# ---------------------------------------------------------------------------
# The door
# ---------------------------------------------------------------------------


def door(tile, c) -> np.ndarray:
    """Planks on two iron straps, in a round frame of cut stone. Returns the mask of the leaf."""
    from .doors import F, H, STEP, W
    foot, rise, mid = H - STEP, 22.0, W / 2
    def opening(inset):
        return (f"M {inset},{foot} L {inset},{rise + inset} C {inset},{inset + rise * .28} {mid - (mid - inset) * .55},{inset} {mid},{inset} "
                f"C {mid + (mid - inset) * .55},{inset} {W - inset},{inset + rise * .28} {W - inset},{rise + inset} L {W - inset},{foot} Z")
    pen = _pen()
    pen.fill(opening(0), INK)
    pen.shape(opening(1.2), c["frame"], 0, (1.8, 0), 1.2)
    for side in (1.2, W - F - 1.4):
        for y in (40, 58, 76, 94):
            pen.line(f"M {side},{y} h {F + .2}", 1.2)
    for a in (-2.5, -2.05, -1.09, -.64):
        pen.line(f"M {mid + math.cos(a) * (mid - 1)},{rise + 2 + math.sin(a) * (rise + 1)} L {mid + math.cos(a) * (mid - F - 1.4)},{rise + F + math.sin(a) * (rise - 1)}", 1.2)
    leaf = opening(F + 1.4)
    planks = (W - 2 * F - 2.8) / 4
    def grain():
        for k in range(1, 4):
            pen.line(f"M {F + 1.4 + planks * k},0 V {foot}", 1.2, c["dark"])
        for x, y, n in ((13, 40, 12), (25, 86, 16), (38, 34, 15), (51, 70, 14), (26, 48, 8), (39, 98, 9)):
            pen.line(f"M {x},{y} v {n}", .9, blend(c["leaf"], c["dark"], .45))
    pen.shape(leaf, c["leaf"], 1.6, (0, 0), 1.4, grain)
    for y in (44, 92):
        pen.shape(path([(F + 1, y - 2.6), (W - 21, y - 2.2), (W - 16.5, y), (W - 21, y + 2.2), (F + 1, y + 2.6)]) + " Z", (92, 96, 116), 1.3, 1.2, .9)
        for x in (12, 24, 36):
            pen.fill(oval(x, y, .95), INK)
    pen.shape(oval(W - 14.5, 68, 3.2), BRASS, 1.4, 1.2, .9)
    pen.shape(box(.8, foot, W - .8, H - .8, 1.6), c["accent"], 1.6, (0, 1.2), 1)
    _on(tile, pen)
    mask = _pen(); mask.fill(leaf, (0, 0, 0))
    return np.asarray(mask.image(0, 0, W, H, (tile.W, tile.H)), np.float32)[..., 3] / 255.0


PARTS = {"fill": fill, "cap": cap, "under": under, "side": side, "oneway": oneway}
