"""The Eureka Collider, beneath the lecture hall of the Science dimension.

The room-sized scenery is painted in the authored room coordinates. The
service walks, detector gallery, floor and ladder correspond to the existing
LDtk placement in generators/eureka/make_specs.py. One static idle frame;
no cast or contact shadows. The detector is a stylized end-on cross section,
while the tunnel beamline is a side elevation.
"""
from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ...authoring.common_draw import Canvas as Paint
from ...core.curves import bezier
from . import _toon_loops as TL
from ._district_props import Piece, targets
from ._toon_pen import box as block, path as smooth
from ._town_kit import mix, scale
from .eureka_props import PAL
from .math_town_interiors import LETTERS

W, FLOOR, VAULT = 2000, 576, 48
GALLERY = (1488, 1760, 384)
BEAM_WALKS = ((448, 560, 512), (576, 688, 448), (704, 1408, 384))
INK = (39, 48, 54)
STEEL = (104, 126, 137)
ALLOY = (190, 205, 206)
DARK_STEEL = (62, 77, 89)
PIPE = (167, 186, 193)
BLUE = (47, 100, 157)
BLUE_L = (94, 152, 201)
BLUE_D = (32, 65, 106)
COPPER = (179, 99, 53)
YELLOW = (230, 191, 66)
AMBER = (255, 218, 133)
GREEN = (107, 220, 164)
RED = (215, 93, 76)
CABLE = (60, 69, 73)


def rect(p, x0, y0, x1, y1, col, edge=None, w=1.0):
    p.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)], col, edge, w)


def label(p, text, x, y, h, col, *, centre=False):
    """Use the existing district's authored vector alphabet."""
    unit = h / 6
    if centre:
        x -= (5.4*len(text)-1.4)*unit/2
    for ch in text:
        for path in LETTERS.get(ch, ()):
            p.line([(x+px*unit,y+py*unit) for px,py in path], col, max(.7,unit*.78))
        x += 5.4*unit


def bolt_row(p, points, r=1.6):
    for q in points:
        p.bolt(q,r,ALLOY)


def stripes(p, x0,y0,x1,y1):
    """Flush warning strip, clipped geometrically to its own face."""
    rect(p,x0,y0,x1,y1,YELLOW)
    h=y1-y0
    for x in range(int(x0)-int(h),int(x1),14):
        # The slanted bands are intersections with the rectangular strip.
        left=max(x0,x); right=min(x1,x+7)
        if right<=left: continue
        top=min(x1,right+h); tl=min(x1,left+h)
        p.poly([(left,y1),(right,y1),(top,y0),(tl,y0)],INK,None)


def wall(p):
    # Continuous cool concrete, quietly lit in broad bands. Horizontal
    # panel seams and overhead cable trays are deliberately behind gameplay.
    for y in range(VAULT,FLOOR,3):
        u=(y-VAULT)/(FLOOR-VAULT)
        col=mix((91,108,115),(160,172,169),min(1,u*3.1))
        col=mix(col,(120,135,137),max(0,(u-.67)/.33)*.35)
        rect(p,16,y,W-16,min(FLOOR,y+3),col)
    rect(p,16,VAULT,W-16,VAULT+11,(67,80,87))
    rect(p,16,VAULT+11,W-16,VAULT+14,(175,185,181))
    rect(p,16,550,W-16,FLOOR,(104,120,124))
    rect(p,16,550,W-16,552,(176,188,184))
    for x in range(16,1984,160):
        rect(p,x,VAULT+14,x+2,550,(113,130,134))
        rect(p,x+2,VAULT+14,x+4,550,(176,188,185))
        for y in (174,358,526):
            p.disk((x+10,y),2,(113,130,134),None)
    for y in (178,360):
        p.line([(16,y),(1984,y)],(124,141,144),1.2)
        p.line([(16,y+1.5),(1984,y+1.5)],(174,186,182),1.0)
    # Expansion ribs at the major concrete bays, with visible base plates.
    for x in (176,656,1136,1416,1900):
        rect(p,x-5,VAULT+14,x+5,550,(124,139,143))
        rect(p,x-5,VAULT+14,x-3,550,(189,198,193))
        rect(p,x+4,VAULT+14,x+6,550,(84,101,108))
        rect(p,x-12,541,x+12,552,(117,131,133),DARK_STEEL)
    # Door at x40 is a walk-through connection, not another collision wall.
    rect(p,20,470,82,FLOOR,(82,99,105),INK,2)
    rect(p,26,480,76,FLOOR,(49,69,80))
    rect(p,30,486,72,FLOOR,(57,78,88))
    p.line([(25,576),(25,478),(77,478),(77,576)],ALLOY,2.5)
    p.box((51,461),25,7, DARK_STEEL,INK,1,r=2)
    label(p,'QUAD',51,457,7,ALLOY,centre=True)
    # Routed overhead services, including hangers and three distinct circuits.
    for y in (110,132,151):
        rect(p,16,y-4,1414,y+6,DARK_STEEL)
        rect(p,16,y+4,1414,y+6,STEEL)
        for x in range(30,1410,48):
            rect(p,x,y-3,x+2,y+4,STEEL)
    for y,col in ((109,(61,90,117)),(130,(154,84,63)),(148,(64,113,97))):
        p.line([(16,y),(1414,y)],col,5)
        p.line([(16,y-1.5),(1414,y-1.5)],scale(col,1.35),1)
        for x in range(110,1410,160):
            rect(p,x-2,y-4,x+3,y+4,ALLOY,INK,.6)
    for x in range(116,1410,240):
        rect(p,x-3,VAULT+14,x+3,79,DARK_STEEL)
        p.box((x,83),37,9, DARK_STEEL,INK,1.3,r=3)
        p.box((x,84),31,5,(225,231,203),STEEL,.7,r=2)
        p.line([(x-26,82),(x+26,82)],(255,249,220),1.5)
        bolt_row(p,[(x-34,83),(x+34,83)],1.2)
    # End-on detector services enter from the existing overhead cable run.
    # Keep the large central wall field clear for the two level signs.
    for x,y,col in ((1512,109,(61,90,117)),(1748,130,(154,84,63))):
        curve=bezier((1414,y),(x-40,y),(x,y),(x,139),n=30)
        p.line(curve,INK,7); p.line(curve,col,4.2)
        rect(p,x-7,138,x+7,149,STEEL,INK)
    # Recessed service cabinets on the wall below the cable trays, well
    # outside the signs at x560 and x900.
    for x,num in ((210,'01'),(1260,'02')):
        p.box((x,260),38,38,(123,142,149),DARK_STEEL,1.5,r=3)
        p.box((x,253),31,24,(84,105,114),STEEL,1,r=2)
        for j in range(6):
            p.line([(x-24,240+j*4),(x-4,240+j*4)],(56,78,87),1.3)
        for j in range(3):
            p.disk((x+15,242+j*8),2.1,INK,None)
            p.disk((x+15,242+j*8),1.4,GREEN if j<2 else AMBER,None)
        p.box((x,282),28,6,ALLOY,DARK_STEEL,.8,r=1)
        label(p,'PWR '+num,x,279,6,INK,centre=True)
        bolt_row(p,[(x+dx,260+dy) for dx in (-33,33) for dy in (-33,33)],1.4)
        p.line([(x+19,298),(x+19,331),(x+44,331),(x+44,365)],INK,3.5)
        p.line([(x+19,298),(x+19,331),(x+44,331),(x+44,365)],(117,140,146),1.8)
    # Small maintenance labels placed below the actual LDtk signs.
    for x,num in ((224,'01'),(706,'02'),(1186,'03')):
        p.box((x,188),22,7,(95,116,124),DARK_STEEL,1,r=1.5)
        label(p,num,x,184,7,(221,232,225),centre=True)


def beam_pipe(p):
    py=400
    # Supports first: floor pedestals, braced stand, adjustable saddle.
    for x in range(120,1440,160):
        rect(p,x-19,FLOOR-6,x+19,FLOOR,DARK_STEEL,INK)
        rect(p,x-5,py+7,x+5,FLOOR-6,STEEL,INK)
        p.poly([(x-5,py+29),(x-27,py+65),(x-27,py+77),(x-5,py+55)],DARK_STEEL,INK,1.0)
        rect(p,x-18,py+5,x+18,py+13,DARK_STEEL,INK)
        rect(p,x-17,py+5,x+17,py+7,ALLOY)
        bolt_row(p,[(x-13,FLOOR-3),(x+13,FLOOR-3)],1.7)
    # Vacuum chamber and flanged connections. All cylinders are viewed in
    # profile; their narrow specular band is material, not extruded geometry.
    rect(p,16,py-8,1444,py+8,PIPE,INK,1.5)
    rect(p,16,py-6,1444,py-3,(229,238,237))
    rect(p,16,py+3,1444,py+7,(104,126,139))
    for x in range(134,1440,160):
        for dx in (-5,4):
            rect(p,x+dx,py-12,x+dx+5,py+12,STEEL,INK,1)
            rect(p,x+dx,py-11,x+dx+5,py-8,ALLOY)
        for dx in (-2,5):
            p.disk((x+dx,py-9),1.4,INK,None)
            p.disk((x+dx,py+9),1.4,INK,None)
    # Alternating long dipole cryostats and compact quadrupole housings.
    for i,x in enumerate(range(150,1430,160)):
        a=x+5; b=x+90
        if i%3==2:
            a=x+18; b=x+73
        cx=(a+b)/2
        # Foot and mounting lugs remain visible below the housing.
        rect(p,a+6,py+23,b-6,py+32,DARK_STEEL,INK)
        for xx in (a+8,b-8):
            rect(p,xx-5,py+22,xx+5,py+33,STEEL,INK)
        p.box((cx,py),(b-a)/2,26,BLUE,INK,2,r=9)
        p.box((cx,py-1),(b-a)/2-5,20,BLUE_D,INK,1.0,r=5)
        p.box((cx,py-3),(b-a)/2-7,15,BLUE,None,r=4)
        p.line([(a+10,py-21),(b-10,py-21)],BLUE_L,2.3)
        p.line([(a+9,py+22),(b-9,py+22)],BLUE_D,2)
        for xx in (a+8,b-8):
            rect(p,xx-3,py-24,xx+3,py+24,STEEL,INK,.85)
            rect(p,xx-3,py-23,xx-1,py+22,ALLOY)
        # Stainless termination collars, service nameplate and fasteners.
        p.box((cx,py-4),14,6,(193,211,211),BLUE_D,.8,r=1.4)
        label(p,('D' if i%3!=2 else 'Q')+str(i+1),cx,py-8,7,INK,centre=True)
        bolt_row(p,[(a+12,py-13),(b-12,py-13),(a+12,py+13),(b-12,py+13)],1.2)
        rect(p,cx-7,py-33,cx+7,py-25,DARK_STEEL,INK)
        p.disk((cx,py-34),3.2,RED if i%3==2 else GREEN,INK,1.1)
        # One flexible cryogenic return connection per magnet, curving
        # downward from the side port to the horizontal return manifold.
        curve=bezier((b-5,py+14),(b+18,py+20),(b+7,py+65),(b+22,py+65),n=24)
        p.line(curve,INK,5.6); p.line(curve,(141,163,173),3.4)
    rect(p,95,py+62,1438,py+69,DARK_STEEL,INK,1)
    rect(p,95,py+63,1438,py+65,ALLOY)
    for x in range(140,1430,160):
        rect(p,x-3,py+60,x+4,py+72,STEEL,INK,.8)
    # Termination at the cavern wall. The detector is shown end-on as a
    # separate section of the installation rather than a bent beam axis.
    p.box((1435,py),12,36,STEEL,INK,1.8,r=3)
    rect(p,1430,py-32,1438,py+32,ALLOY)
    bolt_row(p,[(1435,py-24),(1435,py+24)],2)


def bicycle(p,x,colour):
    y=FLOOR-17
    back=(x-20,y); front=(x+22,y); crank=(x-3,y-3)
    for q in (back,front):
        p.disk(q,15,(51,62,67),INK,1.0)
        p.disk(q,12,(133,148,148),ALLOY,1.0)
        p.disk(q,10.6,(121,138,140),None)
        for j in range(10):
            a=j*math.tau/10
            p.line([q,(q[0]+10.8*math.cos(a),q[1]+10.8*math.sin(a))],(197,209,204),.7)
        p.disk(q,2.0,STEEL,INK,.8)
    seat=(x-10,y-24); handle=(x+17,y-26)
    p.line([back,seat,crank,handle,seat,back,crank],INK,3.4)
    p.line([back,seat,crank,handle,seat,back,crank],colour,2.1)
    p.line([handle,front],ALLOY,2.6)
    p.line([seat,(seat[0]-2,seat[1]-6)],STEEL,2.3)
    p.line([(seat[0]-7,seat[1]-6),(seat[0]+5,seat[1]-6)],INK,3.1)
    p.line([handle,(handle[0]-2,handle[1]-8),(handle[0]+5,handle[1]-8)],INK,2.6)
    p.disk(crank,4,STEEL,INK,1)
    p.line([crank,(crank[0]+5,crank[1]+4)],INK,1.5)
    p.line([(crank[0]+2,crank[1]+4),(crank[0]+8,crank[1]+4)],INK,2.0)


def deck(p,left,right,y,rail=False):
    # Back rails and gussets. Deck top is exactly the existing walk line.
    if rail:
        for x in range(left+6,right,28):
            p.line([(x,y-29),(x,y)],DARK_STEEL,2.6)
        p.line([(left+4,y-29),(right-4,y-29)],DARK_STEEL,3.2)
        p.line([(left+4,y-30),(right-4,y-30)],YELLOW,1.4)
        p.line([(left+4,y-15),(right-4,y-15)],STEEL,1.9)
    for x in range(left+27,right-12,120):
        p.poly([(x-18,y+9),(x+10,y+42),(x+10,y+9)],DARK_STEEL,INK,1.1)
        p.poly([(x-10,y+10),(x+6,y+32),(x+6,y+10)],STEEL,None)
    rect(p,left,y,right,y+10,DARK_STEEL,INK,1)
    rect(p,left,y,right,y+2,ALLOY)
    rect(p,left+1,y+4,right-1,y+8,STEEL)
    for x in range(left+12,right-9,16): p.disk((x,y+6),1.1,ALLOY,INK,.5)
    stripes(p,left,y+3,min(left+13,right),y+9)
    stripes(p,max(right-13,left),y+3,right,y+9)


def polar(cx,cy,r,a):
    return (cx+r*math.cos(a),cy+r*math.sin(a))


def octagon(cx,cy,r):
    return [polar(cx,cy,r,math.pi/8+i*math.pi/4) for i in range(8)]


def sector(p,cx,cy,outer,inner,i,col,subdiv=1):
    """Flat octagonal annulus segment, using points on straight facets."""
    ao=math.pi/8+i*math.pi/4
    bo=ao+math.pi/4
    oa,ob=polar(cx,cy,outer,ao),polar(cx,cy,outer,bo)
    ia,ib=polar(cx,cy,inner,ao),polar(cx,cy,inner,bo)
    def lerp(a,b,t): return (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t)
    for j in range(subdiv):
        u=j/subdiv; v=(j+1)/subdiv
        gap=.018/subdiv
        pts=[lerp(oa,ob,u+gap),lerp(oa,ob,v-gap),lerp(ia,ib,v-gap),lerp(ia,ib,u+gap)]
        p.poly(pts,col,INK,1.4)
        p.line(pts[:2],scale(col,1.24),1.8)
        p.line(pts[2:],scale(col,.72),1.7)
        # Each sector owns its own instrument face. Long outer blocks
        # have an inset access plate; the smaller active cells have
        # narrow readout strips running along their tangential edge.
        def local(u,v):
            return lerp(lerp(pts[0],pts[1],u),lerp(pts[3],pts[2],u),v)
        if subdiv==2:
            panel=[local(.10,.15),local(.90,.15),local(.90,.85),local(.10,.85)]
            p.poly(panel,scale(col,.91),scale(col,.66),.8)
            p.line([local(.15,.20),local(.85,.20)],scale(col,1.17),.85)
            for u in (.19,.81):
                for v in (.28,.72): p.bolt(local(u,v),1.25,ALLOY)
            # Short pull handles, mounted within the plate.
            p.line([local(.40,.65),local(.40,.52),local(.60,.52),local(.60,.65)],INK,1.5)
            p.line([local(.40,.52),local(.60,.52)],ALLOY,.7)
        else:
            p.line([local(.18,.29),local(.82,.29)],scale(col,1.32),1.3)
            p.line([local(.18,.72),local(.82,.72)],scale(col,.74),1.2)
            for u in (.29,.71):
                p.disk(local(u,.48),.8,scale(col,.65),None)


def detector(p):
    cx,cy=1630,330
    # The cavern's reinforced mounting piers and the detector cradle.
    for x in (cx-170,cx+130):
        p.poly([(x-7,cy+158),(x+35,cy+158),(x+50,FLOOR),(x-15,FLOOR)],DARK_STEEL,INK,2)
        rect(p,x-16,FLOOR-8,x+52,FLOOR,STEEL,INK)
        bolt_row(p,[(x-9,FLOOR-4),(x+43,FLOOR-4)],2.2)
    p.poly(octagon(cx,cy,230),INK,INK,2)
    p.poly(octagon(cx,cy,226),(70,83,88),DARK_STEEL,2)
    # Outer return yoke: eight separate load-bearing steel sectors with
    # rust-red painted access plates, lifting lugs, and real radial seams.
    for i in range(8):
        sector(p,cx,cy,224,183,i,(173,91,62) if i%2==0 else (148,76,53),2)
    p.poly(octagon(cx,cy,180),DARK_STEEL,INK,2)
    # Muon chambers: repeated metallic modules around the yoke.
    for i in range(8):
        sector(p,cx,cy,175,149,i,(113,142,151) if i%2 else (138,163,166),3)
    p.poly(octagon(cx,cy,146),INK,None)
    # Calorimeter arrays. Brass and teal active cells have individually
    # separated modules rather than a stack of featureless colour bands.
    for i in range(8):
        sector(p,cx,cy,143,116,i,(185,150,78) if i%2==0 else (204,173,96),4)
        sector(p,cx,cy,112,82,i,(58,130,139) if i%2==0 else (76,151,157),4)
    p.poly(octagon(cx,cy,79),DARK_STEEL,INK,2)
    for i in range(8): sector(p,cx,cy,75,49,i,(146,122,164) if i%2 else (164,141,180),3)
    # Inner tracker: fine radial supports and concentric instrument rings.
    p.disk((cx,cy),45,(44,61,75),ALLOY,1.8)
    for r,col in ((40,(113,183,201)),(33,(154,203,208)),(26,(105,164,182))):
        p.oval((cx,cy),r,r,(44,61,75),col,1.5)
    for j in range(16):
        a=j*math.tau/16
        p.line([polar(cx,cy,18,a),polar(cx,cy,44,a)],(108,157,171),.85)
    p.disk((cx,cy),20,STEEL,INK,1.3)
    p.disk((cx,cy),16,(213,226,224),DARK_STEEL,1.1)
    p.disk((cx,cy),10,(30,46,57),INK,1.3)
    p.disk((cx,cy),3,(164,224,237),None)
    # Calibration / readout cables follow the metal housing, not through the
    # open beam bore. Visible segmented radial braces frame the installation.
    for j in range(8):
        a=math.pi/8+j*math.pi/4
        a0=polar(cx,cy,180,a); a1=polar(cx,cy,223,a)
        p.line([a0,a1],INK,6); p.line([a0,a1],STEEL,3.5)
    for x in (cx-118,cx+118):
        p.box((x,cy-184),11,8,STEEL,INK,1.2,r=2)
        p.line([(x,cy-191),(x,cy-202)],INK,3)
        bolt_row(p,[(x-7,cy-184),(x+7,cy-184)],1.0)
    p.box((cx,cy-199),54,11,DARK_STEEL,INK,1.5,r=2)
    label(p,'DETECTOR',cx,cy-203,9,(225,235,230),centre=True)
    # Side readout modules attached to the yoke, leaving the gallery open.
    for sign in (-1,1):
        x=cx+sign*207
        for yy in (cy-57,cy+47):
            p.box((x,yy),10,18,STEEL,INK,1.3,r=2)
            for j in range(4):
                rect(p,x-5,yy-11+j*5,x+5,yy-9+j*5,DARK_STEEL)
            p.disk((x,yy+12),2.0,GREEN,INK,.8)


def console(p):
    # Steel console and rack, face-on with controls laid out in readable groups.
    x0,x1=1800,1960; y=FLOOR
    rect(p,x0+6,y-43,x0+14,y,DARK_STEEL,INK)
    rect(p,x1-14,y-43,x1-6,y,DARK_STEEL,INK)
    p.box(((x0+x1)/2,y-28),73,17,STEEL,INK,1.4,r=2)
    rect(p,x0+10,y-40,x1-10,y-37,ALLOY)
    for x in (x0+34,x0+80,x0+126):
        p.box((x,y-70),22,20,(72,89,99),INK,1.6,r=4)
        p.box((x,y-72),18,14,(29,50,59),INK,1,r=3)
        p.line([(x-15,y-83),(x+12,y-83)],(83,121,131),.8)
        for j in range(4):
            p.disk((x-13+j*5,y-53),1.1,GREEN if j<3 else AMBER,None)
    # The grids of the screens. The signal, the tracks and the bars move:
    # `collider_console_screens`.
    for i in range(4):
        p.line([(1819+i*8,y-84),(1819+i*8,y-59)],(48,77,86),.6)
        p.line([(1819,y-83+i*7),(1849,y-83+i*7)],(48,77,86),.6)
    for r in (4,9,14): p.oval((1880,y-72),r,r,(29,50,59),(65,102,112),.65)
    rect(p,1800,y-50,1960,y-43,ALLOY,INK,1)
    # Keyboard and a protected row of discrete switches.
    for j in range(12):
        rect(p,1814+j*5,y-34,1817+j*5,y-31,DARK_STEEL)
        rect(p,1814+j*5,y-29,1817+j*5,y-26,DARK_STEEL)
    for j in range(5): p.disk((1891+j*9,y-31),3.0,INK,None); p.disk((1891+j*9,y-31),1.9,(AMBER if j==4 else GREEN),None)
    p.box((1946,y-29),7,7,YELLOW,INK,1,r=1)
    p.disk((1946,y-29),4.7,RED,INK,.8)
    label(p,'DAQ',1880,y-17,7,DARK_STEEL,centre=True)
    bolt_row(p,[(1811,y-39),(1949,y-39),(1811,y-13),(1949,y-13)],1.3)


def console_screens(pen,t):
    """What runs on the three screens of the console."""
    y=FLOOR
    pen.line(smooth([(1819+i*.75,y-71+6*math.sin(i*.42-math.tau*t)*(1-.35*math.cos(i*.21))) for i in range(41)]),1.3,GREEN)
    # Two events: the tracks of each run out from the middle and fade.
    for n in range(2):
        u=(t+n/2)%1
        if u<.8:
            for a,col in ((.3,GREEN),(1.8,AMBER),(3.5,(120,193,234)),(5.2,RED)):
                a+=n*.9; far=min(1,u*3.2)*14; bend=.35*far/14
                pts=[(1880+far*k/6*math.cos(a+bend*k/6),y-72+far*k/6*math.sin(a+bend*k/6)) for k in range(7)]
                pen.line(smooth(pts),1.2,col,min(1,(.8-u)*4))
    for j,h in enumerate((8,15,6,18,13,10)):
        high=h+3*math.sin(math.tau*(t*(1+j%2)+j*.27))
        pen.fill(block(1913+j*4,y-60-high,1916+j*4,y-60),GREEN)


def tunnel(c, k):
    # Use the canonical direct-paint canvas for the many small hardware
    # details instead of allocating room-sized masks for each fastener.
    # Paint at the district canvas's supersample density; its normal image()
    # path handles the final antialiasing and preserves the frame contract.
    p=Paint((W-32,FLOOR-VAULT),super_scale=int(c.k),transform=lambda q:(q[0]-16,q[1]-VAULT))
    wall(p)
    beam_pipe(p)
    rect(p,240,FLOOR-5,410,FLOOR-1,DARK_STEEL,INK,1)
    for x,col in ((267,RED),(327,BLUE),(387,YELLOW)):
        bicycle(p,x,col)
    for left,right,top in BEAM_WALKS: deck(p,left,right,top)
    detector(p)
    g0,g1,gy=GALLERY
    for x in (g0+10,g1-16):
        rect(p,x-4,gy+10,x+4,FLOOR,DARK_STEEL,INK,1.3)
        rect(p,x-3,gy+12,x-1,FLOOR,STEEL)
    deck(p,g0,g1,gy,rail=True)
    # The authored climbable lies at x1456..1504 and y368..576.
    for x in (1468,1492):
        p.line([(x,gy-16),(x,FLOOR)],INK,4.2)
        p.line([(x-1,gy-16),(x-1,FLOOR)],ALLOY,1.8)
    for y in range(gy-8,FLOOR-4,13):
        p.line([(1468,y),(1492,y)],DARK_STEEL,3.8)
        p.line([(1468,y-1),(1492,y-1)],ALLOY,1.4)
    console(p)
    # The wall fully covers the original rectangle. The scenery has no
    # transparent fringe or new geometry, and every draw stays in this frame.
    pixels=np.asarray(p.image)
    c.rgb[:]=pixels[:,:,:3]
    c.alpha[:]=pixels[:,:,3].astype(np.float32)/255


PIECES: Dict[str, Piece] = {
    'collider_tunnel': Piece((16,VAULT,W-16,FLOOR),tunnel),
    "collider_console_screens": TL.body((1816, FLOOR-86, 1940, FLOOR-58), TL.loop(console_screens), px=4, frames=14, frame_ms=100),
}
TARGETS=targets(PIECES,PAL)
__all__=['PIECES','TARGETS']
