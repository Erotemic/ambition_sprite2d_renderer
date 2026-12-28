"""General Earl as named parts on the shared joints."""
from __future__ import annotations

from .._cast import rig
from .._cast.figure import NAMES, Figure, turned
from .._cast.rig import way
from . import drawing as E

EPAULETTE = (.35, 30)                               # an epaulette follows this much of the turn of the upper arm, up to this many degrees


class Placed(rig.Placed):
    VIEWS = E.VIEWS
    HIPS = 208
    GRIP = 28
    APART = 60


def figure(look, view, pose=None):
    """His parts, back to front, and where his joints are."""
    q = pose or rig.Pose(); v = Placed(look, view, q); H = E.HEADS[view]; f = Figure(look, v, H["neck"]); s = v.s; turned_view = view in ("quarter", "side")
    trunk = lambda name, draw: f.trunk(name, lambda p: draw(p, v))

    def legs():
        k = v.leg_girth
        for i in (1, 0):
            J, (l1, l2), (g1, g2) = f.leg(i); n = NAMES[i]; thigh, shin = E.thigh_outline(s, l1, k), E.shin_outline(s, l2, k)
            f.ink(f"{n}_thigh_ink", thigh, J["hip"], g1); f.ink(f"{n}_shin_ink", shin, J["knee"], g2)
            f.add(f"{n}_thigh", lambda p: p.shape(thigh, "e_black", line=False), J["hip"], g1); f.add(f"{n}_shin", lambda p: p.shape(shin, "e_black", line=False), J["knee"], g2)
            f.shoe(i, E.draw_boot)

    def epaulette(i):
        if not v.epaulettes[i]: return
        J, R = v.arms[i], v.rest_arms[i]; k, most = EPAULETTE; g = turned(way(J["shoulder"], J["elbow"]) - way(R["shoulder"], R["elbow"]) - q.lean); g = max(-most, min(most, g * k))
        f.add(f"{NAMES[i]}_epaulette", lambda p: E.draw_epaulette(p, v, i), J["shoulder"], q.lean + g, "hang", R["shoulder"])

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); w, o, n = v.girth[i], v.out[i], NAMES[i]
        f.add(f"{n}_hand", lambda p: E.draw_hand(p, s, o, v.hand_look, q.hands[i]), J["wrist"], g, "hang")
        f.ink(f"{n}_upper_arm_ink", E.upper_arm_outline(s, l1, w), J["shoulder"], u); f.ink(f"{n}_forearm_ink", E.forearm_outline(s, l2, w), J["elbow"], g)
        f.add(f"{n}_upper_arm", lambda p: E.draw_upper_arm(p, s, l1, o, w), J["shoulder"], u, "hang"); f.add(f"{n}_forearm", lambda p: E.draw_forearm(p, s, l2, o, w), J["elbow"], g, "hang")
        f.add(f"{n}_crease", lambda p: E.draw_crease(p, s, l1, o, w), J["shoulder"], u, "hang")

    def skirt():
        g = [turned(way(J["hip"], J["knee"])) - q.lean for J in v.legs] if turned_view else [90]; push = lambda k: round(max(0, min(1, k)) * 5) / 5
        up = push((max(g) - 115) / 60), push((65 - min(g)) / 60); swing = -q.lean * .5; add = lambda name, draw: f.trunk(name, draw, v.waist, swing)
        add("skirt", lambda p: E.draw_skirt(p, v, up)); add("gold_star", lambda p: E.draw_order(p, v, 0, up)); add("silver_star", lambda p: E.draw_order(p, v, 1, up))

    if turned_view: arm(1)
    legs(); skirt(); trunk("torso", E.draw_torso); trunk("belt", E.draw_belt); trunk("belt_keeper", E.draw_belt_keeper)
    trunk("ribbons", E.draw_ribbons); trunk("medals", E.draw_medals); trunk("star_medals", E.draw_star_medals); trunk("sash", E.draw_sash); trunk("buckle", E.draw_buckle)
    if not turned_view: arm(1); arm(0)
    trunk("collar_back", E.draw_collar_back); f.head("head", lambda p: E.draw_head(p, v)); f.on_head("cap", lambda p: E.draw_cap(p, v), (H["neck"][0], -150)); trunk("collar", E.draw_collar); epaulette(1)
    if turned_view: arm(0)
    epaulette(0)
    return f.parts, v
