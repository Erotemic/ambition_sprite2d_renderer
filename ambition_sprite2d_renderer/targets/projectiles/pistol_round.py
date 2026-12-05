"""The Officer's service round: a crisp brass slug with tracer wake and spark impact.

The first authored version repaired the debug orange rectangle.  This pass
keeps the same gameplay contract but pushes the art further so it reads as a
purpose-built sidearm shot rather than a generic bullet: a stable brass slug,
authoritatively pointed on +x, with a steel-blue tracer ribbon, smoke wake and
an impact that throws sparks and a pressure ring back from the contact point.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageFilter

from ambition_sprite2d_renderer.core.draw import blending_draw

from ...authoring.sheet_build import build_sheet, write_canonical

TARGET_NAME = "pistol_round"
FRAME_W, FRAME_H = 48, 32
SUPERSAMPLE = 4

ROWS: List[Tuple[str, int, int]] = [
    ("travel", 4, 60),
    ("impact", 5, 40),
]

CORE = (255, 251, 236)
BRASS = (243, 199, 98)
DEEP = (166, 106, 22)
STEEL = (183, 206, 232)
SMOKE = (205, 196, 186)
EMBER = (255, 222, 150)
RIM = (82, 103, 142)

NOSE_X = FRAME_W * 0.74
MID_Y = FRAME_H * 0.5
SLUG_LEN = 13.5
SLUG_HALF_H = 3.0


def _canvas():
    img = Image.new("RGBA", (FRAME_W * SUPERSAMPLE, FRAME_H * SUPERSAMPLE), (0, 0, 0, 0))
    return img, blending_draw(img)


def _ellipse(draw, cx, cy, rx, ry, colour, alpha):
    if rx <= 0 or ry <= 0 or alpha <= 1:
        return
    s = SUPERSAMPLE
    draw.ellipse(
        [(cx - rx) * s, (cy - ry) * s, (cx + rx) * s, (cy + ry) * s],
        fill=tuple(colour) + (int(alpha),),
    )


def _line(draw, pts, colour, alpha, width):
    if len(pts) < 2 or alpha <= 1:
        return
    draw.line(
        [(x * SUPERSAMPLE, y * SUPERSAMPLE) for x, y in pts],
        fill=tuple(colour) + (int(alpha),),
        width=max(1, round(width * SUPERSAMPLE)),
    )


def _polygon(draw, pts, colour, alpha):
    if alpha <= 1:
        return
    draw.polygon([(x * SUPERSAMPLE, y * SUPERSAMPLE) for x, y in pts], fill=tuple(colour) + (int(alpha),))


def _star(draw, cx, cy, outer, inner, colour, alpha, turn=0.0):
    pts = []
    for k in range(8):
        a = turn + math.pi * k / 4.0
        r = outer if k % 2 == 0 else inner
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    _polygon(draw, pts, colour, alpha)


def _slug(draw) -> None:
    tail_x = NOSE_X - SLUG_LEN
    # tracer sheen underbody, so the projectile belongs to the Officer's cooler palette
    _ellipse(draw, (tail_x + NOSE_X) * 0.5 - 0.8, MID_Y + 0.35, SLUG_LEN * 0.56, SLUG_HALF_H * 1.06, STEEL, 135)
    # body: stable from frame to frame
    _ellipse(draw, (tail_x + NOSE_X) * 0.5, MID_Y, SLUG_LEN * 0.52, SLUG_HALF_H, BRASS, 255)
    _ellipse(draw, NOSE_X - 2.0, MID_Y - 0.1, 3.6, SLUG_HALF_H * 0.92, CORE, 255)
    _ellipse(draw, tail_x + 1.4, MID_Y + 0.05, 2.2, SLUG_HALF_H * 0.88, DEEP, 235)
    # thin top highlight and underside rim
    _line(draw, [(tail_x + 2.6, MID_Y - 1.35), (NOSE_X - 1.6, MID_Y - 1.35)], CORE, 180, 0.5)
    _line(draw, [(tail_x + 2.0, MID_Y + 1.45), (NOSE_X - 1.8, MID_Y + 1.45)], RIM, 170, 0.45)


def _wake(draw, phase: float) -> None:
    tail_x = NOSE_X - SLUG_LEN
    # tracer ribbon
    ribbon_tail = tail_x - 18.0 - phase * 2.5
    _line(draw, [(ribbon_tail, MID_Y + 0.2), (tail_x - 0.5, MID_Y + 0.2)], STEEL, 120 - 22 * phase, 0.95)
    _line(draw, [(ribbon_tail + 2.2, MID_Y + 0.2), (tail_x - 0.8, MID_Y + 0.2)], CORE, 88 - 16 * phase, 0.45)
    # two faint diverging wake threads
    for side in (-1.0, 1.0):
        pts = []
        for i in range(7):
            t = i / 6.0
            x = tail_x - 2.0 - t * (11.0 + phase * 2.0)
            y = MID_Y + side * (0.8 + t * (1.0 + 0.5 * phase))
            pts.append((x, y))
        _line(draw, pts, SMOKE, 70 - 12 * phase, 0.35)
    # smoke puffs drift further back during the loop.
    for i in range(4):
        t = i / 3.0
        x = tail_x - 2.0 - t * 14.0 - phase * 2.2
        if x < 1.5:
            continue
        r = (1.2 + t * 2.5) * (0.78 + 0.22 * phase)
        alpha = (138 - t * 100) * (1.0 - 0.28 * phase)
        _ellipse(draw, x, MID_Y + (i - 1.5) * 0.1, r, r * 0.78, SMOKE, max(0.0, alpha))


def _travel(frame_idx: int, nframes: int) -> Image.Image:
    img, draw = _canvas()
    phase = frame_idx / float(max(1, nframes))
    _wake(draw, phase)
    _slug(draw)
    return img.resize((FRAME_W, FRAME_H), Image.LANCZOS)


def _impact(frame_idx: int, nframes: int) -> Image.Image:
    img, draw = _canvas()
    t = frame_idx / float(max(1, nframes - 1)) if nframes > 1 else 1.0
    cx = NOSE_X - 3.0
    cy = MID_Y
    gone = 1.0 - t
    # flash core
    _ellipse(draw, cx - 0.6, cy, 1.8 + t * 8.0, 1.6 + t * 6.2, BRASS, 220 * gone)
    _ellipse(draw, cx - 0.2, cy, 1.2 + t * 4.8, 1.0 + t * 3.8, CORE, 255 * (1.0 - 0.82 * t))
    # spark star and pressure ring
    _star(draw, cx, cy, 2.4 + t * 5.8, 1.0 + t * 1.7, EMBER, 215 * gone, turn=0.2)
    if t > 0.0:
        rr = 2.2 + t * 8.4
        draw.ellipse(
            ((cx - rr) * SUPERSAMPLE, (cy - rr) * SUPERSAMPLE, (cx + rr) * SUPERSAMPLE, (cy + rr) * SUPERSAMPLE),
            outline=tuple(STEEL) + (int(145 * gone),),
            width=max(1, round(0.9 * SUPERSAMPLE)),
        )
    # fragments kick back from the stop point.
    for i in range(5):
        ang = -0.35 + i * 0.36
        dist = 3.4 + t * (5.2 + i * 1.4)
        sx = cx - math.cos(ang) * dist
        sy = cy + math.sin(ang) * (1.0 + t * 4.4)
        _ellipse(draw, sx, sy, max(0.45, 1.35 - 0.45 * t), max(0.45, 1.1 - 0.35 * t), DEEP if i % 2 else EMBER, 185 * gone)
    out = img.resize((FRAME_W, FRAME_H), Image.LANCZOS)
    return out.filter(ImageFilter.GaussianBlur(0.35))


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    if animation == "impact":
        return _impact(frame_idx, nframes)
    return _travel(frame_idx, nframes)


ACTOR_METADATA = {
    "actor": {"character_id": "prop_pistol_round", "display_name": "Service Round"},
    "visual_description": {
        "intent": (
            "The Officer's sidearm round: a small brass slug with a cool tracer ribbon, "
            "smoke wake, and a spark-ring impact, authored travelling +x."
        ),
        "visual_language": [
            "hot white ogive tip, brass body, steel-blue tracer sheen",
            "the wake trails BEHIND on the authored +x travel direction",
            "the silhouette never pulses; only the wake and impact animate",
        ],
    },
    "gameplay_description": {
        "role": "single-shot sidearm projectile",
        "authoring_notes": [
            "Authored pointing +x so ProjectileRotation::FlipToTravel mirrors it correctly.",
            "travel loops; impact is authored apart so a landed shot is legible.",
        ],
    },
    "tags": ["projectile", "bullet", "sidearm", "officer"],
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
