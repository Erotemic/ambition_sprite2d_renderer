"""Spaghetti Temple architecture, rendered from procedural contours.

Food surfaces are structural motifs, not appliances. Alternative states use
common registration; separate art components do not imply collision or a
runtime joint. No ground shadows, tomato waterfalls, or flaming meatballs.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from PIL import Image

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve, clipped, contour_mask
from .noodle_restaurant import paint, oval, rounded, arc, stroke, INK, STEEL, IRON, TEAL, WOOD, MAPLE, CREAM, GREEN
from .noodle_foodworks import p, box, panel, brace, bolts, registered, BRASS, COPPER, STONE, DOUGH
from .noodle_dungeon import cord, emblem, lantern, chain, wheel
from .noodle_utensils import draw_colander

PASTA = ('#986431','#cc9544','#f0c773','#fff1b6')
TOAST = ('#8e5734','#ba7940','#e3ae64','#ffe0a0')
CHEESE = ('#b68b4b','#dfba71','#f3dc98','#fff4c7')
RICOTTA = ('#aaa084','#d8c7a4','#f0e4be','#fff8dc')
SPINACH = ('#455637','#70894b','#a5b76c','#e4e9b0')
PESTO = ('#394e31','#67813c','#99af51','#d9e6a1')
FIZZ = ('#477e76','#85c4a4','#bde5c8','#effbea')
FOAM = '#effbe2'
TILE = ('#4d5f5c','#778780','#b1b7a1','#e4e0c7')


def noodle(c,pts,width=3.,pal=PASTA):
    cord(c,pts,pal,width)


def masonry(c,x0,x1,h0,h1,d=0,seed=7):
    """Mortared blocks on the front face of a stone solid."""
    rng=Random(seed)
    for row,h in enumerate(range(int(h0)+14,int(h1),16)):
        c.line([p(x0,d-.2,h),p(x1,d-.2,h)],STONE[0],.85)
        c.line([p(x0,d-.3,h-1),p(x1,d-.3,h-1)],STONE[3],.55)
        for x in range(int(x0)+12+(row%2)*8,int(x1)-4,25):
            c.line([p(x,d-.3,h),p(x,d-.3,min(h+16,h1))],STONE[0],.75)
    for _ in range(max(5,int((x1-x0)*(h1-h0)/220))):
        x=rng.uniform(x0+2,x1-2); h=rng.uniform(h0+2,h1-2)
        c.line([p(x,d-.4,h),p(x+rng.uniform(1,3),d-.4,h+.4)],STONE[0],.5)


def post(c,x,d=12,h=105,ornate=True):
    box(c,x-15,x+15,d-5,d+23,0,8,STONE)
    box(c,x-11,x+11,d-2,d+20,8,h-12,STONE)
    masonry(c,x-11,x+11,8,h-12,d-2,seed=11)
    for xx in (x-7,x+6):
        brace(c,(xx,d-3,17),(xx,d-3,h-18),TILE,1.9)
    box(c,x-13,x+13,d-4,d+22,10,18,TEAL)
    box(c,x-14,x+14,d-5,d+24,h-15,h-5,TEAL)
    box(c,x-15,x+15,d-6,d+25,h-5,h,BRASS)
    if ornate:
        emblem(c,*p(x,d-6.4,h-10),5)
        a,b=p(x,d+8,h+4); oval(c,a,b,6,5,BRASS,5,kind='metal')


def bundled_deck(c,left=-91,right=91,h=50,depth=33):
    # Eight parallel top strands, then the exposed rounded front bundle.
    for i in reversed(range(10)):
        d=depth*i/9
        noodle(c,curve([p(left,d,h),p((left+right)/2,d,h-3),p(right,d,h)]),4.4)
    for j in reversed(range(5)):
        z=h-3-j*3.1
        noodle(c,curve([p(left,0,z),p((left+right)/2,0,z-3),p(right,0,z)]),4.4)
    # Binding bands wrap across the entire deck and descend down its front.
    for x in (left+9,(left+right)/2,right-9):
        box(c,x-4,x+4,-1,depth+2,h-19,h-16,BRASS)
        for d in (depth,0):
            brace(c,(x,d,h-17),(x,d,h+2),BRASS,6.5)
        brace(c,(x,-1,h+2),(x,depth+1,h+2),BRASS,6.5)
    for x in (left,right):
        # A glimpse of clustered cut strand ends at the bridge's near edge.
        a,b=p(x,0,h-9)
        for dx,dy in ((0,-6),(-2,-2),(2,-2),(0,2),(2,6),(-2,6)):
            c.oval((a+dx,b+dy),2.5,2.05,PASTA[2],PASTA[0],.6)
            c.disk((a+dx-.4,b+dy-.5),.65,PASTA[3],None)


def bridge(c):
    # Front and rear suspension cords share continuous, gently sagging paths.
    for d in (33,0):
        if d: 
            for x in (-94,94): post(c,x,d,108,False)
        pts=curve([p(-94,d,100),p(-47,d,76),p(0,d,68),p(47,d,76),p(94,d,100)])
        noodle(c,pts,3.4)
        for x in (-70,-35,0,35,70):
            h=68+32*(abs(x)/94)**2
            noodle(c,[p(x,d,h),p(x,d,50)],2.5)
        if d: bundled_deck(c)
    for x in (-94,94): post(c,x,-5,108)


def rope_ladder(c,long=False):
    x0,x1=117,171; top=45 if long else 87; end=226
    for x in (x0,x1):
        noodle(c,curve([(x,top),(x-1,(top+end)/2),(x,end)]),5)
        # Two strands of a twisted rope with repeating diagonal seams.
        for y in range(top+4,end-2,7):
            c.line([(x-2,y+2),(x+2,y-1)],PASTA[0],.7)
    for y in range(top+15,end-2,19):
        noodle(c,curve([(x0,y),(144,y+1),(x1,y)]),4.8)
        for x in (x0,x1):
            stroke(c,arc(x,y,5.7,5.2,.1,2*pi-.1),PASTA,2.5)
            c.line([(x-3,y+2),(x+3,y-2)],PASTA[3],.7)
    for x in (x0,x1):
        noodle(c,curve([(x,top+4),(x-5,top-7),(x,top-14),(x+5,top-7),(x,top+4)]),3.7)


def tubular(c,pts,w=29,pal=PASTA):
    """Curved pasta tube with longitudinal highlights, not a solid arch block."""
    c.line(pts,pal[0],w+2.4)
    c.line(pts,pal[1],w)
    c.line([(x-1.5,y-1) for x,y in pts],pal[2],w*.74)
    c.line([(x-4,y-3) for x,y in pts],pal[3],w*.15)
    for x,y in (pts[0],pts[-1]):
        c.disk((x,y),w/2,pal[1],None)


def mouth(c,x,y,rx=19,ry=24,angle=0):
    # A recessed, visibly hollow lumen and continuous thick pasta rim.
    c.oval((x,y),rx,ry,PASTA[0],INK,.9,angle=angle)
    c.oval((x,y),rx*.76,ry*.76,'#654529',PASTA[1],1.2,angle=angle)
    c.oval((x,y+2),rx*.63,ry*.60,'#483627',None,angle=angle)
    c.oval((x-1,y-1),rx*.94,ry*.94,None,PASTA[3],1.1,angle=angle)


def macaroni_arch(c):
    for x in (-65,65): post(c,x,17,74)
    a,b=p(0,15,69)
    pts=arc(a,b,66,88,pi,2*pi,72)
    tubular(c,pts,27)
    # Longitudinal ribs follow the arch and stop short of the rim.
    for off in (-5,5): c.line(arc(a,b,66+off,88+off,pi+.06,2*pi-.06),PASTA[1],1.05)
    for t in (pi+.46,pi+pi/2,2*pi-.46):
        x,y=a+66*cos(t),b+88*sin(t)
        c.oval((x,y),17,7,TEAL[1],TEAL[0],1.0,angle=(t-pi/2)*180/pi)
        c.disk((x,y),2.4,BRASS[2],INK,.5)
    emblem(c,a,b-88,10)
    for x in (-1,1):
        a,b=p(65*x,8,86); e,f=p(91*x,4,83)
        stroke(c,curve([(a,b),(a+13*x,b-8),(e,f)]),BRASS,3.0)
        lantern(c,e,f+5)


def cannelloni(c):
    x,y=100,159; end=222
    # Straight large tube, horizontal opening faces toward the viewer.
    poly=[(x,y-35),(end,y-27)]+arc(end,y,13,27,-pi/2,pi/2,32)+[(x,y+35)]
    paint(c,poly,PASTA,13)
    for off in (-24,-13,0,13,24):
        c.line(curve([(x+6,y+off),(160,y+off*.91),(end,y+off*.8)]),PASTA[1],1.1)
    mouth(c,x,y,23,35)


def elbow(c):
    pts=curve([(96,199),(148,199),(189,183),(200,142),(200,100)])
    tubular(c,pts,44)
    for shift in (-9,9): c.line(curve([(x+shift*.45,y+shift*.75) for x,y in pts]),PASTA[1],1.0)
    mouth(c,96,199,15,23)
    mouth(c,200,100,22,11)


def lasagna_block(c,x0,x1,h0,h1,d=34):
    """White lasagna: spinach, ricotta, pasta and golden cheese."""
    box(c,x0,x1,0,d,h0,h1,DOUGH)
    for h in range(int(h0)+3,int(h1)-6,11):
        box(c,x0,x1,-.25,d,h,h+4,SPINACH)
        box(c,x0,x1,-.5,d,h+4,h+7,RICOTTA)
        a,b=p(x0,-1,h+8); pts=[(a+(x1-x0)*i/60,b+1.3*sin(i*pi/3)) for i in range(61)]
        noodle(c,pts,2.5)
        c.line([p(x1+.1,0,h+8),p(x1+.1,d,h+8)],CHEESE[2],1.5)
    # Soft, scalloped top layer with toasted specks and herb flecks.
    top=[p(x0,0,h1),p(x0,d,h1),p(x1,d,h1),p(x1,0,h1)]
    paint(c,top,CHEESE,4)
    a,b=p(x0,0,h1); pts=[(a+(x1-x0)*i/64,b+2+1.7*sin(i*pi/4)) for i in range(65)]
    noodle(c,pts,4.3,CHEESE)
    rng=Random(17+int(x0)+int(h1))
    for _ in range(int((x1-x0)*.48)):
        x=rng.uniform(x0+3,x1-3); dd=rng.uniform(4,d-4); xx,yy=p(x,dd,h1+.2)
        c.oval((xx,yy),rng.uniform(.7,2),.65,rng.choice((TOAST[1],CHEESE[3],SPINACH[1])),None,angle=-18)


def lasagna(c,steps=False):
    if steps:
        # The projection exposes front and right faces. The plinth is below
        # the food, and each higher/rightward block occludes its left neighbor's
        # internal right face. Paint back-to-front in that order.
        box(c,-88,85,0,44,0,8,STONE)
        for i in range(3):
            x0=-86+57*i; x1=x0+57
            lasagna_block(c,x0,x1,8,43+37*i,43)
    else:
        lasagna_block(c,-76,76,0,37,44)


def ravioli(c,x,y,rx=33,ry=15,cracked=False):
    # Projected crimped edge is a single scalloped pillow, not a plain square.
    pts=[]
    for i in range(96):
        t=2*pi*i/96; ct,st=cos(t),sin(t)
        k=1+.045*cos(24*t)
        pts.append((x+rx*k*(1 if ct>=0 else -1)*abs(ct)**.56,
                    y+ry*k*(1 if st>=0 else -1)*abs(st)**.56))
    paint(c,[(xx,yy+4) for xx,yy in pts],TOAST,2)
    paint(c,pts,CHEESE,3)
    rounded(c,x,y-2,rx*.75,ry*.69,CHEESE,r=5,seed=6,edge=PASTA[1])
    for i in range(0,96,4):
        xx,yy=pts[i]; c.line([(xx,yy),(x+(xx-x)*.85,y+(yy-y)*.81)],PASTA[0],.7)
    c.line(curve([(x-rx*.61,y-3),(x-rx*.30,y-ry*.42),(x+rx*.38,y-ry*.45)]),CHEESE[3],1.2)
    if cracked:
        c.line([(x-7,y-ry*.7),(x+2,y-4),(x-3,y+1),(x+8,y+ry*.65)],PASTA[0],1.7)
        c.line([(x-6,y-ry*.7),(x+3,y-4),(x-2,y+1)],CHEESE[3],.65)


def ravioli_pedestal(c,cracked=False):
    box(c,-27,27,5,29,0,8,STONE)
    box(c,-15,15,10,24,8,48,TILE)
    box(c,-25,25,5,30,48,58,TEAL)
    emblem(c,*p(0,4,53),5)
    ravioli(c,*p(0,17,65),38,17,cracked)


def nest(c,x,y,rx=66,ry=19):
    rng=Random(29)
    # Interlaced loops, some trailing ends break the flat silhouette.
    for i in range(20):
        a=rx*(.67+.33*rng.random()); b=ry*(.55+.43*rng.random()); phase=rng.uniform(0,2*pi)
        pts=[(x+a*cos(t+phase)+3*sin(3*t),y-8+i*.62+b*sin(t+phase)+1.8*cos(4*t)) for t in [2*pi*j/64 for j in range(65)]]
        noodle(c,pts,4.4)
    for dx,dy in ((-43,24),(-12,35),(33,28)):
        noodle(c,curve([(x+dx-9,y+5),(x+dx,y+15),(x+dx+2,y+dy),(x+dx+8,y+dy-4)]),4.)
    for _ in range(13):
        xx=x+rng.uniform(-rx*.65,rx*.65); yy=y+rng.uniform(-ry*.65,ry*.5)
        c.oval((xx,yy),2.2,1.1,SPINACH[2],SPINACH[0],.5,angle=rng.uniform(-60,60))


def nest_platform(c):
    for x in (-57,57): box(c,x-15,x+15,0,27,0,8,STONE)
    a,b=p(0,9,8)
    stroke(c,arc(a,b,57,62,pi,2*pi),STONE,20)
    stroke(c,arc(a,b,57,62,pi+.1,2*pi-.1),TEAL,10)
    box(c,-68,68,0,37,63,72,TILE)
    emblem(c,*p(0,-1,66),7)
    nest(c,*p(0,18,80),70,20)


def colander_platform(c,hanging=False):
    im=draw_colander(); im=im.crop(im.getbbox()); w=158; h=round(im.height*w/im.width)
    x,y=144-w//2,126 if not hanging else 103
    if hanging:
        for xx in (76,212): chain(c,xx,28,y+32)
        brace(c,(-85,10,207),(85,10,207),BRASS,6.)
    else:
        for xx in (-55,55):
            box(c,xx-13,xx+13,1,28,0,8,STONE)
            brace(c,(xx,15,8),(xx*.58,15,49),TEAL,10)
        box(c,-28,28,7,29,0,8,STONE)
        box(c,-14,14,11,24,8,44,TEAL)
        emblem(c,*p(0,9,17),6)
    # Reuse the actual perforated shell from the held-utensil renderer.
    c.image.alpha_composite(im.resize((w*c.s,h*c.s),Image.Resampling.LANCZOS),(x*c.s,y*c.s))


def fork_pillar(c,x):
    a,b=p(x,9,24)
    pts=[(a-5,b),(a-5,b-62),(a-18,b-79),(a-20,b-122)]
    for i in range(4):
        u=a-20+i*11
        pts += [(u,b-131),(u+7,b-131),(u+8,b-96)]
        if i!=3: pts += [(u+10,b-94),(u+11,b-122)]
    pts += [(a+18,b-79),(a+5,b-62),(a+5,b)]
    paint(c,curve(pts,closed=True),STEEL,12,kind='metal')
    for i in range(4): c.line([(a-17+i*11,b-125),(a-15+i*11,b-102)],STEEL[3],1.15)
    box(c,x-12,x+12,0,23,0,10,STONE)
    box(c,x-9,x+9,2,21,10,28,BRASS)


def gate_leaf(c,x0=-48,x1=48,h0=13,h1=111):
    a,b=p((x0+x1)/2,15,h1); rx=(x1-x0)/2
    stroke(c,arc(a,b,rx,25,pi,2*pi),BRASS,4)
    for i in range(9):
        t=i/8; x=x0+(x1-x0)*t; hh=h1+25*sin(pi*t)
        brace(c,(x,15,h0),(x,15,hh),BRASS,3.3)
    for hh in (h0,h0+47): brace(c,(x0,15,hh),(x1,15,hh),BRASS,4.5)
    emblem(c,*p((x0+x1)/2,14,h0+47),8)


def fork_gate(c,opened=False):
    for x in (-67,67):
        post(c,x,19,103,False)
        fork_pillar(c,x)
    if opened:
        # The raised gate remains inside the same architectural frame.
        gate_leaf(c,-48,48,99,165)
    else: gate_leaf(c)
    for sign in (-1,1):
        a,b=p(67*sign,2,105); e,f=p(87*sign,2,88)
        stroke(c,curve([(a,b),(a+20*sign,b),(e,f-4)]),BRASS,3.1)
        lantern(c,e,f)
    if opened:
        # Retaining rails reach the raised leaf instead of leaving it floating.
        for xx in (-49,49):
            brace(c,(xx,16,99),(xx,16,171),IRON,3.1)
            for hh in (112,159): c.disk(p(xx,15,hh),2.2,BRASS[2],INK,.6)


def shell(c):
    x,y=144,215
    # Conchiglie fan profile: repeated ridges flow from the narrow heel.
    outer=[]
    for i in range(81):
        t=pi+pi*i/80; r=1+.032*cos(20*t)
        outer.append((x+61*r*cos(t),y+98*r*sin(t)))
    pts=outer+[(x+31,y+8),(x-31,y+8)]
    paint(c,curve(pts,closed=True),PASTA,4)
    inner=[(x+(xx-x)*.86,y+(yy-y)*.83) for xx,yy in outer]+[(x+23,y+1),(x-23,y+1)]
    paint(c,inner,('#895b35','#c18d47','#e5ba69','#fff2b3'),8)
    for t in [pi+.15+i*(pi-.3)/12 for i in range(13)]:
        xx,yy=x+52*cos(t),y+82*sin(t)
        pts=curve([(x,y-1),(x+(xx-x)*.4,y+(yy-y)*.31),(xx,yy)])
        c.line(pts,PASTA[0],1.55)
        c.line([(a-1,b-.6) for a,b in pts],PASTA[3],.85)


def alcove(c):
    for x in (-69,69): post(c,x,11,78,False)
    a,b=p(0,11,74)
    stroke(c,arc(a,b,69,83,pi,2*pi),STONE,19)
    for i in range(11):
        t=pi+i*pi/10
        c.line([(a+61*cos(t),b+75*sin(t)),(a+78*cos(t),b+92*sin(t))],STONE[0],1.2)
    shell(c)
    box(c,-72,72,0,40,0,10,STONE)
    box(c,-59,59,0,38,10,19,CHEESE)
    emblem(c,a,b-83,9)
    lantern(c,a,b-67)


def breadrail(c):
    for x in (-72,72): post(c,x,11,58)
    rng=Random(11)
    for h in (25,45):
        pts=curve([p(-65,3,h),p(0,3,h+1),p(65,3,h)])
        stroke(c,pts,TOAST,10)
        for x in range(-58,65,13):
            a,b=p(x,3,h)
            c.line(curve([(a-4,b+4),(a,b),(a+4,b-4)]),TOAST[0],.9)
            c.line([(a-3,b+3),(a+4,b-3)],TOAST[3],.65)
        for _ in range(29):
            a,b=p(rng.uniform(-62,62),3,h+rng.uniform(-2.8,2.8))
            c.oval((a,b),1.15,.48,CHEESE[3],None,angle=rng.uniform(-60,60))


def fizz_column(c,x=144,y=92,h=119,wide=44):
    # Separate translucent liquid stream; no wall baked behind this prop.
    d=Canvas(c.size,super_scale=c.s); rng=Random(39)
    for i in range(7):
        xx=x-wide/2+wide*i/6
        pts=curve([(xx,y),(xx+rng.uniform(-2,2),y+h*.25),(xx+rng.uniform(-3,3),y+h*.70),(xx,y+h)])
        d.line(pts,(111,196,161,145),wide/7+3)
        d.line([(a-1,b) for a,b in pts],(219,249,219,195),1.4)
    for i in range(60):
        xx=x+rng.uniform(-wide*.48,wide*.48); yy=y+rng.uniform(2,h-2); r=rng.uniform(.65,2.4)
        d.oval((xx,yy),r,r,None,(229,254,229,215),.85)
    c.image.alpha_composite(d.image)
    for i in range(29):
        xx=x+rng.uniform(-wide*.72,wide*.72); yy=y+h+rng.uniform(-6,7)
        c.disk((xx,yy),rng.uniform(1.2,3.8),rng.choice((FIZZ[2],FOAM,FIZZ[3])),None)
    for xx,yy,r in ((x-24,y-6,3),(x+20,y-13,4),(x-15,y-21,2.5),(x+8,y-26,3)):
        c.oval((xx,yy),r,r,None,FIZZ[3],1.)


def soda_fountain(c,active=False):
    # Freestanding tiled fountain niche with a mouth and a catching basin.
    box(c,-68,68,12,32,8,139,TILE)
    masonry(c,-68,68,8,139,12)
    for x in (-62,62): post(c,x,3,148,False)
    box(c,-75,75,0,36,139,151,STONE)
    box(c,-55,55,0,23,123,137,TEAL)
    x,y=p(0,7,121)
    rounded(c,x,y,36,19,BRASS,r=11,kind='metal')
    rounded(c,x,y+3,26,11,IRON,r=6,kind='metal')
    emblem(c,x,y-19,8)
    # Back of basin, liquid, stream, then the front rim.
    a,b=p(0,12,18)
    oval(c,a,b,71,23,STONE,6)
    oval(c,a,b,62,17,IRON,7)
    if active:
        oval(c,a,b,60,15,FIZZ,8)
        fizz_column(c,x,y+7,b-y-7,43)
    c.poly(arc(a,b,71,23,0,pi,40)+arc(a,b+8,60,14,pi,0,40),STONE[1],STONE[0],.9)
    stroke(c,arc(a,b,69,21,0,pi),BRASS,3.)
    if active:
        for dx,dy,r in ((-34,-1,2.7),(-20,-6,2),(30,3,3.2),(15,5,2.2)):
            c.oval((a+dx,b+dy),r,r*.62,None,FIZZ[3],.85)


def pesto_pipe(c,active=False):
    for x in (-36,52): box(c,x-19,x+19,4,29,0,9,STONE)
    box(c,-45,-31,14,29,9,92,TILE)
    box(c,-49,-27,12,31,86,96,BRASS)
    box(c,39,65,10,28,9,40,TEAL)
    a,b=112,131
    pts=curve([(196,195),(196,92),(172,65),(125,66),(a,92),(a,b)])
    stroke(c,pts,COPPER,32)
    for x,y in ((196,175),(196,112),(169,66),(a,105)):
        if y==66: rounded(c,x,y,5,18,BRASS,r=2,kind='metal')
        else: rounded(c,x,y,18,5,BRASS,r=2,kind='metal')
    oval(c,a,b,26,22,BRASS,3,kind='metal')
    oval(c,a,b,19,16,IRON,4,kind='metal')
    for t in [2*pi*i/9 for i in range(9)]: c.disk((a+22*cos(t),b+18*sin(t)),1.65,BRASS[3],INK,.5)
    wheel(c,196,141,17)
    if active:
        pts=curve([(a-15,b+1),(a-10,b+28),(a-14,208),(a-30,223),(a-3,227),(a+28,224),(a+15,216),(a+10,b+24),(a+15,b+1)],closed=True)
        paint(c,pts,PESTO,10)
        rng=Random(84)
        for i in range(27):
            x=a+rng.uniform(-8,8); y=rng.uniform(b+4,218)
            c.oval((x,y),rng.uniform(.75,1.8),1,rng.choice((PESTO[0],PESTO[3])),None)
        c.line(curve([(a-9,b+7),(a-5,b+33),(a-8,205),(a-15,219)]),PESTO[3],1.7)


def parmesan(c,wall=False):
    rng=Random(4)
    if wall:
        # A Swiss-like perforated cheese wall, explicitly actual holes.
        pts=[(80,232),(82,81),(181,67),(218,88),(220,232)]
        d=Canvas(c.size,super_scale=c.s)
        paint(d,pts,CHEESE,3)
        d.poly([(181,67),(218,88),(220,232),(181,232)],CHEESE[1],CHEESE[0],.9)
        for x,y,r in ((106,108,11),(150,89,8),(139,142,15),(103,177,9),(161,204,12),(202,139,7),(196,188,9)):
            d.oval((x,y),r+2,r+2,CHEESE[0],None)
            d.oval((x+.7,y-1),r,r,None,(0,0,0,0),1.)
            d.disk((x+.7,y-1),r-1,(0,0,0,0),None)
            d.line(arc(x,y,r+1,r+1,.2,pi-.2),CHEESE[3],1.3)
        c.image.alpha_composite(d.image)
        return
    for i,(x,y,r) in enumerate(((160,183,18),(133,192,25),(145,210,28),(110,220,17),(172,219,18),(180,222,9),(98,228,8),(156,229,10))):
        pts=[(x+r*cos(t)*rng.uniform(.78,1.05),y+r*.72*sin(t)*rng.uniform(.8,1.08)) for t in [2*pi*j/7 for j in range(7)]]
        paint(c,pts,CHEESE,i)
        c.poly([pts[0],pts[1],pts[2],(x,y+1)],CHEESE[1],None)
        c.line([pts[2],pts[3],pts[4]],CHEESE[3],.9)
    for _ in range(83):
        x=144+rng.uniform(-58,58); y=229-rng.uniform(0,13)*(1-abs(x-144)/62)
        c.disk((x,y),rng.uniform(.5,2.5),rng.choice(CHEESE[1:]),None)


def curtain(c,loaded=True):
    for x in (-82,82): post(c,x,14,175,False)
    box(c,-90,90,4,27,166,179,WOOD)
    for x in (-84,84): box(c,x-8,x+8,2,29,165,181,TEAL)
    if loaded:
        for j in range(3):
            a=75+48*j; b=123+48*j
            for i in range(11):
                pts=curve([(a+i*.7,57),(a+6+i*.5,104+i*3),(a+24,129+i*4),(b-5-i*.3,104+i*3),(b-i*.7,57)])
                noodle(c,pts,2.75)
            for i in range(9):
                xx=a+2+i*5; y=105+16*sin(pi*i/8)
                noodle(c,curve([(xx,y),(xx+1,y+34),(xx-1,y+55+(i%3)*5)]),2.6)
    for x in (75,123,171,219):
        c.oval((x,56),3.5,6,None,BRASS[0],2.5)
        c.oval((x-.3,55),3.5,6,None,BRASS[3],.75)


def temple_column(c):
    post(c,0,10,191)
    for h in (43,155):
        for i in range(3): noodle(c,curve([p(-10,7,h+i*3),p(0,7,h+i*3-2),p(10,7,h+i*3)]),2.3)


def frieze(c):
    box(c,-85,85,5,25,0,34,TILE)
    box(c,-88,88,2,28,0,6,BRASS)
    box(c,-88,88,2,28,29,35,BRASS)
    for x in (-60,-30,0,30,60):
        a,b=p(x,2,17)
        for j in range(3): noodle(c,curve([(a-11,b-4+j*4),(a-4,b-8+j*4),(a+4,b+1+j*4),(a+11,b-4+j*4)]),2.)
    for x in (-76,76): emblem(c,*p(x,1,17),6)


def sconce(c):
    box(c,-10,10,0,9,6,64,TILE)
    a,b=p(0,0,52)
    stroke(c,curve([(a,b),(a+20,b-7),(a+30,b+1),(a+25,b+9)]),BRASS,4.)
    lantern(c,a+25,b+11)
    emblem(c,a,b,5)


def banner(c):
    x,y=144,75
    stroke(c,[(x-34,y),(x+34,y)],BRASS,5.)
    pts=[(x-28,y+3),(x+28,y+3),(x+28,y+92),(x,y+110),(x-28,y+92)]
    paint(c,pts,TEAL,3,kind='cloth')
    for dx in (-24,24): c.line([(x+dx,y+6),(x+dx,y+90)],BRASS[2],1.6)
    for j in range(4): noodle(c,curve([(x-15,y+32+j*5),(x-6,y+27+j*5),(x+5,y+38+j*5),(x+15,y+32+j*5)]),2.3)
    stroke(c,arc(x,y+53,18,12,0,pi),BRASS,2.)
    c.line([(x-18,y+53),(x+18,y+53)],BRASS[3],1.2)
    c.line([(x-24,y+93),(x,y+106),(x+24,y+93)],BRASS[2],1.8)


GROUPS=(
    ((272,160),'food',(('spaghetti_bridge',bridge),)),
    ((224,76),'food',(('spaghetti_bridge_deck',bundled_deck),)),
    ((88,176),'food',(('spaghetti_rope_ladder_short',rope_ladder),)),
    ((88,220),'food',(('spaghetti_rope_ladder_long',partial(rope_ladder,long=True)),)),
    ((224,208),'food',(('macaroni_archway',macaroni_arch),)),
    ((176,88),'food',(('cannelloni_tunnel',cannelloni),)),
    ((176,168),'food',(('macaroni_elbow',elbow),)),
    ((196,78),'food',(('lasagna_platform',lasagna),)),
    ((216,160),'food',(('lasagna_staircase',partial(lasagna,steps=True)),)),
    ((104,108),'food',(('ravioli_stepping_stone',ravioli_pedestal),('ravioli_stepping_stone_cracked',partial(ravioli_pedestal,cracked=True)))),
    ((96,56),'food',(('ravioli_platform_pad',lambda c:ravioli(c,144,180,36,16)),)),
    ((180,140),'food',(('noodle_nest_platform',nest_platform),)),
    ((160,88),'food',(('noodle_nest_pad',lambda c:nest(c,144,165,64,18)),)),
    ((176,124),'metal',(('colander_platform',colander_platform),)),
    ((204,204),'metal',(('colander_hanging_platform',partial(colander_platform,hanging=True)),)),
    ((224,216),'metal',(('fork_gate_closed',fork_gate),('fork_gate_open',partial(fork_gate,opened=True)))),
    ((120,148),'metal',(('fork_gate_leaf',gate_leaf),)),
    ((204,192),'food',(('pasta_shell_alcove',alcove),)),
    ((148,132),'food',(('pasta_shell_niche',shell),)),
    ((208,94),'food',(('breadstick_railing',breadrail),)),
    ((192,192),'stone',(('soda_fountain_dry',soda_fountain),('soda_fountain_fizzing',partial(soda_fountain,active=True)))),
    ((88,176),'food',(('soda_fizz_column',fizz_column),)),
    ((176,208),'metal',(('pesto_pipe_dry',pesto_pipe),('pesto_pipe_flowing',partial(pesto_pipe,active=True)))),
    ((144,88),'food',(('parmesan_crumble',parmesan),)),
    ((164,184),'food',(('perforated_cheese_wall',partial(parmesan,wall=True)),)),
    ((232,216),'food',(('noodle_curtain_frame',partial(curtain,loaded=False)),('noodle_curtain_loaded',curtain))),
    ((64,224),'stone',(('column',temple_column),)),
    ((208,64),'stone',(('noodle_frieze',frieze),)),
    ((70,100),'metal',(('wall_lantern',sconce),)),
    ((88,136),'cloth',(('banner',banner),)),
)
ART={}
for size,material,variants in GROUPS:
    peers=tuple(fn for _,fn in variants)
    for name,draw in variants:
        ART['noodle_temple_'+name]=registered(size,draw,peers,material)
# Flat elevation revisions preserve the existing target IDs and logical frames.
from ._noodle_flat_art import revise as _revise_flat
_revise_flat(ART)
TARGETS=targets(ART)
