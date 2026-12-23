"""The platform that drifts across a Smash stage.

One target, ``smash_drift_platform``: a steel deck with a warm lit edge, held up
by a lifter near each end. The respawn platform is lit blue and has one core
under its middle; this one is part of the stage, so its light is amber and its
lifters push short flames, not rings.

The frame is a fixed canvas, because the game places it by frame pixels:

* the deck is ``DECK_SPAN_PX`` of the frame's width;
* the top of the deck is at ``DECK_TOP_PX``. A body stands at that row.

The game states the same numbers in ``platform_looks.ron`` of the Smash demo.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ..super_mary_o_common import OUTLINE, PixelCanvas, rasterize_logical

RGBA = Tuple[int, int, int, int]

TARGET = "smash_drift_platform"
SCALE = 4
LOGICAL = (136, 36)
FRAME = (LOGICAL[0] * SCALE, LOGICAL[1] * SCALE)
FRAMES = 6

# Logical columns and rows of the drawing.
DECK_LEFT, DECK_RIGHT = 4.0, 132.0
DECK_TOP, DECK_BOTTOM = 3.0, 12.0
LIFTERS = (30.0, 106.0)

DECK_TOP_PX = DECK_TOP * SCALE
DECK_SPAN_PX = (DECK_LEFT * SCALE, DECK_RIGHT * SCALE)

STEEL: RGBA = (104, 108, 132, 255)
STEEL_LIGHT: RGBA = (204, 206, 222, 255)
STEEL_DARK: RGBA = (56, 56, 78, 255)
AMBER: RGBA = (255, 186, 72, 255)
AMBER_PALE: RGBA = (255, 240, 196, 255)
AMBER_DEEP: RGBA = (206, 104, 36, 255)


def _lifter(px: PixelCanvas, x: float, turn: float) -> None:
    """A lifter under the deck, and the flame it pushes down."""
    reach = 9.0 + 2.5 * math.sin(2.0 * math.pi * turn)
    top = DECK_BOTTOM + 6.0
    for half, length, fill in ((5.0, reach, AMBER_DEEP[:3] + (150,)), (3.4, reach * 0.72, AMBER), (1.8, reach * 0.42, AMBER_PALE)):
        px.polygon([(x - half, top), (x + half, top), (x + half * 0.5, top + length * 0.6), (x, top + length), (x - half * 0.5, top + length * 0.6)], fill=fill, outline=None, width=0.0)
    px.polygon([(x - 11.0, DECK_BOTTOM - 1.0), (x + 11.0, DECK_BOTTOM - 1.0), (x + 7.0, top + 0.5), (x - 7.0, top + 0.5)], fill=STEEL_DARK, outline=OUTLINE, width=0.75)
    px.rect(x - 6.0, top - 2.0, x + 6.0, top - 0.8, fill=AMBER_DEEP)


def _frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation
    turn = frame_idx / float(max(nframes, 1))

    def painter(px: PixelCanvas) -> None:
        for index, x in enumerate(LIFTERS):
            _lifter(px, x, turn + 0.5 * index)
        # A spine joins the two lifters.
        px.rounded_rect(42.0, DECK_BOTTOM - 1.0, 94.0, DECK_BOTTOM + 3.0, radius=1.2, fill=OUTLINE)
        px.rounded_rect(42.75, DECK_BOTTOM - 1.0, 93.25, DECK_BOTTOM + 2.25, radius=0.9, fill=STEEL_DARK)

        # The deck. Its top row is the floor.
        px.rounded_rect(DECK_LEFT, DECK_TOP, DECK_RIGHT, DECK_BOTTOM, radius=2.0, fill=OUTLINE)
        px.rounded_rect(DECK_LEFT + 0.75, DECK_TOP + 0.75, DECK_RIGHT - 0.75, DECK_BOTTOM - 0.75, radius=1.5, fill=STEEL)
        px.rect(DECK_LEFT + 2.0, DECK_TOP + 0.75, DECK_RIGHT - 2.0, DECK_TOP + 2.25, fill=STEEL_LIGHT)
        px.rect(DECK_LEFT + 2.0, DECK_BOTTOM - 2.25, DECK_RIGHT - 2.0, DECK_BOTTOM - 0.75, fill=STEEL_DARK)
        # Panel seams, and a warm lamp in each panel.
        panels = 6
        wide = (DECK_RIGHT - DECK_LEFT) / panels
        for panel in range(panels):
            left = DECK_LEFT + panel * wide
            if panel:
                px.rect(left - 0.4, DECK_TOP + 2.25, left + 0.4, DECK_BOTTOM - 2.25, fill=STEEL_DARK)
            lit = panel in (frame_idx % panels, (frame_idx + 3) % panels)
            px.rounded_rect(left + wide / 2 - 4.0, 6.2, left + wide / 2 + 4.0, 8.6, radius=1.0, fill=AMBER_PALE if lit else AMBER)

    return rasterize_logical(LOGICAL, SCALE, painter)


def _meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {
        "anchors": {
            "deck_left": {"x": DECK_SPAN_PX[0], "y": DECK_TOP_PX},
            "deck_right": {"x": DECK_SPAN_PX[1], "y": DECK_TOP_PX},
            "deck_top": {"x": FRAME[0] / 2, "y": DECK_TOP_PX},
        },
        "construction": {"kind": "moving_platform"},
    }


_ACTOR = {
    "actor": {"character_id": f"prop_{TARGET}", "display_name": "Smash Drift Platform"},
    "body": {
        "body_plan": "StaticProp",
        "body_kind": "Scenery",
        "mass_class": "Static",
        "locomotion_hint": "None",
        "traits": ["scenery", "platform", "animated"],
    },
    "tags": ["scenery", "platform", "animated"],
}


def _render(out_dir: str | Path, **_opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=TARGET,
        rows=[("idle", FRAMES, 90)],
        render_fn=_frame,
        out_dir=out_dir,
        frame_size=FRAME,
        frame_meta_fn=_meta,
        label_width=160,
        auto_crop=False,
        actor_metadata=_ACTOR,
    )
    return [
        outputs[key]
        for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")
    ]


TARGETS = {TARGET: {"render": _render, "actor_metadata": _ACTOR}}

__all__ = ["TARGETS", "TARGET", "FRAME", "DECK_TOP_PX", "DECK_SPAN_PX"]
