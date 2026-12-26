"""Morinu's house inside (`ninja_village_morinu_house`, PvN dimension): the
house of a spirit hunter who lives with six dogs.

Each piece is one thing, drawn from its own top left with its foot on the
bottom of its frame, and the room places them (`make_specs.py`, `house`):

- `morinu_wall_bay`: 160 of the wall, 352 high: clay plaster over cedar
  boards, between two halves of a post, with the ceiling's beams.
- `morinu_moon_window` and `morinu_shoji`: what lets the light in.
- `morinu_hearth` (its logs; the engine makes the fire) and
  `morinu_pot_hook`, the kettle over it; `morinu_tea_table` with her own
  black iron teapot.
- her work: `morinu_talisman_desk`, `morinu_ofuda_line`, `morinu_arms_rack`.
- the hint of the wood: `morinu_herbs`, `morinu_oak_pot`.
- the dogs: `morinu_dog_bed`, `morinu_dog_bowls`, `morinu_robot_dock`, and
  `morinu_door_shelf` of sandals and toys.
- `morinu_step_chest`, a stair of drawers to the loft, and `morinu_futon`.

Animations: ``idle``, 1 frame. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import edge_line
from .ninja_village_props import PAL

BAY_W, BAY_H = 160, 352
TIMBER = (52, 36, 28)
TIMBER_LIGHT = (112, 78, 54)
TIMBER_DARK = (31, 21, 18)
CEDAR = (124, 82, 54)
CEDAR_LIGHT = (170, 120, 80)
CLAY = (206, 182, 142)
PAPER = (240, 232, 210)
INK = (32, 28, 32)
RED = (184, 44, 40)
IRON = (46, 48, 56)
IRON_LIGHT = (112, 118, 132)
STEEL = (214, 220, 230)
TATAMI = (170, 166, 110)
STRAW = (206, 178, 116)
STRAW_DARK = (142, 110, 66)
INDIGO = (54, 72, 112)
INDIGO_LIGHT = (98, 120, 164)
LEAF = (92, 134, 70)
LEAF_LIGHT = (150, 186, 104)
LEAF_DARK = (52, 84, 50)
GOLD = (206, 166, 84)
CYAN = (96, 226, 232)


def grain(c, tag, x0, y0, x1, y1, colour, n=12, a=.6):
    """Short streaks of the wood along a board."""
    r = c.rand(tag)
    c.put(c.mask(box(x0, y0, x1, y1)) * c.mask(lambda p: [p.rect(x, y, x + r.uniform(8, 26), y + .7) for x, y in
          ((r.uniform(x0 - 6, x1), r.uniform(y0, y1)) for _ in range(n))]), colour, a)


def board(c, x0, y0, x1, y1, colour=CEDAR, tag="board"):
    """A plank: its lit top edge, its dark under edge, its grain."""
    c.put(c.mask(box(x0, y0, x1, y1)), colour)
    grain(c, (tag, x0, y0), x0, y0 + 1, x1, y1 - 1, scale(colour, .78), int((x1 - x0) / 9) + 2)
    c.put(c.mask(box(x0, y0, x1, y0 + 1.2)), mix(colour, (255, 226, 180), .4))
    c.put(c.mask(box(x0, y1 - 1.2, x1, y1)), scale(colour, .6))


def wall_bay(c, _k):
    g = BAY_H
    wall = c.mask(box(0, 0, BAY_W, g))
    c.paint(wall, c.ramp([(0, scale(CLAY, .62)), (90, scale(CLAY, .9)), (200, CLAY), (g, scale(CLAY, .92))]))
    c.tone(wall * (c.noise("clay", 9, 16, 3) - .5), .13)
    straw = c.rand("straw")
    c.put(wall * c.mask(lambda p: [p.line([(x, y), (x + straw.uniform(-5, 5), y + straw.uniform(-3, 3))], .7) for x, y in
          ((straw.uniform(0, BAY_W), straw.uniform(30, g - 90)) for _ in range(44))]), (166, 136, 92), .55)
    # The low wall of cedar boards, and the edge of the mats.
    for x in range(8, 152, 24):
        c.put(c.mask(box(x, g - 84, x + 24, g - 6)), scale(CEDAR, .66 + .05 * ((x // 24) % 3)))
        grain(c, ("low", x), x, g - 80, x + 24, g - 6, scale(CEDAR, .48), 5)
        c.put(c.mask(box(x, g - 84, x + 1.2, g - 6)), TIMBER_DARK)
    c.put(c.mask(box(0, g - 90, BAY_W, g - 82)), TIMBER)
    c.put(c.mask(box(0, g - 90, BAY_W, g - 88.6)), TIMBER_LIGHT)
    c.put(c.mask(box(0, g - 6, BAY_W, g)), TATAMI)
    c.put(c.mask(lambda p: (p.rect(0, g - 6, BAY_W, g - 4.8), p.rect(78.5, g - 6, 81.5, g))), (60, 60, 40))
    # The beams under the roof: one along the wall, and the round ends of
    # the rafters that rest on it.
    c.put(c.mask(box(0, 0, BAY_W, 8)), TIMBER_DARK)
    for x in (40, 80, 120):
        c.put(c.mask(lambda p: p.ellipse(x, 14, 9, 9)), TIMBER)
        c.put(c.mask(lambda p: p.ellipse(x, 14, 7.4, 7.4)), CEDAR)
        c.put(c.mask(lambda p: (p.ring(x, 14, 5, .8), p.ring(x, 14, 2.4, .8))), TIMBER)
    board(c, 0, 24, BAY_W, 42, TIMBER_LIGHT, "beam")
    c.put(c.mask(box(0, 42, BAY_W, 50)) * wall, scale(CLAY, .55), .5)
    # The halves of the posts.
    for x0, x1, lit in ((0, 8, False), (152, 160, True)):
        c.put(c.mask(box(x0, 0, x1, g)), TIMBER)
        if lit:
            c.put(c.mask(box(x0, 0, x0 + 1.5, g)), TIMBER_LIGHT)
        else:
            c.put(c.mask(box(x1 - 1.5, 0, x1, g)), TIMBER_DARK)


def moon_window(c, _k):
    """A round window on the bamboo: 112 across."""
    m = 56
    pane = c.mask(lambda p: p.ellipse(m, m, 50, 50))
    c.put(c.mask(lambda p: p.ellipse(m, m, 56, 56)), TIMBER)
    c.put(c.mask(lambda p: p.ring(m, m, 54.6, 1.4)), TIMBER_LIGHT)
    c.paint(pane, c.ramp([(6, (186, 214, 208)), (60, (222, 232, 206)), (106, (178, 204, 160))]))
    r = c.rand("bamboo")
    for x, w, shade in ((22, 4, .75), (38, 6, 1.), (63, 5, .85), (84, 7, 1.)):
        stem = mix((206, 222, 190), LEAF, shade * .8)
        c.put(pane * c.mask(box(x - w / 2, 0, x + w / 2, 112)), stem)
        c.put(pane * c.mask(box(x - w / 2, 0, x - w / 2 + 1.2, 112)), mix(stem, (255, 255, 230), .45))
        c.put(pane * c.mask(lambda p: [p.rect(x - w / 2 - .6, y, x + w / 2 + .6, y + 1.2) for y in range(int(r.uniform(4, 16)), 112, 25)]), scale(stem, .7))
        for _ in range(5):
            y, side, long = r.uniform(10, 96), r.choice((-1, 1)), r.uniform(9, 15)
            c.put(pane * c.mask(lambda p: p.poly([(x, y), (x + side * long * .5, y + long * .2 - 1.6), (x + side * long, y + long * .55), (x + side * long * .45, y + long * .3 + 1.6)])),
                  scale(LEAF, .8 + .3 * shade))
    c.put(c.mask(lambda p: (p.line([(m - 50, m + 13), (m + 50, m + 13)], 2.6), p.line([(m + 15, 5), (m + 15, 107)], 2.6))) * pane, TIMBER)


def shoji(c, _k):
    """Two sliding screens of paper with the day behind them: 128 x 236."""
    w, h = 128, 236
    c.put(c.mask(box(0, 0, w, h)), TIMBER)
    c.put(c.mask(box(0, 0, w, 1.4)), TIMBER_LIGHT)
    paper = c.mask(lambda p: (p.rect(6, 8, 62, h - 44), p.rect(66, 8, 122, h - 44)))
    c.paint(paper, c.ramp([(8, (228, 214, 180)), (110, (250, 240, 214)), (h - 44, (234, 214, 174))]))
    # The shadow of a branch outside.
    c.put(paper * c.mask(lambda p: (p.line([(128, 40), (96, 62), (70, 66), (40, 90)], 2.4), p.line([(96, 62), (84, 92)], 1.6),
                                    [p.ellipse(x, y, 6, 3.4) for x, y in ((100, 70), (84, 96), (76, 60), (60, 82), (42, 96), (50, 76), (90, 52))]), blur=1.2), (176, 172, 130), .5)
    c.put(c.mask(lambda p: ([p.rect(x - .8, 8, x + .8, h - 44) for x in (24.7, 43.3, 84.7, 103.3)],
                            [p.rect(6, y - .8, 122, y + .8) for y in range(36, h - 44, 28)])), CEDAR)
    c.put(c.mask(box(62, 8, 66, h - 8)), TIMBER)
    for x in (6, 66):
        board(c, x, h - 42, x + 56, h - 6, CEDAR, "shoji")
    c.put(c.mask(lambda p: [p.ellipse(x, 130, 2, 5) for x in (57, 71)]), INK)


def hearth(c, _k):
    """The sunken hearth: its frame, its ash, and three logs. 96 x 24."""
    board(c, 0, 14, 96, 24, TIMBER_LIGHT, "hearth")
    c.put(c.mask(lambda p: p.poly([(8, 15), (20, 9), (76, 9), (88, 15)])), (150, 142, 134))
    c.put(c.mask(lambda p: p.ellipse(48, 11, 26, 3)), (186, 180, 170))
    for (x0, y0), (x1, y1) in (((28, 12), (62, 8)), ((36, 7), (70, 12)), ((40, 12), (54, 3))):
        c.put(c.mask(lambda p: p.line([(x0, y0), (x1, y1)], 6)), TIMBER_DARK)
        c.put(c.mask(lambda p: p.line([(x0, y0 - 1), (x1, y1 - 1)], 2)), (96, 62, 44))
        c.put(c.mask(lambda p: p.ellipse(x1, y1, 2.6, 2.8)), (190, 90, 44))


def smoke_window(c, _k):
    """The long slatted window high over a hearth, where its smoke goes out:
    112 x 44, with soot on the wood and the sky between the slats."""
    w, h = 112, 44
    c.put(c.mask(box(0, 0, w, h)), TIMBER_DARK)
    board(c, 0, 0, w, 6, TIMBER, "smoke head")
    board(c, 0, h - 6, w, h, TIMBER, "smoke sill")
    c.paint(c.mask(box(6, 6, w - 6, h - 6)), c.ramp([(6, (150, 184, 206)), (h - 6, (214, 222, 214))]))
    for y in range(8, h - 8, 7):
        c.put(c.mask(lambda p: p.poly([(6, y + 1), (w - 6, y + 1), (w - 6, y + 4), (6, y + 4)])), CEDAR)
        c.put(c.mask(box(6, y + 1, w - 6, y + 1.8)), CEDAR_LIGHT)
        c.put(c.mask(box(6, y + 3.4, w - 6, y + 4.2)), TIMBER_DARK)
    for x in (0, 53, w - 6):
        board(c, x, 0, x + 6, h, TIMBER, ("smoke post", x))
    c.tone(c.mask(lambda p: p.ellipse(w / 2, 0, 50, 22), blur=8), -.35)


def pot_hook(c, _k):
    """The pole of the pot hook from the beam, its wooden fish that holds it
    at its height, and the kettle. 48 x 296."""
    c.put(c.mask(box(22, 0, 26, 226)), CEDAR)
    c.put(c.mask(box(22, 0, 23, 226)), CEDAR_LIGHT)
    for y in range(24, 210, 38):
        c.put(c.mask(box(21, y, 27, y + 3)), TIMBER)
    # The fish.
    c.put(c.mask(lambda p: (p.ellipse(22, 190, 17, 6.4), p.poly([(35, 190), (47, 182), (44, 190), (47, 198)]))), CEDAR)
    c.put(c.mask(lambda p: ([p.line([(x, 186), (x + 3, 190), (x, 194)], .9) for x in (16, 21, 26, 31)], p.ellipse(9.5, 188.6, 1.3))), TIMBER_DARK)
    c.put(c.mask(lambda p: p.line([(10, 185.4), (22, 183.8), (33, 186)], 1)), CEDAR_LIGHT)
    c.put(c.mask(lambda p: p.line([(24, 224), (24, 232), (20, 236), (24, 240), (28, 236)], 2)), IRON)
    # The kettle: its bail, its lid, its round belly.
    c.put(c.mask(lambda p: p.line([(9, 264), (10, 248), (24, 238), (38, 248), (39, 264)], 2)), IRON)
    c.put(c.mask(lambda p: (p.ellipse(24, 274, 20, 15), p.rect(12, 257, 36, 266), p.poly([(40, 272), (47, 260), (44, 258), (36, 266)]))), IRON)
    c.put(c.mask(lambda p: (p.ellipse(24, 257, 12, 3), p.ellipse(24, 253, 2.6, 2.4))), IRON_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.1) for y in (270, 276, 282) for x in range(8 + (y % 4), 41, 6)]), (70, 72, 82))
    c.put(c.mask(lambda p: p.line([(9, 270), (13, 263), (20, 260)], 1.6)), IRON_LIGHT)


def cushion(c, x0, x1, y0, y1, colour):
    c.put(c.mask(lambda p: (p.rect(x0 + 3, y0, x1 - 3, y1), p.ellipse(x0 + 3, (y0 + y1) / 2, 3, (y1 - y0) / 2), p.ellipse(x1 - 3, (y0 + y1) / 2, 3, (y1 - y0) / 2))), colour)
    c.put(c.mask(box(x0 + 3, y0, x1 - 3, y0 + 1.4)), mix(colour, (255, 255, 255), .35))


def tea_table(c, _k):
    """Her low table: a black iron teapot, two cups of clay, a rice cake
    with a bite out of it (a dog's). 132 x 48, with a cushion at each end."""
    cushion(c, 0, 26, 40, 48, INDIGO)
    cushion(c, 106, 132, 40, 48, INDIGO)
    for x in (30, 96):
        board(c, x, 32, x + 6, 48, TIMBER, "leg")
    board(c, 24, 25, 108, 32, CEDAR, "table")
    # The teapot: squat, ribbed, a bail of iron over it.
    c.put(c.mask(lambda p: p.line([(48, 14), (50, 3), (60, 0.8), (70, 3), (72, 14)], 1.8)), IRON)
    c.put(c.mask(lambda p: (p.ellipse(60, 18, 14, 7.4), p.poly([(72, 18), (81, 11), (79, 9), (69, 14)]), p.rect(52, 23, 68, 25.4))), IRON)
    c.put(c.mask(lambda p: (p.ellipse(60, 11, 7, 1.8), p.ellipse(60, 8.6, 1.8, 1.6))), IRON_LIGHT)
    c.put(c.mask(lambda p: [p.line([(x, 13), (x + (x - 60) * .1, 23)], .8) for x in range(50, 72, 4)]), (76, 80, 92))
    for x in (36, 90):
        c.put(c.mask(lambda p: p.poly([(x - 5, 17), (x + 5, 17), (x + 4, 25), (x - 4, 25)])), (168, 112, 82))
        c.put(c.mask(lambda p: p.ellipse(x, 17, 5, 1.4)), (126, 148, 84))
        c.put(c.mask(lambda p: p.line([(x - 4, 19), (x - 3.4, 24)], 1)), (216, 166, 130))


def desk(c, _k):
    """Where she writes her talismans: a low desk, slips of paper, the ink
    stone, the brush on its rest, the red seal. 116 x 52."""
    for x in (6, 102):
        board(c, x, 26, x + 8, 52, TIMBER, "leg")
    board(c, 14, 30, 102, 42, CEDAR, "drawer")
    c.put(c.mask(lambda p: [p.ellipse(x, 36, 1.8) for x in (36, 80)]), GOLD)
    c.put(c.mask(box(57.4, 30, 58.6, 42)), TIMBER)
    board(c, 0, 20, 116, 27, TIMBER_LIGHT, "top")
    for k in range(5):
        c.put(c.mask(box(12 + (k % 2), 18.4 - k * 1.8, 34 + (k % 2), 20 - k * 1.8)), scale(PAPER, .86 + .035 * k))
    # The slip she is writing, propped up.
    c.put(c.mask(lambda p: p.poly([(44, 20), (47, 1), (57, 2), (54, 20)])), PAPER)
    c.put(c.mask(lambda p: (p.line([(51.6, 5), (50, 13)], 1.4), p.line([(48.8, 9), (53.4, 9.6)], 1.1))), INK)
    c.put(c.mask(lambda p: p.rect(47.6, 15, 51, 18)), RED)
    c.put(c.mask(box(64, 16, 82, 20)), INK)
    c.put(c.mask(box(66, 16, 80, 17)), (70, 72, 92))
    c.put(c.mask(lambda p: p.line([(88, 19), (91, 14), (94, 19)], 1.6)), TIMBER)
    c.put(c.mask(lambda p: p.line([(84, 17), (108, 8)], 2)), STRAW)
    c.put(c.mask(lambda p: p.poly([(86, 14.8), (87, 17.4), (79, 19)])), INK)
    c.put(c.mask(box(100, 12, 107, 20)), RED)


def ofuda_line(c, _k):
    """Talismans hung up to dry along a cord of straw. 168 x 52."""
    pts = [(x, 4 + 7 * (1 - ((x - 84) / 84) ** 2)) for x in range(0, 169, 8)]
    c.put(c.mask(lambda p: p.line(pts, 2.4)), STRAW_DARK)
    c.put(c.mask(lambda p: p.line([(x, y - .5) for x, y in pts], 1)), STRAW)
    c.put(c.mask(lambda p: [p.ellipse(x, 4, 3) for x in (3, 165)]), TIMBER)
    r = c.rand("slips")
    for x in range(20, 156, 21):
        y = 4 + 7 * (1 - ((x - 84) / 84) ** 2)
        a, long = r.uniform(-.09, .09), r.uniform(30, 36)

        def at(u, v):
            return x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)

        c.put(c.mask(lambda p: p.poly([at(-6, 0), at(6, 0), at(6, long), at(-6, long)])), scale(PAPER, .8))
        c.put(c.mask(lambda p: p.poly([at(-5.4, .4), at(5.4, .4), at(5.4, long - .7), at(-5.4, long - .7)])), PAPER)
        c.put(c.mask(lambda p: p.poly([at(-3.6, 3), at(3.6, 3), at(3.6, 7), at(-3.6, 7)])), RED)
        c.put(c.mask(lambda p: (p.line([at(0, 10), at(r.uniform(-1, 1), long - 11)], 1.5), p.line([at(-3, 14), at(3, 13)], 1.1), p.line([at(-2.6, 19), at(2.6, 18.4)], 1.1))), INK)
        c.put(c.mask(lambda p: p.ellipse(*at(0, long - 6), 2.6)), RED)
        c.put(c.mask(lambda p: p.rect(x - 1.2, y - 2, x + 1.2, y + 2.4)), CEDAR_LIGHT)


def herbs(c, _k):
    """Bundles from the wood, tied and hung to dry from a pole. 136 x 74."""
    for x in (10, 126):
        c.put(c.mask(lambda p: p.line([(x, 0), (x, 12)], 1.4)), STRAW_DARK)
    board(c, 0, 9, 136, 14, CEDAR, "pole")
    r = c.rand("herbs")
    looks = ((LEAF, LEAF_LIGHT, 50), ((142, 120, 74), (190, 166, 104), 42), (LEAF_DARK, LEAF, 56), ((122, 104, 150), (172, 152, 196), 44), (LEAF, LEAF_LIGHT, 48))
    for k, (dark, light, long) in enumerate(looks):
        x = 18 + k * 25
        c.put(c.mask(lambda p: [p.line([(x + s * 2, 14), (x + s * 1.2, 24), (x + s * 5, 14 + long * .7)], 1) for s in (-1, 0, 1)]), scale(dark, .7))
        for _ in range(26):
            t = r.uniform(.35, 1.)
            lx, ly = x + r.uniform(-9, 9) * t, 14 + long * t
            c.put(c.mask(lambda p: p.ellipse(lx, ly, r.uniform(1.6, 2.6), r.uniform(2.6, 4.4))), light if r.random() < .35 else dark)
        c.put(c.mask(box(x - 3.4, 20, x + 3.4, 25)), STRAW)
        c.put(c.mask(box(x - 3.4, 22, x + 3.4, 23)), STRAW_DARK)


def arms_rack(c, _k):
    """Her arms on the wall: the straight blade in its scabbard, the iron
    claws, the coil of her line with its hook. 132 x 84."""
    board(c, 0, 0, 132, 8, TIMBER_LIGHT, "rail")
    board(c, 0, 76, 132, 84, TIMBER_LIGHT, "rail")
    for x in (4, 122):
        board(c, x, 0, x + 6, 84, TIMBER, "side")
    # The blade, on two pegs.
    c.put(c.mask(lambda p: [p.rect(x, 24, x + 4, 32) for x in (30, 96)]), CEDAR_LIGHT)
    c.put(c.mask(box(48, 16, 118, 23)), INK)
    c.put(c.mask(box(48, 16, 118, 17.4)), IRON_LIGHT)
    c.put(c.mask(box(112, 16, 118, 23)), GOLD)
    c.put(c.mask(box(14, 16, 46, 23)), (112, 26, 32))
    c.put(c.mask(lambda p: [p.poly([(x, 16), (x + 3, 16), (x + 6, 23), (x + 3, 23)]) for x in range(16, 42, 6)]), RED)
    c.put(c.mask(box(45, 12, 49, 27)), IRON)
    c.put(c.mask(lambda p: p.line([(56, 23), (58, 34), (64, 36), (62, 24)], 1.6)), RED)
    # The claws: a band and three hooks.
    c.put(c.mask(lambda p: [p.rect(x, 40, x + 3, 45) for x in (24, 50)]), CEDAR_LIGHT)
    for width, colour in ((4.2, INK), (2.4, STEEL)):
        c.put(c.mask(lambda p: [p.line([(x, 50), (x, 62), (x + 5, 72)], width) for x in (28, 38, 48)]), colour)
    c.put(c.mask(box(22, 45, 54, 53)), IRON)
    c.put(c.mask(box(22, 45, 54, 46.4)), IRON_LIGHT)
    # The coil.
    c.put(c.mask(box(92, 36, 95, 44)), CEDAR_LIGHT)
    for rr, colour in ((17, STRAW_DARK), (13.5, STRAW), (10, STRAW_DARK)):
        c.put(c.mask(lambda p: p.ring(93.5, 55, rr, 4)), colour)
    c.put(c.mask(lambda p: p.line([(108, 58), (113, 66), (109, 72), (104, 69)], 2.6)), IRON_LIGHT)


def dog_bed(c, _k):
    """A dog's bed: a ring of straw rope, a cushion with paw marks, and the
    dent of the dog. 92 x 26."""
    c.put(c.mask(lambda p: p.ellipse(46, 13, 41, 8)), scale(INDIGO, .8))
    c.put(c.mask(lambda p: p.ellipse(46, 13, 36, 5)), INDIGO)
    c.put(c.mask(lambda p: p.ellipse(52, 13.4, 20, 2.6)), scale(INDIGO, .72))
    for x, y in ((24, 11), (74, 11.6)):
        c.put(c.mask(lambda p: (p.ellipse(x, y, 2.2, 1.4), [p.ellipse(x + d, y - 2, .9, .7) for d in (-2, 0, 2)])), INDIGO_LIGHT)
    # The rope, its near side over the cushion.
    c.put(c.mask(lambda p: p.poly([(1, 12), (91, 12), (92, 18), (84, 23), (68, 26), (24, 26), (8, 23), (0, 18)])), STRAW)
    c.put(c.mask(lambda p: p.ellipse(46, 13, 36, 4)), INDIGO)
    c.put(c.mask(lambda p: p.ellipse(52, 13, 20, 2.4)), scale(INDIGO, .72))
    c.put(c.mask(lambda p: [p.line([(x, 25.4 - abs(x - 46) * .09), (x + 5, 17.4 - abs(x - 46) * .06)], 1.4) for x in range(8, 84, 7)]), STRAW_DARK)


def dog_bowls(c, _k):
    """Three bowls: two of supper, and one of bolts. 104 x 20."""
    for k, colour in enumerate((RED, INDIGO, LEAF_DARK)):
        x = 17 + k * 35
        if k < 2:
            c.put(c.mask(lambda p: [p.ellipse(x + d, 7 - (d % 3) * .7, 3.6, 3) for d in (-8, -3, 2, 7)]), (122, 78, 50))
            c.put(c.mask(lambda p: [p.ellipse(x + d, 5, 1.6, 1.2) for d in (-6, 1, 7)]), (170, 116, 76))
        else:
            for d in (-8, -2, 5):
                c.put(c.mask(lambda p: (p.poly([(x + d + 3.4 * math.cos(q * math.pi / 3), 5 + 3.4 * math.sin(q * math.pi / 3)) for q in range(6)]))), IRON_LIGHT)
                c.put(c.mask(lambda p: p.ellipse(x + d, 5, 1.3)), INK)
        c.put(c.mask(lambda p: p.poly([(x - 14, 7), (x + 14, 7), (x + 16, 20), (x - 16, 20)])), colour)
        c.put(c.mask(box(x - 14, 7, x + 14, 8.6)), mix(colour, (255, 255, 255), .45))
        c.put(c.mask(lambda p: (p.ellipse(x, 15.4, 3, 2), [p.ellipse(x + d, 11.8, 1.2, 1) for d in (-3, 0, 3)])), PAPER)


def robot_dock(c, _k):
    """Where the robot dogs charge: three pads on one cedar board, a lamp for
    each, and the cable. 168 x 58."""
    c.put(c.mask(lambda p: p.line([(158, 50), (165, 40), (164, 14), (156, 6), (146, 8)], 2.6)), INK)
    board(c, 0, 48, 162, 58, TIMBER_LIGHT, "dock")
    for k in range(3):
        x = 28 + k * 52
        c.put(c.mask(lambda p: p.poly([(x - 20, 49), (x - 17, 43), (x + 17, 43), (x + 20, 49)])), IRON)
        c.put(c.mask(box(x - 17, 43, x + 17, 44.4)), IRON_LIGHT)
        # The back of the pad: a paper lantern's frame, with its charge lamp.
        c.put(c.mask(lambda p: p.poly([(x - 9, 43), (x - 7, 16), (x + 7, 16), (x + 9, 43)])), TIMBER)
        c.put(c.mask(lambda p: p.poly([(x - 6.6, 41), (x - 5, 18), (x + 5, 18), (x + 6.6, 41)])), PAPER)
        c.light(c.mask(lambda p: p.ellipse(x, 27, 9, 10), blur=4), CYAN, .35)
        c.put(c.mask(lambda p: p.poly([(x + 1.4, 20), (x - 3.4, 30), (x - .2, 30), (x - 1.6, 38), (x + 3.6, 27), (x + .4, 27)])), (38, 158, 172))
        c.put(c.mask(box(x - 10, 12, x + 10, 17)), TIMBER)
        c.put(c.mask(box(x - 10, 12, x + 10, 13.2)), TIMBER_LIGHT)
        c.put(c.mask(lambda p: (p.ellipse(x - 13, 46.5, 1.4), p.ellipse(x + 13, 46.5, 1.4))), CYAN)


def door_shelf(c, _k):
    """The shelf by the door: her sandals and split-toed socks, a ball, a rope
    to pull, and folded cloths for wet paws. 96 x 52."""
    for x in (0, 90):
        board(c, x, 6, x + 6, 52, TIMBER, "side")
    for y in (22, 46):
        board(c, 4, y, 92, y + 5, CEDAR, "shelf")
    board(c, 0, 0, 96, 6, CEDAR, "top")
    # The dogs' things: a ball, a knotted rope, the cloths.
    c.put(c.mask(lambda p: p.ellipse(16, 16, 6, 6)), RED)
    c.put(c.mask(lambda p: (p.line([(11, 14), (16, 16.6), (21.4, 14)], 1.3), p.ellipse(14, 12.6, 1.4))), (240, 150, 130))
    c.put(c.mask(lambda p: (p.line([(30, 19), (38, 16.6), (48, 19)], 3.6), p.ellipse(31, 18.4, 3.4), p.ellipse(47, 18.4, 3.4))), STRAW)
    c.put(c.mask(lambda p: [p.line([(x, 15.6), (x + 2, 20)], 1) for x in (35, 38.4, 42)]), STRAW_DARK)
    for k, colour in enumerate((INDIGO, PAPER, INDIGO_LIGHT)):
        cushion(c, 58, 86, 18 - k * 4, 22 - k * 4, colour)
    # Her sandals, and her split-toed socks.
    for x in (9, 25):
        c.put(c.mask(box(x, 43, x + 15, 46)), STRAW)
        c.put(c.mask(lambda p: p.line([(x + 3, 43), (x + 9, 38), (x + 12, 43)], 1.4)), RED)
    for x in (52, 70):
        c.put(c.mask(lambda p: (p.rect(x, 35, x + 7, 45), p.ellipse(x + 8, 43, 5, 2.8))), PAPER)
        c.put(c.mask(lambda p: (p.line([(x + 9.4, 41), (x + 9.4, 45)], .9), p.line([(x, 38), (x + 7, 38)], .8))), scale(PAPER, .66))


#: The step chest's treads, from its left: (x0, x1, top), of 128 x 96.
CHEST_STEPS = ((0, 64, 48), (64, 128, 0))


def step_chest(c, _k):
    """A stair of drawers: two treads, walked on, 48 apart."""
    for x0, x1, top in CHEST_STEPS:
        c.put(c.mask(box(x0, top, x1, 96)), TIMBER)
        rows = (96 - top) // 24
        for k in range(rows):
            y = top + 5 + k * ((91 - top) / rows)
            half = (x0 + x1) / 2
            spans = ((x0 + 4, half - 1), (half + 1, x1 - 4)) if k % 2 else ((x0 + 4, x1 - 4),)
            for a, b in spans:
                board(c, a, y, b, y + (91 - top) / rows - 3, CEDAR, "drawer")
                m, my = (a + b) / 2, y + (91 - top) / rows / 2 - 1.5
                c.put(c.mask(lambda p: p.ellipse(m, my - 1, 4.6)), IRON)
                c.put(c.mask(lambda p: p.line([(m - 3, my), (m - 2, my + 4), (m + 2, my + 4), (m + 3, my)], 1.3)), IRON_LIGHT)
        c.put(c.mask(lambda p: [p.poly([(x, y), (x + 7 * s, y), (x, y + 7 * v)]) for x, s in ((x0, 1), (x1, -1)) for y, v in ((top + 4, 1), (96, -1))]), IRON)
        edge_line(c, x0, x1, top, CEDAR_LIGHT, 4)


def futon(c, _k):
    """Her futon, made: the mattress, the quilt of indigo with white leaves,
    a pillow, and a dog's toy left on it. 148 x 28."""
    cushion(c, 0, 148, 18, 28, (226, 222, 212))
    c.put(c.mask(lambda p: (p.rect(40, 9, 144, 25), p.ellipse(40, 17, 6, 8), p.ellipse(143, 17, 5, 8))), INDIGO)
    c.put(c.mask(box(40, 9, 143, 10.6)), INDIGO_LIGHT)
    c.put(c.mask(lambda p: (p.rect(34, 10, 46, 25))), PAPER)
    for x in range(58, 140, 18):
        c.put(c.mask(lambda p: (p.poly([(x - 6, 17), (x, 13.6), (x + 6, 17), (x, 20.4)]), p.line([(x - 8, 17), (x + 5, 17)], .8))), INDIGO_LIGHT)
    cushion(c, 6, 32, 9, 18, PAPER)
    c.put(c.mask(lambda p: (p.line([(110, 5), (126, 5)], 4), [p.ellipse(x, y, 3) for x in (109, 127) for y in (3, 7)])), (232, 214, 176))


def oak_pot(c, _k):
    """A young oak in a pot of clay. 72 x 104."""
    c.put(c.mask(lambda p: (p.line([(36, 82), (34, 58), (38, 40), (36, 22)], 4), p.line([(35, 60), (20, 44)], 2.4), p.line([(37, 48), (54, 34)], 2.4))), TIMBER_LIGHT)
    c.put(c.mask(lambda p: p.line([(35, 82), (33, 58), (37, 40)], 1)), CEDAR_LIGHT)
    r = c.rand("oak")
    spots = [(cx + r.uniform(-1, 1) * w, cy + r.uniform(-1, 1) * h) for cx, cy, w, h in ((36, 18, 17, 12), (18, 40, 12, 10), (55, 32, 12, 10)) for _ in range(17)]
    for k, (x, y) in enumerate(sorted(spots, key=lambda q: q[1])):
        a, long = r.uniform(.2, 2.9), r.uniform(9, 12)
        wide = ((0, .4), (.2, 2.4), (.35, 1.5), (.55, 3.2), (.7, 1.9), (.88, 1.9), (1., 0))
        pts = [(u * long, v) for u, v in wide] + [(u * long, -v) for u, v in wide[::-1]]
        ink = (LEAF_DARK, LEAF, LEAF_LIGHT)[min(2, int(3 * (k / len(spots)) + r.uniform(-.5, .8)) if k else 0)]
        c.put(c.mask(lambda p: p.poly([(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)) for u, v in pts])), ink)
    c.put(c.mask(lambda p: (p.poly([(18, 82), (54, 82), (49, 104), (23, 104)]), p.rect(15, 78, 57, 85))), (158, 88, 62))
    c.put(c.mask(lambda p: (p.rect(15, 78, 57, 79.6), p.line([(22, 86), (26, 102)], 1.6))), (206, 136, 100))
    c.put(c.mask(lambda p: p.ellipse(36, 94, 5, 3.4)), (112, 58, 42))


def thing(w, h, draw, **kw) -> Piece:
    """A thing of the room, sharp enough to stand near the viewer."""
    return Piece.foreground((0, 0, w, h), draw, **kw)


PIECES: Dict[str, Piece] = {
    "morinu_wall_bay": Piece((0, 0, BAY_W, BAY_H), wall_bay),
    "morinu_moon_window": thing(112, 112, moon_window),
    "morinu_shoji": thing(128, 236, shoji),
    "morinu_hearth": thing(96, 24, hearth),
    "morinu_smoke_window": thing(112, 44, smoke_window),
    "morinu_pot_hook": thing(48, 292, pot_hook),
    "morinu_tea_table": thing(132, 48, tea_table),
    "morinu_talisman_desk": thing(116, 52, desk),
    "morinu_ofuda_line": thing(168, 52, ofuda_line),
    "morinu_herbs": thing(136, 74, herbs),
    "morinu_arms_rack": thing(132, 84, arms_rack),
    "morinu_dog_bed": thing(92, 26, dog_bed),
    "morinu_dog_bowls": thing(104, 20, dog_bowls),
    "morinu_robot_dock": thing(168, 58, robot_dock),
    "morinu_door_shelf": thing(96, 52, door_shelf),
    "morinu_step_chest": thing(128, 96, step_chest),
    "morinu_futon": thing(148, 28, futon),
    "morinu_oak_pot": thing(72, 104, oak_pot),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["CHEST_STEPS", "PIECES", "TARGETS"]
