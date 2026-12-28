"""Kept motion with the rolls and the turn of the double jump as a ball (``tuck``), for a character that says how thick it is."""
from __future__ import annotations

from dataclasses import replace

from . import tuck
from .figure import turned
from .motion import Kept
from .rig import Pose

#: (the part of the row that is the kept clip, where the roll starts, if it goes back)
ROLLS = {"roll": (0, 0, False), "roll_forward": (0, 0, False), "roll_back": (0, 0, True), "tech_roll": (0, 0, False), "getup_roll": (0, .40, True), "ledge_roll": (.26, .08, False)}


class Rolling(Kept):
    """``placed(view, pose)`` puts a pose on the joints. ``thick``: {a point of the body: how thick it is round it}."""

    def __init__(self, *args, placed, thick, **options):
        super().__init__(*args, **options); self.placed, self.thick = placed, thick

    def at(self, row, t):
        kept, start, back = ROLLS.get(row, (1, 0, False)); pose, view, face = super().at(row, t)
        if row in ROLLS and (t > kept or not kept):
            u = start + (1 - start) * (t - kept) / (1 - kept); return self.on_floor(Pose(**tuck.pose(tuck.at(1 - u if back else u)))), "side", face
        if row == "double_jump":
            ball, k = tuck.somersault(pose.lean); whole = tuck.pose(ball); mix = lambda a, b: tuple(x + turned(y - x) * k for x, y in zip(a, b))
            if k: pose = replace(pose, head=pose.head + (whole["head"] - pose.head) * k, legs=tuple(map(mix, pose.legs, whole["legs"])), arms=tuple(map(mix, pose.arms, whole["arms"])))
        return pose, view, face

    def on_floor(self, pose):
        """A body that rolls lies on the floor: not over it, not in it."""
        v = self.placed("side", pose); low = [v.move(p)[1] + r for p, r in self.thick.items()] + [J["knee"][1] + 28 for J in v.legs] + [v._sole(J, R) for J, R in zip(v.legs, v.rest_legs)]
        return replace(pose, root=(pose.root[0], pose.root[1] + self.floor - max(low)))
