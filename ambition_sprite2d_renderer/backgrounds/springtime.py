"""The scene of Springtime, the capital of the Evil dimension.

Over the rest of the dimension the sky is old blood under a lid of ash. Here it
is a fine spring morning, pale blue and peach, and it always is: the Ministry
of Seasons sees to it. The city is white and clean and in full bloom, and each
line in it goes to one dome. It must be pretty; that is what is wrong with it.
The blossom is the only soft thing, and it is wired on.

A satire of a regime that is proud of its taste. The marks are the invented
ones of `evil_faction_mark`; no real symbol is drawn here.
"""

from __future__ import annotations

import numpy as np

from .artkit import Art, Pen, mix, smoothstep
from .evil import emblem
from .parts import HORIZON, cloud_mask, fog, haze, solid, vignette

SPRING = {
    "sky_top": (104, 160, 204), "sky_mid": (164, 204, 224), "sky_low": (252, 220, 200), "glow": (255, 244, 220),
    "cloud": (250, 240, 240), "cloud_lit": (255, 214, 214), "ground": (150, 166, 140),
    "marble": (232, 222, 214), "marble_dark": (176, 160, 166), "far": (206, 200, 212), "far_dark": (142, 130, 148),
    "blossom": (244, 172, 190), "blossom_dark": (206, 112, 142), "bark": (96, 70, 70),
    "hedge": (96, 132, 96), "hedge_dark": (52, 82, 66), "window": (255, 214, 150), "red": (158, 22, 30),
}


def _columns(pen: Pen, u0, u1, top, foot, n, w):
    for k in range(n):
        u = u0 + (u1 - u0) * k / (n - 1)
        pen.rect(u - w / 2, top, u + w / 2, foot)


def _dome(pen: Pen, cu, base, s):
    """The Hall of the People: a dome too large for the people."""
    pen.rect(cu - s * .62, base - s * .16, cu + s * .62, base + .02)
    pen.rect(cu - s * .40, base - s * .34, cu + s * .40, base)
    pen.rect(cu - s * .34, base - s * .42, cu + s * .34, base)
    pen.poly([(cu + s * .33 * np.cos(a), base - s * .40 - s * .36 * np.sin(a)) for a in np.linspace(0, np.pi, 40)])
    pen.rect(cu - s * .035, base - s * .86, cu + s * .035, base - s * .72)
    pen.poly([(cu - s * .045, base - s * .85), (cu + s * .045, base - s * .85), (cu, base - s * 1.0)])


def _tree(wood: Pen, bloom: Pen, lit: Pen, rng, u, foot, h):
    wood.poly([(u - h * .035, foot), (u + h * .035, foot), (u + h * .015, foot - h * .55), (u - h * .015, foot - h * .55)])
    for side in (-1, 1):
        wood.line([(u, foot - h * .38), (u + side * h * .2, foot - h * .66)], h * .022)
    for _ in range(15):
        a, r = rng.uniform(0, 6.283), rng.uniform(0, .26) * h
        cu, cv, size = u + np.cos(a) * r, foot - h * .72 + np.sin(a) * r * .62, h * rng.uniform(.09, .15)
        bloom.ellipse(cu, cv, size)
        # Each puff has its light on top.
        lit.ellipse(cu - size * .15, cv - size * .32, size * .66, size * .5)


def springtime(layer_key: str, art: Art) -> np.ndarray:
    p = SPRING
    if layer_key == "sky":
        layer = art.opaque(art.ramp([(0.0, p["sky_top"]), (.26, p["sky_mid"]), (HORIZON - .02, p["sky_low"]), (HORIZON + .06, p["ground"]), (1.0, p["hedge_dark"])]))
        art.light(layer, art.spot(.5, HORIZON, .5, 1.7, squash=1.9), p["glow"], .55)
        clouds = cloud_mask(art, "spring cloud", .20, .15, cells=4.0, cover=.50, soft=.10, stretch=2.6)
        art.tint(layer, clouds, p["cloud"], .85)
        art.light(layer, clouds * smoothstep(.08, .34, art.v), p["cloud_lit"], .15)
        # Beams stand straight up round the dome, like columns of a hall.
        beams, pen = art.drawing()
        for k in range(-5, 6):
            u = .5 + k * .062
            pen.poly([(u - .004, HORIZON), (u + .004, HORIZON), (u + .009 + k * .003, 0), (u - .009 + k * .003, 0)])
        art.light(layer, art.mask_of(beams, blur=2.0) * smoothstep(0, .3, art.v), (255, 255, 250), .16)
        city, pen = art.drawing()
        # Small on the panel: a wide room makes the panel large.
        _dome(pen, .5, HORIZON + .02, .17)
        rng = art.rand("far city")
        for side in (-1, 1):
            u = .11
            while u < .52:
                w = rng.uniform(.016, .03)
                h = .025 + .03 * (u - .11) / .41 + rng.uniform(0, .012)
                x0, x1 = sorted((.5 + side * u, .5 + side * (u + w)))
                pen.rect(x0, HORIZON - h, x1, HORIZON + .03)
                pen.rect(x0 - .003, HORIZON - h - .004, x1 + .003, HORIZON - h + .003)
                u += w
        body = art.mask_of(city, blur=.3)
        art.tint(layer, body, p["far"], .96)
        art.shade(layer, body * smoothstep(.45, .75, art.u) * .8, .28)
        art.tint(layer, fog(art, "city haze", HORIZON + .04, .04), p["sky_low"], .5)
        art.grain(layer, "grain")
        return layer
    if layer_key == "far_backplate":
        # Two long colonnades with red banners. The middle is open to the dome.
        image, pen = art.drawing()
        dark, dpen = art.drawing()
        reds, rpen = art.drawing()
        discs, disc = art.drawing()
        marks, mark = art.drawing()
        foot, top = .69, .615
        for u0, u1 in ((.0, .12), (.15, .27), (.30, .42), (.58, .70), (.73, .85), (.88, 1.0)):
            pen.rect(u0, top - .013, u1, top)
            pen.rect(u0 - .003, top - .017, u1 + .003, top - .013)
            pen.rect(u0, foot - .008, u1, foot + .05)
            dpen.rect(u0, top, u1, foot - .008)
            _columns(pen, u0 + .005, u1 - .005, top, foot, 9, .0052)
            for k in (1, 3, 5, 7):
                cu = u0 + .005 + (u1 - u0 - .010) * (k + .5) / 8
                rpen.poly([(cu - .0045, top + .004), (cu + .0045, top + .004), (cu + .0045, top + .046), (cu, top + .042), (cu - .0045, top + .046)])
                emblem(disc, mark, cu, top + .021, .0034)
        body, back = art.mask_of(image), art.mask_of(dark)
        layer = solid(art, np.maximum(body, back), p["far_dark"], mix(p["far_dark"], (60, 50, 70), .3), .3, .72, "stone", .04)
        layer = art.over(layer, solid(art, body, mix(p["marble"], p["far"], .35), p["marble_dark"], .32, .74, "stone", .04))
        art.light(layer, art.rim(body, .0015, -.002, .3) * body, p["glow"], .4)
        art.put(layer, art.mask_of(reds), p["red"])
        art.put(layer, art.mask_of(discs), p["marble"])
        art.put(layer, art.mask_of(marks), (18, 12, 14))
        haze(art, layer, p["sky_low"], .16, HORIZON + .1)
        return layer
    if layer_key == "near_background":
        # Clipped trees in a rank, all the same height, and a clipped hedge.
        rng = art.rand("parade trees")
        wood, wpen = art.drawing()
        bloom, bpen = art.drawing()
        light, lpen = art.drawing()
        hedge, hpen = art.drawing()
        # The rank opens in the middle, for the dome.
        # They are small: a wide room makes this layer large.
        for k in range(20):
            u = .012 + k * .0514
            if abs(u - .5) > .12:
                _tree(wpen, bpen, lpen, rng, u, .735, .105)
        hpen.rect(0, .725, 1, 1)
        for k in range(41):
            hpen.ellipse(k / 40, .727, .006)
        green, pink, bark = art.mask_of(hedge), art.mask_of(bloom), art.mask_of(wood)
        layer = art.blank()
        art.put(layer, bark, p["bark"])
        art.put(layer, pink, mix(p["blossom_dark"], p["blossom"], .3))
        art.put(layer, art.mask_of(light) * pink, p["blossom"], .8)
        layer = art.over(layer, solid(art, green, p["hedge"], p["hedge_dark"], .72, .86, "leaf", .10))
        haze(art, layer, p["sky_low"], .10, .8)
        return layer
    layer = art.blank()
    art.put(layer, fog(art, "rose fog", .72, .10), p["blossom"], .14)
    vignette(art, layer, (70, 90, 120), .16)
    return layer


def springtime_foreground(art: Art, pen: Pen, layer_lights: list) -> None:
    """A clipped hedge at the foot, and one branch, wired."""
    for k in range(22):
        pen.ellipse(k / 21, .995, .035, .03)
    pen.curve((0, .04), (.20, .075), .02, .006)
    rng = art.rand("near bloom")
    for _ in range(26):
        t = rng.random()
        pen.ellipse(.2 * t, .05 + .03 * t + rng.uniform(-.015, .025), rng.uniform(.006, .013))
