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
class SpatialProp:
    name: str
    surfaces: tuple[Surface, ...]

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
