"""A ninja's throwing star: four steel blades round a hole, in a flat spin.

The star turns by one blade in a cycle, so the loop has no step. The light on
the blades stays at the top left while they turn.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw

TARGET_NAME = "shuriken"
SIZE = 48
SS = 6
FRAMES = 6
ROWS = [("travel", FRAMES, 26)]
TIP, WAIST, HOLE = 18.5, 7.2, 2.9
INK = (24, 22, 30, 255)
STEEL = (150, 160, 180, 255)
STEEL_LIGHT = (232, 238, 246, 255)
STEEL_DARK = (92, 100, 122, 255)
STREAK = (226, 234, 246)


def star(turn: float, tip: float = TIP, waist: float = WAIST, blades: int = 4) -> List[tuple]:
    """The outline: each blade leans into the turn, as a cutting edge does."""
    points = []
    step = math.tau / blades
    for k in range(blades):
        a = turn + k * step
        points += [(tip * math.cos(a), tip * math.sin(a)),
                   (waist * math.cos(a + step * .36), waist * math.sin(a + step * .36)),
                   (waist * 1.12 * math.cos(a + step * .66), waist * 1.12 * math.sin(a + step * .66))]
    return points


def paint(draw, centre, turn: float, scale: float = 1., streak: bool = True) -> None:
    cx, cy = centre
    def P(p): return (cx + p[0] * scale, cy + p[1] * scale)
    if streak:
        # The path of each tip, behind it.
        for k in range(4):
            a = math.degrees(turn) + 90. * k
            for j, alpha in enumerate((150, 90, 40)):
                r = (TIP - 1.2) * scale
                draw.arc((cx - r, cy - r, cx + r, cy + r), a - 16. * (j + 1) - 6., a - 16. * j - 6.,
                         fill=(*STREAK, alpha), width=max(1, round((2.2 - .5 * j) * scale)))
    outline = [P(p) for p in star(turn)]
    draw.line(outline + outline[:2], fill=INK, width=max(1, round(3.6 * scale)), joint="curve")
    for p in outline:
        r = 1.8 * scale
        draw.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=INK)
    draw.polygon(outline, fill=STEEL)
    points = star(turn)
    for k in range(4):
        tip, after, before = points[3 * k], points[3 * k + 1], points[3 * k - 1]
        # Two faces of each blade, with a ridge from the hole to the tip.
        for side in (after, before):
            edge = (side[0] - tip[0], side[1] - tip[1])
            normal = (edge[1], -edge[0]) if side is before else (-edge[1], edge[0])
            length = math.hypot(*normal) or 1.
            lit = (normal[0] * .55 + normal[1] * .83) / length
            colour = STEEL_LIGHT if lit > .25 else STEEL_DARK if lit < -.25 else STEEL
            draw.polygon([P((0., 0.)), P(tip), P(side)], fill=colour)
    for r, colour in ((HOLE + 1.5, INK), (HOLE + .2, STEEL_DARK)):
        r *= scale
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=colour)
    r = (HOLE - .9) * scale
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=INK)


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation
    img = Image.new("RGBA", (SIZE * SS, SIZE * SS), (0, 0, 0, 0))
    paint(blending_draw(img), (SIZE * SS / 2, SIZE * SS / 2), .35 + math.tau / 4 * frame_idx / nframes, SS)
    return img.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    meta = {
        "actor": {"character_id": TARGET_NAME, "display_name": "Shuriken"},
        "visual_description": {"intent": "A four-point steel throwing star in a flat spin, with short streaks behind its tips."},
        "tags": ["projectile", "ninja", "shuriken"],
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
                          frame_size=(SIZE, SIZE), auto_crop=False, actor_metadata=meta)
    keys = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [Path(outputs[k]) for k in keys if outputs.get(k)]


TARGETS = {TARGET_NAME: {"render": render}}
