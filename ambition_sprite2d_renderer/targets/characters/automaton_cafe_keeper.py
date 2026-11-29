"""Tilda, the clockwork keeper of the Escapement Cafe.

She serves tea and coffee in the Works. Her pendulum swings behind a glass
window, and she keeps one wall clock seven seconds slow.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import Skeleton, two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ._part_scene import PartScene

TARGET_NAME = "automaton_cafe_keeper"
FRAME_SIZE = (144, 160)
GROUND = 148.0
CENTER_X = 72.0
BODY_BOX = (53.0, 54.0, 91.0, 148.0)
SIDE_YAW = 0.0
TURN_YAWS = (0.0, 42.0, 90.0, 138.0, 180.0)
BASE_ROWS = [
    ("idle", 12, 110),
    ("walk", 12, 82),
    ("turnaround", 5, 72),
    ("talk", 8, 105),
    ("interact", 12, 82),
    ("hit", 5, 80),
    ("death", 10, 100),
]
MIRROR_OF = {f"{row}~mirrored": row for row, _, _ in BASE_ROWS }
ROWS = BASE_ROWS + [(name, next(n for row, n, _ in BASE_ROWS if row == src), next(ms for row, _, ms in BASE_ROWS if row == src)) for name, src in MIRROR_OF.items()]
LOOPS = {"idle", "walk"}

INK = "#302d34"
BRASS = "#b77c3f"
BRASS_LIGHT = "#edc77c"
BRASS_DARK = "#67452f"
TEAL = "#376f70"
TEAL_LIGHT = "#82b5a6"
TEAL_DARK = "#23484c"
PORCELAIN = "#eadfc4"
PORCELAIN_LIGHT = "#fff2d7"
PORCELAIN_SHADE = "#b8a98d"
ROSE = "#a95769"
ROSE_LIGHT = "#e49a9a"
ROSE_DARK = "#633b50"
GLASS = "#78c7c8"
GLASS_LIGHT = "#d5ffff"
STEEL = "#687d80"
STEAM = "#f5ead2"

RIG = (
    Skeleton()
    .bone("root")
    .bone("torso", "root", (0.0, -35.0))
    .bone("head", "torso", (0.0, -27.0))
    .bone("near_shoulder", "torso", (4.0, -8.0))
    .bone("far_shoulder", "torso", (-4.0, -8.0))
    .bone("near_hip", "torso", (2.0, 18.0))
    .bone("far_hip", "torso", (-2.0, 18.0))
)

TRACK_PARENTS = {
    "head": "torso",
    "head_cap": "head",
    "head_gear": "head",
    "pendulum": "torso",
    "apron": "torso",
    "far_upper_arm": "torso",
    "far_elbow": "far_upper_arm",
    "far_forearm": "far_elbow",
    "far_hand": "far_forearm",
    "tray": "far_hand",
    "cup": "tray",
    "near_upper_arm": "torso",
    "near_elbow": "near_upper_arm",
    "near_forearm": "near_elbow",
    "near_hand": "near_forearm",
    "kettle": "near_hand",
    "steam": "kettle",
    "far_thigh": "torso",
    "far_knee": "far_thigh",
    "far_shin": "far_knee",
    "far_foot": "far_shin",
    "near_thigh": "torso",
    "near_knee": "near_thigh",
    "near_shin": "near_knee",
    "near_foot": "near_shin",
}


@dataclass(frozen=True)
class Pose:
    bob: float = 0.0
    tilt: float = 0.0
    head_turn: float = 0.0
    pendulum: float = 0.0
    stride: float = 0.0
    gesture: float = 0.0
    pour: float = 0.0
    steam: float = 0.25
    blink: float = 0.0
    recoil: float = 0.0
    dead: float = 0.0
    gait: float = 0.0


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def smooth(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


def track(t: float, keys: list[tuple[float, float]]) -> float:
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            u = smooth((t - a) / max(1e-8, b - a))
            return va + (vb - va) * u
    return keys[-1][1]


def phase(i: int, n: int, loop: bool) -> float:
    return i / max(1, n if loop else n - 1)


def pose(row: str, i: int, n: int) -> Pose:
    t = phase(i, n, row in LOOPS)
    a = math.tau * t
    if row == "idle":
        return Pose(
            bob=0.7 * math.sin(a * 2.0),
            head_turn=2.5 * math.sin(a),
            pendulum=13.0 * math.sin(a),
            steam=0.24 + 0.08 * (0.5 + 0.5 * math.sin(a * 0.5)),
            blink=1.0 if i in (8, 9) else 0.0,
        )
    if row == "walk":
        s = math.sin(a)
        return Pose(
            bob=1.5 * abs(s), tilt=1.8 * s, head_turn=1.0 * s,
            pendulum=8.0 * math.sin(a + 0.6), stride=1.0, gait=a,
            gesture=0.15 * s, steam=0.12,
        )
    if row == "talk":
        return Pose(
            bob=-1.2 * math.sin(math.pi * t),
            tilt=-2.0 * math.sin(math.tau * t),
            head_turn=5.0 * math.sin(math.tau * t),
            pendulum=8.0 * math.sin(math.tau * t + 0.8),
            gesture=math.sin(math.pi * t), steam=0.18,
            blink=1.0 if i == 5 else 0.0,
        )
    if row == "interact":
        pour = track(t, [(0.0, 0.0), (0.2, 0.0), (0.46, 1.0), (0.72, 1.0), (1.0, 0.0)])
        return Pose(
            bob=-1.0 * math.sin(math.pi * t),
            tilt=track(t, [(0.0, 0.0), (0.35, -3.0), (0.7, -1.0), (1.0, 0.0)]),
            head_turn=track(t, [(0.0, 0.0), (0.35, 7.0), (0.7, 5.0), (1.0, 0.0)]),
            pendulum=7.0 * math.sin(math.tau * t),
            gesture=pour, pour=pour, steam=0.3 + 0.7 * pour,
        )
    if row == "hit":
        return Pose(
            bob=3.0 * math.sin(math.pi * t), tilt=-11.0 * math.sin(math.pi * t),
            head_turn=-7.0 * math.sin(math.pi * t), pendulum=22.0 * math.sin(math.pi * t),
            gesture=-0.4 * math.sin(math.pi * t), steam=0.0,
            blink=1.0, recoil=math.sin(math.pi * t),
        )
    if row == "death":
        dead = smooth(t)
        return Pose(
            bob=9.0 * dead, tilt=17.0 * dead, head_turn=-10.0 * dead,
            pendulum=13.0 * (1.0 - dead), gesture=-0.8 * dead,
            steam=max(0.0, 0.4 * (1.0 - t * 1.6)), blink=1.0,
            recoil=dead, dead=dead,
        )
    if row == "turnaround":
        return Pose(steam=0.0)
    raise ValueError(row)


def _segment(c: PartScene, name: str, a: tuple[float, float], b: tuple[float, float], radius: float,
             fill: str, light: str, dark: str, *, key: tuple) -> None:
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = max(1.0, math.hypot(dx, dy))
    angle = math.degrees(math.atan2(dy, dx))
    with c.part(name, at=((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5), degrees=angle, key=key):
        c.poly([(-length * 0.5 + 2, -radius), (length * 0.5 - 2, -radius * 0.82),
                (length * 0.5, 0), (length * 0.5 - 2, radius * 0.82),
                (-length * 0.5 + 2, radius)], fill, INK, 1.25)
        c.line([(-length * 0.5 + 3, -radius * 0.38), (length * 0.5 - 3, -radius * 0.3)], light, 1.0)
        c.line([(-length * 0.5 + 3, radius * 0.55), (length * 0.5 - 3, radius * 0.5)], dark, 1.0)


def _joint(c: PartScene, name: str, at: tuple[float, float], radius: float, *, key: tuple) -> None:
    with c.part(name, at=at, key=key):
        c.disk((0.0, 0.0), radius, BRASS_DARK, INK, 1.1)
        c.disk((0.0, 0.0), radius * 0.66, BRASS, BRASS_DARK, 0.8)
        c.disk((-radius * 0.18, -radius * 0.18), radius * 0.19, BRASS_LIGHT, None, 0.0)


def _foot(c: PartScene, name: str, at: tuple[float,float], angle: float, *, key: tuple, facing: float=1.) -> None:
    with c.part(name,at=at,degrees=angle,key=(*key,facing)):
        def flip(pts):return [(x*facing,y) for x,y in pts]
        c.poly(flip([(-4.6,-3.5),(1.8,-3.5),(3.4,-1.7),(8.1,-.4),(10,2),(8.8,5),(-4.7,5),(-6,2)]),TEAL_DARK,INK,1.1)
        c.poly(flip([(-4,-2.6),(1.4,-2.6),(3,-.8),(7.8,.5),(8.6,2),(-4.6,2)]),TEAL,None)
        c.line(flip([(-3,-2),(1,-2),(3.1,.3),(7.1,1)]),TEAL_LIGHT,.85)
        c.line(flip([(-4.8,3.6),(8.3,3.6)]),BRASS_DARK,.75)
        c.disk((-.8*facing,.6),1.3,BRASS_LIGHT,INK,.5)


def _torso_art(c: PartScene, frontness: float, backness: float, width: float) -> None:
    # Main enamel housing.
    c.oval((0.0, 0.0), width, 22.0, TEAL_DARK, INK, 1.8)
    c.poly([(-width * 0.72, -17.0), (width * 0.55, -19.0), (width, -11.0),
            (width * 0.84, 16.0), (width * 0.38, 22.0), (-width * 0.62, 19.0),
            (-width, 10.0), (-width * 0.94, -9.0)], TEAL, INK, 1.4)
    c.poly([(-width * 0.72, -16.0), (-width * 0.1, -20.0), (width * 0.45, -17.0),
            (width * 0.2, -12.0), (-width * 0.68, -10.0)], TEAL_LIGHT, None, 0.0)
    for x in (-width * 0.68, width * 0.68):
        c.disk((x, -11.0), 1.7, BRASS_LIGHT, BRASS_DARK, 0.7)
    if backness > 0.45:
        c.poly([(-width * 0.55, -8.0), (width * 0.55, -8.0), (width * 0.48, 14.0),
                (-width * 0.48, 14.0)], BRASS_DARK, INK, 1.0)
        c.disk((0.0, 2.0), 6.0, BRASS, INK, 1.0)
        c.disk((0.0, 2.0), 2.0, TEAL_DARK, None, 0.0)
        return
    # The glass escapement window is a visible clockwork detail.
    panel_w = 7.0 + 3.0 * frontness
    px = 0.0
    c.poly([(-panel_w + px, -9.0), (panel_w + px, -9.0), (panel_w + px, 10.0),
            (-panel_w + px, 10.0)], BRASS_DARK, INK, 1.0)
    c.poly([(-panel_w + 2.0 + px, -6.0), (panel_w - 2.0 + px, -6.0),
            (panel_w - 2.0 + px, 8.0), (-panel_w + 2.0 + px, 8.0)], "#21383d", BRASS, 0.8)
    c.line([(-panel_w + 3.0 + px, -4.0), (panel_w - 3.0 + px, -4.0)], GLASS, 1.0)
    c.disk((px, -4.0), 1.8, BRASS, BRASS_DARK, 0.6)



def _apron_art(c: PartScene, frontness: float) -> None:
    w = 10.0 + 3.0 * frontness
    c.poly([(-w, -3.0), (w, -3.0), (w + 2.0, 10.0),
            (w - 2.0, 13.0), (-w + 2.0, 13.0), (-w - 2.0, 10.0)], ROSE_DARK, INK, 1.1)
    c.poly([(-w + 1.0, -2.0), (w - 1.0, -2.0), (w, 9.0), (-w, 9.0)], ROSE, None, 0.0)
    c.line([(-w + 2.0, 0.0), (w - 2.0, 0.0)], ROSE_LIGHT, 0.9)
    for x in (-w * 0.48, w * 0.48):
        c.poly([(x - 3.2, 2.0), (x + 3.2, 2.0), (x + 2.8, 7.0), (x - 2.8, 7.0)], PORCELAIN_SHADE, INK, 0.7)
    c.disk((0.0, 5.0), 2.1, BRASS_LIGHT, INK, 0.7)
    c.line([(-w + 2.5, 10.0), (w - 2.5, 10.0)], PORCELAIN_LIGHT, 0.7)


def _head_art(c: PartScene, yaw: float, blink: float, head_turn: float) -> None:
    front = abs(math.sin(math.radians(yaw)))
    facing = 1 if math.cos(math.radians(yaw)) >= 0 else -1
    w = 11.8 + 1.5*front
    c.oval((0,0),w,12.4,BRASS_DARK,INK,1.4)
    c.oval((facing*(1-front)*1.3,-.4),w-1.8,10.8,PORCELAIN_SHADE,INK,.8)
    c.oval((facing*(1-front)*1.9,-1.3),w-2.8,9.5,PORCELAIN,None)
    c.oval((-w*.25,-5.6),w*.40,2.5,PORCELAIN_LIGHT,None)
    # Small sculpted nose, chin seam and friendly eyebrows.
    nose = facing*(8.2*(1-front))
    c.poly([(nose-1.7,-.9),(nose+facing*2.8,1.5),(nose,3.0),(nose-1.3,2.1)],PORCELAIN_LIGHT,PORCELAIN_SHADE,.55)
    eyes = [facing*4.8] if front<.38 else [-4.4*front+facing*(1-front)*3,4.4*front+facing*(1-front)*3]
    for x in eyes:
        c.line([(x-2.2,-4.3),(x-.2,-5.0),(x+2.,-4.4)],BRASS_DARK,.75)
        if blink>.5: c.line([(x-1.9,-.7),(x+1.9,-.7)],TEAL_DARK,1.0)
        else:
            c.oval((x,-.6),2.2,2.8,TEAL_DARK,INK,.55)
            c.oval((x+.1,-.6),1.5,2.,GLASS,None)
            c.disk((x-.4,-1.4),.65,GLASS_LIGHT,None)
    mouth=facing*3.5*(1-front)
    c.line([(mouth-2.8,4.4),(mouth-.9,5.5),(mouth+1.1,5.5),(mouth+2.8,4.4)],BRASS_DARK,.95)
    c.line([(-w*.58,7.7),(0,9.5),(w*.58,7.7)],PORCELAIN_SHADE,.6)
    for x in (-w*.58,w*.58):
        c.oval((x,3.3),1.5,.8,ROSE_LIGHT,None)


def _cap_art(c: PartScene, yaw: float) -> None:
    frontness = math.sin(math.radians(yaw))
    c.poly([(-10.0, -7.0), (-8.0, -13.0), (5.0, -14.0), (10.0, -8.0),
            (8.0, -5.0), (-9.0, -5.0)], BRASS, INK, 1.2)
    c.line([(-7.0, -10.0), (5.0, -11.0)], BRASS_LIGHT, 1.2)
    c.line([(-1.0, -12.2), (-1.0, -5.8)], BRASS_DARK, 0.8)
    c.line([(-3.6, -9.0), (1.2, -9.0)], BRASS_DARK, 0.8)
    c.disk((0.0, -14.0), 2.1 + 0.8 * frontness, ROSE, INK, 0.8)
    c.disk((0.0, -14.0), 0.8, PORCELAIN_LIGHT, None, 0.0)


def _pendulum_art(c: PartScene) -> None:
    c.line([(0.0, 0.0), (0.0, 10.0)], BRASS_DARK, 2.2)
    c.line([(-0.8, 0.0), (-0.8, 8.0)], BRASS_LIGHT, 0.8)
    c.oval((0.0, 11.0), 3.0, 3.6, BRASS, INK, 1.0)
    c.oval((-0.8, 10.0), 1.1, 1.4, BRASS_LIGHT, None, 0.0)


def _kettle_art(c: PartScene, facing: float = 1.0) -> None:
    c.oval((0.0, 0.0), 7.5, 7.0, BRASS, INK, 1.2)
    c.oval((-1.5, -2.0), 4.0, 2.4, BRASS_LIGHT, None, 0.0)
    c.poly([(x*facing,y) for x,y in [(5.0, -2.5), (11.0, -5.0), (10.0, -1.0), (5.5, 1.0)]], BRASS_DARK, INK, 0.9)
    c.line([(x*facing,y) for x,y in [(-5.0, -4.0), (-8.0, -7.0), (-10.0, -5.0), (-7.0, 1.0), (-4.0, 2.0)]], BRASS, 1.2)
    c.poly([(-4.0, -7.0), (4.0, -7.0), (3.0, -9.0), (-3.0, -9.0)], BRASS_DARK, INK, 0.8)
    c.disk((0.0, -10.0), 1.6, ROSE, INK, 0.6)


def _tray_art(c: PartScene) -> None:
    c.poly([(-10.0, 1.0), (10.0, 1.0), (8.0, 4.0), (-8.0, 4.0)], STEEL, INK, 1.0)
    c.line([(-8.0, 1.0), (8.0, 1.0)], PORCELAIN_LIGHT, 0.8)
    c.line([(-6.0, 3.0), (6.0, 3.0)], STEEL, 0.7)


def _cup_art(c: PartScene) -> None:
    c.poly([(-3.5, -4.0), (3.5, -4.0), (2.8, 3.0), (-2.8, 3.0)], PORCELAIN, INK, 0.8)
    c.line([(-3.0, -2.5), (3.0, -2.5)], ROSE, 0.8)
    c.oval((4.0, -0.5), 2.2, 2.6, PORCELAIN, INK, 0.7)


def _steam_art(c, strength: float) -> None:
    alpha = round(100 + 130 * clamp(strength))
    colour = (245, 234, 210, alpha)
    c.line([(-2.0, 5.0), (-4.0, 1.0), (-1.0, -3.0), (-2.0, -8.0)], colour, 1.4)
    c.line([(2.0, 4.0), (4.0, 0.0), (2.0, -4.0), (5.0, -9.0)], colour, 1.2)
    c.line([(0.0, 4.0), (1.2, 1.0), (-1.0, -2.2), (0.8, -6.5)], colour, 1.0)


def _world_segment(c, name, a, b, radius, fill, light, dark, key):
    _segment(c, name, a, b, radius, fill, light, dark, key=key)


def view_frame(q: Pose, yaw: float, *, mirrored: bool = False):
    c = PartScene(__import__(__name__, fromlist=["x"]), subpixel=True)
    yaw = -yaw if mirrored else yaw
    frontness = abs(math.sin(math.radians(yaw)))
    backness = 0.0
    root_x = FRAME_SIZE[0] - CENTER_X if mirrored else CENTER_X
    root_y = GROUND - 7.0 + q.bob + 3.0 * q.dead
    root = (root_x, root_y)
    direction = math.cos(math.radians(yaw))
    facing = -1.0 if direction < 0 else 1.0
    width_scale = 0.82 + 0.18 * frontness
    # The torso and head share a real FK hierarchy. The shoulders and hips
    # stay attached while the body leans and the character changes view.
    sk = RIG.world(
        {"torso": q.tilt, "head": q.head_turn},
        root=root,
        offsets={
            "near_shoulder": (3.0 * direction + 8.0 * frontness, -1.0),
            "far_shoulder": (-3.0 * direction - 8.0 * frontness, -1.0),
            "near_hip": (3.0 * direction + 6.0 * frontness, 0.0),
            "far_hip": (-3.0 * direction - 6.0 * frontness, 0.0),
        },
    )
    torso = sk["torso"].origin
    head = sk["head"].origin
    yaw_key = round(yaw, 3)
    def draw_leg(side: str, hip_name: str, far: bool) -> None:
        hip = sk[hip_name].origin
        stride_phase = q.gait
        step = math.cos(stride_phase + (math.pi if far else 0.0)) * (7.0 * q.stride)
        lift = max(0.0, -math.sin(stride_phase + (math.pi if far else 0.0))) * (7.0 * q.stride)
        foot_goal = (hip[0] + facing * (step + (0.5 if far else 4.0)), GROUND - 5.0 - lift + q.dead * 3.0)
        knee, ankle = two_bone_ik_points(hip, foot_goal, 12.0, 12.0, bend=1.0 * facing,
                                         fold_margin=0.5, extension_margin=0.8)
        _world_segment(c, f"{side}_thigh", hip, knee, 4.0, BRASS_DARK if far else BRASS, BRASS_LIGHT, BRASS_DARK,
                       (f"{side}_thigh", "segment"))
        _joint(c, f"{side}_knee", knee, 3.4, key=(f"{side}_knee",))
        _world_segment(c, f"{side}_shin", knee, ankle, 3.0, STEEL if far else BRASS_DARK, BRASS_LIGHT, BRASS_DARK,
                       (f"{side}_shin", "segment"))
        _foot(c, f"{side}_foot", ankle, -2.0 if far else 0.0, key=(f"{side}_foot",),facing=facing)

    def draw_arm(side: str, shoulder_name: str, far: bool) -> tuple[float, float]:
        shoulder = sk[shoulder_name].origin
        if far:
            goal = (shoulder[0] - direction * (17.0 + 2.0 * q.gesture) - 9.0 * frontness,
                    shoulder[1] + 16.0 - 7.0 * q.gesture)
        else:
            goal = (shoulder[0] + direction * (20.0 + 1.0 * q.pour) + 9.0 * frontness,
                    shoulder[1] + 17.0 - 14.0 * q.pour)
        elbow, hand = two_bone_ik_points(shoulder, goal, 15.0, 14.0,
                                         bend=1.0 if far else -1.0,
                                         fold_margin=0.8, extension_margin=0.8)
        arm_fill = BRASS_DARK if far else BRASS
        _world_segment(c, f"{side}_upper_arm", shoulder, elbow, 3.1, arm_fill, BRASS_LIGHT, BRASS_DARK,
                       (f"{side}_upper_arm", "segment"))
        _joint(c, f"{side}_elbow", elbow, 3.0, key=(f"{side}_elbow",))
        _world_segment(c, f"{side}_forearm", elbow, hand, 2.6, STEEL if far else BRASS, BRASS_LIGHT, BRASS_DARK,
                       (f"{side}_forearm", "segment"))
        _joint(c, f"{side}_hand", hand, 2.8, key=(f"{side}_hand",))
        return hand

    # The far limbs are behind the enamel body.
    draw_leg("far", "far_hip", True)
    far_hand = draw_arm("far", "far_shoulder", True)
    # Torso shell, chest window and apron.
    torso_width = (13.0 + 1.0 * frontness) * width_scale
    with c.part("torso", at=torso, degrees=sk["torso"].angle, key=("torso", yaw_key, backness > 0.45)):
        _torso_art(c, frontness, backness, torso_width)
    # Pendulum swings in the chest window. It is a separate moving part.
    pendulum_at = sk["torso"].to_world((0.0, -6.0))
    with c.part("pendulum", at=pendulum_at, degrees=sk["torso"].angle + q.pendulum, key=("pendulum",)):
        _pendulum_art(c)
    apron_at = sk["torso"].to_world((0.0, 11.0))
    with c.part("apron", at=apron_at, degrees=sk["torso"].angle, key=("apron", yaw_key)):
        _apron_art(c, frontness)
    # Head shell, face, cap and a small gear at the side.
    head_at = (head[0] + 2.0 * math.cos(math.radians(yaw)), head[1] - 1.0)
    with c.part("head", at=head_at, degrees=sk["head"].angle, key=("head", yaw_key, q.blink > 0.5, round(q.head_turn, 2))):
        _head_art(c, yaw, q.blink, q.head_turn)
    cap_at = sk["head"].to_world((2.0*direction,-7.0))
    with c.part("head_cap", at=cap_at, degrees=sk["head"].angle, key=("head_cap", yaw_key)):
        _cap_art(c, yaw)
    gear_x = head_at[0] - (10.0 + 2.0*frontness) * facing
    gear_at = (gear_x, head_at[1] + 1.0)
    with c.part("head_gear", at=gear_at, degrees=q.head_turn * 0.35, key=("head_gear",)):
        for ang in range(0, 360, 45):
            ax = 4.2 * math.cos(math.radians(ang))
            ay = 4.2 * math.sin(math.radians(ang))
            c.poly([(ax - 0.8, ay - 0.8), (ax + 0.8, ay - 0.8), (ax + 0.8, ay + 0.8), (ax - 0.8, ay + 0.8)], BRASS_DARK, None, 0.0)
        c.disk((0.0, 0.0), 4.0, BRASS_DARK, INK, 0.9)
        c.disk((0.0, 0.0), 2.4, BRASS, BRASS_LIGHT, 0.7)
        c.disk((0.0, 0.0), 0.8, TEAL_DARK, None, 0.0)
    # The near limbs are in front of the body.
    draw_leg("near", "near_hip", False)
    near_hand = draw_arm("near", "near_shoulder", False)
    # The far hand carries the tray. The near hand holds the kettle.
    tray_at = (far_hand[0] - 1.0 * facing, far_hand[1] - 3.0)
    with c.part("tray", at=tray_at, degrees=-4.0 * q.gesture, key=("tray",)):
        _tray_art(c)
    with c.part("cup", at=(tray_at[0], tray_at[1] - 5.0), degrees=0.0, key=("cup",)):
        _cup_art(c)
    kettle_at = (near_hand[0] + facing * 4.0, near_hand[1] - 4.0)
    with c.part("kettle", at=kettle_at, degrees=8.0 * q.pour * facing, key=("kettle", facing)):
        _kettle_art(c, facing)
    if q.steam > 0.03:
        steam_at = (kettle_at[0] + facing * 10.0, kettle_at[1] - 7.0)
        with c.part("steam", at=steam_at, degrees=-12.0 * q.pour, key=("steam", round(q.steam * 4))):
            _steam_art(c, q.steam)
    return c.finish(ground_lock=True)


def _render_frame(row: str, i: int, n: int):
    source = MIRROR_OF.get(row, row)
    if source == "turnaround":
        yaw = TURN_YAWS[n-1-i if row in MIRROR_OF else i]
        return view_frame(pose(source, i, n), yaw)
    # Opposite-facing art is explicit; mirror_of selects it rather than flipping it.
    return view_frame(pose(source, i, n), 180.0 - SIDE_YAW if row in MIRROR_OF else SIDE_YAW)


ACTOR_METADATA = {
    "actor": {"character_id": "npc_automaton_cafe_keeper", "display_name": "Tilda"},
    "body": {"body_plan": "Biped", "body_kind": "Standard", "mass_class": "Small",
             "locomotion_hint": "Walk", "traits": ["automaton", "clockwork", "cafe", "townsfolk"]},
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["townsfolk", "automaton", "peaceful", "machine", "cafe"],
    "animation_bindings": {
        "default": {"animation": "idle", "events": []},
        "locomotion.walk": {"animation": "walk", "events": []},
        "locomotion.turnaround": {"animation": "turnaround", "events": []},
        "interaction.talk": {"animation": "talk", "events": []},
        "interaction.use": {"animation": "interact", "events": []},
        "combat.hurt": {"animation": "hit", "events": []},
        "combat.death": {"animation": "death", "events": []},
    },
}


def render(out_dir: str | Path, **opts):
    del opts
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    frame_transform: dict = {}
    outputs = build_sheet(
        target=TARGET_NAME,
        rows=ROWS,
        render_fn=_render_frame,
        out_dir=out_dir,
        frame_size=FRAME_SIZE,
        auto_crop=False,
        actor_metadata=ACTOR_METADATA,
        sits_on_ground=True,
        body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h),
        animation_key_map={row: row for row, _, _ in BASE_ROWS},
        mirror_of=MIRROR_OF,
        parts=True,
        frame_transform_out=frame_transform,
        track_parents=TRACK_PARENTS,
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, _render_frame, outputs, frame_transform, out_dir,
                                 tween_rows=[r for r, _, _ in ROWS if MIRROR_OF.get(r, r) in LOOPS], track_parents=TRACK_PARENTS)
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    return [Path(outputs[key]) for key in keys if outputs.get(key)] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
