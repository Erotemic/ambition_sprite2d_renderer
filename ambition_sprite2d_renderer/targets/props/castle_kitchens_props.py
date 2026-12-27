"""The kitchens under Castle Godwin's gatehouse (`castle_godwin_kitchens`, the
Evil dimension): where the people who keep a tyrant's castle running eat,
gossip and organise.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/castle_kitchens/make_specs.py`: the floor
(y 512), the ceiling (to y 48), the stair up to the gatehouse through the
ceiling at the west end (x 40..104; its ladder is the engine's), the way
east to the Complaints Department at the floor, the cook at the hearth, the
porter at his desk, the steward at the long table.

- `castle_kitchens_fire`, `castle_kitchens_steam`: the flames and the steam of
  the pot, which move, over the room.
- `castle_kitchens_room`: a vaulted stone kitchen. The great hearth with a
  cauldron over the fire; a rack of pans and ladles; shelves of jars and
  sacks of turnips; hams and onions from the vault; the night porter's nook (the visitors' book open, a
  lantern, the key board); the long table and its benches under the
  henchpersons' guild notice board; the castle's poster with a moustache
  drawn on it; the dumbwaiter up to the great hall; the Complaints
  Department's plaque by the way east; a mouse hole, its trap sprung and
  empty.

Animations: ``idle``, 1 frame. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from . import _toon_loops as TL
from . import castle_godwin as CG
from .eureka_props import Batch, ashlar, edge_line

W, FLOOR, CEILING = 1280, 512, 48
DOOR_X = 40
HEARTH = (520, 800)
TABLE = (860, 1160)
PAL = {"stone": CG.STONE, "stone_light": CG.STONE_LIGHT, "dark": (22, 18, 26), "lamp": (255, 200, 120)}
STONE, STONE_DARK, STONE_LIGHT = CG.STONE, CG.STONE_DARK, CG.STONE_LIGHT
RED = CG.RED
WOOD = (96, 64, 44)
WOOD_DARK = (60, 40, 30)
WOOD_LIGHT = (140, 100, 70)
IRON = (52, 52, 60)
COPPER = (190, 104, 60)
PAPER = (222, 210, 176)
FIRE = (255, 150, 50)
FIRE_CORE = (255, 230, 150)
LAMP = (255, 200, 120)


def room(c, k):
    g = FLOOR
    # The vault: stone, darker overhead, ribs between bays.
    ashlar(c, 16, CEILING, W - 16, g, STONE, course=20, block=40, tag="kitchen", vary=0.06)
    c.tone(c.mask(box(16, CEILING, W - 16, g)) * np.clip((200 - c.y) / 150, 0, 1), -0.35)
    for x in range(16, W, 320):
        c.put(c.mask(lambda p: p.poly([(x - 14, g), (x - 14, 140), (x, CEILING), (x + 14, 140), (x + 14, g)])), STONE_DARK)
    c.put(c.mask(box(16, g - 26, W - 16, g)), STONE_DARK)
    # Thin dressed stone bands and hanging lamps, behind the kitchen fittings.
    for y in (164, 274):
        c.put(c.mask(lambda p: [p.rect(x0, y, x1, y + 3) for x0, x1 in ((105, 313), (333, 504), (864, 965), (980, 1180))]), (48, 53, 65), .8)
        c.put(c.mask(lambda p: [p.rect(x0, y, x1, y + 1) for x0, x1 in ((105, 313), (333, 504), (864, 965), (980, 1180))]), STONE_LIGHT, .55)
    for x, y in ((205, 214), (430, 214), (836, 182)):
        c.put(c.mask(box(x - 4, y - 15, x + 4, y + 19)), (30, 30, 38))
        c.put(c.mask(lambda p: p.line([(x, y + 10), (x + 10, y + 1), (x + 10, y - 17)], 3)), IRON)
        c.put(c.mask(lambda p: p.poly([(x + 1, y - 17), (x + 19, y - 17), (x + 16, y - 1), (x + 4, y - 1)])), (53, 45, 41))
        c.put(c.mask(box(x + 6, y - 15, x + 14, y - 3)), LAMP)
        c.put(c.mask(box(x + 1, y - 18, x + 19, y - 16)), (150, 125, 91))
        c.light(c.mask(lambda p: p.ellipse(x + 10, y - 9, 70, 64), blur=18), LAMP, .17)
    # A masonry chimney with a heavy lintel and refractory firebox.
    h0, h1 = HEARTH
    cx = (h0 + h1) / 2
    chimney = c.mask(lambda p: (p.rect(h0 + 60, CEILING, h1 - 60, 290),
        p.poly([(h0 - 20, 392), (h1 + 20, 392), (h1 - 30, 290), (h0 + 30, 290)])))
    c.put(chimney, (45, 44, 50))
    c.put(chimney * c.mask(lambda p: [p.rect(h0 - 20, y, h1 + 20, y + 1.8) for y in range(CEILING + 12, 392, 18)]), (26, 26, 32))
    c.put(chimney * c.mask(lambda p: [p.rect(x, y, x + 1.5, y + 18) for y in range(CEILING + 12, 392, 18) for x in range(h0 - 20 + ((y // 18) % 2) * 20, h1 + 20, 40)]), (29, 28, 34))
    c.put(chimney * np.clip((cx - c.x) / 160, 0, 1), (103, 100, 105), .34)
    c.put(c.mask(box(h0 - 24, 388, h1 + 24, 400)), (27, 25, 28))
    c.put(c.mask(box(h0 - 22, 389, h1 + 22, 394)), (102, 94, 85))
    c.put(c.mask(box(h0, 400, h1, g)), (24, 18, 19))
    # Brick cheeks and a soot-darkened fireback, kept behind the pot.
    for a, b in ((h0, h0 + 28), (h1 - 28, h1)):
        c.put(c.mask(box(a, 400, b, g)), (94, 72, 61))
        c.put(c.mask(lambda p: [p.rect(a, y, b, y + 2) for y in range(404, g, 14)]), (40, 33, 32))
        c.put(c.mask(box(a + 2, 402, a + 5, g)), (135, 104, 83), .65)
    c.put(c.mask(lambda p: [p.rect(h0 + 28, y, h1 - 28, y + 1.3) for y in range(412, g, 13)]), (61, 44, 39), .65)
    c.put(c.mask(lambda p: [p.rect(x, y, x + 1.3, y + 13) for y in range(412, g, 13) for x in range(h0 + 34 + ((y // 13) % 2) * 14, h1 - 29, 28)]), (55, 38, 34), .55)
    # Logs and embers. The flames are `castle_kitchens_fire`, the steam of the
    # pot `castle_kitchens_steam`: they move.
    c.put(c.mask(lambda p: [p.line([(cx + dx - 19, g - 7), (cx + dx + 19, g - 13)], 8) for dx in (-60, -20, 20, 60)]), (78, 49, 37))
    c.put(c.mask(lambda p: [p.ellipse(cx + dx, g - 5, 8, 3) for dx in range(-78, 79, 13)]), (200, 75, 31))
    c.light(c.mask(lambda p: p.ellipse(cx, g - 30, 175, 94), blur=26), FIRE, .28)
    # Pot hanging from a linked chain and two cast ears.
    for yy in range(403, 436, 5):
        c.put(c.mask(lambda p: p.ring(cx, yy, 2.7, 1.2)), (126, 120, 112))
    c.put(c.mask(lambda p: p.line([(cx - 26, 439), (cx, 426), (cx + 26, 439)], 2.4)), (110, 105, 104))
    pot = c.mask(lambda p: (p.ellipse(cx, 456, 30, 22), p.rect(cx - 33, 434, cx + 33, 440)))
    c.put(pot, (20, 19, 23))
    c.put(pot * np.clip((cx + 30 - c.x) / 60, 0, 1), (97, 94, 99), .7)
    c.put(c.mask(lambda p: (p.ring(cx - 30, 442, 5, 2), p.ring(cx + 30, 442, 5, 2))), (45, 41, 42))
    c.put(c.mask(box(cx - 33, 434, cx + 33, 440)), (98, 91, 85))
    c.put(c.mask(lambda p: p.ellipse(cx, 436, 29, 2.4)), (119, 115, 70))
    c.put(c.mask(lambda p: p.line([(cx - 24, 470), (cx - 15, 476), (cx + 8, 477)], 1.6)), (175, 108, 55), .7)
    # Wall-mounted cookware: hooks, differently shaped utensils, metal rims.
    c.put(c.mask(box(300, 300, 470, 306)), (31, 30, 34))
    c.put(c.mask(box(301, 300, 469, 302)), (117, 110, 109))
    for x in (305, 465):
        c.put(c.mask(box(x - 3, 296, x + 3, 309)), IRON)
        c.put(c.mask(lambda p: p.ellipse(x, 298, 1.5)), (155, 149, 142))
    for i, x in enumerate(range(312, 470, 22)):
        c.put(c.mask(lambda p: p.ring(x, 309, 2.7, 1.2)), (150, 140, 132))
        if i % 2 == 0:
            r = 7 + (i % 3)
            c.put(c.mask(lambda p: (p.ellipse(x, 326, r + 1, r + 1), p.rect(x - 2, 311, x + 2, 320))), (54, 37, 31))
            m = c.mask(lambda p: p.ellipse(x, 326, r, r))
            c.put(m, COPPER)
            c.tone(m * np.clip((c.x - x) / r, -1, 1), -.3)
            c.put(c.mask(lambda p: p.ring(x, 326, r - .5, .85)), (237, 160, 105), .8)
        else:
            c.put(c.mask(lambda p: (p.rect(x - 1, 312, x + 1, 334), p.ellipse(x, 336, 5, 4))), (172, 173, 178))
            c.put(c.mask(lambda p: p.ellipse(x, 336, 3.5, 2.2)), (77, 76, 84))
    # Hams and strings of onions hung from the vault over the table.
    for x, drop in ((900, 300), (1000, 280), (1100, 310)):
        c.put(c.mask(box(x - 0.8, CEILING, x + 0.8, drop - 30)), (180, 160, 120))
        c.put(c.mask(lambda p: p.line([(x, drop - 32), (x - 3, drop - 24), (x + 2, drop - 22)], 1.8)), (195, 170, 125))
        ham = c.mask(lambda p: (p.poly([(x - 4, drop - 29), (x + 4, drop - 29), (x + 13, drop - 12), (x - 12, drop - 12)]), p.ellipse(x, drop - 8, 14, 12)))
        c.put(ham, (143, 73, 53))
        c.tone(ham * np.clip((c.x - x) / 14, -1, 1), -0.27)
        c.put(ham * c.mask(lambda p: p.line([(x - 9, drop - 16), (x - 12, drop - 6), (x - 7, drop)], 2.2)), (203, 125, 84), .8)
        c.put(c.mask(lambda p: p.ellipse(x, drop - 30, 4, 1.7)), (202, 177, 128))
    for x in (950, 1050):
        c.put(c.mask(box(x - 0.6, CEILING, x + 0.6, 300)), (180, 160, 120))
        for i, y in enumerate(range(250, 300, 9)):
            ox = x + (5 if i % 2 else -5)
            onion = c.mask(lambda p: (p.ellipse(ox, y, 6, 6.5), p.poly([(ox - 3, y - 4), (ox, y - 10), (ox + 2, y - 4)])))
            c.put(onion, (192, 150, 93))
            c.put(onion * np.clip((ox - c.x) / 6, 0, 1), (241, 202, 139), .8)
            c.put(c.mask(lambda p: p.line([(ox - 2, y - 4), (ox - 4, y + 1), (ox - 2, y + 4)], .8)), (145, 104, 64), .7)
    # The castle's poster, a moustache drawn on its stern face.
    px0, py0 = 640, 140
    c.put(c.mask(box(px0 - 26, py0, px0 + 26, py0 + 70)), RED)
    CG.emblem(c, px0, py0 + 26, 16)
    c.put(c.mask(lambda p: p.line([(px0 - 12, py0 + 52), (px0 - 4, py0 + 48), (px0, py0 + 51), (px0 + 4, py0 + 48), (px0 + 12, py0 + 52)], 2.4)), (20, 18, 20))
    # The dumbwaiter up to the great hall, its rope.
    c.put(c.mask(box(1186, 140, 1250, g - 120)), (30, 26, 28))
    c.put(c.mask(lambda p: (p.rect(1182, 136, 1254, 144), p.rect(1182, g - 124, 1254, g - 116))), WOOD_DARK)
    c.put(c.mask(lambda p: (p.rect(1198, 144, 1200, g - 124), p.rect(1236, 144, 1238, g - 124))), (190, 170, 120))
    c.put(c.mask(lambda p: (p.ellipse(1218, 151, 12, 12), p.rect(1206, 149, 1230, 153))), IRON)
    c.put(c.mask(lambda p: p.ring(1218, 151, 9, 2)), (143, 122, 91))
    c.put(c.mask(lambda p: p.ellipse(1218, 151, 2.8)), (180, 159, 119))
    c.put(c.mask(box(1194, g - 180, 1242, g - 128)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.rect(x, g - 178, x + 10, g - 130) for x in range(1196, 1238, 11)]), WOOD)
    c.put(c.mask(lambda p: (p.rect(1194, g - 177, 1242, g - 172), p.rect(1194, g - 135, 1242, g - 129))), IRON)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.4) for x in (1198, 1238) for y in (g - 175, g - 132)]), (175, 148, 102))
    # The Complaints Department's plaque, by the way east to it, its hand
    # pointing on.
    c.put(c.mask(box(1124, FLOOR - 110, 1184, FLOOR - 70)), WOOD_DARK)
    c.put(c.mask(box(1130, FLOOR - 104, 1178, FLOOR - 76)), PAPER)
    c.put(c.mask(lambda p: [p.rect(1136, y, 1172, y + 1) for y in (FLOOR - 98, FLOOR - 94)]), (90, 80, 70))
    c.put(c.mask(lambda p: p.poly([(1140, FLOOR - 86), (1162, FLOOR - 86), (1162, FLOOR - 90), (1172, FLOOR - 83), (1162, FLOOR - 76), (1162, FLOOR - 80), (1140, FLOOR - 80)])), RED)
    # A mouse hole, and its trap, sprung and empty.
    c.put(c.mask(lambda p: p.ellipse(1100, g, 10, 12)) * (c.y < g), (14, 10, 12))
    c.put(c.mask(lambda p: (p.rect(1060, g - 4, 1084, g), p.line([(1062, g - 4), (1078, g - 10)], 1.4))), WOOD_LIGHT)
    pantry_walk(c)


def hearth_fire(pen, t):
    """The flames on the logs of the great hearth, round the foot of the pot."""
    cx, foot = sum(HEARTH) / 2, FLOOR - 7
    TL.fire(pen, t, [(cx + dx, foot, high, 15, phase) for dx, high, phase in
                     ((-68, 28, .4), (-46, 35, 2.2), (-23, 27, 4.1), (0, 24, 1.1), (23, 28, 5.3), (46, 34, 3.0), (67, 29, 1.9))], sparks=3)


def pot_steam(pen, t):
    cx = sum(HEARTH) / 2
    TL.smoke(pen, t, (cx, 434), (9, -44), (4.5, 8.5), count=6, look=TL.STEAM, ink=1.3, seed=4, wobble=.2)


#: The pantry's shelves are as wide as the ledge (x0, x1): the upper one is the
#: walk that the room draws (`pantry_walk`), and the lower one hangs under it.
PANTRY_SHELF = (352, 480)


def pantry_shelves(c, _k):
    x0, x1 = PANTRY_SHELF
    low = 424
    c.put(c.mask(box(x0, low, x1, low + 5)), WOOD_DARK)
    c.put(c.mask(box(x0, low, x1, low + 2)), WOOD)
    c.put(c.mask(lambda p: [p.line([(x - 6, low + 5), (x + 3, low + 17), (x + 3, low + 5)], 2.5) for x in (x0 + 18, x1 - 18)]), IRON)
    jars = range(x0 + 7, x1 - 12, 13)
    b = Batch(c)
    for y in (384, low):
        for j, x in enumerate(jars):
            col = ((150, 70, 60), (90, 120, 70), (200, 170, 90), (110, 90, 130))[(j + y) % 4]
            b.add(col, 0.9, box(x, y - 14 + (j % 3) * 2, x + 8, y))
            b.add((200, 196, 186), 1.0, box(x - 0.5, y - 15 + (j % 3) * 2, x + 8.5, y - 13 + (j % 3) * 2))
    b.draw()
    for y in (384, low):
        c.put(c.mask(lambda p: [p.rect(x + 1, y - 7, x + 7, y - 3) for x in jars]), PAPER, .85)


def pantry_sacks(c, _k):
    g = FLOOR
    for x in (297, 324):
        sack = c.mask(lambda p: p.poly([(x - 16, g), (x + 16, g), (x + 14, g - 26), (x + 4, g - 34), (x - 4, g - 34), (x - 14, g - 26)]))
        c.put(sack, (170, 150, 110))
        c.tone(sack * np.clip((c.x - x) / 16, -1, 1), -0.2)
        c.put(sack * c.mask(lambda p: p.line([(x - 5, g - 30), (x - 12, g - 18), (x - 10, g - 6)], 1.2)), (110, 88, 60), .7)
        c.put(c.mask(box(x - 5, g - 33, x + 5, g - 31)), (107, 73, 44))
    c.put(c.mask(lambda p: [p.ellipse(x, g - 35, 4) for x in (293, 301, 324)]), (170, 110, 150))
    c.put(c.mask(lambda p: [p.line([(x, g - 38), (x + 2, g - 45)], 1.4) for x in (293, 301, 324)]), (90, 140, 70))


def porter_desk(c, _k):
    g = FLOOR
    d = g - 34
    c.put(c.mask(lambda p: (p.rect(150, d, 250, d + 5), p.rect(156, d + 5, 162, g), p.rect(238, d + 5, 244, g))), WOOD)
    c.put(c.mask(box(151, d + 5, 249, d + 13)), WOOD_DARK)
    c.put(c.mask(box(155, d + 5, 245, d + 7)), WOOD_LIGHT)
    c.put(c.mask(box(215, d + 13, 241, d + 29)), WOOD_DARK)
    c.put(c.mask(box(217, d + 15, 239, d + 27)), WOOD)
    c.put(c.mask(lambda p: p.ring(228, d + 21, 2.6, 1.2)), (192, 148, 75))
    c.put(c.mask(lambda p: (p.poly([(170, d), (194, d - 1), (194, d - 5), (170, d - 4)]), p.poly([(196, d - 1), (220, d), (220, d - 4), (196, d - 5)]))), PAPER)
    c.put(c.mask(lambda p: (p.rect(234, d - 14, 242, d), p.rect(236, d - 18, 240, d - 14))), IRON)
    c.put(c.mask(box(235, d - 12, 241, d - 2)), LAMP)
    c.light(c.mask(lambda p: p.ellipse(238, d - 7, 34), blur=10), LAMP, 0.4)


def porter_keys(c, _k):
    c.put(c.mask(box(160, 380, 230, 430)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.6) for x in range(170, 226, 11) for y in (392, 410, 424)]), (200, 196, 186))
    c.put(c.mask(lambda p: [p.line([(x, y + 1), (x + 1, y + 8)], 1.2) for x in range(170, 226, 22) for y in (392, 410)]), (196, 150, 70))
    c.put(c.mask(lambda p: [p.ring(x, y + 2, 2.1, .8) for x in range(170, 226, 22) for y in (392, 410)]), (226, 184, 92))
    c.put(c.mask(lambda p: [p.line([(x + 1, y + 8), (x + 4, y + 8), (x + 4, y + 10)], 1.2) for x in range(170, 226, 22) for y in (392, 410)]), (226, 184, 92))


def kitchen_table(c, _k):
    g = FLOOR
    t0, t1 = TABLE
    c.put(c.mask(lambda p: (p.rect(t0, g - 32, t1, g - 26), p.rect(t0 + 14, g - 26, t0 + 20, g), p.rect(t1 - 20, g - 26, t1 - 14, g))), WOOD)
    edge_line(c, t0, t1, g - 32, WOOD_LIGHT, 2)
    c.put(c.mask(box(t0 + 10, g - 26, t1 - 10, g - 21)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.line([(x, g - 23), (x + dx, g - 3)], 4) for x, dx in ((t0 + 18, 22), (t1 - 18, -22))]), WOOD_DARK)


def kitchen_benches(c, _k):
    g = FLOOR
    t0, t1 = TABLE
    c.put(c.mask(lambda p: [p.rect(x0, g - 18, x1, g - 14) for x0, x1 in ((t0 - 10, t0 + 120), (t0 + 170, t1 + 10))]), WOOD_DARK)
    for x0, x1 in ((t0 - 10, t0 + 120), (t0 + 170, t1 + 10)):
        c.put(c.mask(lambda p: [p.rect(x, g - 14, x + 5, g) for x in (x0 + 7, x1 - 12)]), WOOD_DARK)
        c.put(c.mask(box(x0 + 6, g - 18, x1 - 6, g - 16)), WOOD_LIGHT)


def kitchen_mugs(c, _k):
    g = FLOOR
    t0, t1 = TABLE
    for x in (t0 + 40, t0 + 90, t1 - 60):
        c.put(c.mask(lambda p: (p.rect(x - 4, g - 42, x + 4, g - 32), p.line([(x + 4, g - 40), (x + 7, g - 37), (x + 4, g - 34)], 1.4))), (200, 196, 186))


def kitchen_notice(c, _k):
    t0, t1 = TABLE
    nb0, nb1 = t0 + 8, t1 - 8
    c.put(c.mask(box(nb0, 397, nb1, 464)), (132, 98, 67))
    c.put(c.mask(box(nb0 + 3, 400, nb1 - 3, 461)), (91, 64, 42))
    rng = c.rand("notices")
    for x, y in ((nb0 + 8, 432), (nb0 + 24, 437), (nb1 - 26, 401)):
        c.put(c.mask(box(x, y, x + 16, y + 21)), PAPER)
        c.put(c.mask(lambda p: [p.rect(x + 2, yy, x + 14 - rng.uniform(0, 6), yy + 0.8) for yy in np.arange(y + 5, y + 19, 4)]), (100, 96, 90))
        c.put(c.mask(lambda p: p.ellipse(x + 12, y + 1.5, 1.8)), RED)
    bx, by = nb1 - 16, 444
    c.put(c.mask(lambda p: p.ellipse(bx, by, 10)), RED)
    c.put(c.mask(lambda p: (p.rect(bx - 5, by - 6, bx + 3, by + 6), p.ring(bx + 6, by, 3.5, 1.5))), (236, 228, 210))
    # The original game-supplied notice text keeps its clear central area.
    c.put(c.mask(lambda p: (p.rect(nb0, 397, nb1, 399), p.rect(nb0, 462, nb1, 464))), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.3) for x in (nb0 + 4, nb1 - 4) for y in (402, 459)]), (171, 140, 87))


def pantry_walk(c):
    """Draw the pantry steps, the service walks, and the menu board."""
    c.put(c.mask(box(467, 231, 853, 267)), WOOD)
    c.put(c.mask(box(471, 235, 849, 263)), (45, 43, 38))
    for x0, x1 in ((336, 448), (1168, 1248)):
        c.put(c.mask(box(x0, 448, x1, FLOOR)), WOOD)
        c.put(c.mask(lambda p: [
            p.rect(x, 450, x + 2, FLOOR) for x in range(x0 + 15, x1 - 6, 16)
        ]), WOOD_DARK)
        c.put(c.mask(lambda p: (
            p.line([(x0 + 5, 505), (x1 - 5, 458)], 4),
            p.rect(x0, 450, x1, 455),
        )), WOOD_LIGHT)
        edge_line(c, x0, x1, 448, (172, 130, 86), 2)
    for x0, x1, y in ((352, 480, 384), (496, 864, 352), (880, 1168, 384)):
        beam = IRON if y == 352 else WOOD_DARK
        c.put(c.mask(lambda p: [
            p.line([(x - 12, y + 12), (x, y + 37), (x + 12, y + 12)], 3)
            for x in range(x0 + 20, x1 - 17, 92)
        ]), beam)
        c.put(c.mask(box(x0, y, x1, y + 12)), beam)
        edge_line(c, x0, x1, y, (172, 132, 94), 2)


#: The Complaints Department (`castle_godwin_complaints`): its floor,
#: ceiling, the counter (x 420..900) and its two windows.
COMPLAINTS_W, COMPLAINTS_FLOOR = 960, 384


def complaints(c, k):
    g = COMPLAINTS_FLOOR
    wall = c.mask(box(16, CEILING, COMPLAINTS_W - 16, g))
    c.put(wall, (120, 118, 100))
    c.put(wall * c.mask(lambda p: [p.rect(16, y, COMPLAINTS_W - 16, y + 1) for y in range(CEILING + 30, g, 30)]), (100, 98, 84), 0.6)
    c.put(c.mask(box(16, g - 60, COMPLAINTS_W - 16, g)), (80, 70, 60))
    # A wall clock above the waiting chairs: the queue has not moved.
    cx, cy, r = 182, 140, 29
    c.put(c.mask(lambda p: p.ellipse(cx, cy, r + 2)), (48, 43, 38))
    c.put(c.mask(lambda p: p.ellipse(cx, cy, r)), (144, 112, 77))
    c.put(c.mask(lambda p: p.ellipse(cx, cy, r - 4)), (224, 216, 190))
    c.put(c.mask(lambda p: p.ring(cx, cy, r - 4, 1)), (93, 76, 58))
    for i in range(12):
        a = i * math.pi / 6
        c.put(c.mask(lambda p: p.line([(cx + 22 * math.sin(a), cy - 22 * math.cos(a)), (cx + (18 if i % 3 == 0 else 20) * math.sin(a), cy - (18 if i % 3 == 0 else 20) * math.cos(a))], 1.4)), (55, 49, 45))
    c.put(c.mask(lambda p: (p.line([(cx - 3, cy + 2), (cx + 11, cy + 5)], 2.8), p.line([(cx, cy), (cx, cy - 19)], 1.6), p.ellipse(cx, cy, 2.2))), (43, 40, 38))
    # Painted dado, restrained trim and pilasters frame the service area.
    c.put(c.mask(box(16, g - 64, COMPLAINTS_W - 16, g - 60)), (45, 43, 43))
    c.put(c.mask(box(16, g - 63, COMPLAINTS_W - 16, g - 61)), (158, 148, 124))
    for x in (415, 657, 888):
        c.put(c.mask(box(x - 7, 110, x + 7, 319)), (94, 90, 78))
        c.put(c.mask(box(x - 5, 110, x - 2, 319)), (158, 152, 133))
    # The counter: two windows, both shuttered, CLOSED on each.
    c.put(c.mask(box(416, 320, 880, g)), WOOD_DARK)
    c.put(c.mask(box(437, 331, 869, 371)), (48, 35, 30))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.7) for x in (442, 864) for y in (336, 366)]), (171, 135, 89))
    edge_line(c, 416, 880, 320, WOOD_LIGHT, 3)
    c.put(c.mask(box(416, 325, 880, 330)), WOOD)
    # Leave the middle of the counter panel clear for the authored opening-hours label.
    c.put(c.mask(box(437, 331, 869, 333)), (157, 111, 75))
    c.put(c.mask(box(437, 369, 869, 371)), (92, 65, 48))
    for wx in (470, 690):
        c.put(c.mask(box(wx - 8, 112, wx + 168, g - 70)), WOOD_DARK)
        c.put(c.mask(box(wx - 5, 115, wx + 165, g - 73)), (151, 115, 81))
        c.put(c.mask(box(wx, 120, wx + 160, g - 76)), (38, 36, 40))
        c.put(c.mask(lambda p: [p.rect(wx + 4, y, wx + 156, y + 6) for y in range(124, int(g - 80), 8)]), (111, 113, 114))
        c.put(c.mask(lambda p: [p.rect(wx + 4, y, wx + 156, y + 1.2) for y in range(124, int(g - 80), 8)]), (177, 177, 174))
        c.put(c.mask(box(wx + 70, g - 95, wx + 90, g - 90)), (40, 40, 44))
        c.put(c.mask(lambda p: p.line([(wx + 73, g - 92), (wx + 87, g - 92)], 1.5)), (189, 157, 102))
        c.put(c.mask(box(wx + 40, 196, wx + 120, 222)), (48, 43, 40))
        c.put(c.mask(box(wx + 42, 198, wx + 118, 220)), RED)
        CG.lettering(c, 'CLOSED', wx + 80, 204, 10, (236, 228, 210))
        c.put(c.mask(box(wx - 9, g - 76, wx + 169, g - 70)), WOOD_LIGHT)
    # The ticket machine and NOW SERVING: 3.
    c.put(c.mask(box(253, 279, 379, 309)), (53, 50, 43))
    c.put(c.mask(box(314, 309, 318, 325)), IRON)
    c.put(c.mask(lambda p: (p.rect(314, g - 44, 318, g), p.rect(304, g - 4, 328, g), p.rect(306, g - 62, 326, g - 44), p.ellipse(316, g - 62, 10, 4))), RED)
    c.put(c.mask(box(312, g - 52, 320, g - 48)), (236, 228, 210))
    c.put(c.mask(lambda p: p.poly([(318, g - 50), (326, g - 46), (324, g - 40), (316, g - 44)])), (236, 228, 210))
    c.put(c.mask(box(560, 60, 740, 104)), (45, 43, 42))
    c.put(c.mask(box(563, 63, 737, 101)), (20, 20, 24))
    c.put(c.mask(box(688, 65, 731, 99)), (29, 25, 26))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.2) for x in (565, 735) for y in (65, 99)]), (141, 136, 125))
    c.put(c.mask(lambda p: (p.line([(700, 70), (712, 66), (716, 76), (708, 82), (716, 88), (712, 98), (700, 94)], 3))), (255, 120, 60))
    c.put(c.mask(box(306, g - 62, 326, g - 59)), (226, 122, 85))
    c.put(c.mask(box(309, g - 55, 323, g - 47)), (50, 43, 42))
    c.put(c.mask(box(312, g - 52, 320, g - 49)), PAPER)
    c.put(c.mask(box(312, g - 43, 320, g - 41)), (210, 159, 89))
    # Chairs in a queue, a drift of forms, the suggestions box padlocked.
    for x in range(80, 280, 46):
        c.put(c.mask(lambda p: (p.rect(x, g - 30, x + 30, g - 26), p.rect(x + 26, g - 56, x + 30, g - 26), p.rect(x + 2, g - 26, x + 5, g), p.rect(x + 25, g - 26, x + 28, g))), (90, 96, 110))
    for x in range(80, 280, 46):
        c.put(c.mask(box(x - 1, g - 31, x + 31, g - 27)), (134, 124, 106))
        c.put(c.mask(box(x + 18, g - 55, x + 30, g - 39)), (100, 109, 120))
        c.put(c.mask(box(x + 18, g - 55, x + 29, g - 53)), (170, 174, 179))
        c.put(c.mask(lambda p: p.line([(x + 4, g - 10), (x + 26, g - 10)], 2)), (72, 73, 79))
    rng = c.rand("forms")
    c.put(c.mask(box(898, 210, 932, 351)), WOOD_DARK)
    for i in range(26):
        x, y = rng.uniform(910, 921), 345 - i * 5
        c.put(c.mask(lambda p: p.rect(x - 10, y, x + 10, y + 4)), (226, 214, 180))
    for x0, x1 in ((368, 416), (880, 944)):
        c.put(c.mask(box(x0, 352, x1, g)), WOOD)
        c.put(c.mask(lambda p: p.line([(x0 + 5, g - 4), (x1 - 6, 357)], 3)), WOOD_LIGHT)
        edge_line(c, x0, x1, 352, WOOD_LIGHT, 2)
    # The suggestions box stands on the west crate.
    c.put(c.mask(box(380, 272, 386, 320)), WOOD_DARK)
    c.put(c.mask(box(332, 239, 436, 274)), (53, 50, 43))
    c.put(c.mask(box(360, g - 64, 400, g - 34)), WOOD)
    c.put(c.mask(box(372, g - 66, 388, g - 62)), (20, 20, 20))
    c.put(c.mask(lambda p: (p.line([(360, g - 49), (400, g - 49)], 2), p.ring(380, g - 38, 5, 2))), (160, 160, 170))
    c.put(c.mask(box(374, g - 39, 386, g - 29)), (169, 137, 73))
    c.put(c.mask(box(377, g - 37, 383, g - 31)), (210, 177, 97))
    c.put(c.mask(lambda p: (p.ellipse(380, g - 34, 1.2), p.rect(379.5, g - 34, 380.5, g - 31))), (48, 37, 29))


PIECES: Dict[str, Piece] = {
    "complaints_room": Piece((16, CEILING, COMPLAINTS_W - 16, COMPLAINTS_FLOOR), complaints),
    "castle_kitchen_pantry": Piece((350, 365, 482, 444), pantry_shelves),
    "castle_kitchen_sacks": Piece((278, FLOOR - 47, 344, FLOOR), pantry_sacks),
    "castle_kitchen_porter_desk": Piece((146, FLOOR - 54, 254, FLOOR), porter_desk),
    "castle_kitchen_keys": Piece((158, 378, 232, 432), porter_keys),
    "castle_kitchen_table": Piece((858, FLOOR - 33, 1162, FLOOR), kitchen_table),
    "castle_kitchen_benches": Piece((848, FLOOR - 20, 1172, FLOOR), kitchen_benches),
    "castle_kitchen_mugs": Piece((892, FLOOR - 44, 1110, FLOOR - 31), kitchen_mugs),
    "castle_kitchen_notice": Piece((866, 395, 1154, 467), kitchen_notice),
    "castle_kitchens_room": Piece((16, CEILING, W - 16, FLOOR), room),
    "castle_kitchens_fire": TL.body((572, 440, 748, 512), TL.loop(hearth_fire, TL.FIRE[0]), frames=12, frame_ms=80),
    "castle_kitchens_steam": TL.body((636, 380, 692, 446), TL.loop(pot_steam), frames=14, frame_ms=110),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
