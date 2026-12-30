"""One beat of Wren's wings: feathers go down on the push, and three small butterflies fly off on their own way.

The butterflies are living ones, with soft wings, and each is a little different.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "wren_wings_fx"
FRAME_SIZE = (256, 256)
MIDDLE = 128.0
FRAME_MS, COUNT = 38, 27
INK, WHITE, PALE = (62, 40, 96), (250, 246, 255), (214, 196, 246)
ROWS = [("wren_wing_beat", COUNT, FRAME_MS)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_wren"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_wren_wings_fx", "display_name": "Wing Beat"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": MIDDLE, "y": MIDDLE}}},
    "tags": ["fx", "overlay"],
}
#: For each feather: where it starts across, how far it falls and to which side, and its size.
FEATHERS = ((-34, 58, -26, 13), (-14, 78, -8, 16), (12, 70, 12, 14), (34, 54, 30, 13), (2, 46, -18, 11))
#: For each butterfly: its way (across, up), its flutter, its size, and its two colours.
BUTTERFLIES = ((-62, 74, 0.0, 9.0, (250, 176, 74), (255, 226, 150)), (54, 92, 2.0, 7.5, (150, 200, 250), (226, 242, 255)), (16, 58, 4.1, 6.5, (242, 150, 196), (255, 218, 236)))


def _turned(points, x, y, size, turn):
    c, s = math.cos(turn), math.sin(turn)
    return [(x + size * (u * c - v * s), y + size * (u * s + v * c)) for u, v in points]


def _round(points, steps=5):
    """A closed smooth outline through ``points``."""
    out, n = [], len(points)
    for i in range(n):
        a, b, c, d = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3) for q in (0, 1)))
    return out


VANE = _round([(0, -1.25), (0.36, -0.7), (0.34, 0.3), (0.1, 0.9), (-0.1, 0.9), (-0.34, 0.3), (-0.3, -0.7)])
UPPER = _round([(0.05, -0.1), (0.5, -1.0), (1.25, -1.05), (1.35, -0.4), (0.75, 0.05)])
LOWER = _round([(0.05, 0.05), (0.75, 0.05), (1.0, 0.55), (0.6, 0.95), (0.2, 0.6)])


def _feather(c: Effect, x, y, size, turn):
    for grow, color in ((1.0, INK), (0.0, WHITE)):
        c.poly(_turned([(u * (size + 2.2 * grow) / size, v * (size + 2.2 * grow) / size) for u, v in VANE], x, y, size, turn), color, 1.0)
    c.line(_turned([(0, -0.8), (0.03, 0.2), (0, 1.35)], x, y, size, turn), PALE, 2.0, 1.0)


def _butterfly(c: Effect, x, y, size, turn, open_, main, light):
    for side in (-1, 1):
        for wing in (LOWER, UPPER):
            shape = lambda k: _turned([(side * u * open_ * k, v * k) for u, v in wing], x, y, size, turn)
            c.poly(shape(1.0 + 1.9 / size), INK, 1.0); c.poly(shape(1.0), main, 1.0)
            middle = [(0.6 * u + 0.25, 0.6 * v - (0.16 if wing is UPPER else -0.16)) for u, v in wing]
            c.poly(_turned([(side * u * open_, v) for u, v in middle], x, y, size, turn), light, 1.0)
    c.poly(_turned([(-0.1, -0.5), (0.1, -0.5), (0.12, 0.6), (-0.12, 0.6)], x, y, size, turn), INK, 1.0)
    for side in (-1, 1):
        c.line(_turned([(0, -0.5), (side * 0.3, -1.0)], x, y, size, turn), INK, 1.3, 1.0)


def render_frame(row: str, index: int, count: int):
    del row
    c = Effect(FRAME_SIZE, scale=3)
    if index >= count - 1:
        return c.finish()
    t = index / (count - 2)
    for k, (x, fall, side, size) in enumerate(FEATHERS):
        life = min(1.0, t / 0.8)
        if life >= 1:
            continue
        down = 1 - (1 - life) ** 2.4
        sway = math.sin(life * 7 + k * 1.9)
        _feather(c, MIDDLE + x + side * down + 7 * sway * life, MIDDLE + 6 + fall * down, size * min(1.0, 0.55 + index * 0.2) * min(1.0, (1 - life) * 3.2), 0.5 * sway + side * 0.02 + 0.15 * k)
    for k, (across, up, beat, size, main, light) in enumerate(BUTTERFLIES):
        away = t ** 0.9
        x = MIDDLE + 0.2 * across + across * away + 9 * math.sin(6.0 * t + beat)
        y = MIDDLE + 14 - up * away - 6 * math.sin(11.0 * t + beat)
        open_ = 0.28 + 0.72 * abs(math.cos(index * 1.15 + beat))
        grown = size * min(1.0, 0.4 + index * 0.15) * min(1.0, (1 - t) * 4.0)
        if grown > 1:
            _butterfly(c, x, y, grown, 0.35 * math.sin(5 * t + beat) + 0.25 * (1 if across > 0 else -1), open_, main, light)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": MIDDLE, "y": MIDDLE}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
