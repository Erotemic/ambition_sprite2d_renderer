"""Detached discrete-generation VFX for the Perfect Cellular Automaton.

The redesign aims for a stronger in-game identity than the earlier thin-square
pass: living, beveled cells; visible containment membranes; richer cellular
fronts; and clearer progression from local birth/death up through charge and
release motifs.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Sequence

from ..projectiles._pca_life_common import generation as life_generation
from ..projectiles._pca_life_common import life_step, parse_pattern
from ._character_vfx_common import (
    Canvas,
    fade,
    make_spec,
    publish_canonical,
    publish_catalog,
    sheet_files,
    smoothstep,
    window,
)

TARGET_NAME = "pca_vfx"
FX = {"cue_family": "pca", "residency": "OwnedByCharacter", "fade": "OverItsLife"}
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (144, 144)

ROWS = [
    ("cell_birth", 9, 54),
    ("cell_death", 9, 54),
    ("rule_front", 11, 58),
    ("glider_launch", 10, 50),
    ("glider_impact", 10, 48),
    ("oscillator_pulse", 12, 68),
    ("still_life_lock", 10, 58),
    ("garden_growth", 12, 60),
    ("causal_cone_expand", 11, 56),
    ("causal_cone_collapse", 11, 56),
    ("fixed_point_acquire", 11, 58),
    ("phase_boundary", 12, 66),
    ("generation_wipe", 10, 50),
    ("corruption_seed", 12, 64),
    ("life_intake", 6, 46),
    ("life_build", 22, 100),
    ("life_release", 8, 44),
]

OUTLINE = (6, 12, 12, 255)
ACID = (174, 244, 90, 255)
ACID_LIGHT = (232, 255, 190, 255)
EMERALD = (20, 120, 84, 255)
EMERALD_DARK = (12, 46, 38, 255)
EMERALD_GLOW = (34, 166, 118, 255)
CYAN = (88, 225, 242, 255)
VIOLET = (110, 80, 170, 255)
VIOLET_LIGHT = (188, 134, 243, 255)
MAGENTA = (244, 96, 188, 255)
CERAMIC = (240, 236, 222, 255)
SHADOW = (7, 16, 14, 255)

GLIDER_SEED = parse_pattern([".#.", "..#", "###"])
BLINKER = parse_pattern(["###"])
TOAD = parse_pattern([".###", "###."])
BEACON = parse_pattern(["##..", "##..", "..##", "..##"])
CLOCK = parse_pattern([".#..", "..##", "##..", "..#."])
PULSAR = parse_pattern([
    "..###...###..", ".............", "#....#.#....#", "#....#.#....#",
    "#....#.#....#", "..###...###..", ".............", "..###...###..",
    "#....#.#....#", "#....#.#....#", "#....#.#....#", ".............",
    "..###...###..",
])
LADDER = [BLINKER, TOAD, BEACON, CLOCK, PULSAR]


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _cell(c: Canvas, x: float, y: float, size: float, color, alpha: float = 1.0, accent=None) -> None:
    accent = accent or ACID_LIGHT
    h = size * 0.5
    c.rect((x - h * 1.35, y - h * 1.35, x + h * 1.35, y + h * 1.35), fill=fade(color, 0.12 * alpha))
    c.rect(
        (x - h, y - h, x + h, y + h),
        fill=fade(EMERALD_DARK, 0.92 * alpha),
        outline=fade(SHADOW, 0.95 * alpha),
        width=max(0.8, size * 0.12),
    )
    rim = h * 0.78
    c.rect((x - rim, y - rim, x + rim, y + rim), fill=fade(color, 0.94 * alpha), outline=None)
    core = h * 0.42
    c.rect((x - core, y - core, x + core, y + core), fill=fade(ACID_LIGHT, 0.98 * alpha), outline=None)
    glint = core * 0.9
    c.ellipse((x - core * 0.4, y - core * 0.5), glint * 0.36, fill=fade(accent, 0.9 * alpha))


def _halo(c: Canvas, center: tuple[float, float], r: float, alpha: float, *, color=EMERALD_GLOW, ring_alpha: float = 0.55) -> None:
    c.ellipse(center, r * 1.35, fill=fade(color, 0.12 * alpha))
    c.ellipse(center, r, fill=fade(EMERALD_DARK, 0.80 * alpha), outline=fade(ACID_LIGHT, ring_alpha * alpha), width=1.0)


def _pattern(c: Canvas, center: tuple[float, float], cells: set[tuple[int, int]] | list[tuple[int, int]], cell_px: float, alpha: float = 1.0, *, color=ACID, accent=ACID_LIGHT) -> None:
    pts = list(cells)
    xs = [x for x, _ in pts]
    ys = [y for _, y in pts]
    mx = (min(xs) + max(xs)) * 0.5
    my = (min(ys) + max(ys)) * 0.5
    for x, y in pts:
        _cell(c, center[0] + (x - mx) * cell_px, center[1] + (y - my) * cell_px, cell_px * 0.92, color, alpha, accent=accent)


def _rule110_step(row: Sequence[int]) -> list[int]:
    bits = (0, 1, 1, 0, 1, 1, 1, 0)
    n = len(row)
    return [bits[(int(row[(i - 1) % n]) << 2) | (int(row[i]) << 1) | int(row[(i + 1) % n])] for i in range(n)]


def _rule_rows(width: int, steps: int, seed: int = 0) -> list[list[int]]:
    row = [0] * width
    row[width // 2] = 1
    if width > 5:
        row[(width // 2 + 2 + seed) % width] = 1
    rows = [row]
    for _ in range(steps - 1):
        row = _rule110_step(row)
        rows.append(row)
    return rows


def _glider_phase(index: int) -> set[tuple[int, int]]:
    return life_generation(GLIDER_SEED, index % 4)


def _draw_rule_strip(c: Canvas, rows: list[list[int]], visible: int, *, base_y: float, dy: float, cell_px: float, upward: bool = False) -> None:
    for gy, row in enumerate(rows[:visible]):
        y = base_y - gy * dy if upward else base_y + gy * dy
        for gx, live in enumerate(row):
            if live:
                color = ACID if (gx + gy) % 4 else CYAN
                accent = ACID_LIGHT if (gx + gy) % 2 else CYAN
                _cell(c, 72 + (gx - (len(row) // 2)) * cell_px, y, cell_px * 0.78, color, 0.82, accent=accent)


def _cell_birth(c: Canvas, p: float) -> None:
    q = window(p, 0.5)
    t = min(1.0, p * 1.08)
    ring = 6 + 20 * smoothstep(t)
    _halo(c, (72, 72), ring, q)
    phases = [
        {(0, 0)},
        {(0, 0), (-1, 0), (1, 0)},
        {(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)},
        {(-1, -1), (1, -1), (-1, 1), (1, 1), (0, 0), (-2, 0), (2, 0)},
        {(-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1), (-2, 1), (-1, 1), (0, 1), (1, 1), (2, 1)},
    ]
    phase = min(len(phases) - 1, int(p * len(phases) * 1.02))
    _pattern(c, (72, 72), phases[phase], 11.0, q)
    if phase >= 2:
        for i in range(6):
            a = i * math.tau / 6 + p * 0.5
            _cell(c, 72 + math.cos(a) * ring * 0.95, 72 + math.sin(a) * ring * 0.95, 4.2, CYAN, q * 0.46, accent=CYAN)


def _cell_death(c: Canvas, p: float) -> None:
    q = window(p, 0.34)
    base = [(-2, -2), (-1, -2), (0, -2), (1, -2), (2, -2), (-2, -1), (0, -1), (2, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-2, 1), (0, 1), (2, 1), (-2, 2), (-1, 2), (0, 2), (1, 2), (2, 2)]
    shed = min(8, int(p * 9.0))
    radius = 8 + 18 * p
    c.ellipse((72, 72), radius, outline=fade(CYAN, 0.32 * q), width=0.8)
    for i, (ix, iy) in enumerate(base):
        if (abs(ix) + abs(iy) * 2 + i) % 8 < shed:
            # shed fragments drift away
            drift = max(0.0, (p - 0.28) / 0.72)
            x = 72 + ix * 11 + ix * drift * 10
            y = 72 + iy * 11 + iy * drift * 8
            _cell(c, x, y, 5.2 * (1.0 - 0.4 * drift), VIOLET_LIGHT if i % 2 else CYAN, q * 0.35)
            continue
        _cell(c, 72 + ix * 11, 72 + iy * 11, 7.4, ACID if i % 3 else CYAN, q)


def _rule_front(c: Canvas, p: float) -> None:
    rows = _rule_rows(17, 11, seed=1)
    visible = min(len(rows), 1 + int(p * len(rows)))
    _draw_rule_strip(c, rows, visible, base_y=26, dy=8.3, cell_px=6.8)
    front_y = 26 + (visible - 1) * 8.3
    c.line([(18, front_y + 5), (126, front_y + 5)], fade(CYAN, 0.78), 1.4)
    for ix in range(-4, 5, 2):
        _cell(c, 72 + ix * 10, front_y + 5, 4.2, CYAN, 0.48)


def _glider_launch(c: Canvas, p: float) -> None:
    q = window(p, 0.52)
    g = min(8, int(p * 9.0))
    if g < 3:
        cells = list(_glider_phase(0))
        cx, cy = 44.0, 78.0
        for i, (x, y) in enumerate(cells[: 2 + g]):
            _cell(c, cx + (x - 1) * 10.0, cy + (y - 1) * 10.0, 7.0, ACID if i % 2 else CYAN, q)
        _halo(c, (cx, cy), 14 + g * 4, q * 0.55)
    else:
        phase = g - 3
        cx = 48.0 + phase * 11.5
        cy = 78.0 - phase * 5.4
        _pattern(c, (cx, cy), _glider_phase(phase), 10.2, q, color=ACID, accent=CYAN)
        _halo(c, (cx, cy), 15, q * 0.44)
        for trail in range(1, 4):
            _cell(c, cx - trail * 10.5, cy + trail * 4.8, 4.0, EMERALD_GLOW, q * (0.34 / trail), accent=CYAN)


def _glider_impact(c: Canvas, p: float) -> None:
    q = window(p, 0.38)
    g = min(8, int(p * 9.0))
    barrier_x = 90.0
    c.rect((barrier_x - 2.5, 38, barrier_x + 2.5, 106), fill=fade(CERAMIC, 0.08 * q), outline=fade(CERAMIC, 0.52 * q), width=1.2)
    if g < 4:
        cx = 38.0 + g * 12.0
        _pattern(c, (cx, 72), _glider_phase(g), 9.6, q, color=ACID, accent=CYAN)
        for trail in range(1, 3):
            _cell(c, cx - trail * 9, 72 + trail * 2, 4.2, EMERALD_GLOW, q * 0.35 / trail)
    else:
        burst = (g - 3) / 5.0
        c.ellipse((barrier_x - 4, 72), 9 + burst * 18, fill=fade(CYAN, 0.08 * q), outline=fade(CYAN, 0.56 * q), width=1.0)
        frags = [(-3, -2), (-2, 1), (-1, -3), (0, 2), (1, -1), (2, 3), (3, 0), (1, 4)]
        for i, (ix, iy) in enumerate(frags):
            x = barrier_x - 8 + ix * (4.8 + burst * 3.2)
            y = 72 + iy * (4.6 + burst * 2.4)
            _cell(c, x, y, 5.6 - burst * 1.2, ACID if i % 2 else VIOLET_LIGHT, q * (0.95 - 0.25 * burst), accent=CYAN if i % 3 else ACID_LIGHT)


def _oscillator_pulse(c: Canvas, p: float) -> None:
    phase = int(p * 12) % 2
    center = (72.0, 72.0)
    _halo(c, center, 24 + 5 * math.sin(p * math.tau), 0.88)
    _pattern(c, center, life_generation(BLINKER, phase), 12.0, 0.98, color=ACID, accent=CYAN)
    for i in range(6):
        a = i * math.tau / 6 + p * math.tau * 0.5
        _cell(c, 72 + math.cos(a) * 34, 72 + math.sin(a) * 34, 4.5, CYAN if i % 2 else VIOLET_LIGHT, 0.56)


def _still_life_lock(c: Canvas, p: float) -> None:
    q = window(p, 0.5)
    phase = min(7, int(p * 8.0))
    chaos = [(-3, -2), (-2, 2), (-1, -1), (0, 3), (1, -3), (2, 1), (3, -1), (-3, 1), (2, -2)]
    for i, (ix, iy) in enumerate(chaos):
        if i < phase:
            continue
        _cell(c, 72 + ix * 12, 72 + iy * 11, 6.1, VIOLET_LIGHT if i % 2 else CYAN, q * 0.62)
    stable = max(0.0, min(1.0, (phase - 2) / 4.0))
    _halo(c, (66.5, 66.5), 15, q * 0.42 * stable)
    for ix, iy in ((-1, -1), (0, -1), (-1, 0), (0, 0)):
        _cell(c, 72 + ix * 11 + 5.5, 72 + iy * 11 + 5.5, 9.0, ACID, q * stable)


def _garden_growth(c: Canvas, p: float) -> None:
    rows = _rule_rows(19, 12, seed=3)
    visible = min(len(rows), 1 + int(p * len(rows)))
    _draw_rule_strip(c, rows, visible, base_y=122, dy=8.0, cell_px=6.1, upward=True)
    _cell(c, 72, 122, 7.0, CYAN, 0.96)
    c.line([(72, 122), (72, 126)], fade(CYAN, 0.76), 1.2)


def _causal_cone(c: Canvas, p: float, collapse: bool) -> None:
    q = window(p, 0.55)
    generation = min(9, int(p * 10.2))
    if collapse:
        generation = 9 - generation
    apex = (72.0, 28.0 if collapse else 116.0)
    direction = 1 if collapse else -1
    for g in range(generation + 1):
        y = apex[1] + direction * g * 9.0
        for xstep in range(-g, g + 1, 2):
            color = ACID if abs(xstep) == g or g == 0 else CYAN
            _cell(c, 72 + xstep * 5.6, y, 5.1, color, q * (0.92 - g * 0.04), accent=ACID_LIGHT if color == ACID else CYAN)
    _halo(c, apex, 9.0, q * 0.5, color=CYAN)
    _cell(c, apex[0], apex[1], 7.0, VIOLET_LIGHT, q)


def _causal_cone_expand(c: Canvas, p: float) -> None:
    _causal_cone(c, p, False)


def _causal_cone_collapse(c: Canvas, p: float) -> None:
    _causal_cone(c, p, True)


def _fixed_point_acquire(c: Canvas, p: float) -> None:
    q = window(p, 0.56)
    generation = min(7, int(p * 8.0))
    noise = [(-3, -3), (-2, 1), (-1, -2), (0, 3), (1, -1), (2, 2), (3, -2), (-3, 2), (3, 1), (0, -3)]
    for i, (ix, iy) in enumerate(noise):
        if (i + generation) % 8 < generation:
            continue
        _cell(c, 72 + ix * 11, 72 + iy * 11, 5.5, CYAN if i % 2 else VIOLET_LIGHT, q * 0.58)
    stable = max(0.0, min(1.0, (generation - 2) / 4.0))
    fixed = [(-1, -1), (0, -1), (1, 0), (0, 1), (-1, 1), (-2, 0)]
    _halo(c, (66, 72), 18, q * 0.35 * stable)
    for ix, iy in fixed:
        _cell(c, 72 + ix * 10, 72 + iy * 10, 7.2, ACID, q * stable, accent=CYAN)
    c.ellipse((72, 72), 3.0, fill=fade(CERAMIC, q * stable), outline=fade(ACID_LIGHT, q * stable), width=0.8)


def _phase_boundary(c: Canvas, p: float) -> None:
    generation = int(p * 12)
    cell_px = 8.0
    for iy in range(-6, 7):
        y = 72 + iy * cell_px
        boundary = int(2.0 * math.sin((iy + generation) * 0.9))
        for ix in range(-7, 8):
            if abs(ix) > 6:
                continue
            x = 72 + ix * cell_px
            if ix < boundary:
                color, accent = ACID, ACID_LIGHT
            elif ix > boundary:
                color, accent = VIOLET_LIGHT, CYAN
            else:
                color, accent = MAGENTA if (iy + generation) % 2 else CYAN, ACID_LIGHT
            alpha = 0.54 if abs(ix - boundary) > 2 else 0.92
            _cell(c, x, y, 5.5, color, alpha, accent=accent)
    c.line([(72 + boundary * cell_px, 24), (72 + boundary * cell_px, 120)], fade(CYAN, 0.18), 0.8)


def _generation_wipe(c: Canvas, p: float) -> None:
    q = window(p, 0.55)
    generation = min(8, int(p * 9.0))
    rows_a = _rule_rows(15, 9, seed=0)
    rows_b = _rule_rows(15, 9, seed=2)
    threshold = 22 + generation * 12
    for gy in range(9):
        y = 37 + gy * 10
        for gx in range(15):
            x = 23 + gx * 7
            source = rows_b if y <= threshold else rows_a
            if source[gy][gx]:
                _cell(c, x, y, 5.3, ACID if y <= threshold else VIOLET_LIGHT, q * 0.8, accent=CYAN if y <= threshold else ACID_LIGHT)
    c.rect((18, threshold - 5, 126, threshold + 5), fill=fade(CYAN, 0.08 * q), outline=fade(CYAN, 0.8 * q), width=1.2)


def _corruption_seed(c: Canvas, p: float) -> None:
    generation = int(p * 12)
    radius = min(6, generation // 2 + 1)
    _halo(c, (72, 72), 12 + radius * 5, 0.52, color=MAGENTA)
    for iy in range(-6, 7):
        for ix in range(-6, 7):
            if (ix + iy * 2) % 3 != 0:
                continue
            dist = abs(ix) + abs(iy)
            corrupt = dist <= radius and ((ix * 3 + iy + generation) % 4 != 0)
            color = MAGENTA if corrupt else ACID
            accent = VIOLET_LIGHT if corrupt else CYAN
            alpha = 0.84 if corrupt else 0.46
            x = 72 + ix * 8
            y = 72 + iy * 8
            _cell(c, x, y, 5.4, color, alpha, accent=accent)
            if corrupt and (ix + iy + generation) % 4 == 0:
                c.line([(x - 4, y - 4), (x + 4, y + 4)], fade(VIOLET_LIGHT, 0.5), 0.8)
    _cell(c, 72, 72, 7.6, MAGENTA, 1.0, accent=ACID_LIGHT)


def _life_intake(c: Canvas, p: float) -> None:
    q = window(p, 0.55)
    reach = _lerp(52.0, 10.0, p)
    _halo(c, (72, 72), 10 + 8 * p, q * 0.55)
    for i in range(10):
        angle = i * math.tau / 10 + 0.2
        _cell(c, 72 + math.cos(angle) * reach, 72 + math.sin(angle) * reach, 6.6, ACID if i % 2 else CYAN, q, accent=CYAN if i % 2 else ACID_LIGHT)


def _life_build(c: Canvas, p: float) -> None:
    rung = min(4, int(p * 5.0))
    within = p * 5.0 - rung
    radius = (7.0, 10.0, 14.0, 18.5, 25.0)[rung] * (1.0 + 0.06 * math.sin(p * math.tau * 9))
    _halo(c, (72, 72), radius * 1.15, 0.92)
    cells = LADDER[rung]
    span = max(max(x for x, _ in cells) - min(x for x, _ in cells), max(y for _, y in cells) - min(y for _, y in cells)) + 1
    size = radius * 1.45 / max(span, 3)
    _pattern(c, (72, 72), life_generation(cells, int(p * 10) % 3), size, 0.98)
    if rung >= 2:
        for i in range(4 + rung):
            a = i * math.tau / (4 + rung) + p * 0.12
            _cell(c, 72 + math.cos(a) * radius * 1.24, 72 + math.sin(a) * radius * 1.24, max(3.0, radius * 0.16), CYAN if i % 2 else ACID, 0.72)
    if rung < 4 and within > 0.7:
        nxt = (7.0, 10.0, 14.0, 18.5, 25.0)[rung + 1]
        c.ellipse((72, 72), nxt, outline=fade(ACID_LIGHT, 0.6 * (within - 0.7) / 0.3), width=1.0)


def _life_release(c: Canvas, p: float) -> None:
    q = 1.0 - p
    cx = 72 + 26 * p
    _halo(c, (cx, 72), 14 + 24 * p, q, color=CYAN)
    c.ellipse((cx, 72), 13 + 26 * p, outline=fade(ACID_LIGHT, 0.86 * q), width=1.5 * q + 0.5)
    for i in range(8):
        angle = (i - 3.5) * 0.28
        reach = 12 + 56 * p
        _cell(c, 72 + math.cos(angle) * reach, 72 + math.sin(angle) * reach, 6.0 * q + 1.6, ACID if i % 2 else CYAN, q)


DRAWERS = {
    "cell_birth": _cell_birth,
    "cell_death": _cell_death,
    "rule_front": _rule_front,
    "glider_launch": _glider_launch,
    "glider_impact": _glider_impact,
    "oscillator_pulse": _oscillator_pulse,
    "still_life_lock": _still_life_lock,
    "garden_growth": _garden_growth,
    "causal_cone_expand": _causal_cone_expand,
    "causal_cone_collapse": _causal_cone_collapse,
    "fixed_point_acquire": _fixed_point_acquire,
    "phase_boundary": _phase_boundary,
    "generation_wipe": _generation_wipe,
    "corruption_seed": _corruption_seed,
    "life_intake": _life_intake,
    "life_build": _life_build,
    "life_release": _life_release,
}

SPECS = {
    "cell_birth": make_spec("cellular_growth", "A single live seed produces a visibly larger local population over discrete generations.", placement="target", relationship="startup", extra_anchor="target", size=104),
    "cell_death": make_spec("cellular_decay", "A populated patch loses cells generation by generation rather than fading continuously.", placement="target", relationship="aftermath", extra_anchor="target", size=108),
    "rule_front": make_spec("rule_evolution", "A Rule-110-like spacetime strip reveals successive cellular generations as an advancing front.", placement="world", relationship="active", rotate_safe=False, size=126),
    "glider_launch": make_spec("glider", "Five cells assemble into a glider configuration, then advance in discrete screen-right steps.", placement="source", orientation="positive_x_is_forward", mirror_x=True, relationship="release", extra_anchor="emitter", size=124),
    "glider_impact": make_spec("glider", "A cellular glider meets a barrier and breaks into evolving local fragments.", placement="contact", orientation="positive_x_is_incoming", mirror_x=True, relationship="impact", extra_anchor="contact", size=118),
    "oscillator_pulse": make_spec("oscillator", "A blinker-like cellular oscillator alternates exact horizontal and vertical states.", loop=True, placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", size=104),
    "still_life_lock": make_spec("fixed_pattern", "Transient cellular noise settles into a stable block still-life.", placement="target", relationship="aftermath", extra_anchor="target", size=112),
    "garden_growth": make_spec("rule_evolution", "A bottom seed unfolds into a dense deterministic cellular garden over visible generations.", placement="surface", orientation="positive_y_points_toward_surface", relationship="active", extra_anchor="contact", rotate_safe=True, size=128),
    "causal_cone_expand": make_spec("causal_cone", "A single cause expands into the exact reachable cellular cone over discrete ticks.", placement="target", relationship="active", extra_anchor="target", rotate_safe=False, size=126),
    "causal_cone_collapse": make_spec("causal_cone", "A populated causal cone contracts generation by generation back to one origin cell.", placement="target", relationship="release", extra_anchor="target", rotate_safe=False, size=126),
    "fixed_point_acquire": make_spec("fixed_point", "Noisy local states iterate toward one stable repeating configuration.", placement="target", relationship="aftermath", extra_anchor="target", size=112),
    "phase_boundary": make_spec("phase_boundary", "Two cellular phases maintain a jagged discrete frontier whose local cells update each tick.", loop=True, placement="world", relationship="sustain", rotate_safe=False, size=116),
    "generation_wipe": make_spec("generation_transition", "A hard cellular scanline replaces one generation field with another.", placement="world", orientation="positive_y_is_wipe_direction", mirror_x=False, relationship="release", rotate_safe=False, size=120),
    "corruption_seed": make_spec("corruption", "One anomalous magenta seed deterministically converts nearby cells while the lattice continues to tick.", loop=True, placement="target", attachment="follow_target", relationship="sustain", extra_anchor="target", size=116),
    "life_intake": make_spec("cellular_growth", "Scattered live cells are drawn in to one point: a charge begins.", placement="source", relationship="startup", extra_anchor="emitter", size=112),
    "life_build": make_spec("oscillator", "A Life oscillator in a membrane climbs a ladder of bigger patterns, blinker to pulsar, as a charge builds.", placement="source", attachment="follow_source", relationship="sustain", extra_anchor="emitter", size=120),
    "life_release": make_spec("glider", "A cellular membrane bursts forward and its cells scatter.", placement="source", orientation="positive_x_is_forward", mirror_x=True, relationship="release", extra_anchor="emitter", size=124),
}

ORIGINS = {name: (72.0, 72.0) for name, _, _ in ROWS}
ORIGINS["garden_growth"] = (72.0, 122.0)
ORIGINS["rule_front"] = (72.0, 24.0)


def render(out_dir: str | Path, **opts):
    del opts
    return publish_catalog(
        fx=FX,
        target_name=TARGET_NAME,
        display_name="Perfect Cellular Automaton Detached VFX",
        character_context_id="perfect_cellular_automaton",
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        origins=ORIGINS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
    )


def render_canonical(out_dir: str | Path, **opts):
    del opts
    return publish_canonical(
        target_name=TARGET_NAME,
        rows=ROWS,
        drawers=DRAWERS,
        specs=SPECS,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
    )
