"""Hobford joinery and the old Barrow doors, sharing the door motion contract."""
from __future__ import annotations

import math

import numpy as np

from .skins import Tile, _box, _dot, _line, _mix, _poly


def paint(tile: Tile, c: dict, *, barrow: bool = False) -> np.ndarray:
    # Use the same opening silhouette and left hinge as the old plank door.
    from .doors import F, H, STEP, W, _frame

    leaf=_frame(tile,c,arch=10.0)
    x,y=tile.x,tile.y
    fixed=tile.alpha*(1-leaf)*(y<H-STEP)
    stone=c['frame']; dark=c['dark']; bright=c['frame_light']
    # Cut jamb stones, a dressed inner reveal and wedge-shaped arch joints.
    for side in (0.,W-F):
        for y0,y1 in ((14,33),(33,55),(55,76),(76,96),(96,117)):
            tone=_mix(stone,bright,tile.rng.uniform(.03,.17))
            tile.put(fixed*tile.mask(lambda p,dx,dy: _box(p,dx,dy,side+.55,y0+.4,side+F-.5,y1-.4)),tone)
            tile.put(fixed*tile.mask(lambda p,dx,dy: _box(p,dx,dy,side+.6,y0+.4,side+F-.6,y0+1.2)),bright,.65)
            tile.put(fixed*tile.mask(lambda p,dx,dy: _box(p,dx,dy,side+.55,y1-1.0,side+F-.5,y1-.3)),dark,.58)
    for a in np.linspace(math.pi,2*math.pi,9):
        p0=(W*.5+math.cos(a)*W*.5,10+math.sin(a)*10)
        p1=(W*.5+math.cos(a)*(W*.5-F),15+math.sin(a)*10)
        tile.put(fixed*tile.mask(lambda p,dx,dy: _line(p,dx,dy,[p0,p1],.48)),dark,.84)
        tile.put(fixed*tile.mask(lambda p,dx,dy: _line(p,dx,dy,[(p0[0]+.6,p0[1]),(p1[0]+.6,p1[1])],.29)),bright,.58)
    tile.put(fixed*np.clip((tile.noise(9,12,3)-.54)*2.0,0,1),bright,.25)
    tile.put(fixed*((x>W-1.5)|(y>H-STEP-1.3)),dark,.24)
    # The worn threshold, fixed in every animation frame.
    tread=(y>=H-STEP)&(y<H)
    tile.put(tread,_mix(c['accent'],stone,.42))
    tile.put(tread*(y<H-STEP+.9),_mix(bright,c['accent'],.26))
    tile.put(tread*(y>H-1.1),dark,.6)
    tile.put(tread*tile.mask(lambda p,dx,dy: [_line(p,dx,dy,[(u,H-STEP+.6),(u+.6,H-.4)],.5) for u in (15.,39.,54.)]),dark,.45)
    # Six differently sized vertical boards, with long grain and knots.
    widths=(9.,8.,10.,7.5,9.5,9.)
    u=F
    wood=c['leaf']; hi=c['leaf_light']
    for w in widths:
        body=leaf*((x>=u)&(x<u+w))
        tint=tile.rng.uniform(-.16,.14)
        tone=_mix(wood,hi if tint>=0 else dark,abs(tint)*1.7)
        tile.put(body,tone)
        tile.put(body*(x<u+.7),hi,.40)
        tile.put(body*(x>u+w-.72),dark,.85)
        grains=[]
        for _ in range(6):
            xx=u+tile.rng.uniform(.9,w-.9); yy=tile.rng.uniform(8,108); ll=tile.rng.uniform(7,28)
            grains.append([(xx,yy),(xx+.55,yy+ll*.42),(xx-.35,yy+ll*.75),(xx+.25,yy+ll)])
        tile.put(body*tile.mask(lambda p,dx,dy: [_line(p,dx,dy,a,.30) for a in grains]),dark,.28)
        cx=u+w*.55; cy=tile.rng.uniform(52,104)
        knot=tile.mask(lambda p,dx,dy: (_dot(p,dx,dy,cx,cy,1.15,ry=3.3),_dot(p,dx,dy,cx,cy,.62,value=0,ry=2.0)))
        tile.put(body*knot,dark,.45)
        tile.put(body*tile.mask(lambda p,dx,dy: _dot(p,dx,dy,cx,cy,.45,ry=1.35)),dark,.52)
        u+=w
    tile.put(leaf*(1.0-np.clip((y-7)/21,0,1)),dark,.34)
    tile.tone((tile.noise(7,4,3)-.5)*.16*leaf)
    metal=(72,69,63) if not barrow else (103,84,52)
    metal_dark=(32,31,28); metal_light=(161,155,130) if not barrow else (180,146,81)
    # Straps are attached to the leaf, rather than painted over the jamb;
    # their pivot is the existing hinge at F. A tapered end holds each rivet.
    for yy in (31.,94.):
        end=W-F-4.
        outline=[(F,yy-2.4),(end-5,yy-2.4),(end,yy),(end-5,yy+2.4),(F,yy+2.4)]
        band=leaf*tile.mask(lambda p,dx,dy: _poly(p,dx,dy,outline))
        tile.put(band,metal_dark)
        tile.put(band*(y>=yy-1.8)*(y<yy+1.5),metal)
        tile.put(band*(y<yy-1.1),metal_light,.58)
        for xx in (F+2.5,17.5,33.5,end-3.5):
            tile.put(leaf*tile.mask(lambda p,dx,dy: _dot(p,dx,dy,xx,yy,.9)),metal_dark)
            tile.put(leaf*tile.mask(lambda p,dx,dy: _dot(p,dx,dy,xx-.17,yy-.19,.48)),metal_light,.84)
    # A recessed aperture in the leaf. The amber light remains an indicator
    # for a traversable door; the grille, not the jamb, moves with the leaf.
    cx=W*.5; cy=50.
    if barrow:
        shape=[(cx-10,cy+9),(cx-10,cy-3),(cx-6,cy-9),(cx,cy-12),(cx+6,cy-9),(cx+10,cy-3),(cx+10,cy+9)]
        aperture=leaf*tile.mask(lambda p,dx,dy: _poly(p,dx,dy,shape))
        tile.put(aperture,metal_dark)
        inner=[(cx+(xx-cx)*.72,cy+(yy-cy)*.76) for xx,yy in shape]
        view=leaf*tile.mask(lambda p,dx,dy: _poly(p,dx,dy,inner))
        tile.put(view,_mix(dark,c['glow'],.54))
        tile.put(view*np.clip(1-(y-(cy-8))/14,0,1),c['glow'],.72)
        bars=view*tile.mask(lambda p,dx,dy: [_box(p,dx,dy,cx+u-.65,cy-11,cx+u+.65,cy+10) for u in (-4.8,0.,4.8)])
        tile.put(bars,metal_dark)
        tile.put(view*tile.mask(lambda p,dx,dy: [_box(p,dx,dy,cx+u-.64,cy-11,cx+u-.26,cy+10) for u in (-4.8,0.,4.8)]),metal_light,.72)
        tile.put(aperture*(1-view)*tile.mask(lambda p,dx,dy: _line(p,dx,dy,shape+[shape[0]],.85)),metal_light,.7)
    else:
        outer=[(cx,cy-12),(cx+11,cy),(cx,cy+12),(cx-11,cy)]
        inner=[(cx,cy-8.5),(cx+7.6,cy),(cx,cy+8.5),(cx-7.6,cy)]
        m=leaf*tile.mask(lambda p,dx,dy: _poly(p,dx,dy,outer)); v=leaf*tile.mask(lambda p,dx,dy: _poly(p,dx,dy,inner))
        tile.put(m,metal_dark);tile.put(v,c['glow']);tile.put(v*(y>cy),dark,.26)
        tile.put(v*tile.mask(lambda p,dx,dy: (_line(p,dx,dy,[(cx,cy-9),(cx,cy+9)],.95),_line(p,dx,dy,[(cx-8,cy),(cx+8,cy)],.95))),metal_dark)
        tile.put(m*(1-v)*tile.mask(lambda p,dx,dy: _line(p,dx,dy,[outer[3],outer[0],outer[1]],.9)),metal_light,.85)
    # Recessed backplate and an open iron/brass pull ring.
    cx=W-F-7.5; cy=72.
    plate=[(cx-3,cy-6),(cx+3,cy-6),(cx+4,cy-3),(cx+4,cy+5),(cx+2,cy+7),(cx-2,cy+7),(cx-4,cy+5),(cx-4,cy-3)]
    tile.put(leaf*tile.mask(lambda p,dx,dy: _poly(p,dx,dy,plate)),metal_dark)
    tile.put(leaf*tile.mask(lambda p,dx,dy: _line(p,dx,dy,plate[:4],.6)),metal_light,.6)
    tile.put(leaf*tile.mask(lambda p,dx,dy: _dot(p,dx,dy,cx,cy-3,1.65)),c['accent'])
    ring=leaf*tile.mask(lambda p,dx,dy: (_dot(p,dx,dy,cx,cy+.4,3.0,ry=3.7),_dot(p,dx,dy,cx,cy+.4,1.8,value=0,ry=2.55)))
    tile.put(ring,metal_dark);tile.put(ring*(x<cx+.5),c['accent'],.95)
    tile.put(ring*(y<cy+.1),metal_light,.54)
    return leaf
