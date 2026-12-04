"""Breakable glassware props with independently published fracture art.

These props publish an intact idle frame and glass shards in the same local
canvas. The engine decides motion, collisions, particles, and sound.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from functools import partial

from ...core.draw import rgba
from ...core.curves import bezier_path, catmull_rom
from ..characters import _art_cast_kit as K
from ...authoring.fracture_art import partitioned_recipe

INK = rgba('#243445')


def _with_alpha(color: str, alpha: float):
    r, g, b, _ = rgba(color)
    return (r, g, b, max(0, min(255, int(round(alpha * 255)))))


@dataclass(frozen=True)
class GlassSpec:
    size: tuple[int, int]
    profile: tuple[tuple[float, float], ...]
    tint: str
    shadow: str
    edge: str
    kind: str = 'bottle'
    neck: float = 0.38
    lip: float = 0.26
    cork: bool = False
    stopper: bool = False
    stem: bool = False
    label: bool = False
    bubbles: bool = False


def _radius(profile, t):
    for i, ((a, r), (b, q)) in enumerate(zip(profile, profile[1:])):
        if t <= b:
            u = max(0.0, (t - a) / (b - a))
            value = catmull_rom(
                profile[max(0, i - 1)][1],
                r,
                q,
                profile[min(len(profile) - 1, i + 2)][1],
                u,
            )
            return max(min(r, q), min(max(r, q), value))
    return profile[-1][1]


def draw_glass(spec: GlassSpec):
    w, h = spec.size
    f = K.Frame(spec.size)
    cx = w / 2
    top = 12.0
    foot = h - 5.0
    base, shadow, edge = rgba(spec.tint), rgba(spec.shadow), rgba(spec.edge)
    H = foot - top
    side_margin = 10.0 if not spec.stem else 14.0
    R = (w - side_margin) / 2.0

    def xy(t, u):
        return cx + R * _radius(spec.profile, t) * u, top + H * t

    ts = sorted({*(t for t, _ in spec.profile), *(i / 80 for i in range(81))})
    body = [xy(t, 1.0) for t in ts] + [xy(t, -1.0) for t in reversed(ts)]
    body_fill = _with_alpha(spec.tint, 0.26 if spec.kind != 'jar' else 0.23)
    f.poly(body, body_fill)

    # Denser lower body tint to sell the thickness of the glass.
    def region(t0, t1, lo, hi, color):
        dense = sorted({t0, t1, *(t for t, _ in spec.profile if t0 < t < t1), *(t0 + (t1 - t0) * i / 24 for i in range(1, 24))})
        f.poly([xy(t, lo(t) if callable(lo) else lo) for t in dense] + [xy(t, hi(t) if callable(hi) else hi) for t in reversed(dense)], color, body=False)

    region(0.08, 0.98, lambda t: 0.25 + 0.08 * math.sin(t * math.pi), 0.98, _with_alpha(spec.shadow, 0.18))
    region(0.14, 0.92, -0.87, lambda t: -0.62 + 0.03 * math.sin(2 * math.pi * t), _with_alpha(spec.edge, 0.14))
    region(0.10, 0.90, -0.66, -0.38, _with_alpha('#ffffff', 0.18))

    # Interior cavity for open vessels.
    rim = R * spec.profile[0][1]
    ry = max(2.2, min(5.0, rim * 0.18))
    if not spec.cork:
        f.ellipse(cx, top + 0.2, max(1.0, rim - 2.0), max(1.0, ry - 0.7), _with_alpha('#0f1822', 0.24), body=False)
        f.ellipse(cx, top - 0.4, max(1.0, rim - 3.1), max(1.0, ry - 1.55), (0, 0, 0, 0), body=False)

    # Crisp contour lines for front edge and rim.
    side_right = [xy(t, 1.0) for t in ts]
    side_left = [xy(t, -1.0) for t in ts]
    f.ink(side_right, 1.15, edge)
    f.ink(side_left, 1.0, _with_alpha(spec.edge, 0.86))
    f.ellipse(cx, top, rim + 0.9, ry + 0.9, _with_alpha(spec.edge, 0.22), body=False)
    f.ink([(cx - rim * 0.86, top - 0.5), (cx - rim * 0.5, top - ry * 0.82), (cx, top - ry)], 1.15, _with_alpha('#ffffff', 0.85))
    f.ink([(cx, top - ry), (cx + rim * 0.52, top - ry * 0.6), (cx + rim * 0.90, top - 0.15)], 1.15, _with_alpha(spec.edge, 0.75))

    # Base ellipse / foot.
    br = R * spec.profile[-1][1]
    f.ink([(cx - br * 0.82, foot - 1.5), (cx + br * 0.82, foot - 1.5)], 1.1, _with_alpha(spec.edge, 0.92))
    if spec.kind == 'jar':
        f.ink([(cx - br * 0.7, foot - 3.1), (cx + br * 0.7, foot - 3.1)], 0.9, _with_alpha('#ffffff', 0.52))

    if spec.cork:
        cork_w = rim * 0.72
        f.poly([(cx - cork_w * 0.54, top - 1.0), (cx + cork_w * 0.54, top - 1.0), (cx + cork_w * 0.42, top - 7.2), (cx - cork_w * 0.42, top - 7.2)], rgba('#8c6843'))
        f.ink([(cx - cork_w * 0.42, top - 5.8), (cx + cork_w * 0.42, top - 5.8)], 0.9, rgba('#b9966e'))
    if spec.stopper:
        f.ellipse(cx, top - 4.2, rim * 0.4, 3.6, _with_alpha('#ccecff', 0.42), body=False)
        f.ellipse(cx, top - 7.1, rim * 0.24, 2.6, _with_alpha('#dff7ff', 0.34), body=False)
        f.ink([(cx - rim * 0.2, top - 4.2), (cx, top - 6.8), (cx + rim * 0.2, top - 4.2)], 0.9, _with_alpha('#ffffff', 0.65))

    if spec.stem:
        bowl_bottom = top + H * 0.46
        stem_top = bowl_bottom + 0.5
        stem_bottom = foot - 11.0
        # Hollow bowl highlight.
        f.ellipse(cx, top + 22.0, rim * 0.64, 4.2, _with_alpha('#0f1822', 0.19), body=False)
        # Stem and foot plate.
        f.limb([(cx, stem_top), (cx, stem_bottom)], 4.0, _with_alpha(spec.edge, 0.20), body=False)
        f.ink([(cx, stem_top), (cx, stem_bottom)], 1.1, _with_alpha('#ffffff', 0.68))
        f.ellipse(cx, foot - 3.6, rim * 0.72, 3.6, _with_alpha(spec.edge, 0.18), body=False)
        f.ink([(cx - rim * 0.62, foot - 3.5), (cx + rim * 0.62, foot - 3.5)], 1.0, _with_alpha(spec.edge, 0.90))

    if spec.label:
        y0 = top + H * 0.46
        y1 = top + H * 0.69
        x0 = cx - R * 0.36
        x1 = cx + R * 0.36
        label_fill = _with_alpha('#f2e7cf', 0.78 if spec.kind == 'bottle' else 0.7)
        f.poly([(x0, y0), (x1, y0), (x1 - 2.0, y1), (x0 + 2.0, y1)], label_fill, body=False)
        f.ink([(x0 + 4.0, y0 + 5.0), (x1 - 4.0, y0 + 5.0)], 0.85, _with_alpha('#8f7054', 0.82))
        f.ink([(x0 + 6.0, y0 + 9.0), (x1 - 7.0, y0 + 9.0)], 0.85, _with_alpha('#8f7054', 0.64))

    if spec.bubbles:
        for xoff, yoff, r in ((-5.0, 0.64, 1.0), (3.0, 0.56, 0.8), (8.0, 0.49, 0.65), (-2.0, 0.41, 0.75)):
            x, y = cx + xoff, top + H * yoff
            f.ellipse(x, y, r + 0.45, r + 0.45, _with_alpha('#ffffff', 0.10), body=False)
            f.dot(x, y, r, _with_alpha('#ffffff', 0.42))

    # Extra shape-specific details.
    if spec.kind == 'flask':
        x_left, y_mid = xy(0.57, -0.5)
        x_right, _ = xy(0.57, 0.5)
        f.ink([(x_left, y_mid), (x_right, y_mid)], 0.9, _with_alpha('#ffffff', 0.4))
    if spec.kind == 'beaker':
        for mark in (0.24, 0.38, 0.52, 0.66):
            x0, y = xy(mark, 0.16)
            x1, _ = xy(mark, 0.55)
            f.ink([(x0, y), (x1, y)], 0.9, _with_alpha(spec.edge, 0.58))
    return f.finish(outline=INK, width=1.1)


SPECS = {
    'glass_green_bottle': GlassSpec(
        (54, 94), ((0, 0.26), (0.08, 0.28), (0.18, 0.22), (0.34, 0.28), (0.54, 0.50), (0.72, 0.66), (0.88, 0.56), (1.0, 0.45)),
        '#75bf8c', '#3d7d63', '#d2fff0', kind='bottle', cork=True, label=True),
    'glass_amber_apothecary': GlassSpec(
        (62, 92), ((0, 0.30), (0.06, 0.31), (0.16, 0.23), (0.32, 0.27), (0.50, 0.59), (0.70, 0.74), (0.86, 0.67), (1.0, 0.52)),
        '#c48c44', '#8b5924', '#ffe1ab', kind='bottle', stopper=True, label=True),
    'glass_preserve_jar': GlassSpec(
        (64, 72), ((0, 0.60), (0.06, 0.60), (0.16, 0.52), (0.30, 0.54), (0.58, 0.59), (0.82, 0.61), (0.94, 0.59), (1.0, 0.57)),
        '#b8e3f1', '#73a3bf', '#ffffff', kind='jar', label=True),
    'glass_round_flask': GlassSpec(
        (66, 86), ((0, 0.20), (0.10, 0.20), (0.18, 0.14), (0.30, 0.18), (0.44, 0.47), (0.60, 0.78), (0.76, 0.92), (0.90, 0.82), (1.0, 0.54)),
        '#9bcfe8', '#5686a3', '#f7ffff', kind='flask', stopper=True, bubbles=True),
    'glass_tall_beaker': GlassSpec(
        (58, 82), ((0, 0.52), (0.06, 0.53), (0.14, 0.50), (0.32, 0.51), (0.64, 0.53), (0.88, 0.55), (1.0, 0.57)),
        '#d7eef8', '#8bb7cb', '#ffffff', kind='beaker'),
    'glass_goblet': GlassSpec(
        (60, 88), ((0, 0.62), (0.10, 0.61), (0.20, 0.54), (0.30, 0.42), (0.40, 0.30), (0.46, 0.16), (0.62, 0.12), (0.84, 0.13), (1.0, 0.47)),
        '#c6e9f1', '#7aa9b8', '#ffffff', kind='goblet', stem=True),
    'glass_longneck_vial': GlassSpec(
        (40, 86), ((0, 0.22), (0.08, 0.22), (0.18, 0.16), (0.32, 0.16), (0.46, 0.28), (0.66, 0.42), (0.84, 0.35), (1.0, 0.29)),
        '#bfe8ff', '#6d9ebc', '#ffffff', kind='bottle', cork=True),
    'glass_wine_bottle': GlassSpec(
        (48, 104), ((0, 0.24), (0.08, 0.26), (0.16, 0.18), (0.34, 0.18), (0.52, 0.37), (0.70, 0.49), (0.86, 0.43), (1.0, 0.36)),
        '#78998a', '#486052', '#effff8', kind='bottle', cork=True, label=True),
}

SOURCES = {name: (spec.size, partial(draw_glass, spec), spec.edge) for name, spec in SPECS.items()}
FRAGMENT_COUNTS = {
    'glass_green_bottle': 7,
    'glass_amber_apothecary': 8,
    'glass_preserve_jar': 8,
    'glass_round_flask': 9,
    'glass_tall_beaker': 8,
    'glass_goblet': 9,
    'glass_longneck_vial': 6,
    'glass_wine_bottle': 7,
}
TARGETS = {
    name: partitioned_recipe(name, size, paint, edge, seed=1101 + i, count=FRAGMENT_COUNTS[name])
    for i, (name, (size, paint, edge)) in enumerate(SOURCES.items())
}
