"""Common surface-attached, view-independent graphic ink for mesh previews.

The author supplies paths in (x, y) on the front of a head.  The paths are
lifted onto the connected mesh by front-ray intersection, then drawn at
constant output-space width and clipped against the depth buffer.  This
keeps a brow, eyelid, or smile from thinning as its surface turns away.
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageDraw
from .geometry import triangles


class Surface:
    def __init__(self, mesh, map_y=lambda y: y):
        tri = mesh.vertices[triangles(mesh)]
        self.a = tri[:, 0]
        self.u = tri[:, 1] - self.a
        self.v = tri[:, 2] - self.a
        self.det = self.u[:, 0] * self.v[:, 1] - self.u[:, 1] * self.v[:, 0]
        self.map_y = map_y

    def point(self, x, y):
        y = float(self.map_y(y))
        dx, dy = x - self.a[:, 0], y - self.a[:, 1]
        valid = abs(self.det) > 1e-10
        den = np.where(valid, self.det, 1.)
        u = (dx * self.v[:, 1] - dy * self.v[:, 0]) / den
        v = (self.u[:, 0] * dy - self.u[:, 1] * dx) / den
        inside = valid & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7)
        if not inside.any():
            return np.array([x, y, -10.])
        z = self.a[:, 2] + u * self.u[:, 2] + v * self.v[:, 2]
        return np.array([x, y, z[inside].max()])

    def path(self, points, step=.006):
        points = np.asarray(points, float)
        samples = []
        for a, b in zip(points, points[1:]):
            n = max(2, int(np.linalg.norm(b - a) / step) + 1)
            samples.extend(self.point(*p) for p in np.linspace(a, b, n, endpoint=False))
        samples.append(self.point(*points[-1]))
        return np.asarray(samples)


def paint_marks(body, surface, marks, *, depth, skinmask, right, cam, scale, origin, pitch=0.0):
    """Composite depth-tested paths, each (points, RGB, width in head units).

    `depth` and `skinmask` are in the *same* frame coordinates as `body`.
    Widths are applied after projection.  Filled apertures can still be
    painted as surface colors and foreshorten normally.
    """
    ox, oy = origin
    W, H = body.size
    for path, color, width in marks:
        p = surface.path(path)
        px, py, z = p @ right * scale + ox, (p[:, 1]+(p @ cam)*math.sin(math.radians(pitch))) * scale + oy, p @ cam
        xi = np.clip(np.rint(px).astype(int), 0, W - 1)
        yi = np.clip(np.rint(py).astype(int), 0, H - 1)
        visible = ((p[:, 2] > -1) & (px >= 0) & (px < W) &
                   (py >= 0) & (py < H) & skinmask[yi, xi] &
                   (z >= depth[yi, xi] - .022))
        layer = Image.new('RGBA', body.size)
        dr = ImageDraw.Draw(layer)
        width = max(1, round(width * scale))
        r = width / 2
        runs = []
        run = []
        for x, y, ok in zip(px, py, visible):
            if ok:
                run.append((float(x), float(y)))
            elif run:
                runs.append(run)
                run = []
        if run:
            runs.append(run)
        for run in runs:
            if len(run) < 2:
                continue
            dr.line(run, fill=(*color, 255), width=width, joint='curve')
            for x, y in (run[0], run[-1]):
                dr.ellipse((x-r,y-r,x+r,y+r), fill=(*color,255))
        alpha = np.asarray(layer.getchannel('A')).copy()
        alpha[~skinmask] = 0
        layer.putalpha(Image.fromarray(alpha))
        body.alpha_composite(layer)
