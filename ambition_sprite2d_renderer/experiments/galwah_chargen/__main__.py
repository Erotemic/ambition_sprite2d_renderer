"""Generate Galwah's native multiview SVG and articulated rigs."""
from __future__ import annotations

import argparse
import math
from dataclasses import replace
from pathlib import Path

from ...chargen import extras, limb_projection, rig
from ...chargen.body import build
from ...chargen.geometry import VIEWS, add3, sub3, norm3, scale3
from ...chargen.motion import Clip, Kit, build_library, _cycle
from ...chargen.ability_parts import ability_part, visible, grip_part, ground_part, vector_burst, transfer_visibility
from ...targets.characters import galwah as old
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check
from .cartoon_head import head_parts
from .sidearm import field_gear, pistol_art, holster_grip_point
from .coat import dress, sweep_pose, cut_tracks

REVIEW_CLIPS = ('idle', 'walk', 'talk', 'think', 'interact', 'run', 'crouch', 'jump')

SPECIAL_CLIPS = ('pocket_watch', 'theorem', 'duel', 'draw', 'death', 'hair_rake', 'coat_reveal')
ALIASES = ('rest','front','front_talk')
SHARED_CLIPS = ('attack_side','fight_idle','fight_walk','hit')
REVIEW_CLIPS += SPECIAL_CLIPS + ALIASES + SHARED_CLIPS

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
                      shoe_color='#403029', shoe_style='tailored', sleeve_joint_ink='continuous')))


def motion_library(fig, *, mirrored=False):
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
    rest=pose()
    watch=visible(pose(rh=k.hand(r,.36,.35,.26,pole=(.5,.72,-.45),wrist=-15.),
                       head=(12.,0.),face='look_down'),watch=1)
    watch=replace(watch,extra={**watch.extra,'relaxed_right':0.})
    clips['pocket_watch']=Clip('pocket_watch',12,85,False,[(0.,rest),(.25,watch),(.73,watch),(1.,rest)],'front_3q','social')
    def write_at(fwd,down,out,stage):
        p=pose(rh=k.hand(r,fwd,down,out,pole=(.55,.40,-.73),wrist=-12.),
               lh=k.hand(l,.28,.58,.21,pole=(.52,.55,-.65)),
               head=(-3.,0.),face='determined',vis='a')
        p=replace(p,extra={**p.extra,'relaxed_right':0.,'open_left':1.})
        return visible(p,quill=1,**{f'roots_{i}':i==stage for i in range(1,7)})
    clips['theorem']=Clip('theorem',18,62,False,[(0.,rest),(.16,write_at(.57,.18,.28,1)),
        (.29,write_at(.70,.04,.32,2)),(.42,write_at(.63,.32,.38,3)),(.55,write_at(.76,.14,.24,4)),
        (.69,write_at(.58,.24,.40,5)),(.82,write_at(.65,.12,.30,6)),(1.,rest)],'front_3q','social')
    # His original duel is reluctant, not an athletic combat flourish.
    # The muzzle follows the visual prop's local coordinate system.
    shooting,other=(l,r) if mirrored else (r,l)
    sign=-1. if shooting==r else 1.
    def with_axis(p,axis):
        hands=dict(p.hands)
        hands[shooting]=replace(hands[shooting],direction=norm3(axis))
        return replace(p,hands=hands)
    def armed(fwd,down,out,*,lean=-4.,head=(2.,0.),face='sad',flash=False,drawn=True,axis=(0.,.4,1.)):
        hands={shooting:k.hand(shooting,fwd,down,out,pole=(.45,.75,-.34)),
               other:k.hand(other,-.13,.86,.12)}
        p=k.braced(front=.10,rear=-.12,weight=.35,drop=.018,lean=lean,head=head,
            rh=hands[r],lh=hands[l],face=face,
            geometric_arm_depth=1.,**{'relaxed_'+shooting:0.,'relaxed_'+other:1.})
        return visible(with_axis(p,axis),pistol=drawn,muzzle_flash=flash)
    # Contact is derived from the same body-space grip as the leather art.
    # Use a stationary contact pose for the actual visibility handoff.
    from ...chargen.draw import grip_point
    from ...chargen.drawkit import make_ctx
    from ...chargen.svgout import Canvas
    from ...chargen.pose3d import solve_reachable3
    context=make_ctx(fig,replace(VIEWS[0],mirrored=mirrored),Canvas(1.,(0.,0.)))
    contact=holster_grip_point(context)
    axis=norm3((sign*.10,.95,.18))
    wrist_offset=math.dist(fig.joints[shooting+'_wrist'],grip_point(fig,shooting))
    at=sub3(sub3(contact,scale3(axis,wrist_offset)),fig.joints[shooting+'_shoulder'])
    reach=armed(.11,.54,.14,drawn=False,axis=axis)
    reach=replace(reach,hands={**reach.hands,shooting:replace(reach.hands[shooting],at=at)})
    reach=sweep_pose(reach,2)
    draw=visible(reach,pistol=1)
    aim=sweep_pose(armed(.91,.03,.12,axis=(sign*.10,-.035,1.)),1)
    kick=sweep_pose(armed(.78,-.13,.14,lean=-9.,head=(7.,0.),face='pained',flash=True,axis=(sign*.12,-.40,.91)),1)
    lower=sweep_pose(armed(.55,.55,.17,face='sad',axis=(sign*.12,.55,.83)),1)
    h=rest.hands[shooting]; shoulder=fig.joints[shooting+'_shoulder']
    elbow,wrist=solve_reachable3(shoulder,add3(shoulder,h.at),k.rest.ua[shooting],k.rest.fa[shooting],h.pole)
    duel_rest=with_axis(rest,sub3(wrist,elbow))
    clips['duel']=Clip('duel',20,43,False,[(0.,duel_rest),(.08,sweep_pose(duel_rest,1)),(.16,reach),(.24,reach),(.30,draw),(.41,aim),
        (.54,aim),(.58,kick),(.68,replace(kick,extra={**kick.extra,'ability_muzzle_flash_vis':0.})),
        (.81,lower),(.91,draw),(.95,reach),(.98,sweep_pose(duel_rest,1)),(1.,duel_rest)],'side','attack')
    # The same draw with no shot: he holds his aim at the end.
    clips['draw']=Clip('draw',12,43,False,[(0.,duel_rest),(.14,sweep_pose(duel_rest,1)),(.30,reach),(.46,reach),(.60,draw),(.82,aim),
        (1.,aim)],'side','attack')
    # An idle adjustment of the coat, not a second weapon draw.
    hands={shooting:k.hand(shooting,.12,.58,.40,pole=(.55,.3,-.78)),
           other:k.hand(other,.03,.81,.17)}
    reveal=pose(rh=hands[r],lh=hands[l],head=(4.,0.))
    clips['coat_reveal']=Clip('coat_reveal',24,55,False,[(0.,rest),(.18,sweep_pose(rest,1)),
        (.36,sweep_pose(reveal,2)),(.64,sweep_pose(reveal,2)),(.82,sweep_pose(rest,1)),(1.,rest)],'front_3q','social')
    # Brief, smaller openings on alternating locomotion peaks.
    for name in ('walk','walk_toward','walk_away','run'):
        clip=clips[name]
        clips[name]=replace(clip,keys=[(t,sweep_pose(p,1 if .18<t<.40 or .68<t<.90 else 0)) for t,p in clip.keys])
    # The papers leave his hands and fall around him as he collapses.
    death=clips['death']
    from ...chargen.motion import pose_at
    stages=[]
    for t in sorted(set([t for t,_ in death.keys]+[.20,.50,.80])):
        p=pose_at(death,t,k.rest)
        phase=1 if t<.42 else 2 if t<.76 else 3
        stages.append((t,visible(p,**{f'papers_{phase}':1}) if 0.<t<1. else p))
    clips['death']=replace(death,frames=16,ms=58,keys=stages)
    # A brief agitated temple gesture, distinct from the watch inspection.
    hair=pose(rh=k.hand(r,.02,-.62,.20,pole=(.88,.08,-.46),wrist=-8.),
              head=(6.,-5.),face='pained')
    hair=replace(hair,extra={**hair.extra,'open_right':1.,'relaxed_right':0.})
    clips['hair_rake']=Clip('hair_rake',16,65,False,[(0.,rest),(.32,hair),(.58,hair),
        (.79,replace(hair,head=(3.,-3.))),(1.,rest)],'front_3q','social')
    # Fixed-facing shared strike, not the stage-turn animation.
    clips['attack_side']=replace(clips['attack_side'],turn=())
    for name,source in (('rest','idle'),('front','idle'),('front_talk','talk')):
        clips[name]=replace(clips[source],name=name,view='front' if name.startswith('front') else clips[source].view)
    return clips


def ability_art(ctx,zmap):
    def watch(k):
        def shape(d):
            k.oval(d,(0.,0.),3.6,3.6,old.WHITE)
            k.rrect(d,-.7,-5.4,.7,-3.,.7,old.WHITE)
        def detail(d):
            k.oval(d,(0.,0.),2.5,2.5,old.PAPER)
            k.line(d,[(0.,-1.9),(0.,0.),(1.4,.6)],old.INK,.5)
        return k.solid(('watch',),shape,old.GOLD,detail,outline=1.,rim=.3,shade=.4,shade_colour=old.GOLD_DARK)
    parts=[ability_part(ctx,'watch',watch,anchor='near_grip',offset=(3.,-2.)),
           ability_part(ctx,'quill',lambda k:old._quill(K=k),anchor='near_grip'),
           grip_part(ctx,zmap,'pistol',pistol_art,side='left' if ctx.view.mirrored else 'right'),
           grip_part(ctx,zmap,'muzzle_flash',lambda k:vector_burst(k,6.,old.GOLD,old.GOLD_DARK),
                     offset=(16.,-3.),side='left' if ctx.view.mirrored else 'right',behind=False)]
    f=ctx.fig
    for stage in (1,2,3):
        # Three independent page positions in stage space, not glued to the
        # falling actor's hips. The stage alternatives retain the same anchor.
        def pages(k,stage=stage):
            out=[]
            for i in range(3):
                x=(i-1)*13.-stage*3.; y=-(4-stage)*12.-i*3.
                out.append(f'<g transform="translate({x} {y}) rotate({35*i+55*stage})">'+
                           old._page(i,K=k)+'</g>')
            return ''.join(out)
        parts.append(ground_part(ctx,f'papers_{stage}',pages,at=(0.,-.20*f.H,.10*f.H),z=75.))
    for i in range(1,7):
        parts.append(ability_part(ctx,f'roots_{i}',lambda k,i=i:old._roots(min(i,5),0 if i<6 else 36,i==6,K=k),
                                 anchor='head',offset=(30.,-26.),size=1.05))
    return parts


def write(out_dir, *, views=VIEWS, clips=REVIEW_CLIPS, coatless=False, add_clips=None, include_mirror=True):
    """``add_clips(fig, library)`` adds a caller's own posed clips (for
    example the poker table's) and returns their names; they compile as
    authored clips, with the same coat, holster and head as every other."""
    spec=character_spec()
    fig=build(spec)
    library=motion_library(fig)
    mirrored_library=motion_library(build(spec),mirrored=True)
    extra=tuple(add_clips(fig,library)) if add_clips else ()
    if add_clips:
        add_clips(fig,mirrored_library)
    def callback(fig,view,doc,names):
        result=limb_projection.compile_clips(fig,view,doc,names,mode='readable',
            library=mirrored_library if view.mirrored else library,
            authored_clips=SPECIAL_CLIPS+ALIASES+SHARED_CLIPS+extra)
        lib=mirrored_library if view.mirrored else library
        for name,clip in result.items():
            clip['channels'].update(cut_tracks(lib[name],coatless=coatless))
        return transfer_visibility(result,held='ability_pistol_vis',worn='holstered_pistol_vis')
    def dressed_head(ctx,parts,joints):
        return head_parts(ctx,dress(ctx,parts,coatless=coatless),joints)
    with extras.using(field_gear,head=dressed_head,post_head=(ability_art,)):
        files=rig.write_character(spec,Path(out_dir),clips=callback,library=library,include_mirror=include_mirror,
                                  mirror_clips=callback,clips_by_view={v.key:tuple(clips) for v in views})
    limb_projection.prepare_art(files.svg_path,files.rigs,mode='readable')
    if files.mirrored_rigs:
        limb_projection.prepare_art(files.svg_path.with_name(files.svg_path.stem+'.mirrored.svg'),
                                    files.mirrored_rigs,mode='readable')
    return files


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--views',nargs='+',choices=[v.key for v in VIEWS],default=[v.key for v in VIEWS])
    p.add_argument('--clips',nargs='+',choices=REVIEW_CLIPS,default=list(REVIEW_CLIPS))
    p.add_argument('--coatless',action='store_true',help='Publish the shirt and waistcoat costume without the outer coat')
    args=p.parse_args(argv)
    files=write(args.output,views=[v for v in VIEWS if v.key in args.views],clips=args.clips,coatless=args.coatless)
    for path in (files.spec_path,files.svg_path,*files.rigs.values()):
        print(path)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
