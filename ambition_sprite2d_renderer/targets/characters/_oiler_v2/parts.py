"""Oiler as named parts on the shared joints."""
from __future__ import annotations

import math

from .._alice_v3 import hands
from .._alice_v3.parts import _step
from .._cast import cloth, rig
from .._cast.figure import NAMES, Figure, turned
from .._cast.rig import way
from . import drawing as O


class Placed(rig.Placed):
    VIEWS = O.VIEWS
    HIPS = 330


WAIST, KNEE = 205, 262                             # the coat and the apron swing below his belt, and hang down past his knee
NECK = dict(front=(-6, -4), quarter=(-6, -4), side=(-8, -4), back=(-2, -4))


TUCKED = 58                                         # degrees from his body that both thighs are up, in a roll
MOST_LIFTED = 48                                    # degrees: a raised thigh takes the apron up this far
COAT_FLOW = 1.2                                     # how much of the stream of the row his coat takes


class Coat(cloth.Hanging):
    """His coat is one piece from the collar to the hem, so its angles are from the body and the part itself does not swing."""
    swing = property(lambda self: 0, lambda self, angle: None)
    ROLLS = 55                                      # degrees: from here on he rolls or lies, and the coat stays round his legs

    def _lies(self): return abs(self.lean) > self.ROLLS


SEAT, WRAP = (34, 285), 122                         # the middle of the ball that he is in a roll, and how far round it the coat goes, in degrees


def round_seat(k):
    """A function that lays the coat round his seat and under his thighs. ``k``: how much of a ball he is, 0 to 1."""
    x0, y0 = SEAT; drop, long = y0 - WAIST, 485 - WAIST
    def go(q):
        x, y = q[0], q[1]; d = y - WAIST
        if d <= 0: return q
        flare = min(1, d / drop); r = max(5, x0 - (x + 22 * flare * k * (x < -50))); on = max(0, d - drop) / (long - drop); g = math.radians(WRAP * k * on)
        r = r + (max(r, 5) * .86 - r) * on * k; return (x0 - r * math.cos(g), WAIST + min(d, drop) + max(0, d - drop) * (1 - k) + r * math.sin(g)) + tuple(q[2:])
    return go


def figure(look, view, pose=None):
    """His parts, back to front, and where his joints are."""
    q = pose or rig.Pose(); v = Placed(look, view, q); v.stream = 5 * round(q.scarf / 5); f = Figure(look, v, NECK[view]); s = v.s

    turns = [cloth.turn_of(way(J["hip"], J["knee"]) - q.lean * .5, way(R["hip"], R["knee"])) for J, R in zip(v.legs, v.rest_legs)]; spread = cloth.Spread(turns); side = view in ("quarter", "side")
    ends = lambda pts: (min(a[0] for a in pts), max(a[0] for a in pts))

    all_round = ends([a for pts in v.coats for a in pts])
    lifted = max(-MOST_LIFTED, spread.front * spread.FRONT); apron = lambda x: lifted * (.4 + .6 * max(0, min(1, (x + 10) / 60)))       # from the side: the thigh in front pushes its front edge
    coat = Coat(v, (v.middle[0], WAIST), q.scarf * COAT_FLOW)
    folds = [cloth.turn_of(way(J["hip"], J["knee"]) - q.lean, way(R["hip"], R["knee"])) for J, R in zip(v.legs, v.rest_legs)]; tucked = view == "side" and max(folds) < -TUCKED     # rolled up: the coat goes round his seat
    folded = min(1.0, (-max(folds) - TUCKED + 25) / 60); ball = round_seat(folded)
    open_coat = lambda pts, edges: ball if tucked else coat.bend(pts, edges)
    if view == "quarter": pushed = cloth.STEP * round(min(coat.far[0], spread.half(1, 0, 1)(1) * cloth.FOLLOW) / cloth.STEP); coat.far = (pushed, pushed)       # the far half goes out with the far thigh, as the apron does

    def hanging(track, draw, bend_of, top=False):
        """Cloth that ``bend_of`` moves from the belt down. ``top``: only what is above his hips, over them again."""
        def bend(p):
            if not bend_of: return draw(p)
            with cloth.bent(p, bend_of): draw(p)
        def upper(p):
            p.out.append(f'<clipPath id="top"><path d="M-300 -60H300V{WAIST + 150}H-300Z"/></clipPath><g clip-path="url(#top)">'); bend(p); p.out.append("</g>")
        f.trunk(track, upper if top else bend)

    def legs(which=(1, 0)):
        for i in which:
            J, (l1, l2), (g1, g2) = f.leg(i); first, second = O.leg_widths(s, i == 0, side); n = NAMES[i]; l2 *= O.HEM
            thigh, shin = O.segment(l1, first, 24, 20), O.segment(l2, second, 20, 3)
            def lower(p, shin=shin, l2=l2):
                p.shape(shin, "o_cloth", line=False); p.mark([(-20, 4), (l2 * .5, 4), (l2 * .8, 0)], "o_cloth_sh", O.FINE); p.mark([(l2 * .78, -20), (l2 * .72, -4), (l2 * .8, 16)], "o_cloth_sh", O.FINE)
            f.shoe(i, O.draw_shoe); f.ink(f"{n}_thigh_ink", thigh, J["hip"], g1); f.ink(f"{n}_shin_ink", shin, J["knee"], g2)
            f.add(f"{n}_thigh", lambda p, t=thigh: p.shape(t, "o_cloth", line=False), J["hip"], g1); f.add(f"{n}_shin", lower, J["knee"], g2)

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); n = NAMES[i]; held = q.hands[i]
        # The fist can cross the sleeve when the elbow bends.
        f.add(f"{n}_sleeve", lambda p: O.draw_sleeve(p, s, l1), J["shoulder"], u, "hang")
        if held == "rest": f.add(f"{n}_hand", lambda p: O.draw_hand(p, v.thumbs[i], s.hand), J["wrist"], g * (.4 if abs(turned(g)) < 30 else 1), "hang")
        else: f.add(f"{n}_hand", lambda p: hands.draw(p, (0, 0), 0, _step(q.rolls[i] if q.rolls[i] is not None else v.rolls[i], 15), v.sides[i], held, s.hand * .8, "o_skin"), J["wrist"], g + 90)
        f.add(f"{n}_forearm", lambda p: O.draw_forearm(p, s, l2), J["elbow"], g, "hang")
        f.add(f"{n}_roll", lambda p: O.draw_roll(p, s, l1), J["shoulder"], u, "hang")

    if view in ("quarter", "side"): arm(1)
    hanging("coat_behind", lambda p: O.draw_coat_behind(p, v), open_coat(v.behind or v.coats[0], coat.lining)); f.trunk("hips_ink", lambda p: O.draw_hips(p, v, True))
    if view == "quarter": legs((1,)); hanging("far_coat_low", lambda p: O.draw_coat(p, v, 1), open_coat(v.coats[1], coat.far)); legs((0,))
    else: legs()
    f.trunk("hips", lambda p: O.draw_hips(p, v))
    f.trunk("shirt", lambda p: O.draw_shirt(p, v))
    f.trunk("neck", lambda p: O.draw_neck(p, v))
    if view == "back":
        f.trunk("belt", lambda p: O.draw_belt(p, v))
        arm(0); arm(1); hanging("coat", lambda p: O.draw_coat(p, v), open_coat(v.coats[0], coat.lining)); f.head("head", lambda p: O.draw_head(p, v)); return f.parts, v
    if view == "quarter": hanging("far_coat", lambda p: O.draw_coat(p, v, 1), open_coat(v.coats[1], coat.far), top=True)
    f.trunk("collar", lambda p: O.draw_collar(p, v))
    hanging("front", lambda p: O.draw_front(p, v), ball if tucked and folded > .7 else cloth.drape(WAIST, KNEE, apron if view == "side" else spread.lining(*all_round)) if side else None)
    f.trunk("belt", lambda p: O.draw_belt(p, v))
    front = view == "front"; hangs = [abs(turned(f.arm(i)[2][1])) < 40 for i in (0, 1)]          # an arm that bends comes in front of the open coat
    for i in (1, 0):
        if front and hangs[i]: arm(i)
    if front: hanging("coat_far", lambda p: O.draw_coat(p, v, 1), open_coat(v.coats[1], coat.far))
    hanging("coat", lambda p: O.draw_coat(p, v, None if side and view == "side" else 0), open_coat(v.coats[0], coat.near))
    for i in (1, 0):
        if front and not hangs[i]: arm(i)
    f.head("head", lambda p: O.draw_head(p, v))
    if view != "front": arm(0)
    return f.parts, v
