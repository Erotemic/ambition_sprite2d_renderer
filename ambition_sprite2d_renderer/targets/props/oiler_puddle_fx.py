"""The oil that Oiler's low hits leave (`smash.slick`): it spreads, lies there for two seconds and dries.

Flat ink with a gold edge of light, as his geyser has (`oiler_geyser_fx.py`).
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "oiler_puddle_fx"
FRAME_SIZE = (168, 168)
#: The surface of the ground in the picture. The move puts the middle of the picture 34 px under his middle.
FLOOR = 84.0
FRAME_MS, COUNT = 80, 26
INK, OIL, SHEEN, GLINT = (20, 14, 26), (44, 32, 54), (232, 176, 84), (255, 236, 178)
ROWS = [("oil_puddle", COUNT, FRAME_MS)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_oiler"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_oiler_puddle_fx", "display_name": "Oil on the Ground"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "oil_puddle", "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": 84.0, "y": 84.0}}},
    "tags": ["fx", "overlay"],
}


def _pool(half: float, deep: float, seed: float, t: float):
    """A pool seen nearly from its side: a lazy edge that moves a little."""
    points = []
    for k in range(44):
        a = math.tau * k / 44
        wave = 1 + 0.05 * math.sin(3 * a + seed) + 0.035 * math.sin(5 * a - 2.2 * t + seed)
        points.append((84 + half * wave * math.cos(a), FLOOR + deep * wave * math.sin(a)))
    return points


def render_frame(row: str, index: int, count: int):
    del row
    c = Effect(FRAME_SIZE, scale=3)
    if index >= count - 1:
        return c.finish()
    grown = smoothstep(min(1.0, (index + 1) / 4)) * (0.35 + 0.65 * smoothstep(min(1.0, (count - 1 - index) / 5)))
    t = index * FRAME_MS / 1000
    half, deep = 76 * grown, 9.5 * (0.5 + 0.5 * grown)
    c.poly(_pool(half + 3, deep + 3, 0.4, t), INK, 1.0)
    c.poly(_pool(half, deep, 0.4, t), OIL, 1.0)
    # One long light along the far edge. Two short ones would look like eyes.
    n, start = 16, -0.74 + 0.05 * math.sin(2.1 * t)
    line = [(84 + half * (start + 1.05 * i / n), FLOOR - deep * (0.36 + 0.3 * math.sin(math.pi * (0.12 + 0.76 * i / n)))) for i in range(n + 1)]
    c.ribbon(line, [max(0.3, 2.3 * math.sin(math.pi * i / n) ** 0.6) for i in range(n + 1)], SHEEN, 1.0, core=GLINT, core_ratio=0.3)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": 84.0, "y": 84.0}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
