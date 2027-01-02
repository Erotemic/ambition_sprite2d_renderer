"""Scenery of the Pirate Port (gate address SAILING): a lived-in harbour town.

The rooms are `pirate_port_gate_plaza`, `pirate_port_waterfront`,
`pirate_port_tavern` and `pirate_port_docks`
(`tools/ambition_ldtk_tools/specs/pirate_port/make_specs.py`). Each piece is
drawn in its room's coordinates (`_district_props`): where the room places a
walk line (a gallery, a roof, a yard of the brig, the gantry), the piece
draws the light top edge of the thing that is walked on at that y.

- The plaza: the harbour house with its balcony (y 448) and the stone stair
  up to it; the dock clerk's freight booth and the ring's crates.
- The waterfront: timber-and-plaster houses with one long gallery (y 512),
  the chandler's stall, the front of The Drowned Compass,
  the chandlery and the net loft with roof terraces (y 448, 384).
- The tavern: the chart gallery, the bar, and the tables.
- The docks: the bonded warehouse (roof y 448), the crane at the east end
  of the gantry (y 384), and the brig PERSISTENCE: her hull (deck y 640), two masts, the
  yards (y 528, 416), the crow's nest (y 304), the signal rope (y 416).
- What holds up the waterfront's stair, the net alley's decks, the gantry and
  the piers is thin poles, brackets, rope and piles, each its own piece.
- Small things: lamp posts, barrels and rope, and the clerk's page (the
  pickup of the port's problem).

Animations: ``idle``, 1 frame each.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._finish import contour, curve, rod, smooth, solid
from .fantasy_country_props import timber_window
from ._town_kit import box, mix, scale
from .castle_godwin import lettering

PAL = {
    "stone": (168, 154, 134), "stone_light": (226, 214, 190), "trim": (232, 222, 198), "dark": (40, 44, 52),
    "glass_top": (120, 170, 196), "glass_low": (52, 82, 104), "lamp": (255, 206, 130), "wood": (96, 66, 44),
    "leaf": (78, 120, 70), "iron": (40, 40, 44), "brass": (198, 150, 70), "glaze": (210, 170, 80),
}
PLASTER = (232, 214, 182)
PLASTER_BLUE = (186, 206, 214)
PLASTER_OCHRE = (222, 186, 128)
PLASTER_ROSE = (214, 160, 138)
TIMBER = (70, 48, 34)
PLANK = (132, 96, 64)
PLANK_DARK = (88, 62, 42)
PLANK_LIGHT = (182, 142, 96)
ROOF_RED = (164, 78, 54)
ROOF_OCHRE = (184, 128, 66)
ROOF_SLATE = (78, 86, 96)
HULL = (92, 58, 38)
HULL_DARK = (56, 36, 26)
HULL_BAND = (196, 160, 82)
SAIL = (234, 224, 198)
ROPE = (176, 146, 98)
TAR = (36, 30, 26)
SEA_GREEN = (64, 112, 104)
NAVY = (38, 56, 82)
RED_PAINT = (168, 52, 44)


def planks(c, k, x0, y0, x1, y1, colour, step=6.0, vertical=False, tag="planks"):
    """A face of boards with their joints and grain."""
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, colour)
    if vertical:
        joints = c.mask(lambda p: [p.rect(x, y0, x + 0.6, y1) for x in np.arange(x0 + step, x1, step)])
        grain = c.noise((tag, "grain"), (x1 - x0) / step, 4, 2)
    else:
        joints = c.mask(lambda p: [p.rect(x0, y, x1, y + 0.6) for y in np.arange(y0 + step, y1, step)])
        grain = c.noise((tag, "grain"), 6, (y1 - y0) / step, 2)
    c.put(joints * m, scale(colour, 0.62), 0.9)
    c.tone(m * (grain - 0.5), 0.22)
    return m


def deck_edge(c, x0, x1, y, colour=PLANK):
    """The walked edge of a deck at `y`: a thick board whose top is the light line."""
    c.put(c.mask(box(x0, y, x1, y + 5)), colour)
    c.put(c.mask(box(x0, y, x1, y + 1.2)), mix(colour, (255, 236, 200), 0.5))
    c.put(c.mask(box(x0, y + 4, x1, y + 5)), scale(colour, 0.55))


def post(c, x, y0, y1, w=4.0, colour=TIMBER):
    c.put(c.mask(box(x - w / 2, y0, x + w / 2, y1)), colour)
    c.put(c.mask(box(x - w / 2, y0, x - w / 2 + 0.8, y1)), mix(colour, (255, 230, 190), 0.25))


def rope_line(c, pts, w=1.2, colour=ROPE):
    c.put(c.mask(lambda p: p.line(pts, w)), colour)


def sag(a, b, s, n=24):
    return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + s * 4 * t * (1 - t)) for t in np.linspace(0, 1, n)]


def crate(c, x0, y0, x1, y1, colour=PLANK, mark=None):
    m = c.mask(box(x0, y0, x1, y1))
    c.put(m, colour)
    c.put(c.mask(lambda p: (p.rect(x0, y0, x1, y0 + 2.4), p.rect(x0, y1 - 2.4, x1, y1), p.rect(x0, y0, x0 + 2.4, y1), p.rect(x1 - 2.4, y0, x1, y1),
                            p.line([(x0 + 2, y1 - 2), (x1 - 2, y0 + 2)], 2.0))), scale(colour, 0.7))
    c.put(c.mask(box(x0, y0, x1, y0 + 1.0)), mix(colour, (255, 236, 200), 0.45))
    c.tone(m * (c.noise(("crate", x0, y0), 3, 6, 2) - 0.5), 0.2)
    if mark:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        c.put(c.mask(lambda p: (p.rect(cx - 7, cy - 4, cx + 7, cy + 4))), mix(colour, (240, 230, 200), 0.55), 0.8)
        c.put(c.mask(lambda p: p.line([(cx - 5, cy), (cx + 5, cy)], 1.2)), mark, 0.9)


def barrel(c, x, ground, w=16, h=22):
    m = c.mask(lambda p: p.ellipse(x, ground - h / 2, w / 2, h / 2))
    m = np.maximum(m, c.mask(box(x - w / 2 + 1, ground - h + 3, x + w / 2 - 1, ground - 3)))
    c.put(m, PLANK)
    c.put(c.mask(lambda p: [p.rect(x - w / 2, y, x + w / 2, y + 1.6) for y in (ground - h + 4, ground - 5)]) * m, (60, 60, 64))
    c.tone(m * np.clip((c.x - x) / (w / 2), -1, 1), -0.25)


def coil(c, x, ground, r=9):
    for i, rr in enumerate(np.linspace(r, 3, 4)):
        c.put(c.mask(lambda p: p.ellipse(x, ground - rr * 0.45, rr, rr * 0.45)), scale(ROPE, 0.8 + 0.07 * i))
    c.put(c.mask(lambda p: p.ellipse(x, ground - 2, 2, 1)), scale(ROPE, 0.5))


def lantern(c, k, x, y, lit=0.7):
    """A hanging ship's lantern whose top is at `y`."""
    c.put(c.mask(lambda p: p.rect(x - 0.5, y - 10, x + 0.5, y)), PAL["iron"])
    cage = c.mask(lambda p: p.poly([(x - 4, y), (x + 4, y), (x + 3, y + 10), (x - 3, y + 10)]))
    c.put(cage, PAL["iron"])
    c.put(c.mask(lambda p: p.poly([(x - 3, y + 1.5), (x + 3, y + 1.5), (x + 2.2, y + 8.5), (x - 2.2, y + 8.5)])), mix(PAL["lamp"], (255, 255, 230), 0.4))
    c.light(c.mask(lambda p: p.ellipse(x, y + 5, 16), blur=8), PAL["lamp"], lit * 0.5)


def painted_board(c, x0, y0, x1, y1, colour, emblem="anchor"):
    """Draw a painted board with a trade emblem if one is specified."""
    c.put(c.mask(box(x0, y0, x1, y1)), colour)
    c.put(c.mask(box(x0, y0, x1, y0 + 1.0)), mix(colour, (255, 255, 255), 0.35))
    c.put(c.mask(box(x0, y1 - 1.0, x1, y1)), scale(colour, 0.6))
    c.put(c.mask(lambda p: (p.rect(x0 + 2, y0 + 2, x1 - 2, y0 + 2.6), p.rect(x0 + 2, y1 - 2.6, x1 - 2, y1 - 2))), (226, 196, 120), 0.8)
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, (y1 - y0) * 0.36
    ink = (240, 222, 170)
    if emblem is None:
        shape = None
    elif emblem == "anchor":
        shape = lambda p: (p.line([(cx, cy - r), (cx, cy + r)], r * 0.18), p.line([(cx - r * 0.5, cy - r * 0.55), (cx + r * 0.5, cy - r * 0.55)], r * 0.16),
                           p.line([(cx - r * 0.8, cy + r * 0.2), (cx - r * 0.55, cy + r * 0.85), (cx, cy + r), (cx + r * 0.55, cy + r * 0.85), (cx + r * 0.8, cy + r * 0.2)], r * 0.16),
                           p.ring(cx, cy - r * 0.95, r * 0.2, r * 0.12))
    elif emblem == "fish":
        shape = lambda p: (p.ellipse(cx - r * 0.2, cy, r * 0.9, r * 0.45), p.poly([(cx + r * 0.5, cy), (cx + r * 1.2, cy - r * 0.5), (cx + r * 1.2, cy + r * 0.5)]))
    elif emblem == "bottle":
        shape = lambda p: (p.rect(cx - r * 0.35, cy - r * 0.2, cx + r * 0.35, cy + r), p.rect(cx - r * 0.12, cy - r, cx + r * 0.12, cy - r * 0.2))
    else:
        shape = lambda p: [p.ring(cx, cy, r * f, r * 0.12) for f in (0.9, 0.6, 0.3)]
    if shape is not None:
        c.put(c.mask(shape), ink)
    for bx in (x0 + 4, x1 - 4):
        c.put(c.mask(lambda p: p.ellipse(bx, cy, 0.9)), (60, 50, 40))


# ---------------------------------------------------------------------------
# The plaza
# ---------------------------------------------------------------------------

PLAZA_FLOOR, BALCONY = 704, 448


def _pennants(pen, t, spots, half, high, colours, ink):
    """Small three-sided flags that hang from a line."""
    for i, (x, y) in enumerate(spots):
        at = TL.hanging(t, i * .9, x, y, high * .34, high)
        pen.shape(TL.poly([at(-half, 0), at(half, 0), at(half * .5, high * .5), at(0, high), at(-half * .5, high * .5)]), colours[i % len(colours)], ink=ink, shade=(half * .5, 0), lit=0)


def harbour_bunting(pen, t):
    """The port's flags, on the line of the harbour balcony."""
    spots = sag((1240, BALCONY - 40), (1590, BALCONY - 40), 14)[1:-1:2]
    _pennants(pen, t, spots, 4.6, 11, [RED_PAINT, (230, 200, 90), NAVY, (240, 236, 220)], .9)


def brig_pennants(pen, t):
    """The pennants under the brig's signal rope."""
    spots = [(x, RIGGING_ROPE + 2.5) for x in np.arange(1530, 2170, 34)]
    _pennants(pen, t, spots, 7, 15.5, [RED_PAINT, (234, 200, 80), NAVY, SAIL, SEA_GREEN], 1.2)


def brig_flag(pen, t):
    """The flag at the main truck: black, with a white compass star."""
    cloth = TL.Cloth(t, MAINMAST + 3, 206, 43, 25, wave=3.6, droop=2)

    def marks(f):
        star = [(.46 + .21 * math.cos(a) * (1 if i % 2 == 0 else .3), .5 + .36 * math.sin(a) * (1 if i % 2 == 0 else .3)) for i, a in enumerate(np.linspace(0, math.tau, 8, endpoint=False) + .4)]
        pen.fill(f.area(star), (236, 232, 220))

    cloth.draw(pen, [(0, 0), (1, 0), (.86, .5), (1, 1), (0, 1)], (54, 48, 58), ink=1.4, marks=marks)


def laundry(pen, t):
    """The washing over the street, on the line of the west gallery."""
    for i, (x, y) in enumerate(sag((40, GALLERY - 70), (270, GALLERY - 70), 10)[2:-2:4]):
        at = TL.hanging(t, i * 1.7, x - 6, y, 3.4, 16)
        shirt = [(-3, 1), (4, 0), (8, 0), (15, 1), (15.5, 6), (12, 6), (12, 16), (0, 16), (0, 6), (-3.5, 6)]
        towel = [(0, 0), (12, 0), (12, 8), (12, 16), (0, 16), (0, 8)]
        pen.shape(TL.poly([at(a, b) for a, b in (shirt if i % 2 else towel)]), [(226, 226, 214), (176, 62, 52), (92, 124, 168)][i % 3], ink=1, shade=(2.4, .8), lit=0)


def harbour_house(c, k):
    """The harbour house over the east of the plaza, its balcony (y 448) the
    harbour balcony, and the stone stair up to it (treads 640, 576, 512)."""
    g = PLAZA_FLOOR
    x0, x1 = 1216, 1600
    eave = 208
    k.ground = g
    k.wall(x0, eave, x1, g, PLASTER_BLUE, "plaster", tag="hh")
    k.timber(x0, BALCONY + 6, x1, g, TIMBER, posts=5, braces=False, tag="hh_low")
    k.eave_shade(x0, x1, eave, 6)
    k.hipped(x0, x1, eave, 70, ROOF_SLATE, tiles="slate", overhang=10, tag="hh_roof")
    k.chimney(x0 + 60, eave - 40, 16, 36, PAL["stone"], tag="hh_ch")
    for cx in (x0 + 70, x0 + 170, x0 + 270):
        k.window(cx, eave + 40, 26, 40, "rect", shutters=NAVY, lit=0.15, tag=("hhw", cx))
        k.window(cx, eave + 128, 26, 40, "rect", shutters=NAVY, tag=("hhw2", cx))
    # The ground floor: the harbour office's doors and a window, behind the walk.
    for cx in (x0 + 90, x0 + 230):
        c.put(c.mask(box(cx - 22, g - 120, cx + 22, g)), PLANK_DARK)
        c.put(c.mask(lambda p: [p.rect(x, g - 120, x + 0.6, g) for x in np.arange(cx - 22, cx + 22, 7)]), scale(PLANK_DARK, 0.7))
    k.window(x0 + 330, g - 150, 30, 44, "rect", lit=0.2, tag="hh_office")
    painted_board(c, x0 + 60, g - 190, x0 + 260, g - 168, NAVY)
    # The balcony: the walk line at y 448.
    k.balcony(1232, x1, BALCONY, PLANK, rail=TIMBER)
    for x in np.arange(1250, x1, 48):
        c.put(c.mask(lambda p: p.poly([(x, BALCONY + 4), (x + 3, BALCONY + 4), (x + 18, BALCONY + 22), (x + 15, BALCONY + 22)])), TIMBER)
    # The stone stair: one flight of dressed stone built against the house,
    # its treads (640, 576, 512) and a pier that carries it up to the
    # balcony's end. Its ashlar runs through it in courses, so it is one
    # piece of building, not three blocks; each tread is a slab whose nosing
    # stands proud of the riser, a string course climbs its flank with the
    # treads, and an iron handrail follows them up. It stays in the frame
    # the three blocks had (x 1000..1256).
    treads = ((1000, 640, 1080), (1080, 576, 1160), (1160, 512, 1232))
    stone, light = PAL["stone"], PAL["stone_light"]
    joint = scale(stone, 0.7)
    outline = [(1000, g), (1000, 640), (1080, 640), (1080, 576), (1160, 576), (1160, 512), (1232, 512), (1232, BALCONY + 4),
               (1256, BALCONY + 4), (1256, g)]
    flight = c.mask(lambda p: p.poly(outline))
    c.put(flight, stone)
    c.tone(flight * (c.noise("stair_flight", 8, 10, 3) - 0.5), 0.12)
    courses = c.mask(lambda p: [p.rect(1000, y, 1256, y + 0.9) for y in np.arange(BALCONY + 4 + 16, g, 16)])
    c.put(courses * flight, joint, 0.8)
    heads = c.mask(lambda p: [p.rect(x, y, x + 0.9, y + 16) for k, y in enumerate(np.arange(BALCONY + 4, g, 16))
                              for x in np.arange(1000 + (12 if k % 2 else 28), 1256, 32)])
    c.put(heads * flight, joint, 0.65)
    # Weather: the foot damp and dark, moss in its lowest joints.
    c.tone(flight * np.clip((c.y - (g - 56)) / 56, 0, 1), -0.16)
    rng = c.rand("stair_moss")
    tufts = [(rng.uniform(1004, 1252), g - 16 * rng.randint(0, 1) - 0.6, rng.uniform(2.0, 4.0)) for _ in range(6)]
    c.put(c.mask(lambda p: [p.ellipse(x, y, r, r * 0.3) for x, y, r in tufts]) * flight, (92, 118, 70), 0.55)
    # The string course: a band that climbs the flank under the nosings.
    band = c.mask(lambda p: p.line([(1000, 692), (1256, 487)], 4.0)) * flight
    c.put(band, mix(stone, light, 0.3))
    c.put(c.mask(lambda p: p.line([(1000, 694.5), (1256, 489.5)], 1.2)) * flight, joint, 0.8)
    # The treads: a slab each, the walk line its top, its nosing proud of the
    # riser with a shadow under it.
    for sx, top, end in treads:
        c.put(c.mask(box(sx, top, end, top + 6)), mix(stone, light, 0.4))
        c.put(c.mask(lambda p: p.ellipse(sx + 3.0, top + 3, 3.0, 3.0)), mix(stone, light, 0.4))
        c.put(c.mask(box(sx, top, end, top + 1.4)), light)
        c.put(c.mask(box(sx, top + 6, end, top + 8)), scale(stone, 0.6), 0.5)
    # The balcony's end sits on a carved bracket on top of the pier.
    c.put(c.mask(lambda p: p.poly([(1232, BALCONY + 4), (1256, BALCONY + 4), (1256, BALCONY + 20), (1244, BALCONY + 12)])), mix(stone, light, 0.25))
    # The handrail: iron, a post on each tread, the rail along the pitch.
    iron = (52, 50, 54)
    posts = [(1008, 640), (1048, 640), (1088, 576), (1128, 576), (1168, 512), (1208, 512)]
    c.put(c.mask(lambda p: [p.rect(x - 0.7, top - 30, x + 0.7, top) for x, top in posts]), iron, 0.9)
    c.put(c.mask(lambda p: p.line([(1008, 610), (1088, 546), (1168, 482), (1220, 470), (1232, BALCONY - 13)], 1.4)), iron, 0.9)
    c.put(c.mask(lambda p: p.ellipse(1008, 609, 2.0, 2.0)), iron)
    # The line on the balcony rail; its flags move: `port_harbour_bunting`.
    rope_line(c, sag((1240, BALCONY - 40), (1590, BALCONY - 40), 14), 0.6, (60, 50, 40))


def freight_booth(c, k):
    """The clerk's booth and the ring's freight by it: the crates are the
    room's steps (tops y 656, x 560..656, and y 608, x 584..632)."""
    g = PLAZA_FLOOR
    k.ground = g
    # The booth: a timber hut with a counter window and a slate roof.
    bx0, bx1 = 664, 800
    k.wall(bx0, g - 120, bx1, g, PLASTER, "plaster", tag="booth")
    k.timber(bx0, g - 120, bx1, g, TIMBER, posts=3, braces=False, tag="booth_t")
    c.put(c.mask(box(bx0 + 14, g - 92, bx1 - 14, g - 52)), PAL["dark"])
    k.glass(c.mask(box(bx0 + 16, g - 90, bx1 - 16, g - 54)), 0.35, g - 90, g - 54, "booth_glass")
    c.put(c.mask(box(bx0 + 8, g - 54, bx1 - 8, g - 48)), PLANK_LIGHT)
    # Ledgers on the counter, a lamp.
    c.put(c.mask(lambda p: (p.rect(bx0 + 24, g - 60, bx0 + 50, g - 54), p.rect(bx0 + 54, g - 62, bx0 + 72, g - 54))), (120, 40, 36))
    k.hipped(bx0, bx1, g - 120, 26, ROOF_SLATE, tiles="slate", overhang=8, tag="booth_roof")
    painted_board(c, bx0 + 6, g - 150, bx1 - 6, g - 132, NAVY)
    # The crates: the low row, and one on top.
    for x0 in (560, 608):
        crate(c, x0, 656, x0 + 48, g, PLANK, mark=RED_PAINT if x0 == 560 else NAVY)
    crate(c, 584, 608, 632, 656, PLANK_LIGHT, mark=(40, 90, 60))
    barrel(c, 820, g)
    k.lamp(546, h=96, colour=PAL["iron"], lit=0.6, tag="booth_lamp")


def lamp_post(c, k):
    x0, y0, x1, y1 = PIECES["port_lamp_post"].frame
    k.ground = y1
    k.lamp(x0 + 8, h=100, colour=PAL["iron"], lit=0.7, tag="lamp_post")


# ---------------------------------------------------------------------------
# The waterfront
# ---------------------------------------------------------------------------

STREET, GALLERY, ROOF_A, ROOF_B = 768, 512, 448, 384


def town_house(c, k, x0, x1, wall, roof, eave, peak, tag, shutters=NAVY, sign=None):
    """A house of the waterfront: plaster and timber over a planked ground
    floor; the gallery at y 512 runs along its front."""
    g = STREET
    k.ground = g
    k.wall(x0, eave, x1, g, wall, "plaster", tag=tag)
    mid = (eave + GALLERY - 30) / 2
    k.timber(x0, eave, x1, mid, TIMBER, posts=max(2, int((x1 - x0) / 60)), tag=(tag, "t"))
    k.timber(x0, mid, x1, GALLERY - 30, TIMBER, posts=max(2, int((x1 - x0) / 60)), braces=False, tag=(tag, "t2"))
    k.eave_shade(x0, x1, eave, 6)
    k.gable(x0, x1, eave, peak, roof, tiles="clay", overhang=10, tag=(tag, "roof"))
    for cx in np.arange(x0 + 40, x1 - 20, 80):
        k.window(cx, eave + 36, 22, 34, "rect", shutters=shutters, lit=0.1, tag=(tag, "w1", cx))
        k.window(cx, GALLERY - 92, 22, 40, "rect", shutters=shutters, tag=(tag, "w2", cx))
    # Ground floor: a shopfront of boards and a window behind the street.
    planks(c, k, x0, GALLERY + 8, x1, g, scale(wall, 0.62), step=7, vertical=True, tag=(tag, "shop"))
    for cx in np.arange(x0 + 60, x1 - 40, 120):
        k.window(cx, g - 150, 36, 46, "rect", lit=0.35, tag=(tag, "shopw", cx))
    door_x = x1 - 50
    c.put(c.mask(box(door_x - 22, g - 96, door_x + 22, g)), TIMBER)
    c.put(c.mask(box(door_x - 18, g - 92, door_x + 18, g)), PLANK_DARK)
    c.put(c.mask(lambda p: [p.rect(x, g - 92, x + 0.6, g) for x in np.arange(door_x - 18, door_x + 18, 6)]), scale(PLANK_DARK, 0.7))
    c.put(c.mask(lambda p: p.ellipse(door_x + 12, g - 46, 1.4)), PAL["brass"])
    if sign:
        painted_board(c, *sign, NAVY)


def gallery_run(c, k, x0, x1):
    """The gallery (y 512): its deck edge, brackets under it, the rail behind."""
    k.balcony(x0, x1, GALLERY, PLANK, rail=TIMBER)
    for x in np.arange(x0 + 20, x1, 64):
        c.put(c.mask(lambda p: p.poly([(x, GALLERY + 4), (x + 3.5, GALLERY + 4), (x + 3.5, GALLERY + 30), (x, GALLERY + 30)])), TIMBER)
        c.put(c.mask(lambda p: p.line([(x + 2, GALLERY + 26), (x + 20, GALLERY + 5)], 2.4)), TIMBER)


def waterfront_west(c, k):
    """Two houses from the west wall to x 560, with the gallery."""
    town_house(c, k, 16, 290, PLASTER_OCHRE, ROOF_RED, 250, 70, "wf_a", shutters=SEA_GREEN)
    town_house(c, k, 290, 560, PLASTER, ROOF_OCHRE, 290, 60, "wf_b", shutters=NAVY)
    gallery_run(c, k, 16, 560)
    # A line across the street side of the gallery. What hangs on it moves:
    # `port_waterfront_laundry`.
    pts = sag((40, GALLERY - 70), (270, GALLERY - 70), 10)
    rope_line(c, pts, 0.6, (90, 80, 70))


def waterfront_middle(c, k):
    """Two houses from x 560 to 1100, with the gallery."""
    town_house(c, k, 560, 830, PLASTER_ROSE, ROOF_RED, 270, 66, "wf_c", shutters=(220, 200, 150))
    town_house(c, k, 830, 1100, PLASTER_BLUE, ROOF_SLATE, 230, 76, "wf_d", shutters=RED_PAINT)
    gallery_run(c, k, 560, 1100)


def tavern_front(c, k):
    """The front of The Drowned Compass round its door (x 1320..1368); the
    gallery runs on to x 1600."""
    x0, x1 = 1100, 1600
    g = STREET
    k.ground = g
    k.wall(x0, 240, x1, g, PLASTER, "plaster", tag="tav")
    k.timber(x0, 240, x1, GALLERY - 30, TIMBER, posts=6, braces=False, tag="tav_t")
    k.timber(x0, GALLERY + 8, x1, g, TIMBER, posts=6, braces=False, tag="tav_t2")
    k.eave_shade(x0, x1, 240, 6)
    k.hipped(x0, x1, 240, 64, ROOF_RED, tiles="clay", overhang=10, tag="tav_roof")
    for cx in (1160, 1260, 1460, 1540):
        k.window(cx, 286, 24, 36, "rect", shutters=SEA_GREEN, lit=0.2, tag=("tav_w", cx))
    for cx in (1180, 1460):
        k.window(cx, g - 170, 60, 70, "rect", lit=0.65, tag=("tav_low", cx))
    # The door's surround (the game draws the door itself) and the sign.
    c.put(c.mask(box(1308, g - 112, 1380, g)), TIMBER)
    c.put(c.mask(box(1314, g - 106, 1374, g)), PAL["dark"])
    painted_board(c, 1226, 578, 1462, 606, (40, 66, 70), emblem=None)
    lettering(c, "THE DROWNED COMPASS", 1344, 586, 12, (240, 222, 170))
    # A compass rose painted on a hanging board.
    k.sign(1414, 632, 26, 22, NAVY, glyph="circle", tag="tav_sign")
    lantern(c, k, 1290, 616)
    lantern(c, k, 1398, 616, 0.5)
    gallery_run(c, k, 1100, 1600)


def chandler_stall(c, k):
    """Agnes's stall: an awning whose frame top is the room's ledge (y 656,
    x 760..920), goods on a table under it."""
    g = STREET
    top = 656
    k.ground = g
    for x in (764, 916):
        post(c, x, top, g, 5)
    k.awning(760, 920, top, 18, ((234, 224, 200), RED_PAINT), tag="stall")
    c.put(c.mask(box(760, top - 3, 920, top + 1)), PLANK)
    c.put(c.mask(box(760, top - 3, 920, top - 2)), PLANK_LIGHT)
    # The table and its goods: rope, jars of tar, biscuits in a crate.
    c.put(c.mask(box(770, g - 40, 910, g - 34)), PLANK_LIGHT)
    for x in (780, 900):
        post(c, x, g - 34, g, 3)
    coil(c, 800, g - 40, 10)
    for i, x in enumerate((830, 842, 854)):
        c.put(c.mask(lambda p: p.rect(x, g - 52, x + 9, g - 40)), [TAR, (110, 70, 40), (60, 80, 60)][i])
    crate(c, 868, g - 58, 904, g - 40, PLANK_LIGHT)
    barrel(c, 936, g)
    barrel(c, 954, g, 14, 18)


def chandlery(c, k):
    """The chandlery, its flat roof terrace the walk line (y 448, x 1664..2016)."""
    x0, x1 = 1664, 2016
    g = STREET
    k.ground = g
    k.wall(x0, ROOF_A, x1, g, PLASTER_OCHRE, "plaster", tag="chand")
    k.timber(x0, ROOF_A, x1, g - 130, TIMBER, posts=4, braces=False, tag="chand_t")
    for cx in (1720, 1840, 1960):
        k.window(cx, ROOF_A + 50, 26, 40, "rect", shutters=NAVY, tag=("ch_w", cx))
    planks(c, k, x0 + 20, g - 130, x1 - 20, g, PLANK_DARK, step=8, vertical=True, tag="chand_doors")
    painted_board(c, 1720, ROOF_A + 130, 1960, ROOF_A + 152, NAVY, emblem="coil")
    # The roof terrace: a parapet whose top is the walk line, crates on it.
    deck_edge(c, x0, x1, ROOF_A, PAL["stone"])
    c.put(c.mask(lambda p: [p.rect(x, ROOF_A - 14, x + 3, ROOF_A) for x in (x0 + 2, x1 - 5)]), TIMBER)
    rope_line(c, [(x0 + 3, ROOF_A - 14), (x1 - 3, ROOF_A - 14)], 0.8)


def net_loft(c, k):
    """The net loft at the east end, its roof terrace the walk line (y 384,
    x 2080..2560); nets hang to dry over the street; its door in to the
    sail loft."""
    x0, x1 = 2080, 2560
    g = STREET
    k.ground = g
    k.wall(x0, ROOF_B, x1, g, PLASTER_BLUE, "plaster", tag="loft")
    k.timber(x0, ROOF_B, x1, g - 150, TIMBER, posts=5, braces=False, tag="loft_t")
    for cx in (2150, 2260, 2370, 2480):
        k.window(cx, ROOF_B + 50, 24, 36, "rect", shutters=SEA_GREEN, lit=0.1, tag=("lf_w", cx))
    planks(c, k, x0, g - 150, x1, g, PLANK, step=8, vertical=True, tag="loft_low")
    # Nets on poles down the front.
    for i, nx in enumerate((2120, 2300)):
        net = c.mask(lambda p: p.poly([(nx, g - 260), (nx + 120, g - 260), (nx + 110, g - 160), (nx + 10, g - 170)]))
        grid = c.mask(lambda p: ([p.line([(x, g - 262), (x - 6, g - 160)], 0.5) for x in np.arange(nx, nx + 124, 6)],
                                 [p.line([(nx, y), (nx + 120, y)], 0.5) for y in np.arange(g - 260, g - 160, 6)]))
        c.put(grid * net, (60, 64, 58), 0.85)
        c.put(c.mask(lambda p: [p.ellipse(nx + 20 + j * 24, g - 175 + (j % 2) * 6, 3) for j in range(4)]), (220, 140, 60))
    deck_edge(c, x0, x1, ROOF_B, PAL["stone"])
    c.put(c.mask(lambda p: [p.rect(x, ROOF_B - 20, x + 3, ROOF_B) for x in np.arange(x0 + 2, x1, 80)]), TIMBER)
    rope_line(c, [(x0 + 3, ROOF_B - 18), (x1 - 3, ROOF_B - 18)], 0.8)


def thin_pole(c, x, top, foot):
    """A pole that holds up a walk, with an iron shoe."""
    c.put(c.mask(box(x - 3, top, x + 3, foot)), PLANK_DARK)
    c.put(c.mask(box(x - 3, top, x - 1.4, foot)), PLANK)
    c.put(c.mask(box(x - 4, foot - 5, x + 4, foot)), PAL["iron"])


def shelf_step(c, x0, x1, y):
    """A plank that is walked on, on two brackets."""
    for x in (x0 + 12, x1 - 12):
        c.put(c.mask(lambda p: (p.rect(x - 2, y + 6, x + 2, y + 26), p.line([(x, y + 24), (x + (12 if x < (x0 + x1) / 2 else -12), y + 9)], 3))), TIMBER)
    c.put(c.mask(box(x0, y, x1, y + 9)), PLANK)
    c.put(c.mask(lambda p: [p.rect(x, y, x + 1.2, y + 9) for x in np.arange(x0 + 16, x1, 16)]), PLANK_DARK)
    deck_edge(c, x0, x1, y, PLANK_LIGHT)


#: The room's walks here (x0, x1, y): the decks of the net alley, and the
#: chandler's stair up to the gallery.
NET_DECKS = ((1984, 2080, 704), (2048, 2144, 624), (1952, 2048, 544), (2016, 2112, 464))
CHANDLER_STEPS = ((400, 496, 704), (480, 576, 640), (560, 656, 576))


def chandler_steps(c, k):
    """The chandler's stair up the house fronts."""
    for x0, x1, y in CHANDLER_STEPS:
        shelf_step(c, x0, x1, y)
    for (_, a, ya), (b, _, yb) in zip(CHANDLER_STEPS, CHANDLER_STEPS[1:]):
        rope_line(c, [(b + 4, yb - 2), (b + 4, yb - 24)], 2.4, PLANK_DARK)


def net_alley_nets(c, k):
    """The net-sorting decks between the two roofs (NET_DECKS, walked on), on
    brackets and thin poles, and their nets, rope and lantern."""
    for (x0, x1, y), (px, foot) in zip(NET_DECKS, ((2070, STREET), (2138, STREET), (1960, STREET), (2106, 624))):
        thin_pole(c, px, y + 4, foot)
        shelf_step(c, x0, x1, y)
    coil(c, 2001, 704, 8)
    c.put(c.mask(lambda p: p.line(sag((2068, 636), (2116, 636), 26), 2)), ROPE)
    c.put(c.mask(lambda p: [p.line(sag((1964, 556 + y), (2002, 556 + y), 16), 0.6)
                          for y in range(0, 27, 5)]), ROPE)
    c.put(c.mask(lambda p: [p.line([(x, 557), (x + 3, 588)], 0.7)
                          for x in range(1965, 1999, 5)]), ROPE)
    lantern(c, k, 2060, 481, 0.55)


# ---------------------------------------------------------------------------
# The tavern
# ---------------------------------------------------------------------------

TAV_FLOOR, TAV_CEILING = 384, 32


def tavern_chart(c):
    """Draw the harbor chart on the gallery wall."""
    c.put(c.mask(box(311, 102, 517, 193)), TIMBER)
    c.put(c.mask(box(316, 107, 512, 187)), (105, 139, 139))
    c.put(c.mask(lambda p: ([
        p.line([(x, 108), (x, 186)], 0.55) for x in range(324, 511, 12)
    ], [
        p.line([(317, y), (511, y)], 0.55) for y in range(114, 187, 12)
    ])), (193, 207, 179), 0.5)
    c.put(c.mask(lambda p: (
        p.poly([(316, 107), (366, 107), (379, 118), (360, 127), (365, 139),
                (340, 146), (337, 161), (316, 169)]),
        p.poly([(512, 123), (498, 130), (501, 148), (477, 158), (490, 172),
                (474, 187), (512, 187)]),
        p.poly([(400, 144), (412, 135), (421, 142), (415, 149), (405, 152)]),
        p.poly([(443, 168), (451, 157), (460, 160), (457, 169), (451, 175)]),
    )), (218, 197, 145))
    course = [(353, 156), (366, 152), (381, 154), (398, 165), (418, 172), (437, 163), (465, 149), (485, 145)]
    c.put(c.mask(lambda p: [p.line([a, b], 1.7) for a, b in zip(course[::2], course[1::2])]), (153, 65, 47))
    c.put(c.mask(lambda p: (
        p.ring(466, 125, 11, 0.9),
        p.poly([(466, 111), (468, 123), (480, 125), (468, 127),
                (466, 139), (464, 127), (452, 125), (464, 123)]),
    )), (246, 223, 160))


TAV_INK = (34, 24, 20)


def tavern_plank(c, x0, y0, x1, y1, colour, joint=0.0, light=.2):
    """One sawn timber with an ink edge, a lit top and grain, and a butt joint
    at each `joint` along it."""
    m = c.mask(box(x0, y0, x1, y1))
    solid(c, m, colour, ink=TAV_INK, ink_width=0.9, light=light, shade=0.25, lip=0, foot=0)
    c.tone(m * (c.noise(("tav_grain", x0, y0), 26, 2.4, 3) - .5), .4)
    if joint:
        c.put(c.mask(lambda p: [p.line([(x, y0), (x, y1)], .8) for x in np.arange(x0 + joint, x1 - 4, joint)]) * m, TAV_INK, .8)


def tavern_knee(c, x, y, wide, high, side=1):
    """A knee brace: a plate on the wall, and a curved arm to the board above."""
    arm = curve([(x + side * 2, y + high - 3), (x + side * wide * .34, y + high * .56), (x + side * (wide - 2), y + 1)], closed=False)
    rod(c, arm, 4.2, PLANK_DARK, ink=TAV_INK, ink_width=0.8)
    solid(c, c.mask(box(min(x, x + side * 5), y, max(x, x + side * 5), y + high)), TIMBER,
          ink=TAV_INK, ink_width=0.8, light=0.25, shade=0.2, lip=0, foot=0)


def tavern_step(c, _k):
    for x, side in ((12, 1), (60, -1)):
        tavern_knee(c, x, 8, 15, 15, side)
    tavern_plank(c, 1, 0.6, 71, 9, PLANK)
    c.put(c.mask(box(1.6, 1.2, 70.4, 2.8)), PLANK_LIGHT)


def tavern_room(c, k):
    """Draw the gallery, tables, and bar in the Drowned Compass."""
    x0, x1 = 16, 1008
    g = TAV_FLOOR
    k.ground = g
    planks(c, k, x0, TAV_CEILING, x1, g, (120, 86, 58), step=8, tag="tav_wall")
    c.put(c.mask(lambda p: [p.rect(x, TAV_CEILING, x + 10, g) for x in np.arange(x0 + 100, x1, 220)]), TIMBER)
    c.put(c.mask(box(x0, TAV_CEILING, x1, TAV_CEILING + 14)), TIMBER)
    c.put(c.mask(box(x0, g - 70, x1, g - 64)), PLANK_DARK)
    for cx in (248, 570):
        timber_window(c, cx - 46, 94)
    # The chart gallery: a floor on a beam, on knees at the posts of the wall.
    for bx, side in ((212, 1), (346, 1), (336, -1), (566, 1), (556, -1)):
        tavern_knee(c, bx, 240, 34, 38, side)
    tavern_plank(c, 200, 231, 616, 242, PLANK_DARK)
    tavern_plank(c, 192, 224.6, 624, 232, PLANK, joint=36)
    deck_edge(c, 192, 624, 224, PLANK_LIGHT)
    # Two kegs on end carry the step to the bar.
    for bx in (649, 695):
        keg = c.mask(lambda p: p.poly(curve([(bx - 18, 294), (bx - 22, 339), (bx - 18, g), (bx + 18, g), (bx + 22, 339), (bx + 18, 294)])))
        keg = keg * c.mask(box(bx - 24, 294, bx + 24, g))
        solid(c, keg, PLANK, ink=TAV_INK, ink_width=1.0, light=0.2, shade=0.2, lip=0, foot=0)
        c.tone(keg * np.clip((c.x - bx) / 22, -1, 1), -.3)
        c.put(c.mask(lambda p: [p.line(curve([(bx + d * .82, 294), (bx + d, 339), (bx + d * .82, g)], closed=False), .8)
                                for d in (-14, -5, 5, 14)]) * keg, TAV_INK, .7)
        for y in (303, 325, 351, 371):
            hoop = c.mask(box(bx - 24, y, bx + 24, y + 4.4)) * keg
            c.put(hoop, (92, 94, 102))
            c.put(hoop * c.mask(box(bx - 24, y, bx + 24, y + 1.2)), (156, 160, 170))
    tavern_plank(c, 625, 288.6, 719, 296, PLANK)
    deck_edge(c, 624, 720, 288, PLANK_LIGHT)
    for lx in (180, 560, 840):
        lantern(c, k, lx, TAV_CEILING + 26, 0.8)


def tavern_bottle_case(c, _k):
    g = TAV_FLOOR
    # The back bar: shelves of bottles.
    tavern_plank(c, 700, 90, 990, g - 40, (74, 50, 36), light=.05)
    for x in (700, 796, 888, 984):
        tavern_plank(c, x, 90, x + 6, g - 40, PLANK_DARK)
    tavern_plank(c, 699, 89, 991, 98, PLANK)
    for y in (130, 190, 250):
        tavern_plank(c, 706, y, 984, y + 5, PLANK)
        rng = c.rand("bottles", y)
        for x in np.arange(708, 980, 11):
            h = rng.uniform(16, 26)
            col = rng.choice([(60, 110, 70), (120, 60, 40), (190, 160, 90), (70, 80, 120)])
            if min(abs(x + 3.5 - post_x) for post_x in (799, 891)) < 7:
                continue
            glass = c.mask(lambda p: (p.poly([(x, y), (x, y - h + 4), (x + 2.2, y - h), (x + 4.8, y - h), (x + 7, y - h + 4), (x + 7, y)]),
                                      p.rect(x + 2.2, y - h - 5, x + 4.8, y - h + 1)))
            contour(c, glass, TAV_INK, 0.7)
            c.put(glass, col)
            c.put(c.mask(box(x + 1.2, y - h + 5, x + 2.4, y - 3)), (236, 236, 214), .55)
            c.put(c.mask(box(x + .6, y - h * .55, x + 6.4, y - h * .2)), (226, 208, 164), .85)
            c.put(c.mask(box(x + 2, y - h - 6.4, x + 5, y - h - 4)), (150, 104, 66))


def tavern_counter(c, k):
    g = TAV_FLOOR
    tavern_plank(c, 720, 348, 960, g, PLANK, joint=20)
    for x in (720, 798, 876, 953):
        tavern_plank(c, x, 350, x + 7, g, PLANK_DARK)
    tavern_plank(c, 720, g - 6, 960, g, PLANK_DARK)
    tavern_plank(c, 714.6, 344.6, 965.4, 352, PLANK)
    deck_edge(c, 714, 966, 344, PLANK_LIGHT)


def tavern_table(c, _k):
    """A trestle table: two splayed ends on feet, a rail between them, a thick top."""
    tavern_plank(c, 16, 20, 64, 24, PLANK_DARK)
    for x, s in ((15, -1), (65, 1)):
        leg = c.mask(lambda p: p.poly([(x - 3, 7), (x + 3, 7), (x + 3 + s * 3, 31), (x - 3 + s * 3, 31)]))
        solid(c, leg, PLANK, ink=TAV_INK, ink_width=0.8, light=0.2, shade=0.3, lip=0, foot=0)
        tavern_plank(c, x - 8 + s * 3, 30, x + 8 + s * 3, 33.6, PLANK_DARK)
        c.put(c.mask(box(x - 1.4 + s * 2, 20.8, x + 1.4 + s * 2, 23.2)), PLANK_LIGHT)
    tavern_plank(c, 1, .8, 79, 7.6, PLANK)
    c.put(c.mask(box(1.6, 1.3, 78.4, 3)), PLANK_LIGHT)


TAVERN_STOOL_SEAT = (10, 2.45)
TAVERN_STOOL_FLOOR = 22


def tavern_stool(c, _k):
    edge = (61, 36, 28)
    oak = (194, 131, 73)
    lit_oak = (233, 170, 101)
    strap = (99, 60, 41)

    # The rear feet end higher in the view.
    c.put(c.mask(lambda p: (
        p.poly([(6.1, 4.0), (8.5, 5.2), (8.1, 18.0), (5.8, 18.0)]),
        p.poly([(11.5, 5.2), (13.9, 4.0), (14.2, 18.0), (11.9, 18.0)]),
    )), strap)
    c.put(c.mask(lambda p: p.line([(3.9, 16.9), (7.0, 12.9), (13.0, 12.9), (16.0, 16.9)], 1.75)), strap)
    c.put(c.mask(box(3.8, 15.9, 16.4, 18.2)), edge)
    c.put(c.mask(box(4.0, 16.15, 16.0, 16.9)), oak)

    for top, foot, color in ((5.2, 2.2, oak), (12.3, 14.5, (162, 101, 55))):
        c.put(c.mask(lambda p: p.poly([
            (top, 4.6), (top + 3.5, 5.1),
            (foot + 3.0, TAVERN_STOOL_FLOOR), (foot, TAVERN_STOOL_FLOOR),
        ])), edge)
        c.put(c.mask(lambda p: p.poly([
            (top + .6, 5.8), (top + 2.7, 5.8),
            (foot + 2.3, 21.4), (foot + .5, 21.4),
        ])), color)
        c.put(c.mask(lambda p: p.line([(top + .9, 7.5), (foot + .8, 20.4)], .55)), lit_oak)

    # The seat has a leather pad over a turned rim.
    c.put(c.mask(lambda p: (p.rect(.5, 2.4, 19.5, 4.6), p.ellipse(10, 4.4, 9.5, 2.85))), edge)
    c.put(c.mask(lambda p: p.ellipse(10, 4.25, 9.0, 2.35)), oak)
    c.put(c.mask(lambda p: p.ellipse(10, 3.45, 9.2, 2.30)), (119, 53, 42))
    leather = c.mask(lambda p: p.ellipse(*TAVERN_STOOL_SEAT, 9.1, 2.45))
    c.put(leather, (174, 78, 61))
    c.tone(leather * (c.noise("leather", 5, 2) - .5), .15)
    c.put(c.mask(lambda p: p.line([(2.5, 2.15), (4.6, 1.2), (8.1, .7), (12.2, .75)], .65)),
          (220, 126, 91))
    c.put(c.mask(lambda p: (p.ellipse(5.7, 5.85, .48), p.ellipse(14.3, 5.85, .48))), lit_oak)


def tavern_meal(c, _k):
    """Supper at the Drowned Compass: a grilled fish with lemon and greens on
    a pewter plate, the heel of a loaf, and a wooden cup."""
    y = TAV_FLOOR - 34
    ink = (34, 24, 20)
    pewter = (164, 170, 176)
    # The loaf stands behind the plate.
    loaf = smooth(c, [(517, y), (516, y - 4), (518.6, y - 7.4), (523, y - 8), (526.6, y - 5.6), (527, y)])
    solid(c, loaf, (196, 128, 62), ink=ink, ink_width=0.5, light=0.35, shade=0.35, lip=0, foot=0)
    c.put(c.mask(lambda p: [p.line([(x, y - 7.4), (x + 1.4, y - 4.4)], 0.6) for x in (519.6, 522, 524.2)]), (244, 214, 150))
    crumb = c.mask(lambda p: p.ellipse(518.2, y - 3.6, 1.9, 3.3))
    contour(c, crumb, ink, 0.3)
    c.put(crumb, (246, 226, 178))
    # The plate, its rim and foot.
    plate = smooth(c, [(488.6, y - 3), (488.6, y - 3), (515.4, y - 3), (515.4, y - 3), (510, y - 0.7), (507, y), (497, y), (494, y - 0.7)])
    solid(c, plate, pewter, ink=ink, ink_width=0.5, light=0.4, shade=0.35, lip=0, foot=0)
    c.put(c.mask(lambda p: p.ellipse(502, y - 3, 13.2, 1.1)), (214, 218, 222))
    c.put(c.mask(lambda p: [p.ellipse(x, y - 3.6, 2.2, 1.0) for x in (492.6, 495.4, 510.4, 512.6)]), (86, 134, 66))
    c.put(c.mask(lambda p: [p.ellipse(x, y - 4.1, 1.2, 0.6) for x in (492.2, 511.2)]), (140, 182, 92))
    # The fish, head to the west, scored from the grill.
    tail = c.mask(lambda p: p.poly([(508.6, y - 5.2), (513.6, y - 9), (512.6, y - 5.4), (513.8, y - 2.8)]))
    solid(c, tail, (170, 112, 62), ink=ink, ink_width=0.45, light=0.2, shade=0.3, lip=0, foot=0)
    fin = c.mask(lambda p: p.poly([(498, y - 8), (501.4, y - 10.8), (505.4, y - 7.6)]))
    solid(c, fin, (160, 102, 58), ink=ink, ink_width=0.4, light=0.2, shade=0.3, lip=0, foot=0)
    fish = smooth(c, [(490.6, y - 5.2), (493.4, y - 7.6), (499, y - 8.8), (505, y - 7.8), (509.6, y - 5.6), (505, y - 3.4), (498, y - 2.8), (493, y - 3.6)])
    solid(c, fish, (210, 150, 84), ink=ink, ink_width=0.5, light=0.4, shade=0.35, lip=0, foot=0)
    c.put(c.mask(lambda p: [p.line([(x, y - 8), (x + 1.8, y - 3.8)], 0.7) for x in (497.6, 500.4, 503.2, 505.8)]) * fish, (110, 60, 36), 0.85)
    c.put(c.mask(lambda p: p.line(curve([(495.4, y - 7.8), (496.2, y - 5.6), (495.4, y - 3.6)], closed=False), 0.5)), (130, 78, 46))
    c.put(c.mask(lambda p: p.ellipse(493.2, y - 5.9, 0.8, 0.8)), (250, 246, 230))
    c.put(c.mask(lambda p: p.ellipse(493.2, y - 5.9, 0.4, 0.4)), ink)
    lemon = c.mask(lambda p: p.ellipse(507.4, y - 4.4, 2.1, 2.1))
    contour(c, lemon, ink, 0.35)
    c.put(lemon, (246, 206, 70))
    c.put(c.mask(lambda p: p.ellipse(507.4, y - 4.4, 1.6, 1.6)), (255, 240, 160))
    c.put(c.mask(lambda p: [p.line([(507.4, y - 4.4), (507.4 + 1.6 * math.cos(a), y - 4.4 + 1.6 * math.sin(a))], 0.3) for a in np.arange(0, math.tau, math.tau / 6)]), (236, 190, 70))
    # The tankard: staves, two hoops, and a handle.
    handle = curve([(537, y - 9.6), (541, y - 9.2), (541.4, y - 4.6), (537, y - 3)], closed=False)
    rod(c, handle, 1.6, (150, 104, 66), ink=ink, ink_width=0.45)
    cup = c.mask(lambda p: p.poly([(528.6, y - 11.4), (537.4, y - 11.4), (538.2, y), (527.8, y)]))
    solid(c, cup, (166, 114, 70), ink=ink, ink_width=0.55, light=0.2, shade=0.2, lip=0, foot=0)
    c.tone(cup * np.clip((c.x - 532) / 6, -1, 1), -0.3)
    c.put(c.mask(lambda p: [p.line([(x, y - 11), (532.9 + (x - 532.9) * 1.14, y)], 0.4) for x in (530.4, 532.9, 535.4)]) * cup, (92, 58, 38))
    for v in (y - 9.4, y - 2.8):
        hoop = c.mask(box(526, v, 540, v + 1.4)) * cup
        c.put(hoop, (112, 114, 122))
        c.put(hoop * c.mask(box(526, v, 540, v + 0.45)), (186, 190, 198))


def tavern_mug(c, _k):
    pewter = (164, 170, 176)
    rod(c, curve([(9, 5), (13.6, 5.4), (13.8, 10.6), (9, 11.6)], closed=False), 1.7, pewter, ink=TAV_INK, ink_width=0.6)
    cup = c.mask(lambda p: p.poly([(1.6, 1.4), (9.6, 1.4), (10.4, 15), (.8, 15)]))
    solid(c, cup, pewter, ink=TAV_INK, ink_width=0.7, light=0.3, shade=0.3, lip=0, foot=0)
    c.put(c.mask(lambda p: (p.rect(.8, 3.6, 10.4, 4.5), p.rect(.8, 12.4, 10.4, 13.3))) * cup, (104, 110, 120))


def name_board(c, _k):
    """A plank for a ship's name, or for a notice."""
    painted_board(c, 1, 1, 299, 27, PLANK_DARK, emblem=None)


def well_board(c, _k):
    painted_board(c, 1, 1, 103, 25, PLANK_DARK, emblem=None)


def arrivals_board(c, _k):
    """A board on two tall posts: the gate ring stands between them."""
    for x in (8, 332):
        post(c, x, 4, 304, 7)
        c.put(c.mask(lambda p: p.line([(x, 62), (x + (26 if x < 170 else -26), 32)], 4)), TIMBER)
    painted_board(c, 1, 2, 339, 30, PLANK_DARK, emblem=None)


# ---------------------------------------------------------------------------
# The docks
# ---------------------------------------------------------------------------

DECK, SEA_FLOOR = 768, 928
HULL_X0, HULL_X1, SHIP_DECK = 1760, 2560, 640
FOREMAST, MAINMAST = 1968, 2256
WAREHOUSE_ROOF, GANTRY, RIGGING_ROPE = 448, 384, 416


def pilings(c, x0, x1, step=48):
    for x in np.arange(x0 + 8, x1, step):
        post(c, x, DECK + 16, SEA_FLOOR, 8, PLANK_DARK)
        c.put(c.mask(box(x - 4, DECK + 30, x + 4, DECK + 34)), (50, 70, 60), 0.6)


def swim_landing(c, _kit):
    """Mark the ladder at the edge of a pier."""
    post(c, 12, 6, 58, 7, PLANK_DARK)
    c.put(c.mask(box(8, 7, 16, 34)), (45, 125, 115))
    c.put(c.mask(lambda p: [p.rect(8, y, 16, y + 4) for y in (12, 24)]), (230, 219, 191))
    c.put(c.mask(box(5, 4, 19, 8)), PLANK_LIGHT)
    c.put(c.mask(lambda p: p.ring(12, 31, 4, 1.5)), (214, 167, 82))


def warehouse(c, k):
    """The bonded warehouse on the middle span of the pier, its flat roof
    the walk line (y 448, x 864..1504)."""
    x0, x1 = 864, 1504
    k.ground = DECK
    pilings(c, 832, 1504)
    planks(c, k, x0, WAREHOUSE_ROOF, x1, DECK, (110, 84, 62), step=8, vertical=True, tag="wh")
    c.put(c.mask(lambda p: [p.rect(x, WAREHOUSE_ROOF, x + 8, DECK) for x in np.arange(x0, x1, 128)]), TIMBER)
    # Two great cargo doors, one ajar on crates.
    for dx in (960, 1250):
        c.put(c.mask(box(dx, DECK - 170, dx + 120, DECK)), PLANK_DARK)
        c.put(c.mask(lambda p: (p.line([(dx + 4, DECK - 4), (dx + 116, DECK - 166)], 3), p.line([(dx + 4, DECK - 166), (dx + 116, DECK - 4)], 3))), scale(PLANK_DARK, 0.7))
    crate(c, 1100, DECK - 40, 1140, DECK)
    crate(c, 1140, DECK - 40, 1180, DECK, PLANK_LIGHT)
    crate(c, 1120, DECK - 80, 1160, DECK - 40, mark=RED_PAINT)
    painted_board(c, 1000, WAREHOUSE_ROOF + 40, 1370, WAREHOUSE_ROOF + 70, (150, 50, 40), emblem="anchor")
    # A hoist beam over the doors, and the roof's parapet.
    c.put(c.mask(box(1240, WAREHOUSE_ROOF + 6, 1290, WAREHOUSE_ROOF + 14)), TIMBER)
    rope_line(c, [(1286, WAREHOUSE_ROOF + 14), (1286, WAREHOUSE_ROOF + 120)], 1.0)
    c.put(c.mask(lambda p: p.ring(1286, WAREHOUSE_ROOF + 124, 4, 1.4)), PAL["iron"])
    deck_edge(c, x0, x1, WAREHOUSE_ROOF, PLANK)


def brig(c, k):
    """The brig PERSISTENCE at her moorings on the east span. Her hull is the
    room's block (x 1760..2560, deck y 640); her bowsprit points east. The
    masts stand near the yards' middles (fore x 1968, main x 2256), the yards
    are drawn at their walk lines, the crow's nest's floor is y 304, and the
    signal rope runs from the main upper yard to the warehouse roof (y 416).
    Furled sails hang under the yards, clear of the walk lines."""
    # The signal rope, behind the rigging.
    c.put(c.mask(lambda p: p.line([(1500, RIGGING_ROPE + 1.5), (2180, RIGGING_ROPE + 1.5)], 3.0)), ROPE)
    c.put(c.mask(lambda p: p.line([(1500, RIGGING_ROPE), (2180, RIGGING_ROPE)], 1.0)), mix(ROPE, (255, 240, 200), 0.5))
    # Its pennants move: `port_brig_pennants`.
    # Masts.
    for mx, top in ((FOREMAST, 380), (MAINMAST, 236)):
        c.put(c.mask(box(mx - 6, top, mx + 6, SHIP_DECK)), (112, 80, 52))
        c.put(c.mask(box(mx - 6, top, mx - 3, SHIP_DECK)), (150, 112, 74))
        c.put(c.mask(box(mx - 8, top - 6, mx + 8, top)), TIMBER)
    # Stays and shrouds.
    rope_line(c, [(MAINMAST, 240), (HULL_X1 + 70, 610)], 1.0, (60, 50, 40))
    rope_line(c, [(FOREMAST, 384), (HULL_X1 + 70, 600)], 0.8, (60, 50, 40))
    rope_line(c, [(MAINMAST, 240), (FOREMAST, 384)], 0.8, (60, 50, 40))
    rope_line(c, [(FOREMAST, 384), (HULL_X0 + 10, 600)], 0.8, (60, 50, 40))
    # The game draws the ladder rungs inside the shrouds.
    for mx, top in ((FOREMAST, RIGGING_ROPE - 32), (MAINMAST, 288)):
        for side in (-1, 1):
            foot = mx + side * 31
            rope_line(c, [(foot, SHIP_DECK), (mx + side * 19, top)], 2.4, TIMBER)
            c.put(c.mask(box(foot - 3, SHIP_DECK - 8, foot + 3, SHIP_DECK)), PLANK_DARK)
    # The signal rope passes through the foremast landing.
    deck_edge(c, FOREMAST - 44, FOREMAST + 44, RIGGING_ROPE, PLANK_LIGHT)
    for side in (-1, 1):
        rope_line(c, [(FOREMAST + side * 36, RIGGING_ROPE + 4),
                      (FOREMAST, RIGGING_ROPE + 32)], 4, TIMBER)
    # Yards with furled sails.
    yards = [(1880, 2040, 528), (2160, 2352, 528), (2176, 2336, 416)]
    for x0, x1, y in yards:
        cx = (x0 + x1) / 2
        furl = c.mask(lambda p: p.poly([(x0 + 6, y + 4), (x1 - 6, y + 4), (x1 - 14, y + 18), (cx, y + 24), (x0 + 14, y + 18)]))
        c.put(furl, SAIL)
        c.tone(furl * np.clip((c.y - y) / 22, 0, 1), -0.25)
        c.put(c.mask(lambda p: [p.line([(x, y + 4), (x + 3, y + 22)], 0.8) for x in np.arange(x0 + 20, x1 - 10, 22)]), (150, 140, 120))
        c.put(c.mask(box(x0, y, x1, y + 5)), TIMBER)
        c.put(c.mask(box(x0, y, x1, y + 1.2)), PLANK_LIGHT)
    # The crow's nest: its floor is the walk line (y 304, x 2216..2296).
    nest = c.mask(lambda p: p.poly([(2212, 304), (2300, 304), (2292, 330), (2220, 330)]))
    c.put(nest, PLANK)
    c.put(c.mask(lambda p: [p.rect(2214, y, 2298, y + 1.4) for y in (312, 322)]), PLANK_DARK)
    deck_edge(c, 2216, 2296, 304, PLANK_LIGHT)
    c.put(c.mask(lambda p: (p.rect(2216, 284, 2219, 304), p.rect(2293, 284, 2296, 304), p.rect(2216, 284, 2296, 286))), TIMBER)
    # The pole of the flag at the main truck. The flag moves: `port_brig_flag`.
    c.put(c.mask(box(MAINMAST - 2, 200, MAINMAST + 2, 236)), TIMBER)
    # The hull: a gun deck of wales and ports, a stern castle, the bow.
    hull = c.mask(lambda p: p.poly([(HULL_X0 - 20, SHIP_DECK - 30), (HULL_X0 + 70, SHIP_DECK - 30), (HULL_X0 + 80, SHIP_DECK),
                                     (HULL_X1 - 30, SHIP_DECK), (HULL_X1 + 40, SHIP_DECK - 26), (HULL_X1 + 30, 700),
                                     (HULL_X1 - 30, DECK), (HULL_X0 + 40, DECK), (HULL_X0, 712)]))
    c.put(hull, HULL)
    c.put(c.mask(lambda p: [p.rect(HULL_X0 - 30, y, HULL_X1 + 50, y + 1.4) for y in np.arange(SHIP_DECK + 10, DECK, 9)]) * hull, HULL_DARK, 0.8)
    for y, colour in ((SHIP_DECK + 4, HULL_BAND), (SHIP_DECK + 52, (34, 30, 30))):
        c.put(c.mask(box(HULL_X0 - 30, y, HULL_X1 + 50, y + 7)) * hull, colour)
    for x in np.arange(HULL_X0 + 90, HULL_X1 - 50, 70):
        c.put(c.mask(box(x, SHIP_DECK + 22, x + 18, SHIP_DECK + 38)), (30, 24, 22))
        c.put(c.mask(box(x - 1.5, SHIP_DECK + 20.5, x + 19.5, SHIP_DECK + 22)), HULL_BAND)
    c.tone(hull * np.clip((c.y - SHIP_DECK) / (DECK - SHIP_DECK), 0, 1), -0.3)
    # Her name on the stern, the stern windows lit.
    painted_board(c, HULL_X0 + 6, SHIP_DECK + 66, HULL_X0 + 140, SHIP_DECK + 86, HULL_DARK)
    for x in (HULL_X0 + 4, HULL_X0 + 30, HULL_X0 + 56):
        c.put(c.mask(box(x - 14, SHIP_DECK - 24, x + 4, SHIP_DECK - 8)), mix(PAL["lamp"], (255, 240, 200), 0.3))
    # The deck's rail (behind the walk), the deck edge, the bowsprit.
    c.put(c.mask(lambda p: (p.rect(HULL_X0 + 80, SHIP_DECK - 18, HULL_X1 - 30, SHIP_DECK - 15),
                            [p.rect(x, SHIP_DECK - 18, x + 2.5, SHIP_DECK) for x in np.arange(HULL_X0 + 80, HULL_X1 - 30, 24)])), TIMBER)
    deck_edge(c, HULL_X0, HULL_X1, SHIP_DECK, PLANK)
    c.put(c.mask(lambda p: p.line([(HULL_X1 + 30, SHIP_DECK - 20), (HULL_X1 + 70, SHIP_DECK - 50)], 6)), (112, 80, 52))
    # The gangway's crates (top y 704, x 1680..1760).
    crate(c, 1680, 704, 1720, DECK)
    crate(c, 1720, 704, 1760, DECK, PLANK_LIGHT)
    deck_edge(c, 1680, 1760, 704, PLANK_LIGHT)
    # The mooring lines to the bollards.
    for bx, hx in ((1730, HULL_X0 + 40), (2590, HULL_X1 - 10)):
        c.put(c.mask(lambda p: (p.rect(bx - 6, DECK - 14, bx + 6, DECK), p.rect(bx - 8, DECK - 16, bx + 8, DECK - 12))), (50, 50, 54))
        rope_line(c, sag((bx, DECK - 12), (hx, SHIP_DECK + 30), 10), 1.4)


def cove_entrance(c, k):
    """Draw the dockside entrance around the cove door."""
    x0, x1, eave = 2672, 2792, 600
    planks(c, k, x0, eave, x1, DECK, SEA_GREEN, step=8, vertical=True, tag="cove_entry")
    k.hipped(x0, x1, eave, 26, ROOF_SLATE, tiles="slate", overhang=6, tag="cove_entry_roof")
    k.eave_shade(x0, x1, eave, 8)
    for x in (x0 + 3, x1 - 3):
        post(c, x, eave, DECK, 6)
    c.put(c.mask(box(2714, 662, 2774, DECK)), TIMBER)
    c.put(c.mask(box(2720, 672, 2768, DECK)), PAL["dark"])
    # The board ends over the names that the room writes at the door and exit.
    painted_board(c, 2678, 602, 2786, 635, (40, 66, 70), emblem=None)
    lettering(c, "PIRATE COVE", 2732, 607, 9, (240, 222, 170))
    lettering(c, "CREWS ONLY", 2732, 622, 7, (214, 189, 139))
    lantern(c, k, 2700, 681)


def dock_clutter(c, k):
    """Barrels, a coil of rope and a crate, for the pier."""
    x0, y0, x1, y1 = PIECES["port_dock_clutter"].frame
    g = y1
    barrel(c, x0 + 12, g)
    barrel(c, x0 + 30, g, 16, 24)
    barrel(c, x0 + 21, g - 22, 14, 18)
    coil(c, x0 + 58, g, 11)
    crate(c, x0 + 74, g - 30, x0 + 110, g, mark=NAVY)


def manifest_page(c, k):
    """The clerk's page: a sheet of the freight log, ruled, with entries and
    a gull's footprint on it."""
    x0, y0, x1, y1 = PIECES["port_manifest_page"].frame
    w, h = x1 - x0, y1 - y0
    page = c.mask(lambda p: p.poly([(x0 + 3, y0 + 2), (x1 - 2, y0 + 3.5), (x1 - 3, y1 - 2), (x0 + 2, y1 - 3)]))
    c.put(page, (244, 236, 212))
    c.put(c.mask(lambda p: p.poly([(x1 - 7, y1 - 2.2), (x1 - 3, y1 - 2), (x1 - 2.6, y1 - 6)])), (210, 198, 168))
    c.put(c.mask(lambda p: [p.rect(x0 + 5, y, x1 - 5, y + 0.4) for y in np.arange(y0 + 6, y1 - 4, 2.6)]) * page, (110, 130, 170), 0.8)
    c.put(c.mask(lambda p: p.rect(x0 + 8, y0 + 4, x0 + 8.4, y1 - 4)) * page, (190, 70, 60), 0.8)
    c.put(c.mask(lambda p: [p.rect(x0 + 9.5, y - 1.2, x0 + 9.5 + (5 + (i * 7) % 8), y) for i, y in enumerate(np.arange(y0 + 8, y1 - 5, 2.6))]) * page, (40, 40, 60), 0.85)
    gx, gy = x0 + w * 0.68, y0 + h * 0.6
    c.put(c.mask(lambda p: [p.line([(gx, gy + 2.5), (gx + 3.2 * math.cos(a), gy + 2.5 - 3.6 * math.sin(a))], 0.7) for a in (1.1, 1.57, 2.04)]), (90, 80, 70), 0.9)
    c.put(c.mask(lambda p: p.line([(x0 + 2, y0 + 3), (x1 - 2, y0 + 3.5)], 0.5)), (255, 255, 255), 0.6)


#: Every piece: its frame in its room, and how it is drawn.
def hoist_beam(c, x0, y0, x1, y1, colour, tag):
    """A squared timber: grain along it, a lit arris, checks in its ends."""
    tall = (y1 - y0) > (x1 - x0)
    solid(c, c.mask(box(x0, y0, x1, y1)), colour, ink=(30, 20, 16), ink_width=0.7, light=0.22, shade=0.30, lip=0 if tall else 1.0, foot=0 if tall else 1.0,
          grain=0.22, grain_tag=("hoist", tag), grain_cells=(3.0, 26.0) if tall else (2.0, 14.0), vertical=tall)
    if tall:
        c.put(c.mask(box(x0, y0, x0 + 1.1, y1)), mix(colour, (255, 226, 184), 0.45), 0.8)
        c.put(c.mask(box(x1 - 1.4, y0, x1, y1)), scale(colour, 0.5), 0.8)


def tackle_block(c, x, y, r=9.0):
    """A pulley block: an oval wooden shell strapped in iron, its sheave."""
    ink = (30, 20, 16)
    rod(c, [(x, y - r - 5), (x, y - r + 1)], 2.2, (96, 98, 106), ink=ink, ink_width=0.5)
    shell = c.mask(lambda p: p.ellipse(x, y, r * 0.86, r * 1.14))
    solid(c, shell, (146, 98, 60), ink=ink, ink_width=0.8, light=0.35, shade=0.4, lip=0, foot=0, grain=0.14, grain_tag=("block", x), vertical=True)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * 0.56, r * 0.56)), ink)
    c.put(c.mask(lambda p: p.ellipse(x, y, r * 0.46, r * 0.46)), (150, 154, 162))
    c.put(c.mask(lambda p: p.ellipse(x - 0.5, y - 0.6, r * 0.30, r * 0.30)), (206, 210, 216))
    c.put(c.mask(lambda p: p.ellipse(x, y, r * 0.15, r * 0.15)), ink)
    c.put(c.mask(box(x - 1, y - r * 1.12, x + 1, y - r * 0.6)), (96, 98, 106))
    c.put(c.mask(box(x - 1, y + r * 0.6, x + 1, y + r * 1.12)), (96, 98, 106))


def laid_rope(c, x, y0, y1, w=2.6):
    """A hanging rope whose strands show."""
    ink = (52, 38, 26)
    c.put(c.mask(box(x - w / 2 - 0.5, y0, x + w / 2 + 0.5, y1)), ink)
    m = c.mask(box(x - w / 2, y0, x + w / 2, y1))
    c.put(m, ROPE)
    c.tone(m * np.sin((c.y + (c.x - x) * 1.3) * 2.6), 0.24)
    c.tone(m * np.clip((c.x - x) / (w / 2), 0, 1), -0.3)


def plaza_hoist(c, k):
    """The plaza's cargo hoist: two braced masts strapped in iron under a
    crosshead, a pair of tackle blocks and their falls, and the loading beam
    at the walk. The walk's decks are the room's cells."""
    ink = (30, 20, 16)
    mast = (112, 76, 50)
    beam = (128, 88, 58)
    # The falls hang behind the loading beam, each to its hook.
    for x in (710, 768):
        laid_rope(c, x, 364, 634)
        hook = curve([(x, 632), (x, 639), (x + 4.6, 642), (x + 4.4, 648), (x - 0.6, 650), (x - 4, 646.6)], closed=False)
        rod(c, hook, 2.2, (110, 112, 120), ink=ink, ink_width=0.6)
        solid(c, c.mask(box(x - 2.6, 626, x + 2.6, 633)), (90, 92, 100), ink=ink, ink_width=0.5, light=0.35, shade=0.3, lip=0.5, foot=0)
    # Knee braces, then the masts over them.
    for a, b in (((688, 396), (722, 357)), ((785, 396), (751, 357)), ((688, 500), (720, 545)), ((785, 500), (753, 545))):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        ox, oy = -dy / n * 3.4, dx / n * 3.4
        brace = c.mask(lambda p: p.poly([(a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy), (b[0] - ox, b[1] - oy), (a[0] - ox, a[1] - oy)]))
        solid(c, brace, scale(mast, 0.86), ink=ink, ink_width=0.6, light=0.15, shade=0.3, lip=0.8, foot=0.6)
    for x in (679, 783):
        hoist_beam(c, x, 352, x + 11, PLAZA_FLOOR, mast, x)
        hoist_beam(c, x - 5, 684, x + 16, PLAZA_FLOOR, scale(mast, 0.86), ("foot", x))
        for y in (380, 478, 590, 640):
            solid(c, c.mask(box(x - 1.4, y, x + 12.4, y + 6)), (92, 94, 102), ink=ink, ink_width=0.5, light=0.3, shade=0.35, lip=0.7, foot=0)
            c.put(c.mask(lambda p: [p.ellipse(x + u, y + 3, 0.9, 0.9) for u in (2.4, 8.6)]), (188, 192, 200))
    # The crosshead.
    hoist_beam(c, 664, 343, 809, 357, beam, "head")
    for x in (670, 803):
        c.put(c.mask(lambda p: p.ellipse(x, 350, 1.8, 1.8)), (70, 72, 80))
        c.put(c.mask(lambda p: p.ellipse(x - 0.5, 349.4, 0.8, 0.8)), (190, 194, 202))
    for x in (710, 768):
        tackle_block(c, x, 371)
    # The loading beam: two timbers scarfed and bolted together.
    hoist_beam(c, 486, 544, 914, 572, beam, "walk")
    scarf = [(690, 545), (706, 558), (702, 558), (718, 571)]
    c.put(c.mask(lambda p: p.line(scarf, 0.9)), ink)
    c.put(c.mask(lambda p: p.line([(x + 0.8, y + 0.5) for x, y in scarf], 0.6)), mix(beam, (255, 226, 184), 0.4), 0.7)
    for x in (500, 590, 680, 728, 810, 900):
        solid(c, c.mask(box(x - 4, 543.4, x + 4, 572.6)), (92, 94, 102), ink=ink, ink_width=0.5, light=0.3, shade=0.4, lip=0.8, foot=0.6)
        c.put(c.mask(lambda p: [p.ellipse(x, y, 1.4, 1.4) for y in (550, 566)]), (196, 200, 208))


def plaza_cargo_sling(c, k):
    """Draw the freight sling at its standing surface."""
    c.put(c.mask(box(8, 12, 104, 24)), TIMBER)
    c.put(c.mask(box(8, 12, 104, 16)), mix(PLANK, SAIL, 0.48))
    c.put(c.mask(lambda p: p.poly([(10, 23), (102, 23), (94, 34), (18, 34)])), PLANK_DARK)
    for x in (19, 93):
        c.put(c.mask(lambda p: p.line([(x - 5, 7), (x, 13), (x, 30)], 3)), ROPE)


def gantry_crane(c, k):
    """The crane at the east end of the gantry (walk line y 384): a mast and
    a jib over the gap, its hook down to the water. The gantry itself is
    `port_dock_gantry`."""
    post(c, 800, GANTRY - 140, GANTRY, 8, TIMBER)
    c.put(c.mask(lambda p: p.line([(800, GANTRY - 120), (880, GANTRY - 150)], 5)), TIMBER)
    rope_line(c, [(800, GANTRY - 140), (878, GANTRY - 150)], 1.0)
    rope_line(c, [(876, GANTRY - 148), (876, GANTRY + 210)], 1.0)
    c.put(c.mask(lambda p: p.line([(870, GANTRY + 210), (876, GANTRY + 218), (882, GANTRY + 210)], 2.0)), PAL["iron"])


def dock_gantry(c, k):
    """What holds up the gantry (walk line y 384, x 16..864): thin poles on
    the pier, braces and a rail of rope. Under it, the piles of the west pier."""
    pilings(c, 0, 720)
    xs = (24, 188, 352, 516, 712)
    for a, b in zip(xs, xs[1:]):
        rope_line(c, [(a, 430), (b, 640)], 1.4)
        rope_line(c, [(b, 430), (a, 640)], 1.4)
    c.put(c.mask(box(24, 574, 712, 578)), PLANK_DARK)
    for x in xs:
        thin_pole(c, x, GANTRY + 4, DECK)
    # The end over the gap is on a strut from the last pole.
    c.put(c.mask(lambda p: p.line([(712, 520), (848, GANTRY + 10)], 6)), PLANK_DARK)
    c.put(c.mask(lambda p: p.line([(711, 518), (847, GANTRY + 8)], 2)), PLANK)
    rail = list(range(24, 770, 106))
    for x in rail:
        c.put(c.mask(box(x - 1.4, GANTRY - 24, x + 1.4, GANTRY + 2)), PLANK_DARK)
    for a, b in zip(rail, rail[1:]):
        rope_line(c, sag((a, GANTRY - 22), (b, GANTRY - 22), 5), 1.5)


def east_piles(c, k):
    """The piles of the east pier, on each side of its hatch."""
    pilings(c, 1616, 2560)
    pilings(c, 2624, 2816)


def plaza_gantry(c, k):
    """What holds up the plaza's two high walks (y 480, x 800..1008 and y 448,
    x 1056..1200): thin poles, a brace of rope, and a rope rail on each."""
    rope_line(c, [(808, 520), (1000, 640)], 1.4)
    rope_line(c, [(1000, 520), (808, 640)], 1.4)
    # The second walk's poles stand on the stone stair (y 640 and 512).
    for x, top, foot in ((808, 484, 704), (1000, 484, 704), (1064, 452, 640), (1192, 452, 512)):
        thin_pole(c, x, top, foot)
    for xs, y in (((804, 870, 936, 1002), 480), ((1060, 1128, 1196), 448)):
        for x in xs:
            c.put(c.mask(box(x - 1.4, y - 24, x + 1.4, y + 2)), PLANK_DARK)
        for a, b in zip(xs, xs[1:]):
            rope_line(c, sag((a, y - 22), (b, y - 22), 4), 1.5)


PIECES: Dict[str, Piece] = {
    "port_gantry_crane": Piece((784, 224, 892, 608), gantry_crane),
    # pirate_port_gate_plaza
    "port_harbour_house": Piece((990, 120, 1600, 704), harbour_house),
    "port_freight_booth": Piece((520, 560, 850, 704), freight_booth),
    "port_plaza_hoist": Piece((480, 340, 920, 704), plaza_hoist),
    "port_plaza_cargo_sling": Piece((0, 0, 112, 44), plaza_cargo_sling),
    "port_plaza_gantry": Piece((796, 420, 1204, 704), plaza_gantry),
    "port_lamp_post": Piece((0, 600, 32, 704), lamp_post),
    # pirate_port_waterfront
    "port_harbour_bunting": TL.body((1238, BALCONY - 42, 1592, BALCONY - 10), TL.loop(harbour_bunting), px=3, frames=12, frame_ms=100),
    "port_waterfront_laundry": TL.body((44, GALLERY - 70, 266, GALLERY - 38), TL.loop(laundry), px=3, frames=14, frame_ms=110),
    "port_brig_pennants": TL.body((1518, RIGGING_ROPE, 2162, RIGGING_ROPE + 22), TL.loop(brig_pennants), px=3, frames=12, frame_ms=100),
    "port_brig_flag": TL.body((MAINMAST + 1, 198, MAINMAST + 53, 240), TL.loop(brig_flag, (20, 16, 24)), px=4, frames=14, frame_ms=85),
    "port_waterfront_west": Piece((0, 160, 580, 768), waterfront_west),
    "port_waterfront_middle": Piece((540, 140, 1120, 768), waterfront_middle),
    "port_tavern_front": Piece((1080, 160, 1620, 768), tavern_front),
    "port_chandler_stall": Piece((750, 630, 970, 768), chandler_stall),
    "port_chandlery": Piece((1660, 420, 2020, 768), chandlery),
    "port_net_loft": Piece((2076, 356, 2560, 768), net_loft),
    "port_net_alley_nets": Piece((1944, 456, 2152, 768), net_alley_nets),
    "port_chandler_steps": Piece((392, 548, 664, 740), chandler_steps),
    # pirate_port_tavern
    "port_tavern_step": Piece((0, 0, 72, 24), tavern_step),
    "port_tavern_bottle_case": Piece((698, 88, 992, 345), tavern_bottle_case),
    "port_tavern_counter": Piece((712, 342, 968, 384), tavern_counter),
    "port_tavern_table": Piece((0, 0, 80, 34), tavern_table),
    "port_tavern_stool": Piece.foreground((0, 0, 20, TAVERN_STOOL_FLOOR), tavern_stool, enlarged=1.75,
                             contacts=(("seat", TAVERN_STOOL_SEAT), ("approach", (10, TAVERN_STOOL_FLOOR)))),
    "port_tavern_meal": Piece.foreground((486, 334, 543, 352), tavern_meal, enlarged=1.25),
    "port_tavern_mug": Piece.foreground((0, 0, 16, 16), tavern_mug, enlarged=1.5),
    "port_name_board": Piece((0, 0, 300, 28), name_board),
    "port_well_board": Piece((0, 0, 104, 26), well_board),
    "port_arrivals_board": Piece((0, 0, 340, 304), arrivals_board),
    "port_tavern_chart": Piece((190, 60, 684, 220), lambda c, _: tavern_chart(c)),
    "port_tavern_room": Piece((16, 32, 1008, 384), tavern_room),
    # pirate_port_docks
    "port_warehouse": Piece((828, 440, 1508, 928), warehouse),
    "port_swim_landing": Piece((0, 0, 32, 64), swim_landing),
    "port_dock_gantry": Piece((0, 356, 872, 928), dock_gantry),
    "port_east_piles": Piece((1608, 764, 2816, 928), east_piles),
    "port_brig": Piece((1496, 196, 2640, 772), brig),
    "port_cove_entrance": Piece((2664, 568, 2800, 768), cove_entrance),
    "port_dock_clutter": Piece((0, 0, 120, 40), dock_clutter),
    # The pickup of the port's problem.
    "port_manifest_page": Piece((0, 0, 24, 24), manifest_page, px=4.0, traits=("pickup",)),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]
