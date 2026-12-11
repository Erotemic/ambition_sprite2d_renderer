"""Short shoulder garments, authored from the body's resolved dimensions.

The capelet is not part of the hood or shirt. The mantle itself hangs from
its collar; at the sides a short flap follows each upper-arm bone, covering
its sleeve without pinning the elbow. This keeps the neckline stationary as
hands gesture and preserves the normal articulated sleeve/hand depth groups.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from .drawkit import Part, SIDES
from .geometry import lerp, wrap180, smoothstep
from .svgout import shade, light, style as ink_style


# The central cape sits outside the sleeve crown. Its flaps move with the
# shoulder, but must paint after their own sleeve and before the central
# cape. This is a garment constraint, not a change to the arm's anatomy.
FEATURE = 'mantle:short'
BODY_PART = 'mantle_body'


def sleeve_lane(cover_z, body_layers):
    """The foreground sleeve lane between the trunk and the cape itself."""
    lo = max((z for z in body_layers if z < cover_z), default=30.) + .12
    hi = cover_z - .12
    return (lo, hi) if lo < hi else None


def order_rest_parts(parts):
    """Resolve mantle order *after* the ordinary rest-arm depth pass.

    The arm pass may have raised the sleeve above the flap's original z.
    Restore their local order, then tuck the foreground upper sleeves and
    their flaps under the central cloth. Distal limbs are free to overlap
    it. The animated depth sorter uses the same sleeve lane.
    """
    cover = next((p for p in parts if p.name == BODY_PART and p.feature == FEATURE), None)
    if cover is None:
        return parts
    bounds = sleeve_lane(cover.z, (p.z for p in parts if p.bone in ('torso', 'pelvis')))
    torso_z = next((p.z for p in parts if p.name == 'torso'), 30.)
    groups = {}
    for depth, _, _ in SIDES:
        arm, flap = f'{depth}_arm_u', f'{depth}_mantle_flap'
        sleeves = [p for p in parts if p.bone == arm and not p.backing_for]
        if not sleeves:
            continue
        group = sorted(sleeves, key=lambda p: p.z)
        group.extend(p for p in parts if p.name == flap)
        groups[arm] = group
    changes = {}
    foreground = sorted((g for g in groups.values() if g[0].z > torso_z),
                        key=lambda g: g[0].z)
    for group in groups.values():
        # A flap authored before the rest pose-depth pass must never be
        # painted below its own upper sleeve, including on the far side.
        if group[-1].name.endswith('_mantle_flap'):
            changes[group[-1].name] = max(p.z for p in group[:-1]) + .08
    if bounds:
        lo, hi = bounds
        # Fit each entire group into the reserved interval, keeping both
        # sleeves' relative depth and their internal skin/cloth order.
        ordered = [p for group in foreground for p in group]
        for i, part in enumerate(ordered, 1):
            changes[part.name] = lerp(lo, hi, i / (len(ordered) + 1))
    return [replace(p, z=changes[p.name]) if p.name in changes else p for p in parts]


@dataclass(frozen=True)
class Mantle:
    color: str = '#87418e'
    lining: str = '#43274f'
    trim: str = '#c082b8'
    clasp: str = '#efb551'
    # The outer shoulder clearance is expressed in sleeve radii. The
    # garment's drop is expressed relative to shoulder-to-elbow reach.
    clearance: float = 1.32
    drop: float = .38
    folds: int = 2
    # Additional anterior opening, as a fraction of trunk height.
    neck_opening: float = 0.0
    # Continuous visible outer cloth with articulated underlaps.
    cut: str = "classic"

    def __post_init__(self):
        if self.clearance < 1.0 or not 0.15 <= self.drop <= .55 or not 0 <= self.folds <= 4 or not 0 <= self.neck_opening <= .12 or self.cut not in ("classic", "gathered"):
            raise ValueError('invalid short mantle fit')


def drape_point(a, t, *, neck_y, hem_y, collar_x, collar_z,
                shoulder_x, shoulder_z, back_drop, z0=0.0, front_opening=0.0,
                rounded=False):
    """One gathered surface in body coordinates, angle in radians.

    A slightly longer nape and rounded shoulder hem form the cape, with
    fabric gathered toward the central clasp instead of a horizontal stack.
    """
    c, s = math.cos(a), math.sin(a)
    # Gather the front at the clasp. At the outer shoulder allow the hem
    # to fall naturally below the sleeve crown.
    w = math.sin(t*math.pi/2) ** (.58 if rounded else .84)
    gather = max(0., c)**9
    rx = lerp(collar_x, shoulder_x, w)
    rz = lerp(collar_z, shoulder_z, w)
    if rounded:
        # Move outward before dropping to round over the sleeve crown.
        v = t**1.35
        hem = hem_y + back_drop*(1-c)/2 - .15*(hem_y-neck_y)*max(0.,c)**4
        y = lerp(neck_y, hem, v)
        y += front_opening*max(0.,c)**2.6*(1.-v)**1.5
    else:
        y = lerp(neck_y, hem_y + back_drop*(1-c)/2, t)
        y += (hem_y-neck_y)*.09*gather*t
        y += front_opening*max(0.,c)**2.6*(1.-t)**1.5
    return (rx*s, y, z0+rz*c)


def fit(ctx, style):
    return fit_figure(ctx.fig,style)


def fit_figure(f, style):
    shoulder = f.joints['right_shoulder']
    elbow = f.joints['right_elbow']
    upper = math.dist(shoulder, elbow)
    sleeve_r = (f.arm_r[0]+1.4*f.k) * style.clearance
    neck = f.neck.section(f.y_nb)
    chest = f.torso.section(f.y_sh+.15*f.T)
    return dict(neck_y=f.y_nb-.055*f.T,
                hem_y=shoulder[1]+style.drop*upper,
                collar_x=neck.rx+1.4*f.k,
                collar_z=max(neck.rzf,neck.rzb)+1.4*f.k,
                shoulder_x=abs(shoulder[0])+sleeve_r,
                shoulder_z=max(chest.rzf,chest.rzb)+2.8*f.k,
                back_drop=.10*f.T,z0=0.,front_opening=style.neck_opening*f.T,
                rounded=style.cut == "gathered")


FLAP_BONES = tuple(f'{depth}_mantle' for depth, _, _ in SIDES)
MAX_FLAP_SWING = 36.


def mantle_channels(world, rest):
    """Let cloth lift with a sleeve, but do not spin its collar with the arm.

    The auxiliary pivot is exactly the shoulder. Its parent remains the
    upper-arm bone, so it inherits the existing depth group and all shoulder
    translations. Counter-rotate only the cloth relative to that arm, using
    final solved world transforms, not the requested hand target.
    """
    out = {}
    for depth, _, _ in SIDES:
        bone, arm = f'{depth}_mantle', f'{depth}_arm_u'
        if bone not in world or bone not in rest:
            continue
        angle = wrap180((world[arm].angle-world['torso'].angle)
                        -(rest[arm].angle-rest['torso'].angle))
        # A short projection does not give a reliable cloth direction.
        # Use the actual elbow displacement and a smooth bounded response.
        elbow=f'{depth}_arm_l'
        ratio=math.dist(world[arm].origin,world[elbow].origin)/max(
            1e-8,math.dist(rest[arm].origin,rest[elbow].origin))
        lift=math.sin(math.radians(angle))
        follow=MAX_FLAP_SWING*math.tanh(1.6*lift)*smoothstep(.10,.58,ratio)
        # At very high arm elevations the fabric stays draped rather
        # than extending as a rigid spike from the shoulder.
        follow *= 1.-.52*smoothstep(75.,145.,abs(angle))
        out[bone] = follow-angle
        # Let the short underlap release a little around a lifted shoulder
        # instead of merely rotating a rigid strip. The fixed collar and
        # clasp retain their original transforms.
        out[f'bone.{bone}.scale_y'] = 1.+.13*smoothstep(10.,65.,abs(angle))*smoothstep(.12,.65,ratio)
    return out


def parts(ctx, zmap, style=Mantle()):
    """Gathered capelet with shoulder-pivoted, softly following side flaps."""
    if style.cut == "gathered":
        return gathered_parts(ctx,zmap,style)
    p = fit(ctx,style)
    v = ctx.view
    # Include the exact silhouette endpoints. An arc centered on the
    # camera avoids the duplicated seam at +/-180 in a rear view.
    angles = [math.radians(-v.yaw-90+180*i/72) for i in range(73)]
    def q(a,t): return ctx.p(drape_point(a,t,**p))
    def bound(value,a): return value(a) if callable(value) else value
    def region(pt,aa,lo,hi,color,ink=False):
        if len(aa)<2:return
        poly=[q(a,bound(lo,a)) for a in aa]+[q(a,bound(hi,a)) for a in reversed(aa)]
        if ink: pt.region([poly],color)
        else: pt.flat([poly],color)
    def runs(pred):
        run=[]
        for a in angles:
            if pred(a):run.append(a)
            elif run:
                if len(run)>1:yield run
                run=[]
        if len(run)>1:yield run
    def body_hem(a):
        # The outer flap overlaps the stationary shoulder. The root remains
        # under it, but the fixed body doesn't draw a second full-length hem
        # behind the moving fabric at the shoulder.
        return 1.-.12*smoothstep(.48,.90,abs(math.sin(a)))
    def fold_t(a,level):
        # The front gathers toward the clasp; back folds fall naturally
        # around the nape. Two distinct broad folds, not horizontal stripes.
        gather=max(0.,math.cos(a))**5
        return lerp(level,.72+(level-.5)*.28,gather)
    def paint(pt, aa, lo, hi, *, flap=False):
        # Paint the free outline, then the fill. Do not outline the root
        # of a moving flap or the hidden join under it.
        if not flap:
            pt.line([q(a,bound(lo,a)) for a in aa],ink_style().ink,
                    width=ink_style().outline*1.7,smooth=False,fixed=True)
            for a in (aa[0],aa[-1]):
                pt.line([q(a,bound(lo,a)+(bound(hi,a)-bound(lo,a))*t/16)
                         for t in range(17)],ink_style().ink,
                        width=ink_style().outline*1.7,smooth=False,fixed=True)
            # The body hem stays behind the overlap. Use a light seam at
            # the lateral join; retain strong ink on the exposed front/back.
            pt.line([q(a,bound(hi,a)) for a in aa],style.lining,
                    width=ink_style().outline*1.15,smooth=False,fixed=True)
        region(pt,aa,lo,hi,style.color)
        # Subtle side shading underneath the curved fold crests.
        shade_arc=[a for a in aa if math.sin(a+math.radians(v.yaw))<-.48]
        if shade_arc:
            region(pt,shade_arc,lo,hi,shade(style.color,.13))
        for i in range(style.folds):
            level=(i+1)/(style.folds+1)
            def edge(a,d):
                return min(bound(hi,a),max(bound(lo,a),fold_t(a,level)+d))
            # Taper the folds at the flap root and the exposed side ends.
            def width(a):
                return (.45+.55*abs(math.sin(a))) * (smoothstep(.53,.82,abs(math.sin(a))) if flap else 1.)
            region(pt,aa,lambda a:edge(a,-.048*width(a)),lambda a:edge(a,.043*width(a)),shade(style.color,.20))
            region(pt,aa,lambda a:edge(a,-.080*width(a)),lambda a:edge(a,-.048*width(a)),light(style.color,.19))
        # A narrow turned lining and highlighted binding, not a second
        # broad black outline. Only the exposed free edge receives ink.
        def hem(a,d):return max(bound(lo,a),bound(hi,a)-d)
        # The stationary cloth continues under the moving flap. Its binding
        # tapers out in that overlap, so lifting a shoulder does not reveal
        # a second dark belt across the same fabric.
        def edge_weight(a):
            return 1. if flap else 1.-smoothstep(.46,.90,abs(math.sin(a)))
        region(pt,aa,lambda a:hem(a,.069*edge_weight(a)),hi,style.lining)
        region(pt,aa,lambda a:hem(a,.069*edge_weight(a)),
               lambda a:hem(a,.043*edge_weight(a)),style.trim)
        if flap:
            # The family outline is already in cm. Do not multiply it by
            # the interior-line factor again (the crew uses 2.5).
            pt.line([q(a,bound(hi,a)) for a in aa],style.lining,
                    width=ink_style().outline*.92,smooth=False,fixed=True)
    out=[]
    pt=ctx.new()
    paint(pt,angles,0.,body_hem)
    out.append(Part(BODY_PART,'torso',34.0,pt.els,'Gathered shoulder mantle',
                    feature=FEATURE,depth_layer='fixed'))
    for depth,side,sign in SIDES:
        pt=ctx.new()
        for aa in runs(lambda a:sign*math.sin(a)>=.53):
            # Broad overlapping root, with the sides trimmed toward the
            # collar. The inner edge is deliberately not outlined.
            paint(pt,aa,lambda a:.64-.24*smoothstep(.53,.96,abs(math.sin(a))),1.,flap=True)
        if pt.els:
            arm=f'{depth}_arm_u';bone=f'{depth}_mantle'
            out.append(Part(f'{depth}_mantle_flap',bone,zmap[arm]+.8,pt.els,
                            f'{side.title()} shoulder flap',feature=FEATURE,
                            attachment=(arm,ctx.p(ctx.fig.joints[f'{side}_shoulder']))))
    if v.c>.14:
        x,y,z=drape_point(0.,.73,**p)
        r=2.35*ctx.fig.k
        pt=ctx.new()
        poly=[ctx.p((x+r*math.cos(t),y+r*math.sin(t),z+.5*ctx.fig.k))
              for t in [i*math.tau/32 for i in range(32)]]
        pt.region([poly],style.clasp,outline=.5)
        pt.dot(ctx.p((x-.40*r,y-.43*r,z+.5*ctx.fig.k)),.32*r,'#ffe2a3')
        out.append(Part('mantle_clasp','torso',35.0,pt.els,'Mantle clasp',feature=FEATURE))
    return out


def gathered_fold(a, level):
    """Ordered fold crests gathered toward the clasp on the front."""
    c = math.cos(a)
    return lerp(level + .065*max(0.,-c)**2, .79 + .085*(level-.5), max(0.,c)**3.2)


def gathered_parts(ctx, zmap, style):
    """One visible cape surface and two moving, unbound cloth underlaps.

    The body owns the neckline and entire decorative hem. The underlaps
    supply coverage during motion without adding a competing binding.
    """
    p = fit(ctx,style)
    v = ctx.view
    angles = [math.radians(-v.yaw-90+180*i/96) for i in range(97)]
    def q(a,t):
        return ctx.p(drape_point(a,t,**p))
    def polygon(aa,lo,hi):
        # Include the rounded longitudinal edges, not a straight chord
        # between the collar and hem rings. All shading uses this same cut.
        def rail(a,start,end):
            return [q(a,lerp(start,end,i/20)) for i in range(1,20)]
        return ([q(a,lo(a)) for a in aa]
                +rail(aa[-1],lo(aa[-1]),hi(aa[-1]))
                +[q(a,hi(a)) for a in reversed(aa)]
                +rail(aa[0],hi(aa[0]),lo(aa[0])))
    def band(pt,aa,lo,hi,col):
        if len(aa)>1:
            pt.flat([polygon(aa,lo,hi)],col)
    def runs(pred):
        run=[]
        for a in angles:
            if pred(a):run.append(a)
            elif run:
                if len(run)>1:yield run
                run=[]
        if len(run)>1:yield run
    zero=lambda a:0.
    one=lambda a:1.
    pt=ctx.new()
    pt.region([polygon(angles,zero,one)],style.color)
    for aa in runs(lambda a:math.sin(a+math.radians(v.yaw))<-.42):
        band(pt,aa,zero,lambda a:.82+.18*abs(math.sin(a+math.radians(v.yaw))),shade(style.color,.105))
    for i in range(style.folds):
        level=(i+1)/(style.folds+1)
        def crest(a):return gathered_fold(a,level)
        def width(a):
            c=max(0.,math.cos(a))
            return (.22+.78*(1.-c**3))*(.85+.15*abs(math.sin(a)))
        def edge(a,d):return min(.93,max(.025,crest(a)+d*width(a)))
        band(pt,angles,lambda a:edge(a,-.018),lambda a:edge(a,.105),shade(style.color,.23))
        band(pt,angles,lambda a:edge(a,-.092),lambda a:edge(a,-.018),light(style.color,.17))
    band(pt,angles,lambda a:.91,one,style.lining)
    band(pt,angles,lambda a:.923,lambda a:.957,style.trim)
    for aa in runs(lambda a:math.sin(a+math.radians(v.yaw))<-.48):
        band(pt,aa,lambda a:.923,lambda a:.957,shade(style.trim,.15))
    out=[Part(BODY_PART,'torso',34.,pt.els,'Gathered shoulder mantle',
              feature=FEATURE,depth_layer='fixed')]
    for depth,side,sign in SIDES:
        flap=ctx.new()
        for aa in runs(lambda a:sign*math.sin(a)>=.48):
            lo=lambda a:.54-.28*smoothstep(.48,.96,abs(math.sin(a)))
            hi=lambda a:.965
            flap.line([q(a,hi(a)) for a in aa],ink_style().ink,
                      width=ink_style().outline*1.5,smooth=False,fixed=True)
            band(flap,aa,lo,hi,shade(style.color,.08))
        if flap.els:
            arm=f'{depth}_arm_u'
            out.append(Part(f'{depth}_mantle_flap',f'{depth}_mantle',zmap[arm]+.8,
                       flap.els,f'{side.title()} shoulder underlap',feature=FEATURE,
                       attachment=(arm,ctx.p(ctx.fig.joints[f'{side}_shoulder']))))
    if v.c>.14:
        x,y,z=drape_point(0.,.83,**p)
        r=2.35*ctx.fig.k
        pt=ctx.new()
        poly=[ctx.p((x+r*math.cos(t),y+r*math.sin(t),z+.5*ctx.fig.k))
              for t in [i*math.tau/32 for i in range(32)]]
        pt.region([poly],style.clasp,outline=.5)
        pt.dot(ctx.p((x-.40*r,y-.43*r,z+.5*ctx.fig.k)),.32*r,'#ffe2a3')
        out.append(Part('mantle_clasp','torso',35.,pt.els,'Mantle clasp',feature=FEATURE))
    return out
