"""Sybil as named parts on the shared joints."""
from __future__ import annotations

from .._alice_v3 import hands
from .._alice_v3.parts import _step
from .._cast import cloth, rig
from .._cast.figure import NAMES, Figure, turned
from .._cast.rig import way
from . import drawing as M, wardrobe as W

#: Which side of a closed or open hand we see: (roll, hand), near then far.
HAND = dict(front=((110, "left"), (250, "right")), quarter=((165, "left"), (235, "right")), side=((180, "left"), (330, "right")), back=((250, "right"), (110, "left")), rear=((200, "left"), (180, "right")))
HANGS = 26                                           # degrees: how far a sleeve that hangs can swing
HEAD_AT = dict(front=(0, -8), quarter=(-20, -8), side=(-32, -8), back=(0, -8), rear=(0, -8))      # where her head turns on her neck


class Placed(rig.Placed):
    VIEWS = M.VIEWS
    HIPS = 236


def figure(look, view, pose=None):
    """Her parts, back to front, and where her joints are."""
    q = pose or rig.Pose(); v = Placed(look, view, q); f = Figure(look, v, HEAD_AT[view]); s = v.s; back, turned_view = view == "back", view in ("quarter", "side", "rear")
    outfit = look.outfit; cut = outfit.cut if look.tunic else None; plain = cut in (None, "tunic"); coat = cut in W.LONG; suit = cut == "suit"
    trunk = lambda name, *draw: f.trunk(name, lambda p: [d(p) for d in draw]); hem = cloth.Hanging(v, v.waist, q.scarf * .4)

    def ink(track, outline, point, angle):
        """The line round a limb that hangs along +y: behind all the colour of the limb, so a joint has no line across it."""
        f.add(track, lambda p: p.out.append(f'<path d="{M.smooth(outline)}" fill="{M.INK}" stroke="{M.INK}" stroke-width="{look.line * 2}"/>'), point, angle, "hang")

    def legs(which=(1, 0)):
        for i in which:
            J, (l1, l2), (g1, g2) = f.leg(i); n = NAMES[i]; thigh, shin = M.thigh(v, l1), M.shin(v, l2); o = -1 if turned_view or (i == 0) != back else 1
            f.shoe(i, W.draw_foot if suit else M.draw_shoe); ink(f"{n}_thigh_ink", thigh, J["hip"], g1 - 90); ink(f"{n}_shin_ink", shin, J["knee"], g2 - 90)
            f.add(f"{n}_thigh", lambda p: p.shape(thigh, "sy_cloth", line=False), J["hip"], g1 - 90, "hang"); f.add(f"{n}_shin", lambda p: p.shape(shin, "sy_cloth", line=False) if suit else M.draw_shin(p, v, l2, o), J["knee"], g2 - 90, "hang")
            if suit: f.add(f"{n}_stripe", lambda p: W.draw_stripe(p, l1, o), J["hip"], g1 - 90, "hang"); f.add(f"{n}_low_stripe", lambda p: W.draw_stripe(p, l2 - 8, o), J["knee"], g2 - 90, "hang")

    def hangs(i):
        """The sleeve is down at her side, so it goes on from her shoulder without a line."""
        R = v.rest_arms[i]; return abs(turned(f.arm(i)[2][0] + 90 - q.lean - way(R["shoulder"], R["elbow"]))) < HANGS

    def sleeve_ink(i):
        J, (l1, _), (u, _) = f.arm(i); ink(f"{NAMES[i]}_upper_ink", M.upper_arm(v, l1), J["shoulder"], u)

    def arm(i, lined=True):
        J, (l1, l2), (u, g) = f.arm(i); n, o = NAMES[i], v.rest_arms[i]["out"]; roll, side = HAND[view][i]; shape = "relaxed" if q.hands[i] == "rest" else q.hands[i]
        f.add(f"{n}_hand", lambda p: hands.draw(p, (0, 0), 0, roll if q.rolls[i] is None else _step(q.rolls[i], 15), side, shape, s.hand, "sy_skin"), J["wrist"], g + 90)
        if lined: sleeve_ink(i)
        ink(f"{n}_lower_ink", M.forearm(v, l2), J["elbow"], g)
        f.add(f"{n}_upper", lambda p: M.draw_upper(p, v, l1), J["shoulder"], u, "hang"); f.add(f"{n}_lower", lambda p: M.draw_forearm(p, v, l2, o), J["elbow"], g, "hang")
        if look.tunic: f.add(f"{n}_cuff", lambda p: (M if plain else W).draw_cuff(p, v, l2), J["elbow"], g, "hang")

    def peplum():
        if not look.tunic or suit: return
        if coat:
            # From the front, its inside is behind her legs (``coat_back``), and its two fronts are over them.
            if view in M.BEHIND: skirt("coat_back", W.coat_back(view, W.LONG[cut]), hem.lining, lambda p: W.draw_coat_back(p, v))
            for i in (1, 0):
                if view not in M.BEHIND and W.coat_panel(view, i, 400): skirt(f"{NAMES[i]}_coat", W.coat_panel(view, i, W.LONG[cut]), (hem.near, hem.far)[i], lambda p, i=i: W.draw_coat_panel(p, v, i))
            return
        skirt("peplum", M.PEPLUM[view], hem.lining, lambda p: (M.draw_peplum if plain else W.draw_short_skirt)(p, v))

    def skirt(track, outline, edges, draw):
        def go(p):
            with cloth.bent(p, hem.bend(outline, edges)): draw(p)
        f.trunk(track, go, v.waist, hem.swing, "wide")
    mane = lambda: f.on_head("mane", lambda p: M.draw_mane(p, v), HEAD_AT[view], q.scarf * .12); chest = lambda: trunk("chest", lambda p: (M if plain else W).draw_chest(p, v), *([] if not look.tunic or suit else [lambda p: (M.draw_belt if plain else W.draw_waist)(p, v)]))
    def head():
        worn = lambda *names: [M.head_line(getattr(W, f"draw_{n}")) for n in names if getattr(outfit, n)]
        for track, *draws in (("head", M.draw_head, *worn("moustache", "glasses")), ("front_hair", M.draw_front_hair, *worn("circlet")), ("near_ear", M.draw_near_ear)): f.head(track, lambda p: [d(p, v) for d in draws])
        if outfit.hat: f.head("hat", lambda p: M.head_line(W.draw_hat)(p, v), "hair")
    if turned_view:
        if view != "rear": mane()
        if view == "quarter": f.head("back_rings", lambda p: M.draw_back_rings(p, v))
        arm(1)
    if coat and view not in M.BEHIND: skirt("coat_back", W.coat_back(view, W.LONG[cut]), hem.lining, lambda p: W.draw_coat_back(p, v))
    trunk("hips_ink", lambda p: M.draw_hips(p, v, ink=True)); legs(); trunk("hips", lambda p: M.draw_hips(p, v)); peplum()
    if view == "front": mane()
    trunk("neck", lambda p: M.draw_neck(p, v)); collar = lambda: look.tunic and trunk("collar", lambda p: (M if plain else W).draw_collar(p, v))
    if turned_view:
        loose = look.tunic and hangs(0)
        if loose: sleeve_ink(0)
        chest(); collar()
        if view == "rear": f.head("cheek", lambda p: M.draw_cheek(p, v)); mane()
        head(); arm(0, not loose)
        if loose: trunk("creases", lambda p: M.draw_creases(p, v))
        return f.parts, v
    for i in (1, 0): hangs(i) and arm(i)
    chest(); look.tunic and trunk("shoulders", *[lambda p, i=i: M.draw_shoulder(p, v, i) for i in (1, 0) if hangs(i)])
    for i in (1, 0): hangs(i) or arm(i)
    collar()
    if back: f.head("back_rings", lambda p: M.draw_back_rings(p, v)); mane()
    head(); return f.parts, v
