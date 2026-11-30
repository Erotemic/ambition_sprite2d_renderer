"""Chambered-nautilus anatomy for chargen, in the figure's body coordinates.

The curved shell and protruding animal are distinct lofts. A hood surface
arches from the upper shell lip to the oral crown. Its markings and the
shell's growth bands are surface markings, not view-specific decals.
"""
from __future__ import annotations

from functools import lru_cache
import math

from .drawkit import Ctx, Part, shaded_region, surface_line
from .face import (Expression, TALKING, VISEMES, eyes_part,
                   mouth_part, with_viseme)
from .family import family_of
from .geometry import (add3, loft_region, ring_runs, runs_to_polygons, scale3, smoothstep,
                       wrap180)
from .svgout import Paint, mix, shade


def aperture_width(f: float) -> float:
    """Opening tapers toward the upper shell lip and ventral whorl."""
    return 48 * smoothstep(.26, .42, f) * (1-.90*smoothstep(.73,.97,f))


def aperture(a: float, f: float) -> float:
    return min(f-.24, .97-f, (aperture_width(f)-abs(wrap180(a)))/100)


def _frac(fig,y):
    return (y-fig.crown)/fig.hh


def _palette(ctx):
    return (mix('#f3e3c9',ctx.skin,.10), mix('#924b3c',ctx.skin,.16),
            mix('#f0d5a7',ctx.skin,.20), mix('#b36b38',ctx.skin,.18),
            mix('#ded1b5',ctx.skin,.34), mix('#493328',ctx.skin,.15))


def _shell(ctx,pt):
    fig=ctx.fig; hd=fig.skull; h=fig.hh
    ivory,rust,rim,_,_,dark=_palette(ctx)
    # Dense contour sampling keeps the large whorl round at bust scale.
    pt.region(loft_region(ctx.view,hd,hd.top,hd.bottom,step=.20),ivory)

    # The side bands radiate from the umbilicus. Angular phase and radial
    # curvature continue over the outer shoulder into the rear view.
    @lru_cache(maxsize=8192)
    def polar(a,y):
        _,_,z=hd.point(a,y)
        dy,dz=_frac(fig,y)-.405,z/h+.11
        return math.atan2(dy,dz),math.hypot(dy,dz)

    def opening(a,y):return aperture(a,_frac(fig,y))
    def stripe(a,y):
        th,r=polar(a,y)
        # Whole-number angular harmonics avoid a seam at the polar branch.
        # Uneven widths and a changing phase follow the growth of the whorl.
        phase=12*th+6.1*r+.56*math.sin(5*th+2*r)+.13*math.sin(17*th)
        width=.08+.14*math.cos(4*th)+.18*(1-smoothstep(.13,.40,r))
        return min(math.cos(phase)-width,r-.075,-opening(a,y)-.015)
    # Higher angular sampling for smooth tapered stripe boundaries. Use
    # one fill region so neighboring sampled strips do not show hairlines.
    levels=max(2,math.ceil((hd.bottom-hd.top)/.20))
    rings=[ring_runs(ctx.view,hd,hd.top+(hd.bottom-hd.top)*i/levels,
                     stripe,n=144) for i in range(levels+1)]
    pt.region(runs_to_polygons(rings),rust,ink=False)
    # Shading follows the shell's curvature, including over the dark bands.
    def shadow(a,y):
        f=_frac(fig,y); facing=ctx.view.facing(a)
        return max(.12-facing, f-.86)
    pt.flat(loft_region(ctx.view,hd,hd.top,hd.bottom,shadow,step=.32),
            '#644a43',opacity=.14)
    def highlight(a,y):
        th,r=polar(a,y)
        return min(ctx.view.facing(a)-.48,.65-r,.45-_frac(fig,y),-opening(a,y)-.02)
    pt.flat(loft_region(ctx.view,hd,hd.top,hd.bottom,highlight,step=.32),
            '#fff5e1',opacity=.13)
    # A small darkened umbilical depression, not an exposed cross-section.
    def hub(a,y):
        _,r=polar(a,y)
        return min(.13-r,(abs(wrap180(a))-45)/90,-opening(a,y))
    pt.flat(loft_region(ctx.view,hd,fig.fy(.25),fig.fy(.61),hub,step=.20),
            mix(ivory,rust,.60))
    # A distinct aperture and a rolled pale lip. The front face is recessed
    # by the shell loft itself; the protruding animal covers its centre.
    pt.flat(loft_region(ctx.view,hd,fig.fy(.24),fig.fy(.97),opening,step=.22),mix(dark,rust,.35))
    pt.region(loft_region(ctx.view,hd,fig.fy(.235),fig.fy(.985),
            lambda a,y:min(opening(a,y)+.035,.020-opening(a,y)),step=.20),rim,ink=False)
    for sign in (-1,1):
        points=[(sign*aperture_width(f),fig.fy(f)) for f in
                (.26,.29,.32,.36,.40,.46,.52,.59,.65,.72,.78,.83,.89,.93,.96)]
        for run in surface_line(ctx,hd,points,out=.06,thresh=.035):
            pt.line(run,shade(rust,.26),.30)
    # Sparse growth sutures near the edge, following the shell's rings.
    for f in (.17,.88):
        points=[(a,fig.fy(f+.016*math.cos(math.radians(a*2))))
                for a in range(-180,181,5) if abs(a)>72]
        # Each half must be drawn separately, not connected across the face.
        for sign in (-1,1):
            for run in surface_line(ctx,hd,[p for p in points if p[0]*sign>0],out=.03,thresh=.18):
                pt.line(run,mix(rust,ivory,.30),.18)


def _hood_point(fig,u,t):
    """Curved leathery hood: u across its ridge, t toward its free lip."""
    h=fig.hh; P=family_of(fig.spec).body
    w=.035+.35*math.sin(math.pi*t*.80)**.78
    x=u*w*P.head_width
    # Rounded crown, a gently hollowed slope, and two fleshy side lobes.
    y=.285+.265*t-.065*math.exp(-((t-.11)/.13)**2)
    y+=(.095+.020*t)*abs(u)**1.65+.028*math.sin(math.pi*t)
    z=(.11+.64*t-.19*u*u*math.sin(math.pi*t*.84))*P.head_depth
    return (x*h,fig.fy(y),z*h)


def _hood(ctx,pt):
    fig=ctx.fig
    ivory,_,rim,col,_,dark=_palette(ctx)
    def P(u,t):return ctx.p(_hood_point(fig,u,t))
    def patch(ulo,uhi,tlo,thi):
        # Sweep cross-sections, retaining the curved ridge and the concave
        # side/profile silhouette instead of convexifying the entire hood.
        rows=[[P(ulo+(uhi-ulo)*i/12,tlo+(thi-tlo)*j/22)
               for i in range(13)] for j in range(23)]
        return [a+b[::-1] for a,b in zip(rows,rows[1:])]
    pt.region(patch(-1.,0.,0.,1.)+patch(0.,1.,0.,1.),rim,outline=.30)
    # Paint the two lobes in their projected order, with a broad warm ridge.
    order=((-0.92,0.),(0.,.92)) if ctx.view.s<=0 else ((0.,.92),(-.92,0.))
    for j,(lo,hi) in enumerate(order):
        color=mix(col,dark,.12) if j==0 else col
        pt.region(patch(lo,hi,.035,.951),color,ink=False)
    pt.region(patch(-.23,.23,.075,.88),mix(col,ivory,.12),ink=False)
    pt.line([P(0,t/18) for t in range(3,17)],mix(col,rim,.44),.23)
    # Irregular pale speckles, sampled in the hood's actual surface space.
    # Large spots are sparse and small spots fill the intervening space.
    for j in range(1,12):
        t=.06+.076*j
        for i in range(-6,7):
            u=i*.125+.028*math.sin(i*9+j*3.7)
            tt=t+.021*math.sin(i*5.8+j*2.3)
            if ctx.view.s*u>.37:continue
            if abs(u)>.81 or not .11<tt<.91:continue
            r=.010+.006*(.5+.5*math.sin(i*7+j*11))
            poly=[P(u+1.9*r*math.cos(a),tt+r*math.sin(a)) for a in
                  (math.tau*k/9 for k in range(9))]
            pt.flat([poly],ivory if (i+j)%3 else mix(ivory,col,.23))
    lip=[P(i/18,1) for i in range(-18,19)]
    pt.line(lip,shade(dark,.08),.36)
    pt.line([P(i/18,.973) for i in range(-18,19)],rim,.36)


def _shell_depth(ctx, p):
    """Frontmost solid shell along p's projected ray, or -infinity.

    The shell uses elliptical horizontal sections. Solve the intersection
    with each of the front/back half ellipses; iterate for the camera pitch.
    An intersection inside the aperture is open, not an occluding surface.
    """
    v=ctx.view;hd=ctx.fig.skull
    x,sy=ctx.p(p); y=p[1]; best=-math.inf
    for _ in range(3):
        if not hd.top<y<hd.bottom:return -math.inf
        k=hd.section(y); candidates=[]
        for sign,rz in ((1,k.rzf),(-1,k.rzb)):
            if min(k.rx,rz)<1e-6:continue
            a=(-v.s/k.rx,v.c/rz)
            b=((x*v.c-k.cl)/k.rx,(x*v.s-k.cz)/rz)
            A=sum(q*q for q in a);B=2*sum(q*r for q,r in zip(a,b));C=sum(q*q for q in b)-1
            disc=B*B-4*A*C
            if disc<0:continue
            for d in ((-B+math.sqrt(disc))/(2*A),(-B-math.sqrt(disc))/(2*A)):
                l=x*v.c-d*v.s-k.cl; z=x*v.s+d*v.c-k.cz
                if sign*z<0:continue
                al=math.degrees(math.atan2(l/k.rx,z/rz))
                if aperture(al,_frac(ctx.fig,y))>0:continue
                candidates.append(d)
        if not candidates:return -math.inf
        best=max(candidates);y=sy-v.sp*best
    return best


def _soft_head(ctx,pt):
    fig=ctx.fig; h=fig.hh; hd=fig.head
    _,_,_,_,flesh,dark=_palette(ctx)
    @lru_cache(maxsize=8192)
    def visible(a,y):
        p=hd.point(a,y)
        return min(h,ctx.view.depth(p)-_shell_depth(ctx,p)+.025*h)
    shaded_region(ctx,pt,hd,hd.top,hd.bottom,flesh,visible,
                  shade_frac=.18,shade_cap=.095*h,lit=True)
    # Mantle folds and sheaths under the eye and hood. These are paired
    # ridges on the oral collar, not human lips or an octopus' suckers.
    for sign in (-1,1):
        for f in (.69,.76,.83):
            path=[(sign*a,fig.fy(f+.025*math.sin(math.pi*a/90))) for a in range(9,90,4)]
            path=[(a,y) for a,y in path if visible(a,y)>0]
            for run in surface_line(ctx,hd,path,out=.055,thresh=.12):
                pt.line(run,mix(flesh,dark,.46),.44)
            path=[(a,y-.017*h) for a,y in path]
            for run in surface_line(ctx,hd,path,out=.08,thresh=.12):
                pt.line(run,mix(flesh,'#fff2d7',.48),.48)
    _hood(ctx,pt)


def shell_paint(ctx: Ctx, pt: Paint) -> None:
    # Looking from behind, the solid shell must occlude the animal. From the
    # front and side, the animal emerges in front of the shell's aperture.
    if ctx.view.c < -.18:
        if ctx.view.c > -.96:_soft_head(ctx,pt)
        _shell(ctx,pt)
    else:
        _shell(ctx,pt)
        _soft_head(ctx,pt)


def tentacle_axes(fig,e: Expression):
    """Visible suckerless cirri with roots on the protruding oral crown.

    Ring 0 is the pair of upper/lateral sensory fans, ring 1 the lower
    feeding crown. Length, launch angle and curl vary with the attachment.
    """
    h=fig.hh
    for ring,count in ((0,10),(1,9)):
        for j in range(count):
            u=2*j/(count-1)-1
            s=math.copysign(1,u) if u else 0.
            v=abs(u)
            a=u*(71 if ring==0 else 46)
            f=(.735 if ring==0 else .84)+(.042 if ring==0 else -.018)*v
            root=fig.head.point(a,fig.fy(f),.025*h)
            x,y,z=root
            # Upper sensory cirri project forward before curling; lower
            # feeding cirri form a downward fan. All motion is spatial.
            length=(.35+.23*v+.065*math.cos(v*18)) if ring==0 else (.24+.14*(1-v)+.035*math.cos(v*16))
            splay=(.17+.14*v+.11*e.open+.09*e.wide)*u*h
            drop=(.17+.24*(1-v)+.06*math.cos(v*15) if ring==0 else .34+.11*(1-v))*h
            drop*=1-.27*e.smile+.15*e.open
            reach=length*h*(1+.18*e.open-.10*e.round)
            curl=(.14+.12*e.round+.065*math.cos(v*17))*h
            bend=s*(.035+.035*math.cos(v*19))*h
            b=(x+.12*splay-.40*bend,y-.025*drop,z+.30*reach)
            c=(x+1.54*splay+bend,y+1.44*drop,z+.76*reach)
            d=(x+1.19*splay-.55*bend,y+drop-curl*(1.3 if ring==0 else .69),z+reach+curl*.47)
            def sample(t):
                q=1-t
                return tuple(q*q*q*A+3*q*q*t*B+3*q*t*t*C+t*t*t*D
                             for A,B,C,D in zip(root,b,c,d))
            yield ring,u,[sample(i/24) for i in range(25)]


def mouth_paint(ctx: Ctx, pt: Paint, e: Expression) -> None:
    fig=ctx.fig; h=fig.hh
    if ctx.view.c<-.84:return
    _,_,_,_,flesh,dark=_palette(ctx)
    axes=sorted(tentacle_axes(fig,e),key=lambda q:sum(ctx.view.depth(p) for p in q[2])/len(q[2]))
    # A small concealed central mouth, not an exposed human mouth.
    if ctx.view.c>.15:
        a=ctx.p(fig.head.point(0,fig.fy(.80),.033*h))
        rx=h*(.07+.026*e.wide)*max(.35,ctx.view.c); ry=h*(.022+.03*e.open)
        pt.region([[(a[0]+rx*math.cos(t),a[1]+ry*math.sin(t)) for t in
                   (math.tau*i/18 for i in range(18))]],dark,outline=.19)
    for ring,u,axis in axes:
        # The sheaths are fleshy and broad at the base, tapering to slender
        # sensory tips. No octopus-like sucker rows.
        pts=[ctx.p(p) for p in axis]; left=[];right=[]
        r0=h*(.049 if ring==0 else .042)
        for i,(x,y) in enumerate(pts):
            A,B=pts[max(0,i-1)],pts[min(len(pts)-1,i+1)]
            dx,dy=B[0]-A[0],B[1]-A[1];L=math.hypot(dx,dy) or 1.
            t=i/(len(pts)-1)
            r=r0*(.16+.84*(1-t)**1.8)*(1-.92*t**7)
            nx,ny=-dy/L*r,dx/L*r
            left.append((x+nx,y+ny));right.append((x-nx,y-ny))
        col=mix(flesh,'#fff1d6',.29 if ring==0 else .12)
        if ctx.view.s*u>.22:col=mix(col,dark,.24)
        pt.flat([left+right[::-1]],col,smooth=True)
        edge=mix(col,dark,.69)
        pt.line(left[1:],edge,.19);pt.line(right[1:],edge,.19)
        pt.line([(a[0]*.65+b[0]*.35,a[1]*.65+b[1]*.35)
                 for a,b in zip(left[2:-9],right[2:-9])],mix(col,'#fff7e7',.55),.22)
        # Two short folds at the thick base suggest separate oral sheaths.
        for i in (3,6):
            pt.line([left[i],right[i]],mix(col,dark,.37),.16)


def _eye(ctx,pt,side,e,blink=False):
    """Pale pinhole-eye organ on the flank below the hood.

    The eye is projected in its own anatomical plane; it never faces the
    camera merely because its sprite is viewed from a different direction.
    """
    fig=ctx.fig;h=fig.hh
    a=side*fig.face['eye_alpha'];rad=math.radians(a)
    if ctx.view.facing(a)<.10 or ctx.view.c<-.18:return
    _,_,_,_,flesh,dark=_palette(ctx)
    origin=fig.head.point(a,fig.fy(fig.face['eye_f']),.045*h)
    U=(math.cos(rad),0.,-math.sin(rad));V=(0.,1.,0.)
    def P(x,y):return ctx.p(add3(origin,add3(scale3(U,x*h),scale3(V,y*h))))
    def oval(x,y,rx,ry):return [P(x+rx*math.cos(t),y+ry*math.sin(t)) for t in
                               (math.tau*i/24 for i in range(24))]
    # Skip an eye buried by the near lip of the shell.
    if ctx.view.depth(origin)<_shell_depth(ctx,origin)-.025*h:return
    w=.084*fig.spec.face.eye_size
    height=.084*fig.spec.face.eye_size
    # The entire bulb remains the same size under a blink; only the aperture
    # closes. Slightly warm surrounding tissue merges into the oral mantle.
    pt.region([oval(0,0,w*1.17,height*1.10)],mix(flesh,dark,.23),outline=.21)
    pt.flat([oval(0,-.005,w,height)],mix(flesh,'#f0e3ca',.68))
    if blink:
        pt.line([P(-w*.82,-.004),P(0,.014),P(w*.82,-.004)],dark,.33)
        return
    lid=max(0,e.lid); opening=max(.08,1-lid-.52*e.squint+.34*max(0,-e.lid))
    gx,gy=e.gaze
    x=.025*gx;y=-.021*gy+.024*lid
    ry=.040*opening;rx=.027*max(.65,e.pupil)
    pt.flat([oval(x,y,rx,ry)],dark)
    if opening>.25:pt.flat([oval(x-.009,y-.011,.010,.009)],'#fff5df')
    upper=[P(-w,-height*.22),P(-w*.55,-height*.72+height*lid*.7),
           P(w*.32,-height*.80+height*lid*.78),P(w,-height*.24)]
    pt.line(upper,mix(flesh,dark,.64),.34)


def face_parts(ctx: Ctx, expressions):
    """Publish the standard face channels with nautilus-specific anatomy."""
    out=[]
    if ctx.view.c>=-.18:
        for name,e in expressions.items():
            pt=ctx.new()
            for side in (-1,1):_eye(ctx,pt,side,e)
            if pt.els:
                key=eyes_part(name)
                out.append(Part(key,'head',54.2,pt.els,'Nautilus eyes - '+name,
                                key+'_vis',int(name=='neutral')))
        blink=ctx.new()
        for side in (-1,1):_eye(ctx,blink,side,expressions['neutral'],blink=True)
        if blink.els:out.append(Part('face_blink','head',55.9,blink.els,'Blink','face_blink_vis',0))
    for name in TALKING:
        for vis in VISEMES:
            pt=ctx.new();mouth_paint(ctx,pt,with_viseme(expressions[name],vis))
            if pt.els:
                key=mouth_part(name,vis)
                out.append(Part(key,'head',49.4 if ctx.view.c<-.18 else 54.6,pt.els,
                                'Oral crown - '+name+' '+vis,key+'_vis',int((name,vis)==('neutral','rest'))))
    return out
