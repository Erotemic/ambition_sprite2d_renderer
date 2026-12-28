"""Plays the kept motion of a redrawn character on its new bones (``scripts/extract_cast_motion.py`` writes the data)."""
from __future__ import annotations

import json
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path

from .figure import turned
from .rig import Pose

DATA = Path(__file__).resolve().parents[3] / "data" / "characters"


class Kept:
    """The clips of one character. ``rest`` is the clip that shows how it stands: its feet are flat there."""

    def __init__(self, name, hips, floor, rest="idle", open_hands=(), lie=0.0, streams=None):
        self.streams = streams or {}               # row: (degrees, wave) that the air takes hair and cloth back. Less than 0: forward
        self.lie = lie                             # how much higher a thick body is when it lies on the floor
        self.path, self.hips, self.floor, self.rest, self.open_hands = DATA / (name if name.endswith(".json") else f"{name}/motion.json"), hips, floor, rest, frozenset(open_hands)

    @property
    def data(self):
        return _load(self.path)

    @property
    def scale(self):
        """The new units in one unit of the old rig."""
        return (self.floor - self.hips) / self._rest()["hip_height"]

    def _rest(self):
        return dict(zip(self.data["joints"], self.data["clips"][self.rest]["joints"][0]))

    def flat_foot(self, view):
        """The angle of a foot that is flat on the floor in ``view``: the one that the old rig drew most often there."""
        return _flat_feet(self.path).get(view.removesuffix("~"), self._rest()["nlf"])

    def joints(self, row, t):
        """The old joints at ``t``, with angles that go the short way."""
        steps = self.data["clips"][row]["joints"]; n = len(steps) - 1; x = max(0.0, min(1.0, t)) * n; i = min(int(x), n - 1); a, b, k = steps[i], steps[i + 1], x - i
        return {name: a[j] + (b[j] - a[j]) * k if j < 3 else a[j] + turned(b[j] - a[j]) * k for j, name in enumerate(self.data["joints"])}

    def stream(self, row, t):
        """How far hair and cloth stream back. A loop waves twice; a move that is made once starts and ends at rest."""
        back, wave = self.streams.get(row, (0, 0))
        return back + wave * math.sin(4 * math.pi * t) if self.data["clips"][row]["loop"] else back * math.sin(math.pi * min(1.0, t)) ** .7 + wave * math.sin(3 * math.pi * t)

    def at(self, row, t):
        """``(pose, view, face)`` of ``row`` at ``t``."""
        clip, j, rest, k = self.data["clips"][row], self.joints(row, t), self._rest(), self.scale
        lean = turned(j["torso"]); lying = abs(lean) > 45; up = j["foot"] - rest["foot"]; i = round(max(0.0, min(1.0, t)) * (len(clip["views"]) - 1))
        flat = self.flat_foot(clip["views"][i])
        leg = lambda s: (j[s + "lu"], j[s + "ll"], turned(j[s + "lf"] - flat))
        hand = "loose" if row in self.open_hands else "fist"
        pose = Pose(lean=lean, head=turned(j["head"]) - lean * .35, root=(j["hip_x"] * k, self.floor - self.hips - j["hip_height"] * k - self.lie if lying else 0), grounded=not lying, lift=up * k if up > 2.0 else 0,
                    arms=((j["nau"], j["nal"]), (j["fau"], j["fal"])), legs=(leg("n"), leg("f")), hands=("rest", "rest") if row in ("idle", "walk", "walk_stop", "talk") else (hand, hand), scarf=self.stream(row, t))
        return pose, clip["views"][i], clip["faces"][i]


@lru_cache(maxsize=None)
def _load(path):
    return json.loads(path.read_text(encoding="utf8"))


@lru_cache(maxsize=None)
def _flat_feet(path):
    data = _load(path); near, far, up = (data["joints"].index(k) for k in ("nlf", "flf", "foot")); seen = {}
    for clip in data["clips"].values():
        for j, view in zip(clip["joints"], clip["views"]):
            if j[up] < 7: seen.setdefault(view.removesuffix("~"), Counter()).update((round(j[near]), round(j[far])))
    return {view: angles.most_common(1)[0][0] for view, angles in seen.items()}
