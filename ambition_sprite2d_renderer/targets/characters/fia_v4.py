"""Fia, v4: one clean cartoon drawing (``_fia_v4/drawing.py``) for all her looks, on the moves of her old rigs.

Her field and the pressure at her fists and boots are the authored effects of v3 (``_fia_void_fx``, ``_fia_attack_motion_fx``),
drawn larger. The game adds the live aura round them. The ``transform`` row of a look is the change INTO it: the void's ribbons
close over her, and she comes out in the new form.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache

from PIL import Image

from ...authoring import rigdoc
from . import _fia_attack_motion_fx as strike_fx
from . import _fia_void_fx as void_fx
from . import fia as V3
from ._cast import tuck
from ._cast.figure import turned
from ._cast.motion import Kept
from ._cast.rig import Pose, way
from ._cast.target import TURN, Actor
from ._fia_v4 import drawing, parts

FACES = {"calm": "calm", "face_blink_vis": "asleep", **{f"face_brows__{old}_vis": new for old, new in dict(afraid="worried", angry="angry", determined="determined", happy="happy", neutral="calm", pained="pained", sad="worried", smug="smug", surprised="surprised").items()}}
FACES.update({f"face_mouth__neutral__{m}_vis": "calm" for m in ("a", "e", "m", "o", "rest")})
FRAME, PIXELS = (320, 270), 2
#: The effects were drawn for a frame of 384 pixels round a smaller body.
FX = FRAME[0] * PIXELS / 384
#: look: (target of v3, form of the drawing, its motion). Her eyes go blank only when she draws on the void: touched Fia keeps her own.
SHIRT = "fia_v4_shirt"
LOOKS = {SHIRT: ("fia", "base", "fia"), "fia_v4": ("fia", "base", "fia"), "fia_v4_touched": ("fia_touched", "mid", "fia"), "fia_v4_partial_void": ("fia_partial_void", "powered", "fia"),
         "fia_v4_void": ("fia_void", "void", "fia_void"), "fia_v4_descent_void": ("fia_descent_void", "void", "fia_descent_void")}
#: How far the air takes her hair and coat back in each move, in degrees, and how much they wave.
STREAMS = {"walk": (7, 3), "fight_walk": (6, 3), "run": (34, 7), "sprint": (44, 8), "dash": (42, 5), "dash_attack": (38, 4), "skid": (-16, 6), "land": (0, 5), "jump": (6, 4), "double_jump": (14, 8), "fall": (16, 6), "air_dodge": (-14, 5),
           "air_forward": (18, 6), "air_back": (-10, 6), "air_neutral": (12, 10), "air_up": (12, 6), "air_down": (20, 5), "smash_forward": (18, 8), "smash_up": (10, 8), "smash_down": (10, 8), "jab": (6, 4), "attack_side": (8, 5),
           "fia_dragon_dash": (40, 6), "fia_rising_palm": (18, 8), "launch_horizontal": (-24, 6), "launch_up": (-8, 5), "hurt": (-10, 4), "hit_mid": (-10, 4), "hit_high": (-10, 4), "wall_slide": (14, 4), "tumble": (10, 6)}
#: Rolls on the floor: (the part of the row that is the kept clip, where the roll starts, if it goes back). ``tuck`` has the roll.
ROLLS = {"roll": (0, 0, False), "roll_back": (0, 0, True), "tech_roll": (0, 0, False), "getup_roll": (0, .40, True), "ledge_roll": (.26, .08, False)}
#: How thick she is round these points of her body, in her own units: what keeps a roll on the floor and out of it.
THICK = {(0, 262): 50, (-10, 60): 50, (-10, -70): 78}


#: The old rig stood with its knees together. Near these legs, (thigh, shin) of both, she stands as on her sheet.
OLD_STANDS = (((76, 98), (74, 105)), ((88, 90), (88, 90)))
WALKS = ("walk", "walk_toward", "fight_walk")


def _apart(a, b):
    """The largest angle between two sets of limbs."""
    return max(abs(turned(x - y)) for p, q in zip(a, b) for x, y in zip(p, q))


class Moves(Kept):
    """Her kept clips, with her own way to stand, and with rolls and the turn of the double jump as a ball."""

    @cached_property
    def data(self):
        """Use the run cycle for the upper body. The foot path sets the stride."""
        source = super().data
        clips = source["clips"]
        sprint = dict(clips["run"], frames=12, duration_ms=40)
        return dict(source, clips=dict(clips, sprint=sprint))

    def stand(self, row, t, pose, view):
        """At rest she has the pose of her sheet: feet apart, arms down. A move goes out of it and comes back to it."""
        if view != "quarter" or not pose.grounded or row in WALKS: return pose
        v = parts.Placed(drawing.Fia(), view, Pose()); legs = [(way(J["hip"], J["knee"]), way(J["knee"], J["ankle"]), 0) for J in v.rest_legs]; arms = [(way(J["shoulder"], J["elbow"]), way(J["elbow"], J["wrist"])) for J in v.rest_arms]
        near = lambda d, full, none: max(0.0, min(1.0, (none - d) / (none - full))); mix = lambda a, b, k: tuple(x + turned(y - x) * k for x, y in zip(a, b)); old = super().at("idle", 0.0)[0]
        k = max(near(_apart([g[:2] for g in pose.legs], q), 8, 26) for q in OLD_STANDS); kept = [near(_apart((a,), (b,)), 4, 24) for a, b in zip(pose.arms, old.arms)]
        pose = replace(pose, legs=tuple(mix(a, b, k) for a, b in zip(pose.legs, legs)), arms=tuple(mix(a, b, j) for a, b, j in zip(pose.arms, arms, kept)))
        if row != "idle": return pose
        s = math.sin(2 * math.pi * t); return replace(pose, lean=.5 * s, head=1.2 * s, shrug=1.5 + 1.5 * s, arms=(None, None), legs=(None, None))

    def at(self, row, t):
        kept, start, back = ROLLS.get(row, (1, 0, False)); pose, view, face = super().at(row, t); pose = self.stand(row, t, pose, view)
        if row == "sprint":
            return replace(pose, lean=pose.lean + 6), view, face
        if t <= kept and row in ROLLS and kept: return pose, view, face
        if row in ROLLS:
            u = start + (1 - start) * (t - kept) / (1 - kept); pose = Pose(**tuck.pose(tuck.at(1 - u if back else u))); return self.on_floor(pose), "side", face
        if row == "double_jump":
            ball, k = tuck.somersault(pose.lean); whole = tuck.pose(ball); mix = lambda a, b: tuple(x + turned(y - x) * k for x, y in zip(a, b))
            if k: pose = replace(pose, head=pose.head + (whole["head"] - pose.head) * k, legs=tuple(map(mix, pose.legs, whole["legs"])), arms=tuple(map(mix, pose.arms, whole["arms"])))
        return pose, view, face

    def on_floor(self, pose):
        v = parts.Placed(drawing.Fia(), "side", pose); low = [v.move(p)[1] + r for p, r in THICK.items()] + [J["knee"][1] + 30 for J in v.legs] + [v._sole(J, R) for J, R in zip(v.legs, v.rest_legs)]
        return replace(pose, root=(0, pose.root[1] + self.floor - max(low)))


JOINTS = {"near_grip": 0, "near_arm_hand": 0, "far_grip": 1, "far_arm_hand": 1}
AWAY = (("quarter", True), ("side", True), ("back", False), ("side", False), ("quarter", False))


def field(canvas, paint, extent, phase, level, amount=1.0, surge=0.0):
    """The authored field round her: ``paint(canvas)`` draws her between its back and its front. ``extent`` is the top of her head and
    the lowest of her soles, in published pixels."""
    amount = round(amount * 8) / 8; surge = round(surge * 2) / 2
    if amount <= 0 or level <= 0: paint(canvas); return
    height = next(h for least, h in void_fx.HEIGHTS if (extent[1] - extent[0]) / FX >= least)
    back, front = (im.resize((round(im.width * FX), round(im.height * FX)), Image.Resampling.LANCZOS) for im in void_fx.drift(round(phase * void_fx.PHASES) % void_fx.PHASES / void_fx.PHASES, round(level * 20) / 20, height, amount, surge, False))
    at = (canvas.width // 2 - round(void_fx.REACH * FX), min(canvas.height - 6, round(extent[1])) - (back.height - round(void_fx.BELOW * FX)))
    void_fx._inside(canvas, back, at, "void_field_back"); paint(canvas); void_fx._inside(canvas, front, at, "void_field_front")


@dataclass
class Fia(Actor):
    target: str = "fia"                    # her name in v3: the effects choose their colour by it

    def body_frame(self, row, index, count):
        return super().frame_of(row, index, count)

    def joint_points(self, row, index, count):
        """Where her fists and feet are, in published pixels."""
        t = self.time(row, index, count); _, v = self.posed(row, t); w = self.frame[0]; flip = self.turned(row, t)
        put = lambda p: (lambda q: ((w - q[0] if flip else q[0]) * self.pixels, q[1] * self.pixels))(self.on_frame(v, p))
        return {**{k: put(v.fist(i)) for k, i in JOINTS.items()}, "near_leg_foot": put(v.legs[0]["ankle"]), "far_leg_foot": put(v.legs[1]["ankle"])}

    @property
    def publication(self):
        from types import SimpleNamespace
        return SimpleNamespace(mirror_of={})

    def __hash__(self): return hash(self.name)
    def __eq__(self, other): return self is other

    def extent(self, v):
        """The top of her hair and the lowest of her soles, from her joints."""
        y = lambda p: self.on_frame(v, p)[1] * self.pixels
        points = [y(v.move((v.middle[0], -185)))] + [y(v.legs[i]["ankle"]) + 70 / self.scale * self.pixels for i in (0, 1)] + [y(v.move(v.middle))]
        return min(points), max(points)

    def frame_of(self, row, index, count):
        if row == "transform": return self.change(index, count)
        if row == "turn_away":
            view, mirrored = AWAY[index * len(AWAY) // count]; im = self.draw([(*self.figure(self.look("calm"), view), 1.0, None)]); return rigdoc.mirrored_canvas(im) if mirrored else im
        body = self.body_frame(row, index, count); level = void_fx.FIELD_LEVELS.get(self.target, 0.0); amount = void_fx.row_amount(row, index, count)
        if level > 0 and amount > .001 and row != "turnaround":
            surge = strike_fx.release_surge(row, index, count); canvas = Image.new("RGBA", body.size)
            field(canvas, lambda under: rigdoc.composite_canvas(under, body), self.extent(self.posed(row, self.time(row, index, count))[1]), index / max(1, count), level, amount + .12 * surge, surge); body = canvas
        return strike_fx.compose(body, self, row, index, count)

    def earlier(self):
        """The form that she changes from, in the same palette (``cast_swaps``)."""
        name = self.name if self.name in BEFORE else self.name.rsplit("_", 1)[0]
        before = actor(BEFORE[name])
        return replace(before, palette=self.palette) if self.palette else before

    def change(self, index, count):
        """Into this look from the look before it."""
        before = self.earlier(); t = index / max(1, count - 1); leaving = self.target == "fia"; u = 1 - t if leaving else t; new = t >= .5; who = self if new else before
        pose = who.posed("idle", 0.0); body = who.draw([(*pose, 1.0, None)]); mask = who.draw([(*pose, 1.0, None)], to_read=True); sil = V3.Silhouette(mask)
        back, front = V3.swirl_layers(sil, body.size, u, V3.SWIRL_STRENGTH.get(self.target, 1.0)); canvas = Image.new("RGBA", body.size)
        rigdoc.composite_layer(canvas, back, (0, 0), name="swirl_back"); rigdoc.composite_canvas(canvas, body, (0, 0)); filled, amount = V3.shroud_reach(u)
        if filled > 0 and amount > .01: rigdoc.composite_layer(canvas, V3.shroud(sil, mask, filled, amount), (0, 0), name="swirl_shroud")
        rigdoc.composite_layer(canvas, front, (0, 0), name="swirl_front"); level = void_fx.FIELD_LEVELS.get(who.target, 0.0); ease = max(0.0, min(1.0, abs(t - .5) / .4))
        if not level: return canvas
        out = Image.new("RGBA", canvas.size); field(out, lambda under: rigdoc.composite_canvas(under, canvas), who.extent(pose[1]), t, level, ease); return out


BEFORE = {SHIRT: "fia_v4_void", "fia_v4": "fia_v4_void", "fia_v4_touched": "fia_v4", "fia_v4_void": "fia_v4_touched", "fia_v4_descent_void": "fia_v4_void"}
PORTRAITS = {"default": ("idle", "front", None, None, 150), "portrait": ("idle", "quarter", "calm", 0.0, 0), "talking": ("talk", "front", None, None, 100),
             **{f: ("idle", "quarter", f, 0.0, 0) for f in ("happy", "determined", "angry", "surprised", "worried", "pained", "smug")}}


@lru_cache(maxsize=None)
def actor(name) -> Fia:
    target, form, kept = LOOKS[name]; motion = Moves(f"fia_v4/{kept}.json", parts.Placed.HIPS, drawing.Shape().floor, streams=STREAMS); clips = motion.data["clips"]
    rows = [(r, c["frames"], c["duration_ms"]) for r, c in clips.items()] + [("turnaround", len(TURN), 44), ("turn_away", len(AWAY), 44)]
    if name in BEFORE: rows.append(("transform", V3.TRANSFORM_FRAMES, V3.TRANSFORM_FRAME_MS))
    m = V3._metadata(target); m = {k: v for k, v in m.items() if k != "sockets"}; m["visual"] = dict(m["visual"], canonical_source="ambition_sprite2d_renderer/targets/characters/_fia_v4/drawing.py")
    return Fia(name=name, target=target, figure=parts.figure, look=lambda f: drawing.Fia(face=drawing.Face(**drawing.FACES[f]), form=form, coat=name != SHIRT), motion=motion, rows=rows, metadata=m, faces=FACES,
               ground_steps=True, body=(-80, 80, 818), face_box=(-10, -70, 200, 220), frame=FRAME, ground=245.0, portraits=PORTRAITS, made_idle=False, collision_scale=1.7)


def _target(name):
    return {"render": lambda out_dir, rows=None, **o: actor(name).render(out_dir, rows), "render_canonical": lambda out_dir, **o: actor(name).render_canonical(out_dir),
            "render_portraits": lambda out_dir, **o: actor(name).render_portraits(out_dir), "actor_metadata": lambda: actor(name).actor()}


TARGETS = {name: _target(name) for name in LOOKS}
__all__ = ["LOOKS", "TARGETS", "actor"]
