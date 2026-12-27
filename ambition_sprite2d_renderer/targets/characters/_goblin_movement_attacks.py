"""Movement-derived attack choreography on the existing goblin pose rig.

These are authored animation candidates, not new simulation moves. The root
is stationary; a running cut requires forward travel, a retreating slash
requires backward travel, and aerial/landing attacks require corresponding
simulation states. The caller owns those decisions, collisions and velocity.
Each candidate has an explicit contact interval in _goblin_motion.py.
"""
from __future__ import annotations

from ._goblin_motion import MOVEMENT_ATTACKS


def keys(M, name, *, heavy=False, spear=False, home=None):
    """Complete keys on integer frame indices, reusing shared gait and IK."""
    S,g,a=M.S,M.g,M.a
    home=S() if home is None else dict(home)
    n,_,first,end=MOVEMENT_ATTACKS[name]
    def key(i,p):return (i/(n-1),p)
    def air(**fields):
        # The physics already places the body in the air. No invented root
        # arc or changes to the actual position, collision or acceleration.
        p=S(by=1.,tilt=7.,spine=3.,head=5.,nleg=a(24,116),fleg=a(77,145),
            nu=34,nl=-9,wa=-37,fu=133,fl=87)
        p.update(fields)
        if heavy:p.update(grip=1.)
        return p
    def grounded(**fields):
        p=S(**fields)
        if heavy:p.update(grip=1.)
        return p
    if name=='running_cut':
        # Keep the same entry stride. The rear toe drives, the leading foot
        # reaches and catches the cut, and the rear foot comes through.
        start=M.gait(0.,'run')
        load=grounded(by=10.5,bx=-1.5,tilt=24,spine=5,twist=-.85,hips=-.6,
                      nu=184,nl=209,wa=194,fu=64,fl=-15,
                      nleg=g(12,6),fleg=g(-11),fheel=17,head=-3,squint=.52)
        drive=grounded(by=9,bx=-1,tilt=29,spine=10,twist=-.72,hips=-.15,
                       nu=263,nl=232,wa=234,fu=105,fl=42,
                       nleg=g(17,2),fleg=g(-12),fheel=25,head=-2,mouth=.3)
        hit=grounded(by=7.5,bx=-2,tilt=30,spine=15,twist=.9,hips=.58,
                     nu=365,nl=364,wa=348,fu=155,fl=127,
                     nleg=g(19),fleg=g(-13),fheel=24,head=4,mouth=.8,
                     fx__trail=1.,ease='in')
        release=grounded(by=10,bx=0,tilt=27,spine=14,twist=.8,hips=.48,
                         nu=382,nl=372,wa=373,fu=146,fl=112,
                         nleg=g(15),fleg=g(-6,5),head=7,mouth=.45,fx__trail=.62)
        catch=grounded(by=10,bx=-1,tilt=19,spine=6,twist=.25,
                       nu=345,nl=285,wa=270,fu=111,fl=45,
                       nleg=g(5),fleg=g(7,6),head=4)
        # Fold the elbow and carry the blade back above the shoulder,
        # clear of the floor as the rear foot comes through.
        back=grounded(by=9,bx=0,tilt=24,spine=8,twist=-.16,
                      nu=220,nl=231,wa=221,fu=66,fl=-8,
                      nleg=g(0),fleg=g(9),nheel=12,head=0)
        restart=start
        return [key(i,p) for i,p in [(0,start),(2,load),(3,drive),(first,hit),
                                    (end-1,release),(7,catch),(9,back),(n-1,restart)]]
    if name=='retreating_slash':
        # Lead foot brakes; the hips move back over the other foot while
        # the head and blade keep the opponent in front of the goblin.
        load=grounded(by=8.5,bx=-4,tilt=-12,spine=-9,twist=-.88,hips=-.48,
                      nu=-63,nl=-116,wa=-139,fu=113,fl=65,
                      nleg=g(13),fleg=g(-12),nheel=6,head=-3,squint=.55)
        hit=grounded(by=9,bx=-5,tilt=-9,spine=4,twist=.78,hips=-.55,
                     nu=8,nl=8,wa=-5,fu=151,fl=116,
                     nleg=g(11),fleg=g(-13),nheel=13,head=2,mouth=.68,fx__trail=1.,ease='in')
        release=grounded(by=11,bx=-6,tilt=-12,spine=4,twist=.64,hips=-.4,
                         nu=24,nl=13,wa=24,fu=140,fl=104,
                         nleg=g(8,5),fleg=g(-12),head=5,mouth=.35,fx__trail=.45)
        step=grounded(by=9,bx=-3,tilt=-18,spine=-5,twist=-.22,
                      nu=66,nl=-3,wa=-33,fu=113,fl=62,
                      nleg=g(6),fleg=g(-12,4),head=-4,squint=.25)
        return [key(i,p) for i,p in [(0,home),(2,load),(first,hit),(end-1,release),
                                    (7,step),(n-1,home)]]
    if name=='aerial_thrust':
        # Chamber at the waist, lead with the knee, extend the thrust while
        # the free arm and rear leg counterbalance. Keep the point in a lane.
        start=M.falling(0.,spear=spear)
        load=air(by=3,bx=-4,tilt=-10,spine=-13,twist=-.88,hips=-.55,
                 nu=125,nl=-16,wa=-9,fu=110,fl=40,
                 nleg=a(-17,138),fleg=a(77,155),head=-2,squint=.55)
        strike=air(by=0,bx=-4,tilt=23,spine=12,twist=.82,hips=.6,
                   nu=-3,nl=-3,wa=-4,fu=164,fl=147,
                   nleg=a(5,103),fleg=a(143,167),head=1,mouth=.78,ease='in')
        extend={**strike,'nu':5,'nl':-3,'wa':1,'tilt':25,'spine':14,
                'nleg':a(21,98),'fleg':a(155,171),'mouth':.4,'ease':'lin'}
        retract=air(by=2,bx=-2,tilt=7,spine=-3,twist=.05,
                    nu=88,nl=-7,wa=-17,fu=133,fl=81,
                    nleg=a(30,114),fleg=a(98,141),head=7)
        return [key(i,p) for i,p in [(0,start),(first-1,load),(first,strike),(end-1,extend),
                                    (9,retract),(n-1,start)]]
    if name=='jumping_overhead':
        # In-air part of a jumping chop. Jump-squat and takeoff are already
        # separate locomotion clips; do not squat again after liftoff.
        start=M.locomotion_keys('jump',heavy=heavy,home=home)[0][1]
        load=air(by=0,bx=-2,tilt=-20,spine=-14,twist=-.92,hips=-.5,
                 nu=-105,nl=-141,wa=-168,fu=81,fl=25,
                 nleg=a(18,152),fleg=a(90,156),head=-4,mouth=.22)
        raised=air(by=1,bx=-4,tilt=-13,spine=-12,twist=-.85,hips=-.5,
                   nu=-96,nl=-131,wa=-157,fu=61,fl=-15,
                   nleg=a(-8,140),fleg=a(112,164),head=3,mouth=.43,squint=.45)
        hit=air(by=3,bx=-2,tilt=28,spine=16,twist=.9,hips=.6,
                nu=17,nl=24,wa=39,fu=159,fl=135,
                nleg=a(23,91),fleg=a(123,152),head=12,mouth=.9,fx__trail=.9,ease='in')
        release=air(by=5,bx=-1,tilt=32,spine=14,twist=.74,hips=.5,
                    nu=42,nl=59,wa=75,fu=155,fl=113,
                    nleg=a(65,90),fleg=a(105,126),head=17,mouth=.5,fx__trail=.55)
        if heavy:
            # The hammer takes longer to lift. The arms keep a common
            # grip, while the legs open from the tuck into the strike.
            load.update(nu=-113,nl=-132,wa=-157,nleg=a(29,149),fleg=a(104,162))
            raised.update(nu=-104,nl=-128,wa=-151,nleg=a(13,148),fleg=a(115,162))
            hit.update(nu=21,nl=35,wa=48,grip=1.)
            release.update(nu=49,nl=60,wa=72,grip=1.)
        recover=air(by=3,bx=-1,tilt=17,spine=4,twist=.18,
                    nu=82 if heavy else 68,nl=21,wa=22 if heavy else -12,
                    fu=128,fl=91,nleg=a(42,91),fleg=a(96,139),head=12)
        return [key(i,p) for i,p in [(0,start),(3,load),(first-1,raised),(first,hit),
                                    (end-1,release),(9,recover),(n-1,M.falling(0.,heavy=heavy))]]
    if name=='landing_strike':
        # Starts on contact with the floor. Unlike air_land (a non-damaging
        # landing lag pose), this is an optional actual ground attack.
        entry=grounded(by=8,bx=-3,tilt=-8,spine=-10,twist=-.8,
                       nu=-75,nl=-110,wa=-147,fu=100,fl=30,
                       nleg=g(12),fleg=g(-12),head=-2,mouth=.3)
        hit=grounded(by=15,bx=-1,tilt=35,spine=17,twist=.9,hips=.5,
                     nu=21,nl=14,wa=30,fu=148,fl=108,
                     nleg=g(15),fleg=g(-13),head=12,mouth=.85,
                     fx__trail=.9,fx__dust=.8,ease='in')
        settle=grounded(by=16,bx=0,tilt=29,spine=12,twist=.6,hips=.3,
                        nu=31,nl=7,wa=29,fu=132,fl=91,
                        nleg=g(15),fleg=g(-13),head=16,mouth=.45,fx__dust=.42)
        if heavy:
            entry.update(nu=-78,nl=-109,wa=-138)
            hit.update(by=12,nu=34,nl=18,wa=26)
            settle.update(by=14,nu=36,nl=16,wa=25)
        recover=grounded(by=12 if heavy else 10,bx=-1,tilt=16,spine=5,twist=.12,
                         nu=79 if heavy else 61,nl=20 if heavy else 17,wa=17 if heavy else -18,
                         fu=113,fl=73,nleg=g(12),fleg=g(-11),head=5,squint=.35)
        return [key(i,p) for i,p in [(0,entry),(first,hit),(end-1,settle),(7,recover),(n-1,home)]]
    raise ValueError(name)


def candidate(M,name,**kwargs):
    # Keys are already on the authored frame clock, avoiding re-snapping.
    return M.keyed(keys(M,name,**kwargs))


def forward_air(M):
    """The eight-frame overhead chop."""
    base = keys(M, 'jumping_overhead')
    start = M.falling(0.)
    raised = base[2][1]
    high_cut = {**base[3][1], 'tilt': 13, 'spine': 6, 'twist': .65,
                'nu': -28, 'nl': -16, 'wa': -18, 'head': 3}
    return M.keyed([(0., start), (1/7, raised), (2/7, high_cut),
                    (3/7, base[3][1]), (4/7, base[4][1]), (1., start)])
