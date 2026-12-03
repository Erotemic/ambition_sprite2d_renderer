"""Partition painted props into connected, material-matched debris art.

The output is a set of images in the source canvas. It does not select a
runtime budget, set physics parameters, or animate a break.
"""
from __future__ import annotations

from collections import deque
from functools import lru_cache
from heapq import heappop, heappush
import math
from random import Random

import numpy as np
from PIL import Image, ImageColor

from .sheet_build import build_sheet


_NEIGHBORS = tuple((dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                   if (dy, dx) != (0, 0))


def partition_fragments(image, edge, *, seed, count):
    """Return connected shards, largest first, in the original canvas.

    Seed a warped distance field at separated points on the visible prop.
    Grow regions on its opaque pixels, not through holes in the silhouette.
    Assign the antialias fringe to the nearest region. Preserve the exact
    source alpha and paint exposed ceramic edges only along new cuts.
    """
    pixels = np.asarray(image.convert('RGBA'))
    alpha = pixels[..., 3]
    occupied = alpha >= 128
    h, w = alpha.shape
    ys, xs = np.nonzero(occupied)
    if not 1 <= count <= len(xs):
        raise ValueError('Invalid fragment count for this sprite')
    yy, xx = np.indices(alpha.shape, dtype=float)
    x = (xx - xs.min()) / max(1, xs.max() - xs.min())
    y = (yy - ys.min()) / max(1, ys.max() - ys.min())
    rng = Random(seed)
    knots = np.linspace(0, 1, 10)
    xw = x + np.interp(y, knots, [rng.uniform(-.055, .055) for _ in knots])
    yw = y + np.interp(x, knots, [rng.uniform(-.045, .045) for _ in knots])
    sites = np.column_stack((xw[occupied], yw[occupied]))
    first = int(np.argmin(np.sum((sites - (.45, .47)) ** 2, axis=1)))
    selected = [first]
    dist = np.sum((sites - sites[first]) ** 2, axis=1)
    for _ in range(1, count):
        index = int(np.argmax(dist))
        selected.append(index)
        dist = np.minimum(dist, np.sum((sites - sites[index]) ** 2, axis=1))

    # Multi-source shortest paths ensure that every opaque shard is connected
    # even at a narrow neck or around a handle. The warped metric makes the
    # cut edges irregular without generating disconnected Voronoi islands.
    labels = np.full((h, w), -1, dtype=np.int32)
    distance = np.full((h, w), np.inf)
    queue = []
    for owner, index in enumerate(selected):
        iy, ix = int(ys[index]), int(xs[index])
        distance[iy, ix] = 0.
        heappush(queue, (0., owner, iy, ix))
    while queue:
        d, owner, iy, ix = heappop(queue)
        if labels[iy, ix] >= 0:
            continue
        labels[iy, ix] = owner
        for dy, dx in _NEIGHBORS:
            ny, nx = iy+dy, ix+dx
            if not (0 <= ny < h and 0 <= nx < w and occupied[ny, nx]
                    and labels[ny, nx] < 0):
                continue
            cost = math.hypot(xw[ny, nx] - xw[iy, ix], yw[ny, nx] - yw[iy, ix])
            nd = d + cost
            if nd < distance[ny, nx]:
                distance[ny, nx] = nd
                heappush(queue, (nd, owner, ny, nx))
    if np.any(occupied & (labels < 0)):
        raise ValueError('Opaque source has disconnected components without a seed')

    # Assign the thin antialias fringe without changing the alpha values.
    # Include fully transparent pixels in this distance propagation so even
    # isolated subpixel resampling fringes receive an owner.
    fringe = deque(zip(ys.tolist(), xs.tolist()))
    while fringe:
        iy, ix = fringe.popleft()
        for dy, dx in _NEIGHBORS:
            ny, nx = iy+dy, ix+dx
            if 0 <= ny < h and 0 <= nx < w and labels[ny, nx] < 0:
                labels[ny, nx] = labels[iy, ix]
                fringe.append((ny, nx))

    seam = np.zeros(alpha.shape, dtype=bool)
    for axis in (0, 1):
        left = [slice(None)] * 2
        right = [slice(None)] * 2
        left[axis], right[axis] = slice(None, -1), slice(1, None)
        left, right = tuple(left), tuple(right)
        cross = (labels[left] != labels[right]) & occupied[left] & occupied[right]
        seam[left] |= cross
        seam[right] |= cross
    edge = np.array(ImageColor.getrgb(edge) if isinstance(edge, str) else edge[:3])
    pieces = []
    for index in range(count):
        own = labels == index
        rgba = pixels.copy()
        rgba[..., 3] = np.where(own, alpha, 0)
        cut = seam & own
        rgba[cut, :3] = np.rint(.38 * rgba[cut, :3] + .62 * edge).astype(np.uint8)
        rgba[~own, :3] = 0
        pieces.append((int(alpha[own].sum()), Image.fromarray(rgba)))
    return tuple(piece for _, piece in sorted(pieces, key=lambda pair: -pair[0]))


def partitioned_recipe(name, size, intact, edge, *, seed, count):
    """Publish the intact frame and a fracture row with preserved origins.

    Use the existing trimmed sheet format. Other consumers can use
    partition_fragments directly without the sheet publication convention.
    """
    @lru_cache(maxsize=1)
    def source():
        return intact()

    @lru_cache(maxsize=1)
    def pieces():
        return partition_fragments(source(), edge, seed=seed, count=count)

    def render_frame(row, index, _):
        return source() if row == 'idle' else pieces()[index]

    def render(out_dir, **_):
        outputs = build_sheet(
            target=name, rows=[('idle', 1, 400), ('fracture', count, 100)],
            render_fn=render_frame, out_dir=out_dir, frame_size=size,
            auto_crop=False, trim=True,
        )
        return [outputs[key] for key in (
            'canonical', 'canonical_transparent', 'spritesheet', 'yaml', 'ron', 'preview',
        )]

    return {'render': render}
