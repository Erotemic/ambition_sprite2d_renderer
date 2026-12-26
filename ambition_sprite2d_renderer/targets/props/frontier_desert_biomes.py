"""Frontal Western moon scenery: plateau towns, low desert and suspended rail.

All profiles are XY elevations. The scene composer supplies world depth and
perspective. No horizontal floor/pond meshes or projected platform tops.
"""
from functools import partial
from math import cos, pi, sin
from random import Random

from ...authoring import western_toon as west
from ._flat_scenery_art import western_art as flat_art
from ._incidental_prop_art import targets

INK = '#47352f'
WOOD = '#79543b'
WOOD_L = '#c99d68'
IRON = '#555e60'
IRON_L = '#9ba49b'
RUST = '#a76345'


def rect(c, x0, y0, x1, y1, color, edge=None, width=1):
    c.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],color,edge,width)


SANDSTONE,PALE=west.SANDSTONE,west.PALE


def rock_face(c, profile, seed, beds):
    """A cliff under `profile`, down to 14 units above the edge of the art."""
    west.paint(c, lambda p: west.rock(p,profile,c.size[1]-14,seed,beds,5.0))


# Plateau summit y=90, with explicit flat walk segment from x=36 to x=780.
# The steep edge has secondary ledges cut by erosion, not a series of steps.
PLATEAU_PROFILE=[(16,90),(36,90),(780,90),(813,96),(828,121),(825,159),
                 (851,188),(847,230),(868,247),(868,263),(839,263),
                 (842,285),(875,317),(876,364),(891,397),(879,430),
                 (901,472),(903,522),(920,550),(925,603),(948,650),
                 (962,709),(982,765),(994,842)]


def plateau(c, reverse=False, pale=False):
    w,h=c.size
    profile=PLATEAU_PROFILE
    if reverse: profile=[(w-x,y) for x,y in reversed(profile)]
    west.paint(c, lambda p: west.rock(p,profile,h-14,142 if not pale else 306,west.PALE if pale else west.SANDSTONE,6.0))


LOW_GROUND={
    'hardpan': ([(12,35),(140,35),(230,33),(355,35),(560,35),(675,32),(824,35),(988,35)],west.PALE),
    'wash': ([(12,25),(167,25),(226,45),(260,77),(307,89),(430,89),(484,76),(527,45),(590,31),(720,31)],west.EARTH),
    'oasis': ([(12,30),(190,30),(245,38),(290,67),(332,100),(690,100),(730,72),(762,43),(820,30)],west.EARTH),
    'dune': ([(12,192),(46,150),(104,98),(184,58),(260,38),(332,42),(450,28),(580,46),(672,80),(742,136)],west.PALE),
}


def low_ground(c, kind):
    w,h=c.size; top,beds=LOW_GROUND[kind]
    end=192 if kind=='dune' else {'hardpan':35,'wash':31,'oasis':30}[kind]
    west.paint(c, lambda p: west.ground(p,top+[(w-12,end)],h-14,551+len(kind),beds))


def boulder(c, kind):
    w,h=c.size; y=h-14
    spots=(((70,y,56,h*.66),(150,y,46,h*.42)),((60,y,46,h*.36),(128,y,62,h*.70)),((58,y,44,h*.46),(118,y,50,h*.56),(172,y,24,h*.28)))[kind]
    tone=(west.CORAL,west.SAND,west.ROSE)[kind]
    west.paint(c, lambda p: west.boulders(p,spots,tone))


def shrub(c, kind):
    w,h=c.size; base=h-12; x=w*.5
    def draw(p):
        if kind==0:  # cholla: short fat branches
            west.cactus(p,x,base,h*.78,9,271,((-1,.30,.34),(1,.46,.30),(1,.16,.22)),3.6)
        elif kind==1:  # prickly pear: round pads
            for k,(dx,dy,rx,ry,a) in enumerate(((0,18,19,24,0),(-24,42,17,23,-24),(22,44,18,24,22),(-2,66,17,22,4),(34,74,13,17,26))):
                turn=f' transform="rotate({a} {x+dx} {base-dy})"'
                p.out.append(f'<g{turn}>')
                p.shape(west.oval(x+dx,base-dy,rx,ry),west.blend(west.LEAF,west.WARM,.08*k),3.6,(6,0),2)
                for u,v in ((-.35,-.3),(.2,.1),(-.2,.45),(.3,-.45)):
                    p.line(f"M {x+dx+rx*u},{base-dy+ry*v} l 3,-3",1.6,west.WARM)
                p.out.append('</g>')
            for dx,dy in ((-34,64),(-2,90),(42,92)):
                p.shape(west.oval(x+dx,base-dy,6,7),west.FLOWER,2.6,0,0)
        elif kind==2:  # ocotillo: a few long whips with red ends
            west.blades(p,x,base,w*.72,h*.80,273,west.LEAF_DARK,7,3.0,west.FLOWER)
        elif kind==3:  # brittlebush, in flower
            west.bush(p,x,base,w*.78,h*.74,274,west.LEAF,3.4,west.GOLD)
        elif kind==4:  # dry grass
            west.blades(p,x,base,w*.78,h*.76,275,west.GOLD,9,2.6)
        elif kind==5:  # dead brush
            for a,b,f in ((-.34,.62,.5),(-.14,.80,.55),(.12,.72,.5),(.36,.55,.6)):
                d=west.path([(x,base-4),(x+a*w*.4,base-4-b*h*.8*f),(x+a*w,base-4-b*h*.8)])
                twig=f" M {x+a*w*.5},{base-b*h*.5} l {(-1 if a>0 else 1)*7},{-h*.13}"
                p.line(d+twig,8.4,west.INK); p.line(d+twig,3.6,west.blend(west.WOOD,west.SAND,.45))
        else:  # barrel cactus
            r=w*.25
            def ribs():
                for t in (-.6,-.2,.2,.6):
                    p.line(f"M {x+t*8},{base-62} Q {x+t*r*1.5},{base-30} {x+t*8},{base}",2.4,west.LEAF_DARK)
            p.shape(west.oval(x,base-31,r,31),west.LEAF,4.2,(9,0),3,ribs)
            for dx in (-10,0,10): p.shape(west.oval(x+dx,base-62,5,6),west.GOLD,2.4,0,0)
    west.paint(c, draw)


def saguaro(c):
    w,h=c.size
    west.paint(c, lambda p: west.cactus(p,w*.5,h-16,h*.88,15,5))


def tumbleweed(c):
    w,h=c.size; x,y,r=w*.5,h*.5,h*.38
    def draw(p):
        straw=west.blend(west.WOOD,west.SAND,.6)
        p.shape(west.oval(x,y,r*1.12,r),west.blend(west.WOOD,west.SAND,.35),4.0,(8,0),0)
        for k in range(3):
            p.line(west.spiral(x+(k-1)*r*.3,y+(k%2)*6,r*(.78-.12*k),1.7,1 if k%2 else -1,k*2.0),2.8,straw if k%2 else west.INK)
    west.paint(c, draw)


def palm(c, kind):
    w,h=c.size; base=h-14; x=w*.5; lean=(-21 if kind==0 else 24); top=(74 if kind==0 else 80)
    def draw(p):
        trunk=west.path([(x,base-13),(x+lean*.24,base-(base-top)*.35),(x+lean*.7,base-(base-top)*.72),(x+lean,top)])
        p.line(trunk,25,west.INK); p.line(trunk,17,west.WOOD)
        for k in range(1,9):
            t=k/9; u=x+lean*t; v=base-(base-top)*t
            p.line(f"M {u-8},{v+3} q 8,5 16,-2",2.4,west.INK)
        cx,cy=x+lean,top-4
        for k,(a,length,drop) in enumerate(((-1.0,.34,58),(1.0,.34,58),(-.86,.33,20),(.86,.33,20),(-.5,.30,-14),(.5,.30,-14))):
            ex,ey=max(16,min(w-16,cx+a*w*length)),max(14,cy+drop)
            mx,my=(cx+ex)/2,min(cy,ey)-26
            frond=f"M {cx},{cy} Q {mx},{my-12} {ex},{ey} Q {mx},{my+20} {cx},{cy+7} Z"
            p.shape(frond,west.LEAF if k%2 else west.blend(west.LEAF,west.LEAF_DARK,.5),3.8,(0,7),2)
        for dx in (-9,7): p.shape(west.oval(cx+dx,cy+13,7.5),west.GOLD,3.0,2,1)
    west.paint(c, draw)


def reeds(c):
    w,h=c.size
    west.paint(c, lambda p: west.blades(p,w*.5,h-12,w*.74,h*.74,923,west.LEAF,11,2.8,west.WOOD))


def pool(c):
    """The water of the oasis bank's hollow."""
    shape=[(267,64),(737,64),(730,72),(690,100),(332,100),(290,67)]
    def draw(p):
        def glints():
            for u,v,n in ((330,74,70),(470,82,110),(610,73,60),(400,92,60),(560,93,70)):
                p.line(f"M {u},{v} h {n}",3.2,west.blend(west.TURQUOISE,west.WARM,.65))
        p.shape(west.poly(shape),west.TURQUOISE,0,0,0,glints)
        p.line("M 268,65 H 736",3.6,west.INK)
    west.paint(c, draw)


def spring_rock(c):
    w,h=c.size; y=h-14
    def draw(p):
        west.boulders(p,((92,y,78,h*.60),(204,y,92,h*.72)),west.SAND,4.6)
        run=f"M 196,{y-h*.70} q -14,40 2,78 t -4,{h*.70-78}"
        p.line(run,17,west.INK); p.line(run,10,west.TURQUOISE); p.line(run,3,west.WARM)
    west.paint(c, draw)


def shack(c, kind):
    w,h=c.size; ground=h-14;rng=Random(128+kind)
    x0,x1=18,w-18; roof=30 if kind==0 else 48
    color=('#9b6146','#737d75','#b28a60')[kind]
    rect(c,x0,roof,x1,ground,color,INK,1.6)
    for y in range(roof+8,ground,11):
        c.line([(x0+2,y),(x1-2,y)],'#654d3c',.85)
        c.line([(x0+2,y+1.6),(x1-2,y+1.6)],'#beaa85',.65)
    for _ in range(34):
        x=rng.uniform(x0+5,x1-7);y=rng.uniform(roof+3,ground-3)
        c.line([(x,y),(min(x1-3,x+12),y)],'#b49571',.75)
    if kind==2:
        c.poly([(11,roof),(w*.5,14),(w-11,roof)],'#795e4c',INK,1.8)
        c.line([(14,roof-2),(w*.5,14),(w-14,roof-2)],'#d1b88b',2)
    else:
        rect(c,12,roof-8,w-12,roof+4,'#795b43',INK,1.2)
        rect(c,15,roof-8,w-15,roof-4,'#d1b48a')
        if kind==0:rect(c,w*.25,14,w*.75,roof-7,color,INK,1.4)
    for x in (x0+5,x1-5):rect(c,x-2,roof+5,x+2,ground,'#ccb68d')
    dx=w*.55;rect(c,dx-14,ground-45,dx+14,ground,'#463c34','#bfa986',2)
    rect(c,x0+17,ground-51,x0+44,ground-29,'#334e53','#dac39a',2)
    c.line([(x0+30,ground-50),(x0+30,ground-30)],'#c6af83',1.5)
    if kind==1:
        rect(c,dx+24,ground-44,dx+48,ground-24,'#465759','#d1ba90',1.8)
    c.line([(x0,ground),(x1,ground)],'#dbb988',1.4)


def tower(c):
    w,h=c.size;g=h-14
    for x in (38,w-38):
        c.line([(x,g),(x+(-1 if x>w/2 else 1)*11,65)],INK,7)
        c.line([(x-1,g),(x+(-1 if x>w/2 else 1)*11-1,65)],WOOD_L,2)
    for y in (108,166):
        c.line([(44,y),(w-44,y+55)],WOOD,5);c.line([(w-44,y),(44,y+55)],WOOD,5)
    rect(c,25,26,w-25,94,'#8a795b',INK,1.8)
    for x in range(30,w-28,11):c.line([(x,29),(x,92)],'#665d49',.9)
    for y in (35,82):rect(c,23,y,w-23,y+5,IRON,INK,1)
    c.poly([(19,26),(w/2,12),(w-19,26)],'#666b64',INK,1.5)
    c.line([(w-33,94),(w-33,g)],'#626862',3)


def steel_beam(c,a,b,width=7):
    c.line([a,b],INK,width+2);c.line([a,b],IRON,width)
    c.line([(a[0]-.9,a[1]-.9),(b[0]-.9,b[1]-.9)],IRON_L,1.2)


def rail_span(c):
    w,h=c.size;left=14;right=w-14;top=20;lower=103
    # Railhead and deep through-girder, entirely in elevation.
    rect(c,left,top,right,top+13,IRON,INK,1.8)
    c.line([(left,top),(right,top)],'#d1c29e',2)
    for x in range(left+10,right-4,25):rect(c,x,top+13,x+10,top+21,WOOD,INK,.8)
    rect(c,left,top+22,right,top+37,RUST,INK,1.5)
    for x in range(left+15,right-10,27):c.bolt((x,top+29),1.6,IRON_L)
    steel_beam(c,(left,lower),(right,lower),10)
    count=12; step=(right-left)/count
    for i in range(count+1):
        x=left+step*i; steel_beam(c,(x,top+37),(x,lower),6)
        if i<count:
            steel_beam(c,(x,top+37 if i%2==0 else lower),(x+step,lower if i%2==0 else top+37),7)
        c.bolt((x,lower),3,IRON_L)
    for x in (left+step*3,left+step*7,left+step*10):
        rect(c,x-11,lower-8,x+11,lower+9,'#a06a48',INK,1.3)
        c.bolt((x,lower),3,'#d4c29c')


def freight(c):
    w,h=c.size;ground=h-14
    for x in (40,w-40):
        c.disk((x,ground-12),12,INK,None);c.disk((x,ground-12),8,IRON,'#a79d83',1.3);c.disk((x,ground-12),3,RUST,None)
    rect(c,14,ground-70,w-14,ground-25,'#80765f',INK,1.5)
    for y in range(ground-66,ground-24,9):c.line([(17,y),(w-17,y)],'#51483d',1.1)
    for x in range(25,w-20,40):rect(c,x,ground-72,x+5,ground-23,IRON,INK,.8)
    rect(c,12,ground-76,w-12,ground-68,RUST,INK,1.4)
    rect(c,14,ground-27,w-14,ground-20,IRON,INK,1)
    c.line([(9,ground-22),(w-9,ground-22)],WOOD_L,1.3)
    rng=Random(435)
    for i in range(13):
        x=rng.uniform(25,w-26);y=ground-78-rng.uniform(0,9);r=rng.uniform(6,12)
        c.poly([(x-r,y+5),(x-r*.25,y-r*.8),(x+r*.4,y-r*.4),(x+r,y+5)],'#8a765f','#5c5145',.9)


def lift(c, long):
    w,h=c.size;top=17;deck=h-60
    # The pulley block is hung from the rail girder; the load cables terminate
    # on the deck frame, not on an imagined back wall.
    rect(c,w/2-22,top-5,w/2+22,top+12,RUST,INK,1.5)
    for x in (35,w-35):
        c.disk((x,top+20),9,IRON,INK,1.4);c.disk((x,top+20),3,WOOD_L,None)
        c.line([(w/2,top+10),(x,top+20)],INK,3.2)
        c.line([(x-2,top+20),(x-2,deck+5)],'#574b40',2.6)
        c.line([(x+3,top+20),(x+3,deck+5)],'#b3a083',1.7)
    if long:
        # Vertical guide cable and open freight cage, with the walking line
        # still exactly at the top of the deck beam.
        steel_beam(c,(25,deck-67),(25,deck),5);steel_beam(c,(w-25,deck-67),(w-25,deck),5)
        steel_beam(c,(25,deck-67),(w-25,deck-67),5)
        for x in range(32,w-27,17):c.line([(x,deck-59),(x,deck-4)],'#7d837a',1.3)
        for y in range(deck-53,deck-8,13):c.line([(28,y),(w-28,y)],'#7d837a',1.15)
    else:
        for x in range(27,w-19,28):steel_beam(c,(x,deck-24),(x,deck),3)
        steel_beam(c,(24,deck-24),(w-24,deck-24),3)
    rect(c,14,deck,w-14,deck+13,WOOD,INK,1.6)
    c.line([(15,deck),(w-15,deck)],WOOD_L,2)
    steel_beam(c,(17,deck+15),(w-17,deck+15),5)
    steel_beam(c,(17,deck+15),(w/2,deck+40),5)
    steel_beam(c,(w-17,deck+15),(w/2,deck+40),5)
    steel_beam(c,(w/2,deck+40),(w/2,deck+15),4)
    for x in (35,w-35):c.bolt((x,deck+8),3,IRON_L)
    for x in (22,w-22):c.box((x,deck+20),5,7,'#c9a451',INK,.9,r=1)


def cable_tower(c):
    w,h=c.size;g=h-14
    for x in (26,w-26):steel_beam(c,(x,g),(w*.5+(x-w*.5)*.4,36),8)
    for y in range(95,g-40,105):
        t=y/g;dx=20+(w*.5-46)*t
        steel_beam(c,(w*.5-dx,y),(w*.5+dx,y),5)
        steel_beam(c,(w*.5-dx,y),(w*.5+dx+4,min(g,y+95)),4)
        steel_beam(c,(w*.5+dx,y),(w*.5-dx-4,min(g,y+95)),4)
    rect(c,16,22,w-16,37,RUST,INK,1.5)
    c.disk((w/2,20),9,IRON,INK,1.5)


def fence(c):
    w,h=c.size;g=h-12
    for x in (20,w*.32,w*.66,w-20):
        c.poly([(x-4,g),(x-3,20),(x+4,22),(x+5,g)],WOOD,INK,1)
        c.line([(x-1,25),(x-1,g-2)],WOOD_L,1)
    for y in (39,61):
        pts=[(20+i*(w-40)/36,y+5*sin(i*pi/12)) for i in range(37)]
        c.line(pts,'#7a6a57',1.1)
        for x,yy in pts[2::4]:c.line([(x-2,yy-3),(x+2,yy+3)],'#665746',.8)


def debris(c):
    w,h=c.size;rng=Random(216)
    for i in range(13):
        x=rng.uniform(14,w-14);y=h-17-rng.uniform(0,10);r=rng.uniform(2,8)
        c.poly([(x-r,y),(x-r*.6,y-r*.7),(x+r*.4,y-r),(x+r,y),(x+r*.3,y+4)],rng.choice(('#927354','#bb9b72','#826448')),INK,.65)
    c.line([(35,h-19),(88,h-23),(124,h-17)],'#92734e',7)
    c.line([(37,h-20),(88,h-25),(122,h-18)],'#ceb48b',1.4)
    c.line([(75,h-22),(66,h-42)],'#8f7558',4)
    c.line([(84,h-24),(104,h-36)],'#b2946c',3)


# Sizes and walking lines are expressed in logical pixels, shared with the
# scene recipe. The small air gaps at canvas edges preserve complete art.
GROUPS = (
    ('plateau_west',(1010,920),partial(plateau,reverse=False),'stone','terrain'),
    ('plateau_east',(1010,920),partial(plateau,reverse=True,pale=True),'stone','terrain'),
    ('hardpan',(1100,270),partial(low_ground,kind='hardpan'),'soil','terrain'),
    ('wash',(820,270),partial(low_ground,kind='wash'),'soil','terrain'),
    ('oasis_bank',(1000,260),partial(low_ground,kind='oasis'),'soil','terrain'),
    ('dune',(800,210),partial(low_ground,kind='dune'),'soil','foreground'),
    *((f'boulder_{i}',(210,145),partial(boulder,kind=i),'stone','foreground') for i in range(3)),
    *((name,size,partial(shrub,kind=i),'plant','foreground') for i,(name,size) in enumerate((
        ('cholla',(126,150)),('prickly_pear',(130,130)),('ocotillo',(156,170)),
        ('brittlebush',(150,88)),('dry_grass',(112,72)),('dead_brush',(134,95)),('barrel_cactus',(112,96))))),
    ('saguaro',(146,260),saguaro,'plant','foreground'),
    ('tumbleweed',(110,92),tumbleweed,'plant','foreground'),
    ('palm_tall',(218,355),partial(palm,kind=0),'plant','foreground'),
    ('palm_short',(218,276),partial(palm,kind=1),'plant','foreground'),
    ('reeds',(150,114),reeds,'plant','foreground'),
    ('spring_pool',(1000,260),pool,'water','terrain'),
    ('spring_rock',(310,255),spring_rock,'stone','middle'),
    *((f'rim_house_{i}',(156,132),partial(shack,kind=i),'wood','middle') for i in range(3)),
    ('rim_water_tower',(136,236),tower,'wood','middle'),
    ('rail_span',(1200,128),rail_span,'metal','middle'),
    ('ore_car',(216,130),freight,'metal','middle'),
    ('hanging_walk',(220,280),partial(lift,long=False),'metal','middle'),
    ('hanging_freight',(220,450),partial(lift,long=True),'metal','middle'),
    ('cable_tower',(170,620),cable_tower,'metal','middle'),
    ('fence',(285,90),fence,'wood','middle'),
    ('wash_debris',(170,70),debris,'wood','foreground'),
)
ART={f'frontier_biome_{name}':flat_art(size,painter,material) for name,size,painter,material,role in GROUPS}
ROLES={f'frontier_biome_{name}':role for name,size,painter,material,role in GROUPS}
TARGETS=targets(ART)
