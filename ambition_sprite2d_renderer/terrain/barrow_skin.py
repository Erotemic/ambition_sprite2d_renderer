"""Dressed, weathered limestone for the Barrow vaults.

Use the same periodic tile canvas, surface lines and output sizes as the
shared skins. Chips and tool marks are shading in the stone, not holes in
collision; leave the game's breakable-block tell unchanged.
"""
from __future__ import annotations

import numpy as np

from .skins import (CAP, CAP_SURFACE, FILL, ONEWAY, UNDER, UNDER_EDGE,
                    Skin, Tile, _box, _dot, _line, _mix, _poly)


def _stone(tile: Tile, skin: Skin, rect, colour, *, bevel=1.2, strength=1.0):
    """A dressed block with irregular chamfered corners and tool marks."""
    x0, y0, x1, y1 = rect
    rng = tile.rng
    cuts = [min((y1-y0)*0.20, rng.uniform(0.5, 1.5)) for _ in range(4)]
    a, b, c, d = cuts
    outer = [(x0+a,y0),(x1-b,y0),(x1,y0+b),(x1,y1-c),
             (x1-c,y1),(x0+d,y1),(x0,y1-d),(x0,y0+a)]
    body = tile.mask(lambda p, dx, dy: _poly(p, dx, dy, outer))
    tile.put(body, colour)
    # Surface bevels belong to the block; do not extend beyond its silhouette.
    top = tile.mask(lambda p, dx, dy: _line(p, dx, dy, outer[-1:] + outer[:2], bevel*2))
    tile.put(top * body, skin.light, 0.48 * strength)
    side = tile.mask(lambda p, dx, dy: _line(p, dx, dy, outer[1:6], bevel*2))
    tile.put(side * body, skin.dark, 0.45 * strength)
    tile.put(body * np.clip((tile.y - y0)/(y1-y0), 0, 1), skin.dark, 0.10 * strength)
    # Short interrupted chisel marks, some pitting, no long repeating cracks.
    strokes = []
    for _ in range(max(3, int((x1-x0)*(y1-y0)/80))):
        x = rng.uniform(x0+1.5, x1-1.5)
        y = rng.uniform(y0+1.1, y1-1.1)
        strokes.append([(x, y), (x+rng.uniform(1.2,3.5), y+rng.uniform(-0.3,0.3))])
    tile.put(tile.mask(lambda p, dx, dy: [_line(p, dx, dy, pts, 0.25) for pts in strokes])*body,
             skin.dark, 0.23 * strength)
    pits = [(rng.uniform(x0,x1), rng.uniform(y0,y1), rng.uniform(0.18,0.55)) for _ in range(7)]
    tile.put(tile.mask(lambda p, dx, dy: [_dot(p, dx, dy, x,y,r,ry=r*0.6) for x,y,r in pits])*body,
             skin.dark, 0.33 * strength)
    return body


def fill(skin: Skin):
    tile = Tile(FILL, True, True, skin.key, 'fill')
    tile.put(np.ones_like(tile.alpha), _mix(skin.base, skin.dark, 0.64))
    # Each course closes exactly at x+64. Offsets make all seams periodic.
    courses = ((-9, (25, 20, 19)), (7, (22, 27, 15)),
               (-4, (17, 26, 21)), (11, (23, 18, 23)))
    for row, (x, widths) in enumerate(courses):
        y = row * 16
        for w in widths:
            tone = tile.rng.uniform(-0.12, 0.10)
            colour = _mix(skin.base, skin.light if tone > 0 else skin.dark, abs(tone))
            _stone(tile, skin, (x+0.45,y+0.45,x+w-0.45,y+15.55), colour)
            x += w
    # Damp discoloration in the stone and mortar, rather than bright moss.
    damp = tile.noise(4, 5, 3)
    tile.put(np.clip((damp-0.62)*3, 0, 1), (70, 78, 63), 0.17)
    tile.tone((tile.noise(9, 9, 3)-0.5)*0.14)
    return tile.publish()


def _coping(tile: Tile, skin: Skin, top: float, depth: float):
    """Continuous wear-polished surface over four joined coping stones."""
    y = tile.y
    base = _mix(skin.cap_colour, skin.base, 0.12)
    body = ((y >= top) & (y < top+depth)).astype(np.float32)
    tile.put(body, _mix(base, skin.dark, 0.48))
    x = -6.0
    for w in (19, 16, 15, 14):
        colour = _mix(base, skin.dark, tile.rng.uniform(0.0,0.12))
        _stone(tile, skin, (x+0.32, top, x+w-0.32, top+depth), colour,
               bevel=0.7, strength=0.8)
        x += w
    # Do not make gaps in the authored walk line. Keep a continuous top bevel
    # with slight wear rather than bright, detached fragments over the edge.
    lip = ((y >= top) & (y < top+0.85)).astype(np.float32)
    tile.put(lip, _mix(skin.cap_colour, (228, 213, 185), 0.42))
    groove = ((y >= top+depth-1.1) & (y < top+depth-0.4)).astype(np.float32)
    tile.put(groove, skin.dark, 0.58)
    tile.tone((tile.noise(13, 3, 3)-0.5)*0.10 * (tile.alpha>0))


def cap(skin: Skin):
    tile = Tile(CAP, True, False, skin.key, 'cap')
    s = CAP_SURFACE
    # A shallow bed of mortar joins the coping to the solid wall beneath it.
    tile.put(((tile.y >= s+5.4) & (tile.y < s+7.3)).astype(np.float32), skin.dark, 0.72)
    _coping(tile, skin, s-0.25, 6.0)
    return tile.publish()


def under(skin: Skin):
    tile = Tile(UNDER, True, False, skin.key, 'under')
    y, e = tile.y, UNDER_EDGE
    # Recessed stone soffit; no luminous line or fake glow below the wall.
    tile.put(np.clip(y/e,0,1)*(y<e), skin.dark, 0.42)
    body = ((y>=e-0.45)&(y<e+2.0)).astype(np.float32)
    tile.put(body, _mix(skin.base, skin.dark, 0.56))
    tile.put(body*(y<e+0.35), _mix(skin.base, skin.dark, 0.32))
    tile.put(body*(y>=e+1.45), skin.dark, 0.75)
    joints = tile.mask(lambda p, dx, dy: [_box(p,dx,dy,x-0.24,e-0.45,x+0.24,e+2) for x in (10,30,49)])
    tile.put(joints*body, skin.dark, 0.75)
    return tile.publish()


def oneway(skin: Skin):
    tile = Tile(ONEWAY, True, False, skin.key, 'oneway')
    # Thin, projecting stone shelves read as jump-through ledges rather than
    # full masonry. The first row remains the actual walk surface.
    _coping(tile, skin, 0.0, 5.5)
    for x in (12.0, 44.0):
        for pts, col in (
            ([(x-4,5.3),(x+4,5.3),(x+2.5,7.0),(x-2.5,7.0)], _mix(skin.base,skin.dark,0.25)),
            ([(x-2.5,7),(x+2.5,7),(x+1.4,10.2),(x-1.4,10.2)], _mix(skin.base,skin.dark,0.45)),
            ([(x-2.5,7),(x-1.2,7),(x-0.8,9.7),(x-1.4,10.2)], _mix(skin.base,skin.light,0.18)),
        ):
            tile.put(tile.mask(lambda p, dx, dy: _poly(p,dx,dy,pts)), col)
    return tile.publish()
