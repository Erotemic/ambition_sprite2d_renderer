"""Human-scale Western frontages and a reusable public lobby.

All street dimensions are authored at world scale, not relative to a
miniature building cluster. Ground-level entrances are explicit source
coordinates. Skyline elevations have windows but no painted entrance.
"""
from functools import partial
from random import Random
from math import sin, cos, pi
from ._district_props import DoorLeaf, Piece, targets as piece_targets
from ._flat_scenery_art import western_art as flat_art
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
    'terrace_shop': (400, 336, 1, 1),
    'apartment': (640, 1032, 2, 4),
    'rail_workers_house': (480, 568, 1, 2),
    'courtyard_shop': (420, 336, 2, 1),
    'artisan_workshop': (620, 568, 3, 2),
}


def tone_of(a, b, t):
    """The colour `t` of the way from `a` to `b`."""
    return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (1,3,5))


def door_spec(name):
    w,h,_,_=FRONTAGES[name]
    return {'id':'street', 'rect':(w/2-DOOR_WIDTH/2,h-12-DOOR_HEIGHT,w/2+DOOR_WIDTH/2,h-12),
            'interior_template':'capital_generic_lobby'}


def roof_spec(name):
    """Front-elevation roof cap; no horizontal roof texture or side face."""
    w,h,_,stories=FRONTAGES[name]
    top=h-12-GROUND_FLOOR-(stories-1)*UPPER_FLOOR
    return (10,w-10,top-14)


def dressed_window(c,x,y,w,h,lit,style):
    # Thick dressed lintels and deep, flat painted recesses.
    rect(c,x-9,y-10,x+w+9,y+h+9,'#80644f',INK,1)
    rect(c,x-6,y-6,x+w+6,y+h+5,'#cfb28d',INK,1.1)
    rect(c,x,y,x+w,y+h,'#364c4b' if not lit else '#a87542',INK,1.1)
    rect(c,x+3,y+3,x+w-3,y+h*.48,'#668681' if not lit else '#ebbc77')
    # Interior curtain silhouettes and window muntins, not reflective 3D slabs.
    if lit:
        for xx in (x+4,x+w-15):
            c.poly([(xx,y+4),(xx+11,y+4),(xx+7,y+h*.78),(xx,y+h*.9)],'#bf8c52',None)
    c.line([(x+w*.5,y+1),(x+w*.5,y+h-1)],'#d5bd94',2.5)
    c.line([(x+1,y+h*.49),(x+w-1,y+h*.49)],'#d5bd94',2.4)
    if style==1:
        for xx in (x-18,x+w+8):
            rect(c,xx,y+3,xx+10,y+h-3,'#53706a',INK,.8)
            for yy in range(int(y+10),int(y+h-3),12):c.line([(xx+2,yy),(xx+8,yy)],'#8ca097',.7)
    elif style==2:
        rect(c,x-12,y-13,x+w+12,y-6,'#e0c49d',INK,1)
        for xx in (x-8,x+w+4):rect(c,xx,y-5,xx+4,y+10,'#e0c49d',None)
    rect(c,x-12,y+h+4,x+w+12,y+h+12,'#d4b68e',INK,1.1)
    c.line([(x-10,y+h+5),(x+w+10,y+h+5)],CREAM,1.1)


def facade(c,name):
    w,h,kind,stories=FRONTAGES[name];g=h-12
    top=g-GROUND_FLOOR-(stories-1)*UPPER_FLOOR
    wall,stone,roof,shadow=PALETTES[kind];rng=Random(8800+kind+stories)
    x0,x1=15,w-15
    rect(c,x0,top,x1,g,wall,INK,1.6)
    # Irregular mortar values, occasional individual bricks and repair patches.
    for j,y in enumerate(range(top+16,g-12,16)):
        c.line([(x0+2,y),(x1-2,y)],shadow,.75)
        for x in range(x0+13+(j%2)*20,x1-7,42):
            c.line([(x,y-15),(x,y)],shadow,.65)
            if rng.random()<.13 and x+35<x1:
                col=tone_of(wall,'#f0c8a0',.30) if rng.random()<.65 else tone_of(wall,'#5a3430',.22)
                rect(c,x+2,y-13,x+35,y-2,col,None)
    # Rusticated corner masonry and layered trim, all in XY.
    for x in (x0+2,x1-20):
        rect(c,x,top+8,x+18,g-12,stone,shadow,.9)
        for j,y in enumerate(range(top+29,g-16,28)):
            c.line([(x,y),(x+18,y)],shadow,1.05)
            if j%2==0:c.line([(x+2,y+2),(x+15,y+2)],CREAM,.8)
    rect(c,x0,g-21,x1,g,shadow,INK,1)
    rect(c,x0,g-24,x1,g-18,stone,INK,.8)
    # Flat roof cap. Decoration is limited to the front cornice; roofs are
    # independently usable horizontal contact segments in the level study.
    rect(c,10,top-14,w-10,top+10,roof,INK,1.5)
    rect(c,8,top-14,w-8,top-8,stone,INK,1.1)
    c.line([(10,top-13),(w-10,top-13)],CREAM,1.5)
    rect(c,12,top+9,w-12,top+18,stone,INK,1)
    for x in range(24,w-18,28):
        rect(c,x,top+18,x+10,top+28,shadow,None)
        c.line([(x+2,top+19),(x+2,top+26)],stone,.9)
    for floor in range(stories-1):
        bottom=g-GROUND_FLOOR-floor*UPPER_FLOOR
        rect(c,16,bottom-5,w-16,bottom+9,shadow,INK,.9)
        rect(c,16,bottom-6,w-16,bottom+1,stone,None)
        count=3 if w>=550 else 2
        for j in range(count):
            cx=(j+.5)*w/count
            dressed_window(c,cx-46,bottom-180,92,128,rng.random()<.58,(kind+floor)%3)
            if (kind+floor+j)%3==0:
                # Shallow window box: decorative, never a door or a route.
                rect(c,cx-43,bottom-34,cx+43,bottom-23,'#795b40',INK,.9)
                for k in range(8):
                    px=cx-37+k*10; py=bottom-37-rng.randrange(3,12)
                    c.line([(px,bottom-34),(px+rng.randrange(-5,6),py)],'#536f4b',3)
                    c.disk((px,py),3.4,'#b9b979' if k%3 else '#d6ac65',None)
    l,t,r,b=door_spec(name)['rect'];cx=(l+r)/2
    rect(c,l-13,t-14,r+13,b,shadow,INK,1.4)
    rect(c,l-9,t-11,r+9,b,stone,INK,1.1)
    rect(c,l,t,r,b,'#293f40',INK,1.6)
    rect(c,l+7,t+7,r-7,t+57,'#84a29b',INK,1)
    c.line([(cx,t+8),(cx,t+57)],stone,1.5)
    rect(c,l+7,t+66,r-7,b-7,roof,INK,1.2)
    c.line([(cx,t+66),(cx,b-6)],shadow,1.8)
    for xx in (l+12,cx+5):
        rect(c,xx,t+76,xx+39,b-20,shadow,INK,.7)
        rect(c,xx+3,t+79,xx+36,b-23,roof,None)
        c.line([(xx+3,t+79),(xx+36,t+79)],'#86968a',.9)
    for x in (cx-8,cx+8):c.disk((x,b-94),3.3,GOLD,INK,.7)
    rect(c,l-17,b-5,r+17,b,stone,INK,1)
    rect(c,l-18,t-20,r+18,t-12,stone,INK,1.15)
    space=(w-DOOR_WIDTH)/2-30;ww=min(108,space-12)
    if ww>26:
        for j,xx in enumerate((max(25,(l-ww)/2),w-max(25,(l-ww)/2)-ww)):
            dressed_window(c,xx,g-185,ww,123,(kind+j)%3!=1,kind%3)
            if name in ('rowhouse','corner_house','boarding_house','terrace_shop') and ww>=75:
                # Frontal valance only: no baked awning top plane.
                ax=xx-12;ay=g-210;aw=ww+24
                for k in range(7):
                    lo=ax+k*aw/7;hi=ax+(k+1)*aw/7
                    col=('#ba6d52' if kind!=3 else '#527a70') if k%2==0 else '#e6cba3'
                    c.poly([(lo,ay),(hi,ay),(hi,ay+22),(hi-3,ay+27),(lo+3,ay+27),(lo,ay+22)],col,INK,.55)
                c.line([(ax,ay),(ax+aw,ay)],shadow,2)
    for x in (l-23,r+23):
        c.line([(x,t+32),(x,t+48)],IRON,2.6)
        rect(c,x-6,t+47,x+6,t+70,'#e8bb75',INK,1)
        c.line([(x-7,t+47),(x+7,t+47)],IRON,2)
        c.line([(x-7,t+70),(x+7,t+70)],IRON,2)
    if name=='terrace_shop':
        rect(c,48,top+30,w-48,top+45,'#355554',INK,1.1)
        c.line([(56,top+32),(w-56,top+32)],'#c9ad79',1)
        for xx in (60,w-60):c.disk((xx,top+38),3.3,GOLD,INK,.6)
    # Drainage and maintenance hardware at the facade edge.
    px=w-29 if kind%2==0 else 29
    c.line([(px,top+19),(px,g-35),(px-9 if kind%2==0 else px+9,g-28)],IRON,5)
    c.line([(px-1,top+20),(px-1,g-36)],'#88908a',1.2)
    for yy in range(top+47,g-32,117):rect(c,px-5,yy,px+5,yy+5,'#a89b85',INK,.65)


    # Distinguish building types through the actual masonry and storefronts.
    # None of these details changes the doorway, roof contact, or frame bounds.
    if stories >= 3:
        for yy in range(top+42,g-GROUND_FLOOR-25,UPPER_FLOOR):
            # Facade plaques and narrow masonry pilasters between windows.
            for xx in (w/3,2*w/3):
                rect(c,xx-7,yy,xx+7,yy+137,stone,shadow,.7)
                rect(c,xx-12,yy-4,xx+12,yy+5,stone,shadow,.8)
                rect(c,xx-12,yy+134,xx+12,yy+143,stone,shadow,.8)
    if name in ('rowhouse','terrace_shop','boarding_house'):
        # The shop windows carry a shallow display silhouette behind glass.
        for xx in (max(25,(l-ww)/2),w-max(25,(l-ww)/2)-ww):
            if ww < 40:continue
            yy=g-185
            c.line([(xx+5,yy+95),(xx+ww-5,yy+95)],shadow,2)
            for j in range(4):
                bx=xx+9+(ww-18)*j/4;bh=9+((j+kind)%3)*5
                rect(c,bx,yy+94-bh,bx+max(3,(ww-26)/5),yy+94,'#c29a69' if j%2 else '#82684e',None)
                if j%2==0:c.line([(bx+1,yy+94-bh+2),(bx+1,yy+92)],'#ebcc96',.8)
            c.line([(xx+3,yy+55),(xx+ww-3,yy+55)],'#c9b48e',1.5)
        # Blank shop medallion above the threshold; no invented business name.
        if name=='terrace_shop':
            c.disk((w/2,top+37),8,'#bd9a6b',INK,.8)
            c.disk((w/2,top+37),4,roof,None)
    if kind in (0,1):
        # Saw-tooth dentils and thin, ornamented cornice bands.
        c.line([(20,top+14),(w-20,top+14)],CREAM,1.7)
        for xx in range(28,w-22,24):
            c.poly([(xx,top+17),(xx+12,top+17),(xx+9,top+27),(xx+3,top+27)],stone,shadow,.6)
    else:
        # Dressed-stone masonry has individual keystones above windows.
        for floor in range(stories-1):
            bottom=g-GROUND_FLOOR-floor*UPPER_FLOOR
            count=3 if w>=550 else 2
            for j in range(count):
                cx=(j+.5)*w/count; yy=bottom-190
                c.poly([(cx-10,yy),(cx+10,yy),(cx+7,yy+12),(cx-7,yy+12)],stone,shadow,.8)
    if name in ('rail_workers_house','courtyard_shop','artisan_workshop'):
        # The rail-side district has a distinct painted commercial vocabulary.
        if name=='rail_workers_house':
            for x in (w*.25,w*.75):
                yy=g-GROUND_FLOOR-180
                c.poly([(x-53,yy),(x-45,yy-15),(x,yy-30),(x+45,yy-15),(x+53,yy)],stone,shadow,1)
                c.disk((x,yy-14),5,roof,INK,.6)
        else:
            # Broad display windows, with an awning valance drawn face-on.
            for j,xx in enumerate((28,r+22)):
                end=l-22 if j==0 else w-28
                yy=g-185
                rect(c,xx-4,yy-5,end+4,g-49,stone,INK,1.1)
                rect(c,xx,yy,end,g-54,'#bd8d54',INK,1)
                rect(c,xx+3,yy+3,end-3,yy+48,'#e6bb7a',None)
                for k in range(4):
                    ax=xx+8+(end-xx-16)*k/4
                    if name=='artisan_workshop':
                        c.line([(ax,yy+68),(ax,yy+106)],'#4e544a',4)
                        c.disk((ax,yy+67),5,'#7c7766',INK,.6)
                    else:
                        rect(c,ax,yy+75-(k%3)*8,ax+max(5,(end-xx)/6),yy+111,'#8d6949' if k%2 else '#d6ad71',None)
                c.line([(xx+2,yy+52),(end-2,yy+52)],stone,2)
                c.line([((xx+end)/2,yy),((xx+end)/2,g-55)],stone,2)
                for k in range(8):
                    a=xx-7+(end-xx+14)*k/8;b=xx-7+(end-xx+14)*(k+1)/8
                    c.poly([(a,yy-30),(b,yy-30),(b,yy-8),(b-2,yy-4),(a+2,yy-4),(a,yy-8)],'#567c72' if k%2==0 else '#e5c89e',shadow,.65)
                c.line([(xx-7,yy-30),(end+7,yy-30)],shadow,2)
            if name=='artisan_workshop':
                rect(c,w*.31,top+34,w*.69,top+54,roof,stone,1.4)
                for x in (w*.37,w*.63):c.disk((x,top+44),4,GOLD,INK,.6)
    # Small address tile, distinct from the doorway and purely ornamental.
    rect(c,r+13,t+88,r+24,t+104,'#d8b985',INK,.7)
    c.line([(r+16,t+94),(r+21,t+94)],shadow,1.2)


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
def street_doors(fronts):
    """The street doors that open. `fronts` gives each door's name, its front
    in `ART` form and the box of its doorway: the leaves are under the transom. A front shows the same door
    shut, so that a building far from the walk needs no door prop; the room
    puts this one over it at the zone."""
    pieces={}
    for name,spec,(l,t,r,b) in fronts:
        w,h=spec.size
        whole=Piece((0,0,w,h),None,px=2.0,picture=partial(spec.preview_frame,2))
        mid=(l+r)/2
        pieces[name]=Piece((l-8,t+58,r+8,b),None,px=2.0,part_of=(name,whole),
                           leaves=(DoorLeaf((l+5,t+60,mid,b-5)),DoorLeaf((mid,t+60,r-5,b-5),hinge='right')))
    return pieces


#: The colours of a door go by the kind of the front.
DOORS=street_doors([(f'frontier_street_door_{kind}',ART[f'frontier_street_scale_{name}'],door_spec(name)['rect'])
                    for kind,name in enumerate(('rowhouse','terrace_shop','boarding_house','corner_house'))])
TARGETS={**targets(ART),**piece_targets(DOORS,{})}
