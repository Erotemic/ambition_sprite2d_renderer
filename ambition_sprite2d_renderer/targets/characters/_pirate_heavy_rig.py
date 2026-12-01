"""The skeleton of a pirate heavy.

A pose says where the pelvis is, how far she leans and turns, where each hand
and each foot must be, and which way each elbow bends. :func:`evaluate` makes
the joints from it: the shoulders and the head ride the lean of the torso, and
two-bone IK puts the elbows and the knees.

Every point is in the frame of the body: the origin is the ground between her
feet, +x is the way she faces, +y is down. ``PirateHeavyJoints.world`` takes a
point to the work frame. Angles are screen degrees, clockwise positive. Sizes
are work pixels (before the supersample).

A variant changes the skeleton through its ``VariantSpec``: ``shoulder`` is the
width of the shoulders and ``tall`` is the length of the torso and the legs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import partial
from typing import Tuple

from ...authoring.rig import add, rotate_point, two_bone_ik_points

Point = Tuple[float, float]

#: The lengths of the bones, for a variant whose ``tall`` is 1.
UPPER_ARM = 34.0
FOREARM = 32.0
THIGH = 25.0
SHIN = 25.0
#: The pelvis above the ground, and the shoulders above the pelvis.
HIP_Y = -56.0
CHEST = 56.0
#: Half the width of the shoulders, square to the camera.
SHOULDER = 42.0
#: The cleaver from the lead hand: back to the pommel, forward to the tip.
HAFT_BACK = 36.0
HAFT_FRONT = 106.0
#: The ankle above the ground.
ANKLE = 8.0


_solve_limb = partial(two_bone_ik_points, fold_margin=0.5, extension_margin=0.5)


@dataclass(frozen=True)
class PirateHeavyJoints:
    """The joints of one posed frame, in the frame of the body."""

    stance: Point  # where she stands in the work frame: the root of a pose that does not move it
    root: Point  # the origin of the body, in the work frame
    body_rot: float  # the whole body about its origin (the fall)
    pelvis: Point
    lean: float
    shoulder_half: float  # half the width of the shoulders, as turned
    chest_x: float  # where the middle of the chest is drawn (she is a little turned)
    head: Point
    head_rot: float
    left_shoulder: Point
    left_elbow: Point
    left_hand: Point
    right_shoulder: Point
    right_elbow: Point
    right_hand: Point  # the lead hand: the grip of the cleaver
    weapon: float  # the degrees of the haft
    left_hip: Point
    left_knee: Point
    left_ankle: Point
    right_hip: Point
    right_knee: Point
    right_ankle: Point

    def world(self, p: Point) -> Point:
        return add(self.root, rotate_point(p, self.body_rot))


def evaluate(pose, spec, work_w: float, work_h: float) -> PirateHeavyJoints:
    """The joints of ``pose`` for the variant ``spec``. ``work_w``/``work_h``
    are the size of the work frame: the stance is at a fixed part of it."""
    tall = spec.tall
    # on a whole pixel: see the boot painter
    stance = (float(round(work_w * 0.46)), float(round(work_h * 0.67)))
    root = (stance[0] + pose.root[0], stance[1] + pose.root[1])
    pelvis = (pose.pelvis[0], pose.pelvis[1] * tall)
    lean = pose.lean
    half = SHOULDER * spec.shoulder * (1.0 - 0.3 * pose.twist)
    chest_x = 5.0 + 5.0 * pose.twist
    chest = add(pelvis, rotate_point((0.0, -CHEST * tall), lean))
    right_shoulder = add(chest, rotate_point((half, 2.0), lean))
    left_shoulder = add(chest, rotate_point((-half, 2.0), lean))
    head = add(chest, rotate_point((pose.head_dx + chest_x * 0.6, -31.0 * (0.4 + 0.6 * spec.head)), lean * 0.7))

    right_target = (pose.r_hand[0], pose.r_hand[1] * tall)
    right_elbow, right_hand = _solve_limb(right_shoulder, right_target, UPPER_ARM, FOREARM, bend=-pose.r_bend)
    left_target = (pose.l_hand[0], pose.l_hand[1] * tall)
    if pose.two_hand:
        # The far hand takes the haft behind the lead hand, as near to it as
        # the arm reaches.
        along = rotate_point((1.0, 0.0), pose.weapon)
        for back in (24.0, 28.0, 32.0, HAFT_BACK - 2.0):
            left_target = add(right_hand, (-back * along[0], -back * along[1]))
            if math.hypot(left_target[0] - left_shoulder[0], left_target[1] - left_shoulder[1]) <= UPPER_ARM + FOREARM - 1.0:
                break
    left_elbow, left_hand = _solve_limb(left_shoulder, left_target, UPPER_ARM, FOREARM, bend=-pose.l_bend)

    left_hip = add(pelvis, (-16.0, 3.0))
    right_hip = add(pelvis, (16.0, 3.0))
    left_ankle = (pose.l_foot[0], -ANKLE - pose.l_foot[1])
    right_ankle = (pose.r_foot[0], -ANKLE - pose.r_foot[1])
    # Keep the authored ankles for floor contact. Bend the knees out.
    left_knee, _ = _solve_limb(left_hip, left_ankle, THIGH * tall, SHIN * tall, bend=-1.0)
    right_knee, _ = _solve_limb(right_hip, right_ankle, THIGH * tall, SHIN * tall, bend=1.0)

    return PirateHeavyJoints(
        stance=stance,
        root=root,
        body_rot=pose.body_rot,
        pelvis=pelvis,
        lean=lean,
        shoulder_half=half,
        chest_x=chest_x,
        head=head,
        head_rot=lean * 0.45 + pose.head_tilt,
        left_shoulder=left_shoulder,
        left_elbow=left_elbow,
        left_hand=left_hand,
        right_shoulder=right_shoulder,
        right_elbow=right_elbow,
        right_hand=right_hand,
        weapon=pose.weapon,
        left_hip=left_hip,
        left_knee=left_knee,
        left_ankle=left_ankle,
        right_hip=right_hip,
        right_knee=right_knee,
        right_ankle=right_ankle,
    )


__all__ = ["PirateHeavyJoints", "evaluate"]
