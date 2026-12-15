"""Fia's short Void blows, fit by the existing runtime to their strike volumes.

The six row names, frame size, origin and tip follow the existing strike-sheet
contract. Poke is a compressed energy punch, side a faceted sweep; rising and
falling cuts change the curve. The full stroke is visible at activation, then
retracts from the root and sheds geometric fragments. No hit-confirm is faked.
"""
from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path
import numpy as np
from PIL import Image
from ...authoring.fx_motion import Effect, fade, particles
from ...authoring.rig import smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.array_curves import smoothstep_between
from ._strike_fx_common import (FRAME_SIZE, ROWS, REACH, AXIS_Y, PATHS,
    swing_point, swing_normal, sheet_files, actor_metadata, _frame_meta)
from ._void_combat_art import BLACK, WHITE, GRAY, blade, facet, compression

TARGET_NAME='fia_strike_fx'
SHEET_FILES=sheet_files(TARGET_NAME)
ACTOR_METADATA=actor_metadata(TARGET_NAME,'Fia Void Strike')


def render_frame(row, i, n):
    p=i/max(1,n-1)
    c=Effect(FRAME_SIZE,scale=3)
    if p>=1.:return c.finish()
    path=PATHS[row]
    if row=='side':
        # A kick cuts through its reach, not a giant vertical crescent.
        path=replace(path,start=(.15,.18),bow=-.48)
    fade_out=fade(p,.30,1.)
    # Unravel in the direction of the actual strike. Never travel beyond tip.
    start=(.30+.55*smoothstep(p)) if row=='poke' else .78*smoothstep(p)
    samples=[start+(1-start)*j/48 for j in range(49)]
    points=[swing_point(path,t) for t in samples]
    width=8. if row=='poke' else (11.5 if row=='side' else 15.)
    widths=[max(.02,width*(math.sin(math.pi*j/48)**.63)*(1-.72*p)) for j in range(49)]
    tip=swing_point(path,.70 if row=='poke' else .82)
    if row=='poke':
        c.glow(tip,25.,WHITE,.28*fade_out,aspect=.80)
        blade(c,points,widths,fade_out)
        # Broad axial compression rather than a sword crescent.
        compression(c,tip,p,radius=20.,aspect=.84)
        for side in (-1,1):
            pts=[(x,y+side*(6.+3*math.sin(math.pi*j/48))) for j,(x,y) in enumerate(points)]
            blade(c,pts,[w*.26 for w in widths],fade_out*.83,dark_core=False)
    else:
        # Two separated surfaces form a spatial cut. The offset varies
        # along the path so the second edge is not a duplicated outline.
        blade(c,points,widths,fade_out)
        off=[]
        for j,t in enumerate(samples):
            x,y=swing_point(path,t); nx,ny=swing_normal(path,t)
            d=5+11*math.sin(math.pi*j/48)
            off.append((x+nx*d,y+ny*d))
        blade(c,off,[w*.29 for w in widths],fade_out*.85)
        # A small directional release, subordinate to the sweep.
        compression(c,tip,p,radius=14.,aspect=.72,strength=.72)
    # Shards depart the spent portion of the cut and travel back/up.
    for j,part in enumerate(particles(612,9)):
        u=.28+.62*part.tone
        x,y=swing_point(path,u); nx,ny=swing_normal(path,u)
        age=max(0.,p-.10-part.delay*.36)
        if age<=0.:continue
        x-=28*age*part.speed
        y-=ny*16*age*part.speed
        y-=7*age*age
        if not (6<x<REACH-6 and 6<y<FRAME_SIZE[1]-6):continue
        l=(7+12*part.size)*(1-.54*age)
        facet(c,(x,y),part.angle+part.spin*age*.4,l,l*.22,
              fade(p,.42,1.)*min(1.,age*15),hollow=j%3==0)
    # The fixed-grid runtime rotates/stretches the complete frame. Fade the
    # boundary, preserving its logical pivot instead of alpha-cropping it.
    arr=np.array(c.image)
    yy,xx=np.mgrid[:arr.shape[0],:arr.shape[1]]/c.scale
    margin=np.minimum(np.minimum(xx,REACH-xx),np.minimum(yy,FRAME_SIZE[1]-yy))
    arr[...,3]=np.round(arr[...,3]*smoothstep_between(1.,4.,margin)).astype(np.uint8)
    c.image=Image.fromarray(arr)
    return c.finish()


def render(out_dir, **opts):
    del opts
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                    out_dir=Path(out_dir),frame_size=FRAME_SIZE,
                    frame_meta_fn=_frame_meta,auto_crop=False,trim=False,
                    actor_metadata=ACTOR_METADATA)
    return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
