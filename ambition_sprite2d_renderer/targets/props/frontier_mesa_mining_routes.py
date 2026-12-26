"""Front-elevation mining-route overlays for the Western mesa studies."""
from __future__ import annotations

from math import sin, cos, pi

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import western_art as flat_art
from ._incidental_prop_art import targets

WOOD = '#6e4c36'
WOOD_DARK = '#4f3527'
WOOD_LIGHT = '#c79a63'
ROPE = '#b69167'
METAL = '#757a7e'
METAL_LIGHT = '#c9cfd0'
SHADE = (46, 32, 27, 70)
ORE = '#92745d'
CLOTH = '#b36a42'
SIGN = '#d9c090'


def plank_line(c, x0, y, x1, gap=12, color=WOOD_LIGHT):
    x = x0 + 4
    while x < x1 - 4:
        c.line([(x, y), (min(x + gap - 4, x1 - 5), y)], color, 1.1)
        x += gap


def platform(c, x0, y, x1, *, posts=(), braces=(), deck=14, railing=False):
    c.poly([(x0, y), (x1, y), (x1 - 5, y + deck), (x0 + 5, y + deck)], WOOD, WOOD_DARK, 1.3)
    c.line([(x0 + 2, y + 2), (x1 - 2, y + 2)], WOOD_LIGHT, 1.2)
    plank_line(c, x0, y + deck - 5, x1)
    for px, py in posts:
        c.line([(px, y + 2), (px, py)], WOOD_DARK, 3.6)
        c.line([(px - 1, y + 3), (px - 1, py - 1)], WOOD_LIGHT, 1.2)
    for ax, ay, bx, by in braces:
        c.line([(ax, ay), (bx, by)], WOOD_DARK, 2.6)
        c.line([(ax + .6, ay), (bx + .6, by)], WOOD_LIGHT, .8)
    if railing:
        c.line([(x0 + 4, y - 17), (x1 - 4, y - 17)], WOOD_DARK, 2.3)
        for px in range(int(x0 + 10), int(x1 - 4), 22):
            c.line([(px, y - 18), (px, y + 2)], WOOD_DARK, 1.8)
            c.line([(px - .4, y - 18), (px - .4, y + 2)], WOOD_LIGHT, .7)


def ladder(c, x, y0, y1, *, width=12):
    c.line([(x - width / 2, y0), (x - width / 2, y1)], WOOD_DARK, 2.6)
    c.line([(x + width / 2, y0), (x + width / 2, y1)], WOOD_DARK, 2.6)
    c.line([(x - width / 2 - .6, y0), (x - width / 2 - .6, y1)], WOOD_LIGHT, .8)
    c.line([(x + width / 2 - .6, y0), (x + width / 2 - .6, y1)], WOOD_LIGHT, .8)
    y = y0 + 8
    while y < y1 - 4:
        c.line([(x - width / 2 + 1, y), (x + width / 2 - 1, y)], WOOD_LIGHT, 1.3)
        y += 11


def mine_frame(c, x, y, w=60, h=48):
    c.line([(x, y), (x + 9, y - h)], WOOD_DARK, 4.0)
    c.line([(x + w, y), (x + w - 9, y - h)], WOOD_DARK, 4.0)
    c.line([(x + 7, y - h), (x + w - 7, y - h)], WOOD_DARK, 4.0)
    c.line([(x + 6, y - h + 1), (x + w - 7, y - h + 1)], WOOD_LIGHT, 1.2)
    c.line([(x + 14, y), (x + w / 2, y - h * .54), (x + w - 14, y)], WOOD_DARK, 2.6)


def hoist(c, x, y, height=126):
    top = y - height
    c.line([(x - 26, y), (x - 6, top)], WOOD_DARK, 4.2)
    c.line([(x + 26, y), (x + 6, top)], WOOD_DARK, 4.2)
    c.line([(x - 29, y), (x - 9, top)], WOOD_LIGHT, 1.1)
    c.line([(x + 23, y), (x + 3, top)], WOOD_LIGHT, 1.1)
    c.line([(x - 11, top + 7), (x + 11, top + 7)], WOOD_DARK, 4.1)
    c.disk((x, top + 8), 6, METAL, WOOD_DARK, 1.0)
    c.line([(x, top + 8), (x, y - 18)], ROPE, 1.8)
    c.box((x, y - 8), 12, 8, ORE, WOOD_DARK, 1.0, r=2)
    c.line([(x - 18, y - 45), (x + 18, top + 34)], WOOD_DARK, 2.8)
    c.line([(x + 18, y - 45), (x - 18, top + 34)], WOOD_DARK, 2.8)
    c.line([(x - 18, y - 45), (x + 18, top + 34)], WOOD_LIGHT, .9)
    c.line([(x + 18, y - 45), (x - 18, top + 34)], WOOD_LIGHT, .9)


def ore_bin(c, x, y, w=68, h=36):
    c.poly([(x, y), (x + w, y), (x + w - 8, y + h), (x + 8, y + h)], ORE, WOOD_DARK, 1.0)
    c.line([(x + 3, y + 4), (x + w - 4, y + 4)], WOOD_LIGHT, 1.0)
    c.line([(x + 12, y + h), (x + w / 2, y + h + 24), (x + w - 12, y + h)], WOOD_DARK, 2.2)


def rope_bridge(c, x0, x1, y, sag=12, planks=13):
    pts_upper = []
    pts_lower = []
    for i in range(planks + 1):
        t = i / planks
        x = x0 + (x1 - x0) * t
        drop = sag * sin(pi * t)
        pts_upper.append((x, y + drop))
        pts_lower.append((x, y + drop + 16))
    c.line(pts_upper, ROPE, 1.6)
    c.line(pts_lower, ROPE, 1.6)
    for i in range(planks):
        t = (i + .5) / planks
        x = x0 + (x1 - x0) * t
        drop = sag * sin(pi * t)
        c.line([(x, y + drop + 1), (x, y + drop + 15)], ROPE, .9)
        c.line([(x - 8, y + drop + 12), (x + 8, y + drop + 12)], WOOD_DARK, 2.1)
        c.line([(x - 7, y + drop + 11.5), (x + 7, y + drop + 11.5)], WOOD_LIGHT, .7)
    c.line([(x0, y - 5), (x0, y + 16)], WOOD_DARK, 2.6)
    c.line([(x1, y - 5), (x1, y + 16)], WOOD_DARK, 2.6)


def cable(c, points):
    c.line(points, METAL_DARK if (METAL_DARK:='#55595d') else METAL_DARK, 1.4)
    c.line([(x, y - .4) for x, y in points], METAL_LIGHT, .7)


def sign(c, x, y, w=28, h=14):
    c.box((x + w / 2, y + h / 2), w / 2, h / 2, SIGN, WOOD_DARK, 1.0, r=2)
    c.line([(x + 4, y + h / 2), (x + w - 4, y + h / 2)], WOOD_DARK, 1.0)
    c.line([(x + w / 2, y + h), (x + w / 2, y + h + 12)], WOOD_DARK, 2.0)


def overlay_stair(c: Canvas):
    # Main route stitched onto the face shelves.
    mine_frame(c, 185, 576, 78, 56)
    platform(c, 146, 568, 288,
             posts=((160, 624), (198, 618), (238, 616), (278, 608)),
             braces=((160, 596, 197, 620), (238, 596, 198, 622), (278, 596, 240, 620)))
    ladder(c, 312, 492, 572)
    platform(c, 301, 484, 438,
             posts=((318, 548), (356, 542), (410, 533)),
             braces=((318, 512, 355, 546), (410, 510, 358, 544)))
    ladder(c, 468, 384, 489)
    platform(c, 451, 376, 600,
             posts=((470, 437), (523, 440), (578, 433)),
             braces=((470, 402, 522, 441), (578, 402, 525, 442)),
             railing=True)
    platform(c, 624, 350, 760,
             posts=((640, 432), (688, 425), (742, 413)),
             braces=((640, 378, 687, 430), (742, 378, 689, 428)),
             railing=True)
    platform(c, 608, 255, 726,
             posts=((626, 324), (678, 317), (714, 301)),
             braces=((626, 280, 677, 321), (714, 279, 680, 320)),
             railing=True)
    sign(c, 720, 230)
    # Low exploratory branch.
    platform(c, 188, 642, 292, posts=((205, 682), (275, 676)), braces=((205, 652, 274, 679),))
    ladder(c, 350, 623, 658)


def overlay_arch(c: Canvas):
    mine_frame(c, 284, 492, 108, 62)
    platform(c, 216, 480, 418,
             posts=((232, 550), (277, 545), (328, 540), (392, 529)),
             braces=((232, 509, 276, 548), (328, 507, 277, 548), (392, 508, 330, 542)),
             railing=True)
    ladder(c, 250, 360, 482)
    platform(c, 182, 354, 340,
             posts=((196, 414), (242, 416), (302, 408)),
             braces=((196, 377, 241, 416), (302, 378, 244, 417)),
             railing=True)
    ladder(c, 492, 356, 470)
    platform(c, 426, 352, 574,
             posts=((444, 414), (495, 417), (556, 410)),
             braces=((444, 376, 494, 417), (556, 376, 497, 417)),
             railing=True)
    platform(c, 512, 240, 680,
             posts=((532, 316), (597, 310), (656, 294)),
             braces=((532, 264, 596, 312), (656, 263, 598, 313)),
             railing=True)
    ore_bin(c, 534, 206, 82, 32)


def overlay_rim(c: Canvas):
    hoist(c, 738, 176, 122)
    platform(c, 666, 210, 848,
             posts=((681, 275), (739, 276), (798, 264), (840, 247)),
             braces=((681, 228, 738, 277), (798, 228, 740, 277), (840, 228, 800, 265)),
             railing=True)
    ore_bin(c, 805, 176, 86, 34)
    cable(c, [(740, 61), (740, 91), (746, 124), (747, 176)])
    platform(c, 548, 382, 700,
             posts=((566, 456), (620, 450), (680, 430)),
             braces=((566, 405, 620, 452), (680, 405, 622, 452)),
             railing=True)
    mine_frame(c, 573, 506, 72, 50)
    platform(c, 496, 494, 664,
             posts=((512, 572), (566, 565), (629, 551)),
             braces=((512, 517, 565, 567), (629, 516, 568, 567)),
             railing=True)
    ladder(c, 806, 488, 612)
    platform(c, 760, 476, 904,
             posts=((776, 560), (832, 551), (890, 537)),
             braces=((776, 501, 831, 552), (890, 501, 833, 552)),
             railing=True)
    ladder(c, 455, 590, 760)
    platform(c, 414, 580, 542, posts=((431, 646), (522, 628)), braces=((431, 599, 520, 630),))
    platform(c, 327, 695, 448, posts=((345, 760), (430, 742)), braces=((345, 713, 428, 744),))
    sign(c, 849, 152)


def bridge_stair_arch(c: Canvas):
    rope_bridge(c, 24, 334, 78, sag=10, planks=14)


def bridge_arch_rim(c: Canvas):
    rope_bridge(c, 20, 356, 92, sag=14, planks=15)


ART = {
    'frontier_route_overlay_stair_mesa': flat_art((880, 740), overlay_stair, 'wood'),
    'frontier_route_overlay_arch_mesa': flat_art((760, 640), overlay_arch, 'wood'),
    'frontier_route_overlay_rim_mesa': flat_art((980, 900), overlay_rim, 'wood'),
    'frontier_route_bridge_stair_arch': flat_art((360, 120), bridge_stair_arch, 'wood'),
    'frontier_route_bridge_arch_rim': flat_art((380, 140), bridge_arch_rim, 'wood'),
}
ROLES = {name: 'terrain' for name in ART}
TARGETS = targets(ART)
