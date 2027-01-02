"""Scenery of Mara Town, in the Unfinished dimension
(`docs/planning/game/unfinished-dimension.md`).

The Boss's agents built this town with no direction, and each house came out
the same: copper, timber, a warm lamp and a gear. So there is one house, and
the street has it five times. Nothing that a gear turns does anything. The
lighthouse stands over the void, and there is no sea.

The rooms are written by `game/ambition_map_assets/ambition_content/generators/
unfinished/make_specs.py`. A piece that stands alone is drawn on its own
ground, y 0. The tavern's pieces are in the coordinates of their room.

A gear is a piece of its own, and it turns by two teeth in its loop. The large
and the small gear have teeth of one pitch and turn against each other. Put
their middles `MESH` apart, across or down, and they stay in mesh.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import INK, Piece, targets
from ._town_kit import box, mix, scale
from .fantasy_country_props import timber_window

PAL = {
    "stone": (150, 142, 136), "stone_light": (196, 188, 178), "trim": (92, 62, 44), "dark": (30, 26, 30),
    "glass_top": (255, 226, 160), "glass_low": (214, 150, 84), "lamp": (255, 214, 140), "wood": (110, 78, 52),
    "leaf": (96, 124, 92), "iron": (56, 58, 66), "brass": (212, 168, 88), "glaze": (210, 200, 180),
}
CREAM = (226, 208, 174)
COPPER = (184, 108, 68)
COPPER_LIGHT = (232, 164, 112)
COPPER_DARK = (116, 62, 44)
TEAL = (52, 104, 108)
BRASS = PAL["brass"]
BRASS_DARK = (140, 100, 46)
IRON = PAL["iron"]
WOOD = PAL["wood"]
WOOD_DARK = (70, 48, 34)
WHITE = (236, 230, 218)

#: The house, from its middle and its ground: the walks that the room places.
HOUSE_HALF = 176
SHOP_H = 128
EAVE = 288
#: How far apart the middles of a large and a small gear in mesh are.
MESH = 111
#: The clock tower and the lighthouse.
CLOCK_TOP = 560
LIGHT_GALLERY = 832
#: The tavern.
TAVERN_FLOOR = 512
BAR_TOP = 464
#: The top of the machine on the bar.
MACHINE_TOP = 282


def gear_shape(x, y, r, teeth, turn):
    """The outline of a gear whose first tooth is at `turn` (0 to 1 tooth)."""
    points, step = [], 2 * math.pi / teeth
    for tooth in range(teeth):
        a = (tooth + turn) * step
        for at, rr in ((-.27, .84), (-.17, 1.0), (.17, 1.0), (.27, .84)):
            points.append((x + math.cos(a + at * step) * r * rr, y + math.sin(a + at * step) * r * rr))
    return points


def gear(c, x, y, r, teeth, turn, colour, spokes=5):
    dark, light = scale(colour, .55), mix(colour, (255, 244, 214), .45)
    body = c.mask(lambda p: p.poly(gear_shape(x, y, r, teeth, turn)))
    c.put(body, colour)
    # The light comes from above, so the rim is lit there at each turn.
    c.tone(body * np.clip((y - c.y) / r, -1, 1), .22)
    c.put(c.mask(lambda p: p.ring(x, y, r * .82, r * .05)), light, .8)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * .66)), dark)
    def bars(p):
        for i in range(spokes):
            a = 2 * math.pi * (i + turn * spokes / teeth) / spokes
            p.line([(x, y), (x + math.cos(a) * r * .7, y + math.sin(a) * r * .7)], r * .13)
    c.put(c.mask(bars), colour)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * .24)), light)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * .11)), PAL["dark"])


def turning(r, teeth, way, colour):
    def draw(c, k, t):
        # Half as many spokes as teeth: they repeat each two teeth.
        # The small gear has a gap where the large one has a tooth.
        gear(c, 0, 0, r, teeth, way * t * 2 + (0 if way > 0 else .5), colour, teeth // 2)
    return draw


def gear_post(axles):
    """The iron post that carries the axles of a gear train, in front of it.
    `axles`: how high each one is over the ground."""
    def draw(c, k):
        top = -max(axles) - 20
        c.put(c.mask(lambda p: p.poly([(-6, top), (6, top), (9, -8), (-9, -8)])), IRON)
        c.put(c.mask(lambda p: p.poly([(-6, top), (-3, top), (-5, -8), (-9, -8)])), mix(IRON, WHITE, .35))
        c.put(c.mask(lambda p: p.ellipse(0, top, 8, 6)), COPPER)
        c.put(c.mask(lambda p: [p.poly([(s * 7, -44), (s * 9, -44), (s * 26, -8), (s * 18, -8)]) for s in (-1, 1)]), IRON)
        c.put(c.mask(box(-32, -8, 32, 0)), scale(IRON, .7))
        c.put(c.mask(box(-32, -8, 32, -5)), mix(IRON, WHITE, .3))
        for y in axles:
            c.put(c.mask(lambda p, y=y: p.ellipse(0, -y, 15)), IRON)
            c.put(c.mask(lambda p, y=y: p.ellipse(-1, -y - 1, 11)), BRASS)
            c.put(c.mask(lambda p, y=y: p.ellipse(0, -y, 5)), BRASS_DARK)
            c.put(c.mask(lambda p, y=y: [p.ellipse(x, -y, 1.6) for x in (-12.6, 12.6)]), PAL["brass"])
    return draw


def lamp_glow(c, x, y, r):
    c.light(c.mask(lambda p: p.ellipse(x, y, r), blur=r * .35), PAL["lamp"], .35)


def board(c, x0, y0, x1, y1):
    """A dark sign board. The room writes on it."""
    c.put(c.mask(box(x0, y0, x1, y1)), COPPER_DARK)
    c.put(c.mask(box(x0 + 2.5, y0 + 2.5, x1 - 2.5, y1 - 2.5)), (34, 52, 56))


def house(c, k):
    """The house. A shop with a balcony over it, two windows, and an attic."""
    k.ground = 0
    h = HOUSE_HALF
    k.wall(-h + 10, -SHOP_H, h - 10, 0, (142, 128, 118), "stone", "shop")
    k.wall(-h, -EAVE, h, -SHOP_H, CREAM, "plaster", "upper")
    k.timber(-h, -EAVE, h, -SHOP_H, WOOD_DARK, posts=6, tag="frame")
    k.gable(-h, h, -EAVE, 148, COPPER, overhang=18, tag="roof")
    k.eave_shade(-h, h, -EAVE, 18)
    k.eave_shade(-h + 10, h - 10, -SHOP_H + 8, 14)
    # The balcony: the room's walk is its top.
    c.put(c.mask(box(-h - 8, -SHOP_H, h + 8, -SHOP_H + 9)), WOOD)
    c.put(c.mask(box(-h - 8, -SHOP_H, h + 8, -SHOP_H + 2.5)), mix(WOOD, (255, 236, 200), .5))
    c.put(c.mask(lambda p: [p.poly([(x, -SHOP_H + 9), (x + 12, -SHOP_H + 9), (x + 6, -SHOP_H + 24)]) for x in range(-h, h - 6, 54)]), WOOD_DARK)
    # The leaf is 92 high and 42 wide, and the fanlight ends under the balcony.
    k.door(-92, 42, 115, TEAL, glass_lit=.9)
    # The shop window has gears in it.
    k.window(56, -104, 150, 70, "rect", lit=.75, bars=False, tag="shopwin")
    for x, y, r, teeth in ((18, -62, 25, 14), (58, -72, 19, 12), (92, -56, 23, 14)):
        gear(c, x, y, r, teeth, .2, BRASS)
    for x in (-96, 0, 96):
        k.window(x, -244, 40, 62, "arch", shutters=TEAL, lit=.85, tag=f"up{x}")
    k.window(0, -EAVE - 74, 40, 40, "round", lit=.8, tag="attic")
    k.lamp(-146, 74, IRON, lit=1.0)
    lamp_glow(c, -146, -74, 16)
    board(c, -166, -156, 166, -SHOP_H)


def clock_tower(c, k):
    """The clock tower. It strikes every hour, and it is right."""
    k.ground = 0
    k.wall(-92, -CLOCK_TOP, 92, 0, (150, 136, 124), "stone", "tower")
    for x in (-92, 74):
        k.wall(x, -CLOCK_TOP, x + 18, 0, (176, 162, 146), "limestone", f"quoin{x}")
    k.gable(-92, 92, -CLOCK_TOP, 150, COPPER, overhang=16, tag="spire")
    k.eave_shade(-92, 92, -CLOCK_TOP, 20)
    for y in (-128, -256, -384):
        c.put(c.mask(box(-98, y + 2, 98, y + 10)), mix(PAL["stone_light"], WOOD, .3))
    k.door(0, 48, 88, TEAL, glass_lit=.8)
    for y in (-226, -354):
        k.window(0, y, 34, 66, "arch", lit=.8, tag=f"tw{y}")
    x, y, r = 0, -CLOCK_TOP + 92, 62
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 8)), COPPER_DARK)
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 4)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(x, y, r - 3)), WHITE)
    c.put(c.mask(lambda p: [p.line([(x + math.cos(a) * r * .74, y + math.sin(a) * r * .74), (x + math.cos(a) * r * .88, y + math.sin(a) * r * .88)], 4 if i % 3 == 0 else 2)
                            for i in range(12) for a in [i * math.pi / 6]]), PAL["dark"])


def clock_hands(c, k, t):
    """The hands of the tower's clock, one step of the minute in each frame."""
    for length, width, turn in ((44, 4, t), (28, 6, .17 + math.floor(t * 12) / 144)):
        a = turn * 2 * math.pi - math.pi / 2
        c.put(c.mask(lambda p: p.line([(-math.cos(a) * 8, -math.sin(a) * 8), (math.cos(a) * length, math.sin(a) * length)], width)), PAL["dark"])
    c.put(c.mask(lambda p: p.ellipse(0, 0, 5)), BRASS)


def gatehouse(c, k):
    """The town gate: two posts and an arch, with a gear for a crest."""
    for x in (-112, 80):
        k.wall(x, -230, x + 32, 0, (150, 136, 124), "stone", f"post{x}")
        c.put(c.mask(box(x - 6, -238, x + 38, -228)), PAL["stone_light"])
        c.put(c.mask(box(x - 6, -12, x + 38, 0)), scale(PAL["stone"], .8))
    arch = c.mask(lambda p: p.poly([(-118, -228), (118, -228), (92, -276), (0, -300), (-92, -276)]))
    c.put(arch, WOOD)
    c.tone(arch * (c.noise("arch", 30, 6, 2) - .5), .3)
    c.put(c.mask(lambda p: p.line([(-118, -230), (-92, -276), (0, -300), (92, -276), (118, -230)], 5)), COPPER)
    board(c, -84, -268, 84, -236)
    c.put(c.mask(lambda p: [p.rect(x, -238, x + 2, -212) for x in (-66, 64)]), IRON)
    board(c, -78, -214, 78, -184)
    for x in (-96, 96):
        c.put(c.mask(box(x - 1.5, -196, x + 1.5, -180)), IRON)
        c.put(c.mask(lambda p: p.ellipse(x, -172, 9, 11)), PAL["lamp"])
        c.put(c.mask(lambda p: p.ring(x, -172, 11, 2)), IRON)
        lamp_glow(c, x, -172, 34)


def lighthouse(c, k):
    """The lighthouse, white with copper bands. Its ground is y 0."""
    top, half_low, half_high = -LIGHT_GALLERY, 104, 66

    def half(y):
        return half_low + (half_high - half_low) * (y / top)
    tower = c.mask(lambda p: p.poly([(-half_low, 0), (half_low, 0), (half_high, top), (-half_high, top)]))
    c.put(tower, WHITE)
    c.tone(tower * (c.noise("render", 30, 160, 2) - .5), .05)
    for y in range(-128, top, -256):
        c.put(tower * c.mask(box(-120, y - 128, 120, y)), COPPER)
    c.tone(tower * np.clip(c.x / 100, 0, 1), -.34)
    c.tone(tower * np.clip(-(c.x + 30) / 70, 0, 1), .10)
    c.put(c.mask(lambda p: p.line([(-half_low, 0), (-half_high, top)], 2.4)), WHITE)
    k.ground = 0
    k.door(0, 48, 90, TEAL, glass_lit=.8)
    for i, y in enumerate(range(-250, top, -160)):
        k.window((-1) ** i * 18, y, 24, 42, "arch", lit=.9, tag=f"l{y}")
    board(c, -76, -126, 76, -97)
    # The gallery: the room's walk is its top.
    c.put(c.mask(box(-104, top, 104, top + 12)), IRON)
    c.put(c.mask(box(-104, top, 104, top + 3)), mix(IRON, WHITE, .5))
    c.put(c.mask(lambda p: [p.poly([(s * 66, top + 40), (s * 66, top + 12), (s * 98, top + 12)]) for s in (-1, 1)]), scale(IRON, .8))
    c.put(c.mask(lambda p: ([p.rect(x, top - 34, x + 2.4, top) for x in range(-102, 104, 17)], p.rect(-104, top - 36, 104, top - 32))), IRON)
    # The lamp room.
    room = c.mask(box(-44, top - 104, 44, top))
    c.put(room, PAL["lamp"])
    c.light(c.mask(lambda p: p.ellipse(0, top - 54, 34, 42), blur=9), (255, 250, 226), .9)
    c.put(c.mask(lambda p: ([p.rect(x, top - 104, x + 4, top) for x in (-46, -17, 13, 42)], p.rect(-46, top - 58, 46, top - 55))), IRON)
    c.put(c.mask(lambda p: p.poly([(-60, top - 102), (60, top - 102), (30, top - 146), (0, top - 160), (-30, top - 146)])), COPPER)
    c.put(c.mask(lambda p: p.line([(-58, top - 104), (-30, top - 146), (0, top - 160)], 3)), COPPER_LIGHT)
    c.put(c.mask(lambda p: (p.rect(-1.5, top - 190, 1.5, top - 158), p.ellipse(0, top - 166, 6))), BRASS)


def beam(c, k, t):
    """The light, which turns: each beam gets long, then short and gone, and
    comes round on the other side. Flat bands of light, not a soft cloud."""
    a = t * 2 * math.pi
    for side in (0, math.pi):
        reach = math.cos(a + side)
        if abs(reach) < .08:
            continue
        x = reach * 696
        spread = 26 + 58 * abs(reach)
        for wide, strength in ((1.0, .20), (.6, .22), (.28, .30)):
            c.put(c.mask(lambda p: p.poly([(0, -7 * wide), (x, -spread * wide), (x, spread * wide), (0, 7 * wide)])), (255, 236, 176), strength)
    c.put(c.mask(lambda p: p.ellipse(0, 0, 15 + 6 * abs(math.cos(a)))), (255, 250, 226), .9)


def rowboat(c, k):
    """A boat on two trestles. It has never been in water."""
    c.put(c.mask(lambda p: [p.line([(x - 12, 0), (x, -26), (x + 12, 0)], 5) for x in (-46, 46)]), WOOD_DARK)
    hull = c.mask(lambda p: p.poly([(-98, -66), (98, -66), (74, -34), (50, -24), (-50, -24), (-74, -34)]))
    c.put(hull, TEAL)
    c.put(hull * c.mask(lambda p: [p.line([(-96, y), (96, y)], 1.6) for y in (-54, -43, -33)]), scale(TEAL, .6))
    c.put(c.mask(lambda p: p.line([(-100, -66), (100, -66)], 6)), WOOD)
    c.put(c.mask(lambda p: p.line([(-66, -70), (92, -92)], 4)), mix(WOOD, WHITE, .35))
    c.put(c.mask(lambda p: p.poly([(84, -98), (112, -98), (110, -88), (88, -86)])), mix(WOOD, WHITE, .35))


def tavern_wall(c, k):
    """The Copper Cog's back wall: boards, two windows, and pipes."""
    w, g = 1280, TAVERN_FLOOR
    k.wall(0, 0, w, g, (122, 88, 62), "plain", "boards")
    c.put(c.mask(lambda p: [p.rect(x, 0, x + 1.6, g) for x in range(24, w, 32)]), WOOD_DARK, .7)
    c.tone(c.mask(box(0, 0, w, g)) * (c.noise("board", 40, 6, 3) - .5), .28)
    k.wall(0, 392, w, g, (92, 62, 46), "plain", "wainscot")
    # The wainscot: panels in frames, each with its lit and its dark edge, and
    # a skirting board under them.
    rail, dark, light = (116, 80, 58), (58, 38, 30), (150, 108, 78)
    for post, end in ((18, 312), (330, 632), (650, 952), (970, 1262)):
        n = 3
        wide = (end - post) / n
        for i in range(n):
            x0, x1 = post + i * wide + 9, post + (i + 1) * wide - 9
            c.put(c.mask(box(x0 - 2, 408, x1 + 2, 488)), dark)
            c.put(c.mask(box(x0, 410, x1, 486)), rail)
            c.put(c.mask(box(x0 + 9, 419, x1 - 9, 477)), dark)
            c.put(c.mask(box(x0 + 11, 421, x1 - 9, 477)), (100, 68, 50))
            c.put(c.mask(lambda p, x0=x0, x1=x1: (p.rect(x0, 410, x1, 412), p.rect(x0 + 11, 475, x1 - 9, 477))), light)
    c.tone(c.mask(box(0, 396, w, g)) * (c.noise("wainscot", 34, 5, 3) - .5), .2)
    c.put(c.mask(box(0, 494, w, g)), dark)
    c.put(c.mask(box(0, 494, w, 497)), rail)
    c.put(c.mask(box(0, 386, w, 398)), COPPER_DARK)
    c.put(c.mask(box(0, 388, w, 396)), COPPER)
    c.put(c.mask(box(0, 388, w, 390)), COPPER_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, 393, 1.6) for x in range(40, w, 32)]), COPPER_DARK)
    c.put(c.mask(lambda p: [p.rect(x, 32, x + 18, g) for x in (0, 312, 632, 952, 1262)]), WOOD_DARK)
    c.put(c.mask(box(0, 60, w, 78)), WOOD_DARK)
    k.ground = g
    for x in (180, 480):
        timber_window(c, x - 46, 178)
    # One pipe goes along the wall, down, and back to where it began.
    pipe = [(660, 120), (1240, 120), (1240, 330), (980, 330), (980, 160), (700, 160), (700, 120)]
    c.put(c.mask(lambda p: p.line(pipe, 11)), COPPER_DARK)
    c.put(c.mask(lambda p: p.line(pipe, 7)), COPPER)
    c.put(c.mask(lambda p: p.line([(x, y - 2) for x, y in pipe], 1.8)), COPPER_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 9) for x, y in pipe]), BRASS_DARK)
    for x in (330, 650, 970):
        c.put(c.mask(box(x - 1, 78, x + 1, 128)), IRON)
        c.put(c.mask(lambda p: p.ellipse(x, 138, 10, 12)), PAL["lamp"])
        lamp_glow(c, x, 138, 30)


def tavern_bar(c, k):
    """The bar, and the machine that fills one mug with nine gears' work."""
    g, y = TAVERN_FLOOR, BAR_TOP
    front = c.mask(box(760, y, 1200, g))
    c.put(front, WOOD)
    c.tone(front * (c.noise("bar", 30, 5, 2) - .5), .3)
    c.put(c.mask(lambda p: [p.rect(x, y + 16, x + 3, g - 6) for x in range(780, 1200, 60)]), WOOD_DARK)
    c.put(c.mask(box(748, y, 1212, y + 10)), COPPER)
    c.put(c.mask(box(748, y, 1212, y + 3)), COPPER_LIGHT)
    # The machine.
    top = MACHINE_TOP
    c.put(c.mask(box(1056, top, 1184, y)), COPPER_DARK)
    c.put(c.mask(box(1062, top + 6, 1178, y - 6)), scale(COPPER, .8))
    for x, yy, r, teeth in ((1090, top + 38, 24, 14), (1132, top + 32, 18, 12), (1156, top + 64, 20, 12), (1104, top + 84, 20, 12),
                            (1142, top + 102, 19, 12), (1084, top + 121, 18, 12), (1118, top + 134, 18, 12), (1156, top + 139, 19, 12), (1088, top + 158, 15, 10)):
        gear(c, x, yy, r, teeth, .1, BRASS)
    c.put(c.mask(lambda p: p.line([(1062, y - 24), (1040, y - 24), (1040, y - 14)], 4)), BRASS)
    c.put(c.mask(box(1036, y - 9, 1045, y)), WHITE)
    c.put(c.mask(lambda p: p.ring(1046, y - 5, 3, 1)), WHITE)
    # The other mugs are the same mug.
    for x in range(784, 1000, 36):
        c.put(c.mask(box(x, y - 9, x + 9, y)), WHITE)
        c.put(c.mask(lambda p: p.ring(x + 10, y - 5, 3, 1)), WHITE)


def tavern_table(c, k):
    c.put(c.mask(box(-70, -48, 70, -39)), WOOD)
    c.put(c.mask(box(-70, -48, 70, -45)), mix(WOOD, WHITE, .4))
    c.put(c.mask(lambda p: (p.rect(-6, -39, 6, -6), p.poly([(-34, 0), (-8, -14), (8, -14), (34, 0)]))), WOOD_DARK)
    c.put(c.mask(box(-22, -57, -13, -48)), WHITE)
    c.put(c.mask(lambda p: p.ring(-12, -53, 3, 1)), WHITE)
    gear(c, 22, -53, 5, 8, 0, BRASS)


def works_board(c, k):
    c.put(c.mask(lambda p: [p.rect(x, -40, x + 6, 0) for x in (-150, 144)]), IRON)
    board(c, -204, -76, 204, -20)


def plinths(c, k):
    """A plinth. It stands on a plinth."""
    for x, foot, w, h in ((0, 0, 92, 74), (0, -74, 64, 62)):
        c.put(c.mask(box(x - w / 2 + 7, foot - h + 9, x + w / 2 - 7, foot - 10)), WHITE)
        c.put(c.mask(box(x - w / 2 + 15, foot - h + 18, x + w / 2 - 15, foot - 18)), mix(WHITE, IRON, .22))
        c.put(c.mask(box(x - w / 2, foot - 10, x + w / 2, foot)), mix(WHITE, IRON, .12))
        c.put(c.mask(box(x - w / 2, foot - h, x + w / 2, foot - h + 9)), mix(WHITE, IRON, .06))
        c.put(c.mask(box(x - w / 2, foot - h, x + w / 2, foot - h + 2.5)), WHITE)


def cellar(c, k):
    """The wall under the street: stone, pipes, and the axles of the gears over it."""
    c.put(c.mask(box(0, 0, 1200, 448)), (74, 72, 84))
    c.tone(c.mask(box(0, 0, 1200, 448)) * (c.noise("cellar", 60, 4, 2) - .5), .25)
    c.put(c.mask(lambda p: [p.rect(0, y, 1200, y + 2) for y in range(48, 448, 48)]), (56, 54, 66))
    c.put(c.mask(lambda p: [p.rect(x + (y // 48 % 2) * 48, y, x + 2 + (y // 48 % 2) * 48, y + 48) for y in range(0, 448, 48) for x in range(0, 1200, 96)]), (56, 54, 66))
    for y, colour in ((70, COPPER_DARK), (88, BRASS_DARK)):
        c.put(c.mask(box(0, y, 1200, y + 10)), colour)
        c.put(c.mask(box(0, y, 1200, y + 2.5)), mix(colour, WHITE, .35))
    # Each axle comes down from the street, and is not joined to a thing.
    for x in (420, 980):
        c.put(c.mask(box(x - 5, 0, x + 5, 210)), IRON)
        gear(c, x, 214, 44, 12, .1, COPPER)


PIECES: Dict[str, Piece] = {
    "mara_plinths": Piece.foreground((-50, -140, 50, 0), plinths, ink=INK),
    "mara_cellar": Piece((0, 0, 1200, 448), cellar),
    "mara_works_board": Piece.foreground((-208, -80, 208, 0), works_board, ink=INK),
    "mara_house": Piece.foreground((-204, -444, 204, 0), house, ink=INK),
    "mara_clock_tower": Piece.foreground((-120, -720, 120, 0), clock_tower, ink=INK),
    "mara_clock_hands": Piece((-48, -48, 48, 48), clock_hands, frames=12, frame_ms=5000),
    "mara_gatehouse": Piece.foreground((-136, -312, 136, 0), gatehouse, ink=INK),
    "mara_gear_large": Piece((-82, -82, 82, 82), turning(80, 16, 1, COPPER), px=3, frames=16, frame_ms=90, ink=INK),
    "mara_gear_small": Piece((-42, -42, 42, 42), turning(40, 8, -1, BRASS), px=3, frames=16, frame_ms=90, ink=INK),
    "mara_gear_post": Piece.foreground((-36, -236, 36, 0), gear_post((86, 86 + MESH)), ink=INK),
    "mara_gear_post_low": Piece.foreground((-36, -140, 36, 0), gear_post((112,)), ink=INK),
    "mara_lighthouse": Piece.foreground((-128, -1032, 128, 0), lighthouse, ink=INK),
    "mara_light_beam": Piece((-700, -92, 700, 92), beam, px=.5, frames=24, frame_ms=170),
    "mara_rowboat": Piece.foreground((-116, -106, 116, 0), rowboat, ink=INK),
    "mara_tavern_wall": Piece((0, 0, 1280, TAVERN_FLOOR), tavern_wall),
    "mara_tavern_bar": Piece.foreground((744, MACHINE_TOP - 6, 1216, TAVERN_FLOOR), tavern_bar, ink=INK),
    "mara_tavern_table": Piece.foreground((-76, -88, 76, 0), tavern_table, ink=INK),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
