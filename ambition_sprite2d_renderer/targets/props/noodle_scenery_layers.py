"""Independent transparent scenery cards for the Noodle Dimension.

Each family shares an authored coordinate system and frame, not a tight
per-piece crop. Place peers as separate props at the same authored rectangle
for a composite, or use them independently. Layer roles are catalog paint
bands, not gameplay or collision depths. No foreground blur is baked in.
"""
from dataclasses import dataclass
from functools import lru_cache, partial
from math import cos, sin, pi
from random import Random

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import curve
from .noodle_restaurant import arc, stroke, GREEN, TEAL, CREAM, WOOD
from .noodle_temple_architecture import PASTA, TOAST, CHEESE, FIZZ, FOAM

# Distance-dependent material values, not baked depth of field.
FAR = ('#677e72','#8e9a76','#b3ba8c','#d4d4a4')
MID = ('#a06b35','#c9944d','#edc578','#fff1b4')
NEAR = ('#806841','#ae955e','#d8ba7c','#f5dfa7')
ROOT = ('#695a3b','#9c8a4c','#c2b56c','#f4df9e')
LEAF = ('#36563e','#64874b','#98b763','#d3dd93')
BRASS = ('#785632','#bb8a48','#e9c179','#fff2ba')
STONE = ('#526b68','#81988a','#b3bca1','#e1dfbf')
YELLOW = ('#a36c21','#e5aa2c','#ffdb58','#fff4a2')


def strand(c, pts, width, pal=MID):
    # Flat colored strands. A gentle centered highlight, no hard brown
    # outline, projected sidewall, or offset gloss beyond the silhouette.
    path=curve(pts)
    c.line(path,pal[1],width+.35)
    c.line(path,pal[2],max(.6,width*.78))
    if width>=2.4:
        c.line(path,pal[3],max(.45,width*.20))


def rib(c, x, y, r=5, pal=BRASS):
    c.oval((x,y),r,r*.72,pal[1],pal[0],1)
    c.oval((x-.4,y-.8),r*.65,r*.42,pal[2],None)
    c.line(arc(x,y,r-1,r*.62,pi,2*pi,15),pal[3],.8)


def leaf(c,x,y,dx,dy,pal=LEAF):
    # Almond-shaped blade with a central vein and curved silhouette.
    end=(x+dx,y+dy); nx=-dy*.22;ny=dx*.22
    c.poly(curve([(x,y),(x+dx*.52+nx,y+dy*.52+ny),end,
                  (x+dx*.45-nx,y+dy*.45-ny)],closed=True),pal[2],pal[0],.8)
    c.line([(x,y),end],pal[3],.7)


def bloom(c,x,y,r=6):
    for k in range(5):
        t=k*2*pi/5-pi/2
        a,b=x+r*.7*cos(t),y+r*.7*sin(t)
        c.oval((a,b),r*.66,r*.51,YELLOW[2],YELLOW[0],.65,angle=t*180/pi)
        c.disk((a-r*.18,b-r*.2),r*.19,YELLOW[3],None)
    c.disk((x,y),r*.4,YELLOW[1],YELLOW[0],.6)


def bubble(c,x,y,r,pal='mint'):
    col=(126,209,194,44) if pal=='mint' else (231,175,213,42)
    c.disk((x,y),r,col,(189,236,218,178),.85)
    c.line(arc(x,y,r*.83,r*.83,pi*.97,pi*1.5,18),(255,255,235,220),max(.65,r*.12))
    c.disk((x-r*.37,y-r*.46),max(.55,r*.16),(247,255,236,225),None)
    c.line(arc(x,y,r*.84,r*.84,0,pi*.43,12),(101,170,160,100),.8)


def ceiling(c,layer):
    # Common ceiling line at y=18. A sparse rear veil fills the upper space;
    # front curtains frame the doorway rather than covering its center.
    rng=Random(111+layer)
    if layer==0:
        for j in range(27):
            x=20+j*10.4; length=rng.uniform(50,137)
            bend=rng.uniform(-12,12)
            strand(c,[(x,19),(x+bend*.4,48),(x+bend,19+length*.75),(x+bend*.7,19+length)],rng.uniform(2.3,4.5),FAR)
        for j in range(3):
            x=30+j*107
            for k in range(4):strand(c,[(x,19+k),(x+29,58+k*6),(x+65,21+k)],2.8,FAR)
    elif layer==1:
        for j in range(3):
            x=34+j*106
            for k in range(6):strand(c,[(x+k*1.8,18),(x+30,62+k*5),(x+66-k*1.5,18)],3.8,MID)
        for x in (34,100,140,206,246,300):
            for k in range(3):
                xx=min(303,x+k*3-3)
                strand(c,[(xx,18),(xx-7,57),(xx+3,97+rng.uniform(-15,20))],3.6,MID)
            rib(c,x,20,5)
    else:
        for x0 in (18,250):
            for j in range(8):
                x=x0+j*6.3; length=rng.uniform(104,188); bend=rng.uniform(-12,12)
                strand(c,[(x,16),(x+bend*.2,58),(x+bend,103),(x+bend*.7,16+length)],rng.uniform(5,7),NEAR)
        for s in (-1,1):
            x=160+s*114
            for j in range(3):strand(c,[(x+s*35,20),(x+s*4,40+j*8),(x-s*26,19)],5.1,NEAR)


def web(c,layer):
    rng=Random(48+layer)
    # Arch-sized mesh of crossing noodles. Deliberately keep windows open.
    n=(13,9,6)[layer]; pal=(FAR,MID,NEAR)[layer]
    for j in range(n):
        x=16+j*288/max(1,n-1)
        if layer==2 and 70<x<250:continue
        end=16+(n-1-j)*288/max(1,n-1)
        if layer==2:end=x+rng.uniform(-12,12)
        strand(c,[(x,12),(x+(end-x)*.22,55),(x+(end-x)*.8,116),(end,218-rng.uniform(0,20))],(3.1,4.5,7)[layer],pal)
    for k in range((5,4,2)[layer]):
        y=26+k*(32 if layer!=2 else 55)
        if layer!=2:
            strand(c,[(15,y),(75,y+13),(160,y-8),(245,y+14),(304,y)],(3,4.5)[layer],pal)
        else:
            for x in (18,260):strand(c,[(x,y),(x+16,y+15),(x+36,y+11)],7,pal)


def arch_card(c,layer):
    # Same opening across all pieces; near pillars occupy just its edges.
    if layer==0:
        for j in range(4):
            path=arc(160,215,111+j*6,151+j*5,pi,2*pi,60)
            strand(c,path,7,FAR)
        for x in (43,277):
            c.poly([(x-18,228),(x+18,228),(x+16,191),(x-16,191)],STONE[1],STONE[0],1.2)
    elif layer==1:
        for j in range(5):
            strand(c,arc(160,219,91+j*5,139+j*5,pi,2*pi,60),5.2,MID)
        for x in (60,260):
            c.box((x,219),16,8,STONE[2],STONE[0],1.1,r=2)
            for h in (181,195,207):rib(c,x,h,8)
        rib(c,160,54,9)
    else:
        for x,s in ((29,1),(291,-1)):
            for i in range(4):
                xx=x+i*s*5
                strand(c,[(xx,227),(xx+s*3,160),(xx+s*8,112),(xx+s*22,70)],6.8,NEAR)
            for y in (80,115,166,213):rib(c,x+s*9,y,6)


def bridge(c,layer):
    # Footprints share the same endpoints and deck height in the frame.
    # Rear rails belong behind the actor; front rails are separate occluders.
    xs=[26,70,116,160,204,250,294]
    def y(x):return 103+15*(1-((x-160)/134)**2)
    if layer==1:
        for j in range(7):
            strand(c,[(x,y(x)+j*2.8) for x in xs],4.1,MID if j<4 else TOAST)
        for x in (33,95,160,225,287):
            c.poly([(x-3,y(x)-3),(x+4,y(x)-3),(x+4,y(x)+20),(x-3,y(x)+21)],BRASS[1],BRASS[0],.9)
            c.line([(x-1,y(x)),(x-1,y(x)+19)],BRASS[3],1)
    else:
        delta=-9 if layer==0 else 10; pal=MID if layer==0 else NEAR
        for x in (26,70,116,160,204,250,294):
            strand(c,[(x,y(x)+delta),(x,y(x)+delta-31)],5,pal)
            rib(c,x,y(x)+delta-31,3.2)
        for off in (13,30):strand(c,[(x,y(x)+delta-off) for x in xs],4.3,pal)
        for x in (26,294):rib(c,x,y(x)+delta+2,5)


def roots(c,layer):
    rng=Random(64+layer); pal=(FAR,ROOT,NEAR)[layer]
    for k in range((18,13,7)[layer]):
        x=rng.uniform(22,296)
        if layer==2 and 78<x<245:continue
        height=rng.uniform(28,108 if layer==2 else 83)
        end=max(15,min(304,x+rng.uniform(-52,52)))
        strand(c,[(x,151),(x+rng.uniform(-8,8),129),(end,151-height*.55),(end+rng.uniform(-8,8),151-height)],rng.uniform(3.0,7.2),pal)
        if k%3==0:
            xx=(x+end)/2; yy=151-height*.35
            leaf(c,xx,yy,rng.uniform(-19,19),-12)
    if layer!=0:
        for j in range(4):strand(c,[(18,148-j*3),(93,132-j*2),(203,146-j*3),(300,138-j*3)],4.5,pal)


def reeds(c,layer):
    rng=Random(92+layer); pal=(FAR,MID,NEAR)[layer]
    for j in range((29,21,16)[layer]):
        x=18+j*284/max(1,(29,21,16)[layer]-1)
        if layer==2 and 88<x<234:continue
        h=rng.uniform(30,110 if layer==2 else 75)
        dx=rng.uniform(-11,11)
        strand(c,[(x,153),(x+dx*.2,153-h*.43),(x+dx,153-h*.83),(x+dx+5,153-h)],rng.uniform(2,5.8),pal)
        if j%3==0:leaf(c,x+dx*.2,153-h*.4,11*(-1)**j,-12)


def flowers(c,layer):
    rng=Random(120+layer)
    for i in range((17,12,9)[layer]):
        x=27+i*266/max(1,(17,12,9)[layer]-1)
        if layer==2 and 84<x<236:continue
        h=rng.uniform(20,59 if layer==2 else 42)
        dx=rng.uniform(-8,8);r=rng.uniform(4,7) if layer<2 else rng.uniform(7,10)
        strand(c,[(x,151),(x+dx*.4,151-h*.5),(x+dx,151-h)],2.4 if layer<2 else 3.5,LEAF)
        for s in (-1,1):leaf(c,x+dx*.4,151-h*.48,s*(10+r*.5),-8)
        bloom(c,x+dx,151-h,r)
        if layer==2 and i%2==0:
            a,b=x+dx,151-h
            c.box((a,b),4.4,3.2,'#fce6a0','#c89b4e',.6,r=.7)
            c.line([(a-3,b-1.9),(a+3,b-1.9)],'#fff3be',.65)


def foam(c,layer):
    rng=Random(211+layer)
    if layer==0:
        for j in range(19):
            x=20+j*15.5; y=49+sin(j*.68)*13+rng.uniform(-7,7)
            bubble(c,x,y,rng.uniform(3,7),'mint')
    elif layer==1:
        for j in range(23):
            x=17+j*13; y=101+rng.uniform(-9,8)
            bubble(c,x,y,rng.uniform(3,8))
        for j in range(4):
            x=35+j*76
            c.line(arc(x,112,21,5,0,2*pi,28),(215,249,219,140),1.2)
    else:
        for j in range(27):
            x=18+j*10.8; y=131+rng.uniform(-6,5)
            if 112<x<209 and j%2:continue
            r=rng.uniform(4.5,9)
            c.disk((x,y),r,(164,223,193,153),(231,253,220,210),.9)
            c.line(arc(x,y,r*.75,r*.75,pi,1.55*pi,12),FOAM,1.1)


def swag(c,layer):
    rng=Random(323+layer); pal=(FAR,MID,NEAR)[layer]
    for j in range((10,7,4)[layer]):
        y=19+j*3.8; shift=(j-3)*1.4
        for a,b in ((18,160),(160,302)):
            strand(c,[(a+shift,y),(a+(b-a)*.30,y+38+j*3),(a+(b-a)*.7,y+42+j*3),(b-shift,y)],(2.7,4,6)[layer],pal)
    if layer==2:
        for x in (24,160,296):rib(c,x,28,8)
    elif layer==1:
        for x in (42,81,241,278):
            for j in range(3):strand(c,[(x+j*3,83),(x+j*3+3,112),(x+j*3-3,135+rng.uniform(-8,8))],3.7,MID)


def loose(c,kind):
    # Small standalone strands for connecting distant layers; no baked supports.
    if kind=='swoop':
        for i in range(5):strand(c,[(17,18+i*4),(47,44+i*4),(102,52+i*4),(145,18+i*4)],4.2,MID)
    elif kind=='coil':
        for i in range(4):
            pts=[(81+(48-i*7)*cos(t*2*pi/80),(47+(27-i*3)*sin(t*2*pi/80))) for t in range(81)]
            strand(c,pts,4.8,MID)
        strand(c,[(105,62),(127,73),(145,73)],4.6,MID)
    elif kind=='tassel':
        for i in range(7):strand(c,[(65+i*5,14),(64+i*6,38),(64+i*6+3,80-i%3*7)],4.5,MID)
        for i in range(3):rib(c,80,19+i*4,12)
    else:
        for i in range(3):strand(c,[(17,22+i*5),(47,40+i*5),(87,28+i*5),(125,57+i*5),(144,49+i*5)],5,NEAR)


@dataclass(frozen=True)
class Family:
    name:str
    size:tuple[int,int]
    draw:object
    material:str
    roles:tuple[str,...]=('backdrop','middle','foreground')


FAMILIES=(
    Family('ceiling_curtain',(320,240),ceiling,'food'),
    Family('noodle_web',(320,240),web,'food'),
    Family('pasta_vault',(320,240),arch_card,'food'),
    Family('bridge',(320,154),bridge,'food',('middle','middle','foreground')),
    Family('root_bank',(320,164),roots,'food'),
    Family('spaghetti_reeds',(320,164),reeds,'food'),
    Family('buttercup_bank',(320,164),flowers,'food'),
    Family('soda_mist',(320,154),foam,'food'),
    Family('noodle_swag',(320,154),swag,'food'),
)


@lru_cache(maxsize=64)
def frame(size,draw):
    # Keep the original coordinate origin for every layer of an assembly.
    c=Canvas(size,super_scale=3)
    draw(c)
    im=c.finish(); bounds=im.getbbox()
    if not bounds or min(bounds[:2])<=0 or bounds[2]>=size[0] or bounds[3]>=size[1]:
        raise ValueError(f'empty or clipped scenery layer {draw}: {bounds}')
    return im


ART={}; ROLES={}; STACKS={}
for fam in FAMILIES:
    names=[]
    for idx,(part,role) in enumerate(zip(('rear','middle','front'),fam.roles)):
        name=f'noodle_layer_{fam.name}_{part}'
        fn=partial(fam.draw,layer=idx)
        ART[name]=PropArt(fam.size,lambda s=fam.size,f=fn:(frame(s,f),),fam.material)
        ROLES[name]=role; names.append(name)
    STACKS[fam.name]=tuple(names)
for kind in ('swoop','coil','tassel','wavy_strand'):
    name=f'noodle_layer_loose_{kind}';fn=partial(loose,kind=kind)
    ART[name]=PropArt((164,96),lambda f=fn:(frame((164,96),f),),'food')
    ROLES[name]='middle'
# Flat elevation revisions preserve the existing target IDs and logical frames.
from ._noodle_flat_art import revise as _revise_flat
_revise_flat(ART)
TARGETS=targets(ART)
