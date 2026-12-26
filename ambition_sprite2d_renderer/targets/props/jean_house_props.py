"""The cottage of Jean, Garrett's mother, in the Dinosaur dimension: her
garden (`primeval_jeans_garden`) and her kitchen (`primeval_jeans_house`).

All of it is the size of a sauropod, except what was Garrett's: a finch-sized
door cut in her great front door, and his old bed and desk on a shelf. The
colours are those of her clothes (`targets/characters/jean.py`).

It is drawn with the cartoon pen, and each piece is in the coordinates of its
room. The rooms are written by `game/ambition_map_assets/ambition_content/
generators/primeval_jean/make_specs.py`, which has the same numbers. The wall
of the kitchen has no contour, so that what stands before it is seen first.
"""
from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._toon_pen import blend, box, oval, path, poly, toon

PAL = {
    "stone": (196, 178, 164), "stone_light": (234, 220, 200), "trim": (150, 112, 96), "dark": (40, 24, 32),
    "glass_top": (255, 236, 186), "glass_low": (236, 176, 116), "lamp": (255, 226, 160), "wood": (150, 100, 66),
    "leaf": (92, 140, 84), "iron": (70, 62, 74), "brass": (242, 178, 48), "glaze": (240, 228, 206),
}
CONTOUR, COOL, WARM = (38, 22, 36), (92, 48, 92), (255, 246, 222)
PLUM, PLUM_DARK, PLUM_LIGHT = (140, 38, 78), (100, 24, 58), (176, 70, 108)
LINEN, LINEN_DARK = (250, 236, 212), (216, 190, 170)
GOLD, MAUVE = (242, 178, 48), (166, 84, 128)
PLASTER, STONE, STONE_LIGHT = (244, 222, 184), (176, 156, 146), (204, 186, 172)
WOOD, WOOD_DARK, WOOD_LIGHT = (176, 116, 70), (118, 72, 50), (210, 154, 98)
LEAF, LEAF_DARK, LEAF_LIGHT = (104, 160, 88), (54, 104, 72), (156, 200, 112)
IRON, COPPER = (78, 70, 86), (212, 122, 74)
GLASS = (255, 226, 160)

#: The garden: the ground, and the x of the finch door.
GROUND, SMALL_DOOR = 480, 812
#: The kitchen: its size, its ceiling and its floor.
KITCHEN, CEILING, FLOOR = (1696, 576), 32, 512
#: How far to the east the pictures, the table and the stove stand.
PICTURES, TABLE, STOVE = 200, 370, 350
#: The shelf that was Garrett's room: left, right and top.
SHELF = (400, 640, 320)
SHELF_STEPS = (("stool", 262, 334, 448), ("drawers", 330, 414, 384))


def T(draw):
    return toon(draw, CONTOUR, COOL, WARM)


def leaf(p, x, y, degrees, length, width, colour):
    q = math.radians(degrees)
    f = lambda a, b: (x+a*math.cos(q)-b*math.sin(q), y+a*math.sin(q)+b*math.cos(q))
    p.fill(path([f(0, 0), f(length*.45, width/2), f(length, 0), f(length*.45, -width/2)], close=True), colour)


def spray(p, x, y, size, colour):
    for turn, k in ((0, 1.), (-54, .76), (54, .76)):
        leaf(p, x, y, turn-90, size*k, size*k*.42, colour)
    p.fill(oval(x, y, size*.13), colour)


def curtain(p, x0, x1, top, bottom, side):
    """One drape. It is full at the top and tied to its side."""
    a, b = (x0, x1) if side > 0 else (x1, x0)
    mid = (top+bottom)/2
    d = f"M {a},{top} L {b},{top} Q {b},{mid-10} {a+(b-a)*.30},{mid+14} Q {a+(b-a)*.62},{bottom-24} {a+(b-a)*.62},{bottom} L {a},{bottom} Z"
    p.shape(d, PLUM, ink=3.2, shade=(4*side, 0), lit=0, dark=PLUM_DARK)
    p.line(path([(a+(b-a)*.02, mid+10), (a+(b-a)*.32, mid+14)]), 5, GOLD)


# The garden.

def house(p):
    """The front of the cottage. The great door is 300 high."""
    left, right, eaves = 500, 1130, 196
    p.shape(poly([(left, eaves), (right, eaves), (right, GROUND), (left, GROUND)]), PLASTER, ink=4.4, shade=(10, 0), lit=0)
    # The foot of the wall: large stones, no two alike.
    x = left
    for i, w in enumerate((86, 62, 94, 70, 0, 80)):
        if w:
            h = 44+(i*7) % 16
            p.shape(box(x+2, GROUND-h, x+w-2, GROUND-1, 9), STONE if i % 2 else STONE_LIGHT, ink=3.2, shade=(5, 5), lit=0)
        x += w or 236
    # The chimney, and the roof with a scalloped edge.
    p.shape(poly([(988, 20), (1052, 20), (1056, 128), (984, 128)]), STONE, ink=4.4, shade=(9, 0), lit=0)
    p.shape(box(978, 12, 1062, 34, 5), STONE_LIGHT, ink=4, shade=(0, 5), lit=0)
    top = [(left-46, eaves+16), (left+70, 58), (left+150, 34), (right-150, 34), (right-70, 58), (right+46, eaves+16)]
    d = f"M {top[0][0]},{top[0][1]} C {left+10},{eaves-40} {left+60},{44} {left+150},34 L {right-150},34 C {right-60},{44} {right-10},{eaves-40} {top[-1][0]},{top[-1][1]} "
    n = 12
    step = (top[-1][0]-top[0][0])/n
    for i in range(n):
        x1 = top[-1][0]-step*(i+1)
        d += f"Q {x1+step/2:.1f},{eaves+46} {x1:.1f},{eaves+16} "

    def rows():
        for y, off in ((84, 0), (124, 36), (164, 0)):
            for i in range(-1, 11):
                x0 = left-46+off+i*72
                p.line(f"M {x0},{y} Q {x0+36},{y+24} {x0+72},{y}", 3, PLUM_DARK)
    p.shape(d+"Z", PLUM, ink=4.6, shade=(0, 14), lit=(4, 6), marks=rows, dark=PLUM_DARK, light=PLUM_LIGHT)
    # The kitchen window, with a deep sill for a pie.
    p.shape(box(556, 262, 716, 372, 8), WOOD_DARK, ink=4, shade=0, lit=0)
    p.fill(box(566, 272, 706, 366), GLASS)
    p.line("M 636,272 L 636,366", 6, WOOD_DARK)
    curtain(p, 566, 626, 272, 366, 1)
    curtain(p, 646, 706, 272, 366, -1)
    p.shape(box(540, 368, 732, 386, 5), LINEN, ink=4, shade=(0, 6), lit=0, dark=LINEN_DARK)


def great_door(p):
    """Her door, and the small one in it. The handle of each is at the height
    of the one who uses it."""
    a, b, top = 776, 1012, 206
    arch = lambda a, b, top, r: f"M {a},{GROUND} L {a},{top+r} Q {a},{top} {a+r},{top} L {b-r},{top} Q {b},{top} {b},{top+r} L {b},{GROUND} Z"
    p.shape(arch(a-20, b+20, top-20, 96), STONE_LIGHT, ink=4.4, shade=(8, 0), lit=0)

    def planks():
        for x in (834, 894, 954):
            p.line(f"M {x},{top} L {x},{GROUND}", 3.4, WOOD_DARK)
        for y in (268, 356):
            p.fill(box(a, y, b, y+15), IRON)
    p.shape(arch(a, b, top, 84), WOOD, ink=4.6, shade=(10, 0), lit=0, marks=planks, dark=WOOD_DARK)
    p.shape(oval(976, 322, 15), GOLD, ink=4, shade=(4, 4), lit=0)
    # A wreath of ferns: her knocker is in the middle of it.
    for i in range(14):
        q = i*360/14
        leaf(p, 894+34*math.cos(math.radians(q)), 312+34*math.sin(math.radians(q)), q+62, 27, 13, LEAF if i % 2 else LEAF_LIGHT)
    for q in (30, 150, 270):
        p.fill(oval(894+35*math.cos(math.radians(q)), 312+35*math.sin(math.radians(q)), 6), PLUM_LIGHT)
    # The finch door: painted blue by its owner, and out of true.
    s, e = SMALL_DOOR-4, SMALL_DOOR+52
    p.shape(f"M {s-8},{GROUND} L {s-7},{GROUND-86} Q {s-5},{GROUND-110} {(s+e)/2},{GROUND-111} Q {e+5},{GROUND-110} {e+7},{GROUND-86} L {e+8},{GROUND} Z", LINEN, ink=3.6, shade=0, lit=0)
    p.shape(f"M {s},{GROUND} L {s},{GROUND-82} Q {s+2},{GROUND-102} {(s+e)/2},{GROUND-103} Q {e-2},{GROUND-102} {e},{GROUND-82} L {e},{GROUND} Z", (62, 92, 156), ink=3.4, shade=(5, 0), lit=0)
    p.shape(oval((s+e)/2, GROUND-76, 10), GLASS, ink=3, shade=0, lit=0)
    p.fill(oval(e-10, GROUND-42, 4), GOLD)


def cabbage(x, w, h):
    """A cabbage that Scout can stand on. Its top is flat enough for that."""
    def draw(p):
        y = GROUND-h
        for side in (-1, 1):
            p.shape(path([(x, GROUND-4), (x+side*w*.40, GROUND-6), (x+side*w*.56, GROUND-h*.34), (x+side*w*.44, GROUND-h*.72), (x+side*w*.18, GROUND-h*.42)], close=True),
                    LEAF_DARK, ink=3.8, shade=0, lit=0)
        p.shape(f"M {x-w*.40},{GROUND-6} C {x-w*.52},{GROUND-h*.6} {x-w*.40},{y} {x-w*.18},{y} L {x+w*.18},{y} C {x+w*.40},{y} {x+w*.52},{GROUND-h*.6} {x+w*.40},{GROUND-6} Z",
                LEAF_LIGHT, ink=4, shade=(9, 4), lit=0, dark=LEAF)
        for k in (-.24, .0, .24):
            p.line(path([(x+k*w*.4, GROUND-8), (x+k*w*.8, GROUND-h*.5), (x+k*w*.9, y+12)]), 3, LEAF)
        p.line(path([(x+w*.06, GROUND-10), (x-w*.20, GROUND-h*.52), (x-w*.34, GROUND-h*.70)]), 3.4)
    return draw


def fence(p):
    """The west end of the garden: her trees and a fence of whole logs."""
    for i, x in enumerate((14, 62, 110, 158)):
        h = 118+(i*13) % 24
        p.shape(f"M {x},{GROUND} L {x},{GROUND-h} Q {x+18},{GROUND-h-16} {x+36},{GROUND-h} L {x+36},{GROUND} Z", WOOD_LIGHT, ink=4, shade=(8, 0), lit=0, dark=WOOD)
    p.shape(box(4, GROUND-84, 206, GROUND-62, 9), WOOD, ink=4, shade=(0, 7), lit=0, dark=WOOD_DARK)


def letter_box(p):
    """For cards. It is full of the ones that she means to send."""
    p.shape(box(1262, 352, 1286, GROUND, 4), WOOD, ink=4, shade=(7, 0), lit=0, dark=WOOD_DARK)
    for x, turn in ((1238, -7), (1262, 5)):
        p.shape(poly([(x, 262+turn), (x+48, 256-turn), (x+52, 300), (x+4, 304)]), LINEN, ink=3, shade=0, lit=0)
    p.shape(f"M 1216,356 L 1216,304 Q 1216,276 1246,276 L 1302,276 Q 1332,276 1332,304 L 1332,356 Z", PLUM, ink=4.4, shade=(8, 8), lit=0, dark=PLUM_DARK)
    p.fill(box(1238, 304, 1310, 312, 4), CONTOUR)
    spray(p, 1274, 344, 19, GOLD)


# The kitchen. The wall is behind everything, and has no contour.

def kitchen(p):
    w, _ = KITCHEN
    p.fill(box(16, CEILING, w-16, FLOOR), (236, 206, 164))
    for x in range(40, w-16, 72):
        for y, off in ((92, 0), (188, 36), (284, 0)):
            if x+off < w-30:
                spray(p, x+off, y, 13, (222, 186, 140))
    p.fill(box(16, 372, w-16, FLOOR), (198, 146, 108))
    for x in range(64, w-16, 64):
        p.fill(box(x, 384, x+4, FLOOR), (172, 120, 90))
    p.fill(box(16, 364, w-16, 384), (150, 98, 72))
    p.fill(box(16, FLOOR-14, w-16, FLOOR), (134, 84, 64))
    for x in (270, 760, 1250):
        p.fill(box(x, CEILING, x+30, CEILING+22), WOOD_DARK)
    p.fill(box(16, CEILING, w-16, CEILING+12), WOOD_DARK)
    # Her front door from within: the great planks, and the light in the small door.
    p.shape(f"M 24,{FLOOR} L 24,250 Q 24,190 84,190 L 196,190 Q 256,190 256,250 L 256,{FLOOR} Z", WOOD, ink=4.4, shade=(-9, 0), lit=0, dark=WOOD_DARK)
    for x in (120, 188):
        p.line(f"M {x},194 L {x},{FLOOR-2}", 3.4, WOOD_DARK)
    for y in (252, 342):
        p.fill(box(27, y, 253, y+14), IRON)
    p.shape(oval(228, 308, 14), GOLD, ink=3.8, shade=(4, 4), lit=0)
    p.shape(f"M 40,{FLOOR} L 40,{FLOOR-80} Q 42,{FLOOR-100} 66,{FLOOR-101} Q 90,{FLOOR-100} 92,{FLOOR-80} L 92,{FLOOR} Z", (62, 92, 156), ink=3.4, shade=(-5, 0), lit=0)
    p.shape(oval(66, FLOOR-74, 10), GLASS, ink=3, shade=0, lit=0)
    p.fill(oval(50, FLOOR-42, 4), GOLD)
    # The marks of his height go up the frame of her door, and stop low.
    for y in (FLOOR-34, FLOOR-52, FLOOR-68, FLOOR-80, FLOOR-86):
        p.line(f"M 262,{y} L 276,{y}", 2.6, WOOD_DARK)


def garrett_shelf(p):
    """His room: a finch's bed, a desk, and the first thing he made."""
    a, b, y = SHELF
    for x in (a+26, b-48):
        p.shape(poly([(x, y+12), (x+20, y+12), (x+20, y+30), (x, y+62)]), WOOD_DARK, ink=3.4, shade=0, lit=0)
    # The bed, made this morning.
    p.shape(box(a+14, y-46, a+24, y, 3), WOOD, ink=3, shade=0, lit=0)
    p.shape(box(a+86, y-30, a+95, y, 3), WOOD, ink=3, shade=0, lit=0)
    p.shape(box(a+22, y-24, a+88, y-8, 4), LINEN, ink=3, shade=(0, 4), lit=0)
    p.shape(path([(a+42, y-26), (a+66, y-29), (a+90, y-25), (a+91, y-9), (a+66, y-6), (a+42, y-9)], close=True), (62, 92, 156), ink=3, shade=(0, 5), lit=0)
    p.shape(oval(a+32, y-29, 9, 6), LINEN, ink=2.6, shade=0, lit=0)
    # The desk with a lamp, a small spanner over it, and a tin robot with one arm.
    p.shape(box(a+126, y-34, a+190, y-27, 2), WOOD_LIGHT, ink=3, shade=0, lit=0)
    for x in (a+130, a+180):
        p.shape(box(x, y-28, x+7, y), WOOD_LIGHT, ink=2.8, shade=0, lit=0)
    p.shape(poly([(a+134, y-52), (a+154, y-52), (a+150, y-64), (a+138, y-64)]), GOLD, ink=2.6, shade=0, lit=0)
    p.line(f"M {a+144},{y-52} L {a+144},{y-34}", 3)
    p.shape(box(a+166, y-52, a+184, y-35, 3), IRON, ink=2.6, shade=0, lit=0)
    p.shape(box(a+168, y-64, a+182, y-52, 3), (156, 160, 176), ink=2.6, shade=0, lit=0)
    p.line(f"M {a+184},{y-46} L {a+192},{y-52}", 3)
    p.shape(box(a+206, y-30, a+226, y, 3), COPPER, ink=2.8, shade=0, lit=0)
    p.shape(box(a-8, y, b+8, y+13, 4), WOOD_LIGHT, ink=4, shade=(0, 5), lit=0, dark=WOOD)


def stool(p):
    _, a, b, y = SHELF_STEPS[0]
    for x in (a+8, b-20):
        p.shape(box(x, y+12, x+12, FLOOR), WOOD_DARK, ink=3.4, shade=0, lit=0)
    p.shape(box(a, y, b, y+17, 7), PLUM, ink=4, shade=(0, 6), lit=0, dark=PLUM_DARK)


def drawers(p):
    _, a, b, y = SHELF_STEPS[1]
    p.shape(box(a, y+8, b, FLOOR, 4), WOOD, ink=4.2, shade=(8, 0), lit=0, dark=WOOD_DARK)
    for k in range(3):
        top = y+20+k*34
        p.shape(box(a+9, top, b-9, top+26, 3), WOOD_LIGHT, ink=3, shade=0, lit=0)
        p.fill(oval((a+b)/2, top+13, 4.4), GOLD)
    # One drawer does not shut: it is full of card and ribbon.
    p.shape(poly([(a+22, y+18), (a+30, y+4), (a+52, y+8), (a+50, y+22)]), LINEN, ink=2.6, shade=0, lit=0)
    p.shape(box(a-5, y, b+5, y+12, 4), WOOD_LIGHT, ink=4, shade=(0, 5), lit=0, dark=WOOD)


def pictures(p):
    """Her son, at each age. The same coat gets a little less too large."""
    for i, (x, y, w, h) in enumerate(((694, 92, 62, 78), (772, 76, 74, 92), (862, 90, 66, 80))):
        x += PICTURES
        p.shape(box(x, y, x+w, y+h, 4), GOLD, ink=3.8, shade=(4, 4), lit=0)
        p.shape(box(x+8, y+8, x+w-8, y+h-8), (180, 208, 216), ink=2.4, shade=0, lit=0)
        c, foot, k = x+w/2, y+h-9, .62+.17*i
        p.shape(path([(c-15*k, foot), (c-14*k, foot-24*k), (c, foot-32*k), (c+14*k, foot-24*k), (c+15*k, foot)], close=False)+" Z", (52, 76, 128), ink=2.4, shade=0, lit=0)
        p.shape(oval(c, foot-41*k, 12*k, 12*k), (150, 96, 74), ink=2.4, shade=0, lit=0)
        p.fill(poly([(c+9*k, foot-44*k), (c+19*k, foot-39*k), (c+9*k, foot-36*k)]), GOLD)
        p.fill(oval(c+4*k, foot-43*k, 2.2), CONTOUR)


def range_(p):
    """The stove, her pot, and the hood. What is in the pot is not said. There is
    no steam in the art."""
    a, b, top = 1046+STOVE, 1300+STOVE, 372
    p.shape(poly([(a+50, 64), (b-50, 64), (b-10, 178), (a+10, 178)]), COPPER, ink=4.4, shade=(12, 0), lit=0)
    p.shape(box(a, 172, b, 192, 5), COPPER, ink=4, shade=(0, 6), lit=0)
    p.shape(box(a+4, top, b-4, FLOOR, 6), IRON, ink=4.6, shade=(10, 0), lit=0)
    p.shape(box(a-8, top-12, b+8, top+10, 6), (110, 100, 118), ink=4.2, shade=(0, 6), lit=0)
    p.shape(box(a+30, top+38, a+140, FLOOR-24, 8), (56, 50, 64), ink=3.6, shade=0, lit=0)
    p.line(f"M {a+44},{top+28} L {a+126},{top+28}", 6, GOLD)
    for i in range(3):
        p.shape(oval(a+176+i*24, top+30, 8), GOLD, ink=3, shade=0, lit=0)
    # The pot: Scout could swim in it.
    p.shape(f"M {a+36},270 L {a+42},340 Q {a+46},360 {a+72},360 L {a+154},360 Q {a+180},360 {a+184},340 L {a+190},270 Z", PLUM, ink=4.6, shade=(12, 6), lit=0, dark=PLUM_DARK)
    p.shape(box(a+26, 258, a+200, 276, 8), PLUM_LIGHT, ink=4, shade=0, lit=0)
    p.line(path([(a+150, 262), (a+178, 214), (a+192, 190+22)]), 13, CONTOUR)
    p.line(path([(a+150, 262), (a+178, 214), (a+192, 190+22)]), 7, WOOD_LIGHT)
    spray(p, a+113, 338, 30, GOLD)


def table(p):
    """Where she draws her cards. The brush is the size of a broom."""
    a, b, top = 700+TABLE, 1000+TABLE, 416
    for x in (a+22, b-46):
        p.shape(box(x, top+16, x+24, FLOOR, 4), WOOD_DARK, ink=4, shade=0, lit=0)
    p.shape(f"M {a+4},{top+10} L {b-4},{top+10} L {b-10},{top+40} "+" ".join(f"Q {b-10-(i+.5)*(b-a-20)/8:.1f},{top+56} {b-10-(i+1)*(b-a-20)/8:.1f},{top+40}" for i in range(8))+" Z", LINEN, ink=4, shade=(0, 6), lit=0, dark=LINEN_DARK)
    for x in (a+60, (a+b)/2, b-60):
        spray(p, x, top+38, 17, MAUVE)
    p.shape(box(a-8, top, b+8, top+16, 6), LINEN, ink=4.2, shade=(0, 5), lit=0, dark=LINEN_DARK)
    # The card with a boat on it, a jar of brushes, and a peanut butter sandwich
    # that is cut for a small guest.
    p.shape(poly([(a+52, top), (a+60, top-52), (a+134, top-52), (a+126, top)]), (255, 250, 238), ink=3.4, shade=0, lit=0)
    p.fill(poly([(a+74, top-17), (a+112, top-17), (a+105, top-8), (a+80, top-8)]), PLUM)
    p.fill(poly([(a+93, top-44), (a+93, top-20), (a+110, top-20)]), GOLD)
    for x, y in ((a+184, top-66), (a+194, top-76), (a+204, top-62)):
        p.line(f"M {a+194},{top-20} L {x},{y}", 7, CONTOUR)
        p.line(f"M {a+194},{top-20} L {x},{y}", 3.4, WOOD_LIGHT)
    p.shape(poly([(a+180, top-34), (a+208, top-34), (a+205, top), (a+183, top)]), (62, 92, 156), ink=3.4, shade=(4, 0), lit=0)
    p.shape(oval(a+262, top-5, 30, 6), LINEN, ink=3, shade=0, lit=0)
    for x, turn in ((a+240, 1), (a+284, -1)):
        half = lambda y, h: poly([(x, y), (x+turn*36, y), (x+turn*30, y-h), (x+turn*3, y-h)])
        p.shape(half(top-7, 9), (238, 206, 150), ink=2.6, shade=0, lit=0)
        p.fill(poly([(x-turn*1, top-20), (x+turn*35, top-20), (x+turn*34, top-14), (x+turn*28, top-12), (x+turn*20, top-15), (x+turn*8, top-12), (x, top-14)]), (164, 98, 46))
        p.shape(half(top-19, 9), (238, 206, 150), ink=2.6, shade=0, lit=0)


#: The tops of the cabbages: the x of the middle, the width and the height.
CABBAGES = ((262, 104, 64), (372, 118, 64), (474, 96, 112))
SCENERY = {"traits": ("scenery",)}
PIECES: Dict[str, Piece] = {
    "jean_house_front": Piece.foreground((444, 4, 1186, 482), T(house)),
    "jean_house_door": Piece.foreground((748, 180, 1040, 482), T(great_door)),
    "jean_garden_fence": Piece((0, 326, 212, 482), T(fence)),
    **{f"jean_garden_cabbage_{i}": Piece((x-2*round(w*.31), GROUND-h-4, x+2*round(w*.31), 482), T(cabbage(x, w, h))) for i, (x, w, h) in enumerate(CABBAGES)},
    "jean_garden_letter_box": Piece((1208, 246, 1340, 482), T(letter_box)),
    "jean_kitchen_room": Piece.foreground((16, CEILING, KITCHEN[0]-16, FLOOR), T(kitchen)),
    "jean_kitchen_stool": Piece((256, 442, 340, FLOOR+2), T(stool)),
    "jean_kitchen_drawers": Piece((320, 374, 424, FLOOR+2), T(drawers)),
    "jean_kitchen_shelf": Piece((384, 248, 656, 390), T(garrett_shelf)),
    "jean_kitchen_pictures": Piece((688+PICTURES, 70, 934+PICTURES, 176), T(pictures)),
    "jean_kitchen_range": Piece((1032+STOVE, 58, 1314+STOVE, FLOOR+2), T(range_)),
    "jean_kitchen_table": Piece((686+TABLE, 334, 1014+TABLE, FLOOR+2), T(table)),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
