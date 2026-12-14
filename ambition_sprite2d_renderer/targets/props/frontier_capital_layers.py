"""Flat world-space elevations for the Western capital's inhabited plateau.

All walking and attachment coordinates are in logical XY frame pixels.
The front faces have no exposed ground tops or projected side returns.
"""
from functools import partial
from math import sin, pi, cos
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask
from .frontier_desert_biomes import rock_face, rect, steel_beam

INK='#383a3b'; TEAL='#517772'; TEAL_D='#354f50'; GOLD='#d4ab72'
CREAM='#efd4a6'; BRICK='#a66b55'; STONE='#b89975'; IRON='#454c50'

# y=26 is the continuous city street; y=514 is the basin floor.
# A broad geologic mass, rather than a tiled sequence of narrow mesas.
PLATEAU_TOP=26
PLATEAU_BASE=514
PLATEAU_PROFILE=[(18,514),(29,467),(21,424),(39,389),(35,345),
 (51,308),(49,261),(66,225),(55,188),(79,144),(75,102),(93,69),
 (86,41),(101,26),(1895,26),(1913,38),(1910,78),(1925,112),
 (1921,149),(1941,185),(1935,227),(1951,270),(1944,310),(1964,350),
 (1958,393),(1976,438),(1981,477),(1982,514)]


def plateau(c):
    palette=('#98654f','#b77a55','#d19a69','#c58a61','#ad6f51','#e0b183','#ae785b')
    rock_face(c,PLATEAU_PROFILE,7191,palette)
    d=Canvas(c.size,super_scale=c.s); rng=Random(612)
    # Recognizable beds extend the entire bluff, but weathering differs
    # along its length. These are thin painted ledges, not extruded slabs.
    for j,(y,t,col) in enumerate(((32,7,'#d7ab79'),(74,9,'#995d46'),(127,11,'#c18a5e'),(203,8,'#86523f'),(288,12,'#e0b07b'),(383,8,'#925b48'),(454,8,'#d2a172'))):
        p=[(12+i*1976/130,y+2.4*sin(i*.16+j)+1.2*sin(i*.83+j)) for i in range(131)]
        d.poly(p+[(x,v+t+1.5*sin(i*.4)) for i,(x,v) in reversed(list(enumerate(p)))],col,None)
        d.line(p,'#e7ba88',.75)
    for x in (180,355,633,920,1190,1450,1732,1855):
        y=rng.uniform(44,142); dx=rng.uniform(-30,36)
        p=[(x+dx*t+5*sin(t*12+x),y+(514-y)*t) for t in (i/32 for i in range(33))]
        a=[(u-(5+13*t/32),v) for t,(u,v) in enumerate(p)]
        b=[(u+5,v) for u,v in p]
        d.poly(a+b[::-1],(74,43,37,66),None);d.line(p,'#885640',1.3)
        for k in (7,19,26):
            u,v=p[k];d.line([(u,v),(u+10,v+9),(u+16,v+17)],'#8a5946',.9)
    shape=PLATEAU_PROFILE+[(1982,c.size[1]-14),(18,c.size[1]-14)]
    clipped(c,d,contour_mask(c,shape))
    c.line([(101,26),(1895,26)],'#edc490',1.8)


def retaining(c,kind=0):
    """A continuous retaining front with deep arch-shaped recesses."""
    w,h=c.size; x0,x1=8,w-8; y0=18; base=h-12
    pal=('#b5a083','#a49380','#a68a71')
    body=pal[kind%3]
    rect(c,x0,y0,x1,base,body,'#675c50',1.2)
    rng=Random(331+kind)
    for j,y in enumerate(range(y0+18,base,18)):
        c.line([(x0,y),(x1,y)],'#817566',.85)
        for x in range(x0+22+(j%2)*21,x1-5,43):
            c.line([(x,y-18),(x,y)],'#887967',.8)
    for x in range(70,w-35,116):
        r=36; bottom=base-7; arch_y=53
        rim=[(x+r*cos(pi+i*pi/22),arch_y+r*sin(pi+i*pi/22)) for i in range(23)]
        c.poly([(x-r,bottom),*rim,(x+r,bottom)],'#76695c',None)
        r=29; rim=[(x+r*cos(pi+i*pi/22),arch_y+4+r*sin(pi+i*pi/22)) for i in range(23)]
        c.poly([(x-r,bottom),*rim,(x+r,bottom)],'#555952',None)
        c.line([(x-r+2,bottom),(x-r+2,arch_y+8)],'#ad987b',2.5)
        c.line([(x+r-2,bottom),(x+r-2,arch_y+8)],'#383e3f',2)
        for k in range(4):
            t=pi+k*pi/4;c.line([(x+32*cos(t),arch_y+32*sin(t)),(x+39*cos(t),arch_y+39*sin(t))],'#6b6156',.8)
    rect(c,x0,12,x1,24,'#d7bc93','#756655',1.5)
    c.line([(x0+1,12),(x1-1,12)],CREAM,1.5)
    rect(c,x0,base-7,x1,base,'#827364',None)


def window(c,x,y,w,h,lit=False,arch=False):
    rect(c,x-3,y-3,x+w+3,y+h+3,'#d8c09b','#534e45',1)
    rect(c,x,y,x+w,y+h,'#3e5556' if not lit else '#ad8052',INK,.9)
    rect(c,x+2,y+2,x+w-2,y+h*.32,'#829b96' if not lit else '#ebcb8e')
    c.line([(x+w/2,y),(x+w/2,y+h)],'#c6b89c',1.35)
    c.line([(x,y+h*.47),(x+w,y+h*.47)],'#c6b89c',1.25)
    rect(c,x-5,y+h+3,x+w+5,y+h+7,'#cbb38c','#67594a',.7)


def block(c,kind,*,entrances=True):
    """Tall brick and dressed stone urban blocks with distinct rooflines."""
    w,h=c.size; ground=h-12; rng=Random(400+kind)
    variants=(
        [(10,178,80,'#b88061'),(188,374,38,'#c5ab86'),(385,550,112,'#916e62')],
        [(10,206,88,'#b69b7d'),(216,365,50,'#a7755d'),(375,550,105,'#c5a47f')],
        [(10,171,104,'#ac785f'),(180,382,69,'#bb9b7a'),(391,550,35,'#a98e75')],
        [(10,194,53,'#bd9470'),(204,370,112,'#997461'),(380,550,65,'#c0a382')],
    )
    for k,(x0,x1,top,col) in enumerate(variants[kind]):
        rect(c,x0,top,x1,ground,col,'#56493f',1.4)
        for j,y in enumerate(range(top+10,ground,12)):
            c.line([(x0+1,y),(x1-1,y)],'#87715e',.7)
            for x in range(x0+14+(j%2)*14,x1-5,31):c.line([(x,y-10),(x,y)],'#8f7964',.55)
        for x in (x0+2,x1-11):rect(c,x,top+5,x+9,ground,'#c9af8a','#86725c',.75)
        for y in range(top+29,ground-55,58):
            for x in range(x0+25,x1-38,48):window(c,x,y,28,35,lit=rng.random()<.20)
            rect(c,x0+7,y+45,x1-7,y+49,'#ae9272',None)
        # Roofs are orthographic silhouettes with differentiated cornices.
        if (kind+k)%3==0:
            c.poly([(x0-3,top),(x0+26,top-18),(x1-26,top-18),(x1+3,top)],TEAL_D,INK,1.2)
            c.line([(x0+28,top-17),(x1-28,top-17)],'#83a09a',1.1)
        elif (kind+k)%3==1:
            rect(c,x0+22,top-12,x1-22,top,'#c9ad84','#64584a',1)
            for x in range(x0+22,x1-18,22):rect(c,x,top-16,x+10,top-9,'#b39a78',None)
        else:
            rect(c,x0+17,top-23,x0+33,top,'#875c4e',INK,.9)
            rect(c,x0+15,top-25,x0+35,top-21,'#bea080',INK,.7)
        rect(c,x0-4,top-4,x1+4,top+5,'#e0c29b','#6d5f50',1)
        for x in range(x0+17,x1-16,18):rect(c,x,top+6,x+5,top+11,'#776451',None)
        # A skyline elevation has no fake interaction affordance. The street
        # version retains its historic entrance artwork for existing users.
        if entrances:
            # Visible doors at the terrace, not houses floating on the skyline.
            cx=(x0+x1)/2
            rect(c,cx-20,ground-47,cx+20,ground,'#d3bb93','#61584c',1.2)
            rect(c,cx-16,ground-43,cx+16,ground,'#3c5353',INK,1)
            rect(c,cx-11,ground-38,cx+11,ground-20,'#8aada4',None)
            c.disk((cx+9,ground-17),1.6,GOLD,None)
        else:
            for x in range(x0+25,x1-38,48):
                window(c,x,ground-57,28,35,lit=False)
        rect(c,x0,ground-6,x1,ground,'#9a876c',None)


def clock_tower(c):
    w,h=c.size; g=h-12; mid=w/2
    for x0,x1,top in ((23,w-23,118),(50,w-50,67)):
        rect(c,x0,top,x1,g,'#c9ae85','#5a5047',1.5)
        for y in range(top+12,g,12):c.line([(x0+1,y),(x1-1,y)],'#9b8467',.65)
        for x in (x0+5,x1-12):rect(c,x,top+5,x+7,g,'#e0c39b','#9f8868',.6)
        rect(c,x0-4,top-5,x1+4,top+6,TEAL_D,INK,1)
    c.poly([(43,67),(67,36),(mid,15),(w-67,36),(w-43,67)],TEAL,INK,1.6)
    c.line([(67,36),(mid,15),(w-67,36)],'#91a59a',1.5)
    c.line([(mid,15),(mid,6)],INK,1.5)
    c.disk((mid,100),26,TEAL_D,GOLD,2);c.disk((mid,100),21,CREAM,None)
    for i in range(12):
        a=i*pi/6;c.line([(mid+17*cos(a),100+17*sin(a)),(mid+20*cos(a),100+20*sin(a))],INK,1.2)
    c.line([(mid,86),(mid,100),(mid+12,107)],INK,2.2)
    for y in (147,208,269,330):
        if y+36<g:window(c,mid-21,y,42,37)
    rect(c,mid-20,g-51,mid+20,g,'#40514f','#746753',1.2)
    rect(c,18,g-8,w-18,g,'#9e876c',None)


def promenade(c):
    w,h=c.size; left=6;right=w-6; deck=28
    rect(c,left,deck,right,deck+13,'#bba17d',INK,1.1)
    c.line([(left,deck),(right,deck)],CREAM,1.5)
    for x in range(left+10,right-3,27):
        c.line([(x,deck+2),(x,deck+12)],'#82735d',.9)
        steel_beam(c,(x,9),(x,deck),2)
    steel_beam(c,(left+3,9),(right-3,9),2.4)
    for x in range(left+33,right-20,100):
        steel_beam(c,(x,deck+14),(x,85),5)
        steel_beam(c,(x,85),(min(right-8,x+48),deck+14),4)
        rect(c,x-6,80,x+7,91,IRON,INK,1);c.bolt((x,86),2)


def rail(c):
    w,h=c.size; l=5;r=w-5;y=14
    rect(c,l,y,r,y+9,'#a5a29b',INK,1)
    c.line([(l,y),(r,y)],'#e1d7bd',1.4)
    for x in range(l+7,r-4,20):rect(c,x,y+10,x+10,y+18,'#79583f',INK,.7)
    rect(c,l,y+19,r,y+39,'#65716d',INK,1.4)
    c.line([(l,y+22),(r,y+22)],'#b7b4a1',1.2)
    for x in range(l+9,r-4,24):c.bolt((x,y+31),1.4,'#c6b9a1')
    # Truss visible against the rock; bracket roots are distinct.
    for x in range(l+24,r-18,86):
        steel_beam(c,(x,y+39),(x,100),5)
        steel_beam(c,(x,100),(min(r-6,x+43),y+39),5)
        rect(c,x-7,94,x+8,105,IRON,INK,1);c.bolt((x,99),2.4,GOLD)


def service_pier(c):
    w,h=c.size; left=13;right=w-13; g=h-12
    # Narrow full-height frontal lattice; feet sit on the basin floor.
    for x in (left,right):
        steel_beam(c,(x,12),(x,g),7)
    for y in range(30,g-5,68):
        y1=min(g,y+68); steel_beam(c,(left,y),(right,y1),4)
        steel_beam(c,(right,y),(left,y1),4); steel_beam(c,(left,y1),(right,y1),4)
    rect(c,7,8,w-7,23,'#80634b',INK,1.2)
    for x in (left,right):rect(c,x-7,g-8,x+7,g,'#b99d78',INK,.9)


def cliff_dwelling(c,kind):
    w,h=c.size; g=h-29
    # Front of a modest inhabited alcove, with its own wall anchors.
    rect(c,19,g-94,w-19,g,'#b89673' if kind==0 else '#a9785e',INK,1.4)
    for y in range(g-87,g,10):c.line([(21,y),(w-21,y)],'#81634e',.8)
    c.poly([(12,g-94),(w/2,g-120),(w-12,g-94)],TEAL_D if kind==0 else '#6e6253',INK,1.5)
    for x in (37,w-73):window(c,x,g-76,32,37,lit=True)
    rect(c,w/2-17,g-48,w/2+17,g,'#364644', '#d5b88e',1.8)
    rect(c,9,g,w-9,g+10,'#a98458',INK,1.3)
    c.line([(10,g),(w-10,g)],CREAM,1.2)
    for x in (29,w-29):
        steel_beam(c,(x,g+10),(x,g+18),4)


def rock_shelf(c,kind):
    w,h=c.size; top=14; rng=Random(619+kind)
    # Broad natural bench with a short eroded toe, cut from horizontal beds.
    outline=[(12,top+4),(22,top),(w-28,top),(w-13,top+4),
             (w-20,top+17),(w*.80,top+24),(w*.72,h-17),
             (w*.43,h-10),(w*.29,h-20),(w*.15,top+30),(19,top+22)]
    if kind: outline=[(w-x,y) for x,y in reversed(outline)]
    c.poly(outline,'#aa7151','#76503e',1.2)
    layer=Canvas(c.size,super_scale=c.s)
    for k,(y,col) in enumerate(((top+5,'#e4bc87'),(top+13,'#c88b5d'),(top+26,'#9e6047'),(top+36,'#d4a16b'))):
        p=[(10+i*(w-20)/60,y+1.8*sin(i*.42+k)) for i in range(61)]
        layer.poly(p+[(x,v+8) for x,v in reversed(p)],col,None)
    for x in range(34,w-22,35):
        layer.line([(x,top+4),(x+rng.randrange(-8,9),top+19),(x-4,top+35)],'#80503d',1.1)
    clipped(c,layer,contour_mask(c,outline));c.line([(22,top),(w-28,top)],CREAM,1.2)


def street_lamp(c):
    w,h=c.size; x=w/2;g=h-12
    rect(c,x-10,g-10,x+10,g,'#766c5b',INK,1)
    c.line([(x,g-10),(x,36),(x+19,36)],IRON,5)
    c.line([(x-1,g-12),(x-1,38),(x+18,38)],'#aab4a6',1.4)
    c.poly([(x+8,42),(x+16,31),(x+23,31),(x+31,42)],TEAL_D,INK,1.2)
    rect(c,x+11,42,x+28,61,'#e6b771',INK,1.1)
    c.line([(x+20,43),(x+20,60)],IRON,1.3);rect(c,x+9,60,x+30,65,TEAL_D,INK,1)
    c.line([(x+4,37),(x+12,30),(x+20,36)],IRON,1.7)


def planter(c):
    w,h=c.size;g=h-12;mid=w/2;rng=Random(870)
    # Small, dry-climate ornamental plant with a broad frontal stone planter.
    for i in range(15):
        x=mid+rng.uniform(-36,36);y=rng.uniform(14,48)
        c.line([(mid,g-24),(mid+(x-mid)*.6,55),(x,y)],'#656b4b',1.9)
        for t in (.25,.55,.82):
            a=mid+(x-mid)*t;b=(g-24)+(y-g+24)*t
            c.oval((a+(-1 if i%2 else 1)*4,b),6,2.7,rng.choice(('#6a8160','#84966c','#a7a976')),None,angle=-20 if i%2 else 20)
    c.poly([(14,g-29),(w-14,g-29),(w-21,g),(21,g)],'#a28b6f',INK,1.1)
    rect(c,10,g-31,w-10,g-24,'#dec19a','#786b59',1)
    c.line([(25,g-8),(w-25,g-8)],'#81705a',1.3)


def bench(c):
    w,h=c.size;g=h-12
    for x in (23,w-23):
        steel_beam(c,(x,g-27),(x,g),4);steel_beam(c,(x,g-27),(x,g-46),3)
        c.line([(x-7,g),(x+7,g)],IRON,2.5)
    for y in (g-45,g-36,g-26):rect(c,12,y,w-12,y+6,'#a9784e',INK,1)
    c.line([(14,g-25),(w-14,g-25)],CREAM,1)


GROUPS=(
    ('plateau',(2000,540),plateau,'stone','terrain'),
    *((f'retaining_{i}',(720,158),partial(retaining,kind=i),'stone','middle') for i in range(3)),
    *((f'urban_block_{i}',(560,390),partial(block,kind=i),'stone','middle') for i in range(4)),
    ('clock_tower',(170,410),clock_tower,'stone','middle'),
    ('promenade',(610,105),promenade,'metal','middle'),
    ('rail_bracket',(670,118),rail,'metal','middle'),
    ('service_pier',(100,520),service_pier,'metal','middle'),
    *((f'cliff_dwelling_{i}',(188,160),partial(cliff_dwelling,kind=i),'wood','middle') for i in range(2)),
    *((f'rock_shelf_{i}',(250,70),partial(rock_shelf,kind=i),'stone','terrain') for i in range(2)),
    ('street_lamp',(86,155),street_lamp,'metal','middle'),
    ('planter',(110,95),planter,'stone','middle'),
    ('bench',(140,75),bench,'wood','middle'),
)
ART={f'frontier_capital_layer_{name}':flat_art(size,fn,material) for name,size,fn,material,role in GROUPS}
ROLES={f'frontier_capital_layer_{name}':role for name,size,fn,material,role in GROUPS}
TARGETS=targets(ART)
