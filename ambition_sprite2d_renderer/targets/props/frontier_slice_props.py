"""Scenery of the Frontier's first slice, west of Dry Dock: Halfway Siding
(gate address SIDING) on the gulch rim, the Number 9 ore freight on the
gulch floor with the Rustler at its head, and Clinker Flats down the line.

The rooms are written by
`game/ambition_map_assets/ambition_content/generators/frontier/make_specs.py`
(its first-slice section). Each piece is drawn in its room's coordinates
(`_district_props`): where the room has a walk line (a platform, a porch
roof, a car's roof, the tipple road), the piece draws the light top edge of
the thing walked on at that y, over the room's block. The numbers here are
the generator's; change them together.

- Halfway Siding: the station house on its platform (y 608) with the
  luggage (y 560, 496) and its flat roof (y 448); the Lie-Down Inn, the
  mercantile, the windmill (its platform y 432) and the telegraph office
  over the boardwalks (y 608) and their porch roofs (y 496); the inn's
  recovery room; the trestle's deck (y 640) and its loose planks
  (x 1120..1280) on bents down to the gulch floor; Sprocket Row's arch,
  Hettie's garage and hoist (y 512), the parts yard and boiler (y 528), the
  shut rolling gate.
- The freight: every car's underframe at y 672 on wheels to the rails
  (y 720). The caboose (roof y 512, cupola y 448), box cars (y 480, 496),
  flat cars (deck y 608) with crates, the tank car (y 560, dome y 512), the
  ore car (walls y 560, ore y 624), and the Rustler: tender (y 528, hatch
  y 480), cab (y 432), boiler (y 512) and domes, pilot beam (y 608).
- Clinker Flats: the yard's dock (y 1376) and tracks, the tipple road on
  trestles (from 496, 1408 up to 2340, 640) and the tipple; the works'
  furnace house, slag pots (y 576) and crane gantry (y 512, 448); the Row's
  shacks (roofs y 528, 544) and the pump on the cinder hump; the railhead's
  old tramway grade (from 288, 640 down to 2128, 1408) and water tower.

Animations: ``idle``, 1 frame each.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .frontier_props import (
    GLOW, HAZARD, NEON_TEAL, PLANK, PLANK_DARK, PLANK_LIGHT, RUST, SIDING_BLUE, SIDING_GREY, SIDING_OCHRE, SIDING_RED,
    STEEL, STEEL_DARK, STEEL_LIGHT, TIMBER, TIN, door_surround, false_front, girder, grating, hitching_rail, pipe, porch, siding,
    signboard, tin_roof, x_brace, shop_window, facade_band, upper_balcony, wall_lantern,
)
from .pirate_port_props import barrel, coil, crate, deck_edge, planks, post, rope_line

PAL = {
    "stone": (176, 140, 104), "stone_light": (226, 196, 150), "trim": (222, 204, 170), "dark": (36, 28, 26),
    "glass_top": (150, 176, 196), "glass_low": (64, 70, 84), "lamp": (255, 200, 120), "wood": (110, 74, 48),
    "leaf": (110, 120, 70), "iron": (44, 40, 40), "brass": (206, 160, 76), "glaze": (210, 170, 80),
}

RIM = 640
WALK = 608
PORCH = 496

BOXCAR_RED = (134, 58, 40)
BOXCAR_BROWN = (104, 70, 50)
OCHRE_CAR = (176, 128, 64)
TANK_BLACK = (48, 46, 48)
ORE_GREY = (86, 84, 90)
RUSTLER_BLACK = (36, 34, 38)
RUSTLER_RED = (150, 36, 32)
BRASS = (206, 160, 76)
CINDER = (70, 64, 66)
SLAG_GLOW = (255, 150, 60)


# ---------------------------------------------------------------------------
# Shared parts
# ---------------------------------------------------------------------------


def boardwalk(c, x0, x1, top, ground):
    """A boardwalk's front: planks on its edge, the walk's light lip."""
    planks(c, None, x0, top, x1, ground, PLANK, step=5.0, tag=("walk", x0))
    deck_edge(c, x0, x1, top, PLANK_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, top + 4, x + 3, ground) for x in np.arange(x0 + 10, x1, 64)]), PLANK_DARK)


def boardwalk_ramp(c, x0, y0, x1, y1, ground):
    """Boards under a ramp and a light edge at the walking surface."""
    c.put(c.mask(lambda p: p.poly([(x0, y0), (x1, y1), (x1, ground), (x0, ground)])), PLANK)
    c.put(c.mask(lambda p: p.line([(x0, y0), (x1, y1)], 1.5)), PLANK_LIGHT)


# Railway hardware, drawn square to the side of the train.
RAIL_INK = (29, 27, 29)
RAIL_IRON = (66, 65, 66)
RAIL_EDGE = (139, 135, 126)
RAIL_CREAM = (227, 211, 175)


def rail_bolts(c, points, r=1.5, colour=RAIL_EDGE):
    points = list(points)
    c.put(c.mask(lambda p: [p.ellipse(x, y, r + 0.65) for x, y in points]), RAIL_INK, 0.85)
    c.put(c.mask(lambda p: [p.ellipse(x - 0.35, y - 0.4, r) for x, y in points]), colour)


def rail_wheel(c, x, rail, r=18, colour=RAIL_IRON, spokes=0):
    y = rail - r
    c.put(c.mask(lambda p: p.ellipse(x, y, r)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(x, y, r - 1.6)), (93, 90, 88))
    c.put(c.mask(lambda p: p.ellipse(x, y, r - 4)), colour)
    if spokes:
        points = [(x + math.cos(a) * (r - 5), y + math.sin(a) * (r - 5))
                  for a in np.linspace(0, math.tau, spokes, endpoint=False)]
        c.put(c.mask(lambda p: [p.line([(x, y), q], 2.6) for q in points]), RAIL_EDGE)
    else:
        c.put(c.mask(lambda p: p.ring(x, y, r - 7, 1.4)), scale(colour, 0.62))
        c.put(c.mask(lambda p: p.ellipse(x, y, r * 0.47)), scale(colour, 1.22))
    c.put(c.mask(lambda p: p.ellipse(x, y, r * 0.27)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(x - 0.6, y - 0.6, r * 0.16)), RAIL_EDGE)


def rail_truck(c, cx, under=672, rail=720):
    # Two wheels, an equalizer beam and a central suspension spring pack.
    c.put(c.mask(box(cx - 48, under, cx + 48, under + 8)), RAIL_INK)
    for dx in (-26, 26):
        rail_wheel(c, cx + dx, rail)
    pts = [(cx - 46, under + 6), (cx + 46, under + 6),
           (cx + 44, under + 18), (cx + 28, under + 25),
           (cx + 15, under + 16), (cx - 15, under + 16),
           (cx - 28, under + 25), (cx - 44, under + 18)]
    c.put(c.mask(lambda p: p.poly(pts)), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(cx - 43, under + 8), (cx + 43, under + 8)], 2.0)), RAIL_EDGE)
    c.put(c.mask(box(cx - 13, under + 9, cx + 13, under + 24)), RAIL_IRON)
    c.put(c.mask(lambda p: [p.line([(cx - 11, yy), (cx + 11, yy + 2)], 2.0)
                            for yy in range(under + 11, under + 21, 4)]), (167, 151, 125))
    for dx in (-26, 26):
        c.put(c.mask(box(cx + dx - 6, under + 18, cx + dx + 6, under + 29)), (70, 64, 61))
    rail_bolts(c, [(cx - 39, under + 12), (cx + 39, under + 12)])


def wheels(c, x0, x1, under=672, rail=720, tag="truck", *, west=True, east=True):
    """Trucks and couplers at the actual ends; split flatcars share a body."""
    for cx, enabled in ((x0 + 70, west), (x1 - 70, east)):
        if enabled:
            rail_truck(c, cx, under, rail)
    for x, side, enabled in ((x0, -1, west), (x1, 1, east)):
        if enabled:
            # Some cars have a tight atlas margin (the ore car has six
            # world units on the west). Keep the coupler in that margin.
            left, right = c.o[0], c.o[0] + c.W / c.k
            reach = min(11.0, (x - left if side < 0 else right - x) - 0.75)
            if reach <= 0:
                continue
            c.put(c.mask(box(x, under + 4, x + side * reach, under + 12)), RAIL_INK)
            c.put(c.mask(box(x + side * reach * 0.5, under + 2, x + side * reach, under + 14)), RAIL_IRON)
            c.put(c.mask(box(x, under + 4, x + side * reach * 0.85, under + 6)), RAIL_EDGE)


def rail_sill(c, x0, x1, y=648, under=672):
    c.put(c.mask(box(x0, y, x1, under)), RAIL_INK)
    c.put(c.mask(box(x0, y + 3, x1, under - 4)), RAIL_IRON)
    c.put(c.mask(box(x0, y, x1, y + 2)), RAIL_EDGE)
    c.put(c.mask(box(x0, under - 5, x1, under - 3)), (95, 91, 87))
    rail_bolts(c, [(x, y + 7) for x in np.arange(x0 + 16, x1 - 6, 36)], 1.2)


def car_body(c, x0, x1, top, colour, tag, under=672, ribs=48):
    """Boarded car, with restrained iron framing and a flush roof walk."""
    m = planks(c, None, x0, top, x1, under, colour, step=10.0, vertical=True, tag=tag)
    grime = c.noise((tag, "grime"), (x1 - x0) / 60, 3, 3)
    c.tone(m * (grime - 0.5), 0.18)
    c.tone(m * np.clip((c.y - top) / (under - top), 0, 1), -0.13)
    # Wide corner irons, narrow structural battens, and horizontal fascia.
    xs = [x0 + 5, *np.arange(x0 + ribs, x1 - 18, ribs), x1 - 9]
    c.put(c.mask(lambda p: [p.rect(x, top + 10, x + 4, under - 18) for x in xs]), scale(colour, 0.64))
    c.put(c.mask(lambda p: [p.rect(x, top + 10, x + 1.2, under - 18) for x in xs]), mix(colour, RAIL_CREAM, 0.2))
    c.put(c.mask(box(x0, top, x1, top + 10)), scale(colour, 0.68))
    c.put(c.mask(box(x0, top + 6, x1, top + 8)), mix(colour, RAIL_CREAM, 0.25))
    rail_bolts(c, [(x + 2, top + 14) for x in xs] + [(x + 2, under - 21) for x in xs], 1.1, mix(colour, RAIL_CREAM, 0.4))
    rail_sill(c, x0, x1, under - 16, under)
    deck_edge(c, x0, x1, top, mix(colour, (255, 236, 210), 0.35))
    return m


# Compact vector stencil, independent of installed fonts. Serial and route
# markings are graphics, not level dialogue/sign text.
_RAIL_GLYPHS = {
    "N": [[(0, 1), (0, 0), (0.7, 1), (0.7, 0)]],
    "R": [[(0, 1), (0, 0), (0.55, 0), (0.7, 0.15), (0.7, 0.35), (0.55, 0.48), (0, 0.48)], [(0.36, 0.48), (0.7, 1)]],
    "0": [[(0.14, 0), (0.56, 0), (0.7, 0.16), (0.7, 0.84), (0.56, 1), (0.14, 1), (0, 0.84), (0, 0.16), (0.14, 0)]],
    "1": [[(0.08, 0.2), (0.38, 0), (0.38, 1)], [(0.05, 1), (0.7, 1)]],
    "2": [[(0, 0.16), (0.14, 0), (0.56, 0), (0.7, 0.16), (0.7, 0.39), (0, 0.86), (0, 1), (0.7, 1)]],
    "3": [[(0, 0), (0.7, 0), (0.7, 1), (0, 1)], [(0.16, 0.5), (0.7, 0.5)]],
    "4": [[(0.52, 0), (0, 0.63), (0.7, 0.63)], [(0.52, 0), (0.52, 1)]],
    "5": [[(0.7, 0), (0, 0), (0, 0.48), (0.56, 0.48), (0.7, 0.62), (0.7, 0.86), (0.56, 1), (0, 1)]],
    "6": [[(0.7, 0), (0.14, 0), (0, 0.16), (0, 0.86), (0.14, 1), (0.56, 1), (0.7, 0.86), (0.7, 0.62), (0.56, 0.48), (0, 0.48)]],
    "7": [[(0, 0), (0.7, 0), (0.23, 1)]],
    "8": [[(0.14, 0), (0.56, 0), (0.7, 0.15), (0.7, 0.35), (0.56, 0.5), (0.14, 0.5), (0, 0.35), (0, 0.15), (0.14, 0)], [(0.14, 0.5), (0, 0.65), (0, 0.85), (0.14, 1), (0.56, 1), (0.7, 0.85), (0.7, 0.65), (0.56, 0.5)]],
    "9": [[(0.7, 0.52), (0.14, 0.52), (0, 0.38), (0, 0.14), (0.14, 0), (0.56, 0), (0.7, 0.14), (0.7, 0.86), (0.56, 1), (0, 1)]],
    "-": [[(0.08, 0.5), (0.62, 0.5)]],
}


def rail_stencil(c, x, y, label, h=11, colour=RAIL_CREAM):
    paths = []
    for i, ch in enumerate(label):
        for stroke in _RAIL_GLYPHS.get(ch, []):
            paths.append([(x + h * (i * 0.96 + a), y + h * b) for a, b in stroke])
    c.put(c.mask(lambda p: [p.line(path, h * 0.13) for path in paths]), colour, 0.91)


def car_lettering(c, x0, y, label="N9", colour=RAIL_CREAM):
    rail_stencil(c, x0, y, label, 11, colour)


def sliding_door(c, x0, x1, top, bottom, colour):
    planks(c, None, x0, top, x1, bottom, scale(colour, 0.82), step=11, vertical=True, tag=("sliding", x0))
    frame = scale(colour, 0.48)
    c.put(c.mask(lambda p: (p.rect(x0, top, x1, top + 5), p.rect(x0, bottom - 5, x1, bottom),
                            p.rect(x0, top, x0 + 5, bottom), p.rect(x1 - 5, top, x1, bottom),
                            p.line([(x0 + 4, bottom - 4), (x1 - 4, top + 4)], 5))), frame)
    c.put(c.mask(lambda p: p.line([(x0 + 8, bottom - 4), (x1 - 4, top + 8)], 1.2)), mix(colour, RAIL_CREAM, 0.27))
    c.put(c.mask(box(x0 - 22, top - 8, x1 + 22, top - 3)), RAIL_INK)
    for x in (x0 + 15, x1 - 15):
        c.put(c.mask(lambda p: p.ellipse(x, top - 5, 4)), RAIL_IRON)
    y = (top + bottom) / 2
    c.put(c.mask(box(x1 - 19, y - 9, x1 - 8, y + 9)), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(x1 - 14, y - 5), (x1 - 14, y + 5)], 2.5)), RAIL_EDGE)
    rail_bolts(c, [(x, yy) for x in (x0 + 3, x1 - 3) for yy in (top + 7, bottom - 8)], 1.2)


def ladder_rungs(c, x, top, bottom, colour=STEEL_DARK, width=12):
    c.put(c.mask(lambda p: (p.rect(x, top + 2, x + 2.5, bottom - 2),
                            p.rect(x + width - 2.5, top + 2, x + width, bottom - 2))), RAIL_INK)
    ys = list(np.arange(top + 8, bottom - 4, 12))
    c.put(c.mask(lambda p: [p.rect(x, y, x + width, y + 2.6) for y in ys]), colour)
    c.put(c.mask(lambda p: [p.rect(x + 1, y, x + width - 1, y + 0.9) for y in ys]), RAIL_EDGE)


def cargo_crate(c, x0, y0, x1, y1, colour=PLANK, stencil=True):
    """A slatted crate whose top is walked on."""
    crate(c, x0, y0, x1, y1, colour)
    deck_edge(c, x0, x1, y0, mix(colour, (255, 236, 200), 0.4))
    if stencil:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        c.put(c.mask(lambda p: p.rect(cx - 10, cy - 4, cx + 10, cy + 4)), (60, 40, 30), 0.6)


def lamp_glow(c, x, y, r=40, strength=0.3):
    c.light(c.mask(lambda p: p.ellipse(x, y, r, r * 0.8), blur=r * 0.4), GLOW, strength)
    c.put(c.mask(lambda p: p.ellipse(x, y, 4)), (255, 230, 170))


# ---------------------------------------------------------------------------
# Halfway Siding: the station
# ---------------------------------------------------------------------------


def station_house(c, k):
    """A rail halt with ramps and two approaches to the roof."""
    g, plat, roof = RIM, WALK, 448
    k.ground = plat
    # The track behind the platform, its ties along it.
    c.put(c.mask(box(640, plat - 24, 1488, plat - 20)), (90, 86, 84))
    c.put(c.mask(lambda p: [p.rect(x, plat - 20, x + 14, plat - 14) for x in np.arange(640, 1488 - 14, 24)]), (86, 62, 44))
    # The baggage table and awning.
    for x, bottom in ((588, 625), (628, 612)):
        post(c, x, 565, bottom, 5, TIMBER)
    c.put(c.mask(box(576, 562, 640, 571)), PLANK_DARK)
    deck_edge(c, 576, 640, 560, PLANK_LIGHT)
    for x in (654, 707):
        post(c, x, 503, plat, 6, TIMBER)
    tin_roof(c, 640, 496, 736, 506, "baggage_awning")
    deck_edge(c, 640, 736, 496, PLANK_LIGHT)
    # The house: boards, a deep cornice, the agent's window and a door.
    siding(c, 728, roof + 8, 1192, plat, SIDING_OCHRE, "station")
    trim=(229,211,174); dark=(88,65,42)
    c.put(c.mask(lambda p: [p.rect(x,roof+10,x+8,plat) for x in (730,832,956,1024,1182)]),dark)
    c.put(c.mask(lambda p: [p.rect(x+2,roof+10,x+5,plat-6) for x in (730,832,956,1024,1182)]),trim)
    facade_band(c,728,1192,roof+13,trim,dark)
    c.put(c.mask(box(716, roof, 1204, roof + 10)), scale(SIDING_OCHRE, 0.6))
    deck_edge(c, 720, 1200, roof, (230, 210, 170))
    k.eave_shade(728, 1192, roof + 10, 10, 0.3)
    shop_window(c,k,900,roof+40,90,60,"ticket",trim=trim,display=True)
    c.put(c.mask(box(860, roof + 92, 940, roof + 98)), PLANK_DARK)
    c.put(c.mask(box(880, roof + 80, 920, roof + 92)), (40, 34, 30))
    for cx in (780, 1040, 1140):
        shop_window(c,k,cx,roof+48,34,52,("station_w",cx),trim=trim,lit=.25)
    c.put(c.mask(box(980, roof + 50, 1016, plat)), (78, 60, 46))
    c.put(c.mask(box(976, roof + 46, 1020, roof + 50)), PLANK_DARK)
    # The clock on a bracket over the platform.
    c.put(c.mask(box(1206, roof + 20, 1240, roof + 24)), STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(1238, roof + 40, 16)), (236, 230, 214))
    c.put(c.mask(lambda p: p.ring(1238, roof + 40, 16, 2.0)), STEEL_DARK)
    c.put(c.mask(lambda p: [p.line([(1238+11*math.cos(a),roof+40+11*math.sin(a)),(1238+14*math.cos(a),roof+40+14*math.sin(a))],1.1) for a in np.linspace(0,math.tau,12,endpoint=False)]),(44,40,36))
    c.put(c.mask(lambda p: (p.line([(1238,roof+40),(1238,roof+29)],1.6),p.line([(1238,roof+40),(1246,roof+44)],1.6))), (30,30,30))
    # A bench and a milk churn.
    c.put(c.mask(box(1060, plat - 26, 1130, plat - 22)), PLANK_LIGHT)
    for x in (1064, 1122):
        c.put(c.mask(box(x, plat - 22, x + 4, plat)), TIMBER)
    c.put(c.mask(lambda p: (p.rect(670, plat - 30, 690, plat), p.ellipse(680, plat - 30, 10, 4))), STEEL_LIGHT)
    # The luggage: a steamer trunk, then a stack, their lids the steps.
    for x0, x1, top, bottom, colour in (
        (1288, 1368, 544, plat, (140, 110, 70)),
        (1280, 1376, 496, 544, (60, 80, 110)),
        (1232, 1328, 560, plat, (110, 60, 40)),
    ):
        m = c.mask(box(x0, top, x1, bottom))
        c.put(m, colour)
        c.put(c.mask(lambda p: (p.rect(x0, top + 6, x1, top + 9), p.rect(x0 + 10, top, x0 + 14, top + 48), p.rect(x1 - 14, top, x1 - 10, top + 48))) * m, BRASS, 0.8)
        if top != 544:
            deck_edge(c, x0, x1, top, mix(colour, (255, 236, 200), 0.4))
    # The platform's edge: boards over the room's block.
    boardwalk(c, 640, 1488, plat, g)
    boardwalk_ramp(c, 544, g, 640, plat, g)
    boardwalk_ramp(c, 1488, plat, 1584, g, g)
    for x in (848, 1072):
        post(c, x, 407, roof, 5, TIMBER)
    c.put(c.mask(box(824, 379, 1096, 416)), (44, 50, 58))
    signboard(c,824,376,1096,418,(52,64,66),trim,"station_sign",accent=None)
    # A board for the timetable (the room's label is the writing).
    post(c, 1170, 430, plat, 5)
    post(c, 1550, 430, 629, 5)
    board = c.mask(box(1150, 398, 1570, 436))
    c.put(board, (44, 50, 58))
    c.put(c.mask(lambda p: (p.rect(1150, 398, 1570, 401), p.rect(1150, 433, 1570, 436))), PLANK_DARK)


# ---------------------------------------------------------------------------
# Halfway Siding: the street
# ---------------------------------------------------------------------------


def inn_front(c, k):
    """The Lie-Down Inn: two storeys, x 180..660, a sleeping-porch balcony
    with cots on it, its door at x 396..444 on the boardwalk (y 608), the
    porch roof (y 496, x 200..640)."""
    x0, x1, top, g = 180, 660, 220, WALK
    k.ground = g
    false_front(c, k, x0, x1, top, g, SIDING_BLUE, "inn", step=50)
    trim=(220,211,183); dark=(57,77,88)
    # Tall pale corner boards and a second-floor gallery of guest rooms.
    facade_band(c,x0+12,x1-12,256,trim,dark)
    signboard(c,290,446,550,482,dark,trim,"inn_sign",accent=None)
    for cx in (250, 350, 490, 590):
        shop_window(c,k,cx,300,46,70,("inn_up",cx),trim=trim,lit=.45,shutters=(81,99,106))
        # Curtains tie back at the sides, keeping the center sash visible.
        c.put(c.mask(lambda p: [p.poly(pts) for pts in ([(cx-21,303),(cx-5,303),(cx-13,337),(cx-20,365)],[(cx+21,303),(cx+5,303),(cx+13,337),(cx+20,365)])]),(204,174,145),.9)
    upper_balcony(c,204,636,404,trim,dark)
    for cx in (270, 560):
        shop_window(c,k,cx,526,86,58,("inn_low",cx),trim=trim,lit=.65)
    door_surround(c, 396, 444, g)
    # A bucket by the door, and a cot airing on the rail.
    c.put(c.mask(lambda p: p.poly([(460, g - 18), (476, g - 18), (474, g), (462, g)])), (150, 150, 146))
    c.put(c.mask(lambda p: p.ring(468, g - 20, 7, 1.0)) * c.mask(box(458, g - 30, 478, g - 18)), (90, 90, 90))
    porch(c, k, 200, 640, PORCH, g, [206, 330, 510, 634], "inn")
    # Recovery inn: a folded blanket on the balcony rail and lamps by the door.
    c.put(c.mask(box(286,365,340,395)),(200,177,148))
    c.put(c.mask(lambda p: [p.rect(x,367,x+2,393) for x in range(292,338,9)]),(133,116,103),.75)
    wall_lantern(c,378,541); wall_lantern(c,466,541)
    boardwalk(c, 160, 680, g, RIM)
    boardwalk_ramp(c, 80, RIM, 160, g, RIM)


def mercantile_front(c, k):
    """Halfway Mercantile: a false front, x 690..1080, a display window of
    tins and rope; the porch roof (y 496, x 700..1060)."""
    x0, x1, top, g = 696, 1076, 260, WALK
    k.ground = g
    false_front(c, k, x0, x1, top, g, SIDING_GREY, "merc")
    trim=(214,196,153); dark=(89,70,51)
    facade_band(c,x0+12,x1-12,290,trim,dark)
    signboard(c,750,446,1010,482,dark,trim,"merc_sign",accent=None)
    for cx in (760, 1000):
        shop_window(c,k,cx,326,52,68,("merc_up",cx),trim=trim,lit=.1,shutters=(116,100,77))
    shop_window(c,k,794,516,146,72,"merc_low",trim=trim,display=True)
    c.put(c.mask(box(725,547,863,550)),PLANK_LIGHT)
    for yy in (543,578):
        for i in range(6):
            x=730+i*19
            h=10+(i%3)*3
            c.put(c.mask(box(x,yy-h,x+13,yy)),(166,74,49) if i%2 else (122,134,103))
            c.put(c.mask(box(x+1,yy-h+2,x+12,yy-h+5)),trim)
    coil(c, 820, g - 24, 9)
    door_surround(c, 940, 980, g, 92)
    c.put(c.mask(box(944, g - 86, 976, g)), (90, 70, 56))
    porch(c, k, 700, 1060, PORCH, g, [706, 880, 1054], "merc")
    boardwalk(c, 680, 1088, g, RIM)
    boardwalk_ramp(c, 1088, g, 1168, RIM, RIM)
    crate(c, 992, 560, 1072, g)
    barrel(c, 980, g, 16, 22)


def siding_windmill(c, k):
    """A windmill with a trough, a pump rod, and a ladder at the east edge."""
    g, deck = RIM, 432
    k.ground = g
    for xa, xb in ((1170, 1200), (1320, 1290)):
        c.put(c.mask(lambda p: p.line([(xa, g), (xb, deck)], 6)), TIMBER)
    for y in np.arange(deck + 40, g, 52):
        f = (y - deck) / (g - deck)
        xa, xb = 1200 - 30 * f, 1290 + 30 * f
        c.put(c.mask(lambda p: p.rect(xa, y, xb, y + 3)), scale(TIMBER, 0.9))
    x_brace(c, 1190, 1300, deck + 20, g - 10, scale(TIMBER, 0.85), 2.4)
    # The pump rod down the middle and the trough.
    c.put(c.mask(box(1243, deck, 1247, g - 30)), STEEL_DARK)
    planks(c, None, 1174, g - 34, 1278, g, PLANK_DARK, step=8.0, tag="trough")
    c.put(c.mask(box(1178, g - 32, 1274, g - 26)), (90, 130, 140), 0.9)
    # The platform and its rail.
    deck_edge(c, 1136, 1344, deck, PLANK_LIGHT)
    c.put(c.mask(box(1136, deck + 3, 1344, deck + 10)), PLANK)
    c.put(c.mask(lambda p: [p.rect(x, deck - 20, x + 2, deck) for x in np.arange(1136, 1321, 20)]), TIMBER)
    c.put(c.mask(box(1136, deck - 22, 1320, deck - 20)), TIMBER)
    for x, y in ((1294, 456), (1311, 576)):
        c.put(c.mask(box(x, y, 1374, y + 5)), PLANK_DARK)
    # The wheel: twelve vanes in a ring on its hub, and the tail vane.
    cx, cy, r = 1245, 300, 78
    c.put(c.mask(lambda p: p.rect(1241, cy, 1249, deck)), STEEL_DARK)
    for i in range(16):
        a = i * math.tau / 16
        pts = [(cx + math.cos(a) * 20, cy + math.sin(a) * 20), (cx + math.cos(a + 0.16) * r, cy + math.sin(a + 0.16) * r),
               (cx + math.cos(a - 0.04) * r, cy + math.sin(a - 0.04) * r)]
        c.put(c.mask(lambda p: p.poly(pts)), (196, 192, 184))
    c.put(c.mask(lambda p: (p.ring(cx, cy, r, 3), p.ring(cx, cy, 30, 2))), STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(cx, cy, 8)), RUST)
    c.put(c.mask(lambda p: (p.rect(cx, cy - 3, cx + 110, cy + 3), p.poly([(cx + 80, cy - 34), (cx + 150, cy - 24), (cx + 150, cy + 24), (cx + 80, cy + 10)]))), (176, 170, 160))


def telegraph_front(c, k):
    """The telegraph office: a small false front, x 1440..1800, its wires
    up to a pole; the porch roof (y 496, x 1460..1780); the east boardwalk
    on to x 2160, the signpost at its end."""
    x0, x1, top, g = 1444, 1796, 300, WALK
    k.ground = g
    false_front(c, k, x0, x1, top, g, SIDING_RED, "telegraph")
    trim=(210,203,174); dark=(81,52,42)
    facade_band(c,x0+12,x1-12,326,trim,dark)
    signboard(c,1530,446,1710,482,dark,trim,"telegraph_sign",accent=None)
    # Porcelain lightning emblem: the electrical service identifies this shop.
    c.put(c.mask(lambda p: p.ellipse(1700,389,28)),dark)
    c.put(c.mask(lambda p: p.ring(1700,389,25,2)),trim)
    c.put(c.mask(lambda p: p.poly([(1706,367),(1687,390),(1699,390),(1694,411),(1714,384),(1702,384)])),(233,190,100))
    shop_window(c,k,1520,360,50,60,"tel_up",trim=trim,lit=.2)
    shop_window(c,k,1700,524,100,60,"tel_low",trim=trim,display=True)
    door_surround(c, 1580, 1620, g, 92)
    c.put(c.mask(box(1584, g - 86, 1616, g)), (70, 80, 90))
    porch(c, k, 1460, 1780, PORCH, g, [1466, 1620, 1774], "telegraph")
    c.put(c.mask(lambda p: (p.rect(1672, g - 56, 1710, g - 52), p.rect(1678, g - 64, 1682, g - 42), p.ellipse(1662, g - 48, 8, 5))), (74, 82, 88), 0.95)
    # The pole and its insulators, the wires off to the west.
    c.put(c.mask(box(1830, 180, 1838, g)), TIMBER)
    c.put(c.mask(box(1806, 196, 1862, 202)), TIMBER)
    for x in (1810, 1826, 1842, 1858):
        c.put(c.mask(lambda p: p.ellipse(x, 192, 2.4, 3)), (120, 170, 160))
    c.put(c.mask(lambda p: [p.line([(x, 192), (1796, 310 + i * 6)], 0.8) for i, x in enumerate((1810, 1826))]), (40, 36, 34))
    post(c, 1402, 502, 623, 6, TIMBER)
    post(c, 1450, 502, g, 6, TIMBER)
    grating(c, 1392, 1456, PORCH)
    for x in (1424, 1456):
        c.put(c.mask(lambda p: p.ellipse(x, 589, 15, 25)), PLANK_DARK)
        c.put(c.mask(lambda p: p.ring(x, 589, 9, 2)), STEEL)
        c.put(c.mask(lambda p: p.ellipse(x, 589, 3, 4)), STEEL_DARK)
    deck_edge(c, 1408, 1472, 560, PLANK_LIGHT)
    boardwalk(c, 1440, 2160, g, RIM)
    boardwalk_ramp(c, 1360, RIM, 1440, g, RIM)
    boardwalk_ramp(c, 2160, g, 2240, RIM, RIM)
    # The signpost: arrows east.
    post(c, 2020, 400, RIM, 6, TIMBER)
    for y in (420, 450):
        c.put(c.mask(lambda p: p.poly([(1960, y), (2066, y), (2080, y + 10), (2066, y + 20), (1960, y + 20)])), PLANK_LIGHT)


# ---------------------------------------------------------------------------
# The Lie-Down Inn
# ---------------------------------------------------------------------------


def inn_room(c, k):
    """The recovery ward and its gallery with guest rooms."""
    g = 512
    k.ground = g
    wall = c.mask(box(16, 32, 1264, g))
    stripes = (np.sin((c.x - 16) * math.tau / 18.0) > 0.3).astype(np.float32)
    c.put(wall, (176, 150, 130))
    c.put(wall * stripes, (156, 126, 110), 0.8)
    c.tone(wall * np.clip((c.y - 32) / (g - 32), 0, 1), -0.2)
    c.put(c.mask(box(16, 360, 1264, 368)), PLANK_DARK)
    planks(c, None, 16, 368, 1264, g, (120, 84, 60), step=6.0, vertical=True, tag="wainscot")
    # Windows with the blinds half down.
    for cx in (520, 940):
        k.window(cx, 150, 90, 110, "rect", lit=0.6, frame=(220, 200, 170), tag=("inn_w", cx))
        c.put(c.mask(box(cx - 45, 150, cx + 45, 200)), (230, 210, 170), 0.9)
    # The desk, a bell on it, the key board behind it.
    c.put(c.mask(box(236, g - 64, 364, g)), (96, 62, 40))
    deck_edge(c, 236, 364, g - 64, (170, 120, 80))
    c.put(c.mask(lambda p: p.ellipse(340, g - 70, 6, 5)), BRASS)
    c.put(c.mask(box(250, 220, 350, 300)), (70, 48, 34))
    c.put(c.mask(lambda p: [p.ellipse(266 + (i % 4) * 22, 240 + (i // 4) * 26, 3) for i in range(12)]), BRASS)
    c.put(c.mask(box(300, 114, 820, 146)), TIMBER)
    c.put(c.mask(box(576, 304, 896, 335)), (76, 58, 50))
    crate(c, 368, 448, 448, g)
    for x in (476, 970, 1120):
        post(c, x, 394, g, 6, TIMBER)
    for x in (616, 856):
        c.put(c.mask(lambda p: p.poly([(x - 13, 397), (x + 9, 397), (x + 20, 472), (x - 8, 472)])), (102, 112, 124))
        c.put(c.mask(lambda p: p.line([(x - 6, 397), (x + 3, 471)], 1.4)), (154, 163, 172))
    # The cots: iron frames, grey blankets, a bucket by each.
    for x in (560, 680, 800, 920):
        c.put(c.mask(box(x - 50, g - 34, x + 50, g - 24)), (190, 196, 204))
        c.put(c.mask(lambda p: (p.rect(x - 50, g - 50, x - 46, g), p.rect(x + 46, g - 40, x + 50, g), p.rect(x - 50, g - 24, x + 50, g - 21))), (60, 60, 64))
        c.put(c.mask(lambda p: p.ellipse(x - 34, g - 38, 12, 6)), (236, 232, 222))
        c.put(c.mask(lambda p: p.poly([(x + 54, g - 16), (x + 68, g - 16), (x + 66, g), (x + 56, g)])), (150, 150, 146))
    # The stair, the gallery rail, and the numbered doors upstairs.
    boardwalk(c, 976, 1088, 448, g)
    boardwalk(c, 464, 1264, 384, 397)
    for x0, x1 in ((484, 946), (1090, 1250)):
        c.put(c.mask(lambda p: [p.rect(x, 360, x + 2, 384) for x in np.arange(x0, x1 - 1, 14)]), TIMBER)
        c.put(c.mask(box(x0, 358, x1, 362)), TIMBER)
    c.put(c.mask(box(686, 352, 790, 357)), PLANK_LIGHT)
    for x in (694, 782):
        post(c, x, 356, 384, 5, TIMBER)
    for x, colour in ((694, (100, 124, 144)), (727, (168, 142, 112)), (760, (128, 88, 72))):
        planks(c, None, x, 340, x + 24, 352, colour, step=4.0, tag=("linen", x))
    for x in (1130, 1200):
        c.put(c.mask(box(x, 290, x + 40, 384)), (90, 62, 44))
        c.put(c.mask(lambda p: p.ellipse(x + 20, 304, 6, 5)), BRASS)
    # An oil lamp on the desk.
    lamp_glow(c, 300, g - 84, 50, 0.35)


# ---------------------------------------------------------------------------
# The Halfway Trestle
# ---------------------------------------------------------------------------

DECK = 640
PLANKS_X0, PLANKS_X1 = 1120, 1280
WEST_HATCH, EAST_HATCH = 544, 1792
HATCH_WIDTH = 64
INSPECTION_WALK = 848


def trestle(c, k):
    """The road deck and inspection walks over the railroad."""
    k.ground = 1536
    floor = 1500
    # The bents: pairs of raking legs with cross ties, every 200.
    for x in np.arange(100, 2400, 200):
        for xa, xb in ((x - 60, x - 20), (x + 60, x + 20)):
            c.put(c.mask(lambda p: p.line([(xa, floor), (xb, DECK + 32)], 10)), scale(TIMBER, 0.95))
        for y in np.arange(DECK + 120, floor, 160):
            f = (y - DECK) / (floor - DECK)
            c.put(c.mask(lambda p: p.rect(x - 24 - 40 * f, y, x + 24 + 40 * f, y + 7)), scale(TIMBER, 0.85))
        x_brace(c, x - 50, x + 50, DECK + 40, floor - 20, scale(TIMBER, 0.75), 3.0)
    # The deck: planks across it, darker where the wagons wore it.
    for x0, x1 in (
        (0, WEST_HATCH),
        (WEST_HATCH + HATCH_WIDTH, PLANKS_X0),
        (PLANKS_X1, EAST_HATCH),
        (EAST_HATCH + HATCH_WIDTH, 2400),
    ):
        c.put(c.mask(box(x0, DECK + 32, x1, DECK + 48)), scale(TIMBER, 0.8))
        planks(c, None, x0, DECK, x1, DECK + 32, PLANK, step=7.0, vertical=True, tag=("deck", x0))
        deck_edge(c, x0, x1, DECK, PLANK_LIGHT)
    for hatch in (WEST_HATCH, EAST_HATCH):
        grating(c, hatch, hatch + HATCH_WIDTH, DECK, rail=False)
        post(c, hatch - 5, DECK - 30, DECK, 6, TIMBER)
        lamp_glow(c, hatch - 5, DECK - 32, 16, 0.3)
    # The service walks hang from the road deck.
    for x0, x1, hangers in (
        (WEST_HATCH - 16, PLANKS_X0 + 16, (535, 704, 896, 1088)),
        (PLANKS_X1 - 16, EAST_HATCH + HATCH_WIDTH + 16, (1306, 1472, 1664, 1862)),
    ):
        for x in hangers:
            girder(c, x, DECK + 44, INSPECTION_WALK, 5)
        c.put(c.mask(box(x0, INSPECTION_WALK + 6, x1, INSPECTION_WALK + 16)), STEEL_DARK)
        grating(c, x0, x1, INSPECTION_WALK)
    # The loose planks: a few boards, sagging, one gone.
    for i, x in enumerate(np.arange(PLANKS_X0, PLANKS_X1, 20)):
        if i == 4:
            continue
        sag = 2 + (i % 3) * 2
        c.put(c.mask(lambda p: p.poly([(x + 1, DECK + sag), (x + 18, DECK + sag + 2), (x + 18, DECK + sag + 12), (x + 1, DECK + sag + 10)])), PLANK_LIGHT if i % 2 else PLANK)
    # The railing, with its gap over the planks.
    for x0, x1 in (
        (0, WEST_HATCH),
        (WEST_HATCH + HATCH_WIDTH, PLANKS_X0 - 20),
        (PLANKS_X1 + 40, EAST_HATCH),
        (EAST_HATCH + HATCH_WIDTH, 2400),
    ):
        c.put(c.mask(lambda p: ([p.rect(x, DECK - 36, x + 4, DECK) for x in np.arange(x0 + 8, x1, 40)], p.rect(x0, DECK - 38, x1, DECK - 34),
                                p.rect(x0, DECK - 20, x1, DECK - 17))), TIMBER)
    # A broken rail end hanging down.
    c.put(c.mask(lambda p: p.line([(PLANKS_X0 - 20, DECK - 36), (PLANKS_X0 + 6, DECK - 6)], 3)), TIMBER)
    # The gulch floor: gravel, the rails along it.
    c.put(c.mask(box(0, floor, 2400, 1536)), (120, 76, 54))
    c.put(c.mask(lambda p: [p.rect(x, floor - 6, x + 16, floor) for x in np.arange(0, 2400, 26)]), (86, 62, 44))
    c.put(c.mask(lambda p: (p.rect(0, floor - 10, 2400, floor - 6), p.rect(0, floor - 2, 2400, floor))), (110, 106, 104))
    # The signal mast: a semaphore arm at stop, its lamp lit.
    c.put(c.mask(box(1996, 400, 2004, DECK)), STEEL_DARK)
    c.put(c.mask(lambda p: p.poly([(2004, 420), (2070, 414), (2070, 428), (2004, 432)])), (190, 40, 36))
    c.put(c.mask(lambda p: p.rect(2050, 414, 2056, 428)), (236, 230, 214))
    lamp_glow(c, 1992, 430, 20, 0.4)


# ---------------------------------------------------------------------------
# Sprocket Row
# ---------------------------------------------------------------------------


def gear(c, x, y, r, teeth, colour):
    pts = []
    for i in range(teeth * 2):
        a = i * math.pi / teeth
        rr = r if i % 2 == 0 else r * 0.8
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    c.put(c.mask(lambda p: p.poly(pts)), colour)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * 0.3)), scale(colour, 0.5))


def sprocket_arch(c, k):
    """The arch over the mechanics' street: two iron posts, a lattice beam
    with a big gear at its middle (the room's label is the name)."""
    g = RIM
    k.ground = g
    for x in (80, 400):
        girder(c, x, 420, g, 12, STEEL_DARK)
    c.put(c.mask(box(70, 416, 410, 432)), STEEL_DARK)
    c.put(c.mask(box(70, 460, 410, 472)), STEEL_DARK)
    x_brace(c, 86, 394, 432, 460, STEEL, 2.0)
    c.put(c.mask(lambda p: [p.rect(x, 420, x + 3, 472) for x in np.arange(102, 386, 44)]), STEEL, 0.65)
    rail_bolts(c, [(x,y) for x in (80,400) for y in (440,560)] + [(x,424) for x in (110,186,294,370)],1.3)
    # The emblem is an actual toothed wheel bolted to a mounting plate.
    c.put(c.mask(box(214,400,308,446)),STEEL_DARK)
    for cx,cy,rad,teeth,col in ((240,410,34,12,BRASS),(286,430,18,8,scale(BRASS,.8))):
        pts=[]
        for j in range(teeth):
            for frac,rr in ((0,rad*.78),(.18,rad),(.62,rad),(.80,rad*.78)):
                a=(j+frac)*math.tau/teeth
                pts.append((cx+rr*math.cos(a),cy+rr*math.sin(a)))
        c.put(c.mask(lambda p: p.poly(pts)),(54,46,35))
        c.put(c.mask(lambda p: p.poly([(cx+(x-cx)*.92,cy+(y-cy)*.92) for x,y in pts])),col)
        c.put(c.mask(lambda p: p.ring(cx,cy,rad*.60,2)),scale(col,.6))
        c.put(c.mask(lambda p: p.ellipse(cx,cy,rad*.21)),STEEL_DARK)
        rail_bolts(c,[(cx+rad*.43*math.cos(a),cy+rad*.43*math.sin(a)) for a in np.linspace(0,math.tau,5,endpoint=False)],1.2)
    # Lamps are bolted to the columns instead of hanging in empty air.
    for x in (80,400): wall_lantern(c,x,490)
    c.put(c.mask(lambda p: [p.rect(x-12,624,x+12,g) for x in (80,400)]),STEEL_DARK)
    rail_bolts(c,[(x+dx,630) for x in (80,400) for dx in (-7,7)],1.8)


def hettie_garage(c, k):
    """An open bay with a hoist beam and a transfer walk to the parts yard."""
    g = RIM
    k.ground = g
    # The back wall of the bay, dark inside, and the frame.
    back = planks(c, None, 500, 236, 1100, g, (70, 54, 44), step=18.0, tag="garage_back")
    c.tone(back * np.clip((c.y - 236) / (g - 236), 0, 1), 0.12)
    siding(c, 490, 230, 540, g, SIDING_GREY, "gar_l")
    siding(c, 1060, 230, 1110, g, SIDING_GREY, "gar_r")
    tin_roof(c, 480, 220, 1120, 240, "garage_roof")
    trim=(181,160,122); dark=(52,46,40)
    for x in (510,1090):
        c.put(c.mask(box(x-11,240,x+11,g)),dark)
        c.put(c.mask(box(x-8,240,x-4,g)),trim)
    for x in (640,976): shop_window(c,k,x,276,104,64,("garage_high",x),trim=trim,lit=.2)
    signboard(c,572,360,988,400,(49,53,54),trim,"garage_sign",accent=None)
    # Workshop's rear wall has tool racks and a spare belt pulley.
    c.put(c.mask(box(548,432,658,545)),(91,76,58))
    c.put(c.mask(lambda p: [p.rect(552,y,654,y+2) for y in range(442,540,18)]),dark,.8)
    c.put(c.mask(lambda p: p.ring(1028,441,26,6)),STEEL_DARK)
    c.put(c.mask(lambda p: [p.line([(1028,441),(1028+22*math.cos(a),441+22*math.sin(a))],3) for a in np.linspace(0,math.tau,6,endpoint=False)]),STEEL)
    # The hoist: its beam on two legs, the trolley, the chain and the engine.
    for x in (690, 950):
        girder(c, x, 512, g, 8, STEEL_DARK)
    c.put(c.mask(box(672, 512, 960, 522)), STEEL)
    deck_edge(c, 672, 960, 512, STEEL_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(800, 528 + i * 6, 2.4, 3.2) for i in range(8)]), STEEL_DARK)
    eng = c.mask(box(770, 576, 830, 616))
    c.put(eng, (80, 84, 88))
    c.put(c.mask(lambda p: [p.rect(x, 572, x + 6, 580) for x in (776, 790, 804, 818)]), (60, 62, 66))
    pipe(c, [(830, 590), (846, 590), (846, 616)], 3, (140, 100, 60))
    # The engine trolley and the walk above it.
    for x in (954, 1014):
        girder(c, x, 582, g - 8, 4)
        c.put(c.mask(lambda p: p.ring(x, g - 6, 6, 2)), STEEL_DARK)
    deck_edge(c, 944, 1024, 576, STEEL_LIGHT)
    for x in (1008, 1176):
        girder(c, x, 502, g, 6)
    grating(c, 992, 1200, 496)
    # The bench, its vice and tools on the wall.
    deck_edge(c, 544, 656, 576, PLANK_LIGHT)
    for x in (550, 650):
        post(c, x, 582, g, 4, TIMBER)
    c.put(c.mask(box(560, 562, 580, 576)), STEEL_DARK)
    c.put(c.mask(lambda p: [p.line([(x, 470), (x + 4, 520)], 3) for x in (560, 580, 600, 620)]), STEEL_LIGHT, 0.9)
    gear(c, 1040, 600, 30, 14, (110, 80, 50))
    c.put(c.mask(box(810,310,830,328)),dark)
    wall_lantern(c,820,340)
    c.put(c.mask(box(786,522,814,534)),STEEL_DARK)
    rail_bolts(c,[(x,527) for x in (791,809)],1.7)
    c.put(c.mask(lambda p: p.ring(800,573,5,2)),STEEL_LIGHT)
    c.put(c.mask(box(766,580,834,587)),STEEL_DARK)
    c.put(c.mask(lambda p: [p.rect(x,590,x+2,610) for x in range(776,830,8)]),STEEL_DARK)
    rail_bolts(c,[(x,612) for x in (776,824)],1.5)


def parts_yard(c, k):
    """A boiler on stands and a bench at each end."""
    g = RIM
    k.ground = g
    for x0, x1 in ((1216, 1312), (1488, 1584)):
        for x in (x0 + 8, x1 - 8):
            girder(c, x, 582, g, 4)
        grating(c, x0, x1, 576, rail=False)
    m = c.mask(box(1312, 528, 1488, 576))
    c.put(m, (90, 96, 100))
    c.tone(m * np.clip((c.y - 548) / 28, -1, 1), -0.3)
    c.put(c.mask(box(1312,528,1488,534)),STEEL_DARK)
    c.put(c.mask(box(1312,568,1488,576)),STEEL_DARK)
    for x in (1328,1380,1458):
        c.put(c.mask(box(x-4,534,x+4,568)),STEEL_DARK)
        c.put(c.mask(box(x-3,534,x-1,568)),STEEL_LIGHT,.7)
        rail_bolts(c,[(x,y) for y in (538,564)],1.1)
    # Inspection port and pressure gauge on the broad face.
    c.put(c.mask(lambda p: p.ellipse(1415,552,12)),STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(1415,552,9)),(219,211,183))
    c.put(c.mask(lambda p: p.line([(1415,552),(1420,547)],1.5)),(77,48,35))
    c.put(c.mask(lambda p: p.ring(1415,552,9,1)),STEEL_LIGHT)
    deck_edge(c,1312,1488,528,STEEL_LIGHT)
    for x in (1328, 1472):
        girder(c, x, 576, g, 8)
        c.put(c.mask(box(x - 10, g - 6, x + 10, g)), STEEL_DARK)
    pipe(c, [(1400, 528), (1400, 500), (1420, 490)], 6, STEEL)
    c.put(c.mask(box(1188, 572, 1272, 580)), PLANK_DARK)
    for x in (1194, 1266):
        post(c, x, 580, g, 4, TIMBER)
    c.put(c.mask(box(1194,566,1270,572)),TIMBER)
    for i in range(4):
        x=1210+i*12
        c.put(c.mask(lambda p: p.line([(x,544),(x+6,572)],3)),STEEL_LIGHT)
        c.put(c.mask(lambda p: p.ring(x,544,4,2)),STEEL_DARK)
    c.put(c.mask(lambda p: p.line([(1330,584),(1470,626)],4)),STEEL_DARK)
    c.put(c.mask(lambda p: p.line([(1470,584),(1330,626)],4)),STEEL_DARK)
    pipe(c,[(1458,576),(1458,601),(1440,601)],3,STEEL)
    c.put(c.mask(lambda p: p.ring(1440,601,6,2)),RUST)
    cargo_crate(c, 1502, 592, 1562, g, PLANK_LIGHT, stencil=False)
    for x, y, r in ((1180, 620, 18), (1530, 616, 22), (1555, 628, 12)):
        gear(c, x, y, r, 10, RUST)


def rolling_gate(c, k):
    """The workshops' rolling gate across the street's end, shut, in a frame
    of girders; a lamp over it."""
    g = RIM
    k.ground = g
    for x in (1660, 1974):
        girder(c, x, 330, g, 14, STEEL_DARK)
    c.put(c.mask(box(1650, 320, 1984, 340)), STEEL_DARK)
    gate = c.mask(box(1668, 340, 1966, g))
    tin_roof(c, 1668, 340, 1966, g, "rolling_gate", (120, 116, 108))
    c.put(c.mask(lambda p: [p.rect(1668, y, 1966, y + 2) for y in np.arange(352, g, 14)]), (90, 86, 80), 0.8)
    c.put(c.mask(box(1668, g - 40, 1966, g - 20)) * gate, HAZARD, 0.6)
    c.put(c.mask(lambda p: [p.poly([(x, g - 40), (x + 10, g - 40), (x + 30, g - 20), (x + 20, g - 20)]) for x in np.arange(1668, 1960, 30)]), (30, 30, 30), 0.7)
    lamp_glow(c, 1817, 350, 30, 0.35)


# ---------------------------------------------------------------------------
# The Number 9 freight
# ---------------------------------------------------------------------------

UNDER, RAIL = 672, 720


def track(c, w):
    """The rails and ties under the train at speed: the ties smeared into a
    blur, the rails bright."""
    c.put(c.mask(box(0, RAIL, w, RAIL + 32)), (110, 84, 64))
    rng = c.rand("ties", w)
    c.put(c.mask(lambda p: [p.rect(x, RAIL + 4, x + rng.uniform(40, 90), RAIL + 12) for x in np.arange(0, w, 70)], blur=2.0), (70, 50, 38), 0.8)
    c.put(c.mask(box(0, RAIL - 2, w, RAIL + 4)), (150, 146, 142))
    c.put(c.mask(box(0, RAIL - 2, w, RAIL - 1)), (220, 216, 210))
    c.put(c.mask(lambda p: [p.ellipse(rng.uniform(0, w), RAIL + 20, rng.uniform(6, 20), 3) for _ in range(int(w / 30))], blur=3.0), (150, 120, 96), 0.6)


def freight_gangway(c, x0, x1):
    """A steel bridge plate between two car decks, at the walk line."""
    c.put(c.mask(box(x0, 614, x1, 624)), RAIL_INK)
    grating(c, x0, x1, 608, rail=False)
    c.put(c.mask(box(x0, 619, x1, 622)), RAIL_IRON)
    rail_bolts(c, [(x, 619) for x in np.arange(x0 + 5, x1, 10)], 1.1)


def freight_crate(c, x0, y0, x1, y1, colour=PLANK):
    """Slatted freight crate with diagonal board bracing and iron corners."""
    planks(c, None, x0, y0, x1, y1, colour, step=9, tag=("freight crate", x0, y0))
    border = scale(colour, 0.70)
    c.put(c.mask(lambda p: (p.rect(x0, y0, x1, y0 + 4), p.rect(x0, y1 - 4, x1, y1),
                            p.rect(x0, y0, x0 + 4, y1), p.rect(x1 - 4, y0, x1, y1),
                            p.line([(x0 + 3, y1 - 3), (x1 - 3, y0 + 3)], 4))), border)
    c.put(c.mask(lambda p: p.line([(x0 + 6, y1 - 4), (x1 - 4, y0 + 6)], 1.1)), mix(colour, RAIL_CREAM, 0.3))
    rail_bolts(c, [(x, y) for x in (x0 + 3, x1 - 3) for y in (y0 + 4, y1 - 4)], 1.1)
    deck_edge(c, x0, x1, y0, mix(colour, RAIL_CREAM, 0.3))


def caboose(c, k):
    """Brakeman's red caboose, with the existing cupola and roof walks."""
    k.ground = RAIL
    colour = (150, 46, 38)
    car_body(c, 32, 480, 512, colour, "caboose")
    c.put(c.mask(box(32, 512, 480, 523)), (72, 38, 32))
    deck_edge(c, 32, 480, 512, (201, 135, 111))
    # Three trimmed, inset windows and a narrow band of gold paint.
    for cx in (110, 250, 400):
        c.put(c.mask(box(cx - 23, 544, cx + 23, 594)), (64, 38, 32))
        k.window(cx, 548, 36, 40, "rect", lit=0.5, frame=RAIL_CREAM, tag=("cab_w", cx))
        c.put(c.mask(box(cx - 24, 590, cx + 24, 594)), (190, 141, 99))
    c.put(c.mask(box(40, 602, 472, 604)), (194, 149, 91), 0.85)
    planks(c, None, 160, 448, 300, 512, colour, step=10, vertical=True, tag="cupola")
    c.put(c.mask(box(152, 444, 308, 452)), (60, 30, 26))
    c.put(c.mask(box(160, 506, 300, 512)), (77, 42, 34))
    deck_edge(c, 160, 300, 448, (210, 140, 120))
    for cx in (195, 265):
        k.window(cx, 466, 30, 26, "rect", lit=0.6, frame=RAIL_CREAM, tag=("cupola_w", cx))
    ladder_rungs(c, 18, 520, UNDER, width=14)
    # Caged rear marker lamp and handrail.
    c.put(c.mask(box(30, 524, 43, 542)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(36, 531, 4.5, 6)), (205, 56, 35))
    c.put(c.mask(lambda p: p.line([(32, 524), (40, 524), (40, 542)], 1.5)), RAIL_EDGE)
    c.light(c.mask(lambda p: p.ellipse(36, 531, 13, 12), blur=5), (255, 94, 51), 0.3)
    c.put(c.mask(lambda p: p.line([(461, 539), (461, 604)], 3.0)), RAIL_EDGE)
    wheels(c, 32, 480, tag="caboose")
    car_lettering(c, 330, 630, "N9-00")
    freight_gangway(c, 480, 544)


def box_car(x0, x1, top, colour, tag):
    def draw(c, k):
        k.ground = RAIL
        car_body(c, x0, x1, top, colour, tag)
        mid = (x0 + x1) / 2
        sliding_door(c, mid - 50, mid + 50, top + 20, UNDER - 10, colour)
        ladder_rungs(c, x0 + 6, top, UNDER)
        ladder_rungs(c, x1 - 18, top, UNDER)
        car_lettering(c, x0 + 40, top + 30, "N9-04")
        c.put(c.mask(box(x0 + 40, top + 47, x0 + 95, top + 49)), RAIL_CREAM, 0.6)
        c.put(c.mask(lambda p: [p.rect(x, top + 6, x + 2, top + 10) for x in np.arange(x0 + 20, x1 - 20, 40)]), scale(colour, 0.5), 0.7)
        wheels(c, x0, x1, tag=tag)
    return draw


def loading_car(x0, x1, gangway_end, colour, tag, roof=480, load="crates"):
    """A box car with an open passage between its roof and deck."""
    def draw(c, k):
        k.ground = RAIL
        ceiling = roof + 16
        car_body(c, x0, x1, roof, colour, tag)
        back = planks(c, None, x0, ceiling, x1, 608, scale(colour, 0.48), step=12.0, vertical=True, tag=(tag, "back"))
        c.tone(back * np.clip((c.y - ceiling) / (608 - ceiling), 0, 1), 0.2)
        for x in (x0 + 4, x0 + 128, x1 - 128, x1 - 4):
            post(c, x, ceiling, 608, 5, scale(colour, 0.65))
        c.put(c.mask(box(x0, ceiling, x1, ceiling + 7)), scale(colour, 0.32))
        # Inside framing and lower kick plates: keep the traversable cutaway.
        c.put(c.mask(box(x0, 595, x1, 608)), scale(colour, 0.40))
        c.put(c.mask(lambda p: [p.line([(x, ceiling + 7), (x + side * 17, ceiling + 25)], 3.0)
                                for x, side in ((x0 + 4, 1), (x0 + 128, 1), (x1 - 128, -1), (x1 - 4, -1))]), scale(colour, 0.63))
        c.put(c.mask(box(x0 + 5, ceiling + 7, x1 - 5, ceiling + 9)), mix(colour, RAIL_CREAM, 0.13))
        if load == "wheels":
            for offset, radius in ((90, 24), (146, 16), (340, 31), (390, 20)):
                x, y = x0 + offset, 602 - radius
                gear(c, x, y, radius, 12, scale(STEEL, 0.75))
                c.put(c.mask(lambda p: p.ring(x, y, radius * 0.68, 1.8)), RAIL_EDGE, 0.65)
                rail_bolts(c, [(x + radius * 0.46 * math.cos(a), y + radius * 0.46 * math.sin(a))
                               for a in np.linspace(0, math.tau, 5, endpoint=False)], 1.1)
        elif load == "ore":
            for offset, width, height in ((52, 46, 36), (100, 42, 31), (312, 64, 42), (372, 45, 32)):
                x = x0 + offset
                top = 608 - height
                mid = x + width * 0.46
                sack = c.mask(lambda p: p.poly([(x + 5, 608), (x, 602), (x + 3, 590), (mid - 8, top + 7),
                                                (mid - 9, top), (mid + 9, top), (mid + 7, top + 7),
                                                (x + width - 3, 589), (x + width, 602), (x + width - 5, 608)]))
                c.put(sack, (137, 116, 83))
                c.tone(sack * np.clip((c.x - mid) / width, -1, 1), -0.3)
                c.put(c.mask(lambda p: p.line([(mid - 8, top + 7), (mid + 7, top + 7)], 2)), PLANK_DARK)
                c.put(c.mask(lambda p: p.line([(x + 6, 600), (x + 11, 604), (x + width - 10, 604)], 1.4)), (106, 86, 61))
                c.put(c.mask(lambda p: p.line([(x + 10, 589), (x + 16, 580)], 1.2)), (172, 149, 107))
        else:
            for left, right, top in ((40, 110, 563), (112, 168, 578), (340, 420, 556)):
                freight_crate(c, x0 + left, top, x0 + right, 608, scale(PLANK, 0.78))
        for x in (x0 + 205, x1 - 205):
            c.put(c.mask(box(x - 7, ceiling + 6, x + 7, ceiling + 18)), RAIL_INK)
            lamp_glow(c, x, ceiling + 13, 26, 0.2)
            c.put(c.mask(lambda p: p.line([(x - 7, ceiling + 7), (x + 7, ceiling + 7)], 1.4)), RAIL_EDGE)
        deck_edge(c, x0, x1, 608, PLANK_LIGHT)
        car_lettering(c, x0 + 36, 626, "N9-0" + tag[-1])
        c.put(c.mask(box(x0 + 36, 641, x0 + 84, 643)), RAIL_CREAM, 0.5)
        # The gangway ladder is tied to the end of the roof and to the
        # deck by short mounting brackets. Keep its climbable span visible.
        lx = (x1 + gangway_end) / 2 - 8
        for yy in (roof + 10, 602):
            c.put(c.mask(box(x1 - 5, yy, lx + 16, yy + 3)), RAIL_INK)
            c.put(c.mask(box(x1 - 5, yy, lx + 16, yy + 1)), RAIL_EDGE)
        ladder_rungs(c, lx, roof, 608, width=16)
        wheels(c, x0, x1, tag=tag)
        freight_gangway(c, x1, gangway_end)
    return draw


def flat_car(x0, x1, stacks, tag, open_west=False, open_east=False):
    """Flatcar deck and riveted chassis, continuous across room boundaries."""
    def draw(c, k):
        k.ground = RAIL
        # Deck stays at y=608. The large collision block below is rendered as
        # the steel side sill of the wagon, not a wall of wooden boards.
        planks(c, None, x0, 608, x1, 626, PLANK_DARK, step=11, vertical=True, tag=tag)
        deck_edge(c, x0, x1, 608, PLANK_LIGHT)
        c.put(c.mask(box(x0, 626, x1, UNDER)), RAIL_INK)
        c.put(c.mask(box(x0, 630, x1, UNDER - 5)), (67, 61, 57))
        c.put(c.mask(box(x0, 626, x1, 629)), (151, 134, 107))
        c.put(c.mask(box(x0, UNDER - 5, x1, UNDER - 3)), (112, 102, 90))
        # Repeat braces from the room's common 40-unit grid (both room widths
        # are multiples of 40), so the seam doesn't produce a partial joint.
        xs = np.arange(math.ceil(x0 / 40) * 40, x1, 40)
        c.put(c.mask(lambda p: [p.line([(x, 632), (min(x + 20, x1), 663)], 3.6) for x in xs]), (101, 91, 78))
        rail_bolts(c, [(x + 4, y) for x in xs if x + 4 < x1 for y in (633, 663)], 1.2)
        for sx0, sx1, top in stacks:
            for y in np.arange(top, 608, 64):
                freight_crate(c, sx0, y, sx1, min(y + 64, 608), PLANK if (y // 64) % 2 else PLANK_LIGHT)
            # Two diagonal canvas straps and metal anchor points.
            for off in (6, 14):
                c.put(c.mask(lambda p: p.line([(sx0 + off, top + 4), (sx1 - 7 - off, 603)], 2.0)), (170, 146, 102))
            rail_bolts(c, [(sx0 + 6, 618), (sx1 - 6, 618)], 1.7)
        # These are long heavy-duty flatcars spanning two rooms. Preserve
        # the original truck positions, including the intermediate truck.
        first_segment = not tag.endswith("e")
        if not open_west:
            c.put(c.mask(box(x0, 596, x0 + 6, 608)), RAIL_IRON)
        if not open_east:
            c.put(c.mask(box(x1 - 6, 596, x1, 608)), RAIL_IRON)
        if first_segment:
            car_lettering(c, x0 + 140, 641, "N9-0" + ("5" if tag == "flat1" else "6"))
        if first_segment:
            # The intermediate truck is visible in this room; no coupler at
            # the room seam. The far end has its own truck and coupler.
            wheels(c, x0, x1, tag=tag, west=True, east=False)
            rail_truck(c, x1 - 70)
        else:
            wheels(c, x0, x1, tag=tag, west=False, east=True)
    return draw


def loose_crate(c, k):
    """A crate loose on a flat car (a moving platform's picture, 64 x 64)."""
    cargo_crate(c, 0, 0, 64, 64, PLANK_LIGHT)
    c.put(c.mask(lambda p: (p.line([(4, 4), (60, 60)], 3), p.line([(60, 4), (4, 60)], 3))), PLANK_DARK)


def tank_car(c, k):
    """The tank car: a black tank (top y 560, x 424..904) on its frame, the
    dome (y 512, x 620..700) with its hatch, a walkway along its side."""
    k.ground = RAIL
    x0, x1, top = 424, 904, 560
    m = c.mask(lambda p: (p.rect(x0 + 20, top, x1 - 20, UNDER - 10), p.ellipse(x0 + 20, (top + UNDER - 10) / 2, 24, (UNDER - 10 - top) / 2),
                          p.ellipse(x1 - 20, (top + UNDER - 10) / 2, 24, (UNDER - 10 - top) / 2)))
    c.put(m, TANK_BLACK)
    c.tone(m * np.clip((c.y - (top + 50)) / 56, -1, 1), -0.35)
    c.light(m * np.clip(1 - np.abs(c.y - (top + 18)) / 10, 0, 1), (200, 200, 210), 0.3)
    for x in (x0 + 120, x1 - 120):
        c.put(m * c.mask(box(x - 5, top, x + 5, UNDER - 10)), RAIL_INK)
        c.put(m * c.mask(box(x - 3, top, x - 1, UNDER - 10)), RAIL_EDGE, 0.65)
        rail_bolts(c, [(x, yy) for yy in (top + 11, top + 40, top + 78)], 1.3)
    # Weld seam and end rings follow the existing rounded tank.
    c.put(m * c.mask(lambda p: [p.rect(x, top, x + 1.5, UNDER - 10) for x in (x0 + 24, x1 - 25)]), (135, 129, 122), 0.45)
    dome = c.mask(lambda p: (p.rect(620, 512, 700, top + 4), p.ellipse(660, 512, 40, 6)))
    c.put(dome, (58, 56, 58))
    deck_edge(c, 620, 700, 512, (150, 150, 156))
    deck_edge(c, x0 + 20, x1 - 20, top, (120, 120, 126))
    c.put(c.mask(box(x0, UNDER - 14, x1, UNDER)), (34, 32, 34))
    # Bolted manway cover, access ladder, pipe valve and railway markings.
    c.put(c.mask(box(620, 512, 700, 520)), RAIL_INK)
    deck_edge(c, 620, 700, 512, RAIL_EDGE)
    rail_bolts(c, [(x, 523) for x in (627, 643, 660, 677, 693)], 1.3)
    c.put(c.mask(box(640, 537, 680, 542)), RAIL_INK)
    c.put(c.mask(lambda p: p.ring(660, 540, 9, 2)), (173, 130, 65))
    c.put(c.mask(lambda p: p.line([(653, 540), (667, 540)], 1.8)), RAIL_EDGE)
    ladder_rungs(c, 711, top + 4, UNDER - 12, width=18)
    c.put(c.mask(lambda p: p.line([(x0 + 50, top + 84), (x1 - 50, top + 84)], 2.8)), RAIL_EDGE)
    for x in range(x0 + 60, x1 - 40, 80):
        c.put(c.mask(box(x, top + 78, x + 2, top + 90)), RAIL_IRON)
    rail_stencil(c, x0 + 170, top + 30, "N9-07", 17)
    c.put(c.mask(lambda p: p.poly([(x0 + 173, top + 57), (x0 + 184, top + 68), (x0 + 173, top + 79), (x0 + 162, top + 68)])), (198, 151, 69))
    c.put(c.mask(lambda p: p.line([(x0 + 173, top + 61), (x0 + 173, top + 69)], 2.0)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(x0 + 173, top + 73, 1.3)), RAIL_INK)
    rail_sill(c, x0, x1, UNDER - 14)
    wheels(c, x0, x1, tag="tank")


def ore_car(c, k):
    """Cutaway ore gondola. Keep the 624 bed and 560 end-wall walks."""
    k.ground = RAIL
    x0, x1 = 960, 1456
    bed = 624
    # Distinct angular mineral fragments rather than a pile of round blobs.
    rng = c.rand("ore")
    rocks = []
    for i in range(26):
        x = x0 + 43 + i * 16.1 + rng.uniform(-5, 5)
        y = bed - rng.uniform(6, 18)
        r = rng.uniform(10, 19)
        h = rng.uniform(8, 19)
        pts = [(x - r, bed), (x - r, y), (x - r * 0.3, y - h),
               (x + r * 0.5, y - h * 0.65), (x + r, y + 1), (x + r * 0.75, bed)]
        rocks.append((pts, rng.choice([(98, 90, 88), (116, 105, 98), (72, 72, 78), (86, 80, 86)])))
    for pts, colour in rocks:
        c.put(c.mask(lambda p: p.poly(pts)), RAIL_INK)
        x = (pts[0][0] + pts[4][0]) / 2
        c.put(c.mask(lambda p: p.poly([(px * 0.94 + x * 0.06, py * 0.95 + bed * 0.05) for px, py in pts])), colour)
        c.put(c.mask(lambda p: p.poly([pts[1], pts[2], pts[3], (x, pts[1][1] + 3)])), mix(colour, (199, 174, 127), 0.27))
        if rng.random() < 0.37:
            c.put(c.mask(lambda p: p.poly([(x - 4, pts[2][1] + 6), (x + 1, pts[2][1] + 3), (x + 5, pts[2][1] + 7), (x + 2, pts[2][1] + 10)])), (205, 173, 100))
    # Steel near wall and end posts are exactly aligned to the solids.
    m = c.mask(lambda p: (p.rect(x0, bed, x1, UNDER), p.rect(x0, 560, x0 + 32, bed), p.rect(x1 - 32, 560, x1, bed)))
    c.put(m, ORE_GREY)
    c.tone(m * (c.noise("ore car", 8, 2, 3) - 0.5), 0.20)
    for x in (x0 + 4, x1 - 12):
        c.put(c.mask(box(x, 565, x + 7, UNDER - 14)), RAIL_IRON)
        c.put(c.mask(box(x, 565, x + 1.5, UNDER - 14)), RAIL_EDGE)
    xs = list(np.arange(x0 + 49, x1 - 37, 54))
    c.put(c.mask(lambda p: [p.rect(x, bed + 6, x + 5, UNDER - 11) for x in xs]), RAIL_IRON)
    c.put(c.mask(lambda p: [p.rect(x, bed + 6, x + 1.3, UNDER - 11) for x in xs]), RAIL_EDGE)
    rail_bolts(c, [(x + 2, bed + 12) for x in xs], 1.4)
    deck_edge(c, x0, x0 + 32, 560, STEEL_LIGHT)
    deck_edge(c, x1 - 32, x1, 560, STEEL_LIGHT)
    deck_edge(c, x0 + 32, x1 - 32, bed, scale(STEEL_LIGHT, 0.85))
    rail_stencil(c, x0 + 80, bed + 13, "N9-08", 10)
    rail_sill(c, x0, x1, UNDER - 14)
    wheels(c, x0, x1, tag="ore")
    freight_gangway(c, 1456, 1504)


def rustler(c, k):
    """The Rustler, with an open footplate below the cab roof."""
    k.ground = RAIL
    # The tender.
    t = c.mask(box(896, 528, 1312, UNDER))
    c.put(t, RUSTLER_BLACK)
    c.put(c.mask(lambda p: [p.rect(x, 528, x + 3, UNDER) for x in np.arange(930, 1312, 60)]), (60, 58, 62))
    c.put(c.mask(box(896, 600, 1312, 612)), RUSTLER_RED)
    c.put(c.mask(box(896, 600, 1312, 602)), (210, 113, 80))
    rail_bolts(c, [(x, y) for x in range(915, 1305, 38) for y in (541, 589, 628)], 1.7)
    rail_stencil(c, 1076, 558, "R", 26, (229, 196, 119))
    rail_sill(c, 896, 1312, UNDER - 18)
    deck_edge(c, 896, 1312, 528, (110, 106, 110))
    rng = c.rand("rustler coal")
    coal = [[(x - 13, 528), (x - 9, 521), (x + 2, 517 - rng.uniform(0, 5)),
             (x + 12, 521), (x + 14, 528)] for x in range(920, 1170, 22)]
    c.put(c.mask(lambda p: [p.poly(pts) for pts in coal]), (36, 33, 37))
    c.put(c.mask(lambda p: [p.line(pts[1:4], 1.7) for pts in coal]), (81, 74, 72))
    c.put(c.mask(box(1184, 480, 1296, 528)), (70, 68, 74))
    deck_edge(c, 1184, 1296, 480, (140, 136, 140))
    # The grapple arms: two jointed booms reaching back over the train.
    for base_x, reach in ((960, 180), (1060, 240)):
        pts = [(base_x, 528), (base_x - 40, 420), (base_x - reach, 450), (base_x - reach - 20, 500)]
        c.put(c.mask(lambda p: p.line(pts, 12)), RAIL_INK)
        c.put(c.mask(lambda p: p.line(pts, 8)), (87, 82, 80))
        c.put(c.mask(lambda p: p.line(pts, 2.4)), (160, 149, 135))
        for x, y in pts[:-1]:
            c.put(c.mask(lambda p: p.ellipse(x, y, 8)), RAIL_INK)
            c.put(c.mask(lambda p: p.ellipse(x, y, 5.5)), RAIL_IRON)
            rail_bolts(c, [(x, y)], 2.0)
        # Hydraulic cylinder on the lower arm, with fixed endpoints.
        bx, by = pts[0]
        ex, ey = pts[1]
        c.put(c.mask(lambda p: p.line([(bx + 11, by - 12), (ex + 13, ey + 25)], 5)), RAIL_EDGE)
        hx, hy = pts[-1]
        c.put(c.mask(lambda p: p.line([(hx, hy), (hx, hy + 22), (hx - 6, hy + 30), (hx - 14, hy + 26), (hx - 14, hy + 18)], 4)), STEEL_LIGHT)
    # The firebox and controls behind the footplate.
    c.put(c.mask(box(1312, 432, 1552, UNDER)), RUSTLER_BLACK)
    c.put(c.mask(lambda p: p.poly([(1312, 448), (1552, 448), (1552, 512), (1504, 528), (1312, 528)])), (64, 56, 58))
    c.put(c.mask(box(1312, 432, 1552, 448)), (60, 56, 60))
    deck_edge(c, 1312, 1552, 432, (140, 136, 140))
    for x in (1320, 1538):
        girder(c, x, 448, 520, 6)
    c.put(c.mask(box(1352, 482, 1410, 527)), (46, 34, 34))
    c.put(c.mask(lambda p: p.ellipse(1381, 507, 17, 13)), (168, 69, 34))
    c.put(c.mask(lambda p: p.ellipse(1381, 509, 10, 8)), (255, 149, 58))
    c.light(c.mask(lambda p: p.ellipse(1381, 499, 48, 28), blur=14), SLAG_GLOW, 0.35)
    for x in (1450, 1474, 1498):
        c.put(c.mask(lambda p: p.ellipse(x, 466, 6)), BRASS)
        c.put(c.mask(lambda p: p.ellipse(x, 466, 3)), (204, 185, 145))
    pipe(c, [(1450, 474), (1450, 502), (1498, 502), (1498, 474)], 2, BRASS)
    deck_edge(c, 1312, 1504, 528, STEEL_LIGHT)
    c.put(c.mask(lambda p: p.line([(1504, 528), (1552, 512)], 2)), STEEL_LIGHT)
    c.put(c.mask(box(1312, 600, 1552, 612)), RUSTLER_RED)
    c.put(c.mask(box(1312, 600, 1552, 602)), (210, 113, 80))
    rail_sill(c, 1312, 1552, UNDER - 18)
    c.put(c.mask(box(1328, 544, 1536, 582)), (47, 43, 46))
    c.put(c.mask(box(1331, 547, 1533, 549)), RAIL_EDGE, 0.6)
    rail_bolts(c, [(x, y) for x in (1336, 1528) for y in (552, 574)], 1.4)
    # Rustler's cab nameplate uses an original angular diamond badge.
    c.put(c.mask(lambda p: p.poly([(1411, 563), (1431, 549), (1451, 563), (1431, 577)])), (177, 129, 58))
    c.put(c.mask(lambda p: p.poly([(1415, 563), (1431, 552), (1447, 563), (1431, 574)])), RUSTLER_BLACK)
    rail_stencil(c, 1427, 558, "R", 10, RAIL_CREAM)
    for x in (1560, 1608):
        girder(c, x, 470, 512, 5)
    grating(c, 1552, 1616, 464, rail=False)
    # The boiler, its bands, the domes and the stack.
    b = c.mask(box(1552, 512, 2160, UNDER - 20))
    c.put(b, (44, 42, 46))
    c.tone(b * np.clip((c.y - 560) / 50, -1, 1), -0.3)
    c.light(b * np.clip(1 - np.abs(c.y - 526) / 8, 0, 1), (200, 200, 210), 0.3)
    # Clamped boiler bands with paired edge strips and bolt heads.
    for x in np.arange(1600, 2160, 110):
        c.put(c.mask(box(x - 2, 512, x + 9, UNDER - 20)), (96, 65, 37))
        c.put(c.mask(box(x, 512, x + 7, UNDER - 20)), BRASS)
        c.put(c.mask(box(x + 1, 512, x + 2.5, UNDER - 20)), (245, 211, 143), 0.72)
        rail_bolts(c, [(x + 4, yy) for yy in (523, 586, 638)], 1.3)
    c.put(c.mask(lambda p: p.line([(1570, 589), (2098, 589)], 3.0)), (151, 116, 63))
    c.put(c.mask(lambda p: [p.rect(x, 584, x + 3, 595) for x in np.arange(1580, 2080, 75)]), (92, 80, 66))
    rail_sill(c, 1552, 2160, UNDER - 20)
    deck_edge(c, 1552, 2160, 512, (130, 128, 134))
    for x0, x1, top in ((1700, 1780, 464), (1880, 1940, 472)):
        c.put(c.mask(lambda p: (p.rect(x0, top + 6, x1, 512), p.ellipse((x0 + x1) / 2, top + 6, (x1 - x0) / 2, 8))), BRASS)
        deck_edge(c, x0, x1, top, (240, 210, 140))
    c.put(c.mask(lambda p: (p.rect(2040, 392, 2100, 512), p.rect(2030, 384, 2110, 400))), (40, 38, 42))
    c.put(c.mask(box(2047, 400, 2051, 510)), (111, 105, 104))
    c.put(c.mask(box(2036, 397, 2104, 402)), RAIL_IRON)
    c.put(c.mask(box(2033, 499, 2107, 511)), (85, 75, 67))
    rail_bolts(c, [(x, 506) for x in (2040, 2058, 2082, 2100)], 1.6)
    deck_edge(c, 2030, 2110, 384, (110, 108, 112))
    smoke = c.mask(lambda p: [p.ellipse(2070 - i * 70, 360 - i * 10 - (i % 2) * 8, 30 + i * 10, 18 + i * 5) for i in range(10)], blur=6)
    c.put(smoke * np.clip((c.x - 1320) / 480.0, 0, 1), (90, 86, 86), 0.7)
    # The smokebox front: a headlamp like an eye, a bandana of red paint.
    c.put(c.mask(box(2100, 512, 2160, UNDER - 20)), (30, 30, 34))
    c.put(c.mask(lambda p: p.poly([(2060, 530), (2160, 530), (2160, 556), (2110, 548), (2060, 552)])), RUSTLER_RED)
    c.put(c.mask(lambda p: p.ellipse(2150, 500, 16, 14)), (60, 56, 50))
    c.put(c.mask(lambda p: p.ellipse(2156, 500, 9, 9)), (255, 230, 150))
    c.light(c.mask(lambda p: p.poly([(2160, 494), (2400, 450), (2400, 560), (2160, 506)]), blur=10), (255, 236, 170), 0.35)
    # Spoked drivers, crank pins, and a connecting rod. All reach the same rail.
    for cx in (1640, 1800, 1960):
        rail_wheel(c, cx, RAIL, r=34, colour=RUSTLER_RED, spokes=8)
        c.put(c.mask(lambda p: p.ring(cx, RAIL - 34, 27, 2)), (130, 61, 48))
    c.put(c.mask(lambda p: p.line([(1640, RAIL - 46), (1960, RAIL - 46)], 10)), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(1640, RAIL - 46), (1960, RAIL - 46)], 6)), STEEL_LIGHT)
    for cx in (1640, 1800, 1960):
        c.put(c.mask(lambda p: p.ellipse(cx, RAIL - 46, 6)), RAIL_INK)
        c.put(c.mask(lambda p: p.ellipse(cx, RAIL - 46, 3.7)), RAIL_EDGE)
    # Visible piston/crosshead links the boiler to the first crank pin.
    c.put(c.mask(box(1988, 646, 2106, 670)), RAIL_INK)
    c.put(c.mask(box(1993, 650, 2102, 664)), RAIL_IRON)
    c.put(c.mask(lambda p: p.line([(1960, RAIL - 46), (2018, 657), (2088, 657)], 5.5)), STEEL_LIGHT)
    rail_bolts(c, [(2018, 657), (2088, 657)], 3.0)
    for cx in (1000, 1220):
        rail_truck(c, cx)


    # The pilot beam and the cowcatcher's teeth.
    c.put(c.mask(box(2160, 608, 2390, UNDER)), RUSTLER_RED)
    deck_edge(c, 2160, 2390, 608, (210, 120, 110))
    c.put(c.mask(box(2172, 624, 2378, 650)), RAIL_INK)
    c.put(c.mask(box(2175, 627, 2375, 647)), (139, 48, 40))
    rail_bolts(c, [(x, y) for x in range(2184, 2376, 24) for y in (630, 644)], 1.7)
    c.put(c.mask(lambda p: [p.poly([(x, UNDER), (x + 14, UNDER), (x + 26 + (x - 2160) * 0.2, RAIL - 2), (x + 12 + (x - 2160) * 0.2, RAIL - 2)]) for x in np.arange(2170, 2380, 22)]), (210, 206, 196))
    c.put(c.mask(box(2380, 616, 2400, 640)), STEEL_DARK)


# ---------------------------------------------------------------------------
# Clinker Flats
# ---------------------------------------------------------------------------

LOW, HIGH = 1408, 640


def yard_tracks(c, k):
    """The yard's ground: two tracks with a switch stand, a string of ore cars
    parked on the far one (under the tipple road), a buffer stop; the dock
    (top y 1376, x 0..448) of planks."""
    k.ground = LOW
    for y in (LOW - 4, LOW - 30):
        c.put(c.mask(lambda p: [p.rect(x, y - 2, x + 16, y + 4) for x in np.arange(448, 2400, 24)]), (70, 56, 46))
        c.put(c.mask(box(448, y - 4, 2400, y - 1)), (130, 126, 122))
    for x0 in (900, 1180, 1460):
        m = c.mask(lambda p: p.poly([(x0, LOW - 130), (x0 + 240, LOW - 130), (x0 + 220, LOW - 60), (x0 + 20, LOW - 60)]))
        c.put(m, scale(ORE_GREY, 0.75))
        c.tone(m * (c.noise(("parked", x0), 6, 2, 2) - 0.5), 0.3)
        for dx in (50, 190):
            c.put(c.mask(lambda p: p.ellipse(x0 + dx, LOW - 46, 14)), (40, 38, 40))
    c.put(c.mask(box(2300, LOW - 70, 2330, LOW - 30)), (170, 40, 36))
    post(c, 720, LOW - 90, LOW, 4, STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(720, LOW - 92, 10, 6)), (220, 180, 60))
    planks(c, None, 0, 1376, 448, LOW, PLANK_DARK, step=7.0, vertical=True, tag="dock")
    deck_edge(c, 0, 448, 1376, PLANK_LIGHT)
    for x, y in ((200, 1376), (260, 1376)):
        cargo_crate(c, x, y - 40, x + 40, y, PLANK)


def tipple_road(c, k):
    """The tipple road, its inspection landing, and the upper loading chute."""
    k.ground = LOW
    for x0, y0, x1, y1 in ((496, LOW, 1424, 1024), (1456, 1024, 2384, HIGH)):
        slope = (y1 - y0) / (x1 - x0)
        for x in np.arange(x0 + 120, x1, 160):
            y = y0 + (x - x0) * slope
            post(c, x, y + 10, LOW, 8, scale(TIMBER, 0.9))
            if LOW - y > 160:
                x_brace(c, x - 70, x + 10, y + 30, LOW - 10, scale(TIMBER, 0.75), 2.4)
        c.put(c.mask(lambda p: p.poly([(x0, y0), (x1, y1), (x1, y1 + 16), (x0, y0 + 16)])), PLANK)
        c.put(c.mask(lambda p: p.line([(x0, y0), (x1, y1)], 2.4)), PLANK_LIGHT)
        c.put(c.mask(lambda p: [p.rect(x, y0 + (x - x0) * slope - 26, x + 3, y0 + (x - x0) * slope)
                                for x in np.arange(x0 + 20, x1, 60)]), TIMBER)
        c.put(c.mask(lambda p: p.line([(x0, y0 - 24), (x1, y1 - 24)], 2.0)), TIMBER)
    # The ladder stands in the gap between the parked ore cars.
    for x in (1416, 1464):
        girder(c, x, 1024, LOW, 7)
    for y in (1060, 1220):
        x_brace(c, 1416, 1464, y, y + 135, STEEL_DARK, 2.8)
    c.put(c.mask(lambda p: p.line([(1576, 978), (1586, 1098)], 5)), STEEL_DARK)
    grating(c, 1424, 1456, 1024, rail=False)
    grating(c, 1456, 1600, 1088)
    for x, y in ((1416, 1374), (1464, 988)):
        lamp_glow(c, x, y, 22, 0.32)
    # The tipple: a tall shed on legs, its chute down to the track.
    m = c.mask(box(2200, 360, 2400, HIGH))
    siding(c, 2200, 360, 2400, HIGH, (110, 90, 74), "tipple")
    tin_roof(c, 2190, 340, 2400, 364, "tipple_roof")
    k.window(2280, 420, 40, 50, "rect", lit=0.3, tag="tipple_w")
    for x in (2210, 2390):
        post(c, x, HIGH, LOW, 10, TIMBER)
    x_brace(c, 2210, 2390, HIGH + 20, LOW - 20, scale(TIMBER, 0.8), 3.0)
    c.put(c.mask(lambda p: p.poly([(2220, HIGH + 10), (2260, HIGH + 10), (2160, LOW - 200), (2130, LOW - 200)])), (90, 80, 72))
    deck_edge(c, 2384, 2400, HIGH, PLANK_LIGHT)
    c.tone(m * 0, 0)


def furnace_house(c, k):
    """The furnace house of the works: brick, a tall stack, the fire door
    glowing (floor y 640, x 100..700)."""
    g = HIGH
    k.ground = g
    brick=(138,78,58); mortar=(91,62,52)
    c.put(c.mask(box(120,340,660,g)),brick)
    c.put(c.mask(lambda p: [p.rect(120,y,660,y+1.4) for y in range(344,g,9)]),mortar)
    c.put(c.mask(lambda p: [p.rect(x,y,x+1.1,min(y+9,g)) for i,y in enumerate(range(344,g,9)) for x in range(120+((i%2)*11),660,22)]),mortar)
    c.put(c.mask(box(120,610,660,g)),(84,65,55))
    for x in (168, 280, 500, 612):
        c.put(c.mask(box(x, 344, x + 10, g)), (98, 54, 40), 0.9)
    tin_roof(c, 100, 320, 680, 344, "furnace_roof", (90, 86, 80))
    # Sign is authored at y=320; frame it on the existing roof fascia.
    signboard(c,210,305,590,338,(53,50,47),(181,155,110),"works_sign",accent=None)
    c.put(c.mask(box(520,120,580,305)),(110,58,44))
    c.put(c.mask(lambda p: [p.rect(520,y,580,y+1) for y in range(128,305,9)]),mortar)
    c.put(c.mask(lambda p: [p.rect(x,y,x+1,y+9) for i,y in enumerate(range(128,296,9)) for x in range(520+(i%2)*10,580,20)]),mortar)
    c.put(c.mask(lambda p: [p.rect(516,y,584,y+6) for y in (120,200,280)]),(70,40,32))
    c.put(c.mask(box(512,113,588,123)),(61,44,39))
    smoke = c.mask(lambda p: [p.ellipse(560 + i * 34, 108 - i * 9, 24 + i * 7, 16 + i * 4) for i in range(7)], blur=6)
    c.put(smoke * np.clip((835 - c.x) / 225, 0, 1) * np.clip(c.y / 35, 0, 1), (80, 76, 76), 0.6)
    door = c.mask(box(300, 520, 420, g))
    c.put(door, (60, 30, 20))
    c.put(c.mask(box(292, 512, 428, 520)), (74, 52, 40))
    c.put(c.mask(box(292, 520, 300, g)), (74, 52, 40))
    c.put(c.mask(box(420, 520, 428, g)), (74, 52, 40))
    c.light(c.mask(box(300, 520, 420, g), blur=30), SLAG_GLOW, 0.6)
    hot=c.mask(lambda p: p.arch(312,530,408,g))
    c.paint(hot,c.ramp([(530,(255,211,121)),(g,(219,81,37))]))
    c.put(c.mask(lambda p: (p.line([(312,590),(408,590)],4),p.rect(312,606,408,612))),STEEL_DARK)
    c.put(c.mask(lambda p: [p.rect(x,590,x+4,g) for x in range(320,408,15)]),STEEL_DARK)
    # Firebrick arch blocks and bolted iron surround.
    c.put(c.mask(lambda p: p.line([(292,575),(292,549),(304,524),(330,509),(390,509),(416,524),(428,549),(428,575)],8)),(75,53,43))
    rail_bolts(c,[(x,y) for x in (296,424) for y in (550,583,620)],1.6)
    for cx in (200,600):
        shop_window(c,k,cx,410,52,76,("furnace_w",cx),trim=(119,112,99),lit=.68,arch=True)
    pipe(c,[(462,340),(462,455),(490,455),(490,594)],5,STEEL_DARK)


def slag_pots(c, k):
    """Slag carriages on the rear track behind the walking lane."""
    g = HIGH - 28
    top = g - 64
    k.ground = g
    c.put(c.mask(lambda p: [p.rect(x, g - 11, x + 11, g + 4) for x in np.arange(674, 1536, 24)]), (78, 64, 55))
    for y in (g - 9, g - 2):
        c.put(c.mask(box(674, y, 1536, y + 2)), (97, 83, 75))
    c.put(c.mask(lambda p: [p.rect(x, HIGH - 7, x + 18, HIGH - 5) for x in np.arange(680, 1530, 32)]),
          HAZARD, 0.75)
    for x0 in (700, 1400):
        x1 = x0 + 112
        m = c.mask(lambda p: p.poly([(x0, top), (x1, top), (x1 - 14, g - 14), (x0 + 14, g - 14)]))
        c.put(m, CINDER)
        c.tone(m * (c.noise(("pot", x0), 4, 3, 2) - 0.5), 0.35)
        c.put(c.mask(box(x0 - 4, top, x1 + 4, top + 8)), (50, 46, 48))
        c.light(c.mask(box(x0 + 6, top - 6, x1 - 6, top + 4), blur=8), SLAG_GLOW, 0.45)
        deck_edge(c, x0, x1, top, (220, 142, 80))
        for dx in (24, 88):
            c.put(c.mask(lambda p: p.ellipse(x0 + dx, g - 7, 7)), (40, 38, 40))


def works_crane(c, k):
    """The crane gantries, loading step, and ladder support."""
    g = HIGH
    k.ground = g
    for x in (616, 696):
        girder(c, x, 582, g, 5)
    grating(c, 608, 704, 576, rail=False)
    for x in (730, 1174):
        girder(c, x, 512, g, 10)
    for x in (1210, 1550):
        girder(c, x, 448, g, 10)
    x_brace(c, 1210, 1550, 460, g - 10)
    grating(c, 720, 1184, 512)
    grating(c, 1200, 1568, 448)
    for y in (477, 578):
        c.put(c.mask(box(1548, y, 1597, y + 5)), STEEL_DARK)
    cab = c.mask(box(1600, 360, 1700, 448))
    c.put(cab, (180, 140, 50))
    k.window(1650, 380, 60, 36, "rect", lit=0.4, tag="crane_cab")
    girder(c, 1650, 448, g, 12)
    c.put(c.mask(box(1300, 300, 1720, 316)), STEEL_DARK)
    c.put(c.mask(lambda p: [p.ellipse(1496, 320 + i * 7, 2.4, 3.4) for i in range(10)]), STEEL_DARK)
    ladle = c.mask(lambda p: p.poly([(1466, 392), (1526, 392), (1516, 432), (1476, 432)]))
    c.put(ladle, CINDER)
    c.light(c.mask(box(1470, 388, 1522, 396), blur=6), SLAG_GLOW, 0.6)
    c.tone(cab * 0, 0)


def row_shacks(x_spans, stand, notice, tag):
    """Draw the roofs, notice board, and wash stand at the street entrance."""
    def draw(c, k):
        g = RIM
        k.ground = g
        for i, (x0, x1, roof) in enumerate(x_spans):
            colour = (120, 112, 104) if i % 2 else (138, 96, 72)
            tin_roof(c, x0 + 8, roof + 10, x1 - 8, g, (tag, i, "wall"), colour)
            tin_roof(c, x0 - 6, roof, x1 + 6, roof + 12, (tag, i, "roof"), (100, 96, 90))
            deck_edge(c, x0, x1, roof, (170, 160, 150))
            cx = (x0 + x1) / 2
            c.put(c.mask(box(cx - 20, g - 70, cx + 20, g)), (50, 42, 38))
            door_surround(c, cx - 22, cx + 22, g, h=max(82, g - roof - 8))
            wx = cx + 60 if x1 - x0 > 260 else cx - 70
            k.window(wx, roof + 40, 34, 30, "rect", lit=0.5, tag=(tag, i, "w"))
            c.put(c.mask(box(x0+30,roof-40,x0+38,roof)),STEEL_DARK)
            c.put(c.mask(box(x0+27,roof-42,x0+41,roof-38)),STEEL_DARK)
            c.put(c.mask(box(x0+27,roof-5,x0+41,roof)),RUST)
            c.put(c.mask(lambda p: (p.rect(wx-24,roof+41,wx-19,roof+71),p.rect(wx+19,roof+41,wx+24,roof+71))),TIMBER)
            # Mismatched reclaimed sheet patches with rivets and corner studs.
            for x in (x0+9,x1-14):
                c.put(c.mask(box(x,roof+12,x+5,g)),TIMBER)
            c.put(c.mask(box(x0+18,g-12,x1-18,g)),PLANK_DARK)
            patch_x=x0+18 if i==0 else x1-56
            c.put(c.mask(box(patch_x,roof+18,patch_x+34,roof+43)),scale(colour,.72))
            rail_bolts(c,[(patch_x+dx,roof+dy) for dx in (3,31) for dy in (21,40)],1.0)
            c.put(c.mask(box(cx-29,g-84,cx+29,g-79)),PLANK_LIGHT)
            if i == 0:
                c.put(c.mask(lambda p: p.poly([(x0 + 52, g), (x0 + 70, g - 18), (x0 + 84, g)])), (74, 62, 58), 0.85)
            else:
                cargo_crate(c, x1 - 70, g - 34, x1 - 26, g, PLANK_LIGHT, stencil=False)
        x0, x1 = stand
        for x in (x0 + 8, x1 - 8):
            post(c, x, 580, g, 7)
        planks(c, k, x0, 576, x1, 587, PLANK, tag=(tag, "wash_stand"))
        deck_edge(c, x0, x1, 576, PLANK_LIGHT)
        c.put(c.mask(lambda p: p.ellipse((x0 + x1) / 2, 570, 16, 7)), STEEL_LIGHT, 0.9)
        first_left, first_right, roof = x_spans[0]
        notice_width, notice_top = notice
        center = (first_left + first_right) / 2
        left, right = center - notice_width / 2, center + notice_width / 2
        for x in (left + 8, right - 8):
            post(c, x, 485, roof, 6)
        planks(c, k, left, notice_top, right, 517, PLANK_DARK, tag=(tag, "notice"))
        deck_edge(c, left, right, notice_top, PLANK)
        c.put(c.mask(box(left+3,notice_top+4,right-3,notice_top+6)),PLANK_LIGHT)
        for px in (left+8,right-8):
            c.put(c.mask(lambda p: p.ellipse(px,notice_top+8,1.7)),STEEL_LIGHT)
    return draw


def row_pump(c, k):
    """Draw the pump below the drying deck. The shirts hang at the rear."""
    g = RIM
    k.ground = g
    for x0, x1, top, left_ground, right_ground in (
        (864, 1008, 544, 640, 611),
        (1040, 1360, 512, 592, 592),
        (1392, 1576, 544, 603, 640),
    ):
        post(c, x0 + 8, top + 6, left_ground, 7)
        post(c, x1 - 8, top + 6, right_ground, 7)
        planks(c, k, x0, top, x1, top + 12, PLANK, tag=("row_drying", x0))
        deck_edge(c, x0, x1, top, PLANK_LIGHT)
    for x in (1052, 1348):
        post(c, x, 427, 509, 4)
    rope_line(c, [(1052, 437), (1200, 450), (1348, 437)])
    colours = [(183, 181, 168), (123, 143, 161), (164, 105, 84), (199, 181, 144), (108, 123, 102)]
    for x, colour in zip(range(1078, 1339, 57), colours, strict=True):
        y = 450 - 13 * abs(x - 1200) / 148
        c.put(c.mask(lambda p: p.poly([
            (x - 20, y + 9), (x - 10, y), (x + 10, y), (x + 20, y + 9),
            (x + 16, y + 17), (x + 10, y + 14), (x + 11, y + 35),
            (x - 11, y + 35), (x - 10, y + 14), (x - 16, y + 17),
        ])), colour)
        for clip_x in (x - 9, x + 9):
            c.put(c.mask(box(clip_x, y - 3, clip_x + 2, y + 5)), PLANK_LIGHT)
    c.put(c.mask(box(1246, 534, 1257, 576)), STEEL_DARK)
    c.put(c.mask(lambda p: p.line([(1252, 537), (1280, 531)], 4)), STEEL_DARK)
    c.put(c.mask(lambda p: p.line([(1249, 545), (1231, 552)], 4)), STEEL_DARK)
    c.put(c.mask(box(1236, 570, 1267, 576)), (90, 90, 96))
    c.put(c.mask(lambda p: p.poly([(1217, 562), (1235, 562), (1232, 576), (1220, 576)])), STEEL_LIGHT)


def railhead_grade(c, k):
    """Draw the tramway, the signal landing and steps, and the water tower."""
    k.ground = LOW
    grade_start, grade_end = 160, 2208
    signal_x0, signal_x1, signal_y = 1360, 1472, 1120
    planks(c, None, 0, HIGH, grade_start, HIGH + 16, PLANK, step=7.0, vertical=True, tag="grade_head")
    deck_edge(c, 0, grade_start, HIGH, PLANK_LIGHT)
    for x in (40, 126):
        post(c, x, HIGH + 16, LOW, 8, scale(TIMBER, 0.9))
    for x0, y0, x1, y1 in ((grade_start, HIGH, signal_x0, signal_y), (signal_x1, signal_y, grade_end, LOW)):
        slope = (y1 - y0) / (x1 - x0)
        for x in range(x0 + 72, x1 - 90, 160):
            y = y0 + (x - x0) * slope
            post(c, x, y + 10, LOW, 8, scale(TIMBER, 0.9))
            if LOW - y > 160:
                x_brace(c, x - 10, x + 66, y + 30, LOW - 10, scale(TIMBER, 0.75), 2.4)
        c.put(c.mask(lambda p: p.poly([(x0, y0), (x1, y1), (x1, y1 + 16), (x0, y0 + 16)])), PLANK)
        c.put(c.mask(lambda p: p.line([(x0, y0), (x1, y1)], 2.4)), PLANK_LIGHT)
        c.put(c.mask(lambda p: p.line([(x0, y0 - 3), (x1, y1 - 3)], 1.6)), (120, 110, 100))
    for x0, y in ((1376, 1152), (1440, 1216), (1504, 1280), (1568, 1344)):
        x1 = x0 + 128
        for x in (x0 + 12, x1 - 12):
            post(c, x, y + 9, LOW, 7)
        x_brace(c, x0 + 12, x1 - 12, y + 12, min(y + 57, LOW - 6), scale(TIMBER, 0.82), 2.4)
        planks(c, k, x0, y, x1, y + 12, PLANK, tag=("railhead_step", y))
        deck_edge(c, x0, x1, y, PLANK_LIGHT)
    for x in (1368, 1464):
        post(c, x, signal_y + 8, LOW, 9)
    grating(c, signal_x0, signal_x1, signal_y, rail=False)
    post(c, 1414, 1000, signal_y, 7, STEEL_DARK)
    c.put(c.mask(lambda p: p.poly([(1415, 1016), (1451, 1000), (1460, 1011), (1420, 1030)])), RUST)
    c.put(c.mask(lambda p: p.ellipse(1414, 1029, 6, 6)), (165, 111, 56))
    for x in (298, 502):
        post(c, x, 637, HIGH + (x - grade_start) * 0.4, 7)
    planks(c, k, 285, 618, 515, 652, PLANK_DARK, tag="railhead_grade_notice")
    # The water tower by the line.
    tx0, tx1, ttop = 2180, 2340, 1060
    planks(c, None, tx0, ttop, tx1, ttop + 120, (110, 80, 56), step=8.0, vertical=True, tag="rh_tank")
    c.put(c.mask(lambda p: [p.rect(tx0, y, tx1, y + 3) for y in (ttop + 20, ttop + 60, ttop + 100)]), (52, 48, 46))
    tin_roof(c, tx0 - 6, ttop - 20, tx1 + 6, ttop, "rh_lid", (140, 134, 126))
    for x in (2190, 2330):
        post(c, x, ttop + 120, LOW, 8, TIMBER)
    x_brace(c, 2190, 2330, ttop + 130, LOW - 10, scale(TIMBER, 0.8), 3.0)
    c.put(c.mask(lambda p: p.line([(tx0, ttop + 100), (2140, ttop + 140), (2140, ttop + 180)], 4)), STEEL_DARK)
    post(c, 2070, 1211, LOW, 7)
    planks(c, k, 2056, 1195, 2344, 1226, PLANK_DARK, tag="railhead_dry_dock_notice")
    # The rails of the line east, on the street.
    c.put(c.mask(lambda p: [p.rect(x, LOW - 6, x + 16, LOW) for x in np.arange(1200, 2400, 24)]), (70, 56, 46))
    c.put(c.mask(box(1200, LOW - 8, 2400, LOW - 5)), (130, 126, 122))
    c.put(c.mask(box(2380, LOW - 220, 2388, LOW)), STEEL_DARK)
    c.put(c.mask(lambda p: p.poly([(2388, LOW - 210), (2398, LOW - 206), (2398, LOW - 196), (2388, LOW - 200)])), (60, 170, 80))


#: Every piece: its frame in its room, and how it is drawn.
PIECES: Dict[str, Piece] = {
    # frontier_siding_station
    "frontier_siding_station_house": Piece((536, 370, 1590, 640), station_house),
    # frontier_siding_street
    "frontier_lie_down_inn_front": Piece((72, 160, 690, 640), inn_front),
    "frontier_mercantile_front": Piece((670, 220, 1176, 640), mercantile_front),
    "frontier_siding_windmill": Piece((1100, 200, 1420, 640), siding_windmill),
    "frontier_telegraph_front": Piece((1352, 170, 2248, 640), telegraph_front),
    # frontier_lie_down_inn
    "frontier_lie_down_inn_room": Piece((16, 32, 1264, 512), inn_room),
    # frontier_siding_trestle
    "frontier_siding_trestle": Piece((0, 380, 2400, 1536), trestle, px=1.0),
    # frontier_sprocket_row
    "frontier_sprocket_arch": Piece((40, 360, 440, 640), sprocket_arch),
    "frontier_hettie_garage": Piece((470, 200, 1210, 640), hettie_garage),
    "frontier_parts_yard": Piece((1150, 470, 1590, 640), parts_yard),
    "frontier_rolling_gate": Piece((1630, 300, 1990, 640), rolling_gate),
    # frontier_freight_tail
    "frontier_freight_track_tail": Piece((0, 700, 2400, 752), lambda c, k: track(c, 2400), px=1.0),
    "frontier_caboose": Piece((10, 400, 552, 720), caboose),
    "frontier_box_car_1": Piece((530, 470, 1096, 720), loading_car(544, 1024, 1088, BOXCAR_RED, "box1")),
    "frontier_box_car_2": Piece((1074, 470, 1656, 720), loading_car(1088, 1568, 1648, BOXCAR_BROWN, "box2", load="wheels")),
    "frontier_flat_car_1": Piece((1636, 470, 2400, 720), flat_car(1648, 2400, [(1760, 1888, 544), (1888, 1968, 480)], "flat1", open_east=True)),
    # frontier_freight_cars
    "frontier_freight_track_cars": Piece((0, 700, 2800, 752), lambda c, k: track(c, 2800), px=1.0),
    "frontier_flat_car_1_end": Piece((0, 590, 380, 720), flat_car(0, 360, [], "flat1e", open_west=True)),
    "frontier_tank_car": Piece((410, 500, 920, 720), tank_car),
    "frontier_ore_car": Piece((954, 540, 1512, 720), ore_car),
    "frontier_box_car_3": Piece((1490, 486, 2088, 720), loading_car(1504, 2000, 2080, OCHRE_CAR, "box3", roof=496, load="ore")),
    "frontier_flat_car_2": Piece((2068, 530, 2800, 720), flat_car(2080, 2800, [(2560, 2688, 544)], "flat2", open_west=True, open_east=True)),
    # frontier_rustler_head
    "frontier_freight_track_head": Piece((0, 700, 2400, 752), lambda c, k: track(c, 2400), px=1.0),
    "frontier_flat_car_2_end": Piece((0, 530, 320, 720), flat_car(0, 300, [(180, 260, 544)], "flat2e", open_west=True)),
    "frontier_box_car_4": Piece((350, 470, 858, 720), box_car(364, 844, 480, BOXCAR_RED, "box4")),
    "frontier_rustler": Piece((720, 168, 2400, 720), rustler, px=1.0),
    # The loose crates (moving platforms' pictures).
    "frontier_loose_crate": Piece((0, 0, 64, 64), loose_crate),
    # frontier_clinker_yard
    "frontier_yard_tracks": Piece((0, 1240, 2400, 1420), yard_tracks, px=1.0),
    "frontier_tipple_road": Piece((480, 330, 2400, 1420), tipple_road, px=1.0),
    # frontier_clinker_works
    "frontier_furnace_house": Piece((90, 0, 856, 640), furnace_house),
    "frontier_slag_pots": Piece((670, 530, 1544, 640), slag_pots),
    "frontier_works_crane": Piece((598, 280, 1730, 640), works_crane),
    # frontier_clinker_row
    "frontier_row_shacks_west": Piece((132, 470, 860, 640), row_shacks([(240, 560, 528), (600, 840, 544)], (144, 224), (122, 475), "row_w")),
    "frontier_row_pump": Piece((850, 408, 1580, 640), row_pump),
    "frontier_row_shacks_east": Piece((1580, 450, 2356, 640), row_shacks([(1600, 1880, 528), (1960, 2240, 544)], (2264, 2344), (244, 455), "row_e")),
    # frontier_clinker_railhead
    "frontier_railhead_grade": Piece((0, 600, 2400, 1420), railhead_grade, px=1.0),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
