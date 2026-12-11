"""Small vector scene and pose utilities for the independently drawn wild cats.

No common torso, face, coat, or limb artwork lives here. The author supplies
its own paths and rest landmarks; this module only positions those paths.
Existing baked enemy sheets keep their format because the body and fur deform
in the original pounce clips. No new runtime rendering policy is introduced.
"""
from __future__ import annotations

import io
import math
from contextlib import contextmanager
from dataclasses import dataclass
from PIL import Image

from ...authoring.svg_parts import _svg_to_png_bytes
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import sample_step
from . import _art_cast_kit as K
from . import _history_felid as F

Point = tuple[float, float]
INK = '#30251f'


class Paint:
    """Compose flat vector artwork; named clips are local to one shape."""
    def __init__(self):
        self.items = []
        self.ids = 0
        self.outline = None

    def _append_structure(self, svg):
        self.items.append(svg)
        if self.outline is not None:
            self.outline.append(svg)

    @contextmanager
    def continuous_outline(self):
        """Stroke a silhouette behind its colored shapes, not between them.

        This removes the mechanically outlined rings at overlapping bone
        segments. Intentional interior contour lines remain in the art pass.
        Claws and other fine details retain their own outlines.
        """
        if self.outline is not None:
            raise ValueError('nested silhouette groups are not supported')
        first = len(self.items)
        self.outline = []
        try:
            yield
        finally:
            outlines, self.outline = self.outline, None
            self.items[first:first] = outlines

    def path(self, d, fill, edge=None, width=1.3):
        def svg(stroke, stroke_width=width):
            return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" '
                    f'stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round"/>')
        if self.outline is not None and fill != 'none' and edge == INK and width >= .9:
            # Both the inner and outer half of the stroke must be in the
            # background pass. The overlapping color shapes cover the rest.
            self.outline.append(svg(edge, width*1.8))
            self.items.append(svg('none'))
        else:
            self.items.append(svg(edge or 'none'))

    def line(self, d, color=INK, width=.9):
        self.path(d, 'none', color, width)

    def dash(self, d, color, width, pattern):
        self.items.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
                          f'stroke-linecap="butt" stroke-linejoin="round" stroke-dasharray="{pattern}"/>')

    def ellipse(self, x, y, rx, ry, fill, edge=None, width=1):
        self.items.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" '
                          f'stroke="{edge or "none"}" stroke-width="{width}"/>')

    @contextmanager
    def group(self, transform=''):
        self._append_structure(f'<g transform="{transform}">')
        try:
            yield
        finally:
            self._append_structure('</g>')

    @contextmanager
    def clip(self, d):
        self.ids += 1
        key = f'clip{self.ids}'
        definition = f'<defs><clipPath id="{key}"><path d="{d}"/></clipPath></defs>'
        if self.outline is None:
            self.items.append(definition)
        else:
            self.outline.append(definition)
        self._append_structure(f'<g clip-path="url(#{key})">')
        try:
            yield
        finally:
            self._append_structure('</g>')

    def image(self, size, fade):
        w, h = size
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w*4}" height="{h*4}" '
               f'viewBox="0 0 {w} {h}">' + ''.join(self.items) + '</svg>')
        with Image.open(io.BytesIO(_svg_to_png_bytes(svg, 96.))) as raw:
            out = raw.convert('RGBA').resize(size, Image.Resampling.LANCZOS)
        if fade < 1:
            out.putalpha(out.getchannel('A').point(lambda v: round(v*max(0., fade))))
        return out


def segment(c, a, b):
    """A 0..100 longitudinal drawing coordinate; transverse x stays in pixels."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = math.hypot(dx,dy) or .001
    return c.group(f'matrix({dy/length} {-dx/length} {dx/100} {dy/100} {a[0]} {a[1]})')


class LimbAxes:
    """Bone-local coordinates for authoring one continuous articulated path.

    The joint normal bisects the adjoining bone normals. These coordinate
    transforms do not prescribe the animal's shape, paw, or coat.
    """
    def __init__(self, root, joint, end, foot, fore, paw_angle=0.):
        self.root, self.joint, self.end, self.foot = root, joint, end, foot
        theta = math.radians(paw_angle)
        self.paw_cos, self.paw_sin = math.cos(theta), math.sin(theta)
        self.upper_normal = self._normal(root, joint)
        self.lower_normal = self._normal(joint, end)
        self.joint_normal = self._bisect(self.upper_normal, self.lower_normal)
        self.end_normal = self._bisect(self.lower_normal, (self.paw_cos,self.paw_sin) if fore else self._normal(end, foot))

    @staticmethod
    def _normal(a, b):
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = math.hypot(dx, dy)
        return (dy/length, -dx/length) if length > .001 else (1., 0.)

    @staticmethod
    def _bisect(a, b):
        x, y = a[0]+b[0], a[1]+b[1]
        length = math.hypot(x, y)
        return (x/length, y/length) if length > .01 else b

    @staticmethod
    def _point(a, normal, width):
        return f'{a[0]+normal[0]*width:.3f} {a[1]+normal[1]*width:.3f}'

    @staticmethod
    def _lerp(a, b, t):
        return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)

    def u(self, t, width):
        return self._point(self._lerp(self.root, self.joint, t), self.upper_normal, width)

    def l(self, t, width):
        return self._point(self._lerp(self.joint, self.end, t), self.lower_normal, width)

    def h(self, t, width):
        return self._point(self._lerp(self.end, self.foot, t), self._normal(self.end,self.foot), width)

    def k(self, width):
        return self._point(self.joint, self.joint_normal, width)

    def a(self, width):
        return self._point(self.end, self.end_normal, width)

    def f(self, x, y):
        return f'{self.foot[0]+x*self.paw_cos-y*self.paw_sin:.3f} {self.foot[1]+x*self.paw_sin+y*self.paw_cos:.3f}'


def at(c, p, angle=0):
    return c.group(f'translate({p[0]} {p[1]}) rotate({angle})')


@dataclass(frozen=True)
class Rest:
    """Species-authored landmarks in ground-relative coordinates.

    ``front`` and ``hind`` are joint roots, not visible contour centers.
    ``feet`` are the four contact centers (far hind, far fore, near hind,
    near fore). The paw art has its sole at y=0 in that coordinate system.
    """
    centre: float
    scale: float
    hind: Point
    front: Point
    neck: Point
    feet: tuple[Point, Point, Point, Point]
    fore_bones: tuple[float, float]
    hind_bones: tuple[float, float]
    hock: float
    stride: float
    lift: float
    crouch: float
    stretch: float
    fold: float
    reach: float
    air: float
    phases: tuple[float, float, float, float] = (.5,.75,0.,.25)


def pounce_rows(frame_ms, recovery_frames):
    return [
        ('attack_side', 11 + recovery_frames, frame_ms) if row[0] == 'attack_side' else row
        for row in K.ENEMY_ROWS
        if row[0] != 'windup'
    ]


def pounce_sample(anim, i, n):
    """Use eight startup frames, three extended frames, and a landing."""
    if anim != 'attack_side':
        return anim, i, n
    if i < 7:
        return 'windup', i, 8
    if i < 13:
        return 'attack_side', i - 7, 6
    return 'idle', 0, 6


def render(size, ground, rest, body, head, leg, tail, anim, i, n, tune=None):
    """Position independent anatomical artwork using the existing enemy clips.

    The existing pose vocabulary is preserved; species may interpret each
    channel differently. Limb reach uses the common two-bone solver rather
    than hiding a new solver in an art function.
    """
    p, alarm, fade = F.pose_for(anim, i, n)
    if tune is not None:
        tune(p, anim, i, n)
    c = Paint()
    s = rest.scale
    xoff = rest.centre + s*p.dx
    gy = ground
    # A body-space affine: widen on the leap, rotate the trunk around the
    # ribcage, and settle the whole animal towards its planted feet.
    tilt = p.tilt
    sx = 1 + rest.stretch*p.stretch
    drop = rest.crouch*p.crouch + rest.fold*p.fold + p.dy - rest.air*p.air
    # A folded cat rests against the floor, not through it. Keep the
    # head approximately level on the final collapse.
    if p.fold:
        p.head *= .30
        tilt *= .40
    angle = math.radians(tilt)
    cos, sin = math.cos(angle), math.sin(angle)
    pivot_y = (rest.hind[1]+rest.front[1])/2

    def world(q):
        x, y = q[0]*sx, q[1]-pivot_y
        return (x*cos-y*sin, x*sin+y*cos+pivot_y+drop)

    def body_space():
        return c.group(f'translate(0 {pivot_y+drop}) rotate({tilt}) scale({sx} 1) translate(0 {-pivot_y})')

    with c.group(f'translate({xoff} {gy}) scale({s})'):
        def draw_leg(index):
            fore = index % 2 == 1
            near = index >= 2
            root0 = rest.front if fore else rest.hind
            root = world(root0 if near else (root0[0]-2,root0[1]-2))
            foot0 = rest.feet[index]
            foot = (foot0[0]-p.dx, foot0[1])
            # Preserve fore/hind phase offset, but set stride and lift by species.
            if p.walk is not None:
                fx, fy, _ = sample_step((p.walk+rest.phases[index])%1, foot0[0], rest.stride, rest.lift)
                # step returns absolute x and nonnegative lift in its own convention.
                foot = (fx, foot0[1]-abs(fy))
            paw_angle = 0.0
            if p.air or p.reach or p.push:
                reach = p.reach if fore else p.push
                dest = (root[0]+(rest.reach*1.46 if fore else -rest.reach*1.30)*reach + (4 if near else -4),
                        min(foot0[1]-3, root[1]+(18 if fore else 24)-9*reach))
                u = min(1., reach+p.air/10)
                foot = (foot[0]+(dest[0]-foot[0])*u, foot[1]+(dest[1]-foot[1])*u)
                paw_angle = (-18*reach if fore else 65*reach)*min(1.,p.air/6.)
            if p.fold:
                foot = (foot[0]+(19 if fore else -1)*p.fold,foot0[1]-2*p.fold)
            # Foot artwork's sole is y=0; ankle is just above it.
            theta = math.radians(paw_angle)
            pc, ps = math.cos(theta), math.sin(theta)
            def offset(q, x, y):
                return (q[0]+x*pc-y*ps,q[1]+x*ps+y*pc)
            ankle = offset(foot,0,-5)
            if fore:
                a,b = rest.fore_bones
                d = math.dist(root,ankle)
                ratio = max(1., d/(a+b-.2))
                joint, end = two_bone_ik_points(root,ankle,a*ratio,b*ratio,bend=-1.,extension_margin=.1)
                # Folded limbs are foreshortened in this profile drawing.
                # Preserve contacts while keeping the projected elbow above the sole.
                joint = (joint[0], min(joint[1], -8.0))
                leg(c, fore, near, root, joint, end, offset(end,0,5), p.reach>.55, paw_angle)
            else:
                # The metatarsus slopes backwards to the raised hock.
                hock = offset(ankle,-rest.hock*.55,-rest.hock)
                a,b = rest.hind_bones
                d = math.dist(root,hock)
                ratio = max(1., d/(a+b-.2))
                knee, end = two_bone_ik_points(root,hock,a*ratio,b*ratio,bend=1.,extension_margin=.1)
                knee = (knee[0], min(knee[1], -8.0))
                leg(c, fore, near, root, knee, end, offset(end,rest.hock*.55,rest.hock+5), False,paw_angle)

        with body_space():
            tail(c,p)
        with c.continuous_outline():
            draw_leg(0)
        with c.continuous_outline():
            draw_leg(1)
        with c.continuous_outline():
            with body_space():
                body(c,p)
            draw_leg(2)
            draw_leg(3)
        with at(c,world(rest.neck),tilt+p.head):
            head(c,p)
    out = c.image(size,fade)
    if alarm:
        f = K.Frame(size)
        ax,ay = world(rest.neck)
        from ._history_americas_kit import alarm_mark
        alarm_mark(f,min(size[0]-12,xoff+ax*s+12),max(15,gy+ay*s-30))
        out.alpha_composite(f.finish())
    return out
