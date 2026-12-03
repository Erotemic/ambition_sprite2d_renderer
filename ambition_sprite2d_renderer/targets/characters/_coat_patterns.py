"""Deterministic multiscale cellular pelage in anatomical coordinates.

The warped Voronoi boundaries are a stylized model of the branching,
lobate pale channels of Masai giraffe coats, not a biological growth model.
Pattern evaluation and clipping are independent of the species or rig.
"""
from __future__ import annotations

import math
import numpy as np
from PIL import Image, ImageColor


def _hash(i, j, seed):
    # Integer arithmetic, not process-dependent Python hashes or RNG state.
    with np.errstate(over='ignore'):
        z = (i.astype(np.uint32) * np.uint32(0x85ebca6b)
             ^ j.astype(np.uint32) * np.uint32(0xc2b2ae35)
             ^ np.uint32(seed))
        z ^= z >> np.uint32(16)
        z *= np.uint32(0x7feb352d)
        z ^= z >> np.uint32(15)
        z *= np.uint32(0x846ca68b)
        z ^= z >> np.uint32(16)
    return z.astype(np.float32) / np.float32(4294967296.)


def cellular_patches(x, y, *, spacing=22., channel=.105, roughness=.16, seed=31):
    """Return patch coverage and stable per-cell tone for coordinate arrays.

    Jittered sites tile the surface. Three octaves of domain warping produce
    lobes, narrow forks and finer serrations without independent random spots.
    The distance to the nearest competing cell gives a connected pale network.
    Coordinates are in logical art units; inputs may be broadcast arrays.
    """
    u, v = np.broadcast_arrays(np.asarray(x, dtype=np.float32) / spacing,
                                np.asarray(y, dtype=np.float32) / spacing)
    uu, vv = u.copy(), v.copy()
    for octave, amplitude in enumerate((1., .40, .12)):
        f = (2.0 ** octave) * math.tau * .72
        a = roughness * amplitude
        uu += a * (np.sin(f * (v + .36*u) + .71*octave + seed*.11)
                   + .54*np.sin(f * (u - .64*v) + seed*.23))
        vv += a * (np.sin(f * (u - .42*v) + 1.9 + seed*.19)
                   + .51*np.sin(f * (v + .71*u) + seed*.07))
    i, j = np.floor(uu).astype(np.int32), np.floor(vv).astype(np.int32)
    first = np.full_like(uu, np.inf); second = first.copy()
    sx = np.zeros_like(uu); sy = sx.copy(); tx = sx.copy(); ty = sx.copy()
    tone = np.zeros_like(uu)
    for dj in range(-2, 3):
        for di in range(-2, 3):
            ix, iy = i+di, j+dj
            px = ix + .5 + .79 * (_hash(ix, iy, seed+1)-.5)
            py = iy + .5 + .79 * (_hash(ix, iy, seed+2)-.5)
            d = (uu-px)**2 + (vv-py)**2
            better = d < first
            runner = (~better) & (d < second)
            second = np.where(better, first, np.where(runner, d, second))
            tx = np.where(better, sx, np.where(runner, px, tx))
            ty = np.where(better, sy, np.where(runner, py, ty))
            first = np.where(better, d, first)
            sx = np.where(better, px, sx); sy = np.where(better, py, sy)
            tone = np.where(better, _hash(ix, iy, seed+5), tone)
    edge = (second-first) / np.maximum(2*np.hypot(sx-tx, sy-ty), 1e-5)
    width = channel * (1 + .28*np.sin(6.4*u + 4.1*v + seed))
    coverage = np.clip((edge-width) * spacing * 3.0 + .5, 0, 1)
    return coverage, tone


def paint_surface(c, field, dark, light=None, *, fade=1., coords=None):
    """Paint only existing pixels of the current local anatomical raster.

    Call after the coat base, before the silhouette stroke or details. The
    field operates in local logical coordinates (or an explicit rest-space
    map). Preserve alpha exactly and retain some of the underlying shading.
    No marking is a separate moving part or can extend beyond the skin.
    """
    if c.cached:
        return
    im = c.local.image
    bbox = im.getbbox()
    if bbox is None:
        return
    x0, y0, x1, y1 = bbox
    ox, oy = c._pt((0., 0.))
    x = np.arange(x0, x1, dtype=np.float32)[None,:]/c.s - ox
    y = np.arange(y0, y1, dtype=np.float32)[:,None]/c.s - oy
    u, v = (x, y) if coords is None else coords(x, y)
    cover, tone = field(u, v)
    amount = cover * (fade(x,y) if callable(fade) else fade)
    src = np.asarray(im.crop(bbox)).copy()
    a = src[...,3]
    rgb = src[...,:3].astype(np.float32)
    lo = np.array(ImageColor.getrgb(dark), dtype=np.float32)
    hi = np.array(ImageColor.getrgb(light or dark), dtype=np.float32)
    pigment = lo + (hi-lo)*np.asarray(tone)[...,None]
    # Carry through soft value differences already present in the coat.
    value = rgb.mean(axis=2)
    pigment = pigment * (.82 + .18*np.clip(value/190., 0., 1.2))[...,None]
    blend = np.clip(amount, 0, 1)[...,None]
    src[...,:3] = np.round(np.clip(rgb*(1-blend)+pigment*blend,0,255)).astype(np.uint8)
    src[...,3] = a
    im.paste(Image.fromarray(src), (x0,y0))
