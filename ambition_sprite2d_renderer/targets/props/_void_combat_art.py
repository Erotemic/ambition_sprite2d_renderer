"""Reusable geometric Void combat material. Strictly achromatic, no liquid.

All artists use the same local-space primitives. A strike is an activation
cue (including on whiff), not a confirmed hit. In a swing-space sprite its
long axis is +X; the caller owns the world orientation and gameplay volume.
"""
from __future__ import annotations

import math
from ...authoring.fx_motion import Effect, fade, particles, polar
from ...authoring.rig import smoothstep

BLACK=(5,5,5)
EDGE=(245,245,245)
WHITE=(255,255,255)
GRAY=(145,145,145)
DARK=(35,35,35)


def _vadd(a,b):return a[0]+b[0],a[1]+b[1]
def _mul(a,s):return a[0]*s,a[1]*s

def facet(c, center, angle, length, width, alpha=1., *, hollow=False):
    """Tapered rhomboid with a luminous rim, not a colored sparkle."""
    v=(math.cos(angle),math.sin(angle)); n=(-v[1],v[0])
    def P(x,y):return _vadd(center,_vadd(_mul(v,x),_mul(n,y)))
    points=[P(-length*.40,0),P(-length*.08,-width),P(length*.60,0),P(length*.10,width)]
    c.poly(points,WHITE,alpha)
    inset=[P(-length*.27,0),P(-length*.06,-width*.56),P(length*.41,0),P(length*.06,width*.56)]
    c.poly(inset,BLACK,alpha)
    if not hollow:
        c.poly([inset[0],inset[1],inset[2],P(0,0)],WHITE,alpha)


def blade(c, points, widths, alpha=1., *, dark_core=True):
    """A single tapered blade with a white contour and black interior."""
    if alpha<=.003:return
    c.ribbon(points,widths,WHITE,alpha)
    if dark_core:
        c.ribbon(points,[max(.02,w*.52) for w in widths],BLACK,alpha)
        # A broad emissive surface, not a thin outlined wireframe.
        c.ribbon(points,[max(.02,w*.12) for w in widths],GRAY,alpha*.45)


def broken_ring(c, origin, rx, ry, phase, alpha=1., *, angle=0., width=2., segments=4):
    """An expanding spatial fracture contour with deliberately open gaps."""
    if alpha<=.003:return
    ca,sa=math.cos(angle),math.sin(angle)
    def at(a):
        x,y=rx*math.cos(a),ry*math.sin(a)
        return origin[0]+ca*x-sa*y,origin[1]+sa*x+ca*y
    for i in range(segments):
        start=math.tau*i/segments+phase
        end=start+math.tau/segments*(.75+.10*math.sin(i*2.3))
        pts=[at(start+(end-start)*j/30) for j in range(31)]
        c.line(pts,BLACK,width+2.5,alpha*.9)
        c.line(pts,WHITE,width,alpha)


def compression(c, origin, p, *, radius=24., angle=0., aspect=.68, strength=1.):
    """Short sharp release: black core, paired luminous edges and shear rays."""
    a=fade(p,.06,.68)*strength
    if a<=.003:return
    expansion=1+.50*smoothstep(p)
    c.glow(origin,radius*1.6,WHITE,.30*a,aspect=aspect)
    broken_ring(c,origin,radius*.52*expansion,radius*.36*expansion,p*.36,a,
                angle=angle,width=2.7*(1-.5*p),segments=3)
    for i,part in enumerate(particles(193,8)):
        theta=part.angle+angle
        reach=radius*(.66+.62*part.speed)*expansion
        root=polar(origin,theta,radius*.13+radius*.36*p,aspect)
        tip=polar(origin,theta,reach,aspect)
        pts=[root,polar(origin,theta-.06,reach*.56,aspect),tip]
        w=(1.6+part.size*1.9)*(1-.65*p)
        blade(c,pts,[.10,w,.02],a)
    c.ellipse(origin,radius*.17*(1-.4*p),radius*.13*(1-.4*p),BLACK,a)
    c.glint(origin,radius*.72*(1-.65*p),WHITE,a,angle=angle+.17,aspect=.74,arms=4)


def fragment_spray(c, origin, p, *, radius=45., angle=0., aspect=.85, count=12, seed=481, upward=False):
    """Stable identities; fragments expand out of the release and dissolve."""
    q=smoothstep(p)
    for i,part in enumerate(particles(seed,count)):
        theta=part.angle+angle
        distance=radius*(.21+.79*q)*(.5+.5*part.speed)
        x,y=polar(origin,theta,distance,aspect)
        if upward:y-=radius*.28*p
        a=fade(p,.38+part.delay*.2,1.)
        length=(5.+9.*part.size)*(1-.72*p)
        facet(c,(x,y),theta+part.spin*p*.3,length,max(.8,length*.21),a,hollow=i%3==0)
