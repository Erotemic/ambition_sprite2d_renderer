"""The mills over the brine, between Copper Ward and Halfway Siding: two tower
mills that work and one that does not, the great wheel that lifts people and
salt, the ropeway between the mills, and the casks that float on the lagoon.

A thing that turns is one picture on a small plank at its hub
(`platform_looks.ron`), so the wheel turns with its tubs. The room places all
of it (`generators/frontier/windmills.py`); the numbers are the same there.
"""

from __future__ import annotations

import math

from ._ink_svg import INK, InkPen, box, ink_targets, oval, poly

LIME, LIME_LIT, LIME_SHADE, LIME_DEEP = "#e9dcc6", "#fbf4e4", "#c5b094", "#9a8470"
BRICK, BRICK_LIT, BRICK_SHADE = "#a4553f", "#c57355", "#7a3b30"
OAK, OAK_LIT, OAK_SHADE, OAK_DEEP = "#a9713f", "#d29a5b", "#7d4f2c", "#4a2d1e"
CAP, CAP_LIT, CAP_SHADE = "#3f6f7c", "#6fa3aa", "#294e5b"
IRON, IRON_LIT, IRON_SHADE = "#5d6a70", "#9fb0b2", "#3a464d"
CLOTH, CLOTH_LIT, CLOTH_SHADE = "#f3e6c8", "#fffaf0", "#cdb68d"
SALT, SALT_LIT, SALT_SHADE = "#f2d9d2", "#fff6f2", "#d3a9a2"
RED, RED_LIT = "#a8483a", "#cf6a4f"
DARK, GLOW = "#33211f", "#ffd58a"

#: From the top of a mill's picture to its gallery, and the gallery's sides.
DECK, GALLERY = 208, (32, 416)
MILL_W = 448
#: The hub of its sails.
HUB = (224, 108)
SAIL_R, WHEEL_R = 212, 300


def _bar(p: InkPen, path: str, color: str, width: float, lit: str = "", ink: float = 1.5) -> None:
    p.line(path, INK, width + 2 * ink)
    p.line(path, color, width)
    if lit:
        p.line(path, lit, width * .32, .9)


def _boards(p: InkPen, x0: float, y0: float, x1: float, y1: float, step: float, color: str = OAK_SHADE) -> None:
    for n in range(1, int((x1 - x0) / step)):
        p.line(f"M {x0 + n * step},{y0} L {x0 + n * step},{y1}", color, 1.1, .8)


def _window(p: InkPen, x: float, y: float, w: float = 26, h: float = 38, lit: bool = True) -> None:
    p.fill(box(x - w / 2 - 5, y - 5, x + w / 2 + 5, y + h + 4, 2), OAK_SHADE, 1.5)
    p.fill(box(x - w / 2, y, x + w / 2, y + h), GLOW if lit else DARK, 1.1)
    if lit:
        p.fill(poly([(x - w / 2, y), (x + w * .1, y), (x - w / 2, y + h * .7)]), "#fff3cf")
    p.line(f"M {x},{y} L {x},{y + h} M {x - w / 2},{y + h * .45} L {x + w / 2},{y + h * .45}", OAK_DEEP, 2)
    p.fill(box(x - w / 2 - 8, y + h + 2, x + w / 2 + 8, y + h + 8, 1), OAK, 1.3)


def _door(p: InkPen, x: float, foot: float, w: float = 60, h: float = 96) -> None:
    arch = f"M {x - w / 2},{foot} L {x - w / 2},{foot - h + w / 2} A {w / 2},{w / 2} 0 0 1 {x + w / 2},{foot - h + w / 2} L {x + w / 2},{foot} Z"
    p.line(arch, INK, 13)
    p.line(arch, BRICK, 10)
    with p.inside(arch, 1.6):
        p.fill(box(x - w, foot - h - 9, x + w, foot), OAK)
        p.fill(box(x - w, foot - h - 9, x - w * .1, foot), OAK_LIT, opacity=.5)
        _boards(p, x - w / 2, foot - h, x + w / 2, foot, 10)
        for y in (foot - h * .3, foot - h * .72):
            p.fill(box(x - w, y, x + w, y + 7), IRON, 1)
    p.fill(oval(x + w * .3, foot - h * .45, 3.4), IRON_LIT, 1.2)


def _side(y: float, height: float) -> float:
    """Half the width of a mill's body at ``y``."""
    return 98 + 74 * max(0.0, y - DECK) / max(1.0, height - DECK)


def _body(p: InkPen, height: float, top: float) -> str:
    mid = MILL_W / 2
    half = lambda y: _side(y, height)
    shape = poly([(mid - half(top), top), (mid + half(top), top), (mid + half(height), height), (mid - half(height), height)])
    with p.inside(shape, 2.4):
        p.fill(box(0, top - 4, MILL_W, height), LIME)
        p.fill(poly([(mid - half(top), top), (mid - half(top) * .55, top), (mid - half(height) * .6, height), (mid - half(height), height)]), LIME_LIT)
        p.fill(poly([(mid + half(top) * .35, top), (mid + half(top), top), (mid + half(height), height), (mid + half(height) * .3, height)]), LIME_SHADE)
        p.fill(poly([(mid + half(top) * .78, top), (mid + half(top), top), (mid + half(height), height), (mid + half(height) * .74, height)]), LIME_DEEP, opacity=.55)
        # The limewash has come off the brick in places.
        for x, y, w, h in ((-84, .40, 46, 30), (52, .62, 58, 26), (-118, .86, 62, 40), (30, .93, 74, 26)):
            y = top + (height - top) * y
            patch = poly([(mid + x, y), (mid + x + w * .4, y - h * .4), (mid + x + w, y - h * .1), (mid + x + w * .9, y + h * .6), (mid + x + w * .3, y + h * .7)])
            with p.inside(patch, .9):
                p.fill(box(mid + x - 4, y - h, mid + x + w + 4, y + h), BRICK)
                for n in range(-4, 6):
                    p.line(f"M {mid + x - 4},{y + n * 9} L {mid + x + w + 4},{y + n * 9}", BRICK_SHADE, 1.4)
                    for k in range(5):
                        q = mid + x + k * 20 + (10 if n % 2 else 0)
                        p.line(f"M {q},{y + n * 9} L {q},{y + n * 9 + 9}", BRICK_SHADE, 1.2)
        for n in range(1, int((height - top) / 118) + 1):
            y = top + n * 118
            p.line(f"M 0,{y} Q {mid},{y + 12} {MILL_W},{y}", LIME_DEEP, 1.6, .5)
        # A course of brick at the foot.
        p.fill(box(0, height - 26, MILL_W, height), BRICK, 1.4)
        p.fill(box(0, height - 26, MILL_W, height - 20), BRICK_LIT)
        for k in range(24):
            p.line(f"M {k * 20 + 6},{height - 14} L {k * 20 + 6},{height}", BRICK_SHADE, 1.4)
        p.line(f"M 0,{height - 14} L {MILL_W},{height - 14}", BRICK_SHADE, 1.4)
    return shape


def _gallery(p: InkPen, broken: bool = False) -> None:
    """A deck round the body on struts, and the rail behind who stands on it."""
    x0, x1 = GALLERY
    mid = MILL_W / 2
    if not broken:
        for x in range(x0 + 8, x1, 46):
            _bar(p, f"M {x},{DECK} L {x},{DECK - 40}", OAK, 3.4, OAK_LIT, 1.2)
        _bar(p, f"M {x0 + 4},{DECK - 40} L {x1 - 4},{DECK - 40}", OAK, 4.4, OAK_LIT, 1.3)
        _bar(p, f"M {x0 + 4},{DECK - 20} L {x1 - 4},{DECK - 20}", OAK_SHADE, 2.6, "", 1)
    for side in (-1, 1):
        for reach in (184, 128):
            _bar(p, f"M {mid + side * reach},{DECK + 10} L {mid + side * 100},{DECK + 92}", OAK_SHADE, 6, OAK)
    p.fill(box(x0, DECK, x1, DECK + 13, 1.5), OAK, 1.8)
    p.fill(box(x0 + 2, DECK + 1, x1 - 2, DECK + 4.6), OAK_LIT)
    _boards(p, x0, DECK + 1, x1, DECK + 12, 24, OAK_DEEP)


def _cap(p: InkPen) -> None:
    """The cap turns to the wind. A wheel at its tail does the work."""
    mid = MILL_W / 2
    _bar(p, f"M {mid + 70},150 L {mid + 128},118 M {mid + 70},176 L {mid + 128},118", OAK_SHADE, 5, OAK)
    for n in range(8):
        a = math.tau * n / 8 + .2
        _bar(p, f"M {mid + 128},118 L {mid + 128 + 30 * math.cos(a):.1f},{118 + 30 * math.sin(a):.1f}", RED if n % 2 else CLOTH, 6.5, "", 1.2)
    p.fill(oval(mid + 128, 118, 5), IRON, 1.4)
    dome = f"M {mid - 104},{DECK - 14} C {mid - 108},86 {mid - 52},28 {mid},18 C {mid + 52},28 {mid + 108},86 {mid + 104},{DECK - 14} Z"
    with p.inside(dome, 2.4):
        p.fill(box(0, 0, MILL_W, DECK), CAP)
        p.fill(f"M {mid - 104},{DECK - 14} C {mid - 108},86 {mid - 52},28 {mid},18 C {mid - 40},60 {mid - 66},110 {mid - 62},{DECK - 14} Z", CAP_LIT)
        p.fill(f"M {mid + 104},{DECK - 14} C {mid + 108},86 {mid + 52},28 {mid},18 C {mid + 44},70 {mid + 66},120 {mid + 58},{DECK - 14} Z", CAP_SHADE)
        for k in (-62, -34, 0, 32, 58):
            p.line(f"M {mid},18 C {mid + k * .6},60 {mid + k},110 {mid + k},{DECK - 14}", CAP_SHADE, 1.6, .9)
    p.fill(box(mid - 110, DECK - 20, mid + 110, DECK - 6, 2), OAK, 1.8)
    p.fill(box(mid - 108, DECK - 19, mid + 108, DECK - 15), OAK_LIT)
    _bar(p, f"M {mid},18 L {mid},4", IRON, 3)
    p.fill(oval(mid, 5, 4), "#d9a441", 1.3)


def mill(height: int):
    def draw(p: InkPen) -> None:
        mid = MILL_W / 2
        _body(p, height, DECK - 14)
        for n, y in enumerate(range(DECK + 116, height - 170, 128)):
            _window(p, mid + (-44 if n % 2 else 36), y)
        _door(p, mid, height)
        _door(p, mid - 48, DECK, 38, 66)
        _cap(p)
        _gallery(p)
    return draw


def ruin(p: InkPen) -> None:
    """The third mill has no cap. A lance is in the wall."""
    height, mid = 560, MILL_W / 2
    with p.inside(poly([(0, 300), (100, 300), (128, 240), (150, 262), (196, 214), (232, 258), (276, 226), (304, 288), (328, 276), (448, 340), (448, height), (0, height)])):
        _body(p, height, DECK - 14)
        _window(p, mid + 30, 380, lit=False)
        _window(p, mid - 46, 440, lit=False)
        _door(p, mid, height)
    rubble = [(121, 256), (128, 240), (150, 262), (196, 214), (232, 258), (276, 226), (304, 288), (328, 276)]
    p.line("M " + " L ".join(f"{x},{y}" for x, y in rubble), INK, 3)
    # The post that still holds the hub, and its brace.
    _bar(p, f"M {mid},{HUB[1] - 4} L {mid},420", OAK_SHADE, 13, OAK)
    _bar(p, f"M {mid},262 L {mid + 72},350", OAK_SHADE, 7, OAK)
    # The lance, and what is left of its flag.
    _bar(p, f"M {mid - 214},470 L {mid - 78},396", OAK, 6, OAK_LIT)
    p.fill(poly([(mid - 78, 402), (mid - 82, 389), (mid - 56, 384)]), IRON_LIT, 1.4)
    p.fill(poly([(mid - 176, 447), (mid - 142, 429), (mid - 146, 452), (mid - 156, 448), (mid - 162, 468)]), RED, 1.3)
    for x, y, r in ((40, 548, 15), (74, 552, 11), (384, 546, 17), (414, 553, 10)):
        p.fill(poly([(x - r, y + r * .7), (x - r * .7, y - r * .6), (x + r * .3, y - r), (x + r, y - r * .1), (x + r * .8, y + r * .7)]), LIME_SHADE, 1.6)


def sails(p: InkPen) -> None:
    """Four sails on a cross. The middle of the picture is the hub."""
    m = SAIL_R + 8
    for n in range(4):
        a = math.pi / 2 * n
        u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        at = lambda r, s: (m + u[0] * r + v[0] * s, m + u[1] * r + v[1] * s)
        line = lambda *pts: "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        cloth = poly([at(46, 4), at(206, 4), at(206, 46), at(46, 38)])
        with p.inside(cloth, 1.8):
            p.fill(cloth, CLOTH)
            p.fill(poly([at(46, 24), at(206, 28), at(206, 46), at(46, 38)]), CLOTH_SHADE)
            p.fill(poly([at(60, 7), at(200, 7), at(200, 14), at(60, 13)]), CLOTH_LIT)
            if n == 1:
                p.fill(poly([at(110, 12), at(142, 10), at(146, 34), at(114, 36)]), RED, 1)
        for r in range(46, 210, 32):
            p.line(line(at(r, -12), at(r, 46 if r > 60 else 39)), INK, 4)
            p.line(line(at(r, -12), at(r, 46 if r > 60 else 39)), OAK, 2)
        p.line(line(at(46, -12), at(206, -12)), INK, 4.4)
        p.line(line(at(46, -12), at(206, -12)), OAK, 2.2)
        _bar(p, line(at(0, 0), at(SAIL_R, 0)), OAK_SHADE, 8, OAK_LIT)
    p.fill(oval(m, m, 19), IRON, 2)
    p.fill(oval(m - 3, m - 3, 12), IRON_LIT)
    p.fill(oval(m, m, 6), IRON_SHADE, 1.2)


def bare_sail(p: InkPen) -> None:
    """The one pair of arms that the ruin has: a beam to stand on. Its top is
    16 down."""
    mid = 232
    p.fill(poly([(6, 17), (mid, 14), (458, 17), (458, 29), (mid, 34), (6, 29)]), OAK, 2)
    p.fill(poly([(8, 18), (mid, 15.4), (456, 18), (456, 21), (mid, 20), (8, 21)]), OAK_LIT)
    for x in (22, 60, 98, 366, 404, 442):
        _bar(p, f"M {x},24 L {x},52", OAK_SHADE, 3.6, OAK)
    _bar(p, "M 12,46 L 110,46 M 356,46 L 452,46", OAK_SHADE, 3, OAK)
    p.fill(poly([(24, 32), (92, 33), (86, 44), (70, 40), (58, 60), (44, 42), (26, 45)]), CLOTH, 1.5)
    p.fill(poly([(372, 33), (438, 32), (436, 43), (420, 41), (408, 54), (392, 42), (374, 43)]), CLOTH_SHADE, 1.5)
    p.fill(oval(mid, 25, 17), IRON, 2)
    p.fill(oval(mid - 2, 23, 10), IRON_LIT)
    p.fill(oval(mid, 25, 5), IRON_SHADE, 1.2)


def wheel(p: InkPen) -> None:
    """The great wheel. Its tubs hang from the eight pins."""
    m, r = WHEEL_R + 20, WHEEL_R
    spot = lambda a, q: (m + q * math.cos(a), m + q * math.sin(a))
    for ring, wide in ((r, 11), (r * .56, 8)):
        p.fill_none(oval(m, m, ring), INK, wide + 4)
        p.fill_none(oval(m, m, ring), OAK_SHADE, wide)
        p.fill_none(oval(m, m, ring + wide * .24), OAK_LIT, wide * .3)
    for n in range(8):
        a = math.tau * n / 8
        (x0, y0), (x1, y1) = spot(a, 20), spot(a, r)
        _bar(p, f"M {x0:.1f},{y0:.1f} L {x1:.1f},{y1:.1f}", OAK, 9, OAK_LIT, 1.8)
        (bx, by), (cx, cy) = spot(a + math.pi / 8, r), spot(a, r * .56)
        (dx, dy) = spot(a + math.pi / 4, r * .56)
        _bar(p, f"M {cx:.1f},{cy:.1f} L {bx:.1f},{by:.1f} L {dx:.1f},{dy:.1f}", OAK_SHADE, 5, OAK, 1.4)
    for n in range(8):
        a = math.tau * n / 8
        x, y = spot(a, r)
        p.fill(box(x - 11, y - 11, x + 11, y + 11, 3), IRON, 1.8)
        p.fill(oval(x, y, 5), IRON_LIT, 1.2)
        x, y = spot(a, r * .56)
        p.fill(oval(x, y, 6), IRON, 1.6)
    p.fill(oval(m, m, 34), OAK, 2.4)
    p.fill(oval(m, m, 24), IRON, 2)
    p.fill(oval(m - 4, m - 4, 14), IRON_LIT)
    p.fill(oval(m, m, 7), IRON_SHADE, 1.4)


def wheel_stand(p: InkPen) -> None:
    """The two legs that hold the hub. The hub is at (176, 24)."""
    _bar(p, "M 176,24 L 30,376 M 176,24 L 322,376", OAK_SHADE, 17, OAK, 2.2)
    _bar(p, "M 112,180 L 240,180 M 74,272 L 278,272", OAK_SHADE, 10, OAK, 1.8)
    _bar(p, "M 112,180 L 278,272 M 240,180 L 74,272", OAK_SHADE, 5, "", 1.4)
    for x in (30, 322):
        p.fill(box(x - 24, 360, x + 24, 376, 2), BRICK, 1.8)
        p.fill(box(x - 22, 361, x + 22, 365), BRICK_LIT)


def tub(p: InkPen) -> None:
    """A tub on two irons. Its floor is 56 down: the pin is at (56, 12)."""
    p.line("M 56,12 L 16,54 M 56,12 L 96,54", INK, 5.4)
    p.line("M 56,12 L 16,54 M 56,12 L 96,54", IRON_LIT, 2.4)
    p.fill(oval(56, 12, 7), IRON, 1.8)
    p.fill(oval(55, 11, 3), IRON_LIT)
    tub_shape = poly([(10, 56), (102, 56), (94, 88), (18, 88)])
    with p.inside(tub_shape, 2):
        p.fill(tub_shape, OAK)
        p.fill(poly([(10, 56), (40, 56), (42, 88), (18, 88)]), OAK_LIT)
        p.fill(poly([(80, 56), (102, 56), (94, 88), (78, 88)]), OAK_SHADE)
        _boards(p, 10, 56, 102, 88, 13)
        p.fill(box(0, 74, 112, 80), IRON, 1.2)
    p.fill(box(8, 54, 104, 61, 1.4), OAK_LIT, 1.6)


def pan(p: InkPen) -> None:
    """A pan of the ropeway, heaped with salt. Its lid is 100 down, and the
    rope is at 14."""
    for x in (52, 92):
        p.fill(oval(x, 12, 8), IRON, 1.8)
        p.fill(oval(x, 12, 3), IRON_LIT, 1)
    p.fill(box(44, 14, 100, 22, 2), IRON, 1.6)
    _bar(p, "M 72,22 L 72,44 L 16,98 M 72,44 L 128,98", IRON_SHADE, 3.4, IRON_LIT, 1.6)
    p.fill("M 14,102 Q 40,88 72,92 Q 110,86 130,102 Z", SALT, 1.4)
    shape = poly([(8, 100), (136, 100), (122, 136), (22, 136)])
    with p.inside(shape, 2):
        p.fill(shape, RED)
        p.fill(box(0, 100, 150, 107), RED_LIT)
        p.fill(poly([(100, 100), (136, 100), (122, 136), (96, 136)]), "#7d322c")
        p.line("M 46,100 L 50,136 M 98,100 L 94,136", INK, 1.3)
    p.fill(box(6, 98, 138, 105, 1.4), OAK_LIT, 1.6)


def rope(p: InkPen) -> None:
    """The rope from the first mill to the second: it goes 128 down."""
    path = "M 0,6 Q 640,118 1280,134"
    p.line(path, INK, 5)
    p.line(path, IRON_LIT, 2)


def _waterline(p: InkPen, width: float, y: float, t: float, step: float) -> None:
    """The line of the water on a thing that floats. It runs to the left."""
    points = [(x, y + 2.5 * math.sin(math.tau * (x / step + t))) for x in [width * k / 36 for k in range(37)]]
    p.line("M " + " L ".join(f"{x:.2f},{q:.2f}" for x, q in points), "#e9fbf6", 2.6, .9)


def cask(p: InkPen, t: float) -> None:
    """A cask that floats on its side. Its top is 12 down."""
    keg(p)
    _waterline(p, 96, 53, t, 96)


def keg(p: InkPen) -> None:
    """The same cask on dry land. It lies on 63."""
    body = "M 12,16 Q 48,6 84,16 Q 92,36 84,56 Q 48,66 12,56 Q 4,36 12,16 Z"
    with p.inside(body, 2):
        p.fill(box(0, 0, 96, 72), OAK)
        p.fill(box(0, 8, 96, 24), OAK_LIT)
        p.fill(box(0, 46, 96, 70), OAK_SHADE)
        for y in (25, 35, 46):
            p.line(f"M 0,{y} L 96,{y}", OAK_DEEP, 1.2, .8)
        for x in (22, 68):
            p.fill(box(x, 4, x + 7, 70), IRON, 1.2)
            p.fill(box(x + 1, 12, x + 3, 40), IRON_LIT)


def sack(p: InkPen) -> None:
    p.fill("M 7,46 Q 2,28 12,16 L 18,10 L 30,10 L 36,16 Q 46,28 41,46 Z", CLOTH, 1.8)
    p.fill("M 30,12 L 36,16 Q 46,28 41,46 L 31,46 Q 36,28 30,12 Z", CLOTH_SHADE)
    p.fill("M 14,10 Q 24,-2 34,10 Q 24,15 14,10 Z", CLOTH_LIT, 1.6)
    p.line("M 14,11 Q 24,16 34,11", RED, 2.6)
    p.line("M 16,28 L 32,28 M 18,34 L 29,34", OAK_SHADE, 1.6)


def millstone(p: InkPen) -> None:
    p.fill(oval(34, 34, 31), LIME_SHADE, 2)
    p.fill(oval(32, 32, 26), LIME)
    for n in range(10):
        a = math.tau * n / 10
        p.line(f"M {32 + 9 * math.cos(a):.1f},{32 + 9 * math.sin(a):.1f} L {32 + 25 * math.cos(a + .35):.1f},{32 + 25 * math.sin(a + .35):.1f}", LIME_DEEP, 1.8)
    p.fill(oval(33, 33, 8), DARK, 1.6)


def cellar(p: InkPen) -> None:
    """The far wall of the salt cellar: limewashed brick, shelves and a lamp."""
    p.fill(box(0, 0, 768, 176), "#8e7a68")
    for n in range(12):
        p.line(f"M 0,{n * 16} L 768,{n * 16}", "#7a6758", 1.6)
        for k in range(25):
            q = k * 32 + (16 if n % 2 else 0)
            p.line(f"M {q},{n * 16} L {q},{n * 16 + 16}", "#7a6758", 1.4)
    p.fill(box(0, 0, 768, 22), "#5f4e45", opacity=.6)
    for x in (24, 264, 504, 744):
        _bar(p, f"M {x},0 L {x},176", OAK_SHADE, 13, OAK)
    _bar(p, "M 0,10 L 768,10", OAK_SHADE, 14, OAK)
    for x0 in (60, 300, 540):
        for y in (72, 124):
            p.fill(box(x0, y, x0 + 168, y + 8, 1), OAK, 1.5)
            for k in range(5):
                x = x0 + 18 + k * 33
                p.fill(box(x - 11, y - 26, x + 11, y, 3), (SALT, "#b98a62", "#7fa09a")[(k + y) % 3], 1.5)
                p.fill(box(x - 9, y - 24, x - 4, y - 4, 1), "#ffffff", opacity=.35)
                p.fill(box(x - 8, y - 30, x + 8, y - 24, 1), OAK_SHADE, 1.2)
    for x in (264, 744):
        p.glow(x, 50, 66, GLOW, .55)
        p.fill(box(x - 8, 38, x + 8, 60, 2), GLOW, 1.6)
        p.fill(box(x - 10, 33, x + 10, 39, 1), IRON, 1.4)


def raft(p: InkPen, t: float) -> None:
    """A raft of planks on casks, with a heap of salt. Its deck is 34 down."""
    for x in (34, 142):
        p.fill(oval(x, 50, 24, 13), OAK_SHADE, 1.8)
        p.fill(oval(x - 3, 46, 16, 5), OAK)
    p.fill(box(6, 34, 170, 46, 2), OAK, 2)
    p.fill(box(8, 35, 168, 38.5), OAK_LIT)
    _boards(p, 6, 35, 170, 46, 20, OAK_DEEP)
    _waterline(p, 176, 57, t, 88)


def post(p: InkPen) -> None:
    """The post at each end of the rope. The rope is at 6, its foot at 92."""
    _bar(p, "M 24,92 L 24,6", OAK_SHADE, 9, OAK, 1.8)
    _bar(p, "M 6,90 L 22,50 M 42,90 L 26,50", OAK_SHADE, 4.5, OAK)
    p.fill(oval(24, 9, 8), IRON, 1.8)
    p.fill(oval(23, 8, 3.4), IRON_LIT, 1)


def lagoon(width: int):
    """The far side of the brine, under its surface: what is behind the room
    does not show in it. The surface is 16 down: it moves, so the water of the
    room draws it, and there is no wave here."""
    def draw(p: InkPen) -> None:
        p.fill(box(0, 14, width, 128), p.fall("#7fb9b4", "#35606c", middle="#4d8790"))
        # Salt that grew on the bed.
        for n in range(width // 56):
            x, high = 20 + (n * 97) % (width - 40), 10 + (n * 13) % 20
            p.fill(poly([(x - 12, 128), (x - 5, 128 - high * .7), (x, 128 - high), (x + 7, 128 - high * .5), (x + 13, 128)]), SALT_SHADE, 1.2, .8)
            p.fill(poly([(x - 9, 128), (x - 4, 128 - high * .6), (x, 128 - high * .9), (x, 128)]), SALT, opacity=.8)
    return draw


def shaft(p: InkPen) -> None:
    """The way up from the salt cellar."""
    p.fill(box(0, 0, 80, 272), "#8e7a68")
    for n in range(18):
        p.line(f"M 0,{n * 16} L 80,{n * 16}", "#7a6758", 1.6)
        for k in range(4):
            q = k * 32 + (16 if n % 2 else 0)
            p.line(f"M {q},{n * 16} L {q},{n * 16 + 16}", "#7a6758", 1.4)
    p.fill(box(0, 150, 80, 272), "#5f4e45", opacity=.35)
    for x in (5, 75):
        _bar(p, f"M {x},0 L {x},272", OAK_SHADE, 8, OAK)


TARGETS = ink_targets({
    "frontier_mill_880": ("A tower mill", MILL_W, 880, mill(880), 2.0),
    "frontier_mill_752": ("A shorter tower mill", MILL_W, 752, mill(752), 2.0),
    "frontier_mill_ruin": ("The mill that lost", MILL_W, 560, ruin, 2.0),
    "frontier_mill_sails": ("A mill's sails", 2 * SAIL_R + 16, 2 * SAIL_R + 16, sails, 2.0),
    "frontier_mill_bare_sail": ("A sail with no cloth", 464, 68, bare_sail, 2.0),
    "frontier_mill_wheel": ("The great wheel", 2 * WHEEL_R + 40, 2 * WHEEL_R + 40, wheel, 1.5),
    "frontier_mill_wheel_stand": ("The legs of the great wheel", 352, 380, wheel_stand, 2.0),
    "frontier_mill_tub": ("A tub of the great wheel", 112, 92, tub, 2.0),
    "frontier_mill_pan": ("A pan of the ropeway", 144, 140, pan, 2.0),
    "frontier_mill_rope": ("The ropeway's rope", 1280, 140, rope, 1.5),
    "frontier_mill_cask": ("A cask adrift", 96, 72, cask, 2.0, (), (12, 110), (0, 20, 192, 104)),
    "frontier_mill_keg": ("A cask on the shore", 96, 64, keg, 2.0),
    "frontier_mill_sack": ("A sack of salt", 48, 48, sack, 2.0),
    "frontier_mill_stone": ("A millstone", 68, 68, millstone, 2.0),
    "frontier_mill_raft": ("A salt raft", 176, 68, raft, 2.0, (), (12, 110), (0, 66, 352, 62)),
    "frontier_mill_post": ("A post of the ropeway", 48, 92, post, 2.0),
    "frontier_mill_lagoon_1120": ("The west lagoon", 1120, 128, lagoon(1120), 1.5),
    "frontier_mill_lagoon_800": ("The east lagoon", 800, 128, lagoon(800), 1.5),
    "frontier_mill_shaft": ("The cellar's shaft", 80, 272, shaft, 2.0),
    "frontier_mill_cellar": ("The salt cellar", 768, 176, cellar, 2.0),
})

__all__ = ["TARGETS"]
