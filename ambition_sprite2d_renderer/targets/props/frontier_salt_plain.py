"""Scenery of the salt plains: white flats that go to the sky, the hills
behind them, rows of raked heaps, and salt that the wind has carved.

A scene is many cards at their own depths, so each piece has soft ends: a card
has no straight side to show. The flats are a strip with its top edge at the
height of the ground. Strips behind one another make the plain.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from .frontier_salt_works import CREAM, DEEP, INK, ROSE, ROSE_DARK, ROSE_LIGHT, WHITE, _crystal, _rotor
from .frontier_slice_props import PAL, PLANK

HILL, HILL_LIGHT, HILL_DARK = (166, 146, 172), (206, 188, 202), (116, 98, 132)
SHADE = (214, 204, 214)


def _ends(x, w, reach):
    """0 at each end of a card and 1 from `reach` in: how high its ground is."""
    k = min(1.0, max(0.0, min(x, w - x) / reach))
    return k * k * (3 - 2 * k)


def flat(tag):
    """A strip of the plain. The plates of the crust are wide and low, as they
    are to a traveler who looks along the ground."""

    def draw(c, _kit):
        w, h = 1600, 160
        rng = c.rand("flat", tag)
        phase = rng.uniform(0, 6)
        top = lambda x: h - (h - 10 - 3 * math.sin(x / 210 + phase) - 1.5 * math.sin(x / 61 + phase)) * _ends(x, w, 330)
        line = [(x, top(x)) for x in range(0, w + 1, 10)]
        ground = c.mask(lambda p: p.poly([*line, (w, h), (0, h)]))
        c.put(ground, WHITE)
        # The colour of the ground goes to rose toward the foot of the card.
        c.tint(ground * np.clip((c.y - 14) / 150, 0, 1), ROSE_LIGHT, .85)
        # Ridges between the plates, closer together with distance.
        y, step = 7.0, 4.0
        rows = []
        while y < h:
            rows.append((y, step))
            y, step = y + step, step * 1.32
        for n, (y, step) in enumerate(rows):
            wide = step * 7
            xs = np.arange(-wide * ((n % 2) / 2), w + wide, wide)
            knots = [(x + rng.uniform(-.2, .2) * wide, y + rng.uniform(-.2, .2) * step) for x in xs]
            at = lambda px, py: (px, py + top(min(w, max(0, px))) - 10)
            c.put(ground * c.mask(lambda p: p.line([at(*k) for k in knots], max(.8, step * .11))), SHADE if n < 3 else ROSE, .8)
            c.put(ground * c.mask(lambda p: [p.line([at(kx, ky), at(kx + rng.uniform(-.25, .25) * wide, ky + step)], max(.8, step * .1)) for kx, ky in knots]), SHADE if n < 3 else ROSE, .7)
        c.put(c.mask(lambda p: p.line(line, 2)), WHITE)

    return draw


def hills(tag):
    """A low range far off, its foot lost in the shine of the plain."""

    def draw(c, _kit):
        w, h = 1400, 300
        rng = c.rand("hills", tag)
        for back, (colour, light, high) in enumerate(((HILL_LIGHT, WHITE, .95), (HILL, HILL_LIGHT, .66))):
            tops, x = [(0, h)], 60.0
            while x < w - 60:
                tops.append((x, h - h * high * _ends(x, w, 420) * rng.uniform(.45, 1)))
                x += rng.uniform(46, 120)
            tops.append((w, h))
            body = c.mask(lambda p: p.poly(tops))
            c.put(body, colour)
            # The side of each hill that is away from the sun, and its gullies.
            for (ax, ay), (bx, by) in zip(tops[1:-1], tops[2:]):
                if by > ay:
                    c.put(body * c.mask(lambda p: p.poly([(ax, ay), (bx, by), (bx, h), (ax + (bx - ax) * .2, h)])), HILL_DARK if back else HILL, .45)
                for _ in range(3):
                    gx = rng.uniform(ax - 30, ax + 30)
                    c.put(body * c.mask(lambda p: p.line([(ax, ay + 4), (gx, (ay + h) / 2), (gx + rng.uniform(-14, 14), h)], 1.8), blur=.4), HILL_DARK, .35)
            c.put(c.mask(lambda p: p.line(tops[1:-1], 1.6)) * body, light, .7)
        # The shine over the flats hides the foot.
        c.tint(np.clip((c.y - h + 80) / 80, 0, 1), WHITE, .9)

    return draw


def _heap(c, x, foot, half, high, tag):
    rng = c.rand("cone", tag)
    side = [(x - half, foot), (x - half * .5, foot - high * .53), (x - half * .12, foot - high * .96), (x, foot - high),
            (x + half * .12, foot - high * .95), (x + half * .52, foot - high * .5), (x + half, foot)]
    c.put(c.mask(lambda p: p.line([*side, side[0]], 2.4)), ROSE_DARK, .8)
    body = c.mask(lambda p: p.poly(side))
    c.put(body, WHITE)
    c.tint(body * np.clip((c.x - x + half * .1) / (half * .7), 0, 1), HILL_LIGHT, .9)
    c.put(body * c.mask(lambda p: [p.line([(x + half * k * .15, foot - high * .8), (x + half * k + rng.uniform(-4, 4), foot)], 1.1) for k in (-.6, -.25, .15, .5)]), ROSE, .5)


def heaps(tag):
    """Raked heaps in rows, with a wind pump over them."""

    def draw(c, _kit):
        w, h = 900, 240
        rng = c.rand("heaps", tag)
        pump = rng.uniform(300, 600)
        tower = [(pump - 26, h), (pump - 4, 66), (pump + 4, 66), (pump + 26, h)]
        c.put(c.mask(lambda p: [p.line(tower[:2], 5), p.line(tower[2:], 5), *(p.line([(pump - k, y), (pump + k, y + 30)], 2.6) for k, y in ((7, 90), (11, 130), (16, 172)))]), PLANK)
        _rotor(c, pump, 56, 46, rng.random())
        for row, (foot, count, half) in enumerate(((h - 14, 9, 40), (h - 6, 7, 52), (h, 5, 66))):
            for n in range(count):
                x = 70 + (w - 140) * (n + .5 * (row % 2)) / count + rng.uniform(-12, 12)
                _heap(c, x, foot, half * rng.uniform(.85, 1.1), half * rng.uniform(1.0, 1.25), (tag, row, n))
        c.put(c.mask(lambda p: p.poly([(0, h), (60, h - 7), (w - 60, h - 7), (w, h)])), WHITE)

    return draw


def dome(c, _kit):
    """A dome of old salt that has come up through the red rock: folded beds
    of rose, grey and white, cut by rain."""
    w, h = 1500, 820
    rng = c.rand("dome")
    line = []
    for x in range(0, w + 1, 12):
        k = x / w
        high = _ends(x, w, 520) * (.80 + .17 * math.sin(k * 7.4 + .6) + .05 * math.sin(k * 31) + .02 * math.sin(k * 83))
        line.append((x, h - high * (h - 20)))
    body = c.mask(lambda p: p.poly([*line, (w, h), (0, h)]))
    c.put(body, ROSE_LIGHT)
    # The beds go up over the dome's middle, as the rock was pushed.
    beds = [(rng.uniform(20, 62), colour) for colour in (WHITE, ROSE, ROSE_LIGHT, HILL, WHITE, ROSE, CREAM, ROSE_DARK, ROSE_LIGHT, WHITE, HILL_LIGHT, ROSE, CREAM, ROSE_DARK, WHITE, ROSE) * 2]
    y = -260.0
    for n, (thick, colour) in enumerate(beds):
        curve = lambda x, at: at + 330 * ((x - w * .47) / (w * .5)) ** 2 + 16 * math.sin(x / 74 + n * .4) + 7 * math.sin(x / 27 + n)
        area = [*((x, curve(x, y)) for x in range(0, w + 1, 14)), *((x, curve(x, y + thick)) for x in range(w, -1, -14))]
        c.put(body * c.mask(lambda p: p.poly(area)), colour, .85)
        c.put(body * c.mask(lambda p: p.line(area[:w // 14 + 1], 1.8), blur=.4), DEEP, .35)
        y += thick
    c.tone(body * (c.noise("stain", 14, 9, 4) - .5), .3)
    # Rain-cut gullies: a light side and a dark side.
    for n in range(17):
        x = 130 + (w - 260) * n / 16 + rng.uniform(-24, 24)
        head = h - _ends(x, w, 520) * (h - 20) * rng.uniform(.55, .85)
        path = [(x + (9 + 10 * k) * math.sin(k * 6 + n), head + (h - head) * k) for k in np.linspace(0, 1, 15)]
        wide = rng.uniform(16, 40)
        right = [(px + wide * (.15 + k), py) for (px, py), k in zip(path, np.linspace(0, 1, 15))]
        c.put(body * c.mask(lambda p: p.poly([*path, *reversed(right)]), blur=1.4), DEEP, .30)
        c.put(body * c.mask(lambda p: p.line(path, 2.6), blur=.7), WHITE, .55)
    c.put(c.mask(lambda p: p.line(line, 4)) * body, WHITE)
    c.tint(body * np.clip((c.y - h + 170) / 170, 0, 1), WHITE, .7)


def carved(tag, w, h):
    """A pillar of salt that the wind has cut thin at the foot."""

    def draw(c, _kit):
        rng = c.rand("carved", tag)
        mid = w / 2
        side = lambda e: [(mid + e * w * k * rng.uniform(.92, 1.06), h * y) for y, k in ((.02, .16), (.09, .36), (.2, .46), (.34, .44), (.45, .27), (.6, .17), (.78, .19), (.9, .28), (1, .42))]
        left, right = side(-1), side(1)
        area = [*left, *reversed(right)]
        c.put(c.mask(lambda p: p.line([*area, area[0]], 3)), INK)
        body = c.mask(lambda p: p.poly(area))
        c.put(body, CREAM)
        for n in range(int(h / 13)):
            y = 8 + n * 13 + rng.uniform(-3, 3)
            c.put(body * c.mask(lambda p: p.line([(x, y + 3 * math.sin(x / 17 + n)) for x in range(0, w + 6, 6)], rng.uniform(1.4, 5))), rng.choice((ROSE, ROSE_LIGHT, WHITE, HILL_LIGHT)), .7)
        c.tone(body * np.clip((c.x - mid) / (w * .4), -.3, 1), -.3)
        for _ in range(5):
            _crystal(c, rng.uniform(w * .16, w * .84), h - rng.uniform(2, 9), rng.uniform(4, 8), rng.uniform(-.4, .4))

    return draw


def drift(c, _kit):
    """A low bank of crust near the eye."""
    w, h = 640, 96
    rng = c.rand("drift")
    line = [(x, h - _ends(x, w, 210) * (58 + 12 * math.sin(x / 57) + 5 * math.sin(x / 19))) for x in range(0, w + 1, 8)]
    body = c.mask(lambda p: p.poly([*line, (w, h), (0, h)]))
    c.put(c.mask(lambda p: p.line(line, 3)), ROSE_DARK)
    c.put(body, ROSE_LIGHT)
    c.tint(body * np.clip((c.y - 40) / 50, 0, 1), ROSE_DARK, .5)
    c.put(c.mask(lambda p: p.line([(x, y + 4) for x, y in line], 9)) * body, WHITE)
    for _ in range(22):
        x = rng.uniform(80, w - 80)
        _crystal(c, x, h - _ends(x, w, 210) * rng.uniform(8, 50), rng.uniform(5, 11), rng.uniform(-.5, .5))


PIECES = {
    **{f"frontier_salt_flat_{n}": Piece((0, 0, 1600, 160), flat(n)) for n in (1, 2)},
    **{f"frontier_salt_hills_{n}": Piece((0, 0, 1400, 300), hills(n)) for n in (1, 2)},
    **{f"frontier_salt_heaps_{n}": Piece((0, 0, 900, 240), heaps(n)) for n in (1, 2)},
    "frontier_salt_dome": Piece((0, 0, 1500, 820), dome),
    "frontier_salt_carved_1": Piece((0, 0, 120, 200), carved(1, 120, 200)),
    "frontier_salt_carved_2": Piece((0, 0, 176, 132), carved(2, 176, 132)),
    "frontier_salt_carved_3": Piece((0, 0, 72, 104), carved(3, 72, 104)),
    "frontier_salt_drift": Piece((0, 0, 640, 96), drift),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import scene_assets, scene_frame

SCENE_ASSETS = scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return scene_frame(PIECES, PAL, target, row, index, density)
