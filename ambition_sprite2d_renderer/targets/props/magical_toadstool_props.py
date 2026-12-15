"""Fred Frog and Theo Toad's home in the Magical dimension: the Toadstool
Dell, west of the gate garden, and the house inside its great toadstool.

Drawn in room coordinates (`_district_props`) on the numbers of
`game/ambition_map_assets/ambition_content/generators/magical/make_specs.py`:

- `magical_toadstool_dell` (ground y 640; the pond x 208..592, its water
  from y 648 to its bed at y 720; the lily pads, one-way, at y 650; the two
  stepping toadstools' caps, one-way, at y 560 and 470):
  `dell_toadstool_house`, an earlier toadstool house (the room now draws
  Fred and Theo's stool cottage, `magical_toadstool_house.py`); `dell_pond_banks`, the pond's banks, cattails and reeds
  (the water is the room's); `dell_lily_pad`, a pad to stand on;
  `dell_stool_small`, `dell_stool_tall`, toadstools whose caps are steps;
  `dell_mushrooms`, a ring of little toadstools; `dell_mailbox`, a lily-pad
  mailbox on a post.
- `magical_toadstool_house` (floor y 448; the loft, one-way, at y 296 x
  800..1056, its ladder x 776..808): `toadstool_parlour`, the room inside
  the stool cottage: plaster over stone, the seat's planks overhead, a plank floor,
  arched windows on the stars; `toadstool_door`, the door from inside;
  `toadstool_hearth`, a round stone stove with a kettle; `toadstool_table`,
  a round table set for two; `toadstool_armchair`, Theo's armchair;
  `toadstool_rug`, a lily-pad rug; `toadstool_loft`, the loft's boards and
  its two beds; `toadstool_ladder`, the ladder up; `toadstool_shelf`, a
  shelf of jars and books under the loft.

Animations: ``idle``, 1 frame each. No drop shadows: form shade on a
thing's own faces only.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .magical_square_props import CREAM, GOLD, GOLD_DARK, INK, LILAC, LILAC_DARK, MINT, MINT_DARK, PINK, PINK_DARK, PINK_LIGHT, WOOD, star, rounded_panel

FLOOR = 640
HOUSE_X = 1000
POND = (208, 592)
POND_WATER, POND_BED = 648, 720
STOOL_SMALL_X, STOOL_SMALL_TOP = 1420, 560
STOOL_TALL_X, STOOL_TALL_TOP = 1600, 470
MAILBOX_X = 1250
FLOOR_IN = 448
ROOM_W = 1088
DOOR_IN_X = 120
LOFT = (800, 1056, 296)
LADDER_X = 792

CAP = (222, 78, 96)
CAP_DARK = (176, 50, 78)
CAP_LIGHT = (246, 128, 132)
SPOT = (255, 240, 222)
STALK = (250, 232, 206)
STALK_DARK = (222, 196, 170)
GILL = (232, 186, 196)
GILL_DARK = (196, 140, 160)
WOOD_DARK = scale(WOOD, 0.75)
WOOD_LIGHT = mix(WOOD, CREAM, 0.35)
WATER_LINE = (150, 204, 236)
PAD = (110, 190, 120)
PAD_DARK = (70, 150, 96)
REED = (120, 170, 96)
# The stool cottage's own colours (`magical_toadstool_house.py`).
PLASTER = (240, 226, 204)
PLASTER_DARK = (214, 196, 172)
STONE = (168, 156, 140)
STONE_LIGHT = (196, 186, 168)
STONE_DARK = (120, 108, 96)
SEAT = (185, 129, 77)
SEAT_DARK = (142, 90, 56)
BEAM = (142, 90, 56)
BEAM_DARK = (104, 64, 40)
FRAME = (64, 93, 107)
EDGE = mix(INK, CAP_DARK, 0.3)
PAL = {"stone": LILAC, "stone_light": CREAM, "dark": INK, "lamp": GOLD}


def round_window(c, x, y, r, lit=True, stars=False):
    """A round window: a wooden frame, a cross of mullions, warm or starry glass."""
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 5)), WOOD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 3)), WOOD)
    glass = c.mask(lambda p: p.ellipse(x, y, r))
    if stars:
        c.paint(glass, c.ramp([(y - r, (52, 40, 96)), (y + r, (110, 86, 170))]))
        for dx, dy, s in ((-0.4, -0.3, 3.2), (0.35, -0.1, 2.4), (-0.05, 0.4, 2.0)):
            star(c, x + dx * r, y + dy * r, s, GOLD, 0.5)
    else:
        c.paint(glass, c.ramp([(y - r, (255, 226, 150)), (y + r, (240, 168, 92))]))
        c.put(glass * c.mask(lambda p: p.ellipse(x - r * 0.35, y - r * 0.35, r * 0.35, r * 0.22)), (255, 248, 214), 0.6)
    c.put(glass * c.mask(lambda p: (p.line([(x - r, y), (x + r, y)], 2.6), p.line([(x, y - r), (x, y + r)], 2.6))), WOOD_DARK)


def round_door(c, x, foot, w=64, h=104, colour=CAP):
    """A round-topped plank door standing on `foot`, a gold knob, a little
    round window, and a frog-shaped knocker."""
    x0, x1 = x - w / 2, x + w / 2
    c.put(c.mask(lambda p: p.arch(x0 - 7, foot - h - 7, x1 + 7, foot)), mix(STALK_DARK, INK, 0.25))
    c.put(c.mask(lambda p: p.arch(x0 - 4, foot - h - 4, x1 + 4, foot)), LILAC_DARK)
    door = c.mask(lambda p: p.arch(x0, foot - h, x1, foot))
    c.paint(door, c.ramp([(foot - h, mix(colour, CREAM, 0.12)), (foot, scale(colour, 0.82))]))
    c.put(door * c.mask(lambda p: [p.line([(xx, foot - h), (xx, foot)], 1.4) for xx in (x - w / 6, x + w / 6)]), scale(colour, 0.66))
    for yy in (foot - h * 0.62, foot - h * 0.2):
        c.put(c.mask(box(x0 + 3, yy, x1 - 3, yy + 4)), GOLD_DARK)
        c.put(c.mask(box(x0 + 3, yy, x1 - 3, yy + 1.6)), GOLD)
    round_window(c, x, foot - h * 0.72, 9)
    c.put(c.mask(lambda p: p.ellipse(x + w * 0.32, foot - h * 0.42, 4.2)), GOLD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x + w * 0.32 - 1, foot - h * 0.42 - 1, 2.4)), GOLD)
    # The knocker: a little gold frog, its legs folded round the ring.
    kx, ky = x - w * 0.18, foot - h * 0.42
    c.put(c.mask(lambda p: p.ring(kx, ky + 6, 5, 1.6)), GOLD_DARK)
    c.put(c.mask(lambda p: p.ellipse(kx, ky, 6, 4.4)), GOLD_DARK)
    c.put(c.mask(lambda p: [p.ellipse(kx + dx, ky - 3.4, 2.2) for dx in (-3, 3)]), GOLD)
    c.put(c.mask(lambda p: [p.ellipse(kx + dx, ky - 3.6, 0.8) for dx in (-3, 3)]), INK)


def cap_shape(cx, rim_y, half_w, height, wave=0.0, n=40):
    """The outline of a toadstool's cap: a dome over a softly scalloped rim."""
    top = []
    for i in range(n + 1):
        a = math.pi * i / n
        top.append((cx - half_w * math.cos(a), rim_y - height * math.sin(a) ** 0.85))
    rim = []
    for i in range(n + 1):
        t = i / n
        x = cx + half_w - 2 * half_w * t
        rim.append((x, rim_y + wave * (0.5 + 0.5 * math.cos(t * math.tau * 5))))
    return top + rim


def toadstool(c, cx, foot, stalk_w, stalk_h, cap_w, cap_h, seed, behind_cap=None):
    """A whole toadstool: stalk, gills under the cap, the spotted cap."""
    rim = foot - stalk_h
    flare = stalk_w * 0.16
    stalk = [(cx - stalk_w / 2 - flare, foot), (cx - stalk_w / 2, foot - stalk_h * 0.25),
             (cx - stalk_w / 2 * 0.92, rim + 4), (cx + stalk_w / 2 * 0.92, rim + 4),
             (cx + stalk_w / 2, foot - stalk_h * 0.25), (cx + stalk_w / 2 + flare, foot)]
    c.put(c.mask(lambda p: p.poly(stalk)), mix(STALK_DARK, INK, 0.25))
    inner = [(x + (cx - x) * 0.035, y + (2 if y > rim + 10 else 3)) for x, y in stalk]
    body = c.mask(lambda p: p.poly(inner))
    shade = np.clip(np.abs(c.x - cx) / (stalk_w / 2 + flare), 0, 1)[:, :, None]
    c.paint(body, np.asarray(STALK, np.float32) * (1 - shade ** 2 * 0.35) + np.asarray(STALK_DARK, np.float32) * (shade ** 2 * 0.35))
    # The shade the cap casts on its own stalk: the gills' dark band.
    c.put(body * c.mask(box(cx - stalk_w, rim, cx + stalk_w, rim + max(8, stalk_h * 0.07))), STALK_DARK, 0.85)
    rng = c.rand("stool", seed)
    flecks = [(cx + rng.uniform(-0.38, 0.38) * stalk_w, rng.uniform(rim + 20, foot - 12), rng.uniform(1.4, 3.2)) for _ in range(int(stalk_h / 9))]
    c.put(body * c.mask(lambda p: [p.ellipse(x, y, r, r * 0.6) for x, y, r in flecks]), STALK_DARK, 0.55)
    # Gills: the underside of the cap seen just under its rim.
    gills = c.mask(lambda p: p.ellipse(cx, rim + 2, cap_w / 2 * 0.95, cap_h * 0.13))
    c.put(gills, GILL)
    c.put(gills * c.mask(lambda p: [p.line([(cx, rim - 4), (cx + cap_w / 2 * math.cos(a), rim + cap_h * 0.13 * math.sin(a) + 2)], 1.3)
                                    for a in [math.pi * (i + 0.5) / 22 for i in range(22)]]), GILL_DARK, 0.8)
    if behind_cap:
        behind_cap(rim)
    outline = cap_shape(cx, rim, cap_w / 2, cap_h, wave=cap_h * 0.035)
    c.put(c.mask(lambda p: p.poly(outline)), CAP_DARK)
    inside = cap_shape(cx, rim - 3, cap_w / 2 - 4, cap_h - 4, wave=cap_h * 0.03)
    cap = c.mask(lambda p: p.poly(inside))
    c.paint(cap, c.ramp([(rim - cap_h, CAP_LIGHT), (rim - cap_h * 0.45, CAP), (rim, scale(CAP, 0.86))]))
    c.light(cap * c.mask(lambda p: p.ellipse(cx - cap_w * 0.16, rim - cap_h * 0.72, cap_w * 0.22, cap_h * 0.18), blur=6), (255, 220, 220), 0.35)
    # Spots spread over the whole dome, none on another: smaller toward the
    # rim, where the dome turns away.
    spots = []
    for _ in range(400):
        if len(spots) >= int(cap_w / 40):
            break
        u = rng.uniform(-0.86, 0.86)
        height = cap_h * math.sqrt(max(0.0, 1 - u * u)) ** 0.85
        v = rng.uniform(0.18, 0.86)
        x, y = cx + u * cap_w / 2, rim - height * v
        r = cap_w * (0.03 + 0.045 * (1 - abs(u)) * v)
        if all(math.hypot(x - sx, y - sy) > (r + sr) * 1.25 for sx, sy, sr in spots):
            spots.append((x, y, r))
    c.put(cap * c.mask(lambda p: [p.ellipse(x, y, r, r * 0.78) for x, y, r in spots]), SPOT)
    c.put(cap * c.mask(lambda p: [p.ellipse(x - r * 0.25, y - r * 0.3, r * 0.4, r * 0.25) for x, y, r in spots]), (255, 255, 248), 0.8)
    c.put(c.mask(lambda p: p.line(outline[: len(outline) // 2 + 1], 2.4)), EDGE, 0.7)
    return rim


#: The house's toadstool: a squat stalk under a broad cap, the whole of it
#: inside the play camera's view (a stalk 300 tall put the cap above it, so
#: the house read as a beige tower). Its cap's top, flat enough to stand on,
#: is at `FLOOR - HOUSE_CAP_TOP`.
HOUSE_STALK = (250, 150)
HOUSE_CAP = (560, 150)
HOUSE_CAP_TOP = HOUSE_STALK[1] + HOUSE_CAP[1]


def house(c, _k):
    x, f = HOUSE_X, FLOOR
    rim = toadstool(c, x, f, *HOUSE_STALK, *HOUSE_CAP, "house", behind_cap=lambda rim: chimney(c, x + 150, rim))
    house_front(c, x, f, rim)


def chimney(c, cx, rim):
    """The crooked chimney through the cap (drawn behind it, so the cap
    covers its foot), a curl of smoke from it."""
    top = rim - HOUSE_CAP[1] - 50
    chimney = [(cx - 16, rim - 60), (cx - 12, top + 6), (cx + 14, top + 10), (cx + 18, rim - 54)]
    c.put(c.mask(lambda p: p.poly(chimney)), mix(LILAC_DARK, INK, 0.3))
    c.put(c.mask(lambda p: p.poly([(cx - 12, rim - 64), (cx - 9, top + 10), (cx + 11, top + 13), (cx + 14, rim - 58)])), LILAC)
    for yy in range(int(top + 24), int(rim - 66), 18):
        c.put(c.mask(lambda p: p.line([(cx - 11, yy), (cx + 13, yy + 2)], 1.2)), LILAC_DARK)
    c.put(c.mask(lambda p: p.rect(cx - 19, top, cx + 21, top + 10)), mix(LILAC_DARK, INK, 0.3))
    c.put(c.mask(lambda p: [p.ellipse(cx + dx, top - 10 - dy, r) for dx, dy, r in ((2, 0, 7), (10, 12, 9), (4, 26, 11))]), CREAM, 0.75)


def house_front(c, x, f, rim):
    """The door and the lantern on the stalk; the round windows, with their
    flower boxes, in the cap (the loft is up there)."""
    round_door(c, x, f)
    # A step and a path of flat stones to the door.
    rounded_panel(c, x - 46, f - 8, x + 46, f, LILAC, LILAC_DARK, 3, 1.6)
    for wx, wy, r in ((x - 130, rim - 52, 22), (x + 10, rim - 88, 20), (x + 140, rim - 48, 20)):
        round_window(c, wx, wy, r)
        # A flower box under it, star flowers in it.
        rounded_panel(c, wx - 30, wy + r + 2, wx + 30, wy + r + 14, WOOD, WOOD_DARK, 3, 1.4)
        for i, xx in enumerate(range(int(wx - 24), int(wx + 26), 11)):
            star(c, xx, wy + r - 3 - (i % 2) * 4, 4.6, (GOLD, PINK_LIGHT, CREAM)[i % 3], 0.5)
    # A lantern by the door on a curled bracket.
    lx, ly = x + 52, f - 112
    c.put(c.mask(lambda p: p.line([(x + 34, ly - 14), (lx, ly - 14), (lx, ly - 8)], 2.2)), INK)
    rounded_panel(c, lx - 7, ly - 8, lx + 7, ly + 10, GOLD, GOLD_DARK, 3, 1.4)
    c.put(c.mask(lambda p: p.ellipse(lx, ly + 1, 3.6, 5)), (255, 246, 200))


def pond_banks(c, _k):
    x0, x1 = POND
    f, w, bed = FLOOR, POND_WATER, POND_BED
    # The banks: the turf turning down into the water, stones at its edge.
    for side in (-1, 1):
        ex = x0 if side < 0 else x1
        bank = [(ex - side * 26, f), (ex, f + 4), (ex + side * 8, w + 12), (ex + side * 18, bed), (ex - side * 26, bed)]
        c.put(c.mask(lambda p: p.poly(bank)), mix(MINT_DARK, INK, 0.2))
        c.put(c.mask(lambda p: p.poly([(ex - side * 26, f), (ex, f + 3), (ex + side * 4, f + 10), (ex - side * 26, f + 8)])), MINT)
        c.put(c.mask(lambda p: [p.ellipse(ex + side * dx, w + dy, r, r * 0.7) for dx, dy, r in ((2, 4, 7), (10, 18, 6), (-6, 26, 8))]), LILAC_DARK)
        c.put(c.mask(lambda p: [p.ellipse(ex + side * dx - 1, w + dy - 2, r * 0.5, r * 0.3) for dx, dy, r in ((2, 4, 7), (10, 18, 6), (-6, 26, 8))]), LILAC)
    # The pond's bed, dark under the water.
    c.put(c.mask(box(x0 + 6, bed - 10, x1 - 6, bed)), mix(MINT_DARK, INK, 0.45))
    # Cattails and reeds at each end, standing in the shallows.
    rng = c.rand("reeds")
    for ex, side in ((x0 + 14, 1), (x1 - 14, -1)):
        for i in range(7):
            rx = ex + side * (i * 7 + rng.uniform(-2, 2))
            top = f - rng.uniform(40, 86)
            bend = rng.uniform(-6, 6)
            c.put(c.mask(lambda p: p.line([(rx, w + 18), (rx + bend * 0.4, f - 10), (rx + bend, top)], 2.2)), REED)
            if i % 2 == 0:
                c.put(c.mask(lambda p: p.ellipse(rx + bend, top + 10, 3.4, 10)), WOOD_DARK)
                c.put(c.mask(lambda p: p.ellipse(rx + bend - 1, top + 7, 1.4, 5)), WOOD, 0.8)
            else:
                c.put(c.mask(lambda p: p.line([(rx, f - 6), (rx - side * 14, top + 22)], 1.6)), mix(REED, MINT, 0.4))
    # The water's line, a highlight on the room's water.
    c.put(c.mask(lambda p: [p.line([(x, w + 1), (x + 18, w + 1)], 1.4) for x in range(x0 + 30, x1 - 40, 46)]), WATER_LINE, 0.8)


def lily_pad(c, _k):
    """A lily pad you can stand on: its top at y 4 of its 64 x 16 frame."""
    pad = c.mask(lambda p: p.ellipse(32, 9, 30, 7))
    c.put(pad, PAD_DARK)
    c.put(pad * c.mask(lambda p: p.ellipse(32, 7, 29, 5.6)), PAD)
    # The notch, and its veins.
    c.put(pad * c.mask(lambda p: p.poly([(32, 8), (47, 2), (53, 4)])), PAD_DARK)
    c.put(pad * c.mask(lambda p: [p.line([(32, 8), (32 + 26 * math.cos(a), 8 + 6 * math.sin(a))], 0.9) for a in (2.4, 2.9, 3.4, 3.9, 4.4)]), PAD_DARK, 0.7)
    c.put(c.mask(lambda p: p.ellipse(22, 6, 7, 1.6)), mix(PAD, CREAM, 0.45), 0.8)


def stool_small(c, _k):
    """A toadstool whose flat-topped cap is a step: its top at y 6."""
    toadstool_step(c, 60, 150, 26, 110, 44)


def stool_tall(c, _k):
    """A taller step-toadstool: its cap's top at y 6."""
    toadstool_step(c, 70, 240, 32, 130, 52)


def toadstool_step(c, cx, foot, stalk_w, cap_w, cap_h):
    top = 6
    rim = top + cap_h
    stalk = [(cx - stalk_w / 2 - 6, foot), (cx - stalk_w / 2, rim), (cx + stalk_w / 2, rim), (cx + stalk_w / 2 + 6, foot)]
    c.put(c.mask(lambda p: p.poly(stalk)), mix(STALK_DARK, INK, 0.25))
    body = c.mask(lambda p: p.poly([(x + (cx - x) * 0.08, y) for x, y in stalk]))
    c.put(body, STALK)
    c.put(body * c.mask(box(cx - stalk_w, rim, cx + stalk_w, rim + 8)), STALK_DARK)
    c.put(c.mask(lambda p: p.ellipse(cx, rim, cap_w / 2 * 0.9, 6)), GILL)
    # The cap: a low dome cut flat on top, the flat its walk.
    half = cap_w / 2
    pts = [(cx - half, rim), (cx - half * 0.86, rim - cap_h * 0.55), (cx - half * 0.55, top), (cx + half * 0.55, top),
           (cx + half * 0.86, rim - cap_h * 0.55), (cx + half, rim)]
    c.put(c.mask(lambda p: p.poly(pts)), CAP_DARK)
    cap = c.mask(lambda p: p.poly([(x + (cx - x) * 0.04, y + 2.5) for x, y in pts]))
    c.paint(cap, c.ramp([(top, CAP_LIGHT), (rim, scale(CAP, 0.86))]))
    c.put(c.mask(box(cx - half * 0.55, top, cx + half * 0.55, top + 3)), mix(CAP_LIGHT, CREAM, 0.4))
    rng = c.rand("step", cap_w)
    spots = [(cx + rng.uniform(-0.7, 0.7) * half, rng.uniform(top + 10, rim - 8), rng.uniform(4, 7)) for _ in range(6)]
    c.put(cap * c.mask(lambda p: [p.ellipse(x, y, r, r * 0.75) for x, y, r in spots]), SPOT)


def mushrooms(c, _k):
    """A fairy ring of little toadstools on the grass."""
    rng = c.rand("ring")
    for i in range(9):
        x = 20 + i * 26 + rng.uniform(-6, 6)
        h = rng.uniform(16, 34)
        w = rng.uniform(16, 26)
        f = 60
        c.put(c.mask(lambda p: p.rect(x - 3, f - h, x + 3, f)), STALK_DARK)
        c.put(c.mask(lambda p: p.rect(x - 2, f - h, x + 2, f)), STALK)
        cap = c.mask(lambda p: p.ellipse(x, f - h, w / 2, w * 0.32))
        c.put(cap * c.mask(box(x - w, f - h - w, x + w, f - h + 1)), (CAP, PINK_DARK, LILAC_DARK)[i % 3])
        c.put(c.mask(lambda p: [p.ellipse(x + dx, f - h - w * 0.15, 1.8) for dx in (-w * 0.2, w * 0.15)]), SPOT)


def mailbox(c, _k):
    """A lily-pad mailbox on a post, its little flag up."""
    x, f = 30, 120
    c.put(c.mask(box(x - 3, f - 70, x + 3, f)), WOOD_DARK)
    c.put(c.mask(box(x - 2, f - 70, x + 1, f)), WOOD)
    rounded_panel(c, x - 22, f - 98, x + 22, f - 68, PAD, PAD_DARK, 10, 2.4)
    c.put(c.mask(lambda p: p.ellipse(x - 8, f - 88, 8, 4)), mix(PAD, CREAM, 0.45), 0.7)
    c.put(c.mask(box(x + 22, f - 104, x + 25, f - 82)), INK)
    c.put(c.mask(lambda p: p.poly([(x + 25, f - 104), (x + 36, f - 100), (x + 25, f - 96)])), CAP)


# --- inside ------------------------------------------------------------------


def parlour(c, _k):
    """The room inside the stool cottage (`magical_toadstool_house.py`):
    plaster over a course of stone, the stool seat's planks for a ceiling,
    oak posts and beams, arched windows on the night."""
    w, f = ROOM_W, FLOOR_IN
    wall = c.mask(box(0, 0, w, f))
    shade = (np.abs(c.x - w / 2) / (w / 2))[:, :, None]
    c.paint(wall, np.asarray(PLASTER, np.float32) * (1 - shade ** 3 * 0.35) + np.asarray(PLASTER_DARK, np.float32) * (shade ** 3 * 0.35))
    rng = c.rand("plaster")
    flecks = [(rng.uniform(40, w - 40), rng.uniform(150, f - 90), rng.uniform(1.4, 3.0)) for _ in range(70)]
    c.put(c.mask(lambda p: [p.ellipse(x, y, r, r * 0.6) for x, y, r in flecks]), PLASTER_DARK, 0.45)
    # A course of stone at the foot of the wall, as outside.
    course = f - 84
    c.put(c.mask(box(0, course, w, f)), STONE)
    rows = ((course, course + 28), (course + 28, course + 56), (course + 56, f))
    for n, (y0, y1) in enumerate(rows):
        x = -((n * 37) % 70)
        while x < w:
            sw = rng.uniform(52, 84)
            c.put(c.mask(lambda p: p.rect(x + 2, y0 + 2, x + sw - 2, y1 - 2)), mix(STONE, STONE_LIGHT, rng.uniform(0.1, 0.6)))
            x += sw
    c.put(c.mask(lambda p: [p.rect(0, y, w, y + 2) for y in (course, course + 28, course + 56)]), STONE_DARK)
    # The ceiling: the underside of the stool's seat, planks across.
    c.put(c.mask(box(0, 0, w, 120)), SEAT)
    c.put(c.mask(lambda p: [p.rect(0, y, w, y + 2) for y in range(14, 120, 24)]), SEAT_DARK)
    c.put(c.mask(lambda p: [p.rect(x, (x // 61 % 4) * 24 + 14, x + 2, (x // 61 % 4) * 24 + 38) for x in range(40, w, 122)]), SEAT_DARK)
    c.put(c.mask(box(0, 112, w, 132)), BEAM)
    c.put(c.mask(box(0, 112, w, 116)), mix(BEAM, CREAM, 0.3))
    c.put(c.mask(box(0, 128, w, 132)), BEAM_DARK)
    # Oak posts holding the beam, and their knee braces.
    for x in (24, 470, 1064):
        c.put(c.mask(box(x - 12, 132, x + 12, course)), BEAM)
        c.put(c.mask(box(x + 6, 132, x + 12, course)), BEAM_DARK)
        for side in (-1, 1):
            if 0 < x + side * 60 < w:
                c.put(c.mask(lambda p: p.line([(x + side * 10, 190), (x + side * 58, 134)], 9)), BEAM)
    # Arched windows on the night, framed like the cottage's door.
    for cx, top in ((410, 186), (660, 186)):
        arch = c.mask(lambda p: [p.rect(cx - 38, top + 38, cx + 38, top + 128), p.ellipse(cx, top + 38, 38, 38)])
        c.put(arch, FRAME)
        pane = c.mask(lambda p: [p.rect(cx - 30, top + 38, cx + 30, top + 120), p.ellipse(cx, top + 38, 30, 30)])
        c.paint(pane, c.ramp([(top, (52, 46, 96)), (top + 120, (96, 82, 150))]))
        for sx, sy in ((cx - 12, top + 30), (cx + 14, top + 62), (cx - 4, top + 92)):
            star(c, sx, sy, 4, GOLD, 0.0)
        c.put(c.mask(lambda p: [p.rect(cx - 2, top + 8, cx + 2, top + 120), p.rect(cx - 30, top + 70, cx + 30, top + 74)]), FRAME)
        c.put(c.mask(box(cx - 46, top + 126, cx + 46, top + 136)), SEAT)
    # A garland of paper stars along the beam.
    pts = [(80 + i * 60, 138 + 18 * math.sin(i / 15 * math.pi)) for i in range(16)]
    c.put(c.mask(lambda p: p.line(pts, 1.2)), INK, 0.6)
    for i, (x, y) in enumerate(pts[1:-1]):
        star(c, x, y + 8, 6, (GOLD, PINK_LIGHT, MINT)[i % 3], 0.5)
    # The plank floor, under the floor line.
    c.put(c.mask(box(0, f, w, f + 128)), WOOD)
    c.put(c.mask(lambda p: [p.rect(0, y, w, y + 2) for y in range(f + 18, f + 128, 22)]), WOOD_DARK)
    c.put(c.mask(lambda p: [p.rect(x, f + (x // 37 % 5) * 22, x + 2, f + (x // 37 % 5) * 22 + 22) for x in range(30, w, 74)]), WOOD_DARK)
    c.put(c.mask(box(0, f, w, f + 3)), WOOD_LIGHT)


def door_in(c, _k):
    round_door(c, DOOR_IN_X, FLOOR_IN, colour=FRAME)


def hearth(c, _k):
    """A round stone stove on the left wall, its fire behind a little door,
    a kettle on top, its pipe up into the cap."""
    x, f = 300, FLOOR_IN
    c.put(c.mask(lambda p: p.rect(x - 8, 120, x + 8, f - 120)), INK)
    c.put(c.mask(lambda p: p.rect(x - 5, 120, x + 3, f - 120)), mix(LILAC_DARK, INK, 0.3))
    body = c.mask(lambda p: (p.ellipse(x, f - 62, 54, 58), p.rect(x - 50, f - 62, x + 50, f)))
    c.put(body, mix(LILAC_DARK, INK, 0.35))
    c.put(c.mask(lambda p: (p.ellipse(x, f - 62, 50, 54), p.rect(x - 46, f - 62, x + 46, f - 3))), LILAC)
    stones = [(x + dx, f - 62 + dy) for dx in (-30, 0, 30) for dy in (-34, -6, 24)]
    c.put(c.mask(lambda p: [p.ellipse(sx, sy, 12, 9) for sx, sy in stones]), LILAC_DARK, 0.5)
    fire = c.mask(lambda p: p.arch(x - 22, f - 64, x + 22, f - 12))
    c.put(fire, (60, 30, 50))
    c.put(fire * c.mask(lambda p: p.poly([(x - 16, f - 12), (x - 8, f - 40), (x, f - 22), (x + 7, f - 46), (x + 16, f - 12)])), (255, 150, 70))
    c.put(fire * c.mask(lambda p: p.poly([(x - 9, f - 12), (x - 3, f - 28), (x + 4, f - 18), (x + 9, f - 12)])), (255, 220, 120))
    # The kettle.
    rounded_panel(c, x - 22, f - 150, x + 22, f - 118, PINK_DARK, INK, 10, 2)
    c.put(c.mask(lambda p: p.line([(x + 20, f - 136), (x + 34, f - 146)], 4)), PINK_DARK)
    c.put(c.mask(lambda p: p.ring(x, f - 156, 10, 2.4)), INK)
    c.put(c.mask(lambda p: p.ellipse(x - 8, f - 140, 5, 3)), PINK_LIGHT, 0.7)
    c.put(c.mask(box(x - 40, f - 120, x + 40, f - 114)), mix(LILAC_DARK, INK, 0.3))


def table(c, _k):
    """A round table set for two: two mugs, a teapot, a plate of flies-shaped biscuits."""
    x, f = 560, FLOOR_IN
    c.put(c.mask(lambda p: p.rect(x - 6, f - 52, x + 6, f)), WOOD_DARK)
    c.put(c.mask(lambda p: p.poly([(x - 30, f), (x, f - 14), (x + 30, f)])), WOOD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x, f - 56, 70, 9)), WOOD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x, f - 58, 68, 7)), WOOD)
    c.put(c.mask(lambda p: p.ellipse(x - 20, f - 60, 30, 3)), WOOD_LIGHT, 0.7)
    for mx, col in ((x - 44, MINT_DARK), (x + 40, PINK_DARK)):
        rounded_panel(c, mx - 8, f - 78, mx + 8, f - 60, col, INK, 3, 1.4)
        c.put(c.mask(lambda p: p.ring(mx + 10, f - 70, 4, 1.6)), col)
    rounded_panel(c, x - 16, f - 92, x + 16, f - 60, LILAC, LILAC_DARK, 12, 1.8)
    c.put(c.mask(lambda p: p.line([(x + 14, f - 76), (x + 26, f - 86)], 3)), LILAC)
    c.put(c.mask(lambda p: p.ellipse(x, f - 94, 6, 3)), LILAC_DARK)
    c.put(c.mask(lambda p: p.ellipse(x - 6, f - 82, 4, 2.4)), CREAM, 0.6)


def armchair(c, _k):
    """Theo's armchair: deep and green, a lily-pad cushion, a book on its arm."""
    x, f = 700, FLOOR_IN
    rounded_panel(c, x - 54, f - 110, x + 54, f - 20, mix(MINT_DARK, INK, 0.2), INK, 22, 2.4)
    rounded_panel(c, x - 46, f - 102, x + 46, f - 40, MINT_DARK, mix(MINT_DARK, INK, 0.3), 18, 1.6)
    for side in (-1, 1):
        rounded_panel(c, x + side * 46 - 16, f - 66, x + side * 46 + 16, f - 20, MINT_DARK, INK, 12, 2)
    rounded_panel(c, x - 34, f - 50, x + 34, f - 26, MINT, MINT_DARK, 10, 1.6)
    c.put(c.mask(lambda p: p.ellipse(x, f - 40, 24, 7)), PAD, 0.9)
    for dx in (-40, 40):
        c.put(c.mask(lambda p: p.rect(x + dx - 4, f - 20, x + dx + 4, f)), WOOD_DARK)
    rounded_panel(c, x + 34, f - 76, x + 60, f - 66, CAP, INK, 2, 1.2)
    c.put(c.mask(box(x + 37, f - 74, x + 57, f - 72)), CREAM)


def rug(c, _k):
    """A round rag rug, a lily pad's green with a pink flower in its middle."""
    x, f = 520, FLOOR_IN + 8
    c.put(c.mask(lambda p: p.ellipse(x, f, 150, 10)), PAD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x, f - 1, 146, 8)), PAD)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, f - 1, 14, 3.4) for dx in (-90, -45, 45, 90)]), mix(PAD, CREAM, 0.3), 0.7)
    star(c, x, f - 1, 9, PINK, 0.4)


def loft(c, _k):
    """The loft's boards on two brackets, and two little beds: Fred's under a
    lily-pad quilt, Theo's under a mossy one."""
    x0, x1, y = LOFT
    c.put(c.mask(box(x0, y, x1, y + 14)), WOOD_DARK)
    c.put(c.mask(box(x0, y, x1, y + 9)), WOOD)
    c.put(c.mask(box(x0, y, x1, y + 2)), WOOD_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, y + 2, x + 1.4, y + 9) for x in range(x0 + 24, x1, 32)]), WOOD_DARK)
    for bx in (x0 + 40, x1 - 40):
        c.put(c.mask(lambda p: p.poly([(bx - 4, y + 14), (bx + 4, y + 14), (bx + 4, y + 60), (bx - 30 if bx < (x0 + x1) / 2 else bx + 30, y + 14)])), WOOD_DARK)
    # The beds: a frame, a pillow, a quilt.
    for bx, quilt, quilt_dark in ((x0 + 70, PAD, PAD_DARK), (x0 + 180, (140, 160, 96), (100, 120, 70))):
        rounded_panel(c, bx - 46, y - 30, bx + 46, y, WOOD, WOOD_DARK, 4, 2)
        rounded_panel(c, bx - 50, y - 46, bx - 38, y, WOOD_DARK, INK, 4, 1.4)
        rounded_panel(c, bx - 38, y - 40, bx - 16, y - 28, CREAM, mix(CREAM, INK, 0.3), 6, 1.2)
        rounded_panel(c, bx - 20, y - 38, bx + 44, y - 22, quilt, quilt_dark, 6, 1.6)
        c.put(c.mask(lambda p: [p.line([(xx, y - 37), (xx, y - 23)], 1.0) for xx in range(int(bx - 8), int(bx + 40), 12)]), quilt_dark, 0.7)
    round_window(c, x1 - 50, y - 70, 18, stars=True)


def ladder(c, _k):
    """The ladder up to the loft (climbable x 776..808)."""
    x, top, f = LADDER_X, LOFT[2] - 10, FLOOR_IN
    for rail in (x - 14, x + 14):
        c.put(c.mask(box(rail - 3, top, rail + 3, f)), WOOD_DARK)
        c.put(c.mask(box(rail - 2, top, rail + 1, f)), WOOD)
    c.put(c.mask(lambda p: [p.rect(x - 12, yy, x + 12, yy + 4) for yy in range(int(top + 14), int(f), 22)]), WOOD)
    c.put(c.mask(lambda p: [p.rect(x - 12, yy + 3, x + 12, yy + 4) for yy in range(int(top + 14), int(f), 22)]), WOOD_DARK)


def shelf(c, _k):
    """A shelf under the loft: jars of fireflies, books, a frog figurine."""
    x0, x1, f = 880, 1040, FLOOR_IN
    for y in (f - 120, f - 64):
        c.put(c.mask(box(x0, y, x1, y + 8)), WOOD_DARK)
        c.put(c.mask(box(x0, y, x1, y + 5)), WOOD)
    c.put(c.mask(box(x0, f - 130, x0 + 6, f)), WOOD_DARK)
    c.put(c.mask(box(x1 - 6, f - 130, x1, f)), WOOD_DARK)
    for i, jx in enumerate((x0 + 22, x0 + 50)):
        rounded_panel(c, jx - 10, f - 150, jx + 10, f - 120, mix(GLASS_JAR, CREAM, 0.3), INK, 5, 1.2)
        c.put(c.mask(lambda p: [p.ellipse(jx + dx, f - 136 + dy, 1.6) for dx, dy in ((-4, -4), (3, 2), (-1, 6))]), (255, 240, 140))
        c.put(c.mask(box(jx - 8, f - 154, jx + 8, f - 148)), WOOD_DARK)
    books = [(x0 + 80, 12, 34, CAP), (x0 + 94, 10, 30, MINT_DARK), (x0 + 106, 13, 36, LILAC_DARK), (x0 + 121, 9, 28, GOLD_DARK)]
    for bx, bw, bh, col in books:
        rounded_panel(c, bx, f - 120 - bh, bx + bw, f - 120, col, INK, 1.5, 1.0)
    # A little frog figurine and a clay pot on the lower shelf.
    fx = x0 + 34
    c.put(c.mask(lambda p: p.ellipse(fx, f - 76, 12, 9)), PAD)
    c.put(c.mask(lambda p: [p.ellipse(fx + dx, f - 85, 4) for dx in (-5, 5)]), PAD)
    c.put(c.mask(lambda p: [p.ellipse(fx + dx, f - 85, 1.5) for dx in (-5, 5)]), INK)
    rounded_panel(c, x0 + 100, f - 98, x0 + 130, f - 64, mix(WOOD, CAP, 0.35), INK, 10, 1.4)


GLASS_JAR = (190, 220, 236)


PIECES: Dict[str, Piece] = {
    "dell_toadstool_house": Piece((HOUSE_X - 300, FLOOR - HOUSE_CAP_TOP - 110, HOUSE_X + 300, FLOOR), house),
    "dell_pond_banks": Piece((POND[0] - 30, FLOOR - 92, POND[1] + 30, POND_BED), pond_banks),
    "dell_lily_pad": Piece((0, 0, 64, 16), lily_pad),
    "dell_stool_small": Piece((0, 0, 120, 150), stool_small),
    "dell_stool_tall": Piece((0, 0, 140, 240), stool_tall),
    "dell_mushrooms": Piece((0, 0, 250, 60), mushrooms),
    "dell_mailbox": Piece((0, 0, 60, 120), mailbox),
    "toadstool_parlour": Piece((0, 0, ROOM_W, FLOOR_IN + 128), parlour, px=1.5),
    "toadstool_door": Piece((DOOR_IN_X - 40, FLOOR_IN - 115, DOOR_IN_X + 40, FLOOR_IN), door_in),
    "toadstool_hearth": Piece((236, 112, 364, FLOOR_IN), hearth),
    "toadstool_table": Piece((486, FLOOR_IN - 100, 634, FLOOR_IN), table),
    "toadstool_armchair": Piece((640, FLOOR_IN - 112, 762, FLOOR_IN), armchair),
    "toadstool_rug": Piece((366, FLOOR_IN - 4, 674, FLOOR_IN + 20), rug),
    "toadstool_loft": Piece((LOFT[0], LOFT[2] - 92, LOFT[1], LOFT[2] + 62), loft),
    "toadstool_ladder": Piece((LADDER_X - 20, LOFT[2] - 10, LADDER_X + 20, FLOOR_IN), ladder),
    "toadstool_shelf": Piece((876, FLOOR_IN - 160, 1044, FLOOR_IN), shelf),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]

# Reuse the existing room-space elevations in Scene Composer.
from ._district_props import scene_assets as _scene_assets, scene_frame as _scene_frame

SCENE_ASSETS = _scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return _scene_frame(PIECES, PAL, target, row, index, density)
