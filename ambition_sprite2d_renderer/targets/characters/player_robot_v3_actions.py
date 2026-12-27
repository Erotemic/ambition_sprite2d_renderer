"""Player Robot v3's plain actions, posed as whole-body keys.

These rows were borrowed from the robot family, whose limbs are shorter than
Scout's: the jump rose at attention, the guard hung its hands at its hips, the
slide stood up. Each one here says what it is in its outline alone.

The sword rows at the end drew the family's line-blade. They are strikes with
Scout's own sword, so the sheet has one sword.

Data plus maths: the rig builder gives ``ACTIONS`` to ``author_strikes``.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Callable, Dict, List, Tuple

from .player_robot_v3_body import RigBody
from .player_robot_v3_strikes import Key, calm, crouched, jab, rest


def _arm(body: RigBody, upper: float, lower: float) -> Tuple[float, float, float]:
    """The near arm with no sword: the hand keeps its rest angle on the forearm."""
    return upper, lower, lower - body.arm_rest["near"].lower


def _still(body: RigBody, at: float, *, ease: str = "in") -> Key:
    near, far = body.arm_rest["near"], body.arm_rest["far"]
    return Key(at=at, near=_arm(body, near.upper, near.lower), far=(far.upper, far.lower), blade=0.0, ease=ease)


# -- the jump ----------------------------------------------------------------------


def _coil(body: RigBody, at: float, depth: float, ease: str) -> Key:
    """Sunk on the legs with the arms swung back."""
    return Key(at=at, near=_arm(body, 125.0 + 40.0 * depth, 105.0 + 45.0 * depth),
               far=(45.0 + 75.0 * depth, 74.0 + 30.0 * depth), torso=13.0 * depth, head=-1.0 * depth,
               drop=11.0 * depth, squash=1.0 - 0.09 * depth, head_sink=3.0 * depth,
               head_squash=1.0 - 0.12 * depth, blade=0.0, ease=ease)


def jump_squat(body: RigBody) -> List[Key]:
    """The coil. The game shows only its first few frames, so it is deep at once."""
    return [_coil(body, 0.0, 0.55, "in"), _coil(body, 0.3, 1.0, "out"), _coil(body, 1.0, 0.9, "smooth")]


def jump(body: RigBody) -> List[Key]:
    """Off the toes with the arms thrown up, one knee drawn up at the top, then
    open toward the fall. The game moves the body, so the row does not rise."""
    return [
        Key(at=0.0, near=_arm(body, 150.0, 130.0), far=(20.0, -10.0), torso=7.0, head=-6.0, drop=-3.0,
            squash=1.05, feet={"near": (-6.0, -2.0, 34.0), "far": (-3.0, -2.0, 34.0)}, air=True, blade=0.0),
        Key(at=0.2, near=_arm(body, 216.0, 232.0), far=(-40.0, -66.0), torso=3.0, head=-9.0, drop=-6.0,
            squash=1.08, feet={"near": (-6.0, -1.5, 40.0), "far": (2.0, 3.0, 26.0)}, air=True, blade=0.0, ease="out"),
        Key(at=0.5, near=_arm(body, 204.0, 222.0), far=(-30.0, -58.0), torso=2.0, head=-6.0, drop=-6.5,
            squash=1.03, feet={"near": (-7.0, 2.0, 38.0), "far": (6.0, 10.0, 6.0)}, air=True, blade=0.0),
        Key(at=1.0, near=_arm(body, 206.0, 214.0), far=(-24.0, -30.0), torso=0.0, head=-2.0, drop=-5.0,
            feet={"near": (-5.0, 3.0, 20.0), "far": (5.0, 6.0, 4.0)}, air=True, blade=0.0),
    ]


# -- the guard ---------------------------------------------------------------------


def _guard(body: RigBody, at: float, *, breath: float = 0.0, push: float = 0.0, ease: str = "smooth") -> Key:
    """Braced behind both forearms, on wide feet. ``push`` drives it back."""
    return Key(at=at, near=_arm(body, 38.0 - 3.0 * push, -58.0 - 6.0 * breath), far=(18.0, -72.0 - 6.0 * breath),
               torso=9.0 - 14.0 * push, head=3.0 - 12.0 * push, lunge=-1.0 - 7.0 * push,
               drop=6.0 + 0.8 * breath + 1.5 * push, squash=0.96, shoulder=5.0, head_sink=2.0,
               feet={"near": (-6.0, 0.0, 0.0), "far": (6.0, 0.0, 0.0)}, blade=0.0, ease=ease, arm_in_front=True)


def shield_raise(body: RigBody) -> List[Key]:
    return [_still(body, 0.0), _guard(body, 0.55, ease="out"), _guard(body, 1.0)]


def block(body: RigBody) -> List[Key]:
    """The held guard, breathing. A loop."""
    return [_guard(body, i / 6.0, breath=math.sin(math.tau * i / 6.0), ease="linear") for i in range(7)]


def shield_release(body: RigBody) -> List[Key]:
    return [_guard(body, 0.0), _still(body, 0.75, ease="smooth"), _still(body, 1.0)]


def shield_hit(body: RigBody) -> List[Key]:
    """The guard is driven back and holds."""
    return [_guard(body, 0.0, push=0.6), _guard(body, 0.2, push=1.0, ease="out"), _guard(body, 1.0)]


def parry(body: RigBody) -> List[Key]:
    """The near forearm bats the blow up and away, out of the guard."""
    wide = {"near": (-6.0, 0.0, 0.0), "far": (9.0, 0.0, 0.0)}
    swat = Key(at=0.12, near=_arm(body, -14.0, -48.0), far=(120.0, 80.0), torso=13.0, head=0.0, lunge=5.0,
               drop=4.0, squash=1.03, shoulder=8.0, feet=wide, turn="profile", blade=0.0, ease="out",
               arm_in_front=True)
    return [
        _guard(body, 0.0),
        swat,
        replace(swat, at=0.5, near=_arm(body, -24.0, -66.0), torso=11.0, ease="out"),
        _guard(body, 1.0),
    ]


# -- getting out of the way --------------------------------------------------------


def slide(body: RigBody) -> List[Key]:
    """On its seat with both boots ahead, propped on the hand behind it."""
    def low(at: float, u: float, ease: str) -> Key:
        return Key(at=at, near=_arm(body, 146.0 - 2.0 * u, 112.0), far=(-12.0 - 8.0 * u, -34.0), torso=-27.0 * u,
                   head=-9.0 * u, lunge=-7.0 * u, drop=15.0 * u, squash=0.96, head_sink=2.0,
                   feet={"near": (16.0 * u, 0.5, -20.0 * u), "far": (15.0 * u, 3.0 * u, -30.0 * u)},
                   blade=0.0, ease=ease)
    return [low(0.0, 0.7, "in"), low(0.25, 1.0, "out"), low(1.0, 0.94, "linear")]


def spot_dodge(body: RigBody) -> List[Key]:
    """The body is pulled back out of the way over planted boots, and returns."""
    back = Key(at=0.3, near=_arm(body, 158.0, 128.0), far=(24.0, -8.0), torso=-25.0, head=-19.0, lunge=-9.0,
               drop=5.0, squash=0.96, shoulder=-6.0, feet={"far": (4.0, 0.0, -10.0)}, turn="open", blade=0.0,
               ease="out")
    return [_still(body, 0.0), back, replace(back, at=0.62, torso=-23.0, head=-16.0, ease="linear"),
            _still(body, 1.0, ease="smooth")]


# -- winning -----------------------------------------------------------------------


def _cheer(body: RigBody, at: float, rise: float, ease: str) -> Key:
    """Both arms thrown wide, off the floor by ``rise``. The head hides a hand
    held straight up, so each hand goes out past an edge of it."""
    toes = 26.0 if rise > 0.0 else 0.0
    return Key(at=at, near=_arm(body, 200.0, 224.0), far=(0.0, -30.0), torso=-3.0, head=-8.0, drop=-rise,
               squash=1.05, feet={"near": (-2.0, rise, toes), "far": (2.0, rise, toes)}, blade=0.0,
               shoulder=-5.0, ease=ease)


def _pump(body: RigBody, at: float, u: float) -> Key:
    """Rocking between the raised hands: ``u`` is -1 (back) to 1 (forward)."""
    lift = abs(u)
    return Key(at=at, near=_arm(body, 188.0 - 22.0 * u, 214.0 - 26.0 * u), far=(12.0 - 16.0 * u, -16.0 - 26.0 * u),
               torso=6.0 * u, head=7.0 * u, lunge=2.0 * u, drop=3.5 - 4.0 * lift, squash=0.97 + 0.05 * lift,
               shoulder=-5.0, blade=0.0, ease="linear",
               feet={"near": (-3.0, 2.0 * max(0.0, u), 14.0 * max(0.0, u)),
                     "far": (4.0, 2.0 * max(0.0, -u), -10.0 * max(0.0, -u))})


def celebrate(body: RigBody) -> List[Key]:
    """A hop with both arms thrown wide, into the rocking of `victory_hold`."""
    return [_still(body, 0.0), _coil(body, 0.16, 0.8, "out"), _cheer(body, 0.36, 13.0, "out"),
            _cheer(body, 0.5, 11.0, "smooth"), replace(_cheer(body, 0.64, 0.0, "in"), drop=4.0),
            _pump(body, 0.84, 1.0), _pump(body, 1.0, 0.0)]


def victory_hold(body: RigBody) -> List[Key]:
    """Rocking from boot to boot with the arms wide. A loop."""
    return [_pump(body, i / 8.0, math.sin(math.tau * i / 8.0)) for i in range(9)]


# -- the charge --------------------------------------------------------------------


def charge(body: RigBody) -> List[Key]:
    """Braced, with both hands round the light it gathers in front of its chest."""
    def held(at: float, u: float) -> Key:
        return Key(at=at, near=_arm(body, 46.0, 2.0 - 3.0 * u), far=(30.0, 14.0 - 3.0 * u), torso=7.0, head=-2.0 + u,
                   drop=6.0 + u, squash=0.96, shoulder=4.0, blade=0.0, ease="linear", arm_in_front=True,
                   feet={"near": (-6.0, 0.0, 0.0), "far": (6.0, 0.0, 0.0)}, face="strain")
    return [held(i / 8.0, math.sin(math.tau * i / 8.0)) for i in range(9)]


# -- the sword, from the floor and the ledge ---------------------------------------


def _low_sweep(body: RigBody, start: Key) -> List[Key]:
    """Up out of ``start`` with one low cut ahead. Active 0.12-0.20 of 0.42 s."""
    step = {"near": (-4.0, 0.0, 0.0), "far": (8.0, 0.0, 0.0)}
    return [
        start,
        Key(at=0.26, near=(158.0, 176.0, -150.0), far=(40.0, 10.0), torso=12.0, head=0.0, lunge=-2.0, drop=10.0,
            squash=0.93, shoulder=-4.0, head_sink=2.0, feet=step, turn="open", ease="in"),
        Key(at=0.36, near=(42.0, 24.0, 14.0), far=(150.0, 125.0), torso=20.0, head=5.0, lunge=6.0, drop=9.0,
            squash=0.97, shoulder=8.0, head_sink=2.0, feet=step, turn="profile", ease="out"),
        Key(at=0.5, near=(16.0, -6.0, -20.0), far=(160.0, 140.0), torso=15.0, head=3.0, lunge=6.0, drop=7.0,
            shoulder=7.0, feet=step, turn="profile"),
        Key(at=0.68, near=(70.0, 60.0, 30.0), far=(110.0, 100.0), torso=8.0, head=2.0, lunge=3.0, drop=4.0,
            shoulder=3.0, feet={"far": (4.0, 0.0, 0.0)}, blade=0.0),
        rest(body, 1.0),
    ]


def getup_attack(body: RigBody) -> List[Key]:
    return _low_sweep(body, crouched(body, 0.0))


def ledge_attack(body: RigBody) -> List[Key]:
    """Over the edge on its hands, and the same cut."""
    over = replace(crouched(body, 0.0), near=_arm(body, 70.0, 50.0), far=(40.0, 46.0), torso=22.0, lunge=-4.0)
    return _low_sweep(body, over)


#: Rows with a boot or the seat on the floor: the builder keeps them over it.
ON_THE_FLOOR = ("jump_squat", "slide", "spot_dodge")

ACTIONS: Dict[str, Callable[[RigBody], List[Key]]] = {
    "jump_squat": jump_squat,
    "jump": jump,
    "shield_raise": shield_raise,
    "block": block,
    "shield_release": shield_release,
    "shield_hit": shield_hit,
    "parry": parry,
    "slide": slide,
    "spot_dodge": spot_dodge,
    "celebrate": celebrate,
    "victory_hold": victory_hold,
    "charge": charge,
    "final_smash": charge,
    "slash": calm(jab),
    "getup_attack": calm(getup_attack),
    "ledge_attack": calm(ledge_attack),
    "trip_attack": calm(getup_attack),
}

__all__ = ["ACTIONS", "ON_THE_FLOOR"]
