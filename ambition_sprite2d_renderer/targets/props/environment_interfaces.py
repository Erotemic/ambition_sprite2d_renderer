"""Reusable frontal environmental interfaces, not baked room compositions.

Each atom has transparent margins, a stable logical frame, and independent
world placement. The palette variants share the same construction vocabulary.
No collision or runtime behavior is implied by these elevations.
"""
from functools import partial
from random import Random
from math import sin, pi
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve

# silhouette, body, secondary strata, outline, accent
PALETTES = {
    'void': ('#080808','#181818','#343434','#acacac','#e7e7e7'),
    'castle': ('#211827','#423048','#634864','#b492ac','#d5ba85'),
    'cave': ('#29203e','#514166','#78648e','#bba2cf','#f1d99a'),
    'sand': ('#8e4f74','#bb768e','#e1a18d','#f1c29e','#ffe0ac'),
    'garden': ('#365c64','#517f7b','#83ac91','#c3d4a1','#f5d2b2'),
    'marsh': ('#304f53','#4e7771','#719c82','#b9cb9e','#f5d3ce'),
}

def profile(w, y, amp, rng, n=13):
    return [(12+i*(w-24)/(n-1),y+rng.uniform(-amp,amp)+amp*.22*sin(i*1.4)) for i in range(n)]

def bank(c, theme, variant):
    w,h=c.size; ink,body,mid,edge,accent=PALETTES[theme]; rng=Random(831+variant)
    q=profile(w,h*.42,h*.16,rng); q[0]=(12,h*.68); q[-1]=(w-12,h*.68)
    q=curve(q) if theme in ('sand','garden','marsh') else q
    b=h-10
    c.poly(q+[(w-12,b),(12,b)],ink,None)
    for i,col in enumerate((body,mid,body)):
        p=[(x,y+(b-y)*(.16+i*.24+.03*sin(x*.03))) for x,y in q]
        c.poly(p+[(w-12,b),(12,b)],col,None)
    c.line(q,edge,1.5 if theme=='void' else 2.1)
    for i in range(18):
        x=rng.uniform(32,w-32); y=rng.uniform(h*.69,h*.84)
        c.line([(x-5,y),(x+3,y-3),(x+11,y)],mid,1.2)
    if theme in ('garden','marsh'):
        for x,y in q[2:-2:2]:
            for dx in (-9,8): c.line(curve([(x,y+4),(x+dx*.3,y-8),(x+dx,y-17)]),edge,2)

def overhang(c, theme, variant):
    w,h=c.size; ink,body,mid,edge,accent=PALETTES[theme]; rng=Random(1207+variant)
    q=[(12,15),(w-12,15),(w-12,h*.22)]
    for i in range(12,-1,-1):
        x=16+i*(w-32)/12; u=i/12
        y=h*(.24+.55*(1-u)**2)+rng.uniform(-h*.055,h*.055)
        q.append((x,y))
    q.append((12,h-12))
    c.poly(q,ink,None)
    lip=q[2:-1]; c.line(lip,edge,1.7)
    for j in range(3):
        p=[(x,16+(y-16)*(.26+j*.18)) for x,y in lip]
        c.line(p,body if j%2==0 else mid,3 if j==0 else 1.5)
    for i in range(12):
        x=rng.uniform(30,w*.7); y=rng.uniform(28,h*.19)
        c.line([(x,y),(x+11,y+7),(x+4,y+20)],mid,1.1)

def curtain(c, theme, variant, kind):
    w,h=c.size; ink,body,mid,edge,accent=PALETTES[theme]; rng=Random(1900+variant)
    top=18; q=profile(w,top+21,9,rng,10)
    c.poly([(12,12),(w-12,12)]+q[::-1],ink,None)
    for i in range(9):
        x=30+i*(w-60)/8; length=rng.uniform(h*.26,h*.83); bend=rng.uniform(-12,12); y=top+length
        if kind=='root':
            pts=curve([(x,top+15),(x+bend*.5,top+length*.3),(x-bend,top+length*.62),(x+bend,y)])
            c.line(pts,ink,rng.uniform(6,13)); c.line(pts,edge,1.4)
            xx,yy=pts[len(pts)//2]; c.line(curve([(xx,yy),(xx-14,yy+15),(xx-18,yy+32)]),mid,2.4)
        else:
            rx=rng.uniform(7,15); pts=[(x-rx,top+9),(x+rx,top+9),(x+rx*.4,y-19),(x+bend,y),(x-rx*.45,y-26)]
            c.poly(pts,ink,edge,1.4); c.line([(x+2,top+15),(x+bend,y-7)],mid,1.7)
            if i%3==0: c.line([(x-3,top+19),(x+bend-3,y-15)],accent,1)

def interface(c, theme, variant, kind):
    """A tapered material overlay: fits over an existing terrain elevation."""
    w,h=c.size; ink,body,mid,edge,accent=PALETTES[theme]; rng=Random(2502+variant)
    # Both ends go down to the ground: an end that is cut shows as a wall.
    q=[(12,h*.74),(w*.12,h*.55),(w*.24,h*.51),(w*.38,h*.31),(w*.50,h*.35),(w*.63,h*.13),(w*.75,h*.22),(w*.88,h*.50),(w-12,h*.76)]
    if kind in ('root','strata'): q=curve(q)
    c.poly(q+[(w-12,h-11),(w*.55,h-13),(w*.26,h-19),(12,h*.84)],body,None)
    c.line(q,edge,1.8)
    for j in range(3):
        p=[(x,y+(h-14-y)*(.24+j*.19)) for x,y in q]
        c.line(p,mid if j%2==0 else ink,2.2)
    for j in range(12):
        x=rng.uniform(w*.2,w-33); y=rng.uniform(h*.62,h*.81)
        if kind=='mineral':
            ht=rng.uniform(10,27)*(x/w+.3); a=rng.uniform(5,10)
            c.poly([(x-a,y),(x-3,y-ht*.6),(x,y-ht),(x+a,y)],ink,edge,1)
        elif kind=='masonry':
            c.line([(x-10,y),(x+9,y),(x+12,y+6)],ink,2)
        elif kind=='root':
            c.line(curve([(x,y-17),(x-8,y-3),(x+6,y+7)]),edge,1.9)
        else:
            c.line([(x-10,y),(x+3,y-4),(x+14,y)],edge,1.2)

def vein(c, theme, variant):
    w,h=c.size; ink,body,mid,edge,accent=PALETTES[theme]; rng=Random(3380+variant)
    pts=[(24,h*.82),(w*.17,h*.63),(w*.32,h*.70),(w*.43,h*.38),(w*.57,h*.45),(w*.72,h*.19),(w-28,h*.13)]
    c.line(pts,ink,10);c.line(pts,body,6);c.line(pts,edge,1.8)
    for x,y in pts[1:-1]:
        dx=rng.uniform(22,48); dy=rng.choice((-1,1))*rng.uniform(17,36)
        q=[(x,y),(x+dx*.65,y+dy*.5),(x+dx,y+dy)]
        c.line(q,ink,4);c.line(q,edge,1.3)
        c.poly([(x-4,y),(x,y-7),(x+5,y),(x,y+5)],accent,None)

def haze(c, theme, variant):
    w,h=c.size; rgb={'void':(202,202,202),'cave':(195,176,219),'sand':(248,207,160),'garden':(223,241,211),'marsh':(194,227,217),'castle':(202,178,200)}[theme]
    for j in range(5):
        q=[(22+i*(w-44)/18,h*(.48+j*.075)+h*.07*sin(i*.53+variant+j*.5)) for i in range(19)]
        # Fine, feathered layers of translucent ribbons, not opaque gray slabs.
        for k in range(5,0,-1):
            c.line(curve(q),(*rgb,5+j*2),k*3.4)
    rng=Random(4500+variant)
    for i in range(22):
        x=rng.uniform(28,w-28); y=rng.uniform(22,h-22)
        c.disk((x,y),rng.uniform(.8,2.1),(*rgb,65),None)

def masonry(c, theme, variant):
    w,h=c.size; ink,body,mid,edge,accent=PALETTES[theme]
    q=[(12,h-12),(12,h*.19),(w*.30,h*.10),(w*.53,h*.16),(w*.45,h*.27),(w*.65,h*.39),(w*.49,h*.50),(w*.72,h*.62),(w*.82,h-12)]
    c.poly(q,ink,edge,1.7)
    for i in range(5):
        y=h*.22+i*h*.135; r=w*(.28+i*.08)
        c.line([(17,y),(r,y)],mid,2)
        c.line([(w*.16+(i%2)*w*.09,y),(w*.16+(i%2)*w*.09,y+h*.11)],body,2)
    c.line([(w*.30,h*.1),(w*.25,h*.27),(w*.38,h*.39),(w*.32,h*.57),(w*.42,h*.83)],edge,1.2)

SPECS=[]
def add(name,size,fn,theme,variant=0,**kw):
    SPECS.append((name,size,partial(fn,theme=theme,variant=variant,**kw)))
for theme in ('void','castle','cave','sand','garden','marsh'):
    add(theme+'_bank_a',(540,122),bank,theme,0)
    add(theme+'_bank_b',(540,122),bank,theme,1)
for theme in ('void','cave','castle'):
    add(theme+'_overhang_a',(620,300),overhang,theme,0)
    add(theme+'_overhang_b',(620,300),overhang,theme,1)
for theme,kind in [('void','crystal'),('cave','root'),('garden','root'),('marsh','root')]:
    add(theme+'_'+kind+'_curtain',(460,240),curtain,theme,0,kind=kind)
for name,theme,kind in [('masonry_void','void','masonry'),('soil_crystal','cave','mineral'),('sand_rock','sand','strata'),('garden_marsh','marsh','root'),('castle_weathered','castle','masonry')]:
    add(name+'_seam',(420,138),interface,theme,1,kind=kind)
for theme in ('void','cave','sand','garden','marsh','castle'):
    add(theme+'_haze',(850,140),haze,theme,0)
for theme in ('void','cave'):
    add(theme+'_vein',(480,240),vein,theme,0)
for theme in ('void','castle'):
    add(theme+'_masonry_end',(220,360),masonry,theme,0)
ART={'environment_interface_'+name:flat_art(size,fn,'stone') for name,size,fn in SPECS}
TARGETS=targets(ART)
