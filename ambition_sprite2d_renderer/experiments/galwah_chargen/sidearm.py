"""Galwah's concept-art field gear, projected from his actual belt surface.

The leather and the exposed grip are separate worn parts. The drawn pistol
uses the existing rigid grip socket; these are visual props, not weapon IK.
"""
from __future__ import annotations

import math
from ...chargen.drawkit import Part
from ...chargen.geometry import add3, scale3, loft_region, wrap180
from ...chargen.svgout import FINE, INK

LEATHER='#69452f'
DARK='#3e2b24'
EDGE='#a97545'
BRASS='#e9ad43'
METAL='#53515a'


def holster_origin(ctx):
    f=ctx.fig
    a=-58.*ctx.view.lateral
    # Use the same belt shell as the buckle: the coat is NOT the attachment.
    return a,f.torso.shell(1.6*f.k).point(a,f.y_belt+.018*f.T,.15*f.k)


def holster_grip_point(ctx):
    """Exposed grip center in body space, shared by painting and posing."""
    a,origin=holster_origin(ctx); k=ctx.fig.k
    theta=math.radians(a)
    tangent=(math.cos(theta),0.,-math.sin(theta))
    normal=(math.sin(theta),0.,math.cos(theta))
    return add3(origin,add3(scale3(tangent,-1.15*k),
                           add3((0.,-2.45*k,0.),scale3(normal,.55*k))))


def field_gear(ctx,zmap):
    """Belt through the open front, right-hip leather, and exposed pistol grip.

    The real right side is reversed in the mirror-source art before the
    publisher flips that art for left-facing rows.
    """
    f=ctx.fig; k=f.k; y=f.y_belt+.018*f.T
    shell=f.torso.shell(1.6*k)
    belt=ctx.new()
    if ctx.view.c>.10:
        # The coat is painted above the belt and occludes its covered arc.
        belt.region(loft_region(ctx.view,shell,y-1.2*k,y+1.2*k,
                    lambda a,h:(58.-abs(wrap180(a)))*.2,step=.15*k),LEATHER,outline=FINE*.8)
        center=shell.point(0.,y,.35*k)
        def rect(rx,ry):
            return [ctx.p(add3(center,(x*k,z*k,0.))) for x,z in ((-rx,-ry),(rx,-ry),(rx,ry),(-rx,ry))]
        belt.region([rect(1.85,1.5)],BRASS,outline=FINE*.8)
        belt.flat([rect(1.10,.80)],DARK)
        belt.line([rect(1.6,1.25)[0],rect(1.6,1.25)[1]],'#ffe3a1',FINE*.65,smooth=False)
    out=[Part('field_belt','torso',32.12,belt.els,'Leather belt',depth_layer='fixed')]
    a,origin=holster_origin(ctx)
    if ctx.view.facing(a)<=.08:
        # The solid coat covers the far hip; do not paint gear through it.
        return out
    theta=math.radians(a)
    tangent=(math.cos(theta),0.,-math.sin(theta))
    normal=(math.sin(theta),0.,math.cos(theta))
    def project(x,v,d=0.):
        return ctx.p(add3(origin,add3(scale3(tangent,x*k),add3((0.,v*k,0.),scale3(normal,d*k)))))
    def poly(p,points,color,*,depth=.35,ink=True):
        p.region([[project(x,v,depth) for x,v in points]],color,ink=ink,outline=FINE*.8)
    def line(p,points,color,width=FINE*.8,depth=.7):
        p.line([project(x,v,depth) for x,v in points],color,width,smooth=False)
    def stud(p,x,v,depth=.8):
        pos=project(x,v,depth)
        p.dot(pos,.68*k,DARK);p.dot(pos,.49*k,BRASS)
    # Holster sleeve opens at the top, with a belt loop and diagonal flap.
    # The body is deliberately compact; it must not read as a long scabbard.
    h=ctx.new()
    poly(h,[(-2.5,-1.4),(2.2,-1.4),(2.2,4.2),(-2.3,4.2)],DARK)
    poly(h,[(-3.6,1.2),(2.9,1.2),(3.25,5.5),(1.9,14.8),(-1.9,15.6),(-3.3,13.9)],LEATHER,depth=.55)
    poly(h,[(1.7,3.1),(3.25,5.5),(1.9,14.8),(-1.9,15.6),(-1.4,13.9),(.8,6.2)],DARK,depth=.65,ink=False)
    line(h,[(-2.7,3.4),(-2.35,12.9),(-1.4,14.3)],EDGE)
    poly(h,[(-3.75,1.3),(2.9,1.3),(2.8,4.8),(-.3,7.0),(-3.5,4.9)],'#805337',depth=.8)
    line(h,[(-3.1,2.1),(2.2,2.1),(2.1,4.1),(-.3,5.8)],EDGE,depth=.9)
    stud(h,-.3,5.25,1.)
    stud(h,-.4,13.7)
    grip=ctx.new()
    # Exposed grip and a suggestion of the metal receiver; the rest is
    # occluded by the leather. It shares the worn/held visibility transfer.
    poly(grip,[(-2.45,1.7),(-3.05,-4.7),(-2.05,-5.6),(1.2,-5.25),(2.0,-2.5),(.9,2.2)],DARK,depth=.36)
    poly(grip,[(-2.15,-4.65),(.45,-4.3),(1.1,-2.9),(.25,.8),(-1.65,.8)],LEATHER,depth=.48,ink=False)
    line(grip,[(-2.,-4.3),(.25,-4.),(.65,-2.8)],EDGE,depth=.5)
    poly(grip,[(.8,-2.6),(2.7,-2.8),(3.1,.6),(1.,1.5)],METAL,depth=.5)
    stud(grip,-1.15,-2.45,.55)
    # Worn grip below the holster's flap, which masks the lower receiver.
    return out+[Part('holstered_pistol','torso',32.2,grip.els,'Holstered sidearm',
                     'holstered_pistol_vis',1,depth_layer='fixed'),
                Part('field_holster','torso',32.3,h.els,'Right-hip leather holster',depth_layer='fixed')]


def pistol_art(k):
    """Compact period-inspired *sprite* sidearm, with warm brass ornament.

    All shapes are decorative vector art in the existing grip-local units.
    """
    ink=(34,22,48,255); steel=(74,73,82,255); steel_light=(132,130,137,255)
    wood=(113,75,48,255); gold=(222,172,82,255); dark=(58,39,32,255)
    def paint(d):
        k.poly(d,[(-3.1,-3.3),(2.2,-3.1),(1.4,4.8),(-2.6,5.3),(-4.,4.2)],wood,ink,1.)
        k.line(d,[(-3.0,-1.1),(-2.25,3.5),(.35,3.7)],gold,.55)
        k.oval(d,(-1.4,2.4),.55,.55,gold)
        k.rrect(d,-3.3,-4.8,14.2,-1.35,.7,steel,ink,.95)
        k.poly(d,[(-3.15,-4.4),(-1.6,-5.3),(2.7,-5.3),(4.3,-3.2),(2.8,-1.4),(-3.3,-1.4)],steel,ink,.8)
        k.line(d,[(3.9,-4.0),(13.5,-4.0)],steel_light,.6)
        k.line(d,[(3.7,-2.0),(13.5,-2.0)],gold,.52)
        k.rrect(d,12.8,-4.7,15.1,-1.55,.35,steel,ink,.7)
        k.line(d,[(4.0,-3.0),(5.1,-3.7),(6.0,-3.0),(7.2,-3.7),(8.4,-3.0),(9.4,-3.5),(10.5,-2.9)],gold,.4)
        k.stroke(d,[(1.3,-.95),(4.65,-.6),(4.4,1.65),(2.1,2.25)],ink,1.05)
        k.stroke(d,[(1.3,-.95),(4.65,-.6),(4.4,1.65),(2.1,2.25)],gold,.48)
    return k.piece(('concept_sidearm',),paint)
