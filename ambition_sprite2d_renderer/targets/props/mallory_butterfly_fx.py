"""The line of Mallory's up special: one wing of the Lorenz attractor for each half of the flight.

It is a drawn curve and never a living insect. The way is the one that the move flies
(`smash.flight` in `movesets/mallory.ron`), so she is always at the end of her line.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect, fade
from ...authoring.rig import clamp
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "mallory_butterfly_fx"
FRAME_SIZE = (240, 240)
#: Pixels of the picture for one pixel of the world. The move draws it `240 / PX / 56` times the usual size.
PX = 1.2
#: The middle of the picture is half way up the wing.
MIDDLE = (0.0, -60.0)
#: The way of one wing from its start, to the right, as the move states it.
WAY = [(48.0, 4.0), (84.0, -40.0), (72.0, -92.0), (36.0, -116.0), (0.0, -120.0)]
FLIES_S, STAYS_S, FRAME_MS = 0.5, 0.8, 40
COUNT = round((FLIES_S + STAYS_S) * 1000 / FRAME_MS)
COLOURS = {
    "chaos": (((226, 74, 214), (255, 214, 250)), ((84, 208, 240), (222, 250, 255))),
    "heart": (((255, 190, 66), (255, 244, 206)), ((255, 122, 150), (255, 226, 232))),
}
ROWS = [(f"{form}_wing_{half}", COUNT, FRAME_MS) for form in COLOURS for half in ("first", "second")]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "fade": "InItsFrames",
      "owners": ["npc_mallory", "npc_mallory_malice", "npc_mallory_heart_of_gold"]}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_mallory_butterfly_fx", "display_name": "Chaos Butterfly"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": 120.0, "y": 120.0}}},
    "tags": ["fx", "overlay"],
}


def at(part: float) -> tuple[float, float]:
    """The place on the way: the same curve through the points as `FlightLeg::at`."""
    points = [(0.0, 0.0), *WAY]
    u = clamp(part, 0.0, 1.0) * len(WAY)
    k = min(int(u), len(WAY) - 1)
    f = u - k
    a, b, c, d = (points[max(0, min(len(WAY), k + j))] for j in (-1, 0, 1, 2))
    return tuple(
        0.5 * (2 * b[n] + (c[n] - a[n]) * f + (2 * a[n] - 5 * b[n] + 4 * c[n] - d[n]) * f * f + (3 * b[n] - a[n] - 3 * c[n] + d[n]) * f**3)
        for n in (0, 1)
    )


def _strand(turn: int, part: float) -> tuple[float, float]:
    """The first strand is her way. The next ones wind about the eye of the wing, each nearer to it."""
    if turn == 0:
        return at(part)
    size = 0.98 - 0.24 * turn
    angle = 2.5 - math.tau * 1.04 * part
    x, y = 34 * size * math.cos(angle), 52 * size * math.sin(angle)
    # The eye leans to the crossing.
    return 43 + x - 0.16 * y, -60 + y


def render_frame(row: str, index: int, count: int):
    c = Effect(FRAME_SIZE, scale=3)
    if index == count - 1:
        return c.finish()
    form, _, half = row.split("_")
    color, core = COLOURS[form][half == "second"]
    seconds = index * FRAME_MS / 1000
    flown = clamp((seconds + FRAME_MS / 1000) / FLIES_S, 0.0, 1.0)
    left = fade(clamp((seconds - FLIES_S) / STAYS_S, 0.0, 1.0), 0.45, 1.0)
    for turn in range(4):
        drawn = clamp(flown - 0.05 * turn, 0.0, 1.0)
        n = round(56 * drawn)
        if n < 3:
            continue
        line = [_strand(turn, i / 56) for i in range(n + 1)]
        line = [(120 + (x - MIDDLE[0]) * PX, 120 + (y - MIDDLE[1]) * PX) for x, y in line]
        width = 5.4 if turn == 0 else 2.6 - 0.4 * turn
        # Thin where it began and bright at its end while she flies.
        widths = [width * (0.4 + 0.6 * (i / n) ** 0.7) * min(1.0, 5 * i / n + 0.1, 6 * (n - i) / n + 0.35) for i in range(n + 1)]
        c.ribbon(line, widths, color, left * (1.0 if turn == 0 else 0.72 - 0.12 * turn), core=core if turn == 0 else None, core_ratio=0.42)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": 120.0, "y": 120.0}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
