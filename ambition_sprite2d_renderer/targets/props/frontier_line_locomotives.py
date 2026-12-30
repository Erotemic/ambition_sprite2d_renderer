"""The locomotives of the Frontier's lines (`_locomotive_liveries.py`).

Each is a person who pulls a train and stands up at a long stop. `idle` is the
locomotive, one round of its wheels, which the game moves by the distance the
train goes. `transform` stands it up, `robot_idle` is it on its feet, and
`revert` folds it again. `robot_walk` is one round of its walk to the other end
of its train, which the game also moves by the distance. `robot_fly` is one that
goes over its train on the jets in its shoes: its soles are `HOVER` over the rail in
the frame, so there is room for the flames. It has a low drawbar for the cars, which the outlaw in
Sprocket Row does not. Its smoke is the game's.
"""
from __future__ import annotations

import math
from functools import partial
from pathlib import Path

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import frame_phase
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ..characters import train_robber_robot as robot, train_robber_transform as transformation
from ..characters._locomotive_liveries import LOCOMOTIVES
from ..characters._western_mechanics import wearing

FRAME_SIZE = transformation.FRAME_SIZE
BODY_BOX = (124., 296., 536., transformation.GROUND + 1.)
#: The distance, in frame pixels, that one round of `idle` rolls.
ROLL = math.tau * transformation.DRIVER_RADIUS
ROBOT_IDLE = next(row for row in robot.BASE_ROWS if row[0] == "idle")
#: A long, low jog. The feet are on the ground for less than half of it, so it
#: covers `WALK` frame pixels with legs of this length.
WALK_GAIT = Gait(stride=112., stance=.42, lift=40.)
WALK = WALK_GAIT.stride / WALK_GAIT.stance
ROWS = [
    ("idle", 24, 40),
    ("transform", transformation.FRAME_COUNT, transformation.FRAME_MS),
    ("robot_idle", *ROBOT_IDLE[1:]),
    ("revert", transformation.FRAME_COUNT, transformation.FRAME_MS),
    ("robot_walk", 16, 50),
    ("robot_fly", 8, 60),
    ("jet_up", 10, 60),
    ("jet_fly", 12, 50),
    ("jet_land", 10, 60),
]
#: How far the soles are over the rail in `robot_fly`, in frame pixels
#: (`flies: (hover_px: ..)` in the game's `platform_looks.ron`).
HOVER = 64.


def walk_at(cycle):
    """It leans in, and its arms go against its legs."""
    (rear_x, rear_lift), (front_x, front_lift) = (WALK_GAIT.foot_offset(cycle, off) for off in (0., .5))
    swing = math.sin(math.tau * (cycle + .04))
    return transformation.TrainMotion(
        lean=7. + 1.5 * math.cos(2 * math.tau * cycle), rear_foot=(rear_x - 6., -rear_lift), front_foot=(front_x - 22., -front_lift),
        near_hand=(6. - 30. * swing, -14. - 10. * abs(swing)), far_hand=(-6. + 30. * swing, -14. - 10. * abs(swing)),
        grip=.65, pressure=.6, squint=.3, gaze=.8)


def fly_at(cycle):
    """It leans into the way it goes. Its knees are bent, its arms are out behind it to
    steer, and it rocks a little on its jets."""
    rock = math.sin(math.tau * cycle)
    return transformation.TrainMotion(
        lean=13. + 1.5 * rock, rear_foot=(-34., -34. + 3. * rock), front_foot=(-52., -58. - 3. * rock),
        near_hand=(-34., -8. + 4. * rock), far_hand=(-40., -20. - 4. * rock), grip=.8, pressure=.8, squint=.4, gaze=.9,
        hover=HOVER, jets=1., jet_phase=cycle)


def jet_pose(row, i, n):
    """Bend the knees against the rail. Reach ahead in flight."""
    cycle = i / n
    t = frame_phase(i, n, loop=False)
    lift = {"jet_up": t, "jet_fly": 1., "jet_land": 1. - t}[row]
    u = max(0., (lift - .25) / .75)
    reach = u * u * (3. - 2. * u)
    bend = math.sin(math.pi * min(1., lift / .65)) ** 2
    rock = math.sin(math.tau * cycle) if row == "jet_fly" else 0.
    return transformation.TrainMotion(
        lean=reach * (25. + 1.6 * rock) + 7. * bend,
        rear_foot=(-48. * reach, -30. * bend - reach * (31. - 3. * rock)),
        front_foot=(-14. * reach, -30. * bend - reach * (56. + 3. * rock)),
        near_hand=(-65. * reach, -(40. + 4. * rock) * reach),
        far_hand=(116. * reach, -(130. - 5. * rock) * reach),
        grip=.7 * reach, pressure=.3 + .6 * lift, squint=.26 + .3 * bend,
        gaze=.35 + .55 * lift, hover=22., vents=min(1., lift * 3.))


def target_name(livery):
    return f"frontier_loco_{livery.name}"


def metadata(livery):
    return {
        "actor": {"character_id": target_name(livery), "display_name": livery.name.replace("_", " ").title()},
        "body": {"body_plan": "Prop", "body_kind": "Wide", "mass_class": "Heavy", "locomotion_hint": "Static",
                 "traits": ["prop", "western", "mechanical", "locomotive", "robot"]},
        "brain": {"default_preset": "stand_still"},
        "actions": {"default_preset": "peaceful"},
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
        "tags": ["prop", "western", "locomotive"],
        "authoring_description": "A locomotive that is a person: it pulls a train on the Frontier, and stands up at a long stop.",
    }


def render_frame(livery, row, i, n):
    with wearing(livery):
        if row == "robot_idle":
            return robot.render_frame("idle", i, n)
        if row == "robot_walk":
            return transformation.frame_at(1., 1, motion=walk_at(i / n))
        if row in {"jet_up", "jet_fly", "jet_land"}:
            return transformation.frame_at(1., 1, motion=jet_pose(row, i, n))
        if row == "robot_fly":
            return transformation.frame_at(1., 1, motion=fly_at(i / n))
        if row == "idle":
            motion = transformation.TrainMotion(crank=360. * i / n, pressure=.6, couples=True)
            return transformation.frame_at(0., 1, motion=motion)
        t = frame_phase(i, n, loop=False)
        return transformation.frame_at(t if row == "transform" else 1. - t, 1, motion=transformation.TrainMotion(couples=True))


def render(livery, out_dir, **opts):
    out_dir, target, draw = Path(out_dir), target_name(livery), partial(render_frame, livery)
    out_dir.mkdir(parents=True, exist_ok=True)
    moved = {}
    outputs = build_sheet(
        target=target, rows=ROWS, render_fn=draw, out_dir=out_dir, frame_size=FRAME_SIZE,
        auto_crop=False, actor_metadata=metadata(livery), parts=True, frame_transform_out=moved, tween_rows=[],
        body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h),
    )
    parts = publish_rig_flipbook(target, ROWS, draw, outputs, moved, out_dir, tween_rows=[])
    products = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [Path(outputs[key]) for key in products if outputs.get(key)] + list(parts.values())


TARGETS = {target_name(one): {"render": partial(render, one), "actor_metadata": metadata(one)} for one in LOCOMOTIVES}
