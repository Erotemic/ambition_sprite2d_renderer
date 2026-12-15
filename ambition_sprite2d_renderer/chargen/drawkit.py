"""What every drawing module of the generator shares: the view context, the
rig part record, and the painting helpers for lofts, limbs and surface lines.

A :class:`Part` is one rig part of one view: a name, the bone it rides, its
paint order (``z``), an optional opacity channel (an expression, the blink)
and an optional ``feature`` (a swappable component, ``"slot:kind"``: the
document's ``features`` hide or show it, ``rigdoc.part_visible``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from ..core.curves import bezier
from .body import Figure
from .limbs import LimbOutline, LimbProfile
from .geometry import Loft, Point, Vec3, View, add3, capsule, capsule_band, column_bands, cross3, ellipse3, lerp, lerp2, loft_region, norm3, ring_runs, scale3, smoothstep, sub3, tube, wrap180
from .svgout import FINE, INK, OUTLINE, Canvas, El, SvgFragment, Paint, luminance, mix, shade, style

Margin = Callable[[float, float], float]
#: (depth word, the character's side, the side's sign on ``l``)
SIDES = (("near", "right", -1.0), ("far", "left", 1.0))


@dataclass
class Part:
    name: str
    bone: str
    z: float
    els: List[El | SvgFragment]
    label: str
    opacity: Optional[str] = None
    opacity_default: Optional[int] = None
    feature: Optional[str] = None
    # An authored outline behind other articulated parts. Replacing its
    # parent with hand-drawn art must also remove this generated backing.
    backing_for: Optional[str] = None
    # Optional auxiliary attachment: parent bone, projected pivot (cm).
    attachment: Optional[Tuple[str, Point]] = None
    # Optional independently ordered garment layer; "fixed" opts out of
    # animated depth. Unmarked parts inherit their limb segment.
    depth_layer: Optional[str] = None


@dataclass
class Ctx:
    fig: Figure
    view: View
    cv: Canvas
    skin: str = ""
    skin_sh: str = ""
    skin_dk: str = ""
    hair: str = ""
    extra: Dict[str, object] = field(default_factory=dict)

    def p(self, v: Vec3) -> Point:
        return self.view.project(v)

    def new(self) -> Paint:
        return Paint(self.cv)

    @property
    def plan(self) -> Dict[str, object]:
        return self.extra["plan"]  # type: ignore[return-value]


def make_ctx(fig: Figure, view: View, cv: Canvas) -> Ctx:
    ctx = Ctx(fig=fig, view=view, cv=cv)
    pal = fig.spec.palette
    ctx.skin = pal.skin
    ctx.skin_sh = shade(pal.skin, 0.16)
    ctx.skin_dk = shade(pal.skin, 0.34)
    ctx.hair = pal.hair
    ctx.extra["plan"] = outfit_plan(fig)
    return ctx


# ---- painting -----------------------------------------------------------------------------


#: Human skin darker than this gets a sheen on its lit edge: on deep skin a
#: shade alone sinks into the outline and the form does not read at sprite
#: size. The deepest tone before 2026-10-25 (``#4f2f1e``, 0.21) is above it,
#: so the earlier art is unchanged.
DEEP_SKIN = 0.2


def sheen(ctx: Ctx, color: str) -> bool:
    """Whether ``color`` is deep human skin, which shows its form by a sheen."""
    return color == ctx.skin and ctx.fig.species == "human" and luminance(color) < DEEP_SKIN


def shaded_region(ctx: Ctx, pt: Paint, loft: Loft, y0: float, y1: float, color: str, margin: Optional[Margin] = None, *,
                  ink: bool = True, shade_frac: float = 0.2, shade_cap: float = 3.0, lit: bool = False) -> bool:
    """A region of ``loft`` in ``color``, shaded on its left edge; ``lit``
    adds a light band on its right edge. A style with a ``rim`` puts its
    light band on every shaded region."""
    polys = loft_region(ctx.view, loft, y0, y1, margin)
    if not polys:
        return False
    st = style()
    pt.region(polys, color, ink=ink)
    if shade_frac > 0.0:
        pt.flat(column_bands(ctx.view, loft, y0, y1, margin, side="left", frac=shade_frac * st.shade_band, cap=shade_cap * st.shade_band),
                shade(color))
    if st.rim > 0.0 and (lit or shade_frac > 0.0):
        pt.flat(column_bands(ctx.view, loft, y0, y1, margin, side="right", frac=st.rim, cap=1.6 * st.rim / 0.08, y_from=0.03, y_to=0.85),
                mix(color, "#fffaf0", st.rim_mix))
    elif lit or sheen(ctx, color):
        pt.flat(column_bands(ctx.view, loft, y0, y1, margin, side="right", frac=0.08, cap=1.2, y_from=0.05, y_to=0.7),
                mix(color, "#fffaf0", 0.18))
    return True


def shaded_open_loft(ctx: Ctx, pt: Paint, loft: Loft, y0: float, y1: float,
                     color: str, **kwargs) -> None:
    """An unbroken skin segment with ink along its sides but open ends.

    Use for lofts joined on matching cross-sections, not for clothing hems.
    Butt-ended strokes meet on the shared ring without a dark transverse seam.
    """
    count = max(2, math.ceil((y1-y0)/.5))
    rows = [ring_runs(ctx.view, loft, y0+(y1-y0)*i/count)[0] for i in range(count+1)]
    for edge in ([r.left for r in rows], [r.right for r in rows]):
        pt.line(edge, INK, 2*style().outline, smooth=False, fixed=True, cap="butt")
    shaded_region(ctx, pt, loft, y0, y1, color, ink=False, **kwargs)


def anterior_form_shading(ctx: Ctx, pt: Paint, surface: Loft, color: str,
                          y0: float, y1: float, margin: Optional[Margin] = None, *, ink: bool = True) -> bool:
    """Cel-light a clothed chest without tracing two anatomical volumes.

    A shallow curved tone on the lower chest follows the shared garment
    surface. It is subordinate to the ordinary side shading and does not
    produce dark islands when the raw normals of the clearance envelope
    change abruptly. Loose fabric gets a much weaker form cue.
    """
    fig = ctx.fig
    if not fig.female or fig.spec.body.bust_profile != "natural":
        return False
    polys = loft_region(ctx.view, surface, y0, y1, margin)
    if not polys:
        return True
    pt.region(polys,color,ink=ink)
    st = style()
    if fig.torso.forward_bumps:
        volume = fig.torso.forward_bumps[0]
        strength = smoothstep(.06,.70,fig.spec.body.bust)
        fit = fig.spec.outfit.top_fit
        drape = {"fitted":1.,"regular":.80,"relaxed":.38,"baggy":.16}.get(fit,.72)
        span = volume.lower_span*fig.T
        apex = volume.apex
        if strength > 0. and drape > .20:
            def shadow(alpha,y):
                a = math.radians(wrap180(alpha))
                if abs(a) >= math.pi/2:
                    return -1.
                t = abs(math.sin(a))**.84
                # Follow the broad lower poles, leaving the middle almost
                # flat and rolling the fabric up at its lateral edges.
                lobe = max(0.,1.-((t-.48)/.47)**2)
                center = apex+span*(.35+.32*lobe)
                half = span*.19*lobe**1.4*(.35+.65*strength)*drape
                # Light from camera-right: less shadow thickness there.
                facing_x = math.sin(a+math.radians(ctx.view.yaw))
                half *= .86-.26*facing_x
                field = min(lobe-.01,(half-abs(y-center))/span)
                return min(field,margin(alpha,y)) if margin is not None else field
            pt.flat(loft_region(ctx.view,surface,max(y0,apex),min(y1,apex+span),
                                shadow,step=.20*fig.k),shade(color,.04+.065*strength*drape),smooth=True)
    pt.flat(column_bands(ctx.view,surface,y0,y1,margin,side="left",frac=.16*st.shade_band,
                         cap=2.8*st.shade_band),shade(color,.18))
    if st.rim > 0.:
        pt.flat(column_bands(ctx.view,surface,y0,y1,margin,side="right",frac=st.rim,
                             cap=1.6*st.rim/.08,y_from=.03,y_to=.85),mix(color,"#fffaf0",st.rim_mix))
    return True


def tube3(ctx: Ctx, pt: Paint, a: Vec3, b: Vec3, r0: float, r1: float, color: str, *, band: bool = True,
          round_a: bool = True, round_b: bool = True, joint_b: bool = False,
          shoulder_backing: Optional[Paint] = None, crease: float = 1.0,
          shoulder: bool = False, profile: Optional[LimbProfile] = None,
          span: Tuple[float, float] = (0., 1.), soft_joint: bool = False,
          joint_backing: Optional[Paint] = None) -> None:
    """A limb tube between 3D points. ``joint_b``: the B end is a joint the
    next limb (drawn UNDER this one) continues from: its cap gets a thin
    crease instead of a full outline, so an elbow or a knee reads as one
    limb bending, not two tubes stacked."""
    if profile is not None:
        _profiled_limb(ctx, pt, profile, span, color, band=band, round_a=round_a,
                      round_b=round_b, joint_b=joint_b, shoulder_backing=shoulder_backing, crease=crease, soft_joint=soft_joint,
                      joint_backing=joint_backing)
        return
    A, B = ctx.p(a), ctx.p(b)
    st = style()
    # A deltoid joins the clavicle rather than sitting on it as a sphere.
    # The proximal cap has less sagittal width and less height than an
    # ordinary joint capsule. It is still authored in the upper-arm part,
    # rotating about the resolved shoulder joint.
    shaped = shoulder and round_a and ctx.fig.natural_upper_body
    if shaped:
        r0 *= math.hypot(ctx.view.c, .84 * ctx.view.s)

    def limb_polygon(n: int = 10) -> List[Point]:
        full = tube(A, B, r0, r1, round_a=round_a, round_b=round_b, n=n)
        if shaped:
            ux, uy = B[0]-A[0], B[1]-A[1]
            length = math.hypot(ux, uy) or 1.
            ux, uy = ux/length, uy/length
            split = n+1 if round_b else 2
            for i in range(split, len(full)):
                x, y = full[i]
                t = min(0., (x-A[0])*ux + (y-A[1])*uy)
                full[i] = (x-.40*t*ux, y-.40*t*uy)
        return full

    if shoulder_backing is not None and round_a:
        # The proximal cap is outlined behind the torso, but filled on the
        # moving sleeve. Outside the torso its silhouette stays inked; over
        # the torso the shoulder reads as an ordinary cloth seam. The distal
        # cap and the long edges stay on the arm, above the torso.
        n = 10
        full = limb_polygon(n)
        split = n + 1 if round_b else 2
        b_arc, a_arc = full[:split], full[split:]
        shoulder_backing.line(a_arc, INK, 2 * st.outline, smooth=False, fixed=True)
        if joint_b:
            pt.line([a_arc[-1], b_arc[0]], INK, 2 * st.outline, smooth=False, fixed=True)
            pt.line([b_arc[-1], a_arc[0]], INK, 2 * st.outline, smooth=False, fixed=True)
        else:
            pt.line([a_arc[-1], *b_arc, a_arc[0]], INK, 2 * st.outline, smooth=False, fixed=True)
        pt.flat([full], color)
        pt.line(a_arc[2:-2], shade(color, 0.27), FINE * .85)
        if joint_b and crease > 0.0:
            pt.line(b_arc[2:-2], shade(color, 0.25), FINE * .65 * crease)
    elif joint_b and round_a:
        n = 10
        full = limb_polygon(n)
        b_arc, a_arc = full[: n + 1], full[n + 1:]
        open_path = [b_arc[-1]] + a_arc + [b_arc[0]]
        pt.line(open_path, INK, 2 * st.outline, smooth=False, fixed=True)
        pt.flat([full], color)
        if crease > 0.0:
            pt.line(b_arc[2:-2], shade(color, 0.45 if crease == 1.0 else 0.26), FINE * 0.8 * crease)
    else:
        pt.region([limb_polygon()], color)
    if band:
        pt.flat([capsule_band(A, B, r0, r1, 0.38 * min(r0, r1) * st.shade_band)], shade(color))
        if st.rim > 0.0:
            pt.flat([capsule_band(A, B, r0, r1, 2.0 * st.rim * min(r0, r1), side="right")], mix(color, "#fffaf0", st.rim_mix))
        elif sheen(ctx, color):
            pt.flat([capsule_band(A, B, r0, r1, 0.16 * min(r0, r1), side="right")], mix(color, "#fffaf0", 0.18))


def _profiled_limb(ctx: Ctx, pt: Paint, profile: LimbProfile, span: Tuple[float,float], color: str, *,
                  band: bool, round_a: bool, round_b: bool, joint_b: bool,
                  shoulder_backing: Optional[Paint], crease: float, soft_joint: bool = False,
                  joint_backing: Optional[Paint] = None) -> None:
    outline=profile.outline(ctx.view,*span,round_a=round_a,round_b=round_b)
    st=style()
    # The underlying skin cap can print a dark ring through the upper
    # sleeve when the forearm enters a foreground depth lane. Soften both
    # anatomical and cloth caps in the opt-in continuous treatment.
    continuous = ctx.fig.spec.outfit.sleeve_joint_ink == "continuous"
    # A sewn trouser knee uses the same backed hinge as a continuous
    # sleeve, independently of the character's sleeve configuration.
    soft_elbow = (soft_joint or continuous) and profile.kind == "forearm" and round_a and span[0] == 0.
    soft_knee = soft_joint and profile.kind == "calf" and round_a and span[0] == 0.
    soft_hinge = soft_elbow or soft_knee
    if profile.kind in ("forearm", "calf") and round_a and span[0] == 0.:
        # Full circular joint backing. Both adjoining profiles meet this
        # radius, so the outside of the hinge stays inked as either bone
        # rotates; the upper fill and lower rails cover the interior ink.
        x,y=profile.center(ctx.view,0.)
        r=profile.projected_radius(ctx.view,0.)
        hub=[(x+r*math.cos(math.tau*i/24),y+r*math.sin(math.tau*i/24)) for i in range(24)]
        # A continuous hinge is not a separately outlined disk. Keep
        # its fill as a joint bridge and retain the rails and silhouette.
        if soft_hinge:
            # Restore the external silhouette behind BOTH adjoining fills.
            # This must not paint a ring over the proximal limb.
            if joint_backing is not None:
                joint_backing.region([hub],st.ink)
            pt.flat([hub],color)
        else:
            pt.region([hub],color)
    # The entire proximal contour is still attached to the arm, but its
    # silhouette ink sits behind the trunk. The torso covers the buried
    # edges at rest; they reappear automatically when the arm swings out.
    # Do not erase the contour permanently or paint a fixed torso patch.
    blend = shoulder_backing is not None and round_a and profile.kind == "upper_arm" and span[0] == 0.
    split = 0
    if blend:
        split = max(i for i,t in enumerate(outline.fractions) if t <= profile.axilla_end + 1e-8)
    if shoulder_backing is not None and round_a:
        shoulder_backing.line(outline.start_cap,INK,2*st.outline,smooth=False,fixed=True)
    elif not soft_hinge:
        pt.line(outline.start_cap,INK,2*st.outline,smooth=False,fixed=True)
    for rail, opposite in ((outline.negative,outline.positive), (outline.positive,outline.negative)):
        if blend:
            shoulder_backing.line(rail,INK,2*st.outline,smooth=False,fixed=True)
            # The visible crease grows into a full silhouette stroke. If
            # the arm lifts clear of the body, the full backing is visible
            # instead, including the tapered part of the foreground ink.
            _tapered_rail_ink(pt, rail, opposite, outline.fractions, profile.axilla_end)
        else:
            # The knee's circular backing provides the round silhouette;
            # a round-ended rail would add a small spur beyond the hinge.
            cap = "butt" if profile.kind in ("thigh", "calf") or (continuous and soft_elbow) else "round"
            pt.line(rail,INK,2*st.outline,smooth=False,fixed=True,cap=cap)
    if not joint_b:
        pt.line(outline.end_cap,INK,2*st.outline,smooth=False,fixed=True)
    pt.flat([outline.polygon],color)
    if band:
        # A rectangular band ending at the elbow ring reads like a cut
        # or stripe across the skin. Taper on both sides of the articulated
        # hinge; a sleeve hem still retains its normal edge shading.
        fade = .22 if profile.kind in ("upper_arm", "thigh") else 0.
        tip = .20 if profile.kind in ("upper_arm", "thigh") and span[1] == 1. else 0.
        if profile.kind in ("forearm", "calf") and span[0] == 0.:
            fade = .22
        if profile.cloth:
            if profile.kind == "upper_arm":
                fade = .40
            band_width = .14 if profile.cloth in ("jersey", "woven", "knit") else .17
            darkness = .17
            if profile.cloth == "trousers":
                # Keep the side tone subordinate to the trouser silhouette.
                # Taper across both the seat and the knee instead of making
                # the overlapping pieces read as separate panels.
                band_width = .13
                darkness = .13
                if profile.kind == "thigh":
                    fade, tip = .36, .22
            if profile.kind == "upper_arm":
                # On the arm whose shaded rail faces the torso, a full
                # edge band reads as a triangular stain over the sleeve
                # head in a front view. The armhole seam already defines
                # that boundary. Keep only a narrow, light reflected tone.
                i = len(outline.fractions)//2
                a,b = outline.negative[i],outline.positive[i]
                y = profile.a[1]+(profile.b[1]-profile.a[1])*outline.fractions[i]
                r = ctx.fig.torso.section(y)
                trunk_x = ctx.p((r.cl,y,r.cz))[0]
                left,right = sorted((a[0],b[0]))
                if abs(left-trunk_x) < abs(right-trunk_x):
                    front = smoothstep(.12,.85,abs(ctx.view.c))
                    band_width *= 1.-.70*front
                    darkness *= 1.-.40*front
            pt.flat([outline.band(band_width*st.shade_band,root_fade=fade,tip_fade=tip)],shade(color,darkness))
        else:
            pt.flat([outline.band(.19*st.shade_band,root_fade=fade,tip_fade=tip)],shade(color))
        if st.rim>0.:
            # A matte trouser leg should not acquire a bright, rigid
            # specular stripe ending at its articulated knee.
            rim_scale = .56 if profile.cloth == "trousers" else 1.
            pt.flat([outline.band(st.rim*rim_scale,right=True,root_fade=fade,tip_fade=tip)],mix(color,"#fffaf0",st.rim_mix*rim_scale))
        elif sheen(ctx,color):
            pt.flat([outline.band(.08,right=True,root_fade=fade,tip_fade=tip)],mix(color,"#fffaf0",.18))
    if continuous and soft_elbow and profile.cloth:
        # At a foreground crossing, retain a gentle cloth edge even if
        # the structural silhouette backing is occluded by the trunk.
        pt.line(outline.start_cap[2:-2],shade(color,.14),st.outline*.26,
                smooth=False,fixed=True,cap="butt")
    if blend:
        _axillary_fold(ctx, pt, outline, profile, split, color, soft=soft_joint or continuous)
    elif shoulder_backing is not None and round_a:
        pt.line(outline.start_cap[2:-2],shade(color,.27),FINE*.85,smooth=False)
    if joint_b and crease>0.:
        if profile.kind in ("upper_arm", "thigh"):
            _joint_fold(ctx, pt, profile, outline, color, crease)
        else:
            pt.line(outline.end_cap[2:-2],shade(color,.25),FINE*.65*crease,smooth=False)


def _joint_fold(ctx: Ctx, pt: Paint, profile: LimbProfile, outline: LimbOutline,
                color: str, crease: float) -> None:
    """A short inner fold, not an annular seam around the joint.

    The crease belongs to the proximal part. Use the resting bend only to
    choose its inside; the actual skeleton and bend branch are untouched.
    """
    side = "right" if profile.a[0] < 0 else "left"
    distal = "wrist" if profile.kind == "upper_arm" else "ankle"
    a,b,c = (ctx.p(q) for q in (profile.a,profile.b,ctx.fig.joints[f"{side}_{distal}"]))
    u = (b[0]-a[0],b[1]-a[1]); v = (c[0]-b[0],c[1]-b[1])
    cross = u[0]*v[1]-u[1]*v[0]
    if abs(cross) < 1e-6:
        return
    rail = outline.positive if cross > 0 else outline.negative
    edge = rail[-1]
    # A shallow fold runs from the inside contour toward the olecranon,
    # fading before it reaches the opposite rail.
    x,y = edge; X,Y = b
    q = (x+.48*(X-x)+.025*u[0], y+.48*(Y-y)+.025*u[1])
    end = (x+.78*(X-x)+.045*u[0], y+.78*(Y-y)+.045*u[1])
    pt.line([(x+.14*(X-x),y+.14*(Y-y)),q,end],shade(color,.22),FINE*.68*crease)


def _tapered_rail_ink(pt: Paint, rail: Sequence[Point], opposite: Sequence[Point],
                       fractions: Sequence[float], axilla: float) -> None:
    """Outside half of the arm's usual outline, fading in below the fold.

    The full-width silhouette is carried by the backing. This filled strip
    only restores the part of the outline that should be visible OVER the
    trunk. Compute outward normals from the local contour tangent; choose
    their sign using the opposite rail of the same section.
    """
    width = style().outline
    outside = []
    for i, ((x,y), (X,Y), t) in enumerate(zip(rail, opposite, fractions)):
        u,v = rail[max(0,i-1)],rail[min(len(rail)-1,i+1)]
        dx,dy = v[0]-u[0],v[1]-u[1]
        length = math.hypot(dx,dy) or 1.
        nx,ny = -dy/length,dx/length
        if nx*(x-X)+ny*(y-Y) < 0.:
            nx,ny = -nx,-ny
        w = width*smoothstep(axilla-.045,axilla+.16,t)
        outside.append((x+w*nx,y+w*ny))
    pt.flat([list(rail)+outside[::-1]],style().ink)


def _axillary_fold(ctx: Ctx, pt: Paint, outline: LimbOutline, profile: LimbProfile,
                  split: int, color: str, *, soft: bool = False) -> None:
    """A tapered interior fold, distinct from the backed silhouette ink.

    Choose the rail toward the projected trunk in this view. The cloth
    seam follows the sleeve head; bare skin gets only a short soft crease.
    The shape lives on the upper-arm part and does not bind it to the trunk.
    """
    if split < 2:
        return
    t = outline.fractions[split//2]
    y = profile.a[1] + (profile.b[1]-profile.a[1])*t
    r = ctx.fig.torso.section(y)
    trunk_x = ctx.p((r.cl,y,r.cz))[0]
    a,b = outline.negative,outline.positive
    if abs(a[split//2][0]-trunk_x) > abs(b[split//2][0]-trunk_x):
        a,b = b,a
    skin = not profile.cloth and color == ctx.skin and profile.ease0 == profile.ease1 == 0.
    if profile.cloth:
        # The sleeve head is a sewn edge, not a second outlined limb.
        # Follow the medial half of the cap and shorten the seam at the
        # axilla. Fade the small cloth fold into the sleeve interior.
        cap = outline.start_cap if a is outline.negative else outline.start_cap[::-1]
        # The anatomical cap can extend under the clavicle. Keep the
        # visible sewn seam near the actual arm socket instead of tracing
        # that buried edge all the way up to the collar. Use a single
        # smooth curve through the medial arm envelope.
        center = outline.start_cap[len(outline.start_cap)//2]
        start = lerp2(cap[len(cap)*5//12], center, .035)
        rail = [lerp2(x,y,.055) for x,y in zip(a[:split+1],b[:split+1])]
        end = rail[-1]
        c1 = lerp2(start,rail[min(1,split)],.85)
        c2 = lerp2(rail[max(1,split//2)],end,.30)
        seam = bezier(start,c1,c2,end,n=16)
        tint = shade(color, .14 if soft else .25 if profile.cloth in ("tailored","canvas") else .18)
        pt.line(seam,tint,FINE*(.42 if soft else .94 if profile.cloth in ("tailored","canvas") else .72),smooth=False)
        return
    # Taper a small cel-shadow into the axilla rather than drawing a dark
    # U around the whole limb. Never put shading outside the arm fill.
    inner, edge = [], []
    for i in range(split+1):
        f = i / split
        w = (.105 if skin else .09)*smoothstep(.14, .85, f)*smoothstep(1.,.72,f)
        x,y = a[i]; X,Y = b[i]
        edge.append((x,y)); inner.append((x+(X-x)*w,y+(Y-y)*w))
    pt.flat([edge+inner[::-1]],shade(color,.19 if skin else .20))
    if not skin:
        # A set-in sleeve has a seam, not an anatomical black outline.
        # Trace the cap and medial edge with the garment's own shade.
        seam = outline.start_cap if a is outline.negative else outline.start_cap[::-1]
        pt.line(seam[3:]+a[1:split+1],shade(color,.26),FINE*.76,smooth=False)
    else:
        pt.line(a[max(1,split//2):split+1],shade(color,.24),FINE*.62,smooth=False)


def thigh_radius(ctx: Ctx) -> float:
    """Projected transverse radius of the oval upper-thigh root.

    The rest leg axis is nearly vertical: use the horizontal support radius
    of the elliptical cross-section with the existing round joint caps.
    """
    depth = getattr(ctx.fig, "thigh_depth", ctx.fig.leg_r[0])
    return math.hypot(ctx.view.c * ctx.fig.leg_r[0], ctx.view.s * depth)


def hip_opening(fig: Figure, *, overlap: float = 0.0) -> Margin:
    """The saddle-shaped bottom of a pelvis panel, above each leg.

    ``overlap`` is a height allowance in cm, not a change to the skeleton.
    Legwear extends farther than its underlayer to hide its seam.
    """
    def margin(a: float, y: float) -> float:
        lift = 0.07 * fig.T * math.sin(math.radians(a)) ** 2
        return fig.y_crotch - lift + overlap - y
    return margin


def segment(a: Vec3, b: Vec3, t0: float, t1: float) -> Tuple[Vec3, Vec3]:
    return (add3(a, scale3(sub3(b, a), t0)), add3(a, scale3(sub3(b, a), t1)))


def visible(ctx: Ctx, alpha: float, thresh: float = 0.1) -> bool:
    return ctx.view.facing(alpha) > thresh


def surface_line(ctx: Ctx, loft: Loft, pts: Sequence[Tuple[float, float]], out: float = 0.05, thresh: float = 0.08) -> List[List[Point]]:
    """The visible stretches of a line on a loft, given as (alpha, y) points."""
    runs: List[List[Point]] = []
    cur: List[Point] = []
    for a, y in pts:
        if ctx.view.facing(a) > thresh:
            cur.append(ctx.p(loft.point(a, y, out)))
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return [r for r in runs if len(r) >= 2]


def surface_polyline(ctx, pt, shell, points, color, width=FINE):
    """Project evenly sampled trim along a curved surface."""
    if len(points) < 2:
        return
    samples = []
    for (a, y), (b, z) in zip(points, points[1:]):
        n = max(1, math.ceil(max(abs(b-a)/3., abs(z-y)/(.035*ctx.fig.T))))
        samples.extend((lerp(a,b,i/n), lerp(y,z,i/n)) for i in range(n))
    samples.append(points[-1])
    for run in surface_line(ctx, shell, samples, out=.12*ctx.fig.k, thresh=.10):
        pt.line(run, color, width, smooth=False)


def insignia(ctx: Ctx, pt: Paint, c: Vec3, n: Vec3, r: float, thresh: float = 0.15) -> None:
    """The badge of the Faction of Steel at ``c`` on a surface of normal
    ``n``: a white five-point star on an olive roundel in a brass rim, drawn
    in the plane of the surface (an invented emblem). Not drawn when the
    surface faces away from the camera."""
    from .spec import UNIFORM

    n = norm3(n)
    if n[2] * ctx.view.c - n[0] * ctx.view.s < thresh:
        return
    u = norm3(cross3((0.0, -1.0, 0.0), n))
    up = norm3(cross3(n, u))
    rim = [ctx.p(q) for q in ellipse3(c, u, up, r, r, 14)]
    pt.region([rim], UNIFORM["brass"], outline=FINE * 0.7)
    pt.flat([[ctx.p(q) for q in ellipse3(add3(c, scale3(n, 0.05)), u, up, 0.74 * r, 0.74 * r, 14)]], UNIFORM["dark_olive"])
    star = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = (0.62 if i % 2 == 0 else 0.25) * r
        star.append(ctx.p(add3(c, add3(scale3(n, 0.08), add3(scale3(u, rr * math.cos(a)), scale3(up, rr * math.sin(a)))))))
    pt.flat([star], "#f4f1e6")


def dark_of(c: str) -> str:
    """Brows and lashes: a dark version of the hair, never pale."""
    d = shade(c, 0.45)
    return mix(d, "#2a211d", 0.5) if luminance(d) > 0.35 else d


# ---- margins (coverage) ------------------------------------------------------------------


def all_of(*ms: Margin) -> Margin:
    return lambda a, y: min(m(a, y) for m in ms)


def between(y0: float, y1: float) -> Margin:
    return lambda a, y: min(y - y0, y1 - y)


def bands(centers: Sequence[float], half: float) -> Margin:
    return lambda a, y: max(half - abs(wrap180(a - c)) for c in centers) * 0.2


def half_of(side: str, overlap: float = 12.0) -> Margin:
    """The half of a loft on the character's ``side`` (right: alpha < 0),
    reaching ``overlap`` degrees past the middle at the front and the back."""
    centre = -90.0 if side == "right" else 90.0
    return lambda a, y: (90.0 + overlap - abs(wrap180(a - centre))) * 0.2


# ---- the outfit's plan ------------------------------------------------------------------


def outfit_plan(fig: Figure) -> Dict[str, object]:
    o = fig.spec.outfit
    T = fig.T
    plan: Dict[str, object] = {}
    top_hem = {
        "tshirt": fig.y_hipw - 0.02 * T,
        "shirt": fig.y_hipw + 0.02 * T,
        "blouse": fig.y_hipw - 0.04 * T,
        "sweater": fig.y_hipw,
        "tunic": fig.y_crotch + o.tunic_extension * T,
    }[o.top]
    tucked = o.tucked and o.top != "tunic"
    plan["tucked"] = tucked
    plan["top_hem"] = fig.y_belt + 0.04 * T if tucked else top_hem
    outer = o.outer
    knee_y = fig.joints["right_knee"][1]
    # Hems near the feet are measured from the soles (geta raise them).
    sole = fig.sole_y
    hem = {"waist": fig.y_belt + 0.04 * T, "hip": fig.y_hipw + 0.12 * T, "knee": knee_y + 0.06 * T, "ankle": sole - 0.075 * fig.H,
           "midcalf": lerp(knee_y + 0.06*T, sole - 0.075*fig.H, .52)}[o.outer_length]
    if outer == "jacket" and o.outer_finish == "three_piece" and o.outer_length == "hip":
        # A tailored lounge jacket covers the seat but remains one torso part.
        hem = fig.y_crotch - .025*T
    if outer == "vest":
        hem = fig.y_belt + 0.16 * T
    if outer == "cardigan" and o.outer_length == "ankle":
        hem = knee_y + 0.06 * T
    if outer == "apron":
        hem = knee_y + (0.06 * T if o.outer_length == "knee" else 0.5 * (sole - 0.075 * fig.H - knee_y))
    if outer == "robe":
        hem = sole - 0.06 * fig.H
    if outer == "kimono":
        # A kimono's hem is at the ankles, over the top of the foot.
        hem = sole - 0.042 * fig.H
    if outer == "field_jacket":
        # A field jacket always ends at the hips, on the torso.
        hem = fig.y_hipw + 0.08 * T
    plan["outer_hem"] = hem
    plan["outer_t"] = {"vest": 0.6, "jacket": 0.95, "coat": 1.15, "robe": 1.1, "apron": 0.75, "cardigan": 0.8, "field_jacket": 1.0,
                       "kimono": 1.2}.get(outer, 0.0)
    plan["bottom_hem"] = {"skirt": knee_y + 0.04 * T, "long_skirt": sole - 0.085 * fig.H}.get(o.bottom)
    return plan


__all__ = [
    "Ctx", "Margin", "Part", "SIDES", "all_of", "bands", "between", "dark_of", "half_of", "insignia", "make_ctx", "outfit_plan", "segment",
    "shaded_region", "surface_line", "tube3", "visible",
]
