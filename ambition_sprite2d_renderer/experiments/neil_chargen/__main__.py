"""Generate Neil's native multiview SVG and articulated rigs."""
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

REVIEW_CLIPS=('idle','walk','talk','think','interact','run','crouch','jump')


def character_spec():
    return check(CharacterSpec(name='Neil onGras Turfson Chargen',base='heavy_male',family='crew_tailored',
        body=Body(height_cm=188,head=.175,shoulders=1.15,chest=1.22,waist=1.23,hips=1.09,
                  belly=.62,legs=1.00,arms=1.04,neck=.82,limbs=1.14,age=.55,
                  open_hand_roll='natural',rest_hand_style='graceful'),
        face=Face(eye_shape='round',jaw='round',jaw_width=1.08,head_width=1.06,
                  construction='smooth',expression_profile='neil_chargen'),
        hair=Hair(style='short',volume=.22),palette=Palette(skin='#966446',hair='#1e1a20',eyes='#46281c'),
        outfit=Outfit(top='shirt',top_color='#f4f2ec',top_fit='fitted',neckline='collar',
                      outer='jacket',outer_length='hip',outer_color='#303854',outer_open=True,
                      outer_finish='three_piece',suit_style='open_collar',waistcoat_motif='celestial',
                      trim_color='#583480',bottom='trousers',bottom_color='#4e6c9c',
                      shoes='shoes',shoe_color='#704830',sleeve_joint_ink='continuous')))


def motion_library(fig):
    k=Kit(fig); clips=build_library(fig); r,l='right','left'
    # One hand resting on the blazer at the side of the waistcoat; he
    # releases that hand when he walks or begins explaining with both arms.
    waist=k.hand_on_waist(r,height=.035,azimuth=60.,pole=(.32,.68,-.70),wrist=-4.)
    def pose(*,rh=None,lh=None,head=(0.,0.),face='neutral',vis='rest',blink=0.,lean=0.,opened=(0.,0.)):
        return k.pose(rh=rh or waist,lh=lh or k.relax(l),head=head,face=face,vis=vis,blink=blink,lean=lean,
                      relaxed_left=1.,relaxed_right=1.,open_right=opened[0],open_left=opened[1],geometric_arm_depth=1.)
    rest=pose()
    idle=[(0.,rest),(.18,rest),(.34,pose(head=(-3.,0.),face='look_up')),
          (.47,pose(head=(-3.,0.),face='look_up')),(.52,pose(blink=1.)),
          (.60,rest),(.83,pose(head=(1.,0.))),(1.,rest)]
    for name in ('idle','idle_side','idle_back'):
        clips[name]=replace(clips[name],frames=24,ms=62,keys=idle)
    for name in tuple(clips):
        if name!='talk' and not name.startswith('talk_'):continue
        emotion='neutral' if name=='talk' else name.removeprefix('talk_')
        keys=[]
        for g,h,v in ((0.,0.,'rest'),(.52,.22,'e'),(.82,.94,'a'),(.96,.70,'o'),(.35,.55,'m'),(0.,0.,'rest')):
            # Outward palms below the face, describing the size of a thing.
            rh=k.hand(r,.17+.30*g,.86-.48*g,.15+.39*g,pole=(.38,.68,-.58),wrist=-16.*g)
            lh=k.hand(l,.17+.31*h,.86-.51*h,.15+.42*h,pole=(.38,.68,-.58),wrist=-16.*h)
            keys.append(pose(rh=rh,lh=lh,head=(-3.*g,0.),lean=-2.*g,
                 face='look_up' if name=='talk' and g>.8 else emotion,vis=v,opened=(g,h)))
        clips[name]=replace(clips[name],frames=20,ms=66,keys=_cycle(keys))
    clips['think']=replace(clips['think'],keys=_cycle([pose(face='look_up',head=(-4.,0.)),
        pose(face='look_up',head=(-4.,0.),blink=1.),pose(face='look_down',head=(2.,0.)),rest]))
    return clips


def write(out_dir,*,views=VIEWS,clips=REVIEW_CLIPS):
    spec=character_spec(); library=motion_library(build(spec))
    callback=partial(limb_projection.compile_clips,mode='readable',library=library)
    with extras.using(head=head_parts):
        files=rig.write_character(spec,Path(out_dir),clips=callback,library=library,
                                  clips_by_view={v.key:tuple(clips) for v in views})
    limb_projection.prepare_art(files.svg_path,files.rigs,mode='readable')
    return files


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    p.add_argument('--views',nargs='+',choices=[v.key for v in VIEWS],default=[v.key for v in VIEWS])
    p.add_argument('--clips',nargs='+',choices=REVIEW_CLIPS,default=list(REVIEW_CLIPS))
    args=p.parse_args(argv)
    files=write(args.output,views=[v for v in VIEWS if v.key in args.views],clips=args.clips)
    for path in (files.spec_path,files.svg_path,*files.rigs.values()):print(path)
    return 0


if __name__=='__main__':raise SystemExit(main())
