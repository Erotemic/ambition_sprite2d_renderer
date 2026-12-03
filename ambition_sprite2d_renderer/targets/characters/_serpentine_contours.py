"""Flat, continuous snake contours and length-preserving traveling waves.

The ribbon coordinates are the naga's original tail painter. The sagittal
chain reconstruction is the sea serpent's land/swim spine solver. Neither
requires a mesh, a depth buffer, nor surface-normal based shading.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from ...authoring.rig import Point, add, mul


@dataclass(frozen=True)
class Ribbon:
    points: Sequence[Point]
    normals: Sequence[Point]
    radii: Sequence[float]

    def uv(self, i: int, v: float) -> Point:
        return add(self.points[i], mul(self.normals[i], self.radii[i] * v))

    def strip(self, lo: float, hi: float, i0: int = 0,
              i1: int | None = None) -> list[Point]:
        ids = range(i0, len(self.points) if i1 is None else i1 + 1)
        return [self.uv(i, lo) for i in ids] + [self.uv(i, hi) for i in reversed(ids)]


def fixed_length_x_chain(x: float, ys: Sequence[float],
                         lengths: Sequence[float]) -> list[Point]:
    """Walk backward from the head; constrain the wave, not the bone lengths.

    The second coordinate can be elevation (sea serpent) or lateral offset
    on a ground plane (cobra). Keep the existing maximum lateral slope.
    """
    pts = [(x, ys[0])]
    for j, length in enumerate(lengths):
        dy = max(-length * .78, min(length * .78, ys[j+1] - pts[-1][1]))
        pts.append((pts[-1][0] - math.sqrt(length * length - dy * dy),
                    pts[-1][1] + dy))
    return pts
