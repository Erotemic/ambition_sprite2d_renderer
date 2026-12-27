"""The cottage of Jean, Garrett's mother, in the Dinosaur dimension: her
garden (`primeval_jeans_garden`), her kitchen (`primeval_jeans_house`), her
parlour (`primeval_jeans_parlour`) and her bedroom (`primeval_jeans_bedroom`).

All of it is the size of a sauropod, except what was Garrett's: a finch-sized
door cut in her great front door, and his old bed and desk on a shelf. The
colours are those of her clothes (`targets/characters/jean.py`).

It is drawn with the cartoon pen, and each piece is in the coordinates of its
room. The rooms are written by `game/ambition_map_assets/ambition_content/
generators/primeval_jean/make_specs.py`, which has the same numbers. The wall
of a room has no contour, so that what stands before it is seen first.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Dict

import numpy as np
from PIL import Image

from ._district_props import DoorLeaf, Piece, targets
from ._furniture import PLANT_BOX, broadleaf_plant, fitted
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
KITCHEN, CEILING, FLOOR = (2112, 576), 32, 512
#: The two rooms past it, and the height of the arches: she walks through them.
ROOM, ARCH = 1600, 112
#: How far to the east the pictures, the table and the stove stand. The pictures
#: hang over the table, where her head does not cover them.
PICTURES, TABLE, STOVE = 370, 370, 350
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
    # The pie.
    p.shape("M 594,346 Q 598,322 636,320 Q 674,322 678,346 Z", (222, 160, 88), ink=3.6, shade=(0, 5), lit=0)
    for x in (618, 636, 654):
        p.line(f"M {x-4},340 L {x+4},329", 3.4, PLUM_DARK)
    p.shape(poly([(588, 346), (684, 346), (672, 367), (600, 367)]), (156, 164, 180), ink=3.6, shade=(6, 0), lit=0)


#: Half the width of the finch door, its height, and how round its top is.
FINCH_HALF, FINCH_TOP, FINCH_ROUND = 28, 106, 28
BLUE, BLUE_DARK, BLUE_LIGHT = (62, 92, 156), (42, 62, 116), (98, 134, 196)


def finch_leaf(x, floor, hinge):
    return (DoorLeaf((x-FINCH_HALF, floor-FINCH_TOP, x+FINCH_HALF, floor-4), round_top=FINCH_ROUND, hinge=hinge, dark=(74, 50, 52), glow=(248, 196, 120)),)


def finch_door(p, x, floor, side):
    """The finch's own door, `side` 1 with its hinge to the west: a frame of
    pale wood with a peg in each joint, a sill worn in its middle, and three
    boards that he painted blue. His window is round, and his step is swept."""
    a, b, top, r = x-FINCH_HALF, x+FINCH_HALF, floor-FINCH_TOP, FINCH_ROUND
    arch = lambda g, foot: f"M {a-g},{foot} L {a-g},{top+r} A {r+g},{r+g} 0 0 1 {b+g},{top+r} L {b+g},{foot} Z"
    p.shape(arch(9, floor), LINEN, ink=3.4, shade=(3, 0), lit=0, dark=LINEN_DARK)
    for px, py in ((a-5, floor-14), (b+5, floor-14), (a-5, top+r), (b+5, top+r)):
        p.fill(oval(px, py, 1.7), WOOD_DARK)

    def boards():
        for bx in (x-9.5, x+9.5):
            p.line(f"M {bx},{top-2} L {bx},{floor}", 2.6, BLUE_DARK)
        for bx in (a+4, x-6, x+13):
            p.line(f"M {bx},{top+30} L {bx},{floor-8}", 1.5, BLUE_LIGHT)
        # The strap hinges, with a leaf cut at the end of each.
        h = a if side > 0 else b
        for y in (floor-26, floor-60):
            p.line(f"M {h},{y} L {h+side*30},{y}", 5.4, IRON)
            leaf(p, h+side*28, y, 0 if side > 0 else 180, 13, 8, IRON)
            p.fill(oval(h+side*7, y, 1.5), GOLD)
    p.shape(arch(0, floor-3), BLUE, ink=3.2, shade=(4*side, 0), lit=0, marks=boards, dark=BLUE_DARK)
    p.shape(oval(x, top+29, 11.5), GOLD, ink=2.8, shade=(2, 2), lit=0)
    p.fill(oval(x, top+29, 8), GLASS)
    p.line(f"M {x},{top+21} L {x},{top+37} M {x-8},{top+29} L {x+8},{top+29}", 2.2, GOLD)
    k = x+side*19
    p.shape(oval(k, floor-43, 4.2), GOLD, ink=2.4, shade=(1, 1), lit=0)
    # The sill.
    p.shape(box(a-12, floor-6, b+12, floor, 2), STONE_LIGHT, ink=2.8, shade=(0, 2), lit=0)


def finch_door_inside(p):
    finch_door(p, 66, FLOOR, -1)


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
    finch_door(p, SMALL_DOOR+24, GROUND, 1)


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

def walls(p, w, paper, sprig_colour, panel, west=False, east=False):
    """The wall of a room, and its arches to the rooms beside it."""
    p.fill(box(0, CEILING, w, FLOOR), paper)
    for x in range(40, w-16, 72):
        for y, off in ((92, 0), (188, 36), (284, 0)):
            if x+off < w-30:
                spray(p, x+off, y, 13, sprig_colour)
    p.fill(box(0, 372, w, FLOOR), panel)
    for x in range(64, w-16, 64):
        p.fill(box(x, 384, x+4, FLOOR), blend(panel, (90, 40, 50), .22))
    rail = blend(panel, (90, 40, 50), .42)
    p.fill(box(0, 364, w, 384), rail)
    p.fill(box(0, FLOOR-14, w, FLOOR), blend(panel, (70, 30, 46), .5))
    for x in range(270, w-60, 490):
        p.fill(box(x, CEILING, x+30, CEILING+22), WOOD_DARK)
    p.fill(box(0, CEILING, w, CEILING+12), WOOD_DARK)
    for there, x, side in ((west, 0, 1), (east, w, -1)):
        if there:
            # A stone jamb, as large as her front door's.
            p.shape(poly([(x, ARCH-26), (x+side*54, ARCH-26), (x+side*54, FLOOR), (x+side*26, FLOOR), (x+side*26, ARCH), (x, ARCH)]), STONE_LIGHT, ink=4.2, shade=(5*side, 0), lit=0)
            for y in (196, 290, 392):
                p.line(f"M {x+side*28},{y} L {x+side*52},{y}", 3, STONE)


def with_window(wall, x, y, w, h):
    """The `Piece.draw` of a room's wall with a wide window in it. The glass is
    cut out of the wall: the jungle stands behind the room (its `backdrop`)."""
    def draw(p):
        wall(p)
        p.shape(box(x-12, y-12, x+w+12, y+h+12, 8), WOOD_DARK, ink=4.2, shade=0, lit=0)
        p.line(box(x, y, x+w, y+h), 5)
        p.cut(box(x, y, x+w, y+h))
        hangings(p, x, y, w, h)
    return T(draw)


def hangings(p, x, y, w, h):
    """A glint on the glass, the bar, the sill, and her curtains."""
    for left, wide in ((.60, .05), (.68, .02)):
        p.fill(poly([(x+w*left, y), (x+w*(left+wide), y), (x+w*(left+wide-.16), y+h), (x+w*(left-.16), y+h)]), LINEN, .22)
    p.line(f"M {x+w/2},{y} L {x+w/2},{y+h}", 11)
    p.line(f"M {x+w/2},{y} L {x+w/2},{y+h}", 6, WOOD_DARK)
    curtain(p, x-4, x+w*.42, y-6, y+h+6, 1)
    curtain(p, x+w*.58, x+w+4, y-6, y+h+6, -1)
    p.shape(box(x-30, y-24, x+w+30, y-12, 6), GOLD, ink=3.4, shade=0, lit=0)
    p.shape(box(x-24, y+h+8, x+w+24, y+h+24, 5), LINEN, ink=4, shade=(0, 5), lit=0, dark=LINEN_DARK)


def kitchen(p):
    walls(p, KITCHEN[0], (236, 206, 164), (222, 186, 140), (198, 146, 108), east=True)
    # Her front door from within: the great planks. The small door is its own
    # piece (`jean_finch_door`).
    p.shape(f"M 24,{FLOOR} L 24,250 Q 24,190 84,190 L 196,190 Q 256,190 256,250 L 256,{FLOOR} Z", WOOD, ink=4.4, shade=(-9, 0), lit=0, dark=WOOD_DARK)
    for x in (120, 188):
        p.line(f"M {x},194 L {x},{FLOOR-2}", 3.4, WOOD_DARK)
    for y in (252, 342):
        p.fill(box(27, y, 253, y+14), IRON)
    p.shape(oval(228, 308, 14), GOLD, ink=3.8, shade=(4, 4), lit=0)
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


#: Garrett's portrait inside its frame: x0, y0, x1, y1.
PORTRAIT = (772+PICTURES, 98, 870+PICTURES, 210)


def frame(p, x0, y0, x1, y1, rail, mat):
    """A gilt frame with a mat. The picture goes inside the mat."""
    p.shape(box(x0-rail, y0-rail, x1+rail, y1+rail, 5), GOLD, ink=4, shade=(5, 5), lit=0)
    p.shape(box(x0, y0, x1, y1, 2), mat, ink=2.6, shade=0, lit=0)


def pictures(p):
    """The wall of her son: his portrait, a leaf he pressed for her, and a
    drawing he made when he was small, of a robot and of her."""
    q = PICTURES
    # The leaf, on its cord.
    p.line(path([(692+q+14, 128), (692+q+29, 112), (692+q+44, 128)], close=False), 2.6, WOOD_DARK)
    frame(p, 698+q, 134, 740+q, 190, 6, LINEN)
    p.line(f"M {719+q},184 L {719+q},146", 2.6, LEAF_DARK)
    for k in range(4):
        for side in (-1, 1):
            leaf(p, 719+q, 176-k*9, -90+side*58, 16-2.4*k, 6.5, LEAF if side < 0 else LEAF_DARK)
    leaf(p, 719+q, 148, -90, 10, 6, LEAF)
    # The great frame: a leaf crest at the top, and a plum mat.
    x0, y0, x1, y1 = PORTRAIT
    frame(p, x0-7, y0-7, x1+7, y1+7, 9, PLUM)
    p.shape(box(x0, y0, x1, y1), (164, 200, 206), ink=2.6, shade=0, lit=0)
    p.fill(oval((x0+x1)/2, y0+46, 42, 40), (198, 222, 218))
    for turn, k in ((-62, .8), (62, .8), (0, 1.)):
        c, w = (x0+x1)/2, 21*k
        a = math.radians(turn-90)
        tip = (c+w*math.cos(a), y0-12+w*math.sin(a))
        nx, ny = -math.sin(a)*w*.3, math.cos(a)*w*.3
        m = ((c+tip[0])/2, (y0-12+tip[1])/2)
        p.shape(path([(c, y0-10), (m[0]+nx, m[1]+ny), tip, (m[0]-nx, m[1]-ny)], close=True), GOLD, ink=3, shade=0, lit=0)
    # The drawing, pinned at one corner and a little crooked.
    q += 14
    p.shape(poly([(882+q, 124), (930+q, 119), (934+q, 178), (886+q, 183)]), (255, 250, 238), ink=3, shade=0, lit=0)
    blue, red = (70, 110, 180), (200, 74, 70)
    p.line(f"M {889+q},173 Q {908+q},169 {928+q},170", 2.4, LEAF)
    p.line(box(891+q, 153, 901+q, 164), 2.2, blue)
    p.line(box(892+q, 143, 900+q, 151), 2.2, blue)
    p.line(f"M {896+q},143 L {897+q},137 M {893+q},164 L {893+q},171 M {899+q},164 L {899+q},171 M {901+q},157 L {906+q},154", 2.2, blue)
    p.line(f"M {907+q},150 L {911+q},135 L {907+q},133 M {911+q},136 Q {912+q},152 {920+q},153 Q {926+q},155 {930+q},166 M {913+q},154 L {913+q},170 M {921+q},155 L {921+q},170", 2.4, red)
    p.fill(oval(906+q, 124, 3.6), PLUM)


def garrett():
    """Garrett as he is now, head and shoulders. The picture is drawn from his
    own character at each publish, so publish this prop again when his art
    changes."""
    import yaml

    from ...chargen.body import build
    from ...chargen.face import face_channels
    from ...chargen.geometry import VIEW_BY_KEY
    from ...chargen.rig import CELL_W, GROUND as SOLE, UNIT
    from ...chargen.sheets import render_view
    from ...chargen.spec import CharacterSpec

    data = yaml.safe_load((Path(__file__).parents[2] / "data/townsfolk/dennis_finch.chargen.yaml").read_text())
    data.pop("game", None)
    spec, view, px = CharacterSpec.from_dict(data), VIEW_BY_KEY["front_3q"], 14.0
    fig = build(spec)
    image = render_view(spec, view, px, state=face_channels("happy"))
    k = px / UNIT
    x = (CELL_W/2 + view.project(fig.joints["neck"])[0]*UNIT)*k
    top = (SOLE + (fig.crown - .22*fig.hh)*UNIT)*k
    height = 1.95*fig.hh*UNIT*k
    width = height*(PORTRAIT[2]-PORTRAIT[0])/(PORTRAIT[3]-PORTRAIT[1])
    return image.crop((round(x-width*.47), round(top), round(x+width*.53), round(top+height)))


def paste(c, picture, rect):
    """Put `picture(size)`, an image, inside the line of a mat."""
    x0, y0, x1, y1 = (v+d for v, d in zip(rect, (1.4, 1.4, -1.4, -1.4)))
    a, b = round((x0-c.o[0])*c.k), round((y0-c.o[1])*c.k)
    size = (round((x1-x0)*c.k), round((y1-y0)*c.k))
    data = np.zeros((c.H, c.W, 4), np.float32)
    data[b:b+size[1], a:a+size[0]] = np.asarray(picture(size), np.float32)
    c.paint(data[..., 3]/255., data[..., :3])


def draw_pictures(c, kit):
    """The wall, then the portrait inside its mat."""
    T(pictures)(c, kit)
    paste(c, lambda size: garrett().resize(size, Image.LANCZOS), PORTRAIT)


#: The picture of Jem and Dill inside its frame, over the machines.
ROBOTS = (214, 118, 352, 226)
#: The nail beside it. It is for a picture of Scout, which she does not have yet.
NAIL = (470, 84)


def robots_wall(p):
    x0, y0, x1, y1 = ROBOTS
    p.line(path([(x0+44, y0-14), ((x0+x1)/2, y0-34), (x1-44, y0-14)], close=False), 2.6, WOOD_DARK)
    p.fill(oval((x0+x1)/2, y0-34, 3.6), IRON)
    frame(p, x0-6, y0-6, x1+6, y1+6, 8, LINEN)
    p.shape(box(x0, y0, x1, y1), (178, 208, 208), ink=2.6, shade=0, lit=0)
    p.fill(f"M {x0+1.4},{y1-44} Q {x0+50},{y1-66} {x1-1.4},{y1-40} L {x1-1.4},{y1-1.4} L {x0+1.4},{y1-1.4} Z", (150, 186, 138))
    p.fill(oval(*NAIL, 3.6), IRON)


def draw_robots(c, kit):
    """Garrett sent her a picture of Jem and Dill. It is drawn from the two
    characters at each publish: publish it again when their art changes."""
    from ..characters import dill, jem
    from ..characters._garrett_robots import group

    T(robots_wall)(c, kit)
    x0, y0, x1, y1 = ROBOTS
    height = 134.
    width = height*(x1-x0)/(y1-y0)
    paste(c, lambda size: group([(dill.ROBOT, "talk_happy", 12, -30.), (jem.ROBOT, "talk_happy", 12, 36.)], (-width/2, -140., width, height), size), ROBOTS)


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


def dresser(p):
    """Her plates, by the arch. The small set is on the low shelf."""
    a, b, top = 1740, 1930, 168
    p.shape(box(a, top, b, FLOOR, 6), WOOD, ink=4.4, shade=(9, 0), lit=0, dark=WOOD_DARK)
    p.shape(box(a-9, top-14, b+9, top+4, 6), WOOD_LIGHT, ink=4, shade=(0, 5), lit=0, dark=WOOD)
    for y, r in ((190, 27), (262, 27), (334, 13)):
        p.fill(box(a+12, y-6, b-12, y+60), WOOD_DARK)
        n = 3 if r > 20 else 5
        for i in range(n):
            x = a+12+(b-a-24)*(i+.5)/n
            p.shape(oval(x, y+56-r, r-2), LINEN, ink=3, shade=0, lit=0)
            p.line(oval(x, y+56-r, (r-2)*.62), 2.4, PLUM_LIGHT)
        p.shape(box(a+6, y+56, b-6, y+66, 3), WOOD_LIGHT, ink=3, shade=0, lit=0)
    for x in (a+14, (a+b)/2+4):
        p.shape(box(x, 416, x+(b-a)/2-18, FLOOR-14, 4), WOOD_LIGHT, ink=3.4, shade=0, lit=0)
    for x in ((a+b)/2-14, (a+b)/2+14):
        p.fill(oval(x, 454, 4.6), GOLD)


# The parlour: what Garrett sent her. She does not know what any of it does.

def parlour(p):
    walls(p, ROOM, (214, 206, 176), (196, 184, 148), (150, 118, 104), west=True, east=True)
    p.fill(oval(800, FLOOR-3, 420, 9), PLUM_LIGHT)
    p.fill(oval(800, FLOOR-3, 380, 6), PLUM)


def doily(p, x, y, w):
    p.shape(f"M {x-w/2},{y} L {x+w/2},{y} "+" ".join(f"Q {x+w/2-(i+.5)*w/5:.1f},{y+18} {x+w/2-(i+1)*w/5:.1f},{y+7}" for i in range(5))+" Z", LINEN, ink=2.8, shade=0, lit=0)


def regulator(p):
    """A machine from the Administration's gates. It is where the fern goes."""
    a, b, top = 206, 306, 448
    p.shape(box(a, top, b, FLOOR, 7), (112, 132, 150), ink=4.2, shade=(8, 0), lit=0)
    p.shape(oval(a+30, top+34, 17), LINEN, ink=3.2, shade=0, lit=0)
    p.line(f"M {a+30},{top+34} L {a+41},{top+24}", 3, PLUM)
    for i in range(3):
        p.shape(oval(a+62+i*14, top+28, 4.4), GOLD if i % 2 else PLUM_LIGHT, ink=2.4, shade=0, lit=0)
    p.line(f"M {a+58},{top+46} L {b-10},{top+46}", 4, IRON)
    doily(p, (a+b)/2, top, 92)


def engine(p):
    """A tall one with coils. She hangs her second-best shawl on it."""
    a, b, top = 322, 418, 384
    p.shape(box(a, top, b, FLOOR, 7), (128, 118, 146), ink=4.2, shade=(8, 0), lit=0)
    for y in range(top+58, FLOOR-14, 15):
        p.line(f"M {a+14},{y} L {b-14},{y}", 7, COPPER)
    p.shape(runs_shawl(a, b, top), PLUM, ink=4, shade=(5, 0), lit=0, dark=PLUM_DARK)
    p.line(path([(a-7, top+34), ((a+b)/2, top+42), (b+7, top+34)]), 5, GOLD)


def runs_shawl(a, b, top):
    return f"M {a-5},{top-4} L {b+5},{top-4} L {b+9},{top+38} Q {(a+b)/2},{top+54} {a-9},{top+38} Z"


def fern(p):
    """Her plant, in a brass funnel that was part of something."""
    broadleaf_plant(p, GOLD, blend(GOLD, WOOD_DARK, .5), LINEN, PLUM)


def cabinet(p):
    """The things that go on a shelf, each on its own cloth."""
    a, b, top = 434, 574, 320
    p.shape(box(a, top, b, FLOOR, 5), WOOD, ink=4.4, shade=(9, 0), lit=0, dark=WOOD_DARK)
    for y in (340, 424):
        p.fill(box(a+12, y, b-12, y+70), WOOD_DARK)
    # A toaster with three legs, a globe with two poles too many, and a very good spanner.
    p.shape(box(a+22, 370, a+58, 398, 7), (170, 176, 190), ink=3, shade=0, lit=0)
    for x in (a+26, a+40, a+53):
        p.line(f"M {x},398 L {x},408", 3.4)
    p.shape(oval(a+98, 384, 20), (122, 176, 188), ink=3, shade=0, lit=0)
    p.line(f"M {a+80},{370} L {a+116},{398} M {a+80},{398} L {a+116},{370}", 3)
    p.line(f"M {a+34},{482} L {a+100},{440}", 14, CONTOUR)
    p.line(f"M {a+34},{482} L {a+100},{440}", 8, (170, 176, 190))
    p.shape(oval(a+102, 438, 12), (170, 176, 190), ink=3, shade=0, lit=0)
    for y in (408, 492):
        p.shape(box(a+8, y, b-8, y+10, 3), LINEN, ink=2.8, shade=0, lit=0)
    p.shape(box(a-7, top, b+7, top+13, 5), WOOD_LIGHT, ink=4, shade=(0, 5), lit=0, dark=WOOD)


def sofa(p):
    """It has no back, for a tail."""
    a, b, top = 1010, 1440, 420
    p.shape(box(a+10, top+34, b-10, FLOOR-8, 12), PLUM_DARK, ink=4.6, shade=0, lit=0)
    for i in range(3):
        x = a+12+i*136
        p.shape(box(x, top, x+136, top+52, 20), PLUM, ink=4.4, shade=(6, 8), lit=0, dark=PLUM_DARK)
        spray(p, x+68, top+38, 19, GOLD)
    p.shape(path([(a-6, top-8), (a+34, top-30), (a+58, top+6), (a+48, top+40), (a+6, top+44), (a-12, top+20)], close=True), LINEN, ink=4, shade=(5, 6), lit=0, dark=LINEN_DARK)
    for x in (a+40, b-64):
        p.shape(box(x, FLOOR-14, x+24, FLOOR), WOOD_DARK, ink=3.4, shade=0, lit=0)


# The bedroom.

def bedroom(p):
    walls(p, ROOM, (196, 184, 208), (178, 162, 194), (134, 108, 130), west=True)
    p.fill(oval(640, FLOOR-3, 250, 8), LINEN_DARK)
    p.fill(oval(640, FLOOR-3, 214, 5), LINEN)


def pegs(p):
    """Her other headscarves."""
    p.shape(box(120, 150, 296, 166, 5), WOOD, ink=3.8, shade=(0, 4), lit=0, dark=WOOD_DARK)
    for x, c, d in ((146, (62, 92, 156), (40, 62, 116)), (206, GOLD, (196, 124, 36)), (266, LEAF, LEAF_DARK)):
        p.shape(path([(x-15, 172), (x+15, 172), (x+23, 236), (x+13, 280), (x, 262), (x-15, 284), (x-22, 232)], close=True), c, ink=3.8, shade=(5, 0), lit=0, dark=d)
        for y in (202, 234):
            p.fill(oval(x-3, y, 4.4), LINEN)
        p.shape(oval(x, 168, 7), GOLD, ink=3, shade=0, lit=0)


def wardrobe(p):
    a, b, top = 1370, 1560, 92
    p.shape(box(a, top, b, FLOOR, 8), WOOD, ink=4.6, shade=(10, 0), lit=0, dark=WOOD_DARK)
    p.shape(f"M {a-10},{top+8} Q {(a+b)/2},{top-46} {b+10},{top+8} Z", WOOD_LIGHT, ink=4.4, shade=(0, 5), lit=0, dark=WOOD)
    for x in (a+14, (a+b)/2+5):
        p.shape(box(x, top+28, x+(b-a)/2-19, FLOOR-24, 8), WOOD_LIGHT, ink=3.8, shade=0, lit=0)
        spray(p, x+(b-a)/4-9, top+170, 26, WOOD)
    for x in ((a+b)/2-12, (a+b)/2+12):
        p.fill(oval(x, 330, 5.4), GOLD)
    # The hem of an apron, shut in the door.
    p.shape(poly([(a+88, 440), (a+104, 440), (a+110, 474), (a+84, 470)]), LINEN, ink=2.8, shade=0, lit=0)


#: The bed: a low one. She lies along it with her head to the west, and
#: the pillow heap is under her chin.
BED = (850, 1290, 470)
PILLOW, MIDDLE = (884, 264), (1016, FLOOR)


def bed(p):
    a, b, top = BED
    p.shape(box(b-6, 366, b+22, FLOOR, 9), WOOD, ink=4.4, shade=(7, 0), lit=0, dark=WOOD_DARK)
    p.shape(box(a-8, top+20, b+8, FLOOR-4, 6), WOOD, ink=4.4, shade=(0, 5), lit=0, dark=WOOD_DARK)
    p.shape(box(a, top-6, b, top+26, 14), LINEN, ink=4.2, shade=(0, 7), lit=0, dark=LINEN_DARK)
    d = f"M {a+130},{top-10} L {b-4},{top-10} L {b+4},{top+34} "+" ".join(f"Q {b+4-(i+.5)*(b-a-126)/7:.1f},{top+48} {b+4-(i+1)*(b-a-126)/7:.1f},{top+34}" for i in range(7))+" Z"
    p.shape(d, PLUM, ink=4.4, shade=(0, 8), lit=0, dark=PLUM_DARK)
    for i in range(6):
        spray(p, a+164+i*48, top+26, 17, GOLD)
    # Five pillows, because of the neck.
    rose = (236, 196, 206), (206, 156, 176)
    for x, y, w, c, dark in ((a+44, 446, 156, LINEN, LINEN_DARK), (a+32, 412, 140, *rose), (a+38, 378, 132, LINEN, LINEN_DARK), (a+26, 345, 122, *rose), (a+20, 314, 116, LINEN, LINEN_DARK)):
        p.shape(path([(x-w/2, y+4), (x-w*.40, y-19), (x, y-15), (x+w*.40, y-19), (x+w/2, y+4), (x+w*.41, y+21), (x, y+17), (x-w*.41, y+21)], close=True), c, ink=4, shade=(5, 6), lit=0, dark=dark)


def bedside(p):
    """A lamp, her son at his graduation, and half of an eggshell under glass."""
    a, b, top = 624, 746, 404
    p.shape(box(a, top+8, b, FLOOR, 5), WOOD, ink=4.2, shade=(8, 0), lit=0, dark=WOOD_DARK)
    p.shape(box(a+12, top+26, b-12, top+62, 4), WOOD_LIGHT, ink=3.2, shade=0, lit=0)
    p.fill(oval((a+b)/2, top+44, 4.6), GOLD)
    p.shape(box(a-7, top, b+7, top+13, 5), WOOD_LIGHT, ink=4, shade=(0, 5), lit=0, dark=WOOD)
    p.line(f"M {a+22},{top} L {a+22},{top-46}", 7, CONTOUR)
    p.shape(poly([(a-2, top-46), (a+46, top-46), (a+35, top-84), (a+9, top-84)]), (255, 214, 150), ink=3.8, shade=(5, 0), lit=0)
    # The dome.
    x = a+92
    p.shape(f"M {x-24},{top-6} L {x-24},{top-38} Q {x-24},{top-64} {x},{top-64} Q {x+24},{top-64} {x+24},{top-38} L {x+24},{top-6} Z", (214, 232, 232), ink=3.4, shade=0, lit=0)
    p.shape(f"M {x-14},{top-28} L {x-7},{top-22} L {x-1},{top-30} L {x+6},{top-22} L {x+14},{top-29} Q {x+15},{top-7} {x},{top-7} Q {x-15},{top-7} {x-14},{top-28} Z", (150, 190, 206), ink=2.8, shade=0, lit=0)
    p.shape(box(x-30, top-7, x+30, top+1, 3), WOOD_DARK, ink=3, shade=0, lit=0)


def slippers(p):
    """Two pairs."""
    for x in (548, 600, 664, 716):
        x -= 110
        p.shape(f"M {x-22},{FLOOR-1} Q {x-27},{FLOOR-22} {x-6},{FLOOR-23} L {x+18},{FLOOR-13} Q {x+25},{FLOOR-7} {x+21},{FLOOR-1} Z", (62, 92, 156), ink=3.6, shade=(3, 0), lit=0)
        p.shape(oval(x-9, FLOOR-21, 9, 6), LINEN, ink=2.8, shade=0, lit=0)


def wing(p):
    """The west part of the cottage, lower than the front: her bedroom."""
    left, eaves = -96, 262
    p.shape(poly([(left, eaves), (540, eaves), (540, GROUND), (left, GROUND)]), PLASTER, ink=4.4, shade=(10, 0), lit=0)
    x = left
    for i, w in enumerate((92, 70, 84, 96, 66, 88, 78)):
        h = 42+(i*9) % 17
        p.shape(box(x+2, GROUND-h, x+w-2, GROUND-1, 9), STONE_LIGHT if i % 2 else STONE, ink=3.2, shade=(5, 5), lit=0)
        x += w
    n, a, b = 11, left-46, 548
    step = (b-a)/n
    d = f"M {a},{eaves+16} C {left+6},{eaves-34} {left+40},{120} {left+120},112 L 548,112 L {b},{eaves+16} "+" ".join(f"Q {b-(i+.5)*step:.1f},{eaves+44} {b-(i+1)*step:.1f},{eaves+16}" for i in range(n))+" Z"

    def rows():
        for y, off in ((158, 0), (198, 34), (236, 0)):
            for i in range(-1, 10):
                x0 = a+off+i*68
                p.line(f"M {x0},{y} Q {x0+34},{y+23} {x0+68},{y}", 3, PLUM_DARK)
    p.shape(d, PLUM, ink=4.6, shade=(0, 13), lit=(4, 6), marks=rows, dark=PLUM_DARK, light=PLUM_LIGHT)
    for x in (0, 210):
        p.shape(oval(x+66, 352, 50), WOOD_DARK, ink=4.2, shade=0, lit=0)
        p.fill(oval(x+66, 352, 40), GLASS)
        p.line(f"M {x+26},352 L {x+106},352 M {x+66},312 L {x+66},392", 6, WOOD_DARK)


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
    "jean_house_wing": Piece.foreground((-148, 104, 552, 482), T(wing)),
    "jean_house_front": Piece.foreground((444, 4, 1186, 482), T(house)),
    "jean_house_door": Piece.foreground((748, 180, 1040, 482), T(great_door), leaves=finch_leaf(SMALL_DOOR+24, GROUND, "left")),
    "jean_garden_fence": Piece((0, 326, 212, 482), T(fence)),
    **{f"jean_garden_cabbage_{i}": Piece((x-2*round(w*.31), GROUND-h-4, x+2*round(w*.31), 482), T(cabbage(x, w, h))) for i, (x, w, h) in enumerate(CABBAGES)},
    "jean_garden_letter_box": Piece((1208, 246, 1340, 482), T(letter_box)),
    # The page of a sheet is 4096 wide.
    "jean_kitchen_room": Piece((0, CEILING, KITCHEN[0], FLOOR), T(kitchen), px=1.875),
    "jean_finch_door": Piece.foreground((24, 392, 108, FLOOR+2), T(finch_door_inside), leaves=finch_leaf(66, FLOOR, "right")),
    "jean_kitchen_stool": Piece((256, 442, 340, FLOOR+2), T(stool), contacts=(("seat", (298, 447)),)),
    "jean_kitchen_drawers": Piece((320, 374, 424, FLOOR+2), T(drawers)),
    "jean_kitchen_shelf": Piece((384, 248, 656, 390), T(garrett_shelf)),
    "jean_kitchen_pictures": Piece((688+PICTURES, 60, 956+PICTURES, 232), draw_pictures),
    "jean_kitchen_range": Piece((1032+STOVE, 58, 1314+STOVE, FLOOR+2), T(range_)),
    "jean_kitchen_table": Piece((686+TABLE, 334, 1014+TABLE, FLOOR+2), T(table)),
    "jean_kitchen_dresser": Piece((1724, 148, 1946, FLOOR+2), T(dresser)),
    "jean_parlour_room": Piece.foreground((0, CEILING, ROOM, FLOOR), with_window(parlour, 640, 132, 330, 170)),
    "jean_parlour_regulator": Piece((198, 440, 314, FLOOR+2), T(regulator)),
    "jean_parlour_fern": Piece((182, 340, 330, 452), fitted(fern, PLANT_BOX, (206, 340, 306, 452))),
    "jean_parlour_engine": Piece((308, 374, 432, FLOOR+2), T(engine)),
    "jean_parlour_cabinet": Piece((422, 314, 586, FLOOR+2), T(cabinet)),
    "jean_parlour_robots": Piece((184, 74, 512, 244), draw_robots),
    "jean_parlour_sofa": Piece((992, 384, 1448, FLOOR+2), T(sofa), contacts=(("seat", (1090, 425)), ("seat_2", (1226, 425)), ("seat_3", (1362, 425)),)),
    "jean_bedroom_room": Piece.foreground((0, CEILING, ROOM, FLOOR), with_window(bedroom, 330, 140, 260, 160)),
    "jean_bedroom_pegs": Piece((112, 144, 304, 292), T(pegs)),
    "jean_bedroom_wardrobe": Piece((1354, 60, 1576, FLOOR+2), T(wardrobe)),
    # A body can lie in it: the pillow is where her head turns. The frame goes
    # over the pillows, because a point outside it is not published.
    "jean_bedroom_bed": Piece((790, 240, 1320, FLOOR), T(bed), contacts=(("approach", MIDDLE), ("pillow", PILLOW), ("foot", (900, FLOOR-42)))),
    "jean_bedroom_bedside": Piece((612, 314, 758, FLOOR+2), T(bedside)),
    "jean_bedroom_slippers": Piece((408, 482, 636, FLOOR+2), T(slippers)),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
