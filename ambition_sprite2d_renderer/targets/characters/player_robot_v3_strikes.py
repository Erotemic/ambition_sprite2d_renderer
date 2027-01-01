"""Player Robot v3's moveset, keyed as body mechanics on the MOVE's timeline.

The rows these replace were the robot family's idle with a line drawn out of the
near hand: the body did not move, the aerials stood on the floor, and because
the near hand hangs BEHIND the body in this three-quarter drawing, a forward
slash read as a poke backwards.

A strike is a few key poses placed at PHASES of its move — the start of the
active window, the end of it, the end of the move — written in [`WorldPose`]
terms: where the blade points, how far the body leans and lunges, which way the
torso has turned, where each boot is. Published frames are sampled BETWEEN the
keys, so a row's frame count buys smoothness and never moves a beat.

That only holds because the runtime draws a move's row at the move's progress
(`ClipRequest::for_move`): frame ``i`` of an ``n``-frame row is on screen for
phases ``[i/n, (i+1)/n)`` whatever the sheet's frame duration says. Each frame
is therefore posed at the CENTRE of that span.

The blade is an authored SVG part on the near hand (``blade``, shown by
``blade_vis``); the torso's turn is a swap between ``torso_front`` and the
``torso_open`` / ``torso_profile`` fronts. Phases below are copied from
``game/ambition_content/assets/data/movesets/player_robot.ron`` (window edge /
duration) and say so where they are used.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from ...authoring.rig import lerp, sample_pose_keys
from ...authoring.rigdoc import RigDocument
from .player_robot_v3_body import SIDES, Arm, RigBody, WorldPose
from .player_robot_v3_motion import MIRRORED

# A foot's placement: (dx, lift, pitch) — along the floor from its standing
# ankle, up from the floor, and toe-down degrees on top of its standing angle.
Foot = Tuple[float, float, float]


@dataclass(frozen=True)
class Key:
    """One key pose of a strike, at ``at`` (0..1) of its move.

    ``near`` is (upper arm, forearm, BLADE) in world degrees — 0 is straight
    ahead, 90 straight down, -90 straight up; ``far`` is the off arm's (upper,
    forearm). ``feet`` places boots (see `Foot`); on the ground an unlisted boot
    stays planted where it stands, in the ``air`` every boot is relative to the
    body, so a tuck travels with it. ``turn`` picks the torso front:
    ``"open"`` (chest to the camera, a wind-up), ``"profile"`` (chest turned to
    the target, a strike) or ``None``. ``ease`` shapes the approach INTO this
    key: ``"out"`` arrives fast and settles (a cut), ``"in"`` gathers (a
    wind-up), ``"smooth"`` both, ``"linear"`` neither (a spin).
    """

    at: float
    near: Tuple[float, float, float]
    far: Tuple[float, float]
    torso: float = 0.0
    head: float = 0.0
    lunge: float = 0.0
    drop: float = 0.0
    squash: float = 1.0
    shoulder: float = 0.0
    feet: Dict[str, Foot] = field(default_factory=dict)
    air: bool = False
    blade: float = 1.0
    turn: Optional[str] = None
    squint: float = 0.0
    ease: str = "smooth"
    # The face: "open", "fierce", "strain" or "blink" (the closed ^^ arcs);
    # `None` means fierce while the blade is out and open otherwise.
    face: Optional[str] = None
    # The head turned to look behind (the back air), mirrored about the neck.
    look_back: bool = False
    # The head sunk onto the shoulders and squashed, as in the crouch hold
    # (`player_robot_v3_crouch`): a strike made from the crouch keeps it.
    head_sink: float = 0.0
    head_squash: float = 1.0
    # Seen from the robot's other side, the working arm is the far one. `None`
    # draws it over the body while the blade is out and reaching forward; a
    # bladeless reach (a pet) says `True`.
    arm_in_front: Optional[bool] = None


# The direction the blade is DRAWN in the SVG (straight ahead, so it fits the
# canvas). A key gives the blade's world direction, which is what the eye
# tracks; the wrist is turned by the difference.
BLADE_DRAWN_DEG = 0.0
# The far hand's copy is drawn pointing BACK (the canvas ends a fist's width
# in front of the far hand): each hand's blade has its own drawn direction.
BLADE_DRAWN = {"near": BLADE_DRAWN_DEG, "far": 180.0}
TORSO_SWAP = {"open": "torso_open_vis", "profile": "torso_profile_vis"}
# One opacity channel per authored face; exactly one shows.
FACES = {
    "open": "face_open_vis",
    "blink": "blink_vis",
    "fierce": "face_fierce_vis",
    "strain": "face_strain_vis",
}
# Airborne rows lift the body this far and tuck the boots under it: the jump and
# fall rows ride above the feet anchor by about as much.
AIR_RISE = -5.0
# How much of a shoulder's way forward the body goes.
SHOULDER_LUNGE = 0.5
TUCK: Dict[str, Foot] = {"near": (-4.0, 11.0, 25.0), "far": (3.0, 13.0, 20.0)}

def rest(body: RigBody, at: float, *, air: bool = False) -> Key:
    """The idle pose (or the airborne tuck) with the blade stowed."""
    near, far = body.arm_rest["near"], body.arm_rest["far"]
    return Key(
        at=at,
        near=(near.upper, near.lower, BLADE_DRAWN_DEG),
        far=(far.upper, far.lower),
        blade=0.0,
        air=air,
        drop=AIR_RISE if air else 0.0,
        feet=dict(TUCK) if air else {},
        # Arriving at rest ends a move: hold the recovery pose, settle late. A
        # smooth approach read as the move being over two frames early.
        ease="in",
    )


def crouched(body: RigBody, at: float, *, ease: str = "in") -> Key:
    """The crouch hold (`player_robot_v3_crouch`) as a key, with the blade
    stowed: a strike made from the crouch starts and ends in it, so the robot
    does not stand up for it."""
    from .player_robot_v3_crouch import (
        CROUCH_DROP, CROUCH_HEAD_SINK, CROUCH_HEAD_SQUASH, CROUCH_SHAPE,
    )

    shape = CROUCH_SHAPE
    # The hold keys the trunk on the pelvis; a key keys it in the world.
    torso = shape["pelvis"] + shape["torso"]
    near, far = body.arm_rest["near"], body.arm_rest["far"]
    near_u = near.upper + torso + shape["near_arm_u"]
    far_u = far.upper + torso + shape["far_arm_u"]
    return Key(
        at=at,
        near=(near_u, near.lower + torso + shape["near_arm_u"] + shape["near_arm_l"], BLADE_DRAWN_DEG),
        far=(far_u, far.lower + torso + shape["far_arm_u"] + shape["far_arm_l"]),
        torso=torso,
        head=torso + shape["head"],
        drop=CROUCH_DROP,
        head_sink=CROUCH_HEAD_SINK,
        head_squash=CROUCH_HEAD_SQUASH,
        squint=shape["eye_squint"],
        blade=0.0,
        ease=ease,
    )


def _blend(a: Key, b: Key, u: float) -> Key:
    """The pose `u` of the way from `a` to `b` (u already eased)."""

    def num(name: str) -> float:
        return lerp(getattr(a, name), getattr(b, name), u)

    def feet(side: str) -> Foot:
        def one(key: Key) -> Foot:
            return key.feet.get(side, (0.0, 0.0, 0.0))

        fa, fb = one(a), one(b)
        return tuple(lerp(x, y, u) for x, y in zip(fa, fb))  # type: ignore[return-value]

    nearest = a if u < 0.5 else b
    near = tuple(lerp(x, y, u) for x, y in zip(a.near, b.near))
    blade = num("blade")
    # The blade IGNITES pointing where it is going and GOES OUT where it was.
    # Blended through the stowed pose instead, a blade fading in from idle
    # swept through the floor on its way to the wind-up.
    if a.blade <= 0.0 < b.blade:
        near = near[:2] + (b.near[2],)
        blade = b.blade
    elif b.blade <= 0.0 < a.blade:
        near = near[:2] + (a.near[2],)
        blade = a.blade if u < 0.5 else 0.0
    return Key(
        at=lerp(a.at, b.at, u),
        near=near,  # type: ignore[arg-type]
        far=tuple(lerp(x, y, u) for x, y in zip(a.far, b.far)),  # type: ignore[arg-type]
        torso=num("torso"),
        head=num("head"),
        lunge=num("lunge"),
        drop=num("drop"),
        squash=num("squash"),
        shoulder=num("shoulder"),
        head_sink=num("head_sink"),
        head_squash=num("head_squash"),
        feet={side: feet(side) for side in SIDES},
        # A body is airborne or it is not; the boots' frame of reference does
        # not blend. Ground and air keys never share a row.
        air=a.air,
        blade=blade,
        turn=nearest.turn,
        squint=num("squint"),
        face=nearest.face,
        look_back=nearest.look_back,
        arm_in_front=nearest.arm_in_front,
    )


def sample(keys: Sequence[Key], phase: float) -> Key:
    """The pose at `phase`, eased into whichever key comes next."""
    return sample_pose_keys(keys, phase, _blend)


# From the robot's other side the chest turns the other way: the wind-up that
# opened it to the camera now turns it away, and the cut opens it.
OTHER_SIDE_TURN = {"open": "profile", "profile": "open"}
# Lifts the far arm (z 7.5-10) over the torso, head and faces (40-62) to just
# under the near arm (63-65).
FAR_ARM_IN_FRONT = 52.5


def _pose(body: RigBody, key: Key, other_side: bool = False, item: bool = False) -> Dict[str, float]:
    """Channels for `key`. ``other_side`` poses the robot as seen from its
    other side, where the hand that holds the blade is the FAR one. ``item``
    is a strike with a held item (`ITEM_STRIKES`): each hand is turned as the
    near one is, not by the direction its own blade is drawn."""
    blade_arm, off_arm = ("far", "near") if other_side else ("near", "far")
    turn = OTHER_SIDE_TURN.get(key.turn, key.turn) if other_side else key.turn
    # The chassis is a rigid box and each arm stays in its socket, so a shoulder
    # that goes forward takes the body with it.
    lunge = key.lunge + SHOULDER_LUNGE * key.shoulder
    ankles = {}
    for side in SIDES:
        dx, lift, pitch = key.feet.get(side, (0.0, 0.0, 0.0))
        x, y = body.ankle_rest[side]
        if key.air:
            # The boots ride with the body.
            x += lunge
            y += key.drop
        ankles[side] = ((x + dx, y - lift), body.foot_rest[side] + pitch)
    pose = WorldPose(
        root_x=lunge,
        root_y=key.drop,
        pelvis=0.35 * key.torso,
        torso=key.torso,
        head=key.head,
        squash=key.squash,
        head_dy=key.head_sink,
        arms={
            blade_arm: Arm(
                key.near[0],
                key.near[1],
                key.near[2] - (BLADE_DRAWN_DEG if item else BLADE_DRAWN[blade_arm]) + body.arm_rest[blade_arm].hand,
            ),
            off_arm: Arm(*key.far),
        },
        ankles=ankles,
    )
    ch = body.channels(pose)
    # From the other side the blade arm is the FAR arm, drawn behind the body.
    # A cut carries it round IN FRONT: while it reaches forward (the cut and the
    # follow-through) the whole arm draws over the body and head, like the near
    # arm; while it is back or overhead (the wind-up) it stays behind them.
    if other_side:
        in_front = (
            key.arm_in_front
            if key.arm_in_front is not None
            else -80.0 < key.near[0] < 80.0 and key.blade > 0.0
        )
        for bone in ("far_arm_u", "far_arm_l", "far_arm_hand"):
            ch[f"bone.{bone}.z"] = FAR_ARM_IN_FRONT if in_front else 0.0
    # The robot holds its blade in ONE hand: from its other side, the far one.
    ch["blade_vis"] = 0.0 if other_side else key.blade
    ch["blade_far_vis"] = key.blade if other_side else 0.0
    ch["torso_front_vis"] = 0.0 if turn else 1.0
    for name, channel in TORSO_SWAP.items():
        ch[channel] = 1.0 if turn == name else 0.0
    ch["eye_squint"] = key.squint
    ch["bone.head.scale_y"] = key.head_squash
    face = key.face or ("fierce" if key.blade > 0.0 else "open")
    for name, channel in FACES.items():
        ch[channel] = 1.0 if face == name else 0.0
    # Looking back is the head seen from its OTHER side: shell, ear cup,
    # antenna and face mirrored together about the neck. Squashing the visor
    # onto the back of the shell instead kept its forward-facing slant and read
    # as a flattened face, not a turned head.
    ch["bone.head.flip_x"] = 1.0 if key.look_back else 0.0
    # ...and a head seen from its other side has no ear cup: the robot's one
    # ear piece is on the far ear, its antenna showing behind the shell.
    ch["near_ear_vis"] = 0.0 if key.look_back else 1.0
    ch["far_ear_vis"] = 1.0 if key.look_back else 0.0
    return ch


# ── The moves ─────────────────────────────────────────────────────────────────
#
# Each function returns keys on its move's timeline. `A0`/`A1` name the active
# window's edges as phases, from `player_robot.ron`.


def jab(body: RigBody) -> List[Key]:
    """Neutral attack: a quick level cut. 0.25 s, active 0.05-0.11."""
    a0, a1 = 0.05 / 0.25, 0.11 / 0.25
    return [
        rest(body, 0.0),
        # Coil: blade cocked up behind the shoulder, chest opened to the camera,
        # weight back, the off hand thrown forward for balance.
        Key(at=a0 * 0.8, near=(-150.0, -160.0, -135.0), far=(30.0, 0.0), torso=-6.0, head=-3.0,
            lunge=-2.0, drop=2.5, squash=0.97, shoulder=-3.0, turn="open", squint=0.25, ease="in"),
        # Cut: the blade level at the target at CHEST height — the head is half
        # the robot, and a blade at shoulder height draws behind it.
        Key(at=a0 + 0.35 * (a1 - a0), near=(28.0, 8.0, -2.0), far=(150.0, 120.0), torso=12.0,
            head=4.0, lunge=4.0, drop=4.0, squash=1.03, shoulder=6.0, feet={"far": (4.0, 0.0, 0.0)},
            turn="profile", squint=0.3, ease="out"),
        Key(at=a1, near=(55.0, 34.0, 16.0), far=(160.0, 140.0), torso=14.0, head=6.0, lunge=5.0,
            drop=4.5, squash=0.96, shoulder=7.0, feet={"far": (4.0, 0.0, 0.0)}, turn="profile",
            squint=0.2),
        # The blade winks out with the cut; a blade lingering into recovery
        # reads as a second, slower swing.
        Key(at=a1 + 0.12, near=(78.0, 70.0, 40.0), far=(110.0, 110.0), torso=8.0, head=3.5,
            lunge=3.0, drop=3.0, shoulder=3.0, feet={"far": (2.5, 0.0, 0.0)}, blade=0.0, squint=0.1),
        rest(body, 1.0),
    ]


def tilt_forward(body: RigBody) -> List[Key]:
    """Forward tilt: a committed rising cut with a real step. 0.31 s, A 0.07-0.14.

    Its hit launches up and forward, so the blade rises through the cut where
    the jab's stays level.
    """
    a0, a1 = 0.07 / 0.31, 0.14 / 0.31
    return [
        rest(body, 0.0),
        # Low coil: blade trailing level behind, body sunk and turned open. Its
        # angle is -170, not 190: the cut then swings OVER the top to the front,
        # where 190 would drag the blade through the floor in between.
        Key(at=a0 * 0.85, near=(160.0, 150.0, -170.0), far=(40.0, 10.0), torso=-4.0, head=-2.0,
            lunge=-3.0, drop=4.5, squash=0.95, shoulder=-4.0, feet={"far": (-1.0, 0.0, 0.0)},
            turn="open", squint=0.3, ease="in"),
        # Rising cut through the target, a long step in.
        Key(at=a0 + 0.4 * (a1 - a0), near=(10.0, -12.0, -22.0), far=(155.0, 125.0), torso=16.0,
            head=5.0, lunge=7.0, drop=3.5, squash=1.04, shoulder=7.0, feet={"far": (8.0, 0.0, 0.0)},
            turn="profile", squint=0.35, ease="out"),
        Key(at=a1, near=(-20.0, -45.0, -50.0), far=(165.0, 145.0), torso=12.0, head=2.0, lunge=8.0,
            drop=3.0, shoulder=8.0, feet={"far": (8.0, 0.0, 0.0)}, turn="profile", squint=0.25),
        Key(at=a1 + 0.2, near=(50.0, 60.0, 30.0), far=(110.0, 100.0), torso=6.0, head=2.0,
            lunge=5.0, drop=2.5, shoulder=3.0, feet={"far": (6.0, 0.0, 0.0)}, blade=0.0),
        rest(body, 1.0),
    ]


def tilt_up(body: RigBody) -> List[Key]:
    """Up tilt: an overhead arc from front to back. 0.33 s, A 0.07-0.15."""
    a0, a1 = 0.07 / 0.33, 0.15 / 0.33
    return [
        rest(body, 0.0),
        # Crouch with the blade low in front: the arc has somewhere to come from.
        Key(at=a0 * 0.85, near=(55.0, 40.0, 30.0), far=(120.0, 110.0), torso=8.0, head=4.0,
            drop=5.0, squash=0.94, squint=0.2, ease="in"),
        # Up through the vertical, body stretched onto its toes, the head back:
        # the robot looks at where the blade goes.
        Key(at=a0 + 0.45 * (a1 - a0), near=(-95.0, -100.0, -92.0), far=(150.0, 150.0), torso=-8.0,
            head=-26.0, drop=-1.5, squash=1.06, shoulder=2.0,
            feet={"near": (0.0, 1.5, 14.0), "far": (0.0, 1.5, 14.0)}, turn="open", squint=0.3,
            ease="out"),
        # Over and behind.
        Key(at=a1, near=(-150.0, -165.0, -170.0), far=(120.0, 130.0), torso=-12.0, head=-30.0,
            drop=0.0, squash=1.02, turn="open", squint=0.2),
        Key(at=a1 + 0.2, near=(-170.0, 160.0, 150.0), far=(90.0, 95.0), torso=-5.0, head=-12.0,
            drop=1.0, blade=0.0),
        rest(body, 1.0),
    ]


#: The down tilt's blade, in world degrees below straight ahead: it pokes DOWN
#: at the floor in front of the robot, where its volume is. The sheet's hit
#: shape is the same line (`player_robot_v3.POKE_DOWN_DEG`).
POKE_DOWN_DEG = 13.0


def tilt_down(body: RigBody) -> List[Key]:
    """Down tilt: a poke down at the floor ahead, from the crouch. 0.28 s,
    A 0.06-0.12.

    It is made from the crouch (the stick is held down), so it starts and ends
    in the crouch hold. The blade goes out straight along one line, down at
    the floor, and comes straight back: no arc to read as a slash.
    """
    a0, a1 = 0.06 / 0.28, 0.12 / 0.28
    low = {"near": (-3.0, 0.0, 0.0), "far": (5.0, 0.0, 0.0)}
    out = {"near": (-4.0, 0.0, 0.0), "far": (9.0, 0.0, 0.0)}
    sunk = {"head_sink": 4.0, "head_squash": 0.82}
    poke = POKE_DOWN_DEG
    return [
        crouched(body, 0.0),
        # Drawn back at the hip, the blade already on the line it pokes along.
        Key(at=a0 * 0.85, near=(150.0, 175.0, poke), far=(45.0, 20.0), torso=16.0, head=-2.0,
            lunge=-1.5, drop=13.0, squash=0.92, shoulder=-3.0, feet=low, turn="open", squint=0.3,
            ease="in", **sunk),
        # The poke: arm and blade in one straight line, down at the floor.
        Key(at=a0 + 0.3 * (a1 - a0), near=(poke + 8.0, poke, poke), far=(140.0, 120.0), torso=24.0,
            head=4.0, lunge=6.0, drop=13.0, squash=0.94, shoulder=7.0, feet=out, turn="profile",
            squint=0.4, ease="out", **sunk),
        Key(at=a1, near=(poke + 10.0, poke + 2.0, poke + 1.0), far=(140.0, 120.0), torso=23.0, head=4.0,
            lunge=6.0, drop=13.0, squash=0.94, shoulder=7.0, feet=out, turn="profile", squint=0.3,
            **sunk),
        Key(at=a1 + 0.22, near=(90.0, 100.0, 60.0), far=(90.0, 80.0), torso=14.0, head=-2.0,
            lunge=3.0, drop=12.5, squash=0.96, feet={"far": (5.0, 0.0, 0.0)}, blade=0.0, **sunk),
        crouched(body, 1.0),
    ]


def dash_attack(body: RigBody) -> List[Key]:
    """Dash attack: a flying lunge with the blade out in front. 0.40 s, A 0.05-0.14."""
    a0, a1 = 0.05 / 0.40, 0.14 / 0.40
    lunge_feet = {"near": (-7.0, 3.0, 25.0), "far": (9.0, 0.0, -6.0)}
    return [
        Key(at=0.0, near=(150.0, 150.0, 2.0), far=(40.0, 20.0), torso=18.0, head=-6.0,
            lunge=0.0, drop=5.0, squash=0.95, shoulder=-2.0,
            feet={"near": (-4.0, 2.0, 18.0), "far": (4.0, 0.0, 0.0)}, turn="open", squint=0.3),
        # Launched forward, body nearly horizontal behind the blade.
        Key(at=a0 + 0.3 * (a1 - a0), near=(15.0, 0.0, -4.0), far=(165.0, 150.0), torso=30.0,
            head=-10.0, lunge=10.0, drop=6.0, squash=1.04, shoulder=8.0, feet=lunge_feet,
            turn="profile", squint=0.45, ease="out"),
        # Skidding on, blade still out.
        Key(at=a1 + 0.15, near=(25.0, 10.0, 5.0), far=(160.0, 140.0), torso=24.0, head=-6.0,
            lunge=11.0, drop=5.0, squash=0.97, shoulder=7.0, feet=lunge_feet, turn="profile",
            squint=0.3),
        Key(at=0.8, near=(80.0, 80.0, 50.0), far=(100.0, 95.0), torso=10.0, head=-1.0, lunge=5.0,
            drop=2.5, feet={"far": (4.0, 0.0, 0.0)}, blade=0.0),
        rest(body, 1.0),
    ]


def smash_forward(body: RigBody) -> List[Key]:
    """Forward smash: a huge overhead cleave. 0.71 s, A 0.30-0.37.

    The long startup is where a smash is read, so it is spent on an obvious
    wind-up: blade raised high behind the head, body coiled back on one leg.
    """
    a0, a1 = 0.30 / 0.71, 0.37 / 0.71
    return [
        rest(body, 0.0),
        Key(at=a0 * 0.5, near=(-140.0, -150.0, -125.0), far=(45.0, 15.0), torso=-8.0, head=-5.0,
            lunge=-3.0, drop=3.0, squash=0.97, shoulder=-4.0, turn="open", squint=0.3),
        # Full coil, held: the blade overhead and past vertical behind.
        Key(at=a0 * 0.92, near=(-120.0, -140.0, -150.0), far=(30.0, -10.0), torso=-12.0,
            head=-6.0, lunge=-4.0, drop=4.5, squash=0.94, shoulder=-5.0,
            feet={"far": (1.0, 1.0, 10.0)}, turn="open", squint=0.45, ease="in", face="strain"),
        # CLEAVE: blade over the top and down in front, a big step and lean.
        Key(at=a0 + 0.35 * (a1 - a0), near=(25.0, 15.0, 20.0), far=(160.0, 140.0), torso=22.0,
            head=8.0, lunge=10.0, drop=6.0, squash=1.05, shoulder=9.0,
            feet={"near": (-3.0, 0.0, 0.0), "far": (10.0, 0.0, 0.0)}, turn="profile", squint=0.5,
            ease="out"),
        Key(at=a1, near=(55.0, 40.0, 30.0), far=(165.0, 150.0), torso=26.0, head=10.0, lunge=11.0,
            drop=7.0, squash=0.95, shoulder=9.0,
            feet={"near": (-3.0, 0.0, 0.0), "far": (10.0, 0.0, 0.0)}, turn="profile", squint=0.35),
        # Heavy recovery: stays low, the blade dragging out.
        Key(at=a1 + 0.25, near=(80.0, 70.0, 40.0), far=(120.0, 110.0), torso=16.0, head=5.0,
            lunge=8.0, drop=5.0, shoulder=4.0, feet={"far": (8.0, 0.0, 0.0)}, blade=0.3),
        Key(at=0.9, near=(100.0, 95.0, 80.0), far=(70.0, 80.0), torso=4.0, head=1.0, lunge=2.0,
            drop=1.5, feet={"far": (2.0, 0.0, 0.0)}, blade=0.0),
        rest(body, 1.0),
    ]


def smash_up(body: RigBody) -> List[Key]:
    """Up smash: a jumping uppercut arc. 0.66 s, A 0.26-0.34."""
    a0, a1 = 0.26 / 0.66, 0.34 / 0.66
    return [
        rest(body, 0.0),
        # Deep squat, blade low and back, ready to spring.
        Key(at=a0 * 0.9, near=(120.0, 150.0, 170.0), far=(60.0, 40.0), torso=14.0, head=6.0,
            lunge=-1.0, drop=9.0, squash=0.9, shoulder=-3.0, turn="open", squint=0.45, ease="in",
            face="strain"),
        # Spring: up off the toes, the blade sweeping up the front.
        Key(at=a0 + 0.4 * (a1 - a0), near=(-80.0, -95.0, -85.0), far=(140.0, 150.0), torso=-6.0,
            head=-28.0, lunge=1.0, drop=-7.0, squash=1.08, shoulder=3.0,
            feet={"near": (-1.0, 6.0, 30.0), "far": (1.0, 7.0, 30.0)}, turn="profile", squint=0.5,
            ease="out"),
        Key(at=a1, near=(-110.0, -130.0, -140.0), far=(130.0, 140.0), torso=-10.0, head=-32.0,
            lunge=1.0, drop=-8.0, squash=1.04, shoulder=2.0,
            feet={"near": (-1.0, 7.0, 30.0), "far": (1.0, 8.0, 30.0)}, turn="open", squint=0.35),
        # Landing back into a crouch.
        Key(at=a1 + 0.2, near=(-150.0, -190.0, -200.0), far=(90.0, 90.0), torso=6.0, head=-10.0,
            drop=5.0, squash=0.94, blade=0.2),
        Key(at=0.9, near=(115.0, 105.0, 85.0), far=(60.0, 75.0), torso=2.0, drop=1.0, blade=0.0),
        rest(body, 1.0),
    ]


def smash_down(body: RigBody) -> List[Key]:
    """Down smash: a low sweep in front, then behind. 0.60 s, A 0.22-0.30."""
    a0, a1 = 0.22 / 0.60, 0.30 / 0.60
    wide = {"near": (-6.0, 0.0, 0.0), "far": (7.0, 0.0, 0.0)}
    return [
        rest(body, 0.0),
        # Sink wide, blade gathered high.
        Key(at=a0 * 0.9, near=(-60.0, -80.0, -70.0), far=(60.0, 50.0), torso=4.0, head=2.0,
            drop=9.0, squash=0.92, feet=wide, turn="open", squint=0.45, ease="in", face="strain"),
        # Low sweep along the floor in front...
        Key(at=a0 + 0.4 * (a1 - a0), near=(60.0, 30.0, 8.0), far=(150.0, 150.0), torso=22.0,
            head=-6.0, lunge=3.0, drop=11.0, squash=0.93, shoulder=6.0, feet=wide, turn="profile",
            squint=0.5, ease="out"),
        # ...whipped over the top to cut behind (-188, not 172: the sweep
        # between would otherwise run the blade through the floor).
        Key(at=a1, near=(120.0, 160.0, -188.0), far=(30.0, 20.0), torso=10.0, head=-4.0, lunge=-1.0,
            drop=11.0, squash=0.93, shoulder=-5.0, feet=wide, turn="open", squint=0.35,
            ease="linear"),
        Key(at=a1 + 0.2, near=(110.0, 140.0, -190.0), far=(60.0, 60.0), torso=6.0, drop=6.0,
            squash=0.96, feet={"near": (-3.0, 0.0, 0.0), "far": (3.0, 0.0, 0.0)}, blade=0.2),
        rest(body, 1.0),
    ]


def smash_charge(body: RigBody) -> List[Key]:
    """Held smash: a coiled, trembling wind-up. Loops on its own clock."""
    keys = []
    for i in range(5):
        u = i / 4.0
        wobble = math.sin(u * 2.0 * math.pi)
        keys.append(Key(
            at=u, near=(-125.0 + 3.0 * wobble, -145.0, -150.0 + 4.0 * wobble), far=(30.0, -10.0),
            torso=-11.0 + 1.5 * wobble, head=-6.0, lunge=-4.0 + 0.8 * wobble, drop=5.0 + wobble,
            squash=0.94 + 0.01 * wobble, shoulder=-5.0, feet={"far": (1.0, 1.0, 10.0)},
            turn="open", squint=0.5, blade=0.85 + 0.15 * wobble, ease="linear", face="strain"))
    return keys


def _air(keys: List[Key]) -> List[Key]:
    """Mark every key airborne and default the boots to the tuck."""
    return [
        replace(k, air=True, drop=k.drop + AIR_RISE, feet={**TUCK, **k.feet}) for k in keys
    ]


def air_neutral(body: RigBody) -> List[Key]:
    """Sweep the blade over the head, behind the body, and below the feet."""
    a0, a1 = 0.06 / 0.36, 0.20 / 0.36
    step = (a1 - a0) / 4.0
    ring = [
        (0.0, (25.0, 5.0, 0.0), None, 8.0),
        (-90.0, (-75.0, -90.0, -90.0), "open", -4.0),
        (-180.0, (-165.0, -175.0, -180.0), "open", -8.0),
        (-270.0, (-260.0, -265.0, -270.0), None, 4.0),
        (-360.0, (-330.0, -350.0, -360.0), "profile", 8.0),
    ]
    keys = [replace(rest(body, 0.0), feet={})]
    keys.append(Key(at=a0 * 0.8, near=(60.0, 40.0, 30.0), far=(130.0, 120.0), torso=6.0,
                    head=3.0, squash=0.95, squint=0.3, ease="in"))
    for i, (_deg, near, turn, lean) in enumerate(ring):
        keys.append(Key(at=a0 + i * step, near=near, far=(150.0 - 40.0 * (i % 2), 130.0),
                        torso=lean, head=lean * 0.4, squash=1.02, shoulder=3.0 if turn == "profile" else 0.0,
                        feet={"near": (-4.0, 9.0, 30.0), "far": (3.0, 11.0, 25.0)}, turn=turn,
                        squint=0.35, ease="linear" if i else "out"))
    keys.append(Key(at=a1 + 0.2, near=(-290.0, -290.0, -320.0), far=(110.0, 110.0), torso=4.0,
                    blade=0.0))
    end = rest(body, 1.0)
    keys.append(replace(end, near=tuple(angle - 360.0 for angle in end.near), feet={}))
    return _air(keys)


def air_forward(body: RigBody) -> List[Key]:
    """Forward air: a leaping forward cut. 0.39 s, A 0.09-0.17."""
    a0, a1 = 0.09 / 0.39, 0.17 / 0.39
    return _air([
        replace(rest(body, 0.0), feet={}),
        Key(at=a0 * 0.85, near=(-140.0, -155.0, -130.0), far=(35.0, 5.0), torso=-8.0, head=-4.0,
            lunge=-2.0, squash=0.97, shoulder=-3.0, feet={"near": (-6.0, 6.0, 30.0)}, turn="open",
            squint=0.3, ease="in"),
        Key(at=a0 + 0.4 * (a1 - a0), near=(20.0, 5.0, 0.0), far=(160.0, 135.0), torso=18.0,
            head=6.0, lunge=4.0, squash=1.04, shoulder=7.0,
            feet={"near": (-8.0, 5.0, 35.0), "far": (5.0, 10.0, 10.0)}, turn="profile",
            squint=0.35, ease="out"),
        Key(at=a1, near=(55.0, 40.0, 35.0), far=(165.0, 150.0), torso=20.0, head=7.0, lunge=4.0,
            squash=0.97, shoulder=7.0, feet={"near": (-8.0, 5.0, 35.0), "far": (5.0, 10.0, 10.0)},
            turn="profile", squint=0.25),
        Key(at=a1 + 0.2, near=(80.0, 80.0, 60.0), far=(110.0, 105.0), torso=8.0, head=3.0,
            lunge=2.0, blade=0.0),
        replace(rest(body, 1.0), feet={}),
    ])


def air_back(body: RigBody) -> List[Key]:
    """Back air: twist and cut behind. 0.41 s, A 0.10-0.17.

    The near hand already hangs behind this body, so the blade goes out over
    the back shoulder while the chest turns to the camera and the head looks
    over its shoulder (a lean back).
    """
    a0, a1 = 0.10 / 0.41, 0.17 / 0.41
    return _air([
        replace(rest(body, 0.0), feet={}),
        # Gathered: blade tucked across the chest in front.
        Key(at=a0 * 0.85, near=(40.0, -30.0, -20.0), far=(120.0, 120.0), torso=10.0, head=4.0,
            squash=0.95, shoulder=4.0, feet={"far": (6.0, 10.0, 0.0)}, turn="profile", squint=0.3,
            ease="in"),
        # Cut behind, level, body arched back into it.
        Key(at=a0 + 0.4 * (a1 - a0), near=(175.0, 182.0, 180.0), far=(30.0, 10.0), torso=-18.0,
            head=-12.0, lunge=-3.0, squash=1.04, shoulder=-6.0,
            feet={"near": (-6.0, 4.0, 30.0), "far": (6.0, 12.0, 0.0)}, turn="open", squint=0.4,
            ease="out", look_back=True),
        Key(at=a1, near=(200.0, 215.0, 215.0), far=(20.0, 0.0), torso=-16.0, head=-10.0,
            lunge=-3.0, squash=0.98, shoulder=-6.0,
            feet={"near": (-6.0, 4.0, 30.0), "far": (6.0, 12.0, 0.0)}, turn="open", squint=0.25,
            look_back=True),
        Key(at=a1 + 0.2, near=(150.0, 140.0, 120.0), far=(70.0, 60.0), torso=-6.0, head=-3.0,
            blade=0.0, look_back=True),
        replace(rest(body, 1.0), feet={}),
    ])


def air_up(body: RigBody) -> List[Key]:
    """Draw the blade straight up and finish the cut over the back shoulder."""
    first, follow = 0.09 / 0.36, 0.135 / 0.36
    return _air([
        replace(rest(body, 0.0), feet={}),
        Key(at=first * 0.65, near=(38.0, 17.0, 10.0), far=(120.0, 120.0), torso=8.0, head=4.0,
            squash=0.95, feet={"near": (-3.0, 9.0, 20.0), "far": (3.0, 11.0, 15.0)}, squint=0.3,
            ease="in"),
        Key(at=first, near=(-54.0, -73.0, -83.0), far=(140.0, 150.0), torso=-4.0,
            head=-18.0, drop=-2.0, squash=1.07, shoulder=3.0,
            feet={"near": (-2.0, 3.0, 35.0), "far": (2.0, 4.0, 35.0)}, turn="open", squint=0.35,
            ease="out"),
        Key(at=follow, near=(-88.0, -101.0, -123.0), far=(120.0, 130.0), torso=-10.0, head=-24.0,
            drop=-2.0, squash=1.02, feet={"near": (-2.0, 3.0, 35.0), "far": (2.0, 4.0, 35.0)},
            turn="open", squint=0.25),
        Key(at=0.61, near=(-151.0, -156.0, -158.0), far=(90.0, 95.0), torso=-4.0, head=-10.0,
            blade=0.0),
        replace(rest(body, 1.0), feet={}),
    ])


def air_down(body: RigBody) -> List[Key]:
    """Down air: the pogo, a sweep under the boots from the front to the back.
    0.48 s, A 0.12-0.22.

    The blade is seen to travel (Jon, 2026-12-27): it comes in level ahead,
    points straight down at the middle of the hit, and goes out behind, with
    ``slash_fall`` along the same arc. The hit bounces the robot, so the knees
    stay drawn up out of its way.
    """
    a0, a1 = 0.12 / 0.48, 0.22 / 0.48
    curl = {"near": (-8.0, 12.0, 40.0), "far": (-3.0, 14.0, 35.0)}
    return _air([
        replace(rest(body, 0.0), feet={}),
        Key(at=a0 * 0.7, near=(-70.0, -60.0, -40.0), far=(60.0, 40.0), torso=-6.0, head=-6.0,
            squash=1.03, feet={"near": (-2.0, 3.0, 20.0), "far": (2.0, 4.0, 15.0)}, ease="in"),
        Key(at=a0, near=(35.0, 28.0, 20.0), far=(120.0, 110.0), torso=10.0, head=6.0, drop=-1.0,
            squash=0.97, shoulder=3.0, feet=curl, turn="profile", ease="linear"),
        Key(at=(a0 + a1) / 2, near=(88.0, 88.0, 90.0), far=(160.0, 150.0), torso=16.0, head=10.0,
            drop=-2.0, squash=0.95, shoulder=3.0, feet=curl, turn="profile", ease="linear"),
        Key(at=a1, near=(122.0, 130.0, 145.0), far=(170.0, 160.0), torso=18.0, head=10.0, drop=-2.0,
            squash=0.95, shoulder=3.0, feet=curl, turn="profile", ease="out"),
        Key(at=a1 + 0.2, near=(112.0, 112.0, 120.0), far=(100.0, 95.0), torso=6.0, head=3.0,
            blade=0.0),
        replace(rest(body, 1.0), feet={}),
    ])


# -- the combat stances (`docs/planning/game/combat-stances.md`) -------------------
# Stance II (Lunge) and Stance III (Crescent) rebind the hit kit to moves of
# their own; these are the rows those moves draw. Phases are copied from the
# moves in `player_robot.ron` (`lunge_*`, `crescent_*`).


def lunge_thrust(body: RigBody) -> List[Key]:
    """Stance II's thrust: the body thrown flat behind a straight blade, the
    back boot trailing. 0.44 s, A 0.06-0.16 (its carry starts at 0.06)."""
    a0, a1 = 0.06 / 0.44, 0.16 / 0.44
    flat = {"near": (-12.0, 4.0, 30.0), "far": (11.0, 0.0, -6.0)}
    return [
        rest(body, 0.0),
        # Drawn back at the hip, the blade already level on its line.
        Key(at=a0 * 0.8, near=(150.0, 172.0, -2.0), far=(35.0, 15.0), torso=14.0, head=-4.0,
            lunge=-2.0, drop=5.0, squash=0.95, shoulder=-3.0, feet={"far": (2.0, 0.0, 0.0)},
            turn="open", squint=0.35, ease="in", face="fierce"),
        # The thrust: arm and blade one straight line, the body flat behind it.
        Key(at=a0 + 0.3 * (a1 - a0), near=(2.0, 0.0, 0.0), far=(172.0, 165.0), torso=36.0,
            head=-12.0, lunge=15.0, drop=8.0, squash=1.05, shoulder=10.0, feet=flat,
            turn="profile", squint=0.5, ease="out", face="fierce"),
        Key(at=a1, near=(4.0, 2.0, 1.0), far=(170.0, 160.0), torso=34.0, head=-10.0, lunge=16.0,
            drop=8.0, squash=1.0, shoulder=10.0, feet=flat, turn="profile", squint=0.4, face="fierce"),
        Key(at=a1 + 0.2, near=(55.0, 55.0, 30.0), far=(120.0, 110.0), torso=14.0, head=-2.0,
            lunge=8.0, drop=4.0, shoulder=4.0, feet={"far": (6.0, 0.0, 0.0)}, blade=0.3),
        rest(body, 1.0),
    ]


def lunge_plunge(body: RigBody) -> List[Key]:
    """Stance II's pogo: a dive down and forward along the blade, the boots
    trailing up behind. 0.44 s, A 0.08-0.30."""
    a0, a1 = 0.08 / 0.44, 0.30 / 0.44
    trail = {"near": (-15.0, -1.0, 65.0), "far": (-10.0, 3.0, 55.0)}
    dive = 48.0
    return _air([
        replace(rest(body, 0.0), feet={}),
        # The blade raised and back: the dive has a direction to come from.
        Key(at=a0 * 0.85, near=(-110.0, -120.0, -70.0), far=(60.0, 40.0), torso=-6.0, head=-6.0,
            squash=1.03, feet={"near": (-2.0, 3.0, 20.0), "far": (2.0, 4.0, 15.0)}, squint=0.3,
            ease="in", face="fierce"),
        # The plunge: arm and blade one line down the dive, the body behind it.
        Key(at=a0 + 0.15 * (a1 - a0), near=(dive, dive - 2.0, dive), far=(170.0, 160.0), torso=42.0,
            head=12.0, lunge=6.0, drop=2.0, squash=1.04, shoulder=6.0, feet=trail, turn="profile",
            squint=0.5, ease="out", face="fierce"),
        Key(at=a1, near=(dive + 2.0, dive, dive + 1.0), far=(168.0, 158.0), torso=40.0, head=12.0,
            lunge=6.0, drop=2.0, squash=1.0, shoulder=6.0, feet=trail, turn="profile", squint=0.4,
            face="fierce"),
        Key(at=a1 + 0.14, near=(80.0, 80.0, 60.0), far=(110.0, 100.0), torso=12.0, head=4.0,
            blade=0.0),
        replace(rest(body, 1.0), feet={}),
    ])


def crescent_arc(body: RigBody) -> List[Key]:
    """Stance III's arc: a wide level crescent on a straight arm, so the tip
    is as far out as the blade goes. 0.46 s, A 0.07-0.15."""
    a0, a1 = 0.07 / 0.46, 0.15 / 0.46
    step = {"far": (9.0, 0.0, 0.0)}
    return [
        rest(body, 0.0),
        # High behind the head, the arm already straight.
        Key(at=a0 * 0.85, near=(-128.0, -134.0, -140.0), far=(40.0, 10.0), torso=-8.0, head=-4.0,
            lunge=-3.0, drop=3.0, squash=0.97, shoulder=-4.0, turn="open", squint=0.3, ease="in"),
        # Through the front at full reach.
        Key(at=a0 + 0.4 * (a1 - a0), near=(-8.0, -8.0, -6.0), far=(160.0, 140.0), torso=14.0,
            head=4.0, lunge=8.0, drop=4.0, squash=1.04, shoulder=8.0, feet=step, turn="profile",
            squint=0.35, ease="out"),
        Key(at=a1, near=(40.0, 42.0, 48.0), far=(165.0, 150.0), torso=18.0, head=6.0, lunge=9.0,
            drop=5.0, squash=0.98, shoulder=8.0, feet=step, turn="profile", squint=0.25),
        Key(at=a1 + 0.16, near=(70.0, 75.0, 60.0), far=(115.0, 110.0), torso=8.0, head=3.0,
            lunge=5.0, drop=3.0, shoulder=3.0, feet={"far": (5.0, 0.0, 0.0)}, blade=0.0),
        rest(body, 1.0),
    ]


def crescent_sweep(body: RigBody) -> List[Key]:
    """Stance III's finisher: the blade from over the back, over the top and
    down through the front on a straight arm, a long step under it. 0.58 s,
    A 0.10-0.20."""
    a0, a1 = 0.10 / 0.58, 0.20 / 0.58
    long_step = {"near": (-4.0, 0.0, 0.0), "far": (12.0, 0.0, 0.0)}
    return [
        rest(body, 0.0),
        Key(at=a0 * 0.85, near=(-150.0, -165.0, -172.0), far=(35.0, 0.0), torso=-12.0, head=-6.0,
            lunge=-4.0, drop=5.0, squash=0.94, shoulder=-5.0, feet={"far": (1.0, 1.0, 10.0)},
            turn="open", squint=0.45, ease="in", face="strain"),
        Key(at=a0 + 0.3 * (a1 - a0), near=(-60.0, -62.0, -58.0), far=(120.0, 100.0), torso=4.0,
            head=0.0, lunge=4.0, drop=4.0, squash=1.02, shoulder=4.0, feet=long_step, turn="profile",
            squint=0.45, ease="linear", face="fierce"),
        Key(at=a0 + 0.65 * (a1 - a0), near=(6.0, 6.0, 10.0), far=(165.0, 150.0), torso=20.0,
            head=6.0, lunge=11.0, drop=6.0, squash=1.05, shoulder=9.0, feet=long_step, turn="profile",
            squint=0.5, ease="out", face="fierce"),
        Key(at=a1, near=(52.0, 55.0, 62.0), far=(168.0, 152.0), torso=24.0, head=8.0, lunge=12.0,
            drop=7.0, squash=0.96, shoulder=9.0, feet=long_step, turn="profile", squint=0.35,
            face="fierce"),
        Key(at=a1 + 0.22, near=(80.0, 75.0, 60.0), far=(120.0, 110.0), torso=14.0, head=4.0,
            lunge=8.0, drop=5.0, shoulder=4.0, feet={"far": (8.0, 0.0, 0.0)}, blade=0.2),
        rest(body, 1.0),
    ]


def _stab(at: float, rise: float, *, ease: str = "out") -> Key:
    """One needle stab of a flurry: the arm and blade one straight line along
    ``rise`` (world degrees, negative up), the body thrown in behind it."""
    return Key(at=at, near=(rise + 2.0, rise, rise), far=(168.0, 158.0), torso=30.0, head=-8.0,
               lunge=12.0, drop=7.0, squash=1.03, shoulder=9.0,
               feet={"near": (-9.0, 3.0, 25.0), "far": (10.0, 0.0, -4.0)}, turn="profile",
               squint=0.5, ease=ease, face="fierce")


def _drawn(at: float, *, ease: str = "in") -> Key:
    """A flurry's stab drawn back to the hip between two stabs, the blade still
    on its line: the next stab has somewhere to come from."""
    return Key(at=at, near=(120.0, 150.0, 4.0), far=(150.0, 130.0), torso=24.0, head=-6.0,
               lunge=8.0, drop=7.0, squash=0.98, shoulder=4.0,
               feet={"near": (-6.0, 2.0, 15.0), "far": (8.0, 0.0, -2.0)}, turn="profile",
               squint=0.5, ease=ease, face="fierce")


def lunge_flurry(body: RigBody) -> List[Key]:
    """Stance II's needle flurry: two stabs a lap, high then low, lapping while
    Attack is held, then a full push-out thrust. 0.56 s; the lap is 0.03-0.15
    (stabs at 0.03 and 0.09), the push-out is A 0.20-0.27.

    The lap rewinds the move clock to 0.03, so the pose there and at 0.15
    meet: both are drawn back."""
    d = 0.56
    return [
        _drawn(0.0, ease="smooth"),
        _drawn(0.02 / d),
        _stab(0.045 / d, -18.0),
        _drawn(0.075 / d, ease="smooth"),
        _stab(0.10 / d, 24.0),
        _drawn(0.14 / d, ease="smooth"),
        # The push-out: further back, then the whole body behind the point.
        Key(at=0.19 / d, near=(150.0, 172.0, -2.0), far=(35.0, 15.0), torso=14.0, head=-4.0,
            lunge=-1.0, drop=5.0, squash=0.95, shoulder=-3.0, feet={"far": (2.0, 0.0, 0.0)},
            turn="open", squint=0.35, ease="in", face="fierce"),
        Key(at=0.215 / d, near=(2.0, 0.0, 0.0), far=(172.0, 165.0), torso=36.0, head=-12.0,
            lunge=16.0, drop=8.0, squash=1.06, shoulder=10.0,
            feet={"near": (-12.0, 4.0, 30.0), "far": (11.0, 0.0, -6.0)}, turn="profile",
            squint=0.55, ease="out", face="strain"),
        Key(at=0.29 / d, near=(4.0, 2.0, 1.0), far=(170.0, 160.0), torso=34.0, head=-10.0,
            lunge=16.0, drop=8.0, squash=1.0, shoulder=10.0,
            feet={"near": (-12.0, 4.0, 30.0), "far": (11.0, 0.0, -6.0)}, turn="profile",
            squint=0.4, face="fierce"),
        Key(at=0.42 / d, near=(55.0, 55.0, 30.0), far=(120.0, 110.0), torso=14.0, head=-2.0,
            lunge=8.0, drop=4.0, shoulder=4.0, feet={"far": (6.0, 0.0, 0.0)}, blade=0.3),
        rest(body, 1.0),
    ]


def lunge_corkscrew(body: RigBody) -> List[Key]:
    """Stance II's up: a corkscrew drill straight up. The blade points at the
    sky the whole time and the chest turns back and forth under it, once a
    pulse, so the drill reads as a spin. 0.50 s; pulses at 0.06, 0.12 and 0.18,
    the throw at A 0.24-0.30."""
    d = 0.5
    up = {"near": (0.0, 1.5, 14.0), "far": (0.0, 1.5, 14.0)}

    def twist(at: float, chest: str, wrist: float, head: float, *, ease: str = "out") -> Key:
        return Key(at=at, near=(-92.0, -94.0, -90.0 + wrist), far=(150.0, 140.0), torso=-6.0,
                   head=head, drop=-1.0, squash=1.06, shoulder=3.0 if chest == "profile" else -3.0,
                   feet=up, turn=chest, squint=0.45, ease=ease, face="fierce")

    return [
        rest(body, 0.0),
        # Sunk, the blade low in front and pointing up already.
        Key(at=0.045 / d, near=(40.0, -30.0, -80.0), far=(120.0, 110.0), torso=8.0, head=2.0,
            drop=6.0, squash=0.93, shoulder=-2.0, turn="open", squint=0.3, ease="in",
            face="fierce"),
        twist(0.07 / d, "profile", 4.0, -18.0),
        twist(0.10 / d, "open", -4.0, -20.0, ease="linear"),
        twist(0.13 / d, "profile", 4.0, -22.0, ease="linear"),
        twist(0.16 / d, "open", -4.0, -24.0, ease="linear"),
        twist(0.19 / d, "profile", 4.0, -26.0, ease="linear"),
        # The throw: the whole body up onto its toes behind the point.
        Key(at=0.25 / d, near=(-96.0, -98.0, -94.0), far=(165.0, 160.0), torso=-10.0, head=-30.0,
            drop=-4.0, squash=1.1, shoulder=4.0,
            feet={"near": (0.0, 3.0, 22.0), "far": (0.0, 3.0, 22.0)}, turn="profile", squint=0.55,
            ease="out", face="strain"),
        Key(at=0.31 / d, near=(-98.0, -100.0, -96.0), far=(160.0, 155.0), torso=-9.0, head=-26.0,
            drop=-3.0, squash=1.06, shoulder=4.0, feet=up, turn="profile", squint=0.4,
            face="fierce"),
        Key(at=0.40 / d, near=(-150.0, -165.0, -170.0), far=(120.0, 130.0), torso=-6.0, head=-12.0,
            drop=1.0, turn="open", blade=0.3),
        rest(body, 1.0),
    ]


def crescent_return(body: RigBody) -> List[Key]:
    """Stance III's second step, level: the arc back down, from high in front
    down through the target to low in front. It begins where the arc left the
    blade. 0.44 s, A 0.06-0.13."""
    d = 0.44
    step = {"far": (9.0, 0.0, 0.0)}
    return [
        Key(at=0.0, near=(40.0, 42.0, 48.0), far=(115.0, 110.0), torso=10.0, head=4.0, lunge=5.0,
            drop=3.0, shoulder=4.0, feet={"far": (5.0, 0.0, 0.0)}),
        # Up and over, high in front.
        Key(at=0.05 / d, near=(-70.0, -78.0, -95.0), far=(70.0, 50.0), torso=-6.0, head=-6.0,
            lunge=2.0, drop=1.0, squash=1.04, shoulder=-3.0, turn="open", squint=0.3, ease="in"),
        # Down through the front on a straight arm.
        Key(at=0.09 / d, near=(-6.0, -8.0, -4.0), far=(160.0, 140.0), torso=16.0, head=4.0,
            lunge=8.0, drop=4.0, squash=1.02, shoulder=8.0, feet=step, turn="profile",
            squint=0.4, ease="out"),
        Key(at=0.13 / d, near=(48.0, 52.0, 62.0), far=(165.0, 150.0), torso=22.0, head=6.0,
            lunge=9.0, drop=6.0, squash=0.96, shoulder=8.0, feet=step, turn="profile", squint=0.3),
        Key(at=0.22 / d, near=(70.0, 75.0, 60.0), far=(115.0, 110.0), torso=10.0, head=3.0,
            lunge=5.0, drop=3.0, shoulder=3.0, feet={"far": (5.0, 0.0, 0.0)}, blade=0.2),
        rest(body, 1.0),
    ]


def crescent_rise(body: RigBody) -> List[Key]:
    """Stance III's second step, up: a rising arc from low behind, up through
    the front to high in front, the body coming up with it. 0.44 s,
    A 0.06-0.13."""
    d = 0.44
    return [
        Key(at=0.0, near=(40.0, 42.0, 48.0), far=(115.0, 110.0), torso=10.0, head=4.0, lunge=5.0,
            drop=3.0, shoulder=4.0, feet={"far": (5.0, 0.0, 0.0)}),
        # Low and behind, the body sunk: -200 so the cut goes UNDER to the front.
        Key(at=0.05 / d, near=(150.0, 160.0, 165.0), far=(40.0, 15.0), torso=6.0, head=2.0,
            lunge=-2.0, drop=7.0, squash=0.93, shoulder=-4.0, feet={"far": (2.0, 0.0, 0.0)},
            turn="open", squint=0.35, ease="in"),
        Key(at=0.09 / d, near=(30.0, 20.0, 0.0), far=(150.0, 130.0), torso=12.0, head=-4.0,
            lunge=6.0, drop=2.0, squash=1.04, shoulder=7.0, feet={"far": (8.0, 0.0, 0.0)},
            turn="profile", squint=0.4, ease="out"),
        Key(at=0.13 / d, near=(-40.0, -55.0, -62.0), far=(165.0, 150.0), torso=4.0, head=-14.0,
            lunge=7.0, drop=-1.5, squash=1.06, shoulder=7.0,
            feet={"near": (0.0, 1.5, 14.0), "far": (8.0, 1.5, 14.0)}, turn="profile", squint=0.3),
        Key(at=0.22 / d, near=(-20.0, -35.0, -40.0), far=(120.0, 110.0), torso=4.0, head=-6.0,
            lunge=5.0, drop=1.0, shoulder=3.0, feet={"far": (6.0, 0.0, 0.0)}, blade=0.2),
        rest(body, 1.0),
    ]


def crescent_dip(body: RigBody) -> List[Key]:
    """Stance III's second step, down: a low arc at the shins, the body sunk
    into a long step so the tip runs along the floor far out. 0.44 s,
    A 0.06-0.13."""
    d = 0.44
    long_step = {"near": (-8.0, 2.0, 20.0), "far": (14.0, 0.0, 0.0)}
    return [
        Key(at=0.0, near=(40.0, 42.0, 48.0), far=(115.0, 110.0), torso=10.0, head=4.0, lunge=5.0,
            drop=3.0, shoulder=4.0, feet={"far": (5.0, 0.0, 0.0)}),
        # Behind at the hip, low.
        Key(at=0.05 / d, near=(135.0, 150.0, 172.0), far=(50.0, 25.0), torso=14.0, head=0.0,
            lunge=-1.0, drop=9.0, squash=0.92, shoulder=-4.0, feet={"far": (3.0, 0.0, 0.0)},
            turn="open", squint=0.35, ease="in"),
        # Along the floor on a straight arm.
        Key(at=0.09 / d, near=(42.0, 40.0, 30.0), far=(160.0, 140.0), torso=26.0, head=6.0,
            lunge=11.0, drop=12.0, squash=0.95, shoulder=8.0, feet=long_step, turn="profile",
            squint=0.45, ease="out"),
        Key(at=0.13 / d, near=(34.0, 30.0, 12.0), far=(165.0, 150.0), torso=28.0, head=6.0,
            lunge=12.0, drop=12.0, squash=0.94, shoulder=8.0, feet=long_step, turn="profile",
            squint=0.35),
        Key(at=0.24 / d, near=(80.0, 85.0, 50.0), far=(115.0, 110.0), torso=14.0, head=3.0,
            lunge=7.0, drop=7.0, shoulder=3.0, feet={"far": (8.0, 0.0, 0.0)}, blade=0.2),
        rest(body, 1.0),
    ]


def crescent_rise_finish(body: RigBody) -> List[Key]:
    """Stance III's third step, up: the overhead launcher. From low in front,
    the blade goes straight up and on over the head to behind, the body
    stretched onto its toes after it. 0.52 s, A 0.08-0.17."""
    d = 0.52
    toes = {"near": (0.0, 3.0, 22.0), "far": (0.0, 3.0, 22.0)}
    return [
        Key(at=0.0, near=(-20.0, -35.0, -40.0), far=(120.0, 110.0), torso=4.0, head=-6.0,
            lunge=5.0, drop=1.0, shoulder=3.0, feet={"far": (6.0, 0.0, 0.0)}),
        Key(at=0.07 / d, near=(60.0, 45.0, 20.0), far=(120.0, 110.0), torso=10.0, head=4.0,
            lunge=4.0, drop=8.0, squash=0.9, squint=0.4, ease="in", face="strain"),
        Key(at=0.12 / d, near=(-92.0, -96.0, -90.0), far=(160.0, 160.0), torso=-10.0, head=-30.0,
            drop=-4.0, squash=1.1, shoulder=3.0, feet=toes, turn="open", squint=0.55, ease="out",
            face="fierce"),
        Key(at=0.17 / d, near=(-150.0, -165.0, -172.0), far=(130.0, 140.0), torso=-14.0,
            head=-32.0, drop=-2.0, squash=1.04, feet=toes, turn="open", squint=0.35,
            face="fierce"),
        Key(at=0.3 / d, near=(-170.0, 160.0, 150.0), far=(90.0, 95.0), torso=-6.0, head=-12.0,
            drop=1.0, blade=0.0),
        rest(body, 1.0),
    ]


def crescent_flurry(body: RigBody) -> List[Key]:
    """Stance III's third step, down: four quick stabs, alternately high and
    low, then a low tip cut that throws. 0.62 s; stabs at 0.05, 0.11, 0.17 and
    0.23, the cut at A 0.31-0.38."""
    d = 0.62
    keys = [rest(body, 0.0), _drawn(0.035 / d)]
    for i, at in enumerate((0.05, 0.11, 0.17, 0.23)):
        keys.append(_stab((at + 0.012) / d, -16.0 if i % 2 == 0 else 22.0))
        keys.append(_drawn((at + 0.045) / d, ease="smooth"))
    keys += [
        # Behind at the hip, low, then along the floor.
        Key(at=0.3 / d, near=(135.0, 150.0, 172.0), far=(50.0, 25.0), torso=14.0, head=0.0,
            lunge=2.0, drop=9.0, squash=0.92, shoulder=-4.0, feet={"far": (5.0, 0.0, 0.0)},
            turn="open", squint=0.4, ease="in", face="strain"),
        Key(at=0.34 / d, near=(42.0, 40.0, 30.0), far=(160.0, 140.0), torso=26.0, head=6.0,
            lunge=13.0, drop=11.0, squash=0.95, shoulder=8.0,
            feet={"near": (-8.0, 2.0, 20.0), "far": (14.0, 0.0, 0.0)}, turn="profile",
            squint=0.5, ease="out", face="fierce"),
        Key(at=0.38 / d, near=(34.0, 30.0, 12.0), far=(165.0, 150.0), torso=28.0, head=6.0,
            lunge=13.0, drop=11.0, squash=0.94, shoulder=8.0,
            feet={"near": (-8.0, 2.0, 20.0), "far": (14.0, 0.0, 0.0)}, turn="profile",
            squint=0.35, face="fierce"),
        Key(at=0.5 / d, near=(80.0, 85.0, 50.0), far=(115.0, 110.0), torso=14.0, head=3.0,
            lunge=7.0, drop=6.0, shoulder=3.0, feet={"far": (8.0, 0.0, 0.0)}, blade=0.2),
        rest(body, 1.0),
    ]
    return keys


#: How strongly the sheet smears each frame of a stance row as the dash is
#: smeared (`player_robot_v3._smear_layers`): the lunges, while they carry.
STRIKE_SMEAR: Dict[str, Tuple[float, ...]] = {
    "lunge_thrust": (0.0, 0.35, 0.95, 0.8, 0.35, 0.1, 0.0),
    "lunge_plunge": (0.0, 0.3, 0.9, 0.95, 0.8, 0.4, 0.0),
    # The push-out after the lap (16 frames of 35 ms: it carries from 0.20).
    "lunge_flurry": (0.0,) * 5 + (0.2, 0.9, 0.85, 0.5, 0.2) + (0.0,) * 6,
}


def grab(body: RigBody) -> List[Key]:
    """Grab: both hands shot forward, then drawn back empty. 0.32 s, A 0.07-0.12.

    ⚠ Every reach is at CHEST height or below. The head is half this robot and
    draws over the arms, so a hand held out at shoulder height is invisible —
    the first grab and throws reached perfectly and showed nothing.
    """
    a0, a1 = 0.07 / 0.32, 0.12 / 0.32
    reach = {"far": (6.0, 0.0, 0.0)}
    return [
        rest(body, 0.0),
        Key(at=a0 * 0.8, near=(150.0, 120.0, 0.0), far=(70.0, 40.0), torso=-4.0, lunge=-1.0,
            drop=2.5, squash=0.97, blade=0.0, turn="open", squint=0.2, ease="in"),
        Key(at=a0 + 0.5 * (a1 - a0), near=(28.0, 12.0, 0.0), far=(22.0, 6.0), torso=16.0,
            head=6.0, lunge=7.0, drop=3.5, squash=1.03, shoulder=6.0, feet=reach, blade=0.0,
            turn="profile", squint=0.35, ease="out", face="fierce"),
        Key(at=a1 + 0.1, near=(30.0, 15.0, 0.0), far=(24.0, 8.0), torso=14.0, head=5.0, lunge=7.0,
            drop=3.5, shoulder=6.0, feet=reach, blade=0.0, turn="profile", squint=0.2),
        Key(at=0.8, near=(80.0, 60.0, 0.0), far=(60.0, 50.0), torso=5.0, lunge=2.0, drop=1.0,
            blade=0.0),
        rest(body, 1.0),
    ]


def grab_dash(body: RigBody) -> List[Key]:
    """Plant the forward boot and close the hands below the visor."""
    step = {"far": (9.0, 0.0, 0.0), "near": (-4.0, 0.0, 12.0)}
    return [
        Key(at=0.0, near=(142.0, 112.0, 0.0), far=(61.0, 17.0), torso=9.0, head=3.0,
            lunge=2.0, drop=2.0, feet={"far": (3.0, 3.0, -12.0)}, blade=0.0, turn="open"),
        Key(at=0.09, near=(89.0, 35.0, 0.0), far=(35.0, 9.0), torso=14.0, head=5.0,
            lunge=5.0, drop=3.0, feet={"far": (7.0, 1.0, -6.0)}, blade=0.0, turn="profile"),
        Key(at=0.18, near=(31.0, 13.0, 0.0), far=(18.0, 4.0), torso=22.0, head=5.0,
            lunge=10.0, drop=5.0, shoulder=7.0, feet=step, blade=0.0, turn="profile",
            squint=0.35, ease="out", face="fierce"),
        Key(at=0.31, near=(26.0, 11.0, 0.0), far=(25.0, 6.0), torso=23.0, head=6.0,
            lunge=10.0, drop=5.5, shoulder=7.0, feet=step, blade=0.0, turn="profile", squint=0.3),
        Key(at=0.53, near=(51.0, 24.0, 0.0), far=(35.0, 16.0), torso=16.0, head=4.0,
            lunge=7.0, drop=4.0, feet={"far": (7.0, 0.0, 0.0)}, blade=0.0, turn="profile"),
        Key(at=0.78, near=(95.0, 58.0, 0.0), far=(72.0, 50.0), torso=6.0,
            lunge=2.0, drop=1.5, blade=0.0, turn="open"),
        rest(body, 1.0),
    ]


def grab_hold(body: RigBody) -> List[Key]:
    """Holding a grabbed body out front, arms locked. Loops on its own clock."""
    keys = []
    for i in range(5):
        u = i / 4.0
        w = math.sin(u * 2.0 * math.pi)
        keys.append(Key(at=u, near=(30.0 + 2.0 * w, 14.0, 0.0), far=(24.0 - 2.0 * w, 8.0),
                        torso=10.0 + w, head=3.0, lunge=3.0, drop=3.0 + 0.5 * w, shoulder=5.0,
                        feet={"far": (4.0, 0.0, 0.0)}, blade=0.0, turn="profile", squint=0.2,
                        ease="linear"))
    return keys


def pummel(body: RigBody) -> List[Key]:
    """Pummel: a head-butt into the held body. 0.20 s."""
    hold = dict(near=(30.0, 14.0, 0.0), far=(24.0, 8.0), lunge=3.0, drop=3.0, shoulder=5.0,
                feet={"far": (4.0, 0.0, 0.0)}, blade=0.0, turn="profile")
    return [
        Key(at=0.0, torso=10.0, head=3.0, **hold),
        Key(at=0.3, torso=-4.0, head=-10.0, squint=0.3, ease="in", face="strain", **hold),
        Key(at=0.55, torso=22.0, head=16.0, squint=0.6, ease="out", face="fierce",
            **{**hold, "lunge": 6.0}),
        Key(at=1.0, torso=10.0, head=3.0, **hold),
    ]


def _throw(body: RigBody, cast_near: tuple, cast_far: tuple, torso: float, head: float,
           lunge: float, drop: float, turn: str, wind: tuple, wind_torso: float) -> List[Key]:
    hold = dict(lunge=3.0, drop=3.0, shoulder=5.0, feet={"far": (4.0, 0.0, 0.0)}, blade=0.0)
    return [
        Key(at=0.0, near=(30.0, 14.0, 0.0), far=(24.0, 8.0), torso=10.0, head=3.0,
            turn="profile", **hold),
        Key(at=0.3, near=wind[0], far=wind[1], torso=wind_torso, head=-4.0, squash=0.95,
            turn="open", squint=0.4, ease="in", face="strain", **{**hold, "drop": 5.0}),
        Key(at=0.55, near=cast_near, far=cast_far, torso=torso, head=head, squash=1.05,
            turn=turn, squint=0.5, ease="out", face="fierce",
            **{**hold, "lunge": lunge, "drop": drop}),
        Key(at=0.8, near=(80.0, 60.0, 0.0), far=(70.0, 60.0), torso=torso * 0.4,
            head=head * 0.3, lunge=lunge * 0.5, drop=1.5, blade=0.0),
        rest(body, 1.0),
    ]


def throw_forward(body):
    return _throw(body, (25.0, 5.0, 0.0), (20.0, 0.0), 22.0, 6.0, 8.0, 4.0, "profile",
                  ((140.0, 120.0, 0.0), (150.0, 130.0)), -10.0)


def throw_back(body):
    return _throw(body, (190.0, 200.0, 0.0), (170.0, 175.0), -22.0, -10.0, -4.0, 3.0, "open",
                  ((20.0, -10.0, 0.0), (15.0, -15.0)), 16.0)


def throw_up(body):
    return _throw(body, (-100.0, -110.0, 0.0), (-80.0, -95.0), -10.0, -16.0, 2.0, -3.0, "open",
                  ((70.0, 50.0, 0.0), (60.0, 40.0)), 14.0)


def throw_down(body):
    return _throw(body, (80.0, 95.0, 0.0), (75.0, 90.0), 28.0, 14.0, 6.0, 9.0, "profile",
                  ((-110.0, -120.0, 0.0), (-100.0, -110.0)), -8.0)


def taunt(body: RigBody) -> List[Key]:
    """Taunt: ignite the blade, twirl it, and plant it with a proud lean. 0.9 s."""
    return [
        rest(body, 0.0),
        Key(at=0.15, near=(30.0, -30.0, -80.0), far=(60.0, 50.0), torso=2.0, head=-2.0,
            blade=1.0, squint=0.1, ease="out"),
        Key(at=0.3, near=(0.0, -60.0, -200.0), far=(60.0, 50.0), torso=0.0, head=-4.0,
            turn="open", squint=0.2, ease="linear"),
        Key(at=0.45, near=(0.0, -60.0, -380.0), far=(60.0, 50.0), torso=0.0, head=-4.0,
            turn="open", squint=0.2, ease="linear"),
        # Planted point-down at the side, chest out to the camera, a wink.
        Key(at=0.62, near=(60.0, 90.0, 90.0), far=(-10.0, -60.0), torso=-8.0, head=-8.0,
            drop=-1.0, squash=1.04, turn="open", squint=0.8, ease="out", face="blink"),
        Key(at=0.85, near=(60.0, 90.0, 90.0), far=(-15.0, -65.0), torso=-8.0, head=-7.0,
            drop=-1.0, squash=1.03, turn="open", squint=0.7, face="blink"),
        replace(rest(body, 1.0), blade=0.0),
    ]


def pet(body: RigBody) -> List[Key]:
    """Petting the dog: a crouch, a lean, and a hand stroking its head. 2.0 s.

    The companion dog is about this robot's height standing, and the robot's
    arms are short under a big head: a hand raised to a standing dog's head is
    hidden behind the robot's own. So the dog lies down with its chin low (its
    ``petted`` row), and the robot crouches, leans in and strokes at chest
    height, where the hand shows. It strokes three times with the eyes closed
    happy (the ``blink`` face), then straightens. No blade: a hand, not a cut.
    """
    lean = dict(blade=0.0, face="blink", far=(84.0, 64.0), arm_in_front=True)

    def stroke(at: float, forward: bool, bob: float) -> Key:
        # Forward runs the hand along the head to the ears; back draws it home.
        # The head nods with the stroke and the body leans into the forward pass.
        near = (2.0, -8.0, 0.0) if forward else (26.0, 8.0, 0.0)
        return Key(at=at, near=near, torso=20.0 if forward else 15.0, head=9.0 + bob,
                   drop=5.5 if forward else 5.0, squash=0.97, lunge=4.0 if forward else 2.0,
                   shoulder=5.0 if forward else 2.5, **lean)

    keys = [
        rest(body, 0.0),
        # Down into the crouch, the hand coming out, looking down at the dog.
        Key(at=0.12, near=(40.0, 30.0, 0.0), far=(80.0, 60.0), torso=10.0, head=10.0,
            drop=4.5, squash=0.96, blade=0.0, squint=0.1, ease="out", arm_in_front=True),
        # The hand lands.
        replace(stroke(0.22, True, 0.0), ease="out"),
    ]
    for i, at in enumerate((0.32, 0.42, 0.52, 0.62, 0.72, 0.8)):
        keys.append(stroke(at, i % 2 == 1, 2.0 if i % 2 == 0 else -1.0))
    keys += [
        # The hand lifts, a last happy look, and up out of the crouch.
        Key(at=0.9, near=(55.0, 40.0, 0.0), far=(78.0, 58.0), torso=4.0, head=2.0,
            drop=2.0, squash=0.99, blade=0.0, face="blink", ease="smooth", arm_in_front=True),
        rest(body, 1.0),
    ]
    return keys


#: The pose the robot holds its fireball in: both palms out at the chest, the
#: charge between them. `aim` (the held charge) is this pose, and the first
#: frame of `shoot` is this pose, because the game births the shot at the near
#: hand of `shoot`'s first frame (`SHOOT_RELEASE_PHASE`) and draws the charge at
#: the near hand of `aim`: one place. In this three-quarter drawing the near
#: shoulder is behind the chest and the near arm alone ends at the chest; the
#: far arm, whose shoulder is in front, holds the other side of the fire. The
#: head is half this robot and hides a hand at the shoulder, so the hold is at
#: the chest. The chest is open to the camera, which keeps the far shoulder
#: forward.
HOLD = dict(near=(22.0, 6.0, 0.0), far=(14.0, 2.0), torso=8.0, head=2.0, lunge=2.0, drop=3.0,
            shoulder=-4.0, feet={"far": (4.0, 0.0, 0.0)}, blade=0.0, turn="open",
            arm_in_front=True)


def shoot(body: RigBody) -> List[Key]:
    """The fireball pushed out of both palms (a Hadouken). 0.18 s: the game
    shows this row for that long after each shot (`SHOOT_ANIM_HOLD_SECS`).

    The first frame (phases 0 to 1/6) is `HOLD`, where the shot is born; then
    the palms push on past it and come home.
    """
    return [
        Key(at=0.0, face="fierce", squint=0.35, **HOLD),
        Key(at=1.0 / 6.0, face="fierce", squint=0.35, **HOLD),
        Key(at=0.45, near=(12.0, 0.0, 0.0), far=(5.0, 0.0), torso=14.0, head=4.0, lunge=6.0, drop=3.0,
            squash=1.03, shoulder=-4.0, feet={"far": (5.0, 0.0, 0.0)}, blade=0.0, turn="open",
            face="fierce", squint=0.3, ease="out", arm_in_front=True),
        Key(at=1.0, near=(55.0, 38.0, 0.0), far=(50.0, 40.0), torso=6.0, head=2.0, lunge=2.5,
            drop=2.0, shoulder=3.0, feet={"far": (2.0, 0.0, 0.0)}, blade=0.0, face="open",
            squint=0.15, arm_in_front=True),
    ]


def aim(body: RigBody) -> List[Key]:
    """The fireball held and growing, in `HOLD`. Loops on its own clock for as
    long as the button is held. The hands do not move: the game draws the
    charge at the near hand of this row, and the shot is born there. The head
    and the eyes strain with the charge."""

    def held(at: float, strain: float) -> Key:
        return Key(at=at, face="strain", squint=0.3 + 0.15 * strain, ease="smooth",
                   **{**HOLD, "head": HOLD["head"] - strain})

    return [held(0.0, 0.0), held(0.5, 1.0), held(1.0, 0.0)]


#: The frames of the `eye_laser` loop. The keys below put one key on each
#: frame, so each frame shows its key exactly.
EYE_LASER_FRAMES = 6


def eye_laser(body: RigBody) -> List[Key]:
    """The eye laser burns: a braced pose with the whole visor lit. Loops on
    its own clock for as long as the beam burns.

    The game draws the beam from the front of the VISOR along the facing, so
    the head is level and pushed forward to the target. The face is the open
    face (not the fierce face: two angry eyes looked evil). The renderer
    fills all of its visor with a red glow (`player_robot_v3._place_visor_glow`),
    so no eye shows. The hands do not fire, so both fists
    go down and back, out of the line of the beam. The torso leans back a
    little against the push of the beam, and the feet are planted wide. A
    small tremble of the head and the torso on each frame shows that the
    power continues.
    """
    wide = {"near": (-5.0, 0.0, 0.0), "far": (6.0, 0.0, 0.0)}
    keys = []
    for i in range(EYE_LASER_FRAMES + 1):
        u = i / EYE_LASER_FRAMES
        # A fast shake (each frame the other way) on a slow sway (one time
        # in the loop). The frame count is even, so the last key is the
        # first and the loop closes.
        shake = math.cos(i * math.pi)
        sway = math.sin(u * 2.0 * math.pi)
        tremble = 0.6 * shake + 0.4 * sway
        keys.append(Key(
            at=u, near=(140.0 + 2.0 * tremble, 118.0, 0.0), far=(118.0 - 2.0 * tremble, 122.0),
            torso=-5.0 + 0.8 * tremble, head=0.5 - 1.2 * tremble, lunge=2.0, drop=3.5 + 0.4 * tremble,
            squash=0.97, shoulder=-2.0, feet=wide, blade=0.0, squint=0.0, face="open",
            ease="linear"))
    return keys


def eye_laser_crouch(body: RigBody) -> List[Key]:
    """Keep the crouched head and planted feet while the visor burns."""
    keys = []
    for i in range(EYE_LASER_FRAMES + 1):
        keys.append(replace(crouched(body, i / EYE_LASER_FRAMES, ease="linear"), face="open", squint=0.0))
    return keys


#: The frames of the `zap` loop, one key on each frame.
ZAP_FRAMES = 6
#: The zapping arm, straight out at the target with the palm open: the game
#: casts the lightning from the near hand of this row (`hand_near`), so the
#: tremble moves the shoulder and the head, not the hand.
ZAP_ARM = (2.0, -2.0, 0.0)


def zap(body: RigBody) -> List[Key]:
    """Lightning from the outstretched hand: the near arm straight out at the
    target, the far arm braced back, the chest turned to the target and the
    head down behind the arm. Loops on its own clock for as long as the
    lightning crackles; the row is the body above its hips, and the legs walk
    under it. A fast shake on a slow sway shows the current in the body."""
    keys = []
    for i in range(ZAP_FRAMES + 1):
        u = i / ZAP_FRAMES
        shake = math.cos(i * math.pi)
        sway = math.sin(u * 2.0 * math.pi)
        tremble = 0.6 * shake + 0.4 * sway
        keys.append(Key(
            at=u, near=ZAP_ARM, far=(64.0 - 3.0 * tremble, 34.0),
            torso=7.0 + 0.8 * tremble, head=4.0 - 1.4 * tremble, lunge=3.0, drop=2.5 + 0.4 * tremble,
            squash=0.98, shoulder=-3.0 + 0.6 * tremble, blade=0.0, turn="profile", face="fierce",
            squint=0.35 + 0.1 * shake, ease="linear", arm_in_front=True))
    return keys


def zap_crouch(body: RigBody) -> List[Key]:
    """`zap` from the crouch: the crouched trunk and head, the arm out."""
    keys = []
    for i in range(ZAP_FRAMES + 1):
        u = i / ZAP_FRAMES
        shake = math.cos(i * math.pi)
        keys.append(replace(crouched(body, u, ease="linear"), near=ZAP_ARM, face="fierce",
                            squint=0.35 + 0.1 * shake, arm_in_front=True))
    return keys


# The game draws a held item in the hand of the blade arm: where the hand part
# is, turned as the hand part is turned (`rendering::posed_hand` in the game).
# A hand that is not turned holds the item this many degrees above level, so
# the wrist of a key is the way the item must point plus this. That is true of
# each hand, so the far hand of an item strike does not take the turn of the
# far blade (`_pose`).
ITEM_REST_DEG = 24.0
#: The strikes whose weapon is a held item the game draws.
ITEM_STRIKES = frozenset({"item_swing", "item_swing_up", "item_swing_down", "item_swing_back"})
# The batter is active from 0.08 to 0.20 seconds in a 0.36-second move.
ITEM_ACTIVE_START, ITEM_ACTIVE_END = 0.08 / 0.36, 0.20 / 0.36


def _item(points: float) -> float:
    """The wrist that holds an item so that it points ``points`` (world
    degrees, as a blade: 0 ahead, 90 down, -90 up)."""
    return points + ITEM_REST_DEG


def item_swing(body: RigBody) -> List[Key]:
    """The swing of a held item (a pool noodle): over the shoulder and down to
    the front. 0.36 s, active 0.08-0.20 (`BatterSpec` of the pool noodle).

    No blade: the item is not in this art. The game draws it in the near hand,
    so these keys put the hand, and turn it, where a swing has the item. The
    arm is the jab's: it reads in this drawing.
    """
    a0, a1 = ITEM_ACTIVE_START, ITEM_ACTIVE_END
    still = _item(-ITEM_REST_DEG)
    near, far = body.arm_rest["near"], body.arm_rest["far"]
    return [
        Key(at=0.0, near=(near.upper, near.lower, still), far=(far.upper, far.lower), blade=0.0),
        # Coil: the item up and back over the shoulder, chest open to the
        # camera, weight back, the off hand forward for balance.
        Key(at=a0 * 0.85, near=(-150.0, -160.0, _item(-125.0)), far=(30.0, 0.0), torso=-7.0, head=-3.0,
            lunge=-2.5, drop=2.5, squash=0.97, shoulder=-3.0, turn="open", squint=0.25, ease="in",
            blade=0.0, face="fierce"),
        # Over the top: the hand is high and the item points up and ahead.
        Key(at=a0 + 0.2 * (a1 - a0), near=(-70.0, -80.0, _item(-60.0)), far=(110.0, 80.0), torso=4.0,
            head=1.0, lunge=1.5, drop=2.5, shoulder=2.0, feet={"far": (2.0, 0.0, 0.0)}, turn="profile",
            squint=0.3, ease="out", blade=0.0, face="fierce"),
        # The hit: the item level at the target, a step in.
        Key(at=a0 + 0.6 * (a1 - a0), near=(28.0, 8.0, _item(4.0)), far=(150.0, 120.0), torso=13.0,
            head=4.0, lunge=5.0, drop=4.0, squash=1.03, shoulder=6.0, feet={"far": (5.0, 0.0, 0.0)},
            turn="profile", squint=0.3, ease="out", blade=0.0, face="fierce"),
        # Through: the item goes on down to the floor in front.
        Key(at=a1, near=(58.0, 40.0, _item(48.0)), far=(160.0, 140.0), torso=16.0, head=6.0, lunge=6.0,
            drop=4.5, squash=0.96, shoulder=7.0, feet={"far": (5.0, 0.0, 0.0)}, turn="profile",
            squint=0.2, blade=0.0, face="strain"),
        Key(at=a1 + 0.2, near=(74.0, 64.0, _item(30.0)), far=(115.0, 110.0), torso=8.0, head=3.0,
            lunge=3.5, drop=3.0, shoulder=3.0, feet={"far": (3.0, 0.0, 0.0)}, blade=0.0),
        Key(at=1.0, near=(near.upper, near.lower, still), far=(far.upper, far.lower), blade=0.0, ease="in"),
    ]


def directional_item_swing(body: RigBody, direction: str) -> List[Key]:
    """Turn the held item through the active window of a directional swing."""
    a0, a1 = ITEM_ACTIVE_START, ITEM_ACTIVE_END
    air = direction == "back"
    ready = rest(body, 0.0, air=air)
    wind, hit, through = {
        "up": ((76.0, 55.0, 43.0), (-70.0, -92.0, -82.0), (-103.0, -114.0, -112.0)),
        "down": ((-35.0, -83.0, -94.0), (49.0, 72.0, 82.0), (70.0, 83.0, 101.0)),
        "back": ((28.0, -4.0, -30.0), (-154.0, -166.0, -163.0), (-179.0, -188.0, -195.0)),
    }[direction]

    def arm(angles: Tuple[float, float, float]) -> Tuple[float, float, float]:
        upper, lower, item = angles
        return upper, lower, _item(item)

    # The body goes with the arm: up on its toes, or down over the front boot.
    coil, blow = {
        "up": (dict(torso=7.0, head=2.0, drop=6.0, squash=0.93),
               dict(torso=-5.0, head=-12.0, drop=-2.0, squash=1.07,
                    feet={"near": (0.0, 1.5, 14.0), "far": (0.0, 1.5, 14.0)})),
        "down": (dict(torso=-8.0, head=-6.0, drop=0.0, squash=1.04, lunge=-2.0),
                 dict(torso=20.0, head=9.0, drop=7.0, squash=0.94, lunge=5.0, feet={"far": (7.0, 0.0, 0.0)})),
        "back": ({}, {}),
    }[direction]
    return [
        ready,
        replace(ready, at=a0 * 0.66, near=arm(wind), **coil),
        replace(ready, at=a0 + 0.03, near=arm(hit), ease="out", arm_in_front=True, look_back=air, **blow),
        replace(ready, at=a1, near=arm(through), arm_in_front=True, look_back=air, **blow),
        replace(ready, at=1.0),
    ]


def calm(strike: Callable[[RigBody], List[Key]]) -> Callable[[RigBody], List[Key]]:
    """`strike` with the robot's own face: the eyes do not change at all.

    Scout is stoic about an ordinary swing, on the ground or in the air (Jon,
    2026-12-27). Only a charged swing may strain or be fierce, so the smash
    rows are the strikes that are not wrapped in this.
    """

    def keys(body: RigBody) -> List[Key]:
        return [replace(key, face="open", squint=0.0) for key in strike(body)]

    return keys


STRIKES: Dict[str, Callable[[RigBody], List[Key]]] = {
    "jab": calm(jab),
    "attack_side": calm(tilt_forward),
    "attack_up": calm(tilt_up),
    "attack_down": calm(tilt_down),
    "dash_attack": calm(dash_attack),
    "smash_charge": smash_charge,
    "smash_forward": smash_forward,
    "smash_up": smash_up,
    "smash_down": smash_down,
    "air_neutral": calm(air_neutral),
    "air_forward": calm(air_forward),
    "air_back": calm(air_back),
    "air_up": calm(air_up),
    "air_down": calm(air_down),
    "grab": grab,
    "grab_dash": grab_dash,
    "grab_hold": grab_hold,
    "pummel": pummel,
    "throw_forward": throw_forward,
    "throw_back": throw_back,
    "throw_up": throw_up,
    "throw_down": throw_down,
    "taunt": taunt,
    "pet": pet,
    "item_swing": calm(item_swing),
    "item_swing_up": lambda body: directional_item_swing(body, "up"),
    "item_swing_down": lambda body: directional_item_swing(body, "down"),
    "item_swing_back": lambda body: directional_item_swing(body, "back"),
    "lunge_thrust": calm(lunge_thrust),
    "lunge_plunge": calm(lunge_plunge),
    "crescent_arc": calm(crescent_arc),
    "crescent_sweep": calm(crescent_sweep),
    "lunge_flurry": calm(lunge_flurry),
    "lunge_corkscrew": calm(lunge_corkscrew),
    "crescent_return": calm(crescent_return),
    "crescent_rise": calm(crescent_rise),
    "crescent_dip": calm(crescent_dip),
    "crescent_rise_finish": calm(crescent_rise_finish),
    "crescent_flurry": calm(crescent_flurry),
    "shoot": shoot,
    "aim": aim,
    "eye_laser": eye_laser,
    "eye_laser_crouch": eye_laser_crouch,
    "zap": zap,
    "zap_crouch": zap_crouch,
}


def frame_phases(frames: int, loop: bool) -> List[float]:
    """The move phase each published frame stands for.

    A move row shows frame ``i`` across ``[i/n, (i+1)/n)``, so it is posed at
    the centre of that span. A looping row (a held charge) runs on its own
    clock and is posed at ``i/n``.
    """
    if loop:
        return [i / frames for i in range(frames)]
    return [(i + 0.5) / frames for i in range(frames)]


def _keyed(values: Sequence[float], loop: bool) -> dict:
    n = len(values)
    if loop:
        times = [i / n for i in range(n)] + [1.0]
        values = list(values) + [values[0]]
    else:
        times = [i / max(1, n - 1) for i in range(n)]
    return {"keys": [[round(t, 6), round(float(v), 5)] for t, v in zip(times, values)]}


def author_strikes(doc: RigDocument, rows: Dict[str, Callable[[RigBody], List[Key]]] = STRIKES) -> Dict[str, dict]:
    """Replace the clips of ``rows`` in a built v3 rig with keyed body mechanics."""
    body = RigBody(doc)
    reports = {}
    for name, keys_for in rows.items():
        clip = doc.data["clips"][name]
        keys = keys_for(body)
        if [k.at for k in keys] != sorted(k.at for k in keys):
            raise ValueError(f"{name}: key phases must be in order")
        loop = bool(clip.get("loop"))
        poses = [sample(keys, phase) for phase in frame_phases(int(clip["frames"]), loop)]
        item = name in ITEM_STRIKES
        frames = [_pose(body, pose, item=item) for pose in poses]
        smear = STRIKE_SMEAR.get(name)
        if smear is not None:
            assert len(smear) == len(frames), (name, len(smear), len(frames))
            for frame, strength in zip(frames, smear):
                frame["dash_fx"] = strength
        channels = clip["channels"]
        for key in frames[0]:
            if key.startswith("_"):
                continue
            channels[key] = _keyed([f[key] for f in frames], loop)
        # The borrowed clip's presentation channels no longer describe this row.
        for stale in ("slash", "slash_arc"):
            channels.pop(stale, None)
        # The same strike seen from the robot's other side: the blade stays in
        # the hand that holds it, which from there is the far one. The sheet's
        # mirrored row draws this clip (then mirrors it) instead of the one above.
        other = [_pose(body, pose, other_side=True, item=item) for pose in poses]
        doc.data["clips"][MIRRORED.format(name)] = {
            **{k: v for k, v in clip.items() if k != "channels"},
            "channels": {
                **{k: dict(v) for k, v in channels.items()},
                **{
                    key: _keyed([f[key] for f in other], loop)
                    for key in other[0]
                    if not key.startswith("_")
                },
            },
        }
        reports[name] = {
            "max_reach": {s: round(max(f[f"_reach_{s}"] for f in frames), 3) for s in SIDES}
        }
    return reports


__all__ = ["Key", "STRIKES", "STRIKE_SMEAR", "author_strikes", "frame_phases", "sample"]
