"""A coat skirt that hangs over the legs: it bends with the thigh under it, and what is past the knee hangs down."""
import math

from .drawing import Pen

FOLLOW = .82                   # how much of the turn of the thigh the cloth takes
HANG = .30                     # the same past the knee
STEP = 5                       # degrees: the cloth moves in small steps, so the game keeps few pictures


def _spin(x, y, g):
    c, s = math.cos(g), math.sin(g); return x * c - y * s, x * s + y * c


def turn_of(now, rest, step=STEP):
    """How far a thigh is from where it is as the character stands, in degrees. Forward and up is negative."""
    d = (now - rest + 180) % 360 - 180; return step * round(max(-105, min(85, d)) / step)


def drape(waist, knee, turn):
    """A function that bends a point of the skirt. ``knee`` is how far below ``waist`` the cloth starts to hang. ``turn(x)`` gives degrees."""
    def bend(q):
        x, y = q[0], q[1]; d = y - waist
        if d <= 0: return q
        g = math.radians(turn(x)); on = min(1.0, d / 45) ; a = g * FOLLOW * on * on * (3 - 2 * on); along = min(d, knee); X, Y = _spin(0, along, a); u, w = _spin(0, d - along, g * HANG); s, t = _spin(x, 0, a * .55)
        return (X + u + s, waist + Y + w + t) + tuple(q[2:])
    return bend


class Spread:
    """How far each edge of an open coat turns: its front edge goes up with the front thigh, its back edge trails with the back one."""
    FRONT, BACK, TRAIL = .72, .55, .85

    def __init__(self, turns): self.turns = turns; self.front, self.back = min(0, *turns), max(0, *turns)

    @staticmethod
    def _along(a, b, x0, x1): return lambda x: a + (b - a) * max(0.0, min(1.0, (x - x0) / (x1 - x0)))

    def whole(self, x0, x1):
        """The lining, from its back edge ``x0`` to its front edge ``x1``."""
        return self._along(self.back * self.TRAIL, self.front * self.FRONT, x0, x1)

    def lining(self, x0, x1):
        """The inside of a coat that is seen past its far half: it goes with that half."""
        far = self.turns[1]; return self._along(self.back * self.TRAIL, far * (self.FRONT if far < 0 else self.BACK), x0, x1)

    def half(self, i, x0, x1):
        own = self.turns[i]; edge = own * (self.FRONT if own < 0 else self.BACK)
        return self._along(self.back * self.TRAIL if i == 0 else edge, edge, x0, x1)


class bent:
    """While it is open, all that the pen draws goes through ``bend``."""
    def __init__(self, pen, bend): self.pen, self.bend = pen, bend
    def __enter__(self): self.pen.bend = self.bend; return self.pen
    def __exit__(self, *a): self.pen.bend = None


class BendPen(Pen):
    """The pen for a figure with hanging cloth: see ``bent``. A drawing that makes its own paths sends its points through ``through``."""
    bend = None

    def through(self, pts): return [self.bend(q) for q in pts] if self.bend else pts
    def shape(self, pts, fill, *shades, line=True): super().shape(self.through(pts), fill, *[(self.through(q), f) for q, f in shades], line=line)
    def mark(self, pts, *a, **k): super().mark(self.through(pts), *a, **k)
