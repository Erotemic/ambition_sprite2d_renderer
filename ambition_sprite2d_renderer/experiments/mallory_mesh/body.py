"""Shared offline body proportions and articulated arm authoring.

Coordinates are character-local x lateral, y down, z forward.  The arm
solver preserves authored bone lengths across poses; the sleeve follows
those bones.  Hands have a palm, four individually curved fingers and a
separate thumb.  No dependency on the production actor or inventory rig.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np

from . import geometry as geo

FULL_SCALE = .285
FLOOR = 4.0
FULL_SHIFT = .018


def full_projection(meshes):
    """Common world-to-frame scale and ground plane, never fit-to-height."""
    foot = max(float(mesh.vertices[:, 1].max()) for mesh, _ in meshes)
    return FULL_SCALE, FULL_SHIFT + FULL_SCALE * (FLOOR - foot)


def unit(v):
    v = np.asarray(v, dtype=float)
    length = np.linalg.norm(v)
    if length < 1e-9:
        raise ValueError('zero length direction')
    return v / length


@dataclass(frozen=True)
class Arm:
    shoulder: np.ndarray
    elbow: np.ndarray
    wrist: np.ndarray


def solve_arm(shoulder, wrist, pole, upper, fore):
    """Two-bone IK with explicit bend direction in the plane of the arm.

    Clamp unreachable targets rather than stretching the arm.  Pole is a
    direction, not a point.  Both segment lengths are invariant.
    """
    s, w = map(lambda p: np.asarray(p, float), (shoulder, wrist))
    axis = unit(w-s)
    distance = np.clip(np.linalg.norm(w-s), abs(upper-fore)+1e-5, upper+fore-1e-5)
    bend = np.asarray(pole, float)
    bend -= axis * (bend @ axis)
    bend = unit(bend)
    along = (upper**2 - fore**2 + distance**2)/(2*distance)
    height = math.sqrt(max(0., upper**2-along**2))
    return Arm(s, s+along*axis+height*bend, s+distance*axis)


def sleeve_path(arm):
    """One continuous tapered sleeve, with rings either side of the elbow."""
    s, e, w = arm.shoulder, arm.elbow, arm.wrist
    return [s, s+.25*(e-s), s+.65*(e-s), s+.92*(e-s), e,
            e+.12*(w-e), e+.52*(w-e), e+.88*(w-e), w]


def hand_meshes(wrist, direction, normal, side, material, *, curl=0., spread=.12, finger_materials=None):
    """Sculpt a small articulated hand in a local palm frame.

    The fingers extend along direction and bend toward -normal; side
    specifies the thumb edge in this frame.  All components are joined in
    silhouette by the scene renderer.  Width is deliberately independent
    of the forearm's thickness.
    """
    w = np.asarray(wrist, float)
    d = unit(direction)
    n = np.asarray(normal, float)
    n = unit(n-d*(n@d))
    u = unit(np.cross(d,n))
    out=[]
    def point(x,y,z):
        return w + x*u + y*d + z*n
    def volume(path, radii, mat=material):
        rings=[]
        for j,(p,(rx,rz)) in enumerate(zip(path,radii)):
            a=unit(path[min(j+1,len(path)-1)]-path[max(0,j-1)])
            b=u-a*(u@a)
            if np.linalg.norm(b)<.05:
                b=n-a*(n@a)
            b=unit(b);c=unit(np.cross(a,b))
            rings.append(np.array([p+rx*b*math.cos(t)+rz*c*math.sin(t)
                                   for t in np.arange(12)*math.tau/12]))
        out.append((geo.subdivide(geo.ring_mesh(rings)),mat))
    # Wrist, flared palm, knuckles. A flattened palm rather than a sphere.
    volume([point(0,y,0) for y in (-.016,.020,.062,.110,.135)],
           [(.037,.033),(.047,.030),(.058,.031),(.060,.027),(.052,.024)])
    # Four tapered, individually posed fingers. A slight fan is important
    # in silhouette, and the little finger has a shorter distal segment.
    for k,(x,length,r) in enumerate(zip((-.043,-.014,.015,.044),
                                       (.101,.120,.113,.087),(.019,.020,.019,.017))):
        x *= side
        spread_x=x*spread
        volume([point(x,.112,0),point(x,.145,0),
                point(x+spread_x,.135+.56*length,-.018*curl),
                point(x+2*spread_x,.135+length*(1-.25*curl),-.064*curl),
                point(x+2*spread_x,.135+length*(1-.25*curl)+.006,-.064*curl)],
               [(r,.022),(r,.019),(r*.91,.017),(r*.72,.014),(.005,.006)],
               material if finger_materials is None else finger_materials[k])
    # The thumb is on the index-finger edge (opposite the little finger),
    # with a natural opposing bend.  This mirrors with the whole hand.
    thumb=-side
    volume([point(.045*thumb,.038,0),point(.076*thumb,.063,-.006),
            point(.084*thumb,.102,-.020-.012*curl),
            point(.073*thumb,.132,-.025-.021*curl)],
           [(.026,.025),(.022,.020),(.019,.016),(.010,.010)],
           material if finger_materials is None else finger_materials[4])
    return out
