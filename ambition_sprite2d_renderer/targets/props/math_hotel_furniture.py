"""Hylbert's Hotel (Math dimension): the hotel's own furniture.

A set of pieces the guest rooms (`make_specs.py` `guest_room`) put together:
each piece stands alone in its own frame (the floor at its bottom), so a
room can place, leave out or swap it. The look is the hotel's: brass, dark
wood, claret and green, warm light; a grand, old-fashioned hotel.

- Beds: `math_hotel_bed_double_{claret,green}`, `math_hotel_bed_single_{blue,cream}`.
- By the bed: `math_hotel_nightstand`, `math_hotel_telephone` (on a
  nightstand or desk), `math_hotel_table_lamp`, `math_hotel_floor_lamp`.
- Along the walls: `math_hotel_wardrobe`, `math_hotel_washstand`,
  `math_hotel_radiator`, `math_hotel_writing_desk`, `math_hotel_desk_chair`,
  `math_hotel_armchair`.
- A guest's things: `math_hotel_luggage` (a suitcase on its rack),
  `math_hotel_trunk`.
- The staff's: `math_hotel_housekeeping_cart`.
- On the walls: `math_hotel_painting_{harbour,hylbert,proof}`,
  `math_hotel_window` (curtains for an arch of the wall), `math_hotel_night_court`
  (a scenery card behind the wall: the hotel's wings across the court).
- The walls: `math_hotel_wall_{claret,green,blue}`, a guest room's wall
  (320 x 352: ceiling to floor), one tile that repeats with no seam.
- Girdle's kitchen: `math_hotel_stove`, `math_hotel_dresser`,
  `math_hotel_kitchen_table`.
- Girdle's courtyard: `math_hotel_orange_tree_{round,tall}` (each in its
  terracotta planter), `math_hotel_courtyard_wall` (320 x 220: the masonry under
  the garden wall, the hotel's own wings beyond; it repeats in 320),
  `math_hotel_courtyard_ground` (320 x 64, terracotta, repeats in 160).
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._finish import bump, contour, curve, gloss, ornate_frame, relief, rod, smooth, solid
from ._hotel_surfaces import glazed_opening, infinity_path, molding, wash
from ._town_kit import box, mix, scale
from .eureka_props import Batch
from .math_town_terraces import PAL

BRASS = PAL["brass"]
BRASS_LIGHT = (240, 210, 130)
BRASS_DARK = (150, 110, 50)
WOOD = (110, 62, 44)
WOOD_DARK = (70, 38, 28)
WOOD_LIGHT = (160, 100, 64)
CLARET = (128, 30, 44)
GREEN = (44, 92, 70)
BLUE = (52, 74, 120)
CREAM = (236, 226, 200)
LINEN = (244, 238, 222)
IRON = (52, 50, 54)
MARBLE = (226, 222, 214)
LAMP = (255, 228, 168)
NIGHT = (34, 40, 70)
INK = (40, 24, 22)

#: Carved walnut, dark hollow to polished edge (`_finish.relief`).
WALNUT_CARVED = ((38, 20, 16), (78, 42, 30), (126, 74, 48), (178, 116, 76), (226, 172, 122))

QUILTS = {"claret": CLARET, "green": GREEN, "blue": BLUE, "cream": (214, 196, 160)}


def rect(c, x0, y0, x1, y1, colour, a=1.0):
    c.put(c.mask(box(x0, y0, x1, y1)), colour, a)


def shaded(c, x0, y0, x1, y1, colour, edge=2):
    """A block lit from above, with a contour; wood shows its grain."""
    wood = colour in (WOOD, WOOD_DARK, WOOD_LIGHT)
    solid(c, c.mask(box(x0, y0, x1, y1)), colour, ink=INK, ink_width=0.6, light=0.16, shade=0.24,
          lip=min(1.0, edge * 0.5), foot=min(1.0, edge * 0.5), grain=0.10 if wood else 0.0,
          grain_tag=("block", round(x0), round(y0)), grain_cells=(2.0, 16.0),
          vertical=(y1 - y0) > (x1 - x0) * 1.2)


def panel(c, x0, y0, x1, y1, colour=WOOD, *, tag=0):
    """A raised and fielded panel: a sunk border, dark above and lit below,
    round a field that stands up again."""
    rect(c, x0, y0, x1, y1, scale(colour, 0.52))
    rect(c, x0, y1 - 0.7, x1, y1, mix(colour, (255, 220, 180), 0.35), 0.8)
    rect(c, x1 - 0.7, y0, x1, y1, mix(colour, (255, 220, 180), 0.2), 0.7)
    tall = (y1 - y0) > (x1 - x0)
    solid(c, c.mask(box(x0 + 1.4, y0 + 1.4, x1 - 1.4, y1 - 1.4)), scale(colour, 0.86), light=0.12, shade=0.2,
          lip=0.5, foot=0.5, grain=0.10, grain_tag=("panel", tag), vertical=tall)
    solid(c, c.mask(box(x0 + 3.6, y0 + 3.6, x1 - 3.6, y1 - 3.6)), mix(colour, WOOD_LIGHT, 0.28), light=0.16, shade=0.2,
          lip=0.6, foot=0.6, grain=0.13, grain_tag=("field", tag), vertical=tall)


def pull(c, x, y, r=1.7):
    """A turned brass knob on its plate."""
    c.put(c.mask(lambda p: p.ellipse(x, y + 0.4, r + 0.7, r + 0.7)), INK)
    c.put(c.mask(lambda p: p.ellipse(x, y, r, r)), BRASS_DARK)
    c.put(c.mask(lambda p: p.ellipse(x - r * 0.12, y - r * 0.15, r * 0.75, r * 0.75)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(x - r * 0.35, y - r * 0.4, r * 0.32, r * 0.32)), (255, 244, 208))


def bail_pull(c, x, y, w=8.0):
    """A drawer's brass drop handle between two roses."""
    drop = curve([(x - w / 2, y), (x - w * 0.38, y + 2.2), (x, y + 2.9), (x + w * 0.38, y + 2.2), (x + w / 2, y)], closed=False)
    rod(c, drop, 0.9, BRASS, ink=INK, ink_width=0.35)
    for side in (-1, 1):
        pull(c, x + side * w / 2, y, 1.1)


def knob(c, x, y, r=1.8):
    pull(c, x, y, r)


def glow(c, x, y, rx, ry, amount=0.45):
    c.light(c.mask(lambda p: p.ellipse(x, y, rx, ry), blur=max(rx, ry) * 0.4), LAMP, amount)


# --- beds -----------------------------------------------------------------


def bed(c, w, h, quilt, *, double):
    """A bed in side view: a brass headboard at the west end, a lower
    footboard at the east, the mattress, the quilt turned down, a pillow."""
    g = h
    head_x1 = 12
    top = g - (h - 4)
    leg = 10
    mat_y0, mat_y1 = g - 52, g - 30
    # Frame: posts and rails in brass.
    for x0, x1, y0 in ((2, head_x1, top), (w - 12, w - 2, g - 62)):
        shaded(c, x0, y0, x1, g, BRASS_DARK, 1)
        rect(c, x0 + 2, y0, x0 + 4, g, BRASS_LIGHT, 0.6)
        c.put(c.mask(lambda p, x0=x0, x1=x1, y0=y0: p.ellipse((x0 + x1) / 2, y0, 6, 5)), BRASS)
    # The headboard's bars and arch.
    hb = c.mask(lambda p: p.arch(head_x1 - 1, top + 8, head_x1 + 14, mat_y0 + 2))
    c.put(hb, BRASS, 0.9)
    c.put(c.mask(box(head_x1 + 2, top + 14, head_x1 + 11, mat_y0 + 2)), WOOD_DARK, 0.85)
    # Side rail and legs.
    shaded(c, head_x1, mat_y1, w - 12, mat_y1 + 10, WOOD)
    rect(c, head_x1 + 4, g - leg, head_x1 + 10, g, WOOD_DARK)
    rect(c, w - 20, g - leg, w - 14, g, WOOD_DARK)
    # Mattress and sheet.
    rect(c, head_x1, mat_y0, w - 12, mat_y1, LINEN)
    rect(c, head_x1, mat_y1 - 3, w - 12, mat_y1, (210, 204, 190))
    # Pillow(s).
    for k in range(2 if double else 1):
        px = head_x1 + 10 + k * 6
        c.put(c.mask(lambda p, px=px: p.ellipse(px + 16, mat_y0 - 6 - k * 3, 18, 8)), LINEN)
        c.put(c.mask(lambda p, px=px: p.ellipse(px + 16, mat_y0 - 3 - k * 3, 16, 3)), (214, 208, 196), 0.6)
    # The quilt, turned down a hand's breadth below the pillows, hanging
    # over the side.
    qx0 = head_x1 + 50
    cover = c.mask(lambda p: p.poly([
        (qx0, mat_y0 - 4), (w - 12, mat_y0 - 4),
        (w - 10, mat_y1 + 16), (qx0 - 2, mat_y1 + 16),
    ]))
    c.paint(cover, c.ramp([(mat_y0 - 4, scale(quilt, 1.16)),
                           (mat_y1 - 1, quilt), (mat_y1 + 16, scale(quilt, .62))]))
    rect(c, qx0 - 8, mat_y0 - 5, qx0 + 4, mat_y1 + 16, LINEN)
    # Quilting: stitched diamonds.
    m = c.mask(box(qx0 + 4, mat_y0 - 2, w - 12, mat_y1 + 14))
    diamonds = np.abs((c.x - qx0) % 18 - 9) + np.abs((c.y - mat_y0) % 18 - 9)
    c.put(m * (np.abs(diamonds - 7) < .8), mix(quilt, (255, 230, 190), .35), .66)
    c.put(m * (diamonds < 1.2), mix(quilt, (255, 230, 190), .62), .8)
    rect(c, qx0 + 4, mat_y1 + 12, w - 12, mat_y1 + 14, scale(quilt, 0.7))


def bed_piece(quilt, double):
    w, h = (220, 100) if double else (170, 96)
    return Piece((0, 0, w, h), lambda c, _k: bed(c, w, h, QUILTS[quilt], double=double),
                 contacts=(("approach", (w / 2, h)), ("pillow", (39, h - 60)), ("foot", (w - 18, h - 55))))


# --- by the bed -----------------------------------------------------------


def nightstand(c, _k):
    w, h = 44, 50
    shaded(c, 2, 4, w - 2, 10, WOOD_LIGHT)
    shaded(c, 4, 10, w - 4, h - 6, WOOD)
    rect(c, 7, 14, w - 7, 26, WOOD_DARK, 0.5)
    knob(c, w / 2, 20)
    rect(c, 7, 30, w - 7, h - 10, WOOD_DARK, 0.35)
    rect(c, 5, h - 6, 9, h, WOOD_DARK)
    rect(c, w - 9, h - 6, w - 5, h, WOOD_DARK)


def telephone(c, _k):
    """A desk telephone in black Bakelite: the flared body, a brass dial with
    its ten finger holes, the handset across the cradle, a cloth cord."""
    w, h = 30, 24
    black, sheen = (44, 42, 50), (150, 152, 168)
    cx = w / 2
    cord = curve([(5.6, h - 16), (2.2, h - 11), (4.6, h - 7), (1.8, h - 3.2), (6, h - 1.4)], closed=False)
    c.put(c.mask(lambda p: p.line(cord, 1.5)), INK)
    c.put(c.mask(lambda p: p.line(cord, 0.8)), (138, 84, 60))
    body = smooth(c, [(cx - 5, h - 15), (cx + 5, h - 15), (cx + 7, h - 10), (cx + 11, h - 2.6), (cx + 11, h - 0.6), (cx + 11, h - 0.6),
                      (cx - 11, h - 0.6), (cx - 11, h - 0.6), (cx - 11, h - 2.6), (cx - 7, h - 10)])
    solid(c, body, black, ink=INK, ink_width=0.6, light=0.24, shade=0.4, lip=0.5, foot=0.6)
    gloss(c, c.mask(lambda p: p.line([(cx - 6.4, h - 11), (cx - 9.4, h - 4)], 0.8)), sheen, 0.8, 0.35)
    # The cradle's prongs hold the handset.
    for side in (-1, 1):
        rod(c, [(cx + side * 3.6, h - 14.4), (cx + side * 4.6, h - 18.4)], 1.1, BRASS, ink=INK, ink_width=0.35)
    # The dial: a brass ring, a cream plate under black finger holes, a hub.
    dy = h - 7.2
    c.put(c.mask(lambda p: p.ellipse(cx, dy, 6.0, 5.6)), INK)
    disc = c.mask(lambda p: p.ellipse(cx, dy, 5.5, 5.1))
    relief(c, disc, bump(c, cx, dy, 6.4, 6.0, 1.7))
    holes = [(cx + 3.7 * math.cos(a), dy + 3.4 * math.sin(a)) for a in np.linspace(-2.5, 2.5, 10)]
    c.put(c.mask(lambda p: [p.ellipse(x, y, 0.85, 0.8) for x, y in holes]), (58, 34, 24))
    c.put(c.mask(lambda p: [p.ellipse(x + 0.1, y + 0.15, 0.5, 0.45) for x, y in holes]), CREAM)
    c.put(c.mask(lambda p: p.ellipse(cx, dy, 1.8, 1.7)), CREAM)
    c.put(c.mask(lambda p: p.line(infinity_path(cx, dy, 1.2, 0.55), 0.35)), CLARET)
    # The handset: two cups on a bowed grip.
    grip = curve([(4.4, h - 18.8), (9, h - 21.4), (cx, h - 22), (w - 9, h - 21.4), (w - 4.4, h - 18.8)], closed=False)
    c.put(c.mask(lambda p: p.line(grip, 4.0)), INK)
    c.put(c.mask(lambda p: p.line(grip, 2.9)), black)
    c.put(c.mask(lambda p: p.line([(x, y - 0.8) for x, y in grip[4:-4]], 0.6)), sheen, 0.85)
    for x in (4.6, w - 4.6):
        cup = smooth(c, [(x - 3.4, h - 19.6), (x, h - 20.8), (x + 3.4, h - 19.6), (x + 3.9, h - 16.2), (x + 2.6, h - 15), (x - 2.6, h - 15), (x - 3.9, h - 16.2)])
        solid(c, cup, black, ink=INK, ink_width=0.5, light=0.3, shade=0.35, lip=0.4, foot=0)
        rect(c, x - 3.3, h - 16.6, x + 3.3, h - 15.9, BRASS)


def table_lamp(c, _k):
    w, h = 32, 48
    c.put(c.mask(lambda p: p.ellipse(w / 2, h - 2, 9, 2.5)), BRASS_DARK)
    rect(c, w / 2 - 1.5, 20, w / 2 + 1.5, h - 2, BRASS)
    c.put(c.mask(lambda p: p.ellipse(w / 2, 30, 4, 5)), BRASS)
    shade = c.mask(lambda p: p.poly([(9, 4), (w - 9, 4), (w - 2, 22), (2, 22)]))
    c.put(shade, (240, 216, 170))
    c.put(shade * ((c.x.astype(np.int32) % 4) < 1).astype(np.float32), (210, 180, 130), 0.6)
    glow(c, w / 2, 18, 14, 10, 0.4)


def floor_lamp(c, _k):
    w, h = 44, 150
    c.put(c.mask(lambda p: p.ellipse(w / 2, h - 3, 13, 3)), BRASS_DARK)
    rect(c, w / 2 - 1.5, 30, w / 2 + 1.5, h - 3, BRASS)
    for y in (60, 100):
        c.put(c.mask(lambda p, y=y: p.ellipse(w / 2, y, 3.5, 2.5)), BRASS_LIGHT)
    shade = c.mask(lambda p: p.poly([(12, 6), (w - 12, 6), (w - 2, 32), (2, 32)]))
    c.put(shade, (240, 216, 170))
    rect(c, 2, 29, w - 2, 32, CLARET)
    rect(c, 12, 6, w - 12, 8, CLARET)
    glow(c, w / 2, 28, 22, 14, 0.45)


# --- along the walls ------------------------------------------------------


def wardrobe(c, _k):
    w, h = 96, 182
    # Crown, body, plinth.
    shaded(c, 0, 0, w, 10, WOOD_DARK)
    c.put(c.mask(lambda p: p.arch(w / 2 - 22, -6, w / 2 + 22, 10)), WOOD_DARK)
    knob(c, w / 2, 2, 2.5)
    shaded(c, 4, 10, w - 4, h - 12, WOOD)
    shaded(c, 2, h - 12, w - 2, h - 4, WOOD_DARK)
    rect(c, 6, h - 4, 12, h, WOOD_DARK)
    rect(c, w - 12, h - 4, w - 6, h, WOOD_DARK)
    c.tone(c.mask(box(4, 10, w - 4, h - 12)) * (c.noise(("wardrobe", "grain"), 3, 30, 2) - 0.5), 0.18)
    # Two doors: raised panels; the east one a long mirror.
    for x0 in (8, w / 2 + 2):
        rect(c, x0, 16, x0 + w / 2 - 10, h - 18, WOOD_DARK, 0.4)
    rect(c, 12, 22, w / 2 - 6, h - 24, WOOD_LIGHT, 0.25)
    rect(c, w / 2 + 6, 22, w - 12, h - 24, BRASS_DARK)
    mirror = c.mask(box(w / 2 + 8, 24, w - 14, h - 26))
    c.put(mirror, (150, 160, 172))
    c.put(c.mask(lambda p: p.poly([(w / 2 + 10, 24), (w / 2 + 22, 24), (w / 2 + 8, 70), (w / 2 + 8, 52)])) * mirror, (220, 228, 236), 0.6)
    rect(c, w / 2 - 1, 14, w / 2 + 1, h - 16, WOOD_DARK)
    knob(c, w / 2 - 6, h / 2)
    knob(c, w / 2 + 6, h / 2)


def towel_hung(c, x0, x1, y0, y1, colour, stripe):
    """A towel over a rail: soft folds, a woven stripe, a fringe."""
    m = smooth(c, [(x0, y0), (x0, y0), (x1, y0), (x1, y0), (x1 + 0.6, (y0 + y1) / 2), (x1 - 0.2, y1), (x1 - 0.2, y1),
                   (x0 + 0.4, y1 + 0.6), (x0 + 0.4, y1 + 0.6), (x0 - 0.5, (y0 + y1) / 2)])
    solid(c, m, colour, ink=scale(colour, 0.4), ink_width=0.5, light=0.2, shade=0.18, lip=0.6, foot=0)
    span = x1 - x0
    c.tone(m * np.sin((c.x - x0) / span * math.tau * 1.6 + 0.6), 0.10)
    for y in (y1 - 6.6, y1 - 4.6):
        c.put(m * c.mask(box(x0 - 2, y, x1 + 2, y + 1.0)), stripe, 0.85)
    c.put(c.mask(lambda p: [p.line([(x, y1), (x, y1 + 1.9)], 0.4) for x in np.arange(x0 + 0.8, x1 - 0.2, 1.1)]), scale(colour, 0.86))


def washstand(c, _k):
    """A marble-topped washstand: the oval mirror in its gilt rim on a carved
    back, brass taps over the basin, two panelled doors, and
    a towel on the rail."""
    w, h = 84, 150
    g = h
    top = g - 62
    cx = w / 2
    # The back: shoulders swept up to a crest round the mirror.
    back = smooth(c, [(9, top), (9, top), (9, 46), (11, 30), (17, 16), (28, 7), (cx - 7, 4), (cx, 1.4), (cx + 7, 4), (w - 28, 7), (w - 17, 16),
                      (w - 11, 30), (w - 9, 46), (w - 9, top), (w - 9, top)])
    solid(c, back, WOOD, ink=INK, light=0.24, shade=0.3, lip=1.0, foot=0, grain=0.14, grain_tag=("washstand", "back"), vertical=True)
    rim = np.clip(back - c.soften(back, 1.6), 0, 1) * back
    c.tone(rim, 0.25)
    # The crest: a leaf either side of a shell.
    crest = np.zeros_like(back)
    for a in (-1.2, -0.6, 0.0, 0.6, 1.2):
        crest = np.maximum(crest, bump(c, cx + math.sin(a) * 4.2, 6.4 - math.cos(a) * 2.2, 3.4, 1.1, 2.4, math.atan2(-math.cos(a), math.sin(a))))
    leaf = np.clip(crest * 2.5, 0, 1)
    contour(c, leaf, INK, 0.4)
    relief(c, leaf, crest)
    # Mirror: a gilt rim, silvered glass with two slanting reflections.
    my = 37.0
    outer = c.mask(lambda p: p.ellipse(cx, my, 22, 28))
    glass = c.mask(lambda p: p.ellipse(cx, my, 18.4, 24.4))
    contour(c, outer, INK, 0.6)
    r = np.sqrt(((c.x - cx) / 22) ** 2 + ((c.y - my) / 28) ** 2)
    height = np.interp(r, [0.82, 0.87, 0.93, 0.97, 1.0], [0.4, 1.5, 1.0, 1.9, 0.4]).astype(np.float32)
    beads = np.zeros_like(height)
    for a in np.linspace(0, math.tau, 48, endpoint=False):
        beads = np.maximum(beads, bump(c, cx + 19.6 * math.cos(a), my + 25.4 * math.sin(a), 0.8, height=2.2))
    relief(c, outer, np.maximum(height, beads))
    c.paint(glass, c.ramp([(my - 24, (204, 220, 228)), (my, (150, 170, 186)), (my + 24, (92, 108, 128))]))
    c.put(c.mask(lambda p: (p.poly([(cx - 20, my + 6), (cx + 4, my - 26), (cx + 11, my - 26), (cx - 20, my + 16)]),
                            p.poly([(cx - 14, my + 20), (cx + 18, my - 18), (cx + 20, my - 16), (cx - 11, my + 23)]))) * glass, (246, 250, 252), 0.42)
    c.tone(np.clip(glass - c.soften(glass, 1.4) * 1.0, 0, 1) * glass, -0.9)
    # Splashback tiles: marble with a claret line.
    solid(c, c.mask(box(13, top - 17, w - 13, top)), MARBLE, ink=INK, ink_width=0.6, light=0.2, shade=0.2, lip=0.7, foot=0)
    for x in np.arange(13 + 9.7, w - 14, 9.7):
        rect(c, x, top - 16.4, x + 0.5, top, (164, 158, 152), 0.8)
    rect(c, 13, top - 13.4, w - 13, top - 12.4, CLARET, 0.75)
    # Stand: two panelled doors between posts, on turned feet.
    shaded(c, 5, top + 8, w - 5, g - 6, WOOD)
    panel(c, 13, top + 20, cx - 1.6, g - 11, WOOD, tag="w")
    panel(c, cx + 1.6, top + 20, w - 13, g - 11, WOOD, tag="e")
    rect(c, cx - 0.4, top + 18, cx + 0.4, g - 9, INK)
    pull(c, cx - 4.6, top + 36, 1.4)
    pull(c, cx + 4.6, top + 36, 1.4)
    shaded(c, 3, g - 8, w - 3, g - 4.4, WOOD_DARK)
    for x in (10, w - 10):
        solid(c, c.mask(lambda p, x=x: (p.ellipse(x, g - 2.4, 4.0, 2.3), p.rect(x - 2.6, g - 1.6, x + 2.6, g))), WOOD_DARK, ink=INK, ink_width=0.4, light=0.3, shade=0.3, lip=0, foot=0)
    # The towel rail on its two brackets.
    tube(c, [(4, top + 14.6), (w - 4, top + 14.6)], 1.7)
    for x in (6, w - 6):
        pull(c, x, top + 14.6, 1.7)
    towel_hung(c, w - 34, w - 18, top + 13.6, top + 38, LINEN, CLARET)
    # Marble top, moulded, and veined on the slant.
    slab = c.mask(lambda p: (p.rect(1, top, w - 1, top + 5), p.rect(3, top + 5, w - 3, top + 8.4)))
    solid(c, slab, MARBLE, ink=INK, light=0.3, shade=0.22, lip=1.0, foot=0.8)
    rect(c, 3, top + 5, w - 3, top + 5.8, (150, 146, 142), 0.8)
    rng = c.rand("vein")
    for _ in range(7):
        x = rng.uniform(4, w - 6)
        vein = curve([(x, top + 0.8), (x + rng.uniform(1, 4), top + 3), (x + rng.uniform(4, 9), top + 7.6)], closed=False)
        c.put(c.mask(lambda p, vein=vein: p.line(vein, 0.4)) * slab, (148, 148, 158), 0.6)
    # The basin stands on the slab; the taps and spout behind it.
    for x in (cx - 13, cx + 13):
        tube(c, [(x, top - 1), (x, top - 8)], 2.0)
        tube(c, [(x - 3, top - 9), (x + 3, top - 9)], 1.4)
        c.put(c.mask(lambda p, x=x: p.ellipse(x, top - 9, 1.3, 1.3)), CREAM)
    tube(c, curve([(cx, top - 3), (cx, top - 9), (cx + 2.4, top - 11.6), (cx + 5, top - 10.4), (cx + 5.6, top - 7.4)], closed=False), 2.0)
    bowl = smooth(c, [(cx - 21, top - 5), (cx - 21, top - 5), (cx + 21, top - 5), (cx + 21, top - 5), (cx + 17, top - 1.4), (cx + 9, top + 0.8), (cx - 9, top + 0.8), (cx - 17, top - 1.4)])
    solid(c, bowl, (238, 238, 234), ink=INK, ink_width=0.6, light=0.2, shade=0.24, lip=0.8, foot=0.5)
    c.put(c.mask(lambda p: p.line(curve([(cx - 17, top - 2.8), (cx, top - 1.4), (cx + 17, top - 2.8)], closed=False), 0.6)) * bowl, (64, 96, 146), 0.9)
    c.put(c.mask(lambda p: p.ellipse(cx, top - 5, 20.4, 1.2)), (176, 192, 202))
    # A cake of soap in its dish.
    solid(c, c.mask(lambda p: p.ellipse(13.4, top - 1.2, 4.6, 1.3)), BRASS, ink=INK, ink_width=0.4, light=0.4, shade=0.3, lip=0, foot=0)
    solid(c, smooth(c, [(10.4, top - 1.6), (11, top - 3.6), (16, top - 3.6), (16.6, top - 1.6)]), (226, 178, 184), ink=INK, ink_width=0.35, light=0.35, shade=0.2, lip=0, foot=0)


def radiator(c, _k):
    """A cast-iron radiator, its fins painted cream, a brass valve."""
    w, h = 80, 56
    rect(c, 2, h - 8, w - 2, h - 4, (180, 170, 150))
    for k, x in enumerate(range(6, w - 6, 9)):
        c.put(c.mask(lambda p, x=x: p.poly([(x, 8), (x + 7, 8), (x + 7, h - 6), (x, h - 6)])), CREAM)
        rect(c, x + 5, 8, x + 7, h - 6, (190, 180, 160))
        c.put(c.mask(lambda p, x=x: p.ellipse(x + 3.5, 8, 3.5, 2.5)), CREAM)
    rect(c, 4, 14, w - 4, 16, (190, 180, 160))
    rect(c, 4, h - 14, w - 4, h - 12, (190, 180, 160))
    rect(c, 8, h - 4, 12, h, IRON)
    rect(c, w - 12, h - 4, w - 8, h, IRON)
    c.put(c.mask(lambda p: p.ellipse(w - 4, h - 18, 3.5, 3.5)), BRASS)


def writing_desk(c, _k):
    """A writing desk: a leather top, a drawer, a letter rack with hotel
    paper and an inkwell."""
    w, h = 124, 84
    g = h
    top = g - 50
    # Letter rack.
    shaded(c, 12, top - 26, 56, top, WOOD_DARK)
    for x in (18, 28, 38):
        rect(c, x, top - 30, x + 8, top - 6, LINEN)
    rect(c, 12, top - 12, 56, top, WOOD)
    # Inkwell and pen.
    c.put(c.mask(lambda p: p.ellipse(80, top - 4, 5, 4)), (40, 50, 80))
    rect(c, 78, top - 12, 79, top - 4, (230, 230, 230))
    # Top, drawer, legs.
    shaded(c, 0, top, w, top + 6, WOOD_DARK)
    rect(c, 6, top + 1, w - 6, top + 4, GREEN, 0.9)
    shaded(c, 6, top + 6, w - 6, top + 20, WOOD)
    knob(c, w / 2, top + 13)
    for x in (8, w - 16):
        c.put(c.mask(lambda p, x=x: p.poly([(x, top + 20), (x + 8, top + 20), (x + 6, g), (x + 2, g)])), WOOD)


def turned_leg(c, x, top, g, colour=WOOD, width=2.6):
    """A turned leg: a block at the top, beads, a taper to a small foot."""
    block = c.mask(box(x - width, top, x + width, top + 5))
    solid(c, block, colour, ink=INK, ink_width=0.6, light=0.3, shade=0.3, lip=0.5, foot=0)
    shaft = c.mask(lambda p: p.poly([(x - width * 0.8, top + 5), (x + width * 0.8, top + 5),
                                     (x + width * 0.45, g - 2), (x - width * 0.45, g - 2)]))
    solid(c, shaft, colour, ink=INK, ink_width=0.6, light=0.2, shade=0.35, lip=0, foot=0)
    for t in (0.18, 0.55):
        y = top + 5 + (g - top - 7) * t
        bead = c.mask(lambda p, y=y: p.ellipse(x, y, width * 1.05, 1.4))
        solid(c, bead, colour, ink=INK, ink_width=0.5, light=0.4, shade=0.3, lip=0.5, foot=0)
    rect(c, x - width * 0.3, top + 6, x - width * 0.05, g - 4, mix(colour, (255, 230, 190), 0.35), 0.6)
    c.put(c.mask(lambda p: p.ellipse(x, g - 1.4, width * 0.7, 1.4)), scale(colour, 0.6))


def desk_chair(c, _k):
    """A balloon-back desk chair in walnut, turned three-quarters to the
    east: an open carved oval over a claret pad, a stuffed seat with brass
    nails, turned legs in front and splayed legs behind."""
    w, h = 46, 86
    g = h
    seat = g - 34
    far = scale(WOOD, 0.74)
    # Back legs, splayed west, and the far front leg, all in the seat's shade.
    for pts in ([(8, seat + 5), (12, seat + 5), (9.4, g - 12), (6.6, g - 2.5), (3.8, g - 2.5), (6.4, g - 14)],
                [(22, seat + 4), (25.4, seat + 4), (24.2, g - 14), (22.4, g - 7), (20, g - 7), (21.4, g - 16)]):
        solid(c, smooth(c, pts), far, ink=INK, ink_width=0.6, light=0.1, shade=0.4, lip=0, foot=0)
    turned_leg(c, w - 5.4, seat + 4, g - 5, far, 2.0)
    # Stretchers.
    rod(c, [(8, g - 14), (24.6, g - 11.6)], 1.7, WOOD_DARK, ink=INK, ink_width=0.4)
    rod(c, [(28, g - 11.6), (w - 5.4, g - 15)], 1.5, WOOD_DARK, ink=INK, ink_width=0.4)
    # The balloon back: an open hoop, foreshortened, leaning west.
    lean = 0.14
    cy, rx, ry = 24.0, 11.0, 17.5
    hoop_cx = 14.6

    def oval(k, dx=0.0):
        return [(hoop_cx + dx + rx * k * math.cos(a) - lean * ry * k * math.sin(a) * -1, cy + (ry - (1 - k) * rx) * math.sin(a))
                for a in np.linspace(0, math.tau, 48, endpoint=False)]

    outer = c.mask(lambda p: p.poly(oval(1.0)))
    inner = c.mask(lambda p: p.poly(oval(0.70, 0.3)))
    # Stiles from the hoop to the seat.
    for pts in ([(9.6, 36), (14, 39), (14.4, seat + 1), (9.4, seat + 1)], [(19, 39.6), (23.4, 36), (24.4, seat), (20.4, seat)]):
        solid(c, smooth(c, pts), WOOD, ink=INK, ink_width=0.6, light=0.2, shade=0.35, lip=0, foot=0)
    hoop = np.clip(outer - inner, 0, 1)
    solid(c, hoop, WOOD, ink=INK, ink_width=0.7, light=0.42, shade=0.3, lip=0.8, foot=0.8, grain=0.14, grain_tag=("chair", "hoop"), vertical=True)
    # The stuffed medallion inside it, held by carved scrolls.
    for y in (cy - 10.6, cy + 10.6):
        for side in (-1, 1):
            scroll = curve([(hoop_cx + 0.3, y), (hoop_cx + side * 2.6, y + (1.6 if y < cy else -1.6)), (hoop_cx + side * 4.4, y - (0.6 if y < cy else -0.6))], closed=False)
            rod(c, scroll, 1.5, WOOD_LIGHT, ink=INK, ink_width=0.4)
    pad = c.mask(lambda p: p.ellipse(hoop_cx + 0.3, cy, 5.6, 8.8))
    contour(c, pad, INK, 0.6)
    solid(c, pad, CLARET, light=0.34, shade=0.42, lip=0, foot=0)
    gloss(c, c.mask(lambda p: p.ellipse(hoop_cx - 1.4, cy - 4, 1.4, 3)), mix(CLARET, (255, 220, 210), 0.5), 0.6, 0.6)
    c.put(c.mask(lambda p: [p.ellipse(hoop_cx + 0.3 + 5.1 * math.cos(a), cy + 8.3 * math.sin(a), 0.6, 0.6) for a in np.linspace(0, math.tau, 22, endpoint=False)]), BRASS_LIGHT)
    pull(c, hoop_cx + 0.3, cy, 0.9)
    # The crest: a carved leaf on the hoop.
    crest = np.zeros_like(pad)
    crest_x = hoop_cx - lean * ry
    for a in (-1.1, -0.55, 0.0, 0.55, 1.1):
        crest = np.maximum(crest, bump(c, crest_x + math.sin(a) * 3.0, 6.6 - math.cos(a) * 1.8, 2.8, 1.0, 2.0, math.atan2(-math.cos(a), math.sin(a))))
    leaf = np.clip(crest * 2.5, 0, 1)
    contour(c, leaf, INK, 0.45)
    relief(c, leaf, crest, WALNUT_CARVED)
    # The seat, seen a little from above: rail, pad, nails.
    rail = smooth(c, [(5.6, seat), (5.6, seat), (27, seat + 3.4), (27, seat + 3.4), (w - 2, seat - 0.6), (w - 2, seat - 0.6), (w - 2.4, seat + 4),
                      (w - 2.4, seat + 4), (27, seat + 8.4), (27, seat + 8.4), (6.4, seat + 4.8), (6.4, seat + 4.8)])
    solid(c, rail, WOOD, ink=INK, light=0.28, shade=0.35, lip=0, foot=0.6, grain=0.12, grain_tag=("chair", "rail"))
    c.tone(rail * (c.x > 27), -0.2)
    pad = smooth(c, [(5.4, seat + 0.4), (7.6, seat - 4.2), (16, seat - 6.4), (30, seat - 6.2), (w - 6, seat - 4.6), (w - 1.8, seat - 0.8),
                     (36, seat + 2.4), (27, seat + 4.0), (15, seat + 2.6)])
    solid(c, pad, CLARET, ink=INK, light=0.38, shade=0.34, lip=0.8, foot=0)
    gloss(c, smooth(c, [(12, seat - 3.8), (20, seat - 5), (30, seat - 4.4), (22, seat - 2.6)]), mix(CLARET, (255, 220, 210), 0.5), 0.5, 1.0)
    nails = [(5.9 + (27 - 5.9) * t, seat + 1.2 + 3.4 * t) for t in np.linspace(0.04, 1, 9)]
    nails += [(27 + (w - 29.4) * t, seat + 4.6 - 4.2 * t) for t in np.linspace(0.14, 0.96, 6)]
    c.put(c.mask(lambda p: [p.ellipse(x, y, 0.75, 0.75) for x, y in nails]), BRASS_LIGHT)
    # The near front leg.
    turned_leg(c, 27, seat + 7.4, g, WOOD, 2.6)


def tufting(c, m, x0, y0, x1, y1, colour, step=7.0):
    """Buttoned upholstery: diamond creases between brass-dark buttons."""
    u = (c.x - x0) / step
    v = (c.y - y0) / step
    crease = np.minimum(np.abs(((u + v) % 1.0) - 0.5), np.abs(((u - v) % 1.0) - 0.5))
    c.put(m * np.clip(1.0 - crease * 9.0, 0, 1), scale(colour, 0.62), 0.55)
    c.put(m * np.clip(1.0 - np.abs(crease - 0.1) * 12.0, 0, 1), mix(colour, (255, 220, 210), 0.25), 0.3)
    buttons = [(x0 + (i + 0.5 * (j % 2)) * step, y0 + j * step) for j in range(int((y1 - y0) / step) + 1)
               for i in range(int((x1 - x0) / step) + 1)]
    c.put(c.mask(lambda p: [p.ellipse(x, y, 1.1, 1.1) for x, y in buttons]) * m, scale(colour, 0.45))


def cabriole(c, x, top, g, *, east=True, colour=WOOD):
    """A cabriole leg: a full knee, a slim ankle, its foot in a brass cup."""
    d = 1 if east else -1
    k = (g - top) / 16.0
    pts = [(x - d * 4, top), (x - d * 4, top), (x + d * 3.4, top), (x + d * 5.2, top + 3.4 * k), (x + d * 3.4, top + 7.4 * k), (x + d * 1.8, top + 11 * k),
           (x + d * 3.2, g - 2.4), (x + d * 3.2, g - 2.4), (x - d * 0.6, g - 2.4), (x - d * 0.6, g - 2.4), (x - d * 0.8, top + 9.6 * k), (x - d * 1.6, top + 5 * k)]
    solid(c, smooth(c, pts), colour, ink=INK, ink_width=0.7, light=0.42, shade=0.34, lip=0.6, foot=0)
    shell = np.zeros_like(c.x)
    for a in (-0.7, 0.0, 0.7):
        shell = np.maximum(shell, bump(c, x + d * 1.4 + math.sin(a) * 1.8, top + 3.2 * k + math.cos(a) * 1.2, 2.2, 0.8, 1.6, math.atan2(math.cos(a), math.sin(a))))
    relief(c, np.clip(shell * 2.5, 0, 1), shell, WALNUT_CARVED)
    cup = c.mask(lambda p: p.ellipse(x + d * 1.4, g - 1.7, 3.4, 1.7))
    contour(c, cup, INK, 0.4)
    relief(c, cup, bump(c, x + d * 1.4, g - 1.7, 3.9, 2.1, 1.6))


def armchair(c, _k):
    """A claret velvet wing armchair, turned to the east: a deep-buttoned
    back under a rolled crest, the wings swept forward, a plump cushion, a
    scroll arm with its nailed front, cabriole legs in brass cups."""
    w, h = 82, 80
    g = h
    rail_top, rail_bot = g - 29, g - 15
    velvet = CLARET
    pale = mix(velvet, (255, 206, 196), 0.42)
    # Back leg, behind everything.
    cabriole(c, 13, rail_bot - 1, g, east=False)
    # The back, buttoned; its far wing shows past its edge.
    back = smooth(c, [(8, rail_bot), (8, rail_bot), (4.6, 40), (4, 22), (7, 9), (15, 3.4), (27, 2.6), (36, 7), (40, 18), (42, rail_top), (42, rail_bot), (42, rail_bot)])
    solid(c, back, scale(velvet, 0.92), ink=INK, light=0.2, shade=0.46, lip=0, foot=0)
    tufting(c, back * (c.y > 9), 11, 14, 42, rail_top + 4, scale(velvet, 0.92), 7.6)
    c.tone(back * np.clip(1.0 - (c.x - 4) / 6.0, 0, 1), -0.35)
    crest = smooth(c, [(5, 17), (6, 9.4), (13, 3.2), (26, 1.8), (36, 5.8), (40, 14), (35, 10.4), (26, 8), (15, 9), (9, 13.6)])
    solid(c, crest, mix(velvet, (255, 210, 200), 0.10), ink=scale(velvet, 0.4), ink_width=0.4, light=0.42, shade=0.35, lip=0.7, foot=0)
    # The near wing.
    wing = smooth(c, [(34, 5.6), (43, 7), (50, 14), (52, 24), (49, 35), (44, 42), (38, 45), (37, 34), (38, 20)])
    solid(c, wing, velvet, ink=INK, light=0.32, shade=0.38, lip=0.8, foot=0)
    welt = curve([(37, 7.6), (43.4, 9.6), (48.4, 16), (49.8, 24.6), (47, 34), (42.6, 40.4)], closed=False)
    c.put(c.mask(lambda p: p.line(welt, 0.7)), pale, 0.7)
    gloss(c, smooth(c, [(42, 13), (46, 19), (46, 28), (43, 30), (42, 20)]), pale, 0.4, 1.6)
    # The cushion: plump, piped along its edge.
    seat = smooth(c, [(34, rail_top - 9), (46, rail_top - 12.4), (62, rail_top - 12), (w - 10, rail_top - 9.6), (w - 8.4, rail_top - 5),
                      (w - 11, rail_top + 0.6), (52, rail_top + 1.6), (35, rail_top + 1)])
    solid(c, seat, mix(velvet, (255, 210, 200), 0.06), ink=INK, light=0.36, shade=0.38, lip=1.0, foot=0)
    c.put(c.mask(lambda p: p.line(curve([(36, rail_top - 4.6), (52, rail_top - 5.4), (w - 9.6, rail_top - 4.6)], closed=False), 0.6)), pale, 0.7)
    # The seat rail.
    rail = smooth(c, [(8, rail_top + 1), (8, rail_top + 1), (w - 9, rail_top + 1), (w - 9, rail_top + 1), (w - 8, rail_bot), (w - 8, rail_bot),
                      (w / 2, rail_bot + 0.8), (8.6, rail_bot), (8.6, rail_bot)])
    solid(c, rail, scale(velvet, 0.94), ink=INK, light=0.12, shade=0.4, lip=0.6, foot=0)
    # The arm: a side panel under a roll, which ends in a pleated scroll.
    arm = smooth(c, [(37, rail_top - 8), (52, rail_top - 10), (w - 16, rail_top - 12), (w - 7, rail_top - 10), (w - 8.4, rail_top - 2), (w - 7.4, rail_bot),
                     (w - 7.4, rail_bot), (38, rail_bot), (38, rail_bot)])
    solid(c, arm, velvet, ink=INK, light=0.16, shade=0.42, lip=0, foot=0)
    roll = smooth(c, [(37, rail_top - 8), (38.6, rail_top - 13.6), (48, rail_top - 15), (62, rail_top - 17), (w - 10, rail_top - 18.4), (w - 5, rail_top - 15),
                      (w - 6, rail_top - 9.6), (62, rail_top - 8.6), (46, rail_top - 6.4)])
    solid(c, roll, mix(velvet, (255, 210, 200), 0.08), ink=INK, light=0.46, shade=0.36, lip=0.9, foot=0)
    gloss(c, c.mask(lambda p: p.line(curve([(44, rail_top - 12.6), (58, rail_top - 14.4), (w - 14, rail_top - 16)], closed=False), 1.0)), pale, 0.6, 0.8)
    front = smooth(c, [(w - 13.4, rail_top - 11), (w - 12.4, rail_top - 17), (w - 7.4, rail_top - 18.8), (w - 2.6, rail_top - 15.6), (w - 3, rail_top - 10.4), (w - 6, rail_top - 5),
                       (w - 5.6, rail_bot - 2), (w - 7, rail_bot + 0.6), (w - 12, rail_bot + 0.6), (w - 12.6, rail_top)])
    solid(c, front, scale(velvet, 0.96), ink=INK, light=0.34, shade=0.42, lip=0.8, foot=0)
    ex, ey = w - 7.8, rail_top - 13
    for k in range(9):
        a = math.tau * k / 9
        c.put(c.mask(lambda p, a=a: p.line([(ex + 1.4 * math.cos(a), ey + 1.4 * math.sin(a)), (ex + 3.9 * math.cos(a), ey + 4.3 * math.sin(a))], 0.45)) * front, scale(velvet, 0.55))
    pull(c, ex, ey, 1.1)
    c.put(c.mask(lambda p: [p.ellipse(w - 9.2, y, 0.85, 0.85) for y in np.arange(rail_top - 5.4, rail_bot - 1, 2.6)]), BRASS_LIGHT)
    xs = np.arange(11, w - 14, 2.9)
    c.put(c.mask(lambda p: [p.ellipse(x, rail_bot - 2.4, 0.95, 0.95) for x in xs]), BRASS_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x - 0.15, rail_bot - 2.6, 0.65, 0.65) for x in xs]), BRASS_LIGHT)
    # The walnut base and the front leg.
    solid(c, c.mask(box(9.4, rail_bot + 0.2, w - 8.4, rail_bot + 2.4)), WOOD_DARK, ink=INK, ink_width=0.4, light=0.35, shade=0.2, lip=0.4, foot=0)
    cabriole(c, w - 13, rail_bot + 1, g, east=True)


# --- a guest's things -----------------------------------------------------


def luggage(c, _k):
    """A suitcase on a folding brass luggage rack: the rack's legs crossed,
    its straps, a leather case with brass corners and a hotel label."""
    w, h = 84, 80
    g = h
    rail = g - 30
    for (a, b) in ((10, w - 10), (w - 10, 10)):
        c.put(c.mask(lambda p, a=a, b=b: p.line([(a, g), (b, rail)], 1.6)), BRASS)
    rect(c, 4, rail - 2, w - 4, rail + 2, WOOD_DARK)
    for x in (18, w - 22):
        rect(c, x, rail - 3, x + 4, rail + 3, CLARET)
    # The case.
    case = (6, rail - 44, w - 6, rail - 2)
    shaded(c, *case, (120, 72, 40))
    rect(c, case[0], case[1] + 18, case[2], case[1] + 21, (90, 52, 30))
    for (x, y) in ((case[0], case[1]), (case[2] - 6, case[1]), (case[0], case[3] - 6), (case[2] - 6, case[3] - 6)):
        rect(c, x, y, x + 6, y + 6, BRASS)
    rect(c, w / 2 - 10, case[1] - 6, w / 2 + 10, case[1] - 3, (60, 36, 24))
    rect(c, w / 2 - 12, case[1] - 4, w / 2 - 9, case[1], (60, 36, 24))
    rect(c, w / 2 + 9, case[1] - 4, w / 2 + 12, case[1], (60, 36, 24))
    # A hotel label: a cream oval with the infinity on it.
    c.put(c.mask(lambda p: p.ellipse(28, case[1] + 30, 10, 6)), CREAM)
    pts = [(28 + 6 * math.cos(t), case[1] + 30 + 2.2 * math.sin(2 * t)) for t in np.linspace(0, math.tau, 40)]
    c.put(c.mask(lambda p: p.line(pts, 0.9)), CLARET)


def label_sticker(c, x, y, rx, ry, ground, ink, draw, *, turn=0.0):
    """A hotel's luggage label, pasted a little crooked."""
    ca, sa = math.cos(turn), math.sin(turn)

    def at(u, v):
        return (x + u * ca - v * sa, y + u * sa + v * ca)

    corners = [at(-rx, -ry), at(rx, -ry), at(rx, ry), at(-rx, ry)]
    c.put(c.mask(lambda p: p.poly([(a, b + 0.4) for a, b in corners])), scale(ground, 0.4), 0.8)
    c.put(c.mask(lambda p: p.poly(corners)), ground)
    inner = [at(-rx + 0.9, -ry + 0.9), at(rx - 0.9, -ry + 0.9), at(rx - 0.9, ry - 0.9), at(-rx + 0.9, ry - 0.9)]
    c.put(c.mask(lambda p: p.line([*inner, inner[0]], 0.4)), ink, 0.8)
    draw(at, ink)


def trunk(c, _k):
    """A dome-topped steamer trunk that has been everywhere: green canvas
    between ash slats, brass corners and studs, a hasp lock and the labels of other hotels."""
    w, h = 96, 56
    g = h
    lid = 21.0
    canvas = (62, 92, 78)
    ash = (170, 116, 70)
    # The lid's dome, then the case.
    dome = [(3, lid), (3, lid), (3, 12), (7, 5.4), (16, 2.6), (w / 2, 1.6), (w - 16, 2.6), (w - 7, 5.4), (w - 3, 12), (w - 3, lid), (w - 3, lid)]
    top = smooth(c, dome)
    solid(c, top, canvas, ink=INK, light=0.34, shade=0.3, lip=1.0, foot=0)
    case = c.mask(box(3, lid, w - 3, g - 3))
    solid(c, case, canvas, ink=INK, light=0.06, shade=0.36, lip=0, foot=0)
    whole = np.maximum(top, case)
    c.tone(whole * (c.noise(("trunk", "canvas"), 60, 40, 2) - 0.5), 0.22)
    c.tone(whole * (c.noise(("trunk", "wear"), 5, 4, 3) - 0.5), 0.26)
    # Slats: three run the length of the lid and the case; each has studs.
    for y in (5.2, 13.6, 31.4, 41.0):
        slat = c.mask(box(4, y, w - 4, y + 3.6)) * whole
        solid(c, slat, ash, ink=INK, ink_width=0.5, light=0.3, shade=0.25, lip=0.6, foot=0.6, grain=0.16, grain_tag=("slat", y))
        c.put(c.mask(lambda p, y=y: [p.ellipse(x, y + 1.8, 0.6, 0.6) for x in np.arange(12, w - 8, 9)]) * whole, BRASS_LIGHT)
    # Brass bands down the front, and the iron-bound edges of lid and case.
    for x in (20, w - 24):
        band = c.mask(box(x, 0, x + 4, g - 3)) * whole
        solid(c, band, BRASS_DARK, ink=INK, ink_width=0.5, light=0.35, shade=0.3, lip=0, foot=0)
        rect(c, x + 0.8, 4, x + 1.6, g - 4, BRASS_LIGHT, 0.7)
        c.put(c.mask(lambda p, x=x: [p.ellipse(x + 2.2, y, 0.8, 0.8) for y in range(7, g - 4, 6)]), BRASS_LIGHT)
    for y0, y1 in ((lid - 2.6, lid - 0.3), (lid + 0.3, lid + 2.8), (g - 5.4, g - 2.8)):
        solid(c, c.mask(box(2.6, y0, w - 2.6, y1)), BRASS, ink=INK, ink_width=0.5, light=0.35, shade=0.35, lip=0.5, foot=0.5)
    # Corner caps, each with its three nails.
    for x, d in ((2.4, 1), (w - 2.4, -1)):
        for y, v in ((lid + 0.3, 1), (g - 2.6, -1)):
            cap = c.mask(lambda p, x=x, d=d, y=y, v=v: p.poly(curve([(x, y), (x, y), (x + d * 9, y), (x + d * 9, y), (x + d * 6, y + v * 4),
                                                                      (x + d * 4, y + v * 6), (x, y + v * 9), (x, y + v * 9)])))
            contour(c, cap, INK, 0.5)
            relief(c, cap, bump(c, x + d * 2, y + v * 2, 9, 9, 2.4))
            c.put(c.mask(lambda p, x=x, d=d, y=y, v=v: [p.ellipse(x + d * a, y + v * b, 0.6, 0.6) for a, b in ((2, 2), (6.4, 1.7), (1.7, 6.4))]), INK, 0.8)
    # Labels, under the hardware and over the slats.
    def lemniscate(at, ink):
        pts = [at(6.0 * math.cos(t), 2.6 * math.sin(2 * t)) for t in np.linspace(0, math.tau, 61)]
        c.put(c.mask(lambda p: p.line(pts, 0.9)), ink)

    def peak(at, ink):
        c.put(c.mask(lambda p: p.poly([at(-4.5, 2.4), at(-1, -2.6), at(0.8, 0.2), at(2, -1.4), at(4.5, 2.4)])), ink)

    def boat(at, ink):
        c.put(c.mask(lambda p: (p.poly([at(-3, 1.4), at(3, 1.4), at(2, 2.8), at(-2, 2.8)]), p.poly([at(0, -3), at(2.8, 0.8), at(0, 0.8)]))), ink)

    label_sticker(c, 36, 30, 8.6, 5.0, CREAM, CLARET, lemniscate, turn=-0.12)
    label_sticker(c, 63, 33.4, 6.4, 4.4, (222, 158, 84), (44, 74, 96), peak, turn=0.10)
    label_sticker(c, 12, 27.5, 5.0, 4.4, (160, 196, 204), (110, 40, 44), boat, turn=0.16)
    # The hasp and its lock.
    hasp = smooth(c, [(w / 2 - 4, lid - 5), (w / 2 + 4, lid - 5), (w / 2 + 5, lid + 2), (w / 2 + 4, lid + 9), (w / 2, lid + 11.4), (w / 2 - 4, lid + 9), (w / 2 - 5, lid + 2)])
    contour(c, hasp, INK, 0.6)
    relief(c, hasp, bump(c, w / 2, lid + 3, 6.2, 9.4, 3.0))
    c.put(c.mask(lambda p: (p.ellipse(w / 2, lid + 4, 1.1, 1.1), p.poly([(w / 2 - 0.5, lid + 4), (w / 2 + 0.5, lid + 4), (w / 2 + 1, lid + 7.4), (w / 2 - 1, lid + 7.4)]))), INK)
    # Wooden feet.
    for x in (9, w - 17):
        solid(c, c.mask(box(x, g - 2.8, x + 8, g)), WOOD_DARK, ink=INK, ink_width=0.4, light=0.2, shade=0.3, lip=0, foot=0)


# --- the staff's ----------------------------------------------------------


def tube(c, pts, width, colour=BRASS, ink=INK):
    """A round tube along `pts`, lit along its upper side."""
    rod(c, pts, width, colour, ink=ink)


def caster(c, x, g):
    """A swivel caster: a plate, a fork, a rubber wheel with a brass hub."""
    rect(c, x - 4, g - 13, x + 4, g - 11, INK)
    c.put(c.mask(lambda p: p.poly([(x - 3, g - 11), (x + 3, g - 11), (x + 4, g - 5), (x - 4, g - 5)])), INK)
    c.put(c.mask(lambda p: p.poly([(x - 2, g - 11), (x + 2, g - 11), (x + 3, g - 6), (x - 3, g - 6)])), (96, 94, 100))
    c.put(c.mask(lambda p: p.ellipse(x + 1, g - 4, 4.2, 4.2)), INK)
    c.put(c.mask(lambda p: p.ellipse(x + 1, g - 4, 3.2, 3.2)), (58, 56, 62))
    c.put(c.mask(lambda p: p.ellipse(x + 1, g - 4, 1.3, 1.3)), BRASS_LIGHT)


def towel(c, x, y, w, h, colour, band, tag):
    """A folded towel, end on: the soft fold toward us, the layers behind
    it, a woven band near one end."""
    m = smooth(c, [(x + 1.4, y + 0.1), (x + w * 0.5, y - 0.3), (x + w - 1.4, y + 0.1), (x + w, y + h * 0.5), (x + w - 0.8, y + h), (x + w * 0.5, y + h), (x + 0.8, y + h), (x, y + h * 0.5)])
    solid(c, m, colour, ink=scale(colour, 0.42), ink_width=0.5, light=0.3, shade=0.3, lip=0.8, foot=0.5)
    c.tone(m * (c.noise(("towel", tag), 40, 12, 2) - 0.5), 0.12)
    c.put(m * c.mask(box(x + w * 0.70, y - 1, x + w * 0.70 + 2.2, y + h + 1)), band, 0.8)
    for t in (0.36, 0.66):
        fold = curve([(x + 0.6, y + h * t), (x + w * 0.4, y + h * t + 0.3), (x + w - 0.6, y + h * t)], closed=False)
        c.put(c.mask(lambda p, fold=fold: p.line(fold, 0.35)) * m, scale(colour, 0.62), 0.7)


def housekeeping_cart(c, _k):
    """A housekeeping cart: a brass frame with a push handle, walnut shelves
    of folded towels, rolls of paper end-on and wrapped soaps, a pail and
    mop, the cleaning caddy on top, a claret laundry bag on its hoop and
    swivel casters."""
    w, h = 124, 104
    g = h
    x0, x1 = 34, 112
    top_y, towel_y, deck_y = 30, 60, g - 16
    # The far uprights, darker, show between the shelves.
    for x in (x0 + 4, x1 - 4):
        rect(c, x - 1, 22, x + 1, g - 12, BRASS_DARK, 0.9)
    # The laundry bag: canvas gathered under a hoop, bulging with linen.
    tube(c, [(x0, 24), (8, 24)], 1.6)
    bag = c.mask(lambda p: p.poly([(8, 25), (x0 - 2, 25), (x0, 46), (x0 - 1, g - 22), (x0 - 6, g - 17),
                                   (12, g - 17), (6, g - 24), (5, 46)]))
    solid(c, bag, CLARET, ink=INK, light=0.12, shade=0.45, lip=0, foot=0)
    for k, x in enumerate((11, 16, 21, 26, 30)):
        c.put(c.mask(lambda p, x=x, k=k: p.line([(x, 27), (x + (k - 2) * 0.8, 44 + k % 2 * 6)], 0.7)), scale(CLARET, 0.6), 0.8)
    c.put(c.mask(lambda p: p.ellipse(19, 26, 12, 3)), LINEN)
    c.put(c.mask(lambda p: p.ellipse(15, 24, 5, 2.4)), CREAM)
    c.put(c.mask(lambda p: p.ellipse(25, 24.5, 4, 2)), (200, 220, 214))
    c.put(c.mask(box(8, 25, x0 - 1, 28)), scale(CLARET, 0.62))
    c.put(c.mask(lambda p: p.ellipse(20, 58, 6, 5)), CREAM, 0.9)
    c.put(c.mask(lambda p: p.ellipse(20, 58, 3.2, 2.6)), CLARET)
    c.put(c.mask(lambda p: p.line(infinity_path(20, 58, 2.4, 1.2), 0.5)), BRASS_LIGHT)
    # Shelves: walnut boards with a lit edge.
    for y in (top_y, towel_y, deck_y):
        board = c.mask(box(x0, y, x1, y + 4))
        solid(c, board, WOOD, ink=INK, light=0.3, shade=0.3, grain=0.12, grain_tag=("cart", y))
        rect(c, x0 + 1, y + 3, x1 - 1, y + 4, WOOD_DARK)
    # Folded towels, in stacks.
    colours = (LINEN, CREAM, (204, 222, 214), LINEN)
    for k, x in enumerate((x0 + 4, x0 + 22, x0 + 40, x0 + 58)):
        for s in range(4 if k % 2 else 3):
            towel(c, x + (s % 2) * 0.8, towel_y - 6.5 * (s + 1), 16, 6, colours[(k + s) % 4], CLARET, (k, s))
    # The deck: rolls of paper end-on, a pail with its mop, wrapped soaps.
    for x, row in ((x0 + 7, 0), (x0 + 17, 0), (x0 + 27, 0), (x0 + 12, 1), (x0 + 22, 1), (x0 + 17, 2)):
        y = deck_y - 5 - row * 8.6
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 5.2, 5.2)), (150, 146, 140))
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 4.6, 4.6)), (246, 244, 238))
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x + 0.8, y + 0.8, 3.6, 3.6)), (228, 224, 216), 0.7)
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 1.9, 1.9)), (176, 132, 92))
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 1.1, 1.1)), (90, 64, 46))
    # The mop leans in the pail, its strings over the rim.
    tube(c, [(x0 + 58, deck_y - 25.4), (x0 + 53.4, deck_y - 18)], 1.5, WOOD_LIGHT, INK)
    pail = c.mask(lambda p: p.poly([(x0 + 38, deck_y - 18), (x0 + 60, deck_y - 18), (x0 + 57, deck_y), (x0 + 41, deck_y)]))
    solid(c, pail, (150, 156, 164), ink=INK, light=0.3, shade=0.35)
    for y in (deck_y - 15, deck_y - 6):
        rect(c, x0 + 39, y, x0 + 59, y + 1, (110, 116, 124))
    c.put(c.mask(lambda p: p.line([(x0 + 38, deck_y - 17), (x0 + 49, deck_y - 26), (x0 + 60, deck_y - 17)], 0.7)), (110, 116, 124))
    strings = [curve([(x0 + 52.6, deck_y - 19.4), (x0 + 52.6 + d * 0.6, deck_y - 20.6), (x0 + 52.6 + d, deck_y - 17), (x0 + 52.6 + d * 1.05, deck_y - 17 + n)], closed=False)
               for d, n in ((-6.6, 5), (-5, 7.4), (-3.4, 6), (-1.8, 8.6), (-0.2, 6.6), (1.4, 7.8), (3, 5.4))]
    c.put(c.mask(lambda p: [p.line(s, 1.9) for s in strings]), scale(CREAM, 0.42))
    for k, s_ in enumerate(strings):
        c.put(c.mask(lambda p, s_=s_: p.line(s_, 1.2)), CREAM if k % 2 else scale(CREAM, 0.86))
    for k, x in enumerate(range(x0 + 66, x1 - 6, 10)):
        for s in range(3):
            m = c.mask(box(x, deck_y - 5 * (s + 1), x + 9, deck_y - 5 * s - 0.5))
            solid(c, m, (230, 214, 236) if (k + s) % 2 else (214, 232, 228), ink=(120, 110, 120), ink_width=0.5,
                  light=0.2, shade=0.25, lip=0, foot=0)
            rect(c, x + 3.7, deck_y - 5 * (s + 1), x + 5.3, deck_y - 5 * s - 0.5, CLARET, 0.7)
    # The uprights, the top rail and the push handle at the east end.
    for x in (x0, x1):
        tube(c, [(x, 22), (x, g - 12)], 2.6)
    tube(c, [(x1, 22), (x1 + 6, 20), (x1 + 8, 24), (x1 + 8, 40), (x1, 44)], 2.2)
    rect(c, x1 + 6, 24, x1 + 10, 40, INK)
    c.put(c.mask(box(x1 + 6.6, 24.5, x1 + 9.4, 39.5)), (40, 30, 28))
    tube(c, [(x0, 22), (x1, 22)], 1.6)
    for x in (x0, x1):
        c.put(c.mask(lambda p, x=x: p.ellipse(x, 22, 2.4, 2.4)), BRASS_LIGHT)
    # The caddy on top: spray bottles and a feather duster.
    caddy = c.mask(box(x0 + 30, top_y - 7, x0 + 62, top_y))
    solid(c, caddy, (60, 96, 120), ink=INK, light=0.3, shade=0.35)
    rect(c, x0 + 31, top_y - 5, x0 + 61, top_y - 4, (90, 130, 150))
    for x, col in ((x0 + 34, (120, 180, 210)), (x0 + 43, (220, 200, 110)), (x0 + 52, (190, 150, 200))):
        body = c.mask(lambda p, x=x: p.poly([(x, top_y - 7), (x + 7, top_y - 7), (x + 7, top_y - 17),
                                             (x + 5, top_y - 20), (x + 2, top_y - 20), (x, top_y - 17)]))
        solid(c, body, col, ink=INK, ink_width=0.6, light=0.35, shade=0.3)
        gloss(c, c.mask(box(x + 1.2, top_y - 16, x + 2.2, top_y - 9)), amount=0.6, blur=0.3)
        head = c.mask(lambda p, x=x: p.poly([(x + 1.5, top_y - 20), (x + 6, top_y - 20), (x + 6, top_y - 24),
                                             (x - 1, top_y - 24), (x - 1, top_y - 22.5)]))
        solid(c, head, (236, 236, 232), ink=INK, ink_width=0.5, light=0.1, shade=0.2, lip=0, foot=0)
        c.put(c.mask(lambda p, x=x: p.line([(x + 4.5, top_y - 20), (x + 4, top_y - 15)], 0.8)), (236, 236, 232))
    # An ostrich-feather duster, standing in the caddy's west end.
    hx, hy = x0 + 21, top_y - 9
    tube(c, [(x0 + 25, top_y - 0.6), (hx, hy)], 1.4, WOOD_LIGHT, INK)
    rng = c.rand("duster")
    plumes = []
    for k in range(15):
        a = -math.pi / 2 - 0.28 + (k - 7) * 0.17
        n = 12.6 - abs(k - 7) * 0.42 + rng.uniform(-0.8, 0.8)
        droop = (k - 7) * 0.5
        plumes.append(curve([(hx, hy), (hx + math.cos(a) * n * 0.55, hy + math.sin(a) * n * 0.6), (hx + math.cos(a) * n + droop, hy + math.sin(a) * n + abs(droop) * 0.8)], closed=False))
    order = sorted(range(15), key=lambda k: -abs(k - 7))
    c.put(c.mask(lambda p: [p.line(s_, 3.6) for s_ in plumes]), (84, 40, 58))
    for k in order:
        tone = ((198, 118, 142), (226, 164, 176), (178, 96, 124))[k % 3]
        c.put(c.mask(lambda p, k=k: (p.line(plumes[k], 2.4), p.ellipse(*plumes[k][-1], 1.7, 1.7))), tone)
        c.put(c.mask(lambda p, k=k: p.line(plumes[k], 0.45)), (250, 222, 222), 0.75)
    solid(c, smooth(c, [(hx - 1.8, hy - 1.6), (hx + 1.8, hy - 1.6), (hx + 1.5, hy + 1.6), (hx - 1.1, hy + 1.6)]), BRASS, ink=INK, ink_width=0.4, light=0.4, shade=0.3, lip=0, foot=0)
    # Casters.
    tube(c, [(x0, g - 14), (18, g - 14)], 1.4, BRASS_DARK)
    for x in (18, x0 + 2, x1 - 2):
        caster(c, x, g)


# --- on the walls ---------------------------------------------------------


def canvas_weave(c, m, tag, amount=0.10):
    """Brushwork and the weave of the canvas over a painted picture."""
    c.tone(m * (c.noise(("canvas", tag), 5, 26, 3) - 0.5), amount * 1.6)
    c.tone(m * (np.sin(c.x * 9.0) * np.sin(c.y * 9.0)), amount * 0.3)


def painting_harbour(c, _k):
    """The grandest frame in the room round the plainest picture: sea, sky,
    one boat."""
    w, h = 72, 52

    def picture(x0, y0, x1, y1):
        m = c.mask(box(x0, y0, x1, y1))
        sea = y0 + (y1 - y0) * 0.64
        c.paint(m, c.ramp([(y0, (164, 196, 206)), (sea - 0.4, (232, 222, 196)), (sea, (64, 104, 130)), (y1, (40, 70, 100))]))
        bx = (x0 + x1) / 2 - 4
        c.put(c.mask(lambda p: p.poly([(bx - 7, sea - 1), (bx + 8, sea - 1), (bx + 5, sea + 3), (bx - 5, sea + 3)])), (112, 48, 40))
        c.put(c.mask(lambda p: p.poly([(bx, sea - 15), (bx + 9, sea - 2.4), (bx, sea - 2.4)])), (250, 244, 226))
        c.put(c.mask(lambda p: p.ellipse(x1 - 9, y0 + 7, 3.2, 3.2)), (248, 214, 130))
        canvas_weave(c, m, "harbour")
    ornate_frame(c, (0, 0, w, h), picture, width=8.0)


def painting_hylbert(c, _k):
    """The proprietor in oils, as the guests meet him at the desk: a pale
    summer hat, round glasses, a white moustache and pointed beard, the blue
    three-piece suit and its watch chain, against a green drape."""
    w, h = 52, 66
    suit, suit_dark, suit_light = (52, 66, 110), (30, 38, 72), (92, 108, 156)
    skin, skin_shade = (232, 196, 172), (190, 144, 124)
    beard, beard_dark = (244, 242, 236), (178, 182, 192)
    hat, hat_dark = (240, 232, 208), (182, 168, 138)
    ink = (34, 26, 32)

    def picture(x0, y0, x1, y1):
        m = c.mask(box(x0, y0, x1, y1))
        cx = (x0 + x1) / 2
        c.paint(m, c.ramp([(y0, (30, 60, 48)), (y1, (16, 34, 32))]))
        c.light(c.mask(lambda p: p.ellipse(cx + 3, y0 + 22, 15, 20), blur=6) * m, (120, 150, 104), 0.42)

        def lay(mask, colour, a=1.0):
            c.put(mask * m, colour, a)

        def form(pts, colour, *, shade=0.35, light=0.2, inked=0.5):
            shape = smooth(c, pts) * m
            contour(c, shape, ink, inked)
            solid(c, shape, colour, light=light, shade=shade, lip=0, foot=0)
            return shape

        by = y1
        # Shoulders and the open coat, turned a little to the east.
        form([(cx - 19, by + 4), (cx - 17, by - 9), (cx - 10, by - 14.5), (cx, by - 16), (cx + 10, by - 14),
              (cx + 16, by - 9), (cx + 18, by + 4)], suit, shade=0.45)
        lay(c.mask(lambda p: p.poly([(cx - 4, by - 16), (cx + 8, by - 16), (cx + 5, by + 1), (cx - 1, by + 1)])), (72, 88, 134))
        lay(c.mask(lambda p: p.poly([(cx - 3.4, by - 17), (cx + 7.4, by - 17), (cx + 3, by - 7)])), (248, 246, 238))
        for pts in ([(cx - 5, by - 16.5), (cx + 1.8, by - 3), (cx - 3, by - 5), (cx - 5, by - 7), (cx - 8.6, by - 8)],
                    [(cx + 8, by - 16.5), (cx + 2.6, by - 3), (cx + 7, by - 5), (cx + 8.4, by - 7), (cx + 11, by - 8)]):
            lapel = c.mask(lambda p, pts=pts: p.poly(pts)) * m
            contour(c, lapel, ink, 0.35)
            solid(c, lapel, suit_light, light=0.12, shade=0.35, lip=0.4, foot=0)
        chain = curve([(cx - 1, by - 1.5), (cx + 1.5, by - 0.2), (cx + 5, by - 2.4)], closed=False)
        lay(c.mask(lambda p: p.line(chain, 0.6)), (244, 206, 104))
        # The head, three-quarter view: skull, ear, nose to the east.
        hy = by - 27
        lay(c.mask(lambda p: p.poly([(cx - 4, hy + 4), (cx + 6, hy + 4), (cx + 6, by - 15), (cx - 3, by - 15)])), skin_shade)
        form([(cx - 8, hy - 7), (cx - 8.4, hy), (cx - 6, hy + 7), (cx + 1, hy + 11), (cx + 7, hy + 7), (cx + 9.2, hy),
              (cx + 9, hy - 7), (cx, hy - 10)], skin, shade=0.22)
        lay(c.mask(lambda p: p.ellipse(cx - 5, hy + 1, 4, 8), blur=1.6), skin_shade, 0.55)
        form([(cx - 9.6, hy - 1.6), (cx - 7.4, hy - 2.4), (cx - 6.6, hy + 0.6), (cx - 7.8, hy + 3), (cx - 9.4, hy + 1.4)], skin, inked=0.35)
        # Side whiskers down to the pointed beard.
        form([(cx - 7.4, hy - 6), (cx - 5, hy - 5.6), (cx - 4.4, hy + 3), (cx - 1, hy + 5.4), (cx + 4, hy + 5.2),
              (cx + 8, hy + 4), (cx + 8.6, hy + 8), (cx + 6, hy + 13), (cx + 3.6, hy + 17), (cx + 1, hy + 14), (cx - 4, hy + 10),
              (cx - 7, hy + 4)], beard, shade=0.24, light=0.0, inked=0.4)
        for k in range(7):
            sx = cx - 3.4 + k * 1.7
            lock = curve([(sx, hy + 7.4), (sx + 0.5, hy + 10.5), (cx + 3.4 + (k - 3) * 0.5, hy + 14 - abs(k - 3) * 0.7)], closed=False)
            lay(c.mask(lambda p, lock=lock: p.line(lock, 0.4)), beard_dark, 0.8)
        lay(c.mask(lambda p: p.line(curve([(cx + 1.6, hy + 6.6), (cx + 4, hy + 7.2), (cx + 6, hy + 6.4)], closed=False), 0.8)), (150, 82, 76))
        for side in (-1, 1):
            tip = cx + 3.8 + side * (7.4 if side < 0 else 5.6)
            form([(cx + 3.8, hy + 3.2), (cx + 3.8 + side * 3, hy + 3.2), (tip, hy + 4.0), (cx + 3.8 + side * 3.4, hy + 6.4),
                  (cx + 3.8, hy + 5.4)], beard, shade=0.12, light=0, inked=0.35)
        form([(cx + 3.4, hy - 4), (cx + 5.6, hy - 1), (cx + 7.2, hy + 1.8), (cx + 5, hy + 3.4), (cx + 2.8, hy + 2.4)],
             mix(skin, (232, 150, 130), 0.25), shade=0.15, inked=0.25)
        # Eyes, brows and the round glasses.
        for ex in (cx - 0.8, cx + 7.6):
            lay(c.mask(lambda p, ex=ex: p.ellipse(ex, hy - 2.2, 1.5, 1.0)), (250, 248, 240))
            lay(c.mask(lambda p, ex=ex: p.ellipse(ex + 0.3, hy - 2.1, 0.72, 0.8)), ink)
            lay(c.mask(lambda p, ex=ex: p.line([(ex - 2.2, hy - 5.4), (ex, hy - 6.2), (ex + 1.8, hy - 5.4)], 1.0)), beard)
            lay(c.mask(lambda p, ex=ex: p.ellipse(ex, hy - 2, 2.9, 2.9)), (226, 240, 250), 0.16)
            lay(c.mask(lambda p, ex=ex: p.ring(ex, hy - 2, 3.1, 0.55)), (74, 58, 40))
            lay(c.mask(lambda p, ex=ex: p.line([(ex - 1.9, hy - 3), (ex - 0.8, hy - 4.1)], 0.45)), (255, 255, 255), 0.8)
        lay(c.mask(lambda p: p.line([(cx - 3.9, hy - 2.2), (cx - 7.6, hy - 1.6)], 0.5)), (74, 58, 40))
        # The hat: crown, dark band, brim over the brow.
        form([(cx - 8.4, hy - 9), (cx - 8, hy - 16), (cx - 3, hy - 18.6), (cx + 1.6, hy - 17.4), (cx + 6, hy - 18), (cx + 9.4, hy - 15),
              (cx + 9.6, hy - 9)], hat, shade=0.2)
        lay(c.mask(lambda p: p.line(curve([(cx - 3, hy - 17.4), (cx + 1, hy - 15), (cx + 5.4, hy - 16.8)], closed=False), 0.7)), hat_dark, 0.8)
        lay(c.mask(lambda p: p.poly([(cx - 8.6, hy - 11.6), (cx + 9.7, hy - 11.6), (cx + 9.8, hy - 8), (cx - 8.6, hy - 8)])), (56, 50, 60))
        lay(c.mask(lambda p: p.rect(cx - 8.4, hy - 11.4, cx + 9.5, hy - 10.8)), (104, 96, 110), 0.8)
        form([(cx - 14, hy - 7.6), (cx - 6, hy - 9.2), (cx + 6, hy - 9.2), (cx + 15, hy - 7.4), (cx + 8, hy - 5.9), (cx - 6, hy - 5.9)],
             hat, shade=0.28)
        lay(c.mask(lambda p: p.ellipse(cx + 1, hy - 4.8, 8.6, 1.1), blur=0.5), skin_shade, 0.6)
        # The bow tie, over the beard's tip.
        ty = by - 13.6
        for side in (-1, 1):
            form([(cx + 2.6, ty), (cx + 2.6 + side * 4.6, ty - 2.4), (cx + 2.6 + side * 4.8, ty + 2.2)], (150, 46, 58), inked=0.35)
        lay(c.mask(lambda p: p.ellipse(cx + 2.6, ty, 1.1, 1.3)), (112, 30, 42))
        canvas_weave(c, m, "hylbert", 0.05)
    ornate_frame(c, (0, 0, w, h), picture, width=6.2)


def painting_proof(c, _k):
    """A proof without words, framed like an old master: the square on the
    hypotenuse, turned inside the square on the two legs."""
    w, h = 60, 72

    def picture(x0, y0, x1, y1):
        m = c.mask(box(x0, y0, x1, y1))
        c.paint(m, c.ramp([(y0, (244, 236, 212)), (y1, (228, 214, 180))]))
        side = x1 - x0 - 8
        left, top = x0 + 4, y0 + 6
        a = side * 0.32
        ink = (48, 44, 62)
        c.put(c.mask(box(left, top, left + side, top + side)), (92, 120, 150))
        tilted = [(left + a, top), (left + side, top + a), (left + side - a, top + side), (left, top + side - a)]
        c.put(c.mask(lambda p: p.poly(tilted)), (238, 206, 120))
        c.put(c.mask(lambda p: p.line([*tilted, tilted[0]], 0.8)), ink)
        outer = [(left, top), (left + side, top), (left + side, top + side), (left, top + side), (left, top)]
        c.put(c.mask(lambda p: p.line(outer, 0.8)), ink)
        # Q.E.D.: the tombstone, alone at the foot of the page.
        c.put(c.mask(box(x1 - 9, y1 - 8, x1 - 5, y1 - 4)), ink)
        canvas_weave(c, m, "proof", 0.05)
    ornate_frame(c, (0, 0, w, h), picture, width=7.0)


def opposite_wing(c, bounds, color, columns, rows):
    """Paint an elevation of the wing across the courtyard."""
    x0, y0, x1, y1 = bounds
    bay = (x1 - x0) / columns
    storey = (y1 - y0 - 8) / rows
    wash(c, bounds, color)
    molding(c, x0 - 1, x1 + 1, y0 + 1, 4, scale(color, 1.25))
    batch = Batch(c)
    for row in range(rows):
        y = y0 + 7 + row * storey
        batch.add(scale(color, 1.18), 1, box(x0, y + storey * .77, x1, y + storey * .84))
        for col in range(columns):
            x = x0 + (col + .5) * bay
            half = bay * .24
            h = storey * .72
            batch.add(scale(color, .57), 1, lambda p, x=x, y=y: p.arch(x - half, y, x + half, y + h))
            if (row * 7 + col * 3 + columns) % 11 < 5:
                glass = (212, 159, 103) if (row + col) % 3 else (230, 188, 124)
                batch.add(glass, 1, box(x - half * .68, y + half, x + half * .68, y + h - 1))
                batch.add(scale(color, .81), 1, box(x - .5, y + half, x + .5, y + h - 1))
    batch.draw()


def window(c, _k):
    """Curtains for one of the arches in the hotel's walls (`wall`): a
    swagged pelmet, claret drapes tied back with gold cord, a sill. The
    middle is open: the arch, and the court behind it, are the room's."""
    w, h = 136, 156
    cx = w / 2
    sill = h - 6
    drape = CLARET
    for side in (-1, 1):
        # `u` runs from the outer edge (0) to the middle of the window.
        def at(u, y, side=side):
            return (cx - side * (cx - 3 - u), y)

        tie_y = 100.0
        upper = [at(0, 10), at(0, 10), at(27, 10), at(27, 10), at(25, 40), at(18, 74), at(8.6, tie_y), at(8.6, tie_y), at(0.6, tie_y), at(0.6, tie_y), at(-0.6, 60)]
        lower = [at(1.2, tie_y), at(1.2, tie_y), at(8.0, tie_y), at(8.0, tie_y), at(13, 118), at(16, sill + 3), at(16, sill + 3), at(-1, sill + 3), at(-1, sill + 3), at(-0.6, 120)]
        for pts, y0, y1 in ((upper, 10, tie_y), (lower, tie_y, sill + 3)):
            m = smooth(c, pts)
            solid(c, m, drape, ink=INK, light=0.12, shade=0.34, lip=0, foot=0)
            # The folds gather towards the cord.
            edge = np.where(m > 0.5, np.abs(c.x - at(0, 0)[0]), np.nan)
            width = np.nanmax(np.where(np.isnan(edge), -1.0, edge), axis=1, keepdims=True)
            t = np.where(m > 0.5, np.nan_to_num(edge) / np.maximum(width, 1.0), 0.0)
            c.tone(m * np.sin(t * math.tau * 3.5 + 0.6), 0.26)
            c.tone(m * np.clip(np.sin(t * math.tau * 3.5 + 0.2) - 0.82, 0, 1) * 5.0, 0.16)
        # A gold braid down the leading edge.
        braid = curve([at(27, 10), at(25, 40), at(18, 74), at(8.6, tie_y)], closed=False)
        rod(c, braid, 1.3, BRASS, ink=INK, ink_width=0.3)
        # The tie-back and its tassel.
        rod(c, curve([at(-1.4, tie_y - 3), at(4, tie_y + 1), at(10, tie_y - 1.6)], closed=False), 2.6, BRASS, ink=INK, ink_width=0.5)
        tx, ty = at(4.4, tie_y + 2.4)
        rod(c, [(tx, ty), (tx, ty + 4)], 0.9, BRASS, ink=INK, ink_width=0.3)
        pull(c, tx, ty + 5, 1.6)
        tassel = c.mask(lambda p, tx=tx, ty=ty: p.poly([(tx - 1.5, ty + 6), (tx + 1.5, ty + 6), (tx + 2.4, ty + 14), (tx - 2.4, ty + 14)]))
        solid(c, tassel, BRASS, ink=INK, ink_width=0.4, light=0.25, shade=0.35, lip=0, foot=0)
        c.tone(tassel * np.sin(c.x * 7.0), 0.25)
    # The pelmet: three swags under a carved, gilded rail.
    span_w = (w - 10) / 3
    for k in (0, 2, 1):
        x0 = 5 + k * span_w
        swag = smooth(c, [(x0 - 3, 7), (x0 - 3, 7), (x0 + span_w + 3, 7), (x0 + span_w + 3, 7), (x0 + span_w * 0.86, 17), (x0 + span_w / 2, 24), (x0 + span_w * 0.14, 17)])
        solid(c, swag, drape, ink=INK, light=0.26, shade=0.26, lip=0, foot=0)
        for d in (4.0, 8.0, 12.0):
            fold = curve([(x0 - 1, 7), (x0 + span_w * 0.25, 7 + d * 0.86), (x0 + span_w / 2, 7 + d * 1.12), (x0 + span_w * 0.75, 7 + d * 0.86), (x0 + span_w + 1, 7)], closed=False)
            c.put(c.mask(lambda p, fold=fold: p.line(fold, 0.9)) * swag, scale(drape, 0.6), 0.75)
            c.put(c.mask(lambda p, fold=fold: p.line([(x, y + 1.1) for x, y in fold], 0.6)) * swag, mix(drape, (255, 210, 200), 0.4), 0.5)
        hem = curve([(x0 - 1.6, 11), (x0 + span_w * 0.14, 17), (x0 + span_w / 2, 23.6), (x0 + span_w * 0.86, 17), (x0 + span_w + 1.6, 11)], closed=False)
        rod(c, hem, 1.2, BRASS, ink=INK, ink_width=0.3)
        c.put(c.mask(lambda p, hem=hem: [p.line([(x, y + 0.4), (x, y + 2.8)], 0.5) for x, y in hem[::2]]), BRASS_DARK)
    d = (c.y - 0.6) / 7.0
    rail = c.mask(box(0.8, 0.6, w - 0.8, 7.6))
    contour(c, rail, INK, 0.5)
    height = np.interp(d, [0, 0.2, 0.45, 0.7, 1.0], [0.2, 1.8, 0.9, 1.7, 0.2]).astype(np.float32)
    for x in np.arange(5, w - 3, 4.2):
        height = np.maximum(height, bump(c, x, 4.0, 1.5, 1.5, 2.3))
    relief(c, rail, height)
    # The sill.
    solid(c, c.mask(box(1, sill, w - 1, h)), WOOD_LIGHT, ink=INK, light=0.3, shade=0.35, lip=0.8, foot=0.8, grain=0.12, grain_tag=("window", "sill"))


COURT_VIEW_W, COURT_VIEW_H = 640, 360


def night_court(c, _k):
    """What the guest rooms' windows look onto: the hotel's own wings across
    the court by night, wing behind wing, a few of the endless windows lit.
    A scenery card far behind the rooms' walls; it repeats in 640."""
    w, h = COURT_VIEW_W, COURT_VIEW_H
    sky = c.mask(box(0, 0, w, h))
    c.paint(sky, c.ramp([(0, (20, 24, 50)), (h * 0.35, (50, 52, 92)), (h * 0.75, (104, 88, 118)), (h, (128, 104, 116))]))
    rng = c.rand("stars")
    stars = [(rng.uniform(6, w - 6), rng.uniform(4, h * 0.45), rng.choice((0.5, 0.6, 0.9))) for _ in range(90)]
    c.put(c.mask(lambda p: [p.ellipse(x, y, r, r) for x, y, r in stars]), (240, 240, 255), 0.85)
    mx, my = 452, 62
    c.light(c.mask(lambda p: p.ellipse(mx, my, 34, 34), blur=14), (180, 190, 230), 0.5)
    c.put(c.mask(lambda p: p.ellipse(mx, my, 13, 13)), (240, 236, 214))
    c.put(c.mask(lambda p: (p.ellipse(mx - 4, my - 3, 3, 2.4), p.ellipse(mx + 4, my + 4, 2.4, 2), p.ellipse(mx + 3, my - 6, 1.6, 1.3))), (212, 206, 190), 0.8)
    # Three ranks, each nearer one darker at its foot and warmer in its lamps.
    for bounds, colour, columns, rows in (
            ((40, 104, 210, h), (72, 70, 104), 9, 9), ((300, 122, 420, h), (68, 66, 100), 6, 8), ((520, 96, 630, h), (74, 70, 104), 6, 9),
            ((0, 176, 130, h), (74, 66, 92), 5, 5), ((210, 158, 330, h), (84, 70, 94), 5, 6), ((420, 172, 560, h), (78, 66, 92), 6, 5),
            ((120, 226, 260, h), (96, 74, 90), 5, 3), ((340, 214, 470, h), (92, 72, 90), 5, 3), ((560, 232, 640, h), (92, 72, 90), 3, 3)):
        opposite_wing(c, bounds, colour, columns, rows)
        x0, y0, x1, _y1 = bounds
        c.put(c.mask(lambda p, x0=x0, x1=x1, y0=y0: [p.rect(x, y0 - 9, x + 6, y0) for x in np.arange(x0 + 14, x1 - 14, 44)]), scale(colour, 0.7))
    haze = np.clip((c.y - h * 0.72) / (h * 0.28), 0, 1)
    c.tint(haze, (120, 98, 116), 0.42)


# --- the walls ------------------------------------------------------------

WALL_W, WALL_H = 320, 352
WALLPAPERS = {
    "claret": ((119, 62, 71), (178, 130, 122)),
    "green": ((58, 99, 89), (141, 162, 123)),
    "blue": ((61, 78, 114), (145, 155, 171)),
}


def wall(c, paper):
    """Draw a wallpaper tile with moulding and a walnut dado."""
    base, thread = WALLPAPERS[paper]
    w, h = WALL_W, WALL_H
    dado = h - 83
    wash(c, (0, 0, w, dado), base, cloth=(40, 52, thread))
    molding(c, 0, w, 0, 12, (156, 120, 94))
    molding(c, 0, w, 12, 4, BRASS_DARK)
    molding(c, 0, w, 48, 4, mix(base, thread, .48))
    center = w / 2
    glass = glazed_opening(c, (center - 52, 65, center + 52, 182),
                           frame=(134, 93, 70), tint=(101, 121, 137))
    c.put(c.mask(lambda p: p.line([(center, 68), (center, 182)], 2.1)) * glass, WOOD_DARK)
    molding(c, center - 51, center + 51, 137, 3.8, (143, 104, 75))
    c.put(c.mask(lambda p: p.poly([
        (center - 51, 135), (center + 51, 92),
        (center + 51, 111), (center - 51, 154),
    ])) * glass, (134, 175, 181), .21)
    wash(c, (0, dado, w, h), (91, 54, 45))
    molding(c, 0, w, dado, 7, WOOD_LIGHT)
    for x in range(0, w, 80):
        rect(c, x + 9, dado + 16, x + 71, h - 11, (63, 38, 35))
        wash(c, (x + 12, dado + 19, x + 68, h - 14), (106, 65, 51))
        rect(c, x + 12, h - 14, x + 68, h - 12, WOOD_LIGHT, .55)
    molding(c, 0, w, h - 8, 8, WOOD_DARK)


# --- Girdle's kitchen -----------------------------------------------------


NICKEL = (196, 202, 210)
NICKEL_DARK = (120, 126, 136)
STOVE_IRON = (46, 48, 56)
COPPER = (196, 110, 64)


def nickel_bar(c, x0, y0, x1, y1):
    m = c.mask(box(x0, y0, x1, y1))
    solid(c, m, NICKEL, ink=INK, ink_width=0.6, light=0.5, shade=0.45, lip=0.5, foot=0.5)


def stove(c, _k, t):
    """The kitchen range. Steam comes from its kettle's spout."""
    c.still("range", lambda q: stove_range(q, None))
    TL.loop(lambda pen, t: TL.smoke(pen, t, (91, 14.5), (2, -38), (2.4, 4.6), count=8, look=TL.STEAM, ink=.8, seed=3, wobble=.22))(c, None, t)


def stove_range(c, _k):
    """A cast-iron kitchen range: its stovepipe up the wall, a warming
    shelf, hob lids on the top plate, the firebox glowing through its
    vents, a nickel-trimmed oven door with a gauge, an ash drawer, a cloth
    on the rail and a copper kettle on the hob."""
    w, h = 104, 96
    g = h
    top = g - 58
    body_x0, body_x1 = 6, w - 6
    # The stovepipe, from the back of the range up out of the frame.
    pipe = c.mask(box(14, -34, 24, top - 18))
    solid(c, pipe, STOVE_IRON, ink=INK, light=0.15, shade=0.2, lip=0, foot=0)
    rect(c, 15.5, -34, 17, top - 18, (92, 96, 108), 0.8)
    for y in (-20, -2):
        nickel_bar(c, 12.5, y, 25.5, y + 2.5)
    c.put(c.mask(lambda p: p.ellipse(19, -10, 3.4, 3.4)), INK)
    c.put(c.mask(lambda p: p.line([(16, -10), (22, -10)], 1.1)), NICKEL)
    # The back and the warming shelf.
    back = c.mask(box(10, top - 22, w - 10, top))
    solid(c, back, STOVE_IRON, ink=INK, light=0.2, shade=0.3)
    for x in range(18, w - 14, 12):
        c.put(c.mask(lambda p, x=x: p.arch(x, top - 18, x + 8, top - 6)), scale(STOVE_IRON, 0.7))
    nickel_bar(c, 8, top - 26, w - 8, top - 22)
    # The body.
    body = c.mask(box(body_x0, top, body_x1, g - 10))
    solid(c, body, STOVE_IRON, ink=INK, light=0.25, shade=0.4)
    nickel_bar(c, body_x0 - 2, top - 4, body_x1 + 2, top + 1)
    nickel_bar(c, body_x0 - 2, g - 13, body_x1 + 2, g - 10)
    # Hob lids on the top plate.
    for x in (30, 70):
        c.put(c.mask(lambda p, x=x: p.ellipse(x, top - 4, 12, 2.5)), INK)
        c.put(c.mask(lambda p, x=x: p.ellipse(x, top - 4.3, 11, 1.8)), (70, 72, 82))
        c.put(c.mask(lambda p, x=x: p.ellipse(x, top - 5.4, 2, 1.2)), NICKEL)
    # The firebox door: a round draught wheel and the fire through its slots.
    fire = c.mask(box(12, top + 9, 36, top + 34))
    solid(c, fire, (62, 64, 74), ink=INK, light=0.3, shade=0.35)
    vents = c.mask(lambda p: [p.rect(15, y, 33, y + 1.6) for y in (top + 25, top + 28, top + 31)])
    c.put(vents, (255, 150, 60))
    c.light(c.mask(box(13, top + 23, 35, top + 34), blur=1.5), (255, 120, 40), 0.55)
    c.put(c.mask(lambda p: p.ellipse(24, top + 16, 5, 5)), INK)
    c.put(c.mask(lambda p: p.ellipse(24, top + 16, 4, 4)), NICKEL_DARK)
    for a in range(0, 360, 45):
        r = math.radians(a)
        c.put(c.mask(lambda p, r=r: p.line([(24, top + 16), (24 + 3.4 * math.cos(r), top + 16 + 3.4 * math.sin(r))], 0.7)), INK)
    c.put(c.mask(lambda p: p.ellipse(24, top + 16, 1.2, 1.2)), NICKEL)
    nickel_bar(c, 30, top + 20, 35, top + 22)
    # The ash drawer.
    ash = c.mask(box(12, top + 37, 36, g - 15))
    solid(c, ash, (58, 60, 70), ink=INK, light=0.25, shade=0.3)
    nickel_bar(c, 20, top + 40, 28, top + 42)
    # The oven door: a nickel frame, an embossed panel, a gauge, the rail.
    oven = c.mask(box(41, top + 6, body_x1 - 4, g - 15))
    solid(c, oven, NICKEL_DARK, ink=INK, light=0.4, shade=0.4)
    panel = c.mask(box(44, top + 9, body_x1 - 7, g - 18))
    solid(c, panel, (62, 64, 74), ink=None, light=0.3, shade=0.35, lip=0.6, foot=0.6)
    emboss = c.mask(lambda p: p.ellipse(66, top + 28, 12, 7))
    c.put(emboss, scale(STOVE_IRON, 0.7))
    c.put(c.mask(lambda p: p.line(infinity_path(66, top + 28, 8, 3.6), 1.0)), NICKEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(66, top + 15, 4, 4)), INK)
    c.put(c.mask(lambda p: p.ellipse(66, top + 15, 3.3, 3.3)), (236, 230, 212))
    c.put(c.mask(lambda p: p.line([(66, top + 15), (68.2, top + 13.2)], 0.6)), CLARET)
    nickel_bar(c, 42, top + 2, body_x1 - 3, top + 4.5)
    # A cloth over the rail.
    cloth = c.mask(lambda p: p.poly([(76, top + 2), (88, top + 2), (89, top + 22), (86, top + 24), (77, top + 21)]))
    solid(c, cloth, CREAM, ink=scale(CREAM, 0.5), ink_width=0.5, light=0.2, shade=0.3, lip=0, foot=0)
    rect(c, 76.5, top + 15, 88.6, top + 17, CLARET, 0.85)
    # Feet.
    for x, d in ((body_x0 + 4, -1), (body_x1 - 4, 1)):
        foot = c.mask(lambda p, x=x, d=d: p.poly([(x - 4, g - 10), (x + 4, g - 10), (x + 2 * d + 1, g - 4), (x + 4 * d, g),
                                                  (x - 2 * d, g), (x - 2, g - 5)]))
        solid(c, foot, STOVE_IRON, ink=INK, light=0.3, shade=0.3, lip=0, foot=0)
    # The kettle on the east hob, a pan on the west one.
    spout = curve([(79, top - 11), (84.6, top - 13), (87, top - 18.6), (90, top - 21.4)], closed=False)
    tube(c, spout, 2.6, COPPER)
    bail = curve([(62.4, top - 21), (62.8, top - 28.4), (70, top - 32.4), (77.2, top - 28.4), (77.6, top - 21)], closed=False)
    tube(c, bail, 1.3)
    kettle = smooth(c, [(59.6, top - 6), (59.6, top - 6), (80.4, top - 6), (80.4, top - 6), (82.4, top - 11.6), (80, top - 18.4), (75.6, top - 22), (64.4, top - 22), (60, top - 18.4), (57.6, top - 11.6)])
    solid(c, kettle, COPPER, ink=INK, light=0.42, shade=0.46, lip=0, foot=0.8)
    gloss(c, smooth(c, [(62, top - 17.6), (64.6, top - 19.6), (63.4, top - 13), (61.4, top - 10)]), (255, 236, 214), 0.8, 0.5)
    c.put(c.mask(lambda p: p.line(curve([(58.4, top - 9.6), (70, top - 8.8), (81.6, top - 9.6)], closed=False), 0.5)) * kettle, scale(COPPER, 0.55), 0.8)
    lid = c.mask(lambda p: p.ellipse(70, top - 21.8, 7.2, 1.9))
    solid(c, lid, COPPER, ink=INK, ink_width=0.5, light=0.5, shade=0.3, lip=0, foot=0)
    pull(c, 70, top - 24.6, 1.3)
    pan = c.mask(box(20, top - 12, 40, top - 6))
    solid(c, pan, (70, 72, 80), ink=INK, light=0.35, shade=0.3)
    tube(c, [(20, top - 10), (8, top - 12)], 1.4, (60, 62, 70), INK)


def willow_plate(c, x, y, r, rim, tag):
    """A plate stood on its edge: a glazed rim with a printed border, the
    well, and a little blue picture."""
    disc = c.mask(lambda p: p.ellipse(x, y, r, r))
    c.put(c.mask(lambda p: p.ellipse(x + 0.9, y + 1.0, r + 0.4, r + 0.4)), (24, 12, 10), 0.55)
    contour(c, disc, INK, 0.45)
    c.paint(disc, c.ramp([(y - r, (252, 250, 244)), (y + r, (208, 206, 206))]))
    c.put(c.mask(lambda p: p.ring(x, y, r - 0.6, 0.7)), rim)
    c.put(c.mask(lambda p: [p.ellipse(x + (r - 2.2) * math.cos(a), y + (r - 2.2) * math.sin(a), 0.55, 0.55) for a in np.linspace(0, math.tau, 16, endpoint=False)]), rim, 0.9)
    c.put(c.mask(lambda p: p.ring(x, y, r - 3.5, 0.45)), scale((208, 206, 206), 0.72), 0.9)
    if tag % 2:
        c.put(c.mask(lambda p: (p.poly([(x - 2.8, y + 1.6), (x + 2.8, y + 1.6), (x + 1.8, y + 2.6), (x - 1.8, y + 2.6)]), p.poly([(x - 0.2, y - 3), (x + 2.2, y + 0.9), (x - 0.2, y + 0.9)]))), rim)
    else:
        c.put(c.mask(lambda p: (p.rect(x - 0.4, y - 0.4, x + 0.4, y + 3), p.ellipse(x - 1.6, y - 1.2, 1.7, 1.4), p.ellipse(x + 1.5, y - 1.6, 1.6, 1.3), p.ellipse(x, y - 2.9, 1.5, 1.2))), rim)
    c.put(c.mask(lambda p: p.line([(x - r * 0.62, y - r * 0.38), (x - r * 0.3, y - r * 0.7)], 0.7)), (255, 255, 255), 0.9)


def preserve_jar(c, x, foot, w, h, fill, cap, tag):
    """A jar of preserves standing on `foot`: glass, fruit, a cloth cap tied
    with string, a paper label."""
    x0, x1, y0 = x - w / 2, x + w / 2, foot - h
    c.put(c.mask(lambda p: p.ellipse(x + 0.5, foot, w * 0.55, 0.7)), (24, 12, 10), 0.6)
    jar = smooth(c, [(x0, foot), (x0, foot), (x1, foot), (x1, foot), (x1, y0 + 5), (x1 - 1.4, y0 + 2.6), (x0 + 1.4, y0 + 2.6), (x0, y0 + 5)])
    contour(c, jar, INK, 0.45)
    c.paint(jar, c.ramp([(y0 + 2.6, (210, 224, 224)), (y0 + 5.0, (196, 212, 212)), (y0 + 5.1, mix(fill, (255, 240, 200), 0.25)), (foot, scale(fill, 0.62))]))
    rng = c.rand("jar", tag)
    fruit = [(rng.uniform(x0 + 1.6, x1 - 1.6), rng.uniform(y0 + 7, foot - 1.6), rng.uniform(1.0, 1.7)) for _ in range(9)]
    c.put(c.mask(lambda p: [p.ellipse(a, b, r, r) for a, b, r in fruit]) * jar, mix(fill, (255, 236, 180), 0.3), 0.55)
    paper = c.mask(box(x - w * 0.32, foot - h * 0.46, x + w * 0.32, foot - h * 0.18))
    c.put(paper, CREAM)
    for k in range(2):
        rect(c, x - w * 0.22, foot - h * 0.40 + k * 1.7, x + w * (0.2 - k * 0.12), foot - h * 0.40 + k * 1.7 + 0.5, (90, 70, 66))
    rect(c, x0 + 0.9, y0 + 5.4, x0 + 1.6, foot - 1.4, (255, 255, 255), 0.75)
    cloth = c.mask(lambda p: p.poly(curve([(x0 + 0.6, y0 + 0.6), (x, y0 - 0.6), (x1 - 0.6, y0 + 0.6), (x1 + 0.9, y0 + 3.6), (x + w * 0.2, y0 + 3.2), (x - w * 0.2, y0 + 3.8), (x0 - 0.9, y0 + 3.6)])))
    solid(c, cloth, cap, ink=INK, ink_width=0.4, light=0.3, shade=0.25, lip=0, foot=0)
    c.put(cloth * (np.sin((c.x - x0) * 3.6) * np.sin((c.y - y0) * 3.6) > 0.1), LINEN, 0.6)
    rect(c, x0 + 0.5, y0 + 2.1, x1 - 0.5, y0 + 2.7, (150, 110, 70))


def tea_cup(c, x, y, colour):
    """A cup hung by its handle on a brass hook at (x, y)."""
    rod(c, curve([(x, y), (x + 0.2, y + 1.8), (x + 1.4, y + 2.4)], closed=False), 0.6, BRASS, ink=INK, ink_width=0.3)
    c.put(c.mask(lambda p: p.ring(x + 1.1, y + 3.6, 1.7, 0.7)), scale(colour, 0.7))
    cup = smooth(c, [(x - 3.8, y + 4), (x - 3.8, y + 4), (x + 3.8, y + 4), (x + 3.8, y + 4), (x + 3.2, y + 8), (x + 1.4, y + 10), (x - 1.4, y + 10), (x - 3.2, y + 8)])
    solid(c, cup, colour, ink=INK, ink_width=0.4, light=0.25, shade=0.25, lip=0.5, foot=0)
    rect(c, x - 3.4, y + 5.4, x + 3.4, y + 6.1, (64, 96, 146), 0.85)


def dresser(c, _k):
    """Girdle's kitchen dresser: willow plates stood behind a guard rail, cups
    on hooks, preserves in the middle of their shelf, two drawers and two
    panelled cupboard doors."""
    w, h = 112, 172
    g = h
    mid = g - 70
    # The rack: side posts, boarded back.
    shaded(c, 4, 8, w - 4, mid, WOOD)
    back = c.mask(box(11, 14, w - 11, mid - 1))
    c.paint(back, c.ramp([(14, (44, 24, 20)), (34, (80, 46, 34)), (mid, (66, 36, 28))]))
    c.tone(back * (c.noise(("dresser", "boards"), 26, 3, 2) - 0.5), 0.2)
    c.put(c.mask(lambda p: [p.rect(x, 14, x + 0.6, mid - 1) for x in np.arange(11 + 10, w - 12, 10)]), (36, 18, 16), 0.9)
    for x0, x1 in ((4.8, 9.8), (w - 9.8, w - 4.8)):
        for k in range(3):
            rect(c, x0 + 0.9 + k * 1.3, 18, x0 + 1.5 + k * 1.3, mid - 6, (58, 30, 24), 0.7)
    # The scalloped apron under the cornice.
    n = 9
    apron = curve([(11, 13), (11, 13)] + [(11 + (w - 22) * (i + 0.5) / n, 18.6 if i % 2 == 0 else 16.0) for i in range(n)] + [(w - 11, 13), (w - 11, 13)])
    solid(c, c.mask(lambda p: p.poly(apron)), WOOD, ink=INK, ink_width=0.6, light=0.25, shade=0.25, lip=0, foot=0.6)
    # The cornice, in three steps, with a carved lemniscate.
    shaded(c, 3, 7, w - 3, 12, WOOD)
    shaded(c, 1.2, 3.4, w - 1.2, 7.4, WOOD_LIGHT)
    shaded(c, 0.6, 0.6, w - 0.6, 3.8, WOOD_DARK)
    # Plates, stood on the first shelf behind a rail.
    shelf_a, shelf_b = 47, 87
    for k, x in enumerate(np.linspace(23, w - 23, 4)):
        willow_plate(c, x, shelf_a - 11.6, 10.2, (52, 84, 142) if k % 3 else (154, 56, 58), k)
    for y in (shelf_a, shelf_b):
        shaded(c, 10, y, w - 10, y + 3.4, WOOD_LIGHT)
        c.tone(c.mask(box(11, y + 3.6, w - 11, y + 8)) * np.clip(1 - (c.y - y - 3.6) / 4.4, 0, 1), -0.45)
    tube(c, [(11, shelf_a - 4.6), (w - 11, shelf_a - 4.6)], 1.2)
    # Cups under it.
    for k, x in enumerate(np.linspace(20, w - 20, 6)):
        tea_cup(c, x, shelf_a + 3.6, LINEN if k % 2 else (196, 216, 222))
    # Preserves, well in from both ends of their shelf.
    jars = ((23, 11, 20, (226, 130, 40), CLARET), (36.5, 10, 17, (150, 34, 44), (70, 104, 150)), (50.5, 12, 22, (222, 184, 84), GREEN),
            (64, 9, 15, (92, 56, 100), CLARET), (76.5, 11, 19, (226, 130, 40), (70, 104, 150)), (89, 10, 17, (110, 134, 60), CLARET))
    for k, (x, jw, jh, fill, cap) in enumerate(jars):
        preserve_jar(c, x, shelf_b, jw, jh, fill, cap, k)
    # The base: worktop, two drawers, two doors, plinth and bun feet.
    shaded(c, 4, mid + 6, w - 4, g - 8, WOOD)
    for k, (x0, x1) in enumerate(((9, w / 2 - 2), (w / 2 + 2, w - 9))):
        solid(c, c.mask(box(x0, mid + 11, x1, mid + 23)), mix(WOOD, WOOD_LIGHT, 0.25), ink=INK, ink_width=0.7, light=0.2, shade=0.22,
              lip=0.7, foot=0.7, grain=0.15, grain_tag=("drawer", k))
        bail_pull(c, (x0 + x1) / 2, mid + 16, 9)
        panel(c, x0, mid + 27, x1, g - 13, WOOD, tag=("door", k))
        hinge = x0 + 0.4 if k == 0 else x1 - 0.4
        for y in (mid + 31, g - 19):
            solid(c, c.mask(box(hinge - 1.1, y, hinge + 1.1, y + 4)), BRASS, ink=INK, ink_width=0.35, light=0.4, shade=0.3, lip=0, foot=0)
    pull(c, w / 2 - 5, mid + 43)
    pull(c, w / 2 + 5, mid + 43)
    shaded(c, 0.8, mid, w - 0.8, mid + 5, WOOD_LIGHT)
    rect(c, 3, mid + 5.4, w - 3, mid + 7.4, (40, 22, 18), 0.6)
    shaded(c, 2, g - 9, w - 2, g - 4.6, WOOD_DARK)
    for x in (10, w - 10):
        solid(c, c.mask(lambda p, x=x: (p.ellipse(x, g - 2.6, 4.6, 2.4), p.rect(x - 3, g - 1.6, x + 3, g))), WOOD_DARK, ink=INK, ink_width=0.4, light=0.35, shade=0.3, lip=0, foot=0)


def kitchen_table(c, _k):
    """A small round kitchen table with a cloth, a bowl of oranges and a
    teapot."""
    w, h = 96, 72
    g = h
    top = g - 44
    c.put(c.mask(lambda p: p.poly([(6, top), (w - 6, top), (w - 2, top + 16), (2, top + 16)])), LINEN)
    c.put(c.mask(lambda p: [p.rect(x, top + 12, x + 6, top + 16) for x in range(4, w - 4, 12)]), CLARET, 0.7)
    # A turned column on three splayed feet.
    c.put(c.mask(lambda p: p.poly([(w / 2 - 5, g - 12), (w / 2 + 5, g - 12), (w / 2 + 26, g - 3), (w / 2 + 26, g), (w / 2 + 19, g), (w / 2, g - 5), (w / 2 - 19, g), (w / 2 - 26, g), (w / 2 - 26, g - 3)])), WOOD)
    rect(c, w / 2 - 3, top + 16, w / 2 + 3, g - 8, WOOD)
    c.put(c.mask(lambda p: [p.ellipse(w / 2, y, rx, 2.4) for y, rx in ((g - 11, 7), (g - 22, 5))]), WOOD)
    c.put(c.mask(lambda p: (p.rect(w / 2 + 1, top + 16, w / 2 + 3, g - 10), p.line([(w / 2 + 6, g - 9), (w / 2 + 25, g - 1.4)], 1.4), p.line([(w / 2 - 6, g - 9), (w / 2 - 25, g - 1.4)], 1.4))), WOOD_DARK)
    # Bowl of oranges.
    for (x, y) in ((24, top - 8), (32, top - 9), (28, top - 15)):
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 5, 5)), ORANGE)
    c.put(c.mask(lambda p: p.poly([(14, top - 6), (42, top - 6), (36, top), (20, top)])), (90, 120, 160))
    # Teapot.
    c.put(c.mask(lambda p: p.ellipse(68, top - 9, 11, 9)), (236, 232, 220))
    c.put(c.mask(lambda p: p.line([(78, top - 10), (86, top - 16)], 2.2)), (236, 232, 220))
    c.put(c.mask(lambda p: p.ellipse(68, top - 18, 4, 2)), BRASS)


# --- Girdle's courtyard ---------------------------------------------------

ORANGE = (240, 140, 40)
ORANGE_LIGHT = (255, 190, 90)
LEAF = (52, 110, 58)
LEAF_LIGHT = (92, 150, 78)
LEAF_DARK = (32, 76, 44)
TERRACOTTA = (184, 92, 58)
STUCCO = (236, 220, 190)


def planter(c, cx, g):
    """A terracotta planter, its foot on `g`, centred on `cx`."""
    c.put(c.mask(lambda p: p.poly([(cx - 34, g - 52), (cx + 34, g - 52), (cx + 26, g), (cx - 26, g)])), TERRACOTTA)
    rect(c, cx - 38, g - 58, cx + 38, g - 48, scale(TERRACOTTA, 1.1))
    rect(c, cx - 38, g - 48, cx + 38, g - 46, scale(TERRACOTTA, 0.7))
    c.put(c.mask(lambda p: p.poly([(cx + 10, g - 46), (cx + 26, g - 46), (cx + 20, g), (cx + 12, g)])), scale(TERRACOTTA, 0.85))
    rect(c, cx - 30, g - 60, cx + 30, g - 56, (90, 64, 44))


def canopy(c, blobs, tag, fruit):
    """Leaves in overlapping blobs, lit from above, oranges and a few white
    blossoms among them."""
    for (x, y, rx, ry) in blobs:
        c.put(c.mask(lambda p, x=x, y=y, rx=rx, ry=ry: p.ellipse(x, y, rx, ry)), LEAF_DARK)
    for (x, y, rx, ry) in blobs:
        c.put(c.mask(lambda p, x=x, y=y, rx=rx, ry=ry: p.ellipse(x, y - 3, rx - 4, ry - 4)), LEAF)
        c.put(c.mask(lambda p, x=x, y=y, rx=rx, ry=ry: p.ellipse(x - rx * 0.25, y - ry * 0.4, rx * 0.5, ry * 0.35)), LEAF_LIGHT, 0.8)
    m = c.mask(lambda p: [p.ellipse(x, y, rx, ry) for (x, y, rx, ry) in blobs])
    c.tone(m * (c.noise(tag, 3, 3, 2) - 0.5), 0.3)
    for (x, y) in fruit:
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x, y, 5.5, 5.5)), ORANGE)
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x - 1.6, y - 1.8, 2, 2)), ORANGE_LIGHT)
        c.put(c.mask(lambda p, x=x, y=y: p.ellipse(x + 0.5, y - 5.5, 1.2, 1)), LEAF_DARK)
    rng = np.random.default_rng(len(tag) * 7 + len(fruit))
    for _ in range(6):
        x, y, rx, ry = blobs[rng.integers(len(blobs))]
        bx, by = x + rng.uniform(-rx, rx) * 0.7, y + rng.uniform(-ry, ry) * 0.7
        c.put(c.mask(lambda p, bx=bx, by=by: p.ellipse(bx, by, 2, 2)), (250, 248, 236))


def orange_tree_round(c, _k):
    w, h = 170, 230
    g, cx = h, w / 2
    c.put(c.mask(lambda p: p.poly([(cx - 6, g - 56), (cx + 6, g - 56), (cx + 4, 110), (cx - 4, 110)])), WOOD)
    c.put(c.mask(lambda p: p.line([(cx, 130), (cx - 26, 96)], 4)), WOOD)
    c.put(c.mask(lambda p: p.line([(cx, 120), (cx + 28, 92)], 4)), WOOD)
    canopy(c, [(cx, 80, 62, 52), (cx - 44, 96, 34, 30), (cx + 44, 94, 36, 30), (cx - 16, 46, 38, 30), (cx + 22, 50, 36, 28)],
           ("orange_tree", "round"),
           [(cx - 40, 100), (cx - 14, 74), (cx + 18, 96), (cx + 44, 80), (cx + 6, 52), (cx - 30, 56), (cx + 30, 116), (cx - 52, 120), (cx + 56, 104)])
    planter(c, cx, g)


def orange_tree_tall(c, _k):
    w, h = 140, 270
    g, cx = h, w / 2
    c.put(c.mask(lambda p: p.poly([(cx - 6, g - 56), (cx + 6, g - 56), (cx + 3, 120), (cx - 3, 120)])), WOOD)
    c.put(c.mask(lambda p: p.line([(cx, 150), (cx - 22, 118)], 3.5)), WOOD)
    canopy(c, [(cx, 110, 48, 44), (cx - 24, 72, 34, 34), (cx + 22, 66, 32, 32), (cx, 34, 30, 28), (cx + 30, 116, 26, 24)],
           ("orange_tree", "tall"),
           [(cx - 30, 110), (cx - 10, 84), (cx + 20, 104), (cx + 30, 70), (cx - 4, 40), (cx - 26, 64), (cx + 8, 132), (cx + 38, 120)])
    planter(c, cx, g)


COURT_W, COURT_H = 320, 220


def courtyard_wall(c, _k):
    """Draw the terracotta coping, garden arches and vines below the skyline."""
    w, h = COURT_W, COURT_H
    wall_top = 10
    wash(c, (0, wall_top, w, h), (157, 124, 108))
    joints = c.mask(lambda p: [p.line([(0, y), (w, y)], .8) for y in range(wall_top + 19, h, 23)])
    c.put(joints, (108, 84, 78), .46)
    molding(c, 0, w, wall_top - 10, 11, TERRACOTTA)
    molding(c, 0, w, wall_top + 4, 7, scale(STUCCO, .83))
    for cx in (80, 240):
        niche = c.mask(lambda p: p.arch(cx - 43, wall_top + 32, cx + 43, h - 28))
        c.put(niche, (134, 105, 93))
        inside = c.mask(lambda p: p.arch(cx - 35, wall_top + 39, cx + 35, h - 28))
        c.paint(inside, c.ramp([(wall_top + 39, (57, 60, 76)), (h - 28, (115, 91, 87))]))
        for x in range(cx - 28, cx + 29, 14):
            c.put(c.mask(box(x, wall_top + 40, x + 1.5, h - 28)) * inside, (67, 69, 72), .67)
        for y in range(wall_top + 66, h - 28, 22):
            c.put(c.mask(box(cx - 35, y, cx + 35, y + 1.2)) * inside, (103, 99, 93))
        molding(c, cx - 46, cx + 46, h - 28, 6, (153, 119, 94))
    for lx in (0, 160, w):
        c.light(c.mask(lambda p: p.ellipse(lx, wall_top + 78, 38, 46), blur=12), LAMP, .32)
        rect(c, lx - 1, wall_top + 29, lx + 1, wall_top + 44, IRON)
        c.put(c.mask(lambda p: p.poly([(lx - 7, wall_top + 44), (lx + 7, wall_top + 44),
                                      (lx + 5, wall_top + 62), (lx - 5, wall_top + 62)])), LAMP)
        molding(c, lx - 8, lx + 8, wall_top + 42, 4, IRON)
        molding(c, lx - 6, lx + 6, wall_top + 60, 3, IRON)
    vine = [(x, wall_top + 18 + 8 * math.sin(x * math.tau / 160)) for x in range(-16, w + 17, 4)]
    c.put(c.mask(lambda p: p.line(vine, 2)), LEAF_DARK)
    c.put(c.mask(lambda p: [p.ellipse(x, y + (4 if x % 16 else -4), 5, 3)
                            for x, y in vine if x % 8 == 0]), LEAF)
    molding(c, 0, w, h - 9, 9, (119, 93, 77))


def courtyard_ground(c, k):
    """The courtyard's ground, in section: terracotta tiles on a bed of
    earth, a band of gravel at the edge."""
    w, h = TILE_W, TILE_H
    k.ground = 0
    rect(c, 0, 0, w, h, (110, 74, 52))
    rect(c, 0, 0, w, 10, TERRACOTTA)
    rect(c, 0, 0, w, 2, scale(TERRACOTTA, 1.2))
    c.put(c.mask(lambda p: [p.rect(x, 0, x + 1.2, 10) for x in range(0, w, 32)]), scale(TERRACOTTA, 0.6))
    rect(c, 0, 10, w, 13, scale(TERRACOTTA, 0.6))
    c.tone(c.mask(box(0, 13, w, h)) * (c.noise(("court_ground", "earth"), 10, 6, 2) - 0.5), 0.15)
    rect(c, 0, h - 6, w, h, (70, 46, 34))


TILE_W, TILE_H = 320, 64


PIECES: Dict[str, Piece] = {
    "math_hotel_bed_double_claret": bed_piece("claret", True),
    "math_hotel_bed_double_green": bed_piece("green", True),
    "math_hotel_bed_single_blue": bed_piece("blue", False),
    "math_hotel_bed_single_cream": bed_piece("cream", False),
    "math_hotel_nightstand": Piece((0, 0, 44, 50), nightstand),
    "math_hotel_telephone": Piece((0, 0, 30, 24), telephone),
    "math_hotel_table_lamp": Piece((0, 0, 32, 48), table_lamp),
    "math_hotel_floor_lamp": Piece((0, 0, 44, 150), floor_lamp),
    "math_hotel_wardrobe": Piece((0, -8, 96, 182), wardrobe),
    "math_hotel_washstand": Piece((0, 0, 84, 150), washstand),
    "math_hotel_radiator": Piece((0, 0, 80, 56), radiator),
    "math_hotel_writing_desk": Piece((0, 0, 124, 84), writing_desk),
    "math_hotel_desk_chair": Piece((0, 0, 46, 86), desk_chair, contacts=(("seat", (23, 47)), ("front", (46, 47)),)),
    "math_hotel_armchair": Piece((0, 0, 82, 80), armchair, contacts=(("seat", (36, 53)), ("front", (82, 53)),)),
    "math_hotel_luggage": Piece((0, 0, 84, 80), luggage),
    "math_hotel_trunk": Piece((0, 0, 96, 56), trunk),
    "math_hotel_housekeeping_cart": Piece((0, 0, 124, 104), housekeeping_cart),
    "math_hotel_painting_harbour": Piece((0, 0, 72, 52), painting_harbour),
    "math_hotel_painting_hylbert": Piece((0, 0, 52, 66), painting_hylbert),
    "math_hotel_painting_proof": Piece((0, 0, 60, 72), painting_proof),
    "math_hotel_window": Piece((0, 0, 136, 156), window),
    "math_hotel_night_court": Piece((0, 0, COURT_VIEW_W, COURT_VIEW_H), night_court),
    "math_hotel_stove": Piece((0, -34, 104, 96), stove, frames=12, frame_ms=110, body=(3.25, -34, 100.75, 96)),
    "math_hotel_dresser": Piece((0, 0, 112, 172), dresser),
    "math_hotel_kitchen_table": Piece((0, 0, 96, 72), kitchen_table),
    "math_hotel_orange_tree_round": Piece((0, 0, 170, 230), orange_tree_round),
    "math_hotel_orange_tree_tall": Piece((0, 0, 140, 270), orange_tree_tall),
    "math_hotel_courtyard_wall": Piece((0, 0, COURT_W, COURT_H), courtyard_wall),
    "math_hotel_courtyard_ground": Piece((0, 0, TILE_W, TILE_H), courtyard_ground),
    **{f"math_hotel_wall_{paper}": Piece((0, 0, WALL_W, WALL_H), lambda c, _k, paper=paper: wall(c, paper))
       for paper in WALLPAPERS},
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
