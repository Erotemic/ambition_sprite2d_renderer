"""Frontal Magic Dimension terrain elevations and habitat-specific accents.

Terrain tiles intentionally fill their publication frames. Their upper walking
edge and dimensions match the older reference geometry. Alternate tiles share
boundary colours; the mineral, root and masonry detail stays within each tile.
All artwork is in XY; no implied floor tops, animated creatures or mushrooms.
"""
from functools import partial
from math import sin, cos, pi
from random import Random

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._flat_scenery_art import flat_art
from ._scenery_surface_art import curve, tint
from .magical_landscape_layers import star
from .magical_near_landscape import blade, blossom


PALE='#fff0d9'
INK='#57426c'


def rectangle(c,x0,y0,x1,y1,col):
    c.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],col,None)


def band(c,y,amp,col,variant=0):
    """A full-width bed whose elevation and slope agree at both tile ends."""
    w,h=c.size
    pts=[(x,y+amp*sin(pi*x/w)**2*(.64*sin(2*pi*x/w+variant*1.7)+.36*cos(6*pi*x/w+variant))) for x in range(0,w+1,4)]
    c.poly(pts+[(w,h),(0,h)],col,None)
    return pts


def soil_roots(c,x,y,length,rng,col,highlight):
    dx=rng.uniform(-14,14)
    q=curve([(x,y),(x+dx*.4,y+length*.24),(x-dx*.4,y+length*.58),(x+dx,y+length)])
    c.line(q,col,3);c.line([(u+1,v) for u,v in q],highlight,1)
    for f,side in ((.30,-1),(.57,1),(.73,-1)):
        xx,yy=q[int(f*(len(q)-1))]; end=(xx+side*rng.uniform(6,15),yy+length*.16)
        c.line(curve([(xx,yy),(xx+side*5,yy+length*.07),end]),col,1.3)


def town(c,v):
    w,h=c.size; rng=Random(7100+v)
    rectangle(c,0,0,w,h,'#8f759d')
    # Flat dressed stone, with staggered courses and individually ornamented blocks.
    for j,y in enumerate(range(34,h,46)):
        for k,x in enumerate(range(-64 if j%2 else 0,w,64)):
            col=('#bba0c6','#ad90bd','#c4a6c8','#b59ac5','#c7b1d0')[(j+k+v)%5]
            rectangle(c,x+1,y+1,x+63,y+43,col)
            c.line([(x+4,y+3),(x+60,y+3)],tint(col,PALE,.32),1.8)
            c.line([(x+5,y+41),(x+59,y+41)],tint(col,INK,.27),1.4)
            if 12<x<w-65 and (j+k+v)%4==0:
                cx=x+32;cy=y+22
                c.poly([(cx,cy-9),(cx+15,cy),(cx,cy+9),(cx-15,cy)],tint(col,INK,.18),None)
                star(c,cx,cy,5,tint(col,PALE,.65))
    rectangle(c,0,0,w,8,'#eadacb');rectangle(c,0,8,w,14,'#d1b7d5')
    rectangle(c,0,14,w,34,'#8777ac')
    for x in range(16,w,32):
        c.poly([(x-9,24),(x,17),(x+9,24),(x,31)],'#e5bd91' if (x//32+v)%2==0 else '#7dc0b6',None)
        c.disk((x,24),2,'#f9e3cc',None)
    c.line([(0,34),(w,34)],'#dec5df',2)


def garden(c,v):
    w,h=c.size;rng=Random(7200+v)
    rectangle(c,0,0,w,h,'#9a7c9c')
    for y,a,col in ((0,0,'#9bd0a3'),(8,3,'#72b4a0'),(20,8,'#b5a6a5'),(40,11,'#b99ab4'),(72,15,'#ad8bab'),(120,19,'#9d80a1'),(186,13,'#8b7397'),(256,17,'#957d9f')):
        band(c,y,a,col,v)
    for x in range(36,w-27,36):
        soil_roots(c,x,16,rng.uniform(28,57),rng,'#806a90','#c3aaae')
    for j in range(80):
        x=rng.uniform(9,w-9); y=rng.uniform(30,h-7); s=rng.uniform(2,6)
        c.oval((x,y),s*1.5,s*.6,rng.choice(('#8b759a','#d0b6bb','#c7a6b8','#a28da6')),None)
    for x,y in ((84,88),(205,130),(345,78),(438,153)):
        yy=y+v*11;c.poly([(x-10,yy),(x,yy-5),(x+11,yy),(x+6,yy+6),(x-5,yy+7)],'#8e7ba4',None)
        c.line([(x-8,yy),(x,yy-4),(x+9,yy)],'#d2b4c3',1)
    c.line([(0,1),(w,1)],'#d1e6b2',2)


def marsh(c,v):
    w,h=c.size;rng=Random(7300+v)
    rectangle(c,0,0,w,h,'#657e91')
    for y,a,col in ((0,0,'#a8cd94'),(7,3,'#70ac98'),(19,6,'#799b91'),(40,12,'#9faaa2'),(68,15,'#829c9b'),(110,19,'#748e9b'),(164,16,'#76849c'),(244,18,'#65788d')):
        band(c,y,a,col,v)
    for x in range(29,w-24,26):
        soil_roots(c,x,10,rng.uniform(32,70),rng,'#5b777d','#a9beab')
    for i in range(42):
        x=rng.uniform(12,w-12);y=rng.uniform(44,h-12);rx=rng.uniform(3,10);ry=rng.uniform(2,4)
        c.oval((x,y),rx,ry,'#657f92',None);c.line([(x-rx*.65,y-1),(x+rx*.4,y-2)],'#b0bdb2',1)
    c.line([(0,1),(w,1)],'#c9e5aa',2)


def sand(c,v):
    w,h=c.size;rng=Random(7400+v)
    rectangle(c,0,0,w,h,'#ae779f')
    for y,a,col in ((0,0,'#f6d9b2'),(6,2,'#e9b8a0'),(17,7,'#d995a3'),(34,12,'#edb99e'),(50,13,'#cc8b9e'),(72,18,'#f0c4a3'),(88,12,'#b979a0'),(120,25,'#d69b9f'),(149,18,'#e6b3a3'),(190,22,'#c1829e'),(246,18,'#ae779f')):
        pts=band(c,y,a,col,v)
        if y not in (0,6):c.line(pts,tint(col,PALE,.20),1.1)
    for i in range(110):
        x=rng.uniform(10,w-10);y=rng.uniform(12,h-10);dx=rng.uniform(2,8)
        c.line([(x,y),(x+dx,y+rng.uniform(-1,1))],rng.choice(('#f8d1b8','#a97195','#c58c9c')),1)
    c.line([(0,1),(w,1)],'#ffe5be',2)


def cloud(c,v):
    w,h=c.size;rng=Random(7500+v)
    rectangle(c,0,0,w,h,'#b19cd2')
    for y,a,col in ((0,0,'#fff0ee'),(7,5,'#f2dff3'),(26,14,'#dfc7ee'),(66,18,'#c8afe1'),(128,21,'#bca4d9'),(204,27,'#ac97cd')):
        band(c,y,a,col,v)
    # Soft connected swirls, not a tiled row of separate cloud platforms.
    for i in range(5):
        x=45+i*103; y=38+rng.uniform(-7,12); rx=rng.uniform(32,43);ry=rng.uniform(12,21)
        c.oval((x,y),rx,ry,'#f2dff3',None)
        pts=[(x+rx*.72*cos(a)*(1-k/100),y+ry*.69*sin(a)*(1-k/100)) for k,a in enumerate([j*2*pi/72 for j in range(65)])]
        c.line(pts,'#cdb1e2',1.6)
    c.line([(0,1),(w,1)],'#fff8f2',2)


def cave(c,v):
    w,h=c.size;rng=Random(7600+v)
    rectangle(c,0,0,w,h,'#49345e')
    for y,a,col in ((0,0,'#c6a1ce'),(3,1,'#8d68a4'),(11,4,'#65467d'),(20,6,'#9971aa'),(28,5,'#72508c'),(40,6,'#513b6a'),(53,4,'#80609a')):
        band(c,y,a,col,v)
    for i in range(20):
        x=rng.uniform(8,w-8);y=rng.uniform(9,h-6);c.line([(x,y),(x+3,y-1),(x+5,y)],rng.choice(('#bc9dc8','#a77dbb','#684d87')),1)
    for i in range(4):
        x=32+i*64;y=24+rng.uniform(-5,12);rx=rng.uniform(8,14);ry=rng.uniform(6,10)
        c.oval((x,y),rx,ry,'#553970','#c09ad2',1.2)
        c.oval((x,y),rx*.70,ry*.66,'#886bb9',None)
        star(c,x,y,4,'#dfbfdd')
    c.line([(0,1),(w,1)],'#dfbbdf',1.8)


def terrain_frame(size,painter,variant,flip=False):
    c=Canvas(size,super_scale=3);painter(c,variant);im=c.finish()
    if flip:im=im.transpose(1) # Pillow FLIP_TOP_BOTTOM
    return (im,)


def willow(c,v):
    w,h=c.size;rng=Random(7700+v);base=h-18;x=w*.48
    trunk=curve([(x-21,base),(x-10,base-100),(x-21,base-190),(x+4,base-291),(x+16,base-294),(x+15,base-195),(x+22,base-96),(x+27,base)])
    c.poly(trunk,'#82648b','#604971',2)
    for dx,dy in ((-135,-270),(-65,-320),(72,-318),(148,-260)):
        q=curve([(x,base-190),(x+dx*.42,base-245),(x+dx,base+dy)])
        c.line(q,'#76577f',13)
        for i in range(6):
            u=(i+.35)/6; xx=x+dx*u;yy=base-232+(dy+232)*u
            length=rng.uniform(74,135)
            c.line(curve([(xx,yy),(xx+9,yy+length*.42),(xx-5,yy+length)]),'#408d8b',2.4)
            for j in range(5):
                f=(j+1)/6; root=(xx+sin(f*pi)*5,yy+length*f)
                blade(c,root,(root[0]+(-1)**j*12,root[1]+15),4,('#4faaa0','#7bbdb1','#b4d3a2')[j%3],2)
            blossom(c,xx-5,yy+length,6,('#e8a5cf','#eac873')[v],1)


def desert_fan(c,v):
    w,h=c.size;rng=Random(7800+v);base=h-18;x=w*.5
    # Tall ribbon-leaf yucca, with branched flower sprays (no cap shape).
    for i in range(15):
        u=(i-7)/7;ht=rng.uniform(h*.32,h*.63)*(1-.55*abs(u))
        blade(c,(x,base),(x+u*w*.38,base-ht),rng.uniform(5,10),('#498c91','#65b4ab','#93c1b1','#ad94c5')[(i+v)%4],u*20)
    for j,dx in enumerate((-53,9,55)):
        y=base-h*(.69+.08*(j%2));q=curve([(x,base),(x+dx*.35,base-h*.41),(x+dx,y)])
        c.line(q,'#567d86',4)
        for k in range(4):
            xx=x+dx+(-1)**k*(11+k*3);yy=y+k*13
            c.line([(x+dx,yy+4),(xx,yy)],'#567d86',2)
            blossom(c,xx,yy,9,('#ffda82','#eb9bce','#ffe3cc')[(k+v)%3],k%3)


def cave_vein(c,v):
    w,h=c.size;rng=Random(7900+v)
    # Attached strata formation: mineral veins are embedded in the rock face.
    edge=curve([(18,h*.84),(w*.15,h*.49),(w*.24,h*.22),(w*.43,h*.13),(w*.58,h*.23),(w*.78,h*.46),(w-18,h*.80)])
    c.poly(edge+[(w-18,h-16),(18,h-16)],'#4a345e','#342646',2)
    for i,col in enumerate(('#76558a','#ae77b1','#6d4c85','#9866a2')):
        pts=[(x,y+(h-16-y)*(.14+i*.17+.032*sin(x*.035+i))) for x,y in edge]
        c.line(pts,col,5 if i==1 else 3)
    for i in range(4):
        x=w*(.22+i*.18); y=h*(.58+rng.uniform(-.04,.16));r=rng.uniform(12,20)
        shape=[(x+r*cos(a)*(1+.13*sin(5*a+i)),y+r*.7*sin(a)) for a in [k*2*pi/48 for k in range(48)]]
        c.poly(shape,'#302742','#a87abd',2)
        c.line([(x+(u-x)*.74,y+(t-y)*.74) for u,t in shape],'#d7a8cf',1.2,closed=True)
        star(c,x,y,r*.35,('#c4a8e0','#d6a7ca','#9fc9d5')[(i+v)%3])


ART={}
for name,size,painter,mat,flip in (
    ('town',(512,320),town,'stone',False),('garden',(512,320),garden,'soil',False),
    ('marsh',(512,320),marsh,'soil',False),('sand',(512,320),sand,'soil',False),
    ('cloud',(512,320),cloud,'air',False),('cave_floor',(256,64),cave,'stone',False),
    ('cave_roof',(256,64),cave,'stone',True)):
    for v in range(2):
        ART[f'magical_terrain_{name}_{v}']=PropArt(size,partial(terrain_frame,size,painter,v,flip),mat)
for name,size,painter,mat in (
    ('willow',(440,420),willow,'plant'),('desert_fan',(320,300),desert_fan,'plant'),
    ('cave_vein',(380,185),cave_vein,'stone')):
    for v in range(2):
        ART[f'magical_terrain_{name}_{v}']=flat_art(size,partial(painter,v=v),mat)
TARGETS=targets(ART)
