"""The mark of the Gate Administration: the same on both sides, a delta with equal sides, and a bar that halves its empty space."""
import math

import pytest

from ambition_sprite2d_renderer.gate_administration_mark import PLAIN, Mark, bar_at, mark_points, opening, shapes


@pytest.mark.parametrize("m", [Mark(), PLAIN])
def test_it_is_the_same_on_both_sides(m):
    points = sorted((round(x, 6) + 0.0, round(y, 6)) for q in shapes(m) for x, y in q); assert points == sorted((round(-x, 6) + 0.0, round(y, 6)) for q in shapes(m) for x, y in q)


def test_the_delta_has_equal_sides():
    p = [k for q in shapes(PLAIN) for k in q]; top, right = min(p, key=lambda k: k[1]), max(p); assert math.isclose(math.dist(top, right), 2 * right[0], rel_tol=1e-6)


@pytest.mark.parametrize("m", [Mark(), Mark(stroke=.18), Mark(bar=.2)])
def test_the_empty_spaces_over_and_under_the_bar_have_the_same_area(m):
    """Counted on a grid, from the pieces that are drawn."""
    inside = lambda x, y, q: len({(b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) > 0 for a, b in zip(q, q[1:] + q[:1])}) == 1
    top, low = opening(m); n = 240; step = (low - top) / n; bar = bar_at(m); over = under = 0
    for j in range(n):
        y = top + (j + .5) * step; wide = (y + 1) * math.tan(math.radians(30)); k = int(wide / step)
        free = sum(not any(inside((i + .5) * step, y, q) for q in shapes(m)) for i in range(k)); over, under = over + free * (y < bar), under + free * (y > bar)
    assert over > 500 and abs(over - under) < .03 * over


def test_it_goes_where_it_is_put():
    q = mark_points((10, 20), 5); assert math.isclose(min(y for s in q for _, y in s), 15) and math.isclose(max(x for s in q for x, _ in s) - 10, 10 - min(x for s in q for x, _ in s))
