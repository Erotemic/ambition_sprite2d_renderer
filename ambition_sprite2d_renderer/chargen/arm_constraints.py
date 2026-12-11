"""Opt-in, collision-aware *authoring* of unoccupied humanoid arms.

A two-link solution is not necessarily a useful pose. Search its elbow
circle, constrain the wrist axis, test the complete limb against an explicit
clearance model, and reject an infeasible goal rather than stretching or
silently moving it. All coordinates are cm in the rest trunk frame (l,y,z).

The obstacles are conservative proxies, not a mesh of the animated artwork.
In particular an authored head needs its own bounds, and moving hair/cloth,
other limbs, head rotations and per-view raster silhouettes need separate
review. No runtime schema or global default pose behavior changes.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

from .geometry import Vec3, View, add3, sub3, scale3, norm3, cross3
from .pose3d import Hand, RestFrame, solve_reachable3, _arc


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def angle(a, b):
    return math.degrees(math.acos(max(-1., min(1., dot(norm3(a), norm3(b))))))


def mix(a, b, t):
    return add3(a, scale3(sub3(b, a), t))


@dataclass(frozen=True)
class Box:
    """Closed forbidden box, in the same frame as the arm.

    Inflating every axis by a capsule's radius is conservative for a box:
    a segment outside the inflated box cannot intersect the original box.
    May reject a legitimate near-corner contact; never treats a missed
    centreline sample as clearance. Tangency is considered an intersection.
    """
    name: str
    lo: Vec3
    hi: Vec3

    def __post_init__(self):
        if not all(math.isfinite(a) and math.isfinite(b) and a < b
                   for a, b in zip(self.lo, self.hi)):
            raise ValueError('invalid clearance box: '+self.name)

    def hits(self, a: Vec3, b: Vec3, radius: float) -> bool:
        enter, leave = 0., 1.
        for x, y, lo, hi in zip(a, b, self.lo, self.hi):
            lo, hi = lo-radius, hi+radius
            d = y-x
            if abs(d) < 1e-10:
                if not lo <= x <= hi:
                    return False
                continue
            p, q = sorted(((lo-x)/d, (hi-x)/d))
            enter, leave = max(enter, p), min(leave, q)
            if enter > leave:
                return False
        return True


@dataclass(frozen=True)
class Prism:
    """Convex slab represented by unit-normal supporting half-planes.

    A capsule can be rejected conservatively by clipping its centerline
    against the slab offset by the capsule radius along every plane normal.
    """
    name: str
    planes: tuple[tuple[Vec3, float], ...]

    def hits(self, a, b, radius):
        enter, leave = 0., 1.
        d = sub3(b, a)
        for normal, limit in self.planes:
            p, v = dot(normal, a)-limit-radius, dot(normal, d)
            if abs(v) < 1e-10:
                if p > 0.:
                    return False
                continue
            t = -p/v
            if v > 0.:
                leave = min(leave, t)
            else:
                enter = max(enter, t)
            if enter > leave:
                return False
        return True


def loft_bounds(loft, name, *, step, pad=0.):
    """Rest-surface envelope from sampled loft rings, including relief.

    Convex transverse slabs (rather than a single cylinder or AABB) better
    distinguish a shoulder attachment from the front and back of a torso.
    They bound the sampled surface with author padding, not arbitrary
    continuous bump functions or moving garments.
    """
    if step <= 0. or pad < 0.:
        raise ValueError('invalid loft sampling parameters')
    n = max(1, math.ceil((loft.bottom-loft.top)/step))
    out = []
    normals = [(math.cos(i*math.tau/16), 0., math.sin(i*math.tau/16)) for i in range(16)]
    for i in range(n):
        y0 = loft.top+(loft.bottom-loft.top)*i/n
        y1 = loft.top+(loft.bottom-loft.top)*(i+1)/n
        pts = [p for t in (0., .25, .5, .75, 1.)
               for _, p in loft.ring(y0+(y1-y0)*t, 48)]
        planes = [((0., -1., 0.), -y0+pad), ((0., 1., 0.), y1+pad)]
        planes.extend((normal, max(dot(normal, p) for p in pts)+pad) for normal in normals)
        out.append(Prism(name, tuple(planes)))
    return tuple(out)


@dataclass(frozen=True)
class ArmLimits:
    # Angles measured from hanging down, straight elbow, straight wrist.
    upper_lift: float = 90.
    elbow_fold: float = 145.
    wrist_bend: float = 40.
    elbow_step: float = 25.  # max direction change per planned sample
    pole_samples: int = 36

    def __post_init__(self):
        if (not 0 < self.upper_lift <= 180 or not 0 < self.elbow_fold < 180
                or not 0 <= self.wrist_bend < 180 or not 0 < self.elbow_step <= 180
                or self.pole_samples < 8):
            raise ValueError('invalid arm limits')


@dataclass(frozen=True)
class ArmModel:
    shoulder: Vec3
    upper: float
    lower: float
    hand_length: float
    upper_radius: float
    lower_radius: float
    hand_radius: float
    shoulder_attachment: float
    torso: tuple[Box | Prism, ...] = ()
    head: tuple[Box | Prism, ...] = ()
    limits: ArmLimits = ArmLimits()
    # Optional visibility floor for the selected authored cameras. A real
    # 3D limb aimed at a camera can otherwise collapse into a tiny elbow
    # cap. Leave empty for clips that deliberately use axial foreshortening.
    views: tuple[View, ...] = ()
    min_projected: tuple[float, float, float] = (.12, .22, .16)

    def __post_init__(self):
        lengths = (self.upper, self.lower, self.hand_length, self.upper_radius,
                   self.lower_radius, self.hand_radius)
        if not all(math.isfinite(x) and x > 0. for x in lengths):
            raise ValueError('invalid arm dimensions')
        if not 0. <= self.shoulder_attachment < self.upper:
            raise ValueError('shoulder attachment must end before elbow')
        if not all(0. <= x < 1. for x in self.min_projected):
            raise ValueError('invalid projected length limits')

    @classmethod
    def from_figure(cls, fig, side, *, torso=None, head=None,
                    garment_pad=None, head_pad=None, shoulder_attachment=None, limits=ArmLimits(),
                    views=(), min_projected=(.12,.22,.16)):
        """Derive bounds from one figure; allow explicit authored-art bounds.

        Garment padding and sleeve radius are allowances, not cloth physics.
        For an actual garment, pass bounds built from its resolved shell.
        """
        if fig.species != 'human' or side not in ('right', 'left'):
            raise ValueError('humanoid arm and valid side required')
        k = fig.k
        r = RestFrame(fig)
        j = fig.joints
        gp = 1.5*k if garment_pad is None else garment_pad
        hp = 2.*k if head_pad is None else head_pad
        if torso is None:
            torso = loft_bounds(fig.torso, 'torso', step=5*k, pad=gp)
        if head is None:
            head = loft_bounds(fig.head, 'head', step=5*k, pad=hp)
        # The cervical base joins the shoulder girdle. Only that lower
        # portion shares the proximal attachment allowance; the upper neck
        # and head must clear even the shoulder-end capsule.
        neck = loft_bounds(fig.neck, 'neck', step=3*k, pad=.5*k)
        torso = tuple(torso) + tuple(b for b in neck if b.planes[1][1] >= fig.y_nb)
        head = tuple(head) + tuple(b for b in neck if b.planes[1][1] < fig.y_nb)
        hand_length = math.dist(j[side+'_wrist'], j[side+'_handtip'])
        attachment = (min(.5*r.ua[side], 3.2*fig.arm_r[0]+gp)
                      if shoulder_attachment is None else shoulder_attachment)
        return cls(j[side+'_shoulder'], r.ua[side], r.fa[side], hand_length,
                   fig.arm_r[0]+.8*k, fig.arm_r[1]+.8*k,
                   max(fig.arm_r[2], .19*hand_length)+.4*k,
                   attachment,
                   tuple(torso), tuple(head), limits, tuple(views), min_projected)


@dataclass(frozen=True)
class ArmGoal:
    """A wrist target or a distal hand landmark with explicit approach axis.

    ``tip`` means the distal end of the nominal hand axis, not an individual
    articulated finger. The author must choose an exterior contact point
    allowing for the hand thickness; the solver never exempts the face.
    """
    point: Vec3
    pole: Vec3
    axis: Vec3 | None = None
    tip: bool = False

    def __post_init__(self):
        if not all(math.isfinite(x) for v in (self.point, self.pole) for x in v):
            raise ValueError('non-finite arm goal')
        if self.axis is not None and (not all(math.isfinite(x) for x in self.axis)
                                      or math.hypot(*self.axis) < 1e-8):
            raise ValueError('invalid hand axis')
        if self.tip and self.axis is None:
            raise ValueError('distal landmark requires an approach axis')

    def wrist(self, model):
        return sub3(self.point, scale3(norm3(self.axis), model.hand_length)) if self.tip else self.point


@dataclass(frozen=True)
class ArmSolution:
    elbow: Vec3
    wrist: Vec3
    axis: Vec3
    pole: Vec3  # perpendicular to the shoulder-to-wrist axis

    def tip(self, model):
        return add3(self.wrist, scale3(self.axis, model.hand_length))

    def hand(self, model):
        """Native Hand pose consumed by the projected FK authoring path."""
        return Hand(sub3(self.wrist, model.shoulder), self.pole, direction=self.axis)


class InfeasibleArm(ValueError):
    """No candidate in the declared search/clearance model meets the goal."""


def violations(model, sol):
    """Report anatomical and whole-segment clearance violations."""
    s, e, w, a = model.shoulder, sol.elbow, sol.wrist, sol.axis
    u, l = sub3(e, s), sub3(w, e)
    issues = []
    if not all(math.isfinite(x) for v in (s,e,w,a,sol.pole) for x in v):
        return ('non-finite solution',)
    if abs(math.hypot(*a)-1.) > 1e-5:
        issues.append('invalid hand axis')
    if abs(math.hypot(*u)-model.upper) > 1e-5 or abs(math.hypot(*l)-model.lower) > 1e-5:
        issues.append('bone length')
    if angle(u, (0., 1., 0.)) > model.limits.upper_lift+1e-7:
        issues.append('shoulder lift')
    if angle(u, l) > model.limits.elbow_fold+1e-7:
        issues.append('elbow fold')
    if angle(l, a) > model.limits.wrist_bend+1e-7:
        issues.append('wrist bend')
    end = sol.tip(model)
    segments = ((s, e, model.upper_radius, 'upper arm'),
                (e, w, model.lower_radius, 'forearm'),
                (w, end, model.hand_radius, 'hand'))
    for i, (p, q, r, name) in enumerate(segments):
        length = math.dist(p, q)
        for view in model.views:
            if math.dist(view.project(p), view.project(q)) < length*model.min_projected[i]-1e-8:
                issues.append(name+' / foreshortened '+view.key)
        # Only the proximal upper arm has a torso attachment exemption.
        # Neither the forearm nor the hand can borrow it, nor can any arm
        # segment borrow it for a head or neck collision.
        pt = mix(p, q, model.shoulder_attachment/model.upper) if i == 0 else p
        for boxes, start in ((model.torso, pt), (model.head, p)):
            blocked = next((box.name for box in boxes if box.hits(start, q, r)), None)
            if blocked is not None:
                issues.append(name+' / '+blocked)
    return tuple(issues)


def _solution(model, wrist, pole, axis=None):
    s = model.shoulder
    elbow, end = solve_reachable3(s, wrist, model.upper, model.lower, pole)
    if math.dist(wrist, end) > 1e-5:
        raise InfeasibleArm('interpolated wrist target outside arm reach')
    if axis is not None and math.hypot(*axis) < 1e-8:
        raise InfeasibleArm('undefined interpolated hand direction')
    line = norm3(sub3(end, s))
    bend = sub3(sub3(elbow, s), scale3(line, dot(sub3(elbow, s), line)))
    return ArmSolution(elbow, end, norm3(axis or sub3(end, elbow)), norm3(bend))


def candidates(model, goal):
    """Deterministic search of the exact two-link elbow circle."""
    s, w = model.shoulder, goal.wrist(model)
    distance = math.dist(s, w)
    if not abs(model.upper-model.lower)+1e-5 < distance < model.upper+model.lower-1e-5:
        raise InfeasibleArm('wrist target outside arm reach (no silent clamping)')
    line = norm3(sub3(w, s))
    p = sub3(goal.pole, scale3(line, dot(goal.pole, line)))
    if math.hypot(*p) < 1e-8:
        ref = tuple(float(i == min(range(3), key=lambda k: abs(line[k]))) for i in range(3))
        p = sub3(ref, scale3(line, dot(ref, line)))
    p = norm3(p)
    q = norm3(cross3(line, p))
    valid, rejected = [], set()
    for i in range(model.limits.pole_samples):
        t = math.tau*i/model.limits.pole_samples
        pole = add3(scale3(p, math.cos(t)), scale3(q, math.sin(t)))
        sol = _solution(model, w, pole, goal.axis)
        issues = violations(model, sol)
        if issues:
            rejected.update(issues)
        else:
            # Distance on the circle from preferred bend; exact goal is held.
            valid.append((1.-dot(pole, p), sol))
    if not valid:
        raise InfeasibleArm('no clear elbow branch: '+', '.join(sorted(rejected)))
    return valid


def solve_arm(model, goal, previous=None):
    """Choose the best feasible elbow, with optional continuity preference."""
    opts = candidates(model, goal)
    def cost(pair):
        bias, sol = pair
        return bias if previous is None else bias + 2.*(math.dist(sol.elbow, previous.elbow)/model.upper)**2
    return min(opts, key=cost)[1]


def _between(model, a, b, t):
    # Match the shared Hand interpolation: shoulder-relative wrist arc,
    # normalized pole blend, explicit hand-direction arc. No view-specific IK.
    s = model.shoulder
    w = add3(s, _arc(sub3(a.wrist, s), sub3(b.wrist, s), t))
    return _solution(model, w, norm3(mix(a.pole, b.pole, t)), norm3(_arc(a.axis, b.axis, t)))


def transition_clear(model, a, b, *, subdivisions=8):
    """Reject branch flips and sample the actual interpolated authoring path.

    This is a sampled transition check, not continuous swept-volume proof.
    """
    if subdivisions < 2:
        raise ValueError('at least two transition subdivisions required')
    s = model.shoulder
    if angle(sub3(a.elbow, s), sub3(b.elbow, s)) > model.limits.elbow_step:
        return False
    if angle(sub3(a.wrist, a.elbow), sub3(b.wrist, b.elbow)) > 2*model.limits.elbow_step:
        return False
    if dot(a.axis, b.axis) < -.999 or dot(a.pole, b.pole) < -.999:
        return False
    try:
        return all(not violations(model, _between(model, a, b, i/subdivisions))
                   for i in range(1, subdivisions))
    except InfeasibleArm:
        return False


def plan_arm_path(model, goals: Sequence[ArmGoal], *, subdivisions=8):
    """Choose a connected path of feasible elbow branches across goals.

    Dynamic programming, not per-frame greedy IK: a preferred branch may
    dead-end at the next goal. Failure identifies the first unreachable
    layer; add an exterior waypoint or change intent instead of permitting
    penetration. The caller supplies wrist/tip waypoints; this does not
    autonomously route a wrist around arbitrary geometry.
    """
    if not goals:
        raise ValueError('arm path requires at least one goal')
    layers = []
    for i, goal in enumerate(goals):
        try:
            opts = candidates(model, goal)
        except InfeasibleArm as ex:
            raise InfeasibleArm(f'goal {i}: {ex}') from ex
        if i == 0:
            layers.append([(bias, sol, None) for bias, sol in opts])
            continue
        prev = layers[-1]
        next_layer = []
        for bias, sol in opts:
            # Try likely parents first; skip more expensive edges once the
            # nonnegative transition cost cannot improve the winner.
            edges = sorted((cost + bias + 4.*(math.dist(sol.elbow, last.elbow)/model.upper)**2, j)
                           for j, (cost, last, _) in enumerate(prev))
            for score, j in edges:
                if transition_clear(model, prev[j][1], sol, subdivisions=subdivisions):
                    next_layer.append((score, sol, j))
                    break
        if not next_layer:
            raise InfeasibleArm(f'goal {i}: no clear transition from preceding goal')
        layers.append(next_layer)
    idx = min(range(len(layers[-1])), key=lambda j: layers[-1][j][0])
    path = []
    for layer in reversed(layers):
        _, sol, idx = layer[idx]
        path.append(sol)
    return tuple(reversed(path))
