"""Distinctive strike effects for the easter-egg cast.

These four characters used the same shared strike recipe with palette swaps,
which made them read as 'generic hit effect in four colours'.  Their gimmick is
that each is a recognizable persona, so the strike art should carry a motif as
well as a hue:

* director  -> calligraphic fountain-pen stroke with editorial red spatters
* officer   -> crisp baton / badge impact with shielded contact ring
* medic     -> clinical pulse streak with triage crosses and ECG beat
* performer -> theatrical ribbon slash with spotlight star and confetti

The motion contract remains the same as the common strike sheets: the swing is
already present on the first frame, it spends from the hand-end, follows
through, and clears by the final frame.  The sheets still live in SWING SPACE so
`slash_visuals.rs` can stretch them onto arbitrary hit volumes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Tuple

from PIL import Image

from ...authoring.rig import clamp
from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw
from ._strike_fx_common import (
    AXIS_Y,
    FRAME_SIZE,
    HALF,
    PATHS,
    REACH,
    ROWS,
    SUPER,
    Palette,
    _band,
    _bit_at,
    _bits,
    _inside_frame,
    _mix,
    _mote,
    _normal,
    _point,
    _rgba,
    _scaled,
    _smooth,
    _spend,
    _width,
    actor_metadata,
    sheet_files,
)


@dataclass(frozen=True)
class EffectSpec:
    display_name: str
    palette: Palette
    renderer: Callable
    particle: str = "dot"


def _poly(draw, pts, fill, outline=None, width=1):
    draw.polygon(_scaled(pts), fill=fill)
    if outline is not None and len(pts) > 1:
        cyc = list(pts) + [pts[0]]
        draw.line(_scaled(cyc), fill=outline, width=max(1, round(width * SUPER)))


def _line(draw, pts, fill, width=1.0):
    if len(pts) > 1:
        draw.line(_scaled(pts), fill=fill, width=max(1, round(width * SUPER)))


def _circle(draw, x, y, r, fill=None, outline=None, width=1.0):
    box = ((x - r) * SUPER, (y - r) * SUPER, (x + r) * SUPER, (y + r) * SUPER)
    if fill is not None:
        draw.ellipse(box, fill=fill)
    if outline is not None:
        draw.ellipse(box, outline=outline, width=max(1, round(width * SUPER)))


def _spark_star(draw, x, y, outer, inner, rays, fill, outline=None, turn=0.0):
    pts = []
    for k in range(rays * 2):
        a = turn + math.pi * k / rays
        r = outer if k % 2 == 0 else inner
        pts.append((x + math.cos(a) * r, y + math.sin(a) * r))
    _poly(draw, pts, fill, outline=outline)


def _editor_marks(draw, x, y, scale, pal: Palette, alpha: float):
    col = _rgba(pal.accent, alpha)
    pale = _rgba(_mix(pal.core, pal.accent, 0.4), alpha * 0.85)
    # A quick editorial loop and two ticks: an annotation rather than blood.
    _circle(draw, x, y, 4.2 * scale, outline=col, width=0.8)
    _line(draw, [(x - 5.3 * scale, y + 1.0 * scale), (x - 2.2 * scale, y + 4.1 * scale)], pale, 0.8)
    _line(draw, [(x + 2.8 * scale, y - 4.4 * scale), (x + 6.0 * scale, y - 6.4 * scale)], col, 0.8)


def _badge_shape(x, y, r):
    # Slightly shield-like 8-point badge.
    pts = []
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4
        rad = r * (1.0 if k % 2 == 0 else 0.52)
        pts.append((x + math.cos(a) * rad, y + math.sin(a) * rad))
    return pts


def _plus_shape(x, y, arm, stem):
    return [
        (x - stem, y - arm), (x + stem, y - arm), (x + stem, y - stem),
        (x + arm, y - stem), (x + arm, y + stem), (x + stem, y + stem),
        (x + stem, y + arm), (x - stem, y + arm), (x - stem, y + stem),
        (x - arm, y + stem), (x - arm, y - stem), (x - stem, y - stem),
    ]


def _confetti(draw, x, y, scale, pal: Palette, turn: float, alpha: float):
    specs = [
        (0.0, 5.0, 1.8, 0.9, pal.core),
        (1.8, 7.2, 1.9, 0.8, pal.body),
        (3.5, 5.8, 1.5, 0.8, pal.accent),
    ]
    for aoff, dist, rx, ry, col in specs:
        a = turn + aoff
        cx = x + math.cos(a) * dist * scale
        cy = y + math.sin(a) * dist * scale
        pts = [
            (cx - rx * scale, cy - ry * scale),
            (cx + rx * scale, cy - ry * scale),
            (cx + rx * scale, cy + ry * scale),
            (cx - rx * scale, cy + ry * scale),
        ]
        _poly(draw, pts, _rgba(col, alpha))


def _director(draw, path, pal: Palette, p: float, mote: str) -> None:
    start, thin = _spend(p)
    span = (start, 0.96)
    # Base calligraphic stroke.
    _poly(draw, _band(path, *span, thin * 0.94, 0.0), _rgba(pal.edge, 0.98))
    _poly(draw, _band(path, *span, thin * 0.82, 0.05), _rgba(_mix(pal.body, pal.edge, 0.25), 0.96))
    hot = 1.0 - _smooth(0.2, 0.9, p)
    if hot > 0.05:
        _poly(draw, _band(path, start + 0.03, 0.95, thin * 0.34 * (0.7 + 0.3 * hot), 0.12), _rgba(pal.core, 0.78))
    # Nib glint at the leading head.
    hx, hy = _point(path, 0.86)
    nx, ny = _normal(path, 0.86)
    nib = [
        (hx - nx * 6.0 - 4.2, hy - ny * 6.0),
        (hx + nx * 4.6, hy + ny * 4.6),
        (hx - nx * 1.0 + 5.4, hy - ny * 1.0),
        (hx - nx * 1.1, hy - ny * 1.1),
    ]
    _poly(draw, nib, _rgba(pal.core, 0.9), outline=_rgba(pal.body, 0.95), width=0.8)
    slit = [(hx - 0.8, hy - 1.4), (hx + 2.1, hy), (hx - 0.8, hy + 1.4)]
    _poly(draw, slit, _rgba(pal.edge, 0.85))
    # Paper-fibre guide lines behind the head.
    for off, alpha in ((1.10, 0.36), (1.38, 0.22)):
        trail = _band(path, max(start + 0.08, 0.2), 0.78, thin * 0.08 * off + 0.015, thin * 0.88 * off)
        _poly(draw, trail, _rgba(_mix(pal.body, pal.core, 0.7), alpha * (1.0 - 0.55 * p)))
    # Red editorial marks and spatters.
    if p > 0.05:
        fly = _smooth(0.0, 1.0, p)
        for j, bit in enumerate(_bits(path, 4, 31)):
            x, y, size, life = _bit_at(path, bit, fly)
            if not _inside_frame(x, y):
                continue
            sc = 0.6 + size * 0.55
            if j % 2 == 0:
                _editor_marks(draw, x, y, sc, pal, life)
            else:
                _circle(draw, x, y, 1.4 * sc, fill=_rgba(pal.accent, life), outline=_rgba(pal.core, life * 0.6), width=0.6)
                _line(draw, [(x - 2.2 * sc, y - 0.4 * sc), (x - 5.0 * sc, y + 0.9 * sc)], _rgba(pal.accent, life * 0.7), 0.6)


def _officer(draw, path, pal: Palette, p: float, mote: str) -> None:
    start, thin = _spend(p)
    streak = path
    # Baton-like lane with a cool core and shielded wake arcs.
    _poly(draw, _band(streak, start, 0.9, thin * 0.62, 0.0), _rgba(pal.edge, 0.95))
    _poly(draw, _band(streak, start + 0.01, 0.88, thin * 0.42, 0.0), _rgba(pal.body, 0.92))
    _poly(draw, _band(streak, start + 0.04, 0.84, thin * 0.18, 0.0), _rgba(pal.core, 0.92))
    for side in (-1.0, 1.0):
        line = []
        for i in range(20):
            t = max(start, 0.18) + (0.76 - max(start, 0.18)) * i / 19
            x, y = _point(path, t)
            nx, ny = _normal(path, t)
            off = side * (5.8 + 1.5 * (1.0 - p))
            line.append((x + nx * off, y + ny * off))
        _line(draw, line, _rgba(_mix(pal.body, pal.core, 0.45), 0.55 * (1.0 - 0.3 * p)), 0.8)
    # Badge impact and ring.
    bx, by = _point(path, 0.83)
    open_ = _smooth(0.0, 0.7, p)
    gone = 1.0 - _smooth(0.25, 1.0, p)
    if gone > 0.02:
        pts = _badge_shape(bx, by, 11.5 * (0.75 + 0.15 * gone))
        _poly(draw, pts, _rgba(pal.edge, 0.85 * gone))
        _poly(draw, _badge_shape(bx, by, 8.2 * (0.72 + 0.18 * gone)), _rgba(pal.body, 0.9 * gone))
        _spark_star(draw, bx, by, 4.6 * (0.6 + 0.4 * gone), 1.7 * (0.7 + 0.3 * gone), 4, _rgba(pal.core, gone), turn=0.3)
        ring_r = 7.0 + 11.5 * open_
        _circle(draw, bx, by, ring_r, outline=_rgba(_mix(pal.body, pal.core, 0.65), gone * 0.75), width=1.1)
    # Small badge chips.
    if p > 0.05:
        fly = _smooth(0.0, 1.0, p)
        for k, bit in enumerate(_bits(path, 5, 43)):
            x, y, size, life = _bit_at(path, bit, fly)
            if _inside_frame(x, y):
                if k % 2:
                    _mote(draw, "star", x, y, size * 1.25 * life, _rgba(pal.core), _rgba(pal.body))
                else:
                    _poly(draw, _badge_shape(x, y, max(0.9, size * 1.4 * life)), _rgba(pal.body, life), outline=_rgba(pal.edge, life), width=0.6)


def _medic(draw, path, pal: Palette, p: float, mote: str) -> None:
    start, thin = _spend(p)
    # Clean triage streak.
    _poly(draw, _band(path, start, 0.9, thin * 0.70, 0.0), _rgba(pal.edge, 0.94))
    _poly(draw, _band(path, start + 0.015, 0.88, thin * 0.52, 0.0), _rgba(pal.body, 0.92))
    _poly(draw, _band(path, start + 0.04, 0.84, thin * 0.2, 0.0), _rgba(pal.core, 0.94))
    # ECG pulse line threading the blow.
    t0 = max(start + 0.1, 0.16)
    t1 = 0.80
    if t1 > t0:
        anchors = []
        pattern = [0.0, 0.0, 0.16, -0.62, 0.96, -0.28, 0.0, 0.0]
        for i, amp in enumerate(pattern):
            t = t0 + (t1 - t0) * i / (len(pattern) - 1)
            x, y = _point(path, t)
            nx, ny = _normal(path, t)
            anchors.append((x + nx * amp * 4.2, y + ny * amp * 4.2))
        _line(draw, anchors, _rgba(pal.core, 0.95 * (1.0 - 0.2 * p)), 0.85)
        _line(draw, anchors, _rgba(_mix(pal.body, pal.core, 0.55), 0.45 * (1.0 - 0.2 * p)), 1.35)
    # Contact cross pulse.
    bx, by = _point(path, 0.82)
    open_ = _smooth(0.0, 0.65, p)
    gone = 1.0 - _smooth(0.22, 1.0, p)
    if gone > 0.03:
        outer = _plus_shape(bx, by, 8.6 * (0.72 + 0.22 * gone), 2.0 * (0.75 + 0.25 * gone))
        inner = _plus_shape(bx, by, 5.9 * (0.72 + 0.22 * gone), 1.5 * (0.75 + 0.25 * gone))
        _poly(draw, outer, _rgba(pal.edge, 0.82 * gone))
        _poly(draw, inner, _rgba(pal.body, 0.95 * gone))
        _circle(draw, bx, by, 6.4 + 10.0 * open_, outline=_rgba(pal.core, 0.72 * gone), width=1.0)
    if p > 0.03:
        fly = _smooth(0.0, 1.0, p)
        for k, bit in enumerate(_bits(path, 6, 59)):
            x, y, size, life = _bit_at(path, bit, fly)
            if not _inside_frame(x, y):
                continue
            if k % 2 == 0:
                _poly(draw, _plus_shape(x, y, max(0.8, size * 1.8 * life), max(0.4, size * 0.65 * life)), _rgba(pal.core, life), outline=_rgba(pal.body, life * 0.85), width=0.5)
            else:
                _circle(draw, x, y, max(0.8, size * 1.25 * life), fill=_rgba(pal.accent, life * 0.9))


def _performer(draw, path, pal: Palette, p: float, mote: str) -> None:
    start, thin = _spend(p)
    head = min(0.95, 0.52 + 0.44 * _smooth(0.0, 0.55, p))
    tail = max(start * 0.85, 0.08 + 0.55 * _smooth(0.18, 1.0, p))
    if head - tail < 0.06:
        return
    # Spotlight glow ribbon.
    _poly(draw, _band(path, tail, head, thin * 1.0, 0.0), _rgba(_mix(pal.edge, pal.body, 0.25), 0.48))
    _poly(draw, _band(path, tail + 0.02, head, thin * 0.76, 0.04), _rgba(pal.body, 0.96))
    _poly(draw, _band(path, tail + 0.12, head, thin * 0.28, 0.08), _rgba(pal.core, 0.9))
    # Secondary ribbon curl under the main one.
    curl = []
    for i in range(18):
        t = tail + (head - tail) * i / 17
        x, y = _point(path, t)
        nx, ny = _normal(path, t)
        k = math.sin(math.pi * i / 17)
        curl.append((x - nx * (4.0 + 3.0 * k), y - ny * (4.0 + 3.0 * k)))
    _line(draw, curl, _rgba(_mix(pal.accent, pal.body, 0.4), 0.7 * (1.0 - 0.35 * p)), 0.9)
    # Spotlight star at the head.
    hx, hy = _point(path, head)
    gone = 1.0 - _smooth(0.28, 1.0, p)
    _spark_star(draw, hx, hy, 7.2 * (0.6 + 0.4 * gone), 2.2 * (0.6 + 0.4 * gone), 4, _rgba(pal.core, 0.95 * gone), outline=_rgba(pal.accent, 0.8 * gone), turn=0.18)
    _circle(draw, hx, hy, 6.2 + 8.5 * _smooth(0.0, 0.8, p), outline=_rgba(_mix(pal.body, pal.core, 0.5), 0.36 * gone), width=0.9)
    # Confetti motes.
    if p > 0.05:
        fly = _smooth(0.0, 1.0, p)
        for k, bit in enumerate(_bits(path, 5, 71)):
            x, y, size, life = _bit_at(path, bit, fly)
            if _inside_frame(x, y):
                if k % 2 == 0:
                    _confetti(draw, x, y, 0.55 + size * 0.45, pal, k * 0.8 + p * 2.2, life)
                else:
                    _mote(draw, "star", x, y, size * 1.2 * life, _rgba(pal.core), _rgba(pal.accent))


SPECS: Dict[str, EffectSpec] = {
    "director": EffectSpec(
        display_name="Director Strike",
        palette=Palette(core=(255, 250, 234), body=(229, 196, 122), edge=(29, 24, 49), accent=(214, 58, 52)),
        renderer=_director,
    ),
    "officer": EffectSpec(
        display_name="Officer Strike",
        palette=Palette(core=(246, 251, 255), body=(186, 212, 244), edge=(40, 67, 118), accent=(234, 240, 248)),
        renderer=_officer,
    ),
    "medic": EffectSpec(
        display_name="Medic Strike",
        palette=Palette(core=(255, 251, 251), body=(255, 158, 170), edge=(164, 36, 62), accent=(255, 214, 220)),
        renderer=_medic,
    ),
    "performer": EffectSpec(
        display_name="Performer Strike",
        palette=Palette(core=(255, 248, 239), body=(247, 184, 136), edge=(138, 70, 58), accent=(255, 211, 168)),
        renderer=_performer,
    ),
}


def draw_frame(kind: str, animation: str, frame_idx: int, frame_count: int) -> Image.Image:
    spec = SPECS[kind]
    p = frame_idx / max(1, frame_count - 1)
    canvas = Image.new("RGBA", (FRAME_SIZE[0] * SUPER, FRAME_SIZE[1] * SUPER), (0, 0, 0, 0))
    if p < 1.0:
        spec.renderer(blending_draw(canvas), PATHS[animation], spec.palette, p, spec.particle)
    return canvas.resize(FRAME_SIZE, Image.Resampling.LANCZOS)


def _frame_meta(animation: str, frame_idx: int, frame_count: int) -> dict:
    return {
        "anchors": {
            "origin": {"x": 0.0, "y": AXIS_Y},
            "tip": {"x": REACH, "y": AXIS_Y},
        },
        "effect": {"kind": animation, "progress": round(frame_idx / max(1, frame_count - 1), 4)},
    }


def renderer(target: str, kind: str):
    spec = SPECS[kind]
    metadata = actor_metadata(target, spec.display_name)

    def render(out_dir: str | Path, **opts) -> List[Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=target,
            rows=ROWS,
            render_fn=lambda animation, i, n: draw_frame(kind, animation, i, n),
            out_dir=out_dir,
            frame_size=opts.get("frame_size") or FRAME_SIZE,
            frame_meta_fn=_frame_meta,
            auto_crop=False,
            actor_metadata=metadata,
        )
        return [
            outputs["canonical"],
            outputs["canonical_transparent"],
            outputs["spritesheet"],
            outputs["yaml"],
            outputs["ron"],
            outputs["actor"],
            outputs["preview"],
        ]

    return render, metadata


__all__ = [
    "FRAME_SIZE",
    "ROWS",
    "SPECS",
    "draw_frame",
    "renderer",
    "sheet_files",
]
