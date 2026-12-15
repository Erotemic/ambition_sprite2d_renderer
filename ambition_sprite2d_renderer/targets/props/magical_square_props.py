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


def curved_path(points, steps=8):
    """Smooth a small artist-authored contour using interpolating cubics."""
    out = []
    for i in range(len(points)-1):
        a, b = points[max(0,i-1)], points[i]
        d, e = points[i+1], points[min(len(points)-1,i+2)]
        for j in range(steps):
            t = j/steps
            out.append(tuple(.5*((2*b[k])+(-a[k]+d[k])*t
                +(2*a[k]-5*b[k]+4*d[k]-e[k])*t*t
                +(-a[k]+3*b[k]-3*d[k]+e[k])*t*t*t) for k in (0,1)))
    return out+[points[-1]]


def dome(c, x0, x1, top, spring, colour, edge, trim, *, profile="round"):
    """Hand-shaped roof profiles, tiled in elevation (no extruded side)."""
    cx, rx = (x0+x1)/2, (x1-x0)/2
    rise = spring-top
    # The bell roof, soft bakery cap, and residential cupola share a
    # material vocabulary but not a silhouette.
    profiles = {
        "bell": [(-1,1),(-.79,.91),(-.55,.73),(-.32,.43),(-.13,.12),(0,0),(.13,.12),(.32,.43),(.55,.73),(.79,.91),(1,1)],
        "bun": [(-1,1),(-.95,.70),(-.72,.31),(-.35,.07),(0,0),(.35,.07),(.72,.31),(.95,.70),(1,1)],
        "cupola": [(-1,1),(-.82,.83),(-.76,.57),(-.66,.30),(-.38,.09),(0,0),(.38,.09),(.66,.30),(.76,.57),(.82,.83),(1,1)],
    }
    if profile == "round":
        arc = [(cx+rx*math.cos(a), spring-rise*math.sin(a))
               for a in [math.pi-i*math.pi/48 for i in range(49)]]
    else:
        arc = curved_path([(cx+rx*u,top+rise*v) for u,v in profiles[profile]])
    shape = c.mask(lambda p: p.poly(arc+[(x1,spring+9),(x0,spring+9)]))
    c.paint(shape,c.ramp([(top,mix(colour,trim,.34)),(spring-10,colour),(spring+9,mix(colour,edge,.27))]))
    # Staggered broad ceramic tiles, with a dark overlap and a subtle
    # glazed lip. Avoid hairline texture that vanishes at play scale.
    tiles=[]; highlights=[]
    spacing=34 if profile!="round" else 25
    for row,y in enumerate(range(int(top)+12,int(spring)+14,19)):
        for x in range(int(x0)-spacing+(row%2)*(spacing//2),int(x1)+spacing,spacing):
            q=[(x+spacing*t/12,y-7+10*math.sin(math.pi*t/12)) for t in range(13)]
            tiles.append(q)
            highlights.append([(a,b-2.6) for a,b in q[2:-2]])
    c.put(shape*c.mask(lambda p:[p.line(q,2.2) for q in tiles]),edge,.73)
    c.put(shape*c.mask(lambda p:[p.line(q,1.6) for q in highlights]),trim,.62)
    c.put(c.mask(lambda p:p.line(arc,3.5)),edge)
    c.put(shape*c.mask(lambda p:p.line([(x,y+4) for x,y in arc],2.5)),trim,.92)
    c.put(c.mask(box(x0,spring+2,x1,spring+12)),edge)
    c.put(c.mask(box(x0+2,spring+3,x1-2,spring+7)),trim)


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


def facade(c, x0, x1, top, colour, roof, *, roof_top=None, profile="round"):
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
    dome(c,x0-8,x1+8,top if roof_top is None else roof_top,top+40,roof,mix(roof,INK,0.46),mix(roof,CREAM,0.68),profile=profile)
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
    x0,x1=WAND_SHOP; cx=(x0+x1)/2
    facade(c,x0,x1,250,PINK,(91,169,158),roof_top=207,profile="bell")
    edge=mix(PINK_DARK,INK,.46)
    # A wizard's shop: tall pointed central crest, gilded crossed wands,
    # and two narrow flanking casements. The real title is a level label.
    crest=curved_path([(cx-79,392),(cx-79,353),(cx-57,331),(cx-24,317),(cx,300),
                       (cx+24,317),(cx+57,331),(cx+79,353),(cx+79,392)])
    c.put(c.mask(lambda p:p.poly(crest)),edge)
    c.put(c.mask(lambda p:p.poly([(cx+(x-cx)*.94,354+(y-354)*.94) for x,y in crest])),PINK_LIGHT)
    medallion(c,cx,352,32,LILAC_DARK)
    c.put(c.mask(lambda p:(p.line([(cx-16,368),(cx+15,338)],5),p.line([(cx+16,368),(cx-15,338)],5))),INK)
    c.put(c.mask(lambda p:(p.line([(cx-16,367),(cx+15,338)],2.6),p.line([(cx+16,367),(cx-15,338)],2.6))),CREAM)
    star(c,cx+16,335,9,GOLD); star(c,cx-16,335,9,MINT)
    for x in (x0+52,x1-52):
        window(c,x-25,346,x+25,421,arch=23,colour=(126,182,210))
        c.put(c.mask(lambda p:p.poly([(x-30,344),(x,326),(x+30,344)])),edge)
        c.put(c.mask(lambda p:p.line([(x-30,344),(x,329),(x+30,344)],3)),CREAM)
    # A continuous ledge and star-inlaid frieze visually support the canopy.
    c.put(c.mask(box(x0+10,438,x1-10,449)),edge)
    c.put(c.mask(box(x0+10,438,x1-10,442)),CREAM)
    for x in (x0+40,cx-62,cx,cx+62,x1-40):
        star(c,x,460,6,GOLD_DARK,.48)
        star(c,x,459,4.5,GOLD,.48)
    awning(c,480,720,AWNING_Y,PINK_DARK)
    a,b=x0+30,x0+205
    window(c,a,529,b,615,arch=15,mullions=False,colour=(117,153,197))
    # A velvet-lined display rack with four individually authored tools.
    c.put(c.mask(box(a+10,563,b-10,604)),(108,101,158),.66)
    rounded_panel(c,a+10,597,b-10,607,WOOD,INK,4,1.5)
    for i,(x,bend,tip) in enumerate([(a+29,-5,'star'),(a+66,10,'moon'),(a+108,16,'bent'),(a+143,-5,'crystal')]):
        pts=[(x,599),(x-2,578),(x+bend,551)] if tip!='bent' else [(x,599),(x-4,581),(x+15,569),(x+11,549)]
        c.put(c.mask(lambda p:p.line(pts,5)),INK)
        c.put(c.mask(lambda p:p.line(pts,2.6)),WOOD if i%2==0 else LILAC)
        c.put(c.mask(lambda p:p.line(pts[:2],3)),GOLD_DARK)
        tx,ty=pts[-1]
        if tip=='star': star(c,tx,ty-3,9,GOLD)
        elif tip=='moon':
            m=c.mask(lambda p:p.ellipse(tx,ty-3,8))*(1-c.mask(lambda p:p.ellipse(tx+3,ty-7,7)))
            c.put(m,CREAM)
        elif tip=='crystal':
            c.put(c.mask(lambda p:p.poly([(tx,ty-12),(tx+7,ty-4),(tx,ty+5),(tx-7,ty-4)])),MINT)
            c.put(c.mask(lambda p:p.line([(tx,ty-10),(tx-3,ty-4),(tx,ty+2)],1.5)),CREAM)
        else:
            star(c,tx,ty-3,7,PINK_LIGHT)
            c.put(c.mask(lambda p:p.line([(x+8,571),(x+14,573)],2.6)),CREAM)
    # Brass-framed door, small closed notice, and an attached sconce.
    c.put(c.mask(lambda p:p.line([(x1-26,542),(x1-35,542),(x1-35,550)],3)),GOLD_DARK)
    star(c,x1-35,556,9,GOLD_DARK); star(c,x1-35,555,6.8,GOLD)
    c.put(c.mask(lambda p:p.line([(cx,207),(cx,198)],3.5)),GOLD_DARK)
    star(c,cx,193,10,GOLD_DARK); star(c,cx,192,7.7,GOLD)


def bakery(c,k):
    x0,x1=BAKERY; cx=(x0+x1)/2
    edge=mix(MINT_DARK,INK,.46)
    # Warm rose roof like a baked bun, chimney made of pale brick bands.
    c.put(c.mask(box(x1-94,204,x1-52,302)),INK)
    c.put(c.mask(box(x1-90,208,x1-56,302)),PINK_DARK)
    for y in (222,242,262,282):
        c.put(c.mask(box(x1-90,y,x1-56,y+2.4)),PINK_LIGHT)
        c.put(c.mask(box(x1-74+(y//20%2)*6,y-16,x1-72+(y//20%2)*6,y)),PINK_LIGHT,.8)
    rounded_panel(c,x1-101,195,x1-45,211,PINK_LIGHT,INK,5,2)
    c.put(c.mask(lambda p:p.line([(x1-73,195),(x1-73,189)],3)),GOLD_DARK)
    star(c,x1-73,185,10,GOLD_DARK); star(c,x1-73,184,7.8,GOLD)
    facade(c,x0,x1,260,MINT,(217,122,157),roof_top=221,profile="bun")
    # One generous round bakery emblem flanked by decorative shutters.
    rounded_panel(c,cx-61,329,cx+61,417,mix(MINT,CREAM,.48),edge,20,3)
    medallion(c,cx,371,37,(90,160,143))
    moon=c.mask(lambda p:p.ellipse(cx-4,371,24))*(1-c.mask(lambda p:p.ellipse(cx+9,359,22)))
    c.put(moon,GOLD_DARK)
    c.put(moon*c.mask(lambda p:p.ellipse(cx-5,368,21)),GOLD)
    c.put(moon*c.mask(lambda p:p.line([(cx-17,356),(cx-22,367),(cx-18,378)],2)),CREAM)
    for x in (x0+59,x1-59):
        window(c,x-24,353,x+24,429,arch=22,colour=(232,183,125))
        for side in (-1,1):
            a=x+side*25; b=a+side*12
            rounded_panel(c,min(a,b),365,max(a,b),425,MINT_DARK,edge,3,1.4)
            c.put(c.mask(lambda p:[p.line([(min(a,b)+2,yy),(max(a,b)-2,yy)],1.2) for yy in range(372,423,7)]),MINT)
    c.put(c.mask(box(x0+12,442,x1-12,455)),edge)
    c.put(c.mask(box(x0+12,442,x1-12,446)),CREAM)
    for x in range(x0+40,x1-35,43):
        c.put(c.mask(lambda p:p.ellipse(x,463,3.8)),GOLD_DARK)
        c.put(c.mask(lambda p:p.ellipse(x,462,2.4)),CREAM)
    awning(c,980,1220,AWNING_Y,MINT_DARK)
    a,b=x0+128,x1-29
    window(c,a,526,b,616,arch=17,mullions=False,colour=(248,216,155))
    c.put(c.mask(box(a+10,552,b-10,605)),(164,113,90),.78)
    for y in (569,605):
        rounded_panel(c,a+9,y,b-9,y+5,WOOD,INK,2,1)
    # Four unmistakable crescents, half-moons, and round buns. Shape the
    # crust, highlight and score the baked surface rather than stamp icons.
    for row,y in enumerate((558,594)):
        for i,x in enumerate(range(a+30,b-18,41)):
            rx,ry=(15,9) if row else (15,8)
            m=c.mask(lambda p:p.ellipse(x,y,rx,ry))
            if row==1 and i<2:
                m=m*(1-c.mask(lambda p:p.ellipse(x+2,y-8,12,8)))
            if row==1 and i==2: m=m*c.mask(box(x-15,y,x+15,y+10))
            c.put(m,(162,99,51))
            c.put(m*c.mask(lambda p:p.ellipse(x-1,y-2,rx-1,ry-1)),(242,181,92))
            c.put(m*c.mask(lambda p:p.line([(x-8,y-1),(x-3,y-4),(x+3,y-4),(x+8,y-1)],1.8)),CREAM,.82)
            c.put(m*c.mask(lambda p:[p.ellipse(x+dx,y+dy,1.0) for dx,dy in ((-7,3),(0,2),(7,3))]),CREAM,.9)
    # Little wall-mounted bread basket outside the entry; no floor protrusion.
    c.put(c.mask(lambda p:p.ellipse(x0+29,584,9,12)),GOLD_DARK)
    c.put(c.mask(lambda p:p.line([(x0+22,580),(x0+36,580),(x0+32,593),(x0+26,593),(x0+22,580)],2)),WOOD)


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
        c.put(c.mask(box(x-6,f-169,x+6,f-45)),INK)
        c.put(c.mask(box(x-3,f-167,x+3,f-46)),WOOD)
        c.put(c.mask(box(x-3,f-167,x-1,f-47)),mix(WOOD,CREAM,0.5))
        for y in (f-158,f-60):
            rounded_panel(c,x-9,y,x+9,y+10,GOLD,INK,3,2)
        c.put(c.mask(lambda p:p.line([(x,f-137),(cx+(-19 if x<cx else 19),f-162)],5)),WOOD)
    dome(c,cx-78,cx+78,f-207,f-169,LILAC_DARK,INK,LILAC,profile="bell")
    icing(c,cx-77,cx+77,f-157,7,LILAC)
    c.put(c.mask(lambda p:p.line([(cx,f-206),(cx,f-215)],4)),INK)
    c.put(c.mask(lambda p:p.line([(cx,f-206),(cx,f-215)],2)),GOLD_DARK)
    star(c,cx,f-220,8.5,GOLD_DARK); star(c,cx,f-220,6.8,GOLD)
    c.put(c.mask(box(x0-28,f-142,x1+28,f-134)),INK)
    c.put(c.mask(box(x0-28,f-140,x1+28,f-137)),WOOD)
    # The rope wraps around a wooden drum centered between the posts.
    rounded_panel(c,cx-16,f-145,cx+16,f-130,WOOD,INK,4,2)
    c.put(c.mask(lambda p:[p.line([(x,f-143),(x+1,f-132)],1.5) for x in range(int(cx)-11,int(cx)+12,4)]),CREAM,.86)
    for x in (x0-27,x1+27):
        c.put(c.mask(lambda p:p.ellipse(x,f-138,6)),INK)
        c.put(c.mask(lambda p:p.ellipse(x,f-138,4)),GOLD_DARK)
        c.put(c.mask(lambda p:p.ellipse(x-1,f-139,1.8)),GOLD)
    c.put(c.mask(lambda p:p.line([(x1+28,f-139),(x1+39,f-139),(x1+39,f-125)],3)),INK)
    c.put(c.mask(lambda p:p.line([(x1+39,f-132),(x1+39,f-122)],5)),WOOD)
    c.put(c.mask(lambda p:p.ellipse(x1+39,f-122,3.4)),GOLD)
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
    """A living, climbing vine, continuing through the room's top edge."""
    x=BEANSTALK_X
    def center(y): return x+11*math.sin(y/58)+4*math.sin(y/23)
    def radius(y): return 20+9*max(0,min(1,y/FLOOR))+3*math.sin(y/46)
    ys=list(range(-8,FLOOR+13,5))
    dark=mix(MINT_DARK,INK,.47)
    body=[(center(y)-radius(y),y) for y in ys]+[(center(y)+radius(y),y) for y in reversed(ys)]
    c.put(c.mask(lambda p:p.poly(body)),dark)
    inner=[(center(y)-radius(y)+3,y) for y in ys]+[(center(y)+radius(y)-3,y) for y in reversed(ys)]
    m=c.mask(lambda p:p.poly(inner))
    c.put(m,(104,186,139))
    # A broad interrupted light ribbon follows the stalk rather than
    # suggesting a straight extrusion; periodic nodes cross it.
    ribbon=[(center(y)-radius(y)*.53+radius(y)*.18*math.sin(y/30),y) for y in ys]
    c.put(m*c.mask(lambda p:p.line(ribbon,9)),MINT,.80)
    c.put(m*c.mask(lambda p:p.line([(a-2,b) for a,b in ribbon],2)),CREAM,.52)
    for y in range(55,FLOOR-22,88):
        cx=center(y); r=radius(y)
        q=curved_path([(cx-r,y-4),(cx-r*.5,y+3),(cx+r*.4,y+5),(cx+r,y-2)])
        c.put(m*c.mask(lambda p:p.line(q,3)),dark,.65)
        c.put(m*c.mask(lambda p:p.line([(a,b-2) for a,b in q],1.4)),MINT,.80)
    # The secondary shoot crosses the main vine in front and then behind,
    # with its own petioles, pea pods and curling tendrils.
    shoot=[(center(y)+radius(y)*1.10*math.sin(y/42+1.1),y) for y in ys]
    for i in range(0,len(shoot)-1,3):
        q=shoot[i:i+4]
        if math.cos(q[0][1]/42+1.1)<-.16:
            # Behind the main stem: only the portion outside its silhouette.
            c.put(c.mask(lambda p:p.line(q,14))*(1-m),dark)
            c.put(c.mask(lambda p:p.line(q,9))*(1-m),MINT_DARK)
        else:
            c.put(c.mask(lambda p:p.line(q,14)),dark)
            c.put(c.mask(lambda p:p.line(q,9)),MINT)
            c.put(c.mask(lambda p:p.line([(a-1.5,b) for a,b in q],2)),CREAM,.66)
    for i,(y,side,length) in enumerate(((76,-1,80),(139,1,94),(211,-1,96),(288,1,86),(363,-1,87),(437,1,95),(509,-1,92),(577,1,82))):
        cx=center(y); joint=(cx+side*(radius(y)-3),y); base=(x+side*39,y-11)
        q=curved_path([joint,(joint[0]+side*9,y-4),base])
        c.put(c.mask(lambda p:p.line(q,7)),dark)
        c.put(c.mask(lambda p:p.line(q,4)),MINT_DARK)
        bean_leaf(c,base,(x+side*length,y-31-(i%3)*4))
        # Secondary, smaller leaf or a curling tendril on the opposite side
        # of the petiole. The curl starts at the joint, never floats.
        if i%2==0:
            bean_leaf(c,(base[0]-side*5,base[1]+3),(x+side*70,y+15))
        tx,ty=base[0]-side*2,base[1]+15
        curl=[base]+[(tx+side*(13-j*.34)*math.cos(j*.38),ty+(13-j*.34)*math.sin(j*.38)) for j in range(27)]
        c.put(c.mask(lambda p:p.line(curl,2.1)),dark)
        if i in (1,5,7):
            px,py=base[0]+side*14,y+11
            c.put(c.mask(lambda p:p.line([base,(px,py-15)],2.8)),dark)
            pod=curved_path([(px,py-17),(px-10,py-8),(px-7,py+7),(px+2,py+20),(px+9,py+9),(px+8,py-6),(px,py-17)])
            c.put(c.mask(lambda p:p.poly(pod)),dark)
            c.put(c.mask(lambda p:p.poly([(px+(a-px)*.75,py+(b-py)*.83) for a,b in pod])),MINT_DARK)
            c.put(c.mask(lambda p:p.line([(px-2,py-12),(px-4,py),(px+1,py+13)],2.3)),MINT)
    # Splayed roots, grown into the ground rather than a triangle on top.
    for side in (-1,1):
        q=curved_path([(center(FLOOR-42)+side*12,FLOOR-42),(x+side*21,FLOOR-21),(x+side*35,FLOOR-9),(x+side*59,FLOOR-1)])
        c.put(c.mask(lambda p:p.line(q,12)),dark)
        c.put(c.mask(lambda p:p.line(q,7)),MINT_DARK)
        c.put(c.mask(lambda p:p.line(q,2.2)),MINT,.65)


def house(c,k):
    x0,x1=HOUSE; cx=(x0+x1)/2
    a,b=x0+20,x1-20
    edge=mix(LILAC_DARK,INK,.46)
    c.put(c.mask(box(a,200,b,FLOOR)),edge)
    c.put(c.mask(box(a+4,200,b-4,FLOOR)),LILAC)
    c.put(c.mask(lambda p:[p.rect(x,204,x+11,FLOOR) for x in (a+8,b-19)]),PINK_LIGHT)
    dome(c,a-9,b+9,130,200,(137,110,190),edge,LILAC,profile="cupola")
    icing(c,a-4,b+4,212,10,PINK_LIGHT)
    c.put(c.mask(lambda p:p.line([(cx,130),(cx,123)],4)),GOLD_DARK)
    star(c,cx,121,9,GOLD_DARK); star(c,cx,120,6.8,GOLD)
    medallion(c,cx,255,26,LILAC_DARK)
    star(c,cx,255,15,GOLD,0.45)
    # A tall balcony opening between the two casements.
    window(c,cx-30,304,cx+30,445,arch=28,colour=(118,158,196),trim=PINK_LIGHT)
    c.put(c.mask(box(cx-25,421,cx+25,445)),LILAC_DARK)
    c.put(c.mask(lambda p:p.ellipse(cx+8,430,3)),GOLD)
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
    for x in range(l+15,r-8,24):
        pts=[(x,y-35),(x-5,y-23),(x-5,y-17),(x,y-7),(x,y)]
        pts2=[(x,y-35),(x+5,y-23),(x+5,y-17),(x,y-7),(x,y)]
        c.put(c.mask(lambda p:(p.line(pts,2.7),p.line(pts2,2.7))),edge)
        c.put(c.mask(lambda p:(p.line(pts,1.2),p.line(pts2,1.2))),CREAM)
        c.put(c.mask(lambda p:p.ellipse(x,y-19,2.4)),GOLD)
    rounded_panel(c,l,y-39,r,y-32,CREAM,edge,3,1.6)
    for x in (l+4,r-4):
        c.put(c.mask(box(x-3,y-41,x+3,y)),edge)
        c.put(c.mask(lambda p:p.ellipse(x,y-42,5)),GOLD)
    for x in (cx-93,cx+93):
        window(c,x-23,533,x+23,593,arch=22)
        c.put(c.mask(lambda p:p.poly([(x-29,531),(x,508),(x+29,531)])),edge)
        c.put(c.mask(lambda p:p.line([(x-28,531),(x,511),(x+28,531)],3)),PINK_LIGHT)
    c.put(c.mask(box(a+4,FLOOR-11,b-4,FLOOR)),LILAC_DARK)
    lx=cx+60
    c.put(c.mask(box(lx-4,FLOOR-118,lx+4,FLOOR)),INK)
    c.put(c.mask(box(lx-2,FLOOR-118,lx,FLOOR)),GOLD_DARK)
    c.put(c.mask(lambda p:p.ellipse(lx,FLOOR-5,12,5)),INK)
    medallion(c,lx,FLOOR-128,15,GOLD_DARK)
    star(c,lx,FLOOR-128,11,GOLD)


def wand_shop_door(c, _k):
    door(c, WAND_SHOP[1] - 110, 52)
    c.put(c.mask(lambda p:p.line([(WAND_SHOP[1]-90,570),(WAND_SHOP[1]-85,563),(WAND_SHOP[1]-69,570)],1.4)),INK)
    rounded_panel(c,WAND_SHOP[1]-105,570,WAND_SHOP[1]-63,585,CREAM,INK,4,1.5)
    c.put(c.mask(lambda p:p.line([(WAND_SHOP[1]-97,573),(WAND_SHOP[1]-71,581)],3.4)),PINK_DARK)


PIECES: Dict[str, Piece] = {
    "square_wand_shop_door": Piece((WAND_SHOP[1] - 110, FLOOR - 110, WAND_SHOP[1] - 58, FLOOR), wand_shop_door),
    "square_bakery_door": Piece((BAKERY[0] + 50, FLOOR - 110, BAKERY[0] + 102, FLOOR),
                                lambda c, _: door(c, BAKERY[0] + 50, 52, PINK_DARK)),
    "square_house_door": Piece(((HOUSE[0] + HOUSE[1]) // 2 - 31, FLOOR - 110, (HOUSE[0] + HOUSE[1]) // 2 + 31, FLOOR),
                               lambda c, _: door(c, (HOUSE[0] + HOUSE[1]) // 2 - 31, 62, PINK)),
    "square_wand_shop": Piece((WAND_SHOP[0] - 20, 180, WAND_SHOP[1] + 20, FLOOR), wand_shop),
    "square_bakery": Piece((BAKERY[0] - 20, 170, BAKERY[1] + 20, FLOOR), bakery),
    "square_well": Piece((WELL[0] - 60, FLOOR - 230, WELL[1] + 60, FLOOR), well),
    "square_beanstalk": Piece((1696, 0, 1912, FLOOR), beanstalk),
    "square_house": Piece((HOUSE[0], 110, HOUSE[1], FLOOR), house),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]

# Reuse the existing room-space elevations in Scene Composer.
from ._district_props import scene_assets as _scene_assets, scene_frame as _scene_frame

SCENE_ASSETS = _scene_assets(PIECES)


def source_frame(target, row, index, density=1):
    return _scene_frame(PIECES, PAL, target, row, index, density)
