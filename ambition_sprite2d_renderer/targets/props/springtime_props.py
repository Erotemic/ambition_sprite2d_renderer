"""Scenery of Springtime, the capital of the Evil dimension
(`docs/planning/game/springtime.md`).

White stone, one red, and blossom in each place that has room for it. The
buildings are all a little too large. The blossom is paper: look closely and
there is the wire. The regime's pictures are good; the Leader's own are only
careful; the pictures it does not allow are the ones with life in them.

A satire. The mark is the invented one of `evil_faction_mark`, and nobody's
face is drawn: the Leader's statue has a cloth over its head.

The rooms are written by `game/ambition_map_assets/ambition_content/generators/
springtime/make_specs.py`. A piece that stands alone is drawn on its own
ground, y 0. A wall is in the coordinates of its room.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ...evil_faction_mark import mark_points
from ._district_props import INK, Piece, targets
from ._town_kit import box, mix, scale

PAL = {
    "stone": (206, 194, 188), "stone_light": (244, 236, 228), "trim": (150, 122, 118), "dark": (34, 22, 28),
    "glass_top": (255, 226, 176), "glass_low": (214, 142, 104), "lamp": (255, 222, 170), "wood": (112, 72, 54),
    "leaf": (70, 104, 78), "iron": (60, 52, 60), "brass": (212, 170, 96), "glaze": (230, 220, 210),
}
MARBLE = (232, 222, 214)
MARBLE_DARK = (166, 146, 146)
SHADE = (112, 84, 92)
RED = (158, 22, 30)
RED_DARK = (98, 12, 22)
PINK = (244, 170, 190)
PINK_LIGHT = (255, 214, 222)
PINK_DARK = (194, 96, 126)
LEAF = PAL["leaf"]
LEAF_DARK = (38, 62, 52)
BARK = (74, 50, 50)
GOLD = PAL["brass"]
GOLD_DARK = (142, 102, 50)
IRON = PAL["iron"]
WOOD = PAL["wood"]
WOOD_DARK = (68, 42, 36)
DARK = PAL["dark"]

#: The walks of a building, over its ground: the cornice and the roof.
CORNICE, ROOF = 304, 480
#: Half of a building's front.
FRONT = 320
INTERIOR_FLOOR = 512


def mark(c, x, y, r, disc=MARBLE):
    c.put(c.mask(lambda p: p.ellipse(x, y, r)), disc)
    c.put(c.mask(lambda p: p.poly(mark_points((x, y), r * .8))), DARK)


def puffs(c, spots):
    """Blossom: a dark puff with its light on top, for each (x, y, r)."""
    c.put(c.mask(lambda p: [p.ellipse(x, y, r) for x, y, r in spots]), PINK_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x - r * .08, y - r * .12, r * .86, r * .8) for x, y, r in spots]), PINK)
    c.put(c.mask(lambda p: [p.ellipse(x - r * .22, y - r * .36, r * .5, r * .38) for x, y, r in spots]), PINK_LIGHT)


def flower(c, x, y, r, colour=PINK, turn=0.0):
    c.put(c.mask(lambda p: [p.ellipse(x + math.cos(turn + i * 1.2566) * r * .6, y + math.sin(turn + i * 1.2566) * r * .6, r * .46) for i in range(5)]), colour)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * .32)), GOLD)


def wreath(c, x, y, r):
    c.put(c.mask(lambda p: p.ring(x, y, r, r * .16)), LEAF)
    for i in range(12):
        a = i * math.pi / 6
        flower(c, x + math.cos(a) * r, y + math.sin(a) * r, r * .17, PINK if i % 2 else PINK_LIGHT, a)


def slab(c, x0, y0, x1, y1, colour=MARBLE):
    """A course of stone with its light edge."""
    c.put(c.mask(box(x0, y0, x1, y1)), colour)
    c.put(c.mask(box(x0, y0, x1, y0 + 3)), mix(colour, (255, 255, 255), .6))
    c.put(c.mask(box(x0, y1 - 3, x1, y1)), mix(colour, SHADE, .55))


def column(c, x, top, foot, w):
    h = w / 2
    shaft = c.mask(box(x - h, top + 14, x + h, foot - 12))
    c.put(shaft, MARBLE)
    c.put(c.mask(lambda p: [p.rect(x + k * h - 1, top + 16, x + k * h + 1, foot - 13) for k in (-.55, -.18, .18, .55)]), MARBLE_DARK)
    c.tone(shaft * np.clip((c.x - x) / h, 0, 1), -.30)
    slab(c, x - h - 6, top, x + h + 6, top + 14)
    slab(c, x - h - 6, foot - 12, x + h + 6, foot)


def carved(c, x0, y0, x1, y1):
    """A dark sign band. The room writes on it."""
    c.put(c.mask(box(x0, y0, x1, y1)), GOLD_DARK)
    c.put(c.mask(box(x0 + 3, y0 + 3, x1 - 3, y1 - 3)), RED_DARK)


def front(c, k, windows, door=True, parapet=True):
    """A building of the avenue: a plinth, giant columns, a cornice that is
    walked on, an attic over it, and a roof that is walked on."""
    k.ground = 0
    f = FRONT
    k.wall(-f + 16, -ROOF, f - 16, 0, MARBLE_DARK, "limestone", "wall")
    recess = c.mask(box(-f + 34, -CORNICE + 44, f - 34, -24))
    c.put(recess, (150, 112, 112))
    c.tone(recess * np.clip((c.y + CORNICE) / 150, 0, 1) * -1 + recess, -.18)
    for x in windows:
        k.window(x, -222, 58, 128, "arch", lit=.8, tag=f"w{x}")
    if door:
        k.door(0, 60, 112, RED, glass_lit=.8)
    for x in (-272, -184, -96, 96, 184, 272):
        column(c, x, -CORNICE + 40, -20, 34)
    slab(c, -f, -20, f, 0)
    # The cornice.
    slab(c, -f - 8, -CORNICE + 16, f + 8, -CORNICE + 42)
    slab(c, -f - 16, -CORNICE, f + 16, -CORNICE + 18)
    c.put(c.mask(lambda p: [p.rect(x, -CORNICE + 19, x + 8, -CORNICE + 26) for x in range(-f, f, 18)]), MARBLE_DARK)
    # The attic.
    slab(c, -f + 6, -ROOF, f - 6, -ROOF + 18)
    if parapet:
        for x in (-250, -150, 150, 250):
            k.window(x, -ROOF + 40, 46, 70, "rect", lit=.55, tag=f"a{x}")


def ministry(c, k):
    """The Ministry of Seasons."""
    front(c, k, (-228, -140, 140, 228), door=False)
    carved(c, -210, -CORNICE - 62, 210, -CORNICE - 16)
    wreath(c, 0, -ROOF + 74, 38)
    mark(c, 0, -ROOF + 74, 25)


def academy(c, k):
    """The Academy. It is older than the regime, and its windows are larger."""
    front(c, k, (-228, -140, 140, 228), door=False, parapet=False)
    # A studio roof of glass over the attic.
    glass = c.mask(box(-262, -ROOF + 26, 262, -CORNICE - 74))
    c.put(glass, (255, 222, 168))
    c.tone(glass * np.clip((c.y + ROOF) / 110, 0, 1), -.2)
    c.put(c.mask(lambda p: ([p.rect(x, -ROOF + 26, x + 5, -CORNICE - 74) for x in range(-262, 262, 58)], p.rect(-262, -ROOF + 62, 262, -ROOF + 66))), IRON)
    carved(c, -210, -CORNICE - 62, 210, -CORNICE - 16)
    # The old crest, a brush and a laurel. The new mark is bolted under it.
    for s in (-1, 1):
        c.put(c.mask(lambda p: [p.ellipse(s * (22 + i * 3), -150 - i * 9, 8, 4) for i in range(6)]), LEAF)
    c.put(c.mask(lambda p: p.line([(-14, -138), (12, -196)], 6)), WOOD)
    c.put(c.mask(lambda p: p.poly([(6, -192), (18, -188), (20, -212)])), RED)
    mark(c, 0, -128, 13)


def gallery(c, k):
    """The State Gallery, with a dome it did not need."""
    front(c, k, (-228, -140, 140, 228), door=False, parapet=False)
    top = -ROOF
    dome = c.mask(lambda p: p.poly([(170 * math.cos(a), top - 26 - 128 * math.sin(a)) for a in np.linspace(0, math.pi, 40)]))
    c.put(dome, (178, 74, 82))
    c.tone(dome * np.clip(c.x / 170, -1, 1), -.3)
    c.put(dome * c.mask(lambda p: [p.line([(x, top - 26), (x * .1, top - 160)], 3) for x in range(-170, 171, 34)]), RED_DARK)
    slab(c, -182, top - 30, 182, top)
    c.put(c.mask(lambda p: (p.rect(-14, top - 178, 14, top - 152), p.poly([(-19, top - 176), (19, top - 176), (0, top - 204)]))), GOLD)
    ped = c.mask(lambda p: p.poly([(-250, -CORNICE - 6), (250, -CORNICE - 6), (0, -CORNICE - 110)]))
    c.put(ped, MARBLE)
    c.put(c.mask(lambda p: p.line([(-250, -CORNICE - 6), (0, -CORNICE - 110), (250, -CORNICE - 6)], 9)), PAL["stone_light"])
    wreath(c, 0, -CORNICE - 52, 28)
    mark(c, 0, -CORNICE - 52, 18)
    carved(c, -190, -CORNICE + 48, 190, -CORNICE + 92)


def city_gate(c, k):
    """The gate of the city: two pylons and a lintel, with blossom on it."""
    k.ground = 0
    for s in (-1, 1):
        x0, x1 = sorted((s * 132, s * 236))
        k.wall(x0, -372, x1, 0, MARBLE_DARK, "limestone", f"pylon{s}")
        slab(c, x0 - 10, -20, x1 + 10, 0)
        slab(c, x0 - 12, -388, x1 + 12, -366)
        x = s * 184
        c.put(c.mask(lambda p: p.poly([(x - 30, -330), (x + 30, -330), (x + 30, -96), (x, -122), (x - 30, -96)])), RED)
        mark(c, x, -236, 22)
    slab(c, -250, -330, 250, -256)
    slab(c, -262, -344, 262, -328)
    carved(c, -122, -320, 122, -268)
    rng = c.rand("gate bloom")
    puffs(c, [(x + rng.uniform(-6, 6), -348 + rng.uniform(-7, 5), rng.uniform(10, 17)) for x in range(-120, 121, 15)])


def checkpoint(c, k):
    """The booth of the perspiration check, with a thermometer and a pole."""
    k.ground = 0
    k.wall(-58, -128, 58, 0, MARBLE, "plaster", "booth")
    k.window(-14, -104, 66, 52, "rect", lit=.8, tag="hatch")
    c.put(c.mask(box(-58, -34, 58, -24)), RED)
    slab(c, -70, -144, 70, -126, RED)
    c.put(c.mask(lambda p: (p.rect(36, -108, 46, -52), p.ellipse(41, -48, 9))), PAL["stone_light"])
    c.put(c.mask(lambda p: (p.rect(39.5, -72, 42.5, -50), p.ellipse(41, -48, 6))), (90, 150, 200))
    c.put(c.mask(box(76, -52, 88, 0)), IRON)
    pole = c.mask(lambda p: p.line([(82, -48), (176, -118)], 8))
    c.put(pole, PAL["stone_light"])
    c.put(pole * (np.mod(c.x, 28) < 14), RED)


def town_house(c, k):
    k.ground = 0
    k.wall(-150, -320, 150, 0, (236, 212, 206), "plaster", "house")
    slab(c, -158, -18, 158, 0)
    slab(c, -160, -176, 160, -160)
    slab(c, -168, -336, 168, -316)
    k.hipped(-150, 150, -334, 74, (128, 48, 56), overhang=18)
    k.door(0, 48, 92, RED, glass_lit=.7)
    for x in (-98, 98):
        k.window(x, -122, 48, 78, "rect", lit=.8, flowers=PINK, tag=f"g{x}")
    for x in (-98, 0, 98):
        k.window(x, -286, 46, 84, "arch", lit=.75, flowers=PINK, tag=f"u{x}")


def blossom_tree(c, k, t):
    """A tree that is always in flower. Wire goes round the branches, and the
    paper turns in the wind all at once."""
    sway = math.sin(t * 2 * math.pi)
    c.put(c.mask(lambda p: p.poly([(-13, 0), (13, 0), (7 + sway, -118), (-7 + sway, -118)])), BARK)
    ends = [(-62, -168), (-30, -196), (26, -200), (64, -166)]
    c.put(c.mask(lambda p: [p.line([(sway, -100), (x * .5 + sway * 2, y * .8), (x + sway * 4, y)], 8) for x, y in ends]), BARK)
    rng = c.rand("tree")
    spots = [(math.cos(a) * r + sway * 5, -186 + math.sin(a) * r * .6 + math.cos(t * 6.283 + a) * 1.2, s)
             for a, r, s in ((rng.uniform(0, 6.283), rng.uniform(10, 78), rng.uniform(19, 30)) for _ in range(26))]
    puffs(c, sorted(spots, key=lambda q: q[1]))
    c.put(c.mask(lambda p: [p.line([(-11, y), (11, y - 8)], 1.6) for y in range(-20, -112, -13)]), (206, 206, 214))
    # One spray hangs by its wire.
    x = 74 + sway * 7
    c.put(c.mask(lambda p: p.line([(66 + sway * 5, -170), (x, -128)], 1.6)), (206, 206, 214))
    flower(c, x, -122, 10, PINK_LIGHT, t * 6.283 / 5)


def flag(c, k, t):
    """A long red banner in a slow wind."""
    c.put(c.mask(box(-46, -300, 46, -292)), GOLD)
    def edge(y, s):
        d = (y + 292) / 200
        return s * 36 + math.sin(d * 5 - t * 6.283) * 7 * d
    ys = np.linspace(-292, -92, 24)
    foot = math.sin(5 - t * 6.283) * 7
    cloth = c.mask(lambda p: p.poly([(edge(y, -1), y) for y in ys] + [(foot, -112)] + [(edge(y, 1), y) for y in ys[::-1]]))
    c.put(cloth, RED)
    fold = np.sin((c.y + 292) / 200 * 5 - t * 6.283 + c.x * .05)
    c.tone(cloth * np.clip(fold, 0, 1), -.28)
    mark(c, edge(-214, 0), -214, 25)


def street_lamp(c, k):
    c.put(c.mask(lambda p: (p.rect(-4, -150, 4, 0), p.rect(-14, -10, 14, 0), p.rect(-26, -152, 26, -146))), IRON)
    for x in (-24, 24):
        c.put(c.mask(lambda p: p.ellipse(x, -164, 12)), PAL["lamp"])
        c.light(c.mask(lambda p: p.ellipse(x, -164, 24), blur=8), PAL["lamp"], .3)
    puffs(c, [(-9, -140, 8), (7, -143, 9), (0, -132, 7)])


def statue(c, k):
    """The Leader, larger than life, with a cloth over the head: the likeness
    is being improved. A scaffold board goes across at the shoulder."""
    slab(c, -86, -26, 86, 0)
    k.wall(-70, -112, 70, -26, MARBLE_DARK, "limestone", "plinth")
    slab(c, -78, -124, 78, -110)
    carved(c, -62, -92, 62, -48)
    stone = (196, 186, 184)
    c.put(c.mask(lambda p: (p.poly([(-30, -124), (-6, -124), (-3, -218), (-30, -218)]), p.poly([(30, -124), (6, -124), (3, -218), (30, -218)]))), scale(stone, .8))
    coat = c.mask(lambda p: p.poly([(-42, -168), (42, -168), (40, -300), (18, -316), (-18, -316), (-40, -300)]))
    c.put(coat, stone)
    c.tone(coat * np.clip(c.x / 42, 0, 1), -.35)
    c.put(c.mask(lambda p: ([p.ellipse(-7, y, 3) for y in (-200, -224, -248, -272)], p.rect(-41, -214, 41, -206))), scale(stone, .55))
    # One hand holds a palette. The other is on the hip.
    c.put(c.mask(lambda p: (p.line([(38, -296), (62, -254), (40, -220)], 15), p.line([(-38, -296), (-60, -250), (-84, -262)], 15))), scale(stone, .9))
    c.put(c.mask(lambda p: p.ellipse(-98, -268, 25, 14)), stone)
    for i, col in enumerate((RED, GOLD, PINK)):
        c.put(c.mask(lambda p: p.ellipse(-110 + i * 11, -272 + (i % 2) * 5, 4)), col)
    # The sheet: a round top, and it hangs past the shoulders in folds.
    hem = [(58 - i * 11.6, -262 - (14 if i % 2 else 0)) for i in range(11)]
    cloth = c.mask(lambda p: p.poly([(-20, -362), (0, -370), (20, -362), (31, -338), (46, -302)] + hem + [(-46, -302), (-31, -338)]))
    c.put(cloth, (250, 242, 230))
    c.put(cloth * c.mask(lambda p: [p.poly([(x * .3, -340), (x - 5, -262), (x + 6, -262)]) for x in (-46, -23, 0, 23, 46)]), (206, 188, 180))
    c.tone(cloth * np.clip(c.x / 58, 0, 1), -.2)


def fountain(c, k, t):
    """A fountain of pink water. Four jets, all the same."""
    slab(c, -150, -34, 150, 0)
    slab(c, -160, -44, 160, -32)
    c.put(c.mask(box(-142, -48, 142, -40)), (226, 130, 150))
    c.put(c.mask(lambda p: p.poly([(-16, -40), (16, -40), (10, -120), (-10, -120)])), MARBLE_DARK)
    slab(c, -58, -130, 58, -116)
    c.put(c.mask(lambda p: p.poly([(-54, -116), (54, -116), (22, -98), (-22, -98)])), MARBLE_DARK)
    for reach in (-118, -66, 66, 118):
        pts = [(reach * s, -134 - 150 * s * (1 - s) + 92 * s * s) for s in np.linspace(0, 1, 20)]
        c.put(c.mask(lambda p: p.line(pts, 7)), (238, 150, 168))
        for i in range(5):
            s = (i / 5 + t / 5) % 1
            c.put(c.mask(lambda p: p.ellipse(reach * s, -134 - 150 * s * (1 - s) + 92 * s * s, 5)), PINK_LIGHT)
        r = 5 + 9 * ((t * 2) % 1)
        c.put(c.mask(lambda p: p.ellipse(reach, -43, r, 2.4)), PINK_LIGHT, .8)


def hedge(half, high):
    def draw(c, k):
        body = c.mask(box(-half, -high, half, 0))
        c.put(body, LEAF)
        c.put(body * (c.noise("leaf", 7, 7, 2) > .52), scale(LEAF, .78))
        c.tone(body * np.clip((c.y + high) / high, 0, 1), -.35)
        c.put(c.mask(box(-half, -high, half, -high + 5)), mix(LEAF, (220, 240, 200), .45))
        rng = c.rand("hedge")
        for i in range(int(half * high / 700)):
            flower(c, rng.uniform(-half + 9, half - 9), rng.uniform(-high + 14, -10), 6, PINK_LIGHT if i % 3 else RED, i)
    return draw


def topiary_hound(c, k):
    """A hound cut from a hedge. It wears booties, as the law says."""
    k.wall(-34, -30, 34, 0, MARBLE, "plain", "tub")
    body = c.mask(lambda p: (p.ellipse(0, -96, 46, 25), p.ellipse(46, -132, 21, 17), p.poly([(56, -140), (84, -130), (58, -118)]),
                             p.poly([(32, -142), (38, -172), (48, -146)]), p.line([(-42, -104), (-66, -138)], 11),
                             [p.rect(x, -92, x + 12, -44) for x in (-38, -18, 14, 32)]))
    c.put(body, LEAF)
    c.put(body * (c.noise("leaf", 7, 7, 2) > .54), scale(LEAF, .76))
    c.put(c.mask(lambda p: [p.rect(x - 2, -46, x + 15, -31) for x in (-38, -18, 14, 32)]), RED)
    flower(c, 50, -134, 6, PINK_LIGHT)


def pavilion(c, k):
    """A round pavilion. Its roof is walked on."""
    slab(c, -128, -18, 128, 0)
    for x in (-108, -40, 40, 108):
        column(c, x, -150, -18, 18)
    slab(c, -140, -168, 140, -146)
    slab(c, -84, -188, 84, -168)
    rng = c.rand("pavilion")
    puffs(c, [(x, -146 + rng.uniform(-3, 8), rng.uniform(8, 13)) for x in range(-128, 129, 17)])


def bed(c, k):
    """A flower bed. Each flower has a stake with a number."""
    c.put(c.mask(box(-110, -10, 110, 0)), (70, 44, 42))
    slab(c, -116, -7, 116, 0)
    for i, x in enumerate(range(-98, 100, 28)):
        c.put(c.mask(lambda p: p.line([(x, -8), (x, -38)], 2)), (190, 190, 200))
        flower(c, x, -42, 11, (PINK, RED, PINK_LIGHT)[i % 3], 0)
        c.put(c.mask(box(x + 7, -26, x + 19, -17)), MARBLE)
        c.put(c.mask(lambda p: p.line([(x + 13, -17), (x + 13, -8)], 1.6)), WOOD)


def weed(c, k):
    """The one plant in the city that grew."""
    c.put(c.mask(lambda p: (p.poly([(-15, -22), (15, -22), (11, 0), (-11, 0)]), p.rect(-17, -26, 17, -20))), (176, 96, 66))
    c.put(c.mask(lambda p: (p.line([(0, -24), (-3, -46), (5, -66)], 3), p.line([(-1, -40), (-14, -52)], 2.4), p.line([(0, -48), (13, -56)], 2.4))), (104, 128, 60))
    c.put(c.mask(lambda p: [p.poly([(x, y), (x + dx, y - 7), (x + dx * 1.6, y + 3)]) for x, y, dx in ((-13, -52, -8), (12, -56, 9), (-2, -34, -9), (2, -30, 10))]), (120, 146, 68))
    c.put(c.mask(lambda p: p.ellipse(6, -70, 7)), (240, 206, 70))
    c.put(c.mask(lambda p: p.ellipse(6, -70, 3)), (190, 130, 40))


# Pictures. Each hangs with its middle at 0, 0.

def framed(w, h, paint, frame=GOLD):
    def draw(c, k):
        c.put(c.mask(box(-w / 2 - 9, -h / 2 - 9, w / 2 + 9, h / 2 + 9)), scale(frame, .62))
        c.put(c.mask(box(-w / 2 - 7, -h / 2 - 7, w / 2 + 5, h / 2 + 5)), frame)
        inside = c.mask(box(-w / 2, -h / 2, w / 2, h / 2))
        c.put(inside, MARBLE)
        paint(c, inside, w / 2, h / 2)
    return draw


def pic_valley(c, m, w, h):
    """The Academy's own manner: a huge calm valley, lit from the left, with
    a small white city that every line leads to. It is very good."""
    d = np.clip((c.y + h) / (2 * h), 0, 1)
    sky = np.stack([246 - 60 * (1 - d), 206 - 100 * (1 - d) + 10 * d, 160 - 30 * (1 - d)], -1).astype(np.float32)
    c.paint(m, sky)
    c.put(m * c.mask(lambda p: p.ellipse(-w * .35, -h * .1, h * .26)), (255, 240, 206))
    for y, col, bumps in ((.02, (196, 134, 132), 3), (.2, (136, 92, 106), 4), (.42, (76, 84, 80), 2)):
        pts = [(-w + 2 * w * i / 30, h * y - abs(math.sin(i / 30 * math.pi * bumps + y * 9)) * h * (.52 - y * .7)) for i in range(31)]
        c.put(m * c.mask(lambda p: p.poly(pts + [(w, h), (-w, h)])), col)
    c.put(m * c.mask(lambda p: p.poly([(-w * .5, h), (w * .22, h), (w * .1, h * .3), (w * .06, h * .3)])), (240, 196, 170))
    c.put(m * c.mask(lambda p: (p.rect(-w * .02, h * .16, w * .18, h * .32), p.ellipse(w * .08, h * .17, h * .11))), (252, 240, 226))


def pic_procession(c, m, w, h):
    """Identical figures with identical flowers. Look: one is out of step."""
    c.put(m, (244, 206, 170))
    c.put(m * c.mask(box(-w, h * .5, w, h)), (170, 110, 100))
    c.put(m * c.mask(lambda p: [p.rect(-w + i * w * .25, -h, -w + i * w * .25 + 7, h * .5) for i in range(9)]), (252, 238, 220))
    for i in range(9):
        x, y = -w * .86 + i * w * .215, (h * .12 if i == 6 else 0)
        c.put(m * c.mask(lambda p: (p.poly([(x - 7, h * .72 + y), (x + 7, h * .72 + y), (x + 5, -h * .08 + y), (x - 5, -h * .08 + y)]), p.ellipse(x, -h * .2 + y, 6))), (112, 44, 52))
        flower(c, x + 7, h * .06 + y, 5, PINK_LIGHT, 0)


def pic_leader(kind):
    """The Leader's watercolours. Careful, small and a little wrong."""
    def paint(c, m, w, h):
        c.put(m, (238, 230, 210))
        c.put(m * c.mask(box(-w, -h, w, h * .1), blur=3), (178, 200, 214), .7)
        if kind == "house":
            c.put(m * c.mask(box(-w, h * .4, w, h)), (150, 168, 120))
            c.put(m * c.mask(lambda p: p.poly([(-w * .5, h * .5), (w * .3, h * .5), (w * .3, -h * .1), (-w * .5, -h * .2)])), (220, 190, 150))
            c.put(m * c.mask(lambda p: p.poly([(-w * .6, -h * .15), (w * .4, -h * .08), (-w * .05, -h * .62)])), (166, 90, 70))
            c.put(m * c.mask(lambda p: ([p.rect(x * w, h * .02, x * w + 7, h * .2) for x in (-.4, -.16, .1)], p.rect(-w * .1, h * .28, w * .02, h * .5))), (90, 74, 70))
        elif kind == "hound":
            c.put(m * c.mask(box(-w, h * .5, w, h)), (190, 150, 130))
            c.put(m * c.mask(lambda p: (p.ellipse(-2, h * .16, w * .44, h * .22), p.ellipse(w * .44, -h * .22, w * .2, h * .2), p.poly([(w * .5, -h * .3), (w * .84, -h * .12), (w * .52, -h * .04)]),
                                       [p.rect(x * w, h * .2, x * w + 6, h * .58) for x in (-.4, -.2, .16, .34)], p.line([(-w * .42, h * .1), (-w * .72, -h * .3)], 5))), (210, 178, 120))
            c.put(m * c.mask(lambda p: [p.rect(x * w - 1, h * .5, x * w + 8, h * .64) for x in (-.4, -.2, .16, .34)]), RED)
            c.put(m * c.mask(lambda p: (p.ellipse(w * .5, -h * .26, 2.4), p.ellipse(w * .62, -h * .3, 2.4))), DARK)
        else:
            c.put(m * c.mask(lambda p: [p.ellipse(x * w, y * h, w * .22, h * .13) for x, y in ((-.5, -.5), (.1, -.6), (.6, -.38))]), (250, 248, 240))
            c.put(m * c.mask(box(-w, h * .3, w, h)), (110, 150, 170))
            c.put(m * c.mask(lambda p: (p.poly([(-20, h * .42), (18, h * .42), (12, h * .56), (-14, h * .56)]), p.line([(0, h * .42), (0, -h * .1)], 2))), (120, 80, 60))
    return paint


def pic_faces(c, m, w, h):
    c.put(m, (242, 176, 60))
    for x, y, r, a, b in ((-.3, -.1, .5, (40, 90, 160), (230, 80, 70)), (.35, .15, .55, (70, 160, 110), (250, 230, 200))):
        x, y, r = x * w, y * h, r * h
        c.put(m * c.mask(lambda p: p.poly([(x - r * .8, y - r), (x + r * .1, y - r * 1.1), (x, y + r), (x - r * .6, y + r * .8)])), a)
        c.put(m * c.mask(lambda p: p.poly([(x + r * .1, y - r * 1.1), (x + r * .9, y - r * .6), (x + r * .6, y + r * .7), (x, y + r)])), b)
        c.put(m * c.mask(lambda p: (p.ellipse(x - r * .3, y - r * .3, r * .2, r * .12), p.ellipse(x + r * .38, y - r * .05, r * .12, r * .22))), (252, 250, 240))
        c.put(m * c.mask(lambda p: (p.ellipse(x - r * .3, y - r * .3, 4), p.ellipse(x + r * .38, y - r * .05, 4), p.line([(x - r * .3, y + r * .5), (x + r * .4, y + r * .35)], 5))), DARK)


def pic_storm(c, m, w, h):
    c.put(m, (24, 30, 58))
    rng = c.rand("storm picture")
    for i in range(30):
        x, y = rng.uniform(-w, w), rng.uniform(-h, h)
        dx, dy = rng.uniform(-50, 50), rng.uniform(-24, 24)
        c.put(m * c.mask(lambda p: p.curve((x, y), (x + dx, y + dy)) if hasattr(p, "curve") else p.line([(x, y), (x + dx * .4, y + dy * 1.4), (x + dx, y + dy)], rng.uniform(3, 10))),
              ((240, 90, 60), (250, 210, 80), (70, 190, 200), (240, 240, 230), (200, 70, 150))[i % 5])


def pic_sweat(c, m, w, h):
    """The Perspiring Man. People faint in front of it."""
    c.put(m, (90, 170, 160))
    c.put(m * c.mask(lambda p: (p.poly([(-w * .7, h), (w * .7, h), (w * .4, h * .3), (-w * .4, h * .3)]), p.rect(-w * .16, h * .1, w * .16, h * .4), p.ellipse(0, -h * .14, w * .4, h * .42))), (226, 150, 112))
    c.put(m * c.mask(lambda p: (p.ellipse(-w * .15, -h * .2, 5), p.ellipse(w * .15, -h * .2, 5), p.line([(-w * .2, h * .06), (0, h * .13), (w * .2, h * .06)], 4))), DARK)
    drops = [(-.3, -.4), (.05, -.45), (.34, -.3), (-.38, -.05), (.4, .05), (-.24, .2), (.27, .28), (-.5, .7), (.1, .62), (.5, .8), (-.12, .85)]
    for x, y in drops:
        c.put(m * c.mask(lambda p: (p.ellipse(x * w, y * h, 5, 6), p.poly([(x * w - 5, y * h - 2), (x * w + 5, y * h - 2), (x * w, y * h - 13)]))), (214, 244, 255))


def pic_laugh(c, m, w, h):
    """A small man at a very large desk. No name is on the label."""
    c.put(m, (150, 40, 50))
    c.put(m * c.mask(box(-w, h * .1, w, h)), (84, 48, 40))
    c.put(m * c.mask(box(-w * .94, h * .1, w * .94, h * .22)), (150, 96, 60))
    c.put(m * c.mask(lambda p: (p.ellipse(0, -h * .06, 9), p.rect(-9, 0, 9, h * .1))), (236, 200, 170))
    c.put(m * c.mask(lambda p: p.poly([(-17, -h * .1), (17, -h * .1), (10, -h * .42), (-10, -h * .42)])), DARK)
    c.put(m * c.mask(lambda p: [p.line([(s * 9, h * .12), (s * w * .8, h * .02)], 4) for s in (-1, 1)]), (236, 200, 170))


def empty_nail(c, k):
    """The space that was kept for a picture nobody asked for."""
    c.put(c.mask(lambda p: ([p.line([(x0, y0), (x1, y1)], 2) for x0, y0, x1, y1 in ((-50, -38, -30, -38), (30, -38, 50, -38), (-50, 38, -30, 38), (30, 38, 50, 38), (-50, -38, -50, -20), (50, -38, 50, -20), (-50, 38, -50, 20), (50, 38, 50, 20))], p.ellipse(0, -28, 3))), MARBLE)


# The rooms inside.

def studio_wall(c, k):
    """The great studio of the Academy: north light, casts and a dais."""
    w, g = 1600, INTERIOR_FLOOR
    k.wall(0, 0, w, g, (214, 196, 184), "plaster", "studio")
    c.put(c.mask(box(0, 404, w, g)), (150, 112, 104))
    slab(c, 0, 396, w, 408)
    # The two middle bays have pictures and no window.
    for x in (120, 1140):
        pane = c.mask(box(x, 74, x + 240, 330))
        c.put(pane, (255, 226, 184))
        c.tone(pane * np.clip((c.y - 74) / 256, 0, 1), -.22)
        c.put(c.mask(lambda p: ([p.rect(x + i * 60 - 3, 70, x + i * 60 + 3, 334) for i in range(5)], [p.rect(x - 4, y, x + 244, y + 5) for y in (70, 158, 246, 330)])), IRON)
    for x in (72, 412, 752, 1092, 1432):
        column(c, x, 40, g, 34)
    slab(c, 0, 32, w, 46)


def gallery_wall(c, k):
    """The State Gallery: red silk, gold rails, a great deal of room."""
    w, g = 1600, INTERIOR_FLOOR
    k.wall(0, 0, w, g, (150, 34, 44), "plain", "silk")
    c.put(c.mask(lambda p: [p.ellipse(x + (y // 48 % 2) * 24, y, 6, 9) for y in range(80, 380, 48) for x in range(24, w, 48)]), (128, 24, 34))
    c.put(c.mask(box(0, 404, w, g)), MARBLE_DARK)
    slab(c, 0, 396, w, 410)
    c.put(c.mask(box(0, 66, w, 72)), GOLD)
    for x in (30, 540, 1060, 1570):
        column(c, x, 40, g, 42)
    slab(c, 0, 32, w, 46)


def cellar_wall(c, k):
    """The basement: whitewash, pipes, and one bulb each for the pictures."""
    w, g = 1600, INTERIOR_FLOOR
    k.wall(0, 0, w, g, (126, 118, 124), "brick", "cellar")
    c.tone(c.mask(box(0, 0, w, g)) * (c.noise("damp", 160, 90, 3) - .5), .3)
    c.put(c.mask(lambda p: (p.rect(0, 58, w, 72), p.rect(0, 84, w, 91), [p.rect(x, 50, x + 10, 98) for x in range(90, w, 200)])), scale(IRON, .8))
    for x in range(250, 1500, 220):
        c.put(c.mask(lambda p: p.rect(x - 1, 91, x + 1, 128)), DARK)
        c.put(c.mask(lambda p: p.ellipse(x, 134, 8)), (255, 236, 180))
        c.light(c.mask(lambda p: p.poly([(x - 8, 138), (x + 8, 138), (x + 86, 340), (x - 86, 340)]), blur=9), (255, 224, 160), .22)


def works_wall(c, k):
    """One bay of the Flower Works, under the gardens."""
    w, g = 700, INTERIOR_FLOOR
    k.wall(0, 0, w, g, (86, 70, 78), "brick", "works")
    c.put(c.mask(lambda p: (p.rect(0, 48, w, 66), [p.rect(x, 0, x + 26, g) for x in (0, 337, 674)])), scale(IRON, .75))
    for x in (110, 236, 450, 576):
        c.put(c.mask(lambda p: p.rect(x - 1, 66, x + 1, 112)), DARK)
        c.put(c.mask(lambda p: p.poly([(x - 22, 124), (x + 22, 124), (x + 8, 108), (x - 8, 108)])), RED)
        c.light(c.mask(lambda p: p.poly([(x - 18, 124), (x + 18, 124), (x + 80, 420), (x - 80, 420)]), blur=8), (255, 214, 160), .16)
    # Shelves of petals, by colour.
    for y in (236, 306):
        c.put(c.mask(box(48, y, 316, y + 8)), WOOD_DARK)
        for i, x in enumerate(range(60, 300, 42)):
            c.put(c.mask(box(x, y - 26, x + 32, y)), scale(WOOD, .9))
            puffs(c, [(x + 8, y - 29, 7), (x + 17, y - 32, 8), (x + 26, y - 29, 7)])
    # Reels of wire.
    for x in (420, 500, 580):
        c.put(c.mask(lambda p: p.ellipse(x, 280, 30)), WOOD)
        c.put(c.mask(lambda p: [p.ring(x, 280, r, 2) for r in (24, 19, 14)]), (206, 206, 214))
        c.put(c.mask(lambda p: p.ellipse(x, 280, 7)), DARK)


def ministry_wall(c, k):
    """One bay of the Ministry of Seasons: green paper, and doors to the
    departments that are not needed now."""
    w, g = 800, 640
    k.wall(0, 0, w, g, (176, 190, 176), "plain", "office")
    c.put(c.mask(lambda p: [p.rect(x, 48, x + 2, 520) for x in range(20, w, 40)]), (160, 174, 160))
    c.put(c.mask(box(0, 520, w, g)), (112, 84, 74))
    slab(c, 0, 510, w, 524)
    slab(c, 0, 32, w, 48)
    for x in (0, 780):
        c.put(c.mask(box(x, 48, x + 20, g)), MARBLE_DARK)
    # Two office doors, each with a plank nailed over it.
    for x in (250, 560):
        c.put(c.mask(box(x - 40, 512, x + 40, g)), (92, 66, 58))
        c.put(c.mask(box(x - 34, 520, x + 34, g)), (124, 90, 74))
        c.put(c.mask(box(x - 24, 532, x + 24, 572)), (214, 224, 220))
        c.put(c.mask(lambda p: p.line([(x - 52, 612), (x + 52, 582)], 12)), WOOD)
        c.put(c.mask(lambda p: [p.ellipse(x + s * 40, 597 - s * 11, 2.4) for s in (-1, 1)]), IRON)
    # A lamp on a rod for each door.
    for x in (250, 560):
        c.put(c.mask(lambda p: p.rect(x - 1, 48, x + 1, 150)), IRON)
        c.put(c.mask(lambda p: p.poly([(x - 26, 168), (x + 26, 168), (x + 12, 150), (x - 12, 150)])), LEAF_DARK)
        c.light(c.mask(lambda p: p.poly([(x - 24, 168), (x + 24, 168), (x + 110, 620), (x - 110, 620)]), blur=9), (255, 246, 214), .16)


def cabinet(c, k):
    """A filing cabinet for weather. It is as wide as what it hides."""
    c.put(c.mask(box(-32, -96, 32, 0)), (104, 122, 112))
    c.put(c.mask(box(-32, -96, 32, -91)), (170, 188, 176))
    for i, colour in enumerate((PINK, (244, 206, 90), (206, 112, 56), (170, 200, 224))):
        y = -86 + i * 21
        c.put(c.mask(box(-27, y, 27, y + 18)), (132, 150, 140))
        c.put(c.mask(box(-10, y + 4, 10, y + 11)), MARBLE)
        c.put(c.mask(box(-10, y + 4, -4, y + 11)), colour)
        c.put(c.mask(box(-7, y + 13, 7, y + 15)), IRON)


def season_dial(c, k):
    """The dial of the year. Its hand is nailed down."""
    r = 92
    c.put(c.mask(lambda p: p.ellipse(0, 0, r + 10)), GOLD_DARK)
    c.put(c.mask(lambda p: p.ellipse(0, 0, r + 6)), GOLD)
    for i, colour in enumerate((PINK, (240, 206, 96), (198, 104, 52), (186, 208, 226))):
        a0 = -math.pi * .75 + i * math.pi / 2
        c.put(c.mask(lambda p: p.poly([(0, 0)] + [(math.cos(a) * r, math.sin(a) * r) for a in np.linspace(a0, a0 + math.pi / 2, 16)])), colour)
    # Summer, autumn and winter are crossed out.
    for x, y in ((56, 0), (0, 56), (-56, 0)):
        c.put(c.mask(lambda p: [p.line([(x - 20, y - 20 * s), (x + 20, y + 20 * s)], 7) for s in (-1, 1)]), RED_DARK)
    flower(c, 0, -58, 18, PINK_LIGHT)
    c.put(c.mask(lambda p: p.poly([(-7, 0), (7, 0), (0, -46)])), DARK)
    c.put(c.mask(lambda p: p.ellipse(0, 0, 11)), DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, -24, 3.4) for x in (-3, 5)]), (210, 210, 220))


def leaf_case(c, k):
    """The evidence: one brown leaf, under glass."""
    c.put(c.mask(box(-34, -40, 34, 0)), RED_DARK)
    c.put(c.mask(box(-38, -46, 38, -38)), GOLD)
    c.put(c.mask(lambda p: (p.rect(-26, -92, 26, -46), p.ellipse(0, -92, 26, 18))), (214, 232, 236), .55)
    c.put(c.mask(lambda p: p.poly([(0, -92), (15, -76), (8, -58), (0, -54), (-9, -60), (-14, -76)])), (186, 98, 44))
    c.put(c.mask(lambda p: ([p.line([(0, -88), (0, -48)], 2)], [p.line([(0, y), (s * 9, y - 7)], 1.6) for y in (-62, -70) for s in (-1, 1)])), (116, 58, 30))
    c.put(c.mask(lambda p: p.line([(-16, -96), (-18, -62)], 3)), (255, 255, 255), .7)


def flower_belt(c, k, t):
    """The belt that carries spring upstairs. Its top is walked on."""
    c.put(c.mask(lambda p: [p.rect(x, -46, x + 12, 0) for x in (-206, -72, 62, 194)]), scale(IRON, .8))
    c.put(c.mask(box(-224, -64, 224, -44)), IRON)
    c.put(c.mask(lambda p: [p.rect(-224 + (i * 28 + t * 28) % 448, -64, -224 + (i * 28 + t * 28) % 448 + 4, -58) for i in range(16)]), (150, 140, 148))
    c.put(c.mask(lambda p: [p.ellipse(x, -54, 9) for x in (-212, 212)]), GOLD_DARK)
    for i in range(8):
        x = -196 + i * 56 + t * 56 - (448 if i * 56 + t * 56 > 420 else 0)
        c.put(c.mask(lambda p: p.line([(x, -64), (x, -78)], 2)), (206, 206, 214))
        flower(c, x, -84, 10, PINK if i % 2 else PINK_LIGHT, 0)


def valley(c, m):
    c.put(m, (246, 196, 150))
    c.put(m * c.mask(lambda p: p.poly([(36, -86), (58, -112), (76, -90), (96, -118), (116, -88), (116, -62), (36, -62)])), (150, 90, 104))
    c.put(m * c.mask(lambda p: p.poly([(50, -62), (90, -62), (80, -84), (76, -84)])), (250, 226, 196))


def one_weed(c, m):
    """Nettie Thorne's weed. Nobody told the robot that it is there."""
    c.put(m, (206, 224, 214))
    c.put(m * c.mask(lambda p: (p.line([(76, -62), (73, -84), (80, -106)], 4), p.poly([(74, -80), (56, -92), (60, -76)]), p.poly([(75, -88), (96, -98), (92, -82)]))), (110, 140, 62))
    c.put(m * c.mask(lambda p: p.ellipse(81, -112, 9)), (244, 206, 60))
    c.put(m * c.mask(lambda p: p.ellipse(81, -112, 4)), (190, 130, 40))


def painting_robot(c, k, t, picture=valley):
    """A robot apprentice at an easel. The picture is good. It paints, stops,
    and looks."""
    reach = math.sin(t * 4 * math.pi) if t < .75 else 0
    # The easel and the picture.
    c.put(c.mask(lambda p: (p.line([(44, 0), (66, -150)], 5), p.line([(108, 0), (86, -150)], 5), p.rect(36, -58, 116, -52))), WOOD)
    c.put(c.mask(box(32, -136, 120, -58)), MARBLE)
    m = c.mask(box(36, -132, 116, -62))
    picture(c, m)
    # The robot: a drum on one wheel, with a lens and a beret.
    c.put(c.mask(lambda p: p.ellipse(-24, -13, 13)), DARK)
    c.put(c.mask(lambda p: p.ellipse(-24, -13, 5)), GOLD)
    body = c.mask(lambda p: (p.rect(-46, -78, -2, -26), p.ellipse(-24, -78, 22, 6)))
    c.put(body, MARBLE)
    c.tone(body * np.clip((c.x + 24) / -22, 0, 1), -.35)
    c.put(c.mask(box(-46, -48, -2, -42)), RED)
    look = 2 if t < .75 else -3
    c.put(c.mask(lambda p: p.rect(-28, -92, -20, -80)), IRON)
    c.put(c.mask(lambda p: (p.rect(-44, -118, -4, -90), p.ellipse(-24, -118, 20, 8))), MARBLE)
    c.put(c.mask(lambda p: p.ellipse(-10 + look, -104, 9)), DARK)
    c.put(c.mask(lambda p: p.ellipse(-8 + look, -104, 5)), (120, 220, 230))
    c.put(c.mask(lambda p: (p.ellipse(-29, -126, 21, 8), p.rect(-31, -138, -28, -130))), RED)
    # The arm, with the brush.
    hx, hy = 24 + reach * 5, -96 + reach * 20
    c.put(c.mask(lambda p: p.line([(-10, -68), (12, -62), (hx, hy)], 7)), IRON)
    c.put(c.mask(lambda p: p.ellipse(12, -62, 5)), GOLD)
    c.put(c.mask(lambda p: p.line([(hx, hy), (hx + 15, hy - 3)], 3)), WOOD)
    c.put(c.mask(lambda p: p.ellipse(hx + 16, hy - 3, 3.4)), RED)


def rope(c, k):
    for x in (-60, 60):
        c.put(c.mask(lambda p: (p.rect(x - 3, -46, x + 3, 0), p.ellipse(x, -48, 6), p.rect(x - 11, -5, x + 11, 0))), GOLD)
    c.put(c.mask(lambda p: p.line([(-58 + i * 11.6, -42 + 17 * math.sin(i / 10 * math.pi)) for i in range(11)], 6)), RED)


def notice(half):
    """A notice board. The room writes on it."""
    def draw(c, k):
        carved(c, -half, -16, half, 16)
    return draw


def bench(c, k):
    slab(c, -62, -32, 62, -22)
    for x in (-50, 36):
        c.put(c.mask(box(x, -22, x + 14, 0)), MARBLE_DARK)


def fg(frame, draw):
    return Piece.foreground(frame, draw, ink=INK)


def picture(w, h, paint, frame=GOLD):
    return fg((-w / 2 - 12, -h / 2 - 12, w / 2 + 12, h / 2 + 12), framed(w, h, paint, frame))


SWAY = dict(frames=12, frame_ms=170, ink=INK)

PIECES: Dict[str, Piece] = {
    "springtime_ministry": fg((-344, -492, 344, 0), ministry),
    "springtime_academy": fg((-344, -492, 344, 0), academy),
    "springtime_gallery": fg((-344, -692, 344, 0), gallery),
    "springtime_city_gate": fg((-272, -396, 272, 0), city_gate),
    "springtime_checkpoint": fg((-80, -152, 188, 0), checkpoint),
    "springtime_house": fg((-184, -424, 184, 0), town_house),
    "springtime_tree": Piece((-128, -264, 128, 0), blossom_tree, **SWAY),
    "springtime_flag": Piece((-56, -304, 56, -84), flag, frames=12, frame_ms=130, ink=INK),
    "springtime_lamp": fg((-52, -192, 52, 0), street_lamp),
    "springtime_statue": fg((-132, -376, 100, 0), statue),
    "springtime_fountain": Piece((-168, -184, 168, 0), fountain, frames=10, frame_ms=90, ink=INK),
    "springtime_hedge_low": fg((-96, -68, 96, 0), hedge(92, 64)),
    "springtime_hedge_high": fg((-64, -132, 64, 0), hedge(60, 128)),
    "springtime_topiary": fg((-76, -180, 92, 0), topiary_hound),
    "springtime_pavilion": fg((-148, -196, 148, 0), pavilion),
    "springtime_bed": fg((-120, -60, 120, 0), bed),
    "springtime_weed": fg((-34, -84, 34, 0), weed),
    "springtime_notice_s": fg((-64, -20, 64, 20), notice(60)),
    "springtime_notice_m": fg((-104, -20, 104, 20), notice(100)),
    "springtime_notice_l": fg((-138, -20, 138, 20), notice(134)),
    "springtime_bench": fg((-68, -38, 68, 0), bench),
    "springtime_rope": fg((-76, -60, 76, 0), rope),
    "springtime_pic_valley": picture(260, 150, pic_valley),
    "springtime_pic_procession": picture(220, 120, pic_procession),
    "springtime_pic_leader_house": picture(92, 68, pic_leader("house")),
    "springtime_pic_leader_hound": picture(92, 68, pic_leader("hound")),
    "springtime_pic_leader_boat": picture(92, 68, pic_leader("boat")),
    "springtime_pic_faces": picture(150, 110, pic_faces, WOOD),
    "springtime_pic_storm": picture(170, 120, pic_storm, WOOD),
    "springtime_pic_sweat": picture(110, 140, pic_sweat, WOOD),
    "springtime_pic_desk": picture(160, 110, pic_laugh, WOOD),
    "springtime_empty_nail": fg((-56, -44, 56, 44), empty_nail),
    "springtime_studio_wall": Piece((0, 0, 1600, INTERIOR_FLOOR), studio_wall),
    "springtime_gallery_wall": Piece((0, 0, 1600, INTERIOR_FLOOR), gallery_wall),
    "springtime_cellar_wall": Piece((0, 0, 1600, INTERIOR_FLOOR), cellar_wall),
    "springtime_works_wall": Piece((0, 0, 700, INTERIOR_FLOOR), works_wall),
    "springtime_ministry_wall": Piece((0, 0, 800, 640), ministry_wall),
    "springtime_cabinet": fg((-36, -100, 36, 0), cabinet),
    "springtime_dial": fg((-106, -106, 106, 106), season_dial),
    "springtime_leaf": fg((-42, -114, 42, 0), leaf_case),
    "springtime_belt": Piece((-232, -104, 232, 0), flower_belt, frames=8, frame_ms=110, ink=INK),
    "springtime_robot": Piece((-60, -160, 132, 0), painting_robot, frames=16, frame_ms=140, ink=INK),
    "springtime_robot_astray": Piece((-60, -160, 132, 0), lambda c, k, t: painting_robot(c, k, t, one_weed), frames=16, frame_ms=140, ink=INK),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
