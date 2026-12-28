"""New poses for single moves of a kept motion. The timing and the face of each row stay those of the kept motion."""
from __future__ import annotations

from dataclasses import dataclass, replace

from .._cast import tuck
from .._cast.figure import turned
from .._cast.motion import Kept
from .._cast.rig import Pose


@dataclass(frozen=True)
class Key:
    """How he is at one frame. An arm or a leg is (upper, lower) in degrees: 0 forward, 90 down, 180 back, -90 up. What is None stays as it was kept."""
    frame: float
    near: tuple = None
    far: tuple = None
    feet: tuple = None         # (near, far): how far each ankle is in front of the middle of his hips. Both feet are flat on the floor
    lean: float = None
    dip: float = 0             # how much lower his hips are, with ``feet`` or in the air
    view: str = None           # he turns to this view until the next key
    legs: tuple = None         # (near leg, far leg), for a pose in the air


def _between(a, b, k, angles=False):
    if a is None or b is None: return None
    return tuple(x + (turned(y - x) if angles else y - x) * k for x, y in zip(a, b))


class Reworked(Kept):
    """``moves``: {row: (Key, ...)}. Between two keys he goes evenly from one to the other. Rolls are the shared ball of ``_cast/tuck.py``."""

    #: (the part of the row that is the kept clip, where the roll starts, if it goes back)
    ROLLS = {"roll": (0, 0, False), "roll_back": (0, 0, True), "tech_roll": (0, 0, False), "getup_roll": (0, .40, True), "ledge_roll": (.26, .08, False)}
    #: Rows where a foot may tip or leave the floor. In all others, a foot that is at the floor lies flat on it.
    STEPS = frozenset(("walk", "walk_stop", "run", "run_stop", "dash", "dash_startup", "skid", "teeter"))
    BRIDGES = frozenset(("throw_back",))            # he leans far over here, and still stands on his feet
    AT_FLOOR, TIPPED = 26, 24                       # a foot this near to the floor, and turned no more than this, stands on it
    TOES = 14                                       # how far the toes hang in the air, in degrees

    def __init__(self, *args, moves=None, thick=None, placed=None, **options):
        super().__init__(*args, **options); self.moves = moves or {}
        self.thick, self.placed = thick, placed     # {a point of the body: how thick he is round it}, and what puts a pose on his joints

    def _on_floor(self, pose, view):
        """A body that rolls lies on the floor: not over it, not in it."""
        v = self.placed(view.removesuffix("~"), pose); low = max([v.move(p)[1] + r for p, r in self.thick.items()] + [J["knee"][1] + v.s.knee for J in v.legs] + [v.fist(i)[1] + v.s.wrist * 1.3 for i in (0, 1)] + [J["elbow"][1] + v.s.forearm * 1.2 for J in v.arms] + [v._sole(J, R) for J, R in zip(v.legs, v.rest_legs)])
        return replace(pose, root=(pose.root[0], v.root[1] + self.floor - low))

    def _flat(self, pose, view):
        """The feet that stand on the floor lie flat on it, and the hips stay where they are."""
        v = self.placed(view.removesuffix("~"), pose); feet = []
        for J, R in zip(v.legs, v.rest_legs):
            up = self.floor - v._sole(J, R); x = J["ankle"][0] - v.middle[0]
            if up < self.AT_FLOOR and abs(J["pitch"]) <= self.TIPPED: feet.append((x, 0, 0))
            else: feet.append((x + J["ankle"][0] - v._ankle(R, J["ankle"][0], J["pitch"], up)[0], J["pitch"], up))
        return pose if all(f[1] for f in feet) else replace(pose, stance=tuple(feet), root=v.root)

    def at(self, row, t):
        pose, view, face = super().at(row, t); kept, start, back = self.ROLLS.get(row, (1, 0, False)); clip = self.data["clips"][row]
        if row in self.ROLLS and self.thick and (t > kept or not kept):
            u = start + (1 - start) * (t - kept) / (1 - kept); return self._on_floor(Pose(**tuck.pose(tuck.at(1 - u if back else u))), "side"), "side", face
        keys = self.moves.get(row)
        if keys:
            x = max(0.0, min(1.0, t)) * (clip["frames"] - (0 if clip["loop"] else 1))
            a = max((q for q in keys if q.frame <= x), key=lambda q: q.frame, default=keys[0]); b = min((q for q in keys if q.frame >= x), key=lambda q: q.frame, default=keys[-1]); k = (x - a.frame) / (b.frame - a.frame) if b.frame > a.frame else 0
            near, far = _between(a.near, b.near, k, True), _between(a.far, b.far, k, True); feet, lean = _between(a.feet, b.feet, k), _between((a.lean,), (b.lean,), k) if None not in (a.lean, b.lean) else None
            pose = replace(pose, arms=(near or pose.arms[0], far or pose.arms[1])); view = a.view or view
            if lean: pose = replace(pose, head=pose.head + (pose.lean - lean[0]) * .35, lean=lean[0])
            if a.legs and b.legs:                   # his hips stay where they were: the legs move under them
                v = self.placed(view.removesuffix("~"), pose); pose = replace(pose, grounded=False, lift=0, root=v.root, legs=tuple((g, h, turned(h - 90) + self.TOES) for g, h in (_between(p, q, k, True) for p, q in zip(a.legs, b.legs))))
            down = a.dip + (b.dip - a.dip) * k
            if down and not feet: v = self.placed(view.removesuffix("~"), pose); pose = replace(pose, grounded=False, lift=0, root=(v.root[0], v.root[1] + down))
            if feet: return replace(pose, stance=tuple((f, 0, 0) for f in feet), root=(pose.root[0], down), lift=0), view, face
        if self.placed and (pose.grounded or row in self.BRIDGES) and not pose.lift and row not in self.STEPS and view.removesuffix("~") in ("quarter", "side"): pose = self._flat(pose, view)
        return pose, view, face
