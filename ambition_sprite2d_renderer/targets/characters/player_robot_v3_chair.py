"""Chair poses for Scout. Lift the boots as Scout settles on the stool."""

from __future__ import annotations

import math

from ...authoring.rigdoc import RigDocument
from .player_robot_v3_body import SIDES, Arm, RigBody, WorldPose, write_frames

ROWS = ("chair_sit_down", "chair_sit_idle", "chair_stand_up")


def author_chair(doc: RigDocument) -> None:
    body = RigBody(doc)
    for row in ROWS:
        count = int(doc.clips[row]["frames"])
        frames = []
        for index in range(count):
            progress = index / (count - 1)
            if row == "chair_stand_up":
                progress = 1.0 - progress
            if row == "chair_sit_idle":
                progress = 1.0
            amount = progress * progress * (3.0 - 2.0 * progress)
            glance = math.sin(math.tau * index / count) if row == "chair_sit_idle" else 0.0
            ankles = {}
            arms = {}
            for side, reach in zip(SIDES, (7.0, 10.0)):
                ankle_x, ankle_y = body.ankle_rest[side]
                ankles[side] = ((ankle_x + reach * amount, ankle_y - 17.0 * amount), body.foot_rest[side])
                rest = body.arm_rest[side]
                arms[side] = Arm(rest.upper - 14.0 * amount, rest.lower - 23.0 * amount)
            pose = WorldPose(
                root_x=-4.0 * amount,
                root_y=-9.0 * amount + 4.0 * math.sin(math.pi * progress),
                torso=6.0 * amount + 5.0 * math.sin(math.pi * progress),
                head=2.8 * glance,
                arms=arms,
                ankles=ankles,
            )
            frames.append(body.channels(pose))
        write_frames(doc, row, {key: [frame[key] for frame in frames] for key in frames[0]
                               if not key.startswith("_")})
