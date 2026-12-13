"""Commercial kitchen equipment and modular restaurant infrastructure.

Ordinary static scenery uses the existing restaurant oblique projection and
material painters. Matching machine states keep their frame and registration;
removable accessories are also available as standalone props. These are art
states, not an implementation of cooking, doors, or machine motion.
"""
from functools import lru_cache, partial
from math import cos, pi, sin
from random import Random

from PIL import Image

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from .noodle_restaurant import (p, solid, leg, arc, paint, oval, rounded,
                                stroke, STEEL, IRON, TEAL, CREAM, RED, WOOD,
                                MAPLE, INK, GOLD)
from ._scenery_surface_art import curve, clipped

RUBBER = ('#252c31', '#404950', '#68747a', '#a5aeab')
CHROME = ('#44525d', '#899da8', '#cbdde0', '#f8fff8')
ENAMEL = ('#613136', '#9b423e', '#cb6454', '#f6ab82')
DOUGH = ('#a47d4b', '#cfab72', '#ead19b', '#fff1cb')
AMBER = ('#745025', '#a77832', '#d5a34d', '#f5d887')
INTERIOR = ('#212c31', '#394b51', '#687e82', '#afc1bb')
BLUE = ('#355b6b', '#51859a', '#8db9bc', '#def1e3')


def front(c,x0,x1,h0,h1,pal=STEEL,depth=-.6,seed=0,kind='metal',edge=INK):
    pts=[p(x0,depth,h0),p(x1,depth,h0),p(x1,depth,h1),p(x0,depth,h1)]
    return paint(c,pts,pal,seed,edge,.9,kind)


def housing(c,x0,x1,d0,d1,h0,h1,pal=STEEL,seed=0):
    solid(c,x0,x1,d0,d1,h0,h1,pal)
    front(c,x0+.7,x1-.7,h0+.7,h1-.7,pal,d0-.15,seed)
    c.line([p(x0+1,d0-.2,h1-1),p(x1-1,d0-.2,h1-1)],pal[3],1)


def rimmed_panel(c,x0,x1,h0,h1,pal=STEEL,depth=-1,seed=0):
    front(c,x0,x1,h0,h1,pal,depth,seed)
    c.line([p(x0+1,depth-.1,h0+1),p(x1-1,depth-.1,h0+1)],pal[0],1.)
    c.line([p(x0+1,depth-.1,h1-1),p(x1-1,depth-.1,h1-1)],pal[3],1.)


def fastener(c,x,d,h,r=1.6):
    c.bolt(p(x,d,h),r,STEEL[2])


def knob(c,x,d,h,r=4.3,lit=False):
    a,b=p(x,d,h)
    c.disk((a,b),r+1,IRON[0],INK,.7)
    oval(c,a,b,r,r,STEEL,3,width=.6,kind='metal')
    c.line([(a,b),(a+1.4,b-r*.7)],IRON[0],1.2)
    if lit: c.disk((a,b-r-3),1.3,'#efab50',INK,.45)


def switch(c,x,d,h,on=True):
    a,b=p(x,d,h)
    c.box((a,b),3.4,3.8,IRON[0],INK,.6,r=1.1)
    c.box((a,b),2.3,2.5,'#a7d87c' if on else '#d68162',None,r=.8)


def vents(c,x0,x1,h0,h1,depth=-.8,rows=4):
    for i in range(rows):
        h=h0+(h1-h0)*i/max(1,rows-1)
        c.line([p(x0,depth,h),p(x1,depth,h)],STEEL[3],2.1)
        c.line([p(x0,depth-.1,h+.6),p(x1,depth-.1,h+.6)],IRON[0],1.5)


def handle(c,x0,x1,h,d=-2):
    stroke(c,[p(x0,d+.8,h+1),p(x0,d-3,h),p(x1,d-3,h),p(x1,d+.8,h+1)],CHROME,3.2)


def foot(c,x,d,h=7,w=8):
    solid(c,x-w/2,x+w/2,d,d+7,0,h,RUBBER)


def caster(c,x,d):
    a,b=p(x,d,4)
    stroke(c,[p(x,d,12),(a,b-1)],STEEL,3.3)
    c.oval((a,b),4.3,4,RUBBER[0],INK,.8)
    c.disk((a,b),1.9,STEEL[1],INK,.5)


def bowl(c,x,y,rx=25,ry=9,height=26,filled=False):
    oval(c,x,y+height-3,rx*.43,ry*.48,IRON,3,kind='metal')
    shell=curve([(x-rx,y),(x-rx*.89,y+height*.45),(x-rx*.6,y+height*.87),
                 (x-rx*.35,y+height),(x+rx*.35,y+height),(x+rx*.6,y+height*.87),
                 (x+rx*.89,y+height*.45),(x+rx,y)],closed=True)
    paint(c,shell,CHROME,4,kind='metal')
    oval(c,x,y,rx,ry,CHROME,5,kind='metal')
    oval(c,x,y,rx-3,ry-2,INTERIOR,6,kind='metal')
    if filled:
        oval(c,x,y+1,rx-5,ry-3,DOUGH,7)
        c.line(curve([(x-rx*.6,y),(x-3,y-4),(x+rx*.43,y-1)]),DOUGH[3],1.1)
    c.line(arc(x,y,rx-1,ry-1,.12,pi-.12),CHROME[3],1.4)


def mixer_accessory(c,kind,x=103,y=100,scale=1.):
    def q(a,b): return (x+a*scale,y+b*scale)
    if kind=='hook':
        pts=curve([q(0,-35),q(0,-18),q(-12,-4),q(-13,12),q(0,23),q(15,14),q(17,5)])
        stroke(c,pts,CHROME,5*scale)
    elif kind=='whisk':
        stroke(c,[q(0,-35),q(0,-15)],CHROME,5*scale)
        for dx in (-19,-11,0,11,19):
            pts=curve([q(0,-17),q(dx*.75,-6),q(dx,11),q(dx*.6,21),q(0,27)])
            stroke(c,pts,CHROME,1.45*scale)
    elif kind=='paddle':
        stroke(c,[q(0,-35),q(0,-11),q(0,25)],CHROME,5*scale)
        stroke(c,[q(0,-17),q(-15,-7),q(-16,18),q(0,26),q(16,18),q(15,-7),q(0,-17)],CHROME,3.8*scale)
        stroke(c,[q(-14,5),q(14,5)],CHROME,3.3*scale)
    else: raise ValueError(kind)
    rounded(c,*q(0,-30),6*scale,5*scale,CHROME,r=2,kind='metal')


def stand_mixer(c,raised=False,attachment='hook'):
    # Cast pedestal, pivot, head, and bowl are authored in the same coordinate system.
    solid(c,-43,36,0,32,1,8,IRON)
    solid(c,-40,33,0,30,8,14,ENAMEL)
    x,y=p(-30,17,46)
    rounded(c,x,y,12,35,ENAMEL,r=9,kind='metal')
    c.line([(x-6,y-29),(x-6,y+24)],ENAMEL[3],1.6)
    bx,by=p(10,11,43)
    # A raised metal receiver supports the removable mixing bowl.
    solid(c,-4,24,6,21,14,23,ENAMEL)
    oval(c,bx,by+27,15,5,IRON,9,kind='metal')
    bowl(c,bx,by,26,10,25,filled=True)
    hx,hy=p(-29,17,83)
    if raised:
        # The hinge stays fixed, and the head, drive shaft, and attachment rotate together.
        def t(a,b): return (hx+a*cos(-.44)-b*sin(-.44),hy+a*sin(-.44)+b*cos(-.44))
        pts=curve([t(-11,-11),t(33,-12),t(56,-8),t(61,0),t(55,11),t(-10,11)],closed=True)
        paint(c,pts,ENAMEL,8,kind='metal')
        stroke(c,[t(45,11),t(45,18)],CHROME,5)
        stroke(c,[t(45,18),t(40,26),t(37,35),t(43,42),t(51,38)],CHROME,3.6)
        c.line([t(2,-8),t(37,-8)],ENAMEL[3],1.35)
    else:
        pts=curve([(hx-12,hy-11),(hx+30,hy-12),(hx+55,hy-8),(hx+62,hy),
                   (hx+54,hy+11),(hx-10,hy+11)],closed=True)
        paint(c,pts,ENAMEL,8,kind='metal')
        c.line([(hx+1,hy-8),(hx+39,hy-8)],ENAMEL[3],1.4)
        stroke(c,[(bx,hy+10),(bx,hy+18)],CHROME,5)
        # Only the visible upper part of the attachment is above the bowl.
        if attachment=='whisk':
            for dx in (-10,-4,4,10): c.line(curve([(bx,hy+16),(bx+dx,by-8),(bx+dx*.7,by)]),STEEL[2],1.7)
        else:
            stroke(c,curve([(bx,hy+16),(bx,by-11),(bx-7,by-2),(bx-2,by+1)]),CHROME,3.6)
    c.disk((hx,hy),5,STEEL[1],INK,.75)
    c.disk((hx-1,hy-1),2.4,STEEL[3],None)
    knob(c,-30,-2,49,3.5)
    c.line([(hx+9,hy+3),(hx+21,hy+3)],STEEL[3],1.0)


def kneader(c,opened=False):
    for x in (-37,37):
        for d in (2,32): foot(c,x,d,6)
    housing(c,-43,43,0,39,6,24,TEAL,8)
    housing(c,-43,-21,0,39,24,87,TEAL,9)
    x,y=p(8,19,53)
    bowl(c,x,y,37,14,29,True)
    housing(c,-44,34,2,38,82,95,TEAL,10)
    knob(c,-34,-1,75,4,True); switch(c,-34,-1,61)
    vents(c,-39,-25,33,44,rows=3)
    stroke(c,[p(10,17,83),p(10,17,68),p(-1,17,60),p(3,17,53),p(14,17,57)],CHROME,4.5)
    if opened:
        # Raised hinged wire guard, still attached to the rear of the bowl.
        a,b=p(8,35,59)
        for dx in (-28,-20,-12,-4,4,12,20,28):
            c.line(curve([(a+dx,b),(a+dx*.88,b-19),(a+dx*.58,b-39)]),STEEL[2],1.5)
        stroke(c,curve([(a-34,b),(a-25,b-30),(a,b-42),(a+25,b-30),(a+34,b)]),CHROME,2.1)
    else:
        for k in range(11):
            a=pi*k/10
            c.line([(x+35*cos(a),y+13*sin(a)),(x+30*cos(a),y-14+7*sin(a))],STEEL[2],1.5)
        stroke(c,arc(x,y,37,14,0,pi),CHROME,2.0)
        stroke(c,arc(x,y-14,32,9,0,pi),CHROME,2.0)
    handle(c,-15,27,16)


def mesh_basket(c,x,y,rx=28,depth=18,h=27,filled=False):
    a=(x-rx,y); b=(x+rx,y); d=(x-rx+depth*.6,y-depth*.36); e=(x+rx+depth*.6,y-depth*.36)
    f=(x-rx+4,y+h); g=(x+rx-4,y+h)
    # Open wire sides. Rear mesh first, then optional contents, front mesh last.
    for i in range(9):
        t=i/8; xx=d[0]+(e[0]-d[0])*t
        c.line([(xx,d[1]),(xx,d[1]+h-2)],STEEL[1],.85)
    for j in range(4):
        yy=d[1]+j*(h-2)/3
        c.line([(d[0],yy),(e[0],yy)],STEEL[1],.85)
    if filled:
        rng=Random(12)
        for i in range(23):
            xx=rng.uniform(x-rx+7,x+rx-4)
            yy=rng.uniform(y-min(8,h*.55),y+min(10,h*.15))
            length=min(11,h*.7)
            pts=[(xx,yy),(xx+3,yy-1),(xx+5,yy+length),(xx+2,yy+length+1)]
            c.poly(pts,DOUGH[2],AMBER[0],.5); c.line([pts[0],pts[3]],DOUGH[3],.55)
    for i in range(10):
        t=i/9; c.line([(a[0]+(b[0]-a[0])*t,y),(f[0]+(g[0]-f[0])*t,y+h)],CHROME[2],.95)
    for j in range(6):
        t=j/5; c.line([(a[0]+4*t,y+h*t),(b[0]-4*t,y+h*t)],STEEL[2],.9)
    for j in range(5):
        t=j/4; c.line([(b[0]+(e[0]-b[0])*t,b[1]+(e[1]-b[1])*t),
                       (g[0]+(e[0]-b[0])*t,g[1]+(e[1]-b[1])*t)],STEEL[1],.9)
    stroke(c,[a,b,e,d,a],CHROME,2.1)
    stroke(c,[a,f,g,b],CHROME,1.6)
    stroke(c,[g,(g[0]+depth*.6,g[1]-depth*.36),e],CHROME,1.5)
    stroke(c,[(b[0]-5,b[1]+1),(b[0]+4,b[1]+4),(b[0]+29,b[1]+4)],CHROME,2.7)
    stroke(c,[(b[0]+14,b[1]+4),(b[0]+34,b[1]+4)],RUBBER,4.2)


def fryer(c,loaded=False,double=False):
    hw=62 if double else 37
    for x in (-hw+7,hw-7):
        for d in (1,34): foot(c,x,d,8)
    housing(c,-hw,hw,0,41,8,66,STEEL,1)
    housing(c,-hw-3,hw+3,-2,44,65,72,CHROME,2)
    # Top well is inset into the projected steel deck, not drawn as a black rectangle on the face.
    wells=[(-hw+8,-4),(4,hw-8)] if double else [(-hw+6,hw-6)]
    for a,b in wells:
        c.poly([p(a,3,72),p(b,3,72),p(b,36,72),p(a,36,72)],IRON[0],INK,1.)
        c.poly([p(a+3,6,71.8),p(b-3,6,71.8),p(b-3,32,71.8),p(a+3,32,71.8)],AMBER[0],GOLD[0],.8)
        c.line([p(a+4,7,72),p(b-4,7,72)],GOLD[2],1.1)
    housing(c,-hw,hw,36,44,72,86,STEEL,3)
    for i,(a,b) in enumerate(wells):
        xx=(a+b)/2
        knob(c,xx,-1,57,4.5,True); switch(c,xx+14,-1,57)
        rimmed_panel(c,a,b,15,47,STEEL,seed=4+i)
        handle(c,xx-9,xx+9,42)
        vents(c,a+5,b-5,20,27,rows=3)
    if loaded:
        x,y=p(-7 if not double else -31,17,77)
        mesh_basket(c,x,y,22 if not double else 18,17,9,True)


def blade(c,x,y,r=28):
    oval(c,x,y,r,r,CHROME,31,kind='metal')
    c.line(arc(x,y,r-2,r-2,pi+.12,2*pi-.12),CHROME[3],1.65)
    c.line(arc(x,y,r-3,r-3,.18,pi-.18),IRON[0],1.)
    oval(c,x,y,r*.55,r*.55,STEEL,32,kind='metal')
    for a in (0,2*pi/3,4*pi/3): fastener_at=(x+r*.32*cos(a),y+r*.32*sin(a)); c.bolt(fastener_at,1.65,STEEL[2])
    c.disk((x,y),r*.16,IRON[1],INK,.7)


def slicer(c):
    solid(c,-47,45,0,35,1,7,RUBBER)
    housing(c,-47,45,0,35,7,18,ENAMEL,6)
    x,y=p(15,16,54)
    pts=curve([(x-30,y+26),(x-31,y-14),(x-20,y-35),(x+8,y-39),(x+31,y-25),(x+36,y+21)],closed=True)
    paint(c,pts,ENAMEL,7,kind='metal')
    blade(c,x,y,28)
    # Canted carriage and pusher, in front of lower blade edge.
    c.poly([p(-43,0,27),p(4,0,36),p(4,26,36),p(-43,26,27)],STEEL[2],INK,1.)
    c.poly([p(-43,0,24),p(4,0,33),p(4,0,36),p(-43,0,27)],STEEL[0],INK,.8)
    for x0 in (-37,-27,-17,-7): c.line([p(x0,2,28+(x0+43)*.19),p(x0,24,28+(x0+43)*.19)],STEEL[3],.8)
    stroke(c,[p(-37,7,28),p(-37,7,64),p(-23,7,64)],CHROME,3.5)
    stroke(c,[p(-23,7,64),p(-9,7,64)],RUBBER,5.)
    knob(c,-25,-1,13,5.)
    switch(c,30,-1,13)


def box_grater(c):
    # Projected taper, punched slots and raised cutting lips.
    x,y=103,111
    pts=[(x-27,y+29),(x+26,y+29),(x+20,y-41),(x-20,y-41)]
    c.poly([(x+26,y+29),(x+42,y+17),(x+34,y-49),(x+20,y-41)],STEEL[0],INK,1)
    paint(c,pts,CHROME,2,kind='metal')
    c.poly([(x-20,y-41),(x+20,y-41),(x+34,y-49),(x-7,y-49)],STEEL[2],INK,1.)
    stroke(c,[(x-10,y-44),(x-10,y-59),(x+5,y-63),(x+16,y-57),(x+16,y-45)],CHROME,4.2)
    for j in range(7):
        yy=y-31+j*8.4
        for i in range(4):
            xx=x-15+i*10+(j%2)*3
            c.oval((xx,yy),2.5,1.65,IRON[0],STEEL[0],.45,angle=-.18)
            c.line(arc(xx,yy,2.7,1.8,.18,pi-.18),CHROME[3],.9)
    for j in range(7):
        yy=y-35+j*8.2; c.line([(x+26,yy),(x+33,yy-4)],IRON[0],1.3)
    c.line([(x-26,y+27),(x+25,y+27)],CHROME[3],1.4)


def mandoline(c):
    # Stand, blade slot, ribbed sliding surface and distinct guard.
    for x in (-37,38): stroke(c,[p(x,10,3),p(x,10,36)],RUBBER,4.4)
    pts=[p(-48,0,20),p(48,0,55),p(48,28,55),p(-48,28,20)]
    paint(c,pts,CHROME,3,kind='metal')
    c.poly([p(-48,0,20),p(48,0,55),p(48,0,49),p(-48,0,14)],IRON[0],INK,.9)
    for i in range(8):
        x=-42+i*12; h=20+(x+48)*35/96
        if abs(x)>7: c.line([p(x,3,h+.3),p(x,25,h+.3)],STEEL[3],1.)
    c.poly([p(-8,2,35),p(8,2,41),p(8,26,41),p(-8,26,35)],IRON[0],INK,.8)
    c.line([p(2,3,39),p(2,25,39)],CHROME[3],2.1)
    xx,yy=p(27,14,56)
    rounded(c,xx,yy,17,8,RED,r=4,kind='shell')
    rounded(c,xx,yy-8,8,5,RED,r=4,kind='shell')
    stroke(c,[p(-47,7,19),p(-58,7,19),p(-58,21,19),p(-47,21,19)],RUBBER,3.5)


def dishwasher(c,opened=False):
    for x in (-42,42):
        for d in (0,35): foot(c,x,d,6)
    housing(c,-49,49,0,43,6,99,STEEL,1)
    housing(c,-51,51,-2,45,97,102,CHROME,2)
    front(c,-44,44,79,93,IRON,seed=3)
    knob(c,-32,-1.5,86,3.8); switch(c,33,-1.5,86)
    a,b=p(0,-1.5,86); c.box((a,b),16,4,'#223638',STEEL[1],.6,r=1.3)
    for i in range(3): c.line([(a-11+i*7,b),(a-7+i*7,b)],'#a6dcb4',1.3)
    if opened:
        front(c,-43,43,12,76,INTERIOR,seed=5)
        for h in (29,52):
            solid(c,-38,38,1,34,h,h+2,STEEL)
            for xx in range(-34,35,9): c.line([p(xx,1,h+2),p(xx,33,h+2)],STEEL[3],.85)
        for xx in range(-30,31,12):
            a,b=p(xx,13,52); c.oval((a,b-10),5,15,CREAM[2],CREAM[0],.6,angle=-.12)
        # Bottom-hinged door projects toward the camera.
        c.poly([p(-43,0,12),p(43,0,12),p(43,-36,12),p(-43,-36,12)],STEEL[2],INK,1)
        c.poly([p(-40,-4,12.5),p(40,-4,12.5),p(40,-32,12.5),p(-40,-32,12.5)],IRON[1],STEEL[0],.8)
        c.line([p(-39,-31,12.6),p(39,-31,12.6)],CHROME[3],1.3)
    else:
        rimmed_panel(c,-43,43,12,76,STEEL,seed=6)
        handle(c,-28,28,67)
        vents(c,-32,32,17,23,rows=3)


def sink_well(c,x0,x1,d0=2,d1=34,h=73):
    c.poly([p(x0,d0,h),p(x1,d0,h),p(x1,d1,h),p(x0,d1,h)],IRON[0],INK,.95)
    pts=[p(x0+4,d0+4,h-6),p(x1-4,d0+4,h-6),p(x1-4,d1-4,h-6),p(x0+4,d1-4,h-6)]
    c.poly(pts,STEEL[1],None)
    c.line([p(x0+1,d0+1,h+.1),p(x1-1,d0+1,h+.1)],CHROME[3],1.5)
    x,y=p((x0+x1)/2,(d0+d1)/2,h-6)
    oval(c,x,y,4.5,2.1,IRON,1,width=.65,kind='metal')
    for dx in (-2,0,2): c.disk((x+dx,y),.5,IRON[0],None)


def faucet(c,x,d,h,spray=False):
    a,b=p(x,d,h)
    oval(c,a,b,6,3,CHROME,1,kind='metal')
    if spray:
        pts=curve([(a,b),(a,b-39),(a+3,b-43),(a+15,b-49),(a+29,b-41),(a+25,b-25)])
        stroke(c,pts,CHROME,3.5)
        for j in range(13): c.line([(a-3,b-5-j*2.5),(a+3,b-6-j*2.5)],IRON[0],.9)
        stroke(c,[(a+25,b-25),(a+22,b-18)],RUBBER,4.5)
        c.line([(a+23,b-18),(a+30,b-13)],STEEL[1],1.8)
    else:
        stroke(c,curve([(a,b),(a,b-18),(a+4,b-24),(a+14,b-24),(a+19,b-15)]),CHROME,3.6)
        stroke(c,[(a+19,b-17),(a+19,b-13)],CHROME,4.3)
    for xx in (-10,10):
        oval(c,a+xx,b,3,1.9,STEEL,2,kind='metal'); stroke(c,[(a+xx-3,b-3),(a+xx+3,b-3)],CHROME,1.7)


def sink(c,kind='single'):
    hw=37 if kind=='single' else 66
    for x in (-hw+5,hw-5):
        for d in (0,34): leg(c,x,d,69,pal=STEEL,w=5)
    stroke(c,[p(-hw+5,1,23),p(hw-5,1,23)],CHROME,2.6)
    housing(c,-hw,hw,0,40,50,72,STEEL,11)
    housing(c,-hw-3,hw+3,-2,42,72,76,CHROME,12)
    solid(c,-hw-3,hw+3,38,42,76,92,STEEL)
    if kind=='single':
        sink_well(c,-hw+5,hw-5,h=76)
        faucet(c,-6,36,77)
    else:
        sink_well(c,-hw+5,-4,h=76)
        if kind=='double': sink_well(c,4,hw-5,h=76)
        else:
            for xx in range(6,hw-5,7): c.line([p(xx,3,76.2),p(xx,35,76.2)],IRON[1],1.2)
        faucet(c,-19,36,77,spray=kind=='spray')
    # Exposed P-trap, behind the front apron and above the lower brace.
    a,b=p(-14,16,50)
    stroke(c,curve([(a,b),(a,b+14),(a+4,b+22),(a+13,b+22),(a+17,b+14),(a+17,b+9),(a+28,b+9)]),CHROME,3.9)


def range_top(c):
    for xx in (-53,53):
        for d in (0,38): foot(c,xx,d,7)
    housing(c,-61,61,0,43,7,69,STEEL,14)
    housing(c,-64,64,-2,45,69,75,CHROME,15)
    for x in (-36,0,36):
        for d in (9,30):
            a,b=p(x,d,75.3)
            oval(c,a,b,15,6,IRON,3,kind='metal')
            oval(c,a,b,8,3.1,RUBBER,4)
            for dx in (-12,12): c.line([(a+dx,b-4),(a+dx*.6,b-1)],STEEL[1],2.5)
            for dy in (-5,5): c.line([(a,b+dy),(a,b+dy*.5)],STEEL[1],2.4)
    for x in (-44,-26,-9,9,26,44): knob(c,x,-1,62,3.7)
    for a,b in ((-55,-2),(2,55)):
        rimmed_panel(c,a,b,12,52,IRON,seed=9)
        front(c,a+5,b-5,20,40,INTERIOR,seed=8)
        handle(c,a+8,b-8,45)
        c.line([p(a+7,-1.4,38),p(b-7,-1.4,38)],STEEL[2],1.)


def deck_oven(c,opened=False):
    for x in (-57,57):
        for d in (0,37): foot(c,x,d,8)
    housing(c,-65,65,0,43,8,98,STEEL,9)
    front(c,47,60,13,94,IRON,seed=10)
    for h in (28,58,82): knob(c,53,-1.5,h,3.8,True)
    for h in (19,56):
        rimmed_panel(c,-59,41,h,h+31,IRON,seed=h)
        if opened and h==56:
            front(c,-55,37,h+3,h+28,INTERIOR,seed=14)
            solid(c,-54,36,2,28,h+6,h+8,AMBER)
            # Visible stone hearth, with scorched front lip.
            c.line([p(-53,-.5,h+8),p(35,-.5,h+8)],DOUGH[2],2.)
            c.poly([p(-59,0,h),p(41,0,h),p(41,-31,h),p(-59,-31,h)],STEEL[1],INK,1.)
            c.poly([p(-55,-4,h+.2),p(37,-4,h+.2),p(37,-27,h+.2),p(-55,-27,h+.2)],IRON[1],STEEL[0],.75)
            c.line([p(-54,-26,h+.3),p(36,-26,h+.3)],CHROME[3],1.2)
        else:
            front(c,-54,36,h+5,h+22,INTERIOR,seed=17)
            c.line([p(-51,-1.2,h+20),p(33,-1.2,h+20)],STEEL[2],1.)
            handle(c,-42,25,h+26)
    vents(c,-54,35,11,14,rows=2)


def oven_hood(c):
    # Ceiling/wall-mounted hood, with a separate underside filter surface.
    solid(c,-65,65,0,37,41,52,STEEL)
    c.poly([p(-65,0,52),p(65,0,52),p(38,8,83),p(-38,8,83)],STEEL[1],INK,1.)
    c.poly([p(65,0,52),p(65,37,52),p(38,37,83),p(38,8,83)],STEEL[0],INK,1.)
    front(c,-38,38,83,101,CHROME,depth=8,seed=5)
    c.poly([p(-61,0,41),p(61,0,41),p(61,34,41),p(-61,34,41)],IRON[0],INK,.8)
    # Front-mounted filter panel is readable in a side-view level.
    for a,b in ((-55,-4),(4,55)):
        c.poly([p(a,0,45),p(b,0,45),p(b,23,45),p(a,23,45)],IRON[1],STEEL[2],.8)
        for x in range(a+3,b-1,5): c.line([p(x,1,45),p(x,22,45)],STEEL[3],.8)
    c.line([p(-64,-.3,51),p(64,-.3,51)],STEEL[3],1.2)
    for x in (-57,57): fastener(c,x,-.5,47)


def rack(c,loaded=False,mobile=False):
    hw,depth,height=43,34,112
    if mobile:
        for x in (-hw,hw):
            for d in (0,depth): caster(c,x,d)
    else:
        for x in (-hw,hw):
            for d in (0,depth): foot(c,x,d,7,w=6)
    bottom=12 if mobile else 7
    for x in (-hw,hw):
        stroke(c,[p(x,depth,bottom),p(x,depth,height)],CHROME,3.2)
    for k,h in enumerate((23,43,63,83,103)):
        stroke(c,[p(-hw,depth,h),p(hw,depth,h)],STEEL,2.7)
        for x in (-hw,hw): stroke(c,[p(x,0,h),p(x,depth,h)],CHROME,2.3)
        if loaded and k in (0,1,3,4):
            sheet_pan(c,-hw+3,hw-3,2,depth-2,h+1,food=k in (1,4))
        elif not mobile:
            for x in range(-hw+3,hw,7): c.line([p(x,0,h),p(x,depth,h)],STEEL[2],1.0)
            stroke(c,[p(-hw,0,h),p(hw,0,h)],CHROME,2.8)
    for x in (-hw,hw):
        stroke(c,[p(x,0,bottom),p(x,0,height)],CHROME,3.8)
        for h in (24,44,64,84,104): fastener(c,x,-.2,h,1.15)
    stroke(c,[p(-hw,0,height),p(hw,0,height)],CHROME,3.)
    if mobile: stroke(c,[p(hw,0,77),p(hw+7,0,77),p(hw+7,17,77),p(hw,17,77)],CHROME,2.7)


def sheet_pan(c,x0=-44,x1=44,d0=0,d1=34,h=9,food=False):
    c.poly([p(x0,d0,h),p(x1,d0,h),p(x1,d1,h),p(x0,d1,h)],STEEL[0],INK,1.)
    c.poly([p(x0+3,d0+3,h+.5),p(x1-3,d0+3,h+.5),p(x1-3,d1-3,h+.5),p(x0+3,d1-3,h+.5)],STEEL[1],STEEL[0],.6)
    c.line([p(x0,d0,h+1),p(x1,d0,h+1),p(x1,d1,h+1),p(x0,d1,h+1),p(x0,d0,h+1)],CHROME[3],1.35)
    if food:
        for d in (9,23):
            for x in range(int(x0)+11,int(x1)-6,17):
                a,b=p(x,d,h+3)
                oval(c,a,b,6.7,3.4,DOUGH,7,width=.6)
                c.line([(a-2,b-1),(a+2,b-1)],DOUGH[3],.65)


def cooling_rack(c):
    for x in (-42,42):
        for d in (0,32): stroke(c,[p(x,d,1),p(x,d,7)],CHROME,2.)
    for x in range(-44,45,6): c.line([p(x,0,8),p(x,32,8)],STEEL[2],1.45)
    for d in range(0,33,6): c.line([p(-45,d,8),p(45,d,8)],STEEL[2],1.2)
    stroke(c,[p(-46,0,8),p(46,0,8),p(46,32,8),p(-46,32,8),p(-46,0,8)],CHROME,2.4)


def cart(c):
    for xx in (-45,45):
        for d in (0,32): caster(c,xx,d)
    for xx in (-45,45):
        for d in (0,32): stroke(c,[p(xx,d,12),p(xx,d,69)],CHROME,3.8)
    for h in (23,65):
        housing(c,-49,49,-2,35,h,h+4,STEEL,6+h)
        stroke(c,[p(-48,0,h+5),p(48,0,h+5)],CHROME,1.8)
    stroke(c,[p(45,0,69),p(58,0,77),p(58,30,77),p(45,30,69)],CHROME,3.3)


def bulk_bin(c,opened=False):
    for x in (-25,25): caster(c,x,0)
    solid(c,-29,29,0,24,10,24,IRON)
    x,y=p(0,14,63)
    pts=curve([(x-34,y),(x+34,y),(x+29,y+44),(x+22,y+48),(x-22,y+48),(x-29,y+44)],closed=True)
    paint(c,pts,TEAL,9)
    c.line([(x-28,y+12),(x-24,y+37)],TEAL[3],1.1)
    oval(c,x,y,35,12,TEAL,1)
    oval(c,x,y,30,9,INTERIOR,2)
    if opened:
        oval(c,x,y+1,28,7,DOUGH,3)
        rng=Random(41)
        for _ in range(40):
            a=rng.uniform(0,2*pi); r=rng.random()**.5
            c.disk((x+25*r*cos(a),y+6*r*sin(a)),.45,DOUGH[3],None)
        # Lid stands at its rear hinge rather than floating nearby.
        c.poly([p(-34,27,63),p(34,27,63),p(34,34,90),p(-34,34,90)],TEAL[2],INK,.9)
        c.line([p(-32,34,89),p(32,34,89)],TEAL[3],1.2)
    else:
        oval(c,x,y-1,35,11,TEAL,4)
        c.line(arc(x,y-1,32,9,0,pi),TEAL[3],1.25)
        rounded(c,x,y-4,11,3.2,IRON,r=2,kind='metal')
    c.box((x,y+23),13,8,CREAM[2],TEAL[0],.65,r=2)
    for j in range(3): c.line([(x-8,y+19+j*4),(x+8-j*2,y+19+j*4)],TEAL[0],.6)


def floor_drain(c):
    x,y=p(0,8,4)
    oval(c,x,y,30,11,CHROME,1,kind='metal')
    oval(c,x,y,25,8.5,IRON,2,kind='metal')
    for j in range(-3,4):
        xx=x+j*6; yy=7*(1-(j/4)**2)**.5
        c.line([(xx,y-yy),(xx,y+yy)],STEEL[2],2.)
        c.line([(xx-.55,y-yy+.5),(xx-.55,y+yy-.5)],CHROME[3],.6)
    for dx in (-26,26): c.disk((x+dx,y),1.35,STEEL[0],INK,.5)


def wall_rail(c):
    for xx in (-45,45):
        rounded(c,*p(xx,4,69),5,8,STEEL,r=2,kind='metal')
        fastener(c,xx,3,65); fastener(c,xx,3,73)
    stroke(c,[p(-45,4,69),p(-45,0,69),p(45,0,69),p(45,4,69)],CHROME,4.2)
    for xx in (-33,-11,11,33):
        a,b=p(xx,0,69)
        stroke(c,curve([(a,b-1),(a+2,b+6),(a-2,b+11),(a+3,b+17),(a+6,b+12)]),CHROME,1.8)


# Common logical source frame. A shared fit per family preserves registration
# between visual states even when the silhouette grows (e.g. a raised head).
SOURCE_SIZE=(224,184)


@lru_cache(maxsize=None)
def raw_frame(draw):
    c=Canvas(SOURCE_SIZE,super_scale=3)
    draw(c)
    im=c.finish(); bounds=im.getbbox()
    if bounds is None or bounds[0]<=0 or bounds[1]<=0 or bounds[2]>=im.width or bounds[3]>=im.height:
        raise ValueError(f'Empty or clipped commercial kitchen art: {draw}: {bounds}')
    return im


def group_prop(size,draw,peers,material):
    def layers():
        im=raw_frame(draw)
        bounds=[raw_frame(fn).getbbox() for fn in peers]
        x0=min(b[0] for b in bounds); y0=min(b[1] for b in bounds)
        x1=max(b[2] for b in bounds); y1=max(b[3] for b in bounds)
        im=im.crop((x0,y0,x1,y1)); w,h=size
        scale=min(1.,(w-8)/im.width,(h-8)/im.height)
        if scale<1: im=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),Image.Resampling.LANCZOS)
        result=Image.new('RGBA',size)
        result.alpha_composite(im,((w-im.width)//2,h-4-im.height))
        return (result,)
    return PropArt(size,layers,material)


def mixer_bowl(c): bowl(c,103,106,34,13,33)

def accessory(c,kind): mixer_accessory(c,kind,103,102,1.)

def basket(c,filled=False): mesh_basket(c,90,102,32,24,30,filled)

def slicer_blade(c): blade(c,103,100,38)


# (frame, material, variants). Variants in a group are aligned to one source
# extent; no separately cropped open state can shift the machine's body.
GROUPS=(
    ((132,132),'metal',(('stand_mixer',stand_mixer),('stand_mixer_raised',partial(stand_mixer,raised=True)),('stand_mixer_whisk',partial(stand_mixer,attachment='whisk')))),
    ((84,72),'metal',(('mixer_bowl',mixer_bowl),)),
    ((64,84),'metal',(('mixer_dough_hook',partial(accessory,kind='hook')),('mixer_whisk',partial(accessory,kind='whisk')),('mixer_paddle',partial(accessory,kind='paddle')))),
    ((140,128),'metal',(('spiral_dough_kneader',kneader),('spiral_dough_kneader_open',partial(kneader,opened=True)))),
    ((132,112),'metal',(('deep_fryer',fryer),('deep_fryer_loaded',partial(fryer,loaded=True)))),
    ((176,112),'metal',(('double_deep_fryer',partial(fryer,double=True)),)),
    ((136,64),'metal',(('fryer_basket_empty',basket),('fryer_basket_fries',partial(basket,filled=True)))),
    ((144,112),'metal',(('deli_slicer',slicer),)),
    ((92,92),'metal',(('deli_slicer_blade',slicer_blade),)),
    ((104,128),'metal',(('box_grater',box_grater),)),
    ((156,84),'metal',(('mandoline',mandoline),)),
    ((144,132),'metal',(('dishwasher',dishwasher),('dishwasher_open',partial(dishwasher,opened=True)))),
    ((124,124),'metal',(('single_sink',sink),)),
    ((184,156),'metal',(('double_sink',partial(sink,kind='double')),('pre_rinse_station',partial(sink,kind='spray')))),
    ((184,104),'metal',(('six_burner_range',range_top),)),
    ((188,132),'metal',(('deck_oven',deck_oven),('deck_oven_open',partial(deck_oven,opened=True)))),
    ((184,88),'metal',(('exhaust_hood',oven_hood),)),
    ((132,152),'metal',(('speed_rack_empty',partial(rack,mobile=True)),('speed_rack_loaded',partial(rack,mobile=True,loaded=True)))),
    ((132,152),'metal',(('steel_storage_rack',rack),)),
    ((132,60),'metal',(('sheet_pan',sheet_pan),('sheet_pan_rolls',partial(sheet_pan,food=True)))),
    ((132,60),'metal',(('cooling_rack',cooling_rack),)),
    ((148,116),'metal',(('utility_cart',cart),)),
    ((116,116),'plastic',(('bulk_flour_bin',bulk_bin),('bulk_flour_bin_open',partial(bulk_bin,opened=True)))),
    ((84,40),'metal',(('floor_drain',floor_drain),)),
    ((132,54),'metal',(('wall_utensil_rail',wall_rail),)),
)
ART={}
for size,material,variants in GROUPS:
    peers=tuple(draw for _,draw in variants)
    for name,draw in variants:
        ART['noodle_commercial_'+name]=group_prop(size,draw,peers,material)
TARGETS=targets(ART)
