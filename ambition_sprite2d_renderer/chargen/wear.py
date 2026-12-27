"""Clothes, hats and worn accessories, each as its own rig parts.

Every component is a set of parts tagged with one ``feature``
(``"slot:kind"``, e.g. ``"outer:coat"``) and painted at a fixed depth above
the body segment it covers (``LAYER``), so a component can be hidden or
swapped for another without redrawing anything else, in every view and pose.
A sleeve rides its arm bone, a trouser leg its leg bone, a coat's skirt the
thigh on its side (the right half of the coat on the right thigh): when a
leg swings, its half of the skirt swings with it.

What hangs below the knees (a long skirt, a robe, a long coat) is also drawn
down each leg in its cloth (the *drape*), so a stride never cuts a bare leg
through the rigid skirt.
"""

from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .body import Figure
from .drawkit import (
    SIDES,
    Ctx,
    Part,
    all_of,
    anterior_form_shading,
    bands,
    between,
    half_of,
    hip_opening,
    segment,
    shaded_region,
    surface_line,
    surface_polyline,
    thigh_radius,
    tube3,
    visible,
)
from .family import family_of
from .limbs import LimbProfile, arm_profile, calf_profile, thigh_profile
from .garment import GarmentLoft, TopProfile, fitted_top, outer_shell, top_profile, top_shell
from .geometry import Loft, Point as Point2, RingKey, Vec3, add3, column_bands, hull, lerp, lerp2, loft_region, ring_runs, scale3, smoothstep, sub3, wrap180
from .svgout import FINE, INK, Paint, light, mix, shade, style

#: How far above its segment each slot paints.
LAYER = {"legwear": 0.1, "top": 0.2, "outer": 0.3, "footwear": 0.35, "acc": 0.4}


def _part(name: str, bone: str, z: float, pt: Paint, label: str, feature: str) -> Optional[Part]:
    return Part(name, bone, z, pt.els, label, feature=feature) if pt.els else None


# ---- shared garment geometry ----------------------------------------------------------------


def neckline_height(fig: Figure, kind: str, alpha: float) -> float:
    """Top edge of a garment in body-space coordinates.

    A neckline is a closed curve around the base of the neck, rather than
    a level ring with a narrow hole cut in its front. The sides and nape
    remain fitted; the front follows the sternum. Classic and nonhuman
    profiles retain their earlier cuts.
    """
    T, k = fig.T, fig.k
    al = abs(wrap180(alpha))
    c = max(0., math.cos(math.radians(al)))
    if fig.anatomical_neck:
        rear = max(fig.torso.top + .16*k, fig.y_nb - .42*k)
        side = fig.y_nb + .75*k
        base = lerp(side, rear, smoothstep(90., 180., al))
        if kind == 'v':
            # A broad, straight-sided V; let its shoulders roll into the
            # side of the neck without an abrupt vertical edge.
            depth = .145*T * max(0., 1.-al/46.)
        elif kind == 'scoop':
            depth = .105*T * c**1.65
        elif kind == 'collar':
            o = fig.spec.outfit
            open_collar = (o.top == 'shirt' and o.outer == 'jacket' and o.outer_open
                           and o.outer_finish == 'three_piece' and o.suit_style == 'open_collar')
            depth = (.125 if open_collar else .058)*T * max(0., 1.-al/39.) + .014*T*c*c
        else:
            depth = .060*T * c**1.8
        return base + depth
    top = fig.y_nb + .4
    if kind == 'v':
        depth = .2*T * max(0., 1.-al/24.)
    elif kind == 'scoop':
        depth = .11*T * max(0., math.cos(math.radians(min(90., al*1.6))))
    elif kind == 'crew' and fig.natural_upper_body:
        depth = .035*T * c*c
    else:
        depth = 0.
    return top + depth


def neckline(fig: Figure, kind: str):
    return lambda alpha, y: y-neckline_height(fig, kind, alpha)


def _neckband(ctx: Ctx, pt: Paint, shell: Loft, kind: str, color: str,
              width: float, *, ribbed: bool = False) -> None:
    """A fitted binding following the same opening as the shirt body.

    Width is a small height allowance on the garment surface. No second
    inked silhouette or floating screen-space ellipse.
    """
    fig = ctx.fig
    edge = neckline(fig, kind)
    def band(a, y):
        return min(edge(a,y), width-edge(a,y))
    end = max(neckline_height(fig,kind,a) for a in range(0,181,5))+width
    pt.flat(loft_region(ctx.view, shell, shell.top, end, band, step=.20*fig.k),
            shade(color, .17 if ribbed else .10), smooth=True)
    # A single seam separates the binding from the cloth. A subtle
    # stitch is preferable to a second thick ring at game resolution.
    pts = [(a, neckline_height(fig,kind,a)+width*.93) for a in range(-180,181,4)]
    for run in surface_line(ctx,shell,pts,out=.06*fig.k,thresh=.08):
        pt.line(run,shade(color,.27),FINE*.62,fixed=True)
    if ribbed:
        for a in range(-180,180,12):
            y = neckline_height(fig,kind,a)
            pts = [(a,y+width*t) for t in (.16,.46,.78)]
            for run in surface_line(ctx,shell,pts,out=.07*fig.k,thresh=.20):
                pt.line(run,light(color,.13),FINE*.58,fixed=True)


def opening_edge(fig: Figure, shell: Loft, half: float, lapel: float, *, width_scale=None):
    """The edge of an open garment in surface angles.

    Size the opening in centimetres on the body, not in angles on each ring.
    The old constant angle made the placket bulge at the chest and narrow at
    the waist. Use a straight lower placket and a tapered opening at the neck.
    ``half`` and ``lapel`` select the width from the reference body sections.
    An optional height-dependent width scale shapes closures before adding
    the physical inset (e.g. the stance of a buttoned lounge jacket).
    """
    waist = fig.torso.section(fig.y_belt)
    neck = fig.torso.section(fig.y_nb)
    lower = waist.rx * math.sin(math.radians(half)) ** (2.0 / waist.sq)
    upper = max(lower, neck.rx * math.sin(math.radians(half + lapel)) ** (2.0 / neck.sq)
                + 0.055 * fig.k * lapel)
    end = fig.y_chest + 0.12 * fig.T

    @lru_cache(maxsize=512)
    def angle(y: float, inset: float = 0.0) -> float:
        width = lerp(upper, lower, smoothstep(fig.y_nb, end, y))
        if width_scale is not None:
            width *= width_scale(y)
        width += inset
        if width <= 0.0:
            return 0.0
        # Find the lateral coordinate on this shell, including body bumps.
        # One solve per height; margin samples reuse the result.
        lo, hi = 0.0, 90.0
        center = shell.section(y).cl
        for _ in range(15):
            mid = (lo + hi) / 2.0
            if shell.point(mid, y)[0] - center < width:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2.0

    return angle


def opening(edge):
    """Covered away from the opening on the front of a garment."""
    return lambda a, y: (abs(wrap180(a)) - edge(y)) * 0.2


def skirt_loft(fig: Figure, y_top: float, hem: float, t: float, flare: float, *, base: Optional[Loft] = None) -> Loft:
    tk = fig.torso if base is None else base
    w, h, c = tk.section(y_top), tk.section(fig.y_hipw), tk.section(fig.y_crotch)
    knee = fig.joints["right_knee"]
    leg_x = abs(knee[0]) + fig.leg_r[1] + 1.2
    keys = [
        RingKey(y_top, w.rx + t, w.rzf + t, w.rzb + t, 0.0, w.cz, 2.3),
        RingKey(fig.y_hipw, h.rx + t, h.rzf + t, h.rzb + t, 0.0, 0.0, 2.3),
        RingKey(fig.y_crotch, max(c.rx, h.rx * 0.98) + t * 1.2, h.rzf + t * 1.1, h.rzb + t * 1.1, 0.0, 0.0, 2.2),
    ]
    rx_hem = max(leg_x, (h.rx + t) * flare)
    keys.append(RingKey(hem, rx_hem, max(h.rzf + t, 10.0 * fig.k) * (0.9 + 0.25 * (flare - 1.0)) + 1.5,
                        (h.rzb + t) * (0.95 + 0.2 * (flare - 1.0)), 0.0, 0.0, 2.1))
    # For an ample abdomen the cloth should fall from the fitted waist,
    # not abruptly narrow to the skeletal hip ring. Preserve the old cut
    # at zero fullness, and progressively retain the waist's support in
    # the hanging panel. The blend below the torso overlap keeps the same
    # section (including centre and squareness) as the garment above it.
    legacy = Loft([kk for kk in keys if kk.y <= hem + 1e-6])
    fullness = fig.spec.body.belly
    if fullness <= 0.0 or hem <= fig.y_crotch:
        return legacy
    join = min(fig.y_belt + .06 * fig.T, fig.y_hipw)
    support = tk.section(max(y_top, join))
    # Carry the lower abdomen's silhouette into the skirt. Use the hip as
    # the minimum clearance, and gradually release into the usual hem.
    front = fullness * max(0., support.rzf - h.rzf)
    back = fullness * max(0., support.rzb - h.rzb)
    width = fullness * max(0., support.rx - h.rx)
    hanging = Loft([replace(r, rx=r.rx + width * weight,
                            rzf=r.rzf + front * weight,
                            rzb=r.rzb + back * weight)
                    for r, weight in zip(keys, (0., 1., .85, .35))
                    if r.y <= hem + 1e-6])

    def section(y: float) -> RingKey:
        r = hanging.section(y)
        if y >= fig.y_crotch:
            return r
        # Match the garment's upper shell through the overlap. At small
        # fullness blend continuously from the existing construction.
        fitted = tk.section(y)
        release = smoothstep(max(y_top, join), fig.y_crotch, y)
        weight = fullness * (1. - release)
        return RingKey(y, lerp(r.rx, fitted.rx + t, weight),
                       lerp(r.rzf, fitted.rzf + t, weight),
                       lerp(r.rzb, fitted.rzb + t, weight),
                       lerp(r.cl, fitted.cl, weight),
                       lerp(r.cz, fitted.cz, weight),
                       lerp(r.sq, fitted.sq, weight))

    return GarmentLoft([r.y for r in hanging.keys], section)


def lobe_parts(ctx: Ctx, slot: str, feature: str, loft: Loft, y0: float, y1: float, color: str, margin=None, *,
               z: Tuple[float, float], lit: bool = True, extra: Optional[Callable[[Paint, str], None]] = None,
               solid: bool = True, piece_extra: Optional[Callable[[Paint, str, float, float], None]] = None) -> List[Part]:
    """A hanging garment as two halves, one on each leg: the right half (the
    near side) above the left one. A half that hangs well past the knee is
    cut there: the part above rides the thigh, the part below the shin, so a
    long skirt or robe bends with the stride instead of swinging out as one
    rigid board. ``piece_extra(paint, side, top, bottom)`` adds marks to
    every piece (a hem band, an edge, a motif)."""
    out = []
    knee = ctx.fig.joints["right_knee"][1]
    split = y1 > knee + 0.12 * (knee - y0)
    lap = 0.05 * (knee - y0)
    for depth, side, _sgn in SIDES:
        half = garment_lobe_half(ctx, slot, side, y1)
        m = half if margin is None else all_of(margin, half)
        zz = z[0] if depth == "far" else z[1]
        pieces = [(y0, knee + lap, "leg_u", ""), (knee - lap, y1, "leg_l", "_lower")] if split else [(y0, y1, "leg_u", "")]
        for a, b, bone, suffix in pieces:
            pt = ctx.new()
            # Each piece is drawn whole (its back as well as its front; not an
            # apron, a front panel only), so
            # a leg swinging out behind keeps its cloth. The shin's piece is
            # inked from the knee down but filled from above it, so its top
            # edge hides under its own cloth: no seam at the knee.
            pt.region(loft_region(ctx.view, loft, knee if suffix else a, b, m, solid=solid), color)
            if suffix:
                pt.flat(loft_region(ctx.view, loft, a, b, m, solid=solid), color)
            shaded_region(ctx, pt, loft, a, b, color, m, lit=lit, ink=False)
            if extra and not suffix:
                extra(pt, side)
            if piece_extra:
                piece_extra(pt, side, a, b)
            p = _part(f"{depth}_skirt{suffix}__{slot}", f"{depth}_{bone}", zz + (0.05 if suffix else 0.0), pt,
                      f"Skirt{' (below the knee)' if suffix else ''} - {depth.title()} ({slot})", feature)
            if p:
                out.append(replace(p, depth_layer=f"skirt_{slot}"))
    return out


def coat_vent_start(fig: Figure, hem: float) -> float:
    """Height of the top of the coat vents (at the hem if disabled)."""
    return lerp(hem, fig.y_belt, fig.spec.outfit.outer_vent)


def garment_lobe_half(ctx: Ctx, slot: str, side: str, hem: float):
    """Maintain waist overlap, but never bridge a deliberately opened slit."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    if slot != "outer" or o.outer != "coat" or o.outer_vent <= 0.0:
        return half_of(side)
    start = coat_vent_start(fig, hem)
    centre = -90.0 if side == "right" else 90.0
    def margin(a, y):
        overlap = 12.0 * (1.0 - smoothstep(fig.y_belt, start, y))
        return (90.0 + overlap - abs(wrap180(a - centre))) * .20
    return margin


def coat_vent_margin(fig: Figure, hem: float):
    """Open two opposed slits in the skirt, independent of the torso closure.

    Both lobes use this same coverage function, including their decorations.
    A smooth widening from the vent's root leaves the waist overlap intact.
    """
    start = coat_vent_start(fig, hem)
    def margin(a, y):
        if y <= start or start >= hem:
            return 1.0
        distance = min(abs(wrap180(a)), abs(wrap180(a - 180.)))
        half_width = 19.0 * smoothstep(start, hem, y)
        return (distance - half_width) * .20
    return margin


def drape_color(ctx: Ctx, slot: str) -> Optional[Tuple[str, float]]:
    """The cloth of ``slot`` that hangs over the knees, and its hem."""
    fig, o, plan = ctx.fig, ctx.fig.spec.outfit, ctx.plan
    knee = fig.joints["right_knee"][1]
    found = None
    if slot == "legwear" and plan["bottom_hem"] and plan["bottom_hem"] > knee:
        found = (o.bottom_color, plan["bottom_hem"])
    if slot == "top" and o.top == "tunic" and not plan["tucked"] and plan["top_hem"] > knee and not _under_hanging_skirt(ctx, plan["top_hem"]):
        found = (o.top_color, plan["top_hem"])
    if slot == "outer" and o.outer in ("coat", "robe", "cardigan", "kimono") and plan["outer_hem"] > knee:
        # A vent is an opening, not merely a line painted over solid cloth.
        # Stop the fallback leg drape above it so trousers remain visible.
        hem = plan["outer_hem"]
        if o.outer == "coat" and o.outer_vent > 0.0:
            hem = coat_vent_start(fig, hem)
        if hem > knee:
            found = (o.outer_color, hem)
    # Stop short of the hem: at rest the drape stays under the skirt, whose
    # hem curves up at the sides in a view from a little above.
    return None if found is None else (found[0], found[1] - 0.06 * fig.T)


def drape_parts(ctx: Ctx, slot: str, feature: str, zmap: Dict[str, float]) -> List[Part]:
    d = drape_color(ctx, slot)
    if d is None:
        return []
    fig = ctx.fig
    out = []
    j = fig.joints
    _, rk, rc, ra = fig.leg_r
    rt = thigh_radius(ctx)
    for depth, side, _sgn in SIDES:
        Hp, K, A = j[f"{side}_hip"], j[f"{side}_knee"], j[f"{side}_ankle"]
        pt = ctx.new()
        f = max(0.0, min(1.0, (d[1] - Hp[1]) / max(1e-6, K[1] - Hp[1])))
        aa, bb = segment(Hp, K, 0.0, f)
        tube3(ctx, pt, aa, bb, rt + 2.5, lerp(rt, rk, f) + 3.0, d[0], round_b=f >= 1.0)
        p = _part(f"{depth}_leg_u__{slot}_drape", f"{depth}_leg_u", zmap[f"{depth}_leg_u"] + LAYER[slot] + 0.02, pt, f"Thigh drape - {depth}",
                  feature)
        if p:
            out.append(p)
        f2 = max(0.0, min(1.0, (d[1] - K[1]) / max(1e-6, A[1] - K[1])))
        if f2 > 0.02:
            pt = ctx.new()
            aa, bb = segment(K, A, 0.0, f2)
            tube3(ctx, pt, aa, bb, rc + 3.0, lerp(rc, ra, f2) + 3.6, d[0], round_b=False)
            p = _part(f"{depth}_leg_l__{slot}_drape", f"{depth}_leg_l", zmap[f"{depth}_leg_l"] + LAYER[slot] + 0.02, pt,
                      f"Shin drape - {depth}", feature)
            if p:
                out.append(p)
    return out


def _limb_fold(ctx: Ctx, pt: Paint, a: Vec3, b: Vec3, r0: float, r1: float,
               color: str, strength: float, *, at: float = .70,
               profile: Optional[LimbProfile] = None, span: Tuple[float,float] = (0.,1.)) -> None:
    """A tapered compression fold, in the same bone frame as the cloth.

    The two tones describe a single ridge, rather than outlining every
    muscle or wrapping a dark ring all the way around the joint.
    """
    if strength < .12:
        return
    A, B = ctx.p(a), ctx.p(b)
    dx, dy = B[0]-A[0], B[1]-A[1]
    length = math.hypot(dx,dy)
    if length < 1.0:
        return
    nx, ny = -dy/length, dx/length
    if nx < 0.:
        nx, ny = -nx, -ny
    def point(t, u):
        if profile:
            f=lerp(*span,t)
            x,y=profile.center(ctx.view,f)
            r=profile.projected_radius(ctx.view,f)
        else:
            x,y=lerp(A[0],B[0],t),lerp(A[1],B[1],t)
            r=lerp(r0,r1,t)
        return (x+nx*r*u,y+ny*r*u)
    strength = min(1., strength)
    # Start at a hanging edge, narrowing toward the middle of the limb.
    pt.flat([[point(at-.14,-.79), point(at-.06,-.30), point(at+.035,.30),
              point(at+.02,-.22), point(at-.04,-.79)]], shade(color,.12+.12*strength))
    pt.flat([[point(at+.025,-.73), point(at+.07,-.23), point(at+.10,.20),
              point(at+.055,-.40)]], light(color,.10+.10*strength))


def _sleeve_fabric(fig: Figure, slot: str) -> str:
    """Construction follows the garment, including wardrobe alternates."""
    if not fig.anatomical_neck:
        return ""
    o = fig.spec.outfit
    if slot == "top":
        return {"tshirt": "jersey", "shirt": "woven", "blouse": "woven",
                "sweater": "knit", "tunic": "draped"}[o.top]
    if slot == "outer":
        if o.outer_cut == "workwear" and o.outer == "coat":
            return "canvas"
        return {"jacket": "tailored", "coat": "tailored", "field_jacket": "canvas",
                "cardigan": "knit", "robe": "draped"}.get(o.outer, "")
    return ""


def _sleeve_profile(anatomy: LimbProfile, fig: Figure, add: float, wide: float,
                    cloth: str) -> LimbProfile:
    """A full-length cloth profile; shortening a sleeve only cuts it.

    The elbow ease is shared by both pieces. Preserve at least the skin
    envelope and the existing bone centers. The cuff is a finishing layer,
    not a change to the arm's anatomy.
    """
    rs = fig.arm_r[0]
    shoulder = max(.18*fig.k, .68*add - .02*rs)
    elbow = .92*add + .34*wide
    wrist = max(.28*fig.k, .56*add) + .12*wide
    if cloth in ("tailored", "canvas"):
        shoulder += .09*add
    ease0, ease1 = ((shoulder, elbow) if anatomy.kind == "upper_arm" else (elbow, wrist))
    return replace(anatomy.shell(ease0, ease1), cloth=cloth)


def outer_sleeve_fit(ctx: Ctx) -> tuple[float, float]:
    """Ease and width of the outer garment sleeve."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    profile, _ = fitted_top(ctx)
    return (max(1.0 + (0.9 if o.outer == "robe" else 0.0), profile.sleeve_add + .65*fig.k),
            max(2.0 if o.outer == "robe" else 0.0, profile.sleeve_wide + .30*fig.k))


def outer_sleeve_profile(ctx: Ctx, side: str, upper: bool) -> LimbProfile | None:
    """Surface for details attached to the outer sleeve."""
    anatomy = arm_profile(ctx.fig, side, upper)
    if anatomy is None:
        return None
    add, wide = outer_sleeve_fit(ctx)
    cloth = _sleeve_fabric(ctx.fig, "outer")
    return _sleeve_profile(anatomy, ctx.fig, add, wide, cloth)


def _rolled_reach(fig: Figure, side: str, reach: float, add: float,
                  wide: float) -> float:
    """Keep a rolled band beyond the rounded elbow articulation.

    The upper-arm cap is painted above the forearm at the hinge. A cuff
    ending on that cap makes the sleeve look like two intersecting tubes.
    Keep the same authored rolled-sleeve mode, with a short physical
    clearance rather than a single percentage for every body build.
    """
    j = fig.joints
    ua = math.dist(j[f"{side}_shoulder"],j[f"{side}_elbow"])
    fa = math.dist(j[f"{side}_elbow"],j[f"{side}_wrist"])
    radius = fig.arm_r[1]+.92*add+.34*wide
    return max(reach, min(.84,(ua+radius+2.85*fig.k)/(ua+fa)))


def _sleeve_fold(ctx: Ctx, pt: Paint, profile: LimbProfile, color: str,
                 strength: float, *, center: float, stop: float) -> None:
    """A shallow curved compression fold, entirely inside the sleeve.

    Work between the projected rails so the mark follows a changing
    cross-section and cannot stick beyond the cloth silhouette.
    """
    if strength < .12:
        return
    start, end = max(.05,center-.14*stop), min(stop,center+.09*stop)
    if end <= start:
        return
    outline = profile.outline(ctx.view,start,end,round_a=False,round_b=False)
    a,b = outline.negative,outline.positive
    # The compression starts on the inward side of the hanging sleeve.
    idx = len(a)//2
    t = outline.fractions[idx]
    y = lerp(profile.a[1],profile.b[1],t)
    section = ctx.fig.torso.section(y)
    trunk = ctx.p((section.cl,y,section.cz))[0]
    if abs(a[idx][0]-trunk)>abs(b[idx][0]-trunk):
        a,b=b,a
    near,far,glint = [],[],[]
    n = len(a)-1
    for i,(x,z) in enumerate(zip(a,b)):
        f = i/n
        travel = .06+.58*f**1.5
        width = (.085+.045*strength)*math.sin(math.pi*f)**1.1
        near.append(lerp2(x,z,travel))
        far.append(lerp2(x,z,travel+width))
        glint.append(lerp2(x,z,travel+width*1.60))
    pt.flat([near+far[::-1]],shade(color,.12+.08*strength))
    pt.flat([far+glint[::-1]],light(color,.065+.05*strength))


def _finish_sleeve(ctx: Ctx, pt: Paint, profile: LimbProfile, tt: float,
                   color: str, *, rolled: bool, cuff: bool) -> None:
    """Fitted hem or cuff cut from the same moving sleeve surface.

    Use the projected rails of the actual profile rather than independent
    straight tubes. A folded cuff has a visible edge, a knitted cuff has
    ribs, and a jersey hem has only a narrow sewn binding.
    """
    length = math.dist(profile.a, profile.b)
    thick = (2.65 if rolled else 2.8 if profile.cloth == "knit" and cuff else
             2.25 if cuff else .85)*ctx.fig.k
    start = max(0., tt - thick/max(1e-6,length))
    raised = (.20 if rolled else .10 if cuff else 0.)*ctx.fig.k
    edge = profile.shell(raised,raised).outline(ctx.view,start,tt,round_a=False,round_b=False)
    col = (light(color,.13) if rolled else shade(color,.11 if cuff else .055))
    pt.region([edge.polygon],col,ink=False,smooth=False)
    pt.line(edge.start_cap,shade(color,.22 if cuff or rolled else .14),FINE*.73,smooth=False)
    if rolled or cuff:
        # The cuff is slightly raised. Retain the real perimeter only at
        # the cut end and side rails, rather than outlining a second tube.
        pt.line([*edge.negative,*edge.end_cap[1:],*edge.positive[-2::-1]],
                shade(color,.37),FINE*.90,smooth=False)
        if profile.cloth == "knit":
            for i in range(1,8):
                f = i/8
                def across(a,b):
                    return (lerp(a[0],b[0],f),lerp(a[1],b[1],f))
                pt.line([across(edge.negative[j],edge.positive[j])
                         for j in range(len(edge.fractions))],shade(col,.13),FINE*.52,smooth=False)
        else:
            # Folded cloth or sewn shirt cuff: a short parallel stitch.
            i = max(1,len(edge.fractions)//4)
            pt.line([edge.negative[i],edge.positive[i]],light(col,.16),FINE*.50,smooth=False)
    else:
        # A short sleeve has an edge, not a bulky rolled cuff.
        pt.line(edge.end_cap,shade(color,.26),FINE*.70,smooth=False)


def _sleeve(ctx: Ctx, side: str, piece: str, reach: float, add: float, color: str, *, rolled: bool = False, cuff: bool = False,
            wide: float = 0.0, shoulder_backing: Optional[Paint] = None, cloth: str = "", utility: bool = False,
            joint_backing: Optional[Paint] = None) -> Paint:
    """Sleeve with common elbow radius and garment-specific construction."""
    fig = ctx.fig
    j = fig.joints
    S, E, W = (j[f"{side}_{n}"] for n in ("shoulder", "elbow", "wrist"))
    rs, re, rw = fig.arm_r
    ua, fa = math.dist(S, E), math.dist(E, W)
    total = ua + fa
    # Keep the sleeve head sitting on the deltoid instead of ballooning out
    # into a second shoulder. The cloth still has ease, but it should read
    # as wrapping the arm, not replacing the torso's silhouette.
    shoulder = rs * .86 + (.88 if fig.species != "human" else .76) * add
    elbow = re + add + .40 * wide
    wrist = rw + max(.32 * fig.k, .63 * add) + .15 * wide
    pt = ctx.new()
    if piece == "upper":
        a, b, r0, r1, f0, f1 = S, E, shoulder, elbow, 0.0, ua / total
    else:
        a, b, r0, r1, f0, f1 = E, W, elbow, wrist, ua / total, 1.0
    if reach <= f0:
        return pt
    tt = min(1.0, (reach - f0) / (f1 - f0))
    aa, bb = segment(a, b, 0.0, tt)
    rr1 = lerp(r0, r1, tt)
    joint = tt >= 1.0 and piece == "upper"
    anatomy = arm_profile(fig,side,piece == "upper")
    if anatomy and cloth:
        profile = _sleeve_profile(anatomy,fig,add,wide,cloth)
    else:
        # Preserve the legacy construction for classic/nonhuman figures.
        if tt < 1.0:
            rr1 += .30*wide
        profile = anatomy.shell(r0-anatomy.r0,r1-anatomy.r1) if anatomy else None
        if profile and tt < 1.0 and wide:
            profile = profile.shell(0.,.30*wide/tt)
    tube3(ctx, pt, aa, bb, r0, rr1, color, round_b=joint, joint_b=joint,
          shoulder_backing=shoulder_backing,
          crease=({'continuous': .10, 'soft': .22}.get(fig.spec.outfit.sleeve_joint_ink,.45)) if cloth else .55,
          shoulder=piece == "upper", profile=profile, span=(0.,tt),
          soft_joint=bool(cloth and fig.spec.outfit.sleeve_joint_ink in ('soft','continuous')),
          joint_backing=joint_backing)
    if cloth and profile:
        # A fold belongs near a bend or a gathering point. Avoid the old
        # identical triangular marks on the biceps of every short sleeve.
        strength = min(1., max(0.,(add-.65*fig.k)/(2.1*fig.k)))
        if piece == "lower" and tt > .38:
            _sleeve_fold(ctx,pt,profile,color,strength*.75,center=.72*tt,stop=tt)
        elif joint and cloth in ("woven","knit","canvas","draped","tailored"):
            _sleeve_fold(ctx,pt,profile,color,strength*.80,center=.86,stop=tt)
        if not joint:
            _finish_sleeve(ctx,pt,profile,tt,color,rolled=rolled and tt < 1.,
                           cuff=cuff and piece == "lower" and (tt >= 1. or cloth == "knit"))
    else:
        if add > .55 * fig.k:
            _limb_fold(ctx, pt, aa, bb, r0, rr1, color, (add-.4*fig.k)/(1.8*fig.k), at=.68 if piece=="upper" else .81, profile=profile, span=(0.,tt))
        if (rolled and tt < 1.0) or (cuff and tt >= 1.0 and piece == "lower"):
            ca, cb = segment(a, b, max(0.0, tt - .13), tt)
            tube3(ctx, pt, ca, cb, lerp(r0, r1, max(0., tt-.13)) + .30, rr1+.30,
                  light(color, .12) if rolled else shade(color, .10), band=False, round_a=False, round_b=False,
                  profile=profile.shell(.30,.30) if profile else None, span=(max(0.,tt-.13),tt))
    if utility and profile and piece == "upper" and joint:
        _utility_elbow_patch(ctx, pt, profile)
    return pt


def _utility_elbow_patch(ctx: Ctx, pt: Paint, profile: LimbProfile) -> None:
    """A reinforced oval on the posterolateral upper sleeve, above the hinge."""
    lateral, depth = profile.frame
    sign = math.copysign(1., profile.a[0])
    a = math.atan2(-.64*math.copysign(1.,depth[2]),
                   .77*sign*math.copysign(1.,lateral[0]))
    normal = add3(scale3(lateral,math.cos(a)),scale3(depth,math.sin(a)))
    if ctx.view.depth(normal) < .56:
        return

    def at(theta, scale=1., offset=0., shift=0.):
        t = .79 + .145*scale*math.cos(theta) + shift
        angle = a + .55*scale*math.sin(theta)
        center = add3(profile.a,scale3(sub3(profile.b,profile.a),t))
        r,d = profile.radii(t)
        p = add3(center,add3(scale3(lateral,(r+offset)*math.cos(angle)),
                            scale3(depth,(d+offset)*math.sin(angle))))
        return ctx.p(p)

    k=ctx.fig.k
    angles=[i*math.tau/32 for i in range(32)]
    points=[at(t,1.04,.13*k,.007) for t in angles]
    pt.flat([points],"#3a302a",smooth=True)
    pt.region([[at(t,1.,.24*k) for t in angles]],"#806044",smooth=True,outline=FINE*.74)
    pt.flat([[at(t,.85,.32*k) for t in angles]],"#977658",smooth=True)
    # Curved leather highlight and darker lower edge, on the same limb.
    # Two separated angular runs are joined through the bottom pole.
    arc=[-1.45+i*2.9/16 for i in range(17)]
    pt.flat([[at(t,.83,.34*k) for t in arc]+[at(t,.53,.35*k) for t in reversed(arc)]],"#74583f",smooth=True)
    arc=[1.70+i*2.86/16 for i in range(17)]
    pt.flat([[at(t,.78,.34*k) for t in arc]+[at(t,.60,.35*k) for t in reversed(arc)]],"#b08e6c",smooth=True)
    for i in range(16):
        theta=i*math.tau/16
        pt.line([at(theta,.90,.33*k),at(theta+.12,.90,.33*k)],"#c0a17b",FINE*.50,smooth=False)


#: The outer garments that have sleeves: over the others the shirt's show.
SLEEVED = ("jacket", "coat", "robe", "cardigan", "field_jacket")


def _outmost_sleeve(outfit) -> str:
    return "outer" if outfit.outer in SLEEVED else "top"


def wears_band(outfit, side: str, view) -> bool:
    """Whether the arm drawn as ``side`` has the armband. It is on the same
    arm of the person in each view, a mirrored one too."""
    if not outfit.sleeve_band_color:
        return False
    arm = {"left": "right", "right": "left"}[side] if view.mirrored else side
    return outfit.sleeve_band_side in (arm, "both")


def sleeve_band(ctx, pt, profile, color):
    """Sewn armband wrapped around the upper sleeve, following its bone."""
    band=profile.outline(ctx.view,.19,.40,round_a=False,round_b=False)
    pt.region([band.polygon],color,outline=FINE*.85)
    pt.line(band.start_cap,light(color,.22),FINE*.74,smooth=False)
    pt.line(band.end_cap,shade(color,.28),FINE*.8,smooth=False)


def sleeve_band_mark(ctx, pt, profile, kind):
    """Project the existing faction emblem onto the curved sleeve.

    The mark stays on the same anatomical arm and follows its bone.
    """
    if kind != "castle_godwin":
        return
    from ..evil_faction_mark import mark_points
    lateral, forward = profile.frame
    sign = math.copysign(1., profile.a[0]*lateral[0])
    front_sign = math.copysign(1.,forward[2])
    theta = math.atan2(front_sign*.72,sign*.69)
    normal = add3(scale3(lateral,math.cos(theta)),scale3(forward,math.sin(theta)))
    if ctx.view.depth(normal) < .52:
        return
    length = math.dist(profile.a,profile.b)
    if length <= .001:
        return
    tmid=.295
    r,d=profile.radii(tmid)
    radius=min(.096*length,.72*min(r,d))
    angular=min(.64,radius/max(r,d))
    axial=radius/length
    handed=-front_sign*ctx.view.lateral
    def at(x,y,offset):
        t=tmid+y*axial
        angle=theta+handed*x*angular
        center=add3(profile.a,scale3(sub3(profile.b,profile.a),t))
        center=add3(center,scale3(lateral,-sign*profile.medial_web(t)))
        r,d=profile.radii(t)
        return ctx.p(add3(center,add3(scale3(lateral,(r+offset)*math.cos(angle)),
                                      scale3(forward,(d+offset)*math.sin(angle)))))
    disc=[(math.cos(i*math.tau/40),math.sin(i*math.tau/40)) for i in range(40)]
    pt.region([[at(x,y,.045*ctx.fig.k) for x,y in disc]],"#f6f4ee",outline=FINE*.45,smooth=True)
    pt.flat([[at(x,y,.065*ctx.fig.k) for x,y in mark_points((0.,0.),.80)]],"#161418",smooth=False)


def _frock_cuff(ctx, pt, side):
    """Cream shirt reveal and brass sleeve buttons on the actual sleeve."""
    profile=outer_sleeve_profile(ctx,side,False)
    if profile is None:
        return
    k=ctx.fig.k
    length=math.dist(profile.a,profile.b)
    if length <= 0.:
        return
    t0=max(0.,1.-1.75*k/length)
    band=profile.outline(ctx.view,t0,1.,round_a=False,round_b=False)
    pt.region([band.polygon],ctx.fig.spec.outfit.top_color,ink=False)
    pt.line(band.start_cap,shade(ctx.fig.spec.outfit.top_color,.38),FINE*.85,smooth=False)
    lateral,forward=profile.frame
    sign=-1. if side=='right' else 1.
    for distance in (3.5,5.4):
        t=max(0.,1.-distance*k/length)
        center=tuple(lerp(a,b,t) for a,b in zip(profile.a,profile.b))
        r,d=profile.radii(t)
        # Put the brass on the outer-front sleeve quadrant; occlude the
        # buttons when that physical surface faces away from the observer.
        normal=add3(scale3(lateral,sign*.72),scale3(forward,.69))
        if ctx.view.depth(normal) <= .13:
            continue
        q=add3(center,add3(scale3(lateral,sign*.74*(r+.18*k)),scale3(forward,.70*(d+.18*k))))
        pt.dot(ctx.p(q),.78*k,'#61462e')
        pt.dot(ctx.p(q),.57*k,'#e9ad43')


def sleeve_parts(ctx: Ctx, slot: str, feature: str, reach: float, add: float, color: str, zmap: Dict[str, float], **kw) -> List[Part]:
    out = []
    cloth = _sleeve_fabric(ctx.fig,slot)
    for depth, side, _sgn in SIDES:
        end = (_rolled_reach(ctx.fig,side,reach,add,kw.get("wide",0.))
               if cloth and kw.get("rolled",False) else reach)
        for piece, seg in (("upper", "arm_u"), ("lower", "arm_l")):
            name = f"{depth}_{seg}__{slot}"
            # Arms behind the torso need no split cap. Foreground shoulders
            # get a separate silhouette backing to blend into the trunk.
            split = piece == "upper" and zmap[f"{depth}_{seg}"] > zmap["torso"]
            backing = ctx.new() if split else None
            joint = (ctx.new() if piece == "lower" and cloth and
                     ctx.fig.spec.outfit.sleeve_joint_ink == "continuous" else None)
            pt = _sleeve(ctx, side, piece, end, add, color, shoulder_backing=backing,
                         joint_backing=joint,
                         cloth=cloth, utility=(slot == "outer" and ctx.fig.spec.outfit.outer == "coat"
                                               and ctx.fig.spec.outfit.outer_cut == "workwear"
                                               and ctx.fig.spec.outfit.outer_finish == "utility"), **kw)
            if (slot == "outer" and piece == "lower" and
                    ctx.fig.spec.outfit.outer_finish == "frock_coat"):
                _frock_cuff(ctx,pt,side)
            if (slot == _outmost_sleeve(ctx.fig.spec.outfit) and piece == "upper" and wears_band(ctx.fig.spec.outfit, side, ctx.view)):
                anatomy=arm_profile(ctx.fig,side,True)
                profile=anatomy and _sleeve_profile(anatomy,ctx.fig,add,kw.get("wide",0.),cloth)
                if profile is not None:
                    sleeve_band(ctx,pt,profile,ctx.fig.spec.outfit.sleeve_band_color)
                    sleeve_band_mark(ctx,pt,profile,ctx.fig.spec.outfit.sleeve_band_mark)
            p = _part(name, f"{depth}_{seg}", zmap[f"{depth}_{seg}"] + LAYER[slot], pt, f"Sleeve - {depth} {piece}", feature)
            if p:
                out.append(p)
            if p and backing and backing.els:
                out.append(Part(name+"_backing", p.bone, zmap["torso"]-.5+LAYER[slot], backing.els,
                                p.label+" - silhouette", feature=feature, backing_for=name))
            if p and joint and joint.els:
                # This is an outside-silhouette underpaint, not another
                # arm-depth group. It must stay below the upper and lower
                # sleeves even if they choose different animated lanes.
                out.append(Part(name+"_joint_backing",p.bone,
                                min(zmap.values())-1.+LAYER[slot],joint.els,
                                p.label+" - joint silhouette",feature=feature,backing_for=name))
    return out


# ---- the top ----------------------------------------------------------------------------------


def _cloth_fold(ctx: Ctx, pt: Paint, shell: Loft, y0: float, y1: float,
                a0: float, a1: float, width: float, color: str, strength: float) -> None:
    """Tapered fold on a common 3D surface, projected in every view."""
    # A fold starts and ends at a point. Break runs near the silhouette
    # rather than painting on the other side of the cloth.
    left, right, highlight = [], [], []
    def flush():
        if len(left) >= 3:
            pt.flat([left + list(reversed(right))], shade(color, .12+.10*strength), smooth=False)
            pt.flat([right + list(reversed(highlight))], light(color, .08+.10*strength), smooth=False)
        left.clear(); right.clear(); highlight.clear()
    for i in range(13):
        t = i/12
        a = lerp(a0,a1,t) + 3.5*math.sin(math.pi*t)
        y = lerp(y0,y1,t)
        w = width*math.sin(math.pi*t)**.85
        if min(ctx.view.facing(a-w),ctx.view.facing(a+w*1.3)) < .12:
            flush()
            continue
        left.append(ctx.p(shell.point(a-w,y)))
        right.append(ctx.p(shell.point(a+.10*w,y)))
        highlight.append(ctx.p(shell.point(a+1.05*w,y)))
    flush()


def _top_folds(ctx: Ctx, pt: Paint, shell: Loft, profile: TopProfile, hem: float, col: str) -> None:
    fig = ctx.fig
    o = fig.spec.outfit
    T = fig.T
    loose = min(1., max(0., (profile.waist/fig.k-.45)/3.2))
    if loose < .10:
        return
    gathered = ctx.plan["tucked"] or (o.top=="tunic" and "belt" in o.accessories)
    end = min(hem-.015*T, fig.y_belt-.012*T) if gathered else hem-.024*T
    for side in (-1,1):
        sign = side * ctx.view.lateral
        # Fabric hangs from under the arm, not from the middle of a pec.
        _cloth_fold(ctx,pt,shell,fig.y_under-.08*T,end,sign*65,sign*(33 if gathered else 58),
                    5.0+2.6*loose,col,loose)
        _cloth_fold(ctx,pt,shell,fig.y_under+.06*T,end-.018*T,sign*128,sign*(153 if gathered else 133),
                    4.5+3.0*loose,col,loose)
        if loose > .42:
            _cloth_fold(ctx,pt,shell,fig.y_waist-.07*T,end,sign*28,sign*(15 if gathered else 26),
                        3.0+2.0*loose,col,loose*.8)
    if not gathered and o.top != "sweater":
        # A restrained hem stitch follows the same loose surface.
        y = hem-.025*T
        for run in surface_line(ctx,shell,[(a,y) for a in range(-180,181,5)],thresh=.18):
            pt.line(run,shade(col,.24),FINE*.70)


def _under_hanging_skirt(ctx: Ctx, hem: float) -> bool:
    """Whether a one-piece outer skirt covers a skirt with this hem. The skirt
    below follows the legs, so in a stride it would show outside the outer
    one; it is not drawn."""
    from .drape import hanging_enabled

    return hanging_enabled(ctx.fig.spec.outfit) and ctx.plan["outer_hem"] >= hem


def top_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    fig, o, plan = ctx.fig, ctx.fig.spec.outfit, ctx.plan
    feature = f"top:{o.top}"
    T = fig.T
    pt = ctx.new()
    profile, shirt = fitted_top(ctx)
    top = fig.torso.top
    lower = o.top == "tunic" and not plan["tucked"] and not _under_hanging_skirt(ctx, plan["top_hem"])
    # The body of the top covers the torso down to its hem or the crotch
    # (a tunic's skirt over the legs is its lobes), so no skin shows
    # between the top and what hangs from it.
    hem = min(plan["top_hem"], fig.y_crotch)
    if lower:
        # The skirt starts at the belt. End the body just below it, so that
        # its hem line lies at the waist and not across the hips.
        hem = min(hem, fig.y_belt + .06*T)
    neck = neckline(fig, o.neckline)
    mask = all_of(neck, between(top - 1, hem))
    if not anterior_form_shading(ctx, pt, shirt, o.top_color, top, hem, mask):
        shaded_region(ctx, pt, shirt, top, hem, o.top_color, mask, lit=True)
    _top_folds(ctx, pt, shirt, profile, hem, o.top_color)
    if o.top == "shirt" and o.outer == "coat" and o.outer_cut == "workwear":
        # The shirt's narrow sewn placket follows its own surface beneath
        # the open work coat. Avoid separate lines outlining the bust.
        for angle,col in ((-4.,shade(o.top_color,.18)),(4.,light(o.top_color,.17))):
            yy=[lerp(fig.y_nb+.09*T,hem-.035*T,i/24) for i in range(25)]
            for run in surface_line(ctx,shirt,[(angle,y) for y in yy],thresh=.18):
                pt.line(run,col,FINE*.58)
    if fig.anatomical_neck and o.neckline != "collar":
        _neckband(ctx, pt, shirt, o.neckline, o.top_color,
                  (1.28 if o.top == "sweater" else .82)*fig.k,
                  ribbed=o.top == "sweater")
    if o.top == "sweater":
        rib = shade(o.top_color, 0.12)
        if not fig.anatomical_neck:
            pt.flat(loft_region(ctx.view, shirt, top, fig.y_nb + 1.6, all_of(neck, between(fig.y_nb + 0.2, fig.y_nb + 1.6))), rib)
        if not lower:
            pt.flat(loft_region(ctx.view, shirt, hem - 2.2, hem), rib)
    if o.top_finish == "service_uniform":
        # An independent buttoned tunic beneath a coat.
        trim=o.top_trim_color or o.accent_color
        start=fig.y_nb+.045*T
        for a in (-4.5,4.5):
            surface_polyline(ctx,pt,shirt,[(a,lerp(start,hem-.02*T,i/28)) for i in range(29)],trim,FINE*1.8)
        _buttons(ctx,pt,shirt,[0.],start+.035*T,hem-.065*T,5,o.accent_color,scale=o.uniform_button_scale)
    elif o.neckline == "collar":
        collar_color = o.shirt_collar_color or o.top_color
        if fig.anatomical_neck:
            _folded_collar(ctx, pt, shirt, collar_color)
        else:
            _collar(ctx, pt, shirt, collar_color)
        if o.top in ("shirt", "blouse"):
            if fig.anatomical_neck and not (o.outer == "coat" and o.outer_cut == "workwear"):
                start = neckline_height(fig,'collar',0.)+.35*fig.k
                for angle,col in ((-2.,shade(o.top_color,.22)),(2.,light(o.top_color,.10))):
                    for run in surface_line(ctx,shirt,[(angle,lerp(start,hem-.3*fig.k,i/30))
                                            for i in range(31)],out=.08*fig.k,thresh=.18):
                        pt.line(run,col,FINE*.58,fixed=True)
            button_top = fig.y_nb + .12*T
            if o.outer == 'jacket' and o.outer_open and o.outer_finish == 'three_piece' and o.suit_style == 'open_collar':
                button_top = max(button_top,neckline_height(fig,'collar',0.)+.025*T)
            _buttons(ctx, pt, shirt, [0.0], button_top, hem - 0.06 * T, 4, light(o.top_color, 0.35))
    out = [Part("torso__top", "torso", zmap["torso"] + LAYER["top"], pt.els, "Top", feature=feature)]
    if o.top_finish == "service_uniform":
        collar=standing_collar_parts(ctx,shirt,opening_edge(fig,shirt,8.,0.),o.top_color,
                                     o.top_trim_color or o.accent_color,feature=feature,rise=.105,name="torso__top_collar")
        out += [replace(p,z=(25.6 if p.name.endswith("lining") else 34.8)) for p in collar]
    reach = {"short": 0.3 if o.top != "tshirt" else 0.28, "long": 1.0, "rolled": 0.62}[o.sleeves]
    if o.top == "sweater":
        reach = max(reach, 0.62)
    out += sleeve_parts(ctx, "top", feature, reach, profile.sleeve_add, o.top_color, zmap,
                        rolled=o.sleeves == "rolled", cuff=o.top in ("shirt", "blouse", "sweater"), wide=profile.sleeve_wide)
    if lower:
        flare = min(1.22, 1.03 + profile.hem_flare * 0.22)
        tk = skirt_loft(fig, fig.y_belt, plan["top_hem"], .25*fig.k, flare, base=shirt)
        out += lobe_parts(ctx, "top", feature, tk, fig.y_belt, plan["top_hem"], o.top_color, z=(21.0, 21.5))
        out += drape_parts(ctx, "top", feature, zmap)
    return out


def _collar_leaf(fig: Figure, alpha: float, y: float) -> float:
    """Two folded collar leaves, traced on the garment surface.

    The point lies below the neckline; the outer edge tapers upward toward
    the shoulder and the inside edge follows the open throat. The margin
    clips the far leaf naturally in oblique and rear views.
    """
    a = abs(wrap180(alpha))
    # Physical depth of the fold, with its point close to the placket.
    top = neckline_height(fig,'collar',a)
    if fig.spec.outfit.top == "blouse":
        # A wider, rounded soft collar for a blouse.
        points = ((7., .10),(15.,2.55),(24.,4.9),(34.,4.45),
                  (47.,3.0),(63.,1.25),(92.,0.))
    else:
        # Sharper shirt points: a longer, narrower facing near the placket.
        points = ((7.,.10),(13.,2.65),(21.,5.85),(25.,4.8),
                  (39.,2.45),(58.,1.25),(75.,.58),(92.,0.))
    depth = 0.
    for (a0,d0),(a1,d1) in zip(points,points[1:]):
        if a0 <= a <= a1:
            depth = lerp(d0,d1,(a-a0)/(a1-a0))*fig.k
            break
    return min((a-7.)*.12, (92.-a)*.12, y-top, top+depth-y)


def _folded_collar(ctx: Ctx, pt: Paint, shell: Loft, color: str) -> None:
    """Fitted rear collar band and separate folded points on the chest."""
    fig = ctx.fig
    _neckband(ctx,pt,shell,'collar',color,1.08*fig.k)
    # Paint the fold on the shirt's own surface rather than a raised
    # solid triangle. Clip it on the same azimuth/height surface.
    end = fig.y_nb + .10*fig.T + 5.8*fig.k
    polys = loft_region(ctx.view, shell, shell.top, end,
                        lambda a,y:_collar_leaf(fig,a,y),step=.18*fig.k)
    pt.region(polys,light(color,.13),outline=FINE*.78,smooth=False)
    # A short folded edge runs out toward the shoulder; it is cloth on
    # cloth, not an anatomical groove.
    for sign in (-1.,1.):
        path = [(sign*a,neckline_height(fig,'collar',a)+.66*fig.k)
                for a in range(29,65,5)]
        for run in surface_line(ctx,shell,path,out=.07*fig.k,thresh=.12):
            pt.line(run,light(color,.25),FINE*.54,fixed=True)


def _collar(ctx: Ctx, pt: Paint, shell: Loft, color: str) -> None:
    fig = ctx.fig
    y = fig.y_nb + 0.6
    for sgn in (-1.0, 1.0):
        a0, a1 = sgn * 6.0, sgn * 34.0
        if not (visible(ctx, a0, 0.0) or visible(ctx, a1, 0.0)):
            continue
        tri = [shell.point(a0, y - 0.3, 0.6), shell.point(a1, y - 0.6, 0.8), shell.point(sgn * 14.0, y + 0.075 * fig.T, 0.9)]
        pt.region([[ctx.p(q) for q in tri]], light(color, 0.12), outline=FINE * 0.8)


def _buttons(ctx: Ctx, pt: Paint, shell: Loft, alphas: Sequence[float], y0: float, y1: float, n: int, color: str, *, scale: float = 1.) -> None:
    for a in alphas:
        if not visible(ctx, a, 0.25):
            continue
        for i in range(n):
            y = lerp(y0, y1, i / max(1, n - 1))
            pt.dot(ctx.p(shell.point(a, y, 0.3)), 0.45*scale, INK)
            pt.dot(ctx.p(shell.point(a, y, 0.35)), 0.3*scale, color)


# ---- the outer layer ---------------------------------------------------------------------------


def _outer_finish(ctx, pt, shell, top, bottom, edge=None):
    """Stitched leather and embroidered facings on the garment's shell."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    if o.outer_finish == 'plain' or o.outer not in ('apron', 'coat', 'vest'):
        return
    if o.outer_finish in ('piped', 'formal_piped'):
        if edge is not None:
            for sign in (-1., 1.):
                ys = [lerp(max(fig.y_nb+.018*fig.T, top), bottom-.008*fig.T, i/32) for i in range(33)]
                surface_polyline(ctx, pt, shell, [(sign*edge(y,.35*fig.k),y) for y in ys], o.accent_color, FINE*1.8)
        return
    contrast = light(o.outer_color,.37) if o.outer_finish == "utility" else o.accent_color if o.outer_finish in ('embroidered','ceremonial_arch','ceremonial_delta','woven_delta','mantled_delta') else light(o.outer_color,.29)
    seam = shade(o.outer_color,.32)
    if o.outer == 'apron':
        bib = fig.y_chest - .04*fig.T
        for sign in (-1.,1.):
            points = [(sign*lerp(22.,44.,smoothstep(fig.y_under-.05*fig.T,fig.y_under+.05*fig.T,y)),y)
                      for y in sorted({bib+.035*fig.T,fig.y_under-.05*fig.T,fig.y_under+.05*fig.T,bottom-.025*fig.T})
                      if bib < y < bottom]
            if len(points) >= 2:
                surface_polyline(ctx,pt,shell,points,seam,FINE*.75)
                surface_polyline(ctx,pt,shell,[(a*.91,y) for a,y in points],contrast,FINE*.65)
    elif edge is not None:
        for sign in (-1.,1.):
            points = [(sign*edge(y,1.0*fig.k), y) for y in
                      [lerp(max(fig.y_nb+.035*fig.T, top),bottom-.025*fig.T,i/24) for i in range(25)]]
            surface_polyline(ctx,pt,shell,points,contrast,FINE*(2.0 if o.outer_finish in ('ceremonial_arch','ceremonial_delta','woven_delta','mantled_delta') else 1.3 if o.outer_finish=='embroidered' else .8))
        if o.outer == 'vest':
            y = bottom-.15*fig.T
            for sign in (-1.,1.):
                a = sign*max(29.,edge(y,2.6*fig.k)+7.)
                if abs(a) > 63.:
                    continue
                surface_polyline(ctx,pt,shell,[(a-8.,y),(a+8.,y)],seam,FINE*1.8)
                surface_polyline(ctx,pt,shell,[(a-8.,y+.018*fig.T),(a+8.,y+.018*fig.T)],contrast,FINE*.75)


def _utility_pocket(ctx: Ctx, pt: Paint, shell: Loft, center: float,
                    y0: float, y1: float, top: float, bottom: float,
                    half: float, flap_height: float, margin, color: str,
                    *, taper: float = .84) -> None:
    """A filled canvas pocket and raised flap on the garment surface.

    Project the padded pocket, gusset, flap and seams through the same
    loft. Keep them clipped to their articulated garment piece. The flap
    casts an attached occlusion band; it is not another rectangle drawn
    over a flat torso decal.
    """
    k=ctx.fig.k
    lo,hi=max(top,y0),min(bottom,y1)
    if hi<=lo:
        return
    def pocket(a,y):
        w=half*lerp(1.,taper,smoothstep(y0,y1,y))
        # Clipped lower corners soften the canvas patch.
        w-=2.8*smoothstep(y1-.75*k,y1,y)
        return min((w-abs(wrap180(a-center)))*.20,y-y0,y1-y,
                   margin(a,y) if margin else 1.)
    # A shallow welt and thicker face give real depth when turning.
    rim=shell.shell(.12*k)
    body=shell.shell(.46*k)
    pt.region(loft_region(ctx.view,rim,lo,hi,pocket),shade(color,.35),outline=FINE*.70)
    face=light(color,.05)
    pt.region(loft_region(ctx.view,body,lo,hi,pocket),face,outline=FINE*.60)
    pt.flat(column_bands(ctx.view,body,lo,hi,pocket,side="left",frac=.26,cap=1.0*k),shade(face,.24))
    pt.flat(column_bands(ctx.view,body,lo,hi,pocket,side="right",frac=.12,cap=.52*k,y_from=.07,y_to=.93),light(face,.13))
    # The bottom seam and the gusset fold belong to the raised face.
    def seam_points(y):
        w=half*lerp(1.,taper,smoothstep(y0,y1,y))-3.5
        return [(center+lerp(-w,w,i/12),y) for i in range(13)
                if pocket(center+lerp(-w,w,i/12),y)>0.]
    if lo<y1-.42*k<hi:
        points=seam_points(y1-.42*k)
        if len(points)>=2:
            surface_polyline(ctx,pt,body,points,shade(face,.34),FINE*.72)
    flap_end=min(y1,y0+flap_height)
    # Attached shadow just beneath the flap edge.
    if min(hi,flap_end+.62*k)>max(lo,flap_end):
        pt.flat(loft_region(ctx.view,body,max(lo,flap_end),min(hi,flap_end+.62*k),pocket),shade(face,.27))
    def flap(a,y):
        w=half+1.5-2.0*smoothstep(flap_end-.5*k,flap_end,y)
        # A shaped lower lip with a slightly pointed central tongue.
        lip=flap_end-.28*k*smoothstep(0.,half,abs(wrap180(a-center)))
        return min((w-abs(wrap180(a-center)))*.20,y-y0,lip-y,
                   margin(a,y) if margin else 1.)
    if min(hi,flap_end)>lo:
        cover=body.shell(.23*k)
        end=min(hi,flap_end)
        flap_col=light(color,.115)
        pt.region(loft_region(ctx.view,cover,lo,end,flap),flap_col,outline=FINE*.72)
        pt.flat(column_bands(ctx.view,cover,lo,end,flap,side="left",frac=.22,cap=.72*k),shade(flap_col,.21))
        pt.flat(loft_region(ctx.view,cover,lo,min(end,y0+.36*k),flap),light(flap_col,.13))
        # Brass fastener is a small relief surface, not a screen-fixed dot.
        by=flap_end-.62*k
        if lo<by<end and visible(ctx,center,.20) and flap(center,by)>0:
            metal='#efefef' if ctx.fig.spec.family=='void' else '#bd985e'
            for r,dy,dx,col in ((1.,0.,0.,shade(metal,.38)),(.78,-.055*k,0.,metal),(.29,-.16*k,.08*k,light(metal,.44))):
                points=[ctx.p(cover.point(center+dx+2.0*r*math.cos(i*math.tau/16),
                                          by+dy+.46*k*r*math.sin(i*math.tau/16),.07*k)) for i in range(16)]
                pt.flat([points],col,smooth=True)
    # Twin stitched seams follow the taper and never run through the flap.
    for sign in (-1.,1.):
        points=[]
        for i in range(17):
            y=lerp(max(lo,flap_end+.26*k),min(hi,y1-.44*k),i/16)
            a=center+sign*(half*lerp(1.,taper,smoothstep(y0,y1,y))-3.3)
            if y>flap_end and pocket(a,y)>0.:
                points.append((a,y))
        if len(points)>=2:
            surface_polyline(ctx,pt,body,points,light(face,.17),FINE*.53)


def lab_patch_pocket(ctx, pt, shell, center, y0, y1, margin, color, *, tools=False):
    """A raised open fabric pocket, optionally holding pen and vial shapes.

    The entire pocket and its contents use the coat's object-space surface.
    The pocket mouth covers the lower half of the tools.
    """
    fig=ctx.fig; k=fig.k
    y1=min(y1,shell.bottom-.04*fig.T)
    y0=max(y0,shell.top+.02*fig.T)
    if y1<=y0:return
    half=15. if tools else 20.
    def shape(a,y):
        w=half-3.*smoothstep(y1-.8*k,y1,y)
        return min((w-abs(wrap180(a-center)))*.2,y-y0,y1-y,margin(a,y))
    pocket=shell.shell(.30*k)
    if tools:
        for delta,height,col in ((-7.,.078*fig.T,fig.spec.outfit.lab_vial_color or '#aa74bb'),(1.,.103*fig.T,'#cc9b49'),(8.,.055*fig.T,'#4f7781')):
            a=center+delta
            if ctx.view.facing(a)>.15 and margin(a,y0)>0:
                pts=[ctx.p(pocket.point(a+da,y,.15*k)) for da,y in ((-2.7,y0+.03*fig.T),(-2.7,y0-height),(2.7,y0-height),(2.7,y0+.03*fig.T))]
                pt.region([pts],col,outline=FINE*.9)
                pt.line([ctx.p(pocket.point(a-1.,y0-height+.35*k,.23*k)),ctx.p(pocket.point(a-1.,y0-.25*k,.23*k))],light(col,.45),FINE*.75)
    pt.region(loft_region(ctx.view,pocket,y0,y1,shape),light(color,.035),outline=FINE*.86)
    surface_polyline(ctx,pt,pocket,[(center+lerp(-half+1.,half-1.,i/24),y0+.2*k) for i in range(25) if margin(center+lerp(-half+1.,half-1.,i/24),y0)>0],shade(color,.35),FINE*.92)
    surface_polyline(ctx,pt,pocket,[(center+lerp(-half+4.,half-4.,i/24),y1-.38*k) for i in range(25) if margin(center+lerp(-half+4.,half-4.,i/24),y1-.38*k)>0],shade(color,.22),FINE*.6)


#: The hanging folds of a robe: angle at the belt, angle at the hem, and the
#: part of the skirt length where the fold starts and stops.
ROBE_FOLDS = ((-62., -70., .10, .93), (-34., -40., .30, .97), (30., 37., .16, .95), (66., 76., .34, .90),
              (118., 124., .12, .94), (160., 166., .28, .92), (-118., -124., .20, .95), (-160., -166., .36, .90))


def _robe_skirt_finish(ctx: Ctx, pt: Paint, shell: Loft, half: Margin, top: float, bottom: float, hem: float) -> None:
    """The folds and the hem border of a robe, on one skirt piece.

    ``half`` is the part of the skirt that the piece covers. Each fold is one run from belt to hem. A piece paints only its own part
    of the run, so the fold continues across the knee."""
    o = ctx.fig.spec.outfit
    length = hem - ctx.fig.y_belt
    border = hem - o.outer_hem_band*length
    for a0, a1, start, stop in ROBE_FOLDS if o.outer_folds else ():
        run, width = [], []
        for i in range(33):
            t = i/32
            y = lerp(ctx.fig.y_belt+start*length, min(ctx.fig.y_belt+stop*length, border), t)
            a = lerp(a0, a1, t) + 2.5*math.sin(math.pi*t)
            if top <= y <= bottom and half(a, y) > 0. and ctx.view.facing(a) > .15:
                run.append((a, y)); width.append(math.sin(math.pi*min(1., .08+t*.92))**.7)
        if len(run) < 3:
            continue
        ease = 2.6*o.outer_folds
        near = [ctx.p(shell.point(a, y)) for a, y in run]
        far = [ctx.p(shell.point(a+ease*w*1.8, y)) for (a, y), w in zip(run, width)]
        pt.flat([near+far[::-1]], shade(o.outer_color, .16), smooth=False)
        ink = [ctx.p(shell.point(a-ease*w*.30, y)) for (a, y), w in zip(run, width)]
        pt.flat([ink+near[::-1]], shade(o.outer_color, .52), smooth=False)
    if o.outer_hem_band and bottom > border:
        pt.region(loft_region(ctx.view, shell.shell(.25), max(top, border), min(bottom, hem), half), o.accent_color, outline=FINE)


def _lower_outer_finish(ctx, pt, shell, side, top, bottom, hem, margin):
    """Paint each skirt piece on its own leg track, including its pocket."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    if o.outer_finish == 'plain' or o.outer not in ('apron','coat','vest'):
        return
    sign = -1. if side == 'right' else 1.
    half = garment_lobe_half(ctx, 'outer', side, hem)
    contrast = light(o.outer_color,.37) if o.outer_finish == "utility" else o.accent_color if o.outer_finish in ('embroidered','ceremonial_arch','ceremonial_delta','woven_delta','mantled_delta') else light(o.outer_color,.30)
    if o.outer == 'apron' and top <= fig.y_belt + .04*fig.T:
        y0 = top+.14*(hem-fig.y_belt)
        y1 = min(bottom-.03*fig.T,top+.58*(hem-fig.y_belt))
        if y1-y0 > .09*fig.T:
            center = sign*25.
            def pocket(a,y):
                w = lerp(15.,11.,smoothstep(y0,y1,y))
                return min((w-abs(wrap180(a-center)))*.2,y-y0,y1-y)
            surface=shell.shell(.22*fig.k)
            polys=loft_region(ctx.view,surface,y0,y1,all_of(pocket,half),solid=False)
            pt.region(polys,light(o.outer_color,.09),outline=FINE*.8)
            surface_polyline(ctx,pt,surface,[(center-12.,y0+.021*fig.T),(center+12.,y0+.021*fig.T)],contrast,FINE*.8)
    if o.outer == "coat" and o.outer_finish == "lab_coat":
        m = all_of(half,margin) if margin else half
        lab_patch_pocket(ctx,pt,shell,sign*52.,top+.07*fig.T,top+.31*fig.T,m,o.outer_color)
    if o.outer == "coat" and o.outer_cut == "workwear" and o.outer_finish == "utility":
        # Each gusseted pocket belongs to its own articulated coat lobe.
        y0 = fig.y_belt + .11*(hem-fig.y_belt)
        y1 = fig.y_belt + .56*(hem-fig.y_belt)
        m = all_of(half,margin) if margin else half
        _utility_pocket(ctx,pt,shell,sign*54.,y0,y1,top,bottom,21.,.083*fig.T,m,o.outer_color)
    if o.outer == 'coat' and o.outer_finish == 'ceremonial_arch':
        # Two concentric arches on each cloth lobe, clipped to this piece.
        # The design moves with the coat and does not bridge its opening.
        length=hem-fig.y_belt
        def inside(a,y):
            return min(half(a,y),margin(a,y) if margin else 1.,
                       y-top,bottom-y)
        for center in (sign*55.,sign*134.):
            for radius,rise in ((27.,.41),(19.,.32)):
                def arc(a,y):
                    u=wrap180(a-center)/radius
                    v=(hem-.10*fig.T-y)/(rise*length)
                    return min(inside(a,y),v,.105-abs(math.hypot(u,v)-1.))
                pt.flat(loft_region(ctx.view,shell,top,bottom,arc,solid=False),contrast)
        # A narrow upright strip follows the open edge down to the hem.
        if margin:
            for a in (sign*13.,sign*17.):
                path=[(a,lerp(top+.01*fig.T,bottom-.018*fig.T,i/20)) for i in range(21)]
                if all(inside(x,y)>0 for x,y in path):
                    surface_polyline(ctx,pt,shell,path,contrast,FINE*1.1)
    if o.outer == 'coat' and o.outer_finish == 'tailored':
        # Restrained two-tone facings on each articulated half. Unlike
        # embroidery, the dark seam and broad facing describe construction.
        # Clip to the same coverage and knee overlap as the owning cloth.
        length=max(hem-fig.y_belt,1e-6)
        def inside(a,y):
            return min(half(a,y), margin(a,y) if margin else 1.,
                       y-top,bottom-y)
        def center(y):
            return sign*lerp(24.,34.,smoothstep(fig.y_belt,hem,y))
        def front_panel(a,y):
            return min(inside(a,y),(10.-abs(wrap180(a-center(y))))*.16)
        def rear_panel(a,y):
            return min(inside(a,y),(13.-abs(wrap180(a-sign*145.)))*.16)
        pt.flat(loft_region(ctx.view,shell,top,bottom,front_panel,solid=False),light(o.outer_color,.13))
        pt.flat(loft_region(ctx.view,shell,top,bottom,rear_panel,solid=False),shade(o.outer_color,.18))
        # Fine facing edges are clipped to the lobe's own cloth, including
        # vents. Sample the full line so it never bridges a cutout.
        for offset in (-9., 9.):
            points = [(center(y)+sign*offset,y) for y in
                      (lerp(top+.015*fig.T,bottom-.028*fig.T,i/24) for i in range(25))]
            runs = []
            for a,y in points:
                if inside(a,y)>0:
                    runs.append((a,y))
                elif runs:
                    if len(runs)>1:
                        surface_polyline(ctx,pt,shell,runs,shade(o.outer_color,.32),FINE*.72)
                    runs=[]
            if len(runs)>1:
                surface_polyline(ctx,pt,shell,runs,shade(o.outer_color,.32),FINE*.72)
        # Welt pocket on the thigh piece, not a decal floating over a knee.
        cy=fig.y_belt+.16*length
        a=sign*50.
        points=[(a-sign*9.,cy-.018*fig.T),(a+sign*11.,cy+.018*fig.T)]
        if all(inside(x,y)>0 for x,y in points):
            surface_polyline(ctx,pt,shell,points,shade(o.outer_color,.40),FINE*2.2)
            surface_polyline(ctx,pt,shell,[(x,y-.017*fig.T) for x,y in points],contrast,FINE*.8)
    if o.outer == 'coat' and o.outer_finish == 'ceremonial_delta':
        # Angular embroidery belongs to individual cloth pieces. Keep the
        # hem motifs wholly below the articulated knee overlap, rather than
        # trying to register a single gold line across two moving pieces.
        def inside_delta(a,y):
            return min(half(a,y),margin(a,y) if margin else 1.,y-top,bottom-y)
        if bottom >= hem-1e-6:
            base=hem-.078*fig.T
            rise=max(0., min(.31*(hem-fig.y_belt),base-top-.10*fig.T))
            if rise>.10*fig.T:
                for center in (sign*52.,sign*133.):
                    for width,height,stroke in ((31.,rise,1.7),(20.,rise*.70,1.15)):
                        points=[(center-width,base),(center,base-height),(center+width,base)]
                        if all(inside_delta(a,y)>0 for a,y in points):
                            surface_polyline(ctx,pt,shell,points,contrast,FINE*stroke)
        # Paired placket lines, following their respective coat panels.
        for center in (sign*(15. if margin else 5.),):
            points=[(center,lerp(top+.012*fig.T,bottom-.028*fig.T,i/20)) for i in range(21)]
            if all(inside_delta(a,y)>0 for a,y in points):
                surface_polyline(ctx,pt,shell,points,contrast,FINE*.9)
    if o.outer == 'coat' and o.outer_finish in ('woven_delta', 'mantled_delta'):
        # A broad woven border, clipped to its own cloth and vent. Keep
        # motifs on one panel so articulation cannot break a triangle.
        cloth = o.trim_color or shade(o.outer_color,.35)
        def inside(a,y):
            return min(half(a,y),margin(a,y) if margin else 1.,y-top,bottom-y)
        if o.outer_finish == 'mantled_delta':
            # A contrasting back/side mantle lining on the actual coat
            # lobes. No floating cape sheet or seam bridging moving legs.
            def mantle(a,y):
                edge=lerp(72.,59.,smoothstep(fig.y_belt,hem,y))
                return min(inside(a,y),(abs(wrap180(a))-edge)*.2)
            pt.flat(loft_region(ctx.view,shell,top,bottom,mantle,solid=False),cloth)
            # Keep the gold edge independent of the panel/vent boundary.
            def edging(a,y):
                edge=lerp(72.,59.,smoothstep(fig.y_belt,hem,y))
                return min(inside(a,y),1.8-abs(abs(wrap180(a))-edge))
            pt.flat(loft_region(ctx.view,shell,top,bottom,edging,solid=False),contrast)
        start=max(top,hem-.14*fig.T)
        if bottom>start:
            def border(a,y):return min(inside(a,y),y-start)
            pt.flat(loft_region(ctx.view,shell,start,bottom,border,solid=False),cloth)
            for f in (.13,.028):
                cy=hem-f*fig.T
                def edging(a,y):return min(border(a,y),.009*fig.T-abs(y-cy))
                if start<cy<bottom:
                    pt.flat(loft_region(ctx.view,shell,start,bottom,edging,solid=False),contrast)
            for a in (sign*28.,sign*55.,sign*82.,sign*109.,sign*136.,sign*163.):
                cy=hem-.064*fig.T
                def motif(x,y):
                    u=wrap180(x-a)/8.
                    v=(cy-y)/(.048*fig.T)
                    return min(border(x,y),v+.32,1.-v-abs(u))
                pt.flat(loft_region(ctx.view,shell,start,bottom,motif,solid=False),contrast)
        # Wide facings are set into the hanging panels; clip their edges
        # exactly as the cloth, including where a vent widens.
        def facing(a,y):
            c=sign*lerp(24.,36.,smoothstep(fig.y_belt,hem,y))
            return min(inside(a,y), (7.-abs(wrap180(a-c)))*.2, start-y)
        if start>top:
            pt.flat(loft_region(ctx.view,shell,top,start,facing,solid=False),cloth)
    if bottom >= hem-1e-6:
        y = hem-.055*fig.T
        if y > top:
            def band(a,z):
                return min(half(a,z), margin(a,z) if margin else 1.,
                           .012*fig.T-abs(z-y))
            pt.flat(loft_region(ctx.view,shell,y-.014*fig.T,y+.014*fig.T,band,solid=o.outer!='apron'),contrast)
            if o.outer_finish=='embroidered':
                for a in ([sign*30.] if o.outer=='apron' else [sign*x for x in (28.,68.,108.,148.)]):
                    cy=y-.040*fig.T
                    points=[(a-6.,cy),(a,cy-.027*fig.T),(a+6.,cy),(a,cy+.027*fig.T),(a-6.,cy)]
                    inside = margin is None or all(margin(x,z)>0 for x,z in points)
                    if cy-.027*fig.T > top and inside:
                        surface_polyline(ctx,pt,shell,points,contrast,FINE*.78)


def _hanging_woven_finish(ctx, pt, lo, top, hem, margin):
    """Unbroken woven trim on a full-width hanging panel."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    cloth = o.trim_color or shade(o.outer_color,.35)
    gold = o.accent_color
    start = max(top, hem-.14*fig.T)
    def inside(a,y):
        return min(margin(a,y),y-top,hem-y)
    if o.outer_finish == 'mantled_delta':
        def mantle(a,y):
            edge = lerp(72.,59.,smoothstep(top,hem,y))
            return min(inside(a,y),(abs(wrap180(a))-edge)*.2)
        pt.flat(loft_region(ctx.view,lo,top,hem,mantle),cloth)
        for sign in (-1.,1.):
            def edging(a,y):
                edge = lerp(72.,59.,smoothstep(top,hem,y))
                return min(inside(a,y),1.7-abs(wrap180(a-sign*edge)))
            pt.flat(loft_region(ctx.view,lo,top,hem,edging),gold)
    for sign in (-1.,1.):
        def facing(a,y):
            c = sign*lerp(24.,36.,smoothstep(top,hem,y))
            return min(inside(a,y),(6.-abs(wrap180(a-c)))*.2,start-y)
        pt.flat(loft_region(ctx.view,lo,top,start,facing),cloth)
    pt.flat(loft_region(ctx.view,lo,start,hem,margin),cloth)
    for cy in (start+.012*fig.T, hem-.025*fig.T):
        def line(a,y):
            return min(margin(a,y),.008*fig.T-abs(y-cy))
        pt.flat(loft_region(ctx.view,lo,cy-.012*fig.T,cy+.012*fig.T,line,step=.12),gold)
    # Use full surface-projected triangles, not tiny angular slices whose
    # samples can merge with an adjacent motif or cross the center seam.
    low=hem-.043*fig.T
    high=start+.033*fig.T
    for centre in range(-180,180,24):
        points=((centre-7.,low),(centre,high),(centre+7.,low))
        if all(margin(a,y)>0. and ctx.view.facing(a)>.17 for a,y in points):
            pt.flat([[ctx.p(lo.point(a,y,.04*fig.k)) for a,y in points]],gold)


def _open_join_ink(ctx, pt, loft, y0, y1, margin, *, omit, solid=False):
    """Ink the boundary of a garment panel except its sewn attachment ring.

    The closed fill still reaches the join.  Adjacent articulated parts can
    overlap here without painting a transverse silhouette stroke at the waist.
    Only edges belonging to the sampled end ring are omitted; the two cut
    edges, hem and outer contour keep the normal silhouette weight.
    """
    y = y0 if omit == 'top' else y1
    def key(p):
        return (round(p[0], 5), round(p[1], 5))
    end = {key(p) for r in ring_runs(ctx.view, loft, y, margin, solid=solid) for p in r.pts}
    polys = loft_region(ctx.view, loft, y0, y1, margin, solid=solid)
    for poly in polys:
        closed = poly+[poly[0]]
        # Rotate the edge traversal to start at an omitted edge so the
        # remaining continuous outline doesn't acquire spurious round joins.
        cut = [i for i,(a,b) in enumerate(zip(closed,closed[1:])) if key(a) in end and key(b) in end]
        if not cut:
            pt.line(closed, INK, 2*style().outline, smooth=False, fixed=True, cap='butt')
            continue
        start = (cut[0]+1)%len(poly)
        run = [poly[start]]
        for j in range(len(poly)):
            i = (start+j)%len(poly); b = poly[(i+1)%len(poly)]
            if i in cut:
                pt.line(run, INK, 2*style().outline, smooth=False, fixed=True, cap='butt')
                run = [b]
            else:
                run.append(b)
        pt.line(run, INK, 2*style().outline, smooth=False, fixed=True, cap='butt')
    return polys


def outer_lower_loft(ctx, *, base=None):
    """The lower outer garment's fitted rest surface, before articulation."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    flare = {"robe": 1.3, "coat": 1.2, "apron": 1.0, "cardigan": 1.1,
             "jacket": 1.05, "vest": 1.0}.get(o.outer, 1.1)
    if o.outer != "apron":
        flare += .55*o.outer_flare
    return skirt_loft(fig,fig.y_belt,ctx.plan['outer_hem'],.55*fig.k,flare,
                      base=outer_shell(ctx) if base is None else base)


def waist_contact_surface(ctx, y):
    """Rest garment surface at the flank, shared with the coat painter.

    Intended for a hand-on-waist pose, not collision with moving cloth,
    pockets, belts, bags, or other accessories. Clamp to the garment's
    height span. Wraps and aprons do not have a full flank shell and are
    deliberately unsupported by this helper.
    """
    from .drape import formal_coat_release, hanging_enabled, hanging_loft, sewn_open_coat
    fig, o = ctx.fig, ctx.fig.spec.outfit
    if o.outer in ('kimono','apron'):
        raise ValueError('waist contact does not yet support wraps or aprons')
    hem = ctx.plan['outer_hem']
    if o.outer in ('coat','jacket','cardigan','robe','vest','field_jacket') and y <= hem:
        shell = outer_shell(ctx)
        if y >= fig.y_belt and sewn_open_coat(o):
            shell = formal_coat_release(ctx)
        else:
            torso_bottom = (min(hem,fig.y_belt+.06*fig.T)
                            if hem>fig.y_crotch-.05*fig.T else min(hem,fig.y_crotch))
            if y > torso_bottom and hem > torso_bottom+.02*fig.T:
                shell = outer_lower_loft(ctx,base=shell)
                if hanging_enabled(o):
                    shell = hanging_loft(fig,shell)
        return shell, max(shell.top,min(shell.bottom,y))
    _, shell = fitted_top(ctx)
    return shell, max(shell.top,min(shell.bottom,ctx.plan['top_hem']-.2*fig.k,y))


def standing_collar_surface(fig, shell, edge, *, rise=.135):
    """A stiff open stand, with a free raised rim and a sewn lower edge.

    The upper lip is wider than the throat: this is cloth standing away
    from the neck, not a second skin tube. Keep the attachment ring on the
    coat exactly, so the collar follows the torso in every facing.
    """
    T, k = fig.T, fig.k
    top = max(fig.neck.top, fig.y_nb-rise*T)
    base = fig.y_nb+.048*T
    neck = fig.neck.section(top)
    # Slight outward roll at the free edge; more fitted near the root.
    high = smoothstep(.052,.135,rise)
    lip = replace(neck, y=top, rx=neck.rx+lerp(1.05,2.75,high)*k,
                  rzf=neck.rzf+lerp(.95,2.0,high)*k,
                  rzb=neck.rzb+lerp(.95,1.55,high)*k,sq=lerp(2.,2.65,high))
    mid_y = lerp(top,fig.y_nb,.65)
    r = fig.neck.section(mid_y)
    mid = replace(r,y=mid_y,rx=r.rx+1.15*k,rzf=r.rzf+1.05*k,rzb=r.rzb+1.05*k)
    root = shell.section(base)
    shoulder = shell.section(fig.y_nb)
    collar = Loft([lip,mid,shoulder,root],shape_preserving=True)
    base_angle = edge(base)
    top_angle = min(82.,max(49.,base_angle+17.))
    def gap(y):
        return lerp(top_angle,base_angle,(y-top)/(base-top))
    def rim(a):
        # Pointed raised front corners; lower nape so the collar does not
        # swallow the hair. Use the same profile for all directions.
        aa=abs(wrap180(a))
        return top+.022*T*smoothstep(80.,180.,aa)
    def margin(a,y):
        return min((abs(wrap180(a))-gap(y))*.2,y-rim(a))
    return collar,margin,rim,gap


def standing_collar(ctx, pt, shell, edge, color, trim, *, rise=.135, lining=None):
    """Render an open collar's outer wall and optional interior separately.

    The inside wall belongs behind the neck; the outside wall belongs in
    front of the rotating neck sleeve. No head-bone artwork is required.
    """
    fig=ctx.fig; k=fig.k
    collar,margin,rim,gap=standing_collar_surface(fig,shell,edge,rise=rise)
    top,base=collar.top,collar.bottom
    if lining is not None:
        # Opposite visible arc, projected back into the original camera.
        # Reversing pitch as well as yaw preserves projected height.
        other=replace(ctx.view,yaw=ctx.view.yaw+180.,pitch=-ctx.view.pitch)
        inside=collar.shell(-.20*k)
        polys=loft_region(other,inside,top,base,margin,step=.20*k)
        lining.region([[(-x,y) for x,y in poly] for poly in polys],
                      shade(color,.38),outline=FINE*.90)
    polys = _open_join_ink(ctx,pt,collar,top,base,margin,omit='bottom')
    pt.flat(polys,light(color,.06))
    pt.flat(loft_region(ctx.view,collar,top,base,
                        lambda a,y:min(margin(a,y), (abs(wrap180(a))-95.)*.16),step=.22*k),
            shade(color,.19))
    # A small dark inside lip and a crisp stitched rim show the thickness
    # of the folded cloth. Do not trace the attachment ring as a necklace.
    pt.flat(loft_region(ctx.view,collar,top,base,
        lambda a,y:min(margin(a,y),rim(a)+.52*k-y),step=.16*k),shade(color,.27))
    for sign in (-1.,1.):
        angles=[gap(top)+(180.-gap(top))*i/48 for i in range(49)]
        surface_polyline(ctx,pt,collar,[(sign*a,rim(a)+.12*k) for a in angles],trim,FINE*1.15)
        ys=[lerp(top+.14*k,base,i/32) for i in range(33)]
        surface_polyline(ctx,pt,collar,[(sign*gap(y),y) for y in ys],trim,FINE*1.15)


def standing_collar_parts(ctx, shell, edge, color, trim, *, feature, rise=.135,
                          name='torso__outer_collar'):
    """Keep the collar attached to the garment, on either side of the neck."""
    front, back=ctx.new(),ctx.new()
    standing_collar(ctx,front,shell,edge,color,trim,rise=rise,lining=back)
    return [Part(name+'_lining','torso',25.8,back.els,'Collar interior',
                 feature=feature,depth_layer='fixed'),
            Part(name,'torso',35.0,front.els,'Raised coat collar',
                 feature=feature,depth_layer='fixed')]



def lapel_fold_surface(fig, shell, edge, width, top, bottom):
    """Lift the folded facing away from the original cloth surface.

    The roll is thickest beside the opening, tapers to the outer edge and
    disappears with the point of the lapel. Retain the original fitted
    profile and any existing anatomical relief instead of resampling it.
    """
    k=fig.k
    def relief(a,y):
        if not top <= y <= bottom:
            return 0.
        w=width(y)
        if w <= 0.:
            return 0.
        lo,hi=edge(y),edge(y,w)
        if hi-lo < 1e-6:
            return 0.
        u=(abs(wrap180(a))-lo)/(hi-lo)
        return (.72*k*smoothstep(0.,1.6*k,w)*smoothstep(-.30,.10,u)
                *(1.-smoothstep(.18,1.,u)))
    return GarmentLoft([r.y for r in shell.keys],shell.section,
                       [*shell.bumps,relief],shell.forward_bumps)


def _formal_facings(ctx, pt, shell, edge, color, bottom):
    """Deep contrasting notched lapels, gold edge and subtle princess seams.

    Widths are measured in centimetres across the actual outer shell. This
    is a finish, independent of the actor and of the coat's motion system.
    """
    fig=ctx.fig; T=fig.T; k=fig.k; gold=fig.spec.outfit.accent_color
    top=fig.y_nb+.25*k
    tip=min(bottom-.04*T,fig.y_under+.10*T)
    knots=((0.,1.05),(.19,4.25),(.33,3.55),(.40,1.95),(.48,5.0),(.66,3.5),(1.,.12))
    def width(y):
        t=max(0.,min(1.,(y-top)/(tip-top)))
        for (a,x),(b,z) in zip(knots,knots[1:]):
            if t<=b:return lerp(x,z,(t-a)/(b-a))*k
        return .12*k
    def facing(a,y):
        a=abs(wrap180(a))
        return min(a-edge(y),edge(y,width(y))-a)*.2
    folded=lapel_fold_surface(fig,shell,edge,width,top,tip)
    pt.flat(loft_region(ctx.view,folded,top,tip,facing,step=.18*k),shade(color,.26))
    ys=sorted({lerp(top,tip,i/36) for i in range(37)}|{lerp(top,tip,u) for u,_ in knots})
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,folded,[(sign*edge(y,max(.08*k,width(y)-.28*k)),y) for y in ys],gold,FINE*1.10)
        # The straight placket begins where the lapel ends. A second gold
        # stripe inside the lapel would obscure the notch at sprite scale.
        surface_polyline(ctx,pt,shell,[(sign*edge(y,.28*k),y) for y in (lerp(tip,bottom,i/24) for i in range(25))],gold,FINE*1.10)
        # A cropped coat may end above the anatomical waist. Keep the
        # tailoring seam on the cloth rather than drawing onto bare skin.
        seam_end = bottom-.03*T
        landmarks = [(64.,fig.y_chest),(56.,fig.y_under),(51.,fig.y_waist)]
        seam = [(sign*a,y) for a,y in landmarks if y < seam_end]
        if seam:
            seam.append((sign*58.,seam_end))
            surface_polyline(ctx,pt,shell,seam,shade(color,.30),FINE*.52)


def open_hanging_outer_parts(ctx: Ctx, feature: str, loft: Loft, hem: float, color: str,
                             *, resolved=None, frock_sweep=0.) -> List[Part]:
    """Waist-hung open coat, with two fronts and a continuous back.

    A solid projection of both fronts together bridges the opening. Keep
    the two fronts separate and put the far-facing pieces behind the legs.
    All trim rides the same authored panel and its waist attachment.
    """
    from .drape import PANEL_BONES, hanging_loft, sewn_open_coat

    fig, o = ctx.fig, ctx.fig.spec.outfit
    lo = hanging_loft(fig, loft)
    top = fig.y_belt
    formal = o.outer_finish == 'formal_piped'
    tailored = sewn_open_coat(o)
    if tailored:
        from .drape import tailored_hanging_loft
        lo = resolved if resolved is not None else tailored_hanging_loft(fig,loft,outer_shell(ctx))
    pivot_ring = lo.section(top)
    pivot = ctx.p((pivot_ring.cl, top, pivot_ring.cz))
    if o.outer_finish == "frock_coat":
        from .suit import frock_opening
        edge = frock_opening(fig, lo, sweep=frock_sweep)
    else:
        edge = opening_edge(fig, lo, 16.+o.outer_open_angle, 0.)
    def open_edge(y):
        if not tailored:
            return edge(y) + 25.*smoothstep(top, hem, y)
        # A swept upper placket overlaps the lower panel by .06 T.
        # Keep the same opening through that join before releasing the hem.
        start = top + (.06 if frock_sweep else .045)*fig.T
        u = max(0., min(1., (y-start)/max(hem-start, 1e-6)))
        # A period coat should leave the waist cleanly, then fall in a
        # straighter diagonal toward the hem. A pure smoothstep makes the
        # front edge look pinched at the belly and kicked out below.
        release = 6.*smoothstep(0., .18, u) + 18.*u
        return edge(y) + release
    result = []
    for name, center, front, side in (("right", -65., True, -1.),
                                     ("left", 65., True, 1.),
                                     ("back", 180., False, 0.)):
        bone = PANEL_BONES[0 if front else 1]
        def margin(a, y):
            angle = wrap180(a)
            if front:
                return min(side*angle-open_edge(y), 116.-side*angle)*.2
            return (abs(angle)-96.)*.2
        near = ctx.view.facing(center) >= 0.
        pt = ctx.new()
        # Solid per piece, never the union of the two open fronts.
        polys = loft_region(ctx.view, lo, top, hem, margin, solid=True)
        if tailored:
            polys=_open_join_ink(ctx,pt,lo,top,hem,margin,omit='top',solid=True)
        pt.region(polys, color if near else shade(color,.24),ink=not tailored)
        if near:
            if tailored:
                st=style()
                pt.flat(column_bands(ctx.view,lo,top,hem,margin,side="left",
                                     frac=.12*st.shade_band,cap=2.5*st.shade_band,
                                     width_scale=lambda t:smoothstep(0.,.12,t)),shade(color,.18))
                pt.flat(column_bands(ctx.view,lo,top,hem,margin,side="right",
                                     frac=.55*st.rim,cap=1.15*fig.k,
                                     width_scale=lambda t:smoothstep(.02,.16,t)*(1.-smoothstep(.78,1.,t))),
                        light(color,.12))
            else:
                shaded_region(ctx, pt, lo, top, hem, color, margin,
                              ink=False, lit=True, shade_frac=.12)
        if o.outer_stain_color and o.outer_stain_amount > 0 and near:
            # The stains are material markings on this panel, not decals
            # painted over the character in screen coordinates. Fixed seed
            # positions preserve their continuity through a turnaround.
            import random
            rng=random.Random(fig.spec.seed+int(center+180)*37)
            count=max(1,round(14*o.outer_stain_amount))
            for _ in range(count):
                az=rng.uniform(34.,86.)*side if front else rng.uniform(125.,235.)
                yy=lerp(top,hem,rng.uniform(.52,.93))
                rx=rng.uniform(1.5,7.5)*(.65+.35*o.outer_stain_amount)
                ry=rng.uniform(.012,.045)*fig.T
                phase=rng.uniform(0.,6.283)
                def stain(a,y):
                    u=wrap180(a-az)/rx; v=(y-yy)/ry
                    theta=math.atan2(v,u)
                    rim=1.+.13*math.sin(3*theta+phase)+.08*math.cos(5*theta-phase)
                    return min(margin(a,y),rim-u*u-v*v)
                pt.flat(loft_region(ctx.view,lo,max(top,yy-1.2*ry),min(hem,yy+1.2*ry),stain,step=max(.14,ry/5)),
                        mix(color,o.outer_stain_color,rng.uniform(.36,.68)))
        if o.outer_finish == "lab_coat" and front and near:
            # Open sewn patch pockets stay on their actual moving coat panel.
            lab_patch_pocket(ctx,pt,lo,side*52.,top+.07*fig.T,top+.31*fig.T,margin,color)
        if o.outer_finish == "lab_coat" and not front and near:
            surface_polyline(ctx,pt,lo,[(180.,lerp(top+.02*fig.T,hem-.02*fig.T,i/24)) for i in range(25)],shade(color,.28),FINE*.8)
        if o.outer_finish in ("piped", "formal_piped"):
            # The visible hem stripe is a narrow band of cloth, not a
            # straight screen-space segment spanning the opening.
            pt.flat(loft_region(ctx.view,lo,hem-(.027 if formal else .017)*fig.T,hem-.004*fig.T,
                                margin,solid=True),o.accent_color)
            if formal:
                # Quiet long panels give the coat a tailored rather than
                # tubular read. Clip to the actual visible panel.
                for a in ((side*73.,) if front else (-150.,150.)):
                    points=[(a,lerp(top+.12*fig.T,hem-.045*fig.T,i/30)) for i in range(31)]
                    surface_polyline(ctx,pt,lo,points,shade(color,.25),FINE*.55)
            if front:
                ys = [lerp(top if formal else top+.004*fig.T,hem-.009*fig.T,i/40) for i in range(41)]
                # The cut edge may face away: it still bounds the visible
                # lining of a freely hanging cloth piece.
                if formal:
                    # Offset the piping in physical cm, just like the upper placket.
                    angles=[(side*(edge(y,.28*fig.k)+25.*smoothstep(top+.06*fig.T,hem,y)),y) for y in ys]
                    pt.line([ctx.p(lo.point(a,y,.12*fig.k)) for a,y in angles],o.accent_color,FINE*1.10,smooth=False)
                else:
                    pt.line([ctx.p(lo.point(side*(open_edge(y)+.65),y)) for y in ys],
                            o.accent_color,FINE*1.6,smooth=False)
        z = 32.6 if near else 1.4
        # Rear panel wins the slight overlap in rear views, front panels
        # win in front views. Within a view the ordering is deterministic.
        if near and not front and ctx.view.c < 0.: z += .1
        result.append(Part(bone+'__outer_'+name,bone,z,pt.els,
                           'Open hanging coat '+name,feature=feature,
                           attachment=('pelvis',pivot),depth_layer='fixed'))
        if tailored and front and not near:
            # The far tail's lining belongs behind the legs, but the
            # camera-facing arc of its sewn front is still OUTSIDE the
            # pelvis and trousers. Paint just that arc in front. Sorting
            # the whole tail by its centre azimuth used to cut the far
            # placket off at the waist in oblique views.
            facing = ctx.new()
            visible_polys = loft_region(ctx.view,lo,top,hem,margin)
            if visible_polys:
                facing.flat(visible_polys,shade(color,.12))
                ys=[lerp(top,hem-.009*fig.T,i/40) for i in range(41)]
                angles=[(side*open_edge(y),y) for y in ys]
                for run in surface_line(ctx,lo,angles,out=.0,thresh=.04):
                    facing.line(run,INK,style().outline*1.15,smooth=False,fixed=True)
                if formal:
                    piping=[(side*(edge(y,.28*fig.k)+25.*smoothstep(top+.06*fig.T,hem,y)),y) for y in ys]
                    surface_polyline(ctx,facing,lo,piping,o.accent_color,FINE*1.10)
                    facing.flat(loft_region(ctx.view,lo,hem-.027*fig.T,hem-.004*fig.T,
                                             margin),o.accent_color)
                result.append(Part(bone+'__outer_'+name+'_facing',bone,32.55,facing.els,
                                   'Visible far coat facing',feature=feature,
                                   attachment=('pelvis',pivot),depth_layer='fixed'))
    return result


def hanging_outer_parts(ctx: Ctx, feature: str, loft: Loft, hem: float, color: str) -> List[Part]:
    """Two full-length cloth shells hung at the same waist attachment.

    Paint the farther panel first. At rest, the visible outer surface reads
    as one coat, not two trouser legs. In motion each panel can swing without
    introducing a knee seam or painting a fallback tube on a bare leg.
    """
    from .drape import PANEL_BONES, hanging_loft, panel_margin

    fig, o = ctx.fig, ctx.fig.spec.outfit
    lo = hanging_loft(fig, loft)
    top = fig.y_belt
    ring = lo.section(top)
    pivot = ctx.p((ring.cl, top, ring.cz))
    result = []
    for front, bone in zip((True, False), PANEL_BONES):
        margin = panel_margin(front)
        pt = ctx.new()
        # The whole panel must exist even when it is mostly hidden at rest.
        # Use the same visible surface for the texture and all decoration.
        pt.region(loft_region(ctx.view, lo, top, hem, margin, solid=True), color)
        shaded_region(ctx, pt, lo, top, hem, color, margin, ink=False,
                      lit=True, shade_frac=.12)
        if o.outer_finish in ('woven_delta', 'mantled_delta'):
            _hanging_woven_finish(ctx, pt, lo, top, hem, margin)
        else:
            for side in ('right', 'left'):
                _lower_outer_finish(ctx, pt, lo, side, top, hem, hem, margin)
        # Quiet long folds follow the fall of the fabric, instead of a hard
        # horizontal joint line. Restrict them to the panel and above the hem.
        if o.outer == 'robe' and (o.outer_folds or o.outer_hem_band):
            _robe_skirt_finish(ctx, pt, lo, margin, top, hem, hem)
        fold_end = hem-.17*fig.T
        fold_start = top+.10*(hem-top)
        for centre in () if o.outer_folds else (-47., 0., 47.) if front else (-133., 180., 133.):
            def fold(a, y):
                u = smoothstep(fold_start, fold_end, y)
                width = 2.5+3.0*u
                return min(margin(a,y), y-fold_start, fold_end-y,
                           (width-abs(wrap180(a-centre)))*.20)
            fold_color = o.trim_color if not front and o.outer_finish == 'mantled_delta' and o.trim_color else color
            pt.flat(loft_region(ctx.view, lo, fold_start, fold_end, fold), shade(fold_color,.12))
        # This ordering is independent of the leg depth groups. Both panels
        # cover the legs and remain below the upper coat's waist overlap.
        nearer = (ctx.view.c >= 0.) == front
        z = 32.5 if nearer else 32.0
        result.append(Part(bone+'__outer', bone, z, pt.els, 'Hanging coat panel',
                           feature=feature, attachment=('pelvis', pivot), depth_layer='fixed'))
    return result


def outer_parts(ctx: Ctx, zmap: Dict[str, float], *, frock_sweep=0.) -> List[Part]:
    fig, o, plan = ctx.fig, ctx.fig.spec.outfit, ctx.plan
    if o.outer == "none":
        return []
    if o.outer == "kimono":
        return _kimono_parts(ctx, zmap)
    feature = f"outer:{o.outer}"
    T = fig.T
    t = plan["outer_t"]
    shell = outer_shell(ctx)
    col = o.outer_color
    top = fig.torso.top
    hem = plan["outer_hem"]
    torso_bottom = min(hem, fig.y_belt + 0.06 * T) if hem > fig.y_crotch - 0.05 * T else min(hem, fig.y_crotch)
    pt = ctx.new()
    out: List[Part] = []
    lower_margin = None
    open_lower = False
    edge = None
    workwear = o.outer == "coat" and o.outer_cut == "workwear"
    formal = o.outer == 'coat' and o.outer_open and o.outer_finish == 'formal_piped'
    from .drape import hanging_enabled, sewn_open_coat
    suit = o.outer == "jacket" and o.outer_finish == "three_piece" and o.outer_open and o.top == "shirt" and o.neckline == "collar"
    frock = o.outer == "coat" and o.outer_finish == "frock_coat" and o.outer_open and o.top == "shirt" and o.neckline == "collar"
    if suit and o.outer_length == "hip":
        torso_bottom = hem
    joined = sewn_open_coat(o) and hem>torso_bottom+.02*T
    resolved = None
    if joined:
        from .drape import formal_coat_release
        upper = shell
        resolved = formal_coat_release(ctx)
        # Use the exact same surface for the overlapping torso and panels.
        shell = GarmentLoft(sorted({r.y for r in upper.keys} | {fig.y_belt, torso_bottom}),
                            lambda y: upper.section(y) if y < fig.y_belt else resolved.section(y),
                            upper.bumps,upper.forward_bumps)
    if o.outer == "apron":
        bib = fig.y_chest - 0.04 * T

        def m(a: float, y: float) -> float:
            w = lerp(26.0, 50.0, smoothstep(fig.y_under - 0.05 * T, fig.y_under + 0.05 * T, y))
            return min((w - abs(wrap180(a))) * 0.2, y - bib)

        shaded_region(ctx, pt, shell, bib, torso_bottom, col, m)
        straps = [(-24.0, bib), (-30.0, fig.y_nb + 2.0), (-90.0, fig.y_nb - 0.5), (-150.0, fig.y_nb + 1.0)]
        for sgn in (1.0, -1.0):
            for run in surface_line(ctx, shell, [(sgn * a, y) for a, y in straps], out=0.1, thresh=0.0):
                pt.line(run, INK, 1.25, smooth=True)
                pt.line(run, col, 0.7, smooth=True)
        pt.flat(loft_region(ctx.view, shell, fig.y_belt - 0.025 * T, fig.y_belt + 0.025 * T), shade(col, 0.15))
        if visible(ctx, 180.0, 0.4):
            c = shell.point(180.0, fig.y_belt, 0.5)
            k = 1 if ctx.view.c < 0 else -1
            for dx in (-1.0, 1.0):
                bow = [ctx.p(add3(c, d)) for d in ((0, -0.6, 0), (dx * 3.2 * k, -1.8, 0), (dx * 3.2 * k, 1.6, 0), (0, 0.6, 0))]
                pt.region([bow], col, outline=FINE)
        lower_margin = lambda a, y: (50.0 - abs(wrap180(a))) * 0.2  # noqa: E731
    elif o.outer == "robe":
        shaded_region(ctx, pt, shell, top, torso_bottom, col, None, lit=True)
        line = [(lerp(-34.0, 12.0, i / 10.0), lerp(fig.y_nb + 0.5, fig.y_under, i / 10.0)) for i in range(11)]
        for run in surface_line(ctx, shell, line, out=0.1):
            pt.line(run, INK, FINE * 1.3)
        pt.region(loft_region(ctx.view, shell.shell(0.3), fig.y_belt - 0.04 * T, fig.y_belt + 0.04 * T), o.accent_color, outline=FINE)
    elif o.outer == "field_jacket":
        _field_jacket(ctx, pt, shell, torso_bottom)
    else:
        half, lapel = {"vest": (6.0, 30.0), "jacket": (9.0, 22.0), "coat": (10.0, 24.0), "cardigan": (11.0, 16.0)}[o.outer]
        if suit:
            half, lapel = 21.0, 33.0
        if frock:
            half, lapel = 17.0, 17.0
        if workwear:
            half, lapel = 14.0, 32.0
        if o.outer_drape == "open_hanging":
            half, lapel = 16.0+o.outer_open_angle, 28.0+.25*o.outer_open_angle
        if not o.outer_open and o.outer != "vest":
            half, lapel = 0.0, 18.0 if o.outer != "cardigan" else 12.0
        edge = opening_edge(fig, shell, half, lapel)
        if suit:
            from .suit import jacket_opening
            edge = jacket_opening(fig, shell)
        if frock:
            from .suit import frock_opening
            edge = frock_opening(fig, shell, sweep=frock_sweep)
        if joined:
            _open_join_ink(ctx,pt,shell,top,torso_bottom,opening(edge),omit='bottom')
        if not anterior_form_shading(ctx, pt, shell, col, top, torso_bottom, opening(edge),ink=not joined):
            shaded_region(ctx, pt, shell, top, torso_bottom, col, opening(edge), lit=True,ink=not joined)
        if suit:
            from .suit import inner_parts, jacket_details
            out += inner_parts(ctx, feature, shell)
            _lapels(ctx, pt, shell, edge, col)
            jacket_details(ctx, pt, shell, edge, torso_bottom)
            if fig.anatomical_neck:
                out += standing_collar_parts(ctx,shell,edge,col,shade(col,.30),
                                             feature=feature,rise=.052)
        elif frock:
            from .suit import inner_parts, frock_details, frock_back_tab
            out += inner_parts(ctx, feature, shell, cravat=True)
            _lapels(ctx, pt, shell, edge, col)
            frock_details(ctx, pt, shell, edge, torso_bottom)
            frock_back_tab(ctx,pt,shell)
            out += standing_collar_parts(ctx,shell,edge,col,light(col,.28),feature=feature)
        elif formal:
            _formal_facings(ctx,pt,shell,edge,col,torso_bottom)
        elif workwear:
            _workcoat_details(ctx, pt, shell, edge, col, torso_bottom)
        elif o.outer in ("jacket", "coat") and lapel:
            _lapels(ctx, pt, shell, edge, col)
        if not o.outer_open and o.outer != "vest":
            _buttons(ctx, pt, shell, [3.0], fig.y_chest, torso_bottom - 0.06 * T, 4 if o.outer != "cardigan" else 5, light(col, 0.35))
        elif o.outer in ("vest", "cardigan"):
            _buttons(ctx, pt, shell, [-(half + 2.5)], fig.y_chest + 0.05 * T, torso_bottom - 0.04 * T, 4, light(col, 0.4))
        open_lower = (o.outer_open or o.outer == "vest") and o.outer != "robe"
        # The lower panels use the same opening width as the torso.
    if o.outer_finish == "lab_coat" and edge is not None:
        lab_patch_pocket(ctx,pt,shell,-47.*ctx.view.lateral,fig.y_chest+.015*T,fig.y_chest+.15*T,opening(edge),col,
                         tools=o.pocket_contents == "lab_tools")
    if not formal and not frock:
        _outer_finish(ctx,pt,shell,top,torso_bottom,edge)
    out.append(Part("torso__outer", "torso", 33.0, pt.els, "Outer", feature=feature))
    if o.outer in SLEEVED:
        add, wide = outer_sleeve_fit(ctx)
        out += sleeve_parts(ctx, "outer", feature, o.robe_sleeve_reach if o.outer == "robe" else 1.0, add, col, zmap,
                            cuff=o.outer in ("coat", "jacket", "field_jacket"), wide=wide)
    if hem > torso_bottom + 0.02 * T:
        lo = outer_lower_loft(ctx,base=shell)
        if open_lower:
            lower_margin = opening(opening_edge(fig, lo, half, 0.0))
        if o.outer == "coat" and o.outer_vent > 0.0:
            vent = coat_vent_margin(fig, hem)
            lower_margin = all_of(lower_margin, vent) if lower_margin else vent

        def extra(p: Paint, side: str) -> None:
            if o.outer == "robe":
                p.region(loft_region(ctx.view, lo.shell(0.3), fig.y_belt - 0.04 * T, fig.y_belt + 0.04 * T, half_of(side)),
                         o.accent_color, outline=FINE)

        # An apron is a front panel only: drawn whole it would show on the back.
        def finish(p: Paint, side: str, a: float, b: float) -> None:
            if o.outer == "robe":
                _robe_skirt_finish(ctx, p, lo, half_of(side), a, b, hem)
            _lower_outer_finish(ctx,p,lo,side,a,b,hem,lower_margin)

        from .drape import hanging_enabled

        if hanging_enabled(o):
            if o.outer_drape == "open_hanging":
                out += open_hanging_outer_parts(ctx, feature, lo, hem, col, resolved=resolved, frock_sweep=frock_sweep)
            else:
                out += hanging_outer_parts(ctx, feature, lo, hem, col)
            return out
        out += lobe_parts(ctx, "outer", feature, lo, fig.y_belt, hem, col, lower_margin, z=(32.0, 32.5), extra=extra,
                          solid=o.outer != "apron", piece_extra=finish if o.outer_finish != "plain" or o.outer == "robe" and (o.outer_folds or o.outer_hem_band) else None)
        out += drape_parts(ctx, "outer", feature, zmap)
    return out


def _lapels(ctx: Ctx, pt: Paint, shell: Loft, edge, color: str) -> None:
    """Turned-back collar and notched lapels fitted to the opening.

    A jacket has a shorter, sharper lapel; a coat has a wider facing.
    Width is measured on the actual shell, not fixed screen coordinates.
    """
    fig = ctx.fig
    top, bottom = fig.y_nb + .4*fig.k, fig.y_chest + .12*fig.T
    peak = fig.y_sh + .055*fig.T
    if fig.anatomical_neck:
        # One coherent collar/facing with a visible gorge and notch. Keep
        # the inner edge on the opening so no cloth covers the undershirt.
        broad = fig.spec.outfit.outer == "coat"
        bottom = fig.y_chest + (.17 if broad else .10)*fig.T
        span = bottom-top
        knots = ((0., 1.45),(.20, 4.15),(.32, 3.85),(.38, 1.55),
                 (.43, 5.35),(.62, 4.05),(1., 0.))
        scale = fig.k*(1.12 if broad else 1.)
        def inset(y):
            u = max(0.,min(1.,(y-top)/span))
            for (a,x),(b,z) in zip(knots,knots[1:]):
                if u <= b:
                    return lerp(x,z,(u-a)/(b-a))*scale
            return 0.
    else:
        def inset(y):
            if y < peak:
                return lerp(.8,2.7,smoothstep(top,peak,y))*fig.k
            return 2.7*fig.k*(1.-smoothstep(peak,bottom,y))

    def facing(a,y):
        al = abs(wrap180(a))
        return min(al-edge(y),edge(y,inset(y))-al)*.2

    folded=(lapel_fold_surface(fig,shell,edge,inset,top,bottom)
            if fig.anatomical_neck else shell)
    pt.flat(loft_region(ctx.view,folded,top,bottom,facing,step=.18*fig.k),
            light(color,.17) if fig.anatomical_neck else shade(color,.09))
    if fig.anatomical_neck:
        # A darker roll next to the opening and a broad lit folded face.
        def roll(a,y):
            return min(facing(a,y),(edge(y,inset(y)*.24)-abs(wrap180(a)))*.2)
        pt.flat(loft_region(ctx.view,folded,top,bottom,roll,step=.18*fig.k),shade(color,.12))
    for sign in (-1.,1.):
        ys = [lerp(top,bottom,i/28.) for i in range(29)]
        if fig.anatomical_neck:
            ys = sorted(set(ys+[top+u*(bottom-top) for u,_ in knots]))
        for run in surface_line(ctx,folded,[(sign*edge(y,inset(y)),y) for y in ys],out=.06*fig.k,thresh=.12):
            pt.line(run,shade(color,.47) if fig.anatomical_neck else shade(color,.32),
                    FINE*1.18 if fig.anatomical_neck else FINE*.87,smooth=False)
        if fig.anatomical_neck:
            # A short gorge seam separates the collar from the lapel.
            y = lerp(top,bottom,.38)
            pts = [(sign*edge(y,inset(y)*i/8.),y) for i in range(9)]
            for run in surface_line(ctx,folded,pts,out=.08*fig.k,thresh=.14):
                pt.line(run,shade(color,.45),FINE*.95,smooth=False)
            # Highlight just inside the free lapel edge, stopping short of
            # its taper. A selective edge, not another full black border.
            ys=[lerp(top,bottom,i/32.) for i in range(14,30)]
            surface_polyline(ctx,pt,folded,[(sign*edge(y,inset(y)*.84),y) for y in ys],
                             light(color,.27),FINE*.66)



def _workcoat_details(ctx: Ctx, pt: Paint, shell: Loft, edge, color: str, bottom: float) -> None:
    """Tailored canvas facings, topstitching and a tool pocket on one surface.

    All landmarks are heights and surface angles, so a seam cannot drift
    from the garment as its chest depth or camera direction changes.
    """
    fig, T, k = ctx.fig, ctx.fig.T, ctx.fig.k
    top = fig.y_nb + .4*k
    tip = fig.y_under + .025*T
    seam = light(color,.25) if fig.spec.family == "void" else shade(color,.40)
    stitch = light(color,.24)
    facing_col = light(color,.10)
    # Width of the collar, notch, lower lapel and tapered tip in cm.
    # A single piece returns to the opening at the tip.
    knots = ((top,.8*k), (fig.y_sh-.02*T,3.5*k),
             (fig.y_sh+.075*T,2.1*k), (fig.y_sh+.105*T,3.5*k),
             (fig.y_sh+.21*T,3.0*k), (tip,0.0))

    def width(y):
        for (a,x),(b,z) in zip(knots,knots[1:]):
            if y <= b:
                return lerp(x,z,max(0.,min(1.,(y-a)/max(1e-6,b-a))))
        return 0.

    def margin(a,y):
        aa=abs(wrap180(a))
        return min(aa-edge(y),edge(y,width(y))-aa)*.2

    pt.flat(loft_region(ctx.view,shell,top,tip,margin),facing_col)
    ys=sorted({y for y,_ in knots}|{lerp(top,tip,i/24) for i in range(25)})
    for sign in (-1.,1.):
        # Outer fold edge, followed by a narrow inset topstitch. Do not
        # draw a second independent lapel on top of the already-cut coat.
        for run in surface_line(ctx,shell,[(sign*edge(y,width(y)),y) for y in ys],out=.045,thresh=.13):
            pt.line(run,seam,FINE*.95,smooth=False)
        for run in surface_line(ctx,shell,[(sign*edge(y,max(0.,width(y)-.32*k)),y) for y in ys[1:-2]],out=.07,thresh=.16):
            pt.line(run,stitch,FINE*.52,smooth=False)
        # The opening is reinforced below the lapel. The line ends under
        # the belt, rather than tracking an arbitrary chest silhouette.
        yy=[lerp(tip,bottom-.025*T,i/14) for i in range(15)]
        for run in surface_line(ctx,shell,[(sign*edge(y,.55*k),y) for y in yy],thresh=.15):
            pt.line(run,stitch,FINE*.75)
        # Side seam and the small fold of surplus cloth above the belt.
        ys2=[lerp(fig.y_under+.015*T,fig.y_belt-.025*T,i/14) for i in range(15)]
        for run in surface_line(ctx,shell,[(sign*lerp(85.,73.,i/14),y) for i,y in enumerate(ys2)],thresh=.18):
            pt.line(run,seam,FINE*.75)
        _cloth_fold(ctx,pt,shell,fig.y_under+.02*T,fig.y_belt-.015*T,
                    sign*59,sign*43,4.8,color,.65)
        _cloth_fold(ctx,pt,shell,fig.y_waist-.045*T,fig.y_belt-.012*T,
                    sign*119,sign*108,4.2,color,.48)

    # A small patch pocket with its flap is attached to the right front
    # panel. Its own angle reverses in mirrored art, not its anatomical side.
    center=-47.*ctx.view.lateral
    y0,y1=fig.y_under-.015*T,fig.y_under+.135*T
    if visible(ctx,center,.16):
        if fig.spec.outfit.outer_finish == "utility":
            _utility_pocket(ctx,pt,shell,center,y0,y1,y0,y1,13.5,.059*T,opening(edge),color,taper=.94)
        else:
            pocket=all_of(opening(edge),_box(center,13.,y0,y1))
            pt.region(loft_region(ctx.view,shell,y0,y1,pocket),shade(color,.10),outline=FINE*.65)
            flap_end=y0+.047*T
            flap=all_of(opening(edge),_box(center,14.5,y0-.010*T,flap_end))
            pt.region(loft_region(ctx.view,shell,y0-.010*T,flap_end,flap),light(color,.12),outline=FINE*.65)
            yy=[lerp(flap_end+.012*T,y1-.012*T,i/8) for i in range(9)]
            for sign in (-1.,1.):
                for run in surface_line(ctx,shell,[(center+sign*10.4,y) for y in yy],thresh=.14):
                    pt.line(run,stitch,FINE*.52)
            pt.dot(ctx.p(shell.point(center,flap_end-.012*T,.18*k)),.46*k,
                   '#e9e9e9' if fig.spec.family == 'void' else '#b58a4b')
        if fig.spec.outfit.outer_finish == "utility":
            # Pencil clipped into the chest pocket, following the coat's
            # projected surface (including the mirrored anatomical side).
            a = center + 4.*ctx.view.lateral
            bottom_y = y0 + .006*T
            top_y = y0 - .113*T
            pts = [(a,top_y),(a,bottom_y)]
            for run in surface_line(ctx,shell,pts,out=.34*k,thresh=.16):
                pt.line(run,INK,1.2*k)
                pt.line(run,"#d4a350",.77*k)
            for run in surface_line(ctx,shell,[(a,top_y),(a,top_y+.021*T)],out=.36*k,thresh=.16):
                pt.line(run,"#e7c8aa",.85*k)
            for run in surface_line(ctx,shell,[(a,top_y+.025*T),(a,bottom_y+.016*T)],out=.52*k,thresh=.16):
                pt.line(run,"#c9b7a2",FINE*1.15)


    # Back yoke and center seam are placed on the rear surface, including
    # the oblique rear views. Stitch marks follow the same curve.
    for offset,col,line_w in ((0.,seam,FINE*.92),(.48*k,stitch,FINE*.60)):
        rear=[(a,fig.y_sh+(.16+.065*math.sin(math.radians(a-90)))*T+offset)
              for a in range(92,269,5)]
        for run in surface_line(ctx,shell,rear,thresh=.13):
            pt.line(run,col,line_w)
    rear_y=fig.y_sh+.225*T
    for run in surface_line(ctx,shell,[(180.,lerp(rear_y,fig.y_belt,i/14)) for i in range(15)],thresh=.15):
        pt.line(run,seam,FINE*.75)

def _box(alpha: float, half: float, y0: float, y1: float):
    """Covered inside a box on a loft: ``half`` degrees each side of
    ``alpha``, from ``y0`` down to ``y1``."""
    return lambda a, y: min((half - abs(wrap180(a - alpha))) * 0.2, y - y0, y1 - y)


def _field_jacket(ctx: Ctx, pt: Paint, shell: Loft, bottom: float) -> None:
    """A military field jacket: buttoned up to a small collar (or open), a
    cloth belt at the waist, four flap pockets and a strap on each
    shoulder. Buttons are the accent colour (brass on a uniform)."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    T = fig.T
    col = o.outer_color
    button = o.accent_color
    half, lapel = (9.0, 18.0) if o.outer_open else (0.0, 9.0)
    edge = opening_edge(fig, shell, half, lapel)
    front = opening(edge)
    shaded_region(ctx, pt, shell, fig.torso.top, bottom, col, front, lit=True)
    if fig.anatomical_neck:
        y0 = fig.torso.top
        y1 = fig.y_nb + 4.1*fig.k
        def collar(a,y):
            al = abs(wrap180(a))
            depth = (1.35+2.35*max(0.,1.-abs(al-30.)/32.))*fig.k
            return min(front(a,y),y0+depth-y)
        pt.region(loft_region(ctx.view,shell,y0,y1,collar,step=.18*fig.k),
                  light(col,.12),outline=FINE*.78,smooth=False)
    else:
        _collar(ctx, pt, shell, col)
    if o.outer_open:
        for sgn in (-1.0, 1.0):
            pts = [(sgn * edge(y, 0.15 * fig.k), y)
                   for y in (lerp(fig.y_nb + 0.5, bottom - 0.5, i / 8.0) for i in range(9))]
            for run in surface_line(ctx, shell, pts, out=0.15):
                pt.line(run, INK, FINE)
    else:
        for run in surface_line(ctx, shell, [(2.0, lerp(fig.y_nb + 2.0, bottom - 0.3, i / 6.0)) for i in range(7)], out=0.12, thresh=0.2):
            pt.line(run, shade(col, 0.45), FINE)
        _buttons(ctx, pt, shell, [5.0], fig.y_chest - 0.02 * T, bottom - 0.08 * T, 5, button)
    # Four flap pockets: two on the chest, two below the belt.
    pocket = shell.shell(0.12)
    for sgn in (-1.0, 1.0):
        for c, w, y0, y1 in ((sgn * 33.0, 13.0, fig.y_chest - 0.03 * T, fig.y_chest + 0.13 * T),
                             (sgn * 36.0, 15.0, fig.y_belt + 0.07 * T, bottom - 0.04 * T)):
            if not visible(ctx, c, 0.05):
                continue
            box = all_of(_box(c, w, y0, y1), front)
            pt.region(loft_region(ctx.view, pocket, y0, y1, box), light(col, 0.04), outline=FINE * 0.8)
            fy1 = y0 + 0.05 * T
            pt.region(loft_region(ctx.view, pocket.shell(0.12), y0 - 0.005 * T, fy1, all_of(_box(c, w + 1.5, y0 - 0.005 * T, fy1), front)),
                      shade(col, 0.1), outline=FINE * 0.8)
            if visible(ctx, c, 0.3) and front(c, fy1) > 0.0:
                pt.dot(ctx.p(pocket.point(c, fy1 - 0.012 * T, 0.35)), 0.42, INK)
                pt.dot(ctx.p(pocket.point(c, fy1 - 0.012 * T, 0.4)), 0.3, button)
    # The cloth belt and its buckle.
    belt = shell.shell(0.3)
    pt.region(loft_region(ctx.view, belt, fig.y_belt - 0.03 * T, fig.y_belt + 0.03 * T), shade(col, 0.18), outline=FINE * 0.8)
    if visible(ctx, 0.0, 0.3):
        cb = belt.point(0.0, fig.y_belt, 0.2)
        q = [ctx.p(add3(cb, d)) for d in ((-1.3, -1.1, 0), (1.3, -1.1, 0), (1.3, 1.1, 0), (-1.3, 1.1, 0))]
        pt.region([q], button, outline=FINE * 0.7)
    _shoulder_straps(ctx, pt, shell, col, button)


def _shoulder_straps(ctx: Ctx, pt: Paint, shell: Loft, col: str, button: str) -> None:
    """A strap (an epaulette) along the top of each shoulder, from the
    collar to the shoulder seam, with a button at the collar end: a thin
    slab of 3D points on the shoulder's top."""
    fig = ctx.fig
    k = fig.k
    y_end = fig.y_sh + 2.4 * k
    for _depth, side, sgn in SIDES:
        ys = [lerp(fig.y_nb + 0.4, y_end, i / 4.0) for i in range(5)]
        rail = [shell.point(sgn * 90.0, y, 0.0) for y in ys]
        if fig.anatomical_neck:
            # One sewn epaulette, following the shoulder contour. The two
            # rails taper at the collar end; no transverse slab outlines.
            front, back = [], []
            for i,q in enumerate(rail):
                half = (1.05 if i==0 else 1.55)*k
                front.append(ctx.p(add3(q,(0.,-.40*k,half))))
                back.append(ctx.p(add3(q,(0.,-.40*k,-half))))
            pt.region([front+back[::-1]],light(col,.08),outline=FINE*.76,smooth=False)
            pt.line(front,light(col,.19),FINE*.50,smooth=False)
        else:
            for a, b in zip(rail, rail[1:]):
                pts3 = [add3(q, (0.0, dy, dz)) for q in (a, b) for dy in (-0.15, -0.75) for dz in (-1.6 * k, 1.6 * k)]
                pt.region([hull(ctx.p(q) for q in pts3)], light(col, 0.05), outline=FINE * 0.7)
        btn = add3(rail[1], (0.0, -0.8, 0.0))
        pt.dot(ctx.p(btn), 0.42, INK)
        pt.dot(ctx.p(btn), 0.3, button)


# ---- legwear -------------------------------------------------------------------------------------


def _waistband_bounds(fig: Figure) -> Tuple[float, float]:
    """The common tucked join: the seat begins at the band's upper edge."""
    return fig.y_belt-.033*fig.T, fig.y_belt+.030*fig.T


def _trouser_seat(fig: Figure) -> Loft:
    """A fitted waistband and a continuous seat with room for loose legs."""
    body = fig.torso
    fullness = .75 if fig.spec.outfit.bottom == "trousers" and fig.spec.outfit.fit == "baggy" else 0.
    def section(y):
        r = body.section(y)
        # The same waist fit for both cuts. Extra fabric develops gradually
        # below the band toward the hips, matching the wider thigh roots.
        # Keep the sewn waistband close to the gathered shirt; develop
        # the leg ease below it, not as a protruding lip at the join.
        a,b = _waistband_bounds(fig)
        ease = (lerp(.50,.85,smoothstep(a,fig.y_hipw,y)) +
                fullness*smoothstep(b,fig.y_hipw,y))*fig.k
        return replace(r,rx=r.rx+ease,rzf=r.rzf+ease,rzb=r.rzb+ease)
    return GarmentLoft([r.y for r in body.keys],section,body.bumps,body.forward_bumps)


def _waist_seams(ctx: Ctx, pt: Paint, shell: Loft, color: str, tucked: bool) -> None:
    """A short fly and pocket mouths attached to the pelvis, not the legs."""
    fig = ctx.fig
    T = fig.T
    if tucked:
        top, bottom = _waistband_bounds(fig)
        # Paint the waistband ON the seat surface. The seat backing owns
        # the exterior silhouette; a second outlined ring looks like a
        # floating plate in the three-quarter projection.
        pt.flat(loft_region(ctx.view,shell,top,bottom),shade(color,.065))
        for y,tone,width in ((top,shade(color,.30),.72),
                             (bottom,shade(color,.16),.42)):
            for run in surface_line(ctx,shell,[(a,y) for a in range(-180,181,5)],out=.035,thresh=.05):
                pt.line(run,tone,FINE*width,smooth=False)
    # Keep the closure a short offset curve; stop well above the crotch.
    if ctx.view.c > .18:
        y = fig.y_belt+.036*T
        fly = [(2.,y),(3.,y+.075*T),(3.,y+.13*T),(1.,y+.165*T)]
        for run in surface_line(ctx,shell,fly,out=.07,thresh=.18):
            pt.line(run,shade(color,.29),FINE*.70)
        # Diagonal pocket openings begin below the band. The near-view
        # visibility test naturally hides a pocket on the far side.
        for sign in (-1.,1.):
            path = [(sign*a,y+f*T) for a,f in ((65.,.014),(58.,.043),(50.,.073),(44.,.089))]
            for run in surface_line(ctx,shell,path,out=.07,thresh=.15):
                pt.line(run,shade(color,.25),FINE*.72)


def _trouser_fold(ctx: Ctx, pt: Paint, profile: LimbProfile, color: str,
                  at: float, fullness: float) -> None:
    """A narrow curved compression crease above a knee or gathered hem."""
    A,B = ctx.p(profile.a),ctx.p(profile.b)
    dx,dy = B[0]-A[0],B[1]-A[1]
    length = math.hypot(dx,dy) or 1.
    nx,ny = -dy/length,dx/length
    if nx < 0.:
        nx,ny = -nx,-ny
    def q(t,u):
        x,y = profile.center(ctx.view,t)
        r = profile.projected_radius(ctx.view,t)
        return x+nx*r*u,y+ny*r*u
    # Ends are tapered; no triangular stain across the face of the cloth.
    path = [q(at-.075,-.74),q(at-.037,-.40),q(at+.004,.12),q(at+.015,.44),
            q(at+.024,.11),q(at-.007,-.41),q(at-.075,-.74)]
    pt.flat([path],shade(color,.11+.07*fullness),smooth=True)



def paint_soft_skirt_folds(ctx, pt, loft, top, hem, color, *, start_y=None, end_y=None,
                           strength=1.):
    """Gathered fabric planes, drawn on the shared three-dimensional skirt.

    Broad and narrow creases emerge at different heights and follow curved
    paths toward the hem. Paint the same fields on the trim, so the band
    follows the cloth shading instead of looking pasted on as a flat stripe.
    """
    span=hem-top
    front,rear=getattr(loft,'release',(0,0))
    for angle, start, sweep, width in (
        (-154.,.11, 8.,12.),(-90.,.27,-7.,10.),(-39.,.045,11.,14.),
        (25.,.20,-8.,12.),(88.,.07,10.,14.),(145.,.25,-9.,10.)):
        y0=top+start*span
        lo=max(y0,start_y if start_y is not None else y0)
        hi=min(hem,end_y if end_y is not None else hem)
        if hi<=lo:continue
        def field(a,y,highlight=False):
            t=max(0.,min(1.,(y-y0)/(hem-y0)))
            fullness=(front if math.cos(math.radians(angle))>=0 else rear)
            q=smoothstep(0.,.48,t)*(.80+.20*t)*(1.+.10*fullness*t)
            # Broader lower pleats and an S-curve that fans out as the cloth
            # releases around a knee; accents use exactly the same field.
            centre=angle+sweep*(.35*t+.65*t*t)
            centre+=5.*math.sin(math.pi*t)*math.sin(math.radians(angle+40))
            centre+=4.*fullness*t*t*math.sin(math.radians(angle))
            if highlight:
                centre+=width*.60*q
                half=width*.17*q
            else:
                half=width*.60*q
            return min(y-y0,(half-abs(wrap180(a-centre)))*.20)
        pt.flat(loft_region(ctx.view,loft,lo,hi,field),shade(color,.19*strength))
        pt.flat(loft_region(ctx.view,loft,lo,hi,lambda a,y:field(a,y,True)),light(color,.10*strength))


def hanging_skirt_parts(ctx: Ctx, feature: str, loft: Loft, hem: float,
                        color: str, zmap: Dict[str, float]) -> List[Part]:
    """One outlined, waist-suspended shell with surface-painted cloth folds.

    Unlike a coat with two tails, a closed skirt has no opening along its
    flank. Paint the complete visible loft as one part so its hem and ink
    remain continuous even in a running stride.
    """
    from .drape import SKIRT_BONE, SKIRT_VIS, skirt_shapes

    fig, o = ctx.fig, ctx.fig.spec.outfit
    top = fig.y_belt
    ring = loft.section(top)
    pivot = ctx.p((ring.cl, top, ring.cz))
    out=[]
    for i,lo in enumerate(skirt_shapes(fig,loft)):
        pt = ctx.new()
        soft = o.bottom_cut == "soft_flared"
        # A soft skirt's visible front rim is curved in the projected view.
        # Paint and fit the same silhouette, not a straight chord across
        # the hem with shading accidentally spilling beyond its outline.
        pt.region(loft_region(ctx.view, lo, top, hem, solid=not soft), color)
        shaded_region(ctx, pt, lo, top, hem, color, ink=False, lit=True, shade_frac=.16)
        band = o.bottom_hem_band * (hem-top)
        fold_start = top+.10*(hem-top)
        fold_end = hem-max(band+1.3*fig.k, .065*(hem-top))
        if o.bottom_cut == "soft_flared":
            paint_soft_skirt_folds(ctx, pt, lo, top, hem, color)
        elif fold_end > fold_start:
            # Broad tapered pleats travel from the waist to the hem. The light
            # edge is deliberately narrower than the shadow plane. The same
            # folds are projected for every view, including the back.
            for centre in (-144., -72., 0., 72., 144.):
                def fold(a, y):
                    f = smoothstep(fold_start, fold_end, y)
                    c = centre + 4.*math.sin(math.radians(centre))*f
                    return min(y-fold_start, fold_end-y,
                               (2.0+6.0*f-abs(wrap180(a-c)))*.20)
                def crest(a, y):
                    f = smoothstep(fold_start, fold_end, y)
                    c = centre + 4.*math.sin(math.radians(centre))*f + 7.*f+2.
                    return min(y-fold_start, fold_end-y,
                               (1.2+2.1*f-abs(wrap180(a-c)))*.20)
                pt.flat(loft_region(ctx.view, lo, fold_start, fold_end, fold), shade(color,.19))
                pt.flat(loft_region(ctx.view, lo, fold_start, fold_end, crest), light(color,.095))
        if band > 0:
            end = hem-.025*(hem-top)
            start = max(top,end-band)
            pt.flat(loft_region(ctx.view,lo,start,end,solid=not soft),o.accent_color)
            if soft:
                # Turned hem: a curved binding, with folds continuing through
                # the accent color and a narrow finished edge.
                pt.flat(loft_region(ctx.view,lo,end-band*.19,end),shade(o.accent_color,.20))
                paint_soft_skirt_folds(ctx,pt,lo,top,hem,o.accent_color,start_y=start,
                                       end_y=end-band*.19,strength=.78)
        name = SKIRT_BONE+'__legwear' + (f'_{i}' if i else '')
        out.append(Part(name, SKIRT_BONE, zmap['pelvis']+.22, pt.els,
                        'Continuous hanging skirt', SKIRT_VIS[i], int(i==0),
                        feature=feature, attachment=('pelvis',pivot), depth_layer='fixed'))
    return out


def legwear_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    fig, o, plan = ctx.fig, ctx.fig.spec.outfit, ctx.plan
    if o.bottom == "none":
        return []
    feature = f"legwear:{o.bottom}"
    T = fig.T
    col = o.bottom_color
    out: List[Part] = []
    pt = ctx.new()
    shell = fig.torso.shell(0.45)
    y0 = fig.y_belt - 0.05 * T
    skirted = o.bottom in ("skirt", "long_skirt")
    if skirted:
        # Down to the crotch: the pelvis (underwear) paints over the skirt's
        # halves on the legs, so the skirt must cover all of it.
        shaded_region(ctx, pt, shell, y0, fig.y_crotch, col, ink=False,shade_frac=0.)
    else:
        # Ink the pelvis behind the thighs, then paint its fill over their
        # round hip caps. Overlapping edges cease to look like briefs, while
        # an exposed edge is still inked when a leg swings out of the way.
        # Both passes ride the same pelvis bone and wardrobe feature.
        shell = _trouser_seat(fig)
        opening_margin = hip_opening(fig)
        if plan["tucked"]:
            y0,_ = _waistband_bounds(fig)
        backing = ctx.new()
        backing.region(loft_region(ctx.view, shell, y0, fig.y_crotch, opening_margin), col)
        out.append(Part("pelvis__legwear_backing", "pelvis", min(zmap["far_leg_l"], zmap["near_leg_l"]) - 0.1,
                        backing.els, "Legwear - silhouette", feature=feature, backing_for="pelvis__legwear"))
        shaded_region(ctx, pt, shell, y0, fig.y_crotch, col, opening_margin, ink=False,shade_frac=0.)
        # The front fill covers the upper leg caps, so a constant-width
        # side band on this panel would end in a floating crescent.
        st = style()
        pt.flat(column_bands(ctx.view,shell,y0,fig.y_crotch,opening_margin,side="left",
                             frac=.14*st.shade_band,cap=2.5*st.shade_band,
                             width_scale=lambda t: 1.-smoothstep(.48,.84,t)),shade(col,.13))
    if not skirted:
        _waist_seams(ctx,pt,shell,col,plan["tucked"])
    elif plan["tucked"]:
        pt.region(loft_region(ctx.view,shell.shell(.1),fig.y_belt-.03*T,fig.y_belt+.035*T),shade(col,.08),outline=FINE*.7)
    out.append(Part("pelvis__legwear", "pelvis", zmap["pelvis"] + LAYER["legwear"], pt.els, "Legwear", feature=feature))
    j = fig.joints
    _, rk, rc, ra = fig.leg_r
    rt = thigh_radius(ctx)
    for depth, side, _sgn in SIDES:
        Hp, K, A = j[f"{side}_hip"], j[f"{side}_knee"], j[f"{side}_ankle"]
        calf = calf_profile(fig, side)
        thigh = thigh_profile(fig, side)
        # A matching filled knee hub and separate silhouette backing avoid
        # a transverse ink ring when either adjacent bone is in front.
        knee_backing = ctx.new() if o.bottom == "trousers" and calf else None
        if o.bottom == "trousers" and o.fit == "baggy":
            # Wide work trousers: full through the thigh and the knee, the
            # cloth gathered in a round fold where the boot (or the ankle)
            # takes it in.
            pu = ctx.new()
            upper = replace(thigh.shell(1.6,2.6),cloth="trousers",trouser_fullness=.75*fig.k) if thigh else None
            tube3(ctx, pu, Hp, K, rt + 1.6, max(rk * 1.05 + 2.6, rc + 2.4), col,
                  joint_b=True, crease=0.,profile=upper)
            if upper:
                _trouser_fold(ctx,pu,upper,col,.89,.8)
            else:
                _limb_fold(ctx,pu,Hp,K,rt+1.6,max(rk*1.05+2.6,rc+2.4),col,.7,at=.89)
            pl = ctx.new()
            gather = 0.42 if o.shoes == "boots" else 0.86
            if calf:
                # Gather continuously before the cuff. The narrow hem is
                # contained by the boot shaft instead of protruding below it.
                loose = replace(calf.shell(2.6,.85),cloth="trousers",
                                trouser_fullness=.50*fig.k,gather_at=gather)
                tube3(ctx,pl,K,A,rk*1.05+2.6,ra+.85,col,round_b=False,profile=loose,
                      soft_joint=True,joint_backing=knee_backing)
                _trouser_fold(ctx,pl,loose,col,gather-.05,.75)
            else:
                aa, bb = segment(K,A,0.,gather)
                tube3(ctx,pl,aa,bb,max(rk*1.05+2.6,rc+2.4),lerp(rc,ra,gather)+3.4,col)
                tube3(ctx,pl,bb,A,lerp(rc,ra,gather)+.8,ra+.9,col,round_a=False,round_b=False,band=False)
                fa,fb = segment(K,A,gather-.12,gather)
                pl.line([ctx.p(fa),ctx.p(fb)],shade(col,.35),FINE)
        elif o.bottom == "trousers":
            pu = ctx.new()
            knee_radius = rk*1.05+.6 if calf else max(rk*1.05+.6,rc+.6)
            upper = replace(thigh.shell(.85,.95),cloth="trousers") if thigh else None
            lower = replace(calf.shell(.95,1.15),cloth="trousers") if calf else None
            tube3(ctx, pu, Hp, K, rt + 0.5, knee_radius, col, joint_b=True, crease=0.,profile=upper)
            if upper:
                # Do not draw a full-width crease at every resting knee.
                # Keep a restrained fold set back from the actual hinge.
                _trouser_fold(ctx,pu,upper,col,.86,.05)
            else:
                _limb_fold(ctx,pu,Hp,K,rt+.5,knee_radius,col,.23,at=.91)
            pl = ctx.new()
            tube3(ctx, pl, K, A, max(rk*1.05 + .6, rc+.6), ra + .9, col, round_b=False,
                  profile=lower,soft_joint=True,joint_backing=knee_backing)
        elif o.bottom == "shorts":
            pu = ctx.new()
            aa, bb = segment(Hp, K, 0.0, 0.72)
            tube3(ctx, pu, aa, bb, rt + 0.7, lerp(rt, rk, 0.72) + 1.1, col, round_b=False,
                  profile=replace(thigh.shell(.85,1.25),cloth="trousers") if thigh else None,span=(0.,.72))
            pl = ctx.new()
        else:
            pu, pl = ctx.new(), ctx.new()
        if knee_backing is not None and knee_backing.els:
            name = f"{depth}_leg_l__legwear"
            out.append(Part(name+"_joint_backing", f"{depth}_leg_l",
                            min(zmap["far_leg_l"],zmap["near_leg_l"])-.15,
                            knee_backing.els, "Trouser knee silhouette", feature=feature,
                            backing_for=name))
        for seg, p in (("leg_u", pu), ("leg_l", pl)):
            part = _part(f"{depth}_{seg}__legwear", f"{depth}_{seg}", zmap[f"{depth}_{seg}"] + LAYER["legwear"], p, f"Legwear - {depth} {seg}",
                         feature)
            if part:
                out.append(part)
    if skirted and not _under_hanging_skirt(ctx, plan["bottom_hem"]):
        flare = (1.12 if o.bottom == "skirt" else 1.28) + .55*o.bottom_flare
        sk = skirt_loft(fig, fig.y_belt, plan["bottom_hem"], 0.5, flare)
        if o.bottom_drape == "hanging":
            out += hanging_skirt_parts(ctx, feature, sk, plan["bottom_hem"], col, zmap)
        else:
            out += lobe_parts(ctx, "legwear", feature, sk, fig.y_belt, plan["bottom_hem"], col, z=(12.9, 16.0))
            out += drape_parts(ctx, "legwear", feature, zmap)
    return out


# ---- footwear --------------------------------------------------------------------------------------


def shoe_size(fig: Figure) -> float:
    """Use the same sole dimensions for shoe paint and planted-foot poses."""
    return {"chunky": 1.14, "tailored": 1.07}.get(fig.spec.outfit.shoe_style, 1.0)


def foot_points(fig: Figure, side: str, k_size: float = 1.0) -> Tuple[List, List, List]:
    if fig.species == "walrus":
        from .walrus import foot_points as paddle_points
        return paddle_points(fig, side, k_size)
    A = fig.joints[f"{side}_ankle"]
    k = fig.k * (0.95 if fig.female else 1.0) * k_size
    # The family's foot: length, width and height multipliers.
    FL, FW, FH = family_of(fig.spec).body.foot
    l0, z0 = A[0], A[2]
    # The sole is on the ground, or on the geta (``Figure.sole_y``).
    y0 = fig.sole_y
    ah = y0 - A[1]
    sole, top = [], []
    for z, w, h in ((-5.2, 3.3, 0.72), (-2.0, 4.0, 0.95), (5.5, 4.6, 0.62), (11.5, 4.9, 0.45), (16.0, 4.3, 0.33), (18.6, 2.9, 0.26)):
        for s in (-1.0, 1.0):
            sole.append((l0 + s * w * k * FW, y0, z0 + z * k * FL))
            top.append((l0 + s * w * k * FW * 0.92, y0 + -ah * h * FH * 1.05, z0 + z * k * FL))
    collar = [(l0 + 4.0 * k * FW * math.cos(t), y0 + -ah * FH * 1.05, z0 + 3.6 * k * FW * math.sin(t)) for t in (2 * math.pi * i / 10 for i in range(10))]
    return sole, top, collar


def footwear_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    fig, o = ctx.fig, ctx.fig.spec.outfit
    if o.shoes == "none":
        return []
    if o.shoes == "geta":
        return _geta_parts(ctx, zmap)
    feature = f"footwear:{o.shoes}"
    out: List[Part] = []
    j = fig.joints
    rt, rk, rc, ra = fig.leg_r
    chunky = o.shoe_style == "chunky"
    tailored = o.shoe_style == "tailored"
    for depth, side, _sgn in SIDES:
        pt = ctx.new()
        sole, top, collar = foot_points(fig, side, shoe_size(fig))
        k = fig.k
        shoe = hull(ctx.p(q) for q in sole + top + collar)
        pt.region([shoe], o.shoe_color, smooth=True)
        # Use the actual shoe surface for the leather side panel, instead
        # of a capsule stripe floating diagonally across the instep.
        edge = 0 if ctx.view.s >= 0. else 1
        wall = [ctx.p(q) for q in sole[edge::2]]
        upper = [ctx.p(q) for q in top[edge::2]]
        # At the straight-on views the sidewall is almost edge-on.
        if abs(ctx.view.s) > .12:
            panel = wall + [lerp2(a,b,.60) for a,b in zip(wall,upper)][::-1]
            pt.flat([panel],shade(o.shoe_color,.12*abs(ctx.view.s)))
        # The broad vamp catches light over the toe. Every point belongs
        # to the authored upper surface; it remains coherent on turns.
        toe = [ctx.p(q) for q in top[4:]]
        if ctx.view.c > -.15:
            patch = hull(toe)
            center = (sum(x for x,y in patch)/len(patch),sum(y for x,y in patch)/len(patch))
            pt.flat([[lerp2(center,q,.70) for q in patch]],light(o.shoe_color,.09),smooth=True)
        sole_band = hull([ctx.p(q) for q in sole] + [ctx.p((q[0], q[1]-(2.6 if chunky else 1.3)*k, q[2])) for q in sole])
        pt.flat([sole_band], shade(o.shoe_color, 0.32 if not chunky else .40), smooth=True)
        if tailored:
            # Heel, welt, and a modest laced vamp on the same foot surface.
            # The sole remains on the original ground plane.
            heel=hull([ctx.p(q) for q in sole[:4]]+
                      [ctx.p((q[0],q[1]-2.15*k,q[2])) for q in sole[:4]])
            pt.flat([heel],shade(o.shoe_color,.38))
            for i in (2,3,4):
                left,right=top[2*i:2*i+2]
                pts=[ctx.p(tuple(lerp(a,b,t) for a,b in zip(left,right))) for t in (.24,.76)]
                if ctx.view.c > -.18:
                    pt.line(pts,light(o.shoe_color,.42),FINE*.78,smooth=False)
            if abs(ctx.view.s)>.12:
                pt.line([ctx.p((q[0],q[1]-1.4*k,q[2])) for q in sole[edge::2]],
                        light(o.shoe_color,.26),FINE*.85,smooth=False)
        if chunky:
            # The thick sole's welt.
            pt.line([ctx.p((q[0], q[1]-2.6*k, q[2])) for q in sole[edge::2]], shade(o.shoe_color,.50), FINE*.8)
        A = j[f"{side}_ankle"]
        p = _part(f"{depth}_foot__footwear", f"{depth}_leg_foot", zmap[f"{depth}_leg_foot"] + LAYER["footwear"], pt, f"Shoe - {depth}", feature)
        if p:
            out.append(p)
        calf = calf_profile(fig,side)
        if o.shoes == "boots" and chunky:
            # A wide shaft, a turned cuff over its top, a strap across it.
            K = j[f"{side}_knee"]
            pb = ctx.new()
            aa, bb = segment(K, A, 0.46, 1.0)
            tube3(ctx, pb, aa, bb, lerp(rc, ra, 0.46) + 2.2, ra + 2.3, o.shoe_color, round_a=False,
                  profile=calf.shell(2.2,2.3) if calf else None,span=(.46,1.))
            ca, cb = segment(K, A, 0.42, 0.56)
            tube3(ctx, pb, ca, cb, lerp(rc, ra, 0.42) + 2.7, lerp(rc, ra, 0.56) + 3.0, light(o.shoe_color, 0.1), band=False, round_a=False,
                  round_b=False,profile=calf.shell(2.8,2.9) if calf else None,span=(.42,.56))
        elif o.shoes == "boots":
            K = j[f"{side}_knee"]
            pb = ctx.new()
            aa, bb = segment(K, A, 0.42, 1.0)
            tube3(ctx, pb, aa, bb, lerp(rc, ra, 0.42) + 1.2, ra + 1.25, o.shoe_color, round_a=False,
                  profile=calf.shell(1.2,1.25) if calf else None,span=(.42,1.))
            ca, cb = segment(K, A, 0.42, 0.49)
            tube3(ctx, pb, ca, cb, lerp(rc, ra, 0.42) + 1.4, lerp(rc, ra, 0.49) + 1.4, shade(o.shoe_color, 0.15), band=False, round_a=False,
                  round_b=False,profile=calf.shell(1.4,1.4) if calf else None,span=(.42,.49))
        if o.shoes == "boots":
            p = _part(f"{depth}_leg_l__footwear", f"{depth}_leg_l", zmap[f"{depth}_leg_l"] + LAYER["footwear"], pb, f"Boot - {depth}", feature)
            if p:
                out.append(p)
    return out


# ---- accessories on the body ----------------------------------------------------------------------


def _belt(ctx: Ctx, pt: Paint, shell: Loft, y: float) -> None:
    fig = ctx.fig
    w = 0.035 * fig.T
    col = fig.spec.outfit.shoe_color
    polys = loft_region(ctx.view, shell, y - w, y + w)
    pt.region(polys, col, outline=FINE * 0.9)
    if visible(ctx, 0.0, 0.3):
        c = shell.point(0.0, y, 0.3)
        q = [ctx.p(add3(c, d)) for d in ((-1.1, -1.0, 0), (1.1, -1.0, 0), (1.1, 1.0, 0), (-1.1, 1.0, 0))]
        pt.region([q], "#c9a24a", outline=FINE * 0.7)



def _workcoat_belt(ctx: Ctx, pt: Paint, shell: Loft, y: float) -> None:
    """The outer utility belt encloses the garment, not the bare pelvis."""
    fig, k = ctx.fig, ctx.fig.k
    monochrome=fig.spec.family == "void"
    col = '#19191b' if monochrome else '#50382b'
    w = 1.35*k
    pt.region(loft_region(ctx.view,shell,y-w,y+w),col,outline=FINE*.95)
    pt.flat(column_bands(ctx.view,shell,y-w,y+w,None,side="left",frac=.24,cap=1.8*k),shade(col,.24))
    pt.flat(loft_region(ctx.view,shell,y+w-.45*k,y+w),shade(col,.25))
    pt.flat(loft_region(ctx.view,shell,y-w,y-w+.42*k),light(col,.17))
    for off in (-.88*k,.88*k):
        for run in surface_line(ctx,shell,[(a,y+off) for a in range(-180,181,5)],thresh=.10):
            pt.line(run,light(col,.24),FINE*.60)
    # The rectangular buckle has thickness and shares the forward facing
    # plane of the belt; its width naturally foreshortens in the turn.
    if visible(ctx,0.,.16):
        center=shell.point(0.,y,.35*k)
        def rect(rx,ry):
            return [ctx.p(add3(center,(x*k,z*k,0.))) for x,z in ((-rx,-ry),(rx,-ry),(rx,ry),(-rx,ry))]
        metal='#efefef' if monochrome else '#c79b52'
        pt.region([rect(1.85,1.45)],shade(metal,.29),outline=FINE*.85)
        pt.flat([rect(1.64,1.24)],metal)
        pt.flat([rect(1.12,.78)],shade(col,.10))
        pt.line([rect(1.60,1.19)[0],rect(1.60,1.19)[1]],light(metal,.44),FINE*.78,smooth=False)
        pt.line([ctx.p(add3(center,(-.4*k,0.,.06))),ctx.p(add3(center,(1.12*k,0.,.06)))],metal,FINE*.80)
    for a in (-48,-32,32,48,160,180,200):
        if visible(ctx,a,.23):
            pt.dot(ctx.p(shell.point(a,y,.08*k)),.22*k,light(col,.42))

def accessory_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    fig, o, plan = ctx.fig, ctx.fig.spec.outfit, ctx.plan
    out: List[Part] = []
    T = fig.T
    _, shirt = fitted_top(ctx)
    if "belt" in o.accessories:
        pt = ctx.new()
        if o.outer == "coat" and o.outer_cut == "workwear":
            _workcoat_belt(ctx,pt,outer_shell(ctx).shell(.62*fig.k),fig.y_belt+.01*T)
            out.append(Part("torso__belt", "torso", 33.25, pt.els, "Coat utility belt", feature="acc:belt"))
        elif plan["tucked"] or o.top == "tunic":
            if plan["tucked"]:
                _belt(ctx, pt, fig.torso.shell(1.0), fig.y_belt + 0.01 * T)
                out.append(Part("pelvis__belt", "pelvis", zmap["pelvis"] + LAYER["acc"], pt.els, "Belt", feature="acc:belt"))
            else:
                _belt(ctx, pt, shirt.shell(.30), fig.y_belt)
                out.append(Part("torso__belt", "torso", 33.2, pt.els, "Belt", feature="acc:belt"))
        else:
            _belt(ctx, pt, shirt.shell(.30), fig.y_belt)
            out.append(Part("torso__belt", "torso", zmap["torso"] + LAYER["acc"], pt.els, "Belt", feature="acc:belt"))
    if "suspenders" in o.accessories:
        pt = ctx.new()
        pt.flat(loft_region(ctx.view, shirt.shell(.16), fig.torso.top, fig.y_belt + 0.06 * T, bands([22.0, -22.0, 158.0, -158.0], 3.4)),
                o.accent_color)
        out.append(Part("torso__suspenders", "torso", zmap["torso"] + LAYER["top"] + 0.05, pt.els, "Suspenders", feature="acc:suspenders"))
    if "necklace" in o.accessories:
        pt = ctx.new()
        shell = shirt.shell(.13)
        pts = [(a, fig.y_nb + 0.6 + 0.07 * T * math.cos(math.radians(a * 1.3))) for a in range(-60, 61, 6)]
        for run in surface_line(ctx, shell, pts, out=0.25):
            pt.line(run, o.accent_color, 0.35)
        if visible(ctx, 0.0, 0.3):
            pt.dot(ctx.p(shell.point(0.0, fig.y_nb + 0.6 + 0.08 * T, 0.4)), 0.7, INK)
            pt.dot(ctx.p(shell.point(0.0, fig.y_nb + 0.6 + 0.08 * T, 0.45)), 0.5, "#d8b450")
        if pt.els:
            out.append(Part("torso__necklace", "torso", zmap["torso"] + LAYER["top"] + 0.08, pt.els, "Necklace", feature="acc:necklace"))
    if "scarf" in o.accessories:
        pt = ctx.new()
        col = o.accent_color
        nk = fig.neck.keys[-1]
        ring = Loft([RingKey(fig.y_nb - 2.6, nk.rx + 1.6, nk.rzf + 1.6, nk.rzb + 1.6, 0.0, -1.2),
                     RingKey(fig.y_nb + 1.4, nk.rx + 3.0, nk.rzf + 2.6, nk.rzb + 2.2, 0.0, -0.6)])
        ends = outer_shell(ctx).shell(.50)
        shaded_region(ctx, pt, ends, fig.y_nb, fig.y_chest + 0.12 * T, col, lambda a, y: (7.0 - abs(wrap180(a) + 19.0)) * 0.3)
        shaded_region(ctx, pt, ends.shell(0.3), fig.y_nb, fig.y_chest + 0.02 * T, shade(col, 0.1), lambda a, y: (6.0 - abs(wrap180(a) + 7.0)) * 0.3)
        shaded_region(ctx, pt, ring, ring.top, ring.bottom, col)
        out.append(Part("torso__scarf", "torso", 34.0, pt.els, "Scarf", feature="acc:scarf"))
    if "neck_goggles" in o.accessories:
        out += neck_goggles(ctx,zmap)
    if "bow_tie" in o.accessories:
        out += _bow_tie(ctx, zmap)
    if "webbing" in o.accessories:
        out += _webbing(ctx, zmap)
    if "obi" in o.accessories:
        out += _obi(ctx, zmap)
    if "dog_tags" in o.accessories:
        pt = ctx.new()
        shell = shirt.shell(.13)
        pts = [(a, fig.y_nb + 0.4 + 0.11 * T * math.cos(math.radians(a * 1.4)) ** 2) for a in range(-60, 61, 6)]
        for run in surface_line(ctx, shell, pts, out=0.25):
            pt.line(run, "#a9aaa5", 0.28)
        if visible(ctx, 0.0, 0.3):
            for dx, dy in ((-0.5, 0.0), (0.6, 0.4)):
                c = shell.point(0.0, fig.y_nb + 0.4 + 0.12 * T + dy, 0.45)
                q = [ctx.p(add3(c, (dx + ex, ey, 0.0))) for ex, ey in ((-0.8, -1.2), (0.8, -1.2), (0.8, 1.2), (-0.8, 1.2))]
                pt.region([q], "#c9ccc8", outline=FINE * 0.6)
        if pt.els:
            out.append(Part("torso__dog_tags", "torso", zmap["torso"] + LAYER["top"] + 0.08, pt.els, "Dog tags", feature="acc:dog_tags"))
    return out


def neck_goggles(ctx: Ctx, zmap: Dict[str,float]) -> List[Part]:
    """Protective goggles on an adjustable strap at the neck. Both lenses
    are projected from one torso surface and move with the torso bone.
    """
    fig,o=ctx.fig,ctx.fig.spec.outfit
    T,k=fig.T,fig.k
    shell=outer_shell(ctx) if o.outer!="none" else fitted_top(ctx)[1]
    shell=shell.shell(.60*k)
    y=fig.y_nb+.124*T
    metal=o.accent_color
    leather=o.glove_color or o.shoe_color
    pt=ctx.new()
    def strap_y(a): return fig.y_nb+.025*T+.080*T*max(0.,math.cos(math.radians(a)))
    shaded_region(ctx,pt,shell,fig.y_nb-.015*T,y+.022*T,leather,
                  lambda a,yy:.018*T-abs(yy-strap_y(a)),lit=True)
    from .geometry import ellipse3
    surface_polyline(ctx,pt,shell,[(-12.,y),(0.,y-.018*T),(12.,y)],metal,FINE*3.)
    # Separate lens cylinders rather than elliptical decals on the shirt.
    # Project the actual rim planes; the rear rim remains visible edge-on.
    for angle in sorted((-19.,19.),key=lambda a:ctx.view.depth(shell.point(a,y))):
        rad=math.radians(angle)
        normal=(math.sin(rad),-.10,math.cos(rad))
        axis=(math.cos(rad),0.,-math.sin(rad))
        down=(.10*math.sin(rad),1.,.10*math.cos(rad))
        origin=shell.point(angle,y,.27*k)
        front=add3(origin,scale3(normal,1.50*k))
        radius=.080*T
        if ctx.view.facing(angle)<-.02:
            continue
        def rim(c,r):return [ctx.p(q) for q in ellipse3(c,axis,down,r,r*.94,n=40)]
        back=rim(origin,radius*1.05)
        outer=rim(front,radius*1.05)
        pt.region([hull(back+outer)],shade(leather,.20),outline=FINE*.65,smooth=True)
        if ctx.view.facing(angle)>.04:
            pt.region([outer],metal,outline=FINE*.45,smooth=True)
            pt.flat([rim(front,radius*.80)],shade(metal,.48),smooth=True)
            pt.flat([rim(front,radius*.70)],'#595069',smooth=True)
            highlight=[ctx.p(add3(front,add3(scale3(axis,radius*x),scale3(down,radius*y))))
                       for x,y in ((-.46,-.32),(-.20,-.48),(.20,-.51),(.44,-.37))]
            pt.line(highlight,'#d4bdc3',FINE*.76,smooth=True)
    return [Part('torso__neck_goggles','torso',35.2,pt.els,'Protective neck goggles',feature='acc:neck_goggles')]


def _bow_tie(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """A bow tie in the accent colour under the collar: two wings that are
    narrow at the knot, and the knot over them. It is drawn larger than life
    so that it shows at game scale."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    if not visible(ctx, 0.0, 0.1):
        return []
    col = o.accent_color
    c = fitted_top(ctx)[1].shell(.6).point(0.0, fig.y_nb + 0.6 + 0.045 * fig.T, 0.0)
    pt = ctx.new()
    for sgn in (-1.0, 1.0):
        wing = [(0.5, -0.6, 0.3), (3.2, -1.7, -0.2), (2.8, 0.0, -0.3), (3.2, 1.7, -0.2), (0.5, 0.6, 0.3)]
        pt.region([[ctx.p(add3(c, (sgn * x, y, z))) for x, y, z in wing]], col if sgn > 0 else shade(col, 0.15), outline=FINE)
    knot = [(-0.75, -0.8, 0.5), (0.75, -0.8, 0.5), (0.75, 0.8, 0.5), (-0.75, 0.8, 0.5)]
    pt.region([[ctx.p(add3(c, d)) for d in knot]], shade(col, 0.2), outline=FINE)
    return [Part("torso__bow_tie", "torso", zmap["torso"] + LAYER["acc"] + 0.05, pt.els, "Bow tie", feature="acc:bow_tie")]


def _webbing(ctx: Ctx, zmap: Dict[str, float], *, color: str | None = None,
             strap_scale: float = 1.0, pouch_scale: float = 1.0,
             pouch_angles: tuple[float, ...] = (-48., 48., -100., 100.),
             pouch_drop: float = 1.0, leather_detail: bool = False) -> List[Part]:
    """A duty belt of canvas webbing with a brass buckle, four pouches on
    it, and a strap over each shoulder from the belt in front to the belt
    behind. It is worn over everything on the torso."""
    from .spec import UNIFORM

    fig, o, plan = ctx.fig, ctx.fig.spec.outfit, ctx.plan
    T, k = fig.T, fig.k
    web = color if color is not None else UNIFORM["webbing"]
    shell = outer_shell(ctx).shell(.7)
    y = fig.y_belt + 0.015 * T
    w = 0.04 * T
    pt = ctx.new()
    # The shoulder straps first: the belt and the pouches go over their ends.
    for sgn in (-1.0, 1.0):
        path = [(sgn * 26.0, y), (sgn * 27.0, fig.y_under), (sgn * 30.0, fig.y_chest), (sgn * 40.0, fig.y_sh), (sgn * 62.0, fig.y_nb + 1.2),
                (sgn * 90.0, fig.y_nb + 0.6), (sgn * 120.0, fig.y_nb + 1.2), (sgn * 148.0, fig.y_sh), (sgn * 154.0, fig.y_chest),
                (sgn * 156.0, y)]
        dense = [(lerp(a0, a1, i / 4.0), lerp(y0, y1, i / 4.0)) for (a0, y0), (a1, y1) in zip(path, path[1:]) for i in range(4)] + [path[-1]]
        for run in surface_line(ctx, shell, dense, out=0.2, thresh=0.0):
            pt.line(run, INK, 1.8 * strap_scale, smooth=True)
            pt.line(run, web, 1.2 * strap_scale, smooth=True)
        if visible(ctx, sgn * 27.0, 0.2):
            c = shell.point(sgn * 27.0, fig.y_under + 0.02 * T, 0.5)
            q = [ctx.p(add3(c, d)) for d in ((-0.9, -0.7, 0), (0.9, -0.7, 0), (0.9, 0.7, 0), (-0.9, 0.7, 0))]
            pt.region([q], UNIFORM["brass"], outline=FINE * 0.6)
    pt.region(loft_region(ctx.view, shell, y - w, y + w), web, outline=FINE)
    if visible(ctx, 0.0, 0.3):
        c = shell.point(0.0, y, 0.3)
        q = [ctx.p(add3(c, d)) for d in ((-1.6, -1.3, 0), (1.6, -1.3, 0), (1.6, 1.3, 0), (-1.6, 1.3, 0))]
        pt.region([q], UNIFORM["brass"], outline=FINE * 0.8)
        pt.flat([[ctx.p(add3(c, d)) for d in ((-0.8, -0.6, 0.1), (0.8, -0.6, 0.1), (0.8, 0.6, 0.1), (-0.8, 0.6, 0.1))]], shade(UNIFORM["brass"], 0.35))
    # Pouches: boxes of 3D points hung on the belt, each with a flap.
    for a in (sorted(pouch_angles, key=ctx.view.facing) if leather_detail else pouch_angles):
        if not visible(ctx, a, -0.3):
            continue
        ra = math.radians(a)
        n, tg = (math.sin(ra), 0.0, math.cos(ra)), (math.cos(ra), 0.0, -math.sin(ra))
        base = shell.point(a, y, 0.0)
        hw, d = 3.0 * k * pouch_scale, 3.2 * k * pouch_scale
        top, bot = -0.03 * T, 0.075 * T * pouch_scale * pouch_drop

        def corner(u: float, v: float, e: float, _b=base, _n=n, _t=tg) -> Vec3:
            return add3(_b, (_t[0] * u + _n[0] * e, v, _t[2] * u + _n[2] * e))

        box = [corner(u, v, e) for u in (-hw, hw) for v in (top, bot) for e in (0.0, d)]
        pt.region([hull(ctx.p(q) for q in box)], shade(web, 0.06), outline=FINE)
        flap = [corner(u, v, e) for u in (-hw * 1.04, hw * 1.04) for v in (top - 0.2, top + 0.38 * (bot - top)) for e in (0.0, d + 0.25)]
        pt.region([hull(ctx.p(q) for q in flap)], shade(web, 0.2), outline=FINE * 0.8)
        if visible(ctx, a, 0.2):
            if leather_detail:
                # Fitted front face, broad flap and stitch line on the same
                # pouch surface, so they foreshorten along with the box.
                def face(points, col, edge=None):
                    poly = [ctx.p(corner(u, v, d + .36*k)) for u, v in points]
                    if edge is None:
                        pt.flat([poly], col)
                    else:
                        pt.region([poly], col, outline=edge)
                h = bot - top
                face([(-hw*.82, top+.38*h), (hw*.82, top+.38*h),
                      (hw*.72, bot-.10*h), (-hw*.72, bot-.10*h)], light(web,.10))
                face([(-hw*.96, top+.05*h), (hw*.96, top+.05*h),
                      (hw*.88, top+.35*h), (0., top+.50*h),
                      (-hw*.88, top+.35*h)], light(web,.18), FINE*.65)
                pt.line([ctx.p(corner(-hw*.75,bot-.11*h,d+.40*k)),
                         ctx.p(corner(hw*.75,bot-.11*h,d+.40*k))], shade(web,.25), FINE*.65)
                face([(-.63*k, top+.20*h), (.63*k, top+.20*h),
                      (.63*k, top+.63*h), (-.63*k, top+.63*h)], shade(web,.28))
                face([(-.80*k, top+.40*h), (.80*k, top+.40*h),
                      (.80*k, top+.58*h), (-.80*k, top+.58*h)], UNIFORM["brass"], FINE*.55)
                pt.dot(ctx.p(corner(0., top+.49*h,d+.48*k)), .30*k, shade(UNIFORM["brass"],.5))
            else:
                pt.dot(ctx.p(corner(0.0, top + 0.3 * (bot - top), d + 0.3)), 0.32, UNIFORM["brass"])
    return [Part("torso__webbing", "torso", 33.6, pt.els, "Webbing", feature="acc:webbing")] if pt.els else []


# ---- the kimono -------------------------------------------------------------------------------------

#: The white under-collar (of the juban) that shows inside a kimono's collar.
JUBAN = "#f3eee4"
#: Where a kimono's front edge runs below the crossing: the left panel lies
#: over the right one and its edge goes to the character's right side.
KIMONO_EDGE = -40.0


def trim_of(o) -> str:
    """The outer garment's second colour (``outfit.trim_color``)."""
    return o.trim_color or light(o.outer_color, 0.45)


def _blossom(ctx: Ctx, pt: Paint, c: Vec3, n: Vec3, r: float, color: str) -> None:
    """A five-petal blossom of radius ``r`` at ``c`` on a surface of normal
    ``n``, in the plane of the surface."""
    from .geometry import cross3, ellipse3, norm3

    n = norm3(n)
    u = norm3(cross3((0.0, -1.0, 0.0), n))
    up = norm3(cross3(n, u))
    for i in range(5):
        a = math.pi / 2 + i * 2 * math.pi / 5
        pc = add3(c, add3(scale3(u, 0.55 * r * math.cos(a)), scale3(up, 0.55 * r * math.sin(a))))
        pt.flat([[ctx.p(q) for q in ellipse3(pc, u, up, 0.45 * r, 0.45 * r, 8)]], color)
    pt.dot(ctx.p(add3(c, scale3(n, 0.05))), 0.22 * r, "#d9a73a")


def _motif_mark(ctx: Ctx, pt: Paint, c: Vec3, n: Vec3, r: float, color: str) -> None:
    kind = ctx.fig.spec.outfit.motif
    if kind == "blossom":
        _blossom(ctx, pt, c, n, r, color)
    elif kind == "dot":
        pt.dot(ctx.p(c), 0.38 * r, color)


def _facing_normal(ctx: Ctx, n: Vec3, thresh: float) -> bool:
    return n[2] * ctx.view.c - n[0] * ctx.view.s > thresh


#: Where a kimono's motif sits on its skirt: (alpha, height from the hem up
#: as a part of the skirt's length). Most of it is near the hem.
_MOTIF_SPOTS = ((-150.0, 0.06), (-115.0, 0.2), (-75.0, 0.08), (-48.0, 0.3), (-20.0, 0.12), (5.0, 0.24), (32.0, 0.07), (58.0, 0.18),
                (85.0, 0.32), (118.0, 0.1), (150.0, 0.22), (180.0, 0.08), (-95.0, 0.42), (40.0, 0.45), (140.0, 0.4))


def _kimono_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """A kimono: an ankle-long robe wrapped left over right (the edge of the
    left panel runs from the left of the neck down to the right hip, a "y"
    seen from the front), its collar (the trim colour) over a white
    under-collar, pulled down at the nape; wide sleeves that hang from the
    forearm as a deep pouch; the lining (the trim colour) at the hem and the
    front edge; a motif near the hem. The wrap is not symmetric: the
    mirrored figure (``View.mirrored``) wraps right over left, so a left
    view made from it keeps the wrap's side."""
    from .headdraw import PAINT, painted

    fig, o, plan = ctx.fig, ctx.fig.spec.outfit, ctx.plan
    feature = "outer:kimono"
    T = fig.T
    t = plan["outer_t"]
    shell = fig.torso.shell(t)
    col = o.outer_color
    trim = trim_of(o)
    top = fig.torso.top
    hem = plan["outer_hem"]
    bottom = fig.y_waist + 0.06 * T
    y0 = fig.y_nb + 0.4

    def vee(a: float, d: float, w: float) -> float:
        return d * max(0.0, 1.0 - abs(wrap180(a)) / w)

    def drop(a: float) -> float:
        # The collar is pulled down at the back of the neck (nuki-emon).
        return 0.08 * T * smoothstep(100.0, 180.0, abs(wrap180(a)))

    def neck_k(a: float) -> float:
        return y0 + vee(a, 0.2 * T, 26.0) + drop(a)

    def neck_j(a: float) -> float:
        return y0 - 0.3 + vee(a, 0.12 * T, 15.0) + 0.55 * drop(a)

    lat = ctx.view.lateral
    edge_a = lat * KIMONO_EDGE
    pt = ctx.new()
    skin = PAINT if painted(ctx) else ctx.skin
    # Skin in the collar's V and at the nape, the white under-collar, then
    # the kimono: each over what is under it.
    shaded_region(ctx, pt, fig.torso.shell(t - 0.5), top, y0 + 0.22 * T, skin, lambda a, y: neck_k(a) + 0.6 - y, shade_frac=0.15)
    pt.region(loft_region(ctx.view, fig.torso.shell(t - 0.25), top, y0 + 0.22 * T, lambda a, y: min(y - neck_j(a), neck_k(a) + 0.6 - y)), JUBAN,
              outline=FINE)
    shaded_region(ctx, pt, shell, top, bottom, col, lambda a, y: y - neck_k(a), lit=True)
    # The collar (eri): along both edges of the V, and on along the left
    # panel's edge to the right hip.
    collar = shell.shell(0.25)
    for sgn in (1.0, -1.0):
        path = [(sgn * a, neck_k(sgn * a) + 0.9) for a in range(180, -1, -6)]
        if sgn == lat:
            yv = neck_k(0.0) + 0.9
            path += [(lerp(0.0, edge_a, i / 8.0), lerp(yv, bottom, i / 8.0)) for i in range(1, 9)]
        for run in surface_line(ctx, collar, path, out=0.1, thresh=0.0):
            pt.line(run, INK, 2.3, smooth=True)
            pt.line(run, trim, 1.7, smooth=True)
    out: List[Part] = [Part("torso__outer", "torso", 33.0, pt.els, "Outer", feature=feature)]
    out += _kimono_sleeves(ctx, zmap, feature)
    lo = skirt_loft(fig, fig.y_waist, hem, t + 0.6, 1.02)
    y_top = fig.y_waist

    def piece(p: Paint, side: str, a: float, b: float) -> None:
        m = half_of(side)
        if b >= hem - 1e-6:
            # The lining shows as a band at the hem.
            p.flat(loft_region(ctx.view, lo.shell(0.05), hem - 0.03 * T, hem, m, solid=True), trim)
        if side == ("right" if lat > 0 else "left") and visible(ctx, edge_a, 0.0):
            edge = [(lat * (KIMONO_EDGE + 2.0 * (y - y_top) / (hem - y_top)), y) for y in (lerp(max(a, y_top), b, i / 8.0) for i in range(9))]
            for run in surface_line(ctx, lo, edge, out=0.12, thresh=0.0):
                p.line(run, trim, 0.7, smooth=True)
                p.line(run, INK, FINE, smooth=True)
        if o.motif != "none":
            r = 0.035 * T
            for al, h in _MOTIF_SPOTS:
                al *= lat
                y = hem - h * (hem - y_top)
                if not (a <= y <= b) or m(al, y) < 0.0 or not visible(ctx, al, 0.25):
                    continue
                ra = math.radians(al)
                _motif_mark(ctx, p, lo.point(al, y, 0.15), (math.sin(ra), 0.0, math.cos(ra)), r, trim)

    out += lobe_parts(ctx, "outer", feature, lo, fig.y_waist, hem, col, None, z=(32.0, 32.5), piece_extra=piece)
    out += drape_parts(ctx, "outer", feature, zmap)
    return out


def _kimono_sleeves(ctx: Ctx, zmap: Dict[str, float], feature: str) -> List[Part]:
    """Wide sleeves: a wide tube round each arm, and the sleeve's deep pouch
    (tamoto) that hangs from the upper arm. At rest the pouch hangs behind
    the arm down past the elbow, so the forearm comes forward out of it;
    when the arm is raised it hangs below the arm. Its lower back corner is
    round; the lining (the trim colour) shows at the cuff."""
    from .geometry import cross3, norm3

    fig, o = ctx.fig, ctx.fig.spec.outfit
    col = o.outer_color
    trim = trim_of(o)
    j = fig.joints
    rs, re, rw = fig.arm_r
    T = fig.T
    out: List[Part] = []
    for depth, side, sgn in SIDES:
        S, E, W = (j[f"{side}_{n}"] for n in ("shoulder", "elbow", "wrist"))
        pu = ctx.new()
        u = norm3(sub3(E, S))
        n = norm3(cross3(u, (1.0, 0.0, 0.0)))
        if n[2] > 0.0:
            n = scale3(n, -1.0)
        # Let the pouch fall a little: back and a little down.
        n = norm3(add3(n, (0.0, 0.3, 0.0)))
        ua = math.dist(S, E)
        D = 0.34 * T
        th = re + 2.0
        prof = [(0.12, 0.0), (1.62, 0.0), (1.72, 0.3), (1.68, 0.7), (1.52, 1.0), (0.3, 1.0), (0.12, 0.6)]
        face = (sgn, 0.0, 0.0)

        def at(s_: float, d: float, x: float = 0.0) -> Vec3:
            return add3(add3(add3(S, scale3(u, s_ * ua)), scale3(n, d * D)), (x, 0.0, 0.0))

        pts = [at(s_, d, x * th * (1.0 - 0.25 * d)) for s_, d in prof for x in (-1.0, 1.0)]
        pu.region([hull(ctx.p(q) for q in pts)], shade(col, 0.05))
        # The pouch's outer face carries the motif.
        if o.motif != "none" and _facing_normal(ctx, face, 0.3):
            for s_, d in ((1.45, 0.72), (1.2, 0.35), (0.95, 0.8)):
                _motif_mark(ctx, pu, at(s_, d, sgn * (th * (1.0 - 0.25 * d) + 0.1)), face, 0.03 * T, trim)
        tube3(ctx, pu, S, E, rs * 0.86 + 1.6, re + 2.8, col, round_b=True, joint_b=True)
        p = _part(f"{depth}_arm_u__outer", f"{depth}_arm_u", zmap[f"{depth}_arm_u"] + LAYER["outer"], pu, f"Sleeve - {depth} upper", feature)
        if p:
            out.append(p)
        pl = ctx.new()
        tube3(ctx, pl, E, W, re + 2.8, rw + 3.2, col, round_b=False)
        ca, cb = segment(E, W, 0.9, 1.0)
        tube3(ctx, pl, ca, cb, lerp(re, rw, 0.9) + 2.9, rw + 3.2, trim, band=False, round_a=False, round_b=False)
        p = _part(f"{depth}_arm_l__outer", f"{depth}_arm_l", zmap[f"{depth}_arm_l"] + LAYER["outer"], pl, f"Sleeve - {depth} lower", feature)
        if p:
            out.append(p)
    return out


# ---- the obi -------------------------------------------------------------------------------------------


def _obi(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """An obi: a wide sash from under the bust to below the waist, with the
    obiage (a soft band) along its top in front, the obijime (a cord) round
    its middle with a small clasp in front, and its knot at the back
    (``outfit.obi_knot``): a ``taiko`` (a square drum) or a ``bow``. The knot
    is its own part, under the body when the back is turned away."""
    fig, o, plan = ctx.fig, ctx.fig.spec.outfit, ctx.plan
    T = fig.T
    shell = outer_shell(ctx).shell(.7)
    col = o.obi_color or o.accent_color
    trim = trim_of(o)
    cord = o.accent_color if o.obi_color else trim
    ya, yb = fig.y_sh + 0.38 * T, fig.y_sh + 0.72 * T
    ym = (ya + yb) / 2 + 0.03 * T
    pt = ctx.new()
    shaded_region(ctx, pt, shell, ya, yb, col, lit=True)
    pt.region(loft_region(ctx.view, shell.shell(0.15), ya - 0.03 * T, ya + 0.012 * T, lambda a, y: (62.0 - abs(wrap180(a))) * 0.2),
              light(trim, 0.25), outline=FINE * 0.8)
    for run in surface_line(ctx, shell, [(a, ym) for a in range(-180, 181, 10)], out=0.35, thresh=0.0):
        pt.line(run, INK, 1.0, smooth=True)
        pt.line(run, cord, 0.6, smooth=True)
    if visible(ctx, 0.0, 0.3):
        c = shell.point(0.0, ym, 0.6)
        q = [ctx.p(add3(c, (1.3 * math.cos(a), 0.9 * math.sin(a), 0.0))) for a in (2 * math.pi * i / 12 for i in range(12))]
        pt.region([q], "#d4b04a", outline=FINE * 0.7)
    out = [Part("torso__obi", "torso", 33.4, pt.els, "Obi", feature="acc:obi")]
    kn = ctx.new()
    sec = fig.torso.section(fig.y_waist)
    w = 0.62 * sec.rx

    def back(y: float) -> float:
        return shell.point(180.0, y, 0.0)[2]

    def box(x0: float, x1: float, y0: float, y1: float, d0: float, d1: float) -> List[Point2]:
        pts = [(x, y, back(y) - dd) for x in (x0, x1) for y, d in ((y0, d0), (y1, d1)) for dd in (0.0, d)]
        return hull(ctx.p(q) for q in pts)

    if o.obi_knot == "taiko":
        # The drum: from the shoulder blades to below the obi, deep at its
        # rounded top; the hanging end (tare) at its foot; the cord across.
        y0, y1 = ya - 0.08 * T, yb + 0.07 * T
        top = [(x * w * f, y0 + 0.025 * T * (1.0 - f) * 2.0, back(y0) - 0.11 * T) for x in (-1.0, 1.0) for f in (0.8, 1.0)]
        rest = [(x * w, y, back(y) - d) for x in (-1.0, 1.0) for y, d in ((y0 + 0.05 * T, 0.11 * T), (y1, 0.05 * T), (y1, 0.0), (y0 + 0.05 * T, 0.0))]
        kn.region([hull(ctx.p(q) for q in top + rest)], col)
        kn.region([box(-w * 1.02, w * 1.02, y1 - 0.09 * T, y1 + 0.025 * T, 0.0, 0.065 * T)], shade(col, 0.1), outline=FINE)
        if ctx.view.c < 0.3:
            yc = lerp(y0, y1, 0.55)
            a, b = ctx.p((-w, yc, back(yc) - 0.085 * T)), ctx.p((w, yc, back(yc) - 0.085 * T))
            kn.line([a, b], INK, 1.0)
            kn.line([a, b], cord, 0.6)
    else:
        # A bow: two wide loops out to the sides, a knot, two hanging ends.
        for sx in (-1.0, 1.0):
            tail = [(sx * w * f, y, back(y) - d) for f, y in ((0.05, ym), (0.45, ym), (0.6, ym + 0.3 * T), (0.15, ym + 0.3 * T))
                    for d in (0.0, 0.04 * T)]
            kn.region([hull(ctx.p(q) for q in tail)], shade(col, 0.08))
        for sx in (-1.0, 1.0):
            wing = [(sx * w * f, ym + dy * T, back(ym) - d) for f, dy in ((0.1, -0.03), (0.1, 0.03), (1.35, -0.1), (1.35, 0.1), (1.0, -0.12),
                                                                          (1.0, 0.12)) for d in (0.02 * T, 0.07 * T)]
            kn.region([hull(ctx.p(q) for q in wing)], col)
        kn.region([box(-0.16 * w, 0.16 * w, ym - 0.06 * T, ym + 0.06 * T, 0.09 * T, 0.09 * T)], shade(col, 0.12), outline=FINE)
    if kn.els:
        out.append(Part("torso__obi_knot", "torso", 1.0 if ctx.view.c > 0.3 else 36.0, kn.els, "Obi - Knot", feature="acc:obi"))
    return out


# ---- geta ----------------------------------------------------------------------------------------------

#: White tabi socks.
TABI = "#f2efe8"


def _geta_parts(ctx: Ctx, zmap: Dict[str, float]) -> List[Part]:
    """Geta: on each foot a white tabi sock (split at the big toe, up over
    the ankle), on a wooden board (dai) with two teeth (ha) under it down to
    the ground, held by a thong strap (hanao, the accent colour) from between
    the first two toes to each side of the board. The board is
    ``outfit.geta_height`` minus the teeth below the sole; the figure stands
    on the teeth (``Figure.sole_y``). Wood is ``shoe_color``."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    feature = "footwear:geta"
    j = fig.joints
    k = fig.k * (0.95 if fig.female else 1.0)
    FL, FW, _FH = family_of(fig.spec).body.foot
    y0 = fig.sole_y
    dai_t = min(2.2 * k, 0.35 * -y0)
    wood, strap = o.shoe_color, o.accent_color
    rt, rk, rc, ra = fig.leg_r
    out: List[Part] = []
    for depth, side, sgn in SIDES:
        A = j[f"{side}_ankle"]
        l0, z0 = A[0], A[2]
        hw = 4.7 * k * FW
        zf, zh = z0 + 17.5 * k * FL, z0 - 4.6 * k * FL

        def block(za: float, zb: float, ya: float, yb: float, wx: float) -> List[Vec3]:
            return [(l0 + sx * wx, y, z) for sx in (-1.0, 1.0) for y in (ya, yb) for z in (za, zb)]

        pt = ctx.new()
        teeth = [block(zc - 1.4 * k, zc + 1.4 * k, y0 + dai_t - 0.2, 0.0, hw * 0.96) for zc in (z0 + 11.0 * k * FL, z0 - 0.5 * k * FL)]
        teeth.sort(key=lambda b: ctx.view.depth(b[0]))
        for b in teeth:
            pt.region([hull(ctx.p(q) for q in b)], shade(wood, 0.14))
        dai = block(zh, zf, y0, y0 + dai_t, hw)
        pt.region([hull(ctx.p(q) for q in dai)], wood)
        pt.flat([hull(ctx.p(q) for q in block(zh, zf, y0, y0 + 0.35 * dai_t, hw))], light(wood, 0.1))
        sole, top, collar = foot_points(fig, side)
        ah = y0 - A[1]
        inner = -sgn
        post = (l0 + inner * 1.2 * k * FW, y0 - 0.32 * ah, z0 + 14.5 * k * FL)
        legs = []
        for sx in (-1.0, 1.0):
            legs.append([post, (l0 + sx * 3.4 * k * FW, y0 - 0.66 * ah, z0 + 7.5 * k * FL), (l0 + sx * hw, y0 - 0.05, z0 + 4.5 * k * FL)])
        # A strap leg on the far side of the foot, or any leg seen from
        # behind, goes under the sock; the others over it.
        back_view = ctx.view.c < -0.25
        over = [not back_view and ctx.view.depth(sub3(path[-1], A)) > -0.5 * hw for path in legs]

        def thong(path: List[Vec3]) -> None:
            q = [ctx.p(v) for v in path]
            pt.line(q, INK, 1.25, smooth=True)
            pt.line(q, strap, 0.75, smooth=True)

        for path, o_ in zip(legs, over):
            if not o_:
                thong(path)
        split = [(l0 + inner * 1.1 * k * FW, y0 - 0.34 * ah, z0 + 14.0 * k * FL), (l0 + inner * 1.25 * k * FW, y0 - 0.12 * ah, z0 + 18.0 * k * FL)]
        pt.region([hull(ctx.p(q) for q in sole + top + collar)], TABI, smooth=True)
        if not back_view:
            pt.line([ctx.p(q) for q in split], shade(TABI, 0.3), FINE)
        for path, o_ in zip(legs, over):
            if o_:
                thong(path)
        p = _part(f"{depth}_foot__footwear", f"{depth}_leg_foot", zmap[f"{depth}_leg_foot"] + LAYER["footwear"], pt, f"Geta - {depth}", feature)
        if p:
            out.append(p)
        K = j[f"{side}_knee"]
        pc = ctx.new()
        aa, bb = segment(K, A, 0.84, 1.0)
        tube3(ctx, pc, aa, bb, lerp(rc, ra, 0.84) + 0.5, ra + 0.6, TABI, round_a=False)
        p = _part(f"{depth}_leg_l__footwear", f"{depth}_leg_l", zmap[f"{depth}_leg_l"] + LAYER["footwear"], pc, f"Tabi - {depth}", feature)
        if p:
            out.append(p)
    return out


__all__ = ["accessory_parts", "drape_color", "foot_points", "footwear_parts", "legwear_parts", "outer_parts", "skirt_loft", "top_parts"]
