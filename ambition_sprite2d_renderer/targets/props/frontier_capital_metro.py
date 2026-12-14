"""Natural summit terraces and frontal urban scenery for the Western capital.

The mesa profiles expose horizontal contact intervals in logical XY pixels.
All structures are elevations; neither roofs nor reservoirs have projected
horizontal surfaces. Terrain and buildings remain independently placeable.
"""
from functools import partial
from math import sin, pi, cos
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask
from .frontier_desert_biomes import rock_face, rect, steel_beam
from .frontier_capital_layers import window, INK, TEAL, TEAL_D, GOLD, CREAM, IRON

# Large, asymmetric natural shoulders with uninterrupted ledges of varying
# height. Coordinates are part of the art's interface, not collision data.
PROFILES = (
 ((18,1004),(26,910),(60,790),(52,720),(96,628),(91,535),(143,455),(158,322),
  (190,278),(211,258),(479,258),(488,243),(514,167),(548,140),(588,90),
  (1190,90),(1223,112),(1218,146),(1254,168),(1266,238),(1301,264),
  (1491,264),(1512,284),(1529,414),(1550,555),(1557,694),(1579,857),(1582,1004)),
 ((18,1004),(35,847),(44,737),(70,600),(59,502),(102,401),(137,318),
  (315,318),(327,284),(354,211),(392,184),(686,184),(713,156),(728,93),
  (766,51),(1227,51),(1260,82),(1276,172),(1299,209),(1480,209),
  (1504,241),(1512,388),(1547,540),(1564,734),(1581,1004)),
 ((18,1004),(39,854),(48,720),(73,594),(87,465),(109,365),(136,300),
  (171,276),(407,276),(429,247),(441,148),(478,110),(1035,110),
  (1065,139),(1079,214),(1102,253),(1458,253),(1486,286),(1519,432),
  (1529,583),(1559,737),(1578,1004)),
)
SUMMITS = (((211,479,258),(588,1190,90),(1301,1491,264)),
           ((137,315,318),(392,686,184),(766,1227,51),(1299,1480,209)),
           ((171,407,276),(478,1035,110),(1102,1458,253)))
PALETTES = (('#835343','#a96f53','#c8916a','#d3a777','#9c604a','#dfb183','#be8762'),
            ('#825c4d','#b48a69','#c29a79','#dfbb91','#ae795d','#e6c89e','#bf9675'),
            ('#845843','#b77954','#ca9469','#e1b487','#a86a4e','#e6c095','#bd865e'))


def mesa(c,kind):
    p=list(PROFILES[kind]);pal=PALETTES[kind]
    rock_face(c,p,1830+kind*71,pal)
    # Discontinuous resistant beds and deeper drainage grooves give the
    # monumental cliff a more articulated elevation than uniform stripes.
    layer=Canvas(c.size,super_scale=c.s);rng=Random(2710+kind)
    for k,y in enumerate((128,208,306,414,530,692,824,930)):
        pts=[(15+i*1570/120,y+5*sin(i*.13+k)+2*sin(i*.57)) for i in range(121)]
        layer.poly(pts+[(x,v+10+3*sin(i*.39)) for i,(x,v) in reversed(list(enumerate(pts)))],pal[(k+1)%7],None)
        layer.line(pts,pal[-2],1.0)
    for i in range(18):
        x=rng.uniform(80,1520);y=rng.uniform(150,490);drift=rng.uniform(-55,55)
        path=[(x+drift*t+7*sin(t*9+i),y+(1004-y)*t) for t in (j/26 for j in range(27))]
        layer.poly([(u-3-11*j/26,v) for j,(u,v) in enumerate(path)]+[(u+5,v) for u,v in reversed(path)],(67,39,35,65),None)
        layer.line(path,(87,52,42,120),1.5)
    clipped(c,layer,contour_mask(c,p))
    for a,b,y in SUMMITS[kind]:c.line([(a,y),(b,y)],pal[-2],2)


def bench_rock(c,kind):
    w,h=c.size
    # Broad, nearly continuous neighborhood ledge with an irregular toe.
    p=[(14,30),(44,20),(w-42,20),(w-13,28),(w-36,58),(w-82,88),
       (w*.81,114),(w*.65,h-18),(w*.41,h-14),(w*.23,h-30),(65,90),(25,63)]
    if kind:p=[(w-x,y) for x,y in reversed(p)]
    rock_face(c,p,880+kind,PALETTES[kind]);c.line([(44,20),(w-42,20)],'#eac599',2)


def masonry(c,x0,top,x1,g,col):
    rect(c,x0,top,x1,g,col,'#574a40',1.5)
    for j,y in enumerate(range(top+12,g,14)):
        c.line([(x0+2,y),(x1-2,y)],'#927c65',.7)
        for x in range(x0+18+(j%2)*19,x1-5,38):c.line([(x,y-14),(x,y)],'#9c846b',.6)
    rect(c,x0,g-8,x1,g,'#8e7965',None)


def apartment(c,kind):
    w,h=c.size; g=h-12; rng=Random(1900+kind)
    # Three different neighborhood types, not recolors of a single silhouette.
    variants=(
      ((12,122,96,'#b68162'),(128,305,62,'#c3a47f'),(311,458,116,'#ad9376')),
      ((12,185,115,'#c1a27c'),(191,332,39,'#a87359'),(338,458,79,'#b39678')),
      ((12,150,63,'#b79979'),(156,320,112,'#a77a63'),(326,458,48,'#c7ad84')),
      ((12,168,137,'#ab8e71'),(174,303,85,'#c2a783'),(309,458,150,'#b1765e')),
    )
    for j,(x0,x1,top,col) in enumerate(variants[kind]):
        masonry(c,x0,top,x1,g,col)
        for y in range(top+27,g-64,58):
            for x in range(x0+16,x1-31,44):window(c,x,y,25,32,rng.random()<.13)
            if (j+kind)%2==0:
                rect(c,x0+8,y+42,x1-8,y+48,'#d8be98','#66594a',.8)
            else:
                for x in range(x0+22,x1-31,44):
                    rect(c,x-5,y+35,x+33,y+40,'#b89870',INK,.7)
                    c.line([(x-3,y+25),(x+31,y+25)],IRON,1.5)
                    for u in range(x,x+32,8):c.line([(u,y+25),(u,y+35)],IRON,.8)
        # Parapets, peaked roofs and roof water tanks are frontal profiles.
        if (j+kind)%3==0:
            c.poly([(x0-4,top),(x0+14,top-16),((x0+x1)/2,top-32),(x1-14,top-16),(x1+4,top)],TEAL_D,INK,1.3)
        elif (j+kind)%3==1:
            rect(c,x0+17,top-15,x1-17,top,'#c8ad85',INK,1)
            for x in range(x0+21,x1-20,22):rect(c,x,top-20,x+10,top-12,'#b89b79',None)
        else:
            rect(c,x0+22,top-23,x0+46,top,'#795b4c',INK,1);rect(c,x0+20,top-26,x0+48,top-22,'#c8aa81',INK,.8)
        rect(c,x0-4,top-2,x1+4,top+6,'#dfc29a','#746250',1)
        cx=(x0+x1)/2
        rect(c,cx-17,g-44,cx+17,g,'#3e5352','#d9c29a',1.7)
        c.line([(cx-13,g-32),(cx+13,g-32)],'#b5a78d',1.1)
        if kind==3:
            # Low shop / domestic arcade rather than more tower windows.
            for x in (x0+18,x1-36):window(c,x,g-43,18,24,True)


def assembly_hall(c):
    w,h=c.size; g=h-12; mid=w/2
    masonry(c,24,153,w-24,g,'#bda17a')
    masonry(c,116,93,w-116,g,'#c6ac82')
    # Landmark clockless gabled public hall, with a broad colonnade.
    c.poly([(88,97),(mid,27),(w-88,97)],'#c5aa80',INK,1.6)
    c.poly([(117,91),(mid,42),(w-117,91)],'#a58e70',None)
    c.disk((mid,73),15,TEAL_D,GOLD,2)
    for i,x in enumerate(range(147,w-135,70)):
        if i%2==0:window(c,x,128,37,51,True)
        else:window(c,x,128,37,51)
    rect(c,95,189,w-95,200,'#e3c49a',INK,1)
    for x in range(126,w-100,83):
        rect(c,x,208,x+15,g-8,'#d9ba90','#8c745b',1)
        rect(c,x-6,204,x+21,215,'#e2c59a',INK,.8)
        rect(c,x-4,g-15,x+19,g-5,'#b99d79',INK,.8)
    for x in range(160,w-140,83):
        c.poly([(x-23,g-7),(x-23,251),(x-17,235),(x,226),(x+17,235),(x+23,251),(x+23,g-7)],TEAL_D,'#967b5d',1.2)
    for y in (g-9,g-5):rect(c,8,y,w-8,y+4,'#bfa47d','#6f6254',.8)
    for x in (55,w-99):
        window(c,x,184,37,57,True);window(c,x,g-83,37,57)


def reservoir(c):
    w,h=c.size;g=h-12
    # Frontal open arcade: blue water is an elevation within masonry,
    # never a visible horizontal ellipse or a projected basin top.
    masonry(c,18,89,w-18,g,'#b49b78')
    rect(c,24,73,w-24,91,'#d5bc96',INK,1.4)
    rect(c,47,110,w-47,161,'#427c85','#445e5c',1)
    for i,y in enumerate((116,126,143,153)):
        c.line([(50,y),(w-50,y)],('#9ebbb0','#6ea5a4','#3d6c77','#74a3a1')[i],2)
    for x in range(40,w-25,100):
        rect(c,x,91,x+15,g-5,'#c6ad85','#806d58',1)
        rect(c,x-4,84,x+19,98,'#d7bf99',INK,.8)
    for x in (55,w-88):
        rect(c,x,19,x+28,75,'#526866',INK,1)
        rect(c,x-3,16,x+31,25,'#839d92',INK,.9)
    for x in range(38,w-30,26):steel_beam(c,(x,49),(x,74),2.4)
    steel_beam(c,(34,49),(w-34,49),3)
    for x in (w*.34,w*.66):c.disk((x,189),12,TEAL_D,GOLD,1.5);c.line([(x,181),(x,189),(x+5,194)],CREAM,1.3)


def foundry(c):
    w,h=c.size;g=h-12
    for x,top in ((73,29),(168,71),(w-105,18)):
        c.poly([(x-17,g),(x-11,top),(x+11,top),(x+17,g)],'#8c5e4e',INK,1.3)
        for y in range(top+16,g,20):c.line([(x-10,y),(x+10,y)],'#ad7a60',.9)
        rect(c,x-15,top-5,x+15,top+5,'#c29e78',INK,1)
    masonry(c,18,175,w-18,g,'#9d6651')
    for x in range(20,w-60,142):
        c.poly([(x,175),(x+36,137),(x+106,175),(x+142,175)],TEAL_D,INK,1.3)
        window(c,x+35,191,61,45,True)
    rect(c,w/2-45,g-62,w/2+45,g,'#455d5b',INK,1.6)
    for x in range(int(w/2-40),int(w/2+45),10):c.line([(x,g-59),(x,g-1)],'#a8a48d',1)
    rect(c,28,g-8,w-28,g,'#ba9874',INK,.8)


def stairs(c,reverse=False):
    w,h=c.size;left=12;right=w-12; steps=16
    run=(right-left)/steps;rise=(h-36)/steps
    p=[(left,14)]
    for i in range(steps):
        p.extend([(left+(i+1)*run,14+i*rise),(left+(i+1)*run,14+(i+1)*rise)])
    def tf(points):return [(w-x,y) if reverse else (x,y) for x,y in points]
    # The stair is an independent frontal masonry ribbon. Short embedded
    # brackets transfer loads into the mesa, without a triangular slab.
    for i in range(2,steps-1,3):
        x=left+i*run;y=14+i*rise; bottom=min(h-12,y+48)
        steel_beam(c,*tf([(x,y+10),(x,bottom)]),3)
        steel_beam(c,*tf([(x,bottom),(x+min(28,run*1.6),y+10+rise*1.6)]),2.6)
        c.poly(tf([(x-5,bottom-7),(x+6,bottom-7),(x+6,bottom+3),(x-5,bottom+3)]),IRON,INK,.8)
    c.poly(tf(p+[(x,y+11) for x,y in reversed(p)]),'#ad9477','#61564a',1.3)
    for i in range(steps):
        x=left+i*run;y=14+i*rise
        c.line(tf([(x,y),(x+run,y)]),'#ecd1a2',1.8)
        c.line(tf([(x+run,y),(x+run,y+rise)]),'#76624f',1)
        if i%2==0:steel_beam(c,*tf([(x+3,y-4),(x+3,y+2)]),1.9)
    c.line(tf([(left,10),(right,h-26)]),IRON,2.1)


GROUPS=(
 *((f'mesa_{i}',(1600,1020),partial(mesa,kind=i),'stone','terrain') for i in range(3)),
 *((f'neighborhood_bench_{i}',(1000,172),partial(bench_rock,kind=i),'stone','terrain') for i in range(2)),
 *((f'neighborhood_{i}',(470,400),partial(apartment,kind=i),'stone','middle') for i in range(4)),
 ('assembly_hall',(640,360),assembly_hall,'stone','middle'),
 ('reservoir',(470,240),reservoir,'stone','middle'),
 ('foundry',(590,318),foundry,'stone','middle'),
 ('stairs_down',(300,246),partial(stairs,reverse=False),'stone','middle'),
 ('stairs_up',(300,246),partial(stairs,reverse=True),'stone','middle'),
 ('stairs_long',(390,246),partial(stairs,reverse=False),'stone','middle'),
 ('stairs_wide',(456,246),partial(stairs,reverse=False),'stone','middle'),
 ('stairs_steep_up',(222,246),partial(stairs,reverse=True),'stone','middle'),
)
ART={f'frontier_capital_metro_{n}':flat_art(size,fn,mat) for n,size,fn,mat,role in GROUPS}
ROLES={f'frontier_capital_metro_{n}':role for n,size,fn,mat,role in GROUPS}
TARGETS=targets(ART)
