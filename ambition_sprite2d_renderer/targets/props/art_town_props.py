"""The towns of the Art dimension (`docs/planning/game/art-country.md`).

Each art has a town, and each town has its own wall, roof and colour. One
drawing makes the houses (`house`), and a style gives the materials. What a
town has only once is a drawing of its own: the cathedral, the picture house,
the letters on the hill.

A building is a climb. `WALKS` gives the top of each awning, balcony and
cornice, from the middle of the building and from its ground. The room places
a clear one-way platform on each of them
(`generators/art_country/make_specs.py`), so the numbers here are the numbers
of the play. The steps are 80 apart: one jump of the robot is 83.

A house has no door, because a door that is drawn must have a room behind it.
`portal` draws the frame for a door that the room has.

Animations: ``idle``, one frame each. No drop shadows.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, Tuple

from ._district_props import Piece, targets
from ._toon_pen import Toon, arch, blend, box, oval, path, poly, spiral, toon

PAL = {
    "stone": (206, 200, 206), "stone_light": (244, 240, 236), "trim": (130, 116, 140), "dark": (28, 22, 40),
    "glass_top": (190, 222, 240), "glass_low": (120, 150, 190), "lamp": (255, 226, 160), "wood": (124, 84, 62),
    "leaf": (84, 140, 84), "iron": (62, 58, 76), "brass": (222, 178, 84), "glaze": (236, 228, 216),
}
#: The contour, and what a shade and a light lean to: violet ink, as the
#: cast of the dimension has.
CONTOUR, COOL, WARM = (36, 22, 52), (84, 62, 140), (255, 250, 232)
GOLD, GOLD_DARK = (244, 192, 72), (176, 116, 44)
PAPER, IRON = (250, 244, 230), (84, 78, 104)
WOOD, WOOD_DARK = (162, 108, 72), (100, 62, 50)
MAGENTA, CYAN, YELLOW = (232, 62, 150), (52, 186, 222), (255, 208, 64)
LEAF, LEAF_DARK = (96, 168, 88), (48, 108, 84)
MARBLE, MARBLE_DARK = (244, 240, 236), (196, 190, 208)
GLASS = ((206, 236, 246), (150, 200, 232), (112, 152, 210))
LAMPLIT = ((255, 242, 190), (255, 206, 128), (238, 150, 110))

STOREY, STEP = 160, 80
Walk = Tuple[int, int, int]
WALKS: Dict[str, Tuple[Walk, ...]] = {}


def T(draw):
    return toon(draw, CONTOUR, COOL, WARM)


def slab(p, x0, y0, x1, y1, colour=MARBLE, r=3.0, ink=2.4):
    """A course with a rounded edge. Its top is `y0`."""
    h = y1 - y0
    p.shape(box(x0, y0, x1, y1, min(r, h / 2.2)), colour, ink, h * .22, min(2.4, h * .2))


@dataclass(frozen=True)
class Style:
    wall: tuple
    trim: tuple
    roof: tuple
    #: What the wall is made of: plaster, ashlar, brick, timber, plates.
    fabric: str = "plaster"
    #: What is over the cornice: tiles, gable, garden, pediment, saw, barrel, thatch.
    top: str = "tiles"
    window: str = "arch"
    cloth: Tuple[tuple, tuple] = (PAPER, MAGENTA)
    glass: tuple = GLASS
    shutter: tuple | None = None


STYLES = {
    # The capital: pale plaster with murals, deep blue glazed tiles, gold.
    "ultramarine": Style((246, 232, 220), (255, 250, 240), (38, 58, 172), cloth=(PAPER, (52, 84, 206)), shutter=(58, 84, 196)),
    # The garden city: whitewash under roofs that are lawns.
    "lawngreen": Style((250, 246, 226), (222, 232, 196), (124, 200, 62), top="garden", window="round", cloth=(PAPER, (236, 120, 96))),
    # The city of print: dressed stone, black windows in white frames.
    "offwhite": Style((232, 226, 208), (250, 246, 234), (104, 100, 112), "ashlar", "pediment", "sash", (PAPER, (60, 56, 72)), LAMPLIT),
    # The city of film: red brick and cream.
    "crimson": Style((186, 44, 60), (250, 226, 196), (112, 26, 52), "brick", "tiles", "sash", (PAPER, (186, 28, 56)), LAMPLIT),
    # The city of music: yellow-green plates, a roof like the teeth of a saw.
    "chartreuse": Style((196, 218, 74), (244, 248, 206), (96, 74, 150), "plates", "saw", "round", ((70, 52, 120), YELLOW), LAMPLIT),
    # The city of stone: cut out of the cliff.
    "alabaster": Style((240, 236, 236), (255, 253, 248), (196, 190, 210), "ashlar", "pediment", "arch", (PAPER, (196, 150, 110))),
    # The town of the dead and the doctors: tall, narrow, lavender.
    "sadpurple": Style((178, 156, 206), (226, 214, 238), (74, 52, 112), "plaster", "gable", "lancet", ((214, 200, 232), (92, 66, 138)), LAMPLIT, (92, 72, 138)),
    # The town in the wood: dark frames, ochre panels, shingles.
    "umber": Style((222, 186, 132), (104, 66, 46), (122, 76, 50), "timber", "gable", "sash", (PAPER, (150, 84, 48)), LAMPLIT, (96, 110, 72)),
    # The farms: warm stone under straw.
    "orchard": Style((250, 222, 150), (232, 176, 84), (222, 158, 58), "plaster", "thatch", "sash", (PAPER, (86, 132, 190)), GLASS, (74, 126, 178)),
}


# ---------------------------------------------------------------- the parts


def _fabric(p, s: Style, x0, y0, x1, y1, tag):
    """The marks of the wall. They are few: the eye does the rest."""
    rng, tone = random.Random(str(tag)), blend(s.wall, COOL, .3)
    if s.fabric == "plaster":
        for _ in range(int((x1 - x0) * (y1 - y0) / 22000) + 1):
            x, y = rng.uniform(x0 + 20, x1 - 50), rng.uniform(y0 + 20, y1 - 30)
            p.fill(path([(x, y), (x + 20, y - 7), (x + 34, y + 5), (x + 17, y + 15), (x - 4, y + 12)], True), blend(s.wall, COOL, .14))
    elif s.fabric == "brick":
        for y in range(int(y0) + 10, int(y1), 10):
            x = x0 + rng.uniform(0, 60)
            while x < x1:
                w = rng.uniform(18, 54)
                p.line(f"M {x:.0f},{y} h {w:.0f}", 1.3, tone, .7)
                if rng.random() < .5:
                    p.line(f"M {x + w / 2:.0f},{y} v -9", 1.3, tone, .7)
                x += w + rng.uniform(20, 80)
    elif s.fabric == "ashlar":
        for y in range(int(y0) + 32, int(y1), 32):
            p.line(f"M {x0},{y} H {x1}", 1.5, tone, .5)
            x = x0 + (18 if (y // 32) % 2 else 50)
            while x < x1:
                p.line(f"M {x},{y} v -32", 1.5, tone, .5)
                x += 64
    elif s.fabric == "plates":
        for x in range(int(x0) + 64, int(x1) - 20, 64):
            p.line(f"M {x},{y0} V {y1}", 1.6, tone, .7)
        for y in range(int(y0) + 80, int(y1), 80):
            p.line(f"M {x0},{y} H {x1}", 1.6, tone, .7)
            for x in range(int(x0) + 10, int(x1), 32):
                p.fill(oval(x, y - 6, 1.8), tone)
    elif s.fabric == "timber":
        for x in range(int(x0), int(x1) + 1, 80):
            p.shape(box(x - 6, y0, x + 6, y1), s.trim, 1.8, 2.5, 1)
        for y in range(int(y0), int(y1), STOREY):
            p.shape(box(x0, y, x1, y + 12), s.trim, 1.8, 2.5, 1)
            for x in range(int(x0) + 6, int(x1) - 60, 160):
                p.shape(poly([(x, y + 84), (x, y + 72), (x + 68, y + 12), (x + 68, y + 24)]), s.trim, 1.8, 0, 0)


def _window(p, s: Style, x, top, w, h, flowers=False):
    a, b, low, f = x - w / 2, x + w / 2, top + h, 6
    if s.window == "round" and w >= 40:
        r = w / 2
        p.shape(oval(x, top + h / 2, r + f), s.trim, 2.4, 3, 2)
        p.shape(oval(x, top + h / 2, r), p.fall(*s.glass), 2, 0, 0, lambda: _shine(p, a, top, b, low))
        p.line(f"M {x},{top + h / 2 - r} v {2 * r} M {a},{top + h / 2} h {w}", 2.4)
        return
    if s.window in ("arch", "round"):
        outer, inner = arch(a - f, b + f, top + w / 2, low, w / 2 + f), arch(a, b, top + w / 2, low, w / 2)
    elif s.window == "lancet":
        point = lambda q, lift: f"M {a - q},{low} V {top + w * .7} Q {a - q},{top + w * .2} {x},{top - lift} Q {b + q},{top + w * .2} {b + q},{top + w * .7} V {low} Z"
        outer, inner = point(f, f + 6), point(0, 0)
    else:
        outer, inner = box(a - f, top - f, b + f, low, 2), box(a, top, b, low, 1)
    p.shape(outer, s.trim, 2.4, 3, 2)
    p.shape(inner, p.fall(*s.glass), 2, 0, 0, lambda: _shine(p, a, top, b, low))
    p.line(f"M {x},{top + 2} V {low} M {a},{top + h * .5} H {b}", 2.2)
    slab(p, a - f - 4, low - 2, b + f + 4, low + 7, s.trim, 3, 2.2)
    if s.shutter and s.window != "lancet":
        for side in (-1, 1):
            c = x + side * (w / 2 + f + 11)
            p.shape(box(c - 9, top - 2, c + 9, low, 2), s.shutter, 2, 2.4, 1.2,
                    lambda c=c: [p.line(f"M {c - 5},{y} h 10", 1.8, blend(s.shutter, CONTOUR, .5)) for y in range(int(top + 8), int(low - 4), 9)])
    if flowers:
        rng = random.Random(f"{x}{top}")
        p.puffs([(a + (i + .5) * w / 6, low - 6 + rng.uniform(-2, 2), rng.uniform(6, 8.5)) for i in range(6)], LEAF, 1.8, 0)
        for i in range(5):
            p.shape(oval(a + (i + .8) * w / 6, low - 9 + (i % 2) * 5, 3.4), s.cloth[1], 1.3, .6, .6)


def _shine(p, a, top, b, low):
    w, h = b - a, low - top
    p.fill(poly([(a, low), (a, low - h * .34), (b, top + h * .06), (b, top + h * .32), (a + w * .24, low)]), WARM, .42)


def _awning(p, x0, x1, y, cloth, drop=26):
    """A striped awning on a gold rail. Its top is the walk line `y`."""
    n = max(3, round((x1 - x0) / 20))
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * w
        p.shape(f"M {a},{y + 4} h {w} v {drop} a {w / 2},{w / 2.4} 0 0 1 {-w},0 Z", cloth[i % 2], 1.9, 2, 0)
    slab(p, x0 - 4, y, x1 + 4, y + 9, GOLD, 3, 2.2)


def _awning_window(p, s: Style, x0, x1, top, low):
    """The opening that an awning shades: a shop window in a wall, or the glass
    doors of a balcony. It is as wide as the cloth, and its head is under it."""
    f = 5
    p.shape(box(x0 - f, top - f, x1 + f, low, 2), s.trim, 2.4, 3, 2)
    p.shape(box(x0, top, x1, low, 1), p.fall(*s.glass), 2, 0, 0, lambda: _shine(p, x0, top, x1, low))
    n = max(2, round((x1 - x0) / 34))
    for i in range(1, n):
        x = x0 + i * (x1 - x0) / n
        p.line(f"M {x},{top} V {low}", 2.2)
    slab(p, x0 - f - 3, low - 3, x1 + f + 3, low + 5, s.trim, 3, 2.2)


def _balcony(p, x0, x1, y, s: Style):
    """A balcony: a slab on brackets. Its top is the walk line `y`. The rail
    is on the wall behind, so that it does not hide a body."""
    for x in range(int(x0) + 10, int(x1), 26):
        p.line(f"M {x},{y} v -30", 2.4, blend(IRON, s.roof, .3))
        p.line(spiral(x + 8, y - 12, 5, 1.2), 1.5, blend(IRON, s.roof, .3))
    p.line(f"M {x0 + 2},{y - 31} H {x1 - 2}", 4.2)
    p.line(f"M {x0 + 2},{y - 31} H {x1 - 2}", 1.8, GOLD)
    for x in (x0 + 16, x1 - 16):
        p.shape(f"M {x - 7},{y + 10} h 14 v 8 q -3,14 -14,16 Z", s.trim, 2, 2, 1)
    slab(p, x0, y, x1, y + 13, s.trim, 4, 2.6)


def _mural(p, x0, y0, x1, y1, tag):
    """A picture on the wall, in the three pigments and what they mix to."""
    rng = random.Random(f"mural {tag}")
    w, h = x1 - x0, y1 - y0
    tones = [MAGENTA, CYAN, YELLOW, (250, 128, 72), (116, 74, 196), (70, 178, 120)]
    rng.shuffle(tones)
    def paint():
        p.fill(box(x0, y0, x1, y1), tones[0])
        for k in range(1, 5):
            y = y0 + h * (k * .2 + rng.uniform(-.05, .05))
            a, b = rng.uniform(-.14, .14) * h, rng.uniform(-.14, .14) * h
            p.fill(f"M {x0},{y} C {x0 + w * .3},{y + a} {x0 + w * .6},{y + b} {x1},{y - a} V {y1} H {x0} Z", tones[k])
        cx, cy, r = x0 + w * rng.uniform(.3, .7), y0 + h * rng.uniform(.26, .42), min(w, h) * .2
        p.shape(oval(cx, cy, r), tones[5], 2.2, r * .18, r * .1)
        p.line(spiral(cx, cy, r * .66, 1.9), 2.6, PAPER)
        for _ in range(7):
            x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
            p.fill(oval(x, y, rng.uniform(2, 5)), PAPER, .9)
    p.shape(box(x0, y0, x1, y1, 2), tones[0], 2.2, 0, 0, paint)


def _scales(p, roof, x0, x1, y0, y1, colour, row=14, wide=18):
    def tiles():
        for j, y in enumerate(range(int(y0), int(y1), row)):
            for i, x in enumerate(range(int(x0) + (j % 2) * wide // 2, int(x1), wide)):
                p.line(f"M {x},{y} a {wide / 2},{wide / 2} 0 0 0 {wide},0", 1.6, blend(colour, CONTOUR, .45))
                if (i * 7 + j * 5) % 11 == 0:
                    p.fill(oval(x + wide / 2, y + 1, wide * .28, wide * .24), blend(colour, WARM, .34))
    p.shape(roof, colour, 3, 8, 3, tiles)


def _roof(p, s: Style, half, y, tag):
    """What is over the cornice at `y`. It is behind a body on the cornice."""
    e = half + 12
    if s.top == "tiles":
        up, flat = 74, half * .62
        p.shape(box(flat * .5, y - up - 34, flat * .5 + 30, y - 30, 2), blend(s.wall, s.roof, .25), 2.4, 6, 2)
        slab(p, flat * .5 - 5, y - up - 40, flat * .5 + 35, y - up - 28, s.trim, 3, 2.2)
        _scales(p, f"M {-e},{y + 2} C {-e + 26},{y - 20} {-flat - 20},{y - up + 14} {-flat},{y - up} H {flat} C {flat + 20},{y - up + 14} {e - 26},{y - 20} {e},{y + 2} Z",
                -e, e, y - up + 12, y, s.roof)
        slab(p, -flat - 5, y - up - 6, flat + 5, y - up + 5, GOLD, 4, 2.2)
        for x in (-flat, flat):
            p.shape(oval(x, y - up - 13, 7), GOLD, 2, 2, 1.2)
    elif s.top in ("gable", "thatch"):
        up = half * (1.12 if s.top == "gable" else .72)
        wall = poly([(-half + 8, y + 2), (0, y - up), (half - 8, y + 2)])
        p.shape(wall, s.wall, 2.8, 8, 0, lambda: _fabric(p, s, -half, y - up, half, y, (tag, "gable")) if s.fabric != "timber" else None)
        _window(p, s, 0, y - up * .56, 30, up * .34)
        for side in (-1, 1):
            q = lambda x, yy: (side * x, yy)
            edge = [q(0, y - up - 22), q(e + 10, y - 2), q(e + 2, y + 12), q(0, y - up + 8)]
            if s.top == "thatch":
                edge = [q(0, y - up - 30), q(e * .5, y - up * .56 - 24), q(e + 14, y), q(e + 4, y + 16), q(0, y - up + 12)]
            p.shape(poly(edge), s.roof, 3, (4 * side if side > 0 else -4, 3), 2.4,
                    lambda side=side: [p.line(f"M {side * t * (e + 8)},{y - up - 22 + t * (up + 20)} l {side * -4},26", 1.6, blend(s.roof, CONTOUR, .45)) for t in [k / 14 for k in range(1, 14)]])
        p.shape(oval(0, y - up - 24, 7), s.trim if s.top == "thatch" else GOLD, 2.2, 2, 1.2)
    elif s.top == "garden":
        rng = random.Random(f"garden {tag}")
        p.puffs([(x, y - 20 + rng.uniform(-8, 4), rng.uniform(16, 26)) for x in range(-half + 24, half - 16, 27)], LEAF_DARK, 2.4, 1.4)
        p.puffs([(x, y - 6, rng.uniform(9, 13)) for x in range(-half + 12, half - 6, 17)], s.roof, 2.2, 1.0)
        for i, x in enumerate(range(-half + 26, half - 16, 34)):
            c = (MAGENTA, YELLOW, PAPER, (250, 128, 72))[i % 4]
            p.line(f"M {x},{y} q 3,-14 0,-26", 2, LEAF_DARK)
            for k in range(5):
                a = k * 1.2566 + i
                p.shape(oval(x + math.cos(a) * 5, y - 30 + math.sin(a) * 5, 3.6), c, 1.2, 0, 0)
            p.shape(oval(x, y - 30, 2.8), GOLD, 1, 0, 0)
    elif s.top == "pediment":
        up = min(86, half * .42)
        p.shape(poly([(-half - 4, y), (0, y - up), (half + 4, y)]), s.trim, 3, 7, 3)
        p.shape(poly([(-half + 38, y - 8), (0, y - up + 15), (half - 38, y - 8)]), blend(s.wall, COOL, .28), 2, 0, 0)
        p.shape(oval(0, y - up * .42, up * .2), GOLD, 2.2, 3, 1.6)
    elif s.top == "saw":
        n = max(2, round(half / 72))
        w = 2 * half / n
        for i in range(n):
            a = -half + i * w
            p.shape(poly([(a, y + 2), (a, y - 78), (a + w, y + 2)]), s.roof, 2.8, 6, 2.4)
            p.shape(poly([(a + 9, y - 8), (a + 9, y - 58), (a + w * .62, y - 8)]), p.fall(*s.glass), 2, 0, 0)
            p.line(f"M {a + w * .26},{y - 8} V {y - 45} M {a + w * .44},{y - 8} V {y - 28}", 2)
    elif s.top == "barrel":
        p.shape(f"M {-half - 4},{y + 2} C {-half * .8},{y - 128} {half * .8},{y - 128} {half + 4},{y + 2} Z", s.roof, 3, 12, 4,
                lambda: [p.line(f"M {x},{y} Q {x * .86},{y - 70} {x * .7},{y - 120}", 2, blend(s.roof, CONTOUR, .4)) for x in range(-half + 30, half, 44)])


@dataclass(frozen=True)
class House:
    #: A name in `STYLES`, or a style of another city (`goodhart_props.py`).
    style: str | Style
    half: int
    floors: int
    #: -1: the low step is on the left; 1: on the right.
    side: int = -1
    #: Where the ground floor has the frame of a door that the room has.
    portal: int | None = None
    mural: bool = False
    #: A board for the name, which the room writes.
    board: bool = False
    top: str | None = None

    @property
    def look(self) -> Style:
        return STYLES[self.style] if isinstance(self.style, str) else self.style

    @property
    def height(self) -> int:
        return self.floors * STOREY

    def walks(self) -> Tuple[Walk, ...]:
        """Awnings at each odd step, balconies at each floor, the cornice."""
        h, s, out = self.half, self.side, []
        wide = lambda a, b: (min(a, b) // 16 * 16, -(-max(a, b) // 16) * 16)
        for i in range(1, self.floors * 2):
            turn = s if (i // 2) % 2 == 0 else -s
            # An awning on the ground floor starts beside the frame of the door.
            near = max(h * .30, 48) if i == 1 and self.portal is not None else h * .30
            a, b = wide(turn * (h + 16), turn * near) if i % 2 else wide(turn * (h + 16), turn * 16)
            out.append((a, b, i * STEP))
        return (*out, (-h - 16, h + 16, self.height))


def portal(p, x, s: Style):
    """The frame of the way in. The game draws the door in it."""
    p.shape(arch(x - 44, x + 44, -92, 0, 44), s.trim, 2.8, 5, 2.4)
    p.shape(arch(x - 31, x + 31, -88, 0, 31), blend(s.roof, CONTOUR, .7), 2.4, 0, 0)
    p.shape(poly([(x - 9, -144), (x + 9, -144), (x + 6, -120), (x - 6, -120)]), GOLD, 2.2, 3, 1.6)


def house(p, name, w: House):
    s, h, top = w.look, w.half, -w.height
    if w.top:
        s = Style(**{**s.__dict__, "top": w.top})
    _roof(p, s, h, top, name)
    p.shape(box(-h, top + 4, h, -2, 2), s.wall, 3, 11, 3, lambda: _fabric(p, s, -h, top + 4, h, 0, name))
    walks = w.walks()
    # The awning of each floor, as far as the wall goes.
    shaded = [(max(a, -h) + 12, min(b, h) - 12) for a, b, y in walks[:-1] if (y // STEP) % 2]
    # The mural is on the wall that the awning of the top floor leaves free.
    a, b = shaded[-1]
    m0, m1 = (max(-h * .46, b + 24), h * .6) if a + b < 0 else (-h * .6, min(h * .46, a - 24))
    for k in range(w.floors):
        ground, lintel = -k * STOREY, -(k + 1) * STOREY
        # The windows keep clear of the door and of the mural.
        n = max(2, round(h / 62))
        for i in range(n):
            x = -h + (i + .5) * 2 * h / n
            if k == 0 and w.portal is not None and abs(x - w.portal) < 84:
                continue
            wide = min(66, 1.3 * h / n) if k == 0 else min(46, h / n)
            # An awning has a window of its own, so that the cloth is over it.
            a, b = shaded[k]
            if x + wide / 2 + 8 > a and x - wide / 2 - 8 < b:
                continue
            if w.mural and k == w.floors - 1 and x + wide / 2 + 12 > m0 and x - wide / 2 - 12 < m1:
                continue
            if k == 0:
                _window(p, s, x, ground - 112, wide, 78)
            else:
                _window(p, s, x, lintel + 46, wide, 72, flowers=(i + k) % 2 == 0)
        if k:
            slab(p, -h - 5, ground - 1, h + 5, ground + 11, s.trim, 4, 2.4)
    if w.mural:
        _mural(p, m0, top + 30, m1, top + STOREY - 22, name)
    for k, (a, b) in enumerate(shaded):
        _awning_window(p, s, a, b, -k * STOREY - STEP + 8, -k * STOREY - (4 if k else 22))
    slab(p, -h - 7, -17, h + 7, 0, blend(s.trim, COOL, .12), 3, 2.6)
    if w.portal is not None:
        portal(p, w.portal, s)
    if w.board:
        # The first balcony is on the other side.
        (a, b), y = sorted((w.side * 18, w.side * (h - 6))), -STOREY + 2
        p.shape(box(a, y, b, y + 30, 4), GOLD, 2.4, 2, 1.2)
        p.shape(box(a + 4, y + 4, b - 4, y + 26, 2), blend(s.roof, CONTOUR, .5), 1.4, 0, 0)
    for a, b, y in walks[:-1]:
        if (y // STEP) % 2:
            _awning(p, a + 4, b - 4, -y, s.cloth, 16)
        else:
            _balcony(p, a, b, -y, s)
    for x in range(-h + 2, h - 8, 24):
        p.shape(box(x, top + 16, x + 12, top + 27, 2), s.trim, 1.6, 2.6, 1)
    slab(p, -h - 16, top, h + 16, top + 18, s.trim, 6, 3)


# ---------------------------------------------------------------- what a town has once


def soundstage(p):
    """A sound stage: a shed with a round roof. A gantry goes up one side."""
    s = STYLES["crimson"]
    _roof(p, Style(**{**s.__dict__, "top": "barrel", "roof": (226, 200, 176)}), 232, -240, "stage")
    p.shape(box(-232, -238, 232, -2, 2), (236, 214, 190), 3, 12, 3, lambda: [p.line(f"M {x},-240 V 0", 1.8, (190, 160, 150)) for x in range(-208, 232, 26)])
    p.shape(box(-96, -176, 96, -2, 2), (168, 40, 58), 2.8, 8, 2.4, lambda: [p.line(f"M -96,{y} H 96", 2, (110, 24, 46)) for y in range(-156, 0, 20)])
    p.shape(oval(-164, -150, 34), PAPER, 2.6, 4, 2)
    p.line("M -176,-132 V -168 L -152,-150 Z", 5, (168, 40, 58))
    _balcony(p, -256, -112, -80, s)
    _balcony(p, 112, 256, -160, s)
    slab(p, -248, -240, 248, -224, s.trim, 5, 3)


#: The front of the museum: the columns of its porch, and the top of its stair.
MUSEUM_HALF, MUSEUM_HIGH, PORCH = 272, 320, (-216, -136, 136, 216)


def museum_front(p):
    """The public door of the Museum of Superseded Things. One of its columns is
    a newer version of the others, and the frieze has a place for a name."""
    s, h, top = Style((236, 228, 222), MARBLE, (38, 58, 172), "ashlar", "pediment", "arch"), MUSEUM_HALF, -MUSEUM_HIGH
    _roof(p, s, h, top, "museum")
    p.shape(box(-h, top, h, -2, 2), s.wall, 3, 12, 3, lambda: _fabric(p, s, -h, top, h, 0, "museum"))
    for x in (-176, 176):
        _window(p, s, x, -226, 54, 120)
    for x in (-84, 0, 84):
        _window(p, s, x, -236, 40, 62)
    portal(p, 0, s)
    for n, x in enumerate(PORCH):
        new = n == 2
        p.shape(box(x - 17, -252, x + 17, -22, 1), GOLD if new else MARBLE, 2.6, 8, 3,
                lambda x=x, new=new: [p.line(f"M {x + d},-250 V -24", 1.6, blend(GOLD_DARK if new else MARBLE_DARK, COOL, .25)) for d in (-8, 0, 8)])
        slab(p, x - 25, -262, x + 25, -248, s.trim, 3, 2.4), slab(p, x - 25, -30, x + 25, -17, s.trim, 3, 2.4)
    slab(p, -h - 8, -294, h + 8, -260, s.trim, 4, 2.8)
    p.shape(box(-226, -288, 226, -266, 2), blend(s.roof, CONTOUR, .4), 1.6, 0, 0)
    slab(p, -h - 12, -17, h + 12, 0, blend(s.trim, COOL, .12), 3, 2.6)
    for x in range(-h + 2, h - 8, 24):
        p.shape(box(x, top + 16, x + 12, top + 25, 2), s.trim, 1.6, 2.6, 1)
    slab(p, -h - 16, top, h + 16, top + 18, s.trim, 6, 3)


def picture_house(p):
    """The front of the Picture Palace: a marquee, a tower of light bulbs."""
    s = STYLES["crimson"]
    p.shape(box(-208, -400, 208, -2, 2), s.wall, 3, 12, 3, lambda: _fabric(p, s, -208, -400, 208, 0, "palace"))
    p.shape(f"M -60,-398 V -560 Q 0,-640 60,-560 V -398 Z", s.trim, 3, 9, 3)
    p.shape(f"M -40,-410 V -548 Q 0,-604 40,-548 V -410 Z", (112, 26, 52), 2.4, 5, 0)
    for k in range(5):
        for side in (-1, 1):
            p.shape(oval(side * 50, -424 - k * 30, 5), YELLOW, 1.8, 1.2, 1)
    p.shape(oval(0, -500, 24), GOLD, 2.4, 4, 2)
    p.fill(poly([(math.sin(i * math.pi / 5) * (20 if i % 2 == 0 else 8), -500 - math.cos(i * math.pi / 5) * (20 if i % 2 == 0 else 8)) for i in range(10)]), (168, 30, 56))
    for side in (-1, 1):
        for y in (-366, -286):
            _window(p, s, side * 136, y, 46, 54)
    p.shape(box(-180, -128, -116, -36, 2), GOLD, 2.4, 2, 1.2)
    _mural(p, -175, -123, -121, -41, "poster -1")
    portal(p, 0, s)
    # The ticket window, under its awning.
    _awning_window(p, s, 136, 196, -72, -22)
    # The marquee. The room writes on it.
    p.shape(box(-176, -240, 176, -168, 4), (112, 26, 52), 3, 5, 2)
    p.shape(box(-164, -228, 164, -180, 3), PAPER, 2, 0, 0)
    for x in range(-168, 170, 24):
        p.shape(oval(x, -174, 4.4), YELLOW, 1.6, 1, 1)
    slab(p, -192, -240, 192, -226, GOLD, 5, 2.8)
    _balcony(p, -224, -128, -160, s)
    _awning(p, 124, 220, -80, s.cloth, 16)
    _balcony(p, 64, 224, -320, s)
    slab(p, -224, -400, 224, -382, s.trim, 6, 3)
    slab(p, -215, -17, 215, 0, s.trim, 3, 2.6)


def _tower(p, x, foot, top, w, colour, tag, finished=True):
    """A tower of the cathedral: the curve of a hanging chain, upside down,
    with many small windows."""
    rng, h = random.Random(f"tower {tag}"), foot - top
    d = f"M {x - w},{foot} C {x - w * .96},{foot - h * .6} {x - w * .46},{top + h * .1} {x},{top} C {x + w * .46},{top + h * .1} {x + w * .96},{foot - h * .6} {x + w},{foot} Z"
    def holes():
        for k in range(int(h / 34)):
            y = foot - 26 - k * 34
            span = w * (1 - ((foot - y) / h) ** 2.1) * .74
            for j in range(-3, 4):
                q = x + j * 17 + (k % 2) * 8
                if abs(q - x) < span:
                    p.fill(oval(q, y, 3.6, 8), blend(colour, CONTOUR, .62))
                    p.fill(oval(q - 1, y - 11, 2.2), rng.choice([MAGENTA, CYAN, YELLOW, GOLD]))
    if finished:
        p.shape(d, colour, 3, w * .26, 3, holes)
        p.line(f"M {x},{top} v -20", 4)
        for a, c in ((0, GOLD), (1.57, MAGENTA), (3.14, CYAN), (4.71, YELLOW)):
            p.shape(oval(x + math.cos(a) * 9, top - 28 + math.sin(a) * 9, 7), c, 2, 1.6, 1)
    else:
        cut = top + h * .36
        p.within(box(x - w - 20, cut, x + w + 20, foot + 20), lambda: p.shape(d, colour, 3, w * .26, 3, holes))
        p.line(f"M {x - w * .6},{cut} l 10,-9 8,7 12,-12 10,10 12,-5 9,9 11,-7", 3)


CATHEDRAL_WALKS = ((-336, -192, 80), (-240, -80, 160), (96, 256, 240), (-64, 112, 320), (-256, -96, 400), (-112, 48, 480), (80, 288, 400), (160, 304, 560))


def cathedral(p):
    """The cathedral of the God of Small Things. It is as large as it is
    because it has so many small parts. One tower is not finished."""
    STONE = (240, 220, 196)
    _tower(p, -150, -60, -690, 62, blend(STONE, COOL, .12), "a")
    _tower(p, 128, -60, -760, 64, blend(STONE, COOL, .12), "b")
    _tower(p, -248, -20, -560, 64, STONE, "c")
    _tower(p, 236, -20, -820, 70, STONE, "d", finished=False)
    _tower(p, -8, -20, -840, 92, STONE, "e")
    p.shape("M -330,0 C -320,-150 -250,-210 -170,-214 C -120,-300 110,-300 160,-214 C 250,-210 320,-150 330,0 Z", STONE, 3.2, 14, 4)
    for x, w, h in ((-214, 58, 128), (0, 108, 190), (214, 58, 128)):
        p.shape(f"M {x - w},0 Q {x - w * .8},{-h} {x},{-h - 20} Q {x + w * .8},{-h} {x + w},0 Z", blend(STONE, WARM, .5), 2.8, 6, 2.4)
        p.shape(f"M {x - w * .7},0 Q {x - w * .56},{-h * .86} {x},{-h} Q {x + w * .56},{-h * .86} {x + w * .7},0 Z", blend((92, 62, 120), CONTOUR, .3), 2.2, 0, 0,
                # The side ways are boarded up until the work is done.
                lambda x=x, w=w, h=h: x and [p.shape(box(x - w, -y - 15, x + w, -y, 1), WOOD, 2, 2.4, 1.2) for y in range(6, int(h * .8), 22)])
    # The rose window: one small circle for each worker.
    p.shape(oval(0, -250, 42), GOLD, 2.8, 4, 2)
    for r, n in ((32, 14), (19, 8)):
        for i in range(n):
            a = i * math.tau / n
            p.shape(oval(math.cos(a) * r, -250 + math.sin(a) * r, 6), (MAGENTA, CYAN, YELLOW, (116, 74, 196))[i % 4], 1.4, 0, 1)
    p.shape(oval(0, -250, 8), PAPER, 1.6, 1, 1)
    for a, b, y in CATHEDRAL_WALKS:
        for x in (a + 12, (a + b) / 2, b - 12):
            p.line(f"M {x},{-y} v {min(y, 80)}", 5)
            p.line(f"M {x},{-y} v {min(y, 80)}", 2.2, WOOD)
        p.line(f"M {a + 12},{-y + 74} L {(a + b) / 2},{-y + 10} L {b - 12},{-y + 74}", 4)
        p.line(f"M {a + 12},{-y + 74} L {(a + b) / 2},{-y + 10} L {b - 12},{-y + 74}", 1.7, WOOD)
        slab(p, a, -y, b, -y + 11, WOOD, 2, 2.4)


_STROKES = {
    "C": "M 62,-96 C 50,-122 12,-120 10,-64 C 8,-8 50,-6 64,-32", "R": "M 14,-4 V -118 H 40 C 72,-116 70,-64 38,-62 H 14 M 38,-62 L 66,-4",
    "I": "M 36,-4 V -118", "M": "M 8,-4 V -118 L 38,-52 L 68,-118 V -4", "S": "M 62,-98 C 50,-122 12,-120 14,-90 C 16,-56 64,-70 62,-34 C 58,0 18,-2 8,-28",
    "O": "M 38,-116 C 2,-116 2,-6 38,-6 C 74,-6 74,-116 38,-116 Z", "N": "M 10,-4 V -118 L 64,-4 V -118",
}


def hill_letters(p):
    """The name of the town on its hill, in white boards on posts. A walk goes
    along the top of each letter."""
    for i, letter in enumerate("CRIMSON"):
        x = -385 + i * 110
        for dx in (18, 58):
            p.line(f"M {x + dx},0 V -92", 7)
            p.line(f"M {x + dx},0 V -92", 3.4, WOOD)
        p.out.append(f'<g transform="translate({x},-36)">')
        p.line(_STROKES[letter], 29)
        p.line(_STROKES[letter], 23, MARBLE_DARK)
        p.line(_STROKES[letter], 15, PAPER)
        p.out.append("</g>")
        slab(p, x - 6, -160, x + 86, -149, PAPER, 3, 2.2)


def marble_blocks(p):
    """Blocks from the quarry, with the marks of the drills."""
    for x0, y0, x1, y1 in ((-120, -64, -8, 0), (4, -48, 116, 0), (-84, -112, 28, -64)):
        p.shape(box(x0, y0, x1, y1, 3), MARBLE, 2.8, 9, 3, lambda a=x0, b=x1, t=y0: [
            p.line(f"M {x},{t} v 13", 2.2, MARBLE_DARK) for x in range(a + 12, b - 6, 15)])
        p.line(f"M {x0 + 16},{y1 - 14} q 24,-14 44,-4 t 36,-8", 1.7, (186, 180, 204))


def begun_statue(p):
    """A figure that is only half out of its block."""
    p.shape(box(-52, -148, 52, 0, 3), MARBLE, 2.8, 12, 3, lambda: [p.line(f"M {x},-148 v 16", 2, MARBLE_DARK) for x in range(-42, 50, 14)])
    p.shape("M -40,-140 C -46,-196 -30,-206 -22,-212 C -34,-250 30,-256 24,-212 C 40,-204 44,-176 38,-140 C 14,-128 -16,-128 -40,-140 Z", blend(MARBLE, WARM, .5), 2.8, 10, 3)
    p.line("M -30,-176 Q -8,-160 14,-172 M -30,-176 q 2,20 10,34", 2)


def tree(kind):
    """A tree that somebody painted: its crown is strokes of the brush."""
    crown, trunk, tall = {
        "blossom": ((250, 168, 192), (150, 98, 96), 250), "apple": ((112, 178, 78), (140, 96, 66), 220),
        "gold": ((246, 190, 62), (140, 92, 60), 240), "purple": ((150, 110, 196), (92, 70, 104), 280), "umber": ((150, 102, 58), (92, 62, 48), 330),
        "sap": ((66, 124, 58), (78, 60, 48), 400),
    }[kind]
    def draw(p):
        rng, r = random.Random(f"tree {kind}"), tall * .18
        mid = -tall + r * 1.6
        p.shape(f"M -17,0 C -9,{mid * .4} -12,{mid * .7} -8,{mid} L 9,{mid} C 11,{mid * .7} 8,{mid * .4} 19,0 Z", trunk, 2.8, 6, 2)
        for s, y in ((-1, .62), (1, .74)):
            p.line(f"M 0,{mid * y * .8} q {s * 20},-10 {s * r * 1.1},{mid * .24}", 9)
            p.line(f"M 0,{mid * y * .8} q {s * 20},-10 {s * r * 1.1},{mid * .24}", 4.4, trunk)
        n = round(tall / 11)
        spots = [(math.cos(k * 2.4) * r * 1.35 * math.sqrt(k / n), mid + math.sin(k * 2.4) * r * 1.05 * math.sqrt(k / n), r * rng.uniform(.34, .5)) for k in range(n)]
        p.puffs(spots, crown, 2.8, 1.8, .22)
        for _ in range(16):
            a, q = rng.uniform(0, math.tau), rng.uniform(.1, 1.1)
            x, y = math.cos(a) * r * q * 1.2, mid + math.sin(a) * r * q * .9
            p.line(f"M {x:.0f},{y:.0f} q 7,-7 15,-3", 3.4, blend(crown, WARM, rng.uniform(.2, .6)))
        if kind == "apple":
            for k in range(9):
                p.shape(oval(math.cos(k * 2.1) * r * 1.1, mid + math.sin(k * 2.9) * r * .9, 6), (226, 62, 62), 1.8, 1.6, 1.2)
    return draw


def cypress(p):
    """A cypress, as a flame would be if it was green and stood still."""
    p.shape(box(-7, -40, 7, 0, 2), WOOD_DARK, 2.4, 3, 1)
    p.shape("M 0,-330 C 14,-270 46,-180 42,-90 C 40,-40 26,-22 0,-20 C -28,-22 -42,-44 -42,-92 C -44,-180 -18,-260 0,-330 Z", (52, 104, 84), 3, 11, 3,
            lambda: [p.line(f"M {x},{y} c 10,-26 -8,-40 4,-70", 3, c) for x, y, c in ((-24, -50, (90, 150, 96)), (-6, -110, (90, 150, 96)), (12, -60, (34, 76, 78)), (18, -130, (34, 76, 78)), (-14, -170, (120, 176, 96)), (0, -220, (90, 150, 96)))])


def wheat(p):
    """A strip of a field. Its two ends meet."""
    rng = random.Random("wheat")
    for row, tone in ((0, (206, 146, 52)), (1, (238, 184, 70)), (2, (252, 210, 100))):
        for i in range(32):
            x = -124 + i * 8 + row * 3
            h, lean = rng.uniform(44, 62) - row * 9, rng.uniform(-5, 7)
            p.line(f"M {x},0 q {lean * .3:.1f},{-h * .6:.1f} {lean:.1f},{-h:.1f}", 4)
            p.line(f"M {x},0 q {lean * .3:.1f},{-h * .6:.1f} {lean:.1f},{-h:.1f}", 2, tone)
            p.shape(oval(x + lean, -h - 6, 3.6, 8.5), tone, 1.5, 1, .8)


def sunflowers(p):
    for x, h, r in ((-46, 92, 17), (-8, 124, 20), (34, 104, 18), (62, 74, 15)):
        p.line(f"M {x},0 Q {x + 7},{-h * .5} {x},{-h}", 6)
        p.line(f"M {x},0 Q {x + 7},{-h * .5} {x},{-h}", 3, LEAF)
        for side, y in ((-1, .36), (1, .54)):
            p.shape(f"M {x + 3},{-h * y} q {side * 14},-16 {side * 28},-4 q {side * -12},12 {side * -28},4 Z", LEAF, 2, 2, 1)
        for i in range(14):
            a = i * math.tau / 14
            p.shape(oval(x + math.cos(a) * r, -h + math.sin(a) * r, r * .34), YELLOW, 1.5, .8, .8)
        p.shape(oval(x, -h, r * .78), (132, 80, 46), 2.2, 2.4, 1.2)


def gravestones(p):
    """Stones of several beliefs, side by side."""
    G1, G2, G3 = (206, 196, 222), (176, 164, 198), (232, 226, 240)
    p.shape(arch(-112, -64, -58, 0, 24), G1, 2.6, 6, 2.4)
    p.line("M -100,-52 h 24 M -98,-42 h 20 M -96,-32 h 16", 2, G2)
    p.shape(box(-46, -96, -14, 0, 2), G2, 2.6, 6, 2.4)
    p.shape(poly([(-52, -96), (-30, -116), (-8, -96)]), G3, 2.6, 4, 2)
    p.shape(oval(26, -66, 21), G3, 2.8, 4, 2)
    p.shape(oval(26, -66, 10), (110, 88, 150), 2.2, 0, 0)
    p.shape(poly([(18, -46), (34, -46), (40, 0), (12, 0)]), G3, 2.6, 5, 2)
    p.shape(box(62, -44, 116, 0, 5), G1, 2.6, 6, 2.4)
    p.line("M 72,-30 h 34 M 72,-20 h 26", 2, G2)


def lamp(p):
    p.shape(box(-12, -14, 12, 0, 3), IRON, 2.4, 3, 1.6)
    p.shape(box(-4, -142, 4, -12, 2), IRON, 2.2, 2, 1.2)
    p.line("M 0,-126 C 24,-126 30,-144 20,-154", 5)
    p.line("M 0,-126 C 24,-126 30,-144 20,-154", 2, GOLD)
    p.shape(poly([(-13, -172), (13, -172), (9, -142), (-9, -142)]), (255, 236, 170), 2.4, 2, 0)
    p.shape(poly([(-17, -171), (17, -171), (0, -190)]), IRON, 2.4, 3, 1.4)


def news_stand(p):
    """A stand with two papers. The two stacks have the same height."""
    p.shape(box(-70, -104, 70, 0, 3), (120, 90, 78), 2.8, 7, 2.4)
    p.shape(box(-60, -92, 60, -44, 2), blend((120, 90, 78), CONTOUR, .6), 2, 0, 0)
    for x in (-54, -26, 4, 32):
        p.shape(box(x, -88, x + 22, -56, 1), PAPER, 1.8, 2, 0)
        p.line(f"M {x + 4},-82 h 14 M {x + 4},-76 h 14 M {x + 4},-71 h 9", 1.6, IRON)
    for x in (-52, 12):
        for k in range(5):
            p.shape(box(x + (k % 2) * 2, -14 - k * 7, x + 42 + (k % 2) * 2, -7 - k * 7, 1), PAPER, 1.7, 1.4, 0)
    _awning(p, -84, 84, -128, (PAPER, (60, 56, 72)), 20)


def fingerpost(p):
    """A road sign. The room writes the two ways."""
    p.shape(box(-5, -150, 5, 0, 2), WOOD_DARK, 2.4, 3, 1.4)
    p.shape(poly([(-118, -128), (-102, -142), (10, -142), (10, -114), (-102, -114)]), PAPER, 2.6, 3, 1.4)
    p.shape(poly([(118, -94), (102, -108), (-10, -108), (-10, -80), (102, -80)]), PAPER, 2.6, 3, 1.4)


def bench(p):
    for x in (-42, 42):
        p.shape(box(x - 5, -24, x + 5, 0, 2), IRON, 2.2, 2.4, 1.2)
    slab(p, -60, -34, 60, -23, WOOD, 4, 2.6)


def marble_arch(p):
    """An arch that the canyon has and nobody cut. Its top is a walk."""
    p.shape("M -192,0 C -196,-90 -176,-170 -152,-240 H 160 C 180,-160 196,-90 190,0 H 104 C 110,-70 84,-142 0,-146 C -84,-142 -108,-70 -104,0 Z", MARBLE, 3.2, 16, 4, lambda: [
        p.line(d, 2, (190, 182, 208), .9) for d in ("M -180,-60 q 30,-20 60,-8", "M -166,-150 q 60,-36 120,-16 t 130,-20", "M 120,-60 q 26,-16 60,-6", "M -60,-190 q 50,-20 130,-4", "M 130,-110 q 20,-14 40,-8")])


def boughs(top):
    """The boughs of an old trunk: to the left and to the right in turn, a
    jump apart. The top of each one is a walk."""
    return tuple((-128 - 16 * (n % 3), -16, y) if n % 2 == 0 else (16, 128 + 16 * (n % 3), y) for n, y in enumerate(range(STEP, top + 1, STEP)))


def old_trunk(top):
    """A trunk of the old forest. It runs up out of the view."""
    BARK, h = (104, 80, 60), top + 128
    def draw(p):
        p.shape(f"M -74,0 C -46,-60 -44,-200 -46,{-h} H 42 C 40,-220 46,-70 82,0 Z", BARK, 3.2, 18, 4, lambda: [
            p.line(f"M {x},{y} c 5,-26 -6,-52 2,-{n}", 3, blend(BARK, CONTOUR, .5)) for x, y, n in
            [((k * 29) % 76 - 36, -20 - k * 46, 62 + (k * 17) % 40) for k in range(h // 46)]])
        for n, (a, b, y) in enumerate(boughs(top)):
            side, tip = (-1, a) if b < 0 else (1, b)
            p.shape(f"M {side * 24},{-y + 40} Q {side * 62},{-y + 26} {tip},{-y + 9} Q {tip + side * 7},{-y + 3} {tip},{-y} H {side * 16} Z", BARK, 2.8, 5, 2.4)
            p.puffs([(tip + side * (k * 13 - 22), -y + 16 + (k % 2) * 9, 12 + (n + k) % 3 * 2) for k in range(4)], ((66, 124, 58), (84, 146, 66))[n % 2], 2.2, 1.2, .25)
    return draw


HOUSES: Dict[str, House] = {
    "ultramarine_a": House("ultramarine", 144, 2, -1, mural=True), "ultramarine_b": House("ultramarine", 112, 3, 1),
    "ultramarine_salon": House("ultramarine", 224, 2, 1, mural=True, board=True), "ultramarine_cafe": House("ultramarine", 176, 2, -1, portal=0, board=True),
    "lawngreen_a": House("lawngreen", 128, 1, -1), "lawngreen_b": House("lawngreen", 176, 2, 1, mural=True),
    "offwhite_press": House("offwhite", 224, 2, -1, portal=0, board=True), "offwhite_rival": House("offwhite", 160, 3, 1, board=True), "offwhite_books": House("offwhite", 128, 2, 1),
    "crimson_a": House("crimson", 128, 2, -1), "crimson_b": House("crimson", 160, 3, 1),
    "chartreuse_factory": House("chartreuse", 256, 2, -1, mural=True, board=True), "chartreuse_club": House("chartreuse", 128, 2, 1, top="garden"),
    "alabaster_a": House("alabaster", 144, 2, -1), "alabaster_b": House("alabaster", 176, 3, 1),
    "sadpurple_a": House("sadpurple", 96, 2, -1), "sadpurple_clinic": House("sadpurple", 160, 2, 1, portal=0, board=True), "sadpurple_b": House("sadpurple", 112, 3, 1),
    "umber_a": House("umber", 128, 1, -1), "umber_b": House("umber", 144, 2, 1), "umber_shop": House("umber", 176, 2, -1, portal=0, board=True),
    "orchard_farm": House("orchard", 160, 1, 1, portal=0), "orchard_barn": House("orchard", 192, 2, -1),
    # The one of its kind that a visitor can go into.
    "ultramarine_gallery": House("ultramarine", 224, 2, 1, portal=0, mural=True, board=True), "lawngreen_home": House("lawngreen", 176, 2, 1, portal=0, mural=True),
    "offwhite_bookshop": House("offwhite", 128, 2, 1, portal=0), "chartreuse_works": House("chartreuse", 256, 2, -1, portal=0, mural=True, board=True),
}

#: How far the top of each kind of roof is over the cornice.
_OVER = {"tiles": 124, "garden": 56, "pediment": 96, "saw": 88}


def _house_piece(name, w: House) -> Piece:
    top = w.top or w.look.top
    over = _OVER.get(top) or round(w.half * (1.12 if top == "gable" else .72)) + 44
    e = w.half + 32
    return Piece.foreground((-e, -w.height - over, e, 0), T(lambda p: house(p, name, w)))


def fg(frame, draw):
    return Piece.foreground(frame, T(draw))


PIECES: Dict[str, Piece] = {f"art_town_{name}": _house_piece(name, w) for name, w in HOUSES.items()}
PIECES |= {
    "art_town_soundstage": fg((-264, -352, 264, 0), soundstage),
    "art_town_museum_front": fg((-296, -452, 296, 0), museum_front),
    "art_town_picture_house": fg((-232, -632, 232, 0), picture_house),
    "art_town_cathedral": fg((-352, -888, 352, 0), cathedral),
    "art_town_letters": fg((-400, -168, 400, 0), hill_letters),
    "art_town_marble_blocks": fg((-128, -120, 124, 0), marble_blocks),
    "art_town_begun_statue": fg((-60, -256, 60, 0), begun_statue),
    "art_town_marble_arch": fg((-204, -248, 204, 0), marble_arch),
    "art_town_cypress": fg((-52, -340, 52, 0), cypress),
    "art_town_wheat": fg((-128, -80, 128, 0), wheat),
    "art_town_sunflowers": fg((-80, -152, 96, 0), sunflowers),
    "art_town_gravestones": fg((-120, -124, 124, 0), gravestones),
    "art_town_lamp": fg((-28, -196, 36, 0), lamp),
    "art_town_news_stand": fg((-96, -136, 96, 0), news_stand),
    "art_town_fingerpost": fg((-124, -156, 124, 0), fingerpost),
    "art_town_bench": fg((-68, -40, 68, 0), bench),
    "art_town_old_trunk": fg((-200, -1088, 200, 0), old_trunk(960)),
    "art_town_young_trunk": fg((-200, -688, 200, 0), old_trunk(560)),
}
PIECES |= {f"art_town_tree_{kind}": fg((-w, -h, w, 0), tree(kind)) for kind, w, h in (
    ("blossom", 104, 284), ("apple", 92, 250), ("gold", 100, 274), ("purple", 116, 316), ("umber", 136, 372), ("sap", 160, 448))}

WALKS.update({f"art_town_{name}": w.walks() for name, w in HOUSES.items()})
WALKS.update({
    "art_town_soundstage": ((-256, -112, 80), (112, 256, 160), (-240, 240, 240)),
    "art_town_museum_front": ((-288, 288, MUSEUM_HIGH),),
    "art_town_picture_house": ((112, 224, 80), (-224, -128, 160), (-192, 192, 240), (64, 224, 320), (-224, 224, 400)),
    "art_town_cathedral": CATHEDRAL_WALKS,
    "art_town_letters": ((-384, 384, 160),),
    "art_town_marble_blocks": ((-112, -16, 64), (16, 112, 48), (-80, 16, 112)),
    "art_town_marble_arch": ((-144, 160, 240),),
    "art_town_old_trunk": boughs(960), "art_town_young_trunk": boughs(560),
})

TARGETS = targets(PIECES, PAL)

__all__ = ["HOUSES", "PAL", "PIECES", "TARGETS", "WALKS"]
