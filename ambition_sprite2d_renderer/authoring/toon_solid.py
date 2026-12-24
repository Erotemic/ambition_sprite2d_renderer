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
    """The flat paint of a material."""

    shadow: Color
    base: Color
    light: Color
    # The brush strokes on the lit edges.
    stroke: Color


@dataclass(frozen=True)
class Ink:
    """How the hand draws. Widths are in frame pixels."""

    edge: Color = (25, 29, 38)
    # The outline swells from the lit side to the shaded side.
    thin: float = 1.3
    heavy: float = 3.4
    # The inner lines taper and break. None uses the edge color.
    crease: float = 1.5
    inner: Color | None = None
    # The depth between two overlapped surfaces that draws an inner line.
    gap: float = 9.
    # The concave curvature, per pixel, that draws a fold.
    fold: float = .17
    # The levels of light where the shadow ends and the light shape starts.
    shade: float = -.02
    lit: float = .62
    # The paint follows the large forms. This is the blur of the small ones.
    simplify: float = 2.6
    # The convex curvature, per pixel, that can take a brush stroke.
    stroke: float = .12
    stroke_width: float = 1.5
    # The unsteadiness of the line.
    wobble: float = .9
    light: tuple[float, float, float] = (-.42, -.80, .43)


def _normalize(v):
    v = np.asarray(v, float)
    return v/np.linalg.norm(v)


def _cut(v, at):
    """A clean paint edge, one pixel soft, where the field passes a level."""
    gy, gx = np.gradient(v)
    return np.clip((v-at)/np.clip(1.4*np.hypot(gx, gy), 1e-3, .2)+.5, 0., 1.)[..., None]


def _wander(u, v, seed=0.):
    """A slow, smooth field from -1 to 1 for the unsteady hand."""
    return (np.sin(u*.083+1.7*np.sin(v*.041+seed)+seed)*.6
            + np.sin(v*.117-1.3*np.sin(u*.057+2*seed)+3*seed)*.4)


def _blur(a, mask, sigma, pool):
    """Smooth an array over the painted pixels only, on a pooled grid."""
    h, w = mask.shape
    rows, cols = -(-h//pool), -(-w//pool)
    small = np.zeros((rows*pool, cols*pool, a.shape[2]+1))
    small[:h, :w] = np.dstack((a*mask[..., None], mask))
    small = small.reshape(rows, pool, cols, pool, -1).mean(axis=(1, 3))
    n = math.ceil(2*sigma/pool)
    taps = np.exp(-.5*(np.arange(-n, n+1)*pool/max(sigma, 1e-3))**2)
    for axis in (0, 1):
        small = sum(k*np.roll(small, i-n, axis) for i, k in enumerate(taps))
    out = _sample(small, ((np.arange(w)+.5)/pool-.5)[None]+np.zeros((h, 1)),
                  ((np.arange(h)+.5)/pool-.5)[:, None]+np.zeros((1, w)))
    return out[..., :-1]/np.maximum(out[..., -1:], 1e-6)


def _sample(a, px, py):
    """Read an image at fractional pixels."""
    h, w = a.shape[:2]
    px, py = np.clip(px, 0, w-1.001), np.clip(py, 0, h-1.001)
    i, j = px.astype(int), py.astype(int)
    f, g = (px-i)[..., None], (py-j)[..., None]
    return ((a[j, i]*(1-f)+a[j, i+1]*f)*(1-g)+(a[j+1, i]*(1-f)+a[j+1, i+1]*f)*g)


def _grow(mask, radius):
    """Give the coverage of a mask after a round expansion."""
    n = math.ceil(radius)
    far = np.float32(4*n+4)
    # The distance along the row first, then the round distance down the column.
    row = np.where(mask, np.float32(0), far)
    for dx in range(1, n+1):
        for side in (-dx, dx):
            row = np.minimum(row, np.where(_shift(mask, side, 0) > .5, np.float32(dx), far))
    square = row*row
    best = square
    for dy in range(1, n+1):
        for side in (-dy, dy):
            moved = np.full_like(square, far*far)
            h = len(square)
            moved[max(0, side):h+min(0, side)] = square[max(0, -side):h+min(0, -side)]
            best = np.minimum(best, moved+dy*dy)
    return np.maximum(np.clip(radius+.5-np.sqrt(best), 0, 1), mask.astype(np.float32))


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
          decal: Callable | None = None, behind: Field | None = None, root: float = 0., reach: float = 170.) -> Image.Image:
    """Ray-march the solid in ``box`` (screen units) and return its raster.

    ``roll`` turns the light against the screen, for a part that the scene
    rotates later. ``decal(x, y, z, rgb)`` returns new colors for the surface
    points, after the paint and before the ink. ``behind`` is a solid that
    this part grows out of: the surface inside it stays unpainted, without an
    ink line, so that the part joins the art below it. ``root`` is the radius
    about the origin without an outline, for a soft limb that flows out of
    the part below it.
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
    broad = _blur(normal, hit, ink.simplify*scale, scale)
    broad /= np.maximum(np.linalg.norm(broad, axis=2, keepdims=True), 1e-6)
    lit = broad@key+.07*_wander(u, v)
    shadow, base, light = (np.asarray(c, float) for c in (tones.shadow, tones.base, tones.light))
    k = _cut(lit, ink.shade)
    rgb = shadow*(1-k)+base*k
    k = _cut(lit, ink.lit)
    rgb = rgb*(1-k)+light*k

    # Lines come from the drawn forms: overlaps, folds, and lit edges.
    inner = hit & (_grow(~hit, 2.) < .5)
    gap = np.zeros((h, w))
    curve = np.zeros((h, w))
    for dx, dy in ((1, 0), (0, 1)):
        f, b = np.roll(depth, (-dy, -dx), (0, 1)), np.roll(depth, (dy, dx), (0, 1))
        gap = np.maximum(gap, np.maximum(np.abs(f-depth), np.abs(b-depth)))
        n = normal[..., 0 if dx else 1]
        curve += (np.roll(n, (-dy, -dx), (0, 1))-np.roll(n, (dy, dx), (0, 1)))*scale/2
    step = inner & (gap*scale > ink.gap)
    smooth = inner & ~(_grow(step, 2.) > .3)
    press = .5+.5*_wander(u*2.1, v*2.1, 2.)
    brush = smooth & (curve > ink.stroke) & (normal@key > .30) & (press > .42)
    k = _grow(brush, max(0., (ink.stroke_width*scale-1)/2))[..., None]*hit[..., None]
    rgb = rgb*(1-k)+np.asarray(tones.stroke, float)*k
    if decal is not None:
        rgb[at] = decal(p[:, 0], p[:, 1], p[:, 2], rgb[at])

    edge = np.asarray(ink.edge, float)
    line = edge if ink.inner is None else np.asarray(ink.inner, float)
    fold = smooth & (-curve > ink.fold*(1.5-press))
    for mask, width in ((fold, ink.crease*.7), (step, ink.crease)):
        # Press harder in the shade.
        soft = _grow(mask, max(0., (width*scale-1)/2))
        bold = _grow(mask, width*scale/2+.5)
        k = np.where(lit < .25, bold, soft)[..., None]
        rgb = rgb*(1-k)+line*k
    # The heavy side of the outline is the shape, moved away from the light.
    slip = (ink.heavy-ink.thin)*scale/2
    away_x, away_y = (round(-c*slip/max(math.hypot(key[0], key[1]), 1e-6)) for c in key[:2])
    outside = np.maximum(_grow(hit, ink.thin*scale/2), _shift(_grow(hit, ink.thin*scale/2), away_x, away_y))
    bare = ~hit
    inside = np.maximum(_grow(bare, ink.thin*scale/2), _shift(_grow(bare, ink.thin*scale/2), -away_x, -away_y))
    if root:
        open_ = np.clip((np.hypot(u, v)-root)*scale/2, 0, 1)
        inside, outside = inside*open_, np.maximum(outside*open_, hit)
    core = (np.clip(1-inside, 0., 1.)*hit)[..., None]
    rgb = rgb*core+edge*(1-core)
    cover = outside
    if behind is not None:
        buried = np.zeros((h, w), bool)
        buried[at] = behind(*p.T) < 0
        # Take the ink next to the buried surface with it.
        near = _grow(buried, ink.heavy*scale/2+1) > .5
        cover = cover*(1-(buried | (near & ~hit)))
    out = np.dstack((np.clip(rgb, 0, 255), cover*255))
    if ink.wobble:
        # Weigh the paint by its coverage, then move the drawing by hand.
        a = out[..., 3:]/255
        moved = _sample(np.dstack((out[..., :3]*a, out[..., 3:])),
                        np.arange(w)[None]+ink.wobble*scale*_wander(u*2.6, v*2.6, 1.),
                        np.arange(h)[:, None]+ink.wobble*scale*_wander(u*2.6, v*2.6, 4.))
        out = np.dstack((moved[..., :3]/np.maximum(moved[..., 3:]/255, 1e-3), moved[..., 3]))
    return Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8), 'RGBA')
