"""Foldweaver locomotion swaps anatomical endpoints without sliding its anchor."""
import math

import pytest

from ambition_sprite2d_renderer.targets.characters import foldweaver as a


@pytest.mark.parametrize('fast', [False, True])
def test_each_end_rolls_over_a_stationary_anchor(fast):
    span = a.SLINKY_SPAN
    for half in (0, 1):
        planted_world = []
        free_world = []
        lifts = []
        for i in range(100):
            u = i / 100
            phase = (half + u) / 2
            transfer = a.slinky_transfer(phase, fast)
            assert transfer.moving_fore == bool(half)
            # t is anatomical: 0 = rear pad, 1 = fore pad.
            anchor = a.slinky_spine(transfer, 0. if half else 1.)
            free = a.slinky_spine(transfer, 1. if half else 0.)
            origin = (half + u) * span
            planted_world.append(anchor[0] + origin)
            free_world.append(free[0] + origin)
            assert anchor[1] == pytest.approx(a.GROUND - 22.)
            assert free[1] <= anchor[1] + 1e-9
            lifts.append(anchor[1] - free[1])
        assert max(planted_world) - min(planted_world) < 1e-9
        assert free_world[0] == pytest.approx(planted_world[0] - span)
        assert free_world[-1] == pytest.approx(planted_world[0] + span, abs=.01)
        assert all(x <= y + 1e-9 for x, y in zip(free_world, free_world[1:]))
        assert max(lifts) >= span


@pytest.mark.parametrize('fast', [False, True])
def test_arch_compresses_and_unfurls_without_a_pose_jump(fast):
    def points(phase):
        tr = a.slinky_transfer(phase, fast)
        return [a.slinky_spine(tr, i / a.N) for i in range(a.N + 1)]

    for seam in (.5, 1.):
        for x, y in zip(points(seam - 1e-7), points(seam)):
            assert math.dist(x, y) < 1e-3
    def length(pts):
        return sum(math.dist(x, y) for x, y in zip(pts, pts[1:]))
    rest = length(points(0))
    assert length(points(.25)) < .7 * rest
    assert length(points(.75)) < .7 * rest
    assert length(points(.5)) == pytest.approx(rest)


@pytest.mark.parametrize('fast', [False, True])
def test_locomotion_is_planar_and_head_inverts(fast):
    for facing in (-1., 1.):
        for i in range(200):
            phase=i/200
            tr=a.slinky_transfer(phase,fast)
            assert len(a.slinky_spine(tr,.72)) == 2
            roll=a.head_roll(tr,facing)
            assert 0 <= roll*facing < 360
        assert a.head_roll(a.slinky_transfer(0.,fast),facing) == 0.
        assert a.head_roll(a.slinky_transfer(.5,fast),facing) == 180.*facing
        assert a.head_roll(a.slinky_transfer(.25,fast),facing) == 90.*facing
        assert a.head_roll(a.slinky_transfer(.75,fast),facing) == 270.*facing
        # The angular orientation is continuous across the loop boundary.
        for seam in (.5, 1.):
            u=a.head_roll(a.slinky_transfer(seam-1e-7,fast),facing)
            v=a.head_roll(a.slinky_transfer(seam,fast),facing)
            assert abs((u-v+180)%360-180)<1e-3
