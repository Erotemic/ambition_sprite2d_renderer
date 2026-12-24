"""Paint a solid distance field as an inked, flat-toned local raster.

Use this for a character whose material is one soft or cast mass: the same
solid gives consistent art at every yaw, and a change of its shape (a slump,
a dent, a bulge) stays a change of the material.

Points use the axes of ``rig.yaw_camera``: lateral, down, forward. The
camera is orthographic. ``tilt`` lowers the view so that upward planes show.
A solid is a function from arrays ``(x, y, z)`` to a signed distance.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Sequence

import numpy as np
from PIL import Image

Array = np.ndarray
Field = Callable[[Array, Array, Array], Array]
Color = tuple[int, int, int]


# Solids. Each returns a distance. Negative values are inside.

def ellipsoid(x, y, z, center, radii):
    a = (x-center[0])/radii[0], (y-center[1])/radii[1], (z-center[2])/radii[2]
    k = np.sqrt(a[0]*a[0]+a[1]*a[1]+a[2]*a[2])
    g = np.sqrt((a[0]/radii[0])**2+(a[1]/radii[1])**2+(a[2]/radii[2])**2)
    return k*(k-1.)/np.maximum(g, 1e-6)


def capsule(x, y, z, a, b, ra, rb=None):
    """A round bar from a to b. Give rb to taper it."""
    rb = ra if rb is None else rb
    d = tuple(q-p for p, q in zip(a, b))
    h = np.clip(((x-a[0])*d[0]+(y-a[1])*d[1]+(z-a[2])*d[2])/max(sum(v*v for v in d), 1e-9), 0., 1.)
    return np.sqrt((x-a[0]-d[0]*h)**2+(y-a[1]-d[1]*h)**2+(z-a[2]-d[2]*h)**2)-(ra+(rb-ra)*h)


def bar(x, y, z, a, b, ra, rb=None, *, round_=1.5):
    """A bar with flat cut ends from a to b."""
    rb = ra if rb is None else rb
    d = np.subtract(b, a)
    length = float(np.linalg.norm(d))
    d = d/length
    h = (x-a[0])*d[0]+(y-a[1])*d[1]+(z-a[2])*d[2]
    r = np.sqrt(np.maximum((x-a[0]-d[0]*h)**2+(y-a[1]-d[1]*h)**2+(z-a[2]-d[2]*h)**2, 0.))
    side = r-(ra+(rb-ra)*np.clip(h/length, 0., 1.))+round_
    end = np.abs(h-length/2)-length/2+round_
    return np.minimum(np.maximum(side, end), 0.)+np.hypot(np.maximum(side, 0.), np.maximum(end, 0.))-round_


def planes(x, y, z, faces: Sequence[tuple[tuple[float, float, float], float]], bevel: float):
    """A convex block. Each face gives a normal and its offset."""
    out = None
    for normal, offset in faces:
        n = np.asarray(normal, float)
        n = n/np.linalg.norm(n)
        d = x*n[0]+y*n[1]+z*n[2]-offset
        out = d if out is None else -blend(-out, -d, bevel)
    return out


def blend(a, b, k):
    """A union with a fillet of width k."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k-np.abs(a-b), 0.)/k
    return np.minimum(a, b)-h*h*k*.25


def carve(a, b, k):
    """Remove b from a. Round the lip by k."""
    return -blend(-a, b, k)


@dataclass(frozen=True)
class Tones:
    """The flat tones of a material, from its lower planes to its upper planes."""

    shadow: Color
    dark: Color
    base: Color
    mid: Color
    light: Color
    # The polish of a convex worn edge and the core of a highlight.
    worn: Color


@dataclass(frozen=True)
class Ink:
    edge: Color = (25, 29, 38)
    width: float = 2.2
    crease: float = 1.25
    # The levels of light at which the tone changes.
    steps: tuple[float, float, float, float] = (-.36, .02, .40, .74)
    glint: float = .965
    # The convex curvature, per pixel, that shows bare metal.
    wear: float = .15
    light: tuple[float, float, float] = (-.42, -.80, .43)


def _normalize(v):
    v = np.asarray(v, float)
    return v/np.linalg.norm(v)


def _ramp(v, at, soft=.035):
    return np.clip((v-at)/soft+.5, 0., 1.)[..., None]


def _grow(mask, radius):
    """Give the coverage of a mask after a round expansion."""
    out = mask.astype(np.float32)
    n = math.ceil(radius)
    for dy in range(-n, n+1):
        for dx in range(-n, n+1):
            weight = min(1., radius+.5-math.hypot(dx, dy))
            if weight > 0:
                out = np.maximum(out, weight*_shift(mask, dx, dy))
    return out


def _shift(a, dx, dy):
    out = np.zeros_like(a, dtype=np.float32)
    h, w = a.shape
    out[max(0, dy):h+min(0, dy), max(0, dx):w+min(0, dx)] = \
        a[max(0, -dy):h+min(0, -dy), max(0, -dx):w+min(0, -dx)]
    return out


def _march(solid, points, into, t, radius, reach, *, cone=False):
    """Advance each ray until the solid is within ``radius`` of it.

    A cone stops short of the solid. A ray ends on it.
    """
    short = radius if cone else 0.
    t = t.copy()
    hit = np.zeros(len(points), bool)
    ii = np.nonzero(t < reach)[0]
    for _ in range(110):
        if not len(ii):
            break
        p = points[ii]+t[ii, None]*into
        d = solid(p[:, 0], p[:, 1], p[:, 2])
        done = d < radius
        hit[ii[done]] = True
        t[ii] += np.where(cone & done, 0., (d-short)*.80+(.05 if cone else 0.))
        ii = ii[~done & (t[ii] < reach)]
    return t, hit


def paint(solid: Field, box: tuple[float, float, float, float], *, yaw: float, tilt: float = 9.,
          tones: Tones, scale: int = 2, ink: Ink = Ink(), roll: float = 0.,
          decal: Callable | None = None, behind: Field | None = None, reach: float = 170.) -> Image.Image:
    """Ray-march the solid in ``box`` (screen units) and return its raster.

    ``roll`` turns the light against the screen, for a part that the scene
    rotates later. ``decal(x, y, z, rgb)`` returns new colors for the surface
    points, after the tones and before the ink. ``behind`` is a solid that
    this part grows out of: the surface inside it stays unpainted, without an
    ink line, so that the part joins the art below it.
    """
    a, e = math.radians(yaw), math.radians(tilt)
    right = np.array((math.cos(a), 0., math.sin(a)))
    away = np.array((math.sin(a), 0., -math.cos(a)))
    into = away*math.cos(e)+np.array((0., math.sin(e), 0.))
    down = np.array((0., math.cos(e), 0.))-away*math.sin(e)
    x0, y0, x1, y1 = box
    w, h = math.ceil((x1-x0)*scale), math.ceil((y1-y0)*scale)
    u, v = np.meshgrid((np.arange(w)+.5)/scale+x0, (np.arange(h)+.5)/scale+y0)
    start = u[..., None]*right+v[..., None]*down-into*reach

    # March one cone for each block of pixels first. It stops where the solid
    # enters the cone, so each pixel ray starts near its surface.
    block = 6
    rows, cols = -(-h//block), -(-w//block)
    cu, cv = np.meshgrid((np.arange(cols)+.5)*block/scale+x0, (np.arange(rows)+.5)*block/scale+y0)
    coarse = (cu[..., None]*right+cv[..., None]*down-into*reach).reshape(-1, 3)
    near = _march(solid, coarse, into, np.zeros(len(coarse)), .75*block/scale, 2*reach,
                  cone=True)[0]
    t = np.repeat(np.repeat(near.reshape(rows, cols), block, 0), block, 1)[:h, :w].reshape(-1)
    t, hit = _march(solid, start.reshape(-1, 3), into, t, .06, 2*reach)
    hit = hit.reshape(h, w)
    depth = t.reshape(h, w)
    if not hit.any():
        return Image.new('RGBA', (w, h))

    at = np.nonzero(hit)
    p = start[at]+depth[at][:, None]*into
    grad = np.empty_like(p)
    for i in range(3):
        o = np.zeros(3)
        o[i] = .55
        q, r = p+o, p-o
        grad[:, i] = solid(*q.T)-solid(*r.T)
    grad /= np.maximum(np.linalg.norm(grad, axis=1, keepdims=True), 1e-6)
    normal = np.zeros((h, w, 3))
    normal[at] = np.stack((grad@right, grad@down, -(grad@into)), axis=1)

    rr = math.radians(roll)
    lx, ly, lz = ink.light
    key = _normalize((lx*math.cos(rr)+ly*math.sin(rr), -lx*math.sin(rr)+ly*math.cos(rr), lz))
    lit = normal@key
    half = _normalize(key+np.array((0., 0., 1.)))
    colors = [np.asarray(c, float) for c in (tones.shadow, tones.dark, tones.base, tones.mid, tones.light)]
    rgb = np.broadcast_to(colors[0], (h, w, 3)).copy()
    for level, color in zip(ink.steps, colors[1:]):
        k = _ramp(lit, level)
        rgb = rgb*(1-k)+color*k
    k = _ramp(normal@half, ink.glint, .012)
    rgb = rgb*(1-k)+np.asarray(tones.worn, float)*k

    # Curvature from the screen normals: worn convex edges, dark concave folds.
    nx, ny = normal[..., 0], normal[..., 1]
    inner = hit & (_grow(~hit, 2.) < .5)
    gap = np.zeros((h, w))
    curve = np.zeros((h, w))
    for dx, dy in ((1, 0), (0, 1)):
        f, b = np.roll(depth, (-dy, -dx), (0, 1)), np.roll(depth, (dy, dx), (0, 1))
        gap = np.maximum(gap, np.maximum(np.abs(f-depth), np.abs(b-depth)))
        n = nx if dx else ny
        curve += (np.roll(n, (-dy, -dx), (0, 1))-np.roll(n, (dy, dx), (0, 1)))*scale/2
    step = inner & (gap*scale > 9.)
    smooth = inner & ~(_grow(step, 2.) > .3)
    k = (np.clip((curve-ink.wear)/.07, 0., 1.)*smooth*np.clip(lit+.55, 0., 1.))[..., None]
    rgb = rgb*(1-k)+np.asarray(tones.worn, float)*k
    k = (np.clip((-curve-.13)/.10, 0., 1.)*smooth*.85)[..., None]
    rgb = rgb*(1-k)+np.asarray(tones.shadow, float)*k
    if decal is not None:
        rgb[at] = decal(p[:, 0], p[:, 1], p[:, 2], rgb[at])

    edge = np.asarray(ink.edge, float)
    k = _grow(step, ink.crease*scale/2-.5)[..., None]
    rgb = rgb*(1-k)+edge*k
    solid_mask = hit.astype(np.float32)
    cover = _grow(hit, ink.width*scale/2)
    core = 1-_grow(~hit, ink.width*scale/2)
    core = np.clip(core, 0., 1.)[..., None]*solid_mask[..., None]
    rgb = rgb*core+edge*(1-core)
    if behind is not None:
        buried = np.zeros((h, w), bool)
        buried[at] = behind(*p.T) < 0
        # Take the ink next to the buried surface with it.
        near = _grow(buried, ink.width*scale/2+1) > .5
        cover = cover*(1-(buried | (near & ~hit)))
    out = np.dstack((np.clip(rgb, 0, 255), cover*255)).round().astype(np.uint8)
    return Image.fromarray(out, 'RGBA')
