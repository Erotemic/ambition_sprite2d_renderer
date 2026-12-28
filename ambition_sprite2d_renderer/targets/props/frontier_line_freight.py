"""Draw the freight that Anthony Thracite pulls round the High Belt
(`frontier_high_belt.py`), and the board of trains of the stations.

The coordinates are those of `frontier_line_train`: the rail is at y 720 and a
car floor at y 608. The walk lines here are the platforms of
`rail_line.FREIGHT_CARS`.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import mix, scale
from .frontier_line_engine import coupler, ink
from .frontier_line_train import GANGWAY, TIMBER as BOARD_PAINT, _coal, join
from .frontier_slice_props import (
    BRASS, PAL, PLANK_LIGHT, RAIL, RAIL_CREAM, RAIL_INK, RAIL_IRON, STEEL_LIGHT, UNDER,
    box, deck_edge, flat_car, freight_gangway, planks, rail_bolts, rail_sill, rail_stencil, wheels,
)

CAR = 480
#: The walk along the top of the hopper and of the tank, and the tank's dome.
WALK, DOME = 512, 480
COAL_GOLD, COAL_PLUM = (200, 146, 52), (96, 42, 78)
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


#: The engines on the board, in the paint of each. The last one is up on the
#: High Belt, and his arrow says so.
LIVERIES = {"TOMAS THOMAS": ((47, 90, 67), (184, 134, 47)), "JACK NIMBLE": ((44, 82, 168), (222, 228, 236)),
            "MISS MUFFLER": ((160, 70, 96), (251, 238, 240)), "GEORGIE PORTER": ((158, 80, 40), (114, 136, 189)),
            "HUMPTY DUMPER": ((66, 116, 160), (246, 236, 214)),
            "CONTRARY MARY": ((138, 69, 118), (90, 162, 170)), "ANTHONY THRACITE": ((43, 41, 51), (216, 166, 63))}
#: Who leaves each large station, and the way as quarter turns of an arrow
#: that points east. `rail_line.board` puts the time on each row but the last.
BELT = ("ANTHONY THRACITE", 3)
BOARDS = {
    "siding": (("TOMAS THOMAS", 0),),
    "dry_dock": (("TOMAS THOMAS", 2), ("JACK NIMBLE", 0), BELT),
    "capital": (("GEORGIE PORTER", 2), ("CONTRARY MARY", 0), BELT),
    "copper": (("HUMPTY DUMPER", 2), ("CONTRARY MARY", 0)),
}
#: The first row's top, a row's height, and the rows' pitch.
ROW, ROW_HIGH, PITCH = 356, 24, 27


def timetable(rows):
    """The board of trains on a station platform. The end of each row is a dark
    window for the time, which the game writes. It is over the roofs (480) of a
    train that stands in front of it."""

    def draw(c, k):
        k.ground = 620
        for x in (14, 246):
            planks(c, None, x, 314, x + 10, 620, BOARD_PAINT, step=10, vertical=True, tag=("board post", x))
        for way in ((24, 40, 64, 442), (246, 230, 206, 442)):
            x, inner, far, y = way
            c.put(c.mask(lambda p: p.poly([(x, y + 44), (x, y + 32), (far, y), (far + (inner - x), y)])), RAIL_INK)
        c.put(c.mask(lambda p: p.poly([(-2, 318), (135, 296), (272, 318), (272, 326), (-2, 326)])), RAIL_INK)
        c.put(c.mask(lambda p: p.poly([(4, 319), (135, 300), (266, 319), (266, 323), (4, 323)])), (150, 58, 46))
        c.put(c.mask(box(4, 326, 266, 442)), RAIL_INK)
        c.put(c.mask(box(8, 330, 262, 438)), (38, 52, 50))
        rail_stencil(c, 24, 335, "TRAINS", 14, RAIL_CREAM)
        # A clock at the end of the heading.
        c.put(c.mask(lambda p: p.ellipse(240, 343, 11)), BRASS)
        c.put(c.mask(lambda p: p.ellipse(240, 343, 8.5)), RAIL_CREAM)
        c.put(c.mask(lambda p: (p.line([(240, 343), (240, 337)], 1.6), p.line([(240, 343), (245, 345)], 1.6))), RAIL_INK)
        for n in range(3):
            y = ROW + n * PITCH
            if n >= len(rows):
                c.put(c.mask(box(13, y, 257, y + ROW_HIGH)), (31, 43, 42))
                continue
            name, turns = rows[n]
            paint, trim = LIVERIES[name]
            c.put(c.mask(box(13, y, 257, y + ROW_HIGH)), trim)
            c.put(c.mask(box(15, y + 2, 255, y + ROW_HIGH - 2)), paint)
            rail_stencil(c, 23, y + 7.5, name, 9, RAIL_CREAM)
            arrow = [(-10, -3.5), (2, -3.5), (2, -6), (11, 0), (2, 6), (2, 3.5), (-10, 3.5)]
            size = 1.0 if turns % 2 == 0 else 0.86
            for _ in range(turns):
                arrow = [(-ay, ax) for ax, ay in arrow]
            at = 236 if rows[n] == BELT else 180
            c.put(c.mask(lambda p: p.poly([(at + ax * size, y + ROW_HIGH / 2 + ay * size) for ax, ay in arrow])), trim)
            if rows[n] != BELT:
                c.put(c.mask(box(198, y + 4, 252, y + ROW_HIGH - 4)), RAIL_INK)

    return draw


PIECES = {
    "frontier_line_logs": Piece((-14, 500, CAR + GANGWAY + 6, 720), logs, px=2.0),
    "frontier_line_hopper": Piece((-14, 484, CAR + GANGWAY + 6, 720), hopper, px=2.0),
    "frontier_line_tank": Piece((-14, 472, 494, 720), tank, px=2.0),
    **{f"frontier_line_timetable_{station}": Piece((-4, 292, 276, 620), timetable(rows), px=2.0) for station, rows in BOARDS.items()},
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
