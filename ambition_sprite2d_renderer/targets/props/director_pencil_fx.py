"""The Director's blink: a red pencil crosses him out, and rough strokes draw him again.

Both rows are pencil on nothing: no glow and no spark. The last frame is clear.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade
from ...authoring.rig import clamp, smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "director_pencil_fx"
FRAME_SIZE = (160, 160)
ORIGIN = (80.0, 80.0)
ROWS = [("director_strike_out", 10, 34), ("director_redraw", 8, 28)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["director"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_director_pencil_fx", "display_name": "The Director's Pencil"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}

RED = (214, 38, 46)
GRAPHITE = (44, 46, 66)

# A man in a few quick lines, from the origin: each is one movement of the hand.
HEAD = [(13 * math.cos(a / 10 * math.tau - 1.9), -47 + 14 * math.sin(a / 10 * math.tau - 1.9)) for a in range(13)]
FIGURE = [
    HEAD,
    [(-14, -31), (-18, -12), (-15, 10), (-16, 34), (-20, 62)],
    [(13, -31), (18, -10), (14, 11), (17, 36), (19, 62)],
    [(-15, -29), (-28, -10), (-25, 8)],
    [(14, -29), (27, -12), (29, 7)],
    [(-15, 8), (0, 11), (15, 8)],
    [(-1, 14), (-6, 36), (-10, 61), (-20, 62)],
    [(1, 14), (6, 38), (9, 61), (19, 62)],
]
# Down through him, and across the first one.
CROSS = [
    [(-41, -58), (-12, -20), (14, 15), (43, 57)],
    [(42, -52), (13, -13), (-15, 21), (-40, 59)],
]


def _curve(points, upto, shake, seed):
    """The part of a line that the pencil has drawn, with the wobble of a hand."""
    out, steps = [], 26
    for i in range(round(steps * clamp(upto, 0.0, 1.0)) + 1):
        u = i / steps * (len(points) - 1)
        k = min(int(u), len(points) - 2)
        f = u - k
        p = [points[max(0, min(len(points) - 1, k + j))] for j in (-1, 0, 1, 2)]
        x, y = (
            0.5 * (2 * p[1][n] + (p[2][n] - p[0][n]) * f + (2 * p[0][n] - 5 * p[1][n] + 4 * p[2][n] - p[3][n]) * f * f
                   + (3 * p[1][n] - p[0][n] - 3 * p[2][n] + p[3][n]) * f ** 3)
            for n in (0, 1)
        )
        out.append((ORIGIN[0] + x + shake * math.sin(seed + (x + y) * 0.13), ORIGIN[1] + y + shake * math.cos(seed * 1.7 + (x - y) * 0.11)))
    return out


def _line(c: Effect, points, upto, width, color, alpha, *, shake=0.8, seed=0.0):
    line = _curve(points, upto, shake, seed)
    if len(line) > 1:
        # A pencil presses in the middle of a stroke and lifts at its ends.
        widths = [width * (0.18 + 0.82 * math.sin(math.pi * (i + 0.5) / len(line)) ** 0.55) for i in range(len(line))]
        c.ribbon(line, widths, color, alpha)


def render_frame(row, index, count):
    c = Effect(FRAME_SIZE, scale=3)
    t = index / max(1, count - 1)
    if t >= 1.0:
        return c.finish()
    if row == "director_strike_out":
        away = fade(t, 0.5, 0.97)
        for i, line in enumerate(FIGURE):
            _line(c, line, 1.0, 2.6, GRAPHITE, 0.8 * fade(t, 0.3, 0.8), seed=i)
        for i, line in enumerate(CROSS):
            _line(c, line, (t - 0.17 * i + 0.1) / 0.18, 6.0 - 0.8 * i, RED, away, shake=1.1, seed=4 + i)
    else:
        # Three quick passes, each nearer to the man than the last.
        away = fade(t, 0.45, 0.95)
        for turn in range(3):
            off = (3.6 - 1.6 * turn) * (1 - 0.5 * smoothstep(t))
            for i, line in enumerate(FIGURE):
                moved = [(x + off * math.cos(turn * 2.4 + i), y + off * math.sin(turn * 2.4 + i)) for x, y in line]
                _line(c, moved, (t - 0.09 * turn + 0.12) / 0.3, 1.8 + 0.5 * turn, GRAPHITE, (0.45 + 0.2 * turn) * away, seed=i + 5 * turn)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
