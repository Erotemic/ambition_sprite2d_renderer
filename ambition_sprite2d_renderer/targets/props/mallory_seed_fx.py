"""One bead of the line that each of Mallory's two seeds leaves (`smash.diverging_seeds`).

A seed in flight puts down a bead some thirty times a second. The newest is the head of the seed,
and the ones before it thin out, so the two ways can be read after the seeds have parted.
"""

from __future__ import annotations

from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet
from .mallory_butterfly_fx import COLOURS

TARGET_NAME = "mallory_seed_fx"
FRAME_SIZE = (112, 112)
#: Pixels of the picture for one pixel of the world at the usual size.
PX = 2.0
FRAME_MS = 40
#: Half the width and half the length of the bead in each frame, in pixels of the world.
BEADS = [(9.0, 13.0), (4.6, 12.0), (3.2, 11.0), (2.3, 10.0), (1.5, 9.0), (0.9, 8.0), (0.0, 0.0)]
ROWS = [(f"{form}_seed_{which}", len(BEADS), FRAME_MS) for form in COLOURS for which in ("first", "second")]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "fade": "InItsFrames",
      "owners": ["npc_mallory", "npc_mallory_malice", "npc_mallory_heart_of_gold"]}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_mallory_seed_fx", "display_name": "Mallory's Seeds"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": 56.0, "y": 56.0}}},
    "tags": ["fx", "overlay"],
}


def render_frame(row: str, index: int, count: int):
    del count
    c = Effect(FRAME_SIZE, scale=4)
    wide, long = BEADS[index]
    if wide <= 0.0:
        return c.finish()
    form, _, which = row.split("_")
    color, core = COLOURS[form][which == "second"]
    # Round at the front and thin at the back: it flies to the right.
    n = 16
    line, widths = [], []
    for i in range(n + 1):
        part = i / n
        line.append((56 + PX * long * (2 * part - 1), 56.0))
        round_front = max(0.0, 1 - ((part - 0.62) / 0.38) ** 2) ** 0.5 if part > 0.62 else (part / 0.62) ** 0.8
        widths.append(max(0.3, PX * wide * round_front))
    c.ribbon(line, widths, color, 1.0 if index < 3 else 0.8, core=core, core_ratio=0.5)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": 56.0, "y": 56.0}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
