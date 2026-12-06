"""The flame tongues the game's fire draws around a burning body.

One loose texture, ``flame_tongues.png``: three flame shapes (rows: tall, fork,
curl), each in sixteen looping frames (columns), every cell 128x192 with its
base at the bottom. It is data for the ignition shader
(``crates/ambition_render/src/rendering/ignition.wgsl``), not a picture: the
red channel is the whole flame, green its middle, blue its core, and alpha is
the whole flame again. The shader tints the three with a look's palette, so
one texture serves warm, cold and Void fire.

Every tongue stays inside its cell with a margin, so the shader's tiles meet
on empty columns instead of cutting a tongue with a straight edge.

``flame_tongues_preview.png`` shows the frames in the default orange palette.
The install hook places the texture under ``assets/sprites/entities/``.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List, Sequence, Tuple

import yaml
from PIL import Image, ImageDraw

TARGET_NAME = "flame_tongues"
INSTALL_SUBDIR = "entities"
FRAMES = 16
CELL = (128, 192)
SS = 4
#: Horizontal room each side of a cell, as a share of its width.
MARGIN = 0.07

SHEET_FILES = (
    "flame_tongues.png",
    f"{TARGET_NAME}_preview.png",
    f"{TARGET_NAME}_manifest.yaml",
)

Point = Tuple[float, float]

# A tongue: the x of its root on the base, the tip, the shoulder its left side
# swells through, and its width at the root. Cell units, y down.
TALL = [
    dict(root=0.48, tip=(0.50, 0.06), shoulder=(0.23, 0.46), width=0.41),
    dict(root=0.71, tip=(0.80, 0.40), shoulder=(0.61, 0.63), width=0.20),
]
FORK = [
    dict(root=0.40, tip=(0.27, 0.18), shoulder=(0.20, 0.50), width=0.39),
    dict(root=0.68, tip=(0.76, 0.29), shoulder=(0.71, 0.54), width=0.27),
]
CURL = [
    dict(root=0.50, tip=(0.66, 0.12), shoulder=(0.39, 0.48), width=0.46),
    dict(root=0.30, tip=(0.15, 0.45), shoulder=(0.12, 0.66), width=0.16),
]
SHAPES = (("tall", TALL), ("fork", FORK), ("curl", CURL))
# Each layer is narrower and shorter than the one around it.
NARROW = (1.0, 0.76, 0.36)
SHORT = (1.0, 0.82, 0.57)


def _cubic(a: Point, b: Point, c: Point, d: Point, n: int = 28) -> List[Point]:
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((
            u**3 * a[0] + 3 * u * u * t * b[0] + 3 * u * t * t * c[0] + t**3 * d[0],
            u**3 * a[1] + 3 * u * u * t * b[1] + 3 * u * t * t * c[1] + t**3 * d[1],
        ))
    return out


def tongue_outline(tongue: dict, layer: int, phase: float, index: int) -> List[Point]:
    """The closed outline of one tongue layer at one phase, in cell units."""
    root, width = tongue["root"], tongue["width"]
    tip_x, tip_y = tongue["tip"]
    sh_x, sh_y = tongue["shoulder"]
    narrow, short = NARROW[layer], SHORT[layer]
    sway = math.sin(phase + index * 1.7) * 0.11
    pulse = 1.0 + math.cos(phase * 2.0 + index) * 0.09

    def at(x: float, y: float) -> Point:
        height = 1.0 - y
        x = root + (x - root) * narrow + sway * height * height
        # Pull every tongue inside the cell's margins.
        x = 0.5 + (x - 0.5) * (1.0 - 2.0 * MARGIN) / 1.06
        return (x, 0.985 - height * short * pulse * 0.9)

    start = at(root - width * 0.5, 1.0)
    pts = [start]
    pts += _cubic(start, at(root - width, 0.81), at(sh_x, sh_y), at(tip_x, tip_y))
    pts += _cubic(pts[-1], at(tip_x - width * 0.06, tip_y + 0.23), at(root + width * 0.21, 0.54),
                  at(root + width * 0.37, 0.70))
    pts += _cubic(pts[-1], at(root + width * 0.71, 0.83), at(root + width * 0.67, 0.94),
                  at(root + width * 0.49, 1.0))
    return pts


def render_cell(tongues: Sequence[dict], frame: int) -> Image.Image:
    """One cell: R the whole flame, G its middle, B its core, A the whole."""
    w, h = CELL[0] * SS, CELL[1] * SS
    phase = frame * math.tau / FRAMES
    layers = []
    for layer in range(3):
        mask = Image.new("L", (w, h), 0)
        draw = ImageDraw.Draw(mask)
        for index, tongue in enumerate(tongues):
            outline = tongue_outline(tongue, layer, phase, index)
            draw.polygon([(x * w, y * h) for x, y in outline], fill=255)
        layers.append(mask.resize(CELL, Image.Resampling.BOX))
    edge, middle, core = layers
    return Image.merge("RGBA", (edge, middle, core, edge))


def render_atlas() -> Image.Image:
    atlas = Image.new("RGBA", (CELL[0] * FRAMES, CELL[1] * len(SHAPES)), (0, 0, 0, 0))
    for row, (_, tongues) in enumerate(SHAPES):
        for frame in range(FRAMES):
            atlas.paste(render_cell(tongues, frame), (frame * CELL[0], row * CELL[1]))
    return atlas


def margin_coverage(atlas: Image.Image) -> int:
    """The most flame any cell carries in its outermost two columns."""
    alpha = atlas.getchannel("A")
    worst = 0
    for col in range(FRAMES):
        for x in (col * CELL[0], col * CELL[0] + 1, (col + 1) * CELL[0] - 2, (col + 1) * CELL[0] - 1):
            worst = max(worst, max(alpha.crop((x, 0, x + 1, atlas.height)).getdata()))
    return worst


def preview(atlas: Image.Image) -> Image.Image:
    """The atlas tinted with the default orange fire, on a dark ground."""
    edge = (0.92, 0.28, 0.05)
    middle = (1.0, 0.62, 0.12)
    core = (1.0, 0.95, 0.65)
    r, g, b, a = atlas.split()
    out = Image.new("RGB", atlas.size, (24, 26, 34))
    px = out.load()
    rp, gp, bp = r.load(), g.load(), b.load()
    for y in range(atlas.height):
        for x in range(atlas.width):
            outer, mid, hot = rp[x, y] / 255, gp[x, y] / 255, bp[x, y] / 255
            if outer <= 0:
                continue
            hot_any = max(mid, hot)
            colour = [edge[i] * (outer - hot_any) + middle[i] * (hot_any - hot) + core[i] * hot for i in range(3)]
            base = px[x, y]
            px[x, y] = tuple(round(base[i] * (1 - outer) + 255 * min(1.0, colour[i])) for i in range(3))
    return out


def render(out_dir: str | Path, **opts) -> List[Path]:
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    atlas = render_atlas()
    spill = margin_coverage(atlas)
    if spill:
        raise ValueError(f"a flame tongue reaches its cell's edge (alpha {spill}); the shader's tiles would cut it")
    atlas_path = out_dir / "flame_tongues.png"
    atlas.save(atlas_path)
    preview_path = out_dir / f"{TARGET_NAME}_preview.png"
    preview(atlas).save(preview_path)
    manifest_path = out_dir / f"{TARGET_NAME}_manifest.yaml"
    manifest_path.write_text(yaml.safe_dump({
        "generated_by": "ambition_sprite2d_renderer.targets.props.flame_tongues",
        "target": TARGET_NAME,
        "texture": "flame_tongues.png",
        "frames": FRAMES,
        "shapes": [name for name, _ in SHAPES],
        "cell": list(CELL),
        "channels": {"r": "whole flame", "g": "middle", "b": "core", "a": "whole flame"},
        "consumer": "crates/ambition_render/src/rendering/ignition.wgsl",
    }, sort_keys=False), encoding="utf8")
    return [atlas_path, preview_path, manifest_path]
