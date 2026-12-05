"""The Perfect Cellular Automaton's charge shot: a ball of live cells.

The redesign keeps the exact design intent — each tier is identified by a real
Life oscillator — but pushes the rendering toward a more premium in-game look:
substantial membranes, brighter cellular material, orbiting satellites, and a
clear tier ladder from a tiny blinker to a full pulsar containment sphere.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

from ...authoring.sheet_build import build_sheet, write_canonical
from ._pca_life_common import (
    CYAN,
    GLINT,
    MAGENTA,
    MEMBRANE,
    MEMBRANE_HI,
    canvas,
    cell,
    disc,
    finish,
    generation,
    orbit_point,
    parse_pattern,
    pattern,
    ring,
    arc,
    life_step,
)

TARGET_NAME = "pca_charge_shot"
FRAME_W, FRAME_H = 112, 112
SUPERSAMPLE = 4
Cell = tuple[int, int]

ROWS: list[tuple[str, int, int]] = [
    ("travel_tier1", 4, 80),
    ("travel_tier2", 4, 76),
    ("travel_tier3", 4, 70),
    ("travel_tier4", 6, 64),
    ("travel_tier5", 6, 60),
    ("spawn", 5, 40),
    ("impact_light", 6, 46),
    ("impact_heavy", 9, 48),
]

TIER_RADIUS = {1: 7.0, 2: 10.0, 3: 14.0, 4: 18.5, 5: 25.0}

SEEDS: dict[int, set[Cell]] = {
    1: parse_pattern(["###"]),
    2: parse_pattern([".###", "###."]),
    3: parse_pattern(["##..", "##..", "..##", "..##"]),
    4: parse_pattern([".#..", "..##", "##..", "..#."]),
    5: parse_pattern([
        "..###...###..",
        ".............",
        "#....#.#....#",
        "#....#.#....#",
        "#....#.#....#",
        "..###...###..",
        ".............",
        "..###...###..",
        "#....#.#....#",
        "#....#.#....#",
        "#....#.#....#",
        ".............",
        "..###...###..",
    ]),
}
GLIDER = parse_pattern([".#.", "..#", "###"])


def _core_ball(draw, center, radius: float, tier: int, generation_index: int, phase: float, alpha: float = 1.0) -> None:
    pulse = 1.0 + 0.065 * math.sin(phase * math.tau)
    swell = radius * pulse
    # Outer aura + containment membrane.
    disc(draw, center, swell * 1.95, MEMBRANE, int(26 * alpha), SUPERSAMPLE)
    disc(draw, center, swell * 1.42, MEMBRANE, int(58 * alpha), SUPERSAMPLE)
    disc(draw, center, swell * 1.12, (7, 17, 14), int(212 * alpha), SUPERSAMPLE)
    ring(draw, center, swell * 1.02, max(0.8, radius * 0.09), MEMBRANE_HI, int(212 * alpha), SUPERSAMPLE)
    ring(draw, center, swell * 0.82, max(0.5, radius * 0.06), CYAN, int(76 * alpha), SUPERSAMPLE)
    for start in (18, 138, 258):
        arc(draw, center, swell * 1.22, max(0.5, radius * 0.045), start + phase * 70, start + 58 + phase * 70, MEMBRANE_HI, int(130 * alpha), SUPERSAMPLE)

    cells = generation(SEEDS[tier], generation_index)
    span = max(max(x for x, _ in cells) - min(x for x, _ in cells), max(y for _, y in cells) - min(y for _, y in cells)) + 1
    cell_px = (swell * 1.42) / max(span, 3)
    pattern(draw, center, cells, cell_px, alpha, SUPERSAMPLE)

    if tier >= 2:
        count = 4 if tier == 2 else (7 if tier == 3 else 10)
        orbit_r = swell * (1.14 if tier == 2 else 1.22)
        for index in range(count):
            turns = phase * (0.26 if tier == 2 else 0.4) + index / count
            point = orbit_point(center, orbit_r, turns)
            accent = CYAN if index % 2 else MEMBRANE_HI
            cell(draw, point, max(2.4, radius * 0.12), 0.85 * alpha, SUPERSAMPLE, accent=accent)

    if tier >= 4:
        for index in range(2):
            turns = -phase * 0.28 + index * 0.5
            orbit = orbit_point(center, swell * 1.58, turns)
            g_cells = set(GLIDER)
            for _ in range((generation_index + index * 2) % 4):
                g_cells = life_step(g_cells)
            pattern(draw, orbit, g_cells, max(1.0, radius * 0.17), 0.82 * alpha, SUPERSAMPLE, accent=CYAN if index else MEMBRANE_HI)
        if tier == 4:
            for i in range(5):
                mote = orbit_point(center, swell * 1.8, phase * 0.18 + i / 5.0)
                cell(draw, mote, 3.6, 0.55 * alpha, SUPERSAMPLE, accent=MEMBRANE_HI)

    if tier >= 5:
        count = 18
        for index in range(count):
            turns = phase * 0.08 + index / count
            point = orbit_point(center, swell * 1.86, turns)
            if index % 3 != generation_index % 3:
                cell(draw, point, max(1.3, radius * 0.12), 0.66 * alpha, SUPERSAMPLE, accent=CYAN if index % 2 else MEMBRANE_HI)
        ring(draw, center, swell * 1.88, max(0.6, radius * 0.03), GLINT, int(110 * alpha), SUPERSAMPLE)
        for start in (42, 198, 318):
            arc(draw, center, swell * 2.04, max(0.4, radius * 0.03), start - phase * 38, start + 32 - phase * 38, MAGENTA, int(58 * alpha), SUPERSAMPLE)


def _travel(tier: int, frame_idx: int, frame_count: int) -> Image.Image:
    image, draw = canvas(FRAME_W, FRAME_H, SUPERSAMPLE)
    phase = frame_idx / frame_count
    center = (FRAME_W * 0.54, FRAME_H * 0.5)
    radius = TIER_RADIUS[tier]
    wake_steps = 2 if tier <= 2 else 4
    for step in range(1, wake_steps + 1):
        back = (center[0] - radius * 0.9 * step, center[1] + (step % 2 - 0.5) * 2.8)
        disc(draw, back, radius * max(0.22, 0.95 - 0.18 * step), MEMBRANE, int(84 / step), SUPERSAMPLE)
    _core_ball(draw, center, radius, tier, frame_idx, phase)
    return finish(image, blur=1.0 + 0.13 * tier, supersample=SUPERSAMPLE, frame_w=FRAME_W, frame_h=FRAME_H)


def _spawn(frame_idx: int, frame_count: int) -> Image.Image:
    image, draw = canvas(FRAME_W, FRAME_H, SUPERSAMPLE)
    t = frame_idx / max(1, frame_count - 1)
    center = (FRAME_W * 0.5, FRAME_H * 0.5)
    flare = (1.0 - t) ** 1.5
    disc(draw, center, 34.0 * flare + 5.0, GLINT, int(220 * flare), SUPERSAMPLE)
    ring(draw, center, 8.0 + 36.0 * t, 2.4 * (1.0 - t) + 0.4, MEMBRANE_HI, int(200 * (1.0 - t)), SUPERSAMPLE)
    for index in range(6):
        turns = index / 6.0 + t * 0.1
        point = orbit_point(center, 40.0 * (1.0 - t), turns)
        cell(draw, point, 5.0 * (1.0 - t) + 1.6, flare, SUPERSAMPLE, accent=CYAN)
    _core_ball(draw, center, TIER_RADIUS[5] * (0.32 + 0.68 * t), 5, frame_idx, t, alpha=min(1.0, t * 1.9))
    return finish(image, blur=1.35, supersample=SUPERSAMPLE, frame_w=FRAME_W, frame_h=FRAME_H)


def _impact(heavy: bool, frame_idx: int, frame_count: int) -> Image.Image:
    image, draw = canvas(FRAME_W, FRAME_H, SUPERSAMPLE)
    t = frame_idx / max(1, frame_count - 1)
    center = (FRAME_W * 0.5, FRAME_H * 0.5)
    fade = (1.0 - t) ** 1.3
    peak = 40.0 if heavy else 22.0
    disc(draw, center, peak * (0.28 + 0.7 * t), GLINT, int(210 * fade), SUPERSAMPLE)
    ring(draw, center, peak * (0.22 + t), 3.0 * fade + 0.6, MEMBRANE_HI, int(225 * fade), SUPERSAMPLE)
    if heavy:
        ring(draw, center, peak * (0.18 + 1.55 * t), 1.6 * fade + 0.5, CYAN, int(165 * fade), SUPERSAMPLE)
    count = 16 if heavy else 9
    for index in range(count):
        turns = index / count + 0.03
        reach = peak * (0.4 + t * (1.65 if heavy else 1.05))
        point = orbit_point(center, reach, turns)
        cell(draw, point, (3.9 if heavy else 3.1) * fade + 0.8, fade, SUPERSAMPLE, accent=CYAN if index % 2 else MEMBRANE_HI)
    if heavy:
        for index in range(5):
            g_center = orbit_point(center, 10 + peak * (0.6 + t * 1.1), index / 5.0 + t * 0.05)
            g = generation(GLIDER, (frame_idx + index) % 4)
            pattern(draw, g_center, g, 2.5 * fade + 1.2, fade * 0.82, SUPERSAMPLE, accent=CYAN)
    return finish(image, blur=1.5, supersample=SUPERSAMPLE, frame_w=FRAME_W, frame_h=FRAME_H)


def render_frame(animation: str, frame_idx: int, frame_count: int) -> Image.Image:
    if animation.startswith("travel_tier"):
        return _travel(int(animation[-1]), frame_idx, frame_count)
    if animation == "spawn":
        return _spawn(frame_idx, frame_count)
    if animation == "impact_light":
        return _impact(False, frame_idx, frame_count)
    if animation == "impact_heavy":
        return _impact(True, frame_idx, frame_count)
    raise ValueError(f"{TARGET_NAME}: no drawer for {animation!r}")


ACTOR_METADATA = {
    "actor": {
        "character_id": TARGET_NAME,
        "display_name": "PCA Charge Shot",
    },
    "authoring_description": {
        "concept": (
            "The Perfect Cellular Automaton's held-and-released charge blast "
            "(a Mewtwo Shadow Ball analogue). Each tier is a real Life oscillator "
            "sealed inside a containment membrane: blinker, toad, beacon, clock, pulsar."
        ),
        "visual_language": [
            "dark-green cellular membranes with bright living squares and cyan highlight accents",
            "each tier is visually distinct by structure, not merely by scale",
            "high tiers gain orbiting satellites, circling gliders, and an outer compression lattice",
            "the wake trails behind on the authored +x travel direction",
        ],
    },
    "gameplay_description": {
        "role": "chargeable neutral-special projectile",
        "authoring_notes": [
            "Tier rows are separate animations: the runtime picks the row for the release tier.",
            "Each travel row covers whole oscillator periods, so it loops exactly.",
        ],
    },
    "tags": ["projectile", "charge_shot", "cellular", "perfect_cellular_automaton"],
}


def render(out_dir: str | Path, **opts):
    del opts
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=render_frame,
        out_dir=Path(out_dir),
        frame_size=(FRAME_W, FRAME_H),
        auto_crop=True,
        crop_margin=3,
        actor_metadata=ACTOR_METADATA,
    )
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    return [Path(outputs[key]) for key in keys if outputs.get(key)]


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return write_canonical(TARGET_NAME, ROWS, render_frame, Path(out_dir), frame_size=(FRAME_W, FRAME_H))


__all__ = ["ACTOR_METADATA", "ROWS", "TARGET_NAME", "render", "render_canonical", "render_frame"]
