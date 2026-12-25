"""The ninja village inside: Ume's tea house (`ninja_village_tea_room`) and the
village dojo (`ninja_village_dojo`), PvN dimension.

Each piece is one thing, drawn from its own top left with its foot on the
bottom of its frame; the rooms place them (`make_specs.py`, `tea_room` and
`dojo`). The wood, the paper and the small tools are those of Morinu's house
(`morinu_house_props.py`), so the village is one village.

- The tea house: `tea_wall_bay` (128 wide), `tea_alcove`, `tea_kitchen_door`
  under its noren, `tea_menu`, `tea_shelf`, `tea_table_set`,
  `tea_step_chest` (five treads, walked on), `tea_guest_futon` with a
  child's sandals, `tea_medicine_chest`, `tea_guest_screen`.
- The dojo: `vdojo_wall_bay` (160 wide), `vdojo_alcove`, `vdojo_bell`,
  `vdojo_rank_board`, `vdojo_notice`, `vdojo_threshold`, `vdojo_drum`.

Everyday village things, drawn with care: no costume and no joke at the
culture's cost. Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import edge_line
from .morinu_house_props import (
    CEDAR, CEDAR_LIGHT, GOLD, INDIGO, INDIGO_LIGHT, INK, IRON, IRON_LIGHT, LEAF, LEAF_DARK, LEAF_LIGHT, PAPER, RED, STRAW, STRAW_DARK, TATAMI, TIMBER,
    TIMBER_DARK, TIMBER_LIGHT, board, cushion, grain, thing,
)
from .ninja_village_props import PAL

PLASTER = (232, 222, 200)
CELADON = (134, 170, 150)

# ---- The tea house ---------------------------------------------------------

TEA_BAY, TEA_H = 128, 416


def tea_wall_bay(c, _k):
    g = TEA_H
    wall = c.mask(box(0, 0, TEA_BAY, g))
    c.paint(wall, c.ramp([(0, scale(PLASTER, .7)), (110, scale(PLASTER, .92)), (260, PLASTER), (g, scale(PLASTER, .94))]))
    c.tone(wall * (c.noise("lime", 8, 20, 3) - .5), .07)
    # The low wall: strips of cedar bark woven over and under.
    c.put(c.mask(box(0, g - 82, TEA_BAY, g - 6)), scale(CEDAR, .62))
    for row, y in enumerate(range(g - 80, g - 10, 12)):
        for col, x in enumerate(range(-8, TEA_BAY, 16)):
            over = (row + col) % 2
            c.put(c.mask(box(x + 1, y + 1, x + 15, y + 11)), scale(CEDAR, .92 if over else .74))
            c.put(c.mask(lambda p: ([p.rect(x + 1, y + d, x + 15, y + d + .8) for d in (4, 7.6)] if over else [p.rect(x + d, y + 1, x + d + .8, y + 11) for d in (5, 10)])), scale(CEDAR, .58))
    c.put(c.mask(box(0, g - 88, TEA_BAY, g - 80)), TIMBER)
    c.put(c.mask(box(0, g - 88, TEA_BAY, g - 86.6)), TIMBER_LIGHT)
    c.put(c.mask(box(0, g - 6, TEA_BAY, g)), TATAMI)
    c.put(c.mask(lambda p: (p.rect(0, g - 6, TEA_BAY, g - 4.8), p.rect(62.5, g - 6, 65.5, g))), (60, 60, 40))
    # The head beam, and a fretwork of slats under it.
    board(c, 0, 0, TEA_BAY, 14, TIMBER_LIGHT, "beam")
    c.put(c.mask(box(6, 14, 122, 40)), scale(PAPER, .92))
    c.put(c.mask(lambda p: ([p.rect(x, 14, x + 1.8, 40) for x in range(12, 122, 8)], p.rect(6, 26, 122, 28))), TIMBER)
    c.put(c.mask(box(0, 40, TEA_BAY, 46)), TIMBER)
    c.put(c.mask(box(0, 40, TEA_BAY, 41.2)), TIMBER_LIGHT)
    for x0, x1, edge, colour in ((0, 6, 4.8, TIMBER_DARK), (122, 128, 122, TIMBER_LIGHT)):
        c.put(c.mask(box(x0, 0, x1, g)), TIMBER)
        c.put(c.mask(box(edge, 0, edge + 1.2, g)), colour)


def scroll(c, x, y, w, h, strokes, ground=PAPER, cloth=INDIGO):
    """A hanging scroll: its cloth, its paper, its rods."""
    c.put(c.mask(box(x, y, x + w, y + h)), cloth)
    c.put(c.mask(box(x + 4, y + 14, x + w - 4, y + h - 16)), ground)
    c.put(c.mask(lambda p: (p.line([(x + w / 2, y - 9), (x + 4, y)], 1), p.line([(x + w / 2, y - 9), (x + w - 4, y)], 1))), STRAW_DARK)
    for yy, out in ((y - 2, 2), (y + h - 2, 5)):
        c.put(c.mask(box(x - out, yy, x + w + out, yy + 5)), TIMBER)
        c.put(c.mask(lambda p: [p.ellipse(q, yy + 2.5, 2.8) for q in (x - out, x + w + out)]), GOLD)
    for pts, width in strokes:
        path = [(x + u * w, y + v * h) for u, v in pts]
        c.put(c.mask(lambda p: (p.line(path, width), [p.ellipse(*q, width / 2) for q in path])), INK)


def tea_alcove(c, _k):
    """The alcove: a scroll with a moon over hills, and one branch in a jar.
    112 x 250."""
    w, h = 112, 250
    c.put(c.mask(box(0, 0, w, h)), TIMBER)
    back = c.mask(box(7, 8, w - 7, h - 24))
    c.paint(back, c.ramp([(8, (140, 132, 98)), (70, (186, 176, 132)), (h - 24, (172, 160, 118))]))
    c.tone(back * (c.noise("alcove", 9, 14, 2) - .5), .1)
    scroll(c, 30, 32, 52, 142, (), ground=(238, 230, 206))
    art = c.mask(box(34, 46, 78, 158))
    c.put(art * c.mask(lambda p: p.ellipse(62, 72, 9)), (214, 122, 74))
    for k, (y, colour) in enumerate(((112, (176, 184, 170)), (126, (124, 140, 130)), (142, (72, 90, 86)))):
        c.put(art * c.mask(lambda p: p.poly([(34, 158), (34, y + 6), (44, y - 8 + 3 * k), (54, y + 3), (66, y - 5 * k), (78, y + 6), (78, 158)])), colour)
    c.put(art * c.mask(lambda p: [p.line([(x, y), (x + 3, y + 1.6), (x + 6, y)], 1) for x, y in ((40, 84), (46, 90), (52, 82))]), INK)
    # The raised floor of the alcove, the jar, and the branch.
    board(c, 0, h - 26, w, h - 14, TIMBER_LIGHT, "sill")
    c.put(c.mask(box(4, h - 14, w - 4, h)), scale(TIMBER, .8))
    c.put(c.mask(lambda p: (p.line([(84, h - 44), (80, h - 70), (90, h - 92), (84, h - 110)], 2), p.line([(82, h - 72), (68, h - 88)], 1.5))), TIMBER)
    for x, y in ((84, h - 112), (92, h - 92), (68, h - 90), (78, h - 78), (88, h - 102), (73, h - 84)):
        c.put(c.mask(lambda p: [p.ellipse(x + dx, y + dy, 2.6) for dx, dy in ((-2, 0), (2, -1), (0, 2.4))]), (222, 112, 110))
        c.put(c.mask(lambda p: p.ellipse(x, y + .4, 1.1)), GOLD)
    c.put(c.mask(lambda p: (p.ellipse(84, h - 38, 12, 12), p.rect(79, h - 52, 89, h - 44))), CELADON)
    c.put(c.mask(lambda p: (p.rect(77, h - 53, 91, h - 50), p.line([(76, h - 42), (78, h - 34)], 2))), mix(CELADON, (255, 255, 255), .45))


def tea_kitchen_door(c, _k):
    """The way to the kitchen: warm light, a shelf of pots in it, and Ume's
    noren over it. 104 x 156."""
    w, h = 104, 156
    c.put(c.mask(box(0, 0, w, h)), TIMBER)
    c.put(c.mask(box(0, 0, w, 1.6)), TIMBER_LIGHT)
    room = c.mask(box(7, 8, w - 7, h))
    c.paint(room, c.ramp([(8, (70, 44, 32)), (90, (150, 94, 54)), (h, (110, 70, 46))]))
    c.light(room * c.mask(lambda p: p.ellipse(52, 100, 34, 40), blur=16), (255, 190, 110), .5)
    board(c, 7, 92, w - 7, 97, CEDAR, "shelf")
    for x, rr, colour in ((22, 8, IRON), (42, 6.4, CELADON), (60, 7.4, (150, 84, 60)), (80, 8, IRON)):
        c.put(c.mask(lambda p: (p.ellipse(x, 92 - rr, rr, rr), p.rect(x - rr * .5, 92 - rr * 2.2, x + rr * .5, 92 - rr))), colour)
        c.put(c.mask(lambda p: p.line([(x - rr * .6, 92 - rr * 1.2), (x - rr * .6, 92 - rr * .6)], 1.4)), mix(colour, (255, 255, 255), .4))
    c.put(c.mask(box(16, 124, 88, h)), scale(CEDAR, .7))
    board(c, 12, 118, 92, 125, CEDAR_LIGHT, "bench")
    c.put(c.mask(lambda p: [p.ellipse(x, 114, 4.6) for x in (32, 41, 50)]), (236, 206, 170))
    # The noren: three panels, with a cup and its steam.
    board(c, 2, 12, w - 2, 16, CEDAR_LIGHT, "rod")
    for k in range(3):
        x0 = 8 + k * 29.6
        c.put(c.mask(lambda p: p.poly([(x0, 15), (x0 + 28.6, 15), (x0 + 28 - (k == 1), 62 + 2 * (k == 1)), (x0 + 1, 63)])), INDIGO)
        c.put(c.mask(lambda p: (p.line([(x0 + 8, 18), (x0 + 7, 60)], 1), p.line([(x0 + 21, 18), (x0 + 22, 60)], 1))), scale(INDIGO, .8))
    c.put(c.mask(lambda p: p.poly([(38, 40), (66, 40), (61, 54), (43, 54)])), PAPER)
    c.put(c.mask(lambda p: (p.line([(47, 36), (45, 31), (49, 27), (47, 22)], 2), p.line([(56, 36), (54, 31), (58, 27), (56, 22)], 2))), PAPER)


def tea_menu(c, _k):
    """The menu: plaques of wood on one rail, each with its dish. 184 x 70."""
    board(c, 0, 2, 184, 8, TIMBER_LIGHT, "rail")
    r = c.rand("menu")
    for k in range(6):
        x = 6 + k * 30
        c.put(c.mask(box(x + 10, 6, x + 13, 14)), STRAW_DARK)
        board(c, x, 12, x + 23, 68, mix(CEDAR_LIGHT, (255, 230, 190), .25), "plaque")
        # What it is, small: tea, dumplings, rice cake, noodles, plum, sweet.
        cx = x + 11.5
        if k in (0, 3):
            colour = CELADON if k == 0 else RED
            c.put(c.mask(lambda p: p.poly([(cx - 7, 20), (cx + 7, 20), (cx + 4.6, 29), (cx - 4.6, 29)])), colour)
            c.put(c.mask(lambda p: p.ellipse(cx, 20, 7, 1.8)), LEAF if k == 0 else (240, 214, 150))
        elif k in (1, 5):
            c.put(c.mask(lambda p: p.line([(cx - 8, 28), (cx + 8, 18)], 1.3)), STRAW_DARK)
            for d, colour in zip((-4.6, 0, 4.6), ((232, 150, 160), PAPER, LEAF_LIGHT) if k == 1 else (STRAW, STRAW, STRAW)):
                c.put(c.mask(lambda p: p.ellipse(cx + d, 23.4 - d * .6, 3)), colour)
        else:
            c.put(c.mask(lambda p: p.poly([(cx, 17), (cx + 7, 29), (cx - 7, 29)]) if k == 2 else p.ellipse(cx, 24, 5.6)), PAPER if k == 2 else (170, 60, 84))
            c.put(c.mask(lambda p: p.rect(cx - 2.6, 24, cx + 2.6, 29) if k == 2 else p.line([(cx, 19), (cx + 3, 15)], 1.4)), INK if k == 2 else LEAF_DARK)
        for j in range(3):
            y = 36 + j * 9.4
            lean = r.uniform(-1.4, 1.4)
            c.put(c.mask(lambda p: (p.line([(cx + lean, y), (cx - lean, y + 6.4)], 1.5), p.line([(cx - 4, y + 2 + lean * .4), (cx + 4, y + 2 - lean * .4)], 1.1))), INK)


def tea_shelf(c, _k):
    """Two shelves on the wall: caddies of tea, cups, a cat of clay. 132 x 76."""
    for x in (8, 118):
        c.put(c.mask(box(x, 24, x + 5, 76)), TIMBER)
    for y in (30, 68):
        board(c, 0, y, 132, y + 6, CEDAR, "shelf")
    for k, colour in enumerate((RED, LEAF_DARK, INDIGO, (176, 124, 60))):
        x = 10 + k * 19
        c.put(c.mask(box(x, 10, x + 14, 30)), colour)
        c.put(c.mask(box(x - .6, 7, x + 14.6, 12)), mix(colour, (255, 255, 255), .25))
        c.put(c.mask(box(x + 3, 16, x + 11, 25)), PAPER)
        c.put(c.mask(lambda p: p.line([(x + 7, 18), (x + 7, 23)], 1.3)), INK)
    # The cat: one paw up.
    c.put(c.mask(lambda p: (p.ellipse(104, 23, 7.6, 7.4), p.ellipse(104, 11, 6.4, 5.6), p.poly([(98.6, 9), (99, 2), (103, 6)]), p.poly([(105, 6), (109, 2), (109.6, 9)]),
                            p.line([(110, 20), (114, 10)], 4))), (222, 166, 84))
    c.put(c.mask(lambda p: (p.line([(99, 16.4), (109, 16.4)], 1.8), p.ellipse(104, 12.6, .9))), RED)
    c.put(c.mask(lambda p: (p.line([(100, 10.6), (102.4, 10.2)], .9), p.line([(105.6, 10.2), (108, 10.6)], .9))), INK)
    for k in range(5):
        x = 14 + k * 14
        c.put(c.mask(lambda p: p.poly([(x - 5, 58), (x + 5, 58), (x + 4, 68), (x - 4, 68)])), (CELADON, (188, 124, 92))[k % 2])
        c.put(c.mask(box(x - 5, 58, x + 5, 59.4)), PAPER)
    c.put(c.mask(lambda p: (p.ellipse(100, 60, 12, 8), p.poly([(110, 60), (119, 53), (117, 51), (107, 56)]), p.ellipse(100, 51, 2))), (150, 84, 60))
    c.put(c.mask(lambda p: p.line([(90, 58), (84, 56), (85, 63), (91, 64)], 2)), (150, 84, 60))
    c.put(c.mask(lambda p: p.line([(92, 57), (98, 53.6)], 1.4)), (206, 136, 100))


def tea_table_set(c, _k):
    """A table laid for two: a pot of clay, cups, a plate of dumplings on
    sticks. 132 x 46, with a cushion at each end."""
    cushion(c, 0, 26, 38, 46, (150, 56, 60))
    cushion(c, 106, 132, 38, 46, (150, 56, 60))
    for x in (30, 96):
        board(c, x, 30, x + 6, 46, TIMBER, "leg")
    board(c, 24, 23, 108, 30, CEDAR, "table")
    clay = (164, 92, 66)
    c.put(c.mask(lambda p: (p.ellipse(56, 16, 9.6, 7), p.poly([(64, 16), (72, 9), (70, 7.4), (62, 12)]), p.ellipse(56, 8, 1.9), p.line([(47, 14), (41, 11), (42, 19), (48, 20)], 2))), clay)
    c.put(c.mask(lambda p: (p.line([(50, 12), (56, 10)], 1.4), p.rect(50, 21, 62, 23))), scale(clay, 1.3))
    for x in (34, 80):
        c.put(c.mask(lambda p: p.poly([(x - 4.6, 16), (x + 4.6, 16), (x + 3.6, 23), (x - 3.6, 23)])), CELADON)
        c.put(c.mask(lambda p: p.ellipse(x, 16, 4.6, 1.3)), LEAF)
    c.put(c.mask(lambda p: p.ellipse(97, 21.6, 9.6, 1.8)), PAPER)
    for k in range(2):
        y = 18.6 - k * 4
        c.put(c.mask(lambda p: p.line([(88, y + 1), (107, y)], 1)), STRAW_DARK)
        for d, colour in zip((-5, 0, 5), ((232, 150, 160), PAPER, LEAF_LIGHT)):
            c.put(c.mask(lambda p: p.ellipse(96 + d, y + .4, 2.8)), scale(colour, .96))


#: The tea house's step chest, from its left: five treads of 32, 32 high.
TEA_TREADS = tuple((k * 32, (k + 1) * 32, 128 - 32 * k) for k in range(5))


def tea_step_chest(c, _k):
    """A stair of drawers, each tread walked on. 160 x 160."""
    for k, (x0, x1, top) in enumerate(TEA_TREADS):
        c.put(c.mask(box(x0, top, x1, 160)), TIMBER)
        y = top + 6
        n = 0
        while y < 156:
            tall = 24 if (n + k) % 3 else 40
            y1 = min(156, y + tall)
            if y1 - y < 12:
                break
            if tall == 40 and y1 - y > 30:
                # A cupboard of slats.
                c.put(c.mask(box(x0 + 3, y, x1 - 3, y1 - 3)), scale(CEDAR, .5))
                c.put(c.mask(lambda p: [p.rect(x, y, x + 2, y1 - 3) for x in range(x0 + 4, x1 - 4, 5)]), CEDAR_LIGHT)
                c.put(c.mask(lambda p: (p.rect(x0 + 3, y, x1 - 3, y + 2), p.rect(x0 + 3, y1 - 5, x1 - 3, y1 - 3))), CEDAR)
            else:
                board(c, x0 + 3, y, x1 - 3, y1 - 3, CEDAR, "drawer")
                mx, my = (x0 + x1) / 2, (y + y1) / 2 - 2
                c.put(c.mask(lambda p: p.ellipse(mx, my, 3.4)), IRON)
                c.put(c.mask(lambda p: p.line([(mx - 2.6, my), (mx - 1.8, my + 3.4), (mx + 1.8, my + 3.4), (mx + 2.6, my)], 1.1)), IRON_LIGHT)
            y, n = y1, n + 1
        edge_line(c, x0, x1, top, CEDAR_LIGHT, 5)


def tea_guest_futon(c, _k):
    """The guest's futon, folded neat, and a child's sandals left by it.
    132 x 34."""
    for k, colour in enumerate(((228, 222, 208), (150, 62, 78), (228, 222, 208))):
        cushion(c, 0, 92, 25 - k * 8, 34 - k * 8, colour)
    c.put(c.mask(lambda p: [p.ellipse(x, 21, 2.4) for x in range(12, 90, 13)]), (222, 150, 158))
    cushion(c, 22, 58, 1, 9, PAPER)
    for x in (108, 121):
        c.put(c.mask(lambda p: p.ellipse(x, 32, 6, 2.2)), STRAW)
        c.put(c.mask(lambda p: p.line([(x - 4, 31.6), (x, 27.6), (x + 3, 31.6)], 1.5)), RED)


def tea_medicine_chest(c, _k):
    """Tsuru's chest: small drawers in rows, jars, a mortar, and the straps he
    carries it by. 72 x 78."""
    c.put(c.mask(lambda p: p.line([(6, 28), (0, 44), (6, 72)], 3)), INDIGO)
    c.put(c.mask(box(5, 22, 67, 78)), TIMBER)
    board(c, 3, 20, 69, 26, CEDAR_LIGHT, "top")
    for row in range(4):
        for col in range(3):
            x, y = 8 + col * 19, 28 + row * 12.2
            board(c, x, y, x + 17.6, y + 10.6, CEDAR, "small")
            c.put(c.mask(box(x + 3, y + 3, x + 8, y + 8)), PAPER)
            c.put(c.mask(lambda p: p.ellipse(x + 13, y + 5.4, 1.4)), GOLD)
    for x, w, h, colour in ((14, 6, 13, CELADON), (28, 5, 16, INDIGO_LIGHT), (40, 6, 11, (176, 116, 74))):
        c.put(c.mask(lambda p: (p.ellipse(x, 20 - h * .42, w, h * .42), p.rect(x - w * .6, 20 - h, x + w * .6, 20 - h * .5))), colour)
        c.put(c.mask(box(x - w * .7, 19 - h, x + w * .7, 22 - h)), RED)
    c.put(c.mask(lambda p: (p.poly([(50, 11), (66, 11), (62, 20), (54, 20)]), p.line([(60, 12), (66, 3)], 2.6))), (170, 168, 160))


def tea_guest_screen(c, _k):
    """A folding screen, painted with cranes in the reeds: it parts the two
    guest rooms. 104 x 128."""
    w = 26
    for k in range(4):
        x0, lift = k * w, 5 * (k % 2)
        ys = (lift, 5 - lift)
        c.put(c.mask(lambda p: p.poly([(x0, ys[0]), (x0 + w, ys[1]), (x0 + w, 128 - ys[1]), (x0, 128 - ys[0])])), INK)
        leaf = c.mask(lambda p: p.poly([(x0 + 2.4, ys[0] + 3), (x0 + w - 2.4, ys[1] + 3), (x0 + w - 2.4, 125 - ys[1]), (x0 + 2.4, 125 - ys[0])]))
        c.paint(leaf, c.ramp([(3, (232, 204, 130)), (70, (240, 222, 168)), (125, (206, 174, 104))]))
        if k % 2:
            c.put(leaf, (90, 60, 30), .12)
        r = c.rand(("reeds", k))
        for _ in range(9):
            x, tall = x0 + r.uniform(3, w - 3), r.uniform(26, 62)
            c.put(leaf * c.mask(lambda p: p.line([(x, 126), (x + r.uniform(-3, 3), 126 - tall * .6), (x + r.uniform(-6, 6), 126 - tall)], 1.3)), (LEAF_DARK, LEAF)[r.random() < .5])
    for x, y, s in ((36, 62, 1.), (76, 40, .8)):
        c.put(c.mask(lambda p: (p.ellipse(x, y, 10 * s, 6 * s), p.line([(x + 7 * s, y - 3 * s), (x + 13 * s, y - 14 * s), (x + 11 * s, y - 21 * s)], 2.6 * s))), PAPER)
        c.put(c.mask(lambda p: (p.poly([(x - 14 * s, y + 3 * s), (x - 6 * s, y - 4 * s), (x - 4 * s, y + 4 * s)]), p.line([(x + 11 * s, y - 21 * s), (x + 19 * s, y - 20 * s)], 1.3 * s),
                                p.line([(x - 1 * s, y + 5 * s), (x, y + 24 * s)], 1.1 * s), p.line([(x + 3 * s, y + 5 * s), (x + 5 * s, y + 24 * s)], 1.1 * s))), INK)
        c.put(c.mask(lambda p: p.ellipse(x + 11 * s, y - 23 * s, 2 * s)), RED)


# ---- The village dojo --------------------------------------------------------

DOJO_BAY, DOJO_H = 160, 480


def vdojo_wall_bay(c, _k):
    g = DOJO_H
    # Wide cedar boards, laid along the wall between the posts.
    c.put(c.mask(box(0, 0, DOJO_BAY, g)), scale(CEDAR, .9))
    for row, y in enumerate(range(118, g - 96, 32)):
        colour = scale(mix(CEDAR, CEDAR_LIGHT, .35), .86 + .07 * ((row * 5) % 3))
        c.put(c.mask(box(8, y, 152, y + 32)), colour)
        grain(c, ("long", y), 8, y + 3, 152, y + 30, scale(colour, .84), 16, .7)
        c.put(c.mask(box(8, y, 152, y + 1.2)), mix(colour, (255, 226, 180), .3))
        c.put(c.mask(box(8, y + 30.6, 152, y + 32)), scale(colour, .62))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.1) for y in range(134, g - 96, 32) for x in (13, 147)]), IRON)
    # The high windows: paper behind slats, with the day in them.
    c.put(c.mask(box(8, 24, 152, 118)), TIMBER)
    pane = c.mask(box(16, 44, 144, 100))
    c.paint(pane, c.ramp([(44, (252, 240, 206)), (100, (234, 208, 158))]))
    c.put(c.mask(lambda p: [p.rect(x, 44, x + 3.4, 100) for x in range(22, 144, 11)]), TIMBER)
    c.put(c.mask(lambda p: [p.rect(x, 44, x + 1, 100) for x in range(22, 144, 11)]), TIMBER_LIGHT)
    c.light(c.mask(lambda p: p.poly([(16, 100), (144, 100), (166, 300), (40, 300)]), blur=18), (255, 226, 170), .13)
    # The beams, and the round ends of the rafters.
    board(c, 0, 0, DOJO_BAY, 22, TIMBER_LIGHT, "beam")
    c.put(c.mask(lambda p: [p.ellipse(x, 32, 7) for x in (32, 80, 128)]), CEDAR)
    c.put(c.mask(lambda p: [p.ring(x, 32, r, .9) for x in (32, 80, 128) for r in (7, 3.4)]), TIMBER_DARK)
    board(c, 0, 108, DOJO_BAY, 120, TIMBER_LIGHT, "beam2")
    # The low wall, and the edge of the mats.
    for x in range(8, 152, 24):
        c.put(c.mask(box(x, g - 92, x + 24, g - 6)), scale(CEDAR, .56 + .05 * ((x // 24) % 3)))
        grain(c, ("low", x), x, g - 88, x + 24, g - 6, scale(CEDAR, .42), 5)
        c.put(c.mask(box(x, g - 92, x + 1.2, g - 6)), TIMBER_DARK)
    c.put(c.mask(box(0, g - 98, DOJO_BAY, g - 90)), TIMBER)
    c.put(c.mask(box(0, g - 98, DOJO_BAY, g - 96.6)), TIMBER_LIGHT)
    c.put(c.mask(box(0, g - 6, DOJO_BAY, g)), TATAMI)
    c.put(c.mask(lambda p: (p.rect(0, g - 6, DOJO_BAY, g - 4.8), p.rect(78.5, g - 6, 81.5, g))), (60, 60, 40))
    for x0, x1, edge, colour in ((0, 8, 6.5, TIMBER_DARK), (152, 160, 152, TIMBER_LIGHT)):
        c.put(c.mask(box(x0, 0, x1, g)), TIMBER)
        c.put(c.mask(box(edge, 0, edge + 1.5, g)), colour)


def vdojo_alcove(c, _k):
    """The teacher's alcove: his scroll of brush strokes between two standing
    lamps, a jar of grass, and a rolled certificate. 144 x 270."""
    w, h = 144, 270
    c.put(c.mask(box(0, 0, w, h)), TIMBER)
    c.put(c.mask(box(0, 0, w, 1.6)), TIMBER_LIGHT)
    back = c.mask(box(8, 10, w - 8, h - 28))
    c.paint(back, c.ramp([(10, (150, 126, 86)), (90, (204, 178, 128)), (h - 28, (186, 158, 110))]))
    c.tone(back * (c.noise("sand", 10, 16, 2) - .5), .1)
    scroll(c, 44, 30, 56, 168, (
        (((.32, .20), (.5, .17), (.68, .19)), 5.4), (((.5, .15), (.47, .27), (.32, .36)), 5), (((.5, .27), (.62, .33), (.72, .37)), 4.4),
        (((.26, .49), (.74, .47)), 5), (((.5, .42), (.5, .62), (.42, .60)), 5), (((.34, .72), (.4, .79)), 4.4), (((.54, .69), (.5, .83), (.7, .81), (.72, .76)), 4.6)), cloth=(126, 44, 44))
    c.put(c.mask(box(84, 172, 91, 179)), RED)
    for x in (24, 120):
        c.light(back * c.mask(lambda p: p.ellipse(x, 176, 22, 40), blur=10), (255, 206, 130), .35)
        c.put(c.mask(lambda p: (p.rect(x - 1.4, 206, x + 1.4, h - 28), p.rect(x - 8, h - 32, x + 8, h - 27))), INK)
        c.put(c.mask(box(x - 8, 164, x + 8, 208)), PAPER)
        c.put(c.mask(lambda p: (p.rect(x - 9, 162, x + 9, 165), p.rect(x - 9, 206, x + 9, 209), [p.rect(q, 164, q + 1.3, 208) for q in (x - 8.6, x - .6, x + 7.4)], p.rect(x - 8, 184, x + 8, 185.4))), INK)
    board(c, 0, h - 28, w, h - 16, TIMBER_LIGHT, "sill")
    c.put(c.mask(box(5, h - 16, w - 5, h)), scale(TIMBER, .8))
    c.put(c.mask(lambda p: [p.line([(88, h - 46), (88 + d * .5, h - 60), (88 + d, h - 74 + abs(d) * .4)], 1.4) for d in (-14, -8, -2, 5, 11)]), LEAF)
    c.put(c.mask(lambda p: (p.ellipse(88, h - 37, 9, 9), p.rect(83, h - 50, 93, h - 42))), INDIGO)
    c.put(c.mask(lambda p: p.line([(82.6, h - 41), (84, h - 34)], 1.8)), INDIGO_LIGHT)
    c.put(c.mask(box(48, h - 36, 74, h - 28)), PAPER)
    c.put(c.mask(lambda p: (p.rect(59, h - 36, 63, h - 28), p.ellipse(61, h - 37, 2.6))), RED)


def vdojo_bell(c, _k):
    """The exam bell in its frame, with the striker on its cord. 72 x 104."""
    for x in (4, 60):
        c.put(c.mask(lambda p: p.poly([(x - 4, 104), (x, 96), (x + 8, 96), (x + 12, 104)])), INK)
        board(c, x, 10, x + 8, 100, TIMBER, "post")
    c.put(c.mask(lambda p: p.poly([(0, 12), (-0, 5), (8, 7), (36, 9), (64, 7), (72, 5), (72, 12), (64, 15), (8, 15)])), INK)
    c.put(c.mask(lambda p: p.line([(1, 6), (10, 8.4), (36, 10), (62, 8.4), (71, 6)], 1.6)), RED)
    c.put(c.mask(box(34, 14, 38, 26)), IRON)
    brass = (186, 142, 66)
    c.put(c.mask(lambda p: p.poly([(20, 74), (22, 40), (27, 29), (36, 25), (45, 29), (50, 40), (52, 74)])), brass)
    c.put(c.mask(lambda p: p.poly([(24, 74), (26, 41), (30, 32), (34, 29), (33, 74)])), (232, 196, 116))
    c.put(c.mask(lambda p: (p.rect(18, 70, 54, 76), p.rect(22, 44, 50, 46.4), p.rect(35, 46, 37.4, 70))), scale(brass, .66))
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.5) for y in (34, 39) for x in (30, 36, 42)]), scale(brass, .66))
    c.put(c.mask(lambda p: p.ellipse(36, 61, 5)), (232, 196, 116))
    c.put(c.mask(lambda p: p.line([(56, 15), (55, 60)], 1.3)), STRAW)
    c.put(c.mask(lambda p: p.line([(52, 61), (68, 59)], 4.6)), CEDAR_LIGHT)


def vdojo_rank_board(c, _k):
    """The ranks: a plaque for each name, a small roof over them, and one hook
    empty for the next name. 296 x 124."""
    c.put(c.mask(box(8, 14, 288, 120)), scale(CEDAR, .5))
    grain(c, "rank", 8, 16, 288, 120, scale(CEDAR, .38), 40)
    for x in (4, 284):
        board(c, x, 8, x + 8, 124, TIMBER, "side")
    board(c, 4, 114, 292, 121, TIMBER_LIGHT, "foot")
    c.put(c.mask(lambda p: p.poly([(0, 14), (6, 4), (290, 4), (296, 14)])), INK)
    c.put(c.mask(lambda p: [p.line([(x, 5), (x - (148 - x) * .02, 13)], 1.2) for x in range(12, 290, 9)]), (62, 56, 62))
    c.put(c.mask(box(2, 0, 294, 5)), TIMBER_LIGHT)
    r = c.rand("names")
    for k in range(14):
        x = 18 + k * 19
        c.put(c.mask(lambda p: p.ellipse(x + 6.6, 22, 1.8)), GOLD)
        if k == 9:
            continue
        tall = 74 - 2.2 * k + r.uniform(-2, 2)
        c.put(c.mask(lambda p: p.line([(x + 6.6, 22), (x + 6.6, 28)], 1)), STRAW)
        board(c, x, 27, x + 13.4, 27 + tall, mix(CEDAR_LIGHT, (255, 236, 196), .55 - .02 * k), "name")
        y = 33.
        while y < 20 + tall:
            lean = r.uniform(-1.4, 1.4)
            c.put(c.mask(lambda p: (p.line([(x + 6.7 + lean, y), (x + 6.7 - lean, y + 6)], 1.4), p.line([(x + 3.4, y + 1.6), (x + 10, y + 1.6 + lean * .5)], 1.1))), INK)
            y += 9.4
        if k < 3:
            c.put(c.mask(lambda p: p.ellipse(x + 6.7, 22 + tall, 2)), RED)


def vdojo_notice(c, _k):
    """The board the exam's two parts are written on (the room's labels are
    its words), hung by two cords. 216 x 84."""
    c.put(c.mask(lambda p: [p.line([(x, 0), (x, 20)], 2) for x in (28, 188)]), STRAW_DARK)
    board(c, 0, 16, 216, 84, TIMBER, "board")
    c.put(c.mask(lambda p: (p.rect(4, 20, 212, 21.6), p.rect(4, 78.4, 212, 80), p.rect(4, 20, 5.6, 80), p.rect(210.4, 20, 212, 80))), CEDAR_LIGHT)
    c.put(c.mask(box(16, 49.4, 200, 50.6)), CEDAR)
    c.put(c.mask(lambda p: [p.poly([(x, y), (x + 9 * s, y), (x, y + 9 * v)]) for x, s in ((0, 1), (216, -1)) for y, v in ((16, 1), (84, -1))]), IRON)


def vdojo_threshold(c, _k):
    """Where the exam starts: a red mat between two short posts with white
    paper streamers on a cord of straw. 88 x 60."""
    c.put(c.mask(box(10, 54, 78, 60)), RED)
    c.put(c.mask(lambda p: (p.rect(10, 54, 78, 55.2), p.rect(16, 56.6, 72, 57.6))), (232, 118, 92))
    for x in (2, 78):
        board(c, x, 10, x + 8, 60, CEDAR, "post")
        c.put(c.mask(lambda p: p.poly([(x - 1, 11), (x + 4, 4), (x + 9, 11)])), INK)
    rope = [(6, 17), (24, 23), (44, 25), (64, 23), (82, 17)]
    c.put(c.mask(lambda p: p.line(rope, 3.4)), STRAW_DARK)
    c.put(c.mask(lambda p: p.line([(x, y - .6) for x, y in rope], 1.6)), STRAW)
    for x, y in ((22, 24), (44, 26), (66, 24)):
        c.put(c.mask(lambda p: (p.poly([(x - 3, y), (x + 2, y), (x + 4, y + 6), (x - 1, y + 6)]), p.poly([(x - 4, y + 6), (x + 1, y + 6), (x + 3, y + 12), (x - 2, y + 12)]))), PAPER)


def vdojo_drum(c, _k):
    """The big drum on its stand, its head to the viewer, and its sticks.
    132 x 136."""
    c.put(c.mask(lambda p: (p.line([(24, 132), (44, 76)], 8), p.line([(108, 132), (88, 76)], 8), p.line([(24, 116), (108, 116)], 6))), TIMBER)
    c.put(c.mask(lambda p: (p.line([(22, 131), (42, 76)], 1.6), p.line([(28, 114), (104, 114)], 1.4))), TIMBER_LIGHT)
    c.put(c.mask(lambda p: (p.rect(12, 130, 40, 136), p.rect(92, 130, 120, 136))), INK)
    c.put(c.mask(lambda p: p.ellipse(66, 54, 54, 54)), (118, 38, 34))
    c.put(c.mask(lambda p: p.ring(66, 54, 51.6, 2.4)), (184, 76, 60))
    c.put(c.mask(lambda p: p.ellipse(66, 54, 44, 44)), (232, 214, 172))
    c.tone(c.mask(lambda p: p.ellipse(66, 54, 44, 44)) * (c.noise("hide", 7, 7, 3) - .5), .12)
    c.put(c.mask(lambda p: [p.ellipse(66 + 47.6 * math.cos(k * math.pi / 12), 54 + 47.6 * math.sin(k * math.pi / 12), 1.9) for k in range(24)]), GOLD)
    # The mark on its head: three commas that turn.
    for k in range(3):
        a = k * math.tau / 3 - .5
        path = [(12 + 10 * q / 20, 1.75 * q / 20, 7.6 * (1 - q / 20) ** .8 + .5) for q in range(21)]
        c.put(c.mask(lambda p: [p.ellipse(66 + rr * math.cos(a + t), 54 + rr * math.sin(a + t), w) for rr, t, w in path]), INK)
    c.put(c.mask(lambda p: (p.line([(98, 126), (128, 104)], 4), p.line([(104, 128), (130, 112)], 4))), CEDAR_LIGHT)


PIECES: Dict[str, Piece] = {
    "tea_wall_bay": Piece((0, 0, TEA_BAY, TEA_H), tea_wall_bay),
    "tea_alcove": thing(112, 250, tea_alcove),
    "tea_kitchen_door": thing(104, 156, tea_kitchen_door),
    "tea_menu": thing(184, 70, tea_menu),
    "tea_shelf": thing(132, 76, tea_shelf),
    "tea_table_set": thing(132, 46, tea_table_set),
    "tea_step_chest": thing(160, 160, tea_step_chest),
    "tea_guest_futon": thing(132, 34, tea_guest_futon),
    "tea_medicine_chest": thing(72, 78, tea_medicine_chest),
    "tea_guest_screen": thing(104, 128, tea_guest_screen),
    "vdojo_wall_bay": Piece((0, 0, DOJO_BAY, DOJO_H), vdojo_wall_bay),
    "vdojo_alcove": thing(144, 270, vdojo_alcove),
    "vdojo_bell": thing(72, 104, vdojo_bell),
    "vdojo_rank_board": thing(296, 124, vdojo_rank_board),
    "vdojo_notice": thing(216, 84, vdojo_notice),
    "vdojo_threshold": thing(88, 60, vdojo_threshold),
    "vdojo_drum": thing(132, 136, vdojo_drum),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS", "TEA_TREADS"]
