"""The pull of GNU-ton's exit (`smash.gravity_well`): lines fall in to one place, as his law says.

Each line speeds up on its way in, so the picture reads as weight and not as wind.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "gnu_ton_well_fx"
FRAME_SIZE = (252, 252)
#: Pixels of the picture for one pixel of the world. The move draws it `252 / PX / 56` times the usual size.
PX = 0.9
#: The pull of the move, in pixels of the world.
RADIUS, SECONDS = 150.0, 0.5
FRAME_MS = 40
COUNT = round(SECONDS * 1000 / FRAME_MS) + 1
INK, LEAF, PALE = (30, 52, 66), (120, 206, 150), (232, 255, 226)
LINES = 14
ROWS = [("gravity_well", COUNT, FRAME_MS)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "fade": "InItsFrames", "owners": ["npc_gnu_ton"]}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_gnu_ton_well_fx", "display_name": "Universal Gravitation"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "gravity_well", "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": 126.0, "y": 126.0}}},
    "tags": ["fx", "overlay"],
}


def _place(angle: float, fallen: float) -> tuple[float, float]:
    """A fall from the edge: slow and then fast, with a small turn about the middle."""
    radius = RADIUS * (1 - fallen**2) * 0.8
    turn = angle + 0.5 * fallen**2
    return 126 + PX * radius * math.cos(turn), 126 + PX * radius * math.sin(turn)


def render_frame(row: str, index: int, count: int):
    del row
    c = Effect(FRAME_SIZE, scale=3)
    if index >= count - 1:
        return c.finish()
    for k in range(LINES):
        # They do not start together, and each falls one time in the clip and a half time after it.
        phase = (index / (count - 1) * 1.6 + k * 0.382) % 1.0
        head, tail = phase, max(0.0, phase - 0.34)
        if head < 0.06:
            continue
        angle = math.tau * k / LINES + 0.17 * (k % 3)
        n = 12
        line = [_place(angle, tail + (head - tail) * i / n) for i in range(n + 1)]
        full = min(1.0, (count - 1 - index) / 3)
        widths = [max(0.3, (3.4 if k % 2 else 2.4) * full * (i / n) ** 0.7 * min(1.0, 3 * (n - i) / n + 0.3)) for i in range(n + 1)]
        c.ribbon(line, [w + 1.3 for w in widths], INK, 0.9 * full)
        c.ribbon(line, widths, LEAF, 1.0, core=PALE, core_ratio=0.4)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": 126.0, "y": 126.0}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
