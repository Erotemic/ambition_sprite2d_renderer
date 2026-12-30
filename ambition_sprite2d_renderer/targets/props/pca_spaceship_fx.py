"""The lightweight spaceship of the Game of Life, for the Perfect Cellular Automaton to ride.

It is the true pattern: each picture is the next generation. The ride lasts as long as his up special.
"""

from __future__ import annotations

import math
from pathlib import Path

from ...authoring.sheet_build import build_sheet
from ..projectiles._pca_life_common import generation, parse_pattern
from ._character_vfx_common import Canvas, fade, smoothstep
from .pca_vfx import ACID, CYAN, EMERALD_GLOW, _cell

TARGET_NAME = "pca_spaceship_fx"
FRAME_SIZE = (144, 144)
ORIGIN = (72.0, 72.0)
#: The ship alone is drawn at the usual size of an effect, so it fills its picture.
CELL = {"pca_spaceship_ride": 15.0, "pca_spaceship_alone": 27.0}
ROWS = [("pca_spaceship_ride", 24, 33), ("pca_spaceship_alone", 6, 33)]
FX = {"cue_family": "pca", "residency": "OwnedByCharacter", "owners": ["perfect_cellular_automaton"], "fade": "InItsFrames"}
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "fx_pca_spaceship_fx", "display_name": "Lightweight Spaceship"},
    "body": {"body_plan": "Effect", "body_kind": "Overlay", "mass_class": "Light", "locomotion_hint": "Stationary", "traits": ["fx", "overlay"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": ROWS[0][0], "events": []}},
    "sockets": {"origin": {"source": f"{TARGET_NAME}.geometry", "point": {"x": ORIGIN[0], "y": ORIGIN[1]}}},
    "tags": ["fx", "overlay"],
}

#: It flies to the right: its long side is the deck, and he stands on it.
SHIP = parse_pattern([".####", "#...#", "....#", "#..#."])


def _phase(index: int) -> list[tuple[float, float]]:
    """The cells of one generation about their own middle, so the pattern works on its place."""
    cells = generation(SHIP, index % 4)
    xs, ys = [x for x, _ in cells], [y for _, y in cells]
    mx, my = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return [(x - mx, y - my) for x, y in cells]


def render_frame(row: str, index: int, count: int):
    c = Canvas(FRAME_SIZE)
    if index == count - 1:
        return c.finish()
    t = index / (count - 1)
    cell = CELL[row]
    riding = row == "pca_spaceship_ride"
    born = smoothstep(min(1.0, index / 3)) if riding else 1.0
    alpha = born * (1.0 - smoothstep(max(0.0, (t - 0.82) / 0.18))) if riding else 1.0 - 0.75 * t
    # Two pictures for each generation: 15 generations a second.
    for x, y in _phase(index // 2):
        px, py = ORIGIN[0] + x * cell, ORIGIN[1] + y * cell
        if riding:
            # The wake of the last generation, down and behind.
            length = 16 + 7 * math.sin(index * 1.9 + x * 2.3)
            c.line([(px - 4, py + 6), (px - 4 - length * 0.5, py + 6 + length)], fade(EMERALD_GLOW, 0.5 * alpha), width=5.0)
        _cell(c, px, py, cell * 0.94 * (0.4 + 0.6 * born), ACID, alpha, accent=CYAN)
    return c.finish()


def _frame_meta(row, index, count):
    del row, index, count
    return {"origin": {"x": ORIGIN[0], "y": ORIGIN[1]}}


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=FRAME_SIZE,
                      frame_meta_fn=_frame_meta, auto_crop=False, actor_metadata=ACTOR_METADATA, fx=FX)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
