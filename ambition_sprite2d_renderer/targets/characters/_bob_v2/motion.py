"""What Bob does in each row: a pose, a view, a face and effect strengths at a time from 0 to 1.

A row is one of:
    a wrench move     ``moves.MOVES``: key poses
    a kept clip       ``motion.json``: the joint angles of v1 on his own bones (``scripts/extract_bob_v2_motion.py``)
    a row made here   ``MADE``: the peaceful idles
"""
from __future__ import annotations

import json
import math
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from .._cast import seat
from .drawing import FACES, VIEWS, Bob, Face
from .moves import GROUND_FX, HITS, MOVES
from .rig import HIPS, Pose

#: His units in one base pixel of the frame. Both Bobs have the same height.
SCALE = 4.57
FLOOR = 667
LEG = seat.leg_of(VIEWS["quarter"]["legs"])
DATA = Path(__file__).resolve().parents[3] / "data" / "characters" / "bob_v2" / "motion.json"
EYES = {"open": "calm", "angry": "determined", "shut": "pained", "dead": "asleep", "dizzy": "worried"}
MOUTHS = {"closed": 0.0, "grit": 2.0, "open": 7.0, "smile": 2.0}
WRENCH_KEYS = ("fx.trail", "fx.spark", "fx.whirl", "fx.shock", "fx.shock_back", "fx.mast")
#: The multi-tool is on his belt in these, though v1 held it.
PEACEFUL = {"sit", "sleep_start", "sleep", "wake"}


@lru_cache(maxsize=1)
def data():
    return json.loads(DATA.read_text(encoding="utf8"))


def turned(d):
    return (d + 180) % 360 - 180


def blend(a: Pose, b: Pose, k: float) -> Pose:
    """The pose ``k`` of the way from ``a`` to ``b``. What only one of them gives changes in the middle."""
    def mix(x, y):
        if x is None or y is None: return x if k < .5 else y
        if isinstance(x, tuple): return tuple(mix(i, j) for i, j in zip(x, y))
        if isinstance(x, (str, bool)): return x if k < .5 else y
        return x + (y - x) * k
    if a.loose is None and b.loose is not None:              # a tool falls faster than his hands go down
        a = replace(a, loose=None)
    return Pose(**{n: mix(getattr(a, n), getattr(b, n)) for n in Pose.__dataclass_fields__})


def between(keys, t):
    """The pose and the view at ``t``. He turns in the middle of the way between two key poses."""
    split = lambda x: x if isinstance(x, tuple) else (x, "quarter")
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b + 1e-9:
            (p, v), (q, w) = split(x), split(y); k = max(0.0, (t - a) / (b - a)); k = k * k * (3 - 2 * k)
            return blend(p, q, k), v if k < .5 else w
    return split(keys[-1][1])


# ---- rows made here ------------------------------------------------------------------------------------------------------

def _breathe(t):
    s = math.sin(2 * math.pi * t)
    return Pose(stowed=True, lean=.5 * s, head=1.2 * s, shrug=1.5 + 1.5 * s, scarf=5 * math.sin(2 * math.pi * t - 1))


def _ladder(t):
    """Up a ladder, seen from behind: one hand and the other foot at a time."""
    s = math.sin(2 * math.pi * t); up = lambda k, o: (-90 + o * (46 - 14 * k), -90 - o * (4 + 4 * k)); foot = lambda k, o: (90 - o * (14 + 22 * max(0, k)), 90 + o * (4 + 20 * max(0, k)), 0)
    return Pose(stowed=True, grounded=False, root=(0, -30), shrug=20, arms=(up(s, 1), up(-s, -1)), legs=(foot(-s, 1), foot(s, -1)), hands=("grasp", "grasp"), head=2 * s, scarf=4 * s)


MADE = {"climb": ("back", "calm", 8, 96), "idle": ("quarter", "calm", 16, 120), "idle_side": ("side", "calm", 8, 150), "idle_front": ("front", "calm", 8, 150)}
BLINK = {"idle": (.56, .64), "idle_side": (.45, .6), "idle_front": (.45, .6)}


# ---- the clips he keeps ----------------------------------------------------------------------------------------------------

def joints(row, t):
    clip = data()["clips"][row]; n = len(clip["joints"]) - 1; x = max(0.0, min(1.0, t)) * n; i = min(int(x), n - 1); a, b, k = clip["joints"][i], clip["joints"][i + 1], x - i
    return {name: a[j] + (b[j] - a[j]) * k if j < 3 else a[j] + turned(b[j] - a[j]) * k for j, name in enumerate(data()["joints"])}


def kept_channel(row, key, t):
    values = data()["clips"].get(row, {}).get("fx", {}).get(key)
    if not values: return 0.0
    x = max(0.0, min(1.0, t)) * (len(values) - 1); i = min(int(x), len(values) - 2); return values[i] + (values[i + 1] - values[i]) * (x - i)


def channels(row, t):
    """The effect strengths. A new move has its trail while it hits."""
    fx = {k: kept_channel(row, k, t) for k in data()["clips"].get(row, {}).get("fx", {})}
    if row in MOVES:
        for k in WRENCH_KEYS: fx.pop(k, None)
        on = [h for h in HITS.get(row, ()) if h[0] - 1e-6 <= t <= h[1] + 1e-6]
        fx["fx.trail"] = 1.0 if on else 0.0
        if on and row not in ("torque_rush", "air_neutral"): a, b = on[0]; fx["fx.spark"] = max(0.0, 1 - abs(t - (a * .4 + b * .6)) / max(.05, (b - a) * .7))
        if row == "torque_rush": fx["fx.whirl"] = 1.0 if on else 0.0
        for key, (a, b, c, d) in GROUND_FX.get(row, {}).items(): fx[key] = max(0.0, min(1.0, (t - a) / (b - a), (d - t) / (d - c)))
    return fx


def kept(row, t) -> Pose:
    j = joints(row, t); clip = data()["clips"][row]; lean = turned(j["torso"] + 90); head = turned(j["head"] + 90) - lean * .35; lying = abs(lean) > 45
    wrench, other = kept_channel(row, "prop.wrench", t) > .5, None
    if kept_channel(row, "prop.analyzer", t) > .5: other = "analyzer"
    elif kept_channel(row, "fx.packet_hold", t) > .3: other = "packet"
    if row in PEACEFUL: wrench = False
    if row == "full_handshake": other = None                 # the multi-tool is one tool at a time
    if other == "analyzer": wrench = False
    on = not wrench and other != "analyzer"
    leg = lambda s: (j[s + "lu"], j[s + "ll"], turned(j[s + "lf"]))
    hang = turned(j["scarf"] - 90)
    q = Pose(lean=lean, head=head, root=(j["hip_x"] * SCALE, FLOOR - HIPS - j["hip_height"] * SCALE if lying else 0), grounded=not lying, lift=j["lift"] * SCALE if j["lift"] > 1.2 else 0,
             arms=((j["nau"], j["nal"]), (j["fau"], j["fal"])), legs=(leg("n"), leg("f")), hands=("grasp" if wrench else "loose", "grasp" if other else "loose"), rolls=(None, None),
             tool="wrench" if wrench else None, angle=j["wrench"] - 90, other=other, stowed=on, scarf=max(-150, min(150, hang * 1.3)))
    return q


STAYS = {"fight_idle", "fight_walk", "block", "shield_hit", "shield_release", "jab_2", "jab_3", "smash_forward_charge", "smash_up_charge", "smash_down_charge", "air_land"}
#: (frames, duration_ms, loop) where a row needs more frames than v1 had.
FRAMES = {"taunt": (18, 50, False)}
FORMING = .035                 # how long a tool is light, as a part of the row (one frame or more)


def forms(row, pose, t):
    """A tool is light when the row starts and when it changes to another tool."""
    if row in STAYS: return False
    before = between(MOVES[row][0], max(0.0, t - 2 * FORMING))[0].tool
    return t <= 2 * FORMING or before != pose.tool


# ---- the interface ----------------------------------------------------------------------------------------------------------

def clip_of(row):
    """(frames, duration_ms, loop) of a row."""
    if row == "sprint": return 12, 40, True
    if row in seat.ROWS: return seat.ROWS[row]
    if row in MADE: return MADE[row][2], MADE[row][3], True
    if row in FRAMES: return FRAMES[row]
    k = data()["clips"][row]; return k["frames"], k["duration_ms"], k["loop"]


def pose_at(row, t):
    if row == "sprint":
        pose, view = pose_at("run", t)
        return replace(pose, lean=pose.lean + 6), view
    if row in seat.ROWS: return replace(seat.pose(row, t, LEG), stowed=True), "quarter"
    if row in MADE: return (_ladder if row == "climb" else _breathe)(t), MADE[row][0]
    if row in MOVES:
        pose, view = between(MOVES[row][0], t); return replace(pose, forming=forms(row, pose, t)), view
    return kept(row, t), data()["clips"][row]["view"]


def look_at(row, t) -> Bob:
    """Bob with the face of ``row`` at ``t``."""
    if row == "sprint": return look_at("run", t)
    if row in seat.ROWS: return look_at("talk" if row == "chair_talk" else "idle", t)
    if row in MADE:
        a, b = BLINK.get(row, (2, 2)); return Bob(face=replace(Face(), eyes=0.0 if a < t < b else 1.0))
    if row in MOVES:
        name = MOVES[row][1]
        if not isinstance(name, str): name = [n for at, n in name if at <= t + 1e-9][-1]
        return Bob(face=Face(**FACES[name]))
    faces = data()["clips"][row]["faces"]; eyes, mouth = faces[min(len(faces) - 1, round(t * (len(faces) - 1)))]
    face = Face(**FACES["happy" if mouth == "smile" and eyes == "open" else "asleep" if row == "sleep" else EYES[eyes]]); return Bob(face=replace(face, mouth=max(face.mouth, MOUTHS[mouth])))
