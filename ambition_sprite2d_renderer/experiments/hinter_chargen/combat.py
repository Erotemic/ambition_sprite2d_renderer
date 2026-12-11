"""Fixed-facing, unarmed combat for Hinter's fitted armor.

The legacy armored sheet only supplied block. These new attacks use the
native body/foot IK; they do not borrow stage-turn tracks or imply hitboxes.
"""
from dataclasses import replace

from ...chargen.ability_parts import visible
from ...chargen.motion import Clip, strike_keys


COMBAT_CLIPS = ('shield_hold', 'shield_hit', 'jab', 'jab_2', 'attack_side',
                'attack_up', 'attack_down', 'smash_forward', 'smash_up',
                'smash_down', 'smash_charge_forward', 'smash_charge_up',
                'smash_charge_down', 'hurt')


def build_combat(k, stood):
    r, l = 'right', 'left'

    def fist(side, fwd, down, out=.24, *, pole=(.66,.50,-.56), wrist=0.):
        return k.hand(side, fwd, down, out, pole=pole, wrist=wrist)

    def planted(*, weight=.50, drop=.065, lean=5., side=0., head=(-4.,0.),
                rh=None, lh=None, face='determined', vis='rest'):
        return k.braced(front=.21, rear=-.21, spread=.09, weight=weight,
            drop=drop, lean=lean, side=side, head=head, face=face, vis=vis,
            rh=rh or fist(r,.46,.26), lh=lh or fist(l,.39,.32),
            relaxed_right=0., relaxed_left=0., geometric_arm_depth=1.)

    guard=planted()
    # A broad forearm guard below the eyes, with an unobstructed silhouette.
    brace=planted(weight=.42,drop=.10,lean=-2.,head=(2.,0.),
                  rh=fist(r,.54,.12,.26),lh=fist(l,.45,.19,.27))
    recoil=planted(weight=.27,drop=.12,lean=-9.,head=(8.,0.),
                   rh=fist(r,.41,.16,.29),lh=fist(l,.38,.22,.28),face='pained')
    spark=visible(brace,block_spark_big=1)
    small=visible(recoil,block_spark_small=1)
    clips={
        'block': Clip('block',10,82,False,[(0.,stood),(.20,brace),(.29,brace),
            (.36,spark),(.52,small),(.66,brace),(.85,brace),(1.,stood)],'front_3q','defense'),
        'shield_hold': Clip('shield_hold',8,85,True,[(0.,brace),(.5,replace(brace,
            head=(1.,0.))),(1.,brace)],'front_3q','defense'),
        'shield_hit': Clip('shield_hit',8,55,False,[(0.,brace),(.18,spark),(.42,small),
            (.63,recoil),(1.,brace)],'front_3q','defense'),
    }

    def strike(name, wind, contact, follow, *, frames=12, ms=48, phases=(.28,.45,.63),
               category='attack'):
        # Common first/last stance allows isolated clips to return to idle;
        # charge/release instead starts at the charged pose (below).
        keys=strike_keys(stood,wind,contact,follow,phases=phases,recoil=(.82,guard))
        clips[name]=Clip(name,frames,ms,False,keys,'front_3q',category)

    # The off-hand stays below the cheek and outside the torso throughout.
    jab_wind=planted(weight=.38,lean=0.,rh=fist(r,.11,.27,.28),lh=fist(l,.43,.29))
    jab_hit=planted(weight=.70,lean=13.,head=(-8.,0.),rh=fist(r,.91,.14,.14),face='angry')
    jab_follow=planted(weight=.61,lean=7.,rh=fist(r,.64,.18,.18))
    strike('jab',jab_wind,jab_hit,jab_follow,frames=10,ms=36,phases=(.23,.39,.58))
    cross_wind=planted(weight=.36,lean=0.,side=-4.,lh=fist(l,.08,.31,.31))
    cross_hit=planted(weight=.72,lean=14.,side=4.,head=(-7.,0.),lh=fist(l,.91,.15,.15),face='angry')
    cross_follow=planted(weight=.60,lean=8.,lh=fist(l,.63,.23,.20))
    strike('jab_2',cross_wind,cross_hit,cross_follow,frames=10,ms=40,phases=(.24,.43,.62))

    wind=planted(weight=.26,drop=.085,lean=-8.,side=-5.,rh=fist(r,-.32,.32,.41),
                 lh=fist(l,.48,.32),face='angry')
    hit=planted(weight=.75,drop=.08,lean=20.,side=4.,head=(-10.,0.),
                rh=fist(r,.93,.21,.16),lh=fist(l,.29,.35),face='angry',vis='a')
    follow=planted(weight=.71,drop=.08,lean=13.,rh=fist(r,.69,.32,.12),lh=fist(l,.25,.40))
    strike('attack_side',wind,hit,follow)
    up_wind=planted(weight=.36,drop=.14,lean=14.,rh=fist(r,.10,.74,.24),lh=fist(l,.42,.41))
    up_hit=planted(weight=.58,drop=.045,lean=-10.,head=(-15.,0.),
                   rh=fist(r,.35,-.84,.29,pole=(.72,.22,-.6)),lh=fist(l,.32,.30),face='angry')
    up_follow=planted(weight=.55,drop=.06,lean=-7.,head=(-10.,0.),rh=fist(r,.25,-.61,.31))
    strike('attack_up',up_wind,up_hit,up_follow)
    down_wind=planted(weight=.39,drop=.08,lean=-5.,rh=fist(r,.13,-.71,.35,pole=(.72,.22,-.6)),
                      lh=fist(l,.36,.32))
    down_hit=planted(weight=.66,drop=.19,lean=27.,head=(-8.,0.),
                     rh=fist(r,.65,.61,.19),lh=fist(l,.26,.54,.29),face='angry')
    down_follow=planted(weight=.59,drop=.15,lean=19.,rh=fist(r,.53,.65,.23))
    strike('attack_down',down_wind,down_hit,down_follow)

    # Heavy strikes are two-handed armored blows, with explicit matching
    # charge holds; no charge is silently turned into a different direction.
    forward_load=planted(weight=.24,drop=.13,lean=-10.,rh=fist(r,.09,.48,.34),lh=fist(l,.07,.50,.34))
    forward_hit=planted(weight=.74,drop=.12,lean=19.,head=(-9.,0.),
                        rh=fist(r,.91,.24,.19),lh=fist(l,.85,.30,.22),face='angry',vis='a')
    forward_follow=planted(weight=.65,drop=.11,lean=14.,rh=fist(r,.68,.39,.22),lh=fist(l,.64,.44,.24))
    upper_load=planted(weight=.37,drop=.19,lean=16.,rh=fist(r,.15,.72,.30),lh=fist(l,.14,.74,.30))
    upper_hit=planted(weight=.57,drop=.035,lean=-10.,head=(-16.,0.),
                      rh=fist(r,.36,-.83,.32,pole=(.7,.2,-.6)),lh=fist(l,.32,-.77,.33,pole=(.7,.2,-.6)),face='angry',vis='a')
    upper_follow=planted(weight=.54,drop=.06,lean=-7.,head=(-10.,0.),rh=fist(r,.23,-.63,.32),lh=fist(l,.26,-.58,.32))
    lower_load=planted(weight=.40,drop=.08,lean=-7.,rh=fist(r,.14,-.78,.36,pole=(.7,.2,-.6)),
                       lh=fist(l,.12,-.75,.36,pole=(.7,.2,-.6)))
    lower_hit=planted(weight=.67,drop=.21,lean=29.,head=(-9.,0.),rh=fist(r,.64,.65,.25),
                      lh=fist(l,.61,.66,.25),face='angry',vis='a')
    lower_follow=planted(weight=.57,drop=.18,lean=22.,rh=fist(r,.50,.69,.28),lh=fist(l,.47,.70,.28))
    for direction,load,contact,settle in (
            ('forward',forward_load,forward_hit,forward_follow),
            ('up',upper_load,upper_hit,upper_follow),
            ('down',lower_load,lower_hit,lower_follow)):
        name='smash_'+direction
        clips[name]=Clip(name,14,55,False,[(0.,load),(.16,load),(.35,contact),
            (.57,settle),(.81,guard),(1.,stood)],'front_3q','smash')
        name='smash_charge_'+direction
        # Hold the original pose exactly. No foot or shoulder discontinuity
        # between the charged hold and the release's first pose.
        clips[name]=Clip(name,8,80,True,[(0.,load),(.5,replace(load,face={**load.face,
            'face_blink_vis':1.})),(1.,load)],'front_3q','smash')
    # A heavy suit recoils without an acrobatic fall.
    stagger=planted(weight=.24,drop=.11,lean=-16.,head=(13.,0.),
                    rh=fist(r,.26,.38,.45),lh=fist(l,.24,.42,.43),face='pained')
    clips['hurt']=Clip('hurt',10,52,False,[(0.,stood),(.20,stagger),(.55,recoil),
        (.82,guard),(1.,stood)],'front_3q','reaction')
    return clips
