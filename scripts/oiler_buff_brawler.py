"""Oiler at max power: the brawler's attack rows.

At max power Oiler is a close-range brawler with his own moveset
(``game/ambition_content/assets/data/movesets/oiler_buff.ron``). These rows
replace, on his two side documents only, the caster's mimed tool swings that
``build_oiler_rig.py`` seeds there. He strikes with his fists, his shoulder,
his feet and his head.

A fight row is slaved to its move: the game shows frame
``floor(progress * frames)``. So each row here is made of

* ``live``: the strike poses. They go on every frame that shows an Active
  window of a move that draws this row (read from the moveset, ``MOVESET``),
  resampled over those frames;
* ``beats``: the other key poses, each put on the frame that shows its
  move phase (a wind-up before the strike, a squeeze or a slam on the frame
  of its event, the guard at the end);

and the frames between them are eased in-betweens. Change a window in the
moveset and rebuild the rig: the strike moves with it. A beat that falls on a
strike frame is an error, not a silent override.

A pose names the view it is drawn in (``Key.view``): a cross turns his chest
to the camera, a smash squares him up. The side documents' clip then carries
``views`` (one per frame) and the target draws each frame from its view's
document; the other documents get the clip solved on their own skeleton.

The poses are :class:`Key` values on his own side skeleton
(``oiler_fighter_vocabulary.PoseSolver``), so the rig places his drawn parts
and draws no new ones. The left side document gets the same clips: the
target mirrors his left side into the ``~mirrored`` rows.
"""

from __future__ import annotations

import re
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from oiler_fighter_vocabulary import Arm, Foot, Hand, Key, Leg, PoseSolver, Row, tween

K = Key

#: The moveset the rows are slaved to. The rows read its windows; nothing
#: here restates a time.
MOVESET = Path(__file__).resolve().parents[3] / "game/ambition_content/assets/data/movesets/oiler_buff.ron"


@lru_cache(maxsize=1)
def moves() -> Dict[str, dict]:
    """The moves of ``MOVESET`` by id (needs the game checkout around the
    renderer: the rig documents are built from it, then published alone)."""
    from ambition_sprite2d_renderer.core.equivalence import parse_ron

    if not MOVESET.exists():
        raise FileNotFoundError(f"{MOVESET}: the brawler rows are built from the game's moveset")
    text = re.sub(r"//[^\n]*", "", MOVESET.read_text()).replace("r#", "")
    table = parse_ron(text)["entities"][0]["contracts"]["moveset"]["moves"]
    return {m["id"]: m for m in table}


def windows() -> Dict[str, List[Tuple[str, float, float, float]]]:
    """``row -> [(move id, start_s, end_s, duration_s), ...]``: each Active
    window of every move that draws the row."""
    out: Dict[str, List[Tuple[str, float, float, float]]] = {}
    for mid, m in moves().items():
        for w in m["windows"]:
            if w["tag"] == "Active":
                out.setdefault(m["clip"]["clip"], []).append((mid, w["start_s"], w["end_s"], m["duration_s"]))
    return out


def phase_of(move: str, at_s: float) -> float:
    """The row phase that shows ``at_s`` of ``move`` (for a beat on an event)."""
    return at_s / moves()[move]["duration_s"]


def event_phase(move: str, kind: str, effect: str | None = None) -> float:
    """Read the pose phase from one move event."""
    event, = (
        event for event in moves()[move]["events"]
        if event["kind"]["__variant__"] == kind
        and (effect is None or event["kind"]["__data__"][0]["key"] == effect)
    )
    return phase_of(move, event["at_s"])


def live_frames(row: str, frames: int) -> List[int]:
    """The frames of ``row`` that show an Active window of one of its moves."""
    out = set()
    for _move, start, end, duration in windows().get(row, ()):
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

    # RIVET JAB: the lead (near) fist snapped straight out at chin height off
    # a half step, the rear fist home at the chin. It ends with the lead hand
    # coming back, so the cross can fire from it.
    jab_out = K(torso=13, head=-6, x=4, y=3, near=Arm(-6, 0.98), far=Arm(22, 0.42),
                nf=Foot(12, 0, -5), ff=Foot(-7, 0, 9))
    add("jab", [jab_out, replace(jab_out, torso=14, x=5, near=Arm(-5, 0.99))], [
        (0.0, replace(GUARD, torso=8, y=3, near=Arm(14, 0.62))),
        (0.4, K(torso=11, head=-5, x=3, y=3, near=Arm(0, 0.86), far=Arm(22, 0.44), nf=Foot(11, 0, -4), ff=Foot(-7, 0, 9))),
        (0.62, K(torso=9, head=-4, x=2, y=3, near=Arm(14, 0.66), far=Arm(22, 0.46), nf=Foot(9, 0, -3), ff=Foot(-7, 0, 8))),
        (1.0, GUARD),
    ])

    # RIVET CROSS: the rear (far) fist. The hips and shoulders turn the
    # chest to the camera (three-quarter) behind it, the rear heel comes up
    # and pivots, the lead fist is pulled back to the ribs.
    cross = K(torso=12, head=-5, x=6, y=4, near=Arm(70, 0.45), far=Arm(-4, 0.98),
              nf=Foot(8, 0, -4), ff=Foot(-3, 2, 14), view="three_quarter")
    add("jab_2", [cross, replace(cross, torso=13, x=7, far=Arm(-3, 0.99))], [
        (0.0, K(torso=12, head=-5, x=4, y=3, near=Arm(8, 0.8), far=Arm(26, 0.4), nf=Foot(12, 0, -5), ff=Foot(-7, 1, 14))),
        (0.4, replace(cross, torso=10, far=Arm(8, 0.8), near=Arm(60, 0.5))),
        (0.62, K(torso=10, head=-4, x=4, y=3, near=Arm(40, 0.5), far=Arm(14, 0.7), nf=Foot(10, 0, -4), ff=Foot(-6, 1, 12))),
        (1.0, GUARD),
    ])

    # RIVET HAMMER: the payoff. The lead fist rises behind his head and comes
    # over the top like a riveting hammer onto the foe's crown, his weight
    # dropping through the front knee; held a beat at the bottom.
    add("jab_3", [
        K(torso=6, head=-6, x=4, y=3, near=Arm(-62, 0.94), far=Arm(40, 0.5), nf=Foot(13, 0, -6), ff=Foot(-8, 1, 14)),
        K(torso=22, head=-6, x=8, y=8, near=Arm(28, 0.9), far=Arm(50, 0.5), nf=Foot(15, 0, -8), ff=Foot(-9, 2, 22)),
    ], [
        (0.0, K(torso=2, head=0, x=3, y=3, near=Arm(-100, 0.7), far=Arm(14, 0.8), nf=Foot(10, 0, -4), ff=Foot(-6, 2, 16))),
        (0.09, K(torso=-12, head=4, x=0, y=2, near=Arm(-150, 0.8), far=Arm(26, 0.55), nf=Foot(11, 0, -4), ff=Foot(-8, 0, 10))),
        (0.34, K(torso=26, head=-4, x=8, y=9, near=Arm(52, 0.84), far=Arm(56, 0.5), nf=Foot(15, 0, -8), ff=Foot(-9, 2, 24))),
        (0.55, K(torso=24, head=-4, x=8, y=9, near=Arm(56, 0.82), far=Arm(56, 0.52), nf=Foot(15, 0, -8), ff=Foot(-9, 2, 24))),
        (0.8, K(torso=12, head=-4, x=3, y=4, near=Arm(36, 0.6), far=Arm(24, 0.55), nf=Foot(9, 0, -3), ff=Foot(-7, 0, 9))),
        (1.0, GUARD),
    ])

    # MOMENT ARM (f-tilt): a stiff side kick. The near knee chambers up to
    # his belt, then the leg locks out as a lever from the hip, the heel
    # swung from low up to level; he leans away over the standing leg.
    kick = K(tilt=-14, torso=-4, head=4, x=-2, y=1, near=Arm(30, 0.5), far=Arm(60, 0.5),
             nf=Leg(-2, 0.98, -30), ff=Foot(-6, 0, 4))
    add("attack_side", [kick], [
        (0.0, replace(GUARD, y=3, torso=8)),
        (0.09, K(tilt=-4, torso=4, head=0, y=1, near=Arm(36, 0.5), far=Arm(50, 0.55), nf=Leg(44, 0.5, 14), ff=Foot(-6, 0, 4))),
        (0.17, K(tilt=-10, torso=-4, head=3, x=-1, y=1, near=Arm(32, 0.5), far=Arm(64, 0.5), nf=Leg(36, 0.92, -20), ff=Foot(-6, 0, 4))),
        (0.34, replace(kick, tilt=-13, nf=Leg(-1, 0.97, -28))),
        (0.5, K(tilt=-6, torso=2, head=1, y=1, near=Arm(32, 0.5), far=Arm(56, 0.52), nf=Leg(36, 0.55, 14), ff=Foot(-6, 0, 4))),
        (0.7, K(torso=6, head=-2, y=3, near=Arm(28, 0.5), far=Arm(18, 0.55), nf=Foot(8, 0, -4), ff=Foot(-6, 0, 6))),
        (1.0, GUARD),
    ])

    # HALF TURN (u-tilt): the near arm, locked straight, swung through a
    # half circle from his front over his head to his back (e^{i pi} = -1);
    # his chest lifts and he leans back under it.
    add("attack_up", [
        K(torso=0, head=-6, x=2, y=1, near=Arm(-38, 0.98), far=Arm(40, 0.5), nf=Foot(8, 0, -4), ff=Foot(-6, 0, 8)),
        K(torso=-6, head=-10, x=1, y=0, near=Arm(-88, 0.99), far=Arm(44, 0.5), nf=Foot(8, 0, -4), ff=Foot(-6, 0, 8)),
        K(torso=-12, head=-8, x=0, y=1, near=Arm(-140, 0.98), far=Arm(50, 0.5), nf=Foot(8, 0, -4), ff=Foot(-6, 0, 8)),
    ], [
        (0.0, replace(GUARD, y=3)),
        (0.12, K(torso=14, head=-4, x=3, y=5, near=Arm(30, 0.9), far=Arm(30, 0.5), nf=Foot(9, 0, -4), ff=Foot(-6, 0, 8))),
        (0.48, K(torso=-14, head=-6, x=-1, y=2, near=Arm(-168, 0.95), far=Arm(52, 0.5), nf=Foot(8, 0, -4), ff=Foot(-6, 0, 8))),
        (0.62, K(torso=-10, head=-4, x=-1, y=2, near=Arm(170, 0.86), far=Arm(48, 0.52), nf=Foot(8, 0, -4), ff=Foot(-6, 0, 8))),
        (0.8, K(torso=0, head=-2, y=2, near=Arm(110, 0.7), far=Arm(30, 0.55), nf=Foot(6, 0, -2), ff=Foot(-6, 0, 7))),
        (1.0, GUARD),
    ])

    # CRANK SWEEP (d-tilt): down low, the far hand on the floor as a pivot,
    # the near leg swept flat along the floor out in front of him like a
    # crank arm turning about it.
    low = K(torso=26, head=-12, y=16, x=-2, near=Arm(52, 0.6), far=Arm(58, 0.6), nf=Foot(6, 0, -2), ff=Foot(-5, 0, 8))
    add("attack_down", [
        K(tilt=-6, torso=24, head=-12, y=20, x=-4, near=Arm(10, 0.8), far=Hand(-10, 4, 70), nf=Leg(36, 0.96, -12), ff=Foot(-10, 0, 34)),
        K(tilt=-8, torso=22, head=-11, y=20, x=-5, near=Arm(0, 0.85), far=Hand(-10, 4, 70), nf=Leg(26, 1.0, -18), ff=Foot(-10, 0, 34)),
    ], [
        (0.0, replace(low, y=10, torso=18)),
        (0.12, K(tilt=-2, torso=26, head=-12, y=20, x=-3, near=Arm(40, 0.7), far=Hand(-8, 4, 70), nf=Leg(70, 0.55, 0), ff=Foot(-9, 0, 30))),
        (0.42, K(tilt=-8, torso=22, head=-11, y=20, x=-5, near=Arm(4, 0.82), far=Hand(-10, 4, 70), nf=Leg(26, 1.0, -18), ff=Foot(-10, 0, 34))),
        (0.62, K(torso=26, head=-12, y=19, x=-3, near=Arm(40, 0.6), far=Arm(64, 0.7), nf=Leg(40, 0.62, 4), ff=Foot(-8, 0, 24))),
        (1.0, low),
    ])

    # BOILER RAM (dash attack): out of the run, a drive step -- the near foot
    # planted hard, everything low -- then the near shoulder rammed in with
    # the body near level behind it, and his momentum carries him on into a
    # stumbling catch step.
    ram = K(torso=40, head=-14, x=12, y=10, near=Arm(100, 0.42), far=Arm(150, 0.84),
            nf=Foot(18, 0, -10), ff=Foot(-16, 5, 46))
    add("dash_attack", [
        ram, replace(ram, torso=42, x=13), replace(ram, torso=40, x=13, far=Arm(140, 0.82)),
    ], [
        (0.0, K(torso=22, head=-12, y=4, x=2, near=Arm(40, 0.7), far=Arm(150, 0.72), nf=Foot(14, 6, -6), ff=Foot(-12, 2, 30))),
        (0.08, K(torso=28, head=-12, y=10, x=4, near=Arm(70, 0.5), far=Arm(160, 0.76), nf=Foot(16, 0, -14), ff=Foot(-14, 2, 34))),
        (0.43, replace(ram, torso=34, x=12, y=8, far=Arm(120, 0.78))),
        (0.55, K(torso=26, head=-10, x=10, y=8, near=Arm(60, 0.7), far=Arm(90, 0.7), nf=Foot(16, 0, -10), ff=Foot(-4, 8, 30))),
        (0.68, K(torso=20, head=-8, x=8, y=6, near=Arm(40, 0.74), far=Arm(70, 0.74), nf=Foot(12, 0, -6), ff=Foot(8, 3, 4))),
        (0.84, K(torso=12, head=-5, x=5, y=4, near=Arm(36, 0.6), far=Arm(30, 0.6), nf=Foot(10, 0, -4), ff=Foot(-4, 0, 8))),
        (1.0, GUARD),
    ])

    # ANGULAR MOMENTUM (f-smash): the coiled haymaker. Wound up in profile
    # -- leaning back, the lead hand out to aim, the rear (far) fist drawn
    # back behind his back, the front foot up to step -- he holds there while
    # it charges (frame 2, half the startup). Then the whole body turns
    # through three-quarter to square on to the camera (his chest swings to
    # the front, carrying the far arm round) and the far fist arrives level,
    # the arm straight out to the side of a front-on body: the turn IS the
    # blow. He follows through across and turns back to profile.
    coiled = K(tilt=-6, torso=-18, head=6, x=-6, y=6, near=Arm(-8, 0.72), far=Arm(176, 0.9),
               nf=Foot(4, 5, -4), ff=Foot(-10, 0, 12))
    add("smash_forward", [
        K(torso=14, head=-4, x=12, y=12, near=Arm(170, 0.86), far=Arm(-6, 0.98),
          nf=Foot(-16, 0, 0), ff=Foot(14, 0, 0), view="front"),
        K(torso=16, head=-4, x=13, y=12, near=Arm(166, 0.86), far=Arm(-2, 0.99),
          nf=Foot(-16, 0, 0), ff=Foot(14, 0, 0), view="front"),
    ], [
        (0.0, replace(GUARD, y=3)),
        (0.07, K(tilt=-3, torso=-8, head=3, x=-3, y=5, near=Arm(0, 0.7), far=Arm(150, 0.75), nf=Foot(5, 2, -4), ff=Foot(-9, 0, 10))),
        (0.13, coiled),
        (0.2, replace(coiled, torso=-6, x=0, y=8, nf=Foot(12, 0, -8), far=Arm(160, 0.85))),
        (0.26, K(torso=10, head=-2, x=6, y=10, near=Arm(120, 0.7), far=Arm(-50, 0.9),
                 nf=Foot(10, 0, -4), ff=Foot(-10, 2, 22), view="three_quarter")),
        (0.44, K(torso=18, head=-2, x=12, y=11, near=Arm(150, 0.8), far=Arm(30, 0.9),
                 nf=Foot(-16, 0, 0), ff=Foot(14, 0, 0), view="front")),
        (0.5, K(torso=16, head=-2, x=10, y=10, near=Arm(130, 0.75), far=Arm(70, 0.8),
                nf=Foot(8, 0, -4), ff=Foot(-8, 2, 20), view="three_quarter")),
        (0.62, K(torso=16, head=-6, x=8, y=8, near=Arm(60, 0.7), far=Arm(100, 0.75), nf=Foot(14, 0, -6), ff=Foot(-10, 1, 18))),
        (0.8, K(torso=10, head=-4, x=4, y=5, near=Arm(36, 0.6), far=Arm(40, 0.6), nf=Foot(10, 0, -4), ff=Foot(-8, 0, 10))),
        (1.0, GUARD),
    ])

    # EULER'S POLYHEDRON (u-smash): squared up to the camera, he sinks into a
    # deep squat with both fists between his knees (the charge, frame 1),
    # then explodes up onto his toes and drives both fists straight up
    # together over his head; the solid bursts above them.
    add("smash_up", [
        K(y=-4, head=-8, near=Arm(-96, 0.97), far=Arm(-84, 0.97), nf=Foot(-5, 4, 26), ff=Foot(5, 4, 26), view="front"),
        K(y=-5, head=-9, near=Arm(-94, 0.99), far=Arm(-86, 0.99), nf=Foot(-5, 5, 30), ff=Foot(5, 5, 30), view="front"),
    ], [
        (0.0, replace(GUARD, y=4, torso=10)),
        (0.08, K(y=16, head=-6, near=Arm(78, 0.9), far=Arm(102, 0.9), nf=Foot(-9), ff=Foot(9), view="front")),
        (0.17, K(y=6, head=-10, near=Arm(-40, 0.7), far=Arm(-140, 0.7), nf=Foot(-7, 0, 6), ff=Foot(7, 0, 6), view="front")),
        (0.43, K(y=-3, head=-6, near=Arm(-100, 0.95), far=Arm(-80, 0.95), nf=Foot(-5, 3, 20), ff=Foot(5, 3, 20), view="front")),
        (0.55, K(y=2, head=-3, near=Arm(-130, 0.85), far=Arm(-50, 0.85), nf=Foot(-6), ff=Foot(6), view="front")),
        (0.7, K(y=4, head=-2, near=Arm(150, 0.8), far=Arm(30, 0.8), nf=Foot(-7), ff=Foot(7), view="front")),
        (0.82, K(torso=8, head=-3, y=4, near=Arm(50, 0.6), far=Arm(40, 0.6), nf=Foot(6), ff=Foot(-6, 0, 6))),
        (1.0, GUARD),
    ])

    # STANDING WAVE (d-smash): squared up to the camera, both fists raised
    # high (the charge, frame 1), then a sumo drop that hammers both fists
    # into the floor to either side of him; the floor carries the wave out.
    sumo = K(y=17, head=6, near=Arm(122, 0.99), far=Arm(58, 0.99), nf=Foot(-13), ff=Foot(13), view="front")
    add("smash_down", [sumo, replace(sumo, y=18, near=Arm(124, 0.99), far=Arm(56, 0.99))], [
        (0.0, replace(GUARD, y=4, torso=8)),
        (0.08, K(y=-2, head=-6, near=Arm(-118, 0.92), far=Arm(-62, 0.92), nf=Foot(-8, 3, 0), ff=Foot(8), view="front")),
        (0.3, replace(sumo, y=17, head=4)),
        (0.42, K(y=14, head=2, near=Arm(110, 0.9), far=Arm(70, 0.9), nf=Foot(-13), ff=Foot(13), view="front")),
        (0.6, K(y=8, head=0, near=Arm(100, 0.8), far=Arm(80, 0.8), nf=Foot(-10), ff=Foot(10), view="front")),
        (0.78, K(torso=12, head=-3, y=6, near=Arm(60, 0.6), far=Arm(50, 0.6), nf=Foot(7), ff=Foot(-6, 0, 6))),
        (1.0, GUARD),
    ])

    # FLYWHEEL (nair): one full turn of his whole body in the picture plane,
    # rolling forward, his arms and legs flung out as four spokes (an X) about
    # his middle. The early hit is the first quarter of the turn.
    def spoke(turn: float) -> Key:
        return K(tilt=turn, torso=0, head=-4, rel=True, pivot=26.0,
                 near=Arm(-58, 0.97), far=Arm(-122, 0.97), nf=Leg(58, 0.98, 10), ff=Leg(122, 0.98, 10))
    add("air_neutral", [spoke(a) for a in (20, 72, 124, 176, 228, 280, 330)], [
        (0.0, K(torso=10, head=-2, near=Arm(70, 0.5), far=Arm(100, 0.5), nf=Leg(40, 0.55, 8), ff=Leg(80, 0.6, 16))),
        (0.58, K(tilt=360, torso=6, head=-3, rel=True, pivot=26.0, near=Arm(-20, 0.8), far=Arm(-150, 0.8),
                 nf=Leg(70, 0.8, 10), ff=Leg(110, 0.82, 16))),
        (0.75, replace(TUCK, tilt=360, rel=False, torso=6)),
        (1.0, replace(TUCK, tilt=360)),
    ], plant=None)

    # TRIP HAMMER (fair): both fists locked together into one head and swung
    # over the top from behind his head, through the front, down past his
    # knees; the bottom of the arc is the meteor.
    add("air_forward", [
        K(tilt=6, torso=8, head=-6, near=Arm(-38, 0.98), far=Arm(-34, 0.98), nf=Leg(70, 0.74, 14), ff=Leg(110, 0.86, 22)),
        K(tilt=14, torso=20, head=-2, near=Arm(42, 0.98), far=Arm(46, 0.98), nf=Leg(60, 0.7, 10), ff=Leg(112, 0.9, 24)),
    ], [
        (0.0, K(torso=4, head=-3, near=Arm(40, 0.6), far=Arm(60, 0.6), nf=Leg(60, 0.66, 10), ff=Leg(96, 0.78, 20))),
        (0.08, K(tilt=-6, torso=-8, head=0, near=Arm(-110, 0.82), far=Arm(-104, 0.82), nf=Leg(76, 0.82, 16), ff=Leg(100, 0.86, 22))),
        (0.16, K(tilt=-10, torso=-14, head=2, near=Arm(-148, 0.86), far=Arm(-142, 0.86), nf=Leg(82, 0.86, 18), ff=Leg(104, 0.88, 24))),
        (0.36, K(tilt=16, torso=24, head=0, near=Arm(80, 0.96), far=Arm(84, 0.96), nf=Leg(56, 0.68, 10), ff=Leg(114, 0.9, 24))),
        (0.5, K(tilt=12, torso=20, head=-2, near=Arm(96, 0.9), far=Arm(100, 0.9), nf=Leg(58, 0.7, 10), ff=Leg(110, 0.88, 22))),
        (0.72, K(tilt=4, torso=8, head=-3, near=Arm(60, 0.7), far=Arm(70, 0.7), nf=Leg(60, 0.7, 10), ff=Leg(100, 0.84, 22))),
        (1.0, TUCK),
    ], plant=None)

    # BACK PISTON (bair): the mule kick. The far knee comes up under him,
    # then the heel is driven straight out behind at hip height, his chest
    # pitched down over the front knee as the counterweight.
    add("air_back", [
        K(tilt=24, torso=8, head=-14, near=Arm(40, 0.7), far=Arm(70, 0.7), nf=Leg(66, 0.6, 10), ff=Leg(176, 1.0, 40)),
        K(tilt=26, torso=8, head=-14, near=Arm(42, 0.7), far=Arm(72, 0.7), nf=Leg(66, 0.6, 10), ff=Leg(172, 1.0, 42)),
    ], [
        (0.0, K(torso=10, head=-4, near=Arm(40, 0.6), far=Arm(60, 0.6), nf=Leg(70, 0.7, 10), ff=Leg(60, 0.5, 10))),
        (0.12, K(tilt=8, torso=12, head=-8, near=Arm(30, 0.6), far=Arm(50, 0.6), nf=Leg(70, 0.66, 10), ff=Leg(40, 0.45, 6))),
        (0.45, K(tilt=18, torso=8, head=-10, near=Arm(36, 0.66), far=Arm(56, 0.66), nf=Leg(68, 0.66, 10), ff=Leg(160, 0.85, 34))),
        (0.65, K(tilt=8, torso=6, head=-6, near=Arm(40, 0.66), far=Arm(56, 0.66), nf=Leg(66, 0.7, 10), ff=Leg(110, 0.6, 20))),
        (1.0, TUCK),
    ], plant=None)

    # CONVERGENCE CLAP (uair): his arms swing up from front and back and
    # meet over his head in one clap; the strong hit is where they meet.
    add("air_up", [
        K(torso=-2, head=-10, near=Arm(-48, 0.97), far=Arm(-132, 0.97), nf=Leg(80, 0.82, 20), ff=Leg(104, 0.86, 24)),
        K(torso=-4, head=-12, near=Arm(-86, 0.99), far=Arm(-94, 0.99), nf=Leg(86, 0.86, 24), ff=Leg(100, 0.88, 26)),
    ], [
        (0.0, K(torso=6, head=-2, near=Arm(30, 0.95), far=Arm(150, 0.95), nf=Leg(64, 0.7, 12), ff=Leg(100, 0.8, 20))),
        (0.3, K(torso=-4, head=-12, near=Arm(-88, 0.98), far=Arm(-92, 0.98), nf=Leg(86, 0.86, 24), ff=Leg(100, 0.88, 26))),
        (0.5, K(torso=-2, head=-8, near=Arm(-70, 0.9), far=Arm(-110, 0.9), nf=Leg(80, 0.82, 20), ff=Leg(100, 0.86, 24))),
        (0.72, K(torso=2, head=-4, near=Arm(10, 0.7), far=Arm(160, 0.7), nf=Leg(70, 0.76, 16), ff=Leg(96, 0.82, 22))),
        (1.0, TUCK),
    ], plant=None)

    # BRACHISTOCHRONE (dair): both knees hauled up to his chest, arms up,
    # then both heels driven straight down together; held, then the knees
    # come back up.
    stomp = K(torso=4, head=6, near=Arm(-40, 0.9), far=Arm(-140, 0.9), nf=Leg(86, 1.0, 44), ff=Leg(94, 1.0, 44))
    add("air_down", [replace(stomp, y=-2), stomp, replace(stomp, near=Arm(-34, 0.88), far=Arm(-146, 0.88))], [
        (0.0, K(torso=6, head=-2, near=Arm(40, 0.6), far=Arm(60, 0.6), nf=Leg(60, 0.66, 10), ff=Leg(90, 0.74, 20))),
        (0.08, K(torso=14, head=-6, y=4, near=Arm(-10, 0.7), far=Arm(-170, 0.7), nf=Leg(10, 0.5, -10), ff=Leg(30, 0.5, -6))),
        (0.48, replace(stomp, near=Arm(-30, 0.86), far=Arm(-150, 0.86))),
        (0.62, K(torso=8, head=2, near=Arm(10, 0.7), far=Arm(170, 0.7), nf=Leg(70, 0.85, 20), ff=Leg(90, 0.88, 24))),
        (1.0, TUCK),
    ], plant=None)

    # CLINCH (grab): both arms shot out together at chest height and shut.
    add("grab", [
        K(torso=18, head=-8, x=6, y=5, near=Arm(6, 0.97), far=Arm(-4, 0.97), nf=Foot(14, 0, -8), ff=Foot(-10, 0, 20)),
    ], [
        (0.0, K(torso=8, head=-3, x=-1, y=4, near=Arm(60, 0.5), far=Arm(50, 0.5), nf=Foot(5), ff=Foot(-7, 0, 8))),
        (0.3, K(torso=16, head=-7, x=6, y=5, near=Arm(20, 0.78), far=Arm(14, 0.76), nf=Foot(14, 0, -8), ff=Foot(-10, 0, 20))),
        (0.6, K(torso=12, head=-5, x=3, y=4, near=Arm(36, 0.64), far=Arm(30, 0.62), nf=Foot(10, 0, -4), ff=Foot(-8, 0, 12))),
        (1.0, GUARD),
    ])
    # The running grab: a diving lunge off the run, low, both arms reaching,
    # the back leg flung up behind, and a stagger to recover his feet.
    add("grab_dash", [
        K(torso=34, head=-12, x=12, y=12, near=Arm(10, 0.98), far=Arm(0, 0.98), nf=Foot(18, 0, -12), ff=Foot(-16, 6, 50)),
    ], [
        (0.0, K(torso=22, head=-12, y=4, x=2, near=Arm(60, 0.7), far=Arm(150, 0.72), nf=Foot(14, 4, -6), ff=Foot(-12, 2, 30))),
        (0.12, K(torso=28, head=-12, y=8, x=6, near=Arm(40, 0.7), far=Arm(30, 0.7), nf=Foot(16, 0, -10), ff=Foot(-14, 4, 40))),
        (0.4, K(torso=32, head=-10, x=11, y=12, near=Arm(30, 0.8), far=Arm(24, 0.8), nf=Foot(18, 0, -12), ff=Foot(-16, 2, 44))),
        (0.62, K(torso=20, head=-8, x=8, y=8, near=Arm(50, 0.6), far=Arm(40, 0.6), nf=Foot(14, 0, -6), ff=Foot(-4, 3, 20))),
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

    # THROWS. The foe rides at the hold point (in front of his chest) until the
    # release event of each, so his hands stay on it until then; the release
    # frame is the heave that sends it.
    # Forward: drawn in to his chest, then both palms driven through it.
    add("throw_forward", [], [
        (0.0, HOLD),
        (0.25, K(torso=0, head=-4, x=-3, y=4, near=Arm(30, 0.6), far=Arm(36, 0.6), nf=Foot(5), ff=Foot(-10, 0, 18))),
        (0.4, K(torso=8, head=-6, x=-1, y=5, near=Arm(24, 0.66), far=Arm(28, 0.66), nf=Foot(8, 0, -4), ff=Foot(-12, 0, 24))),
        (0.55, K(torso=24, head=-9, x=9, y=5, near=Arm(-6, 0.99), far=Arm(2, 0.99), nf=Foot(18, 0, -10), ff=Foot(-14, 3, 36))),
        (0.75, K(torso=20, head=-7, x=8, y=4, near=Arm(6, 0.95), far=Arm(12, 0.95), nf=Foot(17, 0, -8), ff=Foot(-13, 2, 28))),
        (1.0, GUARD),
    ])
    # Back: the suplex. Heaved up off the floor against his chest, then he
    # arches back over his own heels and flings it over his head behind him.
    add("throw_back", [], [
        (0.0, HOLD),
        (0.15, K(torso=12, head=-4, y=12, near=Arm(30, 0.66), far=Arm(36, 0.66), nf=Foot(8, 0, -4), ff=Foot(-8, 0, 10))),
        (0.32, K(torso=-10, head=-10, y=2, near=Arm(-50, 0.8), far=Arm(-44, 0.8), nf=Foot(8, 0, -6), ff=Foot(-6))),
        (0.5, K(tilt=-10, torso=-24, head=-18, x=-3, y=6, near=Arm(-120, 0.94), far=Arm(-112, 0.94), nf=Foot(8, 0, -14), ff=Foot(-8))),
        (0.62, K(tilt=-14, torso=-28, head=-20, x=-4, y=10, near=Arm(-170, 0.96), far=Arm(-164, 0.96), nf=Foot(9, 0, -20), ff=Foot(-9))),
        (0.8, K(tilt=-6, torso=-12, head=-8, x=-3, y=8, near=Arm(150, 0.85), far=Arm(140, 0.85), nf=Foot(7, 0, -8), ff=Foot(-8))),
        (1.0, GUARD),
    ])
    # Up: scooped from a squat and pressed straight up over his head.
    add("throw_up", [], [
        (0.0, HOLD),
        (0.25, K(torso=18, head=-6, y=14, near=Arm(40, 0.74), far=Arm(46, 0.74), nf=Foot(7), ff=Foot(-7, 0, 10))),
        (0.42, K(torso=2, head=-10, y=4, near=Arm(-50, 0.86), far=Arm(-44, 0.86), nf=Foot(6), ff=Foot(-6, 0, 6))),
        (0.58, K(torso=-6, head=-10, y=-3, near=Arm(-88, 0.99), far=Arm(-84, 0.99), nf=Foot(6, 4, 28), ff=Foot(-6, 4, 30))),
        (0.8, K(torso=-3, head=-6, y=0, near=Arm(-80, 0.9), far=Arm(-76, 0.9), nf=Foot(6, 1, 10), ff=Foot(-6, 1, 12))),
        (1.0, GUARD),
    ])
    # Down: hoisted up to his chest, then driven into the floor before him
    # with his whole weight; he follows it down onto one knee.
    add("throw_down", [], [
        (0.0, HOLD),
        (0.25, K(torso=-6, head=-6, y=2, near=Arm(-40, 0.86), far=Arm(-34, 0.86), nf=Foot(6, 0, -6), ff=Foot(-6))),
        (0.45, K(torso=14, head=-4, y=8, x=3, near=Arm(20, 0.95), far=Arm(26, 0.95), nf=Foot(11, 0, -4), ff=Foot(-10, 0, 14))),
        (0.63, K(torso=40, head=4, y=22, x=5, near=Arm(72, 0.99), far=Arm(76, 0.99), nf=Foot(14, 0, -6), ff=Foot(-12, 0, 40))),
        (0.8, K(torso=36, head=2, y=20, x=5, near=Arm(76, 0.96), far=Arm(80, 0.96), nf=Foot(14, 0, -6), ff=Foot(-12, 0, 38))),
        (1.0, GUARD),
    ])

    # PRESSURE PUNCH: rooted -- the feet do not move. The near fist is drawn
    # back to the hip, cocked like a piston in its cylinder, and held there
    # while it charges (frame 1); then it fires straight out along one line,
    # no turn of the body (that is the f-smash), the far arm yanked back as
    # the counter-stroke.
    rooted_n, rooted_f = Foot(12, 0, -4), Foot(-12, 0, 12)
    loaded = K(torso=-10, head=3, x=-5, y=11, near=Arm(166, 0.56), far=Arm(-10, 0.76), nf=rooted_n, ff=rooted_f)
    fired = K(torso=19, head=-10, x=8, y=5, near=Arm(-3, 0.99), far=Arm(158, 0.82), nf=rooted_n, ff=rooted_f)
    punch_beats = [
        (0.0, K(torso=4, head=-2, y=4, near=Arm(60, 0.55), far=Arm(30, 0.55), nf=Foot(8, 0, -2), ff=Foot(-10, 0, 8))),
        (0.1, loaded),
        (0.2, replace(loaded, torso=-2, x=-3, near=Arm(140, 0.48))),
        (0.5, replace(fired, torso=22, x=9, near=Arm(9, 0.93), far=Arm(150, 0.8))),
        (0.62, K(torso=-3, head=1, x=1, y=9, near=Arm(38, 0.64), far=Arm(110, 0.7), nf=rooted_n, ff=rooted_f)),
        (0.8, K(torso=6, head=-3, x=2, y=5, near=Arm(50, 0.6), far=Arm(60, 0.56), nf=rooted_n, ff=rooted_f)),
        (1.0, GUARD),
    ]
    add("special", [fired, replace(fired, torso=20, x=9, near=Arm(-1, 0.99))], punch_beats)
    # In the air the same piston, legs carried.
    def carried(k: Key) -> Key:
        return replace(k, y=0, nf=Leg(60, 0.7, 10), ff=Leg(110, 0.84, 22))
    add("special_air", [carried(fired), carried(replace(fired, torso=20, x=9, near=Arm(-1, 0.99)))],
        [(phase, carried(k) if i else replace(TUCK, near=k.near, far=k.far)) for i, (phase, k) in enumerate(punch_beats[:-1])]
        + [(1.0, TUCK)], plant=None)

    # BOILER UPPERCUT: a crouch, then the far fist driven up from the floor
    # as the body turns through three-quarter and leaves the floor after it;
    # he rises behind the fist, legs trailing, then falls open.
    add("special_up", [
        K(torso=4, head=-8, y=2, near=Arm(60, 0.55), far=Arm(-60, 0.96), nf=Foot(8, 0, -2), ff=Foot(-6, 4, 30), view="three_quarter"),
        K(torso=-4, head=-10, y=-2, near=Arm(80, 0.6), far=Arm(-80, 0.99), nf=Leg(96, 0.96, 30), ff=Leg(104, 0.94, 40), view="three_quarter"),
        K(torso=-6, head=-8, y=-3, near=Arm(90, 0.62), far=Arm(-86, 0.99), nf=Leg(90, 0.96, 30), ff=Leg(100, 0.97, 40), view="three_quarter"),
        K(torso=-6, head=-8, y=-3, near=Arm(80, 0.62), far=Arm(-84, 0.99), nf=Leg(86, 0.92, 26), ff=Leg(102, 0.96, 38), view="three_quarter"),
    ], [
        (0.0, K(torso=28, head=-8, y=19, near=Arm(56, 0.55), far=Arm(128, 0.68), nf=Foot(9), ff=Foot(-9, 0, 12))),
        (0.55, K(torso=-9, head=-8, y=-3, near=Arm(-20, 0.9), far=Arm(-80, 0.95), nf=Leg(80, 0.86, 20), ff=Leg(108, 0.94, 34))),
        (0.75, K(torso=-3, head=-6, y=-2, near=Arm(-40, 0.86), far=Arm(-130, 0.84), nf=Leg(70, 0.8, 16), ff=Leg(100, 0.94, 30))),
        (1.0, K(torso=0, head=-4, y=-2, near=Arm(-30, 0.86), far=Arm(-150, 0.84), nf=Leg(70, 0.78, 16), ff=Leg(100, 0.94, 30))),
    ], plant=None)

    # HYDRAULIC CLAMP: both arms swung back, a lunge, both arms closed on the
    # foe like a press's jaws (the capture window); the squeeze (its pummel)
    # hunches him over his hands, he hoists it, and slams it into the floor
    # before him (its throw). Whiffed, the jaws shut on air: same motion.
    clamp = "max_hydraulic_clamp"
    lunge = event_phase(clamp, "Impulse")
    squeeze = event_phase(clamp, "Effect", "smash.capture_pummel")
    release = event_phase(clamp, "Effect", "smash.capture_throw")
    lunge_n, lunge_f = Foot(17, 0, -8), Foot(-14, 3, 34)
    add("special_side", [
        K(torso=22, head=-10, x=10, y=5, near=Arm(-20, 0.98), far=Arm(30, 0.98), nf=lunge_n, ff=lunge_f),
        K(torso=22, head=-10, x=10, y=5, near=Arm(0, 0.86), far=Arm(14, 0.86), nf=lunge_n, ff=lunge_f),
        K(torso=20, head=-8, x=10, y=5, near=Arm(10, 0.7), far=Arm(16, 0.7), nf=lunge_n, ff=lunge_f),
    ], [
        (0.0, K(torso=-6, head=1, x=-3, y=6, near=Arm(150, 0.7), far=Arm(160, 0.7), nf=Foot(6, 0, -4), ff=Foot(-10, 0, 12))),
        (lunge, K(torso=20, head=-10, x=6, y=6, near=Arm(-50, 0.9), far=Arm(60, 0.9), nf=Foot(15, 0, -8), ff=Foot(-14, 3, 34))),
        (squeeze, K(torso=28, head=10, x=9, y=8, near=Arm(14, 0.62), far=Arm(18, 0.6), nf=lunge_n, ff=Foot(-12, 0, 24))),
        ((squeeze + release) * 0.5, K(torso=-6, head=-8, x=6, y=2, near=Arm(-60, 0.9), far=Arm(-54, 0.9), nf=Foot(15, 0, -6), ff=Foot(-11, 0, 12))),
        (release, K(torso=38, head=2, x=10, y=18, near=Arm(70, 0.99), far=Arm(74, 0.99), nf=Foot(16, 0, -6), ff=Foot(-14, 0, 34))),
        (0.72, K(torso=34, head=1, x=10, y=16, near=Arm(72, 0.96), far=Arm(76, 0.96), nf=Foot(16, 0, -6), ff=Foot(-14, 0, 30))),
        (1.0, GUARD),
    ])

    # EULER STEP (air side special): he advances in three straight shoves of
    # the shoulder, his body near level and his legs trailing; each shove is
    # a snap forward and a recoil, like the steps of Euler's method.
    def shove(push: float) -> Key:
        return K(tilt=48 + 6 * push, torso=6, head=-16, x=4 * push, near=Arm(110, 0.4), far=Arm(150 + 10 * push, 0.9),
                 nf=Leg(150 - 6 * push, 0.9, 30), ff=Leg(170 - 4 * push, 0.95, 40))
    add("special_air_side", [shove(1), shove(0), shove(1), shove(0.2)], [
        (0.0, replace(TUCK, torso=8)),
        (0.1, K(tilt=20, torso=10, head=-10, near=Arm(100, 0.45), far=Arm(140, 0.8), nf=Leg(70, 0.6, 10), ff=Leg(110, 0.7, 20))),
        (0.2, shove(0)),
        (0.62, K(tilt=24, torso=6, head=-8, near=Arm(60, 0.6), far=Arm(120, 0.7), nf=Leg(100, 0.8, 20), ff=Leg(130, 0.86, 30))),
        (0.8, replace(TUCK, tilt=8)),
        (1.0, TUCK),
    ], plant=None)

    # EASE OFF (power down): braced and clenched, then the pressure let out --
    # head back, chest open, arms dropped -- and settled into his ease.
    add("special_down", [], [
        (0.0, K(torso=6, head=8, y=3, near=Arm(40, 0.45), far=Arm(30, 0.45), nf=Foot(4), ff=Foot(-5))),
        (0.2, K(torso=-10, head=-16, y=-1, near=Arm(128, 0.95), far=Arm(56, 0.95), nf=Foot(4), ff=Foot(-5, 1, 8))),
        (0.5, K(torso=4, head=5, y=2, near=Arm(100, 0.9), far=Arm(84, 0.9), nf=Foot(3), ff=Foot(-3))),
        (1.0, K(torso=2, head=2, near=Arm(92, 0.9), far=Arm(90, 0.92))),
    ], face="pleased")
    return rows


# Default oblique guard and close-range attacks. Preserve authored front
# poses and explicitly oblique turns. The profile rows are committed kicks,
# traveling lunges and horizontal aerials/throws; their reach reads in profile.
THREE_QUARTER_DEFAULTS = frozenset({
    'jab', 'jab_2', 'jab_3', 'attack_up', 'smash_forward', 'smash_up',
    'smash_down', 'air_neutral', 'air_up', 'air_down', 'special',
    'special_air', 'special_up', 'special_down', 'grab', 'pummel',
    'throw_up', 'throw_down',
})


def brawler_clips(doc: dict, frames: Dict[str, int], ms: Dict[str, int], view: str = "side") -> Tuple[Dict[str, dict], Dict[str, str], Dict[str, str]]:
    """``(clips, faces, plants)`` of the brawler rows on one document.

    ``frames``/``ms`` are the published rows' frame counts and timings (the
    sprite target's), so a clip has one pose per published frame. ``view``
    is the document's view: a side document gets every row, and a row that
    turns him carries ``views``; another view's document gets only the rows
    that turn to it."""
    solver = PoseSolver(doc)
    clips, faces, plants = {}, {}, {}
    for name, row in _rows(frames).items():
        if len(row.poses) != frames[name]:
            raise ValueError(f"{name}: {len(row.poses)} poses for {frames[name]} frames")
        views = [('three_quarter' if k.view == 'side' and name in THREE_QUARTER_DEFAULTS else k.view)
                 for k in row.poses]
        if view != "side" and view not in views:
            continue
        row.ms = ms[name]
        clips[name] = solver.clip(row)
        if set(views) != {"side"}:
            clips[name]["views"] = views
        faces[name] = row.face
        if row.plant:
            plants[name] = row.plant
    return clips, faces, plants


__all__ = ["GUARD", "HOLD", "TUCK", "brawler_clips", "live_frames", "moves", "phased", "windows"]
