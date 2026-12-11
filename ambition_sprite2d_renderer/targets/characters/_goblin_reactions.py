"""Shared goblin ready poses and damage reactions.

The simulation owns hitstun, launch velocity, and body translation. These
clips change only joint poses. The engine emits impact effects separately.
The generic hit returns to guard; directional
reactions hold a hurt pose until the next simulation state.
"""
from __future__ import annotations

import math

REACTIONS = ('hit', 'hit_high', 'hit_mid', 'hit_low', 'hit_air', 'launch_horizontal')


def ready(M, t, *, heavy=False, spear=False):
    """Keep both soles planted. Shift the torso over the support leg."""
    w = math.tau*t
    s, c = math.sin(w), math.cos(w)
    if heavy:
        return M.S(by=9.0+.65*s, bx=-.7+.6*c, tilt=12+1.5*s,
                   spine=-3+1.5*s, twist=-.28+.12*s, hips=-.2+.08*s,
                   nu=100+3*s, nl=27+2*c, wa=17+2*c, fu=108, fl=75,
                   grip=1., nleg=M.g(13), fleg=M.g(-12), head=-2-2*s,
                   hx=.2, hy=-.3, squint=.23, blink=.75 <= t%1 < .875)
    if spear:
        return M.S(by=7+.6*s, bx=-2+.6*c, tilt=7+1.2*s, spine=-2+1.2*s,
                   twist=-.22+.12*s, hips=-.25, nu=44+3*s, nl=3+2*c,
                   wa=-9+2*c, fu=124+3*s, fl=62+2*c,
                   grip=1.,
                   nleg=M.g(13), fleg=M.g(-12), head=-3+1.5*s,
                   hx=.2, squint=.27, blink=.75 <= t%1 < .875)
    # Keep the blade in front of the chest. The free fist stays near the ribs.
    # An uneven guard and a small head turn give the idle a clear line of action.
    return M.S(by=7.0+1.1*(1-c), bx=-1.6+1.2*s, tilt=13+2*s,
               spine=2+2*s, twist=-.38+.18*s, hips=-.28+.13*c,
               nu=49+5*s, nl=-14+6*c, wa=-43+5*c,
               fu=126-5*s, fl=57+7*s, nleg=M.g(13), fleg=M.g(-11),
               head=-4+2*math.sin(2*w), hx=.7+.6*s,
               squint=.24+.10*(1-c), blink=.75 <= t%1 < .875)


def notice(M, t, *, heavy=False, spear=False):
    """Use a repeating alert pose: this row can start at any phase."""
    w=math.tau*t
    p=ready(M,t,heavy=heavy,spear=spear)
    p.update(by=p['by']-1.5, bx=p['bx']-1., tilt=p['tilt']-6,
             spine=p['spine']-4, head=-9+2*math.sin(w),
             squint=.08, mouth=.25, blink=False)
    if not heavy:
        p.update(nu=35 if spear else 36, nl=-7 if spear else -23,
                 wa=-12 if spear else -46, fu=117, fl=55)
    return p


def keys(M, name, *, heavy=False, spear=False):
    """Use complete keys. No unintentional values carry between poses."""
    S,g,a=M.S,M.g,M.a
    home=ready(M,0.,heavy=heavy,spear=spear)
    def ground(**p):
        q={**home, **p}
        q.update(blink=False)
        return q
    def air(**p):
        q={**M.falling(0.,heavy=heavy,spear=spear), **p}
        q.update(blink=False)
        return q
    def load(q, *, strength=1.):
        # Keep the hammer grip rigid. The arms absorb the impact instead of
        # discarding the hammer. The spear remains in its forward lane.
        q=dict(q)
        if heavy:
            q.update(grip=1., nu=94+8*strength, nl=19-12*strength,
                     wa=12-8*strength, fu=108, fl=75, fz=0.)
        elif spear:
            q.update(nu=54+16*strength,nl=4-12*strength,wa=-12-9*strength,
                     fu=122+13*strength,fl=56+18*strength,fz=0.,grip=1.)
        return q
    if name=='hit':
        # Damage has already occurred when the clip starts. The head recoils
        # first, then the torso and arms absorb it. Feet remain under the hips.
        impact=ground(by=8.5,bx=-3,tilt=-6,spine=-10,twist=-.55,hips=-.3,
                      head=-20,hx=-1.5,hy=-1,nu=39,nl=-10,wa=-33,
                      fu=145,fl=157,squint=.8,mouth=.65)
        snap=ground(by=10,bx=-4,tilt=-9,spine=-12,twist=-.65,hips=-.38,
                    head=-23,hx=-2,hy=-1,nu=24,nl=-15,wa=-46,
                    fu=157,fl=169,squint=1.,mouth=.8)
        catch=ground(by=11,bx=-2.5,tilt=9,spine=2,twist=-.25,head=7,
                     nu=62,nl=-4,wa=-35,fu=110,fl=45,squint=.62,mouth=.25)
        recover=ground(by=8.5,bx=-1.7,tilt=13,spine=2,twist=-.32,head=-2,
                       nu=51,nl=-11,wa=-41,fu=123,fl=56,squint=.32,mouth=.05)
        seq=[impact,snap,catch,recover,home]
    elif name=='hit_high':
        # Chin and chest snap back. The knees absorb the blow while the
        # unarmed hand opens the silhouette behind the shoulder.
        impact=ground(by=9,bx=-3,tilt=-7,spine=-12,twist=-.55,hips=-.35,
                      head=-26,hx=-1.8,nu=35,nl=-13,wa=-38,fu=150,fl=158,
                      squint=1.,mouth=.7)
        snap=ground(by=10,bx=-5,tilt=-17,spine=-17,twist=-.72,hips=-.45,
                    head=-38,hx=-2.7,hy=-1,nu=17,nl=-10,wa=-42,
                    fu=167,fl=170,squint=1.,mouth=1.)
        hold=ground(by=10,bx=-4,tilt=-12,spine=-12,twist=-.45,hips=-.3,
                    head=-27,hx=-1.7,nu=30,nl=-9,wa=-32,fu=151,fl=150,
                    squint=.78,mouth=.55)
        seq=[impact,snap,hold,hold,hold]
    elif name=='hit_mid':
        # Fold at the waist without pitching the whole collision body. A
        # heavier recoil widens the stance and holds the staggered posture.
        impact=ground(by=11,bx=-3,tilt=24,spine=12,twist=.45,hips=-.28,
                      head=18,hx=-.6,nu=83,nl=5,wa=-28,fu=91,fl=25,
                      nleg=g(14),fleg=g(-12),squint=.94,mouth=.7)
        snap=ground(by=15,bx=-5,tilt=37,spine=20,twist=.68,hips=-.5,
                    head=28,hx=-1,nu=99,nl=10,wa=-25,fu=85,fl=8,fz=.65,
                    nleg=g(16),fleg=g(-14),squint=1.,mouth=1.)
        hold=ground(by=13,bx=-4,tilt=28,spine=14,twist=.48,hips=-.4,
                    head=20,nu=89,nl=13,wa=-17,fu=101,fl=27,fz=.5,
                    nleg=g(16),fleg=g(-14),squint=.88,mouth=.5)
        seq=[impact,snap,hold,hold,hold]
    elif name=='hit_low':
        # One knee gives. The other foot stays planted and the free arm
        # moves out to balance the body. No root hop is baked into the clip.
        impact=ground(by=12,bx=-2,tilt=16,spine=8,twist=-.28,head=7,
                      nu=48,nl=-12,wa=-35,fu=158,fl=162,
                      nleg=g(8,6),fleg=g(-10),squint=.55,mouth=.8)
        snap=ground(by=15,bx=-3,tilt=25,spine=14,twist=-.55,hips=-.3,
                    head=8,nu=49,nl=10,wa=-9,fu=168,fl=174,
                    nleg=g(9,11),fleg=g(-10),squint=.9,mouth=1.)
        hold=ground(by=14,bx=-3,tilt=20,spine=9,twist=-.38,hips=-.2,
                    head=5,nu=52,nl=5,wa=-19,fu=153,fl=155,
                    nleg=g(11,7),fleg=g(-10),squint=.7,mouth=.5)
        seq=[impact,snap,hold,hold,hold]
    elif name=='hit_air':
        # The hips and head fold toward the hit, then the legs open a little.
        # Both feet are angle-mode, so there is no false ground constraint.
        impact=air(by=2,bx=-2,tilt=16,spine=10,twist=.4,head=12,
                   nu=76,nl=3,wa=-26,fu=100,fl=37,nleg=a(8,126),fleg=a(62,148),
                   squint=.9,mouth=.7)
        snap=air(by=3,bx=-3,tilt=29,spine=19,twist=.62,head=26,
                 nu=99,nl=9,wa=-19,fu=85,fl=14,nleg=a(-22,137),fleg=a(39,155),
                 squint=1.,mouth=1.)
        hold=air(by=2,bx=-2,tilt=18,spine=10,twist=.36,head=16,
                 nu=79,nl=15,wa=-16,fu=113,fl=61,nleg=a(12,117),fleg=a(82,146),
                 squint=.78,mouth=.55)
        seq=[impact,snap,hold,hold,hold]
    elif name=='launch_horizontal':
        # Backward flight. The chest and pelvis rotate, while the limbs
        # trail toward the source of the hit. Physics supplies travel.
        impact=air(by=3,bx=-3,tilt=25,spine=14,twist=.6,head=22,
                   nu=88,nl=5,wa=-23,fu=95,fl=30,nleg=a(-10,131),fleg=a(42,149),
                   squint=1.,mouth=.9)
        extend=air(by=0,bx=-3,spin=30,tilt=8,spine=3,twist=.35,head=-7,
                   nu=54,nl=25,wa=10,fu=14,fl=-15,nleg=a(8,38),fleg=a(37,72),
                   squint=.9,mouth=.8)
        hold=air(by=0,bx=-3,spin=38,tilt=4,spine=2,twist=.25,head=-12,
                 nu=59,nl=31,wa=13,fu=19,fl=-6,nleg=a(14,48),fleg=a(46,80),
                 squint=.75,mouth=.65)
        seq=[impact,extend,hold,hold,hold]
    else:
        raise ValueError(name)
    if heavy or spear:
        # Brutes keep their mass centered; spearmen protect the shaft lane.
        # Reduce high-recoil arm motion without changing the legs' contacts.
        seq=[load(p,strength=(1. if i==1 else .55)) for i,p in enumerate(seq)]
        if name=='hit': seq[-1]=home
        if heavy:
            for i,p in enumerate(seq):
                if name=='hit' and i==4:continue
                p['spine']*=.72
                p['tilt']*=.84
                p['bx']*=.75
    return [(i/4,p) for i,p in enumerate(seq)]


def clip(M,name,**kwargs):
    # Existing reaction clocks remain unchanged, including 5-frame hitstun
    # and 7-frame horizontal launch. Only the authored poses change.
    return M.keyed(keys(M,name,**kwargs))
