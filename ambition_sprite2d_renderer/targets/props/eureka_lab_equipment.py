"""Independently placeable fixtures for Tezla Laboratories.

Frames use the laboratory's original world coordinates. Equipment is static
scenery, hence the ordinary single-frame district publication. Separating the
fixtures lets level authors reuse them without repainting the laboratory, and
allows later animation or interaction without moving the walk lines.
"""
from __future__ import annotations

import math
from functools import partial

import numpy as np

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import (
    PAL, LAB_FLOOR, LAB_CEILING, LAB_CRATE,
    LAB_BENCH, COIL_WEST_X, COIL_EAST_X, TOROID_Y,
    Batch, tesla_coil, bolt_points, OAK, OAK_DARK, OAK_LIGHT,
    obs_paint, obs_rect, obs_text,
)

INK = (35,39,47)
STEEL = (88,105,119)
ALLOY = (174,188,197)
ENAMEL = (53,76,88)
BRASS = (211,164,87)
COPPER = (190,116,66)
CERAMIC = (222,216,196)
GLASS = (139,207,217)
CHALK = (223,226,214)


def rect(c, a,b,d,e,col,alpha=1.):
    c.put(c.mask(box(a,b,d,e)),col,alpha)


def poly(c,pts,col,alpha=1.):
    c.put(c.mask(lambda p:p.poly(pts)),col,alpha)


def line(c,pts,w,col,alpha=1.):
    c.put(c.mask(lambda p:p.line(pts,w)),col,alpha)


def ell(c,x,y,rx,ry,col,alpha=1.):
    c.put(c.mask(lambda p:p.ellipse(x,y,rx,ry)),col,alpha)


def bolts(c,pts,r=1.8):
    c.put(c.mask(lambda p:[p.ellipse(x,y,r) for x,y in pts]),INK)
    c.put(c.mask(lambda p:[p.ellipse(x-.30,y-.45,r*.55) for x,y in pts]),ALLOY)


def cabinet(c,x0,y0,x1,y1,color=ENAMEL):
    rect(c,x0,y0,x1,y1,INK)
    rect(c,x0+1.5,y0+1.5,x1-1.5,y1-1.5,color)
    poly(c,[(x0+1,y0+1),(x1-1,y0+1),(x1-4,y0+5),(x0+5,y0+5)],ALLOY)
    poly(c,[(x1-1,y0+1),(x1-1,y1-1),(x1-5,y1-5),(x1-5,y0+5)],scale(color,.72))
    rect(c,x0+5,y1-6,x1-5,y1-3,scale(color,.66))
    bolts(c,[(x0+4,y0+4),(x1-4,y0+4),(x0+4,y1-4),(x1-4,y1-4)],1.2)


def finish(c, draw):
    """Paint hardware detail inside this independently placed fixture."""
    x,y=c.o
    obs_paint(c,(x,y,x+c.W/c.k,y+c.H/c.k),draw,preserve_alpha=True)


def screw(p, x, y, r=1.5):
    p.disk((x,y),r,ALLOY,INK,.55)
    p.line([(x-r*.5,y+r*.25),(x+r*.5,y-r*.25)],INK,.5)


def instrument_dial(p, x, y, r):
    p.disk((x,y),r,INK,None)
    p.disk((x,y),r-.8,CERAMIC,None)
    for a in np.linspace(math.pi*1.10,math.pi*1.90,5):
        p.line([(x+(r-2.7)*math.cos(a),y+(r-2.7)*math.sin(a)),
                (x+(r-1.4)*math.cos(a),y+(r-1.4)*math.sin(a))],INK,.5)
    p.line([(x,y+.4),(x+r*.37,y-r*.47)],(178,66,48),.8)
    p.disk((x,y+.4),.7,INK,None)


def discharge(c,pts,width,brightness=1.):
    """Independent emissive-looking sprite, no floor shadow or collision."""
    c.put(c.mask(lambda p:p.line(pts,width*6),blur=4),(107,155,246),.20*brightness)
    line(c,pts,width*2.5,(152,194,255),.85)
    line(c,pts,width,(246,251,255))


def coil(c,k,*,x,top,r):
    tesla_coil(c,x,LAB_FLOOR,top,r_toroid=r)


def coil_arcs(c,k):
    rng=c.rand('lab_discharge')
    a=(COIL_WEST_X+44,TOROID_Y);b=(COIL_EAST_X-38,TOROID_Y+10)
    path=bolt_points(rng,a,b,19,22)
    discharge(c,path,2.15)
    # Secondary short branches taper away from the main discharge.
    for i,delta in ((4,(27,-34)),(10,(34,43)),(15,(-8,-25))):
        q=path[i]
        discharge(c,bolt_points(rng,q,(q[0]+delta[0],q[1]+delta[1]),6,6),.8,.60)
    discharge(c,bolt_points(rng,(COIL_WEST_X-40,TOROID_Y+2),(COIL_WEST_X-96,TOROID_Y+52),8,8),1.,.65)
    discharge(c,bolt_points(rng,(COIL_EAST_X+29,TOROID_Y+8),(COIL_EAST_X+58,84),8,8),1.,.65)


def pigeon_coop(c,k):
    x0,y0=30,150
    cabinet(c,x0,y0,x0+170,y0+96,OAK_DARK)
    rect(c,x0+3,y0+4,x0+167,y0+92,OAK)
    for row in range(2):
        for col in range(4):
            x,y=x0+8+col*41,y0+8+row*44
            c.put(c.mask(lambda p:p.arch(x,y,x+34,y+38)),(57,43,36))
            c.put(c.mask(lambda p:p.arch(x+3,y+3,x+31,y+35)),(35,34,37))
            rect(c,x-2,y+36,x+36,y+40,OAK_LIGHT)
            rect(c,x-2,y+39,x+36,y+41,OAK_DARK)
            if (col,row) not in ((0,0),(2,0),(1,1),(3,1)):
                continue
            h=x+18;v=y+29
            grey=((156,162,178),(120,128,147),(185,183,184),(145,150,160))[(col+row)%4]
            # Tapered tail, round breast, folded wing and iridescent throat.
            poly(c,[(h-4,v+1),(h-15,v-1),(h-9,v+5),(h,v+6)],scale(grey,.7))
            ell(c,h,v,10,7.2,grey)
            ell(c,h-2,v+1,7.4,4.5,scale(grey,.77))
            ell(c,h+6,v-6,4.6,5.8,(85,126,125))
            ell(c,h+7,v-10,4.5,4.2,grey)
            poly(c,[(h+10,v-11),(h+15,v-9.5),(h+10,v-8)],BRASS)
            ell(c,h+8.5,v-10.3,1.15,1.15,INK)
            ell(c,h+8.3,v-10.6,.45,.45,(246,226,171))
            line(c,[(h+1,v+6),(h+1,v+8),(h+4,v+8)],.8,(157,95,75))

    def details(p):
        for row in range(2):
            for col in range(4):
                x,y=x0+8+col*41,y0+8+row*44
                # Individual moulded nesting compartments and small labels.
                a=[(x+17+17*math.cos(t),y+17-17*math.sin(t)) for t in np.linspace(0,math.pi,30)]
                p.line([(x+34,y+36),*a,(x,y+36)],(111,78,48),1.3)
                p.line([(x,y+40),(x+34,y+40)],(73,49,34),.7)
                obs_rect(p,x+3,y+37,x+10,y+40,(184,149,91),None)
                if (col,row) not in ((0,0),(2,0),(1,1),(3,1)):
                    continue
                h=x+18; v=y+29
                # Contour feathers, wing bars, cheek highlight and a leg band.
                p.oval((h-3,v+.5),6.1,3.5,(105,113,131),(67,76,91),.55,angle=12)
                for xx in (h-6,h-2):
                    p.line([(xx-1,v-2),(xx+1,v+.1),(xx+2,v+2)],(51,64,81),.8)
                p.line([(h+3,v-8),(h+5,v-3)],(138,175,159),1.1)
                p.disk((h+8.7,v-10.4),1.1,(224,172,92),None)
                p.disk((h+9,v-10.5),.65,INK,None)
                p.disk((h+8.8,v-10.8),.28,(250,243,222),None)
                p.line([(h+1,v+6.4),(h+1,v+7.8)],(205,167,79),.8)
        for x in (x0+4,x0+166):
            for y in (y0+4,y0+91): screw(p,x,y,1.35)
    finish(c,details)


def crate(c,k):
    left,right,top=LAB_CRATE;g=LAB_FLOOR
    rect(c,left,top,right,g,INK)
    rect(c,left+1,top+1,right-1,g-1,(133,96,61))
    m=c.mask(box(left+1,top+1,right-1,g-1))
    c.tone(m*(c.noise('crate_grain',5,32,3)-.5),.30)
    for x in range(left+18,right-5,18):
        rect(c,x,top+5,x+1,g-4,OAK_DARK)
        rect(c,x+1,top+5,x+2,g-4,OAK_LIGHT,.5)
    poly(c,[(left+8,g-8),(left+16,g-8),(right-8,top+12),(right-8,top+4)],(103,71,44))
    for a,b in ((left,left+9),(right-9,right)):
        rect(c,a,top,b,g,OAK_DARK)
        rect(c,a,top,b-2,g,OAK_LIGHT,.55)
    rect(c,left,top,right,top+4,OAK_LIGHT)
    rect(c,left,g-8,right,g,OAK_DARK)
    bolts(c,[(x,y) for x in (left+4,right-4) for y in (top+10,g-12)],1.6)
    # Voltage emblem, painted on the side rather than over the walked lid.
    cx=(left+right)/2;cy=top+41
    poly(c,[(cx-14,cy-14),(cx+11,cy-14),(cx+11,cy+13),(cx-14,cy+13)],(224,193,118))
    poly(c,[(cx-1,cy-11),(cx-9,cy+1),(cx-2,cy+1),(cx-7,cy+11),(cx+8,cy-3),(cx+1,cy-3),(cx+6,cy-11)],(70,55,43))

    def details(p):
        # Brass-capped corner straps and actual board grain; no fake side plane.
        for x in (left+3,right-7):
            for y in (top+3,g-15):
                obs_rect(p,x,y,x+4,y+11,(90,85,72),INK,.6)
                screw(p,x+2,y+2,1)
                screw(p,x+2,y+8,1)
        for x,yy in ((left+27,top+23),(right-31,top+52),(left+45,g-16)):
            p.oval((x,yy),2.1,5.6,(116,79,46),None,angle=5)
            p.line([(x-2,yy-12),(x-3,yy-2),(x-1,yy+8)],(100,67,42),.75)
        obs_text(p,'HV',left+17,top+9,5,(66,51,39))
    finish(c,details)


def van_de_graaff(c,k):
    x=120;g=LAB_FLOOR;y=g-128;r=26
    cabinet(c,x-22,g-18,x+22,g)
    # Translucent insulator and an indicative moving belt behind it.
    rect(c,x-10,g-109,x+10,g-16,INK)
    rect(c,x-8,g-106,x+8,g-18,(108,143,145))
    rect(c,x-4,g-105,x+4,g-18,(192,174,120))
    rect(c,x-7,g-104,x-5,g-19,(214,234,222))
    for yy in (g-108,g-18):
        ell(c,x,yy,13,4,STEEL);ell(c,x,yy-1,12,2,ALLOY)
    m=c.mask(lambda p:p.ellipse(x,y,r));c.put(m,(129,146,164))
    # Sphere normals give the silver surface a continuous highlight.
    u=(c.x-x)/r;v=(c.y-y)/r;z=np.sqrt(np.maximum(0,1-u*u-v*v))
    shade=np.clip(-.5*u-.58*v+.45*z,0,1)
    c.light(m*shade,(236,248,255),.80)
    c.tone(m*np.clip(v+.15,0,1),-.35)
    c.light(m*c.mask(lambda p:p.ellipse(x-9,y-12,6,4),blur=1.4),(255,255,255),.75)

    def details(p):
        # The moving belt runs between rollers inside the clear insulator.
        for yy in (g-100,g-27):
            p.oval((x,yy),6,2.4,STEEL,INK,.6)
            p.line([(x-4,yy-.8),(x+4,yy-.8)],ALLOY,.8)
        for xx in (x-3,x+3):
            p.line([(xx,g-98),(xx,g-29)],(115,100,68),.65)
        # Comb electrodes and ground terminal; polished dome seam.
        for yy in (g-103,g-24):
            p.line([(x+3,yy),(x+7,yy)],BRASS,.85)
            for xx in (x+3,x+5,x+7):
                p.line([(xx,yy),(xx,yy+3)],BRASS,.65)
        p.line([(x+r*.84*math.cos(a),y+8+r*.18*math.sin(a))
                for a in np.linspace(.1,math.pi-.1,40)],(114,130,147),.7)
        p.box((x-10,g-10),6,4,(46,63,72),INK,.6,r=.6)
        p.disk((x-12,g-10),1.3,(105,210,139),INK,.4)
        p.disk((x+9,g-10),2.6,BRASS,INK,.7)
        screw(p,x-18,g-4,1.15); screw(p,x+18,g-4,1.15)
    finish(c,details)


def bench(c,k):
    left,right,top=LAB_BENCH;g=LAB_FLOOR
    for x in (left+6,right-14):
        rect(c,x,top+9,x+8,g,INK)
        rect(c,x+1,top+10,x+3,g,STEEL)
        rect(c,x-2,g-4,x+10,g,STEEL)
    rect(c,left+12,top+24,right-12,top+28,STEEL)
    cabinet(c,right-57,top+10,right-18,g-5,OAK_DARK)
    for y in (top+13,top+28):
        rect(c,right-54,y,right-21,y+12,OAK)
        rect(c,right-44,y+4,right-32,y+6,BRASS)
    rect(c,left,top,right,top+10,OAK_DARK)
    rect(c,left,top,right,top+2,OAK_LIGHT)
    m=c.mask(box(left+1,top+2,right-1,top+8));c.put(m,OAK);c.tone(m*(c.noise('bench_grain',3,14,3)-.5),.26)
    bolts(c,[(x,top+6) for x in range(left+8,right-2,32)],1.3)

    def details(p):
        # Planed edge, rear stretcher joints, inset drawer pulls and locks.
        p.line([(left+3,top+2.5),(right-3,top+2.5)],(224,171,107),.9)
        for x in (left+10,right-10):
            screw(p,x,top+15,1.45)
            screw(p,x,g-7,1.25)
            p.line([(x-2,top+13),(x-2,g-5)],ALLOY,.7)
        for yy in (top+19,top+34):
            p.line([(right-50,yy-3),(right-26,yy-3)],OAK_DARK,.75)
            p.box((right-38,yy),6.5,2.2,BRASS,INK,.7,r=.9)
            obs_rect(p,right-43,yy-1,right-33,yy+.6,(104,76,40),None)
            p.disk((right-25,yy),1.15,INK,None)
        for x in (left+14,right-16): screw(p,x,top+26,1.2)
    finish(c,details)


def jacobs_ladder(c,k):
    x=LAB_BENCH[0]+30;g=LAB_BENCH[2]
    cabinet(c,x-13,g-14,x+13,g)
    for dx in (-5,5):
        ell(c,x+dx,g-15,3.7,2.1,CERAMIC)
        line(c,[(x+dx,g-15),(x+dx*.95,g-23),(x+dx*2,g-70)],2.2,ALLOY)
        line(c,[(x+dx-.45,g-18),(x+dx*2-.45,g-69)],.65,(231,235,231))
    discharge(c,bolt_points(c.rand('jacob'),(x-8.0,g-53),(x+8.0,g-53),7,2.6),1.0)
    ell(c,x+6,g-6,1.5,1.5,(255,200,83))

    def details(p):
        for dx in (-5,5):
            for yy in (g-14.8,g-13.2):
                p.oval((x+dx,yy),3.1,1.2,CERAMIC,INK,.5)
            p.disk((x+dx,g-16.5),1.1,BRASS,INK,.5)
            p.line([(x+dx,g-19),(x+dx*2,g-69)],(234,237,233),.6)
        instrument_dial(p,x-6,g-7,3.7)
        screw(p,x-10,g-2,1); screw(p,x+10,g-2,1)
    finish(c,details)


def wireless_bulb(c,k):
    x=LAB_BENCH[0]+88;g=LAB_BENCH[2]
    rect(c,x-10,g-3,x+10,g,INK)
    ell(c,x,g-5,15,4,INK);ell(c,x,g-6,14,3.2,STEEL)
    rect(c,x-4,g-12,x+4,g-6,BRASS)
    for y in (g-8,g-11):rect(c,x-4,y,x+4,y+1,INK)
    # Glass envelope and neck, with the filament and internal supports.
    m=c.mask(lambda p:(p.ellipse(x,g-29,10,12),p.poly([(x-8,g-23),(x+8,g-23),(x+4,g-12),(x-4,g-12)])))
    c.put(m,(245,222,140),.75)
    c.put(c.mask(lambda p:p.ellipse(x,g-28,7,8),blur=4),(255,222,117),.28)
    line(c,[(x-3,g-14),(x-3,g-31),(x+3,g-31),(x+3,g-14)],.8,(129,97,62))
    line(c,[(x-3,g-31),(x-1,g-34),(x+1,g-28),(x+3,g-31)],1.4,(255,252,215))
    c.put(m*c.mask(lambda p:p.ellipse(x-4,g-33,2,5)),(255,251,228),.8)

    def details(p):
        # Screw base, glass edge and two separate support wires.
        for yy in (g-8,g-10,g-12):
            p.line([(x-3.5,yy),(x+3.5,yy-.7)],(238,202,116),.75)
        p.line([(x-2.5,g-15),(x-2.5,g-30)],(112,97,70),.5)
        p.line([(x+2.5,g-15),(x+2.5,g-30)],(112,97,70),.5)
        p.line([(x-2.5,g-30),(x-1.25,g-33),(x,g-28),(x+1.25,g-33),(x+2.5,g-30)],(255,249,214),1.0)
        p.line([(x-7,g-34),(x-6,g-37),(x-3,g-39)],(255,248,214),.9)
        for xx in (x-9,x+9): screw(p,xx,g-6,1.1)
    finish(c,details)


def tube_rack(c,k):
    x=LAB_BENCH[1]-25;g=LAB_BENCH[2]
    for xx,col in ((x-12,(88,202,166)),(x+5,(218,130,194))):
        rect(c,xx-4,g-35,xx+4,g-6,(142,169,180),.78)
        ell(c,xx,g-35,4,2.2,(200,215,215),.95)
        rect(c,xx-3,g-26,xx+3,g-8,col,.9)
        ell(c,xx,g-26,3,1.3,mix(col,(255,255,230),.3))
        rect(c,xx-3,g-31,xx-2,g-9,(233,245,235),.9)
    rect(c,x-21,g-10,x+14,g-5,OAK_DARK)
    rect(c,x-21,g-10,x+14,g-8,OAK_LIGHT)
    rect(c,x-21,g-5,x-17,g,OAK_DARK);rect(c,x+10,g-5,x+14,g,OAK_DARK)

    def details(p):
        for xx,col in ((x-12,(88,202,166)),(x+5,(218,130,194))):
            # Meniscus and bubbles in both solutions; slim dark edge to read glass.
            p.line([(xx+3,g-33),(xx+3,g-9)],(63,100,110),.6)
            p.oval((xx,g-26),2.8,1.1,mix(col,(255,255,240),.4),None)
            p.disk((xx-.8,g-19),.65,(222,240,228),None)
            p.disk((xx+.7,g-23),.42,(222,240,228),None)
            p.line([(xx-3,g-35),(xx+3,g-35)],(229,235,224),.6)
        for xx in (x-19,x+12): screw(p,xx,g-7,1)
    finish(c,details)


def chalkboard(c,k):
    a,b,d,e=990,108,1134,222
    cabinet(c,a-4,b-4,d+4,e+6,OAK_DARK)
    rect(c,a,b,d,e,(43,62,54))
    m=c.mask(box(a,b,d,e));c.tone(m*(c.noise('chalk_dust',10,7,3)-.5),.17)
    # Alternating current on an axis with tick marks, versus crossed-out DC.
    line(c,[(a+9,b+44),(d-10,b+44)],.65,CHALK,.55)
    line(c,[(a+12,b+22),(a+12,b+65)],.65,CHALK,.55)
    wave=[(a+13+t*(d-a-24),b+44-18*math.sin(t*math.tau*2)) for t in np.linspace(0,1,96)]
    line(c,wave,1.25,CHALK,.9)
    c.put(c.mask(lambda p:[p.rect(x,b+42,x+.7,b+46) for x in range(a+24,d-12,16)]),CHALK,.5)
    line(c,[(a+12,b+87),(d-11,b+87)],1.3,CHALK,.8)
    line(c,[(a+42,b+74),(d-42,b+100)],2,(218,151,129),.9)
    line(c,[(a+42,b+100),(d-42,b+74)],2,(218,151,129),.9)
    rect(c,a-4,e,d+4,e+6,OAK_LIGHT)
    rect(c,d-23,e+1,d-11,e+3,CHALK)

    def details(p):
        # Keep the original AC-versus-DC joke, clarify the axes and notes.
        obs_text(p,'AC',a+9,b+9,7,CHALK)
        obs_text(p,'V',a+3,b+19,4.5,CHALK)
        obs_text(p,'T',d-9,b+49,4.5,CHALK)
        obs_text(p,'DC',a+9,b+68,7,CHALK)
        obs_text(p,'NO',d-22,b+96,5,(228,170,147))
        for xx in (a-2,d+2):
            for yy in (b-2,e+2): screw(p,xx,yy,1.15)
    finish(c,details)


def cable_reel(c,k,*,x,r):
    y=LAB_FLOOR-r;g=LAB_FLOOR
    # A short cylindrical reel, with its two cheeks separated in depth.
    ell(c,x+6,y,r*.78,r*.96,OAK_DARK)
    rect(c,x-2,y-r*.66,x+6,y+r*.66,(91,53,32))
    ell(c,x+2,y,r*.71,r*.71,COPPER)
    c.put(c.mask(lambda p:[p.ring(x+2,y,rr,.75) for rr in np.arange(r*.30,r*.71,2)]),scale(COPPER,.66))
    ell(c,x,y,r*.88,r,INK)
    ell(c,x,y,r*.82,r-1,OAK)
    ell(c,x,y,r*.60,r*.60,(124,75,46))
    c.put(c.mask(lambda p:[p.ring(x,y,rr,.85) for rr in np.arange(r*.28,r*.58,2.5)]),COPPER)
    ell(c,x,y,r*.22,r*.22,INK);ell(c,x-1,y-1,r*.14,r*.14,STEEL)
    bolts(c,[(x+r*.72*math.cos(a),y+r*.85*math.sin(a)) for a in np.linspace(0,math.tau,7)[:-1]],1.4)

    def details(p):
        # Radial fasteners, spool label, wound cable with a clear free end.
        for a in np.linspace(0,math.tau,7)[:-1]:
            xx=x+r*.72*math.cos(a); yy=y+r*.85*math.sin(a)
            screw(p,xx,yy,max(.85,r*.052))
        for a in np.linspace(.2,math.tau+.2,5,endpoint=False):
            pts=[(x+rr*math.cos(a),y+rr*math.sin(a)) for rr in (r*.64,r*.79)]
            p.line(pts,OAK_DARK,.7)
        p.line([(x+r*.24,y+r*.1),(x+r*.43,y+r*.32),
                (x+r*.51,y+r*.45),(x+r*.6,y+r*.53)],(60,44,35),2.5)
        p.line([(x+r*.24,y+r*.1),(x+r*.43,y+r*.32),
                (x+r*.51,y+r*.45),(x+r*.6,y+r*.53)],(224,150,81),1.2)
        p.oval((x,y),r*.17,r*.17,STEEL,INK,.7)
        p.disk((x,y),r*.072,INK,None)
    finish(c,details)


PIECES = {
    # Layered in this order by the room generator. Coils stand behind the decks.
    'eureka_lab_pigeon_coop': Piece((28,148,202,248),pigeon_coop),
    'eureka_lab_coil_west': Piece((388,132,492,512),partial(coil,x=COIL_WEST_X,top=TOROID_Y,r=46)),
    'eureka_lab_coil_east': Piece((796,144,884,512),partial(coil,x=COIL_EAST_X,top=TOROID_Y+10,r=40)),
    'eureka_lab_discharge': Piece((318,60,924,236),coil_arcs),
    'eureka_lab_van_de_graaff': Piece((90,356,150,512),van_de_graaff),
    'eureka_lab_crate': Piece((192,432,304,512),crate),
    'eureka_lab_workbench': Piece((992,464,1168,512),bench),
    'eureka_lab_jacobs_ladder': Piece((1006,388,1038,464),jacobs_ladder),
    'eureka_lab_wireless_bulb': Piece((1062,416,1098,464),wireless_bulb),
    'eureka_lab_tube_rack': Piece((1120,426,1160,464),tube_rack),
    'eureka_lab_chalkboard': Piece((986,104,1138,228),chalkboard),
    'eureka_lab_cable_reel': Piece((632,458,692,512),partial(cable_reel,x=660,r=26)),
    'eureka_lab_cable_reel_small': Piece((680,474,726,512),partial(cable_reel,x=700,r=18)),
}
TARGETS = targets(PIECES, PAL)
__all__ = ['PIECES','TARGETS','PAL']
