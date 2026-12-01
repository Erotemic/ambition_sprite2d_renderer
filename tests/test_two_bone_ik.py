import math

import pytest

from ambition_sprite2d_renderer.authoring.rig import (
    add, two_bone_ik, two_bone_ik_points, two_bone_ik_spatial, vec,
)
from ambition_sprite2d_renderer.targets.characters._stage_kit import joint


@pytest.mark.parametrize("target", [(17.0, 12.8), (18.0, 29.0), (4.8, 7.2), (4.8, 7.0)])
def test_points_and_angles_share_the_same_chain(target):
    root = (4.8, 7.0)
    upper, lower = 8.0, 6.0
    lengths = (upper, lower)
    middle, tip = two_bone_ik_points(root, target, *lengths)
    upper_deg, lower_deg = two_bone_ik(root, target, *lengths)
    assert middle == pytest.approx(add(root, vec(upper, upper_deg)))
    assert tip == pytest.approx(add(middle, vec(lower, lower_deg)))
    assert math.dist(root, middle) == pytest.approx(upper)
    assert math.dist(middle, tip) == pytest.approx(lower)
    goal_distance = math.dist(root, target)
    closest, farthest = abs(upper - lower) + 1e-6, upper + lower - 1e-6
    assert math.dist(root, tip) == pytest.approx(max(closest, min(farthest, goal_distance)))
    if closest <= goal_distance <= farthest:
        assert tip == target


@pytest.mark.parametrize("bend", [-0.4, 0.0, 0.6])
def test_stage_bend_blends_middle_and_keeps_reachable_tip(bend):
    root, goal = (20.0, 10.0), (20.0, 30.0)
    right, tip = joint(root, goal, 6.0, 5.0, -1.0)
    left, _ = joint(root, goal, 6.0, 5.0, 1.0)
    blend, blend_tip = joint(root, goal, 6.0, 5.0, bend)

    assert left[0] < root[0] < right[0]
    assert math.dist(root, tip) == pytest.approx(6.0 + 5.0 - 0.05)
    assert blend_tip == tip
    fraction = (1.0 + bend) / 2.0
    assert blend == pytest.approx(tuple((1.0 - fraction) * a + fraction * b for a, b in zip(right, left)))


@pytest.mark.parametrize(
    ("target", "pole", "reach"),
    [
        ((4., 6., 13.), (1., -1., 0.), None),
        ((4., 6., 32.), (1., -1., 0.), 13.5),
        ((4., 6., 8.2), (0., 0., 1.), 2.5),
        ((4., 6., 8.), (0., 0., 0.), 2.5),
    ],
)
def test_spatial_chain_keeps_lengths_and_bends_toward_pole(target, pole, reach):
    root = (4., 6., 8.)
    joint, tip = two_bone_ik_spatial(
        root, target, 8., 6., pole, fold_margin=.5, extension_margin=.5,
    )
    assert math.dist(root, joint) == pytest.approx(8.)
    assert math.dist(joint, tip) == pytest.approx(6.)
    if reach is None:
        assert tip == target
        assert joint[0] > root[0] and joint[1] < root[1]
    else:
        assert math.dist(root, tip) == pytest.approx(reach)
