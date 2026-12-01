"""The shared point and angle interfaces describe the same two-bone chain."""

import math

import pytest

from ambition_sprite2d_renderer.authoring.rig import add, two_bone_ik_weighted_bend, vec
from ambition_sprite2d_renderer.authoring.skeleton import (
    two_bone_aim,
    two_bone_ik,
    two_bone_ik_points,
)


@pytest.mark.parametrize("bend", [-1.0, 1.0])
@pytest.mark.parametrize("target", [(3, 12), (100, 0), (0, 0), (0, 1)])
def test_point_interface_matches_angle_interface(bend, target):
    root = (0.0, 0.0)
    upper, lower = 10.0, 8.0
    a1, a2 = two_bone_ik(root, target, upper, lower, bend=bend)
    joint, tip = two_bone_ik_points(root, target, upper, lower, bend=bend)
    assert joint == pytest.approx(add(root, vec(upper, a1)))
    assert tip == pytest.approx(add(joint, vec(lower, a2)))
    assert math.dist(root, joint) == pytest.approx(upper)
    assert math.dist(joint, tip) == pytest.approx(lower)
    expected_reach = max(2.0 + 1e-6, min(18.0 - 1e-6, math.dist(root, target)))
    assert math.dist(root, tip) == pytest.approx(expected_reach)


@pytest.mark.parametrize("bend", [-1.0, 1.0])
@pytest.mark.parametrize("target,reach", [((0, 15), 15), ((0, 100), 17.8), ((0, .5), 2.1)])
def test_authored_reach_margins_and_bend(bend, target, reach):
    root = (0.0, 0.0)
    joint, tip = two_bone_ik_points(
        root, target, 10.0, 8.0, bend=bend,
        fold_margin=.1, extension_margin=.2,
    )
    assert tip == pytest.approx((0.0, reach), abs=1e-9)
    assert joint[0] * bend > 0
    assert math.dist(root, joint) == pytest.approx(10.0)
    assert math.dist(joint, tip) == pytest.approx(8.0)


def test_joint_hint_and_lower_segment_can_aim_at_an_unreachable_goal():
    root = (0., 0.)
    target = (100., 0.)
    upper, lower = 10., 8.
    joint, aimed_tip = two_bone_aim(root, target, upper, lower, (2., 5.))
    ik_joint, clamped_tip = two_bone_ik_points(
        root, target, upper, lower, pole=(2., 5.), fold_margin=.001, extension_margin=.001,
    )

    assert joint == ik_joint
    assert joint[1] > 0.
    assert math.dist(root, joint) == pytest.approx(upper)
    assert math.dist(joint, aimed_tip) == pytest.approx(lower)
    assert math.dist(joint, aimed_tip) + math.dist(aimed_tip, target) == pytest.approx(math.dist(joint, target))
    assert clamped_tip[1] == 0.
    assert aimed_tip[1] > clamped_tip[1]


@pytest.mark.parametrize("bend", [-1., 1.])
def test_collinear_pole_uses_the_authored_bend(bend):
    joint, tip = two_bone_ik_points((3., 2.), (3., 14.), 10., 8., bend, pole=(0., -1.))
    assert (joint[0] - 3.) * bend > 0.
    assert tip == (3., 14.)


def test_weighted_bend_moves_only_the_joint_across_the_aim_line():
    root = (3.0, 4.0)
    aim = (0.0, 20.0)
    full, tip = two_bone_ik_weighted_bend(root, aim, 10.0, 8.0, 1.0, extension_margin=0.5)
    reduced, reduced_tip = two_bone_ik_weighted_bend(root, aim, 10.0, 8.0, -0.25, extension_margin=0.5)

    assert full[0] > root[0]
    assert reduced[0] - root[0] == pytest.approx(-0.25 * (full[0] - root[0]))
    assert reduced[1] == full[1]
    assert reduced_tip == tip == (3.0, 21.5)
