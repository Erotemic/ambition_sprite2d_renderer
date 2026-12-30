"""The terms of the divergent series: each hop of Ramen Nujan writes its fraction under his foot. The last frame is clear."""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.rig import clamp, smoothstep
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "ramen_nujan_series_fx"
FRAME_SIZE = (160, 160)
ORIGIN = (80.0, 80.0)
ROWS = [(f"nujan_term_{n}", 22, 33) for n in range(1, 9)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_ramen_nujan"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_ramen_nujan_series_fx", "display_name": "Divergent Series"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}
INK = (24, 20, 34)
CHALK = (255, 246, 214)
AMBER = (255, 176, 66)
#: Each figure as strokes of one hand, in a box of 1 by 1.6.
FIGURES = {
    1: [[(0.3, 0.3), (0.55, 0.0), (0.55, 1.6)], [(0.25, 1.6), (0.85, 1.6)]],
    2: [[(0.1, 0.4), (0.3, 0.02), (0.75, 0.05), (0.9, 0.42), (0.6, 0.9), (0.05, 1.58), (0.98, 1.56)]],
    3: [[(0.1, 0.15), (0.6, 0.0), (0.9, 0.35), (0.42, 0.74), (0.95, 1.1), (0.65, 1.58), (0.05, 1.42)]],
    4: [[(0.7, 1.6), (0.7, 0.0), (0.05, 1.08), (1.0, 1.08)]],
    5: [[(0.9, 0.02), (0.2, 0.04), (0.15, 0.68), (0.72, 0.64), (0.95, 1.12), (0.6, 1.58), (0.05, 1.42)]],
    6: [[(0.8, 0.03), (0.25, 0.5), (0.08, 1.12), (0.45, 1.6), (0.92, 1.2), (0.55, 0.8), (0.14, 1.05)]],
    7: [[(0.05, 0.04), (0.95, 0.04), (0.4, 1.6)], [(0.25, 0.82), (0.8, 0.8)]],
    8: [[(0.55, 0.76), (0.12, 0.4), (0.5, 0.0), (0.88, 0.38), (0.5, 0.76), (0.06, 1.2), (0.5, 1.6), (0.95, 1.18), (0.55, 0.76)]],
}


def _write(c: Effect, figure: int, at, size: float, drawn: float, alpha: float) -> None:
    brush = []
    for line in FIGURES[figure]:
        smooth = [line[0], *line, line[-1]]
        for a, b, d, e in zip(smooth, smooth[1:], smooth[2:], smooth[3:]):
            for i in range(24):
                f = i / 24
                brush.append(tuple(
                    0.5 * (2 * b[n] + (d[n] - a[n]) * f + (2 * a[n] - 5 * b[n] + 4 * d[n] - e[n]) * f * f + (3 * b[n] - a[n] - 3 * d[n] + e[n]) * f**3)
                    for n in (0, 1)
                ))
    # A round brush, so a stroke can cross itself.
    brush = brush[: max(1, round(len(brush) * drawn))]
    for radius, color in ((4.4, INK), (2.3, CHALK)):
        for x, y in brush:
            c.ellipse((at[0] + (x - 0.5) * size, at[1] + (y - 0.8) * size), radius, radius, color, alpha)


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index == count - 1:
        return c.finish()
    term = int(row.rsplit("_", 1)[1])
    t = index / (count - 1)
    a = 1.0 if index < count - 3 else 0.5
    # The bar of the fraction is the step. It gives under his foot.
    give = 5 * math.exp(-index * 0.4)
    half = 34 * smoothstep(min(1.0, (index + 1) / 3))
    y = 80 + give
    for width, color in ((10.5, INK), (6.0, AMBER)):
        c.ribbon([(80 - half, y - 1), (80, y + give * 0.5), (80 + half, y - 1)], [width * 0.8, width, width * 0.8], color, a)
    if term > 1:
        _write(c, 1, (80, y - 24), 20, clamp(index / 3, 0.0, 1.0), a)
        _write(c, term, (80, y + 28), 25, clamp((index - 1) / 4, 0.0, 1.0), a)
    else:
        _write(c, 1, (80, y + 28), 25, clamp(index / 3, 0.0, 1.0), a)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
