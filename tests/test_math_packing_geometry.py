"""Geometry/placement invariants for the shared packing-luggage authoring path.

These tests check the construction data, not global mathematical optimality.
"""
from itertools import combinations

import numpy as np
import pytest

from ambition_sprite2d_renderer.targets.props import math_packing_luggage as m
from ambition_sprite2d_renderer.targets.props._district_props import draw, frame_size


@pytest.mark.parametrize('name, count', [('gobel5', 5), ('gobel10', 10),
                                        ('trump11', 11), ('bidwell17', 17)])
def test_packing_geometry(name, count):
    packing, _ = m.CASES[name]
    assert len(packing.squares) == count
    squares = [np.asarray(s.corners()) for s in packing.squares]
    for a in squares:
        assert a.min() >= -1e-11
        assert a.max() <= packing.side + 1e-11
        sides = np.roll(a, -1, axis=0) - a
        assert np.allclose(np.linalg.norm(sides, axis=1), 1., atol=1e-12)
        assert abs(sides[0] @ sides[1]) < 1e-12
    # A weak separating axis permits contact but no interior intersection.
    for a, b in combinations(squares, 2):
        axes = [q[i+1]-q[i] for q in (a,b) for i in (0,1)]
        assert max(max((a@v).min()-(b@v).max(), (b@v).min()-(a@v).max())
                   for v in axes) >= -1e-11
    cloud = np.concatenate(squares)
    assert np.allclose(cloud.min(axis=0), 0., atol=1e-11)
    assert np.allclose(cloud.max(axis=0), packing.side, atol=1e-11)


@pytest.mark.parametrize('name', list(m.CASES))
def test_ground_anchor_and_closed_opacity(name):
    # Closed art must not depend on the contents of the tray. Test by rendering
    # an empty case with the very same style; no packing should show through.
    packing, style = m.CASES[name]
    closed = m.PIECES[f'math_luggage_{name}_closed']
    opened = m.PIECES[f'math_luggage_{name}_open']
    for piece in (closed, opened):
        im = draw(name, piece, {})
        assert im.size == frame_size(piece)
        x0,y0,x1,y1 = im.getbbox()
        assert 0 < x0 < x1 < im.width and 0 < y0 < y1 < im.height
        assert abs(y1 - m.FOOT*piece.px) <= 2
    empty = m.Piece(m.FRAME, m.draw_case(False, m.SquarePacking(packing.side, ()), style))
    assert np.array_equal(np.array(draw(name, closed, {})), np.array(draw(name, empty, {})))


@pytest.mark.parametrize('name', list(m.CASES))
def test_the_tray_keeps_the_squares_square_and_inside(name):
    packing, _ = m.CASES[name]
    place = m.tray_place(packing)
    x0, y0, x1, y1 = m.TRAY
    for square in packing.squares:
        points = np.asarray([place(*q) for q in square.corners()])
        sides = np.linalg.norm(np.roll(points, -1, axis=0) - points, axis=1)
        assert np.allclose(sides, sides[0])
        assert points[:, 0].min() >= x0 - 1e-9 and points[:, 0].max() <= x1 + 1e-9
        assert points[:, 1].min() >= y0 - 1e-9 and points[:, 1].max() <= y1 + 1e-9
