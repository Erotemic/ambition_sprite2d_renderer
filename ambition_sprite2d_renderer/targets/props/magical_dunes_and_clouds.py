"""Independent Stardune and Starlight Heights XY elevations.

The dunes are warm, rose-gold sand; the cloud country shares Starlight's
lavender and pearl palette. All terrain faces are frontal, not floor tops.
The far castle is a skyline silhouette, with no false enterable doors.
"""
from functools import partial
from math import pi, sin, cos
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import curve, tint
from .magical_landscape_layers import star


def dune(c, variant):
    w,h=c.size; b=h-10
    profiles=(
        [(0,.91),(.11,.66),(.25,.42),(.39,.27),(.48,.19),(.58,.32),(.74,.62),(.89,.77),(1,.91)],
        [(0,.91),(.17,.78),(.31,.47),(.43,.53),(.54,.34),(.71,.13),(.80,.25),(.91,.62),(1,.91)],
        [(0,.91),(.14,.44),(.27,.15),(.39,.25),(.55,.61),(.67,.70),(.81,.51),(.93,.71),(1,.91)],
    )
    colors=(('#c694b7','#e9b1c0','#f7d4c6','#ae83ad'),('#d6a6b8','#efc3b7','#ffe2c3','#ba8ca7'),('#b9a0c8','#d3b0cd','#edd2df','#a68dbb'))[variant]
    crest=curve([(12+x*(w-24),12+y*(h-38)) for x,y in profiles[variant]])
    crest=[(min(w-12,max(12,x)),min(h-25,max(12,y))) for x,y in crest]
    shape=crest+[(w-12,b),(12,b)]
    c.poly(shape,colors[1],None)
    for f,col in ((.08,colors[2]),(.22,colors[1]),(.52,colors[0]),(.84,colors[3])):
        q=[(x,y+(b-y)*(f+.025*sin(x*.012+variant))) for x,y in crest]
        c.poly(q+[(w-12,b),(12,b)],col,None)
    c.line(crest,colors[2],2.4)
    rng=Random(872+variant)
    for _ in range(48):
        x=rng.uniform(32,w-40); _,y=min(crest,key=lambda q:abs(q[0]-x)); y+=rng.uniform(.28,.82)*(b-y)
        n=rng.uniform(12,60); c.line([(x-n*.3,y+2),(x,y),(x+n*.55,y-1)],tint(colors[0],colors[2],.6),.85)


def castle(c):
    w,h=c.size; f=h-12
    dark='#665075'; mid='#80658c'; light='#af91b2'
    def tower(x,bw,base,top,spire):
        c.poly([(x,base),(x,top+38),(x+8,top+28),(x+bw-8,top+28),(x+bw,top+38),(x+bw,base)],mid,dark,2)
        c.poly([(x-9,top+37),(x+bw*.5-7,top+spire),(x+bw*.5,top),(x+bw*.5+8,top+spire),(x+bw+9,top+37)],dark,None)
        c.line([(x+4,top+44),(x+4,base)],light,2)
        for yy in range(int(top+63),int(base-19),37):
            c.poly([(x+bw*.45,yy+16),(x+bw*.45,yy+6),(x+bw*.5,yy),(x+bw*.55,yy+6),(x+bw*.55,yy+16)],dark,None)
    c.poly([(40,f),(40,180),(108,180),(108,150),(170,150),(170,180),(225,180),(225,131),(290,131),(290,180),(380,180),(380,142),(438,142),(438,180),(510,180),(510,f)],mid,dark,2)
    tower(73,75,f,118,22);tower(208,91,f,65,24);tower(335,92,f,20,23);tower(461,61,f,126,21)
    c.line([(40,f-15),(510,f-15)],dark,3)
    # A broken roof and black star flag suggest the castle's occupation.
    c.line([(381,22),(381,11)],dark,2)
    c.poly([(383,13),(425,17),(412,31),(383,25)],dark,None)
    star(c,403,22,5,light)


def scrub(c, variant):
    w,h=c.size; rng=Random(81+variant); floor=h-9
    for i in range(12):
        x=30+i*(w-60)/11+rng.uniform(-6,6); height=rng.uniform(13,42)
        color=('#849a9d','#a7b59d','#c3ab92')[i%3]
        for j in range(4):
            dx=rng.uniform(-17,17); dy=height*rng.uniform(.5,1)
            c.poly([(x-2,floor),(x+2,floor),(x+dx+3,floor-dy*.64),(x+dx,floor-dy),(x+dx-4,floor-dy*.52)],color,None)
        if i%3==variant:
            c.line([(x,floor),(x+4,floor-height-7)],'#a3888e',1.5)
            star(c,x+4,floor-height-8,4.4,'#f4d18c')
    for x,y,r in [(32,floor-5,5),(125,floor-5,8),(228,floor-6,6),(w-30,floor-5,7)]:
        c.oval((x,y),r,r*.52,'#c5a3ad',None)


def desert_trees(c, variant):
    w,h=c.size; rng=Random(94+variant); f=h-10
    for x,hh,lean in [(w*.22,h*.65,-17),(w*.53,h*.82,20),(w*.82,h*.52,-14)]:
        top=f-hh; tx=x+lean
        bark='#a38a9d'; leaf='#91b4ab'; shade='#789aa1'; hi='#bfd1ad'
        trunk=curve([(x,f),(x+lean*.12,f-hh*.35),(tx-lean*.2,f-hh*.7),(tx,top)])
        c.line(trunk,bark,hh*.055); c.line([(a-2,b) for a,b in trunk], '#c8a8ac',1.8)
        for j in range(6):
            ang=-pi+(j+.35)*pi/5.5; length=hh*rng.uniform(.29,.43); ex=tx+cos(ang)*length; ey=top+sin(ang)*length*.52+12
            if j in (0,5):ey+=hh*.13
            mid=(tx+(ex-tx)*.62,top-10)
            p=curve([(tx,top),mid,(ex,ey)])
            q=curve([(ex,ey),(tx+(ex-tx)*.53,top+length*.12),(tx,top+6)])
            c.poly(p+q,leaf,shade,1.1);c.line(p,hi,1.3)
        for j in (-1,1):star(c,tx+j*13,top+12,6,'#edcc8e')


def cloud_mass(c,variant):
    w,h=c.size; rng=Random(500+variant)
    # Layered lobes make a vertical cloud face with no ground plane.
    specs=[(.10,.56,.08,.15),(.20,.48,.13,.24),(.35,.35,.16,.27),(.52,.44,.15,.26),(.64,.27,.13,.22),(.80,.45,.14,.24),(.91,.60,.075,.14)]
    if variant: specs=[(.08,.57,.065,.12),(.19,.37,.115,.21),(.34,.49,.16,.25),(.50,.25,.15,.22),(.65,.45,.16,.26),(.80,.34,.12,.20),(.92,.58,.065,.13)]
    for x,y,rx,ry in specs:
        c.oval((x*w,(y+.075)*h),rx*w,ry*h,'#b7acd8',None)
    for x,y,rx,ry in specs:
        c.oval((x*w,y*h),rx*w,ry*h,'#e2d8ee',None)
    for x,y,rx,ry in specs:
        c.oval((x*w,(y-.055)*h),rx*w*.90,ry*h*.74,'#f8edf6',None)
    for _ in range(9):
        x=rng.uniform(.13,.87)*w;y=rng.uniform(.48,.66)*h
        c.line([(x-11,y),(x,y-2),(x+11,y)],'#efe2f3',1.5)


def cloud_deck(size):
    """Full-bleed repeating vertical deck face; the walk line is y=0."""
    c=Canvas(size);w,h=size
    c.poly([(0,0),(w,0),(w,h),(0,h)],'#c6b5e0',None)
    # Continuous horizontal bands make clipped repeats and holes exact.
    for y,col in ((0,'#f8edf8'),(9,'#ecdbf3'),(31,'#dac8ee'),(82,'#c7b6e3'),(149,'#b5a3d2')):
        c.poly([(0,y),(w,y),(w,h),(0,h)],col,None)
    for x in range(-64,w+64,64):
        c.oval((x,61),38,37,'#dac8ee',None)
        c.oval((x,45),33,23,'#ecdbf3',None)
        c.oval((x+31,139),38,36,'#c7b6e3',None)
    c.line([(0,3),(w,3)],'#fff8fc',2)
    return (c.finish(),)


def cloud_step(c):
    w,h=c.size; left=8; right=w-8; top=8
    # A straight top matches the collision platform; the vapor hangs below it.
    c.poly([(left,top),(right,top),(right,top+17),(left,top+17)],'#f8edf8',None)
    for x in (w*.17,w*.35,w*.57,w*.80):
        c.oval((x,top+25),w*.15,19,'#b8a7d8',None)
        c.oval((x,top+20),w*.14,15,'#e1cfee',None)
    c.poly([(left,top),(right,top),(right-5,top+9),(left+5,top+9)],'#fff4fa',None)


def constellation(c,variant):
    w,h=c.size
    pts=[(.12,.62),(.27,.35),(.39,.46),(.58,.18),(.72,.37),(.86,.24)] if variant==0 else [(.15,.20),(.30,.44),(.48,.31),(.61,.65),(.79,.52),(.89,.70)]
    pts=[(x*w,y*h) for x,y in pts]
    for a,b in zip(pts,pts[1:]):c.line([a,b],'#d8cdec',1.3)
    for i,(x,y) in enumerate(pts):star(c,x,y,5+(i%3)*2,'#fff0cf')


def sand_face(size):
    c=Canvas(size); w,h=size
    c.poly([(0,0),(w,0),(w,h),(0,h)],'#bd94a9',None)
    for y,col in ((0,'#f6d8bf'),(9,'#eac0b3'),(25,'#d9a8a9'),(80,'#d0a0a9'),(140,'#b990a9'),(240,'#a985a4')):
        pts=[(x,y+3*sin(2*pi*x/w)+2*sin(4*pi*x/w)) for x in range(0,w+1,8)]
        c.poly(pts+[(w,h),(0,h)],col,None)
    c.line([(0,1),(w,1)],'#ffe8cd',2)
    rng=Random(902)
    for _ in range(90):
        x=rng.uniform(10,w-10);y=rng.uniform(25,h-8); c.line([(x,y),(x+4,y-1)],'#ddbbc0',.8)
    return (c.finish(),)


GROUPS=(
    *((f'dune_{i}',(1100,380),partial(dune,variant=i),'soil','backdrop') for i in range(3)),
    ('castle_horizon',(560,300),castle,'stone','backdrop'),
    *((f'dry_verge_{i}',(300,76),partial(scrub,variant=i),'plant','foreground') for i in range(2)),
    *((f'desert_trees_{i}',(430,260),partial(desert_trees,variant=i),'wood','backdrop') for i in range(2)),
    *((f'cloud_mass_{i}',(850,290),partial(cloud_mass,variant=i),'air','backdrop') for i in range(2)),
    *((f'constellation_{i}',(780,280),partial(constellation,variant=i),'air','backdrop') for i in range(2)),
    ('cloud_step',(272,70),cloud_step,'air','terrain'),
)
ART={'magical_highland_'+n:flat_art(size,fn,material) for n,size,fn,material,role in GROUPS}
ROLES={'magical_highland_'+n:role for n,size,fn,material,role in GROUPS}
for name,size,fn,material in [('cloud_deck',(512,320),cloud_deck,'air'),('sand_face',(512,320),sand_face,'soil')]:
    ART['magical_highland_'+name]=PropArt(size,partial(fn,size),material)
    ROLES['magical_highland_'+name]='terrain'
TARGETS=targets(ART)
