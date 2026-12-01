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
from ...chargen.geometry import Loft, RingKey, View, gauss, hull, loft_region, wrap180
from ...authoring.part_scene import PartScene

TARGET_NAME = "automaton_cafe_keeper"
FRAME_SIZE = (144, 160)
GROUND = 148.0
CENTER_X = 72.0
BODY_BOX = (53.0, 54.0, 91.0, 148.0)
SIDE_YAW = 0.0
TURN_YAWS = tuple(i * 22.5 for i in range(9))
BASE_ROWS = [
    ("idle", 12, 110),
    ("walk", 12, 82),
    ("turnaround", len(TURN_YAWS), 40),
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
    "head_gear_left": "head",
    "head_gear_right": "head",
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
    length = max(3.0, round(math.hypot(dx, dy) * 2) / 2)
    angle = math.degrees(math.atan2(dy, dx))
    inset = min(2., length * .25)
    trim = min(3., length * .35)
    with c.part(name, at=((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5), degrees=angle, key=(*key, length)):
        c.poly([(-length * .5 + inset, -radius), (length * .5 - inset, -radius * .82),
                (length * .5, 0), (length * .5 - inset, radius * .82),
                (-length * .5 + inset, radius)], fill, INK, 1.25)
        c.line([(-length * .5 + trim, -radius * .38), (length * .5 - trim, -radius * .3)], light, 1.)
        c.line([(-length * .5 + trim, radius * .55), (length * .5 - trim, radius * .5)], dark, 1.)


def _joint(c: PartScene, name: str, at: tuple[float, float], radius: float, *, key: tuple) -> None:
    with c.part(name, at=at, key=key):
        c.disk((0.0, 0.0), radius, BRASS_DARK, INK, 1.1)
        c.disk((0.0, 0.0), radius * 0.66, BRASS, BRASS_DARK, 0.8)
        c.disk((-radius * 0.18, -radius * 0.18), radius * 0.19, BRASS_LIGHT, None, 0.0)


def _foot(c: PartScene, name: str, at: tuple[float,float], angle: float, *, key: tuple, yaw: float) -> None:
    # The same solid shoe rotates into its frontal toe, not a mirrored side
    # silhouette that changes sign at 90 degrees.
    view = View("shoe", 90.-yaw, "Shoe", pitch=8.)
    def shell(profile):
        return hull(view.project((l*width,y,z)) for z,y,width in profile for l in (-1,1))
    with c.part(name,at=at,degrees=angle,key=(*key,round(yaw,3))):
        c.poly(shell([(-5,-3.5,3.7),(1.8,-3.5,3.8),(3.4,-1.7,4.),(8.1,-.4,4.2),
                      (10,2,3.4),(8.8,5,3.6),(-4.7,5,4.),(-6,2,3.8)]),TEAL_DARK,INK,1.1)
        c.poly(shell([(-4,-2.6,3.3),(1.4,-2.6,3.4),(3,-.8,3.6),(7.8,.5,3.7),
                      (8.6,2,3.2),(-4.6,2,3.4)]),TEAL,None)
        c.poly(shell([(-3.2,-2.1,2.8),(1,-2.1,2.8),(3.1,.3,2.8),(7.1,1.,2.5),
                      (6.7,1.5,2.5),(-3.,-1.5,2.8)]),TEAL_LIGHT,None)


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


# A single porcelain automaton head, shared by every view. The nose is
# relief on the same loft, not an independently repositioned 2D triangle.
HEAD = Loft([
    RingKey(-12.5, 0., 0., 0.),
    RingKey(-10., 8.5, 7.5, 7.8),
    RingKey(-6., 11.8, 10.8, 10.2),
    RingKey(-1., 12.5, 11.5, 10.8),
    RingKey(4., 11.7, 10.5, 10.0),
    RingKey(8.5, 9.1, 8.4, 7.9),
    RingKey(11.5, 4.9, 4.8, 4.5),
    RingKey(12.5, 0., 0., 0.),
], forward_bumps=[lambda a, y: 2.9 * gauss(wrap180(a), 0., 13.) * gauss(y, .65, 2.4)],
    shape_preserving=True)


def _head_view(yaw: float) -> View:
    # This actor uses 0=right, 90=front, 180=left. Chargen uses 0=front.
    return View("tilda", 90. - yaw, "Tilda", pitch=0.)


def _head_art(c: PartScene, yaw: float, blink: float) -> None:
    """Paint a fixed surface in the visible arc of the actual head loft.

    Each mark has an angular position and height, independent of the view.
    The shared ring renderer clips marks at the silhouette. In particular an
    eye narrows, is partly occluded, and vanishes; its counterpart is never
    synthesized at a yaw threshold. The head is a local flipbook part.
    """
    view = _head_view(yaw)

    def patch(color, y0, y1, margin=None, edge=None, width=1.):
        for pts in loft_region(view, HEAD, y0, y1, margin, step=.25):
            c.poly(pts, color, edge, width)

    def ellipse(a0, y0, da, dy):
        return lambda a, y: 1. - (wrap180(a-a0)/da)**2 - ((y-y0)/dy)**2

    def mark(a0, y0, da, dy, color):
        patch(color, y0-dy, y0+dy, ellipse(a0,y0,da,dy))

    # Bronze shell behind a broad, smoothly curved porcelain faceplate.
    patch(BRASS_DARK, HEAD.top, HEAD.bottom, edge=INK, width=1.25)
    patch(BRASS, -11.8, 11.6, ellipse(180., -.3, 130., 11.5))
    mark(0., -.1, 108., 11.55, INK)
    mark(0., -.1, 105., 11.05, PORCELAIN_SHADE)
    mark(0., -.7, 101., 10.1, PORCELAIN)
    mark(0., -6.5, 56., 2.5, PORCELAIN_LIGHT)
    # Both eyes are permanently defined on the surface, including glints.
    for side in (-1, 1):
        alpha = side * 31.
        mark(alpha, -4.8, 13., .65, BRASS_DARK)
        if blink > .5:
            mark(alpha, -1.25, 11., .65, TEAL_DARK)
        else:
            mark(alpha, -1.25, 12.2, 2.95, INK)
            mark(alpha, -1.25, 10.1, 2.4, TEAL_DARK)
            mark(alpha, -1.25, 7.4, 1.95, GLASS)
            mark(alpha-2.3, -2.15, 3., .72, GLASS_LIGHT)
        mark(side*49., 3.35, 8.5, .9, ROSE_LIGHT)
    # Nose shading follows the protruding part of the actual loft; a
    # crescent under it and a small central highlight retain the profile.
    mark(0., 1.75, 12., 1.25, PORCELAIN_SHADE)
    mark(0., .25, 9.5, 1.55, PORCELAIN_LIGHT)
    # Smile is a curved surface stripe, clipped exactly like the eyes.
    def smile(a, y):
        u = wrap180(a) / 28.
        return min(1.-abs(u), .46-abs(y-(5.0-1.5*u*u)))
    patch(BRASS_DARK, 3.0, 5.65, smile)
    # Thin lower porcelain/chassis seam, not a screen-space smile duplicate.
    patch(PORCELAIN_SHADE, 8.1, 10.0,
          lambda a,y: min(1.-abs(wrap180(a))/63., .28-abs(y-(9.2-.95*(wrap180(a)/63.)**2))))


def _cap_art(c: PartScene, yaw: float) -> None:
    # A round brass cap with a fixed central ornament; symmetric front view.
    c.oval((0.,-6.6),10.4,3.3,BRASS_DARK,INK,1.)
    c.poly([(-9.,-7.5),(-7.7,-12.),(-4.,-14.),(4.,-14.),(7.7,-12.),
            (9.,-7.5),(5.,-6.),(-5.,-6.)],BRASS,INK,1.1)
    c.line([(-7.3,-9.2),(-4.,-12.),(2.,-12.8),(6.8,-10.8)],BRASS_LIGHT,1.)
    c.oval((0.,-6.5),9.3,1.4,BRASS_LIGHT,BRASS_DARK,.7)
    c.disk((0.,-14.),2.4,ROSE,INK,.8)
    c.disk((-.6,-14.65),.65,PORCELAIN_LIGHT,None)


def _gear_art(c: PartScene, view: View, side: int) -> None:
    # Two actual ear mechanisms: circular plates on the lateral axis. The
    # projected thickness survives edge-on views at the middle of the turn.
    origin = view.project((side*12.7, .7, -2.6))
    def point(lateral, y, z):
        x0, y0 = view.project((side*lateral, y+.7, z-2.6))
        return x0-origin[0], y0-origin[1]
    def ring(lateral, radius, teeth=False):
        n=32
        return [point(lateral, radius*(1. if not teeth or i%4 in (1,2) else .81)*math.sin(math.tau*i/n),
                      radius*(1. if not teeth or i%4 in (1,2) else .81)*math.cos(math.tau*i/n)) for i in range(n)]
    c.poly(hull(ring(11.9,4.7)+ring(14.1,4.7)),BRASS_DARK,INK,.8)
    # The outward face naturally shrinks to an edge at frontal yaw.
    if view.depth((side,0.,0.)) > 1e-6:
        c.poly(ring(14.1,4.7,True),BRASS,INK,.65)
        c.poly(ring(14.15,2.75),BRASS_LIGHT,BRASS_DARK,.55)
        c.poly(ring(14.2,1.1),TEAL_DARK,None)
    else:
        c.poly(ring(11.9,3.9),BRASS_DARK,None)


def _pendulum_art(c: PartScene, yaw: float, swing: float) -> None:
    """Draw the pendulum in torso-local 3D so it yaws with the housing.

    The pendulum swings in the chest-window plane. When the torso turns toward
    profile, the visible lateral excursion foreshortens instead of remaining a
    screen-space flat decal. The bob also narrows slightly at strong profiles.
    """
    view = View("tilda_torso", 90. - yaw, "TildaTorso", pitch=0.)

    theta = math.radians(swing)
    amp = 4.1
    length = 9.8

    def proj(x: float, y: float, z: float = 0.0) -> tuple[float, float]:
        return view.project((x, y, z))

    pivot = proj(0.0, 0.0, 0.0)
    bob = proj(math.sin(theta) * amp, length, 0.0)
    rod_hi = proj(math.sin(theta) * (amp * 0.13), length * 0.78, 0.0)

    c.line([pivot, bob], BRASS_DARK, 2.0)
    c.line([(pivot[0] - 0.6, pivot[1]), (rod_hi[0] - 0.6, rod_hi[1])], BRASS_LIGHT, 0.8)

    bob_scale = 0.55 + 0.45 * abs(math.sin(math.radians(yaw)))
    bob_w = 1.8 + 1.8 * bob_scale
    bob_h = 3.5
    c.oval(bob, bob_w, bob_h, BRASS, INK, 1.0)
    c.oval((bob[0] - 0.65 * bob_w / 2.6, bob[1] - 1.0), bob_w * 0.34, 1.25, BRASS_LIGHT, None, 0.0)


def _kettle_art(c: PartScene, facing: float = 1.0) -> None:
    c.oval((0.0, 0.0), 7.5, 7.0, BRASS, INK, 1.2)
    c.oval((-1.5, -2.0), 4.0, 2.4, BRASS_LIGHT, None, 0.0)
    spout = [(x*facing,y) for x,y in [(5.0,-2.5),(11.0,-5.0),(10.0,-1.0),(5.5,1.0)]]
    if abs(facing)>.05:
        c.poly(spout,BRASS_DARK,INK,.9)
    # At a frontal view its opening is visible end-on.
    c.oval((11.*facing,-4.8),.9+1.5*(1.-abs(facing)),1.3,BRASS_DARK,INK,.6)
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
    view = _head_view(yaw)
    width_scale = 0.82 + 0.18 * frontness
    # The torso and head share a real FK hierarchy. The shoulders and hips
    # stay attached while the body leans and the character changes view.
    # Physical right (kettle/near) and left (tray/far) retain their own
    # local mounts and equipment throughout a turn. "Near" and "far" are
    # stable legacy track IDs, not a choice of which hand holds an object.
    offsets = {}
    for label, sign in (("near",-1),("far",1)):
        for joint, lateral, forward, y in (("shoulder",10.5,4.,-1.),("hip",6.4,2.5,0.)):
            name=f"{label}_{joint}"
            x, _ = view.project((sign*lateral,0.,-sign*forward))
            offsets[name]=(x-RIG.bones[name].offset[0],y)
    sk = RIG.world({"torso": q.tilt, "head": q.head_turn},root=root,offsets=offsets)
    torso = sk["torso"].origin
    head = sk["head"].origin
    yaw_key = round(yaw, 3)
    def local_chain(root, lateral, forward, drop, lengths, bend, fold, extension):
        # Solve the shared two-bone IK in the limb's vertical plane, then
        # project it. Knees do not abruptly reverse bend on crossing front.
        reach = max(.001, math.hypot(lateral,forward))
        knee, tip = two_bone_ik_points((0.,0.),(reach,drop),*lengths,bend=bend,
                                      fold_margin=fold,extension_margin=extension)
        def project(p):
            x,y = view.project((p[0]*lateral/reach,p[1],p[0]*forward/reach))
            return root[0]+x, root[1]+y
        return project(knee),project(tip)

    def draw_leg(side: str, hip_name: str, far: bool) -> None:
        hip = sk[hip_name].origin
        stride_phase = q.gait+(math.pi if far else 0.)
        step = math.cos(stride_phase)*7.*q.stride
        lift = max(0.,-math.sin(stride_phase))*7.*q.stride
        # Signed forward targets use a sagittal plane with a fixed forward
        # axis even when the ankle sweeps behind the hip.
        knee2,ankle2 = two_bone_ik_points((0.,0.),(step+(.5 if far else 4.),
            GROUND-5.-lift+q.dead*3.-hip[1]),12.,12.,bend=1.,fold_margin=.5,extension_margin=.8)
        def project(p):
            dx,dy=view.project((0.,p[1],p[0])); return hip[0]+dx,hip[1]+dy
        knee,ankle=project(knee2),project(ankle2)
        _world_segment(c,f"{side}_thigh",hip,knee,4.,BRASS_DARK if far else BRASS,BRASS_LIGHT,BRASS_DARK,(f"{side}_thigh","segment"))
        _joint(c,f"{side}_knee",knee,3.4,key=(f"{side}_knee",))
        _world_segment(c,f"{side}_shin",knee,ankle,3.,STEEL if far else BRASS_DARK,BRASS_LIGHT,BRASS_DARK,(f"{side}_shin","segment"))
        _foot(c,f"{side}_foot",ankle,0.,key=(f"{side}_foot",),yaw=yaw)

    def draw_arm(side: str, shoulder_name: str, far: bool):
        shoulder=sk[shoulder_name].origin
        lateral=9. if far else -9.
        forward=-(17.+2.*q.gesture) if far else 20.+q.pour
        drop=16.-7.*q.gesture if far else 17.-14.*q.pour
        elbow,hand=local_chain(shoulder,lateral,forward,drop,(15.,14.),-1.,.8,.8)
        arm_fill=BRASS_DARK if far else BRASS
        _world_segment(c,f"{side}_upper_arm",shoulder,elbow,3.1,arm_fill,BRASS_LIGHT,BRASS_DARK,(f"{side}_upper_arm","segment"))
        _joint(c,f"{side}_elbow",elbow,3.,key=(f"{side}_elbow",))
        _world_segment(c,f"{side}_forearm",elbow,hand,2.6,STEEL if far else BRASS,BRASS_LIGHT,BRASS_DARK,(f"{side}_forearm","segment"))
        _joint(c,f"{side}_hand",hand,2.8,key=(f"{side}_hand",))
        return hand

    def draw_side(side):
        far=side=="far"
        draw_leg(side,side+"_hip",far)
        hand=draw_arm(side,side+"_shoulder",far)
        if far:
            tray_at=(hand[0]-direction,hand[1]-3.)
            with c.part("tray",at=tray_at,degrees=-4.*q.gesture,key=("tray",)):
                _tray_art(c)
            with c.part("cup",at=(tray_at[0],tray_at[1]-5.),key=("cup",)):
                _cup_art(c)
        else:
            kettle_at=(hand[0]+4.*direction,hand[1]-4.)
            # Spout/handle project toward a frontal end view instead of
            # abruptly changing side. The round kettle body stays round.
            with c.part("kettle",at=kettle_at,degrees=8.*q.pour*direction,key=("kettle",round(direction,4))):
                _kettle_art(c,direction)
            if q.steam>.03:
                steam_at=(kettle_at[0]+10.*direction,kettle_at[1]-7.)
                with c.part("steam",at=steam_at,degrees=-12.*q.pour,key=("steam",round(q.steam*4))):
                    _steam_art(c,q.steam)

    # Draw depth order from the same yaw as the head. At front the two
    # separate sides are laterally separated and neither hand changes owner.
    back_side,front_side=("far","near") if direction>=0. else ("near","far")
    draw_side(back_side)
    # Torso shell, chest window and apron.
    torso_width = (13.0 + 1.0 * frontness) * width_scale
    with c.part("torso", at=torso, degrees=sk["torso"].angle, key=("torso", yaw_key, backness > 0.45)):
        _torso_art(c, frontness, backness, torso_width)
    # Pendulum swings in the chest window and shares the torso's yaw.
    pendulum_at = sk["torso"].to_world((0.0, -6.0))
    with c.part("pendulum", at=pendulum_at, degrees=sk["torso"].angle,
                key=("pendulum", yaw_key, round(q.pendulum, 2))):
        _pendulum_art(c, yaw, q.pendulum)
    apron_at = sk["torso"].to_world((0.0, 11.0))
    with c.part("apron", at=apron_at, degrees=sk["torso"].angle, key=("apron", yaw_key)):
        _apron_art(c, frontness)
    # Head-local geometry; both physical ears keep stable track identities.
    head_view = _head_view(yaw)
    head_at = sk["head"].to_world((0., -1.))
    def draw_gear(side):
        gx, gy = head_view.project((side*12.7,.7,-2.6))
        at = sk["head"].to_world((gx,gy-1.))
        label = "left" if side > 0 else "right"
        with c.part("head_gear_"+label, at=at, degrees=sk["head"].angle,
                    key=("head_gear",side,yaw_key)):
            _gear_art(c,head_view,side)
    # Far mechanism occludes behind the head. At front both thin rims are
    # visible outside the skull; there is no gear teleport between temples.
    for side in (-1,1):
        if head_view.depth((side,0.,0.)) < -1e-6:
            draw_gear(side)
    with c.part("head", at=head_at, degrees=sk["head"].angle,
                key=("head", yaw_key, q.blink > 0.5)):
        _head_art(c, yaw, q.blink)
    cap_at = sk["head"].to_world((0.,-8.))
    with c.part("head_cap", at=cap_at, degrees=sk["head"].angle, key=("head_cap",)):
        _cap_art(c, yaw)
    for side in (-1,1):
        if head_view.depth((side,0.,0.)) >= -1e-6:
            draw_gear(side)
    draw_side(front_side)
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
        tween_rows=[r for r, _, _ in ROWS if MIRROR_OF.get(r, r) in LOOPS],
        parts=True,
        frame_transform_out=frame_transform,
        track_parents=TRACK_PARENTS,
    )
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, _render_frame, outputs, frame_transform, out_dir,
                                 tween_rows=[r for r, _, _ in ROWS if MIRROR_OF.get(r, r) in LOOPS], track_parents=TRACK_PARENTS)
    keys = ("spritesheet", "yaml", "ron", "actor", "canonical", "canonical_transparent", "preview")
    return [Path(outputs[key]) for key in keys if outputs.get(key)] + list(parts.values())


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
