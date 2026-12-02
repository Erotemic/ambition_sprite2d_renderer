"""Fit and drape of upper-body garments in the character's 3D body frame.

Clothing ease is a length, in reference-body centimetres, not a scale on
anatomy. The shirt hangs from the shoulders, bridges concave sections of the
rib cage, and can be gathered at the belt. The underlying skeleton is not
involved. All views project the same garment surface.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache
from typing import Callable, Sequence

from .body import Figure
from .drawkit import Ctx
from .geometry import Loft, RingKey, gauss, lerp, smoothstep
from .torso_drape import relief, top_folds


@dataclass(frozen=True)
class TopProfile:
    neck: float
    shoulder: float
    chest: float
    waist: float
    hip: float
    cling: float
    sleeve_add: float
    sleeve_wide: float
    hem_flare: float
    blouse: float


# Ease is the extra half-width/depth, not circumference. The neckline stays
# close even on an oversized shirt; the fabric hangs from the shoulder.
_TOP_PROFILES = {
    "fitted": TopProfile(.35, .45, .65, .45, .55, .85, .45, .10, .12, .35),
    "regular": TopProfile(.45, .90, 1.50, 1.45, 1.25, .55, .95, .35, .65, .85),
    "relaxed": TopProfile(.55, 1.35, 2.45, 2.65, 2.15, .28, 1.65, .75, 1.15, 1.5),
    "baggy": TopProfile(.65, 1.95, 3.65, 3.95, 3.25, .08, 2.55, 1.35, 1.9, 2.3),
}
_TOP_DEFAULTS = {"tshirt": "regular", "shirt": "regular", "blouse": "relaxed",
                 "sweater": "relaxed", "tunic": "relaxed"}


def top_profile(fig: Figure, ctx: Ctx) -> TopProfile:
    """Resolve the author's fit preset and continuous extra-ease control."""
    o = fig.spec.outfit
    top_fit = getattr(o, "top_fit", "auto")
    fit = _TOP_DEFAULTS[o.top] if top_fit == "auto" else top_fit
    base = _TOP_PROFILES[fit]
    extra = getattr(o, "top_bagginess", 0.0)
    scale = fig.k * {"tshirt": .92, "shirt": 1., "blouse": 1., "sweater": 1.16, "tunic": 1.08}[o.top]
    # The extra control deliberately affects the body and sleeves much more
    # than the collar. It does not move the shoulder, elbow or wrist pivots.
    def cm(value: float, gain: float) -> float:
        return value * scale + extra * gain * fig.k

    return TopProfile(cm(base.neck, .12), cm(base.shoulder, .65),
                      cm(base.chest, 1.65), cm(base.waist, 2.1), cm(base.hip, 1.9),
                      base.cling * (1. - .50 * extra), cm(base.sleeve_add, 1.1),
                      cm(base.sleeve_wide, .85), cm(base.hem_flare, .8),
                      cm(base.blouse, .9))


class GarmentLoft(Loft):
    """A loft evaluated from a fitted profile at the requested height.

    Use the existing loft projection/ring code. In contrast to interpolating
    a second set of independent keys, the garment can enforce clearance
    against the interpolated body at *every* height. Cache repeated heights
    (the shading and the outline sample the same rings).
    """
    def __init__(self, heights: Sequence[float], section: Callable[[float], RingKey], bumps=(), forward_bumps=()):
        self._profile_section = lru_cache(maxsize=1024)(section)
        super().__init__([self._profile_section(y) for y in heights], list(bumps), forward_bumps=list(forward_bumps))

    def section(self, y: float) -> RingKey:
        return self._profile_section(max(self.top, min(self.bottom, y)))

    def shell(self, t: float, *, bumps: bool = True, cap_top: bool = True) -> Loft:
        # Garment lofts are open at the neck (never closed dome caps).
        def section(y: float) -> RingKey:
            r = self.section(y)
            return replace(r, rx=r.rx + t, rzf=r.rzf + t, rzb=r.rzb + t)
        return GarmentLoft([r.y for r in self.keys], section, self.bumps if bumps else (),
                           self.forward_bumps if bumps else ())


def radial_allowance(inner: RingKey, outer: RingKey, alpha: float) -> float:
    """Radial displacement accommodated by a larger superellipse ring.

    The rings share their centre and squareness. Loft._at multiplies the
    radii by superellipse powers but adds bumps along the unit radius.
    The smaller of the two axis allowances is the exact conservative bound.
    """
    a = math.radians(alpha)
    sine, cosine = abs(math.sin(a)), abs(math.cos(a))
    power = 2.0 / max(1.0, inner.sq)
    dx = outer.rx-inner.rx
    dz = outer.rzf-inner.rzf if math.cos(a) >= 0 else outer.rzb-inner.rzb
    return min(dx * sine**(power-1) if sine > 1e-9 else math.inf,
               dz * cosine**(power-1) if cosine > 1e-9 else math.inf)


def top_shell(fig: Figure, plan: dict, profile: TopProfile) -> Loft:
    body = fig.torso
    body_section = lru_cache(maxsize=1024)(body.section)
    hem = min(float(plan["top_hem"]), fig.y_crotch)
    tucked = bool(plan["tucked"])
    # A belted tunic also gathers at the waist; an ordinary loose top hangs
    # uninterrupted unless it is actually tucked.
    gathered = tucked or (fig.spec.outfit.top == "tunic" and "belt" in fig.spec.outfit.accessories)
    gather_y = fig.y_belt if gathered else hem
    natural = fig.female and fig.spec.body.bust_profile == "natural"
    # Hang from the actual fullest part of the chest, not a higher ring.
    start = (body.forward_bumps[0].apex if body.forward_bumps else
             fig.y_sh + (fig.spec.body.bust_height - .05*fig.spec.body.bust_lift)*fig.T) if natural else fig.y_chest
    end = max(start + .12 * fig.T, gather_y)
    chest, bottom = body_section(start), body_section(end)
    hold = 1.0 - profile.cling
    clearance = .28 * fig.k
    k = fig.k
    modern = fig.anatomical_neck
    top = fig.spec.outfit.top
    folds = top_folds(fig, profile, hem, gathered)

    @lru_cache(maxsize=1024)
    def body_front(y: float) -> float:
        # Radial relief here is only the legacy bust or the belly. The
        # natural bust has its own anterior field, handled separately below.
        return max((sum(b(a, y) for b in body.bumps) for a in range(-85, 86, 5)), default=0.)

    @lru_cache(maxsize=1024)
    def anterior_peak(y: float) -> float:
        return max((sum(b(a,y) for b in body.forward_bumps) for a in range(0,90,5)), default=0.)

    def ease(y: float) -> float:
        # Smooth transitions in physical height, including the neckline.
        ys = (body.top, fig.y_sh + 2.6*k, start, fig.y_waist, fig.y_hipw, body.bottom)
        vs = (profile.neck, profile.shoulder, profile.chest, profile.waist, profile.hip, profile.hip)
        # The landmarks are normally strictly ordered; skip a degenerate
        # interval for an extreme body archetype rather than dividing by it.
        for ya, yb, a, b in zip(ys, ys[1:], vs, vs[1:]):
            if y <= yb:
                return lerp(a, b, smoothstep(ya, yb, y))
        return vs[-1]

    @lru_cache(maxsize=1024)
    def section(y: float) -> RingKey:
        r = body_section(y)
        e = max(clearance, ease(y))
        q = smoothstep(start, end, y)
        # The cloth falls toward a hem dimension instead of reproducing the
        # concavity under the bust and at the waist. Never reduce a dimension
        # below that of the body; keep squareness and centres identical.
        weight = hold * smoothstep(fig.y_sh, start, y)
        hanging_x = lerp(chest.rx, bottom.rx, q)
        hanging_f = lerp(chest.rzf + body_front(start), bottom.rzf + body_front(end), q)
        hanging_b = lerp(chest.rzb, bottom.rzb, q)
        rx = r.rx + e + weight * max(0., hanging_x - r.rx)
        front = r.rzf + e + weight * max(body_front(y), hanging_f - r.rzf, 0.)
        if natural:
            # Transfer some volume into the broad front of the shirt, with a
            # downward drape after the apex. Do not inflate its side width.
            # Unlike the legacy path, neither displacement is radial.
            peak = anterior_peak(y)
            hanging = anterior_peak(start) * (1-q) if y >= start else peak
            drape = lerp(peak, hanging, smoothstep(start,start+.12*fig.T,y))
            front += hold * max(peak, drape)
        back = r.rzb + e + weight * max(0., hanging_b - r.rzb)
        if gathered:
            # A tuck/waist belt gathers cloth at a narrow ring, but a fold
            # of surplus fabric sits above it (blousing).
            gather = smoothstep(gather_y - .16 * fig.T, gather_y, y) * (1. - smoothstep(gather_y, gather_y + .07 * fig.T, y))
            if modern:
                # Woven shirts trap a small amount of cloth at the tuck;
                # a blouse carries more fullness, while knit hangs heavier.
                # Place the fullness ABOVE the belt, before the gather closes.
                fullness = {'tshirt': .62, 'shirt': 1.15, 'blouse': 2.05,
                            'sweater': .85, 'tunic': 1.20}[top]
                puff = profile.blouse * fullness * (.55 if natural else 1.) * gauss(
                    y, gather_y-.095*fig.T, .058*fig.T)
                rx = lerp(rx, r.rx+clearance, gather) + .70*puff*(1.-gather)
                front = lerp(front, r.rzf+clearance, gather) + .85*puff*(1.-gather)
                back = lerp(back, r.rzb+clearance, gather) + .46*puff*(1.-gather)
            else:
                puff = profile.blouse * (.30 if natural else 1.) * gauss(y, gather_y - .115 * fig.T, .07 * fig.T)
                rx = lerp(rx + .45*puff, r.rx + clearance, gather)
                front = lerp(front + .85*puff, r.rzf + clearance, gather)
                back = lerp(back + .28*puff, r.rzb + clearance, gather)
            if tucked and y > gather_y:
                rx, front, back = r.rx + clearance, r.rzf + clearance, r.rzb + clearance
        else:
            flare = profile.hem_flare * smoothstep(fig.y_under, hem, y)
            if modern:
                flare *= {'tshirt': .52, 'shirt': .72, 'blouse': 1.12,
                          'sweater': .42, 'tunic': 1.35}[top]
                if top == 'sweater':
                    # The ribbed band draws in the loose knit without
                    # shrinking the shell through the underlying skin.
                    rib = smoothstep(hem-3.4*k,hem-.25*k,y)
                    rx = lerp(rx,r.rx+max(clearance,.38*profile.hip),.74*rib)
                    front = lerp(front,r.rzf+max(clearance,.38*profile.hip),.74*rib)
                    back = lerp(back,r.rzb+max(clearance,.38*profile.hip),.74*rib)
            rx += flare
            front += .7 * flare
            back += .7 * flare
        return replace(r, rx=rx, rzf=front, rzb=back)

    def residual(alpha: float, y: float) -> float:
        bump = sum(b(alpha, y) for b in body.bumps)
        needed = bump + clearance - radial_allowance(body_section(y), section(y), alpha)
        # Smooth woven clothing bridges the middle of the chest instead of
        # reproducing two separate lobes; still enforce body clearance.
        cling = profile.cling
        return max(bump * cling, needed, 0.)

    def forward_residual(alpha: float, y: float) -> float:
        depth = sum(b(alpha,y) for b in body.forward_bumps)
        if not depth:
            return 0.
        a = math.radians(alpha)
        r, g = body_section(y), section(y)
        c = max(0., math.cos(a))**(2.0/max(1.0,r.sq))
        # Clearance not already provided by the wider front or radial ease.
        radial_delta = (residual(alpha,y)-sum(b(alpha,y) for b in body.bumps)) if body.bumps else 0.
        needed = depth - (g.rzf-r.rzf)*c - radial_delta*math.cos(a)
        return max(profile.cling * depth, needed, 0.)

    heights = sorted({r.y for r in body.keys} | {hem, gather_y})
    bumps = ((residual,) if body.bumps else ()) + ((relief(folds),) if folds else ())
    return GarmentLoft(heights, section, bumps,
                       (forward_residual,) if body.forward_bumps else ())


def fitted_top(ctx: Ctx) -> tuple[TopProfile, Loft]:
    """One resolved shirt surface per drawing context, reused by accessories."""
    if "fitted_top" not in ctx.extra:
        p = top_profile(ctx.fig, ctx)
        ctx.extra["fitted_top"] = (p, top_shell(ctx.fig, ctx.plan, p))
    return ctx.extra["fitted_top"]  # type: ignore[return-value]


def outer_shell(ctx: Ctx) -> Loft:
    """Clear the shirt under an ordinary generated outer layer.

    Combine the traditional tailored outer shell with the inner garment's
    envelope, rather than adding the entire shirt ease to the coat. Kimono
    has its own wrap/under-collar construction and remains independent.
    """
    if "outer_shell" not in ctx.extra:
        fig, o = ctx.fig, ctx.fig.spec.outfit
        t = float(ctx.plan["outer_t"])
        bare = fig.torso.shell(t)
        if o.outer in ("none", "kimono"):
            return bare if o.outer == "kimono" else fitted_top(ctx)[1]
        _, inner = fitted_top(ctx)
        workwear = o.outer == "coat" and o.outer_cut == "workwear"
        room = .45 * fig.k
        bare_section = lru_cache(maxsize=1024)(bare.section)
        @lru_cache(maxsize=1024)
        def section(y: float) -> RingKey:
            a, b = bare_section(y), inner.section(y)
            if not workwear:
                # Outer clothes have their own silhouette, not just a copy
                # of the shirt. A tailored jacket has a restrained shoulder
                # pad and a continuous front panel; coats hang straighter.
                if fig.anatomical_neck and o.outer in ('jacket','coat','cardigan'):
                    T,k = fig.T,fig.k
                    shoulder = gauss(y,fig.y_sh+.045*T,.105*T)
                    pad = (.68 if o.outer=='jacket' else .88 if o.outer=='coat' else .10)*k*shoulder
                    waist = gauss(y,fig.y_waist,.22*T)
                    hang = (.32 if o.outer=='jacket' else .95 if o.outer=='coat' else .45)*k*waist
                    return replace(a,rx=max(a.rx,b.rx+room+pad+hang),
                                   rzf=max(a.rzf,b.rzf+room+.42*pad+hang),
                                   rzb=max(a.rzb,b.rzb+room+.45*pad+.65*hang))
                return replace(a, rx=max(a.rx, b.rx+room), rzf=max(a.rzf, b.rzf+room), rzb=max(a.rzb, b.rzb+room))
            # A canvas coat has room at the shoulders and through the chest,
            # then gathers toward a belt. Front depth bridges residual shirt
            # lobes; it does not use an inflated uniformly round torso.
            upper = smoothstep(fig.y_nb, fig.y_sh+.08*fig.T, y)
            taper = 1.0 - smoothstep(fig.y_under, fig.y_belt, y)
            ease = fig.k * (.22 + .52 * upper * taper)
            residual = max((sum(f(a,y) for f in inner.bumps) for a in range(-65,66,10)), default=0.)
            if inner.forward_bumps:
                residual = max((sum(f(a,y) for f in inner.forward_bumps) for a in range(0,90,5)), default=0.)
            bridge = .20 * residual * upper * taper
            return replace(a, rx=max(a.rx,b.rx+room+ease),
                           rzf=max(a.rzf,b.rzf+room+.40*ease+bridge),
                           rzb=max(a.rzb,b.rzb+room+.55*ease))
        def bump(a: float, y: float) -> float:
            g = section(y)
            return max(0., sum(b(a,y) for b in bare.bumps) - radial_allowance(bare_section(y), g, a),
                       sum(b(a,y) for b in inner.bumps) + .20 * fig.k - radial_allowance(inner.section(y), g, a))
        def forward_bump(alpha: float, y: float) -> float:
            g = section(y)
            cosine = max(0., math.cos(math.radians(alpha)))
            if not cosine:
                return 0.
            def needed(source: Loft, ring: RingKey) -> float:
                depth = sum(f(alpha,y) for f in source.forward_bumps)
                radial_delta = (bump(alpha,y)-sum(f(alpha,y) for f in source.bumps)) if bare.bumps or inner.bumps else 0.
                return depth - (g.rzf-ring.rzf)*cosine**(2/max(1.,ring.sq)) - radial_delta*cosine
            depth = sum(f(alpha,y) for f in inner.forward_bumps)
            return max(0., .60*depth, needed(bare,bare_section(y)), needed(inner,inner.section(y)))
        ctx.extra["outer_shell"] = GarmentLoft([r.y for r in bare.keys], section, (bump,) if bare.bumps or inner.bumps else (),
                                                (forward_bump,) if bare.forward_bumps else ())
    return ctx.extra["outer_shell"]  # type: ignore[return-value]
