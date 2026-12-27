"""Draw the freight that Anthony Thracite pulls, and the second track that it
waits on while the passenger trains go by.

The coordinates are those of `frontier_line_train`: the rail is at y 720 and a
car floor at y 608. The walk lines here are the platforms of
`rail_line.FREIGHT_CARS`. The second track is `RISE` over the first, behind it.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import mix, scale
from .frontier_line_engine import coupler, ink
from .frontier_line_train import GANGWAY, TIMBER as BOARD_PAINT, _coal, join
from .frontier_slice_props import (
    BRASS, PAL, PLANK_LIGHT, RAIL, RAIL_CREAM, RAIL_EDGE, RAIL_INK, RAIL_IRON, STEEL_LIGHT, UNDER,
    box, deck_edge, flat_car, freight_gangway, planks, rail_bolts, rail_sill, rail_stencil, wheels,
)

CAR = 480
#: The walk along the top of the hopper and of the tank, and the tank's dome.
WALK, DOME = 512, 480
#: How far the second track is over the first.
RISE = 88
SWITCH = 480
COAL_GOLD, COAL_PLUM = (200, 146, 52), (96, 42, 78)
STONE = (155, 115, 91)
BARK, WOOD, RING = (112, 72, 46), (206, 158, 98), (158, 110, 62)


def logs(c, k):
    """A flat car of logs between stakes. The logs are the step to the hopper."""
    flat_car(0, CAR, [], "line logs", wheeled=False)(c, k)
    rng = c.rand("logs")
    for row, (y, xs) in enumerate(((592, range(44, 440, 32)), (564, range(60, 424, 32)))):
        for x in xs:
            r = 16 + rng.uniform(-1, 1)
            c.put(c.mask(lambda p: p.ellipse(x, y, r + 1.4)), RAIL_INK)
            c.put(c.mask(lambda p: p.ellipse(x, y, r)), scale(BARK, 1 + .2 * rng.uniform(-1, 1)))
            c.put(c.mask(lambda p: p.ellipse(x, y, r - 3)), WOOD)
            c.put(c.mask(lambda p: (p.ring(x, y, r - 6, 1.2), p.ring(x, y, r - 10, 1.1))), RING)
            a = rng.uniform(0, math.pi)
            c.put(c.mask(lambda p: p.line([(x, y), (x + math.cos(a) * 9, y + math.sin(a) * 9)], 1.2)), RING)
    # The boards on top are the walk, and chains hold them down.
    planks(c, None, 44, 544, 440, 552, PLANK_LIGHT, step=33, vertical=True, tag="log walk")
    deck_edge(c, 44, 440, 544, PLANK_LIGHT)
    for x in (24, 446):
        c.put(c.mask(box(x, 552, x + 10, 640)), RAIL_INK)
        c.put(c.mask(box(x + 2, 554, x + 8, 638)), COAL_GOLD)
    for x in (140, 330):
        c.put(c.mask(lambda p: p.line([(x, 546), (x, 610)], 4)), RAIL_INK)
        c.put(c.mask(lambda p: [p.ring(x, y, 2.6, 1.3) for y in range(552, 610, 7)]), STEEL_LIGHT)
    freight_gangway(c, CAR, CAR + GANGWAY)
    with ink(c) as p:
        join(p, CAR)


def hopper(c, k):
    """A black hopper heaped with coal, with a grating to walk along its rim."""
    k.ground = RAIL
    _coal(c, 10, 250, WALK + 12, 494, "hopper west")
    _coal(c, 226, 470, WALK + 12, 496, "hopper east")
    body = [(0, WALK + 8), (CAR, WALK + 8), (CAR, 600), (CAR - 44, UNDER - 16), (44, UNDER - 16), (0, 600)]
    m = c.mask(lambda p: p.poly(body))
    c.put(m, RAIL_INK)
    m = c.mask(lambda p: p.poly([(x + (3 if x < 240 else -3), y + (2 if y < 560 else -3)) for x, y in body]))
    c.put(m, (56, 53, 64))
    c.tone(m * (c.noise("hopper", 9, 3, 3) - .5), .2)
    c.tone(m * np.clip((c.y - 560) / 90, 0, 1), -.3)
    c.put(m * c.mask(box(0, 590, CAR, 598)), COAL_GOLD)
    for x in range(48, CAR - 20, 48):
        c.put(m * c.mask(box(x, WALK + 8, x + 7, UNDER)), scale((56, 53, 64), .55))
        c.put(m * c.mask(box(x, WALK + 8, x + 2, UNDER)), (112, 108, 126))
        rail_bolts(c, [(x + 3.5, 528), (x + 3.5, 582)], 1.4)
    # Two chutes with their doors, under the slope of the floor.
    for x in (150, 330):
        c.put(c.mask(lambda p: p.poly([(x - 44, UNDER - 24), (x + 44, UNDER - 24), (x + 26, 694), (x - 26, 694)])), RAIL_INK)
        c.put(c.mask(lambda p: p.poly([(x - 39, UNDER - 22), (x + 39, UNDER - 22), (x + 23, 691), (x - 23, 691)])), (70, 66, 78))
        c.put(c.mask(lambda p: p.line([(x - 22, 687), (x + 22, 687)], 3)), COAL_GOLD)
    # The crossed picks of Anthony's own cars, on a plum plate.
    c.put(c.mask(box(196, 526, 284, 586)), RAIL_INK)
    c.put(c.mask(box(199, 529, 281, 583)), COAL_PLUM)
    for way in (-1, 1):
        shaft = [(240 - way * 20, 578), (240 + way * 15, 540)]
        c.put(c.mask(lambda p: p.line(shaft, 7)), RAIL_INK)
        c.put(c.mask(lambda p: p.line(shaft, 4)), WOOD)
        head = [(240 - way * 5, 533), (240 + way * 12, 533), (240 + way * 26, 542), (240 + way * 31, 558), (240 + way * 21, 547), (240 + way * 8, 541)]
        c.put(c.mask(lambda p: p.poly(head)), COAL_GOLD)
    rail_stencil(c, 58, 552, "AT-02", 14, RAIL_CREAM)
    rail_sill(c, 0, CAR, UNDER - 16, UNDER)
    c.put(c.mask(box(0, WALK, CAR, WALK + 9)), RAIL_INK)
    c.put(c.mask(lambda p: [p.rect(x, WALK + 3, x + 7, WALK + 7) for x in range(4, CAR - 6, 11)]), RAIL_IRON)
    deck_edge(c, 0, CAR, WALK, STEEL_LIGHT)
    wheels(c, 0, CAR, tag="hopper", wheeled=False)
    with ink(c) as p:
        join(p, CAR)


def tank(c, k):
    """A tank car with a walk along its back and a dome to stand on."""
    k.ground = RAIL
    top, foot = 520, UNDER - 14
    mid, half = (top + foot) / 2, (foot - top) / 2
    shell = c.mask(lambda p: (p.rect(26, top, CAR - 26, foot), p.ellipse(26, mid, 24, half), p.ellipse(CAR - 26, mid, 24, half)))
    c.put(shell, RAIL_INK)
    shell = c.mask(lambda p: (p.rect(26, top + 2, CAR - 26, foot - 2), p.ellipse(26, mid, 22, half - 2), p.ellipse(CAR - 26, mid, 22, half - 2)))
    c.put(shell, (198, 190, 176))
    c.tone(shell * np.clip((c.y - (top + 60)) / 80, -1, 1), -.42)
    c.light(shell * np.clip(1 - np.abs(c.y - (top + 24)) / 13, 0, 1), (255, 250, 236), .5)
    c.put(shell * c.mask(box(0, mid - 13, CAR, mid + 13)), COAL_PLUM)
    c.put(shell * c.mask(lambda p: (p.rect(0, mid - 16, CAR, mid - 13), p.rect(0, mid + 13, CAR, mid + 16))), COAL_GOLD)
    rail_stencil(c, 186, mid - 9, "WATER", 18, RAIL_CREAM)
    for x in (92, 388):
        c.put(c.mask(box(x - 6, top, x + 6, foot)), RAIL_INK)
        c.put(c.mask(box(x - 4, top + 2, x + 4, foot - 2)), BRASS)
        rail_bolts(c, [(x, y) for y in (top + 14, mid, foot - 14)], 1.6)
    c.put(c.mask(box(200, DOME, 280, WALK + 4)), RAIL_INK)
    dome = c.mask(box(203, DOME + 3, 277, WALK + 4))
    c.put(dome, (198, 190, 176))
    c.tone(dome * np.clip(np.abs(c.x - 228) / 50, 0, 1), -.4)
    deck_edge(c, 200, 280, DOME, BRASS)
    c.put(c.mask(box(0, WALK, CAR, WALK + 7)), RAIL_INK)
    c.put(c.mask(lambda p: [p.rect(x, WALK + 2, x + 7, WALK + 5) for x in range(4, CAR - 6, 11)]), RAIL_IRON)
    deck_edge(c, 0, 200, WALK, STEEL_LIGHT)
    deck_edge(c, 280, CAR, WALK, STEEL_LIGHT)
    for x in (12, 120, 360, 464):
        c.put(c.mask(box(x, WALK + 5, x + 4, top + 26)), RAIL_IRON)
    rail_sill(c, 0, CAR, UNDER - 16, UNDER)
    wheels(c, 0, CAR, tag="line tank", wheeled=False)
    with ink(c) as p:
        coupler(p, CAR, 1)


def _bed(c, x0, x1, at):
    """The bed of the second track: rail, sleepers and a stone shelf."""
    xs = np.linspace(x0, x1, max(2, int((x1 - x0) / 16) + 1))

    def strip(over, under):
        return lambda p: p.poly([(x, at(x) + over) for x in xs] + [(x, at(x) + under) for x in xs[::-1]])

    shelf = c.mask(lambda p: p.poly([(x, at(x) + 8) for x in xs] + [(x1, RAIL), (x0, RAIL)]))
    c.put(shelf, scale(STONE, .62))
    c.tone(shelf * (c.noise("second track", 14, 3, 3) - .5), .22)
    joints = [(x, y) for n, y in enumerate((652, 666, 680, 694, 708)) for x in np.arange(x0 + 18 + 22 * (n % 2), x1, 44)]
    c.put(shelf * c.mask(lambda p: [p.line([(x0, y), (x1, y)], 1.6) for y in (652, 666, 680, 694, 708)]), scale(STONE, .42))
    c.put(shelf * c.mask(lambda p: [p.line([(x, y), (x, y + 14)], 1.6) for x, y in joints]), scale(STONE, .42))
    c.put(c.mask(strip(8, 13)), scale(STONE, .9))
    for x in np.arange(x0 + 8, x1 - 4, 19):
        c.put(c.mask(box(x - 5, at(x) + 5, x + 5, at(x) + 11)), scale(PLANK_LIGHT, .5))
    c.put(c.mask(strip(0, 6)), RAIL_INK)
    c.put(c.mask(strip(.6, 2.6)), (196, 184, 164))


def second_track(c, k):
    k.ground = RAIL
    _bed(c, 0, 512, lambda x: RAIL - RISE)


def switch(c, k):
    """The way from the second track, at the west, down to the first. A lever
    stands by its foot, with the target that says it is set."""
    k.ground = RAIL
    _bed(c, 0, SWITCH, lambda x: RAIL - RISE * (1 - x / SWITCH))
    c.put(c.mask(box(SWITCH - 44, 706, SWITCH - 8, 718)), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(SWITCH - 26, 712), (SWITCH - 26, 640)], 6)), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(SWITCH - 26, 712), (SWITCH - 26, 640)], 3)), RAIL_EDGE)
    c.put(c.mask(lambda p: p.line([(SWITCH - 26, 704), (SWITCH - 50, 668)], 6)), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(SWITCH - 26, 704), (SWITCH - 50, 668)], 3)), (190, 60, 48))
    c.put(c.mask(lambda p: p.ellipse(SWITCH - 26, 632, 15)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(SWITCH - 26, 632, 12.5)), RAIL_CREAM)
    c.put(c.mask(lambda p: p.ellipse(SWITCH - 26, 632, 8)), (190, 60, 48))


def buffer_stop(c, k):
    """Where the second track ends: a beam on two raked timbers. Its face is
    to the east."""
    k.ground = RAIL
    rail = RAIL - RISE
    for foot, head in (((6, rail), (50, rail - 42)), ((58, rail), (52, rail - 44))):
        c.put(c.mask(lambda p: p.line([foot, head], 12)), RAIL_INK)
        c.put(c.mask(lambda p: p.line([foot, head], 8)), scale(PLANK_LIGHT, .72))
    c.put(c.mask(box(46, rail - 54, 66, rail - 20)), RAIL_INK)
    c.put(c.mask(box(48, rail - 52, 64, rail - 22)), (190, 60, 48))
    c.put(c.mask(lambda p: p.poly([(48, rail - 42), (64, rail - 50), (64, rail - 40), (48, rail - 32)])), RAIL_CREAM)
    rail_bolts(c, [(56, rail - 48), (56, rail - 26)], 1.8, BRASS)


#: The engines on the board, in the paint of each.
ROWS = (("TOMAS THOMAS", (47, 90, 67), (184, 134, 47)), ("JACK NIMBLE", (44, 82, 168), (222, 228, 236)),
        ("CONTRARY MARY", (138, 69, 118), (90, 162, 170)), ("ANTHONY THRACITE", (43, 41, 51), (216, 166, 63)))


def timetable(c, k):
    """The board of trains on a station platform."""
    k.ground = 620
    for x in (14, 246):
        planks(c, None, x, 474, x + 10, 620, BOARD_PAINT, step=10, vertical=True, tag=("board post", x))
    c.put(c.mask(lambda p: p.poly([(-2, 478), (135, 456), (272, 478), (272, 486), (-2, 486)])), RAIL_INK)
    c.put(c.mask(lambda p: p.poly([(4, 479), (135, 460), (266, 479), (266, 483), (4, 483)])), (150, 58, 46))
    c.put(c.mask(box(4, 486, 266, 602)), RAIL_INK)
    c.put(c.mask(box(8, 490, 262, 598)), (38, 52, 50))
    rail_stencil(c, 24, 495, "TRAINS", 14, RAIL_CREAM)
    # A clock at the end of the heading.
    c.put(c.mask(lambda p: p.ellipse(240, 503, 11)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(240, 503, 8.5)), RAIL_CREAM)
    c.put(c.mask(lambda p: (p.line([(240, 503), (240, 497)], 1.6), p.line([(240, 503), (245, 505)], 1.6))), RAIL_INK)
    for n, (name, paint, trim) in enumerate(ROWS):
        y = 517 + n * 20
        c.put(c.mask(box(13, y, 257, y + 17)), trim)
        c.put(c.mask(box(15, y + 2, 255, y + 15)), paint)
        rail_stencil(c, 40, y + 4, name, 9, RAIL_CREAM)
        c.put(c.mask(lambda p: p.ellipse(26, y + 8.5, 4.5)), trim)
        c.put(c.mask(lambda p: p.poly([(226, y + 5), (238, y + 5), (238, y + 2.5), (247, y + 8.5), (238, y + 14.5), (238, y + 12), (226, y + 12)])), trim)


PIECES = {
    "frontier_line_logs": Piece((-14, 500, CAR + GANGWAY + 6, 720), logs, px=2.0),
    "frontier_line_hopper": Piece((-14, 484, CAR + GANGWAY + 6, 720), hopper, px=2.0),
    "frontier_line_tank": Piece((-14, 472, 494, 720), tank, px=2.0),
    "frontier_line_second_track": Piece((0, RAIL - RISE - 8, 512, 720), second_track, px=2.0),
    "frontier_line_switch": Piece((0, 612, SWITCH, 720), switch, px=2.0),
    "frontier_line_buffer_stop": Piece((0, RAIL - RISE - 60, 72, RAIL - RISE + 8), buffer_stop, px=2.0),
    "frontier_line_timetable": Piece((-4, 452, 276, 620), timetable, px=2.0),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
