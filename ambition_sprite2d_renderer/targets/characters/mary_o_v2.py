"""Mary-O v2 target registration and animation orchestration.

The visual output is intentionally parity-locked to the accepted pre-refactor
implementation. Authored data lives in :mod:`._mary_o_v2_model`; procedural
parts and composition live in :mod:`._mary_o_v2_art`.
"""

from __future__ import annotations

import copy
import functools
import math
from pathlib import Path
from typing import Dict, List

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ._mary_o_v2_gameplay import hurtbox_parts_for_form
from ..super_mary_o_common import bottom_center_canvas, mix_outfit_palette, rasterize_logical
from ._mary_o_v2_art import (
    _draw_dead_front,
    _draw_fire_orb,
    _draw_power_loss_sparkles,
    _draw_side_pose,
    _draw_transform_aura,
)
from ._mary_o_v2_model import (
    ACTOR_METADATA_BASE,
    AUTHORING_FRAME_SIZE,
    CLASSIC_TALL_FORM,
    FIRE_FIGHTER_FORM,
    FIRE_FORM,
    FRAME_SIZE,
    LABEL_WIDTH,
    LOGICAL_SIZE,
    MARY_FIRE,
    MARY_FIRE_BLAST,
    MARY_FIRE_FLASH,
    MARY_NORMAL,
    OUTPUT_RESOLUTION_SCALE,
    SCALE,
    SHORT_FORM,
    FIRE_ORB_POSE,
    SHORT_POSES,
    TALL_FORM,
    TALL_LIKE_POSES,
    FormSpec,
    Pose,
    form_collision_box,
    poses_for_form,
    _form_with_palette,
    _transition_form,
)

def _poses_for(form: FormSpec) -> Dict[str, List[Pose]]:
    return poses_for_form(form)


def _publish_frame(sprite: Image.Image) -> Image.Image:
    """Publish the authored frame at exactly 2x native resolution."""
    authored = bottom_center_canvas(sprite, AUTHORING_FRAME_SIZE)
    return authored.resize(FRAME_SIZE, resample=Image.Resampling.NEAREST)


def _draw_form(form: FormSpec, animation: str, frame_idx: int, nframes: int) -> Image.Image:
    if animation == "grow":
        # Hosted by the TALL sheet (the form arrived at). Named explicitly
        # rather than taken from `form` so the clip keeps meaning "small becomes
        # tall" wherever it is hosted, and ends on the form it arrives at.
        alt_form = SHORT_FORM if frame_idx % 2 == 0 else TALL_FORM
        return _draw_form(alt_form, "idle", 0, 1)

    if animation == "transform":
        fire_flash_1 = mix_outfit_palette(MARY_NORMAL, MARY_FIRE_FLASH, 0.45)
        fire_flash_2 = mix_outfit_palette(MARY_NORMAL, MARY_FIRE_FLASH, 0.88)
        fire_flash_3 = mix_outfit_palette(MARY_FIRE_FLASH, MARY_FIRE_BLAST, 0.42)
        fire_flash_4 = mix_outfit_palette(MARY_FIRE_FLASH, MARY_FIRE_BLAST, 0.82)
        fire_blast = MARY_FIRE_BLAST
        fire_reveal_1 = mix_outfit_palette(MARY_FIRE_BLAST, MARY_FIRE, 0.18)
        fire_reveal_2 = mix_outfit_palette(MARY_FIRE_BLAST, MARY_FIRE, 0.42)
        fire_reveal_3 = mix_outfit_palette(MARY_FIRE_BLAST, MARY_FIRE, 0.72)
        transform_seq = [
            (_transition_form(TALL_FORM, MARY_NORMAL, stage=1.00), Pose(), 0.00, 0.00, 0, False),
            (_transition_form(TALL_FORM, MARY_NORMAL, stage=1.00), Pose(bob=-0.35, arm_front_angle=118, arm_back_angle=42, leg_front_angle=8, leg_back_angle=-8), 0.10, 0.00, 1, False),
            (_transition_form(FIRE_FORM, fire_flash_1, stage=1.16, power="tall"), Pose(bob=-0.75, body_lean=0.04, arm_front_angle=96, arm_back_angle=30, leg_front_angle=12, leg_back_angle=-9), 0.40, 0.18, 2, False),
            (_transition_form(FIRE_FORM, fire_flash_2, stage=1.36, power="tall"), Pose(bob=-1.0, body_lean=0.08, arm_front_angle=90, arm_back_angle=20, leg_front_angle=15, leg_back_angle=-11), 0.88, 0.56, 3, False),
            (_transition_form(FIRE_FORM, fire_flash_3, stage=1.62, power="fire"), Pose(bob=-1.18, body_lean=0.11, arm_front_angle=98, arm_back_angle=18, leg_front_angle=17, leg_back_angle=-12), 1.22, 0.92, 3, False),
            (_transition_form(FIRE_FORM, fire_flash_4, stage=1.86, power="fire"), Pose(bob=-1.32, body_lean=0.13, arm_front_angle=106, arm_back_angle=20, leg_front_angle=18, leg_back_angle=-13), 1.48, 1.18, 3, False),
            (_transition_form(FIRE_FORM, fire_blast, stage=2.00, power="fire"), Pose(bob=-1.40, body_lean=0.14, arm_front_angle=112, arm_back_angle=22, leg_front_angle=20, leg_back_angle=-15), 1.62, 1.34, 3, False),
            (_transition_form(FIRE_FORM, fire_reveal_1, stage=1.94, power="fire"), Pose(bob=-1.08, body_lean=0.14, arm_front_angle=108, arm_back_angle=18, leg_front_angle=18, leg_back_angle=-12), 1.38, 1.18, 3, False),
            (_transition_form(FIRE_FORM, fire_reveal_2, stage=1.98, power="fire"), Pose(bob=-0.72, body_lean=0.12, arm_front_angle=86, arm_back_angle=6, leg_front_angle=12, leg_back_angle=-8), 1.08, 1.02, 3, False),
            (_transition_form(FIRE_FORM, fire_reveal_3, stage=2.00, power="fire"), Pose(bob=-0.45, body_lean=0.10, arm_front_angle=70, arm_back_angle=-4, leg_front_angle=10, leg_back_angle=-6), 0.94, 0.96, 3, True),
            (FIRE_FORM, FIRE_ORB_POSE, 0.90, 1.0, 3, True),
        ]
        active_form, pose, wing_boost, sleeve_wing_boost, extra_star_phase, show_orb = transform_seq[frame_idx % len(transform_seq)]

        def painter(px) -> None:
            _draw_transform_aura(px, frame_idx)
            _draw_side_pose(
                px,
                active_form,
                pose,
                animation="transform",
                wing_boost=wing_boost,
                sleeve_wing_boost=sleeve_wing_boost,
                extra_star_phase=extra_star_phase,
            )
            if show_orb:
                _draw_fire_orb(px, 19.4, 13.2 + 0.3 * math.sin(frame_idx))

        sprite = rasterize_logical(LOGICAL_SIZE, SCALE, painter)
        return _publish_frame(sprite)

    if animation == "shrink":
        # Two hosts, two clips: the TALL sheet's shrink is "fire became tall"
        # and the SHORT sheet's is "tall became small". Both end on the sheet's
        # own form, which is what makes the arriving-sheet rule hold.
        if form.power == "tall":
            fire_dull_1 = mix_outfit_palette(MARY_FIRE, MARY_NORMAL, 0.22)
            fire_dull_2 = mix_outfit_palette(MARY_FIRE, MARY_NORMAL, 0.46)
            fire_dull_3 = mix_outfit_palette(MARY_FIRE, MARY_NORMAL, 0.72)
            hurt_seq = [
                (FIRE_FORM, Pose(mode="fireball", bob=0.1, arm_front_angle=35, arm_back_angle=-18, leg_front_angle=-12, leg_back_angle=22), 0.85, 0.95, 2),
                (_transition_form(FIRE_FORM, fire_dull_1, stage=1.82, power="fire"), Pose(bob=0.35, body_lean=-0.1, arm_front_angle=24, arm_back_angle=-36, leg_front_angle=-8, leg_back_angle=18), 0.55, 0.70, 1),
                (_transition_form(FIRE_FORM, fire_dull_2, stage=1.56, power="fire"), Pose(bob=0.7, body_lean=-0.18, arm_front_angle=10, arm_back_angle=-58, leg_front_angle=5, leg_back_angle=10), 0.20, 0.35, 1),
                (_transition_form(FIRE_FORM, fire_dull_3, stage=1.28, power="tall"), Pose(bob=1.0, body_lean=-0.08, arm_front_angle=88, arm_back_angle=-80, leg_front_angle=14, leg_back_angle=4), 0.0, 0.08, 0),
                (_transition_form(TALL_FORM, mix_outfit_palette(MARY_NORMAL, MARY_FIRE, 0.18), stage=1.06), Pose(bob=0.75, body_lean=0.02, arm_front_angle=118, arm_back_angle=-48, leg_front_angle=10, leg_back_angle=-2), 0.0, 0.0, 0),
                (TALL_FORM, Pose(bob=0.3, body_lean=0.0, arm_front_angle=52, arm_back_angle=-12, leg_front_angle=0, leg_back_angle=0), 0.0, 0.0, 0),
            ]
            active_form, pose, wing_boost, sleeve_wing_boost, extra_star_phase = hurt_seq[frame_idx % len(hurt_seq)]

            def painter(px) -> None:
                _draw_power_loss_sparkles(px, frame_idx, fire=True)
                _draw_side_pose(
                    px,
                    active_form,
                    pose,
                    animation="shrink",
                    wing_boost=wing_boost,
                    sleeve_wing_boost=sleeve_wing_boost,
                    extra_star_phase=extra_star_phase,
                )

            sprite = rasterize_logical(LOGICAL_SIZE, SCALE, painter)
            return _publish_frame(sprite)
        else:
            tall_dull = mix_outfit_palette(MARY_NORMAL, MARY_FIRE_FLASH, 0.06)
            hurt_seq = [
                (TALL_FORM, Pose(bob=0.2, body_lean=-0.06, arm_front_angle=24, arm_back_angle=-18, leg_front_angle=-10, leg_back_angle=18), 1),
                (SHORT_FORM, Pose(bob=0.55, body_lean=-0.02, arm_front_angle=40, arm_back_angle=-18, leg_front_angle=-4, leg_back_angle=10), 0),
                (_form_with_palette(TALL_FORM, tall_dull), Pose(bob=0.85, body_lean=-0.10, arm_front_angle=88, arm_back_angle=-54, leg_front_angle=8, leg_back_angle=6), 0),
                (SHORT_FORM, Pose(bob=0.35, body_lean=0.0, arm_front_angle=46, arm_back_angle=-10, leg_front_angle=0, leg_back_angle=0), 0),
            ]
            active_form, pose, extra_star_phase = hurt_seq[frame_idx % len(hurt_seq)]

            def painter(px) -> None:
                _draw_power_loss_sparkles(px, frame_idx, fire=False)
                _draw_side_pose(px, active_form, pose, animation="shrink", extra_star_phase=extra_star_phase)

            sprite = rasterize_logical(LOGICAL_SIZE, SCALE, painter)
            return _publish_frame(sprite)

    if animation == "big_shrink":
        # Hosted by the SHORT sheet: fire loses two tiers at once and arrives
        # small. No power guard — the sheet that owns the clip is the one it
        # ends on, and only the short sheet lists this row.
        fire_dull_1 = mix_outfit_palette(MARY_FIRE, MARY_NORMAL, 0.24)
        fire_dull_2 = mix_outfit_palette(MARY_FIRE, MARY_NORMAL, 0.50)
        fire_dull_3 = mix_outfit_palette(MARY_FIRE, MARY_NORMAL, 0.78)
        big_shrink_seq = [
            (FIRE_FORM, Pose(mode="fireball", bob=0.1, arm_front_angle=35, arm_back_angle=-18, leg_front_angle=-12, leg_back_angle=22), 0.95, 1.05, 2),
            (_transition_form(FIRE_FORM, fire_dull_1, stage=1.82, power="fire"), Pose(bob=0.35, body_lean=-0.1, arm_front_angle=24, arm_back_angle=-36, leg_front_angle=-8, leg_back_angle=18), 0.60, 0.72, 1),
            (_transition_form(FIRE_FORM, fire_dull_2, stage=1.48, power="fire"), Pose(bob=0.7, body_lean=-0.16, arm_front_angle=12, arm_back_angle=-58, leg_front_angle=4, leg_back_angle=12), 0.18, 0.32, 0),
            (_transition_form(FIRE_FORM, fire_dull_3, stage=1.16, power="tall"), Pose(bob=0.95, body_lean=-0.08, arm_front_angle=84, arm_back_angle=-76, leg_front_angle=12, leg_back_angle=4), 0.0, 0.0, 0),
            (TALL_FORM, Pose(bob=0.55, body_lean=-0.02, arm_front_angle=58, arm_back_angle=-22, leg_front_angle=-2, leg_back_angle=8), 0.0, 0.0, 0),
            (SHORT_FORM, Pose(bob=0.78, body_lean=-0.02, arm_front_angle=36, arm_back_angle=-18, leg_front_angle=-2, leg_back_angle=8), 0.0, 0.0, 0),
            (TALL_FORM, Pose(bob=0.48, body_lean=0.0, arm_front_angle=72, arm_back_angle=-28, leg_front_angle=4, leg_back_angle=2), 0.0, 0.0, 0),
            (SHORT_FORM, Pose(bob=0.25, body_lean=0.0, arm_front_angle=46, arm_back_angle=-10, leg_front_angle=0, leg_back_angle=0), 0.0, 0.0, 0),
        ]
        active_form, pose, wing_boost, sleeve_wing_boost, extra_star_phase = big_shrink_seq[frame_idx % len(big_shrink_seq)]

        def painter(px) -> None:
            _draw_power_loss_sparkles(px, frame_idx, fire=True)
            _draw_side_pose(
                px,
                active_form,
                pose,
                animation="big_shrink",
                wing_boost=wing_boost,
                sleeve_wing_boost=sleeve_wing_boost,
                extra_star_phase=extra_star_phase,
            )

        sprite = rasterize_logical(LOGICAL_SIZE, SCALE, painter)
        return _publish_frame(sprite)

    pose_seq = _poses_for(form).get(animation) or SHORT_POSES["idle"]
    pose = pose_seq[frame_idx % len(pose_seq)]

    def painter(px) -> None:
        if pose.mode == "dead":
            _draw_dead_front(px, form, pose)
        else:
            _draw_side_pose(px, form, pose, animation=animation)

    sprite = rasterize_logical(LOGICAL_SIZE, SCALE, painter)
    return _publish_frame(sprite)


def _actor_metadata(form: FormSpec, *, image_y_offset: int = 0) -> dict:
    metadata = copy.deepcopy(ACTOR_METADATA_BASE)

    def socket_point(x: float, y: float) -> dict:
        return {"x": x * OUTPUT_RESOLUTION_SCALE, "y": y * OUTPUT_RESOLUTION_SCALE + image_y_offset}

    metadata.update(
        {
            "actor": {
                "character_id": f"pc_{form.target_name}",
                "display_name": form.display_name,
            },
            "body": {
                **ACTOR_METADATA_BASE["body"],
                "body_kind": "Tall" if form.tall else "Compact",
                "traits": ["hero", "retro", "platformer", form.power],
            },
            "sockets": {
                "head": {
                    "source": f"{form.target_name}.geometry",
                    "point": socket_point(39.0, 16.0 if form.tall else 20.0),
                },
                "hand_r": {
                    "source": f"{form.target_name}.geometry",
                    "point": socket_point(58.0, 54.0),
                },
                "hand_l": {
                    "source": f"{form.target_name}.geometry",
                    "point": socket_point(23.0, 54.0),
                },
                "foot_r": {
                    "source": f"{form.target_name}.geometry",
                    "point": socket_point(49.0, 88.0),
                },
                "foot_l": {
                    "source": f"{form.target_name}.geometry",
                    "point": socket_point(35.0, 88.0),
                },
            },
            "tags": [*ACTOR_METADATA_BASE["tags"], form.power],
            "authoring_description": (
                "Mary-O v2 is an additive second-draft reinterpretation of the accepted "
                "Super Mary-O family. It preserves the platformer movement vocabulary and "
                "form progression while redrafting the silhouette, cap, bodice, skirt, "
                "boots, wing language, and fire-form ornamentation as a coherent costume."
            ),
            "gameplay_description": (
                f"Use the {form.display_name} sheet as a responsive retro-platform hero "
                f"in her {form.power} state. Games may opt into running, jumping, skidding, "
                "climbing, swimming, growth, or fireball actions according to the form's "
                "published animation set."
            ),
            "dialogue_hints": {
                "barks": [
                    "A clear jump is a kind of argument.",
                    "The level can keep its royal road. I brought running shoes.",
                    "One more platform.",
                ]
            },
        }
    )
    bindings = metadata["animation_bindings"]
    if form.tall:
        bindings["locomotion.crouch"] = {"animation": "crouch", "events": []}
    # A sheet with its own run and fall binds them; the base aliases them to
    # walk and jump for the sheets that draw neither.
    published = {name for name, _frames, _ms in form.rows}
    for binding, row in (("locomotion.run", "run"), ("locomotion.fall", "fall")):
        if row in published:
            bindings[binding] = {"animation": row, "events": []}
    # Each sheet publishes the transitions that ARRIVE at it (see the row
    # tables): the short form knows how it was shrunk into, the tall form knows
    # how it was grown or dropped into, and the fire form knows how it was
    # transformed into.
    if form.power == "short":
        bindings["power.shrink"] = {"animation": "shrink", "events": []}
        bindings["power.big_shrink"] = {"animation": "big_shrink", "events": []}
    if form.power == "tall":
        bindings["power.grow"] = {"animation": "grow", "events": []}
        bindings["power.shrink"] = {"animation": "shrink", "events": []}
    if form.power == "fire":
        # Only rows the sheet draws: her fire fighter skin has the tall
        # fighter's rows, with neither.
        for binding, row in (("ability.fireball", "shoot"), ("power.transform", "transform")):
            if row in published:
                bindings[binding] = {"animation": row, "events": []}
    return metadata


#: The clips her flipbook tweens: the locomotion loops. Transitions and
#: one-frame rows step, so their flashes and swaps stay discrete (decision D3 of
#: `docs/planning/engine/mary-o-part-realization.md`). Her rig is one level --
#: every limb a rigid shape turning about its joint on a torso that only
#: translates -- so a linear tween of each part IS the in-between pose.
TWEENED_ROWS = ("walk", "crouch_walk", "climb", "swim")

# Add the same space above and below the rig to keep its frame center fixed.
PUBLISH_PADDING_Y = 8
PUBLISH_Y_OFFSET = round(PUBLISH_PADDING_Y * OUTPUT_RESOLUTION_SCALE)
PUBLISHED_FRAME_SIZE = (FRAME_SIZE[0], FRAME_SIZE[1] + 2 * PUBLISH_Y_OFFSET)


def _render_form(form: FormSpec, out_dir: str | Path) -> List[Path]:
    return _render_form_with_products(form, out_dir)[0]


def _render_form_with_products(form: FormSpec, out_dir: str | Path):
    """``(outputs, {"parts": flipbook})``: the published files, and the part
    flipbook they include, for a test to recompose."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # ⭐⭐ **THE SVG RIG IS MARY-O NOW.** Her frames come from the authored
    # `assets/mary_o_v2.svg` -- art, pivots and z-order all read from the file an
    # artist edits -- rather than from the procedural draw this module used to
    # own. The procedural path was the seed that produced that SVG; it is no
    # longer what ships.
    #
    # ⚠ imported lazily because the SVG module imports THIS one (it still reuses
    # this module's actor metadata and effect compositing), so a module-level
    # import would be circular.
    from . import mary_o_v2_svg_poc as svg_rig
    from ._mary_o_v2_svg_poc import build_rig_document

    ASSET_PATH = svg_rig.ASSET_PATH

    if not ASSET_PATH.exists():
        raise FileNotFoundError(
            f"Mary-O's authored SVG is missing: {ASSET_PATH}. It is the source of "
            f"her sprites; run scripts/export_mary_o_v2_svg.py to seed a fresh one."
        )
    docs = {}
    sources = {source.target_name: source for source in (SHORT_FORM, TALL_FORM, FIRE_FORM, form)}
    for source in sources.values():
        docs[source.target_name] = build_rig_document(ASSET_PATH, source, "side")
        docs[f"{source.target_name}:front"] = build_rig_document(ASSET_PATH, source, "front")

    def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
        return svg_rig._draw_poc_form(form, docs, animation, frame_idx, nframes, padding_y=PUBLISH_PADDING_Y)

    collision_box = form_collision_box(form)
    collision_box["y"] += PUBLISH_Y_OFFSET
    feet = (collision_box["x"] + collision_box["w"] / 2.0, float(collision_box["y"] + collision_box["h"]))

    def body_metrics(fw: int, fh: int):
        """Author the gameplay body instead of measuring the alpha bbox.

        See ``BODY_BOX_WIDTH`` in the model for why: the measured box includes
        her cap tip, ponytail, sleeves, and flame frills, none of which should
        stop her against a wall.
        """
        feet_x, feet_y = feet
        return {
            "body_pixel_bbox": collision_box,
            "feet_pixel": {"x": round(feet_x, 3), "y": round(feet_y, 3)},
            "feet_anchor_norm": {
                "x": round(feet_x / fw - 0.5, 6),
                "y": round(0.5 - feet_y / fh, 6),
            },
        }

    def body_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
        # The hurtbox ceiling uses the original pose window.
        frame = render_frame(animation, frame_idx, nframes)
        return frame.crop((0, PUBLISH_Y_OFFSET, FRAME_SIZE[0], FRAME_SIZE[1] + PUBLISH_Y_OFFSET))

    hurtboxes = (
        fighter_skin_bodies(form, 0, 0)
        if form.target_name in SKINS_OF_THE_TALL_FIGHTER
        else hurtbox_parts_for_form(form, body_frame)
    )
    for row in hurtboxes.values():
        for box in row["parts"]:
            box["y"] += PUBLISH_Y_OFFSET

    tween_rows = [row for row, _count, _ms in form.rows if row in TWEENED_ROWS]
    outputs = build_sheet(
        parts=True,
        target=form.target_name,
        rows=form.rows,
        render_fn=render_frame,
        out_dir=out_dir,
        frame_size=PUBLISHED_FRAME_SIZE,
        label_width=LABEL_WIDTH,
        auto_crop=False,
        actor_metadata=_actor_metadata(form, image_y_offset=PUBLISH_Y_OFFSET),
        body_metrics_fn=body_metrics,
        # Her rows carry her body per pose, which they could not do while the
        # sheet mapped none of them: `pose_body_bbox` had nothing to prefer and
        # every pose fell through to the standing rectangle above. Grown Mary-O
        # has real crouch art and was still colliding as if she were upright.
        animation_key_map={name: name for name, _frames, _duration in form.rows},
        hurtbox_parts=hurtboxes,
        # ⛔ NOT the measured road. Her alpha union is her cap tip, her ponytail
        # and her flame frills — the exact things `body_metrics` exists to
        # exclude. The authored width stands in every pose; only the ceiling
        # follows the drawing, and only downward.
        pose_bodies="authored",
        tween_rows=tween_rows,
    )
    # Her semantic body rig, solved from the same SVG rig and pose table as
    # the frames above. A gameplay product: it does not change the sheet.
    from ._mary_o_v2_body_rig import write_body_rig

    body_rig = write_body_rig(ASSET_PATH, form, out_dir)
    # Her transform flipbook, recorded from the same render: EVERY row from
    # parts, the transitions' recolours and effect layers included
    # (`docs/planning/engine/mary-o-part-realization.md`). The recorder refuses a
    # frame its draws do not reproduce exactly.
    from ...authoring.part_flipbook import build_rig_flipbook, write_part_first

    flipbook = outputs.get("flipbook")
    parts = write_part_first(outputs, out_dir)
    if parts is None:
        flipbook = build_rig_flipbook(form.target_name, form.rows, render_frame, None, feet, PUBLISHED_FRAME_SIZE, tween_rows)
        parts = flipbook.write(out_dir)
    paths = [
        outputs[k]
        for k in (
            "canonical",
            "canonical_transparent",
            "spritesheet",
            "yaml",
            "ron",
            "actor",
            "preview",
        )
        if outputs.get(k)
    ] + [body_rig] + list(parts.values())
    return paths, {"parts": flipbook, "outputs": outputs}


#: Her looks that are Smash skins of the tall fighter (`mary_o_tall`); the
#: cosmic one is `mary_o_v2_cosmic.FIGHTER_TARGET`.
SKINS_OF_THE_TALL_FIGHTER = (FIRE_FIGHTER_FORM.target_name, "mary_o_v2_cosmic_fighter")


@functools.lru_cache(maxsize=1)
def _tall_fighter_bodies() -> Dict[str, dict]:
    """The tall fighter's body in each row, as its sheet publishes it, in its
    unpadded frame."""
    from . import mary_o_v2_svg_poc as svg_rig
    from ._mary_o_v2_svg_poc import build_rig_document

    docs = {}
    for source in (SHORT_FORM, TALL_FORM, FIRE_FORM):
        docs[source.target_name] = build_rig_document(svg_rig.ASSET_PATH, source, "side")
        docs[f"{source.target_name}:front"] = build_rig_document(svg_rig.ASSET_PATH, source, "front")

    def body_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
        frame = svg_rig._draw_poc_form(TALL_FORM, docs, animation, frame_idx, nframes, padding_y=PUBLISH_PADDING_Y)
        return frame.crop((0, PUBLISH_Y_OFFSET, FRAME_SIZE[0], FRAME_SIZE[1] + PUBLISH_Y_OFFSET))

    return hurtbox_parts_for_form(TALL_FORM, body_frame)


def fighter_skin_bodies(form: FormSpec, x0: int, y0: int) -> Dict[str, dict]:
    """A skin's body in each row: the tall fighter's, with its feet on the
    skin's shoe line (``form``'s), and its frame at ``(x0, y0)`` of the skin's.

    ⛔ The game fits a skin to its fighter row by row, the skin's body onto the
    fighter's. A body measured on the skin's own drawing differs where the
    drawings do: her fire form's flames hold her drawn top up in a hit or a
    sleep, and a skin with no body of its own in a row stands in its full box.
    Either draws her smaller than the fighter in that pose (her cosmic skin
    was half her size in a crouch). The fighter's own bodies fit one to one.
    """
    dy = y0 + int(form.collision_bottom_px) - int(TALL_FORM.collision_bottom_px)
    bodies = copy.deepcopy(_tall_fighter_bodies())
    for row in bodies.values():
        for box in row["parts"]:
            box["x"] += x0
            box["y"] += dy
    return bodies


def export_svg_poc_source(path: str | Path | None = None) -> Path:
    """Emit the current idle anatomy as the editable Mary-O SVG-rig seed.

    This exporter is deliberately lazy so importing the authoritative target
    does not import the proof-of-concept rig path. Once exported, the checked-in
    SVG is intended for manual placement edits; normal sheet rendering never
    rewrites it.
    """
    from ._mary_o_v2_svg_poc import export_svg_source

    if path is None:
        path = Path(__file__).resolve().parents[3] / "assets" / "mary_o_v2.svg"
    return export_svg_source(path)



def render_mary_o_v2(out_dir: str | Path, **opts) -> List[Path]:
    return _render_form(SHORT_FORM, out_dir)


def render_mary_o_v2_tall(out_dir: str | Path, **opts) -> List[Path]:
    return _render_form(TALL_FORM, out_dir)


def render_mary_o_v2_tall_classic(out_dir: str | Path, **opts) -> List[Path]:
    return _render_form(CLASSIC_TALL_FORM, out_dir)


def render_mary_o_v2_fire(out_dir: str | Path, **opts) -> List[Path]:
    return _render_form(FIRE_FORM, out_dir)


def render_mary_o_v2_fire_fighter(out_dir: str | Path, **opts) -> List[Path]:
    return _render_form(FIRE_FIGHTER_FORM, out_dir)


TARGETS = {
    form.target_name: {"render": draw, "actor_metadata": _actor_metadata(form, image_y_offset=PUBLISH_Y_OFFSET)}
    for form, draw in (
        (SHORT_FORM, render_mary_o_v2),
        (TALL_FORM, render_mary_o_v2_tall),
        (CLASSIC_TALL_FORM, render_mary_o_v2_tall_classic),
        (FIRE_FORM, render_mary_o_v2_fire),
        (FIRE_FIGHTER_FORM, render_mary_o_v2_fire_fighter),
    )
}


def render(out_dir: str | Path, **opts) -> List[Path]:
    return render_mary_o_v2(out_dir, **opts)
