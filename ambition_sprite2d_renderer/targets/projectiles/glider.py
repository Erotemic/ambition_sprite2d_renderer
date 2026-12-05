"""Conway's Game of Life *glider* projectile.

The projectile still uses the true four-phase glider cycle, but now renders it
as a more substantial automaton artifact: bright living cells, a soft membrane
wake, and a diagonal flight path rotated onto the authored +x axis.
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Set, Tuple

from PIL import Image

from ...authoring.sheet_build import build_sheet, write_canonical
from ._pca_life_common import (
    MEMBRANE,
    MEMBRANE_HI,
    CYAN,
    arc,
    canvas,
    cell,
    disc,
    finish,
    generation,
    normalize,
    orbit_point,
    parse_pattern,
    pattern,
    ring,
)

Cell = Tuple[int, int]

TARGET_NAME = "glider"
FRAME_W, FRAME_H = 96, 96
SUPERSAMPLE = 4
ROWS: List[Tuple[str, int, int]] = [("fly", 4, 90)]
ROTATE_DEG = 45.0
CELL = 13.5
SEED: Set[Cell] = parse_pattern([
    ".#.",
    "..#",
    "###",
])


def _phase(index: int) -> list[Cell]:
    return normalize(generation(SEED, index % 4))


def _draw_phase(index: int) -> Image.Image:
    image, draw = canvas(FRAME_W, FRAME_H, SUPERSAMPLE)
    center = (FRAME_W * 0.52, FRAME_H * 0.5)
    tail = 16.0
    for step in range(4):
        disc(draw, (center[0] - step * 8.0, center[1] + step * 1.8), tail - step * 2.7, MEMBRANE, 46 - step * 8, SUPERSAMPLE)
    ring(draw, center, 20.0, 1.3, MEMBRANE_HI, 120, SUPERSAMPLE)
    arc(draw, center, 24.0, 1.2, 210, 330, CYAN, 90, SUPERSAMPLE)
    arc(draw, center, 26.0, 1.0, 28, 92, MEMBRANE_HI, 110, SUPERSAMPLE)
    pattern(draw, center, _phase(index), CELL, 1.0, SUPERSAMPLE)
    # Two escort motes make the spaceship read as a directed artifact.
    for turns, radius, alpha in ((0.12 + index * 0.08, 27.0, 0.75), (0.64 + index * 0.08, 27.0, 0.55)):
        cell(draw, orbit_point(center, radius, turns), 5.0, alpha, SUPERSAMPLE, accent=CYAN)
    image = image.rotate(ROTATE_DEG, resample=Image.BICUBIC, expand=False)
    return finish(image, blur=1.0, supersample=SUPERSAMPLE, frame_w=FRAME_W, frame_h=FRAME_H)


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation, nframes
    return _draw_phase(frame_idx)


ACTOR_METADATA = {
    "actor": {"character_id": "prop_glider", "display_name": "Glider"},
}


def render(out_dir: Path, **opts) -> List[Path]:
    del opts
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=render_frame,
        out_dir=Path(out_dir),
        frame_size=(FRAME_W, FRAME_H),
        label_width=100,
        auto_crop=True,
        actor_metadata=ACTOR_METADATA,
    )
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    return [Path(outputs[k]) for k in keys if outputs.get(k)]


def render_canonical(out_dir: Path, **opts) -> Path:
    del opts
    return write_canonical(TARGET_NAME, ROWS, render_frame, Path(out_dir), frame_size=(FRAME_W, FRAME_H))
