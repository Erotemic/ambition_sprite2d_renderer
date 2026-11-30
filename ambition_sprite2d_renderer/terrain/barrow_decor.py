"""Small noninteractive furnishings for the Barrow vaults.

They use the shared decor canvas and have no baked contact shadows.
The oil lamp's glow is published by the decor registry.
"""
from __future__ import annotations

import numpy as np

from .skins import Tile, _box, _dot, _line, _mix, _poly


def _barrow_form(tile: Tile, points):
    """A small decor silhouette with no baked floor shadow."""
    # Coordinates measured relative to the middle and above the ground.
    M, G = tile.w / 2, tile.h
    return tile.mask(lambda p, dx, dy: _poly(p, dx, dy, [(M+x, G-y) for x,y in points]))


def urn(tile: Tile, c: dict) -> None:
    """A ribbed earthenware funerary urn, with a sealed lid."""
    M, G = tile.w / 2, tile.h
    clay = _mix(c["wood"], c["stone_light"], 0.22)
    body = _barrow_form(tile, [(-3.2,0),(-4.9,2.5),(-5.8,6.7),(-5.1,10.2),
                                    (-3.1,12.0),(-2.6,14.0),(2.6,14.0),(3.1,12.0),
                                    (5.1,10.2),(5.8,6.7),(4.9,2.5),(3.2,0)])
    tile.put(body, clay)
    tile.put(body * np.clip((M-tile.x+1.0)/5.0,0,1), c["stone_light"], 0.35)
    tile.put(body * np.clip((tile.x-M)/5.0,0,1), c["dark"], 0.42)
    for yy in (3.2, 10.3, 12.2):
        tile.put(body*tile.mask(lambda p,dx,dy: _line(p,dx,dy,[(M-6,G-yy-0.25),(M,G-yy),(M+6,G-yy-0.25)],0.38)), c["dark"],0.55)
    rim = tile.mask(lambda p,dx,dy: (_box(p,dx,dy,M-3.25,G-14.8,M+3.25,G-13.65),
                                      _dot(p,dx,dy,M,G-14.8,3.15,ry=0.75)))
    tile.put(rim, _mix(clay,c["stone_light"],0.35))
    tile.put(tile.mask(lambda p,dx,dy: _dot(p,dx,dy,M,G-15.5,0.9,ry=0.7)), clay)
    tile.put(body*tile.mask(lambda p,dx,dy: [_line(p,dx,dy,[(M+x,G-8.7),(M+x+0.6,G-7.1),(M+x,G-5.5),(M+x-0.6,G-7.1),(M+x,G-8.7)],0.22) for x in (-3.2,-1.1,1.1,3.2)]), c["stone_light"],0.43)


def cask(tile: Tile, c: dict) -> None:
    """Old staved cask, retained as evidence of the newer salvage trade."""
    M, G = tile.w / 2, tile.h
    body = _barrow_form(tile, [(-4.0,0),(-5.0,3.2),(-5.3,7.0),(-4.3,12.0),(4.3,12.0),(5.3,7.0),(5.0,3.2),(4.0,0)])
    tile.put(body,c["wood"])
    tile.put(body*np.clip((M-tile.x)/5,0,1),c["wood_light"],0.46)
    tile.put(body*np.clip((tile.x-M)/5,0,1),c["dark"],0.5)
    staves = [[(M+x*0.79,G-12),(M+x,G-6.2),(M+x*0.82,G)] for x in (-4,-2.5,-0.8,1.1,2.9,4.3)]
    tile.put(body*tile.mask(lambda p,dx,dy: [_line(p,dx,dy,s,0.3) for s in staves]),c["dark"],0.62)
    for y in (2.6,9.2):
        hoop = tile.mask(lambda p,dx,dy: _box(p,dx,dy,M-5.2,G-y-0.6,M+5.2,G-y+0.6))*body
        tile.put(hoop,c["metal"])
        tile.put(hoop*((tile.y>=G-y-0.6)&(tile.y<G-y-0.2)),c["stone_light"],0.45)
        tile.put(hoop*tile.mask(lambda p,dx,dy: [_dot(p,dx,dy,M+x,G-y,0.24) for x in (-3,0,3)]),c["dark"],0.6)
    tile.put(tile.mask(lambda p,dx,dy: _dot(p,dx,dy,M,G-12,4.3,ry=0.9)),c["wood_light"])
    tile.put(tile.mask(lambda p,dx,dy: _dot(p,dx,dy,M,G-12,3.6,ry=0.55)),c["wood"],0.85)


def fragment(tile: Tile, c: dict) -> None:
    """Broken carved limestone, with the relief continuing over its face."""
    M, G = tile.w / 2, tile.h
    body = _barrow_form(tile, [(-7,0),(-6.1,3.9),(-3.7,5.5),(-3.0,10.0),
                                        (0.7,9.2),(2.5,10.6),(6.6,5.0),(7,0)])
    tile.put(body,c["stone"])
    tile.put(body * np.clip((M-tile.x+1)/6,0,1),c["stone_light"],0.44)
    face = _barrow_form(tile, [(-3.7,5.5),(-3.0,10.0),(0.7,9.2),
                                              (2.5,10.6),(4.0,8.4),(0.0,7.5)])
    tile.put(face,c["stone_light"],0.53)
    grooves = [[(M-4.8,G-3.2),(M-1.6,G-5.3),(M+0.3,G-4.4),(M+2.1,G-6.8)],
               [(M-4.5,G-2.0),(M-1.0,G-3.5),(M+0.6,G-2.7),(M+3.4,G-5.2)]]
    tile.put(body*tile.mask(lambda p,dx,dy: [_line(p,dx,dy,s,0.55) for s in grooves]),c["dark"],0.65)
    tile.put(body*tile.mask(lambda p,dx,dy: [_line(p,dx,dy,[(x,y+0.42) for x,y in s],0.26) for s in grooves]),c["stone_light"],0.65)
    tile.put(body*tile.mask(lambda p,dx,dy: _poly(p,dx,dy,[(M+3,G-4),(M+5.8,G-3.4),(M+7,G),(M+2,G)])),c["plant"],0.42)


def lamp(tile: Tile, c: dict) -> None:
    """A low bronze oil bowl on a carved stone pedestal; glow is separate."""
    M, G = tile.w / 2, tile.h
    stem = _barrow_form(tile, [(-4.5,0),(-4.5,1.6),(-3.1,1.6),(-2.8,3.4),
                                       (-1.2,4.6),(-1.35,10.4),(-3,11.6),(-3,12.5),
                                       (3,12.5),(3,11.6),(1.35,10.4),(1.2,4.6),
                                       (2.8,3.4),(3.1,1.6),(4.5,1.6),(4.5,0)])
    tile.put(stem,c["stone"])
    tile.put(stem*np.clip((M-tile.x+0.5)/3.0,0,1),c["stone_light"],0.49)
    tile.put(stem*np.clip((tile.x-M)/4.0,0,1),c["dark"],0.42)
    for y in (1.6,3.4,11.6):
        tile.put(stem*tile.mask(lambda p,dx,dy: _box(p,dx,dy,M-4.5,G-y-0.18,M+4.5,G-y+0.18)),c["dark"],0.65)
    bronze = _mix(c["metal"],c["bloom"],0.42)
    bowl = _barrow_form(tile, [(-4.9,14.8),(-4.1,13.2),(-2.4,12.3),(2.4,12.3),(4.1,13.2),(4.9,14.8)])
    tile.put(bowl,bronze)
    tile.put(bowl*np.clip((tile.x-M)/5,0,1),c["dark"],0.48)
    tile.put(tile.mask(lambda p,dx,dy: _dot(p,dx,dy,M,G-14.8,4.9,ry=0.9)),_mix(bronze,c["stone_light"],0.35))
    tile.put(tile.mask(lambda p,dx,dy: _dot(p,dx,dy,M,G-14.85,4.1,ry=0.54)),c["dark"])
    tile.put(tile.mask(lambda p,dx,dy: _line(p,dx,dy,[(M-0.6,G-14.5),(M-0.2,G-15.4)],0.65)),c["metal"])
    flame = _barrow_form(tile, [(-1.4,15),(-1.7,16.3),(-0.5,18.1),(0.15,20.1),(1.2,17.9),(1.7,16.4),(1.1,15)])
    tile.put(flame,c["bloom"])
    tile.put(_barrow_form(tile, [(-0.7,15),(-0.9,16.2),(-0.15,18),(0.8,16.1),(0.7,15)]),c["glow"])


def salvage_crate(tile: Tile, c: dict) -> None:
    """A dented crate of salvaged parts, visibly open and not a chest."""
    M, G = tile.w / 2, tile.h
    # Crumpled metal pieces behind the open lip.
    for pts,col in [([(-4.9,9),(-4.4,14),(-1.8,14.5),(-0.5,10.2)],c["metal"]),
                    ([(1,9),(0.1,12),(3.5,14),(5.3,10)],_mix(c["metal"],c["stone_light"],0.24)),
                    ([(-1.8,9),(-1.5,12),(0.4,13.1),(2.0,12),(1.7,9)],c["dark"])]:
        tile.put(_barrow_form(tile, pts),col)
    body = _barrow_form(tile, [(-6.5,0),(-6.0,9.9),(6.0,9.9),(6.5,0)])
    tile.put(body,c["wood"])
    for y in (3.1,6.2,9.5):
        tile.put(body*tile.mask(lambda p,dx,dy: _box(p,dx,dy,M-6.5,G-y-0.2,M+6.5,G-y+0.15)),c["dark"],0.75)
        tile.put(body*tile.mask(lambda p,dx,dy: _box(p,dx,dy,M-6.5,G-y+0.15,M+6.5,G-y+0.5)),c["wood_light"],0.42)
    for x in (-4.8,4.8):
        tile.put(body*tile.mask(lambda p,dx,dy: _box(p,dx,dy,M+x-0.7,G-10,M+x+0.7,G)),c["wood_light"],0.62)
        tile.put(body*tile.mask(lambda p,dx,dy: [_dot(p,dx,dy,M+x,G-y,0.29) for y in (1.1,4.6,8.3)]),c["metal"])
    tile.put(body*tile.mask(lambda p,dx,dy: _line(p,dx,dy,[(M-4.1,G-8.5),(M+4.1,G-1.2)],0.9)),c["wood_light"],0.4)


def votives(tile: Tile, c: dict) -> None:
    """Small broken pottery and a stone offering basin, not a pickup."""
    M, G = tile.w / 2, tile.h
    basin = _barrow_form(tile, [(-6.5,5.5),(-5,3.0),(-3.2,1.6),(-3.2,0),(3.2,0),(3.2,1.6),(5,3),(6.5,5.5)])
    tile.put(basin,c["stone"])
    tile.put(basin*np.clip((M-tile.x)/5,0,1),c["stone_light"],0.48)
    tile.put(tile.mask(lambda p,dx,dy: _dot(p,dx,dy,M,G-5.5,6.5,ry=1.5)),_mix(c["stone"],c["stone_light"],0.42))
    tile.put(tile.mask(lambda p,dx,dy: _dot(p,dx,dy,M,G-5.6,5.25,ry=0.93)),c["dark"],0.9)
    for pts in [[(-5,5.7),(-5.2,8.5),(-3.5,8.2),(-2.5,5.5)],[(0.1,5.8),(0.7,7.8),(3.5,8.7),(3.1,5.6)]]:
        mask=_barrow_form(tile, pts)
        tile.put(mask,_mix(c["wood"],c["stone_light"],0.27))
        tile.put(mask*tile.mask(lambda p,dx,dy: _line(p,dx,dy,[(M-7,G-7.2),(M+7,G-7.2)],0.35)),c["dark"],0.6)
