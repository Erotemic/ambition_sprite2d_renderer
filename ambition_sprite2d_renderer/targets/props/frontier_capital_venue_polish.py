"""Frontal XY refinements of the capital's existing story venues.

The original targets remain available. The study selects these alternatives;
no baked top or side faces, runtime rooms, or changes to the gate machinery.
"""
from functools import partial
from math import sin, pi
from random import Random
from ._flat_scenery_art import western_art as flat_art
from ._incidental_prop_art import targets
from .frontier_desert_biomes import rect, steel_beam
from .frontier_capital_layers import window, INK, IRON, CREAM, GOLD, TEAL_D
from .frontier_capital_metro import masonry
from .frontier_capital_story_sites import (plaque, ga_emblem, NAVY, NAVY_LIGHT,
    GA_STONE, GA_EDGE, GA_GOLD, WOOD, DARK, LIGHT, BRICK, saloon, festival_stage,
    inspection_gantry, yard_shed, saloon_wall, bar, floor_strip)
from .frontier_capital_urban_routes import stairs
from .frontier_capital_arcade import awning, sconce


def saloon_front(c):
    saloon(c)
    w,h=c.size; g=h-12
    # Elaborate false-front crown, carved pilasters, and porch trim.
    c.poly([(100,52),(100,39),(155,39),(169,19),(311,19),(325,39),(380,39),(380,52)],'#aa825b',DARK,1.5)
    c.line([(105,49),(105,43),(158,43),(172,23),(308,23),(322,43),(375,43),(375,49)],CREAM,1.4)
    c.disk((240,38),12,TEAL_D,DARK,1.4)
    c.poly([(240,29),(243,35),(250,36),(245,41),(246,47),(240,44),(234,47),(235,41),(230,36),(237,35)],GOLD,None)
    for x in (35,433):
        rect(c,x,91,x+12,252,'#c19c72',DARK,1)
        for y in (93,242):rect(c,x-3,y,x+15,y+7,'#e1bf92',DARK,.8)
    for x in (77,205,333):
        rect(c,x-6,95,x+78,100,'#dfbc8a',DARK,.8)
        for i in range(5):
            xx=x+i*15;rect(c,xx,190,xx+7,196,'#af8256',DARK,.5)
        rect(c,x-5,181,x+77,186,'#98704e',DARK,.6)
    # Painted and carved sign frame; retain the actual saloon name.
    for x in (89,391):
        c.disk((x,225),8,'#78533b',GOLD,1)
        c.line([(x-4,225),(x+4,225)],GOLD,1.3)
        c.line([(x,221),(x,229)],GOLD,1.3)
    rect(c,12,251,w-12,257,'#ca9e69',DARK,.8)
    for x in (41,145,335,439):
        c.line([(x,269),(x+12 if x<w/2 else x-12,286)],'#795139',3)
    # Front porch rails at the outer windows, with a clear central doorway.
    for a,b in ((34,133),(347,446)):
        for yy in (341,366):rect(c,a,yy,b,yy+3,'#7b5439',DARK,.65)
        for x in range(a+4,b,14):rect(c,x,342,x+3,375,'#b68a59',DARK,.6)
    for x in (59,348):
        rect(c,x,353,x+65,357,'#c5a275',DARK,.7)
    # No additional door is painted on an inaccessible upper storey.
    for x in (20,w-20):c.line([(x,272),(x,g-3)],'#d0b18b',1.4)


def stage(c):
    festival_stage(c)
    w,h=c.size;g=h-12
    # Open stage, ornamented proscenium and a real stage lip. No permanent
    # props in the performance area; the existing stalls remain separate.
    rect(c,10,69,w-10,76,'#e2c49b',DARK,.8)
    for x in (32,w-32):
        rect(c,x-8,77,x+8,84,'#c0a17b',DARK,.8)
        c.line([(x-2,85),(x-2,g-43)],'#e1bb86',1.3)
        c.line([(x,105),(x+(27 if x<w/2 else -27),80)],WOOD,2.4)
    for x in (84,w-84):
        c.line([(x,80),(x,102)],IRON,1.8)
        rect(c,x-5,102,x+5,116,'#f0c77a',DARK,.9)
        rect(c,x-7,100,x+7,104,DARK,None)
    c.poly([(w/2-32,67),(w/2,45),(w/2+32,67)],'#8c5947',DARK,.8)
    c.disk((w/2,59),5,GOLD,DARK,.7)
    for x in range(26,w-22,32):
        rect(c,x,g-29,x+22,g-7,'#ad8a60',DARK,.7)
        c.line([(x+2,g-27),(x+20,g-27)],'#d0ab7e',.8)
    rect(c,9,g-42,w-9,g-35,'#e7c59b',DARK,1)
    # Three short frontal steps at centre, rather than a projected stair top.
    for i,(ww,yy) in enumerate(((50,g-33),(65,g-22),(80,g-11))):
        rect(c,w/2-ww/2,yy,w/2+ww/2,yy+11,'#bc956a',DARK,.8)


def festival_banner(c):
    # Independent civic decorations at the sides of the event plaza.
    w,h=c.size;g=h-12; x=w/2
    rect(c,x-5,20,x+5,g,WOOD,DARK,1.1);c.disk((x,15),5,GOLD,DARK,1)
    c.line([(18,35),(w-18,35)],IRON,4)
    c.poly([(21,37),(w-21,37),(w-21,118),(x,131),(21,118)],'#486e6c',DARK,1.2)
    c.line([(25,41),(25,115),(x,125),(w-25,115),(w-25,41)],GOLD,1.4)
    c.poly([(x,54),(x+13,78),(x,102),(x-13,78)],GOLD,None)
    c.poly([(x,63),(x+8,78),(x,93),(x-8,78)],TEAL_D,None)
    rect(c,x-14,g-12,x+14,g,'#b59a75',DARK,1)


def engine_house(c):
    # Keep the old footprint and rail-level openings. The roof is a gable
    # silhouette in elevation, with clerestory glazing and exposed framing.
    w,h=c.size;g=h-12
    masonry(c,18,83,w-18,g,'#a57358')
    rect(c,14,76,w-14,95,'#bca080',INK,1.2)
    c.poly([(12,78),(w/2,23),(w-12,78)],TEAL_D,INK,1.6)
    c.line([(17,77),(w/2,25),(w-17,77)],'#98aaa0',1.6)
    for x in range(47,w-30,44):rect(c,x,96,x+8,104,'#c4a681',DARK,.65)
    # Wide windows beside the sign; never across it.
    for x in (52,128,204,692,768,844):window(c,x,115,49,34,True)
    plaque(c,w/2-158,110,316,38,'ENGINE HOUSE',3.5)
    for x,ww in ((34,548),(614,304)):
        outer=[(x,g),(x,185),(x+26,162),(x+ww-26,162),(x+ww,185),(x+ww,g)]
        inner=[(x+11,g),(x+11,190),(x+31,176),(x+ww-31,176),(x+ww-11,190),(x+ww-11,g)]
        c.poly(outer,'#d1af86',INK,1.4);c.poly(inner,'#343f41',None)
        # Separate back-wall elevation of shop, with beam, light and pegboard.
        rect(c,x+13,194,x+ww-13,g-2,'#414b49',None)
        for xx in range(x+22,x+ww-15,73):rect(c,xx,194,xx+4,g-3,'#525a53',None)
        rect(c,x+14,194,x+ww-14,203,'#697167',INK,.8)
        for xx in (x+ww*.3,x+ww*.7):
            c.line([(xx,203),(xx,218)],IRON,2)
            rect(c,xx-7,218,xx+7,224,'#e8c082',DARK,.6)
        # Rail bay has no decorative inaccessible door. A continuous opening
        # is a reserved maintenance/engine-house interior portal.
        for yy in range(193,g-2,25):
            c.line([(x+2,yy),(x+10,yy)],'#9d7b5f',.8)
            c.line([(x+ww-10,yy),(x+ww-2,yy)],'#9d7b5f',.8)
    for x in (20,596,w-26):
        rect(c,x,95,x+9,g,'#cbab85',INK,.8)
        rect(c,x-3,g-11,x+12,g,'#b09070',INK,.8)
    for x in (26,589,928):
        rect(c,x-3,155,x+4,165,'#bd915d',DARK,.8)


def gantry(c):
    inspection_gantry(c)
    w,h=c.size;g=h-12
    for x in range(35,w-26,42):
        c.disk((x,34),2.1,'#c5ab80',DARK,.6)
    # Winch motor and cable drum sit in the existing truss envelope.
    x=w*.55
    rect(c,x-28,45,x+28,64,'#a7894e',INK,1)
    c.disk((x-16,55),8,'#666c63',INK,1)
    for yy in range(48,62,4):c.line([(x+4,yy),(x+22,yy)],'#5e6356',.9)
    for x in (26,w-26):
        for y in (117,171,225):
            rect(c,x-7,y,x+7,y+5,'#b5ab90',INK,.65)
        for i in range(3):
            yy=g-34+i*8
            c.poly([(x-8,yy),(x+8,yy),(x+8,yy+4),(x-8,yy+4)],'#d5ae65' if i%2==0 else '#4a4d49',None)


def authority_building(c,checkpoint=False):
    # Full-size public entry: 112 by 216 logical units on the transit office;
    # checkpoint is scaled 1.14 so its smaller local opening reaches 216.
    w,h=c.size;g=h-12; dw=100 if checkpoint else 112; dh=190 if checkpoint else 216
    masonry(c,15,61,w-15,g,GA_STONE)
    rect(c,10,48,w-10,66,NAVY,GA_EDGE,1.3)
    rect(c,22,36,w-22,48,'#b9adc0',GA_EDGE,1)
    c.line([(13,49),(w-13,49)],GA_GOLD,1.4)
    ga_emblem(c,w/2,31,18)
    for x in (22,w-34):
        rect(c,x,68,x+12,g,'#a59ab0',GA_EDGE,1)
        rect(c,x-2,g-12,x+14,g,GA_STONE,GA_EDGE,.9)
    plaque(c,36,78,w-72,36,'GATE ADMINISTRATION' if checkpoint else 'TRANSIT OFFICE',2.2 if checkpoint else 2.8,NAVY)
    x=w-45-dw
    rect(c,x-6,g-dh-7,x+dw+6,g,NAVY,GA_EDGE,1.3)
    rect(c,x,g-dh,x+dw,g,'#43566e',NAVY,1)
    rect(c,x+7,g-dh+8,x+dw-7,g-dh+55,'#7896aa',GA_EDGE,.8)
    c.line([(x+dw/2,g-dh+8),(x+dw/2,g-2)],'#a9adba',1.6)
    for xx in (x+dw/2-9,x+dw/2+9):c.disk((xx,g-96),2.5,GA_GOLD,None)
    for xx in (x-10,x+dw+10):
        rect(c,xx-3,g-dh+10,xx+3,g-dh+24,GA_GOLD,NAVY,.7)
    # Broad service window and a shallow panel of engraved masonry.
    wx=43; ww=x-wx-18
    rect(c,wx-3,140,wx+ww+3,219,NAVY,GA_EDGE,1)
    rect(c,wx,144,wx+ww,215,'#5e8298',None)
    c.line([(wx+ww/2,144),(wx+ww/2,215)],GA_STONE,1.5)
    c.line([(wx,181),(wx+ww,181)],GA_STONE,1.5)
    rect(c,wx-4,216,wx+ww+4,222,GA_STONE,GA_EDGE,1)
    for y in (245,270,295):
        rect(c,wx+7,y,wx+ww-7,y+12,'#b4aabc',GA_EDGE,.65)
    rect(c,12,g-7,w-12,g,'#9c93a8',GA_EDGE,.9)


def interior_wall(c):
    # A 1300-unit room for a 960-unit exterior. Two adult-scale levels.
    w,h=c.size;g=h-12
    rect(c,12,14,w-12,g,'#85644e',DARK,1.6)
    for x in range(30,w-26,31):
        c.line([(x,25),(x,g-148)],'#9b7b5e',.7)
        for y in range(45,g-154,55):c.poly([(x,y-7),(x+4,y),(x,y+7),(x-4,y)],'#b18d66',None)
    rect(c,14,g-138,w-14,g,'#674632',DARK,1.5)
    for x in range(24,w-40,48):rect(c,x,g-127,x+38,g-15,'#8c6347',DARK,.8)
    rect(c,10,g-144,w-10,g-132,LIGHT,DARK,1.2)
    rect(c,10,14,w-10,32,'#523a2c',DARK,1.4)
    for x in (40,430,850,1220):rect(c,x,33,x+13,g,'#aa8159',DARK,1.2)
    for x in (126,476,875):
        window(c,x,95,136,161,True)
        c.poly([(x-9,88),(x+24,88),(x+13,155),(x+23,263),(x-9,263)],'#894a40',DARK,1)
        c.poly([(x+145,88),(x+112,88),(x+123,155),(x+113,263),(x+145,263)],'#894a40',DARK,1)
        c.line([(x-12,83),(x+148,83)],'#c4a075',3)
    # The only depicted door is the exit back to the street, with the same
    # 112 by 216 opening as the generic lobby standard.
    x=63; y=g-216
    rect(c,x-8,y-8,x+120,g,'#c9a277',DARK,1.4)
    rect(c,x,y,x+112,g,'#4c615e',DARK,1.2)
    rect(c,x+9,y+10,x+103,y+70,'#79918a',DARK,1)
    for yy in (y+84,y+149):rect(c,x+10,yy,x+102,yy+51,'#5b7168',DARK,.8)
    c.disk((x+91,y+119),4,GOLD,DARK,.7)
    rect(c,x+16,y-35,x+96,y-13,'#405550',DARK,.8)
    from .frontier_mesa_town import text
    text(c,'EXIT',x+56,y-29,70,2.5)
    for xx in (x-18,x+130,850,1195):
        c.line([(xx,g-239),(xx,g-228)],IRON,2)
        rect(c,xx-6,g-228,xx+6,g-211,'#f2c87c',DARK,.8)
    rect(c,10,g-12,w-10,g,'#533b2e',DARK,1)


def interior_gallery(c):
    w,h=c.size;g=100;x0=12;x1=w-12
    rect(c,x0,g,x1,g+19,'#9b7049',DARK,1.4)
    rect(c,x0,g,x1,g+5,'#d5b184',DARK,.8)
    for x in range(23,w-14,40):
        c.line([(x,g+6),(x,g+17)],'#664932',1)
    for x in range(30,w-28,135):
        c.line([(x,g+19),(x,g+76)],WOOD,5)
        c.line([(x,g+76),(x+min(45,w-20-x),g+20)],WOOD,5)
    for yy in (20,66):rect(c,x0,yy,x1,yy+5,'#7a5439',DARK,.8)
    for x in range(18,w-13,28):
        c.line([(x,25),(x,g)],'#8d6244',3.5)
        c.line([(x-1,27),(x-1,g-1)],'#c49b6a',.8)
    for x in (18,w-18):
        rect(c,x-5,17,x+5,g,'#9a714b',DARK,1);c.disk((x,15),5,GOLD,DARK,.8)


def interior_stair(c):
    stairs(c,450,300,False)


def stool(c):
    w,h=c.size;g=h-12
    for x in (19,w-19):c.line([(x,35),(x,g)],WOOD,4)
    c.line([(19,g-15),(w-19,g-15)],WOOD,3)
    rect(c,12,25,w-12,35,'#b78a5b',DARK,1)
    rect(c,14,21,w-14,26,'#cda476',DARK,.8)


GROUPS=(
 ('saloon_front',(480,400),saloon_front,'wood'),
 ('festival_stage',(380,238),stage,'wood'),
 ('festival_banner',(100,214),festival_banner,'wood'),
 ('engine_house',(960,380),engine_house,'stone'),
 ('inspection_gantry',(540,290),gantry,'metal'),
 ('authority_checkpoint',(350,365),partial(authority_building,checkpoint=True),'stone'),
 ('authority_office',(320,385),authority_building,'stone'),
 ('saloon_wall',(1300,710),interior_wall,'wood'),
 ('saloon_gallery',(574,190),interior_gallery,'wood'),
 ('saloon_stair',(474,480),interior_stair,'wood'),
 ('stool',(58,84),stool,'wood'),
)
ART={f'frontier_venue_{n}':flat_art(size,fn,mat) for n,size,fn,mat in GROUPS}
ROLES={k:'middle' for k in ART}
TARGETS=targets(ART)
