"""Static sweets and refreshments for the Noodle dimension.

All contours, material fields, decoration and translucency are procedural.
No source images or environment-dependent shadows. A static melt puddle is
part of the ice cream itself; the gelatin poses are art, not a physics model.
"""
from functools import partial
from math import cos, sin, pi, sqrt
from random import Random

import numpy as np
from PIL import Image, ImageChops

from ...authoring.common_draw import Canvas
from ...core.draw import rgba
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import surface, curve, cubic, clipped, tint

INK = '#54382e'
CREAM = ('#b4936e','#dac2a1','#f2e3c8','#fff9e9')
BAKED = ('#92512b','#c17b36','#e6a84f','#f8d28a')
CRUMB = ('#ab6d38','#dca15d','#f0c888','#ffdfa1')
CHOC = ('#44241d','#73432f','#a26745','#d59a66')
BEAN = ('#4a2630','#733c43','#a6635c','#d39b8b')
SYRUP = ('#783b1c','#a95920','#dd8c35','#f5c365')
PINK = ('#ad4c66','#dc7890','#f4a4ae','#ffe2d4')
VANILLA = ('#c0a27a','#e1c79e','#f4e4c6','#fff6dc')
MATCHA = ('#627e43','#8eaa58','#b9ce7d','#e3edb7')
WHITE = ('#c0b9ac','#e2d9c8','#f6eddb','#fffdf1')
RED = ('#92383b','#c94c4c','#eb7d69','#ffb8a1')
ICE = ('#4987aa','#75b9d6','#b7e4ed','#edfaff')
STEEL = ('#52636c','#819aa2','#c4d5d5','#f6fbec')
GLASS = ('#456f7f','#80acb7','#c3dfe0','#f1fff7')
TEA = ('#986139','#bd884e','#dfb176','#f5d6a3')
COLA = ('#3e2723','#673b24','#ac6832','#e3b56b')
COFFEE = ('#392720','#5f3828','#9b6341','#d6a677')
PEARL = ('#302326','#4f3732','#785347','#ac8170')
GEL = ('#9d294d','#da4668','#fa8195','#ffbdc5')


def arc(x,y,rx,ry,a=0,b=2*pi,n=64):
    return [(x+rx*cos(a+(b-a)*i/n),y+ry*sin(a+(b-a)*i/n)) for i in range(n+1)]


def rounded(x,y,w,h,r):
    pts=[]
    for cx,cy,a in ((x+w-r,y+r,-pi/2),(x+w-r,y+h-r,0),
                    (x+r,y+h-r,pi/2),(x+r,y+r,pi)):
        pts.extend(arc(cx,cy,r,r,a,a+pi/2,12))
    return pts


def paint(c,pts,pal,*,edge=INK,width=1.05,kind='shell',seed=0,opacity=255):
    # Keep translucent objects genuinely translucent, not baked onto a backdrop.
    if opacity != 255:
        tmp=Canvas(c.size,super_scale=c.s)
        mask=surface(tmp,pts,pal,kind=kind,seed=seed)
        tmp.image.putalpha(mask.point(lambda a: round(a*opacity/255)))
        c.image.alpha_composite(tmp.image)
    else:
        mask=surface(c,pts,pal,kind=kind,seed=seed)
    if edge:
        c.line(pts,edge,width,closed=True)
    return mask


def oval(c,x,y,rx,ry,pal,**kw):
    return paint(c,arc(x,y,rx,ry),pal,**kw)


def box(c,x,y,w,h,r,pal,**kw):
    return paint(c,rounded(x,y,w,h,r),pal,**kw)


def erase(c,pts):
    mask=Canvas(c.size,super_scale=c.s)
    mask.poly(pts,'white',None)
    c.image.putalpha(ImageChops.subtract(c.image.getchannel('A'),mask.image.getchannel('A')))


def grain(c,mask,bounds,seed,count,colors,radii=(.35,1.05)):
    rng=Random(seed); x0,y0,x1,y1=bounds
    d=Canvas(c.size,super_scale=c.s)
    for _ in range(count):
        x=rng.uniform(x0,x1); y=rng.uniform(y0,y1)
        r=rng.uniform(*radii)
        d.oval((x,y),r,r*rng.uniform(.5,1),rng.choice(colors),None,angle=rng.uniform(-1,1))
    clipped(c,d,mask)


def path(c,points,color,width,edge=INK,light=None):
    if edge:
        c.line(points,edge,width+1.7)
    c.line(points,color,width)
    if light:
        c.line([(x-.12*width,y-.22*width) for x,y in points],light,max(.7,width*.19))


def highlight(c,x,y,rx,ry,color='#fff5e4',a=pi+.28,b=1.7*pi,w=1.3):
    c.line(arc(x,y,rx,ry,a,b,24),color,w)


def donut(c,chocolate=False):
    x,y=64,61; rx,ry=48,34
    # The sidewall and top share a real opening. The icing has a scalloped
    # outer contour, while the interior remains cut out through both layers.
    oval(c,x,y+9,rx,ry,BAKED)
    base=oval(c,x,y,rx,ry,CRUMB)
    grain(c,base,(15,25,113,97),1,210,('#eab46d','#bd793b','#f8d69b'))
    pts=[]
    for i in range(120):
        a=2*pi*i/120; r=.90+.045*sin(7*a)+.025*cos(11*a+.8)
        pts.append((x+rx*r*cos(a),y+ry*r*sin(a)))
    glaze=CHOC if chocolate else PINK
    paint(c,pts,glaze,edge=glaze[0],width=.85)
    oval(c,x,y+1,18,13,(glaze[0],BAKED[0],BAKED[1],CRUMB[2]),edge=glaze[0])
    # Visible inner wall at the back of the hole.
    erase(c,arc(x,y+5,13.8,8.7))
    c.line(arc(x,y+4,14.9,9.7,.15,pi-.15),BAKED[0],1.0)
    highlight(c,x,y,40,28,glaze[3],a=pi+.18,b=1.52*pi,w=2.4)
    c.oval((43,38),4,1.2,glaze[3],None,angle=-.2)
    if chocolate:
        rng=Random(82)
        for i in range(15):
            a=2*pi*i/15+rng.uniform(-.12,.12); r=rng.uniform(.57,.8)
            px=x+rx*r*cos(a); py=y+ry*r*sin(a)
            angle=rng.uniform(0,pi)
            dx=2.1*cos(angle); dy=2.1*sin(angle)
            c.line([(px-dx,py-dy),(px+dx,py+dy)],'#f8d9ad',2.0)


def cake_disc(c,x,y,rx,ry):
    oval(c,x,y+6,rx,ry,CRUMB)
    mask=oval(c,x,y,rx,ry,BAKED)
    grain(c,mask,(x-rx,y-ry,x+rx,y+ry),7,105,('#c48140','#dba052','#f1bb70'),(.3,.8))
    highlight(c,x,y,rx-3,ry-2,'#f2c67c',a=pi+.2,b=1.6*pi,w=1.0)


def pancakes(c):
    for y,rx in ((83,46),(68,44),(53,42)):
        cake_disc(c,64,y,rx,19)
    # Syrup pools on the top and drips down the front of the stack.
    pts=curve([(27,49),(37,38),(55,35),(78,36),(97,46),(104,54),
               (92,59),(90,69),(85,84),(79,88),(76,73),(75,61),
               (61,64),(53,70),(50,87),(46,91),(41,82),(41,67),(28,63)],closed=True)
    paint(c,pts,SYRUP,edge=SYRUP[0],width=.85)
    c.line(cubic((80,65),(84,71),(81,81),(81,84)),SYRUP[3],1.2)
    c.line(cubic((44,65),(46,71),(44,81),(45,85)),SYRUP[3],1.0)
    block(c,57,38,19,13,6,('#b88739','#e2b950','#ffe38c','#fff5b4'))


def project(x,y,u,v):
    return (x+u-.49*v,y+.34*u+.53*v)


def block(c,x,y,w,d,h,pal,*,alpha=255,edge=INK,details=False):
    # Shared oblique projection for molded, cut, or scored solids.
    A=project(x,y,0,0); B=project(x,y,w,0); C=project(x,y,w,d); D=project(x,y,0,d)
    def down(p): return p[0],p[1]+h
    c.poly([D,C,down(C),down(D)],rgba(pal[1])[:3]+(alpha,),None)
    c.poly([B,C,down(C),down(B)],rgba(pal[0])[:3]+(alpha,),None)
    # No overlapping translucent faces except at their shared edges.
    mask=paint(c,[A,B,C,D],pal,edge=None,opacity=alpha)
    c.line([A,B,C,down(C),down(D),D,A],edge,1.15,closed=True)
    c.line([B,down(B),down(C)],edge,.95)
    c.line([D,C],pal[2],1.25)
    c.line([A,B],pal[3],1.15)
    c.line([A,D],pal[3],1.1)
    if details:
        grain(c,mask,(min(p[0] for p in [A,B,C,D]),min(p[1] for p in [A,B,C,D]),
              max(p[0] for p in [A,B,C,D]),max(p[1] for p in [A,B,C,D])),11,110,(pal[1],pal[3]),(.25,.8))
    return A,B,C,D


def waffle(c):
    x,y=41,27; w,d=68,60
    block(c,x,y,w,d,11,BAKED)
    # Four-by-four recessed waffle pockets in the same projection.
    for i in range(4):
        for j in range(4):
            u=5+i*15; v=5+j*13.1
            pts=[project(x,y,u,v),project(x,y,u+10.7,v),project(x,y,u+10.7,v+9.1),project(x,y,u,v+9.1)]
            c.poly(pts,'#a8632c','#8f4d23',.65)
            a,b,e,f=pts
            c.poly([a,b,(b[0]-.5,b[1]+2.3),(a[0]+1,a[1]+2.3)],'#79431e',None)
            c.line([f,e], '#f9d48a',1.15)
            c.line([b,e], '#eeb775',.9)
    c.line([project(x,y,1,1),project(x,y,w-1,1)],'#ffe0a0',1.2)


def cookie(c):
    pts=[]; rng=Random(23)
    for i in range(90):
        a=2*pi*i/90; r=1+.027*sin(a*7)+.018*cos(a*13)
        pts.append((64+45*r*cos(a),62+40*r*sin(a)))
    paint(c,[(x,y+5) for x,y in pts],BAKED)
    mask=paint(c,pts,CRUMB)
    grain(c,mask,(18,20,110,103),5,420,('#cc9251','#e5b472','#f8d9a1'),(.3,1.0))
    for x,y,r in ((44,40,5),(63,32,4),(85,43,5),(34,60,4),(66,59,5),
                  (91,69,4),(46,80,4),(75,88,5),(54,98,2.8)):
        chip=arc(x,y,r,r*.80,0,2*pi,9)
        paint(c,chip,('#38221c','#543021','#78503b','#a66f4b'),edge=CHOC[0],width=.7)
        c.line([(x-r*.4,y-r*.25),(x+r*.15,y-r*.5)],CHOC[3],.8)
    for x,y in ((33,47),(58,47),(82,83),(51,68),(80,31)):
        c.line([(x-2,y-1),(x+1,y),(x+3,y-2)],'#b57942',.65)


def brownie(c):
    a,b,e,d=block(c,40,29,66,53,24,CHOC)
    mask=paint(c,[a,b,e,d],('#593121','#7e4936','#ad7655','#d59970'),width=.9)
    grain(c,mask,(12,29,109,87),39,230,('#593225','#cf9c75','#925739'),(.4,1.1))
    for u,v in ((9,9),(28,12),(48,8),(17,32),(42,34),(57,42)):
        x,y=project(40,29,u,v)
        c.poly([(x-3,y),(x-1,y-3),(x+3,y-1),(x+4,y+2),(x,y+3)],'#d8af7e','#744c34',.75)
    for u in (9,23,39,55):
        x,y=project(40,29,u,53)
        c.line([(x,y+4),(x+2,y+9),(x-1,y+14),(x+2,y+18)],'#44271e',1.05)
        c.disk((x+4,y+12),1.1,'#c48a62',None)


def mochi_piece(c,x,y,rx,ry,pal,seed):
    pts=curve([(x-rx,y+ry*.18),(x-rx*.86,y-ry*.5),(x-rx*.44,y-ry*.94),
               (x+rx*.16,y-ry),(x+rx*.72,y-ry*.71),(x+rx,y),(x+rx*.88,y+ry*.64),
               (x+rx*.32,y+ry*.91),(x-rx*.43,y+ry*.90),(x-rx*.92,y+ry*.56)],closed=True)
    mask=paint(c,pts,pal,edge=pal[0],width=.85)
    grain(c,mask,(x-rx,y-ry,x+rx,y+ry),seed,100,(pal[2],pal[3]),(.25,.8))
    highlight(c,x,y,rx*.81,ry*.81,pal[3],a=pi+.18,b=1.52*pi,w=1.0)


def mochi(c):
    mochi_piece(c,64,49,27,25,WHITE,1)
    mochi_piece(c,86,76,27,23,MATCHA,2)
    mochi_piece(c,40,80,27,23,PINK,3)


def dango(c):
    path(c,[(31,110),(95,17)],'#d9ae72',4.5,edge='#83582e',light='#fae1a9')
    for x,y,pal in ((45,88,MATCHA),(65,60,WHITE),(85,31,PINK)):
        oval(c,x,y,22,21,pal,edge=pal[0],width=1.0)
        c.oval((x-8,y-10),4.0,2.2,pal[3],None,angle=-.5)


def taiyaki(c):
    pts=curve([(15,62),(19,46),(38,33),(61,31),(82,43),(95,40),(111,29),
               (115,42),(109,59),(115,78),(113,89),(94,79),(81,75),
               (60,90),(39,87),(20,76)],closed=True)
    paint(c,[(x,y+5) for x,y in pts],BAKED)
    mask=paint(c,pts,CRUMB)
    grain(c,mask,(12,26,118,96),12,250,('#d39753','#efb66c','#f9d392'),(.35,.8))
    c.disk((34,51),6,'#bb7b3c',BAKED[0],1)
    c.disk((34,51),3.1,'#7b4826',None)
    c.line(cubic((18,64),(25,67),(27,66),(30,63)),BAKED[0],1.5)
    c.line(cubic((43,38),(61,48),(54,72),(43,83)),BAKED[0],2.0)
    for j,x in enumerate((56,68,79)):
        for y in (48+j%2*5,62+j%2*5,75-j*3):
            c.line(arc(x,y,6,7,-pi/2,pi/2,15),BAKED[0],1.2)
            c.line(arc(x+.6,y-.7,6,7,-pi/2,pi/2,15),CRUMB[3],.7)
    c.line(cubic((58,64),(47,67),(54,80),(64,74)),BAKED[0],1.4)
    for y in (40,50,61,74,81):
        c.line([(90,60),(108,y)],BAKED[0],1.1)
    highlight(c,45,55,24,20,CRUMB[3],a=pi+.2,b=1.5*pi,w=1.0)


def dorayaki(c):
    cake_disc(c,64,78,46,20)
    oval(c,64,69,43,18,BEAN)
    for x in range(27,105,9):
        c.oval((x,78+3*cos((x-64)/40)),5,3.4,BEAN[1],BEAN[0],.55)
    cake_disc(c,64,50,46,24)


def scoop(c,x,y,r,pal=VANILLA,seed=0):
    rng=Random(seed)
    pts=[]
    for i in range(94):
        a=2*pi*i/94; rr=1+.025*sin(a*8+.3)+.018*cos(a*15)
        if sin(a)>.52: rr*=1+.045*cos(13*a)
        pts.append((x+r*rr*cos(a),y+r*.94*rr*sin(a)))
    # Ruffled edge formed from the same scoop, not a detached shadow.
    for i in range(7):
        a=.12+(.89*pi)*i/6
        px=x+r*.82*cos(a); py=y+r*.79*sin(a)
        oval(c,px,py,r*.24,r*.19,pal,edge=pal[0],width=.6,seed=seed+i)
    mask=paint(c,pts,pal,edge=pal[0],width=.85,seed=seed)
    grain(c,mask,(x-r,y-r,x+r,y+r),seed,170,(pal[0],pal[1],pal[3]),(.25,.65))
    for i in range(9):
        a=rng.uniform(0,2*pi); rr=rng.uniform(.18,.69)
        px=x+r*rr*cos(a); py=y+r*rr*sin(a)
        k=rng.uniform(.12,.24)*r
        c.line(cubic((px-k,py),(px-k*.4,py-k*.65),(px+k*.1,py+k*.35),(px+k,py-k*.3)),pal[1],.85)
    highlight(c,x,y,r*.83,r*.8,pal[3],a=pi+.1,b=1.45*pi,w=1.3)


def ice_cream_scoop(c):
    scoop(c,64,62,39,VANILLA,17)


def cone(c):
    pts=curve([(36,52),(92,52),(83,78),(67,118),(61,121),(47,80)],closed=True)
    mask=paint(c,pts,BAKED)
    d=Canvas(c.size,super_scale=c.s)
    for i in range(-4,6):
        d.line([(30+i*13,48),(85+i*13,125)],BAKED[0],1.5)
        d.line([(32+i*13,48),(87+i*13,125)],CRUMB[3],.9)
        d.line([(96+i*13,48),(41+i*13,125)],BAKED[0],1.4)
        d.line([(94+i*13,48),(39+i*13,125)],CRUMB[3],.9)
    clipped(c,d,mask)
    scoop(c,64,41,32,PINK,25)


def whipped(c,x,y,scale=1):
    for yy,rx,ry in ((0,15,6),(-5,12,5),(-10,8,4.6),(-15,4,4.5)):
        oval(c,x,y+yy*scale,rx*scale,ry*scale,WHITE,edge=CREAM[0],width=.65)
    c.line(cubic((x-6*scale,y-16*scale),(x+1*scale,y-23*scale),(x+5*scale,y-21*scale),(x+3*scale,y-25*scale)),WHITE[3],1.8)


def cherry(c,x,y,r=6):
    oval(c,x,y,r,r*.87,RED,edge=RED[0],width=.8)
    c.oval((x-r*.28,y-r*.35),r*.27,r*.15,'#ffdfc2',None)
    c.line(cubic((x,y-r*.5),(x+2,y-r*1.6),(x+7,y-r*2.4),(x+10,y-r*2.3)),'#8c5634',1.3)


def sundae(c):
    # Glass stem and foot support a fluted bowl. Front glass is composited
    # over the ice cream with alpha, so contents remain visible.
    oval(c,64,114,23,7,GLASS,edge=GLASS[1],opacity=150)
    box(c,59,92,10,22,4,GLASS,edge=GLASS[1],opacity=180)
    oval(c,64,79,43,15,GLASS,edge=GLASS[2],opacity=125)
    path(c,[(82,59),(97,24)],BAKED[2],7,edge=BAKED[0],light=CRUMB[3])
    path(c,[(91,62),(111,35)],BAKED[2],6,edge=BAKED[0],light=CRUMB[3])
    for x,y in ((43,67),(83,68),(64,52)):
        scoop(c,x,y,23,VANILLA,31+int(x))
    pts=curve([(43,47),(48,31),(65,27),(81,37),(85,49),(80,57),(74,53),
               (68,70),(63,66),(60,52),(53,57),(48,53)],closed=True)
    paint(c,pts,CHOC,edge=CHOC[0],width=.7)
    whipped(c,64,34,.8); cherry(c,65,21,5)
    pts=curve([(21,79),(31,94),(46,101),(64,103),(82,101),(97,94),(107,79),(88,89),(64,93),(40,89)],closed=True)
    paint(c,pts,GLASS,edge=GLASS[2],width=1.1,opacity=118)
    for x in (34,48,64,80,94):
        c.line(cubic((x,86),(x,92),(64+(x-64)*.7,98),(64+(x-64)*.55,100)),GLASS[3],1.1)
    c.line(arc(64,79,43,15,.06,pi-.06),GLASS[3],1.8)


def popsicle(c):
    path(c,[(64,87),(64,116)],'#d9ad70',10,edge='#986338',light='#fae1ab')
    pts=rounded(36,12,56,88,16)
    paint(c,[(x+5,y+3) for x,y in pts],RED)
    paint(c,pts,PINK,edge=PINK[0],width=1.15)
    for x in (49,70):
        box(c,x,27,9,57,4,('#b94f64','#d87283','#f0a0a8','#ffc9c2'),edge=PINK[1],width=.7)
        c.line([(x+2,32),(x+2,78)],PINK[3],.8)
    c.line(cubic((43,28),(43,19),(49,16),(57,17)),PINK[3],2.1)


def melting_ice_cream(c):
    pts=curve([(15,91),(25,82),(40,79),(41,73),(74,75),(88,83),(108,86),
               (115,94),(103,102),(83,103),(76,108),(57,104),(38,108),(19,101)],closed=True)
    paint(c,pts,PINK,edge=PINK[0],width=.8)
    scoop(c,64,68,32,PINK,42)
    # Puddle extends beneath the softened scoop and belongs to its material.
    c.line(cubic((23,94),(31,98),(39,95),(44,96)),PINK[3],1.7)
    c.line(cubic((86,96),(92,95),(101,99),(106,94)),PINK[3],1.3)


def chocolate(c,broken=False):
    # Independent beveled squares share the slab's oblique projection.
    x,y=54,18
    if not broken:
        block(c,x,y,58,91,8,CHOC)
        for j in range(4):
            for i in range(2):
                a,b=project(x,y,2+i*28,3+j*22)
                block(c,a,b,25,19,4,CHOC)
    else:
        block(c,25,41,40,43,9,CHOC)
        for j in range(2):
            a,b=project(25,41,2,2+j*20)
            block(c,a,b,36,18,4,CHOC)
        block(c,81,27,26,22,9,CHOC)
        block(c,81,27,24,20,3,CHOC)
        # Exposed angular breaks, not just tiny copies of intact squares.
        for x,y in ((84,89),(100,72),(44,105)):
            pts=[(x-8,y),(x-2,y-9),(x+6,y-5),(x+10,y+3),(x+3,y+8)]
            paint(c,[(a,b+4) for a,b in pts],CHOC)
            paint(c,pts,CHOC)
            c.line([pts[0],pts[1],pts[2]],CHOC[3],.85)


def cylinder(c,x,y,rx,ry,depth,pal,edge=None,seed=0):
    edge=edge or pal[0]
    pts=[(x-rx,y),(x-rx,y+depth)] + arc(x,y+depth,rx,ry,pi,0,32)[1:]+[(x+rx,y)]
    mask=paint(c,pts,pal,edge=edge,seed=seed)
    oval(c,x,y,rx,ry,pal,edge=edge,seed=seed+1)
    c.line(arc(x,y,rx-1,ry-1,.10,pi-.10,24),pal[2],1.05)
    highlight(c,x,y,rx-1.6,ry-1.2,pal[3],w=1.5)
    return mask


def marshmallow(c):
    for x,y in ((64,34),(84,65),(40,69)):
        cylinder(c,x,y,22,12,30,WHITE,edge=CREAM[0])
        c.line(cubic((x-16,y+6),(x-17,y+14),(x-16,y+22),(x-13,y+27)),WHITE[3],1.3)


def candy_cane(c):
    # A thick tube, with stripes clipped to its silhouette and spaced along
    # arc length rather than uniformly in x/y (which distorts the hook).
    # Construct a more regular, continuous hook from the stem to the curve.
    pts=[(37+38*i/32,110-65*i/32) for i in range(33)]
    pts+=cubic((75,45),(91,18),(48,6),(41,38))[1:]
    c.line(pts,'#933e38',18.5)
    c.line(pts,'#fff0d5',16)
    # Equal path-length stripes on the curved rod, capped by the main mask.
    d=Canvas(c.size,super_scale=c.s)
    mask=Canvas(c.size,super_scale=c.s); mask.line(pts,'white',16)
    # Continuous stripe bands in oblique planes, sampled along the path.
    dist=[0.]
    for a,b in zip(pts,pts[1:]): dist.append(dist[-1]+sqrt((b[0]-a[0])**2+(b[1]-a[1])**2))
    for start in np.arange(4,dist[-1]-2,18):
        i=min(range(len(dist)),key=lambda i:abs(dist[i]-start))
        a=pts[max(0,i-1)]; b=pts[min(len(pts)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; L=max(.01,sqrt(dx*dx+dy*dy)); tx,ty=dx/L,dy/L; nx,ny=-ty,tx
        x,y=pts[i]
        stripe=[(x+nx*n+tx*(s+.35*n),y+ny*n+ty*(s+.35*n)) for n,s in ((-13,-4),(13,-4),(13,4),(-13,4))]
        d.poly(stripe,RED[1],None)
    clipped(c,d,mask.image.getchannel('A'))
    c.line([(x-3,y-3) for x,y in pts],'#fff8e9',1.4)


def caramel(c):
    block(c,43,37,60,48,32,SYRUP)
    for u,v in ((13,9),(31,13),(45,29),(23,32)):
        x,y=project(43,37,u,v)
        c.poly([(x-2,y),(x,y-2),(x+2.5,y-1),(x+3,y+1),(x,y+2)],WHITE[2],WHITE[0],.5)
    c.line(cubic((27,69),(25,77),(26,87),(27,93)),SYRUP[3],1.35)


def sugar_cubes(c):
    for x,y in ((68,50),(32,63),(59,24)):
        a,b,e,d=block(c,x,y,29,27,25,WHITE,details=True)
        for i in range(3):
            rng=Random(int(x)*19+i)
            for _ in range(12):
                u=rng.uniform(2,27); dy=rng.uniform(3,22)
                px,py=project(x,y,u,27)
                c.disk((px,py+dy),rng.uniform(.25,.65),rng.choice((WHITE[0],WHITE[3])),None)


def soda_can(c):
    x,y=64,29; rx=31
    oval(c,x,110,rx-4,10,STEEL,edge=STEEL[0])
    # Tangent-continuous shoulders and base, avoiding overshooting corners.
    pts=cubic((x-rx+3,y),(x-rx-2,y+10),(x-rx,y+13),(x-rx,y+19))
    pts+= [(x-rx,96)]
    pts+=cubic((x-rx,96),(x-rx,102),(x-rx+2,106),(x-rx+4,109))[1:]
    pts+=arc(x,109,rx-4,9,pi,0,32)[1:]
    pts+=cubic((x+rx-4,109),(x+rx-2,106),(x+rx,102),(x+rx,96))[1:]
    pts+= [(x+rx,y+19)]
    pts+=cubic((x+rx,y+19),(x+rx,y+12),(x+rx+1,y+8),(x+rx-3,y))[1:]
    mask=paint(c,pts,RED,edge=RED[0],width=1.2)
    d=Canvas(c.size,super_scale=c.s)
    # A generic soda label, not a real-world brand.
    stripe=curve([(26,79),(46,66),(66,73),(85,59),(102,43),(103,58),(83,76),(63,87),(46,81),(27,94)],closed=True)
    d.poly(stripe,'#f9e8d2',None)
    for px,py,r in ((43,50,2.4),(51,45,1.4),(41,58,1.3),(85,93,3),(78,99,1.4),(88,103,1.2)):
        d.disk((px,py),r,RED[2],RED[3],.7)
    clipped(c,d,mask)
    c.line(cubic((41,39),(39,54),(39,93),(41,100)),RED[3],1.5)
    oval(c,x,y,rx,10,STEEL,edge=STEEL[0],kind='metal')
    oval(c,x,y,rx-4,7,STEEL,edge=STEEL[1],kind='metal')
    oval(c,56,29,6,3,('#46555d','#5e6e72','#8d9b98','#c5d2cc'),edge=STEEL[0],width=.7)
    c.oval((69,28),7,3.6,STEEL[2],STEEL[0],.8)
    c.oval((71,28),3,1.7,STEEL[0],None)
    highlight(c,x,y,rx-1,9,STEEL[3],w=1.4)
    c.line(arc(x,109,rx-4,9,.18,pi-.18),STEEL[3],1.2)


def straw(c,points,color=RED[1],w=6,striped=True):
    path(c,points,color,w,edge=RED[0],light=RED[3])
    if striped:
        for a,b in zip(points,points[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]; length=sqrt(dx*dx+dy*dy)
            for t in np.arange(.15,length-1,10):
                x,y=a[0]+t*dx/length,a[1]+t*dy/length
                c.line([(x-dy/length*w*.36,y+dx/length*w*.36),(x+dy/length*w*.36+dx/length*2,y-dx/length*w*.36+dy/length*2)],WHITE[2],2.0)


def tapered_body(c,x,y,rx,ry,br,by,pal,*,opacity=255,edge=INK):
    pts=[(x-rx,y),(x-br,by)]+arc(x,by,br,ry*.68,pi,0,30)[1:]+[(x+rx,y)]
    return paint(c,pts,pal,opacity=opacity,edge=edge)


def fountain_soda(c):
    x,y=64,40
    mask=tapered_body(c,x,y,35,11,24,111,RED,edge=RED[0])
    d=Canvas(c.size,super_scale=c.s)
    for k in range(-1,5):
        a=16+k*26
        d.poly([(a,121),(a+12,121),(a+68,31),(a+56,31)],WHITE[2],None)
    clipped(c,d,mask)
    c.line(cubic((37,50),(40,71),(43,90),(44,103)),RED[3],1.3)
    oval(c,x,39,37,11,WHITE,edge=CREAM[0])
    oval(c,x,35,32,9,WHITE,edge=CREAM[0])
    oval(c,68,35,6,2.6,CREAM,edge=CREAM[0],width=.6)
    straw(c,[(68,34),(75,18),(90,12)],w=6.0)
    c.line(arc(x,39,36,10,.1,pi-.1),WHITE[3],1.3)


def milkshake(c):
    x,y=64,43
    oval(c,x,117,20,5,GLASS,edge=GLASS[1],opacity=165)
    box(c,58,99,12,18,4,GLASS,edge=GLASS[1],opacity=180)
    tapered_body(c,x,y,34,11,13,101,PINK,edge=PINK[0])
    for t in (-.76,-.48,-.18,.18,.48,.76):
        c.line(cubic((x+34*t,y+5),(x+32*t,65),(x+18*t,96),(x+13*t,101)),PINK[1],2.4)
        c.line(cubic((x+34*t-1,y+6),(x+32*t-1,65),(x+18*t-1,96),(x+13*t-1,101)),PINK[3],.9)
    oval(c,x,y,34,12,PINK,edge=GLASS[2])
    straw(c,[(80,43),(98,10)],w=6.0)
    whipped(c,61,39,1.12)
    cherry(c,61,18,5.5)
    for i,(px,py) in enumerate(((53,29),(63,32),(71,39),(49,40),(77,42))):
        c.line([(px-1,py-1),(px+1,py+1)],(RED[1],MATCHA[1],SYRUP[2])[i%3],1.5)
    c.line(arc(x,y,34,12,.08,pi-.08),GLASS[3],1.5)


def pearl(c,x,y,r=6):
    oval(c,x,y,r,r*.94,PEARL,edge=PEARL[0],width=.65)
    c.oval((x-r*.27,y-r*.33),r*.28,r*.17,PEARL[3],None,angle=-.45)
    c.disk((x-r*.1,y-r*.48),max(.45,r*.075),'#ffe4ca',None)


def bubble_tea(c):
    x,y=64,40
    # Translucent dome and plastic cup, opaque tea with individual pearls.
    pts=arc(x,y,38,29,pi,2*pi,48)+[(x+38,y),(x-38,y)]
    paint(c,pts,GLASS,opacity=80,edge=GLASS[2],width=1.0)
    tapered_body(c,x,y+3,35,10,27,111,TEA,edge=TEA[0])
    oval(c,x,y+5,34,10,TEA,edge=TEA[0])
    for px,py,r in ((44,93,5),(56,91,4.5),(72,93,5),(83,96,4.8),
                    (50,105,5.1),(65,108,5.2),(77,108,4.8),(64,99,4.5),(40,105,3.7)):
        pearl(c,px,py,r)
    straw(c,[(64,64),(71,13)],color=PINK[1],w=9,striped=False)
    # Front lip and material highlights sit over the straw and tea.
    c.line(arc(x,y,38,11),GLASS[2],2.3,closed=True)
    c.line(arc(x,y,36,10,.07,pi-.07),GLASS[3],1.3)
    c.line(cubic((31,49),(33,70),(34,91),(40,108)),GLASS[3],1.5)
    c.line(cubic((29,31),(35,14),(49,11),(54,11)),GLASS[3],2.0)
    c.line(arc(x,110,27,7,.1,pi-.1),GLASS[3],1.35)


def mug_handle(c,x,y,pal,glass=False):
    pts=cubic((x,y),(x+32,y-11),(x+33,y+40),(x,y+40))
    path(c,pts,pal[1],10,edge=pal[0],light=pal[3])
    if glass:
        c.line([(a+2,b-1) for a,b in pts],GLASS[2],2.2)


def root_beer_float(c):
    x,y=54,45
    mug_handle(c,85,56,GLASS,True)
    cylinder(c,x,y,33,11,64,COLA,edge=COLA[0])
    for px in (29,41,55,69,79):
        c.line([(px,58),(px,106)],COLA[2],2.1)
        c.line([(px-.9,58),(px-.9,106)],GLASS[2],.75)
    rng=Random(18)
    for _ in range(28):
        px=rng.uniform(27,80); py=rng.uniform(57,107)
        c.disk((px,py),rng.uniform(.8,1.8),COLA[2],COLA[3],.5)
    c.line(arc(x,109,33,11,.12,pi-.12),GLASS[2],3.4)
    c.line(arc(x,109,31,9,.12,pi-.12),GLASS[3],1.2)
    straw(c,[(77,49),(91,11)],w=6.0)
    scoop(c,x,30,25,VANILLA,5)
    for i in range(8):
        px=27+i*7.6; py=47+2*cos(i*1.7)
        oval(c,px,py,7.2,5.5,VANILLA,edge=VANILLA[0],width=.55)
    c.line(arc(x,y,33,11,.05,pi-.05),GLASS[3],1.2)


def steam(c,x,y):
    for dx in (-9,9):
        pts=cubic((x+dx,y),(x+dx-9,y-10),(x+dx+9,y-12),(x+dx+3,y-24))
        c.line(pts,(234,240,225,150),2.4)


def coffee_mug(c):
    x,y=53,44
    mug_handle(c,83,55,CREAM)
    cylinder(c,x,y,34,13,57,CREAM)
    oval(c,x,y,29,10,COFFEE,edge=CREAM[0])
    c.line(arc(x,y,30.5,11,.08,pi-.08),WHITE[3],1.6)
    c.line(arc(x,y,26,8,pi+.4,1.7*pi),'#b98355',1.1)
    c.line(cubic((30,58),(29,74),(30,87),(34,94)),WHITE[3],1.7)
    steam(c,x,35)


def teacup(c):
    x,y=57,51
    oval(c,x,101,47,14,WHITE,edge=CREAM[0])
    oval(c,x,98,43,11,WHITE,edge=CREAM[0])
    c.line(arc(x,98,39,9,.14,pi-.14),MATCHA[1],1.3)
    mug_handle(c,90,57,CREAM)
    pts=curve([(x-37,y),(x-33,70),(x-21,88),(x-13,94),(x+13,94),(x+21,88),(x+33,70),(x+37,y)],closed=True)
    paint(c,pts,WHITE,edge=CREAM[0])
    oval(c,x,y,37,15,WHITE,edge=CREAM[0])
    oval(c,x,y,32,11,TEA,edge=CREAM[0])
    c.line(arc(x,y,35,13,.12,pi-.12),MATCHA[1],1.25)
    c.line(arc(x,y,35,13,pi+.10,2*pi-.10),WHITE[3],1.3)
    c.line([(57,89),(58,74)],MATCHA[0],1.2)
    for a,b,d in (((57,83),(44,74),(54,75)),((58,80),(69,71),(64,82))):
        c.poly(curve([a,b,d],closed=True),MATCHA[1],MATCHA[0],.65)


def gelatin_mold(c):
    # Project a fluted, tapered ring. Its front and rear surfaces transmit
    # color; the center opening is genuinely transparent.
    cx,cy=64,44
    # The molded solid is a hollow ring with a broad skirt.
    rim=[]; bottom=[]
    for i in range(121):
        a=2*pi*i/120; modulation=1+.052*cos(10*a)
        rim.append((cx+33*modulation*cos(a),cy+15*modulation*sin(a)))
        bottom.append((cx+48*modulation*cos(a),cy+47+19*modulation*sin(a)))
    # Visible rear contour plus connected skirt. Front ribs are distinct
    # curved strips of translucent material with alternating reflections.
    body=rim[:61]+bottom[60::-1]  # front half
    paint(c,body,GEL,edge=GEL[0],opacity=160,width=1.1)
    for k in range(10):
        inds=range(k*6,(k+1)*6+1)
        pts=[rim[i] for i in inds]+[bottom[i] for i in reversed(list(inds))]
        paint(c,pts,GEL,edge=None,opacity=145 if k%2==0 else 85)
        i=k*6; x,y=rim[i]; bx,by=bottom[i]
        c.line(cubic((x,y),(x+(bx-x)*.25,y+17),(bx,by-12),(bx,by)),(255,188,189,200),1.65)
    paint(c,rim,GEL,edge=GEL[0],opacity=185)
    oval(c,cx,cy+1,12,6,GEL,opacity=100,edge=GEL[0])
    erase(c,arc(cx,cy+2,8.0,3.6))
    c.line(arc(cx,cy,31,14,pi+.15,1.66*pi),GEL[3],2.3)
    c.line(bottom[:61],GEL[3],1.8)
    for x,y in ((34,67),(49,81),(73,68),(86,90)):
        c.oval((x,y),2.1,1.6,(255,196,196,135),None)


def crystal_block(c,x,y,w,d,h,pal,alpha,rounding=5):
    """Projected rounded prism with a visibly beveled rim and solid corners.

    The top footprint is clipped at each corner. Visible side faces follow
    that same footprint, so the edge reflections describe actual geometry.
    """
    r=rounding
    footprint=[(r,0),(w-r,0),(w,r),(w,d-r),(w-r,d),(r,d),(0,d-r),(0,r)]
    top=[project(x,y,u,v) for u,v in footprint]
    lower=[(a,b+h) for a,b in top]
    for i in (2,3,4,5):
        j=(i+1)%8
        value=(.18,.36,.57,.46)[i-2]
        base=tint(pal[0],pal[2],value)
        c.poly([top[i],top[j],lower[j],lower[i]],(*base[:3],alpha),None)
        c.line([lower[i],lower[j]],pal[0],.75)
    paint(c,top,pal,edge=pal[0],width=.7,opacity=alpha)
    inset=[project(x,y,r+(u/w)*(w-2*r),r+(v/d)*(d-2*r)) for u,v in footprint]
    c.line(top[:3],pal[3],1.55)
    c.line(top[3:7],pal[3],1.2)
    c.line(inset[:3],(*rgba(pal[3])[:3],160),.85)
    for i in (3,4,5,6):
        c.line([top[i],lower[i]],(*rgba(pal[3])[:3],175),.9)
    c.line([lower[i] for i in (2,3,4,5,6)],(*rgba(pal[2])[:3],210),1.05)
    return top


def compressed_gelatin(c):
    # Same gel palette as the mold, with a broad squashed profile.
    top=crystal_block(c,40,44,68,47,23,GEL,alpha=172,rounding=5)
    for u,v in ((12,9),(32,15),(50,35)):
        x,y=project(40,44,u,v)
        c.oval((x,y),2.5,1,(255,216,210,165),None)
    x,y=top[5]
    c.line(cubic((x+4,y+4),(x+6,y+8),(x+5,y+14),(x+5,y+17)),(255,208,211,180),1.5)


def ice_cube(c):
    crystal_block(c,43,25,58,51,44,ICE,alpha=160,rounding=6)
    # Bright internal fracture lines and small trapped air bubbles.
    for p in (((30,65),(41,70),(35,79),(48,84)),((80,74),(70,81),(83,92)),((46,42),(53,50),(46,56))):
        c.line(p,(219,247,251,170),1.15)
    for x,y,r in ((45,67,2),(57,84,1.5),(74,58,2.4),(83,96,1.3)):
        c.disk((x,y),r,(230,248,251,100),ICE[2],.55)


def pearl_pile(c):
    for x,y,r in ((48,42,10),(67,35,10),(86,46,10),(31,60,10),
                  (51,57,11),(70,55,11),(93,64,10),(21,78,9),
                  (40,81,11),(60,76,12),(81,81,11),(104,81,9),
                  (47,96,10),(72,96,11),(90,96,8)):
        pearl(c,x,y,r)


def make_prop(size,draw,material='food'):
    def layers():
        c=Canvas((136,136),super_scale=4)
        draw(c)
        im=c.finish()
        # Detect clipping before fitting. Normalize the foot anchor used by
        # the existing static-prop sheet builder without adding shadows.
        bounds=im.getbbox()
        if bounds is None or bounds[0]<=0 or bounds[1]<=0 or bounds[2]>=136 or bounds[3]>=136:
            raise ValueError(f'Empty or clipped sweet source: {draw}')
        im=im.crop(bounds); w,h=size
        factor=min((w-8)/im.width,(h-9)/im.height,1.0)
        if factor<1:
            im=im.resize((max(1,round(im.width*factor)),max(1,round(im.height*factor))),Image.Resampling.LANCZOS)
            im=im.crop(im.getbbox())
        result=Image.new('RGBA',size)
        result.alpha_composite(im,((w-im.width)//2,h-4-im.height))
        return (result,)
    return PropArt(size,layers,material)


# Fixed IDs and independent source frames; the preceding kitchenware and
# ingredient overlays are not required to import this module.
ROSTER = (
    ('glazed_doughnut',(112,96),donut,'food'),
    ('chocolate_doughnut',(112,96),partial(donut,chocolate=True),'food'),
    ('pancakes',(112,104),pancakes,'food'),
    ('waffle',(112,104),waffle,'food'),
    ('chocolate_chip_cookie',(100,100),cookie,'food'),
    ('brownie',(112,104),brownie,'food'),
    ('mochi',(112,100),mochi,'food'),
    ('dango',(96,120),dango,'food'),
    ('taiyaki',(120,92),taiyaki,'food'),
    ('dorayaki',(112,96),dorayaki,'food'),
    ('ice_cream_scoop',(96,96),ice_cream_scoop,'food'),
    ('ice_cream_cone',(88,128),cone,'food'),
    ('sundae',(112,128),sundae,'glass'),
    ('popsicle',(80,128),popsicle,'food'),
    ('melting_ice_cream',(120,100),melting_ice_cream,'food'),
    ('chocolate_bar',(112,120),chocolate,'food'),
    ('broken_chocolate',(112,104),partial(chocolate,broken=True),'food'),
    ('marshmallow',(112,112),marshmallow,'food'),
    ('candy_cane',(88,128),candy_cane,'food'),
    ('caramel',(112,104),caramel,'food'),
    ('sugar_cubes',(112,104),sugar_cubes,'food'),
    ('soda_can',(88,112),soda_can,'metal'),
    ('fountain_soda',(96,128),fountain_soda,'food'),
    ('milkshake',(96,128),milkshake,'glass'),
    ('bubble_tea',(96,128),bubble_tea,'food'),
    ('root_beer_float',(120,128),root_beer_float,'glass'),
    ('coffee_mug',(120,104),coffee_mug,'ceramic'),
    ('teacup',(120,96),teacup,'ceramic'),
    ('gelatin_mold',(112,104),gelatin_mold,'food'),
    ('compressed_gelatin',(112,88),compressed_gelatin,'food'),
    ('ice_cube',(112,112),ice_cube,'food'),
    ('tapioca_pearl_pile',(112,100),pearl_pile,'food'),
)
ART = {f'noodle_sweet_{name}':make_prop(size,draw,material) for name,size,draw,material in ROSTER}
TARGETS = targets(ART)
