"""The starter hero as named parts on the shared joints of the cast."""
from __future__ import annotations

from .._cast import rig
from .._cast.figure import NAMES, Figure, turned
from .._cast.rig import way
from . import drawing as D


class Placed(rig.Placed):
    VIEWS = D.VIEWS
    HIPS = 192
    GRIP = 14


def figure(look, view, pose=None, *, sweep=None):
    """The parts, back to front, and where the joints are. ``sweep`` is the arc that the blade leaves in the air, in degrees."""
    q = pose or rig.Pose(); v = Placed(look, view, q); s = v.s; f = Figure(look, v, D.NECK)

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); n = NAMES[i]
        if i == 0 and v.held:
            at, angle = v.held
            if sweep: f.add("smear", lambda p: D.draw_smear(p, s, sweep), at, 0.0, (-190, -190, 380, 380))
            f.add("sword", lambda p: D.draw_sword(p, s), at, angle)
        f.add(f"{n}_hand", lambda p: D.draw_hand(p, s, q.hands[i]), J["wrist"], g, "hang")
        f.ink(f"{n}_upper_arm_ink", D.upper_arm(s, l1), J["shoulder"], u); f.ink(f"{n}_forearm_ink", D.forearm(s, l2), J["elbow"], g)
        f.add(f"{n}_upper_arm", lambda p: D.draw_upper_arm(p, s, l1), J["shoulder"], u, "hang"); f.add(f"{n}_forearm", lambda p: D.draw_forearm(p, s, l2), J["elbow"], g, "hang")

    def leg(i):
        J, (l1, l2), (g1, g2) = f.leg(i); n = NAMES[i]; a, b = D.thigh(s, l1), D.shin(s, l2)
        f.ink(f"{n}_thigh_ink", a, J["hip"], g1); f.ink(f"{n}_shin_ink", b, J["knee"], g2)
        f.add(f"{n}_thigh", lambda p: p.shape(a, "sh_trousers", line=False), J["hip"], g1); f.add(f"{n}_shin", lambda p: p.shape(b, "sh_trousers", line=False), J["knee"], g2)
        f.shoe(i, D.draw_boot)

    def push(i):                                                    # a knee that is in front of the hips pushes the edge of the tunic
        J = v.legs[i]; g = turned(90 - way(J["hip"], J["knee"])) + q.lean * .6; return round(max(-1.0, min(1.0, g / 60)) * 6) / 6

    arm(1)
    leg(1); leg(0)
    f.trunk("skirt", lambda p: D.draw_skirt(p, s, push(0), push(1)), v.waist)
    f.trunk("torso", lambda p: D.draw_torso(p, s)); f.trunk("belt", lambda p: D.draw_belt(p, s))
    f.add("scabbard", lambda p: D.draw_scabbard(p, s, look.sheathed), v.move((-34, 156)), 122 + q.lean * (1.0 if q.lean > 0 else 1.3) + 10 * push(0))
    f.on_head("hood_tip", lambda p: D.draw_tip(p, s), (-34, -80), q.scarf)
    f.head("hood_back", lambda p: D.draw_hood_back(p, s)); f.head("face", lambda p: D.draw_face(p, s, look.face)); f.head("fringe", lambda p: D.draw_fringe(p, s)); f.head("hood", lambda p: D.draw_hood(p, s))
    arm(0)
    f.trunk("cowl", lambda p: D.draw_cowl(p, s))
    return f.parts, v
