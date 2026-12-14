"""Flat rear architecture for the cistern, choir and archive rooms.

Openings are alpha apertures. Objects depicted in the reliefs are carved
into masonry; no loose pickups, fake controls or perspective floor faces.
"""
from functools import partial
from math import sin, pi
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask, tint, curve
from .fantasy_barrow_layers import block, rect, arch_shape
from .fantasy_barrow_vaults import arcade, COOL, WARM
from .fantasy_barrow_service import stone_face

WET = ('#586961','#62746b','#6d7c70','#566860','#788579','#4e625a')


def dampen(c, seed, *, heavy=True):
    """Stain only the opaque masonry, never the opening behind it."""
    w,h=c.size;rng=Random(seed);mask=c.image.getchannel('A')
    d=Canvas(c.size,super_scale=c.s)
    for i in range(38 if heavy else 20):
        x=rng.uniform(12,w-12); y=rng.uniform(14,h*.78)
        a=rng.uniform(3,13);length=rng.uniform(28,118)
        pts=[(x-a,y),(x+a*.7,y-3),(x+a*.45,y+length*.45),
             (x+a*.10,y+length),(x-a*.4,y+length*.7)]
        d.poly(pts,rng.choice(('#697c6a','#849180','#536c60','#9caa91'))+'38',None)
        d.line([(x-a*.4,y+3),(x-a*.25,y+length*.45),(x,y+length*.8)],'#a3ad9150',.9)
    # Dark tide marks, moss and pale mineral flakes near the footing.
    for i in range(64):
        x=rng.uniform(13,w-13); y=rng.uniform(h*.68,h-13);a=rng.uniform(3,13);b=rng.uniform(2,5)
        d.poly([(x-a,y),(x-a*.45,y-b),(x+a*.6,y-b*.7),(x+a,y),(x+a*.2,y+b)],
               rng.choice(('#3e5b4e90','#465d4a80','#7a82617a','#889d8660')),None)
    clipped(c,d,mask)


def wet_arcade(c):
    arcade(c,'broad')
    dampen(c,1701)


def cistern_drain(c):
    """A blind stone culvert inset, deliberately not a new door."""
    w,h=c.size;cx=w/2;rng=Random(1703)
    stone_face(c,14,14,w-28,h-28,rng,WET,7)
    c.poly(arch_shape(cx,h*.44,w*.34,h*.25,h-29),'#869589',None)
    c.poly(arch_shape(cx,h*.44,w*.29,h*.21,h-38),'#253d37',None)
    c.poly(arch_shape(cx,h*.45,w*.24,h*.17,h-42),'#314b43',None)
    for i in range(-3,4):
        x=cx+i*w*.065
        yy=h*.42-h*.16*(max(0,1-(i/3.8)**2)**.5)
        rect(c,x-3,yy,6,h-43-yy,'#58695d')
        c.line([(x-2,yy+1),(x-2,h-44)],'#8c9d87',1.1)
    block(c,20,h-37,w-40,22,rng,WET)
    dampen(c,1704)


def damp_pier(c):
    w,h=c.size;rng=Random(1707)
    stone_face(c,25,20,w-50,h-40,rng,WET,9)
    for y in (13,h-39):block(c,13,y,w-26,25,rng,WET)
    c.line([(33,43),(33,h-45)],'#91a08b',2)
    c.line([(w-33,43),(w-33,h-45)],'#3e5b50',2)
    dampen(c,1708)


def mineral_vein(c):
    """Mineral flowstone attached to a rear rock face, with no side plane."""
    w,h=c.size;rng=Random(1710)
    outline=[(18,14),(w-18,14),(w-22,44),(w-42,61),(w*.70,110),
             (w*.58,151),(w*.45,h-18),(w*.33,156),(w*.25,101),(27,69)]
    c.poly(outline,'#52665a',None)
    d=Canvas(c.size,super_scale=c.s)
    for i in range(35):
        x=rng.uniform(15,w-15);y=rng.uniform(14,100);length=rng.uniform(55,190)
        d.line(curve([(x,y),(x-3,y+length*.3),(x+6,y+length*.65),(x+2,y+length)]),
               rng.choice(('#748577','#829083','#98a38a','#607b6d','#acb09b')),rng.uniform(1.2,5))
    clipped(c,d,contour_mask(c,outline))


def choir_memorial(c):
    """Three tall carved singers in blind niches, not free-standing actors."""
    w,h=c.size;rng=Random(1721)
    stone_face(c,13,14,w-26,h-28,rng,COOL,8)
    for i,cx in enumerate((w*.20,w*.5,w*.80)):
        rx=w*.126; spring=h*.28
        c.poly(arch_shape(cx,spring,rx+7,44,h-35),'#9c9682',None)
        c.poly(arch_shape(cx,spring,rx,37,h-40),'#3d4540',None)
        c.poly(arch_shape(cx,spring+1,rx-6,31,h-45),'#555d53',None)
        cy=h*.41
        # All carved in the same stone, with incised features and robe folds.
        c.oval((cx,cy),13,17,'#a09b83',None)
        c.oval((cx-4,cy+1),2.2,2.7,'#55584c',None)
        c.oval((cx+4,cy+1),2.2,2.7,'#55584c',None)
        c.line([(cx-4,cy+9),(cx+4,cy+9)],'#676b5a',1.4)
        c.poly([(cx-13,cy+17),(cx+13,cy+17),(cx+22,h-51),(cx-22,h-51)],'#858878',None)
        for j in (-1,0,1):
            c.line([(cx+j*6,cy+26),(cx+j*12,h-55)],'#b0aa90' if j<0 else '#5e675b',1.6)
        c.poly([(cx-15,cy+34),(cx,cy+40),(cx+15,cy+34),(cx+11,cy+55),(cx,cy+60),(cx-11,cy+55)],'#b0a890',None)
        c.line([(cx,cy+41),(cx,cy+58)],'#696e5c',1.4)
    block(c,14,h-35,w-28,21,rng,COOL)


def ossuary_panel(c):
    """Small sealed loculi with carved skull-and-rib memorial symbols."""
    w,h=c.size;rng=Random(1725)
    stone_face(c,13,13,w-26,h-26,rng,COOL,6)
    for row in range(3):
        for col in range(3):
            x=25+col*(w-50)/3;y=24+row*(h-48)/3;ww=(w-50)/3-5;hh=(h-48)/3-5
            block(c,x,y,ww,hh,rng,COOL)
            cx=x+ww/2;cy=y+hh*.41
            c.oval((cx,cy),9,10,'#a29e86',None);rect(c,cx-5,cy+6,10,5,'#a29e86')
            for dx in (-3,3):c.oval((cx+dx,cy+1),1.8,2.1,'#4c5549',None)
            for j in (-1,1):c.line([(cx-10,cy+16+j*3),(cx+10,cy+16-j*3)],'#9d9a83',2)


def tally_tablet(c):
    """Inscribed inventory bands; no legible fictional text or new puzzle."""
    w,h=c.size;rng=Random(1731)
    stone_face(c,14,14,w-28,h-28,rng,WARM,7)
    rect(c,25,25,w-50,h-50,'#635c4e')
    c.line([(25,h-25),(25,25),(w-25,25)],'#a7987d',2)
    for row in range(5):
        yy=42+row*(h-75)/5
        c.line([(33,yy+23),(w-33,yy+23)],'#817764',1.8)
        for group in range(3):
            xx=39+group*(w-82)/3
            n=rng.randrange(3,6)
            for i in range(min(4,n)):c.line([(xx+i*5,yy),(xx+i*5-1,yy+14)],'#b2a58a',1.8)
            if n==5:c.line([(xx-4,yy+12),(xx+17,yy+2)],'#b2a58a',1.8)


def archive_wall(c):
    """Masonry storage grid, with sealed tablets rather than loose chests."""
    w,h=c.size;rng=Random(1735)
    stone_face(c,13,13,w-26,h-26,rng,COOL,7)
    for j in range(4):
        y=24+j*(h-48)/4
        for i in range(2):
            x=26+i*(w-52)/2;ww=(w-52)/2-5;hh=(h-48)/4-7
            rect(c,x,y,ww,hh,'#39413b')
            block(c,x+5,y+5,ww-10,hh-10,rng,COOL)
            c.line([(x+15,y+hh*.45),(x+ww-15,y+hh*.45)],'#969784',1.1)
            for n in range(3):
                cx=x+ww*.5+(n-1)*13;cy=y+hh*.67
                c.poly([(cx-3,cy),(cx,cy-3),(cx+3,cy),(cx,cy+3)],'#b2ab93',None)


def reliquary_relief(c):
    """Fixed heraldic monument with shallow carved relic motifs."""
    w,h=c.size;cx=w/2;rng=Random(1741)
    stone_face(c,15,14,w-30,h-28,rng,WARM,7)
    c.poly(arch_shape(cx,h*.34,w*.35,53,h-38),'#a6987d',None)
    c.poly(arch_shape(cx,h*.34,w*.30,44,h-44),'#4b4940',None)
    for side in (-1,1):
        x=cx+side*46
        c.line([(x,89),(x,h-59)],'#9d9780',3)
        c.poly([(x,76),(x-6,93),(x+6,93)],'#aea186',None)
    c.poly([(cx-32,104),(cx,90),(cx+32,104),(cx+26,152),(cx,176),(cx-26,152)],'#877f6b',None)
    c.poly([(cx-18,116),(cx-10,127),(cx,110),(cx+10,127),(cx+18,116),(cx+14,140),(cx-14,140)],'#baac8b',None)
    for y in (h-65,h-49):c.line([(cx-32,y),(cx+32,y)],'#a49a82',2)
    block(c,15,h-35,w-30,21,rng,WARM)


GROUPS=(
 ('wet_arcade',(430,400),wet_arcade),
 ('cistern_drain',(250,268),cistern_drain),
 ('damp_pier',(108,384),damp_pier),
 ('mineral_vein',(214,220),mineral_vein),
 ('choir_memorial',(358,300),choir_memorial),
 ('ossuary_panel',(278,218),ossuary_panel),
 ('tally_tablet',(222,236),tally_tablet),
 ('archive_wall',(352,268),archive_wall),
 ('reliquary_relief',(204,254),reliquary_relief),
)
ART={'fantasy_barrow_'+name:flat_art(size,painter,'stone') for name,size,painter in GROUPS}
ROLES={name:'backdrop' for name in ART}
TARGETS=targets(ART)
