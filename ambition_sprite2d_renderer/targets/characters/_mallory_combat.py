"""Mallory's deliberate, technical martial arts. Body-relative poses shared by
all three forms; energy is cosmetic and local to the striking limbs. The
moveset owns contact, launch and recovery; no hitboxes derive from aura pixels.
"""
from dataclasses import replace
import math
from ...chargen.motion import Kit, Clip
from ...chargen.draw import grip_point
from ...chargen.drawkit import Part, SIDES
from ._mallory_power_fx import _filament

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
        lib[name]=Clip(name,frames,round(n*1000/(60*frames)),False,[(0.,start),((a-1)/n,wind),(a/n,hit),(b/n,hit),(1.,end)],view='side',category='combat')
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
    """Hidden by default; energized exactly at the selected limb's strike.
    Draw around the bone in rest geometry, so IK and mirror art carry it."""
    parts=[]
    for depth,side,_ in SIDES:
        for kind,anchor,bone in [('h',grip_point(ctx.fig,side),f'{depth}_arm_hand'),
                                 ('f',ctx.fig.joints[f'{side}_ankle'],f'{depth}_leg_foot')]:
            x,y=ctx.p(anchor);rad=ctx.fig.H*(.057 if look.gold else .048)
            els=[]
            for j in range(3):
                pts=[]
                for i in range(37):
                    t=math.tau*i/36+j*.44
                    u=rad*math.sin(t);v=.56*rad*math.sin(2*t)
                    ca,sa=math.cos(j*.86),math.sin(j*.86)
                    pts.append((x+u*ca-v*sa,y+u*sa+v*ca))
                _filament(ctx,els,pts,look,width=.68 if j else 1.,alpha=.78 if j else 1.)
            name=f'{look.key}_strike_{side[0]}{kind}'
            parts.append(Part(name,bone,zmap[bone]+2.1,els,'Local strike energy',name+'_vis',0,feature=look.feature))
    return parts


def animate(compiled,doc,look):
    channels={p.get('opacity_channel') for p in doc.get('parts',[])}
    for name,clip in compiled.items():
        active=LIMBS.get(name,())
        if name.startswith('smash_charge'):
            active=LIMBS['smash_'+name.removeprefix('smash_charge_')] if name!='smash_charge' else LIMBS['smash_forward']
            keys=[[0,.46,'linear'],[.5,.85,'linear'],[1,.46,'linear']]
        elif name in CLOCKS:
            a,b,n=CLOCKS[name];keys=[[0,0,'linear'],[max(0,(a-3)/n),.22,'linear'],[a/n,1,'linear'],[b/n,.80,'linear'],[min(1,(b+5)/n),0,'linear'],[1,0,'linear']]
        else:continue
        for limb in active:
            channel=f'{look.key}_strike_{limb}_vis'
            if channel in channels:clip['channels'][channel]={'keys':keys}
        if look.gold and 'heart_core_brightness' in channels and active:
            clip['channels']['heart_core_brightness']={'keys':[[t,.62+.38*v,e] for t,v,e in keys]}
    return compiled
