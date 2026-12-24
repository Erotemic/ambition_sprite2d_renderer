"""Draw the salt works of the Outer Salt Plain: the brine pans, the quarry with
its chain of buckets, and the mine whose people carved a chapel in the salt.

Each piece is in its own coordinates, its top left at (0, 0). The sizes are
those of `generators/frontier/salt_works.py`. A bucket is the moving platform
that `platform_looks.ron` lays it on.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, scale
from .frontier_slice_props import PAL, PLANK, PLANK_DARK, RAIL_IRON

INK = (44, 32, 42)
WHITE, CREAM = (250, 246, 240), (232, 216, 208)
ROSE, ROSE_LIGHT, ROSE_DARK = (176, 132, 136), (222, 186, 182), (108, 74, 88)
DEEP = (70, 48, 64)
BEDS = ((150, 108, 116), (178, 134, 136), (128, 90, 104), (196, 156, 154), (142, 102, 112))
BRINE, BRINE_DARK = (196, 92, 112), (110, 44, 78)
LAMP, LAMP_CORE = (255, 204, 128), (255, 244, 214)
IRON_LIGHT, RUST = (126, 122, 122), (150, 84, 56)

#: The chain's picture, the middles of its two sides, and its wheels.
CHAIN = (176, 1144)
CHAIN_X = (52, 124)
CHAIN_TOP, CHAIN_FOOT = 64, 1080
#: A bucket: its frame, its rim `(x0, x1, y)`.
BUCKET = (96, 72)
BUCKET_RIM = (16, 80, 12)


def _salt_wall(c, w, h, tag, dark=-.3):
    """The far wall of a cut in the salt: folded beds of rose and grey, with
    pick marks and the faces of crystals."""
    wall = c.mask(box(0, 0, w, h))
    rng = c.rand("salt", tag)
    y, n = -12.0, rng.randrange(len(BEDS))
    while y < h:
        thick, phase, wave = rng.uniform(12, 44), rng.uniform(0, 6), rng.uniform(5, 13)
        top = [(x, y + wave * math.sin(x / 120 + phase) + .3 * wave * math.sin(x / 37 + phase * 2)) for x in range(-8, w + 17, 8)]
        c.put(c.mask(lambda p: p.poly([*top, (w + 16, h), (-8, h)])), BEDS[n % len(BEDS)])
        c.put(c.mask(lambda p: p.line(top, 1.8), blur=.4), DEEP, .5)
        c.put(c.mask(lambda p: p.line([(x, yy + 3) for x, yy in top], 1.3), blur=.4), WHITE, .3)
        y, n = y + thick, n + 1
    c.tone(wall * (c.noise("stain", w / 90, h / 60, 3) - .5), .4)
    marks = [(rng.uniform(0, w), rng.uniform(0, h)) for _ in range(int(w * h / 1700))]
    c.put(c.mask(lambda p: [p.line([(x, yy), (x + 6, yy + 7)], 1.1) for x, yy in marks], blur=.2), DEEP, .34)
    c.tone(wall, dark)
    for _ in range(int(w * h / 9000) + 1):
        _crystal(c, rng.uniform(8, w - 8), rng.uniform(8, h - 8), rng.uniform(3, 7), rng.uniform(-.5, .5), .75)
    return wall, rng


def _crystal(c, x, y, r, a, strength=1.0):
    """The square face of a crystal of salt, with its light and its dark side."""
    corner = [(x + r * math.cos(a + n * math.pi / 2 + .78), y + r * math.sin(a + n * math.pi / 2 + .78)) for n in range(4)]
    c.put(c.mask(lambda p: p.line([*corner, corner[0]], max(1.2, r * .2))), DEEP, strength)
    c.put(c.mask(lambda p: p.poly(corner)), ROSE_LIGHT, strength)
    c.put(c.mask(lambda p: p.poly([corner[2], corner[3], (x, y)])), WHITE, strength)
    c.put(c.mask(lambda p: p.poly([corner[0], corner[1], (x, y)])), ROSE, strength)


def _crust(c, x0, x1, y, tag, deep=7):
    """A line of white crust with drips under it."""
    rng = c.rand("crust", tag)
    foot = [(x, y + rng.uniform(deep * .4, deep) + (rng.uniform(3, deep) if rng.random() < .25 else 0)) for x in np.arange(x1, x0 - 1, -7)]
    area = [(x0, y), (x1, y), *foot]
    c.put(c.mask(lambda p: p.line([*area, area[0]], 2.2)), ROSE_DARK, .7)
    c.put(c.mask(lambda p: p.poly(area)), WHITE)
    c.put(c.mask(lambda p: p.line([(x, yy - 1.6) for x, yy in foot], 1.4), blur=.4), CREAM)


def _post(c, x, y0, y1, w=10):
    c.put(c.mask(box(x - w / 2 - 1.4, y0, x + w / 2 + 1.4, y1)), INK)
    c.put(c.mask(box(x - w / 2, y0, x + w / 2, y1)), PLANK)
    c.put(c.mask(box(x + w * .15, y0, x + w / 2, y1)), PLANK_DARK)


def _beam(c, x0, x1, y, h=10):
    c.put(c.mask(box(x0, y - 1.4, x1, y + h + 1.4)), INK)
    c.put(c.mask(box(x0 + 1.4, y, x1 - 1.4, y + h)), PLANK)
    c.put(c.mask(box(x0 + 1.4, y + h * .6, x1 - 1.4, y + h)), PLANK_DARK)


def _lantern(c, x, y, glow=90):
    c.light(c.mask(lambda p: p.ellipse(x, y + 8, glow * .55), blur=glow * .28), LAMP, .45)
    c.put(c.mask(lambda p: p.line([(x, y - 14), (x, y)], 2)), INK)
    c.put(c.mask(box(x - 6, y - 1, x + 6, y + 17)), INK)
    c.put(c.mask(box(x - 4, y + 2, x + 4, y + 14)), LAMP)
    c.put(c.mask(lambda p: p.ellipse(x, y + 9, 2.4)), LAMP_CORE)


def pan_back(w, h, tag):
    """The far bank of a brine pan, with the marks of each time it dried."""

    def draw(c, _kit):
        wall, _ = _salt_wall(c, w, h, tag, -.2)
        c.tint(wall * np.clip((c.y - 14) / 10, 0, 1), BRINE, .45)
        c.tone(wall * np.clip(c.y / h, 0, 1), -.25)
        for n, y in enumerate((3, 17, 29)):
            _crust(c, 0, w, y, (tag, n), 6 - n)

    return draw


def salt_block(h, tag):
    """A block of crystals that stands in a pan. Its flat top is 8 below the
    top of the picture."""

    def draw(c, _kit):
        w, rng = 80, c.rand("block", tag)
        side = [(8, 9), (5, h * .4), (9, h * .7), (3, h)], [(72, 9), (76, h * .35), (71, h * .7), (78, h)]
        area = [*side[0], *reversed(side[1])]
        c.put(c.mask(lambda p: p.line([*area, area[0]], 4)), INK)
        body = c.mask(lambda p: p.poly(area))
        c.put(body, ROSE_LIGHT)
        c.tone(body * np.clip((c.x - 34) / 40, 0, 1), -.26)
        c.tint(body * np.clip((c.y - 24) / 26, 0, 1), BRINE, .5)
        for _ in range(int(h / 5)):
            _crystal(c, rng.uniform(14, 66), rng.uniform(22, h - 4), rng.uniform(4, 10), rng.uniform(-.4, .4))
        _crust(c, 7, 73, 8, tag, 9)
        for x in (15, 32, 58):
            r = rng.uniform(2.5, 4.5)
            _crystal(c, x, 8 - r * .3, r, rng.uniform(-.3, .3))

    return draw


def quarry(c, _kit):
    """The west wall and the back of the quarry, sawn in benches."""
    w, h = 624, 448
    wall, rng = _salt_wall(c, w, h, "quarry", -.26)
    c.tone(wall * np.clip(c.y / h, 0, 1), -.3)
    for n, y in enumerate(range(64, h, 64)):
        c.put(c.mask(lambda p: p.line([(0, y), (w, y)], 2.4)), DEEP, .7)
        c.put(c.mask(lambda p: p.line([(0, y + 3), (w, y + 3)], 1.4)), WHITE, .4)
        cuts = [x + (36 if n % 2 else 0) + rng.uniform(-6, 6) for x in range(20, w, 74)]
        c.put(c.mask(lambda p: [p.line([(x, y + 3), (x, y + 62)], 1.6) for x in cuts]), DEEP, .5)
    _crust(c, 0, w, 0, "quarry", 14)


def mine_back(w, tag):
    """The far wall of the long gallery, timbered, with a lamp."""

    def draw(c, _kit):
        h = 128
        _salt_wall(c, w, h, tag, -.42)
        for x in range(24, w, 184):
            _post(c, x, 8, h)
        _beam(c, 0, w, 0, 9)
        for x in range(116, w, 184):
            _lantern(c, x, 26)

    return draw


def shaft(c, _kit):
    """The back of the pump's shaft, with the pump's pipe."""
    w, h = 80, 320
    wall, _ = _salt_wall(c, w, h, "shaft", -.36)
    c.tone(wall * np.clip(c.y / h, 0, 1), -.25)
    c.put(c.mask(box(33, 0, 47, h)), INK)
    c.put(c.mask(box(35, 0, 45, h)), RUST)
    c.put(c.mask(box(37, 0, 39.5, h)), scale(RUST, 1.5))
    for y in range(26, h, 64):
        c.put(c.mask(box(30, y, 50, y + 8)), INK)
        c.put(c.mask(box(32, y + 1.6, 48, y + 6.4)), IRON_LIGHT)


def sump(c, _kit):
    w, h = 80, 544
    wall, _ = _salt_wall(c, w, h, "sump", -.44)
    c.tint(wall, BRINE_DARK, .4)


def tunnel(c, _kit):
    """The flooded way under the mine. The brine starts 96 down."""
    w, h = 528, 224
    wall, rng = _salt_wall(c, w, h, "tunnel", -.4)
    c.tint(wall * (c.y > 96), BRINE_DARK, .4)
    for _ in range(24):
        x, r = rng.uniform(10, w - 10), rng.uniform(6, 15)
        _crystal(c, x, h - r * .3, r, rng.uniform(-.5, .5), .9)
    c.light(c.mask(lambda p: p.ellipse(236, 60, 60), blur=26), (255, 190, 196), .5)


def chapel(c, _kit):
    """The chapel: an apse cut in the salt, two carved miners, a rose window
    of thin salt with a lamp behind it, and a frieze of people at work."""
    w, h = 608, 288
    wall, _ = _salt_wall(c, w, h, "chapel", -.36)
    mid = w / 2
    # Pilasters and the arches between them.
    for x in (mid - 208, mid + 208):
        arch = [(x - 60, h), (x - 60, 150), *((x + 60 * math.cos(a), 150 - 60 * math.sin(a)) for a in np.linspace(math.pi, 0, 17)), (x + 60, 150), (x + 60, h)]
        c.put(c.mask(lambda p: p.line(arch, 12)), DEEP)
        c.put(c.mask(lambda p: p.line(arch, 8)), CREAM)
        c.tone(c.mask(lambda p: p.poly(arch)), -.34)
        _saint(c, x, h - 26, 1 if x < mid else -1)
        c.put(c.mask(box(x - 44, h - 28, x + 44, h)), DEEP)
        c.put(c.mask(box(x - 41, h - 25, x + 41, h)), CREAM)
        c.put(c.mask(box(x - 41, h - 8, x + 41, h)), ROSE)
    apse = [(mid - 104, h), (mid - 104, 132), *((mid + 104 * math.cos(a), 132 - 104 * math.sin(a)) for a in np.linspace(math.pi, 0, 25)), (mid + 104, 132), (mid + 104, h)]
    c.put(c.mask(lambda p: p.line(apse, 20)), DEEP)
    c.put(c.mask(lambda p: p.line(apse, 15)), CREAM)
    c.put(c.mask(lambda p: p.line(apse, 5)), ROSE)
    inside = c.mask(lambda p: p.poly(apse))
    c.tone(inside, -.3)
    # The window.
    x, y, r = mid, 112, 52
    c.light(c.mask(lambda p: p.ellipse(x, y, 96), blur=34), LAMP, .6)
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 6)), DEEP)
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 3)), CREAM)
    c.put(c.mask(lambda p: p.ellipse(x, y, r - 3)), (244, 158, 140))
    for n in range(8):
        a = math.tau * n / 8
        petal = c.mask(lambda p: p.ellipse(x + 30 * math.cos(a), y + 30 * math.sin(a), 13))
        c.put(petal, LAMP if n % 2 else LAMP_CORE)
        c.put(c.mask(lambda p: p.ring(x + 30 * math.cos(a), y + 30 * math.sin(a), 13, 2.2)), DEEP)
    c.put(c.mask(lambda p: p.ellipse(x, y, 13)), DEEP)
    c.put(c.mask(lambda p: p.ellipse(x, y, 10)), LAMP_CORE)
    # A frieze over the arches: a pick, a barrow, a pick, on and on.
    c.put(c.mask(box(0, 14, w, 40)), DEEP, .8)
    c.put(c.mask(lambda p: [p.rect(0, 16, w, 18.5), p.rect(0, 35.5, w, 38)]), CREAM)
    for n, x in enumerate(range(18, w, 44)):
        if n % 2:
            c.put(c.mask(lambda p: [p.poly([(x - 9, 24), (x + 7, 24), (x + 4, 30), (x - 6, 30)]), p.line([(x + 5, 26), (x + 14, 23)], 1.8), p.ellipse(x - 5, 32, 2.6)]), CREAM)
        else:
            c.put(c.mask(lambda p: [p.line([(x - 6, 33), (x + 5, 23)], 2), p.line([(x - 1, 21), (x + 5, 22.5), (x + 9, 28)], 2.2)]), CREAM)
    c.tone(wall * np.clip((c.y - 200) / 88, 0, 1), -.2)


def _saint(c, x, foot, face):
    """A miner in salt, with a pick on one shoulder and a lamp in one hand."""
    def body(p):
        p.poly([(x - 20, foot), (x - 15, foot - 62), (x + 15, foot - 62), (x + 20, foot)])
        p.ellipse(x, foot - 76, 12)
        p.poly([(x - 16, foot - 80), (x + 16, foot - 80), (x + 9, foot - 92), (x - 9, foot - 92)])
        p.line([(x - 13 * face, foot - 56), (x - 25 * face, foot - 34), (x - 22 * face, foot - 22)], 8)
        p.line([(x + 13 * face, foot - 56), (x + 22 * face, foot - 42), (x + 16 * face, foot - 58)], 8)
        p.line([(x + 20 * face, foot - 38), (x + 6 * face, foot - 96)], 4)
        p.line([(x - 12 * face, foot - 92), (x + 6 * face, foot - 99), (x + 24 * face, foot - 90)], 5)
    shape = c.mask(body)
    c.put(c.soften(shape, 1.5) > .1, DEEP)
    c.put(shape, WHITE)
    c.tone(shape * np.clip((c.x - x + 6) / 26, 0, 1), -.3)
    c.put(c.mask(lambda p: [p.line([(x + d, foot - 54), (x + d * 1.5, foot)], 1.3) for d in (-7, 1, 8)]), ROSE_DARK, .5)
    c.put(c.mask(lambda p: [p.ellipse(x + d + 2 * face, foot - 77, 1.6) for d in (-4, 4)] + [p.line([(x - 3 + 2 * face, foot - 70), (x + 5 + 2 * face, foot - 70)], 1.4)]), ROSE_DARK)
    lamp = (x - 22 * face, foot - 14)
    c.light(c.mask(lambda p: p.ellipse(*lamp, 18), blur=9), LAMP, .8)
    c.put(c.mask(box(lamp[0] - 5, lamp[1] - 7, lamp[0] + 5, lamp[1] + 7)), DEEP)
    c.put(c.mask(box(lamp[0] - 3, lamp[1] - 5, lamp[0] + 3, lamp[1] + 5)), LAMP_CORE)


def lamp(c, _kit, t):
    """A chandelier of salt drops, turning a little on its chain."""
    mid = 64
    sway = 2.4 * math.sin(t * math.tau)
    c.light(c.mask(lambda p: p.ellipse(mid, 66, 44), blur=18), LAMP, .55)
    c.put(c.mask(lambda p: p.line([(mid, 0), (mid + sway * .4, 34)], 4)), INK)
    c.put(c.mask(lambda p: p.line([(mid, 0), (mid + sway * .4, 34)], 1.8)), IRON_LIGHT)
    for y, half, count in ((38, 22, 5), (62, 46, 9)):
        c.put(c.mask(lambda p: [p.line([(mid + sway * .4, 32), (mid + side * half + sway, y)], 2.6) for side in (-1, 1)]), INK)
        c.put(c.mask(box(mid - half - 3 + sway, y - 3.4, mid + half + 3 + sway, y + 3.4)), INK)
        c.put(c.mask(box(mid - half - 1 + sway, y - 1.6, mid + half + 1 + sway, y + 1.6)), CREAM)
        for n in range(count):
            x = mid - half + 2 * half * n / (count - 1) + sway
            long = 16 + 12 * math.sin(math.pi * n / (count - 1))
            drop = [(x, y + 3), (x + 3.4, y + long * .6), (x, y + long), (x - 3.4, y + long * .6)]
            c.put(c.mask(lambda p: p.line([*drop, drop[0]], 2)), ROSE_DARK)
            c.put(c.mask(lambda p: p.poly(drop)), WHITE)
            if n % 2 == 0:
                flame = 7 + 1.2 * math.sin(math.tau * (t * 2 + n / 5))
                c.light(c.mask(lambda p: p.ellipse(x, y - 9, 9), blur=4), LAMP, .7)
                c.put(c.mask(box(x - 1.8, y - 8, x + 1.8, y - 2)), WHITE)
                c.put(c.mask(lambda p: p.poly([(x - 2.2, y - 9), (x, y - 9 - flame), (x + 2.2, y - 9)])), LAMP_CORE)


def pillar(c, _kit):
    """A pillar of salt, in the shape of a traveler who looks back."""
    foot = 136
    def body(p):
        p.poly([(20, foot - 10), (27, 62), (30, 44), (50, 44), (55, 64), (62, foot - 10)])
        p.ellipse(39, 27, 12.5)
        p.poly([(27, 22), (38, 10), (53, 16), (55, 48), (47, 52), (50, 28), (40, 18)])
        p.line([(33, 50), (24, 70), (34, 82)], 9)
        p.line([(50, 50), (60, 62), (52, 40)], 8)
    shape = c.mask(body)
    c.put(c.soften(shape, 1.5) > .1, DEEP)
    c.put(shape, WHITE)
    c.tone(shape * np.clip((c.x - 36) / 24, 0, 1), -.28)
    c.tone(shape * (c.noise("wear", 6, 11, 3) - .5), .22)
    c.put(c.mask(lambda p: [p.line([(x, 66), (x + d, foot - 12)], 1.5) for x, d in ((33, -7), (40, 0), (47, 6))]), ROSE_DARK, .5)
    c.put(c.mask(lambda p: [p.ellipse(32, 26, 1.7), p.line([(28, 33), (33, 33.5)], 1.5)]), ROSE_DARK)
    c.put(c.mask(box(12, foot - 12, 70, foot)), DEEP)
    c.put(c.mask(box(14, foot - 10, 68, foot)), CREAM)
    rng = c.rand("base")
    for _ in range(7):
        _crystal(c, rng.uniform(16, 66), foot - rng.uniform(4, 13), rng.uniform(3, 6), rng.uniform(-.4, .4))


def cart(c, _kit):
    """A mine cart heaped with salt."""
    heap = [(14, 26), (26, 14), (38, 9), (50, 5), (62, 11), (74, 15), (84, 26)]
    c.put(c.mask(lambda p: p.line(heap, 3.4)), DEEP)
    c.put(c.mask(lambda p: p.poly(heap)), WHITE)
    tub = [(6, 24), (90, 24), (80, 50), (16, 50)]
    c.put(c.mask(lambda p: p.line([*tub, tub[0]], 4)), INK)
    face = c.mask(lambda p: p.poly(tub))
    c.put(face, RUST)
    c.tone(face * np.clip((c.y - 30) / 20, 0, 1), -.3)
    c.put(c.mask(lambda p: [p.rect(6, 24, 90, 28), p.line([(30, 28), (34, 50)], 3), p.line([(66, 28), (62, 50)], 3)]), RAIL_IRON)
    for x in (28, 68):
        c.put(c.mask(lambda p: p.ellipse(x, 54, 10)), INK)
        c.put(c.mask(lambda p: p.ellipse(x, 54, 7.5)), IRON_LIGHT)
        c.put(c.mask(lambda p: p.ellipse(x, 54, 3)), INK)


def shovel(c, _kit):
    """Barnaby Tull's shovel, upright where it landed."""
    c.put(c.mask(lambda p: p.line([(27, 6), (21, 50)], 6)), INK)
    c.put(c.mask(lambda p: p.line([(27, 7), (21, 50)], 3.4)), PLANK)
    c.put(c.mask(lambda p: p.line([(20, 5), (34, 7)], 6)), INK)
    c.put(c.mask(lambda p: p.line([(21, 5), (33, 7)], 3.2)), PLANK)
    blade = [(12, 45), (31, 48), (28, 65), (18, 72), (11, 62)]
    c.put(c.mask(lambda p: p.line([*blade, blade[0]], 3.4)), INK)
    c.put(c.mask(lambda p: p.poly(blade)), IRON_LIGHT)
    _crust(c, 2, 46, 64, "shovel", 8)


def _wheel(c, x, y, r):
    c.put(c.mask(lambda p: p.ellipse(x, y, r)), INK)
    c.put(c.mask(lambda p: p.ring(x, y, r - 4, 5)), RAIL_IRON)
    c.put(c.mask(lambda p: [p.line([(x, y), (x + (r - 5) * math.cos(a), y + (r - 5) * math.sin(a))], 4) for a in np.linspace(0, math.tau, 7)[:-1]]), IRON_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(x, y, 6)), RUST)


def chain(c, _kit):
    """The bucket chain's frame: two legs from the quarry's foot to over the
    rails, their braces, the two wheels and the chain."""
    w, h = CHAIN
    (west, east), mid = CHAIN_X, w / 2
    r = (east - west) / 2
    legs = (mid - 10, mid + 10)
    braces = list(range(150, h - 40, 86))
    c.put(c.mask(lambda p: [p.line([(legs[n % 2], y), (legs[1 - n % 2], y + 86)], 6) for n, y in enumerate(braces[:-1])]), INK)
    c.put(c.mask(lambda p: [p.line([(legs[n % 2], y), (legs[1 - n % 2], y + 86)], 3) for n, y in enumerate(braces[:-1])]), PLANK_DARK)
    for x in legs:
        _post(c, x, CHAIN_TOP + r, h, 8)
    for y in braces:
        _beam(c, mid - 20, mid + 20, y, 7)
    for x in (west, east):
        line = [(x, CHAIN_TOP + r), (x, CHAIN_FOOT - r)]
        c.put(c.mask(lambda p: p.line(line, 5)), INK)
        c.put(c.mask(lambda p: [p.rect(x - 1.5, y, x + 1.5, y + 6) for y in np.arange(line[0][1], line[1][1], 10)]), IRON_LIGHT)
    _wheel(c, mid, CHAIN_TOP + r, r)
    _wheel(c, mid, CHAIN_FOOT - r, r)


def bucket(c, _kit):
    """One bucket of salt. Its rim is what a traveler stands on."""
    x0, x1, y = BUCKET_RIM
    tub = [(x0 + 2, y), (x1 - 2, y), (x1 - 9, y + 44), (x0 + 9, y + 44)]
    c.put(c.mask(lambda p: p.line([*tub, tub[0]], 4)), INK)
    face = c.mask(lambda p: p.poly(tub))
    c.put(face, RUST)
    c.tone(face * np.clip((c.x - 46) / 26, -.4, 1), -.3)
    c.put(c.mask(lambda p: [p.poly([(x0 + 5, y + 14), (x1 - 5, y + 14), (x1 - 6, y + 20), (x0 + 6, y + 20)]), p.poly([(x0 + 9, y + 36), (x1 - 9, y + 36), (x1 - 10, y + 41), (x0 + 10, y + 41)])]), RAIL_IRON)
    rivets = [(x, y + yy) for yy, xs in ((17, range(x0 + 9, x1 - 6, 9)), (38.5, range(x0 + 14, x1 - 10, 9))) for x in xs]
    c.put(c.mask(lambda p: [p.ellipse(x, yy, 1.3) for x, yy in rivets]), IRON_LIGHT)
    c.put(c.mask(box(x0 - 2, y - 2, x1 + 2, y + 7)), INK)
    c.put(c.mask(box(x0, y, x1, y + 5)), IRON_LIGHT)
    _crust(c, x0 + 3, x1 - 3, y, "bucket", 6)


def _rotor(c, x, y, r, t):
    """The wheel of a wind pump: 16 blades, so the picture comes round again
    after a sixteenth of a turn."""
    turn = math.tau / 16 * t
    c.put(c.mask(lambda p: p.ellipse(x, y, r)), (255, 255, 255), .08)
    blades = []
    for n in range(16):
        a = turn + math.tau * n / 16
        inner, outer = r * .34, r
        blades.append([(x + inner * math.cos(a - .10), y + inner * math.sin(a - .10)), (x + outer * math.cos(a - .15), y + outer * math.sin(a - .15)),
                       (x + outer * math.cos(a + .08), y + outer * math.sin(a + .08)), (x + inner * math.cos(a + .10), y + inner * math.sin(a + .10))])
    c.put(c.mask(lambda p: [p.line([*b, b[0]], 2.4) for b in blades]), INK)
    c.put(c.mask(lambda p: [p.poly(b) for b in blades]), CREAM)
    c.put(c.mask(lambda p: [p.poly([b[0], b[1], ((b[1][0] + b[2][0]) / 2, (b[1][1] + b[2][1]) / 2)]) for b in blades]), scale(CREAM, .74))
    c.put(c.mask(lambda p: [p.ring(x, y, r * .68, 2.4), p.ring(x, y, r * .3, 2.4)]), INK)
    c.put(c.mask(lambda p: p.ellipse(x, y, 7)), INK)
    c.put(c.mask(lambda p: p.ellipse(x, y, 4.6)), RUST)


def wind_pump(c, _kit, t):
    """The wind pump that lifts the brine: a lattice of timber, a wheel and a
    tail that keeps it in the wind."""
    w, h, hub = 192, 416, (88, 84)

    def tower(s):
        side = lambda y, e: hub[0] + 4 + e * (8 + 46 * (y - 92) / (h - 92))
        for e in (-1, 1):
            s.put(s.mask(lambda p: p.line([(side(92, e), 92), (side(h, e), h)], 9)), INK)
            s.put(s.mask(lambda p: p.line([(side(92, e), 92), (side(h, e), h)], 5.6)), PLANK)
        rungs = [132, 176, 228, 288, 352]
        for y0, y1 in zip([92, *rungs], [*rungs, h]):
            ties = [[(side(y0, e), y0), (side(y1, -e), y1)] for e in (-1, 1)]
            s.put(s.mask(lambda p: [p.line(tie, 4.6) for tie in ties]), INK)
            s.put(s.mask(lambda p: [p.line(tie, 2.4) for tie in ties]), PLANK_DARK)
        for y in rungs:
            _beam(s, side(y, -1) - 4, side(y, 1) + 4, y, 6)
        s.put(s.mask(box(hub[0] + 2, 92, hub[0] + 6, h)), RUST)
        tail = [(hub[0] + 6, hub[1]), (142, 80), (186, 60), (186, 104), (142, 88)]
        s.put(s.mask(lambda p: p.line([*tail, tail[0]], 4)), INK)
        s.put(s.mask(lambda p: p.poly(tail)), RUST)
        s.put(s.mask(lambda p: p.poly([(150, 80), (182, 66), (182, 76), (150, 84)])), CREAM)
        foot = c.rand("foot")
        for x in (side(h, -1), side(h, 1)):
            for _ in range(4):
                _crystal(s, x + foot.uniform(-9, 9), h - foot.uniform(1, 7), foot.uniform(3, 6), foot.uniform(-.4, .4))

    c.still("tower", tower)
    _rotor(c, *hub, 76, t)


def pump(c, _kit):
    """The house over the pump's shaft: a roof on posts, and the beam."""
    w, h = 208, 112
    for x in (26, 182):
        _post(c, x, 34, h, 11)
    c.put(c.mask(lambda p: p.line([(48, 58), (160, 44)], 13)), INK)
    c.put(c.mask(lambda p: p.line([(48, 58), (160, 44)], 9)), RAIL_IRON)
    c.put(c.mask(lambda p: [p.line([(104, 34), (104, 52)], 6), p.line([(58, 57), (58, h)], 3)]), INK)
    c.put(c.mask(lambda p: p.ellipse(104, 51, 7)), RUST)
    roof = [(6, 38), (32, 8), (176, 8), (202, 38)]
    c.put(c.mask(lambda p: p.line([*roof, roof[0]], 4.4)), INK)
    area = c.mask(lambda p: p.poly(roof))
    c.put(area, PLANK)
    c.put(area * c.mask(lambda p: [p.line([(x, 6), (104 + (x - 104) * 1.3, 40)], 1.6) for x in range(20, 200, 13)]), PLANK_DARK)
    _crust(c, 30, 178, 7, "roof", 9)


def house(c, _kit):
    """The drying house: boards white with salt, an open front with the heaps
    to dry in it, a roof to walk on, and sacks at its west end. The house is
    48 in from each side and the top of its roof is 48 down."""
    w, h = 544, 240
    x0, x1, roof = 48, 496, 48
    back = c.mask(box(x0 + 8, roof + 16, x1 - 8, h))
    c.put(back, DEEP)
    c.put(back * c.mask(lambda p: [p.line([(x, roof), (x, h)], 1.6) for x in range(x0, x1, 16)]), INK, .6)
    c.light(c.mask(lambda p: p.ellipse(330, 150, 90), blur=40) * back, LAMP, .4)
    for x, wide, high in ((250, 76, 56), (345, 92, 74), (432, 60, 48)):
        heap = [(x - wide / 2, h), (x - wide * .22, h - high * .7), (x, h - high), (x + wide * .25, h - high * .66), (x + wide / 2, h)]
        c.put(c.mask(lambda p: p.line(heap, 3)), INK)
        area = c.mask(lambda p: p.poly(heap))
        c.put(area, WHITE)
        c.tone(area * np.clip((c.x - x) / (wide / 2), 0, 1), -.22)
    # The boarded west room, with its door and its window.
    room = c.mask(box(x0 + 8, roof + 20, 206, h))
    c.put(c.mask(box(x0 + 5, roof + 17, 209, h)), INK)
    c.put(room, CREAM)
    c.tone(room * (c.noise("boards", 12, 5, 3) - .5), .26)
    c.put(room * c.mask(lambda p: [p.line([(x, roof), (x, h)], 1.5) for x in range(x0 + 8, 206, 15)]), ROSE_DARK, .7)
    c.put(c.mask(box(150, h - 84, 192, h)), INK)
    c.put(c.mask(box(153, h - 81, 189, h)), PLANK)
    c.put(c.mask(lambda p: [p.rect(153, h - 60, 189, h - 55), p.rect(153, h - 22, 189, h - 17)]), PLANK_DARK)
    c.put(c.mask(lambda p: p.ellipse(183, h - 40, 2.4)), LAMP)
    c.put(c.mask(box(84, h - 78, 126, h - 40)), INK)
    c.put(c.mask(box(87, h - 75, 123, h - 43)), LAMP)
    c.put(c.mask(lambda p: [p.rect(103.6, h - 75, 106.4, h - 43), p.rect(87, h - 60.4, 123, h - 57.6)]), INK)
    for x in (212, 300, 388, x1 - 12):
        _post(c, x, roof + 14, h, 10)
    _lantern(c, 330, roof + 40, 70)
    # The porch over the west room, then the long roof.
    c.put(c.mask(box(x0 + 14, 110, x0 + 130, 126)), INK)
    c.put(c.mask(box(x0 + 16, 112, x0 + 128, 123)), PLANK)
    c.put(c.mask(lambda p: [p.line([(x, 124), (x + 12, 146)], 4) for x in (x0 + 24, x0 + 104)]), INK)
    c.put(c.mask(box(x0 + 108, roof - 2, x1 + 4, roof + 18)), INK)
    c.put(c.mask(box(x0 + 110, roof, x1 + 2, roof + 15)), PLANK)
    c.put(c.mask(lambda p: [p.rect(x, roof + 1, x + 1.6, roof + 15) for x in range(x0 + 124, x1, 22)]), PLANK_DARK)
    _crust(c, x0 + 112, x1, roof, "house", 9)
    # Sacks.
    for x, y in ((24, h), (56, h), (24, h - 32), (56, h - 32), (80, h)):
        sack = [(x - 17, y - 3), (x - 18, y - 22), (x - 9, y - 31), (x + 9, y - 31), (x + 18, y - 22), (x + 17, y - 3)]
        c.put(c.mask(lambda p: p.line([*sack, sack[0]], 5)), INK)
        area = c.mask(lambda p: p.poly(sack))
        c.put(area, (206, 184, 150))
        c.tone(area * np.clip((c.x - x) / 18, 0, 1), -.24)
        _crystal(c, x, y - 15, 5, .1)
    # A stovepipe that holds the raker's hat.
    c.put(c.mask(box(450, 14, 464, roof + 2)), INK)
    c.put(c.mask(box(452, 16, 462, roof)), RAIL_IRON)
    c.put(c.mask(box(446, 8, 468, 15)), INK)


def board(w, h=176):
    """A dark board on two legs, for the words of a sign."""

    def draw(c, _kit):
        for x in (w * .2, w * .8):
            _post(c, x, 6, h, 8)
        c.put(c.mask(box(2, 2, w - 2, 38)), INK)
        face = c.mask(box(5, 5, w - 5, 35))
        c.put(face, scale(PLANK_DARK, .82))
        c.put(face * c.mask(lambda p: [p.line([(5, 15), (w - 5, 15.6)], 1.2), p.line([(5, 25), (w - 5, 24.4)], 1.2)]), INK, .6)
        _crust(c, 6, w - 6, 2, ("board", w), 5)

    return draw


def crust(tag):
    """Plates of dried crust on the road, their edges curled up."""

    def draw(c, _kit):
        w, h = 192, 24
        rng = c.rand("plates", tag)
        x = 4.0
        while x < w - 20:
            wide = rng.uniform(18, 38)
            lift = rng.uniform(1, 5)
            plate = [(x, 6 - lift), (x + wide * .3, 6), (x + wide * .7, 6), (x + wide - 2, 6 - lift * .7), (x + wide - 3, 11), (x + 2, 11)]
            c.put(c.mask(lambda p: p.line([*plate, plate[0]], 1.8)), ROSE_DARK, .8)
            c.put(c.mask(lambda p: p.poly(plate)), WHITE)
            c.put(c.mask(lambda p: p.line([(x + 2, 10), (x + wide - 4, 10)], 2)), ROSE_LIGHT)
            x += wide
        for _ in range(4):
            _crystal(c, rng.uniform(8, w - 8), 7, rng.uniform(2.5, 4.5), rng.uniform(-.3, .3))

    return draw


PIECES = {
    "frontier_salt_pan_1": Piece((0, 0, 384, 64), pan_back(384, 64, "one")),
    "frontier_salt_pan_2": Piece((0, 0, 448, 112), pan_back(448, 112, "two")),
    "frontier_salt_block_1": Piece((0, 0, 80, 72), salt_block(72, 1)),
    "frontier_salt_block_2": Piece((0, 0, 80, 120), salt_block(120, 2)),
    "frontier_salt_quarry": Piece((0, 0, 624, 448), quarry),
    "frontier_salt_mine": Piece((0, 0, 576, 128), mine_back(576, "west")),
    "frontier_salt_mine_end": Piece((0, 0, 160, 128), mine_back(160, "east")),
    "frontier_salt_shaft": Piece((0, 0, 80, 320), shaft),
    "frontier_salt_sump": Piece((0, 0, 80, 544), sump),
    "frontier_salt_tunnel": Piece((0, 0, 528, 224), tunnel),
    "frontier_salt_chapel": Piece((0, 0, 608, 288), chapel),
    "frontier_salt_lamp": Piece((0, 0, 128, 112), lamp, frames=8, frame_ms=140),
    "frontier_salt_pillar": Piece((0, 0, 80, 136), pillar),
    "frontier_salt_cart": Piece((0, 0, 96, 64), cart),
    "frontier_salt_shovel": Piece((0, 0, 48, 72), shovel),
    "frontier_salt_chain": Piece((0, 0, *CHAIN), chain),
    "frontier_salt_bucket": Piece((0, 0, *BUCKET), bucket, px=2.0),
    "frontier_salt_wind_pump": Piece((0, 0, 192, 416), wind_pump, frames=4, frame_ms=70),
    "frontier_salt_pump": Piece((0, 0, 208, 112), pump),
    "frontier_salt_house": Piece((0, 0, 544, 240), house),
    **{f"frontier_salt_board_{w}": Piece((0, 0, w, 176), board(w)) for w in (144, 304)},
    "frontier_salt_board_low": Piece((0, 0, 176, 104), board(176, 104)),
    **{f"frontier_salt_crust_{n}": Piece((0, 0, 192, 24), crust(n)) for n in (1, 2)},
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import scene_assets, scene_frame

SCENE_ASSETS = scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return scene_frame(PIECES, PAL, target, row, index, density)
