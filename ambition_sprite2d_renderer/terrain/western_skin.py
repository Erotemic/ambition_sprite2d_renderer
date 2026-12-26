"""The ground of the Western dimension, drawn with the cartoon pen.

The earth is large round stones in a quiet colour, and the walk is a pale worn
crust under a bold line: the top of the ground is what a player must see first.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from PIL import Image

from ..authoring.toon_pen import RGB, Toon, blend, box, oval, path, poly
from ..authoring.western_toon import INK

PX = 2


@dataclass(frozen=True)
class Look:
    stone: RGB
    joint: RGB
    crust: RGB
    kind: str = "stones"
    platform: str = "planks"
    cool: RGB = (104, 40, 88)
    warm: RGB = (255, 226, 176)


LOOKS = {
    "frontier": Look((190, 88, 78), (126, 48, 72), (255, 206, 138)),
    "frontier_siding": Look((206, 114, 84), (140, 62, 74), (255, 218, 152)),
    "frontier_dunes": Look((234, 166, 104), (188, 106, 84), (255, 230, 170), "beds"),
    "frontier_salt": Look((214, 158, 170), (156, 94, 126), (255, 250, 246), "beds"),
    "frontier_works": Look((96, 66, 92), (52, 28, 58), (214, 190, 196), platform="steel"),
    "frontier_refinery": Look((122, 84, 100), (70, 40, 66), (252, 184, 62), "plates", "steel"),
}


def _pen(look: Look) -> Toon:
    return Toon(INK, look.cool, look.warm)


def _out(pen: Toon, w: int, h: int) -> Image.Image:
    return pen.image(0, 0, w, h, (w * PX, h * PX))


#: Stones of the tile: centre and half sizes. They go over the edges.
STONES = ((12, 10, 17, 10), (43, 8, 13, 9), (30, 28, 17, 10), (59, 27, 12, 11), (3, 29, 9, 9), (15, 48, 15, 10), (44, 48, 14, 11), (62, 47, 5, 7), (30, 63, 8, 5))


def fill(key: str) -> Image.Image:
    """64 by 64, repeats each way."""
    look, rng = LOOKS[key], random.Random(f"western {key}")
    pen = _pen(look)
    pen.fill(box(-1, -1, 65, 65), look.joint)
    if look.kind == "beds":
        # Each bed goes across the tile and meets itself.
        for k, (y, thick) in enumerate(((0, 12), (15, 9), (27, 14), (44, 7), (54, 8))):
            tone = blend(look.stone, look.warm if k % 2 else look.cool, .10 + .05 * (k % 3))
            wave = lambda x, at: at + 1.6 * math.sin(x * math.tau / 64 + k) + .8 * math.sin(x * math.tau / 32 + 2 * k)
            xs = range(-8, 73, 4)
            for lift in (0, 64, -64):
                pen.fill(poly([(x, wave(x, y + lift)) for x in xs] + [(x, wave(x, y + lift + thick)) for x in reversed(xs)]), tone)
                pen.line(poly([(x, wave(x, y + lift) + 1) for x in xs])[:-2], 1.0, blend(tone, look.warm, .45))
            pen.line(f"M {rng.uniform(6, 44):.1f},{y + thick * .6:.1f} h 7 m 3,0 h 2", 1.0, blend(tone, look.cool, .4))
        return _out(pen, 64, 64)
    if look.kind == "plates":
        for x in (0, 32):
            for y in (0, 32):
                tone = blend(look.stone, look.warm if (x + y) % 64 else look.cool, .07)
                pen.shape(box(x + 1, y + 1, x + 31, y + 31, 3), tone, 0, 2.2, 1.3)
                for dx, dy in ((5, 5), (27, 5), (5, 27), (27, 27)):
                    pen.fill(oval(x + dx, y + dy, 1.5), blend(tone, look.cool, .55))
        pen.line("M 41,45 l 10,10 M 41,55 l 10,-10", 1.6, blend(look.stone, look.cool, .45))
        return _out(pen, 64, 64)
    for n, (x, y, rx, ry) in enumerate(STONES):
        tone = blend(look.stone, look.warm if rng.random() < .5 else look.cool, rng.uniform(.02, .13))
        knots = [(math.cos(a) * rx * rng.uniform(.88, 1.02), math.sin(a) * ry * rng.uniform(.88, 1.02)) for a in (k * math.tau / 8 + .2 for k in range(8))]
        for wx in (-64, 0, 64):
            for wy in (-64, 0, 64):
                if x + wx + rx < -2 or x + wx - rx > 66 or y + wy + ry < -2 or y + wy - ry > 66:
                    continue
                pen.shape(path([(x + wx + a, y + wy + b) for a, b in knots], True), tone, 0, 2.6, 1.4)
                if n % 3 == 0:
                    pen.line(f"M {x + wx - rx * .4},{y + wy + ry * .1} l 3,3 l 4,-1", 1.0, blend(tone, look.cool, .45))
    return _out(pen, 64, 64)


def cap(key: str) -> Image.Image:
    """64 by 20: a worn crust. The walk is 4 units below the top."""
    look = LOOKS[key]
    pen = _pen(look)
    low = lambda x: 12.4 + 1.5 * math.sin(x * math.tau / 32 + 1) + 1.1 * math.sin(x * math.tau / 64)
    xs = range(-4, 69, 2)
    pen.fill(poly([(-1, 4)] + [(65, 4)] + [(x, low(x) + 1.7) for x in reversed(xs)]), INK)
    pen.fill(poly([(-1, 5.8), (65, 5.8)] + [(x, low(x)) for x in reversed(xs)]), look.crust)
    pen.fill(poly([(x, low(x) - 2.6) for x in xs] + [(x, low(x)) for x in reversed(xs)]), blend(look.crust, look.stone, .5))
    if key == "frontier_refinery":
        for x in range(-16, 80, 16):
            pen.fill(poly([(x, 5.8), (x + 7, 5.8), (x + 3, 11), (x - 4, 11)]), look.joint)
    else:
        pen.line("M 9,8 h 7 m 4,0 h 2 M 41,7.8 h 5 m 4,0 h 2", 1.1, blend(look.crust, look.stone, .55))
    return _out(pen, 64, 20)


def under(key: str) -> Image.Image:
    """64 by 16: the lower edge is 4 units below the top."""
    pen = _pen(LOOKS[key])
    pen.fill(box(-1, 0, 65, 4), LOOKS[key].cool, .28)
    pen.fill(box(-1, 2.8, 65, 5.2), INK)
    return _out(pen, 64, 16)


def side(key: str) -> Image.Image:
    """16 by 64: ink at the edge and a hard shade in it."""
    pen = _pen(LOOKS[key])
    pen.fill(box(0, -1, 6, 65), LOOKS[key].cool, .28)
    pen.fill(box(0, -1, 1.6, 65), INK)
    return _out(pen, 16, 64)


def oneway(key: str) -> Image.Image:
    """64 by 16: thick planks on brackets, or a steel grate."""
    look = LOOKS[key]
    pen = _pen(look)
    steel = look.platform == "steel"
    tone = (74, 164, 168) if steel else (255, 190, 112)
    for x in (16, 48):
        pen.shape(poly([(x - 6, 8), (x + 6, 8), (x + 2, 14.6), (x - 2, 14.6)]), blend(tone, look.cool, .35), 1.6, 1.6, 0)
    pen.fill(box(-1, 0, 65, 9.6), INK)
    for x in (0, 32):
        pen.shape(box(x + .6, 1.6, x + 31.4, 8, 1.8), tone, 0, 1.9, 1.4)
        if steel:
            for k in range(5):
                pen.line(f"M {x + 5 + k * 5.5},3.6 v 2.6", 1.6, blend(tone, INK, .7))
        else:
            pen.line(f"M {x + 6},5.4 h 9 m 4,0 h 4", 1.1, blend(tone, look.cool, .4))
            pen.fill(oval(x + 3.4, 4.6, .9), INK)
            pen.fill(oval(x + 28.6, 4.6, .9), INK)
    return _out(pen, 64, 16)
