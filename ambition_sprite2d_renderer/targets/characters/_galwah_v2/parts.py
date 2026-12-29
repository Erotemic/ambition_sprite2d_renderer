"""Galwah Twist as named parts on the shared joints.

The order, back to front, holds in every pose: far arm, lining of the coat, far leg, far skirt, near leg, trunk, holster, near
skirt, head, near arm. From the front and from behind, both arms are beside him.
"""
from __future__ import annotations

import math

from .._alice_v3 import hands
from .._alice_v3.parts import _step
from .._cast import cloth, rig
from .._cast.figure import NAMES, Figure, turned
from . import drawing as G
from . import items
from .pose import Pose

NECK = dict(front=(1, -4), quarter=(-14, -4), side=(2, -4), back=(0, -4))      # the head turns about this
KNEE = 190                                          # the cloth hangs down past this, below the belt


class Placed(rig.Placed):
    HIPS = 250

    def __init__(self, a, view, pose):
        self.VIEWS = G.views(a.shape); super().__init__(a, view, pose)

    def stowed(self):
        """Where the pistol is in the holster, and its way. The closed coat presses the holster back. As the coat opens, it swings down
        and a little forward. It does not go into the floor. In a
        ball it stays on his thigh."""
        q = self.pose; free = max(0, min(1, (q.sweep + max(0, q.scarf) * .3 + q.flare * .5) / 34)); x, y = items.HOLSTER[self.view]; at = self.move((x + (20 * free if self.view == "quarter" else 0), y)); g = items.HANG - items.SWING * free + q.lean * (1 if q.lying else .6) + min(0, q.flare)
        while at[1] + items.SHEATH * math.sin(math.radians(g)) > self.s.floor - 24 and g > 0: g -= 5
        return at, g

    def armed(self):
        """Where the pistol is now, and its way."""
        return self.held if self.pose.tool == "pistol" else self.stowed()

    def leaving(self):
        """If the pistol is in his hand but the barrel is still in the holster."""
        return self.pose.tool == "pistol" and math.dist(self.held[0], self.stowed()[0]) < 60 and abs(turned(self.held[1] - self.stowed()[1])) < 20

    def muzzle(self):
        at, g = self.armed(); x, y = cloth._spin(*items.MUZZLE, math.radians(g)); return at[0] + x, at[1] + y


class Coat:
    """How far each edge of the skirt turns about his waist, in degrees from the way of his trunk. Forward is negative.

    The front edge goes up with the thigh that is in front, the back edge trails with the thigh behind. The cloth hangs when he
    leans and streams back with ``scarf``. ``flare`` lifts both edges and ``sweep`` holds the near side back."""
    FRONT, BACK, TRAIL = .80, .52, .90              # how much of the turn of a thigh the edge takes: up in front, back, and the back edge
    OPEN = .36                                      # the same as FRONT from the side, where the thigh comes out of the open front
    HANG, STREAM = .62, .62
    BLOWN = .8                                      # from the side: how much of the stream takes the front edge back off a raised thigh
    MOST = (-112, 96)
    WAVE, LONG, STEPS = 20, 210, 6                  # the wave that runs down a streaming coat: its height at the hem and its length, and how many pictures it has

    def __init__(self, v, q, view):
        turn = lambda i: cloth.turn_of(rig.way(v.legs[i]["hip"], v.legs[i]["knee"]) - q.lean, rig.way(v.rest_legs[i]["hip"], v.rest_legs[i]["knee"]))
        self.v = v; near, far = turn(0), turn(1); air = -q.lean * self.HANG * (not q.lying) + q.scarf * self.STREAM; up = self.OPEN if view == "side" else self.FRONT; edge = lambda t: min(air, t * up + (max(0, air) * self.BLOWN if view == "side" else 0)) if t < 0 else max(air, t * self.BACK); keep = lambda g: cloth.STEP * round(max(self.MOST[0], min(self.MOST[1], g)) / cloth.STEP)
        self.turned = view in ("quarter", "side"); o = 1 if view == "front" else -1
        if self.turned:
            back = max(air, max(near, far, 0) * self.TRAIL) + q.flare; front = edge(near) - q.flare * .5 + q.sweep; far_edge = edge(far) - q.flare * .5
            back = max(back, front * .92); self.near = keep(back), keep(front); self.far = keep(far_edge), keep(far_edge); self.lining = keep(max(back, far_edge)), keep(min(front, far_edge) if view == "side" else far_edge)
        else:                                       # seen from the front the two halves go out to the sides
            hang = air * .3; self.near = keep(hang + o * (q.flare + q.sweep)), keep(hang + o * q.flare * .45); self.far = keep(hang - o * q.flare), keep(hang - o * q.flare * .45); self.lining = (keep(hang + q.flare), keep(hang - q.flare))

    def bend(self, waist, edges, x0, x1):
        """A function that bends a point of the cloth. What would go through the floor lies on it."""
        a, b = (e / cloth.FOLLOW for e in edges); hang = cloth.drape(waist, KNEE, lambda x: a + (b - a) * max(0.0, min(1.0, (x - x0) / (x1 - x0)))); v = self.v; up = math.radians(-v.pose.lean)
        phase = None if v.pose.ripple is None else round(v.pose.ripple * self.STEPS) % self.STEPS / self.STEPS; g = math.radians((self.near[0] if self.turned else 0) * .8)
        def on_floor(q):
            x, y, *e = hang(q); d = q[1] - waist
            if phase is not None and d > 0:         # the cloth moves across the way that it streams
                off = self.WAVE * min(1, d / 220) ** 1.5 * math.sin(2 * math.pi * (d / self.LONG - phase) + q[0] * .012); x += off * math.cos(g); y += off * math.sin(g)
            deep = v.move((x, y))[1] - (v.s.floor - 6)
            if deep <= 0: return (x, y, *e)
            dx, dy = cloth._spin(0, -deep, up); return (x + dx, y + dy, *e)
        return on_floor


def figure(look, view, pose=None):
    """His parts, back to front, and where his joints are."""
    q = pose if isinstance(pose, Pose) else Pose(**vars(pose)) if pose else Pose(); v = Placed(look, view, q); f = Figure(look, v, NECK[view]); s = v.s; back = view == "back"; coat = Coat(v, q, view); w = v.waist[1]
    flow = q.scarf                                  # how far his hair and the coat stream back, in degrees

    def legs(which=(1, 0)):
        for i in which:
            J, (l1, l2), (g1, g2) = f.leg(i); n = NAMES[i]; f.shoe(i, G.draw_shoe); bend = _step(turned(J["pitch"] - g2 + rig.way(v.rest_legs[i]["knee"], v.rest_legs[i]["ankle"])), 3)
            f.ink(f"{n}_thigh_ink", G.thigh(v, l1), J["hip"], g1); f.ink(f"{n}_shin_ink", G.shin(v, l2, bend), J["knee"], g2)
            f.add(f"{n}_thigh", lambda p: G.draw_thigh(p, v, i, l1), J["hip"], g1); f.add(f"{n}_shin", lambda p: G.draw_shin(p, v, i, l2, bend), J["knee"], g2)

    def arm(i):
        J, (l1, l2), (u, g) = f.arm(i); n = NAMES[i]; held = q.hands[i]; R = v.rest_arms[i]; raised = not look.duster or (view != "side" and abs(turned(u + 90 - rig.way(R["shoulder"], R["elbow"]))) > 50)
        if i == 0 and q.tool == "pistol": v.leaving() or f.add("pistol", items.pistol, *v.held)
        if i == 0 and q.watch: f.add("watch", items.watch, rig.far_along(J["wrist"], g + 90, 62), 0)
        if held == "rest": f.add(f"{n}_hand", lambda p: G.draw_hand(p, v, i), J["wrist"], g * (.4 if abs(turned(g)) < 30 else 1), "hang")
        else: f.add(f"{n}_hand", lambda p: hands.draw(p, (0, 0), 0, _step(q.rolls[i] if q.rolls[i] is not None else v.rolls[i], 15), v.sides[i], held, s.hand * 1.18, "g_skin"), J["wrist"], g + 90)
        def sleeve_ink(p):
            """At his side the shoulder has only a seam, so the line stops there. Seen from the side, or raised, it goes all round."""
            outer, inner, hole = G.sleeve(v, i, l1, raised); whole = raised or view == "side"; path = outer + inner + (hole[1:-1] if whole else [])
            p.out.append(f'<path d="{G.smooth(path, whole)}" fill="none" stroke="{G.INK}" stroke-width="{look.line * 2}" stroke-linecap="butt"/>')
        f.add(f"{n}_sleeve_ink", sleeve_ink, J["shoulder"], u, "hang"); f.ink(f"{n}_forearm_ink", [(y, -x, *e) for x, y, *e in G.forearm(v, l2)], J["elbow"], g + 90)
        f.add(f"{n}_sleeve", lambda p: G.draw_sleeve(p, v, i, l1, raised), J["shoulder"], u, "hang"); f.add(f"{n}_forearm", lambda p: G.draw_forearm(p, v, i, l2), J["elbow"], g, "hang")
        f.add(f"{n}_cuff", lambda p: G.draw_cuff(p, v, i, l2), J["elbow"], g, "hang")

    def hair():
        lag = max(-20, min(45, flow)) * .3 if view in ("quarter", "side") else 0; at = v.skull
        f.on_head("back_hair", lambda p: G.hair.draw_mass(p, v, look.line * .92, G.FINE), at, -lag)

    def skirt(i, top=False):
        """One half of the skirt on its leg. ``top``: only the part at the belt, again over his hips."""
        if not G.SKIRT[view][i]: return
        x0, x1 = G.span(v, i); bend = coat.bend(w, (coat.near, coat.far)[i], x0, x1)
        def draw(p):
            with cloth.bent(p, bend): G.draw_coat_skirt(p, v, i)
        def upper(p):
            p.out.append(f'<clipPath id="top"><path d="M-300 -60H300V{w + 52}H-300Z"/></clipPath><g clip-path="url(#top)">'); draw(p); p.out.append("</g>")
        f.trunk(f"{NAMES[i]}_skirt" + "_top" * top, upper if top else draw, v.waist)

    def lining(p):
        xs = [a[0] for a in G.COAT_BACK[view]]
        with cloth.bent(p, coat.bend(w, coat.lining, min(xs), max(xs))): G.draw_coat_back(p, v)

    def holster():
        """On his right hip, under the coat, with the pistol in it if that is not in his hand."""
        at, g = v.stowed()
        if not look.duster:
            f.add("hanger", items.hanger, at, q.lean)
        if q.tool != "pistol": f.add("pistol", items.stowed, at, g)
        elif v.leaving(): f.add("pistol", items.pistol, *v.held)
        f.add("holster", items.holster, at, g)

    trunk = lambda name, *draw: f.trunk(name, lambda p: [d(p, v) for d in draw])
    both = lambda draw, *sides: [lambda p, v, i=i: draw(p, v, i) for i in sides or (1, 0)]
    if coat.turned: arm(1)
    if not back: hair()
    if look.duster:
        f.trunk("coat_back", lining, v.waist)
    trunk("hips_ink", lambda p, v: G.draw_hips(p, v, True))
    if coat.turned:
        legs((1,))
        if look.duster:
            skirt(1)
        legs((0,))
    else:
        legs()
    trunk("hips", G.draw_hips)
    if look.duster and not back:
        trunk("collar_inside", G.draw_collar_inside)
    trunk("neck", G.draw_neck)
    if look.duster and view not in ("side", "back"):
        trunk("far_collar", *both(G.draw_collar, 1))
    trunk("shirt", G.draw_shirt)
    trunk("belt", G.draw_belt)
    if look.duster and not back:
        trunk("far_chest", *both(G.draw_coat_chest, 1), *both(G.draw_lapel, 1), *both(G.draw_buttons, 1))
        skirt(1, top=coat.turned)
    holster()
    if look.duster:
        if back:
            trunk("chest", *both(G.draw_coat_chest))
            skirt(1)
        else:
            trunk("chest", *both(G.draw_coat_chest, 0), *both(G.draw_lapel, 0), *both(G.draw_buttons, 0))
    if not back:
        trunk("buckle", G.draw_buckle)
    if look.duster:
        skirt(0)
        if back:
            trunk("half_belt", G.draw_half_belt)
        trunk("collar", *both(G.draw_collar, 0))
    if back:
        arm(1)
        arm(0)
        hair()
    f.head("head", lambda p: G.draw_head(p, v))
    if view == "front":
        arm(1)
    if not back:
        arm(0)
    return f.parts, v
