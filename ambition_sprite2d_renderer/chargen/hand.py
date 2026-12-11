"""The hand: handgen's skeleton (the Dealer's hand) drawn in chargen's paint.

``handgen`` models a hand as a palm slab and five jointed digits posed by
joint angles (``HandSpec``, ``HandPose``). Here that model is placed in the
figure's 3D hand frame (``draw._hand_frame``), projected through the view,
and painted as SVG regions in the house style:

* ONE outline round the whole hand (every piece's ink, then every fill);
* a finger that crosses the palm (a fist seen from its palm side) gets a
  thin seam, not ink, so the fist reads as fingers over a palm;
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

from ..handgen.model import HandGeometry, HandPose, SPECS, knuckle_edge, palm_face
from ..handgen.poses import POSES
from .drawkit import Ctx
from .geometry import Point, Vec3, add3, capsule, hull, lerp, norm3, scale3, smoothstep, sub3
from .limbs import arm_profile
from .svgout import FINE, El, mix, shade, style

#: The hand shapes a chargen hand can be drawn in (``handgen.poses``). The
#: rest shape (a loose fist, ready for an item) is ``grasp``.
SHAPES = {
    "grasp": POSES["grasp"],
    "point": POSES["point"],
    "fist": POSES["fist"],
    "open": HandPose((0.08, 0.05, 0.1, 0.15), 0.1, spread=0.35),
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


def orient_open_frame(view, frame, side: str, *, natural: bool = False):
    """Orient the open hand without reflecting its chirality or moving its wrist.

    A broad palm silhouette can be seen from either face. For natural social
    gestures select the hemisphere nearest the unrolled anatomical thumb axis,
    instead of forcing the palm toward the camera (which can put the thumb
    below the extended fingers). Grasp/item frames are a separate contract.
    """
    W, u, rest_v, w, L = frame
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
    return W, u, v, w, L


def graceful_rest_pose():
    """Resting fingers: index extended, successive fingers softly curled."""
    return HandPose((.16,.22,.28,.34),.53,spread=-.24,thumb_cross=.30)


def graceful_rest_frame(frame):
    """A modest anatomical wrist roll, showing the knuckles instead of an
    edge-on palm in front view. One body-space rotation for every camera;
    the thumb turns inward and the wrist axis and handedness are unchanged.
    """
    W,u,v,w,L = frame
    angle = math.radians(30.)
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
    # grasp/fist mechanics and all held-item fits unchanged. A relaxed
    # tailored glove has slightly curved fingers, not a claw.
    if turn_to is None and fig.spec.body.open_hand_roll == "natural":
        if shape == "relaxed":
            pose = HandPose((.12,.16,.20,.25),.16,spread=.02,thumb_cross=.08)
        elif shape == "open":
            pose = HandPose((.03,.06,.10,.18),.18,spread=.18,thumb_cross=.08)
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
            ctx.view, frame, side, natural=fig.spec.body.open_hand_roll == "natural")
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

    def phalanx(name: str, i: int) -> List[Point]:
        dg = ds[name]
        n = len(dg.widths)
        r0 = dg.widths[i] / 2 * s
        r1 = (dg.widths[i + 1] if i + 1 < n else dg.widths[-1] * 0.88) / 2 * s
        return capsule(Pl(dg.joints[i]), Pl(dg.joints[i + 1]), r0, r1, 6)

    near, far = palm_face(spec, palm_front), palm_face(spec, not palm_front)
    palm = hull(Pl(p) for p in near + far)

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
        cut = Pl((spec.palm_length * .24, 0., 0.))
        palm_axis = _unit2(_sub2(Pl((spec.palm_length, 0., 0.)), cut))
        palm, heel, palm_radius = _open_palm(palm, cut, palm_axis)
        web = [Pl(p) for p in geometry.thumb_web()]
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
    ink_w = cv.w(2 * ol * .76)
    seam_w = cv.w(FINE * .62 * st.fine)
    segments = {(n,i):phalanx(n,i) for _d,n,i in behind+front}
    paths = {key:cv.poly_d(poly) for key,poly in segments.items()}
    palm_d, web_d = cv.poly_d(palm), cv.poly_d(web)
    els: List[El] = []
    # First, the union silhouette. No black segment boundary inside a hand.
    buried_thumb = shape in ("grasp", "fist") and abs(ctx.view.s) < .5
    for key,d in paths.items():
        if key == ("thumb",0):
            # The metacarpal grows out of the heel. Do not put a black
            # capsule cap across the wrist at its buried proximal end.
            poly=segments[key]
            els.append(El(d,fill=st.ink))
            if not buried_thumb:
                els.append(El(cv.poly_d([poly[-1],*poly[:8]],closed=False),stroke=st.ink,width=ink_w,cap="butt"))
        else:
            els.append(El(d,fill=st.ink,stroke=st.ink,width=ink_w))
    els.append(El(web_d,fill=st.ink))
    if not buried_thumb:
        els.append(El(cv.poly_d(web,closed=False),stroke=st.ink,width=ink_w,cap="butt"))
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
    els.append(El(cv.poly_d(edge+inside[::-1]),fill=shade(pc)))

    def paint_digits(order, *, overlap: bool):
        # Each digit is a single visible surface. Group its phalanges and
        # paint the boundary once, then the fills over it. Do not outline
        # each cylinder and patch its joints with circles (robot fingers).
        groups = {}
        for dep,n,i in order:
            groups.setdefault(n,[]).append((dep,i))
        for n,items in sorted(groups.items(),key=lambda item:sum(d for d,_ in item[1])/len(item[1])):
            if overlap:
                for _dep,i in items:
                    c = color(n,i)
                    if not (n == "thumb" and i == 0 and buried_thumb):
                        els.append(El(paths[n,i],fill=shade(c,.28),stroke=shade(c,.28),width=seam_w*1.7))
            for _dep,i in items:
                c = color(n,i)
                els.append(El(paths[n,i],fill=c,stroke=c,width=cv.w(.08)))
            # A color transition on a fingerless glove is real material,
            # not a joint ring. The two materials follow the same geometry.
            if overlap and gloved and o.gloves == "fingerless":
                for _dep,i in items:
                    if i > 0 and color(n,i) != color(n,i-1):
                        dg=ds[n]
                        a,b=Pl(dg.joints[i]),Pl(dg.joints[i+1])
                        d=_unit2(_sub2(b,a)); r=dg.widths[i]*s*.38
                        q=(-d[1]*r,d[0]*r)
                        els.append(El(cv.poly_d([(a[0]+q[0],a[1]+q[1]),(a[0]-q[0],a[1]-q[1])],closed=False),
                                      stroke=shade(glove,.35),width=seam_w))

    paint_digits(behind,overlap=False)
    els.append(El(palm_d,fill=pc,stroke=pc,width=cv.w(.08)))
    els.append(El(web_d,fill=pc,stroke=pc,width=cv.w(.08)))
    # A projected convex palm: a modest edge shade within the real hull.
    # The former capsule shade could lie outside a foreshortened palm.
    cx=sum(q[0] for q in palm)/len(palm);cy=sum(q[1] for q in palm)/len(palm)
    # Follow the two open sides, not the discarded heel edge. A dark
    # line across the cut would recreate the wrist seam as shading.
    tip=max(range(len(palm)),key=lambda i:_dot2(_sub2(palm[i],heel),palm_axis))
    sides=[palm[:tip+1],palm[tip:][::-1]]
    sides.sort(key=lambda q:sum(x for x,y in q)/len(q))
    def palm_band(edge,amount,ink):
        if len(edge)<2:
            return
        inset=[]
        for i,(x,y) in enumerate(edge):
            f=amount*min(1.,i*1.3)
            inset.append((lerp(x,cx,f),lerp(y,cy,f*.5)))
        els.append(El(cv.poly_d(edge+inset[::-1]),fill=ink))
    palm_band(sides[0],.23,shade(pc,.15))
    if st.rim > 0:
        palm_band(sides[1],.14,mix(pc,"#ffffff" if st.key=="void" else "#fffaf0",st.rim_mix))
    if not palm_front and shape != "open":
        edge = [Pl(p) for p in knuckle_edge(spec, False)]
        els.append(El(cv.smooth_d(edge,closed=False),stroke=shade(pc,.27),width=seam_w))
    paint_digits(front,overlap=True)
    if gloved:
        # A short seam along the actual cuff edge, with no phantom wrist ring.
        a,b=bridge.left[1],bridge.right[1]
        els.append(El(cv.poly_d([a,b],closed=False),stroke=shade(glove,.35),width=seam_w))
    return els


__all__ = ["REST_SHAPE", "SHAPES", "draw_hand_model"]
