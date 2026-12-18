"""Fia's unarmed Void strikes, painted in the runtime's swing coordinates.

+X is ALWAYS out along the resolved volume. The runtime rotates/stretches the
whole tile. In particular up/down are *materials*, not screen-space arrows.
A palm opens a transverse fan, a heel stamps a flattened shock front, a poke
compresses into a compact blunt pulse. None has a sword-shaped leading tip.
Rise/fall are exact transverse mirrors for the existing facing convention.
The first frame depicts activation (not a confirmed hit); the last is clear.
"""
from __future__ import annotations
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
from ...authoring.fx_motion import Effect, fade, particles
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.array_curves import smoothstep_between
from ._strike_fx_common import (FRAME_SIZE, ROWS, REACH, AXIS_Y,
    sheet_files, actor_metadata, _frame_meta)
from ._void_combat_art import BLACK, WHITE, GRAY, blade, facet

TARGET_NAME='fia_strike_fx'
SHEET_FILES=sheet_files(TARGET_NAME)
ACTOR_METADATA=actor_metadata(TARGET_NAME,'Fia Void Strike')
RED = (190, 62, 53)
HOT_RED = (255, 176, 141)


def pressure_ring(c, center, radius, phase, alpha, *, aspect):
    """Draw a red ring with two open sections."""
    c.ring(center, radius, 3.1, RED, alpha, aspect=aspect, phase=phase,
           count=2, core=HOT_RED)


def _red_strike(c, row, p):
    a = fade(p, .22, .94)
    travel = smoothstep(p)
    center = (99 + 37 * travel, AXIS_Y)
    radius = (18 if row == 'poke' else 24) * (0.83 + .42 * travel)
    aspect = .75 if row in ('up', 'down') else .64
    c.glow(center, radius * 1.4, RED, .34 * a, aspect=aspect)
    pressure_ring(c, center, radius, .25 + 2.45 * p, a, aspect=aspect)
    if p < .55:
        c.glint(center, 12 * (1.0 - p), HOT_RED, a * .78, aspect=.6)


def _bow(c,x,span,depth,a,width,*,center=AXIS_Y):
    """A blunt pressure front: convex in +X, transverse to force."""
    pts=[]
    for j in range(33):
        t=-1+2*j/32
        pts.append((x-depth*t*t,center+span*t))
    widths=[max(.08,width*(math.sin(math.pi*j/32)**.45)) for j in range(33)]
    blade(c,pts,widths,a)


def _wake(c,root,front,p,a,span,*,count=4):
    # Short, separated wake streaks behind the front; no continuous spear.
    for j in range(count):
        t=2*j/max(1,count-1)-1
        off=t*span
        x0=root+abs(t)*11+16*p
        x1=front-10-abs(t)*9
        if x1<=x0+2:continue
        pts=[(x0,AXIS_Y+off*.66),(x0+(x1-x0)*.58,AXIS_Y+off*.88),(x1,AXIS_Y+off)]
        blade(c,pts,[.08,(2.5-abs(t)*.7)*(1-.65*p),.10],a*(.9-.25*abs(t)))


def _discharge(c,row,p):
    q=smoothstep(p);a=fade(p,.32,1.)
    # These are short, broad releases within the volume. At high/low
    # contact the limb is generally in the proximal-middle of the box.
    # Put the initial shell there, then advect AWAY from the body.
    if row=='up':
        root=54+40*q;front=110+54*q;span=23+9*q
        c.glow((front-13,AXIS_Y),32,WHITE,.42*a,aspect=.86)
        _wake(c,root,front,p,a,span*.78,count=5)
        _bow(c,front,span,13,a,4.4*(1-.63*p))
        # Separate palm rays: open hand fans outward along force.
        for side in (-1,1):
            for j in range(2):
                y=side*(10+11*j)
                pts=[(root+8,AXIS_Y+y*.38),(front-18,AXIS_Y+y*.80),(front+8-8*j,AXIS_Y+y*1.30)]
                blade(c,pts,[.10,2.2*(1-.68*p),.04],a*.9)
        _bow(c,front-13,span*.69,7,a*.65,1.6*(1-.64*p))
    elif row=='down':
        # The transverse cap is the sole's compression plane. Unlike a
        # cleave, the wake is short and opens into a broad, flat rupture.
        root=40+43*q;front=97+61*q;span=27+8*q
        c.glow((front-10,AXIS_Y),30,WHITE,.4*a,aspect=1.1)
        _wake(c,root,front,p,a,span*.72,count=4)
        _bow(c,front,span,5,a,5.4*(1-.65*p))
        _bow(c,front-12,span*.83,4,a*.7,2.1*(1-.60*p))
        for s in (-1,1):
            pts=[(front-22,AXIS_Y+s*9),(front-4,AXIS_Y+s*17),(front+8,AXIS_Y+s*30)]
            blade(c,pts,[.1,3.2*(1-.66*p),.03],a*.86)
    else: # poke: punch / linear heel drive
        root=48+49*q;front=119+45*q;span=15+7*q
        c.glow((front-11,AXIS_Y),28,WHITE,.46*a,aspect=.9)
        _wake(c,root,front,p,a,span*.9,count=3)
        # Two blunt half-shells rather than a blade with a tip.
        _bow(c,front,span,8,a,4.2*(1-.65*p))
        _bow(c,front-13,span*.78,6,a*.7,1.7*(1-.65*p))
        c.ellipse((front-10,AXIS_Y),max(1.,6*(1-.7*p)),max(1.,8*(1-.7*p)),WHITE,fade(p,.06,.55)*.9)
    # The shards follow the same out-axis, never an arbitrary screen-up
    # direction. Pairs preserve the transverse symmetry under left facing.
    for j,part in enumerate(particles(612,6)):
        age=max(0.,p-.05-part.delay*.2)
        if age<=0:continue
        x=min(178,front-20+age*(14+part.speed*16))
        y=(.30+.55*part.tone)*span+age*11*part.speed
        l=(7+7*part.size)*(1-.58*p)
        for side in (-1,1):
            facet(c,(x,AXIS_Y+side*y),side*(.2+part.spin*.2),l,l*.19,
                  fade(p,.45,1.)*min(1.,age*9),hollow=j%3==0)


def _sweep(c,row,p):
    # One restrained curved wake for a genuine sweeping motion. Its long
    # dimension remains +X: the world-space direction is NOT baked in.
    q=smoothstep(p);a=fade(p,.30,1.)
    lo=.20+.48*q;hi=.86+.07*q
    bow=-14 if row=='rise' else -8
    pts=[];ws=[]
    for j in range(33):
        u=j/32;t=lo+(hi-lo)*u
        pts.append((REACH*t,AXIS_Y+bow*math.sin(math.pi*t)))
        ws.append(max(.06,5.1*math.sin(math.pi*u)**.65*(1-.7*p)))
    blade(c,pts,ws,a)
    # Broken shear streaks, not a second whole crescent.
    for j,part in enumerate(particles(242,7)):
        t=.38+.42*part.tone;age=max(0.,p-part.delay*.25)
        x=REACH*t+age*18*part.speed;y=AXIS_Y+bow*math.sin(math.pi*t)+10+age*11*part.speed
        l=(6+8*part.size)*(1-.58*p)
        facet(c,(x,y),part.spin*.15,l,l*.17,a*min(1.,age*10),hollow=j%3==0)
    _bow(c,REACH*hi,14+5*q,8,a*.82,2.4*(1-.6*p),center=AXIS_Y+bow*math.sin(math.pi*hi))


def render_frame(row,i,n,*,red=False):
    p=i/max(1,n-1);c=Effect(FRAME_SIZE,scale=3)
    if p>=1.:return c.finish()
    if red:
        _red_strike(c,row,p)
    elif row in ('poke','up','down'):_discharge(c,row,p)
    elif row in ('rise','fall','side'):_sweep(c,'rise' if row=='fall' else row,p)
    else:raise ValueError(row)
    # Fixed-grid atlas: preserve the pivot and clear margins.
    arr=np.array(c.image)
    yy,xx=np.mgrid[:arr.shape[0],:arr.shape[1]]/c.scale
    margin=np.minimum(np.minimum(xx,REACH-xx),np.minimum(yy,FRAME_SIZE[1]-yy))
    arr[...,3]=np.round(arr[...,3]*smoothstep_between(1.,4.,margin)).astype(np.uint8)
    c.image=Image.fromarray(arr)
    im=c.finish()
    return ImageOps.flip(im) if row=='fall' else im


def render_sheet(out_dir, target, metadata, frame):
    out=build_sheet(target=target,rows=ROWS,render_fn=frame,
                    out_dir=Path(out_dir),frame_size=FRAME_SIZE,
                    frame_meta_fn=_frame_meta,auto_crop=False,trim=False,
                    actor_metadata=metadata)
    return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]


def render(out_dir, **opts):
    return render_sheet(out_dir,TARGET_NAME,ACTOR_METADATA,render_frame)
