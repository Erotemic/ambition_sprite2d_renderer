"""Draw the engine of the Frontier's passenger train, its wheels and its rods.

It is a lawful sister of the Train Robber (`characters/train_robber.py`): the
same inked plates, spoked wheels, stack and pilot, in the green, brass and red
of the line. A player walks on it, so its tender, its water hatch, the roof of
its cab and its boiler are flat on top, at the heights of the platforms in
`generators/frontier/rail_line.py`. The stack goes under the low bridges.

Coordinates are those of `frontier_line_train`: the rail is at y 720. The game
draws the wheels behind this picture and the rods over it.
"""

from __future__ import annotations

import math
from contextlib import contextmanager

import numpy as np
from PIL import Image

from ...authoring.common_draw import blending_draw, draw_curve as curve
from ..characters._western_mechanics import (
    BLACK, BRASS, BRASS_D, GOLD, GOLD_L, INK, IRON, RED, RED_D, RED_L, STEEL, STEEL_L, box as plate, rivet,
)

RAIL = 720
#: The walk lines: the tender, its hatch, the cab roof, the boiler.
TENDER, HATCH, CAB, BOILER = 528, 492, 448, 528
#: The middles of the drivers, how far their crank pins are from the axle, and
#: the line of the crosshead.
DRIVERS, DRIVER, CRANK, SLIDE = (300, 392, 484), 35, 12, 660
AXLE = RAIL - DRIVER
STACK = 668

GREEN, GREEN_D, GREEN_L = "#2f5e50", "#1f4038", "#4f8a74"
CREAM = "#e8d3a2"
JACKET, JACKET_D, JACKET_L = "#46525f", "#2c343f", "#8797a4"
GLASS, GLASS_D = "#6b969b", "#2b3f49"
COAL, COAL_L = "#29252a", "#5f5a62"


class Ink:
    """The vector pen of the Western machines, on a district canvas."""

    def __init__(self, c):
        self.k, self.o = c.k, c.o
        self.image = Image.new("RGBA", (c.W, c.H), (0, 0, 0, 0))
        self.pen = blending_draw(self.image)

    def _p(self, points):
        return [((x - self.o[0]) * self.k, (y - self.o[1]) * self.k) for x, y in points]

    def line(self, points, fill, w=1.5):
        pts, width = self._p(points), max(1, round(w * self.k))
        self.pen.line(pts, fill=fill, width=width, joint="curve")
        r = width / 2
        for x, y in (pts[0], pts[-1]):
            self.pen.ellipse((x - r, y - r, x + r, y + r), fill=fill)

    def poly(self, points, fill, edge=INK, w=1.8):
        points = list(points)
        if fill:
            self.pen.polygon(self._p(points), fill=fill)
        if edge:
            self.line(points + points[:1], edge, w)

    def oval(self, at, rx, ry, fill, edge=INK, w=1.5, angle=0):
        turn = math.radians(angle)
        self.poly([(at[0] + rx * math.cos(a) * math.cos(turn) - ry * math.sin(a) * math.sin(turn),
                    at[1] + rx * math.cos(a) * math.sin(turn) + ry * math.sin(a) * math.cos(turn))
                   for a in np.linspace(0, math.tau, 48, endpoint=False)], fill, edge, w)

    def disk(self, at, r, fill, edge=INK, w=1.5):
        self.oval(at, r, r, fill, edge, w)


@contextmanager
def ink(c):
    """A pen for one layer. The layer goes on the canvas when the block ends."""
    pen = Ink(c)
    yield pen
    layer = np.asarray(pen.image, np.float32)
    c.paint(layer[:, :, 3] / 255, layer[:, :, :3])


def round_x(c, m, middle, half, strength=1.0):
    """Shade an upright round thing: lit from the left, dark at its right."""
    u = np.clip((c.x - middle) / half, -1, 1)
    c.tone(m * np.clip((u - .1) / .9, 0, 1), -.5 * strength)
    c.light(m * np.exp(-((u + .45) / .17) ** 2), (255, 246, 220), .42 * strength)


def round_y(c, m, top, bottom, strength=1.0):
    """Shade a long barrel: the sky in its shoulder, the ground in its belly."""
    v = np.clip((c.y - top) / (bottom - top), 0, 1)
    c.tone(m * np.clip((v - .3) / .5, 0, 1), -.52 * strength)
    c.light(m * np.exp(-((v - .16) / .07) ** 2), (214, 232, 244), .5 * strength)
    c.light(m * np.exp(-((v - .3) / .13) ** 2), (150, 176, 196), .2 * strength)
    c.light(m * np.exp(-((v - .93) / .06) ** 2), (214, 150, 104), .2 * strength)


def lining(p, x0, y0, x1, y1, colour=CREAM, cut=6, w=1.5):
    """A painted line round a panel, with its corners cut in."""
    p.poly([(x0 + cut, y0), (x1 - cut, y0), (x1 - cut, y0 + cut), (x1, y0 + cut), (x1, y1 - cut), (x1 - cut, y1 - cut), (x1 - cut, y1),
            (x0 + cut, y1), (x0 + cut, y1 - cut), (x0, y1 - cut), (x0, y0 + cut), (x0 + cut, y0 + cut)], None, colour, w)


def diamond(p, x, y, r):
    """The badge of the line."""
    for size, fill in ((r, BRASS), (r * .68, RED_D), (r * .34, GOLD)):
        p.poly([(x, y - size), (x + size * 1.05, y), (x, y + size), (x - size * 1.05, y)], fill, INK, 1.1)


def truck(p, x, wheels):
    """The side frame of a truck over its wheels, with its spring."""
    a, b = x - wheels, x + wheels
    p.poly([(a - 18, 674), (b + 18, 674), (b + 17, 688), (b + 10, 694), (b + 9, 710), (b - 9, 710), (b - 11, 694), (x + 12, 686), (x - 12, 686),
            (a + 11, 694), (a + 9, 710), (a - 9, 710), (a - 10, 694), (a - 17, 688)], IRON, INK, 1.8)
    p.line([(a - 14, 678), (b + 14, 678)], STEEL_L, 1.5)
    for n in range(4):
        p.line([(x - 13 + n * 2, 683 + n * 3.4), (x + 13 - n * 2, 683 + n * 3.4)], INK, 3.4)
        p.line([(x - 12 + n * 2, 682.6 + n * 3.4), (x + 12 - n * 2, 682.6 + n * 3.4)], STEEL_L, 1.5)
    for at in (a, b):
        plate(p, at - 7, 696, at + 7, 709, STEEL, INK, 1.4)
        rivet(p, at, 702.5, 2.4, BRASS)


def coupler(p, x, facing, reach=12):
    """The knuckle at the end of a sill. It meets the one on the next car
    half way across the gap between them: `reach` is half of that gap."""
    if reach > 12:
        plate(p, x - 2 if facing > 0 else x - reach + 10, 658, x + reach - 10 if facing > 0 else x + 2, 666, STEEL, INK, 1.6, 1)
        x += facing * (reach - 12)
    at = lambda *pts: [(x + facing * a, b) for a, b in pts]
    p.poly(at((-2, 657), (5, 657), (7, 655), (12, 655), (12, 669), (7, 669), (5, 667), (-2, 667)), STEEL, INK, 1.6)
    p.line(at((0, 659), (6, 659), (8, 657.6), (11, 657.6)), STEEL_L, 1.3)


def tender(c):
    with ink(c) as p:
        # The coal, in lumps that catch the light.
        rng = c.rand("line engine coal")
        for row, (y, rise) in enumerate(((TENDER + 2, 15), (TENDER + 4, 8))):
            for x in range(12 + row * 8, 166, 15):
                h, w = rise + rng.uniform(-3, 6), rng.uniform(9, 12)
                p.poly([(x - w, y), (x - w * .8, y - h * .6), (x - w * .1, y - h), (x + w * .7, y - h * .7), (x + w, y)], COAL, INK, 1.4)
                p.line([(x - w * .7, y - h * .58), (x - w * .1, y - h + 1.6), (x + w * .5, y - h * .72)], COAL_L, 1.3)
        # The tank.
        plate(p, 1, TENDER + 4, 229, 652, GREEN_D, INK, 2.4, 5)
        plate(p, 7, TENDER + 12, 223, 645, GREEN, INK, 1.4, 4)
    tank = c.mask(lambda q: q.rect(8, TENDER + 13, 222, 644))
    c.tone(tank * np.clip((c.y - 590) / 60, 0, 1), -.34)
    c.light(tank * np.exp(-((c.y - 549) / 6) ** 2), (190, 226, 208), .26)
    with ink(c) as p:
        lining(p, 18, 552, 212, 636)
        lining(p, 22, 556, 208, 632, BRASS_D, 6, 1.0)
        for x in (13, 217):
            for y in range(548, 644, 15):
                rivet(p, x, y, 1.6, STEEL)
        # The collar round the coal is what a rider walks on.
        p.poly([(-1, TENDER), (231, TENDER), (227, TENDER + 9), (3, TENDER + 9)], IRON, INK, 1.8)
        p.line([(1, TENDER + 1.6), (229, TENDER + 1.6)], STEEL_L, 2)
        # The water hatch: a step up to the roof of the cab.
        plate(p, 173, HATCH + 4, 227, TENDER + 1, GREEN_D, INK, 2, 3)
        plate(p, 178, HATCH + 12, 222, TENDER - 4, GREEN, CREAM, 1.2, 3)
        p.poly([(170, HATCH), (230, HATCH), (228, HATCH + 8), (172, HATCH + 8)], IRON, INK, 1.8)
        p.line([(172, HATCH + 1.6), (228, HATCH + 1.6)], STEEL_L, 2)
        diamond(p, 200, HATCH + 22, 7)
        # A ladder at the back, and the coupler.
        for y in range(556, 648, 14):
            p.line([(-4, y), (5, y)], INK, 3.6)
            p.line([(-4, y), (5, y)], STEEL_L, 1.6)
        p.line([(-4, 546), (-4, 652)], INK, 4)
        p.line([(-4, 546), (-4, 652)], STEEL, 1.9)
        coupler(p, 0, -1)
        # The red sill, and the iron under it. They are level with the
        # running board of the engine and with the sills of the cars.
        plate(p, 0, 653, 230, 673, BLACK, INK, 1.8, 2)
        plate(p, -1, 645, 231, 655, RED, INK, 1.8, 2)
        p.line([(3, 648), (227, 648)], RED_L, 1.7)
        for x in range(12, 226, 23):
            rivet(p, x, 664, 1.8, BRASS)
        for x in (62, 168):
            truck(p, x, 26)
        # The bridge plate to the cab, the drawbar under it, and a hose.
        plate(p, 224, 640, 254, 647, IRON, INK, 1.6, 2)
        plate(p, 222, 657, 262, 668, STEEL, INK, 1.8, 2)
        p.line([(226, 660), (258, 660)], STEEL_L, 1.6)
        rivet(p, 233, 662.5, 2.6, BRASS)
        sag = [(224, 671), (230, 678), (238, 681), (246, 678), (252, 671)]
        p.line(sag, INK, 4.4)
        p.line(sag, STEEL, 1.8)


def barrel(c):
    """The boiler, its firebox and its smokebox, with what is on its side."""
    with ink(c) as p:
        plate(p, 430, 628, 700, 650, BLACK, None)
        p.poly([(384, BOILER + 2), (690, BOILER + 2), (690, 636), (446, 640), (436, 654), (384, 654)], JACKET, INK, 2.4)
    body = c.mask(lambda q: q.poly([(385, BOILER + 3), (689, BOILER + 3), (689, 635), (445, 639), (435, 653), (385, 653)]))
    round_y(c, body, BOILER, 640)
    with ink(c) as p:
        for x in (398, 440, 506, 572, 638):
            plate(p, x - 4.5, BOILER + 2, x + 4.5, 638, BRASS_D, INK, 1.4, 1)
            p.poly([(x - 2.6, BOILER + 3), (x + 1.4, BOILER + 3), (x + 1.4, 636), (x - 2.6, 636)], BRASS, None)
            p.line([(x - 1.6, BOILER + 8), (x - 1.6, 600)], GOLD_L, 1.3)
        for x in range(406, 436, 10):
            for y in range(BOILER + 14, 648, 13):
                rivet(p, x, y, 1.4, JACKET_L)
        # The smokebox: a wider ring of black iron with a door in front.
        plate(p, 688, BOILER - 4, 722, 642, BLACK, INK, 2.4, 3)
    box = c.mask(lambda q: q.rect(690, BOILER - 2, 720, 640))
    round_y(c, box, BOILER - 4, 642, .8)
    with ink(c) as p:
        curve(p, [(721, 536), (731, 544), (735, 566), (735, 584), (735, 604), (731, 624), (721, 632), (719, 632), (719, 536), (721, 536)], IRON, INK, 2)
        p.line([(726, 548), (730, 566), (730, 596)], STEEL_L, 1.8)
        plate(p, 731, 576, 739, 592, BRASS, INK, 1.5, 2)
        for x in (693, 716):
            for y in range(BOILER + 6, 640, 14):
                rivet(p, x, y, 1.8, STEEL_L)
        # The round port of the machines of this make, with the line's badge.
        p.disk((539, 590), 27, BLACK, INK, 2.2)
        p.disk((539, 590), 23.5, BRASS_D, INK, 1.4)
        p.disk((539, 590), 19.5, JACKET_D, INK, 1.3)
        for a in range(0, 360, 45):
            rivet(p, 539 + 21.5 * math.cos(math.radians(a)), 590 + 21.5 * math.sin(math.radians(a)), 1.6, GOLD)
        p.line([(526, 579), (523, 588), (525, 599)], JACKET_L, 2)
        diamond(p, 539, 590, 11)
        # The air pump, with its pipes.
        p.line([(604, 562), (604, 546), (654, 546), (654, 632)], INK, 5)
        p.line([(604, 562), (604, 546), (654, 546), (654, 632)], BRASS, 2.6)
        p.line([(604, 545.2), (654, 545.2)], GOLD_L, .9)
        for y0, y1 in ((560, 588), (598, 630)):
            plate(p, 592, y0, 617, y1, IRON, INK, 1.8, 4)
            plate(p, 590, y0 - 2, 619, y0 + 4, BRASS, INK, 1.3, 1)
            plate(p, 590, y1 - 4, 619, y1 + 2, BRASS, INK, 1.3, 1)
            for x in range(597, 615, 5):
                p.line([(x, y0 + 7), (x, y1 - 7)], STEEL, 1.4)
        plate(p, 600, 588, 609, 598, STEEL, INK, 1.3, 1)
        # The handrail: it stops at the port.
        for a, b in ((404, 508), (570, 588), (622, 686)):
            p.line([(a, 572), (b, 572)], INK, 4.4)
            p.line([(a, 571.6), (b, 571.6)], GOLD, 2.2)
        for x in (408, 452, 496, 630, 682):
            p.disk((x, 572), 3.4, BRASS, INK, 1.2)
        # A feed pipe from the cab to the side of the boiler.
        p.line([(386, 624), (462, 624), (474, 612), (474, 600)], INK, 5.4)
        p.line([(386, 624), (462, 624), (474, 612), (474, 600)], BRASS_D, 3)
        p.line([(386, 623), (461, 623), (473, 611)], GOLD, 1)
        plate(p, 467, 590, 481, 602, BRASS, INK, 1.4, 2)
        # Its top is a walk of iron.
        p.poly([(382, BOILER), (722, BOILER), (722, BOILER + 6), (382, BOILER + 6)], IRON, INK, 1.8)
        p.line([(384, BOILER + 1.6), (720, BOILER + 1.6)], STEEL_L, 2)


def dome(c, x, half, top):
    """A brass dome on its saddle."""
    foot, neck = BOILER + 3, top + half * .8
    with ink(c) as p:
        curve(p, [(x - half, neck), (x - half, top - 1), (x + half, top - 1), (x + half, neck),
                  (x + half, foot - 12), (x + half, foot - 6), (x + half + 5, foot),
                  (x + half, foot), (x - half, foot), (x - half - 5, foot),
                  (x - half, foot - 6), (x - half, foot - 12), (x - half, neck)], BRASS, INK, 2)
    m = c.mask(lambda q: q.rect(x - half + 1, top + 5, x + half - 1, foot - 2))
    round_x(c, m, x, half)
    with ink(c) as p:
        plate(p, x - half - 2, neck + 1, x + half + 2, neck + 6, GREEN_D, INK, 1.3, 2)
        plate(p, x - half - 4, foot - 7, x + half + 4, foot, BRASS_D, INK, 1.5, 2)
        p.line([(x - half, foot - 5), (x + half, foot - 5)], GOLD, 1.2)


def fittings(c):
    dome(c, 473, 21, 484)
    dome(c, 541, 16, 495)
    with ink(c) as p:
        # The safety valves and the whistle, by the cab.
        for x, top in ((410, 508), (421, 504)):
            plate(p, x - 3.4, top, x + 3.4, BOILER + 2, BRASS, INK, 1.4, 1)
            plate(p, x - 5, top - 4, x + 5, top + 2, GOLD, INK, 1.3, 2)
        plate(p, 402, BOILER - 5, 430, BOILER + 2, BRASS_D, INK, 1.4, 1)
        # The bell in its yoke.
        p.line([(585, BOILER), (587, 500), (600, 491), (613, 500), (615, BOILER)], INK, 6)
        p.line([(585, BOILER), (587, 500), (600, 491), (613, 500), (615, BOILER)], RED, 3)
        curve(p, [(596, 499), (592, 504), (593, 513), (587, 520), (595, 522), (605, 522), (613, 520),
                  (607, 513), (608, 504), (604, 499), (602, 497), (598, 497), (596, 499)], BRASS, INK, 1.7)
        p.line([(597, 503), (596, 513), (593, 518)], GOLD_L, 1.8)
        p.disk((600, 523), 2.4, IRON, INK, 1)
        # The stack.
        x = STACK
        curve(p, [(x - 21, BOILER), (x - 17, 512), (x - 14, 506), (x - 14, 494), (x - 14, 484), (x - 22, 478), (x - 31, 462),
                  (x - 33, 458), (x - 30, 451), (x - 24, 447), (x - 10, 444), (x + 10, 444), (x + 24, 447),
                  (x + 30, 451), (x + 33, 458), (x + 31, 462), (x + 22, 478), (x + 14, 484), (x + 14, 494),
                  (x + 14, 506), (x + 17, 512), (x + 21, BOILER), (x + 8, BOILER + 3), (x - 8, BOILER + 3), (x - 21, BOILER)], BLACK, INK, 2.3)
    round_x(c, c.mask(lambda q: q.rect(STACK - 13, 482, STACK + 13, BOILER - 9)), STACK, 14, .9)
    round_x(c, c.mask(lambda q: q.poly([(STACK - 30, 460), (STACK + 30, 460), (STACK + 14, 482), (STACK - 14, 482)])), STACK, 31, .8)
    with ink(c) as p:
        x = STACK
        plate(p, x - 34, 453, x + 34, 463, BRASS, INK, 1.8, 3)
        p.line([(x - 30, 455.6), (x + 22, 455.6)], GOLD_L, 1.6)
        p.oval((x, 447.6), 22, 3.4, INK, INK, 1)
        plate(p, x - 17, 482, x + 17, 488, BRASS, INK, 1.4, 2)
        plate(p, x - 23, BOILER - 9, x + 23, BOILER + 2, BRASS_D, INK, 1.7, 2)
        p.line([(x - 20, BOILER - 6.6), (x + 20, BOILER - 6.6)], GOLD, 1.4)
        for a in (x - 17, x, x + 17):
            rivet(p, a, BOILER - 2.6, 1.5, GOLD)
        # The headlight: a lantern of brass on a bracket.
        p.poly([(700, BOILER - 2), (728, BOILER - 2), (722, 540), (706, 540)], IRON, INK, 1.7)
        plate(p, 706, 482, 718, 492, BRASS_D, INK, 1.4, 2)
        plate(p, 702, 479, 722, 484, BRASS, INK, 1.4, 2)
        plate(p, 695, 491, 729, BOILER - 1, RED_D, INK, 2.2, 3)
        plate(p, 699, 496, 725, BOILER - 6, RED, INK, 1.2, 3)
        diamond(p, 711, 510, 8)
        plate(p, 726, 493, 733, BOILER - 3, BRASS, INK, 1.7, 2)
        curve(p, [(732, 497), (740, 500), (741, 506), (741, 511), (741, 517), (739, 522), (732, 524), (731, 520), (731, 500), (732, 497)], "#ffefb8", INK, 1.6)
        p.line([(735, 503), (737, 509), (736, 516)], "#ffffff", 1.6)


def cab(c):
    with ink(c) as p:
        plate(p, 246, CAB + 12, 386, 656, GREEN_D, INK, 2.4, 3)
        plate(p, 252, 562, 380, 650, GREEN, INK, 1.4, 4)
    panel = c.mask(lambda q: q.rect(253, 563, 379, 649))
    c.tone(panel * np.clip((c.y - 600) / 50, 0, 1), -.3)
    c.light(panel * np.exp(-((c.y - 570) / 5) ** 2), (190, 226, 208), .24)
    with ink(c) as p:
        lining(p, 260, 572, 372, 642)
        for x0, x1 in ((256, 312), (320, 376)):
            plate(p, x0, 474, x1, 556, RED_D, INK, 1.9, 4)
            plate(p, x0 + 3, 477, x1 - 3, 553, RED, INK, 1, 4)
            plate(p, x0 + 7, 481, x1 - 7, 549, BRASS_D, INK, 1.2, 4)
            plate(p, x0 + 10, 484, x1 - 10, 546, GLASS_D, INK, 1.3, 3)
    # A steady warm light inside the cab.
    panes = c.mask(lambda q: [q.rect(x0 + 11, 485, x1 - 11, 545) for x0, x1 in ((256, 312), (320, 376))])
    c.light(panes * np.exp(-(((c.x - 372) / 62) ** 2 + ((c.y - 546) / 40) ** 2)), (255, 150, 64), .95)
    with ink(c) as p:
        for x0, x1 in ((256, 312), (320, 376)):
            p.poly([(x0 + 12, 486), (x0 + 28, 486), (x0 + 12, 516)], GLASS, None)
            p.line([(x0 + 34, 487), (x0 + 13, 526)], GLASS, 1.8)
            p.line([(x0 + 28, 484), (x0 + 28, 546)], BRASS, 2.4)
            p.line([(x0 + 10, 515), (x1 - 10, 515)], BRASS, 2.4)
            plate(p, x0 - 1, 553, x1 + 1, 560, BRASS, INK, 1.5, 2)
            p.line([(x0 + 2, 555), (x1 - 3, 555)], GOLD_L, 1.2)
        diamond(p, 316, 607, 21)
        for x in (268, 364):
            for y in (580, 634):
                rivet(p, x, y, 2, BRASS)
        # Grab rails, and steps down to the ground.
        for x in (249, 383):
            p.line([(x, 566), (x, 640)], INK, 4.6)
            p.line([(x - .4, 566), (x - .4, 640)], GOLD, 2.2)
        # A roof with a deep edge. Its top is walked on.
        curve(p, [(230, CAB + 16), (228, CAB + 12), (228, CAB + 8), (232, CAB + 5), (238, CAB + 1), (242, CAB), (248, CAB),
                  (290, CAB), (340, CAB), (382, CAB), (388, CAB), (392, CAB + 1), (398, CAB + 5),
                  (402, CAB + 8), (402, CAB + 12), (400, CAB + 16), (344, CAB + 13), (286, CAB + 13), (230, CAB + 16)], IRON, INK, 2.3)
        p.line([(242, CAB + 2), (388, CAB + 2)], STEEL_L, 2.2)
        p.line([(234, CAB + 9), (290, CAB + 8), (340, CAB + 8), (396, CAB + 9)], RED, 2.6)
        for x in range(254, 384, 15):
            p.line([(x, CAB + 14), (x, CAB + 21)], BRASS_D, 3)


def underworks(c):
    """The running board and what hangs under it, between the wheels."""
    with ink(c) as p:
        # The skirt goes over the top of each driver.
        skirt = [(250, 654)]
        for x in DRIVERS:
            a = math.asin((AXLE - 664) / 40)
            skirt += [(x - 40 * math.cos(t), AXLE - 40 * math.sin(t)) for t in np.linspace(a, math.pi - a, 14)]
        p.poly([(250, 650), (584, 650), (584, 664), *reversed(skirt[1:]), (250, 664)], BLACK, INK, 1.8)
        for x in (252, 346, 438, 532, 556):
            rivet(p, x, 658, 2, BRASS)
        # Hangers and brake shoes between the drivers.
        for x in (346, 438):
            p.poly([(x - 6, 662), (x + 6, 662), (x + 4, 694), (x - 4, 694)], IRON, INK, 1.5)
            plate(p, x - 9, 676, x + 9, 684, STEEL, INK, 1.4, 2)
            rivet(p, x, 680, 1.8, BRASS)
        # The steps of the cab.
        for x in (243, 261):
            p.line([(x, 662), (x, 701)], INK, 4.6)
            p.line([(x, 662), (x, 701)], STEEL, 2)
        for y in (680, 698):
            plate(p, 239, y, 265, y + 5, STEEL, INK, 1.5, 1)
        # The bars of the crosshead.
        for y in (SLIDE - 10, SLIDE + 7):
            plate(p, 520, y, 578, y + 4, STEEL, INK, 1.4, 1)
            p.line([(523, y + 1.3), (575, y + 1.3)], STEEL_L, 1)
        plate(p, 516, SLIDE - 13, 523, SLIDE + 14, IRON, INK, 1.5, 1)
        truck(p, 624, 26)
        # The cylinder under its valve chest.
        plate(p, 586, 634, 662, 652, IRON, INK, 1.9, 3)
        plate(p, 576, 646, 672, 684, GREEN, INK, 2.2, 5)
    cylinder = c.mask(lambda q: q.rect(578, 648, 670, 682))
    round_y(c, cylinder, 646, 684, .75)
    with ink(c) as p:
        for x in (572, 668):
            plate(p, x - 1, 643, x + 10, 687, IRON, INK, 1.9, 3)
            for y in (650, 665, 680):
                rivet(p, x + 4.5, y, 1.8, GOLD)
        for x in (594, 652):
            plate(p, x - 3, 646, x + 3, 684, BRASS, INK, 1.3, 1)
        lining(p, 603, 653, 643, 677, CREAM, 4, 1.3)
        diamond(p, 623, 665, 7)
        # The running board, in red.
        plate(p, 246, 645, 724, 655, RED, INK, 2, 2)
        p.line([(250, 648), (720, 648)], RED_L, 1.8)


def pilot(c):
    with ink(c) as p:
        # The stays from the smokebox to the beam, and the lamp irons.
        p.line([(722, 560), (746, 642)], INK, 5)
        p.line([(722, 560), (746, 642)], GOLD, 2.3)
        # It is a wedge seen from its side: upright at the back, with its
        # bars swept forward to the nose at the rail.
        p.poly([(692, 660), (722, 660), (731, 684), (756, 710), (692, 710)], IRON, INK, 2.2)
        p.poly([(696, 664), (719, 664), (727, 685), (749, 708), (696, 708)], INK, None)
        for n in range(6):
            bar = [(698 + n * 4, 662), (698 + n * 5.8, 685), (698 + n * 10, 709)]
            p.line(bar, INK, 4.6)
            p.line(bar, STEEL_L, 2.6)
        p.poly([(690, 707), (752, 707), (759, 712), (754, 717), (690, 717)], RED, INK, 1.9)
        p.line([(693, 709.6), (751, 709.6)], RED_L, 1.5)
        plate(p, 690, 642, 750, 661, RED, INK, 2.2, 2)
        p.line([(693, 645.4), (747, 645.4)], RED_L, 1.9)
        for x in (697, 712, 727, 742):
            rivet(p, x, 653, 2.3, GOLD)
        plate(p, 748, 646, 758, 657, STEEL, INK, 1.7, 2)


def draw_engine(c):
    """The engine and its tender, with its front to the east."""
    tender(c)
    barrel(c)
    fittings(c)
    underworks(c)
    cab(c)
    pilot(c)


def _spokes(p, r, count, inner, colour, light, wide):
    for n in range(count):
        a = math.tau * n / count
        cos, sin = math.cos(a), math.sin(a)
        at = lambda along, off: (cos * along - sin * off, sin * along + cos * off)
        p.poly([at(inner, -wide), at(r, -wide * .7), at(r, wide * .7), at(inner, wide)], colour, INK, 1)
        p.line([at(inner + 3, -wide * .4), at(r - 1, -wide * .3)], light, .9)


def driver(c, _k):
    """A driving wheel, with its crank pin on the right and the weight that
    balances it on the left."""
    with ink(c) as p:
        p.disk((0, 0), DRIVER - 1, STEEL, INK, 2)
        p.disk((0, 0), DRIVER - 4, RED_D, INK, 1.3)
        p.disk((0, 0), DRIVER - 7.4, "#171419", INK, 1.2)
        _spokes(p, DRIVER - 7, 10, 7, RED, RED_L, 2.7)
        turns = [math.radians(a) for a in range(126, 235, 9)]
        p.poly([(math.cos(a) * (DRIVER - 5), math.sin(a) * (DRIVER - 5)) for a in turns]
               + [(math.cos(a) * 16, math.sin(a) * 16) for a in reversed(turns)], RED_D, INK, 1.2)
        p.oval((CRANK / 2, 0), CRANK / 2 + 8.4, 8.6, RED_D, INK, 1.4)
        p.disk((0, 0), 6.6, BRASS_D, INK, 1.4)
        p.disk((0, 0), 3.8, STEEL_L, INK, 1)
        p.disk((CRANK, 0), 4.6, BRASS, INK, 1.3)


def truck_wheel(c, _k):
    """A small wheel of a truck: its spokes show that it turns."""
    with ink(c) as p:
        p.disk((0, 0), 17.4, STEEL, INK, 1.8)
        p.disk((0, 0), 14.4, IRON, INK, 1.2)
        p.disk((0, 0), 11.8, "#171419", INK, 1)
        _spokes(p, 12, 6, 4, STEEL, STEEL_L, 2.1)
        p.disk((0, 0), 4.6, BRASS_D, INK, 1.2)
        p.disk((0, 0), 2.4, STEEL_L, INK, .8)


def rod(length, pins):
    """A steel rod `length` long, with an eye for the pin at each of `pins`."""

    def draw(c, _k):
        end = length / 2
        with ink(c) as p:
            plate(p, -end, -4.2, end, 4.2, STEEL_L, INK, 1.7, 2)
            p.line([(-end + 5, -1.8), (end - 5, -1.8)], "#efe9df", 1.5)
            p.line([(-end + 12, 1.6), (end - 12, 1.6)], STEEL, 1.4)
            for x in pins:
                p.disk((x, 0), 7, STEEL_L, INK, 1.6)
                p.disk((x, 0), 4, BRASS, INK, 1.2)
                p.disk((x - .8, -.8), 1.4, GOLD_L, None)

    return draw
