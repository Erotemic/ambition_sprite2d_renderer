"""Galwah Twist as named parts on the shared joints."""
from __future__ import annotations

from .._alice_v3 import hands
from .._alice_v3.parts import _step
from .._cast import rig
from .._cast.figure import NAMES, Figure, turned
from . import drawing as G

hands.HANDS.setdefault("point", hands.M.HandPose((.02, 1, 1, 1), .95, spread=-.4, thumb_cross=1))   # the first finger is out

NECK = dict(front=(1, -4), quarter=(-14, -4), side=(2, -4), back=(0, -4))      # the head turns about this


class Placed(rig.Placed):
    HIPS = 250

    def __init__(self, a, view, pose):
        self.VIEWS = G.views(a.shape); super().__init__(a, view, pose)


def figure(look, view, pose=None):
    """His parts, back to front, and where his joints are."""
    q = pose or rig.Pose(); v = Placed(look, view, q); f = Figure(look, v, NECK[view]); s = v.s; back = view == "back"
    flow = q.scarf                                  # how far his hair and the coat stream back, in degrees

    def legs():
        for i in (1, 0):
            J, (l1, l2), (g1, g2) = f.leg(i); n = NAMES[i]; f.shoe(i, G.draw_shoe); bend = _step(turned(J["pitch"] - g2 + rig.way(v.rest_legs[i]["knee"], v.rest_legs[i]["ankle"])), 3)
            f.ink(f"{n}_thigh_ink", G.thigh(v, l1), J["hip"], g1); f.ink(f"{n}_shin_ink", G.shin(v, l2, bend), J["knee"], g2)
            f.add(f"{n}_thigh", lambda p: G.draw_thigh(p, v, i, l1), J["hip"], g1); f.add(f"{n}_shin", lambda p: G.draw_shin(p, v, i, l2, bend), J["knee"], g2)

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); n = NAMES[i]; held = q.hands[i]; R = v.rest_arms[i]; raised = view != "side" and abs(turned(u + 90 - rig.way(R["shoulder"], R["elbow"]))) > 50
        if held == "rest": f.add(f"{n}_hand", lambda p: G.draw_hand(p, v, i), J["wrist"], g * (.4 if abs(turned(g)) < 30 else 1), "hang")
        else: f.add(f"{n}_hand", lambda p: hands.draw(p, (0, 0), 0, _step(q.rolls[i] if q.rolls[i] is not None else v.rolls[i], 15), v.sides[i], held, s.hand * 1.18, "g_skin"), J["wrist"], g + 90)
        def sleeve_ink(p):
            """At his side the shoulder has only a seam, so the line stops there. Seen from the side, or raised, it goes all round."""
            outer, inner, hole = G.sleeve(v, i, l1, raised); whole = raised or view == "side"; path = outer + inner + (hole[1:-1] if whole else [])
            p.out.append(f'<path d="{G.smooth(path, whole)}" fill="none" stroke="{G.INK}" stroke-width="{look.line * 2}" stroke-linecap="butt"/>')
        f.add(f"{n}_sleeve_ink", sleeve_ink, J["shoulder"], u, "hang"); f.ink(f"{n}_forearm_ink", [(y, -x, *e) for x, y, *e in G.forearm(v, l2)], J["elbow"], g + 90)
        f.add(f"{n}_sleeve", lambda p: G.draw_sleeve(p, v, i, l1, raised), J["shoulder"], u, "hang"); f.add(f"{n}_forearm", lambda p: G.draw_forearm(p, v, i, l2), J["elbow"], g, "hang")
        f.add(f"{n}_cuff", lambda p: G.draw_cuff(p, v, i, l2), J["elbow"], g, "hang")

    def swing(i):
        """A half of the skirt trails, hangs down when he leans, goes back with the thigh behind it, and opens for a thigh that goes forward."""
        g = q.lean * -.5 + flow * .4
        if view in ("quarter", "side"):
            J, R = v.legs[i], v.rest_legs[i]; out = turned(rig.way(J["hip"], J["knee"]) - rig.way(R["hip"], R["knee"])); g += max(0, out) * .3 + max(0, -out) * .12
        return max(-8, min(38, g))

    def hair():
        lag = flow * .3 if view in ("quarter", "side") else 0; at = v.skull
        f.on_head("back_hair_ink", lambda p: G.draw_hair_ink(p, v, "back"), at, -lag); f.head("hair_ink", lambda p: G.draw_hair_ink(p, v, "front"))
        f.head("skull", lambda p: G.draw_skull(p, v)); f.on_head("back_hair", lambda p: G.draw_locks(p, v, "back"), at, -lag)

    trunk = lambda name, *draw: f.trunk(name, lambda p: [d(p, v) for d in draw])
    both = lambda draw, *sides: [lambda p, v, i=i: draw(p, v, i) for i in sides or (1, 0)]
    skirt = lambda i: f.trunk(f"{NAMES[i]}_skirt", lambda p: G.draw_coat_skirt(p, v, i), v.waist, swing(i))
    if view in ("quarter", "side"): arm(1)
    if not back: hair()
    f.trunk("coat_back", lambda p: G.draw_coat_back(p, v), v.waist, swing(0)); trunk("hips_ink", lambda p, v: G.draw_hips(p, v, True)); legs(); trunk("hips", G.draw_hips)
    if back:
        trunk("neck", G.draw_neck); trunk("chest", *both(G.draw_coat_chest)); skirt(1); skirt(0); trunk("half_belt", G.draw_half_belt, *both(G.draw_collar, 0)); arm(1); arm(0); hair(); f.head("head", lambda p: G.draw_head(p, v))
        return f.parts, v
    trunk("shirt", G.draw_collar_inside, G.draw_neck, *([] if view == "side" else both(G.draw_collar, 1)), G.draw_shirt, G.draw_belt); trunk("far_chest", *both(G.draw_coat_chest, 1), *both(G.draw_lapel, 1), *both(G.draw_buttons, 1)); skirt(1)
    trunk("chest", *both(G.draw_coat_chest, 0), *both(G.draw_lapel, 0), *both(G.draw_buttons, 0), G.draw_buckle); skirt(0); trunk("collar", *both(G.draw_collar, 0))
    f.head("head", lambda p: G.draw_head(p, v))
    if view == "front": arm(1)
    arm(0)
    return f.parts, v
