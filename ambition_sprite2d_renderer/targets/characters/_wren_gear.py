"""What makes Wren Wren, on the character generator's body, after Jon's
concept art: a dark visor in a cream mask, swept hair like a ruffled wren's
back with a crest of feathers at the temple, a thick scarf with two ends that
trail, an open cream cape cut in points with their knot on it, a ragged violet
and gold layer below it, and a wrench.

Units and axes are those of ``_band_agents_gear.py``.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Callable, Dict, List, Tuple

from ...chargen.drawkit import Ctx, Part, surface_line
from ...chargen.geometry import Loft, ellipse3, lerp, loft_region, norm3, smoothstep, wrap180
from ...chargen.hood import Hood, folded_parts, raised_nape_parts
from ...chargen.mantle import BODY_PART, FEATURE
from ...chargen.svgout import FINE, light, mix, shade
from ._band_agents_gear import WREN as LOOK, _with_zmap, eye_parts, hood_parts, wrench_parts
from ._clause_gear import _cape_loft, _forward, _on, _ring, _strip, belt_parts

Point = Tuple[float, float]

CREAM = "#f8ead8"
CREAM_SHADE = "#d9c3cf"
VIOLET = "#7d51bd"
VIOLET_DARK = "#4b3384"
LILAC = "#a78bc9"
GOLD = "#f6b445"
LEATHER = "#6b4038"

#: The locks round the head: the angle back from straight up (degrees) and the
#: length (parts of the head's height).
LOCKS = ((-34.0, 0.44), (-6.0, 0.56), (22.0, 0.66), (48.0, 0.8), (72.0, 0.92), (96.0, 0.86), (118.0, 0.68), (138.0, 0.48))


def _leaf(root: Point, angle: float, length: float, width: float, curl: float) -> Tuple[List[Point], List[Point], List[Point]]:
    """A feather from ``root``, pointed at both ends: its two edges and its
    spine. ``angle`` is from straight up, clockwise; ``curl`` turns the tip."""
    return _blade(root, angle, length, curl, lambda s: 0.5 * width * max(0.0, math.sin(math.pi * min(1.0, 0.1 + s * 0.9))) ** 0.8)


def _lock(root: Point, angle: float, length: float, width: float, curl: float) -> Tuple[List[Point], List[Point], List[Point]]:
    """A lock of hair: broad at the root, and a sharp point."""
    return _blade(root, angle, length, curl, lambda s: 0.5 * width * (1.0 - s ** 1.7))


def _blade(root: Point, angle: float, length: float, curl: float, half: Callable[[float], float]) -> Tuple[List[Point], List[Point], List[Point]]:
    left, right, spine = [], [], []
    x, y = root
    n = 10
    for i in range(n + 1):
        a = math.radians(angle + curl * i / n)
        h = half(i / n)
        left.append((x - h * math.cos(a), y - h * math.sin(a)))
        right.append((x + h * math.cos(a), y + h * math.sin(a)))
        spine.append((x, y))
        x, y = x + math.sin(a) * length / n, y - math.cos(a) * length / n
    return left, right, spine


# ---- the head -------------------------------------------------------------------------------------------


def face_parts(ctx: Ctx) -> List[Part]:
    """A cream mask that shows at the jaw, and the dark visor set in it."""
    fig = ctx.fig
    if ctx.view.c < -0.55:
        return []
    loft = fig.head.shell(2.6, bumps=False)

    def oval(width: float, middle: float, height: float):
        def m(alpha: float, y: float) -> float:
            f = (y - fig.crown) / fig.hh
            w = width - 0.42 * width * smoothstep(0.68, 1.02, f)
            return 1.0 - ((abs(wrap180(alpha)) / w) ** 2.6 + abs((f - middle) / height) ** 2.8)
        return m

    bottom = min(loft.bottom, fig.fy(1.04))
    pt = ctx.new()
    mask = loft_region(ctx.view, loft, fig.fy(0.1), bottom, oval(80.0, 0.56, 0.48), step=0.35)
    if not mask:
        return []
    pt.region(mask, CREAM)
    pt.region(loft_region(ctx.view, loft, fig.fy(0.1), bottom, oval(68.0, 0.53, 0.39), step=0.35), LOOK.visor, outline=FINE)
    return [Part("wren_mask", "head", 55.4, pt.els, "Mask and Visor")]


def hair_parts(ctx: Ctx, *, under_hat: bool = False) -> List[Part]:
    """Swept hair in loose points: a cap with a ragged fringe over the visor,
    and a ruff of locks behind it that turns to the camera."""
    fig = ctx.fig
    hh, k = fig.hh, fig.k
    out: List[Part] = []
    fwd = _forward(ctx)
    turn = min(1.0, abs(fwd))
    ruff = ctx.new()
    cx, cy = ctx.p((0.0, fig.fy(0.42), -0.06 * hh))
    r0 = 0.26 * hh
    if turn > 0.2:
        way = -math.copysign(1.0, fwd)
        locks = [(way * a, n, way) for a, n in LOCKS]
    else:
        # From the front and the back the ruff is on both sides, longer on one.
        locks = [(s * a, n * (1.0 if s < 0 else 0.8), s) for a, n in LOCKS[1:] for s in (-1.0, 1.0)]
    if under_hat:
        locks = [lock for lock in locks if abs(lock[0]) > 55.0]
    for a, n, way in sorted(locks, key=lambda lock: -abs(lock[0])):
        root = (cx + r0 * math.sin(math.radians(a)), cy - r0 * math.cos(math.radians(a)))
        low, high, spine = _lock(root, a + way * 4.0, n * hh, 0.46 * hh, way * 30.0)
        if way < 0:
            low, high = high, low
        ruff.region([low + high[::-1]], CREAM)
        ruff.flat([high + spine[::-1]], CREAM_SHADE)
    out.append(Part("wren_ruff", "head", 1.5, ruff.els, "Hair - Ruff"))

    loft = fig.skull.shell(1.7 * k, bumps=False)

    def m(alpha: float, y: float) -> float:
        f = (y - fig.crown) / hh
        a = wrap180(alpha)
        side = smoothstep(52.0, 84.0, abs(a))
        nape = smoothstep(100.0, 135.0, abs(a))
        # Points along the edge; over the brow they all lean one way.
        saw = ((a + 44.0 * f) / 31.0) % 1.0
        tooth = saw if saw < 0.75 else (1.0 - saw) * 3.0
        edge = lerp(lerp(0.17, 0.36, side), 0.74, nape) + (0.27 - 0.03 * nape) * tooth - f
        return min(edge, f - 0.2) if under_hat else edge

    pt = ctx.new()
    top, bottom = loft.top, fig.fy(1.06)
    cap = loft_region(ctx.view, loft, top, min(bottom, loft.bottom), m, step=0.3)
    if cap:
        pt.region(cap, CREAM)
        pt.flat(loft_region(ctx.view, loft, top, min(bottom, loft.bottom), lambda a, y: min(m(a, y), 0.07 - m(a, y)), step=0.3), CREAM_SHADE)
        # Partings that run back from the brow.
        for a0, f0, f1 in ((-52.0, 0.12, 0.34), (-88.0, 0.08, 0.4), (-124.0, 0.12, 0.62), (24.0, 0.1, 0.3), (160.0, 0.2, 0.74), (-158.0, 0.16, 0.7)):
            for run in surface_line(ctx, loft, [(a0 - 16.0 * q, lerp(fig.fy(f0), fig.fy(f1), q)) for q in (i / 8 for i in range(9))], out=0.1):
                pt.line(run, mix(CREAM_SHADE, VIOLET_DARK, 0.3), FINE * 1.1)
        out.append(Part("wren_hair", "head", 56.0, pt.els, "Hair"))
    return out


def crest_parts(ctx: Ctx) -> List[Part]:
    """The feathers at the near temple, in a round clasp, and the earpiece
    under them: two violet, two gold."""
    fig = ctx.fig
    hh = fig.hh
    fwd = _forward(ctx)
    way = -math.copysign(1.0, fwd) if abs(fwd) > 0.2 else -math.copysign(1.0, ctx.view.c)
    pt = ctx.new()
    x, y = ctx.p(fig.skull.point(-78.0, fig.fy(0.2), 0.08 * hh))
    for angle, length, width, color in ((64.0, 0.46, 0.17, GOLD), (40.0, 0.58, 0.18, VIOLET), (88.0, 0.36, 0.15, GOLD), (10.0, 0.86, 0.24, VIOLET)):
        low, high, spine = _leaf((x, y), way * angle, length * hh, width * hh, way * 14.0)
        pt.region([low + high[::-1]], color)
        dark = high if way > 0 else low
        pt.flat([dark + spine[::-1]], shade(color, 0.22))
        pt.line(spine[1:9], light(color, 0.35), 0.5 * fig.k, fixed=True)
    pt.region([[(x + 0.085 * hh * math.cos(t), y + 0.085 * hh * math.sin(t)) for t in (math.tau * i / 16 for i in range(16))]], CREAM, outline=FINE)
    out = [Part("wren_crest", "head", 57.2 if ctx.view.facing(-78.0) > -0.35 else 1.4, pt.els, "Feather Crest")]
    ears = ctx.new()
    for sgn in (-1.0, 1.0):
        a = sgn * 94.0
        if ctx.view.facing(a) < 0.05:
            continue
        c = fig.skull.point(a, fig.fy(0.6), 0.1 * hh)
        n = (math.sin(math.radians(a)), 0.0, math.cos(math.radians(a)))
        u = norm3((n[2], 0.0, -n[0]))
        ring = lambda r: [ctx.p(q) for q in ellipse3(c, u, (0.0, 1.0, 0.0), r * hh, r * hh, 20)]
        ears.region([ring(0.15)], CREAM)
        ears.flat([ring(0.09)], LILAC)
    if ears.els:
        out.append(Part("wren_ears", "head", 56.4, ears.els, "Earpieces"))
    return out


# ---- the cloth ------------------------------------------------------------------------------------------


def scarf_parts(ctx: Ctx) -> List[Part]:
    fig = ctx.fig
    k = fig.k
    neck = fig.neck.section(fig.y_nb)
    top, base = fig.y_nb - 6.5 * k, fig.y_nb + 6.5 * k
    rings = ((0.0, 4.0), (0.3, 7.6), (0.7, 9.0), (1.0, 6.4))
    loft = Loft([_ring(lerp(top, base, u), neck.rx + g * k, neck.rzf + g * k, neck.rzb + g * k) for u, g in rings])
    region = lambda fn, **kw: loft_region(ctx.view, loft, top, base, fn, step=0.3, **kw)
    pt = ctx.new()
    pt.region(region(lambda a, y: 1.0, solid=True), VIOLET)
    # Two folds that wind round the neck.
    for level, color in ((0.36, shade(VIOLET, 0.28)), (0.7, shade(VIOLET, 0.28)), (0.2, light(VIOLET, 0.22))):
        pt.flat(region(lambda a, y: 0.05 - abs((y - top) / (base - top) - level - 0.1 * math.sin(math.radians(a + 40.0)))), color)
    out = [Part("wren_scarf", "torso", 48.4 if ctx.view.c > -0.25 else 57.5, pt.els, "Scarf")]
    # The ends trail from the nape.
    fwd = _forward(ctx)
    way = -math.copysign(1.0, fwd) if abs(fwd) > 0.2 else 1.0
    ends = ctx.new()
    x, y = ctx.p(loft.point(180.0, lerp(top, base, 0.6), -1.0))
    for angle, length, width, color in ((146.0, 46.0, 10.0, shade(VIOLET, 0.25)), (128.0, 38.0, 11.0, VIOLET)):
        a = math.radians(angle)
        dx, dy = way * math.sin(a), -math.cos(a)
        nx, ny = -dy, dx
        at = lambda s, w: (x + dx * s * k + nx * (w + 2.2 * math.sin(s / 9.0)) * k, y + dy * s * k + ny * (w + 2.2 * math.sin(s / 9.0)) * k)
        steps = [length * i / 10 for i in range(11)]
        near = [at(s, -width * (0.3 + 0.2 * s / length)) for s in steps]
        far = [at(s, width * (0.3 + 0.2 * s / length)) for s in steps]
        ends.region([near + [at(length - 7.0, 0.0)] + far[::-1]], color)
    out.append(Part("wren_scarf_ends", "torso", 1.7 if ctx.view.c > -0.25 else 57.4, ends.els, "Scarf Ends"))
    return out


def knot(ctx: Ctx, pt, loft: Loft, alpha: float, y: float, r: float) -> None:
    """Their knot: three long loops through one another."""
    if ctx.view.facing(alpha) < 0.2:
        return
    for turn in (0.0, 60.0, 120.0):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        loop = [(r * math.cos(t), 0.42 * r * math.sin(t)) for t in (math.tau * i / 28 for i in range(29))]
        pt.line([_on(ctx, loft, alpha, y, px * c - py * s, px * s + py * c) for px, py in loop], VIOLET, 0.2 * r, smooth=False, fixed=True)


def cape_parts(ctx: Ctx) -> List[Part]:
    """The cape: open at the front, its hem in long points tipped with gold.
    It is the generator's mantle, so the upper arms stay under it."""
    fig = ctx.fig
    k = fig.k
    loft = _cape_loft(fig, drop=1.42)

    def hem(alpha: float) -> float:
        a = abs(wrap180(alpha))
        # A point at each side of the opening, over each arm, and at the back.
        return 0.7 + 0.28 * max(0.0, 1.0 - min(abs(a - 34.0) / 26.0, abs(a - 96.0) / 34.0, abs(a - 180.0) / 48.0))

    def m(alpha: float, y: float) -> float:
        u = (y - loft.top) / (loft.bottom - loft.top)
        return min(hem(alpha) - u, (abs(wrap180(alpha)) - 9.0 - 17.0 * u) / 60.0)

    region = lambda fn, **kw: loft_region(ctx.view, loft, loft.top, loft.bottom, fn, step=0.4, **kw)
    # What shows through the opening is the dark of the lining behind it.
    pt = ctx.new()
    front = region(m)
    if not front:
        return []
    pt.region(front, CREAM)
    pt.flat(region(lambda a, y: min(m(a, y), (wrap180(a) - 34.0) / 40.0 if a > 0 else -1.0)), CREAM_SHADE)
    depth = lambda y: (y - loft.top) / (loft.bottom - loft.top)
    pt.flat(region(lambda a, y: min(m(a, y), 0.055 - m(a, y))), GOLD)
    pt.flat(region(lambda a, y: min(m(a, y), depth(y) - 0.84)), GOLD)
    knot(ctx, pt, loft, -62.0, lerp(loft.top, loft.bottom, 0.56), 8.4 * k)
    knot(ctx, pt, loft, 180.0, lerp(loft.top, loft.bottom, 0.58), 10.0 * k)
    return [Part(BODY_PART, "torso", 47.0, pt.els, "Cape", feature=FEATURE, depth_layer="fixed")]


def tatter_parts(ctx: Ctx) -> List[Part]:
    """The layer under the cape: long violet points, one in three of them
    gold. They hang behind the legs."""
    fig = ctx.fig
    k = fig.k
    top, bottom = fig.y_belt - 6.0 * k, lerp(fig.y_belt, 0.0, 0.68)
    w = fig.torso.section(fig.y_hip)
    loft = Loft([_ring(top, w.rx + 1.0 * k, w.rzf + 1.0 * k, w.rzb + 2.0 * k), _ring(bottom, w.rx + 15.0 * k, w.rzf + 6.0 * k, w.rzb + 20.0 * k)])

    def m(alpha: float, y: float) -> float:
        u = (y - top) / (bottom - top)
        a = abs(wrap180(alpha))
        tooth = 1.0 - abs((a / 22.0) % 2.0 - 1.0)
        return min((a - 42.0 - 14.0 * u) / 40.0, 0.62 + 0.38 * tooth - u)

    region = lambda fn, **kw: loft_region(ctx.view, loft, top, bottom, fn, step=0.5, **kw)
    whole = region(m, solid=True)
    if not whole:
        return []
    pt = ctx.new()
    pt.region(whole, VIOLET_DARK)
    outer = region(m)
    if outer:
        pt.region(outer, VIOLET, outline=FINE)
        pt.flat(region(lambda a, y: min(m(a, y), 1.0 - abs(abs(wrap180(a)) - 110.0) / 16.0)), GOLD)
        pt.flat(region(lambda a, y: min(m(a, y), 1.0 - abs(abs(wrap180(a)) - 164.0) / 9.0)), light(VIOLET, 0.2))
    return [Part("wren_tatters", "pelvis", 2.0 if ctx.view.c > -0.25 else 38.0, pt.els, "Tatters")]


def kit_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """The belt and its pouch, and the cream between the leggings and the
    boots."""
    fig = ctx.fig
    k = fig.k
    j = fig.joints
    out = belt_parts(ctx, strap=LEATHER, buckle=GOLD)
    if ctx.view.facing(34.0) > 0.2:
        x, y = ctx.p(fig.torso.point(34.0, fig.y_belt + 3.5 * k, 2.0))
        pt = ctx.new()
        w, h = 3.6 * k * max(0.6, ctx.view.facing(34.0)), 4.6 * k
        pt.region([[(x - w, y - h * 0.7), (x + w, y - h * 0.7), (x + w, y + h), (x - w, y + h)]], LEATHER)
        pt.flat([[(x - w, y - h * 0.7), (x + w, y - h * 0.7), (x + w, y), (x, y + h * 0.35), (x - w, y)]], light(LEATHER, 0.2))
        out.append(Part("wren_pouch", "torso", 33.2, pt.els, "Pouch"))
    for depth, side in (("near", "right"), ("far", "left")):
        kn, an = j[f"{side}_knee"], j[f"{side}_ankle"]
        along = lambda t: ctx.p(tuple(lerp(kn[i], an[i], t) for i in range(3)))
        pt = ctx.new()
        pt.region([_strip(along(0.22), along(0.62), 5.6 * k, 5.0 * k)], CREAM)
        pt.flat([_strip(along(0.22), along(0.29), 5.6 * k, 5.5 * k)], GOLD)
        e, w = j[f"{side}_elbow"], j[f"{side}_wrist"]
        arm = lambda t: ctx.p(tuple(lerp(e[i], w[i], t) for i in range(3)))
        cuff = ctx.new()
        cuff.region([_strip(arm(0.42), arm(0.94), 4.4 * k, 4.0 * k)], LILAC)
        cuff.flat([_strip(arm(0.42), arm(0.52), 4.4 * k, 4.3 * k)], CREAM)
        out.append(Part(f"wren_cuff_{depth}", f"{depth}_arm_l", zmap[f"{depth}_arm_l"] + 0.2, cuff.els, f"Cuff ({side})"))
        out.append(Part(f"wren_shin_{depth}", f"{depth}_leg_l", zmap[f"{depth}_leg_l"] + 0.2, pt.els, f"Shin ({side})"))
    return out


def head_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """What is on their head. ``outfit.hood`` of the recipe is ``none``,
    ``down`` (folded on the shoulders, as Eve's is) or ``up``; ``outfit.hat``
    is any hat of the generator. A raised hood covers the hair but for the
    fringe, and the crest. A hat covers the top of the ruff."""
    outfit = ctx.fig.spec.outfit
    cloth = Hood(color=VIOLET, lining=VIOLET_DARK, trim=GOLD, fullness=1.5)
    hair = hair_parts(ctx)
    if outfit.hood == "up":
        return [p for p in hair if p.name == "wren_hair"] + hood_parts(ctx, LOOK, trim=GOLD, peak=0.24) + raised_nape_parts(ctx, zmap, cloth)
    if outfit.hat != "none":
        hair = hair_parts(ctx, under_hat=True)
    # From behind, the folded hood is over the cape.
    fold = folded_parts(ctx, zmap, cloth)
    if ctx.view.c < 0.2:
        fold = [replace(part, z=47.6) for part in fold]
    return hair + crest_parts(ctx) + fold


def wren_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    return (face_parts(ctx) + eye_parts(ctx, LOOK) + head_parts(ctx, zmap) + tatter_parts(ctx) + scarf_parts(ctx)
            + cape_parts(ctx) + kit_parts(ctx, zmap) + _with_zmap(wrench_parts(ctx, LOOK), zmap, "near_arm_hand", -0.2))


__all__ = ["wren_parts"]
