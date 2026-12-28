"""Fia as named parts on the shared joints. One figure for her three forms."""
from __future__ import annotations

from .._alice_v3 import hands
from .._alice_v3.parts import _step
from .._cast import rig
from .._cast.figure import FOOT_STEP, NAMES, Figure, turned
from .._cast.rig import way
from . import drawing as F

SHIN = .56                                          # the trousers end here on the shin, in the boot
NECK = (-6, -6)


class Placed(rig.Placed):
    VIEWS = F.VIEWS
    HIPS = 262


def figure(look, view, pose=None):
    """Her parts, back to front, and where her joints are."""
    q = pose or rig.Pose(); v = Placed(look, view, q); f = Figure(look, v, NECK); s = v.s; back, side = view == "back", view == "side"
    flow = q.scarf                                  # how far her hair and the coat stream back, in degrees

    def legs():
        for i in (1, 0):
            J, (l1, l2), (g1, g2) = f.leg(i); n = NAMES[i]; l3 = l2 * SHIN; o = 1 if side or (i == 0) != back else -1
            first, second = F.leg_widths(s, side or (i == 0) != back, 1.12 if side else 1); thigh, shin = F.segment(l1, first, 14, 16), F.segment(l3, second, 16)
            f.add(f"{n}_thigh_ink", lambda p: p.edge(thigh, "f_cloth", under=True), J["hip"], g1); f.add(f"{n}_shin_ink", lambda p: p.edge(shin, "f_cloth", under=True), J["knee"], g2)
            f.add(f"{n}_thigh", lambda p: p.shape(thigh, "f_cloth", line=False), J["hip"], g1)
            f.add(f"{n}_shin", lambda p: p.shape(shin, "f_cloth", *[(x, "f_cloth_sh") for x in F.shin_folds(l3, o)], line=False), J["knee"], g2)
            R = v.rest_legs[i]; bend = g2 - way(R["knee"], R["ankle"]); pitch = _step(turned(J["pitch"] - bend), FOOT_STEP)
            f.add(f"{n}_boot", lambda p: F.draw_boot(p, v, i, pitch), J["knee"], bend, "foot", R["knee"])

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); n = NAMES[i]
        f.add(f"{n}_forearm", lambda p: F.draw_forearm(p, v, i, l2), J["elbow"], g, "hang")
        if q.hands[i] == "rest": f.add(f"{n}_hand", lambda p: F.draw_hand(p, v, i), J["wrist"], g * (.3 if abs(turned(g)) < 30 else 1), "hang")
        else:
            def fist(p):
                hands.draw(p, (0, 0), 0, _step(q.rolls[i] if q.rolls[i] is not None else HAND[view][i][0], 15), HAND[view][i][1], q.hands[i], s.hand if hasattr(s, "hand") else 1.3, "f_arm" if look.form == "void" or look.form == "mid" and i == 0 else "f_glove")
            f.add(f"{n}_hand", fist, J["wrist"], g + 90)
        f.add(f"{n}_sleeve", lambda p: F.draw_sleeve(p, v, i, l1), J["shoulder"], u, "hang"); f.add(f"{n}_cuff", lambda p: F.draw_cuff(p, v, i, l1), J["shoulder"], u, "hang")
        if i == 0: f.add("diamonds", lambda p: F.draw_diamonds(p, v), J["wrist"], 0, "hang")

    def hair():
        f.on_head("ponytail", lambda p: F.draw_ponytail(p, v), tuple(v.ponytail[:2]), flow * .5); f.on_head("band_tails", lambda p: F.draw_tails(p, v), tuple(v.tails[:2]), flow)
    skirt = lambda i: f.trunk(f"{NAMES[i]}_skirt", lambda p: F.draw_coat_skirt(p, v, i), v.waist, flow * .4 - q.lean * .5)
    trunk = lambda name, *draw: f.trunk(name, lambda p: [d(p) for d in draw])
    if not back: hair(); f.head("nape", lambda p: F.draw_nape(p, v))
    if view in ("quarter", "side"): arm(1)
    f.trunk("coat_back", lambda p: F.draw_coat_back(p, v), v.waist, flow * .4 - q.lean * .5); trunk("hips_ink", lambda p: F.draw_hips(p, v, ink=True)); legs(); trunk("hips", lambda p: F.draw_hips(p, v))
    if back:
        trunk("chest", lambda p: F.draw_neck(p, v), lambda p: F.draw_coat_chest(p, v, 1), lambda p: F.draw_coat_chest(p, v, 0)); skirt(1); skirt(0)
        trunk("belt", lambda p: F.draw_belt(p, v), lambda p: F.draw_collar(p, v, 1), lambda p: F.draw_collar(p, v, 0)); arm(1); arm(0)
        f.head("nape", lambda p: F.draw_nape(p, v)); f.head("head", lambda p: F.draw_head(p, v)); hair()
    else:
        first = [lambda p: F.draw_belt(p, v)]
        if view == "quarter": first.append(lambda p: F.draw_collar(p, v, 1))
        if view != "front": first.append(lambda p: F.draw_coat_chest(p, v, 1))
        first += [lambda p: F.draw_neck(p, v), lambda p: F.draw_shirt(p, v)]
        if view == "front": first += [lambda p: F.draw_coat_chest(p, v, 1), lambda p: F.draw_collar(p, v, 1)]
        trunk("far_chest", *first); skirt(1); trunk("chest", lambda p: F.draw_coat_chest(p, v, 0)); skirt(0); trunk("collar", lambda p: F.draw_buckle(p, v), lambda p: F.draw_collar(p, v, 0))
        if view == "front": arm(1)
        arm(0); f.head("head", lambda p: F.draw_head(p, v))
    trunk("bits", lambda p: F.draw_bits(p, v))
    return f.parts, v


#: Which side of a closed hand we see: (roll, hand), near then far.
HAND = dict(front=((150, "left"), (210, "right")), quarter=((165, "left"), (235, "right")), side=((180, "left"), (330, "right")), back=((20, "left"), (340, "right")))
