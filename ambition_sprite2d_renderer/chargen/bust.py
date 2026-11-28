"""Adult anterior chest relief, in the body frame.

A supported bust is two broad volumes on the front of an otherwise unchanged
rib cage. It is a depth field, not a radius adjustment or an attached sphere.
The compact smooth footprint reaches neither the shoulder nor the back.
All clothing and cameras can use this same surface.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from .geometry import smoothstep, wrap180


def _smooth_lobe(u: float) -> float:
    return max(0.0, 1.0 - u*u)**2


@lru_cache(maxsize=512)
def _lateral_coordinates(alpha: float, width: float) -> tuple[float, float, float]:
    # The body rings parameterize the front by angle; use its approximate
    # normalized lateral coordinate rather than a Gaussian in angle.
    a = math.radians(wrap180(alpha))
    if abs(a) >= math.pi/2:
        return 2., 2., 0.
    x = abs(math.sin(a))**.84
    center = .49
    radius = .56 * width
    return ((x-center)/radius, (x+center)/radius, 1-smoothstep(.82, 1., x))


@dataclass(frozen=True)
class BustVolume:
    shoulder_y: float
    trunk: float
    scale: float
    amount: float
    height: float = .29
    width: float = 1.0
    lift: float = 0.0

    @property
    def apex(self) -> float:
        return self.shoulder_y + (self.height - .05*self.lift)*self.trunk

    @property
    def depth(self) -> float:
        # Extra anterior depth in reference-body cm. Not a bra/cup size.
        return 8.2 * self.scale * self.amount

    @property
    def upper_extent(self) -> float:
        # A negative lift settles the volume lower and lengthens the upper
        # pole; a positive lift tightens the support slightly.
        settle = max(0.0, -self.lift)
        hoist = max(0.0, self.lift)
        extent = .23 + .03*settle - .02*hoist
        return max(.14, min(extent, self.height + .05*settle - .05*hoist - .055))

    @property
    def lower_span(self) -> float:
        settle = max(0.0, -self.lift)
        hoist = max(0.0, self.lift)
        span = .215 - .02*settle + .015*hoist
        return max(.10, min(span, .65-self.height-.05*settle+.05*hoist))

    def _vertical(self, y: float) -> float:
        delta = (y-self.apex)/self.trunk
        return delta / (self.upper_extent if delta < 0 else self.lower_span)

    def envelope(self, y: float) -> float:
        """Peak anterior relief at this height, for a draping garment."""
        return self.depth * _smooth_lobe(self._vertical(y))

    def lower_extent(self, alpha: float) -> float:
        """Depth field's lower support boundary, relative to the apex (cm)."""
        a, b, taper = _lateral_coordinates(alpha, self.width * (.93+.12*self.amount))
        return self.lower_span*self.trunk * math.sqrt(max(0.,1.-min(a*a,b*b))) * taper

    def __call__(self, alpha: float, y: float) -> float:
        qy = self._vertical(y)
        if abs(qy) >= 1.:
            return 0.
        a, b, taper = _lateral_coordinates(alpha, self.width * (.93+.12*self.amount))
        # Two rounded, asymmetric elliptical footprints. Unlike the product
        # of separate vertical and horizontal envelopes, the upper and lower
        # edges narrow at the sides. The contour is C1 at the support edge.
        z = max(0.,1.-a*a-qy*qy)**2 + max(0.,1.-b*b-qy*qy)**2
        return self.depth*z*taper
