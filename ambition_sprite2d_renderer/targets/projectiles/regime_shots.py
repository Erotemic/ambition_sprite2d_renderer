"""Signature projectiles of the Supreme Leader.

The bolt is a confined crimson plasma pulse. The shell has a shaded surface of
revolution and rotating fins. The body axis stays fixed in both animations;
flight and gravity orientation belong to the runtime.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import List

import numpy as np
from PIL import Image

from ...authoring.fx_motion import Effect, _grid, _palette, polar
from ...authoring.array_curves import smoothstep_between as smooth
from ...authoring.sheet_build import build_sheet
from . import _projectile_energy as energy

BOLT_W, BOLT_H = 48, 24
SHELL_W, SHELL_H = 28, 44
GOLD = (241, 177, 53)
GOLD_LIGHT = (255, 237, 158)
GOLD_DARK = (104, 48, 19)


def _bolt(frame_idx: int, nframes: int) -> Image.Image:
    phase=math.tau*(frame_idx%nframes)/nframes
    c=Effect((BOLT_W,BOLT_H),scale=4)
    center=(34.,12.)
    r=6.1*(1+.065*math.sin(phase))
    energy.wake(c,center,r,phase,crimson=True,tail_length=4.65)
    # The gold hoop is a real projected circle. Split it at the front/rear
    # intersections so the far half passes behind the hot plasma body.
    tilt=.44+.25*math.cos(phase)
    lean=.29*math.sin(phase)
    def ring_point(a):
        x,y=8.6*math.cos(a)*tilt,8.6*math.sin(a)
        return (center[0]+x*math.cos(lean)-y*math.sin(lean),center[1]+x*math.sin(lean)+y*math.cos(lean))
    def hoop(start,span,front):
        pts=[ring_point(start+span*j/40) for j in range(41)]
        widths=[.88+.18*math.sin(start+span*j/40+1.) for j in range(41)]
        c.ribbon(pts,widths,GOLD_DARK,1. if front else .86)
        c.ribbon(pts,[w*.76 for w in widths],GOLD,1. if front else .88)
        c.ribbon(pts,[w*.27 for w in widths],GOLD_LIGHT,.98 if front else .60)
    hoop(math.pi/2,math.pi,False)
    energy.plasma(c,center,r,phase,crimson=True)
    hoop(-math.pi/2,math.pi,True)
    # Hot points slide down the wake; they do not blink in place.
    for j in range(4):
        t=(phase/math.tau+j/4)%1
        x=center[0]-r*(.75+2.5*t)
        y=center[1]+(2.1+.9*j)*math.sin(phase+j*2.1)*t
        a=math.sin(math.pi*t)**.8
        c.ribbon([(x-2.2,y),(x,y)],[.03,.48],GOLD,a,core=GOLD_LIGHT)
    return c.finish()


# Axial cross-section of the cast steel casing and brass nose. The values are
# logical pixels. Cylindrical shading follows the local surface normal.
SHELL_PROFILE = ((3.6,2.9),(5.0,4.5),(8.6,5.7),(10.4,6.35),(26.9,6.35),
                 (30.,5.9),(33.1,4.85),(35.7,3.65),(38.2,2.2),(41.3,.35))


def _shell(frame_idx: int, nframes: int) -> Image.Image:
    phase=math.tau*(frame_idx%nframes)/nframes
    c=Effect((SHELL_W,SHELL_H),scale=4)
    cx=14.
    # Four fixed fins rotate around the vertical axis. Sort the rear fins
    # before the body and the near fins after it. Preserve nose-down flight.
    def fin(angle):
        x=math.cos(angle); z=math.sin(angle)
        p=[(cx+3.8*x,7.2),(cx+10.6*x,2.8),(cx+9.8*x,10.8),(cx+5.0*x,15.1)]
        # A thin bevel retains readability near edge-on projection.
        side=.45*(.35+.65*abs(z))
        outline=[(a-side,b) for a,b in p]+[(a+side,b) for a,b in reversed(p)]
        light=.40+.48*max(0.,-.73*x+.68*z)
        col=tuple(round(k*light) for k in (153,163,177))
        c.poly(outline,(24,26,34))
        c.poly(p,col)
        c.line(p[:3],(170,183,193),.42,.55+.25*max(0.,z))
        c.line([p[0],p[-1]],(25,29,38),.8,.9)
    angles=[phase+math.tau*i/4+.22 for i in range(4)]
    for a in sorted(angles,key=math.sin):
        if math.sin(a)<0: fin(a)
    x,y=_grid(c.size,c.scale)
    # Analytic visible half of the lathe. The surface normal is used for
    # diffuse and specular response; no artificial panels or exterior shadow.
    ys,rs=zip(*SHELL_PROFILE)
    r=np.interp(y,ys,rs)
    slope=np.interp(y,ys,np.gradient(np.array(rs),np.array(ys)))
    u=(x-cx)/np.maximum(r,.1)
    nz=np.sqrt(np.maximum(0,1-u*u))
    normal=np.sqrt(1+slope*slope)
    nx=u/normal; ny=-slope/normal; nz=nz/normal
    light=np.clip(-.62*nx-.24*ny+.75*nz,0,1)
    spec=np.maximum(0,-.38*nx-.12*ny+.92*nz)**24
    shade=np.clip(.12+.64*light+.24*spec,0,1)
    steel=((27,31,43),(57,67,82),(113,126,141),(205,218,222))
    brass=((74,39,14),(151,87,22),(234,173,58),(255,239,166))
    red=((50,12,22),(117,20,34),(203,37,48),(255,123,94))
    rgb=_palette(shade,steel)
    # Machined collars and an enamel red band use the same normal.
    band=(y>=16.6)&(y<23.8)
    brass_mask=((y>=35.0)&(y<=41.3))|((y>=9.4)&(y<10.8))|((y>=15.7)&(y<16.6))|((y>=23.8)&(y<24.7))
    rgb=np.where(band[...,None],_palette(shade,red),rgb)
    rgb=np.where(brass_mask[...,None],_palette(shade,brass),rgb)
    # Circumferential grooves are cuts into the material, not painted stripes.
    for groove in (6.2,11.5,25.3,29.4,35.4):
        g=np.exp(-((y-groove)/.23)**2)
        rgb*=1-.52*g[...,None]
    theta=np.arctan2(u,np.maximum(1e-4,np.sqrt(np.maximum(0,1-u*u))))
    # Subtle repeated stamped chevrons rotate with the metal.
    turn=np.cos(3*(theta-phase))
    mark=(np.abs(y-(20.1+1.2*(1-turn)))<.45)&(turn>.48)&band
    rgb=np.where(mark[...,None],_palette(shade,brass),rgb)
    coverage=(1-smooth(.90,1.02,np.abs(u)))*smooth(3.5,3.95,y)*(1-smooth(40.8,41.45,y))
    c.field(rgb,coverage)
    for a in sorted(angles,key=math.sin):
        if math.sin(a)>=0: fin(a)
    return c.finish()


def _target(name, draw, size, frames, ms, intent):
    rows = [("travel", frames, ms)]
    meta = {
        "actor": {"character_id": f"prop_{name}", "display_name": name.replace("_", " ").title()},
        "visual_description": {"intent": intent},
        "tags": ["projectile", "regime", "supreme_leader"],
    }

    def render_frame(animation: str, frame_idx: int, nframes: int) -> Image.Image:
        del animation
        return draw(frame_idx, nframes)

    def render(out_dir: str | Path, **opts) -> List[Path]:
        del opts
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=name,
            rows=rows,
            render_fn=render_frame,
            out_dir=Path(out_dir),
            frame_size=size,
            auto_crop=False,
            actor_metadata=meta,
        )
        keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
        return [Path(outputs[key]) for key in keys if outputs.get(key)]

    return {"render": render, "actor_metadata": meta}


TARGETS = {
    "supreme_leader_bolt": _target(
        "supreme_leader_bolt",
        _bolt,
        (BOLT_W, BOLT_H),
        6,
        60,
        "Crimson plasma contained by a rotating gold hoop.",
    ),
    "supreme_leader_shell": _target(
        "supreme_leader_shell",
        _shell,
        (SHELL_W, SHELL_H),
        6,
        70,
        "A nose-down iron shell with rotating fins, a crimson band, and a brass nose.",
    ),
}

__all__ = ["TARGETS"]
