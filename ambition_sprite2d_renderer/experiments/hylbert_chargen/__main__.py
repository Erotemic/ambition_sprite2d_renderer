"""Generate Davy Hylbert's native multiview SVG and articulated rigs."""
from __future__ import annotations
import argparse
from dataclasses import replace
from functools import partial
from pathlib import Path
from ...chargen import extras, limb_projection, rig
from ...chargen.body import build
from ...chargen.geometry import VIEWS
from ...chargen.motion import Clip, Kit, build_library, _cycle
from ...chargen.ability_parts import ability_part, visible, pointing_hand_parts, transfer_visibility
from ...targets.characters import davy_hylbert as old
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check
from .cartoon_head import head_parts
from .prop_moves import PROP_CLIPS, SHARED_CLIPS, PROP_ANCHORS, PROP_SEAMS, prop_art, prop_clips

REVIEW_CLIPS=('idle','walk','talk','think','interact','run','crouch','jump')

SPECIAL_CLIPS = ('compressed_sense','polymath_chain',*PROP_CLIPS)
REVIEW_CLIPS += SPECIAL_CLIPS + SHARED_CLIPS

def character_spec():
    return check(CharacterSpec(name='Davy Hylbert Chargen',base='slim_male',family='crew_tailored',
        body=Body(height_cm=170,head=.168,shoulders=.91,chest=.94,waist=.89,hips=.90,
                  legs=1.06,arms=1.03,neck=.84,limbs=.92,age=.76,
                  open_hand_roll='natural',rest_hand_style='graceful'),
        face=Face(eye_shape='round',jaw='long',jaw_width=.90,head_width=.94,
                  facial_length=1.02,construction='smooth',expression_profile='hylbert_chargen'),
        hair=Hair(style='short',volume=.22),
        palette=Palette(skin='#eeceb8',hair='#f4f2ec',eyes='#1c1820'),
        outfit=Outfit(top='shirt',top_color='#f8f6ee',top_fit='fitted',neckline='collar',
                      outer='jacket',outer_length='hip',outer_color='#34426e',outer_open=True,
                      outer_finish='three_piece',suit_style='period',trim_color='#485886',
                      accent_color='#962e3a',bottom='trousers',bottom_color='#34426e',
                      shoes='shoes',shoe_color='#3c2c28',sleeve_joint_ink='continuous')))


def motion_library(fig):
    k=Kit(fig); clips=build_library(fig); r,l='right','left'
    # One hand near the waistcoat, the other behind the hip.
    pocket_target=k.hand_on_waist(r,height=.10,azimuth=60.,pole=(.35,.78,-.52),wrist=-4.)
    def pocket():
        return pocket_target
    def behind():
        return k.hand(l,-.18,.82,.02,pole=(.37,.20,-.90),wrist=0.)
    def pose(*,lh=None,head=(0.,0.),face='neutral',vis='rest',blink=0.,lean=-2.):
        return k.pose(rh=pocket(),lh=lh or behind(),lean=lean,head=head,face=face,vis=vis,
                      blink=blink,relaxed_left=1.,relaxed_right=1.,geometric_arm_depth=1.)
    rest=pose()
    idle=[(0.,rest),(.20,rest),(.35,pose(head=(-2.,0.),face='look_up')),
          (.47,pose(head=(-2.,0.),face='look_up')),(.52,pose(blink=1.)),
          (.59,pose()),(.78,pose(head=(1.4,0.))), (1.,rest)]
    for name in ('idle','idle_side','idle_back'):
        clips[name]=replace(clips[name],frames=24,ms=58,keys=idle)
    for name in ('walk','walk_toward','walk_away'):
        clips[name]=replace(clips[name],ms=98,keys=[(t,replace(p,lean=2.,hands={**p.hands,r:pocket()},
            extra={**p.extra,'relaxed_right':1.,'geometric_arm_depth':1.})) for t,p in clips[name].keys])
    for name in tuple(clips):
        if name!='talk' and not name.startswith('talk_'):continue
        emotion='neutral' if name=='talk' else name.removeprefix('talk_')
        keys=[]
        for g,v in zip((0.,.42,1.,.72,.30,0.),('rest','e','a','o','m','rest')):
            hand=k.hand(l,-.18+.75*g,.82-.30*g,.02+.17*g,
                        pole=(.50,.52,-.70),wrist=-4.*g)
            keys.append(pose(lh=hand,lean=-2.-1.5*g,head=(-2.4*g,0.),
                             face='look_up' if name=='talk' and g>.8 else emotion,vis=v))
        clips[name]=replace(clips[name],frames=16,ms=65,keys=_cycle(keys))
    clips['think']=replace(clips['think'],keys=_cycle([pose(face='look_down',head=(2.,0.)),
        pose(face='look_down',head=(2.,0.),blink=1.),pose(face='look_up',head=(-2.,0.)),rest]))
    count=pose(lh=k.hand(l,.40,.23,.36,pole=(.50,.62,-.60)),head=(-8.,0.),face='look_up',vis='e')
    count=replace(count,extra={**count.extra,'open_left':1.,'point_left':1.})
    def doors(p,n):
        return visible(p,**{f'door_{i}':i<=n for i in range(1,5)})
    clips['compressed_sense']=Clip('compressed_sense',16,74,True,_cycle([
        doors(count,1),doors(replace(count,head=(-5.,0.)),2),doors(count,3),doors(count,4)]),'front_3q','social')
    cast=pose(lh=k.hand(l,.78,.10,.35,pole=(.5,.5,-.65)),head=(-3.,0.),face='happy',vis='a',lean=6.)
    cast=replace(cast,extra={**cast.extra,'open_left':1.})
    clips['polymath_chain']=Clip('polymath_chain',16,78,False,[(0.,rest),(.20,doors(count,1)),
        (.40,doors(cast,2)),(.56,doors(cast,3)),(.75,doors(cast,4)),(1.,rest)],'front_3q','social')
    return prop_clips(k,clips,rest)


def ability_art(ctx,zmap):
    return [ability_part(ctx,f'door_{i}',lambda k,i=i:old._door(str(i),False,K=k),
                         anchor='head',offset=((i-2.5)*13.,-34.),size=.88)
            for i in range(1,5)]


def write(out_dir,*,views=VIEWS,clips=REVIEW_CLIPS):
    spec=character_spec(); library=motion_library(build(spec))
    def callback(fig,view,doc,names):
        result=limb_projection.compile_clips(fig,view,doc,names,mode='readable',library=library,
            authored_clips=SPECIAL_CLIPS+SHARED_CLIPS+PROP_ANCHORS,seams=PROP_SEAMS)
        return transfer_visibility(result,held='ability_hat_held_vis',worn='hat_worn_vis')
    with extras.using(head=head_parts,post_head=(ability_art,pointing_hand_parts,prop_art)):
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
    for path in (files.spec_path,files.svg_path,*files.rigs.values()):print(path)
    return 0


if __name__=='__main__':raise SystemExit(main())
