"""Mallory, v2: one clean cartoon drawing (``_mallory_v2/drawing.py``) of her base form, on the moves of her old rig.

Her strike effects are the props that her row names (``mallory_strike_fx``). ``transform`` is how she comes back to this form.
"""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

from . import mallory_analyst as V1
from ._cast.figure import turned
from ._cast.motion import DATA, _load
from ._cast.rolls import Rolling
from ._cast.target import TURN, Actor
from ._mallory_v2 import drawing, parts

TARGET_NAME = "mallory_v2"
FACES = {"calm": "calm", "face_blink_vis": "asleep", **{f"face_brows__{old}_vis": new for old, new in dict(afraid="worried", angry="angry", determined="determined", happy="happy", neutral="calm", pained="pained", sad="worried", smug="smug", surprised="surprised").items()}}
FACES.update({f"face_mouth__neutral__{m}_vis": "speak" if m in "aeo" else "calm" for m in ("a", "e", "m", "o", "rest")})
#: How far the air takes her hair and coat back in each move, in degrees, and how much they wave. Less than 0: forward.
STREAMS = {"walk": (6, 3), "fight_walk": (6, 3), "run": (30, 7), "dash_attack": (34, 4), "skid": (-14, 6), "land": (0, 5), "jump": (6, 4), "double_jump": (12, 8), "fall": (15, 6), "air_dodge": (-12, 5), "air_forward": (16, 6), "air_back": (-10, 6),
           "air_neutral": (12, 10), "air_up": (12, 6), "air_down": (18, 5), "smash_forward": (16, 8), "smash_up": (10, 8), "smash_down": (10, 8), "jab": (6, 4), "attack_side": (8, 5), "special_side": (24, 6), "special_up": (18, 8), "launch_horizontal": (-22, 6),
           "launch_up": (-8, 5), "hurt": (-9, 4), "hit_mid": (-9, 4), "hit_high": (-9, 4), "tumble": (10, 6)}
#: How thick she is round these points of her body, in her own units.
THICK = {(-15, 236): 46, (-20, 70): 46, (-40, -92): 94}
CLEAR = {"side": (-48, -76), "quarter": (-24, -62)}                                 # a near arm that goes up is in front of her face: it goes up here, past her face
CHEER = (204, 252)                                  # the raised arm of a victory: beside her head
OPEN = {"open": "open", "rest": "relaxed", "fist": "fist"}
PORTRAITS = {"default": ("idle", "front", None, None, 150), "portrait": ("idle", "quarter", "calm", 0.0, 0), "talking": ("talk", "front", None, None, 100),
             **{f: ("idle", "quarter", f, 0.0, 0) for f in ("happy", "determined", "angry", "surprised", "worried", "pained", "smug", "thinking")}}


class Moves(Rolling):
    """Her hands are what the old rig had: a palm, a hand at rest or a fist."""

    def at(self, row, t):
        pose, view, face = super().at(row, t); clip = self.data["clips"][row]; i = round(max(0.0, min(1.0, t)) * (len(clip["hands"]) - 1))
        u, g = pose.arms[0]; high = max(0.0, 1 - abs(turned(u + 100)) / 55) ** .5; clear = CLEAR.get(view.removesuffix("~"))
        if high and clear: pose = replace(pose, arms=((u + turned(clear[0] - u) * high, g + turned(clear[1] - g) * high), pose.arms[1]))
        if row == "victory":
            k = max(0.0, min(1.0, (abs(turned(g - 90)) - 40) / 60)); pose = replace(pose, arms=(tuple(x + turned(y - x) * k for x, y in zip((u, g), CHEER)), pose.arms[1]))
        return (pose if row in ("idle", "walk", "talk") or "roll" in row else replace(pose, hands=tuple(OPEN[h] for h in clip["hands"][i]))), view, face


class FormMoves(Moves):
    """The moves of a powered form: those of the base form, and the rows that only ``name`` has."""

    def __init__(self, name, *args, **options): super().__init__(TARGET_NAME, *args, **options); self.own = DATA / name / "motion.json"

    @property
    def data(self): return _joined(self.path, self.own)


@lru_cache(maxsize=None)
def _joined(path, own):
    base, form = _load(path), _load(own); assert base["joints"] == form["joints"]; return {**base, "clips": {**base["clips"], **form["clips"]}}


def make(name, form="base", old=V1, body=(-78, 72, 879), face_box=(-20, -70, 200, 230), frame=(320, 270), portraits=PORTRAITS, streams=None) -> Actor:
    """Her actor in one of the looks of ``drawing.Mallory.form``. ``old`` is the module of her earlier art: it holds what she is."""
    look = lambda face: drawing.Mallory(face=drawing.Face(**drawing.FACES[face]), form=form)
    motion = (Moves if form == "base" else FormMoves)(name, parts.Placed.HIPS, drawing.Shape().floor, streams=STREAMS | (streams or {}), thick=THICK, placed=lambda view, pose: parts.Placed(drawing.Mallory(form=form), view, pose)); clips = motion.data["clips"]
    m = dict(old.ACTOR_METADATA); m["visual"] = dict(m.get("visual", {}), canonical_source="ambition_sprite2d_renderer/targets/characters/_mallory_v2/drawing.py")
    return Actor(name=name, figure=parts.figure, look=look, motion=motion, rows=[(r, c["frames"], c["duration_ms"]) for r, c in clips.items()] + [("turnaround", len(TURN), 44)], metadata=m, faces=FACES,
                 body=body, face_box=face_box, frame=frame, ground=245.0, portraits=portraits, made_idle=False, ground_steps=True, sits=True, collision_scale=1.7)


@lru_cache(maxsize=1)
def actor() -> Actor: return make(TARGET_NAME)


def look(face): return actor().look(face)


def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)
def render_frame(row, index, count): return actor().frame_of(row, index, count)


ROWS = [(r, c, ms) for r, c, ms in actor().rows]
ACTOR_METADATA = actor().actor()
__all__ = ["ACTOR_METADATA", "ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
