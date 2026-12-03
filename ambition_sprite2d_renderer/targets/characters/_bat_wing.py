"""Articulated membrane wings for flying foxes and other bats.

A planar sweep alone looks like a hinged paper fan. Here the elbow, wrist
and three phalanges of each membrane-bearing digit have fixed spatial
lengths. A recovery stroke flexes the digits out of the wing plane; the
orthographic projection shortens them without scaling the bones. Curved
membrane panels share their boundaries with the corresponding digits.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from ...authoring.rig import add, lerp_point, rotate_point
from ...core.curves import bezier, catmull_rom_path

Point = tuple[float, float]
Point3 = tuple[float, float, float]


@dataclass(frozen=True)
class WingAnatomy:
    humerus: float = 12.0
    forearm: float = 13.0
    # Digits II--V, in order from the leading to the trailing edge.
    finger_lengths: tuple[float, ...] = (20.0, 25.5, 29.5, 32.0)
    finger_angles: tuple[float, ...] = (-72.0, -99.0, -131.0, -164.0)
    phalanges: tuple[float, ...] = (.48, .32, .20)
    thumb: float = 5.0


@dataclass(frozen=True)
class WingPose:
    sweep: float = 74.0
    elbow: float = .15
    wrist: float = 0.0
    spread: float = 1.0
    curl: float = .15
    bank: float = 15.0
    camber: float = 1.0


@dataclass(frozen=True)
class WingBones:
    shoulder: Point3
    elbow: Point3
    wrist: Point3
    digits: tuple[tuple[Point3, ...], ...]
    thumb: Point3


def _extend(p: Point3, length: float, heading: float, elevation: float = 0.) -> Point3:
    a, e = math.radians(heading), math.radians(elevation)
    span = length * math.cos(e)
    return (p[0] + span * math.cos(a), p[1] + span * math.sin(a),
            p[2] + length * math.sin(e))


def solve(anatomy: WingAnatomy, pose: WingPose) -> WingBones:
    """Solve all bones in wing-local space before camera projection."""
    root = (0., 0., 0.)
    elbow = _extend(root, anatomy.humerus, -58. + 25. * pose.elbow)
    wrist = _extend(elbow, anatomy.forearm, -82. - 52. * pose.elbow,
                    12. * pose.elbow)
    # Fold the hand around the wrist, not around the shoulder. Progressive
    # distal flexion and a slight digit-to-digit lag preserve the fan order.
    fan_center = -118.
    digits = []
    for i, (length, heading) in enumerate(zip(anatomy.finger_lengths,
                                               anatomy.finger_angles, strict=True)):
        direction = fan_center + (heading - fan_center) * pose.spread + pose.wrist
        curl = pose.curl * (.82 + .06 * i)
        chain = [wrist]
        for j, fraction in enumerate(anatomy.phalanges):
            chain.append(_extend(chain[-1], length * fraction,
                                 direction - j * (5. + 17. * curl),
                                 curl * (12. + 42. * j)))
        digits.append(tuple(chain))
    thumb = _extend(wrist, anatomy.thumb, -12. + pose.wrist, 14. * pose.curl)
    return WingBones(root, elbow, wrist, tuple(digits), thumb)


def project(point: Point3, shoulder: Point, pose: WingPose) -> Point:
    """Orthographic view of the membrane with a local roll and sweep."""
    x, y, z = point
    bank = math.radians(pose.bank)
    return add(shoulder, rotate_point((x, y * math.cos(bank) + z * math.sin(bank)),
                                      -pose.sweep))


def scallop(a: Point, b: Point, wrist: Point, amount: float) -> list[Point]:
    """A curved free membrane edge, with both ends attached to the skeleton."""
    return bezier(a, lerp_point(a, wrist, amount), lerp_point(b, wrist, amount), b, n=12)


@dataclass(frozen=True)
class WingSurface:
    arm: tuple[Point, ...]
    ribs: tuple[tuple[Point, ...], ...]
    thumb: Point
    panels: tuple[tuple[Point, ...], ...]


def surface(anatomy: WingAnatomy, pose: WingPose, shoulder: Point,
            ankle: Point) -> WingSurface:
    """Create contiguous membrane panels, including the ankle attachment.

    Panels are individual surfaces instead of one potentially self-crossing
    polygon: a folded wing may overlap itself without punching holes in the
    membrane. The smoothed ribs pass through each actual projected joint.
    """
    bones = solve(anatomy, pose)
    def p(q: Point3) -> Point:
        return project(q, shoulder, pose)
    arm = tuple(catmull_rom_path([p(bones.shoulder), p(bones.elbow), p(bones.wrist)],
                                closed=False, steps=8))
    wrist = arm[-1]
    ribs = tuple(tuple(catmull_rom_path([p(q) for q in chain], closed=False, steps=6))
                 for chain in bones.digits)
    panels = [arm + (ankle,)]
    # Broad membrane behind the arm, stretching between digit V and ankle.
    edge = scallop(ribs[-1][-1], ankle, wrist, .25 + .10 * pose.camber)
    panels.append(ribs[-1] + tuple(edge[1:]))
    # Interdigital membranes. Draw trailing panels first, so a folded
    # leading edge can overlap rather than turn inside-out.
    for i in reversed(range(len(ribs) - 1)):
        a, b = ribs[i], ribs[i+1]
        edge = scallop(a[-1], b[-1], wrist, .18 + .15 * pose.camber + .025 * i)
        panels.append(a + tuple(edge[1:]) + b[-2::-1])
    return WingSurface(arm, ribs, p(bones.thumb), tuple(panels))
