"""The 3D hand: one skeleton (``HandSpec``), posed by joint angles
(``HandPose``), seen by a ``Camera``.

The model only PLACES: it gives the joints and which face of each piece
looks at us; ``draw`` paints the 2D parts there. Every pose and view of one
spec is the same hand, so a phalanx in one frame is the same physical piece
in every other.

Hand space (in the spec's units, frame px at ``Camera.scale`` 1): ``u`` from
the wrist along the fingers, ``v`` across the hand (a right hand's index and
thumb on its negative side), ``n`` out of the palm. A finger FLEXES about
its own lateral axis toward ``n``; the thumb OPPOSES by swinging its axis
from beside the index across in front of the palm, flexing toward the
little finger. A LEFT hand is the right one mirrored across ``v``.

The camera: ``u`` points along ``palm_deg`` on screen (0 right, negative
up); ``roll`` turns the hand about ``u`` (0 its palm faces us, 180 its
back); the view is pitched ``pitch`` degrees so depth reads (a fold toward
us rises on screen, away from us drops).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, List, Sequence, Tuple

import numpy as np

Vec = np.ndarray
Point = Tuple[float, float]

FINGER_NAMES = ("index", "middle", "ring", "little")
DIGIT_NAMES = FINGER_NAMES + ("thumb",)


@dataclass(frozen=True)
class FingerSpec:
    name: str
    #: The knuckle's place across the palm (v).
    across: float
    width: float
    #: The three phalanges, knuckle to tip.
    bones: Tuple[float, float, float]


@dataclass(frozen=True)
class HandSpec:
    """The skeleton and proportions: fixed for a character, every pose and
    view drawn from it."""

    fingers: Tuple[FingerSpec, ...] = (
        FingerSpec("index", -9.0, 5.6, (16.0, 11.0, 8.0)),
        FingerSpec("middle", -3.0, 5.8, (17.5, 12.0, 8.5)),
        FingerSpec("ring", 3.0, 5.4, (16.0, 11.0, 8.0)),
        FingerSpec("little", 8.5, 4.8, (12.5, 9.0, 7.0)),
    )
    #: The thumb's root (u, v, n), its metacarpal and two phalanges.
    thumb_root: Tuple[float, float, float] = (5.0, -7.0, 1.5)
    thumb_bones: Tuple[float, float, float] = (9.0, 10.0, 8.0)
    thumb_width: float = 6.2
    #: How far the thumb spreads off the fingers when open (degrees).
    thumb_spread: float = 58.0
    palm_length: float = 26.0
    palm_half_width: float = 9.0
    #: The palm's thickness (n), and how much its back domes across the
    #: knuckles (the metacarpal arch).
    palm_depth: float = 6.0
    palm_arch: float = 1.5
    #: The WRIST STUB: how far the forearm runs back from the heel, and its
    #: half width (v) and half depth (n) where it meets the hand; it
    #: thickens a little toward its far end.
    wrist_length: float = 14.0
    wrist_half_width: float = 6.6
    wrist_half_depth: float = 3.6
    #: How far each finger joint (knuckle, middle, end) bends at a full
    #: curl, and the thumb's (root, knuckle, end).
    #: A full curl lands the fingertips on the palm's face (a fist).
    joint_bend: Tuple[float, float, float] = (90.0, 100.0, 60.0)
    thumb_bend: Tuple[float, float, float] = (10.0, 35.0, 55.0)
    #: How much the fingers fan out from the middle (degrees per unit of v).
    fan: float = 1.2
    handedness: str = "right"

    def scaled(self, length: float = 1.0, width: float = 1.0) -> "HandSpec":
        """The same hand longer/shorter (``length``) and thicker/thinner
        (``width``)."""
        fingers = tuple(replace(f, across=f.across * width, width=f.width * width, bones=tuple(b * length for b in f.bones)) for f in self.fingers)
        r = self.thumb_root
        return replace(self, fingers=fingers, thumb_root=(r[0] * length, r[1] * width, r[2] * width), thumb_bones=tuple(b * length for b in self.thumb_bones),
                       thumb_width=self.thumb_width * width, palm_length=self.palm_length * length, palm_half_width=self.palm_half_width * width,
                       palm_depth=self.palm_depth * width, palm_arch=self.palm_arch * width,
                       wrist_length=self.wrist_length * length, wrist_half_width=self.wrist_half_width * width, wrist_half_depth=self.wrist_half_depth * width)

    def mirrored(self) -> "HandSpec":
        return replace(self, handedness="left" if self.handedness == "right" else "right")

    def finger(self, name: str) -> FingerSpec:
        return next(f for f in self.fingers if f.name == name)


#: Named proportions.
SPECS: Dict[str, HandSpec] = {
    "default": HandSpec(),
    "slender": HandSpec().scaled(1.12, 0.82),
    "broad": HandSpec().scaled(0.92, 1.22),
    "stubby": HandSpec().scaled(0.78, 1.1),
}


@dataclass(frozen=True)
class HandPose:
    """The joint angles. ``curls`` per finger (0 straight, 1 closed, below 0
    bent back), ``thumb`` (it opposes as it curls), ``spread`` (0 natural,
    1 splayed, below 0 together), ``hook`` (0 even, 1 the bend moved into
    the end joints: a claw)."""

    curls: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)
    thumb: float = 0.0
    spread: float = 0.0
    hook: float = 0.0
    #: The wrist's bend, degrees: positive flexes the hand toward its palm
    #: (the forearm comes in from the palm's side), negative bends it back.
    wrist_bend: float = 0.0
    #: Independent thumb crossing: 0 follows the pinch/cupping arc; 1 places
    #: the thumb across the curled fingers for a closed fist. The same bones
    #: and root remain in both poses; only the opposition plane changes.
    thumb_cross: float = 0.0

    def curl(self, name: str) -> float:
        return self.curls[FINGER_NAMES.index(name)]


@dataclass(frozen=True)
class Camera:
    #: Where the wrist is on screen (frame px).
    wrist: Point
    palm_deg: float = 0.0
    roll: float = 0.0
    #: Screen px per hand unit.
    scale: float = 1.0
    pitch: float = 20.0

    def basis(self) -> Tuple[Vec, Vec, Vec]:
        """The hand's u, v, n in camera space (x right, y down, z toward us)."""
        a = math.radians(self.palm_deg)
        u = np.array([math.cos(a), math.sin(a), 0.0])
        perp = np.array([-math.sin(a), math.cos(a), 0.0])
        z = np.array([0.0, 0.0, 1.0])
        r = math.radians(self.roll)
        v = math.cos(r) * perp + math.sin(r) * z
        n = math.cos(r) * z - math.sin(r) * perp
        return u, v, n

    def to_camera(self, local: Sequence[float]) -> Vec:
        u, v, n = self.basis()
        p = local[0] * u + local[1] * v + local[2] * n
        b = math.radians(self.pitch)
        return np.array([p[0], p[1] * math.cos(b) - p[2] * math.sin(b), p[1] * math.sin(b) + p[2] * math.cos(b)])

    def project(self, local: Sequence[float]) -> Point:
        p = self.to_camera(np.asarray(local, float))
        return (self.wrist[0] + p[0] * self.scale, self.wrist[1] + p[1] * self.scale)

    def depth(self, local: Sequence[float]) -> float:
        return float(self.to_camera(np.asarray(local, float))[2])

    def faces_us(self, local_dir: Sequence[float]) -> bool:
        """Whether a surface with this hand-space normal faces the camera."""
        return self.depth(local_dir) > 0.0

    def palm_faces_us(self) -> bool:
        return self.faces_us((0.0, 0.0, 1.0))


@dataclass(frozen=True)
class Digit:
    """One posed digit in hand space: its joints (base to tip), each
    phalanx's PAD normal (the palm side of that piece), its widths."""

    name: str
    joints: List[Vec]
    pads: List[Vec]
    widths: List[float]


def _unit(v: Vec) -> Vec:
    return v / (np.linalg.norm(v) or 1.0)


def _flex(name: str, start: Vec, axis: Vec, toward: Vec, bones, bends, width: float) -> Digit:
    """A chain from ``start`` along ``axis``, joint i folding ``bends[i]``
    degrees toward ``toward`` (perpendicular to ``axis``)."""
    joints, pads = [start], []
    theta = 0.0
    for bone, bend in zip(bones, bends):
        theta += math.radians(bend)
        d = math.cos(theta) * axis + math.sin(theta) * toward
        joints.append(joints[-1] + bone * d)
        pads.append(math.cos(theta) * toward - math.sin(theta) * axis)
    return Digit(name, joints, pads, [width * (1.0 - 0.1 * i) for i in range(len(bones))])


def _mirror(spec: HandSpec, p: Vec) -> Vec:
    return p * np.array([1.0, -1.0, 1.0]) if spec.handedness == "left" else p


#: How a full ``hook`` moves the bend between the joints.
_HOOK = (-0.8, 0.3, 0.6)


def finger(spec: HandSpec, pose: HandPose, name: str) -> Digit:
    f = spec.finger(name)
    curl = pose.curl(name)
    knuckle = np.array([spec.palm_length, f.across, 0.0])
    fan = math.radians(f.across * spec.fan * (1.0 + 1.6 * pose.spread))
    axis = np.array([math.cos(fan), math.sin(fan), 0.0])
    bends = [b * curl * (1.0 + pose.hook * h) if curl >= 0 else b * curl * (0.5 if i else 1.0) for i, (b, h) in enumerate(zip(spec.joint_bend, _HOOK))]
    d = _flex(name, knuckle, axis, np.array([0.0, 0.0, 1.0]), f.bones, bends, f.width)
    return Digit(name, [_mirror(spec, j) for j in d.joints], [_mirror(spec, p) for p in d.pads], d.widths)


def thumb(spec: HandSpec, pose: HandPose) -> Digit:
    """The thumb: open, it spreads off the index side, a little palmward;
    curling swings its axis across in front of the palm toward the little
    finger (opposition) and folds its joints."""
    spread = math.radians(spec.thumb_spread * (1.0 + 0.3 * pose.spread))
    open_axis = _unit(np.array([math.cos(spread), -math.sin(spread), 0.3]))
    opposed = _unit(np.array([0.55, 0.45, 0.7]))
    t = max(0.0, min(1.0, pose.thumb))
    cross = max(0.0, min(1.0, pose.thumb_cross))
    # The ordinary opposition plane can pinch the index finger, but at a
    # full fist it bends the thumb backward toward the wrist/little finger.
    # Rotating that plane independently keeps a fist's thumb ACROSS the
    # proximal fingers without changing finger curls or the pinch solver.
    normal_axis = _unit((1 - t) * open_axis + t * opposed)
    across_axis = _unit(np.array([0.95, 0.05, 0.48]))
    axis = _unit((1 - cross) * normal_axis + cross * across_axis)
    normal_want = np.array([0.0, 1.0, 0.6])
    across_want = np.array([0.2, 0.96, 0.25])
    want = _unit((1 - cross) * normal_want + cross * across_want)
    toward = _unit(want - np.dot(want, axis) * axis)
    # A crossing thumb mostly flexes at its MCP and IP rather than
    # rotating the whole ray back from its basal joint.
    factors = (1 - cross, 1 - 0.08 * cross, 1 - 0.38 * cross)
    bends = [bend * pose.thumb * factor for bend, factor in zip(spec.thumb_bend, factors)]
    d = _flex("thumb", np.array(spec.thumb_root), axis, toward, spec.thumb_bones, bends, spec.thumb_width)
    return Digit("thumb", [_mirror(spec, j) for j in d.joints], [_mirror(spec, p) for p in d.pads], d.widths)


def digits(spec: HandSpec, pose: HandPose) -> Dict[str, Digit]:
    out = {name: finger(spec, pose, name) for name in FINGER_NAMES}
    out["thumb"] = thumb(spec, pose)
    return out


def _outline_uv(spec: HandSpec) -> Tuple[List[Tuple[float, float]], int, int]:
    """The palm's rounded outline in (u, v), right-handed: up the index
    side past the thumb's mound, along the knuckle edge (a little beyond
    each knuckle, dipping between them), down the little finger's bulging
    edge, round the heel. Returns it and the knuckle edge's first and last
    index."""
    h, length = spec.palm_half_width, spec.palm_length
    fs = spec.fingers
    lo, hi = fs[0].across - 3.0, fs[-1].across + 3.0
    pts = [(1.0, -0.95 * h), (length * 0.3, -h - 1.2), (length * 0.62, lo - 0.4), (length - 1.5, lo)]
    first = len(pts) - 1
    for k, f in enumerate(fs):
        pts.append((length + 2.2, f.across))
        if k + 1 < len(fs):
            pts.append((length + 1.2, (f.across + fs[k + 1].across) / 2))
    pts.append((length - 1.5, hi))
    last = len(pts) - 1
    pts += [(length * 0.62, hi + 0.3), (length * 0.3, 0.5 * (h + hi) + 1.0), (1.0, 0.95 * h), (-1.5, 0.5 * h), (-2.2, 0.0), (-1.5, -0.5 * h)]
    return pts, first, last


def palm_face(spec: HandSpec, front: bool) -> List[Vec]:
    """The palm's outline on its FRONT (palm) face or its back, in hand
    space; the back domes over the metacarpals."""
    pts, _, _ = _outline_uv(spec)
    half = spec.palm_depth / 2
    out = []
    for u, v in pts:
        if front:
            n = half
        else:
            w = max(0.0, 1.0 - (v / (spec.palm_half_width + 3.0)) ** 2)
            n = -half - spec.palm_arch * w * min(1.0, max(0.0, u / spec.palm_length) * 1.5)
        out.append(_mirror(spec, np.array([u, v, n])))
    return out


def knuckle_edge(spec: HandSpec, front: bool) -> List[Vec]:
    """The knuckle edge of a face, index side to little."""
    _, first, last = _outline_uv(spec)
    return palm_face(spec, front)[first:last + 1]


def palm_outline(spec: HandSpec) -> List[Vec]:
    """The palm's outline at its middle depth (n 0)."""
    return [_mirror(spec, np.array([u, v, 0.0])) for u, v in _outline_uv(spec)[0]]


def face_depth(spec: HandSpec, cam: "Camera") -> float:
    """The n of the palm face the camera sees."""
    return spec.palm_depth / 2 if cam.palm_faces_us() else -spec.palm_depth / 2


def local(spec: HandSpec, u: float, v: float, n: float = 0.0) -> Vec:
    """A hand-space point given in RIGHT-hand terms (mirrored for a left)."""
    return _mirror(spec, np.array([u, v, n], float))


def forearm(spec: HandSpec, pose: HandPose, ring: int = 16) -> Tuple[List[Vec], List[Vec], Vec, Vec]:
    """The WRIST STUB in hand space: its ring where it meets the heel, its
    ring at its far end (each ``ring`` points round), and the two rings'
    centres. It leaves the heel along the wrist's bend."""
    b = math.radians(pose.wrist_bend)
    axis = np.array([-math.cos(b), 0.0, math.sin(b)])
    across = np.array([0.0, 1.0, 0.0])
    up = np.array([math.sin(b), 0.0, math.cos(b)])
    near_c = np.array([2.0, 0.0, 0.0])
    far_c = near_c + axis * (spec.wrist_length + 2.0)

    def circle(c: Vec, grow: float) -> List[Vec]:
        out = []
        for k in range(ring):
            t = 2 * math.pi * k / ring
            out.append(c + across * math.cos(t) * spec.wrist_half_width * grow + up * math.sin(t) * spec.wrist_half_depth * grow)
        return out

    return circle(near_c, 1.0), circle(far_c, 1.12), near_c, far_c


class HandGeometry:
    """Solve the hand once in hand space. Use the joints in each view."""

    def __init__(self, spec: HandSpec, pose: HandPose) -> None:
        self.spec = spec
        self.pose = pose
        self.digits = digits(spec, pose)

    def thumb_web(self) -> List[Vec]:
        spec = self.spec
        root, knuckle = self.digits["thumb"].joints[:2]
        index = _mirror(spec, np.array([spec.palm_length, spec.fingers[0].across, 0.0]))
        heel = _mirror(spec, np.array([spec.palm_length * 0.3, -spec.palm_half_width, spec.thumb_root[2]]))
        return [root, knuckle, (knuckle + index) / 2, index, heel]

    def grip(self) -> Vec:
        """Get the center of the grip in hand space."""
        mids = [self.digits[name].joints[1] for name in FINGER_NAMES]
        return np.mean(mids, axis=0) + np.array([0.0, 0.0, 5.0])

    def landmarks(self, cam: Camera) -> Dict[str, Point]:
        """Project the joints, tips, palm, grip and forearm endpoints."""
        spec = self.spec
        out = {"wrist": cam.project((0.0, 0.0, 0.0)), "palm": cam.project(local(spec, spec.palm_length * 0.55, 0.0))}
        for name, digit in self.digits.items():
            for i, joint in enumerate(digit.joints):
                out[f"{name}_{i}"] = cam.project(joint)
            out[f"{name}_tip"] = out[f"{name}_{len(digit.joints) - 1}"]
        out["grip"] = cam.project(self.grip())
        out["forearm"] = cam.project(forearm(spec, self.pose, 4)[3])
        return out

    def in_front_of_palm(self, point: Sequence[float], palm_front: bool) -> bool:
        """Check which side of the palm contains this hand-space point."""
        side = 1.0 if palm_front else -1.0
        return bool(point[2] * side >= -0.25 * self.spec.palm_depth)

    def layers(
        self,
        palm_front: bool,
        depth: Callable[[Sequence[float]], float],
        *,
        tip_fade: float = 0.0,
        held_at: Sequence[float] | None = None,
    ) -> tuple[list[tuple[float, str, int]], list[tuple[float, str, int]]]:
        """Get sorted (depth, digit, segment) layers on each side of the palm."""
        behind, front = [], []
        for name, digit in self.digits.items():
            n = len(digit.joints) - 1
            keep = n * (1.0 - tip_fade)
            for i in range(n):
                if i >= keep:
                    continue
                mid = (digit.joints[i] + digit.joints[i + 1]) / 2
                group = front if self.in_front_of_palm(mid, palm_front) else behind
                group.append((depth(mid), name, i))
        if held_at is not None:
            center = np.asarray(held_at, float)
            group = front if self.in_front_of_palm(center, palm_front) else behind
            group.append((depth(center), "held", -1))
        return sorted(behind), sorted(front)

    def paint_order(self, cam: Camera, tip_fade: float = 0.0, held_at: Sequence[float] | None = None) -> list[tuple[str, int]]:
        """Get the draw order for the digits, palm and held item."""
        behind, front = self.layers(cam.palm_faces_us(), cam.depth, tip_fade=tip_fade, held_at=held_at)
        return [(name, i) for _, name, i in behind] + [("palm", -1)] + [(name, i) for _, name, i in front]


def landmarks(spec: HandSpec, pose: HandPose, cam: Camera) -> Dict[str, Point]:
    """Solve the hand and project its landmarks in one view."""
    return HandGeometry(spec, pose).landmarks(cam)
