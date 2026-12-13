"""Edible woodland, field and spring vegetation for the Noodle Dimension.

Static scenic props, not actors or harvest rules. Leaves and stalks are authored
in local botanical coordinates; recurring families share their plant geometry.
No background, soil slab or baked contact shadow is included.
"""
from functools import partial
from math import atan2, cos, degrees, pi, sin, sqrt
from random import Random

from ._incidental_prop_art import targets
from ._scenery_surface_art import curve
from .noodle_restaurant import arc, stroke, paint
from .noodle_foodworks import registered
from .noodle_temple_architecture import PASTA, TOAST, noodle
from .noodle_temple_terrain import taper

LEAF = ('#344e35','#63864a','#9abd6a','#d5e9a1')
BASIL = ('#2e5339','#518444','#8db953','#d1e88e')
MINT = ('#345d4b','#57987b','#88c2a0','#d0edba')
PURPLE = ('#503b60','#805778','#b67f9a','#e8bfcd')
SAGE = ('#426458','#729584','#a7bca0','#e2e7bc')
STEM = ('#51573a','#7a8a50','#a9b66a','#d9dd9d')
WOOD = ('#5e5035','#887647','#b2a06b','#e3d2a0')
WHEAT = ('#90602e','#bd8c42','#e2b45e','#ffe3a3')
GREEN_WHEAT = ('#586b35','#859d50','#b2c66a','#e5e6a1')
CORN = ('#9b682c','#c99538','#edc356','#ffef9e')
BROCCOLI = ('#305342','#497649','#71974d','#aec677')
ROMANESCO = ('#556d36','#87a44a','#b2cb65','#e5ec9d')
CREAM = ('#93836b','#c2b59a','#e8d9b8','#fff3d7')
CAP = ('#5d3d30','#986240','#c48a54','#efd2a0')
OYSTER = ('#6b7167','#96988a','#c9c7af','#f2e6cc')
GILL = ('#786550','#ae967a','#dbc6a5','#f4e2bf')
PINK = ('#965573','#c17e97','#e4a6b2','#ffdfd9')
ORANGE = ('#9a6136','#c98c42','#efb857','#fff0a4')
FIZZ = ('#4c8688','#76b9b1','#a9dcd2','#e7f8e9')
Y = 230


def xy(origin, angle, u, v):
    """Point in a local frame, with +u toward the leaf tip."""
    x,y = origin
    return x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle)


def leaf(c, origin, tip, width, pal=LEAF, *, shape='broad', vein=True):
    dx,dy=tip[0]-origin[0],tip[1]-origin[1]
    length=sqrt(dx*dx+dy*dy); angle=atan2(dy,dx)
    if length < 1: return
    if shape=='grass':
        profile=[(0,0),(.18,.55),(.47,1),(.78,.56),(1,0)]
    elif shape=='round':
        profile=[(0,0),(.13,.62),(.37,1),(.66,.98),(.87,.57),(1,0)]
    elif shape=='serrated':
        profile=[(0,0),(.15,.47),(.22,.70),(.28,.60),(.36,1),(.42,.78),(.49,1),(.55,.70),(.62,.90),(.68,.59),(.75,.67),(.82,.38),(1,0)]
    else:
        profile=[(0,0),(.16,.56),(.37,1),(.59,.93),(.79,.53),(1,0)]
    def side(sign):
        pts=[xy(origin,angle,t*length,sign*w*width) for t,w in profile]
        return pts if shape=='serrated' else curve(pts)
    left,right=side(-1),side(1)
    c.poly(left+right[::-1],pal[1],pal[0],.85)
    c.poly(left+[origin],pal[2],None)
    c.line(left[3:len(left)//2+2],pal[3],.55 if width<6 else .80)
    if vein:
        c.line([origin,xy(origin,angle,length*.53,-.4),xy(origin,angle,length*.92,0)],pal[3],max(.5,min(1.3,width*.1)))
        if width>=5:
            for t in (.25,.46,.64):
                for sign in (-1,1):
                    c.line([xy(origin,angle,(t-.1)*length,0),xy(origin,angle,(t+.16)*length,sign*width*(.57 if t<.6 else .38))],pal[1] if sign<0 else pal[2],.65)


def limb(c,points,width,pal=STEM):
    taper(c,points,width,max(1.1,width*.24),pal)


def seed_head(c,x,y,angle=0,scale=1,pal=WHEAT,kind='wheat'):
    # The head grows upward, and paired grains overlap its central rachis.
    a=angle-pi/2; ori=(x,y)
    end=xy(ori,a,35*scale,0)
    stroke(c,[ori,end],pal,1.8*scale)
    for i in range(7):
        u=(4+i*4.2)*scale
        for side in (-1,1):
            mid=xy(ori,a,u,side*3.1*scale*(1-i*.055))
            phi=degrees(a+side*.44)
            c.oval(mid,5.3*scale,2.6*scale,pal[2],pal[0],.6,angle=phi)
            c.oval(xy(mid,a,0,-.6*scale),2.6*scale,.8*scale,pal[3],None,angle=phi)
            if kind=='barley' or i>=4:
                c.line([xy(ori,a,u,side*4.1*scale),xy(ori,a,u+(15 if kind=='barley' else 8)*scale,side*(8 if kind=='barley' else 5)*scale)],pal[2],.65*scale)
    c.oval(xy(ori,a,33*scale,0),4.6*scale,2.1*scale,pal[2],pal[0],.6,angle=degrees(a))


def wheat(c,count=5,tall=False,green=False,kind='wheat',seed=5):
    rng=Random(seed); pal=GREEN_WHEAT if green else WHEAT
    spread=12 if count==1 else min(106,count*9)
    for i in range(count):
        x=144 if count==1 else 144-spread+2*spread*i/(count-1)+rng.uniform(-5,5); h=rng.uniform(.65,1)*(177 if tall else 95)
        top=(x+rng.uniform(-23,23),Y-h); root=(x+rng.uniform(-4,4),Y)
        mid=((root[0]+top[0])/2+4,Y-h*.53)
        limb(c,[root,mid,top],3.0 if tall else 2.4,pal)
        for f,side in ((.26,-1),(.46,1),(.70,-1)):
            b=(root[0]+(top[0]-root[0])*f+2,Y-h*f)
            t=(b[0]+side*rng.uniform(13,27)*(1.25 if tall else 1),b[1]-h*.19)
            leaf(c,b,t,3.6 if tall else 2.8,GREEN_WHEAT if green else STEM,shape='grass')
        seed_head(c,*top,atan2(top[0]-mid[0],mid[1]-top[1]),1.15 if tall else .78,pal,kind)


def corn_plant(c,count=1,seed=3):
    rng=Random(seed)
    for i in range(count):
        x=144+(i-(count-1)/2)*51;h=rng.uniform(153,183);top=(x+rng.uniform(-8,8),Y-h)
        limb(c,[(x,Y),(x-3,Y-h*.48),top],9,STEM)
        for f,side in ((.24,-1),(.35,1),(.53,-1),(.69,1),(.79,-1)):
            b=(x-2,Y-h*f)
            leaf(c,b,(b[0]+side*rng.uniform(34,53),b[1]-rng.uniform(7,34)),rng.uniform(7,13),LEAF,shape='grass')
        for f,side in ((.44,1),(.65,-1)):
            base=(x+side*3,Y-h*f);a=-pi/2+side*.52
            mid=xy(base,a,17,0)
            c.oval(mid,20,8,CORN[2],CORN[0],.9,angle=degrees(a))
            for row in range(8):
                for k in (-1,0,1):
                    pos=xy(base,a,4+row*4,k*4)
                    c.oval(pos,2.4,2.0,CORN[3] if k==-1 else CORN[1] if k==1 else CORN[2],CORN[0],.4,angle=degrees(a))
            for s in (-1,1): leaf(c,xy(base,a,0,s*3),xy(base,a,27,s*13),4.5,LEAF,shape='grass')
            for k in range(3): c.line(curve([xy(base,a,34,k-1),xy(base,a,42,k*2-2),xy(base,a,45,k*3-2)]),WHEAT[2],.7)
        for k in range(-3,4):
            end=(top[0]+k*5,top[1]-17+abs(k)*2)
            stroke(c,[top,end],WHEAT,1.4)
            for j in (0,1): c.oval((end[0]+j,end[1]+j*5),1.3,2.3,WHEAT[2],None,angle=k*10)


def grass(c,kind='scallion',tall=False,seed=2):
    rng=Random(seed); h=127 if tall else 63; n=13 if tall else 10
    for i in range(n):
        x=144+rng.uniform(-29,29); end=(x+rng.uniform(-44,44),Y-h*rng.uniform(.45,1.05)); base=(x,Y-3)
        if kind=='lemongrass':
            leaf(c,base,end,rng.uniform(2.8,5.7),STEM,shape='grass')
        else:
            pal=MINT if kind=='chive' else BASIL
            taper(c,[base,(x+(end[0]-x)*.22,Y-h*.30),(end[0]-5,end[1]+h*.2),end],rng.uniform(5,9) if tall else 4.8,1.5,pal)
            if kind=='scallion':
                c.oval((x,Y-5),4.0,9.0,CREAM[2],STEM[0],.6,angle=-4)
                c.line([(x-2,Y-9),(x-2,Y-3)],CREAM[3],.8)
            elif i%3==0:
                c.disk(end,6.3,PURPLE[1],PURPLE[0],.7)
                for t in range(7):
                    a=t*2*pi/7;bloom(c,xy(end,a,3.8,0),2.5,PURPLE,petals=5)


def bloom(c,pos,r,pal=CREAM,petals=5,rotation=0,kind='petal'):
    x,y=pos
    for i in range(petals):
        a=rotation+2*pi*i/petals; tip=xy(pos,a,r,0)
        if kind=='petal':
            c.oval(xy(pos,a,r*.57,0),r*.55,r*.29,pal[2],pal[0],.65,angle=degrees(a))
            c.line([xy(pos,a,r*.42,0),xy(pos,a,r*.83,-r*.07)],pal[3],.65)
        else:
            leaf(c,pos,tip,r*.24,pal,vein=False)
    c.disk(pos,max(1.9,r*.24),WHEAT[2],WHEAT[0],.6)
    c.disk((x-1,y-1),max(.65,r*.11),WHEAT[3],None)


def herb(c,kind='basil',tree=False,seed=6,purple=False):
    rng=Random(seed);pal=PURPLE if purple else MINT if kind=='mint' else SAGE if kind in ('rosemary','thyme') else BASIL if kind=='basil' else LEAF
    heights={'basil':76,'mint':67,'rosemary':105,'thyme':40,'parsley':55,'cilantro':82}
    h=165 if tree else heights[kind]
    if tree:
        limb(c,[(144,Y),(139,Y-46),(147,Y-91),(143,Y-h*.89)],21,WOOD)
        for side in (-1,1): limb(c,[(143,Y-12),(144+side*22,Y-4),(144+side*39,Y-2)],10,WOOD)
    n=13 if tree else 11
    for j in range(n):
        f=j/(n-1); side=-1 if j%2==0 else 1
        if tree:
            start=(144,Y-64-f*79); end=(144+side*rng.uniform(26,76)*(1-.35*f),Y-86-f*77-rng.uniform(0,18)); width=8
        else:
            start=(144+rng.uniform(-13,13),Y);end=(144+rng.uniform(-61,61)*(1-.24*f),Y-h*rng.uniform(.54,1));width=3.5
        mid=((start[0]+end[0])/2+side*3,(start[1]+end[1])/2)
        limb(c,[start,mid,end],width,STEM if not tree else WOOD)
        if kind in ('rosemary','thyme'):
            for i in range(1,9):
                t=i/9;b=(start[0]+(end[0]-start[0])*t,start[1]+(end[1]-start[1])*t)
                for s in (-1,1):
                    length=15 if kind=='rosemary' else 7
                    leaf(c,b,(b[0]+s*length,b[1]-length*.7),2.0 if kind=='rosemary' else 3.0,pal,shape='grass' if kind=='rosemary' else 'round')
        else:
            for i in range(2,6):
                t=i/6;b=(start[0]+(end[0]-start[0])*t,start[1]+(end[1]-start[1])*t)
                for s in (-1,1):
                    length=(30 if tree else 18)*rng.uniform(.72,1.24)
                    tip=(b[0]+s*length*.91,b[1]-length*.53+rng.uniform(-4,4))
                    shape='serrated' if kind in ('mint','parsley','cilantro') else 'broad'
                    if kind=='parsley':
                        for a in (-.58,0,.58):
                            tt=(b[0]+(tip[0]-b[0])*cos(a)-(tip[1]-b[1])*sin(a),b[1]+(tip[0]-b[0])*sin(a)+(tip[1]-b[1])*cos(a))
                            leaf(c,b,tt,length*.27,pal,shape='serrated')
                    else: leaf(c,b,tip,length*(.35 if kind=='basil' else .30),pal,shape=shape)
        if kind=='cilantro' and j%2==0:
            for k in range(-2,3):
                tip=(end[0]+k*7,end[1]-12+abs(k)*2)
                c.line([end,tip],STEM[2],1.0);bloom(c,tip,4.1,CREAM)
        elif kind=='rosemary' and j%3==0:
            for i in range(3):bloom(c,(end[0]+i*3-3,end[1]+i*5),3.7,PURPLE)
        elif kind=='basil': leaf(c,end,(end[0]+side*9,end[1]-22 if tree else end[1]-13),9 if tree else 6,pal)


def floret(c,x,y,r,pal,rng,conical=False):
    if conical:
        points=[(x-r,y+r*.45),(x-r*.7,y-r*.18),(x-r*.45,y-r*.58),(x,y-r*1.2),(x+r*.47,y-r*.55),(x+r*.75,y-r*.1),(x+r,y+r*.45),(x+r*.35,y+r*.76),(x-r*.45,y+r*.8)]
        c.poly(points,pal[1],pal[0],.7)
        for i in range(4):
            f=i/4; rr=r*(1-f)*.62; cy=y+r*.48-i*r*.41
            c.line(arc(x,cy,rr,max(.5,rr*.35),.12,pi-.12,18),pal[2],max(.6,r*.1))
            c.disk((x-rr*.45,cy),max(.6,rr*.16),pal[3],None)
        return
    pts=[]
    for i in range(30):
        a=2*pi*i/30;rr=r*(.88+.13*cos(7*a)+rng.uniform(-.055,.055))
        pts.append((x+rr*cos(a),y+rr*sin(a)*.82))
    c.poly(pts,pal[1],pal[0],.85)
    for i in range(max(6,int(r*1.35))):
        a=rng.uniform(0,2*pi);rr=sqrt(rng.random())*r*.7
        xx,yy=x+cos(a)*rr,y+sin(a)*rr*.73;size=rng.uniform(1.1,3.1)*max(.75,r/22)
        c.disk((xx,yy),size,pal[2] if yy<y+r*.15 else pal[1],pal[0],.42)
        c.disk((xx-size*.23,yy-size*.36),size*.40,pal[3] if yy<y else pal[2],None)


def brassica(c,kind='broccoli',large=False,grove=False):
    rng=Random(14);pal=CREAM if kind=='cauliflower' else ROMANESCO if kind=='romanesco' else BROCCOLI
    count=3 if grove else 1
    for j in range(count):
        x=144+(j-(count-1)/2)*65; h=(137 if large else 83)*(rng.uniform(.7,1) if grove else 1); crown=Y-h
        limb(c,[(x,Y),(x-4,Y-h*.48),(x,crown)],34 if large else 21,STEM)
        for s in (-1,1):
            limb(c,[(x,Y-h*.30),(x+s*12,Y-h*.56),(x+s*h*.30,crown+5)],20 if large else 13,STEM)
            leaf(c,(x,Y-16),(x+s*h*.48,Y-h*.31),h*.11,BASIL,shape='serrated')
        # Small overlapping crowns, arranged from back to front in tiers.
        r=h*(.16 if kind=='romanesco' else .21)
        for a,b,k in ((-.34,-.03,.83),(.33,-.08,.88),(-.20,-.19,.90),(.18,-.24,.96),(0,-.36,1.0),(-.41,.12,.84),(.40,.11,.86),(-.18,.14,1.0),(.17,.16,1.0),(0,.05,1.15)):
            floret(c,x+a*h,crown+b*h,r*k,pal,rng,kind=='romanesco')
        if kind=='cauliflower':
            for s in (-1,1): leaf(c,(x+s*13,Y-h*.58),(x+s*h*.56,crown-6),h*.12,LEAF,shape='broad')


def mushroom(c,x,y,h,rx,kind='shiitake',seed=4):
    rng=Random(seed);pal=OYSTER if kind=='oyster' else CREAM if kind=='enoki' else CAP
    top=y-h; stem_w=rx*.21 if kind!='enoki' else rx*.20
    # Oyster caps project sideways from a short, eccentric stem.
    cap_x=x+(rx*.38 if kind=='oyster' else 0)
    stem=[(x-stem_w,y),(x-stem_w*.9,y-6),(x-stem_w*.73,top+12),
          (cap_x+stem_w*.64,top+6),(x+stem_w*.70,y-5),(x+stem_w*.9,y)]
    c.poly(curve(stem[:5])+stem[5:],CREAM[2],CREAM[0],.85)
    c.line(curve([(x-stem_w*.40,y-2),(x-stem_w*.28,top+16),(cap_x-1,top+9)]),CREAM[3],1.4)
    for i in range(3): c.line(curve([(x+stem_w*.4+i*.7,y-3),(cap_x+stem_w*.2+i*.4,top+14)]),CREAM[1],.65)
    ry=rx*(.28 if kind=='oyster' else .49 if kind=='shiitake' else .58)
    # Gills under the cap, then the cap itself; the front lip conceals their upper ends.
    c.oval((cap_x,top+4),rx,ry*.46,GILL[1],GILL[0],.85)
    for i in range(21):
        a=pi*i/20
        c.line([(cap_x+rx*.92*cos(a),top+4+ry*.40*sin(a)),(x+stem_w*.54*cos(a),top+5)],GILL[3] if i%2 else GILL[0],.65)
    if kind=='oyster':
        outline=curve([(cap_x-rx,top),(cap_x-rx*.75,top-ry*.7),(cap_x-rx*.2,top-ry),
            (cap_x+rx*.4,top-ry*.8),(cap_x+rx*.92,top-ry*.3),(cap_x+rx,top+1),
            (cap_x+rx*.74,top+ry*.3),(cap_x+rx*.43,top+ry*.20),
            (cap_x+rx*.12,top+ry*.36),(cap_x-rx*.18,top+ry*.13),
            (cap_x-rx*.65,top+ry*.24)],closed=True)
        paint(c,outline,pal,seed)
        for i in range(7):
            a=pi+i*pi/6
            c.line(curve([(cap_x-rx*.24,top+1),(cap_x+rx*.42*cos(a),top+ry*.45*sin(a)),(cap_x+rx*.77*cos(a),top+ry*.78*sin(a))]),pal[1],.65)
    else:
        outline=arc(cap_x,top,rx,ry,pi,2*pi,42)+curve([(cap_x+rx,top),(cap_x+rx*.7,top+ry*.16),(cap_x,top+ry*.18),(cap_x-rx*.65,top+ry*.16),(cap_x-rx,top)])
        paint(c,outline,pal,seed)
        c.line(arc(cap_x,top,rx*.87,ry*.87,pi+.18,1.56*pi,22),pal[3],max(.8,rx*.023))
        c.line(curve([(cap_x-rx*.9,top+1),(cap_x,top+ry*.15),(cap_x+rx*.9,top+1)]),pal[3],.85)
    if kind=='shiitake':
        # Fine radial fissures in the browned cap, not flat white stripes.
        for i in range(int(rx*.35)):
            xx=cap_x+rng.uniform(-.72,.72)*rx; yy=top-rng.uniform(.12,.72)*ry
            if ((xx-cap_x)/rx)**2+((yy-top)/ry)**2>.78: continue
            r=rng.uniform(1,3.6);c.line([(xx-r,yy),(xx,yy-1.3),(xx+r*.55,yy-r*.5)],pal[1],.8)
            c.line([(xx-r,yy-.5),(xx,yy-1.8)],pal[3],.55)
        for i in range(6):
            a=pi+(i+.7)*pi/7
            c.line(curve([(cap_x+rx*.83*cos(a),top+ry*.8*sin(a)),(cap_x+rx*.61*cos(a),top+ry*.54*sin(a)),(cap_x+rx*.44*cos(a+.16),top+ry*.38*sin(a+.16))]),pal[3],.65)


def fungi(c,kind='shiitake',large=False,cluster=False):
    if kind=='enoki':
        rng=Random(64)
        plants=[(144+rng.uniform(-39,39),Y+rng.uniform(-4,0),rng.uniform(45,126),rng.uniform(6,12)) for _ in range(21)]
    elif kind=='oyster':
        plants=[(95,Y,54,38),(144,Y-6,78,49),(122,Y,39,39),(177,Y,29,30)]
    elif cluster:
        plants=[(95,Y,60,35),(170,Y-4,97,51),(141,Y,42,29),(202,Y,49,28)]
    else: plants=[(144,Y,143 if large else 65,78 if large else 46)]
    for i,(x,y,h,rx) in enumerate(sorted(plants,key=lambda p:-p[2])): mushroom(c,x,y,h,rx,kind,seed=i+20)


def pod(c,b,tip,pal=BASIL):
    dx,dy=tip[0]-b[0],tip[1]-b[1];a=atan2(dy,dx);length=sqrt(dx*dx+dy*dy)
    pts=[xy(b,a,0,0),xy(b,a,length*.22,-5),xy(b,a,length*.56,-6),xy(b,a,length*.85,-3.8),tip,xy(b,a,length*.79,4.3),xy(b,a,length*.45,6.8),xy(b,a,length*.15,3.5)]
    c.poly(curve(pts,closed=True),pal[2],pal[0],.9)
    for f in (.26,.48,.68):
        c.oval(xy(b,a,length*f,.1),4.0,3.4,pal[1],None,angle=degrees(a))
        c.line([xy(b,a,length*(f-.04),-2.4),xy(b,a,length*(f+.06),-2.4)],pal[3],.9)
    c.line(curve([b,xy(b,a,length*.55,4.8),tip]),pal[0],.8)


def vine(c,kind='bean',hanging=True,flower=False,archway=False):
    rng=Random(75);pal=BASIL if kind=='bean' else MINT
    if archway:
        paths=[arc(144,Y,86,157,pi,2*pi,44),arc(144,Y,76,144,pi,2*pi,44)]
    elif hanging:
        paths=[curve([(x,32+j*4),(x+12*(-1)**j,77),(x-10,127),(x+8,163),(x-6,188+j*12)]) for j,x in enumerate((92,143,194))]
    else:
        paths=[curve([(144,Y),(118,201),(83,209),(58,186),(71,164)]),curve([(144,Y),(171,210),(213,197),(228,166),(204,145)])]
    fruits=[]
    for j,path in enumerate(paths):
        stroke(c,path,pal,4.0)
        for i in range(3,len(path)-2,max(3,len(path)//9)):
            b=path[i]; s=-1 if i%2 else 1; tip=(b[0]+s*rng.uniform(19,30),b[1]+rng.uniform(-12,12))
            leaf(c,b,tip,9 if kind=='bean' else 7,pal,shape='round')
            leaf(c,b,(b[0]-s*19,b[1]-12),7,pal,shape='round')
            if i%3==0:
                p=(b[0]+s*17,b[1]+12)
                fruits.append((b,p,s))
            elif i%4==0:
                t=(b[0]+s*12,b[1]+12)
                c.line(curve([b,t,(t[0]+s*8,t[1]+1),(t[0]+s*9,t[1]-6),(t[0]+s*3,t[1]-6),(t[0]+s*3,t[1]-2)]),pal[2],1.4)
    for b,p,s in fruits:
        c.line([b,p],pal[1],1.2)
        if flower: bloom(c,p,8,PURPLE if kind=='bean' else CREAM,petals=5)
        else: pod(c,p,(p[0]+s*7,p[1]+30),GREEN_WHEAT)


def squash(c,flower=False):
    rng=Random(21)
    for side in (-1,1):
        pts=curve([(144,Y-5),(144+side*34,Y-19),(144+side*70,Y-5),(144+side*98,Y-24)])
        stroke(c,pts,LEAF,4.5)
        for i in (5,12,20):
            b=pts[i];tip=(b[0]+side*rng.uniform(5,19),b[1]-rng.uniform(22,42))
            for a in (-.55,0,.55):
                dx,dy=tip[0]-b[0],tip[1]-b[1]
                leaf(c,b,(b[0]+dx*cos(a)-dy*sin(a),b[1]+dx*sin(a)+dy*cos(a)),11,LEAF,shape='serrated')
        end=pts[-1];bloom(c,(end[0],end[1]-7),13,ORANGE,petals=5)
    if not flower:
        for x,y,r in ((119,Y-17,22),(169,Y-11,17)):
            for off in (-.6,-.32,0,.32,.6): c.oval((x+off*r,y),r*.47,r*.74,ORANGE[2] if off<=0 else ORANGE[1],ORANGE[0],.7)
            c.line([(x,y-r*.68),(x+4,y-r*.97)],STEM[1],4.2)


def radish(c):
    for j,x in enumerate((112,151,181)):
        r=(15,21,13)[j]; y=Y-r
        c.oval((x,y),r,r*.91,PINK[2],PINK[0],.9)
        c.oval((x-3,y-4),r*.64,r*.55,PINK[3],None)
        taper(c,[(x,Y-5),(x+2,Y),(x+7,Y+3)],3.0,.7,CREAM)
        for k in range(4):leaf(c,(x,y-r*.83),(x+(k-1.5)*18,y-r*.83-28-7*(k%2)),7.5,LEAF,shape='serrated')


def bamboo(c):
    rng=Random(81)
    for i,x in enumerate((91,125,161,196)):
        h=rng.uniform(136,192);top=(x+rng.uniform(-10,10),Y-h);w=rng.uniform(7.5,11.5)
        stroke(c,[(x,Y),top],STEM,w)
        for k in range(1,7):
            t=k/7; b=(x+(top[0]-x)*t,Y-h*t)
            c.line([(b[0]-w*.53,b[1]),(b[0]+w*.53,b[1]-1)],STEM[0],2.5)
            c.line([(b[0]-w*.48,b[1]-2),(b[0]+w*.48,b[1]-3)],STEM[3],.9)
            if k%2:
                s=(-1)**(i+k);end=(b[0]+s*29,b[1]-19);limb(c,[b,end],2.2,STEM)
                for n in range(3):leaf(c,(b[0]+s*n*11,b[1]-n*7),(b[0]+s*(n*11+24),b[1]-n*7-11+(n%2)*19),4.4,LEAF,shape='grass')


def pasta_flower(c,kind='farfalle',count=3):
    rng=Random(42)
    for i in range(count):
        x=144+(i-(count-1)/2)*42;y=Y-rng.uniform(60,110)
        limb(c,[(x,Y),(x-8,(Y+y)/2),(x,y)],5,STEM)
        for s in (-1,1):leaf(c,(x,Y-25),(x+s*24,Y-43),7,LEAF)
        if kind=='farfalle':
            for s in (-1,1):
                pts=[(x,y),(x+s*8,y-9),(x+s*20,y-16),(x+s*19,y-10),(x+s*23,y-5),(x+s*19,y),(x+s*23,y+5),(x+s*19,y+10),(x+s*20,y+16),(x+s*8,y+9)]
                c.poly(pts,PASTA[2],PASTA[0],1.)
                for j in (-1,0,1):c.line(curve([(x+s*3,y+j*2),(x+s*10,y+j*6),(x+s*18,y+j*10)]),PASTA[1],1.)
                c.line([pts[1],pts[2]],PASTA[3],1.1)
            c.box((x,y),4,8,PASTA[1],PASTA[0],.8,r=2)
            c.line([(x-1,y-5),(x-1,y+5)],PASTA[3],1.)
        elif kind=='pinwheel':
            for j in range(7):
                a=j*2*pi/7; path=curve([xy((x,y),a,3,0),xy((x,y),a,9,-4),xy((x,y),a,17,-5),xy((x,y),a,21,0)])
                noodle(c,path,6,PASTA)
            c.disk((x,y),7,PASTA[2],PASTA[0],1.);c.disk((x-1,y-1),3,PASTA[3],None)
        elif kind=='trumpet':
            c.poly(curve([(x-6,y+16),(x-10,y+1),(x-22,y-14),(x+17,y-15),(x+9,y+2),(x+6,y+16)],closed=True),PASTA[2],PASTA[0],.9)
            for dx in (-8,0,8):c.line(curve([(x+dx*.4,y+13),(x+dx*.8,y+1),(x+dx*1.65,y-12)]),PASTA[1],1.2)
            c.oval((x-2,y-15),21,9,PASTA[2],PASTA[0],.9)
            c.oval((x-2,y-15),15.5,5.9,PASTA[0],PASTA[1],.8)
            c.line(arc(x-2,y-15,19,7.5,pi,2*pi),PASTA[3],1.1)


def noodle_willow(c):
    rng=Random(47)
    limb(c,[(144,Y),(140,182),(151,123),(143,65)],23,WOOD)
    for s in (-1,1):
        limb(c,[(144,Y-9),(144+s*24,Y-3),(144+s*38,Y)],10,WOOD)
        limb(c,[(144,151),(144+s*30,103),(144+s*66,74)],13,WOOD)
        limb(c,[(144,105),(144+s*24,67),(144+s*38,49)],9,WOOD)
    for j in range(34):
        x=64+j*4.8;y=66+abs(x-144)*.19+rng.uniform(-7,10);end=y+rng.uniform(42,104)
        pts=curve([(144+(x-144)*.37,66),(x-9,y-15),(x+5,y+4),(x+8,end-12),(x+3,end)])
        noodle(c,pts,rng.uniform(3.2,5.8),PASTA if j%4 else TOAST)
        if j%5==0:leaf(c,(x+5,end-12),(x+15,end+4),3.4,LEAF,shape='grass')


def noodle_reeds(c,tall=False):
    rng=Random(19);n=24 if tall else 17
    for i in range(n):
        x=144+rng.uniform(-68,68);h=rng.uniform(37,115 if tall else 68);side=rng.choice((-1,1));tip=(x+side*rng.uniform(9,28),Y-h)
        noodle(c,curve([(x,Y),(x+side*4,Y-h*.55),(tip[0]-side*8,tip[1]+7),tip]),rng.uniform(2.4,4.4),PASTA if i%4 else TOAST)
        if i%4==0:leaf(c,(x,Y-h*.22),(x-side*15,Y-h*.42),3.5,STEM,shape='grass')


def fusilli_fern(c):
    for i in range(7):
        a=-pi+(i+1)*pi/8;origin=(144,Y);tip=xy(origin,a,98-abs(i-3)*10,0)
        pts=curve([origin,xy(origin,a,26,-6),xy(origin,a,65,-10),tip]);limb(c,pts,4,STEM)
        for j in range(1,6):
            t=j/6; b=xy(origin,a,13+t*66,-7)
            for s in (-1,1):
                path=curve([b,xy(b,a,8,s*5),xy(b,a,13,s*10),xy(b,a,19,s*8)])
                noodle(c,path,4.7,PASTA if j%2 else TOAST)
        noodle(c,curve([tip,xy(tip,a,6,-5),xy(tip,a,9,0),xy(tip,a,4,4)]),3.8)


def fizz_flora(c,kind='lily'):
    rng=Random(35)
    if kind=='lily':
        for x,y in ((103,218),(150,210),(182,224)):
            pts=arc(x,y,35,12,.18,2*pi-.42,38)+[(x,y)]
            c.poly(pts,MINT[2],MINT[0],1.0)
            c.line(arc(x,y,31,10,pi+.2,2*pi-.55),MINT[3],1.)
            for a in (.65,1.4,2.3,3.3,4.2):c.line([(x,y),(x+29*cos(a),y+8*sin(a))],MINT[1],.7)
        for x,y in ((112,199),(168,190)):
            for i in range(8):
                a=i*pi/4;leaf(c,(x,y),xy((x,y),a,18,0),6,FIZZ,shape='round',vein=False)
            c.disk((x,y),7,FIZZ[2],FIZZ[0],.9);c.disk((x-2,y-2),2.4,FIZZ[3],None)
            for i in range(3):bubble(c,(x+rng.uniform(-7,7),y-15-i*13),rng.uniform(2.5,5.5))
    else:
        for i in range(9):
            x=144+rng.uniform(-49,49);y=Y-rng.uniform(35,95)
            limb(c,[(x,Y),(x-5,(Y+y)/2),(x+2,y)],4.2,MINT)
            for side in (-1,1): leaf(c,(x,Y-15),(x+side*17,Y-35),4,MINT,shape='grass')
            bubble(c,(x+2,y),rng.uniform(5,9),opaque=True)
            if i%3==0:bubble(c,(x+7,y-17),3.7)


def bubble(c,pos,r,opaque=False):
    x,y=pos
    c.disk(pos,r,(104,177,176,198 if opaque else 115),FIZZ[1],.85)
    c.line(arc(x,y,r*.78,r*.78,pi+.15,1.62*pi,15),(231,248,233,238),.9)
    c.disk((x+r*.38,y+r*.42),max(.7,r*.13),(223,247,235,185),None)



# Glossy five-petalled buttercups and the dimension's literal butter cups.
BUTTERCUP = ('#a76b25', '#e3a328', '#ffdb41', '#fff5a0')
BUTTER_PAT = ('#bd8a32', '#e9b94d', '#ffe083', '#fff5bc')


def buttercup_bloom(c, pos, radius, angle=0, *, pat=False, tilt=.83):
    """Five rounded, shiny petals on a shallow cup; optional literal butter."""
    x,y=pos
    def point(a,u,v):
        return x+u*cos(a)-v*sin(a), y+tilt*(u*sin(a)+v*cos(a))
    # Far petals first, then the receptacle and finally the near petal lips.
    angles=[angle+i*2*pi/5 for i in range(5)]
    for a in sorted(angles,key=sin):
        outline=[(0,0),(.24,-.35),(.62,-.47),(.90,-.32),
                 (1.02,-.08),(.99,.19),(.83,.39),(.55,.46),(.22,.28),(0,0)]
        pts=curve([point(a,u*radius,v*radius) for u,v in outline])
        c.poly(pts,BUTTERCUP[2],BUTTERCUP[0],max(.7,radius*.035))
        shade=curve([point(a,u*radius,v*radius) for u,v in
            [(0,0),(.44,.04),(.78,.19),(.96,.10),(.83,.39),(.55,.46),(.22,.28),(0,0)]])
        c.poly(shade,BUTTERCUP[1],None)
        # Broad specular stripe characteristic of glossy buttercup petals.
        shine=curve([point(a,u*radius,v*radius) for u,v in
            [(.33,-.15),(.59,-.29),(.80,-.25),(.91,-.13)]])
        c.line(shine,BUTTERCUP[3],max(.8,radius*.075))
        c.line([point(a,.13*radius,0),point(a,.48*radius,-.07*radius)],BUTTERCUP[1],max(.55,radius*.022))
    c.oval(pos,radius*.29,radius*.23*tilt,'#b88026',BUTTERCUP[0],.65)
    c.oval((x,y-radius*.045),radius*.24,radius*.19*tilt,'#d3b448',None)
    for j in range(14):
        a=j*2*pi/14
        mid=(x+radius*.22*cos(a),y+radius*.19*tilt*sin(a))
        c.disk(mid,max(.65,radius*.043),'#ffe77b',BUTTERCUP[0],.35)
    c.disk((x,y),max(1.3,radius*.10),'#93a341','#687036',.55)
    if pat:
        # A little beveled, three-dimensional butter pat rests inside the flower.
        u=radius*.34; v=radius*.16; h=radius*.24; base=y+radius*.11
        top=[(x-u,base-h),(x+u*.65,base-h-v),(x+u*1.18,base-h),(x-u*.46,base-h+v)]
        c.poly([top[0],top[3],(top[3][0],top[3][1]+h),(top[0][0],top[0][1]+h)],BUTTER_PAT[1],BUTTER_PAT[0],.65)
        c.poly([top[3],top[2],(top[2][0],top[2][1]+h),(top[3][0],top[3][1]+h)],BUTTER_PAT[2],BUTTER_PAT[0],.65)
        c.poly(top,BUTTER_PAT[3],BUTTER_PAT[0],.65)
        c.line([top[0],top[1],top[2]],'#fffbe1',.8)
        c.line([top[3],(top[3][0],top[3][1]+h)],BUTTER_PAT[3],.7)


def buttercup_leaf(c, base, tip, width):
    # Three lobes with smaller serrated side divisions, not grass blades.
    dx,dy=tip[0]-base[0],tip[1]-base[1]
    a=atan2(dy,dx);length=sqrt(dx*dx+dy*dy)
    join=xy(base,a,length*.24,0)
    c.line([base,join],STEM[1],max(.8,width*.19))
    for s in (-1,1):
        leaf(c,join,xy(base,a,length*.76,s*width*.93),width*.48,LEAF,shape='serrated')
    leaf(c,join,tip,width*.48,BASIL,shape='serrated')


def buttercups(c,kind='single'):
    rng=Random(87)
    # Different authored silhouettes: single wildflower, a low tuft, a wide
    # meadow bank, a literal butter flower and a large cup-shaped specimen.
    if kind=='single':
        layout=[(144,74,12,-5)]
    elif kind=='patch':
        layout=[(121,49,10,-13),(143,81,13,0),(163,63,11,13),
                (151,43,9,6),(129,35,8,-9),(179,49,9,8)]
    elif kind=='meadow':
        layout=[(62+i*15,rng.uniform(33,84),rng.uniform(8,13),rng.uniform(-8,8)) for i in range(12)]
    elif kind=='butter_pat':
        layout=[(144,79,24,-4)]
    elif kind=='giant':
        layout=[(144,132,53,1)]
    else:
        raise ValueError(kind)
    # Draw all stems and foliage before blossoms to avoid unwanted overlaps.
    for i,(x,h,r,lean) in enumerate(layout):
        base=(x,Y);top=(x+lean,Y-h)
        width=8 if kind=='giant' else 3.2 if kind=='butter_pat' else 2.4
        limb(c,[base,(x+lean*.12,Y-h*.30),(x+lean*.65,Y-h*.72),top],width,BASIL)
        for f,s in ((.18,-1),(.38,1),(.60,-1)):
            origin=(x+lean*f,Y-h*f)
            length=(37 if kind=='giant' else 24 if kind=='butter_pat' else 13+r*.56)
            buttercup_leaf(c,origin,(origin[0]+s*length,origin[1]-length*.65),length*.49)
        if kind=='giant':
            for s in (-1,1):buttercup_leaf(c,(x,Y-7),(x+s*51,Y-25),19)
    for i,(x,h,r,lean) in enumerate(sorted(layout,key=lambda t:-t[1])):
        buttercup_bloom(c,(x+lean,Y-h),r,angle=-pi/2+i*.38,pat=kind in ('butter_pat','giant'),tilt=.65 if kind=='giant' else .85)


# Static flora uses the existing one-frame prop contract. Fixed-seed procedural
# variants are independent targets; actual swaying/harvesting belongs to runtime.
GROUPS=(
    ((96,164),'food',(('wheat_stalk',partial(wheat,count=1)),)),
    ((160,164),'food',(('wheat_tuft',wheat),)),
    ((272,160),'food',(('wheat_field_bank',partial(wheat,count=13)),)),
    ((256,252),'food',(('giant_wheat_grove',partial(wheat,count=9,tall=True,seed=8)),)),
    ((192,160),'food',(('green_wheat_patch',partial(wheat,count=7,green=True,seed=41)),)),
    ((192,180),'food',(('barley_patch',partial(wheat,count=7,kind='barley',seed=13)),)),
    ((136,236),'food',(('maize_stalk',corn_plant),)),
    ((244,236),'food',(('maize_grove',partial(corn_plant,count=3)),)),
    ((164,100),'food',(('scallion_grass',grass),)),
    ((176,164),'food',(('giant_scallion_grass',partial(grass,tall=True)),)),
    ((168,108),'food',(('chive_blossom_patch',partial(grass,kind='chive')),)),
    ((168,148),'food',(('lemongrass_tuft',partial(grass,kind='lemongrass',tall=True)),)),
    ((168,116),'food',(('basil_shrub',herb),('purple_basil_shrub',partial(herb,purple=True)))),
    ((252,224),'food',(('basil_tree',partial(herb,tree=True)),)),
    ((164,108),'food',(('mint_bush',partial(herb,kind='mint')),)),
    ((184,144),'food',(('rosemary_bush',partial(herb,kind='rosemary')),)),
    ((172,76),'food',(('thyme_groundcover',partial(herb,kind='thyme')),)),
    ((180,100),'food',(('parsley_patch',partial(herb,kind='parsley')),)),
    ((176,132),'food',(('cilantro_blossom',partial(herb,kind='cilantro')),)),
    ((132,152),'food',(('broccoli_sapling',brassica),)),
    ((208,236),'food',(('broccoli_tree',partial(brassica,large=True)),)),
    ((280,212),'food',(('broccoli_grove',partial(brassica,large=True,grove=True)),)),
    ((208,236),'food',(('cauliflower_tree',partial(brassica,kind='cauliflower',large=True)),)),
    ((208,236),'food',(('romanesco_spire',partial(brassica,kind='romanesco',large=True)),)),
    ((180,232),'food',(('shiitake_canopy',partial(fungi,large=True)),)),
    ((200,164),'food',(('shiitake_grove',partial(fungi,cluster=True)),)),
    ((144,180),'food',(('enoki_grove',partial(fungi,kind='enoki')),)),
    ((196,144),'food',(('oyster_mushroom_shelf',partial(fungi,kind='oyster')),)),
    ((204,236),'food',(('hanging_bean_vines',vine),('flowering_bean_vines',partial(vine,flower=True)))),
    ((248,224),'food',(('pea_vine_arch',partial(vine,kind='pea',archway=True)),)),
    ((244,112),'food',(('squash_vine',squash),('squash_blossom_vine',partial(squash,flower=True)))),
    ((144,100),'food',(('radish_cluster',radish),)),
    ((216,224),'food',(('bamboo_thicket',bamboo),)),
    ((192,160),'food',(('farfalle_flowers',pasta_flower),('pasta_pinwheel_flowers',partial(pasta_flower,kind='pinwheel')),('rigatoni_trumpet_flowers',partial(pasta_flower,kind='trumpet')))),
    ((248,216),'food',(('spaghetti_willow',noodle_willow),)),
    ((192,140),'food',(('spaghetti_reed_bank',partial(noodle_reeds,tall=True)),)),
    ((188,132),'food',(('fusilli_fern',fusilli_fern),)),
    ((180,128),'food',(('fizz_lilies',fizz_flora),)),
    ((144,148),'food',(('soda_bubble_reeds',partial(fizz_flora,kind='reeds')),)),
    ((80,104),'food',(('buttercup',buttercups),)),
    ((144,112),'food',(('buttercup_patch',partial(buttercups,kind='patch')),)),
    ((248,116),'food',(('buttercup_meadow',partial(buttercups,kind='meadow')),)),
    ((112,128),'food',(('butter_pat_flower',partial(buttercups,kind='butter_pat')),)),
    ((160,196),'food',(('giant_buttercup',partial(buttercups,kind='giant')),)),
)
ART={}
for size,material,variants in GROUPS:
    peers=tuple(draw for _,draw in variants)
    for name,draw in variants:
        ART['noodle_flora_'+name]=registered(size,draw,peers,material)
TARGETS=targets(ART)
