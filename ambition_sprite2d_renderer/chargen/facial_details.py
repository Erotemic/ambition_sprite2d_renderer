"""Stylized facial hair and spectacles fitted to the smooth human head.

Use the same head-space shapes in every view. No changes to the face rig,
expression channels, seeded outfit distribution or legacy family artwork.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .body import Figure
from .drawkit import Ctx, Part
from .geometry import Loft, RingKey, Vec3, gauss, interp_knots, lerp, loft_region, polygon_area, ring_runs, runs_to_polygons, smoothstep, wrap180
from .svgout import light, mix, shade, simplify


_MUSTACHE_ONLY = frozenset(('mustache', 'chevron', 'pencil', 'handlebar', 'horseshoe'))
_WITH_MUSTACHE = _MUSTACHE_ONLY | {'goatee', 'full_beard', 'boxed_beard', 'van_dyke', 'fan_beard'}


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
        if self.kind == 'van_dyke':
            # Detached narrow chin lock, not a ring beard around the lips.
            start = mf + .065
            # Keep the hair attached to the chin; the loft controls length.
            width = lerp(13., 35., smoothstep(start, .94, f))
            return min((width-al)/90., f-start-.024*(al/width)**2,
                       self.mouth_clearance(a,f))
        if self.kind == 'boxed_beard':
            # Short shaped beard with a low, straight cheek line and defined
            # sideburns. The lower edge follows the squared beard loft.
            edge = interp_knots(al, ((0.,mf+.015),(24.,mf-.012),(42.,mf-.025),
                                    (60.,.69),(78.,.55),(90.,.46),(102.,.58)))
            return min(f-edge,(99.-al)/90.,self.mouth_clearance(a,f))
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
        long_beard=self.kind in ('full_beard', 'fan_beard') and fig.spec.hair.beard_length>0.
        back = (lerp(100.,138.,smoothstep(.96,1.18,f)) if long_beard
                else lerp(100.,81.,smoothstep(.78,1.12,f)))
        if self.kind == 'fan_beard':
            # Leave the neck and nape clear even on a long hanging beard.
            back = lerp(100.,110.,smoothstep(.96,1.18,f))
        return min(f-edge,(back-al)/90.,self.mouth_clearance(a,f))

    def mustache(self, a: float, y: float) -> float:
        fig = self.fig
        f = (y-fig.crown)/fig.hh
        mf, tip, mw = (fig.face[k] for k in ('mouth_f','nose_tip_f','mouth_alpha'))
        al = abs(wrap180(a))
        # Shape-specific mustaches in the same head-space domain as the
        # face. Their silhouette and taper, not extra painted strands, carry
        # the style at game resolution. None changes the animation landmarks.
        if self.kind in ('chevron', 'pencil', 'handlebar', 'horseshoe', 'van_dyke'):
            kind = 'handlebar' if self.kind == 'van_dyke' else self.kind
            width = mw*{'chevron':1.42, 'pencil':1.04, 'handlebar':1.95,
                        'horseshoe':1.45}[kind]
            u = min(1., al/width)
            space = max(.035, min(.104, mf-tip-.035))
            if kind == 'pencil':
                center = mf-.056 + .012*u*u
                half = .011*(.70+.30*smoothstep(0.,.16,u))*(1.-smoothstep(.70,1.,u))
            elif kind == 'handlebar':
                # The outer third turns upwards into curled tips. A small
                # midline notch separates the two swept lobes.
                center = mf-.067 + .026*gauss(u,.54,.25) - .066*smoothstep(.60,1.,u)
                half = .030*(.54+.46*smoothstep(0.,.15,u))*(1.-smoothstep(.58,1.,u))**.35
            else:
                center = mf-.033-.37*space + .039*u*u
                half = (.023+.11*space)*(.78+.22*smoothstep(0.,.16,u))*(1.-smoothstep(.64,1.,u))**.62
            shape = min((width-al)/90.,half-abs(f-center))
            if kind == 'horseshoe':
                # Broad continuous rails descend beside, never through, the
                # mouth. Their rounded lower ends read as a horseshoe.
                start, end = mf-.036, min(.985,mf+.185)
                v = max(0.,min(1.,(f-start)/(end-start)))
                rail_a = mw*(1.27 + .11*math.sin(math.pi*v) - .10*v)
                rail_w = mw*(.23+.055*math.sin(math.pi*v))
                rail = min((rail_w-abs(al-rail_a))/90., f-start,
                           (end-f)*.82)
                shape = max(shape, rail)
            return shape
        # Paired locks descend gently from the philtrum and taper to points.
        width = mw*(1.30 if self.kind in ('full_beard', 'fan_beard') else 1.16)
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
    if kind == "braided_beard":
        kind = "boxed_beard"
    hh, hd = fig.hh, fig.head
    if kind in ('stubble','chops') or kind in _MUSTACHE_ONLY:
        return BeardForm(fig,kind,hd.shell(.003*hh if kind=='stubble' else .012*hh))
    length = fig.spec.hair.beard_length if kind in ('full_beard','boxed_beard','van_dyke','fan_beard') else 0.
    if kind == 'boxed_beard':
        # Even at length zero, a cropped beard has a little squared mass.
        # Preserve that shape rather than interpolating to a pointed chin.
        end = 1.025 + .045*length
        length = .87+.11*length
    elif kind == 'van_dyke':
        end = 1.065 + .15*length
        length = .40+.38*length
    elif kind == 'fan_beard':
        end = 1.15 + .76 * length
        length = .70 + .30 * length
    else:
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
        if kind=='boxed_beard':
            gain=smoothstep(.83,.985,f)*length
        rx = lerp(sec.rx,root.rx*(.90 if kind=='boxed_beard' else .76 if kind=='van_dyke' else .79),gain)
        front = lerp(sec.rzf,root.rzf*.78,gain)
        rear = lerp(sec.rzb,root.rzb*.64,gain)
        cz = lerp(sec.cz,root.cz+.11*hh,gain)
        if kind=='boxed_beard':
            # Keep the original chin and jaw entirely under the cropped
            # silhouette instead of exposing a little spike at its edge.
            rx=max(sec.rx,rx)
            front=max(sec.cz+sec.rzf-cz,front)
            rear=max(cz-sec.cz+sec.rzb,rear)
        if kind == 'fan_beard':
            # Widen below the cheek while keeping the face opening fitted.
            rx = max(sec.rx, rx, root.rx * (.88 + .18 * gain))
            front = max(front, sec.cz + sec.rzf - cz)
        keys.append(RingKey(sec.y,rx,front,rear,sec.cl,cz,sec.sq))
    last=keys[-1]
    if length>0.:
        taper = ((.38,1.02),(.76,.94),(.93,.78)) if kind=='boxed_beard' else ((.38,.81),(.76,.46),(.93,.23))
        if kind == 'fan_beard':
            taper = ((.19, 1.04), (.40, 1.17), (.64, 1.04), (.83, .78), (.94, .55))
            for u, scale in taper:
                w = scale * lerp(1., fig.spec.hair.beard_width, smoothstep(0., .5, u))
                y = fig.fy(lerp(1., end, u))
                # The hanging mass stays in front of the collar instead of
                # passing through the chest when the jaw is narrow.
                sec = fig.torso.section(y)
                z = last.cz + .055*hh*u
                clearance = sec.cz + sec.rzf + last.rzb*scale*.45 + .025*hh
                z = lerp(z, max(z, clearance), smoothstep(fig.y_sh-.17*hh,fig.y_sh+.18*hh,y))
                keys.append(RingKey(y, last.rx*w, last.rzf*scale*.78,
                                    last.rzb*scale*.45, last.cl, z, 2.))
            taper = ()
        for u, scale in taper:
            keys.append(RingKey(fig.fy(lerp(1.,end,u)),last.rx*scale,last.rzf*scale,
                                last.rzb*scale,last.cl,last.cz+.045*hh*u,2.))
    # Round the last lock rather than ending the hair on a needle point.
    if kind=='boxed_beard':
        tip_rx,tip_front,tip_rear=(last.rx*.72,last.rzf*.56,last.rzb*.49)
    elif kind == 'fan_beard':
        tip_rx, tip_front, tip_rear = last.rx*.33*fig.spec.hair.beard_width, last.rzf*.20, last.rzb*.17
    elif length>0.:
        tip_rx,tip_front,tip_rear=(last.rx*.09,last.rzf*.09,last.rzb*.09)
    else:
        tip_rx,tip_front,tip_rear=(last.rx*.55,last.rzf*.40,last.rzb*.35)
    tip_z = keys[-1].cz if kind == 'fan_beard' else last.cz+.012*hh
    keys.append(RingKey(fig.fy(end),tip_rx,tip_front,tip_rear,last.cl,tip_z,2.))
    def locks(a,y):
        f=(y-fig.crown)/hh
        u = max(0.,min(1.,(f-start)/(end-start)))
        # Three broad masses; no photorealistic bristles or fine stripes.
        return hh*(.006+.008*length)*math.sin(math.pi*u)*(.55+.45*math.cos(math.radians(a*3)))
    loft=Loft(keys,list(hd.bumps)+[locks],shape_preserving=True,forward_bumps=list(hd.forward_bumps))
    return BeardForm(fig,kind,loft.shell(.013*hh))


def _regions(ctx,lf,lo,hi,margin, *, fine=False):
    if fine:
        # Narrow curved hair locks need finer angular and height sampling
        # than the default 5-degree rings. Keep this work local to the new
        # mustache variants, not every loft in chargen.
        lo,hi=max(lo,lf.top),min(hi,lf.bottom)
        if hi<=lo: return []
        count=max(2,math.ceil((hi-lo)/(ctx.fig.hh/240))+1)
        rings=[ring_runs(ctx.view,lf,lerp(lo,hi,i/(count-1)),margin,n=216)
               for i in range(count)]
        polys=runs_to_polygons(rings)
    else:
        polys=loft_region(ctx.view,lf,lo,hi,margin,step=ctx.fig.hh/100)
    return [simplify(p,tol=.016 if fine else .022) for p in polys
            if polygon_area(p)>.000055*ctx.fig.hh**2]


def beard_braids(fig: Figure, root: BeardForm):
    """A matched pair of head-space braids below the jaw.

    Reuse the scalp braid's interwoven strands and ring bands. Fit roots to
    this beard, and route the hanging locks in front of the neck and chest.
    """
    from .hairdesign import braided_mass

    hh = fig.hh
    length = fig.spec.hair.beard_length
    start = fig.fy(.90)
    neck = fig.fy(1.035)
    span = (.48 + .68 * length) * hh
    section = root.loft.section(start)
    width = min(.103 * hh, .38 * section.rx) * fig.spec.hair.beard_width
    masses = []
    for sign in (-1., 1.):
        x, _, z = root.loft.point(sign * 26., start)
        keys = [RingKey(start, width * .46, width * .46, width * .46,
                        x, z - .32 * width, 2.),
                RingKey(neck, width * .85, width * .85, width * .85,
                        sign * (abs(x) + .014 * hh), z + .025 * hh, 2.)]
        for u, scale in ((.12,1.),(.28,.99),(.50,.89),(.72,.72),(.85,.53),(.93,.38),(1.,.06)):
            y = neck + u * span
            cx = sign * (abs(x) + hh * (.014 + .055 * math.sin(math.pi * u) * fig.spec.hair.beard_width))
            zz = z + hh * (.025 + .08 * smoothstep(0., .45, u))
            if y > fig.y_sh - .12 * hh:
                sec = fig.torso.section(y)
                clearance = sec.cz + sec.rzf + width * scale * 1.55 + .055 * hh
                zz = lerp(zz, max(zz, clearance), smoothstep(fig.y_sh-.12*hh, fig.y_sh+.10*hh, y))
            keys.append(RingKey(y, width * scale, width * scale, width * scale, cx, zz, 2.))
        masses.append(braided_mass(keys, (), neck, span, length, hh,
                                   lateral=sign, cycles=1.45+1.65*length))
    return tuple(masses)


def paint_beard(ctx: Ctx) -> list[Part]:
    fig=ctx.fig
    facial=fig.spec.hair.facial
    if facial=='none': return []
    if facial=='fan_beard' and ctx.view.c < -.1:
        return []  # The beard is in front of the head and chest, not the nape.
    kind='boxed_beard' if facial=='braided_beard' else facial
    form=beard_form(fig,kind)
    pt=ctx.new(); lf=form.loft; hh=fig.hh; col=ctx.hair
    lo=fig.fy(.40); hi=lf.bottom
    if facial == 'braided_beard' and ctx.view.c >= -1e-8:
        from .hairdesign import paint_gathered_mass

        # Back views occlude the hanging locks with the neck and trunk.
        # Far braid first, then near braid, then the facial root.
        for mass in sorted(beard_braids(fig, form), key=lambda m: ctx.view.depth(m.loft.point(0., m.loft.top))):
            paint_gathered_mass(ctx, pt, 'braid', mass, col)
    if kind not in _MUSTACHE_ONLY:
        margin=form.coverage
        polys=_regions(ctx,lf,lo,hi,margin,fine=kind=='boxed_beard')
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
            if kind == 'fan_beard':
                # Three broad coherent locks, widening with the beard's fan.
                def central_lock(a, y):
                    f = (y-fig.crown)/hh
                    width = 12.*gauss(f, 1.28, .30)
                    return min(margin(a,y)-.012, (width-abs(wrap180(a)))/90., f-1.02)
                pt.flat(_regions(ctx,lf,lo,hi,central_lock),light(col,.15),smooth=True)
    if kind in _WITH_MUSTACHE:
        shell=fig.head.shell((.010 if kind=='pencil' else .022 if kind in ('handlebar','van_dyke') else .017)*hh)
        m=form.mustache
        start=fig.fy(fig.face['mouth_f']-(.15 if kind in ('handlebar','van_dyke') else .10))
        stop=fig.fy(.99 if kind=='horseshoe' else fig.face['mouth_f']+.034)
        fine=kind in ('chevron','pencil','handlebar','horseshoe','van_dyke')
        pt.region(_regions(ctx,shell,start,stop,m,fine=fine),col,outline=.20,smooth=True)
        def rim(a,y):
            f=(y-fig.crown)/hh
            return min(m(a,y)-.003,fig.face['mouth_f']-.043+.015*abs(wrap180(a))/25.-f)
        if kind!='pencil':
            pt.flat(_regions(ctx,shell,start,stop,rim,fine=fine),light(col,.12),smooth=True)
    return [Part('face_beard','head',54.5,pt.els,'Facial Hair',feature=f'facial_hair:{facial}')] if pt.els else []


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


def _lens_outline(kind: str, t: float) -> tuple[float,float]:
    """Normalized lens perimeter: u towards the temple, v downwards."""
    c, v = math.cos(t), math.sin(t)
    if kind == 'round_glasses':
        return c, v
    if kind == 'aviators':
        # A broad brow and tapered, slightly medial lower teardrop.
        return c*(1.-.24*max(v,0.))-.14*max(v,0.), v*(1.08 if v>0. else .80)-.06*c
    if kind == 'sunglasses':
        return math.copysign(abs(c)**.56,c)*(1.-.15*max(v,0.)), math.copysign(abs(v)**.56,v)-.12*c
    exponent = .48 if kind == 'rectangular_glasses' else .78
    return math.copysign(abs(c)**exponent,c), math.copysign(abs(v)**exponent,v)


_LENS_SLOPES = {'rectangular_glasses':.20,'aviators':.32,'sunglasses':.34}


def spectacles(fig: Figure, eyes, eye_point, kind: str = 'glasses') -> tuple[Spectacle,...]:
    """Lens silhouettes on fitted, slightly wrapped planes.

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
        slope=_LENS_SLOPES.get(kind,.27)
        if kind == 'round_glasses':
            half=min(half,.107*hh)
            rh=half
        elif kind == 'rectangular_glasses':
            rh=.64*half
        elif kind == 'aviators':
            rh=.99*half
            y+=.018*hh
        elif kind == 'sunglasses':
            rh=.79*half
        # Fit each new lens footprint. Retain the generic glasses' original
        # sampling and appearance for existing characters.
        outline=[_lens_outline(kind,2.*math.pi*i/40) for i in range(40)]
        samples=[(u,v) for u in (-1.,-.5,0.,.5,1.) for v in (-.7,0.,.7)]
        if kind!='glasses':
            samples+=outline+[(u*.60,v*.60) for u,v in outline[::3]]
        zi=max(front_z(sign*(xc+half*u),y+rh*v)+slope*half*u for u,v in samples)+(.022 if kind=='glasses' else .016)*hh
        def point(u,v):
            return (sign*(xc+half*u),y+rh*v,zi-slope*half*u)
        rim=[point(u,v) for u,v in outline]
        if kind=='glasses':
            inner,outer=point(-1.,-.16),point(1.,-.18)
        else:
            # Attach to actual perimeter points, even on sloping rims.
            inner=min(rim,key=lambda p:sign*p[0])
            outer=max(rim,key=lambda p:sign*p[0])
        ey=fig.fy(fig.face.get('ear_f',.525)-.075*fig.spec.face.ears)
        ear=fig.head.point(sign*100.,ey,.025*hh)
        # The hinge is on the rim. The arm passes outside the temple before
        # curving down behind the ear, independent of the hairstyle.
        temple=fig.head.point(sign*72.,lerp(y,ey,.58),.025*hh)
        arm=(outer,(outer[0]+sign*.025*hh,outer[1],outer[2]-.055*hh),
             temple,ear,(ear[0],ear[1]+.045*hh,ear[2]-.018*hh))
        out.append(Spectacle(sign,tuple(rim),inner,outer,arm))
    return tuple(out)


def paint_spectacles(ctx: Ctx, eyes, eye_point, kind: str = 'glasses') -> list[Part]:
    fig,view=ctx.fig,ctx.view
    frames=spectacles(fig,eyes,eye_point,kind)
    pt=ctx.new(); temples=ctx.new(); hh=fig.hh
    col,weight,lens,opacity = {
        'glasses': ('#302925',.014,'#dce9eb',.14),
        'round_glasses': ('#4f4033',.014,'#e1ecee',.09),
        'rectangular_glasses': ('#342f2c',.017,'#e1ecee',.12),
        'aviators': ('#8c7449',.015,'#53655d',.74),
        'sunglasses': ('#211f22',.026,'#2c353e',.97),
    }[kind]
    col = fig.spec.outfit.eyewear_color or col
    width=weight*hh*fig.spec.outfit.eyewear_weight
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
            facing=view.c-frame.sign*_LENS_SLOPES.get(kind,.27)*view.s
            if facing<=.035: continue
            rim=[p(q) for q in frame.rim]
            if polygon_area(rim)<.00018*hh*hh: continue
            pt.flat([rim],lens,opacity=opacity,smooth=True)
            pt.line(rim+rim[:1],col,width,fixed=True)
            # A short reflection and the hinge read at gameplay scale.
            pt.line(rim[26:31],light(col,.43),width*.40,fixed=True)
            if kind in ('aviators','sunglasses'):
                center=tuple(sum(q[j] for q in rim)/len(rim) for j in (0,1))
                reflection=[tuple(lerp(c,x,.77) for c,x in zip(center,q)) for q in rim[23:33]]
                pt.line(reflection,light(lens,.28),width*.70,fixed=True)
            pt.dot(p(frame.outer),width*.60,light(col,.28))
        if view.c>.20:
            a,b=(f.inner for f in frames)
            bridge=(0.,min(a[1],b[1])-.025*hh,max(a[2],b[2],_front_z(fig,0.,a[1])+.02*hh))
            pt.line([p(a),p(bridge),p(b)],col,width*.92,fixed=True)
            if kind=='aviators':
                # A second metal bar distinguishes aviators at sprite size.
                a,b=(f.rim[30] for f in frames)
                bar=(0.,min(a[1],b[1])-.006*hh,max(a[2],b[2],_front_z(fig,0.,a[1])+.02*hh))
                pt.line([p(a),p(bar),p(b)],col,width*.74,fixed=True)
    parts=[]
    # Arms go between the head and hair, whereas the lenses sit in front of
    # the eyes. A custom face_glasses overlay replaces both generated parts.
    if temples.els:
        parts.append(Part('face_glasses_arms','head',51.,temples.els,'Glasses - Temples',
                          feature='acc:'+kind,backing_for='face_glasses'))
    if pt.els:
        parts.append(Part('face_glasses','head',56.5,pt.els,'Glasses',feature='acc:'+kind))
    return parts
