"""Draw the Frontier's passenger train and its station platform.

The cars use the Number 9 freight's room coordinates (`frontier_slice_props`):
the rail is at y 720, a car floor at y 608 and a car roof at y 480. Each car
starts at x 0. The game draws a car on the moving platform that is its floor or
its roof, so the walk lines here are the platforms in `generators/frontier/rail_line.py`.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import mix, scale
from .frontier_slice_props import (
    BOXCAR_BROWN, BRASS, GLOW, PAL, PLANK, PLANK_DARK, PLANK_LIGHT, RAIL, RAIL_CREAM, RAIL_EDGE, RAIL_INK,
    RAIL_IRON, SLAG_GLOW, STEEL_LIGHT, UNDER, box, box_car, deck_edge, flat_car, freight_gangway, girder,
    lamp_glow, planks, rail_bolts, rail_sill, rail_stencil, rail_truck, wheels,
)

FLOOR = 608
ROOF = 480
COACH = 560
#: The bridge plate from a car's floor to the next car.
GANGWAY = 48
LINE_GREEN = (52, 84, 72)
LINE_CREAM = (214, 190, 148)
LINER = (112, 74, 50)
SEAT = (138, 52, 44)


def _bench(c, x, facing):
    """A slatted seat for two, seen from its side."""
    back = x if facing > 0 else x + 40
    c.put(c.mask(lambda p: [p.rect(xx, 588, xx + 4, FLOOR) for xx in (x + 5, x + 34)]), RAIL_INK)
    c.put(c.mask(box(x, 580, x + 43, 590)), scale(SEAT, .62))
    c.put(c.mask(box(x + 1, 578, x + 42, 586)), SEAT)
    c.put(c.mask(lambda p: p.line([(back, 584), (back - 5 * facing, 548)], 8)), scale(SEAT, .62))
    c.put(c.mask(lambda p: p.line([(back, 582), (back - 5 * facing, 549)], 5)), SEAT)
    c.put(c.mask(lambda p: p.line([(back - 5 * facing, 547), (back - 5 * facing, 553)], 9)), BRASS)


def coach(tag, number):
    """A passenger coach with its near wall cut away: its seats, lamps and
    windows are behind the people in it."""

    def draw(c, k):
        k.ground = RAIL
        x0, x1 = 0, COACH
        # The far wall: a paneled dado, and the sky through its windows.
        planks(c, None, x0 + 6, ROOF + 18, x1 - 6, FLOOR, LINER, step=14, vertical=True, tag=(tag, "far wall"))
        wall = c.mask(box(x0 + 6, ROOF + 18, x1 - 6, FLOOR))
        c.tone(wall * np.clip((ROOF + 60 - c.y) / 42, 0, 1), -.28)
        c.put(c.mask(box(x0 + 6, 568, x1 - 6, FLOOR)), scale(LINER, .74))
        c.put(c.mask(box(x0 + 6, 566, x1 - 6, 570)), LINE_CREAM, .8)
        c.put(c.mask(lambda p: [p.rect(x, 575, x + 30, 602) for x in range(20, x1 - 36, 40)]), scale(LINER, .64))
        for x in range(70, x1 - 90, 86):
            c.put(c.mask(box(x - 5, 507, x + 61, 563)), scale(LINER, .5))
            c.put(c.mask(box(x - 2, 510, x + 58, 560)), LINE_CREAM)
            glass = c.mask(box(x + 2, 514, x + 54, 556))
            c.put(glass, (150, 186, 190))
            c.tone(glass * np.clip((c.y - 514) / 42, 0, 1), .16)
            c.put(c.mask(lambda p: p.poly([(x + 2, 548), (x + 20, 541), (x + 40, 547), (x + 54, 540),
                                           (x + 54, 556), (x + 2, 556)])), (190, 142, 98))
            c.put(c.mask(lambda p: p.poly([(x + 10, 514), (x + 20, 514), (x + 8, 540), (x + 2, 540)])), (214, 230, 224), .5)
            c.put(c.mask(box(x + 26, 512, x + 29, 558)), LINE_CREAM)
            # A blind, drawn part of the way on some windows.
            if (x // 86) % 3 == number % 3:
                c.put(c.mask(box(x + 2, 514, x + 54, 530)), (176, 150, 104))
                c.put(c.mask(box(x + 2, 529, x + 54, 531)), scale(BRASS, .7))
        # A luggage rack over the seats, with what people put on it.
        c.put(c.mask(box(64, 502, x1 - 64, 504)), BRASS)
        for x, w, h, colour in ((92, 34, 11, PLANK_DARK), (186, 26, 9, SEAT), (330, 40, 12, LINE_GREEN), (438, 28, 10, PLANK)):
            c.put(c.mask(box(x, 502 - h, x + w, 502)), scale(colour, .55))
            c.put(c.mask(box(x + 1.5, 503 - h, x + w - 1.5, 500)), colour)
            c.put(c.mask(lambda p: [p.rect(xx, 502 - h, xx + 2, 502) for xx in (x + 7, x + w - 9)]), LINE_CREAM, .7)
        for x in range(76, x1 - 130, 112):
            _bench(c, x, 1)
            _bench(c, x + 58, -1)
        # The two ends: open doorways between the end posts.
        for x in (x0, x1 - 10):
            c.put(c.mask(box(x, ROOF + 12, x + 10, 526)), RAIL_INK)
            c.put(c.mask(box(x + 2, ROOF + 12, x + 8, 524)), LINE_GREEN)
        for x in (150, 280, 410):
            c.put(c.mask(box(x - 1, ROOF + 16, x + 1, 496)), RAIL_INK)
            lamp_glow(c, x, 499, 46, .34)
        # The cut edge of the near wall, below the floor, and the roof.
        c.put(c.mask(box(x0, FLOOR, x1, UNDER - 16)), scale(LINE_GREEN, .62))
        c.put(c.mask(box(x0 + 2, FLOOR + 5, x1 - 2, UNDER - 18)), LINE_GREEN)
        c.put(c.mask(box(x0 + 8, FLOOR + 14, x1 - 8, FLOOR + 16)), BRASS)
        c.put(c.mask(box(x0 + 8, UNDER - 27, x1 - 8, UNDER - 25)), BRASS)
        deck_edge(c, x0, x1, FLOOR, PLANK_LIGHT)
        rail_stencil(c, x1 / 2 - 40, FLOOR + 22, f"N4-0{number}", 14, LINE_CREAM)
        roof = c.mask(lambda p: p.poly([(x0 - 6, ROOF + 17), (x0 - 6, ROOF + 7), (x0 + 8, ROOF),
                                        (x1 - 8, ROOF), (x1 + 6, ROOF + 7), (x1 + 6, ROOF + 17)]))
        c.put(roof, RAIL_INK)
        c.put(c.mask(box(x0 - 3, ROOF + 8, x1 + 3, ROOF + 15)), LINE_GREEN)
        c.put(c.mask(box(x0 - 3, ROOF + 12, x1 + 3, ROOF + 14)), BRASS)
        deck_edge(c, x0 + 6, x1 - 6, ROOF, mix(RAIL_EDGE, LINE_CREAM, .4))
        rail_bolts(c, [(x, ROOF + 10) for x in range(x0 + 14, x1 - 6, 38)], 1.1)
        rail_sill(c, x0, x1, UNDER - 16, UNDER)
        wheels(c, x0, x1, tag=tag, wheeled=False)
        freight_gangway(c, x1, x1 + GANGWAY)

    return draw


def coach_outside(tag, number):
    """The near wall of a coach, over the cutaway that `coach` draws: closed
    end doors, and a row of windows with the lamps on behind them. The roof,
    the floor's edge and the wheels are the cutaway's."""

    def draw(c, k):
        k.ground = RAIL
        x0, x1, top = 0, COACH, ROOF + 16
        wall = c.mask(box(x0, top, x1, FLOOR + 5))
        planks(c, None, x0, top, x1, FLOOR + 5, LINE_GREEN, step=9, vertical=True, tag=(tag, "outside"))
        c.tone(wall * np.clip((top + 14 - c.y) / 14, 0, 1), -.3)
        # The letter board, the belt rail, and the panels under the windows.
        c.put(c.mask(box(x0, 564, x1, 568)), scale(LINE_GREEN, .6))
        c.put(c.mask(box(x0, 564, x1, 565.6)), BRASS)
        c.put(c.mask(box(x0, FLOOR - 2, x1, FLOOR + 5)), scale(LINE_GREEN, .62))
        panels = [x for x in range(66, x1 - 90, 86)]
        for x in panels:
            c.put(c.mask(box(x, 573, x + 62, 601)), scale(LINE_GREEN, .66))
            c.put(c.mask(box(x + 2, 575, x + 60, 599)), mix(LINE_GREEN, LINE_CREAM, .1))
        for x in panels:
            c.put(c.mask(box(x - 2, 507, x + 64, 562)), scale(LINE_GREEN, .5))
            c.put(c.mask(box(x + 1, 510, x + 61, 559)), LINE_CREAM)
            glass = c.mask(box(x + 5, 514, x + 57, 555))
            c.put(glass, (92, 74, 58))
            c.light(glass * c.mask(lambda p: p.ellipse(x + 31, 522, 34, 26), blur=9), GLOW, .5)
            # The backs of the seats, and the blind.
            c.put(c.mask(lambda p: [p.rect(x + a, 543, x + a + 15, 555) for a in (9, 38)]), scale(SEAT, .6))
            if (x // 86) % 3 == number % 3:
                c.put(c.mask(box(x + 5, 514, x + 57, 531)), (176, 150, 104))
                c.put(c.mask(box(x + 5, 530, x + 57, 532)), scale(BRASS, .7))
            c.put(c.mask(lambda p: [p.poly([(x + 14, 514), (x + 25, 514), (x + 9, 555), (x + 5, 555), (x + 5, 538)]),
                                    p.poly([(x + 31, 514), (x + 35, 514), (x + 19, 555), (x + 15, 555)])]), (214, 230, 224), .3)
            c.put(c.mask(box(x + 29.5, 512, x + 32.5, 557)), LINE_CREAM)
        # A door at each end.
        for x, handle in ((12, 37), (x1 - 56, x1 - 45)):
            c.put(c.mask(box(x - 3, 505, x + 47, FLOOR)), RAIL_INK)
            c.put(c.mask(box(x, 508, x + 44, FLOOR - 2)), scale(LINE_GREEN, .82))
            c.put(c.mask(box(x + 7, 514, x + 37, 552)), LINE_CREAM)
            pane = c.mask(box(x + 10, 517, x + 34, 549))
            c.put(pane, (92, 74, 58))
            c.light(pane, GLOW, .26)
            c.put(c.mask(lambda p: p.poly([(x + 16, 517), (x + 23, 517), (x + 13, 549), (x + 10, 549), (x + 10, 538)])), (214, 230, 224), .3)
            c.put(c.mask(box(x + 7, 570, x + 37, 600)), scale(LINE_GREEN, .62))
            c.put(c.mask(box(x + 9, 572, x + 35, 598)), LINE_GREEN)
            c.put(c.mask(lambda p: p.ellipse(handle, 562, 3)), BRASS)
        for x in (3, x1 - 6):
            c.put(c.mask(box(x, 516, x + 3, 598)), BRASS)
        rail_bolts(c, [(x, y) for x in (8.5, x1 - 8.5) for y in (502, 586)], 1.1)

    return draw


def flat(c, k):
    """The flat car with a stack to climb from its deck to the roofs."""
    flat_car(0, 480, [(16, 112, 544), (300, 364, 544), (364, 460, 544)], "line flat", wheeled=False)(c, k)
    freight_gangway(c, 480, 480 + GANGWAY)


ENGINE = 760
#: The engine's walk lines: the tender, its hatch, the cab roof, the boiler.
TENDER, HATCH, CAB, BOILER = 528, 492, 448, 528
#: The low bridge's deck and the foot of its beams: under it a rider stands
#: on no roof, and crouches on a car's.
BRIDGE_TOP, BRIDGE_FOOT = 376, 440
TIMBER = (120, 86, 56)
STONE = (150, 140, 126)


#: The running gear, in the car's own coordinates: the middles of the drivers,
#: how far their crank pins are from the axle, and the line of the crosshead.
DRIVERS, DRIVER, CRANK, SLIDE = (300, 392, 484), 35, 12, 660
#: The parts that the game turns (`platform_looks.ron`, `running_gear`).
MAIN_ROD = 72


def engine(west):
    """A small ten-wheeler with its tender: the Number 4 leads to the east and
    the Number 5 to the west. Its wheels, its rods and its smoke are not in
    the picture: the game moves them."""

    def draw(c, k):
        k.ground = RAIL
        _engine(c)
        if west:
            c.rgb, c.alpha = c.rgb[:, ::-1].copy(), c.alpha[:, ::-1].copy()
        rail_stencil(c, ENGINE - 12 - 144 if west else 86, TENDER + 44, "N5" if west else "N4", 30, LINE_CREAM)

    return draw


def _engine(c):
    black, green = (47, 46, 50), LINE_GREEN
    # The tender.
    c.put(c.mask(box(0, TENDER, 230, UNDER - 14)), scale(green, .55))
    c.put(c.mask(box(4, TENDER + 6, 226, UNDER - 18)), green)
    c.put(c.mask(lambda p: [p.rect(18, y, 212, y + 2) for y in (TENDER + 18, UNDER - 34)]), BRASS)
    c.put(c.mask(lambda p: [p.rect(x, TENDER + 18, x + 2, UNDER - 32) for x in (18, 210)]), BRASS)
    rail_bolts(c, [(x, y) for x in range(12, 226, 24) for y in (TENDER + 11, UNDER - 24)], 1.3)
    rng = c.rand("line coal")
    coal = [[(x - 13, TENDER), (x - 8, TENDER - 8), (x + 2, TENDER - 11 - rng.uniform(0, 5)), (x + 11, TENDER - 7), (x + 14, TENDER)]
            for x in range(22, 214, 21)]
    c.put(c.mask(lambda p: [p.poly(points) for points in coal]), (36, 33, 37))
    c.put(c.mask(lambda p: [p.line(points[1:4], 1.6) for points in coal]), (84, 77, 76))
    deck_edge(c, 0, 230, TENDER, RAIL_EDGE)
    # The water hatch, a step from the coal up to the cab roof.
    c.put(c.mask(box(172, HATCH, 228, TENDER)), RAIL_INK)
    c.put(c.mask(box(175, HATCH + 3, 225, TENDER)), scale(green, .8))
    c.put(c.mask(box(180, HATCH + 12, 220, HATCH + 14)), BRASS)
    deck_edge(c, 172, 228, HATCH, RAIL_EDGE)
    rail_sill(c, 0, 230, UNDER - 16, UNDER)
    for x in (62, 168):
        rail_truck(c, x, wheeled=False)
    # The cab: a floor at the cars' height, an open side and a curved roof.
    c.put(c.mask(box(246, CAB + 12, 384, UNDER - 14)), scale(green, .5))
    c.put(c.mask(box(250, CAB + 16, 380, 560)), (62, 54, 52))
    c.put(c.mask(box(250, 560, 380, UNDER - 18)), green)
    c.put(c.mask(box(258, 568, 372, 570)), BRASS)
    c.put(c.mask(box(258, 640, 372, 642)), BRASS)
    c.put(c.mask(box(338, 506, 380, 558)), (44, 34, 34))
    c.put(c.mask(lambda p: p.ellipse(360, 536, 13, 11)), (184, 82, 38))
    c.put(c.mask(lambda p: p.ellipse(360, 538, 7, 6)), (255, 170, 74))
    c.light(c.mask(lambda p: p.ellipse(352, 528, 42, 28), blur=13), SLAG_GLOW, .36)
    for x in (290, 310, 330):
        c.put(c.mask(lambda p: p.ellipse(x, 488, 6)), BRASS)
        c.put(c.mask(lambda p: p.ellipse(x, 488, 3.4)), RAIL_CREAM)
    for x in (246, 376):
        girder(c, x, CAB + 12, 562, 7)
    c.put(c.mask(lambda p: p.poly([(230, CAB + 14), (230, CAB + 8), (244, CAB), (386, CAB), (400, CAB + 8), (400, CAB + 14)])), RAIL_INK)
    deck_edge(c, 240, 390, CAB, RAIL_EDGE)
    # The boiler with its bands, domes, bell and stack.
    barrel = c.mask(box(384, BOILER, 690, 636))
    c.put(barrel, black)
    c.tone(barrel * np.clip((c.y - 580) / 50, -1, 1), -.26)
    c.light(barrel * np.clip(1 - np.abs(c.y - 546) / 9, 0, 1), (205, 208, 214), .28)
    for x in (398, 474, 550, 626):
        c.put(c.mask(box(x - 1.5, BOILER, x + 7.5, 636)), scale(BRASS, .55))
        c.put(c.mask(box(x, BOILER, x + 6, 636)), BRASS)
    c.put(c.mask(lambda p: p.line([(392, 590), (682, 590)], 2.6)), STEEL_LIGHT)
    deck_edge(c, 384, 690, BOILER, (132, 131, 138))
    for x, w, h in ((436, 46, 34), (520, 34, 26)):
        c.put(c.mask(lambda p: (p.rect(x, BOILER - h + 8, x + w, BOILER), p.ellipse(x + w / 2, BOILER - h + 9, w / 2, 9))), BRASS)
        c.light(c.mask(box(x + 6, BOILER - h + 8, x + 11, BOILER - 2)), (255, 244, 206), .5)
    c.put(c.mask(lambda p: p.line([(590, BOILER), (590, BOILER - 24), (612, BOILER - 24), (612, BOILER)], 3)), RAIL_INK)
    c.put(c.mask(lambda p: p.poly([(596, BOILER - 4), (598, BOILER - 18), (604, BOILER - 18), (606, BOILER - 4)])), BRASS)
    c.put(c.mask(box(690, BOILER - 6, 716, 642)), (32, 31, 36))
    rail_bolts(c, [(711, y) for y in range(BOILER + 2, 640, 18)], 1.4)
    c.put(c.mask(lambda p: p.poly([(652, BOILER), (656, 480), (642, 454), (694, 454), (680, 480), (684, BOILER)])), (38, 37, 42))
    c.put(c.mask(box(640, 450, 696, 458)), BRASS)
    c.light(c.mask(box(659, 482, 663, BOILER - 4)), (190, 190, 200), .34)
    c.put(c.mask(box(700, 498, 734, 526)), RAIL_INK)
    c.put(c.mask(box(703, 501, 731, 523)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(733, 512, 7, 10)), (255, 238, 176))
    # The frame, the leading truck and the cylinder.
    rail_sill(c, 240, 716, 636, 658)
    rail_truck(c, 624, wheeled=False)
    c.put(c.mask(box(572, 640, 676, 680)), RAIL_INK)
    c.put(c.mask(box(576, 644, 672, 676)), green)
    c.light(c.mask(box(578, 647, 670, 651)), (214, 226, 214), .3)
    c.put(c.mask(lambda p: [p.rect(x, 644, x + 4, 676) for x in (580, 664)]), BRASS)
    # The bars that the crosshead slides between.
    c.put(c.mask(lambda p: [p.rect(526, y, 574, y + 3) for y in (SLIDE - 9, SLIDE + 6)]), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(528, SLIDE - 8), (573, SLIDE - 8)], 1.4)), STEEL_LIGHT)
    # The pilot.
    c.put(c.mask(box(690, 642, 742, 668)), (154, 52, 42))
    deck_edge(c, 690, 742, 642, (222, 128, 108))
    c.put(c.mask(lambda p: [p.poly([(x, 668), (x + 7, 668), (x + 7 + (x - 684) * .32, RAIL - 2), (x + (x - 684) * .32, RAIL - 2)])
                            for x in range(694, 742, 9)]), (206, 202, 192))


def driver(c, _k):
    """A driving wheel, with its crank pin on the right and the weight that
    balances it on the left."""
    red, dark = (154, 52, 42), (112, 42, 36)
    c.put(c.mask(lambda p: p.ellipse(0, 0, DRIVER)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(0, 0, DRIVER - 1.4)), (128, 124, 122))
    c.put(c.mask(lambda p: p.ellipse(0, 0, DRIVER - 4.5)), (46, 40, 42))
    turns = np.linspace(0, math.tau, 9, endpoint=False)
    c.put(c.mask(lambda p: [p.line([(0, 0), (math.cos(a) * (DRIVER - 5), math.sin(a) * (DRIVER - 5))], 4.2) for a in turns]), red)
    c.put(c.mask(lambda p: p.ring(0, 0, DRIVER - 6, 3)), red)
    rim = [(math.cos(a) * (DRIVER - 6), math.sin(a) * (DRIVER - 6)) for a in np.linspace(math.pi - .8, math.pi + .8, 12)]
    c.put(c.mask(lambda p: p.poly(rim)), dark)
    c.put(c.mask(lambda p: p.ellipse(CRANK / 2, 0, CRANK / 2 + 9, 9)), dark)
    c.put(c.mask(lambda p: p.ellipse(0, 0, 7)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(0, 0, 4)), STEEL_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(CRANK, 0, 4.4)), RAIL_INK)


def truck_wheel(c, _k):
    """A small wheel of a truck: its holes show that it turns."""
    c.put(c.mask(lambda p: p.ellipse(0, 0, 18)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(0, 0, 16.6)), (120, 116, 113))
    c.put(c.mask(lambda p: p.ellipse(0, 0, 13.6)), RAIL_IRON)
    c.put(c.mask(lambda p: [p.ellipse(math.cos(a) * 9, math.sin(a) * 9, 2.9) for a in np.linspace(0, math.tau, 5, endpoint=False)]), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(0, 0, 5)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(0, 0, 3)), RAIL_EDGE)


def rod(length, pins):
    """A steel rod `length` long, with an eye for the pin at each of `pins`."""

    def draw(c, _k):
        end = length / 2
        c.put(c.mask(lambda p: p.line([(-end, 0), (end, 0)], 9)), RAIL_INK)
        c.put(c.mask(lambda p: p.line([(-end, 0), (end, 0)], 6)), scale(STEEL_LIGHT, .82))
        c.put(c.mask(lambda p: p.line([(-end, -1.6), (end, -1.6)], 1.6)), (226, 228, 232))
        for x in pins:
            c.put(c.mask(lambda p: p.ellipse(x, 0, 7.4)), RAIL_INK)
            c.put(c.mask(lambda p: p.ellipse(x, 0, 5.8)), STEEL_LIGHT)
            c.put(c.mask(lambda p: p.ellipse(x, 0, 2.8)), BRASS)

    return draw


def low_bridge(c, k):
    """A wagon bridge over the line, cut across: too low for a rider who
    stands on a roof."""
    k.ground = RAIL
    x0, x1 = 24, 136
    for x in (x0 + 2, x1 - 14):
        planks(c, None, x, BRIDGE_FOOT, x + 12, RAIL, TIMBER, step=12, vertical=True, tag=("low bridge", x))
        c.put(c.mask(box(x, BRIDGE_FOOT, x + 2, RAIL)), scale(TIMBER, .5))
        c.put(c.mask(box(x - 5, RAIL - 10, x + 17, RAIL)), scale(STONE, .8))
    c.put(c.mask(lambda p: [p.line([(x0 + 10, 560), (x1 - 10, 660)], 5), p.line([(x1 - 10, 560), (x0 + 10, 660)], 5)]), scale(TIMBER, .6))
    c.put(c.mask(lambda p: [p.line([(x0 + 12, BRIDGE_FOOT + 34), (x0 + 38, BRIDGE_FOOT)], 6),
                            p.line([(x1 - 12, BRIDGE_FOOT + 34), (x1 - 38, BRIDGE_FOOT)], 6)]), scale(TIMBER, .72))
    # The deck's planks end-on over the ends of its beams.
    c.put(c.mask(box(x0 - 8, BRIDGE_TOP, x1 + 8, BRIDGE_FOOT)), scale(TIMBER, .34))
    for x in range(x0 - 4, x1, 24):
        c.put(c.mask(box(x, BRIDGE_TOP + 14, x + 18, BRIDGE_FOOT - 3)), scale(TIMBER, .8))
        c.put(c.mask(lambda p: [p.ring(x + 9, BRIDGE_TOP + 34, r, 1.2) for r in (3, 6.4)]), scale(TIMBER, .52))
    planks(c, None, x0 - 10, BRIDGE_TOP, x1 + 10, BRIDGE_TOP + 12, PLANK, step=22, vertical=True, tag=("low bridge", "deck"))
    deck_edge(c, x0 - 10, x1 + 10, BRIDGE_TOP, PLANK_LIGHT)
    for x in (x0 - 4, x1 - 4):
        c.put(c.mask(box(x, BRIDGE_TOP - 32, x + 8, BRIDGE_TOP)), scale(TIMBER, .74))
    # Its warning, on the beam's foot.
    c.put(c.mask(box(x0 + 4, BRIDGE_FOOT - 22, x1 - 4, BRIDGE_FOOT - 2)), RAIL_INK)
    c.put(c.mask(box(x0 + 6, BRIDGE_FOOT - 20, x1 - 6, BRIDGE_FOOT - 4)), LINE_CREAM)
    rail_stencil(c, x0 + 9, BRIDGE_FOOT - 17, "LOW BRIDGE", 10, RAIL_INK)
    rail_bolts(c, [(x, y) for x in (x0 + 8, x1 - 8) for y in (BRIDGE_FOOT + 14, 556, 664)], 2)


def telltale(c, k):
    """The ropes that hang over the line before a low bridge: they slap a
    rider on a roof, who then gets down."""
    k.ground = RAIL
    planks(c, None, 8, 356, 18, RAIL, TIMBER, step=10, vertical=True, tag="telltale")
    c.put(c.mask(box(8, 356, 10, RAIL)), scale(TIMBER, .5))
    c.put(c.mask(box(4, RAIL - 10, 22, RAIL)), scale(STONE, .8))
    c.put(c.mask(lambda p: p.line([(12, 374), (138, 374)], 6)), scale(TIMBER, .62))
    c.put(c.mask(lambda p: p.line([(14, 418), (56, 376)], 4)), scale(TIMBER, .62))
    c.put(c.mask(lambda p: p.line([(13, 358), (134, 372)], 1.6)), RAIL_IRON)
    rng = c.rand("telltale ropes")
    for x in range(34, 138, 9):
        sway, end = rng.uniform(-3, 3), 452 + rng.uniform(-5, 5)
        c.put(c.mask(lambda p: p.line([(x, 376), (x + sway * .4, 414), (x + sway, end)], 2.6)), scale(LINE_CREAM, .55))
        c.put(c.mask(lambda p: p.line([(x, 376), (x + sway * .4, 414), (x + sway, end)], 1.4)), LINE_CREAM)
        c.put(c.mask(lambda p: p.ellipse(x + sway, end, 2.6, 3.4)), (184, 72, 48))


def mail_crane(c, k):
    """The post that holds a bag out for a train that does not stop."""
    k.ground = RAIL
    planks(c, None, 60, 350, 70, RAIL, TIMBER, step=10, vertical=True, tag="mail crane")
    c.put(c.mask(box(60, 350, 62, RAIL)), scale(TIMBER, .5))
    c.put(c.mask(box(54, RAIL - 10, 76, RAIL)), scale(STONE, .8))
    for y in (370, 434):
        c.put(c.mask(lambda p: p.line([(64, y), (18, y)], 5)), RAIL_INK)
        c.put(c.mask(lambda p: p.line([(64, y), (18, y)], 2.6)), (176, 60, 46))
        c.put(c.mask(lambda p: p.line([(62, y + 22), (40, y + 2)], 3)), RAIL_IRON)
    c.put(c.mask(lambda p: p.ellipse(65, 346, 7, 7)), BRASS)
    c.put(c.mask(box(46, 470, 84, 492)), LINE_CREAM)
    rail_stencil(c, 50, 476, "MAIL", 8, RAIL_INK)


def station_platform(width):
    """A timber platform on iron legs, beside and just below the car floors."""

    def draw(c, k):
        top, foot = 620, 720
        c.put(c.mask(box(0, top + 14, width, foot)), (52, 46, 46), .82)
        for x in range(12, width - 12, 112):
            c.put(c.mask(lambda p: p.line([(x + 8, foot - 6), (x + 104, top + 26)], 3)), RAIL_IRON)
            c.put(c.mask(lambda p: p.line([(x + 104, foot - 6), (x + 8, top + 26)], 3)), RAIL_IRON)
            girder(c, x, top + 16, foot, 9)
        c.put(c.mask(box(0, foot - 8, width, foot)), RAIL_INK)
        c.put(c.mask(box(0, foot - 7, width, foot - 4)), RAIL_IRON)
        planks(c, None, 0, top, width, top + 18, PLANK, step=12, vertical=True, tag=("platform", width))
        c.put(c.mask(box(0, top + 16, width, top + 21)), RAIL_INK)
        c.put(c.mask(box(0, top + 17, width, top + 19)), BRASS, .8)
        deck_edge(c, 0, width, top, PLANK_LIGHT)
        rail_bolts(c, [(x, top + 9) for x in range(18, width, 28)], 1.1)

    return draw


def station_stair(c, _k):
    """The stair from the platform (y 620) to the road (y 1408), 0.4 down for
    each unit along."""
    end, foot = 200 + 788 / .4, 788
    c.put(c.mask(lambda p: p.poly([(0, 0), (200, 0), (end, foot), (end - 8, foot), (196, 14), (0, 14)])), RAIL_INK)
    for x in np.arange(212, end - 14, 20):
        y = (x - 200) * .4
        c.put(c.mask(box(x, y, x + 21, y + 4)), PLANK)
        c.put(c.mask(box(x, y, x + 21, y + 1.4)), PLANK_LIGHT)
    c.put(c.mask(lambda p: p.line([(200, 12), (end - 24, foot - 2)], 7)), RAIL_IRON)
    c.put(c.mask(lambda p: p.line([(200, 9), (end - 24, foot - 5)], 1.6)), RAIL_EDGE)
    planks(c, None, 0, 0, 212, 14, PLANK, step=12, vertical=True, tag="stair landing")
    deck_edge(c, 0, 206, 0, PLANK_LIGHT)
    for x in range(180, int(end) - 100, 230):
        y = max(0.0, (x - 200) * .4) + 14
        girder(c, x, y, foot, 9)
        c.put(c.mask(lambda p: p.line([(x + 8, min(y + 84, foot)), (x + 92, (x + 92 - 200) * .4 + 14)], 5)), RAIL_IRON)


COAL = (38, 38, 44)
COAL_EDGE = (104, 106, 118)
SIGNAL_RED, SIGNAL_AMBER, SIGNAL_GREEN = (190, 58, 42), (214, 146, 48), (62, 138, 84)
#: How far the arm falls below level, in degrees, and its lamp.
ASPECTS = {"stop": (0, SIGNAL_RED), "caution": (38, SIGNAL_AMBER), "clear": (72, SIGNAL_GREEN)}


def line_signal(aspect):
    """The semaphore of one line at a station: its arm is level when the line
    is closed, half down when trains go slowly, and down when it is open."""
    fall, colour = ASPECTS[aspect]

    def draw(c, k):
        k.ground = RAIL
        x, pivot = 22, 512
        girder(c, x - 5, 500, RAIL, 10)
        c.put(c.mask(box(x - 12, RAIL - 10, x + 12, RAIL)), RAIL_INK)
        c.put(c.mask(box(x - 11, RAIL - 9, x + 11, RAIL - 6)), RAIL_EDGE)
        c.put(c.mask(lambda p: p.poly([(x - 8, 500), (x, 486), (x + 8, 500)])), RAIL_INK)
        c.put(c.mask(lambda p: p.poly([(x - 5, 498), (x, 489), (x + 5, 498)])), BRASS)
        # The rod from the lever box to the arm, and the ladder's rungs.
        c.put(c.mask(lambda p: p.line([(x - 9, pivot + 6), (x - 9, RAIL - 34)], 2)), RAIL_INK)
        c.put(c.mask(box(x - 14, RAIL - 40, x - 3, RAIL - 22)), RAIL_IRON)
        a = np.deg2rad(fall)
        ux, uy = np.cos(a), np.sin(a)

        def at(along, across):
            return x + along * ux - across * uy, pivot + along * uy + across * ux

        c.put(c.mask(lambda p: p.poly([at(-14, -8), at(64, -9), at(64, 9), at(-14, 8)])), RAIL_INK)
        c.put(c.mask(lambda p: p.poly([at(-11, -5), at(61, -6), at(61, 6), at(-11, 5)])), colour)
        c.put(c.mask(lambda p: p.poly([at(44, -6), at(51, -6), at(51, 6), at(44, 6)])), RAIL_CREAM)
        c.put(c.mask(lambda p: p.line([at(-10, -4), at(60, -5)], 1.4)), scale(colour, 1.35))
        lamp_glow(c, x, pivot, 30, .34)
        c.put(c.mask(lambda p: p.ellipse(x, pivot, 8)), RAIL_INK)
        c.put(c.mask(lambda p: p.ellipse(x, pivot, 5.5)), scale(colour, 1.45))
        c.put(c.mask(lambda p: p.ellipse(x - 1.6, pivot - 1.8, 1.8)), (255, 240, 200))

    return draw


def line_notice(c, k):
    """The board that a station puts out while its line is closed."""
    k.ground = 620
    for x in (16, 192):
        planks(c, None, x, 524, x + 8, 620, TIMBER, step=8, vertical=True, tag=("notice post", x))
    c.put(c.mask(box(4, 516, 212, 592)), RAIL_INK)
    planks(c, None, 7, 519, 209, 589, PLANK_LIGHT, step=14, tag="notice board")
    c.put(c.mask(box(12, 523, 204, 586)), LINE_CREAM)
    c.put(c.mask(box(12, 523, 204, 543)), SIGNAL_RED)
    rail_stencil(c, 42, 527, "LINE CLOSED", 12, RAIL_CREAM)
    rail_stencil(c, 22, 549, "COAL ON THE TRACK", 9, RAIL_INK)
    rail_stencil(c, 22, 561, "AT CINDER REACH", 9, RAIL_INK)
    rail_stencil(c, 22, 574, "THE ROAD IS OPEN", 9, RAIL_INK)
    rail_bolts(c, [(16, 520), (200, 520), (16, 588), (200, 588)], 1.4, BRASS)


def _coal(c, x0, x1, foot, top, tag):
    """A heap of coal from `x0` to `x1`: a dark mass with lumps on its slope."""
    rng = c.rand("line coal", tag)
    mid, half = (x0 + x1) / 2, (x1 - x0) / 2

    def crest(x):
        return foot - (foot - top) * max(0.0, 1 - abs((x - mid) / half) ** 1.7)

    xs = np.arange(x0, x1 + 1, 6)
    c.put(c.mask(lambda p: p.poly([(x0, foot)] + [(x, crest(x) + rng.uniform(-2, 2)) for x in xs] + [(x1, foot)])), COAL)
    lumps = []
    for _ in range(int((x1 - x0) * (foot - top) / 42)):
        x = rng.uniform(x0 + 4, x1 - 4)
        y = rng.uniform(min(crest(x) + 2, foot - 4), foot - 2)
        lumps.append((x, y, rng.uniform(3, 7)))
    for x, y, r in sorted(lumps, key=lambda lump: lump[1]):
        lump = [(x - r, y + r * .3), (x - r * .5, y - r * .7), (x + r * .5, y - r * .8), (x + r, y), (x + r * .3, y + r * .7)]
        c.put(c.mask(lambda p: p.poly(lump)), scale(COAL, .55 + .7 * rng.uniform(0, 1)))
        c.put(c.mask(lambda p: p.line([lump[0], lump[1], lump[2]], 1.2)), COAL_EDGE, .55 + .35 * rng.uniform(0, 1))


def coal_heap(tag):
    """A heap on the rails that a blade breaks up."""

    def draw(c, k):
        k.ground = RAIL
        _coal(c, 0, 96, RAIL, 660, tag)

    return draw


def tipped_wagon(c, k):
    """A coal wagon off the rails: its nose is down in its own load, and its
    tail wheel is still on the track."""
    k.ground = RAIL
    _coal(c, 8, 150, RAIL, 668, "spill")
    a = np.deg2rad(-7)
    ux, uy = np.cos(a), np.sin(a)

    def at(x, y):
        """A point of the wagon as it stands, from its low corner."""
        return 118 + x * ux - y * uy, 713 + x * uy + y * ux

    def shape(points):
        return c.mask(lambda p: p.poly([at(*point) for point in points]))

    body = [(0, -8), (12, -92), (196, -92), (208, -8)]
    c.put(shape([(-4, -4), (8, -96), (200, -96), (212, -4)]), RAIL_INK)
    c.put(shape(body), BOXCAR_BROWN)
    for x in range(18, 200, 30):
        c.put(shape([(x, -92), (x + 6, -92), (x + 6, -8), (x, -8)]), scale(BOXCAR_BROWN, .66))
        c.put(shape([(x + 6, -92), (x + 8, -92), (x + 8, -8), (x + 6, -8)]), scale(BOXCAR_BROWN, 1.3))
    c.put(shape([(8, -96), (200, -96), (200, -89), (8, -89)]), RAIL_EDGE)
    c.put(shape([(0, -14), (208, -14), (208, -4), (0, -4)]), RAIL_IRON)
    c.put(shape([(70, -62), (138, -62), (138, -36), (70, -36)]), scale(BOXCAR_BROWN, .5))
    # The tail wheel, and the one that came off and lies against the coal.
    for cx, cy in (at(164, 10), (36, 698)):
        c.put(c.mask(lambda p: p.ellipse(cx, cy, 17)), RAIL_INK)
        c.put(c.mask(lambda p: p.ellipse(cx, cy, 14)), RAIL_EDGE)
        c.put(c.mask(lambda p: p.ellipse(cx, cy, 11)), RAIL_IRON)
        c.put(c.mask(lambda p: p.ellipse(cx, cy, 4)), RAIL_EDGE)
    # The coupling that was cut: a bright end.
    hx, hy = at(-14, -10)
    c.put(c.mask(lambda p: p.line([at(0, -10), (hx, hy)], 7)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(hx, hy, 3)), STEEL_LIGHT)
    _coal(c, 52, 236, RAIL, 684, "spill front")


RUST, RUST_DARK, RUST_LIGHT = (164, 82, 44), (98, 48, 34), (214, 132, 76)


def _damper(c, top):
    """The damper of a truck: a pot of oil with a brass pin that slides in it.
    `top` is how high the pin's head stands."""
    c.put(c.mask(box(12, 694, 40, 720)), RAIL_INK)
    c.put(c.mask(box(14, 696, 38, 718)), RAIL_IRON)
    c.put(c.mask(box(16, 697, 20, 717)), RAIL_EDGE)
    c.put(c.mask(box(10, 690, 42, 697)), RAIL_INK)
    c.put(c.mask(box(12, 692, 40, 695)), RAIL_EDGE)
    c.put(c.mask(box(20, top, 32, 692)), RAIL_INK)
    c.put(c.mask(box(22, top + 2, 30, 692)), BRASS)
    c.put(c.mask(box(23, top + 2, 25, 692)), scale(BRASS, 1.35))
    c.put(c.mask(box(14, top - 5, 38, top + 4)), RAIL_INK)
    c.put(c.mask(box(16, top - 3, 36, top + 2)), scale(BRASS, 1.1))


def damper_pin(c, k):
    """The pin home in its pot."""
    k.ground = RAIL
    _damper(c, 684)


def rust_collar(c, k):
    """The pin stuck up in the air, in a collar of rust as thick as a loaf."""
    k.ground = RAIL
    _damper(c, 646)
    rng = c.rand("rust collar")
    turns = np.linspace(0, 2 * np.pi, 15, endpoint=False)
    lump = [(26 + np.cos(a) * (21 + rng.uniform(-3, 4)), 672 + np.sin(a) * (17 + rng.uniform(-3, 3))) for a in turns]
    c.put(c.mask(lambda p: p.poly([(26 + (x - 26) * 1.12, 672 + (y - 672) * 1.12) for x, y in lump])), RAIL_INK)
    c.put(c.mask(lambda p: p.poly(lump)), RUST)
    c.put(c.mask(lambda p: p.poly([(x, y) if y > 672 else (x, 676) for x, y in lump])), RUST_DARK, .8)
    for _ in range(16):
        a, r = rng.uniform(0, 2 * np.pi), rng.uniform(2, 15)
        x, y, size = 26 + np.cos(a) * r * 1.2, 672 + np.sin(a) * r * .9, rng.uniform(1.2, 3.4)
        c.put(c.mask(lambda p: p.ellipse(x, y, size, size * .8)), RUST_LIGHT if y < 671 else scale(RUST_DARK, .7), .9)
    # Flakes on the sleeper under it.
    c.put(c.mask(lambda p: [p.ellipse(x, 717, 2.4, 1.4) for x in (4, 9, 46, 50)]), RUST)


PIECES = {
    "frontier_line_coach_1": Piece((-14, 472, COACH + GANGWAY + 6, 720), coach("coach1", 1)),
    "frontier_line_coach_2": Piece((-14, 472, COACH + GANGWAY + 6, 720), coach("coach2", 2)),
    "frontier_line_coach_1_outside": Piece((-14, 472, COACH + GANGWAY + 6, 720), coach_outside("coach1", 1)),
    "frontier_line_coach_2_outside": Piece((-14, 472, COACH + GANGWAY + 6, 720), coach_outside("coach2", 2)),
    "frontier_line_flat": Piece((-14, 536, 480 + GANGWAY + 6, 720), flat),
    "frontier_line_box": Piece((-14, 472, 494, 720), box_car(0, 480, ROOF, BOXCAR_BROWN, "line box", wheeled=False)),
    "frontier_line_engine": Piece((-12, 440, ENGINE, 720), engine(west=False), px=2.0),
    "frontier_line_engine_west": Piece((-12, 440, ENGINE, 720), engine(west=True), px=2.0),
    "frontier_line_driver": Piece((-36, -36, 36, 36), driver, px=2.0),
    "frontier_line_truck_wheel": Piece((-20, -20, 20, 20), truck_wheel, px=2.0),
    "frontier_line_side_rod": Piece((-104, -8, 104, 8), rod(DRIVERS[2] - DRIVERS[0], [x - DRIVERS[1] for x in DRIVERS]), px=2.0),
    "frontier_line_main_rod": Piece((-46, -8, 46, 8), rod(MAIN_ROD, (-MAIN_ROD / 2, MAIN_ROD / 2)), px=2.0),
    "frontier_line_low_bridge": Piece((0, 340, 160, 720), low_bridge),
    "frontier_line_telltale": Piece((0, 348, 148, 720), telltale),
    "frontier_line_mail_crane": Piece((0, 336, 92, 720), mail_crane),
    "frontier_line_platform": Piece((0, 612, 1380, 720), station_platform(1380)),
    "frontier_line_halt": Piece((0, 612, 720, 720), station_platform(720)),
    **{f"frontier_line_signal_{aspect}": Piece((0, 480, 92, 720), line_signal(aspect)) for aspect in ASPECTS},
    "frontier_line_notice": Piece((0, 512, 216, 620), line_notice),
    "frontier_line_tipped_wagon": Piece((0, 584, 340, 720), tipped_wagon),
    **{f"frontier_line_coal_heap_{n}": Piece((0, 652, 96, 720), coal_heap(n)) for n in (1, 2, 3)},
    "frontier_line_damper_pin": Piece((0, 636, 54, 720), damper_pin),
    "frontier_line_rust_collar": Piece((0, 636, 54, 720), rust_collar),
    "frontier_line_stair": Piece((0, -8, 2178, 788), station_stair, px=1.0),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import draw as _draw_piece, frame_size as _piece_size

SCENE_ASSETS = {name: {"size": _piece_size(piece)} for name, piece in PIECES.items()}


def source_frame(target, row, index, density=1):
    from dataclasses import replace
    if row != "idle" or index != 0 or density not in (1, 2, 3):
        raise ValueError("Expected a district idle frame at density 1, 2 or 3")
    piece = PIECES[target]
    return _draw_piece(target, replace(piece, px=density), PAL), _piece_size(piece)
