"""Noodle pantry materials: toasted bread, garlic, butter and olive oil.

All geometry is authored in local pixels and uses the common particle,
flutter and liquid-surface painters. Contact points are independent of the
camera; a returning drop merges at the contact plane. No baked ground shadows.
"""
from __future__ import annotations

import math

from .butter_effects import BUTTER, _pool
from .fx_motion import Effect, Particle, Point, fade, particles, polar, trajectory
from .material_bursts import (
    CrownSheet, LiquidMaterial, LiquidSurface, _draw_crown, flutter, mix,
)
from .rig import clamp, smoothstep

TAU = math.tau
CRUST = (174, 93, 35)
CRUMB = (255, 225, 158)
OLIVE = LiquidMaterial((111, 105, 27), (190, 173, 40), (249, 224, 105), (255, 255, 211))
OLIVE_DEEP = LiquidMaterial((82, 92, 23), (154, 151, 38), (225, 208, 83), (255, 248, 190))


def _local(center: Point, angle: float, x: float, y: float) -> Point:
    co, si = math.cos(angle), math.sin(angle)
    return center[0]+co*x-si*y, center[1]+si*x+co*y


def _flight(origin: Point, part: Particle, age: float, speed: float, gravity: float=24.) -> Point:
    power=(.32+.68*part.tone**.65)*(1-.42*max(0.,math.sin(part.angle)))
    return trajectory(origin,part,age+part.delay,speed*power,gravity=gravity,drag=4.8)


# Shared cut profile in units of the cross-sectional radius. Both halves use
# these very same vertices at the seam. At age zero they exactly meet.
CUT = ((-.22,-1.),(.13,-.64),(-.12,-.30),(.25,.02),(-.18,.37),(.12,.73),(-.06,1.))


def snap_poses(origin: Point, p: float):
    """Rigid poses of the two halves, relative to their matching cut."""
    travel=31*(1-math.exp(-5*p))
    lift=-14*math.sin(math.pi*p)+18*p*p
    return (((origin[0]-travel,origin[1]+lift),-.94*p),
            ((origin[0]+travel,origin[1]+lift),.97*p))


def cut_profile(seam: Point, angle: float, radius: float) -> list[Point]:
    return [_local(seam,angle,x*radius,y*radius) for x,y in CUT]


def snap_seams(origin: Point, p: float, radius: float=5.2):
    """The matching fracture contours of the two tumbling halves."""
    return tuple(cut_profile(seam,angle,radius) for seam,angle in snap_poses(origin,p))


def _stick(c: Effect, seam: Point, length: float, radius: float, angle: float,
           side: int, roll: float, alpha: float, *, broken: bool=True, variant: int=0) -> None:
    """One baked rod, extending away from its cut end along the local x axis."""
    if alpha<=.003:
        return
    # The taper and slight bend vary along the rod, not from frame to frame.
    def at(x,y): return _local(seam,angle,side*x,y)
    def mid(u): return radius*.11*math.sin(math.pi*u)*math.sin(variant+1.)
    def half(u): return radius*(1-.16*u+.055*math.sin(9*u+variant))*math.sqrt(max(0.,1-clamp((u-.87)/.13)**2))
    def path(v):
        return [at(length*u,mid(u)+v*half(u)) for u in (i/30 for i in range(31))]
    # Mirroring the local longitudinal coordinate must not mirror the cut.
    edge=cut_profile(seam,angle,radius) if broken else [at(-.5*radius*math.sqrt(max(0.,1-y*y)),y*radius) for _,y in CUT]
    top,bottom=path(-1),path(1)
    top[0]=edge[0]; bottom[0]=edge[-1]
    shell=top+bottom[::-1]+edge[-2:0:-1]
    base=mix((209,136,53),(244,186,98),.55+.28*math.cos(roll))
    c.poly(shell,(103,54,25),alpha)
    # Longitudinal material bands share the same curved profile; the rod is
    # golden at its shoulder and toasted on the underside.
    bands=((-.89,-.48,mix(base,(255,221,139),.66)),
           (-.48,.16,mix(base,(255,221,139),.23)),
           (.16,.59,base),(.59,.91,mix(base,CRUST,.64)))
    for lo,hi,col in bands:
        a,b=path(lo),path(hi)
        # Follow the snapped edge at the root. Narrow the crust inset to
        # expose a pale, textured cross-section.
        a[0]=at(radius*.30,lo*radius); b[0]=at(radius*.30,hi*radius)
        c.poly(a+b[::-1],col,alpha)
    if broken:
        rim=[at(radius*(.45+.20*math.cos(math.pi*y)),y*radius*.91) for _,y in CUT]
        c.poly(edge+rim[::-1],mix(CRUMB,(183,122,60),.22+.16*math.sin(roll)),alpha)
        for j in range(3):
            y=(-.56+j*.53)*radius
            c.ellipse(at(radius*.23,y),max(.45,radius*.11),radius*.12,(181,127,71),alpha*.85)
    else:
        c.line([at(.2*radius,-radius*.6),at(radius*.32,0),at(.2*radius,radius*.6)],base,.6,alpha)
    # Toasted blisters and small coarse salt grains attached to the crust.
    for j in range(max(3,int(length*.52))):
        u=.13+.73*(j+.45)/max(3,int(length*.52))
        y=mid(u)+half(u)*.62*math.sin(j*2.41+variant+roll)
        r=.40+.34*(.5+.5*math.sin(j*1.9+variant))
        c.ellipse(at(length*u,y),r*1.4,r,mix(CRUST,base,.20),alpha*.90)
        if j%4==1:
            c.ellipse(at(length*u+.6,y-1.1),.48,.38,CRUMB,alpha*.90)
    c.line([at(length*u,mid(u)-half(u)*.56) for u in (.10,.20,.36,.50,.66,.80)],
           (255,219,144),.75,alpha*.80)


def _crumb(c: Effect, pos: Point, radius: float, angle: float, alpha: float, variant: int) -> None:
    if radius<.22 or alpha<=.003:
        return
    pts=[polar(pos,angle+TAU*j/6,radius*(.76+.24*math.sin(j*2.3+variant))) for j in range(6)]
    c.poly(pts,CRUST,alpha)
    c.poly([pos]+pts[2:6],CRUMB,alpha*.91)
    c.ellipse((pos[0]-.2*radius,pos[1]+.1*radius),.20*radius,.15*radius,(185,135,78),alpha*.85)


def paint_breadstick_snap(c: Effect,p: float,origin: Point) -> None:
    # Matched left/right cut profiles separate under one impulse.
    radius=5.2
    for side,(pos,angle) in zip((-1,1),snap_poses(origin,p)):
        # The two outer tips stay within the authored frame throughout.
        _stick(c,pos,23.,radius,angle,side,1.8*p,fade(p,.66,.99),variant=1 if side>0 else 0)
    for i,part in enumerate(particles(901,29)):
        age=p+.03-.45*part.delay
        if age<=0:
            continue
        pos=_flight(origin,part,age,210,25.)
        _crumb(c,pos,(.7+1.65*part.size)*(1-.4*age),part.angle+age*part.spin,
               smoothstep(age/.08)*fade(p,.54+.16*part.tone,.98),i)


def paint_breadstick_burst(c: Effect,p: float,origin: Point) -> None:
    for i,part in enumerate(particles(902,11,-.7)):
        age=p+.07-part.delay*.45
        if age<=0:
            continue
        pos=_flight(origin,part,age,236,22.)
        length=10+9*part.size
        _stick(c,pos,length,2.4+1.1*part.size,part.angle+part.spin*age*1.35,
               1 if i%2 else -1,age*(3+i%3),smoothstep(age/.05)*fade(p,.64,.99),variant=i)
    for i,part in enumerate(particles(903,36)):
        age=p+.045-part.delay*.5
        if age<=0:
            continue
        _crumb(c,_flight(origin,part,age,238,26.),.65+1.2*part.size,
               part.angle+age*part.spin,smoothstep(age/.055)*fade(p,.53+.18*part.tone,.99),i)


def _clove(c: Effect, center: Point, length: float, width: float, angle: float,
           roll: float, alpha: float, variant: int) -> None:
    """Curved garlic clove with an asymmetric fleshy body and tapered tip."""
    if alpha<=.003:
        return
    projection=.68+.32*abs(math.cos(roll))
    def at(u,v):
        bend=width*(.09*math.sin(math.pi*u)-.22*u**2)
        half=width*.5*(math.sin(math.pi*u)**.51)*(.67+.91*(1-u))
        return _local(center,angle,length*(u-.46),bend+projection*v*half)
    def path(v): return [at(i/36,v) for i in range(37)]
    dark=(152,118,93); mid=(225,200,153); lit=(255,247,211)
    if variant%3==1:
        dark=(143,92,95); mid=(225,180,171); lit=(255,235,216)
    c.poly(path(-1)+path(1)[::-1],dark,alpha)
    c.poly(path(-.89)+path(.86)[::-1],mid,alpha)
    c.poly(path(-.88)+path(.19)[::-1],lit,alpha)
    c.poly(path(.20)+path(.66)[::-1],mix(mid,lit,.40),alpha)
    # Natural fine skin seams converge to the same root and pointed apex.
    for v in (-.53,.38,.72):
        c.line([at(u,v) for u in (.09,.24,.42,.61,.79,.93)],mix(mid,dark,.35),.47,alpha*.82)
    basal=at(.095,0.)
    c.ellipse(basal,width*.20,width*.13,(186,149,108),alpha)
    c.ellipse(basal,width*.105,width*.072,(132,101,70),alpha*.85)
    c.line([at(.28,-.70),at(.47,-.76),at(.61,-.68)],(255,253,232),.70,alpha*.80)


def _peel(c: Effect,part: Particle,p: float,origin: Point,i: int,*,speed: float=233.) -> None:
    pose=flutter(origin,part,p,speed=speed,gravity=15.,airy=6.5)
    if pose is None:
        return
    # Curled translucent papery skin with a tapered, torn silhouette.
    length=12+9*part.size
    width=6+4*part.size
    hue=((235,213,191),(221,177,171),(251,238,215))[i%3]
    # A tapered concave shell with a curling edge. Each cross-section
    # rotates with the pose; the root and apex stay attached to its spine.
    def at(u,v):
        face=pose.facing+.62*pose.bend*(u-.5)
        bend=.31*width*pose.bend*(u-.46)**2
        shape=(math.sin(math.pi*u)**.62)*(.65+.65*(1-u))
        ragged=1-.14*(.5+.5*math.sin(31*u+v*1.7+i))
        return _local(pose.center,pose.angle,length*(u-.5),bend+v*width*.5*shape*ragged*face)
    steps=[j/24 for j in range(25)]
    a=[at(u,-1) for u in steps]; b=[at(u,1) for u in steps]; spine=[at(u,.12) for u in steps]
    dark=mix(hue,(128,88,76),.44)
    c.poly(a+b[::-1],dark,pose.opacity*.87)
    c.poly(a+spine[::-1],mix(hue,(255,251,233),.42 if pose.facing>=0 else .10),pose.opacity*.88)
    c.poly(b+spine[::-1],mix(hue,dark,.24 if pose.facing>=0 else .48),pose.opacity*.83)
    c.line(spine,dark,.48,pose.opacity*.57)
    for v in (-.55,.59):
        c.line([at(u,v) for u in (.13,.23,.4,.57,.76,.90)],mix(hue,dark,.35),.38,pose.opacity*.68)


def paint_garlic_burst(c: Effect,p: float,origin: Point) -> None:
    for i,part in enumerate(particles(905,10,-.6)):
        age=p+.075-.5*part.delay
        if age<=0:
            continue
        _clove(c,_flight(origin,part,age,251,20.),13+8*part.size,7+3.6*part.size,
               part.angle+part.spin*age*1.45,part.tone*TAU+age*5.,
               smoothstep(age/.07)*fade(p,.64+.12*part.tone,.99),i)
    for i,part in enumerate(particles(906,12,-1.1)):
        _peel(c,part,p,origin,i,speed=278.)


def paint_garlic_peel(c: Effect,p: float,origin: Point) -> None:
    for i,part in enumerate(particles(907,21,-math.pi/2)):
        _peel(c,part,p,origin,i,speed=245.)


def paint_butter_sizzle(c: Effect,p: float,origin: Point) -> None:
    """A thin butter pool froths continuously and sheds tiny hot droplets."""
    p%=1.
    ox,oy=origin
    surface=LiquidSurface(c)
    _pool(surface,origin,43.,5.,TAU*p,ripple=.06)
    for i in range(19):
        u=(3*p+(i*.61803398875)%1)%1
        x=ox-37+74*(i/18)
        r=(1.5+1.2*(i%4)/3)*math.sin(math.pi*min(1.,u/.71))
        if r>.1 and u<.71:
            surface.drop((x,oy-r*.66),r,r*.82)
            surface.fold([(x-r*.5,oy-r),(x+r*.2,oy-r*1.4)],.70,.74)
    surface.finish(BUTTER,.91)
    # Pale irregular foam gathers around the hotter liquid edge.
    for i in range(26):
        u=(3*p+(i*.38196601125)%1)%1
        a=math.sin(math.pi*u)**.7
        x=ox-37+74*((i*.38196601125)%1)
        y=oy-1.3+2.7*math.sin(i*2.7)
        r=(.8+1.35*(i%5)/4)*a
        c.ellipse((x,y),r*1.25,r*.65,(253,235,170),a*.84)
        c.arc((x,y),r*.91,3.3,2.0,.46,(255,254,221),a*.88,aspect=.63)
    for i in range(25):
        u=(2*p+(i*.61803398875)%1)%1
        a=math.sin(math.pi*u)**1.25
        x=ox-36+72*((i*.173)%1)+7*math.sin(i*2.4)*u
        y=oy-3-(10+19*(i%5)/4)*4*u*(1-u)
        r=(.65+.80*(i%3)/2)*a
        c.ellipse((x,y),r,r*.81,(234,170,50),a*.9)
        c.ellipse((x-.22*r,y-.27*r),r*.48,r*.41,(255,249,196),a*.93)
    # Thin steam curls are deliberately restrained; butter foams more than it
    # produces the large clouds of a boiling broth.
    for i in range(4):
        u=(p+i/4)%1
        opacity=math.sin(math.pi*u)**2*.38
        pts=[(ox+(i-1.5)*16+7*math.sin(TAU*(u-v*.50)+i)*v,
              oy-8-35*u-14*v) for v in (j/18 for j in range(19))]
        c.ribbon(pts,[.1+1.7*math.sin(math.pi*j/18) for j in range(19)],(255,247,221),opacity)


def paint_butter_skid(c: Effect,p: float,origin: Point) -> None:
    """Directional slick swept backward from a forward-moving foot contact."""
    ox,oy=origin
    q=smoothstep((p+.08)/.29)
    reach=12+68*q
    # Anchor is offset toward the advancing foot; the streak stays behind it.
    surface=LiquidSurface(c)
    upper=[];lower=[]
    for i in range(61):
        u=i/60
        x=ox-reach*u
        w=(1.5+5.4*math.sin(math.pi*u)**.75)*(1-.35*u)
        upper.append((x,oy-w*(1+.17*math.sin(17*u-4*p))))
        lower.append((x,oy+.5*w*(1+.12*math.sin(19*u+p*3))))
    surface.poly(upper+lower[::-1])
    for j in range(3):
        surface.fold([(ox-reach*u,oy-(1+j*1.1)*math.sin(math.pi*u)+.4*math.sin(13*u+j))
                      for u in (.08,.17,.28,.42,.58,.77,.92)],.75,.67)
    surface.finish(BUTTER,fade(p,.53,.99))
    drops=LiquidSurface(c)
    for i,part in enumerate(particles(908,20,-2.65,1.15)):
        age=p+.035-.5*part.delay
        if age<=0:
            continue
        speed=178*(.47+.53*part.tone)*part.speed
        dist=(1-math.exp(-3.7*age))/3.7
        vx=math.cos(part.angle)*speed; vy=math.sin(part.angle)*speed*1.46
        x=ox-2+vx*dist; y=oy+vy*dist+96*age*age
        r=(.7+1.8*part.size)*smoothstep(age/.07)*fade(p,.51,.97)*fade(y-oy,-2,1)
        drops.drop((x,y),r*1.7,r,math.atan2(vy*math.exp(-3.7*age)+192*age,vx),taper=.38)
    drops.finish(BUTTER,fade(p,.63,.99))


# Olive oil is rendered as thin sheets rather than opaque butter. The narrow
# fingers form from the same shared crown geometry used for the other liquids.
OIL_CROWNS=(
    CrownSheet(((-47,-8),(-45,-25),(-33,-17),(-35,-52),(-24,-38),(-22,-19),(-8,-32),(3,-9)),(-32,8),0.,.93,-5.,.90),
    CrownSheet(((-8,-9),(-13,-33),(-3,-58),(6,-41),(10,-23),(22,-48),(34,-30),(46,-15),(48,-6)),(-8,34),.025,1.,7.,1.),
)


def paint_olive_oil_splash(c: Effect,p: float,origin: Point) -> None:
    ox,oy=origin
    q=smoothstep((p+.07)/.31)
    opacity=fade(p,.56,.99)
    pool=LiquidSurface(c)
    _pool(pool,origin,12+35*q,2.4+1.3*q,2.3*p,ripple=.10)
    pool.finish(OLIVE_DEEP,opacity*.77)
    for i,sheet in enumerate(OIL_CROWNS):
        surface=LiquidSurface(c)
        _draw_crown(surface,sheet,origin,p,False,i)
        surface.finish(OLIVE if i else OLIVE_DEEP,opacity*(.71 if i else .51))
    drops=LiquidSurface(c)
    for i,part in enumerate(particles(909,39,-math.pi/2,2.98)):
        age=p+.045-.55*part.delay
        if age<=0:
            continue
        power=(.40+.60*part.tone**.7)*part.speed
        vx=math.cos(part.angle)*163*power
        vy=math.sin(part.angle)*276*power
        drag=3.4
        travel=(1-math.exp(-drag*age))/drag
        x=ox+vx*travel; y=oy+vy*travel+122*age*age
        r=(.60+1.7*part.size)*smoothstep(age/.055)*fade(p,.58,.96)*fade(y-oy,-3,1)
        angle=math.atan2(vy*math.exp(-drag*age)+244*age,vx*math.exp(-drag*age))
        drops.drop((x,y),r*(1+.65*math.exp(-2*age)),r,angle,taper=.47)
    drops.finish(OLIVE,opacity*.92)


def drizzle_center(origin: Point,u: float,p: float) -> Point:
    """Narrow falling stream with fixed outlet and receiving point."""
    ox,oy=origin
    bow=math.sin(math.pi*u)
    return (ox-12*(1-u)+bow*(4.0*math.sin(TAU*(p-1.35*u))+.9*math.sin(TAU*(2*p-2.7*u))),oy-83+83*u)


def paint_olive_oil_drizzle(c: Effect,p: float,origin: Point) -> None:
    p%=1.
    ox,oy=origin
    pool=LiquidSurface(c)
    _pool(pool,origin,35,3.5,TAU*p,ripple=.065)
    pool.finish(OLIVE_DEEP,.76)
    stream=LiquidSurface(c)
    us=[j/90 for j in range(91)]
    pts=[drizzle_center(origin,u,p) for u in us]
    widths=[(3.1-1.7*u+.35*math.sin(TAU*(2*p-3*u))*math.sin(math.pi*u)) + 5*u**14 for u in us]
    stream.ribbon(pts,widths)
    stream.fold([(x-w*.32,y) for (x,y),w in zip(pts,widths)],.8,.92)
    for j in range(4):
        u=(2*p+j/4)%1
        path=[(x+.24*w,y) for (x,y),w,v in zip(pts,widths,us) if u<=v<=u+.12]
        if len(path)>1:
            stream.fold(path,.75,.90*math.sin(math.pi*u))
    stream.finish(OLIVE,.83)
    for j in range(5):
        u=(2*p+j/5)%1
        a=math.sin(math.pi*u)**1.1
        c.arc(origin,3+26*u,.14,2.82,.75,OLIVE.shine,.62*a,aspect=.16)
        c.arc(origin,3+26*u,3.45,2.47,.65,OLIVE.light,.53*a,aspect=.16)
    droplets=LiquidSurface(c)
    for i,part in enumerate(particles(910,12,-math.pi/2,2.7)):
        u=(2*p+i/12)%1
        a=math.sin(math.pi*u)**1.1
        x=ox+math.cos(part.angle)*23*part.speed*u
        y=oy-18*part.speed*4*u*(1-u)
        r=(.75+1.2*part.size)*a
        droplets.drop((x,y),r*1.3,r,part.angle,taper=.30)
    droplets.finish(OLIVE,.86)
