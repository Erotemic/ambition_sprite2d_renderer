"""Small offline mesh authoring and orthographic preview primitives.

Coordinates are x lateral, y down, z forward. Mesh faces may be quads or
triangles; triangulate concave planar artwork explicitly before rasterizing.
This module has no game or production rig dependency.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
import math
import numpy as np
from PIL import Image

@dataclass(frozen=True)
class Mesh:
    vertices: np.ndarray
    faces: tuple[tuple[int, ...], ...]

def control_mesh(rows) -> Mesh:
    """Build a closed, symmetric control mesh from explicit vertices."""
    vertices = []
    for y, half in rows:
        ring = list(half) + [(-x, z) for x, z in reversed(half[1:-1])]
        vertices.extend(((x, y, z) for x, z in ring))
    n = 2 * len(rows[0][1]) - 2
    faces = []
    for j in range(len(rows) - 1):
        for k in range(n):
            a = j * n + k
            b = j * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range((len(rows) - 1) * n, len(rows) * n)))
    return Mesh(np.asarray(vertices, dtype=float), tuple(faces))

def subdivide(mesh: Mesh) -> Mesh:
    """One Catmull-Clark step on a closed polygon mesh."""
    v, faces = (mesh.vertices, mesh.faces)
    incident_faces = defaultdict(list)
    incident_edges = defaultdict(set)
    edge_faces = defaultdict(list)
    fp = np.array([v[list(f)].mean(axis=0) for f in faces])
    for fi, f in enumerate(faces):
        for a, b in zip(f, f[1:] + f[:1]):
            e = tuple(sorted((a, b)))
            edge_faces[e].append(fi)
            incident_edges[a].add(e)
            incident_edges[b].add(e)
        for a in f:
            incident_faces[a].append(fi)
    if any((len(f) != 2 for f in edge_faces.values())):
        raise ValueError('subdivision requires a closed manifold')
    ep = {e: (v[e[0]] + v[e[1]] + fp[fs[0]] + fp[fs[1]]) / 4 for e, fs in edge_faces.items()}
    moved = []
    for i, p in enumerate(v):
        es = incident_edges[i]
        n = len(es)
        F = fp[incident_faces[i]].mean(axis=0)
        R = np.mean([(v[a] + v[b]) / 2 for a, b in es], axis=0)
        moved.append((F + 2 * R + (n - 3) * p) / n)
    out = list(moved) + list(fp) + list(ep.values())
    ei = {e: i + len(v) + len(fp) for i, e in enumerate(ep)}
    new = []
    for fi, f in enumerate(faces):
        for j, a in enumerate(f):
            new.append((a, ei[tuple(sorted((a, f[(j + 1) % len(f)])))], len(v) + fi, ei[tuple(sorted((a, f[j - 1])))]))
    return Mesh(np.asarray(out), tuple(new))

def triangles(mesh: Mesh) -> np.ndarray:
    return np.array([(f[0], f[j], f[j + 1]) for f in mesh.faces for j in range(1, len(f) - 1)], dtype=int)

def vertex_normals(mesh: Mesh) -> np.ndarray:
    t = triangles(mesh)
    v = mesh.vertices
    ns = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    if np.sum(np.einsum('ij,ij->i', v[t[:, 0]], ns)) < 0:
        ns = -ns
    out = np.zeros_like(v)
    for j in range(3):
        np.add.at(out, t[:, j], ns)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)

def ring_mesh(rings, closed=True):
    n = len(rings[0])
    v = np.concatenate(rings)
    f = []
    for j in range(len(rings) - 1):
        for k in range(n):
            a = j * n + k
            b = j * n + (k + 1) % n
            f.append((a, b, b + n, a + n))
    if closed:
        f.extend([tuple(reversed(range(n))), tuple(range(len(v) - n, len(v)))])
    return Mesh(v, tuple(f))

def tube(rows, n=20):
    rings = []
    for x, y, z, rx, rz in rows:
        rings.append(np.array([(x + rx * math.sin(a), y, z + rz * math.cos(a)) for a in np.arange(n) * 2 * math.pi / n]))
    return subdivide(ring_mesh(rings))

def ellipsoid(c, r, n=28, lat=14):
    rings = []
    for t in np.linspace(0.025, math.pi - 0.025, lat):
        rings.append(np.array([(c[0] + r[0] * math.sin(t) * math.sin(a), c[1] - r[1] * math.cos(t), c[2] + r[2] * math.sin(t) * math.cos(a)) for a in np.arange(n) * 2 * math.pi / n]))
    return ring_mesh(rings)

def raster(meshes, yaw, size=500, ss=2, *, pitch=0.0,
           scale_fraction=.77, origin_fraction=(.5,.055)):
    S = size * ss
    sc = S * scale_fraction
    a = math.radians(yaw)
    right = np.array([math.cos(a), 0, math.sin(a)])
    cam = np.array([-math.sin(a), 0, math.cos(a)])
    down = np.array([0.0, 1, 0])
    depth = np.full((S, S), -np.inf, np.float32)
    normals = np.zeros((S, S, 3), np.float32)
    pos = np.zeros_like(normals)
    mats = np.full((S, S), -1, np.int8)
    for mesh, mat in meshes:
        v = mesh.vertices
        n = vertex_normals(mesh)
        pr = np.column_stack((v @ right * sc + S * origin_fraction[0], (v[:, 1]+(v @ cam)*math.sin(math.radians(pitch))) * sc + S * origin_fraction[1], v @ cam))
        for tri in triangles(mesh):
            p = pr[tri]
            x0 = max(0, int(np.floor(p[:, 0].min())))
            x1 = min(S, int(np.ceil(p[:, 0].max())) + 1)
            y0 = max(0, int(np.floor(p[:, 1].min())))
            y1 = min(S, int(np.ceil(p[:, 1].max())) + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            A = p[1, :2] - p[0, :2]
            B = p[2, :2] - p[0, :2]
            den = A[0] * B[1] - A[1] * B[0]
            if abs(den) < 1e-10:
                continue
            Y, X = np.ogrid[y0:y1, x0:x1]
            X = X + 0.5 - p[0, 0]
            Y = Y + 0.5 - p[0, 1]
            u = (X * B[1] - Y * B[0]) / den
            w = (A[0] * Y - A[1] * X) / den
            q = 1 - u - w
            z = q * p[0, 2] + u * p[1, 2] + w * p[2, 2]
            old = depth[y0:y1, x0:x1]
            take = (u >= -1e-07) & (w >= -1e-07) & (q >= -1e-07) & (z > old)
            if not take.any():
                continue
            old[take] = z[take]
            weights = np.stack((q[take], u[take], w[take]), axis=-1)
            normals[y0:y1, x0:x1][take] = weights @ n[tri]
            pos[y0:y1, x0:x1][take] = weights @ v[tri]
            mats[y0:y1, x0:x1][take] = mat
    mask = mats >= 0
    n = normals[mask]
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-09)
    return (mask, n, pos[mask], mats[mask], right, cam, sc)

def line_dist(x, y, points):
    out = np.full(len(x), np.inf)
    for (a, b), (c, d) in zip(points, points[1:]):
        dx = c - a
        dy = d - b
        t = np.clip(((x - a) * dx + (y - b) * dy) / (dx * dx + dy * dy), 0, 1)
        out = np.minimum(out, (x - a - t * dx) ** 2 + (y - b - t * dy) ** 2)
    return np.sqrt(out)


def triangulate_contour(points):
    """Ear-clip a simple, potentially concave 2D contour without filling holes
    or notches outside its perimeter. Returns indices into the original points.
    """
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] != 2 or len(p) < 3:
        raise ValueError("expected a planar contour with at least three points")

    def cross(a, b, c):
        u, v = p[b] - p[a], p[c] - p[a]
        return u[0] * v[1] - u[1] * v[0]

    area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1))
    if abs(area) < 1e-12:
        raise ValueError("degenerate contour")
    sign = 1 if area > 0 else -1
    remaining = list(range(len(p)))
    out = []
    while len(remaining) > 3:
        for i, b in enumerate(remaining):
            a, c = remaining[i - 1], remaining[(i + 1) % len(remaining)]
            if sign * cross(a, b, c) <= 1e-12:
                continue
            if any(all(sign * cross(u, v, j) >= -1e-12 for u, v in ((a,b),(b,c),(c,a)))
                   for j in remaining if j not in (a,b,c)):
                continue
            out.append((a,b,c))
            del remaining[i]
            break
        else:
            raise ValueError("contour is not a simple nondegenerate polygon")
    out.append(tuple(remaining))
    return tuple(out)


def joined_outline(body: Image.Image, radius: int, ink: tuple[int, int, int]) -> Image.Image:
    """Expand the joined binary silhouette, then paint the original over it.

    Rasterized surfaces are opaque before the final antialiasing pass. A
    separable binary dilation is equivalent to a square maximum filter here,
    without requiring SciPy. It also avoids repeatedly filtering a large RGBA
    canvas for each individual piece.
    """
    alpha = np.asarray(body.getchannel("A"))
    if radius < 0:
        raise ValueError("negative outline radius")
    if np.any((alpha != 0) & (alpha != 255)):
        raise ValueError("outline expects an opaque/transparent raster before downsampling")
    mask = alpha != 0
    if radius:
        for axis in (0, 1):
            pad = [(0,0),(0,0)]
            pad[axis] = (radius,radius)
            padded = np.pad(mask, pad, constant_values=False)
            prefix = np.cumsum(padded, axis=axis, dtype=np.int32)
            pad[axis] = (1,0)
            prefix = np.pad(prefix, pad, constant_values=0)
            hi = [slice(None),slice(None)]
            lo = hi.copy()
            hi[axis] = slice(2*radius+1,None)
            lo[axis] = slice(None,-(2*radius+1))
            mask = prefix[tuple(hi)] - prefix[tuple(lo)] > 0
    outer = Image.new("RGBA", body.size, (*ink,255))
    outer.putalpha(Image.fromarray(mask.astype(np.uint8)*255))
    outer.alpha_composite(body)
    return outer
