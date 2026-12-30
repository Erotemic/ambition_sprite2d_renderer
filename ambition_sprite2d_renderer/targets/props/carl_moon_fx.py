"""The small planet that strikes for Carl Stargan: it goes over the place of his blow and under it.

The three boxes of each attack are on the same way (`movesets/carl_stargan.ron`), one after the other.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet
from .carl_slingshot_fx import CREAM, GOLD, INK, LAND, SEA, SEA_LIGHT

TARGET_NAME = "carl_moon_fx"
FRAME_SIZE = (168, 168)
#: Pixels of the picture for one pixel of the world at the usual size, and the size of the blow it is drawn for.
PX, BLOW = 3.0, 25.0
FRAME_MS, COUNT = 20, 11
ROWS = [("carl_moon", COUNT, FRAME_MS)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_carl_stargan"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_carl_moon_fx", "display_name": "A Planet of His"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "carl_moon", "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": 84.0, "y": 84.0}}},
    "tags": ["fx", "overlay"],
}


def _way(part: float) -> tuple[float, float]:
    """A curve through the middles of the three boxes, in parts of the size of the blow."""
    turn = math.radians(-128 + 212 * part)
    return 84 + PX * BLOW * (0.02 + 0.62 * math.cos(turn)), 84 + PX * BLOW * (0.02 + 0.72 * math.sin(turn))


def render_frame(row: str, index: int, count: int):
    del row
    c = Effect(FRAME_SIZE, scale=3)
    if index >= count - 1:
        return c.finish()
    part = index / (count - 2)
    tail = max(0.0, part - 0.5)
    n = 14
    line = [_way(tail + (part - tail) * i / n) for i in range(n + 1)]
    if part > 0.05:
        c.ribbon(line, [max(0.3, 10 * (i / n) ** 1.2) for i in range(n + 1)], GOLD, 0.95, core=CREAM, core_ratio=0.4)
    x, y = _way(part)
    size = PX * 6.6
    ball = [(x + size * math.cos(math.tau * k / 28), y + size * math.sin(math.tau * k / 28)) for k in range(28)]
    c.poly([(x + (px - x) * 1.2, y + (py - y) * 1.2) for px, py in ball], INK, 1.0)
    c.poly(ball, SEA, 1.0)
    c.poly([(x - 0.24 * size + (px - x) * 0.52, y - 0.3 * size + (py - y) * 0.4) for px, py in ball], SEA_LIGHT, 1.0)
    # The land goes round as it flies.
    slide = 0.5 * size * math.cos(math.pi * (0.2 + part))
    c.poly([(x + slide + (px - x) * 0.34, y + 0.3 * size + (py - y) * 0.36) for px, py in ball], LAND, 1.0)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": 84.0, "y": 84.0}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
