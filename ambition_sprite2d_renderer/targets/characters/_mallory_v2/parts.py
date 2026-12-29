"""Mallory as named parts on the shared joints."""
from __future__ import annotations
from dataclasses import replace

from .._alice_v3 import hands
from .._alice_v3.parts import _step
from .._cast import cloth, rig
from .._cast.figure import NAMES, Figure, turned
from . import drawing as M
from . import forms as X

COAT_FLOW = 1.1                                      # how much of the stream of her hair the coat takes
AHEAD = 24                                           # a far leg that is this far forward leaves the coat behind it
#: Which side of a closed or open hand we see: (roll, hand), near then far.
HAND = dict(front=((150, "left"), (210, "right")), quarter=((165, "left"), (235, "right")), side=((180, "left"), (330, "right")), back=((20, "left"), (340, "right")))


class Placed(rig.Placed):
    VIEWS = M.VIEWS
    HIPS = 236


#: The sheet draws her as if she leans back in these views. This many degrees put her head over her feet.
UPRIGHT = dict(quarter=6)


def figure(look, view, pose=None):
    """Her parts, back to front, and where her joints are."""
    q = pose or rig.Pose(); q = replace(q, lean=q.lean + UPRIGHT.get(view, 0)) if abs(q.lean) < 45 else q; v = Placed(look, view, q); f = Figure(look, v, (sum(v.neck) / 2, -6)); s = v.s; back, turned_view = view == "back", view in ("quarter", "side")
    trunk = lambda name, *draw: f.trunk(name, lambda p: [d(p) for d in draw]); coat = cloth.Hanging(v, v.waist, q.scarf * COAT_FLOW); form = look.form; powered = form != "base"; on = look.coat and not powered; dark = "mf_black" if powered else "ml_cloth"

    def ink(track, outline, point, angle):
        """The line round a limb that hangs along +y: behind all the colour of the limb, so a joint has no line across it."""
        f.add(track, lambda p: p.out.append(f'<path d="{M.smooth(outline)}" fill="{M.INK}" stroke="{M.INK}" stroke-width="{look.line * 2}"/>'), point, angle, "hang")

    def legs(which=(1, 0)):
        for i in which:
            J, (l1, l2), (g1, g2) = f.leg(i); n = NAMES[i]; thigh, shin = M.thigh(s, l1), M.shin(s, l2)
            ink(f"{n}_thigh_ink", thigh, J["hip"], g1 - 90); ink(f"{n}_shin_ink", shin, J["knee"], g2 - 90)
            f.add(f"{n}_thigh", lambda p: p.shape(thigh, dark, line=False), J["hip"], g1 - 90, "hang"); f.shoe(i, M.draw_foot); f.add(f"{n}_shin", lambda p: M.draw_shin(p, s, l2, form), J["knee"], g2 - 90, "hang")
            if powered: f.add(f"{n}_boot_gold", lambda p: X.draw_boot_gold(p, s, l2, turned_view), J["knee"], g2 - 90, "hang")

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); n, o = NAMES[i], v.rest_arms[i]["out"]; tone = "ml_coat" if on else "ml_shirt"; roll, side = HAND[view][i]; shape = "relaxed" if q.hands[i] == "rest" else q.hands[i]
        f.add(f"{n}_hand", lambda p: hands.draw(p, (0, 0), 0, roll if q.rolls[i] is None else _step(q.rolls[i], 15), side, shape, s.hand, "mf_black" if powered else "ml_glove"), J["wrist"], g + 90)
        if powered:
            upper, lower = M.upper_arm(s, l1), X.bare_arm(s, l2); ink(f"{n}_upper_ink", upper, J["shoulder"], u); ink(f"{n}_lower_ink", lower, J["elbow"], g)
            f.add(f"{n}_lower", lambda p: p.shape(lower, "mf_skin", line=False), J["elbow"], g, "hang"); f.add(f"{n}_bracelet", lambda p: X.draw_bracelet(p, s, l2), J["elbow"], g, "hang")
            f.add(f"{n}_upper", lambda p: p.shape(upper, "mf_red" if form == "chaos" else "mf_black", line=False), J["shoulder"], u, "hang"); f.add(f"{n}_cuff", lambda p: X.draw_elbow_cuff(p, s, form), J["elbow"], g, "hang"); return
        upper, lower = M.upper_arm(s, l1), M.forearm(s, l2); ink(f"{n}_upper_ink", upper, J["shoulder"], u); ink(f"{n}_lower_ink", lower, J["elbow"], g)
        f.add(f"{n}_upper", lambda p: p.shape(upper, tone, line=False), J["shoulder"], u, "hang"); f.add(f"{n}_lower", lambda p: p.shape(lower, tone, line=False), J["elbow"], g, "hang")
        if on: f.add(f"{n}_elbow", lambda p: M.draw_elbow(p, s, l1, o), J["shoulder"], u, "hang")
        f.add(f"{n}_cuff", lambda p: M.draw_cuff(p, s, l2, o, on), J["elbow"], g, "hang")

    def epaulette(i): on and trunk(f"{NAMES[i]}_epaulette", lambda p: M.draw_epaulette(p, v, i))

    def skirt(i, top=False):
        pts = M.SKIRT[view][i]
        if not on or not pts: return
        def draw(p):
            with cloth.bent(p, coat.bend(pts, coat.far if i else coat.near)): M.draw_skirt(p, v, i)
        def upper(p): p.out.append(f'<clipPath id="top"><path d="M-300 -60H300V{v.waist[1] + 70}H-300Z"/></clipPath><g clip-path="url(#top)">'); draw(p); p.out.append("</g>")
        f.trunk(f"{NAMES[i]}_skirt" + "_top" * top, upper if top else draw, v.waist, coat.swing)

    def lining(p):
        with cloth.bent(p, coat.bend(M.LINING[view], coat.lining)): M.draw_lining(p, v)

    def mane():
        """Her loose hair. Each lock swings about its root, the lower ones more."""
        f.on_head("mane", lambda p: X.draw_mass(p, v), (X.SHIFT[view], -70), q.scarf * .5)
        for j, lock in enumerate(X.LOCKS[view]): x, y, _ = lock[0]; f.on_head(f"lock_{j}", lambda p: X.draw_lock(p, v, j, form == "gold" and j in X.STREAKS[view]), (x + X.SHIFT[view], y + 70 * back), q.scarf * (.55 + .06 * j))

    def panel_turn(i):
        """A panel is narrow and ends in a point: it turns as one piece."""
        a, b = coat.far if i else coat.near
        return (round((a * .6 + b * .4) / cloth.STEP) * cloth.STEP,) * 2 if turned_view else (a, b)

    def gold_skirt(i):
        pts = X.PANELS[view][i]
        if not pts: return
        def draw(p):
            with cloth.bent(p, coat.bend(X.moved(pts, X.SHIFT[view] * .8), panel_turn(i))): X.draw_panel(p, v, i)
        f.trunk(f"{NAMES[i]}_panel", draw, v.waist, coat.swing, "wide")

    def gold_cloth(name, pts, draw_it):
        def draw(p):
            with cloth.bent(p, coat.bend(pts, (panel_turn(0)[0], panel_turn(1)[1]) if turned_view else coat.lining)): draw_it(p, v)
        f.trunk(name, draw, v.waist, coat.swing, "wide")

    if powered:                                                 # the outfits of ``forms``
        skirted = form == "gold"; ahead = turned_view and coat.ahead > AHEAD; hips = lambda p, ink=False: M.draw_hips(p, v, ink=ink)
        top = lambda: (trunk("top", lambda p: M.draw_neck(p, v), lambda p: X.draw_top(p, v, form), lambda p: X.draw_collar(p, v, form), lambda p: X.draw_clasp(p, v, form)), skirted and trunk("sash", lambda p: X.draw_sash(p, v)))
        if not back: mane()
        if turned_view: arm(1)
        if skirted: gold_cloth("lining", X.moved(X.GOLD_LINING[view], X.SHIFT[view] * .8), X.draw_gold_lining)
        trunk("hips_ink", lambda p: hips(p, True))
        if skirted and turned_view and ahead: gold_skirt(1)
        legs(); trunk("hips", hips)
        if skirted and not (turned_view and ahead): gold_skirt(1)
        if skirted: gold_skirt(0)
        if skirted and back: gold_cloth("back_panels", X.BACK_PANEL + [(-x, *r) for x, *r in X.BACK_PANEL], X.draw_back_panels)
        top()
        if not turned_view: arm(1)
        def head_():
            f.head("head", lambda p: M.draw_head(p, v))
            for j, lock in enumerate(X.CROWN[view]): x, y, _ = lock[0]; f.on_head(f"crown_{j}", lambda p: X.draw_lock(p, v, j, form == "gold" and j == len(X.CROWN[view]) - 1, X.CROWN), (x + X.SHIFT[view], y), q.scarf * .25)
        if back: arm(0); trunk("shoulders", lambda p: X.draw_shoulder(p, v, 1, form), lambda p: X.draw_shoulder(p, v, 0, form)); head_(); mane(); return f.parts, v
        trunk("far_shoulder", lambda p: X.draw_shoulder(p, v, 1, form)); head_(); arm(0); trunk("near_shoulder", lambda p: X.draw_shoulder(p, v, 0, form)); return f.parts, v
    tail = lambda: (f.on_head("ponytail", lambda p: M.draw_tail(p, v), v.tie, q.scarf * .8), f.head("tie", lambda p: M.draw_tie(p, v))); head = lambda: f.head("head", lambda p: M.draw_head(p, v)); collar = lambda i: on and trunk(f"{NAMES[i]}_collar", lambda p: M.draw_collar(p, v, i))
    if not back: tail()
    if turned_view: arm(1)
    if on: f.trunk("lining", lining, v.waist, coat.swing)
    trunk("hips_ink", lambda p: M.draw_hips(p, v, ink=True)); ahead = turned_view and coat.ahead > AHEAD
    if not turned_view: legs()
    elif ahead: skirt(1); legs()
    else: legs((1,)); skirt(1); legs((0,))
    trunk("hips", lambda p: M.draw_hips(p, v))
    trunk("neck", lambda p: M.draw_neck(p, v))
    trunk("chest", lambda p: M.draw_vest(p, v))
    trunk("shirt_collar", lambda p: M.draw_shirt_collar(p, v))
    if back:
        skirt(1)
        skirt(0)
        if on: trunk("coat_chest", lambda p: M.draw_chest(p, v, 0), lambda p: M.draw_tab(p, v))
        arm(1); arm(0); epaulette(1); epaulette(0)
        collar(0); head(); tail(); return f.parts, v
    if turned_view and not ahead: skirt(1, top=True)
    if view == "front": skirt(1)
    if on: trunk("far_chest", lambda p: M.draw_chest(p, v, 1), lambda p: M.draw_collar(p, v, 1), lambda p: M.draw_lapel(p, v, 1))
    if on and view == "quarter": epaulette(1)
    if view != "quarter": trunk("cravat", lambda p: M.draw_cravat(p, v))
    skirt(0)
    if on: trunk("near_chest", lambda p: M.draw_chest(p, v, 0), lambda p: M.draw_tab(p, v), lambda p: M.draw_collar(p, v, 0), lambda p: M.draw_lapel(p, v, 0))
    if view == "quarter": trunk("cravat", lambda p: M.draw_cravat(p, v))      # it falls over her lapel
    trunk("medal", lambda p: M.draw_medal(p, v))
    if view == "front": arm(1); epaulette(1)
    head(); arm(0)
    epaulette(0)
    return f.parts, v
