"""Frontal Western rock silhouettes with authored walking ledge candidates.

Profiles use untrimmed image coordinates (Y down). The map owner decides
collision and traversal. No projected top or side faces are drawn.
"""
from functools import partial
from math import sin
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask

PROFILES = {
    'stair_mesa': ((880, 720), (
        (12,649),(56,624),(89,590),(112,522),(232,522),(247,507),
        (270,422),(388,422),(407,409),(427,314),(555,314),(572,298),
        (595,192),(725,192),(739,204),(749,266),(774,287),(780,435),
        (814,489),(835,607),(868,649))),
    'split_butte': ((480, 720), (
        (12,655),(61,603),(81,502),(108,464),(133,357),(153,343),
        (175,213),(191,172),(270,172),(282,184),(288,238),(311,258),
        (316,359),(359,359),(372,375),(386,463),(416,513),(432,613),(468,655))),
    'rim_mesa': ((980, 880), (
        (12,818),(48,764),(66,652),(90,631),(101,545),(180,545),(196,531),
        (215,420),(316,420),(334,406),(353,297),(468,297),(484,280),
        (498,162),(546,134),(696,134),(706,143),(849,143),(864,164),
        (876,248),(889,276),(900,389),(926,503),(942,708),(968,818))),
    'basin_fill': ((1500, 400), (
        (12,180),(72,174),(133,159),(200,164),(272,148),(345,151),
        (418,167),(495,192),(564,184),(640,167),(715,171),(794,157),
        (869,149),(948,162),(1020,179),(1090,183),(1173,159),
        (1240,147),(1305,153),(1384,170),(1488,177))),
    'low_bench': ((560, 400), (
        (12,343),(45,309),(73,253),(95,201),(226,201),(244,188),
        (261,122),(426,122),(443,136),(464,240),(492,255),(514,326),(548,343))),
}


def ledges(name):
    """Exact long horizontal boundary segments, not reachability claims."""
    _, profile = PROFILES[name]
    return tuple((x0, x1, y0) for (x0,y0),(x1,y1) in zip(profile,profile[1:])
                 if y0 == y1 and x1-x0 >= 40)


def paint(c, name):
    w,h = c.size
    _, profile = PROFILES[name]
    rng = Random(1743 + list(PROFILES).index(name)*101)
    bottom = h-10
    shape = list(profile)+[(w-12,bottom),(12,bottom)]
    if name == 'basin_fill':
        c.poly(shape,'#b48a6c',None)
        d = Canvas(c.size,super_scale=c.s)
        for j in range(9):
            pts=[(x,y+10+j*29+4*sin(i*.8+j)) for i,(x,y) in enumerate(profile)]
            d.poly(pts+[(x,y+12) for x,y in reversed(pts)],
                   ('#c09778','#a77a60','#b88b6d')[j%3],None)
        for _ in range(600):
            x=rng.uniform(13,w-13); y=rng.uniform(145,bottom-3)
            d.line([(x,y),(min(x+rng.uniform(2,9),w-13),y+.4)],'#aa8063',.9)
        clipped(c,d,contour_mask(c,shape))
        c.line(profile,'#c29c7f',1.8)
        return
    c.poly(shape,'#ae7559',None)
    d = Canvas(c.size,super_scale=c.s)
    colors = ('#d29b70','#bf805d','#8e594c','#c48b65','#dcb288',
              '#9e6150','#b77554','#e1bb90','#a36755')
    y = 30
    while y < bottom:
        thick = rng.uniform(8,37); phase = rng.uniform(-2,2)
        points = [(10+(w-20)*i/72,y+2.7*sin(i*.21+phase)+1.8*sin(i*.7+phase))
                  for i in range(73)]
        d.poly(points+[(x,v+thick+2) for x,v in reversed(points)],rng.choice(colors),None)
        if rng.random()<.8:
            d.line(points,rng.choice(('#7f5245','#a46750','#e1b28a')),rng.uniform(.7,2.2))
        y += thick
    # Narrow erosion ribs and fractured strata, painted in the frontal plane.
    for i,(x,y) in enumerate(profile[1:-1]):
        if y>h*.8 or i%2: continue
        width = rng.uniform(12,34)
        toe = max(16,min(w-16,x+rng.uniform(-58,58)))
        mid = y+(bottom-y)*rng.uniform(.32,.57)
        d.poly([(x,y),(x+width*.43,y+5),(x+width*.55,mid),
                (toe+width,bottom),(toe-width*.25,bottom),(x-width*.25,mid)],
               rng.choice(('#a26550','#98604d','#bd805b','#c48c64')),None)
        for k in range(1,10):
            t=k/10; yy=y+(bottom-y)*t; xx=x+(toe-x)*t
            d.line([(xx-width*.1,yy),(xx+width*(.4+t*.35),yy+1)],'#c58d69',1.1)
        d.line([(x-2,y+4),(x+1,mid-15),(x-5,mid),(toe-width*.2,bottom-9)],'#875447',1.4)
    for x,xx,y in ledges(name):
        d.poly([(x,y),(xx,y),(xx+2,y+13),(xx-6,y+23),(x+12,y+20),(x,y+12)],'#dbac7c',None)
        d.line([(x+2,y+18),(xx-3,y+19)],'#865446',2)
        for k in range(int((xx-x)/27)):
            u=x+18+27*k
            d.line([(u,y+5),(u-3,y+12),(u+1,y+18)],'#ac7859',1.3)
    for _ in range(max(4,w//80)):
        x=rng.uniform(18,w-18); high=rng.uniform(27,80); spread=rng.uniform(30,85)
        d.poly([(x-spread,bottom),(x-spread*.24,bottom-high*.67),(x,bottom-high),
                (x+spread*.48,bottom-high*.47),(x+spread,bottom)],
               rng.choice(('#be845f','#a86c50','#c28a66')),None)
        for _ in range(9):
            u=x+rng.uniform(-spread*.5,spread*.5);v=bottom-rng.uniform(4,high*.4);r=rng.uniform(1.5,5)
            d.poly([(u-r,v),(u,v-r*.6),(u+r,v),(u+r*.2,v+r*.7)],'#865846',None)
    for _ in range(int(w*h/650)):
        x,y=rng.uniform(13,w-13),rng.uniform(13,bottom-2);length=rng.uniform(2,13)
        d.line([(x,y),(min(w-12,x+length),y+rng.uniform(-1.2,1.2))],
               rng.choice(('#d2a07b','#9b6250','#b27858','#ca936d')),rng.uniform(.55,1.5))
    clipped(c,d,contour_mask(c,shape))
    c.line(profile,'#8b5b47',1.8)
    for x0,x1,y0 in ledges(name):
        c.line([(x0+2,y0+2),(x1-2,y0+2)],'#efc69b',2.4)


ART = {f'frontier_terrain_{name}': flat_art(size,partial(paint,name=name),'stone')
       for name,(size,_) in PROFILES.items()}
ROLES = {name:'terrain' for name in ART}
TARGETS = targets(ART)
