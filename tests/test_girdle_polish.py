"""Girdle's restrained gesture, shared humanoid rig and legacy row contract."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import girdle as m
from ambition_sprite2d_renderer.targets.characters._ai_era_kit import turned


def test_idle_gesture_reaches_glasses_and_returns_to_rest():
    n = dict((name, count) for name, count, _ in m.ROWS)["idle"]
    a, b = m.idle(0, n), m.idle(n, n)
    assert a["na"] == pytest.approx(b["na"])
    assert a["nht"] == pytest.approx(b["nht"])
    assert a["nh"] == b["nh"] == "soft"
    for i in (n // 2, 5*n // 8):
        ctx = m.G.frame_context("idle", i, n)
        assert ctx.pose["nh"] == "point"
        tip = turned((10.8*.87, -1.4*.87), ctx.near_grip.degrees)
        rim = turned((m.NEAR_EYE[0]+m.NEAR_LENS, m.NEAR_EYE[1]), ctx.turn)
        assert math.dist(tuple(x+y for x,y in zip(ctx.hand, tip)),
                         tuple(x+y for x,y in zip(ctx.head, rim))) < 1.5


def test_pose_sampling_preserves_clip_durations_and_front_expression():
    rows = {name: (count, ms) for name, count, ms in m.ROWS}
    assert rows["idle"][0] * rows["idle"][1] == 1200
    assert rows["talk"][0] * rows["talk"][1] == 832
    assert rows["front"] == (8, 145)
    assert all(m.G.front_poses["front"](i, 8)["mouth"] == "flat" for i in range(8))
    m.G.check()


def test_all_authored_frames_fit():
    assert not m.G.cut_frames()


def test_front_rows_have_no_separate_collar_overlay():
    from ambition_sprite2d_renderer.authoring.part_flipbook import recorded_paint

    for row, n, _ in m.ROWS:
        if row not in ('front', 'front_talk'):
            continue
        for i in range(n):
            with recorded_paint(paint=False) as record:
                frame = m._render_frame(row, i, n)
            ops = {op.name: op for op in record.ops_for(frame)}
            assert 'front_collar' not in ops
            assert 'front_head' in ops
            assert 'front_torso' in ops
