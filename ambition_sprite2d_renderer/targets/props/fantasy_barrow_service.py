"""Independent frontal elevations for the three smaller Barrow rooms.

The reliefs are attached masonry, not loose props. The service infrastructure
is in the rear of the chamber, not a second set of operable mechanisms.
All openings are real alpha gaps; no projected side or floor faces.
"""
from functools import partial
from random import Random
from math import sin, pi

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from .fantasy_barrow_atmosphere import flame, painted_frame, animated_target
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, tint, curve
from .fantasy_barrow_layers import block, rect, arch_shape, DARK, PALE
from .fantasy_barrow_vaults import COOL, WARM, arcade
from .fantasy_barrow_decay import moss

IRON = '#565951'
RUST = '#79644a'


def stone_face(c, x, y, w, h, rng, colors=COOL, rows=5):
    rect(c,x,y,w,h,'#3a3933')
    for j in range(rows):
        yy=y+j*h/rows
        block(c,x+1,yy+1,w-2,h/rows-2,rng,colors)


def watch_relief(c):
    """A carved shield and paired spear motifs, integral to a wall tablet."""
    w,h=c.size;cx=w/2;rng=Random(1501)
    stone_face(c,14,14,w-28,h-28,rng,COOL,5)
    rect(c,23,23,w-46,h-46,'#494d45')
    c.line([(24,h-24),(24,24),(w-24,24)],'#9a9482',2)
    c.line([(w-24,24),(w-24,h-24),(24,h-24)],'#363b35',2)
    for side in (-1,1):
        x=cx+side*37
        c.line([(x,52),(x,h-46)],'#858878',4)
        c.poly([(x,33),(x-7,55),(x,65),(x+7,55)],'#8d8b79',None)
    shield=[(cx-25,77),(cx,66),(cx+25,77),(cx+21,119),(cx,145),(cx-21,119)]
    c.poly([(x+2,y+3) for x,y in shield],'#353c36',None)
    c.poly(shield,'#898777',None)
    c.poly([(cx-19,81),(cx,74),(cx+19,81),(cx+15,117),(cx,136),(cx-15,117)],'#666d62',None)
    c.poly([(cx-12,96),(cx,85),(cx+12,96),(cx,107)],'#b0a38b',None)
    for x in (cx-34,cx+34):
        c.line([(x,166),(x+11,166)],'#8c8d7d',2)


def watch_slits(c):
    """Frontal masonry with genuine narrow ventilation apertures."""
    w,h=c.size;rng=Random(1503)
    shape=[(12,12),(w-12,12),(w-12,h-12),(12,h-12)]
    c.poly(shape,'#42453d',None)
    for row,y in enumerate(range(13,h-13,24)):
        x=13
        while x<w-13:
            a=min(rng.randint(40,74),w-13-x)
            if a>5: block(c,x+1,y+1,a-2,min(22,h-13-y),rng,COOL)
            x+=a
    from PIL import ImageChops
    for cx in (w*.27,w*.5,w*.73):
        aperture=[(cx-7,h-30),(cx-7,55),(cx,34),(cx+7,55),(cx+7,h-30)]
        c.line(aperture+[aperture[0]],'#96917e',8)
        c.line(aperture+[aperture[0]],'#4a4b43',3)
        c.image.putalpha(ImageChops.subtract(c.image.getchannel('A'),contour_mask(c,aperture)))


def watch_pier(c):
    w,h=c.size;rng=Random(1507)
    stone_face(c,24,24,w-48,h-48,rng,COOL,8)
    for y in (14,48,h-57,h-35):
        block(c,13,y,w-26,20,rng,PALE)
    rect(c,33,85,w-66,h-170,'#535b52')
    c.line([(34,86),(34,h-86)],'#8f9381',2)
    c.line([(w-34,86),(w-34,h-86)],'#3a403a',2)
    cx=w/2;cy=h*.42
    c.poly([(cx-14,cy),(cx,cy-18),(cx+14,cy),(cx,cy+18)],'#a09a85',None)
    c.poly([(cx-8,cy),(cx,cy-11),(cx+8,cy),(cx,cy+11)],'#555f55',None)
    moss(c,[(25,h-40),(w-30,h-42)],rng,8)


def offering_relief(c):
    """A carved bowl, sun and grain motif: memorial, not an object pickup."""
    w,h=c.size;cx=w/2;rng=Random(1521)
    c.poly(arch_shape(cx,67,w*.39,43,h-17),'#6f6757',None)
    c.poly(arch_shape(cx,67,w*.32,34,h-25),'#413f35',None)
    c.poly(arch_shape(cx,68,w*.29,30,h-28),'#777061',None)
    c.oval((cx,60),15,15,'#aaa087',None)
    for side in (-1,1):
        x=cx+side*30
        pts=curve([(x,h-40),(x+side*8,h-78),(x+side*5,95),(x+side*10,85)])
        c.line(pts,'#aca28a',2.2)
        for i in (4,8,12):
            if i<len(pts):
                a,b=pts[i];c.poly([(a,b),(a+side*12,b-11),(a+side*11,b-2)],'#a59a80',None)
    c.poly([(cx-35,115),(cx+35,115),(cx+24,134),(cx+9,141),(cx+9,154),(cx-9,154),(cx-9,141),(cx-24,134)],'#aa9c82',None)
    c.line([(cx-33,115),(cx+33,115)],'#c3b291',2)
    block(c,12,h-28,w-24,13,rng,WARM)


def offering_wall(c, phase=0):
    """Wall-mounted candle recesses over fixed stone ledges."""
    w,h=c.size;rng=Random(1523)
    stone_face(c,12,12,w-24,h-24,rng,WARM,4)
    for cx in (w*.22,w*.5,w*.78):
        c.poly(arch_shape(cx,65,36,30,h-33),'#958772',None)
        c.poly(arch_shape(cx,65,29,23,h-38),'#36352c',None)
        for j in (-1,0,1):
            x=cx+j*13;y=h-45;hh=rng.randint(14,32)
            rect(c,x-3,y-hh,6,hh,'#bca67a')
            flame(c,x,y-hh+1,phase,height=12,width=3,offset=(cx+j*17)*.13)
        block(c,cx-39,h-37,78,17,rng,WARM)


def votive_broken_wall(c):
    w,h=c.size;rng=Random(1529)
    edge=[(13,h-13),(13,14),(w*.50,14),(w*.50,48),(w*.61,48),(w*.61,81),(w*.73,81),(w*.73,120),(w*.87,120),(w*.87,163),(w-13,163),(w-13,h-13)]
    c.poly(edge,'#403c34',None)
    d=Canvas(c.size,super_scale=c.s)
    for row,y in enumerate(range(13,h-13,27)):
        x=-22 if row%2 else 13
        while x<w:
            a=rng.randint(42,85);block(d,x+1,y+1,a-2,25,rng,WARM);x+=a
    clipped(c,d,contour_mask(c,edge));c.line(edge[2:-1],'#a39479',2)
    d=Canvas(c.size,super_scale=c.s);moss(d,edge[3:-1:2],rng,14);clipped(c,d,contour_mask(c,edge))


def riveted_strip(c,pts,width=20):
    c.line(pts,'#333833',width+4)
    c.line(pts,IRON,width)
    c.line([(x-2,y-2) for x,y in pts],'#85877a',max(1,width*.13))


def service_duct(c,kind):
    """Stationary rear-wall ironwork. All pipes have an XY centerline."""
    w,h=c.size
    paths={
        'elbow': [[(28,42),(w*.60,42),(w*.75,56),(w*.79,78),(w*.79,h-30)]],
        'manifold': [[(30,48),(w-30,48)],[(w*.27,48),(w*.27,h-28)],[(w*.73,48),(w*.73,h-28)]],
    }[kind]
    for pts in paths:
        riveted_strip(c,pts,22)
        for (x,y),(u,v) in zip(pts,pts[1:]):
            if abs(x-u)<1 or abs(y-v)<1:
                length=((u-x)**2+(v-y)**2)**.5
                for i in range(1,max(1,int(length/52))+1):
                    t=i/(max(1,int(length/52))+1);a=x+(u-x)*t;b=y+(v-y)*t
                    if x==u: rect(c,a-14,b-5,28,10,RUST);c.line([(a-14,b-5),(a+14,b-5)],'#989078',1.5)
                    else: rect(c,a-5,b-14,10,28,RUST);c.line([(a-5,b-14),(a-5,b+14)],'#989078',1.5)
    for x,y in (paths[0][0],paths[0][-1]):
        c.oval((x,y),14,14,'#484b43',None);c.oval((x,y),9,9,'#303732',None)


def service_grille(c):
    """An open rear ventilation grille, without a floor or a fake gate."""
    w,h=c.size;cx=w/2;rng=Random(1543)
    # Flat masonry border with open interior; horizontal and vertical bars.
    for x in (13,w-43):stone_face(c,x,12,30,h-24,rng,COOL,5)
    for y in (12,h-40):block(c,13,y,w-26,28,rng,COOL)
    for i in range(1,8):
        x=43+i*(w-86)/8
        rect(c,x-3,39,6,h-79,'#60695e');c.line([(x-2,40),(x-2,h-40)],'#959789',1)
    for y in (h*.35,h*.67):
        rect(c,43,y-4,w-86,8,'#51594f')
        for i in range(1,8):
            x=43+i*(w-86)/8;c.oval((x,y),2,2,'#9b967e',None)


def service_buttress(c):
    """Frontal masonry and iron straps, for the rear industrial vault."""
    w,h=c.size;rng=Random(1547)
    stone_face(c,25,22,w-50,h-44,rng,COOL,7)
    for y in (13,h-39):block(c,12,y,w-24,25,rng,PALE)
    for y in (80,176,272):
        if y+16>=h-40:continue
        rect(c,17,y,w-34,16,'#4b5048')
        c.line([(17,y+1),(w-17,y+1)],'#88877b',2)
        for x in (25,w-25):c.oval((x,y+8),3,3,'#a09275',None)


GROUPS=(
 ('watch_shield_relief',(160,210),watch_relief,'stone'),
 ('watch_slit_wall',(296,200),watch_slits,'stone'),
 ('watch_pier',(100,360),watch_pier,'stone'),
 ('offering_relief',(166,190),offering_relief,'stone'),
 ('offering_candle_wall',(348,148),offering_wall,'stone'),
 ('votive_broken_wall',(360,260),votive_broken_wall,'stone'),
 ('service_elbow',(286,290),partial(service_duct,kind='elbow'),'metal'),
 ('service_manifold',(448,230),partial(service_duct,kind='manifold'),'metal'),
 ('service_grille',(240,176),service_grille,'metal'),
 ('service_buttress',(112,392),service_buttress,'stone'),
)
ART={'fantasy_barrow_'+name:flat_art(size,painter,material) for name,size,painter,material in GROUPS}
ROLES={name:'backdrop' for name in ART}
TARGETS=targets(ART)


# The static architecture keeps its original target. Only the flame animates.
ANIMATED={'fantasy_barrow_offering_candle_wall':offering_wall}
SCENE_ASSETS={name:{'size':spec.size} for name,spec in ART.items()}
for name,painter in ANIMATED.items():
    size=ART[name].size
    SCENE_ASSETS[name].update(idle_frames=12,frame_ms=110)
    TARGETS[name]=animated_target(name,size,painter,12,110)


def source_frame(target,row,index,density=1):
    if row!='idle': raise ValueError('Expected an idle frame')
    art=ART[target]
    if target in ANIMATED:
        return painted_frame(art.size,ANIMATED[target],index,12,density),art.size
    if index!=0: raise ValueError('Static architecture has one frame')
    return art.preview_frame(density),art.size
