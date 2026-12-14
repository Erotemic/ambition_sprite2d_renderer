"""Flat upland-to-burial scenery. All faces are in the XY plane.

The turf contours support their own vegetation. Ruin fragments and monuments
have independent depth placements; they do not define collision.
"""
from functools import lru_cache, partial
from math import sin
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, contour_mask, tint
from .fantasy_barrow_layers import block
from .fantasy_barrow_geology import strata
from PIL import Image


STONE = ('#79796b', '#8a8978', '#686e62', '#92917e', '#74796b')


def rock(c, x, y, w, h, rng):
    """Draw a weathered frontal slab with a fractured silhouette."""
    p = [(x-w*.51,y),(x-w*.47,y-h*.69),(x-w*.24,y-h),
         (x+w*.20,y-h*.95),(x+w*.46,y-h*.54),(x+w*.51,y)]
    col = rng.choice(STONE)
    c.poly(p,col,None)
    c.line(p[1:4],tint(col,'#b7b39a',.42),max(1,w*.025))
    c.line([p[2],(x-w*.02,y-h*.53),(x+w*.12,y-h*.32),(x+w*.08,y)],'#535b50',max(.8,w*.018))
    c.line([(x-w*.42,y-h*.24),(x-w*.14,y-h*.35),(x+w*.40,y-h*.30)],tint(col,'#424d44',.37),1)
    for _ in range(round(w*h/120)):
        u=x+rng.uniform(-.31,.31)*w; v=y-rng.uniform(.08,.65)*h
        c.line([(u,v),(u+min(3,w*.05),v-.5)],rng.choice(('#768057','#9c9d7e','#666d54')),1)


def tuft(c, x, y, rng, kind, scale=1):
    """The root of each stem is at the supplied turf coordinate."""
    if kind=='heath':
        for _ in range(7):
            u=rng.uniform(-12,12)*scale; v=rng.uniform(7,24)*scale
            c.line([(x,y),(x+u*.48,y-v*.53),(x+u,y-v)],rng.choice(('#5c6741','#72794d','#7f8252')),max(.8,scale*1.1))
            for t in (.66,.83,1):
                px=x+u*t;py=y-v*t
                c.oval((px,py),2.6*scale,1.8*scale,rng.choice(('#8d657e','#a17b91','#76546f','#bb9aab')),None)
    else:
        for _ in range(6):
            u=rng.uniform(-10,10)*scale;v=rng.uniform(6,23)*scale
            c.line([(x,y),(x+u*.3,y-v*.52),(x+u,y-v)],rng.choice(('#6a8248','#879759','#9ca86b','#b0b576')),max(.8,scale*1.0))
        if rng.random()<.32:
            c.line([(x,y),(x+2*scale,y-20*scale)],'#8d925d',1)
            c.oval((x+2*scale,y-20*scale),2.0*scale,3.5*scale,'#c6b17d',None)


def bank(c, kind, seed):
    """One continuous land elevation with rooted grass, heather and shale."""
    w,h=c.size;rng=Random(seed)
    xs=[14+(w-28)*i/96 for i in range(97)]
    crest=[(x,h*(.34+.07*sin(x*.014+seed)+.047*sin(x*.041)+.26*abs(2*x/w-1)**7)) for x in xs]
    shape=crest+[(w-14,h-14),(14,h-14)]
    soil='#67634e' if kind=='green' else '#645c4c'
    c.poly(shape,soil,None)
    d=Canvas(c.size,super_scale=c.s)
    for i,col in enumerate(('#7b7458','#5e5849','#72664e','#555247')):
        d.poly([(x,y+8+i*h*.145+5*sin(x*.026+i)) for x,y in crest]+[(w-14,h-14),(14,h-14)],col,None)
    # Fractured strata are marks within the bank silhouette.
    for _ in range(int(w*h/510)):
        x=rng.uniform(18,w-18);y=rng.uniform(h*.28,h-14)
        a=rng.uniform(3,23);b=rng.uniform(2,6)
        col=rng.choice(('#86816a','#797660','#625f50','#8c8067'))
        d.poly([(x-a,y),(x-a*.42,y-b),(x+a*.65,y-b*.7),(x+a,y),(x+a*.25,y+b)],col,None)
    turf=('#76874d','#657a45','#879658') if kind=='green' else ('#73794a','#626b43','#87905a')
    d.poly(crest+[(x,y+min(20,h*.1)+5*sin(x*.049)) for x,y in reversed(crest)],turf[0],None)
    d.line(crest,turf[2],3)
    for i in range(1,96,2):
        x,y=crest[i]
        d.line([(x-5,y+7),(x,y+4),(x+8,y+7)],turf[1],2.5)
    clipped(c,d,contour_mask(c,shape))
    # Individual plants are drawn after clipping, using the same crest points.
    for i in range(2,95,2):
        x,y=crest[i]; k='heath' if rng.random()<(.15 if kind=='green' else .68) else 'grass'
        tuft(c,x,y+2,rng,k,rng.uniform(.45,.95))
    if kind!='green':
        for i in (17,45,73,85):
            x,y=crest[i];rock(c,x,y+6,rng.uniform(24,52),rng.uniform(17,34),rng)


def relic(c, kind):
    w,h=c.size;rng=Random({'stele':3101,'fallen':3102,'cairn':3103}[kind]);foot=h-17
    if kind=='stele':
        rock(c,w*.48,foot,w*.50,h*.77,rng)
        # The emblem is incised on the front face, not a separate object.
        x=w*.48;y=h*.43
        c.line([(x,y-20),(x-14,y),(x,y+18),(x+14,y),(x,y-20)],'#555d50',2.8)
        c.line([(x-1,y-17),(x+12,y),(x,y+16)],'#b2af94',1.2)
        c.line([(x,y-15),(x,y+15)],'#545b4f',1.6)
        rock(c,w*.75,foot,w*.24,h*.31,rng)
    elif kind=='fallen':
        for x,ww,hh in ((.29,.34,.37),(.54,.39,.49),(.76,.29,.29)):
            rock(c,w*x,foot,w*ww,h*hh,rng)
    else:
        # Courses overlap at their shared feet; no projected top surface.
        for y,xx,ww,hh in ((foot,.25,.34,.26),(foot,.50,.39,.31),(foot,.75,.32,.23),
                           (foot-h*.23,.40,.31,.25),(foot-h*.25,.64,.31,.26),
                           (foot-h*.45,.52,.33,.25),(foot-h*.64,.52,.22,.18)):
            rock(c,w*xx,y,w*ww,h*hh,rng)
    for x in (w*.19,w*.80):
        tuft(c,x,foot,rng,'grass',.58)


def ruin(c, kind):
    """Broken retaining wall elevation, with integral roots and turf."""
    w,h=c.size;rng=Random(3201 if kind=='long' else 3202)
    # A stepped broken top is a masonry edge, not a terrain silhouette.
    n=11 if kind=='long' else 7; pitch=(w-32)/n; base=h-17
    heights=([1,2,3,4,4,3,2,2,3,2,1] if kind=='long' else [1,2,4,4,3,2,1])
    row_h=22 if kind=='long' else 23
    shape=[(16,base),(16,base-heights[0]*row_h)]
    for i,k in enumerate(heights):
        x=16+i*pitch; shape.extend([(x,base-k*row_h),(x+pitch,base-k*row_h)])
    shape.extend([(w-16,base)])
    c.poly(shape,'#41473e',None);d=Canvas(c.size,super_scale=c.s)
    for row in range(max(heights)):
        x=16-(pitch*.45 if row%2 else 0);y=base-(row+1)*row_h
        while x<w-16:
            ww=pitch*rng.uniform(.75,1.22)
            block(d,x+1,y+1,ww-2,row_h-2,rng,STONE);x+=ww
    clipped(c,d,contour_mask(c,shape))
    for i,k in enumerate(heights):
        x=16+(i+.5)*pitch;y=base-k*row_h
        c.line([(x-pitch*.36,y+2),(x,y+1),(x+pitch*.30,y+3)],'#78804e',3)
        if i%2==0:
            tuft(c,x,y+2,rng,'heath' if i%4==0 else 'grass',.65)
        if k>=3 and i%2:
            points=[(x,y+2),(x-4,y+16),(x+5,y+32),(x+1,y+48)]
            c.line(points,'#51493a',3);c.line(points,'#897653',1.1)
            c.line([points[2],(x+19,y+37)],'#78694d',1.2)


GROUPS=(
    ('green_bank',(860,204),partial(bank,kind='green',seed=3001),'soil','backdrop'),
    ('heath_bank',(820,212),partial(bank,kind='heath',seed=3002),'soil','backdrop'),
    ('heath_verge',(690,168),partial(bank,kind='heath',seed=3003),'soil','foreground'),
    ('green_verge',(690,168),partial(bank,kind='green',seed=3004),'soil','foreground'),
    ('weathered_stele',(108,158),partial(relic,kind='stele'),'stone','backdrop'),
    ('fallen_stones',(186,105),partial(relic,kind='fallen'),'stone','backdrop'),
    ('burial_cairn',(154,136),partial(relic,kind='cairn'),'stone','backdrop'),
    ('broken_boundary',(370,145),partial(ruin,kind='long'),'stone','backdrop'),
    ('ruined_retaining_wall',(236,144),partial(ruin,kind='short'),'stone','backdrop'),
)
ART={'fantasy_barrow_approach_'+name:flat_art(size,painter,material) for name,size,painter,material,role in GROUPS}
ROLES={'fantasy_barrow_approach_'+name:role for name,size,painter,material,role in GROUPS}

@lru_cache(maxsize=3)
def tor_profile_frame(density):
    """One rock face follows the two existing tor shelves."""
    size=(224,112)
    c=Canvas(size,super_scale=2*density)
    shape=[(0,64),(64,64),(64,0),(176,0),(176,64),(224,64),(224,112),(0,112)]
    strata(c,shape,'shale',3431)
    d=Canvas(size,super_scale=c.s)
    for x,y,a in ((0,64,64),(64,0,112),(176,64,48)):
        d.line([(x,y+1),(x+a,y+1)],'#a2a08a',2)
    clipped(c,d,contour_mask(c,shape))
    im=c.image.resize(tuple(n*density for n in size),Image.Resampling.LANCZOS)
    return im


ART['fantasy_barrow_approach_tor_profile']=PropArt((224,112),lambda:(tor_profile_frame(1),),'stone')
ROLES['fantasy_barrow_approach_tor_profile']='middle'

TARGETS=targets(ART)
SCENE_ASSETS={name:{'size':spec.size} for name,spec in ART.items()}


def source_frame(target,row,index,density=1):
    if row!='idle' or index!=0:
        raise ValueError('Approach scenery has one idle frame')
    spec=ART[target]
    if target.endswith('_tor_profile'):
        return tor_profile_frame(density),spec.size
    return spec.preview_frame(density),spec.size
