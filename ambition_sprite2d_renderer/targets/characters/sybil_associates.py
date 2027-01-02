"""The associates of Sybil & Associates: each is Sybil (``sybil_v2``) in a disguise.

A disguise is an outfit of her drawing (``_sybil_v2/wardrobe.py``) and a palette. She has all her moves in it, so Smash offers each as a
skin. Two of her crowd differ from her only in colour, and are looks in ``_cast/swaps.py``: red is ``crimson``, and ``rose``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache

from . import sybil, sybil_v2
from ._cast.palette import colours
from ._cast.rig import Pose
from ._sybil_v2 import drawing
from ._sybil_v2.drawing import Outfit


@dataclass(frozen=True)
class Disguise:
    outfit: Outfit
    palette: dict
    does: str
    sleeps: bool = False       # she lives over the lecture hall, and goes to bed there
    afloat: bool = False       # she hangs in water in the rows that the world shows


_suit = dict(tunic="#2c3044", lapel="#e2603a", cloth="#2c3044", gold="#ffd23c")
_work = {
    "sybil_reception": "Keeps the front desk of Sybil & Associates.",
    "sybil_client": "A satisfied client of Sybil & Associates, until half past five.",
    "sybil_guard": "Stands at the foot of the stair of Sybil & Associates.",
    "sybil_director": "Directs a paid audience for Sybil & Associates.",
    "sybil_mother": "Is somebody's mother on Sundays, from seven until ten.",
    "sybil_brother": "Is somebody's brother for the evening, with a moustache.",
    "sybil_blue": "Makes up a crowd or a queue for Sybil & Associates, in blue.",
    "sybil_red": "Makes up a crowd or a queue for Sybil & Associates, in red.",
    "sybil_green": "Makes up a crowd or a queue for Sybil & Associates, in green.",
    "sybil_tank": "Floats asleep in the tank of the private room, in a wetsuit. She is the main one: the others bring their days back to her.",
    "sybil_rose": "Makes up a crowd or a queue for Sybil & Associates, in rose.",
}
# The browns of a suit are not the brown of her skin: the game finds the suit by its colour, to put it in the colour of a team.
DISGUISES = {
    "sybil_reception": Disguise(Outfit("jacket", glasses=True, hair=.92), dict(tunic="#c69a6c", lapel="#dcb488", vest="#2f7074", cloth="#453c3c", shoe="#6e4630"), _work["sybil_reception"], sleeps=True),
    "sybil_client": Disguise(Outfit("long", hat="fedora", scarf=True), dict(tunic="#80603a", lapel="#947346", lining="#4a2c24", vest="#c98a3c", shirt="#c98a3c", button="#d9a860", cloth="#3f3638", shoe="#4f3526"), _work["sybil_client"], sleeps=True),
    "sybil_guard": Disguise(Outfit(hat="cap"), dict(tunic="#34448a", gold="#ffd23c", cloth="#272c4a", shoe="#33303f", hat="#34448a", hat_sh="#27346a", band="#ffd23c"), _work["sybil_guard"]),
    "sybil_director": Disguise(Outfit("frock", tie="cravat"), dict(tunic="#1f5660", lapel="#2f7480", lining="#e0a83c", vest="#e0a83c", cloth="#2c3038", shoe="#33282a"), _work["sybil_director"]),
    "sybil_mother": Disguise(Outfit(glasses=True, hair=.9), dict(tunic="#4a5f9a", gold="#ffe08a", cloth="#5b5670", shoe="#8a4a3c", hair="#a8a2b4", hair_lt="#dcd8e4", hair_sh="#77718a", brow="#6d6878", frame="#ffd23c"), _work["sybil_mother"]),
    "sybil_brother": Disguise(Outfit("jacket", tie="bow", moustache=True, rings=False, hair=.74), dict(tunic="#80603a", lapel="#987648", vest="#c79a5c", cloth="#664c2e", shoe="#3c2a26"), _work["sybil_brother"]),
    "sybil_blue": Disguise(Outfit(glasses=True), dict(tunic="#4f8ae0", gold="#f6f1e6", cloth="#4750a8", shoe="#f6f1e6", frame="#fbf6ea"), _work["sybil_blue"]),
    "sybil_green": Disguise(Outfit(hat="fedora"), dict(tunic="#64903a", gold="#ffd667", cloth="#46602e", shoe="#c0904a", hat="#76863e", hat_sh="#5a682e", band="#46402a"), _work["sybil_green"]),
    "sybil_tank": Disguise(Outfit("suit", circlet=True, hair=1.06), _suit, _work["sybil_tank"], afloat=True),
    "sybil_diver": Disguise(Outfit("suit", circlet=True, hair=1.06), _suit, "The one from the tank, up and dressed for a fight, if a wetsuit is dressed."),
}
#: In bed: the row, and the time in ``getup`` from ``t``, or None for lying still.
BED = {"sleep_start": (10, 90, lambda t: 1 - t), "sleep": (8, 240, None), "wake": (10, 90, lambda t: t)}
#: What the one in the tank has: the rows of a resident.
TANK_ROWS = sybil.ROWS


def floating(t, talks):
    """She hangs upright with her arms out. Her arms and legs drift a little behind her body."""
    w = lambda lag: math.sin(math.tau * (t - lag))
    return Pose(lean=1.6 * w(.1), head=2.5 * w(.18), root=(0, -34 - 7 * w(0)), grounded=False, scarf=6 * w(.3),
                arms=((128 + 4 * w(.15), 100 + 6 * w(.25)), (52 - 4 * w(.2), 80 - 6 * w(.3))), legs=((95 + 2 * w(.4), 99 + 3 * w(.5), 34), (85 - 2 * w(.45), 82 - 3 * w(.55), 34)), hands=("open", "open") if talks else ("rest", "rest"))


class Moves:
    """Her own motion, with the rows that only an associate has."""

    def __init__(self, motion, disguise): self.motion, self.disguise = motion, disguise

    def __getattr__(self, name): return getattr(self.motion, name)

    @property
    def data(self):
        base = self.motion.data; clips = base["clips"]
        if self.disguise.afloat: clips = {r: dict(clips[r], frames=16, duration_ms=200, loop=True) for r in TANK_ROWS}
        elif self.disguise.sleeps: clips = {**clips, **{r: dict(clips["prone_face_up"], frames=n, duration_ms=ms, loop=r == "sleep") for r, (n, ms, _) in BED.items()}}
        return {**base, "clips": clips}

    def at(self, row, t):
        if self.disguise.afloat:
            talks = row in ("talk", "front_talk", "interact"); return floating(t, talks), "front", ("speak" if int(t * 8) % 3 != 2 else "calm") if talks else "asleep"
        if row not in BED or not self.disguise.sleeps: return self.motion.at(row, t)
        when = BED[row][2]
        if when is None:
            pose, view, _ = self.motion.at("prone_face_up", 0.0); return replace(pose, shrug=pose.shrug + 1.5 * math.sin(math.tau * t)), view, "asleep"
        pose, view, face = self.motion.at("getup", when(t)); return pose, view, "asleep" if when(t) < .3 else "calm"


@lru_cache(maxsize=None)
def actor(name):
    plain, d = sybil_v2.actor(), DISGUISES[name]; motion = Moves(plain.motion, d)
    rows = [(r, c["frames"], c["duration_ms"]) for r, c in motion.data["clips"].items()] + ([] if d.afloat else [r for r in plain.rows if r[0] in ("turnaround", "turn_round")])
    m = dict(sybil.metadata_of(name if name in _work else "sybil_tank", d.does)); m["visual"] = dict(m["visual"], canonical_source="ambition_sprite2d_renderer/targets/characters/_sybil_v2/wardrobe.py")
    return replace(plain, name=name, look=lambda face: replace(sybil_v2.look(face), outfit=d.outfit), motion=motion, rows=rows, metadata=m, palette=colours("sy_", d.palette))


def _target(name):
    return {"render": lambda out_dir, rows=None, **o: actor(name).render(out_dir, rows), "render_canonical": lambda out_dir, **o: actor(name).render_canonical(out_dir),
            "render_portraits": lambda out_dir, **o: actor(name).render_portraits(out_dir), "actor_metadata": lambda: actor(name).actor()}


TARGETS = {name: _target(name) for name in DISGUISES}
__all__ = ["DISGUISES", "TARGETS", "actor"]
