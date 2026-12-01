"""Sample curves in the coordinates of their control points."""

from __future__ import annotations

from typing import Sequence


def _cubic(a: float, b: float, c: float, d: float, t: float) -> float:
    ab = a + (b - a) * t
    bc = b + (c - b) * t
    cd = c + (d - c) * t
    abc = ab + (bc - ab) * t
    bcd = bc + (cd - bc) * t
    return abc + (bcd - abc) * t


def bezier(
    p0: Sequence[float], p1: Sequence[float], p2: Sequence[float], p3: Sequence[float], n: int = 20,
) -> list[tuple[float, ...]]:
    """Sample a cubic Bezier at ``n + 1`` evenly spaced parameters."""
    axes = tuple(zip(p0, p1, p2, p3))
    points = []
    for i in range(n + 1):
        t = i / n
        points.append(tuple(_cubic(a, b, c, d, t) for a, b, c, d in axes))
    return points


def bezier_path(points: Sequence[Sequence[float]], samples: int = 14) -> list[Sequence[float]]:
    """Sample consecutive cubic segments. Include their shared points once."""
    path = [points[0]]
    for index in range(1, len(points), 3):
        path.extend(bezier(path[-1], *points[index:index + 3], n=samples)[1:])
    return path
