"""Shared anatomy of the scorpion-bodied character family.

The caller authors the proportions, pose and material. Both the natural
chimera and the software scorpion use the same constant-length object-space
chain, alternating planted-foot gait, IK and local armor rasters. No
character registry or cross-target import is needed.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from ...authoring.rig import add, sub, norm, lerp_tuple as mix, smoothstep as smooth
from ...authoring.skeleton import two_bone_ik_points


@dataclass(frozen=True)
class ArmorPalette:
    ink: str
    dark: str
    shell: str
    mid: str
    ridge: str
    far: str
    accent: str | None = None
    hot: str | None = None
    flash: str | None = None


def tail_chain(root, lengths, angles):
    """Build an object-space FK chain in the sagittal (x,y) plane."""
    points = [root]
    for length, angle in zip(lengths, angles, strict=True):
        x, z, y = points[-1]
        th = math.radians(angle)
        points.append((x + length * math.cos(th), z, y + length * math.sin(th)))
    return points


def leg_joints(i, side, gait, stride, dead, project, origin, rest_origin,
               *, xs, spreads, hip_depth, foot_depth, hip_y, foot_y,
               lengths, step_size, lift_size, bend=None):
    """Alternate contact groups; feet translate backwards on the ground.

    ``origin`` moves with the body, while ``rest_origin`` is fixed for the
    view. This keeps a planted foot on its own depth-adjusted floor plane
    when the body bobs, loads or recoils. A fixed bend sign preserves the
    knee branch through the entire stride; None retains automatic bend.
    """
    x = xs[i]
    hip = add(origin, project(x, side * hip_depth, hip_y))
    u = (gait + (i % 2) * .5 + (0 if side > 0 else .5)) % 1
    step = (1 - 4*u if u < .5 else -1 + 4*(u-.5)) * step_size * stride
    lift = 0 if u < .5 else lift_size * stride * math.sin(math.tau*(u-.5))
    spread = spreads[i]
    rest = project(x + spread, side * foot_depth, foot_y - lift)
    foot = add(rest_origin, (rest[0] + project(step, 0., 0.)[0], rest[1]))
    folded = add(hip, project(spread*.42, side*3., 3.))
    foot = mix(foot, folded, smooth(dead/.34))
    if bend is None:
        bend = 1. if foot[0] >= hip[0] else -1.
    knee, tip = two_bone_ik_points(hip, foot, *lengths, bend=bend,
                                   fold_margin=.1, extension_margin=.1)
    return hip, knee, tip


def armored_segment(c, name, a, b, r0, r1, kind, palette, *, hot=False, far=False):
    v=sub(b,a); length=norm(v); angle=math.degrees(math.atan2(-v[0],v[1]))
    # Same reusable 20-pixel local raster, scaled along its bone only.
    with c.part(name,key=('scorpion_segment',r0,r1,kind,hot,far,palette),at=a,degrees=angle,scale_y=max(.001,length/20.)):
        if not c.cached:
            fill=palette.far if far else palette.shell; light=palette.mid if far else palette.ridge
            if palette.accent is None:
                # Natural chitin overlaps the joint, rather than exposing
                # the automaton's round mechanical bearings.
                c.spline_polygon([(-r0*.60,-3),(-r0*.98,2),(-r0*.91,7),
                    (-r1*.85,15),(-r1*.58,20),(0,22),(r1*.64,20),
                    (r1*.90,15),(r0*.92,6),(r0*.94,1),(r0*.58,-3)],
                    fill,palette.ink,1.1,steps=7)
                c.spline_polygon([(-r0*.53,0),(-r0*.68,5),(-r1*.54,13),
                    (-r1*.36,18),(r1*.10,15),(r0*.22,5),(r0*.12,0)],
                    palette.mid if not far else palette.shell,None,0,steps=7)
                c.spline_line([(-r0*.54,1),(-r0*.60,6),(-r1*.50,14)],light,.85,steps=7)
                if kind=='tail':
                    c.spline_line([(-r0*.83,7),(0,9),(r0*.83,7)],palette.dark,1.1,steps=7)
                    c.spline_line([(-r0*.70,6),(0,7.5),(r0*.63,6)],light,.8,steps=7)
                return
            c.disk((0,0),r0*.83,palette.dark,palette.ink,.85)
            c.poly([(-r0,1),(-r0*.95,5),(-r1,17),(0,21),(r1,17),(r0*.95,5),(r0,1),(0,-1)],fill,palette.ink,1.05)
            c.poly([(-r0*.72,3),(-r0*.62,6),(-r1*.64,16),(0,18),(r1*.26,15),(r0*.22,4)],palette.mid if not far else palette.shell,None)
            c.line([(-r0*.66,4),(-r1*.62,15)],light,.8)
            if kind=='tail' and palette.accent is not None:
                c.poly([(-r0*.65,5),(0,4),(0,11),(-r1*.72,12)],palette.hot if hot else palette.accent,None)
                c.poly([(0,11),(r1*.73,10),(r1*.70,16),(0,17)],palette.flash if hot else palette.accent,None)
                c.line([(-r1,17),(0,20),(r1,17)],palette.dark,.9)
            c.disk((0,20),r1*.78,palette.dark,palette.ink,.7)


