"""Authored fighting-game pose library for GNU-ton's *D2* scholar.

The existing SVG is the only anatomy/art authority.  This file defines pose
VALUES in the shared humanoid semantic language: planted/airborne feet,
upper-arm and elbow directions, world-facing hand/quill direction, expressions,
and independent book/coat/wig controls.  It does not define combat rules,
hitboxes, invulnerability, or runtime state transitions.

Canvas +x is forward; angles are degrees in screen coordinates (y down).
Keep the boss clips in build_gnu_ton_scholar_villain_rig.py unchanged.
"""
from __future__ import annotations

import math

import build_gnu_ton_scholar_villain_rig as B

J = B.BODY.J
HX = B.BODY.rest_x


def ground(side: str, dx: float = 0, lift: float = 0, pitch: float = 0):
    return B.g(HX(side) + dx, lift, pitch)


def air(side: str, dx: float = 0, dy: float = 0, pitch: float = 0):
    return B.b(dx, dy, pitch)


#: The quill arm raised off the shoulder: the hand is at the height of the
#: nose. The attacks were authored from this arm, and a strike can go through
#: it. It is not a pose to hold: it covers the face.
RAISED = {"nu": -57, "ne": 24, "nw": -80}

# Duelist silhouette: planted asymmetric legs, the quill held as a foil in a
# low guard (the hand in front of the chest, below the chin, the point
# forward), book at the back hip.  Distinct from the boss's formal upright
# rest.  A pose that is held must not put the arm, the hand or the quill in
# front of the face.
STANCE = {
    **B.REST,
    "y": 7, "lean": 7, "head": -3,
    "nu": 48, "ne": 96, "nw": -55,
    "fu": 124, "fe": 35, "fw": -83,
    "nf": ground("near", 10), "ff": ground("far", -12),
    "eye": "open", "mouth": "closed", "book": 1, "book_open": 0,
    "quill": 1, "stars": 0, "apple": 0,
}

# Flying pose: feet are carried by the body rather than being world-pinned.
FLIGHT = {
    **STANCE, "y": -24, "lean": 9, "head": -6,
    "nf": air("near", 8, -25, 12), "ff": air("far", -8, -28, -9),
    "nu": -28, "ne": 18, "nw": RAISED["nw"], "fu": 143, "fe": -8,
    "near_tail": 14, "far_tail": -12, "queue": 12,
}


def hold(pose: dict, *, sway=0, flutter=0, queue=0):
    return B.clip([(0.0, pose), (1.0, pose)], sway=sway, flutter=flutter, queue=queue)


def from_raised_arm(home: dict, *keys: dict) -> list:
    """The keys of a move, with the quill arm they were authored on.

    A key says only what changes, and the rest is carried forward. The moves
    were authored when the stance held the arm raised: a key that names one
    angle of the quill arm, in a move that starts in the stance, has the other
    angles of `RAISED` and not those of the low guard. An angle that an earlier
    key of the move named is carried forward as before.
    """
    if any(home[k] != STANCE[k] for k in RAISED):
        return list(keys)
    named: set = set()
    out = []
    for key in keys:
        fill = {}
        if any(k in key for k in RAISED):
            fill = {k: v for k, v in RAISED.items() if k not in named}
        named |= {k for k in RAISED if k in key or k in fill}
        out.append({**fill, **key})
    return out


def action(wind: dict, contact: dict, recover: dict | None = None, *,
           start: dict | None = None, end: dict | None = None,
           sway=2, flutter=3, queue=2):
    """Readable anticipation -> impact -> followthrough -> recovery arc.

    The move starts on ``start`` and ends on ``end`` (each the stance unless
    given; ``end`` is ``start`` unless given): a jump ends in the air, a
    knockdown on the floor, a getup on its feet.
    """
    home = dict(STANCE if start is None else start)
    last = home if end is None else dict(end)
    wind, contact, recover = from_raised_arm(home, wind, contact, recover or {})
    keys = [(0.0, home),
            (0.24, {**wind, "ease": "out"}),
            (0.48, {**contact, "ease": "in"}),
            (0.72, {**recover, "ease": "out"}),
            (1.0, last)]
    return B.clip(keys, sway=sway, flutter=flutter, queue=queue)


def transition(destination: dict, *, source: dict | None = None, sway=1):
    return B.clip([(0.0, STANCE if source is None else source),
                   (1.0, destination)], sway=sway)


def cycle_legs(kind: str):
    """Foot-contact-aware in-place run/walk, never translating an entire rig."""
    stride = {"walk": 20, "run": 30, "crouch_walk": 12}[kind]
    lift = {"walk": 12, "run": 20, "crouch_walk": 6}[kind]
    crouched = kind == "crouch_walk"
    fast = kind == "run"

    def draw(i: int, n: int, t: float):
        theta = math.tau * t
        pose = {
            **STANCE,
            "y": (22 if crouched else 8) + (3.0 if fast else 1.3) * math.sin(2 * theta),
            "lean": (18 if fast else 16 if crouched else 9) + 3 * math.sin(theta),
            "head": -3 + 2 * math.sin(theta + 0.4),
            "nu": STANCE["nu"] + (20 if fast else 12) * math.sin(theta + 0.4),
            # A heavy book is carried, not swung like an empty arm. The
            # forearm keeps the same absolute direction while the upper arm
            # absorbs the step. The cover's orientation is nearly constant.
            "fu": STANCE["fu"] + (7 if fast else 4) * math.sin(theta + .4),
            "fe": STANCE["fe"] + (7 if fast else 4) * math.sin(theta + .4),
            "fw": STANCE["fw"] + 2 * math.sin(theta),
            "near_tail": (16 if fast else 5) + 4 * math.sin(theta + .3),
            "far_tail": (10 if fast else 3) + 3 * math.sin(theta + .1),
        }
        # Back half of stride is grounded. Forward swing lifts the foot.
        for side, phase in (("near", 0), ("far", math.pi)):
            s = theta + phase
            dx = stride * math.cos(s)
            h = lift * max(0, math.sin(s))
            pose["nf" if side == "near" else "ff"] = ground(side, dx, h)
        return B.pose_channels(pose, t, sway=1.0, flutter=1.4, queue=1.0)

    return draw


CROUCH = {**STANCE, "y": 25, "lean": 19, "head": -8,
          "nu": 19, "ne": 58, "nw": RAISED["nw"], "fu": 133, "fe": 43,
          "nf": ground("near", 15), "ff": ground("far", -19)}
SHIELD = {**STANCE, "lean": 1, "nu": 112, "ne": 38, "nw": -8,
          # Hold the quill low and the book forward, with a bent elbow.
          "fu": 50, "fe": 41, "fw": -82, "eye": "angry",
          "book": 1, "quill": 1, "nf": ground("near", 12), "ff": ground("far", -14)}
GRAB = {**STANCE, "lean": 14, "nu": -9, "ne": -3, "nw": -20,
        "fu": 1, "fe": 0, "fw": -3, "quill": 0, "book": 0,
        "nf": ground("near", 18), "ff": ground("far", -15)}
PRONE = {**STANCE, "spin": -81, "y": 55, "x": 58, "head": -81,
         "nu": 126, "ne": -8, "nw": RAISED["nw"], "fu": -165, "fe": 14,
         "nf": air("near", -4, -5), "ff": air("far", -10, -6),
         "quill": 0, "book": 0, "eye": "shut", "mouth": "grit",
         **B.arm_depth(-43)}

CLIPS = {}
ROW_SPECS = {}


#: The rhythm of an attack, expressed as anticipation / contact / follow-
#: through fractions of the clip. The melee and Fluxion contact keys are
#: placed at the midpoint of the matching Active window in the Dec 5
#: `movesets/gnu_ton.ron` snapshot. Keep them synchronized when tuning
#: gameplay timings. The manually keyed specials below have their own beats.
#: Grab and generic getup/ledge rows retain their existing timing.
BEATS = {
    'jab': (0.11, 0.443, 0.64),
    'jab_2': (0.12, 0.443, 0.64),
    'jab_3': (0.17, 0.443, 0.65),
    'dash_attack': (0.1, 0.362, 0.6),
    'attack_side': (0.15, 0.384, 0.61),
    'attack_up': (0.13, 0.372, 0.6),
    'attack_down': (0.13, 0.361, 0.6),
    'smash_forward': (0.31, 0.477, 0.74),
    'smash_up': (0.3, 0.476, 0.73),
    'smash_down': (0.28, 0.452, 0.72),
    'air_neutral': (0.13, 0.422, 0.68),
    'air_forward': (0.2, 0.478, 0.68),
    'air_back': (0.15, 0.388, 0.59),
    'air_up': (0.13, 0.385, 0.63),
    'air_down': (0.12, 0.335, 0.58),
    'special_side': (0.29, 0.528, 0.72),
    "grab": (0.12, 0.34, 0.62),
    "grab_dash": (0.09, 0.20, 0.51),
    "pummel": (0.10, 0.30, 0.60),
    "getup_attack": (0.14, 0.34, 0.62),
    "ledge_attack": (0.14, 0.34, 0.62),
}
_ACTION_BEAT = (0.24, 0.48, 0.72)


def retimed(clip, beat):
    """``clip`` with its anticipation, contact and follow-through at ``beat``."""
    new = (0.0, *beat, 1.0)
    old = (0.0, *_ACTION_BEAT, 1.0)

    def warp(t: float) -> float:
        for k in range(4):
            if t <= new[k + 1]:
                span = new[k + 1] - new[k]
                u = (t - new[k]) / span if span > 0 else 1.0
                return old[k] + (old[k + 1] - old[k]) * u
        return 1.0

    return lambda i, n, t: clip(i, n, warp(t))


# A whole presentation clip uses one quill-arm depth stack, including its
# entry/exit frames. Do not key a depth offset through the book during a
# raise, guard hit or release. In the ordinary stance the two implements
# are separated, so switching to the normal attack stack is unobtrusive.
BOOK_PRESENTATION_ROWS = frozenset({
    "shield_raise", "shield_hold", "shield_hit", "shield_release", "parry",
    "special_neutral", "special_down",
})
BOOK_PRESENTATION_DEPTH = -31.5  # near arm 46.5..52.5, below far forearm 53


def book_presentation(clip):
    def draw(i, n, t):
        return {**clip(i, n, t), **B.arm_depth(BOOK_PRESENTATION_DEPTH)}
    return draw


def register(name: str, clip, frames=7, ms=75, loop=False):
    if name in CLIPS:
        raise ValueError(f"duplicate fighter clip: {name}")
    if name in BEATS:
        clip = retimed(clip, BEATS[name])
    if name in BOOK_PRESENTATION_ROWS:
        clip = book_presentation(clip)
    CLIPS[name] = clip
    ROW_SPECS[name] = (name, frames, ms, loop)


# Neutral, mobility and platform traversal -------------------------------------
register("idle", hold(STANCE, sway=1.5, flutter=2, queue=1), 10, 105, True)
register("idle_look_up", hold({**STANCE, "head": -19, "nw": -66}), 6, 105, True)
register("walk", cycle_legs("walk"), 8, 93, True)
register("run", cycle_legs("run"), 8, 67, True)
register("dash_startup", action({"y": 13, "lean": -9, "head": 8},
                                 {"x": 12, "lean": 35, "head": -3,
                                  "nu": 23, "fu": 177, "nf": ground("near", 18)},
                                 {"lean": 30}), 5, 55)
register("dash", action({"y": 8, "lean": 12},
                         {"x": 18, "lean": 36, "head": -15, "nu": 23,
                          "nf": ground("near", 31, 5), "ff": ground("far", -28, 5)},
                         {"lean": 23, "near_tail": 22}), 6, 65)
register("walk_stop", action({"lean": 17, "x": 6},
                              {"y": 8, "lean": -8, "nf": ground("near", 12),
                               "ff": ground("far", -16)},
                              {"y": 2, "lean": 2}), 6, 67)
register("turnaround", action({"x": 7, "lean": 24},
                               {"y": 15, "lean": -19, "head": 13,
                                "nu": 51, "ne": 42, "fu": -38, "fe": -10,
                                "nf": ground("near", -10, 4)},
                               {"lean": -7}), 6, 70)
register("crouch_start", transition(CROUCH), 5, 65)
register("crouch", hold(CROUCH, sway=1), 6, 100, True)
register("crouch_walk", cycle_legs("crouch_walk"), 8, 100, True)
register("crouch_end", transition(STANCE, source=CROUCH), 5, 65)
register("jump_squat", transition({**CROUCH, "y": 31, "head": -10,
                                  "near_tail": 8}), 5, 54)
register("jump", action({"y": 20, "lean": 0, "nf": ground("near", 10),
                         "ff": ground("far", -7)},
                        {**FLIGHT, "y": -35, "nu": -80, "fu": -125,
                         "nf": air("near", 15, -39), "ff": air("far", -9, -12)},
                        {**FLIGHT, "y": -28, "nu": -42},
                        start=STANCE, end=FLIGHT), 8, 77)
register("double_jump", action({**FLIGHT, "y": -27, "head": 10},
                               {**FLIGHT, "y": -51, "spin": 25, "head": 25,
                                "nf": air("near", 14, -38),
                                "ff": air("far", -9, -47), "nu": -113,
                                "fu": -92},
                               {**FLIGHT, "spin": 0, "y": -35},
                               start=FLIGHT, end=FLIGHT), 8, 72)
register("fall", hold({**FLIGHT, "y": -18, "lean": -8, "head": 5,
                        "nu": 12, "fu": 176, "queue": -6},
                       sway=3, flutter=5, queue=3), 8, 95, True)
register("fall_special", hold({**FLIGHT, "y": -22, "lean": 24,
                                "nu": 85, "fu": 120, "eye": "shut",
                                "mouth": "grit"}, flutter=4), 7, 87, True)
register("land", transition({**CROUCH, "y": 19}, source=FLIGHT), 6, 55)
register("land_hard", action({**FLIGHT, "y": -6, "lean": 30},
                              {**CROUCH, "y": 34, "lean": 36,
                               "nu": 70, "fu": 135, "mouth": "grit"},
                              CROUCH, start=FLIGHT), 8, 70)
register("land_recovery", transition(STANCE, source=CROUCH), 6, 75)
register("platform_drop", transition({**FLIGHT, "y": 12,
                                      "nu": 46, "fu": 157}, source=CROUCH), 6, 85)
register("wall_grab", hold({**FLIGHT, "y": -20, "lean": 20,
                             "nu": -40, "ne": 4, "fu": -110,
                             "nf": air("near", -4, -47),
                             "ff": air("far", -16, -30), "quill": 0}), 6, 100, True)
register("wall_jump", action({**FLIGHT, "y": -20, "lean": 30,
                              "nu": -65, "nf": air("near", -9, -38)},
                             {**FLIGHT, "y": -47, "x": -30, "lean": -20,
                              "nu": 112, "fu": 13, "head": -10},
                             {**FLIGHT, "y": -26, "x": -15},
                             start=FLIGHT, end=FLIGHT), 7, 67)
ledge = {**FLIGHT, "y": -22, "lean": 28, "head": -13,
         "nu": -46, "ne": -6, "fu": -97, "fe": -5,
         "nf": air("near", -7, -38), "ff": air("far", -2, -15),
         "quill": 0, "book": 0}
register("ledge_catch", transition(ledge, source=FLIGHT), 5, 58)
register("ledge_grab", hold(ledge, flutter=1, queue=2), 6, 115, True)
register("ledge_getup", action({**ledge, "y": -10, "nu": -44},
                                {**CROUCH, "y": 24, "nu": 34, "fu": 150},
                                {**CROUCH, "y": 12}, start=ledge), 7, 58)
register("ledge_roll", action({**ledge, "head": -15},
                               {**PRONE, "spin": -145, "head": -145, "y": 10,
                                "x": 16, "nf": air("near", -12, -18),
                                "ff": air("far", 8, -16)},
                               {**CROUCH, "x": 25}, start=ledge), 8, 45)
register("ledge_attack", action({**ledge, "y": 0, "head": -7},
                                 {**CROUCH, "nu": -15, "ne": -8,
                                  "nw": -8, "head": -9, "mouth": "grit"},
                                 CROUCH, start=ledge), 8, 44)
# The runtime also uses this explicit name for the timed ledge getup strike.
register("ledge_getup_attack", action({**ledge, "y": 0, "head": -7},
                                       {**CROUCH, "nu": -13, "ne": -8,
                                        "nw": -7, "head": -8, "mouth": "grit"},
                                       CROUCH, start=ledge), 8, 37)
register("ledge_jump", action({**ledge, "y": -12},
                               {**FLIGHT, "y": -45, "nu": -113, "fu": -99},
                               FLIGHT, start=ledge, end=FLIGHT), 7, 65)
register("ledge_drop", transition({**FLIGHT, "y": 15, "lean": -6},
                                  source=ledge), 6, 65)

# Defense -----------------------------------------------------------------------
register("shield_raise", transition(SHIELD), 5, 65)
register("shield_hold", hold(SHIELD, sway=1.5, flutter=1), 7, 105, True)
register("shield_hit", action({**SHIELD, "lean": -4},
                              {**SHIELD, "x": -10, "lean": -21,
                               "head": 18, "eye": "shut", "mouth": "grit"},
                              SHIELD, start=SHIELD, end=SHIELD), 6, 75)
register("shield_release", transition(STANCE, source=SHIELD), 5, 55)
register("parry", action({**SHIELD, "lean": 11},
                         {**SHIELD, "nu": -43, "ne": 65,
                          "fu": 36, "fe": 52, "fw": -72, "head": -13, "mouth": "smile"},
                         SHIELD), 6, 56)
register("spot_dodge", action({"y": 7, "lean": -9},
                              {**CROUCH, "y": 33, "lean": -17,
                               "nu": 77, "fu": 98, "eye": "shut",
                               "quill": 0}, CROUCH), 7, 57)
roll_start = {**CROUCH, "quill": 0, "book": 0}
register("roll", action(roll_start,
                        {**PRONE, "spin": 125, "head": 125, "x": 20,
                         "y": 32, "nf": air("near", 14, -16),
                         "ff": air("far", -7, -12)},
                        {**CROUCH, "x": 35, "y": 24}, start=roll_start), 8, 50)
register("roll_back", action(roll_start,
                             {**PRONE, "spin": -125, "head": -125, "x": 17,
                              "y": 33, "nf": air("near", 5, -18),
                              "ff": air("far", -9, -14)},
                             {**CROUCH, "x": -31, "y": 23}, start=roll_start), 8, 50)
register("air_dodge", action({**FLIGHT, "head": -15},
                             {**FLIGHT, "spin": -29, "head": -29,
                              "nu": 134, "fu": -17,
                              "nf": air("near", 20, -29),
                              "ff": air("far", -14, -23), "eye": "shut"},
                             FLIGHT, start=FLIGHT, end=FLIGHT), 7, 60)
# A floor tech catches the landing instead of lying in it: he lands low, the
# book hand slaps the floor, the quill swings back for balance, and he rises.
TOUCHDOWN = {**CROUCH, "y": 16, "lean": 22, "head": -6,
             "nu": 120, "ne": 20, "nw": 150, "fu": 70, "fe": 10,
             "nf": ground("near", 18), "ff": ground("far", -24, 4, 20),
             "eye": "angry", "mouth": "grit"}
TECH_BRACE = {**TOUCHDOWN, "y": 66, "lean": 62, "head": -10,
              "nu": 160, "ne": 8, "nw": 170, "fu": 88, "fe": -4, "fw": 0,
              "nf": ground("near", 34), "ff": ground("far", -40, 8, 50),
              "near_tail": 22, "far_tail": 14, "queue": 14}
register("tech", B.clip([(0.0, TOUCHDOWN),
                         (0.3, {**TECH_BRACE, "ease": "out"}),
                         (0.62, {**TECH_BRACE, "y": 44, "lean": 44,
                                 "head": -8, "fu": 84}),
                         (1.0, STANCE)], flutter=2, queue=2), 7, 60)

# Ground attacks: quill fencing, sweeping jacket and slammed Principia ------
register("jab", action({"lean": -5, "nu": -58, "ne": 62, "nw": -90,
                        "eye": "angry"},
                       {"lean": 17, "x": 9, "nu": 2, "ne": 0,
                        "nw": -15, "mouth": "grit", "nf": ground("near", 17)},
                       {"lean": 9, "nu": 12, "ne": 2}), 6, 49)
register("jab_2", action({"lean": 9, "nu": 31, "ne": 78},
                         {"lean": 20, "x": 12, "nu": -7, "ne": -11,
                          "nw": -7, "head": 4, "eye": "angry"},
                         {"nu": 21, "ne": 12}), 6, 49)
register("jab_3", action({"x": -6, "lean": -7, "nu": -70,
                         "ne": 54, "queue": -5},
                         {"x": 18, "lean": 34, "nu": -16,
                          "ne": -20, "nw": -4, "mouth": "open",
                          "nf": ground("near", 22), "near_tail": 23},
                         {"nu": 29, "ne": -4, "near_tail": 10}), 8, 54)
register("dash_attack", action({"x": -5, "y": 12, "lean": 29,
                               "nf": ground("near", 8)},
                              {"x": 31, "lean": 39, "nu": 5, "ne": -12,
                               "nw": -2, "fu": 118, "fe": 34, "eye": "angry",
                               "nf": ground("near", 35),
                               "ff": ground("far", -28, 4)},
                              {"x": 25, "lean": 23, "near_tail": 24}), 8, 62)
register("attack_side", action({"x": -6, "nu": -87, "ne": 87,
                                "nw": -86, "lean": -7},
                               {"x": 12, "lean": 22, "nu": -16,
                                "ne": -15, "nw": 0, "head": -10,
                                "nf": ground("near", 20)},
                               {"lean": 18, "nu": 17,
                                "near_tail": 14}), 7, 62)
register("attack_up", action({"lean": 20, "y": 10,
                              "nu": 37, "ne": 86, "head": -23},
                             {"lean": -8, "y": -6, "nu": -102,
                              "ne": 0, "nw": -90, "head": -26,
                              "far_tail": -12, "mouth": "open"},
                             {"nu": -72, "ne": 10}), 7, 66)
register("attack_down", action({"y": 19, "lean": 17,
                                "nu": -60, "ne": 78},
                               {"y": 22, "lean": 32,
                                "nu": 48, "ne": -4, "nw": 37,
                                "head": 10, "nf": ground("near", 22),
                                "eye": "angry"}, CROUCH), 8, 61)
register("smash_charge", hold({**CROUCH, "y": 18, "lean": -10,
                               # The quill is drawn back at the ribs, as a
                               # foil before a thrust: the elbow is behind
                               # the back and the face is clear.
                               "nu": 150, "ne": 125, "nw": -25,
                               "head": -10, "mouth": "grit", "eye": "angry",
                               "near_tail": -7},
                              sway=3, flutter=5, queue=4), 8, 91, True)
register("smash_forward", action({"x": -14, "lean": -15,
                                  "nu": -133, "ne": 84, "nw": -79,
                                  "head": -12, "eye": "angry"},
                                 {"x": 23, "lean": 41,
                                  "nu": 2, "ne": -17, "nw": 0,
                                  "head": -5, "mouth": "open",
                                  "nf": ground("near", 30),
                                  "ff": ground("far", -24),
                                  "near_tail": 27},
                                 {"x": 16, "lean": 27, "nu": 25,
                                  "ne": -8}, flutter=6), 9, 63)
register("smash_up", action({**CROUCH, "nu": -35,
                             "ne": 106, "head": -15},
                            {"y": -17, "lean": -17,
                             "nu": -106, "ne": -2, "nw": -93,
                             "fu": 110, "fe": 42, "head": -30,
                             "mouth": "open", "near_tail": 28,
                             "ff": ground("far", -17)},
                            {"nu": -48, "lean": -10}, flutter=6), 9, 68)
register("smash_down", action({"lean": -12, "nu": -100,
                               "ne": 66, "y": 12},
                              {**CROUCH, "y": 28, "lean": 37,
                               "nu": 50, "ne": -8, "nw": 57,
                               "fu": 150, "fe": -7,
                               "nf": ground("near", 30),
                               "ff": ground("far", -29),
                               "mouth": "grit", "near_tail": 25},
                              {"y": 12, "lean": 15}, flutter=5), 9, 65)

# Aerials: all leg targets are body-relative; no planted feet in the air -----
register("air_neutral", action({**FLIGHT, "nu": -50, "fu": 166},
                               {**FLIGHT, "spin": 45, "head": 45,
                                "nu": 2, "ne": -24, "fu": -29, "fe": 14,
                                "nf": air("near", 24, -38),
                                "ff": air("far", -21, -16)},
                               {**FLIGHT, "spin": 0},
                               start=FLIGHT, end=FLIGHT), 8, 64)
register("air_forward", action({**FLIGHT, "nu": -81, "ne": 58},
                               {**FLIGHT, "nu": -2, "ne": -15,
                                "nw": 0, "lean": 29,
                                "nf": air("near", 27, -16),
                                "ff": air("far", -17, -32),
                                "eye": "angry"}, FLIGHT,
                               start=FLIGHT, end=FLIGHT), 8, 62)
register("air_back", action({**FLIGHT, "nu": 23, "fu": 115, "fe": 65, "fw": -78},
                            {**FLIGHT, "lean": -12, "fu": 145, "fe": -20,
                             "fw": -98, "nf": air("near", 17, -28),
                             "ff": air("far", -33, -30)}, FLIGHT,
                            start=FLIGHT, end=FLIGHT), 8, 64)
register("air_up", action({**FLIGHT, "head": -29,
                           "nu": -42, "ne": 86},
                          {**FLIGHT, "nu": -109, "ne": 0,
                           "nw": -91, "head": -32, "fu": 118, "fe": 45,
                           "near_tail": 22}, FLIGHT,
                          start=FLIGHT, end=FLIGHT), 8, 65)
register("air_down", action({**FLIGHT, "lean": 30,
                             "nu": 16, "ne": 72},
                            {**FLIGHT, "lean": 35,
                             "nu": 89, "ne": -9, "nw": 89,
                             "nf": air("near", 10, 27, 0),
                             "ff": air("far", -13, -48, 8),
                             "eye": "angry"}, FLIGHT,
                            start=FLIGHT, end=FLIGHT), 8, 67)
register("air_land", transition(CROUCH, source=FLIGHT), 5, 65)

# The existing executable specials, drawn to match the content timing.
# Opticks: consult the book, then present it at chest height. His quill is
# aimed outward like an optical pointer rather than flailing overhead.
OPTICKS_READ = {**STANCE, "book": 0, "book_open": 1,
                "fu": 58, "fe": 44, "fw": -88,
                "nu": 112, "ne": 38, "nw": -5,
                "head": 12, "mouth": "closed", "lean": 4}
OPTICKS_FLASH = {**OPTICKS_READ, "lean": -5, "head": -8,
                 "fu": 36, "fe": 15, "fw": -75,
                 "nu": 105, "ne": 38, "nw": -8,
                 "mouth": "open", "eye": "angry", "near_tail": 14}
register("special_neutral", B.clip([
    (0.0, STANCE), (0.16, OPTICKS_READ),
    (0.32, {**OPTICKS_READ, "head": -6}),
    (0.424, OPTICKS_FLASH), (0.515, OPTICKS_FLASH),
    (0.73, {**OPTICKS_READ, "head": -3}), (1.0, STANCE),
], flutter=3, queue=3), 13, 41)

# Fluxion: a low, loaded fencing pose, then one decisive forward thrust.
# The engine supplies the actual forward impulse, not the sprite.
register("special_side", action({"x": -7, "lean": -9, "y": 12,
                                  "nu": 128, "ne": 126, "nw": -15,
                                  "fu": 123, "fe": -22,
                                  "nf": ground("near", 13),
                                  "ff": ground("far", -25)},
                                 {"x": 9, "lean": 35, "nu": 0,
                                  "ne": -5, "nw": -4, "head": -7,
                                  "mouth": "grit", "eye": "angry",
                                  "nf": ground("near", 30),
                                  "ff": ground("far", -28),
                                  "near_tail": 27},
                                 {"x": 6, "lean": 21, "nu": 21,
                                  "ne": 25, "nw": -12}), 13, 41)

# Action at a distance: at 0.198 s the real portal opens UNDER him. The
# gesture points down as it opens, then he stretches for the exit above.
# Keep the book closed and the arms clear of the face. No fake rise of the
# root; the actual portal transit is owned by the engine.
PORTAL_AIM = {**CROUCH, "y": 18, "lean": 12, "head": 12,
              "nu": 60, "ne": 5, "nw": 90, "fu": 135,
              "mouth": "grit", "near_tail": -8}
PORTAL_EXIT = {**FLIGHT, "x": 0, "y": 0, "lean": -10, "head": -19,
               "nu": -45, "ne": 5, "nw": -70,
               "fu": 110, "fe": 12, "fw": -80,
               "nf": air("near", 10, -8), "ff": air("far", -9, -20),
               "mouth": "open", "near_tail": 20, "queue": 14}
register("special_up", B.clip([
    (0.0, STANCE), (0.14, PORTAL_AIM), (0.237, PORTAL_AIM),
    (0.35, PORTAL_EXIT), (0.48, PORTAL_EXIT),
    (0.76, {**PORTAL_EXIT, "nu": 16, "ne": 50, "head": 0}),
    (1.0, STANCE),
], flutter=4, queue=3), 19, 56)

# Third Law: the counter is armed at the beginning of the move. Put the
# book in front at once, and follow the actual low riposte window (0.18-
# 0.297 s) with the quill. Don't depict a guard only after the window ends.
LAW_GUARD = {**SHIELD, "book": 1, "book_open": 0,
             "nu": 112, "ne": 38, "nw": -8,
             "fu": 50, "fe": 41, "fw": -82,
             "head": -3, "lean": -8, "mouth": "closed"}
LAW_REPLY = {**CROUCH, "book": 1, "book_open": 0,
             "nu": 45, "ne": -3, "nw": 48, "fu": 128,
             "fe": 34, "fw": -85,
             "lean": 23, "head": 6, "mouth": "grit", "near_tail": 16}
register("special_down", B.clip([
    (0.0, LAW_GUARD), (0.28, LAW_GUARD),
    (0.408, LAW_REPLY), (0.508, LAW_REPLY),
    (0.74, {**STANCE, "lean": 5, "head": 0}), (1.0, STANCE),
], flutter=3, queue=2), 15, 39)

# Universal gravitation is a committed dive, distinct from the brief
# down-air poke. The movement controller owns the 1250-unit/s impulse.
DIVE_LOAD = {**FLIGHT, "x": 0, "y": 0, "lean": -8, "head": 17,
             "nu": -24, "ne": 83, "nw": -90, "fu": 112,
             "fe": 33, "fw": -85, "nf": air("near", 8, -37),
             "ff": air("far", -9, -31), "eye": "angry"}
DIVE = {**FLIGHT, "x": 0, "y": 0, "lean": 6, "head": 15,
        "nu": 77, "ne": 0, "nw": 90, "fu": 124, "fe": 50,
        "fw": -90, "nf": air("near", 7, 10, 12),
        "ff": air("far", -7, 2, -6), "eye": "angry", "mouth": "grit",
        "near_tail": 33, "far_tail": -33, "queue": -27}
register("special_air_down", B.clip([
    (0.0, FLIGHT), (0.18, DIVE_LOAD), (0.25, DIVE),
    (0.458, DIVE), (0.70, DIVE), (1.0, FLIGHT),
], flutter=3, queue=2), 13, 33)

# Grabs / throws ---------------------------------------------------------------
register("grab", action({"lean": -8, "quill": 0, "book": 0,
                         "nu": -39, "ne": 74},
                        GRAB, {"lean": 5, "nu": 27, "ne": 11},
                        sway=1), 7, 68)
register("grab_dash", action(
    {**GRAB, "lean": 10, "nu": 104, "ne": 28, "fu": 24, "fe": -46,
     "nf": air("near", 5, -9, -14), "ff": ground("far", -10)},
    {**GRAB, "lean": 26, "x": 9, "y": 7, "nu": 9, "ne": -5, "fu": -15,
     "nf": ground("near", 31), "ff": ground("far", -25), "queue": 20},
    {**GRAB, "lean": 16, "x": 6, "y": 6, "nu": 29, "ne": -12,
     "ff": air("far", -13, -6, 21), "queue": 8},
    sway=1, flutter=5), 11, 44)
register("grab_hold", hold({**GRAB, "nu": 17, "ne": 40,
                            "fu": 24, "fe": 30}, sway=1), 7, 110, True)
register("pummel", action({**GRAB, "x": -5, "nu": -55, "ne": 95},
                          {**GRAB, "x": 9, "lean": 27,
                           "nu": -6, "ne": -18, "mouth": "grit"},
                          GRAB, start=GRAB, end=GRAB), 6, 55)
register("grab_release", transition(STANCE, source=GRAB), 5, 67)
register("throw_forward", action({**GRAB, "lean": -15,
                                  "nu": 28, "ne": 60},
                                 {**GRAB, "x": 19, "lean": 43,
                                  "nu": -18, "ne": -16, "fu": 4,
                                  "fe": -9, "mouth": "open",
                                  "nf": ground("near", 23)},
                                 {"lean": 20}, start=GRAB), 8, 65)
register("throw_back", action({**GRAB, "lean": 24},
                              {**GRAB, "x": -18, "lean": -34,
                               "nu": 150, "ne": -14, "fu": -152,
                               "fe": -6, "head": -12,
                               "ff": ground("far", -25)},
                              {"lean": -11}, start=GRAB), 8, 67)
register("throw_up", action({**GRAB, "y": 15,
                            "nu": 30, "ne": 80},
                           {**GRAB, "y": -15, "lean": -8,
                            "nu": -114, "ne": -5, "fu": -100,
                            "fe": 0, "head": -30,
                            "mouth": "open"},
                           {"y": -4, "nu": -60}, start=GRAB), 8, 65)
register("throw_down", action({**GRAB, "lean": -13,
                               "nu": -85, "ne": 70},
                              {**CROUCH, "quill": 0, "book": 0,
                               "y": 30, "lean": 35, "nu": 65,
                               "ne": -8, "fu": 112,
                               "mouth": "grit", "eye": "angry"},
                              CROUCH, start=GRAB), 8, 65)
register("grabbed", hold({**STANCE, "quill": 0, "book": 0,
                          "lean": -13, "nu": 60, "ne": 36,
                          "fu": 119, "fe": 33, "eye": "surprised",
                          "mouth": "open"}, flutter=2), 6, 120, True)
register("grab_escape", action({"lean": -17, "nu": 41, "ne": 51,
                                "quill": 0, "book": 0},
                               {"lean": 27, "nu": -20, "ne": -30,
                                "fu": 154, "fe": -20, "head": 17,
                                "mouth": "grit"},
                               {"lean": 8}), 7, 59)

# Damage, death, presentation ---------------------------------------------------
register("hit", B.HIT, 6, 80)
register("hit_heavy", action({"x": 5, "lean": 10},
                             {"x": -16, "lean": -30, "head": -24,
                              "nu": 83, "ne": -8, "fu": 140,
                              "eye": "shut", "mouth": "open",
                              "quill": 0, "book": 0},
                             {"x": -9, "lean": -16}), 8, 80)
# Ends on the stance, as the duel's ``special_up`` above.
register("launch", action({"x": -7, "y": 5, "lean": -11},
                          {**FLIGHT, "y": -60, "x": -28,
                           "spin": -43, "head": -43,
                           "nf": air("near", 8, -22),
                           "ff": air("far", -12, -19),
                           "quill": 0, "book": 0,
                           "eye": "shut", "mouth": "open"},
                          {**FLIGHT, "y": -34, "spin": -18,
                           "head": -18, "quill": 0, "book": 0}), 8, 62)


def _tumble_keys(frames: int = 8) -> list:
    """Tumbling in the air: a whole turn about the middle of the torso, in
    place, the limbs flung out and carried round with the body. (The boss's
    tumble falls off the gnu, 170 units down: on a fighter it drew him far
    below his body.)"""
    keys = []
    for i in range(frames + 1):
        turn = -360.0 * i / frames
        keys.append((i / frames, {
            **FLIGHT, "quill": 0, "book": 0, "spin": turn, "spin_about": 55, "y": -20,
            "head": turn - 10, "lean": 10,
            "nu": turn - 60, "ne": 30, "nw": turn - 90, "fu": turn - 140, "fe": 20,
            "nf": air("near", 30, -40, 20), "ff": air("far", -24, -10, -10),
            "near_tail": 20, "far_tail": -18, "queue": 14,
            "eye": "shut", "mouth": "open", "ease": "lin"}))
    return keys


register("tumble", B.clip(_tumble_keys(), flutter=3, queue=3), 8, 70)
register("knockdown", action({"x": -13, "lean": -25,
                              "quill": 0, "book": 0},
                             {**PRONE, "y": 44, "spin": -69,
                              "head": -69},
                             PRONE, end=PRONE), 8, 75)
register("prone", hold(PRONE), 6, 140, True)
register("prone_damage", action(PRONE,
                                 {**PRONE, "head": -63, "spin": -71,
                                  "eye": "shut", "mouth": "open"},
                                 PRONE, start=PRONE, end=PRONE), 5, 95)
register("getup_attack", action({**PRONE, "y": 32},
                                {**CROUCH, "y": 21, "nu": -8,
                                 "ne": -9, "nw": -4,
                                 "quill": 1, "book": 0},
                                CROUCH, start=PRONE, end=STANCE), 8, 62)
register("getup_roll", action({**PRONE, "x": 34},
                              {**PRONE, "spin": -175, "head": -175,
                               "x": 45, "y": 22},
                              {**CROUCH, "x": 55}, start=PRONE, end=STANCE), 8, 55)
register("getup", action({**PRONE, "y": 37},
                         {**CROUCH, "y": 26, "nu": 68,
                          "fu": 118, "head": -4,
                          "quill": 0, "book": 0},
                         CROUCH, start=PRONE, end=STANCE), 8, 67)
register("dizzy", B.DAZED, 8, 120, True)
register("death", B.DEATH, 10, 105)
# Item-adjacent poses carry no item logic: sockets and inventory semantics
# remain owned by the future game-side fighter integration.
register("item_hold", hold({**STANCE, "nu": 3, "ne": 63,
                             "nw": -88, "quill": 0, "book": 0}), 6, 110, True)
register("item_pickup", action({**CROUCH, "y": 20, "quill": 0,
                                "book": 0, "nu": 63, "ne": -10},
                               {**CROUCH, "y": 33, "lean": 40,
                                "nu": 76, "ne": 0, "quill": 0,
                                "book": 0},
                               {"nu": 17, "ne": 55}), 7, 70)
register("item_throw", action({"nu": 27, "ne": 88,
                               "quill": 0, "book": 0},
                              {"nu": -12, "ne": -18,
                               "nw": -5, "x": 13, "lean": 22,
                               "quill": 0, "book": 0},
                              {"nu": 31, "ne": -5}), 8, 70)
register("item_drop", action({"nu": 35, "ne": 50,
                              "quill": 0, "book": 0},
                             {"nu": 99, "ne": 0,
                              "quill": 0, "book": 0},
                             {"nu": 60}), 6, 70)
register("item_swing", action({"nu": -104, "ne": 94,
                               "quill": 0, "book": 0},
                              {"nu": 0, "ne": -12, "nw": -5,
                               "x": 12, "quill": 0, "book": 0},
                              {"nu": 33, "ne": 0}), 8, 65)


def _teeter_keys(frames: int = 8) -> list:
    """Off balance at an edge: leaning out over it from the hips, the front
    heel up, the arms windmilling against the fall. The quill arm circles
    ahead of the face, the book arm behind the body."""
    keys = []
    for i in range(frames + 1):
        turn = math.tau * i / frames
        keys.append((i / frames, {
            **STANCE, "lean": 26 + 6 * math.sin(turn), "head": 8 + 4 * math.sin(turn),
            "x": -4, "y": 4,
            "nu": 5 + 50 * math.cos(turn), "ne": 30 + 30 * math.sin(turn),
            "nw": -30 + 40 * math.cos(turn),
            "fu": -115 - 55 * math.cos(turn), "fe": 20,
            "nf": ground("near", 24, 4, -24), "ff": ground("far", -14),
            "near_tail": 10 * math.sin(turn), "far_tail": -8,
            "eye": "surprised", "mouth": "open", "ease": "lin"}))
    return keys


register("teeter", B.clip(_teeter_keys(), sway=2.5, flutter=3), 8, 90, True)
register("taunt", action({"lean": -12, "nu": -34, "ne": 47,
                          "mouth": "smile"},
                         {"lean": 4, "nu": -42, "ne": 8,
                          "nw": -90, "fu": -108, "fe": -5,
                          "head": -9, "mouth": "smile",
                          "near_tail": 10},
                         {"nu": -32, "mouth": "smile"}), 10, 95)
register("entrance", action({**STANCE, "spin": -39, "head": -39,
                            "x": -14, "quill": 0, "book": 0},
                           {**STANCE, "spin": 0, "head": -8,
                            "nu": -42, "ne": 10, "nw": -90,
                            "quill": 1, "book": 1, "mouth": "smile"},
                           {"nu": -30, "head": -3}), 9, 90)
register("victory_hold", hold({**STANCE, "nu": -40, "ne": 10,
                               "nw": -90, "fu": -91, "fe": 0,
                               "head": -11, "mouth": "smile",
                               "near_tail": 10}, sway=3, flutter=4), 10, 110, True)
register("loss", hold({**CROUCH, "y": 35, "lean": -28,
                       "head": 26, "nu": 97, "fu": 82,
                       "quill": 0, "book": 0,
                       "eye": "shut", "mouth": "wavy"}), 8, 110, True)

# Reactions: the Smash reaction vocabulary --------------------------------------
# A hit comes from the front, so the body goes back (x < 0). A recoil ENDS on
# its settled pose: the game holds a clip's last frame for the hitstun. A
# launch holds its flight shape, the loose limbs trailing opposite the travel.
# The grounded rows are planted on the floor after the solve (`PLANTED`).
register("hit_high", B.clip([
    (0.0, STANCE),
    # The head snaps back, the chest follows, the arms fly out.
    (0.25, {"x": -12, "y": 4, "lean": -28, "head": -40,
            "nu": -30, "ne": 10, "nw": -60, "fu": 165, "fe": -10,
            "nf": ground("near", 16), "ff": ground("far", -26, 2, 10),
            "eye": "shut", "mouth": "open", "near_tail": 14, "queue": -16,
            "ease": "out"}),
    (1.0, {"x": -8, "y": 4, "lean": -16, "head": -24,
           "nu": 25, "ne": 30, "nw": -50, "fu": 160, "fe": 0,
           "eye": "shut", "mouth": "grit", "near_tail": 8, "queue": -8}),
], flutter=2, queue=2), 5, 50)
register("hit_mid", B.clip([
    (0.0, STANCE),
    # Doubled over the blow: hips pushed back, knees giving, arms folding in.
    (0.25, {"x": -16, "y": 22, "lean": 44, "head": 26,
            "nu": 100, "ne": 75, "nw": 160, "fu": 95, "fe": 45,
            "nf": ground("near", 12), "ff": ground("far", -28),
            "eye": "shut", "mouth": "open", "near_tail": 26, "far_tail": 16,
            "queue": 10, "ease": "out"}),
    (1.0, {"x": -12, "y": 15, "lean": 32, "head": 16,
           "nu": 90, "ne": 65, "nw": 150, "fu": 95, "fe": 40,
           "eye": "shut", "mouth": "grit", "near_tail": 16, "far_tail": 10,
           "queue": 6}),
], flutter=2, queue=2), 5, 50)
register("hit_low", B.clip([
    (0.0, STANCE),
    # The legs are taken: the front foot knocked back and up, the body
    # pitching forward over it, the arms thrown out for balance.
    (0.25, {"x": -6, "y": 10, "lean": 34, "head": -14,
            "nu": -45, "ne": -35, "nw": -50, "fu": -150, "fe": 5,
            "nf": ground("near", -72, 52, -70), "ff": ground("far", 2),
            "eye": "surprised", "mouth": "open", "near_tail": -10,
            "ease": "out"}),
    (1.0, {"x": -4, "y": 8, "lean": 26, "head": -8,
           "nu": -38, "ne": -30, "nw": -45, "fu": -165, "fe": 10,
           "nf": ground("near", -52, 34, -50),
           "eye": "surprised", "mouth": "grit", "near_tail": -6}),
], flutter=2, queue=2), 5, 50)
register("hit_air", B.clip([
    (0.0, FLIGHT),
    # Curled around the blow in the air, knees up, then opening part way.
    (0.25, {**FLIGHT, "x": -12, "lean": 36, "head": 24,
            "nu": 85, "ne": 80, "nw": 150, "fu": 75, "fe": 70,
            "nf": air("near", 26, -48, 20), "ff": air("far", 16, -44, 20),
            "eye": "shut", "mouth": "open", "near_tail": 24, "far_tail": 18,
            "ease": "out"}),
    (1.0, {**FLIGHT, "x": -8, "lean": 18, "head": 10,
           "nu": 60, "ne": 40, "nw": 100, "fu": 110, "fe": 30,
           "nf": air("near", 16, -34, 10), "ff": air("far", 2, -30, 6),
           "eye": "shut", "mouth": "grit", "near_tail": 14, "far_tail": 8}),
], flutter=3, queue=3), 5, 50)

LAUNCH_HIT = {**STANCE, "x": -4, "y": 4, "lean": 24, "head": 16,
              "nu": 80, "ne": 50, "nw": 140, "fu": 110, "fe": 30,
              "eye": "shut", "mouth": "open"}
UP = {**FLIGHT, "x": 30, "y": -30, "spin": -16, "lean": -22, "head": -60,
      # Thrown upward: arched back, head thrown back, the arms flung up and
      # back over it, the legs hanging long below.
      "nu": -145, "ne": 10, "nw": -150, "fu": -150, "fe": 10,
      "nf": air("near", 10, 6, 30), "ff": air("far", -4, 10, 20),
      "near_tail": 28, "far_tail": -26, "queue": 22,
      "eye": "shut", "mouth": "open"}
register("launch_up", B.clip([
    (0.0, LAUNCH_HIT),
    (0.3, {**UP, "ease": "out"}),
    (1.0, {**UP, "spin": -20, "lean": -26, "head": -66, "nu": -150, "fu": -154}),
], flutter=4, queue=3), 7, 64)
SIDE = {**FLIGHT, "x": -24, "y": -26, "spin": 8, "lean": 52, "head": 44,
        # Thrown back along the ground: the hips lead, the body jackknifes
        # round them, the arms and legs trailing forward toward the hit.
        "nu": 12, "ne": 8, "nw": 15, "fu": 70, "fe": 10,
        "nf": air("near", 95, -84, 40), "ff": air("far", 92, -70, 30),
        "near_tail": 36, "far_tail": 26, "queue": 24,
        "eye": "shut", "mouth": "open"}
register("launch_horizontal", B.clip([
    (0.0, LAUNCH_HIT),
    (0.3, {**SIDE, "ease": "out"}),
    (1.0, {**SIDE, "x": -26, "lean": 56, "nu": 8, "fu": 66}),
], flutter=4, queue=3), 7, 64)
DOWN = {**FLIGHT, "x": 6, "y": -20, "spin": 118, "spin_about": 80, "lean": 6,
        "head": 132,
        # Spiked: pitched head first at the floor, the limbs trailing above.
        "nu": -100, "ne": 10, "nw": -110, "fu": -70, "fe": 10,
        "nf": air("near", 4, 6, 10), "ff": air("far", -10, -8, -10),
        "near_tail": -30, "far_tail": 26, "queue": -20,
        "eye": "shut", "mouth": "open"}
register("launch_down", B.clip([
    (0.0, LAUNCH_HIT),
    (0.3, {**DOWN, "ease": "out"}),
    (1.0, {**DOWN, "spin": 124, "head": 138, "nu": -106, "fu": -76}),
], flutter=4, queue=3), 7, 64)


def _prone_keys(pose: dict, breathe: dict, frames: int = 8) -> list:
    """A body on the floor, breathing: ``breathe`` is each field's swing."""
    return [(i / frames, {**pose, **{k: pose[k] + v * math.sin(math.tau * i / frames)
                                     for k, v in breathe.items()}, "ease": "lin"})
            for i in range(frames + 1)]


#: On his back, head behind, chest up: one knee raised, the book arm flung
#: out over his head along the floor, the quill hand on his chest.
FACE_UP = {**PRONE, "lean": 4, "head": -84,
           "nu": 60, "ne": 120, "fu": 178, "fe": 6,
           "nf": air("near", 40, -78, 40), "ff": air("far", -6, -4),
           "eye": "shut", "mouth": "open"}
#: On his front, head forward, face to the floor: the quill arm reaching
#: ahead along the floor, the book arm folded under him.
FACE_DOWN = {**STANCE, "spin": 86, "x": -58, "y": 55, "lean": 2, "head": 96,
             "nu": 4, "ne": 2, "nw": -6, "fu": 110, "fe": 120,
             "nf": air("near", -2, -4, -20), "ff": air("far", -16, -30, -30),
             "quill": 1, "book": 0, "eye": "shut", "mouth": "grit",
             "near_tail": -20, "far_tail": -14}
register("prone_face_up", B.clip(_prone_keys(FACE_UP, {"lean": 2, "head": 1.5}),
                                 queue=1), 8, 104, True)
register("prone_face_down", B.clip(_prone_keys(FACE_DOWN, {"lean": 2, "head": 1.5}),
                                   queue=1), 8, 104, True)

register("run_stop", B.clip([
    (0.0, {**STANCE, "lean": 18, "head": -4,
           "nf": ground("near", 18), "ff": ground("far", -20, 6, 20)}),
    # The lead foot planted far ahead on its heel, the hips dropped low and
    # back, the trunk thrown back against the momentum, the arms flung ahead.
    (0.25, {"x": -6, "y": 24, "lean": -24, "head": -14,
            "nu": -15, "ne": 10, "nw": -10, "fu": 20, "fe": 20,
            "nf": ground("near", 50, 0, -24), "ff": ground("far", -32, 6, 34),
            "near_tail": 30, "far_tail": 20, "queue": 18,
            "eye": "angry", "mouth": "grit", "ease": "out"}),
    (0.55, {"x": -4, "y": 20, "lean": -20, "head": -10,
            "nu": -5, "fu": 30,
            "nf": ground("near", 46, 0, -20), "ff": ground("far", -28, 5, 30)}),
    (0.8, {"x": 0, "y": 8, "lean": -4, "head": -4, "nu": 30, "ne": 60,
           "fu": 80, "fe": 0, "near_tail": 8, "far_tail": 4, "queue": 4,
           "nf": ground("near", 24), "ff": ground("far", -20, 1, 8)}),
    (1.0, STANCE),
], flutter=3, queue=3), 6, 60)

register("tech_roll", B.clip([
    (0.0, TOUCHDOWN),
    # A tech that rolls out: the brace, then a roll along the floor.
    (0.2, {**TECH_BRACE, "ease": "out"}),
    (0.55, {**PRONE, "spin": 150, "head": 150, "x": 22, "y": 32,
            "nf": air("near", 14, -16), "ff": air("far", -7, -12),
            "quill": 1, "book": 1, "ease": "lin"}),
    (0.8, {**CROUCH, "x": 30, "y": 24}),
    (1.0, STANCE),
], flutter=3, queue=2), 8, 50)

#: The rows planted on the floor after the solve (``frame.plant`` = "each"):
#: the lowest paint of each frame is on the ground line.
#: The knockdown and the getups went through the floor (a body turned about
#: its hips puts its head below them) and are planted too.
PLANTED = ("grab_dash", "hit_high", "hit_mid", "hit_low", "prone_face_up", "prone_face_down",
           "run_stop", "tech", "tech_roll", "teeter",
           "knockdown", "getup", "getup_roll", "getup_attack")

ROWS = list(ROW_SPECS.values())
