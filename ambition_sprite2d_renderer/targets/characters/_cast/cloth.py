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


def _between(lo, hi, x): return max(lo, min(hi, x))


class Hanging:
    """The skirt of a long coat that is open in front. It hangs from the belt and does not stick to the legs.

    Each edge has an angle from where it hangs as the character stands: + is back. A leg that goes back pushes the back edge out from
    inside. A leg that comes forward leaves the coat: the front edge falls away behind the thigh. ``stream`` is how far the air takes it.
    """
    PUSH, OPEN, MOST_OPEN = .80, .50, 34     # how much a rear leg moves the back edge; how far the front falls open, and its limit in degrees
    SETTLED = 26                             # up to this much spread of the legs, the coat stays closed as it is when the character stands
    OVER = .30                               # how far a forward far leg lifts the far half
    AIR, FRONT_AIR = 1.0, .65                # the back edge streams more than the front one
    BALL = -35                               # how far the cloth folds round a body that is a ball
    WAVE = 15                                # the most that the hem waves, in pixels
    SEATED = (-4, 14, 24)                    # the back edge, the front edge and the far half of a coat on a seat
    SOFT = 110                               # the cloth turns over this length below the belt

    def __init__(self, v, waist, stream, step=STEP):
        q = v.pose; self.v, self.waist = v, waist; self.lean = turned = (q.lean + 180) % 360 - 180; self.swing = _between(-60, 60, -turned * .5)
        world = [(self._way(J) - self._way(R) + 180) % 360 - 180 for J, R in zip(v.legs, v.rest_legs)]; near, far = world
        push, ahead = max(0, *world), max(0, *(-w for w in world)); stream = _between(-30, 75, stream); opened = min(self.MOST_OPEN, self.OPEN * max(0, ahead + push - self.SETTLED))
        back = max(stream * self.AIR, push * self.PUSH); front = min(back + 12, stream * self.FRONT_AIR + max(opened, max(0, near) * self.PUSH * .8)); over = stream * self.FRONT_AIR - min(45, max(0, -far)) * self.OVER
        if self._lies():                                        # on the ground the cloth goes where the legs go
            along = turned + self.swing + sum(((self._way(J) - turned - self._way(R) + 180) % 360 - 180) for J, R in zip(v.legs, v.rest_legs)) / 2
            if along - turned - self.swing < -60: along = turned + self.swing + self.BALL                   # her knees are at her chest: it goes round her back
            back = front = over = along
        if q.seated:                                            # both halves fall behind the seat, and not in front of it
            back, front, over = (e + (s - e) * q.seated for e, s in zip((back, front, over), self.SEATED))
        local = lambda e: step * round(_between(-85, 85, e - turned - self.swing) / step)
        self.near, self.far, self.lining = (local(back), local(front)), (local(over), local(over)), (local(back), local(over)); self.ahead = -far
        if v.view in ("front", "back"):                         # its edges are left and right here, and each half goes out with its own leg
            side = 1 if v.view == "front" else -1; out = [max(0, side * near), max(0, -side * far)]; a, b = out if side > 0 else out[::-1]; a, b = (step * round(min(40, x * self.PUSH) / step) for x in (a, b))
            left, right = (a, 0), (0, -b); self.near, self.far = (left, right) if side > 0 else (right, left); self.lining = a, -b
        self.wave = round(min(1.0, (abs(stream) + push * .5) / 45) * 4) / 4 * self.WAVE

    def _lies(self):
        v = self.v; return abs(self.lean) > 50 and v.s.floor - v.move(self.waist)[1] < v.HIPS * 1.05

    @staticmethod
    def _way(J): return math.degrees(math.atan2(J['knee'][1] - J['hip'][1], J['knee'][0] - J['hip'][0]))

    def bend(self, outline, edges):
        """A function that moves a point of the part with this ``outline``. ``edges``: the angles of its back and front edge."""
        x0, y0 = self.waist; ring = [q[:2] for q in outline]; ring = list(zip(ring, ring[1:] + ring[:1])); top, low = min(a[1] for a, _ in ring), max(a[1] for a, _ in ring); a, b = edges
        def sides(y):
            y = _between(top + 1, low - 24, y) + .0137           # not exactly at a corner: a side that only touches there is not counted
            xs = [p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1]) for p, q in ring if (p[1] - y) * (q[1] - y) < 0]; return (min(xs), max(xs)) if len(xs) > 1 else (x0, x0)
        belt = sides(y0 + 4)
        def across(x, y): l, r = sides(y); return _between(0, 1, (x - l) / max(1, r - l)) if r > l else .5
        def go(q):
            x, y = q[0], q[1]; d = y - y0
            if d <= 0: return q
            t = across(x, y); g = math.radians(a + (b - a) * t); X = Y = 0; n = 6
            for k in range(n):                                  # along the thread: it turns more the further it is from the belt
                w = g * min(1, d * (k + .5) / n / self.SOFT) ; X -= math.sin(w) * d / n; Y += math.cos(w) * d / n
            deep = _between(0, 1, (d - 60) / 240) ** 2; Y += self.wave * deep * math.sin(t * 9.4 + 1.2)
            root = belt[0] + (belt[1] - belt[0]) * t; wide = x - root; w = g * min(1, d / self.SOFT)      # its width turns with it, so that it keeps its shape
            return self._floor(root + wide * math.cos(w) + X, y0 + Y + wide * math.sin(w)) + tuple(q[2:])
        return go

    def _floor(self, x, y):
        """Cloth that would go through the floor lies on it, away from the body."""
        v = self.v; g = math.radians(v.pose.lean + self.swing); ox, oy = v.move(self.waist); u, w = _spin(x - self.waist[0], y - self.waist[1], g); deep = oy + w - (v.s.floor - 5)
        if deep <= 0: return x, y
        u += math.copysign(deep * .55, u); u, w = _spin(u, w - deep * .97, -g); return self.waist[0] + u, self.waist[1] + w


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
