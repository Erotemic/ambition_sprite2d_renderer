"""The joints that the redrawn cast share: a ``Pose`` on the landmarks of one view gives where each part is.

Angles are degrees on the screen: 90 is straight down, 0 is forward. "near" is the right side of the character, index 0.
"""
import math
from dataclasses import dataclass

from .._alice_v3.body import far_along, reach, turn


def way(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


@dataclass(frozen=True)
class Pose:
    """``arms`` and ``legs`` are (near, far). An arm is (upper, lower), a leg is (thigh, shin, foot) with foot 0 flat. None keeps the standing pose."""
    lean: float = 0;  head: float = 0;  root: tuple = (0, 0)
    grounded: bool = True      # the lower foot is ``lift`` above the floor. False: only ``root`` moves him
    lift: float = 0
    arms: tuple = (None, None);  legs: tuple = (None, None)
    stance: tuple = None       # (near, far) as (x of the ankle from the middle of his hips as he stands, pitch, height off the floor): the feet stay when the hips move
    shrug: float = 0           # his shoulders lift when his hands go over his head
    elbow: float = 1           # the near elbow: 1 down and back, -1 up and out
    drive: tuple = None        # where the near fist is, from his hips. It drives the wrench
    guide: tuple = None        # where the far fist is, from his hips, when it is not on the wrench
    hands: tuple = ('rest', 'rest');  rolls: tuple = (None, None)
    tool: str = None           # what the near fist holds: a name in ``items``
    angle: float = 0           # the way of the tool
    tail: float = 66           # how much of the wrench is behind the near fist
    two: float = None          # the far fist holds the wrench this far in front of the near fist
    loose: tuple = None        # the tool is out of his hands: its place from his hips as he stands
    kick: float = 0            # the ram of the rivet gun is back
    other: str = None          # what the far hand holds
    stowed: bool = False       # the handle of the multi-tool is on his belt
    forming: bool = False      # the tool is still light
    seated: float = 0          # how far the body is down on a seat, 0 to 1: the skirt of a coat falls behind the seat
    scarf: float = 0           # the end of the scarf streams back by this many degrees


class Placed:
    """The joints of ``pose`` in ``view``. A character makes a subclass with its own numbers."""

    VIEWS: dict = {}           # the landmarks of each view: ``arms``, ``legs``, ``pelvis`` and what the drawing of the character reads
    GRIP = 40                  # from the wrist to the middle of the fist
    APART = 74                 # two hands on one tool stay this far apart
    HIPS = 238                 # the height of the hips as the character stands

    def __init__(self, a, view, pose):
        v = self.VIEWS[view]; self.a, self.s, self.view, self.name, self.pose = a, a.shape, view, view, pose
        self.__dict__.update({k: x for k, x in v.items() if k not in ('arms', 'legs', 'hips')})
        if 'hips' in v: self.hips = v['hips']
        self.rest_arms, self.rest_legs = v['arms'], v['legs']; q = pose
        self.middle = (sum(self.pelvis[k][0] for k in (0, 1)) / 2 if 'pelvis' in v else sum(J['hip'][0] for J in v['legs']) / 2, self.HIPS); pivot = self.middle; lean = math.radians(q.lean); self._pivot = pivot
        dx, dy = q.root; legs = []
        for J, g in zip(self.rest_legs, q.legs):
            H, K, A = J['hip'], J['knee'], J['ankle']; g = g or (way(H, K), way(K, A), 0)
            P = turn(H, pivot, lean) if abs(q.lean) > 45 else H; h = (P[0] + dx, P[1] + dy); k = far_along(h, g[0], math.dist(H, K)); legs.append(dict(J, hip=h, knee=k, ankle=far_along(k, g[1], math.dist(K, A)), pitch=g[2]))
        rise = 0
        if q.stance:
            goal = [self._ankle(R, pivot[0] + x, g, up) for R, (x, g, up) in zip(self.rest_legs, q.stance)]
            long = [math.dist(R['hip'], R['knee']) + math.dist(R['knee'], R['ankle']) for R in self.rest_legs]
            for J, w, l in zip(legs, goal, long):                   # the hips go down until both feet reach
                rise = max(rise, w[1] - math.sqrt(max(1, (l * .992) ** 2 - (w[0] - J['hip'][0]) ** 2)) - J['hip'][1])
            for J, R, w, (_, g, _) in zip(legs, self.rest_legs, goal, q.stance):
                J['hip'] = (J['hip'][0], J['hip'][1] + rise); J['pitch'] = g
                J['knee'], J['ankle'] = reach(J['hip'], w, math.dist(R['hip'], R['knee']), math.dist(R['knee'], R['ankle']), -1)
        elif q.grounded:                                            # the lower foot stands on the floor
            rise = self.s.floor - q.lift - max(self._sole(J, R) for J, R in zip(legs, self.rest_legs))
            for J in legs:
                for k in ('hip', 'knee', 'ankle'): J[k] = (J[k][0], J[k][1] + rise)
        else:                                                       # the floor is solid
            rise = min(0, self.s.floor - max(self._sole(J, R) for J, R in zip(legs, self.rest_legs)))
            for J in legs:
                for k in ('hip', 'knee', 'ankle'): J[k] = (J[k][0], J[k][1] + rise)
        dy += rise; self.legs = legs; self.root = (dx, dy)
        self.move = move = lambda p: (lambda t: (t[0] + dx, t[1] + dy))(turn(p, pivot, lean))
        arms = []
        for J, g in zip(self.rest_arms, q.arms):
            S, E, W = J['shoulder'], J['elbow'], J['wrist']; g = g or (way(S, E) + q.lean * .3, way(E, W) + q.lean * .3); s = move((S[0], S[1] - q.shrug)); e = far_along(s, g[0], math.dist(S, E))
            arms.append(dict(J, shoulder=s, elbow=e, wrist=far_along(e, g[1], math.dist(E, W))))
        self.arms = arms; self.held = None; self.both = False; at = lambda p: (pivot[0] + dx + p[0], pivot[1] + dy + p[1])
        if q.drive: self._grab(0, at(q.drive), q.elbow)
        if q.tool:
            fist = self.fist(0); self.held = ((pivot[0] + q.loose[0], pivot[1] + q.loose[1]) if q.loose else fist, q.angle)
            if q.two is not None:
                l1, l2 = self._lengths(1); S = arms[1]['shoulder']; k = max(self.APART, q.two); far = lambda k: math.dist(S, far_along(fist, q.angle, k))
                while k > self.APART and far(k) > (l1 + l2 + self.GRIP) * .985: k = max(self.APART, k - 3)
                while far(k) < abs(l1 - l2 - self.GRIP) * 1.15 and k < 188: k += 3
                self.apart = k; goal = far_along(fist, q.angle, k); self._grab(1, goal, 1)
                self.both = math.dist(self.fist(1), goal) < 4               # behind him, the far hand cannot reach: it lets go
        if q.guide and q.two is None: self._grab(1, at(q.guide), 1)

    def _lengths(self, i):
        J = self.rest_arms[i]; return math.dist(J['shoulder'], J['elbow']), math.dist(J['elbow'], J['wrist'])

    def _grab(self, i, target, bend):
        """The fist of arm ``i`` goes to ``target``."""
        l1, l2 = self._lengths(i); J = self.arms[i]; E, F = reach(J['shoulder'], target, l1, l2 + self.GRIP, bend); J['elbow'], J['wrist'] = E, far_along(E, way(E, F), l2)

    def fist(self, i):
        J = self.arms[i]; return far_along(J['wrist'], way(J['elbow'], J['wrist']), self.GRIP)

    def _corners(self, R, pitch):
        """The heel and the toe from the ankle, with the foot turned."""
        a = R['ankle']; return [turn((x - a[0], self.s.floor - a[1]), (0, 0), math.radians(pitch)) for x in R['toe']]

    def _ankle(self, R, x, pitch, up):
        """Where the ankle is when the foot is on the floor at ``x`` and turns on its lower corner."""
        a = R['ankle']; flat = self._corners(R, 0); now = self._corners(R, pitch); j = max((0, 1), key=lambda j: now[j][1]); return x + flat[j][0] - now[j][0], self.s.floor - now[j][1] - up

    def _sole(self, J, R):
        return J['ankle'][1] + max(y for _, y in self._corners(R, J['pitch']))
