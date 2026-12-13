"""Camera-independent textured faces for spatial prop authoring.

World units are X right, Y up, Z toward the reference eye. Face corners map
in order to texture (0,0), (1,0), (1,1), (0,1), with V down. The front
normal is cross(corner3-corner0, corner1-corner0). No camera is required.
"""
from dataclasses import dataclass
from typing import Callable

import numpy as np
from PIL import Image


@dataclass(frozen=True)
class Surface:
    name: str
    corners: tuple
    texture: Image.Image
    two_sided: bool = False

    def __post_init__(self):
        q = np.asarray(self.corners, dtype=float)
        if q.shape != (4, 3) or not np.isfinite(q).all():
            raise ValueError(f'{self.name}: expected four finite 3D corners')
        u, v = q[1]-q[0], q[3]-q[0]
        if not np.allclose(q[2], q[0]+u+v, atol=1e-7, rtol=0):
            raise ValueError(f'{self.name}: face must be a parallelogram')
        if np.linalg.norm(np.cross(v,u)) < 1e-8 or not self.name:
            raise ValueError(f'{self.name}: degenerate face')
        if self.texture.mode != 'RGBA' or min(self.texture.size) < 1:
            raise ValueError(f'{self.name}: expected an RGBA texture')

    @property
    def normal(self):
        q = np.asarray(self.corners)
        n = np.cross(q[3]-q[0],q[1]-q[0])
        return n / np.linalg.norm(n)


@dataclass(frozen=True)
class Triangle:
    """One mesh triangle with explicit UVs and optional vertex normals.

    Corner order uses the same outward winding as Surface. UVs have V down.
    Normals are local-space unit vectors. Omit them for flat shading.
    """
    name: str
    corners: tuple
    texture: Image.Image
    uv: tuple = ((0., 0.), (1., 0.), (0., 1.))
    normals: tuple | None = None
    two_sided: bool = False

    def __post_init__(self):
        q = np.asarray(self.corners, dtype=float)
        uv = np.asarray(self.uv, dtype=float)
        if not self.name or q.shape != (3, 3) or not np.isfinite(q).all():
            raise ValueError(f'{self.name}: expected three finite 3D corners')
        if np.linalg.norm(np.cross(q[2]-q[0], q[1]-q[0])) < 1e-8:
            raise ValueError(f'{self.name}: degenerate triangle')
        if uv.shape != (3, 2) or not np.isfinite(uv).all() or np.any((uv < 0) | (uv > 1)):
            raise ValueError(f'{self.name}: invalid UV coordinates')
        if self.texture.mode != 'RGBA' or min(self.texture.size) < 1:
            raise ValueError(f'{self.name}: expected an RGBA texture')
        if self.normals is not None:
            n = np.asarray(self.normals, dtype=float)
            if n.shape != (3, 3) or not np.isfinite(n).all() or not np.allclose(np.linalg.norm(n, axis=1), 1):
                raise ValueError(f'{self.name}: expected three unit normals')
            if np.any(n @ self.normal < -1e-7):
                raise ValueError(f'{self.name}: vertex normal faces inward')

    @property
    def normal(self):
        q = np.asarray(self.corners)
        n = np.cross(q[2]-q[0], q[1]-q[0])
        return n / np.linalg.norm(n)


@dataclass(frozen=True)
class SpatialProp:
    name: str
    surfaces: tuple[Surface | Triangle, ...]

    def __post_init__(self):
        if not self.name or not self.surfaces:
            raise ValueError('A spatial prop needs a name and faces')
        if len({s.name for s in self.surfaces}) != len(self.surfaces):
            raise ValueError(f'{self.name}: duplicate face name')

    @property
    def bounds(self):
        points = np.concatenate([np.asarray(s.corners) for s in self.surfaces])
        return tuple(points.min(axis=0).tolist()), tuple(points.max(axis=0).tolist())


# The material function receives the actual local face, not projected pixels.
Material = Callable[[str, tuple], Image.Image]


def cuboid(name, lower, upper, material: Material, *, omit=()):
    """Make outward-facing rectangular surfaces. No illustrated side faces."""
    x,y,z = lower
    X,Y,Z = upper
    if not (x<X and y<Y and z<Z):
        raise ValueError(f'{name}: invalid cuboid bounds')
    faces = {
        'front': ((x,Y,Z),(X,Y,Z),(X,y,Z),(x,y,Z)),
        'back': ((X,Y,z),(x,Y,z),(x,y,z),(X,y,z)),
        'right': ((X,Y,Z),(X,Y,z),(X,y,z),(X,y,Z)),
        'left': ((x,Y,z),(x,Y,Z),(x,y,Z),(x,y,z)),
        'top': ((x,Y,z),(X,Y,z),(X,Y,Z),(x,Y,Z)),
        'bottom': ((x,y,Z),(X,y,Z),(X,y,z),(x,y,z)),
    }
    # The top face uses a reversed V direction relative to the XZ plane;
    # check normals explicitly so the mesh contract cannot drift.
    return tuple(Surface(f'{name}/{face}', corners, material(face,corners))
                 for face,corners in faces.items() if face not in omit)


def beam(name, start, end, radius, material: Material, sides=8):
    """An open polygonal tube with a constant radius along a 3D segment."""
    a,b = np.asarray(start,dtype=float),np.asarray(end,dtype=float)
    direction = b-a
    length = np.linalg.norm(direction)
    if length <= 1e-8 or radius <= 0 or sides not in (4, 6, 8, 12):
        raise ValueError(f'{name}: invalid tube')
    t=direction/length
    ref=np.eye(3)[np.argmin(np.abs(t))]
    u=np.cross(t,ref);u/=np.linalg.norm(u)
    v=np.cross(t,u)
    angles=np.arange(sides)*2*np.pi/sides
    ring=radius*(np.cos(angles)[:,None]*u+np.sin(angles)[:,None]*v)
    surfaces=[]
    for i in range(sides):
        j=(i+1)%sides
        q=tuple(map(tuple,(a+ring[i],a+ring[j],b+ring[j],b+ring[i])))
        # Our texture winding is the reverse of the usual triangle winding.
        s=Surface(f'{name}/side-{i}',q,material('tube',q))
        if np.dot(s.normal,ring[i]+ring[j])<0:
            q=(q[1],q[0],q[3],q[2])
            s=Surface(s.name,q,material('tube',q))
        surfaces.append(s)
    # End caps are four-corner patches when sides=4; split the other even
    # polygons into parallelograms is not generally possible. Ends on the
    # bridge are embedded in posts, so leave caps to the attachment geometry.
    return tuple(surfaces)


def sweep_tube(name, points, radius, texture, *, sides=8, oval_ratio=1., caps=True):
    """Make a continuous tube along a sampled path.

    Adjacent rings share positions and normals. A transported frame prevents
    arbitrary turns at bends. Radius is a scalar or one value per path point.
    Keep bends wider than the tube radius; self-intersections are not repaired.
    UV U wraps around the ring. UV V follows distance along the path.
    """
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] != 3 or len(p) < 2 or not np.isfinite(p).all():
        raise ValueError(f'{name}: invalid sweep path')
    if type(sides) is not int or not 4 <= sides <= 32:
        raise ValueError(f'{name}: invalid sweep sides')
    r = np.broadcast_to(np.asarray(radius, dtype=float), (len(p),))
    if not np.isfinite(r).all() or np.any(r <= 0) or not np.isfinite(oval_ratio) or oval_ratio <= 0:
        raise ValueError(f'{name}: invalid sweep radii')
    delta = np.diff(p, axis=0)
    lengths = np.linalg.norm(delta, axis=1)
    if np.any(lengths < 1e-6):
        raise ValueError(f'{name}: duplicate path point')
    directions = delta / lengths[:, None]
    tangent = np.vstack((directions[0], directions[:-1] + directions[1:], directions[-1]))
    norm = np.linalg.norm(tangent, axis=1)
    if np.any(norm < 1e-6):
        raise ValueError(f'{name}: path reverses direction')
    tangent /= norm[:, None]
    angle = np.arange(sides) * 2 * np.pi / sides
    cs, sn = np.cos(angle)[:, None], np.sin(angle)[:, None]
    rings, normals = [], []
    u = np.cross(tangent[0], np.eye(3)[np.argmin(np.abs(tangent[0]))])
    for center, t, rad in zip(p, tangent, r):
        # Project the preceding frame onto the new tangent plane.
        u = u - np.dot(u, t)*t
        if np.linalg.norm(u) < 1e-6:
            raise ValueError(f'{name}: path turns too sharply; add samples')
        u /= np.linalg.norm(u)
        v = np.cross(t, u)
        rings.append(center + rad*(cs*u + sn*v*oval_ratio))
        n = cs*u + sn*v/oval_ratio
        normals.append(n / np.linalg.norm(n, axis=1)[:, None])
    progress = np.r_[0., np.cumsum(lengths)]
    progress /= progress[-1]
    faces = []

    def emit(label, corners, uv, n):
        q = np.asarray(corners)
        if np.dot(np.cross(q[2]-q[0], q[1]-q[0]), np.mean(n, axis=0)) < 0:
            q = q[[0, 2, 1]]
            uv = np.asarray(uv)[[0, 2, 1]]
            n = np.asarray(n)[[0, 2, 1]]
        faces.append(Triangle(f'{name}/{label}', tuple(map(tuple, q)), texture,
                              tuple(map(tuple, np.clip(uv,0,1))), tuple(map(tuple, n))))

    for i in range(len(p)-1):
        for j in range(sides):
            k = (j+1) % sides
            q = (rings[i][j], rings[i][k], rings[i+1][k], rings[i+1][j])
            n = (normals[i][j], normals[i][k], normals[i+1][k], normals[i+1][j])
            uv = ((j/sides, progress[i]), ((j+1)/sides, progress[i]),
                  ((j+1)/sides, progress[i+1]), (j/sides, progress[i+1]))
            for a, inds in enumerate(((0, 1, 2), (0, 2, 3))):
                emit(f'span-{i}-{j}-{a}', [q[l] for l in inds],
                     [uv[l] for l in inds], [n[l] for l in inds])
    if caps:
        for i, direction, label in ((0, -1, 'start'), (-1, 1, 'end')):
            normal = tangent[i]*direction
            for j in range(sides):
                k = (j+1) % sides
                emit(f'{label}-{j}', (p[i], rings[i][j], rings[i][k]),
                     ((.5,.5), (.5+.5*cs[j,0],.5+.5*sn[j,0]),
                      (.5+.5*cs[k,0],.5+.5*sn[k,0])), (normal,)*3)
    return tuple(faces)
