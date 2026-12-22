"""Finishes for furniture and small objects drawn on a `_town_kit.Canvas`:
a dark contour, a top-lit gradient, a lit upper edge and a shaded lower
edge, and wood grain. Flat fills read as cut paper at prop scale; these give
each part its form with a few calls.
"""

from __future__ import annotations

import numpy as np

from ._town_kit import mix, scale

WARM = (255, 232, 190)


def dilate(c, m, width: float) -> np.ndarray:
    """`m` grown by about `width` world units."""
    return np.clip(c.soften(m, width * 0.6) * 3.0, 0.0, 1.0)


def shift(c, m, dx: float = 0.0, dy: float = 0.0) -> np.ndarray:
    """`m` moved by (dx, dy) world units; what moves in from the edge is empty."""
    px, py = int(round(dx * c.k)), int(round(dy * c.k))
    out = np.roll(m, (py, px), axis=(0, 1))
    if py > 0:
        out[:py] = 0
    elif py < 0:
        out[py:] = 0
    if px > 0:
        out[:, :px] = 0
    elif px < 0:
        out[:, px:] = 0
    return out


def contour(c, m, colour, width: float = 0.9):
    """A dark line around `m`, drawn before its fill."""
    c.put(dilate(c, m, width), colour)


def span(m, axis: int) -> tuple[int, int] | None:
    idx = np.flatnonzero(np.any(m > 0.02, axis=axis))
    return (int(idx[0]), int(idx[-1]) + 1) if idx.size else None


def solid(c, m, base, *, ink=None, ink_width=0.9, light=0.22, shade=0.38, lip=1.0, foot=1.0,
          lip_colour=None, grain=0.0, grain_tag=None, grain_cells=(2.0, 18.0), vertical=False):
    """Fill `m` lit from above: lighter at its top, darker at its foot, a lit
    lip along its upper edge and a dark band along its lower edge. `ink`
    draws a contour first. `grain` adds streaks (horizontal unless
    `vertical`)."""
    rows = span(m, 1)
    if rows is None:
        return
    if ink is not None:
        contour(c, m, ink, ink_width)
    y0 = c.y[rows[0], 0]
    y1 = c.y[rows[1] - 1, 0]
    mid = (y0 + y1) / 2
    c.paint(m, c.ramp([(y0, mix(base, WARM, light)), (mid, base), (y1, scale(base, 1.0 - shade))]))
    if grain:
        cx, cy = grain_cells
        n = c.noise(grain_tag or ("grain", base), cy, cx, 3) if vertical else c.noise(grain_tag or ("grain", base), cx, cy, 3)
        streak = np.sin(n * 40.0) * 0.5
        c.tone(m * streak, grain)
    if lip:
        edge = np.clip(m - shift(c, m, dy=lip), 0, 1)
        c.put(edge, lip_colour or mix(base, WARM, 0.55), 0.75)
    if foot:
        edge = np.clip(m - shift(c, m, dy=-foot), 0, 1)
        c.put(edge, scale(base, 0.55), 0.7)


def gloss(c, m, colour=(255, 250, 235), amount=0.5, blur=1.2):
    """A soft specular streak where `m` is."""
    c.put(c.soften(m, blur), colour, amount)
