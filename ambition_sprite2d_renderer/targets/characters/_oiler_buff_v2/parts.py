"""Oiler at full power as named parts on the shared joints."""
from __future__ import annotations

from .._cast import rig
from .._cast.figure import NAMES, Figure, turned
from . import drawing as O


class Placed(rig.Placed):
    VIEWS = O.VIEWS
    HIPS = 300
    GRIP = 44


def figure(look, view, pose=None):
    """His parts, back to front, and where his joints are."""
    q = pose or rig.Pose(); v = Placed(look, view, q); f = Figure(look, v, (O.HEAD[view], 0)); s = v.s

    def legs():
        for i in (1, 0):
            J, (l1, l2), (g1, g2) = f.leg(i); w, o, n = v.stout[i], v.leg_out[i], NAMES[i]
            f.add(f"{n}_ankle", lambda p: O.draw_ankle(p, s, l2, w, o), J["knee"], g2); f.shoe(i, O.draw_shoe)
            f.ink(f"{n}_thigh_ink", O.thigh_outline(s, l1, w, o), J["hip"], g1); f.ink(f"{n}_shin_ink", O.shin_outline(s, l2, w, o), J["knee"], g2)
            f.add(f"{n}_thigh", lambda p: O.draw_thigh(p, s, l1, w, o), J["hip"], g1); f.add(f"{n}_shin", lambda p: O.draw_shin(p, s, l2, w, o), J["knee"], g2)
            f.add(f"{n}_rag", lambda p: O.draw_thigh_rag(p, s, l1, w, o), J["hip"], g1); f.add(f"{n}_knee_hole", lambda p: O.draw_knee_hole(p, s, *v.knees[i], o), J["knee"], g2)

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); w, o, n = v.girth[i], v.out[i], NAMES[i]
        f.add(f"{n}_fist", lambda p: O.draw_fist(p, s, o, v.fist_look), J["wrist"], g * (.2 if abs(turned(g)) < 25 else 1), "hang")
        f.ink(f"{n}_arm_ink", O.upper_arm_outline(s, l1, o, w), J["shoulder"], u)
        f.add(f"{n}_forearm", lambda p: O.draw_forearm(p, s, l2, o, w), J["elbow"], g, "hang"); f.add(f"{n}_upper_arm", lambda p: O.draw_upper_arm(p, s, l1, o, w, v.joined), J["shoulder"], u, "hang")

    if view == "side": arm(1)
    f.trunk("hips_ink", lambda p: O.draw_hips(p, v, True)); legs(); f.trunk("hips", lambda p: O.draw_hips(p, v))
    if view == "quarter": arm(1)
    f.trunk("trunk", lambda p: (O.draw_torso(p, v), O.draw_belt(p, v)))
    if view in ("front", "back"): arm(1); arm(0)
    f.trunk("neck", lambda p: O.draw_neck(p, v)); f.head("head", lambda p: O.draw_head(p, v))
    if view in ("quarter", "side"): arm(0)
    return f.parts, v
