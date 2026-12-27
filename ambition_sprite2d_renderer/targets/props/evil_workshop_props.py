"""The Prototype Workshop off the foot of Castle Godwin's lab tower
(`castle_godwin_workshop`, the Evil dimension): where the castle's failed
prototypes come from.

The room uses the dimensions in the map generator
`castle_kitchens/make_specs.py`.

- `workshop_room`: a stone vault; the open arch west into the tower, its
  iron door folded back; the tool wall, one outline empty (the big
  spanner); the workbench and a plain toaster on it; the
  boiler, copper, its gauge in the red and its pipes up into the vault;
  the blueprints pinned up (a kettle with legs, a searchlight with legs, a
  hound of springs), one stamped REJECTED; the battle kettle on the
  assembly bench, its spout a cannon, with no power in it; the red button on its pedestal.

- `castle_workshop_boiler_steam`: the steam of the boiler's valve, which
  moves.

Animations: ``idle``, 1 frame, and the loop of the steam. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._toon_pen import blend, oval, poly, toon
from ._toon_pen import box as block
from ._town_kit import box, scale
from . import castle_godwin as CG
from .eureka_props import ashlar

W, FLOOR, CEILING = 1280, 512, 48
PAL = {"stone": CG.STONE, "stone_light": CG.STONE_LIGHT, "dark": (22, 18, 26), "lamp": (255, 200, 120)}
STONE, STONE_DARK = CG.STONE, CG.STONE_DARK
RED = CG.RED
WOOD = (96, 64, 44)
WOOD_DARK = (60, 40, 30)
IRON = (52, 52, 60)
STEEL = (130, 136, 146)
COPPER = (190, 104, 60)
COPPER_LIGHT = (232, 150, 96)
BLUEPRINT = (40, 70, 130)
CHALK = (220, 230, 245)
DECK = (84, 82, 85)
DECK_EDGE = (184, 147, 91)


def bench(c, x0, x1, g):
    c.put(c.mask(box(x0, g - 38, x1, g - 32)), WOOD)
    c.put(c.mask(lambda p: [p.rect(x, g - 32, x + 5, g) for x in (x0 + 6, x1 - 11)]), WOOD_DARK)
    c.put(c.mask(box(x0 + 6, g - 12, x1 - 6, g - 9)), WOOD_DARK)


def service_deck(c, x0, x1, y, brackets):
    for x in brackets:
        c.put(c.mask(lambda p: p.poly([(x - 12, y + 12), (x + 18, y + 12), (x - 6, y + 39), (x - 12, y + 39)])), IRON)
        c.put(c.mask(box(x - 12, y + 17, x - 8, y + 39)), DECK)
        c.put(c.mask(lambda p: p.ellipse(x - 10, y + 35, 1.4)), STEEL)
    c.put(c.mask(box(x0, y, x1, y + 16)), IRON)
    c.put(c.mask(box(x0 + 2, y + 6, x1 - 2, y + 12)), DECK)
    c.put(c.mask(box(x0, y, x1, y + 4)), DECK_EDGE)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 9, 1.25) for x in range(x0 + 9, x1 - 3, 22)]), STEEL)


def room(c, k):
    g = FLOOR
    ashlar(c, 16, CEILING, W - 16, g, STONE, course=20, block=40, tag="workshop", vary=0.06)
    c.tone(c.mask(box(16, CEILING, W - 16, g)) * np.clip((200 - c.y) / 150, 0, 1), -0.35)
    for x in range(16, W, 400):
        c.put(c.mask(lambda p: p.poly([(x - 14, g), (x - 14, 140), (x, CEILING), (x + 14, 140), (x + 14, g)])), STONE_DARK)
    c.put(c.mask(box(16, g - 22, W - 16, g)), STONE_DARK)
    # The arch opens to the foot of the lab tower.
    c.put(c.mask(lambda p: (p.rect(16, g - 118, 104, g), p.ellipse(60, g - 118, 44, 20))), STONE_DARK)
    c.put(c.mask(lambda p: (p.rect(24, g - 110, 96, g), p.ellipse(60, g - 110, 36, 16))), (26, 22, 26))
    # Bench under the tool board.
    bench(c, 130, 380, g)
    # Assembly bench with fittings.
    bench(c, 940, 1180, g)
    c.put(c.mask(lambda p: [p.rect(1110 + i * 12, g - 46, 1118 + i * 12, g - 38) for i in range(4)]), (150, 130, 90))
    c.put(c.mask(box(918, CEILING, 940, 196)), IRON)
    c.put(c.mask(box(922, CEILING, 929, 196)), DECK)
    c.put(c.mask(lambda p: (p.ellipse(929, 202, 14), p.line([(929, 214), (929, 276)], 2))), IRON)
    c.put(c.mask(lambda p: (p.ring(929, 278, 5, 2), p.line([(929, 282), (925, 291), (929, 296), (936, 290)], 3))), DECK_EDGE)
    service_deck(c, 416, 896, 336, (440, 642, 866))
    service_deck(c, 976, 1104, 336, (994, 1078))
    c.put(c.mask(box(998, 330, 1078, 336)), WOOD_DARK)
    c.put(c.mask(box(998, 330, 1078, 332)), WOOD)
    service_deck(c, 1056, 1136, 400, (1110,))
    service_deck(c, 1136, 1200, 464, (1160,))


def folded_door(c, _k):
    g = FLOOR
    door = c.mask(box(100, g - 96, 112, g))
    c.put(door, IRON)
    c.put(door * c.mask(lambda p: [p.rect(100, y, 112, y + 2) for y in (g - 80, g - 48, g - 16)]), scale(IRON, 0.6))


def tool_board(c, _k):
    # The tool wall: a board of hooks and outlines, one outline empty.
    c.put(c.mask(box(130, 250, 380, 400)), WOOD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 0.9) for x in range(138, 376, 12) for y in range(258, 396, 12)]), (40, 28, 22))
    tools = [((160, 270), (160, 340), 4), ((200, 270), (200, 330), 3), ((240, 266), (252, 340), 5), ((290, 270), (290, 320), 6)]
    for a, b, w in tools:
        c.put(c.mask(lambda p: p.line([a, b], w)), STEEL)
    c.put(c.mask(lambda p: (p.ellipse(160, 272, 7), p.rect(196, 268, 206, 276), p.poly([(284, 268), (296, 268), (300, 282), (280, 282)]))), STEEL)
    c.put(c.mask(lambda p: (p.ring(340, 280, 9, 1.4), p.ring(340, 376, 11, 1.4), p.line([(340, 289), (340, 365)], 1.4))), (220, 220, 230), 0.8)


def vice(c, _k):
    g = FLOOR
    c.put(c.mask(lambda p: (p.rect(140, g - 52, 170, g - 38), p.rect(150, g - 58, 160, g - 52))), IRON)


#: The ink, the shade and the light of the cartoon pen.
PEN = ((30, 26, 34), (40, 34, 70), (255, 246, 226))


def toaster(pen):
    """A steel toaster with one long slot, a lever and four feet."""
    tx, foot = 290, FLOOR - 38
    for x in (tx - 14, tx + 14):
        pen.shape(block(x - 3.4, foot - 5, x + 3.4, foot, 1), IRON, ink=1.4, shade=1.2, lit=0)
    pen.shape(f"M {tx - 19},{foot - 3} L {tx - 19},{foot - 26} C {tx - 19},{foot - 34} {tx - 14},{foot - 36} {tx - 8},{foot - 36} L {tx + 8},{foot - 36} "
              f"C {tx + 14},{foot - 36} {tx + 19},{foot - 34} {tx + 19},{foot - 26} L {tx + 19},{foot - 3} Z", STEEL, ink=1.8, shade=(4.5, 2.4), lit=1.4)
    pen.fill(block(tx - 12, foot - 33.4, tx + 12, foot - 31.4, .8), PEN[0])
    pen.line(f"M {tx - 15},{foot - 9} L {tx + 14},{foot - 9}", 1.1, blend(STEEL, PEN[0], .5))
    # The slot of the lever, and the lever.
    pen.shape(block(tx + 18, foot - 25, tx + 28, foot - 20.4, 1.4), IRON, ink=1.4, shade=1, lit=.8)


def kettle(pen):
    """The battle kettle: iron on three feet, its spout the barrel of a gun."""
    kx, foot = 1040, FLOOR - 38
    for x in (kx - 20, kx, kx + 20):
        pen.shape(poly([(x - 4, foot - 14), (x + 4, foot - 14), (x + 3, foot), (x - 3, foot)]), IRON, ink=1.6, shade=1.6, lit=0)
    # The barrel.
    pen.shape(poly([(kx + 18, foot - 26), (kx + 46, foot - 47), (kx + 50.4, foot - 41), (kx + 24, foot - 17)]), IRON, ink=2, shade=(0, 3), lit=1.2)
    pen.shape(poly([(kx + 43, foot - 50), (kx + 47, foot - 53), (kx + 53.4, foot - 43.6), (kx + 49, foot - 40.4)]), IRON, ink=2, shade=(0, 2.4), lit=1.2)
    # The bail, the body, its bands, the lid.
    bail = f"M {kx - 21},{foot - 40} C {kx - 20},{foot - 73} {kx + 20},{foot - 73} {kx + 21},{foot - 40}"
    pen.line(bail, 6.4)
    pen.line(bail, 3.2, IRON)
    body = f"M {kx - 26},{foot - 10} C {kx - 33},{foot - 24} {kx - 27},{foot - 44} {kx},{foot - 45} C {kx + 27},{foot - 44} {kx + 33},{foot - 24} {kx + 26},{foot - 10} Z"

    def bands():
        for y in (foot - 34, foot - 17):
            pen.fill(block(kx - 34, y, kx + 34, y + 2), blend(STEEL, PEN[0], .55))
            for x in range(kx - 27, kx + 30, 9):
                pen.fill(oval(x, y - 2.6, 1.1), blend(STEEL, PEN[0], .5))

    pen.shape(body, STEEL, ink=2.2, shade=(8, 4), lit=1.8, marks=bands)
    pen.shape(f"M {kx - 14},{foot - 43} C {kx - 12},{foot - 51} {kx + 12},{foot - 51} {kx + 14},{foot - 43} Z", STEEL, ink=1.8, shade=(3, 1), lit=1.2)
    pen.shape(oval(kx, foot - 52, 3.2), IRON, ink=1.6, shade=1, lit=.8)



def boiler(c, _k):
    g = FLOOR
    # The boiler: copper, the gauge in the red, pipes up into the vault.
    b0, b1 = 430, 620
    boiler = c.mask(lambda p: (p.rect(b0, g - 150, b1, g - 20), p.ellipse((b0 + b1) / 2, g - 150, (b1 - b0) / 2, 18)))
    c.put(boiler, COPPER)
    c.tone(boiler * np.clip((c.x - (b0 + b1) / 2) / ((b1 - b0) / 2), -1, 1), -0.25)
    c.put(boiler * c.mask(lambda p: [p.rect(b0, y, b1, y + 3) for y in (g - 120, g - 70)]), scale(COPPER, 0.7))
    c.put(boiler * c.mask(lambda p: [p.ellipse(x, y, 1.6) for x in range(b0 + 8, b1, 14) for y in (g - 118, g - 68)]), COPPER_LIGHT)
    # Its cradle: two saddles on splayed legs, on a plate that is on the floor.
    c.put(c.mask(lambda p: [p.poly([(x - 9, g - 22), (x + 9, g - 22), (x + 17, g - 5), (x - 17, g - 5)]) for x in (b0 + 28, (b0 + b1) / 2, b1 - 28)]), STEEL)
    c.put(c.mask(lambda p: [p.poly([(x + 2, g - 22), (x + 9, g - 22), (x + 17, g - 5), (x + 6, g - 5)]) for x in (b0 + 28, (b0 + b1) / 2, b1 - 28)]), IRON)
    c.put(c.mask(box(b0, g - 25, b1, g - 20)), scale(COPPER, 0.6))
    c.put(c.mask(box(b0 - 4, g - 6, b1 + 4, g)), IRON)
    c.put(c.mask(box(b0 - 4, g - 6, b1 + 4, g - 4)), STEEL)
    c.put(c.mask(lambda p: (p.rect(b0 + 40, CEILING, b0 + 54, g - 160), p.rect(b1 - 60, CEILING, b1 - 46, g - 160))), COPPER)
    gx, gy = (b0 + b1) / 2, g - 96
    c.put(c.mask(lambda p: p.ellipse(gx, gy, 18)), (236, 230, 210))
    c.put(c.mask(lambda p: p.ring(gx, gy, 18, 3)), IRON)
    c.put(c.mask(lambda p: p.poly([(gx, gy), (gx + 16 * math.cos(-0.5), gy + 16 * math.sin(-0.5)), (gx + 16 * math.cos(0.3), gy + 16 * math.sin(0.3))])), RED, 0.7)
    c.put(c.mask(lambda p: p.line([(gx, gy), (gx + 14 * math.cos(0.15), gy + 14 * math.sin(0.15))], 1.6)), (30, 28, 30))
    c.put(c.mask(lambda p: (p.rect(b0 + 30, g - 46, b0 + 70, g - 26), p.ellipse(b0 + 50, g - 36, 10))), (40, 20, 14))
    c.light(c.mask(lambda p: p.ellipse(b0 + 50, g - 36, 16), blur=6), (255, 140, 60), 0.6)
    # The relief valve. What leaves it is `castle_workshop_boiler_steam`.
    c.put(c.mask(lambda p: (p.rect(b1 - 24, g - 172, b1 - 16, g - 154), p.rect(b1 - 28, g - 176, b1 - 12, g - 171))), IRON)
    c.put(c.mask(box(b1 - 22, g - 170, b1 - 20, g - 156)), STEEL)


def boiler_steam(pen, t):
    """The steam that leaves the relief valve. (0, 0) is its mouth."""
    TL.smoke(pen, t, (0, 2), (13, -78), (3.4, 10), count=8, look=TL.STEAM, ink=1.5, seed=6, curve=1.4)


def blueprints(c, _k):
    # The blueprints, one stamped REJECTED.
    for i, x in enumerate((680, 760, 840)):
        c.put(c.mask(box(x, 170, x + 70, 260)), BLUEPRINT)
        c.put(c.mask(lambda p: p.ellipse(x + 35, 172, 2.4)), RED)
        if i == 0:   # a kettle with legs
            pts = lambda p: (p.ring(x + 35, 210, 16, 1), p.line([(x + 51, 206), (x + 62, 198)], 1), p.line([(x + 26, 225), (x + 20, 248)], 1), p.line([(x + 44, 225), (x + 50, 248)], 1))
        elif i == 1:  # a searchlight with legs
            pts = lambda p: (p.ring(x + 35, 205, 12, 1), p.line([(x + 23, 205), (x + 8, 190)], 1), p.line([(x + 30, 217), (x + 22, 248)], 1), p.line([(x + 40, 217), (x + 48, 248)], 1), p.line([(x + 35, 217), (x + 35, 248)], 1))
        else:        # a hound of springs
            pts = lambda p: (p.line([(x + 14, 220), (x + 54, 220)], 1), p.ring(x + 58, 212, 6, 1), [p.line([(x + xx, 220), (x + xx + 3 * ((j % 2) * 2 - 1), 228 + j % 3), (x + xx, 248)], 1) for j, xx in enumerate((18, 26, 44, 52))])
        c.put(c.mask(pts), CHALK)
    c.put(c.mask(lambda p: p.poly([(752, 230), (836, 210), (840, 226), (756, 246)])), RED, 0.85)


def control(c, _k):
    g = FLOOR
    # The red button on its pedestal. Do not.
    px = 1220
    c.put(c.mask(lambda p: (p.rect(px - 8, g - 40, px + 8, g), p.rect(px - 12, g - 44, px + 12, g - 40))), IRON)
    c.put(c.mask(lambda p: p.ellipse(px, g - 46, 7, 4)), RED)
    c.put(c.mask(lambda p: p.poly([(px - 14, g - 44), (px + 14, g - 44), (px + 10, g - 62), (px - 10, g - 62)])), (200, 220, 240), 0.3)


PIECES: Dict[str, Piece] = {
    "castle_workshop_folded_door": Piece((98, 416, 114, 512), folded_door),
    "castle_workshop_tool_board": Piece((127, 247, 383, 403), tool_board),
    "castle_workshop_vice": Piece((138, 452, 172, 476), vice),
    "castle_workshop_toaster": Piece((268, 435, 323, 477), toon(toaster, *PEN), body=(270, 437, 320.25, 474.75)),
    "castle_workshop_boiler": Piece((425, 32, 633, 512), boiler, body=(430, 48, 633, 512)),
    "castle_workshop_boiler_steam": TL.body((-18, -96, 34, 4), TL.loop(boiler_steam), px=3, frames=16, frame_ms=100),
    "castle_workshop_blueprints": Piece((677, 167, 913, 263), blueprints),
    "castle_workshop_kettle": Piece((1007, 400, 1098, 477), toon(kettle, *PEN), body=(1010, 404, 1094, 474.75)),
    "castle_workshop_control": Piece((1204, 449, 1236, 512), control),
    "castle_workshop_step": Piece((0, 0, 80, 40),
                                  lambda c, _: service_deck(c, 0, 80, 0, (18, 58))),
    "workshop_room": Piece((16, CEILING, W - 16, FLOOR), room),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
