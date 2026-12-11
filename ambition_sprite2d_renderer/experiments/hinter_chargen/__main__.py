"""Generate Jeff Hinter's native multiview SVG and articulated rigs."""
from __future__ import annotations
import argparse
from dataclasses import replace
from functools import partial
from pathlib import Path
from ...chargen import extras, limb_projection, rig
from ...chargen.body import build
from ...chargen.geometry import VIEWS
from ...chargen.motion import Clip, Kit, build_library, _cycle
from ...chargen.ability_parts import ability_part, visible, pointing_hand_parts, glyph
from ...targets.characters import jeff_hinter as old
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check
from .cartoon_head import head_parts

REVIEW_CLIPS = ('idle', 'walk', 'talk', 'think', 'interact', 'run', 'crouch', 'jump')

SPECIAL_CLIPS = ('hint','visualize_2d','shout_14','shout_3','taunt')
REVIEW_CLIPS += SPECIAL_CLIPS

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
    hint=visible(pose(rh=k.hand(r,.42,.04,.39,pole=(.63,.36,-.67)),head=(4.,0.),
                      lean=10.,face='happy',vis='a',opened=1.),hint_mark=1)
    hint=replace(hint,extra={**hint.extra,'point_right':1.})
    clips['hint']=Clip('hint',14,65,False,[(0.,rest),(.3,hint),(.76,hint),(1.,rest)],'front_3q','social')
    plane=pose(rh=k.hand(r,.61,.17,.46,pole=(.65,.42,-.56)),
               lh=k.hand(l,.62,.32,.47,pole=(.65,.42,-.56)),head=(5.,0.),lean=6.,face='determined',opened=1.)
    plane=replace(plane,extra={**plane.extra,'open_left':1.})
    stages=[visible(plane,**{f'scatter_{j}':i==j for j in range(4)}) for i in range(4)]
    clips['visualize_2d']=Clip('visualize_2d',16,69,False,[(0.,rest),(.2,stages[0]),(.4,stages[1]),
        (.6,stages[2]),(.8,stages[3]),(1.,stages[3])],'front_3q','social')
    wind=k.crouch(.035,lean=12.,rh=k.hand(r,.30,.60,.16),lh=k.hand(l,.30,.60,.16),face='determined',blink=1.,
                 relaxed_right=0.,relaxed_left=0.)
    shout=k.pose(rh=k.hand(r,.15,-.72,.60,pole=(.72,.18,-.53)),
                 lh=k.hand(l,.15,-.72,.60,pole=(.72,.18,-.53)),lean=-6.,head=(-13.,0.),
                 face='surprised',vis='a',open_right=1.,open_left=1.,geometric_arm_depth=1.)
    flat=pose(head=(9.,0.),lean=8.,face='sad')
    clips['shout_14']=Clip('shout_14',16,58,False,[(0.,rest),(.2,wind),(.4,visible(shout,fourteen=1)),
        (.85,visible(shout,fourteen=1)),(1.,rest)],'front_3q','social')
    clips['shout_3']=Clip('shout_3',16,58,False,[(0.,rest),(.2,wind),(.35,visible(shout,three=1)),
        (.6,visible(shout,three=1)),(.8,visible(flat,two=1)),(1.,visible(flat,two=1))],'front_3q','social')
    clips['taunt']=replace(clips['shout_14'],name='taunt')
    return clips


def ability_art(ctx,zmap):
    parts=[ability_part(ctx,name,lambda k,s=s,c=c,d=d:glyph(k,s,12.,c,d,old.R.STROKES),offset=(22.,-35.),size=1.22)
           for name,s,c,d in (('hint_mark','!',old.HOT,old.HOT_DARK),('fourteen','14',old.HOT,old.HOT_DARK),
                              ('three','3',old.NET,old.NET_DARK),('two','2',old.VIOLET,(96,70,170,255)))]
    for i,count in enumerate((2,5,8,len(old.POINTS))):
        parts.append(ability_part(ctx,f'scatter_{i}',lambda k,count=count,i=i:old._scatter(count,i==3,K=k),
                                  offset=(32.,-18.),size=1.1))
    return parts


def write(out_dir, *, views=VIEWS, clips=REVIEW_CLIPS):
    spec = character_spec(); library = motion_library(build(spec))
    callback = partial(limb_projection.compile_clips, mode='readable', library=library, authored_clips=SPECIAL_CLIPS)
    with extras.using(head=head_parts,post_head=(ability_art,pointing_hand_parts)):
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
