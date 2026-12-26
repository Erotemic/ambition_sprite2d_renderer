"""Scenery of the salt plains: white flats that go to the sky, the hills
behind them, rows of raked heaps, and salt that the wind has carved.

A scene is many cards at their own depths, so each piece has soft ends: a card
has no straight side to show. The flats are a strip with its top edge at the
height of the ground. Strips behind one another make the plain.
"""

from __future__ import annotations

import math
import random

from ...authoring import western_toon as west
from ._district_props import Piece, targets
from ._toon_pen import blend, oval, path, poly, toon
from .frontier_slice_props import PAL

#: The pen has drawn these in the look already.
PAL = {**PAL, "look": ""}
CRUST, PINK, MAUVE = (255, 248, 240), (246, 184, 192), (176, 136, 190)


def _ends(x, w, reach):
    """0 at each end of a card and 1 from `reach` in: how high its ground is."""
    k = min(1.0, max(0.0, min(x, w - x) / reach))
    return k * k * (3 - 2 * k)


def _toon(draw):
    return toon(draw, west.INK, (150, 104, 162), (255, 255, 250))


def flat(tag):
    """A strip of the plain, with a few wide plates of crust."""

    def draw(p):
        w, h, rng = 1600, 160, random.Random(f"flat {tag}")
        phase = rng.uniform(0, 6)
        top = lambda x: h - (h - 10 - 3 * math.sin(x / 210 + phase) - 1.5 * math.sin(x / 61 + phase)) * _ends(x, w, 330)
        line = [(x, top(x)) for x in range(0, w + 1, 20)]
        p.fill(poly([*line, (w, h), (0, h)]), p.fall(CRUST, blend(CRUST, PINK, .55)))
        for y, tone in ((26, .16), (58, .3), (100, .44)):
            p.fill(poly([(x, min(h, top(x) + y + 5 * math.sin(x / 130 + y))) for x in range(0, w + 1, 20)] + [(w, h), (0, h)]), blend(CRUST, PINK, tone), .8)
        for _ in range(15):
            x, y = rng.uniform(300, w - 330), rng.uniform(24, h - 26)
            r = 16 + y * .28
            p.line(f"M {x},{y} l {r},{r * .22} l {r * .9},{-r * .18} M {x + r},{y + r * .22} l {-r * .2},{r * .3}", 2.6, blend(PINK, west.INK, .28))
        p.line(poly(line)[:-2], 3.4, blend(west.INK, PINK, .25))

    return _toon(draw)


def hills(tag):
    """A low range far off: two rows of round hills."""

    def draw(p):
        w, h, rng = 1400, 300, random.Random(f"hills {tag}")
        for row, (tone, high, n) in enumerate(((blend(MAUVE, CRUST, .4), .92, 5), (MAUVE, .6, 7))):
            tops = [(0.0, float(h))]
            for k in range(n * 2 + 1):
                x = 60 + (w - 120) * k / (n * 2)
                tops.append((x, h - h * high * _ends(x, w, 420) * (rng.uniform(.8, 1) if k % 2 else rng.uniform(.45, .62))))
            tops.append((float(w), float(h)))
            d = path(tops) + " Z"
            p.shape(d, tone, 0, (26, 0), 7, lambda: [p.line(f"M {x},{y + 34} q {-14},{46} {-6},{88}", 5, blend(tone, west.COOL, .3)) for x, y in tops[2:-2:2]])
            p.line(path(tops), 5.0, blend(west.INK, tone, .3))

    return _toon(draw)


def _heap(p, x, foot, half, high):
    d = f"M {x - half},{foot} Q {x - half * .42},{foot - high * .55} {x - half * .16},{foot - high * .93} Q {x},{foot - high * 1.08} {x + half * .16},{foot - high * .93} Q {x + half * .42},{foot - high * .55} {x + half},{foot} Z"
    p.shape(d, CRUST, 3.4, (half * .34, 0), 2.4,
            lambda: p.line(f"M {x - half * .34},{foot - high * .3} l {half * .14},{high * .14} M {x + half * .04},{foot - high * .52} l {half * .1},{high * .2}", 2.4, PINK),
            dark=blend(MAUVE, CRUST, .25))


def heaps(tag):
    """Raked heaps in rows, with a wind pump over them."""

    def draw(p):
        w, h, rng = 900, 240, random.Random(f"heaps {tag}")
        pump = rng.uniform(300, 600)
        legs = f"M {pump - 26},{h} L {pump - 4},66 M {pump + 26},{h} L {pump + 4},66 M {pump - 12},130 L {pump + 16},170 M {pump + 12},130 L {pump - 16},170"
        p.line(legs, 9, west.INK)
        p.line(legs, 4, west.WOOD)
        p.shape(poly([(pump + 6, 52), (pump + 54, 38), (pump + 54, 70)]), west.TURQUOISE, 3.4, 3, 1)
        for k in range(8):
            a = k * math.tau / 8 + rng.random() * .2
            p.shape(poly([(pump, 56), (pump + math.cos(a - .2) * 44, 56 + math.sin(a - .2) * 44), (pump + math.cos(a + .2) * 44, 56 + math.sin(a + .2) * 44)]), west.CREAM, 2.8, 0, 0)
        p.shape(oval(pump, 56, 7), west.CORAL, 2.8, 0, 0)
        for row, (foot, count, half) in enumerate(((h - 16, 7, 48), (h - 7, 6, 60), (h, 5, 70))):
            for n in range(count):
                x = 80 + (w - 160) * (n + .5 * (row % 2)) / count + rng.uniform(-12, 12)
                _heap(p, x, foot, half * rng.uniform(.85, 1.1), half * rng.uniform(1.0, 1.25))
        # The spilled salt that they stand in. It runs out at each side.
        spill = [(0, h), (90, h - 10), (w * .3, h - 15), (w * .7, h - 14), (w - 90, h - 10), (w, h)]
        p.fill(path(spill) + " Z", CRUST)
        p.line(path(spill), 2.6, blend(west.INK, PINK, .3))

    return _toon(draw)


def dome(p):
    """A dome of old salt that has come up through the red rock."""
    w, h = 1500, 820
    line = [(x, h - _ends(x, w, 520) * (.80 + .15 * math.sin(x / w * 7.4 + .6)) * (h - 20)) for x in range(0, w + 1, 30)]
    tones = (CRUST, PINK, blend(PINK, MAUVE, .5), CRUST, west.CREAM, PINK, blend(PINK, west.ROSE, .45))

    def beds():
        y = -240.0
        for n in range(16):
            curve = [(x, y + 330 * ((x - w * .47) / (w * .5)) ** 2 + 16 * math.sin(x / 74 + n * .4)) for x in range(-20, w + 21, 30)]
            tone = tones[n % len(tones)]
            p.fill(poly(curve + [(w + 20, h + 400), (-20, h + 400)]), tone)
            p.line(poly(curve)[:-2], 2.4, blend(tone, west.COOL, .4))
            y += 58 + 14 * (n % 3)
    p.shape(poly([*line, (w, h), (0, h)]), CRUST, 0, (46, 0), 10, beds)
    p.line(path(line), 7)


def carved(tag, w, h):
    """A pillar of salt that the wind has cut thin at the foot."""

    def draw(p):
        rng, mid = random.Random(f"carved {tag}"), w / 2
        edge = lambda e: [(mid + e * w * k * rng.uniform(.92, 1.04), h * y) for y, k in ((.05, .16), (.12, .36), (.24, .44), (.36, .42), (.5, .24), (.64, .17), (.8, .2), (.98, .36))]
        left, right = edge(-1), edge(1)
        d = path([*left[::-1], *right]) + " Z"
        p.shape(d, CRUST, max(3.0, w * .034), (w * .13, 0), w * .03,
                lambda: [p.fill(poly([(0, h * a), (w, h * (a + .03)), (w, h * (a + .1)), (0, h * (a + .07))]), PINK, .8) for a in (.2, .4, .7)])

    return _toon(draw)


def drift(p):
    """A low bank of crust near the eye."""
    w, h, rng = 640, 96, random.Random("drift")
    line = [(x, h - _ends(x, w, 210) * (58 + 12 * math.sin(x / 57))) for x in range(0, w + 1, 16)]
    p.shape(poly([*line, (w, h), (0, h)]), blend(CRUST, PINK, .45), 0, 0, 9)
    p.line(path(line), 4.4)
    for _ in range(7):
        x = rng.uniform(100, w - 100)
        y, r = h - _ends(x, w, 210) * rng.uniform(20, 48), rng.uniform(8, 13)
        p.shape(poly([(x, y - r * 1.3), (x + r * .6, y), (x, y + r * .7), (x - r * .6, y)]), CRUST, 2.4, (r * .3, 0), 0)


PIECES = {
    **{f"frontier_salt_flat_{n}": Piece((0, 0, 1600, 160), flat(n)) for n in (1, 2)},
    **{f"frontier_salt_hills_{n}": Piece((0, 0, 1400, 300), hills(n)) for n in (1, 2)},
    **{f"frontier_salt_heaps_{n}": Piece((0, 0, 900, 240), heaps(n)) for n in (1, 2)},
    "frontier_salt_dome": Piece((0, 0, 1500, 820), _toon(dome)),
    "frontier_salt_carved_1": Piece((0, 0, 120, 200), carved(1, 120, 200)),
    "frontier_salt_carved_2": Piece((0, 0, 176, 132), carved(2, 176, 132)),
    "frontier_salt_carved_3": Piece((0, 0, 72, 104), carved(3, 72, 104)),
    "frontier_salt_drift": Piece((0, 0, 640, 96), _toon(drift)),
}
TARGETS = targets(PIECES, PAL)
#: All of it is land (`scenery`'s transfer reads this).
ROLES = {name: "terrain" for name in PIECES}

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import scene_assets, scene_frame

SCENE_ASSETS = scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return scene_frame(PIECES, PAL, target, row, index, density)
