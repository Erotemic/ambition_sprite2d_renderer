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
  `math_hotel_window` (the hotel's own wing across the court, lit).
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

from ._district_props import Piece, targets
from ._finish import gloss, solid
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

QUILTS = {"claret": CLARET, "green": GREEN, "blue": BLUE, "cream": (214, 196, 160)}


def rect(c, x0, y0, x1, y1, colour, a=1.0):
    c.put(c.mask(box(x0, y0, x1, y1)), colour, a)


def shaded(c, x0, y0, x1, y1, colour, edge=2):
    """A block with a light top edge and a dark foot."""
    rect(c, x0, y0, x1, y1, colour)
    rect(c, x0, y0, x1, y0 + edge, mix(colour, (255, 240, 210), 0.3), 0.8)
    rect(c, x0, y1 - edge, x1, y1, scale(colour, 0.6), 0.8)


def knob(c, x, y, r=1.8):
    c.put(c.mask(lambda p: p.ellipse(x, y, r, r)), BRASS)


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
    return Piece((0, 0, w, h), lambda c, _k: bed(c, w, h, QUILTS[quilt], double=double))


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
    """A desk telephone: a black body, the brass dial, the handset on its
    cradle."""
    w, h = 30, 24
    c.put(c.mask(lambda p: p.poly([(4, h), (w - 4, h), (w - 8, h - 12), (8, h - 12)])), IRON)
    c.put(c.mask(lambda p: p.ellipse(w / 2, h - 6, 5, 3.5)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(w / 2, h - 6, 2, 1.4)), IRON)
    # Handset.
    rect(c, 6, h - 17, w - 6, h - 14, IRON)
    c.put(c.mask(lambda p: (p.ellipse(7, h - 15, 4, 3), p.ellipse(w - 7, h - 15, 4, 3))), IRON)
    rect(c, 8, h - 17, w - 8, h - 16, (110, 110, 116), 0.6)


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


def washstand(c, _k):
    """A marble-topped washstand with its basin and brass taps, an oval
    mirror and a towel on its rail."""
    w, h = 84, 150
    g = h
    top = g - 62
    # The splashback the mirror hangs on, rising from the stand's top.
    shaded(c, 10, 12, w - 10, top, WOOD)
    c.put(c.mask(lambda p: p.arch(10, 0, w - 10, 30)), WOOD)
    rect(c, 14, top - 18, w - 14, top - 2, MARBLE)
    # Mirror.
    c.put(c.mask(lambda p: p.ellipse(w / 2, 34, 22, 30)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(w / 2, 34, 19, 27)), (150, 162, 174))
    c.put(c.mask(lambda p: p.ellipse(w / 2 - 6, 26, 5, 14)), (220, 228, 236), 0.5)
    # Stand.
    shaded(c, 4, top + 10, w - 4, g - 6, WOOD)
    rect(c, 10, top + 16, w - 10, g - 14, WOOD_DARK, 0.4)
    rect(c, 6, g - 6, 12, g, WOOD_DARK)
    rect(c, w - 12, g - 6, w - 6, g, WOOD_DARK)
    # Towel rail and towel.
    rect(c, 2, top + 22, w - 2, top + 24, BRASS)
    rect(c, w - 30, top + 22, w - 12, top + 46, LINEN)
    rect(c, w - 30, top + 40, w - 12, top + 42, CLARET, 0.8)
    # Marble top and basin.
    shaded(c, 0, top, w, top + 10, MARBLE)
    c.tone(c.mask(box(0, top, w, top + 10)) * (c.noise(("washstand", "vein"), 6, 3, 2) - 0.5), 0.2)
    c.put(c.mask(lambda p: p.ellipse(w / 2, top, 20, 6)), (240, 240, 236))
    c.put(c.mask(lambda p: p.ellipse(w / 2, top - 1, 16, 3)), (196, 204, 210))
    # Taps.
    for x in (w / 2 - 14, w / 2 + 14):
        rect(c, x - 1.5, top - 12, x + 1.5, top - 2, BRASS)
        c.put(c.mask(lambda p, x=x: p.ellipse(x, top - 13, 4, 2)), BRASS_LIGHT)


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
    """A balloon-back desk chair in walnut: the carved oval back with a
    buttoned claret pad, a stuffed seat with brass nail heads, turned
    front legs, raked back legs and a stretcher."""
    w, h = 46, 86
    g = h
    seat = g - 32
    # Back leg and stile, raked back, one piece up to the crest.
    stile = c.mask(lambda p: p.poly([(9, g), (12, g), (13, seat), (12, 30), (9, 10), (6, 10), (9, 30), (10, seat)]))
    solid(c, stile, WOOD, ink=INK, ink_width=0.7, light=0.2, shade=0.35, lip=0, foot=0)
    # The stretcher between the legs.
    rect(c, 11, g - 12, w - 9, g - 10, INK)
    rect(c, 11, g - 11.6, w - 9, g - 10.4, WOOD_DARK)
    # The balloon back: a carved oval frame with a buttoned pad.
    cx, cy, rx, ry = 15.5, 25, 9.5, 13
    ring = c.mask(lambda p: p.ellipse(cx, cy, rx, ry))
    solid(c, ring, WOOD, ink=INK, light=0.35, shade=0.3, lip=0.8, foot=0.6)
    pad = c.mask(lambda p: p.ellipse(cx + 0.4, cy + 0.5, rx - 2.6, ry - 2.6))
    solid(c, pad, CLARET, ink=scale(CLARET, 0.4), ink_width=0.5, light=0.3, shade=0.4, lip=0, foot=0)
    c.put(c.mask(lambda p: p.ellipse(cx - 1.5, cy - 4, 2.6, 4.5)), mix(CLARET, (255, 220, 210), 0.3), 0.45)
    c.put(c.mask(lambda p: p.ellipse(cx + 0.4, cy + 0.5, 1.0, 1.0)), scale(CLARET, 0.45))
    # A carved leaf on the crest, the waist under the oval.
    leaf = c.mask(lambda p: p.poly([(cx - 4, cy - ry + 0.5), (cx, cy - ry - 4), (cx + 4, cy - ry + 0.5), (cx, cy - ry + 2)]))
    solid(c, leaf, WOOD_LIGHT, ink=INK, ink_width=0.5, light=0.4, shade=0.2, lip=0, foot=0)
    waist = c.mask(lambda p: p.poly([(cx - 3, cy + ry - 1), (cx + 3, cy + ry - 1), (cx + 1.5, seat - 5), (cx - 1.5, seat - 5)]))
    solid(c, waist, WOOD, ink=INK, ink_width=0.5, light=0.2, shade=0.3, lip=0, foot=0)
    # The seat: a stuffed pad on a rail with nail heads.
    rail = c.mask(box(6, seat, w - 4, seat + 5))
    solid(c, rail, WOOD, ink=INK, light=0.3, shade=0.35, grain=0.1, grain_tag=("chair", "rail"))
    pad = c.mask(lambda p: p.poly([(7, seat + 0.5), (8, seat - 4), (12, seat - 5.5), (w - 8, seat - 5.5), (w - 4, seat - 3), (w - 4, seat + 1)]))
    solid(c, pad, CLARET, ink=INK, light=0.35, shade=0.3, lip=1.0, foot=0)
    c.put(c.mask(lambda p: [p.ellipse(x, seat - 0.8, 0.8, 0.8) for x in np.arange(9, w - 5, 2.6)]), BRASS)
    # Front leg.
    turned_leg(c, w - 8, seat + 5, g, WOOD, 2.6)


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


def cabriole(c, x, top, g, *, east=True, colour=WOOD_DARK):
    """A short cabriole leg: knee out, ankle in, a small pad foot in a brass cup."""
    d = 1 if east else -1
    pts = [(x - 3, top), (x + 3, top), (x + 3 + 2 * d, top + (g - top) * 0.3), (x + 1 * d, g - 5),
           (x + 2.5 * d, g - 3), (x - 2.5 * d, g - 3), (x - 2 + 0 * d, g - 6), (x - 3 + 1 * d, top + (g - top) * 0.4)]
    m = c.mask(lambda p: p.poly(pts))
    solid(c, m, colour, ink=INK, light=0.35, shade=0.3, lip=0.6, foot=0)
    c.put(c.mask(lambda p: p.ellipse(x + 0.5 * d, g - 1.8, 3.4, 1.8)), BRASS_DARK)
    c.put(c.mask(lambda p: p.ellipse(x + 0.5 * d - 1, g - 2.4, 1.4, 0.8)), BRASS_LIGHT)


def armchair(c, _k):
    """A claret velvet wing armchair seen from the east: the tall buttoned
    back and its wing, the seat cushion, a scroll arm, brass nail heads
    along the rail, short cabriole legs."""
    w, h = 82, 80
    g = h
    rail_top, rail_bot = g - 30, g - 17
    velvet = CLARET
    # Back leg, behind everything.
    cabriole(c, 13, rail_bot - 1, g, east=False)
    # The back: tall, its top rolled toward us, buttoned.
    back = c.mask(lambda p: p.poly([(8, rail_bot), (5, 22), (6, 9), (12, 3), (24, 2), (32, 6), (34, 14),
                                    (33, rail_top)]))
    solid(c, back, scale(velvet, 0.9), ink=INK, light=0.25, shade=0.45, lip=0, foot=0)
    tufting(c, back, 10, 10, 32, rail_top, scale(velvet, 0.9))
    roll = c.mask(lambda p: p.poly([(6, 10), (12, 3), (24, 2), (32, 6), (34, 12), (26, 9), (14, 9), (8, 14)]))
    solid(c, roll, mix(velvet, (255, 210, 200), 0.12), light=0.35, shade=0.2, lip=0.8, foot=0)
    # The wing, swept forward from the back's top.
    wing = c.mask(lambda p: p.poly([(30, 6), (40, 8), (46, 16), (45, 30), (40, 40), (34, 42), (33, 12)]))
    solid(c, wing, velvet, ink=INK, light=0.3, shade=0.35, lip=0.8, foot=0)
    c.put(c.mask(lambda p: p.line([(33, 9), (41, 12), (44, 22), (42, 34)], 0.9)), mix(velvet, (255, 220, 210), 0.35), 0.7)
    # Seat cushion.
    seat = c.mask(lambda p: p.poly([(30, rail_top - 10), (w - 16, rail_top - 11), (w - 12, rail_top - 7),
                                    (w - 13, rail_top + 1), (30, rail_top + 1)]))
    solid(c, seat, velvet, ink=INK, light=0.32, shade=0.3, lip=1.0, foot=0.8)
    c.put(c.mask(lambda p: p.line([(32, rail_top - 4.5), (w - 14, rail_top - 5)], 0.6)), scale(velvet, 0.65), 0.8)
    # Seat rail with nail heads.
    rail = c.mask(lambda p: p.poly([(8, rail_top), (w - 9, rail_top), (w - 8, rail_bot), (9, rail_bot)]))
    solid(c, rail, scale(velvet, 0.92), ink=INK, light=0.15, shade=0.35, lip=0.6, foot=0)
    c.put(c.mask(box(9, rail_bot - 3, w - 9, rail_bot - 2.2)), scale(velvet, 0.6))
    c.put(c.mask(lambda p: [p.ellipse(x, rail_bot - 4.8, 1.0, 1.0) for x in np.arange(11, w - 9, 3.2)]), BRASS)
    c.put(c.mask(lambda p: [p.ellipse(x - 0.3, rail_bot - 5.1, 0.4, 0.4) for x in np.arange(11, w - 9, 3.2)]), BRASS_LIGHT)
    # The arm: a panel under a roll that ends in a volute.
    arm = c.mask(lambda p: p.poly([(w - 27, rail_top - 11), (w - 9, rail_top - 11), (w - 7, rail_bot), (w - 26, rail_bot)]))
    solid(c, arm, velvet, ink=INK, light=0.2, shade=0.4, lip=0, foot=0)
    scroll = c.mask(lambda p: p.poly([(w - 28, rail_top - 9), (w - 27, rail_top - 14), (w - 10, rail_top - 16),
                                      (w - 6, rail_top - 12), (w - 8, rail_top - 8), (w - 26, rail_top - 7)]))
    solid(c, scroll, mix(velvet, (255, 210, 200), 0.1), ink=INK, light=0.45, shade=0.3, lip=1.0, foot=0)
    c.put(c.mask(lambda p: p.ellipse(w - 9, rail_top - 11.5, 3.6, 4.2)), INK)
    c.put(c.mask(lambda p: p.ellipse(w - 9, rail_top - 11.5, 2.9, 3.5)), scale(velvet, 0.8))
    c.put(c.mask(lambda p: p.ring(w - 9.2, rail_top - 11.2, 1.6, 0.6)), mix(velvet, (255, 220, 210), 0.35))
    c.put(c.mask(lambda p: [p.ellipse(w - 9, rail_top - 6 + k * 3.2, 0.9, 0.9) for k in range(5)]), BRASS)
    # Front leg.
    cabriole(c, w - 14, rail_bot - 1, g, east=True)
    rect(c, 10, rail_bot - 0.5, w - 10, rail_bot + 1.5, WOOD_DARK)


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


def trunk(c, _k):
    """A steamer trunk, banded in brass, on the floor."""
    w, h = 96, 56
    g = h
    shaded(c, 2, 12, w - 2, g, (66, 82, 70))
    c.put(c.mask(lambda p: p.arch(2, 0, w - 2, 24)), (66, 82, 70))
    rect(c, 2, 16, w - 2, 19, BRASS_DARK)
    for x in (18, w - 22):
        rect(c, x, 2, x + 4, g, BRASS_DARK)
    rect(c, w / 2 - 5, 16, w / 2 + 5, 26, BRASS)
    c.put(c.mask(lambda p: p.ellipse(w / 2, 22, 1.5, 2.5)), IRON)


# --- the staff's ----------------------------------------------------------


def tube(c, pts, width, colour=BRASS, ink=INK):
    """A round brass tube along `pts`: contour, body, a lit line along it."""
    c.put(c.mask(lambda p: p.line(pts, width + 1.4)), ink)
    c.put(c.mask(lambda p: p.line(pts, width)), colour)
    lit = [(x - width * 0.18, y - width * 0.18) for x, y in pts]
    c.put(c.mask(lambda p: p.line(lit, max(0.6, width * 0.3))), BRASS_LIGHT, 0.85)


def caster(c, x, g):
    """A swivel caster: a plate, a fork, a rubber wheel with a brass hub."""
    rect(c, x - 4, g - 13, x + 4, g - 11, INK)
    c.put(c.mask(lambda p: p.poly([(x - 3, g - 11), (x + 3, g - 11), (x + 4, g - 5), (x - 4, g - 5)])), INK)
    c.put(c.mask(lambda p: p.poly([(x - 2, g - 11), (x + 2, g - 11), (x + 3, g - 6), (x - 3, g - 6)])), (96, 94, 100))
    c.put(c.mask(lambda p: p.ellipse(x + 1, g - 4, 4.2, 4.2)), INK)
    c.put(c.mask(lambda p: p.ellipse(x + 1, g - 4, 3.2, 3.2)), (58, 56, 62))
    c.put(c.mask(lambda p: p.ellipse(x + 1, g - 4, 1.3, 1.3)), BRASS_LIGHT)


def towel(c, x, y, w, h, colour, band, tag):
    """A folded towel seen from the front: the rounded fold toward us, a
    lighter top, a woven band near one end."""
    m = c.mask(lambda p: p.poly([(x + 1.5, y), (x + w - 1.5, y), (x + w, y + 1.5), (x + w, y + h - 1),
                                 (x + w - 1.5, y + h), (x + 1.5, y + h), (x, y + h - 1), (x, y + 1.5)]))
    solid(c, m, colour, ink=scale(colour, 0.45), ink_width=0.6, light=0.25, shade=0.3, lip=0.8, foot=0.8)
    c.tone(m * (c.noise(("towel", tag), 18, 4, 2) - 0.5), 0.12)
    c.put(c.mask(box(x + w * 0.7, y + 0.6, x + w * 0.7 + 2.4, y + h - 0.6)), band, 0.85)
    c.put(c.mask(box(x + 2, y + h * 0.5, x + w * 0.6, y + h * 0.5 + 0.5)), scale(colour, 0.75), 0.7)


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
    tube(c, [(x0 + 56, deck_y - 27), (x0 + 47, deck_y - 8)], 1.4, WOOD_LIGHT, INK)
    pail = c.mask(lambda p: p.poly([(x0 + 38, deck_y - 18), (x0 + 60, deck_y - 18), (x0 + 57, deck_y), (x0 + 41, deck_y)]))
    solid(c, pail, (150, 156, 164), ink=INK, light=0.3, shade=0.35)
    for y in (deck_y - 15, deck_y - 6):
        rect(c, x0 + 39, y, x0 + 59, y + 1, (110, 116, 124))
    c.put(c.mask(lambda p: p.line([(x0 + 38, deck_y - 17), (x0 + 49, deck_y - 26), (x0 + 60, deck_y - 17)], 0.7)), (110, 116, 124))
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
    c.put(c.mask(lambda p: p.line([(x0 + 24, top_y - 1), (x0 + 18, top_y - 20)], 1.2)), WOOD_DARK)
    rng = c.rand("duster")
    plumes = [(x0 + 17 + rng.uniform(-5, 5), top_y - 24 + rng.uniform(-5, 4), rng.uniform(2.2, 3.4)) for _ in range(16)]
    c.put(c.mask(lambda p: [p.ellipse(x, y, r + 0.8, r + 0.8) for x, y, r in plumes]), (120, 70, 90))
    for k, (x, y, r) in enumerate(plumes):
        c.put(c.mask(lambda p, x=x, y=y, r=r: p.ellipse(x, y, r, r * 0.8)), ((200, 140, 160), (236, 206, 200), (176, 116, 144))[k % 3])
    c.put(c.mask(lambda p: [p.ellipse(x - r * 0.3, y - r * 0.35, r * 0.4, r * 0.25) for x, y, r in plumes[::3]]), (250, 236, 236), 0.7)
    # Casters.
    tube(c, [(x0, g - 14), (18, g - 14)], 1.4, BRASS_DARK)
    for x in (18, x0 + 2, x1 - 2):
        caster(c, x, g)


# --- on the walls ---------------------------------------------------------


def frame_of(c, w, h, inner):
    rect(c, 0, 0, w, h, BRASS_DARK)
    rect(c, 2, 2, w - 2, h - 2, BRASS)
    rect(c, 5, 5, w - 5, h - 5, BRASS_DARK)
    inner(6, 6, w - 6, h - 6)


def painting_harbour(c, _k):
    w, h = 72, 52

    def inner(x0, y0, x1, y1):
        rect(c, x0, y0, x1, y1, (150, 180, 200))
        rect(c, x0, (y0 + y1) / 2 + 4, x1, y1, (60, 90, 120))
        c.put(c.mask(lambda p: p.ellipse(x1 - 14, y0 + 10, 5, 5)), (250, 230, 170))
        c.put(c.mask(lambda p: p.poly([(x0 + 16, y1 - 12), (x0 + 36, y1 - 12), (x0 + 32, y1 - 6), (x0 + 20, y1 - 6)])), (90, 60, 40))
        rect(c, x0 + 25, y0 + 10, x0 + 26, y1 - 12, (90, 60, 40))
        c.put(c.mask(lambda p: p.poly([(x0 + 26, y0 + 12), (x0 + 38, y1 - 14), (x0 + 26, y1 - 14)])), LINEN)
    frame_of(c, w, h, inner)


def painting_hylbert(c, _k):
    """A portrait of the proprietor: a hat, a moustache, the hotel's
    infinity on a green ground."""
    w, h = 52, 66

    def inner(x0, y0, x1, y1):
        rect(c, x0, y0, x1, y1, GREEN)
        cx = (x0 + x1) / 2
        c.put(c.mask(lambda p: p.poly([(cx - 14, y1), (cx + 14, y1), (cx + 10, y1 - 16), (cx - 10, y1 - 16)])), (40, 40, 50))
        c.put(c.mask(lambda p: p.ellipse(cx, y1 - 26, 9, 11)), (230, 190, 160))
        rect(c, cx - 11, y1 - 40, cx + 11, y1 - 36, (40, 40, 50))
        rect(c, cx - 7, y1 - 50, cx + 7, y1 - 38, (40, 40, 50))
        c.put(c.mask(lambda p: p.ellipse(cx, y1 - 22, 6, 2)), (90, 60, 40))
        pts = [(cx + 8 * math.cos(t), y0 + 6 + 3 * math.sin(2 * t)) for t in np.linspace(0, math.tau, 40)]
        c.put(c.mask(lambda p: p.line(pts, 1.0)), (232, 190, 90))
    frame_of(c, w, h, inner)


def painting_proof(c, _k):
    """A framed proof on cream paper: lines of working, a boxed result."""
    w, h = 60, 72

    def inner(x0, y0, x1, y1):
        rect(c, x0, y0, x1, y1, (238, 228, 200))
        for k, y in enumerate(range(int(y0) + 6, int(y1) - 14, 6)):
            rect(c, x0 + 4 + (k % 3) * 3, y, x1 - 6 - (k * 5) % 14, y + 1, (60, 60, 80), 0.7)
        rect(c, x0 + 10, y1 - 12, x1 - 10, y1 - 4, (60, 60, 80), 0.9)
        rect(c, x0 + 11, y1 - 11, x1 - 11, y1 - 5, (238, 228, 200))
        rect(c, x1 - 9, y1 - 9, x1 - 5, y1 - 5, (60, 60, 80))
    frame_of(c, w, h, inner)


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
    """A tall window onto the court at night: across it, more of the
    hotel's own wings, window after lit window; claret curtains."""
    w, h = 112, 156
    glass = c.mask(box(6, 6, w - 6, h - 14))
    c.paint(glass, c.ramp([(6, NIGHT), (40, (77, 75, 112)), (h - 14, (114, 101, 124))]))
    opposite_wing(c, (7, 40, 56, h - 14), (69, 65, 87), 4, 6)
    opposite_wing(c, (56, 59, w - 7, h - 14), (95, 75, 91), 4, 4)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 0.7, 0.7) for x, y in ((20, 14), (52, 24), (88, 12), (70, 30))]), (240, 240, 255))
    sheen = c.mask(lambda p: p.poly([(6, 51), (w - 6, 9), (w - 6, 30), (6, 72)]))
    c.put(sheen * glass, (167, 184, 204), .12)
    # Sash bars and frame.
    rect(c, w / 2 - 1.5, 6, w / 2 + 1.5, h - 14, CREAM)
    rect(c, 6, h / 2 - 8, w - 6, h / 2 - 5, CREAM)
    for (x0, y0, x1, y1) in ((0, 0, w, 6), (0, 0, 6, h - 10), (w - 6, 0, w, h - 10)):
        rect(c, x0, y0, x1, y1, CREAM)
    shaded(c, -2, h - 14, w + 2, h - 6, CREAM)
    # Curtains, tied back, and the pelmet.
    for side in (0, 1):
        if side == 0:
            pts = [(0, 6), (22, 6), (12, h * 0.55), (18, h - 10), (0, h - 10)]
        else:
            pts = [(w, 6), (w - 22, 6), (w - 12, h * 0.55), (w - 18, h - 10), (w, h - 10)]
        cur = c.mask(lambda p, pts=pts: p.poly(pts))
        c.put(cur, CLARET)
        c.put(cur * ((c.x.astype(np.int32) % 6) < 2).astype(np.float32), scale(CLARET, 0.75), 0.8)
        tie_x = 14 if side == 0 else w - 14
        rect(c, tie_x - 6, h * 0.55 - 2, tie_x + 6, h * 0.55 + 2, BRASS)
    shaded(c, -2, 0, w + 2, 12, CLARET)
    rect(c, -2, 10, w + 2, 12, BRASS)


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


def stove(c, _k):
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
    kettle = c.mask(lambda p: p.poly([(60, top - 6), (80, top - 6), (82, top - 12), (78, top - 22), (62, top - 22), (58, top - 12)]))
    solid(c, kettle, COPPER, ink=INK, light=0.45, shade=0.4)
    gloss(c, c.mask(lambda p: p.ellipse(65, top - 15, 1.6, 4)), amount=0.6, blur=0.5)
    c.put(c.mask(lambda p: p.line([(81, top - 12), (88, top - 20), (90, top - 21)], 2.6)), INK)
    c.put(c.mask(lambda p: p.line([(81, top - 12), (88, top - 20), (90, top - 21)], 1.6)), COPPER)
    lid = c.mask(lambda p: p.ellipse(70, top - 22, 8, 2.2))
    solid(c, lid, COPPER, ink=INK, ink_width=0.5, light=0.5, shade=0.3, lip=0, foot=0)
    c.put(c.mask(lambda p: p.ellipse(70, top - 24.5, 1.8, 1.4)), INK)
    bail = [(63, top - 22), (64, top - 29), (70, top - 32), (76, top - 29), (77, top - 22)]
    c.put(c.mask(lambda p: p.line(bail, 2.0)), INK)
    c.put(c.mask(lambda p: p.line(bail, 1.1)), BRASS)
    steam = c.mask(lambda p: p.line([(91, top - 22), (93, top - 27), (91, top - 31), (93, top - 36)], 1.6), blur=1.0)
    c.put(steam, (240, 240, 245), 0.45)
    pan = c.mask(box(20, top - 12, 40, top - 6))
    solid(c, pan, (70, 72, 80), ink=INK, light=0.35, shade=0.3)
    tube(c, [(20, top - 10), (8, top - 12)], 1.4, (60, 62, 70), INK)


def dresser(c, _k):
    """A kitchen dresser: plates on its rack, jars on its shelf, cupboard
    doors below."""
    w, h = 112, 172
    g = h
    mid = g - 70
    shaded(c, 4, 6, w - 4, mid, WOOD)
    rect(c, 10, 12, w - 10, mid - 4, WOOD_DARK, 0.6)
    shaded(c, 0, 0, w, 8, WOOD_DARK)
    for y in (48, 88):
        rect(c, 10, y, w - 10, y + 3, WOOD_LIGHT)
    # Plates on the top shelf, jars on the next.
    for k, x in enumerate(range(18, w - 14, 18)):
        c.put(c.mask(lambda p, x=x: p.ellipse(x, 34, 8, 13)), (236, 234, 226))
        c.put(c.mask(lambda p, x=x: p.ellipse(x, 34, 5, 9)), (120, 150, 190) if k % 2 else (200, 120, 110), 0.6)
    for k, x in enumerate(range(16, w - 14, 16)):
        col = ((230, 150, 60), (180, 60, 50), (240, 220, 160), (120, 90, 60))[k % 4]
        rect(c, x, 66, x + 10, 88, (210, 220, 220), 0.7)
        rect(c, x + 1, 72, x + 9, 87, col)
        rect(c, x, 64, x + 10, 67, BRASS_DARK)
    # The cupboard.
    shaded(c, 0, mid, w, mid + 8, WOOD_DARK)
    shaded(c, 4, mid + 8, w - 4, g - 4, WOOD)
    for x0 in (8, w / 2 + 2):
        rect(c, x0, mid + 14, x0 + w / 2 - 10, g - 10, WOOD_DARK, 0.45)
    knob(c, w / 2 - 6, mid + 34)
    knob(c, w / 2 + 6, mid + 34)
    rect(c, 6, g - 4, 12, g, WOOD_DARK)
    rect(c, w - 12, g - 4, w - 6, g, WOOD_DARK)


def kitchen_table(c, _k):
    """A small round kitchen table with a cloth, a bowl of oranges and a
    teapot."""
    w, h = 96, 72
    g = h
    top = g - 44
    c.put(c.mask(lambda p: p.poly([(6, top), (w - 6, top), (w - 2, top + 16), (2, top + 16)])), LINEN)
    c.put(c.mask(lambda p: [p.rect(x, top + 12, x + 6, top + 16) for x in range(4, w - 4, 12)]), CLARET, 0.7)
    rect(c, w / 2 - 3, top + 16, w / 2 + 3, g - 4, WOOD)
    c.put(c.mask(lambda p: p.ellipse(w / 2, g - 2, 18, 3)), WOOD_DARK)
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
    "math_hotel_desk_chair": Piece((0, 0, 46, 86), desk_chair),
    "math_hotel_armchair": Piece((0, 0, 82, 80), armchair),
    "math_hotel_luggage": Piece((0, 0, 84, 80), luggage),
    "math_hotel_trunk": Piece((0, 0, 96, 56), trunk),
    "math_hotel_housekeeping_cart": Piece((0, 0, 124, 104), housekeeping_cart),
    "math_hotel_painting_harbour": Piece((0, 0, 72, 52), painting_harbour),
    "math_hotel_painting_hylbert": Piece((0, 0, 52, 66), painting_hylbert),
    "math_hotel_painting_proof": Piece((0, 0, 60, 72), painting_proof),
    "math_hotel_window": Piece((-2, 0, 114, 156), window),
    "math_hotel_stove": Piece((0, -34, 104, 96), stove),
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
