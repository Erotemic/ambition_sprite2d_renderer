"""The hand: handgen's skeleton (the Dealer's hand) drawn in chargen's paint.

``handgen`` models a hand as a palm slab and five jointed digits posed by
joint angles (``HandSpec``, ``HandPose``). Here that model is placed in the
figure's 3D hand frame (``draw._hand_frame``), projected through the view,
and painted as SVG regions in the house style:

* rounded 3D palm rings and swept ellipsoidal finger pads, projected in
  the actual hand frame, including near-axial and mirrored views;
* a strong union silhouette and selective overlap contours per digit;
  no ink rings at individual joints;
* a swept wrist bridge shares the forearm's projected section and replaces
  the proximal heel of the palm; the common section has no transverse ink.
  A glove has a short, separately inked cuff.

The wrist frame follows the forearm. For a held item, roll the palm in
3D about that longitudinal axis so the projected grip points
``ITEM_REST_ANGLE`` above forward (the game's contract). Preserve the
item socket and fit the proximal artwork to the actual forearm section.

At sprite size a finger is two or three pixels wide: what the model buys is
the silhouette (knuckles, a thumb, a heel that flares out of the wrist) and
the right order of fingers and palm in every view, not finger detail.
"""

from __future__ import annotations

import math
from typing import List, Optional, Sequence
from dataclasses import dataclass, replace

from ..handgen.model import HandGeometry, HandPose, SPECS
from ..handgen.poses import POSES
from .drawkit import Ctx
from .geometry import Point, Vec3, add3, clip_convex, hull, lerp, norm3, scale3, smoothstep, sub3
from .limbs import arm_profile
from .svgout import FINE, El, mix, shade, style

#: The hand shapes a chargen hand can be drawn in (``handgen.poses``). The
#: rest shape (a loose fist, ready for an item) is ``grasp``.
SHAPES = {
    "grasp": POSES["grasp"],
    "point": POSES["point"],
    "fist": replace(POSES["fist"], spread=-.38),
    "open": HandPose((.04, .08, .12, .19), .19, spread=.54, thumb_cross=.03),
    "relaxed": POSES["relaxed"],
}
REST_SHAPE = "grasp"

#: Width multiplier relative to handgen's default adult hand. Family and
#: character build also contribute; the crew retains its broad hand style.
WIDTH = 1.04


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _sub2(a: Point,b: Point) -> Point:
    return a[0]-b[0],a[1]-b[1]


def _dot2(a: Point,b: Point) -> float:
    return a[0]*b[0]+a[1]*b[1]


def _clip_plane(poly: Sequence[Point], origin: Point, normal: Point, offset: float) -> list[Point]:
    """Keep the portion of a painted pad on the lit side of its tangent."""
    if not poly:
        return []
    out = []
    a = poly[-1]
    da = _dot2(_sub2(a, origin), normal) - offset
    for b in poly:
        db = _dot2(_sub2(b, origin), normal) - offset
        if (da >= 0.) != (db >= 0.):
            t = da / (da-db)
            out.append((lerp(a[0],b[0],t),lerp(a[1],b[1],t)))
        if db >= 0.:
            out.append(b)
        a, da = b, db
    return out


def _unit2(p: Point) -> Point:
    length=math.hypot(*p)
    return (p[0]/length,p[1]/length) if length>1e-8 else (0.,1.)


@dataclass(frozen=True)
class WristBridge:
    left: list[Point]
    right: list[Point]

    @property
    def polygon(self) -> list[Point]:
        return self.left+self.right[::-1]


def wrist_bridge(ctx: Ctx,side: str,heel: Point,palm_axis: Point,palm_radius: float,*,gloved: bool) -> WristBridge:
    """A swept bridge from forearm to palm, using the existing wrist pivot.

    Sample a cubic centerline with the forearm and palm as its end tangents.
    The cross sections start at the exact skin radius. A glove's cuff starts
    a short distance up the forearm and adds its own material allowance.
    """
    profile=arm_profile(ctx.fig,side,False)
    assert profile is not None
    W=ctx.p(profile.b);E=ctx.p(profile.a)
    u=_unit2(_sub2(W,E))
    t0=.94 if gloved else 1.
    a=profile.center(ctx.view,t0)
    r0=profile.projected_radius(ctx.view,t0)+(.36*ctx.fig.k if gloved else 0.)
    r1=palm_radius
    # Avoid a reversed cubic if the drawn heel nearly coincides with the
    # wrist after grip-angle alignment. The palm itself covers the end.
    dist=math.dist(a,heel)
    tangent=min(dist*.31,r0*1.35)
    b=(a[0]+u[0]*tangent,a[1]+u[1]*tangent)
    c=(heel[0]-palm_axis[0]*tangent,heel[1]-palm_axis[1]*tangent)
    left,right=[],[]
    for i in range(9):
        t=i/8; m=1-t
        center=tuple(m**3*A+3*m*m*t*B+3*m*t*t*C+t**3*D for A,B,C,D in zip(a,b,c,heel))
        dv=tuple(m*m*(B-A)+2*m*t*(C-B)+t*t*(D-C) for A,B,C,D in zip(a,b,c,heel))
        direction=_unit2(dv)
        # Wrist outline rotates gradually toward the palm instead of the
        # hull abruptly picking one of two tangent points.
        if _dot2(direction,u)<-.2:
            direction=_unit2((lerp(u[0],palm_axis[0],t),lerp(u[1],palm_axis[1],t)))
        n=(-direction[1],direction[0])
        radius=lerp(r0,r1,t*t*(3-2*t))
        left.append((center[0]+n[0]*radius,center[1]+n[1]*radius))
        right.append((center[0]-n[0]*radius,center[1]-n[1]*radius))
    return WristBridge(left,right)


def _wrist_ink(rail: Sequence[Point],other: Sequence[Point],width: float):
    outside=[]
    for i,((x,y),(X,Y)) in enumerate(zip(rail,other)):
        d=_unit2((x-X,y-Y))
        w=width*lerp(1.,.76,i/(len(rail)-1))
        outside.append((x+w*d[0],y+w*d[1]))
    return list(rail)+outside[::-1]


def _open_palm(poly: Sequence[Point], cut: Point, axis: Point) -> tuple[list[Point],Point,float]:
    """Cut the heel out of a projected convex palm.

    The retained boundary runs from one side of the cut to the other,
    through the knuckles. Its ends are the *actual* projected heel section;
    the wrist bridge replaces the discarded proximal face. No transverse
    ink or duplicate heel volume remains inside the connected hand.
    """
    def distance(q):
        return _dot2(_sub2(q,cut),axis)
    # Pick the crossing from outside to inside, then walk the convex hull.
    n=len(poly)
    for i in range(n):
        a,b=poly[i-1],poly[i]
        if distance(a)<0.<=distance(b):
            break
    else:
        raise ValueError("palm heel section does not cross projected palm")
    def cross(a,b):
        t=distance(a)/(distance(a)-distance(b))
        return lerp(a[0],b[0],t),lerp(a[1],b[1],t)
    path=[cross(a,b)]
    for j in range(n):
        q=poly[(i+j)%n]
        if distance(q)<0.:
            path.append(cross(path[-1],q));break
        path.append(q)
    a,b=path[0],path[-1]
    return path,((a[0]+b[0])*.5,(a[1]+b[1])*.5),math.dist(a,b)*.5


@dataclass(frozen=True)
class GripWristFit:
    """A local, monotone transverse fit of the projected grasp to its wrist.

    The longitudinal coordinate is measured along the actual forearm, not
    the rotated palm. At the heel the section is centered over the forearm;
    at the grip plane the mapping is the identity. The distal grip and item
    orientation therefore do not need a new socket or a changed skeleton.
    """
    wrist: Point
    axis: Point
    heel_station: float
    grip_station: float
    offset: float
    radius: float
    extra_width: float

    @property
    def normal(self) -> Point:
        return -self.axis[1], self.axis[0]

    def point(self, p: Point) -> Point:
        along = _dot2(_sub2(p, self.wrist), self.axis)
        across = _dot2(_sub2(p, self.wrist), self.normal)
        weight = 1. - smoothstep(self.heel_station, self.grip_station, along)
        # The narrow edge-on palm needs a small heel flare, not a pinched
        # connector. Limit the extra width to the heel (even for the thumb).
        lateral = max(-1., min(1., (across - self.offset) / self.radius))
        delta = weight * (-self.offset + self.extra_width * lateral)
        return p[0] + self.normal[0]*delta, p[1] + self.normal[1]*delta

    def path(self, points: Sequence[Point], *, closed: bool = False) -> list[Point]:
        """Sample each edge before fitting, so the heel taper is smooth."""
        if not points:
            return []
        ends = list(points[1:]) + ([points[0]] if closed else [])
        out = []
        for a, b in zip(points, ends):
            n = max(1, math.ceil(math.dist(a, b) / max(.35, self.radius*.45)))
            out.extend(self.point((lerp(a[0], b[0], i/n), lerp(a[1], b[1], i/n))) for i in range(n))
        if not closed:
            out.append(self.point(points[-1]))
        return out


def fit_grasp_palm(ctx: Ctx, side: str, palm: Sequence[Point], grip: Point) -> tuple[GripWristFit, list[Point], Point, float]:
    """Cut and fit a grasp's heel to the same plane as its forearm section.

    Cutting in the palm's rotated frame leaves the heel to one side of the
    wrist, especially in the oblique and profile views. Cut perpendicular to
    the forearm instead, and distribute only the transverse correction over
    the proximal palm. The grip plane and everything beyond it stay fixed.
    """
    profile = arm_profile(ctx.fig, side, False)
    assert profile is not None
    wrist = profile.center(ctx.view, 1.)
    axis = _unit2(_sub2(wrist, profile.center(ctx.view, 0.)))
    normal = (-axis[1], axis[0])
    rw = profile.projected_radius(ctx.view, 1.)
    stations = [_dot2(_sub2(p, wrist), axis) for p in palm]
    lo, hi = min(stations), max(stations)
    grip_station = _dot2(_sub2(grip, wrist), axis)
    # The cut is distal to the wrist and inside the palm, before the grip.
    # Bound it by the actual projected hull for short/foreshortened hands.
    upper = min(hi - .08*(hi-lo), grip_station - .20*rw)
    station = max(lo + .08*(hi-lo), min(.90*rw, upper))
    if station >= grip_station or station <= 0.:
        raise ValueError("grasp palm must extend forward of its wrist and before its grip")
    center = (wrist[0]+station*axis[0], wrist[1]+station*axis[1])
    path, heel, radius = _open_palm(palm, center, axis)
    offset = _dot2(_sub2(heel, center), normal)
    extra_width = max(0., .85*rw-radius)
    fit = GripWristFit(wrist, axis, station, grip_station, offset, radius, extra_width)
    return fit, fit.path(path), center, radius+extra_width


def fit_empty_palm(ctx: Ctx, side: str, palm: Sequence[Point], knuckles: Point):
    """Fit an empty hand's heel to its forearm, without rotating the digits.

    The projected metacarpal arch can push the heel to one side even when
    the underlying hand frame is correctly centered. The same transverse
    mapping as the held grip fades out at the knuckles; neither the hand
    axis nor the distal finger positions move.
    """
    profile = arm_profile(ctx.fig, side, False)
    assert profile is not None
    wrist = profile.center(ctx.view, 1.)
    axis = _unit2(_sub2(wrist, profile.center(ctx.view, 0.)))
    rw = profile.projected_radius(ctx.view, 1.)
    stations = [_dot2(_sub2(p, wrist), axis) for p in palm]
    lo, hi = min(stations), max(stations)
    span = hi - lo
    # The heel is inside the hull and distal to the actual wrist. The
    # proximal deformation must not extend into the fingers.
    grip_station = max(lo + .65*span, _dot2(_sub2(knuckles, wrist), axis))
    station = max(lo + .08*span, min(.82*rw, grip_station - .18*rw))
    station = min(station, hi - .10*span, grip_station - .08*span)
    if not 0. < station < grip_station:
        raise ValueError("empty palm must extend forward of its wrist")
    center = (wrist[0] + station*axis[0], wrist[1] + station*axis[1])
    path, heel, radius = _open_palm(palm, center, axis)
    normal = (-axis[1], axis[0])
    offset = _dot2(_sub2(heel, center), normal)
    extra_width = max(0., .90*rw - radius)
    fit = GripWristFit(wrist, axis, station, grip_station, offset, radius, extra_width)
    return fit, fit.path(path), center, radius+extra_width


def orient_grasp_frame(view, frame, grip: Vec3, angle: float):
    """Roll an orthonormal wrist frame to meet the projected item angle.

    The projected grip axis is a linear combination of the two transverse
    axes. Choose its roll by intersecting that plane with the desired
    screen direction, rather than rotating the fingers away from the arm.
    Roll about a longitudinal line through the item socket so the grip
    stays in the same place relative to the hand model. Axial views retain
    the true foreshortened grip.
    """
    W, u, v, w, L = frame
    if abs(view.s) <= .5:
        return frame
    target = (math.cos(math.radians(angle)), -math.sin(math.radians(angle)))
    pv, pw = view.project(v), view.project(w)
    a = pv[0]*target[1] - pv[1]*target[0]
    b = pw[0]*target[1] - pw[1]*target[0]
    if math.hypot(a,b) < 1e-8:
        return frame
    roll = math.atan2(-a,b)
    c, s = math.cos(roll), math.sin(roll)
    vr = add3(scale3(v,c),scale3(w,s))
    if _dot2(view.project(vr),target) < 0.:
        c, s = -c,-s
        vr = scale3(vr,-1.)
    wr = add3(scale3(w,c),scale3(v,-s))
    # Retain the socket's local coordinates under the change of basis.
    delta = sub3(grip,W)
    rotated = add3(scale3(u,_dot(delta,u)),
                   add3(scale3(vr,_dot(delta,v)),scale3(wr,_dot(delta,w))))
    origin = add3(W,sub3(delta,rotated))
    return origin,u,vr,wr,L


def orient_open_frame(view, frame, side: str, *, natural: bool = False, show_volume: bool = False):
    """Orient the open hand without reflecting its chirality or moving its wrist.

    A broad palm silhouette can be seen from either face. For natural social
    gestures select the hemisphere nearest the unrolled anatomical thumb axis,
    instead of forcing the palm toward the camera (which can put the thumb
    below the extended fingers). Grasp/item frames are a separate contract.
    """
    W, u, rest_v, _, L = frame
    cam = (-view.s, 0.0, view.c)
    off = sub3(cam, scale3(u, _dot(cam, u)))
    if math.sqrt(_dot(off, off)) <= .2:
        return frame
    w = norm3(off)
    v = _cross(w, u)
    if side == "left":
        v = scale3(v, -1.)
    if natural and _dot(v, rest_v) < -1e-8:
        v, w = scale3(v, -1.), scale3(w, -1.)
    if natural and show_volume:
        # Retain part of the anatomical roll instead of making every
        # open hand a camera-facing billboard. At most 23 degrees away
        # from the readable pose; the wrist, handedness and axis stay put.
        angle=.25*math.atan2(_dot(w,rest_v),_dot(v,rest_v))
        c,s=math.cos(angle),math.sin(angle)
        v,w=add3(scale3(v,c),scale3(w,s)),add3(scale3(w,c),scale3(v,-s))
    return W, u, v, w, L


def graceful_rest_pose():
    """Resting fingers: index extended, successive fingers softly curled."""
    return HandPose((.18,.24,.31,.39),.54,spread=-.04,thumb_cross=.27)


def graceful_rest_frame(frame):
    """A modest anatomical wrist roll, showing the knuckles instead of an
    edge-on palm in front view. One body-space rotation for every camera;
    the thumb turns inward and the wrist axis and handedness are unchanged.
    """
    W,u,v,w,L = frame
    angle = math.radians(27.)
    c, s = math.cos(angle), math.sin(angle)
    return W,u,add3(scale3(v,c),scale3(w,s)),add3(scale3(w,c),scale3(v,-s)),L


def graceful_rest_spec(spec):
    """Keep the wrist length while rounding the palm, finger pads and thumb.
    Width at the knuckles and digit padding are independent; the latter
    keeps the small projected fingers from reading as disconnected claws.
    """
    spec = spec.scaled(1., 1.12)
    return replace(spec, palm_depth=spec.palm_depth*1.18,
                   fingers=tuple(replace(f,width=f.width*1.14) for f in spec.fingers),
                   thumb_width=spec.thumb_width*1.09)


def padded_hand_spec(spec, *, empty: bool, graceful: bool = False):
    """CharGen's softer adult hand, using HandGen's actual digit skeleton.

    For empty hands a little more of the fixed hand length belongs to the
    palm and a little less to the fingers. Held grips keep their existing
    skeletal proportions. In both cases broad finger pads and a thicker
    palm replace the narrow, nearly cylindrical digit silhouette.
    """
    palm = spec.palm_length * (1.25 if empty else 1.)
    mid = sum(spec.finger("middle").bones)
    length_scale = (mid + spec.palm_length - palm) / mid
    pad = 1.22 if graceful else 1.32
    return replace(spec, palm_length=palm,
                   palm_half_width=spec.palm_half_width*1.12,
                   palm_depth=spec.palm_depth*1.95,
                   palm_arch=spec.palm_arch*1.32,
                   fingers=tuple(replace(f, width=f.width*pad,
                                         bones=tuple(b*length_scale for b in f.bones))
                                 for f in spec.fingers),
                   thumb_width=spec.thumb_width*1.32,
                   # Keep the grasp's finger placement around its socket.
                   fan=spec.fan*(.88 if empty else 1.))



def palm_rings(spec, *, closed=False):
    """A rounded metacarpal volume in hand space, not two flat face plates.

    The proximal rings taper toward the wrist. The distal ring reaches the
    finger roots and rounds over them; depth is largest across the fleshy
    centre. Each ring is shared by every camera and mirrored geometrically.
    """
    L, h, d = spec.palm_length, spec.palm_half_width, spec.palm_depth*.5
    span = max(h, max(abs(f.across)+f.width*.47 for f in spec.fingers))
    handed = -1. if spec.handedness == 'left' else 1.
    for t, width, thick, back in ((-.085,.20,.30,0.),(0.,.56,.63,0.),
            (.20,.77,.88,.08),(.48,.92,1.,.13),(.76,1.,.98,.16),
            (.96,1.,.82,.15),(1.065,.84,.55,.08),(1.12,.52,.25,0.)):
        ring=[]
        for i in range(24):
            a = i*math.tau/24
            # A gently squared cross section gives a broad lit plane and
            # rounded thenar/hypothenar sides, without flat edges.
            c, q = math.cos(a), math.sin(a)
            v = math.copysign(abs(c)**.78,c)*span*width*handed
            n = math.copysign(abs(q)**.83,q)*d*thick - back*spec.palm_arch
            # Closed fingers form the distal crown themselves. End the
            # metacarpal mass at the knuckle rather than burying them.
            u = (min(t,.87)+max(0.,t-.87)*.53 if closed else t)*L
            ring.append((u,v,n))
        yield ring


def palm_volume(spec, *, closed=False):
    """The rounded palm surface, in the same hand-space coordinates."""
    return [p for ring in palm_rings(spec,closed=closed) for p in ring]


def palm_light_points(rings, project, light_dir, camera_dir, *, threshold):
    """Project the lit part of the actual curved palm surface.

    The light and camera are in hand-local coordinates. Interpolate the
    threshold between adjacent surface samples rather than quantizing
    the cel boundary to the mesh's angular sampling. The drawing uses
    one broad connected lit plane over a shadow base, not tiny polygons.
    """
    centers=[(ring[0][0],sum(q[1] for q in ring)/len(ring),
              sum(q[2] for q in ring)/len(ring)) for ring in rings]
    def score(i,j):
        ring=rings[i]; count=len(ring); p=ring[j]
        tu=sub3(rings[min(i+1,len(rings)-1)][j],rings[max(i-1,0)][j])
        tv=sub3(ring[(j+1)%count],ring[(j-1)%count])
        normal=norm3(_cross(tu,tv))
        if _dot(normal,sub3(p,centers[i])) < 0.:
            normal=scale3(normal,-1.)
        return min(_dot(normal,light_dir)-threshold,_dot(normal,camera_dir))
    scores=[[score(i,j) for j in range(len(ring))] for i,ring in enumerate(rings)]
    points=[]
    for i,ring in enumerate(rings):
        for j,p in enumerate(ring):
            a=scores[i][j]
            if a>=0.:
                points.append(project(p))
            for ii,jj in ((i,(j+1)%len(ring)),(i+1,j)):
                if ii==len(rings):
                    continue
                b=scores[ii][jj]
                if (a>=0.) != (b>=0.):
                    t=a/(a-b)
                    q=rings[ii][jj]
                    points.append(project(tuple(lerp(x,y,t) for x,y in zip(p,q))))
    return points


def ellipsoid_outline(center, axes, radii, project, *, samples=24):
    """Support points of a projected 3D ellipsoid, including axial views.

    Project the three scaled axes, then evaluate the ellipse's support in
    each screen direction. No special-case screen circle or fixed-width
    capsule when the bone points toward the camera.
    """
    c = project(center)
    vectors = [_sub2(project(add3(center,scale3(a,r))),c)
               for a,r in zip(axes,radii)]
    out = []
    for i in range(samples):
        t = i*math.tau/samples
        direction = (math.cos(t),math.sin(t))
        weights = [_dot2(v,direction) for v in vectors]
        support = math.sqrt(sum(w*w for w in weights))
        if support > 1e-9:
            out.append(tuple(c[j]+sum(v[j]*w for v,w in zip(vectors,weights))/support
                             for j in range(2)))
    return out


def rounded_phalanx(digit, i, project):
    """A tapered, thick finger pad swept between two rounded joint volumes."""
    a,b = tuple(digit.joints[i]),tuple(digit.joints[i+1])
    axis = norm3(sub3(b,a))
    pad = norm3(tuple(digit.pads[i]))
    across = norm3(_cross(axis,pad))
    r0 = digit.widths[i]*.5
    r1 = (digit.widths[i+1] if i+1 < len(digit.widths) else digit.widths[-1]*.92)*.5
    # Broad soft pads have comparable depth to width. The end cap is
    # elongated along the bone, so a near-axial finger becomes a short
    # oval rather than a narrow line or an arbitrary projected circle.
    axes = (axis,across,pad)
    points=[]
    for center,r in ((a,r0),(b,r1)):
        center = add3(center,scale3(pad,r*.13))
        points.extend(ellipsoid_outline(center,axes,(r*.83,r,r*1.25),project))
    return hull(points)


def draw_hand_model(ctx: Ctx, side: str, frame, grip: Vec3, k: float, shape: str = REST_SHAPE, *, turn_to: Optional[float]) -> List[El]:
    """The hand of ``side`` in ``shape``, as paint elements.

    ``frame``: (wrist, along the hand, the grip axis, the palm's normal,
    the hand's length) from ``draw._hand_frame``; ``grip``: the grip point
    the drawing turns about; ``k``: the hand's width scale (1 the default
    chargen hand); ``turn_to``: the screen angle (degrees above forward)
    the grip axis is turned to, or None for a hand that holds nothing and
    is not turned (an open hand: its palm is turned to the camera, as a
    wave or a shrug shows it)."""
    fig = ctx.fig
    W, u, v, w, L = frame
    pose = SHAPES[shape]
    # The natural hand policy is an authored empty-hand treatment. Keep
    # held-item fits unchanged. A relaxed tailored glove has softly
    # curled fingers, while an open gesture has distinct digits.
    if turn_to is None and fig.spec.body.open_hand_roll == "natural":
        if shape == "relaxed":
            pose = HandPose((.20,.26,.32,.40),.32,spread=-.10,thumb_cross=.18)
        elif shape == "open":
            pose = HandPose((.04,.08,.12,.20),.19,spread=.52,thumb_cross=.04)
    graceful = (turn_to is None and shape == "relaxed"
                and fig.spec.body.rest_hand_style == "graceful")
    if graceful:
        pose = graceful_rest_pose()
    if turn_to is not None:
        W,u,v,w,L = orient_grasp_frame(ctx.view, frame, grip, turn_to)
    elif graceful:
        W,u,v,w,L = graceful_rest_frame(frame)
    elif shape != "relaxed":
        W, u, v, w, L = orient_open_frame(
            ctx.view, frame, side, natural=fig.spec.body.open_hand_roll == "natural",
            show_volume=shape == "open")
    # The model's hand frame: u along the fingers, V across with the index
    # on its negative side for a right hand (positive for a left), N out of
    # the palm. The thumb and index lie along +v (toward the grip axis).
    if side == "right":
        spec, V = SPECS["default"], scale3(v, -1.0)
    else:
        spec, V = SPECS["default"].mirrored(), v
    # Retain the deliberate chunky proportions of the crew; the adult
    # cast needs a less inflated palm. Match width to body build as well
    # as the family multiplier already supplied by draw.draw_hand.
    width = 1.16 if style().key == "crew" else WIDTH
    spec = spec.scaled(1.0, width * k * (0.82 + 0.18*fig.spec.body.limbs))
    if graceful:
        spec = graceful_rest_spec(spec)
    spec = padded_hand_spec(spec, empty=turn_to is None, graceful=graceful)
    if shape == 'fist':
        # A fighting fist is a packed bundle of pads around the palm, not
        # a narrow empty grip. Broaden its mass without changing lengths,
        # roll or the published socket. The actual held grasp is unchanged.
        spec = replace(spec, palm_half_width=spec.palm_half_width*1.12,
                       palm_depth=spec.palm_depth*1.25,
                       fingers=tuple(replace(f,width=f.width*1.13) for f in spec.fingers),
                       thumb_width=spec.thumb_width*1.08)
    mid = spec.finger("middle")
    s = L / (spec.palm_length + sum(mid.bones))
    st = style()
    ol = st.outline
    # The hand starts where the heel's outline ends at the wrist.
    O = add3(W, scale3(u, 2.2 * s + ol * 0.15))

    def world(p: Sequence[float]) -> Vec3:
        return add3(O, add3(scale3(u, float(p[0]) * s), add3(scale3(V, float(p[1]) * s), scale3(w, float(p[2]) * s))))

    gp = ctx.p(grip)

    def raw_project(p: Sequence[float]) -> Point:
        return ctx.p(world(p))

    fit: GripWristFit | None = None

    def Pl(p: Sequence[float]) -> Point:
        q = raw_project(p)
        return fit.point(q) if fit is not None else q

    def depth(p: Sequence[float]) -> float:
        return ctx.view.depth(world(p))

    palm_front = depth((0.0, 0.0, 1.0)) - depth((0.0, 0.0, 0.0)) > 0.0
    geometry = HandGeometry(spec, pose)
    ds = geometry.digits
    behind, front = geometry.layers(palm_front, depth)
    if shape in ('open','relaxed','fist','grasp'):
        # On a shallow bend, keep a complete digit on one paint layer.
        # Splitting at the palm's median plane produces an artificial ring
        # even where the continuous finger extends past the palm outline.
        # The thumb is the exception when opposition really overlaps it.
        shallow = sorted(behind+front)
        behind, front = [], []
        for n in ds:
            items=[item for item in shallow if item[1]==n]
            if n=='thumb':
                group=front if (palm_front if shape in ('fist','grasp') else
                                depth(ds[n].joints[-1]) > depth((spec.palm_length*.5,0.,0.))) else behind
                group.extend(items)
            elif shape in ('open','relaxed'):
                (front if palm_front else behind).extend(items)
            else:
                # For tightly folded fingers retain the actual depth split.
                for item in items:
                    _,_,i=item
                    mid=(ds[n].joints[i]+ds[n].joints[i+1])*.5
                    (front if geometry.in_front_of_palm(mid,palm_front) else behind).append(item)

    def phalanx(name: str, i: int) -> List[Point]:
        poly = rounded_phalanx(ds[name], i, raw_project)
        return fit.path(poly, closed=True) if fit is not None else poly

    closed_hand = shape in ('fist','grasp')
    rings = list(palm_rings(spec,closed=closed_hand))
    palm = hull(raw_project(p) for ring in rings for p in ring)

    o = fig.spec.outfit
    gloved = o.gloves != "none"
    glove = o.glove_color or o.shoe_color
    # The bridge starts at the same projected section used by the skin
    # forearm. The other end is buried inside the palm heel, with a width
    # derived from its projected cross section rather than a circular blob.
    if turn_to is not None:
        fit, palm, heel, palm_radius = fit_grasp_palm(ctx, side, palm, gp)
        palm_axis = fit.axis
        web = fit.path([raw_project(p) for p in geometry.thumb_web()])
    else:
        fit, palm, heel, palm_radius = fit_empty_palm(
            ctx, side, palm, raw_project((spec.palm_length, 0., 0.)))
        palm_axis = fit.axis
        web = fit.path([raw_project(p) for p in geometry.thumb_web()])
    bridge = wrist_bridge(ctx, side, heel, palm_axis, palm_radius, gloved=gloved)
    stub = bridge.polygon

    def color(name: str, i: int) -> str:
        """The colour of a piece (``i`` a phalanx, -1 the palm and its web):
        skin, or the glove's (a fingerless glove leaves a finger's last two
        joints and the thumb's last bare)."""
        if not gloved:
            return ctx.skin
        if o.gloves == "fingerless" and i >= (2 if name == "thumb" else 1):
            return ctx.skin
        return glove

    cv = ctx.cv
    # A hand needs less ink than the much larger arm silhouette, otherwise
    # a tiny pinky acquires the same border as an entire upper arm.
    ink_w = cv.w(2 * ol * .80)
    seam_w = cv.w(FINE * .74 * st.fine)
    segments = {(n,i):phalanx(n,i) for _d,n,i in behind+front}
    paths = {key:cv.poly_d(poly) for key,poly in segments.items()}
    # Four padded knuckles at the roots of the folded digits. Their caps
    # have real depth, so a profile shows the near knuckle, not a row of
    # four identical screen-space circles.
    knuckles=[]
    if closed_hand:
        for f in spec.fingers:
            dg=ds[f.name]; r=dg.widths[0]*.5
            a=tuple(dg.joints[0]); c=add3(a,(r*.14,0.,-r*.42))
            poly=ellipsoid_outline(c,((1.,0.,0.),(0.,1.,0.),(0.,0.,1.)),
                                   (r*1.30,r*1.02,r*1.13),raw_project)
            knuckles.append((depth(c),fit.path(poly,closed=True) if fit is not None else poly,c,r))
    palm_d, web_d = cv.poly_d(palm), cv.poly_d(web)
    els: List[El] = []
    # First, the union silhouette. No black segment boundary inside a hand.
    for key,d in paths.items():
        if key == ("thumb",0):
            # The thenar mound grows into the palm. No outline across its
            # proximal end; the distal thumb is separately occluded below.
            els.append(El(d,fill=st.ink))
        else:
            els.append(El(d,fill=st.ink,stroke=st.ink,width=ink_w))
    def groups_for(order):
        groups={}
        for dep,n,i in order:
            groups.setdefault(n,[]).append((dep,i))
        return sorted(groups.items(),key=lambda item:sum(d for d,_ in item[1])/len(item[1]))

    def digit_surface(n,items):
        folded=shape in ('grasp','fist','point') and n!='thumb' and pose.curl(n)>.7
        continuous=(len({color(n,i) for _,i in items})==1 and
                    (shape in ('open','relaxed') or n=='thumb' or
                     (shape=='point' and n=='index') or (folded and shape!='grasp')))
        polys=([hull(q for _,i in items for q in segments[n,i])]
               if continuous else [segments[n,i] for _,i in items])
        return folded,continuous,polys

    # Use the same continuous surfaces for the outer ink as for the
    # colored pads, including material splits on fingerless gloves.
    for order in (behind,front):
        for n,items in groups_for(order):
            _,continuous,polys=digit_surface(n,items)
            if continuous and n!='thumb':
                els.append(El(cv.poly_d(polys[0]),fill=st.ink,stroke=st.ink,width=ink_w))
            elif continuous and n=='thumb':
                # A thumb's proximal heel has no transverse outline.
                els.append(El(cv.poly_d(polys[0]),fill=st.ink))
    for _,poly,_,_ in knuckles:
        els.append(El(cv.poly_d(poly),fill=st.ink,stroke=st.ink,width=ink_w))
    els.append(El(web_d,fill=st.ink))
    # Only the distal boundary of the palm has ink. The proximal boundary
    # is not a line at all; it is the common section of the wrist bridge.
    els.append(El(cv.poly_d(palm,closed=False),stroke=st.ink,width=ink_w))
    for rail,other in ((bridge.left,bridge.right),(bridge.right,bridge.left)):
        # Taper from forearm ink to hand ink. The proximal end is open on
        # bare skin and on a glove it is a separate cuff edge.
        els.append(El(cv.poly_d(_wrist_ink(rail,other,ol)),fill=st.ink))
    if gloved:
        els.append(El(cv.poly_d([bridge.left[0],bridge.right[0]],closed=False),stroke=st.ink,width=ink_w))
    pc = color("palm", -1)
    els.append(El(cv.poly_d(stub),fill=pc,stroke=pc,width=cv.w(.08)))
    # Shade stays inside the same bridge rails and continues the arm's
    # cel band. It tapers as the wrist blends into the heel.
    rails = sorted((bridge.left,bridge.right),key=lambda r:r[0][0])
    edge,other = rails
    inside = [(lerp(x,X,.19*st.shade_band*(1-.65*i/(len(edge)-1))),
               lerp(y,Y,.19*st.shade_band*(1-.65*i/(len(edge)-1))))
              for i,((x,y),(X,Y)) in enumerate(zip(edge,other))]
    els.append(El(cv.poly_d(edge+inside[::-1]),fill=shade(pc,.17)))

    def paint_digits(order, *, overlap: bool):
        # Each visible digit is a flesh volume; ink its overlap silhouette
        # once, then repaint its pads. Never ring individual joints.
        closed = shape in ('grasp','fist','point')
        for n,items in groups_for(order):
            dg=ds[n]
            folded,continuous,polys=digit_surface(n,items)
            contour=mix(color(n,0),st.ink,.86 if folded or n=='thumb' else .78)
            if overlap or shape in ('open','relaxed'):
                # Keep the thumb base continuous with the thenar mound.
                # The actual distal thumb boundary may cross the fingers.
                for poly in polys:
                    if n == 'thumb' and len(items)==1 and items[0][1]==0:
                        continue
                    if not folded and any(i==0 for _,i in items):
                        a,b = Pl(dg.joints[0]),Pl(dg.joints[1])
                        poly = _clip_plane(poly,a,_unit2(_sub2(b,a)),math.dist(a,b)*(.46 if n=='thumb' else .13))
                    if len(poly)>=3:
                        els.append(El(cv.poly_d(poly),fill=contour,stroke=contour,
                                      width=seam_w*(1.65 if closed else 1.34)))
            def paint_pad(poly, c, a, b):
                direction = _unit2(_sub2(b,a))
                normal = (-direction[1],direction[0])
                if normal[0]-.35*normal[1] < 0.:
                    normal = (-normal[0],-normal[1])
                if math.dist(a,b) < max(.01,dg.widths[0]*s*.45):
                    normal=(.94,-.34)
                center = (lerp(a[0],b[0],.5),lerp(a[1],b[1],.5))
                radius = max(abs(_dot2(_sub2(q,center),normal)) for q in poly)
                shadow = shade(c,.24 if closed else .22)
                els.append(El(cv.poly_d(poly),fill=shadow,stroke=shadow,width=cv.w(.06)))
                lit = _clip_plane(poly,center,normal,-.30*radius)
                if len(lit)>=3:
                    els.append(El(cv.poly_d(lit),fill=c,stroke=c,width=cv.w(.04)))
            if continuous:
                indices=sorted(i for _,i in items)
                a,b=Pl(dg.joints[indices[0]]),Pl(dg.joints[indices[-1]+1])
                # Closed fingers return toward their own roots; the visible
                # pad's longest axis is the first bend rather than that tiny
                # root-to-tip vector.
                if folded:
                    b=Pl(dg.joints[indices[0]+1])
                paint_pad(polys[0],color(n,indices[0]),a,b)
            else:
                for _,i in sorted(items):
                    paint_pad(segments[n,i],color(n,i),Pl(dg.joints[i]),Pl(dg.joints[i+1]))
            # Fingerless cuffs are real material boundaries, not knuckle rings.
            if overlap and gloved and o.gloves == "fingerless":
                for _,i in items:
                    if i>0 and color(n,i)!=color(n,i-1):
                        a,b=Pl(dg.joints[i]),Pl(dg.joints[i+1])
                        d=_unit2(_sub2(b,a)); r=dg.widths[i]*s*.38
                        q=(-d[1]*r,d[0]*r)
                        els.append(El(cv.poly_d([(a[0]+q[0],a[1]+q[1]),(a[0]-q[0],a[1]-q[1])],closed=False),
                                      stroke=shade(glove,.35),width=seam_w))

    paint_digits(behind,overlap=False)
    if knuckles:
        # In a palm view the folded digits cover the back of the knuckle
        # crown. In a dorsal view this is the visible padded rim.
        for _,poly,_,_ in sorted(knuckles,key=lambda q:q[0]):
            els.append(El(cv.poly_d(poly),fill=shade(pc,.16),stroke=shade(pc,.16),width=cv.w(.05)))
    els.append(El(web_d,fill=pc,stroke=pc,width=cv.w(.08)))
    els.append(El(palm_d,fill=pc,stroke=pc,width=cv.w(.08)))
    # Broad cel planes derived from the normal field of the rounded
    # palm. This makes the edge-on/palm-on faces behave like the same
    # solid and avoids triangles from separate planar palm faces.
    camera=norm3((-ctx.view.s,-ctx.view.sp,ctx.view.c))
    light=norm3(add3(scale3(camera,.77),(.57*ctx.view.c,-.45,.57*ctx.view.s)))
    def local_dir(q):
        return (_dot(q,u),_dot(q,V),_dot(q,w))
    # At the sewn wrist the lit area reaches the same heel section as
    # the bridge. The shaded side meets its existing forearm cel band.
    left,right=sorted((palm[0],palm[-1]),key=lambda q:q[0])
    heel_lit=(lerp(left[0],right[0],.20),lerp(left[1],right[1],.20))
    palm_hull=hull(palm)
    points=palm_light_points(rings,Pl,local_dir(light),local_dir(camera),threshold=.18)
    lit=clip_convex(hull([*points,heel_lit,right]),palm_hull)
    if len(lit)>=3:
        els.append(El(palm_d,fill=shade(pc,.24)))
        els.append(El(cv.poly_d(lit),fill=pc,stroke=pc,width=cv.w(.055)))
    if st.rim>0.:
        points=palm_light_points(rings,Pl,local_dir(light),local_dir(camera),threshold=.88)
        rim=clip_convex(hull(points),palm_hull)
        if len(rim)>=3:
            els.append(El(cv.poly_d(rim),fill=mix(pc,'#fffaf0',st.rim_mix*.72)))
    # In a dorsal view the knuckles form a short, padded rim beyond the
    # palm. Show their overlap only at the distal end, with soft highlights
    # on the actual projected cap. Do not ink separate balls or palm-wide
    # tendon lines. The palm-side view uses the opposed thumb and folds.
    dorsal = (depth((0.,0.,0.))-depth((0.,0.,1.)))/s
    if knuckles and dorsal > .25:
        contour=mix(pc,st.ink,.73)
        for _,poly,c,r in sorted(knuckles,key=lambda q:q[0]):
            root=Pl(add3(c,(-r*.54,0.,0.)))
            distal=Pl(add3(c,(r,0.,0.)))
            axis=_unit2(_sub2(distal,root))
            # Limit the overlap to the distal part of each actual cap.
            # Its proximal edge blends into the broader palm without ink.
            band=_clip_plane(poly,root,axis,math.dist(root,distal)*.42)
            if len(band)>=3:
                els.append(El(cv.poly_d(band),fill=contour,stroke=contour,width=seam_w*.91))
            els.append(El(cv.poly_d(poly),fill=shade(pc,.17),stroke=shade(pc,.17),width=cv.w(.04)))
            lit=_clip_plane(poly,distal,(-axis[0],-axis[1]),math.dist(root,distal)*.16)
            if len(lit)>=3:
                els.append(El(cv.poly_d(lit),fill=pc,stroke=pc,width=cv.w(.04)))
    paint_digits(front,overlap=True)
    if gloved:
        # A short seam along the actual cuff edge, with no phantom wrist ring.
        a,b=bridge.left[1],bridge.right[1]
        els.append(El(cv.poly_d([a,b],closed=False),stroke=shade(glove,.35),width=seam_w))
    return els


__all__ = ["REST_SHAPE", "SHAPES", "draw_hand_model"]
