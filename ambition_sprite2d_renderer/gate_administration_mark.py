"""The mark of the Gate Administration. THE place for its shape: signs, uniforms and props all take it from here.

It is a delta with equal sides, and three other letters are in it. Its sides are a lambda. The bar between them makes an alpha.
The two feet at its base are those of an omega. The bar is where the two empty spaces, over it and under it, have the same area.

``shapes`` gives the mark as flat convex pieces that overlap, +y down, with the top corner at -1: fill each one. ``mark_points``
puts them somewhere. ``PLAIN`` is only the delta.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

TILT = math.tan(math.radians(30))                       # how far a side goes out for each step down: all three sides are equal


@dataclass(frozen=True)
class Mark:
    """The measures of the mark."""
    base: float = .58          # how far down it stands
    stroke: float = .24        # the thickness of the sides, across
    bar: float = .13           # the thickness of the bar. 0: no bar
    ground: float = .15        # the thickness of the base and of the feet
    foot: float = .13          # how far a foot goes out past the side. 0: no feet


PLAIN = Mark(base=.5, bar=0, ground=.24, foot=0)


def _out(y):
    """The outer side of the delta at a height."""
    return (y + 1) * TILT


def opening(m: Mark):
    """The top and the bottom of the empty space in the delta."""
    return -1 + m.stroke / math.sin(math.radians(30)), m.base - m.ground


def bar_at(m: Mark):
    """The middle of the bar: the area over it is the area under it. The empty space is a triangle that grows with the square of the
    distance from its top."""
    top, low = opening(m); return top + math.sqrt((low - top) ** 2 / 2 - (m.bar / 2) ** 2)


def shapes(m: Mark = Mark()):
    top, low = opening(m); inner = lambda y: (y - top) * TILT; reach = _out(m.base) + m.foot; edge = reach if m.foot else _out(low)
    side = [(0, -1), (_out(m.base), m.base), (inner(m.base), m.base), (0, top)]
    out = [side, [(-x, y) for x, y in side], [(-edge, low), (edge, low), (reach, m.base), (-reach, m.base)]]
    if m.bar: y, g = bar_at(m), m.bar / 2; a, b = inner(y - g) + .04, inner(y + g) + .04; out.append([(-a, y - g), (a, y - g), (b, y + g), (-b, y + g)])
    return out


def mark_points(center, radius, m: Mark = Mark(), squeeze: float = 1.0):
    """The pieces of the mark at ``center``. ``squeeze`` less than 1: it is turned away from us."""
    x, y = center; return [[(x + a * radius * squeeze, y + b * radius) for a, b in q] for q in shapes(m)]


__all__ = ["Mark", "PLAIN", "bar_at", "mark_points", "opening", "shapes"]
