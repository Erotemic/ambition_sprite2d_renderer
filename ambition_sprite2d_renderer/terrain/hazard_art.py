"""Themed, room-anchored danger surfaces and the unthemed hazard tile.

Every edge has its tips at y=0 and its continuous footing at y=12. The
terrain renderer rotates/crops that edge; no painter assumes gravity or a
particular edge of a block. All pitches divide the 64-unit repeat period.
The families vary the actual pointed geometry and material, not damage rules.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageFilter

from .skins import Tile, _box, _dot, _line, _poly

HAZARD = (64, 64)
HAZARD_EDGE = (64, 12)
RGB = tuple[int, int, int]


@dataclass(frozen=True)
class HazardStyle:
    shape: str
    pitch: int
    dark: RGB
    body: RGB
    light: RGB
    warning: RGB
    tip: RGB
    footing: RGB


STYLES = {
    "steel": HazardStyle("blade", 8, (34, 29, 38), (127, 139, 153), (229, 238, 244), (230, 48, 50), (255, 172, 137), (62, 65, 77)),
    "fantasy": HazardStyle("spear", 16, (45, 31, 32), (115, 122, 129), (234, 230, 213), (195, 40, 34), (255, 151, 108), (82, 59, 47)),
    "thorn": HazardStyle("thorn", 16, (44, 23, 25), (109, 68, 47), (220, 173, 112), (218, 61, 45), (255, 161, 94), (73, 43, 35)),
    "primeval": HazardStyle("shard", 16, (43, 30, 31), (52, 49, 66), (160, 156, 191), (238, 81, 39), (255, 172, 89), (91, 54, 38)),
    "pirate": HazardStyle("wire", 8, (47, 28, 27), (138, 120, 109), (226, 210, 189), (198, 66, 42), (255, 178, 114), (94, 57, 39)),
    "ninja": HazardStyle("stake", 8, (47, 34, 28), (147, 110, 59), (228, 196, 126), (201, 54, 38), (255, 166, 112), (101, 73, 48)),
    "western": HazardStyle("wire", 8, (48, 30, 26), (132, 103, 84), (226, 190, 148), (203, 61, 35), (255, 183, 114), (103, 61, 42)),
    "science": HazardStyle("glass", 16, (33, 42, 56), (139, 174, 191), (233, 248, 255), (255, 104, 61), (255, 224, 169), (61, 83, 101)),
    "math": HazardStyle("prism", 16, (39, 38, 64), (88, 126, 201), (211, 245, 255), (229, 58, 75), (255, 174, 177), (83, 82, 119)),
    "noodle": HazardStyle("fork", 16, (65, 36, 27), (183, 138, 77), (255, 231, 173), (199, 47, 29), (255, 212, 133), (130, 58, 34)),
    "art": HazardStyle("nib", 16, (51, 22, 55), (141, 118, 185), (251, 223, 180), (250, 65, 96), (255, 208, 143), (83, 41, 98)),
    "automaton": HazardStyle("tooth", 8, (36, 28, 56), (124, 113, 169), (221, 209, 255), (245, 70, 55), (255, 176, 108), (69, 59, 103)),
    "neural": HazardStyle("fang", 16, (65, 24, 46), (207, 147, 155), (255, 233, 215), (246, 54, 92), (255, 174, 177), (125, 49, 83)),
    "authority": HazardStyle("wire", 8, (42, 34, 45), (168, 163, 177), (255, 247, 227), (230, 60, 58), (255, 188, 149), (90, 78, 97)),
    "military": HazardStyle("wire", 8, (39, 34, 34), (123, 130, 124), (214, 223, 214), (214, 51, 40), (255, 164, 124), (66, 74, 67)),
    "business": HazardStyle("blade", 8, (44, 29, 41), (136, 136, 151), (232, 232, 239), (227, 48, 62), (255, 169, 167), (75, 68, 88)),
    "candy": HazardStyle("candy", 16, (79, 31, 71), (218, 93, 141), (255, 227, 236), (239, 57, 95), (255, 214, 197), (160, 59, 100)),
    "void": HazardStyle("shard", 16, (9, 9, 10), (28, 28, 30), (225, 225, 225), (192, 192, 192), (255, 255, 255), (35, 35, 37)),
    "history": HazardStyle("wire", 8, (56, 33, 25), (142, 106, 76), (222, 188, 132), (186, 57, 40), (255, 175, 114), (95, 61, 38)),
    "unfinished": HazardStyle("prism", 8, (37, 31, 40), (121, 124, 135), (213, 219, 230), (241, 76, 48), (255, 186, 110), (67, 65, 76)),
    "boss": HazardStyle("shard", 16, (46, 19, 28), (72, 37, 51), (211, 108, 100), (251, 54, 40), (255, 184, 98), (85, 34, 46)),
}


def family_for_theme(theme: str | None) -> str:
    """Resolve a room theme to a family; unfamiliar themes use neutral steel."""
    if theme is None:
        return "steel"
    for prefix, family in (
        ("frontier", "western"), ("history_", "history"), ("math_", "math"),
        ("art", "art"), ("automaton", "automaton"), ("neural_circuit", "science"),
        ("neural", "neural"), ("authority", "authority"), ("business", "business"),
        ("castle_godwin", "military"), ("military_", "military"), ("unfinished", "unfinished"),
        ("orbital", "science"), ("eureka", "science"), ("hobford_woods", "thorn"),
        ("hobford", "fantasy"), ("mine_", "fantasy"), ("barrow_", "fantasy"),
        ("pirate", "pirate"), ("ninja", "ninja"), ("noodly", "noodle"),
        ("primeval", "primeval"), ("evil_forest", "thorn"), ("forest", "thorn"),
        ("void_castle", "fantasy"), ("void", "void"), ("starter", "fantasy"), ("star", "candy"),
        ("boss", "boss"),
    ):
        if theme.startswith(prefix):
            return family
    if theme in {"lab", "alarm"}:
        return "science"
    if theme in {"hub", "hub_clean"}:
        return "authority"
    if theme == "hub_corrupt":
        return "automaton"
    return "steel"


def hazard_fill(theme: str | None = None) -> Image.Image:
    family = family_for_theme(theme)
    s = STYLES[family]
    tile = Tile(HAZARD, True, True, "hazard", family, "fill")
    # The field is quieter than the edge: the teeth provide the immediate cue.
    tile.put(np.ones_like(tile.alpha), s.dark, .78)
    heat = tile.noise(4, 4, 3)
    tile.put(np.clip((heat - .46) * 2.8, 0, 1), s.footing, .48)
    # Manufactured hazards have warning markings. Natural and historic ones
    # have weathered, broken or fibrous material instead of modern tape.
    if family in {"steel", "science", "western", "authority", "military", "automaton",
                  "business", "unfinished"}:
        stripe = np.mod((tile.x + tile.y) / 16.0, 1.0)
        tile.put((stripe < .22).astype(np.float32), s.warning, .24)
    elif family == "void":
        cracks = np.clip(1 - np.abs(heat - .49) / .022, 0, 1)
        tile.put(cracks, s.light, .24)
    elif family == "noodle":
        # Dark cooked marinara beneath the bright cutlery. Periodic swirls
        # and small bubbles distinguish it from the walkable pasta material.
        tile.put(np.ones_like(tile.alpha), (92, 30, 22), .84)
        tile.put(np.clip((heat-.29)*1.8, 0, 1), (151, 42, 22), .66)
        wave = np.sin(2*np.pi*(tile.y/16 + .28*np.sin(tile.x*np.pi/16)))
        tile.put(np.clip((wave-.76)*2.8, 0, 1), (217, 92, 39), .32)
        for _ in range(17):
            x, y = tile.rng.uniform(0,64), tile.rng.uniform(0,64)
            r = tile.rng.uniform(1.0, 2.4)
            bubble = tile.mask(lambda p,dx,dy: _dot(p,dx,dy,x,y,r,ry=r*.74))
            tile.put(bubble, (111,26,21), .70)
            glint = tile.mask(lambda p,dx,dy: _dot(p,dx,dy,x-r*.22,y-r*.30,r*.58,ry=r*.24))
            tile.put(glint, (229,111,50), .66)
    elif family in {"thorn", "neural"}:
        veins = np.sin((tile.y / 8 + .60 * np.sin(tile.x * np.pi / 16)) * 2 * np.pi)
        tile.put(np.clip(veins - .53, 0, 1), s.warning, .46)
    else:
        fractures = np.clip(1 - np.abs(heat - .5) / .035, 0, 1)
        tile.put(fractures, s.warning, .30)
    return tile.publish()


def _tooth(shape: str, index: int) -> list[tuple[float, float]]:
    """Normalized x in [-.5,.5]; y in actual edge units, outward at zero."""
    side = -1 if index % 2 else 1
    if shape == "spear":
        return [(-.16, 11), (-.16, 7.5), (-.37, 6.8), (-.25, 4.5),
                (0, .35), (.25, 4.5), (.37, 6.8), (.16, 7.5), (.16, 11)]
    if shape == "thorn":
        return [(-.45, 11), (-.32, 7.8), (-.23, 5.3), (-.02, 2.5),
                (.23, .25), (.15, 3.7), (.21, 6.1), (.43, 11)]
    if shape == "shard":
        if index % 2:
            return [(-.46, 11), (-.37, 7.3), (-.31, 3.7), (-.16, .35),
                    (.16, 3.4), (.37, 5.3), (.46, 11)]
        return [(-.47, 11), (-.38, 6.3), (-.12, 4.5), (.12, .3),
                (.29, 3.6), (.39, 7.7), (.47, 11)]
    if shape == "hook":
        return [(-.32, 11), (-.35, 7.5), (-.35, 4.0), (-.25, 1.9),
                (-.08, .25), (.16, .45), (.37, 2.5), (.16, 2.0),
                (.00, 3.0), (-.04, 5.2), (.10, 7.4), (.34, 11)]
    if shape == "stake":
        return [(-.31, 11), (-.31, 4.1), (.12*side, .3), (.31, 4.1), (.31, 11)]
    if shape == "barb":
        return [(-.44, 11), (-.20, 7.8), (-.43, 5.8), (-.12, 5.7),
                (-.04, 3.4), (.22, .3), (.30, 4.5), (.11, 7.1),
                (.40, 6.1), (.30, 9.2), (.36, 11)]
    if shape == "glass":
        if index % 2:
            return [(-.34, 11), (-.28, 8.0), (-.10, 4.6), (-.04, 1.8),
                    (.15, .35), (.29, 2.3), (.35, 6.5), (.31, 9.0), (.36, 11)]
        return [(-.36, 11), (-.32, 8.8), (-.22, 5.5), (-.06, 2.5),
                (.02, .35), (.16, 3.0), (.33, 5.7), (.39, 8.6), (.42, 11)]
    if shape == "prism":
        return [(-.44, 11), (-.44, 6.4), (0, .3), (.44, 6.4), (.44, 11)]
    if shape == "nib":
        return [(-.26, 11), (-.41, 7.4), (-.31, 5.0), (0, .35),
                (.31, 5.0), (.41, 7.4), (.26, 11)]
    if shape == "tooth":
        return [(-.45, 11), (-.45, 7.7), (-.26, 7.7), (-.26, 3.2),
                (.15, .4), (.36, 3.2), (.36, 7.7), (.45, 7.7), (.45, 11)]
    if shape == "fang":
        return [(-.46, 11), (-.38, 8.6), (-.28, 6.0), (-.10, 2.8),
                (.19, .3), (.14, 3.8), (.19, 6.9), (.43, 11)]
    if shape == "candy":
        return [(-.33, 11), (-.43, 7.0), (-.28, 4.2), (-.14, 2.2),
                (0, .35), (.14, 2.2), (.28, 4.2), (.43, 7.0), (.33, 11)]
    if shape == "wire":
        # The silhouette is supplied by the dedicated barbed-wire branch.
        return [(-.02, 11), (0, .35), (.02, 11)]
    return [(-.43, 11), (-.30, 7.5), (0, .35), (.30, 7.5), (.43, 11)]


# Material classes determine how the facet, attachment and warning accent are
# painted. The common collision edge is still exactly 64 x 12 world units.
_METAL = {"steel", "fantasy", "pirate", "western", "science", "automaton",
          "authority", "military", "business", "unfinished", "noodle", "art"}
_ROCK = {"primeval", "boss", "math"}
_ORGANIC = {"thorn", "neural"}


def _paint_polygons(tile: Tile, polygons, colour, alpha=1.):
    mask = tile.mask(lambda p, dx, dy: [_poly(p, dx, dy, pts) for pts in polygons])
    tile.put(mask, colour, alpha)
    return mask


def _stroke_paths(tile: Tile, paths, width, colour, alpha=1., clip=None):
    mask = tile.mask(lambda p, dx, dy: [_line(p, dx, dy, pts, width) for pts in paths])
    tile.put(mask if clip is None else mask * clip, colour, alpha)


def hazard_edge(theme: str | None = None) -> Image.Image:
    family = family_for_theme(theme)
    s = STYLES[family]
    tile = Tile(HAZARD_EDGE, True, False, "hazard", family, "edge", "faceted")
    centers = [(i, (i+.5)*s.pitch) for i in range(64 // s.pitch)]
    collars: list[list[tuple[float, float]]] = []
    detail_paths: list[list[tuple[float, float]]] = []
    if s.shape == "fork":
        # The temple's cutlery fence: alternating bronze fork heads and
        # triangular, scalloped pasta-cutting blades. All share the existing
        # edge height, footing and repeat pitch; no new collision types.
        teeth = []
        for i, x in centers:
            if i % 2 == 0:
                for off in (-4.3, 0.0, 4.3):
                    teeth.append([(x+off-1.45, 8.8), (x+off-1.05, 3.8),
                                  (x+off-.65, 1.2), (x+off, .12),
                                  (x+off+.65, 1.2), (x+off+1.05, 3.8),
                                  (x+off+1.45, 8.8)])
                collars.append([(x-5.75, 7.1), (x+5.75, 7.1),
                                (x+4.7, 8.6), (x+2.4, 9.7),
                                (x+2.4, 10.9), (x-2.4, 10.9),
                                (x-2.4, 9.7), (x-4.7, 8.6)])
            else:
                # A sharp, broad knife with a scalloped cutting edge.
                teeth.append([(x-4.6, 10.9), (x-4.6, 6.2),
                              (x-3.0, 3.6), (x+.15, .12),
                              (x+1.35, 1.3), (x+1.05, 2.6),
                              (x+2.45, 3.1), (x+1.95, 4.3),
                              (x+3.35, 4.9), (x+2.9, 6.1),
                              (x+4.5, 6.7), (x+4.6, 10.9)])
    elif s.shape == "wire":
        # Shared barbed-wire family: two cables and alternating upright barbs.
        teeth = []
        collars = [
            [(0, 8.3), (64, 8.9), (64, 9.6), (0, 9.0)],
            [(0, 9.45), (64, 8.85), (64, 9.55), (0, 10.15)],
        ]
        for i, x in centers:
            lean = -0.45 if i % 2 else 0.45
            teeth.append([
                (x-0.95, 9.65), (x-0.58, 6.2), (x-0.30, 3.1), (x-0.18+lean*.04, 0.8),
                (x-0.18+lean*.04, 0.0), (x+0.18+lean*.04, 0.0),
                (x+0.18+lean*.04, 0.8), (x+0.30, 3.1), (x+0.60, 6.25), (x+0.96, 9.7),
            ])
            teeth.append([
                (x-3.0, 8.15), (x-2.2, 5.8), (x-1.1, 4.1), (x-0.35, 6.65), (x-1.75, 8.5),
            ])
            teeth.append([
                (x+3.0, 8.05), (x+2.1, 5.65), (x+1.0, 4.0), (x+0.3, 6.55), (x+1.65, 8.4),
            ])
            # Twisted strands and lashing / clamp details.
            detail_paths.extend([
                [(x-8.0, 8.65), (x-4.0, 9.15), (x, 8.7), (x+4.0, 9.1), (x+8.0, 8.7)],
                [(x-8.0, 9.55), (x-4.0, 9.0), (x, 9.45), (x+4.0, 9.02), (x+8.0, 9.5)],
            ])
    else:
        teeth = [[(x+u*s.pitch, v) for u, v in _tooth(s.shape, i)] for i, x in centers]
    polygons = teeth + collars

    def draw_teeth(p, dx, dy):
        for pts in polygons:
            _poly(p, dx, dy, pts)

    silhouette = tile.mask(draw_teeth)
    # Localized luminous accents, not a rectangular tint spanning gaps.
    if family in {"science", "boss", "candy"}:
        glow = tile.mask(draw_teeth, blur=.85) * np.clip((8-tile.y)/7, 0, 1)
        tile.put(glow, s.warning if family == "boss" else s.light, .24)
    tile.put(silhouette, s.dark)
    mask_image = Image.fromarray(np.rint(silhouette*255).astype(np.uint8))
    inner = np.asarray(mask_image.filter(ImageFilter.MinFilter(7)), dtype=np.float32)/255
    if family == "void":
        tile.put(silhouette, s.light)
        tile.put(inner, s.dark)
        _stroke_paths(tile, [[(x-1, 10), (x+.8, 6.0)] for _, x in centers], .32,
                      s.light, .35, inner)
    else:
        tile.put(inner, s.body)
        facets, ridges = [], []
        for pts in teeth:
            tip = min(pts, key=lambda p: p[1])
            lo = min(x for x, y in pts if y > 8)
            hi = max(x for x, y in pts if y > 8)
            mid = (lo+hi)/2
            ridge = (mid-.06*(hi-lo), 10.7)
            facets.append([tip, ridge, (lo-.9, 11), (lo-.9, 0)])
            ridges.append([tip, ridge])
        facet = tile.mask(lambda p, dx, dy: [_poly(p, dx, dy, pts) for pts in facets])
        tile.put(inner*facet, s.light, .72 if family in _METAL else .53)
        tile.put(inner*(1-facet), s.dark, .34 if family in _METAL else .26)
        if family in _METAL or family in _ROCK or family == "candy":
            _stroke_paths(tile, ridges, .34 if s.pitch == 8 else .44, s.light, .78, inner)
        if family in _METAL:
            shine = np.exp(-((tile.y-4.9)/.95)**2)
            tile.put(inner*shine*facet, s.light, .36)
        elif family in _ROCK:
            cracks = tile.noise(18, 4, 2)
            tile.put(inner * np.clip(1-np.abs(cracks-.51)/.035, 0, 1), s.dark, .42)
        elif family in _ORGANIC or s.shape == "stake":
            grain = tile.noise(26, 2, 2)
            tile.put(inner*np.clip((grain-.46)*2.5, 0, 1), s.dark, .30)
        # Family-specific accents.
        if family == "science":
            # Sterile containment-glass splinters: cool highlights plus warning cores.
            tile.put(inner * np.exp(-((tile.y-3.0)/1.0)**2), s.tip, .46)
            paths = [[(x-.55, 8.3), (x-.15, 5.0), (x+.15, 2.4)] for _, x in centers]
            _stroke_paths(tile, paths, .52, s.light, .95, inner)
            _stroke_paths(tile, [[(x+.25, 6.2), (x+.55, 3.7)] for _, x in centers], .28,
                          s.warning, .70, inner)
        elif family == "boss":
            paths = [[(min(pts, key=lambda p:p[1])[0], .7), (x-.7, 5.5),
                      (x+.8, 7.1), (x, 10.5)] for pts, (_, x) in zip(teeth, centers)]
            _stroke_paths(tile, paths, 1.0, s.warning, .9, inner)
            _stroke_paths(tile, paths, .38, s.tip, 1, inner)
        elif family in {"steel", "business", "unfinished"}:
            tile.put(silhouette * np.clip((3.5-tile.y)/1.25, 0, 1), s.warning)
            tile.put(silhouette * np.clip((1.4-tile.y)/.8, 0, 1), s.tip, .65)
        elif family == "candy":
            # Closer to the older Mary-O rhythm: simpler broad pink spikes.
            tile.put(inner * np.exp(-((tile.y-2.8)/1.25)**2), s.tip, .62)
            tile.put(inner * np.exp(-((tile.y-5.5)/1.4)**2), s.warning, .14)
            _stroke_paths(tile, [[(x-1.6, 5.4),(x, 2.0)] for _, x in centers], .72,
                          (255, 247, 241), .90, inner)
        elif s.shape == "wire":
            tile.put(inner*np.clip((2.4-tile.y)/1.6, 0, 1), s.tip, .58)
            _stroke_paths(tile, detail_paths, .46, s.light, .55, silhouette)
            _stroke_paths(tile, detail_paths, .22, s.dark, .65, silhouette)
        else:
            tile.put(inner*np.clip((2.7-tile.y)/1.6, 0, 1), s.tip, .60)
        if s.shape == "nib":
            _stroke_paths(tile, [[(x, 1.8),(x, 6.1)] for _, x in centers], .58, s.dark, 1, inner)
            vents = tile.mask(lambda p,dx,dy: [_dot(p,dx,dy,x,6.4,.92) for _,x in centers])
            tile.put(vents*inner, s.dark)
            tile.put(tile.mask(lambda p,dx,dy: [_dot(p,dx,dy,x-.24,6.1,.29) for _,x in centers]), s.light, .7)
        if s.shape == "stake":
            _stroke_paths(tile, [[(x-1.0, 4.5),(x-1.2,8.5),(x-.7,10.7)]
                                for _, x in centers], .43, s.dark, .66, inner)
            if family == "ninja":
                _stroke_paths(tile, [[(x-2,7.8),(x+2,7.8)] for _,x in centers], .66,
                              s.dark, .85, inner)
        if s.shape in {"thorn", "fang"}:
            paths = [[(x-1.2,8.3),(x-.8,6.0),(x+.25,3.3)] for _,x in centers]
            _stroke_paths(tile,paths,.72,s.light,.72,inner)
    # Foundation and attachments.
    if s.shape == "wire":
        clamps = [[(x-1.15, 8.75), (x+1.15, 8.75), (x+.8, 10.55), (x-0.8, 10.55)]
                  for _, x in centers]
        _paint_polygons(tile, clamps, s.dark)
        _stroke_paths(tile, [[(x-.85, 9.15), (x+.85, 9.15)] for _, x in centers],
                      .36, s.light, .88)
        if family == "pirate":
            lash = [[(x-1.8, 10.1), (x+1.8, 9.55)] for _, x in centers]
            _stroke_paths(tile, lash, .34, (205, 177, 120), .95)
        elif family in {"authority", "military"}:
            slots = [[(x-2.0, 10.05), (x+2.0, 10.05)] for _, x in centers]
            _stroke_paths(tile, slots, .42, s.warning, .92)
    elif family in _METAL:
        sockets = [[(x-s.pitch*.34, 10.8), (x-s.pitch*.34, 9.6),
                    (x-s.pitch*.23, 8.6), (x+s.pitch*.23, 8.6),
                    (x+s.pitch*.34, 9.6), (x+s.pitch*.34, 10.8)]
                   for _,x in centers]
        _paint_polygons(tile, sockets, s.dark)
        _stroke_paths(tile, [[(x-s.pitch*.23,9.0),(x+s.pitch*.23,9.0)] for _,x in centers],
                      .45, s.light, .77)
        if family == "noodle":
            _stroke_paths(tile, [[(x-2.4,9.5),(x+2.4,9.5)] for _,x in centers], .52, s.light, .95)
    tile.put(tile.mask(lambda p,dx,dy: _box(p,dx,dy,0,10.45,64,12)), s.dark)
    tile.put(tile.mask(lambda p,dx,dy: _box(p,dx,dy,0,10.45,64,10.95)), s.light,
             .72 if family != "void" else 1.)
    tile.put(tile.mask(lambda p,dx,dy: _box(p,dx,dy,0,11.0,64,11.65)), s.footing)
    if s.shape == "wire":
        slots = [[(x-1.8,11.0),(x+1.8,11.0)] for _, x in centers]
        _stroke_paths(tile, slots, .44, s.warning, .92)
    elif family in _METAL:
        slots = [[(x-s.pitch*.19,11.0),(x+s.pitch*.19,11.0)] for _, x in centers]
        _stroke_paths(tile, slots, .48, s.warning, .95)
    elif family != "void":
        tile.put(tile.mask(lambda p,dx,dy: _box(p,dx,dy,0,11.35,64,11.75)),s.warning,.32)
    return tile.publish()


def fallback_tile() -> Image.Image:
    """32x16 native-scale unthemed hazard, sharing the themed blade design."""
    edge = hazard_edge().resize((64, 12), Image.Resampling.BOX).crop((0, 0, 32, 12))
    tile = Image.new("RGBA", (32, 16))
    tile.alpha_composite(edge)
    s = STYLES["steel"]
    tile.paste((*s.footing, 255), (0, 12, 32, 15))
    tile.paste((*s.dark, 255), (0, 15, 32, 16))
    return tile
