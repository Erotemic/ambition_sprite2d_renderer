"""Low, broad Magic Dimension foreground silhouettes for gameplay framing.

These are planar elevations, not colliders. The dense part of each drawing is
near its bottom edge. Position the roots in the foreground bank, not on the
player's walk line; the stems, petals and crystal tips remain individually
readable from the default narrow gameplay camera.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve, tint
from .magical_near_landscape import blade, blossom
from .magical_landscape_layers import star

INK='#403952'; LIGHT='#fff2d4'
GREEN=('#316c72','#3b8e83','#65b6a3','#a2cda1')
FLOWER=('#d96b9e','#f5a5c5','#f4cb68','#ad8bd7')


def low_blooms(c,v,kind):
    w,h=c.size; base=h-12; rng=Random(10120+v+kind*31)
    # An irregular low outline, with gaps and a dark rooted interior.
    for j in range(10):
        x=34+j*(w-68)/9; r=rng.uniform(14,24); rise=rng.uniform(25,48)
        y=base-rise*.62
        shape=[(x+r*cos(a)*(1+.09*sin(5*a+j)),y+rise*.56*sin(a)*(1+.09*cos(7*a))) for a in [i*2*pi/56 for i in range(56)]]
        c.poly(shape,GREEN[(j+v)%2],INK,.8)
    for j in range(13):
        x=29+j*(w-58)/12; dx=rng.uniform(-13,13); ht=rng.uniform(25,56)
        blade(c,(x,base),(x+dx,base-ht),rng.uniform(4.5,9),GREEN[1+(j+v)%3],rng.uniform(-6,6))
    for j in range(7):
        x=42+j*(w-84)/6; dx=rng.uniform(-9,9); ht=rng.uniform(42,77)
        c.line(curve([(x,base),(x+dx*.6,base-ht*.55),(x+dx,base-ht)]),GREEN[0],2.5)
        for s in (-1,1):blade(c,(x,base-ht*.42),(x+s*14,base-ht*.42-10),5,GREEN[2],s*3)
        blossom(c,x+dx,base-ht,rng.uniform(8,13),FLOWER[(j+kind+v)%4],(j+kind)%3)
    if kind==0:
        # Small ornamental ironwork attached to the masonry bank, not a fence
        # or a second walk surface. Foliage interrupts the motif.
        for x in (33,w*.5,w-33):
            c.line([(x,base),(x,base-20)],'#684f87',2.4)
            c.disk((x,base-21),3.4,'#e2b879',INK,.7)
    else:
        for j in range(7):
            x=38+j*(w-76)/6; side=(-1)**j
            blade(c,(x,base),(x+side*20,base-rng.uniform(28,44)),8,GREEN[3],side*7)


def low_marsh(c,v):
    w,h=c.size; b=h-12; rng=Random(10220+v)
    for i in range(15):
        x=44+i*(w-88)/14; side=(-1)**i; height=rng.uniform(35,67)
        blade(c,(x,b),(x+side*rng.uniform(13,28),b-height),rng.uniform(5,11),GREEN[(i+v)%4],side*8)
    for x in (65,148,227,310):
        dx=rng.uniform(-7,7); y=b-rng.uniform(54,78)
        c.line(curve([(x,b),(x+dx*.4,(y+b)/2),(x+dx,y)]),'#376f75',3)
        blossom(c,x+dx,y,13,FLOWER[(int(x)+v)%4],2)
    for i,x in enumerate((42,118,202,282,342)):
        y=b-16-rng.uniform(0,9)
        c.oval((x,y),rng.uniform(15,23),8,'#53968d',INK,1)
        c.line([(x-9,y),(x+7,y-2)],'#a9cdb3',1.2)


def low_desert(c,v):
    w,h=c.size; b=h-12; rng=Random(10320+v)
    crest=curve([(17,b-8),(68,b-22),(118,b-19),(169,b-31),(228,b-16),(293,b-28),(w-17,b-8)])
    c.poly(crest+[(w-17,b),(17,b)],'#b37699','#815a83',1.1)
    for k,col in enumerate(('#edb99e','#d48c99','#f4c6a1')):
        pts=[(x,y+(b-y)*(.22+k*.23)) for x,y in crest]
        c.line(pts,col,2)
    for j,x in enumerate((52,115,195,275,328)):
        y=b-13; ht=rng.uniform(30,62)
        for k in range(5):
            a=(k-2)*.38;dx=sin(a)*ht*.75;dy=-cos(a)*ht
            blade(c,(x,y),(x+dx,y+dy),rng.uniform(4.5,7.5),GREEN[(j+k+v)%4],dx*.22)
        if j%2==v:blossom(c,x,y-ht,9,FLOWER[(j+v)%4],1)
    for x in (82,239):
        y=b-10;ht=rng.uniform(25,43);dx=rng.uniform(-6,6)
        q=[(x-8,y),(x-8+dx,y-ht*.74),(x+dx,y-ht),(x+8+dx,y-ht*.66),(x+9,y)]
        c.poly(q,'#ab8bd2',INK,1);c.poly([q[0],q[1],q[2],(x+2,y-ht*.59),(x+1,y)],'#e9bbd6',None)


def low_cloud(c,v):
    w,h=c.size;b=h-13;rng=Random(10420+v)
    # A continuous low billow with an irregular lip; it is scenic cloud, not
    # a row of flat isolated platforms.
    for j,(u,rx,ry) in enumerate(((.17,48,21),(.30,64,29),(.49,73,37),(.69,64,27),(.83,47,21))):
        x=w*u;y=b-ry-rng.uniform(-3,4)
        c.oval((x,y+5),rx,ry,'#a789c9',None)
        c.oval((x,y),rx,ry,'#d3b9e4',None)
        c.oval((x-rx*.10,y-ry*.22),rx*.79,ry*.69,'#f5e1ed',None)
        points=[(x+rx*.52*cos(a)*(1-i/80),y+ry*.48*sin(a)*(1-i/80)) for i,a in enumerate([t*2*pi/62 for t in range(62)])]
        c.line(points,'#bba0d7',1.6)


def low_crystals(c,v):
    w,h=c.size;b=h-12;rng=Random(10520+v)
    # Connected dark stone foot, with angular mineral outgrowths in groups.
    crest=curve([(16,b-5),(65,b-19),(125,b-23),(184,b-14),(235,b-26),(302,b-16),(w-16,b-5)])
    c.poly(crest+[(w-16,b),(16,b)],'#5a3d76','#3d2e57',1.1)
    c.line([(x,y+(b-y)*.46) for x,y in crest],'#9974ad',2)
    for j,x in enumerate((40,70,99,154,181,208,266,291,333)):
        yy=b-rng.uniform(9,17);ht=rng.uniform(23,61);r=rng.uniform(5,10);dx=rng.uniform(-8,8)
        q=[(x-r,yy),(x-r*.8+dx,yy-ht*.74),(x+dx,yy-ht),(x+r*.7+dx,yy-ht*.72),(x+r,yy)]
        col=('#a28acb','#71babb','#d49cbd','#e8bd83')[(j+v)%4]
        c.poly(q,col,INK,1);c.poly([q[0],q[1],q[2],(x+dx*.3,yy-ht*.56),(x,yy)],tint(col,LIGHT,.54),None)
        if j%3==0:star(c,x,yy-ht*.33,3,tint(col,LIGHT,.6))


GROUPS=(
    *((f'town_{v}',(380,120),partial(low_blooms,v=v,kind=0),'plant') for v in range(2)),
    *((f'garden_{v}',(380,120),partial(low_blooms,v=v,kind=1),'plant') for v in range(2)),
    *((f'marsh_{v}',(380,120),partial(low_marsh,v=v),'plant') for v in range(2)),
    *((f'desert_{v}',(380,120),partial(low_desert,v=v),'stone') for v in range(2)),
    *((f'cloud_{v}',(380,120),partial(low_cloud,v=v),'air') for v in range(2)),
    *((f'crystal_{v}',(380,120),partial(low_crystals,v=v),'stone') for v in range(2)),
)
ART={'magical_route_'+n:flat_art(size,draw,mat) for n,size,draw,mat in GROUPS}
TARGETS=targets(ART)
