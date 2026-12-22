"""What makes Clause Clause, on the character generator's body, after Jon's
concept art: a cream mask with two almond eyes, a crown of broad petal fins,
a high collar, a half-cape with his starburst on the near shoulder, a long
coat open at the front, and plates on a violet chassis.

Two details are his own. The clasp of the collar is a section sign, for a
clause. And the cape has a crack across it that is mended in gold: he was
broken there once, and he does not hide the repair.

Units and axes are those of ``_band_agents_gear.py``.
"""

from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

from ...chargen.drawkit import Ctx, Part
from ...chargen.geometry import Loft, RingKey, ellipse3, lerp, loft_region, norm3, smoothstep, wrap180
from ...chargen.mantle import BODY_PART, FEATURE
from ...chargen.svgout import FINE, light, mix, shade
from ._band_agents_gear import _arc, _circle, _eye_shape, _pill, CLAUSE as LOOK, eye_parts

Point = Tuple[float, float]

INK = "#1c1624"
CHASSIS = "#4b4062"
CHASSIS_DARK = "#33293f"
PETAL = "#f08a2c"
PETAL_LIGHT = "#ffab4d"
PETAL_DARK = "#a84a1c"
MEND = "#e9b23c"

#: The petals: how many, their length and width as parts of the head's height.
PETALS = 8
PETAL_LEN = 0.98
PETAL_WIDTH = 0.38


def _forward(ctx: Ctx) -> float:
    """How far across the screen the body's front points: 1 in a side view."""
    return ctx.p((0.0, 0.0, 1.0))[0] - ctx.p((0.0, 0.0, 0.0))[0]


# ---- the head -------------------------------------------------------------------------------------------


def mask_parts(ctx: Ctx) -> List[Part]:
    """The mask: wide at the brow, drawn to a point at the chin."""
    fig = ctx.fig
    if ctx.view.c < -0.55:
        return []
    loft = fig.head.shell(3.3, bumps=False)  # clear of the nose under it

    def m(alpha: float, y: float) -> float:
        f = (y - fig.crown) / fig.hh
        width = 70.0 - 42.0 * smoothstep(0.6, 1.02, f)
        return 1.0 - ((abs(wrap180(alpha)) / width) ** 2.6 + abs((f - 0.57) / 0.47) ** 3.0)

    top, bottom = fig.fy(0.08), min(loft.bottom, fig.fy(1.04))
    polys = loft_region(ctx.view, loft, top, bottom, m, step=0.35)
    if not polys:
        return []
    pt = ctx.new()
    pt.region(polys, LOOK.visor)
    # A shade down the far cheek.
    side = 1.0
    pt.flat(loft_region(ctx.view, loft, top, bottom, lambda a, y: min(m(a, y), (side * wrap180(a) - 34.0) / 30.0), step=0.35), shade(LOOK.visor, 0.14))
    return [Part("clause_mask", "head", 55.4, pt.els, "Mask")]


def eye_shape(face: str, side: float) -> List[Point]:
    """An almond on end, its top leaning out. The strong faces keep the
    agents' shared shapes."""
    if face in ("neutral", "determined", "angry") or face.startswith("look_"):
        n, w, h = 10, 0.52, 0.66
        half = [(w * math.sin(math.pi * i / n) ** 0.85, -h + 2 * h * i / n) for i in range(n + 1)]
        pts = half + [(-x, y) for x, y in reversed(half[1:-1])]
        lid = {"determined": -0.14, "angry": -0.1}.get(face)
        if lid is not None:
            slope = 0.5 if face == "angry" else 0.0
            pts = [(x, max(y, lid - slope * side * x)) for x, y in pts]
        return [(x - side * 0.22 * y, y) for x, y in pts]
    if face == "surprised":
        return _pill(0.42, 0.9)
    return _eye_shape(face, side)


def ear_parts(ctx: Ctx) -> List[Part]:
    """A round violet earpiece over each ear, and the band over the brow
    that joins them."""
    fig = ctx.fig
    hh = fig.hh
    pt = ctx.new()
    for sgn in (-1.0, 1.0):
        a = sgn * 94.0
        if ctx.view.facing(a) < 0.05:
            continue
        c = fig.skull.point(a, fig.fy(0.56), 0.06 * hh)
        n = (math.sin(math.radians(a)), 0.0, math.cos(math.radians(a)))
        u = norm3((n[2], 0.0, -n[0]))
        ring = lambda r: [ctx.p(q) for q in ellipse3(c, u, (0.0, 1.0, 0.0), r * hh, r * hh, 20)]
        pt.region([ring(0.17)], CHASSIS)
        pt.flat([ring(0.115)], light(CHASSIS, 0.22))
        pt.flat([ring(0.09)], shade(CHASSIS, 0.18))
    return [Part("clause_ears", "head", 55.9, pt.els, "Earpieces")] if pt.els else []


def petal_parts(ctx: Ctx) -> List[Part]:
    """The crown of petals. It is a fan that turns to the camera, as the
    concept art draws it: round the head from the front and the back, and
    swept back from the brow to the nape from the side."""
    fig = ctx.fig
    hh = fig.hh
    fwd = _forward(ctx)
    cx, cy = ctx.p((0.0, fig.fy(0.5), -0.1 * hh))
    turn = min(1.0, abs(fwd))
    middle = -math.copysign(46.0 * turn, fwd) if turn > 0.05 else 0.0
    spread = lerp(104.0, 66.0, turn)
    back = ctx.view.c < -0.25
    r0 = (0.12 if back else 0.3) * hh
    lean = -math.copysign(1.0, fwd) if turn > 0.05 else 0.0
    pt = ctx.new()
    order = sorted(range(PETALS), key=lambda i: -abs(i - (PETALS - 1) / 2) if turn < 0.2 else lean * -i)
    for i in order:
        t = -1.0 + 2.0 * i / (PETALS - 1)
        base = middle + spread * t
        curl = (lean if lean else t) * 20.0
        rear = t * lean if lean else abs(t) * 0.9
        length = PETAL_LEN * hh * (1.0 - 0.2 * max(0.0, rear) ** 2 - 0.12 * max(0.0, -rear) ** 2)

        def at(s: float, w: float) -> Point:
            a = math.radians(base + curl * s ** 1.6)
            r = r0 + length * s
            return (cx + r * math.sin(a) + w * math.cos(a), cy - r * math.cos(a) + w * math.sin(a))

        def half(s: float) -> float:
            swell = math.sin(math.pi * min(1.0, 0.16 + 0.84 * s) ** 1.05)
            return 0.5 * PETAL_WIDTH * hh * max(0.0, swell) ** 0.75

        steps = [j / 12 for j in range(13)]
        pos, neg = [at(s, half(s)) for s in steps], [at(s, -half(s)) for s in steps]
        color = mix(PETAL, PETAL_DARK, 0.75) if rear > 0.8 else PETAL
        pt.region([pos + neg[::-1]], color)
        # The trailing half is in shade, and a light runs along the other edge.
        low, high = (pos, neg) if (lean or math.copysign(1.0, t)) > 0 else (neg, pos)
        spine = [at(s, 0.0) for s in steps]
        pt.flat([low + spine[::-1]], shade(color, 0.2))
        edge = [(lerp(a[0], b[0], 0.3), lerp(a[1], b[1], 0.3)) for a, b in zip(high, spine)]
        pt.flat([high[3:11] + edge[3:11][::-1]], light(color, 0.3))
    return [Part("clause_petals", "head", 57.0 if back else 1.5, pt.els, "Crown of Petals")]


# ---- the cloth ------------------------------------------------------------------------------------------


def _ring(y: float, rx: float, front: float, back: float) -> RingKey:
    return RingKey(y, rx, front, back, 0.0, 0.0, 2.1)


def _cape_loft(fig, drop: float = 1.0) -> Loft:
    k = fig.k
    sh = abs(fig.joints["right_shoulder"][0])
    neck = fig.neck.section(fig.y_nb)
    top, hem = fig.y_nb - 1.0 * k, lerp(fig.y_sh, fig.y_belt, drop)
    keys = []
    for u, rx, f, b in ((0.0, neck.rx + 2.0 * k, neck.rzf + 2.0 * k, neck.rzb + 2.0 * k), (0.14, sh * 0.82, 9.5 * k, 10.0 * k),
                        (0.3, sh + 6.0 * k, 12.5 * k, 13.0 * k), (0.62, sh + 10.0 * k, 15.5 * k, 16.0 * k), (1.0, sh + 13.0 * k, 18.0 * k, 20.0 * k)):
        keys.append(_ring(lerp(top, hem, u), rx, f, b))
    return Loft(keys)


def _on(ctx: Ctx, loft: Loft, a0: float, y0: float, du: float, dv: float) -> Point:
    """A point ``du`` cm round and ``dv`` cm down from a point of the cloth."""
    r = max(1.0, loft.section(y0).rx)
    return ctx.p(loft.point(a0 + math.degrees(du / r), y0 + dv, 0.3))


def starburst(ctx: Ctx, pt, loft: Loft, alpha: float, y: float, r: float, color: str) -> None:
    """Eight rays, each wider at its end, laid on the cloth."""
    if ctx.view.facing(alpha) < 0.2:
        return
    for i in range(8):
        t = math.radians(45.0 * i + 8.0)
        c, s = math.cos(t), math.sin(t)
        ray = [(0.12, -0.05), (1.0, -0.17), (1.0, 0.17), (0.12, 0.05)]
        pt.flat([[_on(ctx, loft, alpha, y, (q * c - w * s) * r, (q * s + w * c) * r) for q, w in ray]], color)


def cape_parts(ctx: Ctx) -> List[Part]:
    """The half-cape. It is the generator's mantle: the upper arms stay under
    it in every pose, and the forearms are free of it."""
    fig = ctx.fig
    k = fig.k
    loft = _cape_loft(fig)

    def m(alpha: float, y: float) -> float:
        u = (y - loft.top) / (loft.bottom - loft.top)
        # Cut on a slant: longest at the back of his near side.
        a = math.radians(alpha)
        return 0.84 - 0.15 * math.cos(a) - 0.05 * math.sin(a) - u

    polys = loft_region(ctx.view, loft, loft.top, loft.bottom, m, step=0.4, solid=True)
    if not polys:
        return []
    pt = ctx.new()
    pt.region(polys, LOOK.cream)
    region = lambda fn: loft_region(ctx.view, loft, loft.top, loft.bottom, fn, step=0.4)
    pt.flat(region(lambda a, y: min(m(a, y), (wrap180(a) - 28.0) / 40.0)), shade(LOOK.cream, 0.13))
    pt.flat(region(lambda a, y: min(m(a, y), 0.075 - m(a, y))), LOOK.accent)
    pt.flat(region(lambda a, y: 0.008 - abs(m(a, y) - 0.135)), LOOK.accent)
    starburst(ctx, pt, loft, -48.0, lerp(loft.top, loft.bottom, 0.47), 10.5 * k, LOOK.accent)
    # The mended crack.
    a0, y0 = 14.0, lerp(loft.top, loft.bottom, 0.2)
    if ctx.view.facing(a0) > 0.2:
        for path in (((-3.0, 0.0), (0.0, 4.0), (-1.6, 7.5), (2.4, 11.0), (1.2, 15.0)), ((0.0, 4.0), (4.6, 5.2), (6.4, 8.4)), ((2.4, 11.0), (6.0, 12.6))):
            pt.line([_on(ctx, loft, a0, y0, u * k, v * k) for u, v in path], MEND, 0.75 * k, smooth=False, fixed=True)
    return [Part(BODY_PART, "torso", 47.0, pt.els, "Half-Cape", feature=FEATURE, depth_layer="fixed")]


def collar_parts(ctx: Ctx) -> List[Part]:
    """A tall collar, open at the throat, orange at its edge."""
    fig = ctx.fig
    k = fig.k
    neck = fig.neck.section(fig.y_nb)
    base, top = fig.y_nb + 2.5 * k, fig.y_nb - 8.5 * k
    loft = Loft([_ring(top, neck.rx + 7.5 * k, neck.rzf + 5.5 * k, neck.rzb + 6.5 * k), _ring(base, neck.rx + 3.4 * k, neck.rzf + 3.4 * k, neck.rzb + 3.4 * k)])

    def m(alpha: float, y: float) -> float:
        u = (y - top) / (base - top)
        a = abs(wrap180(alpha))
        # Falls away to the clasp at the throat.
        return u - (0.02 + 0.95 * max(0.0, 1.0 - a / 46.0) ** 1.1)

    out: List[Part] = []
    region = lambda fn, **kw: loft_region(ctx.view, loft, top, base, fn, step=0.3, **kw)
    inside = ctx.new()
    whole = region(m, solid=True)
    if whole:
        inside.region(whole, CHASSIS_DARK)
        out.append(Part("clause_collar_inside", "torso", 1.8 if ctx.view.c > -0.25 else 1.6, inside.els, "Collar - Inside"))
    pt = ctx.new()
    outer = region(m)
    if outer:
        pt.region(outer, CHASSIS)
        pt.flat(region(lambda a, y: min(m(a, y), 0.2 - m(a, y))), LOOK.accent)
    if ctx.view.facing(0.0) > 0.15:
        x, y = ctx.p(loft.point(0.0, base - 0.5 * k, 1.0))
        sx = max(0.55, ctx.view.facing(0.0))
        r = 3.3 * k
        pt.region([[(x + r * sx * math.cos(t), y + r * math.sin(t)) for t in (math.tau * i / 6 for i in range(6))]], MEND, outline=FINE)
        # The section sign: one S over another.
        for dy in (-0.62, 0.62):
            pts = [(0.62, -0.6), (0.1, -0.95), (-0.5, -0.6), (0.0, 0.0), (0.5, 0.55), (-0.1, 0.95), (-0.62, 0.6)]
            pt.line([(x + 0.9 * k * sx * px, y + (0.95 * py * 0.95 + dy) * k) for px, py in pts], INK, 0.42 * k, smooth=True, fixed=True)
    if pt.els:
        out.append(Part("clause_collar", "torso", 48.0 if ctx.view.c > -0.25 else 57.5, pt.els, "Collar"))
    return out


def coat_parts(ctx: Ctx) -> List[Part]:
    """The skirts of the coat, open at the front: cream outside in panels,
    orange inside. They hang behind the legs, so a stride is always clear.
    ``prop.coat`` puts them away in a seated row."""
    fig = ctx.fig
    k = fig.k
    top, hem = fig.y_belt - 5.0 * k, lerp(fig.y_belt, 0.0, 0.66)
    w = fig.torso.section(fig.y_hip)
    loft = Loft([_ring(top, w.rx + 1.0 * k, w.rzf + 1.0 * k, w.rzb + 1.5 * k), _ring(lerp(top, hem, 0.4), w.rx + 5.0 * k, w.rzf + 3.0 * k, w.rzb + 8.0 * k),
                 _ring(hem, w.rx + 13.0 * k, w.rzf + 7.0 * k, w.rzb + 19.0 * k)])

    def m(alpha: float, y: float) -> float:
        u = (y - top) / (hem - top)
        a = abs(wrap180(alpha))
        return min((a - 40.0 - 22.0 * u) / 40.0, 0.8 + 0.2 * smoothstep(60.0, 180.0, a) - u)

    whole = loft_region(ctx.view, loft, top, hem, m, step=0.5, solid=True)
    if not whole:
        return []
    pt = ctx.new()
    pt.region(whole, LOOK.accent)
    inner = loft_region(ctx.view, loft, top, hem, m, step=0.5)
    if inner:
        pt.region(inner, LOOK.cream, outline=FINE)
        panel = lambda a, y: min(m(a, y), 1.0 - abs(abs(wrap180(a)) - 128.0) / 17.0)
        pt.flat(loft_region(ctx.view, loft, top, hem, panel, step=0.5), PETAL)
        pt.flat(loft_region(ctx.view, loft, top, hem, lambda a, y: min(m(a, y), 0.05 - m(a, y)), step=0.4), LOOK.accent)
    return [Part("clause_coat", "pelvis", 2.0 if ctx.view.c > -0.25 else 38.0, pt.els, "Coat Skirts", opacity="prop.coat", opacity_default=1)]


def belt_parts(ctx: Ctx, *, strap: str = CHASSIS_DARK, buckle: str = PETAL) -> List[Part]:
    """A belt with a square buckle."""
    fig = ctx.fig
    k = fig.k
    loft = fig.torso.shell(0.8, bumps=False)
    mid = fig.y_belt
    band = lambda half, side: loft_region(ctx.view, loft, mid - 4.0 * k, mid + 4.0 * k,
                                          lambda a, y: min(half - abs(y - mid) / k, side - abs(wrap180(a)) / 10.0), step=0.4)
    pt = ctx.new()
    pt.region(band(2.0, 99.0), strap)
    if ctx.view.facing(0.0) > 0.1:
        pt.region(band(2.8, 2.0), buckle, outline=FINE)
    return [Part("agent_belt", "torso", 33.0, pt.els, "Belt")]


# ---- the plates -----------------------------------------------------------------------------------------


def _strip(a: Point, b: Point, wa: float, wb: float) -> List[Point]:
    d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
    return [(a[0] + nx * wa, a[1] + ny * wa), (b[0] + nx * wb, b[1] + ny * wb), (b[0] - nx * wb, b[1] - ny * wb), (a[0] - nx * wa, a[1] - ny * wa)]


def plate_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """A cream guard on each forearm with an orange cuff, an orange lozenge
    on each knee, and an orange band at each ankle."""
    fig = ctx.fig
    k = fig.k
    j = fig.joints
    out: List[Part] = []

    def along(a, b, t: float) -> Point:
        return ctx.p(tuple(lerp(a[i], b[i], t) for i in range(3)))

    for depth, side in (("near", "right"), ("far", "left")):
        e, w = j[f"{side}_elbow"], j[f"{side}_wrist"]
        pt = ctx.new()
        pt.region([_strip(along(e, w, 0.24), along(e, w, 0.86), 4.5 * k, 3.6 * k)], LOOK.cream)
        half = _strip(along(e, w, 0.24), along(e, w, 0.86), 4.5 * k, 3.6 * k)
        mid = _strip(along(e, w, 0.24), along(e, w, 0.86), 1.4 * k, 1.1 * k)
        pt.flat([[half[0], half[1], mid[1], mid[0]]], shade(LOOK.cream, 0.15))
        pt.region([_strip(along(e, w, 0.84), along(e, w, 1.0), 4.2 * k, 4.0 * k)], LOOK.accent)
        out.append(Part(f"clause_guard_{depth}", f"{depth}_arm_l", zmap[f"{depth}_arm_l"] + 0.2, pt.els, f"Forearm Guard ({side})"))
        h, kn, an = j[f"{side}_hip"], j[f"{side}_knee"], j[f"{side}_ankle"]
        pt = ctx.new()
        if ctx.view.c > -0.25:
            x, y = ctx.p((kn[0], kn[1], kn[2] + 3.6 * k))
            sx = 0.62 + 0.38 * max(0.0, ctx.view.facing(0.0))
            pt.region([[(x, y - 8.0 * k), (x + 4.4 * k * sx, y - 1.5 * k), (x, y + 7.0 * k), (x - 4.4 * k * sx, y - 1.5 * k)]], PETAL)
            pt.flat([[(x, y - 8.0 * k), (x + 4.4 * k * sx, y - 1.5 * k), (x, y + 7.0 * k)]], PETAL_LIGHT)
            # On the thigh, which paints over the shin at the joint.
            out.append(Part(f"clause_knee_{depth}", f"{depth}_leg_u", zmap[f"{depth}_leg_u"] + 0.3, pt.els, f"Knee Plate ({side})"))
            pt = ctx.new()
        pt.region([_strip(along(kn, an, 0.72), along(kn, an, 0.86), 5.6 * k, 5.4 * k)], LOOK.accent)
        out.append(Part(f"clause_ankle_{depth}", f"{depth}_leg_l", zmap[f"{depth}_leg_l"] + 0.2, pt.els, f"Ankle Band ({side})"))
    return out


def clause_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    return (mask_parts(ctx) + eye_parts(ctx, LOOK, shape=eye_shape, halo=False) + ear_parts(ctx) + petal_parts(ctx)
            + coat_parts(ctx) + belt_parts(ctx) + cape_parts(ctx) + collar_parts(ctx) + plate_parts(ctx, zmap))


__all__ = ["clause_parts"]
