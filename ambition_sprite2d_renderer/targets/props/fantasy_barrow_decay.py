"""Weathering, collapses and geological intrusion in frontal XY elevations.

A damaged arch remains a flat masonry card with a real alpha aperture.
Bedrock and roots occupy independently authored layers. Rubble banks here
are fixed scenic geology, not loose objects or play-plane debris.
"""
from functools import partial
from random import Random

from PIL import ImageChops

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, curve, tint
from .fantasy_barrow_layers import DARK, PALE, block, rect
from .fantasy_barrow_vaults import COOL, WARM, arcade, frieze, arc

MOSS = ('#686d49', '#77794e', '#8b8755', '#545d43')


def moss(c, pts, rng, length=12):
    """Irregular rooted seams, never floating greenery."""
    for i, (x, y) in enumerate(pts):
        a = rng.uniform(3, 9)
        b = rng.uniform(2, length)
        c.poly([(x-a,y-2),(x+a*.7,y-2),(x+a,y+3),
                (x+a*.15,y+b*.55),(x-a*.10,y+b),
                (x-a*.43,y+4),(x-a,y+1)],rng.choice(MOSS),None)
        if i % 3 == 0:
            c.line([(x-a*.7,y-1),(x+a*.4,y-1)],'#96905e',.9)


def cracked_arcade(c, kind):
    """Reuse the established masonry construction; cut a real fracture."""
    w,h=c.size
    base=Canvas(c.size,super_scale=c.s)
    style={'broken_round':'round','broken_broad':'broad','worn_royal':'royal'}[kind]
    arcade(base,style)
    rng=Random({'broken_round':1051,'broken_broad':1052,'worn_royal':1053}[kind])
    # The failure plane intersects the spandrel, and in the broad variant
    # clips an outer part of the voussoir ring. The jambs remain supported.
    if kind=='broken_round':
        cut=[(w*.12,0),(w*.49,0),(w*.49,29),(w*.43,29),
             (w*.43,52),(w*.37,52),(w*.37,77),(w*.28,82),
             (w*.28,59),(w*.20,59),(w*.20,33),(w*.12,33)]
    elif kind=='broken_broad':
        cut=[(w*.54,0),(w*.94,0),(w*.94,45),(w*.86,45),
             (w*.86,70),(w*.80,70),(w*.80,107),(w*.72,98),
             (w*.70,74),(w*.62,74),(w*.62,47),(w*.54,47)]
    else:
        cut=None
    if cut:
        base.image.putalpha(ImageChops.subtract(base.image.getchannel('A'),contour_mask(base,cut)))
    mask=base.image.getchannel('A')
    c.image.alpha_composite(base.image)
    d=Canvas(c.size,super_scale=c.s)
    spring=h*({'round':.47,'broad':.43,'royal':.51}[style]);rx=w*.34;rise=spring-46
    # Fractures are lines on the face, not perspective extrusions.
    for t in ((.19,.38,.66,.83) if cut else (.22,.73)):
        x,y=arc(w/2,spring,rx+16,rise+16,t,style=='royal')
        length=rng.uniform(15,34)
        pts=[(x-6,y-length*.72),(x+1,y-4),(x-4,y+3),(x+8,y+length*.45)]
        d.line(pts,'#3c3931',1.8 if cut else 1.15)
        d.line([(a+1,b+1) for a,b in pts],'#ada18a',.8)
        if cut:
            d.line([pts[1],(x+9,y-8),(x+14,y+1)],'#4a4438',1.1)
    if cut:
        d.line(cut[2:-1],'#a69a7c',2.1)
        moss(d,[(x,y+1) for x,y in cut[3:-2:2]],rng,15)
    # Damp lower jambs: restrained moss, on the opaque face only.
    for side in (-1,1):
        x=w/2+side*(rx+13)
        moss(d,[(x+rng.uniform(-7,7),h-rng.uniform(20,39)) for _ in range(5 if cut else 2)],rng,6)
    clipped(c,d,mask)


def damaged_frieze(c,kind):
    """Frieze fragments with a missing run of actual transparent stones."""
    w,h=c.size; base=Canvas(c.size,super_scale=c.s)
    frieze(base,'family')
    rng=Random(1071 if kind=='left' else 1072)
    edge=[(w*.73,0),(w*.81,13),(w*.75,26),(w*.86,35),
          (w*.80,48),(w*.87,h),(w, h),(w,0)]
    if kind=='left':
        edge=[(w-x,y) for x,y in edge]
    base.image.putalpha(ImageChops.subtract(base.image.getchannel('A'),contour_mask(base,edge)))
    mask=base.image.getchannel('A');c.image.alpha_composite(base.image)
    d=Canvas(c.size,super_scale=c.s)
    d.line(edge[:6],'#a09276',1.6)
    moss(d,[(x,y+1) for x,y in edge[1:5]],rng,9)
    for x in (w*.35,w*.57):
        d.line([(x,14),(x+4,23),(x-3,31),(x+2,h-14)],'#51483c',1.2)
    clipped(c,d,mask)


def breach_header(c):
    """A lintel fragment with a jagged missing lower-center section."""
    w,h=c.size;rng=Random(1081)
    # The roof is contiguous; staggered masonry edges expose the rock behind.
    edge=[(12,h-12),(w*.16,h-12),(w*.16,h*.73),(w*.24,h*.73),
          (w*.24,h*.57),(w*.36,h*.57),(w*.36,h*.34),(w*.50,h*.34),
          (w*.50,h*.25),(w*.62,h*.25),(w*.62,h*.46),(w*.70,h*.46),
          (w*.70,h*.64),(w*.83,h*.64),(w*.83,h*.84),(w-12,h*.84)]
    shape=[(12,12),(w-12,12)]+edge[::-1]
    c.poly(shape,'#423c34',None)
    d=Canvas(c.size,super_scale=c.s)
    for row,y in enumerate(range(12,h,23)):
        x=-32 if row%2 else 12
        while x<w:
            bw=rng.randint(39,78);block(d,x+1,y+1,bw-2,21,rng,PALE);x+=bw
    clipped(c,d,contour_mask(c,shape))
    c.line(edge,'#897d66',2)
    d=Canvas(c.size,super_scale=c.s)
    moss(d,edge[2:-1:2],rng,8)
    clipped(c,d,contour_mask(c,shape))


def rock_exposure(c):
    """Fractured bedrock elevation, for a plane behind a missing wall."""
    w,h=c.size;rng=Random(1091)
    # Uneven lower teeth follow the exposed joint faces. Avoid a straight
    # bottom edge which would read as the boundary of a pasted card.
    outline=[(16,37),(w*.18,14),(w*.42,20),(w*.68,12),(w-17,32),
             (w-12,h*.45),(w*.88,h*.52),(w*.86,h*.73),
             (w*.75,h*.67),(w*.70,h*.90),(w*.62,h*.85),
             (w*.56,h-15),(w*.48,h*.82),(w*.35,h*.88),
             (w*.31,h*.67),(w*.18,h*.74),(w*.14,h*.55),
             (17,h*.62)]
    c.poly(outline,'#3f4039',None)
    d=Canvas(c.size,super_scale=c.s)
    for row in range(8):
        y=5+row*35;x=-50
        while x<w+30:
            bw=rng.uniform(50,115);hh=rng.uniform(26,58)
            pts=[(x,y+hh*.28),(x+bw*.22,y),(x+bw*.79,y+hh*.09),
                 (x+bw,y+hh*.55),(x+bw*.72,y+hh),(x+bw*.14,y+hh*.84)]
            col=rng.choice(('#53554b','#626254','#4a4c44','#6b6858','#57564a'))
            d.poly(pts,col,None);d.line(pts[:3],tint(col,'#aaa28c',.22),1.7)
            d.line(pts[3:],'#3a3d35',1.8);x+=bw*.90
    for i in range(18):
        x=rng.uniform(15,w-15);y=rng.uniform(14,h-15)
        step=rng.uniform(6,18);lean=rng.uniform(-12,12)
        d.line([(x,y),(x+lean,y+step),(x+lean*.25,y+step*2.1),(x+lean*1.4+8,y+step*2.8)],'#393a33',rng.uniform(.8,2.1))
    clipped(c,d,contour_mask(c,outline))


def root_intrusion(c):
    """Tapered, branching roots attached to a shared ceiling root crown."""
    w,h=c.size;rng=Random(1103)
    def root(knots,width):
        pts=curve(knots);left=[];right=[]
        for i,(x,y) in enumerate(pts):
            a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)]
            dx=b[0]-a[0];dy=b[1]-a[1];r=max(.001,(dx*dx+dy*dy)**.5)
            t=i/max(1,len(pts)-1);th=width*(.03+.97*(1-t)**1.1)
            left.append((x-dy/r*th*.5,y+dx/r*th*.5));right.append((x+dy/r*th*.5,y-dx/r*th*.5))
        c.poly(left+right[::-1],'#705a40',None)
        c.line(left[1:-2],'#a18a60',max(.7,width*.16));c.line(right[1:-2],'#453d31',max(.7,width*.14))
        for t in (.26,.49,.68):
            i=min(len(pts)-2,round(t*(len(pts)-1)));x,y=pts[i]
            length=rng.uniform(17,39);side=rng.choice((-1,1))
            tip=(max(15,min(w-15,x+side*length)),min(h-12,y+length*.7))
            c.line(curve([(x,y),(x+side*length*.38,y+length*.22),tip]),'#746044',max(.6,width*.16*(1-t)))
    for knots,th in [([(w*.55,18),(w*.52,46),(w*.39,78),(w*.35,114),(w*.23,145),(w*.19,178)],15),
                     ([(w*.58,18),(w*.60,49),(w*.71,84),(w*.73,116),(w*.86,157)],12),
                     ([(w*.54,34),(w*.52,84),(w*.57,122),(w*.51,174),(w*.54,207)],9),
                     ([(w*.43,64),(w*.30,93),(w*.18,99),(w*.08,126)],6),
                     ([(w*.68,72),(w*.83,88),(w*.92,111)],6)]:
        root(knots,th)


def collapse_bank(c):
    """Continuous settled rockfall mass, for the non-playable rear floor."""
    w,h=c.size;rng=Random(1121)
    # No isolated blocks. A rooted bank with an irregular top silhouette.
    edge=[(14,h-14),(36,h*.72),(59,h*.58),(89,h*.66),(117,h*.40),
          (155,h*.34),(191,h*.48),(220,h*.21),(248,h*.31),(275,h*.59),(w-14,h-14)]
    shape=edge+[(w-14,h-12),(14,h-12)]
    c.poly(shape,'#4a473b',None)
    d=Canvas(c.size,super_scale=c.s)
    for row,y in enumerate(range(18,h,23)):
        x=-24 if row%2 else 4
        while x<w:
            bw=rng.randint(25,68);block(d,x+1,y+1,bw-2,21,rng,COOL);x+=bw
    clipped(c,d,contour_mask(c,shape));c.line(edge,'#777560',2)
    d=Canvas(c.size,super_scale=c.s);moss(d,edge[2:-2],rng,6);clipped(c,d,contour_mask(c,shape))


GROUPS=(
 ('broken_round_arcade',(340,330),partial(cracked_arcade,kind='broken_round')),
 ('broken_broad_arcade',(430,316),partial(cracked_arcade,kind='broken_broad')),
 ('worn_royal_arcade',(540,384),partial(cracked_arcade,kind='worn_royal')),
 ('frieze_fragment_left',(508,64),partial(damaged_frieze,kind='left')),
 ('frieze_fragment_right',(508,64),partial(damaged_frieze,kind='right')),
 ('breached_lintel',(384,152),breach_header),
 ('exposed_bedrock',(432,252),rock_exposure),
 ('intruding_roots',(340,240),root_intrusion),
 ('settled_rockfall',(330,112),collapse_bank),
)
ART={'fantasy_barrow_'+name:flat_art(size,paint,'wood' if name=='intruding_roots' else 'stone') for name,size,paint in GROUPS}
ROLES={name:'backdrop' for name in ART}
TARGETS=targets(ART)
