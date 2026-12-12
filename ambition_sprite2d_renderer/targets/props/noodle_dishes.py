"""Finished dishes, dumplings, and additional pasta for the Noodle Dimension.

Static food states share the ingredient palettes and frame anchors. The
vessels are part of the dish sprites. No ground shadows or cooking behavior.
"""
from functools import partial
from math import atan2, cos, pi, sin
from random import Random

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, curve
from .noodle_ingredients import (BREAD, CARROT, CREAM, GREEN_INK, INK, LEAF,
                                 PASTA, SOBA, UDON, ell, leaf, oval,
                                 paint, source, strand)
from .noodle_proteins import (COOKED, EGG, FAT, NORI, PORK, RICE, SHRIMP,
                              roll_end)
from .noodle_staples import MOZZ

CERAMIC = ('#537b82', '#86a5a6', '#c9ddcf', '#f2f5dc')
PORCELAIN = ('#899ba5', '#b6c5c3', '#e3e7d6', '#fff9e9')
RED_BOWL = ('#713c3b', '#ae5650', '#d87a60', '#f6bc8a')
BLACK_BOWL = ('#303a40', '#4b5a60', '#707c7a', '#a4a9a0')
SHOYU = ('#583727', '#936039', '#c08946', '#e8bb70')
MISO = ('#94602e', '#c48b40', '#e8b667', '#f6d595')
TONKOTSU = ('#ac916c', '#d6bd91', '#ead6ac', '#fff0d0')
PHO = ('#836744', '#b59a64', '#e0c58a', '#f9e3ab')
LAKSA = ('#a64726', '#d76d30', '#ea9a45', '#ffc679')
SAUCE = ('#872e25', '#ba4630', '#db6b3d', '#f89d5e')
WRAPPER = ('#a08a6d', '#d0b999', '#efdfbb', '#fff2d7')
STEAMED = ('#a8a28f', '#d5ceba', '#f3ead7', '#fff8e9')
FRIED = ('#8e4f29', '#bb7535', '#dda24e', '#f9cf80')


def contour(c, pts, pal, seed=0, edge=INK):
    return paint(c, curve(pts, closed=True), pal, seed, edge)


def arc(cx, cy, rx, ry, a0=0., a1=pi, n=48):
    return [(cx+rx*cos(a0+(a1-a0)*i/n), cy+ry*sin(a0+(a1-a0)*i/n))
            for i in range(n+1)]


def bowl(c, broth, glaze=CERAMIC, *, x=55, y=45):
    """Draw the foot, body, lip, and recessed oval contents."""
    oval(c,x,y+36,19,6,glaze,11,edge=glaze[0])
    paint(c,curve([(x-45,y),(x-39,y+17),(x-25,y+29),(x-17,y+35),
                   (x+17,y+35),(x+25,y+29),(x+39,y+17),(x+45,y)]),
          glaze,12,glaze[0])
    c.line(arc(x,y+9,39,15,.25,pi-.25),glaze[0],1.25)
    c.line(arc(x,y+11,37,14,.3,pi-.3),glaze[3],.8)
    oval(c,x,y,45,21,glaze,13,edge=glaze[0])
    oval(c,x,y,40,17.5,broth,14,edge=glaze[0])
    return (x,y,39,17)


def bowl_lip(c, glaze=CERAMIC, x=55, y=45):
    c.line(arc(x,y,43,19,.12,pi-.12),glaze[0],2.4)
    c.line(arc(x,y-.7,43,19,.12,pi-.12),glaze[2],1.7)
    c.line(arc(x,y-.7,43,19,1.8,pi-.15),glaze[3],.65)


def plate(c, glaze=PORCELAIN, *, x=55, y=65):
    oval(c,x,y+5,44,19,glaze,15,edge=glaze[0])
    oval(c,x,y,47,20,glaze,16,edge=glaze[0])
    oval(c,x,y-1,38,15,glaze,17,edge=glaze[1])
    c.line(arc(x,y,44,18,.15,pi-.15),glaze[3],1.05)
    c.line(arc(x,y,44,18,pi+.2,2*pi-.2),glaze[3],.7)


def broth_detail(c, x,y, rx,ry, pal, seed):
    rng=Random(seed)
    for i in range(35):
        a=rng.uniform(0,2*pi); r=rng.uniform(.25,.9)
        px=x+rx*r*cos(a); py=y+ry*r*sin(a)
        c.oval((px,py),rng.uniform(.55,1.7),rng.uniform(.28,.75),pal[3],pal[1],.4)
    for t in (.18, 2.4, 3.4, 5.1):
        c.line(arc(x,y,rx*.9,ry*.92,t,t+.33,10),pal[3],.6)


def noodles(c,x,y,rx,ry,kind='ramen',seed=0):
    """Coiled, overlapping strands. The width follows the noodle type."""
    pal,w={'ramen':(PASTA,2.4),'udon':(UDON,4.9),'soba':(SOBA,2.0),
           'rice':(CREAM,2.6),'spaghetti':(PASTA,2.8),
           'fettuccine':(UDON,4.5),'fried':(('#885125','#b87e3b','#daa758','#f3cf8b'),2.8),
           'pad_thai':(('#9a6237','#c59556','#e4bd7b','#f9dba3'),3.6),
           'chow_mein':(('#94612b','#c68d3a','#eac56d','#f8dc9a'),1.9)}[kind]
    rng=Random(seed)
    for k in range(13 if w<3 else 10):
        phase=rng.uniform(0,2*pi); r=rng.uniform(.34,.93)
        dx=rng.uniform(-.10,.10)*rx; dy=rng.uniform(-.10,.10)*ry
        points=[]
        for j in range(100):
            a=phase+j*2*pi/90
            wiggle=(.065*sin(15*a+phase) if kind=='ramen' else .08*sin(3*a+phase))
            rr=r+wiggle
            points.append((x+dx+rx*rr*cos(a),y+dy+ry*rr*sin(a)))
        strand(c,points,pal,w)
    for j in range(3):
        points=curve([(x-rx*.65,y+ry*(j-1)*.3),(x-rx*.3,y-ry*.55),
                      (x+rx*.4,y-ry*.35),(x+rx*.57,y+ry*.28),
                      (x+rx*.05,y+ry*.55)])
        strand(c,points,pal,w)


def egg_half(c,x,y,rx=8,ry=11,angle=.5):
    oval(c,x,y+1,rx,ry,CREAM,18,angle=angle,edge=CREAM[0])
    c.oval((x,y),rx*.87,ry*.88,'#fff3da','#d9c6a5',.6,angle=angle)
    c.oval((x,y+1.1),rx*.52,ry*.48,EGG[2],EGG[0],.75,angle=angle)
    c.oval((x-1,y-1.1),rx*.26,ry*.20,EGG[3],None,angle=angle)


def scallions(c,x,y,rx,ry,seed):
    rng=Random(seed)
    for _ in range(19):
        a=rng.uniform(0,2*pi); r=rng.random()**.5
        px=x+rx*r*cos(a); py=y+ry*r*sin(a)
        c.oval((px,py),rng.uniform(1.3,2.3),rng.uniform(.7,1.25),
               '#a6c56b',GREEN_INK,.48,angle=rng.uniform(-1,1))
        c.oval((px,py),.64,.38,'#547d3c',None)


def nori(c,x,y):
    p=[(x-8,y+12),(x-10,y-12),(x+7,y-16),(x+9,y+10)]
    mask=paint(c,p,NORI,19,edge=NORI[0])
    d=Canvas(c.size,super_scale=c.s); rng=Random(19)
    for _ in range(70):
        px,py=rng.uniform(x-10,x+9),rng.uniform(y-16,y+12)
        d.line([(px,py),(px+1.2,py+.7)],NORI[3],.45)
    clipped(c,d,mask)


def chashu(c,x,y):
    oval(c,x,y+1.5,12,7.8,COOKED,21)
    roll_end(c,x,y,12,7.8,'chashu')


def shrimp_top(c,x,y):
    p=curve([(x+7,y-7),(x-3,y-8),(x-10,y-2),(x-8,y+6),(x,y+8),
             (x+8,y+4),(x+8,y),(x+1,y+2),(x-2,y-1),(x+2,y-3),
             (x+9,y-3)],closed=True)
    paint(c,p,SHRIMP,23)
    for dx,dy in ((-6,-3),(-6,4),(0,6)):
        c.line([(x+dx-1,y+dy-2),(x+dx+2,y+dy+1)],FAT[2],1.25)
    c.poly([(x+5,y-5),(x+13,y-9),(x+11,y-3),(x+15,y),(x+6,y-2)],SHRIMP[1],INK,.6)


def tempura(c,x,y):
    pts=curve([(x-8,y+13),(x-10,y+5),(x-4,y-4),(x+2,y-12),
               (x+7,y-13),(x+11,y-9),(x+8,y-3),(x+1,y+7),(x-3,y+14)],closed=True)
    mask=paint(c,pts,FRIED,24)
    rng=Random(24); d=Canvas(c.size,super_scale=c.s)
    for _ in range(52):
        px,py=rng.uniform(x-10,x+11),rng.uniform(y-13,y+14)
        d.disk((px,py),rng.uniform(.4,1.15),rng.choice((FRIED[0],FRIED[3])),None)
    clipped(c,d,mask)
    c.poly([(x+4,y-12),(x+4,y-21),(x+10,y-17),(x+15,y-22),(x+12,y-11)],SHRIMP[1],INK,.75)


def chunk(c,x,y,pal,seed=0,rx=5,ry=3.7):
    p=curve([(x-rx,y-ry*.4),(x-rx*.6,y-ry),(x+rx*.5,y-ry),
             (x+rx,y),(x+rx*.5,y+ry),(x-rx*.7,y+ry)],closed=True)
    paint(c,[(a,b+1.8) for a,b in p],(pal[0],pal[0],pal[1],pal[2]),seed)
    paint(c,p,pal,seed+1)
    c.line([(x-rx*.5,y-ry*.6),(x+rx*.35,y-ry*.7)],pal[3],.7)


def soup(c, kind):
    broth,glaze,noodle={
        'shoyu_ramen':(SHOYU,RED_BOWL,'ramen'),
        'miso_ramen':(MISO,CERAMIC,'ramen'),
        'tonkotsu_ramen':(TONKOTSU,BLACK_BOWL,'ramen'),
        'tempura_udon':(SHOYU,BLACK_BOWL,'udon'),
        'pho':(PHO,PORCELAIN,'rice'),
        'wonton_soup':(PHO,CERAMIC,None),
        'laksa':(LAKSA,PORCELAIN,'rice'),
        'vegetable_stew':(SHOYU,RED_BOWL,None),
    }[kind]
    bowl(c,broth,glaze)
    broth_detail(c,55,45,38,16,broth,25)
    if noodle:
        noodles(c,54,45,31,13,noodle,26)
    if kind=='shoyu_ramen':
        nori(c,29,30); chashu(c,43,39); chashu(c,66,41)
        egg_half(c,78,49,8,10); roll_end(c,41,54,8,5,'narutomaki')
        scallions(c,57,52,9,4,27)
    elif kind=='miso_ramen':
        for x,y in ((27,43),(34,39),(43,42),(37,48),(28,51),(47,47)):
            chunk(c,x,y,COOKED,28,4.5,2.8)
        for i in range(9):
            x,y=68+(i%3)*4,34+(i//3)*3
            c.oval((x,y),2.3,1.8,EGG[2],EGG[0],.5)
        for i in range(5):
            c.line(curve([(57+i*3,48),(62+i*2,53),(56+i*3,57)]),CREAM[3],1.8)
        egg_half(c,79,48,7.5,10); scallions(c,48,33,9,4,29)
    elif kind=='tonkotsu_ramen':
        chashu(c,34,40); chashu(c,50,38); chashu(c,62,47)
        nori(c,77,29); egg_half(c,78,51,8,10,-.3)
        scallions(c,39,53,11,4,30)
    elif kind=='tempura_udon':
        tempura(c,37,36); tempura(c,54,38)
        roll_end(c,77,48,9,6,'narutomaki'); scallions(c,60,52,10,4,31)
    elif kind=='pho':
        for i,(x,y) in enumerate(((36,35),(49,37),(65,38),(72,47))):
            p=curve([(x-11,y),(x-6,y-4),(x+5,y-3),(x+10,y+2),(x+3,y+4)],closed=True)
            paint(c,p,COOKED,32+i)
            c.line([(x-6,y-.8),(x+4,y+1)],FAT[1],.7)
        for x,y,tx,ty in ((33,48,22,35),(39,51,31,38),(44,49,49,33),
                          (57,54,68,44),(50,49,57,38)):
            leaf(c,(x,y),(tx,ty),3.6)
        # A green lime wedge.
        c.poly([(73,56),(87,44),(89,53),(83,59)],'#72974c',GREEN_INK,.85)
        c.poly([(74,55),(86,46),(85,52),(82,57)],'#d9df89','#9aaa54',.6)
        scallions(c,58,49,7,4,33)
    elif kind=='wonton_soup':
        for x,y in ((35,40),(59,38),(78,45),(48,52)):
            wonton(c,x,y,10,7)
        scallions(c,69,54,11,3,35)
    elif kind=='laksa':
        shrimp_top(c,35,39); shrimp_top(c,59,36)
        egg_half(c,78,50,7.5,10); chunk(c,48,52,FRIED,36,5,3.5)
        leaf(c,(64,52),(73,39),3.8); scallions(c,57,50,9,4,37)
    else:
        for i,(x,y,pal) in enumerate(((28,41,CARROT),(43,38,CREAM),(58,36,LEAF),
                                      (73,43,CARROT),(82,48,CREAM),(35,51,LEAF),
                                      (48,54,CARROT),(64,52,CREAM),(74,55,LEAF),
                                      (50,45,CREAM))):
            chunk(c,x,y,pal,38+i,5.7,3.9)
    bowl_lip(c,glaze)


def pasta_sauce(c,x,y,rx,ry,seed):
    rng=Random(seed)
    p=ell(x,y,rx,ry,lobes=9,wobble=.12)
    mask=paint(c,p,SAUCE,seed,edge=SAUCE[0])
    d=Canvas(c.size,super_scale=c.s)
    for i in range(45):
        px,py=rng.uniform(x-rx,x+rx),rng.uniform(y-ry,y+ry)
        d.oval((px,py),rng.uniform(.5,1.3),.7,rng.choice((SAUCE[0],SAUCE[3],LEAF[1])),None)
    clipped(c,d,mask)


def served_noodles(c,kind):
    plate(c,BLACK_BOWL if kind=='cold_soba' else PORCELAIN)
    noodle={'cold_soba':'soba','yakisoba':'fried','spaghetti_marinara':'spaghetti',
            'fettuccine_alfredo':'fettuccine','pad_thai':'pad_thai',
            'chow_mein':'chow_mein'}[kind]
    noodles(c,55,56,32,15,noodle,47)
    rng=Random(48)
    if kind=='spaghetti_marinara':
        pasta_sauce(c,54,48,22,9,49)
        leaf(c,(53,50),(41,37),4.4); leaf(c,(53,50),(66,38),4.2)
        for i in range(22):
            x,y=rng.uniform(37,71),rng.uniform(42,53)
            c.line([(x,y),(x+2.2,y-1.3)],MOZZ[3],.65)
    elif kind=='fettuccine_alfredo':
        for i in range(13):
            x,y=rng.uniform(29,81),rng.uniform(48,65)
            c.line(curve([(x-3,y-1),(x,y-2),(x+3,y)]),CREAM[3],1.15)
        scallions(c,54,51,13,6,50)
    elif kind=='cold_soba':
        for i in range(9):
            x,y=rng.uniform(40,71),rng.uniform(42,59)
            c.line([(x-4,y+4),(x+4,y-4)],NORI[0],1.5)
        scallions(c,28,65,8,3,51)
    elif kind=='chow_mein':
        # Fine egg noodles, bean sprouts, cabbage and roast pork.
        for i in range(12):
            x,y=rng.uniform(29,79),rng.uniform(43,64)
            c.line(curve([(x-5,y+3),(x,y-1),(x+5,y-4)]),CREAM[0],2)
            c.line(curve([(x-5,y+3),(x,y-1),(x+5,y-4)]),CREAM[3],1.2)
            c.disk((x+5,y-4),1.3,EGG[2],EGG[0],.5)
        for i,(x,y) in enumerate(((36,47),(61,44),(73,57),(44,63))):
            p=curve([(x-9,y+2),(x-4,y-3),(x+9,y-4),(x+7,y+1),(x-4,y+5)],closed=True)
            paint(c,p,COOKED,52+i)
            c.line([(x-6,y+1),(x+5,y-2)],FAT[2],.9)
        for x,y in ((29,55),(48,45),(82,50),(57,63)):
            leaf(c,(x,y),(x+8,y-6),3.7)
    else:
        for i,(x,y) in enumerate(((33,49),(44,44),(69,48),(55,59),(76,59),(34,62))):
            if kind=='pad_thai' and i%2==0:
                shrimp_top(c,x,y)
            elif i%2==0:
                c.line([(x-5,y+2),(x+4,y-2)],CARROT[0],3.1)
                c.line([(x-5,y+1),(x+4,y-3)],CARROT[2],1.8)
            else:
                chunk(c,x,y,COOKED,52+i,4.5,2.8)
        for i in range(8):
            x,y=rng.uniform(30,77),rng.uniform(44,62)
            c.line([(x-5,y+3),(x+5,y-3)],LEAF[0],2.4)
            c.line([(x-5,y+2),(x+5,y-4)],LEAF[2],1.1)
        if kind=='pad_thai':
            for i in range(6):
                x,y=rng.uniform(34,78),rng.uniform(44,62)
                c.line(curve([(x-4,y+3),(x,y-2),(x+5,y-4)]),CREAM[3],1.4)
            c.poly([(79,68),(89,58),(91,66),(86,71)],'#74944b',GREEN_INK,.7)
            c.poly([(80,67),(88,60),(88,65),(85,68)],'#d9e291','#a1aa5d',.5)


def lasagna(c):
    plate(c)
    # A cut rectangular portion. The ruffled sheets remain visible at the edge.
    for j in range(4):
        y=69-j*6
        c.poly([(29,y-3),(74,y-3),(85,y-11),(85,y-6),(74,y+3),(29,y+3)],
               SAUCE[1],SAUCE[0],.7)
        c.line([(29,y),(74,y),(85,y-9)],CREAM[2],2.3)
        p=[(29+i*45/40,y+.9*sin(i*pi/2)) for i in range(41)]
        c.line(p,PASTA[2],2.2)
        c.line([(74,y),(85,y-9)],PASTA[1],1.8)
    p=[(29,48),(40,38),(85,38),(74,48)]
    mask=paint(c,p,MOZZ,63)
    d=Canvas(c.size,super_scale=c.s); rng=Random(63)
    for _ in range(36):
        x,y=rng.uniform(29,85),rng.uniform(38,48)
        d.oval((x,y),rng.uniform(.5,2.2),rng.uniform(.4,1.1),FRIED[1],None)
    clipped(c,d,mask)
    leaf(c,(55,42),(50,34),2.7)


def pizza(c, sliced=False):
    x,y,rx,ry=55,55,39,19
    if sliced:
        p=[(x,y),*arc(x,y,rx,ry,-.17,1.03,24)]
        top=[(x,y),*arc(x,y,rx*.9,ry*.86,-.17,1.03,24)]
        rim=arc(x,y,rx*.95,ry*.93,-.17,1.03,24)
    else:
        p=ell(x,y,rx,ry); top=ell(x,y,rx*.91,ry*.86); rim=None
    paint(c,[(a,b+4) for a,b in p],BREAD,64)
    paint(c,p,BREAD,65)
    mask=paint(c,top,MOZZ,66,edge=SAUCE[1])
    d=Canvas(c.size,super_scale=c.s); rng=Random(66)
    for i in range(85):
        px,py=rng.uniform(x-rx,x+rx),rng.uniform(y-ry,y+ry)
        d.oval((px,py),rng.uniform(.65,2),rng.uniform(.3,.8),rng.choice((FRIED[1],MOZZ[3],SAUCE[2])),None)
    for a,b in ((30,50),(50,43),(72,48),(41,60),(65,61),(78,58),(86,54)):
        d.oval((a,b),6.2,3.5,SAUCE[1],SAUCE[0],.7)
        d.oval((a-1,b-.8),2.6,1.3,SAUCE[2],None)
    clipped(c,d,mask)
    if rim:
        c.line(rim,BREAD[0],4.5); c.line(rim,BREAD[2],3.1)
    else:
        c.line(arc(x,y,rx*.95,ry*.93,.2,pi-.2),BREAD[3],1.2)


def gyoza(c,x=55,y=55,rx=32,ry=17,fried=False):
    # The crescent's upper seam and folded front share the same silhouette.
    points=[(x-rx,y+ry*.45),(x-rx*.83,y-ry*.40),(x-rx*.43,y-ry*.97),
            (x,y-ry*1.05),(x+rx*.47,y-ry*.82),(x+rx*.85,y-ry*.25),
            (x+rx,y+ry*.40),(x+rx*.55,y+ry*.8),(x,y+ry),(x-rx*.6,y+ry*.83)]
    pal=WRAPPER if not fried else ('#b58449','#d2a96b','#efcb92','#ffe1ad')
    contour(c,points,pal,70)
    c.line(curve([(x-rx,y+ry*.40),(x-rx*.6,y-ry*.6),(x,y-ry*.83),
                  (x+rx*.65,y-ry*.4),(x+rx,y+ry*.36)]),pal[0],1.1)
    for i in range(7):
        u=-.78+i*.26
        xx=x+rx*u; yy=y-ry*.85*(1-u*u)
        p=curve([(xx-2,yy-2),(xx+1.4,yy),(xx+2.7,yy+ry*.35),(xx+1,yy+ry*.48)])
        c.line(p,pal[0],.95); c.line([(a-.8,b) for a,b in p],pal[3],.65)
    if fried:
        p=curve([(x-rx*.65,y+ry*.54),(x-rx*.24,y+ry*.8),(x+rx*.32,y+ry*.75),
                 (x+rx*.65,y+ry*.53),(x+rx*.43,y+ry*.92),(x-rx*.4,y+ry*.93)],closed=True)
        paint(c,p,FRIED,71,edge=FRIED[0])


def bao(c,kind='bao',x=55,y=57,rx=27,ry=25):
    pal=STEAMED if kind=='bao' else WRAPPER
    if kind=='soup_dumpling':
        rx,ry=30,19
    points=[(x-rx,y+ry*.36),(x-rx*.93,y-ry*.18),(x-rx*.62,y-ry*.72),
            (x-rx*.23,y-ry*.9),(x-2,y-ry*1.03),(x+4,y-ry*.97),
            (x+rx*.27,y-ry*.87),(x+rx*.72,y-ry*.6),(x+rx,y+ry*.22),
            (x+rx*.68,y+ry*.64),(x,y+ry*.73),(x-rx*.72,y+ry*.63)]
    contour(c,points,pal,72)
    count=12 if kind=='soup_dumpling' else 8
    for i in range(count):
        a=2*pi*i/count
        p=curve([(x+3*cos(a+.4),y-ry*.83+2*sin(a+.4)),
                 (x+rx*.30*cos(a+.12),y-ry*.59+ry*.13*sin(a)),
                 (x+rx*.69*cos(a),y-ry*.25+ry*.25*sin(a))])
        c.line(p,pal[0],.95); c.line([(a-.7,b-.4) for a,b in p],pal[3],.75)
    c.oval((x,y-ry*.86),3.2,1.7,pal[0],pal[1],.55)
    if kind=='bao':
        c.line(arc(x,y+ry*.25,rx*.79,ry*.34,.4,2.4,22),pal[3],.9)
    else:
        c.line(arc(x,y+ry*.38,rx*.78,ry*.24,.35,2.65,24),pal[0],.85)


def wonton(c,x=55,y=56,rx=25,ry=19):
    contour(c,[(x-rx,y-ry*.85),(x-rx*.3,y-ry*.45),(x+rx*.23,y-ry*.72),
               (x+rx*.77,y-ry*.94),(x+rx,y-ry*.10),(x+rx*.52,y+ry*.6),
               (x+rx*.07,y+ry),(x-rx*.48,y+ry*.7),(x-rx*.8,y+ry*.25)],WRAPPER,74)
    oval(c,x,y+ry*.12,rx*.49,ry*.58,WRAPPER,75,edge=WRAPPER[0])
    for sign in (-1,1):
        p=curve([(x+sign*rx*.88,y-ry*.75),(x+sign*rx*.45,y-ry*.16),
                 (x+sign*rx*.45,y+ry*.42),(x+sign*rx*.10,y+ry*.48)])
        c.line(p,WRAPPER[0],.85); c.line([(a-.5,b-.6) for a,b in p],WRAPPER[3],.65)
    c.line(curve([(x-rx*.45,y+ry*.12),(x,y+ry*.55),(x+rx*.43,y+ry*.12)]),WRAPPER[3],1.1)


def shumai(c):
    p=[(29,39),(31,61),(40,74),(55,79),(70,74),(80,60),(81,39)]
    contour(c,p,PASTA,76)
    for i in range(7):
        x=33+7*i
        c.line(curve([(x,43),(x+sin(i)*2,60),(55+(x-55)*.7,73)]),PASTA[0],1.4)
        c.line(curve([(x+1.3,44),(x+1.3,60),(56+(x-55)*.7,72)]),PASTA[3],.9)
    oval(c,55,39,26,12,PASTA,77)
    oval(c,55,38,21,9,PORK,78,edge=PORK[0],lobes=9,wobble=.07)
    rng=Random(78)
    for i in range(45):
        a=rng.uniform(0,2*pi); r=rng.random()**.5*.88
        c.disk((55+21*r*cos(a),38+9*r*sin(a)),rng.uniform(.55,1.3),rng.choice((PORK[0],PORK[3],CREAM[2])),None)
    c.oval((55,37),5,3,CARROT[2],CARROT[0],.8)


def pierogi(c):
    gyoza(c,rx=31,ry=18)
    # A broad, flat fork-crimped seam distinguishes it from folded gyoza.
    p=arc(55,54,31,16,pi+.06,2*pi-.06,34)
    c.line(p,WRAPPER[1],5.5)
    for i in range(13):
        a=pi+.17+i*(pi-.34)/12
        c.line([(55+31*cos(a),54+16*sin(a)),(55+26*cos(a),54+11*sin(a))],WRAPPER[0],.8)
    c.line(arc(55,54,29,14,pi+.1,2*pi-.1,34),WRAPPER[3],.65)


def gyoza_plate(c):
    plate(c)
    for x,y in ((39,44),(65,43),(29,58),(54,60),(79,58)):
        gyoza(c,x,y,14,8,True)
    oval(c,84,44,10,5.5,BLACK_BOWL,80,edge=BLACK_BOWL[0])
    oval(c,84,42,10,4.5,SHOYU,81,edge=BLACK_BOWL[0])


def pasta_shape(c,kind):
    if kind=='fusilli':
        # One continuous twisted ribbon, with its far and near faces alternating.
        for i in range(6):
            x=22+i*12; y=65-i*4.8
            p=curve([(x-5,y-7),(x+3,y-11),(x+12,y-7),(x+11,y+2),
                     (x+4,y+9),(x-4,y+5),(x+4,y-1),(x+6,y-6)],closed=True)
            paint(c,p,PASTA,82+i)
            c.line(curve([(x-4,y-7),(x+3,y-9),(x+10,y-6)]),PASTA[3],1.3)
            c.line(curve([(x+9,y-3),(x+8,y+3),(x+4,y+6)]),PASTA[0],1.05)
    elif kind in ('rigatoni','cannelloni','bucatini'):
        if kind=='bucatini':
            for i in range(5):
                a=(16,45+i*3.3); b=(93,34+i*3.3)
                strand(c,[a,b],PASTA,3.6)
                c.oval(a,2.3,2.1,PASTA[3],PASTA[0],.6)
                c.oval(a,.8,.8,'#6e482a',None)
            return
        r=15 if kind=='rigatoni' else 19
        x0,y0,x1,y1=30,65,78,43
        back=arc(x0,y0,r*.64,r,pi/2,pi*1.5,28)
        angle=atan2(y1-y0,x1-x0)
        # Local back ellipse has its long axis perpendicular to the tube.
        back=[(x0+(a-x0)*cos(angle)-(b-y0)*sin(angle),
               y0+(a-x0)*sin(angle)+(b-y0)*cos(angle)) for a,b in back]
        dx,dy=x1-x0,y1-y0
        p=[*back, (back[-1][0]+dx,back[-1][1]+dy),
           (back[0][0]+dx,back[0][1]+dy)]
        mask=paint(c,p,PASTA,89)
        d=Canvas(c.size,super_scale=c.s)
        if kind=='rigatoni':
            for j in range(7):
                t=j/6-.5
                d.line([(x0+t*r,y0+t*r*1.6),(x1+t*r,y1+t*r*1.6)],PASTA[0],1.0)
                d.line([(x0+t*r-.9,y0+t*r*1.6+.5),(x1+t*r-.9,y1+t*r*1.6+.5)],PASTA[3],.55)
        else:
            d.line([(x0-5,y0-7),(x1-5,y1-7)],PASTA[3],2.0)
        clipped(c,d,mask)
        oval(c,x1,y1,r*.64,r,PASTA,90,angle=-.44)
        c.oval((x1,y1),r*.46,r*.76,'#6f482d',PASTA[3],.85,angle=-.44)
        c.line(arc(x1,y1,r*.43,r*.56,.6,2.1,15),PASTA[0],1.25)
    elif kind=='conchiglioni':
        p=curve([(21,58),(30,36),(53,28),(75,36),(89,52),(81,68),(56,81),
                 (34,73)],closed=True)
        paint(c,p,PASTA,91)
        for i in range(9):
            x=29+i*6.6
            c.line(curve([(x,41+abs(i-4)*2),(55+(x-55)*.75,59),(55+(x-55)*.38,75)]),PASTA[0],1.2)
        contour(c,[(26,55),(45,46),(66,47),(84,56),(76,65),(55,72),(35,65)],
                ('#744d2b','#946437','#bd8d4b','#e0b567'),92)
        c.line(curve([(26,55),(45,46),(66,47),(84,56)]),PASTA[3],2.3)
        c.line(curve([(26,55),(35,65),(55,72),(76,65),(84,56)]),PASTA[2],2.6)
    elif kind=='tortellini':
        # Folded stuffed ring; its central aperture is real transparency.
        p=curve([(23,52),(30,37),(49,29),(68,34),(84,48),(84,63),(70,77),
                 (55,76),(46,67),(36,69),(23,63)],closed=True)
        outer=Canvas(c.size,super_scale=c.s)
        paint(outer,p,PASTA,93)
        hole=ell(57,51,10,8,angle=-.25)
        outer.poly(hole,(0,0,0,0),None)
        outer.line(hole,PASTA[0],1.0,closed=True)
        c.image.alpha_composite(outer.image)
        c.line(curve([(29,55),(41,42),(48,42),(47,54),(42,61),(31,64)]),PASTA[3],1.55)
        c.line(curve([(71,40),(78,52),(72,66),(60,68),(50,60)]),PASTA[0],1.35)
    elif kind in ('gnocchi','orecchiette'):
        if kind=='gnocchi':
            gnocchi(c,55,55,25,15)
        else:
            oval(c,55,55,25,17,PASTA,95,angle=-.2,lobes=7,wobble=.06)
            oval(c,54,52,16,10,('#986534','#bd8c48','#e2b96e','#f5d88d'),96,angle=-.2,edge=PASTA[1])
            c.line(arc(55,55,22,15,.1,2.9,26),PASTA[3],1.6)
    elif kind=='lasagna_sheet':
        p=[(21+i*56/144,70+1.9*sin(i*pi/6)) for i in range(145)]
        p += [(36+i*56/144,34+1.9*sin(i*pi/6)) for i in reversed(range(145))]
        paint(c,p,PASTA,97)
        for i in range(1,12):
            x=21+i*56/12
            c.line([(x,69),(x+15,35)],PASTA[1],.7)
        c.line(p[:145],PASTA[3],1.1)
    elif kind=='elbow_macaroni':
        elbow(c,55,55,24,15,8)
    elif kind=='tagliatelle_ribbon':
        p=curve([(20,65),(35,39),(53,36),(68,61),(78,70),(88,53),(88,39)])
        c.line(p,PASTA[0],9.7); c.line(p,PASTA[2],8.4)
        c.line([(x,y-2.2) for x,y in p],PASTA[3],2.2)
        c.line([(x,y+2.2) for x,y in p],PASTA[1],1.2)
    else:
        raise ValueError(kind)


def gnocchi(c,x,y,rx,ry):
    oval(c,x,y,rx,ry,WRAPPER,98,angle=-.27,lobes=5,wobble=.035)
    for i in range(5):
        t=(i-2)*.28; xx=x+rx*t; h=ry*(1-t*t)**.5
        p=curve([(xx-3,y-h*.76),(xx+1.5,y-h*.2),(xx+2,y+h*.65)])
        c.line(p,WRAPPER[0],max(.65,rx*.047)); c.line([(a-.8,b) for a,b in p],WRAPPER[3],.7)


def elbow(c,x,y,rx,ry,w,angle=0):
    pts=arc(0,0,rx,ry,pi*.03,pi*1.05,45)
    pts=[(x+a*cos(angle)-b*sin(angle),y+a*sin(angle)+b*cos(angle)) for a,b in pts]
    strand(c,pts,PASTA,w)
    for a,b in (pts[0],pts[-1]):
        c.oval((a,b),w*.47,w*.39,PASTA[3],PASTA[0],.6)
        c.oval((a,b),w*.26,w*.21,'#77512e',None)


def pasta_plate(c,kind):
    plate(c)
    if kind=='mac_and_cheese':
        rng=Random(101)
        # Overlap elbows at varied angles, with sauce visible between them.
        oval(c,55,55,30,15,EGG,101,edge=PASTA[0],lobes=7,wobble=.08)
        for i,(x,y) in enumerate(((38,41),(50,40),(64,41),(74,45),(30,49),
                                  (43,49),(57,48),(70,50),(80,53),(34,57),
                                  (49,57),(62,58),(74,60),(43,65),(58,65))):
            elbow(c,x,y,7.2,4.6,4.6,rng.uniform(-pi,pi))
        for _ in range(28):
            x,y=rng.uniform(32,79),rng.uniform(44,64)
            c.disk((x,y),.6,FRIED[1],None)
    else:
        for x,y in ((40,42),(57,42),(73,47),(30,52),(46,53),(63,55),(78,58),
                    (38,63),(54,65),(69,65)):
            gnocchi(c,x,y,8.5,5.2)
        pasta_sauce(c,55,48,19,7.5,102)
        leaf(c,(56,49),(48,39),3.5); leaf(c,(56,49),(66,40),3.5)


def rice_dish(c,kind):
    plate(c)
    pal=RICE if kind=='curry_rice' else ('#b09b72','#d0b98e','#e7d1a6','#fbebca')
    p=ell(55 if kind=='risotto' else 38,55,32 if kind=='risotto' else 20,15,
          lobes=8,wobble=.055)
    mask=paint(c,p,pal,103)
    d=Canvas(c.size,super_scale=c.s); rng=Random(103)
    for _ in range(190):
        x,y=rng.uniform(19,89),rng.uniform(38,72)
        d.oval((x,y),rng.uniform(1.1,2.0),.67,pal[3],pal[1],.35,angle=rng.uniform(-1,1))
    clipped(c,d,mask)
    if kind=='curry_rice':
        contour(c,[(49,46),(62,39),(80,43),(88,56),(77,67),(62,70),(49,62)],SHOYU,104)
        for i,(x,y) in enumerate(((61,45),(76,48),(66,57),(81,58),(58,63))):
            chunk(c,x,y,(CARROT,COOKED,CREAM)[i%3],105+i,5.5,3.5)
    else:
        for i,(x,y) in enumerate(((38,47),(61,44),(74,54),(45,60),(63,63))):
            c.oval((x,y),5,2.8,COOKED[2],COOKED[0],.65,angle=.4)
            c.line([(x-3,y),(x+2,y-1)],CREAM[2],.65)
        scallions(c,53,51,12,5,106)


# Every target is an independent logical frame with the standard foot anchor.
_SPECS = {}
for kind in ('shoyu_ramen','miso_ramen','tonkotsu_ramen','tempura_udon','pho',
             'wonton_soup','laksa','vegetable_stew'):
    _SPECS['noodle_dish_'+kind]=((108,92),partial(soup,kind=kind))
for kind in ('cold_soba','yakisoba','spaghetti_marinara','fettuccine_alfredo',
             'pad_thai','chow_mein'):
    _SPECS['noodle_dish_'+kind]=((108,72),partial(served_noodles,kind=kind))
_SPECS.update({
    'noodle_dish_lasagna': ((108,72),lasagna),
    'noodle_dish_pizza': ((92,56),pizza),
    'noodle_dish_pizza_slice': ((56,40),partial(pizza,sliced=True)),
    'noodle_dish_gyoza_plate': ((108,72),gyoza_plate),
    'noodle_dish_mac_and_cheese': ((108,76),partial(pasta_plate,kind='mac_and_cheese')),
    'noodle_dish_gnocchi_marinara': ((108,72),partial(pasta_plate,kind='gnocchi')),
    'noodle_dish_risotto': ((108,64),partial(rice_dish,kind='risotto')),
    'noodle_dish_curry_rice': ((108,64),partial(rice_dish,kind='curry_rice')),
    'noodle_ingredient_gyoza': ((80,52),gyoza),
    'noodle_ingredient_gyoza_fried': ((80,52),partial(gyoza,fried=True)),
    'noodle_ingredient_bao': ((68,60),bao),
    'noodle_ingredient_soup_dumpling': ((76,52),partial(bao,kind='soup_dumpling')),
    'noodle_ingredient_wonton': ((64,52),wonton),
    'noodle_ingredient_shumai': ((76,68),shumai),
    'noodle_ingredient_pierogi': ((84,52),pierogi),
})
for kind,size in (
    ('fusilli',(92,60)),('rigatoni',(84,64)),('cannelloni',(92,72)),
    ('bucatini',(96,48)),('conchiglioni',(84,68)),('tortellini',(80,64)),
    ('gnocchi',(64,48)),('orecchiette',(68,52)),('lasagna_sheet',(88,56)),
    ('elbow_macaroni',(72,44)),('tagliatelle_ribbon',(92,60)),
):
    _SPECS['noodle_ingredient_'+kind]=(size,partial(pasta_shape,kind=kind))

ART={name: PropArt(size,partial(source,size,draw),'food')
     for name,(size,draw) in _SPECS.items()}
TARGETS=targets(ART)
