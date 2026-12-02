"""Small, material-specific cloth ridges in the shared body coordinate frame.

The same fold describes relief and the painted crease. All displacements are
outward, so fabric relief never cuts into the body. There is no new rig bone
or random choice; wardrobe alternates resolve their own fabric construction.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

from .geometry import lerp, wrap180

if TYPE_CHECKING:
    from .body import Figure
    from .garment import TopProfile


@dataclass(frozen=True)
class Fold:
    top: float
    bottom: float
    a0: float
    a1: float
    bend: float
    width: float
    height: float
    contrast: float

    def section(self, y: float) -> tuple[float, float, float]:
        if not self.top < y < self.bottom:
            return self.a0, 0., 0.
        u = (y-self.top)/(self.bottom-self.top)
        wave = math.sin(math.pi*u)
        a = lerp(self.a0,self.a1,u) + self.bend*wave
        return a, self.width*wave**.65, self.height*wave**1.25


def top_folds(fig: Figure, profile: TopProfile, hem: float, gathered: bool) -> tuple[Fold, ...]:
    """Silhouette-scale folds for jersey, woven cloth, knit and loose tunics."""
    if not fig.anatomical_neck:
        return ()
    top = fig.spec.outfit.top
    T,k = fig.T,fig.k
    loose = min(1.,max(0.,(profile.waist/k-.32)/3.4))
    # Narrow, crisp woven folds; a softer jersey; thick, broad knit folds.
    amplitude, width, contrast = {
        'tshirt': (.34, 9., .78), 'shirt': (.58, 8., 1.),
        'blouse': (.76, 10., .83), 'sweater': (.46, 14., .68),
        'tunic': (.76, 12., .92),
    }[top]
    strength = (.18+.82*loose)*amplitude*k
    end = min(hem-.025*T,fig.y_belt-.008*T) if gathered else hem-.018*T
    length = max(0.,end-fig.y_chest)
    folds: list[Fold] = []

    def add(y0,y1,a0,a1,bend,w,amp):
        if y1-y0 > .06*T:
            for sign in (-1.,1.):
                folds.append(Fold(y0,y1,sign*a0,sign*a1,sign*bend,
                                  w,strength*amp,contrast*(.50+.50*loose)))

    if gathered:
        # Long diagonal tension folds terminate in the waist seam, while
        # shorter folds fan out from the fabric trapped immediately above it.
        add(end-.64*length,end,68.,35.,-8.,width,1.)
        add(end-.39*length,end,22.,15.,4.,width*.75,.72)
        add(end-.46*length,end-.015*T,129.,149.,7.,width, .85)
        if loose > .32:
            add(end-.26*length,end,47.,53.,-5.,width*.70,.82)
            add(end-.27*length,end,166.,169.,-4.,width*.70,.64)
    else:
        # Loose hems hang rather than converging to an imaginary belt.
        add(end-.88*length,end,67.,(48. if top=='tshirt' else 60.),-6.,width,1.)
        add(end-.72*length,end-.025*T,130.,137.,5.,width,.86)
        if top in ('blouse','tunic','sweater') or loose > .48:
            add(end-.64*length,end-.045*T,22.,(35. if top=='blouse' else 29.),-4.,width*.90,.78)
        if top == 'tunic' and loose > .32:
            add(end-.68*length,end,158.,158.,4.,width*.78,.78)
    return tuple(folds)


def relief(folds: tuple[Fold, ...]):
    """A cached compact ridge field. The support is exactly zero at its ends."""
    @lru_cache(maxsize=1024)
    def sections(y):
        return tuple((a,w,h) for fold in folds for a,w,h in (fold.section(y),) if w > 1e-8)

    def bump(alpha,y):
        v = 0.
        for a,w,h in sections(y):
            u = abs(wrap180(alpha-a))/w
            if u < 1.:
                v += h*(1.-u*u)**2
        return v
    return bump
