"""The conjectures (`math_conjectures`, the math dimension): behind a cracked
wall at the west end of the Fractal Woods' roots, a cellar whose walls are
chalked over with the problems nobody has solved. PROOF LEFT AS AN EXERCISE.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/math_town/make_specs.py` (`fractal_roots`,
`conjectures`): the roots' floor (y 576) and the cracked wall over their way
west (x 16..48, 112 high); the cellar's floor (y 576), its roof (to y 64).

- `roots_cracked_wall`: earth and roots over the way west, cracked, chalk
  dust in the crack (the look of a breakable wall: hit it).
- `conjectures_room`: blackboard walls: the zeta function's zeros all on
  one line (and a question mark); the Collatz arrows, 27 going up and up
  and coming down; twin primes paired off to the edge of the board; an even
  number written as two primes, again and again; a desk, a stool, a candle
  burned to nothing, a waste basket full.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._finish import curve, rod, smooth
from ._town_kit import box, mix, scale
from .pirate_cellars_props import inked
from .pirate_port_props import PLANK, PLANK_DARK, PLANK_LIGHT, TAV_INK, tavern_plank
from .math_roots_props import EARTH, EARTH_DARK, ROOT, ROOT_DARK
from .math_town_terraces import PAL

FLOOR, ROOF = 576, 64
CRACK = (16, 48, FLOOR - 112)
W = 592
BOARD = (40, 56, 50)
BOARD_EDGE = (110, 80, 50)
CHALK = (232, 236, 228)
CHALK_RED = (236, 140, 130)
WOOD = (130, 92, 58)
PAPER = (236, 228, 204)


def cracked_wall(c, k):
    x0, x1, y0 = CRACK
    m = c.mask(box(x0, y0, x1, FLOOR))
    c.put(m, EARTH)
    c.put(m * (c.noise("roots_crack", 3, 8, 2) > 0.55), EARTH_DARK)
    c.put(c.mask(lambda p: p.line([(x0 + 4, y0 + 10), (x1 - 4, y0 + 40), (x0 + 8, y0 + 80)], 4)), ROOT_DARK)
    c.put(c.mask(lambda p: p.line([(x0 + 4, y0 + 10), (x1 - 4, y0 + 40), (x0 + 8, y0 + 80)], 2.4)), ROOT)
    c.put(c.mask(lambda p: p.line([(x0 + 18, y0), (x0 + 10, y0 + 36), (x0 + 22, y0 + 64), (x0 + 12, y0 + 92), (x0 + 18, FLOOR)], 2)), (24, 18, 14))
    c.put(c.mask(lambda p: [p.ellipse(x0 + 16 + (i % 3) * 3, FLOOR - 4 - i * 2, 2, 1) for i in range(6)]), CHALK, 0.7)


def scrawl(c, x, y, n, w=8, h=10, gap=4, colour=CHALK):
    """`n` chalk marks in a row: a line of working."""
    c.put(c.mask(lambda p: [p.rect(x + i * (w + gap), y, x + i * (w + gap) + w * (0.5 + 0.5 * ((i * 7) % 3) / 2), y + h) for i in range(n)]), colour)


def room(c, k):
    wall = c.mask(box(16, ROOF, W - 16, FLOOR))
    c.put(wall, BOARD)
    c.tone(wall * (c.noise("conj_board", 8, 5, 3) - 0.5), 0.15)
    c.put(wall * (c.noise("conj_dust", 30, 14, 2) > 0.66), CHALK, 0.08)
    c.put(c.mask(box(16, 16, W - 16, ROOF)), EARTH_DARK)
    # Three slates in timber frames, a chalk rail under them, and a wainscot.
    tavern_plank(c, 16, FLOOR - 92, W - 16, FLOOR - 84, PLANK, joint=94)
    wainscot = c.mask(box(16, FLOOR - 84, W - 16, FLOOR))
    c.put(wainscot, scale(PLANK_DARK, .72))
    c.tone(wainscot * (c.noise("conj_wainscot", 3, 26, 3) - .5), .4)
    c.put(wainscot * c.mask(lambda p: [p.line([(x, FLOOR - 84), (x, FLOOR)], 1.2) for x in range(34, W - 16, 23)]), TAV_INK, .7)
    tavern_plank(c, 16, FLOOR - 9, W - 16, FLOOR - .4, PLANK_DARK, joint=120)
    tavern_plank(c, 16, ROOF, W - 16, ROOF + 9, PLANK_DARK, joint=140)
    for x in (178, 398):
        tavern_plank(c, x, ROOF + 6, x + 9, FLOOR - 90, PLANK)
    # The zeros on one line, and a question mark.
    c.put(c.mask(lambda p: p.line([(100, 90), (100, 300)], 1.4)), CHALK)
    c.put(c.mask(lambda p: [p.ellipse(100, y, 4, 4) for y in (120, 150, 172, 200, 214, 236, 252, 270, 284)]), CHALK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 3) for x, y in ((60, 180), (140, 230))]), CHALK_RED)
    c.put(c.mask(lambda p: [p.line([(x - 5, y - 5), (x + 5, y + 5)], 1.4) for x, y in ((60, 180), (140, 230))]), CHALK_RED)
    c.put(c.mask(lambda p: (p.ring(150, 110, 10, 2), p.rect(150, 118, 152, 128), p.ellipse(151, 134, 1.6))), CHALK)
    # Collatz: 27, up and up, and down at last.
    pts, n, x = [], 27, 200
    while n != 1 and len(pts) < 112:
        pts.append((x, 300 - min(n, 9232) ** 0.5 * 2.2))
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        x += 1.6
    c.put(c.mask(lambda p: p.line(pts, 1.2)), CHALK)
    scrawl(c, 204, 314, 6, 6, 8, 3)
    # Twin primes, paired off to the edge of the board.
    for i, (a, b) in enumerate(((3, 5), (5, 7), (11, 13), (17, 19), (29, 31), (41, 43))):
        y = 350 + i * 22
        scrawl(c, 200 + (i % 2) * 6, y, 2, 7, 10, 3)
        c.put(c.mask(lambda p: p.ring(214 + (i % 2) * 6, y + 5, 14, 1.2)), CHALK)
        scrawl(c, 240, y, 2, 7, 10, 3)
    c.put(c.mask(lambda p: [p.ellipse(275 + i * 12, 465, 1.6) for i in range(3)]), CHALK)
    # Goldbach: an even number as two primes, again and again.
    for i in range(9):
        y = 100 + i * 26
        scrawl(c, 424, y, 2, 7, 10, 3)
        c.put(c.mask(lambda p: (p.rect(450, y + 4, 460, y + 6), p.rect(450, y + 8, 460, y + 10))), CHALK)
        scrawl(c, 466, y, 1, 7, 10, 3)
        c.put(c.mask(lambda p: (p.rect(484, y + 4, 494, y + 6), p.rect(488, y, 490, y + 10))), CHALK)
        scrawl(c, 500, y, 2 if i % 2 else 1, 7, 10, 3)
    # PROOF LEFT AS AN EXERCISE, underlined.
    scrawl(c, 424, 360, 9, 9, 12, 4, CHALK_RED)
    c.put(c.mask(lambda p: p.line([(424, 378), (536, 378)], 1.4)), CHALK_RED)
    # The desk, the stool, a candle burned to nothing, the waste basket.
    g = FLOOR
    for x in (428, 540):
        tavern_plank(c, x, g - 62, x + 11, g - .4, PLANK_DARK)
    tavern_plank(c, 436, g - 20, 542, g - 14, PLANK_DARK)
    tavern_plank(c, 434, g - 63, 546, g - 47, PLANK)
    c.put(c.mask(lambda p: (p.ellipse(462, g - 55, 2.2), p.ellipse(518, g - 55, 2.2))), (214, 168, 84))
    c.put(c.mask(lambda p: p.line([(490, g - 63), (490, g - 47)], 1.2)), TAV_INK)
    tavern_plank(c, 418, g - 70, 562, g - 62, PLANK)
    c.put(c.mask(box(419, g - 69.4, 561, g - 67.6)), PLANK_LIGHT)
    # The candle in its dish, its wax run down.
    inked(c, c.mask(lambda p: p.poly([(464, g - 74), (490, g - 74), (486, g - 70.6), (468, g - 70.6)])), (196, 150, 74))
    inked(c, smooth(c, [(470, g - 74.4), (471, g - 82), (475, g - 85), (480, g - 83), (483, g - 79), (485, g - 74.4)]), (238, 228, 206))
    c.put(c.mask(lambda p: p.line([(476, g - 84), (478, g - 89)], 1.4)), TAV_INK)
    # The papers.
    for dx, dy, turn in ((0, 0, 2), (5, 3, -2), (2, 6, 1)):
        inked(c, c.mask(lambda p: p.poly([(500 + dx, g - 71 - dy), (542 + dx, g - 71 - dy - turn * .4), (540 + dx, g - 75 - dy), (503 + dx, g - 75 - dy)])), PAPER, shade=.1)
    # The stool.
    for x, s_ in ((377, -1), (394, 1)):
        rod(c, [(x, g - 30), (x + s_ * 4, g - 1.6)], 4, PLANK_DARK, ink=TAV_INK, ink_width=.9)
    rod(c, [(375, g - 13), (396, g - 13)], 2.6, PLANK_DARK, ink=TAV_INK, ink_width=.8)
    tavern_plank(c, 367, g - 37, 404, g - 29, PLANK)
    # The waste basket, woven, and the tries in it.
    for i, (x, y, r) in enumerate(((64, 53, 10), (84, 56, 11), (104, 53, 10), (74, 65, 10), (95, 66, 9.5))):
        ball = smooth(c, [(x + r * (1 if k % 2 else .82) * np.cos(k * np.pi / 4 + i), g - y + r * (.9 if k % 2 else .74) * np.sin(k * np.pi / 4 + i)) for k in range(8)])
        inked(c, ball, PAPER, shade=.18)
        c.put(ball * c.mask(lambda p: (p.line([(x - 5, g - y - 2), (x + 1, g - y + 1), (x + 5, g - y - 3)], 1), p.line([(x + 1, g - y + 1), (x - 1, g - y + 6)], 1))), (176, 162, 130))
    basket = c.mask(lambda p: p.poly([(60, g - .6), (110, g - .6), (117, g - 50), (53, g - 50)]))
    inked(c, basket, (168, 124, 74))
    c.put(basket * c.mask(lambda p: [p.line([(85 + d, g - 50), (85 + d * .78, g)], 2.4) for d in range(-27, 30, 9)]), (112, 78, 46))
    c.put(basket * c.mask(lambda p: [p.line([(50, y), (120, y)], 1.8) for y in range(g - 42, g, 8)]), (204, 160, 102), .85)
    rod(c, [(53, g - 50), (117, g - 50)], 4, (190, 144, 88), ink=TAV_INK, ink_width=.9)


PIECES: Dict[str, Piece] = {
    "roots_cracked_wall": Piece((CRACK[0], CRACK[2], CRACK[1], FLOOR), cracked_wall),
    "conjectures_room": Piece((16, 16, W - 16, FLOOR), room),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
