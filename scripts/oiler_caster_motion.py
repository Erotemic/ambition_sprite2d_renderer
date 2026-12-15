"""Oiler's caster motion. Use the move clock for key contact and release frames.

The body poses do not contain detached tools or projectiles. A cast points at
its authored effect position; a hit need not come from the hand itself.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import re

from ambition_sprite2d_renderer.core.equivalence import parse_ron
from oiler_fighter_vocabulary import Arm, Foot, Key, Leg, PoseSolver, Row, tween

MOVESET = Path(__file__).resolve().parents[3] / 'game/ambition_content/assets/data/movesets/oiler.ron'
K = Key
READY = K(torso=3, head=-2, near=Arm(58,.65), far=Arm(83,.78), nf=Foot(3), ff=Foot(-3))


@lru_cache(maxsize=1)
def moves():
    text = re.sub(r'//[^\n]*', '', MOVESET.read_text()).replace('r#', '')
    entries = parse_ron(text)['entities']
    return {m['clip']['clip']: m for e in entries if e['id']=='npc_oiler'
            for m in e['contracts']['moveset']['moves']}


def _event(move, kind, name=None):
    events = [e for e in move['events'] if e['kind']['__variant__']==kind]
    if name is not None:
        def named(e):
            data = e['kind']['__data__']
            if isinstance(data,dict):data=[data]
            return isinstance(data,list) and any(isinstance(v,dict) and
                name in (v.get('effect'), v.get('key')) for v in data)
        events = [e for e in events if named(e)]
    if len(events)!=1:
        raise ValueError(f"{move['id']}: expected one {kind} {name}, found {len(events)}")
    return events[0]['at_s']


def _frames(move, n, wind, contacts, extra=(), *, charge=None, end=READY):
    """Map move seconds to the frame displayed at that time.

    Last contact wins if a later live window shares the same sprite frame.
    Explicit release beats take precedence over intermediate motion beats.
    """
    dur=move['duration_s']
    def index(sec):return min(n-1,max(0,int(sec/dur*n+1e-7)))
    fixed={0:wind,n-1:end}
    for sec,pose in extra:fixed[index(sec)]=pose
    live=[w for w in move['windows'] if w['tag']=='Active']
    if len(contacts)!=len(live):raise ValueError(move['id']+' active windows changed')
    for w,pose in zip(live,contacts):
        for i in range(n):
            if i/n < w['end_s']/dur and (i+1)/n > w['start_s']/dur:
                fixed[i]=pose
    if charge is not None:
        sec=move['move_charge']['hold_at_s']; fixed[index(sec)]=charge
    ordered=sorted(fixed)
    poses=[]
    for i in range(n):
        if i in fixed: poses.append(fixed[i]);continue
        lo=max(k for k in ordered if k<i); hi=min(k for k in ordered if k>i)
        u=(i-lo)/(hi-lo);poses.append(tween(fixed[lo],fixed[hi],u*u*(3-2*u)))
    return poses


def caster_clips(doc, counts):
    solver=PoseSolver(doc); table=moves(); out={}; plants={}
    def add(row,wind,contacts,extra=(),*,charge=None,end=READY,face='stern',plant=None):
        n,ms=counts[row]; m=table[row]
        poses=_frames(m,n,wind,contacts,extra,charge=charge,end=end)
        out[row]=(solver.clip(Row(poses,ms,face=face,plant=plant)),face)
        if plant:plants[row]=plant
    # Slide rule: one hand locates the target, the other runs the rule out.
    extend=K(torso=10,head=-5,x=2,near=Arm(0,.99),far=Arm(35,.85),nf=Foot(8),ff=Foot(-6))
    add('attack_side',K(torso=-5,head=3,x=-2,near=Arm(74,.50),far=Arm(6,.85),nf=Foot(5),ff=Foot(-4)),[extend],[(.24, K(torso=7,near=Arm(12,.82),far=Arm(58,.62),nf=Foot(7),ff=Foot(-5)))],plant='each')
    # Open a vent above his head, then lower the hand as steam disperses.
    add('attack_up',K(torso=6,head=-4,y=3,near=Arm(66,.58),far=Arm(30,.63)),
        [K(torso=-10,head=-9,y=-1,near=Arm(-85,.99),far=Arm(-33,.77),nf=Foot(3),ff=Foot(-3))],
        [(.29,K(torso=-4,head=-5,near=Arm(-65,.82),far=Arm(60,.75)))],plant='each')
    # Oil at the floor: aim at the low release rather than an upright punch.
    add('attack_down',K(torso=10,head=5,y=4,near=Arm(98,.65),far=Arm(40,.65)),
        [K(torso=26,head=9,x=3,y=12,near=Arm(63,.99),far=Arm(140,.82),nf=Foot(9),ff=Foot(-8))],
        [(.23,K(torso=19,head=5,y=8,near=Arm(66,.82),far=Arm(91,.76),nf=Foot(7),ff=Foot(-5)))],plant='each')
    # Euler's identity: trace an arc above the target, then complete it low.
    trace1=K(torso=-5,head=-6,y=2,near=Arm(-47,.97),far=Arm(8,.88),nf=Foot(7),ff=Foot(-7))
    trace2=K(torso=1,head=-2,x=1,near=Arm(-12,.99),far=Arm(39,.86),nf=Foot(7),ff=Foot(-7))
    release=K(torso=15,head=-5,x=4,y=1,near=Arm(8,.99),far=Arm(26,.97),nf=Foot(10),ff=Foot(-8))
    add('smash_forward',K(torso=-7,head=-3,x=-2,y=3,near=Arm(-65,.72),far=Arm(9,.7),nf=Foot(5),ff=Foot(-7)),
        [trace1,trace2,release],[(.13,K(torso=-9,head=-8,x=-2,y=3,near=Arm(-83,.88),far=Arm(0,.86),nf=Foot(6),ff=Foot(-7))),(.51,K(torso=9,head=-3,x=2,near=Arm(33,.87),far=Arm(48,.8),nf=Foot(8),ff=Foot(-6)))],plant='each')
    # Governor: the hands turn outward around the spinning overhead mechanism.
    add('smash_up',K(torso=4,head=-7,y=5,near=Arm(40,.55),far=Arm(73,.65),nf=Foot(4),ff=Foot(-4)),
        [K(torso=-3,head=-14,y=1,near=Arm(-42,.89),far=Arm(-128,.88)),
         K(torso=-7,head=-13,near=Arm(-64,.94),far=Arm(-114,.94)),
         K(torso=-11,head=-15,y=-3,near=Arm(-91,.99),far=Arm(-83,.99),nf=Foot(5),ff=Foot(-5))],
        [(.12,K(torso=-4,head=-10,near=Arm(-30,.77),far=Arm(-145,.77))),(.47,K(torso=-4,head=-6,near=Arm(-30,.9),far=Arm(-148,.88)))],plant='each')
    # Seven bridges: mark both sides of the floor in one low pose.
    low=K(torso=15,head=8,y=12,near=Arm(39,.99),far=Arm(143,.99),nf=Foot(10),ff=Foot(-10))
    add('smash_down',K(torso=-5,head=4,y=3,near=Arm(-48,.72),far=Arm(-128,.72),nf=Foot(6),ff=Foot(-6)),[low],
        [(.31,K(torso=16,head=6,y=10,near=Arm(25,.86),far=Arm(151,.86),nf=Foot(10),ff=Foot(-10))),(.50,K(torso=6,head=3,y=4,near=Arm(69,.78),far=Arm(112,.78),nf=Foot(6),ff=Foot(-6)))],plant='each')
    # Cog toss: the hand presents a small object, then flicks it outward.
    m=table['special']; release_at=_event(m,'Effect','smash.seeker')
    cup=K(torso=-2,head=7,x=-1,near=Arm(-22,.58),far=Arm(68,.67),nf=Foot(4),ff=Foot(-4))
    flick=K(torso=9,head=-3,x=2,near=Arm(-13,.99),far=Arm(94,.8),nf=Foot(6),ff=Foot(-5))
    add('special',cup,[],[(release_at*.60,K(torso=-5,head=2,near=Arm(-53,.76),far=Arm(76,.65),nf=Foot(4),ff=Foot(-4))), (release_at,flick),(release_at+.11,K(torso=4,head=-2,near=Arm(-24,.81),far=Arm(92,.82)))],face='thinking')
    # Pressure Burst: hold a valve gesture at the actual charge freeze point.
    m=table['special_side']; vent=_event(m,'Vfx','pressure_vent');
    held=K(torso=-5,head=5,x=-2,y=3,near=Arm(48,.50),far=Arm(-16,.85),nf=Foot(8),ff=Foot(-8))
    aim=K(torso=2,head=-4,x=1,y=2,near=Arm(1,.96),far=Arm(51,.63),nf=Foot(8),ff=Foot(-8))
    burst=K(torso=-7,head=-3,x=-3,y=3,near=Arm(-8,.99),far=Arm(104,.92),nf=Foot(8),ff=Foot(-8))
    add('special_side',held,[burst],[(.22,held),(vent,aim),(.56,K(torso=-3,head=-1,near=Arm(17,.8),far=Arm(94,.76),nf=Foot(8),ff=Foot(-8)))],charge=held,face='thinking')
    # Geyser: brace, launch on the impulse, ride, then settle in freefall.
    m=table['special_up']; launch=_event(m,'Impulse');
    ascend=K(torso=-5,head=-9,y=-1,near=Arm(-76,.96),far=Arm(-126,.94),nf=Leg(82,.91,12),ff=Leg(106,.94,16))
    ride=K(torso=1,head=-8,near=Arm(-35,.9),far=Arm(-143,.9),nf=Leg(72,.8,6),ff=Leg(106,.86,16))
    fall=K(torso=8,head=3,near=Arm(25,.83),far=Arm(147,.86),nf=Leg(65,.74,8),ff=Leg(103,.76,20))
    add('special_up',K(torso=17,head=8,y=10,near=Arm(70,.91),far=Arm(113,.91),nf=Foot(6),ff=Foot(-6)),[ascend],
        [(launch+.24,ride),(launch+.48,ride),(.88,fall)],end=fall,face='surprised')
    # Max Power: pressure builds in a crouch before the destination form plays.
    m=table['special_down']; change=_event(m,'Effect','smash.change_form');
    brace=K(torso=12,head=8,y=10,near=Arm(75,.45),far=Arm(108,.45),nf=Foot(7),ff=Foot(-7))
    open_=K(torso=-12,head=-14,y=-2,near=Arm(-31,.99),far=Arm(-146,.99),nf=Foot(8),ff=Foot(-8))
    add('special_down',brace,[],[(.11,brace),(.23,K(torso=-2,head=-6,y=3,near=Arm(20,.77),far=Arm(160,.77),nf=Foot(8),ff=Foot(-8))),(change,open_)],end=open_,face='stern',plant='each')
    return out,plants
