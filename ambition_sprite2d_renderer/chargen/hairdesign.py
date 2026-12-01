"""Scalp-fitted hair masses for the smooth human construction.

The cut is a coverage boundary on an authored volumetric surface. A second
set of coverage fields describes the locks and tonal planes on that same
surface; it cannot float outside the haircut. All five views sample the
same geometry, including the handedness of a swept part. Keep the existing
hair/hair_back tracks, so wardrobe swaps and SVG overlays still work.
"""
from __future__ import annotations

import math
from typing import Callable

from .body import Figure
from .drawkit import Ctx
from .family import face_construction
from .geometry import Loft, RingKey, gauss, interp_knots, lerp, loft_region, polygon_area, smoothstep, wrap180
from .svgout import Paint, light, shade, simplify

# Crown-to-chin fractions. The front is 0 degrees, back is 180.
# Each cut has its own fringe, temple, sideburn and nape. Short hair is
# cut around the ear instead of following a continuous helmet-like rim.
CUTS = {
    'buzz': ((0,.22),(30,.23),(52,.28),(67,.42),(76,.47),(85,.39),(104,.41),(120,.63),(180,.75)),
    'short': ((0,.24),(22,.23),(43,.24),(58,.28),(69,.41),(79,.44),(90,.36),(105,.40),(123,.61),(180,.73)),
    'side_part': ((0,.24),(24,.24),(45,.27),(60,.32),(72,.49),(85,.40),(105,.42),(125,.67),(180,.78)),
    'pixie': ((0,.32),(24,.31),(44,.29),(59,.28),(72,.38),(85,.33),(105,.38),(126,.60),(180,.70)),
    'center_part': ((0,.14),(14,.22),(32,.28),(51,.34),(65,.43),(77,.49),(88,.42),(105,.44),(125,.64),(180,.76)),
    'curly': ((0,.26),(25,.26),(44,.30),(59,.35),(73,.49),(88,.44),(105,.48),(125,.68),(180,.80)),
    'afro': ((0,.23),(30,.24),(48,.28),(64,.37),(82,.46),(112,.55),(140,.63),(180,.70)),
    'bob': ((0,.30),(22,.31),(42,.34),(54,.51),(65,.88),(82,.94),(110,.92),(140,.88),(180,.86)),
    'long': ((0,.15),(18,.20),(35,.29),(49,.39),(60,.90),(76,1.23),(100,1.14),(126,1.02),(180,.96)),
    'ponytail': ((0,.20),(24,.21),(44,.25),(62,.35),(73,.46),(86,.39),(106,.42),(126,.65),(180,.74)),
    'bun': ((0,.19),(24,.20),(44,.24),(62,.34),(73,.45),(86,.39),(106,.42),(126,.64),(180,.72)),
    'braid': ((0,.20),(24,.21),(44,.25),(62,.35),(73,.46),(86,.39),(106,.42),(126,.65),(180,.74)),
    'balding': ((0,.14),(45,.17),(66,.38),(80,.47),(90,.41),(110,.47),(130,.67),(180,.77)),
}

# These styles really have a handed part. Do not mirror an ordinary right
# row to create a left row with the part on the wrong side.
ASYMMETRIC = frozenset(('side_part', 'pixie'))


def supported(fig: Figure, cut: str) -> bool:
    return (fig.species == 'human' and face_construction(fig.spec) == 'smooth'
            and cut in CUTS)


def hairline(fig: Figure, cut: str, alpha: float) -> float:
    """The edge of the cut; keep the pre-existing age recession convention.

    The fringe contains broad locks with tapering roots, not a sine wave
    along the entire forehead. Sideburns remain independent of fringe.
    """
    a = wrap180(alpha)
    aa = abs(a)
    f = interp_knots(aa, CUTS[cut])
    if cut == 'short':
        f += (.059*gauss(a, -19, 12) + .046*gauss(a, 19, 10)
              - .044*gauss(a, 1, 6) - .031*gauss(aa, 36, 5))
    elif cut == 'side_part':
        # A high part on the left; the longer front lock sweeps right.
        f += (.097*gauss(a, -20, 31) - .10*gauss(a, 34, 12)
              -.033*gauss(a, -48, 6))
    elif cut == 'pixie':
        f += (.078*gauss(a, -29, 17) - .067*gauss(a, 25, 12)
              -.055*gauss(a, -6, 6) + .033*gauss(a, 8, 8))
    elif cut in ('curly','afro'):
        f += (.042 if cut == 'curly' else .027)*math.cos(math.radians(a*8))*gauss(aa, 20, 65)
    elif cut == 'bob':
        f += .045*gauss(aa, 26, 16) - .035*gauss(a, 0, 8)
    if fig.spec.body.age > .6 and cut not in ('bob','long','pixie'):
        f -= .08 * (fig.spec.body.age-.6)/.4 * max(0.,1.-aa/70.)
    # Do not turn the fringe into an opaque patch over very high eyes.
    # The temple and sideburns are outside the orbital region.
    if aa < 60:
        limit = fig.face['eye_f'] - .085 + .30*smoothstep(42,60,aa)
        f = min(f, limit)
    return f


def coverage(fig: Figure, cut: str, lateral: float) -> Callable[[float,float],float]:
    # Cache the angular hairline: every ring samples the same angles.
    cache = {}
    def edge(alpha, y):
        a = wrap180(alpha*lateral)
        if a not in cache:
            cache[a] = hairline(fig, cut, a)
        f = (y-fig.crown)/fig.hh
        v = cache[a]-f
        if cut == 'balding':
            v = min(v,(abs(a)-66.)*.004,
                    f-interp_knots(abs(a),((66,.40),(100,.28),(180,.23))))
        return v
    return edge


class HairLoft(Loft):
    """Cache the rings for several color planes on a single, immutable cut."""
    def __post_init__(self):
        super().__post_init__()
        self._rings = {}

    def ring(self, y, n=72):
        key = y,n
        if key not in self._rings:
            self._rings[key] = super().ring(y,n)
        return self._rings[key]


def surface(fig: Figure, cut: str, thickness: float, lateral: float) -> HairLoft:
    """Reshape the skull into the volume of the haircut.

    Scale ring radii from the crown instead of adding a constant radius to
    tiny crown rings (which produced a bump and a shelf). Expand the mass
    differently at crown, temple and nape. All changes are in head space.
    """
    hh, sk = fig.hh, fig.skull
    t = thickness
    # Lift vs. lateral bulk. Volume remains the existing authoring knob.
    lift, bulk = {
        'buzz':(.50,.45),'short':(.90,.66),'side_part':(1.,.75),
        'pixie':(1.,.50),'center_part':(.70,.68),'curly':(1.,.84),
        'afro':(1.,.74),'bob':(.75,.86),'long':(.75,.83),
        'ponytail':(.64,.64),'bun':(.64,.64),'braid':(.64,.64),
        'balding':(.32,.68),
    }[cut]
    keys = []
    mx = max(k.rx for k in sk.keys)
    mz = max(k.rzb for k in sk.keys)
    for k in sk.keys:
        f = (k.y-fig.crown)/hh
        taper = 1.-smoothstep(.35,.78,f)
        y = k.y - lift*t*(1.-smoothstep(0.,.66,f))
        scale = 1.+bulk*t/max(.001,mx)*(.34+.66*taper)
        rx, front, rear = k.rx*scale,k.rzf*scale,k.rzb*scale
        cl, cz = k.cl, k.cz
        if cut in ASYMMETRIC:
            # The crown mass leans into the swept lock. Keep its roots
            # centered at the temple and nape, and mirror the actual mass.
            crown = 1.-smoothstep(.06,.49,f)
            cl -= lateral*t*(.27 if cut=='side_part' else .38)*crown
            cz += (.16 if cut=='side_part' else .08)*t*crown
            if cut=='pixie':
                rear *= 1.-.035*smoothstep(.10,.36,f)
        if cut in ('bob','long'):
            # Keep a hanging curtain rather than pinching the haircut into
            # the jaw. The front half of the face is cut away by coverage.
            hang = smoothstep(.46,.78,f)
            rx = lerp(rx,mx+t*.70,hang)
            rear = lerp(rear,mz*.87+t*.60,hang)
            # Hair hangs beside and behind the neck; don't inherit the
            # chin's very anterior center as its lower rings narrow.
            cz = lerp(cz,-.10*hh,hang)
            front = lerp(front,.14*hh,hang)
            if cut=='bob':
                rx -= .045*hh*smoothstep(.80,1.,f)
        if cut in ('short','side_part','pixie','center_part'):
            crown = 1.-smoothstep(.03,.34,f)
            lower = smoothstep(.34,.92,f)
            temple = smoothstep(.16,.40,f) * (1.-smoothstep(.52,.86,f))
            nape = smoothstep(.58,.94,f)
            rx += .02*hh*crown
            # Keep the crown buoyant, but fit the lower shell closer to the
            # skull so the short cuts stop reading like rigid caps.
            rx *= 1. - (.07 if cut=='short' else .05 if cut=='center_part' else .04) * temple
            rear *= 1. - (.15 if cut=='short' else .11 if cut=='center_part' else .08) * lower
            front *= 1. - (.05 if cut!='pixie' else .03) * smoothstep(.22,.58,f)
            if cut in ('short', 'center_part'):
                cl += (.05 if cut=='short' else .03) * hh * nape
        keys.append(RingKey(y,rx,front,rear,cl,cz,k.sq))
    if cut=='afro':
        # Hair volume here has its own rounded envelope, not a scaled skull.
        # This is a near-spherical mass tapering into a smaller nape; the
        # cut boundary below it still leaves the face uncovered.
        top, middle, bottom = -t/hh, .20, .88
        rx = mx+.66*t
        front = max(k.rzf for k in sk.keys)+.51*t
        rear = mz+.60*t
        center = sk.section(fig.fy(.30)).cz
        keys=[]
        for i in range(33):
            f=lerp(top,bottom,i/32.)
            span=middle-top if f<middle else bottom-middle
            radius=math.sqrt(max(0.,1.-((f-middle)/span)**2))
            keys.append(RingKey(fig.fy(f),rx*radius,front*radius,rear*radius,0.,center,2.))
    if cut=='long':
        last=keys[-1]
        # Two overlapping lengths of the same hair. The front locks taper
        # at the collar; the back mass continues down between the shoulders.
        keys.append(RingKey(fig.fy(1.24),last.rx*.86,last.rzf*.8,last.rzb*.93,last.cl,last.cz-.045*hh,last.sq))


    edge_cache = {}
    def clumps(alpha,y):
        a=wrap180(alpha*lateral)
        f=(y-fig.crown)/hh
        pole=smoothstep((keys[0].y-fig.crown)/hh,
                        (keys[0].y-fig.crown)/hh+.16,f)
        if a not in edge_cache:
            edge_cache[a] = hairline(fig,cut,a)
        edge=edge_cache[a]-f
        # Near a fitted hairline return toward the scalp. The strand tips
        # still have thickness, but do not form a hard ledge over the ears.
        gate=smoothstep(-.04,.15,edge)
        if cut=='afro':
            # Interlocking clusters; two harmonics prevent a regular wavy cap.
            shape=.12*math.cos(math.radians(a*9)+f*28)+.07*math.sin(math.radians(a*13)-f*22)
            return t*pole*(.09+shape)*(.55+.45*gate)
        if cut=='curly':
            shape=.28*math.cos(math.radians(a*7)+f*24)+.12*math.cos(math.radians(a*11)-f*20)
            return t*pole*(.18+shape)*(.55+.45*gate)
        if cut in ASYMMETRIC:
            wave=gauss(a,-22 if cut=='side_part' else -32,33)*gauss(f,.15,.22)
            return t*pole*(.39*wave-.14*(1.-gate))
        if cut=='center_part':
            wave=gauss(abs(a),27,19)*gauss(f,.10,.24)
            return t*pole*(.22*wave-.12*gauss(a,0,7)*gauss(f,.10,.24))
        if cut=='short':
            wave=(gauss(a,-25,15)+gauss(a,25,17))*.5
            return t*pole*(.32*wave*gauss(f,.14,.19)-.15*(1.-gate))
        return 0.
    bumps=[clumps] if cut in ('afro','curly','side_part','pixie','center_part','short') else []
    return HairLoft(keys, bumps, shape_preserving=True)


def _polys(ctx, loft, margin):
    # Ring coverage changes topology at the fringe. Ignore degenerate
    # subpixel islands there; otherwise an outline can magnify one into a
    # stray dot. Keep the actual cut and every substantial lock.
    return [simplify(p,tol=.025) for p in loft_region(ctx.view,loft,loft.top,loft.bottom,
                                                     margin,step=ctx.fig.hh/110)
            if polygon_area(p) > .00012*ctx.fig.hh**2]



def paint(ctx: Ctx, pt: Paint, cut: str, thickness: float, color: str, *, far: Paint | None = None) -> None:
    """Two broad tonal planes and a few shaped lock masses on the cut.

    All tonal regions are intersected with the same surface coverage. No
    projected strokes extend outside the fringe or silhouette. No gradient
    masks or view-specific sprite drawings are needed.
    """
    fig, view = ctx.fig, ctx.view
    lateral = view.lateral if cut in ASYMMETRIC else 1.
    lf = surface(fig,cut,thickness,lateral)
    base = coverage(fig,cut,lateral)
    m = base
    if far is not None and cut in ('bob','long') and view.c > .15 and abs(view.s) > .15:
        # The opposite curtain runs behind the cheek and jaw. It cannot
        # be painted on top of the face just because it lies on a visible
        # arc of the *hair* loft. Split the same mass into depth layers,
        # with a small overlap under the main crown to avoid a seam.
        sign = math.copysign(1.,view.s)
        def far_margin(a,y):
            f=(y-fig.crown)/fig.hh
            return min(f-.42,sign*math.sin(math.radians(a))-.20)
        def m(a,y):
            return min(base(a,y),.018-far_margin(a,y))
        def rear(a,y):
            return min(base(a,y),far_margin(a,y)+.018)
        far.region(_polys(ctx,lf,rear),shade(color,.13),outline=.39)
    pt.region(_polys(ctx,lf,m),color,outline=.39)

    def f_of(y): return (y-fig.crown)/fig.hh
    def plane(a,y):
        f=f_of(y)
        # Curved shadow over the rear/underside, following the hair mass.
        return min(m(a,y),(-34.-23.*gauss(f,.14,.25)-wrap180(a+view.yaw))/95.
                   + .10*smoothstep(.48,.94,f))
    pt.flat(_polys(ctx,lf,plane),shade(color,.24))

    if cut in ('buzz','balding'):
        return
    # A lock is a curved, tapered angular strip. The tint fills a mass of
    # hair in the direction it grows, rather than drawing vertical stripes.
    def lock(start,stop,center,width,tint):
        def margin(a,y):
            f=f_of(y)
            u=(f-start)/(stop-start)
            if not 0.<u<1.:
                return -1.
            w=width*math.sin(math.pi*u)**.72
            delta=abs(wrap180(a*lateral-center(u)))
            return min(m(a,y)-.010,(w-delta)/90.)
        pt.flat(_polys(ctx,lf,margin),tint)

    shine=light(color,.085)
    glint=light(color,.16)
    shadow=shade(color,.145)
    if cut in ('curly','afro'):
        # Staggered crescent folds. An outer ellipse minus an offset inner
        # ellipse gives the curved upper rim of a curl, not a polka dot.
        # These are bounded by the actual hair surface in every view.
        count = 8 if cut=='afro' else 6
        y0 = (lf.top-fig.crown)/fig.hh
        end = .67 if cut=='afro' else .60
        nrows = 5 if cut=='afro' else 4
        span = (end-y0)/nrows
        for row in range(nrows):
            center = y0+(row+.67)*span
            def folds(a,y,center=center,row=row):
                f=f_of(y)
                phase=a*count+row*152.+32.*math.sin(row*2.7)
                cell=round(phase/360.) % count
                jitter=math.sin(3.71*cell+4.13*row+fig.spec.seed*.37)
                u=wrap180(phase)/180.
                v=(f-center-.10*span*jitter)/(.64*span)
                outer = 1.-(u/(.76+.09*jitter))**2-v*v
                inner = (u/.65)**2+((v-.39)/.88)**2-1.
                return min(m(a,y)-.014, .06*outer, .06*inner)
            pt.flat(_polys(ctx,lf,folds),light(color,.11 if row%2==0 else .075))
        return
    if cut=='pixie':
        # Short, overlapping forward-directed locks. They converge toward
        # the fringe, rather than flowing in one continuous combed sweep.
        lock(-.065,.33,lambda u: -56.+25.*u,14,shine)
        lock(-.025,.35,lambda u: -14.-15.*u,13,glint)
        lock(.02,.33,lambda u: 24.-18.*u,12,shine)
        lock(.05,.48,lambda u: 65.-18.*u,15,shadow)
        lock(.05,.56,lambda u: -110.+22.*u,16,shadow)
    elif cut=='side_part':
        lock(-.045,.33,lambda u: 28.-85.*u+15.*u*u,27,shine)
        lock(.005,.33,lambda u: 40.-70.*u+8.*u*u,7,glint)
        lock(.055,.48,lambda u: 49.+36.*u,13,shadow)
        lock(.06,.69,lambda u: -78.-74.*u,16,shadow)
        lock(.015,.29,lambda u: 32.+8.*u,3,shade(color,.30))
    elif cut in ('center_part','bob','long'):
        end=.32 if cut=='center_part' else (.89 if cut=='bob' else 1.21)
        for sign in (-1.,1.):
            lock(-.025,end,lambda u,s=sign:s*(12+62*u-18*u*u),19,shine)
            lock(.035,end,lambda u,s=sign:s*(42+36*u+7*math.sin(math.pi*u)),6,glint)
            lock(.07,end,lambda u,s=sign:s*(94+20*u-8*math.sin(math.pi*u)),15,shadow)
    elif cut=='short':
        for sign in (-1.,1.):
            lock(-.025,.29,lambda u,s=sign:s*(8+43*u),17,shine)
            lock(.055,.31,lambda u,s=sign:s*(26+38*u),6,glint)
        lock(.12,.70,lambda u: -126+20*u,17,shadow)
        lock(.10,.67,lambda u: 125-15*u,15,shadow)
    else:
        # Gathered styles: hair pulled toward the tie at the back.
        for sign in (-1.,1.):
            lock(.025,.60,lambda u,s=sign:s*(12+150*u),19,shine)
            lock(.09,.66,lambda u,s=sign:s*(58+112*u),7,glint)
            lock(.17,.72,lambda u,s=sign:s*(99+73*u),12,shadow)


def paint_long_back(ctx: Ctx, pt: Paint, thickness: float, color: str) -> None:
    """A tapered hanging mass behind the head, continuous with its crown.

    Begin under the skull, not at an exposed vertical edge at the temple.
    Keep the existing back-hair bone and its depth convention. The shoulder
    and the nearer face locks cover the transition.
    """
    fig = ctx.fig
    hh = fig.hh
    front = surface(fig,'long',thickness,1.)
    mx = max(k.rx for k in fig.skull.keys)
    # Carry the upper rings' back contour down into a loose central sheet.
    # Start inside the main hair at the nape, then broaden over shoulders.
    start = front.section(fig.fy(.59))
    nape = front.section(fig.fy(.96))
    end = fig.chin + (.70 + 1.9*fig.spec.hair.length)*hh
    shoulder = fig.y_sh
    end = max(end, shoulder+.20*hh)
    back = fig.torso.section(shoulder).rzb
    z = min(-back-.07*hh, nape.cz-.60*nape.rzb)
    keys = [RingKey(start.y,start.rx*.69,.05*hh,start.rzb*.53,0.,start.cz-.40*start.rzb,2.),
            RingKey(nape.y,nape.rx*.91,.08*hh,nape.rzb*.70,0.,nape.cz-.29*nape.rzb,2.),
            RingKey(shoulder,mx+.10*hh,.09*hh,.115*hh,0.,z,2.),
            RingKey(lerp(shoulder,end,.68),mx+.07*hh,.08*hh,.09*hh,0.,z-.03*hh,2.),
            RingKey(end,mx*.65,.05*hh,.07*hh,0.,z,2.)]
    def ripple(a,y):
        f=(y-fig.crown)/hh
        return .025*hh*math.cos(math.radians(a*4)+f*5)*smoothstep(.7,1.3,f)
    lf=HairLoft(keys,[ripple],shape_preserving=True)
    pt.region(_polys(ctx,lf,None),color,outline=.39)
    def plane(a,y):
        f=(y-fig.crown)/hh
        return (-32.-14.*math.cos(f*2)-wrap180(a+ctx.view.yaw))/90.
    pt.flat(_polys(ctx,lf,plane),shade(color,.24))
    for sign in (-1,1):
        def locks(a,y,s=sign):
            u=(y-lf.top)/(lf.bottom-lf.top)
            center=s*(50.+16.*math.sin(math.pi*u))
            return (14.*math.sin(math.pi*u)**.6-abs(wrap180(a-center)))/90.
        pt.flat(_polys(ctx,lf,locks),light(color,.085))
