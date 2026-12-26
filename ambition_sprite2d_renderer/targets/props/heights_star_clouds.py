"""The clouds, the star line and the descent markers in Starlight Heights."""

import math

import numpy as np

from ._district_props import Piece, targets
from ._finish import bump, contour, curve, relief, rod, solid
from ._town_kit import box

SHADE = (131, 105, 191)
LAVENDER = (186, 168, 229)
PINK = (242, 201, 238)
TOP = (255, 240, 250)
BRASS = (143, 100, 149)
GOLD = (255, 221, 134)
STAR_INK = (150, 88, 60)

CLOUD_TONES = ((108, 82, 172), (150, 124, 208), (196, 174, 236), (240, 204, 240), (255, 244, 252))
#: The walks the clouds are made for; a room mirrors one for variety.
STAR_CLOUDS = (160, 192, 232, 272)
INK = (92, 66, 150)

#: A cloud's puffs reach this far past the walk it carries, and above it.
OVERHANG = 12
RISE = 6


def star_cloud(width, tag):
    """One cloud to stand on: a level bank of small puffs on heavier ones
    that hang below. The walk is `width` wide at y 0, and starts at x 0."""

    def draw(c, _kit):
        rng = c.rand("star cloud", tag)
        puffs = []
        x = -OVERHANG + 2.0
        while x < width + OVERHANG - 14:  # the level top, big puffs and small
            r = rng.choice((10.0, 13.0, 16.0, 19.0)) + rng.uniform(-1, 1)
            r = min(r, (width + OVERHANG - 2 - x) / 2)
            puffs.append((x + r, r * 0.74 - rng.uniform(0.5, 3.0), r, r * 0.8, r * 0.62))
            x += r * 1.35
        below = round(width / 34)
        for i in range(below):  # the belly, deepest off the middle
            t = (i + 0.5) / below + rng.uniform(-0.03, 0.03)
            deep = 1 - abs(t - 0.45) * 1.7
            r = rng.uniform(13, 18) + 7 * deep
            puffs.append((8 + (width - 16) * t, 12 + 10 * deep, r, r * 0.72, r * 0.7))
        # A soft maximum: puffs melt into each other and leave no hard seam.
        height = sum(bump(c, x, y, rx, ry, height=h) ** 5 for x, y, rx, ry, h in puffs) ** 0.2
        body = np.clip(height * 0.9, 0, 1)
        contour(c, body, INK, 0.8)
        relief(c, body, height, CLOUD_TONES, ambient=0.56, gain=0.5)
        # Light comes from over the walk: the belly falls into violet.
        c.tone(body * np.clip((c.y - 14) / 34, 0, 1), -0.2)
        walk = body * np.clip(1 - np.abs(c.y - 1.5) / 5.0, 0, 1)
        c.put(c.soften(walk, 1.2) * body, TOP, 0.9)
        for _ in range(round(width / 60)):
            star(c, rng.uniform(10, width - 10), rng.uniform(14, 26), rng.uniform(2.0, 3.2))

    return draw


def star(c, x, y, radius, waist=0.36, points=4, turn=0.0, face=False):
    """A plump star: soft points, a lit upper left, a warm edge."""
    outline = []
    for i in range(points * 2):
        a = i * math.pi / points - math.pi / 2 + turn
        span = radius if i % 2 == 0 else radius * waist
        outline.append((x + span * math.cos(a), y + span * math.sin(a)))
    m = c.mask(lambda p: p.poly(outline)) if radius < 6 else np.clip(c.soften(c.mask(lambda p: p.poly(outline)), 0.9) * 1.9 - 0.3, 0, 1)
    if radius >= 6:
        contour(c, m, STAR_INK, 0.6)
    c.paint(m, c.ramp([(y - radius, (255, 246, 190)), (y, GOLD), (y + radius, (240, 168, 84))]))
    c.put(c.soften(c.mask(lambda p: p.ellipse(x - radius * 0.16, y - radius * 0.22, radius * 0.2)), 0.5) * m, (255, 255, 240), 0.9)
    if face:  # asleep on the line
        for dx in (-0.2, 0.2):
            eye = [(x + radius * (dx + 0.10 * math.cos(a)), y + radius * (0.06 + 0.08 * math.sin(a))) for a in (0.1, 0.8, 1.57, 2.3, 3.0)]
            c.put(c.mask(lambda p, eye=eye: p.line(eye, 0.6)), STAR_INK)
            c.put(c.mask(lambda p, dx=dx: p.ellipse(x + radius * dx * 1.5, y + radius * 0.24, radius * 0.08, radius * 0.05)), (244, 140, 120), 0.7)


def star_line(c, _kit, t):
    """The line where the stars are hung out to dry, between two posts."""
    sag = curve([(10, 15), (52, 26), (94, 30), (136, 26), (178, 15)], closed=False)

    def on_line(x):
        return min(sag, key=lambda q: abs(q[0] - x))[1]

    for x in (10, 178):
        rod(c, [(x, 122), (x, 14)], 5, (176, 132, 190), ink=INK)
        for y in range(24, 118, 12):  # the ribbon round the post
            c.put(c.mask(lambda p, x=x, y=y: p.line([(x - 2.4, y + 5), (x + 2.4, y)], 1.8)), (240, 206, 240))
        solid(c, c.mask(lambda p, x=x: p.poly([(x - 9, 126), (x - 5, 119), (x + 5, 119), (x + 9, 126)])), (140, 108, 184), ink=INK, lip=0.7)
        star(c, x, 8.5, 8, waist=0.5, points=5)
    c.put(c.mask(lambda p: p.line(sag, 2.0)), INK)
    c.put(c.mask(lambda p: p.line(sag, 1.0)), (236, 214, 196))
    for x, radius, turn in ((38, 11, 0.12), (68, 15, -0.10), (120, 12, 0.08), (151, 14, -0.14)):
        y = on_line(x)
        star(c, x, y + radius - 1.5, radius, waist=0.5, points=5, turn=turn + .10 * math.sin(math.tau * t + x * .05), face=True)
        solid(c, c.mask(box(x - 1.3, y - 3.2, x + 1.3, y + 4.0)), (214, 160, 104), ink=STAR_INK, ink_width=0.4, lip=0.5, foot=0.4)


def descent_markers(c, _kit):
    for x in (3488, 3680):
        board = [(x - 72, 542), (x - 64, 534), (x + 64, 534), (x + 72, 542),
                 (x + 72, 574), (x + 64, 582), (x - 64, 582), (x - 72, 574)]
        c.put(c.mask(lambda p: p.poly(board)), (88, 60, 126))
        c.put(c.mask(lambda p: p.line(board + board[:1], 2.6)), LAVENDER)
        c.put(c.mask(lambda p: [p.ellipse(x + dx, 558, 2.8) for dx in (-62, 62)]), GOLD)
        c.put(c.mask(lambda p: p.line([(x - 8, 620), (x, 628), (x + 8, 620)], 3)), SHADE)

    x = 3488
    star(c, x, 595, 7)
    coil = [(x - 17, 616), (x + 16, 616), (x - 15, 611), (x + 15, 607), (x - 16, 604)]
    c.put(c.mask(lambda p: p.line(coil, 3.2)), BRASS)

    x = 3680
    c.put(c.mask(lambda p: [p.ellipse(x + dx, 602, rx, ry) for dx, rx, ry in
                            ((-13, 10, 6), (0, 12, 10), (13, 10, 6))]), SHADE)
    c.put(c.mask(lambda p: p.line([(x - 14, 602), (x + 13, 602)], 2.5)), TOP)


PAL = {}
PIECES = {
    **{f"star_cloud_{w}": Piece((-OVERHANG, -RISE, w + OVERHANG, 50), star_cloud(w, w)) for w in STAR_CLOUDS},
    "star_line": Piece((0, 0, 188, 126), star_line, frames=12, frame_ms=170),
    "heights_descent_markers": Piece((3410, 530, 3760, 634), descent_markers),
}
TARGETS = targets(PIECES, PAL)

from ._district_props import scene_assets as _scene_assets, scene_frame as _scene_frame

SCENE_ASSETS = _scene_assets(PIECES)

def source_frame(target, row, index, density=1):
    return _scene_frame(PIECES, {}, target, row, index, density)
