"""Lower Godwin (`evil_lower_godwin`, the Evil dimension): the hamlet under
the castle, west of the Castle Allotments: the people the castle rules,
getting on with it.

Use the room dimensions in `evil_moor/make_specs.py`.

- `hamlet_west`: two cottages, crooked, thatched, their windows lit; the
  bakery with its sign (a loaf) and its window of loaves; a washing line.
- `hamlet_east`: the well and its bucket; the stocks (FOR COMPLAINING); the
  crier's platform and its bell; the decree board, pasted over and over;
  a third cottage with its shutters closed and its door barred, and a
  little cart of turnips.

Each building, furnishing, sign, or traversable structure publishes separately.
The two older room composites remain available for compatibility.

Silhouettes against the moor's red sky, lit on their left by it, as the
moor. Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._finish import contour, curve, rod, solid
from ._town_kit import box, mix, scale
from .evil_forest_props import NEAR_BLACK, PAL, rim

G = 656
PLATFORM = (1264, 1424, 592)
WALL_DARK = (48, 40, 40)
TIMBER = (34, 26, 24)
WINDOW = (255, 170, 80)
PAPER = (200, 186, 150)
LOAF = (196, 140, 80)
BEAM = (81, 54, 42)
EDGE = (167, 119, 77)


# Local material colours. Keep the sky-facing edges warm and the recesses cool.
PLASTER = (112, 94, 86)
PLASTER_DARK = (78, 67, 66)
STONE = (87, 78, 78)
STONE_LIGHT = (133, 109, 103)
IRON = (48, 43, 46)
IRON_LIGHT = (115, 106, 103)
WOOD_LIGHT = (124, 88, 66)
GOLD = (173, 125, 65)


def _rect(c, x0, y0, x1, y1, col):
    c.put(c.mask(box(x0, y0, x1, y1)), col)


def _poly(c, points, col):
    c.put(c.mask(lambda p: p.poly(points)), col)


def _line(c, points, width, col):
    c.put(c.mask(lambda p: p.line(points, width)), col)


def _roof(c, x0, x1, eave, peak_x, peak_y, tag):
    """Layered thatch, with a ridge and irregular ends at the eave."""
    rng = c.rand(tag, "thatch")
    ends = [(x, eave + rng.uniform(-1.0, 2.0))
            for x in np.linspace(x0, x1, max(8, int((x1 - x0) / 5)))]
    roof = c.mask(lambda p: p.poly([(peak_x, peak_y), *ends]))
    c.put(roof, (86, 64, 47))
    right = c.mask(lambda p: p.poly([(peak_x, peak_y), (x1, eave + 3), (peak_x, eave + 3)]))
    c.put(roof * right, (67, 49, 41), .62)
    # Short overlapping bundles rather than lines radiating from a single point.
    courses = []
    for yy in np.arange(peak_y + 8, eave + 1, 9):
        f = (yy - peak_y) / (eave - peak_y)
        a, b = peak_x + (x0 - peak_x) * f, peak_x + (x1 - peak_x) * f
        for xx in np.arange(a - 2, b + 3, 4.6):
            dx = (xx - peak_x) / max(eave - peak_y, 1) * 5
            courses.append([(xx, yy - rng.uniform(5, 9)), (xx + dx, yy + rng.uniform(1, 3))])
    c.put(roof * c.mask(lambda p: [p.line(s, 1.1) for s in courses]), (45, 34, 30), .72)
    c.put(roof * c.mask(lambda p: [p.line([(a[0] - 1, a[1]), (b[0] - 1, b[1])], .7)
                                   for a, b in courses[::2]]), (152, 112, 69), .65)
    # Course lips and a lighter ridge cap. Limit the strokes to the roof mask.
    c.put(roof * c.mask(lambda p: [p.line([(x0, y), (peak_x, y - 3), (x1, y)], 1.5)
                                   for y in np.arange(peak_y + 12, eave + 3, 12)]), (35, 27, 26), .45)
    c.put(roof * c.mask(lambda p: p.line([(peak_x - 12, peak_y + 9), (peak_x, peak_y),
                                          (peak_x + 11, peak_y + 8)], 3.5)), (155, 113, 70), .75)
    c.tone(roof * (c.noise((tag, "straw"), 28, 18, 2) - .5), .18)
    rim(c, roof, .32)
    _line(c, [(x0 + 3, eave + 1), (peak_x, eave + 2), (x1 - 3, eave + 1)], 3, (38, 27, 27))


def _window(c, x, y, w, h, lit, shutters=True):
    """A recessed window. The shutters close over the same opening."""
    _rect(c, x - 4, y - 4, x + w + 4, y + h + 5, TIMBER)
    _rect(c, x - 2, y - 2, x + w + 2, y + h + 2, (117, 85, 65))
    glass = c.mask(box(x, y, x + w, y + h))
    c.put(glass, (246, 174, 86) if lit else (29, 25, 28))
    if lit:
        c.light(glass * np.clip((y + h - c.y) / h, 0, 1), (255, 218, 138), .55)
        c.put(glass * c.mask(lambda p: p.poly([(x, y), (x + 8, y), (x + w - 5, y + h),
                                               (x + w - 12, y + h)])), (255, 227, 164), .22)
        c.put(c.mask(lambda p: (p.rect(x + w / 2 - 1, y, x + w / 2 + 1, y + h),
                                p.rect(x, y + h * .48, x + w, y + h * .48 + 2))), TIMBER)
    if shutters:
        sw = w / 2
        ranges = ((x - sw - 5, x - 3), (x + w + 3, x + w + sw + 5)) if lit else ((x, x + sw), (x + sw, x + w))
        c.put(c.mask(lambda p: [p.rect(a, y - 1, b, y + h + 1) for a, b in ranges]), (74, 47, 44))
        c.put(c.mask(lambda p: [p.rect(a + 2, y + 2, b - 2, y + h - 2) for a, b in ranges]), (108, 68, 54))
        c.put(c.mask(lambda p: [p.line([(a + 2, yy), (b - 2, yy)], 1.1)
                               for a, b in ranges for yy in np.arange(y + 6, y + h, 5)]), (48, 34, 34))
        c.put(c.mask(lambda p: [p.rect(a + 1, yy, a + 5, yy + 2.5)
                               for a, b in ranges for yy in (y + 4, y + h - 6)]), IRON_LIGHT)
    _rect(c, x - 6, y + h + 2, x + w + 6, y + h + 6, STONE)
    _rect(c, x - 6, y + h + 2, x + w + 6, y + h + 3.5, STONE_LIGHT)
    if lit:
        c.light(c.mask(lambda p: p.ellipse(x + w / 2, y + h / 2, w * .95, h * .95), blur=8), WINDOW, .17)


def _door(c, x, top, w, lit, barred=False):
    """Keep the original door threshold and width. The trim is outside it."""
    _rect(c, x - 5, top - 6, x + w + 5, G, TIMBER)
    _rect(c, x - 3, top - 4, x + w + 3, G, WOOD_LIGHT)
    _rect(c, x, top, x + w, G, (48, 34, 31) if lit else (68, 47, 38))
    c.put(c.mask(lambda p: [p.rect(xx, top + 2, xx + 1, G) for xx in np.arange(x + 5, x + w, 5)]), (25, 21, 23), .8)
    c.put(c.mask(lambda p: [p.rect(x + 1, yy, x + w - 1, yy + 3) for yy in (top + 8, G - 15)]), (102, 70, 50))
    c.put(c.mask(lambda p: (p.ring(x + w - 6, G - 24, 2.3, 1), p.rect(x + 1, top + 9, x + 6, top + 11),
                            p.rect(x + 1, G - 15, x + 6, G - 13))), IRON_LIGHT)
    if barred:
        _line(c, [(x - 3, top + 10), (x + w + 4, G - 12)], 6, TIMBER)
        _line(c, [(x - 3, top + 8), (x + w + 4, G - 14)], 3.2, WOOD_LIGHT)
        c.put(c.mask(lambda p: [p.ellipse(xx, yy, 1.3) for xx, yy in ((x, top + 12), (x + w, G - 16))]), IRON_LIGHT)


def cottage(c, x0, x1, eave, ridge, tag, lit=True, crooked=0.0, draw_door=True):
    """A timber-framed cottage with worn plaster and a rubble-stone footing."""
    rng = c.rand(tag, "wall")
    w = x1 - x0
    walls = c.mask(lambda p: p.poly([(x0, G), (x0 + crooked, eave), (x1 + crooked, eave), (x1, G)]))
    c.put(walls, PLASTER if lit else PLASTER_DARK)
    c.tone(walls * (c.noise((tag, "plaster"), 20, 12, 3) - .5), .30)
    c.tone(walls * np.clip((c.y - eave) / (G - eave), 0, 1), -.17)
    # The footing is masonry, not stripes across the entire plaster facade.
    foot = walls * c.mask(box(x0 - 10, G - 22, x1 + 10, G))
    c.put(foot, WALL_DARK)
    blocks = []
    for row in range(2):
        xx = x0 - (7 if row else 0)
        yy = G - 22 + row * 11
        while xx < x1 + 8:
            bw = rng.uniform(12, 23)
            blocks.append((xx + 1, yy + 1, xx + bw - 1, yy + 10, rng.randrange(3)))
            xx += bw
    for j, col in enumerate(((102, 88, 85), (88, 77, 78), (119, 98, 90))):
        c.put(foot * c.mask(lambda p: [p.rect(a, b, d, e) for a, b, d, e, k in blocks if k == j]), col)
    c.put(foot * c.mask(lambda p: [p.rect(a, b, d, b + 1) for a, b, d, e, k in blocks]), STONE_LIGHT, .58)
    # Small worn patches and cracks in the plaster.
    patches = [(rng.uniform(x0 + 10, x1 - 10), rng.uniform(eave + 8, G - 27), rng.uniform(3, 9)) for _ in range(13)]
    c.put(walls * c.mask(lambda p: [p.poly([(x - r, y), (x - r*.3, y - r*.4), (x + r, y - 1), (x + r*.4, y + r*.4)])
                                   for x, y, r in patches]), (74, 65, 64), .35)
    # Structural timbers follow the slightly crooked wall rather than vertical stripes.
    xs = [x0, x0 + w * .43, x1]
    def frame(p, offset=0, width=5):
        for x in xs:
            p.line([(x + crooked + offset, eave + 4), (x + offset, G - 21)], width)
        p.line([(x0 + crooked, eave + 4 + offset), (x1 + crooked, eave + 4 + offset)], width)
        p.line([(x0, G - 23 + offset), (x1, G - 23 + offset)], width)
        p.line([(x0 + 8 + offset, G - 24), (x0 + w * .43 + crooked - 7 + offset, eave + 6)], width * .7)
        p.line([(x0 + w * .43 + crooked + 6 + offset, eave + 5), (x1 - 7 + offset, G - 24)], width * .7)
    c.put(walls * c.mask(frame), TIMBER)
    c.put(walls * c.mask(lambda p: frame(p, -1.2, 1.25)), WOOD_LIGHT, .70)
    c.tone(walls * np.clip(1 - (c.y - eave) / 11, 0, 1), -.32)
    rim(c, walls, .22)
    # A brick chimney rises from the roof plane, inside the original piece.
    cx = x0 + w * (.72 if tag != "c2" else .24)
    cy = ridge + 9
    _rect(c, cx - 9, cy, cx + 9, eave - 7, (69, 48, 45))
    _rect(c, cx - 8, cy + 3, cx + 4, eave - 8, (111, 74, 61))
    c.put(c.mask(lambda p: [p.rect(cx - 8, yy, cx + 8, yy + 1.1) for yy in np.arange(cy + 6, eave - 8, 7)]), (43, 32, 33))
    _rect(c, cx - 11, cy - 3, cx + 11, cy + 2, (130, 86, 68))
    _roof(c, x0 - 18 + crooked, x1 + 18 + crooked, eave + 4, (x0 + x1) / 2 + crooked * 1.4, ridge, tag)
    # A second chimney face above the thatch, cut at the actual roof slope.
    peak_x = (x0 + x1) / 2 + crooked * 1.4
    edge_x = x1 + 18 + crooked if cx > peak_x else x0 - 18 + crooked
    roof_y = ridge + (eave + 4 - ridge) * (cx - peak_x) / (edge_x - peak_x)
    # The lower edge follows the roof. Its vertical body does not extend onto the wall.
    if roof_y > cy + 4:
        _poly(c, [(cx - 9, cy), (cx + 9, cy), (cx + 9, roof_y + 4), (cx - 9, roof_y - 3)], (94, 62, 53))
        _line(c, [(cx - 8, cy + 2), (cx - 8, roof_y - 3)], 1.5, (149, 99, 76))
        _rect(c, cx - 11, cy - 3, cx + 11, cy + 2, (131, 86, 69))
        c.put(c.mask(lambda p: [p.line([(cx - 8, y), (cx + 8, y)], 1) for y in np.arange(cy + 6, roof_y - 2, 7)]), (49, 36, 35))
    dx = x0 + w * .62
    if draw_door:
        _door(c, dx, G - 54, 26, lit, barred=not lit)
    _window(c, x0 + w * .2, eave + 20, 28, 24, lit)


def notice(c, x0, x1, y0, y1):
    """A framed, blank backing for the room's dynamic sign text."""
    _rect(c, x0, y0, x1, y1, TIMBER)
    _rect(c, x0 + 1.5, y0 + 1.5, x1 - 1.5, y1 - 1.5, BEAM)
    _rect(c, x0 + 5, y0 + 5, x1 - 5, y1 - 5, (44, 31, 32))
    _rect(c, x0 + 2, y0 + 2, x1 - 2, y0 + 3.5, WOOD_LIGHT)
    _rect(c, x0 + 2, y1 - 3, x1 - 2, y1 - 1.5, (40, 27, 27))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.65) for x in (x0 + 8, x1 - 8)
                            for y in (y0 + 8, y1 - 8)]), GOLD)


def timber_walk(c, x0, x1, y, legs):
    """Wood and iron ledges. The light top begins at the exact collision y."""
    for x in legs:
        _rect(c, x, y + 12, x + 8, G, TIMBER)
        _rect(c, x + 1, y + 12, x + 4, G, WOOD_LIGHT)
        # Keep bracing within the deck and off the top surface.
        bx = min(x + 28, x1 - 4) if x < (x0 + x1) / 2 else max(x - 28, x0 + 4)
        by = min(G - 2, y + 43)
        _line(c, [(x + 4, by), (bx, y + 13)], 6, TIMBER)
        _line(c, [(x + 4, by - 2), (bx, y + 12)], 2, WOOD_LIGHT)
        _rect(c, x - 2, G - 6, x + 10, G, STONE)
    _rect(c, x0, y, x1, y + 16, TIMBER)
    _rect(c, x0 + 1, y + 2, x1 - 1, y + 13, BEAM)
    _rect(c, x0, y, x1, y + 2, EDGE)
    _rect(c, x0, y + 13, x1, y + 15, (48, 32, 31))
    c.put(c.mask(lambda p: [p.line([(x, y + 3), (x + 2, y + 12)], 1.1)
                            for x in range(x0 + 22, x1 - 3, 31)]), TIMBER, .7)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 8, 1.6) for x in range(x0 + 8, x1 - 3, 31)]), IRON)
    c.put(c.mask(lambda p: [p.ellipse(x - .35, y + 7.65, .55) for x in range(x0 + 8, x1 - 3, 31)]), IRON_LIGHT)


def _loaf(c, x, y, rx, ry):
    c.put(c.mask(lambda p: p.ellipse(x, y, rx, ry)), (116, 68, 39))
    c.put(c.mask(lambda p: p.ellipse(x - .5, y - 1, rx - .5, ry - .8)), LOAF)
    c.put(c.mask(lambda p: [p.line([(x + d - 1, y - ry * .7), (x + d + 1, y + ry * .05)], .9)
                           for d in (-rx*.45, 0, rx*.45)]), (237, 182, 111))


def _cottage_a(c, k):
    cottage(c, 120, 300, G - 96, G - 170, "c1", crooked=6, draw_door=False)


def _cottage_b(c, k):
    cottage(c, 380, 540, G - 90, G - 156, "c2", crooked=-4, draw_door=False)


def _bakery(c, k):
    b0, b1 = 700, 920
    cottage(c, b0, b1, G - 120, G - 200, "bakery", draw_door=False)
    # A bakery window with an actual sill, mullions, shelves and loaves.
    wx0, wx1 = b0 + 30, b0 + 110
    wy0, wy1 = G - 70, G - 30
    _rect(c, wx0 - 5, wy0 - 5, wx1 + 5, wy1 + 5, TIMBER)
    _rect(c, wx0 - 2, wy0 - 2, wx1 + 2, wy1 + 2, WOOD_LIGHT)
    _rect(c, wx0, wy0, wx1, wy1, (205, 128, 63))
    c.light(c.mask(box(wx0, wy0, wx1, wy1)), (255, 202, 118), .26)
    for yy in (wy0 + 19, wy1 - 2):
        _rect(c, wx0, yy, wx1, yy + 2, (83, 50, 34))
        for x in range(wx0 + 10, wx1 - 4, 20):
            _loaf(c, x, yy - 4.5, 7.2, 4.4)
    _rect(c, (wx0 + wx1) / 2 - 1, wy0, (wx0 + wx1) / 2 + 1, wy1, TIMBER)
    _rect(c, wx0 - 7, wy1 + 2, wx1 + 7, wy1 + 6, STONE_LIGHT)


def _bakery_door(c, k):
    _door(c, 700 + 220 * .62, G - 54, 26, True)


def _bakery_sign(c, k):
    b1 = 920
    # The hanging bread sign sits below the landing, not over its top edge.
    sx, sy = b1 + 20, G - 116
    _line(c, [(b1 - 5, G - 132), (sx + 14, G - 132), (sx + 14, G - 130)], 3, IRON)
    _line(c, [(b1 - 5, G - 121), (b1 + 8, G - 132)], 2, IRON)
    c.put(c.mask(lambda p: [p.line([(x, G - 132), (x, sy - 9)], 1.3) for x in (sx - 10, sx + 10)]), IRON_LIGHT)
    _loaf(c, sx, sy, 18, 10)


def _washing(c, k, t):
    """A sagging clothes line; two shirts and a cloth swing on it."""
    _line(c, [(300, G - 103), (324, G - 98), (348, G - 98), (380, G - 105)], 1.25, TIMBER)

    def garments(pen, t):
        for n, (x, col, is_shirt) in enumerate(((316, (177, 157, 135), True), (345, (106, 67, 61), True), (367, (142, 132, 114), False))):
            at = TL.hanging(t, n * 1.8, x, G - 100, 3.4, 20)
            shape = [(-5, 0), (0, 1.4), (5, 0), (10, 5), (6, 10), (5, 7), (5, 13), (5, 19), (-5, 20), (-5, 13), (-5, 7), (-7, 10), (-11, 5)] if is_shirt else [(-7, 0), (7, 0), (7, 10), (6, 20), (-7, 19), (-7, 10)]
            pen.shape(TL.poly([at(a, b) for a, b in shape]), col, ink=1.1, shade=(2.2, .6), lit=0,
                      marks=lambda: pen.line(TL.path([at(-2, 5), at(-2.4, 11), at(-2, 17)]), .9, scale(col, .69)))
            for a in (-4, 3):
                px, py = at(a, 0)
                pen.fill(f"M {px},{py - 2} h 1.7 v 4 h -1.7 Z", EDGE)

    TL.loop(garments)(c, k, t)


def _town_notice(c, k):
    # Backings for the game's signs are intentionally blank.
    c.put(c.mask(lambda p: [p.rect(x, 448, x + 6, 550) for x in (281, 521)]), TIMBER)
    notice(c, 240, 560, 391, 458)


def _flour_bin(c, k):
    # The flour bin, rack and loft supply three of the walking surfaces.
    _rect(c, 553, 620, 615, G, TIMBER)
    _rect(c, 555, 622, 613, G, BEAM)
    c.put(c.mask(lambda p: [p.rect(x, 622, x + 2, G) for x in (567, 583, 600)]), TIMBER)
    c.put(c.mask(lambda p: [p.rect(x, 623, x + 2, G) for x in (558, 570, 586, 603)]), WOOD_LIGHT, .7)
    _rect(c, 553, G - 6, 615, G - 2, IRON)
    _rect(c, 553, 629, 615, 634, IRON)
    _rect(c, 554, 629, 614, 630.4, IRON_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.3) for x in (557, 610) for y in (631, G - 4)]), IRON_LIGHT)
    _rect(c, 570, 637, 598, 648, PAPER)
    c.put(c.mask(lambda p: [p.line([(x, 640), (x, 645)], 1) for x in (574, 581, 588, 595)]), TIMBER, .6)
    timber_walk(c, 544, 624, 608, ())


def _flour_rack(c, k):
    timber_walk(c, 608, 704, 544, (624, 685))
    # Low shelf inside the rack; the upper deck remains the original walk surface.
    _rect(c, 632, 635, 685, 641, BEAM)
    _rect(c, 632, 635, 685, 637, EDGE)
    for x in (645, 669):
        m = c.mask(lambda p: (p.ellipse(x, 622, 11, 13), p.rect(x - 11, 622, x + 11, 635)))
        c.put(m, (175, 148, 113))
        c.tone(m * np.clip((c.x - x) / 11, -1, 1), -.24)
        _poly(c, [(x - 5, 608), (x + 5, 608), (x + 3, 612), (x - 3, 612)], (187, 164, 130))
        _line(c, [(x - 5, 611), (x + 5, 611)], 1.5, TIMBER)
        _line(c, [(x - 5, 616), (x - 8, 622), (x - 7, 630)], .9, (119, 96, 70))


def _bakery_loft(c, k):
    timber_walk(c, 688, 928, 496, (711, 907))


def _west_landing(c, k):
    timber_walk(c, 928, 1056, 496, (951, 1036))


def _bakery_notice(c, k):
    c.put(c.mask(lambda p: [p.rect(x, 430, x + 6, 496) for x in (701, 917)]), TIMBER)
    notice(c, 657, 963, 370, 438)


def _well(c, x):
    """A circular masonry well, timber roof and a bucket on a working windlass."""
    top, bottom = G - 34, G
    # The rear rim and opening are behind the posts and front wall.
    c.put(c.mask(lambda p: p.ellipse(x, top, 31, 9)), STONE_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(x, top, 25, 5.8)), (23, 23, 27))
    c.put(c.mask(lambda p: p.ellipse(x, top + 1, 20, 3)), (55, 67, 68))
    _rect(c, x - 30, top, x + 30, bottom, (77, 70, 73))
    # A curved front face, with staggered joints and a light left side.
    face = c.mask(lambda p: p.poly([(x - 30, top), (x - 20, top + 5), (x, top + 7), (x + 20, top + 5),
                                      (x + 30, top), (x + 30, bottom - 3), (x + 18, bottom), (x - 18, bottom), (x - 30, bottom - 3)]))
    c.put(face, STONE)
    c.tone(face * np.clip((x + 30 - c.x) / 60, 0, 1), .23)
    c.put(face * c.mask(lambda p: [p.line([(x - 30, y), (x - 14, y + 4), (x + 14, y + 4), (x + 30, y)], 1.5)
                                  for y in (top + 8, top + 19)]), WALL_DARK)
    c.put(face * c.mask(lambda p: [p.line([(xx, yy), (xx - 1, yy + 9)], 1.2)
                                  for yy, xs in ((top + 6, (x - 14, x + 9, x + 22)), (top + 17, (x - 22, x - 3, x + 16))) for xx in xs]), WALL_DARK)
    _line(c, [(x - 30, top), (x - 20, top + 5), (x, top + 7), (x + 20, top + 5), (x + 30, top)], 3, STONE_LIGHT)
    for xx in (x - 26, x + 22):
        _rect(c, xx, G - 90, xx + 5, top + 4, TIMBER)
        _rect(c, xx + 1, G - 89, xx + 2.5, top + 4, WOOD_LIGHT)
    _roof(c, x - 40, x + 40, G - 88, x, G - 112, "well")
    _line(c, [(x - 23, G - 73), (x + 23, G - 73)], 5, BEAM)
    _line(c, [(x - 23, G - 74), (x + 23, G - 74)], 1.2, WOOD_LIGHT)
    c.put(c.mask(lambda p: p.ring(x + 24, G - 73, 5, 1.6)), IRON_LIGHT)
    _line(c, [(x + 24, G - 73), (x + 32, G - 66), (x + 35, G - 66)], 2, IRON_LIGHT)


def _well_bucket(c, x):
    """The well's bucket on its rope: weathered staves, two iron hoops, the
    bail's ears, and the water it has brought up."""
    ink, oak, iron = (24, 18, 18), (112, 78, 54), (120, 118, 122)
    top, foot = G - 57, G - 40
    rope = c.mask(box(x - 1.3, G - 76, x + 1.3, G - 68))
    c.put(c.mask(box(x - 1.9, G - 76, x + 1.9, G - 68)), ink)
    c.put(rope, (170, 140, 96))
    c.tone(rope * np.sin((c.y + c.x) * 2.8), .25)
    knot = c.mask(lambda p: p.ellipse(x, G - 68.4, 2.3, 1.9))
    solid(c, knot, (170, 140, 96), ink=ink, ink_width=.4, light=.35, shade=.35, lip=0, foot=0)
    rod(c, curve([(x - 7.6, top + 2), (x - 6.4, G - 64), (x, G - 67.4), (x + 6.4, G - 64), (x + 7.6, top + 2)], closed=False), 1.2, iron, ink=ink, ink_width=.4)
    body = c.mask(lambda p: p.poly([(x - 8.4, top), (x + 8.4, top), (x + 6.4, foot), (x - 6.4, foot)]))
    solid(c, body, oak, ink=ink, ink_width=.7, light=.2, shade=.3, lip=0, foot=.6, grain=.2, grain_tag="bucket", vertical=True)
    c.tone(body * np.clip((c.x - x) / 8, -1, 1), -.36)
    c.put(c.mask(lambda p: [p.line([(x + u, top), (x + u * .77, foot)], .5) for u in (-5.6, -2.8, 0, 2.8, 5.6)]) * body, scale(oak, .42), .9)
    for y in (top + 3.4, foot - 4.6):
        hoop = c.mask(box(x - 10, y, x + 10, y + 1.8)) * body
        c.put(hoop, iron)
        c.put(hoop * c.mask(box(x - 10, y, x + 10, y + .5)), (190, 188, 190), .8)
        c.tone(hoop * np.clip((c.x - x) / 8, -1, 1), -.4)
    ears = c.mask(lambda p: [p.ellipse(x + d * 7.4, top + 2.4, 1.1, 1.3) for d in (-1, 1)])
    contour(c, ears, ink, .4)
    c.put(ears, iron)
    mouth = c.mask(lambda p: p.ellipse(x, top, 8.4, 1.9))
    contour(c, mouth, ink, .5)
    c.put(mouth, scale(oak, 1.15))
    c.put(c.mask(lambda p: p.ellipse(x, top + .1, 7.3, 1.4)), (52, 72, 84))
    c.put(c.mask(lambda p: p.line([(x - 4.6, top - .2), (x - .6, top - .5)], .5)), (186, 210, 216), .9)


def _stocks(c, x):
    for xx in (x - 40, x + 34):
        _rect(c, xx, G - 50, xx + 6, G, TIMBER)
        _rect(c, xx + 1, G - 49, xx + 2.5, G, WOOD_LIGHT)
    _rect(c, x - 46, G - 50, x + 46, G - 34, TIMBER)
    _rect(c, x - 44, G - 49, x + 44, G - 35, BEAM)
    _rect(c, x - 44, G - 49, x + 44, G - 47.5, WOOD_LIGHT)
    _line(c, [(x - 44, G - 42), (x + 44, G - 42)], 1.2, TIMBER)
    # Three apertures in the hinged pair of boards.
    c.put(c.mask(lambda p: [p.ellipse(x + dx, G - 42, r + 1, 5.4) for dx, r in ((-24, 4), (0, 6), (24, 4))]), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, G - 42, r, 4.4) for dx, r in ((-24, 4), (0, 6), (24, 4))]), NEAR_BLACK)
    c.put(c.mask(lambda p: [p.rect(xx - 2, G - 48, xx + 2, G - 36) for xx in (x - 40, x + 40)]), IRON)
    c.put(c.mask(lambda p: [p.ellipse(xx, yy, 1) for xx in (x - 40, x + 40) for yy in (G - 46, G - 38)]), IRON_LIGHT)


def _cart(c, x):
    y = G
    # Two visible wheels on one axle, with a continuous bed and shafts.
    c.put(c.mask(lambda p: p.ring(x + 21, y - 12, 12, 3)), TIMBER)
    _line(c, [(x - 30, y - 14), (x + 30, y - 14)], 4, IRON)
    _poly(c, [(x - 40, y - 40), (x + 40, y - 40), (x + 34, y - 16), (x - 34, y - 16)], TIMBER)
    _poly(c, [(x - 38, y - 38), (x + 38, y - 38), (x + 32, y - 18), (x - 32, y - 18)], BEAM)
    _line(c, [(x - 39, y - 39), (x + 39, y - 39)], 2.2, WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.line([(x + dx, y - 37), (x + dx * .86, y - 19)], 1.4) for dx in (-25, -8, 9, 26)]), TIMBER)
    _line(c, [(x + 35, y - 30), (x + 80, y - 10)], 4, TIMBER)
    _line(c, [(x + 35, y - 31), (x + 80, y - 11)], 1.6, WOOD_LIGHT)
    wx, wy = x - 13, y - 12
    c.put(c.mask(lambda p: p.ring(wx, wy, 12, 3.6)), IRON)
    c.put(c.mask(lambda p: p.ring(wx, wy, 9.5, 2.1)), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.line([(wx, wy), (wx + 9.5 * np.cos(a), wy + 9.5 * np.sin(a))], 1.4)
                           for a in np.linspace(0, 2 * np.pi, 8, endpoint=False)]), BEAM)
    c.put(c.mask(lambda p: (p.ellipse(wx, wy, 3.4), p.ellipse(wx, wy, 1.3))), GOLD)
    # Roots sit inside the cart bed, with cream shoulders and muted purple tops.
    for dx, dy in ((-26, 0), (-12, 2), (2, 0), (16, 2), (28, 0), (-18, 7), (8, 7)):
        xx, yy = x + dx, y - 42 - dy
        c.put(c.mask(lambda p: p.ellipse(xx, yy, 7, 6)), (156, 139, 126))
        c.put(c.mask(lambda p: p.ellipse(xx, yy - 2, 6.5, 3.5)), (131, 83, 105))
        c.put(c.mask(lambda p: p.ellipse(xx - 2, yy + 1, 2, 2)), (207, 185, 156), .75)
        _poly(c, [(xx, yy - 5), (xx - 4, yy - 14), (xx - 1, yy - 11), (xx + 2, yy - 15), (xx + 3, yy - 7)], (87, 108, 65))
    _line(c, [(x - 37, y - 38), (x + 37, y - 38)], 2, WOOD_LIGHT)


def _stocks_notice(c, k):
    c.put(c.mask(lambda p: [p.rect(x, 579, x + 5, G) for x in (1576, 1699)]), TIMBER)
    notice(c, 1544, 1736, 548, 588)


def _crier_platform(c, k):
    p0, p1, py = PLATFORM
    timber_walk(c, p0, p1, py, (p0 + 12, p1 - 24))


def _east_landing(c, k):
    p0, _, _ = PLATFORM
    timber_walk(c, 1152, p0, 528, (1165, 1234))


def _curfew_notice(c, k):
    _, _, py = PLATFORM
    c.put(c.mask(lambda p: [p.rect(x, 466, x + 6, y) for x, y in ((1167, 528), (1360, py))]), TIMBER)
    notice(c, 1124, 1400, 405, 478)


def _bell_support(c, k):
    _, p1, py = PLATFORM
    # Curfew bell: a flared bronze casting, with a clapper and suspension yoke.
    bx = p1 - 24
    _rect(c, p1 - 14, py - 70, p1 - 10, py, TIMBER)
    _rect(c, p1 - 13, py - 69, p1 - 12, py, WOOD_LIGHT)
    _line(c, [(p1 - 12, py - 69), (bx - 12, py - 69)], 4, TIMBER)
    _line(c, [(p1 - 12, py - 70), (bx - 12, py - 70)], 1, WOOD_LIGHT)


def _bell(c, k):
    _, p1, py = PLATFORM
    bx = p1 - 24
    c.put(c.mask(lambda p: p.ring(bx, py - 64, 3, 1.4)), IRON_LIGHT)
    bell = [(bx - 5, py - 62), (bx + 5, py - 62), (bx + 7, py - 53), (bx + 11, py - 48),
            (bx - 11, py - 48), (bx - 7, py - 53)]
    _poly(c, bell, (113, 76, 41))
    _poly(c, [(bx - 4, py - 61), (bx, py - 61), (bx - 1, py - 51), (bx - 7, py - 49)], (205, 154, 79))
    c.put(c.mask(lambda p: p.ellipse(bx, py - 48, 11, 2.8)), GOLD)
    c.put(c.mask(lambda p: p.ellipse(bx, py - 48, 7, 1.4)), TIMBER)
    _line(c, [(bx, py - 48), (bx + 1, py - 44)], 1.6, IRON_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(bx + 1, py - 43, 2)), GOLD)


def _decree_board(c, k):
    # The decree board is a separate wooden notice surface covered in old paper.
    rng = c.rand("decrees")
    dx0, dx1 = 1740, 1860
    c.put(c.mask(lambda p: [p.rect(x, G - 120, x + 6, G) for x in (dx0, dx1 - 6)]), TIMBER)
    _rect(c, dx0 - 6, G - 140, dx1 + 6, G - 60, TIMBER)
    _rect(c, dx0 - 3, G - 137, dx1 + 3, G - 63, BEAM)
    c.put(c.mask(lambda p: [p.rect(xx, G - 137, xx + 1, G - 63) for xx in range(dx0 + 16, dx1, 18)]), TIMBER)
    for i in range(9):
        x, y = rng.uniform(dx0, dx1 - 34), rng.uniform(G - 136, G - 105)
        w, h = rng.uniform(25, 34), rng.uniform(28, 40)
        pts = [(x, y + 1), (x + w, y), (x + w - 1, y + h - 3), (x + w - 5, y + h), (x - 1, y + h - 1)]
        _poly(c, pts, mix(PAPER, (94, 79, 72), rng.uniform(.05, .48)))
        c.put(c.mask(lambda p: [p.rect(x + 3, y + 7 + j * 4, x + w - 4 - (j % 3)*2, y + 8 + j * 4)
                                for j in range(int((h - 12) / 4))]), (67, 53, 50), .67)
        _poly(c, [(x + w - 5, y + h), (x + w - 5, y + h - 5), (x + w - 1, y + h - 3)], (111, 88, 72))
    _rect(c, dx0 + 30, G - 134, dx1 - 30, G - 96, (213, 196, 167))
    _rect(c, dx0 + 34, G - 129, dx1 - 34, G - 123, (146, 42, 44))
    c.put(c.mask(lambda p: [p.rect(dx0 + 35, yy, dx1 - 35 - (i % 2)*8, yy + 1.2)
                            for i, yy in enumerate(range(G - 119, G - 98, 5))]), (82, 60, 54), .8)
    c.put(c.mask(lambda p: p.ellipse(dx1 - 39, G - 103, 3.3)), (151, 45, 43))


def _decree_notice(c, k):
    notice(c, 1660, 1940, 466, 533)


def _closed_cottage(c, k):
    cottage(c, 1960, 2140, G - 96, G - 168, "c3", lit=False, draw_door=False)


def _closed_door(c, k):
    _door(c, 1960 + 180 * .62, G - 54, 26, False, barred=True)


# An individual object is the publication and editing unit. Static objects use
# a single image; the bell and bucket are separate so later interactions can
# animate them without redrawing the surrounding scenery. Room-space frames
# are the initial arrangement only, not a constraint on editor placement.
MODULAR_PIECES: Dict[str, Piece] = {
    "hamlet_cottage_a": Piece((100, 482, 326, 656), _cottage_a),
    "hamlet_cottage_b": Piece((352, 496, 558, 656), _cottage_b),
    "hamlet_bakery": Piece((678, 450, 942, 656), _bakery),
    "hamlet_bakery_door": Piece((829, 594, 870, 656), _bakery_door),
    "hamlet_bakery_hanging_sign": Piece((911, 520, 962, 553), _bakery_sign),
    "hamlet_washing_line": Piece((297, 549, 383, 580), _washing, frames=14, frame_ms=110, body=(299.75, 550.5, 380.25, 576.25)),
    "hamlet_town_notice": Piece((238, 389, 562, 552), _town_notice),
    "hamlet_flour_bin": Piece((543, 608, 626, 656), _flour_bin),
    "hamlet_flour_rack": Piece((606, 544, 706, 656), _flour_rack),
    "hamlet_bakery_loft": Piece((686, 496, 930, 656), _bakery_loft),
    "hamlet_west_landing": Piece((926, 496, 1058, 656), _west_landing),
    "hamlet_bakery_notice": Piece((655, 368, 965, 498), _bakery_notice),
    "hamlet_well": Piece((1456, 541, 1544, 656), lambda c, k: _well(c, 1500)),
    "hamlet_well_bucket": Piece((1488, 580, 1512, 620), lambda c, k: _well_bucket(c, 1500)),
    "hamlet_stocks": Piece((1592, 604, 1688, 656), lambda c, k: _stocks(c, 1640)),
    "hamlet_stocks_notice": Piece((1542, 546, 1738, 656), _stocks_notice),
    "hamlet_crier_platform": Piece((1262, 592, 1426, 656), _crier_platform),
    "hamlet_east_landing": Piece((1150, 528, 1266, 656), _east_landing),
    "hamlet_curfew_notice": Piece((1122, 403, 1402, 592), _curfew_notice),
    "hamlet_bell_support": Piece((1385, 519, 1417, 592), _bell_support),
    "hamlet_curfew_bell": Piece((1386, 523, 1414, 553), _bell),
    "hamlet_decree_board": Piece((1732, 514, 1868, 656), _decree_board),
    "hamlet_decree_notice": Piece((1658, 464, 1942, 535), _decree_notice),
    "hamlet_closed_cottage": Piece((1938, 484, 2162, 656), _closed_cottage),
    "hamlet_closed_door": Piece((2063, 594, 2107, 656), _closed_door),
    "hamlet_turnip_cart": Piece((2227, 588, 2356, 656), lambda c, k: _cart(c, 2270)),
}

WEST_NAMES = tuple(MODULAR_PIECES)[:12]
EAST_NAMES = tuple(MODULAR_PIECES)[12:]

# Keep the legacy targets for maps that have not yet migrated. Their composites
# are built from the same object functions, never a second copy of the art.
# What moves (`hamlet_washing_line`) is not in them: a map places it.
def west(c, k):
    for name in WEST_NAMES:
        if MODULAR_PIECES[name].frames == 1:
            MODULAR_PIECES[name].draw(c, k)


def east(c, k):
    for name in EAST_NAMES:
        if MODULAR_PIECES[name].frames == 1:
            MODULAR_PIECES[name].draw(c, k)


PIECES = {
    "hamlet_west": Piece((90, 352, 1056, G), west),
    "hamlet_east": Piece((1120, 400, 2360, G), east),
    **MODULAR_PIECES,
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "MODULAR_PIECES", "WEST_NAMES", "EAST_NAMES", "TARGETS"]
