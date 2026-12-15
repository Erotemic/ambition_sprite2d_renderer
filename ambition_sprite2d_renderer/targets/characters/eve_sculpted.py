"""Eve's production sculpted body and compact, evasive fighting moves.

The hood, mantle, face, and body use the existing Eve authoring study.
The cloak effect is a runtime skin. This target does not draw it into frames.
"""
from dataclasses import replace
from pathlib import Path

from ...chargen import rig, sheets
from ...chargen.body import build
from ...chargen.motion import Kit, Clip, build_library, library_clips
from ...experiments.mallory_mesh import eve_chargen as art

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
    def H(s,x,y,z=.16):return k.hand(s,x,y,z,pole=(.45,.66,-.52))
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
    push=k.braced(weight=.81,drop=.05,lean=19,rh=H(r,.90,.17,.10),lh=H(l,.84,.27,.10),open_right=1.,open_left=1.)
    sweep=k.braced(weight=.50,drop=.14,lean=10,rh=H(r,.82,.72,.21),lh=H(l,-.60,.68,.34),open_right=1.,open_left=1.)
    spread=k.air(lean=-4,rh=H(r,.79,.31,.24),lh=H(l,-.65,.37,.32),open_right=1.,open_left=1.)
    forward=k.air(lean=16,rh=H(r,.91,.11),lh=H(l,.18,.39),rf=F(r,.20,.64),lf=F(l,-.23,.84),open_right=1.)
    backward=k.air(lean=19,lh=H(l,-.90,.24,.24),rh=H(r,.34,.26),head=(0,-18),open_left=1.)
    sky=k.air(lean=-8,rh=H(r,.25,-.87),lh=H(l,.1,-.60,.36),open_right=1.,open_left=1.,head=(-19,0))
    stomp=k.air(lean=4,rf=F(r,.20,.98),lf=F(l,-.13,.81),rh=H(r,.22,.18,.30),lh=H(l,-.1,.30,.31))
    conceal=k.braced(weight=.40,drop=.08,lean=-2,rh=H(r,.16,.08,.13),lh=H(l,.19,.41,.14),open_right=1.,open_left=1.,face='neutral')
    leap=k.air(lean=-7,rh=H(r,.13,-.88),lh=H(l,.25,-.45,.27),rf=F(r,.29,.69),lf=F(l,-.22,.91),open_right=1.,head=(-16,0))
    # Each move has a distinct compact pose. Its body, not the cloak, strikes.
    sequences={
        'jab':(ready,load,tap,ready), 'attack_side':(ready,load,elbow,ready),
        'attack_up':(ready,load,upper,ready), 'attack_down':(ready,k.crouch(.14),low,ready),
        'dash_attack':(ready,load,rush,ready), 'smash_forward':(ready,brace,push,ready),
        'smash_up':(ready,k.crouch(.15),upper,ready), 'smash_down':(ready,k.crouch(.19),sweep,ready),
        'air_neutral':(air,air,spread,air), 'air_forward':(air,air,forward,air),
        'air_back':(air,air,backward,air), 'air_up':(air,air,sky,air),
        'air_down':(air,k.air(rf=F(r,.18,.46),lf=F(l,-.12,.42)),stomp,air),
        'special_neutral':(ready,brace,push,ready), 'special_side':(ready,load,rush,ready),
        'special_up':(air,k.crouch(.12),leap,air), 'special_down':(ready,conceal,conceal,ready),
    }
    for name,(start,wind,hit,end) in sequences.items():
        a,b,n=CLOCKS[name];frames=(n+1)//2
        # Reach the active pose before the collision window opens.
        lib[name]=Clip(name,frames,round(n*1000/(60*frames)),False,
            [(0.,start),(max(1,a-3)/n,wind),(a/n,hit),(max(a+1,b)/n,hit),(1.,end)],view='side',category='combat')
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
    def clips(fig,view,doc,names=None):return library_clips(fig,view,doc,names,library=lib)
    with art.using_art():
        return rig.write_character(s,Path(out_dir),rows=rows if clips_by_view is None else None,
            library=lib,clips=clips,mirror_clips=clips,clips_by_view=clips_by_view)


def render(out_dir,**opts):
    files=write(out_dir)
    return sheets.publish_sheet(character_spec(),Path(out_dir),files.rigs,target=TARGET_NAME,
            metadata=ACTOR_METADATA,rows=ROWS,mirrored=files.mirrored_rigs)


def render_canonical(out_dir,**opts):
    with art.using_art():return sheets.write_idle_canonical(TARGET_NAME,character_spec(),Path(out_dir))
