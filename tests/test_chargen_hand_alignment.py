"""Hands follow the forearm without breaking the posed-item contract."""
from dataclasses import replace
import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.draw import ITEM_REST_ANGLE, _hand_frame, grip_point, view_joints
from ambition_sprite2d_renderer.chargen.geometry import VIEWS, cross3, norm3, sub3
from ambition_sprite2d_renderer.chargen.hand import orient_grasp_frame
from ambition_sprite2d_renderer.chargen.spec import BASES, generate


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


@pytest.mark.parametrize('base', sorted(BASES))
def test_hand_frame_rolls_without_bending_away_from_wrist(base):
    fig = build(generate(base, 13, {'head': {'species': 'human'}}))
    for side, depth in [('right', 'near'), ('left', 'far')]:
        frame = _hand_frame(fig, side)
        wrist, u, v, w, length = frame
        grip = grip_point(fig, side)
        elbow = fig.joints[f'{side}_elbow']
        assert wrist == fig.joints[f'{side}_wrist']
        assert u == pytest.approx(norm3(sub3(wrist, elbow)))
        assert length == pytest.approx(math.dist(wrist, fig.joints[f'{side}_handtip']))
        for view in (*VIEWS, *(replace(v, mirrored=True) for v in VIEWS)):
            origin, ur, vr, wr, lr = orient_grasp_frame(view, frame, grip, ITEM_REST_ANGLE)
            assert ur == u and lr == length
            assert math.dist(origin, wrist) < 1.5*fig.k
            assert dot(cross3(ur, vr), wr) == pytest.approx(1. if side == 'right' else -1.)
            for a, b in ((ur, vr), (ur, wr), (vr, wr)):
                assert dot(a, b) == pytest.approx(0., abs=1e-9)
            for a in (ur, vr, wr):
                assert dot(a, a) == pytest.approx(1.)
            # The physical socket's coordinates in the palm frame remain
            # invariant when that palm rolls. The rig publishes that socket.
            old_delta, new_delta = sub3(grip, wrist), sub3(grip, origin)
            for a, b in zip((u, v, w), (ur, vr, wr)):
                assert dot(old_delta, a) == pytest.approx(dot(new_delta, b), abs=1e-9)
            assert view_joints(fig, view)[f'{depth}_grip'] == view.project(grip)
            if abs(view.s) > .5:
                x, y = view.project(vr)
                assert x > 0.
                assert math.degrees(math.atan2(y, x)) == pytest.approx(-ITEM_REST_ANGLE)
            else:
                assert (origin, ur, vr, wr, lr) == frame
