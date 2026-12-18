"""Draw base-form effects for Fia's three special moves."""
from pathlib import Path

from ...authoring.fx_motion import Effect, fade
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from .fia_strike_fx import HOT_RED, RED, pressure_ring
from .void_combat_fx import FRAME_SIZE, ORIGIN, ROWS as VOID_ROWS, _frame_meta

TARGET_NAME = "fia_base_combat_fx"
EFFECTS = {
    "void_compression_burst": "fia_pressure_burst",
    "void_collapse_ring": "fia_ground_pulse",
    "void_lift_jet": "fia_lift_pulse",
}
ROWS = [(EFFECTS[row], count, ms) for row, count, ms in VOID_ROWS if row in EFFECTS]


def render_frame(row, index, count):
    canvas = Effect(FRAME_SIZE, scale=3)
    t = index / max(1, count - 1)
    if t >= 1:
        return canvas.finish()
    p = smoothstep(t)
    alpha = fade(t, .20, .94)
    if row == "fia_pressure_burst":
        radius = 17 + 31 * p
        canvas.glow(ORIGIN, radius * 1.24, RED, .45 * alpha)
        pressure_ring(canvas, ORIGIN, radius, .28 + 1.9 * t, alpha, aspect=.78)
        canvas.glint(ORIGIN, 19 * (1 - p), HOT_RED, fade(t, .05, .60), aspect=.7)
    elif row == "fia_ground_pulse":
        radius = 16 + 45 * p
        canvas.glow(ORIGIN, radius, RED, .29 * alpha, aspect=.28)
        pressure_ring(canvas, ORIGIN, radius, .12 + .85 * t, alpha, aspect=.27)
    elif row == "fia_lift_pulse":
        x, y = ORIGIN
        foot = (x - 4 * p, y + 16 * p)
        canvas.glow(foot, 24, RED, .39 * alpha)
        pressure_ring(canvas, foot, 14 + 18 * p, .65 + 1.5 * t, alpha, aspect=.42)
        canvas.ribbon([(x + 1, y - 6), (x - 2, y + 15), (x - 10, y + 30 + 28 * p)],
                      [.35, 5.2 * (1 - .6 * p), .10], RED, alpha, core=HOT_RED)
    else:
        raise ValueError(row)
    return canvas.finish()


def render(out_dir, **opts):
    output = build_sheet(
        target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame,
        frame_size=FRAME_SIZE, frame_meta_fn=_frame_meta, auto_crop=False,
        fx={"cue_family": "fia_combat", "residency": "Core", "fade": "InItsFrames"},
    )
    return [output[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "preview")]
