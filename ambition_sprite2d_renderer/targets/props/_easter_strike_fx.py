"""Contact details for the four easter-egg strike sheets.

Use the shared strike surface, path, debris, and publication interface.
Each character has a different contact effect in the same swing space.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ...authoring.fx_motion import Effect, fade, particles, polar, trajectory
from ...authoring.rig import smoothstep_between
from . import _strike_fx_common as strike
from ._strike_fx_common import FRAME_SIZE, ROWS, Palette, Path_, StrikeDetail, sheet_files


def _contact(path: Path_, margin: float = 19.) -> tuple[float, float]:
    """Keep the contact detail inside the frame for all six swing paths."""
    x, y = strike.swing_point(path, .80)
    return (max(margin, min(FRAME_SIZE[0] - margin, x)),
            max(margin, min(FRAME_SIZE[1] - margin, y)))


def _director(c: Effect, path: Path_, pal: Palette, p: float) -> None:
    """Wet ink leaves a bright nib trace and red correction marks."""
    a = fade(p, .10, .70)
    x, y = strike.swing_point(path, .83)
    nx, ny = strike.swing_normal(path, .83)
    at = (x + 5*nx, y + 5*ny)
    c.glint(at, 9*(1-.35*p), pal.core, a, angle=.24, aspect=.44)
    for j, part in enumerate(particles(31, 7)):
        age = max(0., p-part.delay)
        if age <= 0.:
            continue
        u = .48+.36*part.tone
        x, y = strike.swing_point(path, u)
        nx, ny = strike.swing_normal(path, u)
        dist = 5+16*age*part.speed
        x -= 27*age*part.speed + nx*dist
        y += -ny*dist+8*age*age
        r = (1.8+part.size*1.5)*(1-.45*age)
        alpha = fade(p, .38, 1.)*min(1., age*15)
        if not (9 < x < FRAME_SIZE[0]-9 and 9 < y < FRAME_SIZE[1]-9):
            continue
        # Ink drops stretch in the direction of travel before they disperse.
        c.ribbon([(x+3*r,y-r*.4),(x,y)], [.12,r], pal.accent, alpha,
                 core=pal.core, core_ratio=.19)
        if j % 3 == 0:
            c.arc((x,y), r*1.55, -.7, 4.4, .85, pal.accent, alpha)


def _officer(c: Effect, path: Path_, pal: Palette, p: float) -> None:
    """A hard compression flash throws narrow metal-blue sparks."""
    at = _contact(path, 25.)
    a = fade(p,.06,.66)
    c.glow(at, 23., pal.body, .37*a, aspect=.77)
    c.glint(at, 18*(1-.55*p), pal.core, a, angle=.12, aspect=.68)
    # Four separated facets open out of the contact, like a badge flash.
    for j in range(4):
        theta = j*math.pi/2+.12
        r = 8+14*p
        pts = [polar(at,theta-.30,r), polar(at,theta,r+7*(1-p)),
               polar(at,theta+.30,r), polar(at,theta,r*.58)]
        c.poly(pts, pal.edge, a)
        c.poly([pts[0],pts[1],pts[3]], pal.body, a)
        c.line([pts[0],pts[1]], pal.core, .9, a)
    for part in particles(43, 10, angle=math.pi, spread=math.tau*.78):
        age = max(0.,p-part.delay)
        if age <= 0.:
            continue
        pos = trajectory(at,part,p,43.,gravity=6.)
        alpha = fade(p,.4,1.)*min(1.,age*15)
        end = polar(pos, part.angle+math.pi, 5+6*part.speed)
        c.ribbon([end,pos],[.08,1.6*part.size],pal.body,alpha,
                 core=pal.core,core_ratio=.38)


def _cross(c: Effect, at: tuple[float,float], r: float, pal: Palette, alpha: float) -> None:
    x,y=at
    w=r*.28
    points=[(x-w,y-r),(x+w,y-r),(x+w,y-w),(x+r,y-w),(x+r,y+w),
            (x+w,y+w),(x+w,y+r),(x-w,y+r),(x-w,y+w),(x-r,y+w),
            (x-r,y-w),(x-w,y-w)]
    c.poly(points,pal.edge,alpha)
    c.poly([(x+(px-x)*.78,y+(py-y)*.78) for px,py in points],pal.core,alpha)


def _medic(c: Effect, path: Path_, pal: Palette, p: float) -> None:
    """A pulse moves down the strike and breaks into pale cross motes."""
    at = _contact(path, 23.)
    a = fade(p,.08,.68)
    c.glow(at,21.,pal.body,.35*a)
    c.arc(at,10+15*p,-2.8,2.5,2.2*(1-p)+.5,pal.body,a,core=pal.core)
    c.arc(at,10+15*p,.34,2.5,2.2*(1-p)+.5,pal.body,a,core=pal.core)
    _cross(c,at,9*(1-.42*p),pal,a)
    # A short ECG trace follows the same curved strike path.
    start=.15+.45*smoothstep_between(.05,.82,p)
    end=min(.85,start+.48)
    beat=(0.,0.,.15,-.65,1.,-.25,0.,0.)
    points=[]
    for i,value in enumerate(beat):
        u=start+(end-start)*i/(len(beat)-1)
        x,y=strike.swing_point(path,u)
        nx,ny=strike.swing_normal(path,u)
        points.append((x+nx*(5+8*value),y+ny*(5+8*value)))
    c.line(points,pal.edge,2.6,a)
    c.line(points,pal.core,1.1,a)
    for part in particles(59, 6, angle=math.pi,spread=math.pi):
        age=max(0.,p-part.delay)
        if age<=0.:
            continue
        pos=trajectory(at,part,p,32.,gravity=8.)
        if 6 < pos[0] < FRAME_SIZE[0]-6 and 6 < pos[1] < FRAME_SIZE[1]-6:
            _cross(c,pos,part.size*2.8*(1-.4*age),pal,
                   fade(p,.32,1.)*min(1.,age*12))


def _performer(c: Effect, path: Path_, pal: Palette, p: float) -> None:
    """A gold-edged ribbon twists and releases tumbling stage confetti."""
    a = fade(p,.18,.88)
    tail=.12+.72*smoothstep_between(.06,.96,p)
    points=[]
    widths=[]
    for i in range(45):
        t=i/44
        u=tail+(.96-tail)*t
        x,y=strike.swing_point(path,u)
        nx,ny=strike.swing_normal(path,u)
        env=math.sin(math.pi*t)**.75
        fold=math.sin(9*u-7*p)
        off=env*(8+6*fold)*(1-.65*p)
        points.append((x-nx*off,y-ny*off))
        widths.append(.12+env*(3+2*fold)*(1-.65*p))
    c.ribbon(points,widths,pal.accent,.87*a,core=pal.core,core_ratio=.29)
    at=_contact(path,22.)
    c.glint(at,15*(1-.45*p),pal.core,fade(p,.06,.65),angle=.22,aspect=.72)
    for j,part in enumerate(particles(71,12,angle=math.pi,spread=math.tau*.85)):
        age=max(0.,p-part.delay)
        if age<=0.:
            continue
        x,y=trajectory(at,part,p,48.,gravity=20.)
        if not (7 < x < FRAME_SIZE[0]-7 and 7 < y < FRAME_SIZE[1]-7):
            continue
        angle=j*.9+part.spin*age
        r=part.size*3*(1-.38*age)
        w=r*(.12+.55*abs(math.cos(7*age+j)))
        alpha=fade(p,.38,1.)*min(1.,age*16)
        ux,uy=math.cos(angle),math.sin(angle)
        vx,vy=-uy,ux
        pts=[(x+s*r*ux+t*w*vx,y+s*r*uy+t*w*vy)
             for s,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
        c.poly(pts,(pal.core,pal.body,pal.accent)[j%3],alpha)
        c.line(pts[:2],pal.core,.6,alpha)


@dataclass(frozen=True)
class EffectSpec:
    display_name: str
    style: str
    palette: Palette
    detail: StrikeDetail
    mote: str = "dot"


SPECS = {
    "director": EffectSpec("Director Strike", "ink",
        Palette((255,250,234),(229,196,122),(29,24,49),(214,58,52)), _director),
    "officer": EffectSpec("Officer Strike", "impact",
        Palette((246,251,255),(186,212,244),(40,67,118),(234,240,248)), _officer),
    "medic": EffectSpec("Medic Strike", "impact",
        Palette((255,251,251),(255,158,170),(164,36,62),(255,214,220)), _medic),
    "performer": EffectSpec("Performer Strike", "energy",
        Palette((255,248,239),(247,184,136),(138,70,58),(255,211,168)), _performer, "star"),
}


def draw_frame(kind: str, animation: str, frame_idx: int, frame_count: int):
    spec=SPECS[kind]
    return strike.draw_frame(spec.style,spec.palette,spec.mote,animation,frame_idx,frame_count,
                             detail=spec.detail)


def renderer(target: str, kind: str):
    spec=SPECS[kind]
    return strike.renderer(target,spec.style,spec.palette,spec.display_name,spec.mote,
                           detail=spec.detail)
