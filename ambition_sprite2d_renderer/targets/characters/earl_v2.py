"""General Earl: a very large cap on a short and furious man (``_earl_v2/drawing.py``), on key poses of his own.

He marches when he walks, he shouts when he talks, and he answers most things with a salute. A blow knocks his cap up, and it leaves
his head when he falls.
"""
from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import replace
from functools import lru_cache

from . import authority_general as V1
from ._cast.rig import Pose
from ._cast.target import Actor
from ._earl_v2 import drawing, parts

TARGET_NAME = "earl_v2"
FISTS = ("fist", "fist")
REST = Pose()
SALUTE = Pose(arms=((198, -58), None), hands=("point", "rest"), head=-2)
POINT = Pose(lean=9, arms=((12, -4), None), hands=("point", "fist"), head=4)
STAMP = Pose(lean=-6, arms=((150, 40), (40, 140)), hands=FISTS, legs=((62, 118, 0), (92, 92, 0)))
WIND = Pose(lean=-12, arms=((165, -120), (60, -20)), hands=FISTS, stance=((-62, 0, 0), (52, 0, 0)))
PUNCH = Pose(lean=16, root=(26, 0), arms=((4, 0), (130, 60)), hands=FISTS, stance=((-70, 14, 0), (66, 0, 0)))
UP = Pose(lean=-4, arms=((-128, -74), (-52, -106)), hands=FISTS, head=-6)
WIDE = Pose(arms=((168, 200), (12, -20)), hands=FISTS)                      # between hanging arms and raised ones: they go out round his body
STAGGER = Pose(lean=-20, root=(-22, 0), arms=((150, 110), (30, -30)), hands=("point", "point"), head=-14, legs=((108, 96, 0), (62, 80, -14)))
DROP = Pose(lean=-52, root=(-60, 0), grounded=False, arms=((200, 170), (-20, -50)), hands=("point", "point"), head=-8, legs=((60, 70, -20), (30, 50, -30)))
FLAT = Pose(lean=-90, head=-50, root=(0, 66), grounded=False, arms=((172, 168), (-6, 8)), hands=("point", "point"), legs=((4, 6, -84), (-8, 2, -78)))


def march(t):
    """A parade step: straight arms, and a knee that comes up high."""
    s = math.sin(2 * math.pi * t); up = lambda k: max(0.0, k); leg = lambda k, w=34: (90 - w * k, 90 - w * k + 58 * up(k) * (1 - up(k)) + 14 * up(-k), -16 * up(k) + 22 * up(-k))
    return Pose(lean=3, head=1.5 * math.cos(4 * math.pi * t), arms=((90 + 40 * s, 84 + 40 * s), (90 - 40 * s, 84 - 40 * s)), hands=FISTS, legs=(leg(s, 34 + 24 * up(s)), leg(-s, 34 + 20 * up(s))))   # his near leg is behind his far one as he stands, so it steps further


def run(t):
    s = math.sin(2 * math.pi * t); leg = lambda k: (90 - 46 * k, 90 - 20 * k + 60 * max(0.0, -k), 26 * max(0.0, -k)); return Pose(lean=15, head=-4, arms=((90 + 60 * s, 20 + 60 * s), (90 - 60 * s, 20 - 60 * s)), hands=FISTS, legs=(leg(s), leg(-s)), lift=10 * abs(s))


def breathe(t):
    """He is never calm: his shoulders go up and down with his temper."""
    s = math.sin(2 * math.pi * t); return Pose(shrug=2.5 + 2.5 * s, head=1.0 * s, lean=.6 * s)


# row: (frames, ms, loop, keys). A key is (time, pose, view, face, how far the cap is off his head), or the row is a function of time.
KEYS = {
    "talk": (12, 105, True, [(0, REST, "front", "angry", 0), (.18, UP, "front", "shouting", 5), (.34, REST, "front", "angry", 1), (.5, POINT, "quarter", "shouting", 4), (.72, POINT, "quarter", "furious", 1), (.86, REST, "quarter", "shouting", 3), (1, REST, "front", "angry", 0)]),
    "interact": (10, 90, False, [(0, REST, "quarter", "angry", 0), (.3, SALUTE, "quarter", "calm", 0), (.75, SALUTE, "quarter", "calm", 0), (1, REST, "quarter", "angry", 0)]),
    "celebrate": (10, 95, True, [(0, REST, "front", "smug", 0), (.25, UP, "front", "shouting", 26), (.5, REST, "front", "smug", 0), (.75, UP, "front", "shouting", 26), (1, REST, "front", "smug", 0)]),
    "attack": (10, 48, False, [(0, REST, "quarter", "angry", 0), (.3, WIND, "side", "furious", 2), (.48, PUNCH, "side", "shouting", 8), (.66, PUNCH, "side", "furious", 3), (1, REST, "quarter", "angry", 0)]),
    "taunt": (12, 80, False, [(0, REST, "quarter", "angry", 0), (.25, STAMP, "quarter", "furious", 0), (.4, REST, "quarter", "shouting", 14), (.6, STAMP, "quarter", "furious", 0), (.75, POINT, "quarter", "shouting", 10), (1, REST, "quarter", "angry", 0)]),
    "hit": (6, 80, False, [(0, REST, "quarter", "surprised", 6), (.3, STAGGER, "quarter", "pained", 46), (.6, STAGGER, "quarter", "pained", 20), (1, REST, "quarter", "angry", 0)]),
    "fall": (4, 110, True, [(0, STAGGER, "quarter", "surprised", 30), (.5, UP, "quarter", "surprised", 40), (1, STAGGER, "quarter", "surprised", 30)]),
    "death": (12, 90, False, [(0, REST, "quarter", "surprised", 10), (.22, STAGGER, "quarter", "pained", 40), (.48, DROP, "side", "surprised", 70), (.66, FLAT, "side", "pained", 120), (1, FLAT, "side", "asleep", 128)]),
}


def _round_the_body(keys):
    """Arms that go from hanging to raised, or back, go through ``WIDE``."""
    out = [keys[0]]
    for a, b in zip(keys, keys[1:]):
        if {id(a[1]), id(b[1])} == {id(REST), id(UP)}: out.append(((a[0] + b[0]) / 2, WIDE, *b[2:4], (a[4] + b[4]) / 2))
        out.append(b)
    return out


KEYS = {row: (n, ms, loop, _round_the_body(keys)) for row, (n, ms, loop, keys) in KEYS.items()}
KEYS["attack_side"] = KEYS["slash"] = KEYS["attack"]
CYCLES = {"idle": (12, 130, breathe, "quarter", "angry"), "walk": (8, 85, march, "quarter", "angry"), "run": (8, 62, run, "side", "furious")}


class Motion:
    """His rows in the form that ``Actor`` reads. A face name can carry the lift of the cap: ``name+12``."""
    data = {"clips": {**{r: dict(loop=True) for r in CYCLES}, **{r: dict(loop=k[2]) for r, k in KEYS.items()}}}

    def at(self, row, t):
        if row in CYCLES: _, _, pose, view, face = CYCLES[row]; return pose(t), view, face
        keys = KEYS[row][3]
        for a, b in zip(keys, keys[1:]):
            if t <= b[0] + 1e-9:
                k = (t - a[0]) / (b[0] - a[0]); k = k * k * (3 - 2 * k); near = a if k < .5 else b; return mix(a[1], b[1], k), near[2], f"{near[3]}+{round(a[4] + (b[4] - a[4]) * k)}"
        return keys[-1][1], keys[-1][2], f"{keys[-1][3]}+{keys[-1][4]}"


def mix(a, b, k):
    """The pose between two. A limb that only one of them gives starts from how he stands in the quarter view."""
    v = parts.Placed(drawing.Earl(), "quarter", REST); W = parts.way
    arms = [(W(J["shoulder"], J["elbow"]), W(J["elbow"], J["wrist"])) for J in v.rest_arms]; legs = [(W(J["hip"], J["knee"]), W(J["knee"], J["ankle"]), 0) for J in v.rest_legs]
    if a is b: return a
    turn = lambda x, y: x + ((y - x + 180) % 360 - 180) * k; limb = lambda x, y: tuple(map(turn, x, y)); num = lambda n: getattr(a, n) + (getattr(b, n) - getattr(a, n)) * k; near = a if k < .5 else b
    both = lambda p, q, rest: tuple(limb(x or r, y or r) if x or y else None for x, y, r in zip(p, q, rest))
    return replace(near, lean=num("lean"), head=num("head"), shrug=num("shrug"), lift=num("lift"), root=tuple(x + (y - x) * k for x, y in zip(a.root, b.root)), arms=both(a.arms, b.arms, arms), legs=both(a.legs, b.legs, legs) if a.legs != b.legs else a.legs,
                   stance=None if a.stance != b.stance else a.stance) if a.stance == b.stance else replace(near, lean=num("lean"), head=num("head"), root=tuple(x + (y - x) * k for x, y in zip(a.root, b.root)), arms=both(a.arms, b.arms, arms))


def look(name):
    face, _, cap = name.partition("+"); f = drawing.Face(**drawing.FACES[face]); return drawing.Earl(face=replace(f, cap=f.cap + float(cap or 0)))


ROWS = [(r, k[0], k[1]) for r, k in CYCLES.items()] + [(r, k[0], k[1]) for r, k in KEYS.items()] + [("turnaround", 5, 60)]
PORTRAITS = {"default": ("idle", "front", "angry", None, 150), "portrait": ("idle", "quarter", "angry", 0.0, 0), "talking": ("talk", "front", None, None, 105),
             **{f: ("idle", "quarter", f, 0.0, 0) for f in ("calm", "furious", "shouting", "smug", "worried", "surprised", "pained")}}


@lru_cache(maxsize=1)
def actor() -> Actor:
    m = deepcopy(V1.ACTOR_METADATA); m["actor"]["display_name"] = "General Earl"; m["visual"] = {"default_pose": "idle", "canonical_source": "ambition_sprite2d_renderer/targets/characters/_earl_v2/drawing.py"}
    m["authoring_description"] = "General Earl: a short, furious officer under an enormous blue cap, with a bulb nose, clenched teeth, gold epaulettes and far too many medals."
    m["animation_bindings"].update({"locomotion.run": {"animation": "run", "events": []}, "action.attack.side": {"animation": "attack", "events": []}, "emote.taunt": {"animation": "taunt", "events": []}})
    return Actor(name=TARGET_NAME, figure=parts.figure, look=look, motion=Motion(), rows=ROWS, metadata=m, faces=type("Same", (dict,), {"get": lambda self, k, d=None: k})(), body=(-135, 125, 595), face_box=(0, -70, 330, 360), scale=3.4, frame=(420, 280), ground=250.0,
                 portraits=PORTRAITS, made_idle=False, collision_scale=1.15)


def render(out_dir, *, rows=None, **opts): return actor().render(out_dir, rows)
def render_canonical(out_dir, **opts): return actor().render_canonical(out_dir)
def render_portraits(out_dir, **opts): return actor().render_portraits(out_dir)
def render_frame(row, index, count): return actor().frame_of(row, index, count)


__all__ = ["ROWS", "TARGET_NAME", "actor", "render", "render_canonical", "render_frame", "render_portraits"]
