"""Solid and melted butter for the Noodle dimension.

Pats are projected from a chamfered box, including the actual edge faces.
Liquid pools, crowns and falling sheets share the material surface painter.
Coordinates are logical pixels; no detached ground shadow is painted.
"""
from __future__ import annotations

from dataclasses import dataclass
import itertools
import math

import numpy as np

from .fx_motion import Effect, Point, fade, particles, trajectory
from .material_bursts import LiquidMaterial, LiquidSurface, mix
from .rig import clamp, smoothstep

TAU = math.tau
BUTTER = LiquidMaterial((143, 77, 15), (227, 151, 35), (255, 216, 90), (255, 249, 198))
BUTTER_BACK = LiquidMaterial((128, 70, 20), (201, 119, 26), (251, 194, 67), (255, 239, 166))
SOLID = (250, 219, 123)
CREAM = (255, 247, 198)


def _rotation(yaw: float, pitch: float, roll: float) -> np.ndarray:
    """Orthographic camera looks along +z, with screen y pointing down."""
    a,b,c = math.cos(yaw), math.cos(pitch), math.cos(roll)
    d,e,f = math.sin(yaw), math.sin(pitch), math.sin(roll)
    return (np.array(((c,-f,0),(f,c,0),(0,0,1)))
            @ np.array(((1,0,0),(0,b,-e),(0,e,b)))
            @ np.array(((a,0,d),(0,1,0),(-d,0,a))))


def _pat_faces(half: tuple[float,float,float], bevel: float):
    """Faces of a box clipped by twelve edge planes and eight corner planes.

    Vertices lie on a shared 24-point chamfered-box mesh. Adjacent faces
    share edges. Normals are exact for the flat panels and bevel facets.
    """
    half = np.asarray(half, dtype=float)
    bevel = min(bevel, .47*min(half))
    # Each corner has three vertices with one coordinate at its extreme and
    # the other two inset. This is a truncated rectangular cuboid.
    verts = []
    for signs in itertools.product((-1,1), repeat=3):
        for axis in range(3):
            v = half-bevel
            v[axis] = half[axis]
            verts.append(v*np.array(signs))
    verts = np.array(verts)
    for axes in ((0,),(1,),(2,),(0,1),(0,2),(1,2),(0,1,2)):
        for signs in itertools.product((-1,1), repeat=len(axes)):
            normal=np.zeros(3)
            normal[list(axes)]=signs
            support=verts@normal
            face=verts[np.isclose(support,support.max())]
            if len(face)<3:
                continue
            normal/=np.linalg.norm(normal)
            center=face.mean(axis=0)
            u=face[0]-center
            u/=np.linalg.norm(u)
            v=np.cross(normal,u)
            angle=np.arctan2((face-center)@v,(face-center)@u)
            yield face[np.argsort(angle)],normal


def paint_pat(c: Effect, center: Point, half: tuple[float,float,float],
              rotation: tuple[float,float,float], alpha: float=1., *, ground: float|None=None) -> None:
    """Paint a soft butter pat from its projected faces, not a flat icon."""
    if alpha<=.003:
        return
    rot=_rotation(*rotation)
    faces=[]
    light=np.array((-.40,-.68,.62))
    light/=np.linalg.norm(light)
    for face,normal in _pat_faces(half,1.3):
        face=face@rot.T
        normal=rot@normal
        faces.append((face,normal))
    dy=0. if ground is None else ground-center[1]-max(face[:,1].max() for face,_ in faces)
    # Composite each face on an opaque local layer before applying opacity,
    # so the back surfaces do not show through during the final fade.
    work=Effect(c.size,c.scale)
    for face,normal in sorted(faces,key=lambda item:item[0][:,2].mean()):
        if normal[2]<=1e-6:
            continue
        lambert=max(0.,float(normal@light))
        color=mix((200,144,53),SOLID,.45+.55*lambert)
        color=mix(color,CREAM,.51*lambert**1.8)
        points=[(center[0]+x,center[1]+dy+y) for x,y,_ in face]
        work.poly(points,color)
        # A broad matte highlight inside the upper face. No metallic stripes.
        if normal[1]<-.42 and normal[2]>.18 and len(points)>=4:
            mid=np.mean(points,axis=0)
            inset=[tuple(mid+(np.asarray(pt)-mid)*.83) for pt in points]
            work.poly(inset,mix(color,CREAM,.24),.75)
    work.image.putalpha(work.image.getchannel('A').point(lambda a: round(a*alpha)))
    c.image.alpha_composite(work.image)


def paint_butter_pat_burst(c: Effect,p: float,origin: Point) -> None:
    """Solid pats scatter and tumble without changing their physical shape."""
    for i,part in enumerate(particles(871,15,-math.pi/2)):
        age=p+.12-.60*part.delay
        if age<=0:
            continue
        power=.24+.76*part.tone**.80
        pos=trajectory(origin,part,age+part.delay,220*power,gravity=29.,drag=4.7)
        size=(.57+.47*part.size)*(1.15 if i%5==0 else .92)
        # An assortment of slab proportions; a steady 3D rotation per pat.
        half=(5.8*size,2.2*size,(3.2+.8*part.tone)*size)
        rotation=(part.angle+age*part.spin,.53+age*(2.3+i%3),part.angle*.75+age*3.4)
        a=smoothstep(age/.09)*fade(p,.60+.12*part.tone,.99)
        paint_pat(c,pos,half,rotation,a)


@dataclass(frozen=True)
class MeltState:
    solid: float
    pool: float


def melt_state(p: float) -> MeltState:
    """Partition a normalized pat mass between solid and liquid phases."""
    liquid=smoothstep((p-.08)/.68)
    return MeltState(1-liquid,liquid)


def melt_dimensions(state: MeltState) -> tuple[float,float,float]:
    # All axes vanish continuously as the last solid melts, while the volume
    # of the remaining nominal cuboid stays proportional to its solid mass.
    spread=(1+.18*state.pool)*state.solid**.20
    if spread==0:
        return (0.,0.,0.)
    return (18*spread,10*state.solid/spread**2,12*spread)


def _pool(surface: LiquidSurface, origin: Point, radius: float, height: float,
          phase: float, *, ripple: float=.055) -> None:
    ox,oy=origin
    surface.poly([(ox+radius*math.cos(a)*(1+ripple*math.sin(5*a+phase)+.4*ripple*math.cos(9*a-phase)),
                   oy+height*math.sin(a)*(1+.13*math.cos(4*a+phase)))
                  for a in (TAU*i/100 for i in range(100))])
    surface.fold([(ox+radius*u,oy-height*.43+height*.12*math.sin(u*8+phase))
                  for u in np.linspace(-.77,.70,30)],.95,.65)


def paint_butter_melt(c: Effect,p: float,origin: Point) -> None:
    """A grounded pat softens and slumps into a thin spreading liquid film."""
    state=melt_state(p)
    opacity=fade(p,.81,1.)
    ox,oy=origin
    if state.pool>.001:
        surface=LiquidSurface(c)
        # Puddle area grows with liquid volume; the film becomes shallower.
        r=39.*math.sqrt(state.pool)
        _pool(surface,(ox,oy+.4),r,max(.8,5.6*math.sqrt(state.pool)*(1-.30*p)),p*2.3)
        surface.finish(BUTTER,opacity)
        for j in range(5):
            age=(p*2.4+j/5)%1.
            if state.pool>.12:
                x=ox+(j-2)*r*.27
                a=math.sin(math.pi*age)*opacity*state.pool
                c.arc((x,oy+.3),1.1+2.9*age,.1,2.95,.62,BUTTER.shine,a*.68,aspect=.38)
    if state.solid>.001:
        # Shrink solid height while gently spreading its footprint. The
        # bottom is locked to the contact plane throughout the melt.
        paint_pat(c,(ox,oy),melt_dimensions(state),(-.26,-.62,0.),opacity,ground=oy)


def _crown_rim(origin: Point,p: float,side: int) -> list[Point]:
    """Broad asymmetric butter sheet; crest lifts and folds back to the pool."""
    t=clamp(p+.045)
    rise=smoothstep(t/.19)*fade(t,.23,.64)
    spread=.33+.67*smoothstep(t/.29)
    ox,oy=origin
    pts=[]
    for j in range(71):
        u=j/70
        x=(-43+86*u)*spread
        # Several rounded fingers of unequal height; the tips advect with
        # the sheet rather than remaining fixed spikes.
        envelope=math.sin(math.pi*u)**.65
        crests=(.50+.21*math.sin(8*math.pi*u+.8+side)+.16*math.sin(14*math.pi*u-9*t+side))
        height=envelope*(19+36*crests)*(1+.23*side*math.sin(math.pi*u))
        pts.append((ox+x+4*rise*math.sin(u*7-6*t+side)*envelope,
                    oy-2-rise*height))
    return pts


def paint_butter_splash(c: Effect,p: float,origin: Point) -> None:
    """Golden liquid fans outward in a wet sheet, then beads and settles."""
    opacity=fade(p,.61,.99)
    work=Effect(c.size,c.scale)
    ox,oy=origin
    q=smoothstep((p+.05)/.38)
    for side,material in ((-1,BUTTER_BACK),(1,BUTTER)):
        surface=LiquidSurface(work)
        if side==1:
            _pool(surface,origin,14+35*q,3.5+1.5*q,p*3)
        rim=_crown_rim(origin,p,side)
        # The lower sheet has a lower lip and stronger folds in front.
        if side==1:
            rim=[(x,oy+(y-oy)*.68) for x,y in rim]
        surface.poly(rim+[(rim[-1][0],oy+1.7),(ox,oy+2.4),(rim[0][0],oy+1.7)])
        # Fold highlights follow the same geometry as the crest.
        for i in range(4):
            section=rim[5+i*16:15+i*16]
            surface.fold([(x,oy+(y-oy)*(.65+.07*math.sin(j*.4))) for j,(x,y) in enumerate(section)],1.6,.75)
        surface.finish(material,1.)
    # Droplets have independent ballistic paths, emitted into a broad fan.
    drops=LiquidSurface(work)
    for i,part in enumerate(particles(872,29,-math.pi/2,2.95)):
        age=p+.025-part.delay*.77
        if age<=0:
            continue
        # Taller, faster droplets emerge ahead of the slower heavy sheet.
        # Bound horizontal reach independently of the vertical ejection.
        speed=222*(.64+.36*part.tone)
        speed*=part.speed
        drag=3.7
        # Elliptical launch cone: allow more height than sideways range.
        vx=.83*speed*math.cos(part.angle)
        vy=1.46*speed*math.sin(part.angle)
        dist=(1-math.exp(-drag*age))/drag
        x=ox+vx*dist
        y=oy+vy*dist+123*age**2
        if y>oy+1:
            continue
        radius=(1.05+2.25*part.size)*smoothstep(age/.065)*fade(p,.58,.95)
        radius*=fade(y-oy,-4,1)
        angle=math.atan2(vy*math.exp(-drag*age)+246*age,
                         vx*math.exp(-drag*age))
        drops.drop((x,y),radius*1.45,radius,angle,taper=.35)
    drops.finish(BUTTER,1.)
    work.image.putalpha(work.image.getchannel('A').point(lambda a: round(a*opacity)))
    c.image.alpha_composite(work.image)


def cascade_center(origin: Point,u: float,p: float) -> Point:
    """Centerline fixed at both the lip and the receiving pool."""
    ox,oy=origin
    bow=math.sin(math.pi*u)
    return (ox+bow*(2.6*math.sin(TAU*(p-1.4*u)) + 1.1*math.sin(TAU*(2*p-2.6*u))),oy-81+81*u)


def paint_butter_cascade(c: Effect,p: float,origin: Point) -> None:
    """A continuous thick butterfall with advecting folds and landing spray."""
    p%=1.
    ox,oy=origin
    back=LiquidSurface(c)
    _pool(back,(ox,oy+1),47,5.0,TAU*p,ripple=.04)
    back.finish(BUTTER_BACK,.94)
    # Shared liquid silhouette. Narrower below the lip and wider near the
    # surface, where the falling sheet curls and fans into the receiving pool.
    liquid=LiquidSurface(c)
    us=[i/80 for i in range(81)]
    pts=[cascade_center(origin,u,p) for u in us]
    widths=[(15.2-4.0*math.sin(math.pi*u)+11.0*u**9)*
            (1+.095*math.sin(TAU*(2*p-2.3*u))*math.sin(math.pi*u)) for u in us]
    liquid.poly([(x-w,y) for (x,y),w in zip(pts,widths)]+[(x+w,y) for (x,y),w in zip(pts[::-1],widths[::-1])])
    for i in range(5):
        offset=(i-2)/2*.70
        track=[(x+w*(offset+.045*math.sin(TAU*(p-2*u)+i)),y) for (x,y),w,u in zip(pts,widths,us)]
        liquid.fold(track,1.4+(.8 if i%2==0 else 0),.45+.15*(i%2))
        for j in range(3):
            u=(2*p+j/3+i*.19)%1.
            end=min(1.,u+.17)
            segment=[(x+w*offset,y) for (x,y),w,v in zip(pts,widths,us) if u<=v<=end]
            if len(segment)>1:
                liquid.fold(segment,1.9,.82*math.sin(math.pi*u))
    liquid.finish(BUTTER,1.)
    # Small rounded lobes peel from the main curtain on impact. Every
    # droplet recycles only at zero radius, so no phase reset is visible.
    drops=LiquidSurface(c)
    for i,part in enumerate(particles(873,22,-math.pi/2,2.7)):
        u=(2*p+i/22)%1.
        a=math.sin(math.pi*u)**.8
        side=-1 if i%2 else 1
        pos=(ox+side*(14+(16+13*part.speed)*u),oy-4*(6+14*part.tone)*u*(1-u))
        r=(.8+1.6*part.size)*a
        drops.drop(pos,r*1.3,r,side*.55)
    drops.finish(BUTTER,.94)
    for i in range(4):
        u=(2*p+i/4)%1.
        c.arc((ox,oy+.8),17+27*u,.12,2.89,1.1-.5*u,BUTTER.shine,.7*math.sin(math.pi*u),aspect=.10)
