"""The scenes of Hobford, level 1: hill country joined to the gate network
last year (`docs/planning/game/level-1.md` in the game repository).

- `hobford`: the open country on a clear morning. Rolling hills in fields
  and hedgerows, a few dry-stone walls, the village down by the stream with
  its mill, and on the east hill the old stone ring with new steel on it: a
  scaffold, a crane arm, cable poles marching up to it. Near the play: a
  hedge bank, a fence of split rails, an oak.
- `hobford_gateside`: the same country without the ring and its steel, for
  the rooms where the ring stands in the play itself (a landmark is in one
  place: the background of its own room does not paint it again far off).
- `hobford_woods`: the same morning under broadleaf trees: trunks in rows
  that go paler with distance, light coming through the canopy.
- `creator_workshop`: the inside of the Creator's barn: plank walls, the
  roof trusses, a window of morning light, a pegboard of tools, shelves of
  parts boxes.

Each is a working place, not a postcard: the steel on the ring is new and
does not match the stone.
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


def _ring(stone: Pen, steel: Pen, cu: float, foot: float, r: float) -> None:
    """The old ring on its hill: a triangle of stone (the network's rings are
    triangles) on a stepped plinth, with new steel round it: two towers of
    scaffold, a crane arm, cable poles."""
    stone.rect(cu - r * 1.25, foot - r * 0.16, cu + r * 1.25, foot + 0.01)
    stone.rect(cu - r * 1.05, foot - r * 0.30, cu + r * 1.05, foot - r * 0.14)
    apex, left, right = (cu, foot - r * 2.35), (cu - r * 1.10, foot - r * 0.28), (cu + r * 1.10, foot - r * 0.28)
    stone.line([left, apex, right, left], r * 0.22)
    for side in (-1, 1):
        x = cu + side * r * 1.45
        steel.rect(x - r * 0.10, foot - r * 2.45, x - r * 0.07, foot)
        steel.rect(x + r * 0.07, foot - r * 2.45, x + r * 0.10, foot)
        for k in range(7):
            y = foot - r * 0.35 * (k + 1)
            steel.line([(x - r * 0.09, y), (x + r * 0.09, y - r * 0.32)], r * 0.025)
            steel.rect(x - r * 0.10, y - r * 0.02, x + r * 0.10, y + r * 0.01)
    # The crane: a mast on the right tower and its arm over the ring.
    x = cu + r * 1.45
    steel.rect(x - r * 0.04, foot - r * 3.1, x + r * 0.04, foot - r * 2.4)
    steel.line([(x + r * 0.5, foot - r * 3.0), (cu - r * 0.6, foot - r * 3.0)], r * 0.05)
    steel.line([(x, foot - r * 3.3), (cu - r * 0.6, foot - r * 3.0)], r * 0.015)
    steel.line([(cu - r * 0.2, foot - r * 3.0), (cu - r * 0.2, foot - r * 2.55)], r * 0.012)


def hobford(layer_key: str, art: Art) -> np.ndarray:
    return _country(layer_key, art, ring=True)


def hobford_gateside(layer_key: str, art: Art) -> np.ndarray:
    # Drawn from the country's own seed, so its hills, fields and clouds are
    # the ones the next room shows.
    return _country(layer_key, Art(art.size, "hobford", layer_key), ring=False)


def _country(layer_key: str, art: Art, *, ring: bool) -> np.ndarray:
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
        # The east hill, where the ring stands.
        hill, hill_line = art.ridge("ring hill", HORIZON - 0.02, 0.025, cells=1.2, octaves=3)
        hill = hill * smoothstep(0.55, 0.68, art.u)
        # Fields: bands of colour across the slopes, cut by hedges.
        fields = art.noise("fields", cells=6.0, octaves=2)
        stone, stone_pen = art.drawing()
        steel, steel_pen = art.drawing()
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
        # The ring on the east hill, and the cable poles up to it.
        cu = 0.78
        foot = float(hill_line[int(cu * art.n)]) + 0.004
        if ring:
            _ring(stone_pen, steel_pen, cu, foot, 0.035)
        for k in range(6 if ring else 0):
            pu = 0.50 + k * 0.045
            pv = float(np.minimum(line, hill_line)[int(pu * art.n)]) if pu > 0.55 else float(line[int(pu * art.n)])
            steel_pen.rect(pu - 0.0012, pv - 0.05, pu + 0.0012, pv)
            steel_pen.rect(pu - 0.006, pv - 0.05, pu + 0.006, pv - 0.047)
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
        art.put(layer, art.mask_of(stone), mix(p["stone"], air, 0.25))
        art.put(layer, art.mask_of(steel), mix(p["steel"], air, 0.30))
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

        body = np.clip(np.maximum.reduce([land, art.mask_of(walls), art.mask_of(roofs), art.mask_of(stone), art.mask_of(steel)]), 0, 1)
        art.light(layer, art.rim(body, 0.003, 0.003, 0.5) * body, p["sun"], 0.30)
        art.light(layer, art.mask_of(steel) * art.rim(art.mask_of(steel), 0.002, 0.0, 0.0), p["steel_light"], 0.45)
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
    plank = (122, 92, 66)
    plank_dark = (70, 52, 40)
    beam = (58, 42, 32)
    window = (236, 230, 196)
    steel = (128, 132, 136)
    box = (168, 132, 88)
    if layer_key == "sky":
        # The back wall: vertical planks, darker at the top under the roof.
        layer = art.opaque(art.ramp([(0.0, scale(plank_dark, 0.8)), (0.35, plank_dark), (0.70, plank), (1.0, plank_dark)]))
        seams = np.zeros_like(art.v)
        for k in range(28):
            seams = np.maximum(seams, smoothstep(0.0025, 0.0, np.abs(art.u - k / 27.0)))
        art.shade(layer, seams, 0.35)
        art.tint(layer, art.noise("wood grain", cells=40.0, octaves=2) * 0.6, plank_dark, 0.25)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        image, pen = art.drawing()
        glass, glass_pen = art.drawing()
        # The roof trusses: rafters and a tie beam per bay.
        for cu in (0.18, 0.50, 0.82):
            pen.line([(cu - 0.16, 0.36), (cu, 0.24)], 0.010)
            pen.line([(cu + 0.16, 0.36), (cu, 0.24)], 0.010)
            pen.rect(cu - 0.17, 0.355, cu + 0.17, 0.368)
            pen.rect(cu - 0.004, 0.24, cu + 0.004, 0.36)
        # A window of morning light, in four panes.
        glass_pen.rect(0.56, 0.38, 0.70, 0.54)
        pen.rect(0.555, 0.375, 0.705, 0.385)
        pen.rect(0.555, 0.535, 0.705, 0.545)
        pen.rect(0.626, 0.38, 0.634, 0.54)
        pen.rect(0.56, 0.456, 0.70, 0.464)
        # Shelves of parts boxes on the left.
        for k in range(3):
            v = 0.44 + k * 0.07
            pen.rect(0.06, v, 0.30, v + 0.008)
            u = 0.07
            while u < 0.29:
                pen.rect(u, v - 0.035, u + 0.03, v)
                u += 0.04
        mask = art.mask_of(image)
        layer = art.blank()
        art.put(layer, art.mask_of(glass), window)
        art.glow(layer, art.blur(art.mask_of(glass), 0.02), window, 0.35)
        art.put(layer, mask, mix(beam, plank_dark, 0.3))
        return layer
    if layer_key == "near_background":
        image, pen = art.drawing()
        tools, tool_pen = art.drawing()
        # A pegboard of tools on the right, and the bench's back edge.
        pen.rect(0.74, 0.40, 0.96, 0.60)
        for k in range(7):
            u = 0.76 + k * 0.03
            tool_pen.rect(u, 0.43, u + 0.006, 0.52)
            tool_pen.ellipse(u + 0.003, 0.42, 0.008, 0.006)
        pen.rect(0.0, 0.70, 1.0, 1.0)
        mask = art.mask_of(image)
        layer = art.blank()
        art.put(layer, mask, mix(plank_dark, beam, 0.5))
        art.put(layer, art.mask_of(tools), steel)
        art.light(layer, art.rim(art.mask_of(tools), -0.002, 0.0, 0.0), window, 0.35)
        return layer
    layer = art.blank()
    art.put(layer, shafts(art, "window light", 2, 0.25, 0.30, 0.95, 0.06), window, 0.12)
    vignette(art, layer, beam, 0.40)
    return layer
