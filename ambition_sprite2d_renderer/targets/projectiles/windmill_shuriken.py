"""The great throwing star of the Shadow Clan's leader: four long curved blades
round an iron ring that a hand can hold, in a flat spin.

It is as wide as an arm is long. It goes out and it comes back to the hand
that threw it, so the loop is the same picture both ways: a blade in a cycle.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List

from PIL import Image

from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw
from .shuriken import INK, STEEL, STEEL_DARK, STEEL_LIGHT, STREAK

TARGET_NAME = "windmill_shuriken"
SIZE = 104
SS = 5
FRAMES = 6
ROWS = [("travel", FRAMES, 24)]
TIP, RING, HOLE = 46.0, 12.0, 6.6
RED, RED_DARK = (184, 40, 40, 255), (112, 24, 32, 255)

#: One blade: how far out, and how far round from its tip (radians). The back
#: is a long bow; the edge is hollow and cuts back to the ring.
BACK = ((RING - 1.0, 0.62), (22.0, 0.50), (33.0, 0.30), (41.0, 0.12))
EDGE = ((38.0, -0.10), (28.0, -0.14), (19.0, -0.30), (RING - 1.0, -0.62))
RIDGE = ((RING, 0.02), (24.0, 0.14), (35.0, 0.08))


def _polar(points, turn: float) -> List[tuple]:
    return [(r * math.cos(turn + a), r * math.sin(turn + a)) for r, a in points]


def blade(turn: float) -> List[tuple]:
    return _polar(BACK + ((TIP, 0.0),) + EDGE, turn)


def paint(draw, centre, turn: float, scale: float = 1.0, streak: bool = True, wide: float = 1.0) -> None:
    """``wide`` below 1 is the star turned toward its edge."""
    cx, cy = centre

    def P(p):
        return (cx + p[0] * scale * wide, cy + p[1] * scale)

    def disc(r, colour):
        draw.ellipse((cx - r * scale * wide, cy - r * scale, cx + r * scale * wide, cy + r * scale), fill=colour)

    turns = [turn + k * math.tau / 4 for k in range(4)]
    if streak:
        # The path of each tip: two thick strokes that taper behind it.
        for t in turns:
            for r, span, thick, alpha in ((TIP - 1.5, 0.62, 3.2, 170), (TIP - 7.0, 0.40, 2.0, 110)):
                steps = 7
                outer = _polar([(r + thick * (1 - k / steps) / 2, -0.10 - span * k / steps) for k in range(steps + 1)], t)
                inner = _polar([(r - thick * (1 - k / steps) / 2, -0.10 - span * k / steps) for k in range(steps + 1)], t)
                draw.polygon([P(p) for p in outer + inner[::-1]], fill=(*STREAK, alpha))
    ink = max(1, round(4.6 * scale))
    for t in turns:
        points = [P(p) for p in blade(t)]
        draw.line(points + points[:2], fill=INK, width=ink, joint="curve")
        for p in points:
            r = ink / 2
            draw.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=INK)
    disc(RING + 2.3, INK)
    for t in turns:
        draw.polygon([P(p) for p in blade(t)], fill=STEEL)
        ridge = _polar(RIDGE + ((TIP, 0.0),), t)
        # The light is at the top left: a face toward it is bright, away is dark.
        for side, sign in ((_polar(BACK, t), 1.0), (_polar(EDGE[::-1], t), -1.0)):
            lit = sign * (-math.sin(t) * -0.6 + math.cos(t) * -0.8)
            colour = STEEL_LIGHT if lit > 0.3 else STEEL_DARK if lit < -0.3 else STEEL
            draw.polygon([P(p) for p in side + ridge[::-1]], fill=colour)
    # The ring is bound in red cord where a hand takes it.
    disc(RING, STEEL_DARK)
    disc(RING - 1.2, RED)
    for k in range(8):
        a = turn + k * math.tau / 8
        draw.line([P(p) for p in _polar(((HOLE, a + 0.12), (RING - 1.0, a - 0.12)), 0.0)], fill=RED_DARK, width=max(1, round(1.5 * scale)))
    disc(HOLE + 1.4, INK)
    # The hole is a hole: what is behind the star shows in it.
    if streak:
        disc(HOLE, (0, 0, 0, 255))


def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
    del animation
    img = Image.new("RGBA", (SIZE * SS, SIZE * SS), (0, 0, 0, 0))
    paint(blending_draw(img), (SIZE * SS / 2, SIZE * SS / 2), 0.35 + math.tau / 4 * frame_idx / nframes, SS)
    hole = Image.new("L", img.size, 255)
    r = HOLE * SS
    c = SIZE * SS / 2
    blending_draw(hole).ellipse((c - r, c - r, c + r, c + r), fill=0)
    img.putalpha(Image.composite(img.getchannel("A"), Image.new("L", img.size, 0), hole))
    return img.resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    meta = {
        "actor": {"character_id": TARGET_NAME, "display_name": "Windmill Shuriken"},
        "visual_description": {"intent": "A throwing star as wide as an arm: four long curved steel blades on a ring bound in red cord, in a flat spin."},
        "tags": ["projectile", "ninja", "shuriken"],
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir,
                          frame_size=(SIZE, SIZE), auto_crop=False, actor_metadata=meta)
    keys = ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")
    return [Path(outputs[k]) for k in keys if outputs.get(k)]


TARGETS = {TARGET_NAME: {"render": render}}
