"""Noodly Temple machinery: utensil-shaped mechanisms and service structures.

Static alternative states share one frame and fixed supports. Detached parts
are separate props, not runtime articulated rigs; the game supplies motion,
attachment transforms, collision, and hazards. No baked floor shadows.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from ._incidental_prop_art import targets
from ...authoring.common_draw import Canvas
from ._scenery_surface_art import curve, clipped, contour_mask
from .noodle_restaurant import (paint, oval, rounded, arc, stroke, INK, STEEL,
                                IRON, TEAL, WOOD, MAPLE, CREAM, RED, GREEN)
from .noodle_foodworks import (p, box, panel, brace, bolts, cylinder, gauge, roll,
                               ladder, vat, control, registered, BRASS, COPPER,
                               DOUGH, FLOUR, STONE, ENAMEL, SOUP)

PASTA = ('#9b6b34', '#c99749', '#edc875', '#fff1ba')
SPINACH = ('#485233', '#83914b', '#b2bc6b', '#e5e9ae')
TOMATO = ('#903a29', '#c66c35', '#e99d55', '#ffd399')
SAUCE = ('#762c27', '#ab3e2d', '#d76e39', '#ffba70')


def cord(c, pts, pal=PASTA, w=2.6):
    c.line(pts,pal[0],w+1.)
    c.line(pts,pal[2],w)
    c.line([(x-.5,y-.6) for x,y in pts],pal[3],max(.65,w*.32))


def emblem(c,x,y,r=8):
    c.disk((x,y),r+1,BRASS[0],INK,.8)
    c.disk((x,y),r,BRASS[2],None)
    for off in (-3,0,3):
        c.line(curve([(x-4,y+off),(x-1,y+off-1.5),(x+2,y+off+1),(x+4,y+off)]),BRASS[0],.9)


def wheel(c,x,y,r=15,pal=BRASS):
    stroke(c,arc(x,y,r,r),pal,3.)
    for a in (0,pi/3,2*pi/3):
        stroke(c,[(x-r*.85*cos(a),y-r*.85*sin(a)),(x+r*.85*cos(a),y+r*.85*sin(a))],pal,2.8)
    c.disk((x,y),4,pal[1],INK,.8)
    c.disk((x-1,y-1),1.5,pal[3],None)


def chain(c,x,y0,y1):
    for y in range(round(y0),round(y1)+1,7):
        c.oval((x,y),2.6 if (y//7)%2 else 1.7,4.3,None,IRON[0],2.)
        c.oval((x-.3,y-.4),2.6 if (y//7)%2 else 1.7,4.3,None,STEEL[2],.8)


def hook(c,x,y):
    stroke(c,curve([(x,y-8),(x,y+2),(x-4,y+7),(x-1,y+12),(x+5,y+8),(x+5,y+3)]),STEEL,2.8)


def gantry(c,hw=70,top=180,stone=False):
    pal=STONE if stone else WOOD
    for x in (-hw,hw):
        box(c,x-11,x+11,0,28,0,10,STONE)
        box(c,x-7,x+7,5,21,10,top,pal)
        for h in (20,top-19):
            box(c,x-9,x+9,3,23,h,h+8,TEAL)
            bolts(c,(x-5,x+5),(h+4,),2)
        brace(c,(x,5,top-35),(x+(23 if x<0 else -23),5,top-8),BRASS,5)
    box(c,-hw-11,hw+11,2,24,top-10,top+3,WOOD)
    for x in (-hw,hw):
        box(c,x-10,x+10,0,26,top-12,top+5,TEAL)
        bolts(c,(x-5,x+5),(top-7,top+1),-1)


def lantern(c,x,y):
    chain(c,x,y-8,y-3)
    rounded(c,x,y+8,6.5,10,BRASS,r=2,kind='metal')
    rounded(c,x,y+8,4.8,7.5,('#ac5c27','#e9a442','#ffdb83','#fff2bf'),r=1.5)
    for dx in (-3,3): c.line([(x+dx,y+1),(x+dx,y+15)],BRASS[0],.8)
    c.line([(x-6,y+8),(x+6,y+8)],BRASS[0],1.)


def hank(c,x,y,pal=PASTA,scale=1.):
    # Looped noodles, each strand wraps the tied neck and hangs continuously.
    for i in range(11):
        a=(9+i*.65)*scale; b=(21+i*.9)*scale
        pts=curve([(x,y),(x-a*.78,y+6*scale),(x-a,y+b*.62),
                   (x-3*scale,y+b),(x+a*.78,y+b*.85),(x+a,y+b*.35),(x+1,y)],closed=True)
        cord(c,pts,pal,2.1*scale)
    for i in range(4):
        cord(c,curve([(x-8*scale,y+2*i*scale),(x,y+2*i*scale+1),(x+8*scale,y+2*i*scale)]),pal,2.4*scale)


def hanging_rack(c,loaded=True):
    gantry(c,72,139)
    for x,pal in zip((-43,0,43),(PASTA,SPINACH,TOMATO)):
        a,b=p(x,13,128)
        chain(c,a,b,b+12); hook(c,a,b+18)
        if loaded: hank(c,a,b+28,pal,1.25)


def dryer_rotor(c,loaded=True,x=144,y=101):
    # Back arms, hub, then front arms. The separate rotor target uses the same art.
    for i in (0,1,2,3,4,5):
        a=2*pi*i/6+.2
        ex,ey=x+76*cos(a),y+25*sin(a)
        if sin(a)>0: continue
        if loaded:
            for k in range(10):
                t=.28+.067*k; xx=x+(ex-x)*t; yy=y+(ey-y)*t
                cord(c,curve([(xx,yy),(xx+1,yy+20),(xx-1,yy+48+(k%3)*3)]),PASTA,2.4)
        stroke(c,[(x,y),(ex,ey)],BRASS,5.)
        c.disk((ex,ey),3.1,BRASS[2],INK,.7)
    oval(c,x,y,23,9,TEAL,5,kind='metal')
    for i in range(6):
        a=2*pi*i/6+.2
        if sin(a)<=0: continue
        ex,ey=x+76*cos(a),y+25*sin(a)
        if loaded:
            for k in range(10):
                t=.28+.067*k; xx=x+(ex-x)*t; yy=y+(ey-y)*t
                cord(c,curve([(xx,yy),(xx+1,yy+24),(xx-1,yy+53+(k%3)*3)]),PASTA,2.4)
        stroke(c,[(x,y),(ex,ey)],BRASS,5.)
        c.disk((ex,ey),3.1,BRASS[2],INK,.7)
    oval(c,x,y-3,18,7,BRASS,4,kind='metal')
    c.disk((x,y-8),5,BRASS[2],INK,.9)


def dryer(c,loaded=True):
    cylinder(c,0,16,0,12,40,TEAL,seed=2)
    cylinder(c,0,16,12,22,30,BRASS,seed=3)
    cylinder(c,0,16,22,141,8,COPPER,seed=4)
    for h in (28,72,125): cylinder(c,0,16,h,h+6,11,BRASS,seed=h)
    x,y=p(0,16,145); dryer_rotor(c,loaded,x,y)
    emblem(c,*p(0,-24,10),6)


def striped_edge(c,x0,x1,d,h):
    for x in range(x0,x1-4,12):
        c.poly([p(x,d,h-7),p(x+5,d,h-7),p(x+11,d,h),p(x+6,d,h)],BRASS[2],None)


def fork_carriage(c,h=75):
    # Literal horizontal fork tines form a deck, with a slatted safety platform.
    for d in (3,14,25,36):
        box(c,-67,16,d,d+7,h-7,h,STEEL)
        c.poly([p(-67,d,h),p(-80,d+3.5,h),p(-67,d+7,h)],STEEL[2],INK,.7)
    box(c,7,25,0,46,h-10,h+19,BRASS)
    box(c,-53,12,4,39,h,h+4,WOOD)
    box(c,-55,25,-1,5,h-7,h,IRON); striped_edge(c,-55,22,-1.2,h)
    for x in (-49,-16,17): brace(c,(x,39,h+4),(x,39,h+25),BRASS,3.)
    for hh in (h+16,h+25): brace(c,(-49,39,hh),(17,39,hh),BRASS,3.)
    for hh in (h-1,h+12): bolts(c,(17,),(hh,),-2)


def fork_lift(c,h=75,carriage=True):
    box(c,20,67,0,48,0,12,TEAL)
    for x in (26,49): box(c,x-4,x+4,12,27,12,189,IRON)
    for hh in (25,95,184): box(c,19,57,9,31,hh,hh+6,TEAL)
    stroke(c,[p(38,14,17),p(38,14,185)],STEEL,3.)
    for hh in range(28,181,9): brace(c,(30,8,hh),(45,8,hh),BRASS,2.)
    ladder(c,65,31,12,184,width=14)
    wheel(c,*p(38,7,185),12)
    control(c,57,-2,29)
    if carriage: fork_carriage(c,h)


def sieve_panel(c,x,y,w=96,h=82):
    # True open mesh, not a gray filled rectangle.
    for i in range(1,w,5): c.line([(x-w/2+i,y),(x-w/2+i,y+h)],STEEL[1],.9)
    for j in range(1,h,5): c.line([(x-w/2,y+j),(x+w/2,y+j)],STEEL[2],.9)
    stroke(c,[(x-w/2,y),(x+w/2,y),(x+w/2,y+h),(x-w/2,y+h),(x-w/2,y)],BRASS,5.)
    for xx in (x-w/2,x+w/2):
        for yy in (y,y+h): c.bolt((xx,yy),2.1,STEEL[2])


def sifter(c,raised=False,dust=False):
    gantry(c,64,180)
    roll(c,*p(0,12,174),length=106,r=9)
    x,y=p(0,8,160 if raised else 122)
    _,roller_y=p(0,12,174)
    for dx in (-43,43):
        chain(c,x+dx,roller_y+9,y)
    sieve_panel(c,x,y,106,70)
    wheel(c,*p(70,4,143),15)
    if dust:
        rng=Random(38)
        for i in range(160):
            xx=x+rng.uniform(-47,47); yy=y+70+rng.uniform(3,55)
            c.disk((xx,yy),rng.uniform(.4,1.2),rng.choice(FLOUR[1:]),None)
        paint(c,curve([(x-51,233),(x-27,222),(x,218),(x+26,224),(x+51,233),(x+30,236),(x-26,236)],closed=True),FLOUR,7)


def ladle(c,x,y,angle=0.,filled=True,length=97):
    # x,y is the suspension pivot; geometry is rotated about that point.
    def q(a,b): return x+a*cos(angle)-b*sin(angle),y+a*sin(angle)+b*cos(angle)
    stroke(c,[q(0,0),q(0,length-7)],STEEL,6.)
    c.disk(q(0,0),5,BRASS[2],INK,.8)
    pts=[q(a,b+length) for a,b in [(-26,-6),(-24,8),(-15,20),(0,24),(15,20),(24,8),(26,-6)]]
    paint(c,curve(pts,closed=True),STEEL,6,kind='metal')
    c.poly([q(a,b+length) for a,b in [(26,-6),(35,-5),(26,3)]],STEEL[2],INK,.8)
    rim=[q(26*cos(t),length-6+9*sin(t)) for t in [2*pi*i/48 for i in range(49)]]
    paint(c,rim,STEEL,8,kind='metal')
    inner=[q(22*cos(t),length-6+6*sin(t)) for t in [2*pi*i/48 for i in range(49)]]
    paint(c,inner,SOUP if filled else IRON,9)
    c.line([q(23*cos(t),length-6+8*sin(t)) for t in [pi*i/24 for i in range(25)]],STEEL[3],1.2)


def pendulum(c,angle=0.,mounted=True):
    gantry(c,74,180)
    for xx in (-56,56): lantern(c,*p(xx,1,152))
    a,b=p(0,10,173)
    if mounted: ladle(c,a,b+8,angle)
    c.gear((a,b),12,10,0,BRASS[1],BRASS[3],IRON[1])
    emblem(c,a,b,5)


def basket(c,x,y,filled=True):
    # Cylindrical mesh basket, including a real open silhouette between wires.
    rx,ry,h=26,9,35
    stroke(c,[(x-rx,y),(x,y-22),(x+rx,y)],STEEL,2.)
    c.oval((x,y-24),4,5,None,STEEL[1],2.)
    for k in range(11):
        t=pi+pi*k/10; xx=x+rx*cos(t); yy=y+ry*sin(t)
        c.line([(xx,yy),(x+.88*(xx-x),yy+h)],IRON[1],1.3)
    if filled:
        for i in range(9):
            xx=x-18+i*4; yy=y+7+(i%3)*4
            cord(c,curve([(xx,yy),(xx+6,yy+10),(xx-1,yy+17),(xx+5,yy+23)]),PASTA,3.)
    for j in range(1,5):
        c.line(arc(x,y+h*j/4,rx*(1-.12*j/4),ry,0,pi),STEEL[1],1.6)
    for k in range(11):
        t=pi*k/10; xx=x+rx*cos(t); yy=y+ry*sin(t)
        c.line([(xx,yy),(x+.88*(xx-x),yy+h)],STEEL[2],1.4)
    stroke(c,arc(x,y,rx,ry),STEEL,2.5)
    stroke(c,arc(x,y+h,rx*.88,ry,0,pi),STEEL,2.2)


def basket_hoist(c,lowered=False):
    gantry(c,69,205)
    # Broth vat is existing foodworks geometry. The basket lowers into its mouth.
    vat(c,filled=True)
    a,b=p(0,16,194)
    roll(c,a,b,55,10,BRASS)
    yy=b+(49 if lowered else 9)
    chain(c,a,b+8,yy); hook(c,a,yy)
    if lowered:
        # The basket must disappear behind the actual curved front of the vat.
        # Clip just the moving component, never the stationary kettle.
        xx,cy=p(0,25,114)
        part=Canvas(c.size,super_scale=c.s)
        basket(part,a,yy+35,True)
        boundary=[(0,cy),(xx-48,cy)]+arc(xx,cy,48,16,pi,0,32)+[(c.size[0],cy),(c.size[0],0),(0,0)]
        clipped(c,part,contour_mask(c,boundary))
        stroke(c,arc(xx,cy,48,16,0,pi),BRASS,3.)
    else:
        basket(c,a,yy+35,True)
    ladder(c,82,27,0,195,width=14)


def reel(c,x,y,loaded=True,winch=False):
    # Axial drum with two distinct flanges and a visible winding channel.
    r=36; width=74
    roll(c,x,y,width,r-7,WOOD)
    oval(c,x-width/2,y,9,r,WOOD,11,kind='metal')
    if loaded:
        for i in range(22):
            xx=x-width/2+5+i*3.0
            cord(c,arc(xx,y,7,r-7,pi*.53,pi*1.47,24),PASTA,3.0)
        for i in range(5):
            xx=x-20+i*4
            cord(c,curve([(xx,y+23),(xx-4,y+45),(xx-25,y+66),(xx-45,y+69)]),PASTA,3.0)
    oval(c,x+width/2,y,10,r,BRASS,12,kind='metal')
    oval(c,x+width/2,y,6,r-6,WOOD,13)
    c.gear((x+width/2+5,y),12,10,0,BRASS[1],BRASS[3],IRON[1])
    if winch: stroke(c,[(x+width/2+5,y),(x+width/2+23,y-12),(x+width/2+33,y-12)],BRASS,4.)


def spool(c,loaded=True,winch=False):
    if winch: gantry(c,69,169)
    box(c,-70,70,0,43,0,12,TEAL)
    for x in (-53,53):
        box(c,x-8,x+8,9,35,12,86,TEAL)
        brace(c,(x,6,14),(x,15,78),BRASS,6.)
    reel(c,*p(0,16,93),loaded,winch)
    for x in (-55,55): bolts(c,(x,),(7,30),-1)
    emblem(c,*p(0,-1,6),6)
    if winch:
        for x in (-17,17): wheel(c,*p(x,12,155),9)
        a,b=p(17,12,155)
        chain(c,a,b+9,b+30)


def strainer(c,x,y,scale=1.):
    # Perforations cut out of the actual art alpha, including the bevel.
    from PIL import ImageChops
    part=Canvas(c.size,super_scale=c.s); mask=Canvas(c.size,super_scale=c.s)
    stroke(part,[(x,y),(x,y+29*scale)],STEEL,4*scale)
    rounded(part,x,y+42*scale,11*scale,17*scale,STEEL,r=7*scale,kind='metal')
    for j in range(4):
        for i in range(3):
            xx=x+(i-1)*5.4*scale; yy=y+(31+j*6)*scale
            part.disk((xx,yy),1.9*scale,IRON[0],None)
            mask.disk((xx,yy),1.35*scale,(255,255,255,255),None)
    part.image.putalpha(ImageChops.subtract(part.image.getchannel('A'),mask.image.getchannel('A')))
    c.image.alpha_composite(part.image)


def portcullis(c,raised=False,gate=True):
    gantry(c,71,180,stone=True)
    for x in (-62,62): lantern(c,*p(x,-2,127))
    a,b=p(0,10,170); wheel(c,a,b,12)
    if not gate: return
    h=144 if raised else 93
    for x in (-48,48):
        xx,yy=p(x,10,h); chain(c,xx,b+9,yy)
    box(c,-58,58,5,17,h-5,h+4,BRASS)
    for i,x in enumerate((-48,-24,0,24,48)):
        strainer(c,*p(x,10,h-3),1.13)
    emblem(c,*p(0,3,h),7)


def sauce_pump(c,filled=True):
    box(c,-73,78,0,47,0,12,TEAL)
    for x in (-48,31): box(c,x-7,x+7,7,31,12,29,IRON)
    # Copper pipework goes behind the glass chamber and meets both pump ports.
    stroke(c,curve([p(-28,25,146),p(-28,25,185),p(48,25,185),p(48,25,91)]),COPPER,12)
    stroke(c,curve([p(50,25,32),p(89,25,32),p(89,25,155),p(62,25,155)]),COPPER,10)
    for x,h in ((-28,164),(48,117),(89,88)): box(c,x-7,x+7,20,30,h-4,h+4,BRASS)
    cylinder(c,-28,22,25,41,33,BRASS,seed=17)
    a,b=p(-28,22,136); _,y=p(-28,22,42)
    shape=curve([(a-30,y),(a-30,b+17),(a-20,b),(a,b-8),(a+20,b),(a+30,b+17),(a+30,y)],closed=True)
    # A lightly tinted clear chamber; sauce fill is behind reflective strokes.
    c.poly(shape,(145,205,196,64),STEEL[0],1.5)
    if filled:
        paint(c,curve([(a-28,y-1),(a-28,b+30),(a-13,b+27),(a+7,b+31),(a+28,b+28),(a+28,y-1)],closed=True),SAUCE,19)
        rng=Random(27)
        for i in range(28):
            xx=a+rng.uniform(-23,23); yy=rng.uniform(b+36,y-5)
            c.disk((xx,yy),rng.uniform(.7,1.6),rng.choice(SAUCE[2:]),None)
    c.line(curve([(a-20,b+5),(a-24,b+24),(a-24,y-10)]),(238,255,237,192),2.4)
    c.line([(a+22,b+27),(a+22,y-8)],(238,255,237,118),1.2)
    cylinder(c,-28,22,133,145,20,BRASS,seed=20)
    box(c,15,73,5,42,13,65,TEAL); panel(c,21,67,22,56,CREAM,4.5)
    control(c,44,4,34); gauge(c,-28,-10,38,9)
    wheel(c,*p(48,13,93),11,ENAMEL)


def dough_pad(c,x,y,w=63,h=23):
    pts=curve([(x-w,y+9),(x-w+2,y-5),(x-w*.64,y-h),(x-w*.22,y-h-3),(x+w*.28,y-h),(x+w*.69,y-h+3),(x+w,y-2),(x+w,y+9),(x+w*.65,y+14),(x-w*.65,y+14)],closed=True)
    paint(c,pts,DOUGH,31)
    for k in (-1,0,1):
        xx=x+k*w*.45
        c.line(curve([(xx-6,y-h+4),(xx+3,y-h*.55),(xx+4,y+4)]),DOUGH[1],1.3)
    rng=Random(41)
    for _ in range(45):
        xx=x+rng.uniform(-w*.7,w*.7); yy=y+rng.uniform(-h*.62,1)
        c.disk((xx,yy),rng.uniform(.35,.9),FLOUR[3],None)


def spring(c,compressed=False):
    box(c,-69,69,0,44,0,12,TEAL)
    height=33 if compressed else 69
    for x in (-44,0,44):
        a,b=p(x,17,12); _,y=p(x,17,height)
        oval(c,a,b,14,5,BRASS,12,kind='metal')
        stroke(c,[(a,b),(a,y)],IRON,4.)
        pts=[(a+11*sin(t*2*pi*4),b+(y-b)*t) for t in [i/100 for i in range(101)]]
        stroke(c,pts,BRASS,4.4)
        oval(c,a,y,13,4,BRASS,13,kind='metal')
    box(c,-64,64,0,40,height,height+7,BRASS)
    dough_pad(c,*p(0,17,height+11),63,11 if compressed else 23)
    emblem(c,*p(0,-1,6),6)


def chopstick(c,x,y,angle=0.):
    def q(a,b): return x+a*cos(angle)-b*sin(angle),y+a*sin(angle)+b*cos(angle)
    paint(c,[q(4,-6),q(-113,-2.6),q(-124,-1),q(-126,2),q(-113,3),q(4,6)],MAPLE,33,kind='metal')
    for i in range(5): stroke(c,[q(-22-i*4,-4.8),q(-22-i*4,4.8)],RED,2.4)
    c.line([q(-47,-2.5),q(-117,-.4)],MAPLE[3],1.2)
    c.disk(q(0,0),5,BRASS[2],INK,.8)


def clamp(c,closed=False,arms=True):
    box(c,31,78,0,44,0,11,TEAL)
    box(c,40,60,7,34,11,132,IRON)
    ladder(c,66,32,12,127,width=13)
    x,y=p(44,7,128)
    rounded(c,x,y+9,17,25,TEAL,r=6,kind='metal')
    if arms:
        chopstick(c,x,y,-.07 if closed else .34)
        chopstick(c,x,y+21,.07 if closed else -.29)
    wheel(c,x,y+9,12)
    control(c,55,-2,25)


def cleaver(c,x,y,w=85):
    stroke(c,[(x,y-20),(x,y+4)],WOOD,9.)
    for yy in (y-15,y-5): c.bolt((x,yy),1.8,STEEL[2])
    pts=[(x-w/2,y),(x+w/2-9,y),(x+w/2,y+8),(x+w/2,y+35),(x-w/2+3,y+40),(x-w/2,y+34)]
    paint(c,pts,STEEL,42,kind='metal')
    paint(c,[(x-w/2+1,y+31),(x+w/2,y+28),(x+w/2,y+35),(x-w/2+3,y+40)],(STEEL[1],STEEL[2],STEEL[3],CREAM[3]),43,kind='metal')
    c.disk((x+w/2-11,y+11),3.4,IRON[0],STEEL[3],.7)


def cleaver_gate(c,lowered=False,blade=True):
    gantry(c,73,188)
    a,b=p(0,12,175); wheel(c,a,b,12)
    h=70 if lowered else 140
    x,y=p(0,9,h)
    if blade:
        stroke(c,[(a,b+7),(x,y-19)],STEEL,4.)
        cleaver(c,x,y)
    for xx in (-60,60):
        ax,ay=p(xx,4,178); wheel(c,ax,ay,7)
        hh=93 if lowered else 34
        bx,by=p(xx,4,hh); chain(c,ax,ay+7,by)
        cylinder(c,xx,4,hh-22,hh,10,STONE,seed=17)
    for xx in (-73,73):
        striped_edge(c,xx-8,xx+8,4,64)


def stamp_head(c):
    box(c,-32,32,0,35,49,63,BRASS)
    cylinder(c,0,18,63,89,11,STEEL,seed=1)
    for x in range(-30,31,6): box(c,x-2,x+2,0,7,44,50,BRASS)
    for d in range(7,36,6): box(c,29,33,d,d+3,44,50,BRASS)
    emblem(c,*p(0,-1,56),5)


def shrine(c):
    # Temple-style ravioli crimper, unlike the utilitarian foodworks press.
    box(c,-67,67,0,45,0,11,STONE)
    for x in (-57,57):
        box(c,x-6,x+6,4,21,11,139,RED)
        for h in (20,115): box(c,x-9,x+9,1,24,h,h+9,BRASS)
    box(c,-49,49,8,40,17,30,TEAL)
    for hh in (72,97):
        a,b=p(0,17,hh); roll(c,a,b,83,12,BRASS)
        for dx in range(-37,40,9): c.line([(a+dx,b-9),(a+dx,b+9)],BRASS[0],1.1)
    # Sloped feed ramp with crimped pasta pillows.
    ramp=[p(-37,-25,17),p(37,-25,17),p(37,16,50),p(-37,16,50)]
    paint(c,ramp,TEAL,7,kind='metal')
    for d in (-18,-1,13):
        h=17+(d+25)*33/41; a,b=p(0,d,h+3)
        rounded(c,a,b,14,7,DOUGH,r=2)
        rounded(c,a,b-1,9,4.5,PASTA,r=2)
        for dx in range(-11,12,4): c.line([(a+dx,b+5),(a+dx,b+7)],DOUGH[0],.8)
    # Upturned tiled canopy with layered rows and gilded ridge.
    a,b=p(0,14,148)
    roof=curve([(a-80,b+13),(a-63,b+15),(a-33,b-6),(a-16,b-17),(a,b-20),(a+16,b-17),(a+33,b-6),(a+63,b+15),(a+80,b+13),(a+66,b+29),(a,b+23),(a-66,b+29)],closed=True)
    paint(c,roof,RED,52)
    for s in (-1,1):
        for k in range(1,6):
            xx=a+s*k*12; yy=b-17+k*k*1.3
            c.line(curve([(xx,yy),(xx-s*4,yy+11),(xx+s*3,b+24)]),RED[0],1.2)
    stroke(c,curve([(a-80,b+13),(a-63,b+15),(a-33,b-6),(a,b-20),(a+33,b-6),(a+63,b+15),(a+80,b+13)]),BRASS,4.)
    stroke(c,curve([(a-65,b+28),(a,b+22),(a+65,b+28)]),BRASS,3.)
    emblem(c,a,b+3,11)
    for x in (-68,68): lantern(c,*p(x,4,117))


# All dimensions are fixed authored logical sizes, with common group registration.
GROUPS=(
    ((208,208),'metal',(('drying_carousel_empty',partial(dryer,loaded=False)),('drying_carousel_loaded',dryer))),
    ((180,128),'metal',(('drying_carousel_rotor_empty',partial(dryer_rotor,loaded=False)),('drying_carousel_rotor_loaded',dryer_rotor))),
    ((200,192),'wood',(('hanging_rack_empty',partial(hanging_rack,loaded=False)),('hanging_rack_loaded',hanging_rack))),
    ((64,66),'food',(('noodle_hank_plain',lambda c:hank(c,144,104,PASTA,1.3)),('noodle_hank_spinach',lambda c:hank(c,144,104,SPINACH,1.3)),('noodle_hank_tomato',lambda c:hank(c,144,104,TOMATO,1.3)))),
    ((208,224),'metal',(('fork_lift_tower',partial(fork_lift,carriage=False)),('fork_lift_low',partial(fork_lift,h=40)),('fork_lift_high',partial(fork_lift,h=133)))),
    ((144,72),'metal',(('fork_lift_carriage',fork_carriage),)),
    ((200,224),'metal',(('flour_sifter_raised',partial(sifter,raised=True)),('flour_sifter_lowered',sifter),('flour_sifter_dusting',partial(sifter,dust=True)))),
    ((128,90),'metal',(('sifter_screen',lambda c:sieve_panel(c,144,105,106,70)),)),
    ((204,216),'wood',(('ladle_gantry',partial(pendulum,mounted=False)),('ladle_pendulum_center',pendulum),('ladle_pendulum_left',partial(pendulum,angle=.45)),('ladle_pendulum_right',partial(pendulum,angle=-.45)))),
    ((88,144),'metal',(('pendulum_ladle_empty',lambda c:ladle(c,144,60,filled=False)),('pendulum_ladle_broth',lambda c:ladle(c,144,60)))),
    ((216,248),'metal',(('basket_hoist_high',basket_hoist),('basket_hoist_low',partial(basket_hoist,lowered=True)))),
    ((72,96),'metal',(('boiling_basket_empty',lambda c:basket(c,144,100,False)),('boiling_basket_noodles',lambda c:basket(c,144,100,True)))),
    ((188,152),'metal',(('spooling_drum_empty',partial(spool,loaded=False)),('spooling_drum_loaded',spool))),
    ((200,204),'metal',(('noodle_coil_winch',partial(spool,winch=True)),)),
    ((200,216),'metal',(('strainer_gate_frame',partial(portcullis,gate=False)),('strainer_portcullis_raised',partial(portcullis,raised=True)),('strainer_portcullis_lowered',portcullis))),
    ((40,88),'metal',(('strainer_gate_segment',lambda c:strainer(c,144,100,1.13)),)),
    ((224,224),'metal',(('sauce_pump_empty',partial(sauce_pump,filled=False)),('sauce_pump_filled',sauce_pump))),
    ((176,132),'metal',(('dough_spring_extended',spring),('dough_spring_compressed',partial(spring,compressed=True)))),
    ((152,56),'food',(('dough_spring_pad',lambda c:dough_pad(c,144,140)),)),
    ((200,192),'metal',(('chopstick_clamp_open',clamp),('chopstick_clamp_closed',partial(clamp,closed=True)),('chopstick_clamp_post',partial(clamp,arms=False)))),
    ((152,32),'wood',(('chopstick_clamp_arm',lambda c:chopstick(c,205,140)),)),
    ((208,224),'metal',(('cleaver_gate_raised',cleaver_gate),('cleaver_gate_lowered',partial(cleaver_gate,lowered=True)),('cleaver_gate_frame',partial(cleaver_gate,blade=False)))),
    ((104,88),'metal',(('weighted_cleaver_blade',lambda c:cleaver(c,144,126)),)),
    ((96,72),'metal',(('ravioli_stamp_head',stamp_head),)),
    ((192,208),'metal',(('ravioli_crimping_shrine',shrine),)),
)
ART={}
for size,material,variants in GROUPS:
    peers=tuple(draw for _,draw in variants)
    for name,draw in variants:
        ART['noodle_dungeon_'+name]=registered(size,draw,peers,material)
TARGETS=targets(ART)
