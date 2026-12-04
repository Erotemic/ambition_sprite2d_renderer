"""Cuttable botanical art in the existing prop frames, in world units.

One layer per blade, stalk or frond, including the otherwise occluded parts.
The rooted ends are explicit, and no cut height is baked into the art.
"""
from __future__ import annotations

from functools import partial
import math

import numpy as np

from ._severable_art import ArtLayer
from ._town_kit import scale


def stroke(c, pts, width, color, alpha=1.):
    c.put(c.mask(lambda p: p.line(pts,width)), color, alpha)


def poly(c, pts, color):
    c.put(c.mask(lambda p: p.poly(pts)), color)


def curve(root, bend, tip, n=24):
    return tuple(((1-t)**2*root[0]+2*t*(1-t)*bend[0]+t*t*tip[0],
                  (1-t)**2*root[1]+2*t*(1-t)*bend[1]+t*t*tip[1])
                 for t in np.linspace(0.,1.,n))


def blade_outline(pts, width):
    """A tapered ribbon normal to its curved midrib, not a straight wedge."""
    left, right = [], []
    for i, (x,y) in enumerate(pts):
        a,b=pts[max(i-1,0)],pts[min(i+1,len(pts)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]
        norm=math.hypot(dx,dy) or 1.
        t=i/(len(pts)-1)
        r=width*.5*(1-t)**.68*(.80+.42*math.sin(math.pi*t))
        nx,ny=-dy/norm,dx/norm
        left.append((x+nx*r,y+ny*r)); right.append((x-nx*r,y-ny*r))
    # Horizontal root fits the established ground line exactly.
    left[0]=(pts[0][0]+width*.4,pts[0][1])
    right[0]=(pts[0][0]-width*.4,pts[0][1])
    return left,right


def paint_blade(c, pts, width, color):
    left,right=blade_outline(pts,width)
    mask=c.mask(lambda p:p.poly(left+right[::-1]))
    c.put(mask,color)
    # A darker folded face, lit central rib, and softer color at the base.
    fold=[((x+q[0])*.5,(y+q[1])*.5) for (x,y),q in zip(pts,right)]
    c.put(mask*c.mask(lambda p:p.poly(left+fold[::-1])),scale(color,.78))
    c.put(mask*c.mask(lambda p:p.line(pts[2:-3],max(.36,width*.11))),scale(color,1.26),.85)
    c.put(mask*np.clip((c.y-pts[0][1]+6)/6,0,1),scale(color,.69),.54)


def blade(name,root,bend,tip,width,color):
    pts=curve(root,bend,tip)
    return ArtLayer(name,partial(paint_blade,pts=pts,width=width,color=color),
                    (('root',root),('tip',tip)))


def paint_seed_stalk(c,pts,width,stem,grain,kind):
    stroke(c,pts,width,scale(stem,.70))
    stroke(c,[(x-.20,y) for x,y in pts],max(.35,width*.43),scale(stem,1.24))
    # The seed head remains connected to the same stem. Pair seed kernels
    # along the terminal axis; fine awns are restrained at gameplay scale.
    tx,ty=pts[-1]; ax,ay=pts[-3]
    dx,dy=tx-ax,ty-ay; d=math.hypot(dx,dy) or 1.
    ux,uy=dx/d,dy/d; nx,ny=-uy,ux
    if kind=='sedge':
        seeds=((0.,0.,1.7,3.8),)
    else:
        length=10. if kind=='wheat' else 7.5
        seeds=tuple((s,side,1.85 if kind=='wheat' else 1.18,2.9 if kind=='wheat' else 2.1)
                    for s in np.linspace(1.4,length,4) for side in (-1.,1.))
    for s,side,r,l in seeds:
        cx,cy=tx-ux*s+nx*side*r*.68,ty-uy*s+ny*side*r*.68
        outline=[(cx-ux*l,cy-uy*l),(cx+nx*r-ux*l*.2,cy+ny*r-uy*l*.2),
                 (cx+ux*l,cy+uy*l),(cx-nx*r-ux*l*.1,cy-ny*r-uy*l*.1)]
        poly(c,outline,scale(grain,.78))
        poly(c,[(cx-ux*l*.72,cy-uy*l*.72),(cx+nx*r*.65,cy+ny*r*.65),
                (cx+ux*l*.88,cy+uy*l*.88),(cx,cy)],grain)
        if kind=='wheat':
            stroke(c,[(cx+ux*l*.6,cy+uy*l*.6),(cx+ux*(l+2.4)+nx*side*.65,cy+uy*(l+2.4)+ny*side*.65)],.38,scale(grain,1.13))
    if kind=='wheat':
        # Attached flag leaf, not an independent clipping.
        r=pts[len(pts)//3]; side=-1 if pts[0][0] > 35 else 1
        leaf=curve(r,(r[0]+side*5,r[1]-3),(r[0]+side*8,r[1]-9),15)
        paint_blade(c,leaf,2.,scale(stem,1.22))


def stalk(name,root,bend,tip,width,stem,grain,kind):
    pts=curve(root,bend,tip)
    return ArtLayer(name,partial(paint_seed_stalk,pts=pts,width=width,stem=stem,grain=grain,kind=kind),
                    (('root',root),('tip',tip)))


def wild_parts(_):
    blades=((13,2,20,3.7,(105,138,67)),(15,5,14,3.2,(139,162,71)),
            (19,12,7,3.4,(88,122,58)),(21,18,3,3.0,(155,179,89)),
            (23,30,8,3.6,(113,147,66)),(25,37,11,3.7,(154,173,79)),
            (27,42,20,3.8,(101,131,63)),(20,36,22,3.3,(93,125,57)),
            (18,10,23,3.0,(171,181,92)))
    return tuple(blade(f'blade_{i}',(r,38),(r+(t-r)*.20,y+10),(t,y),w,col)
                 for i,(r,t,y,w,col) in enumerate(blades))


def rye_parts(_):
    parts=[]
    for i,(r,top,lean) in enumerate(((14,20,-9),(20,12,-4),(24,5,2),(30,12,8),(34,22,10),(26,28,-9))):
        parts.append(stalk(f'seed_stalk_{i}',(r,54),(r-1,top+14),(r+lean,top+1),1.65,
                           (88+i*7,112+i*6,51+i*2),(193,153+i*4,73),'rye'))
    for i,(x,tip,y) in enumerate(((13,5,34),(18,8,31),(28,45,30),(32,46,35))):
        parts.append(blade(f'blade_{i}',(x,54),(x+(tip-x)*.3,y+6),(tip,y),3.5,(111+i*5,137+i*4,53)))
    return tuple(parts)


def sedge_parts(_):
    parts=[]
    for i,tip in enumerate((2,4,7,11,16,23,29,35,42,49,53)):
        x=19+i*1.5; y=3+abs(27-tip)*.55
        parts.append(blade(f'leaf_{i}',(x,30),(x+(tip-x)*.32,y-4),(tip,y),3.4,
                           (83+i*6,113+i*4,88+i*2)))
    for i,x in enumerate((22,27,32)):
        parts.append(stalk(f'seed_stalk_{i}',(26+i-1,30),(26,16),(x,5),1.1,
                           (113,109,67),(163,123,73),'sedge'))
    return tuple(parts)


def wheat_parts(_):
    return tuple(stalk(f'wheat_{i}',(x,46),(x-1,28),(x+lean,8+(i*2%3)*5),1.65,
                       (128,108,56),(227,175,88),'wheat')
                 for i,(x,lean) in enumerate(((6,1.5),(17,-1.5),(29,2.5),(41,-1.5))))


def fern_geometry(c,x,ground,size,tag):
    """The shared primeval fern construction, one record per rachis.

    Keep the geometry used by the existing room painter; isolated fronds
    can also be painted individually without regenerating random geometry.
    """
    rng=c.rand('fern',tag)
    for i in range(7):
        a=math.radians(-157+i*22+rng.uniform(-4,4))
        length=size*rng.uniform(.76,.98)
        dx,dy=length*math.cos(a),length*math.sin(a)*.78
        pts=[(x+dx*t**1.16,ground+dy*t-size*.19*math.sin(math.pi*t)) for t in np.linspace(0,1,25)]
        dark,light,veins=[],[],[]
        for j in range(4,24,2):
            t=j/24; px,py=pts[j]
            vx,vy=pts[j+1][0]-pts[j-1][0],pts[j+1][1]-pts[j-1][1]
            norm=math.hypot(vx,vy) or 1.; tx,ty=vx/norm,vy/norm; nx,ny=-ty,tx
            reach=size*.115*math.sin(math.pi*t)**.65+size*.012
            for side in (-1,1):
                tip=(px+nx*side*reach+tx*reach*.5,py+ny*side*reach+ty*reach*.5)
                leaf=[(px-tx*reach*.12,py-ty*reach*.12),
                      (px+nx*side*reach*.6-tx*reach*.2,py+ny*side*reach*.6-ty*reach*.2),tip,
                      (px+nx*side*reach*.5+tx*reach*.5,py+ny*side*reach*.5+ty*reach*.5),
                      (px+tx*reach*.35,py+ty*reach*.35)]
                (light if (side<0)==(i%2==0) else dark).append(leaf)
                veins.append([(px,py),tip])
        yield pts,dark,light,veins


def paint_fern(c,fronds,size):
    # Batch masks for the room-sized primeval painter, rather than repeatedly
    # allocating room-sized arrays for each individual frond.
    stems=[f[0] for f in fronds]; dark=[p for f in fronds for p in f[1]]
    light=[p for f in fronds for p in f[2]]; veins=[p for f in fronds for p in f[3]]
    c.put(c.mask(lambda p:[p.line(st,max(.9,size*.022)) for st in stems]),(54,79,37))
    c.put(c.mask(lambda p:[p.poly(leaf) for leaf in dark]),(53,112,52))
    c.put(c.mask(lambda p:[p.poly(leaf) for leaf in light]),(100,153,62))
    c.put(c.mask(lambda p:[p.line(st,max(.5,size*.010)) for st in stems]),(147,177,85))
    c.put(c.mask(lambda p:[p.line(v,max(.32,size*.005)) for v in veins]),(164,185,96),.32)


def fern_clump_parts(c):
    parts=[]
    for plant,(x,size) in enumerate(((58,60),(113,91),(172,59))):
        fronds=tuple(fern_geometry(c,x,120,size,('clump',x)))
        for i,f in enumerate(fronds):
            parts.append(ArtLayer(f'fern_{plant}_frond_{i}',partial(paint_fern,fronds=(f,),size=size),
                                  (('root',(x,120)),('tip',tuple(f[0][-1])))))
    return tuple(parts)
