"""Whimsical Noodle foodworks: static machine and infrastructure art.

Geometry is in a common oblique world basis (x, depth, elevation). Paired
states share a logical frame, and belt modules use a common 144-unit pitch.
All openings, exposed food, handles and walkways are visual affordances only;
collision, sockets and machinery behavior belong to the game.
"""
from functools import partial, lru_cache
from math import atan2, cos, degrees, pi, sin
from random import Random

from PIL import Image

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import curve, clipped
from .noodle_restaurant import paint, oval, rounded, arc, stroke, INK, STEEL, IRON, TEAL, GOLD, WOOD, MAPLE, CREAM, RED

BRASS = ('#795331', '#ba8844', '#e2b96a', '#ffe7a9')
COPPER = ('#663d34', '#a86643', '#db9361', '#ffce92')
ENAMEL = ('#70352c', '#b45235', '#e4814b', '#ffbf79')
DOUGH = ('#ac8151', '#d1ae70', '#ebd395', '#fff1c6')
GRAIN = ('#90632e', '#c08e42', '#e6ba66', '#ffdf98')
FLOUR = ('#a99b83', '#d2c4a7', '#ede2c8', '#fff8e8')
RUBBER = ('#242e32', '#404d50', '#68797b', '#b6c4b9')
SOUP = ('#824b28', '#b36c35', '#e6a74e', '#ffdc88')
STONE = ('#55565a', '#868781', '#b5b3a2', '#e3ddc5')
SOURCE = (312, 268)


def p(x,d,h):
    return 144+x+.46*d, 238-h-.42*d


def face(c, pts, pal, light=1):
    c.poly(pts,pal[light],INK,1.)


def box(c,x0,x1,d0,d1,h0,h1,pal=STEEL):
    a,b,e,f=p(x0,d0,h0),p(x1,d0,h0),p(x0,d0,h1),p(x1,d0,h1)
    g,j=p(x0,d1,h1),p(x1,d1,h1)
    face(c,[b,p(x1,d1,h0),j,f],pal,0)
    face(c,[a,b,f,e],pal,1)
    face(c,[e,f,j,g],pal,2)
    c.line([e,g,j],pal[3],1.1); c.line([e,f],pal[3],.9)


def panel(c,x0,x1,h0,h1,pal=STEEL,d=-.6,seed=0):
    pts=[p(x0,d,h0),p(x1,d,h0),p(x1,d,h1),p(x0,d,h1)]
    paint(c,pts,pal,seed,kind='metal',width=.8)
    c.line([p(x0+1,d-.1,h1-1),p(x1-1,d-.1,h1-1)],pal[3],.85)
    c.line([p(x0+1,d-.1,h0+1),p(x1-1,d-.1,h0+1)],pal[0],.8)


def bolts(c,xs,hs,d=-1):
    for x in xs:
        for h in hs:
            c.bolt(p(x,d,h),1.75,STEEL[2])


def legs(c,x0,x1,depth,height,pal=IRON,w=7):
    for x,d in ((x0,depth-6),(x1,depth-6),(x0,0),(x1,0)):
        box(c,x-w/2,x+w/2,d,d+6,0,height,pal)
        box(c,x-w/2-2,x+w/2+2,d-1,d+8,0,3,STEEL)


def brace(c,a,b,pal=IRON,w=5):
    stroke(c,[p(*a),p(*b)],pal,w)


def control(c,x,d,h,seed=0):
    a,b=p(x,d,h)
    rounded(c,a,b,16,12,IRON,r=3,seed=seed,kind='metal')
    c.box((a-5,b-4),8,3,'#b3d3a2',IRON[0],.65,r=1.)
    for i in range(3):
        c.line([(a-10+i*5,b-5),(a-7+i*5,b-5)],'#54704f',.8)
    for dx,col in ((-10,'#d8e19c'),(0,'#e5a64d'),(10,'#e56c47')):
        c.disk((a+dx,b+5),2.5,col,INK,.7); c.disk((a+dx-.6,b+4.3),.75,CREAM[3],None)


def gauge(c,x,d,h,r=9):
    a,b=p(x,d,h)
    oval(c,a,b,r+2,r+2,BRASS,seed=12,kind='metal')
    c.disk((a,b),r-1,CREAM[2],IRON[0],.8)
    for i in range(7):
        t=pi*.8+i*pi*1.4/6
        c.line([(a+(r-3)*cos(t),b+(r-3)*sin(t)),(a+(r-1.4)*cos(t),b+(r-1.4)*sin(t))],IRON[0],.7)
    c.line([(a,b),(a+3,b-4)],RED[0],1.3); c.disk((a,b),1.5,IRON[1],None)


def cylinder(c,x,d,h0,h1,r,pal=STEEL,ry=None,seed=0):
    """Vertical cylinder with continuous sides, circular top, and rolled rim."""
    ry=r*.32 if ry is None else ry
    a,b=p(x,d,h1); _,y=p(x,d,h0)
    pts=[(a-r,b),(a-r,y)]+arc(a,y,r,ry,pi,0,24)+[(a+r,b)]
    paint(c,pts,pal,seed,kind='metal')
    oval(c,a,b,r,ry,pal,seed+1,kind='metal')
    c.line(arc(a,b,r-1,ry-1,0,pi),pal[3],1.25)
    return a,b


def flange(c,x,y,r,ry,pal=BRASS):
    oval(c,x,y,r,ry,pal,4,kind='metal')
    oval(c,x,y,r*.72,ry*.72,IRON,5,kind='metal')
    for ang in (0,pi/2,pi,1.5*pi):
        c.disk((x+r*.84*cos(ang),y+ry*.82*sin(ang)),1.5,STEEL[2],INK,.45)


def contents(c,poly,pal=GRAIN,seed=3,kind='grain'):
    mask=paint(c,poly,pal,seed,edge=None)
    d=Canvas(c.size,super_scale=c.s); rng=Random(seed)
    x0,y0=min(x for x,y in poly),min(y for x,y in poly)
    x1,y1=max(x for x,y in poly),max(y for x,y in poly)
    n=int((x1-x0)*(y1-y0)/13)
    for _ in range(n):
        x,y=rng.uniform(x0,x1),rng.uniform(y0,y1)
        if kind=='flour': d.disk((x,y),rng.uniform(.3,.75),rng.choice((pal[1],pal[3])),None)
        else: d.oval((x,y),rng.uniform(1,2),rng.uniform(.5,.9),rng.choice((pal[1],pal[3])),pal[0],.3,angle=rng.uniform(-65,65))
    clipped(c,d,mask)


def hopper(c,loaded=False,small=False):
    hw=39 if small else 53; depth=40; top=115 if small else 142; bottom=top-62
    legs(c,-hw+5,hw-5,depth,top-4,IRON,7)
    brace(c,(-hw+5,0,8),(hw-5,0,bottom-3),IRON,4)
    brace(c,(hw-5,0,8),(-hw+5,0,bottom-3),IRON,4)
    box(c,-13,13,11,29,bottom-13,bottom+5,BRASS)
    a,b,e,f=p(-hw,0,top),p(hw,0,top),p(-15,12,bottom),p(15,12,bottom)
    g,j=p(-hw,depth,top),p(hw,depth,top)
    face(c,[b,j,p(15,28,bottom),f],TEAL,0)
    paint(c,[a,b,f,e],TEAL,1,kind='metal')
    face(c,[g,j,p(15,28,bottom+13),p(-15,28,bottom+13)],TEAL,0)
    face(c,[a,g,p(-15,28,bottom+13),e],TEAL,1)
    face(c,[g,j,b,a],IRON,0)
    # Back and side walls meet the open mouth, with grain under its rim.
    c.poly([p(-hw+4,depth-4,top-3),p(hw-4,depth-4,top-3),p(hw-9,4,top-9),p(-hw+9,4,top-9)],IRON[0],INK,.7)
    if loaded:
        poly=[p(-hw+5,5,top-3),p(-hw+5,depth-5,top-2),p(-hw*.4,depth*.65,top+9),p(hw*.3,depth*.65,top+11),p(hw-5,depth-5,top-2),p(hw-6,5,top-3)]
        contents(c,poly,GRAIN,seed=11)
    for pts in ((a,g,j,b),(a,b)):
        stroke(c,list(pts),BRASS,4.5)
    c.line([p(-hw+5,0,top-7),p(-14,12,bottom+7)],TEAL[3],1.5)
    c.line([p(hw-5,0,top-7),p(14,12,bottom+7)],TEAL[0],2.)
    panel(c,-14,14,top-34,top-22,CREAM,d=-.9,seed=2)
    # Wheat pictogram instead of illegible lettering.
    x,y=p(0,-1,top-28)
    c.line([(x,y+4),(x,y-4)],GRAIN[0],1.1)
    for dx,dy in ((-3,-2),(3,-4),(-3,1),(3,0)):
        c.oval((x+dx,y+dy),2.5,1.3,GRAIN[1],None,angle=dx*.2)
    gauge(c,hw*.55,-1,top-16,5)
    box(c,-19,19,9,31,bottom-15,bottom-10,STEEL)


def silo(c,grain=False):
    r=39; x,d=0,25
    legs(c,-29,29,45,62,IRON,8)
    for a,b in (((-29,0,8),(29,0,57)),((29,0,8),(-29,0,57))): brace(c,a,b,IRON,4)
    a,y=p(x,d,65); _,b=p(x,d,35)
    paint(c,[(a-r,y),(a+r,y),(a+12,b),(a-12,b)],BRASS,7,kind='metal')
    cylinder(c,x,d,63,169,r,TEAL,seed=5)
    # Conical cap and top vent.
    xx,yy=p(x,d,169); tip=p(x,d,194)
    paint(c,[tip,(xx+r,yy)]+arc(xx,yy,r,r*.32,0,pi,28),COPPER,seed=6,kind='metal')
    cylinder(c,x,d,193,201,8,BRASS,seed=8)
    for h in (66,96,166):
        xx,yy=p(x,d,h)
        stroke(c,arc(xx,yy,r+1,r*.32,0,pi),BRASS,5)
    # Visible level in a narrow glass inspection tube.
    xx,yy=p(-10,0,132)
    rounded(c,xx,yy,7,29,IRON,r=5,kind='metal')
    rounded(c,xx,yy,4,25,('#274349','#43686a','#719b93','#d3e4c8'),r=3)
    if grain:
        rounded(c,xx,yy+7,3.3,17,GRAIN,r=2)
        for i in range(9): c.line([(xx-2,yy-5+i*3),(xx+1,yy-4+i*3)],GRAIN[3],.65)
    c.line([(xx-2,yy-22),(xx-2,yy+22)],'#d5eae1',.8)
    for i in range(5): c.line([(xx+8,yy-20+i*10),(xx+11,yy-20+i*10)],CREAM[3],.9)
    gauge(c,17,0,151,8)
    # Side maintenance ladder, supported from the tank.
    ladder(c,48,8,5,170,15)
    box(c,-12,12,15,30,29,37,BRASS)
    cylinder(c,0,23,17,29,8,STEEL)


def ladder(c,x,d,h0,h1,width=17):
    for dx in (-width/2,width/2):
        brace(c,(x+dx,d,h0),(x+dx,d,h1),BRASS,3.4)
    for h in range(int(h0)+5,int(h1),12):
        brace(c,(x-width/2,d,h),(x+width/2,d,h),STEEL,3.)


def millstone(c,x=0,d=18,h=38,r=36):
    a,b=cylinder(c,x,d,h-13,h,r,STONE,seed=19)
    oval(c,a,b,r-3,r*.29-1,STONE,20)
    for j in range(10):
        t=2*pi*j/10
        pts=[(a+rr*cos(t+tw),b+rr*.29*sin(t+tw)) for rr,tw in ((r-4,0),(r*.7,.12),(r*.3,.34))]
        c.line(pts,STONE[0],1.45); c.line([(xx,yy-.7) for xx,yy in pts],STONE[3],.55)
    oval(c,a,b,6,3.1,IRON,21,kind='metal')


def grain_mill(c,exposed=False):
    legs(c,-52,52,46,24,IRON,8)
    box(c,-61,61,0,47,23,34,WOOD)
    box(c,-51,51,3,44,34,81,TEAL)
    panel(c,-45,45,42,73,TEAL,seed=23)
    bolts(c,(-43,43),(45,70)); control(c,29,-2,58)
    millstone(c,0,24,94,43)
    if not exposed:
        a,b=p(0,24,120)
        # Bell-shaped protective casing; central feed mouth on top.
        paint(c,curve([(a-40,b+26),(a-39,b+5),(a-22,b-10),(a+22,b-10),(a+39,b+5),(a+40,b+26)],closed=True),COPPER,seed=24,kind='metal')
        cylinder(c,0,24,129,137,15,BRASS)
        flange(c,*p(0,24,137),15,5)
        for x in (-29,29): c.bolt((a+x,b+22),2.2,STEEL[2])
    # Flour spout and sack platform.
    box(c,-17,17,-8,4,41,54,BRASS)
    brace(c,(0,-3,48),(0,-23,29),STEEL,13)
    flange(c,*p(0,-23,29),10,4)
    box(c,-24,24,-30,0,11,16,WOOD)


def roll(c,x,y,length=70,r=12,pal=BRASS,angle=0.):
    """Horizontal shaft, cylindrical roller body and end cap, shared with sheeter."""
    def q(a,b): return x+a*cos(angle)-b*sin(angle),y+a*sin(angle)+b*cos(angle)
    stroke(c,[q(-length/2-12,0),q(length/2+11,0)],STEEL,7)
    pts=[q(-length/2,-r),q(length/2,-r)]+[q(length/2+r*.33*cos(t),r*sin(t)) for t in [(-pi/2+pi*i/20) for i in range(21)]]+[q(-length/2,r)]
    # rounded cylindrical left end
    pts += [q(-length/2-r*.32*cos(t),r*sin(t)) for t in [(pi/2-pi*i/20) for i in range(21)]]
    paint(c,pts,pal,seed=14,kind='metal')
    c.oval(q(length/2,0),r*.33,r,pal[1],INK,.8,angle=degrees(angle))
    c.oval(q(length/2,0),r*.18,r*.64,pal[2],pal[0],.55,angle=degrees(angle))
    c.line([q(-length/2+3,-r*.62),q(length/2-3,-r*.62)],pal[3],1.5)
    c.line([q(-length/2+2,r*.78),q(length/2-2,r*.78)],pal[0],1.)


def sheeter(c,loaded=False):
    legs(c,-61,61,45,55,IRON,9)
    box(c,-70,70,0,47,49,59,STEEL)
    # Open mouth between two tall side housings. Rollers stay visible.
    for x in (-56,56):
        box(c,x-16,x+16,3,45,59,125,TEAL)
        panel(c,x-12,x+12,68,117,TEAL,seed=2)
        bolts(c,(x-10,x+10),(73,112))
    # Inclined feed and exit tables; sheet extends from the nip, not from the motor.
    deck=[p(-45,-26,65),p(45,-26,65),p(45,10,96),p(-45,10,96)]
    face(c,deck,STEEL,2); stroke(c,[deck[0],deck[1]],STEEL,3)
    for a,b in ((deck[0],deck[3]),(deck[1],deck[2])): stroke(c,[a,b],BRASS,2.5)
    x,y=p(0,17,82); roll(c,x,y,92,12,BRASS)
    x,y=p(0,17,110); roll(c,x,y,92,12,BRASS)
    if loaded:
        pts=[p(-30,9,96),p(30,9,96),p(32,-17,72),p(29,-36,56),p(12,-41,56),p(-17,-38,56),p(-33,-30,60)]
        paint(c,curve(pts,closed=True),DOUGH,21)
        c.line(curve([p(-24,5,91),p(-22,-12,76),p(-24,-30,61)]),DOUGH[3],1.3)
    for x in (-56,56):
        a,b=p(x,3,109); c.gear((a,b),13,12,12,BRASS[1],BRASS[3],IRON[1])
    control(c,56,-1,77)


def die(c,x,y,r=27,kind='spaghetti'):
    oval(c,x+3,y+2,r,r,IRON,4,kind='metal')
    oval(c,x,y,r,r,BRASS,5,kind='metal')
    oval(c,x,y,r-4,r-4,COPPER,6,kind='metal')
    for a in (0,pi/2,pi,3*pi/2): c.bolt((x+(r-2.2)*cos(a),y+(r-2.2)*sin(a)),1.7,STEEL[2])
    if kind=='spaghetti':
        for dy in range(-15,16,7):
            for dx in range(-15,16,7):
                if dx*dx+dy*dy< (r-9)**2: c.disk((x+dx,y+dy),2.25,IRON[0],BRASS[3],.5)
    else:
        for dy in (-10,0,10):
            c.box((x,y+dy),13 if dy==0 else 10,2.6,IRON[0],BRASS[3],.55,r=1.4)


def extruder(c,ribbons=False,loaded=True):
    legs(c,-47,47,45,19,IRON,9)
    box(c,-59,59,0,48,18,43,TEAL)
    box(c,-53,53,3,47,43,114,TEAL)
    panel(c,-48,48,49,107,TEAL,seed=12)
    control(c,-30,-1,91); gauge(c,28,-1,95)
    # Top auger housing and flared receiving funnel.
    cylinder(c,0,23,109,137,18,BRASS)
    a,b=p(0,23,161); _,y=p(0,23,135)
    paint(c,[(a-30,b),(a+30,b),(a+15,y),(a-15,y)],COPPER,7,kind='metal')
    oval(c,a,b,30,10,BRASS,8,kind='metal'); oval(c,a,b,25,7,IRON,9,kind='metal')
    contents(c,arc(a,b,23,5),DOUGH,seed=9,kind='flour')
    x,y=p(12,-3,67)
    die(c,x,y,26,'ribbon' if ribbons else 'spaghetti')
    if loaded:
        if ribbons:
            for i in (-1,0,1):
                pts=curve([(x+i*10-2,y+4),(x+i*12-5,y+19),(x+i*12+1,y+32),(x+i*13-4,y+53)])
                c.line(pts,DOUGH[0],7.5); c.line(pts,DOUGH[2],6.1); c.line([(a-1.2,b) for a,b in pts],DOUGH[3],1.1)
        else:
            for i in range(9):
                xx=x+(i-4)*4.2
                pts=curve([(xx,y+4+(i%3)*3),(xx+sin(i)*4,y+20),(xx+cos(i)*7,y+36),(xx+sin(i*.8)*6,y+51+(i%3)*4)])
                stroke(c,pts,DOUGH,2.8)
    box(c,-43,45,-19,3,9,15,STEEL)


def conveyor(c,mode='plain',load=False):
    # Fixed pitch 144, common elevation and projected join points for straight pieces.
    x0,x1=-72,72; depth=35
    def h(x): return 52+(x+72)*.34 if mode=='incline' else 52
    for x in (-61,61):
        legs(c,x-3,x+3,depth,h(x)-9,IRON,5)
    brace(c,(-61,0,12),(61,0,12),IRON,5)
    for d in (0,depth):
        pts=[p(x0,d,h(x0)-12),p(x1,d,h(x1)-12),p(x1,d,h(x1)),p(x0,d,h(x0))]
        face(c,pts,TEAL,1 if d==0 else 0)
    top=[p(x0,0,h(x0)),p(x1,0,h(x1)),p(x1,depth,h(x1)),p(x0,depth,h(x0))]
    face(c,top,RUBBER,1)
    for x in range(-72,73,12):
        c.line([p(x,2,h(x)+.1),p(x,depth-2,h(x)+.1)],RUBBER[0],1.4)
        c.line([p(x+1,2,h(x+1)+.1),p(x+1,depth-2,h(x+1)+.1)],RUBBER[2],.6)
    for d in (0,depth): stroke(c,[p(x0,d,h(x0)),p(x1,d,h(x1))],BRASS,3)
    for x in (-66,-36,0,36,66):
        a,b=p(x,0,h(x)-7); c.disk((a,b),3,STEEL[2],INK,.7)
    if mode=='drive':
        a,b=p(49,-2,h(49)-16); c.gear((a,b),17,13,0,BRASS[1],BRASS[3],IRON[1])
        box(c,35,67,1,27,15,30,ENAMEL)
        panel(c,40,62,18,27,ENAMEL,seed=5)
        stroke(c,[p(49,1,30),p(49,1,35)],IRON,7)
    if load:
        for i,x in enumerate((-54,-19,17,53)):
            a,b=p(x,17,h(x)+3)
            # Distinct noodle nests with curved, layered strands.
            for k in range(4):
                pts=arc(a,b-k*1.7,12-k*.65,4.8-k*.35,.05,2*pi-.13,36)
                stroke(c,pts,DOUGH,2.25)


def belt_trestle(c):
    legs(c,-29,29,35,51,IRON,8)
    brace(c,(-29,0,5),(29,0,43),TEAL,5)
    brace(c,(29,0,5),(-29,0,43),TEAL,5)
    box(c,-36,36,-2,38,47,55,BRASS)
    bolts(c,(-28,28),(51,))


def auger(c):
    # Exposed helical screw with hub and end caps, for a separate moving part.
    x,y=144,151
    stroke(c,[(x-60,y),(x+62,y)],STEEL,10)
    for i in range(7):
        xx=x-48+i*15
        pts=[(xx-8,y-24),(xx+8,y-22),(xx+9,y+19),(xx-7,y+24),(xx-12,y+8),(xx-12,y-9)]
        paint(c,curve(pts,closed=True),BRASS,i,kind='metal')
        c.line(curve([(xx-7,y-23),(xx+3,y-7),(xx+6,y+11),(xx-6,y+22)]),BRASS[3],1.3)
    stroke(c,[(x-68,y),(x-57,y)],STEEL,8)
    stroke(c,[(x+55,y),(x+69,y)],STEEL,8)


def vat(c,filled=False,stirrer=False):
    r=49; x,d=0,25
    legs(c,-35,35,44,32,IRON,8)
    a,b=p(x,d,114); _,y=p(x,d,29)
    # Rounded copper kettle with riveted jacket and valve.
    pts=curve([(a-r,b),(a-r,y-20),(a-35,y-5),(a-17,y+2),(a+17,y+2),(a+35,y-5),(a+r,y-20),(a+r,b)],closed=True)
    paint(c,pts,COPPER,24,kind='metal')
    oval(c,a,b,r,17,BRASS,25,kind='metal')
    oval(c,a,b,r-5,13,IRON,26,kind='metal')
    if filled:
        oval(c,a,b+2,r-7,10,SOUP,27)
        rng=Random(42)
        for i in range(22):
            th=rng.uniform(0,2*pi); rr=rng.uniform(.1,.85); xx=a+(r-9)*rr*cos(th); yy=b+2+8*rr*sin(th)
            c.oval((xx,yy),rng.uniform(1,3),1.0,SOUP[3],SOUP[0],.35)
        for dx,dy in ((-20,0),(9,-2),(26,2)):
            c.line(arc(a+dx,b+dy,9,3,0,pi),DOUGH[3],1.7)
    else:
        c.line(arc(a,b-1,r-9,11,pi+.15,2*pi-.15),STEEL[2],1.2)
    stroke(c,arc(a,b,r-1,16,0,pi),BRASS,3)
    for h in (45,102):
        xx,yy=p(x,d,h); stroke(c,arc(xx,yy,r-(10 if h==45 else 0),12,0,pi),BRASS,4)
    gauge(c,5,-1,84)
    for xx in (-32,32): bolts(c,(xx,),(60,93))
    brace(c,(0,1,37),(0,-17,37),BRASS,12)
    brace(c,(0,-17,37),(0,-17,24),BRASS,11)
    flange(c,*p(0,-17,24),8,3)
    a0,b0=p(0,-17,44); c.gear((a0,b0),9,7,0,ENAMEL[1],ENAMEL[3],BRASS[2])
    if stirrer:
        # Open stirring frame gives a clear passage above the rim.
        for xx in (-58,58): box(c,xx-4,xx+4,18,26,35,177,TEAL)
        box(c,-64,64,17,31,174,186,TEAL)
        cylinder(c,0,25,185,201,15,IRON)
        brace(c,(0,25,174),(0,25,114),STEEL,7)
        stroke(c,[p(-22,25,123),p(0,25,113),p(22,25,123)],STEEL,5)


def agitator(c):
    stroke(c,[p(0,15,32),p(0,15,118)],STEEL,7)
    for h in (35,57):
        a,b=p(0,15,h)
        for s in (-1,1):
            pts=[(a,b-5),(a+s*32,b-15),(a+s*34,b-3),(a+s*4,b+5)]
            paint(c,pts,STEEL,seed=h,kind='metal')
    cylinder(c,0,15,116,128,8,BRASS)


def chute(c,bent=False,loaded=False):
    # Open U-channel with its bottom visible. End geometry follows the slope.
    pts=[(-60,0,113),(-17,0,79),(56,0,40)] if bent else [(-64,0,112),(64,0,40)]
    near=[p(x,d,h) for x,d,h in pts]; far=[p(x,d+29,h) for x,d,h in pts]
    back=[p(x,d+29,h+15) for x,d,h in pts]
    front=[p(x,d,h+6) for x,d,h in pts]
    face(c,far+back[::-1],STEEL,0)
    face(c,near+far[::-1],STEEL,2)
    if loaded:
        for i in range(12):
            t=(i+.5)/12; x=-53+105*t; h=112-(x+64)*72/128
            a,b=p(x,19,h+3); oval(c,a,b,4.8,2.3,GRAIN,i,width=.5)
    face(c,near+front[::-1],TEAL,1)
    stroke(c,back,BRASS,3); stroke(c,front,BRASS,3)
    for i in (0,-1):
        stroke(c,[near[i],far[i]],STEEL,2.5)
        stroke(c,[near[i],front[i]],BRASS,3)
    for x,h in ((-51,105),(45,48)):
        brace(c,(x,0,0),(x,0,h),IRON,6)
        brace(c,(x,29,0),(x,29,h),IRON,6)
        box(c,x-7,x+7,-2,32,0,4,STEEL)


def sack(c,x,d,h=0,full=True,seed=0):
    a,b=p(x,d,h+25)
    pts=curve([(a-12,b-20),(a-6,b-24),(a+6,b-24),(a+12,b-20),(a+12,b-14),(a+18,b+3),(a+15,b+22),(a-13,b+22),(a-18,b+7),(a-11,b-14)],closed=True)
    paint(c,pts,CREAM,seed,kind='cloth')
    c.line(curve([(a-10,b-13),(a-5,b-10),(a+10,b-13)]),WOOD[0],2.)
    c.line(curve([(a-10,b-11),(a-13,b+5),(a-10,b+18)]),CREAM[0],.85)
    c.line(curve([(a+7,b-11),(a+11,b+5),(a+7,b+18)]),CREAM[3],.9)
    c.box((a,b+5),9,7,TEAL[1],TEAL[0],.6,r=2)
    for i in range(3): c.line([(a-5,b+1+i*4),(a+4,b+1+i*4)],CREAM[3],.8)


def bagger(c,filled=False):
    legs(c,-53,53,44,126,IRON,8)
    box(c,-60,60,0,47,120,135,TEAL)
    panel(c,-55,55,123,132,TEAL,seed=5)
    a,b=p(0,25,174)
    paint(c,[(a-43,b),(a+43,b),(a+15,b+43),(a-15,b+43)],BRASS,seed=8,kind='metal')
    oval(c,a,b,43,13,BRASS,9,kind='metal'); oval(c,a,b,36,9,IRON,10,kind='metal')
    box(c,-12,12,15,32,98,125,STEEL)
    box(c,-16,16,10,35,98,106,BRASS)
    box(c,-46,46,0,41,12,21,STEEL)
    box(c,-42,42,1,38,21,27,IRON)
    if filled: sack(c,0,17,27,seed=8)
    else:
        for x in (-14,14): brace(c,(x,15,98),(x,15,82),BRASS,4)
    box(c,35,58,-1,12,66,91,TEAL)
    control(c,46,-2,78)
    gauge(c,42,-1,114,8)


def pallet(c,loaded=True):
    for x in (-42,0,42): box(c,x-5,x+5,0,44,0,8,WOOD)
    for d in range(0,45,10): box(c,-54,54,d,d+8,8,13,MAPLE)
    if loaded:
        for i,(x,d,h) in enumerate(((-28,30,13),(7,30,13),(34,30,13),(-36,3,13),(0,4,13),(35,3,13),(-16,16,61),(20,16,61))): sack(c,x,d,h,seed=20+i)


def scale(c):
    box(c,-40,40,0,34,0,9,TEAL)
    box(c,-35,35,-2,37,9,14,STEEL)
    brace(c,(0,29,14),(0,29,87),IRON,7)
    a,b=p(0,29,87); rounded(c,a,b,23,16,TEAL,r=4,kind='metal')
    c.box((a,b-3),17,7,IRON[0],INK,.8,r=2)
    for j in range(4):
        xx=a-12+j*8
        c.line([(xx,b-6),(xx+4,b-6),(xx+4,b),(xx,b),(xx,b-6)],'#b7e6a0',1.)
    for dx in (-10,0,10): c.disk((a+dx,b+9),2.2,BRASS[2],INK,.6)


def pipe(c,kind='straight'):
    # Flat front-view pipe modules, with clear flange centers and an open bore.
    x,y=144,154
    if kind=='straight': pts=[(x-58,y),(x+58,y)]
    elif kind=='vertical': pts=[(x,y-61),(x,y+61)]
    elif kind=='elbow': pts=curve([(x-48,y+43),(x-48,y-10),(x-33,y-32),(x+42,y-32)])
    elif kind=='tee': pts=[(x-58,y),(x+58,y)]
    else: pts=[(x-50,y),(x+50,y)]
    stroke(c,pts,COPPER,22)
    c.line([(a-2,b-5) for a,b in pts],COPPER[3],1.7)
    if kind=='tee': stroke(c,[(x,y),(x,y-54)],COPPER,22)
    def end(a,b,angle):
        c.oval((a,b),5.8,16,BRASS[2],INK,1.,angle=degrees(angle))
        c.oval((a,b),3.3,10,IRON[0],BRASS[0],.8,angle=degrees(angle))
    for k,point in enumerate((pts[0],pts[-1])):
        adj=pts[1] if k==0 else pts[-2]
        end(*point,atan2(point[1]-adj[1],point[0]-adj[0]))
    if kind=='tee': end(x,y-54,pi/2)
    if kind=='valve':
        oval(c,x,y,19,19,BRASS,31,kind='metal')
        stroke(c,[(x,y-10),(x,y-35)],STEEL,7)
        c.gear((x,y-36),17,8,0,ENAMEL[1],ENAMEL[3],BRASS[2])


def catwalk(c,rails=True):
    x0,x1=-72,72; d0,d1=0,35; h=37
    legs(c,-63,63,35,33,IRON,6)
    box(c,x0,x1,d0,d0+3,31,38,TEAL)
    box(c,x0,x1,d1-3,d1,31,38,TEAL)
    # Actual transparent grate openings, not black painted mesh.
    for x in range(x0,x1+1,8): stroke(c,[p(x,d0,h),p(x,d1,h)],STEEL,1.7)
    for d in range(0,36,7): stroke(c,[p(x0,d,h),p(x1,d,h)],STEEL,1.7)
    if rails:
        for x in (-71,-36,0,36,71): brace(c,(x,35,37),(x,35,75),BRASS,3)
        for hh in (59,75): brace(c,(-72,35,hh),(72,35,hh),BRASS,3.5)


def hatch(c,opened=False):
    a,b=p(0,4,64)
    rounded(c,a,b,39,39,TEAL,r=5,kind='metal')
    oval(c,a,b,34,34,BRASS,4,kind='metal')
    oval(c,a,b,28,28,IRON,5,kind='metal')
    for i in range(8):
        ang=2*pi*i/8; c.bolt((a+32*cos(ang),b+32*sin(ang)),1.9,STEEL[2])
    if opened:
        # Hinged door displaced to the side, aperture clearly separate.
        stroke(c,[(a+28,b-17),(a+46,b-17)],IRON,7)
        stroke(c,[(a+28,b+17),(a+46,b+17)],IRON,7)
        oval(c,a+49,b,18,31,TEAL,7,kind='metal')
        oval(c,a+49,b,14,26,STEEL,8,kind='metal')
        stroke(c,[(a+47,b-10),(a+56,b-10),(a+56,b+10),(a+47,b+10)],BRASS,3.5)
    else:
        oval(c,a,b,26,26,TEAL,6,kind='metal')
        c.gear((a,b),17,8,0,BRASS[1],BRASS[3],IRON[1])


def stamp(c,lowered=False):
    # Giant ravioli crimper. Raised head and lowered head share the same gantry.
    legs(c,-58,58,40,22,IRON,9)
    box(c,-65,65,0,44,17,28,TEAL)
    box(c,-46,46,3,42,28,33,STEEL)
    for x in (-57,57): box(c,x-6,x+6,5,18,28,143,TEAL)
    box(c,-65,65,0,39,139,154,TEAL)
    cylinder(c,0,19,153,182,17,BRASS)
    h=60 if lowered else 116
    brace(c,(0,19,139),(0,19,h),STEEL,13)
    box(c,-37,37,3,37,h-10,h,BRASS)
    for x in range(-35,36,7): box(c,x-2,x+2,0,6,h-15,h-9,BRASS)
    for d in range(7,38,7): box(c,35,40,d,d+4,h-15,h-9,BRASS)
    # Dough bed and a pressed crimp motif.
    face(c,[p(-34,5,34),p(34,5,34),p(34,39,34),p(-34,39,34)],DOUGH,2)
    c.line([p(-30,8,34.2),p(30,8,34.2),p(30,34,34.2),p(-30,34,34.2),p(-30,8,34.2)],DOUGH[0],1.)
    control(c,-57,-1,119)
    gauge(c,57,-1,119,7)


# Shared group extents preserve the relative positions of open and loaded states.
# Unlike separately fitted silhouettes, the origin does not jump on state swap.
@lru_cache(maxsize=None)
def raw(draw):
    c=Canvas(SOURCE,super_scale=3)
    draw(c)
    im=c.finish(); b=im.getbbox()
    if b is None or min(b[:2])<=0 or b[2]>=im.width or b[3]>=im.height:
        raise ValueError(f'Empty or clipped foodworks sprite {draw}: {b}')
    return im


def registered(size,draw,peers,material):
    def layers():
        frames=[raw(fn) for fn in peers]
        b=[im.getbbox() for im in frames]
        extent=(min(x[0] for x in b),min(x[1] for x in b),max(x[2] for x in b),max(x[3] for x in b))
        im=raw(draw).crop(extent); w,h=size
        if im.width>w-8 or im.height>h-8:
            raise ValueError(f'Logical frame {size} too small for {draw}: {im.size}')
        out=Image.new('RGBA',size)
        out.alpha_composite(im,((w-im.width)//2,h-4-im.height))
        return (out,)
    return PropArt(size,layers,material)


GROUPS=(
    ((144,184),'metal',(('feed_hopper_empty',hopper),('feed_hopper_grain',partial(hopper,loaded=True)))),
    ((148,232),'metal',(('grain_silo_empty',silo),('grain_silo_full',partial(silo,grain=True)))),
    ((160,172),'metal',(('grain_mill',grain_mill),('grain_mill_exposed',partial(grain_mill,exposed=True)))),
    ((92,50),'stone',(('millstone',lambda c: millstone(c,r=36)),)),
    ((184,164),'metal',(('dough_sheeter',sheeter),('dough_sheeter_loaded',partial(sheeter,loaded=True)))),
    ((116,40),'metal',(('brass_roller',lambda c: roll(c,144,154)),)),
    ((156,200),'metal',(('extrusion_press_idle',partial(extruder,loaded=False)),('extrusion_press_spaghetti',extruder),('extrusion_press_ribbons',partial(extruder,ribbons=True)))),
    ((72,72),'metal',(('die_spaghetti',lambda c: die(c,144,154)),('die_ribbon',lambda c: die(c,144,154,kind='ribbon')))),
    ((180,92),'metal',(('belt_straight',conveyor),('belt_loaded_nests',partial(conveyor,load=True)),('belt_drive',partial(conveyor,mode='drive')))),
    ((180,136),'metal',(('belt_incline',partial(conveyor,mode='incline')),)),
    ((108,88),'metal',(('belt_trestle',belt_trestle),)),
    ((164,72),'metal',(('feed_auger',auger),)),
    ((136,160),'metal',(('copper_vat_empty',vat),('copper_vat_broth',partial(vat,filled=True)))),
    ((156,232),'metal',(('stirring_vat',partial(vat,filled=True,stirrer=True)),)),
    ((92,128),'metal',(('agitator_paddle',agitator),)),
    ((164,164),'metal',(('ingredient_chute_empty',chute),('ingredient_chute_grain',partial(chute,loaded=True)),('ingredient_chute_bent',partial(chute,bent=True)))),
    ((160,216),'metal',(('bagging_station_empty',bagger),('bagging_station_loaded',partial(bagger,filled=True)))),
    ((144,136),'wood',(('ingredient_pallet_empty',partial(pallet,loaded=False)),('ingredient_pallet_sacks',pallet))),
    ((112,132),'metal',(('industrial_scale',scale),)),
    ((156,48),'metal',(('pipe_horizontal',pipe),)),
    ((46,172),'metal',(('pipe_vertical',partial(pipe,kind='vertical')),)),
    ((140,132),'metal',(('pipe_elbow',partial(pipe,kind='elbow')),)),
    ((156,104),'metal',(('pipe_tee',partial(pipe,kind='tee')),('pipe_valve',partial(pipe,kind='valve')))),
    ((180,112),'metal',(('catwalk_open',partial(catwalk,rails=False)),('catwalk_guardrail',catwalk))),
    ((40,172),'metal',(('service_ladder',lambda c: ladder(c,0,8,0,150)),)),
    ((150,94),'metal',(('inspection_hatch_closed',hatch),('inspection_hatch_open',partial(hatch,opened=True)))),
    ((176,216),'metal',(('ravioli_crimper_raised',stamp),('ravioli_crimper_lowered',partial(stamp,lowered=True)))),
)
ART={}
for size,material,variants in GROUPS:
    peers=tuple(fn for _,fn in variants)
    for name,draw in variants:
        ART['noodle_foodworks_'+name]=registered(size,draw,peers,material)
TARGETS=targets(ART)
