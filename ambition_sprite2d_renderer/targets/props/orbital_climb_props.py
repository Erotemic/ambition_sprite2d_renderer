"""Landmarks on Eureka's tether ascent, drawn in room coordinates.

The balloon, Karman marker and two satellites retain their established room
windows and placement bounds. Sunlight is from upper left, with cooler earth
light on the shaded metal. The loose glove and wrench remain scenic debris.
The balloon drifts; each other piece is a static idle frame. There are no
baked contact shadows.
"""
from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .orbital_station import (
    AMBER, CYAN, HULL, HULL_LIGHT, INK, NAVY, RED, STEEL, STEEL_DARK,
    STEEL_LIGHT, lamp,
)

MID = 640
PAL = {"stone": HULL, "stone_light": HULL_LIGHT, "dark": STEEL_DARK, "lamp": AMBER}
GOLD = (209, 161, 66)
GOLD_DARK = (110, 75, 37)
PANEL = (36, 64, 114)
PANEL_LIGHT = (76, 126, 186)


def _poly(c, pts, color):
    c.put(c.mask(lambda p: p.poly(pts)), color)


def _line(c, pts, width, color):
    c.put(c.mask(lambda p: p.line(pts, width)), color)


def _rect(c, x0, y0, x1, y1, color):
    c.put(c.mask(box(x0, y0, x1, y1)), color)


def _ellipse(c, x, y, rx, ry, color):
    c.put(c.mask(lambda p: p.ellipse(x, y, rx, ry)), color)


def balloon(c, _, t):
    """Expanded translucent latex envelope, reflector and radiosonde. The
    envelope drifts from side to side, and what hangs from it follows late."""
    drift = lambda late: 3.4 * math.sin(math.tau * (t - late))
    by = 2700 + .9 * math.sin(math.tau * 2 * t)
    bx = 450 + drift(0)
    # Keep the existing envelope extent. The lit hemisphere and slightly
    # bluish transmitted light give the thin latex a convincing volume.
    body = c.mask(lambda p: p.ellipse(bx, by, 46, 52))
    c.put(body, (116, 146, 169))
    nx, ny = (c.x - bx) / 46, (c.y - by) / 52
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    light = np.clip(-.45 * nx - .55 * ny + .74 * nz, 0, 1)
    paint = np.array((143, 169, 186), np.float32) + light[..., None] * np.array((106, 82, 62), np.float32)
    c.paint(body, paint)
    c.light(body * c.mask(lambda p: p.ellipse(bx - 19, by - 24, 13, 17), blur=6), (255, 255, 255), .48)
    # Subtle longitudinal folds converge at the neck rather than looking like
    # the hard seams of a hot-air balloon.
    for side in (-1, 1):
        fold = [(bx + side * 6, by + 48), (bx + side * 19, by + 34),
                (bx + side * 23, by + 9), (bx + side * 19, by - 25),
                (bx + side * 9, by - 46)]
        c.put(body * c.mask(lambda p: p.line(fold, .7)), (103, 137, 156), .22)
    _poly(c, [(bx-10,by+47),(bx+10,by+47),(bx+5,by+55),
              (bx+3,by+58),(bx-3,by+58),(bx-5,by+54)], (191,204,213))
    _rect(c,bx-4,by+54,bx+4,by+57,STEEL_DARK)
    # Suspension line actually connects neck, radar reflector and instrument.
    neck, bx, reflector = bx, 450 + drift(.18), 450 + drift(.09)
    line=[(neck,by+58),(reflector-2,by+82),(reflector+3,by+105),(bx+4,by+150)]
    _line(c,line,1.3,STEEL_DARK)
    _line(c,line,.55,(223,230,235))
    rx, ry = reflector+3,by+103
    top,left,right,base=(rx,ry-15),(rx-14,ry),(rx+15,ry-2),(rx+1,ry+14)
    middle=(rx+2,ry-1)
    for pts,col in (([top,left,middle],HULL_LIGHT),([top,middle,right],STEEL_LIGHT),
                    ([left,base,middle],STEEL),([middle,base,right],HULL)):
        _poly(c,pts,col)
    _line(c,[top,left,base,right,top,middle,base],.65,INK)
    _line(c,[left,middle,right],.8,HULL_LIGHT)
    # Insulated orange radiosonde. Lid, chamfered corners, sensor vent and
    # a bent antenna all fit into the original 24 x 18 instrument footprint.
    x0,y0,x1,y1=bx-8,by+150,bx+16,by+168
    _rect(c,x0,y0,x1,y1,(105,67,41))
    _rect(c,x0+1,y0+1,x1-1,y1-1,(212,123,56))
    _poly(c,[(x0+1,y0+1),(x1-1,y0+1),(x1-5,y0+5),(x0+1,y0+5)],(250,189,102))
    _rect(c,x1-5,y0+5,x1-1,y1-1,(164,79,34))
    _rect(c,x0+4,y0+6,x1-8,y0+11,INK)
    c.put(c.mask(lambda p: [p.rect(x,y0+7,x+.65,y0+10) for x in np.arange(x0+5,x1-8,2)]),STEEL_LIGHT)
    _rect(c,x0+3,y1-4,x0+10,y1-2,HULL_LIGHT)
    _line(c,[(x1-4,y0+5),(x1-2,y0-7),(x1-8,y0-14)],.85,STEEL_DARK)
    lamp(c,x1-7,y1-4,CYAN,r=1.1,glow=2.6)


def karman(c, _):
    """Optical altitude datum with a foreshortened ring around the tether."""
    y=2240
    # Exact old dash extents: a datum, not an opaque barrier to the car.
    c.put(c.mask(lambda p:[p.rect(x,y-1,x+14,y+1) for x in range(40,1240,28)]),(168,211,231),.64)
    c.put(c.mask(lambda p:[p.rect(x,y-1,x+14,y-.3) for x in range(40,1240,28)]),(238,249,255),.76)
    c.put(c.mask(lambda p:[p.rect(x,y-4,x+1,y+4) for x in range(96,1200,112)]),CYAN,.75)
    # An elliptical marker fits the original 40-unit tall frame. Its back
    # arc sits behind the ribbon/car; the complete ring is no longer cut off.
    outer=c.mask(lambda p:p.ellipse(MID,y,38,20))
    inner=c.mask(lambda p:p.ellipse(MID,y,32,14.2))
    rim=outer*(1-inner)
    c.put(rim,STEEL_DARK)
    c.put(rim*c.mask(lambda p:p.ellipse(MID,y-1,37,18.7)),STEEL_LIGHT)
    c.put(rim*c.mask(lambda p:p.rect(MID-39,y,MID+39,y+20)),STEEL)
    c.put(rim*c.mask(lambda p:p.ellipse(MID,y,35,17)),AMBER,.83)
    for x in (MID-37,MID+37):
        _rect(c,x-3,y-5,x+3,y+5,INK)
        lamp(c,x,y,RED,r=2,glow=5)
    _line(c,[(MID+38,y),(MID+55,y),(MID+70,y)],3.6,STEEL_DARK)
    _line(c,[(MID+38,y-1),(MID+70,y-1)],1.1,STEEL_LIGHT)
    x0,x1=MID+70,MID+120
    _rect(c,x0,y-14,x1,y+14,INK)
    _poly(c,[(x0+1,y-13),(x1-1,y-13),(x1-5,y-9),(x0+4,y-9)],STEEL_LIGHT)
    _rect(c,x0+4,y-9,x1-4,y+10,(22,43,57))
    # Instrument bars, not a second copy of the level-authored text.
    _rect(c,x0+7,y-6,x1-7,y-3,CYAN)
    for i in range(5):
        _rect(c,x0+7+i*7,y+3,x0+11+i*7,y+6,AMBER if i<3 else STEEL)


def _solar_wing(c, root, tip, cy, half, columns):
    """Hinged solar array with silver substrate and individually shaded cells."""
    left,right=sorted((root,tip))
    _rect(c,left,cy-half,right,cy+half,INK)
    _rect(c,left+.8,cy-half+.8,right-.8,cy+half-.8,STEEL_LIGHT)
    margin=2
    l,r=left+margin,right-margin
    t,b=cy-half+margin,cy+half-margin
    _rect(c,l,t,r,b,NAVY)
    cell=(r-l)/columns
    # Two rows of photovoltaic cells with busbars and reflective banding.
    c.put(c.mask(lambda p:[p.rect(l+i*cell+.5,yy,l+(i+1)*cell-.55,yy+(b-t)/2-1)
                            for i in range(columns) for yy in (t+.4,cy+.7)]),PANEL)
    for i in range(columns):
        xl=l+i*cell+.8; xr=l+(i+1)*cell-.9
        _rect(c,xl,t+.5,xr,t+1.25,PANEL_LIGHT)
        _rect(c,xl,cy+.8,xr,cy+1.5,PANEL_LIGHT)
    _line(c,[(l,cy),(r,cy)],1.0,STEEL_LIGHT)
    c.put(c.mask(lambda p:[p.line([(l+i*cell+cell*.55,t+1),(l+i*cell+cell*.55,b-1)],.42)
                            for i in range(columns)]),(135,176,208),.63)
    # Shallow glint lies on the cell plane, never outside its bezel.
    m=c.mask(box(l,t,r,b))
    c.put(m*c.mask(lambda p:p.poly([(left+5,b),(left+14,b),(left+28,t),(left+19,t)])),(166,214,248),.17)
    _rect(c,left+1,cy-half+1,right-1,cy-half+1.8,HULL_LIGHT)
    _rect(c,left+1,cy+half-2,right-1,cy+half-1,STEEL_DARK)


def _hinge(c,x0,x1,y):
    _line(c,[(x0,y),(x1,y)],4.5,STEEL_DARK)
    _line(c,[(x0,y-1),(x1,y-1)],1.5,HULL_LIGHT)
    for x in (x0,x1):
        _ellipse(c,x,y,2.5,4,STEEL)
        _ellipse(c,x-.4,y-.6,1.1,1.7,HULL_LIGHT)


def _foil_bus(c,x,y,w,h):
    """Boxy, chamfered spacecraft bus in multilayer thermal insulation."""
    l,r=x-w/2,x+w/2;t,b=y-h/2,y+h/2
    outer=[(l+4,t),(r-6,t),(r,t+6),(r,b-5),(r-5,b),(l+4,b),(l,b-4),(l,t+4)]
    _poly(c,outer,INK)
    _poly(c,[(l+4,t+1),(r-6,t+1),(r-11,t+7),(l+1,t+7),(l+1,t+4)],(247,208,118))
    _poly(c,[(l+1,t+7),(r-11,t+7),(r-11,b-1),(l+4,b-1),(l+1,b-4)],GOLD)
    _poly(c,[(r-11,t+7),(r-6,t+1),(r-1,t+6),(r-1,b-5),(r-5,b-1),(r-11,b-1)],GOLD_DARK)
    for i in range(3):
        yy=t+9+i*(h-13)/3
        _line(c,[(l+2,yy),(r-12,yy+1)],.7,(119,82,42))
        _line(c,[(l+2,yy-1),(r-12,yy)],.6,(239,193,91))
    # Creases in foil, bounded on the front panel, not randomized long stripes.
    rng=c.rand('foil',x,y)
    creases=[]
    for _ in range(16):
        xx=rng.uniform(l+3,r-15); yy=rng.uniform(t+8,b-6)
        creases.append([(xx,yy),(xx+rng.uniform(1,3),yy+2),(xx+.5,yy+4)])
    c.put(c.mask(lambda p:[p.line(pts,.55) for pts in creases]),(252,215,124),.48)
    _rect(c,l+4,t+11,l+12,b-8,STEEL_DARK)
    _rect(c,l+5,t+12,l+11,b-9,STEEL_LIGHT)
    c.put(c.mask(lambda p:[p.rect(l+6,yy,l+10,yy+.65) for yy in np.arange(t+13,b-9,2.5)]),STEEL)
    for xx in (l+5,r-7):
        for yy in (t+4,b-4):
            _ellipse(c,xx,yy,1,1,STEEL_DARK)


def _dish(c,x,y,w,h):
    """Downward-facing antenna: curved reflector, rim, struts and feed horn."""
    pts=[(x-w/2,y),(x-w*.43,y+h*.32),(x-w*.26,y+h*.78),(x-w*.12,y+h),
         (x+w*.12,y+h),(x+w*.26,y+h*.78),(x+w*.43,y+h*.32),(x+w/2,y)]
    _poly(c,pts,STEEL_DARK)
    _poly(c,[(x-w/2+1,y+.5),(x+w/2-1,y+.5),(x+w*.24,y+h*.65),(x,y+h*.82),(x-w*.24,y+h*.65)],HULL_LIGHT)
    _poly(c,[(x,y+.5),(x+w/2-1,y+.5),(x+w*.24,y+h*.65),(x,y+h*.82)],STEEL_LIGHT)
    _line(c,[(x-w/2,y),(x+w/2,y)],1.0,HULL_LIGHT)
    _line(c,[(x-w*.3,y+1),(x,y+h*.65),(x+w*.3,y+1)],.75,STEEL)
    _rect(c,x-1.7,y+h*.5,x+1.7,y+h*.88,GOLD)


def _glove(c,gx,gy):
    # Preserve the former traffic landmark's extremal cuff; make the
    # pressure glove visibly padded with individual fingers and a seal.
    glove=c.mask(lambda p:(p.ellipse(gx,gy,14,10),
        [p.ellipse(gx-12+i*6,gy-12+abs(i-1.5)*2,3,7) for i in range(4)],
        p.ellipse(gx+14,gy-4,6,4),p.rect(gx-12,gy+6,gx+12,gy+16)))
    c.put(glove,(175,185,197))
    c.put(glove*c.mask(lambda p:(p.ellipse(gx-2,gy-2,11,9),
        [p.ellipse(gx-12+i*6,gy-13+abs(i-1.5)*2,2.2,5) for i in range(4)])),(230,235,239))
    c.put(glove*c.mask(lambda p:[p.line([(gx-11+i*6,gy-10),(gx-10+i*6,gy-7)],.8) for i in range(4)]),STEEL_LIGHT)
    _ellipse(c,gx-2,gy+1,8,5,(208,218,226))
    _rect(c,gx-12,gy+8,gx+12,gy+12,STEEL_DARK)
    _rect(c,gx-12,gy+12,gx+12,gy+16,(197,97,54))
    _rect(c,gx-11,gy+12,gx+11,gy+13,(238,166,91))
    _rect(c,gx-8,gy+14,gx+8,gy+15,INK)


def _wrench(c,wx,wy):
    a=math.radians(30);dx,dy=34*math.cos(a),34*math.sin(a)
    l=(wx-dx,wy-dy);r=(wx+dx,wy+dy)
    # The outer rings preserve the familiar silhouette, with a recessed
    # shank and six-sided box ends instead of a generic bar.
    m=c.mask(lambda p:(p.line([l,r],5),p.ring(*r,7,4),p.ring(*l,6,3)))
    c.put(m,STEEL)
    c.put(m*c.mask(lambda p:(p.line([(l[0],l[1]-1),(r[0],r[1]-1)],2.2),
                               p.ring(*r,6.3,1.5),p.ring(*l,5.3,1.4))),HULL_LIGHT)
    c.put(m*c.mask(lambda p:p.line([(l[0]+5,l[1]+1),(r[0]-5,r[1]+1)],.8)),INK)


def satellite(c, _):
    sx,sy=450,1400
    for side in (-1,1):
        x0,x1=sx+side*24,sx+side*104
        _hinge(c,sx+side*15,x0,sy)
        _solar_wing(c,x0,x1,sy,16,8)
    _foil_bus(c,sx,sy,36,44)
    # Mast, cross brace and beacon at the original top extremity.
    _line(c,[(sx,sy-22),(sx,sy-45.5)],2,STEEL_DARK)
    _line(c,[(sx-.5,sy-22),(sx-.5,sy-45.5)],.7,HULL_LIGHT)
    _ellipse(c,sx,sy-47.5,3,3,STEEL_LIGHT)
    lamp(c,sx,sy-47.5,RED,r=1.6,glow=6)
    _line(c,[(sx-10,sy-22),(sx,sy-32),(sx+10,sy-22)],1,STEEL_LIGHT)
    _rect(c,sx+2,sy+2,sx+15,sy+16,STEEL_DARK)
    _ellipse(c,sx+8,sy+9,5,5,STEEL_LIGHT)
    _ellipse(c,sx+8,sy+9,3.5,3.5,NAVY)
    _ellipse(c,sx+7,sy+8,1.2,1.2,CYAN)
    _rect(c,sx-4,sy+20,sx+5,sy+27,STEEL)
    _dish(c,sx,sy+27,28,11)
    _glove(c,800,1520)
    _wrench(c,870,1380)


def navsat(c, _):
    """Smaller high-orbit navigation spacecraft with a nadir antenna."""
    sx,sy=830,600
    for side in (-1,1):
        x0,x1=sx+side*18,sx+side*60
        _hinge(c,sx+side*12,x0,sy)
        _solar_wing(c,x0,x1,sy,10,5)
    _rect(c,sx-14,sy-14,sx+14,sy+14,STEEL_DARK)
    _poly(c,[(sx-13,sy-13),(sx+9,sy-13),(sx+13,sy-9),(sx+7,sy-6),(sx-13,sy-6)],HULL_LIGHT)
    _rect(c,sx-13,sy-6,sx+7,sy+13,HULL)
    _poly(c,[(sx+7,sy-6),(sx+13,sy-9),(sx+13,sy+13),(sx+7,sy+13)],STEEL)
    _rect(c,sx-13,sy-4,sx+7,sy+4,NAVY)
    _rect(c,sx-11,sy-3,sx+5,sy-2,CYAN)
    for x in (sx-10,sx-4,sx+2):
        _rect(c,x,sy+6,x+3,sy+11,GOLD)
    _rect(c,sx-2,sy+14,sx+2,sy+24,STEEL)
    _line(c,[(sx-1,sy+14),(sx-1,sy+24)],.7,HULL_LIGHT)
    _dish(c,sx,sy+24,28,8)
    lamp(c,sx,sy-14,CYAN,r=1.6,glow=6)


PIECES: Dict[str, Piece] = {
    'climb_balloon': Piece((390,2630,510,2880),balloon,px=3,frames=12,frame_ms=190,body=(404,2648,496.25,2868)),
    'climb_karman': Piece((36,2220,1244,2260),karman),
    'climb_satellite': Piece((320,1320,920,1550),satellite),
    'climb_navsat': Piece((760,576,900,640),navsat),
}
TARGETS = targets(PIECES,PAL)
__all__ = ['PIECES','TARGETS']
