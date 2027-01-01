"""Generate Ramen-nujan's native multiview SVG and articulated rigs."""
from __future__ import annotations
import argparse
from dataclasses import replace
from pathlib import Path
from ...chargen import extras, limb_projection, rig
from ...chargen.body import build
from ...chargen.geometry import VIEWS
from ...chargen.motion import Clip, Kit, build_library, _cycle
from ...chargen.ability_parts import pointing_hand_parts
from ...targets.characters import ramen_nujan as old
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check
from .cartoon_head import head_parts
from .coat import CARROT, COAT, LINING, NIGHT, tailor
from .maths import BONES, hanger, maths_art, show
from .scarf import scarf_art, tails

SHEET_CLIPS=tuple(name for name,_n,_ms in old.ROWS)
REVIEW_CLIPS=(*SHEET_CLIPS,'front','front_talk')


def character_spec():
    return check(CharacterSpec(name='Ramen-nujan',base='slim_male',family='cast',
        body=Body(height_cm=168,head=.178,shoulders=.97,chest=1.0,waist=1.02,hips=1.0,belly=.10,
                  neck=.98,limbs=1.0,age=.24,open_hand_roll='natural',rest_hand_style='graceful'),
        face=Face(construction='smooth',expression_profile='ramen_nujan_chargen'),
        hair=Hair(style='short',volume=.22),
        palette=Palette(skin='#b67850',hair='#1e1a28',eyes='#4a2c1e'),
        outfit=Outfit(top='shirt',top_color=NIGHT,top_fit='fitted',neckline='collar',
                      outer='coat',outer_length='knee',outer_color=COAT,outer_open=False,
                      outer_drape='hanging',outer_flare=.55,trim_color=LINING,accent_color=CARROT,
                      bottom='trousers',bottom_color='#eadfc4',shoes='shoes',shoe_style='tailored',
                      shoe_color='#7a4428',sleeve_joint_ink='continuous')))


#: Rows whose hands write, point or push: how each hand is held in them.
POINT={'jab':'right','jab_2':'left','attack_up':'right','air_up':'right','tilt_up':'right','pummel':'right','interact':'right'}
OPEN=('punch','attack_side','attack_down','tilt_down','dash_attack','cast','grab','grab_dash','grab_hold','throw_forward','throw_back',
      'throw_up','throw_down','block','shield_hit','parry','fall','teeter','air_down')
#: Rows that show his face and the front of his coat. The rest are in profile.
OBLIQUE=('jab','jab_2','punch','slash','attack_side','attack_up','attack_down','tilt_up','tilt_down','air_neutral','air_up',
         'air_forward','air_down','charge','smash_charge','cast','special_side','special_up','special_down','block','shield_hit','parry',
         'grab','grab_hold','pummel','throw_forward','throw_up','throw_down','taunt','float_glide','fall','crouch','death')


def motion_library(fig):
    k=Kit(fig); clips=build_library(fig); r,l='right','left'
    def clip(name,frames,ms,keys,*,loop=False,view='front_3q',category='attack'):
        clips[name]=Clip(name,frames,ms,loop,keys,view,category)
    def held(p,**hands):
        extra=dict(p.extra)
        for side,mode in hands.items():
            extra.update({f'relaxed_{side}':0.,f'open_{side}':1.})
            if mode=='point':extra[f'point_{side}']=1.
        return replace(p,extra=extra)
    # At rest his hands are behind his back, and he looks up.
    def behind(side):
        return k.hand(side,-.24,.74,-.06,pole=(.62,.16,-.76),wrist=-10.)
    def pose(*,rh=None,lh=None,head=(-4.,0.),face='look_up',vis='rest',blink=0.,lean=-2.,**kw):
        return k.pose(rh=rh or behind(r),lh=lh or behind(l),lean=lean,head=head,face=face,vis=vis,
                      blink=blink,relaxed_left=1.,relaxed_right=1.,geometric_arm_depth=1.,**kw)
    rest=pose()
    idle=[(0.,rest),(.30,pose(head=(-6.,0.))),(.50,pose(head=(-6.,1.))),(.62,pose(head=(-5.,0.),blink=1.)),
          (.70,pose()),(1.,rest)]
    for name in ('idle','idle_side','idle_back'):
        clips[name]=replace(clips[name],frames=24,ms=58,keys=idle)
    # He explains with one raised finger, and the other hand stays behind him.
    keys=[]
    for g,v in zip((0.,.5,1.,.8,.9,.4,0.),('rest','e','a','o','e','m','rest')):
        p=pose(rh=k.hand(r,-.10+.62*g,.72-.52*g,.02+.20*g,pole=(.50,.62,-.60)),lean=-2.+4.*g,
               head=(-4.+3.*g,0.),face='happy' if g>.95 else 'look_up',vis=v)
        keys.append(held(p,right='point') if g>.7 else p)
    clips['talk']=replace(clips['talk'],frames=16,ms=65,keys=_cycle(keys))
    for name,source in (('front','idle'),('front_talk','talk')):
        clips[name]=replace(clips[source],name=name,view='front')

    guard=k.guard(face='neutral')
    # A finger, the other finger, and an open palm. In the oblique view a hand
    # reads at full reach when it also crosses toward his far side.
    reach=dict(pole=(.55,.75,-.30))
    def poke(side):
        other=l if side==r else r
        hands={side:k.hand(side,.95,.10,-.30 if side==r else .30,**reach),other:k.hand(other,.22,.52,.16)}
        return k.braced(front=.26,rear=-.22,weight=.62,lean=9.,rh=hands[r],lh=hands[l],vis='a')
    for name,side in (('jab',r),('jab_2',l)):
        clip(name,8,36,[(0.,guard),(.22,poke(side)),(.58,poke(side)),(1.,guard)])
    wind=k.braced(front=.16,rear=-.30,weight=.30,lean=-9.,rh=k.hand(r,-.30,.32,.32,pole=(.6,.4,-.6)),lh=k.hand(l,.45,.30,.10))
    push=k.braced(front=.36,rear=-.30,weight=.70,drop=.085,lean=15.,rh=k.hand(r,.97,.06,-.24,**reach),lh=k.hand(l,-.10,.60,.30),vis='a')
    clip('punch',10,42,[(0.,guard),(.24,wind),(.44,push),(.74,push),(1.,guard)])
    both=replace(push,hands={r:k.hand(r,.95,.16,-.26,**reach),l:k.hand(l,.93,-.02,.10,**reach)},lean=18.)
    load=replace(wind,hands={r:k.hand(r,-.25,.40,.26,pole=(.6,.4,-.6)),l:k.hand(l,-.10,.45,.28,pole=(.6,.4,-.6))},lean=-12.)
    clip('attack_side',14,42,[(0.,guard),(.26,load),(.42,both),(.74,both),(1.,guard)])
    # The summation sweep: from behind his head to the ground before him.
    over=k.braced(front=.18,rear=-.26,weight=.35,lean=-10.,head=(4.,0.),rh=k.hand(r,-.35,-.80,.25,pole=(.7,.1,-.6)))
    out_=k.braced(front=.30,rear=-.26,weight=.60,lean=8.,rh=k.hand(r,.72,-.62,.18,pole=(.6,.3,-.6)),face='determined',vis='a')
    down=k.braced(front=.34,rear=-.28,weight=.68,drop=.10,lean=22.,head=(-14.,0.),rh=k.hand(r,.80,.42,.16,pole=(.6,.5,-.5)),vis='a')
    clip('slash',12,50,[(0.,guard),(.22,over),(.42,out_),(.58,down),(.76,down),(1.,guard)])
    tick0=k.braced(front=.18,rear=-.22,drop=.09,lean=12.,rh=k.hand(r,.82,.18,.16,pole=(.6,.5,-.5)))
    tick1=k.braced(front=.18,rear=-.22,drop=.02,lean=-8.,head=(-10.,0.),rh=k.hand(r,.30,-.90,.18,pole=(.7,.1,-.6)),vis='o')
    tick2=replace(tick1,lean=-13.,hands={**tick1.hands,r:k.hand(r,-.38,-.78,.24,pole=(.7,.1,-.6))})
    clip('tilt_up',10,44,[(0.,guard),(.24,tick0),(.46,tick1),(.64,tick2),(.78,tick2),(1.,guard)])
    # In the air: his symbols go round him; two kicks; a finger raised.
    air=k.air(face='determined')
    spread=held(k.air(lean=0.,head=(-6.,0.),rh=k.hand(r,.10,.02,.95,pole=(.5,.5,-.6)),lh=k.hand(l,.30,.02,.90,pole=(.5,.5,-.6)),
                      rf=k.bfoot(r,.18,.80),lf=k.bfoot(l,-.10,.72),face='happy',vis='a'),right='open',left='open')
    clip('air_neutral',12,40,[(0.,air),(.14,spread),(.40,replace(spread,lean=-7.)),(.70,replace(spread,lean=7.)),(1.,air)])
    kick=k.air(lean=-20.,head=(10.,0.),rh=k.hand(r,-.35,.40,.40,pole=(.6,.4,-.5)),lh=k.hand(l,.35,.45,.35,pole=(.6,.4,-.5)),
               rf=k.bfoot(r,.92,.18,.04),lf=k.bfoot(l,-.12,.70),face='determined',vis='a')
    clip('air_forward',12,36,[(0.,air),(.16,replace(kick,feet={**kick.feet,r:k.bfoot(r,.42,.48)})),(.32,kick),(.64,kick),(1.,air)])
    up=k.air(lean=-6.,head=(-14.,0.),rh=k.hand(r,.14,-.96,.14,pole=(.7,.1,-.6)),lh=k.hand(l,-.15,.55,.30),
             rf=k.bfoot(r,.14,.92),lf=k.bfoot(l,-.12,.80),face='happy',vis='o')
    clip('air_up',12,36,[(0.,air),(.18,k.air(lean=10.,rh=k.hand(r,.35,.75,.15))),(.40,up),(.72,up),(1.,air)])
    # A theorem arrives: eyes shut, palms together. ``look_down`` closes them.
    palms=lambda **kw:held(pose(rh=k.hand(r,.46,.34,-.13,pole=(.80,.60,-.10),wrist=40.),lh=k.hand(l,.46,.34,-.17,pole=(.35,.90,-.10),wrist=40.),
                                face='look_down',**kw),right='open',left='open')
    arrive=[palms(lean=-2.,head=(-8.,0.)),palms(lean=-3.5,head=(-11.,0.)),palms(lean=-2.,head=(-9.,2.)),palms(lean=-1.,head=(-8.,0.))]
    clip('charge',8,76,_cycle(arrive),loop=True,category='ranged')
    clip('smash_charge',8,76,_cycle(arrive),loop=True,category='smash')
    bow=palms(lean=24.,head=(14.,0.))
    clip('taunt',12,85,[(0.,rest),(.18,arrive[0]),(.46,bow),(.70,bow),(.88,arrive[0]),(1.,rest)],category='social')
    # 1729: he hails a cab, and drives it. His feet are on its boards.
    hail=held(pose(rh=k.hand(r,.30,-.92,.20,pole=(.7,.1,-.6)),lean=5.,face='happy',vis='a'),right='point')
    def wheel(jolt,*,horn=False):
        return k.pose(root=(-.055,-.175-.006*jolt,0.),lean=5.+jolt,head=(-4.+jolt,0.),
                      rh=k.hand(r,.74,.46 if horn else .24,.02,pole=(.5,.8,-.2)),lh=k.hand(l,.80,.18,-.04,pole=(.5,.8,-.2)),
                      rf=k.foot(r,.30,.02,.02,toe=8.),lf=k.foot(l,.38,.03,.02,toe=8.),face='happy' if horn else 'neutral',vis='a' if horn else 'rest')
    clip('special_side',10,90,[(0.,hail),(.08,hail),(.12,wheel(0.)),(.24,wheel(1.4)),(.34,wheel(-.8)),(.45,wheel(1.,horn=True)),
                               (.56,wheel(-.6,horn=True)),(.68,wheel(1.4)),(.80,wheel(-.8)),(1.,wheel(0.))],category='special')
    # A series that does not converge: each term is a step up.
    def step(lead,trail,sway):
        return k.air(lean=sway,head=(-12.,0.),rh=k.hand(r,.16,-.95,.14,pole=(.7,.1,-.6)),lh=behind(l),
                     rf=k.bfoot(r,.34,.55) if lead==r else k.bfoot(r,-.10,.92),lf=k.bfoot(l,.34,.55) if lead==l else k.bfoot(l,-.10,.92),
                     face='look_down')
    clip('special_up',12,75,[(0.,guard),(.12,k.crouch(.14,face='look_down')),(.26,step(r,l,3.)),(.48,step(l,r,-2.)),(.70,step(r,l,3.)),
                             (.88,replace(spread,face=step(r,l,0.).face)),(1.,replace(spread,face=step(r,l,0.).face))],category='special')
    # -1/12: the sum of all you throw at him. He waits for it, eyes shut.
    calm=held(pose(rh=k.hand(r,.88,.20,-.28,pole=(.5,.75,-.4),wrist=-38.),lean=-3.,head=(-2.,0.),face='look_down'),right='open')
    clip('special_down',10,66,[(0.,rest),(.18,calm),(.50,replace(calm,lean=-1.)),(.82,calm),(1.,rest)],category='special')
    # He floats the way he dreams, and he falls with his arms out.
    drift=[k.pose(lean=a,head=(-16.,0.),rh=k.hand(r,-.52,.55+d,.34,pole=(.6,.3,-.6)),lh=k.hand(l,-.45,.50-d,.40,pole=(.6,.3,-.6)),
                  rf=k.bfoot(r,-.24,.88+d*.3),lf=k.bfoot(l,-.05,.93-d*.3),face='look_down') for a,d in ((20.,0.),(22.,.05),(20.,0.),(18.,-.05))]
    clip('float_glide',8,110,_cycle(drift),loop=True,category='locomotion')
    drop=[k.air(lean=a,head=(6.,0.),rh=k.hand(r,.12,-.42+d,.78,pole=(.5,.5,-.6)),lh=k.hand(l,.20,-.38-d,.75,pole=(.5,.5,-.6)),
                rf=k.bfoot(r,.16,.86),lf=k.bfoot(l,-.16,.76),face='surprised',vis='o') for a,d in ((-3.,0.),(-5.,.06),(-3.,0.),(-1.,-.06))]
    clip('fall',6,95,_cycle(drop),loop=True,category='locomotion')
    # He sits down where he stood and is asleep: the dream goes on.
    struck=clips['hit'].keys[1][1]
    sag=k.crouch(.20,lean=-10.,head=(8.,0.),face='pained')
    sat=k.sitting(root=(-.10,-.335,0.),lean=-6.,head=(6.,0.),rh=k.hand(r,-.12,.70,.26),lh=k.hand(l,-.08,.70,.30),
                  rf=k.foot(r,.52,.02,.06,toe=40.),lf=k.foot(l,.44,.02,.06,toe=40.),face='look_down',ground=True)
    asleep=replace(sat,lean=2.,head=(20.,4.))
    clip('death',10,95,[(0.,struck),(.24,sag),(.46,sat),(.74,asleep),(1.,asleep)],category='reaction')
    clips['tilt_down']=replace(clips['attack_down'],name='tilt_down',frames=10,ms=44)
    for name,side in POINT.items():
        clips[name]=replace(clips[name],keys=[(t,held(p,**{side:'point'})) for t,p in clips[name].keys])
    for name in OPEN:
        clips[name]=replace(clips[name],keys=[(t,held(p,right='open',left='open')) for t,p in clips[name].keys])
    for name in OBLIQUE:
        clips[name]=replace(clips[name],view='front_3q')
    # Fixed facings: the scarf and the mathematics are drawn for them.
    return {name:replace(c,turn=()) for name,c in clips.items()}


def write(out_dir,*,views=VIEWS,clips=REVIEW_CLIPS):
    spec=character_spec(); library=motion_library(build(spec))
    def shown_in(view):
        # A sheet draws a row from one view, so only that rig needs its clip.
        return tuple(c for c in clips if c=='idle' or library[c].view==view or view in {v for v,_m in library[c].facing_cycle})
    def callback(fig,view,doc,names):
        result=limb_projection.compile_clips(fig,view,doc,names,mode='readable',library=library,
                                             authored_clips=REVIEW_CLIPS)
        return show(tails(result,doc,view,upright=tuple((hanger(j),b) for j,b in BONES.items())))
    with extras.using(head=head_parts,dress=tailor,post_head=(pointing_hand_parts,scarf_art,maths_art)):
        files=rig.write_character(spec,Path(out_dir),clips=callback,library=library,
                                  clips_by_view={v.key:shown_in(v.key) for v in views},
                                  frame_bottom_padding=28)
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
