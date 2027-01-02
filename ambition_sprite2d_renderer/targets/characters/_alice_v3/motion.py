"""What Alice does in each row: a pose, a view, a face and effect strengths at a time from 0 to 1.

A row is one of:
    a staff move       ``moves.MOVES``: key poses
    a kept clip        ``motion.json``: the joint angles of v2 on her own bones (``scripts/extract_alice_v3_motion.py``)
    a row made here    ``MADE``: the peaceful idles and the ladder
"""
from __future__ import annotations

import json
import math
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from . import face as F
from .body import Alice, Pose
from .moves import MOVES
from ....authoring.rig import smoothstep
from ....authoring.surface_gait import sample_step
from .._alice_v2_motion import POLE_AWAY

#: Her units in one base pixel of the frame. Both Alices have the same hip height.
SCALE = 230 / 46.9
FRAME_CX = 160.0
DATA = Path(__file__).resolve().parents[3] / "data" / "characters" / "alice_v3" / "motion.json"
VIEW = {"side": "side", "front_3q": "quarter", "front": "front", "back_3q": "back", "back": "back"}
FAR_SWING = 0.68                    # how much of the arm swing of the v2 walk she keeps
ONE_HAND_LEVEL = {"run", "dash", "run_stop", "skid"}

FACES = {"neutral": "calm", "happy": "amused", "determined": "determined", "angry": "angry", "surprised": "surprised",
         "pained": "pained", "afraid": "worried", "smug": "amused"}
ASLEEP = {"sleep"}
DAZED = {"prone", "prone_face_up", "prone_face_down", "shield_break_collapse", "dizzy"}


@lru_cache(maxsize=1)
def data():
    return json.loads(DATA.read_text(encoding="utf8"))


def blend(a: Pose, b: Pose, k: float) -> Pose:
    """The pose ``k`` of the way from ``a`` to ``b``. What only one of them gives changes in the middle."""
    def mix(x, y):
        if x is None or y is None:
            return x if k < 0.5 else y
        if isinstance(x, tuple):
            return tuple(mix(i, j) for i, j in zip(x, y))
        if isinstance(x, (str, bool)):
            return x if k < 0.5 else y
        return x + (y - x) * k
    return Pose(**{n: mix(getattr(a, n), getattr(b, n)) for n in Pose.__dataclass_fields__})


def between(keys, t):
    """The pose and the view at ``t``. She turns in the middle of the way between two key poses."""
    split = lambda x: x if isinstance(x, tuple) else (x, "quarter")
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b + 1e-9:
            (p, v), (q, w) = split(x), split(y)
            k = (t - a) / (b - a)
            k = k * k * (3 - 2 * k)
            view = v if k < 0.5 else w
            pose = blend(p, q, k)
            return (replace(pose, rolls=(None if view == "side" else 165, 20)) if pose.pole else pose), view
    return split(keys[-1][1])


# ---- rows made here ----------------------------------------------------------------------------------------------------

#: The only moves that show a letter: she sends it. In any other row it would be a part of her that she cannot put down.
SENDS = ("throw",)
PLANTED = ("talk", "interact")
STAND = Pose(arms=((108, 122), (74, 84)), pole=(-86, 236), hands=("grasp", "relaxed"), rolls=(150, 300), letter=False,
             legs=((93, 92, 0), (86, 90, 0)))


def _breathe(t):
    s = math.sin(2 * math.pi * t)
    return replace(STAND, arms=((108, 122), (STAND.arms[1][0] - 1.5 * s, STAND.arms[1][1] - 2 * s)), head=1.2 * s, lean=0.5 * s)


def _facing(t):
    s = math.sin(2 * math.pi * t)
    return Pose(arms=((104, 100), (76, 82)), pole=(-90, 236), hands=("grasp", "relaxed"), head=1.0 * s)


def _side(t):
    s = math.sin(2 * math.pi * t)
    return Pose(arms=((100, 40 - 2 * s), (96, 84)), pole=(-88, 236), hands=("grasp", "loose"), rolls=(None, 8), head=1.2 * s)


def _ladder(t):
    a = 2 * math.pi * t
    up = lambda s: (-62 - 16 * s, -84)
    foot = lambda s: (74 + 16 * s, 100 - 10 * s, 0)
    s = math.sin(a)
    mirrored = lambda g: tuple(180 - x for x in g)
    return Pose(arms=(up(s), mirrored(up(-s))), legs=(foot(-s), tuple([180 - x for x in foot(s)[:2]] + [0])), hands=("grasp", "grasp"),
                grounded=False, root=(0, 0))


MADE = {"idle": (_breathe, "quarter", "amused", 8, 120, True), "idle_front": (_facing, "front", "amused", 8, 120, True),
        "idle_side": (_side, "side", "calm", 8, 120, True), "climb": (_ladder, "back", "calm", 8, 90, True)}


# ---- the clips she keeps ------------------------------------------------------------------------------------------------

def _angle(a, b, k):
    return a + ((b - a + 180) % 360 - 180) * k


def joints(row, t):
    clip = data()["clips"][row]
    n = len(clip["joints"]) - 1
    x = max(0.0, min(1.0, t)) * n
    i = min(int(x), n - 1)
    a, b, k = clip["joints"][i], clip["joints"][i + 1], x - i
    return {name: (a[j] + (b[j] - a[j]) * k if j < 2 else _angle(a[j], b[j], k)) for j, name in enumerate(data()["joints"])}


def channel(row, key, t, default=0.0):
    values = data()["clips"].get(row, {}).get("fx", {}).get(key)
    if not values:
        return default
    x = max(0.0, min(1.0, t)) * (len(values) - 1)
    i = min(int(x), len(values) - 2)
    return values[i] + (values[i + 1] - values[i]) * (x - i)


def lying(lean):
    return abs((lean + 180) % 360 - 180) > 45


def safe_pole(q: Pose) -> Pose:
    """When she is hit, thrown or on the floor: the pole lies along her, and the hand that holds it stays below her chin."""
    lean = (q.lean + 180) % 360 - 180
    if lying(lean):
        return replace(q, arms=((lean + 112, lean + 70), q.arms[1]), pole=(lean - 78, 200))
    up, low = q.arms[0]
    if (low - lean + 180) % 360 - 180 < -8 or (up - lean + 180) % 360 - 180 < 35:
        return replace(q, arms=((lean + 118, lean + 34), q.arms[1]), pole=(lean - 38, 200))
    return q


def in_air(row):
    return any(k in row for k in ("jump", "fall", "air", "launch", "tumble", "hover", "float", "ledge", "wall", "swim", "meteor", "blink", "tech")) \
        and row != "jump_squat"


#: Her walk, in her units: the ground of one cycle, the part of it with the foot down, the lift of the foot, and how
#: far the heel turns up (degrees) before the toe leaves the ground.
WALK = (376.0, 0.55, 30.0, 26.0)


def _step(phase, hip):
    """An ankle of the walk as ``Pose.stance`` takes it, below a hip this far from the middle."""
    ground, down, lift, heel = WALK
    phase %= 1.0
    x, up, _ = sample_step(phase, hip, ground * down / 2, lift, stance=down)
    rises = smoothstep(max(0.0, (phase - 0.62 * down) / (0.38 * down)))
    return x, heel * (rises if phase < down else 1 - 1.5 * smoothstep((phase - down) / (1 - down)) + 0.5 * (phase - down) / (1 - down)), up


def kept(row, t) -> Pose:
    j = joints(row, t)
    rest = data()["clips"]["idle"]["joints"][0][1]
    dy = (j["hip_y"] - rest) * SCALE
    pole = channel(row, "prop.staff", t, 1.0) > 0.5
    grounded = not in_air(row) and dy < 60 and not lying(j["torso"])
    q = Pose(lean=j["torso"], head=j["head"], root=((j["hip_x"] - FRAME_CX) * SCALE, 0 if grounded else dy), grounded=grounded,
             arms=((j["nau"], j["nal"]), (j["fau"], j["fal"])),
             legs=((j["nlu"], j["nll"], j["nlf"] - 35.4), (j["flu"], j["fll"], j["flf"] - 35.4)),
             hands=("grasp" if pole else "loose", "loose"), pole=(j["grip"], 150) if pole else None,
             letter=row in SENDS and channel(row, "prop.letter", t) > 0.5, tails=18 if row in ("run", "dash") else 0,
             hand_angles=(None, j["fal"] + (90 - j["fal"]) * 0.08), rolls=(None, 8))
    if row == "walk":
        calm = lambda x: 90 + (x - 90) * FAR_SWING
        return replace(q, arms=(q.arms[0], (calm(j["fau"]), calm(j["fal"]))), hand_angles=(None, calm(j["fal"]) + 4),
                       legs=(None, None), stance=(_step(t, -14.0), _step(t + 0.5, 8.0)), root=(0, 0))
    if not pole:
        return q
    if row in PLANTED:                              # her staff stands beside her while her other hand speaks: not across her face
        return replace(q, arms=(STAND.arms[0], q.arms[1]), pole=STAND.pole, rolls=(STAND.rolls[0], q.rolls[1]))
    if row in ONE_HAND_LEVEL:
        return replace(q, pole=(-7 + q.lean * 0.2, 215))
    return safe_pole(q)


# ---- the interface --------------------------------------------------------------------------------------------------------

def clip_of(row):
    """(frames, duration_ms, loop) of a row."""
    if row in MADE:
        return MADE[row][3:]
    c = data()["clips"][row]
    return c["frames"], c["duration_ms"], c["loop"]


def _sit(t):
    # The feet stay under the knees as the hips move back.
    if t <= 0:
        return _breathe(0)
    i = min(7, round(t * 7))
    down = (0, 0, 0, .18, .46, .75, .96, 1)[i]
    lean = (0, 2, 5, 11, 16, 14, 8, 4)[i]
    near = [(108, 122), (114, 129), (114, 116), (112, 101),
            (106, 84), (96, 64), (86, 49), (80, 40)][i]
    return Pose(root=(-68 * down, 69 * down), lean=lean, head=lean * .4,
                feet=((-6 + 77 * down, 0), (6 + 62 * down, 0)),
                arms=(near, (74 + 23 * down, 84 - 34 * down)),
                hands=("grasp" if i < 2 else "relaxed", "loose"),
                rolls=(150 - 55 * down, 300 - 35 * down),
                pole=(-86 + 4 * i, 236) if i < 2 else None, stowed=i >= 2, seated=True)


def _chair(t, talk=False, look=False):
    breath = math.sin(math.tau * t)
    glance = max(0, math.cos(math.tau * (t - .54)) * 1.8 - .8) if not talk and not look else 0
    open_hand = 25 * math.sin(math.tau * t) ** 2 if talk else 0
    return replace(_sit(1), look_back=look, head=(-12 if look else 1.6) + breath + 10 * glance,
                   lean=(0 if look else 4) + .6 * breath, shrug=1.5 * breath,
                   arms=((80, 40 + breath), (97, 50 - open_hand)),
                   hands=("loose" if glance > .6 else "relaxed", "relaxed" if open_hand else "loose"),
                   rolls=(95 + 15 * glance, 265 - open_hand))


CHAIRS = {
    "chair_sit_down": (_sit, "quarter", "amused", 8, 75, False),
    "chair_sit_idle": (_chair, "quarter", "amused", 12, 150, True),
    "chair_talk": (lambda t: _chair(t, talk=True), "quarter", "amused", 8, 110, True),
    "chair_look_back": (lambda t: _chair(t, look=True), "quarter", "calm", 6, 150, True),
    "chair_stand_up": (lambda t: _sit(1 - t), "quarter", "amused", 8, 75, False),
}
MADE.update(CHAIRS)


def pose_at(row, t):
    pose, view = _pose(row, t)
    if row in POLE_AWAY:
        pose = replace(pose, pole=None, far_grip=None, stowed=row != "sleep", sleeping=row == "sleep")
    return pose, view


def _pose(row, t):
    """The pose and the view of ``row`` at ``t``."""
    if row in MADE:
        return MADE[row][0](t), MADE[row][1]
    if row in MOVES:
        return between(MOVES[row][0], t)
    return kept(row, t), VIEW[data()["clips"][row]["view"]]


def look_at(row, t) -> Alice:
    """Alice with the face of ``row`` at ``t``."""
    if row == "chair_talk":
        row = "talk"
    mouth = "rest"
    if row in MADE:
        name = MADE[row][2]
    elif row in MOVES:
        name = MOVES[row][1]
    else:
        faces = data()["clips"][row]["faces"]
        eyes, mouth = faces[min(len(faces) - 1, round(t * (len(faces) - 1)))]
        name = "asleep" if row in ASLEEP else "pained" if row in DAZED or row == "death" else FACES[eyes]
    face = replace(F.Face(), **F.EXPRESSIONS[name])
    if mouth in ("a", "o", "e"):
        face = replace(face, mouth_open=max(face.mouth_open, {"a": 5.0, "o": 4.0, "e": 2.5}[mouth]))
    if row == "chair_look_back":
        face = replace(face, look=-1)
    elif row == "chair_sit_idle":
        face = replace(face, look_y=max(0, math.cos(math.tau * (t - .54)) * 1.8 - .8))
    return replace(Alice(), face=face)
