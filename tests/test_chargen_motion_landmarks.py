"""Pose sampling and coordinate contracts used by shared action clips."""
from __future__ import annotations

import math

import pytest

from ambition_sprite2d_renderer.chargen.body import build
from ambition_sprite2d_renderer.chargen.motion import Clip, _frame_times, _sampled_landmarks, build_library, pose_at
from ambition_sprite2d_renderer.chargen.pose3d import Pose, RestFrame
from ambition_sprite2d_renderer.chargen.spec import generate


def test_landmark_hold_preserves_authored_times_and_reaches_exported_sample():
    fig = build(generate("average_male", 7))
    rest = RestFrame(fig)
    poses = [Pose(root=(0., 0., value)) for value in (0., -2., 7., 3., 0.)]
    keys = list(zip((0., .28, .45, .62, 1.), poses))
    held = _sampled_landmarks(6, keys)
    assert all(dict(held)[time] is pose for time, pose in keys)
    clip = Clip("probe", 6, 40, False, held)
    sampled = [pose_at(clip, time, rest).root for time in _frame_times(clip)]
    for pose in poses:
        assert any(point == pytest.approx(pose.root) for point in sampled)
    assert clip.frames == 6 and clip.ms == 40


def test_landmark_hold_does_not_cross_a_neighbor_or_replace_a_key():
    poses = [Pose(root=(0., 0., value)) for value in (0., 1., 2., 3., 4.)]
    keys = list(zip((0., .30, .31, .40, 1.), poses))
    held = _sampled_landmarks(6, keys)
    assert all(dict(held)[time] is pose for time, pose in keys)
    for time, pose in held:
        if time in dict(keys):
            continue
        index = next(i for i, (_, original) in enumerate(keys) if original is pose)
        assert keys[index - 1][0] < time < keys[index + 1][0]
    assert [time for time, _ in held] == sorted(set(time for time, _ in held))


def test_rising_turn_survives_shortest_angle_pose_blending():
    fig = build(generate("average_female", 7))
    rest = RestFrame(fig)
    clip = build_library(fig)["special_up"]
    spins = [pose_at(clip, index / 240, rest).spin for index in range(241)]
    increments = [(b - a + 180.) % 360. - 180. for a, b in zip(spins, spins[1:])]
    assert all(math.isfinite(value) and value >= -1e-9 for value in increments)
    assert sum(increments) == pytest.approx(360.)
    # Check the declared export cadence as well as the continuous pose.
    exported = [pose_at(clip, time, rest).spin % 360. for time in _frame_times(clip)]
    assert any(90. <= angle <= 270. for angle in exported)


@pytest.mark.parametrize("base", ["slim_female", "average_male", "heavy_male"])
def test_hit_recovery_stays_in_the_body_coordinate_frame(base):
    fig = build(generate(base, 7))
    clip = build_library(fig)["hit_mid"]
    peak, recovery = clip.keys[1][1].root, clip.keys[-1][1].root
    # A partial recovery stays behind and below standing. Mixing Kit's
    # normalized root input with Pose's centimetres collapses these offsets.
    assert recovery[0] == pytest.approx(0.)
    assert 0. < recovery[1] < peak[1]
    assert peak[2] < recovery[2] < 0.
    assert math.dist(peak, recovery) < 0.5 * math.dist((0., 0., 0.), peak)
