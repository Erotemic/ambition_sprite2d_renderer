"""Composable subterranean rock and root geometry in square panel space.

All silhouettes are opaque rock or transparent openings. Water and its
banks share a plane. Mineral deposits are attached to host rock, not
floating crystals. None of these painters defines playable terrain.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np

from ._scenery_canvas import SceneryCanvas
from .artkit import RGB, mix, scale
from .cave_geology import _curve


@dataclass(frozen=True)
class CavernStyle:
    rock: RGB
    light: RGB
    shadow: RGB
    wall: RGB
    strata: RGB


@dataclass(frozen=True)
class RootStyle:
    bark: RGB
    light: RGB
    shadow: RGB


@dataclass(frozen=True)
class MineralStyle:
    seam: RGB
    crystal: RGB
    shadow: RGB
    light: RGB


@dataclass(frozen=True)
class RiverStyle:
    deep: RGB
    shallow: RGB
    ripple: RGB


def profile(level, amplitude, phase, *, roughness=.35):
    """A closed horizontal profile with flat tangents at the tile edges."""
    x = np.linspace(0., 1., 321)
    e = np.clip((np.minimum(x, 1-x)-.028)/.065, 0., 1.)
    e = e*e*(3-2*e)
    y = level + amplitude*e*(.66*np.sin(math.tau*2*x+phase)
        + .25*np.sin(math.tau*3*x-phase)
        + roughness*.24*np.sin(math.tau*9*x+phase))
    return list(zip(x,y))


def sample(edge, x):
    return float(np.interp(x, [p[0] for p in edge], [p[1] for p in edge]))


def strip(c, edge, outer, style, *, bands=(.010,.034,.078,.14)):
    """Draw one continuous bed, with attached lips and deeper layers."""
    sign = -1 if outer == 0 else 1
    c.poly([*edge,(1.,outer),(0.,outer)],style.shadow)
    for i,(a,b) in enumerate(zip((0.,*bands[:-1]),bands)):
        top=[(x,y+sign*a) for x,y in edge]
        bottom=[(x,y+sign*b) for x,y in edge]
        col=mix(style.rock,style.shadow,min(.83,i*.21))
        if i==0:
            col=mix(col,style.light,.36)
        c.poly(top+bottom[::-1],col)
        if i>0:
            c.line(top,mix(col,style.light,.19),.0018)
    return edge


def fracture(c, rng, x, y, h, w, style, *, sign=1):
    """A chipped plane with attached lit edge and branching fracture."""
    points=[(x,y),(x+w*.56,y+sign*h*.17),(x+w*.16,y+sign*h*.54),
            (x+w*.7,y+sign*h),(x-w*.42,y+sign*h*.79),(x-w*.59,y+sign*h*.21)]
    c.poly(points,mix(style.rock,style.shadow,rng.uniform(.26,.57)))
    c.poly([points[0],points[1],points[2],points[5]],mix(style.rock,style.light,.17))
    c.line([points[0],points[5],points[4]],mix(style.shadow,style.rock,.25),.0015)
    c.line([points[2],points[3]],mix(style.light,style.rock,.30),.0012)


def weathered(art, layer, *, strength=.16):
    edge=np.sin(math.pi*art.u)**2
    mask=layer[...,3]*edge
    relief=art.noise('rock relief',cells=9,octaves=3,stretch=1.7)
    art.shade(layer,mask*(1-relief),strength)
    art.light(layer,mask*relief,(98,89,78),strength*.25)
    # Fine lithology, kept within the surface rather than a veil in the air.
    art.shade(layer,mask*art.noise('fine mineral grain',cells=44,octaves=2),.05)
    return layer


def wall(art, style, *, roof=.32, floor=.72, relief=.075, warm=False):
    """Opaque wall with deep shaded planes and material-specific strata."""
    layer=art.opaque(art.ramp([(0.,scale(style.shadow,.62)),(.29,style.shadow),
                              (.48,style.wall),(.62,mix(style.wall,style.light,.20)),
                              (.77,style.shadow),(1.,scale(style.shadow,.65))]))
    e=np.sin(math.pi*art.u)**2
    n=art.noise('cavern relief',cells=7,octaves=3,stretch=1.6)
    art.tint(layer,e*n,style.rock,.16)
    art.light(layer,art.spot(.52,.64,.34,2.1)*e,style.light,.12 if not warm else .19)
    c=SceneryCanvas(art);rng=art.rand('wall relief')
    # Far rock masses blend into the wall at top and bottom, not floating.
    for x,w,shift in ((.16,.097,.049),(.40,.038,-.035),(.67,.12,-.059),(.88,.044,.016)):
        y=roof-.035;z=floor+.037
        p=[(x-w,y),(x+w*.74,y),(x+w*.66,y+.07),(x+w*.31,y+.15),
           (x+shift+w*.59,z-.16),(x+shift+w*.34,z-.10),(x+shift+w*.9,z),
           (x+shift-w*.8,z),(x+shift-w*.63,z-.12),(x-w*.29,y+.21),(x-w*.69,y+.14)]
        c.poly(p,mix(style.wall,style.shadow,.31))
        c.poly(p[:7]+[(x+shift*.8,z),(x+.012,y+.15)],mix(style.wall,style.rock,.29))
        for t in (.23,.38,.54,.72,.82):
            yy=y+t*(z-y);xx=x+t*shift
            c.line([(xx-w*.39,yy-.01),(xx-w*.16,yy+.004),(xx+w*.12,yy-.006),(xx+w*.43,yy+.009)],mix(style.wall,style.shadow,.38),.0018)
        # Small offset fracture facets soften the silhouette of each mass.
        for t in (.24,.46,.69):
            yy=y+t*(z-y);xx=x+t*shift
            fracture(c,rng,xx,yy,rng.uniform(.035,.075),w*.34,style)
    for outer,level,phase in ((0,roof,1.7),(1,floor,3.9)):
        edge=strip(c,profile(level,relief,phase),outer,style)
        sign=-1 if outer==0 else 1
        for _ in range(34):
            x=rng.uniform(.075,.925);y=sample(edge,x)+sign*.012
            fracture(c,rng,x,y,rng.uniform(.025,.078),rng.uniform(.008,.035),style,sign=sign)
    return weathered(art,art.over(layer,c.layer()),strength=.21)


def solution_arches(art, style, *, spans=((.21,.13),(.52,.115),(.80,.12)),
                    roof=.32, floor=.69, amplitude=.058):
    """Scalloped dissolution windows cut through a continuous rock mass.

    Each span is a center and half-width; irregular openings retain real
    alpha, so the underlying wall or sky can be freely exchanged.
    """
    c=SceneryCanvas(art);rng=art.rand('solution openings')
    r=profile(roof,amplitude,2.4);f=profile(floor,amplitude*.46,4.1)
    c.poly(r+f[::-1],style.rock)
    # Openings have asymmetric shoulders, broad passage bases and scalloped
    # stone rims, rather than a repeating masonry arch pattern.
    for i,(x,w) in enumerate(spans):
        top=sample(r,x)+(.025,.084,.043)[i%3];bottom=sample(f,x)-(.012,.035,.057)[i%3]
        h=bottom-top
        outline=[(x-w*.78,bottom),(x-w*.89,bottom-h*.16),(x-w,bottom-h*.33),
                 (x-w*.78,top+h*.48),(x-w*.88,top+h*.32),(x-w*.57,top+h*.10),
                 (x-w*.19,top),(x+w*.12,top+h*.07),(x+w*.42,top+h*.032),
                 (x+w*.76,top+h*.24),(x+w*.86,top+h*.42),(x+w*.97,top+h*.58),
                 (x+w*.75,bottom-h*.06),(x+w*.32,bottom),(x-w*.27,bottom+h*.012)]
        # Make each local erosion profile distinct without changing material.
        outline=[(u+rng.uniform(-.045,.045)*w,v+rng.uniform(-.024,.024)*h) for u,v in outline]
        outline=_curve([*outline,outline[0]],5)
        cx,cy=x,(top+bottom)*.5
        def expand(k):return [(cx+(u-cx)*k,cy+(v-cy)*k) for u,v in outline]
        c.poly(expand(1.16),mix(style.rock,style.shadow,.28))
        c.poly(expand(1.07),mix(style.rock,style.light,.16))
        # Irregular rim facets, re-cut the opening afterward so nothing
        # projects into it. Thin bands remain part of the host stone.
        rim=expand(1.15)
        for k in range(7,len(rim)-6,8):
            a=rim[k];b=rim[k+4];q=outline[k+3]
            c.poly([a,b,q],mix(style.rock,style.light,rng.uniform(.05,.31)))
        c.poly(outline,(0,0,0,0))
        c.line(outline[8:20],mix(style.light,style.rock,.67),.0018)
    strip(c,r,0,style);strip(c,f,1,style)
    return weathered(art,c.layer(),strength=.20)


def root_branch(c, rng, points, width, style, *, branches=3):
    """A tapered curved root; side roots originate on its centerline."""
    path=_curve(points,8)
    left=[];right=[]
    for i,(x,y) in enumerate(path):
        a=path[max(0,i-1)];b=path[min(len(path)-1,i+1)]
        dx=b[0]-a[0];dy=b[1]-a[1];length=max(math.hypot(dx,dy),1e-6)
        rad=width*(1-i/(len(path)-1))**.83+.0006
        nx,ny=-dy/length,dx/length
        left.append((x+rad*nx,y+rad*ny));right.append((x-rad*nx,y-rad*ny))
    c.poly(left+right[::-1],style.shadow)
    inner=[(a[0]*.70+b[0]*.30,a[1]*.70+b[1]*.30) for a,b in zip(left,right)]
    c.poly(left+inner[::-1],style.bark)
    c.line(left[:-3],style.light,.0016)
    for j in range(branches):
        i=int((.21+.58*(j+1)/(branches+1))*(len(path)-1));x,y=path[i]
        sign=-1 if j%2==0 else 1;reach=rng.uniform(.018,.061)
        root_branch(c,rng,[(x,y),(x+sign*reach*.31,y+.022),
                           (x+sign*reach*.70,y+.049),(x+sign*reach,y+.067)],
                    width*.29,style,branches=0)


def rooted_ceiling(art, rock, roots, *, sites, level=.32, amplitude=.046):
    c=SceneryCanvas(art);rng=art.rand('root systems')
    edge=profile(level,amplitude,1.3)
    strip(c,edge,0,rock,bands=(.012,.045,.09,.16))
    for x,height,width,lean in sites:
        y=sample(edge,x)-.023
        pts=[(x,y),(x+lean*.13,y+height*.23),(x+lean*.58,y+height*.50),
             (x+lean*.41,y+height*.77),(x+lean,y+height)]
        root_branch(c,rng,pts,width,roots,branches=4 if height>.21 else 2)
        for i in range(3):
            dx=(i-1)*width*.62
            reach=height*rng.uniform(.26,.58)
            root_branch(c,rng,[(x+dx,y),(x+dx+lean*.20,y+reach*.34),
                               (x+dx+lean*.37+.008*(i-1),y+reach*.73),
                               (x+dx+lean*.26,y+reach)],width*.13,roots,branches=0)
        # Soil collar attaches the root to the ceiling mass.
        c.poly([(x-width*2,y-.018),(x+width*2,y-.014),(x+width*1.2,y+.018),
                (x-width*.9,y+.020)],mix(rock.rock,rock.shadow,.31))
        c.line([(x-width*1.6,y-.011),(x-width*.8,y+.009)],mix(rock.light,rock.rock,.48),.002)
    return weathered(art,c.layer(),strength=.14)


def river_channel(art, rock, water, *, shore=.535, amplitude=.027, ripples=95):
    """A broad distant water channel. Both banks and water stay together."""
    c=SceneryCanvas(art);rng=art.rand('subterranean current')
    rear=profile(shore,amplitude,2.7)
    # Uneven distant rock bank bordering the water; no opaque ceiling.
    bank=[(x,y-.024-.006*math.sin(math.tau*6*x)*math.sin(math.pi*x)**2) for x,y in rear]
    strip(c,bank,1,rock,bands=(.007,.023,.047,.08))
    c.poly(rear+[(1.,1.),(0.,1.)],water.deep)
    for a,b,t in ((0.,.014,.85),(.014,.038,.58),(.038,.076,.28)):
        c.poly([(x,y+a) for x,y in rear]+[(x,y+b) for x,y in rear[::-1]],mix(water.deep,water.shallow,t))
    c.line(rear,water.shallow,.0023)
    for _ in range(ripples):
        x=rng.uniform(.065,.935);y=sample(rear,x)+rng.uniform(.012,.15)
        w=rng.uniform(.006,.044);col=mix(water.deep,water.ripple,rng.uniform(.15,.64))
        c.line([(x-w,y),(x+w*.18,y-.0008),(x+w,y)],col,rng.uniform(.0008,.0022))
    return c.layer()


def riverbank(art, rock, *, level=.642, sites=8):
    """Near dry rubble on one ledge, without a second waterline."""
    c=SceneryCanvas(art);rng=art.rand('riverbank stones')
    edge=profile(level,.028,3.4);strip(c,edge,1,rock)
    for x in np.linspace(.09,.91,sites):
        y=sample(edge,x)+.006;w=rng.uniform(.025,.062);h=rng.uniform(.027,.067)
        shape=[(x-w,y+.011),(x-w*.72,y-h*.56),(x-w*.14,y-h),
               (x+w*.43,y-h*.74),(x+w,y-h*.10),(x+w*.65,y+.018)]
        c.poly(shape,rock.shadow);c.poly(shape[:5]+[(x+.01,y-.008)],rock.rock)
        c.poly(shape[1:4]+[(x+w*.13,y-h*.36)],mix(rock.light,rock.rock,.50))
        c.line(shape[1:4],mix(rock.light,rock.rock,.72),.0018)
    return weathered(art,c.layer(),strength=.12)


def lava_tube(art, style, *, roof=.35, floor=.665, ribs=4):
    """Cooled basalt tube with rope-like continuous flow contours."""
    c=SceneryCanvas(art);rng=art.rand('lava tube')
    for outer,base,phase in ((0,roof,.4),(1,floor,2.5)):
        sign=-1 if outer==0 else 1
        edge=profile(base,.069,phase,roughness=.09)
        strip(c,edge,outer,style,bands=(.013,.035,.072,.14))
        for i in range(ribs):
            off=.014+i*.015
            line=[(x,y+sign*(off+.005*math.sin(math.tau*4*x+i*.78)*math.sin(math.pi*x)**2)) for x,y in edge]
            c.line(line,mix(style.shadow,style.rock,.56),.0035)
            c.line([(x,y+sign*.003) for x,y in line],mix(style.light,style.rock,.41),.0018)
        for _ in range(25):
            x=rng.uniform(.07,.93);y=sample(edge,x)+sign*.046
            fracture(c,rng,x,y,rng.uniform(.02,.061),rng.uniform(.012,.033),style,sign=sign)
    return weathered(art,c.layer(),strength=.18)


def lava_shelves(art, style, *, level=.59, amplitude=.055):
    c=SceneryCanvas(art);rng=art.rand('solidified flows')
    edge=profile(level,amplitude,4.6,roughness=.19)
    strip(c,edge,1,style,bands=(.010,.04,.072,.15))
    # Lobate rope flow scars with small folds and radiating contraction cracks.
    for x in np.linspace(.12,.88,7):
        y=sample(edge,x)+.018;w=rng.uniform(.032,.070)
        for j in range(4):
            pts=[(x+w*math.cos(t),y+.014*j+.017*math.sin(t)) for t in np.linspace(0,math.pi,29)]
            c.line(pts,mix(style.rock,style.shadow,.48),.003)
            c.line([(a,b-.002) for a,b in pts],mix(style.rock,style.light,.34),.0018)
        fracture(c,rng,x,y+.051,.055,w*.43,style)
    return weathered(art,c.layer(),strength=.17)


def ore_vein(c, rng, points, width, style, *, branches=2):
    """An irregular mineral-filled fracture with attached faceted grains."""
    c.line(points,style.shadow,width*1.55)
    c.line(points,style.seam,width)
    c.line([(x-.0015,y) for x,y in points],style.light,width*.28)
    for a,b in zip(points[:-1],points[1:]):
        for _ in range(3):
            t=rng.uniform(.10,.90);x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
            r=rng.uniform(.20,.49)*width
            c.poly([(x-r,y),(x-r*.12,y-r),(x+r,y-r*.21),(x+r*.28,y+r)],style.crystal)
            c.poly([(x-r,y),(x-r*.12,y-r),(x+r*.28,y+r)],style.light)
    for i in range(min(branches,len(points)-2)):
        x,y=points[i+1];side=(-1)**i
        ore_vein(c,rng,[(x,y),(x+side*.021,y+.022),(x+side*.037,y+.046)],width*.42,style,branches=0)


def ledge_detail(c, rng, edge, rock, *, count=32):
    for _ in range(count):
        x=rng.uniform(.065,.935);y=sample(edge,x)+rng.uniform(.021,.21)
        w=rng.uniform(.006,.023);h=rng.uniform(.016,.054)
        fracture(c,rng,x,y,h,w,rock)
        c.line([(x-w*.61,y),(x-w*.91,y+h*.32),(x-w*.82,y+h*.61)],mix(rock.shadow,rock.rock,.46),.0011)


def mineral_ledge(art, rock, mineral, *, sites, level=.57):
    c=SceneryCanvas(art);rng=art.rand('mineral face')
    edge=profile(level,.088,2.8,roughness=.80)
    strip(c,edge,1,rock,bands=(.010,.047,.095,.19))
    ledge_detail(c,rng,edge,rock)
    for x,w in sites:
        y=sample(edge,x)+.020
        pts=[(x-w*.63,y+.004),(x-w*.31,y+.032),(x+w*.19,y+.047),
             (x+w*.11,y+.079),(x+w*.59,y+.113),(x+w*.72,y+.159)]
        ore_vein(c,rng,pts,w*.14,mineral,branches=2)
    return weathered(art,c.layer(),strength=.15)


def geode(c, rng, x, y, rx, ry, rock, mineral, *, crystals=19):
    """Exposed geode cross-section, with radial crystals inside host rock."""
    n=36
    radial=[1+rng.uniform(-.105,.105) for _ in range(n)]
    def ring(k):return [(x+rx*k*radial[i]*math.cos(t),y+ry*k*radial[i]*math.sin(t))
                        for i,t in enumerate(np.linspace(0,math.tau,n,endpoint=False))]
    for k,col in ((1.12,rock.shadow),(1.02,rock.strata),(.91,mineral.seam),
                  (.81,mineral.shadow),(.69,scale(mineral.shadow,.64))):
        c.poly(ring(k),col)
    for i in range(crystals):
        t=math.tau*(i+rng.uniform(-.25,.25))/crystals
        ux,uy=math.cos(t),math.sin(t);w=rng.uniform(.05,.12)
        root=(x+rx*.84*ux,y+ry*.84*uy)
        a=(root[0]-rx*w*uy,root[1]+ry*w*ux);b=(root[0]+rx*w*uy,root[1]-ry*w*ux)
        d=rng.uniform(.35,.67);tip=(x+rx*d*ux,y+ry*d*uy)
        mid=((root[0]+tip[0])*.5,(root[1]+tip[1])*.5)
        c.poly([a,b,tip],mineral.shadow)
        c.poly([a,mid,tip],mix(mineral.crystal,mineral.light,rng.uniform(.18,.55)))
        c.poly([mid,b,tip],mineral.crystal)
        c.line([a,tip],mineral.light,.0011)
    c.line(ring(1.02)[:n//2],mix(rock.light,mineral.seam,.36),.0016)


def geode_faces(art, rock, mineral, *, sites, level=.56):
    c=SceneryCanvas(art);rng=art.rand('geode deposits')
    edge=profile(level,.056,3.2,roughness=.7)
    strip(c,edge,1,rock,bands=(.011,.05,.10,.22))
    ledge_detail(c,rng,edge,rock,count=26)
    for x,rx,ry in sites:
        y=max(sample(edge,x)+ry*1.26,.53)
        geode(c,rng,x,y,rx,ry,rock,mineral,crystals=rng.randint(13,22))
    return weathered(art,c.layer(),strength=.13)


def flowstone_banks(art, style, *, groups, level=.635):
    """Low rounded calcite flowstone mounds and terraced drip lips."""
    c=SceneryCanvas(art);rng=art.rand('flowstone bank')
    edge=profile(level,.018,1.3)
    strip(c,edge,1,style)
    for x,w,h in groups:
        foot=sample(edge,x)+.026;top=foot-h
        outline=_curve([(x-w,foot),(x-w*.75,foot-h*.25),(x-w*.42,top+h*.17),
                        (x-w*.12,top),(x+w*.28,top+h*.12),(x+w*.62,foot-h*.30),
                        (x+w,foot)],8)
        c.poly(outline+[(x+w,foot+.062),(x-w,foot+.062)],style.rock)
        # Uneven mineral deposition lines follow the actual exposed rock.
        # Different levels have different widths, rather than a regular grid.
        for t in (.19,.32,.48,.56,.76,.89):
            yy=top+h*t
            exposed=[a for a,b in outline if b<yy-.003]
            if len(exposed)<3:
                continue
            left,right=min(exposed),max(exposed)
            width=right-left
            pts=[(a,yy+.006*math.sin(math.pi*(a-left)/width)
                  +.002*math.sin(math.tau*(a-left)/width*2+t*5))
                 for a in np.linspace(left+width*.04,right-width*.04,33)]
            low=[(a,b+.004+h*.025*t) for a,b in pts]
            c.poly(pts+low[::-1],mix(style.rock,style.shadow,.22))
            c.line(pts,mix(style.rock,style.light,.43),.0017)
        for t in (.19,.38,.69,.79):
            a=outline[int((len(outline)-1)*t)]
            dx=(a[0]-x)*rng.uniform(.04,.18)
            end=a[1]+(foot-a[1])*rng.uniform(.45,.93)
            c.poly([a,(a[0]+.006,a[1]+.014),(a[0]+dx+.004,end),
                    (a[0]+dx,end+.006),(a[0]+dx-.004,end-.014)],mix(style.rock,style.light,.25))
    return weathered(art,c.layer(),strength=.18)
