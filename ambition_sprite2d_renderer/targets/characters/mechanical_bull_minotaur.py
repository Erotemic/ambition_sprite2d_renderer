"""Publish the minotaur form of Mechanical Bull."""

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import frame_phase
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from . import mechanical_bull_transform as transformation


TARGET_NAME = "mechanical_bull_minotaur"
FRAME_SIZE = transformation.FRAME_SIZE
BASE_ROWS = [("idle", 1, 140), ("transform", transformation.BODY_FRAMES, transformation.FRAME_MS)]
MIRROR_OF = {f"{row}~mirrored": row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(f"{row}~mirrored", count, ms) for row, count, ms in BASE_ROWS]
TRAITS = ["western", "mechanical", "bull", "minotaur", "wrf"]
ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Mechanical Bull (Minotaur Form)"},
    "body": {"body_plan": "Biped", "body_kind": "Standard", "mass_class": "Heavy",
             "locomotion_hint": "Walk", "traits": TRAITS},
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": TRAITS,
    "authoring_description": "The upright form of Mechanical Bull. The chassis unfolds into a minotaur.",
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "transform": {"animation": "transform", "events": []},
    },
}


def render_frame(row, index, count):
    face = -1 if row in MIRROR_OF else 1
    base = MIRROR_OF.get(row, row)
    time = 1.0 if base == "idle" else frame_phase(index, count, loop=False)
    return transformation.frame_at(time, face)


def render(out_dir, **opts):
    frame_transform = {}
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
        frame_size=FRAME_SIZE, auto_crop=False, actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w, h: body_metrics_for_box(transformation.BODY_BOX, w, h),
        pose_bodies="authored", mirror_of=MIRROR_OF, parts=True,
        frame_transform_out=frame_transform, tween_rows=[],
    )
    parts = publish_rig_flipbook(
        TARGET_NAME, ROWS, render_frame, outputs, frame_transform, out_dir, tween_rows=[],
    )
    return list(filter(None, (outputs.get(key) for key in (
        "spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent",
    )))) + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
