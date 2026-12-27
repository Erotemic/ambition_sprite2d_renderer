"""The Train Robber as the locomotive of the Siding line.

It is the transformation study at the size of the railway: `idle` is the
locomotive, one round of its wheels, which the game moves by the distance the
train goes. `transform` stands it up, `robot_idle` is it on its feet, and
`revert` folds it again. It has a low drawbar for the cars, which the outlaw
in Sprocket Row does not. Its smoke is the game's.
"""
from __future__ import annotations

import math
from pathlib import Path

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import frame_phase
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ..characters import train_robber_robot as robot, train_robber_transform as transformation

TARGET_NAME = "frontier_line_robber"
FRAME_SIZE = transformation.FRAME_SIZE
BODY_BOX = (124., 296., 536., transformation.GROUND + 1.)
#: The distance, in frame pixels, that one round of `idle` rolls.
ROLL = math.tau * transformation.DRIVER_RADIUS
ROBOT_IDLE = next(row for row in robot.BASE_ROWS if row[0] == "idle")
ROWS = [
    ("idle", 24, 40),
    ("transform", transformation.FRAME_COUNT, transformation.FRAME_MS),
    ("robot_idle", *ROBOT_IDLE[1:]),
    ("revert", transformation.FRAME_COUNT, transformation.FRAME_MS),
]
ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "The Siding line's locomotive"},
    "body": {"body_plan": "Prop", "body_kind": "Wide", "mass_class": "Heavy", "locomotion_hint": "Static",
             "traits": ["prop", "western", "mechanical", "locomotive", "robot"]},
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
    "tags": ["prop", "western", "locomotive"],
    "authoring_description": "A locomotive that is a robot: it pulls the passenger train, and stands up at the end of its line.",
}


def render_frame(row, i, n):
    if row == "robot_idle":
        return robot.render_frame("idle", i, n)
    if row == "idle":
        t = i / n
        return transformation.frame_at(0., 1, motion=transformation.TrainMotion(crank=360. * t, pressure=.6, couples=True))
    t = frame_phase(i, n, loop=False)
    return transformation.frame_at(t if row == "transform" else 1. - t, 1, motion=transformation.TrainMotion(couples=True))


def render(out_dir, **opts):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    moved = {}
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE,
        auto_crop=False, actor_metadata=ACTOR_METADATA, parts=True, frame_transform_out=moved, tween_rows=[],
        body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h),
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, outputs, moved, out_dir, tween_rows=[])
    products = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [Path(outputs[key]) for key in products if outputs.get(key)] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
