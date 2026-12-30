"""The bossofthegame: the final boss, who is the Director.

The Director (``director``) is the person writing the game, and the final
boss is that person, so this sheet is drawn from the Director's own drawing
and motion library: the same SVG, the same pen, the same poses, with one prop
added, a mechanical keyboard slung across his waist (``director_boss``,
derived by ``scripts/svg_art/director_boss_art.py``). It names his clips by
the boss slots the game's ``boss_sheets.ron`` reads (``rest``,
``floor_slam``, ``side_sweep``, ``spike_halo``, ``hit``, ``death``, in that
order, then his talk, microphone, recovery, and walk rows).

The game's design: ``docs/planning/game/final-boss.md``. He stands on the
shoulders of Full Stack (``full_stack_giant``).
"""

from __future__ import annotations

from pathlib import Path

from ambition_sprite2d_renderer.authoring.part_flipbook import publish_rig_flipbook
from ambition_sprite2d_renderer.authoring.sheet_build import build_sheet

from ._authored_swing_fighter import AuthoredSwingFighter


class _Director(AuthoredSwingFighter):
    """The Director's sheet pipeline on his boss drawing, with no swing
    ribbons: they follow the pen, his sword in Smash, which the Ambition boss
    does not hold (`director_boss_art.py`)."""

    def spec_for(self, animation: str) -> dict | None:
        del animation
        return None

    def _strike_axes(self, animation: str, frame_count: int, padding):
        del animation, frame_count, padding
        return None

TARGET_NAME = "bossofthegame_boss"
#: The rows whose lowest part is on the floor in each frame. His fall is one:
#: without this he sank into the stage.
PLANTED = ("getup", *(f"stage_{row}" for row in (
    "shred", "slide_tell", "knee_slide", "type_rage", "amp_smash", "stagger_fall", "sit_slump", "sit_talk", "sit_rise",
    "leap_ready", "leap_land", "stroll")))
_FIGHTER = _Director("director_boss", planted_rows=PLANTED)

#: Each boss slot and the Director's clip that plays it. He counts the band
#: in with his hand raised (`smash_up`), brings it down for the keystroke
#: rain (`smash_down`), and sweeps it for the backspace (`smash_forward`);
#: the pen of those clips is not drawn here.
BOSS_ROWS = (
    ("rest", "idle"),
    ("floor_slam", "smash_down"),
    ("side_sweep", "smash_forward"),
    ("spike_halo", "smash_up"),
    ("hit", "hit"),
    # His fall: he loses his balance and sits down hard. The end of the fight
    # and each break of his streak use it.
    ("death", "stage_stagger_fall"),
    ("talk", "talk"),
    # The band's vocals are his alone: the microphone in his far hand
    # (`director_boss_art.py`). He sings the riff, points the mic out at
    # the feedback, holds it up to call Geppetto in, and throws both arms up
    # for the encore.
    ("mic_sing", "mic_sing"),
    ("mic_point", "mic_point"),
    ("mic_call", "mic_call"),
    ("mic_encore", "mic_encore"),
    ("getup", "getup"),
    ("walk", "stage_stroll"),
    # His show, and how it goes wrong (`devtools/boss_stage_keys.py`).
    ("shred", "stage_shred"),
    ("slide_tell", "stage_slide_tell"),
    ("knee_slide", "stage_knee_slide"),
    ("type_rage", "stage_type_rage"),
    ("amp_smash", "stage_amp_smash"),
    ("sit_slump", "stage_sit_slump"),
    ("sit_talk", "stage_sit_talk"),
    ("sit_rise", "stage_sit_rise"),
    # His leap off the stage, and any jump or fall of his own.
    ("jump_squat", "stage_leap_ready"),
    ("jump", "stage_leap"),
    ("fall", "stage_leap_fall"),
    ("land_hard", "stage_leap_land"),
    # A standing speaker can rest his arms. The fight uses the rest row.
    ("idle", "casual_idle"),
)
_CLIP_OF = dict(BOSS_ROWS)

ACTOR_METADATA = {
    "actor": {
        "character_id": "npc_bossofthegame",
        "display_name": "bossofthegame",
        "actor_id": "bossofthegame",
    },
    "body": {
        "body_plan": "HumanoidBiped",
        "body_kind": "Standard",
        "mass_class": "Medium",
        "traits": ["story", "humanoid", "boss", "final_boss"],
        "locomotion_hint": "Walk",
    },
    "brain": {"default_preset": "stand_still"},
    "actions": {"default_preset": "peaceful"},
    "visual": {
        "default_pose": "idle",
        "canonical_source": "data/characters/director_boss/director_boss.svg",
    },
    "tags": ["story", "humanoid", "boss", "final_boss"],
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "interaction.talk": {"animation": "talk", "events": []},
    },
    "missing_information": [
        "His fight is authored by the game (boss_profiles.ron, bossofthegame); "
        "the renderer draws his rows only."
    ],
}


def _rows() -> list[tuple[str, int, int]]:
    clips = {name: (count, ms) for name, count, ms in _FIGHTER.doc().rows()}
    return [(row, *clips[clip]) for row, clip in BOSS_ROWS]


def _render_frame(row: str, frame_idx: int, frame_count: int):
    return _FIGHTER.render_frame(_CLIP_OF[row], frame_idx, frame_count)


def render(out_dir: str | Path, **opts):
    del opts
    rows = _rows()
    frame_transform: dict = {}
    # Use the stage body as the reference for the Director's shared art.
    outputs = build_sheet(
        parts=True,
        render_clip=lambda row, count: list(
            AuthoredSwingFighter._clip_frames.__wrapped__(_FIGHTER, _CLIP_OF[row], count)
        ),
        frame_transform_out=frame_transform,
        target=TARGET_NAME,
        rows=rows,
        render_fn=_render_frame,
        out_dir=Path(out_dir),
        frame_size=_FIGHTER.frame_size(),
        auto_crop=True,
        crop_margin=4,
        actor_metadata=ACTOR_METADATA,
        body_metrics_fn=_FIGHTER.body_metrics,
        sheet_tuning=_FIGHTER.doc().sprite_tuning or {"collision_scale": 1.8},
        authored_faces_left=_FIGHTER.doc().authored_faces_left,
    )
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    parts = publish_rig_flipbook(
        TARGET_NAME, rows, _render_frame, outputs, frame_transform, Path(out_dir),
        render_clip=lambda row, count: list(
            AuthoredSwingFighter._clip_frames.__wrapped__(_FIGHTER, _CLIP_OF[row], count)
        ),
    )
    return [Path(outputs[key]) for key in keys if outputs.get(key)] + list(parts.values())


__all__ = ["ACTOR_METADATA", "BOSS_ROWS", "render"]
