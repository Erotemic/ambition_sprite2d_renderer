"""What Quine, the house band of QED-TV, wears and plays.

The recipe of each member draws a body and its clothes
(``data/townsfolk/quine_*.chargen.yaml``). This module draws what the
generator has no word for, as rig parts in every view. Freddy, the singer, has a
drawing of his own (``quine_freddy.py``).

* Brian Maybe: a guitar made from a brick fireplace, stars on the waistcoat;
* Roger Tailor Series: a tape measure round the neck, pins in the waistcoat;
* John Beacon: a stage spotlight for a head (``HEADS``);
* Maclaurin, the drum technician: a roll of floor tape on the belt and a
  zero on the jumper.

Units are the figure's: centimetres, ``x`` to the body's left, ``y`` down,
``z`` forward.
"""

from __future__ import annotations

import math
from typing import Dict, List, Mapping, Sequence, Tuple

from ...chargen.drawkit import Ctx, Part, surface_line, surface_polyline, visible
from ...chargen.geometry import hull
from ...chargen.family import family_of
from ...chargen.svgout import FINE, light, shade, using
from ._band_instruments import GUITAR_BODY, Strap, _shape, _strap_line, _strung, _z, bass_parts, strap

Point = Tuple[float, float]
Vec3 = Tuple[float, float, float]

METAL_INK = "#2b333c"


def _circle(x: float, y: float, r: float, n: int = 18) -> List[Point]:
    return [(x + r * math.cos(t), y + r * math.sin(t)) for t in (i * math.tau / n for i in range(n))]


# ---- Brian Maybe -------------------------------------------------------------------------------------

BRICK, MORTAR = "#9c4a32", "#d8c3a4"


def draw_fireplace_guitar(ctx: Ctx, pt, s: Strap, k: float) -> None:
    """A guitar whose body is brickwork from a fireplace, with an oak neck."""
    _strung(ctx, pt, s, k, body=GUITAR_BODY, body_color=BRICK, neck_to=62.0, head_len=16.0, strings=6, scale_from=-14.0,
            guard="#5e2a1e")
    # The courses, clear of the guard, the strings and the edge.
    for b, a0, a1 in ((12.0, -14.0, -6.0), (8.6, -17.0, 4.0), (-8.6, -16.0, 9.0), (-12.0, -12.0, 1.0)):
        pt.line(_shape(ctx, s, [(a0, b), (a1, b)], k), MORTAR, 0.55 * k, smooth=False, fixed=True)
    for a, b0, b1 in ((-10.0, 8.6, 12.0), (-13.5, 5.6, 8.6), (-4.0, 8.6, 10.8), (-10.0, -12.0, -8.6), (-2.0, -12.0, -8.6), (5.0, -10.5, -8.6)):
        pt.line(_shape(ctx, s, [(a, b0), (a, b1)], k), MORTAR, 0.55 * k, smooth=False, fixed=True)


def fireplace_guitar(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """The fireplace guitar on its strap."""
    fig, k = ctx.fig, ctx.fig.k
    s: Strap = strap(fig, rise=28.0)
    pt = ctx.new()
    draw_fireplace_guitar(ctx, pt, s, k)
    _strap_line(ctx, pt, fig, s)
    return [Part("quine_guitar", "torso", _z(ctx), pt.els, "Fireplace guitar (on its strap)", opacity="prop.guitar", opacity_default=0)]


def _star(x: float, y: float, r: float) -> List[Point]:
    return [(x + (r if i % 2 == 0 else 0.36 * r) * math.sin(i * math.pi / 4), y - (r if i % 2 == 0 else 0.36 * r) * math.cos(i * math.pi / 4))
            for i in range(8)]


def star_chart(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """Stars on the waistcoat, joined as a constellation down each side."""
    fig, k = ctx.fig, ctx.fig.k
    shell = fig.torso.shell(2.0 * k)
    pt = ctx.new()
    T = fig.y_belt - fig.y_sh
    for sgn in (-1.0, 1.0):
        chart = [(sgn * a, fig.y_sh + f * T) for a, f in ((34, 0.34), (52, 0.46), (36, 0.6), (56, 0.74), (40, 0.88))]
        for a, b in zip(chart, chart[1:]):
            surface_polyline(ctx, pt, shell, [a, b], "#b9c6ea", FINE * 0.7)
        for i, (a, y) in enumerate(chart):
            if visible(ctx, a, 0.2):
                pt.flat([_star(*ctx.p(shell.point(a, y, 0.2)), (2.6 if i % 2 == 0 else 1.9) * k)], "#fbe9a6")
    return [Part("quine_star_chart", "torso", 34.2, pt.els, "Constellation on the waistcoat")] if pt.els else []


# ---- Roger Tailor Series -----------------------------------------------------------------------------


def tape_measure(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """A tailor's tape measure round the neck, both ends down the chest."""
    fig, k = ctx.fig, ctx.fig.k
    shell = fig.torso.shell(2.6 * k)
    pt = ctx.new()
    T = fig.y_belt - fig.y_sh
    for sgn, end in ((-1.0, 0.86), (1.0, 0.68)):
        path = [(sgn * (34.0 - 12.0 * min(1.0, i / 5.0)), fig.y_sh + (0.02 + (end - 0.02) * i / 14.0) * T) for i in range(15)]
        for run in surface_line(ctx, shell, path, out=0.3, thresh=0.08):
            pt.line(run, METAL_INK, 4.0 * k, smooth=False, fixed=True, cap="butt")
            pt.line(run, "#f5d547", 3.2 * k, smooth=False, fixed=True, cap="butt")
        for i, (a, y) in enumerate(path[1:-1]):
            tick = [(a - 4.0, y), (a + (4.0 if i % 3 == 0 else 0.0), y)]
            for run in surface_line(ctx, shell, tick, out=0.35, thresh=0.12):
                pt.line(run, "#4a3a12", 0.45 * k, smooth=False, fixed=True)
    return [Part("quine_tape_measure", "torso", 35.4, pt.els, "Tape measure")] if pt.els else []


def waistcoat_pins(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """A row of glass-headed pins on the right side of the waistcoat."""
    fig, k = ctx.fig, ctx.fig.k
    shell = fig.torso.shell(2.2 * k)
    pt = ctx.new()
    T = fig.y_belt - fig.y_sh
    for i, color in enumerate(("#e2493f", "#3f8fe2", "#f0f0ea", "#53b86a")):
        a, y = -48.0 - 3.0 * i, fig.y_sh + (0.38 + 0.07 * i) * T
        if not visible(ctx, a, 0.2):
            continue
        x0, y0 = ctx.p(shell.point(a, y, 0.3))
        pt.line([(x0, y0), (x0 + 3.0 * k, y0 + 2.0 * k)], "#d9dde4", 0.5 * k, smooth=False, fixed=True)
        pt.region([_circle(x0, y0, 1.05 * k, 10)], color, outline=FINE * 0.5)
    return [Part("quine_pins", "torso", 35.2, pt.els, "Glass-headed pins")] if pt.els else []


# ---- Maclaurin ---------------------------------------------------------------------------------------


def floor_tape(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """A roll of white floor tape that hangs from the belt at the right hip."""
    fig, k = ctx.fig, ctx.fig.k
    if not visible(ctx, -62.0, -0.1):
        return []
    x, y = ctx.p(fig.torso.point(-62.0, fig.y_belt, 3.5 * k))
    pt = ctx.new()
    pt.line([(x, y - 1.0 * k), (x, y + 5.0 * k)], "#2b2d33", 1.2 * k, smooth=False, fixed=True)
    pt.region([_circle(x, y + 9.0 * k, 5.4 * k)], "#f1efe6", outline=FINE * 0.8)
    pt.region([_circle(x, y + 9.0 * k, 2.7 * k)], "#8a6a45", outline=FINE * 0.6)
    pt.flat([_circle(x, y + 9.0 * k, 1.7 * k)], "#33291f")
    return [Part("quine_floor_tape", "pelvis", 37.0, pt.els, "Roll of floor tape")]


def jersey_zero(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """A large stitched zero on the chest of the jumper."""
    fig, k = ctx.fig, ctx.fig.k
    shell = fig.torso.shell(2.4 * k)
    yc = fig.y_sh + 0.56 * (fig.y_belt - fig.y_sh)
    ring = [(17.0 * math.sin(t), yc - 7.0 * k * math.cos(t)) for t in (i * math.tau / 28 for i in range(29))]
    pt = ctx.new()
    for run in surface_line(ctx, shell, ring, out=0.3, thresh=0.1):
        pt.line(run, "#f1efe6", 1.8 * k, smooth=False, fixed=True)
    return [Part("quine_jersey_zero", "torso", 35.0, pt.els, "Stitched zero")] if pt.els else []


# ---- John Beacon -------------------------------------------------------------------------------------

LAMP, LAMP_DARK, GLOW, HOT = "#3d4552", "#262c36", "#ffe48a", "#fffbe6"


def beacon_head(ctx: Ctx, parts: Sequence[Part], joints: Mapping[str, Point]) -> List[Part]:
    """The lamp in the ink of the body's family."""
    with using(family_of(ctx.fig.spec).style):
        return _beacon_head(ctx, parts, joints)


def _beacon_head(ctx: Ctx, parts: Sequence[Part], _joints: Mapping[str, Point]) -> List[Part]:
    """A theatre spotlight: a can on a yoke, a lens where a face would be, and
    four barn doors round it. The can lies along ``z``."""
    fig = ctx.fig
    hh, view = fig.hh, ctx.view
    yc, zc = fig.fy(0.46), fig.head.section(fig.fy(0.46)).cz
    r = 0.43 * hh
    z0, z1 = zc - 0.62 * hh, zc + 0.46 * hh

    def ring(z: float, rad: float, n: int = 28) -> List[Point]:
        return [ctx.p((rad * math.cos(t), yc + rad * math.sin(t), z)) for t in (i * math.tau / n for i in range(n))]

    def doors(pt, back: bool) -> None:
        size, spread = 0.36 * hh, 0.2 * hh
        for nx, ny in ((0.0, -1.0), (1.0, 0.0), (-1.0, 0.0), (0.0, 1.0)):
            tx, ty = -ny, nx
            quad = []
            for along, out in ((-0.62, 0.0), (0.62, 0.0), (0.84, 1.0), (-0.84, 1.0)):
                rad = r * 0.98 + spread * out
                quad.append(ctx.p((nx * rad + tx * along * r, yc + ny * rad + ty * along * r, z1 + size * out)))
            # A door on the far side shows its lit face, a near one its back.
            lit = 0.9 * view.c > nx * view.s
            pt.region([quad], shade(GLOW, 0.32) if lit and not back else LAMP_DARK, outline=FINE)

    pt = ctx.new()
    # The yoke: from the neck up each side to the pivots.
    neck = (0.0, fig.fy(1.12), zc)
    for sgn in (-1.0, 1.0):
        arm = [ctx.p(neck), ctx.p((sgn * 1.16 * r, fig.fy(0.98), zc)), ctx.p((sgn * 1.16 * r, yc, zc))]
        pt.line(arm, METAL_INK, 0.13 * hh, smooth=False, fixed=True)
        pt.line(arm, "#7d8796", 0.085 * hh, smooth=False, fixed=True)
    front = view.c > 0.05
    if not front:
        doors(pt, back=True)
    can = hull([*ring(z0, 0.8 * r), *ring(z0 + 0.2 * hh, r), *ring(z1, r)])
    pt.region([can], LAMP)
    for i in range(4):
        z = z0 + (0.26 + 0.1 * i) * hh
        fin = ring(z, r * 1.0)
        half = [p for p, t in zip(fin, range(28)) if (view.c >= 0.0) == (p[0] <= ctx.p((0.0, yc, z))[0])] if abs(view.c) < 0.97 else []
        if len(half) > 2:
            pt.line(sorted(half, key=lambda q: q[1]), LAMP_DARK, 0.03 * hh, fixed=True)
    top = ctx.p((0.0, yc - 0.8 * r, zc))
    pt.flat([_circle(top[0], top[1] + 0.02 * hh, 0.05 * hh, 10)], light(LAMP, 0.45))
    if front:
        doors(pt, back=False)
        pt.region([ring(z1, r)], LAMP_DARK, outline=FINE)
        pt.region([ring(z1, 0.86 * r)], GLOW, outline=FINE * 0.7)
        pt.flat([ring(z1, 0.62 * r)], "#fff2b8")
        pt.flat([ring(z1, 0.36 * r)], HOT)
        for f in (0.62, 0.36):
            pt.line([*ring(z1, f * r), ring(z1, f * r)[0]], shade(GLOW, 0.18), 0.018 * hh, fixed=True)
    elif view.c < -0.05:
        pt.region([ring(z0, 0.8 * r)], shade(LAMP, 0.12), outline=FINE)
        pt.region([ring(z0, 0.22 * r)], "#c23b32", outline=FINE * 0.7)
    out = [*parts, Part("head", "head", 50.0, pt.els, "Spotlight head")]
    if view.c >= -0.05:
        halo = ctx.new()
        if front:
            for rad, op in ((1.9, 0.10), (1.45, 0.14)):
                halo.flat([ring(z1, rad * r)], GLOW, opacity=op)
        else:
            # From the side the lens is an edge, with its light between the doors.
            mouth = [ctx.p((0.0, yc + sgn * 0.86 * r, z1)) for sgn in (-1.0, 1.0)]
            far = [ctx.p((0.0, yc + sgn * 1.12 * r, z1 + 0.42 * hh)) for sgn in (1.0, -1.0)]
            halo.flat([[*mouth, *far]], GLOW, opacity=0.55)
            halo.line(mouth, HOT, 0.05 * hh, fixed=True)
        out.append(Part("beacon_halo", "head", 73.0, halo.els, "Light from the lens"))
    return out


BEACON_BASS = "#e6dcc0"


def beacon_bass(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """A pale bass with a dark guard."""
    return bass_parts(ctx, BEACON_BASS)


#: Gear names, for ``game.gear``.
GEAR = {
    "fireplace_guitar": fireplace_guitar, "star_chart": star_chart, "tape_measure": tape_measure,
    "waistcoat_pins": waistcoat_pins, "floor_tape": floor_tape, "jersey_zero": jersey_zero, "beacon_bass": beacon_bass,
}
#: Head names, for ``game.head``.
HEADS = {"spotlight": beacon_head}

__all__ = ["GEAR", "HEADS"]
