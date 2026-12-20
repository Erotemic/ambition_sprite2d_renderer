"""The fittings of a gate of the gate network: what a traveller uses and what
keeps a ring running.

- ``gate_dialer``: the console a traveller dials from, in the ring's bronze.
  A pedestal with a sloped top holding a round dial, laid out as the ring
  is: the fifteen glyphs (``glyphs.legally_distinct``) lit cyan over the
  arch, Δ at the top, and in the bottom slice, where the gate has its base,
  a big solid Δ: the press that engages a dial. Seen at the slant. A small screen stands behind it. The game draws the terminal's
  press button over the brass plate on the front. Every dialed round ring
  has one beside it.
- ``gate_dialer_triangle``: the same console for the triangle gate
  (``triangle_gate``), to stand in place of ``gate_dialer`` beside it. Its
  dial is an upright triangle laid out as the gate's sides: ΛΕΓΑΛΛΥ up the
  left side, the Δ at the apex, ΙΣΤΙΝΧΤ down the right side, each foot
  toward the opening, and the press in the base, where the gate has its
  pedestal. The frame, the pedestal, the plate and the floor line are the
  round dialer's.
- ``gate_power_cabinet``: the ring's power: a grey cabinet with a meter, a
  lever, warning stripes and the conduit that runs out of its side to the
  ring. Rings are expensive to run, and every gate hall shows it.
- ``gate_traffic_board``: the board of arrivals and departures over a public
  gate: addresses in the gate's glyphs, each with its lamp (one red), under
  the word GATES.
- ``gate_transit_bags``: a wall dispenser of bags for the sickness organic
  travellers get in transit. A robot has no use for it.

Drawn in world units at `PX` pixels to the unit; the bottom of the frame is
the floor. No drop shadow, and no portal: a portal is the portal
presentation's, never art.

Animations:

- ``idle``: 1 frame.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...glyphs.legally_distinct import ARCH_GAP_DEG, GLYPHS, Placement, arch_angle, glyphs_mask, spell
from . import triangle_gate as tri_gate
from ._town_kit import Canvas, box
from .castle_godwin import lettering

#: Pixels of the frame to one world unit.
PX = 2

STEEL = (88, 96, 108)
STEEL_LIGHT = (150, 160, 174)
STEEL_DARK = (40, 44, 52)
BRASS = (176, 140, 78)
BRASS_DARK = (106, 80, 44)
AMBER = (255, 158, 61)
AMBER_DIM = (120, 64, 26)
RED = (210, 44, 40)
GREEN = (90, 200, 110)
CREAM = (236, 226, 200)
INK = (22, 22, 26)
HAZARD = (232, 186, 40)

WOOD = (86, 64, 44)
WOOD_DARK = (48, 35, 24)
WOOD_LIGHT = (140, 108, 72)
CYAN = (127, 243, 255)
CYAN_GLOW = (57, 212, 255)
SCREEN = (16, 42, 52)


# Match the old bronze and dark plaques of the gate assemblies.
DIAL_EDGE = (30, 23, 20)
DIAL_BRONZE = (147, 110, 72)
DIAL_GOLD = (202, 163, 105)
DIAL_SHADE = (83, 61, 43)
DIAL_CASE = (53, 48, 44)
DIAL_FACE = (37, 40, 42)
DIAL_KEY = (37, 46, 48)


def _dial_keys(c: Canvas, cx: float, cy: float, slant: float,
               pose: Callable[[int], Tuple[float, float, float]],
               width: float, length: float) -> None:
    """Individual chamfered plaques under the existing fifteen glyphs.

    Construct in the dial's own plane before foreshortening, just like
    the glyphs. Leave a narrow gap between adjacent keys.
    """
    def plaques(inset):
        w, h = width / 2 - inset, length / 2 - inset
        cut = 0.5
        local = [(-w + cut, -h), (w - cut, -h), (w, -h + cut),
                 (w, h - cut), (w - cut, h), (-w + cut, h),
                 (-w, h - cut), (-w, -h + cut)]
        result = []
        for glyph in GLYPHS:
            dx, dy, out = pose(glyph.index)
            a = math.radians(out)
            nx, ny = math.cos(a), math.sin(a)
            tx, ty = -ny, nx
            result.append([(cx + dx + u * tx + v * nx,
                            cy + (dy + u * ty + v * ny) * slant)
                           for u, v in local])
        return result

    for inset, colour in ((0.0, (109, 91, 72)), (0.30, DIAL_KEY)):
        shapes = plaques(inset)
        c.put(c.mask(lambda p: [p.poly(shape) for shape in shapes]), colour)


def _dial_glyphs(c: Canvas, cx: float, cy: float, cap: float, slant: float, pose: Callable[[int], Tuple[float, float, float]]) -> np.ndarray:
    """The coverage of the fifteen glyphs on a dial centred at (cx, cy)
    (units), seen at a slant that shortens the dial to ``slant`` of its
    height. ``pose(index)`` gives where glyph ``index`` stands in the dial's
    plane (units from the centre) and the way its head points (degrees), as
    the gate's ring or the triangle gate's sides set it."""
    px, py, k = (cx - c.o[0]) * c.k, (cy - c.o[1]) * c.k, c.k
    placements = []
    for glyph in GLYPHS:
        dx, dy, out = pose(glyph.index)
        placements.append(Placement(glyph, (px + dx * k, py + dy * k), cap * k, out + 90.0))
    squash = f"translate({px:.3f} {py:.3f}) scale(1 {slant}) translate({-px:.3f} {-py:.3f})"
    return glyphs_mask(placements, (c.W, c.H), transform=squash)


def _dial_press(c: Canvas, cx: float, top: float, foot: float, half: float) -> None:
    """The accept press: a solid Δ from ``top`` to ``foot``, ``half`` of its
    foot wide, raised on a bronze bezel."""
    press = [(cx, top), (cx + half, foot), (cx - half, foot)]
    bezel = [(cx, top - 1.2), (cx + half + 1.4, foot + 0.8),
             (cx - half - 1.4, foot + 0.8)]
    c.put(c.mask(lambda p: p.poly([(x, y + 0.65) for x, y in bezel])), DIAL_EDGE)
    c.put(c.mask(lambda p: p.poly(bezel)), DIAL_GOLD)
    c.put(c.mask(lambda p: p.poly(press)), SCREEN)
    key = [(cx, top + 0.9), (cx + half - 0.9, foot - 0.65),
           (cx - half + 0.9, foot - 0.65)]
    c.put(c.mask(lambda p: p.poly(key), blur=0.6), CYAN_GLOW, 0.35)
    c.put(c.mask(lambda p: p.poly(key)), (113, 220, 226))
    c.put(c.mask(lambda p: p.line([key[2], key[0], key[1]], 0.45)), (216, 255, 253))


def _round_dial(c: Canvas, cx: float) -> None:
    """The round gate's dial, seen at the slant: a bronze rim, the glyph
    band laid out as the ring (``arch_angle``), a bronze hub and its dark
    centre, and the press in the slice the glyphs leave open."""
    cy, slant = 22.5, 0.5
    # Machined concentric rim, matching the actual ring's bronze band.
    for radius, colour in ((18.8, DIAL_EDGE), (18.1, DIAL_GOLD),
                           (17.2, DIAL_BRONZE), (16.0, DIAL_FACE),
                           (9.2, DIAL_GOLD), (8.5, DIAL_SHADE),
                           (7.6, DIAL_FACE), (6.4, SCREEN)):
        c.put(c.mask(lambda p: p.ellipse(cx, cy, radius, radius * slant)), colour)

    def ring(index: int) -> Tuple[float, float, float]:
        ang = arch_angle(index)
        rad = math.radians(ang)
        return 12.6 * math.cos(rad), 12.6 * math.sin(rad), ang

    _dial_keys(c, cx, cy, slant, ring, 3.8, 5.6)
    glyphs = _dial_glyphs(c, cx, cy, 3.6, slant, ring)
    c.put(c.soften(glyphs, 0.35), CYAN_GLOW, 0.36)
    c.put(glyphs, (163, 250, 255))
    # The press bites into the band and the hub.
    half = 12.6 * math.sin(math.radians(ARCH_GAP_DEG / 2.0)) * 0.62
    _dial_press(c, cx, cy + 3.2 * slant * 2.0 - 4.4, cy + 15.2 * slant, half)


#: The triangle dial (``gate_dialer_triangle``), in its own plane: the
#: inradius of its bronze rim, of its glyph band's outer and inner edges, and
#: of its opening (the triangle gate's).
TRI_DIAL_RIM = 12.0
TRI_DIAL_BAND_OUT = 11.0
TRI_DIAL_BAND_IN = 5.6
TRI_DIAL_OPEN = 4.6
#: The glyphs on its sides: their size, the gap from the band's apex corner
#: to the first, and the distance between neighbours.
TRI_DIAL_CAP = 3.1
TRI_DIAL_FIRST = 5.0
TRI_DIAL_PITCH = 3.7


def _triangle(cx: float, cy: float, in_r: float, slant: float) -> List[Tuple[float, float]]:
    """An upright triangle about (cx, cy), inradius ``in_r`` in the dial's
    plane, seen at ``slant``: apex, lower right, lower left (the triangle
    gate's ``_triangle``)."""
    return [(cx + 2.0 * in_r * math.cos(math.radians(a)), cy + 2.0 * in_r * math.sin(math.radians(a)) * slant) for a in tri_gate.CORNER_DEGS]


def _triangle_side(index: int) -> Tuple[float, float, float]:
    """Where glyph ``index`` stands on the triangle dial, as on the triangle
    gate (``triangle_gate._chevron_pose``): ΛΕΓΑΛΛΥ up the left side, the Δ
    at the apex, ΙΣΤΙΝΧΤ down the right side, each foot toward the
    opening."""
    mid = (TRI_DIAL_BAND_OUT + TRI_DIAL_BAND_IN) / 2.0
    if index == tri_gate.APEX_INDEX:
        rad = math.radians(tri_gate.APEX_DEG)
        out = 2.0 * mid - 1.0
        return out * math.cos(rad), out * math.sin(rad), tri_gate.APEX_DEG
    left = index < tri_gate.APEX_INDEX
    from_apex = tri_gate.PER_SIDE - 1 - index if left else index - tri_gate.APEX_INDEX - 1
    # From the side's middle toward the apex corner.
    up = math.sqrt(3.0) * mid - TRI_DIAL_FIRST - from_apex * TRI_DIAL_PITCH
    normal = tri_gate.LEFT_NORMAL_DEG if left else tri_gate.RIGHT_NORMAL_DEG
    n, t = math.radians(normal), math.radians(normal + 90.0)
    # The left side's clockwise way is up, the right side's down.
    along = up if left else -up
    return mid * math.cos(n) + along * math.cos(t), mid * math.sin(n) + along * math.sin(t), normal


def _triangle_dial(c: Canvas, cx: float) -> None:
    """The triangle gate's dial, seen at the slant: the round dial's parts
    on an upright triangle. The glyphs along the sides, the Δ at the apex,
    and the press in the base, where the gate has its pedestal."""
    cy, slant = 25.4, 0.5
    # The same machined rim, formed into the triangle gate's geometry.
    for radius, colour in ((TRI_DIAL_RIM + 0.4, DIAL_EDGE),
                           (TRI_DIAL_RIM, DIAL_GOLD),
                           (TRI_DIAL_RIM - 0.5, DIAL_BRONZE),
                           (TRI_DIAL_BAND_OUT, DIAL_FACE),
                           (TRI_DIAL_BAND_IN, DIAL_GOLD),
                           (TRI_DIAL_OPEN + 0.4, DIAL_SHADE),
                           (TRI_DIAL_OPEN - 0.25, SCREEN)):
        c.put(c.mask(lambda p: p.poly(_triangle(cx, cy, radius, slant))), colour)
    _dial_keys(c, cx, cy, slant, _triangle_side, 3.3, 4.8)
    glyphs = _dial_glyphs(c, cx, cy, TRI_DIAL_CAP, slant, _triangle_side)
    c.put(c.soften(glyphs, 0.35), CYAN_GLOW, 0.36)
    c.put(glyphs, (163, 250, 255))
    # The press stands on the base and rises into the opening.
    foot = cy + TRI_DIAL_BAND_OUT * slant
    _dial_press(c, cx, cy - 2.0 * TRI_DIAL_OPEN * slant + 0.6, foot, 5.2)


def _dialer_console(c: Canvas, dial: Callable[[Canvas, float], None], damage: float = 0.0, lit: bool = False) -> None:
    """A dialer: the pedestal, the screen behind and the desk, with
    ``dial`` on the desk; the brass plate on the front holds the press
    button the game draws."""
    w, h = DIALER_W, DIALER_H

    def panel(points, colour):
        c.put(c.mask(lambda p: p.poly(points)), colour)

    def rect(x0, y0, x1, y1, colour):
        c.put(c.mask(box(x0, y0, x1, y1)), colour)

    def line(points, width, colour):
        c.put(c.mask(lambda p: p.line(points, width)), colour)

    # Orthographic pedestal, with a narrower neck and broad stepped foot.
    panel([(9, 30), (55, 30), (51, 48), (54, 51), (10, 51), (13, 48)], DIAL_EDGE)
    panel([(10.3, 31), (53.7, 31), (49.8, 48), (52, 50),
           (12, 50), (14.2, 48)], DIAL_BRONZE)
    panel([(17, 34), (47, 34), (45, 49), (19, 49)], DIAL_SHADE)
    panel([(19, 35), (45, 35), (43.8, 48.5), (20.2, 48.5)], DIAL_CASE)
    for side in (-1, 1):
        x = 32 + side * 15.6
        line([(x + side * 1.2, 34.8), (x - side * 0.6, 46.8)], 0.65, DIAL_GOLD)
        for j in range(3):
            y = 39 + 2.6 * j
            line([(x - 1.25, y), (x + 1.25, y)], 0.75, DIAL_EDGE)
    # The floor and outer width are unchanged.
    panel([(10, 49.4), (54, 49.4), (59, 52), (59, h), (5, h), (5, 52)], DIAL_EDGE)
    panel([(10.8, 50.2), (53.2, 50.2), (56.9, 52), (7.1, 52)], DIAL_GOLD)
    rect(6.1, 52.2, 57.9, h - 0.9, DIAL_SHADE)
    rect(7, 52.4, 57, 53.3, DIAL_BRONZE)
    for x in (10, 54):
        rect(x - 1.3, 54.1, x + 1.3, 55, DIAL_EDGE)

    if damage:
        # The left bracket folds. The freight selector stays on the right rail.
        drop = 14 * damage
        cable = [(32, 41), (45, 44), (56, 39), (57, 27), (48, 24)]
        line(cable, 3.2, DIAL_EDGE)
        line(cable, 1.1, CYAN if lit else (179, 97, 43))
        panel([(9, 29), (21, 28), (14, 36), (20, 44), (11, 42), (4, 35)], DIAL_EDGE)
        line([(12, 31), (7, 35), (16, 43)], 2.4, DIAL_BRONZE)
        for points, tint in [
            ([(3, 9 + drop), (29, 6 + drop), (21, 16 + drop), (6, 18 + drop)], DIAL_EDGE),
            ([(5, 10 + drop), (26, 8 + drop), (20, 14 + drop), (7, 16 + drop)], SCREEN),
            ([(3, 16 + drop), (25, 12 + drop), (32, 30 + drop), (8, 27 + drop)], DIAL_EDGE),
            ([(4, 17 + drop), (24, 13 + drop), (29, 28 + drop), (9, 26 + drop)], DIAL_BRONZE),
            ([(28, 11), (57, 15), (54, 34), (32, 33), (37, 27), (31, 24), (34, 19)], DIAL_EDGE),
            ([(31, 13), (55, 16), (52, 32), (34, 31), (39, 27), (33, 24), (36, 19)], DIAL_BRONZE),
        ]:
            panel(points, tint)
        line([(17, 9 + drop), (14, 12 + drop), (19, 14 + drop)], 0.9, DIAL_GOLD)
        line([(10, 24 + drop), (22, 15 + drop), (27, 26 + drop)], 2, DIAL_GOLD)
        for i in range(4):
            x = 11 + i * 4
            line([(x, 24 + drop), (x + 1, 26 + drop)], 2.3, DIAL_CASE)
        line([(32, 14), (48, 28), (37, 28)], 2.5, DIAL_GOLD)
        line([(35, 13), (51, 20), (53, 16)], 0.9, DIAL_SHADE)
        rect(41, 19, 51, 27, DIAL_EDGE)
        rect(42, 20, 50, 26, SCREEN)
        line([(43, 25), (46, 21), (49, 25), (43, 25)], 1, CYAN if lit else (239, 159, 55))
        for x, y in [(2, 53), (13, 48), (58, 54)]:
            panel([(x, y), (x + 2, y - 4), (x + 5, y - 1)], DIAL_GOLD)
        if damage < 1:
            for i in range(7):
                angle = 3.4 + i * 0.42
                dx, dy = math.cos(angle), math.sin(angle)
                reach = (14 + (i % 3) * 4) * damage
                line([(30 + dx * reach, 21 + dy * reach),
                      (30 + dx * (reach + 4), 21 + dy * (reach + 4))], 1.2, (255, 217, 123))
    else:
        # Monitor attached to a sturdy stem. A small gate-status pictogram
        # matches the hardware variant; the other marks are status segments.
        rect(28, 9.8, 36, 15.0, DIAL_EDGE)
        rect(30, 10.8, 34, 14.7, DIAL_BRONZE)
        panel([(17, 0.8), (47, 0.8), (49, 2.6), (49, 11.4),
               (47.2, 13), (16.8, 13), (15, 11.4), (15, 2.6)], DIAL_EDGE)
        panel([(17.5, 1.6), (46.5, 1.6), (48, 3), (48, 11),
               (46.5, 12.1), (17.5, 12.1), (16, 11), (16, 3)], DIAL_BRONZE)
        rect(18, 2.8, 46, 10.7, DIAL_EDGE)
        rect(19, 3.4, 45, 10, SCREEN)
        if dial is _triangle_dial:
            line([(23.5, 4.4), (27.5, 9.0), (19.8, 9.0), (23.5, 4.4)], 0.7, CYAN)
        else:
            c.put(c.mask(lambda p: p.ring(23.5, 6.7, 2.6, 0.7)), CYAN)
        for j, length in enumerate((12, 9, 6)):
            rect(29, 4.3 + j * 1.65, 29 + length, 5.0 + j * 1.65, (113, 220, 226))
        rect(42.2, 4.2, 43.7, 5.2, CYAN)
        rect(42.2, 7.9, 43.7, 8.9, (66, 128, 135))
        line([(19.3, 3.7), (44.5, 3.7)], 0.4, (79, 125, 134))

        # Sloped control surface: only the physically sloped desk and dial
        # are foreshortened. All cabinet features are straight-on.
        panel([(7, 12.7), (57, 12.7), (59, 15), (57, 31.8),
               (55, 34), (9, 34), (7, 31.8), (5, 15)], DIAL_EDGE)
        panel([(7.7, 13.6), (56.3, 13.6), (57.8, 15.3),
               (55.9, 31.1), (8.1, 31.1), (6.2, 15.3)], DIAL_BRONZE)
        panel([(8.3, 14.6), (55.7, 14.6), (54.4, 30.3), (9.6, 30.3)], DIAL_CASE)
        line([(7.8, 14.0), (56.2, 14.0)], 0.6, DIAL_GOLD)
        for x in (10.4, 53.6):
            c.put(c.mask(lambda p: p.ellipse(x, 17.2, 1.1)), DIAL_EDGE)
            c.put(c.mask(lambda p: p.ellipse(x, 17.0, 0.65)), DIAL_GOLD)
            line([(x - 0.45, 17), (x + 0.45, 17)], 0.35, DIAL_SHADE)
            # Paired hardware lamps, outside the dial surface.
            rect(x - 1.0, 24, x + 1.0, 27.8, DIAL_EDGE)
            rect(x - 0.55, 24.5, x + 0.55, 25.7, (117, 225, 225))
            rect(x - 0.55, 26.2, x + 0.55, 27.3, (173, 115, 55))
        rect(9, 31.5, 55, 33, DIAL_SHADE)
        dial(c, w * 0.5)
    # Leave the original front button's mounting area clear for the game.
    rect(23, 37, 41, h - 9, DIAL_EDGE)
    rect(23.7, 37.7, 40.3, h - 9.7, DIAL_GOLD)
    rect(24.4, 38.4, 39.6, h - 10.4, DIAL_BRONZE)
    rect(25, 39, 39, h - 11, DIAL_SHADE)
    for x in (24.8, 39.2):
        c.put(c.mask(lambda p: p.ellipse(x, 38.7, 0.4)), DIAL_EDGE)


def _dialer(c: Canvas) -> None:
    _dialer_console(c, _round_dial)


def _dialer_triangle(c: Canvas) -> None:
    _dialer_console(c, _triangle_dial)


DIALER_W, DIALER_H = 64, 56


def _power_cabinet(c: Canvas) -> None:
    w, h = CABINET_W, CABINET_H
    face = (170, 181, 190)
    bevel = (212, 219, 222)
    # Orthographic industrial switchgear. Keep the envelope, floor and
    # conduit attachment in their existing positions.
    c.put(c.mask(box(3, 9, w-13, h)), INK)
    c.put(c.mask(box(4.5, 10.5, w-14.5, h-1)), STEEL)
    c.put(c.mask(box(1, 6, w-11, 11)), INK)
    c.put(c.mask(box(2, 7, w-12, 9)), STEEL_LIGHT)
    # Upper door and recessed cooling louvers.
    c.put(c.mask(box(6, 12, w-16, 81)), STEEL_DARK)
    c.put(c.mask(box(7, 13, w-17, 80)), face)
    c.put(c.mask(box(7,13,w-17,14.5)),bevel)
    c.put(c.mask(box(10,16,44,30)),STEEL)
    c.put(c.mask(lambda p: [p.rect(11,17.5+3*i,43,19.5+3*i) for i in range(4)]),INK)
    c.put(c.mask(lambda p: [p.rect(11,19.5+3*i,43,20.2+3*i) for i in range(4)]),STEEL_LIGHT)
    # Analog power gauge, with real ticks and a red warning sector.
    cx,cy,r=24,44,11.5
    c.put(c.mask(lambda p: p.ellipse(cx,cy,r)),INK)
    c.put(c.mask(lambda p: p.ellipse(cx,cy,r-1.3)),BRASS)
    c.put(c.mask(lambda p: p.ellipse(cx,cy,r-2.5)),CREAM)
    def radial(a,dist):
        return cx+math.cos(math.radians(a))*dist,cy+math.sin(math.radians(a))*dist
    ticks=[225,252,279,306,333]
    c.put(c.mask(lambda p: [p.line([radial(a,6.4),radial(a,8.1)],0.75) for a in ticks]),INK)
    c.put(c.mask(lambda p: p.line([radial(a,7.5) for a in range(309,337,3)],1.2)),RED)
    c.put(c.mask(lambda p: (p.line([(cx,cy),radial(316,7.0)],1.1),p.ellipse(cx,cy,1.5))),INK)
    lettering(c,'LOAD',cx,cy+3.1,2.2,STEEL_DARK)
    # Recessed indicator lamps, green run and amber load.
    for y,color in ((39,GREEN),(49,AMBER)):
        c.put(c.mask(lambda p: p.ellipse(41,y,3.3)),STEEL_DARK)
        c.put(c.mask(lambda p: p.ellipse(41,y,2.2)),color)
        c.put(c.mask(lambda p: p.ellipse(40.3,y-0.7,0.8)),CREAM)
    # Breaker lever and triangular electrical hazard plate.
    c.put(c.mask(box(9,58,25,73)),STEEL_DARK)
    c.put(c.mask(box(11,59.5,23,71.5)),STEEL)
    c.put(c.mask(lambda p: (p.ellipse(17,67,3.3),p.line([(17,67),(25,59)],2.7))),INK)
    c.put(c.mask(lambda p: p.ellipse(25,59,3.0)),RED)
    c.put(c.mask(lambda p: p.ellipse(24.3,58.3,0.9)),(255,151,125))
    c.put(c.mask(lambda p: p.poly([(37,57),(45,71),(29,71)])),INK)
    c.put(c.mask(lambda p: p.poly([(37,59),(43,70),(31,70)])),HAZARD)
    c.put(c.mask(lambda p: p.poly([(37,61),(34,66),(37,66),(36,69),(40,64),(37,64),(39,61)])),INK)
    # Door screws and a separate nameplate above the striped kick panel.
    c.put(c.mask(lambda p: [p.ellipse(x,y,1.0) for x,y in ((9,15),(45,15),(9,77),(45,77))]),INK)
    c.put(c.mask(box(14,74,40,79)),STEEL_DARK)
    lettering(c,'POWER',27,74.7,3.7,CREAM)
    band=c.mask(box(5,h-14,w-15,h-4))
    stripes=c.mask(lambda p: [p.poly([(4+8*i,h-4),(8+8*i,h-4),(14+8*i,h-14),(10+8*i,h-14)]) for i in range(-1,7)])
    c.put(band,INK)
    c.put(band*stripes,HAZARD)
    c.put(c.mask(box(4,h-3,w-14,h-1)),STEEL_DARK)
    # The power conduit remains attached to the original side of the cabinet.
    conduit=[(w-14,30),(w-7,30),(w-4,33),(w-4,h)]
    c.put(c.mask(lambda p: p.line(conduit,6.0)),INK)
    c.put(c.mask(lambda p: p.line(conduit,4.0)),BRASS_DARK)
    c.put(c.mask(lambda p: p.line([(w-14,29),(w-7,29),(w-5,33),(w-5,h)],1.1)),BRASS)
    c.put(c.mask(box(w-16,26,w-11,34)),STEEL_DARK)
    c.put(c.mask(box(w-15,27,w-12,33)),BRASS)
    c.put(c.mask(lambda p: [p.rect(w-7,y,w-1,y+1.5) for y in (43,72)]),STEEL_DARK)


CABINET_W, CABINET_H = 64, 96


def _traffic_board(c: Canvas) -> None:
    w, h = BOARD_W, BOARD_H
    # Two hangers and the board.
    c.put(c.mask(lambda p: [p.line([(x, 0), (x, 10)], 1.4) for x in (24, w - 24)]), STEEL_DARK)
    c.put(c.mask(box(0, 8, w, h)), INK)
    c.put(c.mask(box(2, 10, w - 2, h - 2)), (28, 26, 30))
    lettering(c, "GATES", w / 2, 14, 8, AMBER)
    rng = c.rand("board lamps")
    placements = []
    for row, address in enumerate(BOARD_ADDRESSES):
        y = 30 + row * 12
        # A row: the address in glyphs, and its lamp.
        for i, glyph in enumerate(spell(address)):
            placements.append(Placement(glyph, ((12 + 6.5 * i) * c.k, (y + 2.5) * c.k), 5.0 * c.k))
    letters = glyphs_mask(placements, (c.W, c.H))
    c.put(c.soften(letters, 0.6), AMBER, 0.3)
    c.put(letters, AMBER)
    for row in range(len(BOARD_ADDRESSES)):
        y = 30 + row * 12
        lamp = RED if row == 3 else (GREEN if rng.random() < 0.7 else AMBER)
        c.put(c.mask(lambda p: p.ellipse(w - 14, y + 2.5, 3)), lamp)
        c.put(c.mask(lambda p: p.ellipse(w - 15, y + 1.5, 1.0)), CREAM, 0.7)


BOARD_W, BOARD_H = 160, 96
#: The rows of the board: the public network's busiest addresses.
BOARD_ADDRESSES = ("TANGENT", "GENESIS", "SAILING", "CITADEL", "SILENT")


def _transit_bags(c: Canvas) -> None:
    w, h = BAGS_W, BAGS_H
    paper=(208,178,125)
    fold=(161,131,88)
    # Wall plate, enamel dispenser and its bottom mounting bracket.
    c.put(c.mask(box(w/2-2.5,h-12,w/2+2.5,h)),STEEL_DARK)
    c.put(c.mask(box(w/2-1,h-11,w/2+1,h-2)),STEEL)
    c.put(c.mask(lambda p: p.poly([(2,7),(5,4),(w-5,4),(w-2,7),(w-2,h-10),(2,h-10)])),INK)
    c.put(c.mask(lambda p: p.poly([(3.3,7.5),(5.4,5.4),(w-5.4,5.4),(w-3.3,7.5),(w-3.3,h-11.4),(3.3,h-11.4)])),(219,226,222))
    c.put(c.mask(box(4.5,7,w-4.5,12)),STEEL_DARK)
    lettering(c,'BAGS',w/2,7.8,3.1,CREAM)
    # Organic traveller (sick face) and mechanical traveller (crossed gear).
    ox,oy=10,19.2
    c.put(c.mask(lambda p: p.ellipse(ox,oy,5.0)),(49,105,75))
    c.put(c.mask(lambda p: p.ellipse(ox,oy,4.1)),GREEN)
    c.put(c.mask(lambda p: [p.line([(ox+dx-0.8,oy-1.2),(ox+dx+0.6,oy-0.6)],0.7) for dx in (-1.6,1.6)]),INK)
    c.put(c.mask(lambda p: p.line([(ox-2,oy+2),(ox-1,oy+1.3),(ox,oy+2),(ox+1,oy+1.3),(ox+2,oy+2)],0.7)),INK)
    gx,gy=22,19.2
    gear=[]
    for i in range(32):
        a=i*math.tau/32
        r=5.0 if i%4 in (1,2) else 4.0
        gear.append((gx+math.cos(a)*r,gy+math.sin(a)*r))
    c.put(c.mask(lambda p: p.poly(gear)),STEEL_DARK)
    c.put(c.mask(lambda p: p.ellipse(gx,gy,1.8)),STEEL_LIGHT)
    c.put(c.mask(lambda p: p.line([(gx-4.7,gy+4.7),(gx+4.7,gy-4.7)],1.6)),RED)
    # A wide dispensing slot with folded paper bags. Their loose flap is
    # visible and one bag projects below the slot, ready to be pulled out.
    c.put(c.mask(box(5,h-22,w-5,h-13)),STEEL_DARK)
    c.put(c.mask(box(6,h-21,w-6,h-14)),INK)
    for i in range(3):
        x=7+i*5.3
        c.put(c.mask(lambda p: p.poly([(x,h-22),(x+7,h-22),(x+7,h-15),(x+5.5,h-14),(x+1,h-15)])),fold)
        c.put(c.mask(box(x+0.8,h-21,x+6.2,h-16)),paper)
    c.put(c.mask(lambda p: p.poly([(12,h-20),(23,h-20),(22,h-9),(20,h-7),(14,h-7),(12,h-10)])),fold)
    c.put(c.mask(lambda p: p.poly([(13,h-19),(22,h-19),(21,h-10),(20,h-8),(14,h-8),(13,h-10)])),paper)
    c.put(c.mask(lambda p: p.line([(14,h-10),(14,h-16),(16,h-18)],0.9)),fold)
    c.put(c.mask(lambda p: p.line([(20,h-10),(20,h-16)],0.8)),fold)
    c.put(c.mask(lambda p: p.ellipse(17,h-13.5,1.1)),(79,132,94))
    c.put(c.mask(lambda p: [p.ellipse(x,8,0.7) for x in (5,27)]),STEEL_LIGHT)


BAGS_W, BAGS_H = 32, 48


PROPS: Dict[str, Tuple[float, float, Callable[[Canvas], None], List[str]]] = {
    # name: (width, height, draw, tags)
    "gate_dialer": (DIALER_W, DIALER_H, _dialer, ["prop", "gate", "terminal"]),
    "gate_dialer_triangle": (DIALER_W, DIALER_H, _dialer_triangle, ["prop", "gate", "terminal"]),
    "gate_power_cabinet": (CABINET_W, CABINET_H, _power_cabinet, ["prop", "gate", "machinery"]),
    "gate_traffic_board": (BOARD_W, BOARD_H, _traffic_board, ["prop", "gate", "sign"]),
    "gate_transit_bags": (BAGS_W, BAGS_H, _transit_bags, ["prop", "gate"]),
}


def _frame_size(name: str) -> Tuple[int, int]:
    w, h, _, _ = PROPS[name]
    return (int(w * PX), int(h * PX))


def _draw(name: str) -> Image.Image:
    w, h, draw, _ = PROPS[name]
    c = Canvas(name, w, h, origin=(0.0, 0.0), ppu=PX)
    draw(c)
    return c.image()


def _renderer(name: str):
    def render_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
        if name == "gate_dialer_triangle" and anim in {"impact", "damaged", "freight"}:
            c = Canvas(name, DIALER_W, DIALER_H, origin=(0.0, 0.0), ppu=PX)
            crush = (0.28, 0.65, 0.95, 0.82, 1.0)[frame_idx] if anim == "impact" else 1.0
            _dialer_console(c, _triangle_dial, crush, anim == "freight")
            return c.image()
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        return _draw(name)

    def frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
        del anim, frame_idx, nframes
        fw, fh = _frame_size(name)
        return {"anchors": {"foot": {"x": fw / 2, "y": float(fh)}}, "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

    def render(out_dir: str | Path, **opts) -> List[Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=name,
            rows=[("idle", 1, 400)] + (
                [("impact", 5, 75), ("damaged", 1, 400), ("freight", 1, 400)]
                if name == "gate_dialer_triangle" else []),
            render_fn=render_frame,
            out_dir=out_dir,
            frame_size=_frame_size(name),
            frame_meta_fn=frame_meta,
            auto_crop=False,
            actor_metadata=_actor(name),
        )
        return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

    return render


def _actor(name: str) -> dict:
    tags = PROPS[name][3]
    return {
        "actor": {"character_id": f"prop_{name}", "display_name": name.replace("_", " ").title()},
        "body": {"body_plan": "Prop", "body_kind": "Scenery", "mass_class": "Heavy", "locomotion_hint": "Static", "traits": tags},
        "brain": {"default_preset": "stand_still"},
        "actions": {"default_preset": "peaceful"},
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
        "tags": tags,
    }


TARGETS = {name: {"render": _renderer(name), "actor_metadata": _actor(name)} for name in PROPS}

__all__ = ["PROPS", "PX", "TARGETS"]


def source_frame(target, row, index, density=1):
    """Expose canonical network fittings to offline scenery previews."""
    if row != 'idle' or index != 0 or density not in (1, 2, 3):
        raise ValueError('Expected a static gate fitting')
    return _draw(target), _frame_size(target)
