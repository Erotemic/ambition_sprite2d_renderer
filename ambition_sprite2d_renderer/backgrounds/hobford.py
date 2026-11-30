"""The scenes of Hobford, level 1: hill country joined to the gate network.

- `hobford`: the cultivated valley, small distant cottages, hedges and an oak.
- `hobford_gateside`: open upland pastures viewed from the higher ground.
  Both are landscapes in their own right. The gate itself is a playable-plane
  landmark, never a second ring painted into the scenery.
- `hobford_woods`: the same morning under broadleaf trees.
- `creator_workshop`: the inside of the Creator's barn.
"""

from __future__ import annotations

import numpy as np

from .artkit import Art, Pen, mix, scale, smoothstep
from .parts import HORIZON, cumulus, fog, haze, shafts, solid, vignette
from .fantasy_landscape import LandscapeBrush, country_bank, field_patches, woodland_bank

HOBFORD = {
    "top": (104, 160, 214),
    "mid": (156, 196, 228),
    "low": (214, 230, 236),
    "sun": (255, 244, 214),
    "cloud": (250, 250, 246),
    "cloud_shadow": (176, 190, 206),
    "hill_far": (150, 182, 170),
    "hill_mid": (118, 160, 104),
    "hill_near": (92, 138, 74),
    "field_gold": (196, 180, 104),
    "field_pale": (168, 186, 110),
    "hedge": (60, 98, 56),
    "stone": (168, 160, 146),
    "steel": (120, 128, 138),
    "steel_light": (206, 214, 220),
    "roof": (122, 72, 54),
    "thatch": (184, 152, 96),
    "wall": (226, 214, 190),
    "timber": (84, 62, 44),
    "near": (40, 62, 40),
    "near_light": (118, 150, 88),
    "mist": (226, 236, 232),
}


def _cottage(walls: Pen, roofs: Pen, u: float, foot: float, w: float, h: float, gable: float = 0.55) -> None:
    """A cottage: a pale wall, a steep roof and a chimney."""
    top = foot - h
    walls.rect(u, top, u + w, foot + 0.01)
    roofs.poly([(u - w * 0.08, top + 0.002), (u + w * 1.08, top + 0.002), (u + w * 0.5, top - w * gable)])
    roofs.rect(u + w * 0.70, top - w * 0.45, u + w * 0.80, top - w * 0.20)


def _mill(walls: Pen, roofs: Pen, wheel: Pen, u: float, foot: float, w: float) -> None:
    """The mill: a tall stone house with its wheel on the stream side."""
    h = w * 0.95
    walls.rect(u, foot - h, u + w, foot + 0.01)
    roofs.poly([(u - w * 0.06, foot - h + 0.002), (u + w * 1.06, foot - h + 0.002), (u + w * 0.5, foot - h - w * 0.5)])
    cu, cv, r = u - w * 0.18, foot - w * 0.30, w * 0.34
    wheel.ring(cu, cv, r, w * 0.05)
    for k in range(8):
        a = np.radians(k * 22.5)
        wheel.line([(cu - np.cos(a) * r, cv - np.sin(a) * r), (cu + np.cos(a) * r, cv + np.sin(a) * r)], w * 0.02)


def hobford(layer_key: str, art: Art) -> np.ndarray:
    return _country(layer_key, art)


def hobford_gateside(layer_key: str, art: Art) -> np.ndarray:
    from .fantasy_uplands import far_pastures, near_pasture

    if layer_key == "far_backplate":
        return far_pastures(art, HOBFORD)
    if layer_key == "near_background":
        return near_pasture(art, HOBFORD)
    # Same region and weather, independently seeded horizon and atmosphere.
    return _country(layer_key, art)


def _country(layer_key: str, art: Art) -> np.ndarray:
    p = HOBFORD
    sun_at = (0.30, 0.34)
    if layer_key == "sky":
        layer = art.opaque(art.ramp([(0.0, p["top"]), (0.35, p["mid"]), (HORIZON, p["low"]), (0.75, mix(p["low"], p["hill_far"], 0.6)), (1.0, p["hill_far"])]))
        art.light(layer, art.spot(*sun_at, 0.40, 2.2), p["sun"], 0.55)
        clouds = cumulus(art, "fair cumulus", 0.38, 0.09, 5.0, 0.40, p["cloud"], p["cloud_shadow"])
        art.tint(clouds, np.ones((art.n, art.n), dtype=np.float32), p["mid"], 0.12)
        layer = art.over(layer, clouds)
        # The far hills: blue with distance, folded in two ranges.
        for tag, base, amp, colour, amount in (
            ("downs far", HORIZON - 0.03, 0.05, mix(p["hill_far"], p["low"], 0.45), 0.85),
            ("downs near", HORIZON + 0.01, 0.04, mix(p["hill_far"], p["hill_mid"], 0.35), 0.95),
        ):
            hills, _ = art.ridge(tag, base, amp, cells=2.5, octaves=4, sharp=0.25)
            art.tint(layer, hills, colour, amount)
            art.tint(layer, fog(art, (tag, "haze"), base + 0.04, 0.04), p["mist"], 0.35)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        rng = art.rand("hobford country")
        ground, line = art.ridge("valley", HORIZON + 0.025, 0.035, cells=2.0, octaves=3, sharp=0.2)
        # The higher ground on the east side of the valley.
        hill, _ = art.ridge("ring hill", HORIZON - 0.02, 0.025, cells=1.2, octaves=3)
        hill = hill * smoothstep(0.55, 0.68, art.u)
        # Fields: bands of colour across the slopes, cut by hedges.
        fields = art.noise("fields", cells=6.0, octaves=2)
        walls, wall_pen = art.drawing()
        roofs, roof_pen = art.drawing()
        wheel, wheel_pen = art.drawing()
        hedges, hedge_pen = art.drawing()
        for _ in range(26):
            u = rng.uniform(0.0, 1.0)
            v = float(line[min(art.n - 1, int(u * art.n))])
            hedge_pen.ellipse(u, v - 0.006, rng.uniform(0.008, 0.016), rng.uniform(0.008, 0.014))
        # The village down the valley on the left, and the mill by it.
        houses = []
        u = 0.08
        while u < 0.40:
            w = rng.uniform(0.014, 0.022)
            foot = float(line[min(art.n - 1, int((u + w * 0.5) * art.n))]) + 0.006
            h = w * rng.uniform(0.50, 0.65)
            _cottage(wall_pen, roof_pen, u, foot, w, h)
            houses.append((u, foot, w, h))
            u += w * rng.uniform(1.5, 2.4)
        mill_u = 0.43
        mill_foot = float(line[int(mill_u * art.n)]) + 0.006
        _mill(wall_pen, roof_pen, wheel_pen, mill_u, mill_foot, 0.04)
        houses.append((mill_u, mill_foot, .04, .038))
        land = np.clip(np.maximum(ground, hill), 0, 1)
        air = p["low"]
        layer = solid(art, land, mix(p["hill_mid"], air, 0.30), mix(p["hill_mid"], air, 0.10), HORIZON - 0.05, HORIZON + 0.08, "turf", 0.05)
        art.tint(layer, land * smoothstep(0.55, 0.62, fields), mix(p["field_gold"], air, 0.25), 0.55)
        art.tint(layer, land * smoothstep(0.35, 0.28, fields), mix(p["field_pale"], air, 0.25), 0.45)
        field_patches(art, layer, land, line)
        art.put(layer, art.mask_of(hedges) * land, mix(p["hedge"], air, 0.25))
        art.put(layer, art.mask_of(walls), mix(p["wall"], air, 0.40))
        art.put(layer, art.mask_of(roofs), mix(p["roof"], air, 0.25))
        art.put(layer, art.mask_of(wheel), mix(p["timber"], air, 0.30))
        details = LandscapeBrush(art)
        for x, y, w, h in houses:
            # Shadowed gable, dark door and modest window mullions. Keep
            # distant architecture low contrast and below gameplay scale.
            c = mix(p["wall"], p["timber"], .23)
            details.polygon([(x+w*.72,y-h),(x+w,y-h),(x+w,y),(x+w*.72,y)],c)
            details.polygon([(x+w*.44,y-h),(x+w*.50,y-h-w*.55),(x+w*1.08,y-h),(x+w*.68,y-h)],mix(p["roof"],air,.40))
            frame = mix(p["timber"],air,.42)
            details.polygon([(x+w*.42,y),(x+w*.58,y),(x+w*.58,y-h*.55),(x+w*.42,y-h*.55)],frame)
            for cx in (.23,.79):
                details.polygon([(x+w*(cx-.09),y-h*.55),(x+w*(cx+.09),y-h*.55),(x+w*(cx+.09),y-h*.78),(x+w*(cx-.09),y-h*.78)],frame)
                details.line([(x+w*cx,y-h*.77),(x+w*cx,y-h*.55)],w*.025,mix(p["wall"],air,.35))
        details.composite(layer)

        body = np.clip(np.maximum.reduce([land, art.mask_of(walls), art.mask_of(roofs)]), 0, 1)
        art.light(layer, art.rim(body, 0.003, 0.003, 0.5) * body, p["sun"], 0.30)
        haze(art, layer, p["mist"], 0.11)
        art.tint(layer, art.band(HORIZON + 0.085, .17, 1.4), p["mist"], .21)
        return layer
    if layer_key == "near_background":
        return country_bank(art, p)
    layer = art.blank()
    art.put(layer, fog(art, "morning mist", 0.70, 0.07), p["mist"], 0.20)
    art.put(layer, art.spot(*sun_at, 0.45, 2.4), p["sun"], 0.06)
    return layer


def hobford_woods(layer_key: str, art: Art) -> np.ndarray:
    p = HOBFORD
    light = (240, 236, 200)
    leaf = (86, 120, 62)
    leaf_dark = (48, 74, 44)
    bark = (78, 66, 54)
    if layer_key == "sky":
        layer = art.opaque(art.ramp([(0.0, mix(leaf, p["mid"], 0.45)), (0.40, mix(p["mid"], light, 0.4)), (HORIZON, mix(p["low"], leaf, 0.35)), (1.0, mix(leaf, bark, 0.4))]))
        art.light(layer, art.spot(0.35, 0.30, 0.45, 2.0), light, 0.45)
        canopy = smoothstep(0.48, 0.58, art.noise("high canopy", cells=6.0, octaves=5)) * smoothstep(0.45, 0.20, art.v)
        art.tint(layer, canopy, mix(leaf, p["mid"], 0.35), 0.75)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        air = mix(p["low"], leaf, 0.35)
        layer = woodland_bank(art, near=False, air=air, light=light)
        art.put(layer, shafts(art, "far shafts", 4, -0.10, 0.10, 0.75, 0.04), light, 0.12)
        return layer
    if layer_key == "near_background":
        return woodland_bank(art, near=True, air=mix(p["low"], leaf, 0.30), light=light)
    layer = art.blank()
    art.put(layer, shafts(art, "sun through leaves", 4, -0.14, 0.0, 0.85, 0.045), light, 0.14)
    art.put(layer, fog(art, "woods mist", 0.70, 0.06), p["mist"], 0.10)
    vignette(art, layer, leaf_dark, 0.25)
    return layer


def creator_workshop(layer_key: str, art: Art) -> np.ndarray:
    from .fantasy_workshop import creator_workshop as paint_workshop

    return paint_workshop(layer_key, art)
