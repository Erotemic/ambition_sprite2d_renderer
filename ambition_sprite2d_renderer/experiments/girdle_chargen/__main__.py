"""Native CharGen study of the logician Girdle; the production `girdle` target publishes it."""
from __future__ import annotations

import argparse
from dataclasses import replace
from functools import partial
from pathlib import Path

from ...chargen import extras, limb_projection, rig
from . import cartoon_head
from ...chargen.body import build
from ...chargen.geometry import VIEWS
from ...chargen.motion import Kit, build_library, _cycle
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check


REVIEW_CLIPS = ('idle','walk','talk','think','interact','run','crouch','jump')

#: The other rows of the production sheet: shared CharGen motion, opted in
#: by name (the projected compile draws no clip it is not told to).
SHARED_CLIPS = ('crouch_walk','fall','land_hard','land_recovery','dash_startup','dash','slide','roll',
                'wall_grab','wall_jump','ledge_grab','ledge_climb','ledge_getup','ledge_roll',
                'ledge_getup_attack','climb','swim','float_glide','block','hit','death','jab','punch',
                'slash','attack_side','attack_up','attack_down','air_neutral','air_forward','air_back',
                'air_down','air_up','charge','cast','celebrate','taunt','fight_idle','fight_walk',
                'front','front_talk')
REVIEW_CLIPS += SHARED_CLIPS


def character_spec():
    # The face fields resolve the native skull/neck scaffold; the authored
    # cartoon head is drawn by the target hook, not the generic face painter.
    return check(CharacterSpec(name='Girdle Chargen',base='slim_male',family='crew_tailored',
        body=Body(height_cm=174,head=.175,shoulders=.94,chest=.91,waist=.86,
                  hips=.90,legs=1.08,arms=1.02,neck=.91,limbs=.91,age=.70,
                  open_hand_roll='natural',rest_hand_style='graceful'),
        face=Face(eye_shape='round',eye_size=.82,eye_spacing=1.04,brow='arched',brow_weight=1.22,
                  nose='straight',nose_size=1.0,mouth_width=.80,lips=.50,jaw='long',
                  jaw_width=.94,chin=.95,head_width=.91,facial_length=1.035,
                  forehead_slope=-.48,cheekbones=.18,jaw_roundness=.74,relief=.70,
                  ears=1.18,ear_angle=.60,
                  construction='smooth',expression_profile='girdle_chargen'),
        hair=Hair(style='slicked_back',volume=.22,hairline_recession=.097),
        palette=Palette(skin='#eacbb3',hair='#342a2c',eyes='#493d40'),
        outfit=Outfit(top='shirt',top_color='#faf8ed',top_fit='fitted',neckline='collar',
                      outer='jacket',outer_color='#ece2c8',outer_open=True,
                      outer_finish='three_piece',trim_color='#cbbd9c',
                      bottom='trousers',bottom_color='#e7dcc0',shoes='shoes',
                      shoe_color='#704832',accessories=['round_glasses'],
                      eyewear_color='#211b25',eyewear_weight=2.14,
                      accent_color='#3e3448',sleeve_joint_ink='continuous')))


def motion_library(fig):
    """Restrained academic acting; locomotion retains shared foot placement."""
    k=Kit(fig)
    clips=build_library(fig)
    def behind(side):
        # Wrist offsets in the shoulder's body frame, posterior to the
        # torso and toward the center. Keep the forearms close and low so
        # the clasp reads as composed rather than splayed.
        return k.hand(side,-.24,.79,-.08,pole=(.28,.08,-.96),wrist=1.5)
    r,l='right','left'
    def pose(*,rh=None,vis='rest',blink=0.,head=(0.,0.),face='neutral',**kwargs):
        return k.pose(rh=rh or behind(r),lh=behind(l),head=head,vis=vis,
                      blink=blink,face=face,relaxed_right=1.,relaxed_left=1.,
                      geometric_arm_depth=1.,**kwargs)
    # The previous contact approximation intersected the authored face and
    # produced severe foreshortening/twists in the projected arm. Do not
    # attempt a spectacle reach until the rig can author a collision-free
    # fingertip contact. Keep the approved clasp and animate the head/face.
    rest=pose()
    idle=[(0.,rest),(.24,rest),(.34,pose(head=(-1.8,0.),face='look_up')),
          (.46,pose(head=(-1.8,0.),face='look_up')),
          (.51,pose(head=(0.,0.),blink=1.)),(.57,pose()),
          (.72,pose(head=(1.6,0.),face='look_down')),
          (.84,rest),(1.,rest)]
    for name in ('idle','idle_side','idle_back'):
        clips[name]=replace(clips[name],frames=32,ms=38,keys=idle)
    for name in ('walk','walk_away','walk_toward'):
        clips[name]=replace(clips[name],keys=[(t,replace(p,hands={r:behind(r),l:behind(l)},extra={**p.extra,'relaxed_right':1.,'relaxed_left':1.,'geometric_arm_depth':1.})) for t,p in clips[name].keys])
    for name in list(clips):
        if name!='talk' and not name.startswith('talk_'):
            continue
        emotion='neutral' if name=='talk' else name.removeprefix('talk_')
        poses=[]
        for g,v,accent in zip((0.,.42,1.,.74,.25,0.),('rest','e','a','o','m','rest'),
                              ('neutral','neutral','look_up','determined','neutral','neutral')):
            if g:
                # Keep his speaking gesture compact: forearm forward, elbow
                # tucked, palm lightly turned rather than a broad sweep.
                # At the strongest gesture, preserve a small downward and
                # outward component of the distal arm. A perfectly axial
                # forearm was disappearing behind its sleeve from the back.
                peak=max(0.,(g-.74)/.26)
                target=k.hand(r,.10+.28*g,.70-.20*g+.075*peak,
                              .08+.04*g+.065*peak,pole=(.30,.60,-.74),wrist=-4.)
            else:
                target=behind(r)
            poses.append(pose(rh=target,face=accent if name=='talk' else emotion,vis=v,head=(2.8*g,0.)))
        clips[name]=replace(clips[name],frames=16,ms=52,keys=_cycle(poses))
    clips['think']=replace(clips['think'],keys=_cycle([pose(head=(2.5,0.),face='look_down'),
        pose(head=(2.5,0.),face='look_down',blink=1.),pose(head=(-2.,0.),face='look_up'),
        pose(head=(2.5,0.),face='look_down')]))
    # The facing-camera rows the production sheet publishes.
    for name,source in (('front','idle'),('front_talk','talk')):
        clips[name]=replace(clips[source],name=name,view='front')
    # Fixed-facing shared strikes, not the stage-turn animation.
    for name in ('slash','attack_side','attack_up','attack_down'):
        clips[name]=replace(clips[name],turn=())
    return clips


def write(out_dir,*,views=VIEWS,clips=REVIEW_CLIPS):
    spec=character_spec()
    fig=build(spec)
    library=motion_library(fig)
    if 'arm_study' in clips:
        from .arm_study import study_clip
        library['arm_study']=study_clip(fig,library['idle'])
    callback=partial(limb_projection.compile_clips,mode='readable',library=library,
                     authored_clips=('arm_study',)+SHARED_CLIPS)
    with extras.using(head=cartoon_head.head_parts):
        files=rig.write_character(spec,Path(out_dir),clips=callback,library=library,
                                  clips_by_view={v.key:tuple(clips) for v in views})
    limb_projection.prepare_art(files.svg_path,files.rigs,mode='readable')
    return files


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--views',nargs='+',choices=[v.key for v in VIEWS],default=[v.key for v in VIEWS])
    p.add_argument('--clips',nargs='+',choices=(*REVIEW_CLIPS,'arm_study'),default=list(REVIEW_CLIPS))
    args=p.parse_args(argv)
    files=write(args.output,views=[v for v in VIEWS if v.key in args.views],clips=args.clips)
    for path in (files.spec_path,files.svg_path,*files.rigs.values()):
        print(path)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
