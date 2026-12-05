"""Cuttable bramble and vine assemblies, one complete cane or vine per layer."""
from functools import partial
import math
import numpy as np
from ._botanical_art import curve, stroke, poly
from ._district_props import targets
from ._town_kit import scale
from .incidental_infrastructure import layer, piece

BARK=(101,78,51)
VINE=(102,125,65)
LEAF=(92,132,67)
THORN=(169,137,85)


def leaf(c,root,tip,width,color,*,ivy=False):
    dx,dy=tip[0]-root[0],tip[1]-root[1]
    length=math.hypot(dx,dy); nx,ny=-dy/length,dx/length
    def q(t,r):return (root[0]+dx*t+nx*r*width,root[1]+dy*t+ny*r*width)
    # Three pointed lobes for ivy, serrated ovate leaflets for brambles.
    profile= ((0,0),(-.08,.35),(.20,.73),(.29,.43),(.46,.65),(.53,.32),(1,0)) if ivy else [(t,math.sin(math.pi*t)**.85*(.52 if i%2 else .40)) for i,t in enumerate(np.linspace(0,1,13))]
    left=[q(t,r) for t,r in profile];right=[q(t,-r) for t,r in profile]
    m=c.mask(lambda p:p.poly(left+right[::-1]))
    c.put(m,scale(color,.66))
    c.put(m*c.mask(lambda p:p.poly(left+[tip,root])),color)
    c.put(m*c.mask(lambda p:p.poly(right+[tip,root])),scale(color,.81))
    c.put(m*c.mask(lambda p:p.line(left[1:-1],.4)),scale(color,1.32),.8)
    c.put(m*c.mask(lambda p:p.line([root,q(.85,0)],.42)),scale(color,1.4),.76)
    veins=[(q(.25,0),edge[len(edge)//3]) for edge in (left,right)]+[(q(.50,0),edge[len(edge)//2]) for edge in (left,right)]
    c.put(m*c.mask(lambda p:[p.line(v,.28) for v in veins]),scale(color,1.18),.6)


def tapered_stem(c,pts,width,color):
    left=[];right=[]
    for i,(x,y) in enumerate(pts):
        a,b=pts[max(i-1,0)],pts[min(i+1,len(pts)-1)]
        dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy) or 1
        r=width*.5*(.18+.82*(1-i/(len(pts)-1))**.8)
        left.append((x-dy/L*r,y+dx/L*r));right.append((x+dy/L*r,y-dx/L*r))
    poly(c,left+right[::-1],scale(color,.62))
    poly(c,[(a[0]*.77+b[0]*.23,a[1]*.77+b[1]*.23) for a,b in zip(left,right)]+list(pts)[::-1],scale(color,1.24))


def cane(c,root,bend,tip,width,tag):
    rng=c.rand('bramble',tag);pts=curve(root,bend,tip,39)
    tapered_stem(c,pts,width,BARK)
    for j,i in enumerate((7,13,19,25,31)):
        x,y=pts[i];a,b=pts[i-1],pts[i+1]; dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy)
        ux,uy=dx/L,dy/L; nx,ny=-uy,ux; sign=(-1)**(j+tag)
        length=rng.uniform(8,13)
        end=(x+sign*nx*length+ux*5,y+sign*ny*length+uy*5)
        mid=(x+sign*nx*length*.55+ux*3,y+sign*ny*length*.55+uy*3)
        twig=curve((x,y),mid,end,15);tapered_stem(c,twig,1.5,BARK)
        for k in (5,10):
            px,py=twig[k]
            for s in (-1,1):
                t=(px+ux*(s*5)+nx*sign*3,py+uy*(s*5)+ny*sign*3)
                leaf(c,(px,py),t,rng.uniform(3.5,5.0),scale(LEAF,rng.uniform(.78,1.22)))
        leaf(c,end,(end[0]+sign*nx*6+ux*2,end[1]+sign*ny*6+uy*2),4.5,scale(LEAF,1.05))
    for j,i in enumerate(range(3,36,4)):
        x,y=pts[i]; a,b=pts[i-1],pts[i+1]; dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy)
        ux,uy=dx/L,dy/L;nx,ny=-uy,ux;s=(-1)**(tag+j);w=width*(1-i/45)*.40
        base=(x+s*nx*w,y+s*ny*w)
        thorn=[(base[0]-ux*1.7,base[1]-uy*1.7),(base[0]+ux*1.5,base[1]+uy*1.5),(base[0]+s*nx*4.8-ux*2.5,base[1]+s*ny*4.8-uy*2.5)]
        poly(c,thorn,scale(THORN,.69));stroke(c,[thorn[0],thorn[2]],.55,THORN)


def bramble_parts(_):
    specs=[((49,75),(20,46),(14,29),3.7),((58,75),(75,15),(105,38),3.9),((46,75),(44,18),(24,16),4.0),((62,75),(87,35),(78,14),3.8),((55,75),(38,29),(17,45),3.2),((63,75),(100,53),(109,52),3.4),((53,75),(60,30),(57,16),3.8)]
    return tuple(layer(f'cane{i}',partial(cane,root=r,bend=b,tip=t,width=w,tag=i),root=r) for i,(r,b,t,w) in enumerate(specs))


def vine(c,root,tip,tag):
    rng=c.rand('vine',tag); length=tip[1]-root[1]; dx=tip[0]-root[0]
    pts=[(root[0]+dx*t+math.sin(t*math.tau*1.15+tag*.7)*math.sin(t*math.pi)*5,root[1]+length*t) for t in np.linspace(0,1,39)]
    tapered_stem(c,pts,2.6,scale(VINE,.84))
    for j,i in enumerate(range(3,37,4)):
        i=max(2,min(37,i+rng.choice((-1,0,1))))
        x,y=pts[i]; side=(-1)**(tag+j); sz=rng.uniform(7,11)*(1-.32*i/39)
        r=(x+side*2.3,y+2.5)
        stroke(c,[(x,y),r],.8,scale(VINE,1.05))
        tip=(r[0]+side*sz*.95,r[1]+sz*.69)
        leaf(c,r,tip,sz*.86,scale(LEAF,rng.uniform(.73,1.24)),ivy=True)
        if j%3==0:
            tx=x-side*4;ty=y+3
            stem=curve((x,y),(tx,y-2),(tx,ty),11)
            stroke(c,stem,.62,scale(VINE,1.07))
            curl=[(tx+2.2*math.sin(a),ty+2.2*(1-math.cos(a))) for a in np.linspace(0,math.pi*1.65,18)]
            stroke(c,curl,.55,scale(VINE,1.07))


def vine_parts(_):
    specs=[((16,4),(21,71)),((30,4),(26,95)),((45,4),(51,81)),((59,4),(58,108)),((73,4),(70,86)),((86,4),(91,100)),((101,4),(98,62))]
    return tuple(layer(f'vine{i}',partial(vine,root=r,tip=t,tag=i),root=r) for i,(r,t) in enumerate(specs))


PIECES={
    'incidental_thorn_bramble_barrier':piece((-6,-8,130,81),bramble_parts,('vegetation','barrier')),
    'incidental_hanging_vine_curtain':piece((0,0,117,114),vine_parts,('vegetation','vine')),
}
TARGETS=targets(PIECES,{})
