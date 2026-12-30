"""The fire that the Shadow Oni leaves when he flies: a red flame with a black edge and a hot middle. The fire about him is an ignition look, not a sheet. The last frame is clear."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "oni_fire_fx"
FRAME_SIZE = (160, 160)
ORIGIN = (80.0, 80.0)
ROWS = [("oni_fire_trail", 16, 40)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_ninja_shadow_oni_leader"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_oni_fire_fx", "display_name": "Oni Fire"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}
BLACK = (20, 6, 8)
RED = (222, 26, 16)
HOT = (255, 170, 44)


def _tongue(c: Effect, foot, height, width, lean, color, alpha):
    """One tongue of flame, with a hooked tip."""
    x, y = foot
    c.poly([(x - width, y), (x - width * 1.05, y - height * 0.35), (x - width * 0.35 + lean * 0.3, y - height * 0.68),
            (x + lean, y - height), (x + width * 0.45 + lean * 0.35, y - height * 0.6), (x + width, y - height * 0.28), (x + width * 0.9, y), (x + width * 0.5, y + width * 0.55), (x, y + width * 0.75), (x - width * 0.5, y + width * 0.55)], color, alpha)


def _fire(c: Effect, foot, size, index, alpha, seed=0):
    for grow, color in ((1.0, BLACK), (0.86, RED), (0.5, HOT)):
        for i, (dx, height, width) in enumerate(((-15, 0.7, 10), (14, 0.78, 10), (0, 1.0, 14))):
            flick = 0.88 + 0.12 * math.sin(index * 2.1 + i * 2.2 + seed)
            lean = 7 * math.sin(index * 1.3 + i * 1.9 + seed)
            _tongue(c, (foot[0] + dx * size, foot[1] - (1 - grow) * 4), 58 * size * height * flick * grow, width * size * grow, lean * size, color, alpha)


def render_frame(row: str, index: int, count: int):
    del row
    c = Effect(FRAME_SIZE, scale=3)
    if index == count - 1:
        return c.finish()
    t = index / (count - 1)
    size = (0.75 - 0.4 * t) * (0.6 + 0.4 * min(1.0, index / 2))
    _fire(c, (80, 104), size, index, fade(t, 0.6, 1.0))
    for p in particles(5, 4, angle=-math.pi / 2, spread=0.9):
        at = polar((80, 96), p.angle, 12 + 44 * p.speed * t)
        c.ellipse(at, 2.6 * (1 - t), 2.6 * (1 - t), HOT, fade(t, 0.5, 1.0))
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
