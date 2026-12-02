"""An ordinary sheet ghost. The lower body can drape over a mount's back."""
from __future__ import annotations

import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.part_scene import PartScene
from ...authoring.rig import frame_phase, smooth_track, add, rotate_point
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box
from ._sheet_ghost_cloth import INK, CLOTH, LIGHT, SHADE, FAR, DEEP, HOLE, shape, fold, eye

TARGET_NAME = 'sheet_ghost'
FRAME_SIZE = (224, 208)
GROUND = 164.
BODY_BOX = (83, 46, 142, 165)
SEAT = ((BODY_BOX[0]+BODY_BOX[2]-1)/2, GROUND)
ROWS = [('idle', 12, 110), ('walk', 12, 80), ('run', 12, 60),
        ('fly_idle', 12, 110), ('fly', 12, 75), ('turnaround', 5, 90),
        ('ride_idle', 12, 110), ('notice', 6, 80), ('windup', 8, 75),
        ('attack_side', 10, 65), ('hit', 6, 75), ('death', 12, 90),
        ('death_idle', 1, 200)]
TWEENS = ['idle', 'walk', 'run', 'fly_idle', 'fly', 'ride_idle']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Sheet Ghost'},
    'body': {'body_plan': 'HumanoidBiped', 'body_kind': 'Floating',
             'mass_class': 'Light', 'locomotion_hint': 'Hover',
             'traits': ['ghost', 'sheet_ghost', 'rider']},
    'capabilities': {'traversal': {'walk': True, 'fly': True}},
    'actions': {'default_preset': 'peaceful'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {key: {'animation': row, 'events': []} for key, row in [
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'),
        ('locomotion.fly', 'fly'), ('locomotion.turnaround', 'turnaround'),
        ('action.melee.primary', 'attack_side'), ('combat.hurt', 'hit'),
        ('combat.death', 'death')]},
    'sockets': {'rider_seat': {'source': 'sheet_ghost.geometry',
                              'point': dict(zip(('x', 'y'), SEAT))}},
    'tags': ['ghost', 'sheet_ghost', 'rider'],
    'authoring_description': 'A plain pale sheet with black eye holes, hanging folds, and two corners that lift like arms. No logic symbols or costume.',
    'gameplay_description': 'The ghost floats independently or sits on an equine mount. The idle drape fits a seat on the mount back. The ride_idle row has a longer side drape. Mount permission and row selection belong to the game.',
}


def _corner(c, name, at, angle, near, view, scale=1.):
    with c.part(name, at=at, degrees=angle, scale_y=scale, parent='body', key=('corner', near, view)):
        shape(c, [(-8,-6),(2,-8),(11,-2),(19,9),(31,19),(29,26),
                  (14,22),(5,13),(-7,10)], CLOTH if near else FAR)
        shape(c, [(-4,3),(8,2),(16,12),(27,20),(16,16),(5,10)], SHADE, None)
        fold(c, [(1,-3),(9,0),(15,8),(24,17)], LIGHT, 1.6)


def _body(c, at, pitch, view, expression, ride, scale=1.):
    front = view == 'front'
    shift = 0 if front else 5 if view == 'quarter' else 10
    # The dome and the lower folds form one continuous sheet.
    if ride:
        hem = [(36,16),(39,31),(34,52),(22,62),(9,55),(0,37),
               (-17,44),(-36,29),(-39,17)]
    else:
        hem = [(36,15),(42,28),(33,35),(20,29),(8,38),(-7,29),
               (-23,37),(-39,26),(-37,13)]
    if front:
        dome = [(-32,-4),(-30,-25),(-27,-46),(-19,-65),(-7,-76),
                (7,-76),(19,-65),(27,-46),(30,-25),(32,-4)]
    else:
        dome = [(-32,-4),(-29,-26),(-26,-46),(-17,-66),(-3,-77),
                (13,-75),(26,-63),(31,-44),(28,-22),(32,-4)]
    with c.part('body', at=at, degrees=pitch, scale_y=scale, key=('body',view,ride)):
        shape(c,dome+hem,CLOTH,INK,2.0)
        shape(c,[(-23,-43),(-14,-63),(-2,-72),(11,-71),(21,-62),
                 (9,-61),(-6,-50),(-12,-28),(-16,-6),(-26,15),
                 (-29,26),(-34,22),(-29,1)],LIGHT,None)
        if ride:
            shape(c,[(25,-51),(26,-20),(30,4),(36,25),(31,49),(22,58),
                     (13,50),(13,34),(18,14),(17,-6),(22,-32)],SHADE,None)
            shape(c,[(-23,-16),(-24,8),(-34,20),(-30,30),(-18,39),
                     (-14,24),(-17,10),(-15,-6)],FAR,None)
            fold(c,[(-13,-7),(-13,11),(-17,31)],DEEP,1.3)
            fold(c,[(7,-5),(14,14),(10,32),(17,52)],LIGHT,2.)
            fold(c,[(21,8),(25,24),(22,46)],DEEP,1.15)
        else:
            shape(c,[(25,-48),(26,-20),(30,4),(38,25),(33,31),(21,25),
                     (15,15),(16,-3),(21,-28)],SHADE,None)
            shape(c,[(-24,-9),(-23,9),(-34,23),(-25,32),(-18,28),(-18,13)],SHADE,None)
            fold(c,[(-10,-8),(-7,9),(-11,26)],LIGHT,2.2)
            fold(c,[(5,-9),(9,8),(8,31)],DEEP,1.3)
        fold(c,[(-23,-24),(-20,-7),(-24,9)],SHADE,1.6)
    with c.part('face', at=add(at,rotate_point((shift,-47*scale),pitch)),
                degrees=pitch, scale_y=scale, parent='body', key=('face',view,expression)):
        eyes = [(-11,-2,5.7,9.0,-8),(11,-2,5.7,9.0,8)] if front else (
            [(-10,-2,5.8,8.7,-8),(10,-1,4.4,7.8,8)] if view == 'quarter' else
            [(-6,-2,6.1,9,-7),(12,-1,3.2,7.2,8)])
        for x,y,rx,ry,a in eyes:
            if expression=='hurt':
                fold(c, [(x-rx,y-1),(x,y+2),(x+rx,y-2)], HOLE, 2.1)
            else:
                eye(c,x,y,rx,ry,a)
                if expression=='angry':
                    c.poly([(x-rx-1,y-ry-1),(x+rx+1,y-ry-1),(x+rx+1,y-ry+4)],CLOTH,None)
        if expression in ('angry','surprise'):
            eye(c, 1, 16, 4.4 if expression=='angry' else 3.4, 7.2, -5)
        else:
            c.oval((1,16),2.8,4.2,HOLE,None,angle=-5)


def scene(anim,i,n,view='quarter'):
    t=frame_phase(i,n,anim in TWEENS); w=math.tau*t
    c=PartScene(sys.modules[__name__],subpixel=True)
    ride=anim=='ride_idle'; moving=anim in ('walk','run','fly')
    bob=1.5*math.sin(w); pitch=2.2*math.sin(w+.4)
    expression='neutral'; reach=0.; dx=0.; scale=1.
    if ride:
        bob=.6*math.sin(w);pitch=2*math.sin(w);reach=32.
    if moving:
        pitch=12+3*math.sin(w);bob=2*math.sin(w);reach=14.
    if anim=='notice':
        reach=27*math.sin(math.pi*t);expression='surprise';pitch=-6*math.sin(math.pi*t)
    elif anim=='windup':
        reach=45*smooth_track(t,[(0,0),(1,1)]);expression='angry';pitch=-10*t
    elif anim=='attack_side':
        k=smooth_track(t,[(0,0),(.24,1),(.53,.8),(1,0)])
        pitch=30*k;dx=12*k;reach=50*k;expression='angry'
    elif anim=='hit':
        k=math.sin(math.pi*t);pitch=-15*k;dx=-8*k;reach=34*k;expression='hurt'
    elif anim in ('death','death_idle'):
        k=t if anim=='death' else 1.
        if k>=.65:
            # The ghost leaves a loose sheet, with no face or body inside.
            u=min(1.,(k-.65)/.35)
            with c.part('collapsed_sheet', at=(SEAT[0],GROUND-10-8*(1-u)),key='collapsed'):
                shape(c,[(-42,3),(-32,-6),(-17,-5),(-7,-16),(11,-13),(25,-4),(40,3),(27,8),(4,7),(-21,10)],CLOTH)
                shape(c,[(-32,1),(-12,-2),(-7,-12),(5,-5),(20,2),(27,7),(3,5),(-16,7)],SHADE,None)
                fold(c,[(-24,1),(-9,-3),(1,-9),(18,1)],LIGHT,1.6)
            return c
        scale=1-.80*smooth_track(k,[(0,0),(.15,0),(.65,1)])
        bob=0.;pitch=5*k;expression='hurt';reach=-25*k
    # The lower body stays at the same authored anchor for both poses.
    root=(SEAT[0]+dx,GROUND-39*scale+bob)
    def B(p): return add(root,rotate_point((p[0],p[1]*scale),pitch))
    # Corner direction is a visual choice for the front/quarter silhouette.
    far_angle = 125 + reach*.6 + 5*math.sin(w)
    near_angle = 34 - reach + 5*math.sin(w+.8)
    _corner(c,'far_corner',B((-22,-16)),pitch+far_angle,False,view,scale)
    _body(c,root,pitch,view,expression,ride,scale)
    _corner(c,'near_corner',B((22,-16)),pitch+near_angle,True,view,scale)
    return c


def pose(anim,i,n,view='quarter'):
    return scene(anim,i,n,view).finish()


def render_frame(anim,i,n):
    if anim=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=pose('idle',0,12,view)
        return rigdoc.mirrored_canvas(im) if i<2 else im
    return pose(anim,i,n,'side' if anim=='ride_idle' else 'quarter')


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
        actor_metadata=ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={name:name for name,_,_ in ROWS},pose_bodies='authored',
        parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                              tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
