"""The platform a knocked-out Smash fighter comes back on.

One target, ``smash_respawn_platform``: a steel deck with a lit edge, over a
keel that holds a bright core. Three rings of light go down from the core, so
the platform is seen to hover, and is not taken for a part of the stage.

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

TARGET = "smash_respawn_platform"
SCALE = 4
LOGICAL = (104, 44)
FRAME = (LOGICAL[0] * SCALE, LOGICAL[1] * SCALE)
FRAMES = 8

# Logical columns and rows of the drawing.
DECK_LEFT, DECK_RIGHT = 4.0, 100.0
DECK_TOP, DECK_BOTTOM = 3.0, 10.0
KEEL_BOTTOM = 20.0
MIDDLE = (DECK_LEFT + DECK_RIGHT) / 2.0

DECK_TOP_PX = DECK_TOP * SCALE
DECK_SPAN_PX = (DECK_LEFT * SCALE, DECK_RIGHT * SCALE)

STEEL: RGBA = (94, 112, 148, 255)
STEEL_LIGHT: RGBA = (186, 204, 232, 255)
STEEL_DARK: RGBA = (48, 58, 88, 255)
LIGHT: RGBA = (126, 232, 255, 255)
LIGHT_PALE: RGBA = (226, 252, 255, 255)
LIGHT_DEEP: RGBA = (40, 140, 208, 255)


def _ring(px: PixelCanvas, phase: float) -> None:
    """One ring of light on its way down: it widens, thins and fades."""
    y = KEEL_BOTTOM + 2.0 + 18.0 * phase
    half = 7.0 + 17.0 * phase
    depth = 1.6 + 1.4 * phase
    alpha = int(210 * (1.0 - phase) * min(1.0, phase * 6.0 + 0.3))
    rim = [
        (MIDDLE + half * math.cos(a * math.pi / 24.0), y + depth * math.sin(a * math.pi / 24.0))
        for a in range(49)
    ]
    px.polygon(rim, fill=None, outline=LIGHT[:3] + (alpha,), width=1.2 - 0.6 * phase)


def _frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation
    turn = frame_idx / float(max(nframes, 1))
    pulse = 0.5 + 0.5 * math.sin(2.0 * math.pi * turn)

    def painter(px: PixelCanvas) -> None:
        for ring in range(3):
            _ring(px, (turn + ring / 3.0) % 1.0)

        # The keel: a shallow hull that comes to the core.
        px.polygon(
            [
                (DECK_LEFT + 12.0, DECK_BOTTOM - 1.0),
                (DECK_RIGHT - 12.0, DECK_BOTTOM - 1.0),
                (MIDDLE + 13.0, KEEL_BOTTOM - 3.0),
                (MIDDLE + 7.0, KEEL_BOTTOM),
                (MIDDLE - 7.0, KEEL_BOTTOM),
                (MIDDLE - 13.0, KEEL_BOTTOM - 3.0),
            ],
            fill=STEEL_DARK,
            outline=OUTLINE,
            width=0.75,
        )
        for side in (-1.0, 1.0):
            # A seam of light on each side runs from the core to the deck.
            px.polygon(
                [
                    (MIDDLE + side * 11.0, KEEL_BOTTOM - 4.5),
                    (MIDDLE + side * 30.0, DECK_BOTTOM + 0.8),
                    (MIDDLE + side * 26.0, DECK_BOTTOM + 0.8),
                    (MIDDLE + side * 10.0, KEEL_BOTTOM - 5.5),
                ],
                fill=LIGHT_DEEP,
                outline=None,
                width=0.0,
            )
        r = 4.2
        cy = KEEL_BOTTOM - 4.0
        px.ellipse(MIDDLE - r - 1, cy - r - 1, MIDDLE + r + 1, cy + r + 1, fill=OUTLINE)
        px.ellipse(MIDDLE - r, cy - r, MIDDLE + r, cy + r, fill=LIGHT_DEEP)
        g = 2.2 + 1.2 * pulse
        px.ellipse(MIDDLE - g, cy - g, MIDDLE + g, cy + g, fill=LIGHT)
        px.ellipse(MIDDLE - 1.4, cy - 1.4, MIDDLE + 1.4, cy + 1.4, fill=LIGHT_PALE)

        # The deck. Its top row is the floor.
        px.rounded_rect(DECK_LEFT, DECK_TOP, DECK_RIGHT, DECK_BOTTOM, radius=2.5, fill=OUTLINE)
        px.rounded_rect(DECK_LEFT + 0.75, DECK_TOP + 0.75, DECK_RIGHT - 0.75, DECK_BOTTOM - 0.75, radius=2.0, fill=STEEL)
        px.rect(DECK_LEFT + 2.0, DECK_TOP + 0.75, DECK_RIGHT - 2.0, DECK_TOP + 2.0, fill=STEEL_LIGHT)
        px.rect(DECK_LEFT + 2.0, DECK_BOTTOM - 2.0, DECK_RIGHT - 2.0, DECK_BOTTOM - 0.75, fill=STEEL_DARK)
        lamps = 9
        for lamp in range(lamps):
            # The light runs from the middle to both ends.
            x = DECK_LEFT + 8.0 + lamp * (DECK_RIGHT - DECK_LEFT - 16.0) / (lamps - 1)
            out = abs(lamp - (lamps - 1) / 2.0) / ((lamps - 1) / 2.0)
            near = 1.0 - min(abs(out - turn), 1.0 - abs(out - turn)) * 2.0
            fill = LIGHT_PALE if near > 0.75 else LIGHT if near > 0.4 else LIGHT_DEEP
            px.rounded_rect(x - 2.4, 5.6, x + 2.4, 7.6, radius=0.9, fill=fill)

    return rasterize_logical(LOGICAL, SCALE, painter)


def _meta(animation: str, frame_idx: int, nframes: int) -> dict:
    del animation, frame_idx, nframes
    return {
        "anchors": {
            "deck_left": {"x": DECK_SPAN_PX[0], "y": DECK_TOP_PX},
            "deck_right": {"x": DECK_SPAN_PX[1], "y": DECK_TOP_PX},
            "deck_top": {"x": MIDDLE * SCALE, "y": DECK_TOP_PX},
        },
        "construction": {"kind": "moving_platform"},
    }


_ACTOR = {
    "actor": {"character_id": f"prop_{TARGET}", "display_name": "Smash Respawn Platform"},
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
