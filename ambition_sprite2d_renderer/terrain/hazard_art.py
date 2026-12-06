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
    "pirate": HazardStyle("hook", 16, (40, 27, 28), (116, 130, 137), (225, 221, 194), (217, 59, 36), (255, 159, 94), (92, 57, 35)),
    "ninja": HazardStyle("stake", 8, (47, 34, 28), (147, 110, 59), (228, 196, 126), (201, 54, 38), (255, 166, 112), (101, 73, 48)),
    "western": HazardStyle("barb", 16, (47, 29, 26), (124, 93, 70), (222, 177, 125), (220, 68, 39), (255, 175, 96), (100, 59, 40)),
    "science": HazardStyle("electrode", 16, (26, 34, 50), (84, 164, 194), (211, 252, 255), (255, 73, 48), (255, 220, 155), (48, 72, 97)),
    "math": HazardStyle("prism", 16, (39, 38, 64), (88, 126, 201), (211, 245, 255), (229, 58, 75), (255, 174, 177), (83, 82, 119)),
    "noodle": HazardStyle("fork", 16, (72, 28, 22), (175, 149, 96), (255, 241, 194), (203, 40, 29), (255, 161, 111), (125, 57, 36)),
    "art": HazardStyle("nib", 16, (51, 22, 55), (141, 118, 185), (251, 223, 180), (250, 65, 96), (255, 208, 143), (83, 41, 98)),
    "automaton": HazardStyle("tooth", 8, (36, 28, 56), (124, 113, 169), (221, 209, 255), (245, 70, 55), (255, 176, 108), (69, 59, 103)),
    "neural": HazardStyle("fang", 16, (65, 24, 46), (207, 147, 155), (255, 233, 215), (246, 54, 92), (255, 174, 177), (125, 49, 83)),
    "authority": HazardStyle("prism", 16, (47, 34, 44), (171, 163, 183), (255, 247, 223), (237, 55, 52), (255, 185, 151), (93, 78, 99)),
    "military": HazardStyle("tooth", 8, (37, 32, 32), (116, 128, 125), (211, 223, 213), (223, 48, 37), (255, 160, 119), (65, 72, 66)),
    "business": HazardStyle("blade", 8, (44, 29, 41), (136, 136, 151), (232, 232, 239), (227, 48, 62), (255, 169, 167), (75, 68, 88)),
    "candy": HazardStyle("candy", 16, (76, 28, 67), (216, 84, 131), (255, 220, 231), (235, 49, 89), (255, 209, 206), (157, 56, 96)),
    "void": HazardStyle("shard", 16, (9, 9, 10), (28, 28, 30), (225, 225, 225), (192, 192, 192), (255, 255, 255), (35, 35, 37)),
    "history": HazardStyle("stake", 16, (50, 28, 25), (129, 91, 57), (222, 179, 114), (205, 48, 36), (255, 166, 106), (93, 58, 36)),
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
        ("void_castle", "fantasy"), ("void", "void"), ("star", "candy"),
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
    elif family in {"thorn", "neural", "noodle"}:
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
    if shape == "electrode":
        return [(-.35, 11), (-.35, 8.6), (-.25, 7.5), (-.25, 4.5),
                (0, .45), (.25, 4.5), (.25, 7.5), (.35, 8.6), (.35, 11)]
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
        return [(-.25, 11), (-.39, 6.5), (-.28, 3.7), (0, .35),
                (.28, 3.7), (.39, 6.5), (.25, 11)]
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
    if s.shape == "fork":
        # Three clearly separated, slightly tapered fork tines and a shoulder.
        teeth = [[(x+off-1.25, 8.8), (x+off-.9, 4.2),
                  (x+off, .35+abs(off)*.12), (x+off+.9, 4.2),
                  (x+off+1.25, 8.8)] for _, x in centers for off in (-4.6, 0, 4.6)]
        collars = [[(x-6.1, 8.1), (x+6.1, 8.1), (x+3.2, 10.9), (x-3.2, 10.9)]
                   for _, x in centers]
    else:
        teeth = [[(x+u*s.pitch, v) for u, v in _tooth(s.shape, i)] for i, x in centers]
        collars = []
    polygons = teeth + collars
    def draw_teeth(p, dx, dy):
        for pts in polygons:
            _poly(p, dx, dy, pts)
    silhouette = tile.mask(draw_teeth)
    # Localized luminous accents, not a rectangular red layer spanning gaps.
    if family in {"science", "boss", "candy"}:
        glow = tile.mask(draw_teeth, blur=.85) * np.clip((8-tile.y)/7, 0, 1)
        tile.put(glow, s.warning if family == "boss" else s.light, .26)
    # A thin material-coloured outline encloses a real bevel. Do not tint
    # every point red: teeth read from their geometry, light and shadow.
    tile.put(silhouette, s.dark)
    mask_image = Image.fromarray(np.rint(silhouette*255).astype(np.uint8))
    inner = np.asarray(mask_image.filter(ImageFilter.MinFilter(7)), dtype=np.float32)/255
    if family == "void":
        tile.put(silhouette, s.light)
        tile.put(inner, s.dark)
        # White outlines are the Void's material; leave the inside black.
        _stroke_paths(tile, [[(x-1, 10), (x+.8, 6.0)] for _, x in centers], .32,
                      s.light, .35, inner)
    else:
        tile.put(inner, s.body)
        # Follow each polygon's actual tip rather than cutting a vertical
        # highlight across a bent thorn or an asymmetric shard.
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
        tile.put(inner*facet, s.light, .76 if family in _METAL else .53)
        tile.put(inner*(1-facet), s.dark, .35 if family in _METAL else .26)
        # A narrow edge catches the light; the long facet remains readable at
        # one pixel/unit. Gloss belongs to metal, crystal and enamel only.
        if family in _METAL or family in _ROCK or family == "candy":
            _stroke_paths(tile, ridges, .34 if s.pitch == 8 else .46, s.light, .80, inner)
        if family in _METAL:
            shine = np.exp(-((tile.y-4.9)/.95)**2)
            tile.put(inner*shine*facet, s.light, .42)
        elif family in _ROCK:
            cracks = tile.noise(18, 4, 2)
            tile.put(inner * np.clip(1-np.abs(cracks-.51)/.035, 0, 1), s.dark, .42)
        elif family in _ORGANIC or s.shape == "stake":
            grain = tile.noise(26, 2, 2)
            tile.put(inner*np.clip((grain-.46)*2.5, 0, 1), s.dark, .30)
        # Different sources of danger: glowing electrodes, volcanic seams,
        # enamel, and sharp conventional steel rather than universal red tips.
        if family == "science":
            for _, x in centers:
                paths = [[(x, .75), (x-.45, 3.0), (x+.35, 5.0), (x, 7.3)]]
                _stroke_paths(tile, paths, 1.15, (107, 226, 255), .9, inner)
                _stroke_paths(tile, paths, .43, (235, 255, 255), 1, inner)
        elif family == "boss":
            paths = [[(min(pts, key=lambda p:p[1])[0], .7), (x-.7, 5.5),
                      (x+.8, 7.1), (x, 10.5)] for pts, (_, x) in zip(teeth, centers)]
            _stroke_paths(tile, paths, 1.0, s.warning, .9, inner)
            _stroke_paths(tile, paths, .38, s.tip, 1, inner)
        elif family in {"steel", "business", "military", "unfinished"}:
            # Conventional steel hazards retain their painted red tips.
            tile.put(silhouette * np.clip((3.5-tile.y)/1.25, 0, 1), s.warning)
            tile.put(silhouette * np.clip((1.4-tile.y)/.8, 0, 1), s.tip, .65)
        elif family == "candy":
            tile.put(inner * np.exp(-((tile.y-3.1)/1.1)**2), s.tip, .56)
            _stroke_paths(tile, [[(x-2.0, 5.8),(x-1.4, 3.8)] for _, x in centers], .9,
                          (255,250,245), .94, inner)
        else:
            # A small point highlight makes the dangerous end distinct
            # without painting the entire spearhead in a uniform colour.
            tile.put(inner*np.clip((2.7-tile.y)/1.6, 0, 1), s.tip, .60)
        if s.shape == "nib":
            _stroke_paths(tile, [[(x, 1.8),(x, 6.1)] for _, x in centers], .58, s.dark, 1, inner)
            vents = tile.mask(lambda p,dx,dy: [_dot(p,dx,dy,x,6.4,.92) for _,x in centers])
            tile.put(vents*inner, s.dark)
            tile.put(tile.mask(lambda p,dx,dy: [_dot(p,dx,dy,x-.24,6.1,.29) for _,x in centers]), s.light, .7)
        if s.shape == "stake":
            # Wood grain and a split-cut apex; bamboo has green/gold nodes.
            _stroke_paths(tile, [[(x-1.0, 4.5),(x-1.2,8.5),(x-.7,10.7)]
                                for _, x in centers], .43, s.dark, .66, inner)
            if family == "ninja":
                _stroke_paths(tile, [[(x-2,7.8),(x+2,7.8)] for _,x in centers], .66,
                              s.dark, .85, inner)
        if s.shape in {"thorn", "fang"}:
            # A broad curved highlight suggests enamel/bark instead of flat metal.
            paths = [[(x-1.2,8.3),(x-.8,6.0),(x+.25,3.3)] for _,x in centers]
            _stroke_paths(tile,paths,.72,s.light,.72,inner)
    # The foundation remains continuous, but each material meets it with
    # a believable attachment: sockets, roots, ferrules, or fractured rock.
    if family in _METAL:
        sockets = [[(x-s.pitch*.34, 10.8), (x-s.pitch*.34, 9.6),
                    (x-s.pitch*.23, 8.6), (x+s.pitch*.23, 8.6),
                    (x+s.pitch*.34, 9.6), (x+s.pitch*.34, 10.8)]
                   for _,x in centers]
        _paint_polygons(tile, sockets, s.dark)
        _stroke_paths(tile, [[(x-s.pitch*.23,9.0),(x+s.pitch*.23,9.0)] for _,x in centers],
                      .45, s.light, .77)
        if family == "noodle":
            _stroke_paths(tile, [[(x-2.4,9.5),(x+2.4,9.5)] for _,x in centers], .52, s.light, .95)
    # Keep a full-opacity seam on the inward side for rotated/cropped strips.
    tile.put(tile.mask(lambda p,dx,dy: _box(p,dx,dy,0,10.45,64,12)), s.dark)
    tile.put(tile.mask(lambda p,dx,dy: _box(p,dx,dy,0,10.45,64,10.95)), s.light,
             .72 if family != "void" else 1.)
    tile.put(tile.mask(lambda p,dx,dy: _box(p,dx,dy,0,11.0,64,11.65)), s.footing)
    if family in _METAL:
        # Recessed warning inlays, not a translucent wash over the silhouette.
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
