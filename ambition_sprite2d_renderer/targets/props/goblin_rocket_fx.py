"""The Goblin's scrap rocket: a bent tin on his back that burns, and the bang at its end. The last frame is clear."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.rig import clamp, smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "goblin_rocket_fx"
FRAME_SIZE = (160, 160)
ORIGIN = (80.0, 80.0)
ROWS = [("goblin_rocket_burn", 24, 33), ("goblin_rocket_bang", 10, 38)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["goblin"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_goblin_rocket_fx", "display_name": "Scrap Rocket"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}
INK = (24, 20, 34)
RUST = (176, 74, 46)
TIN = (196, 204, 214)
TIN_DARK = (124, 134, 152)
FLAME = (255, 146, 40)
HOT = (255, 236, 150)
SMOKE = (176, 170, 178)
#: The splutter before it lights, in frames.
LIGHTS = 5


def _shape(c, points, color, ink=2.6):
    """A flat piece with a thick ink line."""
    for a, b in zip(points, [*points[1:], points[0]]):
        c.ribbon([a, b], [ink * 2, ink * 2], INK, 1.0)
        c.ellipse(a, ink, ink, INK, 1.0)
    c.poly(points, color, 1.0)


def _rocket(c: Effect, shake: float) -> None:
    x, y = 80 + shake, 74 - shake * 0.5
    # The tin is bent: its top half leans more than its foot.
    _shape(c, [(x - 9, y + 26), (x - 20, y + 38), (x - 16, y + 18)], RUST)
    _shape(c, [(x + 9, y + 26), (x + 20, y + 38), (x + 14, y + 16)], RUST)
    _shape(c, [(x - 9, y + 28), (x - 11, y + 2), (x - 5, y - 24), (x + 11, y - 21), (x + 8, y + 3), (x + 9, y + 28)], TIN)
    c.poly([(x + 3, y + 27), (x + 2, y + 3), (x + 6, y - 21), (x + 10, y - 20), (x + 7, y + 3), (x + 8, y + 27)], TIN_DARK, 1.0)
    _shape(c, [(x - 5, y - 24), (x + 7, y - 42), (x + 11, y - 21)], RUST)
    # A stitched patch, and the strap.
    c.poly([(x - 9, y - 4), (x + 3, y - 6), (x + 4, y + 6), (x - 8, y + 8)], (214, 164, 86), 1.0)
    for dx, dy in ((-9, 2), (-3, 1), (3, 0)):
        c.ribbon([(x + dx - 1.5, y + dy - 9 + 3), (x + dx + 1.5, y + dy - 9 + 7)], [1.3, 1.3], INK, 1.0)
    c.ribbon([(x - 11, y + 14), (x, y + 17), (x + 9, y + 13)], [3.4, 3.4, 3.4], (92, 60, 42), 1.0)


def _flame(c: Effect, index: int, power: float) -> None:
    flick = 0.84 + 0.16 * math.sin(index * 2.7)
    long = 46 * power * flick
    lean = 5 * math.sin(index * 1.7)
    foot = (80, 102)
    for width, length, color in ((13, 1.0, FLAME), (7.5, 0.66, HOT)):
        tip = (foot[0] + lean, foot[1] + long * length)
        c.poly([(foot[0] - width * 0.7, foot[1]), (foot[0] - width, foot[1] + long * length * 0.36), tip,
                (foot[0] + width, foot[1] + long * length * 0.3), (foot[0] + width * 0.7, foot[1])], color, 1.0)


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index == count - 1:
        return c.finish()
    if row == "goblin_rocket_burn":
        if index < LIGHTS:
            # It coughs smoke and one spark before it goes.
            for p in particles(11, 5, angle=math.pi / 2, spread=1.6):
                at = polar((80, 104), p.angle, 8 + 5 * index * p.speed)
                c.ellipse(at, 4 + 3 * p.size + index, 4 + 3 * p.size + index, SMOKE, 0.75 - 0.12 * index)
            if index % 2:
                _flame(c, index, 0.3)
        else:
            _flame(c, index, 1.0)
        _rocket(c, 2.2 * math.sin(index * 2.9))
        return c.finish()
    t = index / (count - 1)
    q = smoothstep(min(1.0, t * 1.6))
    a = fade(t, 0.72, 0.98)
    spikes = 11
    for size, color in ((1.0, INK), (0.92, FLAME), (0.56, HOT)):
        ring = [polar((80, 80), i * math.pi / spikes + 0.2, (58 if i % 2 == 0 else 34) * size * (0.35 + 0.65 * q) + 2 * (i % 3)) for i in range(spikes * 2)]
        c.poly(ring, color, a)
    for i, p in enumerate(particles(27, 9)):
        at = polar((80, 80), p.angle, (20 + 58 * p.speed) * q)
        turn = p.spin * 5 * t
        c.poly([polar(at, turn + k * math.tau / 4, 4 + 3 * p.size) for k in range(4)], TIN if i % 2 else RUST, a)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
