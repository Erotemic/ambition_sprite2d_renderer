"""Dairy, dough, diner food, maize, beans and squash.

These are static art states. The game does not yet deform dough or change
food state on impact. All materials are drawn on the ingredient canvas.
"""
from functools import partial
from math import cos, pi, sin
from random import Random

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, curve, fold
from .noodle_ingredients import (BREAD, CRUMB, GREEN_INK, INK, LEAF, CREAM,
                                 TOMATO, oval, paint, source)
from .noodle_proteins import COOKED, SAUSAGE, prism

BUTTER = ('#a8853b', '#d7b553', '#f3dc83', '#fff3bb')
MOZZ = ('#9eaaa0', '#cdd4c4', '#f0ebd9', '#fff9e9')
CHEDDAR = ('#b46729', '#df9333', '#f6b948', '#ffda79')
SWISS = ('#ab8a42', '#d9b55b', '#f3db8c', '#fff0b1')
PARMESAN = ('#b09464', '#d1b582', '#ead6a5', '#fff1c7')
RIND = ('#82603c', '#a77e4a', '#c6a36c', '#e2c28b')
DOUGH = ('#a88d6e', '#d0b693', '#edd8b9', '#fff0d1')
FLOUR = ('#acaa99', '#d1cbbb', '#e9e4d4', '#fffaec')
BURLAP = ('#795e44', '#a78659', '#c7a570', '#e6ca94')
FRY = ('#b67a32', '#e0a13c', '#f5c965', '#ffeb9d')
BUN = ('#9b552b', '#bd7934', '#e2a44a', '#f8cf80')
CORN = ('#a36e22', '#d7a032', '#f5c54f', '#ffed9b')
HUSK = ('#3e592e', '#648040', '#97ae56', '#d1cf80')
BEAN = ('#693244', '#944a53', '#b86e68', '#e0aa8d')
SQUASH = ('#9a4b26', '#cd7433', '#e69b46', '#f8c36b')
SQUASH_FLESH = ('#bb722e', '#e5a33d', '#f4c15a', '#ffe48d')
SQUASH_SKIN = ('#577044', '#8c9c54', '#b7bf78', '#dfd6a1')


def contour(c, pts, pal, seed=0, edge=INK):
    return paint(c, curve(pts, closed=True), pal, seed, edge)


def grain(c, mask, bounds, pal, seed, count=40, radius=(.35, .85)):
    """Add small dark pores and bright grains within the surface."""
    rng = Random(seed)
    layer = Canvas(c.size, super_scale=c.s)
    x0, y0, x1, y1 = bounds
    for i in range(count):
        x, y = rng.uniform(x0,x1), rng.uniform(y0,y1)
        r = rng.uniform(*radius)
        layer.oval((x,y),r,r*.64,pal[0 if i%3==0 else 3],None,
                   angle=rng.uniform(-pi,pi))
    clipped(c,layer,mask)


def butter(c, form='stick'):
    if form == 'stick':
        prism(c,22,47,61,22,16,BUTTER,seed=1)
        # Cut score marks stop at the top edge.
        for x in (36,50,64):
            c.line([(x,47),(x+10,40)],BUTTER[1],.85)
        c.line([(24,49),(81,49)],BUTTER[3],1.1)
    elif form == 'pat':
        prism(c,38,52,28,9,23,BUTTER,seed=2)
        c.line([(39,54),(63,54)],BUTTER[3],.9)
    else:
        p=curve([(17,66),(28,58),(40,59),(48,52),(66,53),(77,59),
                 (91,61),(96,69),(85,76),(66,76),(49,81),(29,76)],closed=True)
        paint(c,p,BUTTER,3,'#b28c42',.8)
        c.line(curve([(25,66),(41,62),(53,56),(65,56)]),BUTTER[3],1.6)
        prism(c,44,51,26,9,14,BUTTER,seed=4)


def mozzarella(c, form='ball'):
    if form == 'ball':
        p=[(25,59),(29,43),(43,33),(60,32),(78,40),(84,54),
           (79,70),(65,78),(46,77),(32,71)]
        contour(c,p,MOZZ,5,'#82887a')
        fold(c,(44,35),(43,42),(59,42),(65,35),2.8,MOZZ[1],MOZZ[3])
        c.line(curve([(30,54),(35,44),(46,39)]),MOZZ[3],1.8)
    elif form == 'slices':
        for x,y in ((41,45),(56,57),(69,68)):
            oval(c,x,y+3,23,12,MOZZ,6,angle=-.20,edge='#818879')
            oval(c,x,y,23,12,MOZZ,7,angle=-.20,edge='#adb3a3')
            c.line(curve([(x-18,y),(x-9,y-7),(x+6,y-8)]),MOZZ[3],1.3)
    elif form == 'shreds':
        rng=Random(8)
        pieces=[]
        for i in range(38):
            a=rng.uniform(0,2*pi); r=rng.random()**.5
            x,y=55+29*r*cos(a),60+13*r*sin(a)
            pieces.append((x,y,rng.uniform(-pi,pi),rng.uniform(9,19)))
        for x,y,a,length in sorted(pieces,key=lambda p:p[1]):
            p=curve([(x-length*.5*cos(a),y-length*.5*sin(a)),(x,y-1.5),
                     (x+length*.5*cos(a),y+length*.5*sin(a))])
            c.line(p,'#979d8b',3.8); c.line(p,MOZZ[2],2.7)
            c.line([(u,v-.5) for u,v in p],MOZZ[3],.8)
    else:
        # A cohesive piece with the strands connected to both masses.
        p=[(14,33),(29,27),(40,38),(35,47),(29,55),(17,54)]
        contour(c,p,MOZZ,9,'#8c9589')
        p=[(74,59),(84,51),(96,56),(99,69),(91,80),(74,77),(67,67)]
        contour(c,p,MOZZ,10,'#8c9589')
        for i,(a,b) in enumerate(((30,38),(33,41),(30,46),(27,50),(35,44))):
            p=curve([(a,b),(47+i*2,45+i*4),(62-i,57+i*3),(75+i*2,62+i*2)])
            c.line(p,'#a4aa98',3.6 if i==2 else 2.1)
            c.line(p,MOZZ[2],2.6 if i==2 else 1.5)
            c.line([(x,y-.4) for x,y in p],MOZZ[3],.65)


def cheese(c, kind='cheddar', form='block'):
    if kind=='cheddar':
        prism(c,26 if form=='block' else 29,44 if form=='block' else 52,
              56 if form=='block' else 49,27 if form=='block' else 4,
              18 if form=='block' else 37,CHEDDAR,seed=12)
        return
    if kind=='parmesan' and form=='wheel':
        p=curve([(17,45),(34,35),(78,35),(94,45),(94,66),(79,77),
                 (34,77),(17,66)],closed=True)
        mask=paint(c,p,RIND,13)
        grain(c,mask,(17,44,94,77),RIND,14,130)
        oval(c,55,44,38,16,PARMESAN,15,edge=RIND[0])
        c.line(curve([(20,45),(33,33),(55,30),(79,35)]),PARMESAN[3],1.2)
        for y in (53,67):
            c.line(curve([(20,y),(35,y+7),(55,y+9),(76,y+7),(91,y)]),RIND[0],.8)
        for x in range(26,87,7):
            c.line([(x,59),(x+1,62)],RIND[3],.9)
        return
    pal = SWISS if kind=='swiss' else PARMESAN
    front=[(19,70),(84,42),(84,72),(19,78)]
    side=[(84,42),(96,47),(96,66),(84,72)]
    # The wedge has a straight cut face and an outer heel.
    paint(c,side,RIND if kind=='parmesan' else (pal[0],pal[0],pal[1],pal[2]),16)
    mask=paint(c,front,pal,17)
    top=[(19,70),(46,34),(96,47),(84,42)]
    paint(c,top,(pal[1],pal[2],pal[3],pal[3]),18)
    if kind=='swiss':
        for x,y,rx,ry in ((43,66,6,3.7),(66,59,5,4),(79,65,3,2.6)):
            c.oval((x,y),rx,ry,pal[0],pal[1],.7)
            c.line(curve([(x-rx*.7,y+1),(x,y+ry),(x+rx*.7,y+1)]),pal[3],.7)
        for x,y in ((46,47),(61,48)):
            c.oval((x,y),4,2,pal[1],pal[0],.7,angle=-.2)
    else:
        grain(c,mask,(20,44,84,78),pal,19,120)
        c.line([(20,76),(83,70)],RIND[1],2.5)


def sack(c, kind='flour'):
    # The mouth is open. The folded cloth rim encloses the visible powder.
    powder=FLOUR if kind=='flour' else CORN
    p=[(29,30),(39,36),(71,36),(80,30),(77,47),(84,64),
       (83,83),(71,89),(39,89),(26,82),(27,63),(34,47)]
    mask=contour(c,p,BURLAP,20)
    grain(c,mask,(25,32,85,90),BURLAP,21,180)
    for a,b,d,e in (((32,43),(41,55),(34,74),(29,81)),
                    ((77,44),(67,57),(79,68),(80,81)),
                    ((35,86),(48,78),(63,78),(75,86))):
        fold(c,a,b,d,e,4,BURLAP[0],BURLAP[3])
    oval(c,55,33,26,9,BURLAP,22)
    oval(c,55,32,21,6,powder,23,edge=BURLAP[0])
    c.line(curve([(30,32),(35,39),(54,42),(73,39),(80,32)]),BURLAP[3],2)
    # A plain painted band marks the sack. No lettering at sprite scale.
    p=curve([(32,55),(55,57),(78,55),(80,67),(55,69),(30,67)],closed=True)
    paint(c,p,('#72543d','#a3835c','#bd9c70','#d9bb8d'),24,None,kind='cloth')
    if kind=='flour':
        c.line([(55,57),(55,69)],'#e9d2a4',1.2)
        for y in (59,63,66):
            c.line([(55,y+1),(51,y-1)],'#e9d2a4',1.5)
            c.line([(55,y+1),(59,y-1)],'#e9d2a4',1.5)
    else:
        c.oval((55,63),3.5,5.4,CORN[2],CORN[0],.7,angle=.2)


def flour_pile(c):
    p=[(13,74),(24,66),(34,65),(43,53),(55,39),(64,46),(77,65),
       (89,69),(98,76),(77,82),(57,80),(36,83),(18,80)]
    mask=contour(c,p,FLOUR,25,'#aaa28e')
    grain(c,mask,(15,40,97,81),FLOUR,26,220,(.3,.7))
    for pts in ([(27,72),(39,66),(51,49)],[(57,49),(62,58),(75,71)],
                [(22,78),(40,75),(52,76)]):
        c.line(curve(pts),FLOUR[3],1.2)


def dough(c, form='lump'):
    if form in ('rope','braid'):
        # Tube layers follow the same centerline and shade the dough surface.
        def rope(points,w):
            p=curve(points)
            c.line(p,DOUGH[0],w+1.4)
            c.line(p,DOUGH[1],w)
            c.line([(x,y-w*.15) for x,y in p],DOUGH[2],w*.60)
            c.line([(x,y-w*.27) for x,y in p],DOUGH[3],.85)
        if form=='rope':
            rope([(18,70),(35,58),(49,39),(69,40),(90,54),(91,71),(69,75),(53,65)],12)
        else:
            # Each overpass covers the previous strand at its crossing.
            for i in range(4):
                x=19+i*19
                rope([(x,65),(x+6,50),(x+14,49),(x+20,65)],13)
            for i in range(4):
                x=19+i*19
                rope([(x,50),(x+7,64),(x+14,65),(x+20,51)],12)
                # Alternate the top strand at each join.
                rope([(x+2,62),(x+6,53),(x+10,50)],12)
        return
    pts = {
        'lump': [(20,67),(25,50),(36,43),(43,35),(61,36),(68,43),(83,44),
                 (94,57),(87,72),(71,78),(55,75),(40,81),(25,75)],
        'flattened': [(13,64),(23,54),(44,50),(65,52),(83,49),(98,58),
                      (94,68),(77,74),(57,71),(33,76),(17,71)],
        'sheet': [(13,60),(20,43),(49,37),(84,42),(97,50),(87,71),(58,76),(26,71)],
        'risen': [(21,66),(24,49),(35,30),(51,23),(66,25),(83,35),(91,51),
                  (88,67),(73,77),(42,79),(26,75)],
    }[form]
    mask=contour(c,pts,DOUGH,27,'#a18466')
    grain(c,mask,(15,24,96,80),FLOUR,28,110,(.3,.85))
    if form=='lump':
        fold(c,(37,46),(62,43),(67,58),(45,66),4,DOUGH[1],DOUGH[3])
        fold(c,(74,48),(65,49),(72,65),(83,67),3,DOUGH[1],DOUGH[3])
        fold(c,(25,64),(32,57),(38,57),(44,62),2.6,DOUGH[1],DOUGH[3])
    elif form=='flattened':
        c.line(curve([(23,62),(40,56),(56,59),(74,56),(87,60)]),DOUGH[3],1.5)
        fold(c,(44,63),(53,59),(65,59),(72,64),2.3,DOUGH[1],DOUGH[3])
    elif form=='sheet':
        c.line(curve([(16,60),(32,65),(57,69),(86,66)]),DOUGH[0],1.4)
        c.line(curve([(20,48),(38,42),(65,44)]),DOUGH[3],1.25)
    else:
        c.line(curve([(28,49),(37,34),(51,28),(64,30)]),DOUGH[3],2.0)
        # Scattered tiny gas dimples distinguish the proofed dough.
        for x,y,r in ((45,43,1.4),(63,37,1.1),(71,55,1.8),(40,61,1.3)):
            c.oval((x,y),r,r*.65,DOUGH[1],DOUGH[3],.55)


def bun(c, x=55, y=52, top=True):
    """The top and bottom halves are shared with the assembled burgers."""
    if top:
        p=curve([(x-34,y+5),(x-29,y-12),(x-15,y-24),(x+4,y-27),
                 (x+23,y-19),(x+32,y-7),(x+34,y+5),(x+17,y+10),
                 (x-17,y+10)],closed=True)
        mask=paint(c,p,BUN,30)
        d=Canvas(c.size,super_scale=c.s); rng=Random(31)
        for i in range(24):
            sx=x+rng.uniform(-27,27); sy=y+rng.uniform(-23,1)
            d.oval((sx,sy),1.7,.65,'#f7dda0','#ac793c',.40,angle=rng.uniform(-1.2,1.2))
        clipped(c,d,mask)
        c.line(curve([(x-29,y-7),(x-15,y-20),(x+4,y-23)]),BUN[3],1.4)
    else:
        p=curve([(x-34,y-4),(x-24,y-9),(x+24,y-9),(x+34,y-4),
                 (x+31,y+7),(x+16,y+12),(x-17,y+12),(x-31,y+7)],closed=True)
        paint(c,p,BUN,32)
        oval(c,x,y-5,33,8,CRUMB,33,edge=BUN[0])


def patty(c,x=55,y=55):
    p=curve([(x-34,y-4),(x-29,y-10),(x-15,y-13),(x+2,y-12),
             (x+23,y-10),(x+34,y-3),(x+31,y+8),(x+19,y+12),
             (x-7,y+13),(x-28,y+9)],closed=True)
    mask=paint(c,p,COOKED,34)
    grain(c,mask,(x-34,y-13,x+34,y+13),COOKED,35,140,(.45,1.2))
    d=Canvas(c.size,super_scale=c.s)
    for j in range(5):
        xx=x-26+j*13
        d.line(curve([(xx,y-8),(xx-7,y-1),(xx-11,y+6)]),COOKED[0],1.8)
    clipped(c,d,mask)


def burger(c, form='hamburger'):
    if form=='bun':
        bun(c,y=66,top=False); bun(c,y=48); return
    if form=='patty':
        patty(c); return
    bun(c,y=78,top=False)
    patty(c,y=65)
    if form=='cheeseburger':
        p=[(19,61),(36,54),(84,56),(92,63),(69,66),(56,76),
           (44,66),(25,68)]
        paint(c,p,CHEDDAR,36,'#ac6b2b',.85)
    # Tomato is a separate red layer. The front edge is visible below the leaf.
    oval(c,54,51,33,8,TOMATO,37)
    c.line(curve([(23,52),(43,56),(68,56),(85,53)]),TOMATO[3],1)
    p=[(18,48),(25,42),(34,47),(43,41),(52,46),(62,41),
       (70,46),(80,42),(92,48),(88,54),(77,56),(70,52),(61,57),
       (49,52),(39,56),(29,52),(20,55)]
    paint(c,p,LEAF,38,GREEN_INK,.9)
    c.line(curve([(24,48),(44,49),(60,48),(84,49)]),LEAF[3],.8)
    bun(c,y=43)


def fry(c,x,y,length,angle=0,width=5):
    # Angle is in the sprite plane. The lighter narrow face gives thickness.
    def t(u,v):
        return (x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle))
    p=[t(-width/2,-length/2),t(width/2,-length/2+1),t(width/2,length/2),t(-width/2,length/2)]
    c.poly(p,FRY[1],FRY[0],.85)
    c.poly([p[0],t(0,-length/2),t(0,length/2),p[3]],FRY[2],None)
    c.line([t(-width*.28,-length/2+2),t(-width*.28,length/2-2)],FRY[3],.75)
    c.line([p[0],p[1]],FRY[0],.8)


def fries(c,form='pile'):
    if form=='single':
        fry(c,55,55,58,1.04,7); return
    if form=='pile':
        for x,y,l,a in ((45,50,51,1.3),(64,50,48,-1.18),(57,62,62,1.42),
                        (38,65,49,.96),(71,63,38,-.67),(50,73,48,1.72),
                        (62,43,42,-.42),(40,46,36,.48)):
            fry(c,x,y,l,a,6)
        return
    carton=('#8e3330','#b74937','#e46745','#fc9d6e')
    contour(c,[(29,42),(39,34),(72,34),(84,42),(78,86),(34,86)],carton,40)
    for x,y,l,a in ((36,40,41,-.24),(45,35,47,.06),(55,31,51,.12),
                    (63,37,47,-.20),(73,38,44,.22),(79,40,37,.35),
                    (49,44,42,-.13),(63,43,40,.20)):
        fry(c,x,y,l,a,6)
    contour(c,[(27,43),(39,51),(55,54),(71,50),(85,43),(78,85),
               (65,91),(45,91),(34,85)],carton,41)
    c.line(curve([(30,46),(43,54),(57,57),(74,52)]),carton[3],1.25)
    c.line([(35,60),(40,84)],carton[0],1.1)
    c.line([(77,59),(72,85)],carton[0],1.1)


def hot_dog(c):
    contour(c,[(12,49),(25,41),(76,39),(95,47),(96,62),(80,74),
               (30,77),(14,69)],BUN,42)
    contour(c,[(18,49),(29,44),(79,43),(91,48),(84,62),(29,66),(18,59)],CRUMB,43)
    contour(c,[(12,50),(15,43),(28,41),(82,37),(98,41),(100,48),
               (94,55),(80,58),(24,63),(15,60)],SAUSAGE,44)
    for x in (23,31,86,93):
        c.line([(x,43),(x+2,56)],SAUSAGE[0],.8)
    p=[(23+i*6,50-i*.3+(3 if i%2 else -3)) for i in range(12)]
    c.line(curve(p),'#a77121',3.3); c.line(curve(p),'#f4cd42',2.2)
    contour(c,[(15,59),(30,65),(83,59),(94,53),(96,65),(79,76),
               (29,79),(14,71)],BUN,45)
    c.line(curve([(20,62),(33,68),(62,65),(83,61)]),BUN[3],1.5)


def corn(c,form='shucked'):
    if form=='kernels':
        rng=Random(50)
        for i in range(29):
            a=rng.uniform(0,2*pi); r=rng.random()**.5
            x,y=55+30*r*cos(a),60+16*r*sin(a)
            c.oval((x,y),3.7,4.5,CORN[1+i%3],CORN[0],.75,angle=rng.uniform(-.8,.8))
            c.oval((x-1,y-1.4),1.4,1.2,CORN[3],None)
        return
    # A tapered cob with the rows following the curved sides of the ear.
    p=curve([(37,77),(39,50),(44,25),(55,12),(65,16),(72,34),
             (73,53),(66,76),(55,89),(44,88)],closed=True)
    mask=paint(c,p,CORN,51)
    d=Canvas(c.size,super_scale=c.s)
    rng=Random(52)
    for j in range(12):
        y=20+j*5.6
        center=56-4*(j/11)**2
        radius=15*sin(pi*(j+1)/14)**.58
        for i in range(5):
            x=center+(i-2)*radius/2.3
            yy=y+1.6*((i-2)/2)**2
            pal=(CORN[1],CORN[2],CORN[2],CORN[3])[rng.randrange(4)]
            d.oval((x,yy),max(2.1,radius/4),3.25,pal,CORN[0],.65,angle=.12)
            d.line([(x-1.4,yy-1),(x+.3,yy-2)],CORN[3],.7)
    clipped(c,d,mask)
    if form=='husk':
        # Broad leaves wrap the lower cob, leaving its tip visible.
        for pts,tip in (([(50,89),(30,74),(25,52),(28,24),(40,45),(54,68)],(29,28)),
                        ([(52,90),(77,73),(86,48),(81,19),(66,48),(58,65)],(81,25)),
                        ([(51,94),(42,80),(43,56),(48,43),(57,69),(67,83)],(48,48))):
            contour(c,pts,HUSK,53,GREEN_INK)
            c.line(curve([(54,88),( (54+tip[0])/2, (80+tip[1])/2),tip]),HUSK[3],1.15)
        for i in range(6):
            x=49+i*2
            c.line(curve([(x,20),(x-2,12),(x+3,7+i%3)]),'#b88d4e',.72)
    else:
        c.line(curve([(50,86),(54,89),(59,85)]),CORN[0],1)


def beans(c):
    rng=Random(54)
    points=[]
    for i in range(21):
        a=rng.uniform(0,2*pi); r=rng.random()**.5
        points.append((55+32*r*cos(a),61+18*r*sin(a),rng.uniform(-pi,pi)))
    for i,(x,y,a) in enumerate(sorted(points,key=lambda p:p[1])):
        def t(u,v): return (x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))
        p=curve([t(-5,-1),t(-3,-4),t(2,-4),t(5,-1),t(4,3),t(1,4),t(-1,1),t(-4,2)],closed=True)
        c.poly(p,BEAN[1+i%2],BEAN[0],.85)
        c.line(curve([t(-3,-2),t(0,-3),t(3,-1)]),BEAN[3],.9)
        c.line([t(0,1),t(2,2)],'#e2bd99',.8)


def squash(c,form='whole'):
    if form=='pumpkin':
        for x,rx,ry in ((35,19,24),(75,19,24),(43,20,27),(67,20,27),(55,18,28)):
            oval(c,x,57,rx,ry,SQUASH,55+x)
            c.line(curve([(x-6,36),(x-12,53),(x-8,71)]),SQUASH[3],1)
        contour(c,[(49,32),(49,19),(54,13),(61,15),(58,23),(62,31)],HUSK,60,GREEN_INK)
        return
    p=[(34,29),(48,24),(64,26),(72,42),(70,52),(82,63),
       (82,78),(68,88),(45,89),(27,79),(26,65),(38,51),(36,40)]
    if form=='whole':
        mask=contour(c,p,SQUASH_SKIN,61,GREEN_INK)
        d=Canvas(c.size,super_scale=c.s)
        for i in range(5):
            dx=(i-2)*7
            d.line(curve([(51+dx*.45,29),(54+dx*.8,47),(55+dx*1.7,69),(55+dx,87)]),SQUASH_SKIN[0],1.5)
            d.line(curve([(52+dx*.45,30),(55+dx*.8,47),(56+dx*1.7,69),(56+dx,86)]),SQUASH_SKIN[3],.7)
        clipped(c,d,mask)
        contour(c,[(46,27),(47,16),(53,13),(58,17),(56,27)],HUSK,62,GREEN_INK)
    else:
        contour(c,[(x+5,y+2) for x,y in p],SQUASH_SKIN,63,GREEN_INK)
        mask=contour(c,p,SQUASH_FLESH,64,SQUASH[0])
        contour(c,[(40,59),(55,52),(70,60),(74,71),(64,81),(44,80),(36,70)],SQUASH,65)
        rng=Random(66)
        for i in range(12):
            x,y=rng.uniform(42,68),rng.uniform(61,77)
            c.oval((x,y),1.8,3.5,CREAM[2],SQUASH[0],.5,angle=rng.uniform(-1,1))
        c.line(curve([(38,34),(45,29),(56,29)]),SQUASH_FLESH[3],1.6)


def tamale(c,opened=False):
    p=[(13,51),(23,38),(78,33),(94,44),(98,57),(89,70),
       (26,76),(15,66)]
    mask=contour(c,p,('#7e7940','#a7a15c','#d4c484','#f1dfa5'),67,'#77653e')
    d=Canvas(c.size,super_scale=c.s)
    for i in range(9):
        d.line(curve([(18,46+i*2.5),(45,43+i*3),(89,38+i*3)]),'#a09251',.85)
    clipped(c,d,mask)
    if opened:
        masa=('#a48b56','#c9b17b','#e6d09a','#f8e6b8')
        mask=contour(c,[(31,44),(43,38),(79,38),(86,46),(84,59),(73,65),
                   (37,65),(29,59)],masa,68)
        grain(c,mask,(29,38,86,65),masa,681,100,(.3,.8))
        c.line(curve([(35,45),(53,41),(76,42)]),masa[3],1.2)
        mask=contour(c,[(20,64),(38,69),(61,71),(91,61),(83,80),(45,85),(24,79)],
                ('#8d8150','#b8a768','#d5c58a','#eee0ac'),69,'#77653e')
        d=Canvas(c.size,super_scale=c.s)
        for j in range(5):
            d.line(curve([(21,65+j*3),(48,72+j*2),(87,65+j*3)]),'#a09251',.65)
        clipped(c,d,mask)
    else:
        c.line(curve([(74,36),(77,47),(79,62),(77,71)]),'#79603b',2.8)
        c.line(curve([(74,36),(77,47),(79,62),(77,71)]),'#e6ce85',1.4)
        c.line(curve([(78,48),(86,40),(92,42),(85,48),(78,48),(69,40),(66,45),(78,48)]),'#a58c4c',1.8)


def cornbread(c):
    prism(c,29,45,52,26,24,CRUMB,seed=70)
    # The crumb face has a coarse grain. The top crust is baked golden.
    mask=paint(c,[(29,45),(81,45),(81,71),(29,71)],CORN,71)
    grain(c,mask,(29,45,81,71),CORN,72,100,(.5,1.35))
    p=[(29,45),(44.6,34),(96.6,34),(81,45)]
    mask=paint(c,p,BREAD,73)
    grain(c,mask,(29,33,97,46),BREAD,74,80,(.35,.9))
    c.line([(29,46),(81,46)],BREAD[1],1.4)


# Apple pie is deliberately absent: it has not been invented in this universe.

# Each entry is an independent logical frame, not a crop of an atlas.
_SPECS = {
    'butter_stick': ((88, 44), butter, {}),
    'butter_pat': ((56,40), butter, {'form':'pat'}),
    'butter_melted': ((96, 52), butter, {'form':'melted'}),
    'mozzarella_ball': ((72, 64), mozzarella, {}),
    'mozzarella_slices': ((88, 68), mozzarella, {'form':'slices'}),
    'mozzarella_shreds': ((88, 80), mozzarella, {'form':'shreds'}),
    'mozzarella_stretch': ((104,72), mozzarella, {'form':'stretch'}),
    'cheddar_block': ((84,52), cheese, {}),
    'cheddar_slice': ((88, 44), cheese, {'form':'slice'}),
    'swiss_wedge': ((92,60), cheese, {'kind':'swiss','form':'wedge'}),
    'parmesan_wheel': ((96, 64), cheese, {'kind':'parmesan','form':'wheel'}),
    'parmesan_wedge': ((92,60), cheese, {'kind':'parmesan','form':'wedge'}),
    'flour_sack': ((72,80), sack, {}),
    'flour_pile': ((100,60), flour_pile, {}),
    'dough_lump': ((88,60), dough, {}),
    'dough_flattened': ((100,44), dough, {'form':'flattened'}),
    'dough_sheet': ((100,56), dough, {'form':'sheet'}),
    'dough_rope': ((104, 64), dough, {'form':'rope'}),
    'dough_braid': ((108,48), dough, {'form':'braid'}),
    'dough_risen': ((88, 72), dough, {'form':'risen'}),
    'burger_bun': ((84, 72), burger, {'form':'bun'}),
    'burger_patty': ((84,40), burger, {'form':'patty'}),
    'hamburger': ((88, 88), burger, {}),
    'cheeseburger': ((88, 88), burger, {'form':'cheeseburger'}),
    'french_fry': ((68,56), fries, {'form':'single'}),
    'french_fries': ((88, 72), fries, {}),
    'french_fries_carton': ((80,100), fries, {'form':'carton'}),
    'hot_dog': ((104,56), hot_dog, {}),
    'maize_husk': ((80,100), corn, {'form':'husk'}),
    'maize_cob': ((52,92), corn, {}),
    'maize_kernels': ((88,52), corn, {'form':'kernels'}),
    'dry_beans': ((88,56), beans, {}),
    'winter_squash': ((72,92), squash, {}),
    'winter_squash_half': ((80, 84), squash, {'form':'half'}),
    'pumpkin': ((92,88), squash, {'form':'pumpkin'}),
    'cornmeal_sack': ((72,80), sack, {'kind':'cornmeal'}),
    'tamale_wrapped': ((100,56), tamale, {}),
    'tamale_open': ((100,68), tamale, {'opened':True}),
    'cornbread': ((84,52), cornbread, {}),
}

ART = {
    'noodle_ingredient_'+name: PropArt(size, partial(source, size, partial(draw, **kw)), 'food')
    for name, (size, draw, kw) in _SPECS.items()
}
TARGETS = targets(ART)
