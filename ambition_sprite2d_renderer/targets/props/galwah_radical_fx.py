"""Radical Ascent: the steps of Galwah are root signs. Each has one hook more than the last, and the sign that was chosen.

The top of the bar is the middle of the picture: it is ground. The last frame is clear.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.rig import clamp, smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "galwah_radical_fx"
FRAME_SIZE = (160, 160)
ORIGIN = (80.0, 80.0)
ROWS = [(f"galwah_root_{n}_{sign}", 44, 33) for n in (1, 2, 3) for sign in ("plus", "minus")] + [(f"galwah_root_choice_{sign}", 8, 33) for sign in ("plus", "minus")]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_galwah"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_galwah_radical_fx", "display_name": "Radical Ascent"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}
INK = (22, 18, 46)
GOLD = (255, 206, 92)
PALE = (255, 246, 206)
BLUE = (120, 196, 255)
#: Half of the bar. The step of `smash.radical_ascent` is 56 pixels wide, and the picture is drawn 2.86 times the usual size.
HALF = 28.0


def _brush(c: Effect, points, width, color, alpha):
    """A line with round joints."""
    for a, b in zip(points, points[1:]):
        c.ribbon([a, b], [width / 2, width / 2], color, alpha)
    for x, y in points:
        c.ellipse((x, y), width / 2, width / 2, color, alpha)


def _sign(c: Effect, at, plus, size, alpha, color=PALE):
    x, y = at
    for width, ink in ((8.4, INK), (4.0, color)):
        _brush(c, [(x - size, y), (x + size, y)], width, ink, alpha)
        if plus:
            _brush(c, [(x, y - size), (x, y + size)], width, ink, alpha)


def _root(c: Effect, hooks: int, drawn: float, alpha: float, thin: bool):
    """The bar, the hook at its left end, and one more hook inside for each root below."""
    x, y = 80 - HALF, 80 + 3.5
    lines = []
    for k in range(hooks):
        inset = 14.0 * k
        lines.append([(x + inset - 8, y + 19), (x + inset - 5, y + 16), (x + inset - 1, y + 27), (x + inset + 5, y + 5.5 * k), (x + 2 * HALF - 3 * k, y + 5.5 * k)])
    for width, color in (((2.4, BLUE),) if thin else ((8.0, INK), (4.0, GOLD))):
        for line in lines:
            n = max(2, round(len(line) * drawn))
            _brush(c, line[:n], width, color, alpha)


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index == count - 1:
        return c.finish()
    plus = row.endswith("plus")
    if "choice" in row:
        a = fade(index / (count - 1), 0.3, 1.0) * 0.8
        _root(c, 1, 1.0, a, True)
        _sign(c, (80, 104), plus, 6, a, BLUE)
        return c.finish()
    hooks = int(row.split("_")[2])
    # Thin, then solid. At the end of its time it blinks and is gone.
    solid = index >= 4
    left = count - 2 - index
    if left < 9 and left % 3 == 0:
        return c.finish()
    _root(c, hooks, min(1.0, (index + 2) / 5), 1.0, not solid)
    if solid:
        _sign(c, (80 + 17, 80 + 24), plus, 7, 1.0)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
