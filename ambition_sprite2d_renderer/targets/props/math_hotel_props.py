"""Hylbert's Hotel (Math dimension): the hotel that always has a room.

Drawn in each room's coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/math_town/make_specs.py`.

- `math_hotel_entrance`: its front, in one bay of the passage under Euclid
  Street's first terrace (x 2080..2240, the vault y 1184, the street y 1280):
  a brass revolving door under a striped canopy, an infinity over it, lit
  windows, bay trees in tubs.
- `math_hotel_lobby_room`: the lobby (1280 x 576, floor y 512): the front
  desk (its top y 464) with the bell and the register, the key rack behind
  it whose rows of hooks run off to a point and never end, a chandelier, the
  staff door, the ballroom door, the cold arch of the haunted
  spectral wing, and the passage to floor 0's rooms.
- `math_hotel_call_button`: a landing's call button (24 x 40), rows ``idle``
  (unlit) and ``lit`` (2 frames, a slow pulse): the game lights it while the
  landing has a call.
- `math_hotel_directory`: the lobby's guest directory (x 180..440, y 150..330):
  a mahogany board in a brass frame under a GUESTS plaque.
- `math_hotel_corridor_floor`: a corridor's floor in section (1600 x 160 under
  y 480): a patterned runner on oak boards over a mahogany skirt.
- `math_hotel_floor_tile`: a room's floor in section (320 x 64), one tile
  that repeats with no seam (lobby, lift, guest rooms).
- `math_hotel_corridor_room`: a floor's corridor (1600 x 640, floor y 480):
  damask over wainscot under a lowered ceiling, a brass number plate over each
  of the six doors (the doors are drawn by their zones), sconces, and at the
  east end the stairwell: a carpeted stair with a brass rail up 96 to a
  landing whose arch leads to the floor above. An arch at the west end is the
  way in from the floor below (from the lobby on floor 0). The hotel is a
  helix, unrolled: holding right climbs floor after floor.

- `math_hotel_lift_doors`: the lift's doors (120 x 200, the floor at the
  bottom; the doorway 88 x 156 at x 16): a brass surround, two brass leaves
  with reeding and a sunburst, a black indicator window over them (the game
  writes the floor in it). Row ``open``: 8 frames, the leaves closed (0) to
  open (7), the cabin's warm light behind; the game shows the frame the
  lift's state asks for.
- `math_hotel_lift_cabin`: the cabin (384 wide in a room 640 x 448, floor y
  384): mahogany panels, a brass handrail and two ceiling lamps. No window.

Animations: ``idle``, 1 frame each (and the doors' ``open``). No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._finish import bump, contour, relief
from ._district_props import Piece, targets
from ._hotel_surfaces import AMBER, glazed_opening, infinity_path, molding, sconce, wash
from .math_town_interiors import letters
from ._town_kit import box, mix, scale
from .castle_godwin import lettering
from .eureka_props import Batch, edge_line, panels
from .math_town_terraces import PAL

BRASS = PAL["brass"]
WOOD = (110, 62, 44)
WOOD_DARK = (70, 38, 28)
WOOD_LIGHT = (170, 110, 70)
CLARET = (128, 30, 44)
GREEN = (44, 92, 70)
PAPER = (232, 214, 170)
GOLD = (232, 190, 90)
CREAM = (236, 226, 200)

# The entrance, in the street's coordinates.
BAY_X0, BAY_X1, VAULT, STREET = 2080, 2240, 1184, 1280
DOOR_X = 2136
# The lobby.
LOBBY_W, LOBBY_H, LOBBY_FLOOR, LOBBY_CEILING = 1280, 576, 512, 32
DESK_X0, DESK_X1, DESK_TOP = 520, 760, 464
# The corridor (`make_specs.py` `corridor_shell`): a camera's height and a
# stair's rise tall; the stair climbs at its east end to the next floor.
CORR_W, CORR_H, CORR_FLOOR, CORR_CEILING = 1600, 640, 480, 32
CORR_DOORS = tuple(300 + 174 * k for k in range(6))
STAIR_RISE, STAIR_RUN, STAIR_TOP = 96, 256, 112
STAIR_X0 = CORR_W - STAIR_TOP - STAIR_RUN
STAIR_X1 = STAIR_X0 + STAIR_RUN
CORR_SOFFIT = CORR_CEILING + STAIR_RISE
STAIR_STEPS = 6


def infinity(c, cx, cy, rx, colour, width=1.4, glow=0.0):
    pts = infinity_path(cx, cy, rx, rx * .32)
    if glow:
        c.light(c.mask(lambda p: p.line(pts, width * 5), blur=4), colour, glow)
    c.put(c.mask(lambda p: p.line(pts, width)), colour)


def hotel_entrance(c, k):
    """The hotel's front in its bay of the passage."""
    x0, x1, top, g = BAY_X0, BAY_X1, VAULT, STREET
    stone = (192, 158, 120)
    wash(c, (x0 + 5, top + 15, x1 - 5, g), stone)
    c.put(c.mask(lambda p: [p.line([(x0 + 5, y), (x1 - 5, y)], .7)
                            for y in range(top + 26, g, 11)]), scale(stone, .74))
    molding(c, x0 + 3, x1 - 3, top + 12, 6, stone)
    molding(c, x0 + 5, x1 - 5, g - 9, 9, scale(stone, .82))
    for wx in (x0 + 22, x1 - 22):
        k.window(wx, g - 66, 16, 26, "arch", lit=0.85, frame=BRASS, tag=("hotel_win", wx))
    dx0, dx1 = DOOR_X - 2, DOOR_X + 50
    c.put(c.mask(lambda p: p.arch(dx0 - 5, g - 67, dx1 + 5, g)), WOOD_DARK)
    c.put(c.mask(lambda p: p.arch(dx0 - 2, g - 63, dx1 + 2, g)), BRASS)
    c.put(c.mask(lambda p: p.arch(dx0 + 1, g - 60, dx1 - 1, g - 2)), (79, 112, 104))
    for x in (dx0 + 11, (dx0 + dx1) / 2, dx1 - 11):
        c.put(c.mask(box(x - 1, g - 44, x + 1, g - 2)), BRASS)
    c.put(c.mask(lambda p: p.poly([(dx0 + 3, g - 24), (dx1 - 4, g - 46),
                                  (dx1 - 4, g - 39), (dx0 + 3, g - 17)])), (166, 182, 138), .44)
    molding(c, dx0 - 5, dx1 + 5, g - 4, 4, BRASS)
    k.awning(dx0 - 14, dx1 + 14, g - 66, 12, (CLARET, CREAM), tag="hotel_canopy")
    cx = (dx0 + dx1) / 2
    c.put(c.mask(lambda p: p.ellipse(cx, top + 23, 19, 10)), WOOD_DARK)
    infinity(c, cx, top + 23, 13, GOLD, 1.6, glow=.32)
def hotel_planter(c, _k):
    c.put(c.mask(lambda p: p.poly([(3, 34), (21, 34), (18, 50), (6, 50)])), (165, 85, 56))
    molding(c, 3, 21, 34, 4, (191, 103, 65))
    c.put(c.mask(lambda p: (p.rect(11, 17, 13, 34), p.ellipse(12, 12, 9, 12))), (33, 68, 51))
    c.put(c.mask(lambda p: (p.ellipse(8, 8, 4, 6), p.ellipse(14, 14, 4, 7),
                            p.ellipse(10, 20, 4, 4))), (79, 118, 65))


def hotel_palm(c, _k):
    x, g = 74, 108
    c.put(c.mask(lambda p: p.poly([(x - 17, g - 29), (x + 17, g - 29), (x + 12, g), (x - 12, g)])), CLARET)
    molding(c, x - 19, x + 19, g - 31, 6, (153, 66, 52))
    c.put(c.mask(lambda p: p.line([(x - 4, g - 30), (x - 1, 60), (x + 3, 43)], 4)), WOOD_LIGHT)
    rng = c.rand("hotel_palm")
    for side in (-1, 1):
        for tilt in range(4):
            reach = 61 - tilt * 9 + rng.uniform(-4, 4)
            rise = 21 + tilt * 9
            path = [(x + 3 + side * reach * t, 43 - rise * t + (18 - tilt * 4) * t*t)
                    for t in np.linspace(0, 1, 13)]
            c.put(c.mask(lambda p: p.line(path, 1.7)), (108, 124, 67))
            for i, (px, py) in enumerate(path[2:-1]):
                size = 11 - i * .8
                c.put(c.mask(lambda p: p.poly([(px - side*3, py), (px + side*(size*.7), py - size),
                                               (px + side*3, py + .8),
                                               (px + side*size, py + size*1.28)])),
                      (48 + tilt * 6, 99 + tilt * 7, 63))



def key_rack(c, x0, y0, x1, y1):
    """Rows of hooks with keys, the rows closing up toward a point so they
    never end."""
    c.put(c.mask(box(x0 - 7, y0 - 7, x1 + 7, y1 + 7)), (43, 31, 28))
    c.put(c.mask(box(x0 - 5, y0 - 5, x1 + 5, y1 + 5)), BRASS)
    interior = c.mask(box(x0, y0, x1, y1))
    c.paint(interior, c.ramp([(y0, (42, 29, 31)), ((y0 + y1) / 2, (76, 46, 36)),
                              (y1, (48, 30, 30))]))
    # Leave the part of the board below the divider clear for the register text.
    divider = y0 + 96
    molding(c, x0, x1, divider, 3, WOOD_LIGHT)
    vx, vy = x1 - 9, (y0 + divider) / 2
    b = Batch(c)
    rows = 5
    for r in range(rows):
        y = y0 + 12 + r * (divider - y0 - 26) / (rows - 1)
        b.add((150, 99, 59), .38, lambda p, y=y: p.line([(x0 + 6, y + 12), (vx, vy)], 1.4))
        for i in range(90):
            t = 1 - 0.93 ** i
            x = x0 + 10 + (vx - x0 - 10) * t
            yy = y + (vy - y) * t
            s = 1 - t
            if s < 0.06:
                break
            b.add(BRASS, 1.0, lambda p, x=x, yy=yy, s=s: (p.rect(x - 0.6 * s, yy - 4 * s, x + 0.6 * s, yy), p.ellipse(x, yy + 3 * s, 2.2 * s, 2.2 * s)))
            if (i * 7 + r * 3) % 5:
                b.add(GOLD, 1.0, lambda p, x=x, yy=yy, s=s: p.rect(x - 0.8 * s, yy + 4 * s, x + 0.8 * s, yy + 12 * s))
    b.draw()
    c.light(c.mask(lambda p: p.ellipse(vx, vy, 13, 11), blur=9), AMBER, .45)
    c.put(c.mask(lambda p: p.ellipse(vx, vy, 2.4)), GOLD)


def lobby_plaque(c, cx, y, width, text):
    """Draw a brass nameplate with dark letters."""
    x0, x1 = cx - width / 2, cx + width / 2
    c.put(c.mask(box(x0, y, x1, y + 21)), BRASS)
    c.put(c.mask(box(x0 + 2, y + 2, x1 - 2, y + 19)), CREAM)
    lettering(c, text, cx, y + 6, 9, WOOD_DARK)


def ballroom_entry(c, floor):
    """Draw the arch and the ballroom sign."""
    c.put(c.mask(lambda p: p.arch(275, floor - 126, 373, floor)), BRASS)
    c.put(c.mask(lambda p: p.arch(279, floor - 122, 369, floor)), WOOD_DARK)
    lobby_plaque(c, 324, floor - 156, 104, "BALLROOM")


# The spectral wing's arch in the lobby (its zone x 980..1036).
SPECTRAL_X0, SPECTRAL_X1 = 972, 1044
HAUNT = (150, 170, 255)


def spectral_arch(c, floor):
    """Draw the cold stone arch of the haunted wing: no door in it, a dark
    stair going down, a faint glow, and its plaque."""
    x0, x1 = SPECTRAL_X0, SPECTRAL_X1
    c.put(c.mask(lambda p: p.arch(x0 - 6, floor - 134, x1 + 6, floor)), (92, 96, 112))
    c.tone(c.mask(lambda p: p.arch(x0 - 6, floor - 134, x1 + 6, floor)) * (c.noise("spectral_arch", 4, 8, 2) - 0.5), 0.25)
    c.put(c.mask(lambda p: p.arch(x0, floor - 128, x1, floor)), (22, 18, 34))
    for i in range(5):
        y = floor - 10 - i * 14
        c.put(c.mask(box(x0 + 10 + i * 6, y, x1 - 4, y + 3)), (46, 42, 62))
    c.light(c.mask(lambda p: p.ellipse((x0 + x1) / 2, floor - 70, 26, 48), blur=14), HAUNT, 0.35)
    lobby_plaque(c, (x0 + x1) / 2, floor - 160, 108, "SPECTRAL WING")


def rooms_passage(c, floor, edge):
    """Draw the open passage at the east edge of the lobby."""
    c.put(c.mask(box(1092, floor - 116, edge, floor)), BRASS)
    c.put(c.mask(box(1098, floor - 110, edge, floor)), WOOD_DARK)
    c.put(c.mask(lambda p: p.poly([
        (1098, floor - 110), (1156, floor - 88), (edge, floor - 88), (edge, floor - 110),
    ])), WOOD)
    c.put(c.mask(lambda p: p.poly([
        (1098, floor), (1156, floor - 18), (edge, floor - 18), (edge, floor),
    ])), (149, 104, 74))
    c.put(c.mask(lambda p: p.poly([
        (1107, floor), (1162, floor - 12), (edge, floor - 12), (edge, floor),
    ])), CLARET)
    for x, top in ((1118, floor - 94), (1172, floor - 85), (1225, floor - 85)):
        c.put(c.mask(box(x - 2, top, x + 2, top + 14)), GOLD)
        c.light(c.mask(lambda p: p.ellipse(x, top + 7, 8), blur=7), (255, 215, 130), 0.6)
    lobby_plaque(c, 1176, floor - 146, 92, "ROOMS")
    c.put(c.mask(lambda p: p.line([(1230, floor - 137), (1246, floor - 137)], 1.8)), GOLD)
    c.put(c.mask(lambda p: p.poly([(1246, floor - 142), (1252, floor - 137), (1246, floor - 132)])), GOLD)


def lobby_fanlight(c, x, y, w, bottom):
    """Draw leaded glass above the stair and the street doors."""
    half = w / 2
    glass = glazed_opening(c, (x - half, y, x + half, bottom),
                           frame=(168, 116, 71), tint=(116, 146, 152))
    rise = min(half, (bottom - y) * .8)
    spring = y + rise
    b = Batch(c)
    for angle in np.linspace(math.pi, math.tau, 9):
        end = (x + half * math.cos(angle), spring + rise * math.sin(angle))
        b.add(WOOD_DARK, 1, lambda p, end=end: p.line([(x, spring), end], 1.7))
    for step in (-.66, -.33, 0, .33, .66):
        b.add(WOOD_DARK, 1, box(x + step*half - .8, spring, x + step*half + .8, bottom))
    b.draw()
    molding(c, x - half, x + half, spring - 2, 4, BRASS)
    c.put(c.mask(lambda p: p.poly([
        (x - half, bottom - 40), (x + half, spring - 24),
        (x + half, spring - 7), (x - half, bottom - 23),
    ])) * glass, (178, 191, 203), .14)


def lobby_chandelier(c, x, y):
    """Hang glass shades from a brass ring below the cornice."""
    c.light(c.mask(lambda p: p.ellipse(x, y + 54, 162, 65), blur=47), AMBER, .24)
    c.put(c.mask(lambda p: (p.ellipse(x, y - 49, 12, 3),
                            p.line([(x, y - 49), (x, y - 6)], 2.4))), BRASS)
    c.put(c.mask(lambda p: p.ellipse(x, y + 5, 62, 14)), WOOD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x, y + 3, 60, 11)), BRASS)
    shades = [(-49, 5), (-27, 12), (0, 15), (27, 12), (49, 5)]
    b = Batch(c)
    for dx, dy in shades:
        b.add(WOOD_DARK, 1, lambda p, dx=dx, dy=dy: p.line([(x, y - 8), (x + dx, y + dy)], 2.1))
        b.add((251, 225, 167), 1, lambda p, dx=dx, dy=dy: p.ellipse(x + dx, y + dy + 5, 7, 9))
        b.add(GOLD, 1, box(x + dx - 4, y + dy - 5, x + dx + 4, y + dy))
    b.draw()
    c.light(c.mask(lambda p: [p.ellipse(x + dx, y + dy + 5, 11, 11)
                              for dx, dy in shades], blur=7), AMBER, .47)


def lobby_room(c, k):
    """The lobby."""
    x0, x1, g = 16, LOBBY_W - 16, LOBBY_FLOOR
    k.ground = g
    top = LOBBY_CEILING
    wall = wash(c, (x0, top, x1, g), (22, 62, 65), cloth=(57, 73, (123, 152, 130)))
    c.tone(wall * (c.noise("lobby_fabric", 5, 7, 2) - .5), .16)
    panels(c, x0, g - 96, x1, g, (46, 60, 58), 16, "lobby_wainscot")
    molding(c, x0, x1, g - 102, 7, (162, 135, 93))
    molding(c, x0, x1, g - 9, 9, WOOD_DARK)
    for x in (447, 853, 1081):
        wash(c, (x - 14, top, x + 14, g), (168, 143, 107))
        fluting = c.mask(lambda p: [p.rect(x + dx, top + 23, x + dx + 1.7, g - 25)
                                    for dx in (-10, -5, 0, 5, 10)])
        c.put(fluting, (218, 188, 132), .72)
        c.put(c.mask(box(x + 11, top + 18, x + 14, g - 25)), WOOD_DARK, .61)
        molding(c, x - 15, x + 15, g - 25, 25, WOOD)
        molding(c, x - 14, x + 14, top + 14, 12, BRASS)
    molding(c, x0, x1, top, 14, WOOD)
    molding(c, x0, x1, top + 14, 6, BRASS)
    lobby_fanlight(c, 103, 90, 124, 317)
    lobby_fanlight(c, 310, 57, 226, 385)
    lobby_fanlight(c, 650, 61, 366, 406)
    lobby_fanlight(c, 968, 61, 190, 277)
    lobby_fanlight(c, 1171, 90, 139, 317)
    for x in (465, 836, 1044):
        sconce(c, x, g - 195)
    # The door back to the street (its zone x 40..88).
    c.put(c.mask(lambda p: p.arch(32, g - 120, 96, g)), BRASS)
    c.put(c.mask(lambda p: p.arch(38, g - 114, 90, g)), WOOD_DARK)
    lobby_plaque(c, 64, g - 146, 84, "STREET")
    spectral_arch(c, g)
    ballroom_entry(c, g)
    # The key rack behind the desk, and the desk.
    key_rack(c, 460, 150, 840, 330)
    c.put(c.mask(lambda p: p.ellipse(650, 124, 40, 16)), WOOD_DARK)
    c.put(c.mask(lambda p: p.ellipse(650, 123, 36, 12)), (36, 65, 64))
    infinity(c, 650, 123, 24, GOLD, 2.0)
    lobby_plaque(c, 584, 68, 120, "NO VACANCY")
    lobby_plaque(c, 716, 68, 120, "VACANCY")
    panels(c, DESK_X0, DESK_TOP, DESK_X1, g, (78, 44, 35), 4, "desk")
    molding(c, DESK_X0 - 8, DESK_X1 + 8, DESK_TOP, 7, (173, 155, 123))
    molding(c, DESK_X0, DESK_X1, g - 7, 7, WOOD_DARK)
    c.put(c.mask(lambda p: p.ellipse(640, g - 26, 25, 13)), WOOD_DARK)
    infinity(c, 640, g - 26, 14, BRASS, 1.5)
    bx = DESK_X0 + 40
    c.put(c.mask(lambda p: (p.rect(bx - 7, DESK_TOP - 2, bx + 7, DESK_TOP), p.ellipse(bx, DESK_TOP - 3, 5.5, 5), p.rect(bx - 0.6, DESK_TOP - 11, bx + 0.6, DESK_TOP - 7))), BRASS)
    rx = DESK_X1 - 60
    c.put(c.mask(lambda p: p.poly([(rx - 22, DESK_TOP - 2), (rx + 22, DESK_TOP - 2), (rx + 18, DESK_TOP - 8), (rx - 18, DESK_TOP - 8)])), PAPER)
    c.put(c.mask(lambda p: [p.rect(rx - 16, DESK_TOP - 7 + i * 1.4, rx + (8 if i % 2 else 14), DESK_TOP - 6.6 + i * 1.4) for i in range(4)]), (90, 80, 70))
    c.put(c.mask(lambda p: p.line([(rx + 10, DESK_TOP - 4), (rx + 26, DESK_TOP - 16)], 1.0)), (40, 40, 60))
    c.put(c.mask(lambda p: p.arch(868, g - 128, 944, g)), BRASS)
    c.put(c.mask(lambda p: p.arch(876, g - 120, 936, g)), WOOD_DARK)
    lobby_plaque(c, 908, g - 152, 72, "STAFF")
    rooms_passage(c, g, x1)
    lobby_chandelier(c, 308, top + 68)
    lobby_chandelier(c, 980, top + 68)
    c.put(c.mask(lambda p: p.ellipse(640, g - 1, 220, 4)), CLARET, 0.8)


def corridor_room(c, k):
    """A floor's corridor: damask over wainscot under a lowered ceiling, the
    brass frames of the six room numbers, sconces, and at the east end the
    stairwell: a carpeted stair with a brass rail up to the landing, where
    the next floor begins."""
    x0, x1, g = 0, CORR_W, CORR_FLOOR
    top = g - STAIR_RISE
    k.ground = g
    cloth = (31, 38, (85, 129, 133))
    wash(c, (x0, CORR_SOFFIT, STAIR_X0, g), (32, 65, 70), cloth=cloth)
    wash(c, (STAIR_X0, CORR_CEILING, x1, g), (32, 52, 69), cloth=cloth)
    panels(c, x0, CORR_CEILING, STAIR_X0, CORR_SOFFIT, (58, 38, 37), 8, "corr_soffit")
    molding(c, x0, STAIR_X0, CORR_SOFFIT, 13, WOOD)
    molding(c, x0, STAIR_X0, CORR_SOFFIT + 13, 4, BRASS)
    molding(c, STAIR_X0, x1, CORR_CEILING, 13, WOOD)
    molding(c, STAIR_X0, x1, CORR_CEILING + 13, 4, BRASS)
    c.put(c.mask(box(STAIR_X0 - 8, CORR_CEILING, STAIR_X0, CORR_SOFFIT + 17)), WOOD_DARK)
    # The wainscot along the corridor, and along the stair, its top
    # following the stair's line.
    panels(c, x0, g - 90, STAIR_X0, g, (75, 43, 37), 16, "corr_wainscot")
    molding(c, x0, STAIR_X0, g - 93, 7, WOOD_LIGHT)
    molding(c, x0, STAIR_X0, g - 13, 9, WOOD_DARK)
    rail = lambda x: g - (x - STAIR_X0) / STAIR_RUN * STAIR_RISE  # noqa: E731
    c.put(c.mask(lambda p: p.poly([(STAIR_X0, g - 90), (STAIR_X1, top - 90), (x1, top - 90), (x1, g), (STAIR_X0, g)])), WOOD)
    c.put(c.mask(lambda p: p.line([(STAIR_X0, g - 90), (STAIR_X1, top - 90), (x1, top - 90)], 3.0)), WOOD_DARK)
    c.put(c.mask(box(x0, g - 4, STAIR_X0, g)), CLARET)
    # The top of the runner follows the walkable slope. Draw the step faces
    # and stringer below this line.
    run = STAIR_RUN / STAIR_STEPS
    c.put(c.mask(lambda p: p.poly([(STAIR_X0, g), (STAIR_X1, top), (STAIR_X1, g)])), WOOD_DARK)
    for i in range(1, STAIR_STEPS):
        sx = STAIR_X0 + i * run
        sy = rail(sx)
        molding(c, sx, sx + run, sy, min(i * 2.5, 9), (108, 63, 47))
        c.put(c.mask(box(sx, sy + 3, sx + 2, g)), (53, 32, 32))
    c.put(c.mask(lambda p: p.poly([(STAIR_X0, g), (STAIR_X1, top),
                                  (STAIR_X1, top + 7), (STAIR_X0, g + 7)])), (151, 53, 65))
    c.put(c.mask(lambda p: p.line([(STAIR_X0, g), (STAIR_X1, top)], 1.4)), (218, 155, 104))
    panels(c, STAIR_X1, top, x1, g, WOOD_DARK, 2, "stair_landing")
    edge_line(c, STAIR_X1, x1, top, WOOD_LIGHT, 4)
    # The brass handrail on its balusters, up the stair and along the landing.
    hand = 64
    c.put(c.mask(lambda p: p.line([(STAIR_X0 - 20, g - hand), (STAIR_X0, g - hand), (STAIR_X1, top - hand), (x1, top - hand)], 2.4)), BRASS)
    for i in range(STAIR_STEPS + 1):
        bx = STAIR_X0 + i * run
        by = rail(min(bx, STAIR_X1)) if bx <= STAIR_X1 else top
        c.put(c.mask(box(bx - 1, by - hand, bx + 1, by)), BRASS, 0.9)
    c.put(c.mask(lambda p: p.ellipse(STAIR_X0 - 20, g - hand, 4, 4)), BRASS)
    c.put(c.mask(box(STAIR_X0 - 22, g - hand, STAIR_X0 - 18, g)), BRASS)
    # The way up at the landing's end: an arch into the floor above.
    ax = x1 - 52
    c.put(c.mask(lambda p: p.arch(ax - 44, top - 120, x1, top)), BRASS)
    c.put(c.mask(lambda p: p.arch(ax - 38, top - 114, x1, top)), (60, 26, 34))
    c.light(c.mask(lambda p: p.ellipse(x1 - 10, top - 50, 40, 60), blur=20), (255, 220, 160), 0.35)
    lobby_plaque(c, ax - 6, top - 146, 86, "UP")
    # The way in at the west end: an arch from the floor below.
    c.put(c.mask(lambda p: p.arch(0, g - 120, 44, g)), BRASS)
    c.put(c.mask(lambda p: p.arch(0, g - 114, 38, g)), (60, 26, 34))
    corridor_landing(c, g)
    # The brass frames for the room numbers (the doors are drawn by their
    # zones, so a floor without a room shows no door).
    for dx in CORR_DOORS:
        c.put(c.mask(lambda p: p.arch(dx - 37, g - 143, dx + 37, g)), (38, 28, 30))
        c.put(c.mask(lambda p: p.arch(dx - 35, g - 141, dx + 32, g)), (157, 103, 59))
        c.put(c.mask(lambda p: p.arch(dx - 29, g - 134, dx + 29, g)), (52, 34, 31))
        c.put(c.mask(box(dx + 29, g - 105, dx + 35, g)), (81, 50, 41))
        c.put(c.mask(box(dx - 31, g - 190, dx + 31, g - 149)), (44, 32, 31))
        c.put(c.mask(box(dx - 28, g - 187, dx + 28, g - 152)), (139, 96, 62))
        c.put(c.mask(box(dx - 25, g - 184, dx + 25, g - 155)), (45, 37, 37))
    for x in [d + 87 for d in CORR_DOORS[:-1]]:
        corridor_window(c, x, CORR_SOFFIT + 44, 107, g - 76)
        sconce(c, x + 67, g - 225, scale_px=.92)
    lx = STAIR_X0 + STAIR_RUN // 2
    corridor_window(c, lx, CORR_CEILING + 69, 131, top - 106)
    sconce(c, lx + 91, CORR_CEILING + 116)


def corridor_landing(c, floor):
    """Frame the lift landing with a leaded fanlight."""
    x, top, sill = 164, 193, floor - 88
    c.light(c.mask(lambda p: p.ellipse(x, top + 90, 101, 116), blur=34), AMBER, .29)
    c.put(c.mask(lambda p: p.arch(x - 82, top - 9, x + 82, sill + 8)), (31, 33, 39))
    c.put(c.mask(lambda p: p.arch(x - 77, top - 5, x + 77, sill + 4)), (149, 104, 64))
    glass = c.mask(lambda p: p.arch(x - 70, top + 2, x + 70, sill))
    c.paint(glass, c.ramp([(top, (77, 120, 132)), (top + 68, (37, 73, 92)),
                           (sill, (28, 42, 55))]))
    spring = top + 72
    for dx in (-52, -35, -17, 17, 35, 52):
        c.put(glass * c.mask(box(x + dx - .8, spring, x + dx + .8, sill)), (111, 97, 82), .76)
    for i in range(1, 8):
        a = math.pi * i / 8
        end = (x + 70 * math.cos(a), spring - 70 * math.sin(a))
        c.put(glass * c.mask(lambda p: p.line([(x, spring), end], 1.25)), (153, 117, 76), .78)
    c.put(c.mask(lambda p: p.ellipse(x, spring - 3, 34, 17)), (40, 49, 60))
    c.put(c.mask(lambda p: p.ellipse(x, spring - 3, 32, 15)), (181, 130, 74))
    c.put(c.mask(lambda p: p.ellipse(x, spring - 3, 29, 13)), (42, 66, 75))
    infinity(c, x, spring - 3, 21, (232, 184, 113), width=1.8)
    molding(c, x - 84, x + 84, sill - 4, 9, (171, 113, 68))
    sconce(c, x + 94, floor - 213, scale_px=.86)


def corridor_window(c, x, top, width, sill):
    """Set the glass behind a deep jamb and stone sill."""
    left, right = x - width / 2, x + width / 2
    glass = glazed_opening(c, (left + 6, top + 6, right - 9, sill - 5),
                           frame=(181, 132, 87), tint=(78, 119, 140))
    c.put(glass * c.mask(lambda p: p.poly([
        (right - 22, top + 12), (right, top), (right, sill), (right - 11, sill - 7),
    ])), (58, 51, 63), .83)
    c.put(glass * c.mask(box(x - .9, top + 7, x + 1.4, sill - 4)), (77, 61, 51), .85)
    spring = top + width / 2
    c.put(glass * c.mask(box(left, spring - 1, right, spring + 1.5)), (109, 82, 58), .89)
    c.put(glass * c.mask(lambda p: p.poly([
        (left, sill - 34), (right, spring + 16), (right, spring + 29), (left, sill - 21),
    ])), (144, 170, 186), .11)
    molding(c, left - 8, right + 8, sill - 3, 9, (164, 123, 89))
    c.put(c.mask(box(left - 3, sill + 6, right + 3, sill + 11)), (44, 42, 47), .76)


def corridor_floor(c, k):
    """A corridor's floor, in section: a patterned runner on oak boards over
    a deep mahogany skirt with brass studs (the floor is a stair's rise
    deeper than a room's, so the camera can follow a walker up the stair)."""
    x0, x1, g, b = 0, CORR_W, CORR_FLOOR, CORR_H
    k.ground = g
    c.put(c.mask(box(x0, g, x1, b)), WOOD_DARK)
    c.tone(c.mask(box(x0, g, x1, b)) * (c.noise(("corr_floor", "grain"), 8, 40, 2) - 0.5), 0.18)
    # The boards' edge and the runner on them.
    runner(c, x1, g)
    # The skirt: panels, studs, and a shadow under the runner.
    panels(c, x0, g + 33, x1, b - 14, (62, 37, 36), 16, "corr_skirt")
    molding(c, x0, x1, g + 21, 8, (101, 64, 48))
    c.put(c.mask(lambda p: [p.ellipse(x, g + 25, 1.3, 1.3) for x in range(26, CORR_W, 50)]), BRASS)
    c.put(c.mask(box(x0, b - 12, x1, b)), (40, 22, 18))


# A room's floor, in section (lobby, lift, guest rooms): one tile, 320 wide,
# that repeats with no seam (each pattern's period divides 320). Every such
# room is a whole number of tiles wide.
TILE_W, TILE_H = 320, 64


def runner(c, w, y):
    """Draw the oak edge and the repeating woven border below it."""
    molding(c, 0, w, y, 6, WOOD_LIGHT)
    molding(c, 0, w, y + 6, 12, (105, 37, 50))
    dx = abs((c.x % 32) - 16) / 12
    dy = abs(c.y - y - 12) / 3.2
    border = np.clip((.24 - abs(dx + dy - .82)) * 5, 0, 1)
    c.put(border, (184, 125, 76), .77)
    molding(c, 0, w, y + 18, 3, (139, 89, 56))


def floor_tile(c, k):
    """A room's floor, in section: the oak boards' edge, a claret runner with
    gold lozenges, and a mahogany skirt of panels with brass studs."""
    g, b = 0, TILE_H
    k.ground = g
    c.put(c.mask(box(0, g, TILE_W, b)), WOOD_DARK)
    runner(c, TILE_W, g)
    c.put(c.mask(lambda p: [p.rect(x, g, x + 1, g + 6) for x in range(0, TILE_W, 80)]), WOOD_DARK, 0.6)
    # The skirt: a panel every 80, studs every 40, a dark foot.
    for x in range(0, TILE_W, 80):
        c.put(c.mask(box(x + 6, g + 30, x + 74, b - 10)), (88, 46, 34))
        c.put(c.mask(box(x + 6, g + 30, x + 74, g + 32)), (130, 70, 50), 0.7)
        c.put(c.mask(box(x + 6, b - 12, x + 74, b - 10)), (40, 22, 18), 0.7)
    c.put(c.mask(lambda p: [p.ellipse(x, g + 25, 2.2, 2.2) for x in range(20, TILE_W, 40)]), BRASS)
    c.put(c.mask(box(0, b - 6, TILE_W, b)), (40, 22, 18))


# The guest directory on the lobby's west wall (lobby coordinates).
DIRECTORY = (180, 150, 440, 330)


def guest_directory(c, _k):
    """The lobby's guest directory: a mahogany board in a brass frame under a
    plaque, its rows of brass slots for the names (the room writes them)."""
    x0, y0, x1, y1 = DIRECTORY
    c.put(c.mask(box(x0, y0, x1, y1)), BRASS)
    c.put(c.mask(box(x0 + 5, y0 + 5, x1 - 5, y1 - 5)), WOOD_DARK)
    c.tone(c.mask(box(x0 + 5, y0 + 5, x1 - 5, y1 - 5)) * (c.noise(("directory", "grain"), 6, 30, 2) - 0.5), 0.2)
    for row in range(5):
        ry = y0 + 52 + row * 28
        c.put(c.mask(box(x0 + 16, ry + 20, x1 - 16, ry + 21.4)), BRASS, 0.7)
    lobby_plaque(c, (x0 + x1) / 2, y0 + 14, 170, "GUESTS")
    c.put(c.mask(lambda p: [p.ellipse(x, y, 3, 3) for x in (x0 + 10, x1 - 10) for y in (y0 + 10, y1 - 10)]), GOLD)


def hotel_chair(c, _k):
    """Draw a claret velvet chair with turned wood legs."""
    g = LOBBY_FLOOR
    ax = 430
    for side in (-1, 1):
        x = ax + side * 25
        c.put(c.mask(lambda p: p.poly([(x - 4, g - 20), (x + 4, g - 20),
                                       (x + side*4 + 2, g), (x + side*4 - 2, g)])), WOOD_DARK)
    back = c.mask(lambda p: p.arch(ax - 28, g - 81, ax + 28, g - 22))
    c.paint(back, c.ramp([(g - 81, (137, 55, 64)), (g - 58, (154, 63, 70)),
                         (g - 22, (84, 36, 44))]))
    for y, offset in ((g - 62, 0), (g - 51, 6), (g - 40, 0)):
        c.put(c.mask(lambda p: [p.ellipse(x, y, 1.35) for x in range(ax - 13 + offset, ax + 14, 12)]),
              (91, 42, 48))
    c.put(c.mask(lambda p: p.ellipse(ax, g - 35, 32, 9)), (160, 67, 73))
    molding(c, ax - 25, ax + 25, g - 29, 12, (115, 43, 53))
    for side in (-1, 1):
        x = ax + side * 27
        c.put(c.mask(box(x - 7, g - 48, x + 7, g - 17)), (107, 43, 56))
        c.put(c.mask(lambda p: p.ellipse(x, g - 48, 8, 6)), (169, 74, 83))
        c.put(c.mask(lambda p: p.ellipse(x, g - 48, 3, 2)), (192, 94, 94))


def hotel_trolley(c, _k):
    g = CORR_FLOOR
    # A room-service trolley.
    tx = CORR_DOORS[2] + 70
    c.put(c.mask(lambda p: (p.rect(tx - 26, g - 36, tx + 26, g - 32), p.rect(tx - 26, g - 12, tx + 26, g - 9), p.rect(tx - 24, g - 36, tx - 22, g - 4), p.rect(tx + 22, g - 36, tx + 24, g - 4))), (200, 200, 210))
    c.put(c.mask(lambda p: (p.ellipse(tx - 6, g - 40, 12, 7), p.ellipse(tx + 14, g - 39, 4, 3))), (220, 220, 230))
    c.put(c.mask(lambda p: [p.ellipse(x, g - 3, 3) for x in (tx - 22, tx + 22)]), (40, 40, 44))


# The lift's shaft (640 x 1600): the car runs at x 320..448; the landing's top
# is y 1572 (40 under the car's top, 68 over the shaft's bottom).
SHAFT_W, SHAFT_H = 640, 1600
SHAFT_CAR_X0, SHAFT_CAR_X1 = 320, 448
SHAFT_LANDING = SHAFT_H - 68 + 40


def lift_shaft(c, k):
    """The shaft: brick, the car's rails and cables, a brass band at each
    floor, the landing and its gate."""
    m = c.mask(box(16, 0, SHAFT_W - 16, SHAFT_H))
    c.put(m, (70, 44, 40))
    rows = ((c.y // 10) % 2).astype(np.float32)
    joints = (((c.y % 10) < 1) | ((((c.x + rows * 12) % 24) < 1))).astype(np.float32)
    c.put(m * joints, (44, 28, 26), 0.8)
    c.tone(m * (c.noise("shaft", 6, 20, 2) - 0.5), 0.2)
    for x in (SHAFT_CAR_X0 - 10, SHAFT_CAR_X1 + 4):
        c.put(c.mask(box(x, 0, x + 6, SHAFT_H)), (110, 116, 126))
        c.put(c.mask(box(x, 0, x + 2, SHAFT_H)), (170, 176, 186))
    for x in (370, 384, 398):
        c.put(c.mask(box(x - 0.8, 0, x + 0.8, SHAFT_H)), (40, 40, 44))
    for y in range(SHAFT_H - 360, 100, -320):
        c.put(c.mask(box(16, y + 30, SHAFT_W - 16, y + 36)), BRASS)
        if y < 600:  # the high floors: an infinity on their bands
            infinity(c, 560, y + 10, 10, GOLD, 1.0)
    c.put(c.mask(box(16, SHAFT_LANDING, SHAFT_CAR_X0 - 32, SHAFT_H)), (90, 60, 44))
    edge_line(c, 16, SHAFT_CAR_X0 - 32, SHAFT_LANDING, (170, 120, 80), 5)
    c.put(c.mask(lambda p: [p.line([(x, SHAFT_LANDING - 110), (x + 18, SHAFT_LANDING)], 1.2) for x in np.arange(120, 260, 12)] + [p.line([(x + 18, SHAFT_LANDING - 110), (x, SHAFT_LANDING)], 1.2) for x in np.arange(120, 260, 12)]), BRASS, 0.9)


# The lift's doors: a prop of its own (`lift_doors_target`), its frames the
# leaves from closed to open.
LIFT_DOORS_W, LIFT_DOORS_H = 120, 200
LIFT_OPENING = (16, 44, 104, 200)
LIFT_DOOR_FRAMES = 8
BRASS_DARK = (122, 88, 40)
BRASS_LIGHT = (246, 214, 140)
MAHOGANY = (92, 40, 30)
MAHOGANY_DARK = (58, 24, 20)


def lift_doors(c, openness: float):
    """The doors, `openness` 0 (shut) to 1 (open)."""
    ox0, oy0, ox1, oy1 = LIFT_OPENING
    # The surround: a brass frame with a step at the top.
    c.put(c.mask(box(4, 32, LIFT_DOORS_W - 4, oy1)), BRASS_DARK)
    c.put(c.mask(box(7, 35, LIFT_DOORS_W - 7, oy1)), BRASS)
    c.put(c.mask(box(7, 35, LIFT_DOORS_W - 7, 37)), BRASS_LIGHT)
    for x in (9.0, LIFT_DOORS_W - 11.0):
        c.put(c.mask(box(x, 40, x + 2, oy1)), BRASS_LIGHT, 0.6)
    # The indicator over the doors: a black glass window in a brass plate.
    c.put(c.mask(lambda p: p.arch(26, 2, LIFT_DOORS_W - 26, 34)), BRASS_DARK)
    c.put(c.mask(lambda p: p.arch(29, 5, LIFT_DOORS_W - 29, 34)), BRASS)
    c.put(c.mask(box(34, 12, LIFT_DOORS_W - 34, 30)), (14, 10, 8))
    c.put(c.mask(box(34, 12, LIFT_DOORS_W - 34, 14)), (60, 50, 40), 0.6)
    # The cabin behind: its warm wood and light, seen through the doorway.
    inside = c.mask(box(ox0, oy0, ox1, oy1))
    c.paint(inside, c.ramp([(oy0, (51, 37, 39)), (oy0 + 20, (122, 79, 61)),
                            (oy0 + 82, (86, 49, 44)), (oy1, (46, 31, 33))]))
    c.put(c.mask(box(ox0 + 7, oy0 + 16, ox0 + 10, oy1 - 7)), (160, 103, 65), .55)
    c.put(c.mask(box(ox1 - 10, oy0 + 16, ox1 - 7, oy1 - 7)), (160, 103, 65), .55)
    molding(c, ox0, ox1, oy0 + 91, 5, BRASS)
    c.light(c.mask(lambda p: p.ellipse((ox0 + ox1) / 2, oy0 + 10, 40, 30), blur=12), (255, 220, 160), 0.8)
    c.put(c.mask(box(ox0, oy1 - 4, ox1, oy1)), (150, 110, 70))
    # The leaves: each slides into the surround on its own side.
    half = (ox1 - ox0) / 2
    shift = half * openness
    for side in (-1, 1):
        if side < 0:
            lx0, lx1 = ox0, ox0 + half - shift
        else:
            lx0, lx1 = ox0 + half + shift, ox1
        if lx1 - lx0 < 0.5:
            continue
        leaf = c.mask(box(lx0, oy0, lx1, oy1))
        c.paint(leaf, c.ramp([(oy0, (111, 78, 52)), (oy0 + 58, (203, 153, 83)),
                              (oy0 + 94, (140, 93, 57)), (oy1, (108, 68, 43))]))
        # Reeding: fine vertical grooves.
        reeds = ((np.floor((c.x - lx0) / 3.0) % 2) == 0).astype(np.float32)
        c.tone(leaf * reeds, -0.06)
        c.tone(leaf * (c.noise("lift_leaf", 3, 20, 2) - 0.5), 0.08)
        # A sunburst on each leaf at the height of a hand, cut by the leaf.
        cx, cy = (ox0 + half) + side * (half * 0.45) + side * shift, oy0 + 70
        rays = c.mask(lambda p, cx=cx, cy=cy: [p.line([(cx, cy), (cx + 16 * np.cos(a), cy + 16 * np.sin(a))], 1.0) for a in np.linspace(0, np.pi * 2, 13)[:-1]])
        c.put(rays * leaf, BRASS_LIGHT, 0.8)
        c.put(c.mask(lambda p, cx=cx, cy=cy: p.ellipse(cx, cy, 4, 4)) * leaf, BRASS_DARK)
        # The meeting edge, and the leaf's frame.
        edge = lx1 if side < 0 else lx0
        c.put(c.mask(box(edge - 0.8, oy0, edge + 0.8, oy1)) * leaf, BRASS_DARK)
        c.put(c.mask(box(lx0, oy0, lx1, oy0 + 2)) * leaf, BRASS_LIGHT, 0.7)
    # The sill.
    c.put(c.mask(box(4, oy1 - 3, LIFT_DOORS_W - 4, oy1)), BRASS_DARK)


def lift_doors_target() -> dict:
    """The doors' registry entry: rows ``idle`` (shut) and ``open``."""
    from ...authoring.sheet_build import build_sheet
    from ._district_props import _actor
    from ._town_kit import Canvas

    name, px = "math_hotel_lift_doors", 2.0
    size = (int(LIFT_DOORS_W * px), int(LIFT_DOORS_H * px))

    def picture(openness: float):
        c = Canvas(name, LIFT_DOORS_W, LIFT_DOORS_H, origin=(0.0, 0.0), ppu=px)
        lift_doors(c, openness)
        return c.image()

    def render(out_dir, **opts):
        del opts
        from pathlib import Path as _Path
        out_dir = _Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        frames = [picture(k / (LIFT_DOOR_FRAMES - 1)) for k in range(LIFT_DOOR_FRAMES)]

        def render_frame(anim, frame_idx, nframes):
            del nframes
            return frames[0] if anim == "idle" else frames[frame_idx]

        def frame_meta(anim, frame_idx, nframes):
            del anim, frame_idx, nframes
            return {"anchors": {"foot": {"x": size[0] / 2, "y": float(size[1])}}, "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

        outputs = build_sheet(
            target=name,
            rows=[("idle", 1, 400), ("open", LIFT_DOOR_FRAMES, 100)],
            render_fn=render_frame,
            out_dir=out_dir,
            frame_size=size,
            frame_meta_fn=frame_meta,
            auto_crop=False,
            actor_metadata=_actor(name, Piece((0, 0, LIFT_DOORS_W, LIFT_DOORS_H), lambda c, k: None)),
        )
        return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

    actor = _actor(name, Piece((0, 0, LIFT_DOORS_W, LIFT_DOORS_H), lambda c, k: None))
    return {name: {"render": render, "actor_metadata": actor}}


def rowed_target(name: str, w: float, h: float, rows) -> dict:
    """A registry entry of a prop drawn in more than one row: ``rows`` is a
    list of (row, frame ms, [draw(c) per frame]). The game chooses the row
    (a `PropClip`)."""
    from ...authoring.sheet_build import build_sheet
    from ._district_props import _actor
    from ._town_kit import Canvas

    px = 2.0
    size = (int(w * px), int(h * px))

    def picture(draw):
        c = Canvas(name, w, h, origin=(0.0, 0.0), ppu=px)
        draw(c)
        return c.image()

    def render(out_dir, **opts):
        del opts
        from pathlib import Path as _Path
        out_dir = _Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        frames = {row: [picture(draw) for draw in draws] for row, _ms, draws in rows}

        def render_frame(anim, frame_idx, nframes):
            del nframes
            return frames[anim][frame_idx]

        def frame_meta(anim, frame_idx, nframes):
            del anim, frame_idx, nframes
            return {"anchors": {"foot": {"x": size[0] / 2, "y": float(size[1])}}, "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

        outputs = build_sheet(
            target=name,
            rows=[(row, len(draws), ms) for row, ms, draws in rows],
            render_fn=render_frame,
            out_dir=out_dir,
            frame_size=size,
            frame_meta_fn=frame_meta,
            auto_crop=False,
            actor_metadata=_actor(name, Piece((0, 0, w, h), lambda c, k: None)),
        )
        return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

    actor = _actor(name, Piece((0, 0, w, h), lambda c, k: None))
    return {name: {"render": render, "actor_metadata": actor}}


# A landing's call button (24 x 40): a brass plate with one round button.
CALL_W, CALL_H = 24, 40


def call_button(c, glow: float):
    """The call button, unlit (0) or lit (to 1): amber with a halo."""
    c.put(c.mask(lambda p: p.rect(2, 2, CALL_W - 2, CALL_H - 2)), BRASS)
    c.put(c.mask(lambda p: p.rect(4, 4, CALL_W - 4, CALL_H - 4)), mix(BRASS, WOOD_DARK, 0.35))
    cx, cy = CALL_W / 2, CALL_H / 2
    c.put(c.mask(lambda p: p.ellipse(cx, cy, 6.5, 6.5)), BRASS)
    lit = mix(CREAM, (255, 176, 60), glow)
    c.put(c.mask(lambda p: p.ellipse(cx, cy, 5, 5)), lit)
    c.put(c.mask(lambda p: p.poly([(cx - 2.6, cy + 1.6), (cx + 2.6, cy + 1.6), (cx, cy - 2.4)])), mix(WOOD_DARK, (120, 60, 10), glow))
    if glow > 0:
        c.light(c.mask(lambda p: p.ellipse(cx, cy, 11, 11), blur=4), (255, 190, 90), 0.55 * glow)


def call_button_target() -> dict:
    return rowed_target("math_hotel_call_button", CALL_W, CALL_H, [
        ("idle", 400, [lambda c: call_button(c, 0.0)]),
        ("lit", 350, [lambda c: call_button(c, 1.0), lambda c: call_button(c, 0.7)]),
    ])


# The cabin (640 x 448).
CABIN_FLOOR, CABIN_CEILING = 384, 32
#: The cabin's inside, in its room.
CABIN_X0, CABIN_X1 = 128, 512


def lift_cabin(c, k):
    """The cabin: mahogany panels to a brass rail, under two ceiling lamps.
    Its control panel is a prop of its own (`lift_panel`)."""
    x0, x1, g = CABIN_X0, CABIN_X1, CABIN_FLOOR
    k.ground = g
    top = CABIN_CEILING
    wall = wash(c, (x0, top, x1, g), (74, 44, 42))
    c.tone(wall * (c.noise("cabin_grain", 32, 4, 3) - .5), .22)
    # Panels: raised squares above the rail, tall below it.
    for px0 in range(x0 + 8, x1 - 40, 96):
        for (py0, py1) in ((top + 40, g - 170), (g - 150, g - 20)):
            c.put(c.mask(box(px0, py0, px0 + 80, py1)), MAHOGANY_DARK)
            wash(c, (px0 + 3, py0 + 3, px0 + 77, py1 - 3), (104, 58, 47))
            c.put(c.mask(box(px0 + 3, py0 + 3, px0 + 77, py0 + 5)), (180, 113, 67), .66)
            c.put(c.mask(box(px0 + 9, py0 + 10, px0 + 11, py1 - 10)), (151, 93, 62), .63)
            c.put(c.mask(box(px0 + 68, py0 + 10, px0 + 70, py1 - 10)), (72, 43, 40), .87)
    # The rail.
    molding(c, x0, x1, g - 164, 8, BRASS)
    molding(c, x0, x1, top, 15, BRASS_DARK)
    for x in (224, 416):
        c.put(c.mask(lambda p: p.ellipse(x, top + 19, 58, 9)), MAHOGANY_DARK)
        c.put(c.mask(lambda p: p.ellipse(x, top + 20, 52, 6)), (250, 225, 171))
        c.light(c.mask(lambda p: p.ellipse(x, top + 67, 93, 76), blur=32), AMBER, .34)
    # The floor: a brass threshold and a carpet.
    c.put(c.mask(box(x0, g - 4, x1, g)), CLARET)


def lift_panel(c, _k):
    """The lift's control panel: a brass plate with screwed corners, the
    floor window, and a keypad with one key lit."""
    w, h = 68, 110
    ink = (40, 24, 22)
    plate = c.mask(box(1, 1, w - 1, h - 1))
    contour(c, plate, ink, 0.8)
    edge = np.minimum(np.minimum(c.x - 1, w - 1 - c.x), np.minimum(c.y - 1, h - 1 - c.y))
    height = np.interp(edge, [0, 1.6, 3.0, 4.6, 6.0], [0, 1.9, 1.9, 0.7, 0.9]).astype(np.float32)
    for x, y in ((8, 8), (w - 8, 8), (8, h - 8), (w - 8, h - 8)):
        height = np.maximum(height, bump(c, x, y, 2.0, 2.0, 2.2))
    relief(c, plate, height)
    c.tone(plate * (edge > 5) * (c.noise("brushed", 3, 90, 2) - 0.5), 0.16)
    c.put(c.mask(lambda p: [p.line([(x - 1.2, y - 0.8), (x + 1.2, y + 0.8)], 0.5) for x, y in ((8, 8), (w - 8, 8), (8, h - 8), (w - 8, h - 8))]), ink)
    # The floor window.
    c.put(c.mask(box(12, 13, w - 12, 33)), ink)
    glass = c.mask(box(13.4, 14.4, w - 13.4, 31.6))
    c.paint(glass, c.ramp([(14, (20, 30, 30)), (32, (44, 56, 50))]))
    c.light(c.mask(lambda p: p.ellipse(w / 2, 23, 15, 7), blur=3) * glass, (255, 180, 80), 0.35)
    infinity(c, w / 2, 23, 10, (255, 208, 120), 1.6)
    c.put(c.mask(lambda p: p.poly([(14, 15), (30, 15), (20, 31), (14, 31)])) * glass, (220, 236, 230), 0.12)
    # The keypad.
    for row in range(4):
        for col in range(3):
            bx, by = w / 2 - 15 + col * 15, 45 + row * 14
            lit = (row, col) == (1, 1)
            c.put(c.mask(lambda p: p.ellipse(bx, by + 0.6, 5.8, 5.8)), ink)
            relief(c, c.mask(lambda p: p.ellipse(bx, by, 5.2, 5.2)), bump(c, bx, by, 6.4, 6.4, 2.6))
            face = c.mask(lambda p: p.ellipse(bx, by, 3.7, 3.7))
            c.put(face, (255, 236, 180) if lit else (238, 226, 200))
            c.tone(face * np.clip((by + 1 - c.y) / 4, -1, 1), 0.10)
            if lit:
                c.light(c.mask(lambda p: p.ellipse(bx, by, 8, 8), blur=2.4), (255, 190, 90), 0.6)
            letters(c, "123456789-0ℵ"[row * 3 + col], bx, by - 2.0, 4.0, ink, 1.1, centre=True)


PIECES: Dict[str, Piece] = {
    "math_hotel_planter": Piece((0, 0, 24, 50), hotel_planter),
    "math_hotel_palm": Piece((0, 0, 148, 108), hotel_palm),
    "math_hotel_chair": Piece((394, LOBBY_FLOOR - 82, 466, LOBBY_FLOOR), hotel_chair),
    "math_hotel_directory": Piece(DIRECTORY, guest_directory),
    "math_hotel_trolley": Piece((CORR_DOORS[2] + 42, CORR_FLOOR - 49, CORR_DOORS[2] + 98, CORR_FLOOR + 1), hotel_trolley),
    "math_hotel_entrance": Piece((BAY_X0, VAULT, BAY_X1, STREET), hotel_entrance),
    "math_hotel_lobby_room": Piece((16, LOBBY_CEILING, LOBBY_W - 16, LOBBY_FLOOR), lobby_room),
    "math_hotel_corridor_room": Piece((0, CORR_CEILING, CORR_W, CORR_FLOOR), corridor_room),
    "math_hotel_corridor_floor": Piece((0, CORR_FLOOR, CORR_W, CORR_H), corridor_floor),
    "math_hotel_floor_tile": Piece((0, 0, TILE_W, TILE_H), floor_tile),
    "math_hotel_lift_shaft": Piece((16, 0, SHAFT_W - 16, SHAFT_H), lift_shaft),
    "math_hotel_lift_cabin": Piece((CABIN_X0, CABIN_CEILING, CABIN_X1, CABIN_FLOOR), lift_cabin),
    "math_hotel_lift_panel": Piece((0, 0, 68, 110), lift_panel),
}

TARGETS = {**targets(PIECES, PAL), **lift_doors_target(), **call_button_target()}

__all__ = ["PIECES", "TARGETS"]
