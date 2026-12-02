"""Mechanical Bull: the World Rustling Federation's autonomous rodeo machine.

The folded chassis uses four independently keyed hoof goals. The same assembly
supplies the settled pose and the change into the upright form.
Game content owns locomotion, rider physics, scoring and damage.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import frame_phase, rotate_point, smooth_track as track, smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import sample_step
from ...core.measure import body_metrics_for_box
from . import _mechanical_bull_assembly as assembly
from ._mechanical_bull_parts import HOOF_BOTTOM

TARGET_NAME = "mechanical_bull"
FRAME_SIZE = assembly.FRAME_SIZE
CX, GROUND = assembly.CX, assembly.GROUND
BODY_BOX = (CX-114, GROUND-190, CX+114, GROUND+1)
BASE_ROWS = [('idle',12,110), ('walk',12,80), ('run',12,60), ('notice',8,80),
             ('windup',10,75), ('attack_side',16,65), ('buck',16,70),
             ('kick',12,70), ('hit',8,80), ('death',12,90), ('death_idle',1,200)]
ARRIVAL_ROWS = BASE_ROWS + [('transform', assembly.BODY_FRAMES, assembly.FRAME_MS)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in ARRIVAL_ROWS}
ROWS = ARRIVAL_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in ARRIVAL_ROWS]
LOOPS = {'idle','walk','run','death_idle'}
# Keep the independently solved mechanical links synchronized. Rather than
# tween each link independently, sample the constraint solver at every frame.
TWEENS = []
TRAITS = ['western','mechanical','rodeo','bull','wrf']
ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME,'display_name':'Mechanical Bull'},
    'body': {'body_plan':'Quadruped','body_kind':'Standard','mass_class':'Heavy',
             'locomotion_hint':'Walk','traits':TRAITS},
    'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags': ['enemy',*TRAITS],
    'authoring_description': 'A heavy autonomous mechanical rodeo bull, with a red leather saddle, articulated bucking hinge, armored shoulders, curved metal horns, cloven hooves and hydraulic legs.',
    'gameplay_description': 'Charges and gores, bucks a rider, or kicks backward. The two chassis halves and saddle follow physical pivots. Mounting, movement and hit detection are game-owned.',
    'animation_bindings': {
        'default': {'animation':'idle','events':[]},
        'transform': {'animation':'transform','events':[]},
        'locomotion.walk': {'animation':'walk','events':[]},
        'locomotion.run': {'animation':'run','events':[]},
        'action.melee.primary': {'animation':'attack_side','events':[]},
        'action.special.primary': {'animation':'buck','events':[]},
        'combat.hurt': {'animation':'hit','events':[]},
        'combat.death': {'animation':'death','events':[]},
    },
}

@dataclass(frozen=True)
class Pose:
    shift:float=0.
    drop:float=0.
    pitch:float=0.
    rear:float=0.
    neck:float=0.
    head:float=0.
    jaw:float=0.
    tail:float=0.
    blink:float=0.
    mood:float=.15
    pressure:float=.35
    gait:float=0.
    stride:float=0.
    run:bool=False
    charge:float=0.
    hind_lift:float=0.
    hind_kick:float=0.
    fore_lift:float=0.
    death:float=0.
    time:float=0.


def pose_for(row,i,n):
    t=frame_phase(i,n,row in LOOPS); a=math.tau*t
    q=Pose(time=t,drop=.8*math.sin(a),neck=1.7*math.sin(a),tail=6*(math.sin(a+.5)-math.sin(.5)),
           blink=max(0.,math.cos(a-4.7))**38)
    def k(*keys):return track(t,keys)
    if row in ('walk','run'):
        run=row=='run'
        return replace(q,gait=t,stride=1.,run=run,drop=-4*abs(math.sin(a)),pitch=(4 if run else 1)+2*math.sin(a),
                       rear=4*math.sin(a+.8),neck=5*math.sin(a-.4),head=-3 if run else 0,
                       pressure=.75 if run else .5,mood=.65 if run else .2)
    if row=='notice':
        u=math.sin(math.pi*t/2);return replace(q,neck=-18*u,head=-9*u,mood=-.45*u,pressure=.5+.25*u)
    if row=='windup':
        u=smoothstep(t);return replace(q,shift=-11*u,drop=10*u,pitch=6*u,rear=-8*u,
            neck=17*u,head=18*u,charge=-u,pressure=.35+.65*u,mood=.9*u,tail=18*u)
    if row=='attack_side':
        return replace(q,shift=k((0,-11),(.20,-15),(.40,23),(.55,27),(.80,8),(1,0)),
            drop=k((0,10),(.22,13),(.43,12),(.65,0),(1,0)),
            pitch=k((0,6),(.22,8),(.43,11),(.60,-9),(.77,-3),(1,0)),
            rear=k((0,-8),(.22,-12),(.42,2),(.69,1),(1,0)),
            neck=k((0,17),(.22,22),(.42,24),(.60,-13),(1,0)),
            head=k((0,18),(.22,20),(.42,15),(.60,-15),(1,0)),
            charge=k((0,-1),(.22,-1),(.43,1),(.58,1),(.85,.15),(1,0)),
            fore_lift=k((0,0),(.25,0),(.40,9),(.56,3),(.70,0),(1,0)),
            pressure=1.,mood=.95,tail=-20*math.sin(a))
    if row in ('buck','kick'):
        power=1. if row=='buck' else .78
        return replace(q,shift=k((0,0),(.20,5),(.41,12),(.64,4),(1,0)),
            drop=k((0,0),(.18,9),(.39,-17),(.55,-8),(.74,12),(1,0))*power,
            pitch=k((0,0),(.18,-5),(.40,13),(.55,12),(.74,-7),(1,0))*power,
            rear=k((0,0),(.18,-12),(.41,37),(.54,30),(.68,-14),(.80,5),(1,0))*power,
            neck=k((0,0),(.18,-9),(.4,19),(.55,22),(.74,-13),(1,0))*power,
            head=k((0,0),(.18,-5),(.4,16),(.55,12),(.74,-10),(1,0))*power,
            hind_lift=k((0,0),(.18,0),(.41,105),(.54,85),(.70,0),(1,0))*power,
            hind_kick=k((0,0),(.18,0),(.41,-39),(.54,-36),(.70,8),(1,0))*power,
            tail=k((0,0),(.20,14),(.42,-45),(.58,-30),(.77,22),(1,0))*power,
            pressure=.92,mood=.83,jaw=4*math.sin(math.pi*t))
    if row=='hit':
        u=math.sin(math.pi*t);return replace(q,shift=-14*u,drop=5*u,pitch=-8*u,rear=9*u,neck=-16*u,head=-8*u,blink=u,jaw=8*u,tail=18*u)
    if row in ('death','death_idle'):
        u=smoothstep(t) if row=='death' else 1.
        return replace(q,drop=54*u,pitch=8*u,rear=-8*u,neck=12*u,head=4*u,death=u,
                       blink=u,pressure=.35*(1-u),tail=-12*u,jaw=5*u)
    return q


def hoof_motion(q: Pose, *, hind: bool, far: bool) -> assembly.HoofMotion:
    x = lift = pitch = 0.
    if q.stride:
        phase = q.gait + ((.48 if hind else 0.) + (.16 if far else 0.) if q.run
                          else (.5 if hind else 0.) + (.5 if far else 0.))
        x, lift, pitch = sample_step(phase, 0., 22 if q.run else 15, 22 if q.run else 13,
                                     stance=.58 if q.run else .64, pitch_per_lift=.5)
    if hind:
        lift += q.hind_lift * (.92 if far else 1.)
        x += q.hind_kick + 8 * q.charge - 20 * q.death
        if lift > 4:
            pitch = -min(35., lift * .40)
    else:
        x += 40 * q.charge + 24 * q.death
        lift += q.fore_lift * (.8 if far else 1.)
        pitch += min(14., q.fore_lift * .6)
    sole = ((-17,13),(18,13),(-21,8),(21,7)) if hind else ((-16,13),(15,13),(-18,10),(17,10))
    bottom = max(rotate_point(point, pitch)[1] for point in sole)
    return assembly.HoofMotion((x, HOOF_BOTTOM - bottom - lift), pitch)


def quadruped_motion(q: Pose) -> assembly.QuadrupedMotion:
    return assembly.QuadrupedMotion(
        chassis=(q.shift, q.drop), pitch=q.pitch, rear_pitch=q.rear,
        far_hind=hoof_motion(q, hind=True, far=True), near_hind=hoof_motion(q, hind=True, far=False),
        far_fore=hoof_motion(q, hind=False, far=True), near_fore=hoof_motion(q, hind=False, far=False),
        neck=q.neck, head=q.head, jaw=q.jaw, tail=q.tail,
        blink=round(q.blink * 8) / 8, mood=.42 + round((q.mood - .15) * 8) / 8,
        pressure=round(q.pressure * 8) / 8, time=q.time, damage=q.death,
    )


def render_frame(row,i,n):
    base = MIRROR_OF.get(row, row)
    face = -1 if row in MIRROR_OF else 1
    if base == 'transform':
        return assembly.frame_at(1. - frame_phase(i, n, loop=False), face, pack_folded=True)
    return assembly.frame_at(0., face, beast=quadruped_motion(pose_for(base, i, n)), pack_folded=True)


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,tween_rows=TWEENS,geometry_tracks=assembly.GEOMETRY_TRACKS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,tween_rows=TWEENS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())

TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
