"""Mallory's deliberate, technical martial arts. Body-relative poses shared by
all three forms; energy is cosmetic and local to the striking limbs. The
moveset owns contact, launch and recovery; no hitboxes derive from aura pixels.
"""
from dataclasses import replace
from ...chargen.motion import Kit, Clip
from . import _mallory_limb_fx as limb_fx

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
    'smash_forward': ('rh','lh'), 'smash_up': ('rh',), 'smash_down': ('rf','lf'),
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
    return tuple(dict.fromkeys((*original,*CLOCKS,*(n for n in EXTRA_ROWS if n in lib))))


def add_moves(fig,lib):
    k=Kit(fig);r,l='right','left'
    def H(s,x,y,z=.12):return k.hand(s,x,y,z,pole=(.45,.68,-.48))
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
    both_load=brace(weight=.40,lean=-9,rh=H(r,.23,.28,.29),lh=H(l,.23,.28,.29),open_right=1.,open_left=1.)
    both=brace(weight=.75,lean=17,rh=H(r,.92,.05,.12),lh=H(l,.89,.11,.12),open_right=1.,open_left=1.)
    split=airborne(lean=-6,rf=F(r,.91,.18,toe=6),lf=F(l,-.89,.22,toe=-6),rh=H(r,.1,.30,.6),lh=H(l,-.14,.30,.6))
    kick=airborne(lean=-18,rf=F(r,.96,.10,toe=4),lf=F(l,-.18,.73),rh=H(r,-.15,.45),lh=H(l,.35,.17))
    back=airborne(lean=21,lf=F(l,-.96,.20,toe=-9),rf=F(r,.3,.65),rh=H(r,.40,.33),lh=H(l,.1,.31))
    dive=airborne(lean=8,rf=F(r,.16,.97,toe=-15),lf=F(l,-.18,.52),rh=H(r,.35,.12),lh=H(l,-.18,.3))
    lift=airborne(lean=-7,rh=H(r,.12,-.94),lh=H(l,.2,.55),rf=F(r,.29,.62),lf=F(l,-.28,.83),open_right=1.,head=(-14,0))
    burst=brace(weight=.51,drop=.10,lean=-4,rh=H(r,.82,.34,.47),lh=H(l,-.72,.34,.47),open_right=1.,open_left=1.)
    sweep=brace(weight=.46,drop=.17,lean=6,rf=F(r,.93,.67),lf=F(l,-.90,.72),rh=H(r,.30,.33),lh=H(l,-.22,.40))
    # startup -> windup -> contact -> held follow-through -> recover.
    sequences={
      'jab': (ready,load,palm,ready), 'attack_side': (ready,heel_load,heel,ready),
      'attack_up': (ready,load,upper,ready), 'attack_down': (ready,heel_load,low,ready),
      'dash_attack': (ready,load,brace(front=.40,rear=-.34,weight=.84,lean=27,rh=H(r,.95,.30),lh=H(l,-.22,.30)),ready),
      'smash_forward': (ready,both_load,both,ready), 'smash_up': (ready,k.crouch(.14,rh=H(r,-.16,.53)),upper,ready),
      'smash_down': (ready,k.crouch(.18),sweep,ready),
      'air_neutral': (air,air,split,air), 'air_forward': (air,airborne(rf=F(r,.45,.45)),kick,air),
      'air_back': (air,airborne(lf=F(l,-.35,.49)),back,air), 'air_up': (air,airborne(rh=H(r,.43,.18)),lift,air),
      'air_down': (air,airborne(rf=F(r,.30,.37),lf=F(l,-.24,.40)),dive,air),
      'special_neutral': (ready,both_load,both,ready), 'special_side': (ready,heel_load,kick,air),
      'special_up': (air,k.crouch(.12,rh=H(r,.14,.56)),lift,air),
      'special_down': (ready,both_load,burst,ready),
    }
    for name,(start,wind,hit,end) in sequences.items():
        a,b,n=CLOCKS[name]
        frames=(n+1)//2
        # The overhead strike must already be extended at the first active
        # instant, including between the ~30 Hz authored pose samples.
        wind_t,hit_t = (a-3,a-1.5) if name=='smash_up' else (a-1,a)
        lib[name]=Clip(name,frames,round(n*1000/(60*frames)),False,[(0.,start),(wind_t/n,wind),(hit_t/n,hit),(b/n,hit),(1.,end)],view='side',category='combat')
    for name,pose in [('forward',both_load),('up',k.crouch(.14,rh=H(r,-.16,.53))),('down',k.crouch(.18))]:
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
    return compiled
