"""Flat elevation kit for a settlement on an enormous Western mesa.

The authored walk line of the summit is y=70; every rail, landing, and
cable assembly uses the local coordinates below. No projected deck tops.
"""
from functools import partial
from math import sin, pi
from random import Random

from PIL import ImageFilter

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask
from .frontier_desert_biomes import rect, steel_beam, rock_face, SANDSTONE
from .frontier_landscape_layers import LETTERS

INK='#49362d'; WOOD='#835b42'; CREAM='#e4c698'; TEAL='#5e7b78'
IRON='#555e60'; RUST='#a46545'; DARK='#3f4746'; GOLD='#cfa36a'

SUMMIT=(100,1580,70)
# A massive continuous cap, with undercut strata and erosion at the rim.
PROFILE=[(15,850),(34,780),(29,716),(50,650),(43,585),(63,537),
 (61,475),(80,425),(72,371),(94,319),(86,264),(105,214),
 (93,178),(111,124),(100,70),(1580,70),(1604,77),(1619,110),(1614,146),
 (1639,175),(1650,218),(1631,230),(1639,260),(1662,282),(1656,316),
 (1685,340),(1685,358),(1651,358),(1667,390),(1684,423),(1694,466),
 (1712,484),(1698,507),(1709,547),(1740,578),(1733,611),(1762,644),
 (1755,678),(1778,719),(1786,772),(1786,850)]


def plateau(c):
    w,h=c.size
    rock_face(c,PROFILE,1379,SANDSTONE)
    shape=PROFILE+[(PROFILE[-1][0],h-14),(PROFILE[0][0],h-14)]
    d=Canvas(c.size,super_scale=c.s); rng=Random(203)
    # Persistent mineral beds, overhangs and granular caprock, not cuboid faces.
    for j,(y,thick,col) in enumerate(((78,17,'#d6a16b'),(124,12,'#92513f'),
            (228,9,'#edbd86'),(313,17,'#8f5041'),(427,21,'#d29d6a'),
            (556,13,'#874c3a'),(694,16,'#dbac78'))):
        p=[(13+i*(w-26)/110,y+3*sin(i*.22+j)+2*sin(i*.73+j)) for i in range(111)]
        d.poly(p+[(x,yy+thick+2*sin(i*.3)) for i,(x,yy) in reversed(list(enumerate(p)))],col,None)
        d.line(p,'#e0b27e',.8)
    # Broken vertical erosion scars; concentrated at the exposed rim.
    for j in range(17):
        x=rng.uniform(100,w-45); y=rng.uniform(82,420); drift=rng.uniform(-42,42)
        p=[(x+drift*t+7*sin(t*9+j),y+(h-20-y)*t) for t in (i/28 for i in range(29))]
        d.line(p,(93,51,37,90),rng.uniform(1.8,5)); d.line([(a+3,b) for a,b in p],(240,183,119,70),1.7)
        for k in (7,15,22):
            a,b=p[k]; d.line([(a,b),(a-8,b+12),(a-12,b+22)],'#986047',1.1)
    # Broad broken weathering patches and shorter branching fracture systems.
    wash=Canvas(c.size,super_scale=c.s)
    for k in range(48):
        x=rng.uniform(45,w-30);y=rng.uniform(80,h-30)
        wash.oval((x,y),rng.uniform(22,105),rng.uniform(12,44),rng.choice(((85,45,37,30),(243,187,120,27),(109,60,43,24))),None,angle=rng.uniform(-18,18))
    wash.image=wash.image.filter(ImageFilter.GaussianBlur(6*c.s))
    d.image.alpha_composite(wash.image)
    for k in range(75):
        x=rng.uniform(95,w-30);y=rng.uniform(105,h-70); span=rng.uniform(9,57)
        q=[(x,y),(x+3,y+span*.27),(x-4,y+span*.53),(x+5,y+span)]
        d.line(q,'#84543f',rng.uniform(.7,1.6));d.line([(a+1.8,b) for a,b in q],'#d8a878',.7)
    for x in range(104,1580,19):
        y=74+rng.uniform(0,5); d.line([(x,y),(x+3,y+6),(x+1,y+10)],'#9a6246',.8)
    clipped(c,d,contour_mask(c,shape)); c.line([(100,70),(1580,70)],'#edc18b',2)


def text(c,label,cx,y,width,unit=3):
    unit=min(unit,(width-10)/(5.4*len(label)))
    left=cx-unit*(5.4*len(label)-1.4)/2
    for i,ch in enumerate(label):
        for path in LETTERS.get(ch,[]):
            c.line([(left+(5.4*i+a)*unit,y+b*unit) for a,b in path],CREAM,max(.8,unit*.48))


def plank_wall(c,x0,y0,x1,y1,color,seed):
    rect(c,x0,y0,x1,y1,color,INK,1.5); rng=Random(seed)
    for y in range(int(y0)+8,int(y1),9):
        c.line([(x0+2,y),(x1-2,y)],'#624c3b',.85)
        c.line([(x0+2,y+1.4),(x1-2,y+1.4)],'#bda17e',.7)
        for x in range(int(x0)+20+rng.randrange(15),int(x1)-10,48):
            c.line([(x,y-7),(x,y)],'#6e5541',.7)
            c.disk((x+2,y-3),.6,INK,None)
    for _ in range(36):
        x=rng.uniform(x0+4,x1-13);y=rng.uniform(y0+5,y1-4)
        c.line([(x,y),(x+rng.uniform(2,9),y+.3)],'#b38b65',.6)


def trim(c,x0,y0,x1,y1):
    rect(c,x0,y0,x1,y1,WOOD,INK,1.1);c.line([(x0+1,y0+1),(x1-1,y0+1)],CREAM,1.2)


def window(c,x,y,w,h):
    rect(c,x-3,y-3,x+w+3,y+h+3,CREAM,INK,1.2)
    rect(c,x,y,x+w,y+h,'#395957',INK,.9)
    rect(c,x+2,y+2,x+w-2,y+h*.34,'#819c93')
    c.line([(x+w/2,y),(x+w/2,y+h)],CREAM,1.6)
    c.line([(x,y+h*.48),(x+w,y+h*.48)],CREAM,1.4)
    trim(c,x-5,y+h+3,x+w+5,y+h+7)


def station(c):
    w,h=c.size; g=h-14
    # Broad railway depot: gabled central hall, ticket hatch and baggage wing.
    plank_wall(c,20,82,w-20,g,'#a57d55',371)
    plank_wall(c,110,51,w-110,g,'#b38c60',372)
    for x in (22,109,w-110,w-24):trim(c,x-3,84 if x in (22,w-24) else 54,x+5,g)
    for x0,x1,y in ((15,114,83),(w-114,w-15,83),(100,w-100,55)):
        trim(c,x0,y-8,x1,y+5)
        for x in range(x0+7,x1-4,15): rect(c,x,y+5,x+4,y+11,'#806044')
    c.poly([(107,51),(w/2,14),(w-107,51)],TEAL,INK,1.6)
    c.line([(107,51),(w/2,14),(w-107,51)],CREAM,2.2)
    c.disk((w/2,39),11,INK,None);c.disk((w/2,39),8,'#e1c28d',None)
    c.line([(w/2,32),(w/2,39),(w/2+5,42)],INK,1.3)
    rect(c,128,65,w-128,89,'#4e655f',CREAM,1.8)
    text(c,'HALFWAY SIDING',w/2,70,w-266,2.5)
    for x in (35,133,w-173,w-75):window(c,x,109,37,42)
    rect(c,w/2-36,114,w/2+36,g,'#32403c',CREAM,2)
    rect(c,w/2-30,119,w/2-2,g-3,'#5d7369',INK,1)
    rect(c,w/2+2,119,w/2+30,g-3,'#5d7369',INK,1)
    for x in (w/2-25,w/2+7):rect(c,x,124,x+18,145,'#8aaba4',INK,.9)
    for x in (w/2-6,w/2+6):c.disk((x,159),2,GOLD,INK,.6)
    # Ticket hatch and counter, separate waiting bench.
    trim(c,181,151,232,158);rect(c,184,112,229,151,'#38483e',CREAM,1)
    for x in range(188,228,6):c.line([(x,114),(x,137)],GOLD,.8)
    trim(c,31,g-15,92,g-10)
    for x in (37,86):trim(c,x,g-10,x+3,g)
    trim(c,13,g-2,w-13,g+4)


def freight_shed(c):
    w,h=c.size;g=h-14
    plank_wall(c,19,38,w-19,g,'#807265',386)
    trim(c,13,27,w-13,41);c.line([(14,27),(w-14,27)],CREAM,1.7)
    for x in (25,w-25):trim(c,x-3,42,x+3,g)
    for x in (39,143):
        rect(c,x,60,x+83,g,'#54483b',CREAM,2)
        for k in range(1,7):c.line([(x+k*11,63),(x+k*11,g-1)],'#9b8263',1)
        c.line([(x+4,g-3),(x+79,64)],'#b39873',4)
    rect(c,55,44,w-55,59,'#40504c',CREAM,1.0)
    text(c,'FREIGHT',w/2,46,w-120,1.7)
    trim(c,13,g-2,w-13,g+4)


def rail_apron(c):
    w,h=c.size
    rect(c,10,18,w-10,29,IRON,INK,1.3); c.line([(11,18),(w-11,18)],CREAM,1.4)
    for x in range(14,w-18,22):rect(c,x,30,x+9,39,WOOD,INK,.8)
    rect(c,10,40,w-10,50,RUST,INK,1.2)
    for x in range(22,w-15,28):c.bolt((x,45),1.6,'#b4b9ad')


def landing(c):
    w,h=c.size; x0,x1=14,w-14;y=44
    for x in (37,w-37):
        steel_beam(c,(x,y+12),(x,99),6)
        steel_beam(c,(x,99),(w/2,y+12),5)
        c.box((x,100),7,6,IRON,INK,1,r=1);c.bolt((x,100),2.2)
    rect(c,x0,y,x1,y+13,WOOD,INK,1.6);c.line([(x0+1,y),(x1-1,y)],CREAM,1.6)
    for x in range(18,w-17,22):c.line([(x,y+3),(x,y+12)],INK,.9)
    for x in (x0+6,x1-6):steel_beam(c,(x,17),(x,y),3)
    steel_beam(c,(x0+6,17),(x1-6,17),3)
    c.line([(x0+6,31),(x1-6,31)],IRON,1.4)


def freight_lift(c):
    """One stationary frame of a cable hoist with a cage and guide rails."""
    w,h=c.size; mid=w/2; top=22;deck=492
    # Headframe anchored to the summit. The two guides and hoist rope continue
    # to the station at the bottom, rather than ending in empty space.
    for x in (36,w-36):
        steel_beam(c,(x,120),(mid+(x-mid)*.45,top),10)
        steel_beam(c,(x,120),(x,h-18),5)
        for y in range(168,h-25,92):
            c.box((x,y),8,5,IRON,INK,1,r=1);c.bolt((x,y),2)
    steel_beam(c,(mid-33,top),(mid+33,top),9)
    steel_beam(c,(36,120),(w-36,120),12)
    steel_beam(c,(36,120),(mid+33,top),5)
    steel_beam(c,(w-36,120),(mid-33,top),5)
    for x in (mid-28,mid+28):
        c.disk((x,top+9),13,IRON,INK,1.6);c.disk((x,top+9),5,GOLD,INK,1.0)
        c.line([(x,top+22),(x,deck-54)],'#534b43',2.1)
        c.line([(x+1,top+22),(x+1,deck-54)],'#b9a282',.8)
    # Cage front, open lattice so the cliff remains visible through it.
    for x in (32,w-32):steel_beam(c,(x,deck-65),(x,deck),5)
    steel_beam(c,(32,deck-65),(w-32,deck-65),5)
    for x in range(42,w-38,19):c.line([(x,deck-59),(x,deck-5)],'#89918a',1.2)
    for y in range(deck-52,deck-7,12):c.line([(38,y),(w-38,y)],'#89918a',1.0)
    rect(c,23,deck,w-23,deck+13,WOOD,INK,1.6)
    c.line([(24,deck),(w-24,deck)],CREAM,2)
    for x in (38,w-38):c.bolt((x,deck+7),3)
    steel_beam(c,(25,deck+15),(mid,deck+36),5);steel_beam(c,(w-25,deck+15),(mid,deck+36),5)
    # Terminal at the foot of the descent.
    steel_beam(c,(22,h-18),(w-22,h-18),8)


def cargo(c):
    for x,y,w,h in ((15,34,39,41),(54,45,35,30),(89,28,42,47)):
        rect(c,x,y,x+w,y+h,WOOD,INK,1.2)
        for i in range(1,4):c.line([(x+i*w/4,y+2),(x+i*w/4,y+h-2)],'#b5946a',.9)
        c.line([(x+2,y+h-2),(x+w-2,y+2)],CREAM,2.2)
        for xx in (x+4,x+w-4):c.disk((xx,y+4),1,INK,None)
    c.disk((153,55),21,'#8d7659',INK,1.3)
    for r in (15,10,5):c.disk((153,55),r,'#8d7659',INK,1)
    c.disk((153,55),2,INK,None)


def adit(c):
    w,h=c.size; g=h-12
    # Frontal blasted opening with lintel and timber props.
    q=[(17,g),(16,61),(29,37),(52,23),(89,17),(124,24),(143,44),(153,70),(153,g)]
    c.poly(q,'#81513d',INK,1.5)
    c.poly([(28,g),(28,64),(40,44),(62,33),(87,29),(116,35),(135,53),(141,g)],'#42302a',None)
    c.line(q[1:-1],'#d4a06d',2.2)
    for x in (31,137):
        c.line([(x,g),(x+(-1 if x>80 else 1)*5,49)],INK,10)
        c.line([(x-2,g),(x+(-1 if x>80 else 1)*5-2,49)],CREAM,2)
    trim(c,28,42,140,52)
    rect(c,65,20,108,37,TEAL,CREAM,1);text(c,'MINE',86.5,23,40,1.5)
    c.line([(26,g),(146,g)],'#e6bc87',1.8)


def ladder(c):
    w,h=c.size
    for x in (13,w-13):
        c.line([(x,10),(x,h-10)],INK,5);c.line([(x-1,12),(x-1,h-12)],CREAM,1)
    for y in range(18,h-12,14):
        c.line([(13,y),(w-13,y)],INK,3.2);c.line([(14,y-1),(w-14,y-1)],CREAM,.9)


def coupling(c):
    steel_beam(c,(10,18),(49,18),5)
    for x in (13,46):
        c.disk((x,18),4,IRON,INK,1)


GROUPS=(
 ('city_plateau',(1800,880),plateau,'stone'),
 ('station',(410,205),station,'wood'),
 ('freight_shed',(270,166),freight_shed,'wood'),
 ('rail_apron',(600,65),rail_apron,'metal'),
 ('landing',(230,115),landing,'wood'),
 ('freight_lift',(190,720),freight_lift,'metal'),
 ('cargo',(184,90),cargo,'wood'),
 ('coupling',(60,36),coupling,'metal'),
 ('adit',(170,138),adit,'stone'),
 ('ladder',(43,232),ladder,'wood'),
)
ART={f'frontier_mesa_town_{name}':flat_art(size,fn,material) for name,size,fn,material in GROUPS}
ROLES={name:'terrain' if name.endswith('plateau') else 'middle' for name in ART}
TARGETS=targets(ART)
