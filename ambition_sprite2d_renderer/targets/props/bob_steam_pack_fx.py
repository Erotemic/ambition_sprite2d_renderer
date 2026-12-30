"""One puff of Bob's steam pack, down from the nozzle. The last frame is clear."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.rig import clamp, smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "bob_steam_pack_fx"
FRAME_SIZE = (160, 160)
ORIGIN = (80.0, 80.0)
ROWS = [("bob_steam_jet", 10, 36)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_bob"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_bob_steam_pack_fx", "display_name": "Steam Pack"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}
INK = (24, 20, 34)
WHITE = (248, 250, 252)
SHADE = (190, 204, 222)


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index == count - 1:
        return c.finish()
    t = index / (count - 1)
    # It gets thin and is gone: a cloud that fades would show its puffs.
    thin = 1.0 - smoothstep(clamp((t - 0.55) / 0.45, 0.0, 1.0)) * 0.8
    a = 1.0
    puffs = [((x * (0.4 + 0.6 * t), 6 + y * (0.35 + 0.9 * t)), r * (0.55 + 0.75 * t) * thin) for (x, y), r in (((0, 8), 11), ((-11, 26), 13), ((12, 30), 14), ((-3, 46), 16))]
    # One ink line round all of the cloud, then the cloud, then its shade below.
    for grow, color in ((2.6, INK), (0.0, SHADE), (-2.2, WHITE)):
        for (x, y), r in puffs:
            lift = 1.6 if color == WHITE else 0.0
            c.ellipse((80 + x, 62 + y - lift), r + grow, r + grow, color, a)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
