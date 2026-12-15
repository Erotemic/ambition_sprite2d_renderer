"""Candidate probability-technique choreography for the two powered forms.

These rows are deliberately unbound from today's melee specials. P1/P3 can
select them when the ranged event / interception window is implemented.
The body and local hand/field cues are authored; the held seed, flight,
branching and ward lifecycle are external presentation, not rig particles.
"""
from ...chargen.motion import Clip, Kit
from . import _mallory_power_fx as fx
import numpy as np

ROWS = ('probability_seed_cast', 'probability_seed_hold',
        'probability_ward_cast', 'probability_field_cast')
# Normalized cast times share the old powered special's move clock.
SEED_HOLD = 16 / 52
SEED_FIRE = 19 / 52
WARD_OPEN = 20 / 57
WARD_CLOSE = 29 / 57
FIELD_OPEN = 20 / 57


def add_moves(fig, lib):
    k = Kit(fig)
    def hand(side, x, y, out=.10, wrist=0):
        return k.hand(side,x,y,out,pole=(.58,.58,-.52),wrist=wrist)
    def pose(weight, drop, lean, right, left, *, head=(0,0), face='determined'):
        return k.braced(front=.27,rear=-.27,weight=weight,drop=drop,lean=lean,
                        rh=hand('right',*right),lh=hand('left',*left),
                        open_right=1.,open_left=1.,relaxed_right=0.,relaxed_left=0.,
                        geometric_arm_depth=1.,head=head,face=face)
    guard = lib['special_neutral'].keys[0][1]
    # Palms face one another with space for ONE nucleus, not two fist orbs.
    cradle = pose(.32,.085,-8,(.55,.47,.10,-25),(.55,.04,.13,30),head=(5,0))
    draw = pose(.27,.10,-11,(.44,.49,.12,-31),(.46,.03,.15,37),head=(8,0))
    aim = pose(.57,.06,6,(.67,.35,.08,-14),(.72,.02,.10,13))
    fire = pose(.88,.06,18,(.96,.20,.08,-7),(.89,.06,.10,9),head=(-4,0))
    recoil = pose(.79,.09,11,(.83,.29,.12,-10),(.60,.07,.15,18))
    lib[ROWS[0]] = Clip(ROWS[0],26,33,False,
        [(0.,guard),(.13,draw),(SEED_HOLD,cradle),((18/52),aim),
         (SEED_FIRE,fire),(24/52,fire),(.63,recoil),(1.,guard)],view='side',category='combat')
    lib[ROWS[1]] = Clip(ROWS[1],12,50,True,
        [(0.,cradle),(.5,pose(.32,.085,-7,(.55,.48,.11,-23),(.55,.025,.13,28),head=(4,0))),
         (1.,cradle)],view='side',category='combat')
    # Ward is a deliberate parry: one open palm presented, other hand close
    # to the chest. A recoil is authored without assuming a reflection hit.
    ward_load = pose(.37,.10,-9,(.18,.16,.21,18),(.15,.39,.16,-10),head=(0,0))
    ward = pose(.48,.075,-3,(.81,.09,.15,-23),(.17,.37,.14,12),head=(-2,0))
    ward_end = pose(.55,.08,3,(.63,.16,.16,-16),(.24,.40,.16,9))
    lib[ROWS[2]] = Clip(ROWS[2],29,33,False,
        [(0.,guard),(.18,ward_load),(WARD_OPEN,ward),(WARD_CLOSE,ward),
         (.68,ward_end),(1.,guard)],view='side',category='combat')
    # Optional field placement is lower, with the hands describing a boundary
    # and both feet remaining planted. It does not imply a collision shape.
    low = pose(.43,.15,19,(.42,.59,.18,-9),(.08,.54,.17,8),head=(13,0))
    plant = pose(.65,.18,22,(.77,.76,.14,15),(.30,.62,.17,-7),head=(16,0))
    lib[ROWS[3]] = Clip(ROWS[3],29,33,False,
        [(0.,guard),(.20,low),(FIELD_OPEN,plant),(.54,plant),(.72,low),(1.,guard)],
        view='side',category='combat')
    return lib


def animate(compiled, doc, look):
    """Reuse V3 limb illumination and V4 field gathering. Never bake a shot.

    The external art can be independently sized and animated by runtime.
    Existing combat rows are untouched. On the cast's held frame, the two
    hands are visible even if a runtime seed hasn't been connected yet.
    """
    available = {p.get('opacity_channel') for p in doc.get('parts',[])}
    def keys(points):
        return [[t,v,'linear'] for t,v in sorted(dict(points).items())]
    for name in ROWS:
        if name not in compiled: continue
        ch = compiled[name]['channels']
        if name == ROWS[0]:
            active = [(0,0),(.12,.23),(SEED_HOLD,.88),(18/52,.95),(SEED_FIRE,.6),(.49,.12),(.64,0),(1,0)]
            release = [(0,0),(SEED_FIRE-.025,0),(SEED_FIRE,1),(.46,.55),(.62,0),(1,0)]
            hands=('rh','lh')
        elif name == ROWS[1]:
            active=[(0,.88),(.25,.96),(.5,.88),(.75,1),(1,.88)]
            release=[(0,0),(1,0)]
            hands=('rh','lh')
        elif name == ROWS[2]:
            active=[(0,0),(.16,.18),(WARD_OPEN,.85),(WARD_CLOSE,.85),(.67,.12),(.83,0),(1,0)]
            # A ward is not a guaranteed hit; no impact flash in the body row.
            release=[(0,0),(1,0)]
            hands=('rh',)
        else:
            active=[(0,0),(.16,.35),(FIELD_OPEN,.85),(.54,.5),(.72,0),(1,0)]
            release=[(0,0),(FIELD_OPEN-.025,0),(FIELD_OPEN,.78),(.48,.32),(.62,0),(1,0)]
            hands=('rh','lh')
        def put(key, pts):
            if key in available: ch[key]={'keys':keys(pts)}
        for limb in hands:
            stem=f'{look.key}_strike_{limb}'
            # Avoid two independent large orbs on a shared-seed cast.
            # Forearm bands and small secondary sparks suggest containment.
            put(stem+'_sheath_vis',[(t,.60*v) for t,v in active])
            put(stem+'_charge_b_vis',[(t,.28*v) for t,v in active])
            put(stem+'_residue_vis',[(t,.58*v) for t,v in release])
        axis='low' if name==ROWS[3] else 'forward'
        put(f'{look.key}_field_{axis}_gather_vis',[(t,.74*v) for t,v in active])
        put(f'{look.key}_field_{axis}_release_vis',[(t,.88*v) for t,v in release])
        # Suppress persistent front loops to make the hands and seed readable.
        for key in [f'{look.key}_rear_glow',f'{look.key}_front_glow',
                    *(f'{look.key}_energy_phase_{i}' for i in range(fx.PHASES))]:
            old=ch.get(key,{}).get('keys')
            if not old: continue
            def sample(seq,t): return float(np.interp(t,[p[0] for p in seq],[p[1] for p in seq]))
            times=sorted({p[0] for p in old}|{t for t,_ in active}|{t for t,_ in release})
            ch[key]={'keys':[[t,sample(old,t)*(1-min(.78,.64*sample(active,t)+.58*sample(release,t))),'linear'] for t in times]}
        if look.gold:
            put('heart_core_brightness',[(t,.63+.37*v) for t,v in active])
    return compiled
