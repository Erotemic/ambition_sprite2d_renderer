"""Position analysis for a planar Jansen walking linkage."""
from __future__ import annotations

from dataclasses import dataclass
import math

from .rig import two_bone_ik_points


@dataclass(frozen=True)
class JansenLinkage:
    """Thirteen dimensions of the Jansen mechanism, in Jansen's notation.

    The defaults are the traditional proportions. A different set of
    dimensions can change the foot path or make the assembly unreachable.
    Coordinates have positive y up. O is the crank center, A is the fixed
    leg pivot, Z is the crank pin, and T is the foot.
    Reference: https://mathworld.wolfram.com/JansenLinkage.html
    """

    a: float = 38.
    b: float = 41.5
    c: float = 39.3
    d: float = 40.1
    e: float = 55.8
    f: float = 39.4
    g: float = 36.7
    h: float = 65.7
    i: float = 49.
    j: float = 50.
    k: float = 61.9
    l: float = 7.8
    m: float = 15.

    @property
    def fixed_pivot(self) -> tuple[float, float]:
        return (-self.a, -self.l)

    @property
    def rod_lengths(self) -> dict[tuple[str, str], float]:
        return {
            ('O', 'Z'): self.m,
            ('A', 'X'): self.b, ('Z', 'X'): self.j,
            ('A', 'V'): self.d, ('X', 'V'): self.e,
            ('A', 'W'): self.c, ('Z', 'W'): self.k,
            ('V', 'U'): self.f, ('W', 'U'): self.g,
            ('W', 'T'): self.i, ('U', 'T'): self.h,
        }

    def solve(self, theta: float) -> dict[str, tuple[float, float]]:
        """Calculate the eight joints from the crank angle in radians.

        Keep the circle-intersection branches for the walking assembly.
        Reject an unreachable joint instead of clamping the link lengths.
        """
        q = {'O': (0., 0.), 'A': self.fixed_pivot,
             'Z': (self.m * math.cos(theta), self.m * math.sin(theta))}
        rods = self.rod_lengths

        def length(a, b):
            if (a, b) in rods:
                return rods[a, b]
            else:
                return rods[b, a]

        def joint(name, a, b, bend):
            p, tip = two_bone_ik_points(q[a], q[b], length(a, name),
                                        length(b, name), bend=bend)
            if math.dist(tip, q[b]) > 1e-7:
                raise ValueError(f'Unreachable joint {name} at crank angle {theta}')
            q[name] = p

        joint('X', 'A', 'Z', -1)
        joint('V', 'A', 'X', -1)
        joint('W', 'A', 'Z', 1)
        joint('U', 'V', 'W', 1)
        joint('T', 'W', 'U', -1)
        return q
