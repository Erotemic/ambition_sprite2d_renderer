#!/usr/bin/env python3
"""Build Tad Large's rig document from its SVG.

The SVG ``data/characters/tad_large/tad_large.svg`` owns the art and says where
every joint is; ``rigbuild.creature_rig`` derives the skeleton from it, binds
every part to its bone and refreshes the SVG's rig catalog. This script gives
only what the drawing cannot state: the anatomy, the frame, the rows and the
clips. It never draws.

    uv run python scripts/build_tad_large_rig.py

Angles are degrees added to the drawing (positive turns clockwise on screen: a
positive ``chest`` leans forward, a positive ``jaw`` opens the mouth, a negative
arm swings the hand forward and up); distances are SVG units. The feet are on
IK, so a foot stays where it is when the body moves.

A big machine is slow to start and slow to stop: each strike has a long
wind-up, a fast blow and a long hold.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Dict, List

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ambition_sprite2d_renderer.rigbuild.creature_rig import (  # noqa: E402
    BoneSpec, CreatureSpec, Leg, Point, Pose, dist, eyes, heading, limb, segment, track, write,
)

PKG = ROOT / "ambition_sprite2d_renderer"
SIDES = ("far", "near")


def skeleton(J: Dict[str, Point]) -> List[BoneSpec]:
    bones: List[BoneSpec] = [("body", None, J["body"], 0.0, 0.0), ("chest", "body", J["chest"], 0.0, 0.0)]
    bones.append(segment("head", "chest", J["neck"], J["head_top"]))
    bones.append(("jaw", "head", J["jaw"], heading(J["jaw"], J["jaw_tip"]), dist(J["jaw"], J["jaw_tip"])))
    for side in SIDES:
        bones.append(segment(f"{side}_arm", "chest", J[f"{side}_shoulder"], J[f"{side}_elbow"]))
        bones.append(segment(f"{side}_fore", f"{side}_arm", J[f"{side}_elbow"], J[f"{side}_wrist"]))
        bones.append(segment(f"{side}_hand", f"{side}_fore", J[f"{side}_wrist"], J[f"{side}_tip"]))
        # The plate on the shoulder follows the arm a little (the clips say how much).
        bones.append((f"{side}_pauldron", "chest", J[f"{side}_shoulder"], 0.0, 0.0))
        bones.append(segment(f"{side}_tail", "body", J[f"{side}_tail"], J[f"{side}_tail_tip"]))
        bones += limb(f"{side}_thigh", f"{side}_shin", f"{side}_foot", "body", J[f"{side}_hip"], J[f"{side}_knee"], J[f"{side}_ankle"])
    return bones


# --- pose helpers -----------------------------------------------------------------


def claw(state: str) -> Pose:
    return {"far_claw.open": 1.0 if state == "open" else 0.0, "far_claw.shut": 1.0 if state == "shut" else 0.0}


def settle(p: Pose) -> Pose:
    """What follows by itself: the shoulder plates go a part of the way with
    the arms."""
    for side in SIDES:
        p.setdefault(f"{side}_pauldron", .22 * max(-150.0, min(60.0, p.get(f"{side}_arm", 0.0))))
    return p


def stand(t: float, k: float = 1.0) -> Pose:
    """It stands and hums: the chest breathes with the heart, and the arms hang."""
    w = math.tau * t
    return {
        "root_y": 2.5 + 2.5 * k * math.sin(w), "chest": 1.0 * k * math.sin(w - .5), "head": -1.4 * k * math.sin(w - .9), "jaw": 0.0,
        "near_arm": 2.0 * k * math.sin(w - .8), "near_fore": -4.0 + 2.5 * k * math.sin(w - 1.3), "far_arm": -2.0 * k * math.sin(w - 1.0), "far_fore": -4.0 - 2.5 * k * math.sin(w - 1.6),
        "far_hand": 4.0 * k * math.sin(w - 2.0), "near_tail": 1.2 * k * math.sin(w - 1.2), "far_tail": -1.2 * k * math.sin(w - 1.2),
        "fx.heart": .55 + .25 * math.sin(w),
    }


def merge(*poses: Pose) -> Pose:
    out: Pose = {}
    for p in poses:
        out.update(p)
    return settle(out)


def add(p: Pose, **more: float) -> Pose:
    for key, v in more.items():
        p[key] = p.get(key, 0.0) + v
    return p


def keyed(t: float, **keys: List[float]) -> Pose:
    return {k: track(v, t) for k, v in keys.items()}


# --- clips --------------------------------------------------------------------------


def dormant(i, n, t):
    """Off, in its cradle: the head and the arms hang, and the heart is a coal."""
    w = math.tau * t
    p = {"root_y": 16.0, "chest": 11.0, "head": 20.0, "near_arm": -12.0, "near_fore": 4.0, "far_arm": -10.0, "far_fore": 2.0, "far_hand": 6.0, "jaw": 8.0,
         "near_tail": -3.0, "far_tail": 2.0, "fx.heart": .06 + .06 * math.sin(w), "heart.dark": .62 - .06 * math.sin(w)}
    return merge(p, claw("shut"), eyes("shut"))


def boot(i, n, t):
    """It wakes: the heart lights, the eyes light, the body comes up, the fists close,
    and it laughs."""
    p = keyed(t, root_y=[16, 16, 14, 8, 0, -2, 2, 2, 2], chest=[11, 11, 9, 4, -5, -9, -6, -5, -4], head=[20, 20, 12, 2, -4, -10, -13, -12, -8], jaw=[8, 8, 4, 0, 0, 20, 26, 26, 10],
              near_arm=[-12, -12, -10, -4, 8, 14, 10, 8, 4], near_fore=[4, 4, 0, -14, -44, -58, -50, -40, -20], far_arm=[-10, -10, -8, -2, -14, -22, -18, -14, -8], far_fore=[2, 2, 0, -14, -30, -40, -34, -28, -16],
              far_hand=[6, 6, 4, 0, -6, -10, -8, -6, 0], near_tail=[-3, -3, -2, 0, 5, 8, 6, 4, 2], far_tail=[2, 2, 1, 0, -5, -8, -6, -4, -2],
              **{"fx.heart": [.06, .4, .5, .8, 1, 1, 1, .9, .8], "heart.dark": [.62, .4, .15, 0, 0, 0, 0, 0, 0], "fx.shock": [0, 0, 0, 0, 0, 0, 0, 0, 0]})
    if t > .55:
        shake = 2.2 * math.sin(math.tau * 5 * t)
        add(p, chest=shake * .6, head=shake, jaw=shake * 3.0)
    return merge(p, claw("shut" if t < .5 else "open"), eyes("shut" if t < .22 else "angry" if t > .5 else "open"))


def rest(i, n, t):
    return merge(stand(t), claw("open"), eyes("open"))


STRIDE = 74.0


def walk(i, n, t):
    """A heavy walk. Each foot is on the ground for six tenths of the cycle, and the
    body drops on it."""
    p: Pose = {}
    for side, lag in (("near", 0.0), ("far", .5)):
        u = (t + lag) % 1.0
        if u < .6:
            x, lift, pitch = STRIDE * (.5 - u / .6), 0.0, 0.0
        else:
            v = (u - .6) / .4
            e = v * v * (3 - 2 * v)
            x, lift, pitch = STRIDE * (-.5 + e), 40.0 * math.sin(math.pi * v), 14.0 * math.sin(math.pi * v) * (1.0 - 1.6 * v)
        p.update({f"{side}_x": x, f"{side}_lift": lift, f"{side}_pitch": pitch})
    w = math.tau * t
    p.update({
        "root_y": 9.0 + 6.0 * math.cos(2 * w - .5), "body": 1.4 * math.sin(w), "chest": 4.0 - 2.2 * math.sin(w), "head": -3.5 + 1.8 * math.sin(2 * w - .6),
        "near_arm": 16.0 * math.cos(w), "near_fore": -16.0 - 7.0 * math.cos(w - .5), "far_arm": -16.0 * math.cos(w), "far_fore": -16.0 + 7.0 * math.cos(w - .5),
        "far_hand": 6.0 * math.sin(w), "near_tail": 5.0 + 4.0 * math.sin(2 * w - .8), "far_tail": -3.0 - 3.0 * math.sin(2 * w - .8), "fx.heart": .6 + .2 * math.cos(2 * w),
        "fx.step": max(0.0, 1.0 - abs(((t * 2.0 + .82) % 1.0) - .5) * 5.0) * .7,
    })
    return merge(p, claw("open"), eyes("open"))


def punch(i, n, t):
    """The near fist: far back behind the shoulder, held, then straight out with all of
    the body behind it."""
    p = keyed(t, root_y=[2, 10, 14, 14, 10, 12, 12, 8, 2], root_x=[0, -14, -22, -24, 74, 84, 78, 34, 0], chest=[0, -10, -15, -17, 19, 22, 19, 8, 0], head=[0, 5, 8, 9, -9, -10, -9, -4, 0],
              near_arm=[0, 40, 62, 66, -86, -92, -88, -46, 0], near_fore=[-4, -80, -112, -116, -8, 2, -2, -30, -4], near_hand=[0, 10, 14, 14, 0, 0, 0, 0, 0],
              far_arm=[0, -40, -56, -58, 26, 32, 28, 14, 0], far_fore=[-4, -40, -48, -50, -34, -36, -34, -20, -4], near_x=[0, -14, -26, -26, -26, -26, -26, -14, 0], far_x=[0, 8, 24, 26, 118, 118, 118, 58, 0],
              far_lift=[0, 14, 0, 6, 0, 0, 0, 14, 0], near_tail=[0, -6, -8, -8, 16, 20, 14, 6, 0], far_tail=[0, 4, 6, 6, -14, -16, -12, -4, 0],
              **{"fx.heart": [.6, .8, 1, 1, 1, .8, .7, .6, .6], "fx.ram": [0, 0, .4, .8, 1, .4, 0, 0, 0]})
    return merge(p, claw("shut"), eyes("angry"))


def stomp(i, n, t):
    """The near boot goes up to the belt, stays, and comes down on the ground."""
    p = keyed(t, root_y=[2, 4, -6, -10, -12, 22, 26, 16, 2], root_x=[0, 14, 22, 24, 22, 8, 6, 3, 0], chest=[0, -6, -12, -14, -15, 13, 15, 8, 0], head=[0, 5, 9, 10, 10, -6, -7, -4, 0],
              near_x=[0, 10, 26, 32, 34, 40, 40, 22, 0], near_lift=[0, 60, 142, 158, 162, 0, 0, 0, 0], near_pitch=[0, 6, -10, -16, -18, 0, 0, 0, 0],
              near_arm=[0, 20, 34, 38, 40, -24, -28, -14, 0], near_fore=[-4, -40, -62, -66, -68, -28, -22, -14, -4], far_arm=[0, -30, -48, -54, -56, 14, 18, 8, 0], far_fore=[-4, -40, -58, -62, -64, -22, -18, -10, -4],
              near_tail=[0, 14, 34, 40, 42, 4, -4, 0, 0], far_tail=[0, -6, -10, -12, -12, 12, 14, 6, 0],
              **{"fx.heart": [.6, .7, .9, 1, 1, .8, .7, .6, .6], "fx.shock": [0, 0, 0, 0, 0, 1, .6, .2, 0]})
    return merge(p, claw("open"), eyes("angry"))


def grab(i, n, t):
    """The far claw: open and back, then low and long in front, where it shuts, and up."""
    p = keyed(t, root_y=[2, 6, 10, 26, 30, 26, 14, 2], root_x=[0, -8, -14, 24, 30, 26, 12, 0], chest=[0, -8, -11, 18, 22, 16, 4, 0], head=[0, 4, 6, -10, -12, -8, -4, 0],
              far_arm=[0, 30, 44, -46, -54, -66, -80, 0], far_fore=[-4, -70, -92, -18, -10, -30, -66, -4], far_hand=[0, -16, -22, -8, -4, 4, 6, 0],
              near_arm=[0, -14, -20, 30, 36, 28, 10, 0], near_fore=[-4, -30, -40, -36, -34, -30, -16, -4], far_x=[0, 6, 8, 44, 46, 44, 20, 0], far_lift=[0, 10, 0, 0, 0, 0, 10, 0],
              near_tail=[0, -4, -6, 14, 16, 10, 4, 0], far_tail=[0, 2, 4, -8, -10, -6, -2, 0], **{"fx.heart": [.6, .8, .9, 1, .9, .8, .7, .6]})
    return merge(p, claw("open" if t < .56 or t > .93 else "shut"), eyes("angry"))


def heart(i, n, t):
    """The heart: the arms open, the ribs glow, and the heart throws its fire forward."""
    p = keyed(t, root_y=[2, 8, 12, 14, 6, 8, 8, 4, 2], root_x=[0, -6, -10, -12, -22, -20, -16, -6, 0], chest=[0, 6, 9, 10, -16, -14, -12, -5, 0], head=[0, 5, 8, 9, -8, -8, -7, -3, 0], jaw=[0, 0, 0, 0, 22, 24, 20, 6, 0],
              near_arm=[0, -20, -30, -34, 46, 48, 42, 18, 0], near_fore=[-4, -60, -86, -92, -30, -26, -26, -16, -4], far_arm=[0, -18, -24, -28, -62, -64, -58, -24, 0], far_fore=[-4, -50, -70, -76, -16, -14, -16, -10, -4],
              far_x=[0, 4, 6, 6, 22, 22, 22, 10, 0], near_x=[0, -6, -10, -10, -24, -24, -24, -10, 0], near_tail=[0, 2, 4, 4, 12, 14, 10, 4, 0], far_tail=[0, -2, -4, -4, -10, -12, -8, -4, 0],
              **{"fx.heart": [.6, .8, 1, 1, 1, 1, .9, .7, .6], "fx.charge": [0, .3, .7, 1, 0, 0, 0, 0, 0], "fx.blast": [0, 0, 0, 0, 1, 1, .7, .1, 0]})
    return merge(p, claw("shut" if t < .45 else "open"), eyes("angry"))


def hang(t: float) -> Pose:
    """The legs and the coat of a machine in the air."""
    w = math.tau * t
    return {"near_x": -16.0 + 3 * math.sin(w - .6), "near_lift": -6.0 + 3 * math.sin(w - .4), "near_pitch": 14.0, "far_x": 10.0 + 3 * math.sin(w - 1.0), "far_lift": 12.0 + 3 * math.sin(w - .8), "far_pitch": 10.0}


def takeoff(i, n, t):
    """It crouches, the boots light, and it goes up."""
    p = keyed(t, root_y=[2, 26, 44, 48, 10, -14, -20, -20], chest=[0, 12, 18, 20, 2, -5, -4, -2], head=[0, -6, -10, -12, -6, 0, 0, 0], near_arm=[0, 22, 34, 38, 8, 18, 22, 20], near_fore=[-4, -40, -56, -60, -20, -14, -16, -18],
              far_arm=[0, -14, -10, -8, -16, -24, -24, -22], far_fore=[-4, -40, -50, -52, -20, -12, -12, -14], near_x=[0, 0, 0, 0, -4, -12, -16, -16], near_lift=[0, 0, 0, 0, 0, -4, -6, -6], near_pitch=[0, 0, 0, 0, 6, 14, 14, 14],
              far_x=[0, 0, 0, 0, 2, 8, 10, 10], far_lift=[0, 0, 0, 0, 0, 8, 12, 12], far_pitch=[0, 0, 0, 0, 4, 10, 10, 10], near_tail=[0, 4, 8, 10, 26, 30, 24, 20], far_tail=[0, -4, -6, -8, -20, -24, -20, -16],
              **{"fx.heart": [.6, .8, 1, 1, 1, 1, .9, .9], "fx.jet": [0, 0, .3, .6, 1, 1, .9, .8], "fx.shock": [0, 0, 0, .2, .9, .3, 0, 0]})
    return merge(p, claw("shut"), eyes("angry"))


def fly(i, n, t):
    """It is in the air on its two boots."""
    w = math.tau * t
    p = {"root_y": -20.0 + 5 * math.sin(w), "chest": -2.0 + 1.2 * math.sin(w - .4), "head": 1.4 * math.sin(w - .9), "near_arm": 20.0 + 3 * math.sin(w - .8), "near_fore": -18.0 + 4 * math.sin(w - 1.2),
         "far_arm": -22.0 - 3 * math.sin(w - .9), "far_fore": -14.0 + 4 * math.sin(w - 1.4), "far_hand": 6 * math.sin(w - 1.8), "near_tail": 20.0 + 5 * math.sin(2 * w), "far_tail": -16.0 - 4 * math.sin(2 * w - .5),
         "fx.heart": .8 + .2 * math.sin(w), "fx.jet": .8 + .15 * math.sin(2 * w)}
    return merge(p, hang(t), claw("open"), eyes("angry"))


def dash(i, n, t):
    """Fist first: the whole machine leans forward behind the near fist."""
    w = math.tau * t
    p = {"root_y": -6.0 + 3 * math.sin(w), "body": 34.0, "chest": 10.0 + math.sin(w), "head": -34.0, "near_arm": -128.0 + 2 * math.sin(w), "near_fore": -4.0, "far_arm": 30.0 + 3 * math.sin(w), "far_fore": -20.0, "far_hand": 10.0,
         "near_x": -170.0, "near_lift": 46.0, "near_pitch": 58.0, "far_x": -128.0, "far_lift": 74.0, "far_pitch": 54.0, "near_tail": 26.0 + 5 * math.sin(2 * w), "far_tail": 10.0 + 4 * math.sin(2 * w),
         "fx.heart": 1.0, "fx.jet": 1.0, "fx.boost": 1.0, "fx.speed": .8 + .2 * math.sin(2 * w)}
    return merge(p, claw("shut"), eyes("angry"))


def hit(i, n, t):
    p = keyed(t, root_x=[0, -16, -10, 0], root_y=[2, 4, 6, 2], chest=[0, -12, -7, 0], head=[0, -12, -5, 0], jaw=[0, 18, 8, 0], near_arm=[0, 22, 12, 0], near_fore=[-4, -24, -14, -4], far_arm=[0, -20, -10, 0], far_fore=[-4, -20, -12, -4],
              near_tail=[0, 10, 6, 0], far_tail=[0, -8, -4, 0], **{"fx.heart": [.6, 1, .7, .6], "fx.spark": [0, 1, .5, 0]})
    return merge(p, claw("open"), eyes("shut" if i in (1, 2) else "open"))


def stunned(i, n, t):
    """It has stopped to think: bent over, with smoke, and the arms swing."""
    w = math.tau * t
    p = {"root_y": 26.0 + 4 * math.sin(w), "chest": 17.0 + 3 * math.sin(w), "head": 14.0 + 7 * math.sin(w - .8), "jaw": 14.0 + 5 * math.sin(w * 2), "near_arm": -18.0 + 9 * math.sin(w - .6), "near_fore": -4.0 + 6 * math.sin(w - 1.1),
         "far_arm": -16.0 - 9 * math.sin(w - .6), "far_fore": -4.0 - 6 * math.sin(w - 1.1), "far_hand": 12 * math.sin(w - 1.6), "near_tail": -4.0, "far_tail": 4.0,
         "fx.heart": .3 + .15 * math.sin(2 * w), "heart.dark": .25, "fx.smoke": .8, "fx.spark": 1.0 if i % 3 == 1 else 0.0}
    return merge(p, claw("open"), eyes("shut"))


def death(i, n, t):
    """It stops, shakes, sinks on its knees, and its head falls on its chest. The heart
    goes out last."""
    p = keyed(t, root_y=[2, 0, 4, 20, 66, 74, 76, 76, 76], root_x=[0, -10, -6, 0, 6, 8, 8, 8, 8], chest=[0, -12, -8, 2, 14, 24, 28, 29, 29], head=[0, -14, -8, 0, 8, 18, 26, 27, 27], jaw=[0, 24, 26, 20, 18, 20, 22, 22, 22],
              near_arm=[0, 26, 20, 6, -12, -26, -30, -30, -30], near_fore=[-4, -40, -30, -14, -4, 4, 6, 6, 6], far_arm=[0, -26, -18, -10, -16, -26, -30, -30, -30], far_fore=[-4, -30, -24, -12, -4, 2, 4, 4, 4], far_hand=[0, -10, -6, 0, 6, 10, 12, 12, 12],
              near_tail=[0, 8, 4, 2, 18, 12, 10, 10, 10], far_tail=[0, -6, -4, -2, -16, -10, -8, -8, -8], near_x=[0, 0, 0, 0, -18, -20, -20, -20, -20], far_x=[0, 0, 0, 0, 12, 14, 14, 14, 14],
              **{"fx.heart": [.6, 1, .9, 1, .7, .5, .3, .12, 0], "heart.dark": [0, 0, 0, .1, .2, .35, .5, .65, .74], "fx.spark": [0, 1, .8, 1, .6, .4, .2, 0, 0], "fx.smoke": [0, .2, .5, .8, 1, 1, 1, .9, .8], "fx.shock": [0, 0, 0, 0, .9, .3, 0, 0, 0]})
    if .1 < t < .45:
        add(p, chest=3 * math.sin(math.tau * 9 * t), head=5 * math.sin(math.tau * 9 * t + 1))
    return merge(p, claw("open"), eyes("shut" if t < .2 and i else "open" if t < .1 else "dead"))


CLIPS: Dict[str, Callable[[int, int, float], Pose]] = {
    f.__name__: f for f in (dormant, boot, rest, walk, punch, stomp, grab, heart, takeoff, fly, dash, hit, stunned, death)
}
DEFAULTS: Pose = {"eye.open": 1.0, "heart.dark": 0.0, "far_claw.open": 1.0}

#: Sprite pixels per SVG unit: the drawing is 1000x900 units.
SCALE = 0.5

SPEC = CreatureSpec(
    name="tad_large",
    svg_path=PKG / "data" / "characters" / "tad_large" / "tad_large.svg",
    rig_path=PKG / "targets" / "characters" / "rigged" / "tad_large" / "tad_large_side.rig.json",
    view_label="Tad Large - Side Right",
    skeleton=skeleton,
    legs=tuple(Leg(f"{s}_thigh", f"{s}_shin", f"{s}_foot", s, f"{s}_ankle") for s in SIDES),
    scale=SCALE,
    svg_center_x=548.0,
    svg_ground_y=860.0,
    frame_size=(560, 600),
    rows=[
        ("dormant", 8, 180, True), ("boot", 24, 85, False), ("rest", 10, 120, True), ("walk", 12, 90, True), ("punch", 18, 60, False), ("stomp", 18, 60, False), ("grab", 16, 65, False), ("heart", 20, 65, False),
        ("takeoff", 14, 70, False), ("fly", 8, 80, True), ("dash", 6, 65, True), ("hit", 5, 80, False), ("stunned", 8, 120, True), ("death", 22, 95, False),
    ],
    clips=CLIPS,
    defaults=DEFAULTS,
)


def main(argv: List[str] | None = None) -> int:
    del argv
    for path in write(SPEC):
        print(path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
