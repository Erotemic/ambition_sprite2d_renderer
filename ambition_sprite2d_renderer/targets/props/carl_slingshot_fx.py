"""The small planet that Carl circles in his up special, with its dotted way. The last frame is clear."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.rig import clamp, smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "carl_slingshot_fx"
FRAME_SIZE = (240, 240)
ORIGIN = (120.0, 120.0)
ROWS = [("carl_slingshot_planet", 30, 33)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_carl_stargan"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_carl_slingshot_fx", "display_name": "Slingshot"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}
INK = (24, 20, 34)
SEA = (66, 146, 226)
SEA_LIGHT = (134, 206, 250)
LAND = (104, 190, 118)
CREAM = (255, 238, 190)
GOLD = (255, 200, 92)
#: Pixels of the picture for one pixel of the world, and the way of `smash.flight` round it.
PX, ORBIT = 1.2, 56.0


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index == count - 1:
        return c.finish()
    t = index / (count - 1)
    grown = smoothstep(clamp(index / 4, 0.0, 1.0))
    a = fade(t, 0.8, 1.0)
    # The way, as dots that run round it.
    for i in range(24):
        angle = i * math.tau / 24 + index * 0.05
        at = polar(ORIGIN, angle, ORBIT * PX)
        c.ellipse(at, 1.9, 1.9, GOLD if i % 3 else CREAM, 0.85 * a * grown)
    r = 25 * grown
    c.ellipse(ORIGIN, r + 3, r + 3, INK, a)
    c.ellipse(ORIGIN, r, r, SEA, a)
    c.ellipse((ORIGIN[0] - 5, ORIGIN[1] - 6), r * 0.6, r * 0.54, SEA_LIGHT, a)
    # Land goes by as it turns.
    for k, (lat, wide, tall) in enumerate(((-9, 10, 6), (6, 12, 7), (14, 7, 4))):
        phase = (index * 0.055 + k * 0.37) % 1.0
        x = math.cos(math.pi * phase)
        squash = math.sin(math.pi * phase)
        half = math.sqrt(max(0.0, r * r - lat * lat)) * 0.72
        if squash > 0.1:
            c.ellipse((ORIGIN[0] + x * half, ORIGIN[1] + lat * grown), wide * squash * grown, tall * grown, LAND, a)
    # A ring, tipped, in front.
    ring = [(ORIGIN[0] + 41 * grown * math.cos(u), ORIGIN[1] + 13 * grown * math.sin(u) - 8 * grown * math.cos(u)) for u in [math.pi * (0.02 + 0.96 * i / 24) for i in range(25)]]
    c.ribbon(ring, [6.4 * grown] * 25, INK, a)
    c.ribbon(ring, [3.4 * grown] * 25, CREAM, a)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
