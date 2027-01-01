"""What lies in the ground, far from its edges: the `buried` role.

The fill of a skin repeats each 64 units, so a large mass of ground is one
pattern. The game puts these pictures in such a mass, whole and apart from
each other (`lay_buried` in the terrain skin of the game). The strip has
`VARIANTS` cells of `CELL` units side by side.

A thing in the ground is darker and flatter than the line a player walks on,
and it does not look like a pickup or a door. The ground closes round it: a
dark contact at its lower side and no outline.
"""
from __future__ import annotations

import math

from PIL import Image

from .skins import SKINS, Skin, Tile, _dot, _line, _mix, _poly

VARIANTS = 6
CELL = (80, 56)

#: Skins of soil, with roots and bones in it, and skins of rock.
SOIL = ("forest", "primeval", "hobford", "hobford_woods", "evil_forest", "ninja_village", "art_lawn", "art_umber")
ROCK = ("cave", "cove", "mine_lode", "frontier", "frontier_siding", "frontier_works")

Point = tuple[float, float]


class Colours:
    def __init__(self, skin: Skin) -> None:
        self.dark = _mix(skin.dark, (0, 0, 0), 0.2)
        self.stone = _mix(skin.base, (128, 124, 116), 0.36)
        self.stone_lit = _mix(self.stone, skin.light, 0.5)
        self.stone_shade = _mix(self.stone, skin.dark, 0.55)
        self.wood = _mix(skin.base, (150, 112, 72), 0.38)
        self.wood_lit = _mix(self.wood, skin.light, 0.5)
        self.bone = _mix(skin.base, (206, 194, 166), 0.52)
        self.bone_shade = _mix(self.bone, skin.dark, 0.45)
        self.vein = _mix(skin.base, skin.accent, 0.42)


def _fill(tile: Tile, points: list[Point], colour, opacity: float = 1.0, blur: float = 0.0) -> None:
    tile.put(tile.mask(lambda p, dx, dy: _poly(p, dx, dy, points), blur), colour, opacity)


def _stroke(tile: Tile, points: list[Point], width: float, colour, opacity: float = 1.0) -> None:
    tile.put(tile.mask(lambda p, dx, dy: _line(p, dx, dy, points, width)), colour, opacity)


def _contact(tile: Tile, points: list[Point], c: Colours) -> None:
    """The dark of the ground that closes round a thing."""
    _fill(tile, [(x + 0.4, y + 1.6) for x, y in points], c.dark, 0.62, blur=1.3)


def _faceted(tile: Tile, c: Colours, cx: float, cy: float, w: float, h: float, turn: float) -> None:
    """One stone: a broken outline, a lit upper face, a front and a dark end."""
    rng = tile.rng
    count = 9 if w > 20 else 7
    outline = []
    for i in range(count):
        angle = turn + i / count * math.tau
        reach = rng.uniform(0.84, 1.08)
        outline.append((cx + math.cos(angle) * w * 0.5 * reach, cy + math.sin(angle) * h * 0.5 * reach))
    _contact(tile, outline, c)
    _fill(tile, outline, c.stone)
    ridge = (cx + w * rng.uniform(-0.06, 0.1), cy - h * rng.uniform(0.02, 0.14))
    for a, b in zip(outline, outline[1:] + outline[:1]):
        mx, my = (a[0] + b[0]) * 0.5 - cx, (a[1] + b[1]) * 0.5 - cy
        # The light comes from the upper left.
        lit = (-mx / w - 1.7 * my / h) * 1.1
        if lit > 0:
            _fill(tile, [ridge, a, b], c.stone_lit, min(0.75, 0.25 + lit * 0.6))
        else:
            _fill(tile, [ridge, a, b], c.stone_shade, min(0.85, 0.2 - lit * 0.75))
    if w > 14:
        start = outline[rng.randrange(count)]
        mid = ((start[0] + cx) * 0.5 + rng.uniform(-2, 2), (start[1] + cy) * 0.5 + rng.uniform(-1.5, 1.5))
        _stroke(tile, [start, mid, (cx + rng.uniform(-3, 3), cy + rng.uniform(-2, 3))], 0.55, c.dark, 0.7)


def boulder(tile: Tile, c: Colours, x: float) -> None:
    rng = tile.rng
    _faceted(tile, c, x + 25, 38, 17, 11, 0.4)
    _faceted(tile, c, x + 44, 27, 45, 32, rng.uniform(0, 1))
    _faceted(tile, c, x + 64, 42, 13, 8, 1.1)
    _faceted(tile, c, x + 17, 20, 7, 5, 0.2)


def stones(tile: Tile, c: Colours, x: float) -> None:
    for cx, cy, w, h in ((14, 30, 15, 10), (30, 22, 19, 13), (47, 30, 16, 12), (62, 21, 15, 9),
                         (37, 39, 21, 11), (58, 41, 13, 8), (20, 43, 9, 6), (71, 34, 7, 5)):
        _faceted(tile, c, x + cx, cy, w, h, tile.rng.uniform(0, 1))


def slate(tile: Tile, c: Colours, x: float) -> None:
    """A tilted stack of thin beds, broken at each end."""
    rng = tile.rng
    lean = rng.choice((-0.17, 0.17))
    y = 14.0
    for i in range(6):
        thick = rng.uniform(3.4, 6.0)
        a, b = 9 + rng.uniform(0, 13), 71 - rng.uniform(0, 13)
        tilt = lambda px: (px - 40) * lean
        bed = [(x + a, y + tilt(a) + 0.6), (x + a + 4, y + tilt(a + 4)), (x + b - 3, y + tilt(b - 3)), (x + b, y + tilt(b) + 1.2),
               (x + b - 2, y + thick + tilt(b - 2)), (x + a + 2, y + thick + tilt(a + 2))]
        _contact(tile, bed, c)
        _fill(tile, bed, c.stone if i % 2 else _mix(c.stone, c.stone_shade, 0.45))
        _stroke(tile, bed[:4], 0.8, c.stone_lit, 0.75)
        crack = rng.uniform(a + 10, b - 10)
        _stroke(tile, [(x + crack, y + tilt(crack)), (x + crack + 1.5, y + thick + tilt(crack))], 0.5, c.dark, 0.7)
        y += thick + rng.uniform(0.5, 1.4)


def _taper(tile: Tile, points: list[Point], width: float, colour, opacity: float = 1.0, shift: Point = (0.0, 0.0), tip: float = 0.25) -> None:
    """A smooth limb whose width goes from `width` to `tip`."""
    path = []
    count = len(points)
    for i in range(count - 1):
        p0, p1 = points[max(i - 1, 0)], points[i]
        p2, p3 = points[i + 1], points[min(i + 2, count - 1)]
        for step in range(8):
            t = step / 8
            path.append(tuple(0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t
                                     + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)))
    path.append(points[-1])
    left, right = [], []
    for i, (px, py) in enumerate(path):
        ax, ay = path[max(i - 1, 0)]
        bx, by = path[min(i + 1, len(path) - 1)]
        length = math.hypot(bx - ax, by - ay) or 1.0
        nx, ny = -(by - ay) / length, (bx - ax) / length
        half = 0.5 * (width + (tip - width) * i / (len(path) - 1))
        left.append((px + nx * half + shift[0], py + ny * half + shift[1]))
        right.append((px - nx * half + shift[0], py - ny * half + shift[1]))
    _fill(tile, left + right[::-1], colour, opacity)


def root(tile: Tile, c: Colours, x: float) -> None:
    limbs = [
        ([(6, 12), (20, 18), (33, 17), (47, 26), (60, 27), (74, 36)], 7.2),
        ([(33, 17), (41, 28), (40, 38), (48, 47)], 3.8),
        ([(20, 18), (19, 29), (27, 37), (25, 46)], 3.2),
        ([(47, 26), (56, 19), (66, 18), (73, 13)], 2.8),
        ([(41, 28), (33, 34), (33, 42)], 1.9),
        ([(60, 27), (62, 37), (58, 44)], 2.0),
    ]
    for shift, colour, extra, opacity in (((0.5, 1.7), c.dark, 1.2, 0.6), ((0, 0), c.wood, 0.0, 1.0)):
        for points, width in limbs:
            _taper(tile, [(x + a, b) for a, b in points], width + extra, colour, opacity, shift)
    for points, width in limbs:
        _taper(tile, [(x + a, b) for a, b in points], width * 0.34, c.wood_lit, 0.7, (-width * 0.06, -width * 0.24), 0.1)
        _taper(tile, [(x + a, b) for a, b in points], width * 0.2, c.dark, 0.35, (width * 0.05, width * 0.2), 0.1)


def bones(tile: Tile, c: Colours, x: float) -> None:
    """The back and the ribs of an animal on its side, and its long skull."""
    spine = [(x + 24 + i * 5.1, 21 + 3.4 * math.sin(i * 0.36) - 0.1 * i) for i in range(10)]
    for (px, py), length in zip(spine[1:8], (13, 17, 19, 19, 17, 14, 10)):
        rib = [(px, py), (px + 3.4, py + length * 0.36), (px + 2.6, py + length * 0.74), (px - 1.4, py + length)]
        _taper(tile, rib, 2.9, c.dark, 0.55, (0.4, 1.0), 1.4)
        _taper(tile, rib, 1.9, c.bone_shade, 1.0, tip=0.7)
        _taper(tile, rib, 0.8, c.bone, 0.9, (-0.35, -0.2), 0.3)
    for i, (px, py) in enumerate(spine):
        size = 2.5 - 0.1 * i
        body = [(px - size, py - size * 0.7), (px + size * 0.8, py - size * 0.8), (px + size, py + size * 0.7), (px - size * 0.8, py + size * 0.8)]
        _contact(tile, body, c)
        _fill(tile, body, c.bone_shade)
        _fill(tile, [(a, b - 0.6) for a, b in body[:2]] + [(px + size * 0.7, py), (px - size * 0.8, py)], c.bone)
        _stroke(tile, [(px, py - size * 0.7), (px + 0.8, py - size * 1.7)], 1.0, c.bone_shade)
    skull = [(x + 21, 17.5), (x + 18, 14.8), (x + 13, 15.0), (x + 9, 18.4), (x + 4.4, 23.0), (x + 4.2, 25.4), (x + 8, 26.2), (x + 14, 25.6), (x + 19, 25.0), (x + 21.8, 21.6)]
    _contact(tile, skull, c)
    _fill(tile, skull, c.bone_shade)
    _fill(tile, [(x + 20, 17.7), (x + 17.6, 15.8), (x + 13.2, 16.0), (x + 9.4, 19.4), (x + 5.4, 23.4), (x + 12, 22.6), (x + 18.4, 21.2)], c.bone)
    tile.put(tile.mask(lambda p, dx, dy: _dot(p, dx, dy, x + 14.6, 19.6, 1.75)), c.dark, 0.9)
    _stroke(tile, [(x + 6.0, 27.4), (x + 12, 28.0), (x + 19.4, 27.0)], 1.5, c.bone_shade)


def shell(tile: Tile, c: Colours, x: float) -> None:
    """The coil of an old sea shell in its stone, and two small ones."""
    for cx, cy, reach, turns in ((x + 40, 28, 18.5, 3.1), (x + 13, 39, 6.2, 2.4), (x + 68, 17, 5.2, 2.2)):
        disc = [(cx + math.cos(a / 26 * math.tau) * reach, cy + math.sin(a / 26 * math.tau) * reach * 0.94) for a in range(26)]
        _contact(tile, disc, c)
        _fill(tile, disc, c.stone_shade)
        steps = int(turns * 30)
        coil = []
        for i in range(steps + 1):
            t = i / steps
            angle = t * turns * math.tau
            coil.append((cx + math.cos(angle) * reach * (0.94 - 0.88 * t), cy + math.sin(angle) * reach * (0.94 - 0.88 * t) * 0.94, t))
        for (ax, ay, t), (bx, by, _) in zip(coil, coil[1:]):
            _stroke(tile, [(ax, ay), (bx, by)], max(0.4, reach * 0.17 * (1 - t)), c.stone_lit, 0.62)
        for i in range(0, steps, 3):
            ax, ay, t = coil[i]
            if t > 0.72:
                break
            inner = 1 - 0.23 * (1 - t)
            _stroke(tile, [(ax, ay), (cx + (ax - cx) * inner, cy + (ay - cy) * inner)], max(0.35, reach * 0.035), c.dark, 0.5)


def vein(tile: Tile, c: Colours, x: float) -> None:
    """A crack in the rock with a dull line of ore in it."""
    main = [(5, 40), (17, 33), (28, 34), (40, 25), (53, 23), (63, 14), (75, 12)]
    arms = [([(28, 34), (35, 42), (47, 45)], 2.4), ([(40, 25), (38, 15), (45, 9)], 2.1), ([(53, 23), (62, 30), (72, 31)], 2.3)]
    limbs = [(main, 4.4), *arms]
    for points, width in limbs:
        _taper(tile, [(x + a, b) for a, b in points], width + 1.8, c.dark, 0.7, (0.3, 0.8), 0.8)
    for points, width in limbs:
        _taper(tile, [(x + a, b) for a, b in points], width, c.vein, 0.85)
        _taper(tile, [(x + a, b) for a, b in points], width * 0.34, _mix(c.vein, (255, 255, 255), 0.18), 0.55, (-0.2, -width * 0.2), 0.1)


THINGS = {**{key: (boulder, root, stones, bones, slate, shell) for key in SOIL},
          **{key: (vein, bones, shell, vein, shell, bones) for key in ROCK}}


def strip(key: str) -> Image.Image:
    skin = next(skin for skin in SKINS if skin.key == key)
    tile = Tile((CELL[0] * VARIANTS, CELL[1]), False, False, "buried", key)
    colours = Colours(skin)
    for index, thing in enumerate(THINGS[key]):
        thing(tile, colours, index * CELL[0])
    return tile.publish()


PAINTERS = {(key, "buried"): (lambda key=key: strip(key)) for key in THINGS}
