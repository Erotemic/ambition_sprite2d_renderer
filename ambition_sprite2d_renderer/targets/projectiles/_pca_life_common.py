"""Shared visual and Conway-Life helpers for PCA cellular projectiles.

The Perfect Cellular Automaton's authored effects all read from the same visual
language: dark membranes, bright living cells, and exact Conway evolution when a
named Life pattern is involved.
"""
from __future__ import annotations

import math
from typing import Iterable

from PIL import Image, ImageFilter

from ambition_sprite2d_renderer.core.draw import blending_draw

Cell = tuple[int, int]

DEEP = (5, 18, 14)
SHADOW = (5, 12, 10)
MEMBRANE = (20, 120, 82)
MEMBRANE_HI = (71, 227, 143)
CELL_EDGE = (16, 66, 49)
CELL_RIM = (89, 240, 136)
CELL_CORE = (214, 255, 220)
GLINT = (242, 255, 246)
CYAN = (95, 233, 248)
MAGENTA = (244, 88, 184)


def parse_pattern(rows: list[str]) -> set[Cell]:
    return {(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "#"}


def life_step(cells: set[Cell]) -> set[Cell]:
    counts: dict[Cell, int] = {}
    for x, y in cells:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy:
                    key = (x + dx, y + dy)
                    counts[key] = counts.get(key, 0) + 1
    return {cell for cell, n in counts.items() if n == 3 or (n == 2 and cell in cells)}


def generation(seed: set[Cell], index: int) -> set[Cell]:
    cells = set(seed)
    for _ in range(index):
        cells = life_step(cells)
    return cells


def normalize(cells: Iterable[Cell]) -> list[Cell]:
    pts = list(cells)
    min_x = min(x for x, _ in pts)
    min_y = min(y for _, y in pts)
    return [(x - min_x, y - min_y) for x, y in pts]


def canvas(frame_w: int, frame_h: int, supersample: int) -> tuple[Image.Image, object]:
    image = Image.new("RGBA", (frame_w * supersample, frame_h * supersample), (0, 0, 0, 0))
    return image, blending_draw(image)


def disc(draw, center, radius: float, colour, alpha: int, supersample: int) -> None:
    if radius <= 0 or alpha <= 1:
        return
    x, y = center[0] * supersample, center[1] * supersample
    r = radius * supersample
    draw.ellipse([x - r, y - r, x + r, y + r], fill=tuple(colour) + (alpha,))


def ring(draw, center, radius: float, width: float, colour, alpha: int, supersample: int) -> None:
    if radius <= 0 or alpha <= 1:
        return
    x, y = center[0] * supersample, center[1] * supersample
    r = radius * supersample
    draw.ellipse(
        [x - r, y - r, x + r, y + r],
        outline=tuple(colour) + (alpha,),
        width=max(1, round(width * supersample)),
    )


def arc(draw, center, radius: float, width: float, start_deg: float, end_deg: float, colour, alpha: int, supersample: int) -> None:
    if radius <= 0 or alpha <= 1:
        return
    x, y = center[0] * supersample, center[1] * supersample
    r = radius * supersample
    draw.arc(
        [x - r, y - r, x + r, y + r],
        start=start_deg,
        end=end_deg,
        fill=tuple(colour) + (alpha,),
        width=max(1, round(width * supersample)),
    )


def cell(draw, center, size: float, alpha: float, supersample: int, accent: tuple[int, int, int] | None = None) -> None:
    """Draw one living cell: glow, bevel, bright core, and specular glint."""
    accent = accent or CELL_RIM
    x, y = center[0] * supersample, center[1] * supersample
    half = size * 0.5 * supersample
    outer = [x - half, y - half, x + half, y + half]
    glow = half * 1.8
    draw.rounded_rectangle(
        [x - glow, y - glow, x + glow, y + glow],
        radius=max(1, int(half * 0.9)),
        fill=tuple(accent) + (int(46 * alpha),),
    )
    draw.rounded_rectangle(
        outer,
        radius=max(1, int(half * 0.34)),
        fill=CELL_EDGE + (int(238 * alpha),),
        outline=SHADOW + (int(240 * alpha),),
        width=max(1, round(1.4 * supersample)),
    )
    rim_inset = half * 0.16
    draw.rounded_rectangle(
        [x - half + rim_inset, y - half + rim_inset, x + half - rim_inset, y + half - rim_inset],
        radius=max(1, int(half * 0.28)),
        fill=tuple(accent) + (int(245 * alpha),),
    )
    core = half * 0.48
    draw.rounded_rectangle(
        [x - core, y - core, x + core, y + core],
        radius=max(1, int(core * 0.35)),
        fill=CELL_CORE + (int(250 * alpha),),
    )
    gleam = core * 0.6
    draw.ellipse(
        [x - core * 0.8, y - core * 0.92, x - core * 0.8 + gleam, y - core * 0.92 + gleam],
        fill=GLINT + (int(230 * alpha),),
    )


def pattern(draw, center, cells: set[Cell] | list[Cell], cell_px: float, alpha: float, supersample: int, accent=None) -> None:
    pts = list(cells)
    if not pts:
        return
    xs = [x for x, _ in pts]
    ys = [y for _, y in pts]
    mid_x = (min(xs) + max(xs)) * 0.5
    mid_y = (min(ys) + max(ys)) * 0.5
    for x, y in pts:
        point = (center[0] + (x - mid_x) * cell_px, center[1] + (y - mid_y) * cell_px)
        cell(draw, point, cell_px * 0.92, alpha, supersample, accent=accent)


def finish(image: Image.Image, blur: float, supersample: int, frame_w: int, frame_h: int) -> Image.Image:
    glow = image.filter(ImageFilter.GaussianBlur(blur * supersample))
    out = Image.new("RGBA", image.size, (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(image)
    return out.resize((frame_w, frame_h), Image.LANCZOS)


def orbit_point(center: tuple[float, float], radius: float, turns: float) -> tuple[float, float]:
    return (center[0] + math.cos(turns * math.tau) * radius, center[1] + math.sin(turns * math.tau) * radius)
