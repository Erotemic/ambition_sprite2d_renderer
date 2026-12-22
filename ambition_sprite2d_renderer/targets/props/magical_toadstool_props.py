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
  `toadstool_hearth`, a stone fireplace whose fire is the engine's;
  `toadstool_table`, a round table laid for two, `toadstool_cookies` for it
  and `toadstool_stool` to sit at it; `toadstool_armchair`, Theo's armchair;
  `toadstool_rug`; `toadstool_loft`, the loft's boards and its two beds;
  `toadstool_shelf`, shelves of jars and books under the loft. The ladder is
  the room's.

Animations: ``idle``, 1 frame each. No drop shadows: form shade on a
thing's own faces only.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._finish import GILT, bump, contour, curve, ornate_frame, relief, rod, shift, smooth, solid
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

OAK = (156, 106, 64)
OAK_DARK = (112, 72, 46)
CLAY = (190, 98, 72)
COPPER = (206, 122, 70)
FERN = (92, 140, 88)
FERN_DARK = (58, 98, 72)
MOSS = (150, 158, 88)
LINE = (54, 38, 40)


def boards(c, x0, y0, x1, y1, colour, tag, *, course=24, length=122, joint=2):
    """Courses of planks, each board its own cut of the wood."""
    rng = c.rand("boards", tag)
    c.put(c.mask(box(x0, y0, x1, y1)), scale(colour, 0.5))
    y, n = y0, 0
    while y < y1:
        x = x0 - rng.uniform(0, length)
        while x < x1:
            w = length * rng.uniform(0.75, 1.3)
            m = c.mask(box(max(x0, x) + joint * 0.3, y + joint * 0.4, min(x1, x + w) - joint * 0.3, min(y1, y + course) - joint * 0.4))
            solid(c, m, scale(colour, rng.uniform(0.9, 1.08)), light=0.08, shade=0.16, lip=0.8, foot=0.8,
                  grain=0.13, grain_tag=(tag, n), grain_cells=(3.0, 26.0))
            for nx in (x + 4, x + w - 4):
                if x0 < nx < x1:
                    c.put(c.mask(lambda p, nx=nx, y=y: [p.ellipse(nx, y + course * t, 0.9) for t in (0.28, 0.72)]), scale(colour, 0.42))
            x += w
            n += 1
        y += course


def timber(c, pts, width, tag, colour=OAK_DARK):
    """A hewn beam along `pts` (two points)."""
    (ax, ay), (bx, by) = pts
    d = math.hypot(bx - ax, by - ay)
    nx, ny = -(by - ay) / d * width / 2, (bx - ax) / d * width / 2
    m = c.mask(lambda p: p.poly([(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]))
    upright = abs(by - ay) > abs(bx - ax)
    solid(c, m, colour, ink=LINE, ink_width=0.7, light=0.10, shade=0.14, lip=0.9, foot=0.9, grain=0.2, grain_tag=tag,
          grain_cells=(3.0, 20.0), vertical=upright)


def fieldstones(c, shape, tag, *, size=18, colours=((158, 146, 130), (178, 164, 144), (140, 132, 124), (170, 150, 128), (148, 142, 140))):
    """Rounded stones laid in mortar over `shape`, a mask."""
    rng = c.rand("stones", tag)
    rows = np.flatnonzero(np.any(shape > 0.05, axis=1))
    cols = np.flatnonzero(np.any(shape > 0.05, axis=0))
    x0, x1 = c.x[0, cols[0]], c.x[0, cols[-1]]
    y0, y1 = c.y[rows[0], 0], c.y[rows[-1], 0]
    c.put(shape, (104, 92, 84))
    y, n = y0, 0
    while y < y1:
        h = size * rng.uniform(0.62, 0.86)
        x = x0 - rng.uniform(0, size)
        while x < x1:
            w = size * rng.uniform(0.8, 1.6)
            cx, cy = x + w / 2, y + h / 2
            pts = [(cx + (w / 2 - 0.9) * sx * rng.uniform(0.9, 1), cy + (h / 2 - 0.8) * sy * rng.uniform(0.9, 1))
                   for sx, sy in ((-1, -0.45), (-0.6, -1), (0.6, -1), (1, -0.45), (1, 0.5), (0.55, 1), (-0.6, 1), (-1, 0.5))]
            m = smooth(c, pts) * shape
            tone = scale(colours[rng.randrange(len(colours))], rng.uniform(0.92, 1.08))
            c.paint(m, c.ramp([(y, mix(tone, (255, 244, 220), 0.22)), (y + h * 0.5, tone), (y + h, scale(tone, 0.72))]))
            c.put(np.clip(m - shift(c, m, dx=0.9, dy=0.9), 0, 1), mix(tone, (255, 248, 230), 0.5), 0.6)
            x += w
            n += 1
        y += h
    c.tone(shape * (c.noise(("grit", tag), 60, 60, 2) - 0.5), 0.16)


def night_window(c, cx, top, tag):
    """An arched window on the night: hills, a moon or stars, a sill with a
    pot on it, and curtains tied back."""
    foot = top + 128
    arch = c.mask(lambda p: [p.rect(cx - 38, top + 38, cx + 38, foot), p.ellipse(cx, top + 38, 38, 38)])
    solid(c, arch, OAK_DARK, ink=LINE, light=0.2, shade=0.2, lip=1.0, grain=0.16, grain_tag=("window", tag), vertical=True)
    pane = c.mask(lambda p: [p.rect(cx - 31, top + 38, cx + 31, foot - 8), p.ellipse(cx, top + 38, 31, 31)])
    c.paint(pane, c.ramp([(top, (34, 36, 84)), (top + 70, (74, 72, 144)), (foot, (150, 118, 168))]))
    rng = c.rand("night", tag)
    c.put(pane * c.mask(lambda p: [p.ellipse(cx + rng.uniform(-28, 28), top + rng.uniform(8, 78), rng.uniform(0.5, 1.1)) for _ in range(22)]), (255, 246, 214), 0.9)
    if tag == 0:
        moon = c.mask(lambda p: p.ellipse(cx + 9, top + 34, 11)) * (1 - c.mask(lambda p: p.ellipse(cx + 15, top + 30, 10)))
        c.put(c.soften(moon, 3.0) * pane, (255, 240, 190), 0.6)
        c.put(moon * pane, (255, 244, 204))
    hills = c.mask(lambda p: p.poly([(cx - 40, foot), *curve([(cx - 40, top + 92), (cx - 18, top + 80), (cx + 4, top + 94), (cx + 24, top + 84), (cx + 40, top + 96)], closed=False), (cx + 40, foot)]))
    c.paint(pane * hills, c.ramp([(top + 80, (60, 74, 104)), (foot, (36, 48, 70))]))
    c.tone(pane * np.clip(1 - np.abs((c.x - cx) * 0.8 + (c.y - top - 60)) / 9, 0, 1), 0.14)
    for bar in ((cx - 1.8, top + 8, cx + 1.8, foot - 8), (cx - 31, top + 68, cx + 31, top + 71.6)):
        solid(c, c.mask(box(*bar)) * pane, OAK_DARK, light=0.25, shade=0.2, lip=0.7, foot=0.5)
    for side in (-1, 1):  # curtains, gathered at the waist
        sheet = smooth(c, [(cx + side * 46, top + 2), (cx + side * 46, top + 2), (cx + side * 12, top + 2), (cx + side * 12, top + 2), (cx + side * 20, top + 42),
                           (cx + side * 37, top + 78), (cx + side * 32, top + 104), (cx + side * 30, foot - 4), (cx + side * 30, foot - 4), (cx + side * 48, foot - 4), (cx + side * 48, foot - 4), (cx + side * 46, top + 78)])
        solid(c, sheet, (206, 118, 104), ink=LINE, ink_width=0.6, light=0.18, shade=0.22, lip=0, foot=0.6)
        c.tone(sheet * np.sin((c.x - cx) * 1.25 + (c.y - top) * 0.02 * side), 0.13)
        c.put(sheet * c.mask(lambda p: [p.ellipse(cx + side * (16 + (i * 13) % 30), top + 12 + i * 11, 1.5) for i in range(10)]), CREAM, 0.7)
        solid(c, c.mask(lambda p, side=side: p.poly([(cx + side * 32, top + 76), (cx + side * 47, top + 73), (cx + side * 47, top + 79), (cx + side * 32, top + 82)])), GOLD_DARK, ink=LINE, ink_width=0.4, lip=0.6)
    rod(c, [(cx - 52, top + 2), (cx + 52, top + 2)], 3.4, OAK, ink=LINE)
    for side in (-1, 1):
        ball = bump(c, cx + side * 53, top + 2, 3.6, height=3.4)
        relief(c, np.clip(ball * 2, 0, 1), ball, GILT)
    solid(c, c.mask(box(cx - 48, foot - 3, cx + 48, foot + 7)), OAK, ink=LINE, light=0.25, shade=0.3, grain=0.2, grain_tag=("sill", tag))
    px = cx + (16 if tag else -14)
    for i in range(7):
        a = -1.2 + i * 0.4
        blade = curve([(px, foot - 11), (px + 5 * math.sin(a), foot - 19), (px + 11 * math.sin(a), foot - 24 - 4 * math.cos(a))], closed=False)
        rod(c, blade, 2.2, FERN if i % 2 else MOSS, ink=LINE, ink_width=0.4)
    solid(c, c.mask(lambda p: p.poly([(px - 7, foot - 13), (px + 7, foot - 13), (px + 5, foot - 3), (px - 5, foot - 3)])), CLAY, ink=LINE, ink_width=0.6, lip=0.9)


def parlour(c, _k):
    """The room inside the stool cottage (`magical_toadstool_house.py`):
    plaster over a course of stone, the stool seat's planks for a ceiling,
    oak posts and beams, arched windows on the night."""
    w, f = ROOM_W, FLOOR_IN
    wall = c.mask(box(0, 0, w, f))
    c.paint(wall, c.ramp([(120, mix(PLASTER, PLASTER_DARK, 0.55)), (230, PLASTER), (f, mix(PLASTER, PLASTER_DARK, 0.25))]))
    c.tone(wall * (c.noise("trowel", 14, 9, 4) - 0.5), 0.12)
    c.tone(wall * np.clip(np.abs(c.x - w / 2) / (w / 2) - 0.6, 0, 1), -0.35)
    # Firelight lies on the plaster round the hearth.
    c.put(wall * np.clip(1 - np.hypot((c.x - 287) / 300, (c.y - 380) / 230), 0, 1), (255, 186, 110), 0.30)
    course = f - 84
    # Where the plaster has come away over the stones.
    edge = [(0, course)] + [(x, course - 5 + 6 * math.sin(x * 0.031) + 4 * math.sin(x * 0.083)) for x in range(0, w + 1, 12)] + [(w, f), (0, f)]
    fieldstones(c, c.mask(lambda p: p.poly(edge)), "course", size=30)
    c.tone(c.mask(box(0, course - 14, w, f)) * np.clip((c.y - f + 16) / 16, 0, 1), -0.3)
    boards(c, 0, 0, w, 114, SEAT, "ceiling", course=24, length=150)
    c.tone(c.mask(box(0, 0, w, 114)) * np.clip((c.y - 84) / 30, 0, 1), -0.22)
    for x, tag in ((24, "west"), (484, "middle"), (1064, "east")):
        timber(c, [(x, 128), (x, f)], 24, ("post", tag))
        for side in (-1, 1):
            if 0 < x + side * 60 < w:
                timber(c, [(x + side * 8, 196), (x + side * 58, 134)], 11, ("brace", tag, side))
        c.put(c.mask(lambda p, x=x: [p.ellipse(x + dx, y, 1.8) for dx in (-6, 6) for y in (146, 184)]), scale(OAK_DARK, 0.5))
    timber(c, [(-4, 122), (w + 4, 122)], 20, "beam")
    for cx, tag in ((414, 0), (660, 1)):
        night_window(c, cx, 186, tag)
    # A garland of paper stars along the beam, between its nails.
    pts = [(80 + i * 60, 138 + 20 * math.sin(i / 15 * math.pi) + (3 if i % 2 else 0)) for i in range(16)]
    c.put(c.mask(lambda p: p.line(curve(pts, closed=False), 1.6)), LINE)
    c.put(c.mask(lambda p: p.line(curve(pts, closed=False), 0.8)), (214, 190, 150))
    for i, (x, y) in enumerate(pts[1:-1]):
        paper = [(x + (8.4 if j % 2 == 0 else 4.0) * math.cos(j * math.pi / 5 - math.pi / 2 + 0.1 * (i % 3 - 1)),
                  y + 10 + (8.4 if j % 2 == 0 else 4.0) * math.sin(j * math.pi / 5 - math.pi / 2 + 0.1 * (i % 3 - 1))) for j in range(10)]
        solid(c, c.mask(lambda p, paper=paper: p.poly(paper)), (GOLD, PINK_LIGHT, MINT)[i % 3], ink=LINE, ink_width=0.5, light=0.35, shade=0.25, lip=0.5, foot=0.4)
    # A framed picture of a pond, between the hearth and the door.
    def pond(x0, y0, x1, y1):
        c.paint(c.mask(box(x0, y0, x1, y1)), c.ramp([(y0, (250, 214, 160)), ((y0 + y1) / 2, (236, 170, 140)), (y1, (96, 142, 150))]))
        mid = (y0 + y1) / 2 + 3
        c.put(c.mask(box(x0, mid, x1, y1)), (92, 142, 156))
        c.put(c.mask(lambda p: p.ellipse((x0 + x1) / 2 + 7, mid, 6, 6)) * (c.y < mid), (255, 236, 176))
        c.put(c.mask(lambda p: [p.ellipse(x0 + 9 + i * 13, mid + 7 + i % 2 * 5, 5, 1.7) for i in range(3)]), FERN)
        c.put(c.mask(lambda p: [p.line([(x0 + 4 + i * 3, y1), (x0 + 3 + i * 3.4, mid - 9 + i * 2)], 1.1) for i in range(3)]), FERN_DARK)
    ornate_frame(c, (92, 236, 150, 284), pond, width=5.5, crest=False)
    boards(c, 0, f, w, f + 128, WOOD, "floor", course=22, length=150)
    solid(c, c.mask(box(0, f, w, f + 4)), WOOD_LIGHT, light=0.2, shade=0.3, lip=0.8)


def door_in(c, _k):
    round_door(c, DOOR_IN_X, FLOOR_IN, colour=FRAME)


#: The hearth's middle, and the grate its fire stands on
#: (`data/ignition_looks.ron`, `toadstool_hearth`).
HEARTH_X = 287
HEARTH = (HEARTH_X - 76, 112, HEARTH_X + 76, FLOOR_IN)


def hearth(c, _k):
    """A field-stone fireplace under an oak mantel, logs on its andirons and
    a copper kettle on the crane. The fire is the engine's: none is drawn."""
    x, f = HEARTH_X, FLOOR_IN
    breast = c.mask(lambda p: p.poly([(x - 34, 112), (x + 34, 112), (x + 36, 262), (x + 56, 300), (x + 62, 332), (x + 62, f - 8), (x - 62, f - 8), (x - 62, 332), (x - 56, 300), (x - 36, 262)]))
    contour(c, breast, LINE, 1.1)
    fieldstones(c, breast, "breast", size=19)
    c.tone(breast * np.clip(np.abs(c.x - x) / 62, 0, 1) ** 3, -0.28)
    # The mouth, sooty at the top, lit from below.
    mouth = c.mask(lambda p: p.arch(x - 41, f - 90, x + 41, f - 8))
    ring = np.clip(c.mask(lambda p: p.arch(x - 55, f - 104, x + 55, f - 8)) - mouth, 0, 1)
    c.put(ring, (82, 70, 66))
    n = 13
    for i in range(n):  # the ring of dressed stones
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        spring = f - 49
        block = [(x - r * math.cos(a), spring - r * math.sin(a)) for r, a in ((42, a0 + 0.02), (54.5, a0 + 0.015), (54.5, a1 - 0.015), (42, a1 - 0.02))]
        solid(c, c.mask(lambda p, block=block: p.poly(block)), scale((176, 158, 140), 0.92 + 0.05 * (i % 4)), light=0.25, shade=0.25, lip=0.9, foot=0.7)
    for side in (-1, 1):
        for j in range(3):
            y = f - 48 + j * 13.6
            solid(c, c.mask(box(min(x + side * 42, x + side * 54.5), y, max(x + side * 42, x + side * 54.5), y + 12.8)), scale((176, 158, 140), 0.94 + 0.04 * j), light=0.22, shade=0.25, lip=0.9, foot=0.7)
    c.paint(mouth, c.ramp([(f - 90, (24, 16, 20)), (f - 40, (52, 28, 28)), (f - 8, (104, 48, 32))]))
    for j in range(5):  # firebrick courses behind
        c.put(mouth * c.mask(lambda p, j=j: p.line([(x - 42, f - 22 - j * 13), (x + 42, f - 22 - j * 13)], 0.8)), (18, 12, 16), 0.55)
    # The crane and its kettle.
    rod(c, [(x - 38, f - 70), (x + 12, f - 70)], 2.0, (74, 72, 80), ink=LINE)
    rod(c, curve([(x - 2, f - 70), (x - 2, f - 66), (x + 1, f - 64)], closed=False), 1.5, (74, 72, 80), ink=LINE)
    rod(c, curve([(x - 11, f - 53), (x - 9, f - 63), (x + 7, f - 63), (x + 9, f - 53)], closed=False), 1.8, scale(COPPER, 0.7), ink=LINE)
    pot = bump(c, x - 1, f - 48, 13, 9, height=9)
    m = np.clip(pot, 0, 1)
    contour(c, m, LINE, 0.7)
    relief(c, m, pot, ((58, 28, 24), (124, 62, 40), (190, 104, 60), (232, 158, 100), (255, 226, 180)))
    solid(c, c.mask(lambda p: p.poly([(x + 9, f - 51), (x + 19, f - 58), (x + 21, f - 56), (x + 11, f - 45)])), COPPER, ink=LINE, ink_width=0.5, lip=0.6)
    solid(c, c.mask(lambda p: p.ellipse(x - 1, f - 57, 6, 1.8)), COPPER, ink=LINE, ink_width=0.5)
    # Andirons and the logs across them.
    for side in (-1, 1):
        rod(c, [(x + side * 29, f - 9), (x + side * 29, f - 30)], 2.6, (84, 80, 88), ink=LINE)
        ball = bump(c, x + side * 29, f - 32, 3.4, height=3.2)
        relief(c, np.clip(ball * 2, 0, 1), ball, GILT)
    for (ax, ay, bx, by, w) in ((x - 30, f - 15, x + 30, f - 13, 9), (x - 24, f - 22, x + 26, f - 20, 8)):
        rod(c, [(ax, ay), (bx, by)], w, (116, 78, 54), ink=LINE)
        for i in range(6):
            u = 0.08 + i * 0.15
            c.put(c.mask(lambda p, u=u: p.line([(ax + (bx - ax) * u, ay - w * 0.2 + (i % 3)), (ax + (bx - ax) * (u + 0.1), ay + (i % 3))], 0.9)), (56, 34, 28), 0.8)
        for ex, ey in ((ax, ay), (bx, by)):
            solid(c, c.mask(lambda p, ex=ex, ey=ey: p.ellipse(ex, ey, w * 0.34, w * 0.52)), (212, 164, 106), ink=LINE, ink_width=0.5, lip=0.4)
            c.put(c.mask(lambda p, ex=ex, ey=ey: p.ring(ex, ey, w * 0.22, 0.6)), (150, 102, 62))
    embers = c.rand("embers")
    for i in range(22):
        ex, ey = x + embers.uniform(-32, 32), f - 9.5 + embers.uniform(-1.6, 0.6)
        c.put(c.mask(lambda p, ex=ex, ey=ey: p.ellipse(ex, ey, 2.0, 1.4)), ((70, 56, 56), (232, 104, 44), (120, 60, 46))[i % 3])
    # The hearthstone.
    slab = c.mask(lambda p: p.poly([(x - 72, f - 9), (x + 72, f - 9), (x + 74, f), (x - 74, f)]))
    solid(c, slab, (166, 150, 134), ink=LINE, light=0.3, shade=0.35, lip=1.0)
    c.tone(slab * (c.noise("slab", 24, 6, 3) - 0.5), 0.2)
    # The mantel on its corbels, and what stands on it.
    for side in (-1, 1):
        solid(c, smooth(c, [(x + side * 60, f - 122), (x + side * 60, f - 122), (x + side * 46, f - 122), (x + side * 46, f - 122), (x + side * 47, f - 108), (x + side * 54, f - 104), (x + side * 59, f - 112)]), OAK_DARK, ink=LINE, lip=0.8)
    shelf_y = f - 132
    solid(c, c.mask(lambda p: p.poly([(x - 70, shelf_y), (x + 70, shelf_y), (x + 67, shelf_y + 10), (x - 67, shelf_y + 10)])), OAK, ink=LINE, light=0.28, shade=0.35, grain=0.24, grain_tag="mantel")
    clock(c, x - 2, shelf_y)
    jar(c, x - 40, shelf_y, 9, 20, (232, 206, 132))
    jar(c, x - 22, shelf_y, 6.5, 14, (170, 196, 132))
    for i, (h, tone) in enumerate(((22, CLAY), (18, FERN), (20, (104, 92, 140)))):
        solid(c, c.mask(box(x + 26 + i * 7, shelf_y - h, x + 32.4 + i * 7, shelf_y)), tone, ink=LINE, ink_width=0.5, light=0.22, lip=0.6)
        c.put(c.mask(box(x + 27 + i * 7, shelf_y - h + 4, x + 31.4 + i * 7, shelf_y - h + 5.4)), GOLD)
    button = bump(c, x + 55, shelf_y - 5, 5.6, 5, height=4)  # an acorn
    relief(c, np.clip(button * 2, 0, 1), button, ((66, 38, 26), (128, 82, 44), (184, 126, 66), (226, 178, 104), (255, 232, 180)))
    solid(c, c.mask(lambda p: p.poly([(x + 49, shelf_y - 8), (x + 51, shelf_y - 12), (x + 59, shelf_y - 12), (x + 61, shelf_y - 8)])), OAK_DARK, ink=LINE, ink_width=0.5)


def clock(c, x, foot):
    """A mantel clock with a leaf for a crest."""
    body = smooth(c, [(x - 13, foot), (x - 13, foot), (x - 12, foot - 18), (x - 8, foot - 27), (x, foot - 30), (x + 8, foot - 27), (x + 12, foot - 18), (x + 13, foot), (x + 13, foot)])
    solid(c, body, OAK_DARK, ink=LINE, light=0.3, shade=0.3, lip=0.9, grain=0.2, grain_tag="clock", vertical=True)
    rim = bump(c, x, foot - 16, 9, height=5)
    relief(c, np.clip(rim * 2, 0, 1), rim, GILT)
    c.put(c.mask(lambda p: p.ellipse(x, foot - 16, 7)), CREAM)
    c.put(c.mask(lambda p: [p.ellipse(x + 5.4 * math.cos(a), foot - 16 + 5.4 * math.sin(a), 0.5) for a in [i * math.tau / 12 for i in range(12)]]), LINE)
    c.put(c.mask(lambda p: (p.line([(x, foot - 16), (x - 2.4, foot - 18.6)], 1.0), p.line([(x, foot - 16), (x + 1.2, foot - 21)], 0.8))), LINE)


def jar(c, x, foot, half, h, fill):
    """A stoppered jar of something kept for winter."""
    glass = smooth(c, [(x - half, foot), (x - half, foot), (x - half, foot - h * 0.6), (x - half * 0.6, foot - h * 0.82), (x - half * 0.6, foot - h * 0.82), (x + half * 0.6, foot - h * 0.82), (x + half * 0.6, foot - h * 0.82), (x + half, foot - h * 0.6), (x + half, foot), (x + half, foot)])
    solid(c, glass, (176, 204, 206), ink=LINE, ink_width=0.7, light=0.3, shade=0.2, lip=0.6)
    inside = glass * (c.y > foot - h * 0.5) * (np.abs(c.x - x) < half - 1.2) * (c.y < foot - 1.2)
    c.put(inside, fill)
    c.tone(inside * (c.noise(("jar", x), 40, 40, 1) - 0.5), 0.5)
    c.put(c.mask(lambda p: p.line([(x - half * 0.6, foot - h * 0.55), (x - half * 0.6, foot - h * 0.15)], 1.2)), (250, 255, 250), 0.65)
    solid(c, c.mask(box(x - half * 0.55, foot - h, x + half * 0.55, foot - h * 0.8)), (190, 146, 98), ink=LINE, ink_width=0.6, lip=0.6)


def mug(c, x, foot, colour, way):
    rod(c, curve([(x + way * 6, foot - 13), (x + way * 12, foot - 12), (x + way * 11, foot - 5), (x + way * 6, foot - 4)], closed=False), 2.0, colour, ink=LINE)
    solid(c, c.mask(lambda p: p.poly([(x - 7, foot - 16), (x + 7, foot - 16), (x + 6, foot), (x - 6, foot)])), colour, ink=LINE, light=0.3, shade=0.35, lip=1.0)
    c.put(c.mask(lambda p: p.ellipse(x, foot - 15.6, 6.4, 1.2)), (92, 56, 40))
    c.put(c.mask(lambda p: p.line([(x - 6, foot - 9), (x + 6, foot - 9)], 1.2)), CREAM, 0.8)


def table(c, _k):
    """A round table laid for two: a teapot, two mugs and a plate of cookies."""
    x, f = 560, FLOOR_IN
    # A turned pedestal on three claw feet.
    for side in (-1, 1):
        solid(c, smooth(c, [(x + side * 4, f - 22), (x + side * 16, f - 17), (x + side * 30, f - 5), (x + side * 38, f - 4), (x + side * 38, f), (x + side * 38, f), (x + side * 27, f), (x + side * 14, f - 9), (x + side * 4, f - 12)]), OAK_DARK, ink=LINE, lip=1.0, grain=0.15, grain_tag=("claw", side))
    stem = np.zeros_like(c.x)
    for y, rx, ry in ((f - 50, 8, 5), (f - 41, 5, 7), (f - 29, 9.5, 9), (f - 17, 6.5, 6), (f - 9, 7.5, 6)):
        stem = np.maximum(stem, bump(c, x, y, rx, ry, height=rx * 0.8))
    m = np.clip(stem * 2, 0, 1)
    contour(c, m, LINE, 0.8)
    relief(c, m, stem, ((58, 34, 26), (104, 66, 42), (150, 100, 60), (196, 146, 94), (240, 208, 156)))
    solid(c, c.mask(lambda p: p.poly([(x - 72, f - 63), (x + 72, f - 63), (x + 69, f - 55), (x - 69, f - 55)])), OAK, ink=LINE, light=0.3, shade=0.35, lip=1.1, grain=0.2, grain_tag="top")
    # A cloth over it, its edge scalloped.
    drop = [(x - 50, f - 64), (x + 50, f - 64)] + [(x + 50 - 100 * i / 40, f - 48 + (0 if i % 8 in (0,) else 3.5 * abs(math.sin(math.pi * i / 8)))) for i in range(41)]
    cloth = c.mask(lambda p: p.poly(drop))
    solid(c, cloth, (238, 226, 204), ink=LINE, ink_width=0.6, light=0.2, shade=0.2, lip=0.9, foot=0.6)
    c.put(cloth * (np.abs(((c.x - x) % 12.5) - 6.25) < 1.9), (198, 96, 88), 0.55)
    c.put(cloth * (np.abs(c.y - (f - 55)) < 1.6), (198, 96, 88), 0.55)
    top = f - 63.5
    mug(c, x - 38, top, FERN, -1)
    mug(c, x + 38, top, (196, 92, 84), 1)
    # The teapot.
    rod(c, curve([(x - 19, top - 20), (x - 30, top - 20), (x - 29, top - 7), (x - 18, top - 6)], closed=False), 2.8, (112, 142, 176), ink=LINE)
    solid(c, smooth(c, [(x - 2, top - 7), (x + 10, top - 11), (x + 17, top - 24), (x + 22, top - 24), (x + 22, top - 24), (x + 15, top - 6), (x + 2, top - 2)]), (112, 142, 176), ink=LINE, lip=0.8)
    pot = bump(c, x - 6, top - 12, 16, 12.4, height=13)
    m = np.clip(pot, 0, 1) * (c.y < top)
    contour(c, m, LINE, 0.8)
    relief(c, m, pot, ((52, 66, 98), (86, 112, 150), (124, 156, 190), (176, 204, 224), (246, 252, 255)))
    c.put(m * c.mask(lambda p: [p.ellipse(x - 6 + 5 * math.cos(a), top - 11 + 4 * math.sin(a), 2.2) for a in [i * math.tau / 5 for i in range(5)]]), CREAM, 0.9)
    c.put(m * c.mask(lambda p: p.ellipse(x - 6, top - 11, 1.8)), GOLD)
    solid(c, c.mask(lambda p: p.ellipse(x - 6, top - 24, 6.4, 2.2)), (112, 142, 176), ink=LINE, ink_width=0.6)
    knob = bump(c, x - 6, top - 27, 2.2, height=2)
    relief(c, np.clip(knob * 2, 0, 1), knob, GILT)


def cookies(c, _k):
    """A plate of cookies, one already bitten."""
    solid(c, c.mask(lambda p: p.poly([(1, 12), (33, 12), (27, 16), (7, 16)])), (232, 230, 222), ink=LINE, lip=0.9)
    for i, (x, y) in enumerate(((9, 9.5), (17, 9), (25, 9.5), (13, 5), (21, 5))):
        ring = bump(c, x, y, 5.4, 3.0, height=3)
        m = np.clip(ring * 2, 0, 1)
        if i == 4:
            m = m * (1 - c.mask(lambda p: p.ellipse(26, 3, 3.0)))
        contour(c, m, LINE, 0.4)
        relief(c, m, ring, ((96, 58, 32), (158, 102, 54), (208, 150, 86), (238, 194, 126), (255, 232, 184)))
        c.put(m * c.mask(lambda p, x=x, y=y: [p.ellipse(x + dx, y + dy, 0.7) for dx, dy in ((-2.4, 0), (0.4, -1), (2.2, 0.6))]), (74, 40, 30))


def stool(c, _k):
    """A seat cut like a mushroom, spots and all."""
    x, f = 20, 36
    solid(c, smooth(c, [(x - 6, 14), (x - 6, 14), (x + 6, 14), (x + 6, 14), (x + 6, 26), (x + 10, f), (x + 10, f), (x - 10, f), (x - 10, f), (x - 6, 26)]), STALK, ink=LINE, light=0.1, shade=0.35, grain=0.12, grain_tag="stalk", vertical=True)
    cap = smooth(c, [(1.5, 15), (1.5, 15), (3, 7), (10, 2), (x, 1), (30, 2), (37, 7), (38.5, 15), (38.5, 15), (30, 17), (x, 18), (10, 17)])
    solid(c, cap, CAP, ink=LINE, light=0.3, shade=0.4, lip=1.1)
    c.put(cap * c.mask(lambda p: [p.ellipse(px, py, r, r * 0.7) for px, py, r in ((9, 9, 3), (19, 5.5, 3.6), (30, 9, 3.2), (15, 13.6, 2), (25, 13.4, 2.3))]), SPOT)


def armchair(c, _k):
    """Theo's armchair, wide enough for a cane toad: wings, rolled arms, a
    crocheted blanket over the back and a book left on the arm."""
    x, f = 700, FLOOR_IN
    for dx in (-44, 44):
        solid(c, smooth(c, [(x + dx - 5, f - 16), (x + dx - 5, f - 16), (x + dx + 5, f - 16), (x + dx + 5, f - 16), (x + dx + 3, f - 6), (x + dx + 4, f), (x + dx - 4, f), (x + dx - 3, f - 6)]), OAK_DARK, ink=LINE, lip=0.8)
    back = smooth(c, [(x - 44, f - 24), (x - 44, f - 24), (x - 49, f - 74), (x - 44, f - 98), (x - 24, f - 109), (x, f - 111), (x + 24, f - 109), (x + 44, f - 98), (x + 49, f - 74), (x + 44, f - 24), (x + 44, f - 24)])
    solid(c, back, FERN, ink=LINE, ink_width=1.0, light=0.24, shade=0.38, lip=1.3)
    c.tone(back * (c.noise("weave", 70, 70, 2) - 0.5), 0.14)
    for bx, by in ((-24, -88), (0, -91), (24, -88), (-13, -73), (13, -73)):
        pull = np.clip(1 - np.hypot(c.x - x - bx, (c.y - f - by) * 1.2) / 11, 0, 1)
        c.tone(back * pull, -0.32)
        knob = bump(c, x + bx, f + by, 2.0, height=2)
        relief(c, np.clip(knob * 2, 0, 1), knob, ((40, 66, 48), (62, 104, 74), (98, 146, 92), (150, 190, 130), (220, 240, 200)))
    # The blanket: squares of wool, a fringe along its foot.
    for i in range(5):
        for j in range(3):
            q = c.mask(box(x - 27.5 + i * 11, f - 112 + j * 10, x - 17 + i * 11, f - 102.5 + j * 10)) * np.clip(back + (c.y < f - 100), 0, 1) * (c.y > f - 111.5 + 0.004 * (c.x - x) ** 2)
            tone = ((214, 118, 92), (236, 196, 118), (122, 148, 176), (232, 220, 196))[(i * 2 + j) % 4]
            solid(c, q, tone, light=0.15, shade=0.2, lip=0.6, foot=0.5)
            c.tone(q * np.sin(c.x * 4.2) * np.sin(c.y * 4.2), 0.16)
    c.put(c.mask(lambda p: [p.line([(x - 26 + i * 3.4, f - 82.4), (x - 26.5 + i * 3.4, f - 77)], 1.0) for i in range(17)]), (236, 222, 196))
    # The seat.
    solid(c, c.mask(box(x - 38, f - 34, x + 38, f - 14)), FERN_DARK, ink=LINE, light=0.18, shade=0.3, lip=1.0)
    cushion = smooth(c, [(x - 36, f - 46), (x, f - 50), (x + 36, f - 46), (x + 37, f - 36), (x + 30, f - 32), (x, f - 31), (x - 30, f - 32), (x - 37, f - 36)])
    solid(c, cushion, MOSS, ink=LINE, light=0.32, shade=0.35, lip=1.2)
    c.put(cushion * c.mask(lambda p: p.line(curve([(x - 35, f - 40), (x, f - 38), (x + 35, f - 40)], closed=False), 0.9)), scale(MOSS, 0.6), 0.8)
    for side in (-1, 1):
        ax = x + side * 46
        arm = smooth(c, [(ax - 14, f - 60), (ax, f - 69), (ax + 14, f - 60), (ax + 13, f - 48), (ax + 11, f - 14), (ax + 11, f - 14), (ax - 11, f - 14), (ax - 11, f - 14), (ax - 13, f - 48)])
        solid(c, arm, FERN, ink=LINE, ink_width=1.0, light=0.28, shade=0.42, lip=1.2)
        c.put(c.mask(lambda p, ax=ax: p.line([(ax + r * 0.75 * math.cos(a), f - 57 + r * 0.72 * math.sin(a)) for a, r in ((t * 0.35, 9 - t * 0.42) for t in range(20))], 1.0)), FERN_DARK, 0.9)
        for i in range(6):
            nail = bump(c, ax + (i - 2.5) * 3.8, f - 16.5, 1.1, height=1)
            relief(c, np.clip(nail * 3, 0, 1), nail, GILT)
    # A darn on the west arm.
    solid(c, c.mask(lambda p: p.poly([(x - 53, f - 40), (x - 41, f - 42), (x - 40, f - 30), (x - 52, f - 29)])), (196, 140, 96), ink=LINE, ink_width=0.4, light=0.15, lip=0.5)
    c.put(c.mask(lambda p: [p.line([(x - 53.5 + i * 3, f - 42.5), (x - 53 + i * 3, f - 38.8)], 0.7) for i in range(5)]), CREAM)
    solid(c, c.mask(lambda p: p.poly([(x + 34, f - 74), (x + 60, f - 74), (x + 60, f - 68), (x + 34, f - 68)])), (176, 62, 60), ink=LINE, ink_width=0.7, light=0.3)
    c.put(c.mask(box(x + 36, f - 72.6, x + 60, f - 69.4)), CREAM)
    c.put(c.mask(lambda p: p.line([(x + 42, f - 69), (x + 42, f - 62)], 1.6)), GOLD)


def rug(c, _k):
    """A braided rag rug seen across the floor, a lily flower at its middle."""
    x, f = 520, FLOOR_IN + 8
    for i, tone in enumerate((FERN_DARK, (206, 178, 122), FERN, (184, 96, 84), MOSS, (226, 206, 160), FERN)):
        rx, ry = 151 - i * 19, 10.4 - i * 1.25
        ring = c.mask(lambda p, rx=rx, ry=ry: p.ellipse(x, f, rx, ry))
        if i == 0:
            contour(c, ring, LINE, 0.7)
        c.put(ring, tone)
        c.tone(ring * np.sin((c.x - x) * 0.9 + np.abs(c.y - f) * 1.6), 0.13)
    c.put(c.mask(lambda p: [p.ellipse(x + dx, f - 0.6, 5, 1.5) for dx in (-11, 0, 11)]), PINK_LIGHT)
    c.put(c.mask(lambda p: p.ellipse(x, f - 0.8, 3, 1.0)), GOLD)


def loft(c, _k):
    """The loft's boards on two brackets, and two little beds: Fred's under a
    lily-pad quilt, Theo's under a mossy one, and longer."""
    x0, x1, y = LOFT
    for bx, way in ((x0 + 40, -1), (x1 - 40, 1)):
        timber(c, [(bx + way * 4, y + 58), (bx - way * 26, y + 14)], 8, ("strut", way))
        timber(c, [(bx + way * 6, y + 10), (bx + way * 6, y + 62)], 9, ("hanger", way))
    boards(c, x0, y, x1, y + 14, OAK, "loft", course=14, length=70)
    solid(c, c.mask(box(x0, y, x1, y + 3)), WOOD_LIGHT, light=0.2, lip=0.8)
    round_window(c, x1 - 128, y - 70, 17, stars=True)
    for b0, b1, tones, dot in ((x0 + 22, x0 + 108, ((112, 176, 120), (78, 142, 150), (198, 222, 150)), CREAM),
                               (x0 + 128, x1 - 12, ((168, 150, 88), (190, 112, 76), (222, 196, 134)), GOLD)):
        for ex, h in ((b0, 46), (b1, 30)):  # the head and foot boards
            m = smooth(c, [(ex - 6, y), (ex - 6, y), (ex - 6, y - h + 8), (ex, y - h), (ex + 6, y - h + 8), (ex + 6, y), (ex + 6, y)])
            solid(c, m, OAK_DARK, ink=LINE, light=0.25, lip=0.9, grain=0.2, grain_tag=("bed", ex), vertical=True)
        solid(c, c.mask(box(b0 + 6, y - 13, b1 - 6, y - 5)), OAK, ink=LINE, light=0.2, lip=0.8, grain=0.2, grain_tag=("side", b0))
        solid(c, c.mask(box(b0 + 6, y - 20, b1 - 6, y - 12)), (236, 228, 208), ink=LINE, ink_width=0.6)
        solid(c, smooth(c, [(b0 + 8, y - 20), (b0 + 9, y - 31), (b0 + 20, y - 34), (b0 + 32, y - 31), (b0 + 33, y - 21), (b0 + 20, y - 19)]), (246, 240, 224), ink=LINE, light=0.2, shade=0.2)
        quilt = smooth(c, [(b0 + 28, y - 12), (b0 + 28, y - 12), (b0 + 30, y - 25), (b0 + 38, y - 30), ((b0 + b1) / 2 + 8, y - 32), (b1 - 12, y - 28), (b1 - 6, y - 21), (b1 - 6, y - 9), (b1 - 6, y - 9), ((b0 + b1) / 2 + 8, y - 10)])
        contour(c, quilt, LINE, 0.8)
        cells = (np.floor((c.x - b0) / 9).astype(int) + np.floor((c.y - y) / 8).astype(int)) % 3
        for i, tone in enumerate(tones):
            c.put(quilt * (cells == i), tone)
        gx, gy = np.abs(((c.x - b0 + 4.5) % 9) - 4.5), np.abs(((c.y - y + 4) % 8) - 4)
        c.put(quilt * np.clip(1 - np.minimum(gx, gy) / 0.7, 0, 1), scale(tones[0], 0.55), 0.7)
        c.put(quilt * np.clip(1.4 - np.hypot(gx - 4.5, gy - 4), 0, 1), dot, 0.8)
        c.tone(quilt * np.clip((y - 22 - c.y) / 9, 0, 1), 0.22)
        c.tone(quilt * np.clip((c.y - y + 16) / 7, 0, 1), -0.25)


def shelf(c, _k):
    """The shelves under the loft: jars of fireflies, books, a frog in green
    glaze, seeds in packets and a pot of ferns."""
    x0, x1, f = 880, 1040, FLOOR_IN
    back = c.mask(box(x0 + 3, f - 128, x1 - 3, f - 4))
    c.put(back, scale(OAK_DARK, 0.62))
    c.tone(back * np.sin(c.x * 0.55), 0.08)
    levels = (f - 88, f - 46, f - 6)
    for y in levels:
        solid(c, c.mask(box(x0 + 3, y, x1 - 3, y + 6)), OAK, ink=LINE, light=0.25, lip=0.9, grain=0.2, grain_tag=("shelf", y))
        c.tone(back * np.clip(1 - (c.y - y - 6) / 9, 0, 1) * (c.y > y + 6), -0.35)
    for sx in (x0 + 4, x1 - 4):
        timber(c, [(sx, f - 136), (sx, f)], 8, ("side", sx), OAK)
    solid(c, c.mask(box(x0 - 4, f - 138, x1 + 4, f - 129)), OAK, ink=LINE, light=0.3, lip=1.0, grain=0.2, grain_tag="crown")
    rng = c.rand("shelf")

    def books(x, y, count):
        for _ in range(count):
            w, h = rng.uniform(5, 9), rng.uniform(22, 32)
            tone = rng.choice((CLAY, FERN, (96, 110, 150), (190, 150, 84), (132, 84, 112), (92, 128, 128)))
            solid(c, c.mask(box(x, y - h, x + w - 0.7, y)), tone, ink=LINE, ink_width=0.5, light=0.2, lip=0.6)
            c.put(c.mask(lambda p, x=x, h=h, w=w: [p.rect(x + 1, y - h + t, x + w - 1.7, y - h + t + 1.1) for t in (4, h - 6)]), GOLD, 0.85)
            x += w
        return x

    for i, jx in enumerate((x0 + 22, x0 + 46)):  # fireflies
        y = levels[0]
        c.put(np.clip(1 - np.hypot(c.x - jx, c.y - y + 14) / 26, 0, 1) ** 2, (255, 232, 130), 0.5)
        glass = smooth(c, [(jx - 9, y), (jx - 9, y), (jx - 9.5, y - 18), (jx - 6, y - 24), (jx + 6, y - 24), (jx + 9.5, y - 18), (jx + 9, y), (jx + 9, y)])
        solid(c, glass, (120, 146, 120), ink=LINE, light=0.3, shade=0.1, lip=0.6)
        c.put(glass * c.mask(lambda p: [p.ellipse(jx + dx, y - 11 + dy, 2.2) for dx, dy in ((-4, -5), (3, 1), (-1, 6), (4, -8))], blur=0.8), (255, 246, 150))
        solid(c, c.mask(box(jx - 6.5, y - 29, jx + 6.5, y - 23.5)), (190, 146, 98), ink=LINE, ink_width=0.6)
    books(x0 + 64, levels[0], 11)
    end = books(x0 + 12, levels[1], 7)
    # The frog, in green glaze.
    fx, y = end + 20, levels[1]
    frog = np.maximum(bump(c, fx, y - 7, 13, 9, height=9), np.maximum(bump(c, fx - 5.5, y - 16, 4.4, height=4.4), bump(c, fx + 5.5, y - 16, 4.4, height=4.4)))
    m = np.clip(frog, 0, 1) * (c.y < y)
    contour(c, m, LINE, 0.7)
    relief(c, m, frog, ((30, 66, 52), (54, 112, 76), (92, 162, 100), (150, 206, 138), (236, 255, 226)))
    c.put(c.mask(lambda p: [p.ellipse(fx + dx, y - 16.6, 1.5) for dx in (-5.5, 5.5)]), LINE)
    c.put(c.mask(lambda p: p.line(curve([(fx - 7, y - 8), (fx, y - 5.4), (fx + 7, y - 8)], closed=False), 0.9)), (30, 66, 52))
    jar(c, x1 - 46, levels[1], 8, 24, (214, 120, 84))
    jar(c, x1 - 25, levels[1], 9, 29, (232, 206, 132))
    # The bottom shelf: a basket of wool, a fern in a pot, a crock.
    y = levels[2]
    for bx, by, r, tone in ((x0 + 20, y - 20, 7, (206, 104, 92)), (x0 + 33, y - 22, 7.5, (122, 148, 176)), (x0 + 45, y - 19, 6.5, GOLD_DARK)):
        ball = bump(c, bx, by, r, height=r)
        m = np.clip(ball, 0, 1)
        contour(c, m, LINE, 0.5)
        c.put(m, tone)
        c.tone(m * np.sin((c.x - bx) * 1.6 + (c.y - by) * 2.2), 0.22)
        c.tone(m * np.clip((c.y - by) / r, -1, 1), -0.3)
    basket = c.mask(lambda p: p.poly([(x0 + 9, y - 17), (x0 + 55, y - 17), (x0 + 50, y), (x0 + 14, y)]))
    solid(c, basket, (190, 142, 84), ink=LINE, light=0.2, shade=0.35, lip=1.2)
    c.tone(basket * np.sign(np.sin(c.x * 1.5)) * np.sign(np.sin(c.y * 1.7)), 0.16)
    px = x0 + 84
    for i in range(9):
        a = -1.35 + i * 0.34
        frond = curve([(px, y - 13), (px + 8 * math.sin(a), y - 23), (px + 17 * math.sin(a), y - 26 + 6 * abs(math.sin(a)))], closed=False)
        rod(c, frond, 2.4, FERN if i % 2 else MOSS, ink=LINE, ink_width=0.4)
    solid(c, c.mask(lambda p: p.poly([(px - 10, y - 15), (px + 10, y - 15), (px + 7, y), (px - 7, y)])), CLAY, ink=LINE, lip=1.0)
    crock = bump(c, x1 - 32, y - 12, 15, 14, height=11)
    m = np.clip(crock, 0, 1) * (c.y < y)
    contour(c, m, LINE, 0.7)
    relief(c, m, crock, ((74, 62, 60), (128, 112, 102), (178, 162, 144), (218, 206, 186), (255, 250, 236)))
    c.put(m * (np.abs(c.y - y + 13) < 1.6), (86, 110, 150), 0.8)
    solid(c, c.mask(lambda p: p.ellipse(x1 - 32, y - 25, 8, 2.4)), OAK, ink=LINE, ink_width=0.6)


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
    "toadstool_hearth": Piece(HEARTH, hearth, px=3),
    "toadstool_table": Piece((486, FLOOR_IN - 100, 634, FLOOR_IN), table),
    "toadstool_armchair": Piece((640, FLOOR_IN - 112, 762, FLOOR_IN), armchair),
    "toadstool_rug": Piece((366, FLOOR_IN - 4, 674, FLOOR_IN + 20), rug),
    "toadstool_loft": Piece((LOFT[0], LOFT[2] - 92, LOFT[1], LOFT[2] + 62), loft),
    "toadstool_stool": Piece((0, 0, 40, 36), stool),
    "toadstool_cookies": Piece((0, 0, 34, 17), cookies),
    "toadstool_shelf": Piece((876, FLOOR_IN - 160, 1044, FLOOR_IN), shelf),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]

# Reuse the existing room-space elevations in Scene Composer.
from ._district_props import scene_assets as _scene_assets, scene_frame as _scene_frame

SCENE_ASSETS = _scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return _scene_frame(PIECES, PAL, target, row, index, density)
