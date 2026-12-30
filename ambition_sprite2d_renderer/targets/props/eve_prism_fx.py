"""Eve's pane of glass: it opens from her palm like a fan, a white line goes in, and six colours come out.

The picture's middle is where the move puts it, before her palm. The pane stands across the way that she faces.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "eve_prism_fx"
FRAME_SIZE = (256, 256)
MIDDLE = 128.0
#: Pixels of the picture for one pixel of the world. The move draws it `256 / PX / 56` times the usual size.
PX = 2.0
FRAME_MS, COUNT = 42, 20
#: The frames in which the pane is open, the colours are out, and it breaks.
OPEN, COLOURS, BREAKS = 3, 4, 11
#: Half of the pane's height and width, in world pixels.
TALL, WIDE = 38.0, 11.0
INK, GLASS, EDGE, SHINE = (44, 30, 70), (190, 226, 250), (236, 248, 255), (255, 255, 255)
SPECTRUM = ((240, 62, 70), (250, 150, 44), (250, 222, 70), (86, 206, 110), (70, 150, 250), (164, 92, 240))
ROWS = [("eve_prism_pane", COUNT, FRAME_MS)]
FX = {"cue_family": "generic_action", "residency": "OwnedByCharacter", "owners": ["npc_eve"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_eve_prism_fx", "display_name": "Prism"},
    "body": {"body_plan": "Effect", "body_kind": "Burst", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": MIDDLE, "y": MIDDLE}}},
    "tags": ["fx", "overlay"],
}


def _at(x: float, y: float):
    return MIDDLE + PX * x, MIDDLE + PX * y


def _pane(part: float):
    """The pane as a tall leaning crystal. `part` opens it from the palm, at its middle left."""
    tall, wide = TALL * part, WIDE * (0.4 + 0.6 * part)
    return [_at(-0.35 * wide, -tall), _at(0.75 * wide, -0.82 * tall), _at(wide, 0.55 * tall), _at(0.1 * wide, tall), _at(-wide, 0.7 * tall), _at(-0.85 * wide, -0.6 * tall)]


def _strip(c: Effect, a, b, start: float, end: float, color, alpha=1.0):
    (ax, ay), (bx, by) = a, b
    length = math.hypot(bx - ax, by - ay)
    nx, ny = -(by - ay) / length, (bx - ax) / length
    c.poly([(ax + nx * start, ay + ny * start), (bx + nx * end, by + ny * end), (bx - nx * end, by - ny * end), (ax - nx * start, ay - ny * start)], color, alpha)


def render_frame(row: str, index: int, count: int):
    del row
    c = Effect(FRAME_SIZE, scale=3)
    if index >= count - 1:
        return c.finish()
    if index < BREAKS:
        # The colours, behind the pane: they fly out fast, and thin at the end of the stand.
        if index >= COLOURS - 1:
            out = min(1.0, (index - COLOURS + 2) / 3)
            thin = 1.0 if index < BREAKS - 3 else (BREAKS - index) / 4
            for k, color in enumerate(SPECTRUM):
                angle = math.radians(-27 + 54 * k / 5)
                far = 54 * out
                end = (far * math.cos(angle) + 3, far * math.sin(angle))
                _strip(c, _at(3, (k - 2.5) * 1.6), _at(*end), 1.6 * thin, PX * 4.6 * out * thin, color, 1.0)
            # The white line that goes in, from her palm.
            _strip(c, _at(-30, 0), _at(2, 0), PX * 1.2 * thin, PX * 2.4 * thin, SHINE, 1.0)
        part = min(1.0, (index + 1) / OPEN)
        pane = _pane(part)
        c.poly(pane, GLASS, 0.5)
        closed = [*pane, pane[0]]
        c.ribbon(closed, [5.6] * 7, INK, 1.0)
        c.ribbon(closed, [2.4] * 7, EDGE, 1.0)
        # One facet, and a gleam that runs down it.
        c.line([pane[0], _at(0.15 * WIDE, 0.1 * TALL * part), pane[3]], EDGE, 2.0, 0.85)
        gleam = -0.8 + 1.5 * index / BREAKS
        _strip(c, _at(-0.6 * WIDE, gleam * TALL * part * 0.7 + 5), _at(0.62 * WIDE, gleam * TALL * part * 0.7 - 5), 5, 5, SHINE, 0.8)
        return c.finish()
    # It breaks into flakes, and each one catches the light in its own colour as it turns.
    t = (index - BREAKS) / (count - 2 - BREAKS)
    for k in range(17):
        down = -1 + 2 * (k + 0.5) / 17
        side = math.sin(k * 2.4)
        x = side * WIDE * 0.8 + (10 + 16 * abs(math.sin(k * 1.3))) * t * (1 if side > -0.5 else -1)
        y = down * TALL + (10 * math.sin(k * 1.9) - 8) * t + 34 * t * t
        turn = k * 1.1 + 5 * t * (1 if k % 2 else -1)
        size = PX * (4.8 - 0.5 * (k % 4)) * (1 - t) ** 0.7
        if size < 1:
            continue
        px, py = _at(x, y)
        wide = 0.35 + 0.65 * abs(math.cos(turn))
        shape = lambda grow: [(px + (size + grow) * (u * wide * math.cos(turn) - v * math.sin(turn)), py + (size + grow) * (u * wide * math.sin(turn) + v * math.cos(turn))) for u, v in ((1, 0), (0.1, 0.9), (-0.8, 0.2), (-0.2, -1))]
        lit = (index + k) % 4 == 0
        c.poly(shape(2.6), INK, 1.0)
        c.poly(shape(0), SHINE if lit else (GLASS if k % 3 else SPECTRUM[k % 6]), 1.0)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": MIDDLE, "y": MIDDLE}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
