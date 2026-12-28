"""Oiler as named parts on the shared joints."""
from __future__ import annotations

from .._alice_v3 import hands
from .._alice_v3.parts import _step
from .._cast import rig
from .._cast.figure import NAMES, Figure, turned
from . import drawing as O


class Placed(rig.Placed):
    VIEWS = O.VIEWS
    HIPS = 330


NECK = dict(front=(-6, -4), quarter=(-6, -4), side=(-8, -4), back=(-2, -4))


def figure(look, view, pose=None):
    """His parts, back to front, and where his joints are."""
    q = pose or rig.Pose(); v = Placed(look, view, q); f = Figure(look, v, NECK[view]); s = v.s

    def legs():
        for i in (1, 0):
            J, (l1, l2), (g1, g2) = f.leg(i); first, second = O.leg_widths(s, i == 0); n = NAMES[i]; l2 *= O.HEM
            thigh, shin = O.segment(l1, first, 24, 20), O.segment(l2, second, 20, 3)
            def lower(p, shin=shin, l2=l2):
                p.shape(shin, "o_cloth", line=False); p.mark([(-20, 4), (l2 * .5, 4), (l2 * .8, 0)], "o_cloth_sh", O.FINE); p.mark([(l2 * .78, -20), (l2 * .72, -4), (l2 * .8, 16)], "o_cloth_sh", O.FINE)
            f.shoe(i, O.draw_shoe); f.ink(f"{n}_thigh_ink", thigh, J["hip"], g1); f.ink(f"{n}_shin_ink", shin, J["knee"], g2)
            f.add(f"{n}_thigh", lambda p, t=thigh: p.shape(t, "o_cloth", line=False), J["hip"], g1); f.add(f"{n}_shin", lower, J["knee"], g2)

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); n = NAMES[i]; held = q.hands[i]
        if held == "rest": f.add(f"{n}_hand", lambda p: O.draw_hand(p, v.thumbs[i], s.hand), J["wrist"], g * (.4 if abs(turned(g)) < 30 else 1), "hang")
        else: f.add(f"{n}_hand", lambda p: hands.draw(p, (0, 0), 0, _step(q.rolls[i] if q.rolls[i] is not None else v.rolls[i], 15), v.sides[i], held, s.hand * .8, "o_skin"), J["wrist"], g + 90)
        f.add(f"{n}_forearm", lambda p: O.draw_forearm(p, s, l2), J["elbow"], g, "hang")
        f.add(f"{n}_sleeve", lambda p: (O.draw_sleeve(p, s, l1), O.draw_roll(p, s, l1)), J["shoulder"], u, "hang")

    if view in ("quarter", "side"): arm(1)
    f.trunk("coat_behind", lambda p: O.draw_coat_behind(p, v)); f.trunk("hips_ink", lambda p: O.draw_hips(p, v, True)); legs(); f.trunk("hips", lambda p: O.draw_hips(p, v))
    if view == "back":
        f.trunk("neck", lambda p: O.draw_neck(p, v)); arm(0); arm(1); f.trunk("coat", lambda p: O.draw_coat(p, v)); f.head("head", lambda p: O.draw_head(p, v)); return f.parts, v
    if view == "quarter": f.trunk("far_coat", lambda p: O.draw_coat(p, v, 1))
    f.trunk("front", lambda p: (O.draw_front(p, v), O.draw_neck(p, v), O.draw_collar(p, v)))
    front = view == "front"; hangs = [abs(turned(f.arm(i)[2][1])) < 40 for i in (0, 1)]          # an arm that bends comes in front of the open coat
    for i in (1, 0):
        if front and hangs[i]: arm(i)
    f.trunk("coat", lambda p: O.draw_coat(p, v, 0 if view == "quarter" else None))
    for i in (1, 0):
        if front and not hangs[i]: arm(i)
    f.head("head", lambda p: O.draw_head(p, v))
    if view != "front": arm(0)
    return f.parts, v
