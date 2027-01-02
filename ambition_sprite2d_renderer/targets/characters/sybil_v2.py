"""Sybil, v2: one clean cartoon drawing (``_sybil_v2/drawing.py``) on the joints of the cast. Her associates are her in other clothes (``sybil_associates``).

She has the moves of Mallory's old rig, with her own way to stand.
"""
from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache

from . import mallory_v2, sybil
from ._cast.figure import turned
from ._cast.rig import Pose
from ._cast.target import TURN, Actor
from ._sybil_v2 import drawing, parts

TARGET_NAME = "sybil_v2"
#: How thick she is round these points of her body, in her own units.
THICK = {(-20, 236): 48, (-20, 70): 48, (-30, -88): 86}
#: She turns all the way round, with the three-quarter view from behind.
ROUND = (("quarter", False), ("side", False), ("rear", False), ("back", False), ("rear", True), ("side", True), ("quarter", True), ("front", False))
#: The rows where she faces us: (frames, duration, face with the mouth open).
FRONT = {"front": (12, 120, False), "front_talk": (8, 110, True)}
#: The rows that the game asks her for by an older name.
SAME = {"hit": "hurt"}
PORTRAITS = {**mallory_v2.PORTRAITS, "talking": ("front_talk", "front", None, None, 110)}


class Moves(mallory_v2.Moves):
    @property
    def data(self): return _with_front(super().data["clips"] and self.path, self)

    def at(self, row, t):
        if row in FRONT or row == "idle":
            s = math.sin(2 * math.pi * t); face = "calm" if row != "front_talk" else ("speak" if int(t * 8) % 3 != 2 else "calm")
            return Pose(lean=.5 * s, head=1.4 * s, shrug=1.5 + 1.5 * s, scarf=3 * math.sin(2 * math.pi * t - 1)), "quarter" if row == "idle" else "front", "asleep" if row != "front_talk" and .56 < t < .64 else face
        return super().at(SAME.get(row, row), t)


@lru_cache(maxsize=None)
def _with_front(path, _moves):
    base = mallory_v2._load(path); clips = {k: c for k, c in base["clips"].items() if k not in ("transform",)}
    own = {r: dict(clips["idle"], frames=n, duration_ms=ms, loop=True) for r, (n, ms, _) in FRONT.items()}
    return {**base, "clips": {**clips, "idle": dict(clips["idle"], frames=12, duration_ms=120, loop=True), **{new: clips[old] for new, old in SAME.items()}, **own}}


class Sybil(Actor):
    def frame_of(self, row, index, count):
        if row != "turn_round": return super().frame_of(row, index, count)
        from ...authoring import rigdoc
        view, mirrored = ROUND[index * len(ROUND) // count]; im = self.draw([(*self.figure(self.look("calm"), view, Pose()), 1.0, None)])
        return rigdoc.mirrored_canvas(im) if mirrored else im


def look(face): return drawing.Sybil(face=drawing.Face(**drawing.FACES[face]))


@lru_cache(maxsize=1)
def actor() -> Sybil:
    motion = Moves("mallory_v2", parts.Placed.HIPS, drawing.Shape().floor, streams=mallory_v2.STREAMS, thick=THICK, placed=lambda view, pose: parts.Placed(drawing.Sybil(), view, pose)); clips = motion.data["clips"]
    m = dict(sybil.TARGETS["sybil"]["actor_metadata"]); m["visual"] = dict(m["visual"], canonical_source="ambition_sprite2d_renderer/targets/characters/_sybil_v2/drawing.py")
    return Sybil(name=TARGET_NAME, figure=parts.figure, look=look, motion=motion, rows=[(r, c["frames"], c["duration_ms"]) for r, c in clips.items()] + [("turnaround", len(TURN), 44), ("turn_round", len(ROUND), 90)], metadata=m,
                 faces={**mallory_v2.FACES, **{f: f for f in drawing.FACES}}, body=(-74, 74, 740), face_box=(-10, -70, 205, 215), frame=(320, 270), ground=245.0, portraits=PORTRAITS, made_idle=False, ground_steps=True, sits=True, collision_scale=1.7)


def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)
def render_frame(row, index, count): return actor().frame_of(row, index, count)


ROWS = [(r, c, ms) for r, c, ms in actor().rows]
ACTOR_METADATA = actor().actor()
__all__ = ["ACTOR_METADATA", "ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
