"""The second fist follows the item the solved near hand actually holds."""
from __future__ import annotations

import math

import pytest

from ambition_sprite2d_renderer.authoring.rigdoc import RigDocument
from ambition_sprite2d_renderer.chargen.geometry import VIEW_BY_KEY
from ambition_sprite2d_renderer.chargen.motion import Clip, Kit, WRIST_LIMIT, _solve_frames, _world
from ambition_sprite2d_renderer.chargen.pose3d import ITEM_REST_ANGLE, ViewSolver
from ambition_sprite2d_renderer.chargen.rig import PX_PER_CM, draw_views, view_document
from ambition_sprite2d_renderer.chargen.spec import generate


def _angle_delta(a, b):
    return (a - b + 180.) % 360. - 180.


@pytest.mark.parametrize("base", ["slim_female", "average_male", "heavy_male"])
def test_two_hand_grip_follows_the_item_after_the_near_wrist_is_clamped(base, tmp_path):
    spec = generate(base, 13, {"outfit": {"outer": "none"}})
    view = VIEW_BY_KEY["side"]
    fig, drawn = draw_views(spec, [view])
    raw = view_document(spec, fig, drawn[0], tmp_path / "probe.svg", tmp_path)
    kit = Kit(fig)
    span_cm = .25 * kit.A
    # This compact target is reachable by both arms, but its requested item
    # direction would turn the near wrist farther than the shared rig allows.
    # The visible item must follow the clamped hand, and the other fist must
    # close on that item rather than the unattained requested direction.
    pose = kit.pose(rh=kit.hand("right", .25, -.2, .1, item=-150., two_hand=span_cm),
                    lh=kit.hand("left", .2, .3, .1))
    solver = ViewSolver(fig, view, raw, PX_PER_CM)
    requested_angle = solver.solve(pose)["near_hand_item"]
    frame = _solve_frames(Clip("probe", 1, 100, False, [(0., pose)]), solver)[0]
    raw["clips"] = {"probe": {"frames": 1, "duration_ms": 100, "loop": False,
                              "channels": {key: {"const": value} for key, value in frame.items()}}}
    world, _ = RigDocument(raw).solve("probe", 0.)
    rest = next(part for part in raw["parts"] if part["name"] == "near_hand")["rest_angle"]
    actual_angle = world["near_grip"].angle - rest - ITEM_REST_ANGLE
    assert abs(_angle_delta(actual_angle, requested_angle)) > 30.
    near_follow = _world("near_hand", frame, solver)[0]
    assert abs(_angle_delta(frame["near_hand_pitch"], near_follow)) == pytest.approx(WRIST_LIMIT)

    near, far = world["near_grip"].origin, world["far_grip"].origin
    along = (math.cos(math.radians(actual_angle)), math.sin(math.radians(actual_angle)))
    gap = (far[0] - near[0], far[1] - near[1])
    off_line = abs(gap[0] * along[1] - gap[1] * along[0])
    assert off_line < .75  # under one logical pixel, across body proportions
    assert .5 * span_cm * PX_PER_CM < math.dist(near, far) <= span_cm * PX_PER_CM + .75

    far_chain = solver.chains["far_hand"]
    shoulder, wrist = world[far_chain["upper"]].origin, world[far_chain["end"]].origin
    reach = solver.bone_len[far_chain["upper"]] + solver.bone_len[far_chain["lower"]]
    assert math.dist(shoulder, wrist) <= reach + 1e-6
    far_follow = _world("far_hand", frame, solver)[0]
    assert abs(_angle_delta(frame["far_hand_pitch"], far_follow)) <= WRIST_LIMIT + 1e-6
