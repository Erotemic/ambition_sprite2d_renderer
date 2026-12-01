"""Shared paint and joint helpers for the woodland centaur and minotaur.

Reuse the local part recorder, rigid bones and the two-bone solver. Shapes
are local to each pivot. A yaw pose changes anatomical landmarks and art,
not a transform of a complete sprite. Palettes do not depend on depth.
"""
from __future__ import annotations
import math
import numpy as np
from pathlib import Path
from ...authoring.rig import (
    add, sub, mul, lerp_tuple as mix, rotate_point as rot, smooth_track as track, frame_phase as phase,
)
from ...core.curves import bezier
from ._imp_parts import ImpScene, bone, turn_frame
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box

INK = '#35292a'
GOLD = '#bba071'
GOLD_L = '#e0c692'
LEATHER = '#6d4936'
LEATHER_L = '#a07b51'
LEATHER_D = '#49352d'
HOOF = '#403639'
HOOF_L = '#6c5d57'


def curve(c, a, segments, fill, edge=INK, w=1.8):
    pts=[a]
    for x,y,z in segments:
        pts.extend(bezier(pts[-1],x,y,z,n=12)[1:])
    c.poly(pts,fill,edge,w)


def local(c, pivot):
    """Draw a local contour around an authored pivot."""
    def P(p): return add(p,pivot)
    def shape(a,*segments,fill,edge=INK,w=1.8):
        curve(c,P(a),[tuple(P(v) for v in seg) for seg in segments],fill,edge,w)
    def poly(pts,fill,edge=INK,w=1.6): c.poly([P(v) for v in pts],fill,edge,w)
    def line(pts,fill=INK,w=1.3): c.line([P(v) for v in pts],fill,w)
    def oval(x,y,rx,ry,fill,edge=INK,w=1.4,angle=0): c.oval(P((x,y)),rx,ry,fill,edge,w,angle)
    return shape,poly,line,oval


def limb(c,name,root,goal,lengths,radii,color,light,bend,*,middle=None):
    if middle is None:
        middle,tip=two_bone_ik_points(root,goal,*lengths,bend,extension_margin=.15)
    else: tip=goal
    bone(c,name+'_lower',middle,tip,radii[1],radii[2],color,light,INK)
    bone(c,name+'_upper',root,middle,radii[0],radii[1],color,light,INK,bulk=1.30)
    return middle,tip


def hoof(c,name,p,view,angle=0,scale=1.,cloven=False):
    with c.part(name,p,key=(view,scale,cloven),degrees=angle):
        shape,poly,line,oval=local(c,p)
        f=scale
        # A frontal hoof is wide across the toe, a side hoof projects ahead.
        if view=='front':
            pts=[(-6*f,-6*f),(6*f,-6*f),(9*f,5*f),(8*f,9*f),(-8*f,9*f),(-9*f,5*f)]
        else:
            pts=[(-6*f,-6*f),(5*f,-6*f),(11*f,4*f),(12*f,9*f),(-7*f,9*f),(-8*f,4*f)]
        poly(pts,HOOF,INK,1.7)
        line([(-5*f,6*f),(7*f,6*f)],HOOF_L,1.2)
        line([(-4*f,-4*f),(0,-4*f),(4*f,3*f)],HOOF_L,1.)
        if cloven: line([(1*f,2*f),(2*f,9*f)],INK,1.5)


def hand(c,name,p,skin,light,angle,grasp=True,scale=1.):
    with c.part(name,p,key=(skin,light,grasp,scale),degrees=angle):
        shape,poly,line,oval=local(c,p)
        f=scale
        shape((-5*f,-4*f),((-1*f,-7*f),(8*f,-6*f),(9*f,-2*f)),
              ((12*f,3*f),(8*f,8*f),(3*f,7*f)),((-2*f,8*f),(-7*f,5*f),(-5*f,-4*f)),fill=skin)
        oval(2*f,-2*f,4*f,2*f,light,None)
        if grasp:
            line([(4*f,-3*f),(6*f,0),(4*f,3*f)],INK,1.)
            line([(8*f,0),(8*f,4*f),(5*f,6*f)],INK,1.)
        else: line([(3*f,2*f),(5*f,6*f)],INK,1.)


def finish(c,ground,collapse=0.):
    """Align a fallen rig with the standing ground anchor, without flattening it."""
    if collapse>.01:
        bottom=-math.inf
        for _,im,pivot,at,deg,sy in c.ops:
            yy,xx=np.nonzero(np.asarray(im.getchannel('A'))>=32)
            if len(yy):
                r=math.radians(deg)
                support=(xx-pivot[0])*math.sin(r)+(yy-pivot[1])*sy*math.cos(r)
                bottom=max(bottom,at[1]+float(support.max())+1)
        if math.isfinite(bottom):
            dy=round((ground*c.s-bottom)*min(1,collapse*2))
            c.ops=[(name,im,pivot,(at[0],at[1]+dy),deg,sy) for name,im,pivot,at,deg,sy in c.ops]
    return c.finish()


def metadata(target,name,plan,mass,action,traits,desc,game,*,ranged=False,active=.2,recover=.7):
    bind={k:{'animation':a,'events':[]} for k,a in [('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),('locomotion.turnaround','turnaround'),('combat.hurt','hit'),('combat.death','death')]}
    bind['action.melee.primary']={'animation':'attack_side','events':[
        {'t':0.,'event':'hitbox_active_start','source':target+'.melee'},
        {'t':active/(active+recover),'event':'hitbox_active_end','source':target+'.melee'}]}
    if ranged: bind['action.ranged.primary']={'animation':'shoot','events':[{'t':0.,'event':'projectile_release','source':target+'.arrow'}]}
    return {'actor':{'character_id':target,'display_name':name},'body':{'body_plan':plan,'body_kind':'Standard','mass_class':mass,'locomotion_hint':'Walk','traits':traits},'capabilities':{'traversal':{'walk':True},'interactions':{'talk':True}},'brain':{'default_preset':'patrol_peaceful'},'actions':{'default_preset':action},'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},'animation_bindings':bind,'tags':traits,'authoring_description':desc,'gameplay_description':game}


def publish(target,rows,render_fn,frame_size,body_box,actor,parents,out_dir):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=target,rows=rows,render_fn=render_fn,out_dir=out_dir,
        frame_size=frame_size,auto_crop=False,actor_metadata=actor,
        body_metrics_fn=lambda w,h:body_metrics_for_box(body_box,w,h),
        animation_key_map={name:name for name,_,_ in rows},pose_bodies='authored',
        sits_on_ground=True,parts=True,frame_transform_out=transform,track_parents=parents)
    parts=publish_rig_flipbook(target,rows,render_fn,out,transform,out_dir)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
