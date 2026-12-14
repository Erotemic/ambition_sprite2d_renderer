"""Human-scale Western frontages and a reusable public lobby.

All street dimensions are authored at world scale, not relative to a
miniature building cluster. Ground-level entrances are explicit source
coordinates. Skyline elevations have windows but no painted entrance.
"""
from functools import partial
from random import Random
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from .frontier_desert_biomes import rect
from .frontier_capital_layers import block, window, INK, TEAL_D, GOLD, CREAM, IRON

DOOR_HEIGHT = 216
DOOR_WIDTH = 112
GROUND_FLOOR = 268
UPPER_FLOOR = 232
PALETTES = (
    ('#b18062','#e0be90','#3d6362','#785244'),
    ('#a96550','#d6ae83','#486661','#744a3f'),
    ('#b9a080','#e5cca6','#466267','#82745e'),
    ('#9d8b72','#d0b793','#4e6460','#746453'),
)
# One coherent building per frontage card, rather than three toy towers.
# Each has an accessible street door and a stable local entrance ID.
FRONTAGES = {
    'rowhouse': (480, 568, 0, 2),
    'tenement': (610, 1032, 1, 4),
    'boarding_house': (560, 800, 2, 3),
    'corner_house': (460, 568, 3, 2),
    'cliff_cottage': (330, 336, 0, 1),
    'apartment': (640, 1032, 2, 4),
}


def door_spec(name):
    w,h,_,_=FRONTAGES[name]
    return {'id':'street', 'rect':(w/2-DOOR_WIDTH/2,h-12-DOOR_HEIGHT,w/2+DOOR_WIDTH/2,h-12),
            'interior_template':'capital_generic_lobby'}


def facade(c,name):
    w,h,kind,stories=FRONTAGES[name]; g=h-12
    top=g-GROUND_FLOOR-(stories-1)*UPPER_FLOOR
    wall,stone,roof,shadow=PALETTES[kind];rng=Random(8800+kind+stories)
    x0,x1=15,w-15
    rect(c,x0,top,x1,g,wall,INK,1.6)
    # The masonry courses are real-scale details, with a stronger base.
    for j,y in enumerate(range(top+14,g,16)):
        c.line([(x0+2,y),(x1-2,y)],shadow,.85)
        for x in range(x0+13+(j%2)*20,x1-7,42):
            c.line([(x,y-15),(x,y)],shadow,.55)
    for x in (x0+3,x1-15):rect(c,x,top+4,x+12,g,stone,shadow,.85)
    rect(c,x0,g-12,x1,g,shadow,INK,1)
    if kind==0:
        c.poly([(9,top),(43,top-25),(w-43,top-25),(w-9,top)],roof,INK,1.8)
        c.line([(44,top-24),(w-44,top-24)],'#92a49a',1.4)
    elif kind==1:
        rect(c,22,top-16,w-22,top,stone,INK,1.2)
        for x in range(28,w-37,34):rect(c,x,top-24,x+20,top-15,wall,INK,.7)
    elif kind==2:
        c.poly([(8,top),(w/2,top-30),(w-8,top)],roof,INK,1.6)
        c.disk((w/2,top-13),6,stone,INK,.8)
    else:
        rect(c,25,top-12,w-25,top,roof,INK,1.4)
        rect(c,w-79,top-32,w-51,top-5,shadow,INK,1)
    rect(c,8,top-3,w-8,top+12,stone,INK,1.2)
    for x in range(22,w-17,24):rect(c,x,top+12,x+6,top+19,shadow,None)
    # Distinct, correctly sized storeys: windows are windows, never doors.
    for floor in range(stories-1):
        bottom=g-GROUND_FLOOR-floor*UPPER_FLOOR
        rect(c,15,bottom-4,w-15,bottom+6,stone,shadow,.7)
        count=3 if w>=550 else 2
        for j in range(count):
            cx=(j+.5)*w/count
            window(c,cx-46,bottom-176,92,120,rng.random()<.27)
            if (kind+floor)%2==0:
                rect(c,cx-54,bottom-46,cx+54,bottom-37,stone,INK,.8)
                c.line([(cx-51,bottom-87),(cx+51,bottom-87)],IRON,2.1)
                for q in range(-48,49,16):c.line([(cx+q,bottom-87),(cx+q,bottom-46)],IRON,1.3)
    # The entrance opens into a lobby, not a decorative locked panel.
    l,t,r,b=door_spec(name)['rect'];cx=(l+r)/2
    rect(c,l-10,t-11,r+10,b,stone,INK,1.4)
    rect(c,l,t,r,b,'#314b4b',INK,1.6)
    rect(c,l+7,t+7,r-7,t+62,'#8aa6a0',INK,1)
    rect(c,l+8,t+75,r-8,b-7,roof,shadow,1.2)
    c.line([(cx,t+73),(cx,b-6)],shadow,1.2)
    for x in (cx-8,cx+8):c.disk((x,b-94),2.9,GOLD,INK,.6)
    rect(c,l-15,b-4,r+15,b,stone,INK,1)
    # Ground-floor windows have distinct sills and are clearly not entrances.
    space=(w-DOOR_WIDTH)/2-30
    ww=min(107,space-12)
    if ww>26:
        for xx in (max(25,(l-ww)/2),w-max(25,(l-ww)/2)-ww):
            window(c,xx,g-188,ww,128,kind==2)
    for x in (l-21,r+21):
        c.line([(x,t+40),(x,t+52)],IRON,2)
        rect(c,x-5,t+52,x+5,t+72,'#e7b875',INK,1)


def lobby_wall(c):
    w,h=c.size;g=h-12
    rect(c,12,14,w-12,g,'#bc9c76',INK,1.3)
    rect(c,20,22,w-20,36,'#775f49',INK,1.2)
    rect(c,20,g-106,w-20,g,'#765b45',INK,1)
    for x in range(29,w-40,78):rect(c,x,g-91,x+66,g-12,'#947456','#584738',1)
    rect(c,20,g-112,w-20,g-104,'#c9a47a',INK,1)
    for x in (205,392,610):window(c,x,64,98,115,True)
    # Only a return door, a bench, a noticeboard and a reception niche.
    # No cosmetic doors claiming to lead to upper floors.
    l=58;r=l+DOOR_WIDTH;t=g-DOOR_HEIGHT
    rect(c,l-9,t-10,r+9,g,'#d6b38b',INK,1)
    rect(c,l,t,r,g,'#304747',INK,1.2)
    rect(c,l+7,t+9,r-7,t+73,'#8ba8a0',INK,1)
    c.disk((r-12,g-48),3,GOLD,INK,1)
    rect(c,752,100,932,206,'#674e3c',INK,1)
    rect(c,762,110,922,196,'#c4af8c',INK,.8)
    for x,y in ((780,124),(840,146),(887,122)):
        rect(c,x,y,x+26,y+35,'#e6d4ae','#84755e',.6)
        for i in range(3):c.line([(x+4,y+8+i*6),(x+21,y+8+i*6)],'#8e7f68',.65)
    rect(c,759,g-82,938,g,'#825c42',INK,1.2)
    rect(c,749,g-88,948,g-76,'#c3a078',INK,1.4)
    for x in (775,850):rect(c,x,g-64,x+63,g-11,'#a17b57','#604936',1)


def lobby_floor(c):
    w,h=c.size;g=12
    rect(c,10,g,w-10,h-12,'#805d44',INK,1)
    c.line([(11,g),(w-11,g)],'#e0bc8e',2)
    for y in range(g+16,h-12,16):c.line([(12,y),(w-12,y)],'#b18a61',.9)
    for j,y in enumerate(range(g+16,h-12,16)):
        for x in range(26+(j%2)*30,w-15,90):c.line([(x,y-16),(x,y)],'#604634',.7)


ART={f'frontier_street_scale_{name}':flat_art((spec[0],spec[1]),partial(facade,name=name),'stone')
     for name,spec in FRONTAGES.items()}
ART.update({f'frontier_street_scale_skyline_{i}':flat_art((560,390),partial(block,kind=i,entrances=False),'stone') for i in range(4)})
ART.update({'frontier_street_scale_lobby_wall':flat_art((1000,340),lobby_wall,'wood'),
            'frontier_street_scale_lobby_floor':flat_art((1000,90),lobby_floor,'wood')})
ROLES={name:('background' if 'skyline' in name or name.endswith('lobby_wall') else 'terrain' if name.endswith('lobby_floor') else 'middle') for name in ART}
TARGETS=targets(ART)
