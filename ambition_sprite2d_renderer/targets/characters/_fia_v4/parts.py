"""Fia as named parts on the shared joints. One figure for her three forms."""
from __future__ import annotations
from dataclasses import replace

from .._alice_v3.parts import _step
from .._cast import cloth, rig
from .._cast.figure import FOOT_STEP, NAMES, Figure, turned
from .._cast.rig import way
from . import drawing as F

COAT_FLOW = 1.5                                     # how much of the stream of her hair the coat takes
SHIN = .56                                          # the trousers end here on the shin, in the boot
NECK = (-6, -6)


class Placed(rig.Placed):
    VIEWS = F.VIEWS
    HIPS = 262


#: The sheet draws her as if she leans back in these views. This many degrees put her head over her feet.
UPRIGHT = dict(quarter=5)


def figure(look, view, pose=None):
    """Her parts, back to front, and where her joints are."""
    q = pose or rig.Pose(); q = replace(q, lean=q.lean + UPRIGHT.get(view, 0)) if abs(q.lean) < 45 else q; v = Placed(look, view, q); f = Figure(look, v, NECK); s = v.s; back, side = view == "back", view == "side"
    flow = q.scarf                                  # how far her hair and the coat stream back, in degrees

    def legs(which=(1, 0)):
        for i in which:
            J, (l1, l2), (g1, g2) = f.leg(i); n = NAMES[i]; l3 = l2 * SHIN; o = 1 if side or (i == 0) != back else -1
            first, second = F.leg_widths(s, side or (i == 0) != back, 1.04 if side else 1); thigh, shin = F.segment(l1, first, 14, 16), F.segment(l3, second, 16)
            f.add(f"{n}_thigh_ink", lambda p: p.edge(thigh, "f_cloth", under=True), J["hip"], g1); f.add(f"{n}_shin_ink", lambda p: p.edge(shin, "f_cloth", under=True), J["knee"], g2)
            f.add(f"{n}_thigh", lambda p: p.shape(thigh, "f_cloth", line=False), J["hip"], g1)
            f.add(f"{n}_shin", lambda p: p.shape(shin, "f_cloth", *[(x, "f_cloth_sh") for x in F.shin_folds(l3, o)], line=False), J["knee"], g2)
            R = v.rest_legs[i]; bend = g2 - way(R["knee"], R["ankle"]); pitch = _step(turned(J["pitch"] - bend), FOOT_STEP)
            f.add(f"{n}_boot", lambda p: F.draw_boot(p, v, i, pitch), J["knee"], bend, "foot", R["knee"])

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); n = NAMES[i]
        f.add(f"{n}_arm_ink", lambda p: p.edge(F.upper_arm(s, l1), "f_skin", under=True), J["shoulder"], u, "hang"); f.add(f"{n}_forearm_ink", lambda p: p.edge(F.forearm(s, l2), "f_skin", under=True), J["elbow"], g, "hang")
        f.add(f"{n}_arm", lambda p: F.draw_upper_arm(p, v, i, l1), J["shoulder"], u, "hang"); f.add(f"{n}_forearm", lambda p: F.draw_forearm(p, v, i, l2), J["elbow"], g, "hang")
        if q.hands[i] == "rest": f.add(f"{n}_hand", lambda p: F.draw_hand(p, v, i), J["wrist"], g * (.3 if abs(turned(g)) < 30 else 1), "hang")
        else:
            def fist(p): F.draw_fist(p, v, i, _step(q.rolls[i] if q.rolls[i] is not None else HAND[view][i][0], 15), HAND[view][i][1], q.hands[i])
            f.add(f"{n}_hand", fist, J["wrist"], g + 90)
        f.add(f"{n}_sleeve", lambda p: F.draw_sleeve(p, v, i, l1 * s.rolled), J["shoulder"], u, "hang"); f.add(f"{n}_cuff", lambda p: F.draw_cuff(p, v, i, l1 * s.rolled), J["shoulder"], u, "hang")
        if i == 0: f.add("diamonds", lambda p: F.draw_diamonds(p, v), J["wrist"], 0, "hang")

    def hair():
        f.on_head("ponytail", lambda p: F.draw_ponytail(p, v), tuple(v.ponytail[:2]), flow * .5); f.on_head("band_tails", lambda p: F.draw_tails(p, v), tuple(v.tails[:2]), flow)
    coat = cloth.Hanging(v, v.waist, flow * COAT_FLOW)
    def skirt(i, top=False):
        if not look.coat:
            return
        pts = F.SKIRT[view][i] or F.COAT_BACK[view]
        def draw(p):
            with cloth.bent(p, coat.bend(pts, coat.far if i else coat.near)): F.draw_coat_skirt(p, v, i)
        def upper(p):                                           # the part at the belt goes over the hips again; a near leg that comes forward covers the far one
            p.out.append(f'<clipPath id="top"><path d="M-300 -60H300V{v.waist[1] + (14 if i and way(v.legs[0]['hip'], v.legs[0]['knee']) < 70 else 62)}H-300Z"/></clipPath><g clip-path="url(#top)">'); draw(p); p.out.append("</g>")
        f.trunk(f"{NAMES[i]}_skirt" + "_top" * top, upper if top else draw, v.waist, coat.swing)
    def lining(p):
        with cloth.bent(p, coat.bend(F.COAT_BACK[view], coat.lining)): F.draw_coat_back(p, v)
    trunk = lambda name, *draw: f.trunk(name, lambda p: [d(p) for d in draw])
    if not back: hair(); f.head("nape", lambda p: F.draw_nape(p, v))
    if view in ("quarter", "side"): arm(1)
    if look.coat:
        f.trunk("coat_back", lining, v.waist, coat.swing)
    trunk("hips_ink", lambda p: F.draw_hips(p, v, ink=True)); turned_view = view in ("quarter", "side")
    if turned_view:                                             # a far leg that comes forward leaves the coat behind it
        ahead = coat.ahead > 24
        if ahead: skirt(1); legs((1, 0))
        else: legs((1,)); skirt(1); legs((0,))
    else: legs()
    trunk("hips", lambda p: F.draw_hips(p, v))
    if back:
        trunk("neck", lambda p: F.draw_neck(p, v))
        trunk("shirt", lambda p: F.draw_shirt(p, v))
        if look.coat:
            trunk("chest", lambda p: F.draw_coat_chest(p, v, 1), lambda p: F.draw_coat_chest(p, v, 0))
            skirt(1)
            skirt(0)
        trunk("belt", lambda p: F.draw_belt(p, v))
        if look.coat:
            trunk("collar", lambda p: F.draw_collar(p, v, 1), lambda p: F.draw_collar(p, v, 0))
        arm(1)
        arm(0)
        f.head("nape", lambda p: F.draw_nape(p, v)); f.head("head", lambda p: F.draw_head(p, v)); hair()
    else:
        trunk("belt", lambda p: F.draw_belt(p, v))
        if look.coat and view == "quarter": trunk("far_collar", lambda p: F.draw_collar(p, v, 1))
        if look.coat and view != "front": trunk("far_chest", lambda p: F.draw_coat_chest(p, v, 1))
        trunk("neck", lambda p: F.draw_neck(p, v))
        trunk("shirt", lambda p: F.draw_shirt(p, v))
        if look.coat and view == "front":
            trunk("far_chest", lambda p: F.draw_coat_chest(p, v, 1), lambda p: F.draw_collar(p, v, 1))
        if not (turned_view and ahead): skirt(1, top=turned_view)
        if look.coat:
            trunk("chest", lambda p: F.draw_coat_chest(p, v, 0))
        skirt(0)
        trunk("buckle", lambda p: F.draw_buckle(p, v))
        if look.coat:
            trunk("collar", lambda p: F.draw_collar(p, v, 0))
        if view == "front": arm(1)
        arm(0); f.head("head", lambda p: F.draw_head(p, v))
    trunk("bits", lambda p: F.draw_bits(p, v))
    return f.parts, v


#: Which side of a closed hand we see: (roll, hand), near then far.
HAND = dict(front=((150, "left"), (210, "right")), quarter=((150, "left"), (300, "right")), side=((155, "left"), (330, "right")), back=((20, "left"), (340, "right")))
