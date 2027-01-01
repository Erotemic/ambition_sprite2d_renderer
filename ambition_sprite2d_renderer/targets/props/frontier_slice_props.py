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

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .frontier_props import (
    GLOW, HAZARD, NEON_TEAL, PLANK, PLANK_DARK, PLANK_LIGHT, RUST, SIDING_BLUE, SIDING_GREY, SIDING_OCHRE, SIDING_RED,
    STEEL, STEEL_DARK, STEEL_LIGHT, TIMBER, TIN, door_surround, false_front, girder, grating, hitching_rail, pipe, porch, siding,
    signboard, tin_roof, x_brace, shop_window, facade_band, upper_balcony, wall_lantern,
    machine_panel, machine_gauge, machine_valve,
)
from .automaton_props import gear as toothed_gear
from .pirate_port_props import barrel, coil, crate, deck_edge, planks, post, rope_line

PAL = {
    "look": "western",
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


def rail_truck(c, cx, under=672, rail=720, *, wheeled=True):
    # Two wheels, an equalizer beam and a central suspension spring pack.
    c.put(c.mask(box(cx - 48, under, cx + 48, under + 8)), RAIL_INK)
    # A car that runs has wheels of its own that turn, behind this frame.
    for dx in (-26, 26) if wheeled else ():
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


def wheels(c, x0, x1, under=672, rail=720, tag="truck", *, west=True, east=True, wheeled=True):
    """Trucks and couplers at the actual ends; split flatcars share a body."""
    for cx, enabled in ((x0 + 70, west), (x1 - 70, east)):
        if enabled:
            rail_truck(c, cx, under, rail, wheeled=wheeled)
    if not wheeled:
        # The couplers of a train that runs are level with its engine's.
        return
    for x, side, enabled in ((x0, -1, west), (x1, 1, east)):
        if enabled:
            # Some cars have a tight atlas margin (the ore car has six
            # world units on the west). Keep the coupler in that margin.
            left, right = c.o[0], c.o[0] + c.W / c.k
            reach = min(11.0, (x - left if side < 0 else right - x) - 0.75)
            if reach <= 0:
                continue
            # Draft gear is bolted into the car end sill. The previous
            # shank started below the sill and appeared to float.
            c.put(c.mask(box(x - side * 22, under - 9, x - side * 2, under + 13)), RAIL_INK)
            c.put(c.mask(box(x - side * 19, under - 7, x - side * 4, under + 11)), RAIL_IRON)
            c.put(c.mask(box(x - side * 14, under + 3, x + side * reach, under + 11)), RAIL_INK)
            c.put(c.mask(box(x - side * 12, under + 4, x + side * reach, under + 7)), RAIL_EDGE)
            c.put(c.mask(box(x + side * reach * .45, under + 1, x + side * reach, under + 14)), RAIL_INK)
            c.put(c.mask(box(x + side * reach * .55, under + 3, x + side * reach, under + 11)), RAIL_IRON)
            rail_bolts(c, [(x - side * 9, under - 4),(x - side * 9, under + 8)], 1.1)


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
    "A": [[(0, 1), (0.35, 0), (0.7, 1)], [(0.13, 0.64), (0.57, 0.64)]],
    "B": [[(0, 0), (0, 1), (0.56, 1), (0.7, 0.85), (0.7, 0.63), (0.56, 0.48), (0, 0.48)], [(0, 0), (0.52, 0), (0.64, 0.14), (0.64, 0.34), (0.52, 0.48)]],
    "D": [[(0, 0), (0, 1), (0.5, 1), (0.7, 0.8), (0.7, 0.2), (0.5, 0), (0, 0)]],
    "E": [[(0.7, 0), (0, 0), (0, 1), (0.7, 1)], [(0, 0.48), (0.55, 0.48)]],
    "G": [[(0.7, 0.18), (0.56, 0), (0.14, 0), (0, 0.16), (0, 0.84), (0.14, 1), (0.56, 1), (0.7, 0.84), (0.7, 0.54), (0.4, 0.54)]],
    "I": [[(0.35, 0), (0.35, 1)]],
    "L": [[(0, 0), (0, 1), (0.65, 1)]],
    "M": [[(0, 1), (0, 0), (0.35, 0.5), (0.7, 0), (0.7, 1)]],
    "O": [[(0.14, 0), (0.56, 0), (0.7, 0.16), (0.7, 0.84), (0.56, 1), (0.14, 1), (0, 0.84), (0, 0.16), (0.14, 0)]],
    "W": [[(0, 0), (0.16, 1), (0.35, 0.45), (0.54, 1), (0.7, 0)]],
    "C": [[(0.7, 0.18), (0.56, 0), (0.14, 0), (0, 0.16), (0, 0.84), (0.14, 1), (0.56, 1), (0.7, 0.82)]],
    "F": [[(0.7, 0), (0, 0), (0, 1)], [(0, 0.48), (0.55, 0.48)]],
    "H": [[(0, 0), (0, 1)], [(0.7, 0), (0.7, 1)], [(0, 0.48), (0.7, 0.48)]],
    "J": [[(0.7, 0), (0.7, 0.84), (0.56, 1), (0.14, 1), (0, 0.84)]],
    "K": [[(0, 0), (0, 1)], [(0.7, 0), (0, 0.55)], [(0.2, 0.42), (0.7, 1)]],
    "P": [[(0, 1), (0, 0), (0.55, 0), (0.7, 0.15), (0.7, 0.35), (0.55, 0.5), (0, 0.5)]],
    "Q": [[(0.14, 0), (0.56, 0), (0.7, 0.16), (0.7, 0.84), (0.56, 1), (0.14, 1), (0, 0.84), (0, 0.16), (0.14, 0)], [(0.42, 0.7), (0.74, 1.08)]],
    "S": [[(0.7, 0.14), (0.56, 0), (0.14, 0), (0, 0.14), (0, 0.35), (0.14, 0.48), (0.56, 0.52), (0.7, 0.65), (0.7, 0.86), (0.56, 1), (0.14, 1), (0, 0.86)]],
    "T": [[(0, 0), (0.7, 0)], [(0.35, 0), (0.35, 1)]],
    "U": [[(0, 0), (0, 0.84), (0.14, 1), (0.56, 1), (0.7, 0.84), (0.7, 0)]],
    "V": [[(0, 0), (0.35, 1), (0.7, 0)]],
    "X": [[(0, 0), (0.7, 1)], [(0.7, 0), (0, 1)]],
    "Y": [[(0, 0), (0.35, 0.5), (0.7, 0)], [(0.35, 0.5), (0.35, 1)]],
    "Z": [[(0, 0), (0.7, 0), (0, 1), (0.7, 1)]],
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


def _siding_panel(c, x0, y0, x1, y1, fill, trim, ink):
    """Inset timber panel with a square-on, fitted moulding."""
    c.put(c.mask(box(x0, y0, x1, y1)), ink)
    c.put(c.mask(box(x0+2, y0+2, x1-2, y1-2)), trim)
    c.put(c.mask(box(x0+4, y0+4, x1-4, y1-4)), fill)
    c.put(c.mask(box(x0+4, y0+4, x1-4, y0+5.5)), mix(fill, trim, .55))
    c.put(c.mask(box(x0+4, y1-6, x1-4, y1-4)), scale(fill, .75))


def _siding_door(c, x0, x1, floor, h, colour, trim, *, glass=False):
    """Non-interactive shop door, with panels and a brass latch."""
    ink = (53, 41, 34)
    door_surround(c, x0, x1, floor, h)
    c.put(c.mask(box(x0-5, floor-h+2, x1+5, floor-h+5)), trim)
    c.put(c.mask(box(x0+1, floor-h+6, x1-1, floor)), colour)
    _siding_panel(c, x0+5, floor-h+12, x1-5, floor-h+48,
                  (67, 88, 94) if glass else colour, mix(colour, trim, .5), ink)
    if glass:
        c.put(c.mask(lambda p: (p.rect((x0+x1)/2-1, floor-h+16, (x0+x1)/2+1, floor-h+44),
                                p.line([(x0+10, floor-h+38), (x1-10, floor-h+19)], 1.5))), trim, .7)
    _siding_panel(c, x0+5, floor-h+59, x1-5, floor-5, colour, mix(colour, trim, .5), ink)
    c.put(c.mask(box(x1-9, floor-h+48, x1-4, floor-h+60)), (104, 81, 52))
    c.put(c.mask(lambda p: p.ellipse(x1-6.5, floor-h+53, 2.5)), BRASS)


def _siding_case(c, x0, y0, x1, y1, colour):
    """A railway steamer trunk with metal corners, straps and latches."""
    ink = scale(colour, .40)
    c.put(c.mask(box(x0, y0, x1, y1)), ink)
    c.put(c.mask(box(x0+2, y0+2, x1-2, y1-2)), colour)
    c.put(c.mask(box(x0+2, y0+2, x1-2, y0+10)), scale(colour, 1.18))
    c.put(c.mask(box(x0+2, y0+11, x1-2, y0+13)), ink)
    for x in (x0+11, x1-15):
        c.put(c.mask(box(x, y0+2, x+5, y1-2)), (110, 87, 57))
        c.put(c.mask(box(x+1, y0+2, x+2, y1-2)), (196, 163, 100))
        c.put(c.mask(box(x-1, y0+8, x+6, y0+17)), BRASS)
        c.put(c.mask(box(x+1, y0+11, x+4, y0+15)), ink)
    for x in (x0+2, x1-8):
        for y in (y0+2, y1-8):
            c.put(c.mask(box(x,y,x+6,y+6)), (153, 134, 92))
    cx=(x0+x1)/2
    c.put(c.mask(box(cx-10,y0+17,cx+10,y0+21)), ink)
    c.put(c.mask(lambda p: p.line([(cx-8,y0+19),(cx-8,y0+25),(cx+8,y0+25),(cx+8,y0+19)],2.3)), (70, 47, 35))


def station_house(c, k):
    """Rail halt, with a ticket hatch, roof and luggage walk surfaces."""
    g, plat, roof = RIM, WALK, 448
    k.ground = plat
    trim, ink = (229, 211, 174), (67, 49, 38)
    green, ochre = (67, 88, 84), (166, 123, 72)
    # Rails, ties and baggage service canopy, behind the platform.
    c.put(c.mask(box(640, plat-24, 1360, plat-20)), (90,86,84))
    c.put(c.mask(lambda p: [p.rect(x,plat-20,x+14,plat-14) for x in np.arange(640,1346,24)]),(86,62,44))
    for x, bottom in ((588,625),(628,612)):
        post(c,x,565,bottom,5,TIMBER)
        c.put(c.mask(box(x-4, bottom-8, x+4, bottom)), STEEL_DARK)
    c.put(c.mask(box(576,560,640,572)),ink)
    c.put(c.mask(box(579,563,637,568)),PLANK)
    c.put(c.mask(lambda p: [p.line([(x,572),(x+dx,586)],3) for x,dx in ((588,14),(628,-14))]),TIMBER)
    deck_edge(c,576,640,560,PLANK_LIGHT)
    for x in (654,707):
        post(c,x,503,plat,6,TIMBER)
        c.put(c.mask(box(x-5,plat-10,x+5,plat)),STEEL_DARK)
        c.put(c.mask(lambda p: p.line([(x,529),(x+(14 if x==654 else -14),506)],4)),TIMBER)
    tin_roof(c,640,496,736,506,"baggage_awning",colour=(107,113,109))
    deck_edge(c,640,736,496,PLANK_LIGHT)
    # Ochre station, with green-painted wainscot and substantial pilasters.
    siding(c,728,roof+8,1192,plat,ochre,"station")
    siding(c,728,plat-44,1192,plat,green,"station_base")
    c.put(c.mask(box(728,plat-47,1192,plat-41)),ink)
    c.put(c.mask(box(728,plat-47,1192,plat-45)),trim)
    for x in (730,832,956,1024,1182):
        c.put(c.mask(box(x,roof+10,x+8,plat)),ink)
        c.put(c.mask(box(x+2,roof+12,x+5,plat-5)),trim)
        c.put(c.mask(lambda p: (p.rect(x-2,roof+9,x+10,roof+15),p.rect(x-2,plat-8,x+10,plat))),ink)
    c.put(c.mask(box(716,roof,1204,roof+14)),ink)
    c.put(c.mask(box(720,roof+3,1200,roof+7)),trim)
    c.put(c.mask(lambda p: [p.rect(x,roof+8,x+5,roof+14) for x in np.arange(734,1190,17)]),ochre)
    deck_edge(c,720,1200,roof,trim)
    # Ticket aperture, brass counter grille and two service notices.
    shop_window(c,k,900,roof+40,90,60,"ticket",trim=trim,display=True)
    c.put(c.mask(box(858,roof+43,942,roof+67)),(52,61,60))
    c.put(c.mask(lambda p: [p.rect(x,roof+44,x+1.6,roof+68) for x in range(864,941,8)]),(171,144,90))
    c.put(c.mask(box(855,roof+68,945,roof+72)),BRASS)
    c.put(c.mask(box(858,roof+73,942,roof+95)),(39,37,33))
    c.put(c.mask(box(850,roof+98,950,roof+104)),ink)
    c.put(c.mask(box(852,roof+98,948,roof+100)),trim)
    for x in (848,934):
        _siding_panel(c,x,roof+24,x+18,roof+34,(224,210,173),green,ink)
    for cx in (780,1047,1140):
        shop_window(c,k,cx,roof+48,34,52,("station_w",cx),trim=trim,lit=.25)
    _siding_door(c,980,1016,plat,114,green,trim,glass=True)
    wall_lantern(c,964,roof+32)
    # Bracketed railway clock with a steel case and a winding knob.
    c.put(c.mask(lambda p: (p.line([(1192,roof+22),(1238,roof+22)],4),p.line([(1198,roof+36),(1223,roof+22)],3))),ink)
    c.put(c.mask(box(1235,roof+22,1241,roof+26)),BRASS)
    c.put(c.mask(lambda p:p.ellipse(1238,roof+42,18)),ink)
    c.put(c.mask(lambda p:p.ellipse(1238,roof+42,15.5)),(234,226,196))
    c.put(c.mask(lambda p:[p.line([(1238+10*math.cos(a),roof+42+10*math.sin(a)),(1238+13*math.cos(a),roof+42+13*math.sin(a))],1.3) for a in np.linspace(0,math.tau,12,endpoint=False)]),ink)
    c.put(c.mask(lambda p:(p.line([(1238,roof+42),(1238,roof+31)],1.6),p.line([(1238,roof+42),(1246,roof+46)],1.6),p.ellipse(1238,roof+42,1.8))),ink)
    # Slatted waiting bench and a fitted milk churn under the baggage canopy.
    for x in (1064,1124):
        c.put(c.mask(lambda p:p.line([(x,plat-43),(x,plat-6),(x-4,plat)],4)),STEEL_DARK)
    for y in (plat-43,plat-35,plat-26):
        c.put(c.mask(box(1059,y,1131,y+5)),ink)
        c.put(c.mask(box(1060,y,1130,y+2)),PLANK_LIGHT)
    c.put(c.mask(lambda p:p.poly([(670,plat),(670,plat-23),(675,plat-30),(685,plat-30),(690,plat-23),(690,plat)])),STEEL_DARK)
    c.put(c.mask(lambda p:p.poly([(672,plat-2),(672,plat-22),(676,plat-27),(684,plat-27),(688,plat-22),(688,plat-2)])),STEEL_LIGHT)
    c.put(c.mask(lambda p:(p.rect(675,plat-33,685,plat-28),p.rect(668,plat-21,672,plat-13),p.rect(688,plat-21,692,plat-13))),STEEL)
    c.put(c.mask(box(671,plat-6,689,plat-3)),STEEL)
    # Stack order and lids retain the exact two jumping steps.
    for x0,x1,top,bottom,col in ((1288,1368,544,plat,(140,110,70)),(1232,1328,560,plat,(110,60,40)),(1280,1376,496,544,(60,80,110))):
        _siding_case(c,x0,top,x1,bottom,col)
        if top!=544: deck_edge(c,x0,x1,top,mix(col,trim,.5))
    boardwalk(c,640,1360,plat,g)
    boardwalk_ramp(c,544,g,640,plat,g)
    boardwalk_ramp(c,1360,plat,1456,g,g)
    # The baggage awning carries the arrival board.
    for x in (654,707):
        post(c,x,448,496,5,TIMBER)
    signboard(c,544,414,722,478,(52,64,66),trim,"arrival_board",accent=None)
    c.put(c.mask(box(563,445,704,447)),trim)
    for x in (848,1072):
        post(c,x,407,roof,5,TIMBER)
        c.put(c.mask(box(x-6,roof-10,x+6,roof)),ink)
    signboard(c,824,376,1096,418,(52,64,66),trim,"station_sign",accent=None)
    for x,bottom in ((1170,plat),(1550,g)):
        post(c,x,430,bottom,6,TIMBER)
        c.put(c.mask(box(x-5,bottom-8,x+5,bottom)),STEEL_DARK)
    signboard(c,1150,398,1570,436,(52,64,66),trim,"station_times",accent=None)


# ---------------------------------------------------------------------------
# Halfway Siding: the street
# ---------------------------------------------------------------------------


def inn_front(c, k):
    """The recovery inn: a blue-painted timber hotel with a linen balcony.

    Keep the game door, sign field, boardwalk and walkable porch roof at
    their original coordinates. The facade is square-on, not isometric.
    """
    x0, x1, top, g = 180, 660, 220, WALK
    k.ground = g
    blue = (89, 117, 125)
    trim = (224, 208, 172)
    dark = (47, 64, 67)
    cream = (244, 229, 192)
    false_front(c, k, x0, x1, top, g, blue, "inn", step=50)

    # A stepped hotel crown with a brass-framed pillow emblem.
    # The textual hotel sign below is still supplied by the room.
    c.put(c.mask(lambda p: p.poly([(354, 220), (354, 210), (372, 210),
                                  (372, 190), (390, 190), (400, 179),
                                  (440, 179), (450, 190), (468, 190),
                                  (468, 210), (486, 210), (486, 220)])), dark)
    c.put(c.mask(lambda p: p.poly([(359, 218), (359, 215), (377, 215),
                                  (377, 195), (392, 195), (403, 184),
                                  (437, 184), (448, 195), (463, 195),
                                  (463, 215), (481, 215), (481, 218)])), trim)
    c.put(c.mask(lambda p: p.poly([(383, 218), (383, 199), (405, 190),
                                  (435, 190), (457, 199), (457, 218)])), blue)
    c.put(c.mask(lambda p: p.ellipse(420, 204, 23, 11)), dark)
    c.put(c.mask(lambda p: p.ellipse(420, 204, 21, 9)), (182, 145, 83))
    c.put(c.mask(lambda p: p.poly([(406, 200), (434, 200), (437, 204),
                                  (434, 208), (406, 208), (403, 204)])), cream)
    c.put(c.mask(lambda p: p.line([(408, 202), (432, 202)], 1)), (175, 151, 119))
    facade_band(c, x0 + 12, x1 - 12, 251, trim, dark)
    # Wide corner pilasters and the inset panels above each pair of windows.
    c.put(c.mask(lambda p: [p.rect(x-5, 268, x+5, 440) for x in (195, 420, 645)]), dark)
    c.put(c.mask(lambda p: [p.rect(x-3, 271, x+2, 435) for x in (195, 420, 645)]), trim)
    c.put(c.mask(lambda p: [p.rect(x-7, y, x+7, y+5) for x in (195, 420, 645) for y in (268, 435)]), cream)
    for i, cx in enumerate((250, 350, 490, 590)):
        shop_window(c, k, cx, 300, 46, 70, ("inn_up", cx), trim=trim,
                    lit=(.20, .52, .34, .66)[i], shutters=(60, 88, 91))
        # Drapes sit inside the window casings, not on top of the jambs.
        curtains = ([(cx-20, 303), (cx-6, 303), (cx-11, 326), (cx-17, 343), (cx-20, 365)],
                    [(cx+20, 303), (cx+6, 303), (cx+11, 326), (cx+17, 343), (cx+20, 365)])
        c.put(c.mask(lambda p: [p.poly(pts) for pts in curtains]), (200, 170, 136))
        c.put(c.mask(lambda p: [p.line([(cx+d*16, 305), (cx+d*12, 331), (cx+d*19, 361)], 1.2)
                                for d in (-1, 1)]), (143, 111, 86))
        c.put(c.mask(lambda p: [p.rect(cx+d*15-2, 334, cx+d*15+2, 337) for d in (-1, 1)]), (231, 207, 148))
    upper_balcony(c, 204, 636, 404, trim, dark)
    # Linen drying on the rail; separate hanging pieces with hems and folds.
    for xa, xb, bottom, cloth in ((285, 337, 399, (201, 185, 150)),
                                  (515, 548, 393, (151, 177, 177))):
        c.put(c.mask(lambda p: p.poly([(xa, 365), (xb, 365), (xb-2, bottom-2),
                                      (xb-14, bottom), (xa+2, bottom-1)])), scale(cloth, .70))
        c.put(c.mask(box(xa+2, 365, xb-2, bottom-4)), cloth)
        c.put(c.mask(lambda p: [p.line([(x, 367), (x+1, bottom-6)], 1.3) for x in range(xa+7, xb-4, 9)]), scale(cloth, .79))
        c.put(c.mask(box(xa+3, bottom-8, xb-3, bottom-6)), cream, .7)
    # Name plate: leave its center clear for the existing level sign.
    c.put(c.mask(lambda p: p.poly([(282, 440), (558, 440), (565, 448), (565, 480),
                                  (558, 488), (282, 488), (275, 480), (275, 448)])), dark)
    signboard(c, 290, 446, 550, 482, (38, 65, 70), trim, "inn_sign", accent=None)
    c.put(c.mask(lambda p: [p.ellipse(x, 464, 4) for x in (282, 558)]), (189, 152, 86))
    for cx in (270, 560):
        shop_window(c, k, cx, 526, 86, 58, ("inn_low", cx), trim=trim, lit=.65)
        c.put(c.mask(lambda p: p.line([(cx-40, 547), (cx+40, 547)], 2)), dark)
        c.put(c.mask(lambda p: p.line([(cx-40, 548), (cx+40, 548)], 1)), trim)
    door_surround(c, 396, 444, g)
    # Fitted pilasters and lintel around the real doorway, never across it.
    c.put(c.mask(lambda p: [p.rect(x, 506, x+5, g) for x in (387, 448)]), trim)
    c.put(c.mask(box(384, 503, 456, 510)), dark)
    c.put(c.mask(box(383, 501, 457, 504)), cream)
    # Enamel bucket beside the door, not an extra obstacle on the roof.
    _inn_basin(c, 479, g, 9)
    porch(c, k, 200, 640, PORCH, g, [206, 330, 510, 634], "inn")
    # Fascia panels below the exact walkable edge.
    c.put(c.mask(lambda p: [p.rect(x, PORCH+4, x+14, PORCH+8) for x in range(216, 620, 22)]), (111, 135, 133))
    wall_lantern(c, 378, 541)
    wall_lantern(c, 466, 541)
    c.put(c.mask(box(x0, g, 208, RIM)), dark)
    boardwalk(c, 208, 680, g, RIM)
    boardwalk_ramp(c, 128, RIM, 208, g, RIM)


def mercantile_front(c, k):
    """Halfway Mercantile: stocked shelves and a fitted false-front shop."""
    x0,x1,top,g=696,1076,260,WALK
    k.ground=g
    trim,ink,green=(224,207,164),(67,57,44),(83,100,82)
    false_front(c,k,x0,x1,top,g,(138,129,108),"merc",step=56)
    # Trade crest: a balance scale, centered between the upper shutters.
    facade_band(c,x0+12,x1-12,290,trim,ink)
    c.put(c.mask(lambda p:p.ellipse(886,369,40,42)),ink)
    c.put(c.mask(lambda p:p.ellipse(886,369,36,38)),green)
    c.put(c.mask(lambda p:p.ring(886,369,34,1.6)),trim)
    c.put(c.mask(lambda p:(p.line([(886,342),(886,389)],3),p.line([(864,356),(908,356)],3),p.ellipse(886,348,3),p.rect(874,389,898,393))),BRASS)
    for x in (866,906):
        c.put(c.mask(lambda p:p.line([(x,356),(x-9,376),(x+9,376),(x,356)],1.3)),trim)
        c.put(c.mask(lambda p:p.poly([(x-10,376),(x+10,376),(x+6,381),(x-6,381)])),BRASS)
    for cx in (760,1000):
        shop_window(c,k,cx,326,52,68,("merc_up",cx),trim=trim,lit=.16,shutters=green)
    for x in (708,1064):
        _siding_panel(c,x-5,308,x+5,431,green,trim,ink)
    # Paneled belt beneath upstairs windows and sign with clear text field.
    facade_band(c,708,1064,418,trim,ink)
    signboard(c,750,446,1010,482,green,trim,"merc_sign",accent=None)
    # Broad display window: canned food, bottles, a sack and a hanging coil.
    shop_window(c,k,794,516,146,72,"merc_low",trim=trim,display=True)
    c.put(c.mask(box(725,531,863,584)),(45,45,39))
    for yy in (550,580):
        c.put(c.mask(box(725,yy,863,yy+3)),ink)
        c.put(c.mask(box(725,yy,863,yy+1)),PLANK_LIGHT)
    # Upper row of distinct tin cans and little labelled jars.
    for x,w,h,col in ((730,11,13,(148,65,43)),(745,13,17,(154,160,107)),(762,10,11,(183,134,68)),(776,12,15,(115,136,123)),(793,9,19,(77,102,85)),(805,11,16,(164,101,57)),(820,13,12,(170,70,47)),(837,15,16,(99,130,119))):
        c.put(c.mask(box(x,550-h,x+w,550)),scale(col,.55))
        c.put(c.mask(box(x+1,551-h,x+w-1,549)),col)
        c.put(c.mask(box(x,550-h,x+w,552-h)),(180,168,140))
        c.put(c.mask(box(x+2,545-h/2,x+w-2,548-h/2)),trim)
    for x,col in ((732,(105,132,105)),(746,(147,85,54)),(761,(100,132,137))):
        c.put(c.mask(lambda p:p.poly([(x,579),(x,564),(x+3,561),(x+3,555),(x+8,555),(x+8,561),(x+11,564),(x+11,579)])),col)
        c.put(c.mask(box(x+2,568,x+9,573)),trim)
        c.put(c.mask(box(x+2,554,x+9,557)),ink)
    c.put(c.mask(lambda p:p.poly([(780,579),(779,566),(785,556),(799,556),(805,568),(804,579)])),(181,156,108))
    c.put(c.mask(box(785,558,799,561)),ink)
    coil(c,834,570,9)
    # Glazing mullions remain in front of the merchandise.
    c.put(c.mask(lambda p:[p.rect(x,516,x+2,588) for x in (770,818)]),trim)
    c.put(c.mask(lambda p:p.line([(727,520),(746,520),(750,529)],1.6)),(162,183,181),.7)
    _siding_door(c,940,980,g,92,green,trim,glass=True)
    wall_lantern(c,917,543)
    porch(c,k,700,1060,PORCH,g,[706,880,1054],"merc")
    boardwalk(c,680,1088,g,RIM)
    boardwalk_ramp(c,1088,g,1168,RIM,RIM)
    # This shipping crate is a real step: top and width must not change.
    cargo_crate(c,992,560,1072,g,colour=(152,112,68),stencil=False)
    c.put(c.mask(box(1001,568,1019,582)),(218,201,155))
    c.put(c.mask(lambda p:[p.line([(1004,y),(1016,y)],.9) for y in (571,575,579)]),ink)
    deck_edge(c,992,1072,560,PLANK_LIGHT)
    barrel(c,980,g,16,22)


def siding_windmill(c, k):
    """Side-on water-pumping windmill and accessible maintenance ladder."""
    g,deck=RIM,432
    k.ground=g
    ink,wood,edge=(55,44,34),(129,96,65),(181,144,94)
    # Load-bearing A frame and real cross bracing, with gusset plates.
    for xa,xb in ((1170,1200),(1320,1290)):
        c.put(c.mask(lambda p:p.line([(xa,g),(xb,deck)],11)),ink)
        c.put(c.mask(lambda p:p.line([(xa-1,g),(xb-1,deck)],6)),wood)
        c.put(c.mask(lambda p:p.line([(xa-3,g-2),(xb-3,deck+3)],1.5)),edge)
        c.put(c.mask(box(xa-8,g-12,xa+8,g)),STEEL_DARK)
    ys=(deck+14,deck+82,deck+150,g-12)
    def span(y):
        f=(y-deck)/(g-deck)
        return 1200-30*f,1290+30*f
    for y0,y1 in zip(ys,ys[1:]):
        a,b=span(y0); d,e=span(y1)
        c.put(c.mask(lambda p:(p.line([(a,y0),(e,y1)],4.5),p.line([(b,y0),(d,y1)],4.5))),ink)
        c.put(c.mask(lambda p:(p.line([(a,y0),(e,y1)],2),p.line([(b,y0),(d,y1)],2))),wood)
    for y in ys:
        a,b=span(y)
        c.put(c.mask(box(a,y-2,b,y+3)),ink)
        c.put(c.mask(box(a,y-2,b,y)),edge)
        for x in (a,b):
            c.put(c.mask(box(x-4,y-5,x+4,y+5)),STEEL_DARK)
            rail_bolts(c,[(x,y)],1.3)
    # Pump rod, drive collar and working trough with a pipe outlet.
    c.put(c.mask(box(1242,deck,1248,g-30)),STEEL_DARK)
    c.put(c.mask(box(1243,deck,1245,g-30)),STEEL_LIGHT)
    for y in (478,554,594):
        c.put(c.mask(box(1239,y,1251,y+6)),STEEL)
        rail_bolts(c,[(1245,y+3)],1)
    planks(c,None,1174,g-34,1278,g,PLANK_DARK,step=8,tag="trough")
    c.put(c.mask(box(1174,g-35,1278,g-28)),ink)
    c.put(c.mask(box(1178,g-32,1274,g-27)),(92,142,149))
    c.put(c.mask(lambda p:p.line([(1184,g-30),(1201,g-30),(1214,g-31),(1240,g-30)],1)),(172,208,197))
    for x in (1182,1223,1270):
        c.put(c.mask(box(x-3,g-28,x+3,g)),STEEL_DARK)
        rail_bolts(c,[(x,g-24),(x,g-6)],1)
    c.put(c.mask(lambda p:p.line([(1245,g-48),(1263,g-48),(1263,g-38)],5)),STEEL_DARK)
    c.put(c.mask(lambda p:p.line([(1245,g-49),(1262,g-49),(1262,g-40)],1.5)),STEEL_LIGHT)
    # The actual gameplay platform is at y=432; keep its lip exposed.
    c.put(c.mask(box(1136,deck,1344,deck+12)),ink)
    c.put(c.mask(box(1136,deck+4,1344,deck+8)),wood)
    c.put(c.mask(lambda p:[p.rect(x,deck+8,x+4,deck+12) for x in range(1144,1342,18)]),edge)
    for x in range(1140,1321,20):
        c.put(c.mask(box(x,deck-24,x+3,deck)),ink)
        c.put(c.mask(box(x,deck-22,x+1,deck-2)),edge)
    c.put(c.mask(box(1136,deck-25,1324,deck-21)),wood)
    c.put(c.mask(box(1136,deck-25,1324,deck-24)),edge)
    deck_edge(c,1136,1344,deck,PLANK_LIGHT)
    for x,y in ((1294,456),(1311,576)):
        c.put(c.mask(box(x,y,1374,y+5)),STEEL_DARK)
    # Match the room's climbable rectangle x=1344..1376, y=400..640.
    for x in (1347,1373):
        c.put(c.mask(box(x-2,400,x+2,g)),ink)
        c.put(c.mask(box(x-1,401,x+1,g)),edge)
    for y in range(408,g,16):
        c.put(c.mask(box(1347,y,1373,y+3)),wood)
        c.put(c.mask(box(1347,y,1373,y+1)),edge)
    # Steel head and tail, behind the rotor. The rotor has broad folded
    # sheet-metal vanes, not a set of disconnected triangular spokes.
    cx,cy,r=1245,300,78
    c.put(c.mask(box(cx-7,cy,cx+7,deck)),STEEL_DARK)
    c.put(c.mask(box(cx-5,cy+8,cx-2,deck)),STEEL)
    c.put(c.mask(lambda p:p.line([(cx,cy),(cx+150,cy-3)],6)),STEEL_DARK)
    tail=[(cx+80,cy-34),(cx+150,cy-24),(cx+150,cy+24),(cx+80,cy+10)]
    c.put(c.mask(lambda p:p.poly(tail)),STEEL_DARK)
    c.put(c.mask(lambda p:p.poly([(cx+83,cy-30),(cx+147,cy-21),(cx+147,cy+20),(cx+83,cy+7)])),(174,170,150))
    c.put(c.mask(lambda p:p.line([(cx+85,cy-28),(cx+145,cy-19)],1.7)),STEEL_LIGHT)
    c.put(c.mask(lambda p:p.line([(cx+87,cy+5),(cx+145,cy-17)],2)),(121,121,111))
    rail_bolts(c,[(cx+87,cy-25),(cx+143,cy-18),(cx+143,cy+14),(cx+87,cy+3)],1.1)
    c.put(c.mask(lambda p:p.ring(cx,cy,r,4)),STEEL_DARK)
    def polar(a,rr): return cx+math.cos(a)*rr,cy+math.sin(a)*rr
    for i in range(16):
        a=i*math.tau/16
        pts=[polar(a-.08,27),polar(a-.18,72),polar(a+.13,75),polar(a+.10,30)]
        c.put(c.mask(lambda p:p.poly(pts)),STEEL_DARK)
        c.put(c.mask(lambda p:p.poly([polar(a-.045,29),polar(a-.145,70),polar(a+.10,72),polar(a+.075,32)])),(183,182,169))
        c.put(c.mask(lambda p:p.line([polar(a-.045,30),polar(a-.145,70)],1.5)),(226,218,194))
        c.put(c.mask(lambda p:p.line([polar(a+.06,32),polar(a+.08,72)],2)),(132,133,125))
    c.put(c.mask(lambda p:(p.ring(cx,cy,r-1,2),p.ring(cx,cy,30,3))),STEEL)
    c.put(c.mask(lambda p:p.ellipse(cx,cy,12)),STEEL_DARK)
    c.put(c.mask(lambda p:p.ellipse(cx,cy,9)),RUST)
    c.put(c.mask(lambda p:p.ellipse(cx,cy,5)),STEEL_LIGHT)
    rail_bolts(c,[polar(i*math.tau/6,8) for i in range(6)],1)


def telegraph_office(c, k):
    """The telegraph office alone: its false front, its porch, and the counter
    with the key, the sounder and the battery cells behind the glass."""
    x0,x1,top,g=1444,1796,300,WALK
    k.ground=g
    trim,ink,red=(225,211,176),(66,43,37),(144,71,55)
    false_front(c,k,x0,x1,top,g,red,"telegraph",step=40)
    facade_band(c,x0+12,x1-12,326,trim,ink)
    for x in (1459,1781):
        _siding_panel(c,x-5,344,x+5,431,red,trim,ink)
    # Electrical company medallion, framed with brass and enamel.
    c.put(c.mask(lambda p:p.ellipse(1700,389,37)),ink)
    c.put(c.mask(lambda p:p.ellipse(1700,389,34)),(192,150,79))
    c.put(c.mask(lambda p:p.ellipse(1700,389,30)),(56,79,80))
    c.put(c.mask(lambda p:p.ring(1700,389,27,1.4)),trim)
    c.put(c.mask(lambda p:p.poly([(1706,367),(1687,390),(1699,390),(1694,411),(1714,384),(1702,384)])),(238,207,132))
    shop_window(c,k,1520,360,50,60,"tel_up",trim=trim,lit=.2)
    # Ceramic service insulators and wires terminate at the wall, not thin air.
    c.put(c.mask(box(1762,350,1784,367)),ink)
    for y in (354,362):
        c.put(c.mask(lambda p:p.ellipse(1784,y,4,2.5)),(128,183,165))
    facade_band(c,1456,1784,432,trim,ink)
    signboard(c,1530,446,1710,482,(64,78,77),trim,"telegraph_sign",accent=None)
    _siding_door(c,1580,1620,g,92,(68,92,92),trim,glass=True)
    shop_window(c,k,1700,524,100,60,"tel_low",trim=trim,display=True)
    c.put(c.mask(box(1653,538,1747,580)),(44,43,39))
    # Telegraph key, sounder, paper spool and battery cells on a counter.
    c.put(c.mask(box(1653,575,1747,581)),PLANK_DARK)
    c.put(c.mask(box(1653,575,1747,577)),PLANK_LIGHT)
    c.put(c.mask(box(1659,570,1688,575)),(115,78,49))
    c.put(c.mask(lambda p:(p.rect(1662,565,1667,571),p.rect(1681,562,1685,571),p.line([(1664,565),(1684,560)],2.5))),BRASS)
    c.put(c.mask(lambda p:p.ellipse(1684,560,4,2.5)),ink)
    for x in (1695,1708):
        c.put(c.mask(box(x,553,x+10,574)),STEEL_DARK)
        c.put(c.mask(box(x+1,556,x+9,572)),(151,126,78))
        c.put(c.mask(lambda p:[p.rect(x,y,x+10,y+1.3) for y in (558,562,566)]),ink)
    c.put(c.mask(lambda p:(p.line([(1687,571),(1698,571),(1698,550),(1713,550)],1.2),p.line([(1716,571),(1727,571),(1727,562)],1.2))), (180,113,66))
    c.put(c.mask(lambda p:(p.ellipse(1733,560,8,7),p.rect(1731,558,1744,562),p.ellipse(1744,560,3,7))), (208,193,156))
    c.put(c.mask(box(1737,563,1745,572)),(224,207,168))
    c.put(c.mask(lambda p:[p.rect(x,524,x+2,584) for x in (1683,1716)]),trim)
    wall_lantern(c,1559,541)
    porch(c,k,1460,1780,PORCH,g,[1466,1620,1774],"telegraph")


def telegraph_pole(c, k):
    """The distribution pole: tapered, its foot shod in steel, glass insulators,
    and the two service wires that drop to the office's terminal at its left."""
    g=WALK
    ink=(66,43,37)
    c.put(c.mask(lambda p:p.poly([(1828,g),(1831,180),(1837,180),(1841,g)])),ink)
    c.put(c.mask(lambda p:p.poly([(1830,g-2),(1832,182),(1835,182),(1838,g-2)])),(133,94,62))
    c.put(c.mask(box(1802,196,1866,204)),ink)
    c.put(c.mask(box(1804,197,1864,201)),PLANK_LIGHT)
    c.put(c.mask(lambda p:(p.line([(1834,222),(1810,204)],3),p.line([(1834,222),(1858,204)],3))),STEEL_DARK)
    for x in (1810,1826,1842,1858):
        c.put(c.mask(box(x-1,188,x+1,198)),STEEL_DARK)
        c.put(c.mask(lambda p:(p.ellipse(x,189,3.8,2.5),p.ellipse(x,193,4.5,2.2))), (99,154,142))
        c.put(c.mask(lambda p:p.ellipse(x-1,188.5,1.4)),(174,212,182))
    for i,x in enumerate((1810,1826)):
        # Slight sag, with the final end landing on its service terminal.
        xx=np.linspace(x,1784,20); yy=np.linspace(190,354+8*i,20)+5*np.sin(np.linspace(0,math.pi,20))
        c.put(c.mask(lambda p:p.line(list(zip(xx,yy)),1.2)),(45,40,36))
    c.put(c.mask(box(1827,g-31,1842,g)),STEEL_DARK)
    rail_bolts(c,[(1834,g-26),(1834,g-6)],1.3)


def telegraph_landing(c, k):
    """The grated service landing at the office's side, on two posts."""
    g=WALK
    post(c,1402,502,623,6,TIMBER)
    post(c,1450,502,g,6,TIMBER)
    grating(c,1392,1456,PORCH)


def telegraph_wire_reel(c, k):
    """A big reel of copper line wire on its side, with a plank across the
    flanges: a step up from the street (its top is the walk line)."""
    ink=(66,43,37)
    y,ry=588,22
    # The wound wire between the flanges: light over the top, turns side by side.
    c.put(c.mask(box(1416,y-17,1464,y+17)),ink)
    for row,(top,bottom,col) in enumerate(((y-15.5,y-8,(212,146,92)),(y-8,y+4,(184,118,72)),(y+4,y+15.5,(138,84,54)))):
        c.put(c.mask(lambda p:p.rect(1417,top,1463,bottom)),col)
    c.put(c.mask(lambda p:[p.line([(x,y-15.5),(x+1.5,y+15.5)],.8) for x in range(1420,1463,4)]),(110,66,45))
    for x in (1414,1466):
        c.put(c.mask(lambda p:p.ellipse(x,y,6.5,ry+1)),ink)
        c.put(c.mask(lambda p:p.ellipse(x,y,5,ry-.8)),(148,111,69))
        c.put(c.mask(lambda p:p.ellipse(x-1,y,3,ry-4)),(170,130,83))
        c.put(c.mask(lambda p:p.ellipse(x,y,2.6,6)),STEEL_DARK)
        c.put(c.mask(lambda p:p.ellipse(x,y,1.2,3)),(176,180,178))
        rail_bolts(c,[(x,y-15),(x,y+15)],.9)
    # A block under the flange that is over the ramp, so that it lies level.
    c.put(c.mask(box(1405,608,1423,622)),TIMBER)
    c.put(c.mask(box(1405,608,1423,610)),PLANK_LIGHT)
    c.put(c.mask(box(1408,560,1472,565)),PLANK_DARK)
    deck_edge(c,1408,1472,560,PLANK_LIGHT)


def telegraph_boardwalk(c, k):
    """The boardwalk before the office, with a ramp at each end."""
    g=WALK
    boardwalk(c,1440,2160,g,RIM)
    boardwalk_ramp(c,1360,RIM,1440,g,RIM)
    boardwalk_ramp(c,2160,g,2240,RIM,RIM)


#: How far right of its first place the road sign stands: clear of the pole.
SIGN_SHIFT = 44


def street_direction_signs(c, k):
    """Two arrow boards bolted to a pair of posts. The words are the room's
    `DebugLabel`s (`make_specs.py`): move them with the boards."""
    ink,trim=(66,43,37),(225,211,176)
    d=SIGN_SHIFT
    # The second stands on the ramp, eight lower than the deck.
    for x,foot in ((1900+d,WALK),(2136+d,WALK+8)):
        post(c,x,412,foot,8,TIMBER)
        c.put(c.mask(lambda p:p.poly([(x-6,412),(x,405),(x+6,412)])),ink)
    for x0,x1,y in ((1800+d,2240+d,440),(1830+d,2210+d,470)):
        pts=[(x0,y-14),(x1-16,y-14),(x1,y),(x1-16,y+14),(x0,y+14)]
        c.put(c.mask(lambda p:p.poly(pts)),ink)
        c.put(c.mask(lambda p:p.poly([(x0+3,y-11),(x1-17,y-11),(x1-4,y),(x1-17,y+11),(x0+3,y+11)])),(129,101,65))
        # The grain, and the shade along the lower edge.
        c.put(c.mask(lambda p:[p.line([(x0+8,y+dy),(x1-24,y+dy+.8)],.8) for dy in (-6,5)]),(112,86,55))
        c.put(c.mask(lambda p:p.rect(x0+3,y+9,x1-18,y+11)),(98,74,48))
        c.put(c.mask(lambda p:p.line([(x0+3,y-11),(x1-17,y-11),(x1-4,y)],1.5)),trim)
        rail_bolts(c,[(x,y-7) for x in (1900+d,2136+d)]+[(x,y+7) for x in (1900+d,2136+d)],1.4)


def telegraph_front(c, k, *, direction_signs=True):
    """The whole corner in one picture, for the editor's town studies. The
    street stands the pieces themselves."""
    telegraph_office(c,k); telegraph_pole(c,k); telegraph_landing(c,k)
    telegraph_wire_reel(c,k); telegraph_boardwalk(c,k)
    if direction_signs:
        street_direction_signs(c,k)


# ---------------------------------------------------------------------------
# The Lie-Down Inn
# ---------------------------------------------------------------------------


def _inn_basin(c, x, floor, r=8):
    """Enamel recovery bucket, seen from the side with a small open rim."""
    ink = (62, 75, 77)
    c.put(c.mask(lambda p: p.ring(x, floor-19, r-1, 1.2)), ink)  # handle
    c.put(c.mask(lambda p: p.poly([(x-r, floor-18), (x+r, floor-18),
                                  (x+r-2, floor-2), (x+r-4, floor),
                                  (x-r+4, floor), (x-r+2, floor-2)])), ink)
    c.put(c.mask(lambda p: p.poly([(x-r+2, floor-17), (x+r-2, floor-17),
                                  (x+r-3, floor-3), (x-r+3, floor-3)])), (173, 198, 194))
    c.put(c.mask(lambda p: p.ellipse(x, floor-18, r, 2.5)), ink)
    c.put(c.mask(lambda p: p.ellipse(x, floor-18, r-2, 1.1)), (105, 131, 132))
    c.put(c.mask(lambda p: p.line([(x-r+4, floor-14), (x-r+5, floor-5)], 1.1)), (226, 232, 211))


def _inn_cots(c, centers, floor):
    """Side-on iron recovery beds, with a folded blanket and real pillow."""
    ink = (52, 57, 60)
    metal = (130, 152, 153)
    linen = (237, 222, 188)
    # The original cot footprints and floor level are unchanged.
    c.put(c.mask(lambda p: [p.line([(x-48, floor), (x-48, floor-48),
                                   (x-45, floor-51), (x-39, floor-51),
                                   (x-39, floor-24), (x+45, floor-24),
                                   (x+45, floor-40), (x+49, floor-40),
                                   (x+49, floor)], 4) for x in centers]), ink)
    c.put(c.mask(lambda p: [p.rect(x-46, floor-30, x+47, floor-19) for x in centers]), ink)
    c.put(c.mask(lambda p: [p.rect(x-45, floor-27, x+46, floor-24) for x in centers]), metal)
    c.put(c.mask(lambda p: [p.line([(x-41, floor-15), (x+43, floor-15)], 2.4) for x in centers]), ink)
    c.put(c.mask(lambda p: [p.poly([(x-45, floor-36), (x+43, floor-36),
                                   (x+47, floor-32), (x+46, floor-26),
                                   (x-46, floor-26), (x-47, floor-32)]) for x in centers]), linen)
    for x, cloth in zip(centers, ((94, 127, 135), (129, 151, 145), (161, 112, 91), (103, 134, 145))):
        c.put(c.mask(lambda p: p.poly([(x-16, floor-37), (x+42, floor-37),
                                      (x+45, floor-33), (x+42, floor-21),
                                      (x+22, floor-20), (x+6, floor-23),
                                      (x-16, floor-24)])), scale(cloth, .69))
        c.put(c.mask(box(x-15, floor-37, x+42, floor-28)), cloth)
        c.put(c.mask(lambda p: p.line([(x-12, floor-35), (x+39, floor-35)], 1.4)), mix(cloth, linen, .4))
        c.put(c.mask(lambda p: [p.line([(x+d, floor-30), (x+d-1, floor-24)], 1) for d in (4, 18, 33)]), cloth)
        c.put(c.mask(box(x-16, floor-37, x-12, floor-25)), mix(cloth, linen, .62))
    # Rounded pillows, stitched edges, and the iron headboard finials.
    c.put(c.mask(lambda p: [p.ellipse(x-32, floor-38, 16, 7) for x in centers]), (160, 148, 129))
    c.put(c.mask(lambda p: [p.ellipse(x-33, floor-40, 15, 6) for x in centers]), linen)
    c.put(c.mask(lambda p: [p.line([(x-42, floor-38), (x-22, floor-37)], 1) for x in centers]), (209, 192, 161))
    c.put(c.mask(lambda p: [p.ellipse(x-47, floor-51, 3.5) for x in centers] +
                            [p.ellipse(x+49, floor-40, 3.0) for x in centers]), metal)


def inn_room(c, k):
    """The Lie-Down Inn's recovery ward, desk and accessible gallery.

    All navigable surfaces, sign fields and the door clearances match the
    existing level. Furniture is rendered as flat front/side elevations.
    """
    g = 512
    k.ground = g
    wall = c.mask(box(16, 32, 1264, g))
    c.put(wall, (190, 167, 137))
    # Quiet wallpaper, with a narrow repeating stripe and a modest frieze.
    stripe = (((c.x - 16) % 28) < 2).astype(np.float32)
    c.put(wall * stripe, (154, 131, 109), .40)
    c.tone(wall * np.clip((c.y-32)/(g-32), 0, 1), -.10)
    c.put(c.mask(box(16, 32, 1264, 46)), (94, 71, 53))
    c.put(c.mask(box(16, 40, 1264, 44)), (224, 199, 159))
    c.put(c.mask(box(16, 61, 1264, 80)), (133, 113, 88))
    c.put(c.mask(box(16, 64, 1264, 77)), (170, 158, 122))
    c.put(c.mask(lambda p: [p.poly([(x-7, 70), (x, 65), (x+7, 70), (x, 75)]) for x in range(30, 1264, 28)]), (211, 187, 144))
    # Paneled wainscot and baseboards; fewer high-frequency lines than before.
    c.put(c.mask(box(16, 360, 1264, g)), (106, 79, 58))
    panels = [(x, min(x+54, 1256)) for x in range(24, 1254, 66)]
    c.put(c.mask(lambda p: [p.rect(a, 373, b, 499) for a, b in panels]), (72, 53, 43))
    c.put(c.mask(lambda p: [p.rect(a+3, 377, b-3, 495) for a, b in panels if b-a>8]), (139, 105, 76))
    c.put(c.mask(lambda p: [p.rect(a+6, 381, b-6, 491) for a, b in panels if b-a>14]), (122, 90, 65))
    c.put(c.mask(box(16, 360, 1264, 368)), (76, 53, 41))
    c.put(c.mask(box(16, 360, 1264, 362)), (201, 161, 114))
    c.put(c.mask(box(16, 501, 1264, 512)), (74, 53, 42))
    c.put(c.mask(box(16, 501, 1264, 504)), (162, 119, 84))
    # Keep the left-hand game doorway clear; pilasters organize the ward.
    for x in (190, 448, 1058):
        c.put(c.mask(box(x-5, 81, x+5, 360)), (135, 112, 87))
        c.put(c.mask(box(x-3, 84, x+2, 357)), (207, 185, 150))
    # Daylight filtered through cloth blinds and sash windows. Keep the
    # window crown below the rates sign, rather than hiding it behind the sign.
    for cx in (520, 940):
        y = 166
        shop_window(c, k, cx, y, 90, 110, ("inn_w", cx), trim=(226, 207, 169), lit=.28)
        c.put(c.mask(box(cx-43, y+2, cx+43, y+51)), (220, 204, 166))
        c.put(c.mask(lambda p: [p.rect(cx-42, yy, cx+42, yy+1.4) for yy in range(y+9, y+51, 8)]), (182, 162, 130))
        c.put(c.mask(box(cx-44, y+49, cx+44, y+53)), (140, 118, 89))
        c.put(c.mask(lambda p: p.line([(cx+37, y+51), (cx+37, y+77)], 1.3)), (116, 89, 66))
        c.put(c.mask(lambda p: p.ellipse(cx+37, y+79, 2, 3)), (116, 89, 66))
    # The engine draws the rates and quiet messages: frame, do not duplicate text.
    signboard(c, 300, 114, 820, 146, (65, 88, 83), (226, 201, 158), "inn_rates", bolts=False)
    signboard(c, 576, 304, 896, 335, (79, 88, 79), (220, 195, 153), "inn_quiet", bolts=False)
    # A real key cabinet with numbered pegs (no baked lettering).
    c.put(c.mask(box(247, 215, 353, 302)), (66, 47, 36))
    c.put(c.mask(box(251, 219, 349, 298)), (145, 109, 73))
    c.put(c.mask(box(255, 223, 345, 294)), (88, 67, 48))
    keys = [(266 + (i%4)*22, 235 + (i//4)*23) for i in range(12)]
    c.put(c.mask(lambda p: [p.rect(x-6, y-9, x+6, y-5) for x,y in keys]), (212, 188, 146))
    c.put(c.mask(lambda p: [p.ring(x, y, 3.0, 1.2) for x,y in keys] +
                            [p.line([(x,y+3),(x,y+13),(x+3,y+13),(x+3,y+10)], 1.5) for x,y in keys]), BRASS)
    # Reception counter: recessed timber panels, bell, register and lantern.
    c.put(c.mask(box(236, g-64, 364, g)), (69, 47, 34))
    c.put(c.mask(box(241, g-57, 359, g-6)), (142, 97, 61))
    c.put(c.mask(lambda p: [p.rect(x, g-51, x+33, g-13) for x in (247, 283, 319)]), (92, 60, 42))
    c.put(c.mask(lambda p: [p.rect(x+3, g-48, x+30, g-16) for x in (247, 283, 319)]), (133, 88, 55))
    c.put(c.mask(box(232, g-65, 368, g-58)), (83, 55, 39))
    deck_edge(c, 232, 368, g-64, (204, 153, 93))
    c.put(c.mask(box(316, g-70, 331, g-65)), (178, 154, 116))
    c.put(c.mask(lambda p: p.line([(318,g-69),(329,g-69)], 1)), (237, 218, 179))
    c.put(c.mask(lambda p: p.ellipse(340, g-68, 8, 3)), (87, 66, 38))
    c.put(c.mask(lambda p: p.ellipse(340, g-71, 6, 5)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(338, g-73, 2, 1.5)), (247, 217, 150))
    # Lantern shade and base; light is confined to the wall surface.
    c.light(c.mask(lambda p: p.ellipse(266, g-88, 41, 55), blur=15), GLOW, .24)
    c.put(c.mask(lambda p: (p.rect(260,g-69,272,g-65), p.rect(264,g-90,268,g-69))), (94, 71, 44))
    c.put(c.mask(lambda p: p.poly([(260,g-96),(272,g-96),(278,g-82),(254,g-82)])), (104, 81, 52))
    c.put(c.mask(lambda p: p.poly([(261,g-94),(271,g-94),(275,g-84),(257,g-84)])), (236, 197, 120))
    # Linen chest: its lid is the exact 448-unit platform.
    c.put(c.mask(box(368, 448, 448, g)), (71, 51, 38))
    planks(c, None, 372, 456, 444, g-4, (154, 115, 77), step=9, vertical=True, tag="inn_linen_chest")
    c.put(c.mask(lambda p: [p.rect(x, 452, x+4, g-2) for x in (372, 440)]), (102, 74, 48))
    c.put(c.mask(box(368, 448, 448, 455)), (110, 79, 49))
    deck_edge(c, 368, 448, 448, (219, 174, 110))
    c.put(c.mask(box(403, 453, 413, 466)), (80, 66, 49))
    c.put(c.mask(box(405, 455, 411, 461)), BRASS)
    # Gallery posts behind the cots, with joinery at the ceiling beam.
    for x in (476, 970, 1120):
        c.put(c.mask(box(x-5, 394, x+5, g)), (76, 53, 40))
        c.put(c.mask(box(x-3, 397, x+1, g-4)), (151, 113, 75))
        c.put(c.mask(box(x-7, 394, x+7, 400)), (97, 69, 46))
    # Guest privacy curtains hung on fixed rails. Their folds hang vertically.
    for x in (616, 856):
        c.put(c.mask(box(x-20, 396, x+20, 399)), (94, 92, 79))
        c.put(c.mask(lambda p: p.poly([(x-13,399),(x+9,399),(x+17,471),(x+6,474),(x-10,471)])), (82, 110, 115))
        c.put(c.mask(lambda p: [p.line([(x+d,400),(x+d+3,470)], 2.5) for d in (-8,0,8)]), (137, 162, 161))
        c.put(c.mask(lambda p: p.line([(x-10,467),(x+16,469)], 1.3)), (164, 182, 172))
    _inn_cots(c, (560, 680, 800, 920), g)
    for x in (622, 742, 862, 947):
        _inn_basin(c, x, g, 7)
    # Gallery stairs and landing: maintain all three original walk heights.
    boardwalk(c, 976, 1088, 448, g)
    # A fitted timber landing, with a solid top at the actual platform.
    c.put(c.mask(lambda p: [p.rect(x, 454, x+5, g-2) for x in (980, 1030, 1080)]), (86, 61, 43))
    c.put(c.mask(lambda p: [p.rect(x+1, 456, x+2, g-4) for x in (980, 1030, 1080)]), (188, 145, 93))
    c.put(c.mask(lambda p: [p.rect(986, yy, 1080, yy+3) for yy in (468, 488)]), (91, 66, 47))
    boardwalk(c, 464, 1264, 384, 397)
    c.put(c.mask(box(464, 388, 1264, 394)), (109, 78, 50))
    # Two upstairs guest-room doors. The door frames sit on the gallery.
    for x in (1130, 1200):
        c.put(c.mask(box(x-5, 283, x+45, 384)), (80, 57, 41))
        c.put(c.mask(box(x-2, 286, x+42, 384)), (211, 177, 124))
        c.put(c.mask(box(x+2, 290, x+38, 384)), (117, 78, 50))
        c.put(c.mask(lambda p: (p.rect(x+7, 297, x+33, 329), p.rect(x+7, 335, x+33, 376))), (79, 56, 41))
        c.put(c.mask(lambda p: (p.rect(x+9, 299, x+31, 327), p.rect(x+9, 337, x+31, 374))), (151, 103, 64))
        c.put(c.mask(lambda p: p.ellipse(x+32, 337, 2.4)), BRASS)
    # Open approaches at the linen chest and far stair remain visibly open.
    for xa, xb in ((484, 946), (1090, 1250)):
        xs = list(np.arange(xa+5, xb-3, 14))
        c.put(c.mask(lambda p: [p.rect(x, 350, x+3, 384) for x in xs]), (87, 61, 43))
        c.put(c.mask(lambda p: [p.rect(x, 354, x+1, 379) for x in xs]), (168, 126, 82))
        c.put(c.mask(box(xa, 348, xb, 353)), (83, 59, 43))
        c.put(c.mask(box(xa, 348, xb, 350)), (205, 164, 111))
    # Folded towels on a small linen shelf upstairs.
    c.put(c.mask(box(686, 352, 790, 357)), (170, 127, 80))
    for x in (694, 782):
        post(c, x, 356, 384, 5, TIMBER)
    for x, cloth in ((694, (111, 145, 153)), (727, (218, 199, 156)), (760, (157, 106, 87))):
        c.put(c.mask(box(x, 339, x+24, 352)), scale(cloth, .74))
        c.put(c.mask(box(x+1, 339, x+23, 343)), cloth)
        c.put(c.mask(box(x+1, 345, x+23, 348)), cloth)


# ---------------------------------------------------------------------------
# The Halfway Trestle
# ---------------------------------------------------------------------------

DECK = 640
PLANKS_X0, PLANKS_X1 = 1120, 1280
WEST_HATCH, EAST_HATCH = 544, 1792
HATCH_WIDTH = 64
INSPECTION_WALK = 848


def trestle_planks(c, k):
    """The trestle's loose boards: an object of their own, because they can give way."""
    ink, wood, edge = (55, 40, 33), (116, 80, 52), (174, 132, 87)
    # They deliberately do not form a solid-looking deck.
    for i,x in enumerate(range(PLANKS_X0,PLANKS_X1,20)):
        if i==4:
            continue
        dy=2+(i%3)*2
        pts=[(x+1,DECK+dy),(x+18,DECK+dy+2),(x+18,DECK+dy+12),(x+1,DECK+dy+10)]
        c.put(c.mask(lambda p:p.poly(pts)),ink)
        c.put(c.mask(lambda p:p.poly([(x+2,DECK+dy+1),(x+17,DECK+dy+3),(x+17,DECK+dy+8),(x+2,DECK+dy+6)])),edge if i%2 else wood)


def empty_engine_bay(c, k):
    """The shed of the Number 12, with no engine in it: its rails, its oil and
    the tools of its crew. The floor is at y 208."""
    w, floor = 448, 208
    k.ground = floor
    planks(c, None, 14, 40, w - 14, floor, scale(TIMBER, .62), step=16, vertical=True, tag="bay wall")
    wall = c.mask(box(14, 40, w - 14, floor))
    c.tone(wall * np.clip((90 - c.y) / 50, 0, 1), -.34)
    # The paler shape that an engine leaves on a wall in thirty years of smoke.
    clean = c.mask(lambda p: [p.rect(116, 116, 340, 172), p.rect(74, 92, 130, 172), p.rect(68, 86, 136, 94), p.poly([(296, 116), (292, 78), (318, 78), (314, 116)])], blur=3)
    c.tone(wall * (1 - clean), -.24)
    c.light(clean, (226, 200, 160), .1)
    # Tools on their nails, and an oil can on its shelf.
    for x, h in ((354, 40), (368, 52), (382, 34)):
        c.put(c.mask(lambda p: p.line([(x, 104), (x, 104 + h)], 3)), RAIL_IRON)
        c.put(c.mask(lambda p: p.ring(x, 104, 5, 2.4)), STEEL_LIGHT)
    c.put(c.mask(box(24, 128, 62, 132)), PLANK_LIGHT)
    c.put(c.mask(lambda p: p.poly([(30, 128), (33, 114), (45, 114), (48, 128)])), BRASS)
    c.put(c.mask(lambda p: p.line([(44, 118), (57, 108)], 2.4)), BRASS)
    # The rails go in and stop at the block. What dripped on them is still wet.
    c.put(c.mask(box(0, floor - 8, w - 40, floor)), scale(PLANK_DARK, .7))
    c.put(c.mask(lambda p: [p.rect(x, floor - 8, x + 12, floor - 3) for x in range(4, w - 50, 24)]), PLANK_DARK)
    c.put(c.mask(box(0, floor - 13, w - 40, floor - 8)), RAIL_IRON)
    c.put(c.mask(box(0, floor - 13, w - 40, floor - 11.4)), STEEL_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, floor - 5, r, 3) for x, r in ((128, 26), (206, 14), (262, 32))]), (24, 21, 24), .85)
    c.put(c.mask(box(w - 46, floor - 48, w - 30, floor)), PLANK_DARK)
    c.put(c.mask(box(w - 54, floor - 46, w - 46, floor - 30)), (150, 56, 44))
    # The posts, the roof, and the engine's number on its board.
    for x in (6, w - 20):
        planks(c, None, x, 30, x + 14, floor, TIMBER, step=14, vertical=True, tag=("bay post", x))
        c.put(c.mask(box(x, 30, x + 2, floor)), scale(TIMBER, .5))
    tin_roof(c, 0, 14, w, 40, "bay roof", TIN)
    c.put(c.mask(box(168, 44, 280, 76)), RAIL_INK)
    c.put(c.mask(box(171, 47, 277, 73)), RAIL_CREAM)
    rail_stencil(c, 184, 52, "NO 12", 17, RAIL_INK)
    # The notice, nailed over the bay's own timetable.
    c.put(c.mask(lambda p: p.poly([(76, 98), (134, 95), (136, 163), (79, 166)])), scale(RAIL_CREAM, .6))
    c.put(c.mask(lambda p: p.poly([(84, 93), (142, 96), (139, 164), (82, 161)])), (238, 234, 222))
    c.put(c.mask(lambda p: [p.ring(112, 110, 8, 2), p.ring(112, 110, 3.4, 1.6)]), (62, 84, 128))
    c.put(c.mask(lambda p: [p.rect(92, y, 92 + n, y + 2) for y, n in ((124, 40), (130, 36), (136, 41), (142, 28))]), (86, 82, 80))
    c.put(c.mask(lambda p: p.line([(92, 153), (104, 149), (112, 155), (126, 150)], 2)), (150, 48, 44))


# The trestle is built from pieces that repeat: one bent, one sway brace, two
# deck spans, one hatch, one hung walk and a length of track. Each is drawn
# where its first copy stands; the room's list says where the others are.
TRESTLE_INK=(55,40,33)
TRESTLE_WOOD=(116,80,52)
TRESTLE_EDGE=(174,132,87)
TRESTLE_IRON=(73,73,70)
GULCH_FLOOR=1500
TRESTLE_TIERS=(DECK+48,862,1074,1286,GULCH_FLOOR-18)


def trestle_bent(c, k):
    """One tapered, cross-braced timber tower on its two footings."""
    k.ground=GULCH_FLOOR; floor=GULCH_FLOOR; x=100
    def legs_at(y):
        spread=22+38*(y-DECK-32)/(floor-DECK-32)
        return x-spread,x+spread
    braces=[]; ties=[]; joints=[]
    for ya,yb in zip(TRESTLE_TIERS,TRESTLE_TIERS[1:]):
        la,ra=legs_at(ya); lb,rb=legs_at(yb)
        braces.extend([[(la,ya),(rb,yb)],[(ra,ya),(lb,yb)]])
        ties.append([(la-7,ya),(ra+7,ya)])
        joints.extend([(la,ya),(ra,ya)])
    for lines,wide,thin in ((braces,10,6),(ties,13,8)):
        c.put(c.mask(lambda p:[p.line(q,wide) for q in lines]),TRESTLE_INK)
        c.put(c.mask(lambda p:[p.line(q,thin) for q in lines]),TRESTLE_WOOD)
    legs=[[(a,DECK+32),(b,floor-10)] for a,b in zip(legs_at(DECK+32),legs_at(floor-10))]
    c.put(c.mask(lambda p:[p.line(q,19) for q in legs]),TRESTLE_INK)
    c.put(c.mask(lambda p:[p.line(q,14) for q in legs]),TRESTLE_WOOD)
    c.put(c.mask(lambda p:[p.line([(a-4,y) for a,y in q],3) for q in legs]),TRESTLE_EDGE)
    feet=[q[-1][0] for q in legs]
    c.put(c.mask(lambda p:[p.rect(x-19,floor-19,x+19,floor) for x in feet]),(85,75,64))
    c.put(c.mask(lambda p:[p.rect(x-17,floor-19,x+17,floor-15) for x in feet]),(149,132,107))
    c.put(c.mask(lambda p:[p.rect(x-10,floor-28,x+10,floor-17) for x in feet]),TRESTLE_IRON)
    c.put(c.mask(lambda p:[p.rect(x-9,y-8,x+9,y+8) for x,y in joints]),TRESTLE_IRON)
    rail_bolts(c,[(x+dx,y+dy) for x,y in joints for dx,dy in ((-5,-4),(5,4))],1.3)


def trestle_sway_brace(c, k):
    """The long braces behind two bents, falling to the right. Each second bay
    is the same piece turned round."""
    lines=[[(135,ya),(265,yb)] for ya,yb in zip(TRESTLE_TIERS[1:],TRESTLE_TIERS[2:])]
    c.put(c.mask(lambda p:[p.line(q,8) for q in lines]),(95,70,52))
    c.put(c.mask(lambda p:[p.line(q,3) for q in lines]),(133,101,69))


def _trestle_deck(c, a, b, rail_end):
    """Road deck: exposed joists, a deep fascia, and the handrail."""
    c.put(c.mask(box(a,DECK+24,b,DECK+49)),TRESTLE_INK)
    planks(c,None,a,DECK,b,DECK+32,PLANK,step=9,vertical=True,tag=('deck',a))
    c.put(c.mask(box(a,DECK+31,b,DECK+45)),TRESTLE_WOOD)
    c.put(c.mask(box(a,DECK+31,b,DECK+34)),TRESTLE_EDGE)
    c.put(c.mask(lambda p:[p.rect(x,DECK+36,x+7,DECK+48) for x in np.arange(a+12,b-5,38)]),TRESTLE_IRON)
    rail_bolts(c,[(x+3,DECK+39) for x in np.arange(a+12,b-5,38)],1.1)
    deck_edge(c,a,b,DECK,PLANK_LIGHT)
    posts=list(np.arange(a+8,rail_end-2,40))
    c.put(c.mask(lambda p:[p.rect(x-3,DECK-43,x+4,DECK+2) for x in posts]),TRESTLE_INK)
    c.put(c.mask(lambda p:[p.rect(x-2,DECK-42,x+1,DECK) for x in posts]),TRESTLE_EDGE)
    for yy in (DECK-38,DECK-20):
        c.put(c.mask(box(a,yy,rail_end,yy+5)),TRESTLE_INK)
        c.put(c.mask(box(a,yy,rail_end,yy+2)),TRESTLE_WOOD)
    rail_bolts(c,[(x,DECK-36) for x in posts],1)


def trestle_deck_end(c, k):
    """The span from the gulch's edge to a hatch."""
    _trestle_deck(c,0,WEST_HATCH,WEST_HATCH)


def trestle_deck_broken(c, k):
    """The span from a hatch to the broken middle: its rail has fallen in."""
    a,b=WEST_HATCH+HATCH_WIDTH,PLANKS_X0
    _trestle_deck(c,a,b,b-20)
    c.put(c.mask(lambda p:p.line([(b-20,DECK-36),(b+6,DECK-6)],5)),TRESTLE_INK)
    c.put(c.mask(lambda p:p.line([(b-20,DECK-37),(b+5,DECK-7)],2)),TRESTLE_EDGE)


def trestle_hatch(c, k):
    """Fixed grating and mounts at an inspection hatch."""
    hatch=WEST_HATCH
    grating(c,hatch,hatch+HATCH_WIDTH,DECK,rail=False)
    for x in (hatch+3,hatch+HATCH_WIDTH-3):
        c.put(c.mask(box(x-4,DECK-27,x+4,DECK)),TRESTLE_INK)
    rail_bolts(c,[(hatch+19,DECK+4),(hatch+45,DECK+4)],1.4)


def trestle_inspection_walk(c, k):
    """The walk hung under the deck: its top is the room's ledge."""
    a,b=WEST_HATCH-16,PLANKS_X0+16
    for x in (535,704,896,1088):
        girder(c,x,DECK+44,INSPECTION_WALK,7)
        c.put(c.mask(box(x-8,DECK+45,x+8,DECK+53)),TRESTLE_IRON)
        c.put(c.mask(box(x-8,INSPECTION_WALK-6,x+8,INSPECTION_WALK)),TRESTLE_IRON)
    c.put(c.mask(box(a,INSPECTION_WALK+6,b,INSPECTION_WALK+16)),STEEL_DARK)
    c.put(c.mask(box(a,INSPECTION_WALK+8,b,INSPECTION_WALK+10)),STEEL)
    grating(c,a,b,INSPECTION_WALK)


def gulch_track(c, k):
    """A length of the freight line on the gulch's floor. It tiles: ties each
    25 and stones each 20 meet at its ends."""
    floor,w=GULCH_FLOOR,800
    c.put(c.mask(box(0,floor,w,1536)),(120,76,54))
    c.put(c.mask(lambda p:[p.poly([(x,floor),(x+9,floor-5),(x+18,floor),(x+12,floor+4)]) for x in range(0,w,20)]),(104,82,64))
    c.put(c.mask(lambda p:[p.rect(x,floor-7,x+16,floor) for x in range(0,w,25)]),(79,57,43))
    c.put(c.mask(lambda p:(p.rect(0,floor-10,w,floor-6),p.rect(0,floor-3,w,floor))),TRESTLE_IRON)
    c.put(c.mask(lambda p:(p.rect(0,floor-10,w,floor-9),p.rect(0,floor-3,w,floor-2))),STEEL_LIGHT)


def trestle_stop_signal(c, k):
    """The stop semaphore over the bridge, with its rod and its lamp."""
    x=2000; top=400
    girder(c,x,top,DECK,10)
    c.put(c.mask(box(x-11,DECK-8,x+11,DECK)),TRESTLE_INK)
    c.put(c.mask(lambda p:p.poly([(x,416),(2070,413),(2070,429),(x,432)])),TRESTLE_INK)
    c.put(c.mask(lambda p:p.poly([(x+3,418),(2068,415),(2068,427),(x+3,430)])),(181,53,39))
    c.put(c.mask(box(2050,415,2057,428)),RAIL_CREAM)
    c.put(c.mask(lambda p:p.ellipse(x,424,10)),TRESTLE_INK)
    c.put(c.mask(lambda p:p.ellipse(x,424,6)),(230,76,44))
    c.put(c.mask(lambda p:p.ellipse(x-1,423,2)),(255,213,129))
    c.put(c.mask(lambda p:p.line([(x+6,429),(x+10,450),(x+10,DECK-32)],2)),TRESTLE_IRON)
    c.put(c.mask(lambda p:p.ellipse(x+10,DECK-32,4)),TRESTLE_IRON)
    rail_bolts(c,[(x,DECK-4),(x,top+5)],1.4)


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


# The Row's machinery uses enamel-painted iron, exposed steel and warm brass.
# These details are room artwork, not additional collision or platform shapes.
ROW_INK = (38, 36, 34)
ROW_IRON = (74, 87, 88)
ROW_PAINT = (99, 126, 123)
ROW_EDGE = (170, 185, 177)
ROW_COPPER = (169, 105, 64)
ROW_RED = (149, 68, 48)


def _row_beam(c, x0, x1, y, h, colour=ROW_IRON, *, walk=False):
    """Riveted structural channel, not a projected side face."""
    c.put(c.mask(box(x0, y, x1, y+h)), ROW_INK)
    c.put(c.mask(box(x0+1, y+1.2, x1-1, y+h-1)), colour)
    c.put(c.mask(box(x0+1, y+1, x1-1, y+3)), ROW_EDGE)
    if h >= 10:
        c.put(c.mask(box(x0+1, y+h-4, x1-1, y+h-2)), scale(colour, .65))
        rail_bolts(c, [(x, y+h/2) for x in np.arange(x0+7, x1-4, 35)], 1.15)
    if walk:
        c.put(c.mask(box(x0, y, x1, y+1.5)), STEEL_LIGHT)


def _row_column(c, x, y0, ground, width=18, colour=ROW_IRON):
    girder(c, x, y0, ground, width, colour)
    c.put(c.mask(box(x-width/2, y0, x-width/2+2, ground)), ROW_EDGE)
    c.put(c.mask(box(x+width/2-3, y0, x+width/2, ground)), ROW_INK)
    for y in np.arange(y0+10, ground-22, 55):
        c.put(c.mask(box(x-width/2, y, x+width/2, y+10)), scale(colour, .82))
        rail_bolts(c, [(x-width/2+4, y+5), (x+width/2-4, y+5)], 1.25)
    c.put(c.mask(box(x-width/2-6, ground-12, x+width/2+6, ground)), ROW_INK)
    c.put(c.mask(box(x-width/2-6, ground-12, x+width/2+6, ground-9)), ROW_EDGE)
    rail_bolts(c, [(x-width/2-2, ground-6), (x+width/2+2, ground-6)], 1.5)


def _row_sprocket(c, x, y, r, teeth, colour, *, spokes=0):
    """Use the existing toothed-wheel primitive, with a fitted axle hub."""
    toothed_gear(c, x, y, r, teeth, scale(colour, .48), hole=.36, spokes=spokes)
    toothed_gear(c, x, y, r-1.4, teeth, colour, hole=.36, spokes=spokes)
    if not spokes:
        c.put(c.mask(lambda p: p.ring(x,y,r*.61,1.1)), scale(colour,.63))
        rail_bolts(c, [(x+r*.48*math.cos(a),y+r*.48*math.sin(a))
                       for a in np.linspace(0, math.tau, 5, endpoint=False)], max(.65,r*.035))
    c.put(c.mask(lambda p: p.ellipse(x, y, r*.19)), ROW_INK)
    c.put(c.mask(lambda p: p.ellipse(x-.5, y-.5, r*.095)), ROW_EDGE)


def sprocket_arch(c, k):
    """A riveted steel entrance with a large cast-brass sprocket crest."""
    g = RIM
    k.ground = g
    # Gusseted feet and upper brackets make the span structurally plausible.
    for x, side in ((80, 1), (400, -1)):
        _row_column(c,x,414,g,20)
        c.put(c.mask(lambda p: p.poly([(x+side*7,469),(x+side*46,469),
                                       (x+side*7,508)])),ROW_INK)
        c.put(c.mask(lambda p: p.poly([(x+side*11,473),(x+side*35,473),
                                       (x+side*11,496)])),ROW_IRON)
        rail_bolts(c,[(x+side*14,479),(x+side*14,491)],1.3)
    # True triangulated bays, individual gussets and two continuous chords.
    nodes = list(range(80,401,40))
    c.put(c.mask(lambda p: [p.line([(a,427 if i%2==0 else 461),
                                      (b,461 if i%2==0 else 427)],6)
                            for i,(a,b) in enumerate(zip(nodes,nodes[1:]))]),ROW_INK)
    c.put(c.mask(lambda p: [p.line([(a,427 if i%2==0 else 461),
                                      (b,461 if i%2==0 else 427)],3)
                            for i,(a,b) in enumerate(zip(nodes,nodes[1:]))]),ROW_PAINT)
    _row_beam(c,68,412,416,12)
    _row_beam(c,68,412,460,13)
    rail_bolts(c,[(x,y) for x in nodes for y in (422,466)],1.7)
    # Curved crown, enclosed mounting plate and paired toothed wheels.
    crown=[(156,416),(172,400),(204,400),(216,371),(264,371),
           (276,400),(308,400),(324,416),(308,449),(172,449)]
    c.put(c.mask(lambda p: p.poly(crown)),ROW_INK)
    c.put(c.mask(lambda p: p.poly([(160,416),(174,404),(206,404),(219,375),
                                    (261,375),(274,404),(306,404),(320,416),
                                    (305,445),(175,445)])),ROW_PAINT)
    c.put(c.mask(lambda p: p.line(crown[:7],1.8)),ROW_EDGE)
    _row_sprocket(c,240,409,33,12,(196,147,65),spokes=5)
    _row_sprocket(c,285,428,16,9,(168,118,63))
    for x in (186,294):
        rail_bolts(c,[(x,408),(x,442)],1.5)
    # Lamp cages mounted to the uprights, not to the air.
    for x in (80,400):
        c.put(c.mask(box(x-14,486,x+14,492)),ROW_INK)
        wall_lantern(c,x,509)
        c.put(c.mask(lambda p: p.line([(x-6,503),(x-6,518),(x+6,518),(x+6,503)],1.5)),ROW_INK)


def hettie_garage(c, k):
    """Open repair workshop with its exact authored platform elevations."""
    g = RIM
    k.ground = g
    # Upper weatherboards and a recessed, darker repair bay below the sign.
    planks(c,None,500,236,1100,g,(89,76,61),step=14,tag="garage_back")
    c.put(c.mask(box(536,405,1064,g)),(43,45,43))
    bay=planks(c,None,540,410,1060,g,(72,64,53),step=18,vertical=True,tag="garage_bay")
    c.tone(bay*np.clip((1-(c.y-410)/230),0,1),-.21)
    c.put(c.mask(box(540,594,1060,g)),(58,56,51))
    siding(c,490,230,540,g,SIDING_GREY,"gar_l")
    siding(c,1060,230,1110,g,SIDING_GREY,"gar_r")
    # A folded-metal cornice and steel-framed upper story.
    tin_roof(c,480,220,1120,238,"garage_roof",(118,129,127))
    _row_beam(c,480,1120,234,14,ROW_PAINT)
    for x in (510,1090):
        _row_column(c,x,248,g,24)
    for x in (640,976):
        shop_window(c,k,x,276,104,64,("garage_high",x),trim=(187,168,130),lit=.25)
    # Worn enamel signage at the authored Hettie Gimbal sign location.
    c.put(c.mask(box(566,355,994,405)),ROW_INK)
    signboard(c,572,360,988,400,(49,75,72),(190,163,107),"garage_sign",accent=None)
    _row_beam(c,536,1064,405,14,ROW_PAINT)
    # Central upper medallion: wrench and cog, not a redundant text label.
    _row_sprocket(c,808,294,30,12,(152,120,68),spokes=5)
    c.put(c.mask(lambda p: p.line([(790,317),(827,273)],7)),ROW_INK)
    c.put(c.mask(lambda p: p.line([(790,317),(827,273)],4.2)),ROW_EDGE)
    c.put(c.mask(lambda p: p.ring(790,317,7,3)),ROW_EDGE)
    c.put(c.mask(lambda p: p.line([(823,275),(824,267),(833,266)],4)),ROW_EDGE)
    # The left workbench and slotted tool board. Tools remain behind the
    # traversable worktop at y=592.
    machine_panel(c,548,432,658,546,(103,83,62),bolts=True)
    c.put(c.mask(lambda p: [p.ellipse(x,y,.8) for x in range(557,651,9) for y in range(441,543,9)]), (67,55,44),.8)
    # Spanners with open jaws, a mallet, a screwdriver and a hacksaw.
    for x,y,l in ((566,451,48),(585,461,61),(602,447,36)):
        c.put(c.mask(lambda p: p.line([(x,y),(x+6,y+l)],4.2)),ROW_INK)
        c.put(c.mask(lambda p: p.line([(x,y),(x+6,y+l)],2.5)),ROW_EDGE)
        c.put(c.mask(lambda p: p.ring(x+6,y+l,4,1.8)),ROW_EDGE)
        c.put(c.mask(lambda p: p.line([(x-4,y-5),(x-3,y+2),(x+4,y+1),(x+4,y-5)],2.8)),ROW_EDGE)
    c.put(c.mask(lambda p: p.line([(624,454),(626,505)],4)),(174,113,61))
    c.put(c.mask(box(614,447,636,456)),ROW_INK)
    c.put(c.mask(box(614,447,636,450)),ROW_EDGE)
    c.put(c.mask(lambda p: p.line([(636,521),(648,521),(648,489),(637,489),(637,518)],2.7)),ROW_EDGE)
    c.put(c.mask(lambda p: p.line([(637,489),(637,518)],1.2)),ROW_INK)
    # Small cabinets, oil tins and vice; no change to the workbench ledge.
    for x in (550,650): _row_column(c,x,600,g,10)
    machine_panel(c,558,604,641,632,ROW_PAINT)
    for y in (613,624):
        c.put(c.mask(box(563,y,636,y+1)),ROW_INK)
        c.put(c.mask(box(590,y-4,608,y-2)),ROW_EDGE)
    _row_beam(c,544,656,592,10,(123,90,57),walk=True)
    c.put(c.mask(box(558,579,582,592)),ROW_INK)
    c.put(c.mask(box(554,573,565,585)),ROW_EDGE)
    c.put(c.mask(box(576,573,586,585)),ROW_EDGE)
    c.put(c.mask(lambda p: p.line([(565,583),(591,583)],3)),ROW_COPPER)
    c.put(c.mask(lambda p: p.line([(589,577),(589,589)],2)),ROW_EDGE)
    c.put(c.mask(box(615,575,631,591)),ROW_RED)
    c.put(c.mask(lambda p: p.line([(620,575),(623,568),(633,566)],2.5)),BRASS)
    # A proper steel A-frame hoist. Both the beam's top and the catwalk
    # remain on the map's y=512 and y=496 walk lines.
    for x in (690,950):
        _row_column(c,x,512,g,12)
        direction=1 if x==690 else -1
        c.put(c.mask(lambda p: p.poly([(x,526),(x+direction*30,526),(x,556)])),ROW_INK)
        c.put(c.mask(lambda p: p.poly([(x+direction*4,530),(x+direction*21,530),(x+direction*4,548)])),ROW_PAINT)
        rail_bolts(c,[(x+direction*7,534)],1.3)
    _row_beam(c,672,960,512,14,ROW_PAINT,walk=True)
    # Hoist trolley, chain reeving and a latched hook on the lifting eye.
    machine_panel(c,778,526,822,542,ROW_RED)
    for x in (787,813):
        c.put(c.mask(lambda p: p.ellipse(x,530,4)),ROW_INK)
        c.put(c.mask(lambda p: p.ellipse(x,530,2.4)),ROW_EDGE)
    c.put(c.mask(lambda p: [p.ellipse(800+(i%2)*.8,545+i*4.5,2.5,3.4) for i in range(6)]),ROW_INK)
    c.put(c.mask(lambda p: [p.ellipse(799.5+(i%2)*.8,545+i*4.5,1.2,2.0) for i in range(6)]),ROW_EDGE)
    c.put(c.mask(lambda p: p.line([(800,569),(800,577),(805,581),(809,577),(808,573)],3.8)),ROW_INK)
    c.put(c.mask(lambda p: p.line([(799.5,569),(799.5,577),(804.5,580),(808.3,577)],1.6)),ROW_EDGE)
    # Four-cylinder space-freighter engine, suspended clear of the ground.
    machine_panel(c,757,586,845,618,(99,112,110))
    for x in (767,787,807,827):
        c.put(c.mask(box(x-5,577,x+5,592)),ROW_INK)
        c.put(c.mask(box(x-3,578,x+3,590)),ROW_EDGE)
        c.put(c.mask(box(x-7,585,x+7,593)),ROW_IRON)
        c.put(c.mask(lambda p: [p.rect(x-6,y,x+6,y+1.5) for y in (594,599,604)]),ROW_INK)
        rail_bolts(c,[(x,613)],1.2)
    c.put(c.mask(box(793,583,804,588)),ROW_INK)
    c.put(c.mask(lambda p: p.ring(799,581,4.5,2.2)),ROW_EDGE)
    pipe(c,[(761,610),(751,610),(751,596),(738,596)],4,ROW_COPPER)
    pipe(c,[(843,592),(854,592),(854,616),(864,616)],4,ROW_COPPER)
    machine_panel(c,781,608,821,626,ROW_PAINT)
    c.put(c.mask(box(788,613,814,621)),(42,58,57))
    c.put(c.mask(lambda p: [p.rect(x,615,x+3,619) for x in (791,797,803)]),NEON_TEAL,.8)
    # Parts shelves at the right; a separate spare motor on the trolley.
    for y in (446,482):
        _row_beam(c,969,1053,y,6,ROW_IRON)
    _row_sprocket(c,990,434,12,10,(155,122,69))
    _row_sprocket(c,1029,433,14,11,(123,135,128),spokes=4)
    for x in (980,1000,1020):
        c.put(c.mask(box(x,461,x+13,481)),(73,94,91))
        c.put(c.mask(box(x+2,461,x+11,465)),ROW_EDGE)
        c.put(c.mask(box(x+3,469,x+10,474)),(207,181,126))
    for x in (1008,1176): _row_column(c,x,502,g,12)
    grating(c,992,1200,496)
    _row_beam(c,992,1200,496,8,ROW_IRON,walk=True)
    # The top of the trolley is the walk line y=592.
    for x in (954,1014):
        girder(c,x,598,g-13,6,ROW_IRON)
        rail_wheel(c,x,g,8,ROW_IRON,spokes=4)
    _row_beam(c,944,1024,592,8,ROW_IRON,walk=True)
    c.put(c.mask(lambda p: p.line([(957,603),(1011,624)],3)),ROW_PAINT)
    c.put(c.mask(lambda p: p.line([(1011,603),(957,624)],3)),ROW_PAINT)
    _row_sprocket(c,1040,609,24,14,(139,106,57),spokes=5)
    # Surface-mounted power supply, conduits and two illuminated work lamps.
    pipe(c,[(548,420),(548,425),(658,425),(658,445)],2.2,ROW_COPPER)
    pipe(c,[(1056,423),(1056,549),(1040,549)],2.2,ROW_COPPER)
    machine_panel(c,1022,539,1052,565,ROW_PAINT)
    c.put(c.mask(lambda p: p.ellipse(1037,548,3)),NEON_TEAL)
    c.put(c.mask(box(1030,556,1044,559)),ROW_INK)
    for x in (681,939):
        c.put(c.mask(lambda p: p.line([(x,419),(x,441)],2.5)),ROW_INK)
        c.put(c.mask(lambda p: p.poly([(x-12,448),(x-6,438),(x+6,438),(x+12,448)])),ROW_IRON)
        c.put(c.mask(box(x-8,448,x+8,451)),(250,218,151))
        c.light(c.mask(lambda p: p.ellipse(x,451,14,7),blur=5),GLOW,.16)


def parts_yard(c, k):
    """Salvage racks and a refurbished horizontal pressure vessel."""
    g = RIM
    k.ground = g
    # Under-deck shelves leave the two y=576 walk surfaces unobstructed.
    for x0,x1 in ((1216,1312),(1488,1584)):
        for x in (x0+8,x1-8): _row_column(c,x,582,g,8)
        _row_beam(c,x0,x1,615,7,ROW_IRON)
        for x in range(x0+16,x1-13,23):
            machine_panel(c,x-8,622,x+8,637,(104,96,76),bolts=False)
            c.put(c.mask(box(x-6,625,x+6,628)),(171,154,115))
        grating(c,x0,x1,576,rail=False)
        _row_beam(c,x0,x1,576,8,ROW_IRON,walk=True)
    # Stand, triangulation, drain line and pressure vessel saddles.
    for x in (1328,1472):
        _row_column(c,x,570,g,13)
        c.put(c.mask(box(x-16,575,x+16,586)),ROW_INK)
        rail_bolts(c,[(x-9,580),(x+9,580)],1.5)
    x_brace(c,1330,1470,586,625,ROW_IRON,4)
    _row_beam(c,1325,1475,627,7,ROW_IRON)
    pipe(c,[(1458,576),(1458,600),(1418,600),(1418,625)],4,ROW_COPPER)
    machine_valve(c,1440,600,7)
    # Pressure vessel stays within the original solid x=1312..1488,
    # y=528..576. Rounded end seams are drawn on the front face only.
    c.put(c.mask(box(1312,528,1488,576)),ROW_INK)
    m=c.mask(box(1314,530,1486,574))
    c.put(m,ROW_PAINT)
    c.tone(m*np.clip((c.y-542)/30,-.45,1),-.27)
    c.put(c.mask(box(1314,533,1486,537)),ROW_EDGE,.65)
    for x in (1327,1473):
        c.put(c.mask(box(x-6,530,x+6,574)),ROW_INK)
        c.put(c.mask(box(x-4,531,x+4,573)),ROW_IRON)
        c.put(c.mask(box(x-4,531,x-2,573)),ROW_EDGE)
        rail_bolts(c,[(x,y) for y in (538,550,567)],1.1)
    # Bolted hatch, pressure indicator and manufacturer's plate.
    c.put(c.mask(lambda p: p.ellipse(1371,552,17)),ROW_INK)
    c.put(c.mask(lambda p: p.ellipse(1371,552,15)),ROW_IRON)
    c.put(c.mask(lambda p: p.ring(1371,552,12,1.2)),ROW_EDGE)
    rail_bolts(c,[(1371+12*math.cos(a),552+12*math.sin(a)) for a in np.linspace(0,math.tau,8,endpoint=False)],1.0)
    machine_gauge(c,1445,550,11)
    machine_panel(c,1398,545,1425,563,ROW_COPPER)
    c.put(c.mask(lambda p: [p.rect(1404,y,1419,y+1) for y in (550,554,558)]),ROW_INK)
    deck_edge(c,1312,1488,528,ROW_EDGE)
    pipe(c,[(1400,528),(1400,503),(1419,492)],5,ROW_COPPER)
    c.put(c.mask(box(1392,521,1408,528)),ROW_INK)
    machine_valve(c,1400,506,8)
    # Stand of actual spare tools: the left one is separate from the
    # traversable rack. The right bench has a vice beneath its top edge.
    for x in (1194,1266): post(c,x,580,g,6,TIMBER)
    c.put(c.mask(box(1188,567,1216,576)),PLANK_DARK)
    _row_beam(c,1188,1216,576,9,(119,87,57))
    # Four spare pipe ends mounted in a low bin rather than floating rods.
    for x,y in ((1176,552),(1188,542),(1201,550)):
        c.put(c.mask(lambda p: p.line([(x,y),(x+7,566)],5)),ROW_INK)
        c.put(c.mask(lambda p: p.line([(x,y),(x+7,566)],3)),ROW_EDGE)
        c.put(c.mask(lambda p: p.ring(x,y,4,2)),ROW_IRON)
    c.put(c.mask(box(1169,560,1214,581)),ROW_INK)
    c.put(c.mask(box(1171,562,1212,578)),ROW_PAINT)
    rail_bolts(c,[(1175,566),(1208,566)],1.2)
    # A crate and spare wheels in the open bay below the right bench.
    cargo_crate(c,1504,594,1567,g,PLANK_LIGHT,stencil=False)
    for x,y,r,colour in ((1180,618,18,(127,82,46)),(1530,617,21,(133,143,132)),
                           (1558,629,10,(153,96,55))):
        _row_sprocket(c,x,y,r,10,colour,spokes=4 if r>12 else 0)
    machine_panel(c,1240,589,1289,613,ROW_PAINT)
    c.put(c.mask(lambda p: p.line([(1255,590),(1255,584),(1274,584),(1274,590)],2.5)),ROW_INK)
    c.put(c.mask(box(1261,600,1268,605)),BRASS)


def rolling_gate(c, k):
    """Heavy powered roll-up shutter with guide rails and a locking beam."""
    g = RIM
    k.ground = g
    # The shutter is formed from horizontal interlocking steel slats, not
    # vertically corrugated roof sheets. All markings are masked to its face.
    gate=c.mask(box(1668,340,1966,g))
    c.put(gate,(104,112,111))
    c.tone(gate*(c.noise("rolling_gate_slats",10,7,2)-.5),.16)
    for y in np.arange(350,g-21,14):
        c.put(c.mask(box(1668,y,1966,y+2))*gate,ROW_INK,.85)
        c.put(c.mask(box(1668,y+2,1966,y+4))*gate,(169,180,174),.9)
        c.put(c.mask(box(1668,y+11,1966,y+13))*gate,(73,78,76),.65)
    # Restrained rust at the fixed guides and panel joints, clipped to steel.
    rust=c.noise("rolling_gate_weather",12,4,2)
    c.put(gate*np.clip((rust-.69)*2.2,0,1)*np.clip((c.y-460)/180,0,1),RUST,.65)
    # Raised enamel sign field in the existing stocktake sign's vicinity.
    signboard(c,1678,390,1922,431,(67,77,76),(169,158,128),"stocktake_sign")
    # A proper bottom seal, lock catches and an uninterrupted stripe band.
    _row_beam(c,1668,1966,g-43,40,ROW_IRON)
    band=c.mask(box(1670,g-39,1964,g-22))
    c.put(band,HAZARD)
    c.put(c.mask(lambda p: [p.poly([(x,g-39),(x+12,g-39),(x+29,g-22),(x+17,g-22)])
                            for x in np.arange(1640,1965,30)])*band,ROW_INK)
    for x in (1701,1933):
        machine_panel(c,x-12,g-19,x+12,g-4,ROW_PAINT)
        c.put(c.mask(box(x-4,g-15,x+4,g-6)),ROW_INK)
    # Deep side guide channels and a riveted roll drum housing.
    for x in (1660,1974):
        _row_column(c,x,330,g,18,ROW_PAINT)
        c.put(c.mask(box(x-3,351,x+3,g-12)),ROW_INK)
        c.put(c.mask(box(x-2,351,x-.5,g-12)),ROW_EDGE)
    machine_panel(c,1648,320,1986,352,ROW_PAINT)
    c.put(c.mask(box(1654,325,1980,329)),ROW_EDGE)
    for x in (1694,1940):
        c.put(c.mask(lambda p: p.ellipse(x,336,10)),ROW_INK)
        c.put(c.mask(lambda p: p.ring(x,336,7,2)),ROW_EDGE)
        rail_bolts(c,[(x,336)],2)
    # Electric drive, terminal junction and steel conduit, all attached.
    machine_panel(c,1949,355,1986,385,ROW_IRON)
    c.put(c.mask(lambda p: [p.rect(x,360,x+2,380) for x in range(1955,1982,5)]),ROW_EDGE,.85)
    pipe(c,[(1974,385),(1974,442),(1951,442),(1951,464)],2,ROW_COPPER)
    machine_panel(c,1937,454,1964,491,ROW_PAINT)
    c.put(c.mask(lambda p: p.ellipse(1950,465,4)),ROW_RED)
    c.put(c.mask(lambda p: p.ellipse(1950,478,3)),(91,166,143))
    # Caged amber warning lamp mounted to the housing.
    c.put(c.mask(box(1804,352,1830,358)),ROW_INK)
    c.put(c.mask(lambda p: p.arch(1808,355,1826,373)),ROW_INK)
    c.put(c.mask(lambda p: p.arch(1811,357,1823,370)),(229,166,64))
    c.put(c.mask(lambda p: [p.line([(x,360),(x,371)],1.4) for x in (1813,1817,1821)]),ROW_INK)
    c.light(c.mask(lambda p: p.ellipse(1817,366,18,12),blur=6),GLOW,.22)


# ---------------------------------------------------------------------------
# The Number 9 freight
# ---------------------------------------------------------------------------

UNDER, RAIL = 672, 720


def track(c, w):
    """Side-on track bed with repeatable rail section and speed-softened ties."""
    # Continuous horizontal bands cross the room seams at the same heights.
    c.put(c.mask(box(0, RAIL+6, w, RAIL+32)), (99,79,65))
    c.put(c.mask(box(0, RAIL+6, w, RAIL+12)), (119,94,74))
    c.put(c.mask(box(0, RAIL+25, w, RAIL+32)), (81,65,56))
    # Low contrast, elongated ballast flecks imply motion without losing the rail.
    rng=c.rand("ballast",w)
    stones=[(rng.uniform(0,w),rng.uniform(RAIL+13,RAIL+29),rng.uniform(3,18),rng.uniform(.8,2.8)) for _ in range(int(w/10))]
    c.put(c.mask(lambda p:[p.ellipse(x,y,rx,ry) for x,y,rx,ry in stones],blur=1.25),(146,118,91),.65)
    ties=list(range(0,w,40))
    c.put(c.mask(lambda p:[p.rect(x-12,RAIL+5,x+24,RAIL+14) for x in ties],blur=1.1),(55,43,36))
    c.put(c.mask(lambda p:[p.rect(x-10,RAIL+5,x+18,RAIL+8) for x in ties],blur=.8),(158,121,81),.65)
    # Rail top remains at y=720, at the wheels' contact plane.
    c.put(c.mask(box(0,RAIL,w,RAIL+3)),(58,57,57))
    c.put(c.mask(box(0,RAIL,w,RAIL+1.5)),(217,213,201))
    c.put(c.mask(box(0,RAIL+3,w,RAIL+7)),(97,99,101))
    c.put(c.mask(box(0,RAIL+7,w,RAIL+9)),(54,52,50))
    c.put(c.mask(box(0,RAIL+7,w,RAIL+8)),(156,147,130))
    joints=list(range(120,w-8,240))
    c.put(c.mask(lambda p:[p.rect(x-8,RAIL+3,x+8,RAIL+7) for x in joints]),RAIL_IRON)
    rail_bolts(c,[(x+d,RAIL+5) for x in joints for d in (-5,5)],.7)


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
    # The rear deck is open at the rail crossing.
    car_body(c, 32, 128, 608, colour, "rear_deck")
    deck_edge(c, 32, 128, 608, RAIL_EDGE)
    c.put(c.mask(lambda p: p.line([(40, 608), (40, 558), (128, 558)], 4)), RAIL_INK)
    c.put(c.mask(box(39, 556, 128, 558)), RAIL_EDGE)
    c.put(c.mask(box(41, 580, 128, 583)), RAIL_IRON)
    car_body(c, 128, 480, 512, colour, "caboose")
    c.put(c.mask(box(128, 512, 480, 523)), (72, 38, 32))
    deck_edge(c, 128, 480, 512, (201, 135, 111))
    # Three trimmed, inset windows and a narrow band of gold paint.
    for cx in (185, 300, 415):
        c.put(c.mask(box(cx - 23, 544, cx + 23, 594)), (64, 38, 32))
        k.window(cx, 548, 36, 40, "rect", lit=0.5, frame=RAIL_CREAM, opening=True, tag=("cab_w", cx))
        c.put(c.mask(box(cx - 24, 590, cx + 24, 594)), (190, 141, 99))
    c.put(c.mask(box(136, 602, 472, 604)), (194, 149, 91), 0.85)
    planks(c, None, 160, 448, 300, 512, colour, step=10, vertical=True, tag="cupola")
    c.put(c.mask(box(152, 444, 308, 452)), (60, 30, 26))
    c.put(c.mask(box(160, 506, 300, 512)), (77, 42, 34))
    deck_edge(c, 160, 300, 448, (210, 140, 120))
    for cx in (195, 265):
        k.window(cx, 466, 30, 26, "rect", lit=0.6, frame=RAIL_CREAM, opening=True, tag=("cupola_w", cx))
    # A red reflector marks the end post.
    c.put(c.mask(box(32, 562, 48, 578)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(40, 570, 5, 6)), (205, 56, 35))
    c.put(c.mask(lambda p: p.line([(461, 539), (461, 604)], 3.0)), RAIL_EDGE)
    wheels(c, 32, 480, tag="caboose")
    car_lettering(c, 330, 630, "N9-00")
    freight_gangway(c, 480, 544)


def box_car(x0, x1, top, colour, tag, wheeled=True, number="N9-04"):
    def draw(c, k):
        k.ground = RAIL
        car_body(c, x0, x1, top, colour, tag)
        mid = (x0 + x1) / 2
        sliding_door(c, mid - 50, mid + 50, top + 20, UNDER - 10, colour)
        car_lettering(c, x0 + 40, top + 30, number)
        c.put(c.mask(box(x0 + 40, top + 47, x0 + 95, top + 49)), RAIL_CREAM, 0.6)
        c.put(c.mask(lambda p: [p.rect(x, top + 6, x + 2, top + 10) for x in np.arange(x0 + 20, x1 - 20, 40)]), scale(colour, 0.5), 0.7)
        wheels(c, x0, x1, tag=tag, wheeled=wheeled)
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
        if gangway_end is not None:
            # The gangway ladder is tied to the end of the roof and to the
            # deck by short mounting brackets.
            lx = (x1 + gangway_end) / 2 - 8
            for yy in (roof + 10, 602):
                c.put(c.mask(box(x1 - 5, yy, lx + 16, yy + 3)), RAIL_INK)
                c.put(c.mask(box(x1 - 5, yy, lx + 16, yy + 1)), RAIL_EDGE)
        wheels(c, x0, x1, tag=tag)
        if gangway_end is not None:
            freight_gangway(c, x1, gangway_end)
    return draw


def loading_car_outside(x0, x1, colour, tag, roof=480, platform=0):
    """The near side of a loading car, over the cutaway that `loading_car`
    draws. Its ladder, gangway and wheels are the cutaway's."""
    def draw(c, k):
        k.ground = RAIL
        car_body(c, x0, x1, roof, colour, tag)
        # The sill and the couplers on it are the cutaway's.
        if platform:
            for left in (x0, x1 - platform):
                c.cut(c.mask(box(left, roof, left + platform, 608)))
        c.alpha = np.where(c.y < UNDER - 16, c.alpha, 0).astype(c.alpha.dtype)
        car_lettering(c, x0 + 36, 626, "N9-0" + tag[-1])
        c.put(c.mask(box(x0 + 36, 641, x0 + 84, 643)), RAIL_CREAM, 0.5)
        # The slatted vents under the roof, at each end.
        for x in (x0 + 58, x1 - 106):
            c.put(c.mask(box(x, roof + 20, x + 48, roof + 44)), scale(colour, 0.45))
            c.put(c.mask(lambda p: [p.rect(x + 3, y, x + 45, y + 2.4) for y in np.arange(roof + 23, roof + 42, 5)]), scale(colour, 0.9))
    return draw


def flat_car(x0, x1, stacks, tag, open_west=False, open_east=False, wheeled=True):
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
            wheels(c, x0, x1, tag=tag, west=True, east=False, wheeled=wheeled)
            rail_truck(c, x1 - 70, wheeled=wheeled)
        else:
            wheels(c, x0, x1, tag=tag, west=False, east=True, wheeled=wheeled)
    return draw


def loose_crate(c, k):
    """Moving freight crate, sharing the train's slatted crate construction."""
    freight_crate(c,0,0,64,64,PLANK_LIGHT)
    c.put(c.mask(lambda p:[p.poly([(x,y),(x+sx*12,y),(x+sx*12,y+sy*4),(x+sx*4,y+sy*4),(x+sx*4,y+sy*12),(x,y+sy*12)]) for x,sx in ((1,1),(63,-1)) for y,sy in ((1,1),(63,-1))]),RAIL_INK)
    rail_bolts(c,[(x,y) for x in (4,60) for y in (4,60)],1.2)
    c.put(c.mask(box(38,42,57,54)),(62,53,43))
    c.put(c.mask(box(40,44,55,52)),RAIL_CREAM)
    c.put(c.mask(lambda p:[p.rect(42,y,52-(i%2)*3,y+1) for i,y in enumerate((46,49))]),RAIL_IRON)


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
    # Bolted manway cover, pipe valve and railway markings.
    c.put(c.mask(box(620, 512, 700, 520)), RAIL_INK)
    deck_edge(c, 620, 700, 512, RAIL_EDGE)
    rail_bolts(c, [(x, 523) for x in (627, 643, 660, 677, 693)], 1.3)
    c.put(c.mask(box(640, 537, 680, 542)), RAIL_INK)
    c.put(c.mask(lambda p: p.ring(660, 540, 9, 2)), (173, 130, 65))
    c.put(c.mask(lambda p: p.line([(653, 540), (667, 540)], 1.8)), RAIL_EDGE)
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
    # Riveted rear draft gear and the coupler attached to the tender sill.
    c.put(c.mask(box(880,UNDER-8,916,UNDER+12)),RAIL_INK)
    c.put(c.mask(box(882,UNDER-6,912,UNDER+8)),RAIL_IRON)
    c.put(c.mask(box(858,UNDER+3,903,UNDER+10)),RAIL_INK)
    c.put(c.mask(box(860,UNDER+4,900,UNDER+6)),RAIL_EDGE)
    c.put(c.mask(box(854,UNDER+1,868,UNDER+13)),RAIL_INK)
    rail_bolts(c,[(888,UNDER-3),(905,UNDER-3),(888,UNDER+6)],1.3)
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
        # A dome of the boiler: a flared foot, a banded barrel, a lid that a
        # body stands on.
        m, half = (x0 + x1) / 2, (x1 - x0) / 2
        for grow, tone in ((3, RAIL_INK), (0, BRASS)):
            c.put(c.mask(lambda p: (p.poly([(m - half + 7 - grow, top + 6), (m + half - 7 + grow, top + 6), (m + half - 7 + grow, 498), (m + half + grow, 512), (m - half - grow, 512), (m - half + 7 - grow, 498)]),
                                    p.rect(x0 - 1, top + 3 - grow, x1 + 1, top + 10 + grow))), tone)
        c.put(c.mask(box(m + half * .35, top + 11, m + half - 7, 500)), scale(BRASS, .76))
        c.put(c.mask(box(m - half + 12, top + 15, m - half + 18, 492)), (250, 226, 160))
        c.put(c.mask(lambda p: [p.rect(x0 + 5, y, x1 - 5, y + 3) for y in (top + 18, 492)]), RAIL_INK)
        rail_bolts(c, [(x, 507) for x in np.arange(x0 + 8, x1 - 4, 12)], 1.6)
        deck_edge(c, x0, x1, top, (240, 210, 140))
    c.put(c.mask(lambda p: (p.rect(2040, 392, 2100, 512), p.rect(2030, 384, 2110, 400))), (40, 38, 42))
    c.put(c.mask(box(2047, 400, 2051, 510)), (111, 105, 104))
    c.put(c.mask(box(2036, 397, 2104, 402)), RAIL_IRON)
    c.put(c.mask(box(2033, 499, 2107, 511)), (85, 75, 67))
    rail_bolts(c, [(x, 506) for x in (2040, 2058, 2082, 2100)], 1.6)
    deck_edge(c, 2030, 2110, 384, (110, 108, 112))
    # Its smoke moves: `frontier_rustler_smoke`.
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


def _yard_rail(c, x0, x1, y, *, distant=False):
    """Side-on rail, fishplates and sleepers at the existing rail height."""
    sleeper = (84, 67, 54) if distant else (103, 78, 55)
    edge = (124, 116, 104) if distant else (182, 176, 158)
    xs = list(np.arange(x0 + 2, x1 - 10, 24))
    c.put(c.mask(lambda p: [p.rect(x, y + 2, min(x+17,x1), y+10) for x in xs]), RAIL_INK)
    c.put(c.mask(lambda p: [p.rect(x+1, y+3, min(x+15,x1), y+8) for x in xs]), sleeper)
    c.put(c.mask(lambda p: [p.rect(x+1, y+3, min(x+15,x1), y+4) for x in xs]), scale(sleeper,1.3))
    c.put(c.mask(box(x0,y,x1,y+4)), RAIL_INK)
    c.put(c.mask(box(x0,y,x1,y+1.5)), edge)
    c.put(c.mask(box(x0,y+3,x1,y+4)), RAIL_IRON)
    joints = list(np.arange(x0+118,x1-10,144))
    c.put(c.mask(lambda p: [p.rect(x-7,y+1,x+7,y+4) for x in joints]), RAIL_IRON)
    rail_bolts(c, [(x+d,y+2.5) for x in joints for d in (-4,4)], .65, edge)


def _yard_ore_wagon(c, x0, rail, number):
    """A small mine-rail hopper: same rail fittings as the ore freight."""
    x1 = x0+240
    top, bottom = LOW-130, LOW-60
    # Couplers and underframe, with wheels resting on the distant rail.
    for x in (x0+50,x1-50):
        rail_wheel(c,x,rail,r=14,colour=(63,59,56),spokes=5)
    rail_sill(c,x0+12,x1-12,bottom-4,bottom+10)
    for x,side in ((x0,-1),(x1,1)):
        # Extend the draft gear into the sill rather than floating off its end.
        c.put(c.mask(box(x-side*17,bottom+1,x+side*20,bottom+9)),RAIL_INK)
        c.put(c.mask(box(x-side*12,bottom+2,x+side*16,bottom+4)),RAIL_EDGE)
        c.put(c.mask(box(x+side*14,bottom-1,x+side*20,bottom+12)),RAIL_INK)
        c.put(c.mask(box(x+side*15,bottom,x+side*19,bottom+11)),RAIL_IRON)
    # Ore heaped just inside the open rim; the rim is still below the road.
    rng=c.rand('yard_ore',number)
    points=[(x0+8,top+1)]+[(x,top-rng.uniform(3,13)) for x in np.arange(x0+16,x1-10,13)]+[(x1-8,top+1)]
    ore=c.mask(lambda p:p.poly(points+[(x1-8,top+6),(x0+8,top+6)]))
    c.put(ore,(108,81,66))
    c.tone(ore*(c.noise(('yard_ore',number),28,3,2)-.5),.48)
    stones=[(x,top-rng.uniform(1,10),rng.uniform(2,5)) for x in np.arange(x0+10,x1-7,8)]
    c.put(ore*c.mask(lambda p:[p.poly([(x-r,y),(x-r*.3,y-r),(x+r*.7,y-r*.6),(x+r,y+1),(x,y+r*.6)]) for x,y,r in stones]),(153,116,87),.75)
    c.put(ore*c.mask(lambda p:[p.line([(x-r*.5,y-r*.1),(x-r*.3,y-r),(x+r*.5,y-r*.5)],.8) for x,y,r in stones]),(191,152,115),.7)
    shape=[(x0,top),(x1,top),(x1-20,bottom),(x0+20,bottom)]
    m=c.mask(lambda p:p.poly(shape))
    colour=[(91,79,72),(101,83,71),(89,85,80)][number-1]
    c.put(m,RAIL_INK)
    inner=c.mask(lambda p:p.poly([(x0+4,top+3),(x1-4,top+3),(x1-23,bottom-3),(x0+23,bottom-3)]))
    c.put(inner,colour)
    c.tone(inner*(c.noise(('yard_wagon',number),12,4,3)-.5),.27)
    for frac in (.2,.4,.6,.8):
        x=x0+240*frac; end=x0+20+200*frac
        c.put(c.mask(lambda p:p.line([(x,top+6),(end,bottom-5)],5))*inner,scale(colour,.63))
        c.put(c.mask(lambda p:p.line([(x-1.7,top+7),(end-1.7,bottom-6)],1.1))*inner,WORK_EDGE,.85)
    c.put(c.mask(box(x0-2,top,x1+2,top+7)),RAIL_INK)
    c.put(c.mask(box(x0-1,top+1,x1+1,top+3)),WORK_EDGE)
    c.put(c.mask(box(x0+20,bottom-7,x1-20,bottom)),RAIL_INK)
    rail_bolts(c,[(x0+20+i*25,top+5) for i in range(9)],.8)
    c.put(c.mask(box(x0+91,top+24,x0+149,top+42)),scale(colour,.58))
    rail_stencil(c,x0+102,top+27,f'9-0{number}',h=11,colour=RAIL_CREAM)
    for x in (x0+30,x1-30):
        c.put(c.mask(box(x-4,bottom+5,x+4,bottom+11)),WORK_OXIDE)
        rail_bolts(c,[(x,bottom+8)],1)


def yard_tracks(c, k):
    """The yard's dock, two track lines, parked ore cars and switch stand."""
    k.ground = LOW
    far, near = LOW-34, LOW-8
    _yard_rail(c,448,2400,far,distant=True)
    for i,x0 in enumerate((900,1180,1460),1):
        _yard_ore_wagon(c,x0,far,i)
    # A real buffer stop, with diagonal struts carrying impact into its feet.
    for x in (2303,2333):
        c.put(c.mask(lambda p:p.line([(x,far),(2318,far-34)],7)),RAIL_INK)
        c.put(c.mask(lambda p:p.line([(x,far-1),(2318,far-33)],3)),WORK_IRON)
    c.put(c.mask(box(2300,far-39,2336,far-27)),RAIL_INK)
    c.put(c.mask(box(2302,far-38,2334,far-29)),WORK_OXIDE)
    c.put(c.mask(lambda p:[p.line([(x,far-29),(x+7,far-38)],2.5) for x in (2305,2315,2325)]),RAIL_CREAM)
    # Manual switch stand: target, crank, weighted lever, ground throw rod.
    x=720
    c.put(c.mask(box(x-18,LOW-7,x+18,LOW)),RAIL_INK)
    c.put(c.mask(box(x-4,LOW-90,x+4,LOW-6)),RAIL_INK)
    c.put(c.mask(box(x-2,LOW-87,x,LOW-7)),WORK_EDGE)
    c.put(c.mask(lambda p:p.ellipse(x,LOW-92,14,10)),RAIL_INK)
    c.put(c.mask(lambda p:p.ellipse(x,LOW-92,11,7)),(208,164,66))
    c.put(c.mask(box(x-2,LOW-99,x+2,LOW-85)),WORK_INK)
    c.put(c.mask(lambda p:p.line([(x,LOW-31),(x+25,LOW-49),(x+30,LOW-49)],4)),RAIL_INK)
    c.put(c.mask(lambda p:p.ellipse(x+31,LOW-49,5)),WORK_OXIDE)
    c.put(c.mask(lambda p:p.ellipse(x,LOW-31,5)),WORK_EDGE)
    c.put(c.mask(lambda p:p.line([(x,LOW-8),(x+80,LOW-16)],2.5)),RAIL_IRON)
    _yard_rail(c,448,2400,near)
    # The walkable dock's top remains at exactly y=1376.
    planks(c,None,0,1376,448,LOW,PLANK_DARK,step=7,vertical=True,tag='dock')
    c.put(c.mask(box(0,1377,448,1383)),TIMBER)
    c.put(c.mask(box(0,1400,448,1408)),scale(TIMBER,.68))
    c.put(c.mask(lambda p:[p.rect(x,1383,x+7,LOW) for x in range(16,448,64)]),scale(TIMBER,.69))
    rail_bolts(c,[(x+3,1387) for x in range(16,448,64)],1.25)
    deck_edge(c,0,448,1376,PLANK_LIGHT)
    for x in (200,260):
        cargo_crate(c,x,1336,x+40,1376,PLANK)
        c.put(c.mask(box(x+5,1342,x+15,1350)),(189,175,143))
        c.put(c.mask(lambda p:p.line([(x+7,1346),(x+13,1346)],.8)),WORK_INK)


# The smelter is older than Sprocket Row: soot-stained masonry, blackened
# iron, red oxide primer and cast-brass fittings. Platforms stay at map y.
WORK_INK = (39, 34, 33)
WORK_IRON = (81, 79, 77)
WORK_EDGE = (161, 151, 133)
WORK_OXIDE = (143, 73, 49)
WORK_BRICK = (151, 91, 66)
WORK_MORTAR = (83, 62, 54)


def _works_brick(c, x0, y0, x1, y1, tag, colour=WORK_BRICK, course=12):
    """Masonry courses with individually coloured bricks and restrained soot."""
    m = c.mask(box(x0,y0,x1,y1))
    c.put(m,WORK_MORTAR)
    rng = c.rand(tag, 'masonry')
    buckets = [[] for _ in range(5)]
    for i,y in enumerate(np.arange(y0,y1,course)):
        for x in np.arange(x0-(course if i%2 else 0),x1,2*course):
            xa,xb=max(x0,x+0.8),min(x1,x+2*course-0.8)
            if xa<xb:
                buckets[rng.randrange(5)].append((xa,y+0.7,xb,min(y1,y+course-0.7)))
    for shade,cells in enumerate(buckets):
        if cells:
            c.put(c.mask(lambda p: [p.rect(*r) for r in cells]),scale(colour,.85+shade*.075))
    c.tone(m*np.clip((c.y-y0)/max(1,y1-y0),0,1),-.10)
    c.put(m*np.clip((c.noise((tag,'soot'),6,5,2)-.57)*2,0,.65),WORK_INK,.4)


def _works_truss(c, xa, xb, top, bottom, n, colour=WORK_IRON):
    """Riveted triangulation between two actual structural chords."""
    xs=list(np.linspace(xa,xb,n+1))
    members=[[(a,top if i%2==0 else bottom),(b,bottom if i%2==0 else top)]
             for i,(a,b) in enumerate(zip(xs,xs[1:]))]
    c.put(c.mask(lambda p: [p.line(line,8) for line in members]),WORK_INK)
    c.put(c.mask(lambda p: [p.line(line,4) for line in members]),colour)
    rail_bolts(c,[(x,top if i%2==0 else bottom) for i,x in enumerate(xs)],1.6,WORK_EDGE)


def tipple_shed(c, k):
    """Tall ore-screening and loading shed, supported by braced timber bents."""
    k.ground=LOW
    # Build the support bents first so the ore chute and floor sit over them.
    for x in (2210,2390):
        c.put(c.mask(box(x-11,HIGH,x+11,LOW)),WORK_INK)
        c.put(c.mask(box(x-8,HIGH,x+8,LOW)),TIMBER)
        c.put(c.mask(box(x-7,HIGH,x-4,LOW)),PLANK_LIGHT)
        c.put(c.mask(box(x-13,LOW-15,x+13,LOW)),WORK_IRON)
        for y in (650,850,1050,1250):
            c.put(c.mask(box(x-12,y,x+12,y+14)),WORK_IRON)
            rail_bolts(c,[(x-6,y+7),(x+6,y+7)],1.6,WORK_EDGE)
    for top,bottom in ((668,850),(868,1050),(1068,1250),(1268,1390)):
        x_brace(c,2210,2390,top,bottom,WORK_INK,11)
        x_brace(c,2210,2390,top,bottom,TIMBER,6)
        _row_beam(c,2198,2402,bottom,12,WORK_IRON)
    # Enclosed square-on hopper and weatherboard housing.
    siding(c,2200,360,2400,HIGH,(114,94,75),'tipple')
    for x in (2200,2388):
        c.put(c.mask(box(x,360,x+12,HIGH)),WORK_INK)
        c.put(c.mask(box(x+2,363,x+5,HIGH-4)),PLANK_LIGHT)
    for y in (365,482,625):
        c.put(c.mask(box(2200,y,2400,y+10)),WORK_INK)
        c.put(c.mask(box(2203,y+1,2397,y+4)),PLANK_LIGHT)
        rail_bolts(c,[(x,y+6) for x in range(2210,2400,28)],1.2)
    tin_roof(c,2190,340,2400,364,'tipple_roof',(102,102,96))
    c.put(c.mask(box(2190,340,2400,344)),WORK_EDGE)
    c.put(c.mask(box(2190,361,2400,365)),WORK_INK)
    shop_window(c,k,2280,411,46,50,'tipple_w',trim=(168,150,123),lit=.3)
    # Ore sorting grille and a fixed motor/countershaft over the hopper.
    machine_panel(c,2315,395,2382,461,WORK_IRON)
    c.put(c.mask(lambda p: [p.rect(2324,y,2373,y+3) for y in range(404,451,8)]),WORK_INK)
    c.put(c.mask(lambda p: [p.rect(2324,y,2373,y+1) for y in range(403,451,8)]),WORK_EDGE)
    machine_panel(c,2220,502,2380,616,WORK_OXIDE)
    hopper=[(2228,513),(2372,513),(2345,576),(2304,607),(2260,576)]
    c.put(c.mask(lambda p: p.poly(hopper)),WORK_INK)
    c.put(c.mask(lambda p: p.poly([(2235,518),(2365,518),(2339,573),(2304,601),(2265,573)])),WORK_IRON)
    c.put(c.mask(lambda p: p.line([(2240,521),(2268,572),(2304,595)],2)),WORK_EDGE)
    rail_bolts(c,[(x,525) for x in range(2240,2370,22)],1.4,WORK_EDGE)
    _row_sprocket(c,2348,580,16,10,(181,140,73),spokes=4)
    # The hopper outlet bends into the existing off-centre chute.
    pipe(c,[(2304,604),(2304,621),(2240,637),(2240,652)],11,WORK_IRON)
    _row_beam(c,2196,2400,HIGH,16,WORK_IRON,walk=True)
    # Closed sheet-steel chute. Bolted sections along the existing angle.
    chute=[(2220,HIGH+10),(2260,HIGH+10),(2160,LOW-200),(2130,LOW-200)]
    m=c.mask(lambda p:p.poly(chute))
    c.put(m,WORK_INK)
    c.put(c.mask(lambda p:p.poly([(2223,HIGH+12),(2256,HIGH+12),(2157,LOW-203),(2134,LOW-203)])),(100,94,84))
    c.put(c.mask(lambda p:p.line([(2224,HIGH+14),(2135,LOW-204)],2.6)),WORK_EDGE)
    for t in np.linspace(.04,.96,10):
        xa=2220+(2130-2220)*t; xb=2260+(2160-2260)*t; y=HIGH+10+(LOW-200-HIGH-10)*t
        c.put(m*c.mask(lambda p:p.line([(xa,y),(xb,y)],5)),WORK_OXIDE)
        rail_bolts(c,[(xa+4,y),(xb-4,y)],1.25,WORK_EDGE)
    c.put(c.mask(box(2128,LOW-208,2162,LOW-199)),WORK_INK)
    c.put(c.mask(box(2130,LOW-208,2160,LOW-205)),WORK_EDGE)


def rustler_smoke(pen, t):
    """Coal smoke from the Rustler's stack, (2070, 384)."""
    TL.smoke(pen, t, (2070, 386), (-330, -132), (15, 40), count=11, ink=3.2, seed=5, wobble=.05, curve=1.25)


def furnace_smoke(pen, t):
    """Smoke from the smelter's stack, (550, 113)."""
    TL.smoke(pen, t, (550, 114), (196, -82), (11, 23), count=10, ink=2.2, seed=8, wobble=.06, curve=1.35)


def furnace_fire(pen, t):
    """The flames in the firebox, behind its grate."""
    TL.fire(pen, t, [(321, 627, 29, 9, .3), (341, 627, 41, 13, 2.1), (361, 627, 32, 12, 4.0), (381, 627, 42, 13, 5.4), (400, 627, 28, 8.5, 1.2)], ink=1.8, sparks=2)
    for x in range(320, 412, 16):
        pen.fill(f"M {x},566 h 4 v 74 h -4 Z", WORK_INK)
        pen.fill(f"M {x},566 h 1.2 v 74 h -1.2 Z", WORK_EDGE)
    for y in (586, 610):
        pen.fill(f"M 308,{y} h 104 v 5 h -104 Z", WORK_INK)


def furnace_house(c, k):
    """A brick smelter, with a refractory firebox and a serviced stack."""
    g=HIGH; k.ground=g
    # The smoke and the flames move: `frontier_furnace_smoke` and
    # `frontier_furnace_fire`.
    # Banded brick stack with a cap, cleanout and roof flashing.
    _works_brick(c,520,120,580,305,'works_stack',(116,69,53),course=9)
    c.put(c.mask(box(520,120,525,305)),WORK_INK,.65)
    c.put(c.mask(box(575,120,579,305)),(177,114,78),.65)
    for y in (120,200,280):
        c.put(c.mask(box(516,y,584,y+7)),WORK_INK)
        c.put(c.mask(box(517,y+1,583,y+3)),WORK_EDGE)
        rail_bolts(c,[(x,y+4) for x in (524,546,568,578)],1.1)
    c.put(c.mask(box(512,113,588,124)),WORK_INK)
    c.put(c.mask(box(512,113,588,116)),WORK_EDGE)
    c.put(c.mask(lambda p:p.poly([(509,304),(591,304),(581,284),(520,284)])),WORK_INK)
    _works_brick(c,120,340,660,g,'works_house')
    # Load-bearing pilasters with a dressed-stone foundation and cornice.
    c.put(c.mask(box(120,612,660,g)),(91,79,68))
    c.put(c.mask(box(120,610,660,616)),(164,145,120))
    for x in (120,250,470,642):
        _works_brick(c,x,340,x+18,g,'pilaster'+str(x),(123,72,52),course=12)
        c.put(c.mask(box(x,340,x+3,g)),(174,111,76),.8)
        c.put(c.mask(box(x+15,340,x+18,g)),WORK_INK,.7)
        c.put(c.mask(box(x-4,604,x+22,614)),(95,84,73))
    tin_roof(c,100,320,680,344,'furnace_roof',(92,91,86))
    c.put(c.mask(box(100,320,680,324)),WORK_EDGE)
    c.put(c.mask(box(100,340,680,346)),WORK_INK)
    rail_bolts(c,[(x,338) for x in range(112,680,30)],1.25)
    signboard(c,210,305,590,348,(53,50,47),(181,155,110),'works_sign',accent=None)
    # Factory windows fitted in recessed masonry arches; industrial glazing.
    for cx in (190,600):
        shop_window(c,k,cx,408,56,86,('furnace_w',cx),trim=(145,137,121),lit=.5,arch=True)
        c.put(c.mask(lambda p:[p.rect(cx-27,y,cx+27,y+2) for y in (448,469)]),WORK_INK)
        c.put(c.mask(box(cx-38,496,cx+38,502)),WORK_INK)
        c.put(c.mask(box(cx-37,496,cx+37,498)),WORK_EDGE)
    # Furnace surround: wedge-shaped refractory bricks, iron frame, glowing chamber.
    hot=c.mask(lambda p:p.arch(308,530,412,g))
    outer=c.mask(lambda p:p.arch(286,508,434,g))
    c.put(outer,WORK_INK)
    stone=c.mask(lambda p:p.arch(291,513,429,g))
    c.put(stone,(185,149,103))
    for angle in np.linspace(math.pi,2*math.pi,10):
        xa=360+69*math.cos(angle); ya=577+64*math.sin(angle)
        xb=360+48*math.cos(angle); yb=577+48*math.sin(angle)
        c.put(stone*c.mask(lambda p:p.line([(xa,ya),(xb,yb)],1.6)),(97,72,54))
    for y in (580,600,620):
        c.put(stone*c.mask(lambda p:p.line([(291,y),(429,y)],1.8)),(97,72,54))
    c.put(c.mask(lambda p:p.arch(301,523,419,g)),WORK_INK)
    c.paint(hot,c.ramp([(530,(148,65,37)),(565,(248,143,62)),(610,(255,213,123)),(640,(245,101,36))]))
    # Distinct coal bed inside the firebox, not a flat gradient.
    rng=c.rand('furnace','coal')
    coal=[(x,628-rng.uniform(0,5),rng.uniform(5,10)) for x in range(310,415,9)]
    c.put(hot*c.mask(lambda p:[p.ellipse(x,y,r,r*.48) for x,y,r in coal]),(105,45,29))
    c.put(hot*c.mask(lambda p:[p.line([(x-2,y-1),(x+2,y-2)],1.5) for x,y,r in coal]),(255,165,57))
    c.light(hot,SLAG_GLOW,.35)
    c.put(hot*c.mask(lambda p:([p.rect(x,570,x+4,g) for x in range(320,412,16)],p.rect(308,586,412,591),p.rect(308,610,412,615))),WORK_INK)
    c.put(hot*c.mask(lambda p:[p.rect(x,570,x+1,g) for x in range(320,412,16)]),WORK_EDGE,.65)
    rail_bolts(c,[(x,y) for x in (297,423) for y in (569,589,621)],1.8,WORK_EDGE)
    # Manifold, safety valve and damper control with copper tubing.
    pipe(c,[(492,345),(492,514),(510,514),(510,609)],7,WORK_IRON)
    for y in (371,457,502,570):
        x=492 if y<514 else 510
        c.put(c.mask(box(x-9,y,x+9,y+7)),WORK_INK)
        c.put(c.mask(box(x-8,y+1,x+8,y+3)),WORK_EDGE)
    pipe(c,[(510,555),(546,555),(546,535)],3,(169,106,61))
    machine_gauge(c,546,529,10)
    machine_valve(c,510,578,10)
    machine_panel(c,178,536,224,590,WORK_IRON)
    for y in (546,556,566):
        c.put(c.mask(box(186,y,216,y+3)),WORK_INK)
    c.put(c.mask(box(187,578,215,582)),(188,109,57))
    # Warm light at the mouth only, clipped to the building masonry.
    c.light(c.mask(box(288,547,432,g),blur=24)*c.mask(box(120,340,660,g)),SLAG_GLOW,.26)


def slag_pots(c, k):
    """Refractory-lined slag ladles on compact rail transfer carriages."""
    g=HIGH-28; top=g-64; k.ground=g
    c.put(c.mask(lambda p:[p.rect(x,g-11,x+11,g+4) for x in np.arange(674,1536,24)]),(78,64,55))
    for y in (g-9,g-2):
        c.put(c.mask(box(674,y,1536,y+3)),WORK_INK)
        c.put(c.mask(box(674,y,1536,y+1)),WORK_EDGE)
    c.put(c.mask(lambda p:[p.rect(x,HIGH-7,x+18,HIGH-5) for x in np.arange(680,1530,32)]),HAZARD,.75)
    for x0 in (700,1400):
        x1=x0+112; cx=x0+56
        for dx in (24,88): rail_wheel(c,x0+dx,g-2,r=9,colour=WORK_IRON,spokes=0)
        _row_beam(c,x0-3,x1+3,g-21,9,WORK_IRON)
        # Flared cast-iron ladle, bottom cradle and thick heat-resistant rim.
        outline=[(x0,top),(x1,top),(x1-4,top+18),(x1-19,g-20),(x0+19,g-20),(x0+4,top+18)]
        m=c.mask(lambda p:p.poly(outline)); c.put(m,WORK_INK)
        interior=c.mask(lambda p:p.poly([(x0+3,top+4),(x1-3,top+4),(x1-8,top+18),(x1-21,g-23),(x0+21,g-23),(x0+8,top+18)]))
        c.put(interior,WORK_IRON)
        c.tone(interior*np.clip((c.x-cx)/56,-1,1),-.23)
        for offset in (-38,0,38):
            x=cx+offset; bx=cx+offset*.72
            c.put(interior*c.mask(lambda p:p.line([(x,top+7),(bx,g-23)],5)),WORK_INK)
            c.put(interior*c.mask(lambda p:p.line([(x-1.2,top+9),(bx-1.2,g-24)],1.3)),WORK_EDGE)
        c.put(c.mask(box(x0-4,top,x1+4,top+8)),WORK_INK)
        c.put(c.mask(box(x0-3,top+2,x1+3,top+5)),WORK_EDGE)
        c.put(c.mask(box(x0+6,top,x1-6,top+2)),(246,160,72))
        rail_bolts(c,[(x,top+6) for x in range(x0+9,x1,17)],1.1)
        for x in (x0+9,x1-9):
            c.put(c.mask(lambda p:p.ellipse(x,top+20,8)),WORK_INK)
            c.put(c.mask(lambda p:p.ellipse(x,top+20,5)),WORK_OXIDE)
            c.put(c.mask(lambda p:p.ellipse(x,top+20,2.1)),WORK_EDGE)
        c.put(c.mask(box(cx-19,g-33,cx+19,g-25)),WORK_OXIDE)
        rail_bolts(c,[(cx-13,g-29),(cx+13,g-29)],1.2)
        c.light(c.mask(box(x0+8,top-3,x1-8,top+3),blur=5),SLAG_GLOW,.4)
        deck_edge(c,x0,x1,top,(220,142,80))


def works_crane(c, k):
    """Connected steel gantries and a bridge crane with a suspended ladle."""
    g=HIGH; k.ground=g
    # Supports and cross-braces beneath the three existing walk surfaces.
    for x in (616,696): _row_column(c,x,582,g,11,WORK_IRON)
    for x in (730,1174): _row_column(c,x,512,g,17,WORK_IRON)
    for x in (1210,1550): _row_column(c,x,448,g,18,WORK_IRON)
    for xa,xb,ya,yb in ((730,1174,532,626),(1210,1550,469,626)):
        x_brace(c,xa,xb,ya,yb,WORK_INK,10)
        x_brace(c,xa,xb,ya,yb,WORK_IRON,5)
        rail_bolts(c,[(x,y) for x in (xa,xb) for y in (ya+3,yb-3)],1.8,WORK_EDGE)
    # A separate upright pair carries the cab and overhead crane beam.
    _row_column(c,1312,317,448,17,WORK_IRON)
    _row_column(c,1650,317,g,22,WORK_IRON)
    for x,side in ((1312,1),(1650,-1)):
        c.put(c.mask(lambda p:p.poly([(x,319),(x+side*36,319),(x,352)])),WORK_INK)
        c.put(c.mask(lambda p:p.poly([(x+side*4,323),(x+side*25,323),(x+side*4,343)])),WORK_OXIDE)
    for xa,xb,y in ((608,704,576),(720,1184,512),(1200,1568,448)):
        _row_beam(c,xa,xb,y,12,WORK_IRON,walk=True)
        grating(c,xa,xb,y,rail=xa!=608,colour=WORK_EDGE)
    # Existing ladder-support landings; the ladder is located on their span.
    for y in (477,578): _row_beam(c,1548,1597,y,7,WORK_IRON)
    for x in (1570,1598):
        c.put(c.mask(box(x-2,416,x+2,g)),WORK_INK)
        c.put(c.mask(box(x-1,416,x+.6,g)),WORK_EDGE)
    c.put(c.mask(lambda p:[p.rect(1568,y,1600,y+2.6) for y in range(424,636,12)]),WORK_EDGE)
    # Room-authored warning text belongs on a sign bolted to the rear catwalk.
    for x in (958,1160):
        girder(c,x,365,512,8,WORK_IRON)
    signboard(c,932,332,1268,370,(71,62,50),(191,158,89),
              "works_slag_warning",accent=None)
    # Overhead beam and trolley assembly, with support extending into the cab.
    _works_truss(c,1312,1707,303,325,10,WORK_OXIDE)
    _row_beam(c,1300,1720,296,10,WORK_IRON)
    _row_beam(c,1300,1720,326,11,WORK_IRON)
    machine_panel(c,1455,312,1537,342,WORK_OXIDE)
    for x in (1465,1527):
        c.put(c.mask(lambda p:p.ellipse(x,321,8)),WORK_INK)
        c.put(c.mask(lambda p:p.ellipse(x,321,4)),WORK_EDGE)
    machine_panel(c,1475,338,1517,359,WORK_IRON)
    _row_sprocket(c,1496,348,8,9,(175,137,71))
    # Real suspension links and a two-arm lifting yoke rather than a floating pot.
    for y in np.arange(360,384,6):
        c.put(c.mask(lambda p:p.ellipse(1496,y,2.8,4.2)),WORK_INK)
        c.put(c.mask(lambda p:p.ellipse(1496,y,1.25,2.5)),WORK_EDGE)
    c.put(c.mask(lambda p:p.line([(1496,382),(1471,394),(1521,394),(1496,382)],3)),WORK_INK)
    c.put(c.mask(lambda p:p.line([(1496,383),(1473,394),(1519,394)],1.1)),WORK_EDGE)
    ladle=c.mask(lambda p:p.poly([(1466,392),(1526,392),(1524,410),(1516,432),(1476,432),(1468,410)]))
    c.put(ladle,WORK_INK)
    c.put(c.mask(lambda p:p.poly([(1470,396),(1522,396),(1520,410),(1513,429),(1479,429),(1472,410)])),WORK_IRON)
    c.put(ladle*c.mask(lambda p:[p.line([(x,399),(1496+(x-1496)*.7,429)],3) for x in (1477,1496,1515)]),WORK_INK)
    c.put(c.mask(box(1464,392,1528,397)),WORK_INK)
    c.put(c.mask(box(1470,392,1522,393.7)),(242,154,64))
    rail_bolts(c,[(x,395) for x in range(1470,1525,12)],1.0)
    c.light(c.mask(box(1470,390,1522,395),blur=5),SLAG_GLOW,.43)
    # Operator cab: steel casing, proper glazing, access door and control panel.
    machine_panel(c,1600,360,1700,448,(162,120,55))
    _row_beam(c,1596,1704,356,9,WORK_IRON)
    shop_window(c,k,1640,376,55,34,'crane_cab',trim=(201,176,123),lit=.35,display=True)
    machine_panel(c,1675,376,1693,438,WORK_OXIDE)
    c.put(c.mask(box(1680,383,1689,408)),(68,92,99))
    c.put(c.mask(box(1677,417,1683,420)),WORK_EDGE)
    _row_beam(c,1595,1705,441,8,WORK_IRON)
    machine_panel(c,1610,420,1655,437,WORK_IRON)
    for x,col in ((1619,(185,69,48)),(1630,(210,165,63)),(1641,(98,157,100))):
        c.put(c.mask(lambda p:p.ellipse(x,428,2.8)),col)


def shack(x0, x1, roof, colour, tag, *, stove=True, curtains=False):
    """A worker's home of reclaimed boards and tin. The roof's top is a walk."""
    def draw(c,k):
        g=RIM; k.ground=g
        xa,xb=x0+8,x1-8
        c.put(c.mask(box(xa,roof+10,xb,g)),WORK_INK)
        # Separate vertical reclaimed boards from corrugated metal repairs.
        planks(c,None,xa+2,roof+13,xb-2,g-5,colour,step=12,vertical=True,tag=(tag,'wall'))
        window=(x0+x1)/2+(62 if x1-x0>260 else -67)
        rng=c.rand(tag,'wall_patches')
        for x in (xa+14,xb-53):
            if x+34>window-30 and x<window+30:
                continue  # The window is there.
            patch_y=roof+17+rng.uniform(0,10)
            tin_roof(c,x,patch_y,x+34,patch_y+26,(tag,x),(119,120,113))
            c.put(c.mask(box(x,patch_y,x+34,patch_y+1)),WORK_INK)
            rail_bolts(c,[(x+dx,patch_y+dy) for dx in (3,31) for dy in (3,23)],.9)
        for x in (xa,xb-7):
            c.put(c.mask(box(x,roof+11,x+7,g)),PLANK_DARK)
            c.put(c.mask(box(x+1,roof+12,x+3,g-4)),PLANK_LIGHT)
        c.put(c.mask(box(xa,g-10,xb,g)),PLANK_DARK)
        # Reclaimed tin fascia: not a projected roof plane. Exact walk line.
        tin_roof(c,x0-6,roof,x1+6,roof+12,(tag,'roof'),(109,105,96))
        c.put(c.mask(box(x0-6,roof+10,x1+6,roof+14)),WORK_INK)
        rail_bolts(c,[(x,roof+6) for x in np.arange(x0+8,x1,24)],.9)
        deck_edge(c,x0,x1,roof,(184,171,149))
        cx=(x0+x1)/2
        dh=min(80,g-roof-17)
        _siding_door(c,cx-21,cx+21,g,dh,scale(colour,.73),(151,128,100),glass=False)
        wx=window
        shop_window(c,k,wx,roof+27,33,30,(tag,'w'),trim=(176,153,123),lit=.26)
        # Curtain or shutter distinguishes residences without implying shops.
        if curtains:
            c.put(c.mask(lambda p:p.poly([(wx-14,roof+30),(wx-5,roof+30),(wx-10,roof+53),(wx-14,roof+53)])),(197,183,153),.9)
            c.put(c.mask(lambda p:p.poly([(wx+14,roof+30),(wx+5,roof+30),(wx+10,roof+53),(wx+14,roof+53)])),(197,183,153),.9)
        else:
            for sx in (wx-27,wx+19):
                c.put(c.mask(box(sx,roof+26,sx+8,roof+59)),PLANK_DARK)
                c.put(c.mask(lambda p:[p.rect(sx+1,y,sx+7,y+1.3) for y in range(roof+29,roof+58,5)]),PLANK_LIGHT)
        if stove:
            x=x0+30
            c.put(c.mask(box(x,roof-38,x+9,roof)),WORK_INK)
            c.put(c.mask(box(x+2,roof-37,x+4,roof-2)),WORK_EDGE)
            c.put(c.mask(box(x-4,roof-41,x+13,roof-37)),WORK_INK)
            c.put(c.mask(box(x-3,roof-6,x+12,roof)),WORK_OXIDE)
    return draw


def wash_stand(c, k):
    """A plank stand with an enamel basin and a cake of soap."""
    g=RIM; k.ground=g; x0,x1=144,224
    for x in (x0+8,x1-8): post(c,x,580,g,7)
    planks(c,k,x0,576,x1,587,PLANK,tag='wash_stand')
    deck_edge(c,x0,x1,576,PLANK_LIGHT)
    cx=(x0+x1)/2
    c.put(c.mask(lambda p:p.poly([(cx-20,561),(cx+20,561),(cx+15,574),(cx-15,574)])),WORK_INK)
    c.put(c.mask(lambda p:p.poly([(cx-18,563),(cx+18,563),(cx+13,572),(cx-13,572)])),(147,157,153))
    c.put(c.mask(box(cx-21,560,cx+21,563)),WORK_EDGE)
    c.put(c.mask(box(cx+22,566,cx+32,576)),(189,171,132))


def shack_board(x0, x1, top, bottom, roof):
    """A blank board on a shack's roof. The words are the room's label."""
    def draw(c,k):
        for x in (x0+8,x1-8): post(c,x,top+8,roof,6)
        signboard(c,x0,top,x1,bottom,(68,57,47),(168,145,112),('shack_board',x1-x0),accent=None)
    return draw


def row_washing(pen, t):
    """Five garments on the line of the pump row."""
    def dense(points):
        """More points on the long sides, so that the cloth can bend."""
        out = []
        for (a, b), (c, d) in zip(points, [*points[1:], points[0]]):
            n = max(1, int(abs(d - b) / 8))
            out += [(a + (c - a) * i / n, b + (d - b) * i / n) for i in range(n)]
        return out

    garments = (
        ((206, 198, 176), [(-22, 0), (22, 0), (22, 39), (-22, 39)], [[(-17, 4), (-17, 35)], [(17, 4), (17, 35)]]),
        ((104, 150, 172), [(-21, 8), (-10, 0), (0, 4), (10, 0), (21, 8), (16, 18), (10, 14), (11, 38), (-11, 38), (-10, 14), (-16, 18)], [[(0, 8), (0, 34)]]),
        ((176, 108, 66), [(-15, 0), (15, 0), (17, 18), (13, 43), (3, 43), (0, 21), (-3, 43), (-13, 43), (-17, 18)], [[(-14, 5), (14, 5)], [(0, 7), (0, 19)]]),
        ((222, 190, 122), [(-18, 0), (18, 0), (20, 32), (-20, 32)], [[(-17, 26), (17, 26)]]),
        ((100, 134, 96), [(-21, 8), (-8, 0), (0, 4), (8, 0), (21, 8), (19, 22), (13, 21), (12, 15), (12, 40), (-12, 40), (-12, 15), (-13, 21), (-19, 22)], [[(0, 8), (0, 36)]]),
    )
    for n, (colour, outline, seams) in enumerate(garments):
        x = 1086 + n * 57
        y = 450 - 13 * abs(x - 1200) / 148
        at = TL.hanging(t, n * 1.4, x, y, 4.6, 40)

        def marks():
            for seam in seams:
                pen.line(TL.path([at(a, b) for a, b in dense(seam)[:-1] + [seam[-1]]]), 1.2, scale(colour, .66))

        pen.shape(TL.poly([at(a, b) for a, b in dense(outline)]), colour, ink=1.7, shade=(5, 2), lit=0, marks=marks)
        for clip in (-9, 9):
            px, py = at(clip, 0)
            pen.shape(f"M {px - 1.6:.2f},{py - 3:.2f} h 3.2 v 8 h -3.2 Z", PLANK_LIGHT, ink=.9, shade=0, lit=0)


def row_pump(c, k):
    """Cast-iron hand pump, fitted wash equipment and the three drying walks."""
    g=RIM
    k.ground=g
    # The supports end at the actual cinder slope, not at a flat floor.
    def ground_at(x):
        if x<896 or x>1504: return g
        if x<1104: return g-(x-896)*64/208
        if x<=1296: return 576
        return 576+(x-1296)*64/208
    for x0,x1,top in ((864,1008,544),(1040,1360,512),(1392,1576,544)):
        for x in (x0+8,x1-8):
            bottom=ground_at(x)
            post(c,x,top+6,bottom,8,TIMBER)
            c.put(c.mask(box(x-4,top+10,x-2,bottom)),PLANK_LIGHT)
            c.put(c.mask(box(x-5,bottom-7,x+5,bottom)),WORK_INK)
            dx=23 if x==x0+8 else -23
            c.put(c.mask(lambda p:p.line([(x,top+36),(x+dx,top+10)],5)),TIMBER)
            rail_bolts(c,[(x,top+15),(x,top+34)],1.1)
        planks(c,k,x0,top,x1,top+12,PLANK,tag=('row_drying',x0))
        c.put(c.mask(box(x0,top+7,x1,top+12)),PLANK_DARK)
        c.put(c.mask(lambda p:[p.rect(x,top+7,x+2,top+11) for x in np.arange(x0+6,x1,18)]),TIMBER)
        deck_edge(c,x0,x1,top,PLANK_LIGHT)
    # Two braced clothesline uprights, with tensioners and a small cleat.
    for x,side in ((1052,1),(1348,-1)):
        post(c,x,427,512,6,TIMBER)
        c.put(c.mask(box(x-2,429,x,509)),PLANK_LIGHT)
        c.put(c.mask(lambda p:p.line([(x,491),(x+side*16,511)],4)),TIMBER)
        c.put(c.mask(lambda p:p.ellipse(x,437,3.5)),WORK_INK)
        rail_bolts(c,[(x,437)],1.3)
    rope_line(c,[(1052,437),(1200,450),(1348,437)])
    # The garments on the line move: `frontier_row_washing`.
    # Cast pump body with a flange, plunger and lever pivot. The footing
    # remains on the cinder hump at y=576. Spout ends over the bucket.
    x=1252
    c.put(c.mask(box(x-18,570,x+18,576)),WORK_INK)
    c.put(c.mask(box(x-17,570,x+17,572)),WORK_EDGE)
    c.put(c.mask(box(x-10,540,x+10,570)),WORK_INK)
    c.put(c.mask(box(x-7,542,x+7,569)),(73,111,102))
    c.put(c.mask(box(x-6,542,x-3,567)),(137,165,148))
    for y in (541,566):
        c.put(c.mask(box(x-12,y,x+12,y+5)),WORK_INK)
        c.put(c.mask(box(x-11,y,x+11,y+1.6)),WORK_EDGE)
        rail_bolts(c,[(x-8,y+2.5),(x+8,y+2.5)],.8)
    c.put(c.mask(box(x-4,532,x+4,543)),WORK_INK)
    c.put(c.mask(box(x-2,532,x,541)),STEEL_LIGHT)
    pipe(c,[(x-7,548),(1237,548),(1225,555),(1225,559)],3.5,(84,125,112))
    c.put(c.mask(box(1222,557,1229,561)),WORK_INK)
    c.put(c.mask(lambda p:p.line([(1244,540),(1252,533),(1283,527)],5)),WORK_INK)
    c.put(c.mask(lambda p:p.line([(1253,532),(1282,526)],1.7)),WORK_EDGE)
    c.put(c.mask(lambda p:p.line([(1273,529),(1285,526)],5.2)),TIMBER)
    rail_bolts(c,[(1252,533)],2.3)
    rail_bolts(c,[(1239,573),(1265,573)],1.3)
    # A galvanized bucket with a visible rim and wire bail.
    c.put(c.mask(lambda p:p.poly([(1214,561),(1236,561),(1233,575),(1217,575)])),WORK_INK)
    c.put(c.mask(lambda p:p.poly([(1216,563),(1234,563),(1231,574),(1219,574)])),(160,169,166))
    c.put(c.mask(lambda p:p.ellipse(1225,562,11,2.5)),WORK_INK)
    c.put(c.mask(lambda p:p.ellipse(1225,562,9,1.3)),(113,170,177))
    c.put(c.mask(lambda p:p.line([(1216,566),(1215,559),(1219,554),(1228,553),(1235,558),(1234,566)],.9)),WORK_EDGE)
    c.put(c.mask(lambda p:p.line([(1219,565),(1220,572)],1.1)),(221,223,209))
    # Wash tub, washboard and a folded sheet, below the drying deck.
    c.put(c.mask(lambda p:p.poly([(1115,552),(1173,552),(1167,575),(1121,575)])),WORK_INK)
    c.put(c.mask(lambda p:p.poly([(1118,555),(1170,555),(1165,573),(1123,573)])),(118,87,60))
    c.put(c.mask(lambda p:[p.line([(x,555),(1144+(x-1144)*.81,573)],1.1) for x in range(1124,1170,7)]),TIMBER)
    c.put(c.mask(lambda p:p.ellipse(1144,553,29,4)),WORK_INK)
    c.put(c.mask(lambda p:p.ellipse(1144,553,25,2.2)),(116,153,155))
    for y in (558,570):
        c.put(c.mask(box(1121,y,1167,y+2)),WORK_IRON)
    c.put(c.mask(lambda p:p.poly([(1146,551),(1143,532),(1157,530),(1160,552)])),TIMBER)
    c.put(c.mask(lambda p:[p.line([(1145,y),(1158,y-1)],1.3) for y in range(536,550,3)]),WORK_EDGE)
    c.put(c.mask(box(1109,548,1125,555)),(215,198,163))
    c.put(c.mask(box(1109,554,1125,555)),(147,131,104))


def railhead_notice(c, k):
    """Framed grade notice, still using the map's label rather than baked text."""
    k.ground=LOW
    for x in (298,502):
        bottom=HIGH+(x-160)*.4
        post(c,x,637,bottom,8,TIMBER)
        c.put(c.mask(box(x-3,652,x-1,bottom)),PLANK_LIGHT)
        c.put(c.mask(box(x-5,bottom-6,x+5,bottom)),WORK_INK)
        rail_bolts(c,[(x,657)],1.3)
    signboard(c,282,615,518,654,(69,58,48),(161,138,106),'railhead_grade',accent=None)
    c.put(c.mask(box(282,615,518,617)),PLANK_LIGHT)


def _railhead_semaphore(c, x, top, ground, *, clear=False, side=1):
    """Mechanical semaphore with fitted lamp and a counterweighted linkage.

    Art-only state: no changes to the railway's simulation or signal logic.
    """
    y=top+29
    c.put(c.mask(box(x-4,top+6,x+4,ground)),RAIL_INK)
    c.put(c.mask(box(x-2,top+7,x,ground)),WORK_EDGE)
    c.put(c.mask(box(x-5,top+3,x+5,top+9)),WORK_IRON)
    c.put(c.mask(box(x-8,ground-8,x+8,ground)),RAIL_INK)
    c.put(c.mask(box(x-7,ground-8,x+7,ground-6)),WORK_EDGE)
    for yy in range(top+48,ground-10,24):
        c.put(c.mask(box(x-5,yy,x+5,yy+3)),WORK_IRON)
        rail_bolts(c,[(x,yy+1.5)],.8)
    # Aspect blade and white stripe, fixed to a cast pivot housing.
    def arm(dx,dy): return x+side*dx,y+dy
    blade=[arm(0,-5),arm(37,-22),arm(44,-10),arm(4,7)]
    m=c.mask(lambda p:p.poly(blade))
    c.put(m,RAIL_INK)
    colour=(61,132,83) if clear else (179,61,42)
    c.put(c.mask(lambda p:p.poly([arm(3,-4),arm(36,-19),arm(41,-11),arm(4,4)])),colour)
    c.put(c.mask(lambda p:p.poly([arm(25,-16),arm(30,-18),arm(35,-8),arm(30,-6)]))*m,RAIL_CREAM)
    c.put(c.mask(lambda p:p.line([arm(5,-4),arm(36,-18)],1.2)),scale(colour,1.4))
    # Behind the pivot: a spectacle lens and operating rod down the mast.
    c.put(c.mask(lambda p:p.ellipse(x,y,8)),RAIL_INK)
    c.put(c.mask(lambda p:p.ellipse(x,y,5.8)),WORK_IRON)
    c.put(c.mask(lambda p:p.ellipse(x,y,3.8)),(107,229,142) if clear else (236,99,52))
    c.put(c.mask(lambda p:p.ellipse(x-.9,y-1.1,1.35)),(255,239,193))
    c.put(c.mask(lambda p:p.line([(x+side*6,y+6),(x+side*8,y+19),(x+side*8,ground-22)],1.8)),RAIL_INK)
    c.put(c.mask(lambda p:p.ellipse(x+side*8,ground-20,3.6)),WORK_IRON)
    rail_bolts(c,[(x,ground-4)],1.3)


def railhead_signal(c, _kit):
    """Stop semaphore on the tramway landing."""
    _railhead_semaphore(c,1414,1000,1120)


def railhead_water_tower(c, k):
    """Band-hooped timber reservoir with structural trestle and filling spout."""
    k.ground=LOW
    tx0,tx1,ttop=2180,2340,1060
    bottom=ttop+120
    # Braced timber trestle and saddle beams, behind the reservoir.
    for x in (2190,2330):
        c.put(c.mask(box(x-7,bottom,x+7,LOW)),WORK_INK)
        c.put(c.mask(box(x-5,bottom,x+4,LOW)),(114,82,56))
        c.put(c.mask(box(x-5,bottom,x-2,LOW-7)),PLANK_LIGHT)
        c.put(c.mask(box(x-11,LOW-13,x+11,LOW)),WORK_IRON)
        rail_bolts(c,[(x-7,LOW-6),(x+7,LOW-6)],1.2)
    for y0,y1 in ((1194,1293),(1293,1395)):
        x_brace(c,2190,2330,y0,y1,WORK_INK,7)
        x_brace(c,2190,2330,y0,y1,(133,101,69),3.5)
        c.put(c.mask(box(2184,y1-4,2336,y1+4)),WORK_INK)
        c.put(c.mask(box(2184,y1-4,2336,y1-2)),PLANK_LIGHT)
        rail_bolts(c,[(2190,y1),(2330,y1)],1.5)
    c.put(c.mask(box(2175,bottom-1,2345,bottom+13)),WORK_INK)
    c.put(c.mask(box(2177,bottom+1,2343,bottom+8)),TIMBER)
    rail_bolts(c,[(x,bottom+5) for x in range(2185,2340,25)],1.2)
    # Individually visible staves and iron tension hoops, orthographic.
    m=planks(c,None,tx0,ttop,tx1,bottom,(122,90,60),step=8,vertical=True,tag='rh_tank')
    c.tone(m*np.clip(abs(c.x-2260)/80,0,1),-.24)
    for y in (ttop+13,ttop+48,ttop+85,bottom-9):
        c.put(c.mask(box(tx0-1,y,tx1+1,y+5)),WORK_INK)
        c.put(c.mask(box(tx0,y+1,tx1,y+3)),WORK_IRON)
        c.put(c.mask(box(tx0,y,tx1,y+1)),WORK_EDGE)
        c.put(c.mask(box(2313,y-1,2322,y+6)),RAIL_INK)
        rail_bolts(c,[(2315,y+2.5),(2320,y+2.5)],1.15)
    # Low pitched metal lid, standing seams and ridge cap stay in frame.
    roof=[(tx0-6,ttop),(tx0-6,ttop-4),(2260,ttop-22),(tx1+6,ttop-4),(tx1+6,ttop)]
    rm=c.mask(lambda p:p.poly(roof))
    c.put(rm,WORK_INK)
    c.put(rm*c.mask(lambda p:p.poly([(tx0-3,ttop-2),(tx0-3,ttop-4),(2260,ttop-20),(tx1+3,ttop-4),(tx1+3,ttop-2)])),(137,142,137))
    c.put(rm*c.mask(lambda p:[p.line([(x,ttop-23),(x,ttop)],1.1) for x in range(tx0-1,tx1+4,8)]),WORK_EDGE,.75)
    c.put(c.mask(lambda p:p.line(roof[1:4],1.3)),WORK_EDGE)
    c.put(c.mask(box(tx0-6,ttop-2,tx1+6,ttop+2)),RAIL_INK)
    # Water level indicator, outlet elbow and hinged filling spout. The
    # bottom of the spout hangs above the ground like the original outlet.
    c.put(c.mask(box(2190,1087,2202,1155)),WORK_INK)
    c.put(c.mask(box(2194,1091,2198,1151)),(146,177,174))
    c.put(c.mask(box(2194,1124,2198,1151)),(67,128,143))
    c.put(c.mask(lambda p:[p.rect(2200,y,2205,y+1) for y in range(1094,1152,8)]),WORK_EDGE)
    pipe(c,[(2200,bottom-18),(2178,bottom-18),(2178,bottom+12),(2140,bottom+37),(2140,bottom+60)],5.5,WORK_IRON)
    for x,y in ((2178,bottom-5),(2140,bottom+49)):
        c.put(c.mask(box(x-7,y-3,x+7,y+3)),WORK_INK)
        c.put(c.mask(box(x-5,y-2,x+5,y)),WORK_EDGE)
    c.put(c.mask(lambda p:p.ellipse(2178,bottom+12,9)),WORK_INK)
    c.put(c.mask(lambda p:p.ellipse(2178,bottom+12,6)),WORK_IRON)
    rail_bolts(c,[(2178,bottom+12)],2)
    machine_valve(c,2200,bottom-18,7)
    c.put(c.mask(box(2133,bottom+58,2147,bottom+63)),RAIL_INK)
    # The game's Dry Dock label remains centered at (2200,1208).
    post(c,2070,1211,LOW,8,TIMBER)
    c.put(c.mask(box(2067,1228,2069,LOW)),PLANK_LIGHT)
    c.put(c.mask(box(2065,LOW-8,2075,LOW)),WORK_INK)
    signboard(c,2052,1194,2348,1228,(65,57,47),(164,143,111),'railhead_dry_dock',accent=None)


def railhead_street_rails(c, _kit):
    """Eastbound street track and its clear semaphore."""
    _yard_rail(c,1200,2400,LOW-8)
    # The mast was at 2384; the larger blade points into the existing frame.
    _railhead_semaphore(c,2384,LOW-220,LOW,clear=True,side=-1)


#: Every piece: its frame in its room, and how it is drawn.
PIECES: Dict[str, Piece] = {
    # frontier_siding_station
    "frontier_siding_station_house": Piece((536, 370, 1590, 640), station_house),
    # frontier_siding_street
    "frontier_lie_down_inn_front": Piece((72, 160, 690, 640), inn_front),
    "frontier_mercantile_front": Piece((670, 220, 1176, 640), mercantile_front),
    "frontier_siding_windmill": Piece((1100, 200, 1420, 640), siding_windmill),
    "frontier_telegraph_office": Piece((1432, 260, 1808, 612), telegraph_office),
    "frontier_telegraph_pole": Piece((1768, 170, 1876, 612), telegraph_pole),
    "frontier_telegraph_landing": Piece((1384, 460, 1464, 628), telegraph_landing),
    "frontier_telegraph_wire_reel": Piece((1400, 548, 1480, 624), telegraph_wire_reel),
    "frontier_telegraph_boardwalk": Piece((1352, 600, 2248, 640), telegraph_boardwalk),
    "frontier_street_direction_signs": Piece((1836, 396, 2296, 626), street_direction_signs),
    "frontier_telegraph_front": Piece((1352, 170, 2296, 640), telegraph_front),
    "frontier_telegraph_front_without_direction_signs": Piece(
        (1352, 170, 2248, 640), lambda c, k: telegraph_front(c, k, direction_signs=False)),
    # frontier_lie_down_inn
    "frontier_lie_down_inn_room": Piece((16, 32, 1264, 512), inn_room),
    # frontier_siding_trestle
    "frontier_trestle_planks": Piece((PLANKS_X0, DECK, PLANKS_X1, DECK + 20), trestle_planks),
    "frontier_empty_engine_bay": Piece((0, 0, 448, 208), empty_engine_bay),
    "frontier_trestle_bent": Piece((16, 664, 184, 1504), trestle_bent),
    "frontier_trestle_sway_brace": Piece((126, 852, 274, 1492), trestle_sway_brace),
    "frontier_trestle_deck_end": Piece((0, 592, 544, 692), trestle_deck_end),
    "frontier_trestle_deck_broken": Piece((604, 592, 1128, 692), trestle_deck_broken),
    "frontier_trestle_hatch": Piece((536, 610, 616, 660), trestle_hatch),
    "frontier_trestle_inspection_walk": Piece((524, 680, 1140, 870), trestle_inspection_walk),
    "frontier_gulch_track": Piece((0, 1486, 800, 1536), gulch_track),
    "frontier_trestle_stop_signal": Piece((1980, 392, 2080, 642), trestle_stop_signal),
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
    "frontier_box_car_1_outside": Piece((530, 470, 1096, 720), loading_car_outside(544, 1024, BOXCAR_RED, "box1")),
    "frontier_box_car_2_outside": Piece((1074, 470, 1656, 720), loading_car_outside(1088, 1568, BOXCAR_BROWN, "box2")),
    "frontier_box_car_3_outside": Piece((1490, 486, 2088, 720), loading_car_outside(1504, 2000, OCHRE_CAR, "box3", roof=496)),
    "frontier_box_car_4": Piece((350, 470, 858, 720), loading_car(364, 844, None, BOXCAR_RED, "box4")),
    "frontier_box_car_4_outside": Piece((350, 470, 858, 720), loading_car_outside(364, 844, BOXCAR_RED, "box4", platform=40)),
    "frontier_rustler": Piece((720, 168, 2400, 720), rustler, px=1.0, body=(744, 202, 2400, 720)),
    "frontier_rustler_smoke": TL.body((1690, 206, 2100, 412), TL.loop(rustler_smoke), px=1.5, frames=16, frame_ms=110),
    # The loose crates (moving platforms' pictures).
    "frontier_loose_crate": Piece((0, 0, 64, 64), loose_crate),
    # frontier_clinker_yard
    "frontier_box_car_5": Piece((350, 470, 858, 720), loading_car(364, 844, None, BOXCAR_BROWN, "box5")),
    "frontier_box_car_5_outside": Piece((350, 470, 858, 720), loading_car_outside(364, 844, BOXCAR_BROWN, "box5", platform=40)),
    "frontier_yard_tracks": Piece((0, 1240, 2400, 1420), yard_tracks, px=1.0),
    "frontier_tipple_shed": Piece((2120, 334, 2404, 1410), tipple_shed, px=1.0),
    # frontier_clinker_works
    "frontier_furnace_house": Piece((90, 0, 856, 640), furnace_house, body=(100, 12, 806, 640)),
    "frontier_furnace_smoke": TL.body((530, 4, 790, 132), TL.loop(furnace_smoke), px=2, frames=16, frame_ms=120),
    "frontier_furnace_fire": TL.body((308, 566, 412, 640), TL.loop(furnace_fire, TL.FIRE[0]), px=3, frames=12, frame_ms=80),
    "frontier_slag_pots": Piece((670, 530, 1544, 640), slag_pots),
    "frontier_works_crane": Piece((598, 280, 1730, 640), works_crane),
    # frontier_clinker_row
    "frontier_shack_brown": Piece((228, 482, 572, 640), shack(240, 560, 528, (136,106,82), "shack_brown")),
    "frontier_shack_teal": Piece((588, 498, 852, 640), shack(600, 840, 544, (105,116,111), "shack_teal")),
    "frontier_shack_drab": Piece((1588, 482, 1892, 640), shack(1600, 1880, 528, (128,116,97), "shack_drab", stove=False, curtains=True)),
    "frontier_shack_red": Piece((1948, 498, 2252, 640), shack(1960, 2240, 544, (136,91,69), "shack_red")),
    "frontier_shack_board": Piece((316, 470, 484, 532), shack_board(322, 478, 475, 523, 528)),
    "frontier_shack_board_long": Piece((1596, 450, 1884, 532), shack_board(1603, 1877, 455, 525, 528)),
    "frontier_wash_stand": Piece((136, 554, 232, 642), wash_stand),
    "frontier_row_barrel": Piece((294, 612, 318, 642), lambda c,k: barrel(c,306,640,13,24)),
    "frontier_row_crate": Piece((764, 604, 818, 642), lambda c,k: cargo_crate(c,770,610,812,640,PLANK_LIGHT,stencil=False)),
    "frontier_row_pump": Piece((850, 408, 1580, 640), row_pump),
    "frontier_row_washing": TL.body((1056, 430, 1344, 496), TL.loop(row_washing), px=3, frames=14, frame_ms=110),
    # frontier_clinker_railhead
    "frontier_railhead_notice": Piece((280, 612, 520, 782), railhead_notice),
    "frontier_railhead_signal": Piece((1402, 994, 1464, 1124), railhead_signal),
    "frontier_railhead_water_tower": Piece((2050, 1036, 2350, 1410), railhead_water_tower, px=1.0),
    "frontier_railhead_street_rails": Piece((1196, 1184, 2402, 1410), railhead_street_rails, px=1.0),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same room-coordinate art as publication.
# The logical frame stays at its published dimensions.
from ._district_props import draw as _draw_piece, frame_size as _piece_size

SCENE_ASSETS = {name: {"size": _piece_size(piece)} for name, piece in PIECES.items()}

def source_frame(target, row, index, density=1):
    from dataclasses import replace
    if row != "idle" or index != 0 or density not in (1, 2, 3):
        raise ValueError("Expected a district idle frame at density 1, 2 or 3")
    piece = PIECES[target]
    return _draw_piece(target, replace(piece, px=piece.px * density), PAL), _piece_size(piece)
