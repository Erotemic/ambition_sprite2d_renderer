"""Loose laboratory hardware for Eureka's electrical workshops."""
from functools import partial
from math import cos,sin,pi
from ...authoring.common_draw import Canvas
from ._scenery_surface_art import curve, surface, clipped, tint
from ._incidental_prop_art import PropArt, targets
from .eureka_lab_equipment import STEEL, ALLOY, BRASS

INK='#303741'


def arc(x,y,rx,ry,a0,a1):
    return [(x+rx*cos(a0+(a1-a0)*i/28),y+ry*sin(a0+(a1-a0)*i/28)) for i in range(29)]


def insulator(size,x,foot,r,H,seed,glaze):
    c=Canvas(size);top=foot-H
    # Two metal fittings are held by an axially symmetric porcelain body.
    c.box((x,foot-3.2),r*.52,3.,STEEL,INK,1.0,r=1.3)
    c.line([(x-r*.43,foot-5),(x+r*.37,foot-5)],ALLOY,.9)
    c.box((x,top+3.3),r*.32,5.,BRASS,INK,1.0,r=1.5)
    c.line([(x-r*.20,top+.8),(x+r*.21,top+.8)],'#ffe7ab',1.1)
    # Narrow central stalk and four flared sheds, each joined at the neck.
    palette=(tint(glaze,INK,.55),tint(glaze,INK,.19),glaze,tint(glaze,'#fff9e2',.8))
    pts=curve([(x-r*.39,top+7),(x-r*.39,foot-10),(x-r*.46,foot-6),
               (x+r*.46,foot-6),(x+r*.39,foot-10),(x+r*.39,top+7)],closed=True)
    surface(c,pts,palette,kind='shell',seed=seed)
    c.line(pts,INK,1.0,closed=True)
    for i in range(4):
        y=foot-10-i*(H-19)/4;rad=r*(1-.07*i)
        # A sloped upper face, overhanging rim and curved shaded underside.
        contour=curve([(x-rad*.36,y-6.4),(x-rad*.69,y-4.0),(x-rad,y-.7),
                       (x-rad*.88,y+1.8),(x,y+3.1),(x+rad*.88,y+1.8),
                       (x+rad,y-.7),(x+rad*.69,y-4.0),(x+rad*.36,y-6.4)],closed=True)
        surface(c,contour,palette,kind='shell',seed=seed+1+i)
        c.line(contour,INK,.9,closed=True)
        c.line(arc(x,y-.8,rad*.89,2.1,0,pi),palette[0],1.1)
        c.line(arc(x,y-1.6,rad*.85,1.8,pi*.10,pi*.83),palette[-1],.85)
        c.line([(x-rad*.52,y-4.0),(x-rad*.30,y-5.2)],palette[-1],1.15)
    return c.finish()


def insulators(size):
    return (insulator(size,66,70,17,53,4100,'#b78a60'),
            insulator(size,30,74,20,64,4101,'#e1d9c0'),
            insulator(size,83,75,10,38,4102,'#d5cec0'))


def valve(size,x,foot,r,H,seed):
    c=Canvas(size);top=foot-H;base=foot-11
    # Rounded glass envelope with neck sealed to a Bakelite socket.
    body=curve([(x-r*.48,base),(x-r*.87,base-6),(x-r,top+r*.93),
                (x-r*.72,top+r*.30),(x,top),(x+r*.74,top+r*.30),
                (x+r,top+r*.93),(x+r*.86,base-6),(x+r*.48,base)],closed=True)
    c.poly(body,'#384e59',INK,1.25)
    # Through the glass: a miniature anode and support rods, visible as real
    # components behind tinted reflections rather than an opaque painted icon.
    mask=surface(c,body,('#30454d','#4e747c','#7baab0','#c1d9cc'),kind='metal',seed=seed)
    d=Canvas(size)
    for s in (-1,1):
        d.line([(x+s*r*.48,base-2),(x+s*r*.48,top+r*.86)],'#413932',1.15)
        d.line([(x+s*r*.45,base-3),(x+s*r*.45,top+r*.86)],'#bca779',.6)
    d.box((x,top+(base-top)*.58),r*.48,(base-top)*.23,'#343b3f','#253035',.9,r=1.5)
    for j in (-.30,0,.30):
        d.line([(x+r*j,top+(base-top)*.36),(x+r*j,top+(base-top)*.76)],'#849a98',.7)
    d.line([(x-r*.29,base-6),(x-r*.14,base-16),(x+r*.15,base-16),(x+r*.32,base-6)],'#efbb74',1.0)
    d.oval((x,top+r*.45),r*.58,2.9,'#b7b5a2','#59645e',.7)
    d.line([(x,top+r*.45),(x,top+r*.9)],'#9e9e88',1.0)
    clipped(c,d,mask)
    d=Canvas(size)
    d.poly(curve([(x-r*.72,top+r*.50),(x-r*.49,top+r*.24),(x-r*.41,base-6),
                  (x-r*.65,base-9)],closed=True),(219,249,246,76),None)
    d.line(curve([(x-r*.68,top+r*.53),(x-r*.76,top+r*1.10),(x-r*.70,base-11)]),(222,250,247,218),1.35)
    d.line(curve([(x+r*.40,top+r*.45),(x+r*.72,top+r*.87),(x+r*.73,base-11)]),(175,222,230,140),.8)
    clipped(c,d,mask);c.line(body,INK,1.1,closed=True)
    for s in (-1,0,1):
        p=x+s*r*.42;c.box((p,foot-2.3),1.3,2.2,BRASS,INK,.65,r=.7)
    c.box((x,base+3.2),r*.77,5.1,'#473b33',INK,1.15,r=2.)
    c.line([(x-r*.65,base+.8),(x+r*.65,base+.8)],'#a19580',1.)
    c.line([(x-r*.58,base+5.6),(x+r*.58,base+5.6)],'#282b2e',.9)
    return c.finish()


def valves(size):
    return (valve(size,68,77,13,55,4210),valve(size,33,79,19,73,4211))

ART={
 'science_incidental_porcelain_insulators':PropArt((108,80),partial(insulators,(108,80)),'ceramic',True),
 'science_incidental_radio_valves':PropArt((102,85),partial(valves,(102,85)),'glass',True),
}
TARGETS=targets(ART)
