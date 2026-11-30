"""Starlight Square (`magical_starlight_square`, the Magical dimension, Mary-O's):
its shop fronts and its old well.

Drawn in room coordinates (`_district_props`) on the numbers of
`tools/ambition_ldtk_tools/specs/magical/make_specs.py` (`square`): the
ground (y 640), the awnings a body walks on (one-way, y 480: x 480..720 and
980..1220), the old well's hole (x 1600..1664), the balcony (y 448, x
1900..2188). In the starlight biome's colours: pink with mint icing, round
shapes, stars; no hearts (Jon, 2026-10-11: "the hearts are a bit much").

- `square_wand_shop`: WAND REPAIR, its awning the walk at y 480; wands in
  the window, one bent; a sign on the door, CLOSED (out fighting the void).
- `square_bakery`: the STAR BAKERY, its awning the other walk; crescents and
  moons in the window, a star on the chimney.
- `square_well`: the old well's rim either side of its hole (the hole stays
  open: it is the way down), a little round roof over it on two posts, a
  bucket on its rope.
- `square_beanstalk`: the plant that supports the ladder to the Heights.
- `square_house`: a tall round-roofed house under the balcony (the balcony
  is its own, at y 448), a star lamp by its door.

Animations: ``idle``, 1 frame each. No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from ._district_props import Piece, targets
from ._town_kit import box, mix, scale

FLOOR = 640
AWNING_Y = 480
WAND_SHOP = (430, 770)
BAKERY = (930, 1270)
WELL = (1600, 1664)
BEANSTALK_X = 1800
HOUSE = (1880, 2210)
BALCONY_Y = 448

PINK = (246, 170, 206)
PINK_DARK = (214, 120, 170)
PINK_LIGHT = (255, 214, 232)
MINT = (170, 236, 210)
MINT_DARK = (110, 196, 170)
CREAM = (255, 246, 228)
LILAC = (196, 170, 240)
LILAC_DARK = (150, 120, 210)
GOLD = (255, 214, 110)
GOLD_DARK = (220, 170, 60)
GLASS = (150, 200, 240)
INK = (90, 60, 110)
STONE = (210, 196, 220)
STONE_DARK = (170, 150, 190)
WOOD = (196, 140, 110)
PAL = {"stone": STONE, "stone_light": CREAM, "dark": INK, "lamp": GOLD}


def star(c, x, y, r, colour=GOLD, k=0.45):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * k
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    c.put(c.mask(lambda p: p.poly(pts)), colour)


def rounded_panel(c, x0, y0, x1, y1, colour, edge, radius=10, border=3):
    """A flat framed panel with rounded corners, not a perspective face."""
    def shape(p, inset):
        a, b, d, e = x0+inset, y0+inset, x1-inset, y1-inset
        r = max(1, radius-inset)
        p.rect(a+r,b,d-r,e)
        p.rect(a,b+r,d,e-r)
        for x in (a+r,d-r):
            for y in (b+r,e-r):
                p.ellipse(x,y,r)
    c.put(c.mask(lambda p: shape(p,0)), edge)
    c.put(c.mask(lambda p: shape(p,border)), colour)


def dome(c, x0, x1, top, spring, colour, edge, trim):
    """A shallow curved tile roof in elevation, with overlapping scales."""
    cx, rx = (x0+x1)/2, (x1-x0)/2
    rise = spring-top
    arc = [(cx+rx*math.cos(a), spring-rise*math.sin(a))
           for a in [math.pi-i*math.pi/48 for i in range(49)]]
    shape = c.mask(lambda p: p.poly(arc+[(x1,spring+9),(x0,spring+9)]))
    c.put(shape, colour)
    tiles = []
    for row,y in enumerate(range(int(top)+10,int(spring)+10,17)):
        for x in range(int(x0)-16+(row%2)*15,int(x1)+16,30):
            tiles.append([(x,y-9),(x+2,y-2),(x+8,y+3),(x+15,y+5),
                          (x+22,y+3),(x+28,y-2),(x+30,y-9)])
    c.put(shape*c.mask(lambda p: [p.line(q,1.8) for q in tiles]),edge,0.68)
    c.put(shape*c.mask(lambda p: [p.line([(x+1,y-2) for x,y in q],1.2) for q in tiles]),trim,0.5)
    c.put(c.mask(lambda p: p.line(arc,3.6)),edge)
    c.put(c.mask(lambda p: p.line([(x,y+3.2) for x,y in arc],2)),trim,0.92)
    c.put(c.mask(box(x0,spring+4,x1,spring+12)),edge)
    c.put(c.mask(box(x0,spring+4,x1,spring+7)),trim)


def icing(c, x0, x1, y, depth=10, colour=MINT):
    """Scalloped confectionery-inspired cornice with a continuous outline."""
    edge = mix(colour,INK,0.36)
    pts = [(x0,y),(x1,y),(x1,y+depth)]
    n = max(1,round((x1-x0)/20))
    step = (x1-x0)/n
    for i in range(n):
        right = x1-i*step
        pts += [(right-step*j/8,y+depth+5*math.sin(math.pi*j/8)) for j in range(1,9)]
    pts += [(x0,y)]
    c.put(c.mask(lambda p: p.poly(pts)),colour)
    c.put(c.mask(lambda p: p.line(pts,2)),edge)
    c.put(c.mask(box(x0+2,y+2,x1-2,y+5)),mix(colour,CREAM,0.68))


def facade(c, x0, x1, top, colour, roof):
    """A front elevation, with curved roof and pale masonry trim."""
    edge = mix(colour,INK,0.50)
    c.put(c.mask(box(x0,top+40,x1,FLOOR)),edge)
    face = c.mask(box(x0+4,top+40,x1-4,FLOOR))
    c.put(face,colour)
    c.tone(face * ((c.y-top)/(FLOOR-top)), -0.10)
    # Wide corner pilasters, a plinth and a narrow mid-storey molding.
    c.put(c.mask(lambda p: [p.rect(x,top+44,x+12,FLOOR) for x in (x0+9,x1-21)]),mix(colour,CREAM,0.42))
    c.put(c.mask(lambda p: [p.rect(x,top+44,x+2,FLOOR) for x in (x0+21,x1-9)]),edge,0.55)
    c.put(c.mask(box(x0+5,FLOOR-14,x1-5,FLOOR)),mix(colour,INK,0.24))
    c.put(c.mask(box(x0+5,FLOOR-14,x1-5,FLOOR-11)),mix(colour,CREAM,0.62))
    c.put(c.mask(lambda p: [p.rect(x,FLOOR-11,x+1.5,FLOOR) for x in range(int(x0)+26,int(x1)-15,28)]),edge,0.65)
    dome(c,x0-6,x1+6,top,top+40,roof,mix(roof,INK,0.46),mix(roof,CREAM,0.68))
    icing(c,x0-4,x1+4,top+52,9,mix(roof,CREAM,0.18))


def window(c, x0, y0, x1, y1, *, arch=20, mullions=True, colour=GLASS, trim=CREAM):
    """Recessed window with a continuous shallow arch, casing and sill."""
    def shape(p,inset):
        a,b,d,e=x0+inset,y0+inset,x1-inset,y1-inset
        r=max(2,arch-inset)
        p.rect(a,b+r,d,e)
        p.ellipse((a+d)/2,b+r,(d-a)/2,r)
    c.put(c.mask(lambda p: shape(p,0)),INK)
    c.put(c.mask(lambda p: shape(p,3)),trim)
    glass=c.mask(lambda p: shape(p,9))
    c.paint(glass,c.ramp([(y0,mix(colour,CREAM,0.30)),(y1,mix(colour,INK,0.40))]))
    c.put(glass*c.mask(lambda p: [p.line([(x,y0),(x-32,y1)],w) for x,w in ((x0+40,5),(x0+52,2),(x1+14,4))]),CREAM,0.24)
    if mullions:
        c.put(glass*c.mask(lambda p: (p.rect((x0+x1)/2-2,y0,(x0+x1)/2+2,y1),p.rect(x0,y0+arch+8,x1,y0+arch+12))),trim,0.95)
    c.put(c.mask(box(x0-4,y1-3,x1+4,y1+3)),INK)
    c.put(c.mask(box(x0-3,y1-3,x1+3,y1)),trim)


def awning(c, x0, x1, y, colour):
    """Canvas canopy, with its original flat walk edge at y."""
    n=12
    w=(x1-x0)/n
    edge=mix(colour,INK,0.42)
    c.put(c.mask(box(x0,y,x1,y+33)),edge)
    for i in range(n):
        a,b=x0+i*w,x0+(i+1)*w
        col=colour if i%2==0 else CREAM
        c.put(c.mask(lambda p: (p.rect(a+0.5,y+2,b-0.5,y+27),p.ellipse((a+b)/2,y+26,w/2-0.5,9))),col)
        c.put(c.mask(box(a+1,y+3,a+3,y+25)),mix(col,CREAM,0.65),0.9)
    c.put(c.mask(box(x0,y,x1,y+2.5)),mix(colour,CREAM,0.68))
    c.put(c.mask(box(x0,y+26,x1,y+28)),edge,0.32)
    c.put(c.mask(lambda p: (p.line([(x0+4,y+34),(x0+18,y+48)],3),p.line([(x1-4,y+34),(x1-18,y+48)],3))),INK,0.7)


def door(c, x, w=48, colour=LILAC):
    """A framed, arched door with inset joinery and brass fittings."""
    y=FLOOR-110
    edge=mix(colour,INK,0.56)
    def shape(p,i):
        p.rect(x+i,y+w/2,x+w-i,FLOOR)
        p.ellipse(x+w/2,y+w/2,w/2-i,w/2-i)
    c.put(c.mask(lambda p: shape(p,0)),INK)
    c.put(c.mask(lambda p: shape(p,3)),CREAM)
    c.put(c.mask(lambda p: shape(p,8)),colour)
    for i in range(2):
        yy=FLOOR-58+i*28
        rounded_panel(c,x+13,yy,x+w-13,yy+23,mix(colour,CREAM,0.18),edge,4,2)
    c.put(c.mask(lambda p: p.ellipse(x+w/2,y+w/2, w/2-13, w/2-13)),edge)
    c.put(c.mask(lambda p: p.ellipse(x+w/2,y+w/2, w/2-16, w/2-16)),GLASS)
    c.put(c.mask(lambda p: p.line([(x+w/2,y+16),(x+w/2,y+w-16)],2)),CREAM)
    c.put(c.mask(lambda p: p.ellipse(x+w-12,FLOOR-50,3.6)),GOLD_DARK)
    c.put(c.mask(lambda p: p.ellipse(x+w-13,FLOOR-51,2.3)),GOLD)


def medallion(c,x,y,r,colour):
    c.put(c.mask(lambda p:p.ellipse(x,y,r)),INK)
    c.put(c.mask(lambda p:p.ellipse(x,y,r-2.5)),CREAM)
    c.put(c.mask(lambda p:p.ellipse(x,y,r-6)),colour)
    c.put(c.mask(lambda p:p.ring(x,y,r-6,1.2)),mix(colour,INK,0.38))


def wand_shop(c, k):
    x0,x1=WAND_SHOP
    cx=(x0+x1)/2
    facade(c,x0,x1,250,PINK,MINT_DARK)
    # An emblem of crossed wands, instead of an empty sign field.
    rounded_panel(c,x0+72,330,x1-72,395,PINK_LIGHT,mix(PINK_DARK,INK,0.42),20,4)
    medallion(c,cx,361,25,LILAC_DARK)
    c.put(c.mask(lambda p:(p.line([(cx-10,373),(cx+10,350)],4),p.line([(cx+10,373),(cx-10,350)],4))),CREAM)
    star(c,cx+11,348,7,GOLD); star(c,cx-11,348,7,MINT)
    for x in (x0+95,x1-95):
        star(c,x,362,9,GOLD,0.40)
    for x in (x0+72,x1-72):
        window(c,x-23,410,x+23,468,arch=18)
    awning(c,480,720,AWNING_Y,PINK_DARK)
    # Shop display at pedestrian height; wands rest in a rack.
    a,b=x0+39,x0+200
    window(c,a,530,b,616,arch=13,mullions=False,colour=(163,199,225))
    c.put(c.mask(box(a+12,602,b-12,608)),WOOD)
    for i,x in enumerate(range(a+24,b-15,27)):
        bend=12 if i==2 else (i%3-1)*4
        c.put(c.mask(lambda p:p.line([(x,602),(x-2,578),(x+bend,553)],3.8)),INK)
        c.put(c.mask(lambda p:p.line([(x,600),(x-2,578),(x+bend,553)],2.2)),WOOD)
        c.put(c.mask(lambda p:p.line([(x-2,584),(x-2,590)],3)),GOLD)
        star(c,x+bend,550,8,(GOLD,MINT,PINK_LIGHT,LILAC)[i%4])
    door(c,x1-110,52)
    # A tiny hanging closed notice; its real text is a level label.
    c.put(c.mask(lambda p:p.line([(x1-90,570),(x1-85,563),(x1-69,570)],1.4)),INK)
    rounded_panel(c,x1-105,570,x1-63,585,CREAM,INK,4,1.5)
    c.put(c.mask(lambda p:p.line([(x1-97,573),(x1-71,581)],3.4)),PINK_DARK)
    star(c,cx,239,14,GOLD)


def bakery(c,k):
    x0,x1=BAKERY
    cx=(x0+x1)/2
    # Chimney behind the rounded roof, with striped cap and star finial.
    c.put(c.mask(box(x1-94,200,x1-58,302)),INK)
    c.put(c.mask(box(x1-90,204,x1-62,302)),PINK_DARK)
    for y in (216,240,264):
        c.put(c.mask(box(x1-90,y,x1-62,y+3)),PINK_LIGHT)
    rounded_panel(c,x1-101,195,x1-51,209,PINK_LIGHT,INK,5,2)
    star(c,x1-76,186,11,GOLD)
    facade(c,x0,x1,260,MINT,PINK_DARK)
    # A moon-shaped bakery emblem and ornamental flourishes.
    medallion(c,cx,363,34,MINT_DARK)
    moon=c.mask(lambda p:p.ellipse(cx-2,363,21))*(1-c.mask(lambda p:p.ellipse(cx+8,353,20)))
    c.put(moon,GOLD_DARK); c.put(moon*c.mask(lambda p:p.ellipse(cx-4,360,19)),GOLD)
    for x in (x0+72,x1-72):
        window(c,x-22,402,x+22,464,arch=20,colour=(238,203,151))
    awning(c,980,1220,AWNING_Y,MINT_DARK)
    door(c,x0+50,52,PINK_DARK)
    a,b=x0+139,x1-39
    window(c,a,530,b,617,arch=14,mullions=False,colour=(240,218,176))
    c.put(c.mask(box(a+10,601,b-10,609)),WOOD)
    # Pastries: two crescents, a half moon and a sugared full moon.
    for i,x in enumerate(range(a+27,b-13,37)):
        y=589
        pastry=c.mask(lambda p:p.ellipse(x,y,14,11))
        if i<2:
            pastry=pastry*(1-c.mask(lambda p:p.ellipse(x+3,y-8,12,10)))
        elif i==2:
            pastry=pastry*c.mask(box(x-16,y,x+16,y+12))
        c.put(pastry,GOLD_DARK)
        c.put(pastry*c.mask(lambda p:p.ellipse(x-1,y-2,13,9)),(246,192,104))
        c.put(pastry*c.mask(lambda p:[p.ellipse(x+dx,y+dy,1.3) for dx,dy in ((-5,2),(4,1),(0,6))]),CREAM)
    # A small bread rack beside the door, visible behind the window.
    c.put(c.mask(box(a+12,565,b-12,568)),WOOD)
    for x in (a+29,a+75,b-29):
        c.put(c.mask(lambda p:p.ellipse(x,559,14,6)),GOLD_DARK)
        c.put(c.mask(lambda p:p.line([(x-7,555),(x-3,559),(x+1,555),(x+5,559)],1.3)),CREAM)


def well(c,k):
    x0,x1=WELL; cx=(x0+x1)/2; f=FLOOR
    # The hole remains empty. Build masonry in two separate banks.
    for a,b in ((x0-44,x0),(x1,x1+44)):
        c.put(c.mask(box(a,f-40,b,f)),INK)
        for row in range(3):
            y=f-38+row*13
            seams=[a+2,b-2] if row%2 else [a+2,(a+b)/2,b-2]
            for l,r in zip(seams,seams[1:]):
                rounded_panel(c,l,y,r,y+12, mix(STONE,LILAC,0.24+row*0.08),STONE_DARK,3,1.3)
        rounded_panel(c,a-3 if a<x0 else a,f-47,b if b==x0 else b+3,f-36,CREAM,STONE_DARK,4,2)
    # Carved posts with mortise joints supporting the roof and spindle.
    for x in (x0-27,x1+27):
        c.put(c.mask(box(x-6,f-180,x+6,f-45)),INK)
        c.put(c.mask(box(x-3,f-176,x+3,f-46)),WOOD)
        c.put(c.mask(box(x-3,f-176,x-1,f-47)),mix(WOOD,CREAM,0.5))
        for y in (f-158,f-60):
            rounded_panel(c,x-9,y,x+9,y+10,GOLD,INK,3,2)
        c.put(c.mask(lambda p:p.line([(x,f-137),(cx+(-19 if x<cx else 19),f-162)],5)),WOOD)
    dome(c,cx-78,cx+78,f-200,f-169,LILAC_DARK,INK,LILAC)
    icing(c,cx-77,cx+77,f-157,7,LILAC)
    c.put(c.mask(lambda p:p.line([(cx,f-201),(cx,f-211)],4)),INK)
    c.put(c.mask(lambda p:p.line([(cx,f-201),(cx,f-211)],2)),GOLD_DARK)
    star(c,cx,f-214,10,GOLD)
    c.put(c.mask(box(x0-28,f-142,x1+28,f-134)),INK)
    c.put(c.mask(box(x0-28,f-140,x1+28,f-137)),WOOD)
    c.put(c.mask(lambda p:p.line([(x1+28,f-139),(x1+39,f-139),(x1+39,f-125)],3)),INK)
    c.put(c.mask(lambda p:p.ellipse(x1+39,f-124,3.4)),GOLD)
    c.put(c.mask(lambda p:p.line([(cx,f-141),(cx,f-100)],2.3)),WOOD)
    c.put(c.mask(lambda p:p.line([(cx-1,f-140),(cx-1,f-101)],0.8)),CREAM)
    c.put(c.mask(lambda p:p.ellipse(cx,f-97,10,9)),INK)
    c.put(c.mask(lambda p:p.ellipse(cx,f-97,7.8,6.8)),WOOD)
    c.put(c.mask(lambda p:p.poly([(cx-15,f-96),(cx+15,f-96),(cx+11,f-76),(cx-11,f-76)])),INK)
    c.put(c.mask(lambda p:p.poly([(cx-12,f-94),(cx+12,f-94),(cx+9,f-78),(cx-9,f-78)])),PINK_DARK)
    for y in (f-92,f-81):
        c.put(c.mask(box(cx-12,y,cx+12,y+2.2)),GOLD)
    star(c,cx,f-87,4.3,GOLD,0.42)


def bean_leaf(c,base,tip):
    """A shaped leaf with a strong central rib and small branch veins."""
    x,y=base; dx,dy=tip[0]-x,tip[1]-y
    def q(u,v): return (x+u*dx-v*dy,y+u*dy+v*dx)
    upper=[q(u,v) for u,v in ((0,0),(.16,.13),(.36,.23),(.58,.22),(.79,.13),(1,0))]
    lower=[q(u,v) for u,v in ((.8,-.13),(.59,-.19),(.36,-.18),(.15,-.10),(0,0))]
    c.put(c.mask(lambda p:p.poly(upper+lower)),mix(MINT_DARK,INK,.25))
    c.put(c.mask(lambda p:p.poly([q(u,v) for u,v in ((.05,0),(.20,.11),(.37,.18),(.58,.17),(.80,.10),(.95,0),(.59,-.13),(.37,-.13),(.17,-.08))])),MINT_DARK)
    c.put(c.mask(lambda p:p.poly([q(u,v) for u,v in ((.05,0),(.20,.11),(.37,.18),(.58,.17),(.80,.10),(.95,0))])),MINT)
    c.put(c.mask(lambda p:p.line([base,tip],1.6)),mix(MINT_DARK,INK,.26))
    c.put(c.mask(lambda p:[p.line([q(u,0),q(u+.12,v)],1.0) for u in (.2,.4,.6) for v in (-.10,.13)]),mix(MINT_DARK,INK,.25),.75)


def beanstalk(c,_kit):
    """The intertwined stems remain behind the authored ladder."""
    x=BEANSTALK_X
    stem=[(x+12*math.sin(y/54),y) for y in range(-10,FLOOR+10,6)]
    shoot=[(x+23*math.sin(y/43+1.7),y) for y in range(-10,FLOOR+10,6)]
    dark=mix(MINT_DARK,INK,.48)
    c.put(c.mask(lambda p:p.line(stem,58)),dark)
    c.put(c.mask(lambda p:p.line(stem,48)),MINT_DARK)
    c.put(c.mask(lambda p:p.line([(sx-10,y) for sx,y in stem],8)),mix(MINT_DARK,MINT,.55))
    c.put(c.mask(lambda p:p.line(shoot,19)),dark)
    c.put(c.mask(lambda p:p.line(shoot,13)),MINT)
    c.put(c.mask(lambda p:p.line([(sx-2,y) for sx,y in shoot],3)),CREAM,.55)
    for y,side,length in ((91,-1,86),(155,1,80),(240,-1,97),(295,1,88),(347,-1,84),(465,-1,92),(518,1,75),(605,-1,83)):
        joint=(x+side*14,y); base=(x+side*30,y-8)
        c.put(c.mask(lambda p:p.line([joint,base],7)),dark)
        bean_leaf(c,base,(x+side*length,y-29))
        # Small curled tendril, attached to the leaf joint.
        tx,ty=base[0],base[1]+14
        curl=[(base[0],base[1])]+[(tx+side*(13-i*.35)*math.cos(i*.34),ty+(13-i*.35)*math.sin(i*.34)) for i in range(27)]
        c.put(c.mask(lambda p:p.line(curl,2.2)),dark)
        if side>0:
            px,py=base[0]+12,y+9
            c.put(c.mask(lambda p:p.ellipse(px,py,10,18)),dark)
            c.put(c.mask(lambda p:p.ellipse(px,py,7.5,15)),MINT_DARK)
            c.put(c.mask(lambda p:p.line([(px-3,py-10),(px-4,py),(px,py+11)],2)),MINT)
    # Flared roots flow into the floor, rather than a triangular block.
    roots=[(x-16,FLOOR-34),(x-28,FLOOR-17),(x-53,FLOOR),(x-14,FLOOR),
           (x+7,FLOOR-12),(x+22,FLOOR),(x+53,FLOOR),(x+29,FLOOR-18),(x+16,FLOOR-35)]
    c.put(c.mask(lambda p:p.poly(roots)),dark)
    c.put(c.mask(lambda p:p.line([(x-12,FLOOR-24),(x-26,FLOOR-10),(x-41,FLOOR-1)],3)),MINT_DARK)


def house(c,k):
    x0,x1=HOUSE; cx=(x0+x1)/2
    a,b=x0+20,x1-20
    edge=mix(LILAC_DARK,INK,.46)
    c.put(c.mask(box(a,200,b,FLOOR)),edge)
    c.put(c.mask(box(a+4,200,b-4,FLOOR)),LILAC)
    c.put(c.mask(lambda p:[p.rect(x,204,x+11,FLOOR) for x in (a+8,b-19)]),PINK_LIGHT)
    dome(c,a-6,b+6,130,200,LILAC_DARK,edge,LILAC)
    icing(c,a-4,b+4,212,10,PINK_LIGHT)
    medallion(c,cx,260,25,LILAC_DARK)
    star(c,cx,260,15,GOLD,0.45)
    for x in (x0+87,x1-87):
        window(c,x-34,284,x+34,391,arch=30)
        rounded_panel(c,x-40,391,x+40,406,PINK_LIGHT,edge,5,2)
        c.put(c.mask(lambda p:[p.ellipse(x+dx,389,5,7) for dx in (-25,-12,0,12,25)]),MINT_DARK)
        for dx in (-19,0,19): star(c,x+dx,386,6,GOLD)
    # The balcony spans the actual one-way platform, with supported brackets.
    l,r=1900,2188; y=BALCONY_Y
    c.put(c.mask(lambda p:[p.poly([(x,y+9),(x+24,y+9),(x+3,y+37),(x,y+37)]) for x in (l+20,cx-12,r-44)]),edge)
    c.put(c.mask(box(l,y,r,y+12)),edge)
    c.put(c.mask(box(l,y,r,y+4)),CREAM)
    c.put(c.mask(box(l,y+4,r,y+9)),PINK_LIGHT)
    for x in range(l+9,r-5,22):
        c.put(c.mask(lambda p:p.line([(x,y-35),(x,y-25),(x+4,y-18),(x,y-9),(x,y)],3)),edge)
        c.put(c.mask(lambda p:p.line([(x-1,y-35),(x-1,y-25),(x+3,y-18),(x-1,y-9),(x-1,y)],1.6)),CREAM)
    rounded_panel(c,l,y-39,r,y-32,CREAM,edge,3,1.6)
    for x in (l+4,r-4):
        c.put(c.mask(box(x-3,y-41,x+3,y)),edge)
        c.put(c.mask(lambda p:p.ellipse(x,y-42,5)),GOLD)
    door(c,cx-31,62,PINK)
    for x in (cx-93,cx+93): window(c,x-23,533,x+23,593,arch=22)
    c.put(c.mask(box(a+4,FLOOR-11,b-4,FLOOR)),LILAC_DARK)
    lx=cx+60
    c.put(c.mask(box(lx-4,FLOOR-118,lx+4,FLOOR)),INK)
    c.put(c.mask(box(lx-2,FLOOR-118,lx,FLOOR)),GOLD_DARK)
    c.put(c.mask(lambda p:p.ellipse(lx,FLOOR-5,12,5)),INK)
    medallion(c,lx,FLOOR-128,15,GOLD_DARK)
    star(c,lx,FLOOR-128,11,GOLD)


PIECES: Dict[str, Piece] = {
    "square_wand_shop": Piece((WAND_SHOP[0] - 20, 180, WAND_SHOP[1] + 20, FLOOR), wand_shop),
    "square_bakery": Piece((BAKERY[0] - 20, 170, BAKERY[1] + 20, FLOOR), bakery),
    "square_well": Piece((WELL[0] - 60, FLOOR - 230, WELL[1] + 60, FLOOR), well),
    "square_beanstalk": Piece((1696, 0, 1912, FLOOR), beanstalk),
    "square_house": Piece((HOUSE[0], 110, HOUSE[1], FLOOR), house),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
