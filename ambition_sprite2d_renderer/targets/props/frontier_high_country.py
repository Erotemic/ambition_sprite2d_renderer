"""Draw the high country: the far walls of its canyon and its cave, the holes
that the rock breathes through, the still place at the cave's end, a rock
arch, and the flume that carries water to the Capital.

Each piece is in its own coordinates, its top left at (0, 0). The sizes are
those of `generators/frontier/high_country.py`. The trolley is the moving
platform that `platform_looks.ron` lays it on.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, scene_assets, scene_frame, targets
from ._town_kit import box, scale
from .frontier_cinder_reach import frame
from .frontier_red_mesa import BEDS, JOINT, _beds
from .frontier_slice_props import PAL, PLANK, PLANK_DARK, RAIL_IRON

INK = (38, 24, 26)
DUST, DUST_LIGHT = (214, 168, 128), (246, 222, 190)
#: Rock in the sun.
ROCK = ((178, 88, 52), (198, 108, 62), (160, 74, 48), (212, 126, 74), (186, 96, 56))
ROCK_LIGHT, ROCK_DARK = (236, 164, 108), (104, 46, 38)
WATER, WATER_LIGHT = (92, 158, 172), (196, 232, 232)
TIMBER, TIMBER_LIGHT, TIMBER_DARK = (150, 104, 66), (196, 148, 98), (84, 54, 40)

#: The trolley: its frame, and its deck `(x0, x1, y)`.
TROLLEY = (160, 176)
DECK = (16, 144, 152)


def canyon(tag, w):
    """The far wall of the canyon: worn beds in the shade, and an edge that
    the sky shows over."""

    def draw(c, _kit):
        h = 432
        wall, _ = _beds(c, w, h)
        rng = c.rand("edge", tag)
        edge, x, y = [], 0, 64
        while x < w:
            # A worn shelf, then a slope to the next one. Both ends of each
            # piece are at one height, so two pieces meet.
            edge += [(x, y), (x + rng.uniform(40, 90), y + rng.uniform(-5, 5))]
            x = edge[-1][0] + rng.uniform(34, 70)
            y = min(112, max(16, y + rng.choice((-1, 1)) * rng.uniform(14, 40)))
        edge = [(x, y) for x, y in edge if x < w - 70] + [(w - 40, 64), (w + 8, 64)]
        rock = c.mask(lambda p: p.poly([*edge, (w, h), (0, h)]))
        # Light on the wall falls off to the canyon's floor.
        c.light(wall * np.clip(1 - c.y / 300, 0, 1), (240, 170, 120), .34)
        for flute in range(9):
            x = rng.uniform(0, w)
            c.put(c.mask(lambda p: p.poly([(x - 9, 40), (x + 9, 40), (x + 16, h), (x - 22, h)]), blur=7), JOINT, .4)
        c.put(c.mask(lambda p: p.line(edge, 5)), INK, .8)
        c.put(c.mask(lambda p: p.line([(x, y + 5) for x, y in edge], 3)), ROCK_LIGHT, .55)
        c.alpha *= rock

    return draw


def cave(w, h, tone=-.18):
    """The far wall of the cave, worn round by the wind."""

    def draw(c, _kit):
        wall, rng = _beds(c, w, h)
        c.tone(wall, tone)
        # Scallops: the marks of moving air, all in one direction.
        cups = [(rng.uniform(0, w), rng.uniform(0, h), rng.uniform(9, 24)) for _ in range(max(6, w * h // 7000))]
        c.put(c.mask(lambda p: [p.ellipse(x, y, r * 1.5, r * .6) for x, y, r in cups], blur=2), JOINT, .34)
        c.put(c.mask(lambda p: [p.line([(x - r, y + r * .5), (x + r, y + r * .5)], 1.6) for x, y, r in cups], blur=.6), BEDS[3], .5)
        c.tone(wall * np.clip(1 - np.minimum(c.y, h - c.y) / 46, 0, 1), -.42)

    return draw


def chamber(c, kit):
    w, h = 960, 416
    cave(w, h)(c, kit)
    # Daylight from the chimney lies across the wall.
    shaft = c.mask(lambda p: p.poly([(420, 0), (540, 0), (640, h), (330, h)]), blur=16)
    c.light(shaft, (255, 214, 158), .3)
    rng = c.rand("stone")
    for _ in range(11):
        x, half, long = rng.uniform(30, w - 30), rng.uniform(7, 17), rng.uniform(34, 104)
        if 390 < x < 570:
            continue
        tooth = [(x - half, 0), (x + half, 0), (x + half * .3, long * .6), (x, long), (x - half * .4, long * .55)]
        c.put(c.mask(lambda p: p.line([*tooth, tooth[0]], 4)), INK)
        c.put(c.mask(lambda p: p.poly(tooth)), BEDS[1])
        c.put(c.mask(lambda p: p.line([(x - half * .5, 0), (x - 1, long * .8)], 2.4), blur=.5), BEDS[3])


#: The room at the end of the cave, and the place on its wall that the beds
#: bend in to: the middle of the outcrop's seam.
STILL = (592, 592)
SEAM = (292, 519)
#: What is gone from the wall: `(middle, half its size, turn)`. Each is cut
#: square, as the quads of the void are.
CUTS = ((86, 420, 27, .5), (150, 300, 17, .2), (66, 226, 12, .9), (196, 178, 24, .75), (120, 96, 15, .3), (404, 128, 20, .55),
        (470, 236, 30, .15), (424, 350, 14, .8), (528, 372, 18, .45), (498, 98, 11, 1.1), (232, 398, 10, .6), (378, 446, 12, .25), (540, 486, 11, .95))


def still(c, kit):
    """The room at the end. Nothing is worn here. The beds bend in to one
    place on the wall, and squares of the wall are not there."""
    w, h = STILL
    wall, _ = _beds(c, w, h)
    c.tone(wall, -.34)
    cx, cy = SEAM
    for n in range(19):
        r = 28 + 19 * n
        # Rings that lean up the tear: tall, and narrow at the foot.
        ring = [(cx + r * 1.12 * math.cos(a), cy + r * (1.0 if math.sin(a) > 0 else 1.5) * math.sin(a)) for a in np.linspace(0, math.tau, 80)]
        c.put(wall * c.mask(lambda p: p.line(ring, 2.2), blur=.5), JOINT, max(.62 - .03 * n, .1))
        c.put(wall * c.mask(lambda p: p.line([(x, y + 3) for x, y in ring], 1.4), blur=.6), BEDS[3], max(.42 - .022 * n, .06))
    c.tone(wall * np.clip(1 - np.minimum(c.y, np.minimum(c.x, w - c.x)) / 90, 0, 1), -.5)
    for x, y, r, turn in CUTS:
        square = [(x + r * math.cos(turn + a), y + r * math.sin(turn + a)) for a in (0, math.tau / 4, math.tau / 2, math.tau * 3 / 4)]
        hole = c.mask(lambda p: p.poly(square))
        # The cut goes in, and its near side has light on it.
        c.put(hole, (18, 12, 16))
        deep = [(px + r * .24, py + r * .2) for px, py in square]
        c.put(hole * (1 - c.mask(lambda p: p.poly(deep))), BEDS[1])
        c.put(hole * c.mask(lambda p: p.line([*deep, deep[0]], 1.6), blur=.4), JOINT, .8)
        c.put(c.mask(lambda p: p.line([*square, square[0]], 1.4), blur=.5), JOINT, .55)


def outcrop(c, _kit, empty=False):
    """What the wall bends in to. It has an edge, and no face: no light, no
    line and no grain is on it. When it is ``empty`` the same edge has plain
    rock behind it, and light goes in."""
    w, h = 176, 168
    rock = [(2, h), (8, 128), (24, 112), (30, 74), (52, 58), (60, 26), (88, 8), (112, 20), (120, 48), (146, 62), (152, 96), (168, 118), (174, h)]
    c.put(c.mask(lambda p: p.line(rock, 7)), INK)
    body = c.mask(lambda p: p.poly(rock))
    for n, y in enumerate((0, 34, 62, 88, 120, 146)):
        c.put(body * c.mask(lambda p: p.poly([(0, y + 5), (90, y - 5), (w, y + 4), (w, h), (0, h)])), BEDS[(n * 2 + 1) % len(BEDS)])
        c.put(body * c.mask(lambda p: p.line([(0, y + 5), (90, y - 5), (w, y + 4)], 2), blur=.4), JOINT, .7)
    c.tone(body * np.clip((c.x - 90) / 90, -1, 1), -.3)
    c.tone(body * (c.noise("grain", 26, 24, 3) - .5), .5)
    # A thin seam that goes across the beds, wide in the middle. The rock
    # stops at it with a clean cut, and nothing of it is worn.
    seam = [(24, 150), (44, 122), (62, 104), (84, 66), (112, 40), (104, 70), (118, 82), (96, 104), (84, 132), (58, 142)]
    c.put(body * c.mask(lambda p: p.line([*seam, seam[0]], 5)), BEDS[3] if empty else (246, 246, 250), .95)
    if empty:
        hollow = c.mask(lambda p: p.poly(seam))
        c.put(hollow, BEDS[1])
        c.tone(hollow * (c.noise("hollow", 18, 12, 3) - .75), .7)
        c.tone(hollow * np.clip((150 - c.y) / 120, 0, 1), -.35)
        c.put(hollow * c.mask(lambda p: p.line([(x + 5, y + 5) for x, y in seam], 3), blur=1), ROCK_LIGHT, .35)
        return
    c.put(c.mask(lambda p: p.poly(seam)) > .5, (2, 2, 4))
    for x, y, r in ((132, 58, 5), (30, 100, 3.4), (140, 112, 4)):
        shard = [(x - r, y + r), (x + r * .4, y - r), (x + r, y + r * .3)]
        c.put(c.mask(lambda p: p.line([*shard, shard[0]], 2.4)), (246, 246, 250))
        c.put(c.mask(lambda p: p.poly(shard)) > .5, (2, 2, 4))


def empty_outcrop(c, kit):
    outcrop(c, kit, empty=True)


def stream(c, _kit, t):
    """What was in the outcrop, on its way to a hand at the left. It is flat
    black with a hard white edge, and it turns as it goes."""
    w = 176
    for n in range(7):
        rng = c.rand("strand", n)
        rise, turn = rng.uniform(-30, 26), rng.uniform(0, math.tau)
        path = []
        for x in np.linspace(26, 168, 44):
            k = (x - 26) / 142
            swell = math.sin(math.pi * k)
            path.append((x, 74 - 14 * k + swell * (rise + 11 * math.sin(turn + k * 9 + t * math.tau))))
        wide = 3 + 3.4 * rng.random()
        c.put(c.mask(lambda p: p.line(path, wide + 2.6)), (246, 246, 250), .95)
        c.put(c.mask(lambda p: p.line(path, wide)) > .5, (2, 2, 4))
    for n in range(16):
        rng = c.rand("shard", n)
        k = (rng.random() - t) % 1.0
        x, y = 26 + 142 * k, 74 - 14 * k + math.sin(math.pi * k) * rng.uniform(-46, 42)
        r = 1.6 + 3.2 * rng.random() * math.sin(math.pi * k)
        shard = [(x - r, y + r * .6), (x + r * .5, y - r), (x + r, y + r * .5)]
        c.put(c.mask(lambda p: p.line([*shard, shard[0]], 1.8)), (246, 246, 250))
        c.put(c.mask(lambda p: p.poly(shard)) > .5, (2, 2, 4))


#: The lobes of a small cloud: `(x, y, radius)`, in radii of the cloud.
LOBES = ((-.95, .12, .52), (-.38, -.34, .66), (.36, -.22, .72), (.98, .16, .50), (.05, .22, .62))


def _puffs(c, spots):
    """Dust as a cartoon draws it: small clouds `(x, y, r)`, each whole, with a
    hard shade. Not motes: the look's contour would make a dark speck of each."""
    for x, y, r in spots:
        def lobes(p, dx, dy, grow):
            for u, v, size in LOBES:
                p.ellipse(x + u * r + dx, y + v * r + dy, max(.1, size * r + grow))
        c.put(c.mask(lambda p: lobes(p, 0, 0, 1.6)), INK)
        c.put(c.mask(lambda p: lobes(p, 0, 0, 0)), DUST)
        c.put(c.mask(lambda p: lobes(p, -r * .10, -r * .16, -r * .10)), DUST_LIGHT)


def _breath(c, tag, n, t):
    """`n` puffs of a breath: `(way, side, radius)` of each, the last ones first."""
    found = []
    for i in range(n):
        rng = c.rand(tag, i)
        k = ((i + rng.uniform(-.2, .2)) / n + t) % 1.0
        # A puff grows as it slows down, and is gone at the end.
        found.append((k, rng.uniform(-1, 1), (4.0 + 10 * k ** .8) * min(1, k * 9) * min(1, (1 - k) * 3.2)))
    return sorted((f for f in found if f[2] > 2.6), reverse=True)


def vent(c, _kit, t):
    """A hole in the rock, worn smooth, and the dust that its breath lifts."""
    _puffs(c, [(48 + side * (3 + 17 * k), 240 - 222 * (1 - (1 - k) ** 1.5), r) for k, side, r in _breath(c, "mote", 6, t)])
    lip = [(8, 256), (18, 245), (30, 241), (66, 241), (78, 245), (88, 256)]
    c.put(c.mask(lambda p: p.line(lip, 4)), INK)
    c.put(c.mask(lambda p: p.poly(lip)), ROCK[1])
    c.put(c.mask(lambda p: p.line([(19, 246), (31, 242.5), (65, 242.5), (77, 246)], 2.2)), ROCK_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(48, 245, 18, 3)), INK)


def jet(c, _kit, t):
    """A breath along the cave's floor, to the west."""
    _puffs(c, [(196 - 180 * (1 - (1 - k) ** 1.5), 58 - 26 * k + side * 9 * k, r * .9) for k, side, r in _breath(c, "streak", 6, t)])
    stone = [(184, 80), (188, 66), (200, 56), (218, 57), (230, 68), (234, 80)]
    c.put(c.mask(lambda p: p.line(stone, 4)), INK)
    c.put(c.mask(lambda p: p.poly(stone)), BEDS[3])
    c.put(c.mask(lambda p: p.line([(190, 66), (201, 58.5), (217, 59.5)], 2.2)), DUST)
    c.put(c.mask(lambda p: p.ellipse(196, 69, 7, 8)), INK)


def _round(line):
    """The line with its corners worn off."""
    for _ in range(3):
        cut = [line[0]]
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            cut += [(x0 * .75 + x1 * .25, y0 * .75 + y1 * .25), (x0 * .25 + x1 * .75, y0 * .25 + y1 * .75)]
        line = [*cut, line[-1]]
    return line


def arch(c, _kit):
    """A natural arch on the table: two feet, and the bed that did not fall."""
    w, h = 640, 384
    outer = [(0, h), (22, 300), (34, 214), (66, 142), (124, 84), (206, 44), (310, 26), (420, 34), (510, 70), (572, 132), (606, 220), (622, 306), (640, h)]
    inner = [(148, h), (156, 312), (176, 244), (222, 186), (290, 152), (366, 150), (432, 180), (474, 236), (492, 306), (500, h)]
    outer, inner = _round(outer), _round(inner)
    body = c.mask(lambda p: p.poly(outer)) * (1 - c.mask(lambda p: p.poly(inner)))
    c.put(c.soften(body, 2.2) > .1, INK)
    rng = c.rand("beds")
    y, n = 0.0, 0
    while y < h:
        thick, phase = rng.uniform(22, 50), rng.uniform(0, 6)
        top = [(x, y + 7 * math.sin(x / 120 + phase)) for x in range(-16, w + 32, 16)]
        c.put(body * c.mask(lambda p: p.poly([*top, (w + 16, h), (-16, h)])), ROCK[n % len(ROCK)])
        c.put(body * c.mask(lambda p: p.line(top, 2.4), blur=.4), ROCK_DARK, .7)
        c.put(body * c.mask(lambda p: p.line([(x, yy + 4) for x, yy in top], 2), blur=.5), ROCK_LIGHT, .5)
        y, n = y + thick, n + 1
    c.tone(body * (c.noise("stain", 26, 12, 3) - .5), .4)
    # The underside is in the shade, and so is the east face of each foot.
    under = c.soften(c.mask(lambda p: p.poly(inner)), 16)
    c.tone(body * under, -.75)
    c.tone(body * np.clip((c.x - 520) / 110, 0, 1), -.3)
    c.light(body * np.clip(1 - (c.y - 20) / 90, 0, 1), (255, 206, 150), .3)


def span(c, _kit):
    """One span of the flume, from the side: the trough and the walk on it.
    The walk's top is 20 down."""
    w, h = 512, 72
    c.put(c.mask(box(0, 26, w, 62)), TIMBER_DARK)
    for y, colour in ((28, TIMBER), (39, scale(TIMBER, .9)), (50, scale(TIMBER, .8))):
        c.put(c.mask(box(0, y, w, y + 9)), colour)
        c.put(c.mask(box(0, y, w, y + 1.8)), TIMBER_LIGHT, .8)
    rng = c.rand("grain")
    marks = [(rng.uniform(0, w), rng.uniform(30, 58), rng.uniform(10, 40)) for _ in range(46)]
    c.put(c.mask(lambda p: [p.line([(x, y), (x + long, y)], 1) for x, y, long in marks]), TIMBER_DARK, .55)
    # Water stands on the joints and drips.
    for x in (124, 252, 380):
        c.put(c.mask(lambda p: p.poly([(x - 5, 34), (x + 6, 34), (x + 3, 64), (x, 70), (x - 3, 62)]), blur=1.2), scale(WATER, .6), .5)
    for x in range(0, w, 64):
        c.put(c.mask(box(x, 22, x + 9, 66)), TIMBER_DARK)
        c.put(c.mask(box(x + 1.5, 22, x + 6, 65)), TIMBER)
        c.put(c.mask(lambda p: p.ellipse(x + 4, 33, 1.7)), RAIL_IRON)
        c.put(c.mask(lambda p: p.ellipse(x + 4, 55, 1.7)), RAIL_IRON)
    # The walk: boards on the trough's rim.
    c.put(c.mask(box(0, 19, w, 28)), TIMBER_DARK)
    for x in range(0, w, 32):
        c.put(c.mask(box(x + 1, 20, x + 31, 26)), PLANK if (x // 32) % 3 else scale(PLANK, 1.1))
        c.put(c.mask(box(x + 1, 20, x + 31, 21.6)), TIMBER_LIGHT)


def boards(c, _kit):
    """Three boards of the walk that the water has softened."""
    c.put(c.mask(lambda p: p.poly([(0, 0), (96, 0), (95, 9), (70, 12), (52, 8), (30, 13), (3, 10)])), TIMBER_DARK)
    for x, drop in ((1, 0), (33, 1.6), (65, .6)):
        c.put(c.mask(lambda p: p.poly([(x, drop), (x + 30, drop + .8), (x + 29, drop + 6.4), (x + 14, drop + 5), (x + 1, drop + 7)])), scale(PLANK_DARK, 1.25))
        c.put(c.mask(lambda p: p.line([(x, drop + .8), (x + 30, drop + 1.6)], 1.4)), PLANK)
    c.put(c.mask(lambda p: [p.line(split, 1.2) for split in ([(12, 1), (17, 5), (14, 9)], [(46, 2), (52, 6)], [(80, 1), (76, 6), (83, 10)])]), INK)


def tank(c, _kit):
    """A round tank of staves with iron hoops, on short legs."""
    w, h = 208, 224
    for x in (22, 78, 130, 186):
        c.put(c.mask(box(x - 8, 176, x + 8, h)), TIMBER_DARK)
        c.put(c.mask(box(x - 6, 176, x + 1, h)), TIMBER)
    c.put(c.mask(box(4, 172, 204, 186)), TIMBER_DARK)
    c.put(c.mask(box(4, 172, 204, 176)), TIMBER_LIGHT)
    body = c.mask(box(12, 34, 196, 174))
    c.put(c.mask(box(9, 31, 199, 175)), INK)
    c.put(body, TIMBER)
    for n in range(16):
        x = 12 + 184 * n / 16
        c.put(body * c.mask(lambda p: p.line([(x, 34), (x, 174)], 1.6)), TIMBER_DARK)
    c.tone(body * (c.noise("stave", 30, 5, 2) - .5), .3)
    # Round: the sides turn away from the light.
    c.tone(body * np.clip(np.abs(c.x - 84) / 112, 0, 1) ** 2, -.55)
    for y in (52, 96, 142):
        c.put(body * c.mask(box(12, y, 196, y + 7)), RAIL_IRON)
        c.put(body * c.mask(box(12, y, 196, y + 1.6)), (156, 164, 170), .8)
    roof = [(2, 36), (30, 12), (104, 2), (178, 12), (206, 36)]
    c.put(c.mask(lambda p: p.line([*roof, roof[0]], 4)), INK)
    c.put(c.mask(lambda p: p.poly(roof)), PLANK)
    c.put(c.mask(lambda p: [p.line([(x, 35), (104 + (x - 104) * .3, 4)], 1.5) for x in range(20, 200, 24)]), TIMBER_DARK)
    c.put(c.mask(lambda p: p.line([(5, 35), (31, 13), (104, 3.6)], 2)), TIMBER_LIGHT)


def cable(c, _kit):
    """The cable over the gap, with a post's head at each end."""
    w = 544
    sag = [(x, 13 + 9 * (1 - ((x - w / 2) / (w / 2)) ** 2)) for x in range(0, w + 8, 8)]
    c.put(c.mask(lambda p: p.line(sag, 4)), INK)
    c.put(c.mask(lambda p: p.line([(x, y - .8) for x, y in sag], 1.5)), (150, 156, 160))
    for x in (8, w - 8):
        c.put(c.mask(box(x - 8, 2, x + 8, 48)), TIMBER_DARK)
        c.put(c.mask(box(x - 6, 3, x + 1, 48)), TIMBER)
        c.put(c.mask(lambda p: p.ellipse(x, 13, 5)), RAIL_IRON)


def trolley(c, _kit):
    """A board that hangs from two wheels on the cable."""
    x0, x1, y = DECK
    for x in (48, 112):
        c.put(c.mask(lambda p: p.line([(x, 20), (24 if x < 80 else 136, y)], 3.6)), INK)
        c.put(c.mask(lambda p: p.line([(x, 20), (24 if x < 80 else 136, y)], 1.6)), (170, 132, 88))
        c.put(c.mask(lambda p: p.ellipse(x, 20, 10)), INK)
        c.put(c.mask(lambda p: p.ellipse(x, 20, 7.6)), RAIL_IRON)
        c.put(c.mask(lambda p: p.ellipse(x, 20, 2.6)), TIMBER_LIGHT)
    c.put(c.mask(box(46, 26, 114, 32)), INK)
    c.put(c.mask(box(x0, y, x1, y + 14)), TIMBER_DARK)
    c.put(c.mask(box(x0 + 1.5, y, x1 - 1.5, y + 9)), PLANK)
    c.put(c.mask(box(x0 + 1.5, y, x1 - 1.5, y + 2)), TIMBER_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 5, 2.2) for x in (24, 136)]), RAIL_IRON)


BENTS = (912, 848, 672, 544, 416, 224)

PIECES = {
    "frontier_high_vent": Piece((0, 0, 96, 256), vent, px=2.0, frames=12, frame_ms=60),
    "frontier_high_jet": Piece((0, 0, 240, 80), jet, px=2.0, frames=12, frame_ms=50),
    **{f"frontier_high_canyon_{n}": Piece((0, 0, w, 432), canyon(n, w)) for n, w in ((1, 568), (2, 888))},
    **{f"frontier_high_{name}": Piece((0, 0, w, h), cave(w, h))
       for name, w, h in (("tunnel", 1616, 144), ("cache", 144, 128), ("hole", 128, 112), ("link", 320, 128), ("way_out", 128, 144))},
    **{f"frontier_high_frame_{h}": Piece((0, 0, 112, h), frame(112, h)) for h in (400, 528)},
    "frontier_high_chimney": Piece((0, 0, 128, 560), cave(128, 560, -.05)),
    "frontier_high_chamber": Piece((0, 0, 960, 416), chamber),
    "frontier_high_still": Piece((0, 0, *STILL), still),
    "frontier_high_outcrop": Piece((0, 0, 176, 168), outcrop, px=2.0),
    "frontier_high_outcrop_empty": Piece((0, 0, 176, 168), empty_outcrop, px=2.0),
    "frontier_high_stream": Piece((0, 0, 176, 128), stream, px=2.0, frames=8, frame_ms=60),
    "frontier_high_arch": Piece((0, 0, 640, 384), arch),
    "frontier_flume_span": Piece((0, 0, 512, 72), span),
    "frontier_flume_boards": Piece((0, 0, 96, 16), boards, px=2.0),
    "frontier_flume_tank": Piece((0, 0, 208, 224), tank, px=2.0),
    "frontier_flume_cable": Piece((0, 0, 544, 48), cable),
    "frontier_flume_trolley": Piece((0, 0, *TROLLEY), trolley, px=2.0),
    **{f"frontier_flume_bent_{h}": Piece((0, 0, 96, h), frame(96, h)) for h in BENTS},
}
TARGETS = targets(PIECES, PAL)
SCENE_ASSETS = scene_assets(PIECES)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
def source_frame(target, row, index, density=1):
    return scene_frame(PIECES, PAL, target, row, index, density)
