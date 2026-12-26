"""Front-elevation street-life and civic infrastructure kit.

All geometry is authored in logical XY. Recessed arches have real alpha
openings, not a painted perspective view. Decks and their railings are
separate cards; incidental props do not imply collision.
"""
from functools import partial
from math import sin, cos, pi
from random import Random
from ._flat_scenery_art import western_art as flat_art
from ._incidental_prop_art import targets
from .frontier_desert_biomes import rect
from .frontier_capital_layers import INK, GOLD, CREAM, IRON
from .frontier_capital_urban_routes import rail, ladder, stairs, deck

STONE='#c6aa82'; LIGHT='#e2c79d'; SHADE='#947557'; DARK='#555148'
TEAL='#486a65'; BRICK='#a5654f'


def arch(c, width=320, height=282):
    """A masonry arch with a transparent pedestrian opening at the base."""
    x0=12; x1=x0+width; y0=12; g=y0+height
    mid=(x0+x1)/2; r=width/2-45; spring=y0+height*.49
    # Continuous masonry silhouette around opening (no projected returns).
    arc=[(mid+r*cos(t),spring-r*sin(t)) for t in (pi*i/48 for i in range(49))]
    c.poly([(x0,g),(x0,y0),(x1,y0),(x1,g),(mid+r,g),*arc,(mid-r,g)],STONE,DARK,1.3)
    # Rustication and individual voussoirs, kept inside the solid face.
    for x in (x0+4,x1-40):
        for yy in range(y0+26,g-6,27):
            c.line([(x,yy),(x+34,yy)],SHADE,1.1)
    for yy in range(y0+24,int(spring-r-24),23):
        c.line([(x0+2,yy),(x1-2,yy)],SHADE,1)
    for i in range(12):
        a=pi*i/12; b=pi*(i+1)/12
        ring=[(mid+rr*cos(t),spring-rr*sin(t)) for rr,t in ((r,a),(r+16,a),(r+16,b),(r,b))]
        c.poly(ring,LIGHT if i%3 else '#d3b58c',SHADE,.9)
    for x in (mid-r-16,mid+r):
        rect(c,x,spring,x+16,g,LIGHT,SHADE,.9)
        for y in range(int(spring+22),g-4,29):c.line([(x,y),(x+16,y)],SHADE,.8)
    rect(c,x0,y0,x1,y0+14,LIGHT,DARK,1.2)
    c.line([(x0+1,y0+1),(x1-1,y0+1)],CREAM,1.5)
    # An overhead lantern hangs in the opening, above human head height.
    c.line([(mid,spring-r+2),(mid,spring-r+20)],IRON,2)
    rect(c,mid-7,spring-r+18,mid+7,spring-r+38,'#eac17b',DARK,1)
    c.line([(mid-9,spring-r+18),(mid+9,spring-r+18)],IRON,2)


def masonry_deck(c,width=1200):
    """Stone street lip and frontal anchored buttresses over exposed rock."""
    x0=12; x1=x0+width; y=18
    rect(c,x0,y,x1,y+22,STONE,DARK,1.2)
    rect(c,x0,y,x1,y+5,LIGHT,DARK,.7)
    for x in range(x0+30,x1-4,60):c.line([(x,y+6),(x,y+22)],SHADE,.9)
    # Broad, tapered load-bearing piers with true openings to the rock.
    for i in range(5):
        x=x0+(i+.5)*width/5
        pts=[(x-58,y+22),(x+58,y+22),(x+38,y+63),(x+28,y+165),(x-28,y+165),(x-38,y+63)]
        c.poly(pts,STONE,DARK,1.5)
        for yy in range(y+40,y+165,22):
            half=38 if yy<y+63 else 27
            c.line([(x-half,yy),(x+half,yy)],SHADE,.9)
        rect(c,x-31,y+153,x+31,y+165,LIGHT,DARK,1)
    rect(c,x0,y+22,x1,y+31,SHADE,DARK,.8)


def water_tank(c):
    # A flat cylindrical tank elevation, without visible top or side planes.
    x0,x1=38,202; ground=250
    for x in (51,189):
        rect(c,x-7,135,x+7,ground,'#655e51',DARK,1)
        c.line([(x-2,140),(x-2,ground-3)],'#af9a7b',2)
    for a,b in (((51,146),(189,ground-6)),((189,146),(51,ground-6))):
        c.line([a,b],DARK,7);c.line([(a[0],a[1]-1),(b[0],b[1]-1)],'#9a8b72',1.3)
    rect(c,30,128,210,143,'#806e57',DARK,1.4)
    rect(c,x0,49,x1,128,'#7c6852',DARK,1.4)
    for x in range(x0+8,x1-4,14):c.line([(x,52),(x,126)],'#554b3d',1)
    for y in (58,94,121):rect(c,x0-3,y,x1+3,y+5,'#66716b',DARK,.8)
    c.poly([(31,49),(95,20),(145,20),(209,49)],TEAL,DARK,1.2)
    c.line([(40,48),(96,23),(144,23)],'#a4b4a3',1.5)
    c.line([(186,128),(186,202),(207,202),(207,246)],IRON,5)
    for y in (160,196,232):rect(c,181,y,191,y+4,'#a9a08b',DARK,.6)


def planter(c,variant=0):
    rng=Random(91+variant);g=108
    rect(c,13,72,107,82,'#c8a575',DARK,1.1)
    c.poly([(18,82),(102,82),(94,g),(26,g)],'#b4865c',DARK,1.2)
    c.line([(24,87),(96,87)],'#e0ba86',1.3)
    for i in range(16):
        x=rng.uniform(24,96);y=rng.uniform(21,67);dx=rng.uniform(-13,13)
        c.line([(x,74),(x+dx,y)],'#536e4b',3)
        c.oval((x+dx,y),5,9,'#829760' if i%2 else '#526d4c',None,angle=dx*3)
        if variant==1 and i%3==0:
            for a in range(5):c.disk((x+dx+4*cos(a*2*pi/5),y+4*sin(a*2*pi/5)),2.9,'#e5c17d',None)
            c.disk((x+dx,y),2,'#b1754e',None)


def bench(c):
    g=88
    for x in (24,126):
        c.line([(x,43),(x,84)],IRON,5);c.line([(x-6,84),(x+7,84)],DARK,4)
    for y in (24,37,50):rect(c,12,y,138,y+8,'#b18b5f',DARK,.9)
    rect(c,10,62,140,70,'#bc9467',DARK,1)
    c.line([(12,63),(138,63)],CREAM,1)
    for x in (24,126):c.line([(x,23),(x,62)],IRON,3)


def crate_stack(c):
    for x,y,w,h in ((12,63,67,44),(78,75,54,32),(25,21,57,42)):
        rect(c,x,y,x+w,y+h,'#a47c50',DARK,1.1)
        for yy in range(y+8,y+h,9):c.line([(x+1,yy),(x+w-1,yy)],'#75583c',.8)
        for xx in (x+4,x+w-7):rect(c,xx,y+3,xx+4,y+h-3,'#c2a074',DARK,.6)
        c.line([(x+5,y+h-4),(x+w-5,y+4)],'#c6a172',3)
    rect(c,10,107,136,111,'#685543',DARK,.6)


def pipe_run(c,height=420):
    # A continuous exposed service pipe. No collision or platform implied.
    pts=[(18,15),(72,15),(72,height-45),(25,height-45),(25,height-12)]
    c.line(pts,'#434b49',14);c.line([(x-2,y-2) for x,y in pts],'#777e71',3)
    for y in range(55,height-50,85):
        rect(c,62,y,82,y+7,'#988c78',DARK,1)
        c.disk((65,y+3),1.5,CREAM,None)
    for x,y in ((45,15),(45,height-45),(72,35)):
        rect(c,x-4,y-9,x+4,y+9,'#788078',DARK,.8)


def shade_awning(c):
    # A hanging frontal fabric valance, no horizontal cloth surface.
    w,h=c.size;g=h-12
    for x in (14,w-14):
        c.line([(x,21),(x,g)],IRON,5);c.disk((x,21),3,GOLD,DARK,.6)
    pts=[(14+(w-28)*i/32,22+18*sin(pi*i/32)) for i in range(33)]
    c.poly(pts+[(x,y+48+4*sin(i*pi/8)) for i,(x,y) in reversed(list(enumerate(pts)))],'#d9bb89','#967a54',1.2)
    for i,(x,y) in enumerate(pts[2:-1:5]):c.line([(x,y+5),(x-2,y+41)],'#b49a72',1)
    for x in (14,w-14):rect(c,x-5,g-7,x+5,g,'#7b7766',DARK,.8)



def covered_deck(c, length):
    # The first bay sits directly on the masonry arch. Brackets there would
    # cross the open passage; retain them only on the solid building frontage.
    x0=12;x1=x0+length;y=18
    rect(c,x0,y,x1,y+17,'#9d7751',DARK,1.5)
    rect(c,x0,y,x1,y+4,STONE,INK,.7)
    rect(c,x0,y+17,x1,y+24,'#495556',DARK,1.1)
    c.line([(x0+1,y+1),(x1-1,y+1)],CREAM,1.2)
    for x in range(x0+15,x1-7,34):
        c.line([(x,y+5),(x,y+16)],'#6e523c',.85)
        c.disk((x-6,y+20),1.5,'#c5b49a',DARK,.5)
    from math import ceil
    n=ceil(length/138)
    for i in range(n):
        a=x0+length*i/n+8;b=x0+length*(i+1)/n-8
        if a < x0+390:continue
        p=(a,y+28);q=(b,y+28);r=((a+b)/2,y+91)
        for u in (p,q):
            c.line([u,r],DARK,7);c.line([(u[0],u[1]-1),(r[0],r[1]-1)],'#85958e',1.6)
        rect(c,r[0]-8,r[1]-6,r[0]+8,r[1]+6,'#495556',DARK,1)
        c.disk(r,2.4,'#beaa8f',DARK,.6)


def balcony_greenery(c,seed=0):
    # Hanging window box and trailing leaves, frontal and nonstructural.
    rng=Random(1200+seed)
    rect(c,13,32,113,52,'#906b46',DARK,1.1)
    rect(c,9,28,117,35,'#c09c6b',DARK,1)
    for x in range(20,111,11):
        y=rng.randrange(10,26)
        c.line([(x,30),(x+rng.randrange(-5,6),y)],'#486747',2.2)
        c.oval((x,y),4.5,6.5,'#739153',None)
        if x%3==0:c.disk((x,y-2),3.5,'#d4b876',None)
    for i,x in enumerate((24,44,78,96)):
        end=rng.randrange(70,113)
        pts=[(x+5*sin(y*.14+i),y) for y in range(49,end,4)]
        c.line(pts,'#52784a',2.2)
        for j,(xx,yy) in enumerate(pts[1::2]):
            d=-1 if j%2==0 else 1
            c.oval((xx+5*d,yy),5.8,3.3,'#849657' if j%3 else '#547549',None,angle=d*35)

ART={
    'frontier_life_arch_320':flat_art((344,306),partial(arch,width=320,height=282),'stone'),
    'frontier_life_arch_300':flat_art((324,306),partial(arch,width=300,height=282),'stone'),
    'frontier_life_masonry_deck':flat_art((1224,202),masonry_deck,'stone'),
    'frontier_life_water_tank':flat_art((240,266),water_tank,'wood'),
    'frontier_life_planter_0':flat_art((120,120),partial(planter,variant=0),'wood'),
    'frontier_life_planter_1':flat_art((120,120),partial(planter,variant=1),'wood'),
    'frontier_life_bench':flat_art((150,100),bench,'wood'),
    'frontier_life_crates':flat_art((148,124),crate_stack,'wood'),
    'frontier_life_pipe_420':flat_art((100,432),pipe_run,'metal'),
    'frontier_life_shade':flat_art((280,260),shade_awning,'cloth'),
}
for w in (100,120,180,200,240,300,360,440,480,540,580,620,680,760,840,1200):
    ART[f'frontier_life_rail_{w}']=flat_art((w+24,112),partial(rail,length=w),'metal')
for h in (282,345,437,514,746,978,880,920):
    ART[f'frontier_life_ladder_{h}']=flat_art((64,h+24),partial(ladder,height=h),'metal')
for n in (400,440):
    for up in (True,False):
        ART[f'frontier_life_stair_{n}_232_{"up" if up else "down"}']=flat_art((n+24,418),partial(stairs,length=n,rise=232,up=up),'metal')
for n in (760,):
    ART[f'frontier_life_deck_{n}']=flat_art((n+24,126),partial(deck,length=n),'metal')
for n in (840,880):
    ART[f'frontier_life_covered_deck_{n}']=flat_art((n+24,126),partial(covered_deck,length=n),'metal')
for n in (0,1):
    ART[f'frontier_life_balcony_greenery_{n}']=flat_art((126,130),partial(balcony_greenery,seed=n),'wood')
ROLES={k:'middle' for k in ART}
TARGETS=targets(ART)
