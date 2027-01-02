from __future__ import annotations

import math
from typing import Callable, Iterable, Protocol, Sequence, Tuple, TypeVar

Point = Tuple[float, float]
Point3 = Tuple[float, float, float]
Color = Tuple[int, int, int, int]


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_clamped(a: float, b: float, t: float) -> float:
    """Interpolate between the endpoints. Clamp the weight to zero through one."""
    return lerp(a, b, clamp(t))


def smoothstep(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smoothstep_between(start: float, end: float, value: float) -> float:
    """Ease from zero to one between the edges. Equal edges give a step."""
    if start == end:
        return float(value >= start)
    return smoothstep((value - start) / (end - start))


def ease_in_out_sine(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return -(math.cos(math.pi * t) - 1.0) / 2.0


def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def vec(length: float, degrees: float) -> Point:
    a = math.radians(degrees)
    return (math.cos(a) * length, math.sin(a) * length)


def direction_degrees(start: Sequence[float], end: Sequence[float]) -> float:
    """Get the screen direction from start to end in clockwise degrees from +X."""
    return math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))


def yaw_camera(yaw: float, center_x: float, *, depth_to_y: float = 0.) -> tuple[
    Callable[[Point3], Point], Callable[[Point3], float]
]:
    """Project lateral, down, forward coordinates with yaw in degrees.

    Greater depth is closer to the camera. Set depth_to_y to shift the
    screen height by a fraction of the camera depth.
    """
    radians = math.radians(yaw)
    sine, cosine = math.sin(radians), math.cos(radians)

    def depth(point: Point3) -> float:
        lateral, _, forward = point
        return forward * cosine - lateral * sine

    def project(point: Point3) -> Point:
        lateral, y, forward = point
        x = center_x + lateral * cosine + forward * sine
        return x, y + depth_to_y * depth(point) if depth_to_y else y

    return project, depth


def add(a: Point, b: Point) -> Point:
    return (a[0] + b[0], a[1] + b[1])


def sub(a: Point, b: Point) -> Point:
    return (a[0] - b[0], a[1] - b[1])


def mul(point: Point, factor: float) -> Point:
    return (point[0] * factor, point[1] * factor)


def norm(point: Point) -> float:
    return math.hypot(*point)


def unit(point: Point, *, min_length: float = 1e-8) -> Point:
    """Normalize a vector. Use the minimum length for a shorter vector."""
    return mul(point, 1 / max(min_length, norm(point)))


def perp(point: Point) -> Point:
    """Turn a vector 90 degrees clockwise in screen coordinates."""
    return (-point[1], point[0])


def outside_polygon(p: Point, poly: Sequence[Point]) -> float:
    """How far ``p`` is outside ``poly`` (0 inside)."""
    inside = False
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]):
            x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if p[0] < x:
                inside = not inside
    if inside:
        return 0.0
    best = math.inf
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ab = sub(b, a)
        t = max(0.0, min(1.0, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / max(1e-9, ab[0] ** 2 + ab[1] ** 2)))
        best = min(best, math.dist(p, (a[0] + ab[0] * t, a[1] + ab[1] * t)))
    return best


def rotate_point(p: Point, degrees: float) -> Point:
    """Turn a point about the origin in screen coordinates, clockwise positive."""
    return rotate_radians(p, math.radians(degrees))


def rotate_radians(p: Point, angle: float) -> Point:
    """Turn a point about the origin. Use clockwise radians."""
    cosine, sine = math.cos(angle), math.sin(angle)
    return (p[0] * cosine - p[1] * sine, p[0] * sine + p[1] * cosine)


def ellipse_points(center: Point, radii: Point, angle: float = 0., *, samples: int = 44) -> list[Point]:
    """Sample clockwise from the local right edge. Do not repeat the first point."""
    angles = (math.tau * i / samples for i in range(samples))
    return _ellipse_path(center, radii, angles, angle)


def ellipse_arc_points(
    center: Point, radii: Point, start: float, end: float, *, steps: int,
) -> list[Point]:
    """Sample an arc in screen radians. Use positive steps and include both endpoints."""
    angles = (lerp(start, end, i / steps) for i in range(steps + 1))
    return _ellipse_path(center, radii, angles, 0.)


def _ellipse_path(center: Point, radii: Point, angles: Iterable[float], rotation: float) -> list[Point]:
    rx, ry = radii
    offsets = ((rx * math.cos(t), ry * math.sin(t)) for t in angles)
    if rotation:
        return [add(center, rotate_point(point, rotation)) for point in offsets]
    return [add(center, point) for point in offsets]


def lerp_tuple(a: Sequence[float], b: Sequence[float], t: float) -> tuple[float, ...]:
    return tuple(lerp(x, y, t) for x, y in zip(a, b))


def lerp_point(a: Point, b: Point, t: float) -> Point:
    """Interpolate two screen coordinates. Weights can extrapolate."""
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def tube_outline(spine: Sequence[Point], half_widths: Iterable[float], lo: float = -1.0, hi: float = 1.0) -> list[Point]:
    """Get the polygon between two half-width fractions of a spine."""
    near, far = [], []
    last = len(spine) - 1
    for index, ((x, y), width) in enumerate(zip(spine, half_widths, strict=True)):
        ax, ay = spine[max(0, index - 1)]
        bx, by = spine[min(last, index + 1)]
        length = math.hypot(bx - ax, by - ay) or 1.0
        dx, dy = -(by - ay) / length * width, (bx - ax) / length * width
        near.append((x + dx * lo, y + dy * lo))
        far.append((x + dx * hi, y + dy * hi))
    return near + far[::-1]


def tapered_tube_outline(spine: Sequence[Point], first: float, last: float, lo: float = -1.0, hi: float = 1.0) -> list[Point]:
    """Get a tube whose half width changes at a constant rate."""
    segments = max(1, len(spine) - 1)
    widths = (first + (last - first) * i / segments for i in range(len(spine)))
    return tube_outline(spine, widths, lo, hi)


def frame_phase(index: int | float, count: int, loop: bool) -> float:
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


class _PhaseKey(Protocol):
    @property
    def at(self) -> float: ...

    @property
    def ease(self) -> str: ...


_PoseKey = TypeVar("_PoseKey", bound=_PhaseKey)

_POSE_EASES: dict[str, Callable[[float], float]] = {
    "linear": lambda t: t,
    "smooth": smoothstep,
    "in": lambda t: t ** 3,
    "out": ease_out_cubic,
    "in_quad": lambda t: t * t,
    "gather": lambda t: 1.0 - (1.0 - t) ** 2,
}


def sample_pose_keys(
    keys: Sequence[_PoseKey],
    phase: float,
    blend: Callable[[_PoseKey, _PoseKey, float], _PoseKey],
    *,
    minimum_span: float = 1e-6,
) -> _PoseKey:
    """Sample ordered pose keys with the easing of the destination key.

    The caller supplies the phase and decides how to blend each pose field.
    Hold the end poses outside the key range. At a destination key, call
    blend on the segment that ends there. Set minimum_span to zero to use
    the full easing curve even on a short segment.
    """
    if phase <= keys[0].at:
        return keys[0]
    for before, after in zip(keys, keys[1:]):
        if phase <= after.at:
            span = max(minimum_span, after.at - before.at)
            t = (phase - before.at) / span
            return blend(before, after, _POSE_EASES[after.ease](t))
    return keys[-1]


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


def _two_bone_solution(
    root: Point,
    target: Point,
    len1: float,
    len2: float,
    bend: float,
    fold_margin: float,
    extension_margin: float,
    pole: Point | None = None,
) -> Tuple[float, Point, Point]:
    dx, dy = sub(target, root)
    if pole is not None:
        side = dx * pole[1] - dy * pole[0]
        if side != 0.0:
            bend = -side
    span = math.hypot(dx, dy)
    reach = clamp(span, abs(len1 - len2) + fold_margin, len1 + len2 - extension_margin)
    base = math.atan2(dy, dx)
    offset = _bend_offset(len1, len2, reach)
    upper = base - (offset if bend >= 0 else -offset)
    joint = add(root, (math.cos(upper) * len1, math.sin(upper) * len1))
    tip = target if reach == span else add(root, (math.cos(base) * reach, math.sin(base) * reach))
    return upper, joint, tip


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
    upper, joint, tip = _two_bone_solution(root, target, len1, len2, bend, fold_margin, extension_margin)
    lower = math.atan2(tip[1] - joint[1], tip[0] - joint[0])
    return math.degrees(upper), math.degrees(lower)


def two_bone_ik_points(
    root: Point,
    target: Point,
    len1: float,
    len2: float,
    bend: float = 1.0,
    *,
    pole: Point | None = None,
    fold_margin: float = 1e-6,
    extension_margin: float = 1e-6,
) -> Tuple[Point, Point]:
    """Return the world-space middle joint and actual (possibly clamped) tip.

    This is the point-oriented interface to :func:`two_bone_ik`, for direct
    procedural part painters rather than angle-driven skeletons. It uses
    exactly the same solver, bend convention and reach margins. The tip
    is the exact target when it is within reach. Attach hands, feet and
    held objects to the returned tip so they follow the chain at its limits.
    Supply a pole vector to select the side of the joint. Use bend when
    the pole and the aim direction lie on the same line.
    """
    _, joint, tip = _two_bone_solution(root, target, len1, len2, bend, fold_margin, extension_margin, pole)
    return joint, tip


def two_bone_ik_weighted_bend(
    root: Point,
    aim: Point,
    len1: float,
    len2: float,
    bend: float,
    *,
    fold_margin: float = 1e-6,
    extension_margin: float = 1e-6,
) -> tuple[Point, Point]:
    """Scale the perpendicular displacement of the joint by `bend`.

    Supply the root-to-goal vector as `aim`. A zero vector uses +X.
    The sign of `bend` selects the same side as in `two_bone_ik_points`.
    Its magnitude changes only the joint. The tip stays at the solved reach.
    """
    span = norm(aim)
    ux, uy = (aim[0] / span, aim[1] / span) if span else (1.0, 0.0)
    (along, across), (reach, _) = two_bone_ik_points(
        (0.0, 0.0), (span, 0.0), len1, len2,
        fold_margin=fold_margin, extension_margin=extension_margin,
    )
    joint = (root[0] + ux * along - uy * across * bend,
             root[1] + uy * along + ux * across * bend)
    return joint, (root[0] + ux * reach, root[1] + uy * reach)


def two_bone_aim(
    root: Point,
    target: Point,
    len1: float,
    len2: float,
    joint_hint: Point,
    *,
    fold_margin: float = 0.001,
    extension_margin: float = 0.001,
) -> Tuple[Point, Point]:
    """Solve the joint toward a hint point and aim the second segment at the target.

    The joint uses the limited reach of the chain. The direction of the
    second segment uses the original target, including out-of-reach points.
    """
    joint, _ = two_bone_ik_points(
        root, target, len1, len2, bend=-1., pole=sub(joint_hint, root),
        fold_margin=fold_margin, extension_margin=extension_margin,
    )
    dx, dy = sub(target, joint)
    length = max(1e-6, math.hypot(dx, dy))
    return joint, add(joint, (dx / length * len2, dy / length * len2))


def two_bone_ik_spatial(
    root: Point3,
    target: Point3,
    len1: float,
    len2: float,
    pole: Point3,
    *,
    fold_margin: float = 1e-6,
    extension_margin: float = 1e-6,
) -> tuple[Point3, Point3]:
    """Return the joint and tip of a 3D chain. Bend the joint toward the pole vector.

    Use the plane of the root, target, and pole direction. If the target
    equals the root, aim along +X. If the perpendicular component of
    the pole is too small, use a coordinate axis to set the bend plane.
    """
    delta = tuple(t - r for r, t in zip(root, target))
    distance = math.sqrt(sum(component * component for component in delta))
    if distance:
        inverse_distance = 1. / distance
        axis = tuple(component * inverse_distance for component in delta)
    else:
        axis = (1., 0., 0.)

    def perpendicular(vector):
        along = sum(a * v for a, v in zip(axis, vector))
        return tuple(v - a * along for a, v in zip(axis, vector))

    across = perpendicular(pole)
    across_squared = sum(component * component for component in across)
    if across_squared < 1e-8:
        fallback = (1., 0., 0.) if abs(axis[0]) < .8 else (0., 0., 1.)
        across = perpendicular(fallback)
        across_squared = sum(component * component for component in across)
    inverse_across = 1. / math.sqrt(across_squared)
    across = tuple(component * inverse_across for component in across)
    joint, tip = two_bone_ik_points(
        (0., 0.), (distance, 0.), len1, len2, bend=-1.,
        fold_margin=fold_margin, extension_margin=extension_margin,
    )

    def lift(point):
        along, offset = point
        return tuple(r + (along * a + offset * b) for r, a, b in zip(root, axis, across))

    return lift(joint), target if tip[0] == distance else lift(tip)
