"""Hylbert's character-specific props and mathematical attacks on the native rig."""
from dataclasses import replace

from ...chargen.ability_parts import ability_part, grip_part, ground_part, glyph, visible, vector_burst
from ...chargen.ground_contact import reach_world
from ...chargen.motion import Clip, pose_at
from ...chargen.combat_turn import FULL_FACING_CYCLE
from ...targets.characters import davy_hylbert as old

PROP_CLIPS=('celebrate','hat_replace','taunt','prime_stride','jab','punch',
            'attack_up','attack_down','air_up','air_neutral','full_turn')
# Explicitly selected shared, empty-hand motions.
SHARED_CLIPS=('crouch_walk','fall','land_hard','land_recovery','dash_startup','dash',
              'epsilon_dash','slide','roll','wall_grab','wall_jump','ledge_grab',
              'ledge_climb','ledge_getup','ledge_roll','climb','swim','float_glide',
              'block','hit','death','attack_side','fight_idle','fight_walk','air_forward','air_back','air_down','front','front_talk')


PROP_ANCHORS=('hat_hold_anchor',)
PROP_SEAMS=(('celebrate',0.,'idle',0.),('celebrate',1.,'hat_hold_anchor',0.),
            ('hat_replace',0.,'hat_hold_anchor',0.),('hat_replace',1.,'idle',0.))


def bell_position(f):
    return (-.19*f.H,-.43*f.H,.24*f.H)


def prop_clips(k,clips,rest):
    r,l='right','left';f=k.fig
    def hand_pose(hand,*,lean=-2.,head=(0.,0.),face='happy',open_=0.):
        return replace(rest,lean=lean,head=head,hands={**rest.hands,r:hand},
            face=k.pose(face=face).face,
            extra={**rest.extra,'relaxed_right':0.,'open_right':open_})
    # The hand approaches the brim before the worn and held art swap. A
    # return clip allows a scene to restore the same costume without a pop.
    brim=hand_pose(k.hand(r,.08,-.72,.13,pole=(.88,.12,-.46)),head=(1.,0.))
    held=visible(brim,hat_held=1)
    bow=visible(hand_pose(k.hand(r,.64,.32,.24,pole=(.52,.52,-.67)),
                         lean=12.,head=(8.,0.)),hat_held=1,hat_infinity=1)
    salute=[(0.,rest),(.23,brim),(.33,brim),(.35,held),(.69,bow),(.87,bow),(1.,bow)]
    clips['celebrate']=Clip('celebrate',20,42,False,salute,'front_3q','social')
    clips['hat_replace']=replace(clips['celebrate'],name='hat_replace',
        keys=[(round(1.-t,12),p) for t,p in reversed(salute)])
    clips['hat_hold_anchor']=Clip('hat_hold_anchor',2,100,False,[(0.,bow),(1.,bow)],'front_3q','social')
    # A fixed bell and stand, with a world-space wrist target over its button.
    x,y,z=bell_position(f); unit=f.hh/25.4
    ready=hand_pose(k.hand(r,.57,.56,.28,pole=(.6,.5,-.6)),lean=8.,head=(6.,0.),open_=1.)
    def press(lift,ring=False):
        p=reach_world(ready,r,(x,y-(8.+lift)*unit,z-2.*unit))
        return visible(p,bell=1,bell_ring=ring)
    high=press(6.); low=press(0.,True); low_quiet=press(0.)
    clips['taunt']=Clip('taunt',20,38,False,[(0.,rest),(.13,visible(ready,bell=1)),
        (.28,high),(.42,low),(.48,low_quiet),(.60,high),(.72,low),(.80,low_quiet),
        (.90,visible(ready,bell=1)),(1.,rest)],'front_3q','social')
    # Retain the existing shared unarmed mechanics and overlay mathematical
    # effects only during the authored attack phases. Every visible door is
    # planted at its own stage position, not attached to the moving head.
    c=clips['attack_side']
    times=sorted(set([t for t,_ in c.keys]+[.34,.57,.76,.94]))
    clips['prime_stride']=replace(c,name='prime_stride',frames=16,ms=32,turn=(),
        keys=[(t,visible(pose_at(c,t,k.rest),stride_doors_1=.27<=t<.50,
              stride_doors_2=.50<=t<.68,stride_doors_3=.68<=t<.90)) for t in times])
    clips['attack_side']=replace(c,turn=())
    for name,source,frames,ms,ch in (
            ('jab','jab',10,28,'number_one'),('punch','punch',14,34,'plus_one'),
            ('attack_up','attack_up',16,32,'attack_infinity'),('air_up','air_up',14,30,'attack_infinity'),
            ('attack_down','attack_down',16,32,'door_down'),('air_neutral','air_neutral',16,30,'orbit_numbers')):
        c=clips[source]
        times=sorted(set([t for t,_ in c.keys]+[.40,.55,.70,.90]))
        clips[name]=replace(c,name=name,frames=frames,ms=ms,turn=(),
            keys=[(t,visible(pose_at(c,t,k.rest),**{ch:.32<=t<.82})) for t in times])
    # A real eight-direction publication, with a stationary pelvis and a
    # symmetrical pivot stance so reflected views preserve the pose.
    # It uses the character's own pose at every phase, not idle snapshots.
    pivot=k.pose(lean=-2.,head=(-3.,0.),
        rh=k.hand(r,.07,.15,.83,pole=(.88,.20,-.42)),
        lh=k.hand(l,.07,.15,.83,pole=(.88,.20,-.42)),
        rf=k.foot(r,0.,0.,-.025),lf=k.foot(l,0.,0.,-.025),
        face='happy',vis='a',open_right=1.,open_left=1.,geometric_arm_depth=1.)
    extended=replace(pivot,head=(-5.,0.),lean=-4.)
    clips['full_turn']=Clip('full_turn',25,32,False,[(0.,rest),(.12,pivot),
        (.36,extended),(.66,pivot),(.88,pivot),(1.,rest)],'side','social',
        facing_cycle=FULL_FACING_CYCLE)
    # The remaining locomotion and reactions use the shared native motion library.
    clips['epsilon_dash']=replace(clips['dash'],name='epsilon_dash',frames=8,ms=54)
    for name,source in (('front','idle'),('front_talk','talk')):
        clips[name]=replace(clips[source],name=name,view='front')
    return clips


def prop_art(ctx,zmap):
    f=ctx.fig; x,y,z=bell_position(f); unit=f.hh/25.4
    # Hat in hand uses the original brim/crown drawing, held by its brim.
    parts=[grip_part(ctx,zmap,'hat_held',lambda k:old._hat_in_hand(K=k),
                      angle=0.,offset=(0.,-1.5),behind=True)]
    def sym(chars):
        return lambda k:glyph(k,chars,10.,old.BRASS,old.CHAIN_DARK,old.R.STROKES)
    parts.append(ability_part(ctx,'hat_infinity',sym(('infinity',)),offset=(4.,-36.)))
    def bell(k):
        # A small stage-positioned service stand supports the original desk bell.
        height=(-y+f.sole_y)/unit
        def paint(d):
            k.rrect(d,-2.6,2.5,2.6,height-1.,.8,old.DOOR_DARK,old.OUTLINE,.65)
            k.rrect(d,-9.,height-2.,9.,height,1.,old.DOOR_DARK,old.OUTLINE,.65)
            k.rrect(d,-10.,0.,10.,3.,.8,old.DOOR,old.OUTLINE,.65)
        return k.piece(('bell_stand',),paint)+old._bell(K=k)
    parts.extend([ground_part(ctx,'bell',bell,at=(x,y,z),z=35.),
        ground_part(ctx,'bell_ring',lambda k:vector_burst(k,7.,old.BRASS,old.CHAIN_DARK,6),
                    at=(x,y-8.*unit,z),z=85.)])
    # Floor doors in a receding row; every stage advances one room number.
    for i in (1,2,3):
        def row(k,i=i):
            out=[]
            origin=(0.,f.sole_y,0.)
            a=ctx.p(origin)
            for j in range(3):
                b=ctx.p(((-.30-.10*j)*f.H,f.sole_y,(.46+.17*j+.035*(i-1))*f.H))
                dx,dy=(b[0]-a[0])/unit,(b[1]-a[1])/unit
                out.append(f'<g transform="translate({dx:.6f} {dy:.6f})">'+old._door(str(i+j),False,K=k)+'</g>')
            return ''.join(out)
        parts.append(ground_part(ctx,f'stride_doors_{i}',row,at=(0.,f.sole_y,0.),z=72.))
    parts.extend([grip_part(ctx,zmap,'number_one',sym(('1',)),offset=(14.,0.),behind=False),
        grip_part(ctx,zmap,'plus_one',sym(('+','1')),offset=(15.,0.),behind=False),
        ability_part(ctx,'attack_infinity',sym(('infinity',)),anchor='head',offset=(18.,-38.)),
        ground_part(ctx,'door_down',lambda k:old._door('1',True,K=k),at=(-.15*f.H,f.sole_y,.40*f.H),z=72.)])
    def orbit(k):
        out=[]
        for i,(x,y) in enumerate(((-25.,-7.),(0.,-37.),(25.,-7.)),1):
            out.append(f'<g transform="translate({x} {y})">'+sym((str(i),))(k)+'</g>')
        return ''.join(out)
    parts.append(ability_part(ctx,'orbit_numbers',orbit,offset=(0.,-3.)))
    return parts
