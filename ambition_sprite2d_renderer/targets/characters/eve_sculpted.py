"""Eve's production sculpted body and compact, evasive fighting moves.

The hood, mantle, face, and body use the existing Eve authoring study.
The concealment effect is a runtime skin. The combat accents are local rig
parts with opacity keys on the move clock.
"""
from dataclasses import replace
import math
from pathlib import Path

from ...chargen import extras, rig, sheets
from ...chargen.body import build
from ...chargen.face import face_channels
from ...chargen.motion import Kit, Clip, build_library, library_clips, strike_keys, three_quarter_grounded
from ...experiments.mallory_mesh import eve_chargen as art
from . import _eve_prism_fx as prism
from . import _eve_combat_cloth as cloth

TARGET_NAME = 'eve_sculpted'
DISPLAY_NAME = 'Eve'
# First and last active frames, total frames at 60 Hz. See movesets/eve.ron.
CLOCKS = {
    'jab':(3,5,16), 'attack_side':(5,9,24), 'attack_up':(5,9,23),
    'attack_down':(5,9,25), 'dash_attack':(7,13,33),
    'smash_forward':(12,17,44), 'smash_up':(11,16,40), 'smash_down':(10,16,43),
    'air_neutral':(5,12,30), 'air_forward':(7,12,32), 'air_back':(6,11,31),
    'air_up':(5,10,29), 'air_down':(10,16,39),
    'special_neutral':(9,14,36), 'special_side':(8,14,37),
    'special_up':(9,15,48), 'special_down':(12,12,30),
    'grab':(6,8,32), 'grab_dash':(9,11,38), 'pummel':(5,6,17),
    'throw_forward':(14,15,32), 'throw_back':(16,17,36),
    'throw_up':(14,15,34), 'throw_down':(16,17,37),
}
EXTRA_ROWS = ('fight_idle','fight_walk','double_jump','skid','crouch','crawl','run','jump','fall','land',
    'dash','shield_hold','spot_dodge','roll_forward','roll_back','air_dodge',
    'ledge_grab','ledge_hang','ledge_getup','ledge_roll','ledge_attack',
    'grab_hold','grab_release','grabbed','grabbed_pummel','grab_escape',
    'smash_charge','smash_charge_forward','smash_charge_up','smash_charge_down',
    'tech','tech_roll','taunt','entrance','victory','think','talk_happy','talk_angry',
    'item_hold','item_pickup','item_throw','item_swing','item_swing_up','item_swing_down','item_swing_back')


def character_spec():
    s=art.character_spec('up')
    # Keep the published Eve's existing standing height and her sculpted ratios.
    return replace(s,name=DISPLAY_NAME,body=replace(s.body,height_cm=168),
                   face=replace(s.face,expression_profile='eve_combat'),
                   outfit=replace(s.outfit,bottom='skirt',bottom_flare=.39))


# Publication choice, not a change to the stage/world coordinate system.
# Keep fast travel, ledge/capture contact and full-body falls in profile.
# Most self-contained attacks, charges and combat guards favor the face.
QUARTER_ROWS = frozenset((
    # The dash attack stays in profile, as the dash does (Jon, 2026-12-14).
    'jab','attack_side','attack_up',
    'smash_forward','smash_up','smash_down','air_neutral','air_forward',
    'air_back','air_up','air_down','special_neutral','special_side',
    'special_up','special_down','smash_charge','smash_charge_forward',
    'smash_charge_up','smash_charge_down','fight_idle','fight_walk',
    'shield_hold','block','spot_dodge','air_dodge','jump','double_jump','land',
))


def motion_library(spec):
    f=build(spec); k=Kit(f); lib=build_library(f); r,l='right','left'
    def H(s,x,y,z=.16,wrist=0):return k.hand(s,x,y,z,pole=(.45,.66,-.52),wrist=wrist)
    def F(s,x,y,z=.08,toe=0):return k.bfoot(s,x,y,z,toe=toe)
    # A compact low guard. Strongly staggered feet are planted across each
    # ground strike; hips transfer over the supporting leg, not the root of
    # the actor. Neither the attack reach nor the gameplay timing is changed.
    def B(**kw):
        base=dict(front=.25,rear=-.27,spread=.085,weight=.47,drop=.105,
                  lean=12,head=(-8,0),face='determined',
                  rh=H(r,.35,.12,.21,wrist=-12),lh=H(l,.25,-.08,.19,wrist=-15),
                  open_right=1.,open_left=1.)
        return k.braced(**(base|kw))
    def A(**kw):
        base=dict(lean=9,head=(-7,0),face='determined',
                  rh=H(r,.32,.12,.24),lh=H(l,.13,.27,.32),
                  rf=F(r,.31,.61,.10,toe=-8),lf=F(l,-.25,.79,.10,toe=12),
                  open_right=1.,open_left=1.)
        return k.air(**(base|kw))
    ready=B();air=A()
    load=B(weight=.25,drop=.13,lean=-9,head=(5,0),rh=H(r,-.20,.29,.24),lh=H(l,.29,-.05,.24))
    tap=B(weight=.73,drop=.073,lean=19,head=(-12,0),rh=H(r,.88,.15,.10,wrist=-18),lh=H(l,.13,.11,.24))
    palm_follow=B(weight=.83,drop=.091,lean=25,head=(-17,0),rh=H(r,.83,.25,.11,wrist=-9),lh=H(l,-.03,.28,.25))
    elbow=B(weight=.69,drop=.112,lean=24,head=(-16,0),rh=H(r,.40,.08,.40,wrist=24),lh=H(l,.02,.22,.19),open_right=0.)
    elbow_follow=B(weight=.80,drop=.12,lean=32,head=(-21,0),rh=H(r,.23,.17,.52,wrist=21),lh=H(l,-.10,.28,.26),open_right=0.)
    high_load=B(weight=.24,drop=.18,lean=23,head=(-12,0),rh=H(r,.11,.56,.19),lh=H(l,.19,-.08,.17))
    upper=B(weight=.66,drop=.035,lean=-13,head=(-22,0),rh=H(r,.62,-.80,.055,wrist=-12),lh=H(l,.19,.42,.27))
    high_follow=B(weight=.73,drop=.045,lean=-17,head=(-23,0),rh=H(r,.52,-.87,.06,wrist=-12),lh=H(l,-.02,.48,.24))
    # Ground-level sweep: push the free foot through a low arc while the
    # other foot supports the crouch. The toe, not the hand, carries its VFX.
    low_load=B(front=.22,rear=-.24,weight=.13,drop=.20,lean=25,head=(-10,0),
               rf=F(r,.24,.36,.10,toe=12),rh=H(r,.16,.53,.30),lh=H(l,.30,.03,.19))
    low=B(front=.22,rear=-.24,weight=.20,drop=.23,lean=26,head=(-13,0),
          rf=F(r,.86,.36,.06,toe=-7),rh=H(r,.28,.57,.24),lh=H(l,-.21,.25,.29))
    low_follow=B(front=.22,rear=-.24,weight=.21,drop=.22,lean=31,head=(-18,0),
                 rf=F(r,.91,.38,.06,toe=12),rh=H(r,.19,.58,.23),lh=H(l,-.28,.32,.30))
    # Slip Past has an airborne-looking driving knee and trailing rear foot;
    # game translation is still driven by the move's existing impulse.
    rush_load=B(front=.33,rear=-.33,weight=.22,drop=.15,lean=20,head=(-12,0),
                rh=H(r,.08,.33,.18),lh=H(l,.23,-.08,.19))
    rush=B(front=.33,rear=-.33,weight=.70,drop=.10,lean=36,head=(-23,0),
           rear_toe=24,rh=H(r,.85,.19,.12,wrist=-15),lh=H(l,-.31,.41,.20))
    rush_follow=B(front=.33,rear=-.33,weight=.84,drop=.12,lean=40,head=(-28,0),
                  rear_toe=28,rh=H(r,.80,.29,.11),lh=H(l,-.36,.44,.21))
    # Two distinctly separated palms, and visible compression/extension.
    brace=B(front=.28,rear=-.29,weight=.16,drop=.16,lean=-12,head=(8,0),
            rh=H(r,.06,.37,.21),lh=H(l,.15,.15,.25))
    push=B(front=.28,rear=-.29,weight=.77,drop=.065,lean=22,head=(-13,0),
           rh=H(r,.94,.18,.09,wrist=-15),lh=H(l,.80,-.10,.20,wrist=-18))
    push_follow=B(front=.28,rear=-.29,weight=.88,drop=.095,lean=30,head=(-20,0),
                  rh=H(r,.91,.28,.09,wrist=-10),lh=H(l,.78,-.02,.21,wrist=-11))
    check_load=B(weight=.19,drop=.145,lean=-12,head=(5,0),rh=H(r,.12,.32,.21),lh=H(l,.16,.04,.25))
    check=B(weight=.69,drop=.09,lean=16,head=(-11,0),
            rh=H(r,.84,.23,.13,wrist=-15),lh=H(l,.72,-.05,.24,wrist=-16))
    check_follow=B(weight=.21,drop=.14,lean=-18,head=(10,0),
                   rh=H(r,.63,.25,.18),lh=H(l,.48,-.03,.24))
    sweep_load=B(front=.31,rear=-.31,weight=.51,drop=.20,lean=18,head=(-6,0),
                 rh=H(r,.16,.45,.24),lh=H(l,-.12,.48,.24))
    sweep=B(front=.31,rear=-.31,weight=.47,drop=.22,lean=13,head=(-8,0),
            rh=H(r,.82,.73,.14),lh=H(l,-.68,.66,.26))
    sweep_follow=B(front=.31,rear=-.31,weight=.54,drop=.20,lean=5,head=(0,0),
                   rh=H(r,.83,.57,.18),lh=H(l,-.75,.63,.25))
    air_load=A(lean=-13,head=(5,0),rh=H(r,.08,.25,.25),lh=H(l,.13,.10,.27),
               rf=F(r,.44,.41,.09),lf=F(l,-.17,.53,.12))
    spread=A(lean=-7,head=(-3,0),rh=H(r,.83,.29,.24),lh=H(l,-.67,.33,.31),
             rf=F(r,.49,.66,.12,toe=-10),lf=F(l,-.38,.78,.12,toe=20))
    spread_follow=A(lean=11,rh=H(r,.72,.47,.22),lh=H(l,-.70,.46,.28),
                    rf=F(r,.45,.70,.12),lf=F(l,-.37,.88,.10))
    forward=A(lean=29,head=(-20,0),rh=H(r,.91,.13,.13,wrist=-13),lh=H(l,-.05,.28,.27),
              rf=F(r,.31,.55,.08),lf=F(l,-.43,.85,.09,toe=22))
    forward_follow=A(lean=37,head=(-26,0),rh=H(r,.87,.26,.11),lh=H(l,-.20,.39,.24),
                     rf=F(r,.38,.66,.10),lf=F(l,-.49,.86,.10,toe=20))
    backward=A(lean=24,head=(-9,-23),lh=H(l,-.89,.22,.22,wrist=15),rh=H(r,.22,.20,.26),
               rf=F(r,.43,.61,.10),lf=F(l,-.39,.77,.10))
    backward_follow=A(lean=32,head=(-10,-24),lh=H(l,-.91,.34,.19,wrist=18),rh=H(r,.43,.27,.25),
                      rf=F(r,.52,.65,.10),lf=F(l,-.31,.85,.10))
    sky=A(lean=-13,head=(-25,0),rh=H(r,.60,-.83,.055),lh=H(l,.28,-.64,.25),
          rf=F(r,.25,.66,.08),lf=F(l,-.36,.86,.10))
    sky_follow=A(lean=-20,head=(-28,0),rh=H(r,.51,-.88,.06),lh=H(l,.20,-.68,.27),
                 rf=F(r,.09,.85,.08),lf=F(l,-.35,.92,.09))
    stomp=A(lean=13,head=(9,0),rf=F(r,.10,.98,.08,toe=-12),lf=F(l,-.20,.43,.10),
            rh=H(r,.29,.16,.30),lh=H(l,-.14,.31,.35),open_right=0.)
    stomp_follow=A(lean=18,head=(15,0),rf=F(r,.12,.98,.08,toe=-12),lf=F(l,-.37,.69,.10),
                   rh=H(r,.39,.32,.28),lh=H(l,-.19,.37,.33),open_right=0.)
    leap_load=A(lean=22,head=(-12,0),rh=H(r,.14,.44,.18),lh=H(l,.15,.05,.25),
                rf=F(r,.41,.37,.09),lf=F(l,-.16,.56,.10))
    leap=A(lean=-12,head=(-23,0),rh=H(r,.62,-.83,.05,wrist=-12),lh=H(l,-.16,.40,.28),
           rf=F(r,.42,.41,.10,toe=-6),lf=F(l,-.37,.91,.09,toe=24))
    leap_follow=A(lean=-21,head=(-28,0),rh=H(r,.53,-.88,.07),lh=H(l,-.24,.47,.25),
                  rf=F(r,.11,.79,.08),lf=F(l,-.44,.90,.10,toe=20))
    conceal=B(weight=.42,drop=.12,lean=-2,head=(0,0),rh=H(r,.16,.02,.18),
              lh=H(l,.16,.43,.14),face='neutral')
    reveal=B(weight=.55,drop=.072,lean=6,head=(-4,0),rh=H(r,.38,.09,.22),
             lh=H(l,.12,.36,.25),face='neutral')
    sequences={
        'jab':(ready,load,tap,palm_follow,ready), 'attack_side':(ready,load,elbow,elbow_follow,ready),
        'attack_up':(ready,high_load,upper,high_follow,ready), 'attack_down':(ready,low_load,low,low_follow,ready),
        'dash_attack':(ready,rush_load,rush,rush_follow,ready), 'smash_forward':(ready,brace,push,push_follow,ready),
        'smash_up':(ready,high_load,upper,high_follow,ready), 'smash_down':(ready,sweep_load,sweep,sweep_follow,ready),
        'air_neutral':(air,air_load,spread,spread_follow,air), 'air_forward':(air,air_load,forward,forward_follow,air),
        'air_back':(air,air_load,backward,backward_follow,air), 'air_up':(air,air_load,sky,sky_follow,air),
        'air_down':(air,air_load,stomp,stomp_follow,air), 'special_neutral':(ready,check_load,check,check_follow,ready),
        'special_side':(ready,rush_load,rush,rush_follow,ready), 'special_up':(air,leap_load,leap,leap_follow,air),
    }
    def act(p, expression):
        return replace(p,face=face_channels(expression))
    rising={'attack_up','smash_up','air_up','special_up'}
    low_strikes={'attack_down','smash_down','air_down'}
    forceful={'smash_forward','smash_up','smash_down','special_neutral',
              'dash_attack','special_side','air_down'}
    for name,(start,wind,hit,follow,end) in sequences.items():
        # Expression changes ride the existing physical key times. Focus,
        # anticipation, brief effort, and release are not separate moves.
        if name in rising:
            wind=act(wind,'look_up')
            hit=act(hit,'angry' if name=='smash_up' else 'look_up')
            follow=act(follow,'look_up')
        elif name in low_strikes:
            wind=act(wind,'look_down')
            hit=act(hit,'angry' if name in forceful else 'determined')
            follow=act(follow,'look_down')
        elif name in forceful:
            hit=act(hit,'angry')
            follow=act(follow,'determined')
        a,b,n=CLOCKS[name];frames=(n+1)//2
        wind_t=max(.8,a*.53);hit_t=max(wind_t+.4,a-.8)
        recoil_t=b+.40*(n-b)
        lib[name]=Clip(name,frames,round(n*1000/(60*frames)),False,
            strike_keys(start,wind,hit,follow,phases=(wind_t/n,hit_t/n,b/n),
                recoil=(recoil_t/n,wind if name in ('jab','attack_side','attack_up','attack_down') else end),end=end),
            view='side',category='combat')
    a,b,n=CLOCKS['special_down'];frames=(n+1)//2
    lib['special_down']=Clip('special_down',frames,round(n*1000/(60*frames)),False,
        [(0.,ready),(5/n,act(conceal,'look_down')),(a/n,conceal),((a+5)/n,act(reveal,'smug')),(1.,ready)],view='side',category='combat')
    for direction,p in [('forward',brace),('up',high_load),('down',sweep_load)]:
        name='smash_charge_'+direction
        p=act(p,{'forward':'determined','up':'look_up','down':'look_down'}[direction])
        lib[name]=Clip(name,8,70,True,[(0.,p),(1.,p)],view='side',category='smash')
    lib['smash_charge']=replace(lib['smash_charge_forward'],name='smash_charge')
    lib['grab_dash']=replace(lib['grab'],name='grab_dash')
    for name in ('grab','grab_dash','pummel','throw_forward','throw_back','throw_up','throw_down'):
        a,b,n=CLOCKS[name];c=lib[name];ps=[p for _,p in c.keys]
        if name.startswith('throw_'):
            keys=[(0.,ps[0]),((a-1)/n,ps[1]),(a/n,ps[-2]),(b/n,ps[-2]),(1.,ps[-1])]
        elif name in ('grab','grab_dash'):
            keys=[(0.,ps[0]),((a-1)/n,ps[0]),(a/n,ps[1]),(b/n,ps[1]),(1.,ps[-1])]
        else:
            keys=[(0.,ps[0]),(a/n,ps[1]),(b/n,ps[1]),(1.,ps[-1])]
        frames=(n+1)//2
        lib[name]=replace(c,frames=frames,ms=round(n*1000/(60*frames)),keys=keys,view='side')
    # Existing fighter vocabulary, with Eve's own guard, land and evade.
    def revise(name,keys):
        if name in lib:lib[name]=replace(lib[name],keys=keys)
    revise('fight_idle',[(i/4,B(weight=.47+.03*math.sin(i*math.pi/2),
        drop=.103+.006*math.cos(i*math.pi/2))) for i in range(4)]+[(1.,ready)])
    revise('fight_walk',[(i/8,B(front=.24+.07*math.cos(i*math.tau/8),
        rear=-.26+.07*math.cos(i*math.tau/8),front_lift=.08*max(0.,math.sin(i*math.tau/8)),
        rear_lift=.08*max(0.,-math.sin(i*math.tau/8)),weight=.50)) for i in range(8)])
    shield=B(weight=.28,drop=.15,lean=-4,head=(3,0),rh=H(r,.47,-.06,.15,wrist=-20),lh=H(l,.42,.23,.25,wrist=-15))
    revise('shield_hold',[(0.,shield),(1.,shield)])
    revise('block',[(0.,shield),(1.,shield)])
    evade=B(weight=.13,drop=.18,lean=-26,head=(17,0),rh=H(r,.14,.25,.34),lh=H(l,-.14,.38,.36),face='afraid')
    revise('spot_dodge',[(0.,ready),(.24,evade),(.62,evade),(1.,ready)])
    dodge=A(lean=-24,head=(17,0),rf=F(r,.46,.48,.09),lf=F(l,.10,.55,.12),
            rh=H(r,.18,.20,.25),lh=H(l,.06,.24,.29),face='surprised')
    revise('air_dodge',[(0.,air),(.28,dodge),(.62,dodge),(1.,air)])
    landing=B(front=.20,rear=-.20,weight=.55,drop=.18,lean=28,head=(-17,0),
              rh=H(r,.29,.54,.31),lh=H(l,-.12,.55,.35))
    revise('land',[(0.,B(front=.20,rear=-.20,drop=.045)),(.24,landing),(.65,B(front=.20,rear=-.20,drop=.07)),(1.,k.stand())])
    revise('fall',[(0.,A(lean=-2,head=(6,0),rh=H(r,.20,.62,.35),lh=H(l,-.28,.54,.34),
                        rf=F(r,.18,.86,.09),lf=F(l,-.21,.94,.10))),
                   (.5,A(lean=6,head=(8,0),rh=H(r,.27,.57,.35),lh=H(l,-.21,.62,.34),
                        rf=F(r,.26,.80,.09),lf=F(l,-.24,.91,.10))),
                   (1.,A(lean=-2,head=(6,0),rh=H(r,.20,.62,.35),lh=H(l,-.28,.54,.34),
                        rf=F(r,.18,.86,.09),lf=F(l,-.21,.94,.10)))])
    # An unobtrusive look-around instead of a power-up pose.
    lib['taunt']=Clip('taunt',12,75,False,[(0.,k.stand()),(.36,k.stand(head=(3,-12),face='look_left')),(.68,k.stand(head=(0,10),face='smug')), (1.,k.stand())],view='front_3q',category='social')
    # With a front-quarter camera, a near forward foot projects toward the
    # far rear foot. Author the opposite stagger for palm attacks: near foot
    # behind, far foot forward. The near hand still leads the strike.
    # Keep the ankle sweep in profile and preserve the stomping foot in air.
    def quarter_stance(p,airborne=False):
        if set(p.feet)!={r,l}:return p
        right,left=p.feet[r],p.feet[l]
        if right.body!=left.body or right.body!=airborne:return p
        if right.at[2]<=left.at[2]:return p
        factor=1. if airborne else .80
        width=1. if airborne else .70
        return replace(p,feet={
            r:replace(right,at=(right.at[0]*width,left.at[1],left.at[2]*factor),toe=left.toe,roll=left.roll),
            l:replace(left,at=(left.at[0]*width,right.at[1],right.at[2]*factor),toe=right.toe,roll=right.roll),
        })
    authored_ground=set(sequences)-{'air_neutral','air_forward','air_back','air_up','air_down','special_up','attack_down'}
    authored_ground.update(('special_down','smash_charge','smash_charge_forward','smash_charge_up',
        'smash_charge_down','fight_idle','fight_walk','shield_hold','block','spot_dodge','land'))
    authored_air={'air_neutral','air_forward','air_back','air_up','special_up','air_dodge'}
    for name in QUARTER_ROWS & lib.keys():
        c=lib[name]
        keys=c.keys
        if name in authored_ground or name in authored_air:
            keys=[(t,quarter_stance(p,name in authored_air)) for t,p in keys]
        lib[name]=replace(c,keys=keys,view='front_3q')
    return three_quarter_grounded(lib)


def _rows():
    lib=motion_library(character_spec())
    return tuple(dict.fromkeys((*sheets.TOWNSFOLK_ROWS,*CLOCKS,*(n for n in (*EXTRA_ROWS,*sheets.FIGHTER_REACTION_ROWS) if n in lib))))


ROWS=_rows()
ACTOR_METADATA=sheets.actor_metadata(character_spec(),character_id='npc_eve',description='Eve, Mallory’s observant sister, in her sculpted hood and mantle. Compact unarmed moves and an optical concealment skin.')
ACTOR_METADATA['brain']['default_preset']='patrol_peaceful'
ACTOR_METADATA['actions']['default_preset']='bare_hands'
ACTOR_METADATA['animation_bindings']['interaction.use']={'animation':'interact','events':[]}
ACTOR_METADATA['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}


def write(out_dir,*,rows=ROWS,clips_by_view=None):
    s=character_spec();lib=motion_library(s)
    def clips(fig,view,doc,names=None):
        return cloth.animate(prism.animate(library_clips(fig,view,doc,names,library=lib),doc,CLOCKS),view,doc,CLOCKS)
    with extras.using(art.garment_parts,cloth.cloak_parts,prism.parts,head=cloth.head_and_tights):
        return rig.write_character(s,Path(out_dir),rows=rows if clips_by_view is None else None,
            library=lib,clips=clips,mirror_clips=clips,clips_by_view=clips_by_view)


def render(out_dir,**opts):
    files=write(out_dir)
    return sheets.publish_sheet(character_spec(),Path(out_dir),files.rigs,target=TARGET_NAME,
            metadata=ACTOR_METADATA,rows=ROWS,mirrored=files.mirrored_rigs)


def render_canonical(out_dir,**opts):
    with extras.using(art.garment_parts,cloth.cloak_parts,head=cloth.head_and_tights):
        return sheets.write_idle_canonical(TARGET_NAME,character_spec(),Path(out_dir))
