"""Scorpion-family anatomy and runtime realization, without a game or GPU."""
import math

import pytest
from PIL import Image

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook, tween_draws
from ambition_sprite2d_renderer.core.measure import visible_bbox
from ambition_sprite2d_renderer.targets.characters import scorpion_man as s


def test_tail_lengths_attack_and_facing():
    for yaw in s.TURN_YAWS:
        for i in range(26):
            p = s.pose('attack_side', i, 26)
            points, screen, axis = s.tail_geometry(p, yaw)
            for a, b, length in zip(points, points[1:], s.TAIL_LENGTHS):
                assert math.dist(a, b) == pytest.approx(length)
            assert math.hypot(*axis) == pytest.approx(1.)
            if s.WINDUP_MS <= i * 50 < s.WINDUP_MS + s.ACTIVE_MS:
                assert p.strike == 1.
                assert screen[-1] == pytest.approx(s.tail_geometry(s.Pose(strike=1.), yaw)[1][-1])
        for i in range(11):
            assert s.pose('windup', i, 11) == s.pose('attack_side', i, 26)
    right = s.tail_geometry(s.Pose(strike=1.), s.SIDE_YAW)[1]
    left = s.tail_geometry(s.Pose(strike=1.), 180 - s.SIDE_YAW)[1]
    for (x, y), (lx, ly) in zip(right, left):
        assert x + lx == pytest.approx(2 * s.CX)
        assert y == pytest.approx(ly)


@pytest.mark.parametrize('yaw', [s.SIDE_YAW, 180 - s.SIDE_YAW])
def test_eight_legs_planted_and_knee_continuity(yaw):
    # Oversample the walk to detect IK branch flips that would be hidden by
    # coarse sheet sampling. Contacts must travel rearward in either facing.
    forward = math.cos(math.radians(yaw))
    for i in range(4):
        for side in (-1, 1):
            samples = [s.leg_geometry(i, side, s.Pose(gait=k / 48, stride=1.), yaw)
                       for k in range(48)]
            for k, (hip, knee, foot) in enumerate(samples):
                assert math.dist(hip, knee) == pytest.approx(s.LEG_LENGTHS[0])
                assert math.dist(knee, foot) == pytest.approx(s.LEG_LENGTHS[1])
                assert math.dist(knee, samples[(k + 1) % 48][1]) < 4.
                u = (k / 48 + (i % 2) * .5 + (0 if side > 0 else .5)) % 1
                if .01 < u < .46:
                    next_foot = samples[(k + 1) % 48][2]
                    assert (next_foot[0] - foot[0]) * forward < 0
                    assert next_foot[1] == pytest.approx(foot[1])


def test_published_parts_and_interpolation(tmp_path):
    s.render(tmp_path)
    fb = PartFlipbook.from_published(tmp_path / 'scorpion_man_parts.ron')
    assert fb.realize == 'parts'
    assert len(fb.clips) == len(s.ROWS)
    assert fb.track_parents['stinger'] == 'tail_7'
    for side in (-1, 1):
        assert fb.track_parents[f'arm_{side:+d}_hand'] == f'arm_{side:+d}_lower'
        for i in range(4):
            assert fb.track_parents[f'leg_{i}_{side:+d}_lower'] == f'leg_{i}_{side:+d}_upper'
    def in_bounds(frame):
        box = visible_bbox(frame)
        return box and box[0] > 0 and box[1] > 0 and box[2] < frame.width and box[3] < frame.height
    for row, n, ms in s.ROWS:
        assert fb.clips[row][0] == pytest.approx(ms / 1000.)
        for i in range(n):
            image = fb.recompose(row, i)
            base = s.MIRROR_OF.get(row, row)
            if base == 'death_idle' or (base == 'death' and i == n - 1):
                assert visible_bbox(image) is None, (row, i)
                continue
            assert in_bounds(image), (row, i)
            if row in fb.tweens:
                frame = Image.new('RGBA', fb.frame_size)
                fb.draw_frame(frame, row, i, fb.feet, draws=tween_draws(fb, row, i, .5))
                assert in_bounds(frame), (row, i, 'midpoint')
