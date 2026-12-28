"""New poses for single moves of a kept motion. The timing, the view and the face of each row stay those of the kept motion."""
from __future__ import annotations

from dataclasses import dataclass, replace

from .._cast.figure import turned
from .._cast.motion import Kept


@dataclass(frozen=True)
class Key:
    """How he is at one frame. An arm is (upper, lower) in degrees: 0 forward, 90 down, 180 back, -90 up. What is None stays as it was kept."""
    frame: float
    near: tuple = None
    far: tuple = None
    feet: tuple = None         # (near, far): how far each ankle is in front of the middle of his hips. Both feet are flat on the floor
    lean: float = None
    dip: float = 0             # how much lower his hips are, for a pose with ``feet``


def _between(a, b, k, angles=False):
    if a is None or b is None: return None
    return tuple(x + (turned(y - x) if angles else y - x) * k for x, y in zip(a, b))


class Reworked(Kept):
    """``moves``: {row: (Key, ...)}. Between two keys he goes evenly from one to the other."""

    ROLLS = ("roll", "roll_back", "tech_roll", "ledge_roll", "getup_roll")

    def __init__(self, *args, moves=None, thick=None, placed=None, **options):
        super().__init__(*args, **options); self.moves = moves or {}
        self.thick, self.placed = thick, placed     # {a point of the body: how thick he is round it}, and what puts a pose on his joints

    def _on_floor(self, pose, view):
        """A body that rolls lies on the floor: not over it, not in it."""
        v = self.placed(view.removesuffix("~"), pose); low = max([v.move(p)[1] + r for p, r in self.thick.items()] + [v._sole(J, R) for J, R in zip(v.legs, v.rest_legs)])
        return replace(pose, root=(pose.root[0], v.root[1] + self.floor - low))

    def at(self, row, t):
        pose, view, face = super().at(row, t)
        if self.thick and row in self.ROLLS and abs(pose.lean) > 45: pose = self._on_floor(pose, view)
        keys = self.moves.get(row)
        if not keys: return pose, view, face
        clip = self.data["clips"][row]; x = max(0.0, min(1.0, t)) * (clip["frames"] - (0 if clip["loop"] else 1))
        a = max((q for q in keys if q.frame <= x), key=lambda q: q.frame, default=keys[0]); b = min((q for q in keys if q.frame >= x), key=lambda q: q.frame, default=keys[-1]); k = (x - a.frame) / (b.frame - a.frame) if b.frame > a.frame else 0
        near, far = _between(a.near, b.near, k, True), _between(a.far, b.far, k, True); feet, lean = _between(a.feet, b.feet, k), _between((a.lean,), (b.lean,), k) if None not in (a.lean, b.lean) else None
        pose = replace(pose, arms=(near or pose.arms[0], far or pose.arms[1]))
        if lean: pose = replace(pose, head=pose.head + (pose.lean - lean[0]) * .35, lean=lean[0])
        if feet: pose = replace(pose, stance=tuple((f, 0, 0) for f in feet), root=(pose.root[0], a.dip + (b.dip - a.dip) * k), lift=0)
        return pose, view, face
