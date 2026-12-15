"""Magic Dimension habitat transitions, drawn as flat frontal elevations.

All forms are non-interactive scenery. Roots and vegetation attach to their
own depth bank; distant water is a glimpse through reeds, not a playable pool.
No baked horizontal surfaces, doors, or animated creatures.
"""
from functools import partial
from math import cos, sin, pi
from random import Random

from ._flat_scenery_art import flat_art
from ._incidental_prop_art import targets
from ._scenery_surface_art import curve, tint
from .magical_landscape_layers import star
from .magical_near_landscape import blade, blossom

INK='#534065'; LIGHT='#fff1d8'; GOLD='#f9d17b'
TEAL=('#357d80','#58a79a','#8dccaf','#c4e0ab')
FLORAL=('#dc71aa','#f3aacc','#f7ce77','#b79cdb')


def ribbon_poles(c,v):
    w,h=c.size; b=h-18; rng=Random(1021+v)
    for x in (36,w-36):
        c.poly([(x-15,b),(x-10,b-14),(x-7,46),(x+7,46),(x+10,b-14),(x+15,b)],'#9f71a4',INK,1.4)
        c.line([(x-3,50),(x-3,b-8)],'#e9c8dc',2)
        c.disk((x,43),9,GOLD,INK,1.5);star(c,x,26,11,GOLD,INK)
    for j in range(2):
        pts=[(36+(w-72)*i/80,64+j*43+(34+j*12)*sin(pi*i/80)) for i in range(81)]
        c.line(pts,'#79528e',2)
        for i in range(5,77,5):
            x,y=pts[i];r=rng.uniform(9,14);col=FLORAL[(i+j+v)%4]
            if (i//5+j)%3==0:
                c.line([(x,y),(x,y+13)],INK,1.1);star(c,x,y+21,r*.68,GOLD,INK)
            else:
                c.poly([(x-r,y),(x+r,y),(x+r*.64,y+22),(x,y+16),(x-r*.64,y+22)],col,INK,.9)
                c.line([(x-r*.64,y+5),(x+r*.64,y+5)],tint(col,LIGHT,.55),1.1)


def parterre(c,v):
    w,h=c.size;b=h-17; rng=Random(1050+v)
    # Low alternating hedges with taller rose fans, not a solid wall.
    for j,(u,r) in enumerate(((.17,51),(.39,75),(.62,58),(.84,50))):
        x=u*w;y=b-r*.67
        poly=[(x+r*cos(a)*(1+.07*sin(8*a+j)),y+r*.67*sin(a)*(1+.09*cos(7*a))) for a in [i*2*pi/72 for i in range(72)]]
        c.poly(poly,TEAL[(j+v)%2],INK,1.1)
        for k in range(16):
            a=rng.uniform(pi,2*pi);s=rng.uniform(.2,.8);xx=x+s*r*cos(a);yy=y+s*r*.67*sin(a)
            blade(c,(xx,yy),(xx+rng.uniform(-13,13),yy-12),5,TEAL[(k+1)%3],3)
            if k%3==0:blossom(c,xx,yy,rng.uniform(8,12),FLORAL[(k+j+v)%4],k%3)
    for x in (w*.29,w*.73):
        for k in range(5):
            dx=(k-2)*15; ht=58+18*(2-abs(k-2));y=b-ht
            c.line(curve([(x,b),(x+dx*.42,b-ht*.45),(x+dx,y)]),TEAL[0],3)
            blade(c,(x+dx*.35,b-ht*.4),(x+dx*.8+14,b-ht*.4-12),7,TEAL[2],3)
            blossom(c,x+dx,y,14,FLORAL[(k+v)%4],k%3)


def bower(c,v):
    w,h=c.size;b=h-18;rng=Random(1090+v)
    # Curved tree branches lean over an actual open space between trunks.
    for side,x in ((1,w*.16),(-1,w*.84)):
        bark='#785780' if v else '#8c5986'
        q=curve([(x,b),(x+side*9,b-108),(x+side*4,b-223),(x+side*41,b-325),(x+side*109,b-393),(w*.5-side*44,b-415)])
        c.line(q,INK,27);c.line(q,bark,22);c.line(q,'#c59db7',3)
        for j in range(5):
            xx,yy=q[int((.37+j*.14)*(len(q)-1))];dx=side*rng.uniform(32,78);dy=-rng.uniform(32,67)
            p=curve([(xx,yy),(xx+dx*.45,yy+dy*.25),(xx+dx,yy+dy)])
            c.line(p,bark,9)
            for k in range(6):
                a=xx+dx+rng.uniform(-26,26);z=yy+dy+rng.uniform(-20,20)
                blade(c,(xx+dx,yy+dy),(a,z-13),9,TEAL[(k+v)%3],(-1)**k*5)
                if k%2:blossom(c,a,z,12,FLORAL[(k+j+v)%4],k%3)
        for j in range(4):
            xx,yy=q[int((.60+j*.095)*(len(q)-1))];end=yy+rng.uniform(43,77)
            c.line(curve([(xx,yy),(xx+side*12,(yy+end)/2),(xx+side*5,end)]),TEAL[0],2.7)
            blossom(c,xx+side*5,end,13,FLORAL[(j+v)%4],1)
    # Flowering canopy runs along the high arch; the ground path is open.
    for j in range(13):
        x=w*.23+j*w*.54/12; y=b-405+45*(abs(x-w*.5)/(w*.27))**1.5
        r=rng.uniform(18,32)
        c.oval((x,y),r*1.2,r*.73,TEAL[(j+v)%3],None)
        for k in range(3):blossom(c,x+rng.uniform(-r*.55,r*.55),y+rng.uniform(-r*.36,r*.36),rng.uniform(8,13),FLORAL[(j+k+v)%4],k)


def willow_curtain(c,v):
    w,h=c.size;b=h-18;x=w*.5;rng=Random(1120+v)
    q=curve([(x-25,b),(x-12,b-98),(x-16,b-235),(x,b-342),(x+21,b-360),(x+18,b-240),(x+24,b-125),(x+35,b)])
    c.poly(q,'#76597e',INK,1.7);c.line(curve([(x-4,b-10),(x+3,b-170),(x+9,b-332)]),'#ba93ae',3)
    for j,(dx,dy) in enumerate(((-187,-287),(-156,-364),(-67,-405),(64,-398),(157,-350),(187,-275))):
        xx=x+dx;y=b+dy
        p=curve([(x,b-230),(x+dx*.35,b-320),(xx,y)])
        c.line(p,'#775a80',13-j*.6)
        for k in range(7):
            a,yy=p[int((.45+.55*k/6)*(len(p)-1))];length=rng.uniform(65,151);s=(-1)**k
            stem=curve([(a,yy),(a+s*14,yy+length*.44),(a+s*10,yy+length)])
            c.line(stem,TEAL[0],2.6)
            for t in (.18,.35,.52,.69,.86):
                xx2,yy2=stem[int(t*(len(stem)-1))]
                blade(c,(xx2,yy2),(xx2+s*9,yy2+19),5,TEAL[(k+v)%3],s*3)
                blade(c,(xx2,yy2),(xx2-s*11,yy2+16),4,TEAL[(k+1)%3],s*2)
                if k%3==0 and t>.3:blossom(c,xx2,yy2,7,FLORAL[(j+v)%4],1)


def oasis(c,v):
    w,h=c.size;b=h-20;rng=Random(1160+v)
    # Distant turquoise water glimpsed between reeds. No horizontal plane.
    for i in range(5):
        y=b-38+i*6
        c.line(curve([(65+i*8,y),(w*.26,y-3),(w*.52,y+1),(w*.76,y-2),(w-60-i*7,y)]),('#65a8b4','#a7d6ca','#75b9b9')[i%3],6)
    for j,(u,ht,lean) in enumerate(((.21,211,-19),(.34,298,20),(.56,249,-22),(.72,317,30),(.82,188,-19))):
        x=w*u;y=b-ht;xx=x+lean
        q=curve([(x,b),(x+lean*.23,b-ht*.34),(x+lean*.62,b-ht*.67),(xx,y)])
        c.line(q,'#997495',13-j%2*2);c.line(q,'#e1abac',3)
        for k in range(1,9):
            a,yy=q[int(k*(len(q)-1)/10)];c.line([(a-5,yy),(a+5,yy-3)],'#b9889d',2)
        for k,(dx,dy) in enumerate(((-105,37),(-85,-15),(-44,-51),(5,-61),(56,-37),(98,1),(104,53))):
            col=TEAL[(j+k+v)%3];tip=(xx+dx*(.84+.09*(j%3)),y+dy)
            blade(c,(xx,y),tip,10+2*(k%2),col,(-1)**k*19)
            if k in (1,4):blossom(c,xx+dx*.38,y+dy*.38,11,FLORAL[(k+v)%4],k%3)
        c.disk((xx,y),10,'#d394ab',INK,1)
    for j in range(28):
        x=37+(w-74)*j/27;ht=rng.uniform(23,64)
        blade(c,(x,b),(x+rng.uniform(-15,15),b-ht),rng.uniform(3,7),TEAL[j%3],4)


def gully(c,v):
    w,h=c.size;b=h-16
    # Broken layered cliffs either side of a low saddle; a deep background
    # landform, not a platform or a pit in the playable ground.
    profile=curve([(18,b-18),(49,b-105),(91,b-132),(117,b-218),(158,b-253),(201,b-238),(227,b-172),(262,b-131),(307,b-69),(w*.5,b-65),(w*.59,b-92),(w*.64,b-163),(w*.71,b-202),(w*.79,b-258),(w*.86,b-238),(w*.93,b-151),(w-18,b-20)])
    c.poly(profile+[(w-18,b),(18,b)],('#c88ba9','#b87fa8')[v],None)
    for i,col in enumerate(('#ebadad','#f3c6ac','#b978a0','#de9faa','#9b6898')):
        p=[(x,y+(b-y)*(.12+i*.16+.024*sin(x*.023+i))) for x,y in profile]
        c.poly(p+[(w-18,b),(18,b)],col,None)
        c.line(p,tint(col,LIGHT,.28),1.8)
    for x in (130,190,w*.72,w*.82):
        yy=min(profile,key=lambda p:abs(p[0]-x))[1]
        c.line(curve([(x,yy+12),(x-10,yy+36),(x+6,yy+61),(x-3,min(b-10,yy+85))]),'#a97599',2.3)


def cloud_ribbon(c,v):
    w,h=c.size; b=h-14
    # Soft cloud forms with strongly tapered ends; no hard landing surface.
    specs=((.16,.62,.12,.18),(.31,.44,.21,.27),(.52,.57,.24,.22),(.72,.65,.19,.17),(.87,.70,.09,.11))
    for j,(u,y,rx,ry) in enumerate(specs):
        x=u*w;yy=y*h;a=rx*w;r=ry*h
        c.oval((x,yy+8),a,r,'#bca1da',None)
        c.oval((x,yy),a,r,('#e1c9ed','#edd6ee')[v],None)
        c.oval((x-a*.13,yy-r*.21),a*.83,r*.69,'#fff0eb',None)
        c.line(curve([(x-a*.68,yy+1),(x-a*.20,yy-r*.34),(x+a*.22,yy-r*.23),(x+a*.45,yy),(x+a*.13,yy+r*.21)]),'#ceb1df',2.0)


def storm_bank(c,v):
    w,h=c.size;rng=Random(1180+v)
    # Distant blue/lilac cloud silhouettes make a cool section of the sky.
    for j,(u,y,rx,ry) in enumerate(((.15,.76,.12,.13),(.27,.66,.19,.18),(.41,.42,.20,.28),(.57,.58,.23,.23),(.73,.39,.19,.26),(.86,.72,.12,.17))):
        x=u*w;yy=y*h;a=rx*w;r=ry*h
        col=('#a9b1e2','#b5b2e5','#c7bee9')[(j+v)%3]
        c.oval((x+2,yy+12),a,r,'#989bcf',None)
        c.oval((x,yy),a,r,col,None)
        c.oval((x-a*.08,yy-r*.20),a*.80,r*.65,tint(col,LIGHT,.35),None)
        c.line(curve([(x-a*.6,yy),(x-a*.18,yy-r*.22),(x+a*.35,yy-r*.07),(x+a*.53,yy+r*.13)]),'#d9d5ef',2)
    for j in range(8):
        x=rng.uniform(w*.27,w*.72);y=rng.uniform(h*.25,h*.56)
        star(c,x,y,rng.uniform(3,5),'#e8daef')


def mineral_seam(c,v):
    w,h=c.size;rng=Random(1220+v)
    # A long, branching band of exposed crystal rather than another round geode.
    path=curve([(35,h*.79),(w*.17,h*.62),(w*.29,h*.69),(w*.42,h*.43),(w*.59,h*.53),(w*.73,h*.30),(w-35,h*.18)])
    for width,col in ((61,'#46315c'),(49,'#7a5594'),(40,'#a477b3'),(28,'#583e78')): c.line(path,col,width)
    for k in range(28):
        x,y=path[int((.05+.90*k/27)*(len(path)-1))];dx=rng.uniform(-11,11);dy=rng.uniform(-14,14);r=rng.uniform(8,16)
        col=('#8fc4d0','#d5a7d3','#ad99d4','#eed1b9')[(k+v)%4]
        p=[(x-6,y+6),(x+dx-r*.35,y+dy-r*.45),(x+dx,y+dy-r),(x+dx+r*.33,y+dy-r*.45),(x+6,y+6)]
        c.poly(p,col,'#73568d',1);c.line([p[0],p[2]],tint(col,LIGHT,.62),1.2)
    for i in (1,3,5):
        x,y=path[int(i*(len(path)-1)/7)];dx=(-1)**i*rng.uniform(40,70);dy=-rng.uniform(22,53)
        p=curve([(x,y),(x+dx*.46,y+dy*.65),(x+dx,y+dy)])
        c.line(p,'#9b71b1',8);c.line(p,'#dbc1da',2)


def crystal_drape(c,v):
    w,h=c.size;rng=Random(1260+v)
    q=curve([(18,24),(w*.22,30),(w*.42,21),(w*.62,36),(w*.81,24),(w-18,35)])
    c.poly([(18,12),(w-18,12)]+q[::-1],'#4b345f',None)
    c.line(q,'#9974a8',3)
    for j in range(12):
        x=38+j*(w-76)/11;y=min(q,key=lambda p:abs(p[0]-x))[1];length=rng.uniform(40,h-y-23);r=rng.uniform(8,22);dx=rng.uniform(-12,12)
        col=('#75538d','#a078ac','#668da9','#bd8cb2')[(j+v)%4]
        p=[(x-r,y),(x-r*.55,y+length*.38),(x+dx,y+length),(x+r*.42,y+length*.46),(x+r,y)]
        c.poly(p,col,'#4a335e',1.2);c.poly([p[0],p[1],p[2],(x,y+length*.35)],tint(col,LIGHT,.29),None)
        if j%3==0:star(c,x+dx*.30,y+length*.47,5,'#ead4d4')


GROUPS=(('ribbon_poles',(510,320),ribbon_poles,'cloth'),('parterre',(410,180),parterre,'plant'),
        ('bower',(620,560),bower,'plant'),('willow_curtain',(520,550),willow_curtain,'plant'),
        ('oasis',(720,440),oasis,'plant'),('gully',(720,330),gully,'stone'),
        ('cloud_ribbon',(680,190),cloud_ribbon,'air'),('storm_bank',(820,460),storm_bank,'air'),
        ('mineral_seam',(650,340),mineral_seam,'stone'),('crystal_drape',(440,245),crystal_drape,'stone'))
ART={f'magical_habitat_{name}_{v}':flat_art(size,partial(painter,v=v),material)
     for name,size,painter,material in GROUPS for v in range(2)}
TARGETS=targets(ART)
