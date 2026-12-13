"""Brothlehem civic furniture and public-space kit.

All geometry is authored in the same oblique basis as the settlement kit.
These are static dressing sprites; state pairs and modular slabs do not
implicitly create collisions, doors, or runtime clock/bell mechanisms.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from ._incidental_prop_art import targets
from ._scenery_surface_art import curve
from .noodle_restaurant import paint, oval, rounded, arc, stroke, INK, TEAL, WOOD, CREAM, GREEN, IRON, STEEL
from .noodle_foodworks import p, box, brace, cylinder, BRASS, STONE, registered
from .noodle_dungeon import emblem, lantern, wheel, chain
from .noodle_temple_architecture import PASTA, TOAST, CHEESE, FIZZ, FOAM, noodle, ravioli, masonry
from .noodle_civilization import PLASTER, GLAZE, CANVAS, SLATE, GLASS, roof, opening, entry, awning, basin, waterwheel, icon

FABRIC = ('#52777b', '#80a7a3', '#b1d1c2', '#eaf1d3')
GOLD = ('#9f702a', '#d6a039', '#f5ca61', '#fff1a0')
PAPER = ('#a88b59', '#dfc79b', '#f5e4bf', '#fff7df')
FLOWER = ('#b27d2c', '#e9ab34', '#f8d756', '#fff3a1')


def buttercup(c,x,y,r=5):
    for k in range(5):
        t=k*2*pi/5-pi/2
        a=x+r*.7*cos(t); b=y+r*.7*sin(t)
        c.oval((a,b),r*.65,r*.51,FLOWER[2],FLOWER[0],.65,angle=t*180/pi)
        c.disk((a-.5,b-.6),r*.22,FLOWER[3],None)
    c.disk((x,y),r*.42,FLOWER[1],FLOWER[0],.55)


def flowers(c,x,d,h=0,seed=7,spread=11):
    rng=Random(seed)
    a,b=p(x,d,h)
    for i in range(5):
        dx=rng.uniform(-spread,spread);dy=rng.uniform(12,23)
        stroke(c,curve([(a,b),(a+dx*.4,b-dy*.6),(a+dx,b-dy)]),GREEN,1.4)
        for s in (-1,1):
            c.oval((a+dx*.4+s*4,b-dy*.52),5,2.6,GREEN[2],GREEN[0],.5,angle=-s*35)
        buttercup(c,a+dx,b-dy,3.4)


def flowerpot(c,x,d,h=0):
    box(c,x-14,x+14,d-9,d+9,h,h+12,GLAZE)
    box(c,x-11,x+11,d-7,d+7,h+12,h+14,WOOD)
    flowers(c,x,d,h+13,seed=int(x)+80)
    box(c,x-15,x+15,d-10,d-7,h+10,h+14,GLAZE)


def paving(c,ornate=True):
    # Same outside dimensions and ground plane for both surface patterns.
    box(c,-69,69,0,77,0,7,STONE)
    for j in range(4):
        for i in range(7):
            x=-68+i*19.4;d=1+j*18.8
            pal=GLAZE if ornate and (i in (0,6) or j in (0,3)) and (i+j)%2 else PLASTER
            pts=[p(x,d,7.3),p(x+18,d,7.3),p(x+18,d+17.5,7.3),p(x,d+17.5,7.3)]
            paint(c,pts,pal,7*i+j,edge=pal[0],width=.65)
            c.line([p(x+1,d+1,7.5),p(x+17,d+1,7.5)],pal[3],.65)
    if ornate:
        a,b=p(0,38,8);oval(c,a,b,21,10,BRASS,7)
        for yy in (-4,0,4):stroke(c,curve([(a-12,b+yy),(a-5,b+yy-2),(a+4,b+yy+2),(a+12,b+yy)]),PASTA,1.9)
        for x in (-51,51):
            for d in (11,66):
                a,b=p(x,d,8)
                for k in range(5):
                    t=k*2*pi/5;c.oval((a+5*cos(t),b+2.7*sin(t)),3.2,2.1,BRASS[2],BRASS[0],.6)
                c.disk((a,b),2.2,BRASS[3],None)


def arch_bridge(c,rail=True):
    # A continuous masonry arch with a clear opening beneath; rail follows deck.
    hw=77; d=0; dep=28
    def h(x):return 23+39*(1-(x/hw)**2)
    xs=[-hw+2*hw*i/32 for i in range(33)]
    # Far edge and top band, followed by front arch ring. Both openings remain clear.
    for dd,pal in ((dep,SLATE),(0,PLASTER)):
        outer=[p(x,dd,h(x)) for x in xs]
        inner=[p(x,dd,max(0,h(x)-19)) for x in reversed(xs)]
        if dd==0:
            paint(c,[p(x,dep,h(x)) for x in xs]+outer[::-1],PLASTER,7)
        paint(c,outer+inner,pal,6)
        for x in xs[2:-1:3]:
            c.line([p(x,dd,h(x)),p(x,dd,max(0,h(x)-19))],pal[0],.9)
        for x in (-hw+3,hw-3):box(c,x-7,x+7,dd,dd+6,0,25,pal)
    for x in (-hw+4,hw-4):box(c,x-9,x+9,-3,dep+3,0,7,STONE)
    if rail:
        for dd in (dep,0):
            for hh in (12,26):noodle(c,[p(x,dd,h(x)+hh) for x in xs],3.2)
            for x in xs[::5]:brace(c,(x,dd,h(x)),(x,dd,h(x)+28),BRASS,3.5)
        for x in (-hw,hw):
            box(c,x-5,x+5,-2,10,7,h(x)+30,GLAZE)
            oval(c,*p(x,4,h(x)+32),7,4,BRASS,5)
            lantern(c,*p(x,-4,h(x)+18))
    emblem(c,*p(0,-1,50),8)


def plaza_fountain(c,active=True):
    # Raised civic basin with an ornamental pedestal and flower planters.
    a,b=p(0,25,0)
    cylinder(c,0,25,0,18,65,PLASTER,ry=19,seed=4)
    basin(c,a,b-22,66,20,True)
    cylinder(c,0,25,14,65,12,PLASTER,seed=7)
    basin(c,a,b-66,32,10,True)
    cylinder(c,0,25,64,88,5,BRASS,seed=4)
    oval(c,a,b-89,9,5,BRASS,5)
    if active:
        for s in (-1,1):
            for sx,sy,ex,ey in ((0,-90,25,-66),(25,-65,46,-23)):
                pts=curve([(a+s*sx,b+sy),(a+s*(sx+ex)*.5,b+sy-17),(a+s*ex,b+ey)])
                c.line(pts,(135,218,196,175),4.6);c.line(pts,FOAM,1.1)
        for dx,dy in ((0,-119),(-23,-98),(35,-78),(-49,-47),(50,-48)):
            c.disk((a+dx,b+dy),3,None,FOAM,.9)
    for s in (-1,1):flowerpot(c,s*69,10,0)
    emblem(c,*p(0,0,12),9)


def clock(c,x,y,hour=10,minute=10,r=21):
    oval(c,x,y,r+4,r+4,GLAZE,4);oval(c,x,y,r+1,r+1,BRASS,7)
    c.disk((x,y),r-3,CREAM[2],BRASS[0],.8)
    for i in range(12):
        a=i*pi/6-pi/2
        c.line([(x+(r-5)*cos(a),y+(r-5)*sin(a)),(x+(r-(9 if i%3==0 else 7))*cos(a),y+(r-(9 if i%3==0 else 7))*sin(a))],WOOD[0],1.4)
    for a,l,w in (((hour+minute/60)*pi/6-pi/2,r*.50,2.7),(minute*pi/30-pi/2,r*.70,1.6)):
        c.line([(x,y),(x+l*cos(a),y+l*sin(a))],IRON[0],w)
    c.disk((x,y),2.4,BRASS[1],INK,.5)
    c.line(arc(x,y,r-1,r-1,pi*1.05,pi*1.65,12),BRASS[3],1.2)


def pennant(c,x,y,pal=FABRIC,w=20,h=38):
    paint(c,[(x-w/2,y),(x+w/2,y),(x+w/2,y+h*.72),(x,y+h),(x-w/2,y+h*.72)],pal,4)
    for dx in (-w/2+2,w/2-2):c.line([(x+dx,y+2),(x+dx,y+h*.71)],BRASS[2],1)
    for off in (-2,2):stroke(c,curve([(x-5,y+h*.4+off),(x,y+h*.4+off-1),(x+5,y+h*.4+off+1)]),PASTA,1.4)


def clock_post(c,hour=10,minute=10):
    box(c,-13,13,0,20,0,8,STONE);cylinder(c,0,8,8,126,5,TEAL,seed=7)
    for h in (12,43,104):cylinder(c,0,8,h,h+5,7,BRASS,seed=4)
    a,b=p(0,8,134);clock(c,a,b,hour,minute)
    oval(c,a,b-32,6,8,BRASS,4)
    stroke(c,curve([(a-15,b+12),(a-33,b+17),(a-35,b+27)]),BRASS,4)
    lantern(c,a-35,b+29)
    stroke(c,[(a,b+36),(a+38,b+36)],BRASS,4);pennant(c,a+27,b+40)


def bell_shape(c,x,y):
    pts=curve([(x-17,y+16),(x-12,y+9),(x-9,y-10),(x,y-17),(x+9,y-10),(x+12,y+9),(x+17,y+16)])
    paint(c,pts,BRASS,12);oval(c,x,y+16,17,4,BRASS,7);oval(c,x,y+17,12,2.6,WOOD,4)
    c.disk((x,y+19),3.6,BRASS[1],INK,.6)
    stroke(c,[(x,y-18),(x,y-24)],BRASS,4.)


def bell_tower(c,with_bell=True):
    # Lower solid tower; open upper belfry supported by four pilasters.
    box(c,-43,43,0,41,0,9,STONE)
    pts=[p(-36,0,9),p(36,0,9),p(29,0,95),p(-29,0,95)]
    paint(c,[p(36,0,9),p(36,41,9),p(29,41,95),p(29,0,95)],STONE,4)
    paint(c,pts,PLASTER,9)
    for h in (24,41,58,75,90):
        hw=36-7*h/95;c.line([p(-hw,0,h),p(hw,0,h)],PLASTER[0],.8)
    entry(c,0,h=9,w=29,tall=44)
    for x in (-25,25):box(c,x-5,x+5,35,41,95,153,PLASTER)
    box(c,-35,35,-3,44,91,100,BRASS)
    if with_bell:
        a,b=p(0,17,129);chain(c,a,b-22,b-15);bell_shape(c,a,b)
    for x in (-25,25):
        box(c,x-6,x+6,0,9,99,153,PLASTER)
        box(c,x-8,x+8,-2,11,99,106,GLAZE)
    box(c,-31,31,-2,43,150,157,WOOD)
    roof(c,39,41,157,31,PASTA)
    emblem(c,*p(0,-4,95),8)


def statue(c):
    # A civic monument to an anonymous pasta artisan, not a new named character.
    box(c,-41,41,0,32,0,7,STONE);box(c,-34,34,3,29,7,31,PLASTER);box(c,-39,39,0,32,31,37,STONE)
    a,b=p(0,12,37)
    stone=('#918774','#c4b79a','#e3d6b5','#fff2d0')
    # Swept scarf behind the limbs, planted boots, tunic and raised fork arm.
    paint(c,curve([(a-4,b-75),(a-26,b-85),(a-47,b-65),(a-57,b-54),(a-32,b-58),(a-18,b-38),(a+2,b-49)]),stone,9)
    stroke(c,[(a-6,b-39),(a-15,b-17),(a-19,b-5)],stone,12)
    stroke(c,[(a+7,b-40),(a+13,b-17),(a+18,b-5)],stone,12)
    rounded(c,a-20,b-4,10,4,stone,r=2);rounded(c,a+21,b-4,10,4,stone,r=2)
    paint(c,curve([(a-13,b-69),(a+9,b-71),(a+17,b-39),(a+10,b-35),(a-17,b-37)]),stone,11)
    stroke(c,[(a-11,b-64),(a-20,b-54),(a-29,b-50)],stone,8)
    stroke(c,[(a+9,b-66),(a+23,b-74),(a+34,b-92)],stone,8)
    stroke(c,[(a+33,b-63),(a+38,b-132)],stone,5)
    for dx in (-6,-2,2,6):stroke(c,[(a+38+dx,b-131),(a+38+dx,b-150)],stone,2.7)
    stroke(c,[(a+32,b-131),(a+44,b-131)],stone,4)
    oval(c,a-2,b-82,13,16,stone,5)
    # Coiled pasta-like hair, carved rather than painted features.
    for i in range(4):stroke(c,arc(a-5+i*2,b-93+i*.5,12-i*1.2,6,pi,2*pi,16),stone,3)
    c.disk((a+4,b-83),1.1,stone[0],None);c.line([(a+5,b-76),(a+9,b-76)],stone[0],.7)
    emblem(c,*p(0,-1,20),9)
    for s in (-1,1):flowers(c,s*42,6,4,seed=s+10)


def goods(c,x,d,h,kind):
    a,b=p(x,d,h)
    if kind=='bread':
        for i in (-8,6):
            oval(c,a+i,b-6,9,7,TOAST,4)
            for k in (-3,2):c.line([(a+i+k-1,b-10),(a+i+k+2,b-6)],CREAM[3],1.1)
    elif kind=='cheese':
        paint(c,[(a-12,b),(a+12,b),(a+16,b-12),(a-5,b-17)],CHEESE,7)
        for dx,dy in ((-5,-5),(4,-10),(9,-4)):c.disk((a+dx,b+dy),1.6,CHEESE[0],None)
    else:
        for i in (-8,4,14):
            rounded(c,a+i,b-9,4,10,GLAZE,r=2)
            rounded(c,a+i,b-20,2.4,3,BRASS,r=1)
            c.line([(a+i-1,b-16),(a+i-1,b-4)],GLAZE[3],.8)


def stall(c,stocked=True):
    hw=65;dep=34
    box(c,-hw,hw,0,dep,0,9,STONE)
    for x in (-61,61):box(c,x-4,x+4,dep-6,dep,9,103,WOOD)
    box(c,-hw,hw,27,dep,9,46,WOOD)
    box(c,-hw,hw,0,dep,40,46,WOOD)
    if stocked:
        for x,kind in ((-43,'bread'),(0,'cheese'),(40,'soda')):
            box(c,x-17,x+17,4,25,46,50,WOOD);goods(c,x,13,51,kind)
    box(c,-hw,hw,0,6,9,39,PLASTER)
    for x in (-61,61):box(c,x-4,x+4,0,7,9,104,WOOD)
    awning(c,hw=hw+4,d=22,h=89,pal=TEAL)
    box(c,-hw-4,hw+4,16,30,103,109,WOOD)
    emblem(c,*p(0,12,105),9)
    for x in (-61,61):lantern(c,*p(x,-4,83))


def garland_arch(c,festive=True):
    for x in (-65,65):
        box(c,x-10,x+10,0,20,0,8,STONE);box(c,x-5,x+5,4,13,8,112,WOOD)
        box(c,x-8,x+8,2,15,9,24,GLAZE)
    a,b=p(0,8,113)
    path=arc(a,b,65,24,pi,2*pi,40);stroke(c,path,BRASS,6)
    if festive:
        for side in (-1,1):
            pts=curve([(a,b-23),(a+side*25,b+2),(a+side*65,b)])
            stroke(c,pts,FABRIC,10);stroke(c,[(x,y+4) for x,y in pts],CREAM,2)
            paint(c,curve([(a+side*65,b),(a+side*56,b+21),(a+side*76,b+47),(a+side*69,b+10)]),FABRIC,7)
        for dx,dy in ((-65,0),(0,-24),(65,0)):buttercup(c,a+dx,b+dy,7)
        for dx in (-39,0,39):lantern(c,a+dx,b+5 if dx else b-12)


def mailbox(c,flag=True):
    box(c,-12,12,0,20,0,8,STONE);box(c,-5,5,5,14,8,63,PLASTER)
    box(c,-25,25,0,38,59,66,WOOD)
    x,y=p(0,0,66);xx,yy=p(0,38,66)
    front=[(x-21,y),(x-21,y-22)]+arc(x,y-22,21,19,pi,2*pi,24)+[(x+21,y)]
    back=[(a+xx-x,b+yy-y) for a,b in front]
    paint(c,back,GLAZE,3);paint(c,front[1:]+back[1:][::-1],GLAZE,8);paint(c,front,BRASS,3)
    rounded(c,x,y-14,13,14,PLASTER,r=5);stroke(c,[(x-8,y-19),(x+8,y-19)],WOOD,2)
    for dy in (0,4):stroke(c,curve([(x-6,y-7+dy),(x,y-9+dy),(x+6,y-7+dy)]),PASTA,1.3)
    a,b=p(21,23,83)
    end=(a,b-29) if flag else (a+25,b)
    stroke(c,[(a,b),end],BRASS,3.5);c.disk((a,b),3.7,BRASS[2],INK,.6)
    e,f=end
    paint(c,[(e,f),(e+14,f),(e+14,f+10),(e,f+10)] if flag else [(e,f),(e,f-13),(e-10,f-13),(e-10,f)],GOLD,4)
    for s in (-1,1):flowers(c,s*16,2,0,seed=s+17,spread=6)


def picnic(c,stocked=True):
    # Rear bench, trestles, tabletop, foreground bench in depth order.
    for x in (-43,43):
        box(c,x-4,x+4,39,46,0,25,WOOD)
    box(c,-61,61,35,53,25,30,WOOD)
    for x in (-42,42):
        for dd in (8,30):brace(c,(x,dd,0),(x,19,58),WOOD,7)
        brace(c,(x,0,25),(x,53,25),WOOD,5)
    box(c,-59,59,8,36,56,63,WOOD)
    for dd in (15,23,31):c.line([p(-57,dd,63.5),p(57,dd,63.5)],WOOD[0],.8)
    if stocked:
        for j in range(4):
            for i in range(4):
                x=-17+i*8.5;d=8+j*7;pal=FABRIC if (i+j)%2 else CREAM
                paint(c,[p(x,d,64),p(x+8.5,d,64),p(x+8.5,d+7,64),p(x,d+7,64)],pal,i+j,edge=None)
        for i in range(4):
            x=-17+i*8.5;paint(c,[p(x,8,64),p(x+8.5,8,64),p(x+8.5,8,48),p(x,8,48)],FABRIC if i%2 else CREAM,i,edge=None)
        goods(c,-30,19,64,'bread')
        a,b=p(22,22,64);oval(c,a,b-7,8,10,GLAZE,3);flowers(c,22,22,79,seed=6,spread=6)
    for x in (-43,43):box(c,x-4,x+4,-8,1,0,25,WOOD)
    box(c,-61,61,-12,5,25,30,WOOD)


def trellis(c,planted=True):
    for x in (-53,53):
        box(c,x-14,x+14,0,26,0,13,PLASTER);box(c,x-5,x+5,9,17,13,106,WOOD)
    a,b=p(0,13,106);stroke(c,arc(a,b,53,25,pi,2*pi,36),WOOD,9)
    for x in range(-49,50,16):
        h=106+25*(1-(x/53)**2)**.5
        brace(c,(x,5,h),(x,31,h),BRASS,3)
    emblem(c,a,b-25,8)
    if planted:
        rng=Random(23)
        for s in (-1,1):
            pts=[p(s*53+6*sin(i*pi/3),7,12+i*9) for i in range(12)]
            stroke(c,curve(pts),GREEN,3.4)
            for x,y in pts:
                for sign in (-1,1):c.oval((x+sign*8,y-3),8,3.6,GREEN[2],GREEN[0],.6,angle=-sign*37)
            for x,y in pts[1::3]:
                r=rng.uniform(5,8);c.disk((x+s*8,y-7),r,(139,219,198,115),GLAZE[3],.8);c.disk((x+s*8-2,y-9),1.5,FOAM,None)
            flowers(c,s*53,7,13,seed=s+40)


def umbrella(c,x,d,h=0):
    a,b=p(x,d,h+82)
    brace(c,(x,d,h),(x,d,h+82),WOOD,3.6)
    for i in range(6):
        x0=a-31+i*62/6;x1=a-31+(i+1)*62/6
        # Trace each cloth panel's outer boundary once. A chord across the
        # scallop would double back and leave the main canopy unfilled.
        pts=[(a,b-13)]+arc((x0+x1)/2,b+9,62/12,4,0,pi,10)
        paint(c,pts,CANVAS if i%2 else PASTA,i,edge=CANVAS[0],width=.65)
        c.line([(a,b-12),(x0,b+8)],PASTA[3],.65)
    oval(c,a,b-13,3.5,4,BRASS,5)


def cafe_table(c,x,d,h=0):
    cylinder(c,x,d,h,h+3,12,IRON,seed=2)
    cylinder(c,x,d,h+3,h+29,3.2,WOOD,seed=3)
    oval(c,*p(x,d,h+30),18,6,CREAM,4)
    for s in (-1,1):
        cylinder(c,x+s*26,d-2,h,h+17,2.7,WOOD,seed=3)
        oval(c,*p(x+s*26,d-2,h+18),7,3,TOAST,4)


def terrace(c,furnished=True):
    # Upper deck with stone legs and a low arched front facade. Stair at right.
    for x in (-83,0,83):box(c,x-8,x+8,0,46,0,35,STONE)
    for x in (-42,42):
        a,b=p(x,0,7)
        stroke(c,arc(a,b,38,25,pi,2*pi,32),PLASTER,11)
    box(c,-91,91,0,46,31,40,PLASTER)
    # Far stair rises from the right ground to the platform at x=91.
    for j in range(5):box(c,91+j*7,98+j*7,0,30,0,40-j*8,STONE)
    if furnished:
        for x in (-43,43):umbrella(c,x,30,40);cafe_table(c,x,21,40)
    for x in (-87,0,87):box(c,x-3,x+3,-2,5,40,55,BRASS)
    brace(c,(-87,0,54),(87,0,54),BRASS,3)
    flowerpot(c,-75,5,40)


def notice(c,posted=True):
    for x in (-41,41):
        box(c,x-8,x+8,0,19,0,8,STONE);box(c,x-4,x+4,5,13,8,122,WOOD)
    box(c,-48,48,4,15,31,113,WOOD)
    for h in range(40,108,12):c.line([p(-46,3,h),p(46,3,h)],WOOD[0],.7)
    if posted:
        for x,h,w,t in ((-24,77,27,42),(19,86,33,34),(15,45,24,20)):
            a,b=p(x,2,h);paint(c,[(a-w/2,b-t/2),(a+w/2,b-t/2+1),(a+w/2-2,b+t/2),(a-w/2+1,b+t/2-1)],PAPER,x+h)
            c.disk((a,b-t/2+3),1.6,BRASS[0],None)
            for dy in range(-int(t/2)+10,int(t/2)-4,5):c.line([(a-w*.31,b+dy),(a+w*.29,b+dy)],PAPER[0],.65)
    roof(c,55,20,121,21,PASTA)
    emblem(c,*p(0,-6,128),8)
    for x in (-48,48):lantern(c,*p(x,-2,104))


def vendor(c,stocked=True):
    # Far wheel and legs, cart box, merchandise, canopy, front wheel.
    waterwheel(c,*p(-35,33,20),15)
    box(c,-50,50,0,35,19,26,WOOD);box(c,-49,49,0,35,26,50,GLAZE)
    for x in (-45,45):box(c,x-3,x+3,29,35,50,106,WOOD)
    box(c,-55,55,-3,38,50,55,WOOD)
    if stocked:
        for x,kind in ((-33,'bread'),(0,'cheese'),(30,'soda')):goods(c,x,14,55,kind)
    for x in (-45,45):box(c,x-3,x+3,0,6,55,106,WOOD)
    awning(c,hw=54,d=23,h=94,pal=CANVAS);box(c,-55,55,18,33,109,115,WOOD)
    emblem(c,*p(0,-4,36),7)
    for d in (4,27):brace(c,(48,d,38),(79,d,48),WOOD,4)
    waterwheel(c,*p(-34,-3,20),20)
    box(c,38,44,0,8,0,23,WOOD);lantern(c,*p(44,-3,86))


def bench(c,planted=True):
    # Decorative arched slatted back, stone arm supports, open below seat.
    a,b=p(0,22,49)
    stroke(c,arc(a,b,53,26,pi,2*pi,32),WOOD,6)
    for x in range(-48,49,12):
        h=49+26*(1-(x/53)**2)**.5
        brace(c,(x,22,24),(x,22,h),WOOD,3.4)
    box(c,-55,55,4,23,24,30,WOOD)
    for x in (-56,56):
        box(c,x-8,x+8,0,30,0,40,STONE)
        box(c,x-10,x+10,-2,32,38,44,PLASTER)
        box(c,x-7,x+7,-1,1,5,25,GLAZE)
    emblem(c,a,b-24,8)
    if planted:
        for s in (-1,1):flowers(c,s*65,8,3,seed=s+52,spread=8)


def music_stand(c,x=0,d=0,h=0):
    for s in (-1,1):brace(c,(x,d,h+3),(x+s*12,d+6,h),WOOD,2.4)
    brace(c,(x,d,h+1),(x,d,h+36),BRASS,3)
    a,b=p(x,d,h+36)
    paint(c,[(a-13,b-11),(a+13,b-11),(a+11,b+3),(a-11,b+3)],WOOD,5)
    for s in (-1,1):
        paint(c,[(a,b-10),(a+s*11,b-13),(a+s*11,b),(a,b+1)],PAPER,4)
        for dy in (-8,-5,-2):c.line([(a+s*2,b+dy),(a+s*9,b+dy-1)],PAPER[0],.5)
        c.disk((a+s*6,b-3),1.1,INK,None);c.line([(a+s*6+1,b-3),(a+s*6+1,b-8)],INK,.7)


def gazebo(c,decorated=True):
    a,b=p(0,23,0)
    cylinder(c,0,23,0,8,70,STONE,ry=24,seed=4)
    cylinder(c,0,23,8,14,61,PLASTER,ry=20,seed=5)
    for x in (-48,48):box(c,x-4,x+4,38,46,14,118,WOOD)
    if decorated:music_stand(c,0,24,14)
    for x in (-48,48):
        box(c,x-4,x+4,3,11,14,118,WOOD);box(c,x-7,x+7,1,13,14,23,GLAZE)
    # Domed tile roof: separate radial bands and ribs.
    a,b=p(0,23,121)
    pts=curve([(a-72,b),(a-60,b-13),(a-31,b-34),(a,b-48),(a+31,b-34),(a+60,b-13),(a+72,b)])
    paint(c,pts,PASTA,12)
    for k in (0.25,.5,.75):stroke(c,curve([(a-72*k,b-48*(1-k)),(a,b-48*(1-k)+5),(a+72*k,b-48*(1-k))]),TOAST,1.7)
    for s in (-1,1):
        for t in (.35,.67,.96):c.line(curve([(a,b-45),(a+s*38*t,b-27),(a+s*72*t,b)]),PASTA[0],.9)
    oval(c,a,b-49,6,7,BRASS,3);stroke(c,arc(a,b,72,10,0,pi,30),BRASS,4)
    if decorated:
        for x in (-35,0,35):pennant(c,*p(x,3,112),w=20,h=22)
        for x in (-47,47):lantern(c,*p(x,1,111))
        for s in (-1,1):flowerpot(c,s*57,0,3)
    for j in range(3):box(c,-23-j*4,23+j*4,-6-j*5,1-j*5,0,12-j*4,STONE)


GROUPS = (
    ((190,76),'stone',(('street_paving_decorative',paving),('street_paving_plain',partial(paving,ornate=False)))),
    ((208,128),'stone',(('arched_village_bridge',arch_bridge),('arched_bridge_bare',partial(arch_bridge,rail=False)))),
    ((202,160),'ceramic',(('plaza_fountain_fizzing',plaza_fountain),('plaza_fountain_quiet',partial(plaza_fountain,active=False)))),
    ((120,202),'metal',(('public_clock_post',clock_post),('public_clock_post_noon',partial(clock_post,hour=12,minute=0)))),
    ((132,230),'stone',(('bell_tower',bell_tower),('bell_tower_empty',partial(bell_tower,with_bell=False)))),
    ((144,220),'stone',(('noodle_hero_statue',statue),)),
    ((182,152),'wood',(('market_awning_stall',stall),('market_awning_stall_empty',partial(stall,stocked=False)))),
    ((178,180),'wood',(('festival_garland_arch',garland_arch),('festival_arch_bare',partial(garland_arch,festive=False)))),
    ((110,144),'metal',(('village_mailbox_flag_up',mailbox),('village_mailbox_flag_down',partial(mailbox,flag=False)))),
    ((172,136),'wood',(('picnic_table_set',picnic),('picnic_table_empty',partial(picnic,stocked=False)))),
    ((168,180),'wood',(('soda_garden_trellis',trellis),('garden_trellis_bare',partial(trellis,planted=False)))),
    ((268,176),'stone',(('outdoor_dining_terrace',terrace),('outdoor_terrace_empty',partial(terrace,furnished=False)))),
    ((150,180),'wood',(('public_notice_board',notice),('public_notice_board_empty',partial(notice,posted=False)))),
    ((170,150),'wood',(('handcart_vendor_stand',vendor),('handcart_vendor_empty',partial(vendor,stocked=False)))),
    ((174,112),'wood',(('plaza_bench',bench),('plaza_bench_plain',partial(bench,planted=False)))),
    ((186,216),'wood',(('music_gazebo',gazebo),('music_gazebo_empty',partial(gazebo,decorated=False)))),
    ((84,106),'wood',(('music_stand',music_stand),)),
    ((62,65),'metal',(('civic_bell',lambda c:bell_shape(c,144,152)),)),
)
ART = {}
for size, material, variants in GROUPS:
    peers = tuple(fn for _, fn in variants)
    for name, draw in variants:
        ART['noodle_civic_' + name] = registered(size, draw, peers, material)
TARGETS = targets(ART)
