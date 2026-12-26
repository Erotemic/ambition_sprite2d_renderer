"""Draw the speedway of the West Salt Plain: the rocket sled and its trestle,
the arches over it, the timekeeper's tower, and the cavern of great crystals.

Each piece is in its own coordinates, its top left at (0, 0). The sizes are
those of `generators/frontier/salt_speedway.py`. The sled is the moving
platform that `platform_looks.ron` lays it on.
"""

from __future__ import annotations

import math

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box, scale
from .frontier_salt_works import (
    CREAM, DEEP, INK, IRON_LIGHT, LAMP, LAMP_CORE, ROSE, ROSE_DARK, ROSE_LIGHT, RUST, WHITE,
    _crust, _crystal, _post, _salt_wall,
)
from .frontier_slice_props import _RAIL_GLYPHS as GLYPHS, PAL, PLANK, PLANK_DARK, RAIL_IRON

RED, RED_DARK = (196, 62, 50), (134, 38, 42)
CRYSTAL, CRYSTAL_LIGHT, CRYSTAL_DARK = (214, 206, 226), (250, 248, 255), (142, 126, 168)
FLAME = (255, 168, 72)

#: The sled: its frame, and its deck `(x0, x1, y)`.
SLED = (272, 96)
SLED_DECK = (72, 232, 44)
#: The great crystals: the frame, and the line that a traveler walks on.
BEAMS = {
    "west": ((784, 424), (48, 328), (736, 24)),
    "east": ((640, 296), (48, 200), (592, 24)),
    "landing": ((240, 72), (44, 8), (196, 8)),
    "end": ((104, 56), (36, 8), (68, 8)),
}


def sled(c, _kit, t):
    """A rocket on runners, with a deck on its back and a flame that does not
    go out."""
    x0, x1, y = SLED_DECK
    beat = c.rand("flame", int(t * 6))
    long = beat.uniform(34, 52)
    for width, reach, colour in ((14, long, FLAME), (9, long * .7, LAMP), (4.5, long * .45, LAMP_CORE)):
        c.put(c.mask(lambda p: p.poly([(54, 58 - width), (54, 58 + width), (54 - reach, 58 + beat.uniform(-3, 3))]), blur=.6), colour, .92)

    def still(s):
        # The runners and their struts.
        s.put(s.mask(lambda p: [p.line([(76, 90), (238, 90), (252, 80)], 7), *(p.line([(x, 66), (x + d, 88)], 6) for x, d in ((96, -8), (150, 6), (208, 8)))]), INK)
        s.put(s.mask(lambda p: [p.line([(77, 90), (237, 90), (250, 81)], 3.6), *(p.line([(x, 66), (x + d, 88)], 3) for x, d in ((96, -8), (150, 6), (208, 8)))]), IRON_LIGHT)
        # The rocket.
        hull = [(62, 46), (226, 46), (250, 52), (268, 60), (250, 68), (226, 74), (62, 74)]
        s.put(s.mask(lambda p: p.line([*hull, hull[0]], 5)), INK)
        body = s.mask(lambda p: p.poly(hull))
        s.put(body, CREAM)
        s.tone(body * np.clip((s.y - 58) / 16, 0, 1), -.3)
        s.put(body * s.mask(box(226, 40, 272, 80)), RED)
        s.put(body * s.mask(lambda p: [p.rect(100, 40, 116, 80), p.rect(122, 40, 127, 80)]), RED)
        s.put(s.mask(box(48, 43, 66, 77)), INK)
        s.put(s.mask(box(51, 46, 64, 74)), RAIL_IRON)
        fin = [(66, 46), (58, 14), (76, 14), (100, 46)]
        s.put(s.mask(lambda p: p.line([*fin, fin[0]], 5)), INK)
        s.put(s.mask(lambda p: p.poly(fin)), RED)
        s.put(s.mask(lambda p: p.poly([(88, 46), (76, 18), (72, 18), (80, 46)])), RED_DARK)
        # The deck on its back.
        s.put(s.mask(box(x0 - 2, y - 2, x1 + 2, y + 9)), INK)
        s.put(s.mask(box(x0, y, x1, y + 7)), PLANK)
        s.put(s.mask(lambda p: [p.rect(x, y, x + 1.6, y + 7) for x in range(x0 + 14, x1, 18)]), PLANK_DARK)
        s.put(s.mask(lambda p: [p.ellipse(x, 60, 1.6) for x in range(136, 224, 11)]), RAIL_IRON)
        # A grab rail at the front.
        s.put(s.mask(lambda p: p.line([(x1 - 10, y), (x1 - 4, y - 20), (x1 - 16, y - 20)], 4)), INK)
        s.put(s.mask(lambda p: p.line([(x1 - 10, y), (x1 - 4, y - 20), (x1 - 16, y - 20)], 1.8)), LAMP)

    c.still("sled", still)


def trestle(c, _kit):
    """A part of the sled's trestle: a deck with a rail on it, over bents."""
    w, h = 512, 168
    for x in (0, 128, 256, 384):
        for a, b in (((x + 46, 24), (x + 26, h)), ((x + 82, 24), (x + 102, h))):
            c.put(c.mask(lambda p: p.line([a, b], 11)), INK)
            c.put(c.mask(lambda p: p.line([a, b], 7.4)), PLANK)
        c.put(c.mask(lambda p: [p.line([(x + 40, 62), (x + 100, 136)], 5), p.line([(x + 88, 62), (x + 28, 136)], 5)]), INK)
        c.put(c.mask(lambda p: [p.line([(x + 40, 62), (x + 100, 136)], 2.6), p.line([(x + 88, 62), (x + 28, 136)], 2.6)]), PLANK_DARK)
        c.put(c.mask(lambda p: p.line([(x + 14, h - 1), (x + 114, h - 1)], 7)), WHITE)
    c.put(c.mask(box(0, 7, w, 26)), INK)
    c.put(c.mask(box(0, 13, w, 24)), PLANK)
    c.put(c.mask(lambda p: [p.rect(x, 13, x + 1.8, 24) for x in range(6, w, 16)]), PLANK_DARK)
    c.put(c.mask(box(0, 8, w, 12)), IRON_LIGHT)
    c.put(c.mask(box(0, 8, w, 9.4)), WHITE, .6)


def step(h):
    """A block of cut salt to step up on."""

    def draw(c, _kit):
        w = 64
        c.put(c.mask(box(0, 0, w, h)), INK)
        body = c.mask(box(2, 2, w - 2, h))
        c.put(body, ROSE_LIGHT)
        c.tone(body * np.clip((c.x - 30) / 30, 0, 1), -.22)
        for y in range(28, h, 28):
            c.put(body * c.mask(lambda p: p.line([(0, y), (w, y + 1)], 2)), ROSE_DARK, .8)
            c.put(body * c.mask(lambda p: p.line([((20 if y % 56 else 42), y), ((20 if y % 56 else 42), y + 28)], 1.8)), ROSE_DARK, .7)
        _crust(c, 1, w - 1, 1, h, 8)

    return draw


def arch(c, _kit):
    """An arch of salt over the sled's rails, white where riders have hit it."""
    w, h = 256, 352
    rng = c.rand("arch")
    outer = [(22, h), (30, 210), (18, 120), (44, 52), (96, 26), (150, 20), (206, 40), (238, 104), (230, 210), (240, h)]
    inner = [(190, h), (180, 230), (186, 150), (176, 122), (80, 120), (70, 152), (78, 236), (68, h)]
    shape = [*outer, *inner]
    c.put(c.mask(lambda p: p.line([*shape, shape[0]], 5)), INK)
    body = c.mask(lambda p: p.poly(shape))
    c.put(body, CREAM)
    for n in range(26):
        y = 26 + n * 13 + rng.uniform(-3, 3)
        c.put(body * c.mask(lambda p: p.line([(x, y + 7 * math.sin(x / 40 + n * .3)) for x in range(0, w + 8, 8)], rng.uniform(2, 7))), rng.choice((ROSE, ROSE_LIGHT, WHITE, ROSE_LIGHT)), .75)
    c.tone(body * np.clip((c.y - 60) / 60, 0, 1) * (c.y < 124), -.24)
    c.tone(body * np.clip((c.x - 196) / 40, 0, 1), -.2)
    # Two rows of warning paint on the beam's foot.
    band = body * c.mask(box(78, 104, 180, 121))
    c.put(band, LAMP)
    c.put(band * c.mask(lambda p: [p.poly([(x, 121), (x + 9, 121), (x + 21, 104), (x + 12, 104)]) for x in range(66, 180, 20)]), INK)
    for x, y in ((40, h - 6), (58, h - 4), (204, h - 5), (226, h - 7)):
        _crystal(c, x, y, rng.uniform(6, 11), rng.uniform(-.4, .4))


def _spar(c, a, b, wide, tag, strength=1.0):
    """One great crystal from `a` to `b`: a long prism with three faces and a
    slanted tip at each end."""
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    nx, ny = (-uy, ux) if ux > 0 else (uy, -ux)
    at = lambda along, across: (ax + ux * along + nx * across, ay + uy * along + ny * across)
    tip = wide * .8
    outline = [at(tip * .4, 0), at(length - tip * .7, 0), at(length, wide * .45), at(length - tip * .3, wide), at(tip * .8, wide), at(0, wide * .55)]
    c.put(c.mask(lambda p: p.line([*outline, outline[0]], 5)), INK, strength)
    body = c.mask(lambda p: p.poly(outline))
    c.put(body, CRYSTAL, strength)
    c.put(body * c.mask(lambda p: p.poly([at(0, -2), at(length, -2), at(length, wide * .28), at(0, wide * .28)])), CRYSTAL_LIGHT, strength)
    c.put(body * c.mask(lambda p: p.poly([at(0, wide * .68), at(length, wide * .68), at(length, wide + 2), at(0, wide + 2)])), CRYSTAL_DARK, strength * .85)
    rng = c.rand("spar", tag)
    glints = [(rng.uniform(tip, length - tip * 2), rng.uniform(.3, .62) * wide, rng.uniform(20, 90)) for _ in range(int(length / 60) + 1)]
    c.put(body * c.mask(lambda p: [p.line([at(x, y), at(x + run, y)], 1.8) for x, y, run in glints]), CRYSTAL_LIGHT, .8 * strength)
    c.put(body * c.mask(lambda p: [p.line([at(x + 20, y + 5), at(x + 34, y + wide * .24)], 1.5) for x, y, _ in glints[::2]]), CRYSTAL_DARK, .8 * strength)


def beam(n):
    """A great crystal that a traveler walks on."""
    size, foot, head = BEAMS[n]

    def draw(c, _kit):
        left, right = sorted((foot, head))
        ux, uy = right[0] - left[0], right[1] - left[1]
        k = (40 if n in ("west", "east") else 32) / math.hypot(ux, uy)
        _spar(c, (left[0] - ux * k, left[1] - uy * k), (right[0] + ux * k, right[1] + uy * k), min(58, size[1] - 12), n)

    return draw


def cavern(c, _kit):
    """The cavern: a dark cut in the salt, with crystals as long as a train
    that go from wall to wall behind one another."""
    w, h = 1792, 544
    wall, rng = _salt_wall(c, w, h, "cavern", -.5)
    c.tint(wall, (54, 40, 78), .5)
    far = [((60, 560), (330, 60), 26), ((420, 30), (760, 520), 30), ((980, 560), (720, 40), 24), ((1420, 200), (1010, 520), 28), ((130, 40), (30, 420), 22), ((1240, 20), (1400, 470), 26), ((560, 540), (640, 260), 20), ((1700, 30), (1480, 530), 30), ((1640, 560), (1770, 260), 22)]
    for n, (a, b, wide) in enumerate(far):
        _spar(c, a, b, wide, ("far", n), .55)
    c.tint(wall, (70, 54, 98), .34)
    for x, y, r in ((300, 380, 170), (900, 300, 210), (1260, 420, 150), (1600, 320, 160)):
        c.light(c.mask(lambda p: p.ellipse(x, y, r * .6), blur=r * .3), (190, 170, 255), .32)
    # Clusters that grow from the floor and the roof.
    for base, side in ((h, -1), (0, 1)):
        for _ in range(15):
            x, long, lean = rng.uniform(20, w - 20), rng.uniform(26, 92), rng.uniform(-34, 34)
            _spar(c, (x, base + 10 * -side), (x + lean, base + side * long), rng.uniform(9, 17), ("near", x), .9)


def gap(tag):
    """The far wall of a way through the ground."""

    def draw(c, _kit):
        w, h = 96, 128
        wall, _ = _salt_wall(c, w, h, tag, -.4)
        c.tint(wall * np.clip(c.y / h, 0, 1), (54, 40, 78), .6)
        _crust(c, 0, w, 0, tag, 12)

    return draw


def salt_flag(pen, t):
    """The chequered flag of the tower, which flies west from x 193."""
    cloth = TL.Cloth(t, 194, 4, -47, 28, wave=4)

    def marks(f):
        for i in range(6):
            for j in range(4):
                if (i + j) % 2:
                    pen.fill(f.area([(i / 6, j / 4), ((i + 1) / 6, j / 4), ((i + 1) / 6, (j + 1) / 4), (i / 6, (j + 1) / 4)]), INK)

    cloth.draw(pen, [(0, 0), (1, 0), (1, 1), (0, 1)], WHITE, ink=1.6, marks=marks)


def tower(c, _kit):
    """The timekeeper's tower: a frame up to the rails, a clock, the
    pole of the flag, and the hut at its head."""
    w, h = 208, 664
    for x in (20, 104, 188):
        _post(c, x, 40, h, 9)
    for n, y in enumerate(range(116, h, 110)):
        c.put(c.mask(lambda p: [p.line([(20, y), (104, y + 96)], 4.6), p.line([(188, y), (104, y + 96)], 4.6)]), INK)
        c.put(c.mask(lambda p: [p.line([(20, y), (104, y + 96)], 2.2), p.line([(188, y), (104, y + 96)], 2.2)]), PLANK_DARK)
    # The clock faces the track.
    c.put(c.mask(lambda p: p.ellipse(104, 70, 31)), INK)
    c.put(c.mask(lambda p: p.ellipse(104, 70, 27)), CREAM)
    c.put(c.mask(lambda p: [p.line([(104 + 21 * math.cos(a), 70 + 21 * math.sin(a)), (104 + 25 * math.cos(a), 70 + 25 * math.sin(a))], 2) for a in np.linspace(0, math.tau, 13)[:-1]]), INK)
    c.put(c.mask(lambda p: [p.line([(104, 70), (104, 50)], 2.6), p.line([(104, 70), (119, 76)], 2.6)]), RED)
    c.put(c.mask(lambda p: p.line([(190, 60), (196, 2)], 4)), INK)
    # The flag moves: `frontier_salt_flag`.


def stand_bunting(pen, t):
    """The flags on the line of the grandstand. The hat hides one place."""
    for n in (0, 2, 3, 4):
        x, y = 184 + n * 24, 32 - n * 4.4
        at = TL.hanging(t, n * 1.1, x, y, 4.4, 14)
        pen.shape(TL.poly([at(0, 0), at(15, -2.8), at(12, 5), at(9, 13), at(4.4, 6)]), RED if n % 2 else CREAM, ink=1.5, shade=(3, 1), lit=0)


def stand(c, _kit):
    """A grandstand in four steps, with nobody on it but a hat."""
    w, h = 320, 128
    for n in range(4):
        x, y = 80 * n, h - 32 * (n + 1)
        if n < 3:
            c.put(c.mask(box(x, y, w, y + 32)), INK)
            c.put(c.mask(box(x + 2, y + 9, w - 2, y + 32)), scale(PLANK_DARK, .8))
            c.put(c.mask(lambda p: [p.rect(k, y + 9, k + 3, y + 32) for k in range(x + 12, w, 34)]), INK)
            c.put(c.mask(box(x + 1, y + 1.4, w - 1, y + 9)), PLANK)
    c.put(c.mask(lambda p: [p.line([(300, 34), (300, 6)], 4), p.line([(170, 34), (300, 10)], 2)]), INK)
    # The flags on the line move: `frontier_salt_bunting`.
    c.put(c.mask(lambda p: [p.ellipse(216, 30, 17, 4), p.poly([(207, 29), (209, 17), (223, 17), (225, 29)])]), INK)


def hermitage(c, _kit):
    """The hermit's house: a tin can as big as a wagon, on its side, with a
    door cut in it."""
    w, h = 192, 112
    c.put(c.mask(lambda p: [p.rect(24, 12, 164, 108), p.ellipse(24, 60, 18, 48), p.ellipse(164, 60, 18, 48)]), INK)
    can = c.mask(lambda p: [p.rect(24, 15, 164, 105), p.ellipse(24, 60, 15, 45)])
    c.put(can, IRON_LIGHT)
    c.put(can * c.mask(box(44, 0, 146, h)), RED)
    c.put(can * c.mask(box(44, 40, 146, 78)), CREAM)
    text, x = "BEANS", 54
    strokes = []
    for letter in text:
        strokes += [[(x + px * 15, 47 + py * 22) for px, py in stroke] for stroke in GLYPHS.get(letter, [])]
        x += 17.5
    c.put(c.mask(lambda p: [p.line(stroke, 3) for stroke in strokes]), RED_DARK)
    c.tone(can * np.clip((c.y - 60) / 45, -1, 1), -.34)
    c.put(can * c.mask(lambda p: [p.line([(x, 14), (x, 106)], 1.4) for x in (28, 34, 40, 150, 156)]), INK, .55)
    c.put(c.mask(lambda p: p.ellipse(164, 60, 15, 45)), scale(RAIL_IRON, .7))
    c.put(c.mask(lambda p: [p.ellipse(164, 60, 11, 38)]), (30, 24, 34))
    c.light(c.mask(lambda p: p.ellipse(164, 70, 9, 22), blur=4), LAMP, .8)
    lid = [(172, 14), (190, 4), (188, 60), (178, 66)]
    c.put(c.mask(lambda p: p.line([*lid, lid[0]], 3.4)), INK)
    c.put(c.mask(lambda p: p.poly(lid)), IRON_LIGHT)
    # Its chimney, and the salt that has blown against it.
    c.put(c.mask(lambda p: [p.line([(70, 16), (70, 0)], 9), p.line([(62, 2), (78, 2)], 5)]), INK)
    c.put(c.mask(lambda p: p.line([(70, 16), (70, 4)], 5)), RUST)
    _crust(c, 4, 176, 103, "can", 9)


PIECES = {
    "frontier_salt_sled": Piece((0, 0, *SLED), sled, px=2.0, frames=6, frame_ms=60),
    "frontier_salt_trestle": Piece((0, 0, 512, 168), trestle),
    **{f"frontier_salt_step_{h}": Piece((0, 0, 64, h), step(h)) for h in (56, 112)},
    "frontier_salt_arch": Piece((0, 0, 256, 352), arch),
    "frontier_salt_cavern": Piece((0, 0, 1792, 544), cavern),
    "frontier_salt_crack": Piece((0, 0, 96, 128), gap("crack")),
    "frontier_salt_way_out": Piece((0, 0, 96, 128), gap("way out")),
    **{f"frontier_salt_beam_{n}": Piece((0, 0, *size), beam(n)) for n, (size, _, _) in BEAMS.items()},
    "frontier_salt_tower": Piece((0, 0, 208, 664), tower),
    "frontier_salt_flag": TL.body((140, -6, 198, 42), TL.loop(salt_flag), px=4, frames=14, frame_ms=80),
    "frontier_salt_stand": Piece((0, 0, 320, 128), stand, body=(0, 6, 320, 128)),
    "frontier_salt_bunting": TL.body((178, 6, 306, 52), TL.loop(stand_bunting), px=4, frames=14, frame_ms=100),
    "frontier_salt_hermitage": Piece((0, 0, 192, 112), hermitage),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import scene_assets, scene_frame

SCENE_ASSETS = scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return scene_frame(PIECES, PAL, target, row, index, density)
