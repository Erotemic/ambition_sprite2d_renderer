"""Wren's combat effects. The last frame is clear."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import WHITE, Effect, fade, particles, polar
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "agent_combat_fx"
FRAME_SIZE = (200, 200)
ORIGIN = (100.0, 100.0)
ROWS = [
    ("wren_bolts", 11, 32), ("wren_wrench_ring", 10, 28), ("wren_floor_crack", 11, 34), ("wren_feathers", 14, 36),
]
FX = {"cue_family": "agent_combat", "residency": "Core", "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_agent_combat_fx", "display_name": "Agent Combat Effects"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "agent", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "agent", "overlay"],
}

GOLD = (255, 178, 58)
PALE = (255, 240, 196)
VIOLET = (146, 96, 222)
STEEL = (214, 218, 236)


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def _wren(c: Effect, row: str, t: float) -> None:
    a = fade(t, 0.45, 0.97)
    q = smoothstep(t)
    x, y = ORIGIN
    if row == "wren_bolts":
        c.glow(ORIGIN, 40, GOLD, 0.4 * a)
        c.glint(ORIGIN, 34 * (1 - 0.8 * t), WHITE, fade(t, 0.15, 0.7))
        for p in particles(57, 9):
            at = polar(ORIGIN, p.angle, (18 + 66 * p.speed) * q)
            r = 3.4 + 3.4 * p.size
            turn = p.spin * 4 * t
            c.poly([polar(at, turn + i * math.tau / 6, r) for i in range(6)], GOLD if p.tone < 0.6 else STEEL, a)
            c.ellipse(at, r * 0.42, r * 0.42, (74, 50, 120), a)
    elif row == "wren_wrench_ring":
        c.arc(ORIGIN, 58 + 14 * q, -1.2 + 5.2 * t, 3.6 * (1 - 0.4 * t), 11 * (1 - 0.7 * t), GOLD, a, core=WHITE)
        c.arc(ORIGIN, 44 + 10 * q, 1.9 + 5.2 * t, 2.8 * (1 - 0.4 * t), 7 * (1 - 0.7 * t), VIOLET, a * 0.9, core=PALE)
    elif row == "wren_floor_crack":
        c.glow((x, y + 20), 60, GOLD, 0.38 * a, aspect=0.35)
        c.ring((x, y + 20), 26 + 58 * q, 4.0 * (1 - 0.5 * t), GOLD, a, aspect=0.28, phase=t, count=3, core=WHITE)
        for i in range(7):
            side = (i - 3) / 3
            tip = (x + side * 86 * min(1.0, 0.4 + q), y + 22 + 8 * abs(side))
            mid = (x + side * 42 + 5 * (-1) ** i, y + 18 - 5 * (-1) ** i)
            c.ribbon([(x + side * 8, y + 20), mid, tip], [3.6 * (1 - 0.6 * t), 2.4 * (1 - 0.6 * t), 0.2], VIOLET, a, core=PALE)
        for p in particles(91, 9, angle=-math.pi / 2, spread=2.2):
            at = polar((x, y + 18), p.angle, (16 + 64 * p.speed) * q)
            s = 2.0 + 3.4 * p.size
            c.poly([polar(at, p.angle + k * math.tau / 3 + 3 * t, s) for k in range(3)], STEEL, a)
    else:
        for p in particles(8, 13):
            at = polar(ORIGIN, p.angle, (14 + 74 * p.speed) * q)
            at = (at[0] + 6 * math.sin(7 * t + p.delay * 9), at[1] + 26 * t * t)
            turn = p.angle + p.spin * 1.6 * t
            tip, root = polar(at, turn, 11 + 7 * p.size), polar(at, turn + math.pi, 9)
            c.ribbon([root, at, tip], [0.4, 4.6 * (1 - 0.35 * t), 0.2], VIOLET if p.tone < 0.6 else GOLD, a, core=PALE)
        c.ring((x, y + 30), 16 + 40 * q, 2.4, VIOLET, a, aspect=0.32, phase=2 * t, count=3, core=PALE)


def render_frame(row, index, count):
    c = Effect(FRAME_SIZE, scale=3)
    t = index / max(1, count - 1)
    if t < 1.0:
        _wren(c, row, t)
    return c.finish()


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
