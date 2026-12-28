"""The hero that a new game on the engine has when it has none of its own: a plain traveller in a hooded tunic.

The drawing is ``_starter_hero/drawing.py``: named measures, flat colours and one bold line. The rows are the ones that a small
platform game uses. All of them are key poses or cycles in this file. There is one view: the game mirrors the picture to face the other
way, and nothing on the hero needs a side of its own.
"""
from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache

from ._cast.rig import Pose
from ._cast.target import Actor
from ._starter_hero import drawing, parts

TARGET_NAME = "starter_hero"
TAU = 2 * math.pi
REST = ("rest", "rest")
FISTS = ("fist", "fist")
OPEN = ("open", "open")

# ---- cycles: a pose for each moment of a loop ------------------------------------------------------------------------------------


def breathe(t):
    s = math.sin(TAU * t)
    return Pose(lean=.6 * s, head=.8 * s, shrug=1.6 + 1.6 * s, scarf=4 * math.sin(TAU * t - 1), arms=((106 + 1.5 * s, 80 - 2 * s), (75 - 1.5 * s, 82 - 2 * s)), hands=REST)


def stride(t, step, knee, back):
    """A leg at ``t`` of its cycle: it is on the floor and goes back for the first half, and swings forward for the second."""
    s, up = math.cos(TAU * t), max(0.0, -math.sin(TAU * t))         # s: 1 is in front, -1 is behind. up: the leg is in the air
    return 90 - step * s - knee * .45 * up, 90 - step * s * .8 + knee * up + back * max(0.0, -s) * .4, back * max(0.0, -s) * (1 - up * .4) - 12 * max(0.0, s) * (1 - up)


def walk(t):
    s = math.cos(TAU * t)
    return Pose(lean=4, head=1.5 * math.cos(2 * TAU * t) - 2, scarf=5 + 6 * math.sin(2 * TAU * t), arms=((92 + 26 * s, 70 + 24 * s), (88 - 26 * s, 66 - 24 * s)), hands=REST,
                legs=(stride(t, 25, 44, 26), stride(t + .5, 25, 44, 26)))


def run(t):
    s = math.cos(TAU * t)
    return Pose(lean=15, head=-6, scarf=26 + 9 * math.sin(2 * TAU * t), arms=((96 + 56 * s, 14 + 44 * s), (84 - 56 * s, -4 - 44 * s)), hands=FISTS, lift=12 * abs(math.sin(TAU * t + .5)),
                legs=(stride(t, 44, 84, 46), stride(t + .5, 44, 84, 46)))


def drift(t):
    """Falling: the arms balance, the legs hang, and the hood is above the head."""
    s = math.sin(TAU * t)
    return Pose(lean=-3, head=4, scarf=58 + 10 * s, grounded=False, arms=((168 + 5 * s, 196 + 7 * s), (8 - 5 * s, -18 - 7 * s)), hands=OPEN, legs=((78, 112, 16), (52, 98, 10)))


def hang(t):
    """Both hands are on the edge, which is in front of the head. The body hangs from them and swings a little."""
    s = math.sin(TAU * t)
    return Pose(lean=2 + 1.2 * s, head=-14, scarf=-12 + 3 * s, grounded=False, root=(4, -12), drive=(58, -246), guide=(66, -246), elbow=1, hands=FISTS, legs=((96 + 2 * s, 112 + 3 * s, 30), (74 + 2 * s, 100 + 3 * s, 24)))


def cling(t):
    """A foot and both hands are on the wall in front."""
    s = math.sin(TAU * t)
    return Pose(lean=-5, head=-4, scarf=14 + 3 * s, grounded=False, root=(0, 0), drive=(62, -218 + s), guide=(64, -140 + s), elbow=1, hands=OPEN, legs=((84, 122, 16), (22, 108, -22)))


CYCLES = {"idle": (8, 130, breathe, "calm"), "walk": (8, 85, walk, "calm"), "run": (8, 60, run, "set"), "fall": (4, 110, drift, "lifted"),
          "ledge_grab": (4, 170, hang, "effort"), "wall_grab": (4, 170, cling, "set")}

#: The rows in which he is turned to a wall.
TURNED = ("ledge_grab", "wall_grab")

# ---- key poses -------------------------------------------------------------------------------------------------------------------

STAND = breathe(0.0)
SQUAT = Pose(lean=20, head=-10, scarf=8, root=(-4, 0), arms=((112, 52), (74, 34)), hands=REST, legs=((24, 142, 0), (14, 134, 0)))
DEEP = replace(SQUAT, lean=26, head=-14, arms=((120, 70), (30, 60)), scarf=-14)
PUSH = Pose(lean=7, head=-6, scarf=-26, arms=((118, 84), (-52, -72)), hands=FISTS, legs=((104, 122, 44), (44, 112, 16)))
RISE = Pose(lean=5, head=-6, scarf=-10, arms=((128, 96), (-40, -64)), hands=FISTS, legs=((98, 128, 34), (30, 104, 12)))
TOP = Pose(lean=1, head=0, scarf=30, arms=((150, 150), (10, -20)), hands=OPEN, legs=((84, 122, 22), (42, 104, 12)))
WIND = Pose(lean=-9, head=6, scarf=8, arms=((-128, -168), (62, 10)), hands=("fist", "fist"), tool="sword", angle=-168, legs=((100, 112, 0), (70, 84, 0)))
CUT = Pose(lean=13, head=-5, scarf=26, root=(18, 0), arms=((6, 2), (128, 100)), hands=("fist", "fist"), tool="sword", angle=8, legs=((118, 128, 24), (52, 92, 0)))
THROUGH = Pose(lean=17, head=-8, scarf=20, root=(20, 0), arms=((62, 74), (140, 112)), hands=("fist", "fist"), tool="sword", angle=66, legs=((118, 128, 24), (52, 92, 0)))
STRUCK = Pose(lean=-19, head=-10, scarf=-34, root=(-14, 0), arms=((38, -8), (14, -34)), hands=OPEN, legs=((106, 112, 0), (60, 82, -14)))
KNEEL = Pose(lean=-4, head=14, scarf=-10, arms=((100, 88), (76, 70)), hands=REST, legs=((40, 172, 60), (18, 128, 0)))
TILT = Pose(lean=-48, head=2, scarf=-30, root=(-40, 0), arms=((118, 92), (64, 50)), hands=REST, legs=((28, 96, -10), (14, 74, -18)))
FLAT = Pose(lean=-90, head=0, scarf=-26, root=(-6, 116), grounded=False, arms=((176, 172), (8, 4)), hands=REST, legs=((2, 6, -78), (-6, 2, -72)))

#: row: (frames, ms, loop, keys). A key is (time, pose, face).
KEYS = {
    "jump": (4, 70, False, [(0, PUSH, "effort"), (.4, RISE, "set"), (1, TOP, "lifted")]),
    "land_recovery": (4, 55, False, [(0, DEEP, "effort"), (.35, SQUAT, "set"), (1, STAND, "calm")]),
    "slash": (8, 42, False, [(0, replace(STAND, tool="sword", angle=-60, arms=((40, -30), STAND.arms[1])), "set"), (.2, WIND, "set"), (.36, WIND, "effort"), (.56, CUT, "effort"), (.72, THROUGH, "effort"), (.82, THROUGH, "set"),
                             (1, replace(STAND, tool="sword", angle=40, arms=((74, 50), STAND.arms[1])), "calm")]),
    "hit": (4, 70, False, [(0, STRUCK, "hurt"), (.45, replace(STRUCK, lean=-13, scarf=8), "hurt"), (1, STAND, "set")]),
    "death": (10, 85, False, [(0, STRUCK, "hurt"), (.3, KNEEL, "hurt"), (.5, KNEEL, "out"), (.72, TILT, "out"), (.88, FLAT, "out"), (1, FLAT, "out")]),
    "crouch": (3, 60, False, [(0, replace(SQUAT, legs=((58, 118, 0), (50, 112, 0)), lean=11), "calm"), (.6, SQUAT, "calm"), (1, SQUAT, "calm")]),
}
#: The moments of ``slash`` in which the blade leaves a path, with where that path starts, in degrees.
SMEAR = (.4, .74)


def mix(a, b, k):
    """The pose between two that both say where each limb is."""
    turn = lambda x, y: x + ((y - x + 180) % 360 - 180) * k; line = lambda x, y: x + (y - x) * k
    limbs = lambda p, q: tuple(tuple(map(turn, x, y)) for x, y in zip(p, q)); near = a if k < .5 else b
    return replace(near, lean=line(a.lean, b.lean), head=line(a.head, b.head), shrug=line(a.shrug, b.shrug), scarf=line(a.scarf, b.scarf), root=tuple(map(line, a.root, b.root)),
                   angle=line(a.angle, b.angle), arms=limbs(a.arms, b.arms), legs=limbs(a.legs, b.legs), grounded=a.grounded and b.grounded)


def standing_legs(pose):
    """A pose with no legs of its own stands: say so in angles, so that ``mix`` can turn them."""
    if pose.legs != (None, None): return pose
    way = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    return replace(pose, legs=tuple((way(J["hip"], J["knee"]), way(J["knee"], J["ankle"]), 0) for J in drawing.VIEWS["quarter"]["legs"]))


class Motion:
    """The rows, in the form that ``Actor`` reads."""
    data = {"clips": {**{r: dict(loop=True) for r in CYCLES}, **{r: dict(loop=k[2]) for r, k in KEYS.items()}}}

    def at(self, row, t):
        if row in CYCLES: _, _, pose, face = CYCLES[row]; return pose(t), "side" if row in TURNED else "quarter", face
        keys = KEYS[row][3]
        for (t0, a, fa), (t1, b, fb) in zip(keys, keys[1:]):
            if t <= t1 + 1e-9:
                k = (t - t0) / (t1 - t0); k = k * k * (3 - 2 * k); return mix(standing_legs(a), standing_legs(b), k), "quarter", fa if k < .5 else fb
        return keys[-1][1], "quarter", keys[-1][2]


def look(face): return drawing.Hero(face=drawing.Face(**drawing.FACES[face]))


def figure(who, view, pose):
    """The sword leaves the scabbard when it is in his hand."""
    return parts.figure(replace(who, sheathed=pose.tool is None), view, pose)


def swing(actor, t):
    """One frame of the slash, with the path that the blade has made."""
    pose, _, face = actor.motion.at("slash", t); sweep = None
    if SMEAR[0] <= t <= SMEAR[1]:
        start = actor.motion.at("slash", max(.36, t - .16))[0].angle
        if pose.angle - start > 12: sweep = max(start, pose.angle - drawing.SMEAR), pose.angle
    who = replace(look(face), sheathed=False)
    return [(*parts.figure(who, "quarter", pose, sweep=sweep), 1.0, None)]


ROWS = [(r, k[0], k[1]) for r, k in {**CYCLES, **KEYS}.items()]
METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Traveller"},
    "authoring_description": "The hero of a game that has none of its own: a plain traveller in a coral hooded tunic, cream sleeves, dark trousers and brown boots, with a short sword.",
    "body": {"body_plan": "HumanoidBiped", "body_kind": "Standard", "mass_class": "Medium", "traits": ["human"], "locomotion_hint": "Walk"},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "visual": {"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_starter_hero/drawing.py"},
    "animation_bindings": {"default": {"animation": "idle", "events": []}, "locomotion.walk": {"animation": "walk", "events": []}, "locomotion.run": {"animation": "run", "events": []},
                           "combat.hit": {"animation": "hit", "events": []}, "life.death": {"animation": "death", "events": []}},
    "tags": ["human", "starter"],
}
PORTRAITS = {"default": ("idle", "quarter", "calm", None, 130), "portrait": ("idle", "quarter", "calm", 0.0, 0), **{f: ("idle", "quarter", f, 0.0, 0) for f in ("set", "lifted", "hurt")}}


@lru_cache(maxsize=1)
def actor() -> Actor:
    return Actor(name=TARGET_NAME, figure=figure, look=look, motion=Motion(), rows=ROWS, metadata=METADATA, faces={f: f for f in drawing.FACES}, special={"slash": swing},
                 body=(-58, 58, 492), face_box=(4, -52, 170, 190), scale=4.57, frame=(260, 200), ground=176.0, portraits=PORTRAITS, made_idle=False, collision_scale=1.0)


def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)
def render_frame(row, index, count): return actor().frame_of(row, index, count)


__all__ = ["ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
