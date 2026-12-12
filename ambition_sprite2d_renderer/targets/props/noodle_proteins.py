"""Protein, seafood, sushi and teppan props for the Noodle Dimension.

Use the ingredient canvas, material shading and bottom anchor. The whole
and cut forms share material definitions. Cooking and fracture are not
part of these static sheets.
"""
from functools import partial
from math import cos, hypot, pi, sin
from random import Random

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, curve
from .noodle_ingredients import (INK, CREAM, LEAF, GREEN_INK, ONION, paint,
                                 oval, ell, source)

TOFU = ('#b9aa90', '#ded0b4', '#f3e5ca', '#fff6e2')
FRIED = ('#87532c', '#bc7838', '#dfab5c', '#f6d38a')
TEMPEH = ('#977451', '#c4a37a', '#e2c59a', '#f7e3b9')
PORK = ('#8c3b3d', '#c76965', '#e69b91', '#f6c4b0')
FAT = ('#b78f7f', '#ddba9f', '#f2dfc3', '#fff2da')
BEEF = ('#742c32', '#ae4248', '#d16b67', '#ed9588')
CHICKEN = ('#a66b60', '#d79b8b', '#edc0ac', '#ffe0c5')
COOKED = ('#66382d', '#955330', '#bb7647', '#e1a16d')
GRILLED_CHICKEN = ('#875332', '#ba8050', '#e3b178', '#f6d4a0')
SAUSAGE = ('#743a32', '#a95847', '#cf8261', '#e6aa85')
SALMON = ('#a94d36', '#e37c50', '#f6a174', '#ffd0a2')
TUNA = ('#732c49', '#ac3f5a', '#d45e74', '#ef8c96')
SKIN = ('#485767', '#70858b', '#a6b9b4', '#dce4d1')
SHRIMP = ('#ab5141', '#e58061', '#f6ab84', '#ffe0b8')
SQUID = ('#967c90', '#c7acb7', '#ecd6ce', '#fff1df')
OCTOPUS = ('#854657', '#bb6c80', '#da9caa', '#f5c7c6')
RICE = ('#bdb59b', '#ddd6b9', '#f3ead1', '#fff8e5')
NORI = ('#23392e', '#354b39', '#52634a', '#82916a')
EGG = ('#aa7837', '#dca448', '#f4cb67', '#ffe79f')
STEEL = ('#43505b', '#677b89', '#9faeb3', '#d5dedb')
WOOD = ('#79503b', '#a77348', '#c89a60', '#e9bc7d')
DARK = '#543d38'


def shift(pts, dx, dy):
    return [(x+dx, y+dy) for x,y in pts]


def prism(c, x, y, w, h, depth, palette, *, texture=None, seed=0):
    """Draw a block with a front face and a shallow top/side projection."""
    dx, dy = depth*.65, -depth*.46
    a,b,d,e = (x,y),(x+w,y),(x+w,y+h),(x,y+h)
    top = [a,(x+dx,y+dy),(x+w+dx,y+dy),b]
    side = [b,(x+w+dx,y+dy),(x+w+dx,y+h+dy),d]
    front = [a,b,d,e]
    paint(c, side, (palette[0],palette[0],palette[1],palette[2]), seed+2)
    mask = paint(c,front,palette,seed)
    paint(c,top,(palette[1],palette[2],palette[3],palette[3]),seed+1)
    if texture:
        layer=Canvas(c.size,super_scale=c.s)
        texture(layer,x,y,w,h,palette,seed)
        clipped(c,layer,mask)
    c.line([a,top[1],top[2]],palette[3],.8)


def bean_texture(c,x,y,w,h,pal,seed):
    rng=Random(seed)
    for _ in range(max(3,int(w*h/20))):
        px=x+rng.uniform(1,w-1); py=y+rng.uniform(1,h-1)
        c.oval((px,py),rng.uniform(1.1,2.7),rng.uniform(.8,1.6),pal[3],pal[0],.45,angle=rng.uniform(-1,1))


def pore_texture(c,x,y,w,h,pal,seed):
    rng=Random(seed)
    for _ in range(max(3,int(w*h/43))):
        px=x+rng.uniform(1,w-1); py=y+rng.uniform(1,h-1)
        c.oval((px,py),rng.uniform(.45,1.25),rng.uniform(.4,.8),pal[0],None)


def fat_layers(c,x,y,w,h,pal,seed):
    for f in (.15,.51,.83):
        pts=curve([(x-1,y+h*f),(x+w*.22,y+h*f-1.4),(x+w*.55,y+h*f+1.1),(x+w*.8,y+h*f-1),(x+w+1,y+h*f+.5)])
        c.line(pts,FAT[0],h*.15+1)
        c.line(pts,FAT[2],h*.15)
        c.line(shift(pts,0,-h*.05),FAT[3],.7)


def egg_layers(c,x,y,w,h,pal,seed):
    for f in (.25,.49,.74):
        c.line(curve([(x,y+h*f),(x+w*.34,y+h*f+1),(x+w*.7,y+h*f-.8),(x+w,y+h*f)]),EGG[0],.85)


def block(c,kind='tofu',form='block'):
    pal,tex = {'tofu':(TOFU,pore_texture),'fried_tofu':(FRIED,pore_texture),
               'tempeh':(TEMPEH,bean_texture),'pork_belly':(PORK,fat_layers),
               'tamagoyaki':(EGG,egg_layers),'luncheon_meat':(PORK,pore_texture),
               'seitan':(COOKED,pore_texture)}[kind]
    if form=='block':
        prism(c,24,40,57,25,16,pal,texture=tex,seed=11)
    elif form=='slice':
        prism(c,33,46,40,15,18,pal,texture=tex,seed=11)
    elif form=='cube':
        prism(c,44,46,18,18,12,pal,texture=tex,seed=11)
    else:
        for i,(x,y,w,h) in enumerate(((43,35,14,13),(65,40,15,14),(25,45,15,15),(48,52,18,17),(75,59,13,12),(34,68,14,14))):
            prism(c,x,y,w,h,8,pal,texture=tex,seed=11+i)


def salmon_lines(c,pts,mask,pal,seed=0):
    """Chevron muscle bands, clipped to the cut surface."""
    layer=Canvas(c.size,super_scale=c.s)
    x0,x1=min(x for x,y in pts),max(x for x,y in pts)
    y0,y1=min(y for x,y in pts),max(y for x,y in pts)
    for i in range(9):
        x=x0-10+i*(x1-x0+10)/7
        y=(y0+y1)*.5
        p=curve([(x-9,y0-4),(x+3,y-7),(x+9,y),(x+2,y+9),(x-7,y1+4)])
        layer.line(p,'#d87e5b',2.4)
        layer.line(p,'#ffe1b9',1.35)
    clipped(c,layer,mask)


def muscle(c,pts,mask,pal,seed=0,kind='beef'):
    if kind=='salmon':
        salmon_lines(c,pts,mask,pal,seed); return
    r=Random(seed); layer=Canvas(c.size,super_scale=c.s)
    x0,x1=min(x for x,y in pts),max(x for x,y in pts)
    y0,y1=min(y for x,y in pts),max(y for x,y in pts)
    for i in range(10):
        x=r.uniform(x0,x1); y=r.uniform(y0,y1)
        if kind=='cooked':
            p=[(x-6,y+6),(x+6,y-6)]
            layer.line(p,pal[0],1.8); continue
        p=curve([(x-6,y+3),(x-2,y-1),(x+3,y+1),(x+7,y-4)])
        layer.line(p,pal[3],.65 if kind!='beef' else 1.0)
    clipped(c,layer,mask)


def cut_piece(c,pts,pal,kind,depth=5,seed=0,skin=None):
    side=shift(pts,0,depth)
    paint(c,side,skin or (pal[0],pal[0],pal[1],pal[2]),seed+1)
    mask=paint(c,pts,pal,seed)
    muscle(c,pts,mask,pal,seed,kind)
    return mask


def fish(c,kind='salmon'):
    pal=SKIN if kind=='salmon' else ('#3d5064','#58738c','#8aa6ba','#c5d4cf')
    tail=curve([(78,46),(97,24),(91,48),(97,70),(78,53)] if kind=='tuna' else [(78,46),(94,30),(91,48),(94,64),(78,53)],closed=True)
    paint(c,tail,pal,4)
    for y in (38,44,51,57):
        c.line([(81,50),(91,y)],pal[0],.75)
    paint(c,curve([(43,37),(50,20),(62,37)],closed=True),pal,6)
    paint(c,curve([(55,64),(65,76),(70,58)],closed=True),pal,6)
    if kind=='tuna':
        for x,y in ((66,40),(72,42),(77,45),(66,59),(73,56),(78,54)):
            sign=-1 if y<49 else 1
            c.poly([(x-3,y),(x+1,y+sign*6),(x+3,y)],EGG[2],pal[0],.7)
    pts=curve([(12,49),(25,38),(40,32),(58,35),(74,44),(85,49),(74,54),(58,63),(40,66),(24,60),(12,54)] if kind=='tuna' else [(13,49),(23,39),(38,33),(55,34),(72,40),(84,48),(76,56),(60,64),(41,66),(22,61),(13,54)],closed=True)
    mask=paint(c,pts,pal,7)
    d=Canvas(c.size,super_scale=c.s)
    d.poly(curve([(15,54),(36,51),(59,54),(82,49),(75,63),(41,70),(12,60)],closed=True),pal[3],None)
    for x in range(35,77,6):
        for y in (40,46,52,58):
            d.line(curve([(x-2,y-2),(x+1,y),(x-2,y+2)]),pal[1],.55)
    if kind=='salmon':
        rng=Random(8)
        for _ in range(18):
            x=rng.uniform(31,76); y=rng.uniform(34,49)
            d.disk((x,y),.7,pal[0],None)
    clipped(c,d,mask)
    c.line(curve([(27,39),(31,49),(27,59)]),pal[0],1.05)
    paint(c,curve([(35,49),(46,56),(38,62)],closed=True),pal,7)
    c.disk((21,46),2.6,'#e4dfbb',pal[0],.7)
    c.disk((21,46),1.25,'#32333c',None)
    c.line([(13,53),(20,54)],pal[0],.85)


def fillet(c,kind='salmon',form='fillet'):
    pal=SALMON if kind=='salmon' else TUNA
    if form=='fillet':
        pts=curve([(16,49),(30,33),(57,29),(85,36),(94,45),(84,58),(58,67),(32,65),(19,58)],closed=True)
        cut_piece(c,pts,pal,kind,7,13,skin=SKIN if kind=='salmon' else None)
    elif form=='sashimi':
        pts=curve([(25,58),(39,37),(75,35),(87,45),(72,65),(38,69)],closed=True)
        cut_piece(c,pts,pal,kind,5,14)
    elif form=='slices':
        for i,(x,y) in enumerate(((37,34),(43,44),(49,54),(55,64))):
            p=curve([(x-19,y+7),(x-8,y-8),(x+22,y-10),(x+32,y-1),(x+19,y+11),(x-12,y+14)],closed=True)
            cut_piece(c,p,pal,kind,3,15+i)
    else:
        for i,(x,y) in enumerate(((43,36),(64,40),(28,49),(50,54),(72,59),(41,70))):
            prism(c,x,y,13,12,9,pal,texture=pore_texture,seed=14+i)


def steak(c,kind='beef',form='whole',cooked=False):
    pal=(COOKED if kind=='beef' else GRILLED_CHICKEN) if cooked else (BEEF if kind=='beef' else CHICKEN)
    texture='cooked' if cooked else kind
    if form=='whole':
        if kind=='beef':
            p=curve([(22,43),(30,33),(47,31),(55,38),(73,35),(87,43),(88,58),(75,69),(56,73),(32,67),(22,57)],closed=True)
        else:
            p=curve([(22,54),(29,38),(52,30),(73,36),(85,49),(84,59),(73,62),(60,57),(47,66),(29,69)],closed=True)
        mask=cut_piece(c,p,pal,texture,6,32)
        if kind=='beef' and not cooked:
            c.line(curve([(26,42),(34,34),(46,34),(55,41),(70,39),(81,43)]),FAT[2],3)
    elif form=='strips':
        for i,(x,y) in enumerate(((33,39),(44,49),(55,59))):
            p=curve([(x-12,y+4),(x+19,y-10),(x+28,y-8),(x+27,y-1),(x-8,y+11)],closed=True)
            cut_piece(c,p,pal,texture,3,33+i)
    else:
        for i,(x,y) in enumerate(((41,35),(62,39),(26,49),(50,54),(74,57),(36,68))):
            p=curve([(x-7,y-5),(x+3,y-9),(x+11,y-4),(x+9,y+6),(x-5,y+7)],closed=True)
            cut_piece(c,p,pal,texture,5,34+i)


def roll_end(c,x,y,rx,ry,kind='narutomaki'):
    if kind=='narutomaki':
        pts=ell(x,y,rx,ry,lobes=12,wobble=.075)
        paint(c,pts,CREAM,17)
        points=[]
        for i in range(81):
            t=i/80; a=t*2*pi*1.6+.4
            points.append((x+rx*.75*t*cos(a),y+ry*.75*t*sin(a)))
        c.line(points,'#c75a7d',2.7)
        c.line(points,'#f58ca9',1.65)
    elif kind=='chashu':
        oval(c,x,y,rx,ry,COOKED,19)
        oval(c,x,y,rx*.85,ry*.84,PORK,20,edge=COOKED[0])
        points=[]
        for i in range(90):
            t=i/89; a=t*2*pi*1.7+.5
            points.append((x+rx*.77*t*cos(a),y+ry*.77*t*sin(a)))
        c.line(points,FAT[0],3.8); c.line(points,FAT[2],2.8)
    else:
        pal=SAUSAGE if kind=='sausage' else (CREAM if kind=='fish_cake' else PORK)
        oval(c,x,y,rx,ry,pal,18)
        if kind=='sausage':
            rng=Random(32)
            for _ in range(22):
                a=rng.uniform(0,2*pi); r=rng.random()**.5*.8
                c.disk((x+rx*r*cos(a),y+ry*r*sin(a)),rng.uniform(.5,1.2),FAT[2],None)


def roll(c,kind='narutomaki',form='log'):
    pal={'narutomaki':CREAM,'chashu':COOKED,'sausage':SAUSAGE,'fish_cake':CREAM}[kind]
    if form=='log':
        pts=curve([(20,43),(74,30),(87,32),(94,45),(93,57),(82,64),(27,76),(18,67),(15,54)],closed=True)
        paint(c,pts,pal,20)
        for j in range(4):
            if kind=='narutomaki':
                c.line([(24,43+j*7),(81,31+j*7)],pal[0],.9)
            elif kind=='chashu':
                c.line(curve([(38+j*12,39-j*2),(43+j*12,54-j*2),(40+j*12,70-j*2)]),pal[0],1.2)
            else:
                c.line([(29,44+j*5),(75,33+j*5)],pal[3],.6)
        roll_end(c,24,59,13,17,kind)
        if kind=='sausage':
            c.poly([(92,44),(99,40),(99,50),(93,51)],pal[1],INK,.8)
    elif form=='slice':
        r=19; oval(c,55,57,r,13,pal,18)
        roll_end(c,55,52,r,13,kind)
    else:
        for x,y in ((44,36),(64,45),(44,56),(65,67)):
            oval(c,x,y+4,15,10,pal,18)
            roll_end(c,x,y,15,10,kind)


def shrimp(c,peeled=False,cooked=False):
    pal=SHRIMP if cooked else ('#8c7771','#b7aaa2','#ddd2c2','#fff0df')
    tail=curve([(73,57),(86,48),(87,38),(94,49),(90,57),(99,63),(87,70),(77,65)],closed=True)
    paint(c,tail,SHRIMP,8)
    # Taper the continuous body along the same centerline for all three forms.
    centers=[(34,28),(28,38),(30,51),(40,63),(54,68),(67,65),(78,58)]
    radii=[10,13,12,10.5,8.5,6.8,4.7]
    left=[]; right=[]; tangents=[]
    for i,((x,y),r) in enumerate(zip(centers,radii)):
        a=centers[max(0,i-1)]; b=centers[min(len(centers)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; mag=hypot(dx,dy)
        tx,ty=dx/mag,dy/mag
        tangents.append((tx,ty))
        left.append((x-ty*r,y+tx*r)); right.append((x+ty*r,y-tx*r))
    contour=curve(left+right[::-1],closed=True)
    mask=paint(c,contour,pal,9,edge='#8b514b')
    d=Canvas(c.size,super_scale=c.s)
    for i in range(1,len(centers)-1):
        x,y=centers[i]; tx,ty=tangents[i]
        pts=curve([left[i],(x-tx*4,y-ty*4),right[i]])
        d.line(pts,pal[0],1.3)
        d.line(shift(pts,tx*1.3,ty*1.3),pal[3],.8)
    d.line(curve([(31,28),(20,39),(22,53),(39,69),(54,74),(70,68)]),pal[3],1.1)
    clipped(c,d,mask)
    if not peeled:
        p=curve([(38,23),(27,18),(17,23),(10,35),(25,33),(30,44),(44,40),(48,29)],closed=True)
        paint(c,p,pal,18,edge='#8b514b')
        c.disk((24,26),2.1,'#51383b',None)
        for j in (-1,1):
            c.line(curve([(20,26),(10,20+j*4),(7,11+j*5),(17,9+j*5)]),'#a85b4b',.8)
        for x,y in ((38,44),(41,53),(51,61)):
            c.line(curve([(x,y),(x+8,y-2),(x+12,y+4)]),'#ad7366',.85)


def squid(c,form='whole'):
    if form=='ring' or form=='rings':
        positions=[(55,53,19,12)] if form=='ring' else [(43,38,15,10),(68,45,16,11),(33,59,15,10),(60,67,17,11)]
        for x,y,rx,ry in positions:
            # Compose a hollow ring independently so it cannot erase a rear ring.
            d=Canvas(c.size,super_scale=c.s)
            oval(d,x,y+4,rx,ry,SQUID,11)
            oval(d,x,y,rx,ry,CREAM,12,edge=SQUID[0])
            from PIL import ImageDraw
            r1,r2=rx*.6,ry*.58
            d.oval((x,y),r1,r2,SQUID[0],None)
            ImageDraw.Draw(d.image).ellipse(((x-r1+1)*d.s,(y-r2+1)*d.s,(x+r1-1)*d.s,(y+r2-1)*d.s),fill=(0,0,0,0))
            c.image.alpha_composite(d.image)
        return
    if form=='tube':
        pts=curve([(23,37),(71,29),(82,37),(86,49),(82,64),(25,72),(17,60),(17,46)],closed=True)
        paint(c,pts,SQUID,21)
        oval(c,24,54,12,18,CREAM,22,edge=SQUID[0])
        c.oval((24,54),7,12,'#87717e',SQUID[1],.8)
        return
    for i in range(7):
        x=38+i*6
        p=curve([(x,58),(x+(-1)**i*4,70),(x+(-1)**i*9,82),(x+(-1)**i*5,91)])
        c.line(p,'#875c78',4); c.line(p,SQUID[2],2.4)
    oval(c,55,59,18,15,SQUID,24)
    for x in (47,63):
        c.disk((x,62),3.8,'#f6e5cf','#71505f',.8); c.disk((x,62),1.7,'#4a3a44',None)
    pts=curve([(55,9),(77,29),(75,47),(68,55),(42,55),(35,47),(34,29)],closed=True)
    paint(c,curve([(55,12),(25,33),(31,49),(45,41)],closed=True),SQUID,22)
    paint(c,curve([(55,12),(85,33),(79,49),(65,41)],closed=True),SQUID,23)
    paint(c,pts,SQUID,25)
    c.line(curve([(49,20),(43,36),(45,46)]),SQUID[3],1.15)


def octopus(c,form='tentacle'):
    if form=='slice':
        oval(c,55,57,21,15,OCTOPUS,11)
        oval(c,55,52,19,13,CREAM,12,edge=OCTOPUS[0])
        for a in range(0,360,45):
            t=a*pi/180; x=55+15*cos(t); y=52+10*sin(t)
            c.oval((x,y),2.6,1.8,OCTOPUS[1],OCTOPUS[0],.6)
        return
    pts=curve([(24,39),(24,60),(40,73),(61,71),(78,58),(81,43),(70,33),(58,36),(55,46),(61,49),(64,42),(72,43),(72,53),(60,60),(43,59),(36,50),(38,38)],closed=True)
    paint(c,pts,OCTOPUS,31)
    for x,y,r in ((29,47,3.5),(31,56,3.3),(37,64,3.2),(48,66,3),(59,65,2.7),(70,59,2.5),(77,50,2.2),(75,42,1.8),(68,37,1.5)):
        c.oval((x,y),r,r*.7,CREAM[2],OCTOPUS[0],.65)
        c.oval((x,y),r*.45,r*.32,OCTOPUS[1],None)
    c.oval((31,38),7,4,CREAM[2],OCTOPUS[0],1)


def scallop(c,cooked=False):
    pal=FRIED if cooked else CREAM
    oval(c,55,58,25,15,pal,24,lobes=6,wobble=.035)
    oval(c,55,47,25,15,pal,25,lobes=6,wobble=.035)
    if cooked:
        for x in (43,51,59,67): c.line([(x-4,51),(x+5,42)],COOKED[1],1.9)
    else:
        for x in (37,46,55,64,73): c.line([(x,61),(x,65)],pal[0],.7)


def crab(c,stick=False):
    if stick:
        p=curve([(19,52),(75,33),(87,37),(92,45),(87,52),(28,72),(20,68)],closed=True)
        paint(c,p,CREAM,26)
        paint(c,curve([(19,52),(75,33),(87,37),(91,43),(27,65)],closed=True),SHRIMP,27)
        for y in (0,3,6): c.line([(24,55+y),(81,36+y)],SHRIMP[3],.8)
        oval(c,24,62,6,10,CREAM,28,angle=-.3,edge=SHRIMP[0])
    else:
        for a,b,r in (((19,66),(43,53),5),((43,53),(63,57),5),((63,57),(81,38),4)):
            c.tube(a,b,r,SHRIMP[1],SHRIMP[3],SHRIMP[0],INK)
        paint(c,curve([(76,40),(78,22),(89,17),(94,30),(88,36),(86,29),(83,35),(92,42),(83,47)],closed=True),SHRIMP,29)
        for x,y in ((43,53),(63,57),(81,38)): c.disk((x,y),3.5,SHRIMP[0],INK,.7)


def rice(c,x=55,y=56,rx=29,ry=13):
    pts=curve([(x-rx,y),(x-rx*.8,y-ry),(x,y-ry*1.2),(x+rx*.8,y-ry),(x+rx,y),(x+rx*.82,y+ry*.75),(x,y+ry),(x-rx*.82,y+ry*.75)],closed=True)
    mask=paint(c,pts,RICE,34,edge='#91856d')
    rng=Random(12); d=Canvas(c.size,super_scale=c.s)
    for _ in range(int(rx*ry/5)):
        px=x+rng.uniform(-rx,rx); py=y+rng.uniform(-ry,ry)
        d.oval((px,py),rng.uniform(1.3,2.6),.85,RICE[3],RICE[0],.35,angle=rng.uniform(-1,1))
    clipped(c,d,mask)


def nigiri(c,kind='salmon'):
    rice(c,55,60,31,13)
    if kind=='shrimp':
        pts=curve([(24,49),(36,36),(62,34),(79,40),(88,49),(78,54),(48,54),(24,60)],closed=True)
        paint(c,pts,SHRIMP,26)
        for x in (38,49,60,71):
            c.line(curve([(x,37),(x+4,44),(x+1,54)]),CREAM[2],2.6)
        c.poly([(82,43),(94,35),(92,46),(98,52),(83,52)],SHRIMP[1],INK,.8)
    elif kind=='tamagoyaki':
        prism(c,24,39,55,15,10,EGG,texture=egg_layers,seed=34)
        paint(c,[(49,34),(59,34),(60,55),(60,73),(49,72),(49,53)],NORI,35,edge=NORI[0])
    else:
        pts=curve([(19,49),(32,35),(64,30),(86,36),(91,46),(86,59),(72,57),(41,56),(26,65)],closed=True)
        cut_piece(c,pts,SALMON if kind=='salmon' else TUNA,kind,2,37)


def maki(c,kind='salmon',form='piece'):
    def piece(x,y,rx,ry,h):
        # Side silhouette, round rice face, then filling.
        p=curve([(x-rx,y),(x-rx,y+h),(x-rx*.7,y+h+ry*.65),(x,y+h+ry),(x+rx*.7,y+h+ry*.65),(x+rx,y+h),(x+rx,y)],closed=True)
        paint(c,p,NORI,38,edge=NORI[0])
        oval(c,x,y,rx,ry,NORI,39,edge=NORI[0])
        rice(c,x,y,rx*.8,ry*.77)
        if kind=='salmon':
            oval(c,x,y,rx*.38,ry*.43,SALMON,40,edge=SALMON[0])
        elif kind=='tuna':
            oval(c,x,y,rx*.38,ry*.43,TUNA,40,edge=TUNA[0])
        elif kind=='cucumber':
            c.box((x,y),rx*.31,ry*.35,'#98c774',GREEN_INK,.8,r=1)
            c.line([(x-rx*.2,y),(x+rx*.2,y)],'#e1e5af',.7)
        else:
            oval(c,x-4,y-2,5,3,SALMON,40)
            oval(c,x+5,y-2,4,3,LEAF,41,edge=GREEN_INK)
            oval(c,x,y+4,5,3,EGG,42)
    if form=='piece': piece(55,46,23,15,19)
    elif form=='log':
        # A long roll with one cut end facing the viewer.
        paint(c,curve([(23,42),(76,26),(90,33),(94,45),(91,58),(35,76),(21,69)],closed=True),NORI,38,edge=NORI[0])
        c.line([(31,43),(79,29)],NORI[3],1.1)
        piece(28,56,17,13,5)
    else:
        for x,y in ((42,33),(70,41),(38,59),(67,67)):
            piece(x,y,15,10,9)


def nori(c):
    pts=[(22,42),(79,29),(91,65),(35,79)]
    mask=paint(c,pts,NORI,45,edge=NORI[0])
    d=Canvas(c.size,super_scale=c.s); rng=Random(46)
    for _ in range(180):
        x,y=rng.uniform(22,91),rng.uniform(29,79)
        d.line([(x,y),(x+rng.uniform(1,4),y-.7)],NORI[rng.choice([0,2,3])],.45)
    clipped(c,d,mask)


def skewer(c,cooked=False):
    c.line([(12,78),(97,27)],WOOD[0],3.3); c.line([(12,77),(97,26)],WOOD[3],1.6)
    for i,(x,y,pal) in enumerate(((27,68,COOKED if cooked else CHICKEN),(42,59,LEAF),(55,51,COOKED if cooked else BEEF),(69,43,ONION),(82,35,COOKED if cooked else CHICKEN))):
        p=curve([(x-9,y-5),(x+2,y-10),(x+9,y-6),(x+9,y+4),(x-3,y+10),(x-9,y+5)],closed=True)
        cut_piece(c,p,pal,'cooked' if cooked and pal==COOKED else 'chicken',3,50+i)


def board(c):
    prism(c,15,43,75,12,18,WOOD,seed=52)
    for x,y,length in ((21,41,24),(32,38,26),(49,36,21),(65,40,17)):
        c.line([(x,y),(x+length,y)],WOOD[0],.65)
    c.oval((88,39),3,1.7,'#6f4731',WOOD[3],.6)


def tool(c,cleaver=False):
    # Blade face and handle are separate; no hand or cook is baked in.
    if cleaver:
        paint(c,[(22,27),(65,34),(64,61),(19,59)],STEEL,53,edge=STEEL[0])
        c.line([(19,59),(64,61)],STEEL[3],1.6)
        c.disk((28,34),2.5,STEEL[0],None)
        c.tube((65,43),(94,47),5,WOOD[1],WOOD[3],WOOD[0],INK)
        for x in (75,86): c.disk((x,45+(x-75)*.1),1.6,STEEL[2],STEEL[0],.55)
    else:
        paint(c,[(18,45),(39,33),(52,52),(30,66)],STEEL,54,edge=STEEL[0])
        c.line([(18,45),(30,66)],STEEL[3],1.3)
        for i in range(3): c.line([(30+i*4,44-i*2),(36+i*4,53-i*2)],STEEL[0],1.2)
        c.tube((47,44),(71,30),2.2,STEEL[2],STEEL[3],STEEL[0],STEEL[0])
        c.tube((68,31),(94,16),4.5,WOOD[1],WOOD[3],WOOD[0],INK)


def griddle(c):
    # Standalone teppan. Draw the supports behind the plate.
    for x,y in ((23,58),(85,58),(32,76),(79,76)):
        c.box((x,y+6),4,10,STEEL[0],INK,.9,r=1)
    prism(c,13,48,81,23,10,STEEL,seed=60)
    pts=[(13,48),(22,24),(91,24),(100,48)]
    paint(c,pts,STEEL,61,edge=STEEL[0])
    paint(c,[(19,45),(25,28),(88,28),(95,45)],('#444c51','#626b6b','#7c8580','#a2aaa0'),62,edge=STEEL[0])
    c.line([(19,45),(95,45)],STEEL[3],1.3)
    for x in (25,43,61,79):
        c.disk((x,59),3.6,'#343b41',STEEL[2],.8); c.line([(x,59),(x+1.4,56.5)],STEEL[3],.8)
    c.disk((87,63),1.8,'#e99a47',INK,.6)


def onion_volcano(c):
    # Stack hollow rings; the interior remains visually dark and open.
    for i,(x,y,rx,ry) in enumerate(((55,69,27,11),(55,58,23,10),(55,47,18,8),(55,38,13,6),(55,30,8,4))):
        oval(c,x,y+4,rx,ry,ONION,60+i)
        oval(c,x,y,rx,ry,CREAM,65+i,edge=ONION[0])
        c.oval((x,y),rx*.57,ry*.57,'#8d653e',ONION[2],.8)


def eel(c,nigiri_=False):
    if nigiri_: rice(c,55,60,30,13)
    p=curve([(18,49),(28,36),(59,31),(83,33),(94,43),(86,54),(65,55),(43,64),(24,65)],closed=True)
    cut_piece(c,p,COOKED,'cooked',4,73)
    mask=paint(c,p,('#583326','#92502f','#ba7746','#e4a369'),74)
    d=Canvas(c.size,super_scale=c.s)
    for x in (29,40,51,62,73,84):
        d.line(curve([(x-3,33),(x+3,45),(x,59)]),COOKED[0],2.1)
        d.line(curve([(x-1,34),(x+4,45),(x+1,57)]),COOKED[3],.65)
    clipped(c,d,mask)
    if nigiri_:
        paint(c,[(49,32),(59,31),(62,53),(62,73),(51,74),(49,57)],NORI,75,edge=NORI[0])


def tempura(c):
    tail=curve([(76,41),(90,28),(94,39),(90,44),(100,49),(88,57),(77,53)],closed=True)
    paint(c,tail,SHRIMP,78)
    p=curve([(17,56),(20,49),(30,48),(37,42),(48,44),(56,38),(62,41),(70,36),
             (79,38),(85,46),(78,54),(75,60),(65,59),(58,66),(48,65),(38,73),
             (31,71),(22,76),(16,69),(12,64)],closed=True)
    mask=paint(c,p,FRIED,79)
    d=Canvas(c.size,super_scale=c.s); rng=Random(80)
    for i in range(112):
        x,y=rng.uniform(14,84),rng.uniform(39,75)
        r=rng.uniform(1.0,3.1)
        d.poly([(x-r,y),(x,y-r*.7),(x+r,y-.6),(x+r*.3,y+r)],FRIED[2 if i%3 else 3],FRIED[0],.45)
    clipped(c,d,mask)


def ikura(c):
    x,y,rx,ry=55,49,27,16
    paint(c,curve([(x-rx,y),(x-rx,y+17),(x,y+17+ry),(x+rx,y+17),(x+rx,y)],closed=True),NORI,81,edge=NORI[0])
    oval(c,x,y,rx,ry,NORI,82,edge=NORI[0])
    oval(c,x,y,rx*.88,ry*.8,RICE,83,edge=NORI[0])
    rng=Random(84)
    balls=[]
    for j in range(6):
        for i in range(7):
            px=x-18+i*6+(j%2)*2.5; py=y-10+j*4
            if ((px-x)/22)**2+((py-y)/12)**2<.9:
                balls.append((px+rng.uniform(-.8,.8),py+rng.uniform(-.6,.6)))
    for px,py in balls:
        c.disk((px,py),3.5,'#eb8342','#a64c37',.75)
        c.disk((px-.9,py-1),.9,'#ffd5a2',None)


def onigiri(c):
    p=curve([(55,20),(63,23),(83,55),(86,69),(77,78),(32,78),(24,69),(28,54),(48,23)],closed=True)
    mask=paint(c,p,RICE,86,edge='#91856d')
    d=Canvas(c.size,super_scale=c.s); rng=Random(85)
    for _ in range(180):
        x,y=rng.uniform(25,85),rng.uniform(21,78)
        d.oval((x,y),rng.uniform(1.1,2.1),.8,RICE[3],RICE[0],.4,angle=rng.uniform(-1,1))
    clipped(c,d,mask)
    paint(c,[(44,53),(66,53),(67,79),(43,79)],NORI,87,edge=NORI[0])


def grilled_salmon(c):
    p=curve([(16,49),(30,33),(57,29),(85,36),(94,45),(84,58),(58,67),(32,65),(19,58)],closed=True)
    cut_piece(c,p,('#9c5636','#c0784d','#e6a371','#f6c799'),'cooked',7,88,skin=SKIN)
    d=Canvas(c.size,super_scale=c.s)
    for x in (34,48,62,76): d.line([(x-8,58),(x+10,34)],COOKED[0],2)
    from ._scenery_surface_art import contour_mask
    clipped(c,d,contour_mask(c,p))


def fried_rice(c):
    p=curve([(22,63),(30,50),(42,42),(56,38),(73,44),(86,56),(89,66),(75,72),(38,73)],closed=True)
    mask=paint(c,p,('#997345','#c39a62','#e1be86','#f3d9a4'),90)
    d=Canvas(c.size,super_scale=c.s); rng=Random(91)
    for i in range(340):
        x,y=rng.uniform(22,89),rng.uniform(38,73)
        d.oval((x,y),rng.uniform(1.3,2.9),.9,'#f5deb2','#b18a59',.42,angle=rng.uniform(-1,1))
        if i%23==0:
            d.box((x,y),2,1.8,('#d9723a','#73984e','#f1ca69')[i%3],INK,.45,r=.7)
    clipped(c,d,mask)


def condiment(c,kind='wasabi'):
    if kind=='soy':
        oval(c,55,58,30,14,('#6e858a','#9fb9b6','#d5ded1','#f2f1db'),92,edge=STEEL[0])
        oval(c,55,51,31,13,('#8ba1a3','#b5c7be','#e0e6d2','#fdf2dc'),93,edge=STEEL[0])
        oval(c,55,51,23,8,('#382825','#5b392d','#7b5038','#a57550'),94,edge=STEEL[0])
    elif kind=='wasabi':
        p=curve([(34,66),(30,59),(40,53),(40,48),(49,45),(47,38),(55,36),(63,43),(70,46),(69,53),(78,59),(75,66),(57,69)],closed=True)
        paint(c,p,('#577643','#8aa85c','#afc77a','#dae4a1'),95,edge=GREEN_INK)
        for x,y in ((45,51),(49,58),(58,42),(59,54),(65,61),(38,60)):
            c.line([(x-2,y),(x,y-1),(x+2,y)],LEAF[3],.7)
    else:
        for i,(x,y) in enumerate(((40,44),(58,39),(70,48),(34,57),(54,59),(73,62))):
            p=curve([(x-13,y),(x-7,y-8),(x+9,y-6),(x+15,y+1),(x+8,y+8),(x-8,y+6)],closed=True)
            paint(c,p,('#b46d67','#db9b99','#f2c3b4','#ffe3ce'),96+i)
            c.line(curve([(x-8,y),(x,y-3),(x+8,y)]),'#fce1ca',.9)


# Each target has a stable frame and ground anchor. Use the same prefix as
# the earlier ingredient set, and a separate prefix for kitchen equipment.
_SPECS = {
    'tofu_block': (block, {'kind':'tofu'}),
    'tofu_slice': (block, {'kind':'tofu','form':'slice'}),
    'tofu_cube': (block, {'kind':'tofu','form':'cube'}),
    'tofu_diced': (block, {'kind':'tofu','form':'diced'}),
    'fried_tofu_cube': (block, {'kind':'fried_tofu','form':'cube'}),
    'fried_tofu_diced': (block, {'kind':'fried_tofu','form':'diced'}),
    'tempeh_block': (block, {'kind':'tempeh'}),
    'tempeh_slice': (block, {'kind':'tempeh','form':'slice'}),
    'seitan_chunk': (block, {'kind':'seitan','form':'cube'}),
    'pork_belly_slab': (block, {'kind':'pork_belly'}),
    'pork_belly_slice': (block, {'kind':'pork_belly','form':'slice'}),
    'pork_belly_diced': (block, {'kind':'pork_belly','form':'diced'}),
    'luncheon_meat': (block, {'kind':'luncheon_meat'}),
    'luncheon_meat_diced': (block, {'kind':'luncheon_meat','form':'diced'}),
    'beef_steak': (steak, {}),
    'beef_strips': (steak, {'form':'strips'}),
    'beef_diced': (steak, {'form':'diced'}),
    'grilled_steak': (steak, {'cooked':True}),
    'grilled_beef_diced': (steak, {'form':'diced','cooked':True}),
    'chicken_breast': (steak, {'kind':'chicken'}),
    'chicken_strips': (steak, {'kind':'chicken','form':'strips'}),
    'chicken_diced': (steak, {'kind':'chicken','form':'diced'}),
    'grilled_chicken_diced': (steak, {'kind':'chicken','form':'diced','cooked':True}),
    'sausage': (roll, {'kind':'sausage'}),
    'sausage_slice': (roll, {'kind':'sausage','form':'slice'}),
    'sausage_slices': (roll, {'kind':'sausage','form':'slices'}),
    'chashu_roll': (roll, {'kind':'chashu'}),
    'chashu_slice': (roll, {'kind':'chashu','form':'slice'}),
    'chashu_slices': (roll, {'kind':'chashu','form':'slices'}),
    'narutomaki_log': (roll, {}),
    'narutomaki_slice': (roll, {'form':'slice'}),
    'narutomaki_slices': (roll, {'form':'slices'}),
    'fish_cake_log': (roll, {'kind':'fish_cake'}),
    'fish_cake_slice': (roll, {'kind':'fish_cake','form':'slice'}),
    'salmon_whole': (fish, {}),
    'salmon_fillet': (fillet, {}),
    'salmon_sashimi': (fillet, {'form':'sashimi'}),
    'salmon_sashimi_slices': (fillet, {'form':'slices'}),
    'salmon_diced': (fillet, {'form':'diced'}),
    'tuna_whole': (fish, {'kind':'tuna'}),
    'tuna_fillet': (fillet, {'kind':'tuna'}),
    'tuna_sashimi': (fillet, {'kind':'tuna','form':'sashimi'}),
    'tuna_sashimi_slices': (fillet, {'kind':'tuna','form':'slices'}),
    'tuna_diced': (fillet, {'kind':'tuna','form':'diced'}),
    'shrimp_whole': (shrimp, {}),
    'shrimp_peeled': (shrimp, {'peeled':True}),
    'shrimp_cooked': (shrimp, {'peeled':True,'cooked':True}),
    'squid_whole': (squid, {}),
    'squid_tube': (squid, {'form':'tube'}),
    'squid_ring': (squid, {'form':'ring'}),
    'squid_rings': (squid, {'form':'rings'}),
    'octopus_tentacle': (octopus, {}),
    'octopus_slice': (octopus, {'form':'slice'}),
    'scallop': (scallop, {}),
    'grilled_scallop': (scallop, {'cooked':True}),
    'crab_claw': (crab, {}),
    'crab_stick': (crab, {'stick':True}),
    'tamagoyaki_block': (block, {'kind':'tamagoyaki'}),
    'tamagoyaki_slice': (block, {'kind':'tamagoyaki','form':'slice'}),
    'sushi_rice': (rice, {}),
    'nori_sheet': (nori, {}),
    'salmon_nigiri': (nigiri, {}),
    'tuna_nigiri': (nigiri, {'kind':'tuna'}),
    'shrimp_nigiri': (nigiri, {'kind':'shrimp'}),
    'tamagoyaki_nigiri': (nigiri, {'kind':'tamagoyaki'}),
    'salmon_maki_log': (maki, {'form':'log'}),
    'salmon_maki': (maki, {}),
    'salmon_maki_slices': (maki, {'form':'slices'}),
    'tuna_maki': (maki, {'kind':'tuna'}),
    'cucumber_maki': (maki, {'kind':'cucumber'}),
    'futomaki': (maki, {'kind':'mixed'}),
    'raw_skewer': (skewer, {}),
    'grilled_skewer': (skewer, {'cooked':True}),
    'onion_volcano': (onion_volcano, {}),
    'grilled_salmon': (grilled_salmon, {}),
    'grilled_eel_fillet': (eel, {}),
    'eel_nigiri': (eel, {'nigiri_':True}),
    'shrimp_tempura': (tempura, {}),
    'ikura_gunkan': (ikura, {}),
    'onigiri': (onigiri, {}),
    'fried_rice': (fried_rice, {}),
    'wasabi': (condiment, {}),
    'pickled_ginger': (condiment, {'kind':'ginger'}),
    'soy_sauce_dish': (condiment, {'kind':'soy'}),
}
_KITCHEN = {'cutting_board': (board, {}), 'cleaver': (tool, {'cleaver':True}),
            'teppan_spatula': (tool, {}), 'teppan_griddle': (griddle,{})}

# Compact, explicitly authored frame sizes, rounded to multiples of four.
# Values are separate from the drawing routines to keep the contract stable.
_FRAME_SIZES = {
    'tofu_block': (80, 48),
    'tofu_slice': (64, 40),
    'tofu_cube': (40, 40),
    'tofu_diced': (80, 64),
    'fried_tofu_cube': (40, 40),
    'fried_tofu_diced': (80, 64),
    'tempeh_block': (80, 48),
    'tempeh_slice': (64, 40),
    'seitan_chunk': (40, 40),
    'pork_belly_slab': (80, 48),
    'pork_belly_slice': (64, 40),
    'pork_belly_diced': (80, 64),
    'luncheon_meat': (80, 48),
    'luncheon_meat_diced': (80, 64),
    'beef_steak': (80, 64),
    'beef_strips': (80, 60),
    'beef_diced': (80, 68),
    'grilled_steak': (80, 64),
    'grilled_beef_diced': (80, 68),
    'chicken_breast': (76, 60),
    'chicken_strips': (80, 60),
    'chicken_diced': (80, 68),
    'grilled_chicken_diced': (80, 68),
    'sausage': (100, 60),
    'sausage_slice': (52, 44),
    'sausage_slices': (64, 68),
    'chashu_roll': (96, 60),
    'chashu_slice': (52, 44),
    'chashu_slices': (64, 68),
    'narutomaki_log': (100, 64),
    'narutomaki_slice': (52, 48),
    'narutomaki_slices': (68, 72),
    'fish_cake_log': (96, 60),
    'fish_cake_slice': (52, 44),
    'salmon_whole': (96, 72),
    'salmon_fillet': (92, 60),
    'salmon_sashimi': (76, 56),
    'salmon_sashimi_slices': (84, 72),
    'salmon_diced': (76, 64),
    'tuna_whole': (100, 72),
    'tuna_fillet': (92, 60),
    'tuna_sashimi': (76, 56),
    'tuna_sashimi_slices': (84, 72),
    'tuna_diced': (76, 64),
    'shrimp_whole': (108, 88),
    'shrimp_peeled': (96, 68),
    'shrimp_cooked': (96, 68),
    'squid_whole': (76, 100),
    'squid_tube': (88, 56),
    'squid_ring': (52, 44),
    'squid_rings': (80, 68),
    'octopus_tentacle': (72, 56),
    'octopus_slice': (56, 48),
    'scallop': (64, 56),
    'grilled_scallop': (64, 56),
    'crab_claw': (92, 68),
    'crab_stick': (92, 56),
    'tamagoyaki_block': (80, 48),
    'tamagoyaki_slice': (64, 40),
    'sushi_rice': (72, 44),
    'nori_sheet': (84, 64),
    'salmon_nigiri': (84, 56),
    'tuna_nigiri': (84, 56),
    'shrimp_nigiri': (88, 52),
    'tamagoyaki_nigiri': (76, 52),
    'salmon_maki_log': (104, 64),
    'salmon_maki': (68, 64),
    'salmon_maki_slices': (80, 76),
    'tuna_maki': (68, 64),
    'cucumber_maki': (68, 64),
    'futomaki': (68, 64),
    'raw_skewer': (100, 72),
    'grilled_skewer': (100, 72),
    'onion_volcano': (68, 72),
    'grilled_salmon': (92, 60),
    'grilled_eel_fillet': (88, 52),
    'eel_nigiri': (88, 56),
    'shrimp_tempura': (100, 64),
    'ikura_gunkan': (76, 64),
    'onigiri': (76, 76),
    'fried_rice': (80, 52),
    'wasabi': (64, 48),
    'pickled_ginger': (80, 52),
    'soy_sauce_dish': (76, 48),
    'cutting_board': (100, 36),
    'cleaver': (88, 48),
    'teppan_spatula': (92, 68),
    'teppan_griddle': (100, 84),
}


def _art():
    result={}
    for prefix,specs in (('noodle_ingredient_',_SPECS),('noodle_kitchen_',_KITCHEN)):
        for name,(draw,kw) in specs.items():
            size=_FRAME_SIZES[name]
            result[prefix+name]=PropArt(size,partial(source,size,partial(draw,**kw)),
                                       'food' if prefix=='noodle_ingredient_' else 'kitchen')
    return result


ART=_art()
TARGETS=targets(ART)
