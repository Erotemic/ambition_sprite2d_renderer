"""The Projectile Polygon's ponytail, thrown: her tress in a flat spin.

It is the picture of the tress in her hand (``icon_polygon_ponytail``), turned.
It goes out and comes back, so the loop is the same picture both ways.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw
from ..icons.item_icons import icon_polygon_ponytail

TARGET_NAME = "polygon_ponytail_throw"
SIZE, SS = 72, 4
FRAMES = 8
ROWS = [("travel", FRAMES, 34)]
PINK = (232, 106, 200, 255)
#: The icon is drawn on 64 units. The tress turns about the middle of its curve.
ICON, MIDDLE = 64, (31.5, 32.5)


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation
    turn = 360.0 * frame_idx / nframes
    full = SIZE * SS
    out = Image.new("RGBA", (full, full), (0, 0, 0, 0))
    draw = blending_draw(out)
    # The path of its two ends: a stroke that tapers behind each.
    for end in (0.0, 180.0):
        for radius, span, thick, alpha in ((27.0, 74.0, 4.2, 150), (20.0, 48.0, 2.6, 95)):
            steps = 14
            angles = [math.radians(turn + end - 62.0 - span * k / steps) for k in range(steps + 1)]
            edge = [[(full / 2 + (radius + side * thick * (1 - k / steps) / 2) * SS * math.cos(a),
                      full / 2 + (radius + side * thick * (1 - k / steps) / 2) * SS * math.sin(a)) for k, a in enumerate(angles)]
                    for side in (1, -1)]
            draw.polygon(edge[0] + edge[1][::-1], fill=(*PINK[:3], alpha))
    tress = Image.new("RGBA", (ICON * SS, ICON * SS), (0, 0, 0, 0))
    icon_polygon_ponytail(blending_draw(tress), SS, PINK)
    sheet = Image.new("RGBA", (full, full), (0, 0, 0, 0))
    sheet.alpha_composite(tress, (round(full / 2 - MIDDLE[0] * SS), round(full / 2 - MIDDLE[1] * SS)))
    out.alpha_composite(sheet.rotate(-turn, resample=Image.Resampling.BICUBIC))
    return out.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Thrown Ponytail"},
    "authoring_description": {"concept": "A pink tress of hair with a dark band, in a flat spin."},
    "gameplay_description": {"role": "boomerang projectile of the Projectile Polygon's side special"},
    "tags": ["projectile", "boomerang", "projectile_polygon"],
}


def render(out_dir, **opts):
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
                          frame_size=(SIZE, SIZE), auto_crop=False, actor_metadata=ACTOR_METADATA)
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    return [Path(outputs[k]) for k in keys if outputs.get(k)]


__all__ = ["ACTOR_METADATA", "ROWS", "TARGET_NAME", "render", "render_frame"]
