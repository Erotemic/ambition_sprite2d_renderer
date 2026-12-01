"""Sample curves in the coordinates of their control points."""

from __future__ import annotations

from typing import Iterable, Sequence


def _cubic(a: float, b: float, c: float, d: float, t: float) -> float:
    ab = a + (b - a) * t
    bc = b + (c - b) * t
    cd = c + (d - c) * t
    abc = ab + (bc - ab) * t
    bcd = bc + (cd - bc) * t
    return abc + (bcd - abc) * t


def _bernstein_cubic(a: float, b: float, c: float, d: float, t: float) -> float:
    q = 1 - t
    return q**3 * a + 3*q*q*t * b + 3*q*t*t * c + t**3 * d


def bezier(
    p0: Sequence[float], p1: Sequence[float], p2: Sequence[float], p3: Sequence[float], n: int = 20,
    *, bernstein: bool = False,
) -> list[tuple[float, ...]]:
    """Sample a cubic Bezier at ``n + 1`` evenly spaced parameters."""
    evaluate = _bernstein_cubic if bernstein else _cubic
    axes = tuple(zip(p0, p1, p2, p3))
    points = []
    for i in range(n + 1):
        t = i / n
        points.append(tuple(evaluate(a, b, c, d, t) for a, b, c, d in axes))
    return points


def bezier_segments(
    start: Sequence[float], segments: Iterable[Sequence[Sequence[float]]], samples: int = 14,
    *, bernstein: bool = False,
) -> list[Sequence[float]]:
    """Sample from the start through each control, control, end triple.

    Include each shared endpoint once. The result starts with ``start``.
    Select the Bernstein basis when source rasters use its rounding at
    pixel edges. The default uses de Casteljau interpolation.
    """
    path = [start]
    for segment in segments:
        path.extend(bezier(path[-1], *segment, n=samples, bernstein=bernstein)[1:])
    return path


def bezier_path(
    points: Sequence[Sequence[float]], samples: int = 14, *, bernstein: bool = False,
) -> list[Sequence[float]]:
    """Sample a start point and consecutive triples in one sequence."""
    segments = (points[index:index + 3] for index in range(1, len(points), 3))
    return bezier_segments(points[0], segments, samples, bernstein=bernstein)


def catmull_rom(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    """Evaluate a uniform Catmull–Rom segment from p1 to p2."""
    t2, t3 = t * t, t * t * t
    return 0.5 * (2 * p1 + (-p0 + p2) * t
                  + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def catmull_rom_path(
    points: Sequence[tuple[float, float]], closed: bool = True, steps: int = 8,
) -> list[tuple[float, float]]:
    """Sample a uniform spline through its knots.

    Repeat the end knots for an open spline. Include each knot once.
    """
    count = len(points)
    if count < 2:
        return list(points)
    path = []
    for i in range(count if closed else count - 1):
        p0 = points[(i - 1) % count] if closed else points[max(0, i - 1)]
        p1 = points[i]
        p2 = points[(i + 1) % count]
        p3 = points[(i + 2) % count] if closed else points[min(count - 1, i + 2)]
        for k in range(steps):
            t = k / steps
            path.append((catmull_rom(p0[0], p1[0], p2[0], p3[0], t),
                         catmull_rom(p0[1], p1[1], p2[1], p3[1], t)))
    if not closed:
        path.append(points[-1])
    return path
