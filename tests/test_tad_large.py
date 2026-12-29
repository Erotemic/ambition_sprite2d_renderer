"""Dr. Tad Small's robot and laboratory."""
from __future__ import annotations

import numpy as np
import pytest

from ambition_sprite2d_renderer.targets.characters import tad_large as R
from ambition_sprite2d_renderer.targets.props import _district_props as D
from ambition_sprite2d_renderer.targets.props import tad_lab_props as L

ROWS = {row: n for row, n, _ms in R.ROWS}
GROUND = 430


def _alpha(row, i):
    return np.asarray(R.render_frame(row, i, ROWS[row]).convert("RGBA"))[..., 3]


@pytest.mark.parametrize("row", ("dormant", "rest", "walk", "stunned"))
def test_the_robot_stands_on_the_floor(row):
    for i in (0, ROWS[row] // 3, 2 * ROWS[row] // 3):
        assert abs(int(np.nonzero(_alpha(row, i).max(1) > 128)[0].max()) - GROUND) <= 6, (row, i)


def test_no_move_goes_out_of_the_frame():
    for row in ("punch", "stomp", "grab", "heart", "dash", "takeoff"):
        for i in range(0, ROWS[row], 3):
            a = _alpha(row, i)
            assert not (a[0].any() or a[-1].any() or a[:, 0].any() or a[:, -1].any()), (row, i)


def test_the_heart_is_dark_when_the_robot_is_off():
    x, y = (round(v * R.ART_SCALE) for v in R.S(400.0, 330.0))
    warm = lambda row: np.asarray(R.render_frame(row, 0, ROWS[row]).convert("RGB")).astype(int)[y - 24:y + 24, x - 24:x + 24, 0].mean()
    assert warm("dormant") < .75 * warm("rest")


@pytest.mark.parametrize("name", ("tad_heart_tank", "tad_beacon"))
def test_a_loop_of_the_laboratory_has_no_jump(name):
    piece = L.PIECES[name]
    draw = lambda i: np.asarray(D.draw(name, piece, L.PAL, -1.0, i % piece.frames).convert("RGBA")).astype(int)
    n = piece.frames
    steps = [np.abs(draw(i) - draw(i + 1)).mean() for i in (n // 4, 7 * n // 12, n // 6)]
    assert 0 < np.abs(draw(n - 1) - draw(0)).mean() <= 1.6 * max(steps)
