"""Oiler at max power: the brawler's attack rows.

At max power Oiler is a close-range brawler with his own moveset
(``game/ambition_content/assets/data/movesets/oiler_buff.ron``). These rows
replace, on his two side documents only, the caster's mimed tool swings that
``build_oiler_rig.py`` seeds there. He strikes with his fists, his shoulder,
his feet and his head.

A fight row is slaved to its move: the game shows frame
``floor(progress * frames)``. So each row here is made of

* ``live``: the strike poses. They go on every frame that shows an Active
  window of a move that draws this row (``WINDOWS``, the moveset's own
  seconds), resampled over those frames;
* ``beats``: the other key poses, each put on the frame that shows its
  move phase (a wind-up before the strike, a squeeze or a slam on the frame
  of its event, the guard at the end);

and the frames between them are eased in-betweens. If the moveset changes a
window, change ``WINDOWS``; the strike moves with it. A beat that falls on a
strike frame is an error, not a silent override.

The poses are :class:`Key` values on his own side skeleton
(``oiler_fighter_vocabulary.PoseSolver``), so the rig places his drawn parts
and draws no new ones. The left side document gets the same clips: the
target mirrors his left side into the ``~mirrored`` rows.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Dict, List, Sequence, Tuple

from oiler_fighter_vocabulary import Arm, Foot, Key, Leg, PoseSolver, Row, tween

K = Key

#: Seconds of each Active window of every move that draws the row:
#: ``row -> [(move id, start_s, end_s, duration_s), ...]``. From
#: ``movesets/oiler_buff.ron``; keep in step with it.
WINDOWS: Dict[str, List[Tuple[str, float, float, float]]] = {
    "jab": [("max_jab", 0.0667, 0.1, 0.3333), ("max_jab2", 0.0667, 0.1, 0.3667)],
    "attack_side": [("max_jab3", 0.1, 0.15, 0.5333), ("max_tilt_forward", 0.15, 0.1833, 0.5833)],
    "attack_up": [("max_tilt_up", 0.1333, 0.2167, 0.5333)],
    "attack_down": [("max_tilt_down", 0.1167, 0.1667, 0.5)],
    "dash_attack": [("max_dash_attack", 0.15, 0.2667, 0.7333)],
    "smash_forward": [("max_smash_forward", 0.3, 0.35, 0.9)],
    "smash_up": [("max_smash_up", 0.2, 0.2833, 0.8)],
    "smash_down": [("max_smash_down", 0.1333, 0.2333, 0.8333)],
    "air_neutral": [("max_air_neutral", 0.1, 0.4333, 0.8)],
    "air_forward": [("max_air_forward", 0.2333, 0.2833, 0.9)],
    "air_back": [("max_air_back", 0.15, 0.2167, 0.6667)],
    "air_up": [("max_air_up", 0.1167, 0.1833, 0.6333)],
    "air_down": [("max_air_down", 0.1667, 0.3333, 0.8667)],
    "grab": [("max_grab", 0.1167, 0.1333, 0.6333), ("max_grab_dash", 0.1833, 0.2, 0.8)],
    "special": [("max_pressure_punch", 0.2667, 0.3333, 0.75)],
    "special_up": [("max_boiler_uppercut", 0.1, 0.3667, 0.75)],
    # The clamp's capture window. Its squeeze (0.4333 s) and slam (0.6 s) are
    # events of the move; they are beats of the row.
    "special_side": [("max_hydraulic_clamp", 0.2333, 0.35, 1.0)],
}


def live_frames(row: str, frames: int) -> List[int]:
    """The frames of ``row`` that show an Active window of one of its moves."""
    out = set()
    for _move, start, end, duration in WINDOWS.get(row, ()):
        # The table writes 60 Hz ticks to four places (0.1333 s is 8 ticks);
        # count in ticks, or a window that starts on a frame boundary seems to
        # start a hair before it.
        a, b = round(start * 60) / round(duration * 60), round(end * 60) / round(duration * 60)
        out.update(i for i in range(frames) if i / frames < b and (i + 1) / frames > a)
    return sorted(out)


def _frame_of(phase: float, frames: int) -> int:
    return min(frames - 1, int(phase * frames))


def _smooth(u: float) -> float:
    return u * u * (3.0 - 2.0 * u)


def _resample(keys: Sequence[Key], j: int, count: int) -> Key:
    if len(keys) == 1:
        return keys[0]
    pos = (j / (count - 1) if count > 1 else 0.0) * (len(keys) - 1)
    k = min(int(pos), len(keys) - 2)
    return tween(keys[k], keys[k + 1], pos - k)


def phased(row: str, frames: int, live: Sequence[Key], beats: Sequence[Tuple[float, Key]]) -> List[Key]:
    """One pose per frame: ``live`` on the strike frames, each beat on the
    frame of its phase, eased in-betweens elsewhere. Frame 0 and the last
    frame must be beats."""
    fixed: Dict[int, Key] = {}
    strike = live_frames(row, frames)
    if live and not strike:
        raise ValueError(f"{row}: strike poses but no live frame")
    for j, i in enumerate(strike):
        fixed[i] = _resample(live, j, len(strike))
    for phase, key in beats:
        i = _frame_of(phase, frames)
        if i in fixed:
            raise ValueError(f"{row}: the beat at phase {phase} falls on frame {i}, which is already posed")
        fixed[i] = key
    if 0 not in fixed or frames - 1 not in fixed:
        raise ValueError(f"{row}: the first and the last frame must be posed")
    marks = sorted(fixed)
    poses = []
    for i in range(frames):
        if i in fixed:
            poses.append(fixed[i])
            continue
        lo = max(m for m in marks if m < i)
        hi = min(m for m in marks if m > i)
        poses.append(tween(fixed[lo], fixed[hi], _smooth((i - lo) / (hi - lo))))
    return poses


# ---- his stances ---------------------------------------------------------------
#: The brawler's ready stance: fists up before his chest, weight low.
GUARD = K(torso=6, head=-3, y=2, near=Arm(28, 0.5), far=Arm(14, 0.55), nf=Foot(5), ff=Foot(-6, 0, 6))
#: In the air: knees up, fists before him.
TUCK = K(torso=4, head=-2, near=Arm(40, 0.6), far=Arm(30, 0.62), nf=Leg(62, 0.7, 12), ff=Leg(96, 0.8, 22))
#: The clinch: both hands on the foe he holds (``hold_offset``) at chest height.
HOLD = K(torso=10, head=-4, y=3, x=3, near=Arm(18, 0.76), far=Arm(24, 0.72), nf=Foot(8, 0, -6), ff=Foot(-8, 0, 14))
#: The forward smash fully loaded: the rear fist drawn back past his hip, the
#: lead hand out to aim. Also the pose ``smash_charge`` shakes in.
COCKED = K(torso=-14, head=4, x=-6, y=5, near=Arm(172, 0.74), far=Arm(-6, 0.72),
           nf=Foot(6, 0, -6), ff=Foot(-9, 0, 10))


def _rows(frames: Dict[str, int]) -> Dict[str, Row]:
    rows: Dict[str, Row] = {}

    def add(name: str, live, beats, *, face: str = "stern", plant: str | None = "each", loop: bool = False):
        rows[name] = Row(phased(name, frames[name], live, beats), 0, loop=loop, face=face, plant=plant)

    # RIVET JAB / RIVET CROSS: the lead fist snapped straight out at chin
    # height from the guard, the rear fist kept home.
    add("jab", [
        K(torso=10, head=-5, x=3, y=2, near=Arm(30, 0.48), far=Arm(-3, 0.96), nf=Foot(9, 0, -4), ff=Foot(-6, 0, 8)),
        K(torso=11, head=-6, x=4, y=2, near=Arm(30, 0.48), far=Arm(-1, 0.96), nf=Foot(10, 0, -4), ff=Foot(-6, 0, 8)),
    ], [
        (0.0, replace(GUARD, torso=2, x=-1, far=Arm(26, 0.42))),
        (0.45, K(torso=8, head=-4, x=2, y=2, near=Arm(30, 0.5), far=Arm(14, 0.8), nf=Foot(8, 0, -3), ff=Foot(-6, 0, 7))),
        (1.0, GUARD),
    ])

    # PISTON SHOVE / VALVE CHOP: both fists drawn to the ribs, then both
    # forearms driven out level behind a stomp step.
    add("attack_side", [
        K(torso=14, head=-6, x=6, y=3, near=Arm(4, 0.96), far=Arm(10, 0.94), nf=Foot(13, 0, -6), ff=Foot(-9, 0, 14)),
        K(torso=17, head=-8, x=8, y=4, near=Arm(0, 0.96), far=Arm(6, 0.96), nf=Foot(14, 0, -6), ff=Foot(-10, 0, 18)),
        K(torso=16, head=-7, x=8, y=4, near=Arm(4, 0.95), far=Arm(10, 0.95), nf=Foot(14, 0, -6), ff=Foot(-10, 0, 18)),
    ], [
        (0.0, K(torso=-6, head=2, x=-3, y=3, near=Arm(125, 0.5), far=Arm(115, 0.5), nf=Foot(5), ff=Foot(-7, 0, 6))),
        (0.55, K(torso=12, head=-5, x=6, y=3, near=Arm(36, 0.86), far=Arm(40, 0.84), nf=Foot(13, 0, -4), ff=Foot(-9, 0, 12))),
        (1.0, GUARD),
    ])

    # UP TILT: a rising uppercut, dipped low and swung up past his face.
    add("attack_up", [
        K(torso=-4, head=-8, y=-1, near=Arm(-44, 0.95), far=Arm(34, 0.5), nf=Foot(6), ff=Foot(-5, 2, 18)),
        K(torso=-8, head=-6, y=-2, near=Arm(-54, 0.96), far=Arm(44, 0.55), nf=Foot(6, 1, 10), ff=Foot(-5, 3, 24)),
    ], [
        (0.0, K(torso=10, head=-4, y=5, near=Arm(110, 0.6), far=Arm(30, 0.5), nf=Foot(6), ff=Foot(-6, 0, 8))),
        (0.15, K(torso=16, head=-6, y=8, near=Arm(132, 0.62), far=Arm(30, 0.5), nf=Foot(7), ff=Foot(-7, 0, 8))),
        (0.6, K(torso=-6, head=-8, y=0, near=Arm(-54, 0.9), far=Arm(40, 0.55), nf=Foot(6), ff=Foot(-5, 1, 12))),
        (1.0, GUARD),
    ])

    # DOWN TILT: from the crouch, a low stamp-kick at the shins.
    low = K(torso=18, head=-10, y=11, near=Arm(50, 0.55), far=Arm(40, 0.55), nf=Foot(5, 0, -2), ff=Foot(-6, 0, 8))
    add("attack_down", [
        K(torso=8, head=-6, y=12, x=-2, near=Arm(60, 0.55), far=Arm(40, 0.5), nf=Leg(30, 0.98, 20), ff=Foot(-8, 0, 10)),
        K(torso=6, head=-5, y=12, x=-2, near=Arm(62, 0.55), far=Arm(42, 0.5), nf=Leg(26, 1.0, 22), ff=Foot(-8, 0, 10)),
    ], [
        (0.0, low),
        (0.6, K(torso=14, head=-8, y=11, near=Arm(54, 0.55), far=Arm(40, 0.55), nf=Leg(60, 0.72, 10), ff=Foot(-7, 0, 9))),
        (1.0, low),
    ])

    # DASH ATTACK: out of the run, a shoulder charge -- the near shoulder
    # leading, the forearm tucked across his chest, the back arm flung behind.
    charge = K(torso=34, head=-10, x=10, y=6, near=Arm(80, 0.4), far=Arm(160, 0.8),
               nf=Foot(17, 0, -10), ff=Foot(-14, 4, 40))
    add("dash_attack", [charge, replace(charge, torso=36, x=12, near=Arm(76, 0.4))], [
        (0.0, K(torso=18, head=-10, y=4, near=Arm(120, 0.7), far=Arm(140, 0.7), nf=Foot(6), ff=Foot(-10, 3, 30))),
        (0.1, K(torso=22, head=-12, y=7, x=-2, near=Arm(80, 0.45), far=Arm(150, 0.72), nf=Foot(8, 0, -4), ff=Foot(-12, 2, 30))),
        (0.55, K(torso=16, head=-8, y=6, x=8, near=Arm(80, 0.7), far=Arm(120, 0.72), nf=Foot(17, 0, -16), ff=Foot(-10, 0, 10))),
        (1.0, GUARD),
    ])

    # FORWARD SMASH: the haymaker. Fist drawn back past the hip (held there
    # while it charges), a stomp in, the whole back behind the fist.
    add("smash_forward", [
        K(torso=18, head=-8, x=9, y=3, near=Arm(-4, 0.96), far=Arm(110, 0.6), nf=Foot(16, 0, -8), ff=Foot(-10, 3, 30)),
    ], [
        (0.0, K(torso=-4, head=1, x=-2, y=3, near=Arm(120, 0.62), far=Arm(30, 0.6), nf=Foot(5), ff=Foot(-7, 0, 8))),
        (0.15, COCKED),
        (0.25, K(torso=6, head=-4, x=4, y=3, near=Arm(20, 0.5), far=Arm(60, 0.6), nf=Foot(13, 0, -6), ff=Foot(-9, 0, 16))),
        (0.45, K(torso=20, head=-9, x=10, y=4, near=Arm(4, 0.96), far=Arm(112, 0.6), nf=Foot(16, 0, -8), ff=Foot(-10, 3, 30))),
        (0.7, K(torso=12, head=-5, x=6, y=3, near=Arm(50, 0.8), far=Arm(80, 0.6), nf=Foot(13, 0, -4), ff=Foot(-9, 0, 14))),
        (1.0, GUARD),
    ])

    # UP SMASH: down into a squat, then both fists hammered up over his head.
    add("smash_up", [
        K(torso=-2, head=-6, y=-1, near=Arm(-22, 0.95), far=Arm(-12, 0.96), nf=Foot(6, 1, 10), ff=Foot(-6, 1, 12)),
        K(torso=-6, head=-6, y=-3, near=Arm(-54, 0.96), far=Arm(-44, 0.96), nf=Foot(6, 3, 24), ff=Foot(-6, 3, 26)),
    ], [
        (0.0, K(torso=10, head=-4, y=8, near=Arm(110, 0.65), far=Arm(100, 0.6), nf=Foot(7), ff=Foot(-7, 0, 6))),
        (0.12, K(torso=18, head=-6, y=10, near=Arm(138, 0.7), far=Arm(128, 0.66), nf=Foot(10, 0, -2), ff=Foot(-10, 0, 8))),
        (0.5, K(torso=-5, head=-6, y=-1, near=Arm(-54, 0.95), far=Arm(-44, 0.95), nf=Foot(6, 1, 12), ff=Foot(-6, 1, 14))),
        (0.75, K(torso=4, head=-4, y=3, near=Arm(20, 0.7), far=Arm(30, 0.7), nf=Foot(6), ff=Foot(-6, 0, 6))),
        (1.0, GUARD),
    ])

    # DOWN SMASH: both fists raised high, then driven into the floor to both
    # sides of him from a sumo squat.
    add("smash_down", [
        K(torso=18, head=-10, y=15, near=Arm(54, 0.96), far=Arm(138, 0.96), nf=Foot(15, 0, -4), ff=Foot(-15, 0, 4)),
        K(torso=20, head=-11, y=16, near=Arm(58, 0.96), far=Arm(134, 0.96), nf=Foot(15, 0, -4), ff=Foot(-15, 0, 4)),
    ], [
        (0.0, K(torso=-6, head=-6, y=-1, near=Arm(-140, 0.85), far=Arm(-120, 0.9), nf=Foot(9), ff=Foot(-9))),
        (0.5, K(torso=18, head=-10, y=15, near=Arm(62, 0.96), far=Arm(130, 0.96), nf=Foot(15, 0, -4), ff=Foot(-15, 0, 4))),
        (1.0, GUARD),
    ])

    # The forward smash's loaded pose, held and shaking while a smash charges.
    rows["smash_charge"] = Row([
        replace(COCKED, torso=COCKED.torso + 1.2 * s, y=COCKED.y + 0.6 * s,
                near=Arm(COCKED.near.deg + 3 * s, COCKED.near.frac))
        for s in (1, -1, 0.5, -0.5)
    ], 0, loop=True, plant="each", face="stern")

    # NEUTRAIR: the lariat -- both arms flung straight out and swung round,
    # knees up.
    add("air_neutral", [
        K(torso=0, head=-4, near=Arm(6, 0.96), far=Arm(174, 0.96), nf=Leg(70, 0.78, 15), ff=Leg(108, 0.86, 22)),
        K(torso=4, head=-2, near=Arm(-6, 0.96), far=Arm(186, 0.96), nf=Leg(62, 0.74, 15), ff=Leg(112, 0.86, 22)),
        K(torso=-2, head=-5, near=Arm(10, 0.96), far=Arm(170, 0.96), nf=Leg(72, 0.78, 15), ff=Leg(104, 0.86, 22)),
    ], [
        (0.0, K(torso=8, head=-2, near=Arm(80, 0.45), far=Arm(100, 0.45), nf=Leg(56, 0.66, 10), ff=Leg(92, 0.74, 20))),
        (0.75, K(torso=4, head=-3, near=Arm(40, 0.8), far=Arm(140, 0.8), nf=Leg(64, 0.72, 12), ff=Leg(100, 0.8, 20))),
        (1.0, TUCK),
    ], plant=None)

    # FORWARD AIR: a double-fist hammer from over his head down through the front.
    add("air_forward", [
        K(torso=16, head=-6, near=Arm(40, 0.96), far=Arm(46, 0.96), nf=Leg(70, 0.74, 14), ff=Leg(112, 0.86, 22)),
    ], [
        (0.0, K(torso=0, head=-4, near=Arm(-40, 0.8), far=Arm(-30, 0.8), nf=Leg(66, 0.7, 12), ff=Leg(98, 0.8, 20))),
        (0.15, K(torso=-8, head=-4, near=Arm(-150, 0.72), far=Arm(-130, 0.8), nf=Leg(76, 0.8, 16), ff=Leg(106, 0.86, 24))),
        (0.45, K(torso=20, head=-6, near=Arm(74, 0.96), far=Arm(80, 0.96), nf=Leg(70, 0.74, 14), ff=Leg(112, 0.86, 22))),
        (1.0, TUCK),
    ], plant=None)

    # BACK AIR: a mule kick -- the back heel driven out behind him at hip
    # height, his chest over the front knee.
    add("air_back", [
        K(tilt=16, torso=6, head=-12, near=Arm(30, 0.7), far=Arm(50, 0.7), nf=Leg(70, 0.66, 10), ff=Leg(172, 1.0, 40)),
        K(tilt=18, torso=6, head=-12, near=Arm(32, 0.7), far=Arm(52, 0.7), nf=Leg(72, 0.66, 10), ff=Leg(168, 1.0, 42)),
    ], [
        (0.0, K(torso=12, head=-6, near=Arm(40, 0.6), far=Arm(60, 0.6), nf=Leg(70, 0.7, 10), ff=Leg(70, 0.5, 10))),
        (0.55, K(tilt=10, torso=6, head=-8, near=Arm(36, 0.66), far=Arm(56, 0.66), nf=Leg(70, 0.7, 10), ff=Leg(140, 0.8, 30))),
        (1.0, TUCK),
    ], plant=None)

    # UP AIR: both fists hammered straight up from the hips.
    add("air_up", [
        K(torso=-6, head=-8, near=Arm(-48, 0.95), far=Arm(-40, 0.95), nf=Leg(98, 0.92, 30), ff=Leg(84, 0.9, 28)),
        K(torso=-8, head=-6, near=Arm(-54, 0.96), far=Arm(-44, 0.96), nf=Leg(98, 0.94, 32), ff=Leg(84, 0.92, 30)),
    ], [
        (0.0, K(torso=10, head=-2, near=Arm(112, 0.68), far=Arm(100, 0.68), nf=Leg(60, 0.7, 10), ff=Leg(94, 0.76, 20))),
        (0.6, K(torso=-6, head=-9, near=Arm(-52, 0.94), far=Arm(-42, 0.94), nf=Leg(80, 0.84, 24), ff=Leg(96, 0.86, 26))),
        (1.0, TUCK),
    ], plant=None)

    # DOWN AIR: the stomp -- knees pulled up, then both heels driven straight
    # down, the arms flung up.
    add("air_down", [
        K(torso=2, head=4, near=Arm(-28, 0.92), far=Arm(-152, 0.9), nf=Leg(88, 1.0, 40), ff=Leg(94, 1.0, 40)),
        K(torso=0, head=5, near=Arm(-32, 0.94), far=Arm(-156, 0.92), nf=Leg(90, 1.0, 44), ff=Leg(92, 1.0, 44)),
    ], [
        (0.0, K(torso=8, head=-2, near=Arm(20, 0.7), far=Arm(-170, 0.7), nf=Leg(34, 0.56, 0), ff=Leg(50, 0.56, 0))),
        (0.6, K(torso=2, head=3, near=Arm(-20, 0.88), far=Arm(-160, 0.86), nf=Leg(86, 0.96, 34), ff=Leg(96, 0.96, 34))),
        (1.0, TUCK),
    ], plant=None)

    # CLINCH: both arms thrown out wide and low, then shut on whatever is there.
    add("grab", [
        K(torso=20, head=-8, x=6, y=5, near=Arm(10, 0.96), far=Arm(-6, 0.96), nf=Foot(14, 0, -8), ff=Foot(-10, 0, 22)),
    ], [
        (0.0, K(torso=8, head=-3, x=-1, y=4, near=Arm(112, 0.62), far=Arm(100, 0.62), nf=Foot(5), ff=Foot(-7, 0, 8))),
        (0.3, K(torso=20, head=-8, x=6, y=5, near=Arm(24, 0.8), far=Arm(18, 0.78), nf=Foot(14, 0, -8), ff=Foot(-10, 0, 22))),
        (0.6, K(torso=12, head=-5, x=3, y=4, near=Arm(40, 0.66), far=Arm(34, 0.64), nf=Foot(10, 0, -4), ff=Foot(-8, 0, 12))),
        (1.0, GUARD),
    ])
    rows["grab_hold"] = Row([
        replace(HOLD, torso=HOLD.torso + 1.0 * s, y=HOLD.y + 0.5 * s) for s in (0.0, 1.0, 0.0, -1.0)
    ], 0, loop=True, plant="each", face="stern", blink=[0, 1, 0, 0])
    # PUMMEL: a headbutt over the clinch.
    add("pummel", [], [
        (0.0, replace(HOLD, torso=-2, head=-16, x=0)),
        (0.43, replace(HOLD, torso=30, head=24, x=8)),
        (0.7, replace(HOLD, torso=18, head=10, x=5)),
        (1.0, HOLD),
    ])

    # THROWS. The foe leaves him on frame 3 of 6 in each.
    # Forward: gathered in, then both palms shoved straight through him.
    add("throw_forward", [], [
        (0.0, HOLD),
        (0.2, K(torso=2, head=-4, x=-2, y=3, near=Arm(44, 0.52), far=Arm(52, 0.52), nf=Foot(5), ff=Foot(-10, 0, 18))),
        (0.4, K(torso=14, head=-6, x=3, y=4, near=Arm(14, 0.8), far=Arm(20, 0.8), nf=Foot(12, 0, -6), ff=Foot(-12, 0, 24))),
        (0.55, K(torso=22, head=-9, x=8, y=5, near=Arm(-4, 0.96), far=Arm(4, 0.96), nf=Foot(18, 0, -10), ff=Foot(-14, 3, 34))),
        (0.75, K(torso=18, head=-7, x=7, y=4, near=Arm(10, 0.96), far=Arm(16, 0.96), nf=Foot(17, 0, -8), ff=Foot(-13, 2, 28))),
        (1.0, GUARD),
    ])
    # Back: the suplex -- heaved up, arched back over his own head, slammed
    # into the floor behind him.
    add("throw_back", [], [
        (0.0, HOLD),
        (0.2, K(torso=-6, head=-10, y=5, near=Arm(-40, 0.82), far=Arm(-30, 0.82), nf=Foot(6, 0, -6), ff=Foot(-6))),
        (0.4, K(tilt=-8, torso=-24, head=-20, x=-3, y=6, near=Arm(-128, 0.96), far=Arm(-118, 0.96), nf=Foot(8, 0, -16), ff=Foot(-8))),
        (0.6, K(tilt=-12, torso=-26, head=-20, x=-1, y=12, near=Arm(150, 0.94), far=Arm(142, 0.94), nf=Foot(9, 0, -20), ff=Foot(-9, 0, 0))),
        (0.8, K(tilt=-6, torso=-14, head=-10, x=-3, y=8, near=Arm(130, 0.85), far=Arm(120, 0.85), nf=Foot(7, 0, -8), ff=Foot(-8))),
        (1.0, GUARD),
    ])
    # Up: scooped from a squat and heaved straight up over his head.
    add("throw_up", [], [
        (0.0, HOLD),
        (0.2, K(torso=18, head=-6, y=13, near=Arm(50, 0.8), far=Arm(56, 0.8), nf=Foot(6), ff=Foot(-6, 0, 10))),
        (0.4, K(torso=0, head=-12, y=3, near=Arm(-46, 0.9), far=Arm(-40, 0.9), nf=Foot(5), ff=Foot(-5, 0, 6))),
        (0.58, K(torso=-6, head=-6, y=-2, near=Arm(-54, 0.96), far=Arm(-44, 0.96), nf=Foot(5, 3, 26), ff=Foot(-5, 3, 28))),
        (0.8, K(torso=-4, head=-6, y=0, near=Arm(-50, 0.94), far=Arm(-40, 0.94), nf=Foot(5, 1, 10), ff=Foot(-5, 1, 12))),
        (1.0, GUARD),
    ])
    # Down: lifted up, then pressed flat into the floor before him.
    add("throw_down", [], [
        (0.0, HOLD),
        (0.2, K(torso=-6, head=-6, y=2, near=Arm(-52, 0.94), far=Arm(-42, 0.94), nf=Foot(6, 0, -6), ff=Foot(-6))),
        (0.4, K(torso=16, head=-4, y=8, x=2, near=Arm(14, 0.96), far=Arm(20, 0.96), nf=Foot(10, 0, -4), ff=Foot(-10, 0, 14))),
        (0.63, K(torso=38, head=4, y=18, x=4, near=Arm(64, 0.96), far=Arm(70, 0.96), nf=Foot(13, 0, -6), ff=Foot(-12, 0, 30))),
        (0.8, K(torso=34, head=2, y=16, x=4, near=Arm(70, 0.95), far=Arm(74, 0.95), nf=Foot(13, 0, -6), ff=Foot(-12, 0, 28))),
        (1.0, GUARD),
    ])

    # PRESSURE PUNCH: rooted -- the feet do not move. The rear fist is drawn
    # back to the hip and held there while it charges, then the arm fires
    # straight out like a piston, the hips behind it.
    rooted_n, rooted_f = Foot(10, 0, -4), Foot(-12, 0, 12)
    add("special", [
        K(torso=16, head=-8, x=7, y=5, near=Arm(-2, 0.96), far=Arm(118, 0.6), nf=rooted_n, ff=rooted_f),
        K(torso=18, head=-9, x=8, y=5, near=Arm(0, 0.96), far=Arm(122, 0.6), nf=rooted_n, ff=rooted_f),
    ], [
        (0.0, K(torso=4, head=-2, y=4, near=Arm(60, 0.55), far=Arm(30, 0.55), nf=Foot(8, 0, -2), ff=Foot(-10, 0, 8))),
        (0.1, K(torso=-10, head=3, x=-4, y=6, near=Arm(162, 0.6), far=Arm(-4, 0.84), nf=rooted_n, ff=rooted_f)),
        (0.25, K(torso=-14, head=5, x=-5, y=7, near=Arm(170, 0.62), far=Arm(-8, 0.88), nf=rooted_n, ff=rooted_f)),
        (0.58, K(torso=17, head=-8, x=8, y=5, near=Arm(2, 0.96), far=Arm(120, 0.6), nf=rooted_n, ff=rooted_f)),
        (0.8, K(torso=8, head=-4, x=3, y=4, near=Arm(56, 0.62), far=Arm(60, 0.56), nf=rooted_n, ff=rooted_f)),
        (1.0, GUARD),
    ])

    # BOILER UPPERCUT: a crouch, then one fist driven up from the floor and on
    # over his head as he rises off it.
    add("special_up", [
        K(torso=8, head=-6, y=3, near=Arm(-14, 0.9), far=Arm(84, 0.55), nf=Foot(6, 0, -2), ff=Foot(-6, 2, 24)),
        K(torso=-4, head=-10, y=-2, near=Arm(-48, 0.96), far=Arm(100, 0.6), nf=Leg(96, 0.96, 30), ff=Leg(104, 0.94, 40)),
        K(torso=-8, head=-6, y=-3, near=Arm(-54, 0.96), far=Arm(112, 0.62), nf=Leg(84, 0.88, 22), ff=Leg(104, 0.96, 40)),
    ], [
        (0.0, K(torso=18, head=-8, y=11, near=Arm(122, 0.6), far=Arm(50, 0.55), nf=Foot(7), ff=Foot(-7, 0, 8))),
        (0.65, K(torso=-8, head=-6, y=-3, near=Arm(-52, 0.96), far=Arm(110, 0.62), nf=Leg(80, 0.84, 20), ff=Leg(102, 0.94, 36))),
        (1.0, K(torso=-3, head=-6, y=-2, near=Arm(-22, 0.86), far=Arm(-150, 0.84), nf=Leg(70, 0.78, 16), ff=Leg(100, 0.94, 30))),
    ], plant=None)

    # HYDRAULIC CLAMP: both arms swung back, a lunge, both arms shut on the
    # foe like a press (the capture window), a squeeze (its pummel), a lift,
    # and a slam into the floor before him (its throw).
    lunge_n, lunge_f = Foot(17, 0, -8), Foot(-14, 3, 34)
    add("special_side", [
        K(torso=22, head=-10, x=10, y=5, near=Arm(18, 0.96), far=Arm(-22, 0.96), nf=lunge_n, ff=lunge_f),
        K(torso=22, head=-10, x=10, y=5, near=Arm(14, 0.9), far=Arm(-4, 0.9), nf=lunge_n, ff=lunge_f),
    ], [
        (0.0, K(torso=-6, head=1, x=-3, y=6, near=Arm(150, 0.7), far=Arm(160, 0.7), nf=Foot(6, 0, -4), ff=Foot(-10, 0, 12))),
        (0.15, K(torso=20, head=-10, x=6, y=6, near=Arm(70, 0.8), far=Arm(56, 0.8), nf=Foot(15, 0, -8), ff=Foot(-14, 3, 34))),
        (0.433, K(torso=14, head=6, x=8, y=6, near=Arm(18, 0.7), far=Arm(12, 0.68), nf=lunge_n, ff=Foot(-12, 0, 24))),
        (0.55, K(torso=-8, head=-6, x=6, y=3, near=Arm(-50, 0.9), far=Arm(-40, 0.9), nf=Foot(15, 0, -6), ff=Foot(-11, 0, 12))),
        (0.6, K(torso=36, head=2, x=10, y=16, near=Arm(64, 0.96), far=Arm(70, 0.96), nf=Foot(16, 0, -6), ff=Foot(-14, 0, 30))),
        (0.7, K(torso=34, head=1, x=10, y=15, near=Arm(68, 0.96), far=Arm(72, 0.96), nf=Foot(16, 0, -6), ff=Foot(-14, 0, 28))),
        (1.0, GUARD),
    ])

    # EASE OFF (power down): braced and clenched, then the pressure let out --
    # head back, chest open, arms dropped -- and settled into his ease.
    add("special_down", [], [
        (0.0, K(torso=6, head=8, y=3, near=Arm(40, 0.45), far=Arm(30, 0.45), nf=Foot(4), ff=Foot(-5))),
        (0.2, K(torso=-10, head=-16, y=-1, near=Arm(128, 0.95), far=Arm(56, 0.95), nf=Foot(4), ff=Foot(-5, 1, 8))),
        (0.5, K(torso=4, head=5, y=2, near=Arm(100, 0.9), far=Arm(84, 0.9), nf=Foot(3), ff=Foot(-3))),
        (1.0, K(torso=2, head=2, near=Arm(92, 0.9), far=Arm(90, 0.92))),
    ], face="pleased")
    return rows


def brawler_clips(doc: dict, frames: Dict[str, int], ms: Dict[str, int]) -> Tuple[Dict[str, dict], Dict[str, str], Dict[str, str]]:
    """``(clips, faces, plants)`` of the brawler rows on one side document.

    ``frames``/``ms`` are the published rows' frame counts and timings (the
    sprite target's), so a clip has one pose per published frame."""
    solver = PoseSolver(doc)
    clips, faces, plants = {}, {}, {}
    for name, row in _rows(frames).items():
        if len(row.poses) != frames[name]:
            raise ValueError(f"{name}: {len(row.poses)} poses for {frames[name]} frames")
        row.ms = ms[name]
        clips[name] = solver.clip(row)
        faces[name] = row.face
        if row.plant:
            plants[name] = row.plant
    return clips, faces, plants


__all__ = ["GUARD", "HOLD", "TUCK", "WINDOWS", "brawler_clips", "live_frames", "phased"]
