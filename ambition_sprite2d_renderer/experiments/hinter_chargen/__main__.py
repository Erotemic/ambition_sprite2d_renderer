"""Generate Jeff Hinter's native multiview SVG and articulated rigs."""
from __future__ import annotations
import argparse
from dataclasses import replace
from pathlib import Path
from ...chargen import extras, limb_projection, rig, surface_armor
from ...chargen.body import build
from ...chargen.geometry import VIEWS
from ...chargen.garment import fitted_top
from ...chargen.motion import Clip, Kit, build_library, _cycle
from ...chargen.ability_parts import ability_part, visible, pointing_hand_parts, glyph
from ...targets.characters import jeff_hinter as old
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check
from .cartoon_head import head_parts, armor_head_parts
from .combat import COMBAT_CLIPS, build_combat

REVIEW_CLIPS = ('idle', 'walk', 'talk', 'think', 'interact', 'run', 'crouch', 'jump')

SPECIAL_CLIPS = ('hint','visualize_2d','shout_14','shout_3','taunt',
                 'manifold_shrinkwrap','block','transform','detransform')
LOCK = .56  # legacy transformation lock phase
TRANSITIONS = {'transform': surface_armor.ArmorSwitch(LOCK, False)}
TRANSITIONS['detransform'] = TRANSITIONS['transform'].reversed()
RELEASE = TRANSITIONS['detransform'].phase
_IDLE_ANCHORS = ('plain_idle_anchor','armored_idle_anchor')
LEGACY_SHARED=('hit','death','attack_side','fight_idle','fight_walk','front','front_talk')
REVIEW_CLIPS += SPECIAL_CLIPS + LEGACY_SHARED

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


def motion_library(fig, *, armored=False):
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
    # Legacy choreography: arms spread while the surface fits, then a
    # resolute stance as the whole suit locks into its hard form.
    held=k.pose(rh=k.hand(r,.12,.60,.69,pole=(.35,.3,-.89)),
                lh=k.hand(l,.12,.60,.69,pole=(.35,.3,-.89)),
                head=(-6.,0.),face='determined',blink=1.,open_right=1.,open_left=1.,
                relaxed_right=0.,relaxed_left=0.,geometric_arm_depth=1.,
                rf=k.foot(r,0.,0.,.055),lf=k.foot(l,0.,0.,.055))
    stood=k.pose(rh=k.hand(r,.04,.91,.19),lh=k.hand(l,.04,.91,.19),
                 head=(-3.,0.),face='happy',vis='m',relaxed_right=0.,relaxed_left=0.,
                 geometric_arm_depth=1.,rf=k.foot(r,0.,0.,.055),lf=k.foot(l,0.,0.,.055))
    stages=[visible(held,**{f'manifold_{i}':1}) for i in range(len(surface_armor.CLEARANCES))]
    flash=visible(held,armor_flash=1,manifold_lock=1)
    clips['transform']=Clip('transform',24,62,False,[(0.,rest),(.09,held),
        (.14,stages[0]),(.23,stages[1]),(.32,stages[2]),(.41,stages[3]),(.50,stages[4]),
        (.55,stages[4]),(.57,flash),(.64,flash),(.74,held),(.88,stood),(1.,stood)],'front_3q','social')
    forward=clips['transform']
    clips['detransform']=replace(forward,name='detransform',
        keys=[(round(1.-t,12),p) for t,p in reversed(forward.keys)])
    clips['manifold_shrinkwrap']=Clip('manifold_shrinkwrap',20,66,False,[(0.,rest),(.09,held),
        (.14,stages[0]),(.23,stages[1]),(.32,stages[2]),(.41,stages[3]),(.50,stages[4]),
        (.82,stages[4]),(.92,held),(1.,rest)],'front_3q','social')
    # Both forms need the other's exact idle reference, even if the public
    # clip selection does not include that form or the idle clip itself.
    armor_idle=[(0.,stood),(.4,stood),(.50,replace(stood,face={**stood.face,'face_blink_vis':1.})),(.58,stood),(1.,stood)]
    clips['plain_idle_anchor']=replace(clips['idle'],name='plain_idle_anchor')
    clips['armored_idle_anchor']=replace(clips['idle'],name='armored_idle_anchor',keys=armor_idle)
    if armored:
        for name in ('idle','idle_side','idle_back'):
            clips[name]=replace(clips[name],keys=armor_idle)
    clips['attack_side']=replace(clips['attack_side'],turn=())
    for name,source in (('front','idle'),('front_talk','talk')):
        clips[name]=replace(clips[source],name=name,view='front')
    if armored:
        clips.update(build_combat(k,stood))
    else:
        clips['block']=replace(clips['manifold_shrinkwrap'],name='block')
    return clips


def ability_art(ctx,zmap):
    parts=[ability_part(ctx,name,lambda k,s=s,c=c,d=d:glyph(k,s,12.,c,d,old.R.STROKES),offset=(22.,-35.),size=1.22)
           for name,s,c,d in (('hint_mark','!',old.HOT,old.HOT_DARK),('fourteen','14',old.HOT,old.HOT_DARK),
                              ('three','3',old.NET,old.NET_DARK),('two','2',old.VIOLET,(96,70,170,255)))]
    for i,count in enumerate((2,5,8,len(old.POINTS))):
        parts.append(ability_part(ctx,f'scatter_{i}',lambda k,count=count,i=i:old._scatter(count,i==3,K=k),
                                  offset=(32.,-18.),size=1.1))
    def flash(k):
        def paint(d):
            k.poly(d,[(0.,-15.),(2.5,-3.),(13.,0.),(2.5,3.),(0.,15.),(-2.5,3.),(-13.,0.),(-2.5,-3.)],old.NET,old.NET_DARK,1.)
            k.oval(d,(0.,0.),3.5,3.5,(240,255,255,255))
        return k.piece(('armor_lock',),paint)
    # Anchor the flash to the actual pectoral height, not the neck.
    f=ctx.fig; alpha=-ctx.view.yaw
    shell=fitted_top(ctx)[1]
    px,py=ctx.p(shell.point(alpha,f.y_chest+.015*f.T,.4)); wx,wy=ctx.p(f.joints['waist'])
    size=f.hh/25.4
    parts.append(ability_part(ctx,'armor_flash',flash,anchor='torso',offset=((px-wx)/size,(py-wy)/size),size=.78,z=90.))
    # Plate impact, anchored to the physical right gauntlet; used only by
    # the armored block and shield-hit clips, not by plain shrinkwrap.
    for name,radius in (('block_spark_big',6.),('block_spark_small',3.5)):
        def spark(k,radius=radius):
            def paint(d):
                k.poly(d,[(0.,-radius),(radius*.26,-radius*.26),(radius,0.),
                    (radius*.26,radius*.26),(0.,radius),(-radius*.26,radius*.26),
                    (-radius,0.),(-radius*.26,-radius*.26)],old.NET,old.NET_DARK,.65)
                k.oval(d,(0.,0.),radius*.27,radius*.27,(240,255,255,255))
            return k.piece(('block_impact',radius),paint)
        parts.append(ability_part(ctx,name,spark,anchor='near_grip',size=1.,z=88.))
    return parts


def write(out_dir, *, views=VIEWS, clips=None, armored=False):
    if clips is None:
        clips=tuple(dict.fromkeys(REVIEW_CLIPS+(COMBAT_CLIPS if armored else ())))
    clips=tuple(clips)
    if not armored and set(clips).intersection(set(COMBAT_CLIPS)-{'attack_side'}):
        raise ValueError('armored combat clips require armored=True')
    spec = character_spec()
    if armored:spec=replace(spec,name='Jeff Hinter Armored Chargen')
    library = motion_library(build(spec),armored=armored)
    seams=[('transform',0.,'plain_idle_anchor',0.),('transform',1.,'armored_idle_anchor',0.),
           ('detransform',0.,'armored_idle_anchor',0.),('detransform',1.,'plain_idle_anchor',0.)]
    if armored:
        seams.extend((name,1.,'idle',0.) for name in (*COMBAT_CLIPS,'block')
                     if name not in ('shield_hold','shield_hit') and not name.startswith('smash_charge_'))
        seams.extend(('smash_'+d,0.,'smash_charge_'+d,0.) for d in ('forward','up','down'))
        seams.extend(('shield_hit',t,'shield_hold',0.) for t in (0.,1.))
    def callback(fig,view,doc,names):
        compiled=limb_projection.compile_clips(fig,view,doc,names,mode='readable',library=library,
            authored_clips=SPECIAL_CLIPS+COMBAT_CLIPS+_IDLE_ANCHORS+LEGACY_SHARED,seams=seams)
        return surface_armor.bind_armor_switches(doc,compiled,transitions=TRANSITIONS,armored=armored)
    with extras.using(head=head_parts,post_head=(ability_art,pointing_hand_parts,surface_armor.armor_parts,surface_armor.manifold_parts,armor_head_parts)):
        files = rig.write_character(spec, Path(out_dir), clips=callback, library=library,
                                    clips_by_view={v.key:tuple(clips) for v in views})
    surface_armor.sync_editor_defaults(files.svg_path,files.rigs)
    limb_projection.prepare_art(files.svg_path, files.rigs, mode='readable')
    return files


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('output',type=Path)
    p.add_argument('--views',nargs='+',choices=[v.key for v in VIEWS],default=[v.key for v in VIEWS])
    p.add_argument('--clips',nargs='+',choices=tuple(dict.fromkeys(REVIEW_CLIPS+COMBAT_CLIPS)))
    p.add_argument('--armored',action='store_true',help='generate the steady armored form on the same rig')
    args=p.parse_args(argv)
    if not args.armored and args.clips and set(args.clips).intersection(set(COMBAT_CLIPS)-{'attack_side'}):
        p.error('armored combat clips require --armored')
    files=write(args.output,views=[v for v in VIEWS if v.key in args.views],clips=args.clips,armored=args.armored)
    for path in (files.spec_path,files.svg_path,*files.rigs.values()):print(path)
    return 0


if __name__=='__main__':raise SystemExit(main())
