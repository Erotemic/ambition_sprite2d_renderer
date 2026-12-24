"""Draw base-form effects for Fia's three special moves."""
import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from .fia_strike_fx import BLOOD_RED, HOT_RED, WHITE_HOT, orbit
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
        radius = 27 + 27 * p
        hot = max(0., 1 - t / .55)
        canvas.glow(ORIGIN, radius * 1.5, BLOOD_RED, .50 * alpha)
        canvas.ellipse(ORIGIN, 17 * hot + .5, 17 * hot + .5, HOT_RED, .6 * hot)
        canvas.ellipse(ORIGIN, 10 * hot + .5, 10 * hot + .5, WHITE_HOT, hot)
        # Three turns about one point, in three planes: a ball of rotation.
        for k, tilt in enumerate((.15, .15 + math.pi / 3, .15 + 2 * math.pi / 3)):
            orbit(canvas, ORIGIN, (radius * 1.15, radius * .44), tilt + .5 * t, 2.1 * k + 5.2 * p,
                  4.4 - 1.6 * t, 7.6 * (1 - .6 * t), alpha)
    elif row == "fia_ground_pulse":
        radius = 24 + 40 * p
        canvas.glow(ORIGIN, radius * 1.2, BLOOD_RED, .40 * alpha, aspect=.30)
        for k in range(3):
            orbit(canvas, ORIGIN, (radius * (1.08 - .26 * k), radius * (.36 - .08 * k)), 0.,
                  2.1 * k + 4.6 * p, 3.6 - 1.2 * t, (7.0 - 1.4 * k) * (1 - .6 * t), alpha)
    elif row == "fia_lift_pulse":
        x, y = ORIGIN
        foot = (x - 4 * p, y + 16 * p)
        canvas.glow(foot, 30, BLOOD_RED, .45 * alpha)
        # A spring under her feet: it opens as she leaves it.
        for k in range(4):
            orbit(canvas, (foot[0] - 2.2 * k, foot[1] - 8 + (7 + 7 * p) * k), (12 + 3.5 * k + 9 * p, 4 + 1.2 * k + 3 * p),
                  -.12, 1.4 * k + 5.0 * p, 4.6 - 1.4 * t, 5.6 * (1 - .55 * t), alpha)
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
