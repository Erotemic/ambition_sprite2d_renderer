"""Eureka's underground steam plant, the street manhole and the first lab.

Scenery is painted in existing room coordinates; platform heights, two
railing gaps, shaft, frame windows and the breakable door are unchanged.
The two room crops share the same world-space design so long services and
boilers meet at their original seam. One idle frame per target.
"""
from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ...authoring.common_draw import Canvas as Paint
from ...core.curves import bezier
from ...authoring.rig import add, mul, perp, sub, unit
from ._district_props import Piece, targets
from ._town_kit import box, mix, scale
from .eureka_props import BOARD, CHALK, OAK, OAK_DARK, PAL, PAPER
from .math_town_interiors import LETTERS
from PIL import ImageFilter

STREET, QUAD_H = 768, 896
MANHOLE = (880, 944)
W, H, FLOOR, CEIL = 2400, 992, 928, 48
SHAFT = (720, 784)
WALKS = ((16, 1500, 400), (1540, 1700, 528), (900, 2240, 656), (1080, 1280, 800), (1760, 1960, 800))
RETURN_STEPS = ((1440, 1536, 464), (1728, 1824, 592))
UPPER_RAIL_OPENING = (728, 776)
LOWER_RAIL_OPENING = (2104, 2152)
DOOR = (16, 48, FLOOR - 112)
LAB_W, LAB_FLOOR, LAB_CEIL = 640, 512, 48

INK = (43, 40, 39)
IRON_D = (52, 58, 60)
IRON = (88, 98, 99)
IRON_L = (155, 165, 162)
ALLOY = (207, 211, 196)
LAGGING = (190, 186, 161)
BRASS = (181, 139, 75)
BRASS_L = (235, 203, 133)
COPPER = (177, 101, 65)
PATINA = (77, 120, 106)
PATINA_L = (123, 160, 137)
RED = (177, 63, 53)
YELLOW = (220, 183, 85)
FIRE = (245, 141, 55)
GAUGE = (237, 229, 204)


def canvas(c):
    x, y = c.o
    return Paint((int(c.W/c.k), int(c.H/c.k)), super_scale=int(c.k),
                 transform=lambda q: (q[0]-x,q[1]-y))


def commit(c, p, *, retain_alpha=False):
    pixels = np.asarray(p.image)
    if retain_alpha:
        # The manhole is a sparse street prop, not a room backdrop. Retain
        # its existing exact coverage (including the antialiased cover rim).
        a = pixels[:,:,3:4].astype(np.float32)/255
        c.rgb[:] = c.rgb*(1-a)+pixels[:,:,:3]*a
    else:
        c.rgb[:] = pixels[:,:,:3]
        c.alpha[:] = pixels[:,:,3].astype(np.float32)/255


def rect(p, x0,y0,x1,y1,col,edge=None,w=1.0):
    p.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],col,edge,w)


def label(p, text, x,y,h,col,centre=False):
    unit = h/6
    if centre:
        x -= (5.4*len(text)-1.4)*unit/2
    for ch in text:
        for path in LETTERS.get(ch, ()):
            p.line([(x+px*unit,y+py*unit) for px,py in path],col,max(.65,unit*.78))
        x += 5.4*unit


def bolts(p, points, r=2):
    for q in points:
        p.bolt(q,r,ALLOY)


def plate(p, x0,y0,x1,y1,text, *, colour=IRON_D,h=10):
    p.box(((x0+x1)/2,(y0+y1)/2),(x1-x0)/2,(y1-y0)/2,colour,INK,1.1,r=2)
    label(p,text,(x0+x1)/2,(y0+y1-h)/2,h,GAUGE,True)
    bolts(p,[(x0+5,(y0+y1)/2),(x1-5,(y0+y1)/2)],1.4)


def masonry(p):
    # World-coordinate bond and colours are independent of the two crop
    # windows, so bricks, beams and pipes meet exactly at the central seam.
    rect(p,16,16,W-16,FLOOR,(129,89,73))
    def shaft_light(col,x,y):
        spread=25+44*(y-CEIL)/(FLOOR-CEIL)
        return mix(col,(235,200,157),.22*math.exp(-((x-752)/spread)**2))
    for row,y in enumerate(range(CEIL,FLOOR,22)):
        for x in range(16-(23 if row%2 else 0),W,46):
            key=(x*31+row*17+(x//46)*(row+3)*7)%19
            shade=(key-9)/110
            base=(157,111,89) if y<570 else (146,105,88)
            col=shaft_light(scale(base,1+shade),x+23,y)
            a,b=max(16,x+1),min(W-16,x+44)
            if a>=b: continue
            rect(p,a,y+1,b,min(y+20,FLOOR),col)
            p.line([(a+1,y+2),(b-1,y+2)],scale(col,1.12),.75)
            if y+21<FLOOR:
                p.line([(a+1,y+20),(b-1,y+20)],scale(col,.83),.8)
    # Masonry piers are recessed background decoration, not new platforms.
    for x in (140,600,900,1200,1680,2040,2320):
        rect(p,x-12,CEIL,x+12,FLOOR,(126,87,73))
        rect(p,x-12,CEIL,x-8,FLOOR,(180,133,106))
        rect(p,x+9,CEIL,x+12,FLOOR,(102,72,63))
        for y in range(CEIL+20,FLOOR,22):
            p.line([(x-11,y),(x+11,y)],(111,79,66),1.1)
    rect(p,16,16,W-16,CEIL,IRON_D)
    rect(p,16,CEIL-7,W-16,CEIL,IRON)
    p.line([(16,CEIL-6),(W-16,CEIL-6)],IRON_L,1.2)
    bolts(p,[(x,CEIL-16) for x in range(30,W-20,30)],2.2)
    rect(p,16,FLOOR-16,W-16,FLOOR,(102,94,80))
    p.line([(16,FLOOR-15),(W-16,FLOOR-15)],(158,145,121),1.5)
    for x in range(24,W-24,64):
        p.line([(x,FLOOR-14),(x,FLOOR)],(78,72,64),1)
    # The opening continues into the engine-provided shaft ladder.
    s0,s1=SHAFT
    rect(p,s0,16,s1,CEIL,(38,43,45))
    for x in (s0+1,s1-5):
        rect(p,x,16,x+4,CEIL,IRON)
    # The masonry itself carries the broad, softened shaft illumination.
    # Keep its mortar and brick courses visible, rather than drawing a solid
    # stripe over the wall or a second ladder over the engine's ladder.
    # Wall-mounted cage lamps, with clear silhouettes and flat glass faces.
    for x in (240,980,1580,2000):
        rect(p,x-7,CEIL,x+7,76,IRON_D,INK)
        p.box((x,82),19,10,IRON_D,INK,1.6,r=4)
        p.box((x,83),15,6,(240,213,150),IRON,1,r=3)
        for xx in (x-10,x,x+10): p.line([(xx,77),(xx,89)],IRON_D,1.5)


def pipe(p, pts, r, colour, *, highlight=True):
    # Omit duplicated join vertices introduced by adjoining curve samples.
    path=[]
    for pt in pts:
        if not path or pt!=path[-1]: path.append(pt)
    p.line(path,INK,2*r+2.5)
    p.line(path,colour,2*r)
    if highlight:
        # Offset the material bands perpendicular to the pipe's centreline,
        # including its vertical runs and elbows. Use existing vector math.
        normals=[]
        for i,q in enumerate(path):
            tangent=unit(sub(path[min(i+1,len(path)-1)],path[max(0,i-1)]))
            normals.append(perp(tangent))
        n=normals[0]
        side=-1 if n[0]+n[1]>=0 else 1
        for f,col,width in ((side*.45,scale(colour,1.22),max(1,r*.18)),
                            (-side*.55,scale(colour,.73),max(1,r*.22))):
            p.line([add(q,mul(n,r*f)) for q,n in zip(path,normals)],col,width)


def collar(p,x,y,r, *, horizontal=True,wide=9):
    if horizontal:
        rect(p,x-wide/2,y-r-5,x+wide/2,y+r+5,IRON,INK,1.1)
        rect(p,x-wide/2+1,y-r-4,x-wide/2+3,y+r+4,IRON_L)
        bolts(p,[(x,y-r-1),(x,y+r+1)],1.7)
    else:
        rect(p,x-r-5,y-wide/2,x+r+5,y+wide/2,IRON,INK,1.1)
        rect(p,x-r-4,y-wide/2+1,x+r+4,y-wide/2+3,IRON_L)
        bolts(p,[(x-r-1,y),(x+r+1,y)],1.7)


def header(p):
    # Continuous steam main, with insulated sections and bolted collars.
    pipe(p,[(16,120),(W-16,120)],22,LAGGING)
    for x in range(52,W-30,112):
        rect(p,x-3,98,x+3,142,(135,132,117),INK,.7)
        rect(p,x-2,99,x,141,(226,218,188))
    for x in (164,460,850,1200,1570,1950,2260):
        rect(p,x-4,CEIL,x+4,93,IRON_D,INK)
        rect(p,x-8,CEIL,x+8,CEIL+7,IRON,INK)
        collar(p,x,120,22,wide=13)
    # Steam flow markers. Flat enamel strips on the insulation.
    for x in (420,1060,1720,2280):
        p.box((x,119),37,9,(94,108,99),IRON_D,.8,r=2)
        label(p,'STEAM',x-4,115,7,GAUGE,True)
        p.line([(x+25,119),(x+32,119)],GAUGE,1.3)
        p.poly([(x+33,119),(x+28,116),(x+28,122)],GAUGE,None)
    # Condensate line, rounded offset, with discrete expansion joints.
    pts=[(16,200),(572,200)]+bezier((572,200),(604,200),(616,240),(652,240),n=20)+[(W-16,240)]
    pipe(p,pts,12,IRON)
    for x in (90,300,540): collar(p,x,200,12)
    for x in (680,1000,1200,1540,1900,2260): collar(p,x,240,12)
    for x,y in ((300,200),(1040,240),(1960,240)):
        rect(p,x-4,y-14,x+4,y-26,IRON_D,INK)
        rect(p,x-8,y-28,x+8,y-23,IRON_L,INK)


def wheel(p,x,y,r,colour):
    # Actual open handwheel; the wall and plumbing show through.
    pts=[(x+r*math.cos(math.tau*i/80),y+r*math.sin(math.tau*i/80)) for i in range(80)]
    rim=min(6,max(2,r*.15))
    p.line(pts,INK,rim+2,True)
    p.line(pts,colour,rim,True)
    for i in range(5):
        a=math.tau*i/5+.35
        end=(x+(r-3)*math.cos(a),y+(r-3)*math.sin(a))
        p.line([(x,y),end],INK,min(6,max(2.3,r*.13)))
        p.line([(x,y),end],colour,min(3.7,max(1.3,r*.08)))
    p.disk((x,y),min(11,r*.25),colour,INK,1.3)
    p.disk((x,y),min(5,r*.12),BRASS_L,INK,.8)
    p.bolt((x,y),min(2.5,r*.06),IRON_L)


def gauge(p,x,y,r,red=False):
    p.disk((x,y),r,INK,None)
    p.disk((x,y),r-1.8,BRASS,None)
    p.disk((x,y),r-5,GAUGE,IRON_D,1)
    for i in range(13):
        a=math.radians(140+260*i/12)
        rr=r-7
        ll=4 if i%3==0 else 2.4
        col=RED if i>=10 else IRON_D
        p.line([(x+(rr-ll)*math.cos(a),y+(rr-ll)*math.sin(a)),(x+rr*math.cos(a),y+rr*math.sin(a))],col,1.2)
    a=math.radians(365 if red else 230)
    p.line([(x-4*math.cos(a),y-4*math.sin(a)),(x+(r-9)*math.cos(a),y+(r-9)*math.sin(a))],RED if red else INK,1.8)
    p.disk((x,y),2.7,BRASS,INK,.8)
    label(p,'PSI',x,y+r*.25,5,IRON_D,True)


def west_equipment(p):
    # Large regulating valve. The bonnet and stem are genuinely connected.
    wx,wy=300,280
    p.box((wx,200),26,24,IRON,INK,2,r=9)
    for dx in (-25,25): collar(p,wx+dx,200,14,wide=9)
    rect(p,wx-12,220,wx+12,237,BRASS,INK,1.4)
    rect(p,wx-4,235,wx+4,wy,IRON_L,INK,1.2)
    wheel(p,wx,wy,44,RED)
    # Small pressure takeoff on the return line.
    pipe(p,[(384,200),(384,165)],3.5,BRASS)
    gauge(p,384,158,18)
    # A pump and its electric motor on foundations below the west catwalk.
    # Their profiles are below the shaft ladder and clear of the door.
    for x in (220,500):
        rect(p,x-48,FLOOR-12,x+48,FLOOR,IRON_D,INK,1.4)
        bolts(p,[(x-35,FLOOR-6),(x+35,FLOOR-6)],2)
    pipe(p,[(16,852),(142,852),(142,810),(230,810)],12,PATINA)
    collar(p,90,852,12)
    # Rounded volute and discharge neck; the motor and coupling remain
    # separate mechanical forms, not a single rectangular machine.
    contour=(bezier((215,902),(195,879),(205,839),(236,827),n=24)
             +bezier((236,827),(269,815),(311,823),(324,848),n=24)
             +bezier((324,848),(338,869),(324,896),(304,902),n=24))
    p.poly(contour,PATINA,INK,2.5)
    p.line(bezier((215,862),(219,839),(258,829),(291,837),n=24),PATINA_L,2.5)
    rect(p,218,897,314,913,IRON_D,INK,1.3)
    bolts(p,[(230,906),(302,906)],2)
    p.disk((243,864),34,IRON_D,INK,2)
    p.disk((243,864),27,PATINA_L,INK,1.3)
    bolts(p,[(243+24*math.cos(a),864+24*math.sin(a)) for a in [math.tau*i/8 for i in range(8)]],2.1)
    p.disk((243,864),9,IRON,INK,1.4)
    pipe(p,[(243,830),(243,806),(243,752),(345,752),(345,710)],10,PATINA)
    collar(p,243,798,10,horizontal=False)
    collar(p,304,752,10)
    p.box((344,707),18,16,IRON,INK,1.5,r=5)
    wheel(p,344,685,15,RED)
    pipe(p,[(345,691),(345,550),(477,550),(477,240)],9,IRON)
    collar(p,477,290,9,horizontal=False)
    # Motor, rotor shaft, cooling fins and junction box.
    rect(p,337,858,443,875,IRON_D,INK)
    for xx in (350,414): collar(p,xx,867,9,wide=9)
    p.box((491,865),55,38,IRON,INK,2.3,r=12)
    p.box((490,861),46,29,(117,132,129),INK,1.0,r=6)
    for xx in range(454,527,9):
        rect(p,xx,836,xx+3,885,IRON_D)
        rect(p,xx,836,xx+1,883,IRON_L)
    p.box((498,824),23,11,IRON_D,INK,1.2,r=2)
    bolts(p,[(481,824),(515,824)],1.6)
    plate(p,467,891,519,904,'P-01',h=6)
    pipe(p,[(520,822),(548,822),(548,728)],4,IRON_D)
    # Wall-mounted switchboard, conduit and instruments; no new ledge.
    p.box((570,660),52,65,(78,89,87),INK,2,r=4)
    p.box((570,640),43,36,(115,128,121),IRON_D,1.5,r=3)
    for xx in (550,590): gauge(p,xx,630,14)
    for xx in (548,570,592):
        p.disk((xx,658),5,IRON_D,INK,.8)
        p.disk((xx,658),3.2,(124,205,143) if xx!=592 else (230,184,76),None)
    p.box((570,698),29,15,IRON_D,INK,1,r=2)
    p.line([(550,704),(566,688)],ALLOY,4)
    p.disk((550,704),4,BRASS,INK)
    p.disk((566,688),4,RED,INK)
    plate(p,535,673,605,685,'FEED',h=7)
    bolts(p,[(x,y) for x in (524,616) for y in (601,719)],1.9)
    pipe(p,[(570,595),(570,466),(570,449),(600,449),(600,240)],4,IRON_D)
    # The original stoker's tool board, with the missing spanner retained.
    p.box((1030,560),130,60,OAK_DARK,INK,2,r=3)
    rect(p,908,507,1152,613,(135,98,66),INK,.8)
    for xx in range(916,1151,12):
        for yy in range(516,610,12): p.disk((xx,yy),.7,(84,64,48),None)
    label(p,'TOOLS',1030,510,8,GAUGE,True)
    for i,xx in enumerate(range(928,1141,34)):
        y0=534; y1=590+(i%3)*6; missing=i==3
        col=(78,57,43) if missing else IRON_L
        p.line([(xx,y0+10),(xx,y1-8)],INK if not missing else col,6)
        p.line([(xx,y0+10),(xx,y1-8)],col,3.6)
        p.line([(xx-6,y0-4),(xx-6,y0+3),(xx,y0+9),(xx+6,y0+3),(xx+6,y0-4)],col,4)
        if not missing:
            pts=[(xx+5*math.cos(math.tau*j/24),y1+5*math.sin(math.tau*j/24)) for j in range(24)]
            p.line(pts,col,3,True)
        p.line([(xx-2,y0-8),(xx+2,y0-8)],BRASS,1.7)
    bolts(p,[(916,508),(1144,508),(916,612),(1144,612)],1.8)


def vessel(p, x0,x1,top,number):
    """Tall background separator drum; its top is not a gameplay ledge."""
    cx=(x0+x1)/2; rx=(x1-x0)/2
    pipe(p,[(cx,120),(cx,top+12)],10,PATINA)
    collar(p,cx,top-22,10,horizontal=False)
    # Curved pressure head into a straight cylindrical wall, viewed side-on.
    crown=bezier((x0,top+36),(x0,top-4),(x1,top-4),(x1,top+36),n=36)
    silhouette=[(x0,FLOOR)]+crown+[(x1,FLOOR)]
    p.poly(silhouette,(66,94,87),INK,2.6)
    # Use quiet graduated bands confined inside the pressure shell. This is
    # material shading in a side elevation, not an added perspective plane.
    for x in range(x0+5,x1-4,3):
        u=(x-x0)/(x1-x0)
        v=math.sqrt(max(0,1-((u-.5)/.5)**2))
        sy=top+36-28*v+4
        strength=.68*math.exp(-((u-.28)/.25)**2)
        col=mix((59,85,79),(102,136,118),strength)
        rect(p,x,sy,min(x+3,x1-4),FLOOR-1,col)
    p.line(bezier((x0+9,top+29),(x0+36,top+5),(cx-18,top+4),(cx+12,top+7),n=30),(121,149,132),1.8)
    for y in range(top+76,FLOOR-20,104):
        rect(p,x0+2,y,x1-2,y+12,(77,102,93),INK,.9)
        p.line([(x0+4,y+2),(x1-4,y+2)],(128,148,133),1.4)
        bolts(p,[(x,y+6) for x in range(x0+12,x1-6,20)],1.8)
    # Flanged manway and water-level sight glass.
    p.oval((cx,340),36,24,IRON_D,INK,2)
    p.oval((cx,340),29,17,IRON,INK,1.3)
    for a in range(0,360,45):
        t=math.radians(a); p.bolt((cx+32*math.cos(t),340+20*math.sin(t)),2.2,ALLOY)
    p.box((cx+3,340),12,4,BRASS,INK,1,r=2)
    x=x0+18
    rect(p,x-5,450,x+5,544,IRON_D,INK)
    rect(p,x-2,455,x+2,539,(184,208,188))
    rect(p,x-2,495,x+2,539,(105,166,150))
    for y in range(458,540,12): p.line([(x+7,y),(x+11,y)],GAUGE,1)
    for y in (450,544): collar(p,x,y,5,horizontal=False,wide=7)
    plate(p,cx-46,top+47,cx+46,top+65,'DRUM '+number,h=8)
    # Bottom blowdown and bolted feet remain behind the walkable foreground.
    for xx in (x0+18,x1-18):
        rect(p,xx-15,FLOOR-18,xx+15,FLOOR,IRON_D,INK,1)
        bolts(p,[(xx-10,FLOOR-7),(xx+10,FLOOR-7)],1.8)


def boiler(p,x0,x1,top,red):
    """The original two walkable tops remain exactly at y=top."""
    cx=(x0+x1)/2
    # Compact cast iron firebox and copper-jacketed pressure vessel. The
    # flat cap is the existing platform, not a new rounded collision surface.
    p.poly([(x0+8,FLOOR),(x0,top+20),(x0+8,top+8),(x1-8,top+8),(x1,top+20),(x1-8,FLOOR)],PATINA,INK,2.2)
    rect(p,x0+10,top+18,x0+37,FLOOR-4,PATINA_L)
    rect(p,x1-30,top+18,x1-10,FLOOR-4,(53,89,81))
    for y in (top+22,top+100):
        rect(p,x0+3,y,x1-3,y+9,IRON_D,INK,1)
        rect(p,x0+5,y+1,x1-5,y+3,IRON_L)
        bolts(p,[(x,y+5) for x in range(x0+13,x1-6,18)],1.8)
    rect(p,x0,top,x1,top+10,IRON,INK,1.3)
    rect(p,x0+1,top,x1-1,top+2,ALLOY)
    # Front fire door with a recessed firebox opening and curved flames.
    fy=FLOOR-48
    p.box((cx,fy),48,37,IRON_D,INK,2.5,r=10)
    p.box((cx,fy-1),38,26,(45,32,28),BRASS,1.8,r=6)
    for i in range(5):
        x=cx-28+i*14
        h=12+(i*7)%20
        # Each flame has a curved, tapered tip and a hot inner core.
        flame=bezier((x-9,fy+23),(x-14,fy+2),(x+8,fy+7),(x+2,fy+18-h),n=14)+bezier((x+2,fy+18-h),(x+22,fy+12),(x+10,fy+22),(x+8,fy+23),n=14)
        p.poly(flame,FIRE,None)
        p.poly([(x-3,fy+22),(x+1,fy+9),(x+5,fy+22)],(255,215,111),None)
    for xx in (cx-27,cx-9,cx+9,cx+27):
        p.line([(xx,fy-23),(xx,fy+23)],IRON_D,3)
        p.line([(xx-1,fy-22),(xx-1,fy+22)],IRON,1)
    bolts(p,[(x,y) for x in (cx-40,cx+40) for y in (fy-28,fy+28)],2.5)
    p.box((cx-46,fy-8),6,10,IRON,INK,1,r=2)
    p.box((cx+46,fy),6,12,IRON,INK,1,r=2)
    p.line([(cx+47,fy),(cx+60,fy-7)],BRASS,4.5)
    # Pressure gauge does not overlap the fire door. The red-zone joke is
    # readable on a separate enamel placard and the original map sign.
    gx=x1-27
    pipe(p,[(gx,top+69),(gx,top+50)],3,BRASS)
    gauge(p,gx,top+47,19,red)
    if red: plate(p,x1-47,top+70,x1-7,top+84,'FINE',colour=RED,h=7)
    else: plate(p,x1-47,top+70,x1-7,top+84,'OK',h=7)
    plate(p,x0+6,top+34,x0+48,top+47,'02' if red else '01',h=7)
    # Service connections emerge below the walkable top.
    p.box((x0+24,top+82),13,14,IRON,INK,1.5,r=4)
    wheel(p,x0+24,top+82,10,RED)
    rect(p,x0+7,FLOOR-9,x1-7,FLOOR,IRON_D,INK,1.2)


def deck(p,x0,x1,y,opening=None):
    # The first drawn pixel of the deck is exactly the authored walk height.
    rect(p,x0,y,x1,y+12,IRON_D,INK,1.1)
    rect(p,x0,y,x1,y+2,ALLOY)
    for x in range(x0+5,x1-5,17):
        rect(p,x,y+4,min(x+11,x1-1),y+9,(35,45,46))
    for x in range(x0+18,x1-12,100): p.bolt((x,y+7),1.5,IRON_L)
    # Triangulated, load-bearing brackets rather than floating diagonals.
    for x in range(x0+30,x1-34,152):
        rect(p,x-3,y+12,x+4,y+52,IRON_D,INK,1)
        p.poly([(x,y+49),(x+44,y+12),(x+36,y+12),(x,y+38)],IRON,INK,1.2)
        rect(p,x-9,y+42,x+10,y+54,IRON_D,INK,1)
        bolts(p,[(x-5,y+47),(x+5,y+47)],1.5)
    rails=((x0,x1),) if opening is None else ((x0,opening[0]),(opening[1],x1))
    for a,b in rails:
        for x in sorted(set([a+2,b-2]+list(range(a+42,b-2,80)))):
            rect(p,x-2,y-34,x+2,y,IRON,INK,.6)
            p.line([(x-1,y-31),(x-1,y-2)],IRON_L,.9)
        rect(p,a,y-34,b,y-29,IRON,INK,.8)
        rect(p,a,y-34,b,y-33,IRON_L)
        rect(p,a,y-17,b,y-15,IRON_D)


def east_equipment(p):
    for x0,x1,num in ((1300,1500,'01'),(2120,2340,'02')):
        vessel(p,x0,x1,204,num)
    # Rising return to the collider, follows the original route.
    pts=[(1960,800),(2070,722)]+bezier((2070,722),(2090,704),(2115,700),(2144,700),n=24)+[(2384,700)]
    pipe(p,pts,14,IRON)
    for xx in (2170,2310): collar(p,xx,700,14)
    # Leave the actual climbable region's ladder to the engine. Its access
    # opening is retained at x2104..2152 in the lower railing.
    # A leaking small branch and its pail, the original scene's visual joke.
    pipe(p,[(1460,240),(1460,270)],4,BRASS)
    # The leak is a static visual hint, rendered as soft translucent vapour
    # rather than a row of opaque discs. Draw only a small local raster.
    ox,oy=1435,264
    local=Paint((100,105),super_scale=p.s,transform=lambda q:(q[0]-ox,q[1]-oy))
    for i in range(6):
        x=1460+5*i; y=275+11*i
        local.oval((x,y),4+i*1.8,5+i*2.1,(216,226,211,max(20,120-i*17)),None)
    px,py=p.transform((ox,oy))
    dest=(round(px*p.s),round(py*p.s))
    if dest[0]<p.image.width and dest[0]+local.image.width>0:
        vapour=local.image.filter(ImageFilter.GaussianBlur(2*p.s))
        p.image.alpha_composite(vapour,dest=dest)
    p.poly([(1444,FLOOR-29),(1476,FLOOR-29),(1472,FLOOR-1),(1448,FLOOR-1)],IRON,INK,1.6)
    p.oval((1460,FLOOR-29),17,5,IRON_L,INK,1.1)
    p.oval((1460,FLOOR-29),13,3,(70,105,108),None)
    p.line(bezier((1444,FLOOR-29),(1436,FLOOR-51),(1484,FLOOR-51),(1476,FLOOR-29),n=20),IRON_D,1.8)
    # Insulated circulation headers feeding the low boilers. The pipework
    # and labels stay behind the existing platforms and sign locations.
    for x in (1180,1860):
        pipe(p,[(x,240),(x,800)],8,IRON)
        collar(p,x,580,8,horizontal=False)
        p.box((x,730),17,15,PATINA,INK,1.2,r=4)
        wheel(p,x,730,12,RED)


def plant(c, k):
    p=canvas(c)
    masonry(p)
    header(p)
    west_equipment(p)
    east_equipment(p)
    for x0,x1,top in WALKS[3:]: boiler(p,x0,x1,top,x0==1760)
    deck(p,*WALKS[0],opening=UPPER_RAIL_OPENING)
    deck(p,*WALKS[1])
    deck(p,*WALKS[2],opening=LOWER_RAIL_OPENING)
    for step in RETURN_STEPS: deck(p,*step)
    # The breakable door is its own target, placed separately in the level.
    # A recessed passage here, rather than painting a second unbreakable door.
    rect(p,16,DOOR[2],48,FLOOR,(54,46,41))
    commit(c,p)


def manhole(c, k):
    x0,x1=MANHOLE
    # Preserve the original sparse silhouette and subpixel alpha coverage.
    sh=c.mask(box(x0,STREET,x1,QUAD_H))
    c.put(sh,(40,40,44))
    c.tone(sh*np.clip((c.y-STREET)/80,0,1),-.6)
    c.put(c.mask(lambda p:[p.rect(x,STREET-4,x+10,STREET+4) for x in (x0-10,x1)]),(150,150,146))
    cover=c.mask(lambda p:p.ellipse(x1+26,STREET-18,8,18))
    c.put(cover,IRON)
    p=canvas(c)
    for y in range(STREET,QUAD_H,2):
        u=min(1,(y-STREET)/72)
        rect(p,x0,y,x1,min(QUAD_H,y+2),mix((55,62,64),(19,25,28),u))
    for x in (x0,x1-4): rect(p,x,STREET,x+4,QUAD_H,(78,84,84))
    for y in range(STREET+5,QUAD_H,20):
        p.line([(x0+1,y),(x0+4,y)],IRON_L,.9)
        p.line([(x1-4,y),(x1-1,y)],IRON_L,.9)
    for x in (x0-10,x1):
        rect(p,x,STREET-4,x+10,STREET+4,IRON,INK,.8)
        p.line([(x+1,STREET-3),(x+9,STREET-3)],IRON_L,1)
    x=x1+26; y=STREET-18
    p.oval((x,y),8,18,IRON_D,INK,1)
    p.oval((x,y),6.3,15.8,IRON,IRON_L,.9)
    for dy in range(-12,13,4):
        half=4.9*math.sqrt(max(0,1-(dy/15)**2))
        p.line([(x-half,y+dy),(x+half,y+dy)],IRON_D,1.4)
        p.line([(x-half,y+dy-1),(x+half,y+dy-1)],IRON_L,.65)
    p.line([(x-2,y-3),(x+2,y-3)],INK,2)
    p.line([(x-2,y+7),(x+2,y+7)],INK,2)
    commit(c,p,retain_alpha=True)


def bricked_door(c,k):
    p=canvas(c); x0,x1,y0=DOOR
    rect(p,x0,y0,x1,FLOOR,(90,66,55))
    for j,y in enumerate(range(y0,FLOOR,14)):
        for x in range(x0-(8 if j%2 else 0),x1,16):
            a,b=max(x0,x+1),min(x1,x+15)
            if b<=a: continue
            col=(140+(j*7+x)%13,94+(j*5)%10,76+(j*3)%8)
            rect(p,a,y+1,b,min(y+13,FLOOR),col)
            p.line([(a+.6,y+2),(b-.6,y+2)],scale(col,1.16),.7)
    crack=[(x0+22,y0),(x0+19,y0+13),(x0+11,y0+29),(x0+17,y0+45),(x0+25,y0+62),(x0+14,y0+80),(x0+9,y0+92),(x0+18,FLOOR)]
    p.line(crack,(190,137,103),4.4)
    p.line(crack,(41,31,28),2.1)
    for q in [[(x0+11,y0+29),(x0+5,y0+33),(x0,y0+41)],[(x0+25,y0+62),(x0+29,y0+59),(x1,y0+67)],[(x0+14,y0+80),(x0+23,y0+86),(x1,y0+86)]]:
        p.line(q,(54,41,36),1.3)
    commit(c,p)


def first_lab(c,k):
    """The cellar: its plaster, the old wiring on it and the way back east."""
    p=canvas(c); g=LAB_FLOOR
    # An old plastered cellar, with the earlier generation of wiring still
    # attached to its wall. Keep the chest and the authored sign areas clear.
    for y in range(16,g,4):
        col=mix((154,143,122),(209,193,157),min(1,y/260))
        col=mix(col,(175,156,126),max(0,(y-370)/(g-370))*.35)
        # Broad lamp illumination is a subtle surface treatment, not a cast
        # shadow or geometry. Keep the wall quiet around the historical notes.
        for x in range(16,LAB_W-16,12):
            light=math.exp(-((x-320)/180)**2-((y-175)/210)**2)
            rect(p,x,y,min(x+12,LAB_W-16),min(g,y+4),mix(col,(245,222,175),.25*light))
    rect(p,16,16,LAB_W-16,LAB_CEIL,IRON_D)
    rect(p,16,LAB_CEIL-5,LAB_W-16,LAB_CEIL,IRON)
    bolts(p,[(x,LAB_CEIL-15) for x in range(30,LAB_W-20,28)],1.8)
    rect(p,16,g-18,LAB_W-16,g,(138,113,88))
    p.line([(16,g-18),(LAB_W-16,g-18)],(182,150,109),1.8)
    for x in (48,568):
        p.line([(x,LAB_CEIL),(x,LAB_FLOOR-18)],(168,146,116),2)
        p.line([(x+2,LAB_CEIL),(x+2,LAB_FLOOR-18)],(222,203,168),1)
    # Small traces of the older plaster and exposed conduit.
    for pts in (((48,330),(56,338),(53,349),(65,357)),
                ((562,344),(550,352),(553,364),(542,372)),
                ((91,445),(98,438),(105,440))):
        p.line(pts,(164,146,116),.85)
    p.line([(320,48),(320,57),(410,57),(410,82)],IRON_D,2)
    p.box((410,85),6,5,IRON,INK,.8,r=1)
    # East passage, exactly where it was before.
    rect(p,580,g-108,LAB_W-16,g,OAK_DARK,INK,1.5)
    rect(p,588,g-100,LAB_W-16,g,(57,49,44))
    p.line([(583,g),(583,g-104),(LAB_W-16,g-104)],(173,131,86),1.5)
    commit(c,p)


def lab_bulb(c,k):
    """The bare lamp, the cellar's only light fitting."""
    p=canvas(c); g=LAB_FLOOR
    # The bare lamp is still the original cellar's only light fitting.
    p.line([(320,LAB_CEIL),(320,137)],IRON_D,2)
    p.box((320,139),6,7,BRASS,INK,1,r=2)
    p.oval((320,152),8,12,(255,239,181),BRASS,1)
    p.line([(317,145),(317,158)],(255,250,221),1.7)
    commit(c,p)


def lab_chalkboard(c,k):
    """The two coils of the first experiment, one with an iron core."""
    p=canvas(c); g=LAB_FLOOR
    # Chalkboard: the two historical coil diagrams, with core and annotations.
    rect(p,80,150,300,290,OAK_DARK,INK,2)
    rect(p,86,156,294,284,OAK,INK,1)
    rect(p,90,160,290,280,BOARD,INK,1.2)
    p.line([(91,161),(289,161)],(100,113,99),1)
    for y in (192,244):
        p.line([(109,y),(134,y)],CHALK,1)
        p.line([(240,y),(268,y)],CHALK,1)
        for i in range(7):
            x=135+15*i
            q=bezier((x,y+9),(x-7,y-24),(x+20,y-24),(x+15,y+9),n=22)
            p.line(q,CHALK,1.1)
        p.line([(109,y+17),(268,y+17)],(144,159,145),.7)
    p.line([(132,230),(244,230)],(171,186,170),2.4)
    p.line([(132,254),(244,254)],(171,186,170),2.4)
    p.line([(125,209),(248,174)],(211,137,117),1.7)
    label(p,'AIR CORE',112,167,6,CHALK)
    label(p,'IRON CORE',112,217,6,CHALK)
    label(p,'N',259,232,7,CHALK)
    rect(p,84,283,296,290,OAK,INK,1.0)
    p.line([(250,285),(261,285)],CHALK,2)
    p.box((274,285),9,2.8,(145,116,77),INK,.7,r=1)
    commit(c,p)


def lab_notice(c,k):
    """The hand-lettered notice."""
    p=canvas(c); g=LAB_FLOOR
    # Original hand-lettered notice.
    rect(p,400,200,560,240,PAPER,(126,104,76),1.3)
    bolts(p,[(407,207),(553,207)],1.3)
    label(p,'DO NOT THROW AWAY',480,215,10,RED,True)
    commit(c,p)


def lab_sheet(c,k):
    """A tacked experiment sheet, placed three times."""
    p=canvas(c); g=LAB_FLOOR
    for xx,yy in ((358,273),):
        p.poly([(xx,yy),(xx+53,yy+2),(xx+51,yy+48),(xx-1,yy+46)],(221,208,170),(155,131,92),1.0)
        p.disk((xx+25,yy+3),1.5,RED,None)
        for j in range(3): p.line([(xx+5,yy+9+j*5),(xx+44-j*3,yy+9+j*5)],(128,121,98),.8)
        p.line([(xx+7,yy+36),(xx+15,yy+30),(xx+23,yy+34),(xx+35,yy+21),(xx+43,yy+28)],(110,126,115),1.1)
    commit(c,p)


def lab_camp_bed(c,k):
    """The camp bed (walk surface y 480)."""
    p=canvas(c); g=LAB_FLOOR
    # Original camp bed (walk surface y=480): pillow and rolled blanket
    # sit at or below that surface, so its collision stays intuitive.
    a,b,top=64,224,480
    rect(p,a,top,b,top+8,(104,124,95),INK,1.6)
    rect(p,a+1,top,b-1,top+2,(177,180,141))
    p.poly([(a+8,top+7),(a+14,top+7),(a+40,g),(a+35,g)],IRON,INK,1)
    p.poly([(b-8,top+7),(b-14,top+7),(b-40,g),(b-35,g)],IRON,INK,1)
    p.line([(a+16,top+10),(b-32,g-3)],IRON_D,1.9)
    p.line([(b-16,top+10),(a+32,g-3)],IRON_D,1.9)
    p.box((a+28,top-3),24,4,(233,219,182),OAK_DARK,1,r=3)
    p.box((b-24,top-3),19,4,(111,142,118),INK,.8,r=2)
    for xx in (a+15,b-15): p.bolt((xx,top+5),1.7,ALLOY)
    commit(c,p)


def lab_cabinet(c,k):
    """The sample cabinet; the grant chest stands on it (walk surface y 416)."""
    p=canvas(c); g=LAB_FLOOR
    # The sample cabinet. No clutter on its top, which holds the grant chest.
    a,b,top=240,336,416
    rect(p,a,top,b,g,OAK_DARK,INK,1.6)
    rect(p,a,top,b,top+5,OAK,INK,1)
    p.line([(a+1,top),(b-1,top)],(191,148,97),1.5)
    for j,y in enumerate(range(top+10,g-14,23)):
        rect(p,a+7,y,b-7,y+19,OAK,INK,1)
        rect(p,a+9,y+2,b-9,y+4,(169,121,74))
        p.box(((a+b)/2,y+7),15,4,BRASS,INK,.8,r=1)
        label(p,'0'+str(j+1),(a+b)/2,y+5,4,INK,True)
        p.line([(a+40,y+14),(b-40,y+14)],BRASS_L,2.5)
        for x in (a+39,b-39): p.disk((x,y+14),2,BRASS,INK,.6)
    commit(c,p)


def lab_workbench(c,k):
    """The kitchen table the work was done on (walk surface y 448)."""
    p=canvas(c); g=LAB_FLOOR
    # Original kitchen workbench. The top remains y=448.
    a,b,top=352,560,448
    for x in (a+12,b-16):
        rect(p,x,top+8,x+8,g,OAK_DARK,INK,1.2)
        rect(p,x,top+9,x+2,g,(169,118,72))
    rect(p,a+18,g-16,b-13,g-10,OAK_DARK,INK,1.1)
    rect(p,a,top,b,top+8,OAK,INK,1.4)
    rect(p,a+1,top,b-1,top+2,(194,151,99))
    for xx in (a+16,b-16): p.bolt((xx,top+5),1.3,BRASS)
    commit(c,p)


def lab_kettle(c,k):
    """The kettle."""
    p=canvas(c); g=LAB_FLOOR
    top=448
    # Kettle: spout, lid, separate handle and a curved enamel body.
    x=386
    p.line(bezier((x-12,top-22),(x-23,top-46),(x+21,top-46),(x+13,top-22),n=24),IRON_D,4.3)
    p.poly(bezier((x-17,top-2),(x-29,top-26),(x-11,top-31),(x,top-30),n=20)+bezier((x,top-30),(x+18,top-31),(x+28,top-19),(x+17,top-2),n=20),IRON_L,INK,1.4)
    p.poly([(x+12,top-19),(x+28,top-27),(x+31,top-23),(x+20,top-8)],IRON,INK,1.2)
    p.line([(x+16,top-19),(x+29,top-25)],ALLOY,1.2)
    p.oval((x,top-30),10,3,IRON,INK,.9)
    p.box((x,top-34),3,2,IRON_D,INK,.7,r=1)
    p.line([(x-14,top-8),(x-16,top-16),(x-11,top-23)],ALLOY,1.4)
    commit(c,p)


def lab_coil_jar(c,k):
    """The first coil in a jam jar, wired to its two terminals."""
    p=canvas(c); g=LAB_FLOOR
    top=448
    # First coil in a jam jar. Clear glass, copper winding and binding posts.
    x=480; jtop=top-46
    p.box((x,top-22),18,21,(183,194,176),IRON,1.1,r=5)
    p.box((x,top-22),14,18,(138,164,148),None,r=4)
    rect(p,x-4,top-39,x+4,top-5,(66,78,77),INK,.7)
    for yy in range(top-37,top-7,4):
        p.oval((x,yy),11,3.2,COPPER,INK,.7)
        p.oval((x,yy-1),9,1.5,(198,132,82),None)
    p.line([(x-13,jtop+6),(x-13,top-7)],(226,239,215),1.4)
    p.line([(x+13,jtop+7),(x+13,top-8)],(102,136,128),1.2)
    p.box((x,jtop+2),23,4,RED,INK,1,r=1.5)
    for xx in (x-8,x+8):
        rect(p,xx-2,jtop-4,xx+2,jtop,BRASS,INK,.7)
        p.disk((xx,jtop-4),2.1,BRASS_L,INK,.7)
    p.line(bezier((x-8,jtop-4),(x-20,jtop-20),(442,top-17),(442,top-9),n=20),RED,1.7)
    p.line(bezier((x+8,jtop-4),(x+32,jtop-20),(532,top-22),(532,top-8),n=20),IRON_D,1.7)
    p.box((442,top-7),8,6,IRON_D,INK,.8,r=1)
    p.box((532,top-6),9,5,BRASS,INK,.8,r=1)
    commit(c,p)


def lab_notebook(c,k):
    """A notebook with its pencil."""
    p=canvas(c); g=LAB_FLOOR
    top=448
    # A notebook and loose pencil on the same bench.
    p.poly([(411,top-2),(432,top-2),(437,top-8),(415,top-8)],PAPER,OAK_DARK,.8)
    p.line([(423,top-6),(423,top-2)],OAK_DARK,.7)
    p.line([(412,top-9),(431,top-10)],BRASS,1.4)
    commit(c,p)


PIECES: Dict[str, Piece] = {
    'quad_manhole': Piece((MANHOLE[0]-10,STREET-40,MANHOLE[1]+36,QUAD_H),manhole),
    'plant_west': Piece((16,16,1200,FLOOR),plant),
    'plant_east': Piece((1200,16,W-16,FLOOR),plant),
    'plant_bricked_door': Piece((DOOR[0],DOOR[2],DOOR[1],FLOOR),bricked_door),
    'first_lab_room': Piece((16,16,LAB_W-16,LAB_FLOOR),first_lab),
    'first_lab_bulb': Piece((308,48,332,168),lab_bulb),
    'first_lab_chalkboard': Piece((76,146,304,294),lab_chalkboard),
    'first_lab_notice': Piece((396,196,564,244),lab_notice),
    'first_lab_sheet': Piece((354,270,414,324),lab_sheet),
    'first_lab_camp_bed': Piece((60,470,228,LAB_FLOOR),lab_camp_bed),
    'first_lab_cabinet': Piece((236,412,340,LAB_FLOOR),lab_cabinet),
    'first_lab_workbench': Piece((348,444,564,LAB_FLOOR),lab_workbench),
    'first_lab_kettle': Piece((354,398,422,450),lab_kettle),
    'first_lab_coil_jar': Piece((432,392,546,450),lab_coil_jar),
    'first_lab_notebook': Piece((408,434,440,450),lab_notebook),
}
TARGETS=targets(PIECES,PAL)
__all__=['PIECES','TARGETS']
