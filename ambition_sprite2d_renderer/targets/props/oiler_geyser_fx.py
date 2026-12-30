"""Oiler's geyser: one thick column of black oil that he rides, with a foot, a crown and the slick it leaves.

The top follows the way of his up special (`smash.flight` in `movesets/oiler.ron`), so his feet are always on the crown.
The last frame is clear.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.rig import clamp, smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "oiler_geyser_fx"
FRAME_SIZE = (300, 300)
ORIGIN = (150.0, 150.0)
ROWS = [("oiler_geyser_column", 40, 33)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_oiler"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_oiler_geyser_fx", "display_name": "Oil Geyser"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}
INK = (12, 10, 18)
OIL = (34, 27, 46)
OIL_LIT = (78, 62, 92)
BRASS = (226, 172, 84)
SHINE = (255, 232, 170)
#: The ground is this far down the picture, and a pixel of the world is a pixel of the picture.
FLOOR = 288.0
CROWN = 22.0
RISE, RISES_S, FALLS_AT_S, GONE_S = 250.0, 0.55, 0.9, 1.15


def height(seconds: float) -> float:
    if seconds < FALLS_AT_S:
        # The dome of the crown is under his feet.
        return max(0.0, (RISE - CROWN) * min(1.0, seconds / RISES_S))
    left = 1.0 - (seconds - FALLS_AT_S) / (GONE_S - FALLS_AT_S)
    return (RISE - CROWN) * max(0.0, left) ** 1.5


def _edge(up: float, tall: float, seconds: float, side: int) -> float:
    """Half of the width of the column at `up` above the ground: wide at the foot and at the crown."""
    foot = 20 * math.exp(-up / 16)
    crown = 13 * math.exp(-(tall - up) / 13)
    wave = 3.4 * math.sin(up * 0.075 - seconds * 26 + side) + 1.8 * math.sin(up * 0.16 - seconds * 34 + 2 * side)
    return 21 + foot + crown + wave


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=2)
    if index == count - 1:
        return c.finish()
    seconds = (index + 1) * 0.033
    tall = height(seconds)
    x = 150.0
    # The slick spreads under it and is the last to go.
    wide = 26 + 40 * smoothstep(min(1.0, seconds / 0.9))
    dry = smoothstep(clamp((seconds - 1.12) / 0.2, 0.0, 1.0))
    c.ellipse((x, FLOOR), (wide + 3) * (1 - dry), 8 * (1 - dry), INK, 1.0)
    c.ellipse((x, FLOOR), wide * (1 - dry), 5.6 * (1 - dry), OIL, 1.0)
    c.ellipse((x - wide * 0.36, FLOOR - 1.4), wide * 0.34 * (1 - dry), 1.7 * (1 - dry), BRASS, 1.0)
    if tall > 10:
        rows = [tall * i / 40 for i in range(41)]
        for grow, color in ((3.4, INK), (0.0, OIL)):
            left = [(x - _edge(up, tall, seconds, -1) - grow, FLOOR - up) for up in rows]
            right = [(x + _edge(up, tall, seconds, 1) + grow, FLOOR - up) for up in reversed(rows)]
            # The crown is a dome, so the top is not cut.
            top = [(x + (_edge(tall, tall, seconds, 1) + grow) * math.cos(a), FLOOR - tall - (13 + grow) * math.sin(a)) for a in [math.pi * k / 10 for k in range(9, 0, -1)]]
            c.poly([*left, *top, *right], color, 1.0)
        # The light runs up its left side, and paler folds go up through it.
        lit = [up for up in rows if up < tall - 4]
        c.ribbon([(x - _edge(up, tall, seconds, -1) + 7, FLOOR - up) for up in lit], [6.0] * len(lit), BRASS, 1.0)
        c.ribbon([(x - _edge(up, tall, seconds, -1) + 6, FLOOR - up) for up in lit], [2.2] * len(lit), SHINE, 1.0)
        for lane, speed in ((3, 520), (13, 430)):
            for k in range(4):
                up = (k * 78 + seconds * speed) % 312
                if 14 < up < tall - 26:
                    c.ribbon([(x + lane + 2.5 * math.sin(up * 0.1), FLOOR - up), (x + lane + 1, FLOOR - up - 11), (x + lane - 1, FLOOR - up - 22)], [1.0, 5.0, 1.0], OIL_LIT, 1.0)
        # Drops break from the crown and fall outward.
        for k, p in enumerate(particles(33, 9, angle=-math.pi / 2, spread=2.3)):
            age = (seconds * 1.7 + k * 0.38) % 1.0
            side = math.cos(p.angle)
            at = (x + side * (30 + 52 * age), FLOOR - tall - 8 - 34 * p.speed * age + 92 * age * age)
            r = (3.0 + 3.6 * p.size) * (1 - 0.35 * age)
            if at[1] < FLOOR - 4:
                c.ellipse(at, r + 2, r + 2, INK, 1.0)
                c.ellipse(at, r, r, OIL, 1.0)
                c.ellipse((at[0] - r * 0.35, at[1] - r * 0.35), r * 0.34, r * 0.34, BRASS, 1.0)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
