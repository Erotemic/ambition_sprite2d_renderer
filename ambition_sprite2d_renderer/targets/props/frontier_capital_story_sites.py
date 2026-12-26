"""Frontal, independently placed scenery for capital story venues.

The capital is not enlarged into new runtime rooms here. The preview
composition uses this kit for a social terrace, civic gathering space, rail
service siding, and a separate Authority gate compound in the desert.
"""
from functools import partial
from math import sin, pi

from ._flat_scenery_art import western_art as flat_art
from ._incidental_prop_art import targets
from .frontier_desert_biomes import rect, steel_beam
from .frontier_capital_layers import window, INK, TEAL_D, GOLD, CREAM, IRON
from .frontier_capital_metro import masonry, stairs
from .frontier_mesa_town import text, plank_wall

WOOD='#795039'; DARK='#44322e'; LIGHT='#c39b70'; BRICK='#a46653'
NAVY='#29365e'; NAVY_LIGHT='#52668e'; GA_STONE='#d6cedc'; GA_EDGE='#77738a'; GA_GOLD='#e2b85c'


def plaque(c,x,y,w,h,label,unit=3,col=TEAL_D):
    rect(c,x,y,x+w,y+h,col,INK,1.4)
    rect(c,x+3,y+3,x+w-3,y+h-3,col,CREAM,.8)
    text(c,label,x+w/2,y+(h-unit*6)/2,w-8,unit)


def saloon(c):
    w,h=c.size;g=h-12
    masonry(c,22,70,w-22,g,BRICK)
    plank_wall(c,34,80,w-34,g-13,'#92694e',223)
    # Tall false front, ornamental cornice and a shallow parapet silhouette.
    c.poly([(16,75),(16,52),(96,52),(110,34),(w-110,34),(w-96,52),(w-16,52),(w-16,75)],'#b48b65',DARK,2)
    rect(c,12,68,w-12,78,TEAL_D,DARK,1.8)
    for x in range(29,w-20,27):rect(c,x,77,x+7,87,'#d6b386',DARK,.7)
    for x in (30,w-44):rect(c,x,87,x+14,g-12,'#c5a47e',DARK,1.2)
    for x in (77,205,333):
        window(c,x,102,72,79,True)
        for u in (x-10,x+78):rect(c,u,103,u+7,181,'#bca582',DARK,.8)
        rect(c,x-8,184,x+80,190,'#dfbb8c',DARK,.8)
    plaque(c,105,203,w-210,44,'SALOON',4.5)
    # Boardwalk canopy, all in the front elevation, including the braces.
    rect(c,12,257,w-12,269,'#3c5d5b',DARK,1.6)
    for x in (30,144,w-144,w-30):
        rect(c,x-4,269,x+4,g-9,LIGHT,DARK,.8)
        c.line([(x,282),(x+18 if x<w/2 else x-18,269)],DARK,2.8)
    for x in (58,w-132):
        window(c,x,286,73,67,True)
        c.line([(x+4,300),(x+68,300)],'#b69e7b',.9)
    rect(c,w/2-48,273,w/2+48,g-9,'#302a2b','#d2b084',2)
    for side in (-1,1):
        x=w/2+side*24
        c.poly([(x-22,314),(x-22,358),(x+22,358),(x+22,314),(x,309)],WOOD,INK,1.2)
        for u in range(-15,16,10):c.line([(x+u,318),(x+u,355)],'#ac815a',1.1)
    for x in (w/2-70,w/2+70):
        c.line([(x,274),(x,283)],IRON,2)
        rect(c,x-6,283,x+6,301,'#e9b86b',DARK,1.1)
        rect(c,x-8,281,x+8,285,DARK,None);rect(c,x-8,301,x+8,305,DARK,None)
    rect(c,10,g-10,w-10,g,WOOD,DARK,1.2)
    c.line([(12,g-10),(w-12,g-10)],CREAM,1.5)
    for x in range(18,w-12,35):c.line([(x,g-8),(x,g-1)],DARK,.8)


def festival_stage(c):
    w,h=c.size;g=h-12
    # A raised, empty stage with a decorative proscenium. Furniture and
    # seasonal decoration are separate cards, so it can host many events.
    rect(c,12,g-37,w-12,g,'#9e7851',DARK,1.4)
    for x in range(20,w-12,30):c.line([(x,g-35),(x,g-2)],'#75533d',.8)
    rect(c,9,g-42,w-9,g-34,'#d8b68b',DARK,1.1)
    for x in (32,w-32):
        rect(c,x-5,66,x+5,g-42,'#93724e',DARK,1.2)
        rect(c,x-10,68,x+10,76,LIGHT,DARK,.8)
        c.line([(x,95),(x+(24 if x<w/2 else -24),74)],DARK,2.4)
    c.poly([(14,67),(64,34),(w-64,34),(w-14,67)],'#9d5849',DARK,1.6)
    c.poly([(41,64),(w/2,39),(w-41,64)],'#b66d55',None)
    rect(c,10,67,w-10,78,'#e0c194',DARK,1)
    for x in range(26,w-25,34):
        c.poly([(x,78),(x+22,78),(x+22,90),(x+11,98),(x,90)],'#456c6c' if x%3 else '#b85f47',DARK,.65)
    # Two folded curtain strips, leaving the stage centre open.
    for x in (44,w-82):
        c.poly([(x,80),(x+35,80),(x+21,156),(x+32,g-43),(x,g-43)],'#804b3e',DARK,1)
        c.line([(x+9,83),(x+12,151),(x+7,g-45)],'#c88a69',1.3)


def festival_stall(c,kind):
    w,h=c.size;g=h-12
    pal=('#af6548','#517e78','#ad884f');col=pal[kind]
    for x in (19,w-19):rect(c,x-3,36,x+3,g,WOOD,DARK,1)
    for i,x in enumerate(range(13,w-15,18)):
        c.poly([(x,21),(x+18,21),(x+21,54),(x-2,54)],col if i%2==0 else '#e7c69c',DARK,.6)
    rect(c,10,54,w-10,61,'#d8b585',DARK,1)
    rect(c,14,g-51,w-14,g,WOOD,DARK,1.1)
    for x in range(22,w-18,15):c.line([(x,g-48),(x,g-2)],'#b88e62',.8)
    rect(c,9,g-56,w-9,g-46,LIGHT,DARK,1.2)
    for i,x in enumerate(range(27,w-20,26)):
        if kind==0:
            c.oval((x,g-62),11,7,'#d2a05a',DARK,.7);c.line([(x-4,g-65),(x+3,g-60)],CREAM,.8)
        elif kind==1:
            rect(c,x-7,g-73,x+7,g-56,('#a8b3a0','#be8a55','#597a75')[i%3],DARK,.8)
        else:
            c.poly([(x-8,g-57),(x-5,g-70),(x+7,g-70),(x+10,g-57)],'#b3815b',DARK,.7)


def bunting(c):
    w,h=c.size;g=h-12; left=15; right=w-15
    for x in (left,right):
        rect(c,x-3,12,x+3,g,WOOD,DARK,1);c.disk((x,10),4,GOLD,DARK,.8)
    points=[(left+(right-left)*i/64,17+19*sin(pi*i/64)) for i in range(65)]
    c.line(points,'#5b5042',1.7)
    for i in range(1,20):
        t=i/20;x=left+(right-left)*t;y=17+19*sin(pi*t)
        c.poly([(x-7,y),(x+7,y),(x+2,y+18)],('#b7624a','#ddbc7f','#507a77')[i%3],DARK,.6)


def yard_shed(c):
    w,h=c.size;g=h-12
    masonry(c,18,83,w-18,g,'#9e6f57')
    # High ventilated workshop roof, railway-sized arched bay openings.
    c.poly([(12,84),(60,43),(w/2,27),(w-60,43),(w-12,84)],TEAL_D,INK,1.8)
    c.line([(61,43),(w/2,28),(w-61,43)],'#85a19b',1.6)
    rect(c,10,79,w-10,94,'#c3aa83',INK,1.2)
    for x in (90,265,630,810):
        if x+48<w-20:window(c,x,112,48,38,True)
    for x,ww in ((34,548),(614,304)):
        c.poly([(x,g),(x,185),(x+26,162),(x+ww-26,162),(x+ww,185),(x+ww,g)],'#d0af88',INK,1.4)
        c.poly([(x+9,g),(x+9,190),(x+30,174),(x+ww-30,174),(x+ww-9,190),(x+ww-9,g)],'#333c3d',None)
        # Interior braces and hanging lamps are within the shadowed bay.
        c.line([(x+21,183),(x+ww-22,183)],'#7c8074',2)
        c.line([(x+ww/2,176),(x+ww/2,195)],'#898375',2)
        rect(c,x+ww/2-8,196,x+ww/2+8,203,'#efc989',None)
        for u in (x+18,x+ww-18):rect(c,u,192,u+4,g,'#6d6257',None)
    plaque(c,w/2-147,102,294,39,'ENGINE HOUSE',3.5)
    for x in (20,601,w-25):rect(c,x,95,x+7,g,'#d1aa80',INK,.8)


def inspection_gantry(c):
    w,h=c.size;g=h-12
    for x in (26,w-26):
        steel_beam(c,(x,33),(x,g),9)
        rect(c,x-15,g-9,x+15,g,'#b4a795',INK,1.1)
        for y in range(53,g-20,37):c.bolt((x,y),2,'#c2bfa7')
    rect(c,10,24,w-10,45,'#8c6652',INK,1.5)
    for i,x in enumerate(range(25,w-45,70)):
        steel_beam(c,(x,48),(min(x+65,w-22),79),4)
        steel_beam(c,(min(x+65,w-22),79),(min(x+70,w-22),48),4)
    steel_beam(c,(23,80),(w-23,80),5)
    for x in (26,w-26):steel_beam(c,(x,109),(x+(38 if x<w/2 else -38),80),5)
    rect(c,w*.55-19,42,w*.55+19,65,'#8b7c58',INK,1.2)
    c.disk((w*.55,66),6,IRON,INK,1);c.line([(w*.55,72),(w*.55,137)],IRON,2.1)
    c.line([(w*.55,137),(w*.55-7,147),(w*.55+2,152),(w*.55+8,145)],'#b9a078',3)
    for x in (76,w-76):rect(c,x-9,84,x+9,92,'#edc68a',INK,.7)


def service_tools(c):
    w,h=c.size;g=h-12
    rect(c,12,g-58,83,g,'#607779',INK,1.3)
    for y in range(g-47,g-5,10):
        rect(c,16,y,79,y+8,'#7d9390',INK,.8);c.line([(40,y+4),(57,y+4)],CREAM,1)
    rect(c,8,g-63,88,g-57,'#9b7650',INK,1)
    for x in (26,56):c.disk((x,g-3),3,IRON,None)
    rect(c,113,g-35,151,g,'#aa8454',INK,1.1)
    for y in range(g-30,g,8):c.line([(114,y),(150,y)],WOOD,.7)
    c.line([(151,g-8),(172,g-51)],IRON,4)
    c.disk((172,g-51),5,'#9faaa0',INK,.8)
    for i in range(3):c.oval((198,g-7-i*5),16,5,'#686b63',INK,1)


def apron(c,kind):
    w,h=c.size;g=h-12; top=18
    col='#b1a28b' if not kind else '#aaa2b5'
    rect(c,10,top,w-10,g,col,INK,1.3)
    for y in range(top+15,g,17):
        c.line([(11,y),(w-11,y)],'#80796f',.75)
        for x in range(32+(y%3)*12,w-15,54):c.line([(x,y-15),(x,y)],'#93887d',.7)
    rect(c,8,top-5,w-8,top+5,CREAM if not kind else GA_STONE,INK,1.4)
    for x in range(38,w-30,120):
        if not kind:rect(c,x,g-15,x+16,g,'#7e7161',INK,.7)
        else:rect(c,x,g-15,x+7,g,NAVY_LIGHT,None)


def lift_guide(c):
    w,h=c.size;g=h-12
    # Reusable section: guide rails and tie plates, no extruded shaft.
    for x in (20,w-20):
        steel_beam(c,(x,8),(x,g),5)
        for y in range(17,g-10,52):
            rect(c,x-7,y-6,x+7,y+6,'#7a7b71',INK,.8);c.bolt((x,y),2,GOLD)
    for y in range(26,g-10,82):
        steel_beam(c,(20,y),(w-20,y),2.4)
    for x in (w/2-10,w/2+10):c.line([(x,7),(x,g)],'#645d50',1.8)


def lift_head(c):
    w,h=c.size;g=h-12
    for x in (24,w-24):steel_beam(c,(x,g),(x,53),7)
    for x in (24,w-24):
        steel_beam(c,(x,53),(w/2,24),6);steel_beam(c,(x,g-31),(w/2,53),4)
        rect(c,x-10,g-10,x+10,g,'#a68d70',INK,1)
    rect(c,12,48,w-12,64,'#a6734f',INK,1.3)
    for x in (w*.32,w*.68):
        c.disk((x,50),15,IRON,INK,1.5);c.disk((x,50),6,'#b0b1a2',INK,1)
    plaque(c,w/2-63,73,126,28,'LIFT',2.8)


def lift_car(c):
    w,h=c.size;g=h-12
    rect(c,10,g-12,w-10,g,WOOD,INK,1.2)
    rect(c,13,17,w-13,26,'#7d908a',INK,1.2)
    for x in (16,w-16):steel_beam(c,(x,25),(x,g-12),5)
    for x in range(27,w-24,13):c.line([(x,46),(x,g-13)],'#7f8a81',1.4)
    for y in (46,64,83):c.line([(18,y),(w-18,y)],'#8c9588',1.2)
    rect(c,13,g-18,w-13,g-12,'#b49a74',INK,.8)


def ga_emblem(c,x,y,r):
    c.disk((x,y),r,NAVY,GA_GOLD,1.5)
    c.poly([(x,y-r*.67),(x-r*.58,y+r*.4),(x+r*.58,y+r*.4)],GA_GOLD,None)
    c.poly([(x,y-r*.36),(x-r*.28,y+r*.2),(x+r*.28,y+r*.2)],NAVY,None)


def ga_checkpoint(c):
    w,h=c.size;g=h-12
    # Deliberately different palette and institutional architecture.
    rect(c,18,62,w-18,g,GA_STONE,GA_EDGE,1.7)
    rect(c,11,53,w-11,69,NAVY,INK,1.2)
    rect(c,26,41,w-26,53,'#c5b8c8',GA_EDGE,1.2)
    for x in (24,w-36):rect(c,x,70,x+12,g,'#a39aaf',GA_EDGE,1)
    for y in range(82,g,22):c.line([(38,y),(w-39,y)],'#b5aabc',.8)
    plaque(c,32,79,w-64,40,'GATE AUTHORITY',3.1,NAVY)
    rect(c,47,139,150,g-43,'#55718e',NAVY,1.4)
    for x in (79,114):c.line([(x,140),(x,g-44)],GA_STONE,1.3)
    c.line([(48,163),(149,163)],GA_STONE,1.4)
    rect(c,181,133,w-43,g,'#343c52',NAVY,1.5)
    rect(c,192,145,w-54,g,'#50617d',GA_EDGE,.8)
    for y in range(150,g-7,12):c.line([(194,y),(w-56,y)],'#71809b',1)
    for x in (34,w-34):
        rect(c,x-7,121,x+7,134,GA_GOLD,NAVY,1)
    ga_emblem(c,w/2,35,19)


def ga_portico(c):
    w,h=c.size;g=h-12;cx=w/2
    # A monumental but open rectangular entrance with a high central arch.
    # Ring is a separate canonical asset, not painted into this facade.
    for x in (24,w-94):
        rect(c,x,94,x+70,g,GA_STONE,GA_EDGE,1.4)
        rect(c,x+11,110,x+59,g-18,'#b5aabd',GA_EDGE,.8)
        for y in range(123,g-22,32):c.line([(x+12,y),(x+58,y)],GA_EDGE,.7)
        rect(c,x-5,g-13,x+75,g,'#a69bad',GA_EDGE,1)
        rect(c,x+20,125,x+50,229,NAVY,GA_GOLD,1)
        ga_emblem(c,x+35,149,10)
    c.poly([(16,96),(88,53),(cx,22),(w-88,53),(w-16,96)],GA_STONE,GA_EDGE,2)
    c.poly([(63,88),(cx,40),(w-63,88)],'#a79caf',None)
    rect(c,12,91,w-12,111,NAVY,GA_EDGE,1.2)
    c.line([(15,91),(w-15,91)],GA_GOLD,2)
    ga_emblem(c,cx,69,21)
    for x in (59,w-59):
        rect(c,x-6,113,x+6,129,GA_GOLD,NAVY,1)


def ga_fence(c):
    w,h=c.size;g=h-12
    for x in range(16,w-12,57):
        rect(c,x-4,19,x+4,g,NAVY,GA_EDGE,1)
        c.poly([(x-5,20),(x,10),(x+5,20)],GA_GOLD,NAVY,.8)
        rect(c,x-7,g-7,x+7,g,GA_STONE,GA_EDGE,.8)
    for y in (38,g-19):rect(c,12,y,w-12,y+4,NAVY,GA_EDGE,.8)
    for x in range(25,w-15,17):c.line([(x,38),(x,g-18)],NAVY_LIGHT,1.5)


def ga_waymarker(c):
    w,h=c.size;g=h-12;cx=w/2
    rect(c,cx-4,54,cx+4,g,NAVY,GA_EDGE,1)
    rect(c,cx-10,g-7,cx+10,g,GA_STONE,GA_EDGE,.8)
    c.poly([(12,24),(w-34,24),(w-9,49),(w-34,74),(12,74)],NAVY,GA_GOLD,1.5)
    text(c,'GATE',cx-8,37,w-50,3.1)
    ga_emblem(c,cx,13,8)


def saloon_wall(c):
    w,h=c.size;g=h-12
    rect(c,12,14,w-12,g,'#92735c',DARK,2)
    for x in range(26,w-25,30):
        c.line([(x,20),(x,g-138)],'#a68a70',.8)
        for y in range(47,g-152,47):c.poly([(x,y-6),(x+4,y),(x,y+6),(x-4,y)],'#b99c78',None)
    rect(c,14,g-134,w-14,g,'#76513d',DARK,1.5)
    for x in range(24,w-43,43):rect(c,x,g-124,x+32,g-15,'#8c6548',DARK,.8)
    rect(c,10,g-140,w-10,g-128,LIGHT,DARK,1.2)
    rect(c,10,14,w-10,31,'#563d32',DARK,1.4)
    for x in (40,400,760,1120):rect(c,x,33,x+12,g,'#b18a63',DARK,1.2)
    for x in (85,472,846):
        rect(c,x,82,x+130,231,'#513f36',DARK,2)
        rect(c,x+9,91,x+121,222,'#e2b57f',None)
        for xx in (x+42,x+86):c.line([(xx,92),(xx,221)],'#92765c',3)
        for yy in (132,178):c.line([(x+10,yy),(x+120,yy)],'#92765c',3)
        c.poly([(x-6,76),(x+29,76),(x+15,143),(x+23,226),(x-6,226)],'#8d4840',DARK,1)
        c.poly([(x+136,76),(x+101,76),(x+115,143),(x+107,226),(x+136,226)],'#8d4840',DARK,1)
    # Doorway, baseboard and stage-side entrance to the street.
    rect(c,w-127,g-164,w-32,g,'#3e302d',LIGHT,2)
    rect(c,w-118,g-155,w-41,g,'#70503d',DARK,1.2)
    c.disk((w-51,g-57),4,GOLD,DARK,1)
    rect(c,10,g-13,w-10,g,'#644331',DARK,1.2)


def bar(c):
    w,h=c.size;g=h-12
    rect(c,18,22,w-18,177,'#47362e',DARK,1.6)
    for j,y in enumerate((65,117,169)):
        for i,x in enumerate(range(30,w-29,22)):
            bh=17+(i*7+j*3)%13; col=('#6f8b73','#b78449','#a2ada1','#8c5550')[i%4]
            rect(c,x,y-bh,x+11,y-3,col,DARK,.7)
            rect(c,x+3,y-bh-7,x+8,y-bh,col,DARK,.5)
            rect(c,x+2,y-13,x+9,y-8,'#d6ba8a',None)
        rect(c,15,y,w-15,y+6,LIGHT,DARK,.9)
    rect(c,10,g-80,w-10,g,WOOD,DARK,1.5)
    for x in range(25,w-22,44):rect(c,x,g-66,x+34,g-12,'#966d49',DARK,1.2)
    rect(c,8,g-87,w-8,g-75,'#c49c6c',DARK,1.3)
    rect(c,12,g-12,w-12,g,'#4b3328',DARK,.8)
    for x in range(48,w-30,88):
        c.line([(x,g-11),(x,g-4)],GOLD,2)


def piano(c):
    w,h=c.size;g=h-12
    rect(c,20,26,w-19,g-14,'#67462f',DARK,1.5)
    rect(c,14,20,w-13,34,'#b18356',DARK,1.4)
    rect(c,30,42,w-30,91,'#855b3e',DARK,1)
    rect(c,12,98,w-11,117,'#c8a47a',DARK,1.2)
    for x in range(18,w-15,7):
        rect(c,x,103,x+6,115,CREAM,DARK,.5)
        if x%5:rect(c,x+3,103,x+6,110,DARK,None)
    for x in (25,w-29):rect(c,x,g-19,x+8,g,WOOD,DARK,1)
    c.line([(w/2-7,g-20),(w/2-7,g-12),(w/2+4,g-12)],GOLD,1.7)


def saloon_table(c):
    w,h=c.size;g=h-12
    for x in (22,w-22):
        rect(c,x-3,g-27,x+3,g,WOOD,DARK,1)
        rect(c,x-9,g-31,x+9,g-25,LIGHT,DARK,1)
        c.line([(x-8,g-31),(x-8,g-54)],WOOD,3)
    rect(c,w/2-4,g-45,w/2+4,g,WOOD,DARK,1.1)
    rect(c,w/2-21,g-4,w/2+21,g,WOOD,DARK,1)
    rect(c,31,g-52,w-31,g-42,LIGHT,DARK,1.4)
    for x in (w/2-14,w/2+16):
        rect(c,x-4,g-63,x+4,g-52,'#d2aa68',DARK,.8)
        c.line([(x-4,g-63),(x+4,g-63)],CREAM,.7)


def ga_office(c):
    w,h=c.size;g=h-12
    rect(c,14,57,w-14,g,GA_STONE,GA_EDGE,1.6)
    rect(c,9,46,w-9,62,NAVY,GA_EDGE,1.4)
    rect(c,22,34,w-22,46,'#b4a8bd',GA_EDGE,1)
    for x in (24,w-36):rect(c,x,64,x+12,g,'#a9a0b2',GA_EDGE,1)
    plaque(c,37,72,w-74,30,'TRANSIT OFFICE',2.4,NAVY)
    for x in (45,118):
        rect(c,x,121,x+54,181,NAVY,GA_EDGE,1.4)
        rect(c,x+4,125,x+50,177,'#7a99ab',None)
        c.line([(x+27,125),(x+27,177)],GA_STONE,1.1)
        c.line([(x+4,150),(x+50,150)],GA_STONE,1.1)
    rect(c,w-77,g-89,w-30,g,NAVY,GA_EDGE,1.3)
    rect(c,w-71,g-83,w-36,g-7,'#63728e',GA_EDGE,.8)
    c.disk((w-42,g-33),2,GA_GOLD,None)
    ga_emblem(c,w/2,29,14)


def chandelier(c):
    w,h=c.size;cx=w/2
    c.line([(cx,8),(cx,61)],DARK,3)
    c.disk((cx,8),3,GOLD,DARK,.7)
    c.oval((cx,70),52,12,'#77523a',DARK,1.2)
    c.line([(cx-51,67),(cx,44),(cx+51,67)],'#a68155',2.2)
    for x in (cx-42,cx-14,cx+14,cx+42):
        c.line([(x,67),(x,47)],DARK,2)
        rect(c,x-5,43,x+5,60,'#f0c887',DARK,.8)
        c.poly([(x-3,43),(x,34),(x+3,43)],'#ffe3a3',None)
    c.disk((cx,87),5,GOLD,DARK,.8)


def piano_stage(c):
    w,h=c.size;g=h-12
    rect(c,12,14,w-12,g,WOOD,DARK,1.5)
    rect(c,9,11,w-9,18,LIGHT,DARK,1)
    for x in range(25,w-15,25):c.line([(x,20),(x,g-2)],'#ab8058',.8)
    rect(c,w-68,g-10,w-12,g,'#af8458',DARK,1)


def floor_strip(c):
    w,h=c.size;g=h-12
    rect(c,8,12,w-8,g,'#79543d',DARK,1.5)
    for y in range(26,g,16):c.line([(9,y),(w-9,y)],'#4f372d',1)
    for x in range(18,w-12,57):c.line([(x,14),(x,g-2)],'#997450',.8)
    c.line([(9,12),(w-9,12)],LIGHT,1.8)


GROUPS=(
 ('saloon',(480,400),saloon,'wood','middle'),
 ('festival_stage',(380,238),festival_stage,'wood','middle'),
 *((f'festival_stall_{i}',(148,166),partial(festival_stall,kind=i),'wood','middle') for i in range(3)),
 ('bunting',(700,188),bunting,'wood','middle'),
 ('engine_house',(960,380),yard_shed,'stone','middle'),
 ('inspection_gantry',(540,290),inspection_gantry,'metal','middle'),
 ('service_tools',(232,112),service_tools,'metal','middle'),
 ('rail_apron',(1400,82),partial(apron,kind=0),'stone','terrain'),
 ('authority_apron',(1660,82),partial(apron,kind=1),'stone','terrain'),
 ('lift_guide',(156,292),lift_guide,'metal','middle'),
 ('lift_head',(174,150),lift_head,'metal','middle'),
 ('lift_car',(138,132),lift_car,'metal','middle'),
 ('authority_checkpoint',(350,300),ga_checkpoint,'stone','middle'),
 ('authority_portico',(500,430),ga_portico,'stone','middle'),
 ('authority_fence',(300,104),ga_fence,'metal','middle'),
 ('authority_office',(320,250),ga_office,'stone','middle'),
 ('incline_stair',(172,246),partial(stairs,reverse=True),'stone','middle'),
 ('authority_marker',(166,146),ga_waymarker,'metal','middle'),
 ('saloon_wall',(1300,530),saloon_wall,'wood','background'),
 ('saloon_bar',(440,278),bar,'wood','middle'),
 ('saloon_piano',(154,160),piano,'wood','middle'),
 ('saloon_table',(130,100),saloon_table,'wood','middle'),
 ('saloon_floor',(1300,98),floor_strip,'wood','terrain'),
 ('chandelier',(140,100),chandelier,'metal','middle'),
 ('piano_stage',(248,58),piano_stage,'wood','middle'),
)
ART={f'frontier_story_{n}':flat_art(size,fn,mat) for n,size,fn,mat,role in GROUPS}
ROLES={f'frontier_story_{n}':role for n,size,fn,mat,role in GROUPS}
TARGETS=targets(ART)
