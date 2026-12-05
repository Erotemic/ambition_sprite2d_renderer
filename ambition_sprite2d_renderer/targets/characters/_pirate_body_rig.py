"""The pirate family's semantic body rig, read from the declared skeleton.

The joints are ``_pirate_rig.PIRATE_BONES`` with their parents. Each clip
frame uses the same evaluated joints as the paint pass.

A joint's frame is ``translation(point) * rotation(angle)`` of its evaluated
bone, expressed local to its parent. The pirate convention rotates a child's
offset by the child's own world angle; publishing each joint's evaluated world
frame and taking it relative to its parent's frame reproduces every point
exactly, whatever the convention that produced it.

The weapon arm is the FRONT arm, drawn nearer the viewer, so it publishes
``hand_near``. The rig has no hurt parts: its first gameplay reader is the
hand-held muzzle, and adding articulated hurt geometry to the pirates is a
separate decision.
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Dict, List, Mapping, Tuple

from ...authoring.body_rig import BodyRigProduct, JointPose
from . import _pirate_admiral_fighter as _admiral_fighter
from . import _pirate_rig as pirate_rig
from . import _roo_badely_art as roo

if TYPE_CHECKING:
    from ._pirate_common import PiratePose

#: Rows that repeat while their state holds; the rest play once. The
#: admiral's fighter rows name their own loops.
_LOOPING_ROWS = frozenset({"idle", "walk"}) | _admiral_fighter.LOOPS


def clip_loops(name: str) -> bool:
    return name in _LOOPING_ROWS

_ATTACHMENTS = (
    ("hand_near", "front_hand"),
    ("hand_far", "back_hand"),
    ("head", "head"),
)

_ROO_MOUNTS = {
    "front_grip": "front_hand",
    "sword": "front_grip",
    "roo_watch": "hip",
    "roo_string": "hip",
}

_ROO_BINDINGS = {
    "pelvis": "hip",
    "torso": "chest",
    "collar": "chest",
    "face": "head",
    "back_arm_upper": "back_elbow",
    "back_arm_lower": "back_hand",
    "front_arm_upper": "front_elbow",
    "front_arm_lower": "front_hand",
    "left_leg_upper": "left_knee",
    "left_leg_lower": "left_foot",
    "right_leg_upper": "right_knee",
    "right_leg_lower": "right_foot",
    "front_hand": "front_grip",
    "sword": "sword",
    "roo_watch": "roo_watch",
    "roo_string": "roo_string",
}

Affine = Tuple[float, float, float, float, float, float]  # a, b, c, d, tx, ty


def _frame(point: Tuple[float, float], angle_rad: float) -> Affine:
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return (c, s, -s, c, point[0], point[1])


def _inverse(m: Affine) -> Affine:
    a, b, c, d, tx, ty = m
    det = a * d - b * c
    ia, ib, ic, id_ = d / det, -b / det, -c / det, a / det
    return (ia, ib, ic, id_, -(ia * tx + ic * ty), -(ib * tx + id_ * ty))


def _compose(m: Affine, n: Affine) -> Affine:
    a, b, c, d, tx, ty = m
    e, f, g, h, ux, uy = n
    return (
        a * e + c * f,
        b * e + d * f,
        a * g + c * h,
        b * g + d * h,
        a * ux + c * uy + tx,
        b * ux + d * uy + ty,
    )


def body_rig_for_pirate(
    kind: str,
    samples: Mapping[Tuple[str, int], PiratePose],
    fit: Mapping[str, float],
    frame_transform: Mapping[str, float],
    feet: Tuple[float, float],
) -> BodyRigProduct:
    """Place the evaluated skeleton in the rig's space (published pixels from
    the feet).

    Apply the sheet's paint-to-frame fit, then the drawn-to-published
    translation. Use the published feet pixel as the origin. A joint keeps
    its evaluated angle through all three maps.
    """
    from ._pirate_common import LOOKS, rows_of

    dx, dy = float(frame_transform["dx"]), float(frame_transform["dy"])
    is_roo = LOOKS[kind].wallaroo
    bones = [(bone.name, bone.parent) for bone in pirate_rig.PIRATE_BONES]
    if is_roo:
        bones.extend(_ROO_MOUNTS.items())
    clips: Dict[str, tuple] = {}
    for anim, frame_count, duration_ms in rows_of(kind):
        frames: List[List[JointPose]] = []
        for index in range(int(frame_count)):
            sample = samples[(anim, index)]
            joints = sample.joints
            if is_roo:
                grip = pirate_rig.front_grip(joints)
                sword = pirate_rig.sword_frame(grip, sample.channels["weapon"])
                pelvis, _torso = roo.waist_frames(joints)
                watch, coil = roo.gear_frames(pelvis, sample.channels["coat_sway"])
                mounts = (("front_grip", grip), (sword.name, sword), (watch.name, watch), (coil.name, coil))
                joints = {
                    **joints,
                    **{name: pirate_rig.BonePose(frame.at, frame.degrees) for name, frame in mounts},
                }
            world: Dict[str, Affine] = {}
            poses: List[JointPose] = []
            for name, parent in bones:
                evaluated = joints[name]
                point = (
                    (evaluated.point[0] - fit["x0"]) * fit["sx"] + fit["ox"] + dx - feet[0],
                    (evaluated.point[1] - fit["y0"]) * fit["sy"] + fit["oy"] + dy - feet[1],
                )
                world[name] = _frame(point, math.radians(evaluated.angle))
                local = (
                    world[name]
                    if parent is None
                    else _compose(_inverse(world[parent]), world[name])
                )
                a, b, _c, _d, tx, ty = local
                poses.append(JointPose(translation=(tx, ty), rotation=math.atan2(b, a)))
            frames.append(poses)
        clips[anim] = (clip_loops(anim), float(duration_ms) / 1000.0, frames)
    return BodyRigProduct(
        target=kind,
        joints=bones,
        attachments=[(name, joint, (0.0, 0.0)) for name, joint in _ATTACHMENTS],
        clips=clips,
        part_bindings=dict(_ROO_BINDINGS) if is_roo else {},
    )
