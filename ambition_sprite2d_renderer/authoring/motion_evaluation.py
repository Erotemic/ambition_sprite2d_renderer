"""Continuous evaluation for the Ambition motion IR.

The motion JSON describes animation in time.  Sprite publication is one backend
that samples that motion; Godot is another frontend that edits it.  Keeping the
evaluator here prevents either backend from turning its own frame/key layout into
the meaning of a clip.
"""
from __future__ import annotations

from dataclasses import replace
import re
from typing import Iterable

from .motion_ir import (
    ClipDefinition,
    MotionLibrary,
    PoseState,
    ScalarKey,
    ScalarTrack,
    Transform2D,
)
from .rig import lerp, lerp_tuple
from .scalar_tracks import Channel, Key, sample_key_span


def _transform_component(transform: Transform2D, component: str) -> float:
    if component == "position.x":
        return transform.position[0]
    if component == "position.y":
        return transform.position[1]
    if component == "rotation_deg":
        return transform.rotation_deg
    if component == "scale.x":
        return transform.scale[0]
    if component == "scale.y":
        return transform.scale[1]
    raise ValueError(f"unknown transform component {component!r}")


def _replace_transform_component(transform: Transform2D, component: str, value: float) -> Transform2D:
    if component == "position.x":
        return replace(transform, position=(value, transform.position[1]))
    if component == "position.y":
        return replace(transform, position=(transform.position[0], value))
    if component == "rotation_deg":
        return replace(transform, rotation_deg=value)
    if component == "scale.x":
        return replace(transform, scale=(value, transform.scale[1]))
    if component == "scale.y":
        return replace(transform, scale=(transform.scale[0], value))
    raise ValueError(f"unknown transform component {component!r}")


def state_target_value(state: PoseState, target: str) -> float:
    """Read one backend-neutral scalar target from a pose state."""

    if target.startswith("root."):
        return _transform_component(state.root, target[len("root.") :])
    match = re.fullmatch(r"bone\.([^.]+)\.(position\.[xy]|rotation_deg|scale\.[xy])", target)
    if match:
        transform = state.bones.get(match.group(1), Transform2D())
        return _transform_component(transform, match.group(2))
    if target.startswith("parameter."):
        return float(state.parameters.get(target[len("parameter.") :], 0.0))
    raise ValueError(f"unknown motion track target {target!r}")


def state_with_target_value(state: PoseState, target: str, value: float) -> PoseState:
    """Return *state* with one backend-neutral scalar target replaced."""

    if target.startswith("root."):
        return replace(state, root=_replace_transform_component(state.root, target[len("root.") :], value))
    match = re.fullmatch(r"bone\.([^.]+)\.(position\.[xy]|rotation_deg|scale\.[xy])", target)
    if match:
        bones = dict(state.bones)
        bone_id = match.group(1)
        bones[bone_id] = _replace_transform_component(
            bones.get(bone_id, Transform2D()), match.group(2), value
        )
        return replace(state, bones=bones)
    if target.startswith("parameter."):
        parameters = dict(state.parameters)
        parameters[target[len("parameter.") :]] = float(value)
        return replace(state, parameters=parameters)
    raise ValueError(f"unknown motion track target {target!r}")


def sample_scalar_track(track: ScalarTrack, at_s: float, *, duration_s: float, loop: bool) -> float:
    keys = [(key.at_s / duration_s, key.value, key.interpolation) for key in track.keys]
    return Channel(*keys).sample(at_s / duration_s, loop)


def _lerp_transform(a: Transform2D, b: Transform2D, weight: float) -> Transform2D:
    return Transform2D(
        position=lerp_tuple(a.position, b.position, weight),
        rotation_deg=lerp(a.rotation_deg, b.rotation_deg, weight),
        scale=lerp_tuple(a.scale, b.scale, weight),
    )


def lerp_pose_state(
    a: PoseState,
    b: PoseState,
    weight: float,
    *,
    bone_ids: Iterable[str] = (),
    parameter_names: Iterable[str] = (),
) -> PoseState:
    """Blend local deltas. Keep rotation winding and fill missing deltas from rest."""
    bones = a.bones.keys() | b.bones.keys() | set(bone_ids)
    parameters = a.parameters.keys() | b.parameters.keys() | set(parameter_names)
    rest = Transform2D()
    return PoseState(
        root=_lerp_transform(a.root, b.root, weight),
        bones={
            name: _lerp_transform(a.bones.get(name, rest), b.bones.get(name, rest), weight)
            for name in sorted(bones)
        },
        parameters={
            name: lerp(a.parameters.get(name, 0.0), b.parameters.get(name, 0.0), weight)
            for name in sorted(parameters)
        },
    )


def sample_pose_backbone(
    library: MotionLibrary,
    clip: ClipDefinition,
    at_s: float,
    *,
    bone_ids: Iterable[str] | None = None,
) -> PoseState:
    """Evaluate a whole-body pose from one pair of keys and one blend weight."""
    if not clip.pose_keys:
        return PoseState()
    keys = [
        Key.with_ease(
            clip.phase_at(key.at_s), library.resolve_pose_key(key), key.interpolation
        )
        for key in clip.pose_keys
    ]
    keys.sort(key=lambda key: key.t)
    bones = set(bone_ids or ())
    parameters: set[str] = set()
    for key in keys:
        bones.update(key.value.bones)
        parameters.update(key.value.parameters)

    before, after, weight = sample_key_span(keys, clip.phase_at(at_s), clip.loop)
    return lerp_pose_state(
        before.value, after.value, weight, bone_ids=bones, parameter_names=parameters
    )


def sample_clip_state(
    library: MotionLibrary,
    clip: ClipDefinition,
    at_s: float,
    *,
    bone_ids: Iterable[str] | None = None,
) -> PoseState:
    """Evaluate an Ambition clip at an arbitrary time in seconds.

    Pose keys form the whole-body backbone.  Independent scalar tracks are
    absolute property curves and replace the corresponding backbone property.
    This is the same composition used by the compatibility renderer projection,
    but it is expressed directly in IR time rather than sprite frame indices.
    """

    state = sample_pose_backbone(library, clip, at_s, bone_ids=bone_ids)
    for track in clip.tracks:
        value = sample_scalar_track(track, at_s, duration_s=clip.duration_s, loop=clip.loop)
        state = state_with_target_value(state, track.target, value)
    return state


def semantic_scalar_targets(bone_ids: Iterable[str]) -> tuple[str, ...]:
    targets = ["root.position.x", "root.position.y"]
    for bone_id in bone_ids:
        targets.extend(
            (
                f"bone.{bone_id}.position.x",
                f"bone.{bone_id}.position.y",
                f"bone.{bone_id}.rotation_deg",
            )
        )
    return tuple(targets)


def pose_backbone_track(
    library: MotionLibrary,
    clip: ClipDefinition,
    target: str,
) -> ScalarTrack:
    return ScalarTrack(
        target=target,
        keys=tuple(
            ScalarKey(
                at_s=key.at_s,
                value=state_target_value(library.resolve_pose_key(key), target),
                interpolation=key.interpolation,
            )
            for key in clip.pose_keys
        ),
    )


def effective_scalar_track(
    library: MotionLibrary,
    clip: ClipDefinition,
    target: str,
) -> ScalarTrack:
    for track in clip.tracks:
        if track.target == target:
            return track
    return pose_backbone_track(library, clip, target)


__all__ = [
    "effective_scalar_track",
    "lerp_pose_state",
    "pose_backbone_track",
    "sample_clip_state",
    "sample_pose_backbone",
    "sample_scalar_track",
    "semantic_scalar_targets",
    "state_target_value",
    "state_with_target_value",
]
