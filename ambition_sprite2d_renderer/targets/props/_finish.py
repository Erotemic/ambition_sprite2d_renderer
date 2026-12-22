"""Finishes for furniture and small objects drawn on a `_town_kit.Canvas`:
a dark contour, a top-lit gradient, a lit upper edge and a shaded lower
edge, and wood grain. Flat fills read as cut paper at prop scale; these give
each part its form with a few calls.
"""

from __future__ import annotations

import math

import numpy as np

from ._town_kit import box, mix, scale

WARM = (255, 232, 190)

GILT = ((58, 32, 18), (128, 80, 34), (204, 154, 68), (246, 214, 130), (255, 248, 216))
NICKEL = ((40, 42, 52), (96, 102, 114), (170, 176, 186), (222, 226, 232), (255, 255, 255))


def curve(pts, *, closed=True, n=8):
    """A smooth line through `pts` (Catmull-Rom). Give a point twice to keep
    a corner there."""
    pts = [tuple(map(float, p)) for p in pts]
    m = len(pts)
    at = (lambda i: pts[i % m]) if closed else (lambda i: pts[max(0, min(m - 1, i))])
    out = []
    for i in range(m if closed else m - 1):
        a, b, d, e = at(i - 1), at(i), at(i + 1), at(i + 2)
        if b == d:
            continue
        for s in range(n):
            t = s / n
            out.append(tuple(
                0.5 * (2 * b[k] + (d[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * d[k] - e[k]) * t * t
                       + (3 * b[k] - a[k] - 3 * d[k] + e[k]) * t ** 3) for k in (0, 1)))
    return out if closed else [*out, pts[-1]]


def smooth(c, pts):
    """The mask of the smooth closed shape through `pts`."""
    outline = curve(pts)
    return c.mask(lambda p: p.poly(outline))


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


def rod(c, pts, width, colour, *, ink, ink_width=0.7):
    """A round rod along `pts`: contour, body, shaded underside, lit line."""
    c.put(c.mask(lambda p: p.line(pts, width + ink_width * 2)), ink)
    c.put(c.mask(lambda p: p.line(pts, width)), scale(colour, 0.72))
    up = [(x - width * 0.1, y - width * 0.12) for x, y in pts]
    c.put(c.mask(lambda p: p.line(up, width * 0.66)), colour)
    lit = [(x - width * 0.2, y - width * 0.22) for x, y in pts]
    c.put(c.mask(lambda p: p.line(lit, max(0.4, width * 0.24))), mix(colour, (255, 246, 214), 0.6), 0.9)


def bump(c, cx, cy, rx, ry=None, height=1.0, angle=0.0):
    """A rounded boss for a height map: an ellipse, turned by `angle`."""
    ry = rx if ry is None else ry
    ca, sa = math.cos(angle), math.sin(angle)
    u = ((c.x - cx) * ca + (c.y - cy) * sa) / rx
    v = (-(c.x - cx) * sa + (c.y - cy) * ca) / ry
    return height * np.sqrt(np.clip(1.0 - u * u - v * v, 0.0, 1.0))


def relief(c, m, height, metal=GILT, *, ambient=0.42, gain=0.55):
    """Fill `m` as carved metal: `height` (world units) lit from the upper
    left, through the five tones of `metal`, dark in the hollows."""
    gy, gx = np.gradient(height, 1.0 / c.k)
    lit = (0.5 * gx + 0.85 * gy) / np.sqrt(1.0 + gx * gx + gy * gy)
    tone = np.clip(ambient + gain * lit, 0.0, 1.0)
    stops = np.linspace(0.0, 1.0, len(metal))
    rgb = np.stack([np.interp(tone, stops, [t[k] for t in metal]) for k in range(3)], axis=-1)
    c.paint(m, rgb.astype(np.float32))


def ornate_frame(c, bounds, picture, *, width=7.0, metal=GILT, ink=(40, 24, 22), crest=True):
    """A carved gilt picture frame filling `bounds`: a rounded outer moulding,
    a hollow, a row of beads, a leaf at each corner and a shell at the middle
    of each side. `picture(x0, y0, x1, y1)` paints what it holds, first, so
    the frame overlaps the picture's edge."""
    x0, y0, x1, y1 = bounds
    inset = 1.6  # the leaves and shells reach out past the moulding by this
    a0, b0, a1, b1 = x0 + inset, y0 + inset, x1 - inset, y1 - inset
    px0, py0, px1, py1 = a0 + width, b0 + width, a1 - width, b1 - width
    picture(px0, py0, px1, py1)
    edge = c.mask(box(px0, py0, px1, py1))
    inner = np.minimum(np.minimum(c.x - px0, px1 - c.x), np.minimum(c.y - py0, py1 - c.y))
    # The rabbet's own shade on the picture, deepest under the top rail.
    c.tone(edge * np.clip(1.0 - inner / 1.6, 0, 1), -0.4)
    c.tone(edge * np.clip(1.0 - (c.y - py0) / 3.0, 0, 1), -0.25)

    d = np.minimum(np.minimum(c.x - a0, a1 - c.x), np.minimum(c.y - b0, b1 - c.y)) / width
    height = np.interp(d, [0.0, 0.10, 0.24, 0.38, 0.62, 0.72, 0.86, 1.0],
                       [0.0, 1.5, 2.1, 1.3, 0.8, 1.5, 1.4, 0.3]).astype(np.float32)
    moulding = np.clip(c.mask(box(a0, b0, a1, b1)) - edge, 0, 1)
    ornament = np.zeros_like(height)

    def add(*args, **kw):
        nonlocal ornament
        ornament = np.maximum(ornament, bump(c, *args, **kw))

    bead_at = width * 0.80
    for (sx, sy, ex, ey) in ((a0, b0 + bead_at, a1, b0 + bead_at), (a0, b1 - bead_at, a1, b1 - bead_at),
                             (a0 + bead_at, b0, a0 + bead_at, b1), (a1 - bead_at, b0, a1 - bead_at, b1)):
        length = abs(ex - sx) + abs(ey - sy)
        inside = length - 2 * bead_at
        count = max(2, int(round(inside / 1.9)))
        for i in range(count + 1):
            t = (bead_at + inside * i / count) / length
            add(sx + (ex - sx) * t, sy + (ey - sy) * t, 0.72, height=2.0)
    reach = width * 0.98
    for cx, cy, dx, dy in ((a0, b0, 1, 1), (a1, b0, -1, 1), (a0, b1, 1, -1), (a1, b1, -1, -1)):
        # Five leaf lobes fan from the corner; the middle one lies on the mitre.
        ox, oy = cx + dx * width * 0.42, cy + dy * width * 0.42
        for turn, size in ((0.0, 0.62), (0.62, 0.70), (-0.62, 0.70), (1.12, 0.62), (-1.12, 0.62)):
            a = math.pi / 4 + turn
            r = reach * size
            add(ox + dx * math.cos(a) * r * 0.72, oy + dy * math.sin(a) * r * 0.72, r * 0.72, width * 0.17,
                height=2.9, angle=math.atan2(dy * math.sin(a), dx * math.cos(a)))
        add(ox - dx * 0.6, oy - dy * 0.6, width * 0.27, height=3.6)
    shells = [((a0 + a1) / 2, b1 - width * 0.55, -1), ((a0 + a1) / 2, b0 + width * 0.55, 1)] if crest else []
    for cx, cy, way in shells:
        for a in (-1.15, -0.6, 0.0, 0.6, 1.15):
            add(cx + math.sin(a) * width * 0.52, cy - way * math.cos(a) * width * 0.26, width * 0.46, width * 0.13,
                height=2.9, angle=math.atan2(-way * math.cos(a), math.sin(a)))
        add(cx, cy + way * width * 0.16, width * 0.2, height=3.4)
    leaves = np.clip(ornament * 2.5, 0, 1)
    whole = np.maximum(moulding, leaves)
    contour(c, np.clip(c.mask(box(a0, b0, a1, b1)) + leaves, 0, 1) * (1 - edge), ink, 0.5)
    relief(c, whole, np.maximum(height * (moulding > 0), ornament), metal)
    # Dark wax in the hollows round the carving.
    halo = np.clip(c.soften(leaves, 0.6) * 1.4 - leaves, 0, 1) * moulding
    c.tone(halo, -0.5)
