"""Abandoned eggshells: hollow, irregular shells and woven nest structures."""
from dataclasses import dataclass
from functools import partial
from math import sin, cos, pi
from random import Random

from ...authoring.common_draw import Canvas
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import surface, clipped, tint, curve, cubic

INK='#655144'

@dataclass(frozen=True)
class ShellGroup:
    size: tuple[int,int]
    palette: tuple[str,str,str,str]
    # x offset from the middle, bottom offset, half width, shell height,
    # rotation of each hollow piece. Positive rotation tips right.
    shells: tuple[tuple[float,float,float,float,float],...]
    nest: bool=False
    speckle: str|None=None


def shell(c,cx,foot,r,height,angle,palette,seed,speckle=None):
    rng=Random(seed)
    # Opening lies above the rounded basal pole of the egg. Draw the back
    # jagged edge and inner wall, then the nearer broken shell wall.
    def pt(x,y):
        y-=height*.46
        return (cx+x*cos(angle)-y*sin(angle),foot-height*.54+x*sin(angle)+y*cos(angle))
    # The rim has an actual jagged break, with irregular low notches and
    # pointed remnants of the original upper shell, rather than an oval cap.
    us=(-1.,*sorted(-.90+1.80*(i+rng.uniform(.12,.88))/8 for i in range(8)),1.)
    rear=[];front=[]
    for i,u in enumerate(us):
        base=-height*.26*(1-u*u)
        tooth=(rng.uniform(.04,.23)*height if i not in (0,len(us)-1) and i%2 else 0.)
        rear.append((r*u,base-tooth))
        base=height*.17*(1-u*u)
        tooth=(rng.uniform(.025,.24)*height if i not in (0,len(us)-1) and i%2==0 else 0.)
        if -.35 < u < .23: tooth *= .35  # lower missing piece of the front wall
        front.append((r*u,base-tooth))
    inside=rear+front[::-1]
    c.poly([pt(*p) for p in inside],tint(palette[0],'#443c34',.51),INK,1.2)
    inner=rear[1:-1]
    c.poly([pt(x*.94,y+1.2) for x,y in inner]+[pt(r*.82,height*.105),pt(0,height*.29),pt(-r*.82,height*.105)],palette[0],None)
    c.line([pt(x,y) for x,y in rear],palette[-1],1.05)
    # Smooth lower shell profile with flattened resting contact. Its visible
    # face has a different (front) fractured rim, exposing the hollow inside.
    bottom=cubic((r,0),(r*1.04,height*.61),(r*.55,height*.96),(0,height*.98))
    bottom+=cubic((0,height*.98),(-r*.55,height*.98),(-r*1.04,height*.61),(-r,0))[1:]
    contour=[pt(*p) for p in front+bottom[1:]]
    mask=surface(c,contour,palette,kind='shell',seed=seed)
    d=Canvas(c.size)
    # Broken shell edges catch light. A thin shaded inner lip sits directly
    # below, creating thickness without opaque debris halos.
    d.line([pt(x,y+1.25) for x,y in front],tint(palette[1],INK,.25),1.)
    if speckle:
        for _ in range(max(10,int(r*height*.15))):
            x=rng.uniform(-r*.94,r*.94);y=rng.uniform(.08,height*.95)
            rr=rng.uniform(.40,.95)
            d.oval(pt(x,y),rr,rr*rng.uniform(.4,1.),tint(palette[1],speckle,rng.uniform(.24,.68)),None,angle=rng.uniform(0,180))
    # One short residual crack follows a notch down the face.
    if r>10:
        x,y=front[3]
        d.line([pt(x,y),pt(x+r*.10,y+height*.19),pt(x+r*.03,y+height*.28),pt(x+r*.16,y+height*.37)],tint(palette[0],INK,.35),.65)
    clipped(c,d,mask)
    c.line(contour,INK,1.15,closed=True)
    c.line([pt(*p) for p in front],palette[-1],.92)
    c.line([pt(x,y+.85) for x,y in rear],palette[1],.55)


def nest(c,cx,foot,r,seed,front=False):
    # Curving interwoven fibers echo the existing jungle nest painter's
    # circumferential twig geometry, with a low open cup for loose shells.
    rng=Random(seed)
    rx=r;ry=r*.24;cy=foot-ry-1.5
    dark='#604a33';edge='#4c392b'
    if not front:
        c.oval((cx,cy),rx,ry+2.6,'#7e6444',edge,1.2)
        c.oval((cx,cy-2),rx*.82,ry*.73,'#57432f',edge,.8)
    for j in range(65 if not front else 46):
        start=rng.uniform(pi,2*pi) if not front else rng.uniform(.04,pi-.15)
        length=rng.uniform(.27,.88)
        end=min(2*pi if not front else pi,start+length)
        u=rng.uniform(.68,1.03);v=rng.uniform(.76,1.16)
        pts=[(cx+rx*u*cos(a),cy+ry*v*sin(a)+rng.uniform(-.4,.4)) for a in [start+(end-start)*i/13 for i in range(14)]]
        col=rng.choice(('#6a5034','#9d7950','#b79665','#c3a16d','#876344'))
        c.line(pts,edge,rng.uniform(1.3,2.0));c.line(pts,col,rng.uniform(.55,1.05))
    if front:
        # Lay the forward bundle over the bases of the shells. A solid
        # narrow woven rim separates the interior from the front-facing wall.
        arc=[(cx+rx*.92*cos(a),cy+ry*.79*sin(a)-.6) for a in [i*pi/28 for i in range(29)]]
        c.line(arc,edge,4.3);c.line(arc,'#99764c',2.6)
        c.line([(x,y-.75) for x,y in arc],'#c5a26d',.7)
        for i in range(11):
            a=(i+.5)*pi/11;x=cx+rx*.92*cos(a);y=cy+ry*.79*sin(a)
            c.line([(x-2.7,y+1.4),(x+2.9,y-1.4)],'#755434',.9)
        # A few ends cross the rim or stick out, avoiding a perfect donut.
        for u in (-.86,-.55,-.25,.24,.58,.87):
            x=cx+r*u;y=cy+ry*(1-u*u)**.5
            c.line([(x-5,y-2),(x+2,y-1),(x+7,y+1)],'#826344',1.1)
            c.line([(x-5,y-2.5),(x+2,y-1.5)],'#c4a574',.55)


def eggshell_scene(spec,seed):
    c=Canvas(spec.size);w,h=spec.size;cx=w/2;foot=h-5
    if spec.nest:nest(c,cx,foot,w*.43,seed)
    for i,(x,y,r,H,angle) in enumerate(spec.shells):
        shell(c,cx+x,foot-y,r,H,angle,spec.palette,seed+19*i,spec.speckle)
    if spec.nest:nest(c,cx,foot,w*.43,seed+1,front=True)
    # A handful of recognizable curved chips lying at the base.
    rng=Random(seed+71)
    for dx in (-w*.32,w*.27,w*.38):
        x=cx+dx;y=foot-rng.uniform(1.8,4.4)
        s=rng.uniform(3,5.7)
        pts=[(x-s,y),(x-s*.4,y-s*.72),(x+s*.42,y-s*.43),(x+s*.65,y+.6),(x-.3,y+1.)]
        c.poly(pts,spec.palette[2],INK,.75);c.line(pts[1:3],spec.palette[-1],.7)
    return (c.finish(),)


SPECS={
 'incidental_songbird_eggshell_cluster':ShellGroup((82,54),('#77939b','#a9c5cd','#d6e6e8','#f0faf2'),((-17,3,11,15,-.34),(4,4,12,18,.12),(22,2,9,8,.67)),speckle='#829092'),
 'incidental_abandoned_robin_nest':ShellGroup((96,66),('#768b94','#aac5c9','#d0e5e7','#f0f7ee'),((-17,7,12,18,-.27),(6,9,13,21,.10),(25,6,9,9,.56)),True,'#6c8b8b'),
 'incidental_reptile_eggshell_scatter':ShellGroup((90,56),('#958064','#c5b49a','#e2d9bc','#f5ead2'),((-22,3,12,11,-.43),(1,5,15,25,.07),(25,2,10,12,.58)),False,'#8c7b66'),
 'incidental_split_giant_eggshell':ShellGroup((104,74),('#927c61','#c2ad89','#e1d0ac','#f7e9ce'),((17,2,21,18,.48),(-16,5,24,36,-.12)),False,'#9d8064'),
 'incidental_mottled_marsh_nest':ShellGroup((94,68),('#837b5a','#b4ad8b','#d8d2b2','#ece7d0'),((-20,7,10,15,-.40),(0,9,15,22,-.05),(21,6,10,11,.49)),True,'#6f7351'),
}
ART={name:PropArt(spec.size,partial(eggshell_scene,spec,1700+i),'bone') for i,(name,spec) in enumerate(SPECS.items())}
TARGETS=targets(ART)
