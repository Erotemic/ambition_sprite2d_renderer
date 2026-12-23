"""The notes that the bossofthegame plays at the player.

In his fight (the game's ``docs/planning/game/final-boss.md``) his solo comes
off the note highway: each note is a cut triangular crystal, in the colour of
its lane on the track (``bevy_note_highway``'s ``HighwayLook::lanes``). A player
cuts it out of the air, and he misses that note.

One row per lane, ``lane_0`` to ``lane_4``. The crystal is a solid with a
triangular base that turns about the vertical, so its facets catch the light.
Its outline stays a triangle that points up. It has no side to fly toward.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from ...authoring.sheet_build import build_sheet, write_canonical

TARGET_NAME = "boss_notes"

FRAME_W, FRAME_H = 56, 56
SUPERSAMPLE = 4
FRAMES = 12

#: The lanes' colours, from the left: ``HighwayLook::default().lanes``.
LANES = [(255, 41, 115), (255, 153, 15), (153, 242, 31), (26, 107, 255), (168, 51, 255)]

ROWS: List[Tuple[str, int, int]] = [(f"lane_{lane}", FRAMES, 45) for lane in range(len(LANES))]

#: The light, from the upper left and the front.
LIGHT = np.array([-0.45, 0.62, 0.64])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def _mix(a, b, t):
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    color = LANES[int(animation.rsplit("_", 1)[1])]
    s = SUPERSAMPLE
    size = (FRAME_W * s, FRAME_H * s)
    # A third of a turn is a whole turn of a three-sided solid.
    turn = math.tau / 3 * frame_idx / nframes
    base = [
        np.array([17.5 * math.sin(turn + math.tau * k / 3), -9.5, 17.5 * math.cos(turn + math.tau * k / 3)]) for k in range(3)
    ]
    top = np.array([0.0, 17.5, 0.0])

    def flat(p):
        return ((FRAME_W / 2 + p[0]) * s, (FRAME_H / 2 + 3.0 - p[1] + p[2] * 0.16) * s)

    solid = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(solid)
    shape = Image.new("L", size, 0)
    outline = ImageDraw.Draw(shape)
    white = (255, 255, 255)
    for k in range(3):
        a, b = base[k], base[(k + 1) % 3]
        normal = np.cross(b - a, top - a)
        normal = normal / np.linalg.norm(normal)
        points = [flat(a), flat(b), flat(top)]
        outline.polygon(points, fill=255)
        if normal[2] <= 0.0:
            continue
        lit = max(0.0, float(normal @ LIGHT))
        shade = _mix(_mix((8, 6, 20), color, 0.55), color, min(1.0, lit * 1.35))
        draw.polygon(points, fill=shade + (255,))
        # The inner facet: a smaller triangle, brighter, as a cut stone has.
        middle = (a + b + top) / 3
        inner = [flat(middle + (p - middle) * 0.52) for p in (a, b, top)]
        draw.polygon(inner, fill=_mix(shade, white, 0.22 + 0.45 * lit ** 3) + (255,))
    # The lit edges.
    rim = _mix(color, white, 0.45)
    for k in range(3):
        a, b = base[k], base[(k + 1) % 3]
        front = np.cross(b - a, top - a)[2] > 0.0
        if front:
            draw.line([flat(a), flat(b)], fill=rim + (255,), width=int(2.6 * s))
            draw.line([flat(a), flat(top)], fill=rim + (255,), width=int(1.7 * s))
            draw.line([flat(b), flat(top)], fill=rim + (255,), width=int(1.7 * s))
    # A glow of its own colour, which reads on the dark stage.
    glow = shape.filter(ImageFilter.GaussianBlur(5.0 * s))
    halo = Image.new("RGBA", size, color + (0,))
    halo.putalpha(ImageChops.multiply(glow, Image.new("L", size, 165)))
    return Image.alpha_composite(halo, solid).resize((FRAME_W, FRAME_H), Image.LANCZOS)


ACTOR_METADATA = {
    "actor": {"character_id": "prop_boss_notes", "display_name": "Notes"},
    "visual_description": {
        "intent": "A cut triangular crystal in the colour of its lane on the note highway: a note of the bossofthegame's solo, which the player can cut.",
    },
}


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=render_frame,
        out_dir=Path(out_dir),
        frame_size=(FRAME_W, FRAME_H),
        auto_crop=True,
        crop_margin=2,
        actor_metadata=ACTOR_METADATA,
    )
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    return [Path(outputs[key]) for key in keys if outputs.get(key)]


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return write_canonical(TARGET_NAME, ROWS, render_frame, Path(out_dir), frame_size=(FRAME_W, FRAME_H))


__all__ = ["ACTOR_METADATA", "ROWS", "TARGET_NAME", "render", "render_canonical", "render_frame"]
