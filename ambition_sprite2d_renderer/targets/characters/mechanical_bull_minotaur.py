"""Publish the minotaur form of Mechanical Bull."""

from math import cos, pi, sin, tau

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import frame_phase, smooth_track, smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from . import _mechanical_bull_assembly as assembly
from ._mechanical_bull_assembly import MinotaurMotion


TARGET_NAME = "mechanical_bull_minotaur"
FRAME_SIZE = assembly.FRAME_SIZE
BASE_ROWS = [
    ("idle", 8, 150), ("walk", 16, 75), ("run", 14, 55),
    ("windup", 8, 90), ("attack_side", 16, 72), ("hit", 8, 70),
    ("death", 12, 90), ("death_idle", 1, 180),
    ("transform", assembly.BODY_FRAMES, assembly.FRAME_MS),
]
MIRROR_OF = {f"{row}~mirrored": row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(f"{row}~mirrored", count, ms) for row, count, ms in BASE_ROWS]
LOOPS = {"idle", "walk", "run", "death_idle"}
GAITS = {
    "walk": Gait(stride=46., stance=.66, lift=19.),
    "run": Gait(stride=66., stance=.56, lift=28.),
}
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
        "locomotion.walk": {"animation": "walk", "events": []},
        "locomotion.run": {"animation": "run", "events": []},
        "action.melee.windup": {"animation": "windup", "events": []},
        "action.melee.primary": {"animation": "attack_side", "events": []},
        "combat.hurt": {"animation": "hit", "events": []},
        "combat.death": {"animation": "death", "events": []},
        "transform": {"animation": "transform", "events": []},
    },
}


def motion_at(row, time):
    if row in GAITS:
        gait = GAITS[row]
        far_x, far_lift = gait.foot_offset(time)
        near_x, near_lift = gait.foot_offset(time, .5)
        return MinotaurMotion(
            pelvis=(0., 3. * cos(2. * tau * time)),
            lean=7. if row == "run" else 3.,
            far_foot=(far_x, -far_lift), near_foot=(near_x, -near_lift),
            far_hand=(-far_x * .65, 0.), near_hand=(-near_x * .65, 0.),
        )
    if row == "windup":
        brace = smoothstep(time)
        return MinotaurMotion(
            pelvis=(-10. * brace, 12. * brace), lean=-6. * brace,
            far_hand=(-16. * brace, -12. * brace), near_hand=(-26. * brace, -22. * brace),
        )
    if row == "attack_side":
        brace = smooth_track(time, ((0., 1.), (.21, 1.), (.43, 0.), (1., 0.)))
        strike = smooth_track(time, ((0., 0.), (.21, 0.), (.40, 1.), (.55, .92), (1., 0.)))
        return MinotaurMotion(
            pelvis=(-10. * brace + 17. * strike, 12. * brace), lean=-6. * brace + 16. * strike,
            far_hand=(-16. * brace - 12. * strike, -12. * brace),
            near_hand=(-26. * brace + 85. * strike, -22. * brace - 47. * strike),
        )
    if row == "hit":
        recoil = sin(pi * time)
        return MinotaurMotion(pelvis=(-13. * recoil, 8. * recoil), lean=-12. * recoil)
    if row in ("death", "death_idle"):
        drop = 1. if row == "death_idle" else smoothstep(time)
        return MinotaurMotion(
            pelvis=(14. * drop, 62. * drop), lean=32. * drop,
            near_foot=(18. * drop, 0.), far_hand=(-18. * drop, 18. * drop),
            near_hand=(10. * drop, 18. * drop),
        )
    return MinotaurMotion(pelvis=(0., 1.6 * (1. - cos(tau * time))))


def render_frame(row, index, count):
    face = -1 if row in MIRROR_OF else 1
    base = MIRROR_OF.get(row, row)
    time = frame_phase(index, count, loop=base in LOOPS)
    if base == "transform":
        return assembly.frame_at(time, face)
    return assembly.frame_at(1., face, motion=motion_at(base, time))


def render(out_dir, **opts):
    frame_transform = {}
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
        frame_size=FRAME_SIZE, auto_crop=False, actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w, h: body_metrics_for_box(assembly.BODY_BOX, w, h),
        pose_bodies="authored", mirror_of=MIRROR_OF, parts=True,
        frame_transform_out=frame_transform, tween_rows=[], geometry_tracks=assembly.GEOMETRY_TRACKS,
    )
    parts = publish_rig_flipbook(
        TARGET_NAME, ROWS, render_frame, outputs, frame_transform, out_dir, tween_rows=[],
    )
    products = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [outputs[key] for key in products if outputs.get(key)] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
