"""Generate Jeff Hinter's native multiview SVG and articulated rigs."""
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
    return check(CharacterSpec(name='Jeff Hinter Chargen', base='slim_male', family='crew_tailored',
        body=Body(height_cm=178, head=.168, shoulders=.90, chest=.88, waist=.86, hips=.88,
                  legs=1.07, arms=1.05, neck=.90, limbs=.88, age=.46,
                  open_hand_roll='natural', rest_hand_style='graceful'),
        face=Face(eye_shape='round', jaw='long', jaw_width=.86, head_width=.92,
                  facial_length=1.06, construction='smooth', expression_profile='hinter_chargen'),
        hair=Hair(style='short', volume=.22),
        palette=Palette(skin='#f0d0be', hair='#625a5a', eyes='#1c1820'),
        outfit=Outfit(top='sweater', top_color='#34527c', top_fit='regular',
                      neckline='collar', shirt_collar_color='#f4f2ec', tucked=False,
                      bottom='trousers', bottom_color='#80828e', shoes='shoes',
                      shoe_color='#46342e', sleeve_joint_ink='continuous')))


def motion_library(fig):
    k = Kit(fig); clips = build_library(fig); r, l = 'right', 'left'
    # Relaxed, upright: unlike the hotel proprietor, both hands hang free.
    def rest_hand(side):
        return k.hand(side, .035, .93, .08, pole=(.36,.22,-.90))
    def pose(*, rh=None, lh=None, head=(0.,0.), face='neutral', vis='rest',
             blink=0., lean=0., opened=0.):
        return k.pose(rh=rh or rest_hand(r), lh=lh or rest_hand(l), head=head,
                      lean=lean, face=face, vis=vis, blink=blink,
                      relaxed_right=1., relaxed_left=1., open_right=opened,
                      geometric_arm_depth=1.)
    rest = pose()
    idle = [(0.,rest),(.18,rest),(.35,pose(head=(-4.,0.),face='look_up')),
            (.48,pose(head=(-4.,0.),face='look_up')),(.53,pose(blink=1.)),
            (.60,rest),(.84,pose(head=(-1.,0.),face='happy')),(1.,rest)]
    for name in ('idle','idle_side','idle_back'):
        clips[name] = replace(clips[name], frames=24, ms=62, keys=idle)
    for name in tuple(clips):
        if name != 'talk' and not name.startswith('talk_'):
            continue
        emotion = 'neutral' if name == 'talk' else name.removeprefix('talk_')
        keys=[]
        for g, v in ((0.,'rest'),(.46,'e'),(.92,'a'),(.65,'o'),(.30,'m'),(0.,'rest')):
            # Single open hand, explaining something just in front of him.
            hand = k.hand(r,.035+.52*g,.93-.55*g,.08+.21*g,
                          pole=(.44,.56,-.70),wrist=-8.*g)
            keys.append(pose(rh=hand, head=(-2.*g,0.), lean=2.*g,
                             face=emotion, vis=v, opened=g))
        clips[name] = replace(clips[name], frames=20, ms=65, keys=_cycle(keys))
    clips['think'] = replace(clips['think'], keys=_cycle([
        pose(head=(-5.,0.),face='look_up'),pose(head=(-5.,0.),face='look_up',blink=1.),
        pose(head=(2.,0.),face='look_down'),rest]))
    return clips


def write(out_dir, *, views=VIEWS, clips=REVIEW_CLIPS):
    spec = character_spec(); library = motion_library(build(spec))
    callback = partial(limb_projection.compile_clips, mode='readable', library=library)
    with extras.using(head=head_parts):
        files = rig.write_character(spec, Path(out_dir), clips=callback, library=library,
                                    clips_by_view={v.key:tuple(clips) for v in views})
    limb_projection.prepare_art(files.svg_path, files.rigs, mode='readable')
    return files


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('output',type=Path)
    p.add_argument('--views',nargs='+',choices=[v.key for v in VIEWS],default=[v.key for v in VIEWS])
    p.add_argument('--clips',nargs='+',choices=REVIEW_CLIPS,default=list(REVIEW_CLIPS))
    args=p.parse_args(argv)
    files=write(args.output,views=[v for v in VIEWS if v.key in args.views],clips=args.clips)
    for path in (files.spec_path,files.svg_path,*files.rigs.values()):print(path)
    return 0


if __name__=='__main__':raise SystemExit(main())
