"""Soil, living turf and timber for the Hobford country and its woods.

All coordinates use the terrain painter's world-unit grid. The material
changes neither collision nor the repeating strip/edge contracts.
"""
from __future__ import annotations

import math

import numpy as np

from .skins import (
    CAP_SURFACE, UNDER_EDGE,
    Skin, Tile, _box, _dot, _line, _mix, _poly,
)


def _stone(tile: Tile, skin: Skin, x: float, y: float, w: float, h: float, angle: float) -> None:
    """A partly buried angular flint, with a split face rather than an outline."""
    ca, sa = math.cos(angle), math.sin(angle)

    def point(u, v):
        return x + u*w*ca-v*h*sa, y + u*w*sa+v*h*ca

    pts = [point(u,v) for u,v in ((-.50,-.06),(-.32,-.43),(.12,-.5),(.45,-.21),(.51,.25),(.16,.48),(-.31,.39))]
    colour = _mix(skin.base, (157, 151, 126), tile.rng.uniform(.25,.54))
    tile.put(tile.mask(lambda p,dx,dy: _poly(p,dx,dy,[(a,b+.32) for a,b in pts])),skin.dark,.5)
    tile.put(tile.mask(lambda p,dx,dy: _poly(p,dx,dy,pts)),colour)
    ridge = point(.06,-.04)
    tile.put(tile.mask(lambda p,dx,dy: _poly(p,dx,dy,[pts[0],pts[1],pts[2],pts[3],ridge])),skin.light,.34)
    tile.put(tile.mask(lambda p,dx,dy: _poly(p,dx,dy,[ridge,pts[3],pts[4],pts[5],pts[6]])),skin.dark,.25)
    tile.put(tile.mask(lambda p,dx,dy: _line(p,dx,dy,[pts[1],pts[2],ridge],.24)),skin.light,.36)


def _roots(tile: Tile, skin: Skin, roots: list[tuple[list[tuple[float,float]],float]], opacity: float) -> None:
    """Root paths taper at their tips. Branches share a point on the parent."""
    wood = _mix(skin.light,(132,102,65),.32)
    for pts,width in roots:
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            f=1-i/(len(pts)-1)
            w=max(.16,width*f)
            tile.put(tile.mask(lambda p,dx,dy: _line(p,dx,dy,[a,b],w+.26)),skin.dark,opacity*.72)
            tile.put(tile.mask(lambda p,dx,dy: _line(p,dx,dy,[a,b],w)),wood,opacity)


def fill(tile: Tile, skin: Skin):
    woods = skin.key == 'hobford_woods'
    soil = _mix(skin.base, skin.dark,.11)
    tile.put(np.ones_like(tile.alpha),soil)
    # Broad, shallow lenses of clay and compacted loam, with no horizontal
    # edge at the tile boundary. Small inclusions are embedded in this field.
    x,y=tile.x,tile.y
    phase = y/64*math.tau*3 + .58*np.sin(x/64*math.tau*2) + .29*np.cos(x/64*math.tau)
    seams = np.maximum(0,np.cos(phase))**5
    patches=tile.noise(4,3,3)
    tile.put(seams*patches,skin.dark,.24)
    tile.put(np.clip((patches-.47)*1.8,0,1),skin.light,.24)
    for _ in range(20 if woods else 25):
        cx,cy=tile.rng.uniform(0,64),tile.rng.uniform(0,64)
        w=tile.rng.uniform(1.1,4.7)
        _stone(tile,skin,cx,cy,w,w*tile.rng.uniform(.38,.72),tile.rng.uniform(-.7,.7))
    roots=[]
    for _ in range(6 if woods else 3):
        cx,cy=tile.rng.uniform(0,64),tile.rng.uniform(0,64)
        sign=tile.rng.choice((-1,1)); pts=[(cx,cy)]
        for _ in range(5):
            cx+=sign*tile.rng.uniform(1.7,4.0);cy+=tile.rng.uniform(.6,3.2);pts.append((cx,cy))
        roots.append((pts,tile.rng.uniform(.65,1.25)))
        q=pts[2]; roots.append(([q,(q[0]+sign*2,q[1]+3),(q[0]+sign*3,q[1]+6)],.48))
    _roots(tile,skin,roots,.39 if woods else .27)
    # Fine aggregate stays lower contrast than the surface grass.
    bits=[(tile.rng.uniform(0,64),tile.rng.uniform(0,64),tile.rng.uniform(.18,.44)) for _ in range(115)]
    tile.put(tile.mask(lambda p,dx,dy: [_dot(p,dx,dy,x,y,r,ry=r*.55) for x,y,r in bits]),skin.dark,.27)
    tile.tone((tile.noise(10,10,3)-.5)*.22)
    return tile.publish()


def cap(tile: Tile, skin: Skin):
    woods=skin.key=='hobford_woods'; s=CAP_SURFACE; y=tile.y; x=tile.x
    # Continuous surface for play; the sod underside is broken and rooted.
    low=s+3.9+(tile.profile(9,3)[None,:]-.5)*3.6
    top=s-.7+(tile.profile(13,2)[None,:]-.5)*.65
    turf=np.clip((low-y)*4+.5,0,1)*np.clip((y-top)*4+.5,0,1)
    earth_edge=np.clip((low+3.0-y)*1.1,0,1)*(y>=s)
    tile.put(earth_edge,_mix(skin.base,skin.dark,.22),.92)
    roots=[]
    for _ in range(12 if woods else 8):
        cx=tile.rng.uniform(0,64); yy=s+2.4
        a=tile.rng.uniform(-1.9,1.9); h=tile.rng.uniform(3.0,5.7)
        q=(cx+a*.55,yy+h*.52)
        roots.append(([(cx,yy),q,(cx+a,yy+h)],.57))
        if woods: roots.append(([q,(q[0]-a*.7,yy+h*.8),(q[0]-a,yy+h+1)],.32))
    _roots(tile,skin,roots,.68)
    grass=skin.cap_colour
    tile.put(turf,_mix(grass,skin.dark,.25))
    tile.put(turf*np.clip((s+1.85-y)/2.8,0,1),grass,.94)
    moss=tile.noise(11,3,2)
    tile.put(turf*np.clip((moss-.44)*2.0,0,1),_mix(grass,(192,202,110),.38 if woods else .27),.54)
    # Clusters of curved leaves and blades, instead of uniformly spaced spikes.
    shades=(_mix(grass,skin.dark,.22),grass,_mix(grass,(213,224,133),.38))
    blades=[[],[],[]]
    for _ in range(17 if woods else 20):
        cx=tile.rng.uniform(0,64)
        for k in range(tile.rng.randrange(3,7)):
            a=cx+tile.rng.uniform(-1.5,1.5); h=tile.rng.uniform(1.0,3.3 if not woods else 2.3)
            d=tile.rng.uniform(-1.8,1.8); w=tile.rng.uniform(.2,.48)
            blades[k%3].append([(a-w,s+.75),(a+w,s+.75),(a+d*.58+w*.45,s-h*.48),(a+d,s-h),(a+d*.53-w*.35,s-h*.4)])
    for colour,pts in zip(shades,blades):
        tile.put(tile.mask(lambda p,dx,dy: [_poly(p,dx,dy,a) for a in pts]),colour)
    # Low-growing details remain subtle and do not resemble pickups.
    for cx in (7.4,39.1,54.6):
        if woods:
            leaf_pts=[(cx-1.7,s+.1),(cx-.55,s-1.2),(cx+1.5,s-.5),(cx+.4,s+.7)]
            tile.put(tile.mask(lambda p,dx,dy: _poly(p,dx,dy,leaf_pts)),(127,102,58),.86)
            tile.put(tile.mask(lambda p,dx,dy: _line(p,dx,dy,[leaf_pts[0],leaf_pts[2]],.19)),(183,145,78),.72)
        else:
            yy=s-1.7
            tile.put(tile.mask(lambda p,dx,dy: _line(p,dx,dy,[(cx-.3,s+.6),(cx,yy)],.32)),_mix(grass,skin.dark,.3))
            tile.put(tile.mask(lambda p,dx,dy: [_dot(p,dx,dy,cx+math.cos(a)*.48,yy+math.sin(a)*.48,.35) for a in np.arange(5)*math.tau/5]),(225,220,176),.85)
            tile.put(tile.mask(lambda p,dx,dy: _dot(p,dx,dy,cx,yy,.32)),(211,173,76))
    return tile.publish()


def under(tile: Tile, skin: Skin):
    y=tile.y; e=UNDER_EDGE
    tile.put(np.clip(y/e,0,1)*(y<e),skin.dark,.43)
    lip=e+1.25+(tile.profile(12,3)[None,:]-.5)*2.0
    mask=np.clip((lip-y)*3+.5,0,1)*(y>=e-.6)
    tile.put(mask,_mix(skin.base,skin.dark,.38))
    tile.put(mask*(y>=e+.4),skin.dark,.27)
    roots=[]
    for _ in range(12 if skin.key=='hobford_woods' else 7):
        x=tile.rng.uniform(0,64); length=tile.rng.uniform(3,9)
        d=tile.rng.uniform(-3,3); p=(x+d*.45,e+length*.48)
        roots.append(([(x,e-.7),p,(x+d*.8,e+length*.8),(x+d,e+length)],tile.rng.uniform(.6,1.45)))
        roots.append(([p,(p[0]-1.3,e+length*.72),(p[0]-2.2,e+length*.85)],.42))
    _roots(tile,skin,roots,.88)
    return tile.publish()


def oneway(tile: Tile, skin: Skin):
    y=tile.y
    wood=_mix((137,98,62),skin.base,.35); light=_mix(wood,(230,190,131),.58); dark=_mix(wood,(33,23,16),.67)
    # The beam supports the plank fascia. Open air under it stays transparent.
    tile.put(((y>=3.7)&(y<8.1)).astype(np.float32),dark)
    tile.put(((y>=4.3)&(y<7.0)).astype(np.float32),wood,.7)
    tile.put((y<4.7).astype(np.float32),dark)
    x=-5.0
    for w in (18.,12.,20.,14.):
        body=tile.mask(lambda p,dx,dy: _poly(p,dx,dy,[(x+.28,0),(x+w-.25,0),(x+w-.22,3.9),(x+w-.8,4.45),(x+.53,4.45),(x+.25,3.7)]))
        tone=_mix(wood,light,tile.rng.uniform(.08,.26))
        tile.put(body,tone)
        tile.put(body*(y<.75),light,.85)
        tile.put(body*(y>3.6),dark,.52)
        grain=[]
        for k in range(4):
            start=x+tile.rng.uniform(.7,w*.33); yy=tile.rng.uniform(1.3,3.5)
            grain.append([(start,yy),(start+w*.28,yy-.28),(min(x+w-.6,start+w*.55),yy+.2)])
        tile.put(body*tile.mask(lambda p,dx,dy: [_line(p,dx,dy,a,.19) for a in grain]),dark,.5)
        tile.put(body*tile.mask(lambda p,dx,dy: [_dot(p,dx,dy,q,2.0,.4) for q in (x+1.6,x+w-1.6)]),(54,52,47),.9)
        x+=w
    # A seamless top contact line, irrespective of the plank joins.
    tile.put((y<.44).astype(np.float32),light,.95)
    for x in (10.,42.):
        brace=[(x-3,7.0),(x+3,7.0),(x+1.65,12.0),(x-.1,12.0)]
        tile.put(tile.mask(lambda p,dx,dy: _poly(p,dx,dy,brace)),dark)
        tile.put(tile.mask(lambda p,dx,dy: _poly(p,dx,dy,[(x-2.4,7.2),(x+1.6,7.2),(x+.4,11.4),(x-.1,11.4)])),wood)
        tile.put(tile.mask(lambda p,dx,dy: _dot(p,dx,dy,x,8.4,.5)),(51,49,43))
    return tile.publish()
