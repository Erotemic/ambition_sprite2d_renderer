"""The bossofthegame's rows on his stage: the show, the flub and the end.

He is the Director on the Director's rig (`targets/characters/bossofthegame_boss.py`),
with a keyboard on a strap at his waist and a microphone in his far hand. These
rows are his performance in the game's final fight
(``docs/planning/game/final-boss.md``): he plays the solo, slides on his knees,
types in a rage, and brings the amp down; he loses his place, falls, sits, and
gets up again. The rows are keyed in world terms on the shared pose core
(`pose_core.py`) and planted on the floor by the renderer.

His song has 150 beats a minute, so a row that loops is one beat (0.4 s) or two.

Run ``python -m ambition_sprite2d_renderer.devtools.boss_stage_keys``.
"""

from __future__ import annotations

import math
from types import SimpleNamespace
from typing import Callable, Dict, List, NamedTuple

from .pose_core import Body, Key

GENERATOR = "devtools/boss_stage_keys.py"
TAU = 2.0 * math.pi


class Row(NamedTuple):
    keys: Callable[[Body], List[Key]]
    frames: int
    ms: int
    loop: bool


def _beat(frames: int, pose: Callable[[float], dict]) -> List[Key]:
    """A loop's keys: `pose` of each frame's turn, 0 to tau."""
    keys = [Key(at=i / frames, ease="linear", **pose(TAU * i / frames)) for i in range(frames)]
    return keys + [Key(at=1.0, ease="linear", **pose(TAU))]


def shred(b: Body) -> List[Key]:
    """The solo: a wide stance, the trunk thrown back, one hand running on the
    keys and the microphone at his mouth, the head brought down on the beat."""
    del b

    def pose(turn: float) -> dict:
        # Down fast on the beat, and back up through the rest of it.
        bang = max(0.0, math.cos(turn)) ** 2
        run = math.sin(2.0 * turn)
        return dict(
            torso=-15.0 + 13.0 * bang, head=-20.0 + 40.0 * bang, lunge=-3.0, drop=9.0 + 4.0 * bang,
            near=(68.0 + 5.0 * run, 4.0 + 9.0 * run, 14.0 - 10.0 * run),
            far=(38.0 + 12.0 * bang, -78.0 + 22.0 * bang, -128.0 + 24.0 * bang),
            feet={"near": (13.0, 0.0, -4.0), "far": (-14.0, 0.0, 6.0)},
        )

    return _beat(8, pose)


def slide_tell(b: Body) -> List[Key]:
    """Before the knee slide: he rocks back on his rear foot with his fist
    drawn behind him, and holds it."""
    return [
        b.rest_key(0.0),
        Key(at=0.45, torso=-20.0, head=-6.0, lunge=-11.0, drop=12.0, near=(150.0, 120.0, 110.0), far=(40.0, 0.0, -10.0),
            feet={"near": (16.0, 3.0, -20.0), "far": (-12.0, 0.0, 0.0)}, ease="gather"),
        Key(at=1.0, torso=-24.0, head=-4.0, lunge=-13.0, drop=15.0, near=(165.0, 135.0, 125.0), far=(34.0, -6.0, -14.0),
            feet={"near": (18.0, 5.0, -26.0), "far": (-13.0, 0.0, 0.0)}),
    ]


def knee_slide(b: Body) -> List[Key]:
    """On his knees, leaning far back from them, the free fist in the air and the
    other hand still on the keys."""
    del b

    def pose(turn: float) -> dict:
        shake = math.sin(turn)
        return dict(
            torso=-38.0 + 2.0 * shake, head=-34.0 - 4.0 * shake, lunge=0.0, drop=21.0,
            near=(-32.0 + 5.0 * shake, -58.0 + 8.0 * shake, -62.0), far=(24.0, -14.0 + 8.0 * shake, -10.0),
            feet={"near": (-26.0, 9.0, 84.0), "far": (-34.0, 9.0, 84.0)},
        )

    return _beat(4, pose)


def type_rage(b: Body) -> List[Key]:
    """He types it himself: bent over the keys, one fist after the other."""
    del b

    def pose(turn: float) -> dict:
        hit = math.sin(turn)
        up, down = max(0.0, hit), max(0.0, -hit)
        return dict(
            torso=27.0 + 3.0 * math.cos(2.0 * turn), head=37.0 + 4.0 * math.cos(2.0 * turn), lunge=-4.0, drop=8.0,
            near=(58.0 - 14.0 * up, 26.0 - 50.0 * up, 34.0 - 50.0 * up),
            far=(68.0 - 14.0 * down, 24.0 - 50.0 * down, 10.0 - 50.0 * down),
            feet={"near": (10.0, 0.0, 0.0), "far": (-10.0, 0.0, 4.0)},
        )

    return _beat(8, pose)


def amp_smash(b: Body) -> List[Key]:
    """The blast: both fists go up over his head, stay there, and come down as
    he drops into a crouch."""
    return [
        b.rest_key(0.0),
        Key(at=0.28, torso=-18.0, head=-22.0, drop=1.0, near=(-98.0, -108.0, -112.0), far=(-82.0, -94.0, -98.0),
            feet={"near": (8.0, 0.0, 0.0), "far": (-8.0, 3.0, 18.0)}, ease="gather"),
        Key(at=0.68, torso=-22.0, head=-26.0, drop=2.0, near=(-104.0, -118.0, -122.0), far=(-88.0, -104.0, -108.0),
            feet={"near": (8.0, 2.0, -6.0), "far": (-8.0, 4.0, 22.0)}),
        Key(at=0.80, torso=38.0, head=30.0, lunge=6.0, drop=24.0, near=(62.0, 58.0, 62.0), far=(72.0, 68.0, 72.0),
            feet={"near": (16.0, 0.0, 0.0), "far": (-14.0, 2.0, 30.0)}, ease="out"),
        Key(at=1.0, torso=33.0, head=16.0, lunge=5.0, drop=21.0, near=(66.0, 64.0, 66.0), far=(76.0, 74.0, 76.0),
            feet={"near": (16.0, 0.0, 0.0), "far": (-14.0, 2.0, 26.0)}),
    ]


#: Sitting on the floor: how far the hips come down, and where the feet are.
SIT_DROP = 38.0
SIT_FEET = {"near": (35.0, 1.0, -38.0), "far": (27.0, 2.0, -26.0)}


def _slumped(at: float, breath: float = 0.0, ease: str = "smooth") -> Key:
    return Key(at=at, torso=21.0 - 3.0 * breath, head=43.0 - 5.0 * breath, lunge=-12.0, drop=SIT_DROP,
               near=(76.0, 54.0, 66.0), far=(62.0, 12.0, -4.0), feet=SIT_FEET, ease=ease)


def stagger_fall(b: Body) -> List[Key]:
    """He loses it: the blow drives him back on one heel, the arms go round for
    a balance that is not there, he sits down hard, bounces, and slumps."""
    return [
        b.rest_key(0.0),
        Key(at=0.14, torso=-24.0, head=-36.0, lunge=-6.0, drop=3.0, near=(-24.0, -46.0, -52.0), far=(-8.0, -30.0, -40.0),
            feet={"near": (6.0, 5.0, -24.0), "far": (-8.0, 0.0, 0.0)}, ease="out"),
        Key(at=0.32, torso=-30.0, head=-14.0, lunge=-13.0, drop=8.0, near=(-112.0, -128.0, -134.0), far=(24.0, 2.0, -6.0),
            feet={"near": (14.0, 15.0, -40.0), "far": (-16.0, 0.0, 4.0)}),
        Key(at=0.46, torso=-26.0, head=2.0, lunge=-14.0, drop=19.0, near=(10.0, -8.0, -14.0), far=(-104.0, -122.0, -128.0),
            feet={"near": (26.0, 11.0, -44.0), "far": (-4.0, 0.0, 0.0)}, ease="in"),
        Key(at=0.60, torso=-20.0, head=18.0, lunge=-13.0, drop=SIT_DROP + 1.0, near=(128.0, 118.0, 108.0), far=(-20.0, -44.0, -50.0),
            feet={"near": (36.0, 14.0, -58.0), "far": (30.0, 10.0, -48.0)}, ease="out"),
        Key(at=0.72, torso=-8.0, head=2.0, lunge=-12.0, drop=SIT_DROP - 4.0, near=(118.0, 104.0, 96.0), far=(30.0, -14.0, -24.0),
            feet={"near": (35.0, 4.0, -44.0), "far": (28.0, 4.0, -34.0)}),
        _slumped(1.0),
    ]


def sit_slump(b: Body) -> List[Key]:
    """Sat on the floor with his head down, breathing hard."""
    del b
    return [_slumped(i / 8, 0.5 - 0.5 * math.cos(TAU * i / 8), "linear") for i in range(9)]


def sit_talk(b: Body) -> List[Key]:
    """Still on the floor, his head up, one hand turned out as he speaks."""
    del b

    def pose(turn: float) -> dict:
        nod = math.sin(turn)
        return dict(
            torso=4.0 + 2.0 * nod, head=1.0 + 6.0 * nod, lunge=-12.0, drop=SIT_DROP,
            near=(52.0 - 6.0 * nod, -2.0 - 14.0 * nod, -22.0 - 16.0 * nod), far=(66.0, 14.0, -4.0), feet=SIT_FEET,
        )

    return _beat(8, pose)


def sit_rise(b: Body) -> List[Key]:
    """Up from the floor, and it costs him: he lifts his head, puts a hand down
    behind him, tucks a foot, rolls his weight over it onto one knee, rests
    there with a hand on the raised thigh, pushes off it, and straightens his
    back last."""
    return [
        _slumped(0.0),
        # He looks at where he has to get to.
        Key(at=0.10, torso=8.0, head=-4.0, lunge=-12.0, drop=SIT_DROP, near=(84.0, 60.0, 68.0), far=(66.0, 20.0, 4.0),
            feet=SIT_FEET, ease="gather"),
        # The hand goes down behind him and takes his weight; a foot comes in.
        Key(at=0.24, torso=-20.0, head=2.0, lunge=-12.0, drop=SIT_DROP - 2.0, near=(128.0, 104.0, 60.0), far=(18.0, -8.0, -16.0),
            feet={"near": (6.0, 0.0, 0.0), "far": (22.0, 0.0, -14.0)}),
        # The arm drives him forward over that foot, the other leg folds under.
        Key(at=0.38, torso=22.0, head=6.0, lunge=-2.0, drop=27.0, near=(110.0, 96.0, 84.0), far=(20.0, 10.0, 6.0),
            feet={"near": (15.0, 0.0, 0.0), "far": (-20.0, 7.0, 74.0)}, ease="in"),
        # On one knee, his hand on the raised thigh: one breath.
        Key(at=0.48, torso=17.0, head=22.0, lunge=0.0, drop=22.0, near=(66.0, 26.0, 60.0), far=(74.0, 52.0, 40.0),
            feet={"near": (16.0, 0.0, 0.0), "far": (-24.0, 7.0, 78.0)}, ease="out"),
        Key(at=0.62, torso=21.0, head=26.0, lunge=0.0, drop=23.0, near=(68.0, 30.0, 64.0), far=(78.0, 56.0, 44.0),
            feet={"near": (16.0, 0.0, 0.0), "far": (-24.0, 7.0, 78.0)}),
        # He pushes off the thigh, back still bent.
        Key(at=0.76, torso=36.0, head=14.0, lunge=6.0, drop=11.0, near=(82.0, 62.0, 78.0), far=(98.0, 70.0, 56.0),
            feet={"near": (13.0, 0.0, 0.0), "far": (-15.0, 3.0, 36.0)}, ease="in"),
        # Up, and a little too far: his back straightens last.
        Key(at=0.88, torso=-7.0, head=-10.0, lunge=1.0, drop=1.0, near=(104.0, 84.0, 82.0), far=(100.0, 70.0, 56.0),
            feet={"near": (6.0, 0.0, 0.0), "far": (-7.0, 0.0, 4.0)}, ease="out"),
        b.rest_key(1.0, ease="smooth"),
    ]


def stroll(b: Body) -> List[Key]:
    """He walks off: his own easy walk, with his arms down and the microphone
    hanging from his hand. The library's walk swings a sword arm across the
    keyboard, and with no sword his hands were up in front of him."""
    del b

    def foot(turn: float) -> tuple:
        # Half a turn on the floor, front to back, and half in the air.
        swing = max(0.0, -math.sin(turn))
        heel = 16.0 * max(0.0, -math.cos(turn)) + 14.0 * swing - 9.0 * max(0.0, math.cos(turn))
        return (11.0 * math.cos(turn), 5.0 * swing, heel)

    def pose(turn: float) -> dict:
        step = math.cos(turn)
        return dict(
            torso=3.0, head=1.0 - 1.5 * math.cos(2.0 * turn), drop=1.0 + 1.1 * math.cos(2.0 * turn),
            near=(95.0 + 15.0 * step, 82.0 + 17.0 * step, 80.0 + 17.0 * step),
            far=(95.0 - 12.0 * step, 80.0 - 14.0 * step, 74.0 - 14.0 * step),
            feet={"near": foot(turn), "far": foot(turn + math.pi)},
        )

    return _beat(10, pose)


def leap_ready(b: Body) -> List[Key]:
    """Before the leap: he sinks over his feet with both arms swung back."""
    return [
        b.rest_key(0.0),
        Key(at=0.7, torso=34.0, head=-10.0, lunge=2.0, drop=17.0, near=(150.0, 134.0, 128.0), far=(142.0, 124.0, 118.0),
            feet={"near": (8.0, 0.0, 0.0), "far": (-9.0, 0.0, 6.0)}, ease="gather"),
        Key(at=1.0, torso=38.0, head=-14.0, lunge=5.0, drop=19.0, near=(158.0, 142.0, 136.0), far=(150.0, 132.0, 126.0),
            feet={"near": (8.0, 0.0, 0.0), "far": (-9.0, 3.0, 22.0)}),
    ]


def leap(b: Body) -> List[Key]:
    """The leap of a man who has a crowd: he throws himself long, the microphone
    straight up, and opens into a split with his back arched."""
    del b
    return [
        # Off the back foot, stretched from it to the raised hand.
        Key(at=0.0, air=True, torso=16.0, head=-14.0, drop=-2.0, near=(40.0, 10.0, 0.0), far=(-46.0, -64.0, -70.0),
            feet={"near": (12.0, 13.0, 0.0), "far": (-17.0, 0.0, 48.0)}),
        # The split: the lead leg out in front, the other bent up behind.
        Key(at=0.4, air=True, torso=-12.0, head=-20.0, drop=-3.0, near=(148.0, 170.0, 176.0), far=(-74.0, -86.0, -92.0),
            feet={"near": (35.0, 27.0, -20.0), "far": (-33.0, 24.0, 84.0)}, ease="out"),
        Key(at=1.0, air=True, torso=-15.0, head=-16.0, drop=-2.0, near=(140.0, 162.0, 168.0), far=(-80.0, -92.0, -98.0),
            feet={"near": (36.0, 24.0, -24.0), "far": (-34.0, 27.0, 90.0)}),
    ]


def leap_fall(b: Body) -> List[Key]:
    """Coming down: the arms go wide to steady him and the legs reach for the
    floor. It loops, a flutter of the arms."""
    del b

    def pose(turn: float) -> dict:
        beat = math.sin(turn)
        return dict(
            air=True, torso=10.0, head=12.0, drop=0.0,
            near=(-168.0 + 9.0 * beat, -152.0 + 13.0 * beat, -146.0), far=(-16.0 - 9.0 * beat, -34.0 - 13.0 * beat, -40.0),
            feet={"near": (15.0, 9.0 + beat, -10.0), "far": (-8.0, 5.0 - beat, 16.0)},
        )

    return _beat(4, pose)


def leap_land(b: Body) -> List[Key]:
    """He lands deep, one hand down, and comes up out of it."""
    return [
        Key(at=0.0, torso=20.0, head=6.0, lunge=2.0, drop=10.0, near=(-176.0, -160.0, -154.0), far=(-10.0, -20.0, -24.0),
            feet={"near": (14.0, 0.0, 0.0), "far": (-12.0, 0.0, 8.0)}),
        Key(at=0.22, torso=48.0, head=2.0, lunge=5.0, drop=25.0, near=(74.0, 80.0, 70.0), far=(150.0, 168.0, 174.0),
            feet={"near": (17.0, 0.0, 0.0), "far": (-15.0, 2.0, 30.0)}, ease="out"),
        Key(at=0.46, torso=43.0, head=-6.0, lunge=4.0, drop=22.0, near=(78.0, 82.0, 74.0), far=(142.0, 158.0, 164.0),
            feet={"near": (17.0, 0.0, 0.0), "far": (-15.0, 2.0, 26.0)}),
        Key(at=0.80, torso=8.0, head=-4.0, lunge=1.0, drop=5.0, near=(96.0, 74.0, 70.0), far=(100.0, 74.0, 60.0),
            feet={"near": (9.0, 0.0, 0.0), "far": (-8.0, 0.0, 4.0)}, ease="in"),
        b.rest_key(1.0, ease="smooth"),
    ]


ROWS: Dict[str, Row] = {
    "stage_shred": Row(shred, 8, 50, True),
    "stage_slide_tell": Row(slide_tell, 6, 70, False),
    "stage_knee_slide": Row(knee_slide, 4, 50, True),
    "stage_type_rage": Row(type_rage, 8, 50, True),
    "stage_amp_smash": Row(amp_smash, 12, 66, False),
    "stage_stagger_fall": Row(stagger_fall, 14, 62, False),
    "stage_sit_slump": Row(sit_slump, 8, 150, True),
    "stage_sit_talk": Row(sit_talk, 8, 130, True),
    "stage_sit_rise": Row(sit_rise, 22, 80, False),
    "stage_stroll": Row(stroll, 10, 72, True),
    "stage_leap_ready": Row(leap_ready, 5, 60, False),
    "stage_leap": Row(leap, 6, 60, False),
    "stage_leap_fall": Row(leap_fall, 4, 80, True),
    "stage_leap_land": Row(leap_land, 8, 60, False),
}


def apply() -> List[str]:
    from ..targets.characters.bossofthegame_boss import _FIGHTER

    body = Body(SimpleNamespace(_prepared=_FIGHTER.prepared, _doc=_FIGHTER.doc))
    for name, row in ROWS.items():
        body.write_clip(name, row.keys(body), row.frames, row.ms, loop=row.loop, generator=GENERATOR, template="stumble")
    return list(ROWS)


if __name__ == "__main__":
    print(", ".join(apply()))
