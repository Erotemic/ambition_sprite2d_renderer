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
        # Drive out of the same run that brought the goblin into range.
        # Carry the blade behind the hips, chamber it above the shoulder,
        # then cut through the forward lane into a short rising follow-through.
        start=M.gait(.0,'run')
        load=grounded(by=10,bx=-3,tilt=28,spine=8,twist=-.7,hips=-.45,
                      nu=190,nl=218,wa=209,fu=60,fl=-6,
                      nleg=g(12,4),fleg=g(-12),fheel=19,head=-2,squint=.45)
        drive=grounded(by=8,bx=-1,tilt=32,spine=13,twist=-.5,hips=.2,
                       nu=265,nl=247,wa=245,fu=120,fl=60,
                       nleg=g(16),fleg=g(-12),fheel=24,head=2,mouth=.35)
        hit=grounded(by=7,bx=-3,tilt=26,spine=13,twist=.8,hips=.55,
                     nu=368,nl=349,wa=353,fu=152,fl=124,
                     nleg=g(18),fleg=g(-12),fheel=23,head=3,mouth=.8,
                     fx__trail=1.,ease='in')
        release=grounded(by=8,bx=-2,tilt=22,spine=10,twist=.75,hips=.45,
                         nu=338,nl=318,wa=308,fu=150,fl=103,
                         nleg=g(15),fleg=g(-4,4),head=-3,mouth=.6,fx__trail=.55)
        catch=grounded(by=9,bx=0,tilt=17,spine=5,twist=.2,
                       nu=398,nl=332,wa=298,fu=112,fl=65,
                       nleg=g(8),fleg=g(-6,5),head=-4)
        # Lift the sword back over the shoulder, not around the floor.
        # Equivalent upper angles keep the intended continuous swing arc.
        back=grounded(by=8,bx=-1,tilt=18,spine=5,twist=-.28,
                      nu=260,nl=221,wa=194,fu=98,fl=51,
                      nleg=g(12),fleg=g(-10),head=-2)
        restart=M.gait(0.,'run')
        # End ready to resume the run, not forced idle.
        return [key(i,p) for i,p in [(0,start),(2,load),(3,drive),(first,hit),
                                    (end-1,release),(7,catch),(9,back),(n-1,restart)]]
    if name=='retreating_slash':
        # Threaten the forward lane while loading the *rear* foot, rather
        # than reverse a forward attack or mirror its weapon.
        load=grounded(by=9,bx=-3,tilt=-10,spine=-8,twist=-.7,hips=-.3,
                      nu=-50,nl=-102,wa=-112,fu=91,fl=42,
                      nleg=g(12),fleg=g(-12),nheel=10,head=-6,squint=.45)
        hit=grounded(by=9,bx=-5,tilt=-3,spine=7,twist=.72,hips=-.4,
                     nu=9,nl=-6,wa=3,fu=142,fl=96,
                     nleg=g(12),fleg=g(-12),nheel=15,head=3,mouth=.65,fx__trail=1.)
        release=grounded(by=10,bx=-5,tilt=-8,spine=6,twist=.5,hips=-.3,
                         nu=32,nl=26,wa=42,fu=128,fl=85,
                         nleg=g(10,4),fleg=g(-12),head=6,mouth=.35,fx__trail=.4)
        step=grounded(by=10,bx=-4,tilt=-16,spine=-7,twist=-.25,
                      nu=54,nl=-6,wa=-29,fu=102,fl=43,
                      nleg=g(12),fleg=g(-13,5),head=-7)
        return [key(i,p) for i,p in [(0,home),(2,load),(first,hit),(end-1,release),
                                    (7,step),(n-1,home)]]
    if name=='aerial_thrust':
        # Chamber at the waist, lead with the knee, extend the thrust while
        # the free arm and rear leg counterbalance. Keep the point in a lane.
        start=M.falling(0.,spear=spear)
        load=air(by=3,bx=-3,tilt=-6,spine=-10,twist=-.75,hips=-.45,
                 nu=116,nl=-12,wa=-8,fu=103,fl=38,
                 nleg=a(5,130),fleg=a(68,150),head=-3,squint=.45)
        strike=air(by=1,bx=-5,tilt=19,spine=9,twist=.75,hips=.5,
                   nu=5,nl=-9,wa=-5,fu=156,fl=130,
                   nleg=a(25,100),fleg=a(130,158),head=4,mouth=.75)
        extend={**strike,'nu':9,'nl':-5,'wa':0,'tilt':22,'mouth':.45}
        retract=air(by=2,bx=-2,tilt=8,spine=0,twist=.1,
                    nu=76,nl=-8,wa=-15,fu=133,fl=85,
                    nleg=a(18,120),fleg=a(90,145),head=1)
        return [key(i,p) for i,p in [(0,start),(first-1,load),(first,strike),(end-1,extend),
                                    (9,retract),(n-1,start)]]
    if name=='jumping_overhead':
        # In-air part of a jumping chop. Jump-squat and takeoff are already
        # separate locomotion clips; do not squat again after liftoff.
        start=M.locomotion_keys('jump',heavy=heavy,home=home)[0][1]
        load=air(by=1,bx=-2,tilt=-13,spine=-12,twist=-.9,hips=-.45,
                 nu=-93,nl=-125,wa=-160,fu=86,fl=32,
                 nleg=a(40,141),fleg=a(96,146),head=-5,mouth=.3)
        raised=air(by=2,bx=-3,tilt=-8,spine=-10,twist=-.8,hips=-.4,
                   nu=-102,nl=-131,wa=-162,fu=72,fl=-8,
                   nleg=a(23,135),fleg=a(105,149),head=2,mouth=.45)
        hit=air(by=4,bx=-3,tilt=26,spine=13,twist=.82,hips=.5,
                nu=27,nl=38,wa=50,fu=150,fl=113,
                nleg=a(35,102),fleg=a(115,153),head=15,mouth=.85,fx__trail=.8,ease='in')
        release=air(by=6,bx=-1,tilt=30,spine=12,twist=.65,hips=.45,
                    nu=43,nl=65,wa=83,fu=148,fl=105,
                    nleg=a(48,98),fleg=a(107,137),head=18,mouth=.6,fx__trail=.4)
        if heavy:
            # More deliberate carry and a less extended hammer head arc.
            load.update(nu=-110,nl=-129,wa=-156)
            raised.update(nu=-106,nl=-122,wa=-149)
            hit.update(nu=25,nl=42,wa=54,grip=1.)
            release.update(nu=48,nl=63,wa=76,grip=1.)
        return [key(i,p) for i,p in [(0,start),(3,load),(first-1,raised),(first,hit),
                                    (end-1,release),(n-1,M.falling(0.,heavy=heavy))]]
    if name=='landing_strike':
        # Starts on contact with the floor. Unlike air_land (a non-damaging
        # landing lag pose), this is an optional actual ground attack.
        entry=grounded(by=10,bx=-2,tilt=-4,spine=-7,twist=-.65,
                       nu=-70,nl=-102,wa=-142,fu=99,fl=32,
                       nleg=g(10),fleg=g(-10),head=-4,mouth=.3)
        hit=grounded(by=15,bx=-1,tilt=32,spine=14,twist=.8,hips=.45,
                     nu=26,nl=16,wa=34,fu=130,fl=92,
                     nleg=g(14),fleg=g(-11),head=12,mouth=.85,
                     fx__trail=.85,fx__dust=.8,ease='in')
        settle=grounded(by=13,bx=-1,tilt=28,spine=10,twist=.45,hips=.25,
                        nu=34,nl=12,wa=35,fu=126,fl=90,
                        nleg=g(14),fleg=g(-11),head=17,mouth=.45,fx__dust=.5)
        if heavy:
            entry.update(nu=-74,nl=-103,wa=-136)
            hit.update(by=12,nu=34,nl=20,wa=27)
            settle.update(by=13,nu=36,nl=18,wa=27)
        recover=grounded(by=11,bx=0,tilt=15,spine=4,twist=.15,
                         nu=76 if heavy else 60,nl=24 if heavy else 30,wa=21 if heavy else -5,
                         fu=111,fl=72,nleg=g(12),fleg=g(-11),head=6)
        return [key(i,p) for i,p in [(0,entry),(first,hit),(end-1,settle),(7,recover),(n-1,home)]]
    raise ValueError(name)


def candidate(M,name,**kwargs):
    # Keys are already on the authored frame clock, avoiding re-snapping.
    return M.keyed(keys(M,name,**kwargs))


def forward_air(M):
    """The selected eight-frame overhead aerial, not the thrust candidate."""
    base=keys(M,'jumping_overhead')
    # Preserve existing fighter contact frame 3. 4 is follow-through only.
    start=M.falling(0.)
    return M.keyed([(0.,start),(2/7,base[2][1]),(3/7,base[3][1]),
                    (4/7,base[4][1]),(1.,start)])
