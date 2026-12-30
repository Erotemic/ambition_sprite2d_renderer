"""Mallory's butterfly that multiplies (`smash.butterflies`): a small Lorenz line, never a living insect.

One `stroke` is a pen that goes round both wings one time and takes its line with it. The game begins
the next stroke when this one is half way, so there is always a line on each wing. `burst` is the end
of one, with the radius that hurts, and the moment when one becomes two.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet
from .mallory_butterfly_fx import COLOURS

TARGET_NAME = "mallory_fly_fx"
FRAME_SIZE = (168, 168)
#: Pixels of the picture for one pixel of the world. The move draws it `168 / PX / 56` times the usual size.
PX = 2.0
FRAME_MS = 40
STROKE, BURST = 17, 9
#: The part of the way that the line of one stroke covers.
LINE = 0.55
#: The radius of the burst, as the move states it.
RADIUS = 34.0
ROWS = [(f"{form}_fly_{what}", count, FRAME_MS) for form in COLOURS for what, count in (("stroke", STROKE), ("burst", BURST))]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "fade": "InItsFrames",
      "owners": ["npc_mallory", "npc_mallory_malice", "npc_mallory_heart_of_gold"]}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_mallory_fly_fx", "display_name": "Bifurcation"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": 84.0, "y": 84.0}}},
    "tags": ["fx", "overlay"],
}


def _wings(part: float) -> tuple[float, float]:
    """The place on the figure: the right wing, the crossing, the left wing, the crossing."""
    turn = math.tau * part
    x = 21.0 * math.sin(turn)
    # The wings lean outward and are wider above, as the attractor is.
    return x, -13.0 * math.sin(2 * turn) * (1.0 if math.sin(2 * turn) * 1 > 0 else 0.8) - 0.012 * x * x


def _stroke(c, colours, index: int) -> None:
    head = (index + 1) / (STROKE - 1) * (1 + LINE)
    n = 40
    for wing in (0, 1):
        color, core = colours[wing]
        # The half of the way that is on this wing.
        low, high = max(head - LINE, wing * 0.5, 0.0), min(head, wing * 0.5 + 0.5, 1.0)
        if high - low < 0.02:
            continue
        line, widths = [], []
        for i in range(n + 1):
            part = low + (high - low) * i / n
            x, y = _wings(part)
            line.append((84 + PX * x, 84 + PX * y))
            # Thin at the tail and full at the head of the whole line, not of this half.
            widths.append(max(0.35, 5.2 * min(1.0, (part - head + LINE) / LINE + 0.05) ** 0.8 * min(1.0, (head - part) * 14 + 0.35)))
        c.ribbon(line, widths, color, 1.0, core=core, core_ratio=0.45)


def _burst(c, colours, index: int) -> None:
    grown = 1 - (1 - (index + 1) / (BURST - 1)) ** 2.4
    left = 1 - index / (BURST - 1)
    for k in range(8):
        color, core = colours[k % 2]
        start = math.tau * k / 8
        line, widths = [], []
        for i in range(17):
            part = i / 16
            radius = RADIUS * (0.12 + 0.88 * grown) * (0.45 + 0.55 * part)
            angle = start + 0.9 * part * (1 if k % 2 else -1) + 0.3 * grown
            line.append((84 + PX * radius * math.cos(angle), 84 + PX * radius * math.sin(angle)))
            widths.append(max(0.3, 6.0 * left * math.sin(math.pi * min(1.0, part * 0.85 + 0.12))))
        c.ribbon(line, widths, color, 1.0, core=core, core_ratio=0.4)


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index < count - 1:
        form, _, what = row.split("_")
        (_stroke if what == "stroke" else _burst)(c, COLOURS[form], index)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": 84.0, "y": 84.0}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
