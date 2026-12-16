"""Frontal natural rock elevations for the Barrows.

Strata, faults and mineral seams are marks on an XY face. A rift has a real
alpha aperture; the independent rear face seen through it is another card.
The irregular foreground edges are continuous terrain, never loose debris.
"""
from functools import partial
from math import sin, pi
from random import Random

from PIL import ImageChops

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art, soft_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, tint

PALETTES = {
    'shale': ('#494941', '#53534a', '#5b594e', '#625f53', '#44473f', '#6b6759'),
    'fault': ('#4e4b44', '#58544b', '#625b50', '#6b6356', '#47453f', '#746a59'),
    'wet': ('#415653', '#4d625b', '#556a62', '#60736a', '#394e4d', '#687c70'),
}


def strata(c, shape, kind, seed):
    """Shared fractured-stone painter. Facets share an irregular stratum mesh.

    No block grid or projected side faces. Continuous layer seams cross joints;
    finer fractures terminate inside the rock rather than repeating as tiles.
    """
    rng = Random(seed)
    w,h = c.size
    pal = PALETTES[kind]
    c.poly(shape, pal[0], None)
    d = Canvas(c.size, super_scale=c.s)
    # Nonuniform layer thickness, continuous dipping and folding strata.
    xs = [-40] + [w*i/14+rng.uniform(-9,9) for i in range(1,14)] + [w+40]
    phase = rng.uniform(0,2*pi)
    base = -120
    rows = []
    while base < h+180:
        row = []
        for x in xs:
            u = x/w
            dip = (u-.5)*h*(.26 if kind=='fault' else -.10)
            bend = h*(.061*sin(u*5+phase)+.034*sin(u*12+phase*.6))
            row.append((x,base+dip+bend+rng.uniform(-8,8)))
        rows.append(row)
        base += rng.uniform(40,103) if h>300 else rng.uniform(22,54)
    for ri,(top,bottom) in enumerate(zip(rows,rows[1:])):
        i=0
        while i<len(xs)-1:
            j=min(len(xs)-1,i+rng.choice((1,2,2,3,4)))
            poly=top[i:j+1]+bottom[i:j+1][::-1]
            col=rng.choice(pal)
            d.poly(poly,col,None)
            # Large, flat stone-face highlights, not cuboid returns.
            strip=top[i:j+1]+[(x,y+(bottom[k][1]-y)*.18) for k,(x,y) in reversed(list(enumerate(top[i:j+1],i)))]
            d.poly(strip,tint(col,'#b3b09a',.13),None)
            if i:
                a,b=top[i],bottom[i]
                mid=(a[0]+rng.uniform(-11,11),(a[1]+b[1])/2)
                d.line([a,mid,b],tint(col,'#272b28',.46),rng.uniform(1.4,2.8))
            i=j
        d.line(top,tint(pal[0],'#202622',.49),rng.uniform(1.7,3.1))
        if ri%3==1:
            d.line([(x,y+3.7) for x,y in top],tint(pal[-1],'#b1aa90',.23),1.0)
    # Tectonic fractures cross the sediment layers, with subsidiary branches.
    for i in range(max(4,int(w/105))):
        x=rng.uniform(22,w-22); y=rng.uniform(-25,h*.82)
        length=rng.uniform(h*.14,h*.63); lean=rng.uniform(-.32,.31)*length
        pts=[(x,y),(x+lean*.23+7,y+length*.25),(x+lean*.50-5,y+length*.50),
             (x+lean*.76+9,y+length*.78),(x+lean,y+length)]
        d.line(pts,tint(pal[0],'#202522',.47),rng.uniform(1.1,2.5))
        d.line([(a+2,b) for a,b in pts],tint(pal[-1],'#ada58e',.15),.85)
        if i%2==0:
            a,b=pts[2];d.line([(a,b),(a+rng.uniform(-28,28),b+17),(a+rng.uniform(-42,42),b+34)],pal[0],1)
    # Sparse surface grain and quartz/moss/mineral streaks at different scales.
    for i in range(int(w*h/260)):
        x=rng.uniform(11,w-11);y=rng.uniform(12,h-12);n=rng.uniform(1,6)
        d.line([(x,y),(x+n,y+rng.uniform(-1,1))],tint(rng.choice(pal),'#aea68c',.20),.65)
    if kind=='wet':
        for i in range(30):
            x=rng.uniform(18,w-18);y=rng.uniform(15,h*.78);n=rng.uniform(18,128);a=rng.uniform(1,8)
            d.poly([(x-a,y),(x+a,y-2),(x+a*.30,y+n*.63),(x,y+n),(x-a*.48,y+n*.4)],'#aab8a13c',None)
            d.line([(x,y),(x-1,y+n*.4),(x+1,y+n*.82)],'#b3c0aa55',.85)
    clipped(c,d,contour_mask(c,shape))


def wall(c, kind, seed):
    w,h=c.size
    # Free contours are staggered natural faces; adjacent cards may overlap.
    shape=[(14,45),(w*.12,17),(w*.31,25),(w*.49,13),(w*.73,22),(w-16,35),
           (w-21,h*.30),(w-12,h*.49),(w-29,h*.68),(w-14,h-16),
           (w*.68,h-13),(w*.38,h-20),(w*.19,h-13),(14,h-24),
           (28,h*.70),(14,h*.48),(31,h*.27)]
    strata(c,shape,kind,seed)


def rift(c, kind, seed):
    """Uneven opening in continuous bedrock. Rear scenery is not painted in."""
    w,h=c.size; rng=Random(seed)
    shape=[(14,25),(w*.18,13),(w*.43,21),(w*.67,12),(w-15,26),
           (w-24,h*.29),(w-13,h*.52),(w-20,h-15),(w*.62,h-13),
           (w*.33,h-19),(15,h-14),(27,h*.67),(14,h*.34)]
    strata(c,shape,kind,seed)
    # Irregular, horizontally elongated cleft: deliberately not a doorway.
    cut=[(w*.16,h*.36),(w*.24,h*.26),(w*.36,h*.25),(w*.42,h*.18),
         (w*.56,h*.24),(w*.72,h*.23),(w*.82,h*.36),(w*.88,h*.43),
         (w*.81,h*.60),(w*.67,h*.69),(w*.56,h*.65),(w*.42,h*.76),
         (w*.28,h*.68),(w*.17,h*.58),(w*.12,h*.47)]
    # Edge marks are clipped to solid rock; aperture stays genuinely clear.
    d=Canvas(c.size,super_scale=c.s)
    d.line(cut+[cut[0]],tint(PALETTES[kind][0],'#232924',.48),5)
    d.line(cut[7:]+cut[:1],tint(PALETTES[kind][-1],'#aca68f',.24),2.0)
    for x,y in cut[1:7:2]:
        d.line([(x,y),(x+rng.uniform(-15,15),y-16),(x+rng.uniform(-28,28),y-31)],'#343a32',1.7)
    clipped(c,d,c.image.getchannel('A'))
    c.image.putalpha(ImageChops.subtract(c.image.getchannel('A'),contour_mask(c,cut)))


def edge(c, kind, orientation, seed):
    """Near rock framing. No top surfaces or side faces; silhouette only."""
    w,h=c.size;rng=Random(seed)
    # Two independent scales of profile: a broad hanging slab and short joints.
    pts=[];phase=rng.uniform(0,2*pi)
    for i in range(33):
        u=i/32;x=13+(w-26)*u
        amount=.37+.16*sin(u*5.8+phase)+.09*sin(u*17+phase)+rng.uniform(-.045,.045)
        amount=max(.18,min(.67,amount))
        if orientation=='roof':
            y=14+(h-28)*amount
        else:
            y=h-14-(h-28)*amount
        # Ends taper into adjacent strata instead of creating a visible seam.
        fade=abs(2*u-1)**9
        y=y*(1-fade)+(14 if orientation=='roof' else h-14)*fade
        pts.append((x,y))
    # Keep the profile varied even at the same footprint.
    if orientation=='roof':
        shape=pts+[(w-13,13),(13,13)]
    else:
        shape=pts+[(w-13,h-13),(13,h-13)]
    strata(c,shape,kind,seed+7)
    d=Canvas(c.size,super_scale=c.s)
    d.line(pts,tint(PALETTES[kind][0],'#b7ac94',.17),1.6)
    if kind=='wet':
        for i in (6,11,19,25):
            x,y=pts[i];d.line([(x-5,y-2),(x+3,y-4),(x+9,y-1)],'#7e9985',2)
    clipped(c,d,contour_mask(c,shape))


def crown(c,kind,seed):
    """A hanging rock crown whose uneven underside breaks a masonry roofline."""
    w,h=c.size;rng=Random(seed)
    profile=[(.02,.13),(.10,.17),(.17,.34),(.24,.33),(.29,.50),
             (.37,.46),(.42,.63),(.48,.59),(.52,.83),(.58,.73),
             (.63,.79),(.69,.49),(.76,.38),(.81,.42),(.87,.26),(.98,.13)]
    if kind=='wet':
        profile=[(.02,.13),(.09,.23),(.15,.22),(.23,.43),(.30,.40),
                 (.36,.78),(.41,.55),(.48,.46),(.53,.69),(.58,.38),
                 (.65,.34),(.72,.65),(.78,.42),(.85,.27),(.91,.30),(.98,.13)]
    outline=[(w*u,h*v) for u,v in profile]
    shape=[(w*.02,13),(w*.98,13)]+outline[::-1]
    strata(c,shape,kind,seed)
    d=Canvas(c.size,super_scale=c.s)
    d.line(outline,tint(PALETTES[kind][0],'#202622',.30),2)
    for i in (4,8,11):
        x,y=outline[i];d.line([(x,y-4),(x-3,y-17),(x+5,y-27)],'#383c33',1.2)
    clipped(c,d,contour_mask(c,shape))


GROUPS=(
 ('fault_crown',(820,240),partial(crown,kind='fault',seed=2251),'backdrop'),
 ('wet_crown',(820,240),partial(crown,kind='wet',seed=2252),'backdrop'),
 ('shale_face',(820,600),partial(wall,kind='shale',seed=2201),'backdrop'),
 ('fault_face',(820,600),partial(wall,kind='fault',seed=2202),'backdrop'),
 ('wet_rock_face',(820,600),partial(wall,kind='wet',seed=2203),'backdrop'),
 ('fractured_rift',(780,440),partial(rift,kind='fault',seed=2211),'backdrop'),
 ('wet_rift',(780,440),partial(rift,kind='wet',seed=2212),'backdrop'),
 ('shale_soffit',(640,120),partial(edge,kind='shale',orientation='roof',seed=2221),'foreground'),
 ('fault_soffit',(640,120),partial(edge,kind='fault',orientation='roof',seed=2222),'foreground'),
 ('wet_soffit',(640,120),partial(edge,kind='wet',orientation='roof',seed=2223),'foreground'),
 ('shale_shelf',(640,142),partial(edge,kind='shale',orientation='floor',seed=2231),'foreground'),
 ('fault_shelf',(640,142),partial(edge,kind='fault',orientation='floor',seed=2232),'foreground'),
 ('wet_shelf',(640,142),partial(edge,kind='wet',orientation='floor',seed=2233),'foreground'),
)
ART={'fantasy_barrow_'+name:flat_art(size,painter,'stone') for name,size,painter,role in GROUPS}
ROLES={'fantasy_barrow_'+name:role for name,size,painter,role in GROUPS}
for name, radius in (("shale_face", 21), ("fault_face", 21), ("fractured_rift", 13)):
    ART[f"fantasy_barrow_{name}_soft"] = soft_art(ART["fantasy_barrow_" + name], radius)
    ROLES[f"fantasy_barrow_{name}_soft"] = "backdrop"
TARGETS=targets(ART)
