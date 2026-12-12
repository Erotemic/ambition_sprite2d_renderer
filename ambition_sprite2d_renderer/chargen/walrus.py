"""Walrus anatomy in the shared body frame, independent of NPC identity.

The tusks and whisker pads ride the head; the paddles ride the existing
limb bones.  Paddled foot geometry also supplies the planted sole samples.
"""
from __future__ import annotations

import math

from ..core.curves import catmull_rom_path
from .drawkit import Part
from .geometry import add3, hull, lerp2, norm3, scale3, sub3
from .svgout import FINE, light, mix, shade


def _oval(ctx, center, radii):
    """Projected silhouette of a spatial ellipsoid."""
    return hull(ctx.p(tuple(c + r*v for c,r,v in zip(center,radii,
                (math.cos(a)*math.cos(b),math.sin(b),math.sin(a)*math.cos(b)))))
                for a in (math.tau*i/20 for i in range(20))
                for b in (math.pi*i/12-math.pi/2 for i in range(13)))


def _tusk(ctx, sign):
    fig=ctx.fig; h=fig.hh
    root=fig.head.point(sign*28.,fig.fy(.69),.025*h)
    length=fig.spec.head.tusk_length
    stations=((0.,0.,0.),(.045,.15,.06),(.075,.34,.10),(.065,.53,.13),(.025,.72,.16))
    points=[add3(root,(sign*x*h,y*h*length,z*h*length)) for x,y,z in stations]
    path=catmull_rom_path([ctx.p(q) for q in points],closed=False,steps=5)
    left=[];right=[]
    for i,(x,y) in enumerate(path):
        a,b=path[max(0,i-1)],path[min(len(path)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; n=math.hypot(dx,dy) or 1.
        t=i/(len(path)-1); radius=h*(.003+.080*(1-t)**.8)
        left.append((x-dy*radius/n,y+dx*radius/n));right.append((x+dy*radius/n,y-dx*radius/n))
    pt=ctx.new();pt.region([left+right[::-1]],'#f5e8cf',outline=FINE*.8)
    pt.flat([right+[lerp2(a,b,.63) for a,b in zip(left,right)][::-1]],'#d4bd9d')
    return pt


def muzzle_parts(ctx):
    fig=ctx.fig; h=fig.hh; view=ctx.view
    if view.c < -.7:
        return []
    out=[]; col=mix(ctx.skin,'#e6e4ee',.52)
    # Far pad first, then near pad. Both roots are on the actual muzzle.
    for sign, side in sorted(((-1.,'right'),(1.,'left')),key=lambda s:view.depth((s[0],0.,0.))):
        facing=view.facing(sign*34.)
        if facing<-.18:
            continue
        far=facing<.35
        tusk=_tusk(ctx,sign)
        out.append(Part('walrus_tusk_'+side,'head',49.4 if far else 55.0,tusk.els,'Ivory tusk'))
        pt=ctx.new()
        center=fig.head.point(sign*25.,fig.fy(.615),.045*h)
        scale=.85+.15*fig.spec.head.whisker_pads
        radii=(.225*h*scale,.155*h*scale,.12*h*scale)
        pt.region([_oval(ctx,center,radii)],col,outline=FINE*.8,smooth=True)
        hi=add3(center,(-.036*h,-.055*h,.055*h))
        pt.flat([_oval(ctx,hi,(.118*h,.056*h,.047*h))],light(col,.13),smooth=True)
        for i,(dy,dx) in enumerate(((-.05,.29),(.002,.38),(.057,.37),(.106,.28))):
            start=add3(center,(sign*.095*h,(-.04+i*.038)*h,.105*h))
            length=fig.spec.head.whiskers
            end=add3(start,(sign*dx*h*length,dy*h*length,-.055*h*length))
            mid=add3(start,(sign*.55*dx*h*length,(dy*.48-.065)*h*length,.01*h))
            pt.line([ctx.p(start),ctx.p(mid),ctx.p(end)],'#eee2d2',max(.27,.011*h))
            pt.dot(ctx.p(start),.012*h,shade(col,.38))
        out.append(Part('walrus_pad_'+side,'head',49.6 if far else 55.1,pt.els,'Whisker pad'))
    if view.c>-.05:
        pt=ctx.new(); center=fig.head.point(0.,fig.fy(.515),.115*h)
        pt.region([_oval(ctx,center,(.118*h,.066*h,.083*h))],shade(ctx.skin,.60),outline=FINE*.8,smooth=True)
        for sign in (-1.,1.):
            if view.facing(sign*25.)>0:
                c=add3(center,(sign*.055*h,.012*h,.063*h))
                pt.flat([_oval(ctx,c,(.035*h,.015*h,.015*h))],'#20243a',smooth=True)
        out.append(Part('walrus_nose','head',55.3,pt.els,'Nose'))
    return out


def flipper_rest_chain(fig, sign, upper, lower, hand):
    """Seat the shoulder in the globular torso and drape the paddle forward.

    The joints follow the fitted body surface rather than a humanoid shoulder
    span. Segment lengths are retained for the shared articulation and IK.
    """
    y = fig.y_sh + .15 * fig.T
    angle = 70.0 + .5 * fig.spec.body.rest_arm_splay
    shoulder = fig.torso.point(sign * angle, y, -fig.arm_r[0] * .29)
    elbow_target = fig.torso.point(sign * (angle + 9.), y + upper * .88,
                                  fig.arm_r[1] * .24)
    elbow = add3(shoulder, scale3(norm3(sub3(elbow_target, shoulder)), upper))
    wrist_target = fig.torso.point(sign * (angle - 1.), elbow[1] + lower * .88,
                                  fig.arm_r[2] * .52)
    wrist = add3(elbow, scale3(norm3(sub3(wrist_target, elbow)), lower))
    tip_target = fig.torso.point(sign * (angle - 11.), wrist[1] + hand * .86,
                                fig.arm_r[2] * .75)
    return shoulder, elbow, wrist, norm3(sub3(tip_target, wrist))


def flipper_hand(ctx,side):
    """Broad curved fore-paddle, with no human digits or claw artwork."""
    fig=ctx.fig; j=fig.joints; w=j[f'{side}_wrist']; tip=j[f'{side}_handtip']
    u=norm3(sub3(tip,w)); length=math.dist(w,tip)
    # Flatten the paddle across the sagittal axis; thicken the wrist join.
    v=norm3((0.,-u[2],u[1])); a=norm3((1.,0.,0.))
    pt=ctx.new(); points=[]
    for t,wide,thick in ((-.16,.66,.78),(.12,1.,1.),(.42,1.2,.84),(.72,1.08,.54),(1.,.52,.26),(1.05,.02,.02)):
        c=add3(w,scale3(u,t*length))
        for angle in (math.tau*i/16 for i in range(16)):
            points.append(add3(c,add3(scale3(v,fig.arm_r[2]*wide*math.cos(angle)),scale3(a,fig.arm_r[2]*thick*math.sin(angle)))))
    pt.region([hull(ctx.p(q) for q in points)],ctx.skin,smooth=True)
    for s in (-.42,.42):
        a0=add3(w,add3(scale3(u,.66*length),scale3(v,s*fig.arm_r[2])))
        a1=add3(w,add3(scale3(u,.91*length),scale3(v,s*.72*fig.arm_r[2])))
        pt.line([ctx.p(a0),ctx.p(a1)],shade(ctx.skin,.34),FINE*.65)
    return pt.els


def foot_points(fig,side,k_size=1.):
    """Fan-shaped paddle, with its lower surface at the planted sole."""
    a=fig.joints[f'{side}_ankle']; k=fig.k*k_size; y=fig.sole_y
    s=-1. if side=='right' else 1.; h=y-a[1]; lo=[]; hi=[]
    for z,width,thick in ((-5.,4.8,.68),(-1.,7.,.94),(6.,9.,.72),(12.,10.,.48),(17.,8.,.30),(20.,4.,.16)):
        for sign in (-1.,1.):
            x=a[0]+s*.15*z*k+sign*width*k
            lo.append((x,y,a[2]+z*k));hi.append((x,y-thick*h,a[2]+z*k))
    collar=[(a[0]+5.0*k*math.cos(t),a[1],a[2]+4*k*math.sin(t)) for t in (math.tau*i/12 for i in range(12))]
    return lo,hi,collar


def flipper_foot(ctx,pt,side):
    lo,hi,collar=foot_points(ctx.fig,side)
    pt.region([hull(ctx.p(q) for q in lo+hi+collar)],ctx.skin,smooth=True)
    a=ctx.fig.joints[f'{side}_ankle'];k=ctx.fig.k;s=-1. if side=='right' else 1.
    for x in (-3.5,3.5):
        path=[(a[0]+(x+s*z*.15)*k,ctx.fig.sole_y-h*k,a[2]+z*k) for z,h in ((10.,2.5),(15.,1.5),(19.,.5))]
        pt.line([ctx.p(q) for q in path],shade(ctx.skin,.28),FINE*.70)


def round_trunk(fig, keys):
    """Pinniped trunk rings: smooth rounded shoulders, bulging flanks and
    tapered lower abdomen, on the same surface used by fitted garments."""
    from dataclasses import replace
    from .geometry import RingKey
    if fig.spec.family == "pinniped":
        # A globular trunk, not a human chest and waist scaled independently.
        # Its horizontal sections follow a single rounded envelope; garments
        # and all surface-fitted accessories use this very same loft.
        from .family import family_of
        P = family_of(fig.spec).body
        top, bottom = keys[0].y, keys[-1].y
        radius = max(r.rx for r in keys) * 1.08
        ys = sorted(set([r.y for r in keys] + [top+(bottom-top)*i/24 for i in range(25)]))
        out = []
        for y in ys:
            u = (y-top)/(bottom-top)
            # A gently flattened lower pole leaves space for planted feet.
            r = radius * max(.095, math.sin(math.pi*u)**.58)
            d = r * .88 / P.torso_depth
            out.append(RingKey(y, r, d*1.04, d*.96, 0., 0., 2.))
        return out
    # Rescale around the waist with a smooth envelope, not by ring index.
    rounded = []
    for r in keys:
        u = (r.y-fig.y_sh)/max(fig.T, 1e-6)
        w = 1.0 + .12*math.exp(-((u-.43)/.28)**2)
        d = 1.0 + .12*math.exp(-((u-.28)/.4)**2)
        rounded.append(replace(r, rx=r.rx*w, rzf=r.rzf*d, rzb=r.rzb*d, sq=2.))
    # The abdomen rolls under the body, rather than ending in a flat
    # humanoid seat. Add intermediate cross sections on that curved cap.
    last = rounded.pop()
    a = rounded[-1]
    for u in (.25, .50, .75, .92, 1.):
        taper = math.sqrt(max(.04,1.-u*u))
        rounded.append(RingKey(a.y+(last.y-a.y)*u, a.rx*taper,
                               a.rzf*taper, a.rzb*taper, a.cl, a.cz, 2.))
    return rounded


def belly_paint(ctx, pt, surface, y0, y1):
    """A broad lighter ventral patch, clipped to the body's visible surface."""
    from .drawkit import shaded_region
    fig = ctx.fig
    col = mix(ctx.skin, '#cad7f4', .13)
    def margin(a,y):
        from .geometry import wrap180
        u = (y-fig.y_sh)/max(fig.y_crotch-fig.y_sh, 1e-6)
        return 66.*math.sqrt(max(0.,1.-((u-.65)/.55)**2))-abs(wrap180(a))
    shaded_region(ctx,pt,surface,y0,y1,col,margin,ink=False,shade_cap=1.5)


def mouth_paint(ctx, pt, e):
    """Flexible broad mouth under the muzzle pads; upper tusks stay fixed."""
    fig = ctx.fig
    width = 43.*(1.+.30*e.wide-.36*e.round)*fig.spec.face.mouth_width
    up, lo = [], []
    for i in range(25):
        t = 2.*i/24.-1.
        a = t*width
        if ctx.view.facing(a) < .06:
            continue
        smile = max(-1.,min(1.,e.smile+.25))
        y = fig.fy(.79-.055*smile*t*t)
        upper = y-.022*fig.hh*max(0.,e.open)*(1.-t*t)
        lower = y+.15*fig.hh*max(0.,e.open)*(1.-t*t)
        up.append(ctx.p(fig.head.point(a,upper,.12)))
        lo.append(ctx.p(fig.head.point(a,lower,.12)))
    if len(up)<3:
        return
    if e.open>.06:
        pt.region([up+lo[::-1]],'#462b42',outline=FINE*.8,smooth=True)
        if e.open>.35:
            pt.line(lo[2:-2],'#b76a87',.025*fig.hh)
    else:
        pt.line(up,'#252843',FINE*1.3,smooth=True)


def neck_join(fig, keys):
    """Join the deep trunk to the embedded cervical surface without a lip."""
    from dataclasses import replace
    from .geometry import smoothstep
    neck = fig.neck.section(keys[0].y)
    out = []
    for r in keys:
        t = smoothstep(neck.y, fig.y_chest, r.y)
        out.append(replace(r, rx=neck.rx+(r.rx-neck.rx)*smoothstep(neck.y, fig.y_sh+.02*fig.T, r.y),
                           rzf=neck.rzf+(r.rzf-neck.rzf)*t,
                           rzb=neck.rzb+(r.rzb-neck.rzb)*t,
                           cz=neck.cz+(r.cz-neck.cz)*t))
    return out


def calyx_part(ctx):
    """Five spatial sepals surrounding a recessed, dark blossom scar.

    An opt-in anatomical feature: follows the head pivot, not a hat socket.
    The shallow cup and raised lobes remain readable from all five views.
    """
    fig = ctx.fig
    amount = fig.spec.head.berry_calyx
    if amount <= 0.:
        return []
    h = fig.hh
    cy = fig.fy(.085)
    cz = fig.head.section(fig.fy(.10)).cz + .105*h
    radius = h * (.17 + .17*amount)
    def p(a, r, lift):
        # A tilted cup with height along its own normal, not a flat decal.
        # Lift moves toward both the front and the top of the head.
        return (math.sin(a)*r*radius,
                cy + math.cos(a)*r*radius*.63 - lift*h*.78,
                cz + math.cos(a)*r*radius*.78 + lift*h*.63)
    return [Part('berry_calyx','head',58.4,_paint_calyx(ctx, p).els,
                 'Persistent floral calyx')]


def belly_calyx_parts(ctx, surface, z):
    """A blossom scar following the convex belly, carried by the pelvis.

    The opt-in feature is anatomically separate from headwear. Only views
    facing the blossom see the cup; the rear is ordinary unmarked skin.
    """
    fig = ctx.fig
    amount = fig.spec.body.berry_calyx
    if amount <= 0. or ctx.view.c < .35:
        return []
    span = fig.y_crotch - fig.y_belt
    cy = fig.y_belt + .52 * span
    radius = min(.20 * span, .25 * fig.hh) * amount
    def p(a, r, lift):
        # Map the flower to the actual convex trunk surface, with a shallow
        # cup raised only slightly above it. No camera-facing flat sticker.
        y = cy - math.cos(a) * r * radius
        width = surface.section(y).rx
        alpha = math.degrees(math.asin(max(-.95, min(.95, math.sin(a)*r*radius/width))))
        return surface.point(alpha, y, fig.hh * (.022 + .35*lift))
    pt = ctx.new()
    # The ventral calyx is flatter than a crown: a continuous fleshy rim
    # curling inward around a dark five-pointed blossom scar.
    rim = []
    for i in range(80):
        a = math.tau*i/80
        r = .76 + .23*math.cos(5*a)
        rim.append(p(a,r,.043))
    pt.region([[ctx.p(q) for q in rim]], shade(ctx.skin,.18), outline=FINE*.66, smooth=True)
    for i in range(5):
        a = math.tau*i/5
        fold = [p(a-.35,.52,.048),p(a-.24,.77,.07),p(a,.95,.083),
                p(a+.24,.77,.07),p(a+.35,.52,.048),p(a,.37,.035)]
        pt.flat([[ctx.p(q) for q in fold]],mix(ctx.skin,'#a1b5d4',.18),smooth=True)
        pt.line([ctx.p(p(a,.61,.052)),ctx.p(p(a,.87,.073))],
                shade(ctx.skin,.15),FINE*.40)
    scar = [p(math.tau*i/10,.58 if i%2==0 else .29,.025) for i in range(10)]
    pt.region([[ctx.p(q) for q in scar]], '#253653', outline=FINE*.55)
    return [Part('belly_berry_calyx','pelvis',z,pt.els,
                 'Ventral blueberry blossom scar')]


def _paint_calyx(ctx, p):
    """Paint the same five fleshy sepals in their supplied surface frame."""
    pt = ctx.new()
    # The thick rim is visible even in profile. The lower ring is seated
    # in the head; the upper one meets the bases of the curved sepals.
    base = [p(math.tau*i/40, .64, -.034) for i in range(40)]
    outer = [p(math.tau*i/40, .77, .041) for i in range(40)]
    pt.region([hull(ctx.p(q) for q in base + outer)], '#344a78', outline=FINE*.85)
    petals = []
    for i in range(5):
        a = math.tau*i/5
        poly = [p(a-.52,.51,.038), p(a-.54,.73,.058),
                p(a-.29,.97,.099), p(a,1.05,.155),
                p(a+.29,.97,.099), p(a+.54,.73,.058),
                p(a+.52,.51,.038)]
        petals.append((ctx.view.depth(p(a,.76,.08)), a, poly))
    depth0 = ctx.view.depth(p(0.,0.,.035))

    def sepal(a, poly, near):
        col = '#526da0' if near else '#6b80ae'
        pt.region([[ctx.p(q) for q in poly]], col, outline=FINE*.64, smooth=True)
        # A folded, fleshy lobe with a subtle ridge and shaded inner face.
        fold = [p(a-.29,.59,.047), p(a-.24,.85,.105), p(a,1.0,.147),
                p(a+.04,.78,.105), p(a+.04,.57,.043)]
        pt.flat([[ctx.p(q) for q in fold]], light(col,.20), smooth=True)
        pt.line([ctx.p(p(a,.56,.044)),ctx.p(p(a,.80,.099)),
                 ctx.p(p(a,.98,.143))], shade(col,.24), FINE*.45, smooth=True)

    for depth,a,poly in sorted(petals):
        if depth < depth0:
            sepal(a,poly,False)
    scar = [p(math.tau*i/10,.58 if i%2==0 else .30,.045) for i in range(10)]
    pt.region([[ctx.p(q) for q in scar]], '#1d2b4e', outline=FINE*.5)
    for depth,a,poly in sorted(petals):
        if depth >= depth0:
            sepal(a,poly,True)
    return pt
