"""Oiler at full power, v2: ``_oiler_buff_v2/drawing.py`` on the brawler moves of v1."""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache

from . import oiler_buff as V1
from . import oiler_v2
from ._cast.target import Actor
from ._oiler_buff_v2 import drawing, parts
from ._oiler_v2 import change
from ._oiler_v2.moves import Key, Reworked
from .oiler_v2 import BACK, BACK_LOW, COCKED, FLEX_FAR, FLEX_NEAR, OPEN, OUT, OUT_HIGH, OUT_LOW

THICK = {(0, 305): 78, (0, 90): 105, (0, -70): 80}  # how thick his hips, chest and head are, in his own units
TARGET_NAME = "oiler_buff_v2"
GUARD_NEAR, GUARD_FAR = (78, -42), (62, -62)       # a boxer: the elbows are down and the fists are up, in front of his face and not on it
GUARD = dict(near=GUARD_NEAR, far=GUARD_FAR)
SWEEP = (-100, -112)                               # the far fist goes over his head
STAND, STEP = (-112, 44), (-136, 86)               # (near, far) foot from the middle of his hips
SOMERSAULT = (10, 20, 72, 124, 176, 228, 280, 330, 366)     # how far round he is at each frame of the kept motion
#: His arms where they hid his face or stuck out bent. The legs, the timing and the side of each strike are as they were.
MOVES = {
    "jab": (Key(0, COCKED, GUARD_FAR, STAND, 2, 24), Key(1, OUT, BACK_LOW, STEP, 12, 24), Key(4, OUT, BACK_LOW, STEP, 10, 24), Key(5, OUT_LOW, COCKED, STEP, 7, 24), Key(7, feet=STAND, lean=6, dip=24, **GUARD)),
    "jab_2": (Key(0, GUARD_NEAR, COCKED, STAND, 2, 24), Key(1, GUARD_NEAR, OUT, STEP, 12, 24), Key(3, GUARD_NEAR, OUT, STEP, 11, 24), Key(5, GUARD_NEAR, OUT_LOW, STEP, 7, 24), Key(7, feet=STAND, lean=6, dip=24, **GUARD)),
    "attack_up": (Key(0, feet=STAND, lean=6, dip=30, **GUARD), Key(1, GUARD_NEAR, OUT_LOW, STEP, 12, 50), Key(2, COCKED, OUT, STEP, 6, 20), Key(3, BACK_LOW, OUT_HIGH, STEP, 0), Key(4, BACK_LOW, SWEEP, STAND, -8), Key(5, BACK_LOW, SWEEP, STAND, -9), Key(8, BACK_LOW, OUT_HIGH, STAND, -3), Key(11, feet=STAND, lean=6, dip=24, **GUARD)),
    "special_side": (Key(0, BACK_LOW, BACK_LOW), Key(2, **OPEN), Key(3, OUT, OUT), Key(4, OUT, OUT_HIGH), Key(5, OUT, OUT_HIGH), Key(6, OUT_LOW, OUT), Key(7, **OPEN), Key(8, **OPEN), Key(9, OUT_LOW, OUT_LOW), Key(12, OUT_LOW, OUT_LOW), Key(15, **GUARD)),
    "special_up": (Key(0, BACK_LOW, OUT_LOW), Key(1, BACK_LOW, OUT_HIGH), Key(2, COCKED, SWEEP), Key(6, COCKED, SWEEP), Key(8, BACK, OUT_HIGH), Key(13, BACK, OUT_HIGH)),
    "air_neutral": tuple(Key(i, (round_ + 80, round_ - 12), (round_ - 20, round_ - 60)) for i, round_ in enumerate(SOMERSAULT)) + (Key(10, **GUARD), Key(13, **GUARD)),
    "air_forward": (Key(0, **GUARD), Key(1, BACK, OUT_HIGH), Key(2, **OPEN), Key(3, OUT_HIGH, OUT_HIGH), Key(4, OUT_LOW, OUT), Key(6, (62, 50), OUT_LOW), Key(8, (70, 50), OUT_LOW), Key(13, **GUARD)),
    "air_up": (Key(0, BACK_LOW, OUT_LOW), Key(1, **OPEN), Key(5, **OPEN), Key(6, BACK, OUT_HIGH), Key(9, **GUARD)),
    "air_down": (Key(0, **GUARD), Key(1, FLEX_NEAR, FLEX_FAR), Key(6, FLEX_NEAR, FLEX_FAR), Key(8, BACK, OUT), Key(13, **GUARD)),
    "throw_up": (Key(0, OUT, OUT_LOW), Key(2, OUT_LOW, OUT_LOW), Key(3, OUT, OUT_HIGH), Key(4, **OPEN), Key(6, **OPEN), Key(7, **GUARD)),
    "spot_dodge": (Key(0, BACK_LOW, OUT_LOW), Key(1, BACK, OUT_HIGH), Key(2, BACK, OUT_HIGH), Key(4, (112, 62), (110, 64))),
    "grab": (Key(0, COCKED, OUT_LOW, STAND), Key(1, OUT, OUT_HIGH, STEP), Key(3, OUT_LOW, OUT, STEP), Key(7, feet=STAND, **GUARD)), "pummel": (Key(0, COCKED, OUT, STEP), Key(1, OUT, OUT, STEP), Key(2, OUT_LOW, OUT, STEP), Key(3, COCKED, OUT, STEP)),
    "shield_raise": (Key(0), Key(1, **GUARD), Key(2, **GUARD)), "shield_release": (Key(0, **GUARD), Key(1)),
    "jab_3": (Key(0, BACK, OUT, STAND), Key(1, near=OPEN["near"], far=OUT, feet=STEP), Key(2, OUT_HIGH, OUT_LOW, STEP), Key(3, OUT_LOW, BACK_LOW, STEP), Key(4, (56, 44), BACK, STEP), Key(6, (56, 44), BACK, STEP), Key(11, feet=STAND, **GUARD)),
    "smash_forward": (Key(0, **GUARD), Key(1), Key(11), Key(12, **GUARD), Key(15, **GUARD)), "smash_up": (Key(0, **GUARD), Key(1), Key(10), Key(11, **GUARD), Key(13, **GUARD)),
    "smash_down": (Key(0, **GUARD), Key(1), Key(9), Key(10, **GUARD), Key(13, **GUARD)), "special": (Key(0, **GUARD), Key(1), Key(8), Key(9, **GUARD), Key(13, **GUARD)),
    **{row: (Key(0, feet=STAND, lean=6, dip=30, **GUARD),) for row in ("block", "shield_hit")}, "parry": (Key(0, OUT_HIGH, GUARD_FAR, STAND),),
}


def metadata():
    m = {k: v for k, v in deepcopy(V1.ACTOR_METADATA).items() if k != "sockets"}
    m["authoring_description"] = "Oiler at full power: his own head, head wrap and pixel shades on an enormous bare body, with a wide belt and ragged trousers."
    return dict(m, visual={"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_oiler_buff_v2/drawing.py"})


@lru_cache(maxsize=1)
def actor() -> Actor:
    return Actor(name=TARGET_NAME, figure=parts.figure, look=lambda f: drawing.OilerBuff(face=drawing.Face(**drawing.FACES[f])), motion=Reworked(TARGET_NAME, parts.Placed.HIPS, 688, lie=45, streams=oiler_v2.STREAMS, moves=MOVES, thick=THICK, placed=lambda view, pose: parts.Placed(drawing.OilerBuff(), view, pose)),
                 rows=V1.BASE_ROWS, metadata=metadata(), faces=oiler_v2.FACES, special={"transform": change.to_buff(oiler_v2.actor, actor)}, body=(-150, 150, 850), face_box=(-10, -70, 200, 220), frame=(440, 280), ground=250.0, portraits=oiler_v2.PORTRAITS)


ROWS = V1.BASE_ROWS


def render_frame(row, index, count): return actor().frame_of(row, index, count)
def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)


__all__ = ["ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
