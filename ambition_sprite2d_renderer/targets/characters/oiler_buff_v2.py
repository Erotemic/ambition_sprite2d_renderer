"""Oiler at full power, v2: ``_oiler_buff_v2/drawing.py`` on the brawler moves of v1."""
from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import replace
from functools import lru_cache

from . import oiler_buff as V1
from . import oiler_v2
from ._cast.target import Actor
from ._oiler_buff_v2 import drawing, parts
from ._oiler_v2 import change
from ._oiler_v2.moves import Key, Reworked
from .oiler_v2 import BACK, BACK_LOW, COCKED, FLEX_FAR, FLEX_NEAR, OPEN, OUT, OUT_HIGH, OUT_LOW
from .oiler_v2 import BACK_HIGH, LEDGES, SHARED, UP_BACK, UP_FRONT

THICK = {(0, 305): 78, (0, 90): 134, (0, -70): 106}  # how thick his hips, chest and head are, in his own units
TARGET_NAME = "oiler_buff_v2"
GUARD_NEAR, GUARD_FAR = (78, -42), (62, -62)       # a boxer: the elbows are down and the fists are up, in front of his face and not on it
GUARD = dict(near=GUARD_NEAR, far=GUARD_FAR)
SWEEP = (-100, -112)                               # the far fist goes over his head
STAND, STEP = (-112, 44), (-136, 86)               # (near, far) foot from the middle of his hips
LUNGE = ((142, 156), (34, 128))                    # in the air: the near leg is long behind him and the far knee is up
AFTER = ((118, 146), (52, 124))
HOOK = (-128, 74)                                  # the feet of the big hook: wide, and both flat
SIDE_STEP = (-134, 60)                             # the same in the side view
FIST, HAMMER, SPEAR = (6, -4), (34, 26), (24, 14)  # his near arm, straight, at a strike. He turns his side to the foe for it, so all of the arm is in front of him
INVERTED = 104                                     # half of how much lower his hips are upside down: he turns round his chest, not his hips
LYING = dict(near=(-26, 4), far=(-10, 24), dip=-30)       # on his back with his arms on his body
LEDGE = (-57, -58)
WINDUP = dict(near=BACK_HIGH, far=UP_FRONT)        # over his head from the side: the near arm is behind his face
SOMERSAULT = (10, 20, 72, 124, 176, 228, 280, 330, 366)     # how far round he is at each frame of the kept motion
#: His arms where they hid his face or stuck out bent. The legs, the timing and the side of each strike are as they were.
MOVES = {
    **{row: tuple(replace(k, far=LEDGE) if k.far == oiler_v2.LEDGE else k for k in keys) for row, keys in LEDGES.items()}, **SHARED,
    "jump": oiler_v2.MOVES["jump"], "double_jump": oiler_v2.MOVES["double_jump"], "prone_face_up": (Key(0, **LYING),), "knockdown": (Key(0), Key(1), Key(2, **LYING), Key(5, **LYING)), "getup": (Key(0, **LYING), Key(1)), "getup_attack": (Key(0, **LYING), Key(1)),
    "throw_down": (Key(0, OUT_LOW, OUT, STAND), Key(1, OUT, OUT, STEP), Key(2, UP_BACK, OUT_HIGH, STEP), Key(3, (30, 20), OUT_LOW, STEP), Key(4, (56, 44), (52, 40), STEP, 24, 90), Key(6, (56, 44), (52, 40), STEP, 24, 90), Key(7, feet=STAND, lean=6, dip=24, **GUARD)),
    "special_air": (Key(0, **GUARD), Key(1), Key(3), Key(4, FIST, BACK, view="side"), Key(7, FIST, BACK, view="side"), Key(8), Key(9, **GUARD), Key(13, **GUARD)),
    "jab": (Key(0, COCKED, GUARD_FAR, STAND, 2, 24), Key(1, FIST, COCKED, SIDE_STEP, 14, 24, "side"), Key(4, FIST, COCKED, SIDE_STEP, 11, 24, "side"), Key(5, OUT_LOW, COCKED, STEP, 7, 24), Key(7, feet=STAND, lean=6, dip=24, **GUARD)),
    "jab_2": (Key(0, GUARD_NEAR, COCKED, STAND, 2, 24), Key(1, GUARD_NEAR, OUT, STEP, 12, 24), Key(3, GUARD_NEAR, OUT, STEP, 11, 24), Key(5, GUARD_NEAR, OUT_LOW, STEP, 7, 24), Key(7, feet=STAND, lean=6, dip=24, **GUARD)),
    "attack_up": (Key(0, feet=STAND, lean=6, dip=30, **GUARD), Key(1, GUARD_NEAR, OUT_LOW, STEP, 12, 50), Key(2, COCKED, OUT, STEP, 6, 20), Key(3, BACK_LOW, OUT_HIGH, STEP, 0), Key(4, BACK_LOW, SWEEP, STAND, -8), Key(5, BACK_LOW, SWEEP, STAND, -9), Key(8, BACK_LOW, OUT_HIGH, STAND, -3), Key(11, feet=STAND, lean=6, dip=24, **GUARD)),
    "special_side": (Key(0, BACK_LOW, BACK_LOW), Key(2, **WINDUP), Key(3, SPEAR, OUT), Key(4, SPEAR, OUT_HIGH), Key(5, SPEAR, OUT_HIGH), Key(6, OUT_LOW, OUT), Key(7, **WINDUP), Key(8, **WINDUP), Key(9, OUT_LOW, OUT_LOW), Key(12, OUT_LOW, OUT_LOW), Key(15, **GUARD)),
    "special_up": (Key(0, BACK_LOW, OUT_LOW), Key(1, BACK_LOW, OUT_HIGH), Key(2, COCKED, SWEEP), Key(6, COCKED, SWEEP), Key(8, BACK, OUT_HIGH), Key(13, BACK, OUT_HIGH)),
    "air_neutral": tuple(Key(i, (round_ + 80, round_ - 12), (round_ - 20, round_ - 60), dip=INVERTED * (1 - math.cos(math.radians(round_)))) for i, round_ in enumerate(SOMERSAULT)) + (Key(10, **GUARD), Key(13, **GUARD)),
    "air_forward": (Key(0, **GUARD), Key(1, BACK, OUT_HIGH), Key(2, **WINDUP), Key(3, FIST, BACK_HIGH, lean=14, legs=LUNGE), Key(4, SPEAR, BACK_HIGH, lean=26, legs=LUNGE), Key(5, HAMMER, BACK, lean=28, legs=LUNGE), Key(6, (44, 34), BACK, lean=26, legs=LUNGE), Key(8, (62, 44), BACK_LOW, lean=18, legs=AFTER), Key(13, **GUARD)),
    "launch": (Key(0, (30, 14), (-60, -84)), Key(3, (24, 8), (-74, -98))),
    "air_up": (Key(0, BACK_LOW, OUT_LOW), Key(1, **OPEN), Key(5, **OPEN), Key(6, BACK, OUT_HIGH), Key(9, **GUARD)),
    "air_down": (Key(0, **GUARD), Key(1, FLEX_NEAR, FLEX_FAR), Key(6, FLEX_NEAR, FLEX_FAR), Key(8, BACK, OUT), Key(13, **GUARD)),
    "throw_up": (Key(0, OUT, OUT_LOW), Key(2, OUT_LOW, OUT_LOW), Key(3, OUT, OUT_HIGH), Key(4, **OPEN), Key(6, **OPEN), Key(7, **GUARD)),
    "spot_dodge": (Key(0, BACK_LOW, OUT_LOW), Key(1, BACK, OUT_HIGH), Key(2, BACK, OUT_HIGH), Key(4, (112, 62), (110, 64))),
    "grab": (Key(0, COCKED, OUT_LOW, STAND), Key(1, OUT, OUT_HIGH, STEP), Key(3, OUT_LOW, OUT, STEP), Key(7, feet=STAND, **GUARD)), "pummel": (Key(0, COCKED, OUT, STEP), Key(1, OUT, OUT, STEP), Key(2, OUT_LOW, OUT, STEP), Key(3, COCKED, OUT, STEP)),
    "shield_raise": (Key(0), Key(1, **GUARD), Key(2, **GUARD)), "shield_release": (Key(0, **GUARD), Key(1)),
    "jab_3": (Key(0, BACK, OUT, STAND), Key(1, near=OPEN["near"], far=OUT, feet=STEP), Key(2, BACK_HIGH, OUT, SIDE_STEP, 2, 20, "side"), Key(3, FIST, BACK_LOW, SIDE_STEP, 18, 40, "side"), Key(4, HAMMER, BACK, SIDE_STEP, 22, 60, "side"), Key(6, HAMMER, BACK, SIDE_STEP, 22, 60, "side"), Key(7, HAMMER, BACK_LOW, STEP, 18, 40), Key(11, feet=STAND, **GUARD)),
    "attack_side": (Key(0, **GUARD), Key(1, BACK_LOW, GUARD_FAR), Key(2, BACK_LOW, OUT_HIGH), Key(5, BACK_LOW, OUT_HIGH), Key(7, BACK_LOW, GUARD_FAR), Key(9, **GUARD), Key(11, **GUARD)),
    "dash_attack": (Key(0, COCKED, OUT_LOW, lean=18), Key(1, COCKED, OUT, lean=22), Key(2, SPEAR, BACK, lean=28), Key(5, SPEAR, BACK, lean=28), Key(7, HAMMER, BACK_LOW, lean=22), Key(10, **GUARD), Key(13, **GUARD)),
    "smash_forward": (Key(0, **GUARD), Key(1), Key(2, near=OUT), Key(3, near=OUT), Key(4, feet=HOOK, dip=34), Key(11, feet=HOOK, dip=10), Key(12, **GUARD), Key(15, **GUARD)), "smash_up": (Key(0, **GUARD), Key(1), Key(10), Key(11, **GUARD), Key(13, **GUARD)),
    "smash_down": (Key(0, **GUARD), Key(1), Key(9), Key(10, **GUARD), Key(13, **GUARD)), "special": (Key(0, **GUARD), Key(1), Key(3), Key(4, FIST, BACK, SIDE_STEP, 16, 30, "side"), Key(7, FIST, BACK, SIDE_STEP, 16, 30, "side"), Key(8), Key(9, **GUARD), Key(13, **GUARD)),
    **{row: (Key(0, feet=STAND, lean=6, dip=30, **GUARD),) for row in ("block", "shield_hit")}, "parry": (Key(0, OUT_HIGH, GUARD_FAR, STAND),),
}


def metadata():
    m = {k: v for k, v in deepcopy(V1.ACTOR_METADATA).items() if k != "sockets"}
    m["authoring_description"] = "Oiler at full power: his own head, head wrap and pixel shades on an enormous bare body, with a wide belt and ragged trousers."
    return dict(m, visual={"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_oiler_buff_v2/drawing.py"})


@lru_cache(maxsize=1)
def actor() -> Actor:
    return Actor(name=TARGET_NAME, figure=parts.figure, look=lambda f: drawing.OilerBuff(face=drawing.Face(**drawing.FACES[f])), motion=Reworked(TARGET_NAME, parts.Placed.HIPS, 688, lie=45, streams=oiler_v2.STREAMS, moves=MOVES, thick=THICK, placed=lambda view, pose: parts.Placed(drawing.OilerBuff(), view, pose)),
                 rows=V1.BASE_ROWS, metadata=metadata(), faces=oiler_v2.FACES, special={"transform": change.to_buff(oiler_v2.actor, actor)}, ground_steps=True, sits=True, body=(-150, 150, 850), face_box=(-10, -70, 200, 220), frame=(440, 280), ground=250.0, portraits=oiler_v2.PORTRAITS)


ROWS = V1.BASE_ROWS


def render_frame(row, index, count): return actor().frame_of(row, index, count)
def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)


__all__ = ["ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
