"""Oiler, v2: the clean cartoon of ``_oiler_v2/drawing.py`` on the moves of v1.

The game places his magic by itself (``props/oiler_*_fx.py``), so this sheet has only his body. He is the same from both sides, so
the game mirrors him.
"""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache

from . import oiler as V1
from ._cast.target import Actor
from ._oiler_v2 import change, drawing, parts
from ._oiler_v2.moves import Key, Reworked

THICK = {(0, 330): 55, (0, 80): 62, (0, -75): 112}   # how thick his hips, chest and head are, in his own units
TARGET_NAME = "oiler_v2"
FACES = dict(knowing="calm", pleased="happy", delighted="happy", surprised="surprised", thinking="thinking", stern="determined", worried="worried", hurt="pained")
PORTRAITS = {"default": ("idle", "front", "calm", None, 150), "portrait": ("idle", "quarter", "calm", 0.0, 0), "talking": ("talk", "front", None, None, 100), "inspecting": ("idle", "quarter", "thinking", 0.0, 0),
             **{old: ("idle", "quarter", new, 0.0, 0) for old, new in FACES.items()}}
#: How far the air takes his coat and curls back in each move, in degrees, and how much they wave. Less than 0 is forward.
STREAMS = {"walk": (6, 3), "run": (30, 7), "dash": (38, 5), "dash_startup": (14, 4), "dash_attack": (34, 5), "skid": (-16, 6), "run_stop": (-10, 6), "land_hard": (0, 5), "jump": (8, 4), "double_jump": (14, 8), "fall": (16, 6), "air_dodge": (-14, 5),
           "air_neutral": (14, 8), "air_forward": (18, 6), "air_back": (-10, 6), "air_up": (12, 6), "air_down": (20, 6), "jab": (6, 3), "attack_side": (14, 5), "attack_up": (10, 6), "attack_down": (12, 5), "smash_forward": (24, 8),
           "smash_up": (12, 8), "smash_down": (14, 8), "special": (12, 5), "special_side": (18, 6), "special_up": (20, 8), "convergence": (12, 5), "throw_forward": (14, 5), "throw_back": (16, 6), "launch_horizontal": (-24, 6), "launch_up": (-8, 5),
           "launch": (-16, 6), "hit": (-8, 4), "hit_high": (-10, 4), "hit_mid": (-10, 4), "hit_air": (-14, 5), "tumble": (10, 6), "getup_attack": (12, 5)}

# ---- his arms in the moves that he does with them. An arm is (upper, lower) in degrees: 0 forward, 90 down, 180 back, -90 up
OUT, OUT_LOW, OUT_HIGH, TO_FLOOR = (7, -6), (38, 20), (-10, -30), (52, 36)       # a straight arm in front of him
BACK, BACK_LOW, BACK_HIGH = (162, -174), (126, 156), (-172, -140)                 # and behind him
UP, UP_BACK, UP_FRONT = (-84, -90), (-116, -104), (-62, -74)                     # and over his head. Up and back, the near arm leaves his face free
COCKED, TUCKED = (148, -8), (112, 14)                                            # the elbow is behind him and the fist at his ribs
GUARD_NEAR, GUARD_FAR = (52, -48), (58, -68)                                     # both fists are in front of his face, not on it
FLEX_NEAR, FLEX_FAR = (-164, -100), (-16, -80)
HANG_NEAR, HANG_FAR = (100, 84), (80, 84)
# where his feet are: (near, far) from the middle of his hips
STAND, STEP, LUNGE, SPLIT = (-51, 35), (-88, 74), (-140, 122), (-126, 112)
REST = dict(near=HANG_NEAR, far=HANG_FAR, feet=STAND, lean=0)
LEDGE = (-64, -66)                                                               # the far hand holds the edge over him. The near arm hangs, so his face is free
HOLD = dict(near=(106, 84), far=LEDGE)
GUARD = dict(near=GUARD_NEAR, far=GUARD_FAR, feet=STEP, lean=4, dip=34)
OPEN = dict(near=UP_BACK, far=UP_FRONT)                                          # both arms make a V
# his legs in the air: (near, far), each (thigh, shin)
STAR, NEEDLE, STAMP = ((124, 138), (50, 44)), ((112, 122), (98, 110)), ((90, 90), (-4, 104))
NEEDLE_ARMS = ((-106, -94), (-78, -90))
LEDGES = {
    "ledge_catch": (Key(0, BACK_LOW, LEDGE), Key(1, BACK_LOW, LEDGE), Key(3, **HOLD)), "ledge_grab": (Key(0, **HOLD), Key(2, (112, 92), LEDGE), Key(4, **HOLD)),
    "ledge_climb": (Key(0, **HOLD), Key(1, (62, 20), (-30, -50)), Key(2)), "ledge_getup": (Key(0, **HOLD), Key(1, TO_FLOOR, OUT_LOW), Key(2)), "ledge_roll": (Key(0, **HOLD), Key(1)),
    "ledge_jump": (Key(0, **HOLD), Key(1, BACK_LOW, OUT_LOW), Key(2, BACK_LOW, UP_FRONT), Key(3, BACK_LOW, OUT_HIGH), Key(4, BACK_LOW, OUT)),
}
#: What both forms do with their arms when they are hit, and when they throw over the back.
SHARED = {
    "hit_low": (Key(0, (98, 12), BACK), Key(3, (98, 12), BACK)), "meteor": (Key(0, BACK_HIGH, OUT_HIGH), Key(1, (-128, -118), (-84, -90)), Key(3, (-120, -108), (-78, -86))),
    "throw_back": (Key(0, OUT_LOW, OUT), Key(1, TO_FLOOR, OUT_LOW), Key(2, OUT_LOW, OUT), Key(3, OUT, OUT_HIGH), Key(4, (-146, -134), (-88, -98)), Key(5, (-178, -168), (-132, -146)), Key(6, (146, 132), (170, 150)), Key(7, (146, 132), (170, 150)), Key(8, (150, 140), (178, 160)), Key(9, HANG_NEAR, HANG_FAR)),
}
#: The strike of a row is at the same frames as in the kept motion, and it goes to the same side: the hit areas of the game are there.
MOVES = {
    **LEDGES, **SHARED,
    "grab_dash": (
        Key(0, BACK_LOW, GUARD_FAR, STEP, 10, 18),
        Key(2, OUT_LOW, OUT, SPLIT, 19, 34),
        Key(3, OUT, OUT_HIGH, LUNGE, 23, 40),
        Key(5, OUT_LOW, OUT, SPLIT, 18, 48),
        Key(7, TUCKED, GUARD_FAR, STEP, 9, 24),
        Key(11, **REST),
    ),
    "jab": (Key(0, COCKED, GUARD_FAR, STAND, -4), Key(1, OUT, TUCKED, STEP, 7), Key(3, OUT, TUCKED, STEP, 8), Key(5, OUT_LOW, TUCKED, STEP, 3), Key(7, **REST)),
    "attack_side": (Key(0, COCKED, OUT, STEP, -7), Key(1, OUT, BACK, LUNGE, 12), Key(3, OUT, BACK, LUNGE, 11), Key(5, OUT_LOW, BACK_LOW, STEP, 6), Key(7, **REST)),
    "attack_up": (Key(0, BACK_LOW, OUT_LOW, STEP, 8, 26), Key(1, BACK, OUT_HIGH, STEP, 0), Key(2, BACK_LOW, UP, STAND, -7), Key(3, BACK_LOW, UP, STAND, -8), Key(5, BACK_LOW, OUT_HIGH, STAND, -2), Key(7, **REST)),
    "attack_down": (Key(0, COCKED, OUT_LOW, STEP, 6, 20), Key(1, TO_FLOOR, BACK, LUNGE, 24, 56), Key(3, TO_FLOOR, BACK, LUNGE, 22, 52), Key(5, OUT_LOW, BACK_LOW, STEP, 10, 20), Key(7, **REST)),
    "dash_attack": (Key(0, COCKED, OUT_LOW), Key(1, OUT, BACK), Key(4, OUT, BACK), Key(6, OUT_LOW, BACK_LOW), Key(9, HANG_NEAR, HANG_FAR)),
    "smash_charge": (Key(0, BACK, OUT, SPLIT, -12, 14), Key(1, BACK_HIGH, OUT, SPLIT, -15, 20), Key(2, BACK, OUT, SPLIT, -12, 14), Key(3, BACK_HIGH, OUT, SPLIT, -15, 20), Key(4, BACK, OUT, SPLIT, -12, 14)),
    "smash_forward": (Key(0, BACK, OUT, SPLIT, -12, 14), Key(1, BACK_HIGH, OUT, SPLIT, -15, 20), Key(2, UP_BACK, OUT, SPLIT, -4), Key(3, OUT_HIGH, BACK_LOW, LUNGE, 10), Key(4, OUT, BACK, LUNGE, 18), Key(6, OUT, BACK, LUNGE, 15), Key(8, OUT_LOW, BACK_LOW, STEP, 5), Key(9, **REST)),
    "smash_up": (Key(0, BACK_LOW, OUT_LOW, STEP, 6, 40), Key(1, BACK, OUT, STEP, 0, 20), Key(3, feet=STEP, lean=-4, **OPEN), Key(4, UP_BACK, UP, STAND, -7), Key(6, feet=STEP, lean=-4, **OPEN), Key(8, BACK_LOW, OUT_LOW, STEP, 1), Key(9, **REST)),
    "smash_down": (Key(0, feet=STEP, lean=-4, **OPEN), Key(1, BACK, OUT, SPLIT, 2, 20), Key(2, BACK_LOW, TO_FLOOR, SPLIT, 6, 78), Key(4, BACK_LOW, TO_FLOOR, SPLIT, 6, 72), Key(7, BACK_LOW, OUT_LOW, STEP, 3, 20), Key(9, **REST)),
    "special": (Key(0, BACK_LOW, OUT_LOW, STEP, -4), Key(1, BACK, OUT, STEP, -7), Key(2, OUT_LOW, BACK_LOW, STEP, 4), Key(3, OUT, BACK, LUNGE, 11), Key(4, OUT_HIGH, BACK, LUNGE, 9), Key(6, OUT_LOW, BACK_LOW, STEP, 3), Key(7, **REST)),
    "special_side": (Key(0, COCKED, OUT, STEP, -7), Key(2, COCKED, OUT_HIGH, STEP, -9), Key(3, OUT_LOW, OUT, LUNGE, 6), Key(4, OUT, OUT_HIGH, LUNGE, 10), Key(6, OUT, OUT_HIGH, LUNGE, 7), Key(8, OUT_LOW, OUT_LOW, STEP, 3), Key(9, **REST)),
    "special_up": (Key(0, BACK_LOW, OUT_LOW), Key(1, BACK_LOW, OUT_HIGH), Key(2, BACK_LOW, UP), Key(3, BACK_LOW, UP), Key(4, **OPEN), Key(7, **OPEN), Key(8, BACK, OUT_HIGH), Key(11, BACK_HIGH, OUT_HIGH)),
    "special_down": (Key(0, COCKED, TUCKED), Key(4, COCKED, TUCKED), Key(6, BACK, OUT, SPLIT, 0, 10), Key(8, FLEX_NEAR, FLEX_FAR, SPLIT, -5), Key(9, FLEX_NEAR, FLEX_FAR, SPLIT, -6)),
    # three shapes in the air: a star, a needle, and a stamp with one knee high
    "air_neutral": (Key(0, HANG_NEAR, HANG_FAR), Key(1, BACK, OUT, legs=STAR), Key(4, BACK_HIGH, OUT_HIGH, legs=STAR), Key(5, BACK_LOW, OUT_LOW), Key(7, HANG_NEAR, HANG_FAR)),
    "air_forward": (Key(0, BACK_HIGH, OUT_HIGH), Key(1, UP_BACK, UP_FRONT), Key(2, OUT, OUT_HIGH), Key(3, OUT_LOW, OUT), Key(5, TO_FLOOR, OUT_LOW), Key(7, HANG_NEAR, HANG_FAR)),
    "air_back": (Key(0, HANG_NEAR, HANG_FAR), Key(1, OUT_LOW, OUT_LOW), Key(2, OUT, OUT_HIGH), Key(5, OUT_LOW, OUT), Key(7, HANG_NEAR, HANG_FAR)),
    "air_up": (Key(0, BACK_LOW, OUT_LOW), Key(1, *NEEDLE_ARMS, lean=4, legs=NEEDLE), Key(4, *NEEDLE_ARMS, lean=2, legs=NEEDLE), Key(5, BACK_HIGH, OUT_HIGH), Key(7, HANG_NEAR, HANG_FAR)),
    "air_down": (Key(0, HANG_NEAR, HANG_FAR), Key(1, BACK, OUT), Key(2, FLEX_NEAR, FLEX_FAR, legs=STAMP), Key(4, FLEX_NEAR, FLEX_FAR, legs=STAMP), Key(5, BACK, OUT), Key(7, HANG_NEAR, HANG_FAR)),
    "jump": (Key(0, BACK_LOW, OUT_LOW), Key(1, BACK_LOW, UP_FRONT), Key(3, BACK_LOW, OUT_HIGH), Key(5, BACK_LOW, OUT)),
    "double_jump": (Key(0, BACK_LOW, OUT_LOW), Key(1, BACK, UP_FRONT), Key(3, BACK, OUT_HIGH), Key(5, BACK_LOW, OUT)),
    "spot_dodge": (Key(0, BACK_LOW, OUT_LOW), Key(1, BACK, OUT_HIGH), Key(2, BACK, OUT_HIGH), Key(4, (112, 62), (110, 64))),
    "air_dodge": (Key(0), Key(1, (128, 40), (112, 30)), Key(3, (128, 40), (112, 30))),
    "throw_up": (Key(0, OUT, OUT_LOW), Key(1, OUT_LOW, OUT_LOW), Key(3, **OPEN), Key(4, **OPEN), Key(5, HANG_NEAR, HANG_FAR)),
    "shield_raise": (Key(0, **REST), Key(1, **GUARD), Key(2, **GUARD)), "block": (Key(0, **GUARD),), "shield_hit": (Key(0, **GUARD),), "shield_release": (Key(0, **GUARD), Key(2, **REST)),
}


def _buff():
    from .oiler_buff_v2 import actor
    return actor()


def metadata():
    m = {k: v for k, v in deepcopy(V1.ACTOR_METADATA).items() if k != "sockets"}
    return dict(m, visual={"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_oiler_v2/drawing.py"})


@lru_cache(maxsize=1)
def actor() -> Actor:
    return Actor(name=TARGET_NAME, figure=parts.figure, look=lambda f: drawing.Oiler(face=drawing.Face(**drawing.FACES[f])), motion=Reworked(TARGET_NAME, parts.Placed.HIPS, 693, streams=STREAMS, moves=MOVES, thick=THICK, placed=lambda view, pose: parts.Placed(drawing.Oiler(), view, pose)),
                 rows=V1.BASE_ROWS, metadata=metadata(), faces=FACES, special={"transform": change.to_thin(actor, _buff)}, ground_steps=True, sits=True, body=(-95, 95, 874), face_box=(0, -70, 200, 220), portraits=PORTRAITS)


ROWS = V1.BASE_ROWS


def render_frame(row, index, count): return actor().frame_of(row, index, count)
def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)


__all__ = ["ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
