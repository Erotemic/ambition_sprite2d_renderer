"""Native one-shot hood actions with projected arms and a deforming cloth part.

A small set of depth-resolved hood/head samples is authored from one 3D
sculpt. Only those parts swap; sleeves, hands, body and feet retain their
normal independent native channels. This is an experimental action rig,
not a gameplay wardrobe-state machine. Static rigs still use facial channels.
"""
from __future__ import annotations

from functools import lru_cache
import json
import math
import numpy as np
from pathlib import Path

from ...chargen import extras, face, hood, mantle
from ...chargen.drawkit import Part
from ...chargen.motion import Clip, Kit, build_library
from ...authoring.rigdoc import sample_channel_spec
from . import eve, eve_chargen
from .rig_art import HeadFrame, write_sculpted_character

STAGES=eve.HOOD_STAGES
CLIPS=('hood_lower','hood_raise')


def library(fig):
    """Reach the rim, pull it back, release; reverse to raise it."""
    k=Kit(fig)
    skull=eve.make_head().vertices
    scale=fig.hh/(skull[:,1].max()-skull[:,1].min())
    anchor=skull[:,1].max()+(fig.joints['neck'][1]-fig.chin)/scale
    neck=np.asarray(fig.joints['neck'])
    def grip(side,progress):
        point=eve.hood_rim_grip(min(.875,progress),side)
        s=-1. if side=='right' else 1.
        # Put the wrist outside and below the rim, not over the eyes.
        # Native closed-hand art reaches up from this wrist toward the hem.
        point+=np.array([s*.075,.14,.025])
        target=neck+scale*(point-np.array([0.,anchor,0.]))
        off=target-np.asarray(fig.joints[f'{side}_shoulder'])
        # Keep the pose reachable; the native 3D solver remains authoritative.
        return k.hand(side,float(off[2]/k.A),float(off[1]/k.A),float(s*off[0]/k.A),
                      pole=(.95,.62,-.05),wrist=0.)
    def pose(progress, *, hold=False, reach=False):
        kw={}
        if hold or reach:
            kw=dict(rh=grip('right',progress),lh=grip('left',progress))
        return k.pose(**kw,head=(0.,0.),hood_progress=progress,
                      geometric_arm_depth=float(hold and progress>.3),
                      open_right=float(reach),open_left=float(reach),
                      relaxed_right=float(not hold),relaxed_left=float(not hold))
    keys=[(0.,pose(0.)),(.15,pose(0.,reach=True)),(.24,pose(0.,hold=True)),
          (.35,pose(.22,hold=True)),(.46,pose(.42,hold=True)),
          (.56,pose(.62,hold=True)),(.69,pose(.875,hold=True)),
          (.75,pose(1.,reach=True)),(1.,pose(1.))]
    clips=build_library(fig)
    clips['hood_lower']=Clip('hood_lower',32,50,False,keys,view='front_3q',category='social')
    clips['hood_raise']=Clip('hood_raise',32,50,False,[(1.-t,p) for t,p in reversed(keys)],view='front_3q',category='social')
    return clips


@lru_cache(maxsize=45)
def stage_art(yaw,pitch,stage):
    frame=HeadFrame(eve.transition_scene(stage/(STAGES-1)),eve.PAL,eve.INK,
                    yaw=yaw,pitch=pitch,size=420,skin=eve.SKIN,
                    scale_fraction=.57,origin_fraction=(.5,.16),
                    paint=eve.hair_paint, hair_materials=(eve.HAIR,eve.LOCK,eve.REAR_HAIR,eve.REAR_LOCK))
    neutral=face.expression_palette('')['neutral']
    base=frame.base.copy()
    for region in ('fixed','eyes','brows','mouth'):
        base.alpha_composite(frame.layer(*eve_chargen.facial_art(neutral,region)))
    body,rear=frame.split_materials(base,(eve.REAR_HAIR,eve.REAR_LOCK))
    body,cloth=frame.split_materials(body,(eve.HOOD,eve.HOOD_DARK,eve.HOOD_LIGHT,eve.CREAM))
    return frame,body,rear,cloth


def stage_channel(stage):
    return f'hood_stage_{stage}_vis'


def head_parts(ctx,parts,joints,*,stages=range(STAGES)):
    v=ctx.view
    yaw=-v.yaw if v.mirrored else v.yaw
    for i in stages:
        frame,body,rear,cloth=stage_art(yaw,v.pitch,i)
        ys=frame.mesh.vertices[:,1]
        scale=ctx.fig.hh/(ys.max()-ys.min())
        anchor=ys.max()+(ctx.fig.joints['neck'][1]-ctx.fig.chin)/scale
        for label,img,z in (
                ('head',body,50.),('rear_hair',rear,51. if v.c<-.15 else 8.),
                ('hood',cloth,50.1 if i<=2 or v.c<-.15 else 18.)):
            if img.getbbox() is None: continue
            art=frame.svg(img,ctx,anchor_y=anchor,scale_cm=scale,mirror=v.mirrored,
                          opaque_head=True)
            if art.xml:
                parts.append(Part(f'hood_stage_{i}_{label}','head',z,[art],
                                  f'Hood stage {i} {label}',stage_channel(i),int(i==0),
                                  depth_layer='fixed'))
    return parts


def garment_parts(ctx,zmap):
    style=eve_chargen.mantle_style()
    cloth=hood.Hood(color='#773c84',lining=style.lining,trim=style.trim)
    parts=mantle.parts(ctx,zmap,style)
    for part in hood.raised_nape_parts(ctx,zmap,cloth,state='up'):
        part.opacity='hood_nape_vis';part.opacity_default=1
        parts.append(part)
    for part in hood.folded_parts(ctx,zmap,cloth,state='down'):
        part.opacity='hood_folded_vis';part.opacity_default=0
        parts.append(part)
    return parts


def using_art():
    return extras.using(garment_parts,head=head_parts)


def stage_samples(clip):
    """Quantize once on the compiled clock; never crossfade two silhouettes."""
    progress=clip['channels']['hood_progress']
    n=clip['frames']
    times=[i/max(1,n-1) for i in range(n)]
    stages=[max(0,min(STAGES-1,int(math.floor(sample_channel_spec(progress,t,False)*(STAGES-1)+.5)))) for t in times]
    return times, stages


def stage_tracks(clip):
    times, stages = stage_samples(clip)
    channels=clip['channels']
    channels.pop('hood_progress')
    def track(predicate):
        keys=[]; previous=None
        for t,i in zip(times,stages):
            value=int(predicate(i))
            if value!=previous:
                keys.append([t,value,'hold']);previous=value
        return {'const':keys[0][1]} if len(keys)==1 else {'keys':keys}
    for i in range(STAGES):
        channels[stage_channel(i)]=track(lambda stage:stage==i)
    channels['hood_nape_vis']=track(lambda stage:stage<STAGES-1)
    channels['hood_folded_vis']=track(lambda stage:stage==STAGES-1)


def write_transition(out_dir, *, projection, views, include_mirror=True):
    if projection=='legacy':raise ValueError('hood action requires projected FK')
    files=write_sculpted_character(eve_chargen.character_spec('up'),using_art,out_dir,
        rigs=True,clips=CLIPS,projection=projection,views=views,include_mirror=include_mirror,
        library_factory=library)
    for paths in (files.rigs,files.mirrored_rigs):
        for path in paths.values():
            path=Path(path);doc=json.loads(path.read_text())
            for name in CLIPS:stage_tracks(doc['clips'][name])
            path.write_text(json.dumps(doc,indent=1)+'\n')
    return files
