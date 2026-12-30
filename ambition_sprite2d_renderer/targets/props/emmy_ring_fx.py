"""The ring round Emmy while she falls: how much speed she has to turn into height, in five steps.

A row is short and does not fade. The game shows the next one before it ends, so the ring is one ring.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "emmy_ring_fx"
FRAME_SIZE = (192, 192)
MIDDLE = 96.0
FRAME_MS, COUNT, STEPS = 33, 7, 5
INK, EMPTY, ROSE, BLUE, WHITE = (54, 26, 66), (150, 130, 176), (240, 120, 170), (120, 170, 250), (255, 246, 252)
ROWS = [(f"emmy_ring_{step}", COUNT, FRAME_MS) for step in range(1, STEPS + 1)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_emmy_noether"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_emmy_ring_fx", "display_name": "Conserved Speed"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": MIDDLE, "y": MIDDLE}}},
    "tags": ["fx", "overlay"],
}


def _segment(start, end, inner, outer):
    angles = [start + (end - start) * k / 10 for k in range(11)]
    at = lambda a, r: (MIDDLE + r * math.sin(a), MIDDLE - r * math.cos(a))
    return [at(a, outer) for a in angles] + [at(a, inner) for a in reversed(angles)]


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index >= count - 1:
        return c.finish()
    full = int(row.rsplit("_", 1)[1])
    for step in range(STEPS):
        a, b = math.tau * (step + 0.07) / STEPS, math.tau * (step + 0.93) / STEPS
        if step < full:
            wide = 5.0 + 0.7 * full
            c.poly(_segment(a - 0.03, b + 0.03, 76 - wide - 2.4, 76 + wide + 2.4), INK, 1.0)
            c.poly(_segment(a, b, 76 - wide, 76 + wide), ROSE if step % 2 == 0 else BLUE, 1.0)
            c.poly(_segment(a + 0.06, b - 0.06, 77, 77 + 0.45 * wide), WHITE, 1.0)
        else:
            c.poly(_segment(a, b, 74.4, 77.6), EMPTY, 0.8)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": MIDDLE, "y": MIDDLE}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
