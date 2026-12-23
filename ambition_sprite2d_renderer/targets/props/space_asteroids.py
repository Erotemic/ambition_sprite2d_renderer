"""Asteroids: the rocks of the fields between the planets.

Four grey bodies that have no up: lumpy silhouettes with cratered faces, lit
from the upper left, drawn neutral so that a field can tint them. The game
draws them with the rocks of its space chart
(game/ambition_content/src/sky/chart.ron).
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import List

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from ...authoring.sheet_build import build_sheet

WORK = 1024
FINAL = 256
ROWS = [("idle", 1, 100)]

OUTLINE = (30, 29, 36)
TONES = [(58, 57, 66), (92, 91, 100), (128, 126, 134), (164, 162, 168), (200, 198, 200)]
LIGHT = (-0.62, -0.78)

# Each: seed, how tall it is by its width, how many corners, how uneven, and
# the craters as (x, y, radius) in shares of the half-width.
SHAPES = {
    "space_asteroid_potato": (11, 0.74, 15, 0.13, [(-0.30, -0.14, 0.20), (0.34, 0.12, 0.26), (0.02, 0.38, 0.10), (-0.62, 0.20, 0.10), (0.16, -0.36, 0.09)]),
    "space_asteroid_shard": (29, 0.58, 11, 0.21, [(0.24, -0.06, 0.16), (-0.36, 0.10, 0.12), (0.50, 0.16, 0.07)]),
    "space_asteroid_round": (37, 0.94, 18, 0.07, [(-0.18, 0.24, 0.30), (0.38, -0.28, 0.17), (0.46, 0.34, 0.11), (-0.52, -0.26, 0.13), (0.02, -0.56, 0.08)]),
    "space_asteroid_lobed": (53, 0.66, 17, 0.09, [(-0.50, -0.02, 0.19), (0.44, 0.02, 0.24), (-0.22, 0.30, 0.08), (0.70, -0.20, 0.08)]),
}


def _outline(seed: int, tall: float, corners: int, uneven: float, lobed: bool) -> list[tuple[float, float]]:
    rng = random.Random(seed)
    points = []
    for k in range(corners):
        angle = math.tau * (k + 0.5 * (rng.random() - 0.5)) / corners
        radius = 1.0 - uneven * 2.0 * rng.random()
        if lobed:
            # Two bodies that came together: a waist across the middle.
            radius *= 0.80 + 0.20 * abs(math.cos(angle)) ** 0.7
        points.append((math.cos(angle) * radius, math.sin(angle) * radius * tall))
    return points


def _moved(mask: Image.Image, x: int, y: int) -> Image.Image:
    """`mask` moved, with nothing coming in at the far side."""
    out = Image.new("L", mask.size, 0)
    out.paste(mask, (x, y))
    return out


def _round_corners(mask: Image.Image, radius: float) -> Image.Image:
    return mask.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: 255 if v > 127 else 0)


def _render(name: str) -> Image.Image:
    seed, tall, corners, uneven, craters = SHAPES[name]
    rng = random.Random(seed * 7919)
    half = WORK * 0.45
    middle = WORK / 2

    def at(x: float, y: float) -> tuple[float, float]:
        return middle + x * half, middle + y * half

    outline = _outline(seed, tall, corners, uneven, name.endswith("lobed"))
    body = Image.new("L", (WORK, WORK), 0)
    ImageDraw.Draw(body).polygon([at(*p) for p in outline], fill=255)
    body = _round_corners(body, 16)

    # The form shade: bands of tone that follow the silhouette, each the body
    # moved away from the light, so the dark gathers on the lower right.
    art = Image.new("RGB", (WORK, WORK), TONES[1])
    for tone, move, soft in [(TONES[2], 0.17, 22), (TONES[3], 0.52, 26), (TONES[4], 0.98, 20)]:
        shifted = _moved(body, int(LIGHT[0] * half * move), int(LIGHT[1] * half * move * tall))
        art.paste(tone, mask=_round_corners(ImageChops.multiply(body, shifted), soft))
    edge = _moved(body, int(LIGHT[0] * half * 0.09), int(LIGHT[1] * half * 0.09))
    art.paste(TONES[0], mask=ImageChops.subtract(body, edge))

    # Flat patches break the smooth bands: the rock is chipped, not turned.
    draw = ImageDraw.Draw(art)
    for _ in range(9):
        angle, reach = rng.random() * math.tau, 0.15 + 0.6 * rng.random()
        x, y = math.cos(angle) * reach, math.sin(angle) * reach * tall
        lit = (x * LIGHT[0] + y * LIGHT[1]) + 0.45 * (rng.random() - 0.5)
        tone = TONES[max(0, min(4, round(2 + lit * 2.4)))]
        size = 0.10 + 0.12 * rng.random()
        n = rng.choice([4, 5])
        start = rng.random() * math.tau
        draw.polygon([at(x + math.cos(start + math.tau * i / n) * size * (0.7 + 0.5 * rng.random()),
                         y + math.sin(start + math.tau * i / n) * size * 0.7) for i in range(n)], fill=tone)

    # A crater is a bowl: its near-light wall is dark, its far wall is lit,
    # and a rim catches the light.
    for x, y, radius in craters:
        y *= tall
        cx, cy = at(x, y)
        r = radius * half
        squash = 0.84
        draw.ellipse((cx - r * 1.14, cy - r * squash * 1.14, cx + r * 1.14, cy + r * squash * 1.14), fill=TONES[3])
        draw.ellipse((cx - r, cy - r * squash, cx + r, cy + r * squash), fill=TONES[0])
        bowl = Image.new("L", (WORK, WORK), 0)
        ImageDraw.Draw(bowl).ellipse((cx - r, cy - r * squash, cx + r, cy + r * squash), fill=255)
        for tone, move in [(TONES[1], 0.30), (TONES[2], 0.78)]:
            far = _moved(bowl, int(-LIGHT[0] * r * move), int(-LIGHT[1] * r * move))
            art.paste(tone, mask=ImageChops.multiply(bowl, far))
    # Pits, small.
    for _ in range(16):
        angle, reach = rng.random() * math.tau, 0.85 * math.sqrt(rng.random())
        cx, cy = at(math.cos(angle) * reach, math.sin(angle) * reach * tall)
        r = half * (0.012 + 0.022 * rng.random())
        draw.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=TONES[0])

    # The outline is inside the silhouette, one weight all round.
    inner = body.filter(ImageFilter.MinFilter(17))
    art.paste(OUTLINE, mask=ImageChops.subtract(body, inner))
    image = art.convert("RGBA")
    image.putalpha(body)
    return image.resize((FINAL, FINAL), Image.Resampling.LANCZOS)


def _renderer(name: str):
    def render(out_dir: str | Path, **opts) -> List[Path]:
        del opts
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=name,
            rows=ROWS,
            render_fn=lambda _anim, _frame, _count: _render(name),
            out_dir=out_dir,
            frame_size=(FINAL, FINAL),
            auto_crop=True,
            crop_margin=4,
        )
        return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

    return render


TARGETS = {name: {"render": _renderer(name)} for name in SHAPES}


if __name__ == "__main__":
    import sys
    sheet = Image.new("RGBA", (FINAL * 4, FINAL), (6, 6, 14, 255))
    for column, name in enumerate(SHAPES):
        rock = _render(name)
        sheet.alpha_composite(rock, (column * FINAL, 0))
    sheet.save(sys.argv[1])
