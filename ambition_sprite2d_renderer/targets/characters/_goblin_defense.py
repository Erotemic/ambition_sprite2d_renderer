"""Defense and counterattack poses for the goblin family.

The simulation owns defense windows, invulnerability, contact effects and
body travel. A parry pose never supplies a damage volume. The riposte is a
separate attack with its own authored contact interval.
"""
from __future__ import annotations

import math

from ._goblin_motion import DEFENSE_ROWS, COUNTER_ATTACKS

EXISTING = ('block', 'shield_raise', 'shield_release', 'shield_hit', 'parry',
            'spot_dodge', 'air_dodge')
CANDIDATES = tuple(name for name, _, _ in DEFENSE_ROWS) + tuple(COUNTER_ATTACKS)
PASSIVE = frozenset(EXISTING + tuple(name for name, _, _ in DEFENSE_ROWS))


def guard(M, *, heavy=False, spear=False):
    """Brace behind the weapon with the head above the hands."""
    q = M.S(by=9., bx=-2., tilt=3., spine=-5., twist=-.44, hips=-.25,
            nleg=M.g(14), fleg=M.g(-12), nu=20, nl=14, wa=-48,
            fu=107, fl=38, head=-5, squint=.38)
    if spear:
        q.update(by=8., nu=63, nl=-17, wa=-22, fu=122, fl=51)
    if heavy:
        q.update(by=11., nu=68, nl=4, wa=-12, fu=108, fl=75, grip=1.)
    return q


def block(M, t, *, heavy=False, spear=False):
    p = guard(M, heavy=heavy, spear=spear)
    p['by'] += .55*math.sin(math.tau*t)
    p['fx.shield'] = .94 + .06*math.sin(2*math.tau*t)
    return p


def keys(M, name, *, heavy=False, spear=False):
    """Complete keys: no values carry over from the previous action."""
    home = M.REACTIONS.ready(M, 0., heavy=heavy, spear=spear)
    raised = guard(M, heavy=heavy, spear=spear)
    g, a = M.g, M.a

    def pose(base, **fields):
        q = {**base, **fields, 'blink': False}
        if heavy:
            q['grip'] = 1.
        return q

    def shield(p, amount):
        return {**p, 'fx.shield': amount}

    # Keep this a stance transition, without suggesting a successful block.
    if name == 'weapon_guard':
        return [(0., home), (.4, pose(raised, by=raised['by']-1.5, tilt=-4)), (1., raised)]
    if name == 'shield_raise':
        return [(0., home), (.5, shield(raised, .55)), (1., shield(raised, 1.))]
    if name == 'shield_release':
        return [(0., shield(raised, 1.)), (.5, shield(pose(raised, by=raised['by']-2), .28)), (1., home)]
    if name == 'shield_hit':
        # Impact feedback belongs to the engine. Only absorb the load here.
        load = pose(raised, by=raised['by']+3., bx=-5, tilt=-8, spine=-12,
                    head=-12, squint=.9, nleg=g(15), fleg=g(-14))
        return [(0., shield(load, 1.)), (1/3, shield(pose(load, by=load['by']+1.5), 1.)),
                (1., shield(raised, 1.))]
    if name in ('parry', 'weapon_parry'):
        # A short deflection from the guard. No flash or damage on contact:
        # the engine decides whether the defense succeeded.
        load = pose(raised, bx=-3, by=raised['by']+1, spine=-11, twist=-.8,
                    nu=51, nl=9, wa=-52, fu=123, fl=55, head=-6)
        beat = pose(raised, bx=-1, by=raised['by']-1, tilt=13, spine=10, twist=.8,
                    nu=9, nl=-5, wa=-28, fu=151, fl=127, head=3, squint=.8,
                    fheel=10, ease='in')
        recover = pose(raised, bx=-2.5, spine=2, twist=.22, nu=39, nl=5, wa=-48,
                       fu=122, fl=64, head=-2)
        if spear:
            load.update(nu=72,nl=-25,wa=-31)
            beat.update(nu=24,nl=4,wa=12)
            recover.update(nu=55,nl=-10,wa=-13)
        if heavy:
            load.update(nu=105,nl=8,wa=-19)
            beat.update(nu=62,nl=6,wa=5)
            recover.update(nu=79,nl=12,wa=-12)
        return [(0., raised), (.2, load), (.4, beat), (.6, recover), (1., raised)]
    if name == 'spot_dodge':
        duck = pose(raised, by=16, bx=-3, tilt=24, spine=14, twist=.65,
                    nu=75, nl=0, wa=-18, fu=145, fl=130, nleg=g(14), fleg=g(-13),
                    head=13, hy=1.5, squint=.72, ease='out')
        if heavy:duck.update(nu=90,nl=9,wa=-14,by=14)
        if spear:duck.update(nu=81,nl=-10,wa=-17)
        return [(0., home), (.2, duck), (.6, pose(duck, by=duck['by']-1.5)), (1., home)]
    if name == 'air_dodge':
        start = M.falling(0., heavy=heavy, spear=spear)
        tuck = pose(start, by=3, bx=-3, tilt=-11, spine=-8, twist=.65,
                    nleg=a(-12,132), fleg=a(59,154), nu=72, nl=-23, wa=-29,
                    fu=101, fl=44, head=-10, squint=.8, ease='out')
        if heavy:tuck.update(nu=91,nl=8,wa=-8)
        return [(0., start), (.2, tuck), (.6, pose(tuck, tilt=-3, nleg=a(15,117))), (1., start)]
    if name == 'backstep':
        # The rear foot reaches back first; the lead foot pushes and gathers.
        # The movement action supplies backward travel, not this clip.
        load = pose(raised, by=raised['by']+3, bx=0., tilt=10, spine=3,
                    nleg=g(14), fleg=g(-9,5), nheel=14, head=0)
        reach = pose(raised, by=raised['by']+1, bx=-5, tilt=-16, spine=-9,
                     nleg=g(17), fleg=g(-17), nheel=23, head=-2)
        gather = pose(raised, by=raised['by']+3, bx=-4, tilt=-9,
                      nleg=g(7,8), fleg=g(-15), head=-3)
        if heavy:
            reach.update(by=12, nleg=g(14), fleg=g(-15), nheel=12)
            gather.update(by=13,nleg=g(8,5))
        return [(0., home), (2/9,load), (4/9,reach), (6/9,gather), (1.,home)]
    if name == 'feint':
        # Begin a believable windup, stop short of the contact pose and
        # withdraw the weapon. This row must never produce a hit volume.
        chamber = pose(home, by=10, bx=-3, tilt=-7, spine=-12, twist=-.9,
                       nu=-54,nl=-105,wa=-132,fu=120,fl=62,
                       nleg=g(14),fleg=g(-12),head=-5,nheel=7,squint=.56)
        check = pose(home, by=10, bx=-3, tilt=9, spine=5, twist=.22,
                     nu=16,nl=-39,wa=-65,fu=135,fl=76,
                     nleg=g(14),fleg=g(-12),head=0,squint=.65,ease='out')
        if spear:
            chamber.update(nu=124,nl=-15,wa=-6)
            check.update(nu=74,nl=-11,wa=-6)
        if heavy:
            chamber.update(nu=-96,nl=-130,wa=-156,by=7,tilt=-13)
            check.update(nu=-23,nl=-48,wa=-65,by=9,tilt=3)
        return [(0.,home),(3/11,chamber),(5/11,chamber),(7/11,check),(1.,home)]
    if name == 'riposte':
        # The counter is a separate action. Frame 3 begins contact; there
        # is no implied damage or invulnerability during the parry.
        load = pose(raised, by=10,bx=-4,tilt=-6,spine=-8,twist=-.85,
                    nu=66,nl=1,wa=-49,fu=117,fl=59,head=-4,
                    nleg=g(14),fleg=g(-12),nheel=8)
        hit = pose(home, by=8,bx=-1,tilt=24,spine=13,twist=.85,hips=.5,
                   nu=4,nl=-4,wa=-3,fu=155,fl=135,head=3,
                   nleg=g(16),fleg=g(-12),fheel=20,mouth=.65,ease='in')
        release = pose(hit, tilt=27,spine=14,nu=23,nl=10,wa=16,
                       nleg=g(16),fleg=g(-12),fheel=12,mouth=.3)
        withdraw = pose(raised, by=10,bx=-2,tilt=14,spine=3,twist=.2,
                        nu=61,nl=3,wa=-35,fu=116,fl=59,head=2)
        if spear:
            load.update(nu=121,nl=-15,wa=-6)
            hit.update(nu=-4,nl=-3,wa=-4)
            release.update(nu=5,nl=-1,wa=1)
            withdraw.update(nu=92,nl=-9,wa=-9)
        if heavy:
            load.update(nu=109,nl=5,wa=-16,by=11)
            hit.update(nu=32,nl=8,wa=8,by=11,tilt=23)
            release.update(nu=42,nl=12,wa=18,by=12,tilt=25)
            withdraw.update(nu=88,nl=10,wa=-15,by=11)
        return [(0.,raised),(2/11,load),(3/11,hit),(5/11,release),
                (8/11,withdraw),(1.,home)]
    raise ValueError(name)


def clip(M, name, **kwargs):
    if name == 'block':
        return lambda t: block(M, t, **kwargs)
    return M.keyed(keys(M, name, **kwargs))
