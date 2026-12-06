"""Food and cooking materials in logical-pixel effect space.

The flexible strands, airborne shavings and continuously deforming liquids
are deliberately sampled flipbooks: their silhouettes change, rather than
being rigid parts moving on a skeleton. All trajectories are deterministic.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import random

import numpy as np
from PIL import Image

from .fx_motion import Billow, Effect, Point, RGB, fade, particles, polar, trajectory
from .material_bursts import (
    LiquidMaterial, LiquidSurface, flutter, mix, paint_bubble, paint_liquid_splash,
)
from .rig import clamp, smoothstep

TAU = math.tau
PASTA = ((227, 166, 72), (247, 200, 102), (255, 222, 144), (239, 184, 85))
MARINARA = (
    LiquidMaterial((90, 22, 15), (174, 42, 23), (228, 82, 41), (255, 183, 110)),
    LiquidMaterial((111, 27, 16), (204, 53, 24), (244, 103, 44), (255, 207, 130)),
)
PESTO = (
    LiquidMaterial((29, 53, 17), (72, 107, 31), (124, 161, 59), (225, 220, 136)),
    LiquidMaterial((38, 59, 18), (96, 128, 36), (156, 184, 71), (242, 230, 148)),
)
BROTH = LiquidMaterial((108, 59, 25), (182, 112, 44), (238, 181, 91), (255, 228, 156))


def noodle_curve(center: Point, length: float, heading: float, phase: float,
                 curl: float, *, segments: int = 32) -> list[Point]:
    """Integrate the tangent of an inextensible bending noodle.

    Varying tangent angle changes the curvature, not the arc length.  The
    center of the polyline stays attached to its airborne particle.
    """
    points = [(0., 0.)]
    step = length / segments
    for j in range(segments):
        u = (j + .5) / segments
        angle = heading + curl * math.sin(TAU * u + phase) + .48 * math.sin(2 * TAU * u - phase * .72)
        x, y = points[-1]
        points.append((x + step * math.cos(angle), y + step * math.sin(angle)))
    mid = points[segments // 2]
    return [(center[0] + x - mid[0], center[1] + y - mid[1]) for x, y in points]


def _strand(c: Effect, path: list[Point], radius: float, color: RGB, alpha: float) -> None:
    if alpha <= .003:
        return
    # A rounded, shaded cross-section with a restrained longitudinal glint.
    # All bands follow the same centerline and are bounded by the outer tube.
    widths = [radius * (.88 + .12 * math.sin(math.pi * j / (len(path)-1))) for j in range(len(path))]
    edge = mix(color, (111, 58, 22), .67)
    shade = mix(color, (148, 83, 26), .29)
    light = mix(color, (255, 248, 203), .58)
    c.ribbon(path, widths, edge, alpha)
    c.ribbon(path, [r*.77 for r in widths], shade, alpha)
    c.ribbon([(x-.15*radius, y-.22*radius) for x,y in path],
             [r*.52 for r in widths], color, alpha)
    c.ribbon([(x-.26*radius, y-.42*radius) for x,y in path[2:-2]],
             [r*.18 for r in widths[2:-2]], light, .85*alpha)
    for pt,r in ((path[0],widths[0]),(path[-1],widths[-1])):
        c.ellipse(pt,r,r,edge,alpha)
        c.ellipse((pt[0]-.18*r,pt[1]-.22*r),r*.7,r*.7,color,alpha)


def paint_spaghetti_burst(c: Effect, p: float, origin: Point) -> None:
    """A compact tangle springs apart into separately bending cooked noodles."""
    for i, part in enumerate(particles(841, 19, -.6)):
        age = p + .065 - .43*part.delay
        if age <= 0:
            continue
        # Short, low-energy pieces fill the interior; long noodles travel
        # outward, slow, and bend in the air independently of the others.
        power = (.48 + .52*part.tone**.65) * (1-.38*max(0.,math.sin(part.angle)))
        x,y = trajectory(origin,part,age+part.delay,222*power,gravity=18.,drag=4.8)
        x += 3.8*math.sin(9*age+i)*smoothstep(age/.26)
        y -= 5.4*smoothstep(age/.32)
        length = (18. + 12.*part.size) * (.74 if i%5==0 else 1.)
        heading = part.angle + part.spin*.91*age + .4*math.sin(age*8+i)
        curl = 1.0 + .59*math.sin(age*6+i*.78)
        path = noodle_curve((x,y),length,heading, i*.8+age*7.1,curl)
        alpha = smoothstep(age/.048)*fade(p,.60+.17*part.tone,.98)
        _strand(c,path,1.25+.32*part.size,PASTA[i%len(PASTA)],alpha)


def _garnish(c: Effect, center: Point, angle: float, size: float, alpha: float,
             *, nut: bool) -> None:
    co,si=math.cos(angle),math.sin(angle)
    def at(x,y):
        return center[0]+size*(co*x-si*y),center[1]+size*(si*x+co*y)
    if nut:
        # Pale pine nut with a pointed end and a curved golden underside.
        pts=[at(-.85,0),at(-.45,-.45),at(.22,-.49),at(.84,-.14),at(1.,.10),at(.3,.48),at(-.47,.39)]
        c.poly(pts,(146,104,48),alpha)
        c.poly([at(-.73,-.03),at(-.36,-.34),at(.28,-.37),at(.83,-.09),at(.22,.23),at(-.44,.21)],(246,218,155),alpha)
        c.line([at(-.44,-.20),at(.15,-.23)],(255,242,194),.55,alpha)
    else:
        # Torn basil pieces, not a magic particle glyph.
        pts=[at(-.96,.08),at(-.58,-.53),at(-.20,-.40),at(.13,-.63),at(.9,-.15),at(.52,.39),at(.07,.52),at(-.48,.39)]
        c.poly(pts,(35,69,30),alpha)
        c.poly([at(-.81,.08),at(-.48,-.37),at(-.12,-.25),at(.14,-.49),at(.72,-.13),at(.12,.14)],(105,155,55),alpha)
        c.line([at(-.8,.08),at(.6,-.12)],(167,185,88),.55,alpha*.8)


def _sauce_texture(c: Effect, work: Effect, p: float, origin: Point, pesto: bool) -> None:
    """Small food inclusions advected with the sauce and masked to its surface.

    Preserve the liquid renderer's wet folds. The pattern is a fixed smooth
    coordinate field, not independent noise regenerated every frame.
    """
    pixels=np.array(work.image)
    a=pixels[...,3].astype(np.float32)/255
    yy,xx=np.mgrid[:a.shape[0],:a.shape[1]].astype(np.float32)
    x=(xx+.5)/c.scale-origin[0]; y=(yy+.5)/c.scale-origin[1]
    # Sample the texture in a gradually widening, lifting material frame.
    stretch=.67+.48*smoothstep(p/.22)
    x=x/stretch+.52*np.sin(y*.24-p*6.)
    y=y/stretch+8*math.sin(math.pi*clamp(p/.56))
    field=np.sin(x*1.47+y*.91)*np.sin(y*1.83-x*.57)+.40*np.sin(x*2.3+y*1.2)
    fleck=np.clip((field-.72)*1.5,0,1)*.39
    pigment=np.asarray((38,66,22) if pesto else (124,39,19),dtype=np.float32)
    rgb=pixels[...,:3].astype(np.float32)
    weight=fleck[...,None]*a[...,None]
    pixels[...,:3]=np.round(rgb*(1-weight)+pigment*weight).astype(np.uint8)
    c.image.alpha_composite(Image.fromarray(pixels))


def paint_sauce_splash(c: Effect, p: float, origin: Point, *, pesto: bool=False) -> None:
    """Use the shared connected, deforming liquid-surface construction.

    Thick sauce has a lower crown and larger food particles than the ink or
    paint material. Pesto has a slightly heavier/lower sheet and pine nuts.
    """
    work=Effect(c.size,c.scale)
    paint_liquid_splash(work,p,origin,paint=True,pigments=PESTO if pesto else MARINARA)
    # Project the shared crown into a low, thick sauce shape about the fixed
    # contact line. This applies to the entire sheet, spray and landing pool.
    factor=.76 if pesto else .89
    ox,oy=origin
    # Image transform uses output-to-input coordinates, at supersampled scale.
    work.image=work.image.transform(work.image.size,Image.Transform.AFFINE,
                (1.,0.,0.,0.,1/factor,oy*c.scale*(1-1/factor)),
                resample=Image.Resampling.BICUBIC)
    _sauce_texture(c,work,p,origin,pesto)
    # Bits of basil and pine nuts follow their own ballistic arcs.
    for i,part in enumerate(particles(844 if pesto else 843,18,-math.pi/2,2.85)):
        age=p+.045-.55*part.delay
        if age<=0:
            continue
        power=.48+.52*part.tone
        x,y=trajectory(origin,part,age+part.delay,145*power,gravity=106.,drag=3.1)
        # Give the garnish the same vertical scale as the sauce itself.
        y=oy+(y-oy)*factor
        alpha=fade(p,.60,.98)*fade(y-oy,-1.,4.)*smoothstep(age/.06)
        if alpha<=.003:
            continue
        s=1.2+1.65*part.size
        _garnish(c,(x,y),part.angle+part.spin*age,s,alpha,nut=pesto and i%3==0)


def paint_marinara_splash(c: Effect, p: float, origin: Point) -> None:
    paint_sauce_splash(c,p,origin)


def paint_pesto_splash(c: Effect, p: float, origin: Point) -> None:
    paint_sauce_splash(c,p,origin,pesto=True)


CHEESE = ((251,226,159),(255,243,193),(236,204,132),(247,232,180))


def _shaving(c: Effect, pose, length: float, width: float, color: RGB, i: int) -> None:
    # An irregular, thin cheese chip with a curved peeling lip and a porous
    # interior. Its width foreshortens as it flips; it does not scale uniformly.
    facing=pose.facing
    co,si=math.cos(pose.angle),math.sin(pose.angle)
    def at(x,y):
        a=x*length; b=y*width*facing + .18*width*pose.bend*(x*x-.22)
        return pose.center[0]+a*co-b*si,pose.center[1]+a*si+b*co
    rim=[(-.5,-.28),(-.35,-.49),(-.09,-.42),(.15,-.5),(.43,-.30),(.5,.09),(.35,.43),(.05,.48),(-.12,.32),(-.43,.40)]
    pts=[at(x,y) for x,y in rim]
    dark=mix(color,(137,93,41),.54)
    face=mix(color,(192,154,84),.27 if facing<0 else .06)
    c.poly(pts,dark,pose.opacity)
    c.poly([at(x*.91,y*.85) for x,y in rim],face,pose.opacity)
    c.poly([at(-.46,-.26),at(-.29,-.40),at(.14,-.40),at(.40,-.26),at(.17,-.03),at(-.25,-.10)],
           mix(face,(255,252,224),.64),pose.opacity*.88)
    if abs(facing)>.32:
        for j in range(5):
            x=-.31+.14*j
            y=.17*math.sin(j*2.9+i)
            c.ellipse(at(x,y),.39,.31,dark,.38*pose.opacity)
    c.line([at(-.39,.34),at(-.12,.26),at(.07,.40),at(.35,.33)],dark,.62,pose.opacity*.69)


def paint_parmesan_shower(c: Effect, p: float, origin: Point) -> None:
    for i,part in enumerate(particles(845,32,-math.pi/2,5.4)):
        pose=flutter(origin,part,p,speed=218.,gravity=24.,airy=4.5)
        if pose is None:
            continue
        color=CHEESE[i%len(CHEESE)]
        if i%3==0:
            # Granules of grated cheese fall more directly than wide flakes.
            r=.65+.80*part.size
            c.ellipse(pose.center,r,r*.84,mix(color,(156,110,45),.33),pose.opacity)
            c.ellipse((pose.center[0]-.25*r,pose.center[1]-.30*r),r*.64,r*.52,color,pose.opacity)
        else:
            _shaving(c,pose,7.+7.1*part.size,4.3+3.0*part.size,color,i)


@dataclass(frozen=True)
class BubbleStream:
    offset: float
    x: float
    drift: float
    height: float
    radius: float
    phase: float
    passes: int


@lru_cache(maxsize=4)
def bubble_streams(seed: int=847, count: int=26) -> tuple[BubbleStream,...]:
    rng=random.Random(seed)
    return tuple(BubbleStream((i+rng.uniform(.1,.9))/count,rng.uniform(-29,29),rng.uniform(-10,10),
                              rng.uniform(32,82),rng.uniform(2.3,6.0),rng.uniform(0,TAU),
                              2 if i%3==0 else 1) for i in range(count))


def bubble_state(origin: Point, stream: BubbleStream, p: float) -> tuple[Point,float,float,float]:
    u=(p*stream.passes+stream.offset)%1.
    x=origin[0]+stream.x+stream.drift*u+3.7*math.sin(TAU*2*u+stream.phase)*smoothstep(u/.12)
    y=origin[1]-stream.height*(.23*u+.77*u**1.2)
    radius=stream.radius*(.53+.54*smoothstep(u/.68))
    opacity=smoothstep(u/.11)*fade(u,.80,.92)
    return (x,y),radius,opacity,u


def paint_soda_fizz(c: Effect, p: float, origin: Point) -> None:
    """A surface-localized, continuous plume of carbonation, not a soap burst."""
    p%=1.
    for i,stream in enumerate(bubble_streams()):
        center,r,alpha,u=bubble_state(origin,stream,p)
        if alpha>.003:
            paint_bubble(c,center,r,alpha*.98,phase=stream.phase+TAU*u,
                         stretch=1.+.14*math.sin(TAU*3*u+stream.phase))
            # A cool sea-green inner reflection differentiates the soda film.
            c.arc(center,r*.91,3.58,1.20,.70,(219,255,242),alpha*.78)
            c.arc(center,r*.92,.28,1.7,.70,(123,222,187),alpha*.63)
        if u>.80:
            q=(u-.80)/.20
            # Rupturing film opens into a few brief arc segments, then clears.
            a=math.sin(math.pi*clamp(q))**1.2
            for j in range(3):
                ang=stream.phase+j*TAU/3+.7*q
                c.arc(center,r*(1+.55*q),ang,.60*(1-q)+.12,.55,(206,251,232),a*.65)
    # Pinpoint bubbles form repeatedly at the vent; no fixed opaque floor disc.
    for i in range(11):
        u=(3*p+i/11)%1.
        center=(origin[0]-34+6.8*i+1.2*math.sin(TAU*u+i),origin[1]-4.5*u)
        paint_bubble(c,center,1.3+1.15*math.sin(math.pi*u),.55*math.sin(math.pi*u),phase=i)


def paint_broth_simmer(c: Effect, p: float, origin: Point) -> None:
    """Small popping surface bubbles with slowly rolling wisps of kitchen steam."""
    p%=1.
    ox,oy=origin
    # Vapor is a connected translucent density field, rising from multiple
    # hot spots. The particles recycle only at invisible endpoints.
    steam=[]
    # Each stream has a coherent serpentine spine from its hot spot to the
    # dissipating tip. Adjacent billows overlap, so the steam forms wisps
    # rather than a collection of detached grey pebbles.
    for i, (offset, height, width) in enumerate(((-25.,55.,3.1),(-8.,73.,3.6),(10.,66.,3.3),(26.,48.,2.7))):
        for j in range(18):
            u=j/17
            phase=TAU*(p-1.18*u)+i*1.71
            wave=math.sin(phase)*7.4*u + math.sin(2*phase+.8)*2.0*u
            x=ox+offset*(1-.12*u)+wave
            y=oy-3-height*u
            r=width*(.85+1.05*u)
            a=(.56+.44*math.sin(phase+.7)**2)*fade(u,.57,1.)
            if a>.003:
                steam.append(Billow((x,y),r,r*1.26,a))
    c.cloud(steam,((173,173,157),(214,215,200),(240,240,225),(255,252,238)),
            phase=TAU*p,detail=1.45,opacity=.55,threshold=.10,softness=.28)
    # The little surface patch is actual broth, not a cast shadow or bowl.
    liquid=LiquidSurface(c)
    pool=[]
    for i in range(88):
        a=TAU*i/88
        pool.append((ox+42*(1+.035*math.sin(7*a+TAU*p))*math.cos(a),
                     oy+3.0*math.sin(a)+.5*math.sin(3*a-TAU*p)))
    liquid.poly(pool)
    for i in range(8):
        u=(p*2+i/8)%1.
        x=ox-34+i*9.5
        r=1.8+3.3*math.sin(math.pi*clamp(u/.68))
        if u<.68:
            liquid.drop((x,oy-r*.30),r,r*.64)
            liquid.fold([(x-r*.6,oy-r*.55),(x,oy-r*.78),(x+r*.4,oy-r*.60)],.8,.63)
    liquid.finish(BROTH,.83)
    for i in range(8):
        u=(p*2+i/8)%1.
        x=ox-34+i*9.5
        if u>=.60:
            q=(u-.60)/.40
            a=math.sin(math.pi*q)
            c.arc((x,oy),2.1+5.1*q,.10,2.88,.78,(255,224,154),a*.74,aspect=.30)
            for j in (-1,1):
                c.ellipse((x+j*4*q,oy-6*4*q*(1-q)),.75*(1-q),.9*(1-q),(253,204,115),a*.79)
