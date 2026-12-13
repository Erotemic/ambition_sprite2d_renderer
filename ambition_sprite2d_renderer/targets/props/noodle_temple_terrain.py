"""Food geology and monumental scenery for the Noodle Temple.

All contours are authored; no baked ground shadows. Openings are visual
transparency, not collision. Static formations use the ordinary prop contract.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from PIL import Image, ImageChops
from ...authoring.common_draw import Canvas
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve, clipped, contour_mask
from .noodle_restaurant import paint, oval, arc, stroke, INK, TEAL, GREEN
from .noodle_foodworks import p, box, registered, BRASS, STONE
from .noodle_dungeon import emblem, lantern
from .noodle_temple_architecture import (PASTA, TOAST, CHEESE, RICOTTA, SPINACH,
    TILE, FIZZ, FOAM, noodle, mouth, post)

CRUMB = ('#a0784c','#c8a06b','#e7c98e','#fff0c4')
CRUST = ('#78452d','#b16b36','#e1a254','#ffdb91')
SUGAR = ('#9f8674','#d0b8a2','#f0ddc5','#fff9e8')
MINT = ('#527e79','#80b9aa','#b9e4ce','#f2fff1')
AMBER = ('#a66d39','#d9a55b','#f4d391','#fff5cc')
ROSE = ('#925d70','#c88a9b','#edbdc6','#fff0e9')
SPRING = ('#526e69','#7d9a89','#b3c5a4','#e5e9c7')
WATER = ('#346e76','#63ada6','#a3d8bd','#e9f9d7')


def rock(c,pts,pal=CHEESE,seed=0):
    mask=paint(c,pts,pal,seed)
    d=Canvas(c.size,super_scale=c.s); rng=Random(seed)
    x0,y0=min(x for x,y in pts),min(y for x,y in pts)
    x1,y1=max(x for x,y in pts),max(y for x,y in pts)
    for _ in range(int((x1-x0)*(y1-y0)/100)):
        x=rng.uniform(x0,x1); y=rng.uniform(y0,y1); r=rng.uniform(.35,1.5)
        d.oval((x,y),r,r*.62,rng.choice((pal[0],pal[1],pal[3])),None,angle=rng.uniform(-75,75))
    clipped(c,d,mask)
    return mask


def sprig(c,x,y,seed=0,s=1):
    rng=Random(seed)
    for dx in (-7,-3,2,6):
        a=x+dx*s; b=y-rng.uniform(8,15)*s
        c.line([(x,y),(a,b)],GREEN[0],1.1*s)
        for f in (.45,.8):
            xx=x+(a-x)*f; yy=y+(b-y)*f
            c.oval((xx-2*s,yy-2*s),3.7*s,1.6*s,GREEN[2],GREEN[0],.45,angle=-38)
            c.oval((xx+2*s,yy-s),3.4*s,1.4*s,GREEN[1],GREEN[0],.45,angle=32)


def taper(c,points,w0,w1,pal=PASTA):
    path=curve(points); left=[];right=[]
    for i,(x,y) in enumerate(path):
        a=path[max(0,i-1)]; b=path[min(len(path)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; length=max(.001,(dx*dx+dy*dy)**.5)
        r=(w0+(w1-w0)*i/(len(path)-1))*.5
        left.append((x-dy*r/length,y+dx*r/length));right.append((x+dy*r/length,y-dx*r/length))
    c.poly(left+right[::-1],pal[2],pal[0],.8)
    c.line(left[1:-1],pal[1],1.15)
    c.line([(x+(a-x)*.55,y+(b-y)*.55) for (x,y),(a,b) in zip(path,right)],pal[3],max(.65,w0*.13))
    c.disk(path[-1],max(.6,w1/2-.2),pal[2],None)


def noodle_growth(c,kind='stalactite',wide=False):
    rng=Random(481 if wide else 201)
    sign=-1 if kind=='stalagmite' else 1
    x0,x1=(36,252) if wide else (78,210); y=49 if sign==1 else 218
    base=[(x0,y-10*sign),(x0+25,y-16*sign),(144,y-21*sign),(x1-22,y-11*sign),(x1,y-8*sign),
          (x1-6,y+12*sign),(x1-36,y+18*sign),(144,y+14*sign),(x0+12,y+16*sign)]
    rock(c,base,PASTA,45)
    n=31 if wide else 19
    for j in range(n):
        x=x0+7+(x1-x0-14)*j/(n-1)
        length=(42+90*sin(pi*j/(n-1))**.8)*rng.uniform(.55,1.1)
        k=rng.uniform(-14,14); w=rng.uniform(3.8,9.)
        pts=[(x,y),(x+k*.3,y+sign*length*.34),(x+k,y+sign*length*.70),(x+k*.8,y+sign*length)]
        if kind=='roots': pts[-1]=(x+k+rng.uniform(-20,20),pts[-1][1])
        taper(c,pts,w,2.8 if kind=='roots' else 1.1,PASTA if j%4 else TOAST)
        if kind=='roots' and j%3==0:
            a,b=pts[2]; taper(c,[(a,b),(a-12,b+sign*13),(a-16,b+sign*26)],4,1.)
    for i in range(7):
        a=x0+12+(x1-x0-24)*i/6
        noodle(c,curve([(a-6,y-3*sign),(a+2,y+8*sign),(a+13,y+2*sign)]),3.5)


def drapery(c):
    for j in range(3):
        a=45+64*j;b=a+64
        for i in range(10):
            off=2*i
            noodle(c,curve([(a+i*.5,48),(a+8+i*.6,83+off),(a+32,106+off*1.6),(b-7-i*.5,82+off),(b-i*.4,48)]),3.8)
        for k in range(5):
            x=a+18+7*k
            taper(c,[(x,110+sin(k*pi/4)*17),(x+2,148+k*3),(x-4,170+k*5)],4,2.)
    for x in (45,109,173,237): rock(c,[(x-12,38),(x+10,35),(x+16,48),(x+7,59),(x-9,55)],PASTA,10+x)


def clear_inside(c,points):
    c.image.putalpha(ImageChops.subtract(c.image.getchannel('A'),contour_mask(c,points)))


def tube_cavern(c,broken=False):
    x,y=95,155; end=219
    shell=[(x,y-63),(end,y-62)]+arc(end,y-13,36,49,-pi/2,pi/2,32)+[(x,y+63)]
    paint(c,shell,PASTA,5)
    for i in range(11):
        a=pi*i/10; yy=y-63*cos(a); ey=y-13-49*cos(a)
        pts=curve([(x+5,yy),(158,yy+(ey-yy)*.5+1),(end,ey)])
        c.line(pts,PASTA[0],1.3);c.line([(a,b-1.6) for a,b in pts],PASTA[3],1.1)
    oval(c,x,y,43,63,PASTA,7)
    c.oval((x,y),32,50,PASTA[0],PASTA[1],1.1)
    c.line(arc(x,y,38,57,pi,2*pi),PASTA[3],1.5)
    c.line(arc(x+3,y-4,29,47,0,pi),PASTA[3],1.1)
    clear_inside(c,arc(x+4,y-4,24,41,0,2*pi,64))
    if broken:
        clear_inside(c,[(x-5,y+38),(x+2,y+49),(x+15,y+42),(x+21,y+70),(x-14,y+70)])
        for xx,yy in ((x+29,y+63),(x+42,y+66),(x-10,y+70)):
            rock(c,[(xx-4,yy+2),(xx+1,yy-5),(xx+7,yy-1),(xx+6,yy+4)],PASTA,int(xx))


def natural_arch(c,kind='macaroni'):
    pal=CHEESE if kind=='cheese' else PASTA
    x,y=144,216; rx,ry=101,151; irx,iry=(57,83) if kind=='shell' else (63,113)
    outer=arc(x,y,rx,ry,pi,2*pi,96);inner=arc(x,y,irx,iry,pi,2*pi,72)
    if kind!='macaroni': outer=[(a+3*sin(i*1.7),b+3*cos(i*1.1)) for i,(a,b) in enumerate(outer)]
    for dx,dy in ((13,-9),(0,0)):
        pts=[(a+dx,b+dy) for a,b in outer+inner[::-1]]
        mask=rock(c,pts,pal,12+dx); layer=Canvas(c.size,super_scale=c.s)
        rng=Random(41)
        for i in range(1,22):
            t=pi+i*pi/22
            if kind=='macaroni' and i not in (4,11,18): continue
            a,b=x+dx+rx*cos(t),y+dy+ry*sin(t);u,v=x+dx+irx*cos(t),y+dy+iry*sin(t)
            if kind=='cheese':
                r=rng.uniform(3,8);xx,yy=(a+u)/2,(b+v)/2
                layer.oval((xx,yy),r,r*.85,pal[0],pal[1],1.2)
                layer.line(arc(xx,yy,r-.5,r*.85-.5,0,pi),pal[3],.9)
            else:
                path=curve([(a,b),((a+u)/2+2,(b+v)/2-2),(u,v)])
                layer.line(path,pal[0],2.2 if kind=='shell' else 1.3)
                layer.line([(a+1,b-1) for a,b in path],pal[3],1.3)
        if kind=='macaroni':
            for off in (8,15,23):
                path=arc(x+dx,y+dy,rx-off,ry-off,pi+.04,2*pi-.04,72)
                layer.line(path,pal[3] if off==15 else pal[1],2.4 if off==15 else 1.)
        clipped(c,layer,mask)
    stroke(c,inner,TOAST if kind=='shell' else pal,3.)
    clear_inside(c,arc(x,y,irx-3,iry-3,pi,2*pi,72)+[(x+irx-3,y+8),(x-irx+3,y+8)])
    for xx in (53,231):
        rock(c,[(xx-12,215),(xx-9,207),(xx+11,205),(xx+16,216),(xx+7,222),(xx-15,222)],pal,xx)
        if kind!='macaroni': sprig(c,xx,207,xx,.7)


def fusilli(c,tall=False):
    y=221; h=174 if tall else 108; x=144; turns=6 if tall else 4
    taper(c,[(x,y),(x-5,y-h*.45),(x+4,y-h)],28,16)
    for i in range(turns):
        a=y-h*i/turns;b=y-h*(i+1)/turns;w=32-9*i/turns
        pts=curve([(x-w,a-5),(x-9,a-4),(x+w,b+9),(x+w-4,b+1),(x+5,b-2),(x-w,b+8)],closed=True)
        paint(c,pts,PASTA,22+i)
        c.line(curve([(x-w+3,a-5),(x-8,a-7),(x+w-4,b+9)]),PASTA[3],2.)
        c.line(curve([(x-w+2,b+8),(x+7,b-2),(x+w-3,b+1)]),PASTA[0],1.2)
    for xx in (119,158,170): rock(c,[(xx-4,219),(xx,211),(xx+8,214),(xx+12,222),(xx-6,224)],PASTA,xx)


def reef(c):
    rng=Random(21)
    for j,(x,y,r,h) in enumerate(((69,215,16,75),(105,217,19,108),(146,219,24,144),(190,216,20,100),(218,222,15,63))):
        dx=rng.uniform(-15,15)
        paint(c,[(x-r,y),(x-r+dx,y-h),(x+r+dx,y-h),(x+r,y)],PASTA,j)
        for i in range(5):
            off=-r+3+i*(2*r-6)/4
            c.line([(x+off,y-2),(x+off+dx,y-h)],PASTA[1],1.)
            c.line([(x+off+dx+1,y-h+5),(x+off+1,y-2)],PASTA[3],.8)
        mouth(c,x+dx,y-h,r,r*.40,-10+j*4)
    for xx in (76,124,212): sprig(c,xx,222,xx,.9)


def strata(c,kind='lasagna',tall=False):
    x0,x1=39,230;depth=23;bottom=219;top=66 if tall else 126
    crown=[(x0,top+7),(x0+20,top-3),(x0+48,top+1),(x0+76,top-5),(x0+106,top),(x0+139,top-4),(x1,top+2)]
    right=[(x1,top+2),(x1-3,top+(bottom-top)*.32),(x1-9,top+(bottom-top)*.7),(x1-8,bottom)]
    left=[(x0+5,bottom),(x0+1,bottom-27),(x0+7,top+30),(x0,top+7)]
    face=crown+right[1:]+left
    shift=lambda a:(a[0]+depth,a[1]-11)
    pal=CRUMB if kind=='bread' else CHEESE
    side=right+[shift(a) for a in right[::-1]]
    side_mask=rock(c,side,pal,11)
    c.poly(side,pal[1],None)
    mask=rock(c,face,pal,9)
    layer=Canvas(c.size,super_scale=c.s); rng=Random(70)
    if kind=='lasagna':
        # Side strata are clipped to the side only and never paint over the front.
        d=Canvas(c.size,super_scale=c.s)
        for h in range(top+14,bottom+8,14):
            pts=[(x,h+1.6*sin(x*.10)+.7*sin(x*.31)) for x in range(x0-2,x1+3,2)]
            layer.line(pts,SPINACH[0],7.5);layer.line([(x,y-1) for x,y in pts],SPINACH[2],3.9)
            layer.line([(x,y-4) for x,y in pts],RICOTTA[2],4.2)
            layer.line([(x,y+5) for x,y in pts],PASTA[0],3.9)
            layer.line([(x,y+4) for x,y in pts],PASTA[3],1.3)
            d.line([(x1-18,h),(x1+depth+1,h-19)],SPINACH[1],4.5)
            d.line([(x1-18,h-4),(x1+depth+1,h-23)],RICOTTA[1],2.5)
        clipped(c,d,ImageChops.subtract(side_mask,mask))
    else:
        for _ in range(185 if tall else 106):
            x=rng.uniform(x0,x1);y=rng.uniform(top+8,bottom);r=rng.uniform(.8,4.7)
            layer.oval((x,y),r,r*rng.uniform(.35,.85),CRUMB[0],None,angle=rng.uniform(-40,40))
            layer.line(arc(x,y,r,max(.5,r*.55),0,pi),CRUMB[3],.65)
        for edge in (left,right):
            layer.line(edge,CRUST[0],9);layer.line(edge,CRUST[2],5)
    clipped(c,layer,mask)
    paint(c,crown+[shift(a) for a in crown[::-1]],CRUST if kind=='bread' else CHEESE,17)
    stroke(c,crown,CRUST if kind=='bread' else CHEESE,5)
    if kind=='bread':
        for x in (72,113,155,196):
            c.line([(x-10,top+3),(x+6,top-7)],CRUST[0],2.0)
            c.line([(x-9,top+2),(x+6,top-8)],CRUST[3],1.)
    else:
        for _ in range(38):
            x=rng.uniform(x0+10,x1-8);yy=top-rng.uniform(1,9)
            c.oval((x,yy),rng.uniform(.7,2.1),.8,rng.choice((CHEESE[3],TOAST[1],SPINACH[1])),None,angle=-15)


def cracker(c):
    for i in range(3):
        y=201-i*8;pts=[(53,y-5),(72,y-22),(239,y-22),(220,y),(55,y)]
        paint(c,pts,TOAST,i);c.line([(56,y-2),(219,y-2),(238,y-20)],TOAST[0],2.)
    pts=[(53,180),(75,162),(239,162),(218,180)];mask=paint(c,pts,CHEESE,3)
    d=Canvas(c.size,super_scale=c.s)
    for y in (165,173):
        for x in range(68,235,13): d.oval((x,y),1.4,.75,TOAST[0],None)
    clipped(c,d,mask)
    for x in (65,104,143,184,218): c.line([(x,180),(x+2,183),(x+1,186)],TOAST[0],1.)


def parmesan_crag(c):
    for j,(x,y,w,h) in enumerate(((76,220,43,82),(128,219,63,134),(200,222,46,77),(161,229,39,62))):
        pts=[(x-w/2,y-5),(x-w*.48,y-h*.58),(x-w*.20,y-h),(x+w*.29,y-h*.87),(x+w*.48,y-h*.23),(x+w*.42,y)]
        rock(c,pts,CHEESE,j+8);a=pts[2];b=(x+w*.12,y-h*.27)
        c.poly([a,pts[3],pts[4],pts[5],b],CHEESE[1],None);c.line([a,b,pts[5]],CHEESE[3],1.1)
    for i in range(13):
        x=52+14*i;y=226+(i%3)*2
        c.poly([(x-4,y),(x-1,y-6),(x+5,y-4),(x+6,y+2),(x-3,y+3)],CHEESE[2],CHEESE[0],.7)


def crystal(c,x,y,r,h,pal=SUGAR,tilt=0,seed=0):
    tip=(x+tilt,y-h);a=(x+tilt-r*.7,y-h+r*.85);b=(x+tilt+r*.65,y-h+r*.64)
    left=(x-r,y-4);right=(x+r,y-1);foot=(x+1,y+3);mid=(x+tilt*.8,y-h+r*1.45)
    paint(c,[left,a,tip,b,right,foot],pal,seed)
    c.poly([a,tip,mid,left],pal[2],None);c.poly([tip,b,right,foot,mid],pal[1],None)
    c.poly([a,mid,foot,left],pal[2],None)
    c.line([a,tip,b],pal[3],1.6);c.line([tip,mid,foot],pal[3],1.05);c.line([left,foot,right],pal[0],1.)
    rng=Random(seed+8)
    for _ in range(3):
        f=rng.uniform(.28,.77);xx=x+tilt*f;yy=y-h*f
        c.line([(xx-r*.38,yy+3),(xx+r*.12,yy-3)],pal[3],.8)


def sugar_cluster(c,pal=SUGAR,large=False):
    rng=Random(22)
    for i,(x,y,r,h,t) in enumerate(((100,214,17,74,-24),(176,217,20,93,26),(143,218,24,132,3),(76,220,14,51,-18),(206,224,13,51,16),(126,225,12,51,-9),(162,227,14,67,12))):
        if not large: h*=.65;r*=.81;t*=.7
        crystal(c,x,y,r,h,pal,t,i)
    for _ in range(15):
        x=rng.uniform(64,216);y=rng.uniform(224,231);r=rng.uniform(2,5)
        c.poly([(x-r,y),(x,y-r),(x+r,y-1),(x+r*.4,y+r*.55)],rng.choice(pal[1:]),pal[0],.55)


def sugar_ceiling(c):
    d=Canvas(c.size,super_scale=c.s);sugar_cluster(d,MINT,True)
    c.image.alpha_composite(d.image.transpose(Image.Transpose.FLIP_TOP_BOTTOM))


def sugar_geode(c):
    pts=[(60,188),(67,127),(104,82),(169,69),(220,99),(237,145),(225,198),(185,225),(115,226)]
    rock(c,pts,SPRING,2)
    paint(c,[(78,179),(84,132),(116,104),(169,92),(207,116),(218,150),(207,184),(176,206),(116,207)],SUGAR,3)
    c.poly([(96,172),(99,139),(126,116),(166,112),(193,131),(203,151),(190,176),(169,189),(127,190)],MINT[0],INK,1.)
    for i,(x,y,r,h,t) in enumerate(((117,190,10,31,-11),(138,196,12,48,-4),(161,198,13,62,4),(181,190,11,37,13),(199,177,8,24,9))): crystal(c,x,y,r,h,MINT,t,22+i)
    for i in range(8):
        t=pi+.25+i*(pi-.5)/7;a,b=144+54*cos(t),155+36*sin(t)
        c.poly([(a-3,b),(a+4,b),(a+3,b+10),(a,b+14)],SUGAR[2],SUGAR[0],.7)


def bubble(c,x,y,r):
    c.oval((x,y),r,r,None,(231,255,231,230),1.)
    c.line(arc(x,y,r*.72,r*.72,pi*1.03,pi*1.55,10),(255,255,238,235),.85)


def water_surface(c,x,y,rx,ry,active=True):
    d=Canvas(c.size,super_scale=c.s)
    d.oval((x,y),rx,ry,(96,181,159,177),WATER[0],1.)
    for i in range(3): d.line(arc(x,y+i*2,rx*(.91-i*.16),ry*(.85-i*.14),pi+.25,2*pi-.25,36),(224,250,219,195),.9)
    if active:
        rng=Random(7)
        for _ in range(29):
            t=rng.uniform(0,2*pi);rr=rng.uniform(.08,.83)
            a=x+rx*rr*cos(t);b=y+ry*rr*sin(t)
            d.oval((a,b),rng.uniform(1.3,3.1),rng.uniform(.7,1.7),None,(226,253,221,210),.75)
    c.image.alpha_composite(d.image)


def spring_pool(c,wide=False,active=True):
    x,y=144,190;rx,ry=(96,27) if wide else (67,22)
    pts=[(x+rx*(1+.035*sin(i*2.1))*cos(t),y+ry*(1+.055*cos(i*1.6))*sin(t)) for i,t in enumerate([2*pi*j/72 for j in range(73)])]
    rock(c,[(a,b+10) for a,b in pts],SPRING,12);rock(c,pts,SPRING,13)
    c.oval((x,y),rx-7,ry-5,WATER[0],None);water_surface(c,x,y-1,rx-10,ry-8,active)
    front=arc(x,y,rx-1,ry-1,0,pi,40)+arc(x,y-1,rx-9,ry-8,pi,0,40)
    c.poly(front,SPRING[1],SPRING[0],.9);c.line(arc(x,y-1,rx-8,ry-8,0,pi,40),SPRING[3],1.5)
    if active:
        for dx,dy,r in ((-27,-14,4),(-17,-29,3),(0,-40,4.8),(20,-22,3.5),(32,-36,2.6),(11,-54,2.1)): bubble(c,x+dx,y+dy,r)
        rng=Random(12)
        for _ in range(17): c.disk((x+rng.uniform(-rx*.68,rx*.68),y+rng.uniform(-4,8)),rng.uniform(.8,2.7),rng.choice((FOAM,FIZZ[2],FIZZ[3])),None)
    for xx in (x-rx+8,x+rx-7): sprig(c,xx,y+1,int(xx),.55)


def vent(c,active=False):
    x,y=144,202
    rock(c,[(75,211),(82,177),(111,156),(166,150),(203,173),(214,211),(180,226),(109,226)],SPRING,8)
    c.oval((x,y-19),48,20,SPRING[0],INK,1.1);water_surface(c,x,y-19,40,14,active)
    c.line(arc(x,y-19,47,19,0,pi),SPRING[3],2.1)
    if active:
        rng=Random(19);d=Canvas(c.size,super_scale=c.s)
        for _ in range(10):
            a=x+rng.uniform(-17,17);hh=rng.uniform(60,124)
            pts=curve([(a,y-21),(a+rng.uniform(-14,14),y-55),(a+rng.uniform(-20,20),y-21-hh)])
            d.line(pts,(146,222,190,124),rng.uniform(3,6));d.line(pts,(228,255,218,170),1.)
        c.image.alpha_composite(d.image)
        for _ in range(24): bubble(c,x+rng.uniform(-38,38),y-rng.uniform(18,133),rng.uniform(1.4,4.3))
        for _ in range(27): c.disk((x+rng.uniform(-31,31),y-14+rng.uniform(-7,5)),rng.uniform(1,3.6),rng.choice((FOAM,FIZZ[2],FIZZ[3])),None)


def cascade(c):
    rock(c,[(61,216),(59,98),(85,79),(96,47),(159,38),(203,60),(221,103),(213,213),(180,229),(94,228)],SPRING,22)
    for y in range(82,210,19): c.line(curve([(70,y),(102,y-6),(146,y+2),(205,y-3)]),SPRING[0],1.4)
    for x,y in ((87,88),(187,75),(207,144)): sprig(c,x,y,int(x),.9)
    c.oval((144,72),35,12,WATER[0],INK,1.);water_surface(c,144,71,28,8)
    d=Canvas(c.size,super_scale=c.s);rng=Random(3)
    for i in range(10):
        x=121+i*5.1;pts=curve([(x,75),(x+rng.uniform(-4,4),112),(x+rng.uniform(-6,6),163),(x+rng.uniform(-3,3),201)])
        d.line(pts,(94,186,168,185),7);d.line([(a-1,b) for a,b in pts],(222,253,218,190),1.2)
    c.image.alpha_composite(d.image)
    for _ in range(30): bubble(c,rng.uniform(115,172),rng.uniform(80,198),rng.uniform(1.,2.5))
    water_surface(c,144,207,68,16);c.line(arc(144,208,70,19,0,pi),SPRING[3],2.2)
    for _ in range(25): c.disk((144+rng.uniform(-43,43),207+rng.uniform(-4,4)),rng.uniform(1.,3.2),rng.choice((FOAM,FIZZ[2],FIZZ[3])),None)


def terraces(c):
    # A continuous mineral bank supports all three pools. Render the rear
    # slope first, then the descending basins from back to front.
    base=[(44,225),(50,196),(80,177),(94,142),(135,127),(148,110),
          (185,101),(226,107),(238,140),(222,171),(219,202),(196,229),(94,238)]
    mask=rock(c,base,SPRING,81)
    d=Canvas(c.size,super_scale=c.s)
    for y in range(124,237,14):
        pts=curve([(48,y+4),(92,y-3),(144,y+1),(189,y-5),(237,y)])
        d.line(pts,SPRING[0],1.2);d.line([(x,y-1) for x,y in pts],SPRING[3],.7)
    clipped(c,d,mask)
    for x,y,rx,ry in ((183,118,48,16),(146,163,65,19),(119,207,75,23)):
        pts=arc(x,y,rx,ry,0,2*pi,48)
        rock(c,[(a,b+13) for a,b in pts],SPRING,int(y));rock(c,pts,SPRING,int(y)+1)
        c.oval((x,y),rx-5,ry-4,WATER[0],None);water_surface(c,x,y,rx-7,ry-5)
        c.line(arc(x,y,rx-5,ry-4,0,pi),SPRING[3],1.6)
        for a,b in ((x-rx+8,y-3),(x+rx-7,y-3)): sprig(c,a,b,int(a),.48)
    for x,y in ((160,141),(127,185)):
        d=Canvas(c.size,super_scale=c.s)
        for i in range(6):
            xx=x+i*3;d.line(curve([(xx,y-8),(xx-4,y),(xx-7,y+11)]),(161,224,191,170),4)
        c.image.alpha_composite(d.image)
        for i in range(5): bubble(c,x-4+i*4,y+9+(i%2)*3,1.6)


def foam_bank(c):
    rng=Random(72)
    for _ in range(56):
        x=rng.uniform(70,218);f=1-abs(x-144)/76;y=216-rng.uniform(0,24)*f;r=rng.uniform(3,9)
        c.oval((x,y),r,r*.68,rng.choice((FIZZ[2],FOAM,FIZZ[3])),FIZZ[1],.65)
        c.oval((x-r*.26,y-r*.23),r*.29,r*.19,'#fffdf0',None)
    for dx,dy,r in ((-20,-31,5),(0,-46,3),(28,-35,4)): bubble(c,144+dx,216+dy,r)


def entry(c):
    for x in (-90,90):
        post(c,x,14,151);box(c,x-20,x+20,4,41,0,10,STONE)
    a,b=p(0,16,144);out=arc(a,b,100,60,pi,2*pi,64);inn=arc(a,b,76,43,pi,2*pi,64)
    paint(c,out+inn[::-1],TILE,12)
    for i in range(13):
        t=pi+i*pi/12;c.line([(a+100*cos(t),b+60*sin(t)),(a+76*cos(t),b+43*sin(t))],STONE[0],1.3)
    noodle(c,out,4.);noodle(c,inn,3.2);emblem(c,a,b-52,10)
    for x in (-90,90): lantern(c,*p(x,1,105))
    for xx,yy in ((71,210),(225,210)): sprig(c,xx,yy,xx,.9)


def spiral_column(c):
    post(c,0,12,202,False)
    for j in range(7):
        h=34+j*21;noodle(c,curve([p(-10,8,h+11),p(-6,3,h+10),p(1,1,h+4),p(10,8,h)]),5.3)
    emblem(c,*p(0,3,192),6)


def relief(c,variant='wheat'):
    box(c,-75,75,3,18,0,91,TILE);box(c,-79,79,0,20,0,7,BRASS);box(c,-79,79,0,20,84,92,BRASS)
    for x in (-65,65): box(c,x-3,x+3,1,19,8,84,BRASS)
    a,b=p(0,0,46);c.oval((a,b),43,31,TILE[0],BRASS[1],1.4);c.line(arc(a,b,41,29,0,pi),TILE[3],1.)
    if variant=='wheat':
        for dx in (-20,0,20):
            noodle(c,curve([(a+dx,b+19),(a+dx+4,b),(a+dx-1,b-20)]),2.2)
            for i in range(5):
                for s in (-1,1): c.oval((a+dx+4*s,b+8-i*5),4.8,2.5,CHEESE[2],CHEESE[0],.65,angle=s*38)
    else:
        for i in range(5): noodle(c,curve([(a-29,b-8+i*4),(a-15,b-13+i*4),(a,b-5+i*4),(a+15,b-12+i*4),(a+29,b-8+i*4)]),2.3)
        stroke(c,arc(a,b+6,31,17,0,pi),CHEESE,3.5)
    for x in (-55,55): emblem(c,*p(x,0,46),5)


GROUPS=(
    ((160,192),'food',(('spaghetti_stalactites',noodle_growth),)),
    ((248,192),'food',(('spaghetti_stalactite_bank',partial(noodle_growth,wide=True)),)),
    ((160,192),'food',(('spaghetti_stalagmites',partial(noodle_growth,kind='stalagmite')),)),
    ((264,192),'food',(('tangled_noodle_roots',partial(noodle_growth,kind='roots',wide=True)),)),
    ((240,176),'food',(('wild_noodle_drapery',drapery),)),
    ((248,156),'food',(('rigatoni_cavern',tube_cavern),('rigatoni_cavern_broken',partial(tube_cavern,broken=True)))),
    ((248,192),'food',(('natural_macaroni_arch',natural_arch),)),
    ((248,192),'food',(('conchiglie_cavern',partial(natural_arch,kind='shell')),)),
    ((100,140),'food',(('fusilli_spire',fusilli),)),
    ((100,208),'food',(('fusilli_spire_tall',partial(fusilli,tall=True)),)),
    ((208,176),'food',(('rigatoni_reef',reef),)),
    ((240,184),'food',(('white_lasagna_cliff',partial(strata,tall=True)),)),
    ((240,128),'food',(('white_lasagna_ledge',strata),)),
    ((240,184),'food',(('bread_crust_cliff',partial(strata,kind='bread',tall=True)),)),
    ((240,128),'food',(('bread_crust_ledge',partial(strata,kind='bread')),)),
    ((204,64),'food',(('cracker_ledge',cracker),)),
    ((204,164),'food',(('parmesan_crag',parmesan_crag),)),
    ((248,192),'food',(('cheese_natural_arch',partial(natural_arch,kind='cheese')),)),
    ((200,168),'food',(('sugar_crystal_cluster',partial(sugar_cluster,large=True)),)),
    ((184,116),'food',(('amber_sugar_cluster',partial(sugar_cluster,pal=AMBER)),)),
    ((200,168),'food',(('mint_sugar_cluster',partial(sugar_cluster,pal=MINT,large=True)),)),
    ((184,116),'food',(('rose_sugar_cluster',partial(sugar_cluster,pal=ROSE)),)),
    ((200,168),'food',(('hanging_sugar_crystals',sugar_ceiling),)),
    ((196,180),'stone',(('sugar_geode',sugar_geode),)),
    ((160,112),'stone',(('soda_pool_quiet',partial(spring_pool,active=False)),('soda_pool_fizzy',spring_pool))),
    ((216,112),'stone',(('soda_pool_wide',partial(spring_pool,wide=True)),)),
    ((160,192),'stone',(('soda_vent_quiet',vent),('soda_vent_fizzing',partial(vent,active=True)))),
    ((188,216),'stone',(('soda_cascade',cascade),)),
    ((224,168),'stone',(('soda_spring_terraces',terraces),)),
    ((176,80),'food',(('soda_foam_bank',foam_bank),)),
    ((256,240),'stone',(('grand_gateway',entry),)),
    ((64,232),'stone',(('spiral_column',spiral_column),)),
    ((184,120),'stone',(('wheat_relief',relief),('noodle_bowl_relief',partial(relief,variant='bowl')))),
)
ART={}
for size,material,variants in GROUPS:
    peers=tuple(draw for _,draw in variants)
    for name,draw in variants:
        ART['noodle_terrain_'+name]=registered(size,draw,peers,material)
# Flat elevation revisions preserve the existing target IDs and logical frames.
from ._noodle_flat_art import revise as _revise_flat
_revise_flat(ART)
TARGETS=targets(ART)
