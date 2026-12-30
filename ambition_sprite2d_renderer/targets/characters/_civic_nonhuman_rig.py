"""Small shared publication and local-paint helpers for nonhumanoid civic robots.

The families own their geometry, gait and layering; this module only defines
common sprite conventions and publishes the actual PartScene tracks.
"""
from __future__ import annotations

import math
from pathlib import Path
from types import SimpleNamespace

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ._robot_defense import ATTACK_ROW, defense_preset, melee_binding

INK = '#283039'
DARK = '#414e56'
SIZE = (184, 184)
GROUND = 165.
YAW = 45.
TURN_YAWS = tuple(-YAW + 2*YAW*i/12 for i in range(13))
BASE_ROWS = [('idle', 12, 110), ('walk', 18, 75), ('talk', 12, 95),
             ('interact', 12, 85), ATTACK_ROW, ('hit', 6, 85), ('death', 9, 110),
             ('turnaround', len(TURN_YAWS), 50)]
LOOPS = {'idle', 'walk', 'run', 'talk'}
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS if r != 'turnaround'}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r,n,ms in BASE_ROWS if r != 'turnaround']


def context(spec):
    return SimpleNamespace(TARGET_NAME=spec.target, FRAME_SIZE=SIZE, GROUND=GROUND)


def shape(c, pts, fill, edge=INK, width=1.5):
    c.spline_polygon(pts, fill, edge, width, steps=7)


def line(c, pts, fill, width=1.2):
    c.spline_line(pts, fill, width, steps=6)


def paint(c, name, at, key, art, *, angle=0., scale_y=1.):
    with c.part(name, at=at, key=key, degrees=angle, scale_y=scale_y):
        if not c.cached:
            art(c)


def joint(c, name, at, radius, spec):
    def art(c):
        c.disk((0,0), radius, DARK, INK, 1.1)
        c.disk((0,0), radius*.60, spec.accent, INK, .7)
        c.disk((-radius*.16,-radius*.20), radius*.17, spec.light, None)
    paint(c,name,at,('joint',radius),art)


def link(c, name, a, b, length, width, spec, *, kind='plate'):
    """Fixed local raster anchored at a joint; only projected span changes."""
    dx,dy = b[0]-a[0], b[1]-a[1]
    def art(c):
        c.line([(0,0),(0,length)], INK, width*1.2)
        c.line([(0,0),(0,length)], DARK, width*.72)
        if kind == 'plate':
            shape(c,[(-width*.51,length*.16),(-width*.64,length*.35),
                     (-width*.35,length*.80),(0,length*.90),
                     (width*.35,length*.80),(width*.58,length*.35),
                     (width*.40,length*.16)],spec.shell,INK,1.0)
            line(c,[(-width*.29,length*.23),(-width*.36,length*.42),
                    (-width*.17,length*.70)],spec.light,.95)
        else:
            for f in (.2,.4,.6,.8):
                c.line([(-width*.41,length*f),(width*.41,length*f)],spec.shadow,1.)
    paint(c,name,a,('link',length,width,kind),art,
          angle=math.degrees(math.atan2(-dx,dy)),scale_y=max(.015,math.hypot(dx,dy)/length))


def phase(row, i, n):
    return i / max(1, n if row in LOOPS else n-1)


def metadata(spec, *, floating, family=None, body=None):
    family = family or ('hover_robot' if floating else 'tripod_robot')
    body = body or {'body_plan':'Floating' if floating else 'Multileg',
                    'body_kind':'Floating' if floating else 'Standard',
                    'mass_class':'Light' if floating else 'Medium',
                    'locomotion_hint':'Hover' if floating else 'Walk'}
    return {'actor':{'character_id':'npc_'+spec.target,'display_name':spec.name},
            'body':{**body, 'traits':['machine','civilian_robot',family,spec.style]},
            'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
            'tags':['townsfolk','machine','peaceful','civilian_robot',family],
            'authoring_description':f'{spec.role}. Proposed objective: {spec.objective}',
            'actions':{'default_preset':defense_preset(spec.target,family)},
            'animation_bindings':{'action.melee.primary':melee_binding(spec.target), **{k:{'animation':v,'events':[]} for k,v in (
                ('default','idle'),('locomotion.walk','walk'),('locomotion.turnaround','turnaround'),
                ('dialogue.talk','talk'),('interaction.talk','talk'),('interaction.use','interact'),
                ('combat.hurt','hit'),('combat.death','death'))}}}


def target(spec, view_frame, parents, *, floating=False, family=None, body=None, extra_rows=(), gait_cycle_px=None):
    data = metadata(spec, floating=floating, family=family, body=body)
    base_rows = BASE_ROWS + list(extra_rows)
    mirror_of = {**MIRROR_OF, **{r+'~mirrored':r for r,_,_ in extra_rows}}
    rows = ROWS + list(extra_rows) + [(r+'~mirrored',n,ms) for r,n,ms in extra_rows]
    tweens = [r for r,_,_ in rows if mirror_of.get(r,r) in LOOPS]
    if any(row == 'run' for row, _, _ in extra_rows):
        data['animation_bindings']['locomotion.run'] = {'animation': 'run', 'events': []}
    def frame(row,i,n):
        source = mirror_of.get(row,row)
        yaw = TURN_YAWS[i] if source == 'turnaround' else (-YAW if row in mirror_of else YAW)
        return view_frame(spec,source,i,n,yaw)
    def render(out_dir,**opts):
        out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
        transforms={}
        bbox=view_frame(spec,yaw=YAW).getbbox()
        outputs=build_sheet(target=spec.target,rows=rows,render_fn=frame,out_dir=out_dir,
            frame_size=SIZE,auto_crop=False,actor_metadata=data,
            body_metrics_fn=lambda w,h:body_metrics_for_box(bbox,w,h),
            animation_key_map={r:r for r,_,_ in base_rows},mirror_of=mirror_of,
            parts=True,frame_transform_out=transforms,track_parents=parents,tween_rows=tweens,
            row_looping={r:r in LOOPS for r,_,_ in base_rows})
        parts=publish_rig_flipbook(spec.target,rows,frame,outputs,transforms,out_dir,
                                   track_parents=parents,tween_rows=tweens,require_parts=True,gait_cycle_px=gait_cycle_px)
        return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
    return {'render':render,'actor_metadata':data}
