"""Mallory's deliberate, technical martial arts. Body-relative poses shared by
all three forms; energy is cosmetic and local to the striking limbs. The
moveset owns contact, launch and recovery; no hitboxes derive from aura pixels.
"""
from dataclasses import replace
from ...chargen.motion import Kit, Clip, strike_keys
from ...chargen.sheets import FIGHTER_REACTION_ROWS
from . import _mallory_limb_fx as limb_fx
from . import _mallory_field_response as field_response

# First active, last active, total frames at 60 Hz. Also checked against the
# authored moveset clocks. One choreography for all three forms.
CLOCKS = {
    'jab': (4,7,19), 'attack_side': (8,12,30), 'attack_up': (6,10,25),
    'attack_down': (7,11,28), 'dash_attack': (9,15,36),
    'smash_forward': (16,21,49), 'smash_up': (13,19,44), 'smash_down': (12,18,46),
    'air_neutral': (6,15,34), 'air_forward': (10,15,41), 'air_back': (8,13,35),
    'air_up': (7,12,32), 'air_down': (13,19,43),
    'special_neutral': (19,24,52), 'special_side': (12,19,43),
    'special_up': (11,18,55), 'special_down': (20,26,57),
    'grab': (7,9,35), 'grab_dash': (10,12,41),
    'pummel': (5,6,17), 'throw_forward': (15,16,34),
    'throw_back': (17,18,38), 'throw_up': (15,16,36), 'throw_down': (17,18,40),
}
LIMBS = {
    'jab': ('rh',), 'attack_side': ('rf',), 'attack_up': ('rh',),
    'attack_down': ('rf',), 'dash_attack': ('rh',),
    'smash_forward': ('rh','lh'), 'smash_up': ('rh',), 'smash_down': ('rh','lh'),
    'air_neutral': ('rf','lf'), 'air_forward': ('rf',), 'air_back': ('lf',),
    'air_up': ('rh',), 'air_down': ('rf',),
    'special_neutral': ('rh','lh'), 'special_side': ('rf',),
    'special_up': ('rh',), 'special_down': ('rh','lh'),
    'pummel': ('rf',), 'throw_forward': ('rh','lh'), 'throw_back': ('rh','lh'),
    'throw_up': ('rh','lh'), 'throw_down': ('rh','lh'),
}
EXTRA_ROWS = ('double_jump','skid','crouch','crawl','run','jump','fall','land',
              'fight_idle','fight_walk','shield_hold','spot_dodge','roll_forward','roll_back',
              'air_dodge','ledge_grab','ledge_hang','ledge_getup','ledge_roll','ledge_attack',
              'grab_hold','grab_release','grabbed','grabbed_pummel','grab_escape',
              'smash_charge','smash_charge_forward','smash_charge_up','smash_charge_down',
              'tech','tech_roll','taunt','entrance','victory')

def rows(lib, original):
    return tuple(dict.fromkeys((*original,*CLOCKS,*(n for n in (*EXTRA_ROWS,*FIGHTER_REACTION_ROWS) if n in lib))))


def add_moves(fig,lib):
    k=Kit(fig);r,l='right','left'
    def H(s,x,y,z=.12,wrist=0):return k.hand(s,x,y,z,pole=(.45,.68,-.48),wrist=wrist)
    def F(s,x,y,z=.05,toe=0):return k.bfoot(s,x,y,z,toe=toe)
    ready=k.braced(lean=2,head=(0,0),rh=H(r,.36,.30),lh=H(l,.20,.12))
    air=k.air(lean=0,rh=H(r,.32,.35),lh=H(l,.04,.32))
    # Twisting the shoulders over planted ankles and chambering kicks makes
    # these controlled strikes, not a succession of wide generic flails.
    def brace(**kw):return k.braced(**kw)
    def airborne(**kw):return k.air(**kw)
    load=brace(weight=.22,lean=-12,rh=H(r,-.26,.29),lh=H(l,.4,.28))
    palm=brace(weight=.78,lean=13,rh=H(r,.96,.12),lh=H(l,.12,.31),open_right=1.)
    heel_load=brace(weight=.15,lean=-13,rf=F(r,.25,.42),rh=H(r,.35,.28),lh=H(l,.16,.18))
    heel=brace(weight=.14,lean=-18,rf=F(r,.94,.38,toe=8),rh=H(r,-.13,.44),lh=H(l,.50,.23))
    low=brace(weight=.24,drop=.17,lean=16,rf=F(r,.92,.82,toe=-8),rh=H(r,.44,.38),lh=H(l,-.20,.34))
    upper=brace(weight=.70,drop=.02,lean=-8,rh=H(r,.32,-.90),lh=H(l,.21,.5),open_right=1.,head=(-12,0))
    split=airborne(lean=-6,rf=F(r,.91,.18,toe=6),lf=F(l,-.89,.22,toe=-6),rh=H(r,.1,.30,.6),lh=H(l,-.14,.30,.6))
    kick=airborne(lean=-18,rf=F(r,.96,.10,toe=4),lf=F(l,-.18,.73),rh=H(r,-.15,.45),lh=H(l,.35,.17))
    back=airborne(lean=21,lf=F(l,-.96,.20,toe=-9),rf=F(r,.3,.65),rh=H(r,.40,.33),lh=H(l,.1,.31))
    dive=airborne(lean=8,rf=F(r,.16,.97,toe=-15),lf=F(l,-.18,.52),rh=H(r,.35,.12),lh=H(l,-.18,.3))
    lift=airborne(lean=-7,rh=H(r,.12,-.94),lh=H(l,.2,.55),rf=F(r,.29,.62),lf=F(l,-.28,.83),open_right=1.,head=(-14,0))
    burst=brace(weight=.51,drop=.10,lean=-4,rh=H(r,.82,.34,.47),lh=H(l,-.72,.34,.47),open_right=1.,open_left=1.)
    # Separate key poses are important: the active window is not a freeze
    # frame. Use the shared strike choreography seam also used by Fia.
    # The guard and load have planted feet; body weight drives the palm.
    palm_follow=brace(weight=.86,drop=.085,lean=19,rh=H(r,.91,.20,wrist=-14),lh=H(l,.06,.30),open_right=1.)
    heel_follow=brace(weight=.10,drop=.085,lean=-22,rf=F(r,.88,.47,toe=16),rh=H(r,-.23,.44),lh=H(l,.47,.10))
    low_load=brace(weight=.25,drop=.14,lean=13,rf=F(r,.28,.59),rh=H(r,.30,.31),lh=H(l,-.06,.21))
    low_follow=brace(weight=.21,drop=.17,lean=18,rf=F(r,.94,.80,toe=9),rh=H(r,.36,.28),lh=H(l,-.29,.35))
    upper_load=brace(weight=.34,drop=.14,lean=12,rh=H(r,.12,.43,.19),lh=H(l,.20,.05))
    upper_follow=brace(weight=.66,drop=.04,lean=-15,rh=H(r,.11,-.95,.17,wrist=-12),lh=H(l,.18,.36),open_right=1.,head=(-17,0))
    # Deliberate asymmetry in two palms keeps the far hand from coinciding
    # with the near hand in the platformer's side view.
    both_load=brace(weight=.25,drop=.12,lean=-15,rh=H(r,.17,.25,.20),lh=H(l,.32,.08,.19),open_right=1.,open_left=1.)
    both=brace(weight=.82,drop=.075,lean=18,rh=H(r,.96,.12,.09,wrist=-16),lh=H(l,.79,-.12,.15,wrist=-12),open_right=1.,open_left=1.)
    both_follow=brace(weight=.91,drop=.10,lean=24,rh=H(r,.92,.24,.11,wrist=-9),lh=H(l,.86,.02,.16),open_right=1.,open_left=1.)
    # The concept's low double-palm ground release. Keep both boots planted
    # while the hands drive the two existing low hit volumes outward.
    ground_load=brace(front=.28,rear=-.28,weight=.49,drop=.19,lean=15,
                      rh=H(r,.20,.39,.28),lh=H(l,-.16,.40,.26),open_right=1.,open_left=1.)
    ground_hit=brace(front=.28,rear=-.28,weight=.50,drop=.22,lean=19,
                     rh=H(r,.55,.71,.24,wrist=14),lh=H(l,-.53,.66,.24,wrist=-12),open_right=1.,open_left=1.)
    ground_follow=brace(front=.28,rear=-.28,weight=.50,drop=.23,lean=11,
                        rh=H(r,.69,.65,.18),lh=H(l,-.64,.63,.20),open_right=1.,open_left=1.)
    air_chamber=airborne(lean=-8,rf=F(r,.37,.30,toe=-22),lf=F(l,-.17,.46,toe=14),rh=H(r,.30,.15),lh=H(l,.10,.23))
    split_follow=airborne(lean=7,rf=F(r,.91,.25,toe=13),lf=F(l,-.88,.26,toe=-10),rh=H(r,.26,.17,.34),lh=H(l,-.23,.29,.33))
    kick_follow=airborne(lean=-23,rf=F(r,.91,.28,toe=18),lf=F(l,-.36,.57),rh=H(r,-.21,.35),lh=H(l,.42,.18))
    back_follow=airborne(lean=26,lf=F(l,-.93,.34,toe=-16),rf=F(r,.25,.60),rh=H(r,.47,.27),lh=H(l,.03,.40))
    dive_follow=airborne(lean=14,rf=F(r,.08,.98,toe=-9),lf=F(l,-.34,.57),rh=H(r,.43,.27),lh=H(l,-.26,.40))
    rise_load=airborne(lean=12,rf=F(r,.37,.38),lf=F(l,-.25,.60),rh=H(r,.20,.36),lh=H(l,.16,.13))
    rise_follow=airborne(lean=-13,rh=H(r,.06,-.94,.15,wrist=-10),lh=H(l,.18,.56),rf=F(r,.09,.86),lf=F(l,-.29,.94),open_right=1.,head=(-16,0))
    burst_load=brace(weight=.50,drop=.13,lean=6,rh=H(r,.15,.24,.21),lh=H(l,-.11,.19,.23),open_right=1.,open_left=1.)
    burst_follow=brace(weight=.50,drop=.07,lean=-9,rh=H(r,.87,.22,.30),lh=H(l,-.82,.24,.32),open_right=1.,open_left=1.)
    dash=brace(front=.40,rear=-.34,weight=.84,lean=27,rh=H(r,.95,.30),lh=H(l,-.22,.30),open_right=1.)
    dash_follow=brace(front=.40,rear=-.34,weight=.88,lean=29,rh=H(r,.90,.38),lh=H(l,-.28,.35),open_right=1.)
    # start, wind, contact, follow, recovery. Every move remains on its
    # declared 60 Hz clock. No change to motion gates, hitboxes or damage.
    sequences={
      'jab': (ready,load,palm,palm_follow,ready),
      'attack_side': (ready,heel_load,heel,heel_follow,ready),
      'attack_up': (ready,upper_load,upper,upper_follow,ready),
      'attack_down': (ready,low_load,low,low_follow,ready),
      'dash_attack': (ready,load,dash,dash_follow,ready),
      'smash_forward': (ready,both_load,both,both_follow,ready),
      'smash_up': (ready,upper_load,upper,upper_follow,ready),
      'smash_down': (ready,ground_load,ground_hit,ground_follow,ready),
      'air_neutral': (air,air_chamber,split,split_follow,air),
      'air_forward': (air,air_chamber,kick,kick_follow,air),
      'air_back': (air,airborne(lf=F(l,-.35,.49),rf=F(r,.24,.44),lean=9),back,back_follow,air),
      'air_up': (air,rise_load,lift,rise_follow,air),
      'air_down': (air,air_chamber,dive,dive_follow,air),
      'special_neutral': (ready,both_load,both,both_follow,ready),
      'special_side': (ready,heel_load,kick,kick_follow,air),
      'special_up': (air,rise_load,lift,rise_follow,air),
      'special_down': (ready,burst_load,burst,burst_follow,ready),
    }
    for name,(start,wind,hit,follow,end) in sequences.items():
        a,b,n=CLOCKS[name]
        frames=(n+1)//2
        # Strike fully extends just before the first active instant so the
        # native ~30 Hz rows display the contact on the active edge.
        wind_t=max(1.,a*(.69 if name.startswith(('smash_','special_')) else .54))
        hit_t=max(wind_t+.5,a-1.2)
        recoil_t=b+.45*(n-b)
        lib[name]=Clip(name,frames,round(n*1000/(60*frames)),False,
            strike_keys(start,wind,hit,follow,phases=(wind_t/n,hit_t/n,b/n),
                        recoil=(recoil_t/n,wind if name in ('jab','attack_side','attack_up','attack_down') else end),end=end),
            view='side',category='combat')
    for name,pose in [('forward',both_load),('up',upper_load),('down',ground_load)]:
        key='smash_charge_'+name
        lib[key]=Clip(key,8,70,True,[(0.,pose),(1.,pose)],view='side',category='smash')
    lib['smash_charge']=replace(lib['smash_charge_forward'],name='smash_charge')
    lib['grab_dash']=replace(lib['grab'],name='grab_dash')
    for name in ('grab','grab_dash','pummel','throw_forward','throw_back','throw_up','throw_down'):
        a,b,n=CLOCKS[name];c=lib[name]
        # Capture release uses the existing physical throw key; retime it
        # onto the event rather than authoring a separate capture mechanic.
        if name.startswith('throw_'):
            ps=[p for _,p in c.keys];keys=[(0.,ps[0]),((a-1)/n,ps[1]),(a/n,ps[-2]),(b/n,ps[-2]),(1.,ps[-1])]
        elif name in ('grab','grab_dash'):
            ps=[p for _,p in c.keys];keys=[(0.,ps[0]),((a-1)/n,ps[0]),(a/n,ps[1]),(b/n,ps[1]),(1.,ps[-1])]
        else:
            ps=[p for _,p in c.keys];keys=[(0.,ps[0]),(a/n,ps[1]),(b/n,ps[1]),(1.,ps[-1])]
        frames=(n+1)//2
        lib[name]=replace(c,frames=frames,ms=round(n*1000/(60*frames)),keys=keys,view='side')
    return lib


def strike_parts(ctx,zmap,look):
    return limb_fx.parts(ctx,zmap,look)


def _keys(points, n):
    """Normalized frame keys, strictly ordered even on very short moves."""
    vals = {max(0.,min(1.,t/n)):max(0.,min(1.,v)) for t,v in points}
    return [[t,v,'linear'] for t,v in sorted(vals.items())]


def _combat_envelopes(name):
    """Anticipation -> active contact -> tail. Times are authored at 60 Hz.

    Actual hit windows are unchanged. Charge hold art is a local visual pulse;
    the engine still owns actual charge amount and its shared silhouette cue.
    """
    a,b,n=CLOCKS[name]
    heavy=name.startswith(('smash_','special_'))
    wind=max(1,a-(10 if heavy else 4))
    loaded=max(wind,a-(3 if heavy else 1))
    charge=1. if heavy else .57
    # Keep the original contact channel on ordinary attacks. On a heavy
    # release the same local contact is supplemented by a much larger bloom.
    return {
        '_charge_a':_keys([(0,0),(wind,.16),(loaded,charge),(a-1,charge*.77),(a,0),(n,0)],n),
        '_charge_b':_keys([(0,0),(wind,0),(loaded,charge*.35),(a-1,charge*.65),(a,0),(n,0)],n),
        '':_keys([(0,0),(a-1,0),(a,1),(min(b,a+2),.70),(b,.35),(b+3,0),(n,0)],n),
        '_heavy':_keys([(0,0),(a-1,0),(a,1 if heavy else 0),(a+2,.79 if heavy else 0),(b,.48 if heavy else 0),(b+5,0),(n,0)],n),
        '_sheath':_keys([(0,0),(wind,.28),(loaded,.82 if heavy else .62),(a,1),(b,.74),(b+5,.27),(b+10,0),(n,0)],n),
        '_residue':_keys([(0,0),(a,0),(a+2,.62),(b,.84),(b+4,.52),(b+10,0),(n,0)],n),
    }


def animate(compiled,doc,look):
    channels={p.get('opacity_channel') for p in doc.get('parts',[])}
    for name,clip in compiled.items():
        active=LIMBS.get(name,())
        if name.startswith('smash_charge'):
            direction=name.removeprefix('smash_charge_') if name!='smash_charge' else 'forward'
            active=LIMBS['smash_'+direction]
            # The generic hold loop is used by the current renderer. Keep its
            # palm charge plus the direction-specific authoring rows available.
            envelopes={
                '_charge_a':_keys([(0,.80),(2,1),(4,.42),(6,.92),(8,.80)],8),
                '_charge_b':_keys([(0,.36),(2,.22),(4,.92),(6,.31),(8,.36)],8),
                '_sheath':_keys([(0,.57),(4,.88),(8,.57)],8),
            }
            heart=_keys([(0,.70),(4,1),(8,.70)],8)
        elif name in CLOCKS and active:
            envelopes=_combat_envelopes(name)
            a,b,n=CLOCKS[name]
            heart=_keys([(0,.65),(max(0,a-4),.91),(a,1),(b,.88),(b+8,.65),(n,.65)],n)
        else:continue
        for limb in active:
            for suffix,keys in envelopes.items():
                channel=f'{look.key}_strike_{limb}{suffix}_vis'
                if channel in channels:clip['channels'][channel]={'keys':keys}
        if look.gold and 'heart_core_brightness' in channels:
            clip['channels']['heart_core_brightness']={'keys':heart}
    return field_response.animate(compiled,doc,look,CLOCKS)
