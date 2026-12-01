from __future__ import annotations

import math
from typing import Sequence, Tuple

Point = Tuple[float, float]
Color = Tuple[int, int, int, int]


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smoothstep(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_in_out_sine(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return -(math.cos(math.pi * t) - 1.0) / 2.0


def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def vec(length: float, degrees: float) -> Point:
    a = math.radians(degrees)
    return (math.cos(a) * length, math.sin(a) * length)


def add(a: Point, b: Point) -> Point:
    return (a[0] + b[0], a[1] + b[1])


def sub(a: Point, b: Point) -> Point:
    return (a[0] - b[0], a[1] - b[1])


def mul(point: Point, factor: float) -> Point:
    return (point[0] * factor, point[1] * factor)


def norm(point: Point) -> float:
    return math.hypot(*point)


def unit(point: Point) -> Point:
    """Normalize a vector. Limit the divisor to at least 1e-8."""
    return mul(point, 1 / max(1e-8, norm(point)))


def perp(point: Point) -> Point:
    """Turn a vector 90 degrees clockwise in screen coordinates."""
    return (-point[1], point[0])


def rotate_point(p: Point, degrees: float) -> Point:
    """Turn a point about the origin in screen coordinates, clockwise positive."""
    angle = math.radians(degrees)
    cosine, sine = math.cos(angle), math.sin(angle)
    return (p[0] * cosine - p[1] * sine, p[0] * sine + p[1] * cosine)


def lerp_tuple(a: Sequence[float], b: Sequence[float], t: float) -> tuple[float, ...]:
    return tuple(lerp(x, y, t) for x, y in zip(a, b))


def frame_phase(index: int, count: int, loop: bool) -> float:
    """Get the normalized sample time. Only a one-shot samples its endpoint."""
    return index / max(1, count if loop else count - 1)


def smooth_track(t: float, keys: Sequence[Tuple[float, float]]) -> float:
    """Sample ordered scalar keys. Hold the end values outside their span."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (start, before), (end, after) in zip(keys, keys[1:]):
        if t <= end:
            return lerp(before, after, smoothstep((t - start) / (end - start)))
    return keys[-1][1]


def _bend_offset(upper: float, lower: float, reach: float) -> float:
    cosine = (upper * upper + reach * reach - lower * lower) / (2.0 * upper * reach)
    return math.acos(clamp(cosine, -1.0, 1.0))


def two_bone_knee(hip: Point, ankle: Point, thigh: float, shin: float, bend: float = 1.0) -> Point:
    """Find the knee for a side-view leg with an authored ankle position.

    The solver uses the reachable distance to calculate the knee. The caller
    still places the foot at the authored ankle. A positive bend puts a
    downward leg's knee to the right of its hip-to-ankle line.
    """
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    closest = abs(thigh - shin) + 0.001
    farthest = max(closest + 0.001, thigh + shin - 0.001)
    reach = clamp(math.hypot(dx, dy), closest, farthest)
    aim = math.degrees(math.atan2(dy, dx))
    offset = math.degrees(_bend_offset(thigh, shin, reach))
    return add(hip, vec(thigh, aim - bend * offset))


def two_bone_ik(
    root: Point,
    target: Point,
    len1: float,
    len2: float,
    bend: float = 1.0,
    *,
    fold_margin: float = 1e-6,
    extension_margin: float = 1e-6,
) -> Tuple[float, float]:
    """Solve a two-segment chain from ``root`` toward ``target``.

    Returns ``(world_deg_upper, world_deg_lower)``. ``bend=+1`` puts the
    middle joint on the negative-angle side of the root→target line — for
    a downward chain that is the +x side (knees forward for a right-facing
    character). ``bend=-1`` selects the other side. Unreachable targets are
    clamped to the chain's reach (segments straighten / fold).

    ``fold_margin`` and ``extension_margin`` are positive distances in the
    same units as the segment lengths. They keep the solution away from
    the fully folded and fully extended singularities. Authors can request
    larger margins for a limb that should never become perfectly straight.
    The defaults preserve the original solver's behavior."""
    dx, dy = target[0] - root[0], target[1] - root[1]
    d = math.hypot(dx, dy)
    lo = abs(len1 - len2) + fold_margin
    hi = len1 + len2 - extension_margin
    d = clamp(d, lo, hi)
    base = math.atan2(dy, dx)
    a = _bend_offset(len1, len2, d)
    a1 = base - (1.0 if bend >= 0 else -1.0) * a
    joint = add(root, (math.cos(a1) * len1, math.sin(a1) * len1))
    # Aim the lower segment at the *clamped* target so the chain stays
    # consistent even when the requested target was out of reach.
    clamped_target = add(root, (math.cos(base) * d, math.sin(base) * d))
    a2 = math.atan2(clamped_target[1] - joint[1], clamped_target[0] - joint[0])
    return math.degrees(a1), math.degrees(a2)


def two_bone_ik_points(
    root: Point,
    target: Point,
    len1: float,
    len2: float,
    bend: float = 1.0,
    *,
    fold_margin: float = 1e-6,
    extension_margin: float = 1e-6,
) -> Tuple[Point, Point]:
    """Return the world-space middle joint and actual (possibly clamped) tip.

    This is the point-oriented interface to :func:`two_bone_ik`, for direct
    procedural part painters rather than angle-driven skeletons. It uses
    exactly the same solver, bend convention and reach margins. Attach
    hands, feet and held objects to the returned tip, not the requested
    target, so an unreachable goal cannot stretch or detach the chain.
    """
    upper, lower = two_bone_ik(
        root, target, len1, len2, bend=bend,
        fold_margin=fold_margin, extension_margin=extension_margin,
    )
    joint = add(root, vec(len1, upper))
    tip = add(joint, vec(len2, lower))
    return joint, tip
