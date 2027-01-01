"""The art of the dimensions on the map page.

Each dimension has two pictures, `<name>_emblem.png` and `<name>_land.png`:

- The emblem is the picture on the card of the dimension, on the page that
  lists the dimensions: a small scene that fills its frame, like a travel stamp.
- The land is behind the rooms on the map of the dimension: a wide and quiet
  landscape, with the sky at the top and the earth at the bottom. It moves with
  the map, and rooms, lines and names lie on it, so it is dark and flat.

The maps of the dimensions have no icons: an emblem is only for a whole
dimension. To add a dimension, write a function with `@emblem`, give it a row
in `LANDS`, and name it in `map_art` of its row in the game's `worlds.ron`.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Callable, Dict, List

from PIL import Image

from ...authoring.toon_pen import Toon, arch, blend, box, oval, poly, spiral

TARGET_NAME = "map_dimensions"
INSTALL_SUBDIR = "map"
PUBLICATION_TIERS = ["full"]

INK, COOL, WARM = (30, 20, 46), (74, 58, 132), (255, 250, 232)
PAPER, MARBLE, GOLD, BRASS = (250, 244, 230), (226, 222, 234), (244, 192, 72), (206, 146, 74)
WOOD, LAMP, STEEL, STONE = (150, 100, 66), (255, 214, 130), (150, 166, 190), (150, 146, 168)
LEAF, PINE, GRASS = (98, 170, 84), (46, 104, 84), (122, 190, 92)
RED, BLUE, VIOLET, PINK, CYAN = (214, 62, 62), (58, 92, 206), (146, 112, 200), (240, 130, 170), (82, 196, 222)

W, H, FLOOR = 200, 146, 122
EMBLEMS: Dict[str, Callable[["Pen"], None]] = {}


def emblem(draw):
    EMBLEMS[draw.__name__] = draw
    return draw


class Pen(Toon):
    def form(self, d, colour, marks=None, ink=3.4, shade=4.0, lit=1.8):
        self.shape(d, colour, ink, shade, lit, marks)

    def rod(self, d, colour, width=4.0, rim=3.0):
        self.line(d, width + rim * 2)
        self.line(d, width, colour)

    def sky(self, top, low, steps=7):
        for k in range(steps):
            y = H * k / steps
            self.fill(box(-4, y - 1, W + 4, H + 4), blend(top, low, k / (steps - 1)))

    def sun(self, x, y, r, colour, halo=2):
        for k in range(halo, 0, -1):
            self.fill(oval(x, y, r + k * 9), colour, .14)
        self.fill(oval(x, y, r), colour)

    def stars(self, seed, count=22, low=90, colour=WARM):
        rng = random.Random(seed)
        for _ in range(count):
            self.fill(oval(rng.uniform(4, 196), rng.uniform(4, low), rng.choice((.9, 1.2, 1.8))), colour, .85)

    def hills(self, y, rise, colour, seed, count=5):
        """A ridge of round hills over the whole width."""
        rng = random.Random(seed)
        step = W / count
        d = f"M -6,{H + 6} L -6,{y}"
        for k in range(count):
            x = k * step
            d += f" Q {x + step / 2},{y - rise * rng.uniform(.7, 1.5)} {x + step + 3},{y + rng.uniform(-2, 3)}"
        self.fill(d + f" L {W + 6},{H + 6} Z", colour)

    def peaks(self, tops, y, colour, snow=None):
        for x, top, half in tops:
            self.fill(poly([(x - half, y), (x, top), (x + half, y)]), colour)
            if snow:
                s = half * .3
                deep = top + (y - top) * .3
                self.fill(poly([(x - s, deep), (x, top), (x + s, deep), (x + s * .4, deep - 4), (x, deep + 4), (x - s * .4, deep - 4)]), snow)

    def floor(self, colour, y=FLOOR, lip=None):
        self.fill(box(-4, y, W + 4, H + 4), colour)
        self.fill(box(-4, y, W + 4, y + 3.5), lip or blend(colour, WARM, .4))

    def cloud(self, x, y, s, colour=PAPER, a=.9):
        for dx, dy, r in ((-13, 2, 7), (-3, -3, 10), (9, 0, 8), (18, 3, 5)):
            self.fill(oval(x + dx * s, y + dy * s, r * s), colour, a)

    def pine(self, x, y, h, colour=PINE):
        self.form(box(x - 2.5, y - 10, x + 2.5, y), WOOD, ink=2.6)
        for k in (0, 1, 2):
            base, half = y - 7 - k * h * .25, h * (.30 - k * .065)
            self.form(poly([(x - half, base), (x, base - h * .46), (x + half, base)]), colour, ink=2.8, shade=3)

    def tower(self, x, w, top, y, wall, roof=None, peak=22, lit=LAMP):
        self.form(box(x - w / 2, top, x + w / 2, y), wall)
        if roof:
            self.form(poly([(x - w / 2 - 4, top + 2), (x, top - peak), (x + w / 2 + 4, top + 2)]), roof)
        else:
            for k in range(3):
                at = x - w / 2 - 2 + k * (w + 4) / 2.6
                self.form(box(at, top - 7, at + w * .3, top + 2), wall, ink=2.8, shade=1.5)
        self.form(arch(x - 3, x + 3, top + 14, top + 22, 4), lit, ink=2.2, shade=0, lit=0)

    def gear(self, x, y, r, teeth, colour, turn=0.0, hole=.34):
        points = []
        for k in range(teeth * 4):
            a = turn + math.tau * (k - .5) / (teeth * 4)
            reach = r if k % 4 < 2 else r * .78
            points.append((x + math.cos(a) * reach, y + math.sin(a) * reach))
        self.form(poly(points), colour)
        self.form(oval(x, y, r * hole), blend(colour, INK, .6), ink=2.8, shade=0, lit=0)


# ---------------------------------------------------------------- the emblems


@emblem
def fantasy(p):
    p.sky((92, 150, 214), (250, 226, 184))
    p.sun(158, 38, 12, (255, 244, 200))
    p.peaks([(38, 42, 52), (88, 58, 46), (176, 62, 48)], 124, (122, 140, 184), PAPER)
    p.hills(104, 12, (110, 160, 120), 3)
    p.tower(92, 24, 66, FLOOR, MARBLE)
    p.tower(128, 20, 56, FLOOR, MARBLE, RED)
    p.form(box(100, 84, 122, FLOOR), MARBLE)
    p.form(arch(105, 117, 104, FLOOR, 7), WOOD, ink=2.8)
    p.rod("M 128,34 V 20", WOOD, 2, 1.6)
    p.form(poly([(129, 18), (146, 23), (129, 29)]), GOLD, ink=2.4, shade=0, lit=0)
    p.floor(GRASS)
    p.pine(24, 126, 50)
    p.pine(50, 130, 38)
    p.pine(174, 128, 46)


@emblem
def dinosaur(p):
    p.sky((244, 146, 92), (255, 226, 160))
    p.peaks([(150, 50, 56)], 120, (134, 82, 92))
    p.fill(poly([(136, 64), (164, 64), (160, 56), (140, 56)]), (255, 120, 60))
    p.cloud(150, 34, 1.3, (120, 84, 100), .8)
    p.cloud(162, 18, .9, (120, 84, 100), .6)
    p.hills(112, 9, (126, 140, 84), 8, 4)
    body = (108, 168, 96)
    p.form("M 26,112 C 44,112 48,94 62,86 C 74,78 86,78 92,66 C 98,50 94,34 108,28 C 122,23 134,31 134,37 C 134,43 122,43 114,43 C 110,58 116,82 106,98 L 106,122 L 94,122 L 92,106 L 72,106 L 70,122 L 58,122 L 57,102 C 48,112 36,117 26,112 Z", body,
           lambda: [p.fill(oval(x, y, r), (74, 128, 84)) for x, y, r in ((66, 92, 5), (80, 86, 4), (96, 72, 4), (100, 54, 3))])
    p.fill(oval(114, 34, 2.6), INK)
    p.floor((118, 148, 76))
    for x, s in ((18, 1), (170, 1.25), (188, .9)):
        for a in (-62, -34, 0, 34, 62):
            r = math.radians(a)
            p.rod(f"M {x},126 Q {x + math.sin(r) * 16 * s},{126 - 26 * s} {x + math.sin(r) * 30 * s},{126 - math.cos(r) * 24 * s}", PINE, 3, 1.8)


@emblem
def noodle(p):
    p.sky((214, 92, 72), (252, 206, 128))
    for x in (68, 100, 132):
        p.line(f"M {x},44 q -9,-9 0,-17 q 9,-9 0,-18", 5, PAPER, .6)
    for k in range(7):
        x = 50 + k * 15
        p.rod(f"M {x},82 C {x - 6},52 {x + 20},46 {x + 16},82", (255, 224, 138), 5, 2.4)
    p.form(oval(74, 66, 12, 9), PAPER, lambda: p.fill(oval(74, 66, 5.5, 4.2), (250, 176, 60)))
    p.form(box(112, 50, 138, 80, 3), (38, 78, 62), ink=3)
    p.rod("M 142,74 L 184,20", RED, 4, 2)
    p.rod("M 150,78 L 194,30", RED, 4, 2)
    p.form("M 34,78 H 166 C 166,112 138,128 122,130 H 78 C 62,128 34,112 34,78 Z", (64, 110, 178),
           lambda: p.line("M 40,92 q 8,-9 16,0 t 16,0 t 16,0 t 16,0 t 16,0 t 16,0 t 16,0", 3.4, PAPER))
    p.floor((152, 78, 58), 130)


@emblem
def math_(p):
    p.sky((34, 52, 104), (78, 128, 184))
    for k in range(1, 10):
        p.line(f"M {k * 20},0 V {H}", .9, WARM, .22)
        p.line(f"M 0,{k * 20 - 8} H {W}", .9, WARM, .22)
    p.rod("M 22,124 H 184", PAPER, 2.4, 1.6)
    p.rod("M 34,136 V 14", PAPER, 2.4, 1.6)
    wave = " ".join(f"{'M' if k == 0 else 'L'} {34 + k * 2.4},{78 - math.sin(k * .21) * 34 * (.5 + k / 120)}" for k in range(61))
    p.rod(wave, GOLD, 5, 2.4)
    p.form(poly([(118, 124), (176, 124), (176, 84)]), CYAN, ink=3)
    p.rod("M 62,44 C 68,34 74,36 82,36 H 112 M 80,37 C 80,52 78,62 72,70 M 98,37 C 97,54 98,68 108,66", PINK, 5.5, 2.6)


@emblem
def science(p):
    p.sky((14, 18, 46), (52, 62, 122))
    p.stars(4, 34, 136)
    p.form(oval(64, 92, 38), (88, 150, 206), lambda: [
        p.fill("M 20,82 C 44,70 70,96 104,80 L 104,92 C 76,106 46,84 20,96 Z", (196, 226, 238)),
        p.fill("M 20,112 C 44,104 70,120 104,108 V 118 C 70,130 44,114 20,122 Z", (62, 110, 176))])
    p.rod("M 12,112 C 30,118 104,88 118,68", GOLD, 4, 2)
    p.out.append('<g transform="rotate(-18 138 50)">')
    for x in (98, 156):
        p.form(box(x, 38, x + 24, 62), (64, 92, 180), lambda x=x: [p.line(f"M {x + k * 8},36 V 64", 1.6, CYAN) for k in (1, 2)], ink=3)
    p.rod("M 122,50 H 156", STEEL, 3, 2)
    p.form(box(127, 30, 151, 70, 8), MARBLE)
    p.form(oval(139, 46, 5.5), CYAN, ink=2.6, shade=0, lit=0)
    p.out.append("</g>")


@emblem
def pirates_and_ninjas(p):
    p.sky((46, 54, 110), (236, 140, 120))
    p.sun(150, 44, 22, (255, 232, 190), 1)
    # The roofs of the village stand before the moon, and the ship comes in.
    for y, half in ((66, 26), (88, 34)):
        p.form(box(160 - half * .62, y, 160 + half * .62, y + 22), (84, 62, 84), ink=3)
        p.form(f"M {160 - half - 6},{y + 4} Q {160 - half * .5},{y} {160 - half * .4},{y - 14} H {160 + half * .4} Q {160 + half * .5},{y} {160 + half + 6},{y + 4} Z", (50, 44, 82), ink=3)
    p.rod("M 68,112 V 18", WOOD, 4, 2)
    for y, half, deep in ((28, 24, 24), (56, 36, 34)):
        p.form(f"M {68 - half},{y} H {68 + half} Q {68 + half + 9},{y + deep * .6} {68 + half - 2},{y + deep} H {68 - half - 2} Q {68 - half + 6},{y + deep * .5} {68 - half},{y} Z", PAPER,
               (lambda: p.fill(box(20, 68, 124, 77), RED)) if y > 30 else None)
    p.form("M 18,98 H 118 L 128,88 L 116,124 H 34 Q 22,114 18,98 Z", (150, 92, 58), lambda: p.line("M 20,108 H 126", 3, GOLD))
    for k, tone in ((0, (64, 120, 170)), (1, (44, 92, 146))):
        y = 116 + k * 12
        p.fill(f"M -20,{H + 6} V {y} " + " ".join(f"q 10,-10 20,0 t 20,0" for _ in range(6)) + f" V {H + 6} Z", tone)


@emblem
def evil(p):
    p.sky((30, 12, 36), (150, 34, 54))
    p.sun(58, 46, 24, (246, 110, 84), 2)
    p.peaks([(20, 84, 46), (190, 74, 56)], 132, (58, 22, 52))
    wall = (84, 66, 104)
    p.tower(96, 20, 62, 124, wall, INK, 32, (255, 170, 70))
    p.tower(160, 20, 70, 124, wall, INK, 30, (255, 170, 70))
    p.tower(128, 28, 44, 124, wall, INK, 36, (255, 170, 70))
    p.form(box(88, 92, 168, 124), wall)
    p.form(arch(119, 137, 106, 124, 10), (255, 146, 60), ink=3, shade=0, lit=0)
    for x, y, s in ((36, 30, 1), (60, 62, .8), (82, 24, .7)):
        p.line(f"M {x - 9 * s},{y - 3 * s} Q {x - 4 * s},{y - 7 * s} {x},{y} Q {x + 4 * s},{y - 7 * s} {x + 9 * s},{y - 3 * s}", 3)
    p.floor((52, 26, 54), 122, (120, 56, 84))
    p.rod("M 28,130 C 32,108 20,96 26,76 M 28,104 L 44,88 M 25,92 L 12,80", (62, 40, 58), 5, 1.5)


@emblem
def magical(p):
    p.sky((96, 66, 176), (248, 172, 208))
    p.stars(9, 18, 70)
    for x, y, s, tone in ((46, 92, 1, LEAF), (156, 72, .82, LEAF)):
        p.form(f"M {x - 32 * s},{y} H {x + 32 * s} Q {x + 20 * s},{y + 24 * s} {x + 4 * s},{y + 34 * s} Q {x - 20 * s},{y + 26 * s} {x - 32 * s},{y} Z", (152, 112, 140))
        p.form(box(x - 34 * s, y - 5, x + 34 * s, y + 5, 5), tone)
    for x, y, tone in ((34, 87, (96, 210, 226)), (48, 87, PINK), (60, 87, (170, 140, 240))):
        p.form(poly([(x - 6, y), (x - 6, y - 16), (x, y - 28), (x + 6, y - 16), (x + 6, y)]), tone, ink=2.8, shade=3)
    p.tower(156, 16, 42, 68, PAPER, VIOLET, 20)
    points = [(102 + math.sin(math.tau * k / 10) * (24 if k % 2 == 0 else 11), 44 - math.cos(math.tau * k / 10) * (24 if k % 2 == 0 else 11)) for k in range(10)]
    p.sun(102, 44, 22, GOLD, 2)
    p.form(poly(points), (255, 218, 92))
    p.cloud(104, 134, 2.6, (255, 226, 240), .95)
    p.cloud(20, 142, 2, (255, 226, 240), .95)
    p.cloud(184, 140, 2, (255, 226, 240), .95)


@emblem
def art(p):
    p.fill(box(-4, -4, W + 4, H + 4), PAPER)
    for y, tone in ((20, (72, 104, 220)), (46, CYAN), (74, (252, 206, 84)), (102, (244, 132, 96)), (130, (206, 54, 88))):
        p.line(f"M -10,{y + 5} C 50,{y - 12} 120,{y + 16} 210,{y - 6}", 29, tone)
        p.line(f"M -10,{y - 4} C 50,{y - 20} 120,{y + 8} 210,{y - 14}", 3, blend(tone, WARM, .45))
    p.form("M 98,34 C 48,34 28,62 38,88 C 48,116 86,116 90,100 C 92,88 104,84 118,94 C 144,110 172,92 168,68 C 164,44 132,34 98,34 Z", (232, 190, 132))
    for x, y, c in ((62, 66, RED), (86, 52, GOLD), (116, 52, LEAF), (142, 66, BLUE), (57, 90, VIOLET)):
        p.form(oval(x, y, 9), c, ink=2.6, shade=2, lit=1.5)
    p.rod("M 112,112 L 168,26", WOOD, 5, 2.4)
    p.form("M 116,118 L 104,128 C 98,132 92,130 96,122 L 108,110 Z", PINK, ink=3)


@emblem
def boss(p):
    """The stage of the final tour, before the show: one microphone."""
    p.sky((26, 18, 48), (96, 40, 96))
    for x, x1, tone in ((30, 74, PINK), (170, 126, CYAN), (100, 100, LAMP)):
        p.beam(x, -4, 5, x1, 120, 40, tone, .28)
    p.rod("M -6,12 H 206", STEEL, 4, 2)
    for x, tone in ((30, PINK), (65, GOLD), (100, LAMP), (135, GOLD), (170, CYAN)):
        p.form(box(x - 7, 10, x + 7, 24, 3), (62, 60, 84), ink=3)
        p.fill(oval(x, 24, 5, 3), tone)
    p.floor((120, 70, 78), 116)
    for x in (28, 172):
        for y in (40, 78):
            p.form(box(x - 21, y, x + 21, y + 38, 3), (58, 54, 78), ink=3)
            p.form(oval(x, y + 23, 11), (96, 92, 120), ink=2.8, shade=2)
            p.fill(oval(x, y + 23, 4.5), INK)
            p.fill(oval(x, y + 7, 3.4), (150, 146, 176))
    p.rod("M 100,124 V 62", STEEL, 3.4, 2.2)
    p.form("M 78,128 Q 100,114 122,128 Z", STEEL, ink=3)
    p.form(poly([(92, 62), (108, 62), (105, 76), (95, 76)]), (66, 62, 88), ink=3, shade=2)
    p.form(oval(100, 50, 15), MARBLE, lambda: [p.line(d, 1.8, (150, 146, 176)) for d in ("M 84,44 H 116 M 84,52 H 116", "M 93,34 V 66 M 101,34 V 66 M 109,34 V 66")])
    p.form(box(84, 57, 116, 64, 3), GOLD, ink=3, shade=2)


@emblem
def frontier(p):
    p.sky((240, 128, 92), (255, 220, 150))
    p.sun(48, 54, 20, (255, 244, 196))
    p.fill(f"M -4,{H} V 84 H 22 L 28,64 H 62 L 70,90 H 124 L 130,56 H 180 L 188,86 H 204 V {H} Z", (196, 92, 84))
    p.fill("M 28,64 H 62 L 64,70 H 26 Z M 130,56 H 180 L 182,63 H 129 Z", (226, 128, 100))
    p.floor((226, 158, 96), 116)
    p.form(poly([(88, 104), (72, 124), (88, 122)]), RED, ink=3)
    p.form(poly([(116, 104), (132, 124), (116, 122)]), RED, ink=3)
    p.form("M 86,122 V 58 Q 88,34 102,20 Q 116,34 118,58 V 122 Z", MARBLE, lambda: p.fill(box(80, 92, 124, 102), RED))
    p.form(oval(102, 60, 8), CYAN, ink=3, shade=1.5)
    for x, y, s in ((38, 128, 1), (168, 132, 1.15)):
        p.rod(f"M {x},{y} V {y - 44 * s} M {x},{y - 16 * s} H {x - 12 * s} V {y - 30 * s} M {x},{y - 20 * s} H {x + 12 * s} V {y - 36 * s}", PINE, 7, 2.4)


@emblem
def business(p):
    p.sky((86, 140, 190), (236, 232, 214))
    for x, w, top in ((6, 28, 62), (44, 22, 44), (150, 26, 52), (182, 30, 70)):
        p.fill(box(x, top, x + w, H), (150, 172, 200))
    for x, w, top, wall in ((24, 34, 52, (92, 110, 150)), (62, 44, 20, (64, 84, 134)), (110, 36, 42, (112, 128, 160)), (150, 32, 66, (82, 98, 142))):
        p.form(box(x, top, x + w, 126), wall, lambda x=x, w=w, top=top: [
            p.fill(box(x + 5 + a * 9, top + 8 + b * 11, x + 10 + a * 9, top + 14 + b * 11), LAMP if (a * 3 + b * 5 + x) % 4 else (150, 190, 220))
            for a in range(int((w - 4) // 9)) for b in range(int((118 - top) // 11))])
    p.rod("M 84,18 V 4", STEEL, 2.4, 1.6)
    p.floor((110, 112, 130), 126)
    p.form(poly([(96, 92), (108, 92), (105, 101), (111, 130), (102, 140), (93, 130), (99, 101)]), RED, ink=3)


@emblem
def central_hub(p):
    p.sky((22, 34, 58), (70, 112, 140))
    p.stars(2, 14, 50)
    for x, h in ((12, 50), (40, 66), (160, 66), (188, 50)):
        p.form(box(x - 8, 120 - h, x + 8, 124), MARBLE, ink=3)
        p.form(box(x - 12, 114 - h, x + 12, 122 - h, 2), MARBLE, ink=3)
    outer, inner = [(100, 12), (160, 122), (40, 122)], [(100, 42), (136, 108), (64, 108)]
    p.form(poly(outer), BRASS)
    p.form(poly(inner), (120, 236, 246), lambda: [
        p.line(spiral(100, 86, 26, 2.2), 4, PAPER, .8)], ink=3, shade=0, lit=0)
    for a, b in ((0, 1), (1, 2), (2, 0)):
        for t in (.22, .5, .78):
            x = (outer[a][0] * (1 - t) + outer[b][0] * t) * .84 + 16
            y = (outer[a][1] * (1 - t) + outer[b][1] * t) * .84 + 86 * .16
            p.fill(oval(x, y, 3.2), (170, 250, 255))
    p.floor((96, 110, 132))


@emblem
def unfinished(p):
    p.sky((196, 206, 222), (244, 238, 226))
    for k in range(1, 10):
        p.line(f"M {k * 20},0 V {H} M 0,{k * 20} H {W}", .8, BLUE, .25)
    p.form(box(34, 58, 112, 124), (226, 168, 110), lambda: [p.line(f"M 30,{y} H 116", 2, (176, 116, 82)) for y in (70, 82, 94, 106, 118)])
    p.fill(poly([(84, 54), (118, 54), (118, 90), (104, 82), (98, 68)]), (232, 226, 222))
    p.out.append('<g stroke-dasharray="6 5">')
    p.line("M 84,56 H 112 V 88 M 34,56 L 73,26 L 112,56", 2.6, BLUE)
    p.out.append("</g>")
    p.rod("M 148,124 V 24 M 168,124 V 24", GOLD, 3, 2)
    p.line(" ".join(f"M 148,{y} L 168,{y - 16} M 148,{y - 16} L 168,{y}" for y in (122, 104, 86, 68, 50)), 2.4, (190, 130, 40))
    p.rod("M 190,26 H 70 M 158,10 L 190,26 M 158,10 L 90,26 M 158,10 V 26", GOLD, 3, 2)
    p.rod("M 92,28 V 42", STEEL, 2, 1.5)
    p.floor((170, 140, 116), 122)
    for x in (18, 130):
        p.form(poly([(x - 9, 132), (x, 104), (x + 9, 132)]), (244, 124, 60), lambda x=x: p.fill(box(x - 9, 115, x + 9, 121), PAPER), ink=3)


@emblem
def automaton(p):
    p.sky((38, 44, 50), (120, 92, 62))
    lit, cell = {(0, 1), (1, 2), (2, 0), (2, 1), (2, 2), (5, 0), (5, 1), (5, 2), (7, 4), (8, 4), (7, 5), (8, 5), (0, 5), (1, 6), (3, 5)}, 20
    for a in range(10):
        for b in range(8):
            p.fill(box(a * cell + 1.5, b * cell + 1.5, a * cell + 18.5, b * cell + 18.5, 2), (110, 226, 190) if (a, b) in lit else (60, 62, 62), .85 if (a, b) in lit else .6)
    p.gear(126, 84, 46, 12, BRASS)
    p.gear(60, 104, 30, 9, GOLD, .2)
    p.gear(66, 48, 20, 8, STEEL, .1)


@emblem
def history(p):
    """An hourglass before the dunes and the monuments of many ages."""
    p.sky((70, 50, 110), (246, 190, 130))
    p.sun(160, 40, 14, (255, 240, 200))
    p.form(poly([(2, 124), (44, 66), (86, 124)]), (222, 176, 116), ink=3, shade=12)
    for x in (134, 152, 170, 188):
        p.form(box(x - 5, 82, x + 5, 124), MARBLE, ink=3)
    p.form(box(124, 72, 198, 84, 1), MARBLE, ink=3)
    p.floor((206, 150, 100), 120)
    p.form("M 78,36 H 126 C 126,64 110,70 106,80 C 110,90 126,96 126,124 H 78 C 78,96 94,90 98,80 C 94,70 78,64 78,36 Z", (196, 232, 240), lambda: [
        p.fill("M 76,52 H 128 C 122,66 108,70 103,82 H 101 C 96,70 82,66 76,52 Z", GOLD),
        p.fill("M 76,126 C 84,104 96,104 102,98 C 108,104 120,104 128,126 Z", GOLD), p.line("M 102,78 V 102", 2.6, GOLD)])
    for y in (26, 122):
        p.form(box(68, y, 136, y + 12, 3), WOOD)


@emblem
def development(p):
    p.fill(box(-4, -4, W + 4, H + 4), (38, 84, 146))
    for k in range(1, 14):
        p.line(f"M {k * 15},0 V {H} M 0,{k * 15} H {W}", .8, PAPER, .2 if k % 3 else .45)
    p.line("M 24,118 V 62 H 60 V 40 H 104 V 62 H 176 V 118 Z M 60,62 V 118 M 104,62 V 118 M 120,118 V 88 H 146 V 118", 2.6, PAPER, .9)
    p.line("M 24,130 H 176 M 24,126 V 134 M 176,126 V 134", 2, PAPER, .9)
    p.out.append('<g transform="rotate(38 110 72)">')
    p.form("M 102,44 H 118 V 122 Q 110,132 102,122 Z", STEEL)
    p.form("M 92,12 V 30 Q 92,48 110,48 Q 128,48 128,30 V 12 L 117,20 V 30 H 103 V 20 Z", STEEL)
    p.out.append("</g>")


# ------------------------------------------------------------------ the lands

LAND_W, LAND_H = 1024, 512


def _ridge(kind: str, y: float, rise: float, rng: random.Random) -> str:
    """The top line of one layer of a landscape, as the points after the first."""
    w, x, d = LAND_W, 0.0, ""
    if kind == "waves":
        step = rise * 2.2
        while x < w:
            d += f" Q {x + step * .25:.0f},{y + rise * .5:.0f} {x + step * .55:.0f},{y:.0f} Q {x + step * .8:.0f},{y - rise * .5:.0f} {x + step:.0f},{y:.0f}"
            x += step
        return d
    while x < w:
        step = rise * rng.uniform(1.3, 2.9)
        top = y - rise * rng.uniform(.5, 1.25)
        end, low = x + step, y + rise * rng.uniform(-.12, .12)
        if kind == "peaks":
            d += f" L {x + step * rng.uniform(.38, .6):.0f},{top:.0f} L {end:.0f},{low:.0f}"
        elif kind == "mesas":
            d += f" L {x + step * .16:.0f},{top:.0f} L {x + step * .7:.0f},{top:.0f} L {x + step * .84:.0f},{low:.0f} L {end:.0f},{low:.0f}"
        elif kind == "city":
            a = x + step * .32
            b = y - rise * rng.uniform(.3, 1.3)
            d += f" L {x:.0f},{top:.0f} L {a:.0f},{top:.0f} L {a:.0f},{b:.0f} L {x + step * .62:.0f},{b:.0f} L {x + step * .62:.0f},{low:.0f} L {end:.0f},{low:.0f}"
        elif kind == "steps":
            d += "".join(f" L {x + step * k / 4:.0f},{y - rise * abs(2 - k) * .3:.0f} L {x + step * (k + 1) / 4:.0f},{y - rise * abs(2 - k) * .3:.0f}" for k in range(4))
        else:
            d += f" Q {x + step * .5:.0f},{top - rise * .3:.0f} {end:.0f},{low:.0f}"
        x = end
    return d


# The ridges from far to near, the colour of the sky, and of the earth.
LANDS = {
    "fantasy": (("peaks", "peaks", "hills", "hills"), (96, 140, 190), (92, 140, 96)),
    "dinosaur": (("peaks", "hills", "hills", "hills"), (214, 134, 96), (112, 128, 70)),
    "noodle": (("hills", "hills", "waves", "waves"), (210, 110, 84), (196, 150, 84)),
    "math": (("waves", "waves", "steps", "steps"), (74, 110, 180), (96, 120, 170)),
    "science": (("hills", "hills", "mesas", "hills"), (62, 74, 140), (110, 120, 150)),
    "pirates_and_ninjas": (("peaks", "hills", "waves", "waves"), (120, 100, 150), (50, 100, 140)),
    "evil": (("peaks", "peaks", "peaks", "hills"), (150, 44, 62), (92, 56, 92)),
    "magical": (("hills", "peaks", "hills", "hills"), (160, 110, 190), (126, 110, 160)),
    "art": (("hills", "hills", "hills", "waves"), (110, 130, 200), (170, 120, 130)),
    "boss": (("city", "steps", "steps", "hills"), (110, 60, 120), (120, 70, 90)),
    "frontier": (("mesas", "mesas", "hills", "hills"), (214, 130, 100), (176, 110, 78)),
    "business": (("city", "city", "city", "steps"), (110, 140, 170), (100, 110, 130)),
    "central_hub": (("city", "city", "steps", "hills"), (84, 120, 144), (96, 112, 130)),
    "unfinished": (("steps", "city", "mesas", "steps"), (150, 160, 180), (150, 130, 116)),
    "automaton": (("steps", "city", "steps", "steps"), (110, 116, 110), (140, 104, 66)),
    "history": (("mesas", "peaks", "hills", "hills"), (170, 120, 120), (176, 134, 92)),
    "development": (("city", "steps", "city", "steps"), (70, 110, 160), (70, 100, 140)),
}
NIGHT = (12, 22, 28)


def land(name: str) -> Image.Image:
    ridges, sky, earth = LANDS[name]
    rng = random.Random(name)
    p = Pen(INK, COOL, WARM)
    horizon = LAND_H * .46
    for k in range(10):
        p.fill(box(-4, horizon * 1.2 * k / 10 - 1, LAND_W + 4, LAND_H + 4), blend(NIGHT, sky, .10 + .022 * k))
    x, r = rng.uniform(.18, .82) * LAND_W, 34
    for k in (3, 2, 1, 0):
        p.fill(oval(x, 84, r + k * 26), blend(sky, WARM, .4), .05 if k else .20)
    for _ in range(9):
        cx, cy, s = rng.uniform(0, LAND_W), rng.uniform(30, 180), rng.uniform(40, 120)
        p.fill(box(cx - s, cy - 4, cx + s, cy + 4, 4), blend(sky, WARM, .3), .10)
        p.fill(box(cx - s * .5, cy + 7, cx + s * .8, cy + 13, 3), blend(sky, WARM, .3), .08)
    for k, kind in enumerate(ridges):
        y = horizon + k * 34
        tone = blend(NIGHT, blend(sky, earth, k / 3), .40 - k * .05)
        top = _ridge(kind, y, 140 - k * 28, rng)
        p.fill(f"M -4,{y} L 0,{y}{top} L {LAND_W + 300},{LAND_H + 4} L -4,{LAND_H + 4} Z", tone)
    # The earth: layers that go down into the dark, with stones in them.
    for k in range(5):
        y = horizon + 128 + k * 30
        wave = _ridge("hills", y, 14, rng)
        p.fill(f"M -4,{y} L 0,{y}{wave} L {LAND_W + 300},{LAND_H + 4} L -4,{LAND_H + 4} Z", blend(NIGHT, earth, .27 - k * .038))
        for _ in range(14):
            sx, sy, s = rng.uniform(0, LAND_W), y + rng.uniform(8, 26), rng.uniform(3, 9)
            p.fill(oval(sx, sy, s, s * .45), blend(NIGHT, earth, .30), .5)
    return p.image(0, 0, LAND_W, LAND_H, (LAND_W, LAND_H))


# ------------------------------------------------------------------------------

NAMES = [name.rstrip("_") for name in EMBLEMS]
SHEET_FILES = tuple(f"{name}_{part}.png" for name in NAMES for part in ("emblem", "land"))


def paint(name: str) -> Image.Image:
    pen = Pen(INK, COOL, WARM)
    EMBLEMS[name if name in EMBLEMS else f"{name}_"](pen)
    return pen.image(0, 0, W, H, (W * 2, H * 2))


def render(out_dir: str | Path, **_opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in NAMES:
        for part, draw in (("emblem", paint), ("land", land)):
            paths.append(out_dir / f"{name}_{part}.png")
            draw(name).save(paths[-1])
    return paths
