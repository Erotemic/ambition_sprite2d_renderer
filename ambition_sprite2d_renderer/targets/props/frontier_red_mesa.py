"""Draw Red Mesa: the rock behind its mine and its rail tunnel, and the rails
on the tunnel's floor.

Each piece is in its own coordinates, its top left at (0, 0). The sizes are
those of `generators/frontier/red_mesa.py`.
"""

from __future__ import annotations

import math

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, scale
from .frontier_slice_props import PAL, PLANK_DARK, RAIL_EDGE, RAIL_IRON

#: The desert's red rock, in the dark.
BEDS = ((92, 44, 36), (108, 56, 40), (78, 36, 34), (122, 72, 48), (86, 40, 36), (70, 34, 34))
JOINT = (44, 22, 24)
ORE = (214, 164, 92)


def _beds(c, w, h):
    """Beds of red rock, cut by joints and picks. Returns the wall's mask and
    the random stream that drew it."""
    wall = c.mask(box(0, 0, w, h))
    rng = c.rand("beds")
    y, n = -10.0, 0
    while y < h:
        thick = rng.uniform(26, 78)
        phase, wave = rng.uniform(0, 6), rng.uniform(3, 8)
        edge = lambda x: y + wave * math.sin(x / 190 + phase) + 2 * math.sin(x / 47 + phase * 2)
        top = [(x, edge(x)) for x in range(0, w + 16, 16)]
        c.put(c.mask(lambda p: p.poly([*top, (w, h), (0, h)])), BEDS[n % len(BEDS)])
        c.put(c.mask(lambda p: p.line(top, 2.2), blur=.3), JOINT, .75)
        c.put(c.mask(lambda p: p.line([(x, yy + 3.4) for x, yy in top], 1.6), blur=.4), scale(BEDS[n % len(BEDS)], 1.35), .6)
        # Short joints across the bed break it into blocks.
        x = rng.uniform(0, 60)
        while x < w:
            y0 = edge(x)
            c.put(c.mask(lambda p: p.line([(x, y0 + 3), (x + rng.uniform(-7, 7), y0 + thick)], 1.4), blur=.3), JOINT, .5)
            x += rng.uniform(46, 150)
        y, n = y + thick, n + 1
    c.tone(wall * (c.noise("stain", 22, 9, 3) - .5), .5)
    c.tone(wall * (c.noise("grain", 180, 80, 2) - .5), .14)
    # Pick marks.
    marks = [(rng.uniform(0, w), rng.uniform(0, h)) for _ in range(int(w * h / 2200))]
    c.put(c.mask(lambda p: [p.line([(x, yy), (x + 5, yy + 8)], 1.2) for x, yy in marks], blur=.2), JOINT, .35)
    return wall, rng


def mine_wall(c, _kit):
    """The far wall of the mine, with ore in it. The tunnel at the top is
    lighter than the mine under it."""
    w = 1872
    wall, rng = _beds(c, w, 928)
    # A vein of ore, which the gallery followed.
    vein = [(x, 636 + 22 * math.sin(x / 230) + 7 * math.sin(x / 61)) for x in range(260, 1600, 14)]
    for (x, yy), (x1, y1) in zip(vein, vein[1:]):
        # The vein swells and pinches out.
        half = 2 + 9 * max(0.0, math.sin(x / 74) + .35 * math.sin(x / 23))
        c.put(c.mask(lambda p: p.poly([(x, yy - half), (x1 + 2, y1 - half), (x1 + 2, y1 + half), (x, yy + half)]), blur=1.2),
              (150, 104, 62), .75)
        for _ in range(int(half / 2)):
            c.put(c.mask(lambda p: p.ellipse(x + rng.uniform(0, 14), yy + rng.uniform(-half, half), rng.uniform(.8, 2.4))), ORE, .9)
    depth = np.clip((c.y - 400) / 300, 0, 1)
    c.tone(wall * depth, -.34)
    # Daylight comes in at the two mouths.
    mouth = np.clip(1 - np.minimum(c.x, w - c.x) / 260, 0, 1) ** 1.6
    c.light(wall * mouth, (232, 178, 132), .3)


def adit_wall(c, _kit):
    """The adit's wall under the bench at each side of the mesa."""
    wall, _ = _beds(c, 160, 160)
    c.tone(wall, -.12)


def chute_wall(c, _kit):
    """The far wall of the chute from the mesa's top."""
    wall, _ = _beds(c, 80, 144)
    c.tone(wall, -.3)


def tunnel_rails(c, _kit):
    """The track on the tunnel's floor: the viaduct's rail without its arch."""
    for x in range(4, 512, 19):
        c.put(c.mask(box(x, 13, x + 10, 24)), PLANK_DARK)
    c.put(c.mask(box(0, 3, 512, 13)), RAIL_IRON)
    c.put(c.mask(box(0, 3, 512, 5)), RAIL_EDGE)


PIECES = {
    "frontier_red_mesa_mine": Piece((0, 0, 1872, 928), mine_wall, px=1.0),
    "frontier_red_mesa_adit": Piece((0, 0, 160, 160), adit_wall),
    "frontier_red_mesa_chute": Piece((0, 0, 80, 144), chute_wall),
    "frontier_red_mesa_rails": Piece((0, 0, 512, 24), tunnel_rails),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import draw as _draw_piece, frame_size as _piece_size

SCENE_ASSETS = {name: {"size": _piece_size(piece)} for name, piece in PIECES.items()}


def source_frame(target, row, index, density=1):
    from dataclasses import replace
    if row != "idle" or index != 0 or density not in (1, 2, 3):
        raise ValueError("Expected a district idle frame at density 1, 2 or 3")
    piece = PIECES[target]
    return _draw_piece(target, replace(piece, px=density), PAL), _piece_size(piece)
