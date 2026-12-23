"""What two guests of Hylbert's Hotel have that the generator has no word for
(``docs/planning/game/hylberts-hotel.md``, the rooms with a number to know).

* the hitchhiker of room 42: a bath towel over one shoulder;
* Prince Vegetal of room 9001: hair like a black flame with a widow's peak, and
  a breastplate with gold shoulders. His aura is an ignition look of the game
  (``ignition_looks.ron``), not art.

Units are the figure's: centimetres, ``x`` to the body's left, ``y`` down,
``z`` forward.
"""

from __future__ import annotations

import math
from typing import Dict, List

from ...chargen.drawkit import SIDES, Ctx, Part, shaded_region, surface_line, surface_polyline, tube3
from ...chargen.garment import outer_shell
from ...chargen.geometry import lerp, smoothstep, wrap180
from ...chargen.limbs import arm_profile
from ...chargen.svgout import FINE, light, shade
from ._fantasy_gear import forged_cuirass

TOWEL, STRIPE, INK = "#f3efe2", "#3f8fc4", "#2b2a33"
GOLD, HAIR = "#e0a92e", "#1b181f"


def shoulder_towel(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """A towel over the left shoulder, long at the front and at the back."""
    fig, k = ctx.fig, ctx.fig.k
    shell = outer_shell(ctx).shell(1.6 * k)
    T = fig.y_belt - fig.y_sh
    pt = ctx.new()
    for angle, end in ((38.0, 1.12), (142.0, 0.95)):
        path = [(angle, fig.y_sh + (0.02 + (end - 0.02) * i / 14) * T) for i in range(15)]
        for run in surface_line(ctx, shell, path, out=0.4, thresh=0.02):
            pt.line(run, INK, 19.0 * k, smooth=False, fixed=True, cap="butt")
            pt.line(run, TOWEL, 16.2 * k, smooth=False, fixed=True, cap="butt")
        for f in (end - 0.08, end - 0.14):
            y = fig.y_sh + f * T
            surface_polyline(ctx, pt, shell, [(angle + a, y) for a in range(-26, 27, 4)], STRIPE, FINE * 3.4)
    return [Part("hotel_towel", "torso", 36.0, pt.els, "Bath towel over the shoulder")] if pt.els else []


def royal_armor(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """A pale breastplate, gold over the stomach, with wide gold shoulders."""
    fig = ctx.fig
    parts = forged_cuirass(ctx, zmap)
    shell = outer_shell(ctx).shell(0.95 * fig.k)
    top, hem = fig.y_sh + 0.56 * fig.T, fig.y_belt - 0.035 * fig.T
    pt = ctx.new()
    shaded_region(ctx, pt, shell, top, hem, GOLD, lambda a, y: min((46.0 - min(abs(wrap180(a)), 180.0 - abs(wrap180(a)))) / 60.0, (y - top) / fig.T, (hem - y) / fig.T), lit=True, shade_frac=0.2)
    for center in (0.0, 180.0):
        for f in (0.36, 0.68):
            surface_polyline(ctx, pt, shell, [(center + a, lerp(top, hem, f)) for a in range(-40, 41, 5)], shade(GOLD, 0.4), FINE)
    parts.append(Part("royal_stomach_plate", "torso", 33.5, pt.els, "Gold stomach plates"))
    for depth, side, _ in SIDES:
        arm = arm_profile(fig, side, True)
        if arm is None:
            continue
        pt = ctx.new()
        for grow, span, color in ((3.4, (0.0, 0.36), GOLD), (4.4, (0.0, 0.2), light(GOLD, 0.22))):
            plate = arm.shell(grow * fig.k, (grow + 1.2) * fig.k)
            tube3(ctx, pt, arm.a, arm.b, plate.r0, plate.r1, color, profile=plate, span=span, round_b=False)
        bone = f"{depth}_arm_u"
        parts.append(Part(f"{depth}_royal_shoulder", bone, zmap[bone] + 0.55, pt.els, f"{side.title()} gold shoulder"))
    return parts


def flame_hair(ctx: Ctx, _zmap: Dict[str, float]) -> List[Part]:
    """Hair that stands up like a flame, from a hairline with a deep peak."""
    fig, view = ctx.fig, ctx.view
    hh = fig.hh
    cap = fig.skull.shell(0.035 * hh)

    def hairline(a: float) -> float:
        a = abs(wrap180(a))
        for (a0, f0), (a1, f1) in zip(LINE, LINE[1:]):
            if a <= a1:
                return fig.fy(lerp(f0, f1, smoothstep(a0, a1, a)))
        return fig.fy(LINE[-1][1])

    LINE = ((0.0, 0.32), (22.0, 0.13), (52.0, 0.17), (78.0, 0.44), (102.0, 0.5), (140.0, 0.8), (180.0, 0.86))
    spikes = []
    # (angle round the head, height on the skull, length, lean back), in head heights.
    for a, f, length, back, width in (
            (0, 0.05, 0.92, 0.10, 0.20), (28, 0.05, 0.98, 0.14, 0.20), (-28, 0.05, 0.98, 0.14, 0.20), (62, 0.10, 0.90, 0.22, 0.20),
            (-62, 0.10, 0.90, 0.22, 0.20), (100, 0.16, 0.74, 0.32, 0.20), (-100, 0.16, 0.74, 0.32, 0.20), (145, 0.18, 0.66, 0.42, 0.21),
            (-145, 0.18, 0.66, 0.42, 0.21), (180, 0.14, 0.86, 0.36, 0.21), (180, 0.40, 0.42, 0.46, 0.17)):
        x, y, z = cap.point(a, fig.fy(max(0.03, f)), 0.0)
        side = math.sin(math.radians(a))
        tip = ctx.p((0.62 * x + 0.10 * hh * side, y - length * hh, z - back * hh))
        w = width * hh
        # The base is a disc on the skull, seen from this view.
        bx, by = ctx.p((x, y, z))
        spikes.append((view.facing(a), [(bx - w, by + 0.10 * hh), (bx - 0.92 * w, by - 0.16 * hh), (lerp(bx, tip[0], 0.62) - 0.42 * w, lerp(by, tip[1], 0.62)),
                                        tip, (lerp(bx, tip[0], 0.55) + 0.5 * w, lerp(by, tip[1], 0.55)), (bx + 0.92 * w, by - 0.12 * hh), (bx + w, by + 0.10 * hh)]))
    out = []
    for name, z, group in (("behind", 49.0, [s for s in spikes if s[0] < 0.0]), ("front", 58.0, [s for s in spikes if s[0] >= 0.0])):
        pt = ctx.new()
        for _face, poly in group:
            pt.region([poly], HAIR)
        if name == "front":
            shaded_region(ctx, pt, cap, cap.top, fig.fy(0.9), HAIR, lambda a, y: (hairline(a) - y) / hh, shade_frac=0.1)
        for _face, poly in group:
            cx, cy = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
            pt.flat([[(lerp(cx, px, 0.93), lerp(cy, py, 0.93)) for px, py in poly]], HAIR if name == "front" else shade(HAIR, 0.2))
            pt.line([(lerp(poly[1][0], poly[5][0], 0.4), poly[1][1]), (lerp(poly[2][0], poly[4][0], 0.45), poly[2][1])], light(HAIR, 0.32), 0.022 * hh, fixed=True)
        if pt.els:
            out.append(Part(f"royal_hair_{name}", "head", z, pt.els, f"Hair like a flame ({name})"))
    return out


#: Gear names, for ``game.gear``.
GEAR = {"shoulder_towel": shoulder_towel, "royal_armor": royal_armor, "flame_hair": flame_hair}

__all__ = ["GEAR"]
