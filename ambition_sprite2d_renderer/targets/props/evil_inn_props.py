"""The Crooked Lantern (the Evil dimension): an inn at the far west end of the
Searchlight Moor, the one warm light on it, where the people who live under
the castle drink.

Use the room dimensions in `evil_moor/make_specs.py`.

- `moor_inn_front`: a crooked timber inn leaning on its chimney, shutters
  lit from inside, its lantern hung askew on a bracket, the sign of a bent
  lantern, a water butt, a bench.
- `moor_crypt_gate`, `crypt_room`: the gate down to the founder's crypt
  beside his plinth, and the crypt: niches of bones, his busts (pointing),
  the sarcophagus (its lid walked on), candles.
- `inn_room`: low beams, a fire, the bar and its barrels, mugs on hooks,
  the castle's WANTED posters (the robot's among them) and, tucked behind a
  picture of the castle, the locals' map of the searchlights' blind spots.

Near-black and red outside like the moor; warm inside. Animations:
``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import DoorLeaf, Piece, split_door, targets
from ._town_kit import box, mix
from .eureka_props import Batch, ashlar, panels
from .evil_forest_props import NEAR_BLACK, PAL, rim

MOOR_FLOOR = 656
INN_DOOR = (120, 168)
W, FLOOR, CEILING = 1024, 448, 32
BAR = (560, 848)
#: The top of the tasting table and of the wood box. The room has a one-way
#: platform on each.
TABLE_TOP = 400
TIMBER = (52, 36, 30)
TIMBER_LIGHT = (110, 76, 52)
PLASTER = (120, 104, 90)
LAMP = (255, 196, 110)
WOOD = (120, 84, 56)
WOOD_DARK = (74, 50, 34)


def inn_front(c, k):
    g = MOOR_FLOOR
    d0, d1 = INN_DOOR
    # The house, leaning: plaster between timbers, a crooked roof.
    house = c.mask(lambda p: p.poly([(24, g), (268, g), (272, g - 150), (30, g - 140)]))
    c.put(house, PLASTER)
    c.tone(house * (c.noise("inn_plaster", 6, 4, 2) - 0.5), 0.25)
    c.put(c.mask(lambda p: (p.line([(24, g), (30, g - 140)], 8), p.line([(268, g), (272, g - 150)], 8), p.line([(28, g - 72), (270, g - 76)], 6),
                            p.line([(30, g - 140), (150, g - 72)], 5), p.line([(150, g - 72), (272, g - 150)], 5))), TIMBER)
    # The roof is a crooked shingled gable, not vertical strokes extending
    # through the eaves. Its shape stays within the existing frame.
    roof = c.mask(lambda p: p.poly([(6, g - 132), (150, g - 226), (294, g - 140), (272, g - 150), (30, g - 140)]))
    c.put(roof, (53, 35, 37))
    rows = np.floor((c.y - (g - 226)) / 12)
    u = (c.x + (rows % 2) * 9) / 18
    c.tone(roof * ((np.sin(np.floor(u) * 8.73 + rows * 12.31) + 1) / 2 - 0.5), 0.22)
    c.put(roof * c.mask(lambda p: [p.line([(8, y), (294, y)], 1.5) for y in range(g - 220, g - 130, 12)]), NEAR_BLACK)
    c.put(roof * ((u - np.floor(u)) < 0.075), (27, 21, 25), 0.8)
    c.put(c.mask(lambda p: p.line([(7, g - 132), (150, g - 226), (293, g - 140)], 5)), TIMBER_LIGHT)
    c.put(c.mask(lambda p: p.line([(10, g - 131), (150, g - 222), (291, g - 139)], 2)), TIMBER)
    c.put(c.mask(lambda p: p.line([(24, g - 139), (150, g - 145), (274, g - 148)], 6)), TIMBER)
    # Brick chimney, its corbelled cap and flashing.
    chimney = c.mask(lambda p: p.poly([(230, g - 150), (256, g - 150), (262, g - 240), (238, g - 244)]))
    c.put(chimney, (105, 71, 62))
    cr = np.floor((c.y - (g - 244)) / 9)
    cu = (c.x + (cr % 2) * 8) / 16
    c.put(chimney * (((c.y - (g - 244)) % 9 < 1.2) | (cu - np.floor(cu) < .08)), (53, 39, 39))
    c.put(chimney * ((cu - np.floor(cu)) > .12), (151, 103, 81), .12)
    c.put(c.mask(lambda p: p.poly([(234, g - 244), (266, g - 240), (266, g - 233), (233, g - 237)])), (69, 49, 47))
    c.put(c.mask(lambda p: p.line([(228, g - 151), (242, g - 158), (259, g - 150)], 4)), (54, 48, 46))
    c.put(c.mask(lambda p: p.line([(250, g - 250), (240, g - 280), (256, g - 310), (244, g - 340)], 10), blur=8), (150, 140, 150), 0.3)
    # Shutters lit from inside, the door's frame.
    for x0 in (50, 196):
        c.put(c.mask(box(x0 - 3, g - 123, x0 + 43, g - 83)), TIMBER)
        win = c.mask(box(x0, g - 120, x0 + 40, g - 86))
        c.put(win, LAMP)
        c.light(c.mask(lambda p: p.ellipse(x0 + 20, g - 103, 50, 36), blur=14), LAMP, 0.35)
        c.put(c.mask(lambda p: (p.rect(x0 + 19, g - 120, x0 + 21, g - 86), p.rect(x0, g - 104, x0 + 40, g - 102))), TIMBER)
        c.put(c.mask(lambda p: (p.poly([(x0 - 14, g - 122), (x0, g - 120), (x0, g - 84), (x0 - 14, g - 82)]), p.poly([(x0 + 40, g - 120), (x0 + 54, g - 122), (x0 + 54, g - 82), (x0 + 40, g - 84)]))), (70, 30, 30))
        c.put(c.mask(lambda p: [p.line([(x0 - 12, y), (x0 - 2, y + 1)], 1.5) for y in range(g - 116, g - 85, 5)] +
                              [p.line([(x0 + 42, y + 1), (x0 + 52, y)], 1.5) for y in range(g - 116, g - 85, 5)]), (118, 57, 45))
        c.put(c.mask(box(x0 - 4, g - 85, x0 + 44, g - 81)), TIMBER_LIGHT)
    c.put(c.mask(box(d0 - 8, g - 104, d1 + 8, g)), TIMBER)
    c.put(c.mask(box(d0, g - 96, d1, g)), (40, 26, 20))
    c.light(c.mask(box(d0 + 4, g - 92, d1 - 4, g - 2)), LAMP, 0.2)
    # Recessed doorway; its jamb and threshold retain the door opening.
    c.put(c.mask(lambda p: (p.rect(d0 - 7, g - 101, d0 - 4, g), p.rect(d1 + 3, g - 101, d1 + 6, g), p.rect(d0 - 8, g - 104, d1 + 8, g - 101))), TIMBER_LIGHT)
    c.put(c.mask(box(d0 - 3, g - 4, d1 + 3, g)), (98, 77, 62))
    # The lantern on its bracket, hung askew: the warm light of the moor.
    c.put(c.mask(lambda p: (p.line([(272, g - 160), (316, g - 168)], 3), p.line([(272, g - 130), (300, g - 166)], 2))), TIMBER)
    lx, ly = 316, g - 150
    c.put(c.mask(lambda p: p.line([(316, g - 168), (lx - 3, ly - 12)], 1.2)), (40, 40, 40))
    lan = c.mask(lambda p: p.poly([(lx - 12, ly - 12), (lx + 6, ly - 16), (lx + 10, ly + 8), (lx - 8, ly + 12)]))
    c.put(lan, LAMP)
    c.light(c.mask(lambda p: p.ellipse(lx, ly, 90), blur=26), LAMP, 0.35)
    c.put(c.mask(lambda p: p.line([(lx - 12, ly - 12), (lx + 6, ly - 16), (lx + 10, ly + 8), (lx - 8, ly + 12), (lx - 12, ly - 12)], 1.6)), NEAR_BLACK)
    c.put(c.mask(lambda p: (p.poly([(lx - 15, ly - 11), (lx - 5, ly - 22), (lx + 8, ly - 16), (lx + 10, ly - 13)]), p.poly([(lx - 9, ly + 12), (lx + 11, ly + 8), (lx + 10, ly + 12), (lx - 9, ly + 16)]))), (105, 72, 39))
    c.put(c.mask(lambda p: (p.line([(lx - 3, ly - 14), (lx + 1, ly + 10)], 1.6), p.line([(lx - 10, ly - 1), (lx + 8, ly - 5)], 1.6))), (87, 62, 37))
    # The sign: a lantern, bent, on a board.
    # Place the sign above the doorway, between the shutters, rather than
    # obscuring the right-hand window.
    c.put(c.mask(lambda p: (p.line([(128, g - 150), (160, g - 150)], 3), p.line([(130, g - 150), (130, g - 136)], 2), p.line([(158, g - 150), (158, g - 136)], 2))), TIMBER)
    c.put(c.mask(box(123, g - 138, 165, g - 108)), TIMBER)
    c.put(c.mask(box(125, g - 136, 163, g - 110)), (137, 95, 55))
    c.put(c.mask(box(128, g - 133, 160, g - 113)), (64, 39, 30))
    c.put(c.mask(lambda p: (p.line([(138, g - 130), (143, g - 125), (140, g - 120)], 2), p.poly([(139, g - 125), (150, g - 128), (153, g - 118), (142, g - 115)]))), LAMP)
    c.put(c.mask(lambda p: p.line([(145, g - 126), (148, g - 117)], 1.3)), TIMBER)
    # A staved water butt, and a joined timber bench.
    c.put(c.mask(lambda p: p.poly([(236, g - 38), (239, g - 5), (243, g), (257, g), (261, g - 5), (264, g - 38)])), WOOD)
    c.put(c.mask(lambda p: p.ellipse(250, g - 38, 14, 4)), WOOD_DARK)
    c.put(c.mask(lambda p: p.ellipse(250, g - 38, 11, 2.5)), (72, 97, 96))
    c.put(c.mask(lambda p: [p.line([(x, g - 34), (250 + (x - 250) * .8, g - 4)], 1) for x in (241, 246, 254, 259)]), TIMBER)
    c.put(c.mask(lambda p: [p.line([(237, y), (263, y)], 3) for y in (g - 29, g - 11)]), (62, 57, 54))
    c.put(c.mask(lambda p: [p.ellipse(258, y, 1) for y in (g - 29, g - 11)]), (174, 143, 99))
    c.put(c.mask(lambda p: (p.rect(40, g - 20, 104, g - 15), p.rect(44, g - 15, 50, g), p.rect(94, g - 15, 100, g), p.rect(50, g - 8, 94, g - 5))), WOOD_DARK)
    c.put(c.mask(box(40, g - 20, 104, g - 18)), TIMBER_LIGHT)
    rim(c, house, 0.4)


def moor_chart(c):
    c.put(c.mask(lambda p: p.poly([(68, 185), (260, 182), (257, 262), (247, 268), (71, 269)])), (72, 48, 31))
    c.put(c.mask(lambda p: p.poly([(72, 188), (256, 186), (253, 260), (246, 264), (75, 265)])), (204, 179, 130))
    c.put(c.mask(box(190, 189, 249, 261)), (88, 65, 52))
    ridge, road, under = (122, 50, 42), (72, 55, 47), (48, 88, 88)
    c.put(c.mask(lambda p: p.line([(88, 225), (91, 202), (154, 202), (154, 225)], 2)), ridge)
    c.put(c.mask(lambda p: p.line([(83, 226), (182, 226)], 2)), road)
    c.put(c.mask(lambda p: [p.line([(114, y), (114, y + 3)], 1.7) for y in range(206, 217, 5)]), ridge)
    c.put(c.mask(lambda p: p.poly([(111, 219), (117, 219), (114, 224)])), ridge)
    c.put(c.mask(lambda p: p.line([(114, 226), (114, 250), (176, 250), (176, 226)], 2)), under)
    nodes = ((91, 202), (154, 202), (91, 226), (114, 226), (154, 226), (176, 226), (114, 250), (176, 250))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 2.8) for x, y in nodes]), road)
    c.put(c.mask(lambda p: p.poly([(88, 116), (182, 124), (176, 187), (82, 179)])), WOOD_DARK)
    c.put(c.mask(lambda p: p.poly([(93, 122), (177, 129), (172, 181), (88, 174)])), (117, 53, 47))
    c.put(c.mask(lambda p: p.poly([(101, 174), (112, 159), (121, 160), (121, 139), (128, 139), (128, 144),
                                  (134, 144), (134, 138), (141, 138), (141, 144), (148, 144), (148, 139),
                                  (155, 139), (155, 164), (166, 180)])), (36, 25, 29))
    c.put(c.mask(lambda p: p.line([(136, 107), (135, 120)], 1.4)), TIMBER)


def wanted_posters(c):
    from .math_town_interiors import letters

    for i, x in enumerate((616, 679, 742, 805)):
        y = 112 + (i % 2) * 8
        ink = (83, 69, 57)
        c.put(c.mask(box(x, y, x + 46, y + 60)), mix((225, 207, 164), (190, 164, 127), i * 0.11))
        c.put(c.mask(box(x + 6, y + 4, x + 40, y + 12)), (120, 40, 36))
        letters(c, "WANTED", x + 23, y + 5, 5, (242, 215, 175), centre=True)
        c.put(c.mask(lambda p: p.ellipse(x + 23, y + 2, 1.2)), (92, 73, 56))
        if i == 3:
            robot = (231, 234, 232)
            c.put(c.mask(lambda p: (p.ellipse(x + 23, y + 32, 12, 10), p.rect(x + 14, y + 40, x + 32, y + 54))), robot)
            c.put(c.mask(lambda p: p.line([(x + 16, y + 27), (x + 10, y + 18)], 1.6)), ink)
            c.put(c.mask(lambda p: [p.ellipse(x + 23 + d, y + 31, 2.4) for d in (-5, 5)]), (40, 200, 230))
        else:
            c.put(c.mask(lambda p: (p.ellipse(x + 23, y + 32, 9 + i, 11), p.rect(x + 13, y + 42, x + 33, y + 54))), ink)
            if i == 0:
                c.put(c.mask(lambda p: p.poly([(x + 9, y + 27), (x + 23, y + 18), (x + 37, y + 27)])), ink)
            elif i == 1:
                c.put(c.mask(box(x + 10, y + 27, x + 36, y + 31)), (55, 44, 38))
            else:
                c.put(c.mask(lambda p: p.poly([(x + 13, y + 35), (x + 33, y + 35), (x + 23, y + 48)])), (55, 44, 38))


def inn_room(c, k):
    g = FLOOR
    # Plaster and beams, a low ceiling.
    wall = c.mask(box(16, CEILING, W - 16, g))
    c.put(wall, (150, 120, 92))
    c.tone(wall * (c.noise("inn_wall", 8, 4, 2) - 0.5), 0.2)
    b = Batch(c)
    for x in range(16, W, 160):
        b.add(TIMBER, 1.0, box(x, CEILING, x + 14, g))
    b.add(TIMBER, 1.0, box(16, CEILING, W - 16, CEILING + 20))
    b.add(TIMBER, 1.0, box(16, g - 110, W - 16, g - 102))
    b.draw()
    panels(c, 16, g - 102, W - 16, g, WOOD_DARK, 12, "inn_wainscot")
    # Framed timber and plaster; stay inside the wall and leave all signs
    # and the secret map untouched.
    b = Batch(c)
    for x in range(16, W, 160):
        b.add(TIMBER_LIGHT, 1, box(x + 1, CEILING + 20, x + 3, g - 110))
        b.add(TIMBER, 1, lambda p, x=x: (p.poly([(x + 14, CEILING + 20), (x + 49, CEILING + 20), (x + 14, CEILING + 57)]), p.ellipse(x + 7, CEILING + 29, 2.6)))
    b.add(TIMBER_LIGHT, 1, box(16, CEILING + 16, W - 16, CEILING + 20))
    b.add(TIMBER_LIGHT, 1, box(16, g - 110, W - 16, g - 107))
    b.draw()
    # Wall-mounted iron lanterns above the map gallery and table.
    for lx in (232, 910):
        ly = 91
        c.put(c.mask(box(lx - 24, ly - 23, lx - 18, ly + 10)), WOOD_DARK)
        c.put(c.mask(lambda p: (p.line([(lx - 21, ly - 19), (lx, ly - 19), (lx, ly - 9)], 3), p.line([(lx - 21, ly - 19), (lx - 21, ly + 6)], 3), p.poly([(lx - 10, ly - 8), (lx, ly - 15), (lx + 10, ly - 8)]))), TIMBER)
        c.put(c.mask(box(lx - 8, ly - 8, lx + 8, ly + 15)), LAMP)
        c.put(c.mask(lambda p: (p.rect(lx - 10, ly + 15, lx + 10, ly + 18), p.line([(lx - 8, ly - 8), (lx - 8, ly + 15)], 2), p.line([(lx + 8, ly - 8), (lx + 8, ly + 15)], 2), p.line([(lx, ly - 8), (lx, ly + 15)], 2))), TIMBER)
    # Fireplace chimney and masonry surround, west of the bar.
    fx = 330
    ashlar(c, 290, CEILING + 20, 382, 320, (104, 87, 77), course=14, block=28, tag="inn_chimney")
    ashlar(c, 272, 326, 400, g, (111, 94, 82), course=14, block=28, tag="inn_hearth")
    c.put(c.mask(lambda p: (p.rect(fx - 44, g - 90, fx + 44, g), p.ellipse(fx, g - 90, 44, 16))), (30, 20, 18))
    c.put(c.mask(lambda p: p.arch(fx - 37, g - 96, fx + 37, g)), (37, 24, 22))
    c.put(c.mask(lambda p: [p.line([(fx - 36, g - 11 + j * 3), (fx + 36, g - 4 - j * 3)], 7) for j in (0, 1)]), (96, 57, 32))
    # The flames move: `inn_fire`.
    c.put(c.mask(lambda p: [p.ellipse(fx + dx, g - 4, 3, 1.2) for dx in range(-30, 32, 8)]), (255, 152, 62))
    c.light(c.mask(lambda p: p.ellipse(fx, g - 30, 180, 90), blur=24), LAMP, 0.35)
    c.put(c.mask(box(272, 320, 400, 336)), (87, 73, 67))
    c.put(c.mask(box(272, 320, 400, 324)), (166, 144, 128))
    for x in (148, 244):
        c.put(c.mask(lambda p: p.poly([(x - 6, 334), (x + 14, 334), (x - 6, 361)])), TIMBER)
    c.put(c.mask(box(128, 320, 272, 336)), WOOD_DARK)
    c.put(c.mask(box(128, 320, 272, 324)), (184, 133, 84))
    c.put(c.mask(lambda p: [p.rect(x, TABLE_TOP + 9, x + 6, g) for x in (458, 512)]), WOOD_DARK)
    c.put(c.mask(box(448, TABLE_TOP, 528, TABLE_TOP + 10)), WOOD_DARK)
    c.put(c.mask(box(448, TABLE_TOP, 528, TABLE_TOP + 4)), (184, 133, 84))
    # The bar and its barrels, mugs on hooks.
    b0, b1 = BAR
    panels(c, b0, g - 44, b1, g, WOOD, 6, "inn_bar")
    c.put(c.mask(box(b0, 400, b1, 413)), WOOD_DARK)
    c.put(c.mask(box(b0, 400, b1, 404)), (184, 133, 84))
    # A wall rack with actual cradle-supported casks, brass spigots and mugs.
    c.put(c.mask(box(b0 + 4, g - 120, b1 - 30, g - 114)), TIMBER)
    c.put(c.mask(box(b0 + 4, g - 120, b1 - 30, g - 118)), TIMBER_LIGHT)
    c.put(c.mask(lambda p: [p.poly([(x, g - 114), (x + 18, g - 114), (x, g - 98)]) for x in (b0 + 8, b1 - 49)]), TIMBER)
    c.put(c.mask(box(b0 + 118, g - 188, b1 - 96, g - 184)), TIMBER)
    for x in (b0 + 128, b0 + 146, b0 + 164, b0 + 182):
        y = g - 177
        c.put(c.mask(lambda p: p.line([(x, y - 7), (x, y - 3)], 1.4)), (66, 57, 53))
        c.put(c.mask(lambda p: p.ellipse(x + 5, y + 4, 4, 4)), (200, 196, 186))
        c.put(c.mask(lambda p: p.ellipse(x + 5, y + 4, 2.2, 2.2)), (150, 120, 92))
        c.put(c.mask(lambda p: p.poly([(x - 5, y), (x + 3, y), (x + 3, y + 11), (x - 4, y + 11)])), (185, 180, 167))
        c.put(c.mask(box(x - 5, y, x + 3, y + 2)), (231, 222, 200))
    # Front-facing paneled counter and brass foot rail.
    c.put(c.mask(lambda p: p.line([(b0 + 9, g - 9), (b1 - 9, g - 9)], 3)), (154, 112, 66))
    c.put(c.mask(lambda p: [p.ellipse(x, g - 9, 3) for x in (b0 + 12, b0 + 100, b1 - 12)]), (88, 62, 40))
    c.put(c.mask(box(326, 133, 614, 172)), WOOD_DARK)
    c.put(c.mask(box(331, 138, 609, 167)), TIMBER)
    wanted_posters(c)
    moor_chart(c)
    # Candles on the tables; a table and stools in the east of the room.
    for tx in (910,):
        c.put(c.mask(lambda p: (p.rect(tx - 50, g - 30, tx + 50, g - 26), p.rect(tx - 40, g - 26, tx - 36, g), p.rect(tx + 36, g - 26, tx + 40, g))), WOOD)
        c.put(c.mask(box(tx - 48, g - 30, tx + 48, g - 28)), TIMBER_LIGHT)
        c.put(c.mask(box(tx - 36, g - 12, tx + 36, g - 8)), TIMBER)
        for sx in (tx - 57, tx + 57):
            c.put(c.mask(lambda p: (p.rect(sx - 14, g - 20, sx + 14, g - 16), p.rect(sx - 11, g - 16, sx - 7, g), p.rect(sx + 7, g - 16, sx + 11, g))), WOOD_DARK)
            c.put(c.mask(box(sx - 14, g - 20, sx + 14, g - 18)), TIMBER_LIGHT)
        c.put(c.mask(lambda p: (p.ellipse(tx, g - 30, 9, 2), p.rect(tx - 2, g - 40, tx + 2, g - 30))), (236, 230, 210))
        # The flame on the wick is a `candle_flame`.
        c.put(c.mask(lambda p: p.line([(tx, g - 43), (tx, g - 39)], 1.2)), WOOD_DARK)
        c.light(c.mask(lambda p: p.ellipse(tx, g - 42, 30), blur=8), LAMP, 0.35)


#: Use the shaft and platform positions in the room spec.
CRYPT_GATE = (2290, 2338)
CRYPT_W, CRYPT_FLOOR, CRYPT_CEILING = 1600, 512, 32
SARCOPHAGUS = (1088, 1312, 432)
STONE = (78, 72, 76)
STONE_LIGHT = (130, 122, 124)
CANDLE = (255, 214, 140)

def inn_fire(pen, t):
    """The flames on the logs of the inn's hearth, (330, FLOOR - 7)."""
    TL.fire(pen, t, [(330 + dx, FLOOR - 7, high, half, phase) for dx, high, half, phase in
                     ((-25, 25, 9, .4), (-10, 41, 12, 2.4), (9, 34, 12, 4.3), (25, 24, 9, 1.4))], sparks=2)


def inn_wood_box(c, _k):
    g = FLOOR
    panels(c, 150, TABLE_TOP + 5, 218, g, WOOD, 4, "inn_firewood_box")
    c.put(c.mask(lambda p: [p.ellipse(x, TABLE_TOP + 20, 5 + x % 3, 4) for x in range(156, 216, 11)]), (185, 138, 86))
    c.put(c.mask(box(144, TABLE_TOP, 224, TABLE_TOP + 12)), WOOD_DARK)
    c.put(c.mask(box(144, TABLE_TOP, 224, TABLE_TOP + 4)), (184, 133, 84))


def inn_cask(c, _k):
    x, y = 24, 20
    c.put(c.mask(lambda p: (p.poly([(x - 22, y + 19), (x - 12, y + 6), (x - 5, y + 19)]), p.poly([(x + 5, y + 19), (x + 12, y + 6), (x + 22, y + 19)]))), TIMBER)
    c.put(c.mask(lambda p: p.ellipse(x, y, 22, 18)), TIMBER)
    m = c.mask(lambda p: p.ellipse(x, y, 19, 15))
    c.put(m, WOOD)
    c.put(m * c.mask(lambda p: [p.line([(x - 19, yy), (x + 19, yy)], 1) for yy in range(y - 11, y + 14, 7)]), WOOD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x, y, 16, 12)), (151, 102, 65), .35)
    c.put(c.mask(lambda p: (p.ellipse(x, y + 6, 4), p.line([(x, y + 6), (x + 7, y + 6), (x + 7, y + 11)], 3))), (181, 133, 66))
    c.put(c.mask(lambda p: p.line([(x + 7, y + 1), (x + 7, y + 6)], 2)), TIMBER)


def crypt_grille(c, x, g):
    """The iron door of the crypt, shut, in the opening 48 wide at `x` on `g`:
    the same one up on the moor and down in the crypt."""
    leaf=c.mask(box(x+1,g-95,x+47,g-1))
    c.put(leaf,(26,21,25))
    c.put(c.mask(lambda p:[p.rect(bx,g-93,bx+3,g-2) for bx in range(x+7,x+42,8)]),(101,96,96))
    c.put(c.mask(lambda p:[p.rect(bx+2,g-93,bx+3,g-2) for bx in range(x+7,x+42,8)]),(66,60,64))
    frame=c.mask(lambda p:[p.rect(x+1,g-95,x+5,g-1),p.rect(x+43,g-95,x+47,g-1),p.rect(x+1,g-95,x+47,g-91),
                           p.rect(x+1,g-66,x+47,g-61),p.rect(x+1,g-32,x+47,g-27),p.rect(x+1,g-6,x+47,g-1)])
    c.put(frame,(84,76,78))
    c.put(c.mask(lambda p:[p.rect(x+1,y,x+47,y+1.3) for y in (g-95,g-66,g-32,g-6)]),(126,116,114))
    c.put(c.mask(lambda p:[p.rect(x-1,y,x+10,y+5) for y in (g-86,g-22)]),(54,46,48))
    c.put(c.mask(lambda p:[p.poly([(x+17,g-49),(x+24,g-57),(x+31,g-49),(x+24,g-39)])]),(66,60,64))
    c.put(c.mask(lambda p:p.ring(x+40,g-46,3.4,1.6)),(156,125,76))


def crypt_gate(c, k):
    g=MOOR_FLOOR
    d0,d1=CRYPT_GATE
    cx=(d0+d1)/2
    # Retain the porch silhouette and opening around the authored stair.
    porch=c.mask(lambda p:p.poly([(d0-20,g),(d0-20,g-104),(d0-26,g-104),
                                  (cx,g-136),(d1+26,g-104),(d1+20,g-104),(d1+20,g)]))
    c.put(porch,STONE)
    row=np.floor((c.y-(g-136))/13)
    u=(c.x-d0+20+(row%2)*10)/20
    c.tone(porch*(np.sin(np.floor(u)*10.37+row*7.19)*.5),.15)
    c.put(porch*(((c.y-(g-136))%13<1.3)|((u-np.floor(u))<.055)),(45,36,40),.85)
    c.put(porch*(((c.y-(g-136))%13>=1.3)&((c.y-(g-136))%13<2.5)),(126,105,102),.65)
    c.put(c.mask(lambda p:p.poly([(d0-26,g-104),(cx,g-136),(d1+26,g-104),(d1+20,g-101),(cx,g-130),(d0-20,g-101)])),(101,85,86))
    c.put(c.mask(lambda p:p.line([(d0-26,g-104),(cx,g-136),(d1+26,g-104)],2.2)),STONE_LIGHT)
    c.put(c.mask(lambda p:p.poly([(cx-5,g-119),(cx,g-125),(cx+5,g-119),(cx,g-113)])),(49,40,44))
    # Square door opening remains exactly where the original stairs descend.
    c.put(c.mask(box(d0-5,g-101,d1+5,g)),(129,108,103))
    c.put(c.mask(box(d0,g-96,d1,g)),(14,10,12))
    c.put(c.mask(lambda p:[p.line([(x,g-99),(x,g-96)],1.2) for x in range(d0,d1,9)]),(59,48,52))
    crypt_grille(c,d0,g)
    rim(c,porch,.4)


def crypt_ledge(c, x0, x1, y, brackets):
    for x in brackets:
        c.put(c.mask(lambda p: p.poly([(x - 12, y + 13), (x + 21, y + 13), (x - 6, y + 43), (x - 12, y + 43)])), (62, 53, 56))
        c.put(c.mask(box(x - 11, y + 19, x - 8, y + 41)), (104, 86, 79))
    c.put(c.mask(box(x0, y, x1, y + 16)), (96, 83, 81))
    c.put(c.mask(box(x0, y, x1, y + 4)), (151, 131, 118))
    c.put(c.mask(lambda p: [p.rect(x, y + 5, x + 1.4, y + 14) for x in range(x0 + 24, x1 - 6, 32)]), (69, 57, 61))


def crypt_room(c, k):
    g, top = CRYPT_FLOOR, CRYPT_CEILING
    wall = c.mask(box(16, top, CRYPT_W - 16, g))
    ashlar(c, 16, top, CRYPT_W - 16, g, STONE, course=24, block=48, tag="crypt_wall", vary=0.07)
    c.tone(wall * np.clip((200 - c.y) / 170, 0, 1), -0.35)
    niches = (
        (126, 194, 88), (304, 164, 100), (500, 198, 84), (700, 164, 96),
        (904, 193, 90), (1136, 164, 128), (1348, 187, 92),
    )
    for x, y, width in niches:
        frame = c.mask(lambda p: p.arch(x - 5, y - 5, x + width + 5, y + 98))
        c.put(frame * c.mask(box(x - 5, y - 5, x + width + 5, y + 98)), (98, 86, 87))
        hollow = c.mask(lambda p: p.arch(x, y, x + width, y + 93))
        c.put(hollow * c.mask(box(x, y, x + width, y + 93)), (29, 24, 27))
        c.put(c.mask(box(x - 7, y + 92, x + width + 7, y + 99)), (110, 96, 94))
        c.put(c.mask(lambda p: [p.ellipse(x + dx, y + 86 - (dx % 3), 6, 4)
                                 for dx in range(13, width - 10, 17)]), (185, 173, 151), 0.8)
    # The way up to the moor: a stone frame round an iron door.
    x0, x1 = 1488, 1536
    c.put(c.mask(lambda p: [p.rect(x0 - 9, g - 104, x1 + 9, g), p.poly([(x0 - 14, g - 104), ((x0 + x1) / 2, g - 122), (x1 + 14, g - 104)])]), (106, 90, 87))
    c.put(c.mask(lambda p: [p.line([(x0 - 14, g - 104), ((x0 + x1) / 2, g - 122), (x1 + 14, g - 104)], 2.4), p.rect(x0 - 9, g - 104, x0 - 7, g)]), (137, 119, 107))
    c.put(c.mask(lambda p: [p.rect(a, y, a + 9, y + 1.4) for a in (x0 - 9, x1) for y in range(g - 84, g, 20)]), (70, 57, 62))
    crypt_grille(c, x0, g)
    for x0, x1, y in ((432, 762, 291), (1030, 1370, 285)):
        c.put(c.mask(box(x0, y, x1, y + 36)), (106, 90, 87))
        c.put(c.mask(box(x0 + 5, y + 4, x1 - 5, y + 32)), (53, 42, 47))
    crypt_ledge(c, 256, 336, 448, (282,))
    crypt_ledge(c, 352, 816, 384, (380, 532, 688, 786))
    crypt_ledge(c, 848, 1056, 416, (876, 1024))
    crypt_ledge(c, 1392, 1456, 464, (1416,))
    for x, base in ((302, 448), (780, 384), (1424, 464)):
        c.put(c.mask(box(x - 21, base - 47, x + 21, base)), (116, 102, 95))
        c.put(c.mask(box(x - 24, base - 50, x + 24, base - 44)), (137, 119, 107))
        bust = c.mask(lambda p: (
            p.ellipse(x, base - 76, 13, 17),
            p.poly([(x - 18, base - 50), (x + 20, base - 50), (x + 11, base - 65), (x - 11, base - 65)]),
            p.poly([(x - 14, base - 59), (x - 45, base - 74), (x - 47, base - 68), (x - 17, base - 52)]),
        ))
        c.put(bust, (124, 94, 67))
        c.put(bust * c.mask(lambda p: p.line([(x - 10, base - 83), (x - 11, base - 69), (x - 43, base - 72)], 1.5)), (190, 145, 99), 0.8)
    s0, s1, lid = SARCOPHAGUS
    c.put(c.mask(box(s0, lid, s1, g)), (90, 84, 90))
    c.put(c.mask(lambda p: [p.rect(x, lid + 20, x + 28, g - 10) for x in range(s0 + 14, s1 - 20, 44)]), (70, 64, 70))
    c.put(c.mask(box(s0, lid, s1, lid + 16)), (104, 89, 87))
    c.put(c.mask(box(s0, lid, s1, lid + 4)), (156, 136, 121))
    c.put(c.mask(box(1161, lid - 5, 1239, lid)), (91, 70, 59))
    # Candles, their light. Each flame is a `candle_flame`.
    for x in (240, 560, 980, 1400):
        c.put(c.mask(lambda p: p.rect(x - 3, g - 22, x + 3, g)), (236, 228, 210))
        c.put(c.mask(lambda p: p.line([(x, g - 25), (x, g - 21)], 1.2)), (60, 42, 36))
        c.light(c.mask(lambda p: p.ellipse(x, g - 30, 60), blur=14), CANDLE, 0.35)


PIECES: Dict[str, Piece] = {
    "moor_crypt_gate": Piece((2250, 500, 2384, MOOR_FLOOR), crypt_gate, leaves=(DoorLeaf((CRYPT_GATE[0], MOOR_FLOOR - 96, CRYPT_GATE[1], MOOR_FLOOR)),)),
    "crypt_room": Piece((16, CRYPT_CEILING, CRYPT_W - 16, CRYPT_FLOOR), crypt_room),
    "moor_inn_front": Piece((0, 400, 340, MOOR_FLOOR), inn_front),
    "moor_inn_wood_box": Piece((142, 382, 226, FLOOR), inn_wood_box),
    "moor_inn_cask": Piece((0, 0, 48, 41), inn_cask),
    "inn_room": Piece((16, CEILING, W - 16, FLOOR), inn_room),
    "inn_fire": TL.body((288, FLOOR - 70, 372, FLOOR), TL.loop(inn_fire, TL.FIRE[0]), px=3, frames=12, frame_ms=80),
}

# The way up to the moor is a door that opens.
split_door(PIECES, "crypt_room", "crypt_room_door", (DoorLeaf((1488, CRYPT_FLOOR - 96, 1536, CRYPT_FLOOR)),))

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
