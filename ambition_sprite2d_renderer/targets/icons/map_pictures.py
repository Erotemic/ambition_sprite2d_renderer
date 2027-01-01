"""The pictures on the map page: one small drawing for each place.

The map page draws a picture on the tile of a room (`map` of a row of the
game's `area_cards.ron`). A tile is about 60 pixels high when a whole dimension
is in view, so a picture is one or two things with a heavy contour, and not a
small copy of the room. The page under it is clear.

Each drawing is 200 units wide and 100 high, and stands on `GROUND`. To add a
place, write a function with `@picture`; its name is the name of the file.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Dict, List

from PIL import Image

from ...authoring.toon_pen import Toon, arch, blend, box, oval, poly

TARGET_NAME = "map_pictures"
INSTALL_SUBDIR = "map"
PUBLICATION_TIERS = ["full"]

WIDE, HIGH, GROUND = 200, 100, 92
SCALE = 2
INK, COOL, WARM = (36, 22, 52), (84, 62, 140), (255, 250, 232)
PAPER, MARBLE, GOLD = (250, 244, 230), (232, 228, 236), (244, 192, 72)
WOOD, LAMP, GLASS = (150, 100, 66), (255, 214, 130), (150, 200, 232)
LEAF, PINE, GRASS = (98, 170, 84), (52, 112, 84), (122, 190, 92)
RED, BLUE, VIOLET, MAGENTA, CYAN, YELLOW = (206, 48, 58), (48, 76, 200), (146, 112, 200), (232, 62, 150), (52, 186, 222), (255, 208, 64)

PICTURES: Dict[str, Callable[["Pen"], None]] = {}


def picture(draw):
    PICTURES[draw.__name__] = draw
    return draw


class Pen(Toon):
    """The cartoon pen with the contour and the shade of a small picture."""

    def form(self, d, colour, marks=None, ink=3.4, shade=4.0, lit=1.8):
        self.shape(d, colour, ink, shade, lit, marks)

    def rod(self, d, colour, width=4.0, rim=3.0):
        self.line(d, width + rim * 2)
        self.line(d, width, colour)

    def ground(self, colour, x0=14, x1=186, rise=7):
        self.form(f"M {x0},{GROUND + 5} Q {x0 + 6},{GROUND - rise} {x0 + 40},{GROUND - rise} H {x1 - 40} Q {x1 - 6},{GROUND - rise} {x1},{GROUND + 5} Z", colour, shade=3)

    def crown(self, x, y, r, colour):
        self.puffs([(x + math.cos(k * 2.4) * r * .62 * math.sqrt(k / 7), y + math.sin(k * 2.4) * r * .5 * math.sqrt(k / 7), r * .6) for k in range(8)], colour, 3.2, 0, .25)

    def tree(self, x, h, r, colour, trunk=WOOD):
        self.form(box(x - 3.5, GROUND - h + r, x + 3.5, GROUND), trunk, ink=3)
        self.crown(x, GROUND - h + r, r, colour)

    def pine(self, x, h, colour=PINE):
        self.form(box(x - 3, GROUND - 12, x + 3, GROUND), WOOD, ink=3)
        for k in (0, 1, 2):
            y, w = GROUND - 8 - k * h * .25, h * (.30 - k * .065)
            self.form(poly([(x - w, y), (x, y - h * .46), (x + w, y)]), colour, ink=3, shade=3)

    def house(self, x, w, h, wall, roof, peak=18, lit=LAMP, windows=2):
        y = GROUND - h
        self.form(box(x - w / 2, y, x + w / 2, GROUND), wall)
        for k in range(windows):
            at = x + (k - (windows - 1) / 2) * w / (windows + .2)
            self.form(box(at - 4, y + 7, at + 4, y + 18, 2), lit, ink=2.4, shade=0, lit=0)
        self.form(poly([(x - w / 2 - 5, y + 2), (x - w / 4, y - peak), (x + w / 4, y - peak), (x + w / 2 + 5, y + 2)]), roof)


# ------------------------------------------------------------------- the towns


@picture
def ultramarine(p):
    wall = (246, 232, 220)
    p.ground((190, 184, 204))
    p.house(50, 40, 36, wall, BLUE)
    p.house(152, 44, 40, wall, BLUE)
    p.form(box(84, 34, 116, GROUND), wall)
    for y in (48, 68):
        p.form(arch(94, 106, y, y + 11, 6), LAMP, ink=2.4, shade=0, lit=0)
    p.form("M 78,36 C 80,12 94,14 100,4 C 106,14 120,12 122,36 Z", BLUE)
    p.form(oval(100, 5, 3.6), GOLD, ink=2.6, shade=1, lit=1)


@picture
def rooftops(p):
    for x, y, w, tone in ((44, 54, 62, (70, 98, 216)), (156, 50, 62, (70, 98, 216)), (100, 62, 84, BLUE)):
        p.form(poly([(x - w / 2, GROUND + 4), (x - w / 2 + 12, y), (x + w / 2 - 12, y), (x + w / 2, GROUND + 4)]), tone)
        p.line(f"M {x - w / 2 + 12},{y} H {x + w / 2 - 12}", 5, GOLD)
    p.form(box(118, 36, 132, 64), MARBLE)
    p.form(box(114, 30, 136, 39, 2), (206, 120, 90))
    p.form("M 84,20 A 15,15 0 1 0 98,38 A 13,13 0 0 1 84,20 Z", YELLOW, ink=3, shade=2)


@picture
def lawn_green(p):
    p.ground(GRASS)
    p.tree(152, 72, 20, (246, 156, 186))
    p.form(box(52, 46, 120, GROUND), PAPER)
    for x in (66, 104):
        p.form(oval(x, 64, 7), GLASS, ink=2.8, shade=0, lit=0)
    p.form(arch(79, 91, 70, GROUND, 8), WOOD, ink=2.8)
    p.form("M 42,50 C 48,18 124,18 130,50 Z", LEAF)
    for x, y, c in ((64, 36, YELLOW), (86, 28, MAGENTA), (108, 36, PAPER)):
        p.form(oval(x, y, 3.6), c, ink=2, shade=0, lit=0)


@picture
def orchard(p):
    p.ground(YELLOW)
    for x, h in ((58, 78), (136, 84)):
        p.tree(x, h, 24, LEAF)
        for a, b in ((-11, -3), (8, -11), (3, 9), (15, 5)):
            p.form(oval(x + a, GROUND - h + 24 + b, 4.6), RED, ink=2, shade=1.2, lit=1)
    for i in range(11):
        x = 76 + i * 4.6
        p.line(f"M {x},{GROUND - 4} q 1,-10 3,-19", 4.6)
        p.line(f"M {x},{GROUND - 4} q 1,-10 3,-19", 2.2, GOLD)


@picture
def off_white(p):
    """The press: a hall with a pediment, and a sheet of news."""
    p.ground((206, 200, 206))
    p.form(box(34, 44, 120, GROUND), PAPER)
    for x in (46, 68, 90, 110):
        p.form(box(x - 4, 46, x + 4, GROUND - 2), MARBLE, ink=2.6, shade=2)
    p.form(poly([(26, 45), (77, 14), (128, 45)]), (188, 182, 206))
    p.form(oval(77, 33, 5.5), GOLD, ink=2.6, shade=1, lit=1)
    p.form(poly([(122, 50), (170, 42), (177, 82), (129, 90)]), PAPER, lambda: [
        p.line("M 131,56 L 164,50.5", 5.5, INK), *[p.line(f"M {133 + k},{65 + k * 6.4} L {166 + k},{59.5 + k * 6.4}", 2.6, (130, 124, 146)) for k in range(4)]])


@picture
def crimson(p):
    """The picture house."""
    p.ground((190, 150, 120))
    p.form(box(40, 40, 160, GROUND), RED)
    p.form(box(82, 8, 118, 66, 5), (150, 28, 48))
    p.form(poly([(93, 20), (93, 50), (112, 35)]), PAPER, ink=2.8, shade=0, lit=0)
    p.form(box(32, 60, 168, 74, 3), PAPER)
    for k in range(9):
        p.form(oval(42 + k * 14.5, 67, 3), GOLD, ink=1.8, shade=0, lit=0)
    for x in (56, 144):
        p.form(box(x - 9, 78, x + 9, GROUND), LAMP, ink=2.6, shade=0, lit=0)


@picture
def chartreuse(p):
    """The factory, and one soup of it many times."""
    lime = (176, 200, 62)
    p.ground((70, 62, 96))
    for k in range(4):
        x = 30 + k * 26
        p.form(poly([(x, 46), (x, 20), (x + 26, 46)]), VIOLET, ink=3, shade=2)
    p.form(box(28, 44, 136, GROUND), lime)
    for k, c in enumerate((MAGENTA, CYAN, YELLOW, (240, 120, 60))):
        p.form(box(36 + k * 24, 54, 54 + k * 24, 78, 2), c, ink=2.6, shade=2)
        p.form(oval(45 + k * 24, 66, 4.6), PAPER, ink=0, shade=0, lit=0)
    p.form(box(150, 12, 164, GROUND), (222, 226, 206))
    p.form(box(146, 8, 168, 18, 2), VIOLET)


@picture
def alabaster(p):
    """The cathedral. One tower is not finished."""
    p.ground(MARBLE)
    stone = (244, 240, 244)
    p.form(box(70, 44, 130, GROUND), stone)
    p.form(poly([(64, 46), (100, 20), (136, 46)]), stone)
    p.form(oval(100, 42, 9), VIOLET, lambda: [p.line(f"M 100,42 L {100 + 9 * math.cos(a):.1f},{42 + 9 * math.sin(a):.1f}", 2, PAPER) for a in (0, 1.05, 2.1, 3.14, 4.2, 5.25)], ink=2.8, shade=0, lit=0)
    p.form(arch(90, 110, 74, GROUND, 14), (110, 92, 140), ink=2.8)
    p.form(box(48, 30, 70, GROUND), stone)
    p.form(poly([(45, 32), (59, 2), (73, 32)]), (200, 196, 222))
    p.form("M 130,92 V 40 L 137,45 L 143,36 L 152,42 V 92 Z", stone)
    p.rod("M 158,92 V 34 M 128,54 H 162", WOOD, 2.4, 2)


@picture
def sad_purple(p):
    p.ground(VIOLET)
    for x, h, tilt in ((52, 34, -5), (112, 46, 3), (158, 30, 6)):
        p.out.append(f'<g transform="rotate({tilt} {x} {GROUND})">')
        p.form(arch(x - 14, x + 14, GROUND - h + 14, GROUND, 15), (206, 198, 222), lambda x=x, h=h: [p.line(f"M {x - 7},{GROUND - h + 15 + k * 7} h {14 - k * 4}", 2.6, (120, 102, 150)) for k in (0, 1)])
        p.out.append("</g>")
    p.form(box(80, 40, 86, GROUND), (92, 70, 104), ink=3)
    p.crown(83, 30, 24, (176, 140, 220))
    for k in range(5):
        p.rod(f"M {62 + k * 10},40 q -3,10 0,{18 + k % 2 * 7}", (176, 140, 220), 3, 1.8)


@picture
def umber(p):
    """Timber, and a frame with nothing in it yet."""
    p.ground((176, 118, 64))
    wall, beam = (226, 190, 136), (112, 70, 46)
    p.form(box(36, 46, 108, GROUND), wall, lambda: [p.line(d, 5, beam) for d in ("M 36,66 H 108", "M 60,46 V 92", "M 84,46 V 92", "M 36,66 L 60,46", "M 108,66 L 84,46")])
    p.form(poly([(26, 48), (72, 12), (118, 48)]), (136, 78, 48))
    p.form(oval(72, 36, 5.5), LAMP, ink=2.6, shade=0, lit=0)
    p.form(box(128, 42, 174, 90), GOLD)
    p.form(box(136, 50, 166, 82), PAPER, ink=2.6, shade=0, lit=0)


# ----------------------------------------------------------------- the country


@picture
def lake(p):
    sea = (20, 92, 132)
    p.form("M 16,70 Q 100,52 184,70 Q 190,96 100,97 Q 10,96 16,70 Z", sea, lambda: [
        p.line(f"M {x},{y} q 8,-6 16,0 t 16,0", 3, c) for x, y, c in ((40, 78, CYAN), (104, 74, (120, 214, 232)), (78, 88, CYAN), (136, 86, CYAN))])
    p.form(box(94, 24, 98, 72), WOOD, ink=2.6)
    p.form("M 100,24 Q 136,40 132,62 H 100 Z", PAPER)
    p.form("M 92,30 Q 72,46 70,62 H 92 Z", CYAN)
    p.form("M 62,66 H 138 Q 130,82 116,82 H 84 Q 68,82 62,66 Z", (176, 96, 62))


@picture
def shore(p):
    """The road comes down a green bluff, in steps, to the water."""
    p.form("M 96,97 Q 104,80 150,79 Q 186,79 190,97 Z", (20, 92, 132), lambda: [p.line(f"M {x},{y} q 7,-6 14,0 t 14,0", 3, CYAN) for x, y in ((122, 88), (152, 92))])
    p.form("M 10,97 V 48 Q 12,40 24,40 H 64 V 54 H 86 V 68 H 108 V 82 H 128 V 97 Z", (176, 122, 84), lambda: [
        p.line(f"M {a},{y} H {b}", 11, GRASS) for a, b, y in ((8, 64, 42), (64, 86, 56), (86, 108, 70), (108, 130, 84))])
    p.form(box(32, 20, 39, 42), WOOD, ink=3)
    p.crown(35, 16, 18, (246, 156, 186))


@picture
def great_lawn(p):
    p.form("M 10,97 Q 50,58 100,76 Q 150,54 190,97 Z", GRASS, lambda: [p.line(d, 5, blend(GRASS, PINE, .35)) for d in ("M 30,97 Q 70,74 110,97", "M 90,97 Q 140,66 178,97")])
    for x, h, r in ((62, 58, 12), (100, 72, 14), (140, 54, 12)):
        p.rod(f"M {x},{GROUND - 4} Q {x + 5},{GROUND - h * .5} {x},{GROUND - h}", LEAF, 3, 2)
        p.puffs([(x + math.cos(k * math.tau / 9) * r, GROUND - h + math.sin(k * math.tau / 9) * r, r * .36) for k in range(9)], YELLOW, 2.8, 0, .2)
        p.form(oval(x, GROUND - h, r * .68), (118, 70, 42), ink=2.4, shade=2, lit=0)


@picture
def crimson_hills(p):
    rock, dark = (222, 122, 76), (186, 84, 62)
    p.form("M 18,97 L 30,40 H 62 L 74,97 Z", dark)
    p.form("M 126,97 L 138,30 H 170 L 184,97 Z", dark)
    p.form("M 8,97 Q 100,62 192,97 Z", rock)
    for k, x in enumerate((60, 79, 98, 117)):
        y = 62 - (6 if k in (1, 2) else 0)
        p.line(f"M {x + 7},{y + 18} V 88", 4)
        p.form(box(x, y, x + 15, y + 21, 2), PAPER, ink=3, shade=2)


@picture
def marble_canyon(p):
    def wall(d, xs):
        p.form(d, MARBLE, lambda: [p.line(f"M {xs[0]},{y} H {xs[1]}", 2.4, (178, 170, 200)) for y in (30, 46, 62, 78)])
    wall("M 12,97 V 20 H 52 L 66,97 Z", (12, 70))
    wall("M 188,97 V 12 H 146 L 134,97 Z", (130, 188))
    wall("M 88,97 V 40 H 112 V 97 Z", (88, 112))
    p.rod("M 52,40 Q 70,48 88,42", WOOD, 3, 2)
    p.rod("M 112,42 Q 130,46 145,34", WOOD, 3, 2)


@picture
def silver_mountains(p):
    for pts, snow, tone in ((((96, 97), (146, 20), (194, 97)), ((146, 20), (160, 42), (150, 38), (142, 46), (132, 42)), (136, 150, 178)),
                            (((8, 97), (72, 2), (134, 97)), ((72, 2), (92, 32), (80, 27), (72, 38), (62, 28), (52, 33)), (164, 178, 204))):
        p.form(poly(pts), tone, shade=(9, 2), lit=(2, 0))
        p.form(poly(snow), (250, 252, 255), ink=2.4, shade=2, lit=0)


@picture
def umber_road(p):
    """The wide road, as a stair down a hill."""
    earth = (176, 112, 60)
    steps = [(12, 30)]
    for k in range(6):
        x, y = 48 + k * 22, 30 + k * 11
        steps += [(x, y), (x, y + 11)]
    p.form(poly([*steps, (188, 97), (12, 97)]), earth, lambda: [p.line(f"M {a[0]},{a[1]} H {b[0]}", 7, (240, 196, 120)) for a, b in zip(steps[::2], steps[1::2])])
    p.form(box(25, 4, 29, 30), WOOD, ink=2.8)
    p.form(poly([(16, 6), (46, 6), (54, 12), (46, 18), (16, 18)]), PAPER, ink=2.8, shade=2)


@picture
def midnight_black(p):
    p.form("M 12,97 C 10,30 50,8 100,8 C 150,8 190,30 188,97 Z", (88, 66, 140))
    p.form("M 46,97 C 44,54 70,34 100,34 C 132,34 156,54 154,97 Z", (16, 10, 28), ink=3, shade=0, lit=0)
    for x, h in ((74, 20), (100, 13), (126, 22)):
        p.form(poly([(x - 7, 36), (x + 7, 36), (x, 36 + h)]), (120, 92, 176), ink=2.6, shade=2)
    for x in (84, 92, 114, 122):
        p.form(oval(x, 76, 3.2, 4), YELLOW, ink=0, shade=0, lit=0)


@picture
def forest(p):
    p.ground((84, 130, 66))
    for x, h in ((34, 62), (166, 66), (64, 80), (136, 78), (100, 88)):
        p.pine(x, h)


@picture
def deep_wood(p):
    """Three old trunks round a clear place."""
    bark = (112, 84, 62)
    p.ground((84, 130, 66))
    p.form(oval(100, 84, 34, 7), (176, 214, 120), ink=0, shade=0, lit=0)
    for x in (42, 158):
        p.form(f"M {x - 18},92 C {x - 9},74 {x - 10},50 {x - 9},18 H {x + 9} C {x + 10},50 {x + 9},74 {x + 18},92 Z", bark)
    p.puffs([(x, y, r) for x, y, r in ((26, 22, 16), (48, 17, 15), (70, 23, 13), (92, 17, 12), (114, 19, 13), (136, 23, 14), (156, 16, 15), (176, 22, 15))], PINE, 3.2, 0, .25)


# ------------------------------------------------- the quarters of the old map


@picture
def plaza(p):
    """An easel."""
    p.rod("M 76,94 L 96,10 M 124,94 L 104,10 M 100,40 V 90", WOOD, 4.4, 2.6)
    p.form(box(62, 22, 138, 72), PAPER, lambda: [
        p.fill(box(62, 52, 138, 72), LEAF), p.fill(box(62, 22, 138, 52), CYAN), p.fill(poly([(66, 54), (88, 32), (108, 54)]), VIOLET), p.fill(oval(120, 34, 7), YELLOW)])
    p.rod("M 64,76 H 136", WOOD, 4, 2.6)


@picture
def sketchbook_cliffs(p):
    page = (250, 246, 234)
    for x, top, lean in ((34, 44, -5), (76, 22, 3), (118, 34, -3)):
        p.form(poly([(x, 96), (x + lean, top), (x + 38 + lean, top - 5), (x + 40, 96)]), page, lambda x=x, top=top: [p.line(f"M {x - 6},{y} H {x + 46}", 1.8, (150, 190, 226)) for y in range(top + 10, 96, 10)])
    p.form(poly([(150, 84), (158, 24), (172, 26), (164, 86)]), YELLOW)
    p.form(poly([(150, 84), (164, 86), (155, 97)]), (236, 204, 164), ink=3, shade=0)
    p.form(poly([(158, 25), (172, 27), (173, 15), (160, 13)]), MAGENTA, ink=3, shade=1)


@picture
def sculpture_garden(p):
    """A bust that nobody finished."""
    p.ground(GRASS)
    p.form(box(74, 70, 126, 92, 2), MARBLE)
    p.form("M 78,71 C 78,58 92,60 92,50 C 78,46 76,14 102,12 C 122,12 126,28 122,34 L 128,44 L 120,46 C 121,54 114,54 108,54 C 108,62 122,58 122,71 Z", (246, 243, 246))
    p.form(oval(112, 32, 2.8), INK, ink=0, shade=0, lit=0)
    p.form("M 84,18 L 94,10 L 90,24 L 82,34 Z", (176, 168, 196), ink=2.4, shade=0, lit=0)
    p.tree(42, 52, 16, LEAF)
    p.tree(160, 46, 14, LEAF)


@picture
def inkfall(p):
    p.form("M 14,34 C 20,8 180,8 186,34 Q 176,46 164,34 Q 150,52 134,36 Q 100,50 72,36 Q 54,52 38,36 Q 24,46 14,34 Z", (88, 66, 140))
    for x, c, w in ((68, MAGENTA, 17), (128, CYAN, 17)):
        p.form(box(x - w / 2, 40, x + w / 2, 88), c, ink=3.2, shade=3)
    p.form("M 30,92 Q 34,78 68,80 Q 104,76 104,90 Q 100,98 64,97 Q 30,99 30,92 Z", MAGENTA)
    p.form("M 92,92 Q 98,78 130,80 Q 168,78 170,90 Q 166,98 130,97 Q 92,99 92,92 Z", CYAN)


@picture
def story_stacks(p):
    rows = ((38, 78, 120, 18, RED), (48, 60, 104, 18, BLUE), (34, 42, 112, 18, LEAF), (58, 26, 84, 16, GOLD))
    for x, y, w, h, c in rows:
        p.form(box(x, y, x + w, y + h, 3), c, lambda x=x, y=y, h=h: p.fill(box(x + 12, y, x + 20, y + h), PAPER))
        p.form(box(x + w - 9, y + 3, x + w + 1, y + h - 3), PAPER, ink=2.4, shade=0, lit=0)
    p.form("M 84,25 Q 96,10 126,12 V 24 Q 104,20 100,26 Q 96,18 84,25 Z", PAPER)


@picture
def amphitheatre(p):
    """The two masks."""
    def mask(x, y, tilt, tone, mood):
        p.out.append(f'<g transform="rotate({tilt} {x} {y})">')
        p.form(f"M {x - 28},{y - 30} Q {x},{y - 40} {x + 28},{y - 30} C {x + 32},{y + 12} {x + 14},{y + 36} {x},{y + 36} C {x - 14},{y + 36} {x - 32},{y + 12} {x - 28},{y - 30} Z", tone)
        for s in (-1, 1):
            p.form(f"M {x + s * 5},{y - 8} q {s * 8},{-9 * mood} {s * 16},0 q {s * -8},{-2 * mood} {s * -16},0 Z", INK, ink=3, shade=0, lit=0)
        p.form(f"M {x - 14},{y + 12} q 14,{15 * mood} 28,0 q -14,{5 * mood - 2} -28,0 Z", INK, ink=3, shade=0, lit=0)
        p.out.append("</g>")
    mask(130, 52, 9, (150, 170, 220), -1)
    mask(72, 46, -8, GOLD, 1)


@picture
def resonant_reach(p):
    """A staff, and a chord on it."""
    for k in range(5):
        p.line(f"M 14,{28 + k * 13} C 60,{16 + k * 13} 130,{42 + k * 13} 186,{26 + k * 13}", 3.4, (226, 216, 244))
    for x, y in ((56, 74), (132, 78)):
        p.rod(f"M {x + 10},{y} V {y - 54}", INK, 1, 2)
    p.form("M 64,16 L 144,20 V 34 L 64,30 Z", GOLD)
    for x, y, c in ((56, 74, MAGENTA), (132, 78, CYAN)):
        p.form(oval(x, y, 13, 10), c)


@picture
def workshop_deeps(p):
    """A cog, and the fire of the kiln."""
    def cog(x, y, r, n, tone):
        pts = []
        for k in range(n * 4):
            a, q = k * math.tau / (n * 4), r if k % 4 < 2 else r * .76
            pts.append((x + q * math.cos(a), y + q * math.sin(a)))
        p.form(poly(pts), tone)
        p.form(oval(x, y, r * .32), INK, ink=0, shade=0, lit=0)
    cog(68, 50, 42, 9, (196, 140, 76))
    cog(118, 26, 21, 7, (150, 154, 176))
    p.form("M 142,94 C 112,88 120,58 138,42 C 138,56 148,56 148,46 C 176,62 176,90 142,94 Z", (244, 112, 48))
    p.form("M 143,94 C 130,88 134,74 144,66 C 158,78 158,90 143,94 Z", YELLOW, ink=0, shade=0, lit=0)


# --------------------------------------------------------------- the interiors


@picture
def cafe(p):
    """A cup of coffee, with a brush in it by mistake."""
    p.rod("M 92,52 L 126,10", WOOD, 4, 2.6)
    p.form("M 118,20 C 116,8 126,2 134,0 C 136,10 132,20 123,25 Z", MAGENTA, ink=3, shade=2)
    p.form("M 132,46 C 158,42 158,74 128,72 L 130,64 C 144,66 146,52 131,54 Z", PAPER, ink=3)
    p.form("M 62,40 H 134 C 134,66 126,84 98,84 C 70,84 62,66 62,40 Z", PAPER, lambda: p.fill(box(60, 40, 136, 49), (118, 76, 52)))
    p.form("M 44,86 H 152 Q 146,96 98,96 Q 50,96 44,86 Z", CYAN)
    for x in (74, 88):
        p.line(f"M {x},32 q -7,-8 0,-15 q 7,-7 0,-14", 4, PAPER)


@picture
def press(p):
    p.form(box(56, 12, 70, 94), WOOD)
    p.form(box(130, 12, 144, 94), WOOD)
    p.form(box(48, 8, 152, 24, 2), WOOD)
    p.rod("M 100,24 V 46", (150, 154, 176), 7, 3)
    p.form(box(74, 44, 126, 56, 2), (110, 112, 138))
    p.form(box(64, 66, 136, 74), PAPER, ink=3, shade=2)
    p.form(box(50, 74, 150, 86, 2), WOOD)


@picture
def clinic(p):
    """A couch, for the philosophy."""
    p.form("M 30,46 Q 36,30 54,36 L 76,62 H 170 V 78 H 42 Z", VIOLET)
    for x in (54, 156):
        p.form(box(x - 4, 78, x + 4, 94), WOOD, ink=3)
    p.form(oval(128, 28, 20, 15), PAPER)
    p.line("M 122,24 q 6,-8 11,0 q 1,5 -5,7 v 2 M 128,37 v .5", 3.4)


@picture
def library(p):
    p.form("M 100,30 C 78,14 44,14 26,24 V 84 C 46,74 80,76 100,90 C 120,76 154,74 174,84 V 24 C 156,14 122,14 100,30 Z", PAPER, lambda: [
        p.line(f"M {x},{y} q 22,-7 46,4", 3, (150, 142, 166)) for x, y in ((38, 38), (38, 51), (38, 64), (114, 41), (114, 54), (114, 67))])
    p.line("M 100,30 V 90", 3.4)
    p.form(poly([(134, 16), (148, 16), (148, 52), (141, 45), (134, 52)]), RED, ink=2.8, shade=1)


@picture
def backstage(p):
    for s in (-1, 1):
        x = 100 + s * 78
        p.form(f"M {x},16 H {100 + s * 8} C {100 + s * 12},50 {100 + s * 44},56 {100 + s * 46},94 H {x} Z", RED, lambda s=s: [p.line(f"M {100 + s * k},16 V 94", 3, (140, 24, 44)) for k in (32, 48, 64)])
    p.form(box(16, 6, 184, 20, 3), GOLD)


@picture
def concert_hall(p):
    p.form("M 34,60 C 30,18 76,10 100,26 C 124,40 168,34 168,60 Z", (62, 54, 84))
    p.form(box(28, 58, 172, 76, 2), PAPER)
    for k in range(13):
        if k % 7 not in (2, 6):
            p.fill(box(36.5 + k * 10.2, 58, 42.5 + k * 10.2, 69), INK)
    for x in (44, 156):
        p.form(box(x - 4, 76, x + 4, 95), (62, 54, 84), ink=3)


@picture
def loom(p):
    p.form(box(44, 8, 56, 94), WOOD)
    p.form(box(144, 8, 156, 94), WOOD)
    for k in range(10):
        p.line(f"M {64 + k * 8},18 V 84", 2.4, PAPER)
    for k, c in enumerate((MAGENTA, YELLOW, CYAN, VIOLET)):
        p.form(box(58, 50 + k * 9, 142, 58 + k * 9), c, ink=2.4, shade=1, lit=1)
    p.form(box(38, 8, 162, 20, 2), WOOD)
    p.form(box(38, 84, 162, 94, 2), WOOD)


@picture
def picture_palace(p):
    p.form(box(42, 40, 158, 94, 3), (58, 52, 76))
    p.out.append('<g transform="rotate(-9 44 38)">')
    p.form(box(42, 20, 158, 38, 2), PAPER, lambda: [p.fill(poly([(x, 20), (x + 14, 20), (x + 4, 38), (x - 10, 38)]), INK) for x in range(54, 164, 28)])
    p.out.append("</g>")
    p.form(poly([(88, 54), (88, 82), (114, 68)]), RED, ink=3, shade=2)


@picture
def gallery(p):
    p.form(box(38, 10, 162, 92, 2), GOLD)
    p.form(box(52, 23, 148, 79), PAPER, lambda: [p.line(d, 3, (150, 142, 166)) for d in ("M 60,72 L 86,40 L 104,60", "M 96,54 L 118,34 L 140,72")], ink=3, shade=0, lit=0)
    p.fill(box(53, 24, 84, 48), CYAN)


@picture
def studio(p):
    """A palette."""
    p.form("M 100,10 C 48,10 24,40 34,66 C 44,94 84,94 88,78 C 90,66 102,62 116,72 C 142,88 172,70 168,46 C 164,22 134,10 100,10 Z", (222, 176, 118))
    for x, y, c in ((60, 42, RED), (86, 28, YELLOW), (116, 28, LEAF), (142, 44, CYAN), (54, 66, VIOLET)):
        p.form(oval(x, y, 9), c, ink=2.6, shade=2, lit=1.5)


# ------------------------------------------------------------------------------

SHEET_FILES = tuple(f"map_{name}.png" for name in PICTURES)


def paint(name: str) -> Image.Image:
    pen = Pen(INK, COOL, WARM)
    PICTURES[name](pen)
    margin = 6
    return pen.image(-margin, -margin, WIDE + margin * 2, HIGH + margin * 2, ((WIDE + margin * 2) * SCALE, (HIGH + margin * 2) * SCALE))


def render(out_dir: str | Path, **_opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in PICTURES:
        paths.append(out_dir / f"map_{name}.png")
        paint(name).save(paths[-1])
    return paths
