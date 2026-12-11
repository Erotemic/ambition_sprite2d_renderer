"""Paint plaster, fabrics and brass finishes for the hotel."""

import math

import numpy as np

from ._town_kit import box, mix, scale

AMBER = (255, 213, 151)


def wash(c, bounds, base, *, cloth=None):
    """Paint plaster or patterned fabric with form shade at the edges."""
    x0, y0, x1, y1 = bounds
    surface = c.mask(box(*bounds))
    h = y1 - y0
    c.paint(surface, c.ramp([
        (y0, scale(base, .62)),
        (y0 + h * .20, base),
        (y0 + h * .56, mix(base, AMBER, .075)),
        (y1, scale(base, .80)),
    ]))
    if cloth is not None:
        period, height, thread = cloth
        x = (c.x - x0) % period / period - .5
        y = (c.y - y0) % height / height - .5
        stripe = np.clip(1 - abs(x) * 9, 0, 1)
        c.tone(surface * stripe, .085)
        # An interlaced pair of ellipses makes a figure eight on each stripe.
        upper = np.abs(np.hypot(x / .22, (y + .13) / .16) - 1)
        lower = np.abs(np.hypot(x / .22, (y - .13) / .16) - 1)
        weave = np.clip((.11 - np.minimum(upper, lower)) * 14, 0, 1)
        c.put(surface * weave, thread, .25)
        bead = np.clip(1 - np.hypot(x / .044, y / .04), 0, 1)
        c.put(surface * bead, thread, .48)
    return surface


def molding(c, x0, x1, y, h, color):
    """Draw the lit bead and lower edge of horizontal trim."""
    c.put(c.mask(box(x0, y, x1, y + h)), color)
    c.put(c.mask(box(x0, y, x1, y + min(1.5, h / 3))), mix(color, AMBER, .46))
    c.put(c.mask(box(x0, y + h * .71, x1, y + h)), scale(color, .58))


def sconce(c, x, y, *, scale_px=1):
    """Light an amber glass shade and the wall behind it."""
    s = scale_px
    c.light(c.mask(lambda p: p.ellipse(x, y + 14*s, 36*s, 57*s), blur=20*s), AMBER, .24)
    c.put(c.mask(lambda p: p.ellipse(x, y + 6*s, 7*s, 17*s)), (78, 45, 30))
    c.put(c.mask(lambda p: p.line([(x - 9*s, y - 2*s), (x - 7*s, y + 10*s),
                                  (x, y + 14*s), (x + 7*s, y + 10*s),
                                  (x + 9*s, y - 2*s)], 2*s)), (173, 120, 65))
    for offset in (-5, 5):
        c.put(c.mask(lambda p: p.poly([
            (x + (offset - 4)*s, y - 12*s), (x + (offset + 4)*s, y - 12*s),
            (x + (offset + 2)*s, y + 1*s), (x + (offset - 2)*s, y + 1*s),
        ])), (248, 212, 153))
    c.light(c.mask(lambda p: p.ellipse(x, y - 8*s, 10*s, 7*s), blur=6*s), AMBER, .66)


def infinity_path(cx, cy, rx, ry):
    """Return points along a figure eight."""
    return [(cx + rx * math.cos(t), cy + ry * math.sin(2*t))
            for t in np.linspace(0, math.tau, 81)]
