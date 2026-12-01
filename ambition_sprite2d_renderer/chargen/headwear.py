"""Fitted human headwear, with separate cloth and rigid-shell constructions.

Both hats use the same head-space fitting calculation. Their crowns, hems,
seams and hardware are projected from that geometry in every facing. No
new wardrobe tracks, raster products, or runtime controls are required.
"""
from __future__ import annotations

import math
from typing import Callable

from .body import Figure
from .drawkit import Ctx, surface_line
from .geometry import Loft, RingKey, gauss, lerp, loft_region, smoothstep, wrap180
from .hairdesign import HairLoft
from .svgout import Paint, light, mix, shade, simplify


def supports(fig: Figure, cuts: tuple[str, ...]) -> bool:
    # Animal ears/crests and the separately sculpted nihongami wig have their
    # own existing headwear fits. Do not infer their volume from a human cap.
    return fig.species == 'human' and 'nihongami' not in cuts


def hem(fig: Figure, kind: str, alpha: float) -> float:
    """Crown-to-chin fraction of the lower edge, in object space."""
    a = abs(wrap180(alpha))
    brow = fig.face['brow_f']
    if kind == 'beanie':
        # The turned-up cuff is low over the temples and upper ear, with
        # sufficient clearance above the brow in front.
        front = min(.325, brow-.078)
        return front + (.54-front)*smoothstep(18.,145.,a) + .055*gauss(a,93.,30.)
    # A high brow, a slight arch over the ear, and a deeper nape protect the
    # head without pulling the rim straight across the face.
    front = min(.265,brow-.115)
    return (front + (.55-front)*smoothstep(28.,155.,a)
            - .075*gauss(a,96.,22.))


def fitting_surfaces(fig: Figure, cuts: tuple[str, ...]):
    """Scalp and authored hair actually under the crown (including swaps)."""
    from . import hairdesign, headdraw

    yield fig.skull, None
    for cut in sorted(set(cuts) - {'bald'}):
        if hairdesign.supported(fig,cut):
            yield (hairdesign.surface(fig,cut,headdraw.hair_thickness(fig,cut),1.),
                   hairdesign.coverage(fig,cut,1.))
        else:
            yield headdraw._hair_loft(fig,cut), headdraw._hair_margin(fig,cut)


def crown(fig: Figure, kind: str, cuts: tuple[str, ...]) -> Loft:
    """A smooth enclosing crown with its own material-dependent silhouette.

    Fit circular/elliptical sections to samples of the real scalp and hair,
    rather than add the thickest lock's height to every skull ring. A symmetric
    enclosure also fits the corresponding mirrored asymmetric haircut.
    """
    hh = fig.hh
    cloth = kind == 'beanie'
    surfaces = list(fitting_surfaces(fig,cuts))
    top = min(lf.top for lf,_ in surfaces) - (.115 if cloth else .075)*hh
    bottom = fig.fy(.61)
    shoulder = fig.fy(.29 if cloth else .32)
    center = fig.skull.section(fig.fy(.30)).cz - (.025 if cloth else .005)*hh
    skull = [k for k in fig.skull.keys if k.y <= fig.fy(.65)]
    pad = (.029 if cloth else .037)*hh
    width = max(k.rx for k in skull) + pad
    front = max(k.rzf + k.cz-center for k in skull) + pad
    rear = max(k.rzb + center-k.cz for k in skull) + pad
    levels = {lerp(top,bottom,i/36.) for i in range(37)}
    levels.update(k.y for lf,_ in surfaces for k in lf.keys if top < k.y < bottom)
    def profile(y):
        # One continuous dome rather than individual swollen rings following
        # each curl. The soft crown narrows a little toward its cuff; the
        # steel shell has a more upright wall below the shoulder.
        u = min(1.,(y-top)/(shoulder-top))
        radius = math.sqrt(max(0.,u*(2.-u)))
        return radius*(1.-(.10 if cloth else .025)*smoothstep(shoulder,bottom,y))

    # Fit the dimensions of the entire dome to the enclosed geometry. A
    # wider curl sets the width of the crown, not a bump at just that height.
    cloud = [(p[0],p[2]-center,profile(y))
             for y in sorted(levels-{top})
             for lf,cover in surfaces if lf.top <= y <= lf.bottom
             for a,p in lf.ring(y)
             if cover is None or cover(a,y) >= -.015]
    for x,z,r in cloud:
        width = max(width,(abs(x)+pad)/r)
        if z>=0:
            front = max(front,(z+pad)/r)
        else:
            rear = max(rear,(-z+pad)/r)
    scale = max(1.,max(math.hypot(x/width,z/(front if z>=0 else rear))/r
                       + pad/max(width,front,rear)/r for x,z,r in cloud))
    width,front,rear = width*scale,front*scale,rear*scale
    # Keep the top closed and the sidewall continuous with the profile.
    keys = [RingKey(y,width*profile(y),front*profile(y),rear*profile(y),0.,center,2.)
            for y in sorted(levels)]

    def trim(a,y):
        d = hem(fig,kind,a)-(y-fig.crown)/hh
        if cloth:
            # A rolled double thickness of knit, rounded into its fold at
            # the top rather than a detached disk beneath the crown.
            return .037*hh*smoothstep(.147,.102,d)*smoothstep(-.035,.020,d)
        # The rolled steel lip is thicker at the brow. A real volume on the
        # same surface, not an unrelated line drawn through the helmet.
        return hh*(.031+.032*gauss(wrap180(a),0.,43.))*smoothstep(.083,.030,d)

    return HairLoft(keys,[trim],shape_preserving=True)


def _region(ctx: Ctx, lf: Loft, margin: Callable[[float,float],float]):
    return [simplify(p,tol=.025) for p in loft_region(ctx.view,lf,lf.top,lf.bottom,
                                                    margin,step=ctx.fig.hh/94.)]


def _seam(ctx: Ctx, pt: Paint, lf: Loft, points, color: str, width: float):
    for run in surface_line(ctx,lf,points,out=.035,thresh=.10):
        pt.line(run,color,width,fixed=True)


def _hem_line(ctx: Ctx, pt: Paint, lf: Loft, kind: str, distance: float,
              color: str, width: float):
    fig = ctx.fig
    _seam(ctx,pt,lf,[(a,fig.fy(hem(fig,kind,a)-distance))
                     for a in range(-180,181,5)],color,width)


def _straps(ctx: Ctx, pt: Paint, lf: Loft, color: str):
    """Two retention straps on each side, attached to the rigid rim.

    Their cheek paths are sampled on the real face. The join lies below the
    pinna; the chin segment passes under the jaw, not across the mouth.
    """
    fig,view = ctx.fig,ctx.view
    hh = fig.hh
    leather = mix('#34322d',shade(color,.38),.26)
    edge = shade(leather,.45)
    web = light(leather,.16)
    for sign in (-1.,1.):
        join=(sign*81.,.755)
        def facepoint(a,f):
            return fig.head.point(a,fig.fy(f),.014*hh)
        def branch(anchor,intermediate):
            a=sign*anchor
            f=hem(fig,'helmet',a)-.032
            return [(a,lf.point(a,fig.fy(f))),
                    (intermediate[0],facepoint(*intermediate)),
                    (join[0],facepoint(*join))]
        paths=[branch(69.,(sign*72.,.595)),branch(119.,(sign*107.,.64)),
               [(a,facepoint(a,f)) for a,f in (join,(sign*63.,.86),
                                               (sign*38.,.96),(sign*12.,.992),(0.,.992))]]
        for path in paths:
            # Clip to facing segments of the anatomical surface. Draw behind
            # the shell itself, which covers the upper ends of both straps.
            run=[]
            for a,p in path:
                if view.facing(a) > .025:
                    run.append(ctx.p(p))
                elif run:
                    if len(run)>1:
                        pt.line(run,edge,.039*hh,fixed=True)
                        pt.line(run,leather,.026*hh,fixed=True)
                    run=[]
            if len(run)>1:
                pt.line(run,edge,.039*hh,fixed=True)
                pt.line(run,leather,.026*hh,fixed=True)
        if view.facing(join[0])>.35:
            x,y=ctx.p(facepoint(*join))
            w,h=.020*hh,.026*hh
            pt.region([[(x-w,y-h),(x+w,y-h),(x+w,y+h),(x-w,y+h)]],web,outline=.17)


def _rivets(ctx: Ctx, pt: Paint, lf: Loft, color: str):
    fig=ctx.fig
    for a in (-119.,-69.,69.,119.):
        if ctx.view.facing(a) < .20:
            continue
        f=hem(fig,'helmet',a)-.071
        # The washer follows the metal surface and foreshortens in profile.
        for size,tint in ((1.,shade(color,.39)),(.60,light(color,.37))):
            poly=[ctx.p(lf.point(a+3.5*size*math.cos(t),fig.fy(f+.017*size*math.sin(t)),.05))
                  for t in (2*math.pi*i/14 for i in range(14))]
            pt.flat([poly],tint,smooth=True)


def paint(ctx: Ctx, pt: Paint, kind: str, color: str, cuts: tuple[str,...]):
    fig = ctx.fig
    hh = fig.hh
    lf = crown(fig,kind,cuts)
    def f(y): return (y-fig.crown)/hh
    def d(a,y): return hem(fig,kind,a)-f(y)
    def face_angle(a): return wrap180(a+ctx.view.yaw)
    if kind == 'helmet':
        _straps(ctx,pt,lf,color)
    pt.region(_region(ctx,lf,d),color,outline=.38)
    # One continuous cel-shadow; shaped by the curved crown and lower wall.
    def dark(a,y):
        return min(d(a,y),(-37.-18.*gauss(f(y),.07,.24)-face_angle(a))/90.)
    pt.flat(_region(ctx,lf,dark),shade(color,.23 if kind=='helmet' else .18))

    if kind == 'beanie':
        def cuff(a,y): return min(d(a,y),.145-d(a,y))
        cuff_col=shade(color,.09)
        pt.flat(_region(ctx,lf,cuff),cuff_col)
        pt.flat(_region(ctx,lf,lambda a,y:min(cuff(a,y),dark(a,y))),shade(cuff_col,.18))
        # Rib knit: upright recessed grooves and a neighboring thread ridge.
        # A single cuff has 30 ribs, not tiny per-stitch noise at sprite scale.
        for a in range(-180,180,12):
            if ctx.view.facing(a)<.17:
                continue
            for shift,tint,width in ((0.,shade(cuff_col,.27),.009*hh),
                                     (3.,light(cuff_col,.13),.008*hh)):
                aa=a+shift
                pts=[(aa,fig.fy(hem(fig,kind,aa)-t)) for t in (.124,.094,.059,.025)]
                _seam(ctx,pt,lf,pts,tint,width)
        _hem_line(ctx,pt,lf,kind,.142,shade(color,.32),.012*hh)
        _hem_line(ctx,pt,lf,kind,.156,light(color,.12),.009*hh)
        # Crown decreases join the dome in four broad knitted panels. Keep
        # them confined to the top: a beanie is soft, not a ribbed hard shell.
        top=f(lf.top)
        for a0 in (-145.,-55.,35.,125.):
            pts=[(a0+10.*(1.-u),fig.fy(lerp(top+.035,.17,u))) for u in (0.,.15,.35,.55,.75,1.)]
            _seam(ctx,pt,lf,pts,shade(color,.15),.010*hh)
        # One soft fabric crease above the cuff, visible where it wraps the
        # rear crown. No glossy edge highlight on knitted wool.
        for sign in (-1.,1.):
            pts=[(sign*a,fig.fy(hem(fig,kind,a)-.19-.025*math.sin(math.pi*(a-56)/65)))
                 for a in range(56,122,7)]
            _seam(ctx,pt,lf,pts,shade(color,.12),.009*hh)
    else:
        # A broad shaped reflection on rigid painted steel. It stops above
        # the rolled rim; the narrow highlight stays on its upper shoulder.
        def shine(a,y):
            aa=face_angle(a)
            top=f(lf.top)
            u=(f(y)-top)/(.34-top)
            center=36.+12.*gauss(f(y),.04,.16)
            width=26.*math.sqrt(max(0.,1.-((u-.48)/.45)**2))
            return min(d(a,y)-.10,(width-abs(aa-center))/90.,u-.03,.93-u)
        pt.flat(_region(ctx,lf,shine),light(color,.21))
        def rim(a,y): return min(d(a,y),.075-d(a,y))
        pt.flat(_region(ctx,lf,rim),shade(color,.26))
        pt.flat(_region(ctx,lf,lambda a,y:min(d(a,y)-.045,.069-d(a,y))),light(color,.25))
        _hem_line(ctx,pt,lf,kind,.075,shade(color,.38),.012*hh)
        _rivets(ctx,pt,lf,color)
