"""Fizzuvius and the Fizzy Flats: static scenic landmark kit.

The mountain and its alternate state are backdrop art, not a walkable room.
The foreground fixtures use the shared foodworks projection and registration.
All artwork is procedural. No baked shadows or source image pixels.
"""
from functools import partial
from math import cos, pi, sin
from random import Random

from ...authoring.common_draw import ContourPen
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve
from .noodle_restaurant import paint, oval, arc, stroke, INK, WOOD, CREAM, GREEN
from .noodle_foodworks import p, box, brace, registered, BRASS, STONE
from .noodle_dungeon import emblem, lantern
from .noodle_temple_architecture import PASTA, TOAST, CHEESE, FOAM, noodle
from .noodle_civilization import PLASTER, GLAZE, roof, basin

FLOWER = ('#b27d2c', '#e9ab34', '#f8d756', '#fff3a1')
CRYSTAL_PINK = ('#986c9e', '#db9eba', '#f3c9dd', '#fff2f9')
CRYSTAL_MINT = ('#518f86', '#87c6ba', '#bcf1de', '#f6fff9')
WATER = ('#4e9aa4', '#7fd6d5', '#b2f0ec', '#ebfffb')
STRATA = ('#526940', '#82965f', '#b1bd83', '#e3e5b3')


def buttercup(c, x, y, r=4):
    for k in range(5):
        t = k * 2 * pi / 5 - pi / 2
        a, b = x + r*.72*cos(t), y + r*.72*sin(t)
        c.oval((a,b),r*.68,r*.54,FLOWER[2],FLOWER[0],.55,angle=t*180/pi)
        c.disk((a-.4,b-.5),r*.20,FLOWER[3],None)
    c.disk((x,y),r*.42,FLOWER[1],FLOWER[0],.5)


def buttercup_bank(c,x,d,h=0,seed=0,spread=18,count=6):
    rng=Random(seed)
    a,b=p(x,d,h)
    for _ in range(count):
        dx,dy=rng.uniform(-spread,spread),rng.uniform(8,19)
        stroke(c,curve([(a+dx*.2,b),(a+dx*.6,b-dy*.55),(a+dx,b-dy)]),GREEN,1.2)
        for s in (-1,1):
            c.oval((a+dx*.7+s*3.3,b-dy*.56),4,2.1,GREEN[2],GREEN[0],.5,angle=-s*32)
        buttercup(c,a+dx,b-dy,rng.uniform(2.5,3.8))


def crystal(c,x,d,h,pal,sx,sy):
    a,b=p(x,d,h)
    tip=(a+sx*.12,b-sy)
    l=(a-sx*.48,b-sy*.68); r=(a+sx*.55,b-sy*.74)
    ll=(a-sx*.50,b); rr=(a+sx*.50,b); mid=(a+sx*.12,b-1)
    c.poly([tip,l,ll,mid,rr,r],pal[1],pal[0],.8)
    c.poly([tip,l,ll,mid],pal[2],None)
    c.poly([tip,r,rr,mid],pal[1],None)
    c.line([tip,(a+sx*.12,b-sy*.65),mid],pal[3],.8)
    c.line([l,(a+sx*.12,b-sy*.65),r],pal[0],.55)
    c.line([tip,l],pal[3],.7)


def crystal_bank(c,x,d,h,seed=0,count=4,spread=16):
    rng=Random(seed)
    for i in range(count):
        crystal(c,x+rng.uniform(-spread,spread),d+rng.uniform(0,3),h,
                CRYSTAL_MINT if i%2 else CRYSTAL_PINK,
                rng.uniform(8,15),rng.uniform(20,47))


def bubble(c,x,y,r):
    # Translucent interior and separate bright crescent/reflection.
    pen=ContourPen(c.image,c.s)
    pen.disk((x,y),r,(144,222,216,55),(205,246,231,205),.8)
    pen.line(arc(x,y,r*.76,r*.76,pi*1.05,pi*1.55,12),FOAM,.8)
    if r>4: pen.disk((x+r*.33,y+r*.35),.7,(233,255,245,180),None)


def fizz(c,x,y,seed=4,height=38,spread=25,count=16):
    rng=Random(seed)
    for i in range(count):
        dy=rng.uniform(1,height); dx=rng.uniform(-spread,spread)*(0.5+dy/height*.5)
        bubble(c,x+dx,y-dy,rng.uniform(1.5,5))


def foam(c,x,y,rx,seed=4):
    rng=Random(seed)
    for i in range(16):
        a=rng.uniform(0,2*pi)
        u=x+rx*cos(a); v=y+rx*.24*sin(a)
        r=rng.uniform(2,4.5)
        c.disk((u,v),r,(202,239,217,225),'#8cbca8',.45)
        c.disk((u-.4,v-.8),r*.58,FOAM,None)


def stepping_stone(c,x,d,h=4,r=13):
    a,b=p(x,d,h)
    oval(c,a,b+3,r,r*.38,TOAST,7)
    oval(c,a,b,r,r*.38,CHEESE,4)
    for dx,dy in ((-5,-1),(3,-2),(5,2),(-2,2)):
        c.disk((a+dx,b+dy),.75,TOAST[0],None)


def fizzy_pool(c,lively=True,stepped=False):
    box(c,-89,89,0,69,0,7,STONE)
    for s in (-1,1): crystal_bank(c,s*70,55,7,20+s,3,9)
    a,b=p(0,33,15)
    basin(c,a,b,81,23,True)
    if stepped:
        box(c,-30,30,42,66,7,17,PLASTER)
        x,y=p(0,52,24)
        basin(c,x,y,30,10,True)
        ContourPen(c.image,c.s).line([(x-5,y+6),(x-5,y+18)],(131,222,217,180),8)
        c.line([(x-7,y+7),(x-7,y+18)],FOAM,.8)
        for i in range(5): stepping_stone(c,-52+i*26,14+(i%2)*7,13,10)
    if lively: fizz(c,a,b-2,7,34,55,14)
    for s in (-1,1): buttercup_bank(c,s*76,4,7,10+s,12,5)


def shell_gateway(c):
    # An open ring, separate supports, no solid panel across the opening.
    for s in (-1,1): crystal_bank(c,s*78,29,4,40+s,3,8)
    for s in (-1,1):
        box(c,s*65-13,s*65+13,0,34,0,8,STONE)
        box(c,s*65-9,s*65+9,4,28,8,49,PLASTER)
    a,b=p(0,7,47)
    for dd,pal in ((21,TOAST),(0,PASTA)):
        x=a+.46*dd; y=b-.42*dd
        outer=arc(x,y,77,64,pi,2*pi,36); inner=arc(x,y,53,43,pi,2*pi,32)
        paint(c,outer+inner[::-1],pal,10)
        for i in range(1,12):
            t=pi+pi*i/12
            c.line([(x+53*cos(t),y+43*sin(t)),(x+77*cos(t),y+64*sin(t))],TOAST[0],.9)
        c.line(arc(x,y,74,61,pi*1.04,pi*1.96,30),CREAM[3],1.1)
    emblem(c,a,b-54,7)
    for s in (-1,1): buttercup_bank(c,s*76,2,5,50+s,8,4)


def ribbon_bridge(c):
    hw=76; dep=24
    def height(x): return 19+22*(1-(x/hw)**2)
    xs=[-hw+2*hw*i/28 for i in range(29)]
    for x in (-hw,hw): box(c,x-9,x+9,-2,dep+4,0,19,STONE)
    # Back rail, deck, front rail: true negative space beneath deck.
    for dd in (dep,0):
        if dd==0:
            paint(c,[p(x,dep,height(x)) for x in xs]+[p(x,0,height(x)) for x in xs[::-1]],PASTA,8)
            paint(c,[p(x,0,height(x)) for x in xs]+[p(x,0,height(x)-6) for x in xs[::-1]],TOAST,6)
            for x in xs[::3]: c.line([p(x,0,height(x)),p(x,dep,height(x))],PASTA[0],.7)
        for x in xs[::4]: brace(c,(x,dd,height(x)),(x,dd,height(x)+22),BRASS,3)
        for h in (13,22): noodle(c,[p(x,dd,height(x)+h) for x in xs],2.8)
    for x in (-hw,hw):
        box(c,x-5,x+5,-2,10,9,44,GLAZE)
        oval(c,*p(x,4,45),6,4,BRASS,5)
        lantern(c,*p(x,-2,32))


def bath_pavilion(c,lively=True):
    box(c,-78,78,0,66,0,8,STONE)
    for x in (-56,56): box(c,x-4,x+4,55,63,8,87,WOOD)
    a,b=p(0,30,17); basin(c,a,b,48,15,True)
    if lively: fizz(c,a,b-1,9,37,34,16)
    for x in (-56,56):
        box(c,x-4,x+4,5,13,8,87,WOOD)
        box(c,x-7,x+7,3,15,8,18,GLAZE)
    box(c,-61,61,3,63,82,88,WOOD)
    roof(c,65,65,88,22,PASTA)
    for s in (-1,1):
        lantern(c,*p(s*54,2,73))
        buttercup_bank(c,s*66,2,6,60+s,9,4)
    emblem(c,*p(0,1,6),7)


def caldera(c,active=True):
    # A terraced volcano silhouette. Layer bands follow the same sloped
    # silhouette, with pale lasagna, green filling and porous bread strata.
    cx=146
    # Each row: elevation on screen, half width, vertical undulation.
    rows=[(232,126),(213,116),(187,101),(165,86),(139,70),(115,50),(92,36),(76,31)]
    palettes=(TOAST,CHEESE,STRATA,TOAST,CHEESE,STRATA,TOAST)
    rng=Random(72)
    def profile(y,w,reverse=False):
        pts=[(cx+w*(-1+2*i/16),y+2.2*sin(i*pi/4)+1.0*sin(i*pi/2)) for i in range(17)]
        return pts[::-1] if reverse else pts
    # Far face first. Each band joins adjacent edges exactly.
    for i in reversed(range(len(rows)-1)):
        by,bw=rows[i]; ty,tw=rows[i+1]
        pal=palettes[i]
        pts=profile(ty,tw)+profile(by,bw,True)
        paint(c,pts,pal,16+i,kind='grain' if pal==TOAST else 'shell')
        for j in range(2):
            t=(j+1)/3; y=ty+(by-ty)*t; w=tw+(bw-tw)*t
            c.line(profile(y,w*.98),pal[0] if j==0 else pal[3],.7)
        if pal==TOAST:
            for _ in range(int(bw*.65)):
                t=rng.uniform(.16,.84); y=ty+(by-ty)*t; w=tw+(bw-tw)*t
                x=cx+rng.uniform(-w+3,w-3)
                c.oval((x,y),rng.uniform(.65,2.2),rng.uniform(.4,1.1),TOAST[0],None)
                c.line([(x-.4,y+1),(x+.7,y+1)],TOAST[3],.45)
    # Golden noodle outcrops follow two sweeping ledges.
    for y,w in ((115,50),(165,86)):
        for j in range(3):
            noodle(c,curve([(cx-w+2,y+j*3),(cx-w*.48,y-6+j*3),(cx+w*.34,y+6+j*3),(cx+w-3,y-3+j*3)]),3)
    # Recessed crater and ribbed rim.
    oval(c,cx,76,34,11,TOAST,7)
    oval(c,cx,75,27,7,WATER,5)
    for j in range(7):
        x=cx-25+j*8
        c.line([(x,82),(x+(.2*(x-cx)),92)],TOAST[0],1.2)
    # Recessed shell portal: dark backdrop painting, not transparent collision.
    a,b=cx,214
    c.poly(arc(a,b,29,35,pi,2*pi,32)+[(a+29,b+9),(a-29,b+9)],'#66533a',INK,1)
    paint(c,arc(a,b,41,43,pi,2*pi,36)+arc(a,b,29,35,pi,2*pi,32)[::-1],PASTA,8)
    for i in range(1,10):
        t=pi+pi*i/10
        c.line([(a+29*cos(t),b+35*sin(t)),(a+41*cos(t),b+43*sin(t))],TOAST[0],.9)
    # Crystal outcrops in front of the base, grounded flower banks.
    for s in (-1,1):
        crystal_bank(c,s*100,3,8,80+s,4,10)
        buttercup_bank(c,s*66,2,6,90+s,15,7)
    if active:
        foam(c,cx,75,23,19)
        for s in (-1,1):
            pts=curve([(cx+s*3,72),(cx+s*17,45),(cx+s*47,38),(cx+s*76,50)])
            c.line(pts,(204,243,232,155),5.5)
            c.line(pts,(244,255,241,190),1.1)
        fizz(c,cx,69,33,54,42,29)
    else:
        for dx,dy,r in ((-8,6,2.3),(9,8,2.8)):
            bubble(c,cx+dx,75-dy,r)


def promenade(c):
    box(c,-98,98,0,63,0,8,STONE)
    for s in (-1,1): crystal_bank(c,s*79,51,7,110+s,3,8)
    a,b=p(0,31,17)
    basin(c,a,b,89,24,True)
    for i in range(7): stepping_stone(c,-69+i*23,30+(i%2)*9,17,12)
    box(c,-98,-69,2,24,8,14,PLASTER)
    box(c,69,98,39,62,8,14,PLASTER)
    for s in (-1,1): buttercup_bank(c,s*78,4,6,120+s,10,5)
    fizz(c,a,b,11,17,68,8)


GROUPS=(
    ((280,244),'stone',(('fizzuvius_peak',caldera),('fizzuvius_peak_quiet',partial(caldera,active=False)))),
    ((248,116),'stone',(('fizzy_flats_pool',fizzy_pool),('fizzy_flats_pool_stepped',partial(fizzy_pool,stepped=True)))),
    ((218,160),'stone',(('fizzy_bath_pavilion',bath_pavilion),('fizzy_bath_pavilion_quiet',partial(bath_pavilion,lively=False)))),
    ((222,150),'stone',(('fizzy_shell_gateway',shell_gateway),)),
    ((216,112),'stone',(('fizzy_ribbon_bridge',ribbon_bridge),)),
    ((258,110),'stone',(('fizzy_promenade',promenade),)),
)
ART={}
for size,material,variants in GROUPS:
    peers=tuple(fn for _,fn in variants)
    for name,draw in variants:
        ART['noodle_fizzuvius_'+name]=registered(size,draw,peers,material)
TARGETS=targets(ART)
