"""Standalone code-rendered Mallory art prototype (not a production rig).
Surface-attached graphic strokes have output-space width, not UV-space width.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw
from . import head as sculpt
from . import geometry as geo
from .geometry import Mesh, triangles, subdivide
from ...targets._authority_insignia import CONTOURS
INK = (34, 22, 48)
LASH = (29, 23, 38)
BROW = (96, 37, 39)
LIP = (127, 50, 53)
NOSE = (164, 103, 89)
# Each row is shadow, base, highlight. Material 2 deliberately uses flat ink
# when painted (glasses and boot soles). Gold is shared by trim and insignia.
PAL = np.array([
    [[212,175,157],[238,208,186],[243,222,207]],  # skin
    [[104,26,40],[164,44,50],[190,46,54]],      # hair
    [[26,22,40],[44,42,56],[73,64,76]],        # ink
    [[150,104,48],[222,176,84],[244,208,113]], # gold
    [[113,71,37],[150,104,48],[206,149,65]],   # brass shadow
    [[117,124,141],[170,176,190],[205,216,218]], # metal
    [[22,28,54],[35,44,83],[52,65,111]],       # navy coat
    [[15,21,43],[27,35,69],[43,53,91]],        # collar
    [[172,152,144],[233,216,197],[255,244,226]], # ivory
    [[36,27,47],[59,40,57],[86,52,66]],        # waistcoat
    [[23,19,36],[37,30,49],[59,47,65]],        # glove / boot
], dtype=np.uint8)


def ring(rows, n=24):
    return geo.ring_mesh([np.array([(x + rx * math.sin(a), y, z + rz * math.cos(a)) for a in np.arange(n) * 2 * np.pi / n]) for x, y, z, rx, rz in rows])

def rod(a, b, r, mat, meshes, n=12):
    a, b = (np.array(a, float), np.array(b, float))
    axis = b - a
    if np.linalg.norm(axis) < 1e-08:
        return
    axis /= np.linalg.norm(axis)
    ref = np.array([0.0, 1.0, 0.0]) if abs(axis[1]) < 0.9 else np.array([0.0, 0.0, 1.0])
    u = np.cross(axis, ref)
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    meshes.append((geo.ring_mesh([np.array([p + r * (u * math.cos(t) + v * math.sin(t)) for t in np.arange(n) * 2 * np.pi / n]) for p in (a, b)]), mat))

def panel(points, mat, meshes):
    p = np.array(points, float)
    meshes.append((Mesh(p, (tuple(range(len(p))),)), mat))

def trim(points, mat, meshes, r=0.012):
    for a, b in zip(points, points[1:]):
        rod(a, b, r, mat, meshes)

def insignia(meshes, center, right, down, scale):
    """Project the canonical GA seal's two authored concave contours.

    Ear clipping preserves the negative space of the omega and lambda.
    The emblem is a physical flat detail, not a camera-facing sticker.
    """
    center, right, down = map(lambda x: np.asarray(x, dtype=float), (center, right, down))
    for contour in CONTOURS:
        vertices = np.array([center + scale * (x * right + y * down) for x, y in contour])
        meshes.append((Mesh(vertices, geo.triangulate_contour(contour)), 3))

def hair():
    """Coarse beveled crown with a tall, asymmetric sweeping forelock.
    Geometry, rather than a separately painted silhouette for each view.
    """
    m = sculpt.angular_hair()
    v = m.vertices.copy()
    n = 16
    for j in range(6):
        for k in range(n):
            i = j * n + k
            x, y, z = v[i]
            theta = 2 * np.pi * k / n

            def lobe(a, w):
                return math.exp(-(math.atan2(math.sin(theta - a), math.cos(theta - a)) / w) ** 2)
            peak = lobe(0.36, 0.66)
            side = lobe(-1.03, 0.75)
            rear = lobe(np.pi, 1.25)
            if j == 0:
                v[i, 1] += 0.002 - 0.033 * rear - 0.115 * peak - 0.035 * side - 0.022 * (1 - peak)
                v[i, 2] += 0.055 * peak
                v[i, 0] *= 1.09
                v[i, 2] *= 1.09
            elif j == 1:
                v[i, 1] -= 0.024 + 0.075 * peak + 0.025 * side + 0.025 * rear
                v[i, 2] += 0.045 * peak
                v[i, 0] *= 1.035
                v[i, 2] *= 1.035
            elif j == 2:
                v[i, 1] -= 0.042 * peak
                v[i, 2] += 0.03 * peak
            elif j == 3:
                v[i, 1] -= 0.03 * peak
                v[i, 2] += 0.024 * peak
    return subdivide(Mesh(v, m.faces))

def hair_tail():
    rows = [(-0.035, 0.48, -0.278, 0.105, 0.09), (-0.055, 0.59, -0.345, 0.13, 0.115), (-0.075, 0.7, -0.405, 0.14, 0.105), (-0.095, 0.8, -0.445, 0.134, 0.095), (-0.1, 0.91, -0.47, 0.117, 0.085), (-0.065, 1.025, -0.47, 0.09, 0.073), (-0.03, 1.12, -0.46, 0.044, 0.036), (-0.01, 1.17, -0.44, 0.012, 0.014)]
    return geo.tube(rows, n=12)

def head_scene(glasses=True):
    meshes = []
    head = sculpt.make_head()
    v = head.vertices.copy()
    v[:, 2] = np.where((v[:, 1] > 0.46) & (v[:, 1] < 0.7) & (v[:, 2] > 0.31), 0.31 + (v[:, 2] - 0.31) * 0.78, v[:, 2])
    head = Mesh(v, head.faces)
    for m, mat in [(head, 0), (hair(), 1), (hair_tail(), 1)]:
        v = m.vertices.copy()
        v[:, 1] = sculpt.yfinal(v[:, 1])
        meshes.append((Mesh(v, m.faces), mat))
    meshes.append((geo.ellipsoid((-0.052, 0.59, -0.345), (0.144, 0.045, 0.125)), 3))
    for s in (-1, 1):
        meshes.append((geo.ellipsoid((s * 0.3, 0.49, 0.008), (0.045, 0.074, 0.06)), 0))
        meshes.append((geo.ellipsoid((s * 0.331, 0.522, 0.045), (0.022, 0.048, 0.048)), 4))
        meshes.append((geo.ellipsoid((s * 0.346, 0.522, 0.047), (0.018, 0.039, 0.039)), 3))
    if glasses:
        head = meshes[0][0]
        project = Surface(head)
        rims = []
        for s in (-1, 1):
            coords = [(0.06, 0.439), (0.09, 0.432), (0.226, 0.436), (0.253, 0.451), (0.232, 0.498), (0.081, 0.491), (0.06, 0.439)]
            pts = []
            for x, y in coords:
                p = project.point(s * x, y)
                p[2] += 0.037
                pts.append(p)
            trim(pts, 2, meshes, 0.0095)
            outer = pts[3]
            trim([outer, (s * 0.296, 0.447, 0.136), (s * 0.334, 0.454, 0.025)], 2, meshes, 0.0105)
            rims.append(pts)
        trim([rims[0][0], (0, 0.435, 0.3), rims[1][0]], 2, meshes, 0.0105)
    return meshes

def shoulder_boards(meshes):
    """Lay the shoulder boards on the top of the actual torso/sleeve mesh.

    The source geometry differs between the hanging-arm and posed studies.
    Projecting onto the assembled garment avoids intersecting either sleeve.
    """
    tri = np.concatenate([m.vertices[triangles(m)] for m, mat in meshes if mat == 6])
    a = tri[:, 0]
    u, v = tri[:, 1] - a, tri[:, 2] - a
    det = u[:, 0]*v[:, 2] - u[:, 2]*v[:, 0]
    valid = np.abs(det) > 1e-10
    den = np.where(valid, det, 1.)

    def point(x, z):
        dx, dz = x-a[:, 0], z-a[:, 2]
        b = (dx*v[:, 2]-dz*v[:, 0])/den
        c = (u[:, 0]*dz-u[:, 2]*dx)/den
        hit = valid & (b >= -1e-8) & (c >= -1e-8) & (b+c <= 1+1e-8)
        if not hit.any():
            raise ValueError("shoulder board is outside the coat")
        y = (a[:, 1]+b*u[:, 1]+c*v[:, 1])[hit].min()
        return np.array([x, y-.016, z])

    for sign in (-1, 1):
        xs = np.linspace(.232, .425, 7)*sign
        zs = np.linspace(-.063, .063, 5)
        verts = np.array([point(x,z) for x in xs for z in zs])
        n = len(zs)
        faces = tuple((j*n+k,(j+1)*n+k,(j+1)*n+k+1,j*n+k+1)
                      for j in range(len(xs)-1) for k in range(n-1))
        meshes.append((Mesh(verts, faces), 7))
        for edge in (verts[::n],verts[n-1::n],verts[:n],verts[-n:]):
            trim(edge, 3, meshes, .009)
        x,y,z = point(sign*.265,0.)
        meshes.append((geo.ellipsoid((x,y-.008,z),(.021,.014,.021)),3))


def coat_scene(*, sleeves=True):
    m = []
    m.append((ring([(0, 0.735, 0.025, 0.105, 0.1), (0, 0.88, 0.012, 0.109, 0.1), (0, 1.06, 0.018, 0.115, 0.1), (0, 1.17, 0.03, 0.143, 0.13)]), 0))
    m.append((ring([(0, 1.05, -0.025, 0.145, 0.13), (0, 1.12, -0.024, 0.32, 0.17), (0, 1.2, -0.018, 0.43, 0.19), (0, 1.42, 0.018, 0.35, 0.218), (0, 1.64, 0.025, 0.263, 0.168), (0, 1.91, 0.02, 0.29, 0.17), (0, 2.06, 0.02, 0.3, 0.175)]), 6))
    if sleeves:
        for s in (-1, 1):
            m.append((ring([(s * 0.345, 1.15, -0.022, 0.06, 0.085), (s * 0.4, 1.23, -0.022, 0.113, 0.128), (s * 0.428, 1.42, -0.006, 0.098, 0.111), (s * 0.412, 1.67, 0.01, 0.081, 0.09), (s * 0.367, 1.92, 0.035, 0.074, 0.084), (s * 0.357, 2.06, 0.052, 0.065, 0.076)]), 6))
    if sleeves:
        shoulder_boards(m)
    for s in (-1, 1):
        collar = [(s * 0.078, 1.115, 0.172), (s * 0.116, 0.963, 0.106), (s * 0.247, 0.997, 0.02), (s * 0.274, 1.185, 0.13), (s * 0.219, 1.293, 0.208), (s * 0.14, 1.213, 0.212)]
        panel(collar, 7, m)
        trim(collar[:4], 3, m, 0.016)
        lapel = [(s * 0.26, 1.19, 0.164), (s * 0.187, 1.25, 0.218), (s * 0.266, 1.35, 0.198), (s * 0.107, 1.57, 0.235), (s * 0.092, 1.38, 0.242)]
        panel(lapel, 7, m)
        trim(lapel[1:4], 3, m, 0.014)
    panel([(-0.095, 1.35, 0.237), (0.095, 1.35, 0.237), (0.1, 1.61, 0.205), (0.079, 2.06, 0.203), (-0.079, 2.06, 0.203), (-0.1, 1.61, 0.205)], 9, m)
    folds = [(-0.075, 1.11, 0.198), (-0.025, 1.105, 0.235), (0, 1.16, 0.255), (0.031, 1.105, 0.234), (0.075, 1.11, 0.198), (0.118, 1.4, 0.275), (0.038, 1.385, 0.289), (0, 1.46, 0.28), (-0.06, 1.395, 0.29), (-0.126, 1.435, 0.265)]
    for ids in [(0, 1, 2, 8, 9), (1, 2, 7, 8), (2, 3, 6, 7), (3, 4, 5, 6)]:
        panel([folds[i] for i in ids], 8, m)
    m.append((geo.ellipsoid((0, 1.248, 0.277), (0.091, 0.091, 0.024)), 3))
    m.append((geo.ellipsoid((0, 1.248, 0.3), (0.073, 0.073, 0.014)), 7))
    insignia(m, (0, 1.248, 0.318), (1, 0, 0), (0, 1, 0), 0.06)
    for y, z in [(1.51, 0.228), (1.67, 0.204), (1.83, 0.204), (1.99, 0.204)]:
        m.append((geo.ellipsoid((0, y, z), (0.021, 0.023, 0.012)), 3))
    return m

def limb(points, radii, mat, meshes, n=14):
    """Loft cross sections normal to a polyline, with a continuous sleeve."""
    points = np.array(points, float)
    rings = []
    for i, (p, (rx, rz)) in enumerate(zip(points, radii)):
        axis = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        axis /= np.linalg.norm(axis)
        ref = np.array([1.0, 0.0, 0.0])
        u = ref - axis * (ref @ axis)
        if np.linalg.norm(u) < 0.05:
            u = np.array([0.0, 0.0, 1.0]) - axis * axis[2]
        u /= np.linalg.norm(u)
        v = np.cross(u, axis)
        v /= np.linalg.norm(v)
        rings.append(np.array([p + rx * u * math.cos(t) + rz * v * math.sin(t) for t in np.arange(n) * 2 * np.pi / n]))
    meshes.append((geo.ring_mesh(rings), mat))

def cuff(meshes, forearm, wrist):
    """Dark turned-back cuff with brass piping, fixed to the posed sleeve."""
    a, b = (np.asarray(forearm), np.asarray(wrist))
    direction = b - a
    direction /= np.linalg.norm(direction)
    back = b - 0.085 * direction
    end = b - 0.006 * direction
    limb([back, end], [(0.081, 0.088), (0.074, 0.081)], 7, meshes)
    for p, rx, rz in [(back, 0.083, 0.091), (end, 0.076, 0.084)]:
        limb([p - 0.006 * direction, p + 0.006 * direction], [(rx, rz), (rx, rz)], 3, meshes)
    outward = np.array([0.0, 0.0, 1.0])
    outward -= direction * (direction @ outward)
    outward /= np.linalg.norm(outward)
    meshes.append((geo.ellipsoid((back + end) * 0.5 + 0.086 * outward, (0.015, 0.015, 0.012)), 3))

def uniform_full():
    m = coat_scene(sleeves=False)
    rows = [(1.62, 0.282, 0.184, 0.025, 0.12), (1.91, 0.324, 0.212, 0.005, 0.23), (2.32, 0.356, 0.225, -0.035, 0.43), (2.72, 0.405, 0.254, -0.079, 0.59), (3.07, 0.437, 0.273, -0.113, 0.69)]
    nr = 25
    vs = []
    for y, rx, rz, z, gap in rows:
        for t in np.linspace(gap, math.tau - gap, nr):
            vs.append((rx * math.sin(t), y, z + rz * math.cos(t)))
    faces = [(j * nr + k, j * nr + k + 1, (j + 1) * nr + k + 1, (j + 1) * nr + k) for j in range(len(rows) - 1) for k in range(nr - 1)]
    m.append((Mesh(np.array(vs), tuple(faces)), 6))
    for k in (0, nr - 1):
        trim([vs[j * nr + k] for j in range(len(rows))], 3, m, 0.012)
    trim(vs[-nr:], 3, m, 0.016)
    # The rear waist tab follows the curvature of the coat. Its frontward
    # face is hidden under the garment; its visible surface sits just proud.
    def back_at(y,x):
        ys = [r[0] for r in rows]
        rx = np.interp(y,ys,[r[1] for r in rows])
        rz = np.interp(y,ys,[r[2] for r in rows])
        z = np.interp(y,ys,[r[3] for r in rows])
        return z-rz*np.sqrt(max(0.,1-(x/rx)**2))-.016
    xs = np.linspace(-.177,.177,7)
    tab = np.array([(x,y,back_at(y,x)) for y in (1.64,1.735) for x in xs])
    n = len(xs)
    m.append((Mesh(tab,tuple((j,j+1,j+1+n,j+n) for j in range(n-1))),7))
    trim(tab[n:],3,m,.009)
    for sign in (-1,1):
        x,y=sign*.133,1.687
        m.append((geo.ellipsoid((x,y,back_at(y,x)-.008),(.020,.020,.014)),3))
    seam = [(0,1.75,back_at(1.75,0.))]+[(0,y,z-rz-.006) for y,rx,rz,z,gap in rows[1:]]
    trim(seam,7,m,.009)
    for s in (-1, 1):
        dx = s * 0.144
        m.append((ring([(dx, 1.82, 0.011, 0.144, 0.155), (dx, 2.1, 0.016, 0.139, 0.141), (dx + s * 0.025, 2.57, 0.035, 0.107, 0.11), (dx + s * 0.032, 3.04, 0.028, 0.092, 0.089), (dx + s * 0.042, 3.38, 0.019, 0.078, 0.079)]), 10))
        m.append((ring([(dx + s * 0.035, 2.98, 0.025, 0.102, 0.103), (dx + s * 0.041, 3.16, 0.022, 0.1, 0.1), (dx + s * 0.05, 3.52, 0.018, 0.081, 0.083), (dx + s * 0.047, 3.8, 0.023, 0.075, 0.081)]), 10))
        m.append((ring([(dx + s * 0.047, 3.73, 0.061, 0.087, 0.129), (dx + s * 0.047, 3.81, 0.09, 0.098, 0.166), (dx + s * 0.047, 3.93, 0.093, 0.102, 0.173), (dx + s * 0.047, 3.99, 0.093, 0.105, 0.174)], n=12), 10))
        m.append((ring([(dx + s * 0.035, 2.99, 0.025, 0.105, 0.107), (dx + s * 0.035, 3.035, 0.025, 0.105, 0.107)]), 7))
        m.append((ring([(dx+s*.047,3.955,.093,.105,.174),
                        (dx+s*.047,3.99,.093,.108,.178)],n=12),2))
    limb([(-0.35, 1.17, -0.02), (-0.426, 1.29, 0.005), (-0.49, 1.54, 0.054), (-0.44, 1.67, 0.142), (-0.279, 1.7, 0.23)], [(0.102, 0.12), (0.104, 0.116), (0.085, 0.097), (0.077, 0.085), (0.068, 0.074)], 6, m)
    cuff(m, (-0.44, 1.67, 0.142), (-0.279, 1.7, 0.23))
    limb([(-0.279, 1.7, 0.23), (-0.232, 1.71, 0.25), (-0.185, 1.68, 0.254)], [(0.067, 0.072), (0.055, 0.06), (0.049, 0.055)], 10, m)
    limb([(0.35, 1.17, -0.02), (0.418, 1.29, 0.005), (0.436, 1.54, 0.06), (0.39, 1.62, 0.15), (0.244, 1.45, 0.3)], [(0.102, 0.12), (0.102, 0.11), (0.081, 0.091), (0.074, 0.079), (0.064, 0.068)], 6, m)
    cuff(m, (0.39, 1.62, 0.15), (0.244, 1.45, 0.3))
    limb([(0.244, 1.45, 0.3), (0.207, 1.42, 0.32), (0.179, 1.39, 0.336)], [(0.06, 0.063), (0.053, 0.055), (0.039, 0.048)], 10, m)
    shoulder_boards(m)
    q = np.array([(0.09, 1.28, 0.331), (0.35, 1.32, 0.368), (0.3, 1.66, 0.43), (0.04, 1.62, 0.392)])
    vv = np.concatenate([q, q + np.array([0, 0, 0.035])])
    m.append((Mesh(vv, ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))), 7))
    trim([tuple(vv[i]) for i in (4, 5, 6, 7, 4)], 3, m, 0.006)
    cen = vv[4:].mean(axis=0)
    u = vv[5] - vv[4]
    u /= np.linalg.norm(u)
    v = vv[7] - vv[4]
    v -= u * (v @ u)
    v /= np.linalg.norm(v)
    normal = np.cross(u, v)
    normal *= 1 if normal[2] >= 0 else -1
    insignia(m, cen + 0.009 * normal, u, v, 0.072)
    return m

class Surface:
    """Front ray intersection for a mark defined in head-local x,y coordinates."""

    def __init__(self, mesh):
        self.tri = mesh.vertices[triangles(mesh)]
        self.a = self.tri[:, 0]
        self.u = self.tri[:, 1] - self.a
        self.v = self.tri[:, 2] - self.a
        self.det = self.u[:, 0] * self.v[:, 1] - self.u[:, 1] * self.v[:, 0]

    def point(self, x, y):
        y = float(sculpt.yfinal(y))
        dx = x - self.a[:, 0]
        dy = y - self.a[:, 1]
        valid = np.abs(self.det) > 1e-10
        den = np.where(valid, self.det, 1)
        u = (dx * self.v[:, 1] - dy * self.v[:, 0]) / den
        v = (self.u[:, 0] * dy - self.u[:, 1] * dx) / den
        inside = valid & (u >= -1e-07) & (v >= -1e-07) & (u + v <= 1 + 1e-07)
        if not inside.any():
            return np.array([x, y, -10.0])
        z = self.a[:, 2] + u * self.u[:, 2] + v * self.v[:, 2]
        return np.array([x, y, z[inside].max()])

    def path(self, points, step=0.006):
        out = []
        for a, b in zip(points, points[1:]):
            a, b = (np.array(a), np.array(b))
            n = max(2, int(np.linalg.norm(b - a) / step) + 1)
            out.extend((self.point(*p) for p in np.linspace(a, b, n, endpoint=False)))
        out.append(self.point(*points[-1]))
        return np.array(out)

def eyes(mood='sly', size=1100):
    im = Image.new('RGBA', (size, size))
    marks = []

    def p(x, y):
        return ((x + 0.5) * size, y * size)
    for s in (-1, 1):
        sh = -0.003 if s < 0 else 0.004
        lift = 0.013 if mood == 'surprise' else 0
        top = [(0.066, 0.451 + sh), (0.106, 0.425 + sh - lift), (0.149, 0.419 + sh - lift), (0.193, 0.43 + sh - lift), (0.237, 0.45 + sh)]
        bot = [(0.217, 0.474 + sh + lift * 0.55), (0.177, 0.488 + sh + lift), (0.134, 0.488 + sh + lift), (0.096, 0.475 + sh), (0.066, 0.451 + sh)]
        if mood == 'sly':
            top = [(0.066, 0.452 + sh), (0.11, 0.439 + sh), (0.153, 0.429 + sh), (0.193, 0.434 + sh), (0.237, 0.449 + sh)]
        if mood == 'delight':
            top = [(0.066, 0.452 + sh), (0.111, 0.435 + sh), (0.154, 0.431 + sh), (0.197, 0.437 + sh), (0.237, 0.451 + sh)]
            bot = [(0.212, 0.471 + sh), (0.166, 0.48 + sh), (0.12, 0.477 + sh), (0.066, 0.452 + sh)]

        def mirror(pts):
            return [(s * x, y) for x, y in pts]
        ap = Image.new('L', im.size)
        ImageDraw.Draw(ap).polygon([p(*a) for a in mirror(top + bot)], fill=255)
        layer = Image.new('RGBA', im.size, (252, 241, 225, 255))
        d = ImageDraw.Draw(layer)

        def oval(x, y, rx, ry, c):
            d.ellipse([p(x - rx, y - ry), p(x + rx, y + ry)], fill=c)
        oval(s * 0.145, 0.454 + sh, 0.037, 0.04, (48, 108, 109, 255))
        oval(s * 0.145, 0.454 + sh, 0.029, 0.033, (87, 157, 155, 255))
        oval(s * 0.142, 0.452 + sh, 0.022, 0.026, (*LASH, 255))
        oval(s * 0.134, 0.436 + sh, 0.009, 0.01, (255, 250, 240, 255))
        layer.putalpha(ap)
        im.alpha_composite(layer)
        marks.append((mirror(top), LASH, 0.021))
        marks.append((mirror([top[-2], top[-1], (0.247, 0.438 + sh)]), LASH, 0.017))
        marks.append((mirror(bot[:-1]), (159, 111, 99), 0.006))
        if mood == 'surprise':
            b = [(0.072, 0.37), (0.128, 0.323), (0.19, 0.322), (0.239, 0.355)]
        elif mood == 'delight':
            b = [(0.072, 0.39), (0.132, 0.345), (0.185, 0.337), (0.236, 0.36)]
        else:
            b = [(0.064, 0.394), (0.13, 0.348), (0.189, 0.34), (0.239, 0.359)]
        if s < 0 and mood == 'sly':
            b = [(x, y - 0.007) for x, y in b]
        marks.append((mirror(b), BROW, 0.028))
    if mood == 'delight':
        d = ImageDraw.Draw(im)
        shape = [(-0.101, 0.706), (-0.04, 0.727), (0.025, 0.724), (0.1, 0.695), (0.069, 0.754), (0.007, 0.773), (-0.055, 0.749)]
        d.polygon([p(*a) for a in shape], fill=(92, 29, 44, 255))
        d.polygon([p(*a) for a in [(-0.075, 0.715), (-0.026, 0.735), (0.033, 0.733), (0.075, 0.709), (0.059, 0.731), (0.006, 0.745), (-0.05, 0.736)]], fill=(250, 239, 220, 255))
        marks.append((shape + [shape[0]], LIP, 0.013))
    elif mood == 'surprise':
        d = ImageDraw.Draw(im)
        d.ellipse([p(-0.033, 0.701), p(0.039, 0.77)], fill=(107, 40, 47, 255))
    else:
        marks.append(([(-0.086, 0.71), (-0.035, 0.722), (0.018, 0.729), (0.082, 0.706)], LIP, 0.019))
    return (np.asarray(im), marks)

def render(meshes, yaw, *, size=550, bust=False, full=False, mood='sly', ss=2, stable_ink=True):
    scale = 0.285 if full else 0.53 if bust else 0.91
    shift = 0.018 if full else 0.038 if bust else 0.085
    scaled = []
    for m, mat in meshes:
        v = m.vertices * scale
        v[:, 1] += shift
        scaled.append((Mesh(v, m.faces), mat))
    mask, n, world, mat, right, cam, sc = geo.raster(scaled, yaw, size=size, ss=ss)
    world[:, 1] -= shift
    world /= scale
    sc *= scale
    S = size * ss
    ox = S * 0.5
    oy = S * 0.055 + shift * S * 0.77
    light = right * 0.4 - np.array([0, 0.42, 0]) + cam * 0.81
    light /= np.linalg.norm(light)
    dot = n @ light
    colors = PAL[mat, np.digitize(dot, [-0.1, 0.41])].copy()
    colors[mat == 2] = [36, 27, 45]
    x, y, z = world.T
    skin = mat == 0
    X = x[skin]
    Y = y[skin]
    Z = z[skin]
    N = n[skin]
    ll = light.copy()
    ll[1] = 0
    ll /= np.linalg.norm(ll)
    score = X * ll[0] + Z * ll[2]
    bend = np.interp(Y, [0.22, 0.38, 0.48, 0.64, 0.8, 0.91], [0.0, -0.005, 0.02, -0.012, -0.004, -0.022])
    skincol = np.tile(PAL[0, 1], (len(X), 1))
    skincol[score < 0.08 + bend] = PAL[0, 0]
    skincol[score > 0.236 + bend] = PAL[0, 2]
    under = (Y > 0.57) & (Y < 0.68) & (Z > 0.34) & (np.abs(X) < 0.115) & (N[:, 1] > 0.73) & (Y > 0.615)
    if abs(cam[0]) > 0.5:
        skincol[under] = [222, 185, 165]
    colors[skin] = skincol
    H = mat == 1
    colors[H] = [165, 41, 52]
    colors[H & ((dot < -0.2) | (y > 0.37) & (z < 0.02))] = [108, 25, 43]
    colors[H & (y < 0.26) & (dot > 0.52)] = [191, 52, 59]
    for pts, width in [([(-0.235, 0.337), (-0.12, 0.2), (0.08, 0.105), (0.25, 0.065)], 0.012), ([(-0.16, 0.31), (0.015, 0.228), (0.18, 0.177), (0.3, 0.122)], 0.011)]:
        band = H & (np.abs(x) > 0.13) & (y < 0.46) & (geo.line_dist(z, y, pts) < width)
        colors[band] = [102, 27, 42]
    tail = H & (y > 0.57) & (z < -0.25)
    colors[tail & (x + 0.18 * y < 0.06) & (dot < 0.33)] = [122, 27, 44]
    tex, marks = eyes(mood)
    T = len(tex)
    yy = np.where(y > 0.48, 0.48 + (y - 0.48) / sculpt.SQUASH, y)
    ix = np.clip(((x + 0.5) * T).astype(int), 0, T - 1)
    iy = np.clip((yy * T).astype(int), 0, T - 1)
    t = tex[iy, ix]
    active = skin & (n[:, 2] > 0.07) & (z > 0.11) & (t[:, 3] > 0)
    colors[active] = t[active, :3]
    rgba = np.zeros((S, S, 4), np.uint8)
    rgba[mask, :3] = colors
    rgba[mask, 3] = 255
    body = Image.fromarray(rgba)
    if stable_ink:
        surf = Surface(meshes[0][0])
        depth = np.full((S, S), -np.inf)
        depth[mask] = world @ cam
        skinmask = np.zeros((S, S), bool)
        skinmask[mask] = skin
        s = -1 if yaw >= 0 else 1
        if abs(yaw) < 100:
            anchor = surf.point(s * 0.036, 0.637)
            apx = float(anchor @ right * sc + ox)
            apy = float(anchor[1] * sc + oy)
            ix0 = int(np.clip(round(apx), 0, S - 1))
            iy0 = int(np.clip(round(apy), 0, S - 1))
            if skinmask[iy0, ix0] and anchor @ cam >= depth[iy0, ix0] - 0.035:
                flip = 1 if yaw >= 0 else -1
                q = [(-0.021, -0.013), (-0.007, 0.004), (0.023, 0.005)] if abs(yaw) > 15 else [(-0.02, -0.008), (-0.006, 0.005), (0.018, 0.005)]
                pts = [(apx + flip * a * sc, apy + b * sc) for a, b in q]
                layer = Image.new('RGBA', body.size)
                dr = ImageDraw.Draw(layer)
                dr.line(pts, fill=(*NOSE, 255), width=max(1, round(0.017 * sc)), joint='curve')
                aa = np.asarray(layer.getchannel('A')).copy()
                aa[~skinmask] = 0
                layer.putalpha(Image.fromarray(aa))
                body.alpha_composite(layer)
        for path, col, w in marks:
            p = surf.path(path)
            d = p @ cam
            px = p @ right * sc + ox
            py = p[:, 1] * sc + oy
            xi = np.clip(np.round(px).astype(int), 0, S - 1)
            yi = np.clip(np.round(py).astype(int), 0, S - 1)
            ok = (p[:, 2] > -1) & (px >= 0) & (px < S) & (py >= 0) & (py < S) & skinmask[yi, xi] & (d >= depth[yi, xi] - 0.025)
            layer = Image.new('RGBA', body.size)
            dr = ImageDraw.Draw(layer)
            width = max(1, round(w * sc))
            rad = width / 2
            runs = []
            run = []
            for a, b, vis in zip(px, py, ok):
                if vis:
                    run.append((float(a), float(b)))
                elif run:
                    runs.append(run)
                    run = []
            if run:
                runs.append(run)
            for run in runs:
                if len(run) < 2:
                    continue
                dr.line(run, fill=(*col, 255), width=width, joint='curve')
                for a, b in (run[0], run[-1]):
                    dr.ellipse((a - rad, b - rad, a + rad, b + rad), fill=(*col, 255))
            a = np.asarray(layer.getchannel('A')).copy()
            a[~skinmask] = 0
            layer.putalpha(Image.fromarray(a))
            body.alpha_composite(layer)
    outer = geo.joined_outline(body, max(1, round(0.033 * sc)), INK)
    return outer.resize((size, size), Image.Resampling.LANCZOS)
