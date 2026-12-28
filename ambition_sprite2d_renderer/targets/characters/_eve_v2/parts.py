"""Eve as named parts on the shared joints, back to front.

One order holds for all poses. In the quarter and side views her far arm is behind all of her and her near forearm is in front of
all of her; the near sleeve is over her trunk and goes in under the capelet. The cloak has three layers and each has one function
that bends it: ``hanging`` (the long cloak), ``slid`` (the wrap over an arm) and ``lifted`` (the capelet).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .._alice_v3 import hands
from .._alice_v3.parts import _step
from .._cast import cloth, rig
from .._cast.figure import FOOT_STEP, NAMES, Figure, turned
from .._cast.rig import way
from . import drawing as E

CLOAK_REACH = (-560, -560, 1120, 1160)   # how far a streaming cloak can go from her hips
WAIST = 212                    # the long cloak lies on her back down to here, and hangs free below it
BELT = 198                     # the tunic is loose below this
SKIRT_KNEE = 400               # the skirt of the tunic is too short to hang past a knee
SPINE = -30                    # the middle line of the long cloak
HAND = 1.3                     # the size of a hand that is not at rest
RAISED = 55                    # degrees from straight down: from behind, an arm that is higher comes out over the cloak
STEP = 5                       # degrees and units: cloth moves in small steps, so the game keeps few pictures
#: Which side of a hand we see: (roll, hand), near then far.
SEEN = {view: tuple(zip(v["rolls"], v["sides"])) for view, v in E.VIEWS.items()}
#: A palm that strikes: it is bent back at the wrist by this many degrees, and we see it from its edge.
PALM_BEND, PALM_ROLL = -52, (118, 262)


class Placed(rig.Placed):
    VIEWS = E.VIEWS
    HIPS = 296


CLOAK_STEP = 10                # degrees: the long cloak is the largest picture, so it moves in larger steps


#: The room for her head with loose hair, round her neck.
LOOSE = (-250, -280, 440, 400)


def part_way(x, a, b):
    """How far ``x`` is from ``a`` to ``b``, 0 to 1, in quarters."""
    return round(4 * max(0.0, min(1.0, (x - a) / (b - a)))) / 4


# ---- the three layers of the cloak ------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Pose(rig.Pose):
    """The shared pose, with what only her cloak has."""
    ripple: float = None       # where the wave is that runs down a cloak that streams, 0 to 1. None: no wave
    flare: float = 0           # how far both edges of the cloak go out, in degrees
    wrapped: float = 0         # how much the cloak goes round her as she rolls in a ball, 0 to 1


RIPPLE, RIPPLE_LONG, RIPPLE_STEPS = 26, 300, 6       # the wave: its height at the hem, its length, and how many pictures it has
FLAT, ON_TOP = .46, .74        # how thick the cloak is when she lies on it, and when it lies on her back, as a part of what it is when she stands
ROUND_HER = -64                # degrees: the cloak goes this far round her seat in a ball
UNDER_HER = 45                 # this much of the cloak is pressed flat between her and the floor
SHORTEST = .34                 # a cloak that reaches the floor gathers: its length is not less than this
GATHERED = .30                 # how much wider it is when it has gathered
IN_A_BALL = .72                # its length when she rolls: the rest is under her
BLOWN = .40                    # how much wider its hem is when it streams far back


def hanging(v, turns, flow, ripple=None, wrapped=0, flare=0):
    """The bend of the long cloak. Its back edge trails with the back thigh, its front edge goes with the front thigh, it hangs down
    when she leans, and it streams back by ``flow`` degrees. When it is too long for the pose it gathers above the floor, and its hem
    keeps its shape. When she lies, it is flat on her back."""
    lean = turned(v.pose.lean); upright = max(0.0, min(1.0, (100 - abs(lean)) / 55)) * (1 - wrapped); down = -lean * .85 * upright; outline = E.CLOAK[v.name]; xs = [q[0] for pts, *_ in outline for q in pts]; x0, x1 = min(xs), max(xs)
    lying = part_way(abs(lean), 42, 62) * (1 - wrapped) if low_down(v) else 0; down *= 1 - lying
    # what bends it is summed first and then stepped, so that few different cloaks come out
    walking = v.name in ("quarter", "side") and not lying; back, front = (.62 * max(0, *turns), .42 * min(0, *turns) * (1 - wrapped)) if walking else (0, 0); flow = flow * (1 - lying) + ROUND_HER * wrapped; rear, fore, flow = (_step(n, CLOAK_STEP) for n in (down + flow + back + flare, down + flow + front - flare, flow))
    g, (mx, my), (dx, dy) = math.radians(_step(lean, CLOAK_STEP)), v.middle, (_step(n, 4 * STEP) for n in v.root); floor = v.s.floor - 5; phase = None if ripple is None else round(ripple * RIPPLE_STEPS) % RIPPLE_STEPS / RIPPLE_STEPS

    def hung(q, long):
        """A point of the cloth when it is ``long`` of its length, before the floor stops it."""
        x, y = q[0], q[1]; d = (y - WAIST) * long; x = SPINE + (x - SPINE) * (1 - (1 - (FLAT if lean < 0 else ON_TOP)) * lying * min(1, max(0, (y - 60) / 120)))
        if d > 0:
            u = (q[0] - x0) / (x1 - x0); end = rear + (fore - rear) * u; X, Y, n = 0.0, 0.0, 8; a = 0.0
            for k in range(n):                      # it turns bit by bit from the waist down, so there is no corner in it
                s = d * (k + .5) / n; on = min(1.0, s / 120); a = math.radians(end * on * on * (3 - 2 * on) + flow * .35 * s / 320); X -= math.sin(a) * d / n; Y += math.cos(a) * d / n
            wide = (x - SPINE) * (1 + (GATHERED * (1 - long) * (not wrapped) + BLOWN * max(0, min(1, flow / 50))) * min(1, d / 200)); off = 0 if phase is None else RIPPLE * min(1, d / 260) ** 1.4 * math.sin(2 * math.pi * (d / RIPPLE_LONG - phase) + u * 1.6)
            x, y = SPINE + X + (wide + off) * math.cos(a * .5), WAIST + Y + (wide + off) * math.sin(a * .5)
        return x, y

    def deep(x, y): return my + (x - mx) * math.sin(g) + (y - my) * math.cos(g) + dy - floor

    long = 1 - (1 - IN_A_BALL) * wrapped
    if not wrapped:
        low = [q for pts, *_ in outline for q in pts if q[1] > WAIST]
        while long > SHORTEST and max(deep(*hung(q, long)) for q in low) > UNDER_HER * lying: long -= .06

    def bend(q):
        x, y = hung(q, long); w = deep(x, y)
        if w > 0: x, y = x - w * math.sin(g), y - w * math.cos(g)
        return (x, y) + tuple(q[2:])
    return bend


def low_down(v):
    """If she is on the floor: her hips are near it."""
    return v.HIPS + v.root[1] > v.s.floor - 190


def slid(v, i, k):
    """The bend of the wrap over arm ``i``: ``k`` 0 is over the arm, 1 is up at the shoulder."""
    sx, top = v.rest_arms[i]["shoulder"][0], 92
    return lambda q: (q[0] + (sx - q[0]) * .3 * k * min(1, max(0, (q[1] - top) / 60)), q[1] if q[1] < top else top + (q[1] - top) * (1 - .78 * k)) + tuple(q[2:])


def lifted(v, i, k):
    """The bend of the capelet over arm ``i``: its rim goes up and out by ``k`` when the arm goes up."""
    out = -1 if v.rest_arms[i]["shoulder"][0] < v.middle[0] else 1
    return lambda q: (q[0] + out * 7 * k * max(0, (q[1] - 40) / 70), q[1] - .34 * k * max(0, q[1] - 40)) + tuple(q[2:])


# ---- her ---------------------------------------------------------------------------------------------------------------------------


def figure(look, view, pose=None):
    """Her parts, back to front, and where her joints are."""
    q = pose or rig.Pose(); v = Placed(look, view, q); f = Figure(look, v, (sum(v.neck) / 2, -4)); s = v.s; turned_view, back = view in ("quarter", "side"), view == "back"
    turns = [cloth.turn_of(way(J["hip"], J["knee"]) - q.lean * .5, way(R["hip"], R["knee"])) for J, R in zip(v.legs, v.rest_legs)]
    up = [abs(turned(way(J["shoulder"], J["elbow"]) - 90)) for J in v.arms]                       # each upper arm, from straight down
    moved = [abs(turned(way(J["shoulder"], J["elbow"]) - way(R["shoulder"], R["elbow"]) - q.lean * .5)) for J, R in zip(v.arms, v.rest_arms)]
    trunk = lambda name, *draw: f.trunk(name, lambda p: [d(p) for d in draw])

    def bent(bend, draw):
        def go(p):
            with cloth.bent(p, bend): draw(p)
        return go

    def cloak():
        if look.cloak: f.add("cloak", bent(hanging(v, turns, q.scarf, getattr(q, "ripple", None), getattr(q, "wrapped", 0), getattr(q, "flare", 0)), lambda p: [E.cloth(p, *piece) for piece in E.CLOAK[view]]), v.move(v.middle), q.lean, CLOAK_REACH, v.middle)

    def leg(i):
        J, (l1, l2), (g1, g2) = f.leg(i); n = NAMES[i]; thigh, shin = E.leg_shapes(s, (i == 0) != back, l1, l2); o = -1 if turned_view or (i == 0) == back else 1
        f.ink(f"{n}_thigh_ink", thigh, J["hip"], g1); f.ink(f"{n}_shin_ink", shin, J["knee"], g2)
        f.add(f"{n}_thigh", lambda p: p.shape(thigh, "e_cloth", line=False), J["hip"], g1); f.add(f"{n}_shin", lambda p: p.shape(shin, "e_cloth", *[(x, "e_cloth_sh") for x in E.shin_folds(l2, o)], line=False), J["knee"], g2)
        R = v.rest_legs[i]; bend = g2 - way(R["knee"], R["ankle"]); pitch = _step(turned(J["pitch"] - bend), FOOT_STEP)
        f.add(f"{n}_boot", lambda p: E.draw_boot(p, v, i, pitch), J["knee"], bend, "foot", R["knee"])

    def sleeve(i):
        J, (l1, _), (u, _) = f.arm(i); f.add(f"{NAMES[i]}_sleeve", lambda p: E.draw_sleeve(p, s, l1, part_way(up[i], 60, 130)), J["shoulder"], u, "hang")

    def forearm(i):
        J, (l1, l2), (u, g) = f.arm(i); n, shape = NAMES[i], q.hands[i]
        if shape == "rest": f.add(f"{n}_hand", lambda p: E.draw_hand(p, v.thumbs[i], s.hand), J["wrist"], g * .4 if abs(turned(g)) < 25 else g, "hang")
        else:
            roll, side = SEEN[view][i]; palm = shape == "palm"
            behind = palm and abs(turned(g + 90)) > 90; bend = -PALM_BEND if behind else PALM_BEND       # the fingers go up on both sides of her
            if palm: roll = PALM_ROLL[1 - i if behind else i]
            f.add(f"{n}_hand", lambda p: hands.draw(p, (0, 0), 0, roll if q.rolls[i] is None else _step(q.rolls[i], 15), side, "open" if palm else shape, HAND, "e_skin"), J["wrist"], g + 90 + (bend if palm else 0))
        f.add(f"{n}_forearm", lambda p: E.draw_forearm(p, s, l2), J["elbow"], g, "hang"); f.add(f"{n}_cuff", lambda p: E.draw_cuff(p, s, l1), J["shoulder"], u, "hang")

    def wrap(i):
        """The cloth over an arm. It slides up as the arm moves, and it is out of the way before the arm reaches out."""
        k = max(part_way(moved[i], 14, 58), .5 * (low_down(v) and abs(turned(q.lean)) > 50))
        if look.cloak and i < len(E.WRAP[view]) and k < 1: trunk(f"{NAMES[i]}_wrap", bent(slid(v, i, k), lambda p: E.cloth(p, *E.WRAP[view][i])))

    def capelet(i):
        if look.cloak and i < len(E.CAPELET[view]): trunk(f"{NAMES[i]}_capelet", bent(lifted(v, i, part_way(up[i] if not back else max(up), 45, 140)), lambda p: E.cloth(p, *E.CAPELET[view][i])))

    def skirt(i):
        """A panel of the tunic: it moves a little with its own thigh. From the side one panel lies over both."""
        if i >= len(E.SKIRT[view]): return
        xs = [p[0] for p in E.SKIRT[view][i][0]]; spread = cloth.Spread(turns); own = (spread.whole if view == "side" else lambda a, b: spread.half(i, a, b))(min(xs), max(xs)) if turned_view else lambda x: 0
        trunk(f"{NAMES[i]}_skirt", bent(cloth.drape(BELT, SKIRT_KNEE, lambda x: .5 * own(x)), lambda p: E.draw_skirt(p, v, i)))

    head = lambda: f.head("head", lambda p: E.draw_head(p, v), "head" if look.hood else LOOSE); collar_roll = lambda: look.hood or not look.cloak or trunk("hood_down", lambda p: E.draw_hood_down(p, v))
    if back:
        out = [u > RAISED for u in up]
        for i in (1, 0): out[i] or (sleeve(i), forearm(i))
        trunk("hips_ink", lambda p: E.draw_hips(p, v, ink=True)); leg(1); leg(0); trunk("hips", lambda p: E.draw_hips(p, v)); skirt(0); trunk("tunic", lambda p: E.draw_bodice(p, v), lambda p: E.draw_belt(p, v)); cloak()
        for i in (1, 0): out[i] and (sleeve(i), forearm(i))
        capelet(0); collar_roll(); head(); return f.parts, v
    cloak()
    if turned_view: sleeve(1); forearm(1)
    trunk("hips_ink", lambda p: E.draw_hips(p, v, ink=True)); leg(1); leg(0); trunk("hips", lambda p: E.draw_hips(p, v)); skirt(1); skirt(0)
    trunk("tunic", lambda p: E.draw_bodice(p, v), lambda p: E.draw_belt(p, v), lambda p: E.draw_pouch(p, v), lambda p: E.draw_collar(p, v))
    if view == "front": sleeve(1)
    wrap(1); sleeve(0); wrap(0); collar_roll(); capelet(1); capelet(0); head(); look.cloak and trunk("star", lambda p: E.draw_star(p, v))
    if view == "front": forearm(1)
    forearm(0)
    return f.parts, v
