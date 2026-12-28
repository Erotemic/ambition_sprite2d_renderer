"""How Galwah moves: ``Motion.at(row, t)`` gives his pose, the view and his face.

A row is one of:
    a move       ``moves.MOVES``: key poses
    a made row   ``moves.MADE``: a function of time
    a kept clip  the joint angles of Fia (``data/characters/fia_v4/fia.json``) on his bones, a little calmer in the leg
"""
from __future__ import annotations

import math
from dataclasses import fields, replace
from functools import cached_property, lru_cache

from .._cast.figure import turned
from .._cast.motion import Kept
from .._cast import tuck
from . import drawing, moves
from .parts import Placed
from .pose import Pose

LOOK = drawing.Galwah()
FAR_UP = 420                      # a free leg is held here while the hips find their place: it never pulls them down
#: Rows of Fia that are not his: her own throws, and the attacks that he does in his own way.
NOT_HIS = ("fia_",)
#: A row of Fia's vocabulary that is one of his moves.
SAME = dict(attack="jab", special="special_neutral")
#: How much of the swing of her thighs he keeps. The other rows keep it all.
CALM = {**dict.fromkeys(("walk", "walk_away", "walk_toward"), .80), **dict.fromkeys(("run", "dash", "skid"), .82), **dict.fromkeys(("jump", "double_jump", "fall", "tumble", "climb", "air_dodge", "hit_air", "wave", "happy", "crawl", "teeter", "dizzy"), .78)}


# ---- from what a key says to what can be blended -----------------------------------------------------------------------------------

def _armed(pose, view):
    """The pose with the angles of both arms, also when it says where a fist is."""
    v = Placed(LOOK, view, pose); return replace(pose, arms=tuple((_way(v.arms[i], "shoulder", "elbow"), _way(v.arms[i], "elbow", "wrist")) if (pose.arms[i] is None or i == 0 and pose.drive or i == 1 and pose.guide) else pose.arms[i] for i in (0, 1)), drive=None, guide=None)


def _way(J, a, b): return math.degrees(math.atan2(J[b][1] - J[a][1], J[b][0] - J[a][0]))


def footed(pose, view):
    """The pose with a place for both feet: where they are when the legs have the angles that it says."""
    if pose.stance and None not in pose.stance: return pose
    if pose.stance:
        held = tuple(f or (0, 0, FAR_UP) for f in pose.stance); v = Placed(LOOK, view, replace(pose, stance=held))
    else: v = Placed(LOOK, view, pose)
    feet = list(pose.stance or (None, None))
    for i in (0, 1):
        if feet[i] is not None: continue
        R, J = v.rest_legs[i], v.legs[i]; thigh, shin, foot = pose.legs[i] or (_way(R, "hip", "knee"), _way(R, "knee", "ankle"), 0); x, y = J["hip"]
        for g, a, b in ((thigh, "hip", "knee"), (shin, "knee", "ankle")): n = math.dist(R[a], R[b]); x += n * math.cos(math.radians(g)); y += n * math.sin(math.radians(g))
        flat, now = v._corners(R, 0), v._corners(R, foot); j = max((0, 1), key=lambda j: now[j][1]); feet[i] = (x - v._pivot[0] - flat[j][0] + now[j][0], foot, v.s.floor - now[j][1] - y)
    return replace(pose, stance=tuple(feet), root=v.root, grounded=True, legs=(None, None), lift=0)


def blend(a, b, k):
    """The pose ``k`` of the way from ``a`` to ``b``. A word changes in the middle, and an angle of an arm or a leg goes the short way."""
    def mix(x, y, angle=False):
        if x is None or y is None or isinstance(x, (str, bool)): return x if k < .5 else y
        if isinstance(x, tuple): return tuple(mix(i, j, angle) for i, j in zip(x, y))
        return x + (turned(y - x) if angle else y - x) * k
    return Pose(**{f.name: mix(getattr(a, f.name), getattr(b, f.name), f.name in ("arms", "legs", "angle")) for f in fields(Pose)})


@lru_cache(maxsize=None)
def _keys(row):
    """The keys of a move as (time, pose, view), with the arms as angles."""
    out = []
    for t, key in moves.MOVES[row][0]:
        if isinstance(key, tuple) and key[0:1] == ("kept",):                   # where a kept clip is at a moment
            pose, seen, _ = Motion().at(*key[1:]); out.append((t, pose, seen)); continue
        pose, seen = key if isinstance(key, tuple) else (key, "quarter"); flat = seen.removesuffix("~")
        out.append((t, _armed(footed(pose, flat) if pose.stance else pose, flat), seen))
    return out


def between(row, t):
    """The pose and the view of a move at ``t``. He turns in the middle of the way between two keys."""
    keys = _keys(row)
    for (a, p, v), (b, q, w) in zip(keys, keys[1:]):
        if t <= b + 1e-9:
            k = max(0.0, (t - a) / (b - a)); k = k * k * (3 - 2 * k)
            if p.stance or q.stance: p, q = footed(p, v.removesuffix("~")), footed(q, w.removesuffix("~"))
            return blend(p, q, k), v if k < .5 else w
    return keys[-1][1:]


def _named(face, t):
    return face if isinstance(face, str) else [name for at, name in face if at <= t + 1e-9][-1]


class Motion:
    """The interface that ``_cast.target.Actor`` reads."""

    def __init__(self): self.kept = Kept("fia_v4/fia.json", Placed.HIPS, drawing.Shape().floor, open_hands=("wave", "talk", "interact", "teeter", "dizzy", "ledge_hang", "ledge_grab", "climb"))

    @cached_property
    def data(self):
        """Each row that he has: frames, duration and loop. His own rows are before the kept ones."""
        clips = {r: dict(frames=n, duration_ms=ms, loop=loop) for r, (n, ms, loop) in moves.ROWS.items()}
        for new, old in SAME.items():
            clips[new] = clips[old]
        clips["idle"] = dict(frames=12, duration_ms=120, loop=True)
        return dict(clips={**clips, **{r: c for r, c in self.kept.data["clips"].items() if r not in clips and not r.startswith(NOT_HIS)}})

    def at(self, row, t):
        row = SAME.get(row) or row
        if row == "idle": s = math.sin(2 * math.pi * t); return Pose(lean=.5 * s, head=1.2 * s, shrug=1.5 + 1.5 * s, scarf=5 * math.sin(2 * math.pi * t - 1)), "quarter", "asleep" if .56 < t < .66 else "calm"
        if row in moves.MOVES: pose, seen = between(row, t); return pose, seen, _named(moves.MOVES[row][1], t)
        if row in ROLLS: return self.rolled(row, t)
        if row in moves.MADE: make, face = moves.MADE[row]; return make(t), "quarter", _named(face, t)
        pose, seen, face = self.kept.at(row, t); return self.calmer(row, pose, t), seen, face

    def rolled(self, row, t):
        """A roll on the floor. Its start can be a kept clip: on his back, or on the ledge."""
        kept, start, back = ROLLS[row]; ball = tuck.at(1 - (start + (1 - start) * (t - kept) / (1 - kept)) if back else start + (1 - start) * (t - kept) / (1 - kept)); _, seen, face = self.kept.at(row, t)
        pose = Pose(**tuck.pose(ball), lying=ball.fold > .15, flare=ball.fold * WRAP, scarf=TAIL * ball.fold)
        if t < kept + JOIN and kept + start: k = max(0.0, (t - kept) / JOIN); old = self.calmer(row, self.kept.at(row, t)[0], t); pose = blend(replace(_free(old), hands=pose.hands), pose, k * k * (3 - 2 * k)); pose = replace(pose, lying=k > .3 or old.lying)
        if t <= kept and kept: return self.calmer(row, self.kept.at(row, t)[0], t), seen, face
        return on_floor(pose, FAT if ball.fold > .15 else ()), seen, face

    def calmer(self, row, pose, t):
        """The kept pose as his own kind, with a smaller swing of the thighs. The knee keeps its bend."""
        own = {f.name: getattr(pose, f.name) for f in fields(pose)}; k = CALM.get(row)
        if k and pose.grounded:
            own["legs"] = tuple((90 + turned(a - 90) * k, 90 + turned(a - 90) * k + turned(b - a) * (.5 + k / 2), foot * k) for a, b, foot in pose.legs)
        if row in OFF_FACE:                         # her near arm goes over the face in these rows: his is in front of his chest
            near = pose.arms[0]; k = max(0.0, min(1.0, (abs(turned(near[0] - 90)) - 30) / 50)); own['arms'] = (tuple(a + turned(b + .2 * turned(a - b) - a) * k for a, b in zip(near, OFF_FACE[row])), pose.arms[1])
        lying = abs(pose.lean) > 45
        if lying and row in FLOORED: own['root'] = (pose.root[0], pose.root[1] + LOW * min(1.0, (abs(pose.lean) - 45) / 35))
        own['scarf'] = STREAM.get(row, 0) + (5 * math.sin(4 * math.pi * t) if row in STREAM else 0); out = Pose(**own, flare=FLARE.get(row, 0), sweep=OPENS.get(row, 0), lying=lying, ripple=t * WAVES[row] % 1 if row in WAVES else None)
        if row == "double_jump":                    # he turns over as a ball, about the middle of his body
            ball, k = tuck.somersault(pose.lean)
            if k: whole = replace(Pose(**tuck.pose(ball)), root=out.root, lying=True, flare=WRAP, scarf=TAIL); out = blend(replace(_free(out), hands=whole.hands), whole, k); out = replace(out, lean=pose.lean, lying=k > .4)
        if lying and row not in FLOORED:            # as he rolls, his hair and his shoulders stay over the floor
            v = Placed(LOOK, "side", out); low = max(v.move(q)[1] for q in ROLLS_ON) - v.s.floor
            if low > 0: out = replace(out, root=(out.root[0], out.root[1] - low))
        return out


def on_floor(pose, points):
    """The pose, moved up or down until the lowest of ``points`` of his body, his knees and his soles is on the floor."""
    v = Placed(LOOK, "side", pose); g = math.radians(pose.lean * .35 + pose.head); k = LOOK.head_size; head = v.move((2, -4))[1] + k * (HEAD - 80 * math.cos(g) - 12 * math.sin(g)); low = max([v.move(q)[1] for q in points] + [head] + [v._sole(J, R) for J, R in zip(v.legs, v.rest_legs)] + [J["knee"][1] + KNEE for J in v.legs]); return replace(pose, root=(pose.root[0], pose.root[1] + v.s.floor - low))


def _free(pose):
    """The same pose with all its joints as angles, and nothing on the floor."""
    v = Placed(LOOK, "side", pose); return replace(_armed(pose, "side"), legs=tuple((_way(J, "hip", "knee"), _way(J, "knee", "ankle"), J["pitch"]) for J in v.legs), root=v.root, grounded=False, stance=None, lift=0)


#: The rolls on the floor: (how much of the row is the kept clip, where the roll starts, if it goes back).
ROLLS = dict(roll=(0, 0, False), roll_back=(0, 0, True), tech_roll=(0, 0, False), getup_roll=(0, .40, True), ledge_roll=(.26, .08, False))
JOIN = .16                        # how long a roll takes to come out of its kept start
WRAP, TAIL = -54, 8               # degrees: the skirt goes round his thighs, and its end is a little behind
KNEE, HEAD = 34, 88               # how thick a knee is, and how big his head is with his hair
#: He is thinner than Fia as he lies down, so his bones are this much lower.
LOW = 46
FLOORED = ("prone_face_up", "prone_face_down", "death", "death_idle", "sleep", "sleep_start", "wake", "knockdown", "getup", "getup_roll")
#: The points of his head and back that touch the floor in a roll.
ROLLS_ON = ((-10, -112), (-70, -60), (40, -100), (-60, 70), (46, 80))
#: The same for a ball: his shoulders, his back and his seat.
FAT = ((-62, 60), (-66, 130), (-58, 215), (-40, 285))
#: How far the coat and his hair stream in the kept rows, in degrees. Up in the air is negative.
STREAM = dict(run=62, dash=84, walk=8, fall=34, dash_start=40, jump=10, double_jump=8, skid=-20, roll=20, crawl=8, wall_slide=-20, tumble=30, launch_horizontal=-30, hit_high=-16, hit_mid=-16, hit_air=-18, throw_forward=20)
#: How many times a wave runs down the coat in one play of the row.
WAVES = dict(run=1, dash=1, fall=1, wall_slide=1, launch_horizontal=1, launch_down=1, tumble=2, jump=1)
OFF_FACE = dict(hit_high=(74, -40), hit_air=(40, -12), dizzy=(74, -40))
FLARE = dict(climb=16, fall=44, jump=8, double_jump=16, launch_down=20, air_dodge=16, tech=12)

#: How far the near side of the coat blows open.
OPENS = dict(run=30, dash=34, jump=22, double_jump=24, fall=26, roll=0, launch_up=20)


def hitting(row, t):
    """The hit window of ``row`` that is open at ``t``, or None."""
    return next(((a, b) for a, b in moves.HITS.get(SAME.get(row) or row, ()) if a - 1e-6 <= t <= b + 1e-6), None)
