"""Scenery of Springtime, the capital of the Evil dimension
(`docs/planning/game/springtime.md`).

White stone, one red, and blossom in each place that has room for it. The
buildings are all a little too large, their columns bulge with pride, and
nothing is quite straight. The blossom is paper: look closely and there is the
wire. The regime's pictures are good; the Leader's own are only careful; the
pictures it does not allow are the ones with life in them.

It is drawn as a cartoon: a bold contour, flat colours and a hard shade
(`_toon_pen`). The walls inside have no contour, so that what stands before
them is seen first. The paintings are paint, and have no ink.

A satire. The mark is the invented one of `evil_faction_mark`, and nobody's
face is drawn: the Leader's statue has a cloth over its head.

The rooms are written by `game/ambition_map_assets/ambition_content/generators/
springtime/make_specs.py`. A piece that stands alone is drawn on its own
ground, y 0. A wall is in the coordinates of its room.
"""

from __future__ import annotations

import math
import random
from typing import Dict

import numpy as np

from ...evil_faction_mark import mark_points
from ._district_props import Piece, targets
from ._toon_pen import Toon, arch, blend, box, oval, path, poly, spiral, toon
from ._town_kit import box as cbox, scale

PAL = {
    "stone": (206, 194, 188), "stone_light": (244, 236, 228), "trim": (150, 122, 118), "dark": (34, 22, 28),
    "glass_top": (255, 226, 176), "glass_low": (214, 142, 104), "lamp": (255, 222, 170), "wood": (112, 72, 54),
    "leaf": (70, 104, 78), "iron": (60, 52, 60), "brass": (212, 170, 96), "glaze": (230, 220, 210),
}
#: The contour, and what a shade and a light lean to.
CONTOUR, COOL, WARM = (52, 20, 40), (112, 62, 118), (255, 252, 236)
MARBLE = (246, 232, 214)
MARBLE_DARK = (206, 182, 188)
RECESS = (166, 104, 122)
RED = (196, 34, 44)
RED_DARK = (118, 16, 34)
PINK = (250, 150, 182)
PINK_LIGHT = (255, 206, 220)
PINK_DARK = (212, 84, 130)
LEAF = (78, 148, 96)
LEAF_DARK = (38, 92, 80)
BARK = (126, 78, 72)
GOLD = (240, 186, 78)
GOLD_DARK = (172, 112, 46)
IRON = (84, 72, 92)
WOOD = (166, 104, 66)
WOOD_DARK = (104, 60, 48)
WIRE = (226, 226, 238)
DARK = PAL["dark"]
GLASS = ((255, 238, 178), (255, 190, 120), (238, 140, 112))
SMOKE = (92, 60, 92)

#: The walks of a building, over its ground: the cornice and the roof.
CORNICE, ROOF = 304, 480
#: Half of a building's front.
FRONT = 320
INTERIOR_FLOOR = 512


def T(draw):
    return toon(draw, CONTOUR, COOL, WARM)


# Small parts.

def mark(p, x, y, r, disc=MARBLE):
    p.shape(oval(x, y, r), disc, max(1.2, r * .09), r * .14, r * .08)
    p.fill(poly(mark_points((x, y), r * .8)), DARK)


def flower(p, x, y, r, colour=PINK, turn=0.0, ink=1.6):
    at = [(x + math.cos(turn + i * 1.2566) * r * .56, y + math.sin(turn + i * 1.2566) * r * .56) for i in range(5)]
    p.fill(" ".join(oval(a, b, r * .46 + ink) for a, b in at), CONTOUR, turn=' fill-rule="nonzero"')
    p.fill(" ".join(oval(a, b, r * .46) for a, b in at), colour, turn=' fill-rule="nonzero"')
    p.fill(" ".join(oval(a - r * .08, b - r * .12, r * .2) for a, b in at), blend(colour, WARM, .6))
    p.fill(oval(x, y, r * .3 + ink * .5), CONTOUR)
    p.fill(oval(x, y, r * .3), GOLD)


def leaf(p, x, y, r, turn, colour=LEAF, ink=1.6):
    c, s = math.cos(turn), math.sin(turn)
    def q(a, b):
        return x + a * c - b * s, y + a * s + b * c
    (x1, y1), (x2, y2), (x3, y3) = q(r * .5, -r * .42), q(r, 0), q(r * .5, r * .42)
    p.shape(f"M {x},{y} Q {x1},{y1} {x2},{y2} Q {x3},{y3} {x},{y} Z", colour, ink, r * .1, 0)
    p.line(f"M {x},{y} L {q(r * .7, 0)[0]},{q(r * .7, 0)[1]}", ink * .55)


def bloom(p, tag, x0, x1, y, r=11, colour=PINK, sag=0.0, wire=True, flowers=True):
    """A swag of paper blossom on its wire, from x0 to x1."""
    rng = random.Random(str(tag))
    n = max(3, round((x1 - x0) / (r * 1.25)))
    at = lambda s: (x0 + (x1 - x0) * s, y + sag * 4 * s * (1 - s))
    for i in range(0, n + 1, 2):
        a, b = at(i / n)
        leaf(p, a, b + r * .3, r * 1.5, rng.uniform(.3, 2.8), LEAF, 1.5)
    p.puffs([(at(i / n)[0], at(i / n)[1] + rng.uniform(-.3, .3) * r, r * rng.uniform(.72, 1.05)) for i in range(n + 1)], colour, 2.0, 1.3)
    if flowers:
        for i in range(1, n, 3):
            a, b = at(i / n)
            flower(p, a, b + r * .1, r * .62, WARM if i % 2 else PINK_LIGHT, i, 1.2)
    if wire:
        for s in (0, 1):
            a, b = at(s)
            p.line(f"M {a - 3},{b - r} q 5,-6 2,-10", 1.3, IRON)


def slab(p, x0, y0, x1, y1, colour=MARBLE, r=3.0, ink=2.4):
    """A course of stone with a rounded edge."""
    h = y1 - y0
    p.shape(box(x0, y0, x1, y1, min(r, h / 2.2)), colour, ink, h * .22, min(2.6, h * .2))


def crack(p, x, y, s=1.0, a=.75):
    p.line(f"M {x},{y} l {5 * s},{8 * s} l {-3 * s},{5 * s} l {6 * s},{9 * s} l {-2 * s},{6 * s} M {x + 2 * s},{y + 13 * s} l {-7 * s},{6 * s}", 1.6, blend(MARBLE_DARK, CONTOUR, .5), a)


def joints(p, x0, y0, x1, y1, tag, row=26, colour=None, a=.6):
    """A few edges of the blocks, not all: the eye does the rest."""
    rng, tone = random.Random(str(tag)), colour or blend(MARBLE_DARK, COOL, .4)
    for j, y in enumerate(range(int(y0 + row), int(y1), row)):
        x = x0 + rng.uniform(0, 40)
        while x < x1 - 14:
            w = rng.uniform(22, 60)
            p.line(f"M {x:.1f},{y} L {min(x + w, x1 - 3):.1f},{y}", 1.6, tone, a)
            if rng.random() < .6:
                p.line(f"M {x + w * .4:.1f},{y} v {-row * .7:.1f}", 1.6, tone, a)
            x += w + rng.uniform(26, 90)


def column(p, x, top, foot, w, scrolls=True, ink=2.6):
    """A column with a belly, scrolls and a cushion at its foot."""
    h, mid = w / 2, top + (foot - top) * .62
    shaft = (f"M {x - h * .82},{top + 12} C {x - h * .9},{top + 60} {x - h * 1.16},{mid - 30} {x - h * 1.1},{mid} "
             f"C {x - h * 1.06},{mid + 30} {x - h * .98},{foot - 30} {x - h * .98},{foot - 8} L {x + h * .98},{foot - 8} "
             f"C {x + h * .98},{foot - 30} {x + h * 1.06},{mid + 30} {x + h * 1.1},{mid} C {x + h * 1.16},{mid - 30} {x + h * .9},{top + 60} {x + h * .82},{top + 12} Z")
    def flutes():
        for k, a, b in ((-.42, .06, .9), (-.02, .12, .72), (.36, .04, .95)):
            y0, y1 = top + 14 + (foot - top) * a, top + (foot - top) * b
            p.line(f"M {x + k * h},{y0} Q {x + k * h * 1.3},{mid} {x + k * h * 1.12},{y1}", max(1.6, w * .06), blend(MARBLE, COOL, .3))
    p.shape(shaft, MARBLE, ink, w * .3, w * .08, flutes)
    p.shape(box(x - h - 5, foot - 13, x + h + 5, foot, 6), MARBLE, ink, 3.5, 2)
    p.shape(box(x - h - 1, foot - 21, x + h + 1, foot - 12, 4.5), MARBLE, ink, 3, 1.5)
    if scrolls:
        for s in (-1, 1):
            p.shape(oval(x + s * h * .92, top + 15, w * .27), MARBLE, ink, w * .07, w * .05)
            p.line(spiral(x + s * h * .92, top + 15, w * .19, 1.4, s), max(1.3, w * .045))
    p.shape(box(x - h - 7, top, x + h + 7, top + 10, 4), MARBLE, ink, 3, 2)


def carved(p, x0, y0, x1, y1):
    """A sign board in a gold frame with screws. The room writes on it."""
    p.shape(box(x0, y0, x1, y1, 4.5), GOLD, 2.4, 2, 1.2)
    p.shape(box(x0 + 3.6, y0 + 3.6, x1 - 3.6, y1 - 3.6, 2.5), RED_DARK, 1.4, 0, 0)


def window(p, x, top, w, h, kind="arch", box_of_flowers=True, curtain=True, ink=2.4):
    """A window with a warm inside, a curtain, a sill and paper flowers."""
    a, b, bottom = x - w / 2, x + w / 2, top + h
    f = 6
    if kind == "arch":
        outer, inner = arch(a - f, b + f, top + w / 2, bottom, w / 2 + f), arch(a, b, top + w / 2, bottom, w / 2)
    else:
        outer, inner = box(a - f, top - f, b + f, bottom, 3), box(a, top, b, bottom, 1.5)
    p.shape(outer, MARBLE, ink, 3, 2)
    def room():
        p.fill(poly([(a, bottom), (a, bottom - h * .30), (b, top + h * .1), (b, top + h * .34), (a + w * .2, bottom)]), WARM, .42)
        p.fill(poly([(a + w * .42, bottom), (b, top + h * .52), (b, top + h * .62), (a + w * .62, bottom)]), WARM, .42)
        if curtain:
            for s in (-1, 1):
                e = x + s * w / 2
                cloth = f"M {e + s * 3},{top - 6} L {x + s * w * .04},{top - 6} C {x + s * w * .10},{top + h * .34} {x + s * w * .34},{top + h * .48} {e + s * 3},{top + h * .60} Z"
                p.shape(cloth, RED, 1.6, 0, 0)
                p.line(f"M {x + s * w * .2},{top} Q {x + s * w * .28},{top + h * .28} {e},{top + h * .44}", 1.5, RED_DARK)
    p.shape(inner, p.fall(*GLASS), ink * .8, 0, 0, room)
    if not curtain or kind != "arch":
        p.line(f"M {x},{top} L {x},{bottom}", 2.6)
    p.line(f"M {a},{top + h * .62} L {b},{top + h * .62}", 2.4)
    if kind == "arch":
        p.shape(poly([(x - 7, top - f - 5), (x + 7, top - f - 5), (x + 4.5, top + 7), (x - 4.5, top + 7)]), MARBLE, ink * .8, 2.4, 1.4)
    slab(p, a - f - 5, bottom - 2, b + f + 5, bottom + 7, MARBLE, 3, ink)
    if box_of_flowers:
        bloom(p, ("sill", x, top), a - 3, b + 3, bottom - 5, w * .13, wire=False)


# The avenue.

def front(p, windows, parapet=True, tag="front"):
    """A building of the avenue: a plinth, giant columns, a cornice that is
    walked on, an attic over it, and a roof that is walked on."""
    f = FRONT
    wall = box(-f + 16, -ROOF + 4, f - 16, -4, 2)
    def stone():
        joints(p, -f + 20, -ROOF + 22, f - 20, -CORNICE - 2, (tag, "attic"), 24)
        crack(p, f - 62, -ROOF + 34, 1.3)
        crack(p, -f + 40, -CORNICE - 48, 1.0)
    p.shape(wall, MARBLE_DARK, 3, 12, 3, stone)
    # What is behind the columns is in the shade of the cornice.
    p.shape(box(-f + 34, -CORNICE + 44, f - 34, -18), RECESS, 2.4, 0, 0, lambda: (
        p.fill(box(-f, -CORNICE + 40, f, -CORNICE + 84), blend(RECESS, CONTOUR, .42)),
        joints(p, -f + 38, -CORNICE + 90, f - 38, -20, (tag, "recess"), 30, blend(RECESS, CONTOUR, .35), .55)))
    for x in windows:
        window(p, x, -226, 58, 138)
    # The door has a red carpet and a pair of clipped trees.
    p.shape(poly([(-54, -20), (54, -20), (74, 0), (-74, 0)]), RED, 2.4, 0, 0)
    p.line("M -44,-19 L -61,-1 M 44,-19 L 61,-1", 2.0, GOLD)
    portal(p)
    for x in (-272, -184, -96, 96, 184, 272):
        column(p, x, -CORNICE + 42, -18, 36)
    for a, b in ((-f, -66), (66, f)):
        slab(p, a, -20, b, -9, ink=2.6)
        slab(p, a - (6 if a < 0 else 0), -11, b + (6 if b > 66 else 0), 0, ink=2.6)
    # The cornice.
    slab(p, -f - 6, -CORNICE + 18, f + 6, -CORNICE + 44, MARBLE, 4, 2.8)
    for i, x in enumerate(range(-f + 4, f - 6, 22)):
        p.shape(box(x, -CORNICE + 21, x + 12, -CORNICE + 31, 1.5), MARBLE, 1.6, 3, 1)
    slab(p, -f - 16, -CORNICE, f + 16, -CORNICE + 19, MARBLE, 7, 3)
    # Paper blossom, wired from column to column.
    for a, b in ((-272, -184), (-184, -96), (96, 184), (184, 272)):
        bloom(p, (tag, a), a, b, -CORNICE + 50, 10, sag=20)
    # The attic and its roof.
    if parapet:
        for x in (-256, 256):
            window(p, x, -ROOF + 38, 44, 74, "rect", ink=2.2)
    slab(p, -f + 2, -ROOF, f - 2, -ROOF + 20, MARBLE, 6, 3)


def portal(p):
    """The frame of the way in, with a lantern on each side. The game draws
    the door in it."""
    p.shape(arch(-47, 47, -92, 0, 47), MARBLE, 2.8, 6, 2.6)
    p.shape(arch(-34, 34, -90, 0, 34), blend(RECESS, CONTOUR, .72), 2.4, 0, 0)
    p.shape(poly([(-10, -148), (10, -148), (6.5, -120), (-6.5, -120)]), GOLD, 2.4, 3, 1.8)
    for s in (-1, 1):
        p.line(f"M {s * 47},-128 q {s * 9},-10 {s * 16},0", 4.5)
        p.fill(oval(s * 63, -110, 20), PAL["lamp"], .22)
        p.shape(poly([(s * 63 - 8, -122), (s * 63 + 8, -122), (s * 63 + 6, -98), (s * 63 - 6, -98)]), (255, 232, 160), 2.2, 2, 0)
        p.shape(poly([(s * 63 - 11, -121), (s * 63 + 11, -121), (s * 63, -132)]), IRON, 2.2, 2, 1.2)
        p.shape(box(s * 63 - 7, -99, s * 63 + 7, -94, 2), IRON, 2, 1.4, 0)


def wreath(p, x, y, r):
    p.puffs([(x + math.cos(i * math.tau / 14) * r, y + math.sin(i * math.tau / 14) * r, r * .25) for i in range(14)], LEAF, 2.4, 0)
    for i in range(9):
        a = i * math.tau / 9
        flower(p, x + math.cos(a) * r, y + math.sin(a) * r, r * .27, (PINK, WARM, PINK_LIGHT)[i % 3], a, 1.5)
    # The bow.
    for s in (-1, 1):
        p.shape(path([(x, y + r * 1.02), (x + s * r * .5, y + r * .78), (x + s * r * .62, y + r * 1.18), (x, y + r * 1.02)]) + " Z", RED, 1.8, 2, 1)
        p.shape(poly([(x, y + r), (x + s * r * .16, y + r * 1.06), (x + s * r * .36, y + r * 1.62), (x + s * r * .1, y + r * 1.54)]), RED, 1.8, 1.5, 0)
    p.shape(oval(x, y + r * 1.03, r * .13), RED, 1.6, 1.4, 1)


def _season(p, x, y, kind):
    """A round window of the Ministry: a season that is not needed now."""
    p.shape(oval(x, y, 31), GOLD, 2.6, 5, 2.5)
    sky = {"sun": (120, 190, 226), "leaf": (240, 196, 120), "snow": (150, 176, 220)}[kind]
    p.shape(oval(x, y, 24), sky, 2, 4, 0)
    if kind == "sun":
        p.fill(poly([(x + math.cos(i * math.pi / 8) * (20 if i % 2 else 13), y + math.sin(i * math.pi / 8) * (20 if i % 2 else 13)) for i in range(16)]), GOLD)
        p.shape(oval(x, y, 11), (255, 220, 110), 1.8, 2, 1)
    elif kind == "leaf":
        leaf(p, x - 12, y + 12, 34, -.8, (222, 108, 48), 2)
    else:
        for i in range(3):
            a = i * math.pi / 3
            p.line(f"M {x - math.cos(a) * 16},{y - math.sin(a) * 16} L {x + math.cos(a) * 16},{y + math.sin(a) * 16}", 5)
        for i in range(3):
            a = i * math.pi / 3
            p.line(f"M {x - math.cos(a) * 16},{y - math.sin(a) * 16} L {x + math.cos(a) * 16},{y + math.sin(a) * 16}", 2.4, WARM)
    for s in (-1, 1):
        plank(p, x - 33, y - s * 15, x + 33, y + s * 13, 9)


def plank(p, x0, y0, x1, y1, w, colour=WOOD, ink=2.0):
    a = math.atan2(y1 - y0, x1 - x0)
    dx, dy = -math.sin(a) * w / 2, math.cos(a) * w / 2
    p.shape(poly([(x0 - dx, y0 - dy), (x0 + dx * .2 + 3, y0), (x0 + dx, y0 + dy), (x1 + dx, y1 + dy), (x1 - 3, y1), (x1 - dx, y1 - dy)]), colour, ink, 2, 1.4,
            lambda: p.line(f"M {x0 + (x1 - x0) * .2},{y0 + (y1 - y0) * .2} L {x0 + (x1 - x0) * .6},{y0 + (y1 - y0) * .6}", 1.2, WOOD_DARK))
    for t in (.1, .9):
        p.fill(oval(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 1.8), CONTOUR)


def ministry(p):
    """The Ministry of Seasons. Three of its four windows are boarded up."""
    front(p, (-228, -140, 140, 228), tag="ministry")
    carved(p, -210, -CORNICE - 62, 210, -CORNICE - 16)
    for x, kind in ((-186, "sun"), (-110, "leaf"), (148, "snow")):
        _season(p, x, -ROOF + 66, kind)
    wreath(p, 0, -ROOF + 66, 34)
    mark(p, 0, -ROOF + 66, 23)


def academy(p):
    """The Academy. It is older than the regime, and its windows are larger."""
    front(p, (-228, -140, 140, 228), parapet=False, tag="academy")
    # A studio of glass over the attic, with the easels against the light.
    x0, x1, y0, y1 = -270, 270, -ROOF + 28, -CORNICE - 72
    def studio():
        for x in (-236, -168, -52, 62, 176, 236):
            p.fill(poly([(x - 13, y1), (x - 3, y0 + 26), (x + 3, y0 + 26), (x + 13, y1), (x + 9, y1), (x, y0 + 46), (x - 9, y1)]), SMOKE, .75)
            p.fill(box(x - 18, y0 + 34, x + 12, y0 + 62), SMOKE, .75)
        for x in range(-260, 270, 108):
            p.fill(poly([(x, y1), (x + 40, y0), (x + 58, y0), (x + 18, y1)]), WARM, .4)
    p.shape(box(x0, y0, x1, y1, 4), p.fall(*GLASS), 3, 0, 0, studio)
    for x in range(-216, 270, 54):
        p.line(f"M {x},{y0} L {x},{y1}", 4.4)
        p.line(f"M {x - .8},{y0} L {x - .8},{y1}", 1.6, IRON)
    p.line(f"M {x0},{y0 + 30} L {x1},{y0 + 30}", 4.4)
    p.line(f"M {x0},{y0 + 29} L {x1},{y0 + 29}", 1.6, IRON)
    carved(p, -210, -CORNICE - 62, 210, -CORNICE - 16)
    # The old crest, a brush and a laurel. The new mark is bolted under it.
    p.out.append('<g transform="translate(0,-34)">')
    for s in (-1, 1):
        for i in range(5):
            leaf(p, s * (24 + i * 4), -146 - i * 11, 18, -math.pi / 2 + s * (.95 - i * .1), LEAF, 1.6)
    p.shape(poly([(-17, -134), (-11, -131), (15, -186), (7, -190)]), WOOD, 2, 2, 1)
    p.shape(poly([(5, -188), (17, -182), (20, -192), (9, -198)]), GOLD, 1.8, 2, 1)
    p.shape("M 8,-197 L 20,-191 C 27,-204 24,-214 27,-224 C 16,-218 6,-210 8,-197 Z", RED, 2, 3, 1.4)
    mark(p, 0, -126, 13)
    p.out.append("</g>")


def gallery(p):
    """The State Gallery, with a dome it did not need."""
    front(p, (-228, -140, 140, 228), parapet=False, tag="gallery")
    top = -ROOF
    dome = f"M -168,{top - 26} C -176,{top - 98} -104,{top - 158} 0,{top - 160} C 104,{top - 158} 176,{top - 98} 168,{top - 26} Z"
    def ribs():
        for k in (-.8, -.5, -.18, .18, .5, .8):
            p.line(f"M {k * 168},{top - 24} C {k * 176},{top - 92} {k * 96},{top - 150} 0,{top - 166}", 3, RED_DARK)
        p.fill(f"M -128,{top - 60} C -124,{top - 104} -86,{top - 134} -46,{top - 142} C -84,{top - 122} -108,{top - 92} -108,{top - 56} Z", blend(RED, WARM, .55))
    p.shape(dome, RED, 3.2, (30, 0), 3, ribs)
    slab(p, -188, top - 32, 188, top - 2, MARBLE, 7, 3)
    for x in range(-164, 170, 41):
        p.shape(oval(x, top - 17, 7), GOLD, 1.8, 2, 1.2)
    # The lantern, and its gold bud.
    p.shape(box(-17, top - 180, 17, top - 152, 3), MARBLE, 2.6, 5, 2)
    p.fill(box(-6, top - 175, 6, top - 158, 3), GLASS[1])
    p.shape(f"M -23,{top - 178} C -20,{top - 192} -7,{top - 194} 0,{top - 206} C 7,{top - 194} 20,{top - 192} 23,{top - 178} Z", GOLD, 2.6, 5, 2)
    # The pediment.
    p.shape(poly([(-268, -CORNICE - 2), (268, -CORNICE - 2), (0, -CORNICE - 122)]), MARBLE, 3.2, 8, 4)
    p.shape(poly([(-214, -CORNICE - 13), (214, -CORNICE - 13), (0, -CORNICE - 104)]), RECESS, 2.2, 0, 0,
            lambda: p.fill(poly([(-214, -CORNICE - 13), (0, -CORNICE - 104), (214, -CORNICE - 13), (176, -CORNICE - 13), (0, -CORNICE - 86), (-190, -CORNICE - 6)]), blend(RECESS, CONTOUR, .45)))
    wreath(p, 0, -CORNICE - 50, 25)
    mark(p, 0, -CORNICE - 50, 17)
    for s in (-1, 1):
        bloom(p, ("pediment", s), min(s * 40, s * 150), max(s * 40, s * 150), -CORNICE - 22, 9, sag=0, wire=False)
    carved(p, -190, -CORNICE + 48, 190, -CORNICE + 92)


def pennant(p, x, y0, w, h, r=20):
    """A long red cloth with a gold edge and the mark."""
    cloth = f"M {x - w},{y0} L {x + w},{y0} L {x + w + 2},{y0 + h} L {x},{y0 + h - 26} L {x - w - 2},{y0 + h} Z"
    def folds():
        p.fill(poly([(x + w * .1, y0), (x + w * .4, y0), (x + w * .5, y0 + h), (x + w * .3, y0 + h)]), RED_DARK, .7)
        p.fill(poly([(x - w * .8, y0), (x - w * .55, y0), (x - w * .6, y0 + h), (x - w * .8, y0 + h)]), blend(RED, WARM, .28))
        p.line(f"M {x - w - 2},{y0 + h - 7} L {x},{y0 + h - 33} L {x + w + 2},{y0 + h - 7}", 4, GOLD)
    p.shape(cloth, RED, 2.6, 5, 0, folds)
    p.shape(box(x - w - 7, y0 - 6, x + w + 7, y0 + 3, 4), GOLD, 2.2, 2.4, 1.4)
    mark(p, x, y0 + h * .4, r)


def city_gate(p):
    """The gate of the city: two pylons and a lintel, with blossom on it."""
    for s in (-1, 1):
        x0, x1 = sorted((s * 130, s * 238))
        body = f"M {x0 + 8},-368 L {x1 - 8},-368 C {x1 - 4},-200 {x1},-80 {x1},-8 L {x0},-8 C {x0},-80 {x0 + 4},-200 {x0 + 8},-368 Z"
        p.shape(body, MARBLE_DARK, 3.2, 14, 4, lambda: (joints(p, x0 + 4, -366, x1 - 4, -20, ("pylon", s), 30), crack(p, x0 + 16, -84, 1.5)))
        slab(p, x0 - 8, -34, x1 + 8, -16, ink=2.8)
        slab(p, x0 - 14, -18, x1 + 14, 0, ink=2.8)
        slab(p, x0 - 14, -390, x1 + 14, -364, MARBLE, 8, 3)
        pennant(p, s * 184, -322, 33, 226, 22)
    slab(p, -128, -330, 128, -256, MARBLE, 4, 3)
    slab(p, -140, -346, 140, -326, MARBLE, 7, 3)
    carved(p, -122, -320, 122, -268)
    bloom(p, "gate top", -118, 118, -350, 15, wire=False)
    for s in (-1, 1):
        bloom(p, ("gate side", s), min(s * 60, s * 128), max(s * 60, s * 128), -250, 11, sag=12)


def checkpoint(p):
    """The booth of the perspiration check, with a thermometer and a pole."""
    p.shape("M -56,-128 L 56,-128 C 60,-80 61,-40 60,0 L -60,0 C -61,-40 -60,-80 -56,-128 Z", MARBLE, 3, 10, 3,
            lambda: [p.fill(poly([(x, -32), (x + 14, -32), (x + 2, 0), (x - 12, 0)]), RED) for x in range(-66, 70, 28)])
    p.line("M -60,-33 L 60,-33", 2.4)
    window(p, -16, -106, 62, 54, "rect", box_of_flowers=False, ink=2.2)
    slab(p, -56, -56, 28, -46, WOOD, 3, 2.4)
    # A bell on the counter, and the roof with its scalloped edge.
    p.shape("M 4,-57 C 4,-68 20,-68 20,-57 Z", GOLD, 1.8, 2, 1.2)
    p.shape("M -72,-126 C -60,-146 -34,-150 0,-150 C 34,-150 60,-146 72,-126 Z", RED, 3, 6, 2.4)
    for i in range(8):
        x = -72 + i * 18
        p.shape(f"M {x},-128 L {x + 18},-128 L {x + 18},-119 C {x + 17},-109 {x + 1},-109 {x},-119 Z", MARBLE if i % 2 else RED, 2, 0, 0)
    # The thermometer. Too warm.
    p.shape(box(35, -106, 49, -54, 7), WARM, 2.2, 2, 0)
    p.shape(oval(42, -48, 10), (232, 60, 60), 2.2, 3, 1.6)
    p.line("M 42,-54 L 42,-92", 5, (232, 60, 60))
    for y in (-62, -72, -82, -92):
        p.line(f"M 50,{y} l 5,0", 1.4)
    p.shape("M 58,-94 C 54,-86 53,-82 58,-80 C 63,-82 62,-86 58,-94 Z", (150, 214, 240), 1.4, 0, 1)
    # The pole.
    p.shape(box(74, -54, 91, 0, 4), IRON, 2.6, 4, 2)
    bar = "M 78,-52 L 84,-44 L 180,-114 L 175,-122 Z"
    p.shape(bar, WARM, 2.6, 0, 0, lambda: [p.fill(poly([(x, -20), (x + 14, -20), (x + 14, -140), (x, -140)]), RED) for x in range(90, 190, 28)])
    p.shape(oval(82, -50, 8), GOLD, 2.2, 2.4, 1.6)


def town_house(p):
    """A house that stands up straight because it was told to."""
    PLASTER, TILE = (255, 214, 196), (188, 62, 78)
    body = "M -146,-332 L 146,-332 C 152,-200 152,-100 148,-4 L -148,-4 C -152,-100 -152,-200 -146,-332 Z"
    def plaster():
        for x, y, s in ((-128, -150, 1), (118, -200, .8), (40, -60, .9)):
            p.fill(path([(x, y), (x + 22 * s, y - 8 * s), (x + 34 * s, y + 6 * s), (x + 18 * s, y + 18 * s), (x - 4 * s, y + 14 * s)], True), blend(PLASTER, COOL, .22))
            p.line(f"M {x + 4 * s},{y + 5 * s} h {14 * s} m {-6 * s},{6 * s} h {12 * s}", 1.5, blend(PLASTER, COOL, .5))
    p.shape(body, PLASTER, 3, 12, 3, plaster)
    # Corner stones, a band and a plinth.
    for i, y in enumerate(range(-318, -30, 24)):
        if not -184 < y < -150:
            for s in (-1, 1):
                w = 20 if i % 2 else 13
                a, b = sorted((s * 151, s * (151 - w)))
                p.shape(box(a, y, b, y + 17, 3), MARBLE, 1.8, 3, 1.4)
    slab(p, -158, -178, 158, -160, MARBLE, 6, 2.8)
    slab(p, -158, -18, 158, 0, MARBLE, 4, 2.8)
    # The chimney goes behind a roof of round tiles.
    p.shape(box(72, -414, 104, -350, 2), (196, 104, 88), 2.6, 7, 2, lambda: joints(p, 72, -410, 104, -350, "chimney", 10, (128, 54, 60)))
    p.shape(box(66, -420, 110, -406, 4), MARBLE, 2.6, 3, 2)
    roof = "M -176,-330 C -150,-350 -126,-372 -104,-388 L 104,-388 C 126,-372 150,-350 176,-330 Z"
    def tiles():
        for j, y in enumerate(range(-377, -328, 13)):
            for x in range(-190 + (j % 2) * 9, 190, 18):
                p.line(f"M {x},{y} A 9,9 0 0 0 {x + 18},{y}", 1.7, blend(TILE, CONTOUR, .45))
                if (x * 7 + j * 5) % 11 == 0:
                    p.fill(oval(x + 9, y + 1, 5.4, 4.6), blend(TILE, WARM, .35))
    p.shape(roof, TILE, 3.2, 9, 3, tiles)
    slab(p, -178, -338, 178, -320, MARBLE, 7, 3)
    for x in (-98, 98):
        window(p, x, -126, 48, 82, "rect")
        for s in (-1, 1):
            _shutter(p, x + s * 42, -128, 21, 84)
    for x in (0, 98):
        window(p, x, -288, 46, 88)
    # An awning over the third, wide enough to stand on.
    window(p, -98, -240, 46, 40, "rect")
    awning = "M -164,-258 L -72,-258 C -66,-250 -62,-242 -60,-232 L -176,-232 C -174,-242 -170,-250 -164,-258 Z"
    p.shape(awning, WARM, 2.6, 3, 0, lambda: [p.fill(poly([(-162 + i * 23, -260), (-150.5 + i * 23, -260), (-147 + i * 28.5, -230), (-161.5 + i * 28.5, -230)]), RED) for i in range(4)])
    for i in range(8):
        x = -176 + i * 14.5
        p.shape(f"M {x},-233 h 14.5 v 5 c -1,8 -13.5,8 -14.5,0 Z", WARM if i % 2 else RED, 1.8, 0, 0)
    p.shape(box(-168, -262, -68, -254, 3), GOLD, 2.2, 2, 1.2)
    # The door, its steps, and a cloth with the mark over it.
    p.shape(arch(-34, 34, -84, -4, 34), MARBLE, 2.6, 4, 2)
    p.shape(arch(-24, 24, -80, -4, 25), RED, 2.4, 5, 2, lambda: p.line("M 0,-104 L 0,-4", 2))
    for x in (-12, 12):
        p.shape(box(x - 7, -52, x + 7, -14, 2), RED, 1.5, 2, 1)
        p.shape(oval(x, -72, 6, 9), GLASS[1], 1.5, 0, 0)
    p.shape(oval(4, -44, 2.6), GOLD, 1.3, 0, 0)
    slab(p, -40, -9, 40, 0)
    wreath(p, 0, -140, 15)


def _shutter(p, x, y, w, h):
    p.shape(box(x - w / 2, y, x + w / 2, y + h, 2), LEAF_DARK, 2, 3, 1.4,
            lambda: [p.line(f"M {x - w / 2 + 4},{yy} h {w - 8}", 2.2, blend(LEAF_DARK, CONTOUR, .55)) for yy in range(int(y + 9), int(y + h - 4), 8)])
    p.fill(f"M {x},{y + 7} c -4,-5 -8,1 0,7 c 8,-6 4,-12 0,-7 Z", PINK_LIGHT)


def blossom_tree(p, t):
    """A tree that is always in flower. Wire goes round the branches, and the
    paper turns in the wind all at once."""
    sway = math.sin(t * math.tau)
    trunk = (f"M -24,0 C -12,-14 -13,-60 {-9 + sway},-112 C {-20 + sway * 2},-140 {-46 + sway * 3},-150 {-60 + sway * 4},-172 L {-48 + sway * 4},-180 "
             f"C {-34 + sway * 3},-160 {-14 + sway * 2},-156 {-3 + sway * 2},-142 L {-2 + sway * 4},-190 L {9 + sway * 4},-190 L {8 + sway * 2},-140 "
             f"C {22 + sway * 2},-154 {42 + sway * 3},-160 {54 + sway * 4},-180 L {66 + sway * 4},-170 C {48 + sway * 3},-146 {18 + sway * 2},-136 {11 + sway},-108 C 13,-60 12,-14 26,0 Z")
    p.shape(trunk, BARK, 3, 6, 2.4, lambda: p.line("M -4,-14 C -7,-40 -2,-60 -4,-84 M 5,-30 C 3,-52 7,-70 5,-96", 1.8, blend(BARK, CONTOUR, .5)))
    for y in range(-18, -106, -15):
        p.line(f"M -14,{y} Q 0,{y + 3} 13,{y - 9}", 3.4)
        p.line(f"M -14,{y} Q 0,{y + 3} 13,{y - 9}", 1.7, WIRE)
    def at(x, y, r, k):
        return x + sway * (3 + (-y - 120) * .03), y + math.cos(t * math.tau + k) * 1.6, r
    back = [at(x, y, r, i) for i, (x, y, r) in enumerate(((-84, -166, 25), (84, -168, 25), (-52, -206, 30), (50, -210, 30), (0, -222, 32), (0, -170, 32)))]
    p.puffs(back, blend(PINK, PINK_DARK, .5), 3, 0)
    # Three clouds of paper, each drawn whole over the last.
    p.puffs([at(x, y, r, 1) for x, y, r in ((30, -206, 28), (62, -196, 25), (84, -178, 19), (48, -178, 24), (10, -218, 19))], PINK, 3, 2)
    p.puffs([at(x, y, r, 2) for x, y, r in ((-34, -210, 28), (-66, -194, 24), (-88, -174, 18), (-50, -178, 24), (-14, -222, 18))], PINK, 3, 2)
    p.puffs([at(x, y, r, 3) for x, y, r in ((0, -184, 26), (-26, -166, 20), (26, -164, 20), (0, -158, 20))], PINK, 3, 2)
    for i, (x, y) in enumerate(((-66, -196), (-30, -216), (14, -190), (54, -200), (82, -176), (-46, -172), (22, -164))):
        a, b, _ = at(x, y, 0, i)
        flower(p, a, b, 9, WARM if i % 2 else PINK_LIGHT, t * math.tau / 5 + i, 1.7)
    # One spray hangs by its wire, and the tree has a number.
    x = 88 + sway * 7
    p.line(f"M {80 + sway * 5},-158 Q {92 + sway * 6},-140 {x},-124", 3)
    p.line(f"M {80 + sway * 5},-158 Q {92 + sway * 6},-140 {x},-124", 1.5, WIRE)
    flower(p, x, -118, 13, PINK, t * math.tau / 5, 2)
    p.shape(box(-10, -60, 11, -44, 2), WARM, 1.7, 0, 0)
    p.line("M -6,-54 h 12 M -6,-49 h 8", 1.6)


def flag(p, t):
    """A long red banner in a slow wind."""
    def edge(y, s):
        d = (y + 290) / 200
        return s * (37 - 3 * d) + math.sin(d * 5 - t * math.tau) * 8 * d
    ys = np.linspace(-290, -96, 16)
    foot = math.sin(5 - t * math.tau) * 8
    left, right = [(edge(y, -1), y) for y in ys], [(edge(y, 1), y) for y in ys]
    cloth = path(left) + f" L {foot},-114 L {right[-1][0]},{right[-1][1]} " + path(right[::-1]).replace("M", "L", 1) + " Z"
    def folds():
        for k, w, tone in ((-.72, .26, blend(RED, WARM, .3)), (-.1, .22, RED_DARK), (.62, .5, RED_DARK)):
            a = [(edge(y, 1) + (k - 1 + math.sin((y + 290) / 60 - t * math.tau) * .16) * 36, y) for y in ys]
            p.fill(path(a) + " " + path([(x + w * 36, y) for x, y in a[::-1]]).replace("M", "L", 1) + " Z", tone, .8)
        p.line(f"M {left[-1][0]},{left[-1][1] - 9} L {foot},-123 L {right[-1][0]},{right[-1][1] - 9}", 4.5, GOLD)
    p.shape(cloth, RED, 2.8, 0, 0, folds)
    p.shape(box(-48, -300, 48, -289, 5), GOLD, 2.4, 3, 1.8)
    for x in (-50, 50):
        p.shape(oval(x * .98, -294, 6), GOLD, 2.2, 2, 1.4)
    mark(p, edge(-214, 0), -214, 25)


def street_lamp(p):
    p.shape("M -20,0 C -18,-9 -9,-10 -7,-20 C -5,-60 -4,-110 -4,-150 L 4,-150 C 4,-110 5,-60 7,-20 C 9,-10 18,-9 20,0 Z", IRON, 2.6, 4, 1.8)
    p.shape(box(-9, -32, 9, -25, 3), GOLD, 2, 2, 1.2)
    for s in (-1, 1):
        p.line(f"M 0,-128 C {s * 6},-150 {s * 27},-126 {s * 26},-150", 7)
        p.line(f"M 0,-128 C {s * 6},-150 {s * 27},-126 {s * 26},-150", 3, IRON)
        p.fill(oval(s * 26, -166, 24), PAL["lamp"], .28)
        p.shape(oval(s * 26, -166, 14), (255, 232, 160), 2.6, 4, 0)
        p.fill(oval(s * 26 - 5, -171, 4, 5), WARM)
        p.shape(box(s * 26 - 9, -155, s * 26 + 9, -148, 3), GOLD, 2, 2, 1)
        p.shape(f"M {s * 26 - 9},-178 C {s * 26 - 6},-186 {s * 26 + 6},-186 {s * 26 + 9},-178 Z", GOLD, 2, 2, 1)
    p.shape("M -6,-148 C -5,-158 -2,-160 0,-168 C 2,-160 5,-158 6,-148 Z", GOLD, 2, 2, 1.2)
    bloom(p, "lamp", -13, 13, -132, 9, wire=False)
    p.shape(poly([(-3, -124), (3, -124), (9, -98), (2, -102), (-6, -96)]), RED, 1.8, 2, 1)


def statue(p):
    """The Leader, larger than life, with a cloth over the head: the likeness
    is being improved. A pigeon does not know that it is not permitted."""
    STONE = (206, 200, 214)
    slab(p, -92, -14, 92, 0, ink=2.8)
    slab(p, -84, -28, 84, -12, ink=2.8)
    p.shape("M -66,-112 L 66,-112 C 68,-70 70,-50 72,-26 L -72,-26 C -70,-50 -68,-70 -66,-112 Z", MARBLE_DARK, 3, 10, 3, lambda: crack(p, 42, -108, 1.1))
    slab(p, -80, -126, 80, -108, MARBLE, 7, 3)
    carved(p, -62, -92, 62, -48)
    for s in (-1, 1):
        p.shape(f"M {s * 34},-124 L {s * 5},-124 L {s * 4},-214 L {s * 32},-214 Z", blend(STONE, COOL, .28), 2.8, 5, 0)
        p.shape(f"M {s * 42},-124 L {s * 3},-124 L {s * 5},-138 C {s * 20},-146 {s * 36},-140 {s * 42},-124 Z", blend(STONE, COOL, .3), 2.6, 3, 1.4)
    # The board of the scaffold, where the likeness is worked on.
    for x in (-52, 52):
        p.line(f"M {x},-316 L {x},-126", 6)
        p.line(f"M {x},-316 L {x},-126", 2.8, WOOD)
    plank(p, -66, -315, 66, -315, 11)
    p.shape(box(38, -334, 56, -320, 2), (230, 236, 244), 2, 3, 1.4)
    p.line("M 38,-334 Q 47,-346 56,-334", 1.8)
    # The arm with the palette is behind the chest.
    p.shape("M -34,-300 C -62,-292 -78,-268 -70,-252 L -96,-256 L -94,-240 L -60,-236 C -52,-252 -44,-262 -30,-268 Z", STONE, 2.8, 6, 2)
    p.shape("M -126,-262 C -124,-284 -86,-290 -74,-274 C -66,-260 -84,-248 -98,-252 C -106,-254 -104,-246 -112,-248 C -120,-250 -127,-254 -126,-262 Z", WOOD, 2.6, 4, 2)
    for i, colour in enumerate((RED, GOLD, PINK, (110, 180, 214))):
        p.shape(oval(-114 + i * 10, -268 - (i % 2) * 7, 4.4), colour, 1.4, 0, 1)
    coat = "M -40,-300 C -52,-250 -44,-214 -50,-160 C -20,-152 20,-152 52,-160 C 46,-214 54,-250 42,-300 C 20,-322 -20,-322 -40,-300 Z"
    def cut():
        p.line("M 0,-300 L 0,-156", 2)
        p.fill(box(-54, -214, 56, -203), blend(STONE, COOL, .55))
        p.line("M -54,-214 H 56 M -54,-203 H 56", 1.8)
        for y in (-274, -250, -228, -186):
            p.shape(oval(-9, y, 3.6), blend(STONE, WARM, .5), 1.4, 1, 0)
    p.shape(coat, STONE, 3, 15, 4, cut)
    p.shape(box(-7, -218, 7, -199, 2), GOLD, 1.8, 2, 1)
    p.shape("M 34,-302 C 62,-292 78,-262 66,-246 L 48,-216 L 34,-226 L 50,-256 C 46,-268 38,-272 32,-276 Z", STONE, 2.8, 6, 2)
    # The sheet: a round top, folds and a rope.
    hem = [(60 - i * 12, -256 - (16 if i % 2 else 0)) for i in range(11)]
    sheet = "M -21,-362 C -10,-373 10,-373 21,-362 C 32,-350 30,-326 40,-310 C 50,-296 58,-280 60,-256 L " + " L ".join(f"{x},{y}" for x, y in hem[1:]) + " C -58,-280 -50,-296 -40,-310 C -30,-326 -32,-350 -21,-362 Z"
    p.shape(sheet, WARM, 3, 13, 0, lambda: [p.line(f"M {x * .32},-330 C {x * .5},-312 {x * .8},-296 {x},-272", 3, (214, 196, 210)) for x in (-42, -18, 10, 34)])
    p.line("M -31,-326 C -14,-316 14,-316 31,-326", 5.4)
    p.line("M -31,-326 C -14,-316 14,-316 31,-326", 2.6, WOOD)
    # The pigeon.
    p.line("M -84,-274 v 9 M -78,-274 v 9", 2, GOLD_DARK)
    p.shape("M -92,-276 C -100,-296 -78,-304 -68,-294 L -50,-292 L -62,-282 C -68,-272 -84,-270 -92,-276 Z", (160, 170, 196), 2.2, 4, 1.4)
    p.shape(oval(-91, -299, 7), (128, 140, 172), 2, 1.6, 1)
    p.fill(oval(-93, -300, 1.7), DARK)
    p.shape(poly([(-97, -301), (-106, -297), (-97, -295)]), GOLD, 1.4, 0, 0)


def fountain(p, t):
    """A fountain of pink water. Four jets, all the same."""
    WATER = (255, 156, 184)
    def jet(reach, s):
        return reach * s, -136 - 150 * s * (1 - s) + 92 * s * s
    p.shape("M -20,-40 C -10,-60 -11,-90 -9,-122 L 9,-122 C 11,-90 10,-60 20,-40 Z", MARBLE_DARK, 2.8, 5, 2)
    p.shape("M -60,-122 C -50,-100 -24,-96 0,-96 C 24,-96 50,-100 60,-122 Z", MARBLE, 2.8, 6, 2)
    slab(p, -64, -132, 64, -118, MARBLE, 6, 2.8)
    p.shape(oval(0, -133, 52, 5), WATER, 2.2, 0, 1.4)
    for reach in (-122, -66, 66, 122):
        top = [jet(reach, s) for s in np.linspace(0, 1, 12)]
        d = path(top)
        p.line(d, 12)
        p.line(d, 7.4, WATER)
        p.line(path([(x - 1.2, y - 1.4) for x, y in top[1:-2]]), 2, WARM)
        for i in range(4):
            s = (i / 4 + t / 4) % 1
            a, b = jet(reach, s)
            p.shape(oval(a, b, 5.4), PINK_LIGHT, 1.8, 0, 1.4)
    p.shape("M -10,-134 C -14,-150 -3,-152 0,-170 C 3,-152 14,-150 10,-134 Z", GOLD, 2.4, 4, 1.8)
    # The pool, its rim, and rings where the jets fall.
    p.shape(box(-146, -56, 146, -34, 8), WATER, 2.4, 0, 0, lambda: [p.line(f"M {x},{y} q 9,-4 18,0", 2.2, WARM) for x, y in ((-104, -48), (-30, -47), (34, -49), (92, -47))])
    for reach in (-122, -66, 66, 122):
        k = (t * 2) % 1
        p.puffs([(reach + d, -50 - math.sin(k * math.pi) * h, r) for d, h, r in ((-9, 5, 4.4), (0, 10, 5.4), (9, 5, 4.4))], PINK_LIGHT, 1.8, 0)
    slab(p, -164, -46, 164, -30, MARBLE, 7, 3)
    p.shape("M -152,-31 L 152,-31 C 150,-18 146,-8 140,0 L -140,0 C -146,-8 -150,-18 -152,-31 Z", MARBLE_DARK, 3, 7, 0,
            lambda: [p.line(spiral(x, -14, 7, 1.4, 1 if i % 2 else -1), 2) for i, x in enumerate(range(-120, 124, 30))])


# The gardens.

def hedge(half, high):
    def draw(p):
        rng = random.Random(f"hedge {half}")
        body = (f"M {-half},0 L {-half + 1},{-high + 9} Q {-half + 1},{-high} {-half + 11},{-high} L {half - 11},{-high} Q {half - 1},{-high} {half - 1},{-high + 9} L {half},0 Z")
        def leaves():
            for _ in range(int(half * high / 130)):
                x, y = rng.uniform(-half + 6, half - 8), rng.uniform(-high + 10, -4)
                p.line(f"M {x},{y} q 4,-6 8,0", 2, LEAF_DARK if rng.random() < .65 else blend(LEAF, WARM, .4))
        p.shape(body, LEAF, 3, 12, 4, leaves)
        n = round(2 * half / 34)
        spots = [(-half + (i + .5) * 2 * half / n, -high + 20 + j * 34) for j in range(max(1, int((high - 24) / 34))) for i in range(n) if (i + j) % 2 == 0]
        for i, (x, y) in enumerate(spots):
            flower(p, x + rng.uniform(-6, 6), y + rng.uniform(-5, 7), rng.uniform(7.5, 10), (PINK, WARM, RED)[i % 3], i, 1.8)
        # The cut is so new that a twig is still on it.
        p.line(f"M {half * .4},{-high + 1} l 5,-4", 2.2)
    return draw


def topiary_hound(p):
    """A hound cut from a hedge. It wears booties, as the law says."""
    p.shape("M -40,-34 L 40,-34 L 34,0 L -34,0 Z", MARBLE, 2.8, 7, 2.4)
    slab(p, -45, -42, 45, -30, MARBLE, 5, 2.8)
    dog = ("M -44,-48 L -44,-92 C -62,-104 -70,-132 -60,-148 C -52,-150 -48,-142 -50,-134 C -50,-122 -42,-116 -30,-116 L 18,-118 "
           "C 20,-134 24,-146 28,-150 L 26,-172 L 44,-156 C 56,-158 64,-152 70,-144 L 86,-138 C 88,-128 80,-122 66,-122 C 56,-118 50,-108 48,-96 L 48,-48 L 32,-48 L 30,-76 C 10,-70 -10,-70 -22,-76 L -26,-48 Z")
    def leaves():
        rng = random.Random("hound")
        for _ in range(46):
            x, y = rng.uniform(-62, 80), rng.uniform(-164, -52)
            p.line(f"M {x},{y} q 4,-6 8,0", 2, LEAF_DARK if rng.random() < .65 else blend(LEAF, WARM, .4))
    p.shape(dog, LEAF, 3, 9, 3.4, leaves)
    flower(p, 53, -142, 7, WARM, 0, 1.6)
    p.shape(oval(84, -136, 5), RED, 1.8, 1.4, 1)
    p.shape("M 18,-120 C 28,-112 40,-112 50,-118 L 52,-109 C 40,-102 26,-102 16,-110 Z", RED, 2, 2, 1)
    p.shape(oval(38, -103, 5), GOLD, 1.7, 1.4, 1)
    for x in (-36, 40):
        p.shape(f"M {x - 11},-62 L {x + 11},-62 L {x + 12},-50 C {x + 21},-50 {x + 21},-40 {x + 14},-40 L {x - 11},-40 Z", RED, 2.4, 3, 1.6)
        p.shape(box(x - 13, -66, x + 13, -58, 4), WARM, 2, 1.6, 0)


def pavilion(p):
    """A round pavilion. Its roof is walked on."""
    p.fill(box(-104, -150, 104, -16), blend(RECESS, WARM, .28), .55)
    for x in (-108, -40, 40, 108):
        column(p, x, -150, -16, 21, ink=2.4)
    slab(p, -128, -18, 128, -8, ink=2.8)
    slab(p, -136, -10, 136, 0, ink=2.8)
    slab(p, -142, -168, 142, -144, MARBLE, 8, 3)
    for x in range(-126, 130, 21):
        p.shape(oval(x, -156, 4.6), GOLD, 1.6, 1.4, 1)
    slab(p, -86, -188, 86, -166, MARBLE, 7, 3)
    for a, b in ((-108, -40), (-40, 40), (40, 108)):
        bloom(p, ("pavilion", a), a, b, -140, 10, sag=14)


def bed(p):
    """A flower bed. Each flower has a stake with a number."""
    p.shape(path([(-108, -2), (-96, -13), (-50, -16), (0, -13), (50, -17), (96, -13), (108, -2)]) + " Z", (132, 82, 74), 2.6, 3, 1.6)
    for i, x in enumerate(range(-90, 96, 30)):
        p.line(f"M {x},-12 L {x},-40", 4.4)
        p.line(f"M {x},-12 L {x},-40", 2.2, WIRE)
        leaf(p, x, -18, 13, -2.5, LEAF, 1.6)
        leaf(p, x, -21, 13, -.6, LEAF, 1.6)
        flower(p, x, -43, 13, (PINK, RED, WARM)[i % 3], -.3, 2)
        p.line(f"M {x + 14},-6 L {x + 14},-20", 3.4, WOOD_DARK)
        p.shape(box(x + 7, -30, x + 21, -18, 2), WARM, 1.6, 0, 0)
        p.line(f"M {x + 10},-26 h 8 M {x + 10},-22 h 5", 1.3)
    slab(p, -118, -9, 118, 0, MARBLE, 4, 2.8)


def weed(p):
    """The one plant in the city that grew."""
    GREEN = (142, 182, 70)
    p.line("M 0,-26 C -8,-42 6,-52 5,-66 M -2,-42 C -8,-48 -12,-50 -15,-54 M 2,-50 C 8,-54 12,-56 15,-58", 6)
    p.line("M 0,-26 C -8,-42 6,-52 5,-66 M -2,-42 C -8,-48 -12,-50 -15,-54 M 2,-50 C 8,-54 12,-56 15,-58", 2.8, GREEN)
    for x, y, r, a in ((-15, -54, 15, -2.7), (15, -58, 14, -.5), (-1, -36, 17, .1), (-3, -32, 17, 3.0)):
        leaf(p, x, y, r, a, GREEN, 1.8)
    p.puffs([(5 + math.cos(i * math.tau / 7) * 6, -71 + math.sin(i * math.tau / 7) * 6, 4.2) for i in range(7)], (255, 214, 64), 2, 0)
    p.shape(oval(5, -71, 4.4), (232, 140, 40), 1.4, 1.2, .8)
    p.shape("M -16,-22 L 16,-22 L 11,0 L -11,0 Z", (222, 116, 76), 2.4, 5, 2, lambda: p.line("M 4,-20 l 3,7 l -4,4 l 3,6", 1.4))
    p.shape(box(-19, -28, 19, -19, 3), (222, 116, 76), 2.4, 3, 1.6)


# Pictures. Each hangs with its middle at 0, 0. The paint has no ink.
# The frame round it does.

def _frame(w, h, gold, fine):
    x, y = w / 2, h / 2
    def draw(p):
        p.out.append(f'<clipPath id="open"><path d="M {-x - 40},{-y - 40} H {x + 40} V {y + 40} H {-x - 40} Z {box(-x, -y, x, y)}" clip-rule="evenodd"/></clipPath><g clip-path="url(#open)">')
        p.shape(box(-x - 9, -y - 9, x + 9, y + 9, 2), gold, 2.4, 3, 2)
        p.out.append("</g>")
        p.line(box(-x - 4.6, -y - 4.6, x + 4.6, y + 4.6, 1), 1.3, blend(gold, CONTOUR, .5))
        p.line(box(-x, -y, x, y), 2.2)
        p.fill(poly([(-x, -y), (x, -y), (x - 3, -y + 3), (-x + 3, -y + 3), (-x + 3, y - 3), (-x, y)]), CONTOUR, .35)
        for sx in (-1, 1):
            for sy in (-1, 1):
                if fine:
                    p.shape(oval(sx * (x + 4), sy * (y + 4), 6.6), gold, 1.8, 2, 1.2)
                    p.line(spiral(sx * (x + 4), sy * (y + 4), 3.8, 1.2, sx), 1.1)
                else:
                    p.fill(oval(sx * (x + 5), sy * (y + 5), 1.3), CONTOUR)
    return T(draw)


def framed(w, h, paint, frame=GOLD):
    border = _frame(w, h, frame, frame is GOLD)
    def draw(c, k):
        inside = c.mask(cbox(-w / 2, -h / 2, w / 2, h / 2))
        c.put(inside, MARBLE)
        paint(c, inside, w / 2, h / 2)
        border(c, k)
    return draw


def hung(w, h, paint, frame=WOOD):
    """A picture that is drawn with the pen."""
    border = _frame(w, h, frame, frame is GOLD)
    def draw(p):
        key = p._key()
        p.out.append(f'<clipPath id="{key}"><path d="{box(-w / 2, -h / 2, w / 2, h / 2)}"/></clipPath><g clip-path="url(#{key})">')
        paint(p, w / 2, h / 2)
        p.out.append("</g>")
    picture_of = T(draw)
    def both(c, k):
        picture_of(c, k)
        border(c, k)
    return Piece.foreground((-w / 2 - 12, -h / 2 - 12, w / 2 + 12, h / 2 + 12), both)


def dab(c, x, y, r, colour):
    """A flower in a painting."""
    c.put(c.mask(lambda p: [p.ellipse(x + math.cos(i * 1.2566) * r * .6, y + math.sin(i * 1.2566) * r * .6, r * .46) for i in range(5)]), colour)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * .32)), GOLD)


def pic_valley(p, w, h):
    """The Academy's own manner: a huge calm valley, lit from the left, with
    a small white city that every line leads to. It is very good."""
    p.fill(box(-w, -h, w, h), p.fall((112, 132, 190), (232, 160, 160), (255, 224, 168)))
    p.fill(oval(-w * .42, -h * .06, h * .5), (255, 240, 196), .35)
    p.fill(oval(-w * .42, -h * .06, h * .26), (255, 250, 222))
    for x, y, r in ((.2, -.66, .3), (.62, -.5, .24), (-.72, -.62, .22)):
        for k in range(4):
            p.fill(oval(x * w + (k - 1.5) * r * w * .42, y * h - (k % 2) * 3, r * w * .3, h * .07), (255, 226, 214))
    # Three ranges, each with a light side.
    for y, dark, lit, peaks in ((.16, (150, 110, 158), (206, 150, 176), ((-.86, .46), (-.2, .3), (.3, .66), (.84, .5))),
                                (.32, (102, 84, 136), (164, 122, 158), ((-.6, .42), (.62, .5), (1.0, .34)))):
        for x, tall in peaks:
            px, top, foot, half = x * w, (y - tall) * h, (y + .2) * h, tall * w * .62
            p.fill(poly([(px, top), (px + half, foot), (px - half, foot)]), dark)
            p.fill(poly([(px, top), (px + half * .10, top + (foot - top) * .34), (px - half * .08, top + (foot - top) * .6), (px + half * .06, foot), (px - half, foot)]), lit)
            p.fill(poly([(px, top), (px + half * .2, top + (foot - top) * .2), (px + half * .05, top + (foot - top) * .16), (px - half * .06, top + (foot - top) * .27), (px - half * .2, top + (foot - top) * .2)]), (255, 238, 226))
    for y, tone, bumps in ((.40, (124, 150, 122), .8), (.58, (88, 126, 104), 1.7), (.78, (56, 96, 90), 2.6)):
        p.fill(path([(-w * 1.1 + i * w * .28, h * y + math.sin(i * bumps) * h * .06) for i in range(9)]) + f" L {w * 1.1},{h * 1.1} L {-w * 1.1},{h * 1.1} Z", tone)
    # The river goes to the city.
    p.fill(f"M {w * .04},{h * .36} C {w * .34},{h * .46} {-w * .3},{h * .52} {-w * .02},{h * .66} C {w * .26},{h * .8} {-w * .5},{h * .86} {-w * .56},{h * 1.02} L {w * .02},{h * 1.02} C {w * .06},{h * .88} {w * .5},{h * .78} {w * .2},{h * .62} C {-w * .02},{h * .5} {w * .42},{h * .44} {w * .1},{h * .36} Z", (255, 226, 178))
    for x, a in ((-.1, .1), (-.05, .15), (.13, .13), (.18, .09)):
        p.fill(box(x * w, h * (.36 - a), x * w + w * .035, h * .37), (255, 250, 238))
    p.fill(box(-w * .01, h * .2, w * .12, h * .37), (255, 250, 238))
    p.fill(f"M {-w * .02},{h * .21} A {w * .075},{h * .17} 0 0 1 {w * .13},{h * .21} Z", (232, 120, 128))
    for i in range(7):
        x, y, r = w * (-.94 + i * .13), h * (.9 - (i % 3) * .05), h * .1
        p.fill(poly([(x - r * .55, y + r), (x + r * .55, y + r), (x, y - r * 1.7)]), (36, 70, 74))


def pic_procession(c, m, w, h):
    """Identical figures with identical flowers. Look: one is out of step."""
    c.put(m, (244, 206, 170))
    c.put(m * c.mask(cbox(-w, h * .5, w, h)), (170, 110, 100))
    c.put(m * c.mask(lambda p: [p.rect(-w + i * w * .25, -h, -w + i * w * .25 + 7, h * .5) for i in range(9)]), (252, 238, 220))
    for i in range(9):
        x, y = -w * .86 + i * w * .215, (h * .12 if i == 6 else 0)
        c.put(m * c.mask(lambda p: (p.poly([(x - 7, h * .72 + y), (x + 7, h * .72 + y), (x + 5, -h * .08 + y), (x - 5, -h * .08 + y)]), p.ellipse(x, -h * .2 + y, 6))), (112, 44, 52))
        dab(c, x + 7, h * .06 + y, 5, PINK_LIGHT)


def pic_leader(kind):
    """The Leader's watercolours. Careful, small and a little wrong."""
    def paint(c, m, w, h):
        c.put(m, (238, 230, 210))
        c.put(m * c.mask(cbox(-w, -h, w, h * .1), blur=3), (178, 200, 214), .7)
        if kind == "house":
            c.put(m * c.mask(cbox(-w, h * .4, w, h)), (150, 168, 120))
            c.put(m * c.mask(lambda p: p.poly([(-w * .5, h * .5), (w * .3, h * .5), (w * .3, -h * .1), (-w * .5, -h * .2)])), (220, 190, 150))
            c.put(m * c.mask(lambda p: p.poly([(-w * .6, -h * .15), (w * .4, -h * .08), (-w * .05, -h * .62)])), (166, 90, 70))
            c.put(m * c.mask(lambda p: ([p.rect(x * w, h * .02, x * w + 7, h * .2) for x in (-.4, -.16, .1)], p.rect(-w * .1, h * .28, w * .02, h * .5))), (90, 74, 70))
        elif kind == "hound":
            c.put(m * c.mask(cbox(-w, h * .5, w, h)), (190, 150, 130))
            c.put(m * c.mask(lambda p: (p.ellipse(-2, h * .16, w * .44, h * .22), p.ellipse(w * .44, -h * .22, w * .2, h * .2), p.poly([(w * .5, -h * .3), (w * .84, -h * .12), (w * .52, -h * .04)]),
                                       [p.rect(x * w, h * .2, x * w + 6, h * .58) for x in (-.4, -.2, .16, .34)], p.line([(-w * .42, h * .1), (-w * .72, -h * .3)], 5))), (210, 178, 120))
            c.put(m * c.mask(lambda p: [p.rect(x * w - 1, h * .5, x * w + 8, h * .64) for x in (-.4, -.2, .16, .34)]), RED)
            c.put(m * c.mask(lambda p: (p.ellipse(w * .5, -h * .26, 2.4), p.ellipse(w * .62, -h * .3, 2.4))), DARK)
        else:
            c.put(m * c.mask(lambda p: [p.ellipse(x * w, y * h, w * .22, h * .13) for x, y in ((-.5, -.5), (.1, -.6), (.6, -.38))]), (250, 248, 240))
            c.put(m * c.mask(cbox(-w, h * .3, w, h)), (110, 150, 170))
            c.put(m * c.mask(lambda p: (p.poly([(-20, h * .42), (18, h * .42), (12, h * .56), (-14, h * .56)]), p.line([(0, h * .42), (0, -h * .1)], 2))), (120, 80, 60))
    return paint


# The pictures that are not allowed. They are drawn with the pen and no
# contour: loud colour, and a hand that enjoys itself.

def pic_faces(p, w, h):
    """TWO FRIENDS. Each has a side and a front, and one eye is shared."""
    p.fill(box(-w, -h, w, h), (255, 186, 64))
    p.fill(path([(-w, h * .5), (-w * .3, h * .1), (w * .3, h * .45), (w, -h * .1), (w, h), (-w, h)]) + " Z", (240, 104, 74))
    p.fill(oval(w * .72, -h * .62, h * .2), (255, 238, 170))
    # The one on the left, in blues.
    p.fill(path([(-w * .16, -h * .92), (-w * .74, -h * .7), (-w * .8, h * .1), (-w * .52, h * .62), (-w * .1, h * .7)]) + " L 0,0 Z", (44, 98, 178))
    p.fill(f"M {-w * .16},{-h * .92} L {w * .02},{-h * .36} L {w * .13},{-h * .02} L {w * .01},{h * .08} L {w * .06},{h * .26} L {-w * .1},{h * .7} L {-w * .26},{h * .1} Z", (126, 200, 226))
    p.fill(path([(-w * .8, h * .98), (-w * .5, h * .5), (-w * .06, h * .62), (-w * .0, h * .98)]) + " Z", (28, 54, 104))
    # The one on the right, in greens and rose.
    p.fill(path([(w * .3, -h * .78), (w * .8, -h * .5), (w * .84, h * .3), (w * .5, h * .72), (w * .2, h * .7)]) + " Z", (38, 142, 112))
    p.fill(f"M {w * .3},{-h * .78} L {w * .12},{-h * .24} L {w * .18},{h * .04} L {w * .08},{h * .2} L {w * .2},{h * .32} L {w * .2},{h * .7} L {w * .5},{h * .2} L {w * .46},{-h * .4} Z", (250, 196, 190))
    p.fill(path([(w * .14, h * .98), (w * .3, h * .6), (w * .7, h * .58), (w * .96, h * .98)]) + " Z", (156, 40, 74))
    for x, y, rx, tone in ((-.44, -.3, .17, (255, 250, 236)), (.12, -.34, .16, (255, 250, 236)), (.6, -.2, .13, (255, 226, 120))):
        p.fill(f"M {x * w - rx * w},{y * h} Q {x * w},{y * h - rx * h * 1.5} {x * w + rx * w},{y * h} Q {x * w},{y * h + rx * h * 1.3} {x * w - rx * w},{y * h} Z", tone)
        p.fill(oval(x * w, y * h, h * .085), (30, 22, 48))
        p.fill(oval(x * w - 1.5, y * h - 2, 1.6), (255, 255, 255))
    p.line(f"M {-w * .5},{h * .34} Q {-w * .24},{h * .5} {-w * .02},{h * .32}", 4.6, (232, 74, 84))
    p.line(f"M {w * .2},{h * .42} Q {w * .4},{h * .62} {w * .64},{h * .36}", 4.6, (232, 74, 84))
    p.line(f"M {-w * .62},{-h * .56} Q {-w * .44},{-h * .72} {-w * .26},{-h * .54} M {w * .48},{-h * .44} Q {w * .62},{-h * .56} {w * .76},{-h * .36}", 3.6, (30, 22, 48))


def pic_storm(p, w, h):
    """TUESDAY. A wind with every colour in it, over one lit window."""
    rng = random.Random("tuesday")
    p.fill(box(-w, -h, w, h), (26, 38, 92))
    tones = ((52, 92, 170), (72, 150, 200), (118, 206, 214), (236, 120, 84), (250, 196, 78), (150, 72, 160), (240, 240, 226))
    # Long strokes that go round two eyes.
    for cx, cy, turn, n in ((-w * .38, -h * .22, 1, 11), (w * .46, -h * .4, -1, 8)):
        for i in range(n, 0, -1):
            rad, a0 = i * h * .105, rng.uniform(0, math.tau)
            for k in range(3):
                a = a0 + k * math.tau / 3
                pts = [(cx + math.cos(a + turn * t * 1.7) * rad * (1.25 - t * .12), cy + math.sin(a + turn * t * 1.7) * rad * (.9 - t * .08)) for t in np.linspace(0, 1, 7)]
                p.line(path(pts), rng.uniform(3.4, 6.4), tones[(i + k * 2) % len(tones)])
        p.fill(oval(cx, cy, h * .1), (255, 228, 120))
        p.fill(oval(cx - 1, cy - 1, h * .05), (255, 250, 226))
    for j in range(5):
        y = h * (.36 + j * .055)
        p.line(path([(-w * 1.1 + i * w * .32, y + math.sin(i * 1.3 + j) * h * .05) for i in range(8)]), 5, ((44, 78, 140), (90, 60, 140), (60, 128, 160))[j % 3])
    p.fill(path([(-w * 1.1, h * .74), (-w * .4, h * .56), (w * .2, h * .72), (w * 1.1, h * .5), (w * 1.1, h * 1.1), (-w * 1.1, h * 1.1)], True), (20, 24, 56))
    x, y = w * .16, h * .74
    p.fill(poly([(x - 11, y), (x - 11, y - 14), (x, y - 25), (x + 11, y - 14), (x + 11, y)]), (12, 14, 36))
    p.fill(box(x - 4, y - 12, x + 4, y - 4), (255, 206, 90))
    p.fill(poly([(x - 4, y - 4), (x + 4, y - 4), (x + 13, y + 12), (x - 9, y + 12)]), (255, 206, 90), .4)
    p.line(f"M {-w * .06},{-h * .9} L {-w * .13},{-h * .3} L {-w * .02},{-h * .34} L {-w * .1},{h * .34}", 3.4, (255, 250, 210))


def pic_sweat(p, w, h):
    """PERSPIRING MAN. He is very warm, and nobody asks him why."""
    p.fill(box(-w, -h, w, h), (54, 168, 156))
    for i in range(7):
        x = -w * 1.05 + i * w * .35
        p.line(path([(x + math.sin(k * 1.4 + i) * 5, -h * 1.05 + k * h * .36) for k in range(7)]), 6, (246, 140, 78) if i % 2 else (90, 200, 180))
    SKIN, HOT = (246, 160, 118), (226, 96, 84)
    p.fill(path([(-w * 1.0, h * 1.05), (-w * .78, h * .56), (-w * .24, h * .42), (w * .24, h * .42), (w * .78, h * .56), (w * 1.0, h * 1.05)]) + " Z", (250, 246, 230))
    p.fill(poly([(-w * .2, h * .2), (w * .2, h * .2), (w * .24, h * .5), (0, h * .66), (-w * .24, h * .5)]), HOT)
    p.fill(poly([(-w * .07, h * .6), (w * .07, h * .6), (w * .13, h * 1.05), (-w * .13, h * 1.05)]), (150, 34, 60))
    face = path([(0, -h * .74), (w * .5, -h * .5), (w * .52, -h * .04), (w * .28, h * .32), (-w * .22, h * .34), (-w * .5, h * .02), (-w * .48, -h * .48)], True)
    p.shape(face, SKIN, 0, (w * .2, 0), 4, dark=HOT)
    p.fill(path([(-w * .5, -h * .5), (-w * .2, -h * .84), (w * .3, -h * .82), (w * .54, -h * .44), (w * .2, -h * .6), (-w * .2, -h * .58)], True), (70, 44, 74))
    for s in (-1, 1):
        p.fill(oval(s * w * .2, -h * .22, w * .15, h * .125), (255, 252, 240))
        p.fill(oval(s * w * .2 + 2, -h * .25, w * .055), (30, 22, 48))
        p.line(f"M {s * w * .06},{-h * .4} L {s * w * .36},{-h * (.45 if s > 0 else .5)}", 4.4, (70, 44, 74))
        p.fill(oval(s * w * .33, -h * .02, w * .1, h * .06), HOT, .7)
    p.line(f"M 0,{-h * .2} Q {-w * .13},{-h * .02} {w * .05},{h * .01}", 3.4, (190, 70, 74))
    p.line(path([(-w * .2, h * .17), (-w * .1, h * .13), (0, h * .18), (w * .1, h * .13), (w * .2, h * .17)]), 4, (120, 30, 54))
    for x, y, r in ((-.42, -.5, 6), (-.1, -.62, 5), (.3, -.56, 7), (.5, -.2, 6), (-.54, -.1, 7), (-.36, .2, 5), (.42, .18, 6), (-.62, .5, 7), (.62, .44, 6), (.02, .4, 5), (-.36, .76, 7), (.4, .82, 6)):
        a, b = x * w, y * h
        p.fill(f"M {a},{b - r * 2} C {a - r * 1.2},{b - r * .3} {a - r},{b + r} {a},{b + r} C {a + r},{b + r} {a + r * 1.2},{b - r * .3} {a},{b - r * 2} Z", (190, 238, 255))
        p.fill(oval(a - r * .3, b, r * .26, r * .42), (255, 255, 255))


def pic_laugh(p, w, h):
    """A DESK. A very large one, and a very small hat. No name is on it."""
    p.fill(box(-w, -h, w, h), (236, 74, 72))
    for i in range(13):
        a0 = -math.pi + i * math.pi / 13
        if i % 2:
            p.fill(poly([(0, h * .1), (math.cos(a0) * w * 2, h * .1 + math.sin(a0) * w * 2), (math.cos(a0 + .24) * w * 2, h * .1 + math.sin(a0 + .24) * w * 2)]), (255, 190, 80))
    # The chair is a throne, and the shadow is larger than both.
    p.fill(path([(-w * .34, h * .1), (-w * .36, -h * .62), (0, -h * .94), (w * .36, -h * .62), (w * .34, h * .1)]) + " Z", (96, 26, 66))
    p.fill(path([(-w * .24, h * .1), (-w * .26, -h * .5), (0, -h * .74), (w * .26, -h * .5), (w * .24, h * .1)]) + " Z", (150, 40, 84))
    p.fill(poly([(-13, h * .04), (13, h * .04), (17, -h * .08), (-17, -h * .08)]), (40, 40, 60))
    p.fill(path([(-19, -h * .08), (-14, -h * .24), (0, -h * .32), (14, -h * .24), (19, -h * .08)]) + " Z", (62, 70, 74))
    p.fill(oval(0, -h * .16, 3.4), (255, 206, 90))
    p.fill(box(-w * .96, h * .08, w * .96, h * .26, 3), (255, 214, 150))
    p.fill(poly([(-w * .9, h * .26), (w * .9, h * .26), (w * .84, h * 1.05), (-w * .84, h * 1.05)]), (176, 100, 66))
    for x in (-.62, 0, .62):
        p.fill(box(x * w - w * .22, h * .38, x * w + w * .22, h * .9, 2), (130, 66, 56))
        p.fill(oval(x * w, h * .62, 4), (255, 206, 90))
    for s in (-1, 1):
        p.fill(oval(s * 13, h * .07, 6, 4), (252, 206, 176))
    # Five telephones, and nobody calls.
    for i, x in enumerate((-.78, -.56, -.36, .46, .7)):
        a = x * w
        p.fill(path([(a - 8, h * .09), (a - 5, -h * .03), (a + 5, -h * .03), (a + 8, h * .09)]) + " Z", ((40, 60, 120), (38, 142, 112), (40, 40, 60))[i % 3])
        p.line(f"M {a - 8},{-h * .03} Q {a},{-h * .14} {a + 8},{-h * .03}", 4, ((40, 60, 120), (38, 142, 112), (40, 40, 60))[i % 3])


def empty_nail(p):
    """The space that was kept for a picture nobody asked for."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.line(f"M {sx * 50},{sy * 20} L {sx * 50},{sy * 38} L {sx * 30},{sy * 38}", 3.4, WARM)
    p.shape(oval(0, -28, 4), IRON, 1.6, 1.4, 1)
    p.line("M 0,-24 l 5,8", 1.4, CONTOUR, .5)


# The rooms inside. A wall has no contour round its parts, only tones.

def _quiet(p, d, colour, shade=0.0, lit=0.0, marks=None):
    p.shape(d, colour, 0, shade, lit, marks)


def _pilaster(p, x, top, foot, w, colour):
    """A column that is part of a wall: tones, and one thin edge."""
    h, line = w / 2, blend(colour, CONTOUR, .5)
    _quiet(p, box(x - h, top + 12, x + h, foot), colour, w * .3, w * .1)
    for k in (-.4, 0, .4):
        p.line(f"M {x + k * h},{top + 40} V {foot - 34}", 2.4, blend(colour, COOL, .3))
    for a, b, g in ((top, top + 15, 9), (foot - 26, foot, 7), (foot - 34, foot - 26, 3)):
        _quiet(p, box(x - h - g, a, x + h + g, b, 4), colour, 4, 2.4)
        p.line(f"M {x - h - g + 2},{b} H {x + h + g - 2}", 2, line)
    p.line(f"M {x - h},{top + 16} V {foot - 34} M {x + h},{top + 16} V {foot - 34}", 1.8, line)
    for s in (-1, 1):
        p.line(spiral(x + s * h * .7, top + 24, w * .16, 1.4, s), 2.4, line)


def _cornice(p, w, colour, band):
    line = blend(colour, CONTOUR, .5)
    _quiet(p, box(-9, 0, w + 9, 34), blend(colour, COOL, .4))
    _quiet(p, box(-9, 32, w + 9, 47), colour, 0, 3)
    p.line(f"M 0,47 H {w}", 2.4, line)
    for x in range(8, int(w), 32):
        _quiet(p, box(x, 48, x + 16, 59, 2), colour, 3, 0)
        p.line(f"M {x},59 H {x + 16}", 1.6, line)
    p.fill(box(0, 64, w, 69), band)


def _dado(p, w, top, g, colour, step):
    """Wood panels along the foot of a wall."""
    line = blend(colour, CONTOUR, .5)
    p.fill(box(0, top, w, g), colour)
    n = round(w / step)
    for i in range(n):
        x = i * w / n
        _quiet(p, box(x + 9, top + 20, x + w / n - 9, g - 18, 3), blend(colour, CONTOUR, .22))
        _quiet(p, box(x + 14, top + 25, x + w / n - 14, g - 23, 2), blend(colour, WARM, .08), 4, 2.4)
    _quiet(p, box(-9, top - 5, w + 9, top + 8), blend(colour, WARM, .3), 0, 3)
    p.line(f"M 0,{top + 9} H {w}", 2.4, line)
    p.fill(box(0, g - 10, w, g), blend(colour, CONTOUR, .4))


def _paper(p, w, y0, y1, colour, glyph, dx=64, dy=56):
    """A pattern printed on a wall: a tint, so it reads on each tone."""
    for j, y in enumerate(range(int(y0), int(y1), dy)):
        for x in range(-dx if j % 2 else -dx // 2, int(w) + dx, dx):
            glyph(x, y, colour)


def studio_wall(p):
    """The great studio of the Academy: tall windows and red curtains."""
    w, g = 1600, INTERIOR_FLOOR
    WALL = (232, 200, 184)
    p.fill(box(0, 0, w, g), p.fall(blend(WALL, COOL, .42), WALL, blend(WALL, WARM, .25)))
    joints(p, 0, 80, w, 390, "studio", 34, blend(WALL, COOL, .22), .5)
    line = blend(IRON, WALL, .15)
    # The two middle bays have pictures and no window.
    for x in (120, 1140):
        d = arch(x, x + 240, 150, 332, 88)
        p.fill(arch(x - 12, x + 252, 150, 340, 100), blend(WALL, WARM, .45))
        def sky(x=x):
            p.puffs([(x + 70 + i * 22, 262 - (i % 2) * 10, 17) for i in range(4)], (255, 250, 240), 0, 0)
            p.fill(poly([(x - 10, 332), (x + 40, 296), (x + 90, 306), (x + 140, 276), (x + 210, 300), (x + 260, 286), (x + 260, 340), (x - 10, 340)]), (164, 204, 160))
            for a in (30, 120):
                p.fill(poly([(x + a, 340), (x + a + 90, 50), (x + a + 122, 50), (x + a + 32, 340)]), WARM, .4)
        _quiet(p, d, p.fall((132, 202, 232), (196, 230, 236), (255, 230, 200)), 0, 0, sky)
        p.line(d, 5, line)
        for i in (1, 2, 3):
            p.line(f"M {x + i * 60},{68 if i == 2 else 78} V 332", 4, line)
        p.line(f"M {x},176 H {x + 240} M {x},252 H {x + 240}", 4, line)
        # Light on the wall and a swag of red cloth.
        for s, e in ((-1, x - 16), (1, x + 256)):
            _quiet(p, f"M {e},58 C {e - s * 4},150 {e - s * 34},200 {e - s * 2},250 C {e + s * 10},300 {e + s * 4},350 {e + s * 8},392 L {e + s * 30},392 L {e + s * 30},58 Z", RED, 7, 0)
            p.line(f"M {e + s * 12},70 C {e + s * 6},160 {e + s * 2},190 {e + s * 12},246 M {e + s * 18},270 V 380", 2.6, RED_DARK)
            _quiet(p, box(min(e - s * 6, e + s * 30), 242, max(e - s * 6, e + s * 30), 256, 6), GOLD, 3, 2)
    _dado(p, w, 400, g, (164, 104, 96), 114)
    _cornice(p, w, (246, 228, 212), RED)
    for x in (72, 412, 752, 1092, 1432):
        _pilaster(p, x, 47, g, 36, (246, 228, 212))


def gallery_wall(p):
    """The State Gallery: red silk, gold rails, a great deal of room."""
    w, g = 1600, INTERIOR_FLOOR
    SILK = (176, 38, 54)
    p.fill(box(0, 0, w, g), p.fall(blend(SILK, CONTOUR, .55), SILK, blend(SILK, (240, 90, 80), .28)))
    def bud(x, y, colour):
        p.fill(f"M {x},{y - 15} C {x + 10},{y - 5} {x + 9},{y + 5} {x},{y + 10} C {x - 9},{y + 5} {x - 10},{y - 5} {x},{y - 15} Z "
               f"M {x + 4},{y + 13} C {x + 14},{y + 10} {x + 20},{y} {x + 17},{y - 9} C {x + 24},{y + 4} {x + 16},{y + 18} {x + 4},{y + 17} Z "
               f"M {x - 4},{y + 13} C {x - 14},{y + 10} {x - 20},{y} {x - 17},{y - 9} C {x - 24},{y + 4} {x - 16},{y + 18} {x - 4},{y + 17} Z", colour, .22)
    _paper(p, w, 110, 392, CONTOUR, bud)
    # A lamp of its own for each place where a picture hangs.
    for x in (285, 800, 1315):
        p.beam(x, 74, 30, x, 396, 170, (255, 214, 150), .12)
    p.fill(box(0, 78, w, 84), GOLD)
    p.fill(box(0, 84, w, 87), GOLD_DARK)
    _dado(p, w, 402, g, (222, 196, 188), 100)
    _cornice(p, w, (250, 234, 214), GOLD)
    for x in (30, 540, 1060, 1570):
        _pilaster(p, x, 47, g, 44, (250, 234, 214))


def cellar_wall(p):
    """The basement: whitewash, pipes, and one bulb each for the pictures."""
    w, g = 1600, INTERIOR_FLOOR
    WALL = (128, 116, 146)
    p.fill(box(0, 0, w, g), p.fall(blend(WALL, CONTOUR, .5), WALL, blend(WALL, CONTOUR, .22)))
    rng = random.Random("cellar")
    # Whitewash that has come away from the brick.
    joints(p, 0, 100, w, g - 30, "cellar", 26, blend(WALL, CONTOUR, .3), .5)
    for i in range(9):
        x, y, s = 60 + i * 178 + rng.uniform(-30, 30), rng.choice((180, 330, 420)) + rng.uniform(-20, 20), rng.uniform(.8, 1.4)
        d = path([(x + math.cos(a) * r * s, y + math.sin(a) * r * .6 * s) for a, r in ((k * math.tau / 9, rng.uniform(26, 48)) for k in range(9))], True)
        def brick(x=x, y=y):
            p.fill(box(x - 80, y - 60, x + 80, y + 60), (150, 84, 88))
            for j in range(-4, 5):
                p.line(f"M {x - 80},{y + j * 13} H {x + 80}", 2.4, (98, 54, 72))
                for k in range(-4, 5):
                    p.line(f"M {x + k * 26 + (j % 2) * 13},{y + j * 13} v 13", 2.4, (98, 54, 72))
        _quiet(p, d, (150, 84, 88), 0, 0, brick)
        p.line(d, 2.4, blend(WALL, WARM, .35))
    p.fill(box(0, 462, w, g), blend(WALL, CONTOUR, .45))
    # Pipes, with collars, a valve and a drip.
    for y, r, tone in ((64, 11, (112, 156, 148)), (92, 6, (186, 118, 84))):
        p.fill(box(0, y - r - 2, w, y + r + 2), CONTOUR)
        p.fill(box(0, y - r, w, y + r), tone)
        p.fill(box(0, y - r + 2, w, y - r + 2 + r * .45), blend(tone, WARM, .5))
        p.fill(box(0, y + r * .4, w, y + r), blend(tone, CONTOUR, .4))
    for x in range(90, w, 200):
        p.shape(box(x, 49, x + 16, 79, 3), (112, 156, 148), 2.2, 4, 2)
        p.shape(box(x + 60, 83, x + 70, 101, 2), (186, 118, 84), 2, 3, 1.4)
    for x in range(250, 1500, 220):
        p.beam(x, 142, 9, x, 372, 92, (255, 226, 150), .15)
        p.line(f"M {x},100 V 126", 2.6)
        p.fill(oval(x, 138, 20), (255, 226, 150), .3)
        p.shape(oval(x, 138, 9), (255, 240, 178), 2.2, 0, 0)
        p.shape(box(x - 5, 122, x + 5, 131, 2), IRON, 2, 2, 1)


def works_wall(p):
    """One bay of the Flower Works, under the gardens."""
    w, g = 700, INTERIOR_FLOOR
    WALL = (108, 72, 98)
    p.fill(box(0, 0, w, g), p.fall(blend(WALL, CONTOUR, .6), WALL, blend(WALL, CONTOUR, .3)))
    joints(p, 0, 70, w, g - 20, "works", 24, blend(WALL, CONTOUR, .4), .6)
    STEEL = (92, 86, 116)
    for x in (0, 337, 674):
        _quiet(p, box(x, 0, x + 26, g), STEEL, 7, 3)
        for y in range(90, g, 60):
            p.fill(oval(x + 7, y, 2.6), blend(STEEL, CONTOUR, .5))
            p.fill(oval(x + 19, y, 2.6), blend(STEEL, CONTOUR, .5))
    p.shape(box(-9, 46, w + 9, 68), STEEL, 2.4, 5, 3)
    for x in (110, 236, 450, 576):
        p.beam(x, 124, 20, x, 470, 92, (255, 206, 140), .11)
        p.line(f"M {x},68 V 104", 2.6)
        p.shape(f"M {x - 25},126 C {x - 21},108 {x - 9},106 {x - 7},102 L {x + 7},102 C {x + 9},106 {x + 21},108 {x + 25},126 Z", RED, 2.4, 5, 2)
        p.shape(f"M {x - 8},127 A 8,7 0 0 0 {x + 8},127 Z", (255, 240, 178), 1.8, 0, 0)
    # Shelves of petals, by colour.
    for row, y in enumerate((236, 306)):
        p.shape(box(44, y, 320, y + 9, 3), WOOD_DARK, 2.2, 3, 2)
        for i, x in enumerate(range(58, 300, 43)):
            p.puffs([(x + 7, y - 28, 8), (x + 17, y - 33, 9), (x + 27, y - 28, 8)], (PINK, PINK_LIGHT, RED)[(i + row) % 3], 1.9, 0)
            p.shape(box(x, y - 26, x + 34, y, 2), WOOD, 2, 4, 2)
            p.shape(box(x + 9, y - 18, x + 25, y - 8, 1), WARM, 1.3, 0, 0)
    # Reels of wire on a rack.
    p.shape(box(392, 312, 608, 322, 3), WOOD_DARK, 2.2, 3, 2)
    for x in (430, 500, 570):
        p.shape(oval(x, 280, 32), WOOD, 2.4, 7, 2.6)
        p.shape(oval(x, 280, 23), WIRE, 2, 5, 2)
        for r in (18, 13):
            p.line(oval(x, 280, r), 1.6, blend(WIRE, COOL, .5))
        p.shape(oval(x, 280, 7), WOOD_DARK, 1.8, 2, 1)
    p.fill(box(0, g - 26, w, g), blend(WALL, CONTOUR, .55))
    for x in range(0, w, 50):
        p.fill(poly([(x, g - 26), (x + 25, g - 26), (x + 11, g - 14), (x - 14, g - 14)]), GOLD, .8)


def ministry_wall(p):
    """One bay of the Ministry of Seasons: green paper, and doors to the
    departments that are not needed now."""
    w, g = 800, 640
    WALL = (150, 190, 168)
    p.fill(box(0, 0, w, g), p.fall(blend(WALL, COOL, .55), WALL, blend(WALL, WARM, .22)))
    def tulip(x, y, colour):
        p.line(f"M {x},{y + 18} V {y}", 2.4, colour, .24)
        p.fill(f"M {x - 8},{y - 12} L {x - 3},{y - 5} L {x},{y - 14} L {x + 3},{y - 5} L {x + 8},{y - 12} C {x + 10},{y} {x + 5},{y + 5} {x},{y + 5} C {x - 5},{y + 5} {x - 10},{y} {x - 8},{y - 12} Z", colour, .24)
        p.fill(f"M {x},{y + 16} C {x + 4},{y + 6} {x + 12},{y + 6} {x + 14},{y + 4} C {x + 13},{y + 13} {x + 7},{y + 18} {x},{y + 16} Z", colour, .24)
    _paper(p, w, 104, 500, (70, 120, 120), tulip, 80, 60)
    _dado(p, w, 516, g, (150, 92, 80), 80)
    # A lamp on a rod, a door and its planks, for each department.
    for x in (250, 560):
        p.beam(x, 170, 28, x, 636, 116, (255, 246, 196), .15)
        p.line(f"M {x},50 V 142", 3)
        p.shape(f"M {x - 34},172 C {x - 30},150 {x - 12},148 {x - 9},140 L {x + 9},140 C {x + 12},148 {x + 30},150 {x + 34},172 Z", LEAF_DARK, 2.6, 7, 3)
        p.shape(f"M {x - 12},173 A 12,9 0 0 0 {x + 12},173 Z", (255, 244, 184), 2, 0, 0)
        DOOR = (176, 116, 90)
        p.shape(box(x - 46, 506, x + 46, g + 9, 3), blend(DOOR, WARM, .3), 2.6, 5, 2.4)
        p.shape(box(x - 36, 516, x + 36, g + 9, 2), DOOR, 2.2, 5, 2)
        p.shape(box(x - 25, 526, x + 25, 570, 2), (206, 230, 226), 2, 4, 0, lambda x=x: p.fill(poly([(x - 20, 572), (x + 4, 524), (x + 16, 524), (x - 8, 572)]), WARM, .7))
        p.shape(box(x - 25, 582, x + 25, 622, 2), DOOR, 1.8, 3, 1.6)
        p.shape(oval(x + 30, 588, 4), GOLD, 1.6, 1.4, 1)
        plank(p, x - 58, 614, x + 58, 580, 14)
        plank(p, x - 56, 552, x + 56, 566, 13)
    # Rain in a jar, a cloud on a string, a sun in disgrace: put away.
    p.out.append('<g transform="translate(-236,-140)">')
    p.shape(box(364, 452, 446, 461, 3), WOOD_DARK, 2.2, 3, 2)
    p.line("M 376,461 v 10 M 434,461 v 10", 4)
    p.shape("M 372,452 L 372,424 Q 372,418 378,418 L 390,418 Q 396,418 396,424 L 396,452 Z", (170, 210, 234), 2.2, 4, 2, lambda: p.line("M 379,428 v 7 M 386,434 v 7 M 390,426 v 6", 2, (70, 120, 180)))
    p.shape(box(376, 412, 392, 419, 2), WOOD, 2, 2, 1)
    p.shape(oval(422, 436, 14), (255, 206, 90), 2.2, 4, 2)
    p.line("M 415,434 h 4 M 425,434 h 4 M 417,442 q 5,-4 10,0", 1.8)
    p.out.append("</g>")
    p.line("M 700,60 V 236", 2)
    p.puffs([(676, 256, 14), (694, 246, 18), (714, 248, 17), (730, 258, 12), (704, 262, 15)], (214, 224, 238), 2.4, 1.8)
    for x in (682, 704, 726):
        p.line(f"M {x},274 v 14", 1.6)
        p.shape(f"M {x},284 C {x - 7},296 {x - 6},302 {x},302 C {x + 6},302 {x + 7},296 {x},284 Z", (120, 176, 220), 1.8, 0, 1.4)
    _cornice(p, w, (226, 216, 200), RED)
    for x in (-4, 804):
        _pilaster(p, x, 47, g, 40, (226, 216, 200))


def cabinet(p):
    """A filing cabinet for weather. It is as wide as what it hides."""
    STEEL = (104, 158, 142)
    p.shape("M -32,-92 Q -32,-97 -27,-97 L 27,-97 Q 32,-97 32,-92 L 33,-1 L -33,-1 Z", STEEL, 3, 6, 2.6)
    for i, colour in enumerate((PINK, (250, 206, 84), (224, 112, 50), (160, 208, 240))):
        y = -91 + i * 22
        out = 2.5 if i == 2 else 0
        p.shape(box(-27 - out, y, 27 + out, y + 19, 2.5), blend(STEEL, WARM, .22), 2, 3.4, 1.8)
        p.shape(box(-12, y + 3, 12, y + 10, 1.5), WARM, 1.4, 0, 0)
        p.fill(box(-11, y + 4, -4, y + 9), colour)
        p.shape(box(-8, y + 12.5, 8, y + 16, 1.7), GOLD, 1.3, 0, 0)
        if i == 2:
            # A leaf that somebody filed badly.
            leaf(p, 15, y + 2, 15, -.9, (222, 108, 48), 1.6)


def season_dial(p):
    """The dial of the year. Its hand is nailed down."""
    r = 90
    p.shape(oval(0, 0, r + 12), GOLD, 3.4, 10, 5)
    for i in range(12):
        a = i * math.pi / 6
        p.shape(oval(math.cos(a) * (r + 5.5), math.sin(a) * (r + 5.5), 3.2), GOLD, 1.4, 1, .8)
    for i, colour in enumerate((PINK, (255, 208, 92), (232, 124, 58), (176, 212, 244))):
        a0 = -math.pi * .75 + i * math.pi / 2
        a, b = (math.cos(a0) * r, math.sin(a0) * r), (math.cos(a0 + math.pi / 2) * r, math.sin(a0 + math.pi / 2) * r)
        p.shape(f"M 0,0 L {a[0]},{a[1]} A {r},{r} 0 0 1 {b[0]},{b[1]} Z", colour, 2.6, 5, 2.4)
    flower(p, 0, -62, 18, WARM, -.3, 2.2)
    p.fill(poly([(54 + math.cos(i * math.pi / 8) * (30 if i % 2 else 21), math.sin(i * math.pi / 8) * (30 if i % 2 else 21)) for i in range(16)]), (246, 160, 50))
    p.shape(oval(54, 0, 17), (255, 236, 150), 2, 3, 1.4)
    leaf(p, -14, 70, 36, -.85, (172, 70, 36), 2.2)
    for i in range(3):
        a = i * math.pi / 3 + .5
        p.line(f"M {-54 - math.cos(a) * 17},{-math.sin(a) * 17} L {-54 + math.cos(a) * 17},{math.sin(a) * 17}", 6)
        p.line(f"M {-54 - math.cos(a) * 17},{-math.sin(a) * 17} L {-54 + math.cos(a) * 17},{math.sin(a) * 17}", 2.8, WARM)
    # Summer, autumn and winter are crossed out.
    for x, y in ((56, 0), (0, 58), (-56, 0)):
        for w, tone in ((8.4, CONTOUR), (4.2, RED)):
            p.line(f"M {x - 21},{y - 19} L {x + 21},{y + 19} M {x - 19},{y + 21} L {x + 20},{y - 20}", w, tone)
    p.shape("M -8,4 L -4,-34 L -11,-34 L 0,-54 L 11,-34 L 4,-34 L 8,4 Z", IRON, 2.4, 3, 1.6)
    p.shape(oval(0, 0, 12), IRON, 2.6, 4, 2)
    for x, a in ((-4, -.5), (5, .4)):
        p.line(f"M {x},-22 l {math.sin(a) * 14},-9", 5)
        p.line(f"M {x},-22 l {math.sin(a) * 14},-9", 2.4, WIRE)
        p.shape(oval(x + math.sin(a) * 14, -32, 4.4, 3), WIRE, 1.5, 1, .8)


def leaf_case(p):
    """The evidence: one brown leaf, under glass."""
    p.shape("M -34,-38 L 34,-38 C 32,-24 36,-12 36,0 L -36,0 C -36,-12 -32,-24 -34,-38 Z", RED, 2.8, 7, 2.4)
    for x in (-18, 0, 18):
        p.line(f"M {x},-32 C {x - 2},-20 {x + 2},-10 {x},-2", 2, RED_DARK)
    p.shape(box(-39, -48, 39, -36, 5), GOLD, 2.6, 4, 2.2)
    for x in (-30, -10, 10, 30):
        p.shape(f"M {x - 10},-37 Q {x},-24 {x + 10},-37 Z", GOLD, 1.6, 0, 0)
    dome = "M -28,-48 L -28,-78 C -28,-116 28,-116 28,-78 L 28,-48 Z"
    p.fill(dome, (196, 232, 240), .62)
    leaf(p, 0, -52, 42, -1.45, (222, 108, 48), 2.2)
    p.line("M 2,-66 l 9,-6 M 1,-66 l -8,-7 M 4,-78 l 8,-5 M 3,-78 l -7,-6", 1.5)
    p.line(dome, 2.6)
    p.line("M -20,-56 L -20,-78 C -20,-90 -14,-98 -6,-101", 4, WARM)
    p.line("M 20,-60 v 8", 3, WARM)
    p.shape(oval(0, -108, 4), GOLD, 1.8, 1.2, 1)


def flower_belt(p, t):
    """The belt that carries spring upstairs. Its top is walked on."""
    for x in (-206, -72, 62, 194):
        p.shape(poly([(x + 1, -48), (x + 13, -48), (x + 17, 0), (x - 3, 0)]), IRON, 2.6, 4, 2)
    for i in range(8):
        d = i * 56 + t * 56
        x = -196 + d - (448 if d > 420 else 0)
        p.line(f"M {x},-62 V -78", 4)
        p.line(f"M {x},-62 V -78", 1.9, WIRE)
        leaf(p, x, -68, 11, -.5, LEAF, 1.5)
        flower(p, x, -86, 12, PINK if i % 2 else WARM, 0, 2)
    p.shape(box(-226, -65, 226, -43, 11), IRON, 3, 5, 0, lambda: [
        p.fill(poly([(a, -65), (a + 9, -65), (a + 5, -43), (a - 4, -43)]), blend(IRON, CONTOUR, .4)) for a in ((-240 + i * 28 + t * 28) for i in range(18))])
    p.line("M -216,-62 H 216", 2.4, blend(IRON, WARM, .55))
    for x in (-213, -70, 70, 213):
        p.shape(oval(x, -54, 9.4), GOLD, 2.4, 3, 1.8)
        a = t * math.tau / 4 + x
        p.line(f"M {x - math.cos(a) * 6},{-54 - math.sin(a) * 6} L {x + math.cos(a) * 6},{-54 + math.sin(a) * 6}", 2)


def valley(p):
    p.fill(box(36, -132, 116, -62), p.fall((255, 178, 150), (255, 226, 170)))
    p.shape(oval(58, -104, 9), (255, 246, 200), 0, 0, 0)
    p.fill(poly([(34, -84), (56, -112), (76, -90), (96, -120), (118, -88), (118, -60), (34, -60)]), (178, 98, 130))
    p.fill(poly([(34, -72), (60, -86), (90, -74), (118, -84), (118, -60), (34, -60)]), (104, 128, 112))
    p.fill(poly([(56, -60), (96, -60), (81, -80), (77, -80)]), (255, 230, 200))


def one_weed(p):
    """Nettie Thorne's weed. Nobody told the robot that it is there."""
    p.fill(box(36, -132, 116, -62), (190, 228, 222))
    p.fill(box(36, -76, 116, -62), (150, 112, 96))
    p.line("M 76,-68 Q 70,-88 80,-104", 4.4, (110, 156, 62))
    leaf(p, 74, -80, 22, -2.6, (142, 182, 70), 0)
    leaf(p, 75, -86, 22, -.5, (142, 182, 70), 0)
    p.puffs([(81 + math.cos(i * math.tau / 7) * 8, -110 + math.sin(i * math.tau / 7) * 8, 5) for i in range(7)], (255, 214, 64), 0, 0)
    p.fill(oval(81, -110, 5), (232, 140, 40))


def painting_robot(p, t, picture=valley):
    """A robot apprentice at an easel. The picture is good. It paints, stops,
    and looks."""
    reach = math.sin(t * 4 * math.pi) if t < .75 else 0
    # The easel and the picture.
    for a, b in ((44, 66), (108, 86)):
        p.line(f"M {a},-2 L {b},-150", 9)
        p.line(f"M {a},-2 L {b},-150", 4.6, WOOD)
    p.shape(box(33, -137, 119, -57, 2), WARM, 2.6, 3, 0)
    key = p._key()
    p.out.append(f'<clipPath id="{key}"><path d="{box(37, -133, 115, -61)}"/></clipPath><g clip-path="url(#{key})">')
    picture(p)
    p.out.append("</g>")
    p.shape(box(30, -60, 122, -51, 3), WOOD, 2.4, 3, 1.8)
    for x, tone in ((48, RED), (62, GOLD), (76, (110, 180, 214))):
        p.shape(box(x, -68, x + 9, -59, 2), tone, 1.5, 2, 1)
    # The robot: a drum on one wheel, with a lens and a beret.
    p.shape(oval(-24, -14, 14), IRON, 2.8, 4, 2)
    p.shape(oval(-24, -14, 6), GOLD, 2, 2, 1.2)
    a = t * math.tau if t < .25 else math.tau * .25
    p.line(f"M {-24 - math.cos(a) * 4},{-14 - math.sin(a) * 4} L {-24 + math.cos(a) * 4},{-14 + math.sin(a) * 4}", 1.5)
    def smock():
        p.fill(box(-60, -52, 10, -44), RED)
        for x, y, tone in ((-38, -62, PINK), (-30, -36, GOLD), (-14, -58, (110, 180, 214)), (-18, -34, RED)):
            p.fill(oval(x, y, 3.4, 2.8), tone)
    p.shape("M -44,-80 C -38,-86 -10,-86 -4,-80 C 0,-62 2,-42 0,-26 C -14,-20 -34,-20 -48,-26 C -50,-42 -48,-62 -44,-80 Z", MARBLE, 2.8, 9, 2.6, smock)
    look = 2 if t < .75 else -4
    p.shape(box(-30, -94, -18, -80, 3), IRON, 2.2, 3, 1.4)
    p.shape(box(-47, -126, -2, -89, 13), MARBLE, 2.8, 7, 2.6)
    p.shape(oval(-14 + look, -107, 13), IRON, 2.6, 0, 1.6)
    p.shape(oval(-12 + look, -107, 8.4), (112, 226, 236), 2, 3, 0)
    p.fill(oval(-15 + look, -110, 2.8), WARM)
    p.shape("M -52,-124 C -56,-140 -30,-146 -10,-138 C 2,-133 4,-126 -2,-122 C -16,-128 -36,-128 -52,-124 Z", RED, 2.6, 5, 2.2)
    p.line("M -28,-141 q 1,-7 5,-9", 4)
    # The arm, with the brush.
    hx, hy = 24 + reach * 5, -96 + reach * 20
    arm = f"M -10,-68 Q 4,-56 12,-62 L {hx},{hy}"
    p.line(arm, 10.5)
    p.line(arm, 5.6, IRON)
    p.shape(oval(12, -62, 5.4), GOLD, 2, 2, 1.2)
    p.line(f"M {hx - 7},{hy + 2} L {hx + 14},{hy - 3}", 6)
    p.line(f"M {hx - 7},{hy + 2} L {hx + 14},{hy - 3}", 2.8, WOOD)
    p.shape(oval(hx, hy, 5.6), GOLD, 2, 2, 1.2)
    p.shape(f"M {hx + 12},{hy - 7} Q {hx + 19},{hy - 9} {hx + 23},{hy - 5} Q {hx + 17},{hy + 2} {hx + 13},{hy + 1} Z", RED, 1.7, 0, 0)


def rope(p):
    d = path([(-58 + i * 14.5, -41 + 19 * math.sin(i / 8 * math.pi)) for i in range(9)])
    p.line(d, 11)
    p.line(d, 6.6, RED)
    p.line(path([(-56 + i * 14, -43 + 19 * math.sin(i / 8 * math.pi)) for i in range(9)]), 1.8, blend(RED, WARM, .5))
    for x in (-60, 60):
        p.shape(f"M {x - 13},0 C {x - 12},-8 {x - 4},-7 {x - 3.4},-14 L {x - 3.4},-44 L {x + 3.4},-44 L {x + 3.4},-14 C {x + 4},-7 {x + 12},-8 {x + 13},0 Z", GOLD, 2.4, 3, 1.6)
        p.shape(oval(x, -48, 7), GOLD, 2.4, 2.6, 1.8)


def notice(half):
    """A notice board. The room writes on it."""
    return lambda p: carved(p, -half, -16, half, 16)


def bench(p):
    for x in (-46, 46):
        p.shape(f"M {x - 11},-24 C {x - 4},-16 {x - 6},-8 {x - 13},0 L {x + 13},0 C {x + 6},-8 {x + 4},-16 {x + 11},-24 Z", MARBLE_DARK, 2.6, 4, 2)
        p.line(spiral(x, -10, 4, 1.2), 1.3)
    slab(p, -64, -35, 64, -22, MARBLE, 6, 2.8)
    crack(p, 24, -34, .5)


def fg(frame, draw):
    return Piece.foreground(frame, T(draw))


def wall(frame, draw):
    return Piece(frame, T(draw))


def picture(w, h, paint, frame=GOLD):
    return Piece.foreground((-w / 2 - 12, -h / 2 - 12, w / 2 + 12, h / 2 + 12), framed(w, h, paint, frame))


PIECES: Dict[str, Piece] = {
    "springtime_ministry": fg((-344, -492, 344, 0), ministry),
    "springtime_academy": fg((-344, -492, 344, 0), academy),
    "springtime_gallery": fg((-344, -692, 344, 0), gallery),
    "springtime_city_gate": fg((-272, -396, 272, 0), city_gate),
    "springtime_checkpoint": fg((-80, -152, 188, 0), checkpoint),
    "springtime_house": fg((-184, -424, 184, 0), town_house),
    "springtime_tree": Piece((-128, -264, 128, 0), T(blossom_tree), frames=12, frame_ms=170),
    "springtime_flag": Piece((-56, -304, 56, -84), T(flag), frames=12, frame_ms=130),
    "springtime_lamp": fg((-52, -192, 52, 0), street_lamp),
    "springtime_statue": fg((-132, -376, 100, 0), statue),
    "springtime_fountain": Piece((-168, -184, 168, 0), T(fountain), frames=10, frame_ms=90),
    "springtime_hedge_low": fg((-96, -68, 96, 0), hedge(92, 64)),
    "springtime_hedge_high": fg((-64, -132, 64, 0), hedge(60, 128)),
    "springtime_topiary": fg((-76, -180, 92, 0), topiary_hound),
    "springtime_pavilion": fg((-148, -196, 148, 0), pavilion),
    "springtime_bed": fg((-120, -60, 120, 0), bed),
    "springtime_weed": fg((-34, -84, 34, 0), weed),
    "springtime_notice_s": fg((-64, -20, 64, 20), notice(60)),
    "springtime_notice_m": fg((-104, -20, 104, 20), notice(100)),
    "springtime_notice_l": fg((-138, -20, 138, 20), notice(134)),
    "springtime_notice_xl": fg((-176, -20, 176, 20), notice(172)),
    "springtime_bench": fg((-68, -38, 68, 0), bench),
    "springtime_rope": fg((-76, -60, 76, 0), rope),
    "springtime_pic_valley": hung(260, 150, pic_valley, GOLD),
    "springtime_pic_procession": picture(220, 120, pic_procession),
    "springtime_pic_leader_house": picture(92, 68, pic_leader("house")),
    "springtime_pic_leader_hound": picture(92, 68, pic_leader("hound")),
    "springtime_pic_leader_boat": picture(92, 68, pic_leader("boat")),
    "springtime_pic_faces": hung(150, 110, pic_faces),
    "springtime_pic_storm": hung(170, 120, pic_storm),
    "springtime_pic_sweat": hung(110, 140, pic_sweat),
    "springtime_pic_desk": hung(160, 110, pic_laugh),
    "springtime_empty_nail": fg((-56, -44, 56, 44), empty_nail),
    "springtime_studio_wall": wall((0, 0, 1600, INTERIOR_FLOOR), studio_wall),
    "springtime_gallery_wall": wall((0, 0, 1600, INTERIOR_FLOOR), gallery_wall),
    "springtime_cellar_wall": wall((0, 0, 1600, INTERIOR_FLOOR), cellar_wall),
    "springtime_works_wall": wall((0, 0, 700, INTERIOR_FLOOR), works_wall),
    "springtime_ministry_wall": wall((0, 0, 800, 640), ministry_wall),
    "springtime_cabinet": fg((-36, -100, 36, 0), cabinet),
    "springtime_dial": fg((-106, -106, 106, 106), season_dial),
    "springtime_leaf": fg((-42, -114, 42, 0), leaf_case),
    "springtime_belt": Piece((-232, -104, 232, 0), T(flower_belt), frames=8, frame_ms=110),
    "springtime_robot": Piece((-60, -160, 132, 0), T(painting_robot), frames=16, frame_ms=140),
    "springtime_robot_astray": Piece((-60, -160, 132, 0), T(lambda p, t: painting_robot(p, t, one_weed)), frames=16, frame_ms=140),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
