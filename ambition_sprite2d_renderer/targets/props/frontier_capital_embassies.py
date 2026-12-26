"""Unassigned diplomatic premises on the capital's western upper terrace.

Front elevations, not perspective-painted buildings. These are neutral
shells: assigning a mission, flag, staff or diplomatic status is story work.
"""
from math import sin, cos, pi

from ._flat_scenery_art import western_art as flat_art
from ._incidental_prop_art import targets
from .frontier_desert_biomes import rect
from .frontier_capital_layers import window, INK, TEAL_D, GOLD, CREAM, IRON
from .frontier_capital_metro import masonry
from .frontier_capital_story_sites import plaque


PALE = '#d6c2a1'
SHADOW = '#857360'
GLASS = '#496b70'


def arched_window(c,x,y,w,h,stone,lit=False):
    # A planar arched opening, with stone surrounds and divided glazing.
    pts=[(x,y+h),(x,y+w*.5)]
    pts += [(x+w*.5+w*.5*cos(i/24*pi),y+w*.5-w*.5*sin(i/24*pi)) for i in range(24,-1,-1)]
    pts += [(x+w,y+h)]
    c.poly(pts,stone,INK,1.2)
    a=5
    pts=[(x+a,y+h-4),(x+a,y+w*.5)]
    pts += [(x+w*.5+(w*.5-a)*cos(i/24*pi),y+w*.5-(w*.5-a)*sin(i/24*pi)) for i in range(24,-1,-1)]
    pts += [(x+w-a,y+h-4)]
    c.poly(pts,'#c4a46c' if lit else GLASS,INK,.8)
    c.line([(x+w/2,y+7),(x+w/2,y+h-5)],stone,1.8)
    c.line([(x+5,y+h*.55),(x+w-5,y+h*.55)],stone,1.6)
    rect(c,x-4,y+h-2,x+w+4,y+h+5,stone,SHADOW,.8)


def door(c,x,y,w,g,col=TEAL_D):
    rect(c,x-5,y-5,x+w+5,g,PALE,SHADOW,1.4)
    rect(c,x,y,x+w,g,col,INK,1.2)
    c.line([(x+w/2,y+2),(x+w/2,g-2)],PALE,1.2)
    for i in (x+8,x+w/2+5):
        rect(c,i,y+9,i+w/2-13,g-27,'#526c6a',SHADOW,.9)
    c.disk((x+w/2-5,g-31),2,GOLD,None)
    c.disk((x+w/2+5,g-31),2,GOLD,None)


def stone_mission(c):
    w,h=c.size;g=h-12;cx=w/2
    masonry(c,19,88,w-19,g,'#b99c79')
    # Raised central gable and contrasting stone wings.
    rect(c,12,70,w-12,91,TEAL_D,INK,1.4)
    c.poly([(cx-106,77),(cx,22),(cx+106,77)],PALE,INK,1.5)
    c.poly([(cx-77,70),(cx,34),(cx+77,70)],'#ae967a',SHADOW,.8)
    c.disk((cx,56),12,GLASS,PALE,1.5)
    for x in (24,w-38):rect(c,x,93,x+14,g-8,PALE,SHADOW,1.1)
    rect(c,21,165,w-21,177,PALE,SHADOW,1.1)
    for x in (51,137,w-183,w-97):
        if x+42<cx-55 or x>cx+55:arched_window(c,x,104,42,54,PALE)
    for x in (51,w-98):arched_window(c,x,212,49,83,PALE,True)
    # Two tall pilasters and an entrance recessed in a contrasting dark plane.
    for x in (cx-83,cx+62):
        rect(c,x,180,x+21,g-13,'#d5bf9b',SHADOW,1.1)
        rect(c,x-5,177,x+26,187,PALE,SHADOW,1)
        rect(c,x-4,g-19,x+25,g-9,PALE,SHADOW,1)
    rect(c,cx-94,172,cx+94,184,PALE,SHADOW,1)
    door(c,cx-48,g-102,96,g)
    plaque(c,cx-89,139,178,26,'EMBASSY',3.1)
    rect(c,14,g-6,w-14,g,'#b49a77',INK,.9)


def brick_mission(c):
    w,h=c.size;g=h-12;cx=w/2
    masonry(c,22,69,w-22,g,'#986854')
    # Asymmetric stepped parapet, taller central bay and dark bronze trim.
    c.poly([(16,74),(16,53),(102,53),(102,36),(cx-70,36),(cx-70,17),(cx+70,17),(cx+70,36),(w-102,36),(w-102,53),(w-16,53),(w-16,74)],'#b2a68c',INK,1.5)
    rect(c,14,67,w-14,79,'#415e61',INK,1.5)
    for x in (29,99,w-116,w-46):rect(c,x,81,x+17,g-9,'#d0b399',SHADOW,.9)
    for x in (53,w-95):
        window(c,x,95,42,62,False);window(c,x,191,42,77,True)
    for x in (cx-69,cx-21,cx+27):window(c,x,94,42,64,False)
    rect(c,cx-74,169,cx+74,182,'#bea184',INK,1)
    plaque(c,cx-94,185,188,28,'MISSION',3.0)
    door(c,cx-45,g-101,90,g,'#354e51')
    for x in (cx-66,cx+66):
        rect(c,x-5,g-86,x+5,g-69,'#e4c38b',INK,.8)
    rect(c,14,g-6,w-14,g,'#b49a77',INK,.9)


def consular_office(c):
    w,h=c.size;g=h-12;cx=w/2
    masonry(c,16,86,w-16,g,'#b8ad91')
    # Distinct low roof profile, open loggia motifs, and a wide doorway.
    c.poly([(12,88),(63,35),(w-63,35),(w-12,88)],'#466361',INK,1.5)
    c.line([(63,35),(w-63,35)],'#9fb0a0',1.2)
    rect(c,9,83,w-9,95,PALE,INK,1)
    for x in (31,w-43):rect(c,x,96,x+12,g-5,PALE,SHADOW,.9)
    for x in (51,w-103):arched_window(c,x,107,52,60,PALE)
    plaque(c,cx-106,177,212,25,'CONSULAR OFFICE',2.8)
    for x in (49,w-101):window(c,x,g-85,50,68,True)
    door(c,cx-42,g-92,84,g)
    rect(c,12,g-6,w-12,g,'#b49a77',INK,.9)


def district_marker(c):
    w,h=c.size;g=h-12
    for x in (16,w-16):
        rect(c,x-4,24,x+4,g,'#776a57',INK,1)
        c.disk((x,22),5,GOLD,INK,.8)
    plaque(c,8,34,w-16,32,'EMBASSIES',3.3)
    for x in (16,w-16):rect(c,x-8,g-9,x+8,g,PALE,SHADOW,.8)


def flagstaff(c):
    # Empty pole until a particular mission has been assigned.
    w,h=c.size;g=h-12;x=w/2
    rect(c,x-10,g-12,x+10,g,PALE,SHADOW,.9)
    c.line([(x,g-11),(x,16)],IRON,3)
    c.disk((x,12),4,GOLD,INK,.8)
    c.line([(x+4,24),(x+4,g-19)],'#b5a48a',.9)


GROUPS=(
 ('stone_mission',(410,352),stone_mission,'stone'),
 ('brick_mission',(400,364),brick_mission,'stone'),
 ('consular_office',(360,314),consular_office,'stone'),
 ('district_marker',(155,116),district_marker,'wood'),
 ('flagstaff',(44,208),flagstaff,'metal'),
)
ART={f'frontier_embassy_{name}':flat_art(size,painter,mat) for name,size,painter,mat in GROUPS}
ROLES={name:'middle' for name in ART}
TARGETS=targets(ART)
