"""Frontal Western moon scenery: plateau towns, low desert and suspended rail.

All profiles are XY elevations. The scene composer supplies world depth and
perspective. No horizontal floor/pond meshes or projected platform tops.
"""
from functools import partial
from math import cos, pi, sin
from random import Random

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import clipped, contour_mask

INK = '#47352f'
WOOD = '#79543b'
WOOD_L = '#c99d68'
IRON = '#555e60'
IRON_L = '#9ba49b'
RUST = '#a76345'


def rect(c, x0, y0, x1, y1, color, edge=None, width=1):
    c.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],color,edge,width)


def rock_face(c, profile, seed, palette):
    """Clipped bedding and erosion ink inside an irregular front elevation."""
    w,h=c.size; rng=Random(seed); bottom=h-14
    shape=profile+[(profile[-1][0],bottom),(profile[0][0],bottom)]
    c.poly(shape,palette[2],None)
    d=Canvas(c.size,super_scale=c.s)
    y=12; j=0
    while y<bottom:
        thick=rng.uniform(13,54); phase=rng.uniform(0,6)
        p=[(8+i*(w-16)/80,y+3.3*sin(i*.17+phase)+1.4*sin(i*.59+phase)) for i in range(81)]
        q=[(x,yy+thick+2*sin(i*.31+phase)) for i,(x,yy) in enumerate(p)]
        d.poly(p+q[::-1],palette[j%len(palette)],None)
        d.line(p,palette[0],.8)
        for _ in range(max(3,int(w/125))):
            x=rng.uniform(15,w-40); yy=y+rng.uniform(4,thick); span=rng.uniform(8,55)
            d.line([(x+span*i/6,yy+sin(i*.84+phase)*.8) for i in range(7)],rng.choice(palette),.9)
        y+=thick; j+=1
    # Fissure networks and broad rain-cut channels: no side faces.
    for j in range(max(3,w//145)):
        x=rng.uniform(25,w-25); y=rng.uniform(55,h*.62)
        path=[]; drift=rng.uniform(-35,35)
        for k in range(18):
            t=k/17; path.append((x+drift*t+7*sin(t*8+j)+2*sin(t*23),y+(bottom-y)*t))
        width=rng.uniform(10,33)
        a=[(x-width*(.2+.8*i/17),y) for i,(x,y) in enumerate(path)]
        b=[(x+width*.26*(.4+.6*i/17),y) for i,(x,y) in enumerate(path)]
        d.poly(a+b[::-1],(74,40,35,44),None)
        d.line(path,(92,54,42,100),1.7)
        for k in (4,9,13):
            x,y=path[k]; dx=rng.choice((-1,1))*rng.uniform(10,30)
            d.line([(x,y),(x+dx*.45,y+7),(x+dx*.7,y+22),(x+dx,y+30)],(95,57,42,120),1.25)
    # Tiny pits and bedding flakes, not uniform repeated tile borders.
    for _ in range(w*h//380):
        x=rng.uniform(15,w-15); y=rng.uniform(15,bottom-3)
        length=rng.uniform(1.2,6.5)
        d.line([(x,y),(x+length,y+rng.uniform(-.6,.7))],rng.choice(palette),rng.uniform(.6,1.25))
    clipped(c,d,contour_mask(c,shape))
    c.line(profile,palette[-1],1.4)


SANDSTONE=('#87513f','#b77150','#c68a5b','#daa16d','#ad644b','#e5ba85','#bb8059')
PALE=('#97745c','#c1a07a','#d2ad81','#e2c499','#b38e69','#ecd1a5','#c9a579')

# Plateau summit y=90, with explicit flat walk segment from x=36 to x=780.
# The steep edge has secondary ledges cut by erosion, not a series of steps.
PLATEAU_PROFILE=[(16,90),(36,90),(780,90),(813,96),(828,121),(825,159),
                 (851,188),(847,230),(868,247),(868,263),(839,263),
                 (842,285),(875,317),(876,364),(891,397),(879,430),
                 (901,472),(903,522),(920,550),(925,603),(948,650),
                 (962,709),(982,765),(994,842)]


def plateau(c, reverse=False, pale=False):
    w,h=c.size
    profile=PLATEAU_PROFILE
    if reverse: profile=[(w-x,y) for x,y in reversed(profile)]
    rock_face(c,profile,142 if not pale else 306,PALE if pale else SANDSTONE)
    # Resistant caprock lip, at the same elevation as the settlement.
    x0,x1=(w-780,w-36) if reverse else (36,780)
    c.line([(x0,90),(x1,90)],'#f0c99b',2)
    rng=Random(255)
    for _ in range(34):
        x=rng.uniform(x0+3,x1-4); y=94+rng.uniform(0,4)
        c.line([(x,y),(x-2,y+5),(x+3,y+9)],'#8e5e44',.9)


def low_ground(c, kind):
    w,h=c.size; rng=Random(772+len(kind));
    if kind=='hardpan':
        top=[(12,35),(140,35),(230,33),(355,35),(560,35),(675,32),(824,35),(988,35),(w-12,35)]
        pal=('#9a795c','#b89168','#c9aa7c','#d5b789','#a78a68','#dec497','#bfa078')
    elif kind=='wash':
        top=[(12,25),(167,25),(226,45),(260,77),(307,89),(430,89),
             (484,76),(527,45),(590,31),(720,31),(w-12,31)]
        pal=('#8c644a','#bc956d','#c6a279','#d5b68a','#ac845e','#e2c399','#b98c65')
    elif kind=='oasis':
        top=[(12,30),(190,30),(245,38),(290,67),(332,100),(690,100),
             (730,72),(762,43),(820,30),(w-12,30)]
        pal=('#8e7457','#b09a70','#c1ac82','#d0bc8e','#9d9065','#e0cda0','#b0a07b')
    else:
        top=[(12,83),(92,64),(184,49),(260,37),(332,42),(450,28),(580,46),(695,66),(w-12,82)]
        pal=('#76533f','#966c4c','#b3875d','#c09665','#926748','#d0ab77','#ac7f56')
    rock_face(c,top,551+len(kind),pal)
    # Frontal dried mud crust / small embedded stones at the walk line.
    for (a,y),(b,v) in zip(top,top[1:]):
        for k in range(max(1,int((b-a)//20))):
            t=rng.random(); x=a+(b-a)*t; yy=y+(v-y)*t
            r=rng.uniform(2,7)
            c.poly([(x-r,yy+6),(x,yy+2),(x+r,yy+5),(x+r*.8,yy+9),(x-r*.5,yy+9)],rng.choice(pal),None)
    if kind=='hardpan':
        for x in range(35,w-25,29):
            y=35+rng.uniform(5,13)
            c.line([(x-8,y),(x,y+3),(x+4,y+10),(x+14,y+13)],'#8f775c',.8)
    if kind=='oasis':
        c.line([(290,67),(332,100),(690,100),(730,72)],'#6f7654',4)
        c.line([(292,70),(332,103),(690,103),(728,75)],'#8a8661',2)


def boulder(c, kind):
    w,h=c.size; rng=Random(371+kind)
    shapes=(
        [(12,h-14),(21,h*.60),(50,h*.30),(91,h*.18),(134,h*.24),(159,h*.44),(175,h*.72),(w-13,h-14)],
        [(12,h-14),(29,h*.70),(70,h*.63),(86,h*.24),(116,h*.20),(144,h*.35),(161,h*.70),(w-13,h-14)],
        [(12,h-14),(32,h*.44),(82,h*.48),(110,h*.32),(144,h*.40),(177,h*.78),(w-13,h-14)],
    )
    rock_face(c,shapes[kind],98+kind, SANDSTONE if kind!=1 else PALE)
    for _ in range(19):
        x=rng.uniform(17,w-18); y=h-17; r=rng.uniform(1.4,4)
        c.poly([(x-r,y),(x,y-r),(x+r,y),(x+r*.4,y+2)],'#b48c61',None)


def shrub(c, kind):
    w,h=c.size; rng=Random(271+kind); base=h-12
    center=w*.5
    colors=('#566b58','#74866a','#a4ac7c','#394f45')
    if kind==0:  # cholla, branches with pale needles
        stems=[[(center,base),(center-6,base-32),(center+3,base-72),(center-2,base-104)],
               [(center-5,base-34),(center-30,base-56),(center-40,base-82)],
               [(center+1,base-62),(center+25,base-74),(center+37,base-105)],
               [(center-3,base-18),(center+24,base-32),(center+30,base-51)]]
        for path in stems:
            c.line(path,'#5b6550',11);c.line([(x-1,y) for x,y in path],'#a1aa76',5)
            for (a,b),(x,y) in zip(path,path[1:]):
                for k in range(1,5):
                    t=k/5; px=a+(x-a)*t;py=b+(y-b)*t
                    for dx in (-1,1): c.line([(px,py),(px+dx*7,py-3)],'#dbcc99',.7)
    elif kind==1:  # prickly pear, overlapping paddle silhouettes
        pads=[(center-19,base-17,16,25,-28),(center+6,base-30,18,32,10),
              (center+30,base-27,15,24,35),(center-34,base-49,14,24,-28),
              (center+11,base-70,17,27,12),(center+39,base-56,13,22,30),
              (center-3,base-8,19,10,0)]
        for x,y,rx,ry,a in pads:
            c.oval((x,y),rx,ry,rng.choice(colors[:3]),colors[3],1.5,angle=a)
            c.line([(x-rx*.35,y+ry*.3),(x-rx*.25,y-ry*.45)],'#a4b589',1.1)
            for _ in range(16):
                px=x+rng.uniform(-rx*.6,rx*.6);py=y+rng.uniform(-ry*.65,ry*.65)
                c.disk((px,py),.9,'#d4cb9d',None)
        for x,y in ((center+10,base-95),(center-38,base-69)):
            c.oval((x,y),5,7,'#b76352','#6c5849',.8)
    elif kind==2: # ocotillo, thin red-tipped stems
        for i in range(13):
            dx=rng.uniform(-w*.38,w*.38); length=rng.uniform(h*.45,h*.85)
            p=[(center+rng.uniform(-4,4),base),(center+dx*.5,base-length*.48),(center+dx,base-length)]
            c.line(p,'#68563e',1.8)
            for k in range(1,12):
                t=k/13;x=center+dx*t;y=base-length*t
                c.line([(x,y),(x+(-1)**k*3.6,y-3.4)],'#83916b',1.1)
            x,y=p[-1];c.oval((x,y-3),2.6,5.3,'#c66d50',None)
    elif kind==3: # low desert bush, woody branches under leaf clusters
        for i in range(22):
            x=center+rng.uniform(-w*.37,w*.37);y=base-rng.uniform(h*.18,h*.69)
            c.line([(center,base),(center+(x-center)*.5,y+12),(x,y)],'#63533d',rng.uniform(1,2.2))
            for k in range(7):
                px=x+rng.uniform(-8,8);py=y+rng.uniform(-7,6)
                c.oval((px,py),rng.uniform(2,5.7),rng.uniform(1.6,3.3),rng.choice(colors),None,angle=rng.uniform(-40,40))
    elif kind==4: # dry grass, heterogeneous stalks
        for i in range(33):
            x=center+rng.uniform(-w*.40,w*.40);y=base-rng.uniform(h*.18,h*.76)
            start=(center+rng.uniform(-9,9),base)
            c.line([start,((x+start[0])*.5,y+14),(x,y)],rng.choice(('#b99b65','#d1b27b','#846f4b','#e0c18b')),rng.uniform(.8,1.8))
            if i%3==0:c.oval((x,y),1.8,4.4,'#b99259',None,angle=25)
    elif kind==5: # tangled dead brush, roots and broken branches
        for i in range(17):
            x=center+rng.uniform(-w*.38,w*.38);y=base-rng.uniform(h*.16,h*.74)
            mid=(center+(x-center)*.58,(base+y)*.5)
            c.line([(center+rng.uniform(-8,8),base),mid,(x,y)],rng.choice(('#7b6349','#9d805d','#be9c6c')),rng.uniform(1,2.7))
            c.line([mid,(x+rng.uniform(-9,9),y+7)],'#b59a75',.9)
    else: # barrel cactus
        x=center;y=base-28
        c.oval((x,y),w*.27,31,'#70845f','#405746',1.5)
        for i in range(-3,4):
            xx=x+i*w*.065
            c.line([(x+i*2,y-30),(xx,y-15),(xx,y+14),(x+i*2,y+30)],'#415d4b',1.7)
            for k in range(5):
                yy=y-16+k*9;c.line([(xx-3,yy-2),(xx+3,yy+2)],'#c3c79a',.8)
        for i in range(5):c.oval((x-9+i*4,y-31),3.2,4.2,'#d5ae56',None)


def saguaro(c):
    """Tall segmented cactus with asymmetric arms and rib highlights."""
    w,h=c.size;x=w*.52;base=h-21
    branches=[([(x,base),(x-2,base-104),(x+2,28)],27),
              ([(x-5,base-75),(x-30,base-90),(x-32,base-144)],18),
              ([(x+5,base-112),(x+28,base-129),(x+29,base-168)],16)]
    for pts,width in branches:
        c.line(pts,'#405548',width+3);c.line(pts,'#758967',width)
        c.line([(a-width*.18,b) for a,b in pts],'#a0ac79',max(2,width*.19))
        c.line([(a+width*.24,b) for a,b in pts],'#526c54',max(2,width*.14))
        for a,b in zip(pts,pts[1:]):
            for j in range(1,8):
                t=j/8;px=a[0]+t*(b[0]-a[0]);py=a[1]+t*(b[1]-a[1]);c.line([(px+width*.25,py),(px+width*.46,py-2)],'#c6c49a',.8)
    for i in range(4):c.disk((x-7+i*4,28+rng_offset(i)),3,'#c9b26b',None)


def rng_offset(i):
    return (0,2,-1,1)[i%4]


def tumbleweed(c):
    w,h=c.size;cx=w*.5;cy=h*.48;rng=Random(335)
    for i in range(40):
        a=rng.uniform(0,2*pi);b=a+rng.uniform(.75,2.3)
        rx=rng.uniform(22,37);ry=rng.uniform(18,27)
        p=[(cx+rx*cos(a),cy+ry*sin(a)),(cx+rng.uniform(-15,15),cy+rng.uniform(-10,10)),(cx+rx*cos(b),cy+ry*sin(b))]
        c.line(p,rng.choice(('#846c4d','#b79864','#d0b380','#a08859')),rng.uniform(.8,1.8))
    c.line([(cx-15,cy+24),(cx,cy+30),(cx+13,cy+24)],'#846b4e',1.3)


def palm(c, kind):
    w,h=c.size;rng=Random(655+kind);base=h-14
    x=w*.5; top=52 if kind==0 else 64; lean=(-21 if kind==0 else 24)
    trunk=[(x,base),(x+lean*.26,base*.72),(x+lean*.72,base*.4),(x+lean,top+14)]
    c.line(trunk,'#705b43',16);c.line([(a-3,b) for a,b in trunk],'#b09767',6)
    for y in range(top+23,base-6,12):
        t=(base-y)/(base-top-14);xx=x+lean*t
        c.line([(xx-7,y+3),(xx+6,y-2)],'#66563e',1.6)
    cx=x+lean;cy=top+10
    # Broad curved fronds with irregular paired leaflets. Keep the silhouette
    # leafy rather than reducing the crown to two thin fans.
    for i in range(15):
        side=-1 if i%2 else 1;length=rng.uniform(w*.22,w*.32)
        rise=rng.uniform(-35,28);droop=rng.uniform(12,45)
        pts=[]
        for j in range(19):
            t=j/18;pts.append((cx+side*length*t,cy+rise*t-24*sin(pi*t)+droop*t*t))
        c.line(pts,'#4c694c',3)
        for j in range(2,17):
            t=j/18;px,py=pts[j];spread=sin(pi*t)**.58*rng.uniform(11,21)
            for sign in (-1,1):
                end=(px+side*(7+spread*.45),py+sign*spread)
                c.poly([(px-side*3,py),(px+side*3,py+sign*3),end,(px+side*6,py+sign*spread*.35)],rng.choice(('#486647','#657f50','#82995c','#9baa70','#3d6048')),None)
        c.line(pts,'#80935f',1.05)
    for dx in (-9,0,9):c.disk((cx+dx,cy+13),5,'#8d7043',None)


def reeds(c):
    w,h=c.size;rng=Random(923);base=h-12
    for i in range(27):
        x=rng.uniform(15,w-15); y=base-rng.uniform(h*.25,h*.77);b=w*.5+(x-w*.5)*.6
        c.line([(b,base),((x+b)*.5,y+17),(x,y)],rng.choice(('#536d4e','#81965d','#a1b47a')),rng.uniform(1.2,2.8))
        if i%4==0:c.oval((x,y),2.7,8.2,'#826846',None,angle=rng.uniform(-15,15))


def pool(c):
    """Water exactly follows the oasis bank notch, with no projected top."""
    top=64;bottom=100
    left=245+45*(top-38)/29;right=762-32*(top-43)/29
    shape=[(left,top),(right,top),(730,72),(690,100),(332,100),(290,67)]
    c.poly(shape,'#397f85',None);d=Canvas(c.size,super_scale=c.s)
    rng=Random(81)
    for j in range(8):
        y=top+j*(bottom-top)/8
        pts=[(left+i*(right-left)/64,y+.8*sin(i*.33+j)) for i in range(65)]
        d.poly(pts+[(x,y+3) for x,y in pts[::-1]],('#4f9c9c','#3b898f','#337680','#64b1ad')[j%4],None)
    for _ in range(55):
        x=rng.uniform(left+6,right-16);y=rng.uniform(top+2,bottom-2);l=rng.uniform(5,36)
        d.line([(x,y),(min(right-2,x+l),y+.25*sin(x))],rng.choice(('#76b7ad','#3e8a8a','#a0cfc3')),rng.uniform(.7,1.4))
    clipped(c,d,contour_mask(c,shape));c.line([(left+1,top+.8),(right-1,top+.8)],'#b3dfc9',1.5)


def spring_rock(c):
    w,h=c.size
    rock_face(c,[(12,h-14),(28,h*.53),(61,h*.31),(124,h*.27),(166,h*.18),(224,h*.22),
                 (270,h*.35),(284,h*.62),(w-12,h-14)],700,PALE)
    # A damp fissure and narrow seep. This is a front-facing water ribbon.
    c.line([(202,90),(187,120),(192,150),(184,183),(187,h-17)],'#7c8163',13)
    c.line([(202,90),(187,120),(192,150),(184,183),(187,h-17)],'#5f9e9b',5.5)
    c.line([(200,91),(185,120),(190,150),(182,183),(185,h-17)],'#bad9bf',1.5)


def shack(c, kind):
    w,h=c.size; ground=h-14;rng=Random(128+kind)
    x0,x1=18,w-18; roof=30 if kind==0 else 48
    color=('#9b6146','#737d75','#b28a60')[kind]
    rect(c,x0,roof,x1,ground,color,INK,1.6)
    for y in range(roof+8,ground,11):
        c.line([(x0+2,y),(x1-2,y)],'#654d3c',.85)
        c.line([(x0+2,y+1.6),(x1-2,y+1.6)],'#beaa85',.65)
    for _ in range(34):
        x=rng.uniform(x0+5,x1-7);y=rng.uniform(roof+3,ground-3)
        c.line([(x,y),(min(x1-3,x+12),y)],'#b49571',.75)
    if kind==2:
        c.poly([(11,roof),(w*.5,14),(w-11,roof)],'#795e4c',INK,1.8)
        c.line([(14,roof-2),(w*.5,14),(w-14,roof-2)],'#d1b88b',2)
    else:
        rect(c,12,roof-8,w-12,roof+4,'#795b43',INK,1.2)
        rect(c,15,roof-8,w-15,roof-4,'#d1b48a')
        if kind==0:rect(c,w*.25,14,w*.75,roof-7,color,INK,1.4)
    for x in (x0+5,x1-5):rect(c,x-2,roof+5,x+2,ground,'#ccb68d')
    dx=w*.55;rect(c,dx-14,ground-45,dx+14,ground,'#463c34','#bfa986',2)
    rect(c,x0+17,ground-51,x0+44,ground-29,'#334e53','#dac39a',2)
    c.line([(x0+30,ground-50),(x0+30,ground-30)],'#c6af83',1.5)
    if kind==1:
        rect(c,dx+24,ground-44,dx+48,ground-24,'#465759','#d1ba90',1.8)
    c.line([(x0,ground),(x1,ground)],'#dbb988',1.4)


def tower(c):
    w,h=c.size;g=h-14
    for x in (38,w-38):
        c.line([(x,g),(x+(-1 if x>w/2 else 1)*11,65)],INK,7)
        c.line([(x-1,g),(x+(-1 if x>w/2 else 1)*11-1,65)],WOOD_L,2)
    for y in (108,166):
        c.line([(44,y),(w-44,y+55)],WOOD,5);c.line([(w-44,y),(44,y+55)],WOOD,5)
    rect(c,25,26,w-25,94,'#8a795b',INK,1.8)
    for x in range(30,w-28,11):c.line([(x,29),(x,92)],'#665d49',.9)
    for y in (35,82):rect(c,23,y,w-23,y+5,IRON,INK,1)
    c.poly([(19,26),(w/2,12),(w-19,26)],'#666b64',INK,1.5)
    c.line([(w-33,94),(w-33,g)],'#626862',3)


def steel_beam(c,a,b,width=7):
    c.line([a,b],INK,width+2);c.line([a,b],IRON,width)
    c.line([(a[0]-.9,a[1]-.9),(b[0]-.9,b[1]-.9)],IRON_L,1.2)


def rail_span(c):
    w,h=c.size;left=14;right=w-14;top=20;lower=103
    # Railhead and deep through-girder, entirely in elevation.
    rect(c,left,top,right,top+13,IRON,INK,1.8)
    c.line([(left,top),(right,top)],'#d1c29e',2)
    for x in range(left+10,right-4,25):rect(c,x,top+13,x+10,top+21,WOOD,INK,.8)
    rect(c,left,top+22,right,top+37,RUST,INK,1.5)
    for x in range(left+15,right-10,27):c.bolt((x,top+29),1.6,IRON_L)
    steel_beam(c,(left,lower),(right,lower),10)
    count=12; step=(right-left)/count
    for i in range(count+1):
        x=left+step*i; steel_beam(c,(x,top+37),(x,lower),6)
        if i<count:
            steel_beam(c,(x,top+37 if i%2==0 else lower),(x+step,lower if i%2==0 else top+37),7)
        c.bolt((x,lower),3,IRON_L)
    for x in (left+step*3,left+step*7,left+step*10):
        rect(c,x-11,lower-8,x+11,lower+9,'#a06a48',INK,1.3)
        c.bolt((x,lower),3,'#d4c29c')


def freight(c):
    w,h=c.size;ground=h-14
    for x in (40,w-40):
        c.disk((x,ground-12),12,INK,None);c.disk((x,ground-12),8,IRON,'#a79d83',1.3);c.disk((x,ground-12),3,RUST,None)
    rect(c,14,ground-70,w-14,ground-25,'#80765f',INK,1.5)
    for y in range(ground-66,ground-24,9):c.line([(17,y),(w-17,y)],'#51483d',1.1)
    for x in range(25,w-20,40):rect(c,x,ground-72,x+5,ground-23,IRON,INK,.8)
    rect(c,12,ground-76,w-12,ground-68,RUST,INK,1.4)
    rect(c,14,ground-27,w-14,ground-20,IRON,INK,1)
    c.line([(9,ground-22),(w-9,ground-22)],WOOD_L,1.3)
    rng=Random(435)
    for i in range(13):
        x=rng.uniform(25,w-26);y=ground-78-rng.uniform(0,9);r=rng.uniform(6,12)
        c.poly([(x-r,y+5),(x-r*.25,y-r*.8),(x+r*.4,y-r*.4),(x+r,y+5)],'#8a765f','#5c5145',.9)


def lift(c, long):
    w,h=c.size;top=17;deck=h-60
    # The pulley block is hung from the rail girder; the load cables terminate
    # on the deck frame, not on an imagined back wall.
    rect(c,w/2-22,top-5,w/2+22,top+12,RUST,INK,1.5)
    for x in (35,w-35):
        c.disk((x,top+20),9,IRON,INK,1.4);c.disk((x,top+20),3,WOOD_L,None)
        c.line([(w/2,top+10),(x,top+20)],INK,3.2)
        c.line([(x-2,top+20),(x-2,deck+5)],'#574b40',2.6)
        c.line([(x+3,top+20),(x+3,deck+5)],'#b3a083',1.7)
    if long:
        # Vertical guide cable and open freight cage, with the walking line
        # still exactly at the top of the deck beam.
        steel_beam(c,(25,deck-67),(25,deck),5);steel_beam(c,(w-25,deck-67),(w-25,deck),5)
        steel_beam(c,(25,deck-67),(w-25,deck-67),5)
        for x in range(32,w-27,17):c.line([(x,deck-59),(x,deck-4)],'#7d837a',1.3)
        for y in range(deck-53,deck-8,13):c.line([(28,y),(w-28,y)],'#7d837a',1.15)
    else:
        for x in range(27,w-19,28):steel_beam(c,(x,deck-24),(x,deck),3)
        steel_beam(c,(24,deck-24),(w-24,deck-24),3)
    rect(c,14,deck,w-14,deck+13,WOOD,INK,1.6)
    c.line([(15,deck),(w-15,deck)],WOOD_L,2)
    steel_beam(c,(17,deck+15),(w-17,deck+15),5)
    steel_beam(c,(17,deck+15),(w/2,deck+40),5)
    steel_beam(c,(w-17,deck+15),(w/2,deck+40),5)
    steel_beam(c,(w/2,deck+40),(w/2,deck+15),4)
    for x in (35,w-35):c.bolt((x,deck+8),3,IRON_L)
    for x in (22,w-22):c.box((x,deck+20),5,7,'#c9a451',INK,.9,r=1)


def cable_tower(c):
    w,h=c.size;g=h-14
    for x in (26,w-26):steel_beam(c,(x,g),(w*.5+(x-w*.5)*.4,36),8)
    for y in range(95,g-40,105):
        t=y/g;dx=20+(w*.5-46)*t
        steel_beam(c,(w*.5-dx,y),(w*.5+dx,y),5)
        steel_beam(c,(w*.5-dx,y),(w*.5+dx+4,min(g,y+95)),4)
        steel_beam(c,(w*.5+dx,y),(w*.5-dx-4,min(g,y+95)),4)
    rect(c,16,22,w-16,37,RUST,INK,1.5)
    c.disk((w/2,20),9,IRON,INK,1.5)


def fence(c):
    w,h=c.size;g=h-12
    for x in (20,w*.32,w*.66,w-20):
        c.poly([(x-4,g),(x-3,20),(x+4,22),(x+5,g)],WOOD,INK,1)
        c.line([(x-1,25),(x-1,g-2)],WOOD_L,1)
    for y in (39,61):
        pts=[(20+i*(w-40)/36,y+5*sin(i*pi/12)) for i in range(37)]
        c.line(pts,'#7a6a57',1.1)
        for x,yy in pts[2::4]:c.line([(x-2,yy-3),(x+2,yy+3)],'#665746',.8)


def debris(c):
    w,h=c.size;rng=Random(216)
    for i in range(13):
        x=rng.uniform(14,w-14);y=h-17-rng.uniform(0,10);r=rng.uniform(2,8)
        c.poly([(x-r,y),(x-r*.6,y-r*.7),(x+r*.4,y-r),(x+r,y),(x+r*.3,y+4)],rng.choice(('#927354','#bb9b72','#826448')),INK,.65)
    c.line([(35,h-19),(88,h-23),(124,h-17)],'#92734e',7)
    c.line([(37,h-20),(88,h-25),(122,h-18)],'#ceb48b',1.4)
    c.line([(75,h-22),(66,h-42)],'#8f7558',4)
    c.line([(84,h-24),(104,h-36)],'#b2946c',3)


# Sizes and walking lines are expressed in logical pixels, shared with the
# scene recipe. The small air gaps at canvas edges preserve complete art.
GROUPS = (
    ('plateau_west',(1010,920),partial(plateau,reverse=False),'stone','terrain'),
    ('plateau_east',(1010,920),partial(plateau,reverse=True,pale=True),'stone','terrain'),
    ('hardpan',(1100,270),partial(low_ground,kind='hardpan'),'soil','terrain'),
    ('wash',(820,270),partial(low_ground,kind='wash'),'soil','terrain'),
    ('oasis_bank',(1000,260),partial(low_ground,kind='oasis'),'soil','terrain'),
    ('dune',(800,210),partial(low_ground,kind='dune'),'soil','foreground'),
    *((f'boulder_{i}',(210,145),partial(boulder,kind=i),'stone','foreground') for i in range(3)),
    *((name,size,partial(shrub,kind=i),'plant','foreground') for i,(name,size) in enumerate((
        ('cholla',(126,150)),('prickly_pear',(130,130)),('ocotillo',(156,170)),
        ('brittlebush',(150,88)),('dry_grass',(112,72)),('dead_brush',(134,95)),('barrel_cactus',(112,96))))),
    ('saguaro',(146,260),saguaro,'plant','foreground'),
    ('tumbleweed',(110,92),tumbleweed,'plant','foreground'),
    ('palm_tall',(218,355),partial(palm,kind=0),'plant','foreground'),
    ('palm_short',(218,276),partial(palm,kind=1),'plant','foreground'),
    ('reeds',(150,114),reeds,'plant','foreground'),
    ('spring_pool',(1000,260),pool,'water','terrain'),
    ('spring_rock',(310,255),spring_rock,'stone','middle'),
    *((f'rim_house_{i}',(156,132),partial(shack,kind=i),'wood','middle') for i in range(3)),
    ('rim_water_tower',(136,236),tower,'wood','middle'),
    ('rail_span',(1200,128),rail_span,'metal','middle'),
    ('ore_car',(216,130),freight,'metal','middle'),
    ('hanging_walk',(220,280),partial(lift,long=False),'metal','middle'),
    ('hanging_freight',(220,450),partial(lift,long=True),'metal','middle'),
    ('cable_tower',(170,620),cable_tower,'metal','middle'),
    ('fence',(285,90),fence,'wood','middle'),
    ('wash_debris',(170,70),debris,'wood','foreground'),
)
ART={f'frontier_biome_{name}':flat_art(size,painter,material) for name,size,painter,material,role in GROUPS}
ROLES={f'frontier_biome_{name}':role for name,size,painter,material,role in GROUPS}
TARGETS=targets(ART)
