"""Eve's production sculpted body and compact, evasive fighting moves.

The hood, mantle, face, and body use the existing Eve authoring study.
The concealment effect is a runtime skin. The combat accents are local rig
parts with opacity keys on the move clock.
"""
from dataclasses import replace
from pathlib import Path

from ...chargen import extras, rig, sheets
from ...chargen.body import build
from ...chargen.motion import Kit, Clip, build_library, library_clips, strike_keys
from ...experiments.mallory_mesh import eve_chargen as art
from . import _eve_prism_fx as prism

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
EXTRA_ROWS = ('double_jump','skid','crouch','crawl','run','jump','fall','land',
    'dash','shield_hold','spot_dodge','roll_forward','roll_back','air_dodge',
    'ledge_grab','ledge_hang','ledge_getup','ledge_roll','ledge_attack',
    'grab_hold','grab_release','grabbed','grabbed_pummel','grab_escape',
    'smash_charge','smash_charge_forward','smash_charge_up','smash_charge_down',
    'tech','tech_roll','taunt','entrance','victory','think','talk_happy','talk_angry',
    'item_hold','item_pickup','item_throw','item_swing','item_swing_up','item_swing_down','item_swing_back')


def character_spec():
    s=art.character_spec('up')
    # Keep the published Eve's existing standing height and her sculpted ratios.
    return replace(s,name=DISPLAY_NAME,body=replace(s.body,height_cm=168))


def motion_library(spec):
    f=build(spec); k=Kit(f); lib=build_library(f); r,l='right','left'
    def H(s,x,y,z=.16,wrist=0):return k.hand(s,x,y,z,pole=(.45,.66,-.52),wrist=wrist)
    def F(s,x,y,z=.08,toe=0):return k.bfoot(s,x,y,z,toe=toe)
    # Small guard, protected face and a low centre of gravity. Eve is not
    # a trained power fighter. Her close strikes use hands and short steps.
    ready=k.braced(front=.15,rear=-.19,weight=.40,drop=.055,lean=7,
                   rh=H(r,.42,.22),lh=H(l,.22,-.04),open_right=1.,open_left=1.)
    air=k.air(lean=6,rh=H(r,.30,.23,.32),lh=H(l,.16,.39,.32))
    load=k.braced(front=.15,rear=-.19,weight=.20,drop=.08,lean=-8,
                  rh=H(r,-.12,.30),lh=H(l,.35,.15),open_right=1.)
    tap=k.braced(front=.15,rear=-.19,weight=.70,lean=11,rh=H(r,.86,.21),lh=H(l,.30,.18),open_right=1.)
    elbow=k.braced(front=.15,rear=-.19,weight=.73,lean=14,rh=H(r,.53,.16,.42),lh=H(l,.13,.20),head=(-8,0))
    upper=k.braced(front=.15,rear=-.19,weight=.68,drop=.015,lean=-5,rh=H(r,.26,-.85),lh=H(l,.24,.44),open_right=1.,head=(-13,0))
    low=k.braced(front=.15,rear=-.19,weight=.39,drop=.16,lean=15,rf=F(r,.73,.85,toe=-8),rh=H(r,.35,.51),lh=H(l,.14,.18))
    rush=k.braced(front=.34,rear=-.26,weight=.82,drop=.05,lean=24,rh=H(r,.84,.26),lh=H(l,.27,.22),open_right=1.)
    brace=k.braced(weight=.20,drop=.09,lean=-11,rh=H(r,.19,.36),lh=H(l,.12,.32),open_right=1.,open_left=1.)
    sweep=k.braced(weight=.50,drop=.14,lean=10,rh=H(r,.82,.72,.21),lh=H(l,-.60,.68,.34),open_right=1.,open_left=1.)
    spread=k.air(lean=-4,rh=H(r,.79,.31,.24),lh=H(l,-.65,.37,.32),open_right=1.,open_left=1.)
    forward=k.air(lean=16,rh=H(r,.91,.11),lh=H(l,.18,.39),rf=F(r,.20,.64),lf=F(l,-.23,.84),open_right=1.)
    backward=k.air(lean=19,lh=H(l,-.90,.24,.24),rh=H(r,.34,.26),head=(0,-18),open_left=1.)
    sky=k.air(lean=-8,rh=H(r,.25,-.87),lh=H(l,.1,-.60,.36),open_right=1.,open_left=1.,head=(-19,0))
    stomp=k.air(lean=4,rf=F(r,.20,.98),lf=F(l,-.13,.81),rh=H(r,.22,.18,.30),lh=H(l,-.1,.30,.31))
    conceal=k.braced(weight=.40,drop=.08,lean=-2,rh=H(r,.16,.08,.13),lh=H(l,.19,.41,.14),open_right=1.,open_left=1.,face='neutral')
    leap=k.air(lean=-7,rh=H(r,.13,-.88),lh=H(l,.25,-.45,.27),rf=F(r,.29,.69),lf=F(l,-.22,.91),open_right=1.,head=(-16,0))
    # Keep the active pose moving. The fast release, follow-through and
    # recoil are distinct keys; the skirt and mantle follow the shared rig.
    palm_follow=k.braced(front=.15,rear=-.19,weight=.79,drop=.08,lean=18,
        rh=H(r,.82,.27,wrist=-12),lh=H(l,.18,.22),open_right=1.)
    elbow_follow=k.braced(front=.15,rear=-.19,weight=.79,drop=.085,lean=23,
        rh=H(r,.34,.19,.48),lh=H(l,.09,.28),head=(-5,0))
    high_load=k.braced(front=.15,rear=-.19,weight=.25,drop=.13,lean=14,
        rh=H(r,.10,.40,.20),lh=H(l,.20,.09),open_right=1.)
    high_follow=k.braced(front=.15,rear=-.19,weight=.75,drop=.035,lean=-13,
        rh=H(r,.14,-.92,.14,wrist=-12),lh=H(l,.12,.50),head=(-18,0),open_right=1.)
    low_load=k.braced(front=.15,rear=-.19,weight=.20,drop=.17,lean=17,
        rf=F(r,.24,.56),rh=H(r,.21,.45),lh=H(l,.16,.16))
    low_follow=k.braced(front=.15,rear=-.19,weight=.23,drop=.19,lean=21,
        rf=F(r,.90,.79,toe=9),rh=H(r,.27,.55),lh=H(l,-.04,.22))
    # Stagger the two palms so the far hand does not disappear into the near
    # hand in profile. The short defensive push is less committed than a smash.
    push=k.braced(front=.26,rear=-.24,weight=.79,drop=.08,lean=17,
        rh=H(r,.95,.17,.10,wrist=-13),lh=H(l,.79,-.04,.16,wrist=-11),open_right=1.,open_left=1.)
    push_follow=k.braced(front=.26,rear=-.24,weight=.87,drop=.09,lean=24,
        rh=H(r,.91,.24,.12,wrist=-5),lh=H(l,.84,.04,.16),open_right=1.,open_left=1.)
    check=k.braced(front=.17,rear=-.22,weight=.65,drop=.09,lean=11,
        rh=H(r,.84,.21,.14,wrist=-13),lh=H(l,.72,-.02,.20,wrist=-12),open_right=1.,open_left=1.)
    check_follow=k.braced(front=.17,rear=-.22,weight=.39,drop=.09,lean=-6,
        rh=H(r,.64,.22,.14),lh=H(l,.51,.05,.19),open_right=1.,open_left=1.)
    rush_follow=k.braced(front=.34,rear=-.26,weight=.88,drop=.085,lean=31,
        rh=H(r,.81,.36,.14,wrist=-8),lh=H(l,-.03,.27,.24),open_right=1.)
    sweep_follow=k.braced(front=.26,rear=-.27,weight=.52,drop=.18,lean=3,
        rh=H(r,.83,.57,.18),lh=H(l,-.74,.62,.27),open_right=1.,open_left=1.)
    air_load=k.air(lean=-8,rh=H(r,.18,.24,.28),lh=H(l,.09,.29,.35),
        rf=F(r,.31,.48),lf=F(l,-.20,.59))
    spread_follow=k.air(lean=6,rh=H(r,.82,.44,.18),lh=H(l,-.75,.46,.28),
        rf=F(r,.35,.70),lf=F(l,-.29,.85),open_right=1.,open_left=1.)
    forward_follow=k.air(lean=25,rh=H(r,.88,.27,.12,wrist=-13),lh=H(l,.03,.36,.28),
        rf=F(r,.36,.72),lf=F(l,-.36,.90),open_right=1.)
    backward_follow=k.air(lean=28,lh=H(l,-.91,.36,.20,wrist=12),rh=H(r,.46,.32),
        rf=F(r,.38,.61),lf=F(l,-.32,.76),open_left=1.)
    sky_follow=k.air(lean=-16,rh=H(r,.11,-.96,.13),lh=H(l,.03,-.69,.30),
        rf=F(r,.12,.85),lf=F(l,-.27,.91),open_right=1.,open_left=1.,head=(-17,0))
    stomp_follow=k.air(lean=10,rf=F(r,.08,.98,toe=-13),lf=F(l,-.28,.69),
        rh=H(r,.37,.25),lh=H(l,-.21,.36))
    leap_load=k.air(lean=16,rh=H(r,.22,.38,.17),lh=H(l,.15,.09,.29),
        rf=F(r,.36,.43),lf=F(l,-.14,.52))
    leap_follow=k.air(lean=-16,rh=H(r,.08,-.95,.13),lh=H(l,.19,.36,.27),
        rf=F(r,.11,.87),lf=F(l,-.28,.96),open_right=1.,head=(-19,0))
    # The concealed pose uses the same identity in both toggle directions.
    reveal=k.braced(weight=.43,drop=.05,lean=3,rh=H(r,.34,.13,.21),
        lh=H(l,.12,.40,.24),open_right=1.,open_left=1.,face='neutral')
    sequences={
        'jab':(ready,load,tap,palm_follow,ready), 'attack_side':(ready,load,elbow,elbow_follow,ready),
        'attack_up':(ready,high_load,upper,high_follow,ready), 'attack_down':(ready,low_load,low,low_follow,ready),
        'dash_attack':(ready,load,rush,rush_follow,ready), 'smash_forward':(ready,brace,push,push_follow,ready),
        'smash_up':(ready,high_load,upper,high_follow,ready), 'smash_down':(ready,k.crouch(.19),sweep,sweep_follow,ready),
        'air_neutral':(air,air_load,spread,spread_follow,air), 'air_forward':(air,air_load,forward,forward_follow,air),
        'air_back':(air,air_load,backward,backward_follow,air), 'air_up':(air,air_load,sky,sky_follow,air),
        'air_down':(air,air_load,stomp,stomp_follow,air), 'special_neutral':(ready,brace,check,check_follow,ready),
        'special_side':(ready,load,rush,rush_follow,ready), 'special_up':(air,leap_load,leap,leap_follow,air),
    }
    for name,(start,wind,hit,follow,end) in sequences.items():
        a,b,n=CLOCKS[name];frames=(n+1)//2
        wind_t=max(.8,a*.53);hit_t=max(wind_t+.4,a-.8)
        recoil_t=b+.40*(n-b)
        lib[name]=Clip(name,frames,round(n*1000/(60*frames)),False,
            strike_keys(start,wind,hit,follow,phases=(wind_t/n,hit_t/n,b/n),
                recoil=(recoil_t/n,wind if name in ('jab','attack_side','attack_up','attack_down') else end),end=end),
            view='side',category='combat')
    a,b,n=CLOCKS['special_down'];frames=(n+1)//2
    lib['special_down']=Clip('special_down',frames,round(n*1000/(60*frames)),False,
        [(0.,ready),(5/n,conceal),(a/n,conceal),((a+5)/n,reveal),(1.,ready)],view='side',category='combat')
    for direction,p in [('forward',brace),('up',k.crouch(.15)),('down',k.crouch(.19))]:
        name='smash_charge_'+direction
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
    # An unobtrusive look-around instead of a power-up pose.
    lib['taunt']=Clip('taunt',12,75,False,[(0.,k.stand()),(.36,k.stand(head=(3,-20))),(.68,k.stand(head=(0,18))), (1.,k.stand())],view='front_3q',category='social')
    return lib


def _rows():
    lib=motion_library(character_spec())
    return tuple(dict.fromkeys((*sheets.TOWNSFOLK_ROWS,*CLOCKS,*(n for n in EXTRA_ROWS if n in lib))))


ROWS=_rows()
ACTOR_METADATA=sheets.actor_metadata(character_spec(),character_id='npc_eve',description='Eve, Mallory’s observant sister, in her sculpted hood and mantle. Compact unarmed moves and an optical concealment skin.')
ACTOR_METADATA['brain']['default_preset']='patrol_peaceful'
ACTOR_METADATA['actions']['default_preset']='bare_hands'
ACTOR_METADATA['animation_bindings']['interaction.use']={'animation':'interact','events':[]}
ACTOR_METADATA['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}


def write(out_dir,*,rows=ROWS,clips_by_view=None):
    s=character_spec();lib=motion_library(s)
    def clips(fig,view,doc,names=None):
        return prism.animate(library_clips(fig,view,doc,names,library=lib),doc,CLOCKS)
    with art.using_art(), extras.using(prism.parts):
        return rig.write_character(s,Path(out_dir),rows=rows if clips_by_view is None else None,
            library=lib,clips=clips,mirror_clips=clips,clips_by_view=clips_by_view)


def render(out_dir,**opts):
    files=write(out_dir)
    return sheets.publish_sheet(character_spec(),Path(out_dir),files.rigs,target=TARGET_NAME,
            metadata=ACTOR_METADATA,rows=ROWS,mirrored=files.mirrored_rigs)


def render_canonical(out_dir,**opts):
    with art.using_art():return sheets.write_idle_canonical(TARGET_NAME,character_spec(),Path(out_dir))
