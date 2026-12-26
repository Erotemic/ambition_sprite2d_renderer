"""A bare foot with a heel, an arch, an ankle bone and five toes.

The generator's own foot with no shoe is a plain block that a shoe goes over.
A character that shows its feet replaces that part with this one
(``foot_els`` in a ``dress`` hook). It has two poses:

    planted    flat on the floor
    hanging    the foot of a body in water or in the air, with its toes down

Lengths are cm from the ankle joint, y down. ``x`` is forward on the screen
from the side, and toward the big toe from the front and the back. The canvas
of a view ends 8 cm under the floor, so a hanging foot is a little
foreshortened.
"""

from __future__ import annotations

import math

from .drawkit import FINE
from .svgout import light, mix, shade

#: From the front: where each toe is and its size, from the big toe out.
TOES = ((3.1, 1.95), (0.55, 1.45), (-1.45, 1.35), (-3.2, 1.2), (-4.75, 1.05))
NAIL = "#f0c8b4"


def _round(x, y, rx, ry=None, n=16):
    ry = rx if ry is None else ry
    return [(x + rx * math.cos(math.tau * i / n), y + ry * math.sin(math.tau * i / n)) for i in range(n)]


def _smooth(points, n=5):
    """A closed curve through ``points``."""
    out, m = [], len(points)
    for i in range(m):
        a, b, c, d = (points[(i + j) % m] for j in (-1, 0, 1, 2))
        for s in range(n):
            t = s / n
            out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s_) * t * t + (3 * q - p - 3 * r + s_) * t ** 3) for p, q, r, s_ in zip(a, b, c, d)))
    return out


def foot_els(ctx, side: str, *, hanging: bool = False, skin: str | None = None):
    """The drawing of one foot in this view, for the part ``near_foot`` or
    ``far_foot``."""
    fig, view = ctx.fig, ctx.view
    k, skin = fig.k * (.92 if fig.female else 1.), skin or ctx.skin
    dark, pale, line = shade(skin, .20), light(skin, .16), shade(skin, .52)
    pt = ctx.new()
    ax, ay = ctx.p(fig.joints[f"{side}_ankle"])
    front_on = view.key in ("front", "back")
    # The big toe is on the inner side of the foot.
    way = (-1. if ax > 0 else 1.) if front_on else 1.
    at = lambda x, y: (ax + way * x * k, ay + y * k)
    draw = lambda points, tone, **kw: pt.region([[at(*q) for q in points]], tone, **kw)
    flat = lambda points, tone: pt.flat([[at(*q) for q in points]], tone)
    stroke = lambda points, tone=line, w=FINE: pt.line([at(*q) for q in points], tone, w, smooth=True)
    nail_tone = mix(skin, NAIL, .62)
    if front_on:
        # The instep, and the toes in an arc at its end.
        reach, drop = (9.2, 1.0) if hanging else (6.3, 1.0)
        toe_y = lambda x: reach + drop * (x + 5.) / 8.
        if view.key == "front":
            # All the contours first, so that no toe has ink on its neighbour.
            for x, r in TOES:
                draw(_round(x, toe_y(x) + r * .55, r, r * (1.35 if hanging else 1.05)), skin)
            draw(_smooth([(-3.0, .2), (3.0, .2), (3.5, 2.), (4.5, reach * .62), (4.9, reach * .92), (3., reach + .7), (0., reach + .4), (-3., reach - .1), (-5.3, reach * .84), (-4.7, reach * .55), (-3.6, 2.)]), skin)
            # No contour between the instep and the toes.
            for x, r in TOES:
                flat(_round(x, toe_y(x) + r * .10, r * 1.02, r * 1.0), skin)
                flat(_round(x, toe_y(x) + r * .55, r, r * (1.35 if hanging else 1.05)), skin)
            flat(_smooth([(-2.8, .9), (-1.6, .9), (-2.4, reach * .55), (-3.6, reach * .86), (-5., reach * .80), (-4.4, reach * .5)]), dark)
            flat(_smooth([(1.4, .8), (2.4, 1.2), (3.3, reach * .60), (2.4, reach * .72)]), pale)
            for (x, r), (x2, r2) in zip(TOES, TOES[1:]):
                m = (x - r + x2 + r2) / 2
                stroke([(m, toe_y(m) - .7), (m - .1, toe_y(m) + 1.1)])
            for x, r in TOES:
                y = toe_y(x) + r * (1.05 if hanging else .75)
                flat(_round(x, y, r * .52, r * .50), nail_tone)
            stroke([(-3.2, 1.2), (-2.5, 1.9), (-2.9, 2.7)])
        else:
            # The heel, and the sole of a foot that hangs.
            if hanging:
                for x, r in TOES:
                    draw(_round(x, toe_y(x) + r * .55, r, r * 1.2), dark, outline=FINE * 1.6)
                sole = _smooth([(-2.8, .2), (2.8, .2), (3.3, 1.6), (3.1, 3.4), (3.4, 6.), (4.7, reach * .92), (2., reach + .7), (-3., reach), (-5., reach * .86), (-3.6, 6.), (-3.3, 3.4), (-3.3, 1.6)])
                draw(sole, skin)
                flat(_smooth([(-2.4, 1.), (2.4, 1.), (2.7, 3.2), (1.6, 5.4), (3.6, reach * .88), (0., reach + .1), (-3.8, reach * .84), (-2.2, 5.4), (-2.7, 3.2)]), mix(skin, NAIL, .30))
            else:
                draw(_smooth([(-2.8, .2), (2.8, .2), (3.0, 1.6), (4.0, 4.6), (3.4, 7.1), (0., 7.7), (-3.4, 7.1), (-4.0, 4.6), (-3.0, 1.6)]), skin)
                flat(_smooth([(-2.6, 0.), (-1.4, .4), (-1.8, 4.), (-2.2, 6.8), (-3.4, 6.2), (-3.4, 4.)]), dark)
            stroke([(-1.1, .9), (-.9, 2.8)])
            stroke([(1.1, .9), (.9, 2.8)])
        return pt.els
    # From the side: a wedge with a heel, an arch and a row of toes.
    long = 1. if view.key == "side" else .80
    fx = lambda points: [(x * long if x > 0 else x, y) for x, y in points]
    outer = side == "right"  # the near foot shows its outer side and its small toes
    backward = view.c < -.1
    small = ((12.6, 5.9, 1.55), (14.2, 5.7, 1.65), (15.9, 5.5, 1.75))
    if outer and not backward:
        for x, y, r in small:
            draw(fx(_round(x, y, r, r)), skin)
    body = _smooth(fx([(-2.9, .2), (3.0, .2), (4.8, 1.0), (8.2, 2.3), (12.4, 3.6), (16.8, 3.8), (18.9, 5.2), (18.2, 7.1), (13., 7.4), (8.6, 7.2), (4.2, 6.3), (.8, 7.0), (-3.2, 7.4), (-5.2, 5.6), (-4.6, 3.0), (-3.4, 1.4)])
                   if not outer or backward else
                   fx([(-2.9, .2), (3.0, .2), (4.8, 1.0), (8.2, 2.3), (11.8, 3.8), (13.4, 5.2), (13.2, 7.0), (10., 7.4), (4.2, 7.0), (.8, 7.1), (-3.2, 7.4), (-5.2, 5.6), (-4.6, 3.0), (-3.4, 1.4)]))
    draw(body, skin)
    if outer and not backward:
        for x, y, r in small:
            flat(fx(_round(x, y, r, r)), skin)
        flat(_smooth(fx([(9.2, 3.6), (12.6, 4.5), (13.0, 6.9), (9., 7.0)])), skin)
        for (x, y, r), (x2, _y2, r2) in zip(small, small[1:]):
            m = (x + r + x2 - r2) / 2 + .55
            stroke(fx([(m - .3, y - r * .55), (m + .1, y + .2), (m - .2, y + r * .85)]))
        for x, y, r in small:
            flat(fx(_round(x + r * .30, y - r * .42, r * .42, r * .30)), nail_tone)
    else:
        flat(fx(_round(17.4, 4.6, 1.15, .62)), nail_tone)
        stroke(fx([(15.2, 6.9), (15.6, 5.6)]))
    flat(_smooth(fx([(-4.2, 5.2), (0., 5.9), (5., 5.7), (12., 6.4), (12., 7.3), (4.2, 6.7), (.8, 6.9), (-3.2, 7.2)])), dark)
    flat(_smooth(fx([(4.2, .8), (8., 2.8), (11.8, 4.), (10.6, 4.7), (6.6, 3.4)])), pale)
    # The ankle bone and the cord over the heel.
    stroke([(-.9, 1.9), (.3, 2.9), (1.6, 2.1)])
    stroke([(-2.6, 1.2), (-3.1, 3.0)], w=FINE * .8)
    return pt.els


__all__ = ["foot_els"]
