"""Anthropomorphic proboscidean head, in chargen's common 3D body frame.

The existing quadruped elephant/mammoth art uses fan-shaped pinnae and
constant-length tapered trunk chains. Here the same construction is adapted
to the humanoid head loft and the shared view projection. Trunk poses use the
existing mouth/viseme channels (a deformable head part, not a new skeleton).
"""
from __future__ import annotations

import math

from ..core.curves import catmull_rom_path
from .drawkit import Part, shaded_region, surface_line
from .geometry import lerp2
from .svgout import FINE, light, mix, shade

IVORY = '#f1dfbe'
IVORY_SHADE = '#c3a887'
# Normalized pinna outline: inner hinge, wide superior fan, tapered lobe.
EAR_RIM = ((-.04,.14),(.13,-.025),(.40,-.08),(.66,.01),(.83,.19),
           (.86,.38),(.73,.58),(.52,.83),(.35,1.02),(.23,.91),
           (.13,.70),(.04,.50),(-.045,.34))
EAR_INNER = ((.04,.19),(.18,.07),(.39,.015),(.61,.08),(.74,.22),
             (.76,.37),(.63,.55),(.46,.76),(.34,.88),(.25,.73),(.16,.53))


def ear_point(fig, sign, u, v):
    """The fan extends laterally from its hinge and sweeps backward.

    A front view sees the broad pinna; a profile sees its foreshortened
    curved plane, not a second copy of the frontal silhouette.
    """
    h = fig.hh
    return (sign*h*(.37+.84*u), fig.fy(.22+.85*v),
            h*(-.12-.52*u+.10*math.sin(math.pi*v)*math.sin(math.pi*u)))


def _ear(ctx, sign):
    pt = ctx.new(); h = ctx.fig.hh; skin = ctx.skin
    def p(u,v): return ctx.p(ear_point(ctx.fig,sign,u,v))
    def poly(points): return [p(*q) for q in catmull_rom_path(points,steps=5)]
    inner = ctx.view.depth((sign*.55,0.,1.)) > .08
    col = skin if inner else shade(skin,.12)
    pt.region([poly(EAR_RIM)],col,outline=FINE*1.1)
    if inner:
        flesh=mix(skin,'#c59a92',.38)
        pt.flat([poly(EAR_INNER)],flesh)
        pt.flat([poly(((.06,.20),(.18,.08),(.37,.045),(.26,.26),(.19,.42),
                       (.31,.77),(.25,.73),(.13,.48)))],shade(skin,.16))
        for path in (((.17,.26),(.36,.22),(.65,.20)),((.19,.40),(.40,.43),(.69,.39)),
                     ((.21,.49),(.36,.58),(.49,.68)),((.25,.63),(.31,.76),(.35,.83))):
            pt.line([p(*q) for q in path],shade(flesh,.18),.012*h)
    else:
        pt.flat([poly(((.15,.15),(.35,.02),(.66,.09),(.74,.25),(.60,.40),(.29,.57),(.15,.44)))],light(col,.10))
        pt.line([p(*q) for q in ((.09,.22),(.29,.38),(.38,.70),(.35,.88))],shade(col,.22),.014*h)
    pt.line([p(*q) for q in ((.21,.015),(.39,-.025),(.61,.045),(.76,.19))],light(skin,.18),.017*h)
    return pt


def _ribbon(ctx, points, start, end, exponent=1.):
    """Smooth tapered rails along a projected spatial centreline."""
    path = catmull_rom_path([ctx.p(q) for q in points],closed=False,steps=5)
    left,right=[],[]
    for i,(x,y) in enumerate(path):
        a,b=path[max(i-1,0)],path[min(i+1,len(path)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        n=math.hypot(dx,dy) or 1.
        t=i/(len(path)-1); r=end+(start-end)*(1-t)**exponent
        left.append((x-dy*r/n,y+dx*r/n));right.append((x+dy*r/n,y-dx*r/n))
    return left,right,path


def tusk_axis(fig, sign):
    """A pair of curved incisors rooted in the lower upper jaw."""
    h=fig.hh
    return [(sign*x*h,fig.fy(y),z*h) for x,y,z in
            ((.215,.70,.285),(.255,.82,.43),(.29,.97,.64),
             (.34,1.045,.83),(.39,1.01,1.015),(.43,.81,1.13))]


def _tusk(ctx,sign):
    pt=ctx.new();h=ctx.fig.hh
    l,r,path=_ribbon(ctx,tusk_axis(ctx.fig,sign),.086*h,.006*h,.83)
    # Round the embedded root instead of showing a square ivory cut.
    for i in range(5):
        t=math.sin((i+1)*math.pi/10)
        l[i]=lerp2(path[i],l[i],t);r[i]=lerp2(path[i],r[i],t)
    col=IVORY if ctx.view.depth((sign,0.,.1))>=-.05 else '#d6c4a8'
    pt.region([l+r[::-1]],col,outline=FINE*.8)
    pt.flat([r+[lerp2(a,b,.59) for a,b in zip(l,r)][::-1]],IVORY_SHADE)
    pt.line([lerp2(a,b,.23) for a,b in zip(l,r)][2:-3],'#fff1d7',.018*h)
    return pt


def trunk_axis(fig, expression):
    """A constant-length spatial chain. All visemes share the same root
    and length, with gentle changes in distal curl, not a scaling nose."""
    h=fig.hh
    # Start on the forehead, pass out from the skull, descend and curl
    # outward at the tip. A speaking expression mostly flexes the last links.
    x,y,z=0.,fig.fy(.40),.28*h
    points=[(x,y,z)]
    angles=(52.,39.,19.,3.,-1.,8.,37.,75.,125.)
    length=.136*h*fig.spec.head.muzzle
    for i,angle in enumerate(angles):
        angle+= (expression.open*12.+expression.smile*5.+expression.round*7.)*(i/8)**2
        a=math.radians(angle)
        y+=length*math.cos(a);z+=length*math.sin(a)
        points.append((x,y,z))
    return points


def mouth_paint(ctx,pt,e):
    # Directly from behind, the head and trunk conceal the oral anatomy.
    if ctx.view.c<-.94:return
    fig=ctx.fig;h=fig.hh;skin=ctx.skin
    # A little lip beneath the trunk, visible beside it from the side.
    for sign in (-1,1):
        knots=[(sign*a,fig.fy(f)) for a,f in ((17,.86),(27,.885+.025*e.open),(44,.86-.018*e.smile))]
        for run in surface_line(ctx,fig.head,knots,out=.06,thresh=.13):
            pt.line(run,shade(skin,.49),.020*h)
    l,r,path=_ribbon(ctx,trunk_axis(fig,e),.178*h,.062*h,.93)
    # Open root: the forehead blends into the trunk without an outlined cap.
    pt.line(l[3:],shade(skin,.58),.026*h,smooth=False,fixed=True)
    pt.line(r[3:],shade(skin,.58),.026*h,smooth=False,fixed=True)
    pt.flat([l+r[::-1]],skin)
    # Curved side shadow; fade the first part of the rail into the skull.
    rail=[lerp2(a,b,.68+.25*max(0.,1-i/10)) for i,(a,b) in enumerate(zip(l,r))]
    pt.flat([r+rail[::-1]],shade(skin,.22))
    pt.line([lerp2(a,b,.28) for a,b in zip(l,r)][4:-4],light(skin,.15),.021*h,smooth=False,fixed=True)
    for i in range(7,len(l)-3,4):
        a,b=l[i],r[i];m=lerp2(a,b,.52)
        following=path[min(i+2,len(path)-1)]
        dx,dy=following[0]-path[i][0],following[1]-path[i][1]
        pt.line([lerp2(a,b,.13),(m[0]+.24*dx,m[1]+.24*dy),lerp2(a,b,.86)],shade(skin,.24),.011*h)
    # Terminal pad and nostrils: projected in the end-face plane.
    a,b=path[-2:]; dx,dy=b[0]-a[0],b[1]-a[1];n=math.hypot(dx,dy) or 1.
    ux,uy=dx/n,dy/n; vx,vy=-uy,ux
    def q(u,v):return (b[0]+h*(u*vx+v*ux),b[1]+h*(u*vy+v*uy))
    pt.region([[q(.063*math.cos(t),.030*math.sin(t)) for t in (math.tau*j/20 for j in range(20))]],light(skin,.10),outline=FINE*.65)
    for u in (-.025,.025):
        pt.dot(q(u,.004),.012*h,shade(skin,.61))


def head_parts(ctx):
    fig=ctx.fig;h=fig.hh;skin=ctx.skin;parts=[]
    for sign,side in ((-1.,'right'),(1.,'left')):
        # Hinge is behind the eye. A far pinna sits behind the skull; a
        # near pinna covers its rear cheek but not the orbital paint.
        z=51.0 if ctx.view.depth((sign,0.,-.15))>.45 else 48.7
        pt=_ear(ctx,sign)
        parts.append(Part(f'elephant_ear_{side}','head',z,pt.els,'Elephant pinna'))
    pt=ctx.new();hd=fig.head
    shaded_region(ctx,pt,hd,hd.top,hd.bottom,skin,shade_frac=.18,shade_cap=.12*h,lit=True)
    # Brow/cheek folds and a domed brow. Lines are on the skin surface.
    for sign in (-1.,1.):
        for path in (((28,.27),(43,.252),(66,.30)),((36,.56),(52,.59),(77,.54)),
                     ((37,.63),(51,.66),(68,.62)),((58,.73),(75,.77),(88,.72))):
            for run in surface_line(ctx,hd,[(sign*a,fig.fy(f)) for a,f in path],out=.05,thresh=.15):
                pt.line(run,shade(skin,.24),.013*h)
    parts.append(Part('head','head',50.,pt.els,'Elephant skull and cheek'))
    if ctx.view.c>-.94:
        for sign,side in ((-1.,'right'),(1.,'left')):
            z=(28. if ctx.view.c<-.15 else
               55.15 if ctx.view.depth((sign,0.,.1))>=-.05 else 49.2)
            pt=_tusk(ctx,sign)
            parts.append(Part(f'elephant_tusk_{side}','head',z,pt.els,'Ivory tusk'))
    return parts
