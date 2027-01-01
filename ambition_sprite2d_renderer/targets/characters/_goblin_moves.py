"""The goblin's moveset, as key poses.

``pose(animation, t)`` is the goblin's pose at clip time ``t`` (``i / n`` for
a loop, ``i / (n - 1)`` for a one-shot) as a dict of the generator's pose
fields; ``goblin_side.SideGoblinGenerator`` lays the drawing out from it.
Nothing here draws.

⭐ THE POSE FIELDS, in the goblin's 128-unit frame (y down, the goblin faces
+x, a positive angle turns clockwise on screen):

``x``, ``y``          the whole goblin's offset (``y`` < 0 is up)
``spin``             the whole goblin turned about its body (a forward flip
                     runs positive)
``bx``, ``by``       the body's offset from where it sits on the hips' line
                     (``by`` > 0 squats it down, the legs folding under it)
``tilt``             the body egg's lean (positive: forward)
``spine``            upper body rotation about the pelvis (clockwise)
``twist``, ``hips``   projected chest and pelvic rotation, -1 open, +1 closed
``yaw``, ``head_yaw`` explicit torso and head view, 0 profile, .5 three-quarter, 1 front
``nheel``, ``fheel``  toe-anchored foot rotation in degrees (positive: heel up)
``grip``             0..1 support-hand weight on the weapon or bowstring
``arrow_nocked``     the bow holds an arrow
``bow_pull``         distance from the bow grip to the draw hand
``hx``, ``hy``       the head's offset from its usual perch
``head``             the head's tilt (positive: chin down, forward)
``nu``, ``nl``       the near (weapon) arm's upper / lower WORLD angles
                     (0 forward, 90 hanging, -90 straight up, 180 back)
``fu``, ``fl``       the far arm's
``wa``               the weapon's world angle (it points along it from the
                     fist); ``wpn`` 0 stows it
``fz``               1 draws the far forearm and hand across the front of the chest
                     (the far shoulder stays behind the body)
``nleg``, ``fleg``   a leg: ``("g", x, lift)`` its foot planted at ``x``
                     from the frame's centre line, ``lift`` off the ground
                     (the knee found by IK), or ``("a", upper, lower)``
                     thigh and shin world angles (tucked in the air)
``floor``            above 0 the body lies on the floor, so its weapon stays above it.
                     A planted foot has the same effect
``blink``, ``squint``, ``dead``, ``mouth`` (0 shut .. 1 gaping)
``fx.*``             effect strengths (``trail``, ``spark``, ``dust``,
                     ``shock``, ``speed``, ``shield``, ``hit``, ``stars``,
                     ``zzz``, ``rock``, ``sand``, ``charge``, ``mound``)

A move is a list of ``(t, changes)`` keys (each snapped onto the nearest
drawn frame); each key says only what changes
(``"ease"``: ``io`` smooth, ``out`` fast-then-settle, ``in`` slow-then-snap,
``lin``, ``hold``). Swings are written like Bob's: anticipation, one snapping
frame, a held contact frame, follow-through, recovery. A goblin swings
wilder, recovers faster and cackles while it does it.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Callable, Dict, List, Sequence, Tuple, Union

from ...authoring.surface_gait import sample_step
from ._goblin_motion import GOBLIN_LOOPS, GOBLIN_ROWS
from . import _goblin_reactions as REACTIONS
from . import _goblin_defense as DEFENSE
import sys as _sys

Leg = Tuple[str, float, float]
Value = Union[float, bool, Leg]
Pose = Dict[str, Value]
TAU = math.tau


def g(x: float, lift: float = 0.0) -> Leg:
    return ("g", float(x), float(lift))


def a(upper: float, lower: float) -> Leg:
    return ("a", float(upper), float(lower))


FX = ("trail", "spark", "dust", "shock", "speed", "shield", "hit", "stars", "zzz", "rock", "sand", "charge",
      "mound", "flash")

#: The goblin's fighting stance: hunched over its knees, weapon up and
#: forward, the far fist tucked at its belly.
STANCE: Pose = {
    "x": 0.0, "y": 0.0, "spin": 0.0, "bx": 0.0, "by": 3.0, "tilt": 8.0, "hx": 1.0, "hy": 1.0, "head": 4.0, "fz": 0.0,
    "spine": 0.0, "twist": 0.0, "hips": 0.0, "yaw": 0.0, "head_yaw": 0.0, "turn_mirror": False, "turn_pose": False, "nheel": 0.0, "fheel": 0.0, "grip": 0.0,
    "nu": 22.0, "nl": -8.0, "wa": -38.0, "wpn": 1.0, "fu": 118.0, "fl": 64.0,
    "nleg": g(14.0), "fleg": g(-9.0),
    "blink": False, "squint": 0.12, "dead": False, "mouth": 0.0, "arrow_nocked": False, "floor": 0.0,
    **{f"fx.{k}": 0.0 for k in FX},
}


def S(**over) -> Pose:
    out = dict(STANCE)
    for k, v in over.items():
        out[k.replace("__", ".")] = v
    return out


#: Squatting low.
CROUCH = S(by=12.0, tilt=18.0, head=10.0, hy=3.0, nu=40.0, nl=0.0, wa=-12.0, nleg=g(16.0), fleg=g(-12.0))
#: In the air: knees up.
AIR = S(y=-4.0, by=0.0, tilt=4.0, head=0.0, nleg=a(10.0, 100.0), fleg=a(40.0, 130.0), nu=0.0, nl=-20.0, wa=-50.0,
        fu=150.0, fl=110.0)
#: Flat on its back (head toward -x).
ON_BACK = S(x=6.0, y=20.0, spin=-90.0, by=0.0, tilt=0.0, head=-80.0, hx=0.0, hy=0.0, nu=40.0, nl=30.0, wa=10.0,
            fu=20.0, fl=10.0, nleg=a(-10.0, 0.0), fleg=a(-20.0, -6.0), squint=0.6, mouth=0.6, floor=1.0)
#: Flat on its face (head toward +x).
ON_FRONT = S(x=-8.0, y=6.0, spin=90.0, by=0.0, tilt=0.0, head=70.0, nu=110.0, nl=40.0, wa=10.0, fu=150.0,
             fl=140.0, nleg=a(170.0, 180.0), fleg=a(160.0, 170.0), squint=0.7, mouth=0.4, floor=1.0)
#: Hanging off a ledge up ahead by both hands, weapon in its teeth... in its fist.
HANG = S(x=-6.0, y=8.0, by=0.0, tilt=-6.0, head=-10.0, nu=-70.0, nl=-60.0, wa=-10.0, fu=-80.0, fl=-70.0,
         nleg=a(100.0, 90.0), fleg=a(80.0, 100.0))
#: Guarding behind the weapon, low.
GUARD = S(by=8.0, tilt=-6.0, head=-6.0, nu=-10.0, nl=-70.0, wa=-95.0, fu=150.0, fl=-160.0, squint=0.3,
          nleg=g(15.0), fleg=g(-12.0), **{"fx__shield": 1.0})

EASES: Dict[str, Callable[[float], float]] = {
    "io": lambda u: u * u * (3.0 - 2.0 * u),
    "out": lambda u: 1.0 - (1.0 - u) ** 2.2,
    "in": lambda u: u ** 2.2,
    "lin": lambda u: u,
    "hold": lambda u: 1.0 if u >= 1.0 else 0.0,
}

Key = Tuple[float, Pose]


def _norm(k: Pose) -> Pose:
    return {name.replace("__", "."): v for name, v in k.items()}


def _local_angle(angle: float) -> float:
    """Signed relative joint angle. The upper arm owns the swing arc."""
    return (angle + 180.) % 360. - 180.


def lerp_pose(p: Pose, q: Pose, u: float) -> Pose:
    out: Pose = {}
    for name in set(p) | set(q):
        va, vb = p.get(name, q.get(name)), q.get(name, p.get(name))
        if isinstance(va, tuple) and isinstance(vb, tuple):
            if va[0] == vb[0]:
                out[name] = (va[0],) + tuple(x + (y - x) * u for x, y in zip(va[1:], vb[1:]))
            else:
                # Mixed leg modes blend in the layout, which can place both.
                out[name] = ("mix", va, vb, u)
        elif isinstance(va, (bool, str)) or isinstance(vb, (bool, str)):
            out[name] = vb if u >= 1.0 else va
        else:
            out[name] = float(va) + (float(vb) - float(va)) * u
    # Interpolate the hinge relative to its parent, not two unrelated
    # world angles. Equivalent +/-360 degree keys must not make an elbow
    # or wrist perform a full turn. The authored upper-arm arc is retained.
    for upper, lower in (("nu", "nl"), ("fu", "fl")):
        if all(k in a for a in (p, q) for k in (upper, lower)):
            a = _local_angle(p[lower] - p[upper])
            b = _local_angle(q[lower] - q[upper])
            out[lower] = out[upper] + a + (b-a)*u
    if all(k in a for a in (p,q) for k in ("nl", "wa")):
        a = _local_angle(p["wa"] - p["nl"])
        b = _local_angle(q["wa"] - q["nl"])
        out["wa"] = out["nl"] + a + _local_angle(b-a)*u
    return out


def keyed(keys: Sequence[Key], base: Pose = STANCE, extra=None) -> Callable[[float], Pose]:
    resolved: List[Tuple[float, Pose, str]] = []
    cur = dict(base)
    for t, k in keys:
        k = _norm(k)
        cur = {**cur, **{n: v for n, v in k.items() if n != "ease"}}
        resolved.append((t, dict(cur), str(k.get("ease", "io"))))

    def fn(t: float) -> Pose:
        if t <= resolved[0][0]:
            p = dict(resolved[0][1])
        else:
            p = dict(resolved[-1][1])
            for (t0, a0, _e), (t1, b1, ease) in zip(resolved, resolved[1:]):
                if t <= t1:
                    u = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
                    p = lerp_pose(a0, b1, EASES[ease](u))
                    break
        if extra is not None:
            extra(t, p)
        return p

    return fn


def loop(fn: Callable[[float], Pose]) -> Callable[[float], Pose]:
    return fn


def step_leg(phase: float, centre: float, half_stride: float, lift: float) -> Leg:
    x, height, _ = sample_step(phase, centre, half_stride, lift)
    return g(x, height)


def body_arms(t: float, p: Pose) -> None:
    """Arms (and the weapon) keyed in the body's frame: they turn with a spin."""
    for k in ("nu", "nl", "wa", "fu", "fl"):
        p[k] = float(p[k]) + float(p.get("spin", 0.0))


# --- loops --------------------------------------------------------------------------------

W = TAU


def idle(t: float) -> Pose:
    return REACTIONS.ready(_sys.modules[__name__],t)


def stride_foot(t, centre, stride, lift, duty, heel_max, toe_up=0.):
    """Return an ankle target and toe pivot for one complete stride.

    The support foot moves back at constant speed. During swing it returns
    forward on an elevated path. The toe pivot is continuous at both edges.
    ``toe_up`` raises the toe as the swing foot reaches out for the contact.
    """
    f=t%1.
    if f<duty:
        u=f/duty
        heel=heel_max*max(0.,(u-.44)/.56)**1.5
        return g(centre+stride*(1-2*u)),heel
    u=(f-duty)/(1-duty)
    # Bring the knee and ankle forward early, reach out before contact.
    travel=u*u*(3-2*u)
    return (g(centre+stride*(2*travel-1),lift*math.sin(math.pi*u)**1.55),
            heel_max*(1-u)**3-toe_up*math.sin(math.pi*u**1.4)**2)


#: Each gait: support fraction, half stride, swing lift, push-off heel angle.
#: Half stride and support fraction give the ground travel of one cycle.
GAITS = {
    (False, 'walk'): (.56, 14., 8.5, 30.),
    (False, 'run'): (.36, 18., 10., 24.),
    (False, 'dash'): (.41, 16., 9.5, 26.),
    (True, 'walk'): (.60, 12.5, 7., 26.),
    (True, 'run'): (.52, 12., 7., 26.),
    (True, 'dash'): (.48, 14., 8., 30.),
}


def gait_travel(kind, *, heavy=False):
    """Ground travel of one cycle, in frame units of the figure.

    A support foot covers its full stride in the support fraction. The game
    advances the clip by this distance, so the sole does not slide."""
    duty, stride, _, _ = GAITS[heavy, kind]
    return 2.*stride/duty


def gait(t, kind, *, heavy=False, spear=False):
    """Shared gait vocabulary. Heavies keep the hammer in a rigid grip.

    The near foot lands at t=0 and the far foot at t=.5. ``reach`` is 1 when
    the near foot is in front. The hips turn with it. The chest and the arms
    turn against it, a little later. ``sink`` is 1 at the lowest body point:
    after the contact in a walk, at middle support in a run."""
    running=kind!='walk'; dashing=kind=='dash'; w=W*t
    duty,stride,lift,heel=GAITS[heavy,kind]
    reach=math.cos(w); lag=math.cos(w-.35)
    low=.20 if running else .125
    sink=math.cos(2*(w-W*low)); nod=math.cos(2*(w-W*(low+.06)))
    if heavy:
        lean=11. if not running else 27. if dashing else 19.
        # The mass falls onto each step. The shoulders roll over the support
        # leg, and the hammer arrives after them.
        p=S(by=(4.6 if not running else 7.0)+(2.8 if not running else 2.5)*sink,
            bx=(0. if not running else .7)-1.1*math.cos(2*(w-W*.03)),
            tilt=lean+3.*sink,
            spine=(7. if dashing else 0.)-3.5*lag,twist=-.42*lag,hips=.45*reach,
            hx=.6*sink,hy=.9*nod,head=1.+4.*nod+1.5*lag,grip=1,
            nu=80+6*lag+3*nod,nl=20+5*lag+4*nod,wa=17+5*lag+3*nod,
            fu=108,fl=75,squint=.25,mouth=.12)
    else:
        lean=12. if not running else 34. if dashing else 24.
        # The simulation moves the root; the rig only changes body posture.
        # Keep both heels within reach at the ends of the longer run step.
        rise = 7.45 + 1.15*sink if kind == "run" else (7.4 if dashing else 4.6) + 2.4*sink
        p=S(by=rise,
            bx=(1.5 if running else 0.)-.8*math.cos(2*(w-W*.03)),tilt=lean+2.*sink,
            spine=(2. if not running else 14. if dashing else 8.)-3.*lag,
            twist=-(.46 if not running else .56 if dashing else .50)*lag,hips=.45*reach,
            hx=1.+.5*sink,hy=.7*nod,head=-2.+4*nod+2*lag,
            nu=(52 if not running else 128)+22*lag,
            nl=(4 if not running else 160)+16*lag,
            wa=(-22 if not running else 174)+12*lag,
            fu=98-44*lag,fl=38-46*lag,
            squint=.22 if not running else .36,mouth=.3 if dashing else .1)
        if spear:
            p.update(nu=36+8*lag,nl=10+6*lag,
                     wa=-14+7*lag,fu=128-25*lag,fl=76-22*lag)
    toe_up=0. if running else 10. if heavy else 14.
    p['nleg'],p['nheel']=stride_foot(t,6.,stride,lift,duty,heel,toe_up)
    p['fleg'],p['fheel']=stride_foot(t+.5,-5.,stride,lift,duty,heel,toe_up)
    return p


def walk(t: float) -> Pose:
    return gait(t,'walk')


def run(t: float) -> Pose:
    return gait(t,'run')


def dash(t: float) -> Pose:
    return gait(t,'dash')


def talk(t: float) -> Pose:
    """Conspiratorial: hunched, rubbing its hands, jaw flapping."""
    w = W * t
    return S(by=4.0, tilt=12.0 + 2.0 * math.sin(w), head=-2.0 + 5.0 * math.sin(2 * w), nu=60.0 + 10.0 * math.sin(2 * w),
             nl=-30.0 + 20.0 * math.sin(2 * w), wa=-70.0, fu=60.0 - 10.0 * math.sin(2 * w), fl=0.0, wpn=1.0,
             mouth=0.6 if (t * 4.0) % 1.0 < 0.5 else 0.1, squint=0.3)


def interact(t: float) -> Pose:
    """Rummaging: poking at something on the ground with the blade."""
    w = W * t
    return S(by=8.0, tilt=26.0, head=16.0, hx=2.0, nu=60.0, nl=40.0 + 16.0 * math.sin(2 * w), wa=60.0 + 16.0 * math.sin(2 * w),
             fu=80.0, fl=50.0 + 10.0 * math.sin(w), squint=0.2, mouth=0.2 + 0.2 * max(0.0, math.sin(2 * w)))


def block(t: float) -> Pose:
    return DEFENSE.block(_sys.modules[__name__], t)


def crouch(t: float) -> Pose:
    w = W * t
    return {**CROUCH, "by": 12.0 + 0.8 * math.sin(w), "head": 10.0 + 2.0 * math.sin(w - 0.5),
            "blink": 0.65 <= t < 0.8}


def crouch_walk(t: float) -> Pose:
    w = W * t
    p = {**CROUCH, "tilt": 22.0, "by": 11.0 + 1.0 * (1 - math.cos(2 * w)), "x": 0.5 * math.sin(w)}
    p["nleg"] = step_leg(t, 6.0, 7.0, 3.0)
    p["fleg"] = step_leg(t + 0.5, -2.0, 7.0, 3.0)
    return p


def falling(t: float, *, heavy=False, spear=False) -> Pose:
    """Look toward the floor, keep the feet apart and ready to land."""
    w=W*t
    p=S(by=1.,tilt=8.,spine=4.,head=13+3*math.sin(w),hx=1.,
        nu=52+6*math.sin(w),nl=10+7*math.sin(w),wa=-20+5*math.sin(w),
        fu=143-8*math.sin(w),fl=103-9*math.sin(w),
        nleg=a(37+7*math.sin(w),85+6*math.sin(w)),
        fleg=a(100-6*math.sin(w),142-7*math.sin(w)),mouth=.20,squint=.3)
    if heavy:
        p.update(nu=105,nl=25,wa=24,fu=108,fl=75,grip=1,tilt=12.,head=9.)
    elif spear:
        p.update(nu=40,nl=4,wa=-15)
    return p


def fall(t: float) -> Pose:
    return falling(t)


def fall_special(t: float) -> Pose:
    w = W * t
    p = fall(t)
    p.update({"spin": 10.0 * math.sin(w), "head": -20.0, "dead": False, "squint": 0.6, "mouth": 0.9,
              "fx.stars": 0.7})
    return p


def tumble(t: float) -> Pose:
    s = -360.0 * t
    p = {**AIR, "spin": s, "nu": s - 120.0, "nl": s - 150.0, "wa": s - 160.0, "fu": s - 60.0, "fl": s - 40.0,
         "nleg": a(s + 40.0, s + 90.0), "fleg": a(s + 120.0, s + 160.0), "mouth": 0.8, "squint": 0.7}
    return p


def teeter(t: float) -> Pose:
    w = W * t
    return S(tilt=26.0 + 8.0 * math.sin(w), head=20.0, hx=3.0, nu=-80.0 + 60.0 * math.sin(2 * w), nl=-110.0 + 60.0 * math.sin(2 * w),
             wa=-120.0 + 60.0 * math.sin(2 * w), fu=-100.0 - 60.0 * math.sin(2 * w + 1.4), fl=-130.0 - 60.0 * math.sin(2 * w + 1.4),
             nleg=g(10.0, 4.0 + 3.0 * math.sin(w + 1.0)), fleg=g(-6.0), mouth=0.8, squint=0.0)


def prone(t: float) -> Pose:
    w = W * t
    return {**ON_BACK, "y": 20.0 - 0.6 * math.sin(w), "head": -80.0 + 3.0 * math.sin(w)}


def prone_face_up(t: float) -> Pose:
    """On its back, head behind, chest up: a knee raised, the far arm flung
    out over its head along the floor, a slow breath."""
    w = W * t
    return {**ON_BACK, "y": 23.0 - 0.6 * math.sin(w), "head": -82.0 + 3.0 * math.sin(w), "nu": 60.0, "nl": -30.0,
            "wa": -60.0, "fu": 178.0, "fl": 182.0, "nleg": a(-60.0 + 3.0 * math.sin(w), 30.0), "squint": 0.8}


def prone_face_down(t: float) -> Pose:
    """On its front, head forward, face to the floor: the blade arm reaching
    ahead along the floor, the far arm folded under, one knee bent up."""
    w = W * t
    return {**ON_FRONT, "y": 5.0 - 0.6 * math.sin(w), "head": 74.0 + 3.0 * math.sin(w), "nu": 2.0, "nl": 0.0,
            "wa": 0.0, "fu": 100.0, "fl": 20.0, "fleg": a(176.0, -120.0 + 4.0 * math.sin(w)), "squint": 0.9}


def dizzy(t: float) -> Pose:
    w = W * t
    return S(x=2.0 * math.sin(w), by=3.0 + 1.5 * math.sin(2 * w), tilt=6.0 + 12.0 * math.sin(w), head=10.0 * math.sin(w + 1.0),
             nu=90.0, nl=100.0, wa=110.0, fu=100.0, fl=110.0, squint=0.5, mouth=0.6, **{"fx__stars": 1.0})


def sleep(t: float) -> Pose:
    w = W * t
    return S(by=14.0, tilt=36.0 + 2.0 * math.sin(w), head=30.0 + 3.0 * math.sin(w), hy=4.0, nu=80.0, nl=40.0, wa=20.0,
             fu=70.0, fl=40.0, blink=True, mouth=0.5 + 0.3 * math.sin(w), nleg=g(16.0), fleg=g(-12.0),
             **{"fx__zzz": t})


def buried(t: float) -> Pose:
    w = W * t
    return S(y=22.0, by=0.0, tilt=0.0, head=6.0 * math.sin(w), nu=-40.0 + 20.0 * math.sin(2 * w), nl=-80.0,
             wa=-100.0, fu=-130.0 - 20.0 * math.sin(2 * w), fl=-100.0, nleg=a(-60.0, 90.0), fleg=a(-40.0, 100.0),
             mouth=0.7, squint=0.5, **{"fx__mound": 1.0})


def smash_charge(t: float) -> Pose:
    """Coiled back with the weapon raised, quivering, a glint building."""
    w = W * t
    return S(x=-3.0 + 0.6 * math.sin(3 * w), by=7.0 + 0.6 * math.sin(5 * w), tilt=-12.0, head=-10.0, nu=-100.0, nl=-125.0,
             wa=-145.0 + 6.0 * math.sin(4 * w), spine=-11.0, twist=-.85, hips=-.35, nheel=12.0, fu=40.0, fl=20.0, nleg=g(18.0), fleg=g(-14.0), squint=0.6, mouth=0.5,
             **{"fx__charge": 0.7 + 0.3 * math.sin(2 * w)})


def grab_hold(t: float) -> Pose:
    w = W * t
    return {**GRAB_HOLD, "by": 5.0 + 0.8 * math.sin(w), "mouth": 0.4 + 0.3 * math.sin(2 * w)}


#: Clutching a grabbed foe in its far fist, blade cocked back.
GRAB_HOLD = S(by=5.0, tilt=14.0, head=8.0, fz=1.0, fu=0.0, fl=-6.0, nu=150.0, nl=-150.0, wa=-140.0, squint=0.4, mouth=0.4,
              nleg=g(16.0), fleg=g(-12.0))


def grabbed(t: float) -> Pose:
    w = W * t
    return S(y=-8.0, by=0.0, tilt=-14.0, head=-16.0, nu=-60.0 + 30.0 * math.sin(2 * w), nl=-100.0, wa=-120.0,
             fu=-90.0 - 30.0 * math.sin(2 * w), fl=-130.0, nleg=a(80.0 + 25.0 * math.sin(2 * w), 100.0),
             fleg=a(100.0 - 25.0 * math.sin(2 * w), 90.0), mouth=0.8, squint=0.6)


def ledge_grab(t: float) -> Pose:
    w = W * t
    return {**HANG, "nleg": a(100.0 + 10.0 * math.sin(w), 90.0), "fleg": a(80.0 - 10.0 * math.sin(w), 100.0)}


def item_hold(t: float) -> Pose:
    w = W * t
    return S(by=3.0 + 1.0 * math.sin(w), fz=1.0, fu=20.0, fl=-20.0, nu=150.0, nl=-150.0, wa=-140.0)


SCAVENGER_BRACE = S(
    by=5.0, tilt=-8.0, head=-4.0, squint=0.7,
    fz=1.0, fu=32.0, fl=-8.0, nu=115.0, nl=78.0, wa=-116.0,
    nleg=g(12.0), fleg=g(-14.0),
)


def item_heavy_carry(t: float) -> Pose:
    w = W * t
    p = S(by=6.0 + 1.5 * (1 - math.cos(2 * w)), tilt=-6.0, head=-6.0, nu=-80.0, nl=-60.0, wa=-90.0, wpn=0.0,
          fu=-90.0, fl=-70.0, mouth=0.5, squint=0.6)
    p["nleg"] = step_leg(t, 6.0, 6.0, 3.0)
    p["fleg"] = step_leg(t + 0.5, -2.0, 6.0, 3.0)
    return p


def victory_hold(t: float) -> Pose:
    w = W * t
    return S(by=1.0 + 1.0 * math.sin(w), tilt=-8.0, head=-14.0, nu=-80.0, nl=-90.0, wa=-90.0 + 6.0 * math.sin(2 * w),
             fu=150.0, fl=60.0, mouth=0.9, squint=0.4)


def loss(t: float) -> Pose:
    """Sulking: slumped, kicking at the dirt."""
    w = W * t
    return S(by=6.0, tilt=24.0, head=30.0, hy=3.0, nu=90.0, nl=60.0, wa=40.0, fu=95.0, fl=90.0, squint=0.5,
             nleg=g(14.0 + 4.0 * max(0.0, math.sin(w)), 3.0 * max(0.0, math.sin(w))), fleg=g(-9.0), mouth=0.0)


# --- one-shot moves ---------------------------------------------------------------------

HOME = S()

MOVES: Dict[str, Callable[[float], Pose]] = {}
_FRAMES: Dict[str, int] = {name: n for name, n, _ms in GOBLIN_ROWS}


def look_up(t: float, home: Pose | None = None) -> Pose:
    pose = idle(0.) if home is None else dict(home)
    pose["head"] -= 22. * EASES["io"](t)
    return pose


MOVES["idle_look_up"] = look_up


def _snap(name: str, keys: Sequence[Key]) -> List[Key]:
    """Each key moved onto the nearest drawn frame (frame ``i`` of ``n`` is at
    ``i / (n - 1)``), keeping them in order, so a contact pose is drawn, not
    interpolated past."""
    n = _FRAMES[name]
    out: List[Key] = []
    last = -1
    for t, k in keys:
        i = max(last + 1, int(round(t * (n - 1))))
        last = i
        out.append((min(1.0, i / max(1, n - 1)), k))
    return out


def _move(name: str, keys: Sequence[Key], base: Pose = STANCE, extra=None) -> None:
    MOVES[name] = keyed(_snap(name, keys), base, extra)


def locomotion_keys(name, *, heavy=False, spear=False, home=None):
    """Movement-only key poses. They do not change root velocity or timers."""
    home=idle(0.) if home is None else dict(home)
    def carry(**fields):
        p=S(**fields)
        if heavy:
            # Keep the hammer on a rigid two-hand grip while the legs and
            # torso load, extend and settle underneath it.
            p.update(grip=1,nu=80+fields.get('spine',0.)*.4,nl=19,
                     wa=24,fu=110,fl=75,twist=.12*fields.get('twist',0.))
        elif spear:
            p.update(nu=35,nl=8,wa=-16)
        return p
    # Neutral jump anticipation and takeoff are distinct clips: a jump
    # clip starts extended, not with a second squat after liftoff.
    loaded=carry(by=15.5,bx=-2.,tilt=16.,spine=7.,twist=-.22,hips=-.15,
                 head=-5.,nu=134,nl=163,wa=175,fu=143,fl=128,
                 nleg=g(9),fleg=g(-9),fheel=11.,mouth=.15,squint=.42)
    launch=carry(by=-1.,bx=0.,tilt=-5.,spine=-6.,head=-9.,nu=-27,nl=-58,
                 wa=-78,fu=22,fl=-54,nleg=a(74,96),fleg=a(108,128),
                 squint=.22,mouth=.22)
    tuck=carry(by=1.,bx=0.,tilt=6.,spine=3.,head=-2.,nu=34,nl=-9,wa=-37,
               fu=133,fl=87,nleg=a(4,128),fleg=a(60,154),squint=.24)
    contact=carry(by=10.,bx=0.,tilt=14.,spine=6.,head=7.,nu=54,nl=17,wa=-13,
                  fu=145,fl=80,nleg=g(9),fleg=g(-10),squint=.35)
    if name=='jump_squat':
        mid=carry(by=9.,bx=-2.,tilt=12.,spine=4.,head=0.,nu=104,nl=132,wa=152,
                  fu=130,fl=116,nleg=g(9),fleg=g(-9),squint=.30)
        return [(0.,home),(.5,mid),(1.,loaded)]
    if name=='jump':
        return [(0.,launch),(.4,tuck),(1.,{**tuck,'nleg':a(20,118),'fleg':a(65,145),'head':5.})]
    if name=='double_jump':
        # A fast second knee drive, without a second grounded squat. Do
        # not add a full-body flip or a root translation to simulate height.
        coil=carry(by=4.,tilt=18.,spine=8.,head=4.,nu=112,nl=147,wa=162,
                   fu=145,fl=112,nleg=a(-15,144),fleg=a(32,153),squint=.44)
        return [(0.,tuck),(.17,coil),(.50,launch),(.83,tuck),(1.,{**tuck,'head':5.})]
    if name in ('land','land_hard'):
        hard=name=='land_hard'
        compressed=carry(by=17. if hard else 14.,bx=1.,tilt=32. if hard else 19.,
                         spine=11. if hard else 7.,head=19. if hard else 10.,nu=91,nl=47,
                         wa=9,fu=115,fl=76,nleg=g(9),fleg=g(-10),squint=.7 if hard else .4,
                         mouth=.4 if hard else .1,fx__dust=.85 if hard else .5,
                         fx__shock=.45 if hard and not spear else 0.)
        settle={**contact,'by':9. if hard else 7.,'head':3.}
        return [(0.,contact),(.33,compressed),(.67,settle),(1.,home)]
    if name=='dash_startup':
        # Rock back on the support leg, extend through the rear toe, and
        # join the actual dash cycle at its first contact frame.
        load=carry(by=14.,bx=-5.,tilt=7.,spine=3.,twist=-.42,hips=-.3,
                   head=-6.,nu=136,nl=152,wa=160,fu=102,fl=51,
                   nleg=g(13),fleg=g(-10),nheel=11.,squint=.35)
        push=carry(by=10.5,bx=3.,tilt=30.,spine=12.,twist=.33,hips=-.38,
                   head=-8.,nu=151,nl=170,wa=181,fu=30,fl=-37,
                   nleg=g(11,8),fleg=g(-16),fheel=24.,squint=.45,fx__dust=.7)
        return [(0.,home),(.33,load),(.67,push),(1.,gait(0.,'dash',heavy=heavy,spear=spear))]
    if name in ('run_stop','walk_stop'):
        running=name=='run_stop'
        start=gait(0.,'run' if running else 'walk',heavy=heavy,spear=spear)
        # Front foot brakes; the hips and shoulder counter-rotate over it.
        brake=carry(by=14. if running else 11.,bx=-3.,tilt=-18. if running else -8.,
                    spine=-10. if running else -4.,twist=-.4,head=-12.,nu=20,nl=-31,wa=-55,
                    fu=32,fl=4,nleg=g(15),fleg=g(-10,5),squint=.6,fx__dust=.8 if running else .3)
        catch=carry(by=10.,bx=0.,tilt=-5.,spine=-3.,head=-3.,nu=30,nl=-10,wa=-35,
                    fu=110,fl=65,nleg=g(15),fleg=g(-3,4),squint=.25)
        return [(0.,start),(.25,brake),(.6,catch),(1.,home)]
    raise ValueError(name)


# Legacy rows retain their published timing and clip names.
_move('jump',locomotion_keys('jump'))
def sword_cut_keys(ready_t, contact_t, release_t, *, home=None):
    """A short overhead cut with a planted rear toe and a late wrist release."""
    home=idle(0.) if home is None else dict(home)
    return [
        (0., home),
        (ready_t*.55, S(by=7., bx=-3., tilt=-5., spine=-7., twist=-.55,
                        hips=-.3, nu=-54., nl=-109., wa=-122., fu=103., fl=54.,
                        nleg=g(13.), fleg=g(-12.), head=-4., mouth=.15)),
        (ready_t, S(by=5., bx=-4., tilt=-10., spine=-11., twist=-.9,
                    hips=-.5, nheel=14., nu=-98., nl=-136., wa=-157.,
                    fu=89., fl=35., nleg=g(14.), fleg=g(-12.), head=-7., mouth=.4)),
        (contact_t, S(by=6., bx=-3., tilt=22., spine=10., twist=.75,
                      hips=.55, fheel=25., nu=6., nl=-11., wa=2., fu=154., fl=106.,
                      nleg=g(18.), fleg=g(-12.), head=8., mouth=.8,
                      fx__trail=1., ease='in')),
        (release_t, S(by=9., bx=-2., tilt=26., spine=12., twist=.65,
                      hips=.65, fheel=26., nu=32., nl=21., wa=34., fu=146., fl=99.,
                      nleg=g(18.), fleg=g(-12.), head=13., mouth=.5, fx__trail=.7)),
        (release_t+(1-release_t)*.45, S(by=7., bx=-2., tilt=12., spine=4.,
                      twist=.2, hips=.2, fheel=8., nu=62., nl=15., wa=-5.,
                      fu=106., fl=55., nleg=g(15.), fleg=g(-11.), head=2.)),
        (1., home),
    ]


# These contact keys are already on the seven-frame clock. The extra load
# key is between samples; do not snap it forward and delay contact.
MOVES["slash"] = keyed(sword_cut_keys(1/6, 2/6, 3/6))
MOVES['hit'] = REACTIONS.clip(_sys.modules[__name__], 'hit')
_move("death", [
    (0.0, {}),
    (0.14, {"x": -5.0, "tilt": -20.0, "head": -26.0, "nu": -60.0, "nl": -100.0, "wa": -140.0, "fu": -120.0, "fl": -150.0,
            "squint": 0.9, "mouth": 1.0, "ease": "out"}),
    (0.43, {"x": -2.0, "by": 10.0, "tilt": 20.0, "head": 24.0, "nu": 90.0, "nl": 50.0, "wa": 30.0, "fu": 100.0,
            "fl": 110.0, "nleg": g(16.0), "fleg": g(-12.0), "dead": True}),
    (0.71, {**ON_FRONT, "y": 3.0, "dead": True, "fx__dust": 1.0, "ease": "in"}),
    (0.86, {**ON_FRONT, "y": 5.0, "head": 76.0, "dead": True, "fx__dust": 0.4}),
    (1.0, {**ON_FRONT, "dead": True, "wpn": 1.0}),
])
_move("blink_out", [
    (0.0, {}),
    (0.46, {"x": -2.0, "by": 8.0, "tilt": -15.0, "head": 11.0, "fu": 166.0, "fl": 170.0, "nu": -10.0, "nl": -20.0,
            "nleg": g(18.0), "fleg": g(-14.0), "squint": 0.4}),
    (1.0, {"x": -4.0, "y": -2.0, "by": 6.0, "tilt": -26.0, "head": 14.0, "fu": 186.0, "fl": 188.0, "nu": -16.0,
           "nl": -24.0, "squint": 0.5}),
])
_move("blink_in", [
    (0.0, {"x": 4.8, "y": 1.8, "by": 6.0, "tilt": 16.0, "head": -10.0, "fu": 184.0, "fl": 176.0, "nu": 34.0, "nl": 26.0,
           "squint": 0.46}),
    (0.6, {"x": 0.6, "y": 0.0, "by": 4.0, "tilt": 4.0, "head": 2.0, "squint": 0.3, "ease": "out"}),
    (1.0, HOME),
])
_move("celebrate", [
    (0.0, {}),
    (0.14, {**CROUCH, "mouth": 0.6}),
    (0.43, {"y": -4.0, "by": -2.0, "tilt": -10.0, "head": -16.0, "nu": -60.0, "nl": -40.0, "wa": -80.0, "fu": -100.0,
            "fl": -110.0, "nleg": a(110.0, 60.0), "fleg": a(70.0, 120.0), "mouth": 1.0, "squint": 0.5, "ease": "out"}),
    (0.71, {"y": 0.0, "by": 4.0, "tilt": 0.0, "head": -10.0, "nleg": g(14.0), "fleg": g(-9.0), "wa": -60.0,
            "fx__dust": 0.6, "ease": "in"}),
    (1.0, {**victory_hold(0.0), "fx__dust": 0.0}),
])

# Locomotion.
_move('walk_stop',locomotion_keys('walk_stop'))
_move('run_stop',locomotion_keys('run_stop'))

def turnaround(t, home=None):
    """Five yaw views in the new facing, with a continuous weapon hand.

    The first two views are reflected *after* changing weapon-arm depth.
    The canonical turn keeps the same anatomical hand. The runtime still
    mirrors the entire row for the opposite facing, as it does profile art.
    The enemy supplies its own idle stance, including the hammer grip.
    """
    p = dict(idle(0.) if home is None else home)
    yaw = round(2 * max(0.,1. - abs(2.*t-1.))) / 2
    p.update(yaw=yaw,head_yaw=yaw,turn_mirror=t<.5,turn_pose=True)
    if yaw:
        heavy = bool(p.get('grip'))
        # Front-facing feet and arms have lateral, paired targets. In
        # particular the broad brute must not keep its elbows pinned to the
        # sternum. Release the support hand while turning, then regrip in
        # profile. The combat slam still has its rigid two-handed grip.
        p.update(spine=0.,twist=0.,hips=0.,nheel=0.,fheel=0.,x=0.,bx=0.,hx=0.,hy=0.,
                 by=5. if heavy else 3.,tilt=3. if yaw==.5 else 0.,head=0.,
                 nleg=g(-12. if heavy else -10.),fleg=g(12. if heavy else 10.),
                 grip=0.)
        # Upper arms descend from the outer shoulders; wrists have only a
        # small inward elbow bend. The weapon is carried outward, not over
        # the face or in front of the opposite fist.
        if heavy:
            if yaw==1.:
                p.update(nu=100.,nl=82.,fu=80.,fl=98.,wa=172.)
            elif p['turn_mirror']:
                p.update(nu=103.,nl=80.,fu=60.,fl=75.,wa=18.)
            else:
                p.update(nu=101.,nl=64.,fu=74.,fl=100.,wa=17.)
        else:
            if yaw==1.:
                p.update(nu=100.,nl=70.,fu=80.,fl=100.,wa=-125.)
            elif p['turn_mirror']:
                p.update(nu=105.,nl=84.,fu=57.,fl=22.,wa=-52.)
            else:
                p.update(nu=100.,nl=26.,fu=78.,fl=100.,wa=-48.)
    elif p['turn_mirror']:
        # Before reflection, the anatomical right (weapon) arm is the far
        # arm on this half of the canonical turn. Use its own shoulder.
        # Outside this row the engine still mirrors profile art wholesale.
        p['nu'],p['fu']=p['fu'],p['nu']
        p['nl'],p['fl']=p['fl'],p['nl']
    return p


MOVES["turnaround"] = turnaround


def _turn_contacts(t: float, right: Leg, left: Leg, axis: float) -> Tuple[Leg, Leg]:
    """Place the two feet in the camera frame of the turn.

    The foot closer to the turn axis supports the body through the first
    step. Both feet settle before the body reaches its profile.
    """
    direction = -1. if t < .5 else 1.

    def step(home: Leg, start: float, end: float, height: float) -> Leg:
        phase = max(0., min(1., (t - start) / (end - start)))
        offset = (home[1] - axis) * (2. * EASES["io"](phase) - 1.)
        lift = 4. * height * phase * (1. - phase)
        return g(axis + direction * offset, home[2] + lift)

    def settle(home: Leg) -> Leg:
        return step(home, .74, .90, min(3., .6 * abs(home[1] - axis)))

    if abs(right[1] - axis) <= abs(left[1] - axis):
        right, left = settle(right), step(left, .26, .74, 8.)
    else:
        right, left = step(right, .26, .74, 8.), settle(left)
    return (left, right) if direction < 0. else (right, left)


def _reflect_turn_pose(p: Pose) -> Pose:
    """Reflect the angles and exchange the two camera planes."""
    p = dict(p)
    p["nu"], p["fu"] = 180. - p["fu"], 180. - p["nu"]
    p["nl"], p["fl"] = 180. - p["fl"], 180. - p["nl"]
    p["wa"] = 180. - p["wa"]
    for k in ("x", "bx", "hx", "spin", "spine", "tilt", "twist", "hips", "head"):
        p[k] = -p[k]
    return p


def paired_turnaround(t: float, home: Pose, axis: float) -> Pose:
    """Sample the five turn keys with one physical arm and foot order."""
    segment = min(3, int(t * 4.))
    start, end = (turnaround(i * .25, home) for i in (segment, segment + 1))
    if start["turn_mirror"]:
        start = _reflect_turn_pose(start)
    if end["turn_mirror"]:
        end = _reflect_turn_pose(end)
    p = lerp_pose(start, end, t * 4. - segment)
    reflected = t < .5
    if reflected:
        p = _reflect_turn_pose(p)
    # Hold the frontal view while the first foot crosses the other foot.
    yaw = min(1., (1. - abs(2. * t - 1.)) / .9)
    p.update(turn_mirror=reflected, paired_turn=True, yaw=yaw, head_yaw=yaw,
             x=p["x"] + axis * yaw)
    p["nleg"], p["fleg"] = _turn_contacts(t, home["nleg"], home["fleg"], axis)
    return p


_move('dash_startup',locomotion_keys('dash_startup'))
_move("stumble", [
    (0.0, {}),
    (0.2, {"x": 3.0, "tilt": 30.0, "head": 20.0, "nu": -60.0, "nl": -90.0, "wa": -100.0, "fu": -80.0, "fl": -120.0,
           "nleg": g(24.0, 4.0), "fleg": g(-10.0, 3.0), "mouth": 1.0, "squint": 0.0}),
    (0.4, {"x": 5.0, "by": 6.0, "tilt": 40.0, "nu": 60.0, "nl": 20.0, "wa": 10.0, "fu": -140.0, "fl": -170.0,
           "nleg": g(28.0), "fleg": g(0.0, 6.0)}),
    (0.6, {"x": 3.0, "tilt": 16.0, "head": 4.0, "nleg": g(20.0), "fleg": g(-4.0), "nu": 30.0, "nl": 0.0, "wa": -20.0,
           "fu": 120.0, "fl": 70.0, "mouth": 0.3}),
    (1.0, HOME),
])
_move("crouch_start", [(0.0, {}), (0.5, {**CROUCH, "by": 14.0, "ease": "out"}), (1.0, CROUCH)])
_move("crouch_end", [(0.0, CROUCH), (0.5, {**CROUCH, "by": 8.0}), (1.0, HOME)])
for _clip in ('jump_squat','double_jump','land','land_hard'):
    _move(_clip,locomotion_keys(_clip))
_move("roll", [
    (0.0, {}),
    (0.15, {**CROUCH, "by": 14.0, "tilt": 30.0, "head": 20.0, "ease": "out"}),
    (0.75, {"x": 8.0, "spin": 320.0, "by": 8.0, "nleg": a(-30.0, 60.0), "fleg": a(-10.0, 80.0), "ease": "lin"}),
    (0.9, {"x": 4.0, "spin": 360.0, "by": 8.0, "nleg": g(18.0), "fleg": g(-6.0)}),
    (1.0, {**HOME, "spin": 360.0}),
], extra=lambda t, p: _spin_legs(p))
_move("roll_back", [
    (0.0, {}),
    (0.15, {**CROUCH, "by": 14.0, "tilt": 20.0, "ease": "out"}),
    (0.75, {"x": -8.0, "spin": -320.0, "by": 8.0, "nleg": a(-30.0, 60.0), "fleg": a(-10.0, 80.0), "ease": "lin"}),
    (0.9, {"x": -4.0, "spin": -360.0, "by": 8.0, "nleg": g(10.0), "fleg": g(-14.0)}),
    (1.0, {**HOME, "spin": -360.0}),
], extra=lambda t, p: _spin_legs(p))
_move("platform_drop", [
    (0.0, {}),
    (0.33, {**CROUCH, "by": 12.0, "ease": "out"}),
    (1.0, {**fall(0.0), "y": 6.0}),
])
_move("footstool_jump", [
    (0.0, AIR),
    (0.25, {"y": 2.0, "nleg": a(90.0, 90.0), "fleg": a(95.0, 95.0), "tilt": 14.0, "fx__dust": 1.0, "ease": "out"}),
    (0.6, {"y": -8.0, "nleg": a(110.0, 120.0), "fleg": a(100.0, 120.0), "nu": -60.0, "nl": -80.0, "wa": -100.0,
           "tilt": -6.0, "head": -12.0, "mouth": 0.8, "fx__dust": 0.0}),
    (1.0, AIR),
], base=AIR)

# Defense. Shared poses also serve the platformer variants.
for _name in (*DEFENSE.EXISTING, *DEFENSE.CANDIDATES):
    if _name != 'block':
        MOVES[_name] = DEFENSE.clip(_sys.modules[__name__], _name)

# Damage.
_move("launch", [
    (0.0, {**AIR}),
    (0.2, {"spin": -30.0, "tilt": -10.0, "head": -30.0, "nu": -150.0, "nl": -170.0, "wa": -170.0, "fu": -110.0,
           "fl": -140.0, "nleg": a(40.0, 60.0), "fleg": a(20.0, 40.0), "mouth": 1.0, "squint": 0.9,
           "fx__speed": 0.8, "ease": "out"}),
    (1.0, {"spin": -50.0, "fx__speed": 0.5}),
], base=AIR)
_move("meteor", [
    (0.0, {**AIR}),
    (0.2, {"spin": 50.0, "tilt": 20.0, "head": 30.0, "nu": -100.0, "nl": -120.0, "wa": -120.0, "fu": -130.0,
           "fl": -150.0, "nleg": a(-60.0, -40.0), "fleg": a(-80.0, -50.0), "mouth": 1.0, "squint": 0.9, "ease": "out"}),
    (1.0, {"spin": 70.0}),
], base=AIR)
_move("splat", [
    (0.0, {**AIR, "spin": 40.0, "mouth": 1.0}),
    (0.33, {**ON_FRONT, "y": 8.0, "fx__dust": 1.0, "fx__shock": 0.8, "ease": "in"}),
    (0.6, {**ON_FRONT, "y": 5.0, "head": 60.0, "fx__shock": 0.0}),
    (1.0, {**ON_FRONT, "fx__stars": 0.8, "fx__dust": 0.2}),
])
_move("ground_bounce", [
    (0.0, {**AIR, "spin": -70.0, "mouth": 1.0}),
    (0.2, {**ON_BACK, "y": 22.0, "fx__dust": 1.0, "fx__shock": 1.0, "ease": "in"}),
    (0.6, {**ON_BACK, "y": 2.0, "spin": -60.0, "nu": -100.0, "nl": -120.0, "fu": -60.0, "fl": -90.0,
           "nleg": a(-50.0, -10.0), "fleg": a(-60.0, -30.0), "fx__shock": 0.0, "ease": "out"}),
    (1.0, {**ON_BACK, "y": 10.0, "spin": -70.0, "fx__dust": 0.0}),
])
_move("knockdown", [
    (0.0, {}),
    (0.25, {"x": -4.0, "tilt": -24.0, "head": -26.0, "nu": -90.0, "nl": -120.0, "wa": -140.0, "fu": -100.0, "fl": -130.0,
            "nleg": g(20.0, 6.0), "squint": 0.9, "mouth": 1.0}),
    (0.6, {**ON_BACK, "y": 14.0, "spin": -80.0, "ease": "in"}),
    (0.8, {**ON_BACK, "y": 22.0, "fx__dust": 1.0}),
    (1.0, {**ON_BACK, "fx__dust": 0.2}),
])
_move("prone_damage", [
    (0.0, ON_BACK),
    (0.33, {**ON_BACK, "y": 16.0, "spin": -84.0, "head": -60.0, "nu": -40.0, "fu": -60.0, "nleg": a(-50.0, -10.0), "squint": 1.0, "ease": "out"}),
    (1.0, {**ON_BACK}),
])
_move("getup", [
    (0.0, ON_BACK),
    (0.33, {**ON_BACK, "y": 12.0, "spin": -40.0, "head": -20.0, "nu": 120.0, "nl": 100.0, "wa": 170.0, "fu": 130.0,
            "fl": 100.0, "nleg": a(-30.0, 80.0), "fleg": a(-10.0, 90.0), "squint": 0.4, "mouth": 0.3}),
    (0.66, {**CROUCH, "x": -2.0, "by": 14.0}),
    (1.0, HOME),
])
_move("getup_attack", [
    (0.0, ON_BACK),
    (0.25, {**ON_BACK, "y": 10.0, "spin": -30.0, "head": -10.0, "nu": 170.0, "nl": 175.0, "wa": 178.0, "fu": 120.0,
            "fl": 90.0, "nleg": a(-20.0, 60.0), "fleg": a(0.0, 80.0), "mouth": 0.8, "squint": 0.6}),
    (0.375, {"spin": -10.0, "nu": 10.0, "nl": 20.0, "wa": 15.0, "fx__trail": 1.0, "fx__spark": 1.0, "ease": "in"}),
    (0.5, {"nu": 0.0, "nl": 10.0, "wa": 0.0, "fx__spark": 0.0}),
    (0.625, {"spin": 0.0, "nu": 170.0, "nl": 175.0, "wa": 178.0, "fx__trail": 1.0, "fx__spark": 1.0, "ease": "in"}),
    (0.75, {**CROUCH, "by": 12.0, "fx__trail": 0.0, "fx__spark": 0.0}),
    (1.0, HOME),
])
_move("getup_roll", [
    (0.0, ON_BACK),
    (0.25, {**ON_BACK, "spin": -120.0, "head": -100.0, "nleg": a(-150.0, -60.0), "fleg": a(-140.0, -50.0)}),
    (0.7, {"x": -4.0, "spin": -330.0, "ease": "lin"}),
    (0.85, {**CROUCH, "x": -4.0, "spin": -360.0, "by": 12.0}),
    (1.0, {**HOME, "spin": -360.0}),
], extra=lambda t, p: _spin_legs(p))
#: A floor tech catches the landing instead of lying in it: it lands low, the
#: free (far) hand slaps the floor, the blade swings back for balance.
#: Its arm angles run past -180 so that the blade, on the way back to the
#: stance, swings up and over and not down through the floor.
TOUCHDOWN = S(by=10.0, tilt=22.0, head=6.0, nu=-230.0, nl=-220.0, wa=-210.0, fz=1.0, fu=80.0, fl=70.0,
              squint=0.6, mouth=0.5, nleg=g(16.0), fleg=g(-12.0, 1.0))
TECH_BRACE = S(by=15.0, spin=26.0, tilt=40.0, head=-4.0, hx=2.0, nu=-200.0, nl=-188.0, wa=-184.0, fz=1.0, fu=80.0,
               fl=88.0, squint=0.8, mouth=0.8, nleg=g(20.0), fleg=g(-16.0, 2.0))
_move("tech", [
    (0.0, TOUCHDOWN),
    (0.25, {**TECH_BRACE, "fx__flash": 1.0, "fx__dust": 1.0, "ease": "out"}),
    (0.6, {**TECH_BRACE, "by": 14.0, "tilt": 34.0, "fx__flash": 0.2, "fx__dust": 0.3}),
    (1.0, {**HOME, "fx__flash": 0.0, "fx__dust": 0.0}),
])
_move("tech_roll", [
    # The brace, then a roll out along the floor.
    (0.0, TOUCHDOWN),
    (0.17, {**TECH_BRACE, "fx__flash": 1.0, "fx__dust": 1.0, "ease": "out"}),
    (0.33, {**CROUCH, "by": 14.0, "tilt": 30.0, "head": 20.0, "fx__flash": 0.0, "fx__dust": 0.3}),
    (0.5, {"x": 4.0, "y": -24.0, "spin": 180.0, "by": 8.0, "fz": 0.0, "nleg": a(-30.0, 60.0),
           "fleg": a(-10.0, 80.0), "fx__dust": 0.0, "ease": "lin"}),
    (0.75, {"x": 8.0, "y": -4.0, "spin": 320.0, "ease": "lin"}),
    (0.9, {"x": 4.0, "spin": 360.0, "by": 8.0, "nleg": g(18.0), "fleg": g(-6.0)}),
    (1.0, {**HOME, "spin": 360.0}),
], extra=lambda t, p: _spin_legs(p))
_move("wall_tech", [
    (0.0, {**AIR, "spin": -30.0}),
    (0.25, {"x": 8.0, "y": -6.0, "spin": -80.0, "nleg": a(-80.0, -70.0), "fleg": a(-60.0, -80.0), "nu": 170.0, "nl": 160.0,
            "wa": 160.0, "fu": 120.0, "fl": 140.0, "fx__flash": 1.0, "ease": "out"}),
    (0.6, {"fx__flash": 0.2}),
    (1.0, {**AIR, "fx__flash": 0.0}),
], base=AIR)

# The body faces away from the wall. The free hand reaches back to the wall.
WALL_BRACE = S(x=-2., by=4., tilt=-6., spine=-2., nu=42., nl=4., wa=-30.,
               fu=152., fl=213., nleg=g(-7., 13.), fleg=g(-16., 7.), head=-8.)
_move("wall_land", [
    (0., {"by": 1., "head": -12.}),
    (.25, {"by": 9., "head": 4., "squint": .5}),
    (1., WALL_BRACE),
], base=WALL_BRACE)
_move("wall_grab", [(0., WALL_BRACE)], base=WALL_BRACE)

# The body faces the wall during a climb. The free hand pulls as the feet step.
WALL_REACH = S(x=13., by=6., hx=-4., tilt=4., nu=100., nl=75., wa=145.,
               fu=-27., fl=-34., nleg=g(14., 18.), fleg=g(23., 29.),
               nheel=-24., fheel=-68., head=-15.)
MOVES["wall_climb"] = keyed([
    (0., WALL_REACH),
    (.5, {"by": 3., "fu": -39., "fl": 1., "nleg": g(22., 29.), "fleg": g(13., 18.),
          "nheel": -68., "fheel": -24.}),
    (1., WALL_REACH),
], WALL_REACH)

_move("wall_jump", [
    (0.0, {**AIR, "x": 8.0, "spin": -10.0, "nleg": a(-30.0, 30.0), "fleg": a(-10.0, 20.0)}),
    (0.25, {"x": 10.0, "spin": -20.0, "nleg": a(-10.0, -20.0), "fleg": a(0.0, -10.0), "fx__dust": 1.0, "ease": "out"}),
    (0.6, {"x": 0.0, "spin": -10.0, "tilt": -8.0, "head": -14.0, "nleg": a(150.0, 120.0), "fleg": a(140.0, 100.0),
           "nu": -60.0, "nl": -80.0, "wa": -100.0, "mouth": 0.8, "fx__dust": 0.0}),
    (1.0, AIR),
], base=AIR)
# Reactions: the Smash reaction vocabulary. A hit comes from the front, so
# the body goes back (``x`` < 0). A recoil ENDS on its settled pose: the game
# holds a clip's last frame for the hitstun. A launch holds its flight shape,
# the loose limbs trailing opposite the travel.
for _reaction in ('hit_high','hit_mid','hit_low','hit_air'):
    MOVES[_reaction] = REACTIONS.clip(_sys.modules[__name__],_reaction)
#: The frame a launch starts on: folded by the hit.
LAUNCH_HIT = {**AIR, "tilt": 20.0, "head": 16.0, "nu": 80.0, "nl": 40.0, "wa": 60.0, "fu": 100.0, "fl": 70.0,
              "squint": 1.0, "mouth": 1.0}
_move("launch_up", [
    (0.0, LAUNCH_HIT),
    # Thrown upward: arched back, head thrown back, the arms flung up and
    # back over it, the legs hanging long below.
    (0.3, {"y": -8.0, "spin": -24.0, "tilt": -12.0, "head": -44.0, "nu": -108.0, "nl": -116.0, "wa": -112.0,
           "fu": -84.0, "fl": -94.0, "nleg": a(72.0, 64.0), "fleg": a(60.0, 50.0),
           "fx__speed": 0.8, "ease": "out"}),
    (1.0, {"spin": -28.0, "tilt": -14.0, "head": -50.0, "nu": -112.0, "nl": -120.0, "wa": -116.0, "fu": -88.0,
           "fl": -98.0, "fx__speed": 0.5}),
], base=AIR)
MOVES['launch_horizontal'] = REACTIONS.clip(_sys.modules[__name__], 'launch_horizontal')
_move("launch_down", [
    (0.0, LAUNCH_HIT),
    # Spiked: pitched head first at the floor, the limbs trailing above.
    (0.3, {"x": 2.0, "y": -14.0, "spin": 140.0, "tilt": 10.0, "head": 10.0, "nu": -100.0, "nl": -112.0,
           "wa": -120.0, "fu": -76.0, "fl": -90.0, "nleg": a(-96.0, -88.0), "fleg": a(-74.0, -64.0), "fx__speed": 0.8, "ease": "out"}),
    (1.0, {"spin": 146.0, "nu": -104.0, "nl": -116.0, "wa": -124.0, "fu": -80.0, "fl": -94.0,
           "fx__speed": 0.5}),
], base=AIR)

_move("wake", [
    (0.0, {**sleep(0.0)}),
    (0.25, {**sleep(0.0), "blink": False, "head": -10.0, "tilt": 0.0, "squint": 0.0, "mouth": 1.0, "fx__zzz": 0.0,
            "fx__flash": 0.6, "ease": "out"}),
    (1.0, {**HOME, "fx__flash": 0.0}),
])
_move("bury_start", [
    (0.0, {"fx__mound": 0.0, "mouth": 1.0}),
    (0.4, {**buried(0.0), "y": 16.0, "fx__dust": 1.0, "fx__mound": 0.6, "ease": "in"}),
    (1.0, {**buried(0.0), "fx__dust": 0.0}),
])
_move("bury_escape", [
    (0.0, buried(0.0)),
    (0.3, {**buried(0.0), "y": 24.0}),
    (0.6, {**AIR, "y": -4.0, "nu": -80.0, "nl": -90.0, "wa": -100.0, "fu": -100.0, "fl": -110.0, "mouth": 1.0,
           "fx__dust": 1.0, "fx__mound": 0.8, "ease": "out"}),
    (1.0, {**AIR, "fx__mound": 0.0, "fx__dust": 0.0}),
])

# Attacks.
_move("jab", [
    (0.0, {"spine": -5, "twist": -.55, "hips": -.2, "nheel": 8, "x": -1.0,
           "nu": 60.0, "nl": 150.0, "wa": 10.0, "tilt": 4.0}),
    (0.2, {"spine": 7, "twist": .85, "hips": .35, "nheel": 0, "fheel": 23,
           "x": 0.0, "tilt": 12.0, "head": 8.0, "nu": 6.0, "nl": 2.0,
           "wa": 0.0, "nleg": g(18.0), "mouth": 0.6, "fx__trail": 0.5, "ease": "in"}),
    (0.4, {"spine": 4, "twist": .48, "hips": .3, "tilt": 10.0, "fheel": 12,
           "nu": 10.0, "nl": 4.0, "wa": 0.0, "fx__trail": 0.0}),
    (0.6, {"spine": 2, "twist": .25, "hips": .2, "fheel": 4,
           "nu": 40.0, "nl": 75.0, "wa": -14.0}),
    (1.0, {**HOME, "x": 1.0}),
])

_move("jab_2", [
    (0.0, {"x": 1.0}),
    (0.2, {"spine": -5, "twist": .65, "hips": .25, "fheel": 8, "fz": 1.0, "fu": 78.0, "fl": -38.0, "tilt": 2.0, "nu": 125.0, "nl": 40.0, "wa": -75.0, "ease": "out"}),
    (0.4, {"spine": 7, "twist": -.85, "hips": -.4, "nheel": 17, "fheel": 0, "x": 4.0, "tilt": 18.0, "fu": 4.0, "fl": 0.0, "nleg": g(19.0), "mouth": 0.8, "fx__spark": 1.0,
           "ease": "in"}),
    (0.6, {"spine": 3, "twist": -.3, "hips": -.15, "nheel": 5, "fx__spark": 0.3}),
    (1.0, {**HOME, "x": 2.0}),
])
_move("jab_3", [
    # The flurry: a stab, a stab, a stab, then a wild overhead whack.
    (0.0, {"x": 2.0}),
    (0.11, {"spine": 7, "twist": .8, "bx": -3.0, "hips": .4, "fheel": 19, "x": 1.0, "tilt": 14.0, "nu": 0.0, "nl": 0.0, "wa": 4.0, "mouth": 1.0, "fx__trail": 1.0, "fx__spark": 0.8,
            "ease": "in"}),
    (0.22, {"spine": -4, "twist": -.55, "hips": .1, "fheel": 5, "nu": 50.0, "nl": 140.0, "wa": 20.0, "fx__trail": 0.0, "fx__spark": 0.0}),
    (0.33, {"spine": 8, "twist": .85, "bx": -5.0, "hips": .5, "fheel": 22, "x": 2.0, "nu": -6.0, "nl": -4.0, "wa": -6.0, "fx__trail": 1.0, "fx__spark": 0.8, "ease": "in"}),
    (0.44, {"spine": -6, "twist": -.65, "hips": -.25, "fheel": 0, "nu": 60.0, "nl": 150.0, "wa": 30.0, "fx__trail": 0.0, "fx__spark": 0.0}),
    (0.56, {"spine": -13, "twist": -.9, "bx": 4.0, "hips": -.4, "nheel": 0, "x": 0.0, "y": -1.0, "tilt": -12.0, "head": -10.0, "nu": -120.0, "nl": -150.0, "wa": -175.0,
            "nleg": g(14.0, 3.0), "squint": 0.6, "ease": "out"}),
    (0.67, {"spine": 11, "twist": .9, "bx": -6.0, "hips": .6, "fheel": 26, "x": 2.0, "y": 0.0, "by": 7.0, "tilt": 28.0, "head": 14.0, "nu": 40.0, "nl": 60.0, "wa": 80.0,
            "nleg": g(22.0), "fx__trail": 1.0, "fx__spark": 1.0, "fx__shock": 0.8, "ease": "in"}),
    (0.78, {"spine": 9, "twist": .55, "hips": .45, "fheel": 16, "fx__trail": 0.0, "fx__spark": 0.3, "fx__shock": 0.0}),
    (1.0, HOME),
])
_move("dash_attack", [
    # The forehead leads the strike. The body rolls during recovery.
    (0.0, run(0.25)),
    (1 / 7, {"x": 3.0, "y": -2.0, "by": 7.0, "spin": 24.0, "tilt": 24.0, "head": 0.0,
             "nu": 152.0, "nl": 164.0, "wa": 171.0, "fu": 140.0, "fl": 157.0,
             "nleg": a(-5.0, 7.0), "fleg": a(-30.0, -6.0),
             "mouth": 1.0, "fx__speed": 0.62, "ease": "out"}),
    (2 / 7, {"x": 8.0, "y": -4.0, "spin": 42.0, "tilt": 8.0, "head": -18.0,
             "nu": 160.0, "nl": 170.0, "wa": 175.0, "fu": 150.0, "fl": 170.0,
             "nleg": a(-60.0, -40.0), "fleg": a(-80.0, -50.0),
             "fx__speed": 0.92, "ease": "in"}),
    (3 / 7, {"x": 9.0, "y": -1.0, "spin": 160.0, "tilt": 0.0, "head": 15.0,
             "fx__speed": 0.68, "ease": "lin"}),
    (4 / 7, {"x": 10.0, "y": 0.0, "spin": 300.0, "fx__speed": 0.4, "ease": "lin"}),
    (5 / 7, {**CROUCH, "x": 8.0, "spin": 360.0, "fx__dust": 1.0, "fx__speed": 0.0}),
    (1.0, {**HOME, "spin": 360.0, "x": 2.0}),
], extra=lambda t, pose: _spin_legs(pose))

_move("attack_up", [
    (0, {}),
    (1 / 7, {**CROUCH, "by": 11.0, "spine": 8.0, "twist": -.42, "nu": 98.0, "nl": 54.0, "wa": 30.0, "ease": "out"}),
    (2 / 7, {"spine": 4.0, "twist": .58, "hips": .22, "y": -1.0, "tilt": 4.0, "head": -15.0,
           "nu": -45.0, "nl": -62.0, "wa": -68.0, "nleg": g(12.0),
           "fleg": g(-8.0), "mouth": .65, "fx__trail": .60, "ease": "in"}),
    (3 / 7, {"spine": -2.0, "twist": .7, "tilt": 0.0, "nu": -53.0, "nl": -72.0, "wa": -84.0,
           "fx__trail": .38, "ease": "lin"}),
    (4 / 7, {"spine": -4.0, "twist": .35, "nu": -56.0, "nl": -110.0, "wa": -124.0, "fx__trail": 0}),
    (1, HOME),
])
_move("attack_down", [
    (0, {**CROUCH, "spine": -8.0, "twist": -.5, "hips": -.4, "x": -1.0,
         "tilt": -9.0, "nu": 140.0, "nl": -136.0, "wa": -75.0, "fu": 21.0, "fl": -11.0, "nleg": a(-48.0, 119.0)}),
    (1 / 6, {**CROUCH, "spine": -10.0, "twist": .5, "hips": .8, "fheel": 12.0,
           "tilt": -14.0, "nu": 161.0, "nl": -120.0, "wa": -80.0, "fu": 29.0, "fl": 12.0, "nleg": a(-7.0, 12.0), "mouth": .7, "fx__dust": .3}),
    (2 / 6, {**CROUCH, "spine": -7.0, "twist": .55, "hips": .75, "fheel": 13.0,
           "x": 1.0, "tilt": -10.0, "nu": 152.0, "nl": -131.0, "wa": -81.0, "fu": 22.0, "fl": 9.0, "nleg": a(-2.0, 7.0), "fx__dust": .46}),
    (3 / 6, {"spine": -6.0, "twist": .25, "nleg": a(-37.0, 131.0), "fx__dust": .15}),
    (1, CROUCH),
], base=CROUCH)

_move("tilt_forward", [
    (0, {"spine": -8.0, "twist": -.7, "nu": 128.0, "nl": -160.0, "wa": -99.0, "fu": 5.0,
         "fl": -23.0, "tilt": -7.0, "fheel": 8.0, "ease": "out"}),
    (1 / 6, {"spine": 7.0, "twist": .7, "hips": .45, "x": 1.0, "tilt": 14.0,
           "nu": 5.0, "nl": -19.0, "wa": -32.0, "nleg": g(15.0), "fleg": g(-11.0),
           "fx__trail": 0, "ease": "in"}),
    (2 / 6, {"spine": 11.0, "twist": .62, "hips": .5, "x": 2.0, "tilt": 16.0,
           "nu": 25.0, "nl": 19.0, "wa": 21.0, "fx__trail": .55, "ease": "lin"}),
    (3 / 6, {"spine": 9.0, "nu": 36.0, "nl": 40.0, "wa": 62.0, "fx__trail": 0}),
    (1, HOME),
])

_move("smash_forward", [
    # A leaping overhead chop. The free arm counterbalances the weapon arm.
    (0.0, {}),
    (0.22, {**smash_charge(0.0), "spine": -13, "twist": -1, "hips": -.45, "nheel": 18, "fx__charge": 0.6, "ease": "out"}),
    (0.33, {"spine": -11, "twist": -.85, "hips": -.3, "nheel": 0, "fheel": 0, "x": 2.0, "y": -4.0, "by": 0.0, "tilt": -6.0, "nu": -110.0, "nl": -140.0, "wa": -175.0, "fu": 80.0,
            "fl": 12.0, "nleg": a(70.0, 130.0), "fleg": a(120.0, 150.0), "fx__charge": 0.0, "mouth": 1.0,
            "ease": "out"}),
    (4 / 9, {"spine": 11, "twist": .9, "bx": -4.0, "hips": .8, "fheel": 35, "x": 5.0, "y": 0.0, "by": 9.0, "tilt": 34.0, "head": 18.0, "nu": 6.0, "nl": -15.0, "wa": -20.0, "fu": 150.0,
            "fl": 115.0, "nleg": g(26.0), "fleg": g(0.0), "fx__trail": 1.0, "ease": "in"}),
    (5 / 9, {"spine": 12, "twist": .8, "bx": -4.0, "hips": .75, "fheel": 28,
             "nu": 19.0, "nl": 15.0, "wa": 25.0, "fx__trail": .72, "fx__spark": .45, "fx__dust": .65}),
    (0.78, {"spine": 7, "twist": .35, "bx": -2.0, "hips": .25, "fheel": 8, "x": 4.0, "by": 7.0, "tilt": 24.0, "fx__spark": 0.0, "fx__shock": 0.0, "fx__dust": 0.0}),
    (1.0, HOME),
])
_move("smash_up", [
    # A spinning uppercut leap.
    (0.0, {}),
    (0.22, {**CROUCH, "spine": 8, "twist": -.8, "hips": -.45, "nheel": 0, "fheel": 0, "by": 15.0, "nu": 120.0, "nl": 150.0, "wa": 150.0, "squint": 0.6, "fx__charge": 0.5,
            "ease": "out"}),
    (0.33, {"spine": -13, "twist": .65, "hips": .2, "y": -2.0, "by": -2.0, "tilt": -16.0, "head": -24.0, "nu": -30.0, "nl": -50.0, "wa": -60.0,
            "nleg": a(110.0, 120.0), "fleg": a(80.0, 110.0), "mouth": 1.0, "fx__charge": 0.0, "fx__trail": 1.0,
            "ease": "in"}),
    (0.44, {"spine": -8, "twist": .95, "hips": .5, "y": 0.0, "spin": -40.0, "by": 6.0, "nu": -90.0, "nl": -70.0, "wa": -95.0, "fx__spark": 1.0, "fx__trail": 1.0,
            "ease": "lin"}),
    (0.56, {"spine": -5, "twist": .4, "hips": .2, "y": -2.0, "spin": -10.0, "by": 6.0, "nu": -140.0, "nl": -160.0, "wa": -170.0, "fx__spark": 0.3, "fx__trail": 1.0}),
    (0.78, {**CROUCH, "y": 0.0, "spin": 0.0, "by": 10.0, "fx__trail": 0.0, "fx__spark": 0.0, "fx__dust": 0.8}),
    (1.0, {**HOME, "fx__dust": 0.0}),
])
_move("smash_down", [
    # A breakdance sweep: drops to its hands and scissors the blade round
    # in front and behind.
    (0.0, {}),
    (0.22, {**CROUCH, "spine": 8, "twist": -.7, "hips": -.4, "by": 16.0, "tilt": 30.0, "nu": 60.0, "nl": 80.0, "wa": 90.0, "fu": 90.0, "fl": 90.0,
            "ease": "out"}),
    (0.33, {"spine": 10, "twist": .9, "hips": .75, "fheel": 27, "by": 17.0, "tilt": 40.0, "nu": 10.0, "nl": 10.0, "wa": 8.0, "nleg": g(24.0, 0.0), "mouth": 0.9,
            "fx__trail": 1.0, "fx__spark": 1.0, "fx__dust": 1.0, "ease": "in"}),
    (0.44, {"spine": 6, "twist": .5, "hips": .5, "fheel": 15, "fx__trail": 0.0, "fx__spark": 0.3}),
    (0.56, {"spine": -8, "twist": -.9, "bx": 6.0, "hips": -.8, "nheel": 26, "fheel": 0, "tilt": 20.0, "nu": -190.0, "nl": -188.0, "wa": -184.0, "nleg": g(14.0), "fleg": g(-22.0, 0.0),
            "fx__trail": 1.0, "fx__spark": 1.0, "ease": "in"}),
    (0.67, {"spine": -5, "twist": -.55, "bx": 3.0, "hips": -.45, "nheel": 13, "fx__trail": 0.0, "fx__spark": 0.3, "fx__dust": 0.3}),
    (1.0, {**HOME, "fx__dust": 0.0}),
])
_move("air_neutral", [
    # A spinning top: tucked, the blade held straight out, one full turn.
    (0.0, AIR),
    (0.14, {"nleg": a(-30.0, 60.0), "fleg": a(-10.0, 80.0), "nu": 0.0, "nl": 0.0, "wa": 0.0, "fu": 180.0, "fl": 180.0,
            "mouth": 0.8, "fx__trail": 1.0, "fx__spark": 1.0, "ease": "out"}),
    (0.71, {"spin": 360.0, "fx__trail": 1.0, "fx__spark": 0.5, "ease": "lin"}),
    (0.86, {"spin": 360.0, "fx__trail": 0.0, "fx__spark": 0.0}),
    (1.0, {**AIR, "spin": 360.0}),
], base=AIR, extra=lambda t, p: (body_arms(t, p), _spin_legs(p)))
_move("air_back", [
    # A mule kick behind it, both feet.
    (0.0, AIR),
    (0.17, {"spine": 8, "twist": .6, "hips": -.35, "tilt": 20.0, "head": 10.0, "nleg": a(30.0, 150.0), "fleg": a(50.0, 160.0), "ease": "out"}),
    (0.33, {"spine": 12, "twist": .85, "hips": -.85, "tilt": 36.0, "head": 20.0, "hx": 2.0, "nleg": a(170.0, 178.0), "fleg": a(160.0, 168.0), "mouth": 1.0,
            "fx__spark": 1.0, "ease": "in"}),
    (0.5, {"spine": 7, "twist": .5, "hips": -.45, "fx__spark": 0.3}),
    (1.0, AIR),
], base=AIR)
_move("air_up", [
    # A backflip slash, blade sweeping overhead from front to back.
    (0.0, AIR),
    (0.17, {"spine": 6, "twist": -.6, "hips": -.2, "spin": 10.0, "nu": 20.0, "nl": 20.0, "wa": 10.0, "ease": "out"}),
    (0.33, {"spine": -9, "twist": .5, "hips": .2, "spin": -20.0, "by": 5.0, "tilt": -10.0, "head": -24.0, "nu": -60.0, "nl": -70.0, "wa": -70.0, "fx__trail": 1.0,
            "ease": "in"}),
    (0.5, {"spine": -8, "twist": .9, "hips": .45, "spin": -40.0, "by": 8.0, "nu": -110.0, "nl": -120.0, "wa": -120.0, "mouth": 1.0, "fx__trail": 1.0, "fx__spark": 1.0,
           "ease": "lin"}),
    (0.67, {"spine": -3, "twist": .6, "hips": .25, "spin": -30.0, "by": 4.0, "nu": -160.0, "nl": -170.0, "wa": -178.0, "fx__trail": 1.0, "fx__spark": 0.3}),
    (0.83, {"spine": 0, "twist": .25, "hips": .1, "fx__trail": 0.0, "fx__spark": 0.0}),
    (1.0, {**AIR, "spin": 0.0}),
], base=AIR)
_move("air_down", [
    # A feet-first stomp dive.
    (0.0, AIR),
    (0.29, {"spine": -8, "twist": -.5, "hips": -.3, "y": -2.0, "tilt": -8.0, "nleg": a(-20.0, 60.0), "fleg": a(0.0, 80.0), "nu": -60.0, "nl": -80.0,
            "wa": -100.0, "fu": -100.0, "fl": -120.0, "ease": "out"}),
    (0.43, {"spine": 4, "twist": .65, "hips": .4, "y": 2.0, "tilt": 4.0, "head": 10.0, "nleg": a(95.0, 92.0), "fleg": a(88.0, 86.0), "mouth": 1.0,
            "fx__spark": 1.0, "fx__speed": 1.0, "ease": "in"}),
    (0.86, {"spine": 3, "twist": .4, "hips": .2, "y": 4.0, "fx__spark": 0.6, "fx__speed": 1.0}),
    (1.0, {**AIR, "fx__speed": 0.0, "fx__spark": 0.0}),
], base=AIR)

# Hold the blade back. The lead foot strikes as the body accelerates down.
_move("dive_stomp", [
    (0.0, AIR),
    (3 / 19, S(by=3, tilt=16, spine=8, twist=-.35, head=20, hy=-2,
               nu=-32, nl=-92, wa=-120, fu=145, fl=63,
               nleg=a(-24, 145), fleg=a(-5, 154), squint=.55, ease="out")),
    (4 / 19, S(by=-2, tilt=18, spine=7, twist=.48, head=21,
               nu=176, nl=192, wa=198, fu=138, fl=180,
               nleg=a(61, 94), fleg=a(120, 35), mouth=.6, fx__speed=.85, ease="in")),
    (8 / 19, S(by=1, tilt=14, spine=4, twist=.44, head=18,
               nu=168, nl=182, wa=186, fu=137, fl=164,
               nleg=a(68, 94), fleg=a(114, 46), mouth=.7, fx__speed=.6)),
    (13 / 19, S(by=8, tilt=18, spine=9, twist=.15, head=11,
                nu=52, nl=-7, wa=-52, fu=98, fl=133,
                nleg=a(37, 145), fleg=a(58, 137))),
    (1.0, AIR),
], base=AIR)

_move("scramble_leap", [
    (0.0, AIR),
    (3 / 22, S(by=9, tilt=11, spine=6, twist=-.5, hips=-.24, head=7,
               nu=107, nl=144, wa=162, fu=135, fl=53,
               nleg=a(-13, 137), fleg=a(49, 153), squint=.45, ease="out")),
    (4 / 22, S(by=-2, tilt=-10, spine=-9, twist=.48, hips=.22, head=-24,
               nu=-66, nl=-82, wa=-88, fu=138, fl=158,
               nleg=a(73, 133), fleg=a(108, 151), mouth=.8, fx__speed=.76, ease="in")),
    (9 / 22, S(by=1, tilt=-13, spine=-7, twist=.46, hips=.22, head=-21,
               nu=-81, nl=-96, wa=-96, fu=139, fl=154,
               nleg=a(93, 131), fleg=a(110, 149), mouth=.65, fx__speed=.47)),
    (15 / 22, S(by=4, tilt=5, spine=7, twist=.15, head=2,
                nu=83, nl=30, wa=-17, fu=100, fl=44,
                nleg=a(45, 117), fleg=a(76, 134), squint=.28)),
    (1.0, fall_special(0.0)),
], base=AIR)

_move("scrap_flail", [
    (0.0, S()),
    (2 / 21, S(by=9, bx=3, tilt=-8, spine=-9, twist=-.65, hips=-.4,
               nu=152, nl=220, wa=170, fu=111, fl=57,
               nleg=g(14), fleg=g(-12), head=-4, squint=.5, ease="out")),
    (3 / 21, S(by=10, bx=4, tilt=-9, spine=-11, twist=-.89, hips=-.45,
               nu=156, nl=225, wa=185, fu=100, fl=49,
               nleg=g(14), fleg=g(-12), head=-5, squint=.55)),
    (4 / 21, S(by=8, bx=4, tilt=-7, spine=-8, twist=-.7, hips=-.25,
               nu=169, nl=228, wa=178, fu=100, fl=49,
               nleg=g(14), fleg=g(-13), head=-1, mouth=.65, fx__trail=.65)),
    (6 / 21, S(by=7, tilt=2, spine=6, twist=.2, hips=.12,
               nu=245, nl=275, wa=291, fu=145, fl=115, fz=.8,
               nleg=g(16), fleg=g(-13), head=4, mouth=.85, fx__trail=1)),
    (7 / 21, S(by=10, tilt=19, spine=13, twist=.78, hips=.55,
               nu=356, nl=359, wa=369, fu=145, fl=119,
               nleg=g(20), fleg=g(-13), head=7, mouth=.6, fx__trail=1)),
    (9 / 21, S(by=12, tilt=22, spine=11, twist=.6, hips=.36,
               nu=404, nl=384, wa=395, fu=151, fl=111,
               nleg=g(19), fleg=g(-12), head=7, mouth=.38, fx__trail=.2)),
    (15 / 21, S(by=10, tilt=12, spine=5, twist=.2, hips=.1,
                nu=418, nl=374, wa=332, fu=126, fl=91,
                nleg=g(17), fleg=g(-11), head=4, squint=.28)),
    (1.0, S()),
])

# The selected fighter charge is a tackle, not a sword lunge. The move's
# simulation owns its fast travel, so the key poses do not add root motion.
_move("headlong_charge", [
    (0., S()),
    (3/29, S(by=8., bx=-4., tilt=20., spine=5., twist=-.4,
              hips=-.25, nu=128., nl=146., wa=168., fu=105., fl=49.,
              nleg=g(12.), fleg=g(-13.), head=-1., squint=.4)),
    (6/29, S(by=12., bx=-3., tilt=31., spine=8., twist=-.6,
              hips=-.4, nu=130., nl=145., wa=170., fu=64., fl=4.,
              nleg=g(15.), fleg=g(-14.), head=8., mouth=.35)),
    (7/29, S(by=5., bx=-3., tilt=36., spine=13., twist=.72,
              hips=.5, fheel=22., nu=105., nl=155., wa=174.,
              fu=26., fl=16., fz=1., nleg=a(39.,83.), fleg=a(134.,153.),
              head=10., mouth=.8, fx__speed=.75, ease='in')),
    (11/29, S(by=6., bx=-3., tilt=35., spine=12., twist=.65,
               hips=.45, nu=110., nl=155., wa=172., fu=31., fl=21., fz=1.,
               nleg=a(58.,97.), fleg=a(119.,149.), head=8., mouth=.7, fx__speed=.7)),
    (17/29, S(by=9., bx=-2., tilt=21., spine=7., twist=.25,
               nu=77., nl=41., wa=25., fu=95., fl=55.,
               nleg=g(20.), fleg=g(-5.), head=10., fx__dust=.6)),
    (23/29, S(by=7., tilt=13., nu=40., nl=0., wa=-20., fu=113., fl=61.,
               nleg=g(13.), fleg=g(-10.), head=3.)),
    (1., S()),
])

# A low, planted kick: the rear foot supports the body. The sword stays
# back and the dust is a separate runtime effect, not a second damage blade.
_move("dirt_kick", [
    (0., S()),
    (.10, S(by=9., bx=-5., tilt=-12., spine=-7., twist=-.6, hips=-.55,
             nu=110., nl=135., wa=152., fu=64., fl=9., nleg=g(4.,7.),
             fleg=g(-12.), head=0., mouth=.2)),
    (.20, S(by=9., bx=-3., tilt=-8., spine=-6., twist=.4, hips=.5,
             nu=130., nl=142., wa=168., fu=113., fl=50.,
             nleg=a(22.,10.), fleg=g(-12.), head=8., mouth=.6, fx__dust=.5,
             ease='in')),
    (.30, S(by=10., bx=-3., tilt=-5., spine=-4., twist=.55, hips=.6,
             nu=126., nl=145., wa=170., fu=121., fl=57.,
             nleg=a(24.,18.), fleg=g(-12.), head=10., mouth=.5, fx__dust=.5)),
    (.50, S(by=8., bx=-4., tilt=-3., spine=-3., twist=-.2, hips=-.25,
             nu=82., nl=10., wa=-10., fu=112., fl=63., nleg=g(6.,4.),
             fleg=g(-12.), head=2.)),
    (.70, S(by=6., tilt=6., nu=39., nl=2., wa=-22., fu=118., fl=64.,
             nleg=g(14.), fleg=g(-10.))),
    (1., S()),
])

# Specials.
_move("rock_toss", [
    # Neutral special: snatches a rock off the floor and lobs it.
    (0.0, {}),
    (0.25, {**CROUCH, "by": 15.0, "tilt": 34.0, "head": 20.0, "fu": 80.0, "fl": 90.0, "ease": "out"}),
    (0.375, {"by": 6.0, "tilt": -10.0, "head": -10.0, "fz": 1.0, "fu": -140.0, "fl": -170.0, "fx__rock": 0.01, "mouth": 0.8,
             "ease": "out"}),
    (0.5, {"x": 3.0, "tilt": 20.0, "head": 8.0, "fu": 10.0, "fl": 0.0, "nleg": g(18.0), "mouth": 1.0, "ease": "in"}),
    (1.0, {**HOME, "mouth": 0.6}),
], extra=lambda t, p: p.update({"fx.rock": 0.0 if t < 0.36 else min(1.0, 0.001 + (t - 0.36) / 0.64)}))
def thrust_keys(ready_t, contact_t, release_t, *, home=None):
    """A chambered thrust. The point stays in the attack lane during load.

    The body advances by simulation, not by a second large sprite offset.
    The rear foot drives the thrust, and the free hand counterbalances it.
    """
    home=idle(0.) if home is None else dict(home)
    return [
        (0., home),
        (ready_t*.52, S(by=7., bx=-3., tilt=5., spine=-8., twist=-.65,
                        hips=-.4, nu=112., nl=-13., wa=-4., fu=104., fl=43.,
                        nleg=g(13.), fleg=g(-14.), head=-4., squint=.4, ease='out')),
        (ready_t, S(by=8., bx=-4., tilt=9., spine=-9., twist=-.8,
                    hips=-.45, nheel=10., nu=127., nl=-19., wa=-5., fu=105., fl=62.,
                    nleg=g(13.), fleg=g(-14.), mouth=.15, squint=.55)),
        (contact_t, S(by=5., bx=-3., tilt=23., spine=10., twist=.8,
                      hips=.55, fheel=22., nu=3., nl=-6., wa=-3., fu=159., fl=124.,
                      nleg=g(20.), fleg=g(-14.), head=7., mouth=.7, squint=.35,
                      fx__trail=1., ease='in')),
        (release_t, S(by=6., bx=-3., tilt=21., spine=9., twist=.65,
                      hips=.45, fheel=20., nu=8., nl=-3., wa=1., fu=157., fl=119.,
                      nleg=g(20.), fleg=g(-14.), head=7., mouth=.55, fx__trail=.45)),
        (release_t+(1-release_t)*.45, S(by=8., bx=-2., tilt=10., spine=2.,
                      twist=.2, hips=.15, fheel=8., nu=70., nl=-10., wa=-18.,
                      fu=110., fl=60., nleg=g(17.), fleg=g(-12.), head=-4.)),
        (1., home),
    ]


# Same attack family as the forest spearman. Keep the fighter row length.
_move("shiv_lunge", thrust_keys(.25,.375,.625))
_move("spring_pounce", [
    # Up special: a coiled spring of a jump, blade whirling over its head.
    (0.0, {}),
    (0.22, {**CROUCH, "by": 17.0, "tilt": 20.0, "nu": 80.0, "nl": 60.0, "wa": 40.0, "ease": "out"}),
    (0.33, {"y": -3.0, "by": -2.0, "tilt": -10.0, "head": -20.0, "nleg": a(100.0, 95.0), "fleg": a(95.0, 90.0),
            "nu": -80.0, "nl": -30.0, "wa": -60.0, "fu": -100.0, "fl": -110.0, "mouth": 1.0, "fx__dust": 1.0,
            "fx__speed": 1.0, "fx__trail": 1.0, "ease": "in"}),
    (0.78, {"y": -4.0, "spin": -360.0, "fx__trail": 1.0, "fx__spark": 0.6, "fx__dust": 0.0, "ease": "lin"}),
    (1.0, {**fall_special(0.0), "y": -3.0, "spin": -360.0, "fx__trail": 0.0, "fx__spark": 0.0, "fx__speed": 0.0}),
], extra=lambda t, p: (body_arms(t, p), _spin_legs(p)))
_move("play_dead", [
    # Down special: the counter. It keels over, tongue out... and waits.
    (0.0, {}),
    (0.2, {"x": -2.0, "tilt": -20.0, "head": -26.0, "nu": -60.0, "nl": -100.0, "wa": -140.0, "fu": -120.0, "fl": -150.0,
           "mouth": 1.0, "squint": 0.8, "ease": "out"}),
    (0.4, {**ON_BACK, "y": 22.0, "dead": True, "fx__dust": 0.8, "ease": "in"}),
    (0.6, {**ON_BACK, "dead": True, "fx__dust": 0.0, "squint": 0.0}),
    (0.8, {**ON_BACK, "dead": False, "squint": 0.0, "head": -70.0}),
    (1.0, {**CROUCH, "by": 14.0}),
])
_move("play_dead_strike", [
    # ...and springs up stabbing whoever fell for it.
    (0.0, {**ON_BACK, "dead": False, "squint": 0.0}),
    (0.14, {**CROUCH, "by": 15.0, "nu": 150.0, "nl": 170.0, "wa": 170.0, "squint": 0.6, "mouth": 1.0, "ease": "out"}),
    (0.29, {"x": 5.0, "y": -2.0, "by": 0.0, "tilt": 30.0, "head": 16.0, "nu": 4.0, "nl": 0.0, "wa": -4.0,
            "nleg": g(28.0, 6.0), "fleg": g(-2.0, 10.0), "fx__trail": 1.0, "fx__spark": 1.0, "fx__flash": 1.0,
            "ease": "in"}),
    (0.43, {"fx__trail": 0.0, "fx__spark": 0.4, "fx__flash": 0.3}),
    (0.71, {**HOME, "x": 3.0, "fx__spark": 0.0, "fx__flash": 0.0}),
    (1.0, {**HOME, "x": 2.0}),
])
_move("goblin_frenzy", [
    # Final smash: a cackling blur of stabs, then a leaping finisher.
    (0.0, {}),
    (0.08, {**CROUCH, "by": 15.0, "mouth": 1.0, "squint": 0.6, "fx__charge": 1.0}),
    *[(0.15 + k * 0.08, {"x": 2.0 + 2.0 * (k % 2), "tilt": 24.0 - 10.0 * (k % 2), "by": 6.0,
                         "nu": (4.0 if k % 2 == 0 else 60.0), "nl": (0.0 if k % 2 == 0 else 150.0),
                         "wa": (-4.0 + 10.0 * (k % 3) if k % 2 == 0 else 20.0), "fx__trail": float(k % 2 == 0),
                         "fx__spark": float(k % 2 == 0), "fx__speed": 1.0, "fx__charge": 0.0, "ease": "in"})
      for k in range(7)],
    (0.77, {"x": 2.0, "y": -4.0, "tilt": -12.0, "nu": -120.0, "nl": -150.0, "wa": -175.0, "fx__trail": 0.0,
            "fx__spark": 0.0, "nleg": a(70.0, 130.0), "fleg": a(120.0, 150.0), "ease": "out"}),
    (0.85, {"x": 2.0, "y": 0.0, "by": 9.0, "tilt": 34.0, "nu": 40.0, "nl": 50.0, "wa": 70.0, "nleg": g(24.0),
            "fleg": g(2.0), "fx__trail": 1.0, "fx__spark": 1.0, "fx__shock": 1.0, "fx__speed": 0.0, "ease": "in"}),
    (1.0, {**HOME, "x": 2.0, "mouth": 1.0, "fx__shock": 0.0}),
])

# Grabs: the far hand grabs, the near hand stabs.
_move("grab", [
    (0.0, {}),
    (0.33, {"x": 4.0, "by": 6.0, "tilt": 22.0, "head": 10.0, "fz": 1.0, "fu": 0.0, "fl": -4.0, "nu": 150.0, "nl": -150.0,
            "wa": -140.0, "nleg": g(20.0), "mouth": 0.8, "ease": "in"}),
    (1.0, GRAB_HOLD),
])
# Plant the near foot. Keep the knife behind the reaching hand.
COLLAR = {**GRAB_HOLD, "x": 6.0, "by": 9.0, "tilt": 28.0, "head": 10.0,
          "fu": 23.0, "fl": 12.0, "nu": 154.0, "nl": 179.0, "wa": 166.0,
          "nleg": g(23.0), "fleg": g(-20.0), "mouth": 0.8}
_move("grab_dash", [
    (0.0, run(0.25)),
    (1 / 11, {"by": 8.0, "tilt": 18.0, "nu": 144.0, "nl": 169.0, "wa": 152.0,
              "fu": 42.0, "fl": -48.0, "nleg": g(18.0, 4.0), "fleg": g(-16.0)}),
    (2 / 11, COLLAR),
    (3 / 11, {**COLLAR, "by": 11.0, "head": 6.0}),
    (5 / 11, {**GRAB_HOLD, "x": 4.0, "tilt": 20.0, "nleg": g(19.0), "fleg": g(-16.0)}),
    (8 / 11, {**GRAB_HOLD, "fu": 24.0, "fl": -38.0, "tilt": 6.0}),
    (1.0, HOME),
])
_move("pummel", [
    # A bite.
    (0.0, GRAB_HOLD),
    (0.25, {**GRAB_HOLD, "hx": 0.0, "head": -10.0, "mouth": 1.0, "ease": "out"}),
    (0.5, {**GRAB_HOLD, "hx": 5.0, "head": 20.0, "mouth": 0.0, "fx__spark": 0.8, "ease": "in"}),
    (1.0, GRAB_HOLD),
], base=GRAB_HOLD)
_move("grab_release", [(0.0, GRAB_HOLD), (0.5, {**GRAB_HOLD, "fu": -30.0, "fl": -60.0, "x": 2.0}), (1.0, HOME)],
      base=GRAB_HOLD)
_move("throw_forward", [
    (0.0, GRAB_HOLD),
    (0.25, {**GRAB_HOLD, "x": -3.0, "tilt": -6.0, "fu": 60.0, "fl": 100.0, "nu": -110.0, "nl": -140.0, "wa": -170.0,
            "ease": "out"}),
    (0.375, {"x": 6.0, "tilt": 30.0, "head": 16.0, "fu": 0.0, "fl": 0.0, "nu": 30.0, "nl": 50.0, "wa": 70.0,
             "nleg": g(22.0), "mouth": 1.0, "fx__trail": 1.0, "fx__spark": 1.0, "ease": "in"}),
    (0.5, {"fx__trail": 0.0, "fx__spark": 0.3}),
    (1.0, HOME),
], base=GRAB_HOLD)
_move("throw_back", [
    (0.0, GRAB_HOLD),
    (0.25, {**GRAB_HOLD, "fu": -60.0, "fl": -80.0, "tilt": 6.0, "ease": "out"}),
    (0.5, {"x": -4.0, "tilt": -26.0, "head": -20.0, "fu": -150.0, "fl": -170.0, "nu": 160.0, "nl": 170.0, "wa": 176.0,
           "nleg": g(18.0, 2.0), "fleg": g(-16.0), "mouth": 1.0, "ease": "in"}),
    (0.625, {"fu": 170.0, "fl": 175.0, "fx__trail": 1.0, "fx__spark": 1.0}),
    (0.75, {"fx__trail": 0.0, "fx__spark": 0.0}),
    (1.0, HOME),
], base=GRAB_HOLD)
_move("throw_up", [
    (0.0, GRAB_HOLD),
    (0.25, {**GRAB_HOLD, "by": 12.0, "tilt": 20.0, "fu": 40.0, "fl": 60.0, "ease": "out"}),
    (0.375, {"y": -1.0, "by": 0.0, "tilt": -10.0, "head": -20.0, "fu": -90.0, "fl": -95.0, "ease": "in"}),
    (0.5, {"nu": -80.0, "nl": -90.0, "wa": -95.0, "mouth": 1.0, "fx__trail": 1.0, "fx__spark": 1.0, "ease": "in"}),
    (0.625, {"y": 0.0, "fx__trail": 0.0, "fx__spark": 0.3}),
    (1.0, HOME),
], base=GRAB_HOLD)
_move("throw_down", [
    (0.0, GRAB_HOLD),
    (0.25, {**GRAB_HOLD, "y": -3.0, "tilt": 0.0, "fu": -60.0, "fl": -80.0, "ease": "out"}),
    (0.375, {"y": 0.0, "by": 12.0, "tilt": 36.0, "head": 20.0, "fu": 80.0, "fl": 90.0, "fx__shock": 1.0, "ease": "in"}),
    (0.5, {"nu": -100.0, "nl": -130.0, "wa": -150.0, "fx__shock": 0.3}),
    (0.625, {"y": -6.0, "by": 4.0, "nleg": a(90.0, 90.0), "fleg": a(95.0, 95.0), "mouth": 1.0, "ease": "out"}),
    (0.75, {"y": 0.0, "nleg": g(16.0), "fleg": g(-10.0), "fx__spark": 1.0, "fx__dust": 1.0, "fx__shock": 0.0,
            "ease": "in"}),
    (1.0, HOME),
], base=GRAB_HOLD)
_move("grabbed_pummel", [
    (0.0, grabbed(0.0)),
    (0.33, {**grabbed(0.0), "tilt": -24.0, "head": -30.0, "squint": 1.0, "ease": "out"}),
    (1.0, {**grabbed(0.0)}),
])
_move("grab_escape", [
    (0.0, grabbed(0.0)),
    (0.4, {"x": -6.0, "y": -4.0, "tilt": -20.0, "nleg": a(-20.0, 40.0), "fleg": a(0.0, 60.0), "nu": 140.0, "nl": 160.0,
           "wa": 170.0, "fu": 140.0, "fl": 160.0, "mouth": 0.8, "ease": "out"}),
    (0.7, {**CROUCH, "x": -6.0}),
    (1.0, {**HOME, "x": -4.0}),
])

# Ledge.
_move("ledge_catch", [(0.0, {**fall(0.0)}), (0.5, {**HANG, "y": 12.0, "ease": "out"}), (1.0, HANG)])
_move("ledge_getup", [
    (0.0, HANG),
    (0.33, {**HANG, "y": -8.0, "tilt": 20.0, "nu": 60.0, "nl": 40.0, "wa": -20.0, "fu": 60.0, "fl": 40.0,
            "nleg": a(-20.0, 80.0), "fleg": a(0.0, 90.0), "ease": "out"}),
    (0.66, {**CROUCH, "y": -22.0, "nleg": g(18.0, 22.0), "fleg": g(4.0, 22.0)}),
    (1.0, {**HOME, "y": -26.0, "nleg": g(18.0, 26.0), "fleg": g(-4.0, 26.0)}),
])
_move("ledge_attack", [
    (0.0, HANG),
    (0.33, {**HANG, "y": -14.0, "tilt": 24.0, "nu": 160.0, "nl": 170.0, "wa": 176.0, "fu": 60.0, "fl": 40.0,
            "nleg": a(-20.0, 80.0), "fleg": a(0.0, 90.0), "ease": "out"}),
    (0.5, {**CROUCH, "y": -24.0, "x": 0.0, "nu": 10.0, "nl": 10.0, "wa": 6.0, "nleg": g(22.0, 26.0), "fleg": g(2.0, 26.0),
           "mouth": 1.0, "fx__trail": 1.0, "fx__spark": 1.0, "ease": "in"}),
    (0.67, {"fx__trail": 0.0, "fx__spark": 0.3}),
    (1.0, {**HOME, "y": -26.0, "nleg": g(18.0, 26.0), "fleg": g(-4.0, 26.0)}),
])
_move("ledge_roll", [
    (0.0, HANG),
    (0.25, {**HANG, "y": -12.0, "tilt": 30.0, "nleg": a(-30.0, 60.0), "fleg": a(-10.0, 80.0), "ease": "out"}),
    (0.75, {"x": 7.0, "y": -18.0, "spin": 320.0, "ease": "lin"}),
    (0.9, {**CROUCH, "x": 8.0, "y": -26.0, "spin": 360.0, "nleg": g(24.0, 26.0), "fleg": g(2.0, 26.0)}),
    (1.0, {**HOME, "x": 8.0, "y": -26.0, "spin": 360.0, "nleg": g(24.0, 26.0), "fleg": g(0.0, 26.0)}),
], extra=lambda t, p: _spin_legs(p))
_move("ledge_jump", [
    (0.0, HANG),
    (0.33, {**HANG, "y": 0.0, "nleg": a(-20.0, 60.0), "fleg": a(0.0, 70.0), "ease": "out"}),
    (0.66, {**AIR, "y": -10.0, "tilt": -6.0, "head": -16.0, "nu": -60.0, "nl": -40.0, "wa": -80.0, "fu": -100.0,
            "fl": -110.0, "nleg": a(100.0, 100.0), "fleg": a(90.0, 95.0), "mouth": 1.0, "ease": "out"}),
    (1.0, {**AIR, "y": -12.0}),
])
_move("ledge_drop", [(0.0, HANG), (0.5, {**fall(0.0), "y": 6.0, "ease": "out"}), (1.0, {**fall(0.25), "y": 10.0})])

# Items (the item rides the far hand).
_move("brain_windup", [
    (0.0, SCAVENGER_BRACE),
    (0.5, {**SCAVENGER_BRACE, "by": 6.0, "squint": 0.9}),
    (1.0, SCAVENGER_BRACE),
])
_move("shoot", [
    (0.0, SCAVENGER_BRACE),
    (0.25, {**SCAVENGER_BRACE, "bx": -5.0, "spine": -9.0, "fl": -24.0, "mouth": 0.6, "ease": "out"}),
    (0.75, {**SCAVENGER_BRACE, "by": 7.0, "fu": 56.0, "fl": 18.0}),
    (1.0, {**SCAVENGER_BRACE, "by": 3.0, "tilt": 3.0, "fu": 46.0, "fl": 12.0}),
])

BOW_DRAWN = S(by=2.0, bx=-1.0, tilt=-7.0, head=-3.0, nu=-6.0, nl=-4.0,
              fu=90.0, fl=-46.0, wa=0.0, fz=1.0, grip=1.0, bow_pull=23.0,
              nleg=g(16.0), fleg=g(-11.0), squint=0.75, arrow_nocked=True)
_move("bow_shot", [
    (0.0, {**HOME, "bow_pull": 3.0}),
    (3/15, {**BOW_DRAWN, "nu": 4.0, "nl": -7.0, "bow_pull": 4.0,
            "bx": 0.0, "tilt": 4.0, "squint": 0.3}),
    (7/15, BOW_DRAWN),
    (9/15, {**BOW_DRAWN, "squint": 0.9}),
    (10/15, {**BOW_DRAWN, "fu": 140.0, "fl": -82.0, "grip": 0.0,
             "arrow_nocked": False, "ease": "hold"}),
    (12/15, {**BOW_DRAWN, "nu": 15.0, "nl": 6.0, "wa": -16.0, "fz": 0.0,
             "fu": 132.0, "fl": 40.0, "grip": 0.0, "arrow_nocked": False, "squint": 0.4}),
    (1.0, HOME),
])

BOW_BRACE = S(by=7.0, bx=-3.0, tilt=-8.0, nu=52.0, nl=-58.0, wa=-57.0,
              fu=102.0, fl=-37.0, fz=1.0, nleg=g(15.0), fleg=g(-11.0), squint=0.6)
BOW_PUSH = S(by=5.0, bx=3.0, tilt=22.0, nu=-7.0, nl=8.0, wa=12.0,
             fu=56.0, fl=-12.0, fz=1.0, nleg=g(15.0), fleg=g(-11.0), mouth=0.6)
_move("bow_shove", [
    (0.0, HOME),
    (4/14, BOW_BRACE),
    (5/14, BOW_BRACE),
    (6/14, {**BOW_PUSH, "ease": "in"}),
    (7/14, BOW_PUSH),
    (8/14, {**BOW_PUSH, "by": 6.0, "bx": 0.0, "tilt": 8.0, "wa": 7.0,
             "nleg": g(15.0), "fleg": g(-15.0, 4.0)}),
    (11/14, {**BOW_BRACE, "by": 10.0, "bx": -1.0, "fleg": g(-11.0), "nleg": g(24.0, 4.0)}),
    (1.0, HOME),
])

STAFF_RAISED = S(bx=-3.0, by=2.0, tilt=-12.0, head=-6.0,
                 nu=-79.0, nl=-54.0, wa=-91.0, fu=33.0, fl=-22.0, fz=1.0,
                 nleg=g(16.0), fleg=g(-12.0), squint=0.65)
STAFF_POINT = S(bx=2.0, by=7.0, tilt=18.0, head=5.0,
                nu=12.0, nl=-7.0, wa=17.0, fu=-5.0, fl=-24.0, fz=1.0,
                nleg=g(16.0), fleg=g(-12.0), squint=0.7)
_move("staff_ward", [
    (0.0, HOME),
    (3/21, {**STAFF_RAISED, "fx__charge": 0.9}),
    (6/21, {**STAFF_POINT, "fx__charge": 0.65}),
    (11/21, {**STAFF_POINT, "fx__charge": 0.95}),
    (12/21, {**STAFF_POINT, "wa": 24.0, "by": 9.0, "fx__charge": 0.0, "ease": "in"}),
    (15/21, {**STAFF_POINT, "nu": 28.0, "nl": 22.0, "wa": 47.0, "fx__charge": 0.0}),
    (1.0, HOME),
])
_move("staff_knock", [
    (0.0, HOME),
    (4/14, STAFF_RAISED),
    (5/14, STAFF_RAISED),
    (6/14, {**STAFF_POINT, "wa": 24.0, "mouth": 0.6, "ease": "hold"}),
    (7/14, {**STAFF_POINT, "wa": 34.0, "nleg": g(16.0)}),
    (10/14, {**STAFF_POINT, "nu": 33.0, "nl": 20.0, "wa": 65.0, "mouth": 0.0}),
    (1.0, HOME),
])
_move("item_pickup", [
    (0.0, {}),
    (0.4, {**CROUCH, "by": 16.0, "tilt": 40.0, "head": 24.0, "fu": 80.0, "fl": 85.0, "ease": "out"}),
    (1.0, {**item_hold(0.0)}),
])
_move("item_heavy_pickup", [
    (0.0, {}),
    (0.3, {**CROUCH, "by": 17.0, "tilt": 30.0, "wpn": 0.0, "nu": 80.0, "nl": 90.0, "fu": 85.0, "fl": 95.0,
           "ease": "out"}),
    (0.6, {"by": 12.0, "tilt": 10.0, "nu": 20.0, "nl": -20.0, "fu": 10.0, "fl": -30.0, "mouth": 1.0, "squint": 0.8}),
    (1.0, {**item_heavy_carry(0.0)}),
])
_move("item_throw", [
    (0.0, {**item_hold(0.0)}),
    (0.33, {"x": -3.0, "tilt": -12.0, "head": -10.0, "fu": -150.0, "fl": -170.0, "ease": "out"}),
    (0.5, {"x": 3.0, "tilt": 22.0, "head": 10.0, "fu": 6.0, "fl": 0.0, "nleg": g(18.0), "mouth": 1.0, "ease": "in"}),
    (1.0, HOME),
])
_move("item_drop", [(0.0, {**item_hold(0.0)}), (0.5, {"fu": 70.0, "fl": 80.0, "by": 6.0, "ease": "out"}), (1.0, HOME)])

#: Where in `item_draw` the hand closes on the item: the game makes the item
#: in the hand at this fraction of the row (its draw gesture's beat, 0.26 s of
#: 0.48 s, `ambition_platformer2d_actor::body::direction::items::DRAW`). Before
#: it the hand is empty; after it the item rides the hand out of the pouch.
ITEM_DRAW_GRIP_AT = 0.54

# A draw from the pouch at the back of the belt. The item rides the far hand,
# which is drawn behind the body, so the draw reads as a reach behind the
# hip and a pull forward: the near arm swings its weapon back out of the way
# (as `item_hold` carries it), the head drops toward the pouch, the far hand
# closes on the item at the grip, then brings it round into the carry. Not a
# pickup: the body stays upright and nothing is taken from the floor.
_move("item_draw", [
    (0.0, {}),
    (0.25, {"x": -1.0, "by": 2.0, "tilt": 4.0, "head": 12.0, "nu": 150.0, "nl": -150.0, "wa": -140.0,
            "fu": 150.0, "fl": 130.0, "ease": "out"}),
    (ITEM_DRAW_GRIP_AT, {"x": -2.0, "by": 3.0, "tilt": 6.0, "head": 16.0, "nu": 150.0, "nl": -150.0,
                         "wa": -140.0, "fu": 158.0, "fl": 140.0, "squint": 0.4}),
    (0.78, {"x": 0.0, "by": 2.0, "tilt": 0.0, "head": 2.0, "nu": 150.0, "nl": -150.0, "wa": -140.0,
            "fu": 70.0, "fl": 35.0, "mouth": 0.4, "ease": "in"}),
    (1.0, {**item_hold(0.0)}),
])
_move("item_swing", [
    (0.0, {**item_hold(0.0)}),
    (0.33, {"x": -2.0, "tilt": -8.0, "fu": -120.0, "fl": -150.0, "ease": "out"}),
    (0.5, {"x": 4.0, "tilt": 24.0, "fu": 20.0, "fl": 40.0, "nleg": g(20.0), "mouth": 1.0, "ease": "in"}),
    (0.67, {"fu": 40.0, "fl": 60.0}),
    (1.0, {**item_hold(0.0)}),
])

# Presentation.
_move("taunt", [
    # Cackling: doubled over, slapping its knee, then a tongue-out wiggle.
    (0.0, {}),
    (0.11, {"by": 5.0, "tilt": 30.0, "head": 20.0, "fu": 80.0, "fl": 70.0, "mouth": 1.0, "squint": 0.9, "ease": "out"}),
    (0.22, {"by": 8.0, "tilt": 36.0, "fu": 60.0, "fl": 110.0, "fx__flash": 0.4}),
    (0.33, {"by": 4.0, "tilt": 26.0, "fu": 90.0, "fl": 60.0, "fx__flash": 0.0}),
    (0.44, {"by": 8.0, "tilt": 36.0, "fu": 60.0, "fl": 110.0, "fx__flash": 0.4}),
    (0.56, {"by": 2.0, "tilt": -10.0, "head": -16.0, "nu": -70.0, "nl": -90.0, "wa": -90.0, "fu": -100.0, "fl": -80.0,
            "fx__flash": 0.0, "ease": "out"}),
    (0.67, {"x": -2.0, "tilt": -16.0, "head": -10.0}),
    (0.78, {"x": 2.0, "tilt": -4.0, "head": -22.0}),
    (0.89, {"x": -2.0, "tilt": -16.0, "head": -10.0}),
    (1.0, {**HOME, "mouth": 0.6}),
])
_move("entrance", [
    # Pops out of a hole in the ground.
    (0.0, {**buried(0.0), "y": 30.0, "fx__mound": 1.0, "mouth": 0.0}),
    (0.3, {**buried(0.0), "y": 18.0, "fx__dust": 1.0, "ease": "out"}),
    (0.5, {**AIR, "y": -5.0, "nu": -60.0, "nl": -40.0, "wa": -80.0, "fu": -100.0, "fl": -110.0, "mouth": 1.0,
           "fx__mound": 0.6, "ease": "out"}),
    (0.7, {**CROUCH, "y": 0.0, "by": 14.0, "fx__mound": 0.0, "fx__dust": 0.8, "ease": "in"}),
    (0.85, {**HOME, "wa": -60.0, "mouth": 1.0, "squint": 0.5, "fx__dust": 0.0}),
    (1.0, {**HOME, "mouth": 0.4}),
])


def _spin_legs(p: Pose) -> None:
    """Angle-mode legs keyed in the body's frame turn with a spin; planted
    legs stay planted."""
    s = float(p.get("spin", 0.0))
    for k in ("nleg", "fleg"):
        leg = p.get(k)
        if isinstance(leg, tuple) and leg[0] == "a":
            p[k] = ("a", leg[1] + s, leg[2] + s)


# Movement-derived attacks and the selected aerial use the same authored
# pose vocabulary. Import at the end to avoid a second rig or cyclic imports.
from . import _goblin_movement_attacks as MOVEMENT_COMBAT
from ._goblin_motion import MOVEMENT_ATTACKS
for _name in MOVEMENT_ATTACKS:
    MOVES[_name] = MOVEMENT_COMBAT.candidate(_sys.modules[__name__], _name)
MOVES['air_forward'] = MOVEMENT_COMBAT.forward_air(_sys.modules[__name__])
# Landing lag is a movement transition, not a fresh damaging attack.
_move('air_land',locomotion_keys('land'))


LOOPS: Dict[str, Callable[[float], Pose]] = {
    "idle": idle, "walk": walk, "run": run, "dash": dash, "talk": talk, "interact": interact, "block": block,
    "crouch": crouch, "crouch_walk": crouch_walk, "fall": fall, "fall_special": fall_special, "tumble": tumble,
    "teeter": teeter, "prone": prone, "prone_face_up": prone_face_up, "prone_face_down": prone_face_down,
    "dizzy": dizzy, "sleep": sleep, "buried": buried, "smash_charge": smash_charge,
    "grab_hold": grab_hold, "grabbed": grabbed, "ledge_grab": ledge_grab, "item_hold": item_hold,
    "item_heavy_carry": item_heavy_carry, "victory_hold": victory_hold, "loss": loss,
}

CLIPS: Dict[str, Callable[[float], Pose]] = {**LOOPS, **MOVES}
FRAMES: Dict[str, int] = {name: n for name, n, _ms in GOBLIN_ROWS}


#: The rows that stay on the floor while both feet leave it.
FLOOR_ROWS = frozenset({"roll", "roll_back", "getup_roll", "tech_roll", "dash_attack", "headlong_charge"})


def clip_time(animation: str, frame_index: int, frame_count: int) -> float:
    """Loops sample ``i / n``; one-shots ``i / (n - 1)``."""
    n = max(1, frame_count)
    if animation in GOBLIN_LOOPS:
        return (frame_index % n) / n
    return frame_index / max(1, n - 1)


@lru_cache(maxsize=4096)
def _cached(animation: str, t: float) -> Tuple[Tuple[str, Value], ...]:
    p = CLIPS[animation](t)
    if animation in FLOOR_ROWS:
        p = {**p, "floor": 1.0}
    return tuple(p.items())


def pose(animation: str, t: float) -> Pose:
    """The goblin's pose for ``animation`` at clip time ``t``."""
    return dict(_cached(animation, round(t, 6)))


__all__ = ["CLIPS", "STANCE", "clip_time", "pose"]
