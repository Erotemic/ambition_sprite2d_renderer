"""Eternal Cosmic Mary-O: her ultimate form, and the transformation into it.

Two targets. ``mary_o_v2_cosmic``: the rows of her grown forms, with wings
that beat in a jump and that hold the air in a fall, and the row
``transform``, the transformation from her fire form in 36 frames. The sheet
is of the form arrived at, as each transition of Mary-O is.
``mary_o_v2_cosmic_fighter``: her Smash skin, the form in every row of the
tall fighter's sheet (``mary_o_v2_tall``).

The painter is :mod:`._mary_o_v2_cosmic_art`. Each frame is drawn on one
stage, large enough for the transformation; the sheet builder packs each
frame to what is drawn in it, so the room is not paid for in the page.
"""

from __future__ import annotations

import copy
import dataclasses
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import lerp_clamped
from ...authoring.sheet_build import build_sheet
from . import _mary_o_v2_model as M
from ._mary_o_v2_cosmic_art import _RIG_INSET, COSMIC_FORM, OUT, S, Look, Pose, Stage, frame
from .mary_o_v2 import _actor_metadata

TARGET = "mary_o_v2_cosmic"
LABEL_WIDTH = M.LABEL_WIDTH

#: The canvas of each frame: room for her wings over her head and behind
#: her, and, in the transformation, for the star that comes down, for the
#: column of light, and for the star behind her last pose.
STAGE = Stage(w=72, h=84, ox=24.0, oy=38.0)

TRANSFORM_FRAMES = 36
TRANSFORM_FRAME_MS = 95
#: Her way out of the form (`detransformation`).
LEAVE_ROW = "shrink"
LEAVE_FRAMES = 24
LEAVE_FRAME_MS = 95

ROWS: List[Tuple[str, int, int]] = [
    ("idle", 4, 180),
    ("death", 1, 120),
    ("walk", 3, 95),
    # A jump is one beat of her wings: up, hard down, and back. The row goes
    # round while she rises, so a line of jumps in the air is a flight.
    ("jump", 8, 70),
    ("fall", 2, 140),
    ("skid", 1, 110),
    ("crouch", 1, 120),
    ("crouch_walk", 3, 110),
    ("crouch_jump", 1, 120),
    ("climb", 2, 120),
    ("swim", 6, 100),
    ("shoot", 3, 60),
    # The transformation, from her fire form. The game holds her in this row
    # for as long as it takes to draw (`cosmic.rs`).
    ("transform", TRANSFORM_FRAMES, TRANSFORM_FRAME_MS),
    # Her way out of the form. The picture is of this form, so the row is on
    # this sheet, the sheet of the form she leaves: the game plays it and then
    # changes her character (`cosmic.rs`). It ends in light, so each form she
    # can come back to follows it.
    (LEAVE_ROW, LEAVE_FRAMES, LEAVE_FRAME_MS),
    ("transform_small", TRANSFORM_FRAMES, TRANSFORM_FRAME_MS),
    ("transform_tall", TRANSFORM_FRAMES, TRANSFORM_FRAME_MS),
    ("shrink_small", LEAVE_FRAMES, LEAVE_FRAME_MS),
    ("shrink_tall", LEAVE_FRAMES, LEAVE_FRAME_MS),
]

#: Her Smash skin of the tall fighter (`mary_o_tall`): every row of its
#: sheet, so each move of its kit has a picture in this form. A look only:
#: her kit is the tall fighter's.
FIGHTER_TARGET = "mary_o_v2_cosmic_fighter"
FIGHTER_ROWS: List[Tuple[str, int, int]] = list(M.TALL_FORM.rows)

POSES: Dict[str, List[Pose]] = M.poses_for_form(COSMIC_FORM)

#: The beat of her wings in a jump: `(beat, fan, sway of her hair)`.
WING_BEAT = ((-22, 1.2, -0.6), (-34, 1.3, -1.0), (14, 1.0, 0.4), (58, 0.72, 1.6), (74, 0.6, 1.9), (46, 0.8, 1.0), (16, 0.95, 0.3), (0, 1.0, 0.0))


def look_for(animation: str, frame_idx: int) -> Look:
    """Her look in one frame of a row of the form."""
    poses = POSES.get(animation) or POSES["jump" if animation == "fall" else "idle"]
    pose = poses[frame_idx % len(poses)]
    if animation == "idle":
        breath = (0.0, 0.5, 1.0, 0.5)[frame_idx % 4]
        return Look(pose=pose, anim=animation, beat=-7.0 * breath, sway=0.5 * breath, crown=(0.4 * breath, 1.0, -90.0))
    if animation == "jump":
        beat, fan, sway = WING_BEAT[frame_idx % len(WING_BEAT)]
        return Look(pose=pose, anim=animation, beat=beat, fan=fan, sway=sway)
    if animation == "fall":
        # Her wings are wide and high, and they hold the air: she comes down slowly.
        return Look(pose=pose, anim="jump", beat=(-24.0, -19.0)[frame_idx % 2], fan=1.28, sway=-1.2)
    if animation in ("walk", "crouch_walk", "climb", "swim"):
        swing = (1.0, 0.0, -1.0, 0.0)[frame_idx % 4]
        return Look(pose=pose, anim=animation, beat=4.0 * swing, sway=0.4 * swing)
    if animation in ("crouch", "crouch_jump"):
        # Her wings are closed at her back: she is as small as she can be.
        return Look(pose=pose, anim=animation, beat=34.0, fan=0.6)
    return Look(pose=pose, anim=animation)


def transformation(base_form: M.FormSpec = M.FIRE_FORM) -> List[Look]:
    """Draw the change from one base form to the cosmic form."""
    looks: List[Look] = []
    reach = Pose(bob=-0.4, arm_front_angle=165, arm_back_angle=-12, leg_front_angle=4, leg_back_angle=-4)
    # 1. The call: she lifts her hand, and the star comes down to her in a column of light.
    for i in range(6):
        t = i / 5
        looks.append(Look(cosmic=False, pose=Pose(bob=-0.4 * t, arm_front_angle=lerp_clamped(15, 165, t), arm_back_angle=lerp_clamped(0, -12, t)),
                          crown=(lerp_clamped(34, 9, t), lerp_clamped(0.6, 1.1, t), -90 + i * 24), column=t, lift=lerp_clamped(0, 1.5, t)))
    # 2. Light: she is a figure of light, and she turns one time about.
    for i, spin in enumerate((1.0, 0.45, -0.45, -1.0, -0.45, 0.45)):
        looks.append(Look(cosmic=i >= 3, hair=0, wing=0, ring=0, pose=reach, light=min(1.0, 0.55 + i * 0.45), spin=spin,
                          crown=(9, 1.1, -90 + (6 + i) * 24), column=1.0, lift=lerp_clamped(1.5, 5, i / 5), wing_boost=0.9 if i < 3 else 0.0))
    # 3. The gown: a ring of light goes up her, and under it she is the new form.
    for i in range(5):
        t = i / 4
        looks.append(Look(hair=0, wing=0, ring=0, pose=reach, light=1.0, reveal=t * 0.86, sweep=t * 0.9, crown=(9, 1.1, -90 + (12 + i) * 24), column=1.0, lift=5))
    # 4. Her hair: out and down, in three steps.
    for i, t in enumerate((0.35, 0.75, 1.0)):
        looks.append(Look(hair=t, wing=0, ring=0, sway=-1.5 + i * 0.6, pose=Pose(bob=-0.4, arm_front_angle=lerp_clamped(165, 120, t), arm_back_angle=-12),
                          crown=(9, 1.1, -90 + (17 + i) * 24), column=lerp_clamped(1.0, 0.6, t), lift=5))
    # 5. The ring, and the star comes down on her head.
    for i, t in enumerate((0.34, 0.67, 1.0)):
        looks.append(Look(wing=0, ring=t, pose=Pose(bob=-0.4, arm_front_angle=lerp_clamped(120, 60, t), arm_back_angle=-12),
                          crown=(lerp_clamped(9, 0, t), lerp_clamped(1.1, 1.0, t), -90 + (20 + i) * 24 * (1 - t)), column=lerp_clamped(0.6, 0.25, t), lift=5))
    # 6. Her wings: from closed at her back to open over her head.
    for i, (size, beat, fan) in enumerate(((0.35, 62, 0.45), (0.65, 40, 0.7), (0.9, 8, 1.0), (1.0, -26, 1.25))):
        looks.append(Look(wing=size, beat=beat, fan=fan, pose=Pose(bob=-0.4, arm_front_angle=lerp_clamped(60, 30, i / 3), arm_back_angle=lerp_clamped(-12, -30, i / 3)), column=lerp_clamped(0.25, 0.0, i / 3), lift=5))
    # 7. The pose: her hand up, her wings wide, and a star behind her.
    final = Pose(bob=-0.8, body_lean=0.3, arm_front_angle=152, arm_back_angle=-46, leg_front_angle=16, leg_back_angle=-12)
    for i, (burst, beat, fan) in enumerate(((0.55, -30, 1.3), (1.0, -34, 1.35), (1.0, -30, 1.3), (0.9, -26, 1.28), (0.6, -22, 1.2))):
        looks.append(Look(pose=final, anim="jump", beat=beat, fan=fan, burst=burst, burst_turn=i * 7.5, lift=5 + (1.0 if i in (1, 2) else 0.0), sway=-0.8))
    # 8. She comes down to the ground, and her wings come to rest. The last
    # frame is the first frame of her idle.
    for i in range(4):
        t = (i + 1) / 4
        if i == 3:
            looks.append(look_for("idle", 0))
            break
        looks.append(Look(pose=Pose(bob=-0.8 * (1 - t), arm_front_angle=lerp_clamped(152, 10, t), arm_back_angle=lerp_clamped(-46, 0, t)), beat=lerp_clamped(-22, 0, t), fan=lerp_clamped(1.2, 1.0, t), lift=lerp_clamped(5, 0, t), sway=lerp_clamped(-0.8, 0, t)))
    assert len(looks) == TRANSFORM_FRAMES, len(looks)
    return [dataclasses.replace(look, base_form=base_form,
            wing_boost=look.wing_boost if base_form.magic_stage >= 2 else 0.0) for look in looks]


def detransformation(base_form: M.FormSpec = M.FIRE_FORM) -> List[Look]:
    """Remove the cosmic features, then reveal the selected base form."""
    looks: List[Look] = []
    rest = Pose(bob=-0.2, arm_front_angle=8, arm_back_angle=0)
    low = Pose(bob=-0.4, arm_front_angle=-18, arm_back_angle=14, leg_front_angle=3, leg_back_angle=-3)
    # 1. Her wings close at her back, and she comes off the ground.
    for i, (beat, fan) in enumerate(((18, 0.9), (44, 0.65), (62, 0.45))):
        looks.append(Look(pose=rest, beat=beat, fan=fan, lift=lerp_clamped(0, 3, (i + 1) / 3), sway=0.4 * i))
    # 2. Her wings go, and the star lifts off her head.
    for i, size in enumerate((0.65, 0.35, 0.0)):
        t = (i + 1) / 3
        looks.append(Look(pose=low, wing=size, beat=62, fan=0.45, lift=lerp_clamped(3, 5, t), crown=(lerp_clamped(0, 9, t), lerp_clamped(1.0, 1.1, t), -90 + (i + 1) * 24), column=0.3 * t))
    # 3. The ring goes from her head, and her hair comes in.
    for i, t in enumerate((0.5, 1.0)):
        looks.append(Look(pose=low, wing=0, ring=1.0 - t, hair=lerp_clamped(1.0, 0.3, t), sway=-0.6 * t, lift=5, crown=(9, 1.1, -90 + (4 + i) * 24), column=lerp_clamped(0.3, 0.7, t)))
    # 4. A ring of light goes down her, and over it she is light.
    for i in range(4):
        t = (i + 1) / 4
        looks.append(Look(pose=low, hair=0, wing=0, ring=0, light=1.0, reveal=0.86 * (1 - t), sweep=0.9 * (1 - t), lift=5, crown=(9, 1.1, -90 + (6 + i) * 24), column=lerp_clamped(0.7, 1.0, t)))
    # 5. A figure of light: she turns one time about, and the star goes up from her.
    for i, spin in enumerate((0.45, -0.45, -1.0)):
        looks.append(Look(pose=low, hair=0, wing=0, ring=0, light=1.0, spin=spin, lift=lerp_clamped(5, 3, (i + 1) / 3), crown=(lerp_clamped(9, 26, (i + 1) / 3), lerp_clamped(1.1, 0.8, (i + 1) / 3), -90 + (10 + i) * 30), column=1.0))
    # The cosmic features dissolve into light before the base form returns.
    for i, (burst, column) in enumerate(((0.45, 0.8), (0.8, 0.5), (1.0, 0.2))):
        looks.append(Look(pose=low, hair=0, wing=0, ring=0, light=1.0, lift=lerp_clamped(3, 0, (i + 1) / 3), crown=None, burst=burst, burst_turn=i * 12.0, column=column))
    rest = M.poses_for_form(base_form)["idle"][0]
    for i in range(6):
        t = (i + 1) / 6
        looks.append(Look(cosmic=False, base_form=base_form, pose=rest, crown=None,
                          light=1.0 - t, burst=0.7 * (1.0 - t), column=0.2 * (1.0 - t),
                          wing_boost=0.9 if base_form.magic_stage >= 2 else 0.0))
    assert len(looks) == LEAVE_FRAMES, len(looks)
    return looks


def _body_metrics(stage: Stage):
    def metrics(fw: int, fh: int) -> dict:
        box = stage.body_box_px()
        feet_x, feet_y = stage.feet_px
        return {
            "body_pixel_bbox": box,
            "feet_pixel": {"x": round(feet_x, 3), "y": round(feet_y, 3)},
            "feet_anchor_norm": {"x": round(feet_x / fw - 0.5, 6), "y": round(0.5 - feet_y / fh, 6)},
        }

    return metrics


def _cosmic_metadata(target: str = TARGET, base: M.FormSpec = M.FIRE_FORM) -> dict:
    """Her actor metadata: that of ``base`` (the fire form; the tall fighter
    for her skin), with her own name, her own frame and a row of her own for
    a fall."""
    metadata = copy.deepcopy(_actor_metadata(base))
    metadata["actor"] = {"character_id": f"pc_{target}", "display_name": "Eternal Cosmic Mary-O"}
    metadata["body"]["traits"] = ["hero", "retro", "platformer", "cosmic"]
    metadata["tags"] = [tag for tag in metadata["tags"] if tag != "fire"] + ["cosmic"]
    # A socket of the fire form is in the pixels of its published frame: two
    # times the authored 80 by 96, with her 72 by 96 drawing in its middle.
    # Her sheet is published at the same scale, with that drawing at the
    # place of the stage.
    inset = (M.AUTHORING_FRAME_SIZE[0] - M.LOGICAL_SIZE[0] * S) / 2.0
    for socket in metadata["sockets"].values():
        socket["source"] = f"{target}.geometry"
        point = socket["point"]
        point["x"] = (STAGE.ox * S - inset) * OUT + point["x"]
        point["y"] = STAGE.oy * S * OUT + point["y"]
    bindings = metadata["animation_bindings"]
    bindings["locomotion.fall"] = {"animation": "fall", "events": []}
    if target == TARGET:
        bindings["power.transform"] = {"animation": "transform", "events": []}
        bindings["power.shrink"] = {"animation": LEAVE_ROW, "events": []}
    else:
        # The skin draws no transitions: its grow and shrink rows are her.
        for binding in [name for name in bindings if name.startswith("power.")]:
            del bindings[binding]
    metadata["authoring_description"] = (
        "Eternal Cosmic Mary-O is the ultimate form of Mary-O v2: a gown of the night sky, hair of "
        "starlight, wings of crystal, the ring of a planet about her head and a star over her cap."
    )
    metadata["gameplay_description"] = (
        "Use the Eternal Cosmic Mary-O sheet for her ultimate form: she is not hurt, each jump in "
        "the air is a beat of her wings, and she is faster than her other forms."
    )
    return metadata


def render_cosmic(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    transitions = {
        "transform": transformation(),
        LEAVE_ROW: detransformation(),
        "transform_small": transformation(M.SHORT_FORM),
        "transform_tall": transformation(M.CLASSIC_TALL_FORM),
        "shrink_small": detransformation(M.SHORT_FORM),
        "shrink_tall": detransformation(M.CLASSIC_TALL_FORM),
    }
    return _publish(TARGET, ROWS, transitions, _cosmic_metadata(), out_dir)


def render_cosmic_fighter(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    # Her body from the rig: the fighter's poses turn her (`Look.rigged`).
    return _publish(FIGHTER_TARGET, FIGHTER_ROWS, {}, _cosmic_metadata(FIGHTER_TARGET, M.TALL_FORM), out_dir,
                    rigged=True, hurtbox_parts=fighter_hurtboxes())


def fighter_hurtboxes() -> Dict[str, dict]:
    """Her body in each row of her fighter skin: the tall fighter's
    (`mary_o_v2.fighter_skin_bodies`), on the shoe line of her body, the rig's
    fire form, where her rig frame is on her stage."""
    from .mary_o_v2 import fighter_skin_bodies

    x0, y0 = (int(round(STAGE.ox * S)) - _RIG_INSET) * OUT, int(round(STAGE.oy * S)) * OUT
    return fighter_skin_bodies(M.FIRE_FORM, x0, y0)


def _publish(target: str, rows: List[Tuple[str, int, int]], transitions: Dict[str, List[Look]], metadata: dict,
             out_dir: str | Path, *, rigged: bool = False, hurtbox_parts: Dict[str, dict] | None = None) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
        del nframes
        if animation in transitions:
            return frame(STAGE, transitions[animation][frame_idx])
        return frame(STAGE, dataclasses.replace(look_for(animation, frame_idx), rigged=rigged))

    frame_transform: dict = {}
    outputs = build_sheet(
        target=target,
        rows=rows,
        render_fn=render_frame,
        out_dir=out_dir,
        frame_transform_out=frame_transform,
        frame_size=STAGE.frame_px,
        label_width=LABEL_WIDTH,
        auto_crop=False,
        actor_metadata=metadata,
        body_metrics_fn=_body_metrics(STAGE),
        animation_key_map={name: name for name, _frames, _duration in rows},
        hurtbox_parts=hurtbox_parts,
        # Her body is the authored box in each pose. Her wings and her hair
        # are not her body: a measured body would be as wide as her wings.
        pose_bodies="authored",
    )
    # The runtime reads the body tracks. Keep the full-figure light in the
    # baked transformation and shrink rows.
    part_rows = [name for name, _, _ in rows if name not in transitions]
    parts = publish_rig_flipbook(target, rows, render_frame, outputs, frame_transform, out_dir,
                                tween_rows=(), part_rows=part_rows, require_parts=True)
    return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")] + list(parts.values())


TARGETS = {
    TARGET: {"render": render_cosmic, "actor_metadata": _cosmic_metadata()},
    FIGHTER_TARGET: {"render": render_cosmic_fighter, "actor_metadata": _cosmic_metadata(FIGHTER_TARGET, M.TALL_FORM)},
}


def render(out_dir: str | Path, **opts) -> List[Path]:
    return render_cosmic(out_dir, **opts)
