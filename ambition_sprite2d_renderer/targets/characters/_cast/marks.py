"""Marks that more than one character wears, drawn with the pen of the cast, and the way that a worn thing sits on a turned body."""
from dataclasses import dataclass
import math

from ....gate_administration_mark import Mark, mark_points
from .drawing import INK, c


@dataclass(frozen=True)
class Seat:
    """Where a flat thing lies on a body, for example a brooch on a turned chest.

    ``across`` and ``down`` are the directions of its right and its lower side on the picture. A direction that is shorter than 1 goes
    away from the viewer. ``wrap``: how much the far (+) side bends out of sight. ``edge``: where the side wall of a thick thing shows.
    """
    x: float
    y: float
    across: tuple = (1.0, 0.0)
    down: tuple = (0.0, 1.0)
    wrap: float = 0.0
    edge: tuple = (0.0, 0.0)

    def put(self, pts, size=1.0, wall=0.0):
        """Points of the thing from its own centre, where they are on the picture. ``size``: half its width, for ``wrap``."""
        out = []
        for u, w, *kind in pts:
            u -= self.wrap * u * abs(u) / size if u > 0 else 0
            out.append((self.x + u * self.across[0] + w * self.down[0] + self.edge[0] * wall, self.y + u * self.across[1] + w * self.down[1] + self.edge[1] * wall, *kind))
        return out


def ring(r, n=16): return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def gate_administration(p, x, y, r, colour, squeeze=1.0, mark=Mark()):
    for q in mark_points((x, y), r, mark, squeeze): p.shape([c(*k) for k in q], colour, line=False)


def outline(p, pts, width):
    """A thin ink line round a small thing: the full line of the cast would be most of it."""
    p.mark([*pts, pts[0]], INK, width)


def brooch(p, seat, r, rim, wall, field, mark=Mark(), ink=7):
    """A round clasp with the mark of the Gate Administration. Its side wall shows where ``seat.edge`` says."""
    at = lambda q, up=0: seat.put(q, r, up); outline(p, at(ring(r), 1), ink); outline(p, at(ring(r)), ink)
    p.shape(at(ring(r), 1), wall, line=False); p.shape(at(ring(r)), rim, line=False); p.shape(at(ring(r * .74)), field, line=False)
    for q in mark_points((0, r * .09), r * .62, mark, 1.0): p.shape([c(*k[:2]) for k in at(q)], rim, line=False)
