"""Generate Neil's native multiview SVG and articulated rigs."""
from __future__ import annotations
import argparse
from dataclasses import replace
from functools import partial
from pathlib import Path
from ...chargen import extras, limb_projection, rig
from ...chargen.body import build
from ...chargen.geometry import VIEWS
from ...chargen.motion import Clip, Kit, build_library, _cycle
from ...chargen.ability_parts import ability_part, visible, pointing_hand_parts
from ...targets.characters import neil_ongras_turfson as old
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check
from .cartoon_head import head_parts
from .ground_moves import GROUND_CLIPS, GROUND_SEAMS, ground_art, ground_clips

REVIEW_CLIPS=('idle','walk','talk','think','interact','run','crouch','jump')

SPECIAL_CLIPS = ('point_sky','cosmic_lecture',*GROUND_CLIPS,'celebrate','taunt','interact')
SHARED_CLIPS=('fall','land','land_hard','block','hit','death','attack_side','fight_idle','fight_walk','front','front_talk')
REVIEW_CLIPS += tuple(c for c in SPECIAL_CLIPS if c not in REVIEW_CLIPS)+SHARED_CLIPS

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
    sky=visible(pose(rh=k.hand(r,.50,-.76,.40,pole=(.75,.08,-.42)),head=(-13.,0.),
                     face='look_up',vis='a',lean=-5.,opened=(1.,0.)),sky_stars=1)
    sky=replace(sky,extra={**sky.extra,'point_right':1.})
    clips['point_sky']=Clip('point_sky',14,65,False,[(0.,rest),(.3,sky),(.8,sky),(1.,rest)],'front_3q','social')
    lecture=[]
    for i,(g,v) in enumerate(((.65,'e'),(.84,'a'),(.70,'o'),(.88,'m'))):
        p=pose(rh=k.hand(r,.15,-g,.58,pole=(.75,.12,-.42)),
               lh=k.hand(l,.15,-.67,.60,pole=(.75,.12,-.42)),head=(-9.,0.),
               lean=-4.,face='look_up',vis=v,opened=(1.,1.))
        lecture.append(visible(p,**{f'cosmos_{j}':i==j for j in range(4)}))
    clips['cosmic_lecture']=Clip('cosmic_lecture',20,66,True,_cycle(lecture),'front_3q','social')
    clips.update(ground_clips(k,rest))
    cheer=pose(rh=k.hand(r,.16,-.68,.65,pole=(.88,.12,-.40)),
        lh=k.hand(l,.18,-.70,.66,pole=(.88,.12,-.40)),head=(-10.,0.),
        face='happy',vis='a',lean=-5.,opened=(1.,1.))
    prep=k.crouch(.055,face='happy',geometric_arm_depth=1.)
    lifted=replace(cheer,root=(0.,-.045*k.H,0.),feet={r:k.bfoot(r,.05,.95),l:k.bfoot(l,-.05,.95)})
    clips['celebrate']=Clip('celebrate',16,44,False,[(0.,rest),(.18,prep),
        (.40,visible(lifted,celebration_stars=1)),(.62,visible(cheer,celebration_stars=1)),
        (.80,cheer),(1.,rest)],'front_3q','social')
    boast=pose(rh=k.hand(r,.36,.25,.43,pole=(.65,.35,-.66)),head=(-5.,0.),
        face='smug',vis='a',lean=-3.,opened=(1.,0.))
    clips['taunt']=Clip('taunt',16,47,False,[(0.,rest),(.23,boast),
        (.40,visible(boast,taunt_star=1)),(.80,visible(boast,taunt_star=1)),(1.,rest)],'front_3q','social')
    greet=pose(rh=k.hand(r,.69,.25,.23,pole=(.50,.65,-.56)),head=(1.,0.),
        face='happy',vis='e',opened=(1.,0.))
    clips['interact']=Clip('interact',16,45,False,[(0.,rest),(.25,greet),
        (.48,visible(greet,interact_star=1)),(.70,greet),(1.,rest)],'front_3q','social')
    clips['attack_side']=replace(clips['attack_side'],turn=())
    for name,source in (('land','land_hard'),('front','idle'),('front_talk','talk')):
        clips[name]=replace(clips[source],name=name,view='front' if name.startswith('front') else clips[source].view)
    return clips


def ability_art(ctx,zmap):
    def star(k):
        def paint(d):
            for x,y,r in ((0.,0.,3.5),(9.,7.,2.2)):
                k.poly(d,[(x,y-r),(x+r*.23,y-r*.23),(x+r,y),(x+r*.23,y+r*.23),
                          (x,y+r),(x-r*.23,y+r*.23),(x-r,y),(x-r*.23,y-r*.23)],old.STAR)
        return k.piece(('stars',),paint)
    parts=[ability_part(ctx,'sky_stars',star,anchor='head',offset=(-28.*ctx.view.c+30.*ctx.view.s,-33.),size=1.25)]
    for i,(x,y) in enumerate(((-23.,-36.),(3.,-39.),(23.,-36.),(3.,-33.))):
        parts.append(ability_part(ctx,f'cosmos_{i}',lambda k:old._planet(4.,K=k)+star(k),
                                  offset=(x,y)))
    parts.extend([ability_part(ctx,'celebration_stars',star,offset=(-25.,-38.),size=1.25),
                  ability_part(ctx,'taunt_star',star,offset=(25.,-26.),size=.7),
                  ability_part(ctx,'interact_star',star,anchor='near_grip',offset=(8.,-5.),size=.7)])
    return parts


def write(out_dir,*,views=VIEWS,clips=REVIEW_CLIPS):
    spec=character_spec(); library=motion_library(build(spec))
    callback=partial(limb_projection.compile_clips,mode='readable',library=library,authored_clips=SPECIAL_CLIPS+SHARED_CLIPS,seams=GROUND_SEAMS)
    with extras.using(head=head_parts,post_head=(ability_art,ground_art,pointing_hand_parts)):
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
