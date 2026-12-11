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
  lift's plaque (its doors are `math_hotel_lift_doors`), the ballroom door, the cold arch of the haunted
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
- `math_hotel_lift_cabin`: the cabin (640 x 448, floor y 384): mahogany
  panels, a brass handrail, a mirror, a ceiling lamp, the panel's plate.

Animations: ``idle``, 1 frame each (and the doors' ``open``). No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .castle_godwin import lettering
from .eureka_props import Batch, edge_line, panels, pendant
from .math_town_terraces import PAL, WALK

BRASS = PAL["brass"]
WOOD = (110, 62, 44)
WOOD_DARK = (70, 38, 28)
WOOD_LIGHT = (170, 110, 70)
CLARET = (128, 30, 44)
GREEN = (44, 92, 70)
PAPER = (232, 214, 170)
GOLD = (232, 190, 90)
NEON = (255, 120, 170)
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
    pts = [(cx + rx * math.cos(t), cy + rx * 0.32 * math.sin(2 * t)) for t in np.linspace(0, math.tau, 80)]
    if glow:
        c.light(c.mask(lambda p: p.line(pts, width * 5), blur=4), colour, glow)
    c.put(c.mask(lambda p: p.line(pts, width)), colour)


def hotel_entrance(c, k):
    """The hotel's front in its bay of the passage."""
    x0, x1, top, g = BAY_X0, BAY_X1, VAULT, STREET
    # A cream front set into the bay's back wall.
    front = c.mask(box(x0 + 6, top + 18, x1 - 6, g))
    c.put(front, CREAM)
    c.tone(front * (c.noise("hotel_front", 8, 4, 2) - 0.5), 0.1)
    c.put(c.mask(lambda p: [p.rect(x, top + 18, x + 0.8, g) for x in np.arange(x0 + 14, x1 - 6, 12)]), scale(CREAM, 0.9), 0.6)
    # Lit windows either side.
    for wx in (x0 + 22, x1 - 22):
        k.window(wx, g - 66, 16, 26, "arch", lit=0.85, frame=GOLD, tag=("hotel_win", wx))
    dx0, dx1 = DOOR_X - 2, DOOR_X + 50
    c.put(c.mask(lambda p: p.arch(dx0 - 4, g - 82, dx1 + 4, g)), BRASS)
    c.put(c.mask(lambda p: p.arch(dx0, g - 78, dx1, g)), (60, 40, 30))
    c.put(c.mask(box(dx0 - 6, g - 3, dx1 + 6, g)), (60, 50, 44))
    # The canopy: claret and cream stripes, scalloped.
    k.awning(dx0 - 18, dx1 + 18, g - 92, 12, (CLARET, CREAM), tag="hotel_canopy")
    # The infinity over the canopy, lit.
    infinity(c, DOOR_X + 24, top + 30, 16, NEON, 1.6, glow=0.6)
def hotel_planter(c, _k):
    c.put(c.mask(lambda p: p.poly([(5, 34), (19, 34), (17, 50), (7, 50)])), WOOD)
    c.put(c.mask(lambda p: (p.rect(11, 16, 13, 34), p.ellipse(12, 10, 9))), (60, 110, 60))


def hotel_palm(c, _k):
    x, g = 74, 108
    c.put(c.mask(lambda p: p.poly([(x - 14, g - 30), (x + 14, g - 30), (x + 10, g), (x - 10, g)])), CLARET)
    rng = c.rand("hotel_palm")
    for _ in range(9):
        angle = rng.uniform(-2.8, -0.3)
        length = rng.uniform(40, 70)
        path = [(x + length * t * math.cos(angle), g - 30 + length * t * math.sin(angle) + 14 * t * t)
                for t in np.linspace(0, 1, 10)]
        c.put(c.mask(lambda p: p.line(path, 3.2)), (60, 120, 60))



def key_rack(c, x0, y0, x1, y1):
    """Rows of hooks with keys, the rows closing up toward a point so they
    never end."""
    c.put(c.mask(box(x0, y0, x1, y1)), WOOD_DARK)
    vx, vy = x1 - 6, (y0 + y1) / 2
    b = Batch(c)
    rows = 5
    for r in range(rows):
        y = y0 + 14 + r * (y1 - y0 - 24) / (rows - 1)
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
    c.put(c.mask(lambda p: p.ellipse(vx, vy, 3)), GOLD)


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


# The spectral wing's arch in the lobby (its zone x 144..200).
SPECTRAL_X0, SPECTRAL_X1 = 136, 208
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


def lobby_room(c, k):
    """The lobby."""
    x0, x1, g = 16, LOBBY_W - 16, LOBBY_FLOOR
    k.ground = g
    wall = c.mask(box(x0, LOBBY_CEILING, x1, g))
    c.put(wall, GREEN)
    stripes = ((c.x // 18) % 2).astype(np.float32)
    c.tone(wall * stripes, 0.08)
    panels(c, x0, g - 120, x1, g, WOOD, 10, "lobby_wainscot")
    c.put(c.mask(box(x0, LOBBY_CEILING, x1, LOBBY_CEILING + 18)), WOOD_DARK)
    c.put(c.mask(box(x0, LOBBY_CEILING + 18, x1, LOBBY_CEILING + 22)), GOLD)
    # The door back to the street (its zone x 40..88).
    c.put(c.mask(lambda p: p.arch(32, g - 120, 96, g)), BRASS)
    c.put(c.mask(lambda p: p.arch(38, g - 114, 90, g)), WOOD_DARK)
    lobby_plaque(c, 64, g - 146, 84, "STREET")
    spectral_arch(c, g)
    ballroom_entry(c, g)
    # The key rack behind the desk, and the desk.
    key_rack(c, 460, 150, 840, 330)
    infinity(c, 650, 128, 22, GOLD, 2.0)
    lobby_plaque(c, 584, 68, 120, "NO VACANCY")
    lobby_plaque(c, 716, 68, 120, "VACANCY")
    panels(c, DESK_X0, DESK_TOP, DESK_X1, g, WOOD_LIGHT, 4, "desk")
    edge_line(c, DESK_X0 - 8, DESK_X1 + 8, DESK_TOP, (210, 160, 110), 6)
    bx = DESK_X0 + 40
    c.put(c.mask(lambda p: (p.rect(bx - 7, DESK_TOP - 2, bx + 7, DESK_TOP), p.ellipse(bx, DESK_TOP - 3, 5.5, 5), p.rect(bx - 0.6, DESK_TOP - 11, bx + 0.6, DESK_TOP - 7))), BRASS)
    rx = DESK_X1 - 60
    c.put(c.mask(lambda p: p.poly([(rx - 22, DESK_TOP - 2), (rx + 22, DESK_TOP - 2), (rx + 18, DESK_TOP - 8), (rx - 18, DESK_TOP - 8)])), PAPER)
    c.put(c.mask(lambda p: [p.rect(rx - 16, DESK_TOP - 7 + i * 1.4, rx + (8 if i % 2 else 14), DESK_TOP - 6.6 + i * 1.4) for i in range(4)]), (90, 80, 70))
    c.put(c.mask(lambda p: p.line([(rx + 10, DESK_TOP - 4), (rx + 26, DESK_TOP - 16)], 1.0)), (40, 40, 60))
    # The lift: its doors are a prop of their own (`math_hotel_lift_doors`,
    # x 920..1040), which the game opens and shuts; the wall over them has
    # the lift's plaque.
    lobby_plaque(c, 980, g - 232, 70, "LIFT")
    rooms_passage(c, g, x1)
    # A chandelier, palms, an armchair and a rug.
    cx, cy = 300, LOBBY_CEILING + 70
    c.put(c.mask(box(cx - 0.8, LOBBY_CEILING + 22, cx + 0.8, cy)), BRASS)
    c.put(c.mask(lambda p: (p.ellipse(cx, cy + 8, 40, 8), [p.line([(cx + dx, cy + 8), (cx + dx, cy - 6)], 1.2) for dx in (-34, -17, 0, 17, 34)])), BRASS)
    c.light(c.mask(lambda p: [p.ellipse(cx + dx, cy - 9, 3.5) for dx in (-34, -17, 0, 17, 34)], blur=2), (255, 230, 170), 0.9)
    c.light(c.mask(lambda p: p.ellipse(cx, cy + 60, 260, 150), blur=60), (255, 220, 160), 0.15)
    c.put(c.mask(lambda p: p.ellipse(640, g - 1, 220, 4)), CLARET, 0.8)


def corridor_room(c, k):
    """A floor's corridor: damask over wainscot under a lowered ceiling, the
    brass frames of the six room numbers, sconces, and at the east end the
    stairwell: a carpeted stair with a brass rail up to the landing, where
    the next floor begins."""
    x0, x1, g = 0, CORR_W, CORR_FLOOR
    top = g - STAIR_RISE
    k.ground = g
    # The wall: under the soffit over the corridor, to the ceiling over the
    # stairwell.
    wall = c.mask(lambda p: (p.rect(x0, CORR_SOFFIT, STAIR_X0, g), p.rect(STAIR_X0, CORR_CEILING, x1, g)))
    c.put(wall, (150, 60, 66))
    lz = ((np.abs(((c.x % 36) - 18)) / 18 + np.abs(((c.y % 48) - 24)) / 24) < 0.5).astype(np.float32)
    c.put(wall * lz, (170, 80, 84), 0.7)
    # The soffit's face, and the cornices.
    c.put(c.mask(box(x0, CORR_CEILING, STAIR_X0, CORR_SOFFIT)), CREAM)
    c.tone(c.mask(box(x0, CORR_CEILING, STAIR_X0, CORR_SOFFIT)) * ((c.x // 64) % 2).astype(np.float32), 0.05)
    c.put(c.mask(box(x0, CORR_SOFFIT, STAIR_X0, CORR_SOFFIT + 14)), WOOD_DARK)
    c.put(c.mask(box(x0, CORR_SOFFIT + 14, STAIR_X0, CORR_SOFFIT + 17)), GOLD)
    c.put(c.mask(box(STAIR_X0, CORR_CEILING, x1, CORR_CEILING + 14)), WOOD_DARK)
    c.put(c.mask(box(STAIR_X0, CORR_CEILING + 14, x1, CORR_CEILING + 17)), GOLD)
    c.put(c.mask(box(STAIR_X0 - 6, CORR_CEILING, STAIR_X0, CORR_SOFFIT + 17)), WOOD_DARK)
    # The wainscot along the corridor, and along the stair, its top
    # following the stair's line.
    panels(c, x0, g - 90, STAIR_X0, g, WOOD, 16, "corr_wainscot")
    rail = lambda x: g - (x - STAIR_X0) / STAIR_RUN * STAIR_RISE  # noqa: E731
    c.put(c.mask(lambda p: p.poly([(STAIR_X0, g - 90), (STAIR_X1, top - 90), (x1, top - 90), (x1, g), (STAIR_X0, g)])), WOOD)
    c.put(c.mask(lambda p: p.line([(STAIR_X0, g - 90), (STAIR_X1, top - 90), (x1, top - 90)], 3.0)), WOOD_DARK)
    c.put(c.mask(box(x0, g - 4, STAIR_X0, g)), CLARET)
    # The stair: treads and carpeted risers, with the dark stringer under
    # them to the floor; the landing's face.
    run = STAIR_RUN / STAIR_STEPS
    rise = STAIR_RISE / STAIR_STEPS
    c.put(c.mask(lambda p: p.poly([(STAIR_X0, g), (STAIR_X1, top), (STAIR_X1, g)])), WOOD_DARK)
    for i in range(STAIR_STEPS):
        sx0, sx1 = STAIR_X0 + i * run, STAIR_X0 + (i + 1) * run
        sy = g - (i + 1) * rise
        c.put(c.mask(box(sx0, sy, sx1, sy + rise)), CLARET)
        c.put(c.mask(box(sx0 + 8, sy, sx1, sy + rise)), (150, 40, 56))
        c.put(c.mask(box(sx0, sy, sx1 + 2, sy + 3)), WOOD_LIGHT)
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
    # The brass frames for the room numbers (the doors are drawn by their
    # zones, so a floor without a room shows no door).
    for dx in CORR_DOORS:
        c.put(c.mask(box(dx - 32, g - 188, dx + 32, g - 148)), BRASS)
        c.put(c.mask(box(dx - 29, g - 185, dx + 29, g - 151)), WOOD_DARK)
    # Sconces between the room numbers.
    for sx in [d + 87 for d in CORR_DOORS[:-1]]:
        c.put(c.mask(lambda p: (p.rect(sx - 1, CORR_SOFFIT + 70, sx + 1, CORR_SOFFIT + 90), p.poly([(sx - 7, CORR_SOFFIT + 70), (sx + 7, CORR_SOFFIT + 70), (sx + 4, CORR_SOFFIT + 58), (sx - 4, CORR_SOFFIT + 58)]))), BRASS)
        c.light(c.mask(lambda p: p.ellipse(sx, CORR_SOFFIT + 64, 30, 34), blur=10), (255, 220, 160), 0.45)
    # A lamp over the stair.
    lx = STAIR_X0 + STAIR_RUN // 2
    c.put(c.mask(box(lx - 0.8, CORR_CEILING + 17, lx + 0.8, CORR_CEILING + 60)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(lx, CORR_CEILING + 66, 14, 8)), GOLD)
    c.light(c.mask(lambda p: p.ellipse(lx, CORR_CEILING + 120, 140, 110), blur=40), (255, 220, 160), 0.2)


def corridor_floor(c, k):
    """A corridor's floor, in section: a patterned runner on oak boards over
    a deep mahogany skirt with brass studs (the floor is a stair's rise
    deeper than a room's, so the camera can follow a walker up the stair)."""
    x0, x1, g, b = 0, CORR_W, CORR_FLOOR, CORR_H
    k.ground = g
    c.put(c.mask(box(x0, g, x1, b)), WOOD_DARK)
    c.tone(c.mask(box(x0, g, x1, b)) * (c.noise(("corr_floor", "grain"), 8, 40, 2) - 0.5), 0.18)
    # The boards' edge and the runner on them.
    c.put(c.mask(box(x0, g, x1, g + 6)), WOOD_LIGHT)
    c.put(c.mask(box(x0, g + 6, x1, g + 18)), CLARET)
    lozenge = ((np.abs(((c.x % 24) - 12)) / 12 + np.abs(((c.y - g - 12) / 5))) < 0.7).astype(np.float32)
    c.put(c.mask(box(x0, g + 8, x1, g + 16)) * lozenge, GOLD, 0.8)
    c.put(c.mask(box(x0, g + 18, x1, g + 21)), GOLD)
    # The skirt: panels, studs, and a shadow under the runner.
    panels(c, x0, g + 30, x1, b - 12, (88, 46, 34), 20, "corr_skirt")
    c.put(c.mask(lambda p: [p.ellipse(x, g + 25, 2.2, 2.2) for x in range(16, CORR_W, 48)]), BRASS)
    c.put(c.mask(box(x0, b - 12, x1, b)), (40, 22, 18))


# A room's floor, in section (lobby, lift, guest rooms): one tile, 320 wide,
# that repeats with no seam (each pattern's period divides 320). Every such
# room is a whole number of tiles wide.
TILE_W, TILE_H = 320, 64


def floor_tile(c, k):
    """A room's floor, in section: the oak boards' edge, a claret runner with
    gold lozenges, and a mahogany skirt of panels with brass studs."""
    g, b = 0, TILE_H
    k.ground = g
    c.put(c.mask(box(0, g, TILE_W, b)), WOOD_DARK)
    # Boards: a lighter edge, joints every 80.
    c.put(c.mask(box(0, g, TILE_W, g + 6)), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, g, x + 1, g + 6) for x in range(0, TILE_W, 80)]), WOOD_DARK, 0.6)
    c.put(c.mask(box(0, g + 6, TILE_W, g + 18)), CLARET)
    lozenge = ((np.abs(((c.x % 32) - 16)) / 16 + np.abs(((c.y - g - 12) / 5))) < 0.7).astype(np.float32)
    c.put(c.mask(box(0, g + 8, TILE_W, g + 16)) * lozenge, GOLD, 0.8)
    c.put(c.mask(box(0, g + 18, TILE_W, g + 21)), GOLD)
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
    g = LOBBY_FLOOR
    ax = 430
    c.put(c.mask(lambda p: (p.rect(ax - 30, g - 38, ax + 30, g - 18), p.rect(ax - 34, g - 70, ax - 22, g - 18), p.rect(ax + 22, g - 70, ax + 34, g - 18), p.rect(ax - 28, g - 80, ax + 28, g - 36))), CLARET)
    c.put(c.mask(lambda p: [p.rect(x - 2, g - 18, x + 2, g) for x in (ax - 26, ax + 26)]), WOOD_DARK)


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
    c.put(inside, MAHOGANY_DARK)
    c.put(c.mask(box(ox0, oy0 + 40, ox1, oy1 - 4)), MAHOGANY)
    c.put(c.mask(box(ox0, oy0 + 92, ox1, oy0 + 95)), BRASS)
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
        c.put(leaf, BRASS)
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
CABIN_W, CABIN_H, CABIN_FLOOR, CABIN_CEILING = 640, 448, 384, 32


def lift_cabin(c, k):
    """The cabin: mahogany panels to a brass rail, a mirror, a lamp, the
    panel's brass plate beside the doors."""
    x0, x1, g = 16, CABIN_W - 16, CABIN_FLOOR
    k.ground = g
    wall = c.mask(box(x0, CABIN_CEILING, x1, g))
    c.put(wall, MAHOGANY)
    c.tone(wall * (c.noise("cabin_grain", 30, 4, 3) - 0.5), 0.12)
    # Panels: raised squares above the rail, tall below it.
    for px0 in range(40, x1 - 40, 96):
        for (py0, py1) in ((CABIN_CEILING + 40, g - 170), (g - 150, g - 20)):
            c.put(c.mask(box(px0, py0, px0 + 80, py1)), MAHOGANY_DARK)
            c.put(c.mask(box(px0 + 3, py0 + 3, px0 + 77, py1 - 3)), MAHOGANY)
            c.put(c.mask(box(px0 + 3, py0 + 3, px0 + 77, py0 + 5)), (130, 64, 46), 0.7)
    # The rail.
    c.put(c.mask(box(x0, g - 164, x1, g - 156)), BRASS)
    c.put(c.mask(box(x0, g - 164, x1, g - 162)), BRASS_LIGHT)
    # A mirror at the back, between the panels.
    c.put(c.mask(box(380, CABIN_CEILING + 46, 520, g - 176)), BRASS)
    mirror = c.mask(box(384, CABIN_CEILING + 50, 516, g - 180))
    c.put(mirror, (150, 160, 170))
    c.put(c.mask(lambda p: p.poly([(400, CABIN_CEILING + 50), (430, CABIN_CEILING + 50), (390, g - 180), (384, g - 180)])) * mirror, (220, 230, 236), 0.6)
    # The ceiling: a brass band and a lamp.
    c.put(c.mask(box(x0, CABIN_CEILING, x1, CABIN_CEILING + 16)), BRASS_DARK)
    c.put(c.mask(box(x0, CABIN_CEILING + 14, x1, CABIN_CEILING + 16)), BRASS_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(CABIN_W / 2, CABIN_CEILING + 22, 70, 8)), (255, 236, 190))
    c.light(c.mask(lambda p: p.ellipse(CABIN_W / 2, CABIN_CEILING + 60, 240, 130), blur=50), (255, 220, 160), 0.35)
    # The floor: a brass threshold and a carpet.
    c.put(c.mask(box(x0, g - 4, x1, g)), CLARET)
    # The panel's plate (the switch is the button on it).
    c.put(c.mask(box(CABIN_W / 2 - 34, g - 120, CABIN_W / 2 + 34, g - 10)), BRASS_DARK)
    c.put(c.mask(box(CABIN_W / 2 - 31, g - 117, CABIN_W / 2 + 31, g - 13)), BRASS)
    for row in range(5):
        for col in range(3):
            bx, by = CABIN_W / 2 - 16 + col * 16, g - 106 + row * 14
            c.put(c.mask(lambda p, bx=bx, by=by: p.ellipse(bx, by, 4, 4)), (236, 226, 200))
            c.put(c.mask(lambda p, bx=bx, by=by: p.ellipse(bx, by, 2.2, 2.2)), BRASS_DARK, 0.5)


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
    "math_hotel_lift_cabin": Piece((16, CABIN_CEILING, CABIN_W - 16, CABIN_FLOOR), lift_cabin),
}

TARGETS = {**targets(PIECES, PAL), **lift_doors_target(), **call_button_target()}

__all__ = ["PIECES", "TARGETS"]
