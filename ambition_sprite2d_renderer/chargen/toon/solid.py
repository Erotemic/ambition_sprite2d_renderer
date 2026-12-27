"""One outline round some balls and cones, in any view.

The head of an animal is a solid: balls at places in the space of the head
(``l`` to the character's left, ``z`` to the front, ``v`` down, in head
heights), and cones from one ball to the next. A view projects the balls and
takes the outline round all of them, so each view is of the same head. Where
two meet, the outline goes round the corner softly, as a pen does.
"""

from __future__ import annotations

from typing import List, Sequence, Tuple

import numpy as np

#: (l, z, v, radius)
Ball = Tuple[float, float, float, float]
STEP = .0125


def cone(a: Ball, b: Ball, n: int = 9) -> List[Ball]:
    """The balls from ``a`` to ``b``."""
    return [tuple(p + (q - p) * i / (n - 1) for p, q in zip(a, b)) for i in range(n)]


def both(*balls: Ball) -> List[Ball]:
    """Balls of the left side, and the same on the right."""
    return [one for l, z, v, r in balls for one in ((l, z, v, r), (-l, z, v, r))]


def outline(forms: Sequence[Sequence[Tuple[float, float, float]]], soft: float = .06, step: float = STEP) -> List[Tuple[float, float]]:
    """The outer outline of ``forms``, as points in order. A form is discs
    ``(x, y, radius)`` that are one thing (a cone). ``soft`` is how far the
    corner between two forms is filled."""
    d = np.asarray([disc for form in forms for disc in form], float)
    pad = soft + 3 * step
    xs = np.arange((d[:, 0] - d[:, 2]).min() - pad, (d[:, 0] + d[:, 2]).max() + pad, step)
    ys = np.arange((d[:, 1] - d[:, 2]).min() - pad, (d[:, 1] + d[:, 2]).max() + pad, step)
    gx, gy = np.meshgrid(xs, ys)
    field = None
    for form in forms:
        one = np.min([np.hypot(gx - x, gy - y) - r for x, y, r in form], axis=0)
        if field is None:
            field = one
            continue
        near = np.maximum(soft - np.abs(field - one), 0.0) / max(soft, 1e-6)
        field = np.minimum(field, one) - near * near * soft / 4
    return _trace(field, xs, ys)


def _trace(field, xs, ys) -> List[Tuple[float, float]]:
    """The longest line on which ``field`` is 0."""
    inside = field < 0
    links = {}

    def cut(a, b):
        fa, fb = field[a], field[b]
        t = fa / (fa - fb)
        return (float(xs[a[1]] + (xs[b[1]] - xs[a[1]]) * t), float(ys[a[0]] + (ys[b[0]] - ys[a[0]]) * t))
    mixed = inside[:-1, :-1].astype(int) + inside[1:, :-1] + inside[:-1, 1:] + inside[1:, 1:]
    for i, j in zip(*np.nonzero((mixed > 0) & (mixed < 4))):
        i, j = int(i), int(j)
        corners = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
        # The edges of the cell that the line cuts, in at one and out at the next.
        cuts = [(corners[n], corners[(n + 1) % 4]) for n in range(4) if inside[corners[n]] != inside[corners[(n + 1) % 4]]]
        start = [c for c in cuts if inside[c[0]]]
        stop = [c for c in cuts if not inside[c[0]]]
        for a, b in zip(start, stop):
            links[frozenset(a)] = (frozenset(b), cut(*a))
    best: List[Tuple[float, float]] = []
    while links:
        key = next(iter(links))
        line = []
        while key in links:
            key, point = links.pop(key)
            line.append(point)
        if len(line) > len(best):
            best = line
    return best


def thin(points: Sequence[Tuple[float, float]], every: float = .045) -> List[Tuple[float, float]]:
    """Fewer points, evenly spaced, for a smooth curve through them."""
    out, gone = [points[0]], 0.0
    for a, b in zip(points, points[1:]):
        gone += float(np.hypot(b[0] - a[0], b[1] - a[1]))
        if gone >= every:
            out.append(b)
            gone = 0.0
    if len(out) > 3 and np.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < every * .5:
        out.pop()
    return out


__all__ = ["Ball", "both", "cone", "outline", "thin"]
