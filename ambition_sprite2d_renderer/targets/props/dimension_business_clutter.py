"""Office waste and incidental paperwork for Records & Processing."""
from functools import partial
from math import cos,sin,pi
from random import Random
from ...authoring.common_draw import Canvas
from ._scenery_surface_art import surface, clipped
from ._incidental_prop_art import PropArt, targets
from .business_props import STEEL, STEEL_DARK, STEEL_LIGHT

INK='#4c4548'
PAPER_PAL=('#9f9587','#c5bbae','#e3dace','#f9f1e4')


def paper(c,x,y,rx,ry,angle,seed):
    """A scrunched sheet with a coherent folded polygon mesh and curled tabs."""
    rng=Random(seed);a=angle*pi/180
    def pt(u,v):return (x+rx*u*cos(a)-ry*v*sin(a),y+rx*u*sin(a)+ry*v*cos(a))
    # Vary the outline and fold axis per sheet; concentrate the contrast on
    # a few creases and folded corners, not a radial set of rock-like facets.
    boundary=[(-.90,-.10),(-.84,-.62),(-.43,-.92),(-.14,-.76),(.37,-.95),(.78,-.58),
              (.95,-.18),(.77,.19),(.90,.57),(.35,.88),(-.04,.70),(-.51,.95),(-.87,.53),(-.98,.18)]
    boundary=[(u+rng.uniform(-.06,.06),v+rng.uniform(-.07,.07)) for u,v in boundary]
    pts=[pt(*q) for q in boundary]
    c.poly(pts,PAPER_PAL[2],INK,.85)
    # Three overlapping folds with a curved highlight and shadow crease.
    corner=pt(-.24,-.08);right=pt(.50,.22);tip=pt(.19,-.28)
    c.poly([pts[1],pts[2],pts[3],tip,corner],PAPER_PAL[-1],None)
    c.poly([pts[3],pts[4],pts[5],pts[6],tip],PAPER_PAL[1],None)
    c.poly([pts[6],pts[7],pts[8],pts[9],right,tip],PAPER_PAL[-1],None)
    c.poly([pts[9],pts[10],pts[11],corner,right],PAPER_PAL[1],None)
    c.poly([pts[11],pts[12],pts[13],pts[0],corner],PAPER_PAL[-1],None)
    c.poly([corner,tip,right],PAPER_PAL[0],None)
    c.line([pts[2],corner,pt(-.37,.29),pts[11]],'#a39788',.68)
    c.line([pts[4],tip,pt(.40,-.06),pts[6]],'#f7f0e2',.9)
    c.line([corner,pt(.06,.10),right,pts[9]],'#f4e9d5',.9)
    c.line([pts[12],pt(-.58,.33),corner],'#b4a797',.75)
    # Creased printed marks follow individual paper panels.
    if rx>8:
        for j in range(3):
            u=-.62+j*.12;v=-.42+j*.15
            c.line([pt(u,v),pt(u+.29,v-.06)],'#a29a8b',.55)
        for j in range(2):
            c.line([pt(.49,.02+j*.13),pt(.73,-.035+j*.13)],'#aaa191',.5)
    c.line(pts,INK,.85,closed=True)


def wad(size,x,y,rx,ry,angle,seed):
    c=Canvas(size);paper(c,x,y,rx,ry,angle,seed);return c.finish()


def wastepaper(size):
    # The lower sheets sit on the floor; the others are a compact irregular pile.
    return tuple(wad(size,*s,4500+i) for i,s in enumerate(((35,35,13,12,-17),(54,36,15,12,24),
        (21,50,12,10,-9),(45,48,15,12,-24),(69,49,12,11,36))))


def wastebasket(size):
    c=Canvas(size);w,h=size;x=w/2;top=24;foot=h-4;R=27;r=19;ry=7
    # Hollow lip, rear wall and contents visible behind the front wire mesh.
    c.oval((x,top),R,ry,STEEL_DARK,INK,1.3)
    c.oval((x,top),R-2.3,ry-2.2,'#3d3b41',None)
    for i,(dx,dy,rr,hh,a) in enumerate(((-14,-5,13,12,-22),(3,-8,14,12,13),(16,-1,10,10,37),(0,4,15,10,-8))):
        paper(c,x+dx,top+dy,rr,hh,a,4600+i)
    # Body is wire mesh: render a dark inner lining, then individually
    # crossing wires following the tapered cylindrical surface.
    def xy(u,t):
        rr=R+(r-R)*t
        return (x+rr*u,top+(foot-top-6)*t+ry*(1-.30*t)*(1-u*u)**.5)
    ts=[i/32 for i in range(33)];us=[-1+2*i/32 for i in range(33)]
    contour=[xy(-1,t) for t in ts]+[xy(u,1) for u in us]+[xy(1,t) for t in ts[::-1]]+[xy(u,0) for u in us[::-1]]
    c.poly(contour,'#47444c',INK,1.0)
    mask=surface(c,contour,('#393740','#5f5c68','#8a8892'),kind='metal',seed=4609)
    d=Canvas(size)
    # Small paper wads visible through the lattice, clipped to the body.
    for i,(px,py,rx,ry_,a) in enumerate(((x-9,top+16,12,11,9),(x+11,top+30,10,10,-17),(x-4,foot-14,14,11,24))):
        paper(d,px,py,rx,ry_,a,4630+i)
    # mesh cross-hatch on the same curved parameterization. Its dense wire
    # spacing remains readable at small sprite scale.
    for k in range(-11,12):
        for sign in (-1,1):
            p=[xy(k*.20+sign*.76*t,t) for t in ts if -1<=k*.20+sign*.76*t<=1]
            if len(p)>1:
                d.line(p,STEEL_DARK,1.7);d.line([(a-.35,b-.30) for a,b in p],STEEL_LIGHT,.75)
    clipped(c,d,mask)
    # Bound top and bottom rims; the front lip masks the paper as it should.
    for t in (0,1):
        pts=[xy(u,t) for u in us]
        c.line(pts,INK,4.1);c.line(pts,STEEL,2.7);c.line([(a,b-.8) for a,b in pts],STEEL_LIGHT,.9)
    c.line([xy(-1,t) for t in ts],INK,2.3);c.line([xy(1,t) for t in ts],INK,2.3)
    return (c.finish(),)

ART={
 'business_incidental_wastepaper_heap':PropArt((92,66),partial(wastepaper,(92,66)),'paper',True),
 'business_incidental_wastebasket':PropArt((76,86),partial(wastebasket,(76,86)),'metal'),
}
TARGETS=targets(ART)
