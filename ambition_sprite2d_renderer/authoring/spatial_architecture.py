"""Camera-independent construction primitives for authored architecture.

Coordinates and winding follow spatial_prop. Profiles have real thickness;
texture coordinates never depend on the camera. These helpers produce visual
meshes, not physics or collision geometry.
"""
from math import pi

import numpy as np

from .spatial_prop import Surface, Triangle


def extrude_profile(name, profile, z0, z1, material, *, omit_edges=()):
    """Extrude a strictly convex XY polygon, counterclockwise from +Z.

    Cap triangles share a planar, world-aligned texture; edge surfaces use
    the existing material callback. Omit edges only at shared interior joins.
    """
    p = np.asarray(profile, dtype=float)
    if (p.ndim != 2 or p.shape[1] != 2 or len(p) < 3 or
            not np.isfinite(p).all() or not np.isfinite([z0,z1]).all() or z0 >= z1):
        raise ValueError(f'{name}: invalid extrusion profile')
    e = np.roll(p, -1, axis=0)-p
    next_e = np.roll(e, -1, axis=0)
    turns = e[:,0]*next_e[:,1]-e[:,1]*next_e[:,0]
    if np.any(turns <= 1e-8):
        raise ValueError(f'{name}: profile must be strictly convex and counterclockwise')
    # Local-turn checks alone permit star polygons; every edge must bound
    # the same convex interior.
    for a,d in zip(p,e):
        rel = p-a
        if np.any(d[0]*rel[:,1]-d[1]*rel[:,0] < -1e-7):
            raise ValueError(f'{name}: profile must be convex')
    if any(i not in range(len(p)) for i in omit_edges):
        raise ValueError(f'{name}: invalid omitted edge')
    x,y=p.min(axis=0); X,Y=p.max(axis=0)
    faces=[]
    for label,z,flip in (('front',z1,False),('back',z0,True)):
        left,right=(X,x) if flip else (x,X)
        q=((left,Y,z),(right,Y,z),(right,y,z),(left,y,z))
        tex=material(label,q)
        for i in range(1,len(p)-1):
            ids=(0,i,i+1) if flip else (0,i+1,i)
            corners=tuple((float(p[j,0]),float(p[j,1]),z) for j in ids)
            uv=tuple(((a-left)/(right-left),(Y-b)/(Y-y)) for a,b,_ in corners)
            faces.append(Triangle(f'{name}/{label}-{i}',corners,tex,uv))
    for i,(a,b) in enumerate(zip(p,np.roll(p,-1,axis=0))):
        if i in omit_edges:
            continue
        q=((*a,z1),(*b,z1),(*b,z0),(*a,z0))
        faces.append(Surface(f'{name}/edge-{i}',q,material('edge',q)))
    return tuple(faces)


def revolve_profile(name, profile, texture, *, center=(0.,0.), sides=20, smooth=True):
    """Revolve an ordered (radius, height) cross-section around world Y.

    Trace from the bottom axis along the outside, over the lip (if any),
    then toward the top axis. A basin can return down its inside wall before
    closing at the axis. Ends on the axis yield closed caps. Use a texture
    callback (span index -> RGBA image) for separately authored trim bands.
    """
    profile=np.asarray(profile,dtype=float)
    if (profile.ndim != 2 or profile.shape[1] != 2 or len(profile)<3 or
            not np.isfinite(profile).all() or np.any(profile[:,0]<0) or
            profile[0,0]!=0 or profile[-1,0]!=0 or np.any(profile[1:-1,0]<=0) or
            type(sides) is not int or not 6<=sides<=64 or
            len(center)!=2 or not np.isfinite(center).all()):
        raise ValueError(f'{name}: invalid revolution profile')
    dx,dy=np.diff(profile,axis=0).T
    if np.any(np.hypot(dx,dy)<1e-8):
        raise ValueError(f'{name}: repeated profile point')
    ang=np.arange(sides)*2*pi/sides
    directions=np.column_stack((np.cos(ang),np.zeros(sides),np.sin(ang)))
    origin=np.array((center[0],0.,center[1]))
    rings=[origin+r*directions+np.array((0.,y,0.)) for r,y in profile]
    faces=[]
    for i,(dr,dh) in enumerate(zip(dx,dy)):
        tex=texture(i) if callable(texture) else texture
        length=np.hypot(dr,dh)
        normals=(dh*directions+np.array((0.,-dr,0.)))/length
        for j in range(sides):
            k=(j+1)%sides
            a,b,c,d=rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]
            n=(normals[j],normals[k],normals[k],normals[j])
            q=(a,b,c,d)
            if dh==0:
                # Flat caps use a single XZ mapping, not radial strips.
                radius=max(profile[i,0],profile[i+1,0])
                uv=tuple((.5+(v[0]-center[0])/(2*radius),.5+(v[2]-center[1])/(2*radius)) for v in q)
            else:
                uv=((j/sides,1.),((j+1)/sides,1.),((j+1)/sides,0.),(j/sides,0.))
            for m,idx in enumerate(((0,1,2),(0,2,3))):
                pts=np.asarray([q[l] for l in idx])
                if np.linalg.norm(np.cross(pts[2]-pts[0],pts[1]-pts[0]))<1e-8:
                    continue  # collapsed ring at the axis
                uvs=tuple(tuple(np.clip(uv[l],0,1)) for l in idx)
                ns=tuple(tuple(n[l]) for l in idx) if smooth else None
                faces.append(Triangle(f'{name}/span-{i}-{j}-{m}',tuple(map(tuple,pts)),tex,uvs,ns))
    return tuple(faces)
