"""Stylized facial hair and spectacles fitted to the smooth human head.

Use the same head-space shapes in every view. No changes to the face rig,
expression channels, seeded outfit distribution or legacy family artwork.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .body import Figure
from .drawkit import Ctx, Part
from .geometry import Loft, RingKey, Vec3, gauss, interp_knots, lerp, loft_region, polygon_area, smoothstep, wrap180
from .svgout import light, mix, shade, simplify


@dataclass
class BeardForm:
    fig: Figure
    kind: str
    loft: Loft

    def mouth_clearance(self, a: float, f: float) -> float:
        """Rounded skin opening for the independently animated lips."""
        mf = self.fig.face['mouth_f']
        mw = self.fig.face['mouth_alpha']
        # Widen the mouth corners while keeping the chin covered. The mouth
        # parts themselves remain above this fixed hair component.
        return ((abs(wrap180(a))/(1.17*mw))**2 + ((f-mf-.014)/.057)**2 - 1.)*.055

    def coverage(self, a: float, y: float) -> float:
        fig = self.fig
        f = (y-fig.crown)/fig.hh
        al = abs(wrap180(a))
        mf = fig.face['mouth_f']
        if self.kind == 'goatee':
            width = interp_knots(f, ((mf+.025,9.),(mf+.07,18.),(.96,27.),(1.07,23.)))
            return min((width-al)/90., f-mf-.034, self.mouth_clearance(a,f))
        if self.kind == 'chops':
            inner = interp_knots(f, ((.40,77.),(.60,67.),(.74,49.),(.86,65.)))
            lower = .80 + .032*gauss(al,64.,13.)
            return min((al-inner)/90., (102.-al)/90., f-.42, lower-f)
        # A swept cheek line blends from the sideburn to the mouth corners,
        # with a slight rounded interruption rather than a hard mask edge.
        edge = interp_knots(al, ((0.,mf-.01),(25.,mf-.04),(42.,mf-.065),
                                (60.,.60),(76.,.49),(88.,.45),(100.,.54)))
        edge += .008*math.sin(math.radians(al*9))*gauss(al,57.,25.)
        # Below the jaw the long beard has a real hanging volume; it is
        # not a flat front-facing flap. On a close beard keep the nape clear.
        long_beard=self.kind=='full_beard' and fig.spec.hair.beard_length>0.
        back = (lerp(100.,138.,smoothstep(.96,1.18,f)) if long_beard
                else lerp(100.,81.,smoothstep(.78,1.12,f)))
        return min(f-edge,(back-al)/90.,self.mouth_clearance(a,f))

    def mustache(self, a: float, y: float) -> float:
        fig = self.fig
        f = (y-fig.crown)/fig.hh
        mf, tip, mw = (fig.face[k] for k in ('mouth_f','nose_tip_f','mouth_alpha'))
        al = abs(wrap180(a))
        # Paired locks descend gently from the philtrum and taper to points.
        width = mw*(1.30 if self.kind=='full_beard' else 1.16)
        u = al/width
        # The root is under the nose, with a shallow philtrum notch. The
        # lobes sweep down toward the corners, ending in pointed tips.
        gap = max(.045,min(.086,mf-tip-.038))
        top = mf-gap + .037*u*u + .018*gauss(u,0.,.12)
        bottom = mf-.022 + .038*u*u
        center = .5*(top+bottom)
        taper = (.65+.35*smoothstep(0.,.14,u))*(1.-smoothstep(.55,1.,u))**.65
        half = .5*max(.004,bottom-top)*taper
        return min((width-al)/90.,half-abs(f-center))


def beard_form(fig: Figure, kind: str) -> BeardForm:
    """Hair volume follows the jaw above the chin; length extends only the beard."""
    hh, hd = fig.hh, fig.head
    if kind in ('stubble','chops'):
        return BeardForm(fig,kind,hd.shell(.003*hh if kind=='stubble' else .012*hh))
    length = fig.spec.hair.beard_length if kind=='full_beard' else 0.
    end = 1.035 + .64*length if kind=='full_beard' else 1.025
    start = .82
    root = hd.section(fig.fy(start))
    # Derive width and depth from THIS jaw, not a fixed large beard cross
    # section shared by every face. Blend continuously into a tapered end.
    keys = [k for k in hd.keys if k.y < root.y]
    keys.append(root)
    for f in (.85,.88,.94,1.0):
        sec = hd.section(fig.fy(f))
        gain = smoothstep(.85,1.,f)*length
        rx = lerp(sec.rx,root.rx*.79,gain)
        front = lerp(sec.rzf,root.rzf*.78,gain)
        rear = lerp(sec.rzb,root.rzb*.64,gain)
        cz = lerp(sec.cz,root.cz+.11*hh,gain)
        keys.append(RingKey(sec.y,rx,front,rear,sec.cl,cz,sec.sq))
    last=keys[-1]
    if length>0.:
        for u, scale in ((.38,.81),(.76,.46),(.93,.23)):
            keys.append(RingKey(fig.fy(lerp(1.,end,u)),last.rx*scale,last.rzf*scale,
                                last.rzb*scale,last.cl,last.cz+.045*hh*u,2.))
    # Round the last lock rather than ending the hair on a needle point.
    if length>0.:
        tip_rx,tip_front,tip_rear=(last.rx*.09,last.rzf*.09,last.rzb*.09)
    else:
        tip_rx,tip_front,tip_rear=(last.rx*.55,last.rzf*.40,last.rzb*.35)
    keys.append(RingKey(fig.fy(end),tip_rx,tip_front,tip_rear,last.cl,last.cz+.012*hh,2.))
    def locks(a,y):
        f=(y-fig.crown)/hh
        u = max(0.,min(1.,(f-start)/(end-start)))
        # Three broad masses; no photorealistic bristles or fine stripes.
        return hh*(.006+.008*length)*math.sin(math.pi*u)*(.55+.45*math.cos(math.radians(a*3)))
    loft=Loft(keys,list(hd.bumps)+[locks],shape_preserving=True,forward_bumps=list(hd.forward_bumps))
    return BeardForm(fig,kind,loft.shell(.013*hh))


def _regions(ctx,lf,lo,hi,margin):
    return [simplify(p,tol=.022) for p in loft_region(ctx.view,lf,lo,hi,margin,step=ctx.fig.hh/100)
            if polygon_area(p)>.000055*ctx.fig.hh**2]


def paint_beard(ctx: Ctx) -> list[Part]:
    fig=ctx.fig
    kind=fig.spec.hair.facial
    if kind=='none': return []
    form=beard_form(fig,kind)
    pt=ctx.new(); lf=form.loft; hh=fig.hh; col=ctx.hair
    lo=fig.fy(.40); hi=lf.bottom
    if kind!='mustache':
        margin=form.coverage
        polys=_regions(ctx,lf,lo,hi,margin)
        if kind=='stubble':
            pt.flat(polys,mix(ctx.skin,col,.21),smooth=True)
            def chin(a,y):
                f=(y-fig.crown)/hh
                return min(margin(a,y)-.009,f-.83)
            pt.flat(_regions(ctx,lf,lo,hi,chin),mix(ctx.skin,col,.28),smooth=True)
        else:
            pt.region(polys,col,outline=.27,smooth=True)
            def shadow(a,y):
                f=(y-fig.crown)/hh
                return min(margin(a,y)-.007, (abs(wrap180(a))-46.)/90.+.11*smoothstep(.84,1.2,f))
            pt.flat(_regions(ctx,lf,lo,hi,shadow),shade(col,.19),smooth=True)
            # Broad, tapered lock planes follow the actual contour. Keep
            # contrast low enough for a 32-pixel head, including gray hair.
            def crest(a,y):
                f=(y-fig.crown)/hh
                a=abs(wrap180(a))
                center=lerp(35.,18.,smoothstep(.79,1.4,f)) if kind!='chops' else 76.
                width=(13. if kind!='goatee' else 8.)*gauss(f,.91 if kind!='chops' else .67,.19)
                if kind=='goatee': center=8.
                return min(margin(a,y)-.009,(width-abs(a-center))/90.)
            pt.flat(_regions(ctx,lf,lo,hi,crest),light(col,.11),smooth=True)
    if kind in ('mustache','goatee','full_beard'):
        shell=fig.head.shell(.017*hh)
        m=form.mustache
        start=fig.fy(fig.face['mouth_f']-.10)
        stop=fig.fy(fig.face['mouth_f']+.034)
        pt.region(_regions(ctx,shell,start,stop,m),col,outline=.20,smooth=True)
        def rim(a,y):
            f=(y-fig.crown)/hh
            return min(m(a,y)-.003,fig.face['mouth_f']-.043+.015*abs(wrap180(a))/25.-f)
        pt.flat(_regions(ctx,shell,start,stop,rim),light(col,.12),smooth=True)
    return [Part('face_beard','head',54.5,pt.els,'Facial Hair',feature=f'facial_hair:{kind}')] if pt.els else []


@dataclass(frozen=True)
class Spectacle:
    sign: float
    rim: tuple[Vec3,...]
    inner: Vec3
    outer: Vec3
    arm: tuple[Vec3,...]


def _front_z(fig,x,y, *, ring=None):
    """Front of the face ring at a transverse location (linear samples)."""
    if ring is None:
        ring=fig.head.ring(y,144)
    front=-math.inf
    for (_,p),(_,q) in zip(ring,ring[1:]+ring[:1]):
        if min(p[0],q[0])<=x<=max(p[0],q[0]) and abs(q[0]-p[0])>1e-8:
            front=max(front,lerp(p[2],q[2],(x-p[0])/(q[0]-p[0])))
    return front if math.isfinite(front) else fig.head.section(y).cz


def spectacles(fig: Figure, eyes, eye_point) -> tuple[Spectacle,...]:
    """Paired rounded rectangular lenses on fitted, slightly wrapped planes.

    The frame is tied to neutral canthi and the ear, not gaze or expression.
    A shared bridge joins the medial ends, and temples reach the ear root.
    """
    hh=fig.hh
    out=[]
    rings={}
    def front_z(x,y):
        if y not in rings:
            rings[y]=fig.head.ring(y,144)
        return _front_z(fig,x,y,ring=rings[y])
    for sign,g in sorted(eyes.items()):
        y=g['y']-.004*hh
        xc=abs(eye_point(fig,g,g['alpha'],g['y'])[0])
        half=min(.65*g['ew'],xc-.023*hh)
        half=max(.065*hh,half)
        rh=max(.073*hh,min(.115*hh,.66*half+.12*g['eh']))
        # Slant the temples backward in head space. Fit the plane in front
        # of every sampled face point under the actual lens footprint.
        slope=.27
        zi=max(front_z(sign*(xc+half*u),y+rh*v)+slope*half*u
               for u in (-1.,-.5,0.,.5,1.) for v in (-.7,0.,.7))+.022*hh
        def point(u,v):
            return (sign*(xc+half*u),y+rh*v,zi-slope*half*u)
        rim=[]
        for i in range(40):
            t=2.*math.pi*i/40
            c,s=math.cos(t),math.sin(t)
            rim.append(point(math.copysign(abs(c)**.78,c),math.copysign(abs(s)**.78,s)))
        inner,outer=point(-1.,-.16),point(1.,-.18)
        ey=fig.fy(fig.face.get('ear_f',.525)-.075*fig.spec.face.ears)
        ear=fig.head.point(sign*100.,ey,.025*hh)
        # The hinge is on the rim. The arm passes outside the temple before
        # curving down behind the ear, independent of the hairstyle.
        temple=fig.head.point(sign*72.,lerp(y,ey,.58),.025*hh)
        arm=(outer,(outer[0]+sign*.025*hh,outer[1],outer[2]-.055*hh),
             temple,ear,(ear[0],ear[1]+.045*hh,ear[2]-.018*hh))
        out.append(Spectacle(sign,tuple(rim),inner,outer,arm))
    return tuple(out)


def paint_spectacles(ctx: Ctx, eyes, eye_point) -> list[Part]:
    fig,view=ctx.fig,ctx.view
    frames=spectacles(fig,eyes,eye_point)
    pt=ctx.new(); temples=ctx.new(); hh=fig.hh
    col='#302925'; width=.014*hh
    def p(q):return ctx.p(q)
    # Temples on the near side remain visible in rear three-quarter view.
    for frame in frames:
        if view.facing(frame.sign*85.)>.04:
            arm=[p(q) for q in frame.arm]
            temples.line(arm,col,width,fixed=True)
            temples.line(arm[:3],light(col,.18),width*.33,fixed=True)
    # Far lens first. The broad plane is edge-on in side view; do not draw
    # a ghost lens through the head when looking from behind.
    if view.c>-.05:
        for frame in sorted(frames,key=lambda f:view.depth(f.outer)):
            facing=view.c-frame.sign*.27*view.s
            if facing<=.035: continue
            rim=[p(q) for q in frame.rim]
            if polygon_area(rim)<.00018*hh*hh: continue
            pt.flat([rim],'#dce9eb',opacity=.14,smooth=True)
            pt.line(rim+rim[:1],col,width,fixed=True)
            # A short reflection and the hinge read at gameplay scale.
            pt.line(rim[26:31],light(col,.43),width*.40,fixed=True)
            pt.dot(p(frame.outer),width*.60,light(col,.28))
        if view.c>.20:
            a,b=(f.inner for f in frames)
            bridge=(0.,min(a[1],b[1])-.025*hh,max(a[2],b[2],_front_z(fig,0.,a[1])+.02*hh))
            pt.line([p(a),p(bridge),p(b)],col,width*.92,fixed=True)
    parts=[]
    # Arms go between the head and hair, whereas the lenses sit in front of
    # the eyes. A custom face_glasses overlay replaces both generated parts.
    if temples.els:
        parts.append(Part('face_glasses_arms','head',51.,temples.els,'Glasses - Temples',
                          feature='acc:glasses',backing_for='face_glasses'))
    if pt.els:
        parts.append(Part('face_glasses','head',56.5,pt.els,'Glasses',feature='acc:glasses'))
    return parts
