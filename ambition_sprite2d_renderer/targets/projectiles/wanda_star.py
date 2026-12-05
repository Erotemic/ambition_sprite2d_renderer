"""A four-pointed, faceted golden star with an animated turquoise comet wake."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

from ...authoring.common_draw import ContourPen
from ...authoring.rig import frame_phase
from ...authoring.sheet_build import build_sheet
from ...core.draw import resize_transparent_sprite

TARGET_NAME = 'wanda_star'
FRAME_SIZE = (96, 64)
ROWS = [('travel', 12, 55)]
ACTOR_METADATA = {
    'actor': {'character_id': 'prop_wanda_star', 'display_name': 'Wanda Star'},
    'visual_description': {'intent': 'A faceted golden star with a turquoise comet wake, traveling toward +X.'},
    'tags': ['projectile', 'magical', 'wanda'],
}
SS = 4
CENTER = (65., 32.)


def _mix(lo, hi, t):
    return tuple(round(a+(b-a)*t) for a,b in zip(lo,hi))


def _star_points(center, outer, inner, angle):
    return [(center[0]+r*math.cos(angle+k*math.pi/4),
             center[1]+r*math.sin(angle+k*math.pi/4))
            for k in range(8) for r in (outer if k%2==0 else inner,)]


def _gold_star(p, angle):
    # The four-fold rotational symmetry permits a quarter turn per loop.
    # All material facets rotate with their vertices, under fixed lighting.
    outer = _star_points(CENTER, 22.5, 9.4, angle)
    bevel = _star_points(CENTER, 19.1, 7.7, angle)
    p.poly(outer, '#90602c', '#573c2c', 1.5)
    for k in range(8):
        j = (k+1)%8
        a = angle+(k+.5)*math.pi/4
        light = .5+.5*math.cos(a+2.25)
        p.poly([outer[k],outer[j],bevel[j],bevel[k]], _mix((153,92,37),(255,220,129),light))
        # Four raised diamond ridges meet at the crown of the solid star.
        # The facets on either side have different normals, not extra stars.
        normal_angle = angle + (k + (.14 if k%2==0 else .86))*math.pi/4
        q = .5+.5*math.cos(normal_angle+2.25)
        p.poly([CENTER,bevel[k],bevel[j]], _mix((190,115,36),(255,246,182),q))
    for k in range(0,8,2):
        a = angle+k*math.pi/4
        q = .5+.5*math.cos(a+2.25)
        p.line([CENTER,bevel[k]],_mix((192,124,45),(255,250,199),q),.85)
    p.disk(CENTER,1.1,'#fff5c6')


def _render_frame(anim, i, n):
    if anim != 'travel':
        raise ValueError(anim)
    phase = frame_phase(i,n,True)
    t = math.tau*phase
    im = Image.new('RGBA',tuple(v*SS for v in FRAME_SIZE))
    p = ContourPen(im,SS)
    # The wake's bright centre is wider near the star, then tapers into
    # long flowing, asymmetric filaments. The motion is entirely in the
    # wake; the leading star does not pulse in size.
    for j,(reach,h,r,alpha) in enumerate(((58,-8,6.6,145),(55,6,4.8,160),(42,14,2.5,145),(48,-14,2.4,150))):
        path = [(63-reach*u,32+h*u+5*u*math.sin(t-math.tau*u+j*1.8))
                for u in (0.,.25,.5,.75,1.)]
        p.tube(path,[r,r*.8,r*.55,.2],(39,153,171,alpha))
        p.tube(path,[r*.65,r*.5,r*.2,0],(117,235,222,alpha+45))
        if j < 2:
            p.tube(path,[r*.22,r*.15,.25,0],(221,255,236,210))
    # Gold motes are shed and stream along the wake, rather than merely
    # wobbling in place. Their lifecycle is periodic and fades at both ends.
    for j in range(6):
        u = (phase+j/6)%1
        x = 55-43*u
        y = 32+(8+7*u)*math.sin(math.tau*u+j*2.3)
        alpha = round(230*math.sin(math.pi*u)**.7)
        r = (1.5+.55*(j%2))*(1-.55*u)
        p.poly(_star_points((x,y),r,r*.28,t+j), (255,233,157,alpha))
    _gold_star(p,math.pi/2*phase-math.pi/2)
    return resize_transparent_sprite(im, FRAME_SIZE, resample=Image.Resampling.BOX)


def render(out_dir, **opts):
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=_render_frame,
                          out_dir=out_dir, frame_size=FRAME_SIZE,
                          auto_crop=False, trim=False, actor_metadata=ACTOR_METADATA)
    return [Path(outputs[k]) for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent') if outputs.get(k)]


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
