"""Reusable vortices, magnetic collection, raster disassembly and Void collapse.

All trajectories are sampled from a fixed particle population. Positions and
widths are in logical pixels, and time is normalized over a finite clip. These
are visual effects, not simulations of aerodynamic or electromagnetic forces.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import random

import numpy as np
from PIL import Image

from .fx_motion import Effect, Particle, Point, RGB, fade, particles, polar
from .material_bursts import mix
from .rig import clamp, smoothstep, smoothstep_between as _smooth


def _rot(center: Point, angle: float, x: float, y: float) -> Point:
    co, si = math.cos(angle), math.sin(angle)
    return center[0]+x*co-y*si, center[1]+x*si+y*co


# A common vortex geometry determines the projected surface, helical bands,
# and airborne particles. Near and far sides are separated in the painter.
def funnel_geometry(origin: Point, height: float, width: float, phase: float,
                    u: float) -> tuple[Point, float]:
    """Center and radius at height fraction u, from the vent to the crown."""
    x = origin[0] + (5.5*math.sin(4.2*u-phase)+3.0*math.sin(7*u+phase*.5))*u*u
    y = origin[1] - height*u
    radius = width*(.10+.90*u**.72)*(1+.055*math.sin(8*u-phase))
    return (x,y), radius


def _air_column(c: Effect, origin: Point, height: float, width: float,
                phase: float, alpha: float, tint: RGB, *, periodic=False) -> None:
    # A continuous translucent density surface gives the spinning bands a
    # coherent volume. Its edges and internal ridges move with the funnel.
    y,x=np.mgrid[:c.size[1]*c.scale,:c.size[0]*c.scale].astype(np.float32)
    x=(x+.5)/c.scale; y=(y+.5)/c.scale
    u=np.clip((origin[1]-y)/height,0.,1.)
    cx=origin[0]+(5.5*np.sin(4.2*u-phase)+3.*np.sin(7*u+phase*.5))*u*u
    r=width*(.10+.90*u**.72)*(1+.055*np.sin(8*u-phase))
    side=(x-cx)/np.maximum(1.,r)
    inside=np.maximum(0.,1-side**2)
    cap=np.clip((origin[1]-y)/3,0,1)*np.clip((y-(origin[1]-height))/6,0,1)
    # Project a broad helical surface fold onto the near half of the funnel.
    # In contrast to the thin highlight streaks, these folds carry volume
    # through the whole funnel and remain legible when scaled down.
    theta=np.arccos(np.clip(side,-1.,1.))
    twist=phase-theta+20*u+.55*np.sin(11*u+phase*(.5 if periodic else .45))
    ridges=.5+.5*np.cos(twist)
    opacity=cap*np.sqrt(inside)*(.22+.36*ridges**1.8)*alpha
    lit=np.clip(.35-.17*side+.47*ridges,0,1)
    dark=np.asarray(mix(tint,(49,72,89),.65),dtype=np.float32)
    light=np.asarray(mix(tint,(248,253,250),.68),dtype=np.float32)
    c.field(dark+(light-dark)*lit[...,None],opacity)


def paint_tornado(c: Effect, p: float, origin: Point, *,
                  tint: RGB=(156,205,218), seed: int=284, loop: bool=False) -> None:
    """Anchored vortex; finite by default, fully formed and periodic when loop=True."""
    if loop:
        p %= 1.
    form=1. if loop else _smooth(0.,.23,p)
    die=0. if loop else _smooth(.62,1.,p)
    height=(17+71*form)*(1-.24*die)
    width=(8+34*form)*(1-.23*die)
    phase=math.tau*(2. if loop else 2.6)*p
    a=1. if loop else fade(p,.68,1.)*(.28+.72*form)
    # Short, shallow helices ride upward on the funnel. Their differing
    # elevations, pitch and broken silhouettes prevent a woven/net appearance.
    bands=[]
    rng=random.Random(seed+1)
    for k in range(18):
        base=(k+.3)/18
        speed=rng.uniform(.28,.52)
        u0=(base+p*(1. if loop else speed))%1.
        offset=rng.uniform(0,math.tau)
        turn=rng.uniform(.85,1.13)
        theta0=offset+phase*(1. if loop else turn)
        span=rng.uniform(1.7,4.8)
        pitch=rng.uniform(.045,.135)
        breadth=rng.uniform(1.1,3.6)
        opacity=math.sin(math.pi*u0)**.5
        samples=[]
        for j in range(41):
            t=j/40
            u=u0+pitch*(t-.5)
            theta=theta0+span*t
            if not 0.<u<1.:
                continue
            center,r=funnel_geometry(origin,height,width,phase,u)
            depth=math.sin(theta)
            pt=(center[0]+r*math.cos(theta),center[1]+r*.13*depth)
            w=breadth*(.35+.65*u)*(.08+.92*max(0.,math.sin(math.pi*t))**.64)
            samples.append((pt,w,depth))
        # Divide a projected strip into its near and far halves. Each shares
        # its endpoint with the adjoining half of the same physical strip.
        segments=[]; start=0
        for j in range(1,len(samples)):
            if (samples[j][2]>=0)!=(samples[j-1][2]>=0):
                segments.append(samples[start:j+1]);start=j
        segments.append(samples[start:])
        for segment in segments:
            if len(segment)>=2:
                z=sum(v[2] for v in segment)/len(segment)
                bands.append((z,segment,opacity))
    def band(z, segment, opacity):
        pts=[v[0] for v in segment]
        widths=[v[1] for v in segment]
        color=mix(tint,(74,104,122),.52 if z<0 else .07)
        c.ribbon(pts,widths,color,a*opacity*(.20 if z<0 else .64),
                 core=mix(tint,(246,254,255),.8),core_ratio=.28)
    for z,seg,opacity in bands:
        if z<0: band(z,seg,opacity)
    _air_column(c,origin,height,width,phase,a,tint,periodic=loop)
    for z,seg,opacity in bands:
        if z>=0: band(z,seg,opacity)
    # Broad, translucent curls leave the open crown. The eye of the vortex
    # stays transparent; these are moving air, not a solid lid.
    for k in range(3):
        u=.83+.047*k
        center,r=funnel_geometry(origin,height,width,phase,u)
        theta=phase*(1. if loop else .83)+k*2.2
        c.arc(center,r,theta,2.2,(1.7+1.3*form)*(.8+.2*math.sin(phase+k)),
              tint,a*.41,aspect=.17,core=(224,245,246),ripple=.6)
    # Individual flecks rise on spiral paths with varied radii, speeds, and
    # phase. Smooth life envelopes hide their recycling at the base/top.
    rng=random.Random(seed)
    for i in range(43):
        speed=rng.uniform(.66,1.48)
        u=(rng.random()+p*(1. if loop else speed))%1.
        offset=rng.uniform(0,math.tau)
        turn=rng.uniform(.75,1.18)
        theta=offset+phase*(1. if loop else turn)+u*3.2
        center,r=funnel_geometry(origin,height,width,phase,u)
        r*=rng.uniform(.52,1.02)
        x=center[0]+r*math.cos(theta);y=center[1]+r*.14*math.sin(theta)
        life=math.sin(math.pi*u)**.65*a
        size=rng.uniform(.45,1.65)*( .55+.45*form )
        col=(219,208,179) if i%5==0 else mix(tint,(253,255,251),.60)
        c.ribbon([(x-3.1*math.sin(theta),y+2.6),(x,y)],
                 [.07,size],col,life*(.8 if math.sin(theta)>0 else .36))
    # Small horizontal curls at the base keep the contact visible, without a
    # cast shadow or a painted ground plane.
    for i in range(3):
        c.arc((origin[0],origin[1]-2),6+form*(5+i*4),phase+i*2.1,1.65,
              1.4,tint,a*.55,aspect=.25,core=(225,244,244))


STEEL_DARK=(49,63,79)
STEEL=(132,159,173)
STEEL_LIGHT=(222,238,238)
FIELD=(125,205,243)


def _metal_fragment(c: Effect, center: Point, size: float, turn: float,
                    tilt: float, opacity: float, kind: int) -> None:
    """Beveled steel filings/plates and a few bolts, not light particles."""
    width=max(.13,abs(math.cos(tilt)))
    def at(x,y): return _rot(center,turn,x*size,y*size*width)
    if kind==0:
        shape=[(-1,-.33),(-.66,-.52),(.69,-.40),(1,.0),(.62,.40),(-.72,.49)]
    elif kind==1:
        shape=[(-.85,-.51),(.42,-.68),(.88,.13),(.36,.63),(-.70,.33)]
    else:
        shape=[(-1.,-.23),(-.50,-.34),(-.50,-.60),(.0,-.65),(.18,-.33),(.84,-.32),(.97,.04),(.75,.34),(-.5,.31),(-.5,.53),(-1,.43)]
    pts=[at(x,y) for x,y in shape]
    c.poly(pts,STEEL_DARK,opacity)
    c.poly([at(x*.83,y*.74) for x,y in shape],mix(STEEL,STEEL_LIGHT,.28*width),opacity)
    c.line(pts[:3],STEEL_LIGHT,.67,opacity)
    if kind==2 and width>.4:
        for j in range(3):
            x=.28+j*.19
            c.line([at(x,-.25),at(x-.11,.23)],STEEL_DARK,.5,opacity*.94)


def magnetic_path(origin: Point, part: Particle, p: float) -> tuple[Point,float,float]:
    """A delayed curved approach, speeding up toward the fixed attractor."""
    u=clamp((p-part.delay*.95)/(.86-part.delay*.30))
    r0=17+34*part.tone
    # Slow initial response, then rapid acceleration and a tight turn.
    r=r0*(1-u**2.1)
    angle=part.angle+(.52+part.speed*.62)*math.copysign(1.,part.spin)*u**1.4
    return polar(origin,angle,r,.84), angle, u


def paint_magnetic_attraction(c: Effect, p: float, origin: Point, *,seed: int=919) -> None:
    strength=_smooth(0.,.14,p)*fade(p,.84,1.)
    # Stylized paired field-line lobes, with a moving bright portion along
    # each. The fixed dipole axis is horizontal, not a radial magic ring.
    for side in (-1,1):
        for k in range(4):
            reach=14+7*k
            pts=[]
            for j in range(49):
                t=j/48
                x=-8+16*t-(18+7*k)*math.sin(math.tau*t)
                y=side*reach*max(0.,math.sin(math.pi*t))**1.15
                pts.append((origin[0]+x,origin[1]+y))
            c.ribbon(pts,[.10+.67*math.sin(math.pi*j/48) for j in range(49)],
                     (72,137,190),strength*.40)
            phase=(p*2.1+k*.19)%1.
            j0=round(phase*36)
            segment=pts[j0:j0+13]
            c.ribbon(segment,[.06+1.1*math.sin(math.pi*j/(len(segment)-1)) for j in range(len(segment))],
                     FIELD,strength*.83,core=(224,248,255),core_ratio=.38)
    for i,part in enumerate(particles(seed,26)):
        pt,angle,u=magnetic_path(origin,part,p)
        opacity=fade(u,.86,1.)*fade(p,.89,1.)
        # Detached motion streak follows the actual preceding path, rather
        # than an independently positioned decorative line.
        if .08<u<.96:
            prev,_,_=magnetic_path(origin,part,max(0.,p-.07))
            c.ribbon([prev,pt],[.05,.75],FIELD,strength*opacity*.54)
        turn=part.angle+part.spin*(1-u)*.40+(angle+math.pi-part.angle)*u
        _metal_fragment(c,pt,(2.0+2.8*part.size)*(1-.27*u),turn,
                        part.tone*math.tau+part.spin*u*(1-u),opacity,i%3)
    # Brief paired highlights indicate the receiving point without depicting
    # a physical magnet or changing the receiving object's silhouette.
    for side in (-1,1):
        pos=(origin[0]+side*7,origin[1])
        c.glow(pos,9,FIELD,strength*.35)
        c.glint(pos,4.5+2.5*math.sin(math.pi*clamp(p/.84)),FIELD,strength*.86,aspect=.5)
    if p>.68:
        c.glint(origin,15*_smooth(.68,.86,p)*fade(p,.88,.99),FIELD,strength,angle=.0,aspect=.42)


@dataclass(frozen=True)
class PixelTile:
    x: int
    y: int
    image: Image.Image


def raster_tiles(source: Image.Image, tile_size: int=4) -> tuple[PixelTile,...]:
    """Partition the input raster exactly, retaining all nontransparent pixels."""
    if tile_size<1:
        raise ValueError('tile_size must be positive')
    source=source.convert('RGBA')
    result=[]
    for y in range(0,source.height,tile_size):
        for x in range(0,source.width,tile_size):
            im=source.crop((x,y,min(source.width,x+tile_size),min(source.height,y+tile_size)))
            if im.getchannel('A').getbbox():
                result.append(PixelTile(x,y,im))
    return tuple(result)


@lru_cache(maxsize=1)
def _digital_sample() -> Image.Image:
    """A neutral faceted circuit tile, used only when no source is supplied."""
    c=Effect((48,48),scale=1)
    outline=[(3,10),(12,3),(36,3),(45,12),(45,36),(36,45),(12,45),(3,36)]
    c.poly(outline,(25,45,76))
    c.poly([(3,10),(12,3),(36,3),(45,12),(37,15),(11,15)],(116,214,229))
    c.poly([(3,10),(11,15),(11,36),(12,45),(3,36)],(56,99,138))
    c.poly([(11,15),(37,15),(37,35),(11,35)],(32,81,119))
    c.poly([(37,15),(45,12),(45,36),(36,45),(37,35)],(66,133,167))
    c.poly([(11,35),(37,35),(36,45),(12,45)],(24,59,99))
    # Connected circuitry is part of the source raster and is broken into
    # pieces with it, rather than appearing as disconnected decorations.
    for x in (15,24,33):
        c.line([(x,8),(x,19),(24,24),(x,30),(x,40)],(85,191,219),1.5)
        c.ellipse((x,8),1.5,1.5,(218,253,250))
        c.ellipse((x,40),1.5,1.5,(218,253,250))
    c.poly([(24,17),(31,24),(24,31),(17,24)],(139,237,235))
    c.poly([(24,19),(29,24),(24,29),(19,24)],(228,254,249))
    return c.finish()


def paint_digital_disintegration(c: Effect, p: float, origin: Point, *,
                                  source: Image.Image|None=None,seed: int=472,
                                  tile_size: int=4) -> None:
    """Peel source pixels into coherent digital fragments.

    A supplied sprite is fitted into a 48-pixel box before partitioning. This
    is an offline authoring helper; the runtime row uses a neutral sample.
    """
    if source is None:
        source=_digital_sample()
    elif max(source.size)>48:
        source=source.copy();source.thumbnail((48,48),Image.Resampling.LANCZOS)
    rng=random.Random(seed)
    # Sweep from the upper right toward the lower left, then launch each
    # newly released tile independently. The intact tiles retain their exact
    # source artwork and positions until their release time.
    base_x=round((origin[0]-source.width*.5)*c.scale)
    base_y=round((origin[1]-source.height*.5)*c.scale)
    for tile in raster_tiles(source,tile_size):
        x=tile.x+tile.image.width*.5-source.width*.5
        y=tile.y+tile.image.height*.5-source.height*.5
        order=clamp(.50+(-x+y)/(source.width+source.height))
        release=.015+.43*order+rng.uniform(0,.13)
        u=clamp((p-release)/(1.02-release))
        drift=(1-math.exp(-3.4*u))
        dx=drift*rng.uniform(-8,23)+x*.24*drift
        dy=-drift*rng.uniform(6,23)+y*.17*drift
        point=(origin[0]+x+dx,origin[1]+y+dy)
        opacity=fade(u,.37,1.)
        # Before release, each tile is its exact rectangular source region.
        if opacity<=.003: continue
        w=max(1,round(tile.image.width*(1-.64*u)*c.scale))
        h=max(1,round(tile.image.height*(1-.64*u)*c.scale))
        image=tile.image.resize((w,h),Image.Resampling.NEAREST)
        if u>0:
            # Tint released fragments toward their energetic terminal state;
            # preserve each source tile's alpha mask throughout.
            mask=image.getchannel('A').point(lambda a: round(a*opacity))
            target=Image.new('RGBA',image.size,(139,240,246,255))
            image=Image.blend(image,target,.72*_smooth(0,.28,u))
            image.putalpha(mask)
        pos=(base_x+tile.x*c.scale,base_y+tile.y*c.scale) if u==0 else (
            round(point[0]*c.scale-w*.5),round(point[1]*c.scale-h*.5))
        if u>0:
            # Discrete horizontal transfer streak and one tiny shed pixel.
            length=(2+8*math.sin(math.pi*u))*opacity
            c.line([(point[0]-length,point[1]),point],(80,178,228),.72,opacity*.55)
            if (tile.x//tile_size+tile.y//tile_size)%5==0:
                c.ellipse((point[0]+4*u,point[1]-3*u),.6,.6,(199,255,251),opacity*.8)
        c.image.alpha_composite(image,pos)
    # A short broken scan front tracks the actual release ordering.
    if .05<p<.63:
        t=clamp((p-.05)/.58)
        a=fade(t,.72)*_smooth(0,.15,t)
        for j in range(4):
            xx=origin[0]+23-40*t-6*j
            yy=origin[1]-20+40*t-6*j
            c.line([(xx-3,yy-3),(xx+2,yy+2)],(191,253,255),.9,a*.64)


VOID_BLACK=(4,5,8)
VOID_GRAY=(95,98,104)
VOID_WHITE=(246,246,243)


def _void_edge(c: Effect, origin: Point, r: float, phase: float, alpha: float) -> None:
    """An opaque region of absence with a deforming white boundary."""
    n=112
    def radius(a): return r*(1+.06*math.sin(5*a-phase)+.038*math.sin(9*a+phase*1.4))
    points=[polar(origin,math.tau*i/n,radius(math.tau*i/n),.94) for i in range(n)]
    c.poly(points,VOID_BLACK,alpha)
    for i in range(6):
        start=phase*.13+i*math.tau/6
        pts=[polar(origin,start+math.tau*.154*j/24,radius(start+math.tau*.154*j/24),.94) for j in range(25)]
        widths=[(.65+1.55*math.sin(math.pi*j/24)**.65)*min(1,r/7) for j in range(25)]
        c.ribbon(pts,widths,VOID_WHITE,alpha*.97)


def paint_void_implosion(c: Effect,p: float,origin: Point,*,seed: int=122) -> None:
    """Surrounding white matter folds into a black core, then the core closes."""
    a=fade(p,.86,1.)
    pull=_smooth(.06,.78,p)
    grow=_smooth(0.,.25,p)
    collapse=_smooth(.64,.96,p)
    r=(3+19*grow)*(1-collapse)+.7
    phase=p*8.2
    # Surrounding matter follows a spiral toward the moving boundary. Draw
    # each filament from the same trajectory as its attached fragment.
    for i,part in enumerate(particles(seed,23)):
        u=clamp((p-part.delay*.75)/(.78-part.delay*.32))
        distance=(26+23*part.tone)*(1-u**1.7)+(r+1.2)*u**1.7
        angle=part.angle+2.6*u**1.35
        center=polar(origin,angle,distance,.92)
        opacity=a*fade(u,.80,1.)*_smooth(0.,.12,p+.04)
        length=(6+8*part.size)*(.3+.7*math.sin(math.pi*u))
        pts=[polar(origin,angle-.53*j/13,distance+length*j/13,.92) for j in range(13)]
        # Keep the strands inside the effect bounds by constraining the
        # outermost endpoints to the authored radial support.
        pts=[polar(origin,math.atan2((y-origin[1])/.92,x-origin[0]),
                   min(53,math.hypot(x-origin[0],(y-origin[1])/.92)),.92) for x,y in pts]
        widths=[(1.0+part.size)*(.025+.975*math.sin(math.pi*(j+.12)/13.1)**.75)
                for j in range(13)]
        c.ribbon(pts,widths,VOID_BLACK,opacity*.96,core=VOID_WHITE,core_ratio=.35)
        size=(2.2+2.7*part.size)*(1-.75*u)
        shape=[(-size,-size*.22),(size*.10,-size*.62),(size,size*.10),(-size*.31,size*.51)]
        turn=angle+part.spin*u
        poly=[_rot(center,turn,x,y) for x,y in shape]
        c.poly(poly,VOID_WHITE if i%3 else VOID_BLACK,opacity)
        c.line(poly[:3],VOID_GRAY if i%3 else VOID_WHITE,.55,opacity)
    # Inward-moving warped arcs accentuate contraction, not an outward blast.
    for k in range(4):
        start=phase*.40+k*math.tau/4
        rr=(41-9*k)*(1-pull)+r*pull
        c.arc(origin,rr,start,1.2,1.4*(1-.70*pull),VOID_WHITE,a*fade(p,.59,.82)*.65,
              aspect=.94,ripple=1.0)
    _void_edge(c,origin,r,phase,a)
    # The last visible object is the closing aperture itself. No outward
    # explosion, saturated magic glow or cast shadow is added.
    if p>.80:
        c.glint(origin,7*(1-collapse),VOID_WHITE,a*.70,aspect=.25)
