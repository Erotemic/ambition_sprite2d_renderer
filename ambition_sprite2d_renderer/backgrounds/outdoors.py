"""The scenes of the rooms that are under a sky: the cove."""

from __future__ import annotations

import math

import numpy as np

from ..core.curves import bezier
from .artkit import Art, Pen, mix, polar, scale, smoothstep
from .parts import HORIZON, cloud_mask, crystal_cluster, cumulus, fog, haze, lamps, moon, motes, palm, pine, shafts, solid, stars, vignette

# ---------------------------------------------------------------------------
# The cove: a coast at night under the moon
# ---------------------------------------------------------------------------

COVE = {
    "zenith": (8, 20, 48),
    "sky": (20, 58, 96),
    "horizon": (86, 150, 160),
    "sea": (10, 44, 66),
    "deep": (5, 20, 34),
    "moon": (236, 244, 232),
    "halo": (150, 214, 220),
    "rock": (9, 26, 40),
    "rock_light": (40, 84, 100),
    "lantern": (255, 196, 110),
}


def cove(layer_key: str, art: Art) -> np.ndarray:
    p = COVE
    moon_at = (0.30, 0.385)
    if layer_key == "sky":
        layer = art.opaque(
            art.ramp([(0.0, p["zenith"]), (0.30, p["sky"]), (HORIZON - 0.005, p["horizon"]), (HORIZON, p["sea"]), (0.80, p["deep"]), (1.0, p["deep"])])
        )
        stars(art, layer, 520, (220, 240, 255), HORIZON - 0.04)
        # Clouds with the moon behind them: the edge that faces it is light.
        clouds = cloud_mask(art, "clouds", 0.43, 0.16, cells=3.0, cover=0.47, soft=0.16) * (art.v < HORIZON - 0.01)
        art.tint(layer, clouds, mix(p["sky"], p["zenith"], 0.45), 0.86)
        lit = np.clip(clouds - art.shift(clouds, 0.004, 0.012), 0.0, 1.0)
        art.light(layer, art.blur(lit, 1.0) * art.spot(*moon_at, 0.6, 1.0), p["halo"], 0.75)
        moon(art, layer, *moon_at, 0.046, p["moon"], p["halo"])
        # The sea: the light of the moon in a path to the eye, in short lines.
        below = smoothstep(HORIZON, HORIZON + 0.004, art.v)
        ripples = art.noise("ripples", cells=70.0, octaves=2, stretch=7.0)
        depth = np.clip((art.v - HORIZON) / 0.3, 0.0, 1.0)
        path = np.clip(1.0 - np.abs(art.u - moon_at[0]) / (0.03 + depth * 0.20), 0.0, 1.0)
        art.light(layer, below * path * smoothstep(0.50, 0.72, ripples) * (1.0 - depth) ** 0.6, p["moon"], 0.72)
        art.light(layer, below * smoothstep(0.62, 0.8, ripples) * (1.0 - depth), p["halo"], 0.20)
        art.light(layer, art.band(HORIZON, 0.05, 2.0), p["horizon"], 0.36)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        # Headlands on the horizon, a lighthouse, and a ship far out.
        land, line = art.ridge("headland", HORIZON - 0.012, 0.05, cells=2.5, octaves=5, sharp=0.35)
        gap = smoothstep(0.24, 0.40, art.u) * smoothstep(0.66, 0.52, art.u)
        land = land * (1.0 - gap) * (art.v < HORIZON + 0.004)
        image, pen = art.drawing()
        lu = 0.80
        lv = float(line[int(lu * art.n)])
        pen.poly([(lu - 0.008, lv), (lu + 0.008, lv), (lu + 0.005, lv - 0.085), (lu - 0.005, lv - 0.085)])
        pen.rect(lu - 0.009, lv - 0.094, lu + 0.009, lv - 0.085)
        pen.poly([(lu - 0.007, lv - 0.094), (lu + 0.007, lv - 0.094), (lu, lv - 0.11)])
        # The ship: a hull, three masts, square sails.
        su, sv = 0.47, HORIZON
        pen.poly([(su - 0.05, sv - 0.014), (su + 0.055, sv - 0.014), (su + 0.045, sv + 0.002), (su - 0.04, sv + 0.002)])
        pen.line([(su + 0.05, sv - 0.014), (su + 0.08, sv - 0.03)], 0.002)
        for k, h in ((-0.028, 0.075), (0.004, 0.092), (0.034, 0.07)):
            pen.rect(su + k - 0.001, sv - 0.014 - h, su + k + 0.001, sv - 0.014)
            for j in range(3):
                top = sv - 0.02 - h + j * h * 0.31
                wide = 0.016 - (2 - j) * 0.003
                pen.poly([(su + k - wide, top + h * 0.26), (su + k + wide, top + h * 0.26), (su + k + wide * 0.8, top), (su + k - wide * 0.8, top)], 215)
        mask = np.maximum(land, art.mask_of(image))
        layer = solid(art, mask, mix(p["rock_light"], p["sky"], 0.5), mix(p["rock"], p["sea"], 0.5), HORIZON - 0.12, HORIZON, "headland rock", 0.08)
        art.light(layer, art.rim(mask, 0.004, 0.004, 0.6) * mask, p["halo"], 0.30)
        # The light of the lighthouse: a beam, and the lamp.
        beam, beam_pen = art.drawing()
        beam_pen.poly([(lu, lv - 0.09), (lu - 0.55, lv - 0.17), (lu - 0.55, lv - 0.06)], 200)
        art.put(layer, art.mask_of(beam, blur=5.0) * smoothstep(lu - 0.55, lu, art.u), p["lantern"], 0.30)
        lamps(art, layer, [(lu, lv - 0.09, 0.004)], p["lantern"], halo=6.0, strength=1.0)
        lamps(art, layer, [(su - 0.03, sv - 0.02, 0.0016), (su + 0.045, sv - 0.022, 0.0016)], p["lantern"], halo=4.0, strength=0.8)
        haze(art, layer, p["horizon"], 0.30, None)
        return layer
    if layer_key == "near_background":
        rng = art.rand("shore")
        # A cliff with an arch on the left, rocks on the right, a pier between.
        cliff, _ = art.ridge("cliff", 0.40, 0.07, cells=5.0, octaves=5, sharp=0.5)
        cliff = cliff * smoothstep(0.204, 0.20, art.u + (art.noise("cliff face", cells=6.0, octaves=4) - 0.5) * 0.10)
        rocks, _ = art.ridge("rocks", 0.615, 0.05, cells=8.0, octaves=5, sharp=0.6)
        rocks = rocks * smoothstep(0.776, 0.78, art.u + (art.noise("rock face", cells=6.0, octaves=3) - 0.5) * 0.08)
        shore, _ = art.ridge("shore", 0.70, 0.012, cells=5.0, octaves=3)
        image, pen = art.drawing()
        # The pier: a deck on posts, with lantern poles.
        deck_v = 0.645
        pen.rect(0.22, deck_v, 0.74, deck_v + 0.012)
        poles = []
        for k in range(11):
            u = 0.235 + k * 0.05
            pen.rect(u - 0.004, deck_v, u + 0.004, 1.0)
            pen.line([(u, deck_v + 0.012), (u + 0.05, deck_v + 0.06)], 0.002)
            if k % 3 == 1:
                pen.rect(u - 0.002, deck_v - 0.085, u + 0.002, deck_v)
                pen.line([(u, deck_v - 0.085), (u + 0.018, deck_v - 0.085)], 0.002)
                pen.rect(u + 0.013, deck_v - 0.083, u + 0.023, deck_v - 0.066)
                poles.append((u + 0.018, deck_v - 0.074, 0.0042))
        pen.curve((0.22, deck_v - 0.03), (0.74, deck_v - 0.03), 0.012, 0.0016)
        # Palms on the cliff and the rocks.
        for u, v, h, lean in ((0.07, 0.40, 0.13, 0.03), (0.15, 0.43, 0.10, -0.025), (0.86, 0.60, 0.16, -0.04), (0.94, 0.61, 0.11, 0.025)):
            palm(pen, rng, u, v, h, lean)
        # A wreck's ribs in the shallows.
        for k in range(6):
            u = 0.57 + k * 0.022
            pen.arc(u, 0.70, 0.06 - abs(k - 2.5) * 0.008, 200, 290, 0.004)
        mask = np.maximum.reduce([cliff, rocks, shore, art.mask_of(image)])
        layer = solid(art, mask, mix(p["rock"], p["rock_light"], 0.32), scale(p["rock"], 0.8), 0.34, 0.72, "shore rock", 0.10)
        art.light(layer, art.rim(mask, 0.003, 0.004, 0.5) * mask, p["halo"], 0.42)
        art.shade(layer, art.rim(mask, -0.004, -0.006, 1.2) * mask, 0.30)
        lamps(art, layer, poles, p["lantern"], halo=7.0, strength=1.0)
        haze(art, layer, p["sea"], 0.12, 0.73)
        return layer
    layer = art.blank()
    art.put(layer, fog(art, "sea mist", 0.66, 0.15), p["horizon"], 0.30)
    vignette(art, layer, p["zenith"], 0.34)
    return layer




# ---------------------------------------------------------------------------
# The skybridge: a bridge between islands in the day sky
# ---------------------------------------------------------------------------

SKYBRIDGE = {
    "zenith": (54, 108, 190),
    "mid": (118, 174, 228),
    "horizon": (240, 226, 204),
    "sun": (255, 244, 214),
    "cloud": (252, 252, 255),
    "cloud_shade": (150, 178, 218),
    "stone": (66, 86, 134),
    "stone_light": (150, 170, 208),
    "grass": (96, 150, 124),
}


def _island(pen: Pen, grass: Pen, rng, u: float, v: float, w: float, h: float) -> None:
    """An island in the air: a flat top with grass, and rock that comes to a
    point below it."""
    left, right = [], []
    for k in range(9):
        t = k / 8.0
        half = w * (1.0 - t) ** 0.75 * rng.uniform(0.82, 1.0)
        left.append((u - half + w * 0.12 * t, v + h * t))
        right.append((u + half + w * 0.12 * t, v + h * t))
    pen.poly(left + right[::-1])
    pen.ellipse(u, v, w, w * 0.07)
    grass.ellipse(u, v - w * 0.02, w * 1.02, w * 0.075)


def skybridge(layer_key: str, art: Art) -> np.ndarray:
    p = SKYBRIDGE
    sun_at = (0.72, 0.40)
    if layer_key == "sky":
        layer = art.opaque(art.ramp([(0.0, p["zenith"]), (0.36, p["mid"]), (HORIZON, p["horizon"]), (0.74, (206, 222, 244)), (1.0, (150, 184, 228))]))
        art.light(layer, art.spot(*sun_at, 0.52, 2.0), p["sun"], 0.55)
        art.light(layer, art.spot(*sun_at, 0.10, 1.5), (255, 255, 244), 0.9)
        disc, pen = art.drawing()
        pen.ellipse(*sun_at, 0.03)
        art.put(layer, art.mask_of(disc, blur=0.8), (255, 254, 240))
        # High thin cloud, then a bank of heap cloud on the horizon, then the
        # top of the cloud that the islands stand in.
        art.tint(layer, cloud_mask(art, "cirrus", 0.34, 0.12, cells=4.0, cover=0.42, soft=0.3, stretch=6.0), p["cloud"], 0.5)
        layer = art.over(layer, cumulus(art, "bank", HORIZON + 0.01, 0.13, 6.0, 0.50, p["cloud"], p["cloud_shade"]))
        layer = art.over(layer, cumulus(art, "sea", 0.82, 0.24, 4.0, 0.62, (238, 244, 255), (158, 186, 226)))
        art.grain(layer, "grain", 1.0)
        return layer
    if layer_key == "far_backplate":
        rng = art.rand("islands")
        image, pen = art.drawing()
        grass, grass_pen = art.drawing()
        falls, fall_pen = art.drawing()
        places = [(0.16, 0.50, 0.085, 0.13), (0.44, 0.565, 0.06, 0.09), (0.69, 0.48, 0.07, 0.12), (0.93, 0.555, 0.075, 0.10)]
        for u, v, w, h in places:
            _island(pen, grass_pen, rng, u, v, w, h)
            # A tower or a few trees on each one.
            if rng.random() < 0.6:
                pen.rect(u - 0.008, v - 0.07, u + 0.008, v)
                pen.poly([(u - 0.012, v - 0.07), (u + 0.012, v - 0.07), (u, v - 0.098)])
            for _ in range(3):
                tu = u + rng.uniform(-0.7, 0.7) * w
                pen.rect(tu - 0.0015, v - 0.022, tu + 0.0015, v)
                grass_pen.ellipse(tu, v - 0.026, 0.011, 0.013)
            fall_pen.rect(u + w * 0.5, v, u + w * 0.5 + 0.006, v + h * 1.5, value=200)
        # A far viaduct between two of them.
        for k in range(7):
            cu = 0.225 + k * 0.026
            pen.arc(cu, 0.515, 0.013, 180, 360, 0.003)
        pen.rect(0.21, 0.497, 0.395, 0.503)
        mask = art.mask_of(image)
        layer = solid(art, mask, p["stone_light"], p["stone"], 0.40, 0.72, "island rock", 0.08)
        art.put(layer, art.mask_of(grass) , p["grass"])
        art.light(layer, art.rim(np.maximum(mask, art.mask_of(grass)), -0.004, 0.003, 0.6), p["sun"], 0.40)
        art.put(layer, art.mask_of(falls, blur=1.4) * smoothstep(0.72, 0.5, art.v), p["cloud"], 0.55)
        haze(art, layer, p["mid"], 0.46, None)
        return layer
    if layer_key == "near_background":
        image, pen = art.drawing()
        flags, flag_pen = art.drawing()
        deck_v = 0.66
        towers = (0.17, 0.80)
        for u in towers:
            pen.poly([(u - 0.030, 1.0), (u - 0.020, 0.32), (u + 0.020, 0.32), (u + 0.030, 1.0)])
            pen.rect(u - 0.030, 0.31, u + 0.030, 0.325)
            pen.poly([(u - 0.026, 0.31), (u + 0.026, 0.31), (u, 0.262)])
            pen.rect(u - 0.0015, 0.215, u + 0.0015, 0.27)
            flag_pen.poly([(u + 0.0015, 0.218), (u + 0.045, 0.228), (u + 0.0015, 0.243)])
            # An arch through each tower, for the deck.
            pen.rect(u - 0.011, deck_v - 0.075, u + 0.011, deck_v, value=0)
            pen.ellipse(u, deck_v - 0.075, 0.011, 0.016, value=0)
        # The main cables and the hangers down to the deck.
        spans = [(towers[0] - 0.4, towers[0]), (towers[0], towers[1]), (towers[1], towers[1] + 0.4)]
        for a, b in spans:
            sag = 0.24 if b - a > 0.5 else 0.17
            pen.curve((a, 0.325), (b, 0.325), sag, 0.0045)
            for k in range(1, 24):
                t = k / 24.0
                u = a + (b - a) * t
                pen.rect(u - 0.0009, 0.325 + sag * 4.0 * t * (1.0 - t), u + 0.0009, deck_v)
        pen.rect(0.0, deck_v, 1.0, deck_v + 0.016)
        pen.rect(0.0, deck_v - 0.014, 1.0, deck_v - 0.011)
        for k in range(80):
            pen.rect(k / 80.0, deck_v - 0.014, k / 80.0 + 0.0012, deck_v)
        mask = art.mask_of(image)
        layer = solid(art, mask, mix(p["stone"], p["stone_light"], 0.35), scale(p["stone"], 0.82), 0.26, 0.70, "bridge stone", 0.07)
        art.light(layer, art.rim(mask, -0.004, 0.002, 0.4) * mask, p["sun"], 0.55)
        art.shade(layer, art.rim(mask, 0.005, 0.0, 1.2) * mask, 0.22)
        art.put(layer, art.mask_of(flags), (226, 96, 88))
        haze(art, layer, p["mid"], 0.14, None)
        return layer
    layer = art.blank()
    art.put(layer, cloud_mask(art, "low wisps", 0.70, 0.12, cells=3.0, cover=0.5, soft=0.35, stretch=5.0), p["cloud"], 0.50)
    art.put(layer, cloud_mask(art, "high wisps", 0.26, 0.10, cells=3.0, cover=0.4, soft=0.35, stretch=6.0), p["cloud"], 0.30)
    birds, pen = art.drawing()
    rng = art.rand("birds")
    for _ in range(9):
        u, v, s = rng.uniform(0.1, 0.9), rng.uniform(0.34, 0.52), rng.uniform(0.006, 0.011)
        pen.line([(u - s, v - s * 0.35), (u, v), (u + s, v - s * 0.45)], 0.0016)
    art.put(layer, art.mask_of(birds), p["stone"], 0.7)
    return layer


# ---------------------------------------------------------------------------
# The forest: a dojo gate in bamboo, in the mist before dark
# ---------------------------------------------------------------------------

FOREST = {
    "top": (20, 44, 52),
    "mid": (62, 108, 98),
    "glow": (232, 222, 150),
    "mist": (150, 192, 164),
    "far": (38, 78, 76),
    "near": (9, 25, 24),
    "near_light": (36, 74, 58),
    "lantern": (255, 172, 92),
    "red": (128, 40, 34),
}


def _bamboo(pen: Pen, rng, u: float, v0: float, v1: float, width: float) -> None:
    lean = rng.uniform(-0.03, 0.03)
    node = v1
    while node > v0:
        t = (v1 - node) / (v1 - v0)
        seg = rng.uniform(0.035, 0.05)
        x0, x1 = u + lean * t**2, u + lean * ((v1 - node + seg) / (v1 - v0)) ** 2
        pen.line([(x0, node), (x1, node - seg + 0.003)], width)
        if t > 0.35 and rng.random() < 0.7:
            side = rng.choice([-1, 1])
            tip = (x1 + side * rng.uniform(0.03, 0.06), node - seg + rng.uniform(-0.01, 0.02))
            pen.line([(x1, node - seg), tip], 0.0014)
            for _ in range(3):
                d = rng.uniform(0.3, 1.0)
                leaf = (x1 + (tip[0] - x1) * d, node - seg + (tip[1] - node + seg) * d)
                pen.poly([leaf, (leaf[0] + side * 0.016, leaf[1] + 0.011), (leaf[0] + side * 0.006, leaf[1] + 0.015)])
        node -= seg


def forest(layer_key: str, art: Art) -> np.ndarray:
    p = FOREST
    sun_at = (0.62, 0.50)
    if layer_key == "sky":
        horizon = mix(p["mid"], p["glow"], 0.55)
        layer = art.opaque(art.ramp([(0.0, p["top"]), (0.36, p["mid"]), (HORIZON - 0.02, horizon), (0.72, p["far"]), (1.0, p["top"])]))
        art.light(layer, art.spot(*sun_at, 0.50, 2.0, squash=1.4), p["glow"], 0.50)
        # Two far ranges, each paler than the one in front of it, with mist between.
        for tag, base, amp, colour, amount in (("range a", 0.52, 0.10, mix(p["mid"], p["glow"], 0.30), 0.70), ("range b", 0.57, 0.07, mix(p["far"], p["mid"], 0.55), 0.85)):
            hills, _ = art.ridge(tag, base, amp, cells=3.0, octaves=5, sharp=0.45)
            art.tint(layer, hills, colour, amount)
            art.tint(layer, fog(art, (tag, "mist"), base + 0.06, 0.07), p["mist"], 0.50)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        rng = art.rand("pines")
        ground, line = art.ridge("pine ridge", HORIZON + 0.01, 0.04, cells=4.0, octaves=4)
        image, pen = art.drawing()
        for _ in range(60):
            u = rng.random()
            v = float(line[min(art.n - 1, int(u * art.n))])
            h = rng.uniform(0.07, 0.16)
            pine(pen, u, v + 0.01, h, h * 0.42, tiers=rng.randint(4, 6))
        # A pagoda over the trees.
        cu, base = 0.32, HORIZON - 0.05
        for k in range(4):
            w = 0.060 - k * 0.011
            v = base - k * 0.052
            pen.rect(cu - w * 0.62, v - 0.04, cu + w * 0.62, v)
            pen.poly([(cu - w * 1.25, v - 0.034), (cu - w * 0.9, v - 0.046), (cu, v - 0.058), (cu + w * 0.9, v - 0.046), (cu + w * 1.25, v - 0.034), (cu + w, v - 0.04), (cu - w, v - 0.04)])
        pen.rect(cu - 0.0015, base - 0.29, cu + 0.0015, base - 0.2)
        mask = np.maximum(ground, art.mask_of(image))
        layer = solid(art, mask, mix(p["far"], p["mid"], 0.4), p["far"], 0.36, 0.66, "pine", 0.08)
        art.light(layer, art.rim(mask, -0.003, 0.003, 0.6) * mask, p["glow"], 0.30)
        lamps(art, layer, [(cu, base - 0.02 - k * 0.052, 0.0022) for k in range(4)], p["lantern"], halo=4.0, strength=0.8)
        haze(art, layer, p["mist"], 0.34, HORIZON + 0.04)
        return layer
    if layer_key == "near_background":
        rng = art.rand("grove")
        image, pen = art.drawing()
        red, red_pen = art.drawing()
        ground, _ = art.ridge("ground", 0.69, 0.014, cells=5.0, octaves=3)
        # Bamboo at each side, and a few stalks across.
        for _ in range(26):
            side = rng.choice([rng.uniform(0.0, 0.26), rng.uniform(0.74, 1.0), rng.uniform(0.0, 1.0)])
            _bamboo(pen, rng, side, 0.0, 0.72, rng.uniform(0.0045, 0.008))
        # The gate: two posts and two beams, the top one with its curve.
        cu, foot, w, h = 0.52, 0.70, 0.11, 0.25
        for pen_ in (pen, red_pen):
            for side in (-1, 1):
                pen_.poly([(cu + side * w * 0.80, foot), (cu + side * w * 0.72, foot - h), (cu + side * w * 0.62, foot - h), (cu + side * w * 0.66, foot)])
            pen_.rect(cu - w * 0.92, foot - h * 0.80, cu + w * 0.92, foot - h * 0.74)
            pen_.poly([(cu - w * 1.22, foot - h - 0.022), (cu - w * 0.6, foot - h - 0.006), (cu + w * 0.6, foot - h - 0.006), (cu + w * 1.22, foot - h - 0.022), (cu + w * 1.16, foot - h + 0.012), (cu - w * 1.16, foot - h + 0.012)])
            pen_.rect(cu - 0.008, foot - h * 0.98, cu + 0.008, foot - h * 0.74)
        # Stone lanterns along the path.
        lights = []
        for u in (0.33, 0.71):
            pen.rect(u - 0.004, 0.655, u + 0.004, 0.70)
            pen.rect(u - 0.011, 0.63, u + 0.011, 0.655)
            pen.poly([(u - 0.017, 0.63), (u + 0.017, 0.63), (u, 0.612)])
            lights.append((u, 0.643, 0.0055))
        # Leaves that hang from the trees over the view.
        canopy = smoothstep(0.50, 0.56, art.noise("canopy", cells=9.0, octaves=5) * smoothstep(0.34, 0.14, art.v))
        mask = np.maximum.reduce([ground, art.mask_of(image), canopy])
        layer = solid(art, mask, mix(p["near"], p["near_light"], 0.5), p["near"], 0.26, 0.72, "leaves", 0.12)
        art.tint(layer, art.mask_of(red), p["red"], 0.55)
        art.light(layer, art.rim(mask, -0.003, 0.003, 0.4) * mask, p["glow"], 0.36)
        art.shade(layer, art.rim(mask, 0.005, -0.003, 1.2) * mask, 0.28)
        lamps(art, layer, lights, p["lantern"], halo=6.0, strength=1.0)
        haze(art, layer, p["far"], 0.12, 0.73)
        return layer
    layer = art.blank()
    art.put(layer, shafts(art, "sun shafts", 5, -0.12, 0.0, 0.80, 0.05), p["glow"], 0.15)
    art.put(layer, fog(art, "ground mist", 0.68, 0.16), p["mist"], 0.38)
    vignette(art, layer, p["top"], 0.34)
    return layer


# ---------------------------------------------------------------------------
# The primeval jungle: the land of the dinosaurs, under a volcano
# ---------------------------------------------------------------------------

PRIMEVAL = {
    "top": (58, 96, 110),
    "mid": (214, 168, 108),
    "glow": (255, 214, 140),
    "mist": (206, 214, 170),
    "far": (62, 104, 84),
    "near": (10, 30, 20),
    "near_light": (44, 92, 52),
    "fire": (255, 120, 52),
    "smoke": (92, 78, 84),
}


def _fern(pen: Pen, rng, u: float, v: float, size: float) -> None:
    """A tree fern or a cycad that stands at `(u, v)`: a short thick trunk
    and a crown of long fronds that arch out and hang."""
    trunk = size * rng.uniform(0.25, 0.5)
    pen.line([(u, v + 0.01), (u + rng.uniform(-0.004, 0.004), v - trunk)], size * 0.09)
    top = (u, v - trunk)
    for k in range(9):
        angle = -168.0 + k * (156.0 / 8.0) + rng.uniform(-6.0, 6.0)
        length = size * rng.uniform(0.7, 1.0)
        tip = polar(*top, length, angle)
        tip = (tip[0], tip[1] + length * 0.5)
        ctrl = polar(*top, length * 0.62, angle)
        ctrl = (ctrl[0], ctrl[1] - length * 0.2)
        prev = top
        for i in range(1, 11):
            t = i / 10.0
            x = (1 - t) ** 2 * top[0] + 2 * (1 - t) * t * ctrl[0] + t * t * tip[0]
            y = (1 - t) ** 2 * top[1] + 2 * (1 - t) * t * ctrl[1] + t * t * tip[1]
            pen.line([prev, (x, y)], size * 0.035 * (1.0 - t * 0.6))
            # the leaflets, to each side of the rib
            leaf = size * 0.11 * (1.0 - abs(t - 0.45))
            pen.line([(x, y - leaf * 0.5), (x, y + leaf)], size * 0.02)
            prev = (x, y)


def _sauropod(pen: Pen, u: float, v: float, size: float, facing: float = 1.0) -> None:
    """A long-necked dinosaur that stands at `(u, v)`, its head `facing` way."""
    f = facing
    pen.ellipse(u, v - size * 0.42, size * 0.42, size * 0.22)
    # the neck, up and forward to a small head
    pen.poly([(u + f * size * 0.22, v - size * 0.54), (u + f * size * 0.62, v - size * 1.18), (u + f * size * 0.72, v - size * 1.16),
              (u + f * size * 0.40, v - size * 0.40)])
    pen.ellipse(u + f * size * 0.72, v - size * 1.19, size * 0.09, size * 0.05)
    # the tail, level and long
    pen.poly([(u - f * size * 0.30, v - size * 0.56), (u - f * size * 1.10, v - size * 0.40), (u - f * size * 0.30, v - size * 0.30)])
    for du in (-0.26, -0.12, 0.12, 0.26):
        pen.rect(u + du * size - size * 0.05, v - size * 0.34, u + du * size + size * 0.05, v + 0.004)


def primeval(layer_key: str, art: Art) -> np.ndarray:
    p = PRIMEVAL
    crater = (0.70, 0.36)
    if layer_key == "sky":
        horizon = mix(p["mid"], p["glow"], 0.6)
        layer = art.opaque(art.ramp([(0.0, p["top"]), (0.34, mix(p["top"], p["mid"], 0.6)), (HORIZON - 0.02, horizon), (0.72, p["far"]), (1.0, p["top"])]))
        art.light(layer, art.spot(0.30, 0.52, 0.55, 2.0, squash=1.5), p["glow"], 0.45)
        # The volcano: a cone far off, and its smoke that the wind carries.
        image, pen = art.drawing()
        cu, cv = crater
        pen.poly([(cu - 0.30, HORIZON + 0.02), (cu - 0.035, cv), (cu + 0.035, cv), (cu + 0.34, HORIZON + 0.02)])
        cone = art.mask_of(image, blur=0.6)
        art.tint(layer, cone, mix(p["far"], p["mid"], 0.50), 0.86)
        smoke = cloud_mask(art, "smoke", 0.20, 0.17, cells=2.6, cover=0.50, soft=0.2) * smoothstep(0.30, 0.9, art.u) * (art.v < cv + 0.02)
        plume = art.spot(cu + 0.03, cv - 0.07, 0.11, 1.4, squash=0.55)
        smoke = np.clip(smoke + plume * 0.9, 0.0, 1.0)
        art.tint(layer, smoke, p["smoke"], 0.72)
        art.light(layer, art.spot(cu, cv - 0.01, 0.07, 2.2), p["fire"], 0.85)
        # Flyers a long way off: small shapes with bent wings.
        birds, bird_pen = art.drawing()
        rng = art.rand("flyers")
        for _ in range(7):
            u, v, w = rng.uniform(0.06, 0.58), rng.uniform(0.14, 0.40), rng.uniform(0.010, 0.020)
            bird_pen.line([(u - w, v - w * 0.2), (u - w * 0.4, v - w * 0.5), (u, v), (u + w * 0.4, v - w * 0.5), (u + w, v - w * 0.2)], 0.0022)
        art.tint(layer, art.mask_of(birds), p["near"], 0.62)
        # Two far ranges of jungle hills, with mist between.
        for tag, base, amp, colour, amount in (("range a", 0.55, 0.06, mix(p["far"], p["mid"], 0.42), 0.80), ("range b", 0.59, 0.05, mix(p["far"], p["mid"], 0.18), 0.90)):
            hills, _ = art.ridge(tag, base, amp, cells=4.0, octaves=5, sharp=0.2)
            art.tint(layer, hills, colour, amount)
            art.tint(layer, fog(art, (tag, "mist"), base + 0.05, 0.06), p["mist"], 0.50)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        rng = art.rand("far jungle")
        ground, line = art.ridge("jungle ridge", HORIZON + 0.02, 0.03, cells=4.0, octaves=4)
        image, pen = art.drawing()
        for _ in range(26):
            u = rng.random()
            v = float(line[min(art.n - 1, int(u * art.n))])
            palm(pen, rng, u, v + 0.01, rng.uniform(0.08, 0.15), rng.uniform(-0.03, 0.03))
        for _ in range(30):
            u = rng.random()
            v = float(line[min(art.n - 1, int(u * art.n))])
            _fern(pen, rng, u, v + 0.012, rng.uniform(0.03, 0.055))
        # Two long-necks that feed at the edge of the trees.
        _sauropod(pen, 0.22, float(line[int(0.22 * art.n)]) + 0.012, 0.16, 1.0)
        _sauropod(pen, 0.50, float(line[int(0.50 * art.n)]) + 0.014, 0.10, -1.0)
        mask = np.maximum(ground, art.mask_of(image))
        layer = solid(art, mask, mix(p["far"], p["mid"], 0.20), scale(p["far"], 0.8), 0.38, 0.68, "jungle", 0.08)
        art.light(layer, art.rim(mask, -0.003, 0.003, 0.6) * mask, p["glow"], 0.34)
        haze(art, layer, p["mist"], 0.18, HORIZON + 0.05)
        return layer
    if layer_key == "near_background":
        rng = art.rand("near jungle")
        image, pen = art.drawing()
        ground, _ = art.ridge("ground", 0.70, 0.016, cells=5.0, octaves=3)
        # Great trunks at each side, with vines that hang between them.
        for u, w in ((0.045, 0.030), (0.175, 0.018), (0.86, 0.024), (0.965, 0.034)):
            lean = rng.uniform(-0.02, 0.02)
            pen.poly([(u - w, 0.74), (u - w * 0.7 + lean, 0.0), (u + w * 0.7 + lean, 0.0), (u + w, 0.74)])
            for k in range(3):
                # a root that spreads at the foot
                side = rng.choice([-1, 1])
                pen.poly([(u + side * w * 0.6, 0.66), (u + side * (w + 0.03 + 0.012 * k), 0.74), (u + side * w * 0.2, 0.74)])
        for _ in range(9):
            u0, u1 = sorted((rng.uniform(0.0, 1.0), rng.uniform(0.0, 1.0)))
            sag = rng.uniform(0.08, 0.20)
            pen.line([(u0 + (u1 - u0) * i / 14.0, sag * 4.0 * (i / 14.0) * (1.0 - i / 14.0) + rng.uniform(0.0, 0.004)) for i in range(15)], 0.0026)
        # Palms and tree ferns across the view; the ferns are big and near.
        for _ in range(5):
            palm(pen, rng, rng.uniform(0.22, 0.80), 0.70, rng.uniform(0.20, 0.30), rng.uniform(-0.05, 0.05))
        for _ in range(11):
            _fern(pen, rng, rng.uniform(0.0, 1.0), 0.71, rng.uniform(0.06, 0.11))
        # Leaves that hang from the canopy over the view.
        canopy = smoothstep(0.50, 0.56, art.noise("canopy", cells=8.0, octaves=5) * smoothstep(0.30, 0.10, art.v))
        mask = np.maximum.reduce([ground, art.mask_of(image), canopy])
        layer = solid(art, mask, mix(p["near"], p["near_light"], 0.55), p["near"], 0.22, 0.72, "leaves", 0.12)
        art.light(layer, art.rim(mask, -0.003, 0.003, 0.4) * mask, p["glow"], 0.34)
        art.shade(layer, art.rim(mask, 0.005, -0.003, 1.2) * mask, 0.28)
        haze(art, layer, p["far"], 0.12, 0.73)
        return layer
    layer = art.blank()
    art.put(layer, shafts(art, "sun shafts", 6, 0.14, 0.0, 0.82, 0.05), p["glow"], 0.16)
    art.put(layer, fog(art, "ground mist", 0.69, 0.15), p["mist"], 0.34)
    vignette(art, layer, p["near"], 0.36)
    return layer


# ---------------------------------------------------------------------------
# The water: under the sea, by a drowned ruin
# ---------------------------------------------------------------------------

WATER = {
    "surface": (118, 212, 214),
    "top": (28, 118, 142),
    "mid": (12, 70, 106),
    "deep": (5, 26, 54),
    "ray": (190, 250, 240),
    "rock": (6, 30, 50),
    "rock_light": (26, 86, 108),
    "coral": (255, 130, 124),
    "kelp": (8, 54, 56),
}


def water(layer_key: str, art: Art) -> np.ndarray:
    p = WATER
    if layer_key == "sky":
        layer = art.opaque(art.ramp([(0.0, p["surface"]), (0.24, p["top"]), (0.52, p["mid"]), (0.80, p["deep"]), (1.0, p["deep"])]))
        art.light(layer, shafts(art, "sun rays", 8, 0.16, 0.0, 0.86, 0.04), p["ray"], 0.34)
        # The pattern the waves make on the light, near the surface.
        net = art.noise("caustics", cells=26.0, octaves=2)
        art.light(layer, smoothstep(0.08, 0.0, np.abs(net - 0.5)) * smoothstep(0.52, 0.22, art.v), p["ray"], 0.16)
        # A whale, a long way off.
        whale, pen = art.drawing()
        wu, wv = 0.30, 0.40
        pen.ellipse(wu, wv, 0.10, 0.028)
        pen.poly([(wu + 0.08, wv - 0.012), (wu + 0.16, wv - 0.004), (wu + 0.08, wv + 0.014)])
        pen.poly([(wu + 0.15, wv - 0.004), (wu + 0.19, wv - 0.03), (wu + 0.175, wv - 0.002), (wu + 0.19, wv + 0.022)])
        pen.poly([(wu - 0.02, wv + 0.02), (wu + 0.01, wv + 0.055), (wu + 0.025, wv + 0.02)])
        art.tint(layer, art.mask_of(whale, blur=1.6), mix(p["mid"], p["deep"], 0.5), 0.45)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        rng = art.rand("ruin")
        bed, line = art.ridge("far bed", HORIZON + 0.04, 0.035, cells=4.0, octaves=4)
        image, pen = art.drawing()
        # Columns of a temple, some of them broken, and an arch that still stands.
        for k in range(9):
            u = 0.08 + k * 0.105 + rng.uniform(-0.01, 0.01)
            top = HORIZON - rng.choice([0.22, 0.22, 0.12, 0.05, 0.22])
            pen.rect(u - 0.012, top, u + 0.012, 1.0)
            if top < HORIZON - 0.2:
                pen.rect(u - 0.019, top - 0.012, u + 0.019, top)
            else:
                pen.poly([(u - 0.012, top), (u + 0.012, top + 0.02), (u + 0.012, top + 0.03), (u - 0.012, top + 0.03)], value=0)
            for flute in (-0.005, 0.005):
                pen.rect(u + flute - 0.0008, top + 0.01, u + flute + 0.0008, HORIZON, value=190)
        pen.rect(0.06, HORIZON - 0.245, 0.31, HORIZON - 0.225)
        pen.poly([(0.06, HORIZON - 0.245), (0.31, HORIZON - 0.245), (0.185, HORIZON - 0.30)])
        mask = np.maximum(bed, art.mask_of(image))
        layer = solid(art, mask, p["rock_light"], p["rock"], 0.34, 0.70, "ruin stone", 0.10)
        art.light(layer, art.rim(mask, 0.0, 0.004, 0.6) * mask, p["ray"], 0.32)
        haze(art, layer, p["mid"], 0.50, HORIZON + 0.06)
        return layer
    if layer_key == "near_background":
        rng = art.rand("reef")
        bed, line = art.ridge("bed", 0.685, 0.035, cells=6.0, octaves=5, sharp=0.3)
        image, pen = art.drawing()
        coral, coral_pen = art.drawing()
        # Kelp: long ribbons that sway, with blades.
        for _ in range(22):
            u = rng.choice([rng.uniform(0.0, 0.3), rng.uniform(0.68, 1.0), rng.uniform(0.0, 1.0)])
            top = rng.uniform(0.26, 0.5)
            phase, sway = rng.uniform(0, 6.28), rng.uniform(0.008, 0.02)
            pts = []
            for k in range(25):
                v = 0.72 - (0.72 - top) * k / 24.0
                pts.append((u + math.sin(v * 26.0 + phase) * sway * (k / 24.0) ** 0.5, v))
            pen.line(pts, rng.uniform(0.003, 0.0055))
            for k in range(3, 25, 2):
                x, y = pts[k]
                side = 1 if k % 4 == 1 else -1
                pen.ellipse(x + side * 0.008, y - 0.008, 0.0085, 0.0038)
        # Coral: fans of branches.
        def branch(u: float, v: float, angle: float, length: float, depth: int) -> None:
            tip = polar(u, v, length, angle)
            coral_pen.line([(u, v), tip], 0.0022 + depth * 0.0012)
            if depth > 0:
                for turn in (-28.0, 24.0):
                    branch(tip[0], tip[1], angle + turn + rng.uniform(-8, 8), length * 0.72, depth - 1)

        for u in (0.36, 0.47, 0.60, 0.14, 0.86):
            v = float(line[int(u * art.n)]) + 0.005
            branch(u, v, -90.0 + rng.uniform(-10, 10), rng.uniform(0.024, 0.036), 3)
        # Rocks on the bed.
        for _ in range(8):
            u, r = rng.random(), rng.uniform(0.02, 0.05)
            pen.ellipse(u, 0.70, r, r * 0.6)
        mask = np.maximum(bed, art.mask_of(image))
        layer = solid(art, mask, mix(p["kelp"], p["rock_light"], 0.35), p["rock"], 0.26, 0.74, "reef", 0.10)
        art.put(layer, art.mask_of(coral), mix(p["coral"], p["mid"], 0.35))
        whole = np.maximum(mask, art.mask_of(coral))
        art.light(layer, art.rim(whole, 0.0, 0.004, 0.4) * whole, p["ray"], 0.38)
        haze(art, layer, p["deep"], 0.12, 0.74)
        return layer
    layer = art.blank()
    art.put(layer, shafts(art, "near rays", 4, 0.20, 0.0, 0.8, 0.06), p["ray"], 0.12)
    vignette(art, layer, p["deep"], 0.36)
    return layer


# ---------------------------------------------------------------------------
# The open sky: cloud and nothing else
# ---------------------------------------------------------------------------


def open_sky(layer_key: str, art: Art) -> np.ndarray:
    """The Mockingbird's air chase. The game scrolls this scene and draws it
    again mirrored at each seam, so it has no sun and no land: a thing that
    is a place would come round twice."""
    light, shadow = (252, 252, 255), (156, 184, 222)
    if layer_key == "sky":
        layer = art.opaque(art.ramp([(0.0, (60, 118, 200)), (0.40, (124, 178, 230)), (0.70, (200, 224, 244)), (1.0, (226, 238, 250))]))
        art.tint(layer, cloud_mask(art, "cirrus", 0.36, 0.14, cells=4.0, cover=0.45, soft=0.3, stretch=7.0), light, 0.45)
        art.grain(layer, "grain", 1.0)
        return layer
    if layer_key == "far_backplate":
        layer = cumulus(art, "far bank", 0.62, 0.16, 9.0, 0.60, light, shadow)
        art.tint(layer, np.ones((art.n, art.n), dtype=np.float32), (170, 204, 238), 0.34)
        return layer
    if layer_key == "near_background":
        layer = cumulus(art, "near bank", 0.70, 0.18, 6.0, 0.60, light, shadow)
        return art.over(cumulus(art, "high heaps", 0.40, 0.12, 7.0, 0.44, light, mix(shadow, light, 0.3)), layer)
    layer = art.blank()
    art.put(layer, cloud_mask(art, "streaks", 0.55, 0.3, cells=3.0, cover=0.42, soft=0.4, stretch=9.0), light, 0.34)
    return layer


# ---------------------------------------------------------------------------
# The starlight kingdom: Mary-O's land, in the colours of a magical girl
# ---------------------------------------------------------------------------

STARLIGHT = {
    "top": (116, 102, 196),
    "high": (190, 136, 214),
    "mid": (250, 176, 206),
    "glow": (255, 232, 196),
    "moon": (255, 248, 224),
    "halo": (255, 196, 226),
    "cloud": (255, 238, 246),
    "cloud_shade": (226, 170, 214),
    "far": (150, 200, 206),
    "hill": (120, 196, 176),
    "hill_light": (190, 236, 206),
    "near": (70, 96, 140),
    "near_light": (150, 170, 216),
    "castle": (214, 170, 222),
    "star": (255, 244, 190),
    "mist": (255, 214, 232),
}


def _sparkle(pen: Pen, u: float, v: float, r: float, value: int = 255) -> None:
    """A star of four points: the sparkle of a magic wand."""
    w = r * 0.22
    pen.poly([(u, v - r), (u + w, v - w), (u + r, v), (u + w, v + w), (u, v + r), (u - w, v + w), (u - r, v), (u - w, v - w)], value)


def _star(pen: Pen, u: float, v: float, r: float, value: int = 255) -> None:
    """A star of five round points."""
    pts = []
    for k in range(10):
        pts.append(polar(u, v, r if k % 2 == 0 else r * 0.5, -90.0 + k * 36.0))
    pen.poly(pts, value)


def _round_hill(pen: Pen, u: float, v: float, w: float, h: float) -> None:
    """A hill with a round top that stands on `v`: the hill of an old platform game."""
    pen.ellipse(u, v - h + w, w, w)
    pen.rect(u - w, v - h + w, u + w, v + 0.02)


def _castle(pen: Pen, u: float, v: float, s: float) -> None:
    """A castle of thin towers with pointed roofs, on `v`."""
    pen.rect(u - s * 0.50, v - s * 0.42, u + s * 0.50, v + 0.01)
    for k in range(6):
        x = u - s * 0.50 + k * s * 0.2
        pen.rect(x, v - s * 0.50, x + s * 0.1, v - s * 0.42)
    for du, w, h in ((-0.46, 0.11, 0.86), (0.46, 0.11, 0.86), (-0.20, 0.09, 1.10), (0.20, 0.09, 1.10), (0.0, 0.14, 1.42)):
        x = u + du * s
        pen.rect(x - w * s, v - h * s, x + w * s, v)
        pen.poly([(x - w * s * 1.5, v - h * s), (x + w * s * 1.5, v - h * s), (x, v - (h + 0.42) * s)])


def starlight(layer_key: str, art: Art) -> np.ndarray:
    p = STARLIGHT
    moon_at = (0.24, 0.36)
    if layer_key == "sky":
        horizon = mix(p["mid"], p["glow"], 0.7)
        layer = art.opaque(art.ramp([(0.0, p["top"]), (0.26, p["high"]), (0.44, p["mid"]), (HORIZON - 0.01, horizon), (0.70, p["far"]), (1.0, p["hill"])]))
        art.light(layer, art.spot(0.5, HORIZON, 0.6, 2.0, squash=2.2), p["glow"], 0.40)
        # A rainbow, pale, over the far land.
        cu, cv, r0 = 0.62, HORIZON + 0.16, 0.36
        bow_fade = smoothstep(HORIZON + 0.02, HORIZON - 0.10, art.v)
        for k, colour in enumerate(((255, 150, 170), (255, 200, 150), (255, 240, 170), (170, 236, 190), (160, 206, 255), (200, 170, 250))):
            bow, bow_pen = art.drawing()
            bow_pen.ring(cu, cv, r0 - k * 0.011, 0.011)
            art.tint(layer, art.mask_of(bow, blur=1.2) * bow_fade, colour, 0.42)
        # Stars that a wand made: small points, and a few of four rays.
        stars(art, layer, 300, p["star"], 0.42)
        image, pen = art.drawing()
        rng = art.rand("sparkles")
        for _ in range(34):
            u, v = rng.random(), rng.uniform(0.05, 0.46)
            _sparkle(pen, u, v, rng.uniform(0.006, 0.016) * (1.0 - v))
        sparkles = art.mask_of(image)
        art.light(layer, art.blur(sparkles, 3.0), p["halo"], 0.7)
        art.light(layer, sparkles, p["star"], 0.95)
        # The moon: a crescent with a soft ring of light.
        moon(art, layer, *moon_at, 0.050, p["moon"], p["halo"], crescent=0.62)
        # Clouds in heaps, pink below.
        for tag, v, half, cells, cover in (("high clouds", 0.33, 0.10, 3.4, 0.40), ("low clouds", 0.47, 0.08, 4.2, 0.46)):
            art.put(layer, *(lambda c: (c[:, :, 3], c[:, :, :3]))(cumulus(art, tag, v, half, cells, cover, p["cloud"], p["cloud_shade"])), 0.92)
        # A castle a long way off, on a far hill, in the colour of the air.
        far, far_pen = art.drawing()
        _round_hill(far_pen, 0.70, HORIZON + 0.03, 0.17, 0.13)
        _round_hill(far_pen, 0.36, HORIZON + 0.03, 0.22, 0.10)
        _round_hill(far_pen, 0.98, HORIZON + 0.03, 0.16, 0.09)
        _castle(far_pen, 0.70, HORIZON - 0.095, 0.085)
        art.tint(layer, art.mask_of(far, blur=0.5), mix(p["castle"], p["mid"], 0.35), 0.80)
        art.tint(layer, fog(art, "far mist", HORIZON + 0.03, 0.07), p["mist"], 0.55)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        rng = art.rand("far hills")
        image, pen = art.drawing()
        spots, spot_pen = art.drawing()
        for k in range(9):
            u = (k + rng.uniform(0.1, 0.9)) / 9.0
            w, h = rng.uniform(0.06, 0.11), rng.uniform(0.10, 0.20)
            _round_hill(pen, u, HORIZON + 0.09, w, h)
            # The marks on the face of a hill, as an old game drew them.
            for _ in range(3):
                su, sv = u + rng.uniform(-0.5, 0.5) * w, HORIZON + 0.09 - h + w * rng.uniform(0.5, 1.2)
                spot_pen.ellipse(su, sv, w * 0.09, w * 0.13)
        pen.rect(0.0, HORIZON + 0.08, 1.0, 1.0)
        mask = art.mask_of(image)
        layer = solid(art, mask, mix(p["hill_light"], p["mid"], 0.25), mix(p["hill"], p["far"], 0.3), 0.40, 0.70, "hills", 0.05)
        art.light(layer, art.rim(mask, 0.004, 0.006, 1.0) * mask, p["glow"], 0.45)
        art.tint(layer, art.mask_of(spots) * mask, p["hill"], 0.55)
        haze(art, layer, p["mist"], 0.22, HORIZON + 0.10)
        return layer
    if layer_key == "near_background":
        rng = art.rand("near garden")
        image, pen = art.drawing()
        ground, _ = art.ridge("ground", 0.71, 0.008, cells=4.0, octaves=2)
        lights, light_pen = art.drawing()
        # Round bushes of three lumps, and trees with a round crown.
        for k in range(8):
            u = (k + rng.uniform(0.1, 0.9)) / 8.0
            r = rng.uniform(0.022, 0.040)
            pen.ellipse(u - r * 1.1, 0.712 - r * 0.6, r * 0.8)
            pen.ellipse(u + r * 1.1, 0.712 - r * 0.6, r * 0.8)
            pen.ellipse(u, 0.712 - r * 1.0, r * 1.05)
        for u in (0.07, 0.31, 0.56, 0.83):
            u += rng.uniform(-0.03, 0.03)
            h = rng.uniform(0.12, 0.19)
            r = rng.uniform(0.034, 0.046)
            pen.rect(u - 0.006, 0.712 - h, u + 0.006, 0.72)
            pen.ellipse(u, 0.712 - h - r * 0.6, r)
            pen.ellipse(u - r * 0.62, 0.712 - h - r * 0.1, r * 0.62)
            pen.ellipse(u + r * 0.62, 0.712 - h - r * 0.1, r * 0.62)
        # Lamps with a star on top, between them.
        for u in (0.19, 0.44, 0.70, 0.94):
            top = 0.712 - 0.12
            pen.rect(u - 0.0028, top, u + 0.0028, 0.72)
            _star(pen, u, top - 0.012, 0.018)
            _star(light_pen, u, top - 0.012, 0.012)
        mask = np.maximum(ground, art.mask_of(image))
        layer = solid(art, mask, mix(p["near"], p["near_light"], 0.5), p["near"], 0.42, 0.74, "leaves", 0.06)
        art.light(layer, art.rim(mask, 0.003, 0.004, 0.5) * mask, p["halo"], 0.50)
        art.shade(layer, art.rim(mask, -0.004, -0.004, 1.2) * mask, 0.16)
        glow = art.mask_of(lights)
        art.light(layer, glow, p["star"], 0.9)
        art.glow(layer, art.blur(glow, 6.0), p["star"], 0.40)
        haze(art, layer, p["mist"], 0.14, 0.73)
        return layer
    layer = art.blank()
    image, pen = art.drawing()
    rng = art.rand("near sparkles")
    for _ in range(26):
        _sparkle(pen, rng.random(), rng.uniform(0.30, 0.70), rng.uniform(0.003, 0.007))
    sparkles = art.mask_of(image)
    art.put(layer, art.blur(sparkles, 2.5), p["halo"], 0.34)
    art.put(layer, sparkles, p["star"], 0.60)
    art.put(layer, fog(art, "ground mist", 0.70, 0.13), p["mist"], 0.30)
    vignette(art, layer, p["top"], 0.22)
    return layer


# ---------------------------------------------------------------------------
# The star dunes: the desert of Mary-O's second world, in the morning
# ---------------------------------------------------------------------------

STARDUNE = {
    "top": (104, 178, 214),
    "high": (166, 218, 216),
    "mid": (255, 226, 176),
    "glow": (255, 246, 214),
    "sun": (255, 252, 230),
    "halo": (255, 214, 150),
    "cloud": (255, 250, 240),
    "cloud_shade": (244, 196, 170),
    "far": (246, 198, 150),
    "hill": (232, 158, 112),
    "hill_light": (255, 224, 170),
    "near": (58, 112, 122),
    "near_light": (146, 198, 176),
    "pyramid": (236, 176, 150),
    "star": (255, 250, 206),
    "mist": (255, 232, 196),
}


def _pyramid(pen: Pen, u: float, v: float, half: float, h: float) -> None:
    """A pyramid in steps that stands on `v`, as an old platform game drew one."""
    steps = 6
    for k in range(steps):
        w = half * (1.0 - k / steps)
        pen.rect(u - w, v - h * (k + 1) / steps, u + w, v - h * k / steps + 0.001)


def _fat_palm(pen: Pen, rng, u: float, v: float, h: float, lean: float) -> None:
    """A palm in thick shapes that stands at `(u, v)`: a trunk that bends, and a
    head of fat leaves that hang. The trees of the first world are as thick."""
    top = (u + lean, v - h)
    pen.line([(u + lean * (i / 8.0) ** 1.6, v + 0.02 - (h + 0.02) * (i / 8.0)) for i in range(9)], 0.013)
    for k in range(7):
        angle = -205.0 + k * (230.0 / 6.0) + rng.uniform(-6.0, 6.0)
        length = rng.uniform(0.075, 0.095) * (h / 0.18) ** 0.5
        tip = polar(*top, length, angle)
        tip = (tip[0], tip[1] + length * 0.55)
        ctrl = polar(*top, length * 0.62, angle)
        ctrl = (ctrl[0], ctrl[1] - length * 0.30)
        for i in range(31):
            t = i / 30.0
            x = (1 - t) ** 2 * top[0] + 2 * (1 - t) * t * ctrl[0] + t * t * tip[0]
            y = (1 - t) ** 2 * top[1] + 2 * (1 - t) * t * ctrl[1] + t * t * tip[1]
            # Thin at the stem and at the tip, fat in the middle.
            pen.ellipse(x, y, 0.005 + 0.012 * math.sin(math.pi * (0.12 + 0.88 * t)))
    # The nuts under the leaves.
    for du in (-0.011, 0.0, 0.011):
        pen.ellipse(top[0] + du, top[1] + 0.012, 0.009)


def _cactus(pen: Pen, u: float, v: float, h: float) -> None:
    """A cactus with two arms: round ends, as a child draws it."""
    w = h * 0.13
    pen.rect(u - w, v - h + w, u + w, v + 0.01)
    pen.ellipse(u, v - h + w, w)
    for side, at, up in ((-1.0, 0.42, 0.30), (1.0, 0.56, 0.26)):
        x = u + side * w * 3.0
        pen.rect(min(u, x), v - h * at - w * 0.7, max(u, x), v - h * at + w * 0.7)
        pen.rect(x - w * 0.7, v - h * (at + up), x + w * 0.7, v - h * at + w * 0.7)
        pen.ellipse(x, v - h * (at + up), w * 0.7)


def stardune(layer_key: str, art: Art) -> np.ndarray:
    p = STARDUNE
    sun_at = (0.72, 0.41)
    if layer_key == "sky":
        horizon = mix(p["mid"], p["glow"], 0.6)
        layer = art.opaque(art.ramp([(0.0, p["top"]), (0.28, p["high"]), (0.47, p["mid"]), (HORIZON - 0.01, horizon), (0.70, p["far"]), (1.0, p["hill"])]))
        art.light(layer, art.spot(sun_at[0], HORIZON, 0.6, 2.0, squash=2.2), p["glow"], 0.45)
        # The last stars of the night, high up: a few of four rays.
        image, pen = art.drawing()
        rng = art.rand("sparkles")
        for _ in range(16):
            u, v = rng.random(), rng.uniform(0.04, 0.30)
            _sparkle(pen, u, v, rng.uniform(0.005, 0.011) * (1.0 - v))
        sparkles = art.mask_of(image)
        art.light(layer, art.blur(sparkles, 3.0), p["glow"], 0.5)
        art.light(layer, sparkles, p["star"], 0.8)
        # The sun: a whole disc, low, with a wide ring of light. The moon of
        # the first world is a crescent on the other side of the sky.
        art.light(layer, art.spot(*sun_at, 0.34, 2.0), p["halo"], 0.50)
        art.light(layer, art.spot(*sun_at, 0.13, 1.6), p["glow"], 0.75)
        disc, disc_pen = art.drawing()
        disc_pen.ellipse(*sun_at, 0.056)
        art.put(layer, art.mask_of(disc, blur=0.6), p["sun"])
        # Thin clouds, in two lines.
        for tag, v, half, cells, cover in (("high clouds", 0.30, 0.05, 3.0, 0.30), ("low clouds", 0.49, 0.04, 4.6, 0.34)):
            art.put(layer, *(lambda c: (c[:, :, 3], c[:, :, :3]))(cumulus(art, tag, v, half, cells, cover, p["cloud"], p["cloud_shade"])), 0.86)
        # Pyramids a long way off, in the colour of the air. The tallest has a star on it.
        far, far_pen = art.drawing()
        _pyramid(far_pen, 0.30, HORIZON + 0.03, 0.13, 0.15)
        _pyramid(far_pen, 0.46, HORIZON + 0.03, 0.08, 0.09)
        _pyramid(far_pen, 0.93, HORIZON + 0.03, 0.10, 0.11)
        _star(far_pen, 0.30, HORIZON + 0.03 - 0.15 - 0.016, 0.018)
        art.tint(layer, art.mask_of(far, blur=0.5), mix(p["pyramid"], p["mid"], 0.40), 0.82)
        art.tint(layer, fog(art, "far mist", HORIZON + 0.03, 0.07), p["mist"], 0.60)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        # Two lines of dunes: a far one in the light, and one in front of it.
        back, _ = art.ridge("far dunes", HORIZON + 0.07, 0.035, cells=3.0, octaves=2)
        front, front_line = art.ridge("mid dunes", HORIZON + 0.12, 0.030, cells=4.0, octaves=2)
        layer = solid(art, back, mix(p["hill_light"], p["mid"], 0.15), mix(p["hill"], p["far"], 0.30), 0.60, 0.74, "sand", 0.04)
        art.light(layer, art.rim(back, 0.004, 0.006, 1.0) * back, p["glow"], 0.50)
        art.put(layer, front, solid(art, front, mix(p["hill_light"], p["hill"], 0.40), p["hill"], 0.66, 0.78, "sand", 0.05)[:, :, :3])
        art.light(layer, art.rim(front, 0.004, 0.006, 1.0) * front, p["glow"], 0.42)
        # The marks of the wind on the near dunes: short lines that go with the slope.
        marks, mark_pen = art.drawing()
        rng = art.rand("ripples")
        for _ in range(46):
            u = rng.random()
            v = float(front_line[min(art.n - 1, int(u * art.n))]) + rng.uniform(0.012, 0.085)
            w = rng.uniform(0.012, 0.030)
            mark_pen.line([(u - w, v + 0.002), (u, v - 0.002), (u + w, v + 0.002)], 0.0016)
        art.tint(layer, art.mask_of(marks, blur=0.4) * front, p["hill"], 0.42)
        haze(art, layer, p["mist"], 0.12, HORIZON + 0.12)
        return layer
    if layer_key == "near_background":
        rng = art.rand("near oasis")
        image, pen = art.drawing()
        ground, _ = art.ridge("ground", 0.71, 0.010, cells=3.0, octaves=2)
        for u in (0.09, 0.36, 0.63, 0.88):
            u += rng.uniform(-0.03, 0.03)
            _fat_palm(pen, rng, u, 0.715, rng.uniform(0.15, 0.21), rng.uniform(-0.035, 0.035))
        for u in (0.22, 0.50, 0.76):
            _cactus(pen, u + rng.uniform(-0.03, 0.03), 0.715, rng.uniform(0.060, 0.090))
        # Round stones, low, between them.
        for k in range(6):
            u = (k + rng.uniform(0.1, 0.9)) / 6.0
            r = rng.uniform(0.010, 0.018)
            pen.ellipse(u, 0.715 - r * 0.5, r * 1.4, r)
        mask = np.maximum(ground, art.mask_of(image))
        layer = solid(art, mask, mix(p["near"], p["near_light"], 0.55), p["near"], 0.44, 0.74, "leaves", 0.06)
        # The sun is on the side of the sun: a warm edge to the right of each thing.
        art.light(layer, art.rim(mask, -0.004, 0.003, 0.5) * mask, p["halo"], 0.55)
        art.shade(layer, art.rim(mask, 0.004, -0.004, 1.2) * mask, 0.14)
        haze(art, layer, p["mist"], 0.16, 0.73)
        return layer
    layer = art.blank()
    image, pen = art.drawing()
    rng = art.rand("near sparkles")
    for _ in range(18):
        _sparkle(pen, rng.random(), rng.uniform(0.32, 0.70), rng.uniform(0.003, 0.006))
    sparkles = art.mask_of(image)
    art.put(layer, art.blur(sparkles, 2.5), p["halo"], 0.30)
    art.put(layer, sparkles, p["star"], 0.55)
    # Sand that the wind lifts, low over the ground.
    art.put(layer, fog(art, "ground sand", 0.71, 0.11, cells=3.0), p["mist"], 0.34)
    vignette(art, layer, p["hill"], 0.16)
    return layer


# ---------------------------------------------------------------------------
# The starless deep: under Mary-O's land, a dark magical girl's cavern
# ---------------------------------------------------------------------------

STARLESS = {
    "black": (7, 4, 16),
    "wall": (30, 18, 58),
    "air": (70, 34, 104),
    "glow": (255, 86, 170),
    "moon": (255, 150, 200),
    "rift": (112, 30, 104),
    "glass": (120, 220, 230),
    "gold": (255, 206, 130),
    "rock": (13, 8, 28),
    "rock_light": (74, 50, 122),
    "mist": (150, 50, 130),
}


def _gear(pen: Pen, u: float, v: float, r: float, teeth: int, turn: float = 0.0) -> None:
    """A clock wheel: a ring with teeth and spokes."""
    pen.ring(u, v, r, r * 0.16)
    pen.ring(u, v, r * 0.24, r * 0.12)
    for k in range(teeth):
        a = turn + 360.0 * k / teeth
        pen.line([polar(u, v, r * 1.0, a), polar(u, v, r * 1.16, a)], r * 0.14)
    for k in range(4):
        a = turn + 45.0 + 90.0 * k
        pen.line([polar(u, v, r * 0.24, a), polar(u, v, r * 0.94, a)], r * 0.07)


def _thorn_vine(pen: Pen, rng, pts: list, width: float) -> None:
    """A vine through `pts`, with a thorn each way along it."""
    pen.line(pts, width)
    for k in range(1, len(pts) - 1):
        (x0, y0), (x1, y1) = pts[k - 1], pts[k + 1]
        d = math.hypot(x1 - x0, y1 - y0) or 1.0
        nx, ny = -(y1 - y0) / d, (x1 - x0) / d
        side = 1.0 if k % 2 else -1.0
        x, y = pts[k]
        reach = width * rng.uniform(3.0, 5.0)
        pen.poly([(x - (x1 - x0) / d * width, y - (y1 - y0) / d * width), (x + (x1 - x0) / d * width, y + (y1 - y0) / d * width),
                  (x + nx * side * reach, y + ny * side * reach)])


def _arch_row(pen: Pen, v_top: float, v_foot: float, count: int, pier: float) -> None:
    """A row of pointed arches: the piers and the heads between them."""
    step = 1.0 / count
    pen.rect(0.0, v_top - 0.02, 1.0, v_top + 0.012)
    for k in range(count + 1):
        u = k * step
        pen.rect(u - pier, v_top, u + pier, v_foot)
        # the head of the arch: two bows that meet in a point
        for side in (-1.0, 1.0):
            pen.poly([(u + side * pier, v_top + 0.012), (u + side * step * 0.5, v_top + 0.012), (u + side * pier, v_top + step * 0.55)])


def starless(layer_key: str, art: Art) -> np.ndarray:
    p = STARLESS
    moon_at = (0.36, 0.42)
    if layer_key == "sky":
        layer = art.opaque(art.ramp([(0.0, p["black"]), (0.30, p["wall"]), (0.52, p["air"]), (0.78, p["wall"]), (1.0, p["black"])]))
        strata = art.noise("strata", cells=5.0, octaves=5, stretch=4.0)
        art.shade(layer, smoothstep(0.40, 0.76, strata), 0.34)
        # A rift in the far wall, and in it a moon that is eaten to a ring.
        rift, rift_pen = art.drawing()
        rift_pen.poly([(moon_at[0] - 0.015, 0.22), (moon_at[0] + 0.035, 0.31), (moon_at[0] + 0.105, moon_at[1]), (moon_at[0] + 0.04, 0.54),
                       (moon_at[0] + 0.012, 0.66), (moon_at[0] - 0.035, 0.55), (moon_at[0] - 0.11, moon_at[1] + 0.015), (moon_at[0] - 0.04, 0.32)])
        opening = art.mask_of(rift, blur=1.6)
        art.tint(layer, opening, p["rift"], 0.70)
        art.light(layer, art.mask_of(rift, blur=22.0), p["glow"], 0.26)
        ring, ring_pen = art.drawing()
        ring_pen.ellipse(*moon_at, 0.050)
        ring_pen.ellipse(moon_at[0] + 0.005, moon_at[1] - 0.003, 0.042, value=0)
        art.light(layer, art.mask_of(ring, blur=5.0) * opening, p["glow"], 0.9)
        art.light(layer, art.mask_of(ring) * opening, p["moon"], 1.0)
        # Wheels of a great clock, far back in the dark, that do not turn.
        wheels, wheel_pen = art.drawing()
        _gear(wheel_pen, 0.78, 0.40, 0.12, 14, 8.0)
        _gear(wheel_pen, 0.905, 0.52, 0.065, 10, 20.0)
        _gear(wheel_pen, 0.10, 0.50, 0.085, 12, 0.0)
        art.tint(layer, art.mask_of(wheels, blur=0.8), mix(p["rock_light"], p["air"], 0.4), 0.50)
        # A window of coloured glass, lit from behind.
        glass, glass_pen = art.drawing()
        cu, cv, r = 0.66, 0.565, 0.034
        for k in range(8):
            glass_pen.poly([(cu, cv), polar(cu, cv, r, k * 45.0 + 4.0), polar(cu, cv, r, k * 45.0 + 41.0)], 150 if k % 2 else 255)
        art.light(layer, art.mask_of(glass, blur=7.0), p["glass"], 0.30)
        art.light(layer, art.mask_of(glass, blur=0.5), p["glass"], 0.42)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        rng = art.rand("far deep")
        floor, _ = art.ridge("far floor", HORIZON + 0.06, 0.05, cells=9.0, octaves=4, sharp=0.8)
        roof, _ = art.ridge("far roof", 0.30, -0.08, cells=10.0, octaves=4, sharp=0.9)
        image, pen = art.drawing()
        # A viaduct of pointed arches across the cavern, broken at one end.
        _arch_row(pen, 0.43, 0.72, 7, 0.012)
        pen.rect(0.86, 0.38, 1.0, 0.75, value=0)
        # Chains from the roof, each with a moon on its end.
        charms = []
        for k in range(6):
            u = (k + rng.uniform(0.2, 0.8)) / 6.0
            end = rng.uniform(0.40, 0.52)
            pen.line([(u, 0.0), (u, end)], 0.0016)
            pen.ellipse(u, end + 0.012, 0.012)
            pen.ellipse(u + 0.006, end + 0.009, 0.010, value=0)
            charms.append((u - 0.004, end + 0.014, 0.0022))
        mask = np.maximum.reduce([floor, 1.0 - roof, art.mask_of(image)])
        layer = solid(art, mask, mix(p["rock_light"], p["wall"], 0.5), p["rock"], 0.30, 0.72, "far rock", 0.10)
        art.light(layer, art.rim(mask, -0.004, 0.002, 0.6) * mask, p["glow"], 0.26)
        lamps(art, layer, charms, p["glow"], halo=4.0, strength=0.7)
        haze(art, layer, p["air"], 0.26, HORIZON + 0.06)
        return layer
    if layer_key == "near_background":
        rng = art.rand("near deep")
        floor, _ = art.ridge("floor", 0.70, 0.035, cells=8.0, octaves=5, sharp=0.8)
        roof, _ = art.ridge("roof", 0.25, -0.10, cells=8.0, octaves=5, sharp=0.9)
        image, pen = art.drawing()
        facets, facet_pen = art.drawing()
        # Spires of black glass that grow from the floor and the roof.
        for u, v, size, up in ((0.10, 0.70, 0.20, -90.0), (0.47, 0.71, 0.13, -90.0), (0.88, 0.70, 0.22, -90.0), (0.30, 0.25, 0.12, 90.0), (0.70, 0.24, 0.15, 90.0)):
            crystal_cluster(pen, facet_pen, rng, u, v, size, count=6, up=up, spread=30.0)
        # Vines of thorns that hang in bows from the roof.
        for _ in range(5):
            u0 = rng.uniform(0.0, 0.8)
            u1 = u0 + rng.uniform(0.15, 0.32)
            sag = rng.uniform(0.10, 0.20)
            pts = [(u0 + (u1 - u0) * i / 16.0, 0.20 + sag * 4.0 * (i / 16.0) * (1.0 - i / 16.0)) for i in range(17)]
            _thorn_vine(pen, rng, pts, 0.0028)
        # Candles on the floor.
        flames = []
        for u in (0.21, 0.245, 0.60, 0.635, 0.665):
            h = rng.uniform(0.018, 0.034)
            pen.rect(u - 0.0035, 0.705 - h, u + 0.0035, 0.71)
            flames.append((u, 0.705 - h - 0.006, 0.0036))
        mask = np.maximum.reduce([floor, 1.0 - roof, art.mask_of(image)])
        layer = solid(art, mask, mix(p["rock"], p["rock_light"], 0.42), p["rock"], 0.24, 0.74, "rock", 0.10)
        art.light(layer, art.mask_of(facets) * mask, p["glow"], 0.20)
        art.light(layer, art.rim(mask, -0.003, 0.003, 0.4) * mask, p["glow"], 0.30)
        art.shade(layer, art.rim(mask, 0.005, -0.003, 1.2) * mask, 0.30)
        lamps(art, layer, flames, p["gold"], halo=5.0, strength=0.9)
        haze(art, layer, p["wall"], 0.12, 0.73)
        return layer
    layer = art.blank()
    art.put(layer, fog(art, "ground mist", 0.70, 0.15), p["mist"], 0.34)
    art.put(layer, fog(art, "roof dark", 0.26, 0.14), p["black"], 0.30)
    vignette(art, layer, p["black"], 0.46)
    return layer


# ---------------------------------------------------------------------------
# The void castle: Mary-O's castle, with fire under it, that the void eats
# ---------------------------------------------------------------------------

VOID_CASTLE = {
    "black": (13, 5, 9),
    "wall": (55, 22, 37),
    "wall_light": (128, 61, 64),
    "air": (111, 38, 39),
    "fire": (244, 91, 39),
    "fire_hot": (241, 179, 100),
    "pink": (197, 101, 145),
    "gold": (214, 165, 93),
    "teal": (94, 163, 166),
    "banner": (132, 27, 50),
    "banner_dark": (77, 14, 34),
    "void": (4, 4, 4),
    "void_edge": (168, 168, 168),
}


def _turned(pts: list, cu: float, cv: float, degrees: float, s: float = 1.0) -> list:
    """`pts` (about the origin) made `s` times larger, turned by `degrees` and
    moved to `(cu, cv)`."""
    a = math.radians(degrees)
    c, d = math.cos(a), math.sin(a)
    return [(cu + (x * c - y * d) * s, cv + (x * d + y * c) * s) for x, y in pts]


def _lancet(u: float, top: float, bottom: float, half: float) -> list:
    """Profile of a pointed masonry arch, with curved sides, in panel units."""
    spring = top + min((bottom - top) * 0.48, half * 1.55)
    left = bezier((u - half, spring), (u - half, top + half * 0.42),
                  (u - half * 0.45, top + half * 0.30), (u, top), n=12)
    right = [(2 * u - x, y) for x, y in reversed(left)]
    return [(u - half, bottom), *left, *right[1:], (u + half, bottom)]


def _arch_frame(pen: Pen, u: float, top: float, bottom: float, half: float,
                thickness: float) -> None:
    pen.poly(_lancet(u, top, bottom, half))
    pen.poly(_lancet(u, top + thickness * 1.6, bottom, half - thickness), 0)


def _fracture_growth(pen: Pen, rng, u: float, v: float, length: float,
                     width: float, angle: float = 90.0) -> None:
    """A connected, branching area of missing material, not independent kites.

    Draw the trunk and the two subsidiary tongues as one silhouette. The
    lateral displacement of each joint is shared by its adjoining segments.
    """
    knots = [(0.0, 0.0), (-0.13, 0.18), (0.09, 0.36), (-0.10, 0.58),
             (0.15, 0.76), (rng.uniform(-0.16, 0.16), 1.0)]
    half = (1.0, 0.82, 0.57, 0.43, 0.22, 0.0)
    sides = [[(width * (x + sign * w), length * y) for (x, y), w in zip(knots, half)]
             for sign in (-1.0, 1.0)]
    # Local +y points down; rotate to the requested direction.
    pen.poly(_turned(sides[0] + sides[1][::-1], u, v, angle - 90.0))
    for j, side in ((1, -1.0), (2, 1.0), (3, -1.0)):
        x, y = knots[j]
        start = (width * x, length * y)
        elbow = (width * (x + side * rng.uniform(0.9, 1.5)), length * (y + 0.08))
        tip = (width * (x + side * rng.uniform(1.35, 2.25)), length * (y + 0.25))
        branch = [start, (elbow[0], elbow[1] - length * 0.035), tip,
                  (elbow[0] - side * width * 0.26, elbow[1] + length * 0.065),
                  (start[0], start[1] + length * 0.065)]
        pen.poly(_turned(branch, u, v, angle - 90.0))


def _shard(pen: Pen, rng, u: float, v: float, size: float, up: float) -> None:
    """A detached fragment of a fracture, with an irregular broken profile."""
    w = size * rng.uniform(0.10, 0.25)
    pts = [(0, 0), (-w, size * 0.30), (-w * 0.65, size * 0.68),
           (w * 0.10, size), (w * 0.42, size * 0.60), (w, size * 0.23)]
    pen.poly(_turned(pts, u, v, up - 90 + rng.uniform(-15, 15)))


def _void(art: Art, layer: np.ndarray, image, p: dict, edge: float = 0.0015) -> np.ndarray:
    """Paint an absence of material: black, edged by a dim neutral fracture.
    The mask comes back so the underlying architecture can be cut away."""
    body = art.mask_of(image)
    grown = np.clip(art.blur(body, edge * 1000.0) * 2.6, 0.0, 1.0)
    art.put(layer, grown, p["void_edge"])
    art.put(layer, body, p["void"])
    return body


def _banner(pen: Pen, u: float, v0: float, v1: float, half: float) -> None:
    """Hanging cloth with bowed sides and two tapered tails."""
    left = bezier((u - half, v0), (u - half * 0.78, v0 + (v1 - v0) * 0.3),
                  (u - half * 1.05, v1 - half), (u - half * 0.84, v1), n=16)
    right = [(2 * u - x, y) for x, y in reversed(left)]
    pen.poly([*left, (u, v1 - half * 1.08), *right])


def _star(pen: Pen, u: float, v: float, r: float, value: int = 255) -> None:
    pen.poly([polar(u, v, r if k % 2 == 0 else r * 0.44, -90.0 + k * 36.0) for k in range(10)], value)


def _masonry(art: Art, layer: np.ndarray, body: np.ndarray, tag: str,
             top: float, bottom: float, course: float, brick: float,
             colour, strength: float = 0.32) -> None:
    """Staggered joints clipped to the stone, so they never cross an opening."""
    rng = art.rand(tag)
    joints, pen = art.drawing()
    for row in range(math.ceil((bottom - top) / course)):
        y = top + row * course
        pen.line([(0, y), (1, y)], 0.0009)
        for col in range(-1, math.ceil(1.0 / brick) + 1):
            u = (col + 0.5 * (row % 2)) * brick + rng.uniform(-0.003, 0.003)
            pen.line([(u, y), (u, min(y + course, bottom))], 0.0009)
    art.put(layer, art.mask_of(joints) * body, colour, strength)


def void_castle(layer_key: str, art: Art) -> np.ndarray:
    p = VOID_CASTLE
    rose_at = (0.382, 0.435)
    if layer_key == "sky":
        # The fire still warms the distant masonry, but its glass and lamps
        # are no longer the brightest things on the screen.
        layer = art.opaque(art.ramp([(0.0, p["black"]), (0.28, p["wall"]),
            (0.62, mix(p["wall"], p["air"], 0.50)), (0.79, p["air"]),
            (0.96, mix(p["air"], p["fire"], 0.55)), (1.0, p["fire"])]))
        art.shade(layer, smoothstep(0.35, 0.8, art.noise("stone", cells=5, octaves=4)), 0.17)
        _masonry(art, layer, np.ones_like(art.u), "far joints", 0.05, 0.88, 0.037, 0.075, p["black"], 0.32)
        # Recessed rose window, with curved petal tracery and the castle's
        # original star emblem. The separate lancet windows share its glass.
        dark, dark_pen = art.drawing()
        frame, frame_pen = art.drawing()
        r = 0.124
        dark_pen.ellipse(*rose_at, r * 1.14)
        frame_pen.ring(*rose_at, r * 1.13, r * 0.07)
        frame_pen.ring(*rose_at, r * 0.98, r * 0.028)
        frame_pen.ring(*rose_at, r * 0.30, r * 0.043)
        glass = {key: art.drawing() for key in ("pink", "gold", "teal")}
        order = ("pink", "gold", "teal", "gold")
        for k in range(12):
            angle = k * 30.0 - 90.0
            a, b = angle - 13.0, angle + 13.0
            base = polar(*rose_at, r * 0.32, angle)
            tip = polar(*rose_at, r * 0.94, angle)
            left = bezier(base, polar(*rose_at, r * 0.57, a),
                          polar(*rose_at, r * 0.91, a), tip, n=14)
            right = bezier(tip, polar(*rose_at, r * 0.91, b),
                           polar(*rose_at, r * 0.57, b), base, n=14)
            _, pen = glass[order[k % len(order)]]
            pen.poly(left + right)
            frame_pen.line([base, tip], 0.0016)
        hub, hub_pen = art.drawing()
        _star(hub_pen, *rose_at, r * 0.25)
        for u, key in ((0.125, "teal"), (0.625, "pink"), (0.875, "gold")):
            dark_pen.poly(_lancet(u, 0.29, 0.637, 0.034))
            _, pen = glass[key]
            pen.poly(_lancet(u, 0.31, 0.621, 0.027))
            _arch_frame(frame_pen, u, 0.29, 0.637, 0.034, 0.004)
            frame_pen.line([(u, 0.325), (u, 0.622)], 0.0030)
            for v in (0.405, 0.49, 0.565):
                frame_pen.line([(u - 0.027, v), (u, v + 0.014), (u + 0.027, v)], 0.0020)
            frame_pen.rect(u - 0.039, 0.625, u + 0.039, 0.637)
        art.put(layer, art.mask_of(dark), p["black"])
        for key, (image, _) in glass.items():
            mask = art.mask_of(image)
            art.light(layer, art.blur(mask, 12.0), p[key], 0.14)
            # Glass is darker towards the floor, with thin leadwork above it.
            art.put(layer, mask, art.ramp([(0.26, p[key]), (0.70, scale(p[key], 0.62))]), 0.86)
        art.put(layer, art.mask_of(hub), mix(p["gold"], (235, 219, 185), 0.28))
        art.put(layer, art.mask_of(frame), mix(p["black"], p["wall_light"], 0.27))
        absent, pen = art.drawing()
        rng = art.rand("sky fracture")
        _fracture_growth(pen, rng, 0.47, 0.05, 0.42, 0.070, 101)
        _fracture_growth(pen, rng, 0.41, 0.12, 0.27, 0.026, 129)
        for u, v, s, turn in ((0.448, 0.48, 0.035, 115), (0.306, 0.36, 0.028, 127)):
            _shard(pen, rng, u, v, s, turn)
        _void(art, layer, absent, {**p, "void_edge": (90, 90, 90)}, 0.0016)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        # Arcade aligned to the window bays. Curved vaults have a nested
        # stone moulding, rather than flat triangular heads.
        body, pen = art.drawing()
        mould, mould_pen = art.drawing()
        pen.rect(0, 0, 1, 0.23)
        for k in range(4):
            u = (k + 0.5) / 4
            pen.rect(u - 0.125, 0.23, u + 0.125, 0.735)
            pen.poly(_lancet(u, 0.258, 0.735, 0.107), 0)
            _arch_frame(mould_pen, u, 0.249, 0.735, 0.116, 0.005)
        pen.rect(0, 0.735, 1, 1)
        mask = art.mask_of(body)
        layer = solid(art, mask, mix(p["wall"], p["black"], 0.43), p["wall_light"], 0.23, 0.88, "vault stone", 0.07)
        _masonry(art, layer, mask, "arcade joints", 0.20, 0.9, 0.035, 0.055, p["black"], 0.32)
        art.put(layer, art.mask_of(mould), mix(p["wall_light"], p["black"], 0.38))
        art.light(layer, art.rim(mask, 0, -0.003, 0.5) * mask, p["fire"], 0.26)
        # Small hanging censers, with linked chains and curved bowls.
        fixtures, fix_pen = art.drawing()
        flame, flame_pen = art.drawing()
        for u, end in ((0.245, 0.52), (0.505, 0.49), (0.747, 0.56)):
            for k in range(int((end - 0.236) / 0.012)):
                fix_pen.ellipse(u, 0.236 + k * 0.012, 0.0021, 0.0040)
                fix_pen.ellipse(u, 0.236 + k * 0.012, 0.0009, 0.0027, value=0)
            bowl = bezier((u - 0.014, end), (u - 0.01, end + 0.020),
                          (u + 0.01, end + 0.020), (u + 0.014, end), n=16)
            fix_pen.poly(bowl + [(u + 0.014, end - 0.003), (u - 0.014, end - 0.003)])
            flame_pen.poly([(u - 0.006, end - 0.004), (u - 0.003, end - 0.016),
                            (u + 0.002, end - 0.025), (u + 0.006, end - 0.012), (u + 0.005, end - 0.004)])
        art.put(layer, art.mask_of(fixtures), mix(p["wall_light"], p["gold"], 0.28))
        flames = art.mask_of(flame)
        art.glow(layer, art.blur(flames, 12), p["fire"], 0.35)
        art.put(layer, flames, p["fire_hot"], 0.87)
        absent, pen = art.drawing()
        rng = art.rand("far fracture")
        for u, v, ln, w, angle in ((0.08, 0.10, 0.26, 0.042, 84),
                                   (0.53, 0.10, 0.25, 0.033, 111),
                                   (0.93, 0.16, 0.21, 0.031, 72)):
            _fracture_growth(pen, rng, u, v, ln, w, angle)
        _void(art, layer, absent, {**p, "void_edge": (115, 115, 115)})
        haze(art, layer, p["air"], 0.12, 0.76)
        return layer
    if layer_key == "near_background":
        body, pen = art.drawing()
        ribs, rib_pen = art.drawing()
        # Wide bays leave the rose visible. Ribbed columns have real capitals
        # and stepped plinths, with a pointed arch spanning the central bay.
        columns = (0.09, 0.72, 0.96)
        for u in columns:
            pen.poly([(u - 0.039, 0.18), (u + 0.039, 0.18), (u + 0.028, 0.25),
                      (u + 0.028, 0.70), (u + 0.047, 0.733), (u + 0.047, 0.78),
                      (u - 0.047, 0.78), (u - 0.047, 0.733), (u - 0.028, 0.70), (u - 0.028, 0.25)])
            for y, wide in ((0.19, 0.043), (0.222, 0.035), (0.703, 0.036), (0.743, 0.048)):
                rib_pen.rect(u - wide, y, u + wide, y + 0.009)
            for dx in (-0.017, 0, 0.017):
                rib_pen.line([(u + dx, 0.258), (u + dx, 0.697)], 0.0030)
        for a, b in zip(columns, columns[1:]):
            _arch_frame(pen, (a + b) / 2, 0.045, 0.24, (b - a) * 0.50, 0.020)
        pen.rect(0, 0, 1, 0.095)
        # Broken parapet below the play band, including stepped merlons.
        pen.rect(0, 0.778, 1, 1)
        for k in range(19):
            u = k / 18.0
            if k in (5, 6, 12):
                pen.poly([(u - 0.019, 0.78), (u - 0.014, 0.755), (u + 0.003, 0.766), (u + 0.018, 0.78)])
            else:
                pen.rect(u - 0.017, 0.745, u + 0.017, 0.78)
        mask = art.mask_of(body)
        layer = solid(art, mask, mix(p["wall"], p["black"], 0.65), mix(p["wall"], p["wall_light"], 0.45), 0.20, 0.85, "near stone", 0.055)
        _masonry(art, layer, mask, "near joints", 0.08, 0.98, 0.052, 0.092, p["black"], 0.31)
        art.put(layer, art.mask_of(ribs) * mask, mix(p["black"], p["wall_light"], 0.37), 0.85)
        art.light(layer, art.rim(mask, 0, -0.004, 0.4) * mask, p["fire"], 0.35)
        # Keep the heraldry, but shade its cloth and reserve the middle of
        # the frame for the game. The shorter middle pennant is torn away.
        cloth, cloth_pen = art.drawing()
        border, border_pen = art.drawing()
        marks, mark_pen = art.drawing()
        folds, folds_pen = art.drawing()
        for u, v1, half in ((0.205, 0.455, 0.038), (0.58, 0.39, 0.031), (0.86, 0.49, 0.030)):
            _banner(cloth_pen, u, 0.18, v1, half)
            _banner(border_pen, u, 0.185, v1 - 0.009, half * 0.87)
            _star(mark_pen, u, 0.18 + (v1 - 0.18) * 0.36, half * 0.52)
            for dx in (-0.4, 0.35):
                folds_pen.line(bezier((u + dx * half, 0.18), (u + (dx + 0.13) * half, 0.26),
                                      (u + (dx - 0.1) * half, v1 - 0.04), (u + dx * half, v1), n=16), 0.004)
        cm = art.mask_of(cloth)
        art.put(layer, cm, p["banner_dark"])
        art.put(layer, art.mask_of(border) * cm, p["banner"])
        art.put(layer, cm * art.rim(cm, 0.0025, 0), scale(p["gold"], 0.76), 0.8)
        art.put(layer, cm * art.rim(cm, -0.0025, 0), scale(p["gold"], 0.76), 0.8)
        art.shade(layer, art.mask_of(folds, blur=1.4) * cm, 0.38)
        art.put(layer, art.mask_of(marks) * cm, scale(p["gold"], 0.84))
        absent, pen = art.drawing()
        rng = art.rand("near fracture")
        _fracture_growth(pen, rng, 0.71, 0.10, 0.38, 0.058, 93)
        _fracture_growth(pen, rng, 0.594, 0.315, 0.10, 0.021, 75)
        _fracture_growth(pen, rng, 0.11, 0.20, 0.22, 0.032, 105)
        for u, v, s, turn in ((0.736, 0.51, 0.026, 98), (0.671, 0.46, 0.022, 127), (0.58, 0.428, 0.018, 85)):
            _shard(pen, rng, u, v, s, turn)
        _void(art, layer, absent, p, 0.00125)
        haze(art, layer, p["wall"], 0.10, 0.78)
        return layer
    layer = art.blank()
    art.put(layer, fog(art, "heat", 0.80, 0.15), p["fire"], 0.17)
    art.put(layer, fog(art, "vault dark", 0.21, 0.14), p["black"], 0.28)
    vignette(art, layer, p["black"], 0.32)
    return layer


# ---------------------------------------------------------------------------
# The void: the dungeon of Mary-O's land that the void ate
# ---------------------------------------------------------------------------

# A distant contour is grey, not the white edge of a playable creature.
# The palette is achromatic, including the air and interior surface tones.
VOID = {
    "black": (3, 3, 3),
    "space": (17, 17, 17),
    "body": (6, 6, 6),
    "far_edge": (105, 105, 105),
    "near_edge": (144, 144, 144),
    "speck": (143, 143, 143),
    "mist": (38, 38, 38),
}


def _dead_star(pen: Pen, crack_pen: Pen, u: float, v: float, r: float, turn: float, crack: float) -> None:
    """An extinguished star, fractured all the way across its body."""
    pen.poly([polar(u, v, r if k % 2 == 0 else r * 0.44, -90 + turn + k * 36) for k in range(10)])
    # A fault with a small offset, rather than a line through the centre.
    a = polar(u, v, r * 1.15, crack)
    b = polar(u, v, r * 1.15, crack + 180)
    mid = polar(u, v, r * 0.24, crack + 90)
    kink = polar(u, v, r * 0.20, crack - 90)
    crack_pen.line([a, mid, kink, b], r * 0.047)


def _ruin_fragment(body: Pen, holes: Pen, seams: Pen, kind: str,
                   u: float, v: float, size: float, turn: float) -> None:
    """A detached orthographic piece of the castle.

    Local coordinates are scaled and turned together. Windows are actual
    holes in the silhouette; stone joints and the cornice stay on the body.
    The pieces have broken edges, not a single radial fracture pattern.
    """
    def poly(pen, pts):
        pen.poly(_turned(pts, u, v, turn, size))

    def line(pen, pts, width=0.008):
        pen.line(_turned(pts, u, v, turn, size), width * size)

    if kind == "tower":
        # Octagonal-looking roof in side elevation, narrow lancet openings,
        # then a break through the lowest masonry course.
        poly(body, [(-0.19, -0.43), (-0.27, -0.43), (-0.22, -0.50), (-0.035, -0.97),
                    (0.04, -0.85), (0.18, -0.51), (0.28, -0.43), (0.19, -0.43),
                    (0.19, 0.36), (0.08, 0.31), (0.035, 0.48), (-0.05, 0.39),
                    (-0.19, 0.49)])
        for top in (-0.32, 0.04):
            poly(holes, _lancet(0, top, top + 0.23, 0.073))
        for y in (-0.44, -0.38, -0.02, 0.31):
            line(seams, [(-0.19, y), (0.19, y)])
        for j, y in enumerate((-0.29, -0.19, -0.09, 0.10, 0.20)):
            line(seams, [(-0.19, y), (0.19, y)], 0.004)
            x = (-0.12, 0.12)[j % 2]
            line(seams, [(x, y), (x, y + 0.10)], 0.005)
        for x in (-0.10, 0.09):
            line(seams, [(-0.03, -0.90), (x, -0.47)], 0.004)
        line(seams, [(0.19, 0.09), (0.12, 0.16), (0.16, 0.25), (0.08, 0.31)], 0.013)
    elif kind == "arcade":
        # A suspended piece of a bridge, with two broken arches, a parapet
        # and an irregular underside where its adjoining pier broke away.
        poly(body, [(-0.60, -0.27), (-0.44, -0.30), (-0.41, -0.44), (-0.27, -0.44),
                    (-0.27, -0.32), (-0.10, -0.32), (-0.10, -0.45), (0.04, -0.45),
                    (0.04, -0.32), (0.21, -0.32), (0.21, -0.44), (0.33, -0.44),
                    (0.33, -0.32), (0.48, -0.32), (0.61, -0.16), (0.53, -0.04),
                    (0.59, 0.10), (0.46, 0.16), (0.36, 0.37), (0.19, 0.27),
                    (0.12, 0.43), (-0.05, 0.32), (-0.19, 0.40), (-0.36, 0.28),
                    (-0.44, 0.39), (-0.58, 0.24)])
        for cx in (-0.29, 0.21):
            poly(holes, _lancet(cx, -0.15, 0.55, 0.17))
            line(seams, _lancet(cx, -0.20, 0.38, 0.205), 0.008)
        for j, y in enumerate((-0.31, -0.24, -0.08, 0.09, 0.26)):
            line(seams, [(-0.63, y), (0.61, y)], 0.007 if j < 2 else 0.004)
            for x in np.arange(-0.6 + 0.10 * (j % 2), 0.61, 0.20):
                line(seams, [(x, y), (x, y + 0.12)], 0.005)
        line(seams, [(0.49, -0.27), (0.42, -0.14), (0.53, -0.04), (0.45, 0.10)], 0.014)
    elif kind == "keep":
        # The recognisable central keep with a torn roof and a rose window.
        poly(body, [(-0.46, 0.39), (-0.47, -0.10), (-0.55, -0.10), (-0.40, -0.40),
                    (-0.32, -0.25), (-0.26, -0.26), (-0.26, -0.57),
                    (-0.34, -0.57), (-0.03, -0.99), (0.05, -0.81),
                    (0.01, -0.72), (0.12, -0.66), (0.18, -0.57), (0.25, -0.57),
                    (0.25, -0.23), (0.39, -0.23), (0.39, -0.39), (0.49, -0.20),
                    (0.47, 0.12), (0.34, 0.19), (0.27, 0.39), (0.12, 0.31),
                    (0.02, 0.51), (-0.17, 0.34), (-0.27, 0.44)])
        # The former rose window is hollow, with three surviving tracery ribs.
        ring = [polar(0, -0.13, 0.147, i * 360 / 48) for i in range(48)]
        poly(holes, ring)
        for angle in (14, 86, 230):
            rib = [polar(0, -0.13, 0.145, angle),
                   polar(0, -0.13, 0.088, angle - 10),
                   polar(0, -0.13, 0.037, angle - 20)]
            holes.line(_turned(rib, u, v, turn, size), 0.015 * size, 0)
        line(seams, [polar(0, -0.13, 0.184, i * 360 / 48) for i in range(49)], 0.007)
        for cx in (-0.35, 0.35):
            poly(holes, _lancet(cx, -0.16, 0.12, 0.063))
        poly(holes, _lancet(0, 0.10, 0.58, 0.12))
        for y in (-0.57, -0.51, -0.26, 0.035, 0.17, 0.29):
            line(seams, [(-0.5, y), (0.48, y)], 0.006)
        for x in (-0.25, 0.25):
            line(seams, [(x, -0.50), (x, 0.35)], 0.009)
        line(seams, [(-0.19, -0.71), (-0.08, -0.62), (-0.15, -0.46), (-0.05, -0.33), (0.01, -0.28)], 0.013)
        line(seams, [(0.47, 0.11), (0.29, 0.12), (0.25, 0.22), (0.12, 0.31)], 0.012)
    elif kind == "column":
        poly(body, [(-0.23, 0.60), (-0.23, 0.47), (-0.16, 0.40), (-0.13, -0.38),
                    (-0.17, -0.49), (-0.08, -0.57), (-0.02, -0.48), (0.07, -0.64),
                    (0.16, -0.56), (0.16, 0.40), (0.24, 0.47), (0.24, 0.60)])
        for x in (-0.09, 0.0, 0.09):
            line(seams, [(x, -0.43), (x, 0.39)], 0.014)
        for y in (0.43, 0.51, 0.57):
            line(seams, [(-0.24, y), (0.24, y)], 0.012)
        line(seams, [(-0.14, -0.12), (0.01, -0.05), (-0.04, 0.07), (0.16, 0.18)], 0.013)


def _outlined(art: Art, layer: np.ndarray, body: np.ndarray, edge_colour,
              width: float, crack: np.ndarray | None = None,
              seams: np.ndarray | None = None) -> None:
    """Black material with a continuous grey edge around its true silhouette.

    Voids within ruins show the layer behind them. Internal masonry lines
    have much less contrast than the outside edge or a foreground creature.
    """
    if crack is not None:
        body = body * (1.0 - crack)
    grown = np.clip(art.blur(body, width * 1000.0) * 2.8, 0.0, 1.0)
    art.put(layer, grown, edge_colour)
    art.put(layer, body, VOID["body"])
    if seams is not None:
        art.put(layer, seams * body, scale(edge_colour, 0.48), 0.86)


def _fold_trace(pen: Pen, u: float, v: float, ru: float, rv: float,
                phase: float, start: float, end: float, width: float, value: int) -> None:
    """An open, warped arc, not a complete ring. Nested traces describe the
    negative-space basin around the heart without a luminous portal rim."""
    n = max(12, int((end - start) * 0.65))
    pts = []
    for i in range(n + 1):
        a = math.radians(start + (end - start) * i / n)
        ripple = 1.0 + 0.07 * math.sin(3 * a + phase) + 0.035 * math.cos(5 * a - phase)
        x = ru * math.cos(a) * ripple
        y = rv * math.sin(a) * ripple
        pts.append((u + x + 0.21 * y, v + y - 0.13 * x))
    pen.line(pts, width, value)


def void(layer_key: str, art: Art) -> np.ndarray:
    p = VOID
    if layer_key == "sky":
        # A field of nearly black air, with the traces of a distorted space
        # wrapping around an off-centre region of absence. No coloured glow.
        layer = art.opaque(art.ramp([(0, p["black"]), (0.28, p["space"]),
            (0.60, p["space"]), (0.82, (8, 8, 8)), (1, p["black"])]))
        density = art.noise("far folds", cells=4.0, octaves=4, stretch=1.7)
        art.light(layer, smoothstep(0.27, 0.82, density) * art.band(0.49, 0.49, 1.4), (31, 31, 31), 0.60)
        heart = (0.65, 0.45)
        # Broader folds fade into the field on the outside of the basin.
        # The thin traces below articulate their borders, not a portal rim.
        folds, fold_pen = art.drawing()
        for ru, rv, phase, a, b, width in (
            (0.46, 0.275, 0.9, 124, 246, 0.028),
            (0.56, 0.38, 1.3, 255, 366, 0.020),
            (0.64, 0.46, 2.0, 30, 155, 0.035),
        ):
            _fold_trace(fold_pen, *heart, ru, rv, phase, a, b, width, 180)
        art.light(layer, art.mask_of(folds, blur=12.0) * (0.5 + 0.5 * density), (34, 34, 34), 0.50)
        art.shade(layer, art.spot(*heart, 0.36, 1.45, squash=1.45), 0.86)
        traces, pen = art.drawing()
        for i, r in enumerate((0.18, 0.24, 0.315, 0.405, 0.52, 0.67)):
            phase = 0.35 + 0.40 * i
            for a, b in ((14 + i * 8, 106 + i * 5), (137 + i * 7, 223 - i * 3), (251 - i * 4, 338 + i * 2)):
                _fold_trace(pen, *heart, r * 1.16, r * 0.69, phase, a, b, 0.0010 + i * 0.00022, 160 - 12 * i)
        mask = art.mask_of(traces)
        art.light(layer, art.blur(mask, 5.0), (46, 46, 46), 0.62)
        art.light(layer, mask, (54, 54, 54), 0.55)
        # A few extinguished stars recall the land that was here. Keep the
        # little points of light rare, and the stars themselves dim and hollow.
        stars(art, layer, 135, (103, 103, 103), v_max=1.0, tag="remaining specks")
        body, body_pen = art.drawing()
        crack, crack_pen = art.drawing()
        for u, v, r, turn, cut in ((0.26, 0.255, 0.055, 18, 70),
                                    (0.82, 0.275, 0.043, -19, 113),
                                    (0.38, 0.775, 0.034, 22, 40)):
            _dead_star(body_pen, crack_pen, u, v, r, turn, cut)
        _outlined(art, layer, art.mask_of(body), (58, 58, 58), 0.0011, art.mask_of(crack))
        art.grain(layer, "grain", amount=0.9)
        return layer
    if layer_key == "far_backplate":
        # Distinct pieces of the same castle, separated by broad gaps. The
        # keep is off-centre; the left tower and broken bridge frame the play.
        body, pen = art.drawing()
        holes, hole_pen = art.drawing()
        seams, seam_pen = art.drawing()
        for kind, u, v, size, turn in (
            ("tower", 0.19, 0.55, 0.14, -17),
            ("arcade", 0.34, 0.73, 0.195, 8),
            ("keep", 0.615, 0.555, 0.19, 12),
            ("tower", 0.790, 0.51, 0.106, 30),
            ("arcade", 0.88, 0.705, 0.115, -24),
            ("column", 0.46, 0.28, 0.115, -58),
        ):
            _ruin_fragment(pen, hole_pen, seam_pen, kind, u, v, size, turn)
        rng = art.rand("far debris")
        for u, v, size, turn in ((0.17, 0.43, 0.040, 124), (0.30, 0.49, 0.027, 55),
                                  (0.50, 0.61, 0.030, -10), (0.72, 0.31, 0.042, 148),
                                  (0.85, 0.58, 0.025, 70), (0.67, 0.75, 0.032, 10),
                                  (0.40, 0.39, 0.020, 140)):
            _shard(pen, rng, u, v, size, turn)
        layer = art.blank()
        _outlined(art, layer, art.mask_of(body), p["far_edge"], 0.0016,
                  art.mask_of(holes), art.mask_of(seams))
        return layer
    if layer_key == "near_background":
        # Frame the upper and lower margins with much larger ruins. All the
        # brighter contours are outside the normal central gameplay band.
        body, pen = art.drawing()
        holes, hole_pen = art.drawing()
        seams, seam_pen = art.drawing()
        for kind, u, v, size, turn in (
            ("arcade", 0.17, 0.20, 0.34, 172),
            ("column", 0.12, 0.78, 0.36, -17),
            ("column", 0.87, 0.77, 0.31, 22),
            ("arcade", 0.68, 0.93, 0.38, -9),
            ("column", 0.83, 0.12, 0.34, 160),
        ):
            _ruin_fragment(pen, hole_pen, seam_pen, kind, u, v, size, turn)
        rng = art.rand("near fractures")
        # Connected growth along the top of the frame, tapering down into
        # empty space. The middle is deliberately free of bright splinters.
        for u, v, ln, w, turn in ((0.27, -0.04, 0.28, 0.071, 68),
                                   (0.61, -0.045, 0.25, 0.060, 109),
                                   (0.96, 0.0, 0.24, 0.05, 103)):
            _fracture_growth(pen, rng, u, v, ln, w, turn)
        for u, v, s, turn in ((0.31, 0.235, 0.045, 55), (0.77, 0.26, 0.042, 123),
                               (0.28, 0.79, 0.036, -45), (0.90, 0.64, 0.049, 22)):
            _shard(pen, rng, u, v, s, turn)
        _dead_star(pen, hole_pen, 0.44, 0.89, 0.082, 16, 63)
        layer = art.blank()
        _outlined(art, layer, art.mask_of(body), p["near_edge"], 0.00135,
                  art.mask_of(holes), art.mask_of(seams))
        # Near edge highlights diminish before they reach the middle of
        # the screen, even if a tall camera sees more of the panel.
        art.shade(layer, art.band(0.5, 0.30, 1.6), 0.30)
        return layer
    layer = art.blank()
    art.put(layer, fog(art, "low mist", 0.80, 0.19, cells=3.5), p["mist"], 0.24)
    art.put(layer, fog(art, "upper mist", 0.18, 0.13, cells=4.0), p["mist"], 0.15)
    vignette(art, layer, p["black"], 0.32)
    art.put(layer, motes(art, "specks", 23, 0.16, 0.84, 0.0006, 0.0013), p["speck"], 0.32)
    return layer
