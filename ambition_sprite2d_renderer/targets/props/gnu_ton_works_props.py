"""The rest of GNU-ton's gravity works (the Science dimension): a thing in
each hall that says what the hall is about.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/gnu_ton_gravity/make_specs.py`:

- `hall_cradle` (`gnu_ton_conservation_hall`: vault y 48, floor y 896, the
  west bay x 96..352): a Newton's cradle the height of the hall, hung from
  the vault. The end balls swing and transfer momentum. What goes in comes out.
- `hall_lectern` (the hall's east floor, x 1568 on, y 896): a lectern with
  the PRINCIPIA open on it, and a quill.
- `gallery_chandelier_hung`, `gallery_chandelier_stood`
  (`gnu_ton_inversion_gallery`: its thick vault's underside y 160, floor y
  896, x 400..560 between its lever and its chasm): one chandelier hung from
  the ceiling and its twin standing on the floor, so whichever way the
  gallery is turned, it is right.

Animations: ``idle``. The cradle has a momentum-transfer loop.
The other props have one frame. No drop shadows.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict

from ...authoring.sheet_build import build_sheet
from ._district_props import Piece, draw, frame_size, targets
from ._town_kit import Canvas, box, mix, scale
from .orbital_station import AMBER, HULL, HULL_LIGHT, INK, STEEL, STEEL_DARK, STEEL_LIGHT

HALL_VAULT, HALL_FLOOR = 48, 896
CRADLE = (180, 340)
LECTERN_X = 1720
GALLERY_CEILING, GALLERY_FLOOR = 160, 896
CHANDELIER_X = 480
PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}

BRASS = (204, 164, 82)
BRASS_DARK = (150, 112, 50)
BRASS_LIGHT = (250, 220, 150)
WOOD = (122, 80, 50)
WOOD_DARK = (84, 54, 34)
PAPER = (240, 230, 204)
CANDLE = (246, 238, 214)
FLAME = (255, 196, 90)


# Keep the original logical frame. Centre the five balls in that frame
# so both end balls can swing without clipping.
CRADLE_ROWS = [("idle", 20, 130)]
CRADLE_CX = (CRADLE[0] - 140 + CRADLE[1] + 40) / 2
CRADLE_BAR_Y = HALL_VAULT + 120
CRADLE_PIVOT_Y = CRADLE_BAR_Y + 9
CRADLE_RADIUS = 20.0
CRADLE_LENGTH = 411.0
CRADLE_ANGLE = math.asin(62.0 / CRADLE_LENGTH)
CRADLE_MOTION_FRAME = (CRADLE[0] - 140, CRADLE_PIVOT_Y - 4,
                       CRADLE[1] + 40, CRADLE_PIVOT_Y + CRADLE_LENGTH + 26)


def _cradle_pose(phase):
    """Return the five pivot positions and ball centres for one phase."""
    # At each impact, the incoming ball stops at contact and the opposite
    # end starts its outward swing. The three middle balls stay at rest.
    wave = math.cos(math.tau * (phase % 1.0))
    for i in range(5):
        x = CRADLE_CX + (i - 2) * 2 * CRADLE_RADIUS
        a = -CRADLE_ANGLE * max(0.0, wave) if i == 0 else (
            CRADLE_ANGLE * max(0.0, -wave) if i == 4 else 0.0)
        bx = x + CRADLE_LENGTH * math.sin(a)
        by = CRADLE_PIVOT_Y + CRADLE_LENGTH * math.cos(a)
        yield x, bx, by, a


def _cradle_mount(c):
    """Draw the fixed ceiling mounts, beam and cable attachment eyes."""
    cx, y = CRADLE_CX, CRADLE_BAR_Y
    for x in (cx - 101, cx + 101):
        # Flush ceiling plates and double-flanged suspension rods.
        c.put(c.mask(box(x - 13, HALL_VAULT, x + 13, HALL_VAULT + 8)), INK)
        c.put(c.mask(box(x - 10, HALL_VAULT, x + 10, HALL_VAULT + 5)), STEEL_LIGHT)
        c.put(c.mask(box(x - 5, HALL_VAULT + 8, x + 5, y - 7)), STEEL_DARK)
        c.put(c.mask(box(x - 3, HALL_VAULT + 8, x + 2, y - 7)), STEEL)
        c.put(c.mask(box(x - 2, HALL_VAULT + 8, x - 0.5, y - 7)), STEEL_LIGHT)
        for yy in (HALL_VAULT + 14, y - 19):
            c.put(c.mask(box(x - 7, yy, x + 7, yy + 6)), INK)
            c.put(c.mask(box(x - 5, yy + 1, x + 5, yy + 3)), BRASS)
    # A flat, rounded rectangular crossbar with inset brass trim.
    ends = [(cx - 119, y - 8), (cx - 113, y - 13), (cx + 113, y - 13),
            (cx + 119, y - 8), (cx + 119, y + 4), (cx + 113, y + 9),
            (cx - 113, y + 9), (cx - 119, y + 4)]
    c.put(c.mask(lambda p: p.poly(ends)), INK)
    c.put(c.mask(box(cx - 115, y - 8, cx + 115, y + 4)), STEEL)
    c.put(c.mask(box(cx - 113, y - 7, cx + 113, y - 4)), STEEL_LIGHT)
    c.put(c.mask(box(cx - 105, y - 2, cx + 105, y + 2)), BRASS_DARK)
    c.put(c.mask(box(cx - 105, y - 2, cx + 105, y - 0.5)), BRASS_LIGHT)
    for x in (cx - 110, cx + 110):
        c.put(c.mask(lambda p: p.ellipse(x, y, 2.5)), BRASS_LIGHT)
    eyes = [x + dx for x, _, _, _ in _cradle_pose(0) for dx in (-8, 8)]
    c.put(c.mask(lambda p: [p.ellipse(x, y + 7, 3.4, 4) for x in eyes]), INK)
    c.put(c.mask(lambda p: [p.ellipse(x, y + 7, 1.9, 2.4) for x in eyes]), BRASS)


def _cradle_pendulums(c, phase, indices):
    """Draw the selected pendulums. Keep the light direction fixed."""
    r = CRADLE_RADIUS
    poses = [pose for i, pose in enumerate(_cradle_pose(phase)) if i in indices]
    cords = []
    fittings = []
    for x, bx, by, a in poses:
        # Both cables meet a fitting on the sphere. This fitting follows
        # the pendulum axis as it swings.
        tx = bx - (r + 2) * math.sin(a)
        ty = by - (r + 2) * math.cos(a)
        cords.extend([[(x + dx, CRADLE_PIVOT_Y), (tx, ty)] for dx in (-8, 8)])
        fittings.append((tx, ty))
    c.put(c.mask(lambda p: [p.line(pts, 2.2) for pts in cords]), INK)
    c.put(c.mask(lambda p: [p.line(pts, 1.1) for pts in cords]), STEEL_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, y, 3.6, 4.0) for x, y in fittings]), INK)
    c.put(c.mask(lambda p: [p.ellipse(x - 0.5, y - 0.5, 2.0, 2.5) for x, y in fittings]), BRASS)
    # Smooth silver disks. Clip the large reflections to the actual circles,
    # so neither the reflected light nor the dark rim changes the silhouette.
    centers = [(bx, by) for _, bx, by, _ in poses]
    c.put(c.mask(lambda p: [p.ellipse(x, y, r) for x, y in centers]), INK)
    metal = c.mask(lambda p: [p.ellipse(x, y, r - 1.2) for x, y in centers])
    c.put(metal, (91, 110, 133))
    c.put(metal * c.mask(lambda p: [p.ellipse(x - 4, y - 6, 18, 16) for x, y in centers]), (155, 176, 196))
    c.put(metal * c.mask(lambda p: [p.ellipse(x - 5, y - 8, 14, 10) for x, y in centers]), (211, 225, 236))
    c.put(metal * c.mask(lambda p: [p.ellipse(x - 8, y - 9, 7, 3.5) for x, y in centers]), (249, 252, 255))
    c.put(metal * c.mask(lambda p: [p.ellipse(x + 5, y + 13, 11, 4) for x, y in centers]), (129, 151, 174), 0.8)


def _cradle_fixed(c, k):
    _cradle_mount(c)
    _cradle_pendulums(c, 0.0, (1, 2, 3))


def cradle(c, k):
    """Draw the complete cradle for static room previews."""
    _cradle_mount(c)
    _cradle_pendulums(c, 0.0, range(5))


def _cradle_motion(phase, px):
    x0, y0, x1, y1 = CRADLE_MOTION_FRAME
    c = Canvas("hall_cradle_ends", x1 - x0, y1 - y0,
               origin=(x0, y0), ppu=px)
    _cradle_pendulums(c, phase, (0, 4))
    return c.image()


def _publish_cradle(out_dir, **opts):
    """Render the fixed assembly once and animate the two end pendulums."""
    del opts
    name = "hall_cradle"
    piece = PIECES[name]
    fw, fh = frame_size(piece)
    x0, y0, _, _ = piece.frame
    mx, my, _, _ = CRADLE_MOTION_FRAME
    offset = (round((mx - x0) * piece.px), round((my - y0) * piece.px))
    static = draw(name, Piece(piece.frame, _cradle_fixed, px=piece.px), PAL)

    def render_frame(anim, i, n):
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        frame = static.copy()
        frame.alpha_composite(_cradle_motion(i / n, piece.px), offset)
        return frame

    def frame_meta(anim, i, n):
        return {"anchors": {"foot": {"x": fw / 2, "y": float(fh)}},
                "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

    outputs = build_sheet(target=name, rows=CRADLE_ROWS, render_fn=render_frame,
                          out_dir=Path(out_dir), frame_size=(fw, fh),
                          frame_meta_fn=frame_meta, auto_crop=False,
                          actor_metadata=TARGETS[name]["actor_metadata"])
    return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet",
                                     "yaml", "ron", "actor", "preview")]


def lectern(c, k):
    x, f = LECTERN_X, HALL_FLOOR
    c.put(c.mask(lambda p: p.poly([(x - 30, f), (x + 30, f), (x + 18, f - 8), (x - 18, f - 8)])), WOOD_DARK)
    c.put(c.mask(box(x - 7, f - 96, x + 7, f - 8)), WOOD)
    c.put(c.mask(box(x + 3, f - 96, x + 7, f - 8)), WOOD_DARK)
    top = [(x - 44, f - 112), (x + 44, f - 126), (x + 44, f - 114), (x - 44, f - 100)]
    c.put(c.mask(lambda p: p.poly(top)), WOOD)
    # The book, open: two pages, lines of writing, a diagram of an orbit.
    left = [(x - 40, f - 114), (x - 2, f - 122), (x - 2, f - 140), (x - 40, f - 130)]
    right = [(x + 2, f - 122), (x + 40, f - 130), (x + 40, f - 146), (x + 2, f - 140)]
    c.put(c.mask(lambda p: (p.poly(left), p.poly(right))), PAPER)
    c.put(c.mask(lambda p: [p.line([(x - 36, f - 128 + d * 0.2 - d), (x - 6, f - 135 + d * 0.2 - d)], 0.8) for d in (0, -4, -8)]), INK, 0.6)
    c.put(c.mask(lambda p: p.ring(x + 21, f - 134, 6, 0.9)), INK, 0.7)
    c.put(c.mask(lambda p: p.ellipse(x + 21, f - 134, 1.6)), AMBER)
    # The quill, in its pot.
    c.put(c.mask(box(x + 26, f - 126, x + 34, f - 118)), INK)
    c.put(c.mask(lambda p: p.poly([(x + 30, f - 124), (x + 46, f - 168), (x + 40, f - 166), (x + 29, f - 126)])), PAPER)


def chandelier(c, x, anchor, hanging):
    """Five-candle brass fixture, mirrored about the gallery's two mounts.

    All decorative geometry lives in the same local, gravity-relative view.
    """
    s = 1 if hanging else -1
    bronze = (105, 76, 46)
    wax_shade = (203, 184, 143)

    def pt(u, v):
        return x + u, anchor + s * v

    def rect(p, u0, v0, u1, v1):
        p.rect(*pt(u0, v0), *pt(u1, v1))

    def oval(p, u, v, rx, ry):
        p.ellipse(*pt(u, v), rx, ry)

    def path(p, points, width):
        p.line([pt(u, v) for u, v in points], width)

    def polygon(p, points):
        p.poly([pt(u, v) for u, v in points])

    # Ceiling rose, articulated suspension links, and turned central spindle.
    c.put(c.mask(lambda p: (rect(p, -15, 0, 15, 4), oval(p, 0, 4, 11, 4))), bronze)
    c.put(c.mask(lambda p: (rect(p, -12, 0, 12, 2), oval(p, 0, 4, 8, 2))), BRASS_LIGHT)
    c.put(c.mask(lambda p: [oval(p, 0, v, 3.6, 5) for v in (12, 20, 28)]), bronze)
    c.put(c.mask(lambda p: [oval(p, 0, v, 1.6, 3) for v in (12, 20, 28)]), BRASS)
    # Fork the lower support around the central candle, leaving air above
    # its flame. The collar joins both arms below the wick.
    c.put(c.mask(lambda p: polygon(p, [(-4, 31), (4, 31), (6, 36), (0, 40), (-6, 36)])), bronze)
    c.put(c.mask(lambda p: polygon(p, [(-2, 33), (2, 33), (3.5, 36), (0, 38), (-3.5, 36)])), BRASS)
    supports = [[(side*u, v) for u,v in [(0,36),(8,41),(10,49),(10,59),(7,68),(0,75)]] for side in (-1,1)]
    c.put(c.mask(lambda p: [path(p, a, 4.2) for a in supports]), bronze)
    c.put(c.mask(lambda p: [path(p, a, 2.0) for a in supports]), BRASS)

    # Curled brass arms. Draw the same set with an inset highlight rather
    # than drawing unrelated front and side faces.
    arms = []
    for side in (-1, 1):
        arms.append([(side*u, v) for u, v in [(0, 76), (12, 80), (26, 83), (38, 80), (45, 72), (45, 62), (41, 56)]])
        arms.append([(side*u, v) for u, v in [(2, 69), (10, 73), (19, 73), (24, 69), (23, 62), (19, 59)]])
    c.put(c.mask(lambda p: [path(p, a, 5.5) for a in arms]), bronze)
    c.put(c.mask(lambda p: [path(p, a, 3.0) for a in arms]), BRASS)
    c.put(c.mask(lambda p: [path(p, [(u, v-1) for u,v in a], 1.0) for a in arms]), BRASS_LIGHT)
    c.put(c.mask(lambda p: (oval(p, 0, 78, 9, 5), oval(p, 0, 88, 4, 5))), bronze)
    c.put(c.mask(lambda p: (oval(p, 0, 76.5, 6.5, 2.4), oval(p, 0, 87, 2.1, 3))), BRASS_LIGHT)

    # The two outer cups, the two inner cups, and the lower central candle.
    cups = [(-41, 56), (-19, 59), (0, 70), (19, 59), (41, 56)]
    c.put(c.mask(lambda p: [polygon(p, [(u-7, v-1), (u+7, v-1), (u+4, v+4), (u+2, v+6), (u-2, v+6), (u-4, v+4)]) for u,v in cups]), bronze)
    c.put(c.mask(lambda p: [rect(p, u-6, v-1, u+6, v+1) for u,v in cups]), BRASS_LIGHT)
    c.put(c.mask(lambda p: [rect(p, u-3.8, v-16, u+3.8, v-1) for u,v in cups]), wax_shade)
    c.put(c.mask(lambda p: [rect(p, u-2.8, v-16, u+2.7, v-2) for u,v in cups]), CANDLE)
    c.put(c.mask(lambda p: [polygon(p, [(u-3.8, v-14), (u-2, v-17), (u, v-15), (u+2, v-17), (u+3.8, v-15), (u+3.8, v-12), (u+1, v-11), (u-1, v-14)]) for u,v in cups]), PAPER)
    c.put(c.mask(lambda p: [path(p, [(u, v-17), (u, v-20)], 1.1) for u,v in cups]), bronze)
    # A flame's tapered silhouette and pale inner core remain readable at
    # gameplay scale, without baking a diffuse lighting halo into the prop.
    c.put(c.mask(lambda p: [polygon(p, [(u, v-29), (u+2, v-25), (u+3.8, v-22), (u+3, v-19), (u, v-18), (u-3, v-19), (u-3.8, v-22), (u-2, v-25)]) for u,v in cups]), FLAME)
    c.put(c.mask(lambda p: [oval(p, u, v-21, 1.8, 2.6) for u,v in cups]), (255, 241, 164))


def hung(c, k):
    chandelier(c, CHANDELIER_X, GALLERY_CEILING, True)


def stood(c, k):
    chandelier(c, CHANDELIER_X, GALLERY_FLOOR, False)


PIECES: Dict[str, Piece] = {
    "hall_cradle": Piece((CRADLE[0] - 140, HALL_VAULT, CRADLE[1] + 40, HALL_VAULT + 620), cradle),
    "hall_lectern": Piece((LECTERN_X - 56, HALL_FLOOR - 180, LECTERN_X + 56, HALL_FLOOR), lectern),
    "gallery_chandelier_hung": Piece((CHANDELIER_X - 56, GALLERY_CEILING, CHANDELIER_X + 56, GALLERY_CEILING + 100), hung),
    "gallery_chandelier_stood": Piece((CHANDELIER_X - 56, GALLERY_FLOOR - 100, CHANDELIER_X + 56, GALLERY_FLOOR), stood),
}

TARGETS = targets(PIECES, PAL)
TARGETS["hall_cradle"].update(render=_publish_cradle, rows=CRADLE_ROWS)

__all__ = ["PIECES", "TARGETS"]
