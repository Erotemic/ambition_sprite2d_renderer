"""Convert flat, opaque authoring samples into editable SVG color regions.

This is an offline bridge for depth-resolved procedural art (for example, a
sculpted head). It traces the boundary of each binary color region, not a
rectangle per pixel. No generated bitmap or renderer is required by the rig.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .svgout import SvgFragment, simplify


def contours(mask):
    """Directed pixel-edge loops. Interior lies on the right of each edge.

    Resolve corner-touching cells by taking the rightmost exit. Oppositely
    oriented hole boundaries and disconnected islands remain separate loops.
    """
    m = np.pad(np.asarray(mask, dtype=bool), 1)
    c = m[1:-1, 1:-1]
    edges = defaultdict(set)
    for boundary, (dx, dy), (ex, ey) in (
        (c & ~m[:-2, 1:-1], (0, 0), (1, 0)),
        (c & ~m[1:-1, 2:], (1, 0), (1, 1)),
        (c & ~m[2:, 1:-1], (1, 1), (0, 1)),
        (c & ~m[1:-1, :-2], (0, 1), (0, 0)),
    ):
        for y, x in np.argwhere(boundary):
            edges[(int(x)+dx, int(y)+dy)].add((int(x)+ex, int(y)+ey))
    while edges:
        start = min(edges)
        cur = start
        nxt = min(edges[cur])
        loop = [cur]
        while True:
            edges[cur].remove(nxt)
            if not edges[cur]:
                del edges[cur]
            if nxt == start:
                break
            loop.append(nxt)
            dx, dy = nxt[0]-cur[0], nxt[1]-cur[1]
            cur = nxt
            choices = edges[cur]
            order = ((-dy, dx), (dx, dy), (dy, -dx), (-dx, -dy))
            nxt = next((cur[0]+a, cur[1]+b) for a,b in order
                       if (cur[0]+a, cur[1]+b) in choices)
        yield loop


def path_data(mask, tolerance=.45):
    paths = []
    for ring in contours(mask):
        q = simplify(ring, tol=tolerance)
        if len(q) >= 3:
            paths.append('M'+' '.join(f'{x},{y}' for x,y in q)+'Z')
    return ''.join(paths)


def fragment(image, transform='', *, tolerance=.45, seam=.30, backing=None):
    """Opaque color layers, including holes, as a single rig fragment.

    `image` must have binary alpha and a deliberately small flat palette.
    Trace at a high authoring resolution, then bind the resulting paths to
    the actual figure scale. A subpixel same-color stroke closes seams.
    """
    arr = np.asarray(image.convert('RGBA'))
    alpha = arr[:,:,3]
    if np.any((alpha != 0) & (alpha != 255)):
        raise ValueError('flat art requires binary alpha before antialiasing')
    opaque = alpha == 255
    colors = np.unique(arr[opaque,:3], axis=0)
    paths = []
    if backing is not None:
        # A single traced silhouette beneath opaque color islands avoids
        # pale background cracks when the independent SVG paths antialias.
        # Expression overlays deliberately do not request this backing.
        d = path_data(opaque, tolerance)
        if d:
            paths.append(f'<path d="{d}" fill="{backing}" fill-rule="evenodd"/>')
    for color in colors:
        d = path_data(opaque & np.all(arr[:,:,:3] == color, axis=2), tolerance)
        if not d:
            continue
        fill = '#%02x%02x%02x' % tuple(color)
        paths.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" '
                     f'stroke="{fill}" stroke-width="{seam:g}" stroke-linejoin="round"/>')
    return SvgFragment(''.join(paths), transform)
