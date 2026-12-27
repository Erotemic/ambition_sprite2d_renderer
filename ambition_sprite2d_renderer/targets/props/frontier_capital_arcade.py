"""Full-size, party-wall commercial blocks and cliffside masonry arcades.

Painted front elevations only. Door and roof coordinates are shared by the
scene authoring code; no side faces, projected paving or roof-top textures.
Each frontage, arch, railing and stair is an independent target.
"""
from functools import partial
from math import ceil, cos, sin, pi
from random import Random
from ._flat_scenery_art import western_art as flat_art
from ._district_props import targets as piece_targets
from ._incidental_prop_art import targets
from .frontier_desert_biomes import rect
from .frontier_capital_street_scale import DOOR_HEIGHT, DOOR_WIDTH, GROUND_FLOOR, UPPER_FLOOR, street_doors, tone_of
from .frontier_capital_urban_routes import rail, ladder, stairs, deck
from .frontier_capital_street_life import planter, balcony_greenery

INK='#594436'; IRON='#45585a'; LIGHT='#e4c498'; GOLD='#e5b96f'
# width, floors, wall, trim, roof/paint, mortar; all have one public entry.
FRONTAGES={
    'grocer': (480,2,'#ad6e53','#dfbd8d','#456965','#80543f'),
    'clothier': (540,2,'#c3a17a','#e9d1a5','#52736f','#967858'),
    'lodging': (620,3,'#b27255','#e5c091','#3e6360','#875341'),
    'masonry_house': (500,3,'#bba28a','#e7cba3','#416361','#8e7860'),
    'metal_shop': (490,2,'#9d8c78','#d7bb91','#486765','#766754'),
    'corner_store': (420,2,'#b36c50','#e7c498','#5c6d61','#87513f'),
}


def size(name):
    w,n,*_=FRONTAGES[name]
    return w, 336+(n-1)*UPPER_FLOOR


def door_spec(name):
    w,h=size(name);g=h-12
    return (w/2-DOOR_WIDTH/2,g-DOOR_HEIGHT,w/2+DOOR_WIDTH/2,g)


def roof_spec(name):
    w,h=size(name);n=FRONTAGES[name][1]
    return 10,w-10,h-12-GROUND_FLOOR-(n-1)*UPPER_FLOOR-14


def arch_head(x,y,w,h):
    # Shape begins at the lower left, runs around a semicircular crown.
    r=w/2; cy=y+r
    return [(x,y+h),(x,cy)]+[(x+r+r*cos(t),cy-r*sin(t)) for t in (pi-i*pi/28 for i in range(29))]+[(x+w,y+h)]


def pane(c,x,y,w,h,trim,shade,lit,arched=False,shop=False,kind=0):
    x0=x-8; x1=x+w+8
    if arched:
        c.poly(arch_head(x0,y-9,w+16,h+15),trim,INK,1.1)
        c.poly(arch_head(x,y,w,h), '#a87242' if lit else '#344d4e',INK,1.25)
        c.poly(arch_head(x+5,y+6,w-10,h*.54), '#edbd76' if lit else '#668984',None)
    else:
        rect(c,x0,y-9,x1,y+h+7,trim,INK,1.1)
        rect(c,x,y,x+w,y+h,'#a87242' if lit else '#344d4e',INK,1.2)
        rect(c,x+4,y+4,x+w-4,y+h*.51,'#eabb73' if lit else '#71938b')
    # Window interior silhouettes, bounded inside the flat glazing.
    if shop:
        for sy in (y+h*.45,y+h*.77):
            c.line([(x+5,sy),(x+w-5,sy)],'#74553f',2.3)
            for j in range(4):
                xx=x+8+j*(w-16)/4; bh=11+((j+kind)%3)*6; bw=max(5,(w-25)/5)
                col=('#c29863','#8a9a79','#d6b98b','#a06d4b')[(j+kind)%4]
                if kind==1:
                    rect(c,xx,sy-bh,xx+bw,sy-2,col,INK,.6)
                    for k in (3,7):c.line([(xx+1,sy-k),(xx+bw-1,sy-k)],trim,.7)
                else:
                    rect(c,xx,sy-bh,xx+bw,sy-2,col,INK,.6)
                    c.line([(xx+2,sy-bh+2),(xx+2,sy-3)],LIGHT,.8)
    else:
        for xx in (x+5,x+w-15):
            c.poly([(xx,y+max(5,w*.25 if arched else 5)),(xx+10,y+max(5,w*.25 if arched else 5)),(xx+8,y+h-9),(xx,y+h-4)],'#a88059' if lit else '#456462',None)
    c.line([(x+w/2,y+5),(x+w/2,y+h-2)],trim,2.2)
    c.line([(x+2,y+h*.51),(x+w-2,y+h*.51)],trim,2)
    rect(c,x-12,y+h+3,x+w+12,y+h+11,trim,INK,1)
    c.line([(x-10,y+h+4),(x+w+10,y+h+4)],LIGHT,1.3)


def sconce(c,x,y):
    c.line([(x,y-12),(x+7,y-12),(x+7,y+3)],IRON,3)
    c.poly([(x-1,y+3),(x+15,y+3),(x+12,y+25),(x+2,y+25)],GOLD,INK,1)
    c.line([(x+7,y+5),(x+7,y+23)],'#b58e54',1)
    c.line([(x-3,y+3),(x+17,y+3)],IRON,2.4)
    c.line([(x,y+25),(x+14,y+25)],IRON,2.4)


def awning(c,x,y,w,paint):
    # Vertical fabric valance; no sloped top surface is baked into the art.
    rect(c,x,y-4,x+w,y+2,'#765e49',INK,1)
    n=max(5,round(w/23))
    for j in range(n):
        a=x+w*j/n;b=x+w*(j+1)/n
        c.poly([(a,y),(b,y),(b,y+24),(b-3,y+30),(a+3,y+30),(a,y+24)],paint if j%2==0 else '#e7caa0',INK,.65)
        c.line([(a+2,y+3),(a+2,y+21)],'#b69775',.7)


def facade(c,name):
    w,h=size(name);_,stories,wall,trim,paint,mortar=FRONTAGES[name];g=h-12
    top=g-GROUND_FLOOR-(stories-1)*UPPER_FLOOR
    rng=Random(1900+sum(map(ord,name)))
    x0=15;x1=w-15
    rect(c,x0,top,x1,g,wall,INK,1.3)
    # Individual brick/ashlar courses rather than repeating a tiled image.
    step=17 if name in ('grocer','lodging','corner_store') else 27
    span=42 if step==17 else 72
    for j,y in enumerate(range(top+step,g-10,step)):
        c.line([(x0+2,y),(x1-2,y)],mortar,.7)
        for x in range(x0+8+(j%2)*span//2,x1-4,span):
            c.line([(x,y-step+1),(x,y)],mortar,.8)
            if rng.random()<.24 and x+span-5<x1:
                rect(c,x+2,y-step+3,x+span-4,y-2,tone_of(wall,'#f0c8a0',.30) if rng.random()<.7 else tone_of(wall,'#5a3430',.22))
    for x in (x0+2,x1-18):
        rect(c,x,top+9,x+16,g-17,trim,mortar,.75)
        for y in range(top+35,g-17,31):c.line([(x,y),(x+16,y)],mortar,.9)
    # Continuous cornice line and distinct ornament beneath it. All buildings
    # share a flat walkable roof cap, not a perspective roof polygon.
    rect(c,10,top-14,w-10,top+8,paint,INK,1.6)
    rect(c,10,top-14,w-10,top-8,trim,INK,.8)
    rect(c,13,top+8,w-13,top+16,trim,INK,.9)
    for x in range(26,w-26,29 if stories==2 else 36):
        rect(c,x,top+16,x+11,top+25,mortar,INK,.6)
        c.line([(x+2,top+17),(x+2,top+23)],trim,1)
    # Upper floors: larger windows, arched lintels on selected frontages,
    # narrow shutters, lintel blocks, and restrained window-box vegetation.
    for f in range(stories-1):
        b=g-GROUND_FLOOR-f*UPPER_FLOOR
        rect(c,x0,b-5,x1,b+8,mortar,INK,.8)
        rect(c,x0,b-5,x1,b-1,trim,None)
        n=3 if w>=530 else 2
        for j in range(n):
            cx=(j+.5)*w/n; ww=100 if n==3 else 106; yy=b-177
            arched=name in ('lodging','masonry_house')
            pane(c,cx-ww/2,yy,ww,129,trim,mortar,(f+j+len(name))%4!=0,arched=arched)
            if name in ('grocer','corner_store'):
                for x in (cx-ww/2-18,cx+ww/2+8):
                    rect(c,x,yy+3,x+10,yy+126,paint,INK,.7)
                    for z in range(int(yy+11),int(yy+123),12):c.line([(x+1,z),(x+9,z)],'#91a196',.65)
            if (j+f)%3==0 and name!='metal_shop':
                rect(c,cx-43,b-32,cx+43,b-19,'#805c42',INK,.8)
                for i in range(9):
                    x=cx-38+i*9;y=b-35-rng.randrange(2,11)
                    c.line([(x,b-32),(x+rng.randrange(-5,6),y)],'#516b4a',3)
                    c.disk((x,y),3.2,'#a4ad69' if i%3 else '#e0b56c',None)
        if name=='masonry_house':
            c.line([(x0+20,b-194),(x1-20,b-194)],trim,2)
    # Ground-level storefront, one actual human-scale entrance. The two
    # adjacent display windows never resemble doors.
    l,t,r,b=door_spec(name)
    rect(c,l-12,t-12,r+12,b,trim,INK,1.2)
    rect(c,l,t,r,b,'#294448',INK,1.6)
    rect(c,l+7,t+7,r-7,t+52,'#87a39a',INK,1)
    c.line([((l+r)/2,t+8),((l+r)/2,t+51)],trim,1.8)
    rect(c,l+7,t+61,r-7,b-7,paint,INK,1.1)
    c.line([((l+r)/2,t+62),((l+r)/2,b-6)],INK,2)
    for x in (l+13,(l+r)/2+5):
        rect(c,x,t+75,x+37,b-20,paint,INK,.85)
        c.line([(x+3,t+78),(x+34,t+78)],'#8c9e91',1)
    for x in ((l+r)/2-8,(l+r)/2+8):c.disk((x,b-94),3.4,GOLD,INK,.8)
    rect(c,l-13,b-5,r+13,b,trim,INK,.9)
    for side in (0,1):
        available=(w-DOOR_WIDTH)/2-49;ww=min(142,available-14)
        xx=30 if side==0 else w-30-ww
        pane(c,xx,g-179,ww,126,trim,mortar,True,shop=name!='masonry_house',kind=list(FRONTAGES).index(name))
        if name in ('grocer','clothier','corner_store'):
            awning(c,xx-10,g-213,ww+20,paint if name!='corner_store' else '#ad624c')
    # Small blank trade plaque, wall lamps, wall drain and a repaired plinth.
    rect(c,w/2-47,g-254,w/2+47,g-234,paint,INK,.9)
    c.line([(w/2-42,g-250),(w/2+42,g-250)],trim,1)
    c.disk((w/2,g-244),5,trim,INK,.6)
    for x in (l-31,r+18):sconce(c,x,g-175)
    px=w-25
    c.line([(px,top+25),(px,g-37),(px-9,g-29)],IRON,5)
    c.line([(px-1,top+27),(px-1,g-38)],'#9da49a',1.1)
    for yy in range(top+55,g-38,123):rect(c,px-5,yy,px+5,yy+6,trim,INK,.65)
    rect(c,x0,g-14,x1,g,mortar,INK,.8)
    rect(c,l-13,b-5,r+13,b,trim,INK,.9)


ARCH_WIDTH=340
ARCH_HEIGHT=514


def arcade(c):
    x0=12;x1=x0+ARCH_WIDTH;y0=12;g=y0+ARCH_HEIGHT;mid=(x0+x1)/2
    # A true alpha opening with a tall pedestrian clearance. The spandrel
    # above is solid; decorative upper windows are glazing, not doors.
    r=117;spring=g-216
    arc=[(mid+r*cos(t),spring-r*sin(t)) for t in (pi*i/48 for i in range(49))]
    c.poly([(x0,g),(x0,y0),(x1,y0),(x1,g),(mid+r,g),*arc,(mid-r,g)],'#bea17a',INK,1.4)
    for yy in range(y0+24,int(spring-r-24),23):
        c.line([(x0+1,yy),(x1-1,yy)],'#947457',.9)
        for x in range(x0+32+(yy//23%2)*25,x1-4,57):c.line([(x,yy-22),(x,yy)],'#947457',.8)
    for x in (x0+3,x1-46):
        for yy in range(int(spring-r+5),g-5,29):c.line([(x,yy),(x+43,yy)],'#937357',1.1)
    for j in range(16):
        a=pi*j/16;b=pi*(j+1)/16
        c.poly([(mid+rr*cos(t),spring-rr*sin(t)) for rr,t in ((r,a),(r+22,a),(r+22,b),(r,b))],LIGHT if j%3 else '#cbaa80',INK,.8)
    for x in (mid-r-22,mid+r):
        rect(c,x,spring,x+22,g,LIGHT,INK,.9)
        for yy in range(int(spring+25),g-3,29):c.line([(x,yy),(x+22,yy)],'#a2805f',.9)
    # Narrow glazed clerestory is fully above the arch.
    for cx in (mid-80,mid,mid+80):
        pane(c,cx-26,y0+31,52,75,LIGHT,'#98765a',False)
    rect(c,x0,y0,x1,y0+14,LIGHT,INK,1.1)
    c.line([(x0+1,y0+1),(x1-1,y0+1)],'#f0d4a7',1.5)
    # Lantern floats in the opening only above the walkable head clearance.
    c.line([(mid,spring-r+2),(mid,spring-r+24)],IRON,2)
    rect(c,mid-9,spring-r+22,mid+9,spring-r+45,GOLD,INK,1)
    c.line([(mid-11,spring-r+22),(mid+11,spring-r+22)],IRON,2)


def recess(c):
    # A separate frontal rear wall, not a perspective tunnel illustration.
    w,h=c.size
    rect(c,12,12,w-12,h-12,'#66574a')
    for j,y in enumerate(range(35,h-15,25)):
        c.line([(13,y),(w-13,y)],'#584c42',1)
        for x in range(35+(j%2)*29,w-14,58):c.line([(x,y-24),(x,y)],'#584c42',.7)
    c.line([(14,h-24),(w-14,h-24)],'#9f835f',2)


def retaining(c,length):
    # Frontal retaining masonry; no exposed top plane. The top is the
    # street contact, while solid rock behind it supplies the cliff.
    x0=12;x1=x0+length;y0=18;g=238
    rect(c,x0,y0,x1,g,'#ad8a65',INK,1.1)
    for j,y in enumerate(range(y0+24,g-8,26)):
        c.line([(x0+1,y),(x1-1,y)],'#85694f',1)
        for x in range(x0+30+(j%2)*41,x1-4,82):c.line([(x,y-24),(x,y)],'#85694f',.85)
    for x in range(x0+22,x1-35,286):
        c.poly([(x-10,y0+18),(x+32,y0+18),(x+28,g),(x-6,g)],'#c2a27b','#846b51',1)
        for yy in range(y0+42,g-3,28):c.line([(x-6,yy),(x+28,yy)],'#937456',.8)
    rect(c,x0,y0,x1,y0+17,LIGHT,INK,1.2)
    c.line([(x0+1,y0+1),(x1-1,y0+1)],'#f0d3a5',1.5)
    rect(c,x0,g-12,x1,g,'#927456',INK,.7)


def sign(c,kind):
    # Three neutral graphical trade signs, no unassigned business names.
    c.line([(13,14),(91,14),(91,38)],IRON,4)
    c.line([(13,14),(50,38)],IRON,3)
    c.poly([(55,36),(127,36),(134,47),(134,92),(91,105),(48,92),(48,47)],'#496c68',INK,1.4)
    c.poly([(57,41),(125,41),(129,49),(129,88),(91,100),(53,88),(53,49)],'#496c68',LIGHT,1)
    if kind==0:
        c.poly([(75,81),(70,63),(112,63),(107,81)],GOLD,INK,.8)
        c.line([(77,63),(91,49),(105,63)],GOLD,3)
        for x in (81,91,101):c.line([(x,67),(x,79)],INK,.8)
    elif kind==1:
        c.line([(72,55),(110,55),(110,83),(72,83),(72,55)],GOLD,3)
        for y in (62,69,76):c.line([(76,y),(106,y)],LIGHT,1)
    else:
        c.line([(74,80),(107,53)],GOLD,6)
        c.disk((75,80),6,'#496c68',GOLD,2)
        c.line([(101,49),(112,47),(112,59)],GOLD,4)


ART={f'frontier_arcade_{n}':flat_art(size(n),partial(facade,name=n),'stone') for n in FRONTAGES}
ART.update({
 'frontier_arcade_gateway':flat_art((ARCH_WIDTH+24,ARCH_HEIGHT+24),arcade,'stone'),
 'frontier_arcade_recess':flat_art((258,345),recess,'stone'),
})
for w in (1025,1400,1175):ART[f'frontier_arcade_retaining_{w}']=flat_art((w+24,252),partial(retaining,length=w),'stone')
for n in range(3):ART[f'frontier_arcade_sign_{n}']=flat_art((148,118),partial(sign,kind=n),'metal')
for w in (140,180,240,340,360,420,480,540,590,600,620,1000):
    ART[f'frontier_arcade_rail_{w}']=flat_art((w+24,112),partial(rail,length=w),'metal')
for w in (240,590):ART[f'frontier_arcade_deck_{w}']=flat_art((w+24,126),partial(deck,length=w),'metal')
for span,up in ((360,True),(270,False)):
    ART[f'frontier_arcade_stair_{span}_{"up" if up else "down"}']=flat_art((span+24,418),partial(stairs,length=span,rise=232,up=up),'metal')
for key,h in (('492p3',492.3),('637',637),('638',638),('514',514),('746',746)):
    ART[f'frontier_arcade_ladder_{key}']=flat_art((64,ceil(h)+24),partial(ladder,height=h),'metal')
ROLES={name:'middle' for name in ART}
DOORS=street_doors([(f'frontier_arcade_door_{n}',ART[f'frontier_arcade_{n}'],door_spec(n)) for n in FRONTAGES])
TARGETS={**targets(ART),**piece_targets(DOORS,{})}
