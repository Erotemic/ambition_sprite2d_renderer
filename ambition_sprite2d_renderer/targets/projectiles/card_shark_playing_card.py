"""Card Shark's thrown playing card, authored as a +x projectile.

The card flips as it travels and alternates between its face and back. The
silhouette pinches toward edge-on frames so it reads as a spinning card instead
of a static icon.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw

TARGET_NAME = "card_shark_playing_card"
FRAME_W, FRAME_H = 40, 28
SS = 4
ROWS = [("travel", 8, 55)]
INK = (39, 37, 50, 255)
CARD = (255, 243, 216, 255)
RED = (170, 55, 68, 255)
BACK = (52, 89, 98, 255)
GOLD = (242, 213, 153, 255)


def _canvas():
    img = Image.new("RGBA", (FRAME_W * SS, FRAME_H * SS), (0, 0, 0, 0))
    return img, blending_draw(img)


def _poly(d, pts, fill):
    d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)


def _line(d, pts, w, fill):
    d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=max(1, int(w * SS)), joint="curve")


def _draw_card(frame_idx: int, nframes: int) -> Image.Image:
    img, d = _canvas()
    t = frame_idx / nframes
    a = t * math.tau
    cx, cy = 20.0, 14.0
    sy = 1.0 - 0.08 * math.cos(a * 2)
    half_h = 11.0 * sy
    # spin around the vertical axis: near edge-on, the card narrows but never vanishes.
    width_scale = 0.2 + 0.8 * abs(math.cos(a))
    half_w = 7.5 * width_scale
    pts = [(cx - half_w, cy - half_h), (cx + half_w - 1, cy - half_h),
           (cx + half_w + 1, cy - half_h + 2), (cx + half_w + 1, cy + half_h - 2),
           (cx + half_w - 1, cy + half_h), (cx - half_w, cy + half_h),
           (cx - half_w - 1, cy + half_h - 2), (cx - half_w - 1, cy - half_h + 2)]
    show_face = math.cos(a) >= 0
    _poly(d, pts, CARD)
    _line(d, pts + [pts[0]], 0.9, INK)
    inner = [(cx - half_w + 1.8, cy - half_h + 2.0), (cx + half_w - 1.8, cy - half_h + 2.0),
             (cx + half_w - 1.8, cy + half_h - 2.0), (cx - half_w + 1.8, cy + half_h - 2.0)]
    if show_face:
        if width_scale > 0.35:
            pip_r = max(1.4, 3.0 * width_scale)
            _poly(d, [(cx, cy - pip_r), (cx + pip_r, cy), (cx, cy + pip_r), (cx - pip_r, cy)], RED)
            for sx, sy2, sign in [(-half_w + 3.4, -half_h + 4.8, 1), (half_w - 3.4, half_h - 4.8, -1)]:
                x, y = cx + sx, cy + sy2
                _line(d, [(x - 1.4 * sign, y + 1.6 * sign), (x, y - 2.1 * sign), (x + 1.4 * sign, y + 1.6 * sign)], 0.6, RED)
                _line(d, [(x - 0.8 * sign, y), (x + 0.8 * sign, y)], 0.6, RED)
    else:
        if width_scale > 0.3:
            _poly(d, [(p[0], p[1]) for p in inner], BACK)
            if width_scale > 0.45:
                _poly(d, [(cx, cy - 5.0 * sy), (cx + 3.8 * width_scale, cy), (cx, cy + 5.0 * sy), (cx - 3.8 * width_scale, cy)], GOLD)
    # tiny glint at the leading edge.
    _line(d, [(cx + half_w - 1.5, cy - half_h + 2), (cx + half_w - 0.5, cy - half_h + 6)], 0.8, (255, 255, 255, 180))
    return img.resize((FRAME_W, FRAME_H), Image.Resampling.LANCZOS)


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation
    return _draw_card(frame_idx, nframes)


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    meta = {
        "actor": {"character_id": TARGET_NAME, "display_name": "Card Shark Playing Card"},
        "visual_description": {"intent": "A spinning playing card projectile, authored pointing +x."},
        "tags": ["projectile", "western", "shark", "gambler", "card_shark"],
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
                          frame_size=(FRAME_W, FRAME_H), auto_crop=False, actor_metadata=meta)
    keys = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [Path(outputs[k]) for k in keys if outputs.get(k)]


TARGETS = {TARGET_NAME: {"render": render}}
