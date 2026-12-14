"""Independent frontal desert landscape cards for the Western moon.

The cards supply silhouettes and illustrated material, not projected floors,
side faces or baked parallax. Place them in world depth with the scene composer.
"""
from functools import partial
from math import sin, cos, pi, sqrt
from random import Random

import numpy as np
from PIL import Image
from .math_town_interiors import LETTERS

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, tint


def planet(c):
    w,h=c.size; x,y=w*.5,h*.49; r=h*.39
    # Ring segments are part of the distant astronomical illustration, not
    # a projected ground plane. Paint the back half, disc, then front half.
    def ellipse(rad, a):
        u=rad*cos(a); v=.25*rad*sin(a)
        return x+u*.98+v*.20, y-u*.20+v*.98
    for k in range(15):
        rad=r*(1.19+.049*k); col=('#e5d5bd','#c6b3a5','#e6c7ac','#b5a19d')[k%4]
        if k in (5,6,11): continue
        c.line([ellipse(rad, pi+i*pi/100) for i in range(101)],col, r*.023)
    outline=[(x+r*cos(i*pi/90),y+r*sin(i*pi/90)) for i in range(180)]
    d=Canvas(c.size,super_scale=c.s); d.poly(outline,'#dcb58e',None)
    pal=['#e9d5b6','#d5aa87','#ba8c79','#e9cbb2','#c69783','#e3c4a1','#ad8581','#d8af95']
    for j in range(18):
        yy=y-r+j*2*r/18
        pts=[(x-r+i*2*r/80, yy+7*sin(i*.09+j*.62)+.12*(x-r+i*2*r/80-x)) for i in range(81)]
        d.poly(pts+[(a,b+r*.128) for a,b in reversed(pts)],pal[j%len(pal)],None)
        d.line(pts,'#eddbc1',1.4)
    # A quiet limb shade and light storm eddies, clipped to the disc.
    d.oval((x-r*.23,y+r*.26),r*.15,r*.039,'#ab8277',None,angle=-8)
    d.oval((x-r*.25,y+r*.25),r*.095,r*.019,'#e1b5a0',None,angle=-8)
    rgba=np.asarray(d.image).copy()
    xx=(np.arange(rgba.shape[1],dtype=float)/c.s-x)/r
    shade=np.clip((xx+.20)/1.20,0,1)**1.8*.36
    dark=np.array([108,104,124])
    rgba[:,:,:3]=np.rint(rgba[:,:,:3]*(1-shade[None,:,None])+dark*shade[None,:,None]).astype(np.uint8)
    d.image=Image.fromarray(rgba)
    clipped(c,d,contour_mask(c,outline))
    for k in range(15):
        if k in (5,6,11): continue
        rad=r*(1.19+.049*k); col=('#e5d5bd','#c6b3a5','#e6c7ac','#b5a19d')[k%4]
        c.line([ellipse(rad,i*pi/100) for i in range(101)],col,r*.023)


PROFILES={
 'table': [(0,.95),(.08,.81),(.18,.62),(.23,.25),(.28,.19),(.37,.20),(.43,.17),(.53,.18),(.61,.15),(.69,.18),(.72,.35),(.77,.61),(.86,.77),(1,.95)],
 'buttes': [(0,.95),(.12,.80),(.18,.55),(.22,.24),(.27,.21),(.31,.32),(.36,.68),(.43,.80),(.49,.75),(.55,.39),(.59,.12),(.64,.10),(.68,.16),(.71,.46),(.79,.73),(.91,.85),(1,.95)],
 'cliffs': [(0,.79),(.10,.64),(.13,.29),(.22,.26),(.34,.29),(.38,.37),(.51,.42),(.57,.65),(.68,.78),(.75,.57),(.81,.51),(.89,.66),(1,.89)],
 'ridge': [(0,.95),(.1,.74),(.24,.68),(.35,.52),(.44,.57),(.52,.45),(.64,.49),(.73,.62),(.86,.66),(1,.95)],
}


def mesa(c,kind):
    w,h=c.size; rng=Random(732+list(PROFILES).index(kind)); x0,y0=12,12; bw,bh=w-24,h-24
    pts=[]
    knots=[(x0+x*bw,y0+y*bh) for x,y in PROFILES[kind]]
    for (a,b),(u,v) in zip(knots,knots[1:]):
        pts.append((a,b))
        for f in (.25,.55,.82): pts.append((a+(u-a)*f,b+(v-b)*f+rng.uniform(-2.5,2.5)))
    pts.append(knots[-1]); shape=pts+[(w-12,h-9),(12,h-9)]
    base='#bd8464' if kind!='ridge' else '#b29379'; c.poly(shape,base,None)
    d=Canvas(c.size,super_scale=c.s)
    # Strata run horizontally across the rock, but split at erosion joints.
    for j in range(17):
        y=20+j*(h-28)/17; thick=rng.uniform(2,12)
        line=[(8+i*(w-16)/30,y+3*sin(i*.32+j*.7)+2*sin(i*.88)) for i in range(31)]
        col=rng.choice(('#dba77e','#a76b55','#9d6253','#d09a72','#b78064'))
        d.poly(line+[(x,y+thick) for x,y in reversed(line)],col,None)
    for i,(x,y) in enumerate(knots[1:-1]):
        if y>h*.76:continue
        toe=x+rng.uniform(-.09,.11)*w
        col='#93624e' if i%2 else '#d8a27a'
        d.poly([(x,y),(x+10,y+3),(x+15,y+(h-y)*.43),(toe+26,h-8),(toe,h-8),(x-3,y+(h-y)*.55)],col,None)
        d.line([(x,y+8),(x+2,y+(h-y)*.54),(toe,h-8)],'#9c6753',1.8)
    for _ in range(int(w*.65)):
        x=rng.uniform(15,w-15); y=rng.uniform(15,h-15); length=rng.uniform(2,15)
        d.line([(x,y),(x+length,y+rng.uniform(-1,1))],rng.choice(('#ca9875','#a87059','#b98262')),rng.uniform(.6,1.5))
    clipped(c,d,contour_mask(c,shape)); c.line(pts,'#d6a17b',1.8)


def ground(c):
    w,h=c.size; rng=Random(294); top=12
    shape=[(9,top),(w-9,top),(w-9,h-9),(9,h-9)]
    c.poly(shape,'#936349',None); d=Canvas(c.size,super_scale=c.s)
    for j in range(13):
        y=14+j*(h-24)/13; pts=[(9+i*(w-18)/30,y+4*sin(i*.32+j*.6)+2*sin(i*1.2)) for i in range(31)]
        d.poly(pts+[(x,y+rng.uniform(3,9)) for x,y in reversed(pts)],rng.choice(('#a57351','#845a44','#996b4c','#a77855')),None)
    for _ in range(560):
        x=rng.uniform(14,w-14);y=rng.uniform(17,h-15);r=rng.uniform(1,5)
        d.poly([(x-r,y),(x,y-r*.5),(x+r,y-1),(x+r*.5,y+r*.6)],rng.choice(('#80553e','#a57653','#ac7d59')),None)
    clipped(c,d,contour_mask(c,shape));c.line([(10,top+1),(w-10,top+1)],'#d5aa77',2)


def verge(c):
    """Low dusty foreground bank with a broken, wind-eroded crest."""
    w,h=c.size; rng=Random(418); crest=[]
    for i in range(49):
        t=i/48; x=12+t*(w-24)
        y=18+(h-34)*abs(2*t-1)**3+6*sin(t*21)+rng.uniform(-2,2)
        crest.append((x,y))
    shape=crest+[(w-12,h-9),(12,h-9)]
    c.poly(shape,'#805b43',None)
    d=Canvas(c.size,super_scale=c.s)
    for j in range(6):
        yy=25+j*22
        line=[(x,yy+(y-18)*.5+3*sin(i*.4+j)) for i,(x,y) in enumerate(crest)]
        d.poly(line+[(x,y+5) for x,y in reversed(line)],rng.choice(('#936b4a','#79513d','#8d6146')),None)
    for _ in range(145):
        x=rng.uniform(17,w-17); y=rng.uniform(18,h-12);r=rng.uniform(1.2,4.5)
        d.poly([(x-r,y),(x,y-r*.5),(x+r,y),(x+r*.35,y+r*.6)],rng.choice(('#aa805b','#694d3d','#926b51')),None)
    clipped(c,d,contour_mask(c,shape)); c.line(crest,'#ab7d56',1.7)


def scrub(c,kind):
    w,h=c.size; rng=Random(90 if kind=='sage' else 91); base=h-13
    if kind=='yucca':
        x=w*.5
        c.line([(x,base),(x-3,base-h*.58)],'#695b45',6)
        for i in range(29):
            angle=rng.uniform(-1.33,1.33); length=rng.uniform(h*.22,h*.49); start=(x+rng.uniform(-5,5),base-h*.49)
            end=(max(12,min(w-12,start[0]+sin(angle)*length)),max(12,start[1]-cos(angle)*length))
            c.poly([start,(start[0]+sin(angle)*length*.48-3,start[1]-cos(angle)*length*.53),end,(start[0]+sin(angle)*length*.53+3,start[1]-cos(angle)*length*.53)],rng.choice(('#657459','#82906a','#a1a17b','#4e6653')),None)
    else:
        for i in range(21):
            x=rng.uniform(w*.18,w*.82); length=rng.uniform(h*.18,h*.69); dx=(x-w*.5)*.52; y=base-length
            c.line([(w*.5,base),(x,y+7)],'#71684f',1.7)
            for j in range(3):
                xx=x+dx*j*.13;yy=y+j*6;rx=rng.uniform(5,13);ry=rng.uniform(4,8)
                c.oval((xx,yy),rx,ry,rng.choice(('#79866b','#697d67','#9a9c77','#5f735e')),None,angle=rng.uniform(-30,30))


def pole(c):
    w,h=c.size; x=w*.5; bottom=h-12
    c.poly([(x-8,bottom),(x-5,19),(x+5,19),(x+9,bottom)],'#73523e','#493b35',1.5)
    c.line([(x-2,24),(x-4,bottom-2)],'#bd8a60',2)
    for y in (43,75):
        c.box((x,y),w*.37,4,'#805f46','#493b35',1.6,r=1)
        for dx in (-w*.30,-w*.16,w*.16,w*.30):
            c.line([(x+dx,y-8),(x+dx,y)],'#483f37',3)
            c.oval((x+dx,y-8),4,5,'#69938a','#3a4d4b',1.1)
    c.line([(x-4,78),(x-20,49)],'#513e35',2)
    c.line([(x+4,78),(x+20,49)],'#513e35',2)


def sign(c, text):
    w,h=c.size; unit=min(3.3,(w-24)/(5.4*len(text)))
    left=(w-unit*(5.4*len(text)-1.4))/2; top=(h-6*unit)/2
    for i,ch in enumerate(text):
        for path in LETTERS.get(ch,[]):
            pts=[(left+(5.4*i+a)*unit,top+b*unit) for a,b in path]
            c.line([(x+.8,y+1) for x,y in pts],'#39362e',2.1)
            c.line(pts,'#e9d5ae',1.65)


def wire(c):
    w,h=c.size
    for off in (0,8):
        pts=[(10+i*(w-20)/60,14+off+(h-42)*sin(pi*i/60)) for i in range(61)]
        c.line(pts,'#5f5550',1.5)


GROUPS=(('gas_giant',(1000,640),planet,'air','backdrop'),
        *((kind,(850,350),partial(mesa,kind=kind),'stone','backdrop') for kind in PROFILES),
        ('street_cut',(1600,270),ground,'soil','terrain'),
        ('dry_verge',(680,360),verge,'soil','foreground'),
        ('sage',(160,95),partial(scrub,kind='sage'),'plant','foreground'),
        ('yucca',(140,180),partial(scrub,kind='yucca'),'plant','foreground'),
        ('telegraph_pole',(104,360),pole,'wood','backdrop'),
        ('telegraph_wire',(540,78),wire,'metal','backdrop'),
        ('inn_lettering',(260,36),partial(sign,text='THE LIE-DOWN INN'),'wood','middle'),
        ('mercantile_lettering',(260,36),partial(sign,text='HALFWAY MERCANTILE'),'wood','middle'),
        ('telegraph_lettering',(180,36),partial(sign,text='TELEGRAPH'),'wood','middle'),
        ('trestle_lettering',(400,36),partial(sign,text='SPROCKET ROW - OVER THE TRESTLE'),'wood','middle'),
        ('dry_dock_lettering',(365,36),partial(sign,text='DRY DOCK - BY RAIL'),'wood','middle'))
ART={'frontier_layer_'+name:flat_art(size,paint,material) for name,size,paint,material,role in GROUPS}
ROLES={'frontier_layer_'+name:role for name,size,paint,material,role in GROUPS}
TARGETS=targets(ART)
