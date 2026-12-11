"""Generate Galwah's native multiview SVG and articulated rigs."""
from __future__ import annotations

import argparse
from dataclasses import replace
from functools import partial
from pathlib import Path

from ...chargen import extras, limb_projection, rig
from ...chargen.body import build
from ...chargen.geometry import VIEWS
from ...chargen.motion import Kit, build_library, _cycle
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check
from .cartoon_head import head_parts

REVIEW_CLIPS = ('idle', 'walk', 'talk', 'think', 'interact', 'run', 'crouch', 'jump')


def character_spec():
    return check(CharacterSpec(name='Galwah Chargen', base='slim_male', family='crew_tailored',
        body=Body(height_cm=168, head=.178, shoulders=.91, chest=.91, waist=.86,
                  hips=.90, legs=1.08, arms=1.02, neck=.80, limbs=.90, age=.08,
                  open_hand_roll='natural', rest_hand_style='graceful'),
        face=Face(eye_shape='almond', jaw='long', jaw_width=.86, head_width=.92,
                  facial_length=1.03, expression_profile='galwah_chargen', construction='smooth'),
        hair=Hair(style='short', volume=.85),
        palette=Palette(skin='#f0d4be', hair='#2e2428', eyes='#3c2c28'),
        outfit=Outfit(top='shirt', top_color='#f8f4ea', neckline='collar', top_fit='fitted',
                      outer='coat', outer_length='knee', outer_color='#2e4e46',
                      outer_open=True, outer_finish='frock_coat', outer_flare=.15,
                      outer_drape='open_hanging', trim_color='#e2d4b0', accent_color='#221e28',
                      bottom='trousers', bottom_color='#9696a2', shoes='shoes',
                      shoe_color='#2e2628', sleeve_joint_ink='continuous')))


def motion_library(fig):
    """Quick, contained gestures with both wrists below the face."""
    k=Kit(fig)
    clips=build_library(fig)
    def rest_hand(side):
        return k.hand(side,.05,.94,.09,pole=(.35,.18,-.93),wrist=0.)
    r,l='right','left'
    def pose(*,rh=None,lh=None,lean=4.,head=(0.,0.),face='determined',vis='rest',blink=0.):
        return k.pose(rh=rh or rest_hand(r),lh=lh or rest_hand(l),lean=lean,
                      head=head,face=face,vis=vis,blink=blink,relaxed_left=1.,
                      relaxed_right=1.,geometric_arm_depth=1.)
    idle=_cycle([pose(),pose(head=(1.8,0.),face='look_down'),pose(head=(1.8,0.),face='look_down',blink=1.),
                 pose(head=(-2.5,0.),face='look_up'),pose(),pose()])
    for name in ('idle','idle_side','idle_back'):
        clips[name]=replace(clips[name],frames=24,ms=52,keys=idle)
    for name in ('walk','walk_toward','walk_away'):
        clips[name]=replace(clips[name],ms=85,keys=[(t,replace(p,lean=7.,extra={**p.extra,
            'geometric_arm_depth':1.})) for t,p in clips[name].keys])
    for name in tuple(clips):
        if name!='talk' and not name.startswith('talk_'):
            continue
        emotion='determined' if name=='talk' else name.removeprefix('talk_')
        keys=[]
        for g,v in zip((0.,.45,1.,.70,.25,0.),('rest','e','a','o','m','rest')):
            hand=k.hand(r,.12+.49*g,.90-.37*g,.10+.10*g,pole=(.42,.38,-.82),wrist=-4.*g)
            keys.append(pose(rh=hand,lean=4.+2.*g,head=(-2.*g,0.),face=emotion,vis=v))
        clips[name]=replace(clips[name],frames=16,ms=48,keys=_cycle(keys))
    clips['think']=replace(clips['think'],keys=_cycle([pose(face='look_down',head=(3.,0.)),
        pose(face='look_down',head=(3.,0.),blink=1.),pose(face='look_up',head=(-2.,0.)),pose()]))
    return clips


def write(out_dir, *, views=VIEWS, clips=REVIEW_CLIPS):
    spec=character_spec()
    library=motion_library(build(spec))
    callback=partial(limb_projection.compile_clips,mode='readable',library=library)
    with extras.using(head=head_parts):
        files=rig.write_character(spec,Path(out_dir),clips=callback,library=library,
                                  clips_by_view={v.key:tuple(clips) for v in views})
    limb_projection.prepare_art(files.svg_path,files.rigs,mode='readable')
    return files


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--views',nargs='+',choices=[v.key for v in VIEWS],default=[v.key for v in VIEWS])
    p.add_argument('--clips',nargs='+',choices=REVIEW_CLIPS,default=list(REVIEW_CLIPS))
    args=p.parse_args(argv)
    files=write(args.output,views=[v for v in VIEWS if v.key in args.views],clips=args.clips)
    for path in (files.spec_path,files.svg_path,*files.rigs.values()):
        print(path)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
