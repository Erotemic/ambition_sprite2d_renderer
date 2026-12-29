"""Static ingredients for the Noodle Dimension.

Whole ingredients and prepared pieces share geometry and material palettes.
Each target has its own frame and can be placed independently. No game
behavior, contact shadow, or externally generated image is part of the art.
"""
from functools import partial
from math import cos, pi, sin
from random import Random

from PIL import Image

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._food_pen import inked, surface
from ._scenery_surface_art import clipped, curve

INK = '#52382c'
GREEN_INK = '#30472c'
LEAF = ('#36542e', '#5b853e', '#9dbb57', '#c9d97c')
CARROT = ('#a44925', '#dc702d', '#f49a39', '#ffca69')
LEEK = ('#44744a', '#82a95c', '#d4d9a0', '#fff1cf')
ONION = ('#93603c', '#c58b42', '#e0b05d', '#f9d78f')
RED_ONION = ('#77384f', '#aa5474', '#ce8195', '#efb8bb')
POTATO = ('#87603d', '#b88a53', '#d5b06e', '#f1d496')
BREAD = ('#86502e', '#b77336', '#de9d49', '#f4c674')
CRUMB = ('#bf995d', '#e3c28b', '#f8e1b0', '#fff0ce')
TOMATO = ('#982d2d', '#c74231', '#ea6542', '#ffab73')
MUSHROOM = ('#85543d', '#b37d50', '#d2a372', '#efd2a5')
CREAM = ('#af9780', '#d3bba4', '#f0ddc2', '#fff1d6')
PASTA = ('#a16f38', '#d4a251', '#f0cb79', '#ffe8ab')
SOBA = ('#654c38', '#98704e', '#bd9465', '#e1bb88')
UDON = ('#b4a17a', '#d9c7a0', '#eee0be', '#fff4d9')

# Paint on a local work canvas, then put the result in a source frame with a
# fixed bottom anchor. Frame sizes in ART are part of the authored contract.
WORK = (112, 104)


def paint(c, pts, palette, seed=0, edge=INK, width=1.1, kind='shell'):
    mask = surface(c, pts, palette, seed=seed, kind=kind)
    if edge:
        c.line(pts, edge, width, closed=True)
    return mask


def ell(cx, cy, rx, ry, angle=0, lobes=0, wobble=0):
    pts = []
    for i in range(64):
        a = 2*pi*i/64
        r = 1 + wobble*cos(lobes*a+.4)
        x, y = rx*r*cos(a), ry*r*sin(a)
        pts.append((cx+x*cos(angle)-y*sin(angle), cy+x*sin(angle)+y*cos(angle)))
    return pts


def oval(c, cx, cy, rx, ry, palette, seed=0, angle=0, edge=INK,
         lobes=0, wobble=0):
    return paint(c, ell(cx, cy, rx, ry, angle, lobes, wobble), palette, seed, edge)


def leaf(c, base, tip, width, palette=LEAF, *, jagged=False):
    x,y = base; dx,dy = tip[0]-x,tip[1]-y
    length = max(.01, (dx*dx+dy*dy)**.5)
    nx,ny = -dy/length,dx/length
    left=[]; right=[]
    for i in range(13):
        t=i/12
        r=width*sin(pi*t)**.85
        if jagged and 0<i<12:
            r *= 1.0 if i%2 else .70
        center=(x+dx*t,y+dy*t)
        left.append((center[0]+nx*r,center[1]+ny*r))
        right.append((center[0]-nx*r,center[1]-ny*r))
    c.poly(left+right[::-1],palette[1],GREEN_INK,.9)
    c.poly(left+[tip,base],palette[2],None)
    c.line([base,(x+dx*.43,y+dy*.43), (x+dx*.9,y+dy*.9)],palette[0],.65)
    if width >= 4:
        for t in (.35,.56,.73):
            mid=(x+dx*t,y+dy*t)
            for side in (-1,1):
                c.line([mid,(x+dx*(t+.13)+side*nx*width*.59,
                             y+dy*(t+.13)+side*ny*width*.59)],palette[0],.48)


def stem(c, a, b, width=2.3, palette=LEAF):
    c.line([a,b],GREEN_INK,width+1.2)
    c.line([a,b],palette[1],width)
    c.line([(a[0]-.4,a[1]),(b[0]-.4,b[1])],palette[2],.75)


def carrot(c):
    for tip,w in (((37,10),4),((47,8),4),((58,12),4),((67,17),3.6),((31,20),3.3)):
        stem(c,(48,34),tip,1.6)
        leaf(c,(48,34),tip,w,jagged=True)
    pts=curve([(42,31),(52,29),(61,36),(60,48),(52,67),(40,82),
               (29,92),(33,74),(34,55),(36,40)],closed=True)
    mask=paint(c,pts,CARROT,11)
    d=Canvas(c.size,super_scale=c.s)
    for x,y,w in ((39,40,9),(52,45,6),(36,53,8),(46,61,7),(35,70,5),(39,79,4)):
        d.line(curve([(x,y),(x+w*.5,y+1.5),(x+w,y+.2)]),CARROT[0],.95)
        d.line([(x+1,y-1),(x+w-1,y-.7)],CARROT[3],.6)
    clipped(c,d,mask)


def coin(c,x,y,r=12,kind='carrot'):
    if kind=='celery':
        # The stalk has a channel and raised edges, not concentric rings.
        pts=curve([(x-r,y-5),(x-r*.76,y+5),(x,y+9),(x+r*.76,y+5),
                   (x+r,y-5),(x+r*.6,y-6),(x+r*.4,y+1),(x,y+3),
                   (x-r*.4,y+1),(x-r*.6,y-6)],closed=True)
        paint(c,[(a,b+3) for a,b in pts],LEAF,8,GREEN_INK,.85)
        paint(c,pts,LEEK,9,GREEN_INK,.85)
        c.line(curve([(x-r*.8,y-3),(x-r*.55,y+4),(x,y+6),
                      (x+r*.55,y+4),(x+r*.8,y-3)]),'#f1edbb',1.2)
        return
    if kind=='carrot':
        skin,inner,core,ring=CARROT,('#c96529','#ee9036','#ffb85d','#ffd179'),'#f5a23d','#d77d33'
    elif kind=='leek':
        skin,inner,core,ring=LEEK,('#92a66c','#b5c58a','#e2e5b5','#fff1d0'),'#f2e9b4','#93ad68'
    else:
        raise ValueError(kind)
    h=r*.69
    oval(c,x,y+3,r,h,skin,5)
    oval(c,x,y,r,h,inner,6)
    c.oval((x,y),r*.78,h*.78,core,ring,.85)
    if kind=='carrot':
        for j in range(11):
            a=2*pi*j/11
            c.line([(x+r*.27*cos(a),y+h*.27*sin(a)),
                    (x+r*.66*cos(a+.11),y+h*.66*sin(a+.11))],ring,.65)
        c.oval((x,y),r*.24,h*.24,'#ffcb70',ring,.6)
    else:
        for f in (.58,.37,.19):
            c.oval((x,y),r*f,h*f,core,ring,.75)


def coin_pile(c,kind):
    for x,y,r in ((48,42,12),(67,46,11),(37,55,11),(58,62,12),(74,59,9)):
        coin(c,x,y,r,kind)


def leek(c, scallion=False, celery=False):
    if scallion:
        for x,tip in ((42,(26,13)),(49,(40,7)),(57,(60,9)),(62,(80,19))):
            pts=curve([(x-4,84),(x-4,64),(tip[0]-2,tip[1]+8),tip,
                       (tip[0]+3,tip[1]+8),(x+4,64),(x+4,84),(x,89)],closed=True)
            paint(c,pts,LEAF,x,GREEN_INK,.85)
            p=curve([(x-4,70),(x-4,83),(x,89),(x+4,83),(x+4,69),
                     (x,64)],closed=True)
            paint(c,p,CREAM,x+1,'#a9a787',.6)
            c.line(curve([(x-1.5,80),(x-1,64),(tip[0],tip[1]+7)]),'#d1dca0',.85)
            for dx in (-2,0,2):
                c.line([(x+dx,87),(x+dx*1.5,93)],'#aa8867',.65)
        return
    if celery:
        for x,tx,ty in ((45,25,18),(53,49,9),(59,75,18)):
            pts=curve([(x-5,87),(x-8,68),(tx-4,ty+20),(tx+2,ty+17),
                       (x+5,68),(x+6,86)],closed=True)
            paint(c,pts,LEEK,11+x,GREEN_INK,.9)
            c.line(curve([(x,83),(x-1,60),(tx,ty+20)]),'#eff1bf',1.3)
            for off in (-12,0,12):
                leaf(c,(tx,ty+24),(tx+off,ty+(abs(off)//2)),6,jagged=True)
        return
    for tx,ty,w in ((27,12,7),(40,6,7),(57,8,8),(73,14,7),(81,25,6)):
        leaf(c,(50,57),(tx,ty),w)
    for x,dx in ((51,0),):
        pts=curve([(x-7,43),(x-9,68),(x-8,83),(x,88),(x+8,82),
                   (x+8,65),(x+7,43),(x+dx,34)],closed=True)
        paint(c,pts,LEEK,23+x,GREEN_INK)
        # The blanched stem grades from the green sheath to the white base.
        d=Canvas(c.size,super_scale=c.s)
        p=curve([(x-5,64),(x-7,80),(x,85),(x+6,80),(x+5,61),(x,69)],closed=True)
        paint(d,p,CREAM,7,None)
        c.image.alpha_composite(d.image)
        for k in (-3,0,3):
            c.line(curve([(x+k,46),(x+k-.7,61),(x+k,79)]), '#d8e1a2',.65)
        for k in (-4,-2,0,2,4):
            c.line([(x+k*.7,85),(x+k,90),(x+k*1.45,93)],'#aa8867',.75)


def bulb(c,palette=ONION):
    pts=curve([(55,18),(60,29),(71,38),(78,55),(76,68),(66,79),(55,82),
               (40,78),(31,67),(29,54),(36,39),(48,28)],closed=True)
    mask=paint(c,pts,palette,9)
    d=Canvas(c.size,super_scale=c.s)
    for x in (-17,-9,0,9,17):
        d.line(curve([(55+x*.16,27),(55+x,49),(55+x*.85,67),(55+x*.17,80)]),palette[0],.8)
        if x<0:
            d.line(curve([(54+x*.2,31),(54+x,50),(54+x*.85,66)]),palette[3],.65)
    clipped(c,d,mask)
    c.poly([(50,29),(52,18),(48,11),(55,13),(58,8),(61,19),(60,29)],palette[1],INK,.9)
    for k in (-4,-2,0,2,4):
        c.line([(55+k,80),(55+k*1.3,85)],'#9c7851',.85)


def onion_half(c,palette=ONION):
    oval(c,55,55,24,18,palette,8)
    oval(c,53,50,23,17,CREAM if palette==ONION else ('#bd7b90','#e5adbb','#f5d6d6','#fff2df'),9)
    for f in (.86,.66,.46,.24):
        c.oval((53,50),23*f,17*f,'#f6e4c8' if palette==ONION else '#f2cad1',palette[1],.85)
    c.oval((53,50),3,2,'#f8f1d8',None)


def garlic(c, single=False):
    if single:
        pts=curve([(57,29),(59,37),(69,46),(68,60),(57,72),(44,70),(40,61),(46,46)],closed=True)
        paint(c,pts,CREAM,15)
        c.line(curve([(57,36),(52,47),(49,61),(54,67)]),'#cbb29e',1)
        return
    c.poly([(51,40),(50,24),(45,14),(58,17),(61,25),(62,40)],CREAM[1],INK,1)
    for x,y,rx,ry,a in ((40,56,14,19,-.3),(69,56,14,19,.3),
                       (48,61,15,23,-.2),(63,62,14,23,.18),(55,59,10,25,0)):
        oval(c,x,y,rx,ry,CREAM,int(x),a,edge='#806656')
        c.line(curve([(x-2,y-ry+3),(x-5,y),(x-1,y+ry-4)]),'#e9cbd0',.85)
    for k in range(-7,8,3):
        c.line([(55+k,84),(55+k*1.2,89)],'#9a7859',.8)


def potato(c, half=False):
    pts=curve([(33,37),(47,30),(66,31),(80,43),(81,57),(72,71),(54,76),
               (35,70),(26,56)],closed=True)
    mask=paint(c,pts,POTATO,20)
    if half:
        oval(c,53,49,23,15,CRUMB,21,-.15)
        c.line(curve([(36,49),(44,40),(61,40),(72,44)]),'#fff0b6',1.2)
    else:
        rng=Random(12); d=Canvas(c.size,super_scale=c.s)
        for _ in range(34):
            x,y=rng.uniform(30,79),rng.uniform(32,73)
            d.oval((x,y),rng.uniform(.4,1.2),rng.uniform(.4,.7),'#9c7046',None)
        for x,y in ((37,49),(65,37),(57,64),(73,52)):
            d.line(curve([(x-2,y),(x,y+1.1),(x+2,y)]),POTATO[0],1.1)
            d.line([(x-1,y+2),(x+1,y+2)],POTATO[3],.65)
        clipped(c,d,mask)


def diced(c,kind):
    palette,face = {'potato':(POTATO,CRUMB), 'carrot':(CARROT,CARROT),
                    'onion':(('#baa790','#ded0b6','#f5e9cf','#fff2de'),CREAM), 'celery':(LEAF,LEEK)}[kind]
    for x,y,s in ((45,42,9),(63,44,8),(34,56,7),(53,58,10),(72,58,8),(45,70,7)):
        c.poly([(x-s,y),(x,y+s*.5),(x,y+s*1.3),(x-s,y+s*.8)],palette[1],INK,.85)
        c.poly([(x,y+s*.5),(x+s,y),(x+s,y+s*.8),(x,y+s*1.3)],palette[0],INK,.85)
        c.poly([(x-s,y),(x,y-s*.5),(x+s,y),(x,y+s*.5)],face[2],INK,.85)
        c.line([(x-s+2,y),(x,y-s*.5+1),(x+s-2,y)],face[3],.75)
        if kind=='onion':
            c.line([(x-s+2,y+2),(x,y+s*.5-1),(x+s-2,y+2)],'#c9b598',.65)
            c.line([(x-s+1,y+s*.44),(x,y+s*.9)],'#f7e9d1',.65)
        elif kind=='potato':
            c.line([(x-s+2,y+s*.56),(x-2,y+s*1.11)],POTATO[0],.65)


def root(c,radish=False):
    pal=('#9f3a50','#d35a76','#e98998','#ffbfbd') if radish else ('#81576b','#b987a6','#e8c8b4','#f8ecd0')
    for tip,w in (((32,13),7),((47,7),9),((64,9),8),((78,21),7)):
        leaf(c,(54,38),tip,w,jagged=True)
    pts=curve([(53,33),(69,39),(76,54),(70,68),(60,76),(54,86),
               (48,78),(36,68),(31,54),(38,40)],closed=True)
    mask=paint(c,pts,pal,26)
    # The pale root surface is exposed toward the tip.
    d=Canvas(c.size,super_scale=c.s)
    p=curve([(29,62),(42,67),(57,60),(76,57),(75,77),(56,87),(37,77)],closed=True)
    paint(d,p,CREAM,27,None)
    clipped(c,d,mask)
    c.line(curve([(54,83),(51,89),(44,93)]),'#a98a70',1.2)
    for x,y in ((38,61),(65,53),(49,73)):
        c.line([(x,y),(x+4,y+.7)],pal[0],.6)


def mushroom(c,slice_=False):
    if slice_:
        pts=curve([(31,49),(38,34),(55,28),(73,34),(81,49),(77,57),
                   (63,59),(63,77),(46,77),(46,59),(33,57)],closed=True)
        paint(c,pts,CREAM,31)
        c.line(curve([(32,49),(39,35),(55,30),(73,36),(80,49)]),MUSHROOM[1],4)
        for x in range(37,76,5):
            c.line(curve([(x,51),(55+(x-55)*.7,55),(55+(x-55)*.24,58)]),'#946b51',.85)
        c.line([(48,63),(49,74)],'#fff0d2',1.2)
        return
    pts=curve([(47,45),(64,45),(63,60),(68,76),(59,82),(44,79),(46,63)],closed=True)
    paint(c,pts,CREAM,30)
    for x in (48,54,61):
        c.line(curve([(x,56),(x-1,66),(x+1,76)]),CREAM[1],.7)
    oval(c,55,49,27,10,('#75513e','#a27959','#d4af86','#ecd1ae'),32)
    for x in range(32,80,4):
        c.line(curve([(x,48),(55+(x-55)*.65,53),(55+(x-55)*.22,55)]),'#6f4c3b',.85)
    pts=curve([(28,48),(32,34),(42,24),(55,21),(69,26),(79,36),(82,48),
               (70,51),(55,49),(40,52)],closed=True)
    mask=paint(c,pts,MUSHROOM,33)
    d=Canvas(c.size,super_scale=c.s); rng=Random(33)
    for _ in range(20):
        x,y=rng.uniform(31,80),rng.uniform(24,50)
        d.oval((x,y),rng.uniform(.4,1.2),.55,MUSHROOM[3],None)
    clipped(c,d,mask)


def tomato(c,half=False):
    if half:
        oval(c,55,55,25,19,TOMATO,34)
        oval(c,54,50,24,17,('#a73832','#e05d45','#f78c60','#ffc18a'),35)
        for j in range(5):
            a=2*pi*j/5-.6
            x,y=54+13*cos(a),50+8*sin(a)
            c.oval((x,y),6,3.7,'#b94535','#ffb17a',.9,angle=a)
            for k in (-1,1):
                c.oval((x+k*2*cos(a),y+k*1.5*sin(a)),1.3,.7,'#f6d092',None,angle=a)
        c.oval((54,50),4,3,'#f4cd8e',None)
        return
    oval(c,55,53,27,23,TOMATO,36,lobes=5,wobble=.045)
    c.line(curve([(36,44),(39,37),(47,34)]),'#ffb58a',2)
    for i in range(5):
        a=2*pi*i/5-.9
        leaf(c,(55,32),(55+15*cos(a),33+7*sin(a)),2.7)
    stem(c,(55,33),(58,23),3)


def pepper(c, chili=False, slice_=False):
    if slice_:
        oval(c,55,55,23,15,TOMATO,40,lobes=4,wobble=.07)
        c.poly(ell(55,53,16,9,lobes=4,wobble=.1),'#e4a16a',INK,.8)
        # A hollow section: remove the actual center, not a dark painted hole.
        c.poly(ell(55,53,13,7,lobes=4,wobble=.12),(0,0,0,0),None)
        return
    if chili:
        pts=curve([(66,22),(76,29),(72,45),(60,64),(41,76),(25,79),
                   (38,70),(48,55),(51,38),(55,25)],closed=True)
        paint(c,pts,TOMATO,41)
        c.line(curve([(60,29),(59,45),(49,63),(39,70)]),'#ff9b6b',1.8)
        stem(c,(65,24),(72,14),3)
        return
    for x,y,rx,ry in ((42,54,14,24),(68,54,14,24),(55,55,15,27)):
        oval(c,x,y,rx,ry,TOMATO,x)
    c.line(curve([(49,37),(45,48),(47,62)]),'#ff9d69',1.8)
    c.oval((55,31),8,4,LEAF[1],GREEN_INK,.8)
    stem(c,(55,31),(58,20),4)


def cabbage(c,wedge=False):
    if wedge:
        pts=curve([(26,70),(43,33),(55,24),(71,40),(83,70),(55,79)],closed=True)
        mask=paint(c,pts,LEEK,43,GREEN_INK)
        d=Canvas(c.size,super_scale=c.s)
        for r in range(10,40,6):
            d.line(curve([(55-r,72),(55-r*.65,52),(55,72-r),(55+r*.65,52),(55+r,72)]),LEAF[1],1.1)
        clipped(c,d,mask)
        c.poly([(49,77),(55,60),(61,77)],CREAM[3],LEAF[1],.8)
        return
    oval(c,55,54,29,27,LEAF,44,lobes=5,wobble=.045,edge=GREEN_INK)
    for points in ([(28,55),(40,29),(60,36),(68,53),(54,79),(34,72)],
                   [(79,42),(69,32),(51,41),(46,66),(58,81),(79,68)],
                   [(33,69),(33,46),(54,48),(67,59),(60,80),(45,81)]):
        pts=curve(points,closed=True)
        paint(c,pts,LEAF,45,GREEN_INK,.95)
        x,y=points[-2]; a,b=points[1]
        c.line(curve([(x,y),((x+a)/2+3,(y+b)/2),(a,b)]),LEAF[3],1.1)
        for t in (.3,.52,.73):
            xx=x+(a-x)*t; yy=y+(b-y)*t
            c.line([(xx,yy),(xx-7,yy-3)],LEAF[2],.65)


def broccoli(c,floret=False):
    stem(c,(55,83),(55,42),10 if floret else 14)
    for x,y in ((41,44),(68,44),(54,32)):
        stem(c,(55,69),(x,y),5)
    spots=((45,35,13),(62,34,13),(35,46,12),(73,46,12),(52,48,16),(63,49,11))
    if floret: spots=((45,42,11),(62,42,11),(54,34,13),(54,49,13))
    rng=Random(51)
    for x,y,r in spots:
        oval(c,x,y,r,r*.8,('#254b31','#3e7041','#65914a','#a0b75e'),x+y,edge=GREEN_INK,lobes=6,wobble=.08)
        for _ in range(9):
            a=rng.uniform(0,2*pi); d=rng.uniform(0,r*.7)
            c.disk((x+d*cos(a),y+d*.75*sin(a)),rng.uniform(.7,1.5),'#83a558',None)


def herbs(c):
    for tip in ((27,34),(38,20),(52,16),(67,20),(82,34),(76,44)):
        stem(c,(54,86),tip,1.8)
        dx,dy=tip[0]-54,tip[1]-86
        for t in (.38,.58,.78,.96):
            x,y=54+dx*t,86+dy*t
            for side in (-1,1):
                leaf(c,(x,y),(x+side*(7+4*t),y-9),4.2,jagged=True)
    tie(c,54,70)


def ginger(c):
    pts=curve([(25,59),(25,49),(35,44),(39,29),(49,26),(55,34),
               (54,48),(62,49),(65,32),(74,27),(81,34),(78,50),
               (73,56),(87,61),(88,71),(79,77),(65,71),(58,76),
               (44,75),(35,69),(25,69)],closed=True)
    mask=paint(c,pts,('#976143','#bd9366','#e0bc8a','#f6dcb0'),53)
    d=Canvas(c.size,super_scale=c.s)
    for p in ([(29,47),(35,56),(30,67)],[(42,32),(47,38),(52,39)],
              [(43,49),(46,57),(45,69)],[(62,48),(66,58),(61,69)],
              [(67,34),(73,42),(80,41)],[(76,61),(78,66),(75,74)]):
        d.line(curve(p),'#9c704a',1.4)
        d.line(curve([(x-1,y-1) for x,y in p]),'#e6c79c',.8)
    rng=Random(53)
    for _ in range(35):
        x,y=rng.uniform(28,87),rng.uniform(29,76)
        d.line([(x,y),(x+1.3,y+.7)],'#b08b63',.7)
    clipped(c,d,mask)


def tie(c,x,y):
    for dy in (-1.5,1.5):
        c.line([(x-8,y+dy),(x+8,y+dy)],'#765038',2.1)
        c.line([(x-8,y+dy-.5),(x+8,y+dy-.5)],'#e0b681',.65)
    for side in (-1,1):
        c.line(curve([(x,y),(x+side*11,y-8),(x+side*12,y-2),(x,y)]),'#95613a',1.8)
        c.line(curve([(x,y),(x+side*5,y+5),(x+side*8,y+9)]),'#95613a',1.7)


def loaf(c,kind='round'):
    if kind=='slice':
        pts=curve([(36,69),(34,45),(41,34),(55,30),(70,34),(77,45),(74,69)],closed=True)
        paint(c,pts,BREAD,60)
        inset=curve([(40,65),(39,46),(45,38),(55,35),(66,38),(72,46),(70,65)],closed=True)
        mask=paint(c,inset,CRUMB,61,None)
        bounds=(40,37,71,66)
    else:
        rx,ry=(41,14) if kind=='baguette' else (29,21)
        pts=(ell(55,54,rx,ry,-.10,lobes=4,wobble=.04) if kind=='baguette'
             else curve([(25,59),(28,45),(39,34),(55,29),(71,34),(82,46),
                         (85,61),(76,71),(55,76),(35,72)],closed=True))
        mask=paint(c,pts,BREAD,62)
        bounds=(55-rx,54-ry-3,55+rx,54+ry+2)
        for x,y in (((28,50),(43,47),(58,45),(73,44)) if kind=='baguette'
                    else ((44,46),(57,42),(70,47))):
            p=curve([(x-6,y+4),(x-2,y-2),(x+6,y-5)])
            c.line(p,BREAD[0],3.3)
            c.line([(a-.4,b-1) for a,b in p],CRUMB[2],1.35)
    rng=Random(62); d=Canvas(c.size,super_scale=c.s)
    for _ in range(70 if kind!='slice' else 35):
        x=rng.uniform(bounds[0],bounds[2]);y=rng.uniform(bounds[1],bounds[3])
        r=rng.uniform(.35,1.4)
        d.oval((x,y),r,r*.65,CRUMB[0] if kind=='slice' else (BREAD[0] if rng.random()<.55 else CRUMB[2]),None)
    clipped(c,d,mask)


def stick(c,bundle=False):
    for y,dx in ((43,4),(50,-4),(58,2)) if bundle else ((53,0),):
        pts=curve([(17+dx,y-4),(37+dx,y-5),(61+dx,y-4),(90+dx,y-5),
                   (95+dx,y),(90+dx,y+4),(56+dx,y+5),(23+dx,y+4),(15+dx,y)],closed=True)
        mask=paint(c,pts,BREAD,int(y))
        d=Canvas(c.size,super_scale=c.s); rng=Random(y)
        for _ in range(25):
            x=rng.uniform(17+dx,94+dx); yy=y+rng.uniform(-4,4)
            d.disk((x,yy),rng.uniform(.3,.8),CRUMB[2] if rng.random()<.5 else BREAD[0],None)
        clipped(c,d,mask)
        c.line(curve([(21+dx,y-2),(54+dx,y-2.5),(87+dx,y-2)]),BREAD[3],.85)


def strand(c,pts,palette,width):
    c.line(pts,palette[0],width+1.0)
    c.line(pts,palette[1],width)
    c.line([(x,y-width*.21) for x,y in pts],palette[2],max(.7,width*.36))


def dried(c):
    rng=Random(64)
    for i in range(15):
        y=38+i*1.6; x=rng.uniform(15,19)
        strand(c,[(x,y),(56,y-2),(92+rng.uniform(-2,2),y-3)],PASTA,2.3)
        c.disk((x,y),1.3,PASTA[3],PASTA[0],.5)
    for x in (52,56,60):
        c.line([(x,35),(x+1,59)],'#765038',2)
        c.line([(x-.4,36),(x+.5,58)],'#e0b681',.7)
    tie(c,56,39)


def nest(c,kind):
    palette={'wheat':PASTA,'soba':SOBA,'ramen':PASTA,'udon':UDON}[kind]
    width={'wheat':3.5,'soba':2.5,'ramen':2.8,'udon':6.5}[kind]
    rng=Random(67)
    for k in range(12):
        phase=rng.uniform(0,2*pi)
        r=(22-1.0*k if k<7 else 13+rng.uniform(-3,4))
        cx=55+rng.uniform(-4,4); cy=60-min(k,7)*1.3+rng.uniform(-2,2)
        pts=[]
        for j in range(100):
            a=phase+j*2*pi/85
            wiggle=(2.5*sin(14*a+phase) if kind=='ramen' else 2.2*sin(3*a+phase))
            rr=r+wiggle
            pts.append((cx+rr*cos(a),cy+rr*.59*sin(a)))
        strand(c,pts,palette,width)
    for pts in ([(39,49),(48,40),(66,42),(72,49)],
                [(67,48),(61,55),(45,54),(43,47)],
                [(48,42),(51,48),(61,50),(65,44)]):
        if kind=='ramen':
            pts=[(x,y+1.6*sin(i*1.8)) for i,(x,y) in enumerate(curve(pts))]
        else:
            pts=curve(pts)
        strand(c,pts,palette,width)


def pasta_piece(c,kind):
    if kind=='penne':
        p=[(31,60),(65,34),(79,39),(80,49),(46,75),(32,70)]
        paint(c,p,PASTA,70)
        for k in (0,3,6,9):
            c.line([(35+k,62+k*.58),(68+k,38+k*.6)],PASTA[0],.85)
        c.oval((72,42),8,5,PASTA[0],INK,.9,angle=.6)
        c.oval((72,42),5.3,3,'#65432a',PASTA[3],.65,angle=.6)
    elif kind=='farfalle':
        p=curve([(29,40),(39,42),(51,51),(59,51),(72,40),(81,41),(76,55),
                 (81,69),(72,70),(59,60),(51,60),(39,69),(29,70),(34,55)],closed=True)
        paint(c,p,PASTA,71)
        for k in (-1,1):
            c.line([(55+k*5,55),(55+k*17,47)],PASTA[0],1)
            c.line([(55+k*5,58),(55+k*17,64)],PASTA[0],1)
        c.box((55,55),5,8,PASTA[2],INK,.85,r=3)
    else:
        p=[]
        for i in range(40):
            a=2*pi*i/40
            r=(1 if i%2 else .93)
            p.append((55+25*r*cos(a)/(max(abs(cos(a)),abs(sin(a)))**.55),
                      55+19*r*sin(a)/(max(abs(cos(a)),abs(sin(a)))**.55)))
        paint(c,p,PASTA,72)
        oval(c,55,54,17,12,PASTA,73,edge=PASTA[0])
        c.line(curve([(43,52),(48,47),(57,46)]),PASTA[3],1.2)


def egg(c,half=False):
    if half:
        oval(c,55,56,17,23,CREAM,74,angle=.6)
        oval(c,54,53,15,21,('#d6c7ae','#ede1c8','#fff0d8','#fff8e7'),75,angle=.6)
        oval(c,54,55,9,10,('#c48a31','#e7b53f','#f8d36a','#ffe69a'),76,angle=.6)
    else:
        pts=curve([(55,26),(67,36),(74,54),(70,72),(55,80),(40,73),(36,56),(43,37)],closed=True)
        paint(c,pts,CREAM,77)


def salt(c):
    rng=Random(78)
    grains=[]
    for i in range(160):
        x=rng.uniform(27,83); y=rng.uniform(42,71)
        if abs(x-55)> (y-38)*.98: continue
        grains.append((x,y,rng.uniform(1.8,4.4)))
    for x,y,r in sorted(grains,key=lambda p:p[1]):
        c.poly([(x-r,y),(x,y-r*.55),(x+r,y),(x,y+r*.6)],'#fff3dc','#a7a1a0',.55)
        c.poly([(x-r,y),(x,y+r*.6),(x,y+r*1.35),(x-r,y+r*.75)],'#d7d2c8','#aaa5a0',.55)
        c.poly([(x,y+r*.6),(x+r,y),(x+r,y+r*.75),(x,y+r*1.35)],'#b9c4c8','#aaa5a0',.55)


def source(size, draw):
    c=Canvas(WORK)
    draw(c)
    im=inked(c)
    box=im.getbbox()
    im=im.crop(box)
    w,h=size
    # The contour adds a little: a food that filled its frame gets smaller.
    factor=min((w-6)/im.width,(h-7)/im.height,1.)
    if factor<.85:
        raise ValueError(f'Ingredient {im.size} does not fit source frame {size}')
    if factor<1:
        im=im.resize((round(im.width*factor),round(im.height*factor)),Image.Resampling.LANCZOS)
        im=im.crop(im.getbbox())
    result=Image.new('RGBA',size)
    result.alpha_composite(im,((w-im.width)//2,h-4-im.height))
    return (result,)


# The frame sizes are logical sprite pixels, not menu icon dimensions.
# The same whole and cut items can be scaled independently at placement.
_SPECS = {
    'carrot': ((56,100),carrot),
    'carrot_coin': ((36,34),partial(coin,x=55,y=55)),
    'carrot_slices': ((76,54),partial(coin_pile,kind='carrot')),
    'carrot_diced': ((70,60),partial(diced,kind='carrot')),
    'leek': ((80,100),leek),
    'leek_ring': ((36,34),partial(coin,x=55,y=55,kind='leek')),
    'leek_slices': ((76,54),partial(coin_pile,kind='leek')),
    'scallion': ((76,100),partial(leek,scallion=True)),
    'celery': ((92,100),partial(leek,celery=True)),
    'celery_slices': ((76,54),partial(coin_pile,kind='celery')),
    'celery_diced': ((70,60),partial(diced,kind='celery')),
    'onion': ((62,90),bulb),
    'red_onion': ((62,90),partial(bulb,palette=RED_ONION)),
    'onion_half': ((62,54),onion_half),
    'red_onion_half': ((62,54),partial(onion_half,palette=RED_ONION)),
    'onion_diced': ((70,60),partial(diced,kind='onion')),
    'garlic_bulb': ((72,90),garlic),
    'garlic_clove': ((44,58),partial(garlic,single=True)),
    'potato': ((68,64),potato),
    'potato_half': ((68,64),partial(potato,half=True)),
    'potato_diced': ((70,60),partial(diced,kind='potato')),
    'turnip': ((70,100),root),
    'radish': ((70,100),partial(root,radish=True)),
    'mushroom': ((70,78),mushroom),
    'mushroom_slice': ((64,66),partial(mushroom,slice_=True)),
    'tomato': ((68,76),tomato),
    'tomato_half': ((64,58),partial(tomato,half=True)),
    'bell_pepper': ((66,80),pepper),
    'pepper_ring': ((62,52),partial(pepper,slice_=True)),
    'chili_pepper': ((66,80),partial(pepper,chili=True)),
    'cabbage': ((72,72),cabbage),
    'cabbage_wedge': ((70,72),partial(cabbage,wedge=True)),
    'broccoli': ((78,82),broccoli),
    'broccoli_floret': ((56,80),partial(broccoli,floret=True)),
    'herb_bunch': ((90,96),herbs),
    'ginger': ((80,72),ginger),
    'bread_loaf': ((76,66),loaf),
    'bread_slice': ((60,60),partial(loaf,kind='slice')),
    'baguette': ((96,48),partial(loaf,kind='baguette')),
    'breadstick': ((94,28),stick),
    'breadstick_bundle': ((104,40),partial(stick,bundle=True)),
    'dried_noodle_bundle': ((96,56),dried),
    'wheat_noodle_nest': ((70,56),partial(nest,kind='wheat')),
    'soba_noodle_nest': ((70,56),partial(nest,kind='soba')),
    'ramen_noodle_nest': ((70,56),partial(nest,kind='ramen')),
    'udon_noodle_nest': ((76,62),partial(nest,kind='udon')),
    'penne': ((64,60),partial(pasta_piece,kind='penne')),
    'farfalle': ((64,48),partial(pasta_piece,kind='farfalle')),
    'ravioli': ((70,58),partial(pasta_piece,kind='ravioli')),
    'egg': ((52,68),egg),
    'egg_half': ((50,62),partial(egg,half=True)),
    'salt_pile': ((78,48),salt),
}
ART = {'noodle_ingredient_'+name: PropArt(size,partial(source,size,draw),'food')
       for name,(size,draw) in _SPECS.items()}
TARGETS = targets(ART)
