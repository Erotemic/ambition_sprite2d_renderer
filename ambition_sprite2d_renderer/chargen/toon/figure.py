"""The trunk, the limbs, the hands and the feet, in their clothes.

A garment is drawn with the piece of the body that it covers, so there is no
skin under a sleeve and nothing to fit. A part rides one bone: the trunk to
the belt on ``torso``, the hips and a short tail on ``pelvis``, a long coat or
skirt on the drape bones that ``drape`` swings.
"""

from __future__ import annotations

import math
from dataclasses import replace

from ...authoring.toon_pen import box, oval, path, poly
from ...evil_faction_mark import mark_points
from ..drape import PANEL_BONES, SEATED_VIS, SKIRT_BONE
from ..draw import grip_point, zmap_for
from ..drawkit import SIDES
from ..wear import wears_band
from .library import add, get, part
from .stage import FAR, FINE, IN, INK, LIT, OUT, RIM, Stage, lerp, mix, rgb, shade_of, vivid

#: How far down a coat goes, between the hip joint (0) and the ground (1).
LENGTHS = {"waist": -0.05, "hip": 0.10, "knee": 0.52, "midcalf": 0.72, "ankle": 0.90}
# Facts of the garments. ``placket``: a row of buttons. ``full``: a wide sleeve.
for _name, _facts in {"shirt": dict(placket=True), "blouse": dict(placket=True, full=True), "tshirt": {}, "tunic": dict(hem=.16), "sweater": dict(ribs=True)}.items():
    add("top", _name, **_facts)
for _name, _facts in {"trousers": {}, "shorts": dict(bare=True), "skirt": dict(bare=True, hang=.46), "long_skirt": dict(bare=True, hang=.86)}.items():
    add("bottom", _name, **_facts)
add("shoes", "shoes", laces=True)
add("shoes", "boots", shaft=True)


#: The coats that have a cut of their own.
CUTS = {"workwear": "inventor_coat", "howie": "howie_coat"}


class Clothes:
    """The spec's outfit, read one time."""

    def __init__(self, st: Stage):
        o = st.spec.outfit
        who = st.spec.name
        self.o = o
        #: The parts that this character is assembled from.
        self.shirt, self.coat = get("top", o.top, who), get("outer", CUTS.get(o.outer_cut, o.outer) if o.outer == "coat" else o.outer, who)
        self.legs, self.feet = get("bottom", o.bottom, who), get("shoes", o.shoes, who)
        self.worn = [get("accessory", a, who) for a in o.accessories]
        self.skin = vivid(st.spec.palette.skin, 1.12)
        self.hand = vivid(o.glove_color or o.shoe_color) if o.gloves != "none" else self.skin
        self.top, self.outer, self.bottom = vivid(o.top_color), vivid(o.outer_color), vivid(o.bottom_color)
        self.accent = vivid(o.accent_color)
        self.over = bool(self.coat.sleeves)
        self.shoe = vivid(o.shoe_color)
        self.is_open = bool(o.outer_open and not self.coat.closed)
        self.sleeve = self.outer if self.over else self.top
        #: The end of the sleeve on the upper arm and on the forearm.
        long = self.over or o.sleeves == "long"
        #: The parts that a scarf covers.
        self.muffled = any(a.muffles for a in self.worn)
        self.upper, self.lower = (1.0, 0.94) if long else (1.0, 0.16) if o.sleeves == "rolled" else (0.62, 0.0)
        #: A T-shirt in the colour of the skin is a bare chest, and shoes in
        #: that colour are bare feet: a record has no other word for them.
        self.bare = o.top == "tshirt" and _alike(o.top_color, st.spec.palette.skin)
        self.barefoot = o.shoes == "shoes" and _alike(o.shoe_color, st.spec.palette.skin)
        if self.bare:
            self.top = self.skin
            if not self.over:
                self.sleeve, self.upper, self.lower = self.skin, 0.0, 0.0


def _alike(a: str, b: str) -> bool:
    return sum(abs(x - y) for x, y in zip(rgb(a), rgb(b))) < 40


def limb(st: Stage, a, b, radii, *, other=None, start: float = 0.0, end: float = 1.0, round_end: bool = True, round_start: bool = True) -> str:
    """The outline of a limb from ``a`` to ``b``. ``radii`` are along it. For a
    limb that hangs, they are of its left side on the screen, and ``other`` of
    its right side when that is different."""
    other = other or radii
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = max(1e-6, math.hypot(dx, dy))
    ux, uy = dx / n, dy / n
    ts = [start + (end - start) * i / (len(radii) - 1) for i in range(len(radii))]
    at = lambda t, r, side: (a[0] + dx * t - uy * r * side, a[1] + dy * t + ux * r * side)
    one, two = [at(t, r, 1) for t, r in zip(ts, radii)], [at(t, r, -1) for t, r in zip(ts, other)]
    r0 = min(radii[0], other[0]) * .86
    cap0 = ((one[0][0] + two[0][0]) / 2 - ux * r0, (one[0][1] + two[0][1]) / 2 - uy * r0)
    if round_end:
        cap1 = (a[0] + dx * end + ux * radii[-1] * .86, a[1] + dy * end + uy * radii[-1] * .86)
        return path([cap0, *one, cap1, *two[::-1]], True)
    if round_start:
        return path([one[-1]] + one[-2::-1] + [cap0] + two) + " Z"
    return path(one) + " L " + path(two[::-1])[2:] + " Z"


def _joint(st: Stage, name, above, below, a, b, c, upper, lower, wide, colour, fold: bool = False, marks=None, half: str = "") -> None:
    """One material goes on across a joint: from ``a`` over the joint ``b`` to
    ``c``. Each of the two pieces is drawn with a round end and a line round
    it, so the line of one is across the other. Two covers with no line take
    it away: one is on the bone ``above`` and one on the bone ``below``, so
    they stay together when the joint bends. ``upper`` and ``lower`` are the
    radii at the joint and at the far end of its cover; ``wide`` is the width
    that the pieces are shaded for. ``fold`` puts a crease of cloth in the
    bend, and ``marks`` draws what the material has on it (rings of mail).
    ``half`` draws only the cover ``above`` or ``below``."""
    thin = OUT * .5 - .1
    shade = (shade_of(wide)[0] + OUT * .5, 0)
    for bone, end, (r0, r1), layer, order in ((above, a, upper, "joint_end", 0.0), (below, c, lower, "joint", 0.1)):
        if half and bone != (above if half == "above" else below):
            continue
        long = max(1.0, math.dist(b, end))
        reach = min(.6, (max(upper[0], lower[0]) + OUT) / long)
        piece = lambda start, stop, q0, q1: limb(st, b, end, (q0 - thin, q1 - thin), start=start, end=stop, round_end=False, round_start=start == 0)

        def draw(p):
            def on_it():
                if marks:
                    marks(p, bone == above)
                if fold and bone == below:
                    ux, uy = (c[0] - b[0]) / long, (c[1] - b[1]) / long
                    # On the inside of the bend: the front of the arm.
                    way = 1.0 if st.turn > .1 else math.copysign(1.0, st.joint("left_hip")[0] + st.joint("right_hip")[0] - 2 * b[0])
                    x, y = b[0] + uy * r0 * way * .98, b[1] - ux * r0 * way * .98
                    x, y = (x, y) if (x - b[0]) * way >= 0 else (2 * b[0] - x, 2 * b[1] - y)
                    p.line(f"M {x:.2f},{y:.2f} Q {lerp(x, b[0], .5):.2f},{lerp(y, b[1], .5) + r0 * .34:.2f} {lerp(x, b[0], .92):.2f},{lerp(y, b[1], .92) + r0 * .16:.2f}", FINE * 1.1, mix(colour, INK, .45))
            # The round start is only to cover: it is not a form to shade.
            p.shape(piece(0, reach, r0, r1), colour, 0, shade, 0, on_it, form=piece(-1.0, reach + 1.0, r0, r1))
        st.part(f"{name}_{'above' if bone == above else 'below'}", bone, order, draw, layer=layer)


def arms(st: Stage, w: Clothes, z) -> None:
    fig = st.fig
    rs, re, rw = fig.arm_r
    ease = 1.5 * st.k if w.over else 0.9 * st.k
    # One width of shade from the shoulder to the hand, or it has steps.
    wide_ = re * 2
    for depth, side, _ in SIDES:
        S, E, W = (st.joint(f"{side}_{n}") for n in ("shoulder", "elbow", "wrist"))
        tone = w.sleeve if depth == "near" or st.turn < .5 else mix(w.sleeve, (84, 40, 104), FAR)
        full = (w.coat if w.over else w.shirt).full

        def upper(p, S=S, E=E, tone=tone, side=side):
            if w.upper < 1:
                p.shape(limb(st, S, E, (rs * .9, rs * .9, re)), w.skin, OUT, shade_of(wide_), LIT)
            sleeve = (rs * 1.12 + ease, rs * 1.10 + ease, (re + rs) / 2 + ease, re + ease)
            if w.upper:
                p.shape(limb(st, S, E, sleeve, end=w.upper, round_end=w.upper == 1), tone, OUT, shade_of(wide_), LIT)
            if wears_band(w.o, side, st.view):
                _armband(st, p, w, side, S, E, sleeve)

        def lower(p, E=E, W=W, tone=tone):
            p.shape(limb(st, E, W, (re, re * 1.06, rw * 1.05)), w.skin, OUT, shade_of(wide_), LIT)
            if w.lower > .5:
                wide = rw + ease * (2.4 if full else 1.5)
                p.shape(limb(st, E, W, (re + ease, re + ease * 1.2, wide), end=w.lower, round_end=False), tone, OUT, shade_of(wide_), LIT)
            elif w.lower > 0:
                r = re + ease * 1.8
                p.shape(limb(st, E, W, (r, r), start=-.02, end=w.lower, round_end=False, round_start=False), mix(tone, (255, 250, 234), .22), OUT * .8, shade_of(r * 2), LIT)

        st.part(f"{depth}_arm_u", f"{depth}_arm_u", z[f"{depth}_arm_u"], upper)
        st.part(f"{depth}_arm_l", f"{depth}_arm_l", z[f"{depth}_arm_l"], lower)
        if w.lower > .5:
            def cuff(p, E=E, W=W, tone=tone):
                if w.coat.own_cuffs:
                    return
                wide = rw + ease * (2.4 if full else 1.5)
                p.shape(limb(st, E, W, (wide * 1.02, wide * 1.04), start=w.lower - .08, end=w.lower + .055, round_end=False, round_start=False),
                        w.top if w.over else mix(tone, (255, 250, 234), .3), IN * 1.1, (-1.4, 0), 0)
            # Over the hand, so that the hand comes out of the sleeve.
            st.part(f"{depth}_cuff", f"{depth}_arm_l", .5, cuff, layer="joint_end")
            _joint(st, f"{depth}_elbow", f"{depth}_arm_u", f"{depth}_arm_l", S, E, W, (re + ease, lerp(re, rs, .5) + ease), (re + ease, re + ease * 1.15), re * 2, tone, fold=True)
        elif w.upper < 1:
            _joint(st, f"{depth}_elbow", f"{depth}_arm_u", f"{depth}_arm_l", S, E, W, (re, lerp(re, rs * .9, .6)), (re, re * 1.036), wide_, w.skin)
        if depth == "near" or st.turn < .1:
            _shoulder(st, w, depth, S, rs * 1.12 + ease if w.upper else rs * .9, z["torso"] + .5)
        hand(st, w, depth, side, z[f"{depth}_arm_hand"], E, W, rw, re)


def _armband(st: Stage, p, w: Clothes, side: str, S, E, sleeve) -> None:
    """The armband of the Evil dimension on the upper sleeve, and its mark on
    the outer front of the arm: it goes round with the person."""
    t0, t1 = .30, .66
    wide = [lerp(sleeve[int(3 * t)], sleeve[min(3, int(3 * t) + 1)], 3 * t % 1) + .5 * st.k for t in (t0, (t0 + t1) / 2, t1)]
    p.shape(limb(st, S, E, wide, start=t0, end=t1, round_end=False, round_start=False), vivid(w.o.sleeve_band_color), IN * 1.3, shade_of(wide[1] * 2), 0)
    if w.o.sleeve_band_mark != "castle_godwin":
        return
    out = math.copysign(.72, st.fig.joints[f"{side}_shoulder"][0])
    normal = (out, 0.0, .69)
    if st.view.depth(normal) < .30:
        return
    r = min(wide[1] * .80, (t1 - t0) * math.dist(S, E) * .42)
    narrow = max(.45, st.view.depth(normal))
    mid = (t0 + t1) / 2
    x = S[0] + (E[0] - S[0]) * mid + st.p(normal)[0] * wide[1] * .62
    y = S[1] + (E[1] - S[1]) * mid
    p.fill(oval(x, y, r * narrow, r), (246, 244, 238))
    p.fill(poly([(x + px * narrow, y + py) for px, py in mark_points((0.0, 0.0), r * .82)]), (22, 20, 24))


def _shoulder(st: Stage, w: Clothes, depth: str, S, r: float, z: float) -> None:
    """The cloth from the neck to the sleeve: one line, and no contour where
    the arm and the trunk overlap. Both parts are on the trunk, so an arm that
    turns under them opens no gap. The cover goes just over the arm
    (``over_the_arms``), and the slope stays under a scarf."""
    k, y0 = st.k, st.fig.y_nb
    inner = OUT * .5 + .5
    if st.turn > .9:
        if w.coat.armholes:
            return
        # From the side only the top of the arm runs into the trunk.
        top = max(y0 + (8.0 if w.muffled else 2.5) * k, S[1] - r - inner)
        st.part(f"{depth}_shoulder", "torso", z, lambda p: p.fill(path(
            [(S[0] - r * .92, S[1] + r * .30), (S[0] - r * .95, lerp(S[1], top, .55)), (S[0], top), (S[0] + r * .95, lerp(S[1], top, .55)), (S[0] + r * .92, S[1] + r * .30)]) + " Z", w.sleeve))
        return
    a, b = st_neck(st, y0)
    out = 1 if S[0] > (a + b) / 2 else -1
    neck = (max(st.span(y0, .6 * k)[1], b + .3 * k) if out > 0 else min(st.span(y0, .6 * k)[0], a - .3 * k), y0)
    if w.muffled and st.turn > .1:
        # Here the near arm is over the scarf, so its cloth starts below it.
        neck = (neck[0] + out * 2.6 * k, neck[1] + 4.6 * k) if not w.coat.scarf else (neck[0] + out * 5.5 * k, neck[1] + 8.5 * k)
    top = (S[0] + out * r * .12, S[1] - r * .90)
    bend = (lerp(neck[0], top[0], .5), lerp(neck[1], top[1], .72))
    slope = [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * s for p, q, s in zip(neck, bend, top)) for t in (i / 12 for i in range(13))]
    # The inner contour of the arm, and the place where the crease starts.
    edge, crease = S[0] - out * (r + inner + (2.4 if st.turn > .1 else 1.2)), S[1] + r * .62
    on_arm = [q for q in slope if (q[0] - edge) * out > 0]
    # Round the top of the arm, under the slope: a wide arm goes past the side
    # of the neck, and its contour is there too.
    pad = abs(S[0] - edge) - r
    ring = [(S[0] - out * (r + pad) * math.cos(t), S[1] - (r + pad) * math.sin(t)) for t in (math.radians(10 * i) for i in range(9))]
    ring = [q for q in ring if q[1] > y0 + 2.4 * k and (q[0] - neck[0]) * out < (on_arm[0][0] - neck[0]) * out + .1]
    round_ = [(S[0] + out * r * .50, S[1] - r * .74), (S[0] + out * r * .80, S[1] - r * .42)]

    def ground(p):
        p.fill(path(slope) + f" L {top[0]:.2f},{crease:.2f} L {neck[0]:.2f},{neck[1] + 2.0 * k:.2f} Z", w.outer if w.coat.armholes else w.sleeve)
        p.line(path(slope), OUT)

    def cover(p):
        line = path([*on_arm, *round_])
        if w.coat.armholes:
            # The contour of the arm is the seam of the armhole.
            p.line(line, OUT)
            return
        p.fill(line + f" L {S[0] + out * r * .3:.2f},{S[1] + r * .2:.2f} L {S[0] - out * (r - inner - .6):.2f},{crease + r * .12:.2f} L {edge:.2f},{crease:.2f} " + "".join(f"L {x:.2f},{y:.2f} " for x, y in ring) + "Z", w.sleeve)
        p.line(line, OUT)
    # The cloth of a shoulder stops at the opening of a coat, and its lapel is
    # over it. Under the crease, the arm is over the lapel.
    inside = st.opening.get(out)

    def outside(draw):
        def cut(p):
            if inside:
                far = S[0] + out * 60 * k
                p.within(poly([(inside[0][0], y0 - 20 * k), *inside, (far, inside[-1][1]), (far, y0 - 20 * k)]), lambda: draw(p))
            else:
                draw(p)
        return cut
    if st.front:
        st.part(f"{depth}_shoulder_slope", "torso", 30.01, outside(ground))
    if w.coat.scarf and st.turn > .1:
        # A thick scarf lies where the cloth of the shoulder would go to the
        # neck. The arm has its whole contour.
        return
    st.part(f"{depth}_shoulder", "torso", z, outside(cover))
    if out in st.lapels:
        st.part(f"{depth}_lapel", "torso", z + .05, lambda p: p.within(box(min(S[0], neck[0]) - 40 * k, y0 - 9 * k, max(S[0], neck[0]) + 40 * k, crease + r * .24), lambda: st.lapels[out](p)))


def over_the_arms(parts: list) -> list:
    """The covers of the shoulders, just over the arms where the pose put them.
    From the front and from behind, both upper arms go over the trunk: a cover
    over an arm that is behind the trunk cuts a notch in the lapel."""
    depth = {p.name: p.z for p in parts}
    if "far_shoulder" in depth and "near_shoulder" in depth:
        # They stay under a collar and a scarf.
        parts = [replace(p, z=depth["torso"] + .4) if p.name in ("near_arm_u", "far_arm_u") else p for p in parts]
        depth = {p.name: p.z for p in parts}
    over = {"_shoulder": .05, "_lapel": .10}

    def place(p):
        for end, more in over.items():
            if p.name in (f"near{end}", f"far{end}"):
                return replace(p, z=max(depth["torso"] + .45, depth[p.name.replace(end, "_arm_u")]) + more)
        return p
    return [place(p) for p in parts]


def hand(st: Stage, w: Clothes, depth: str, side: str, z: float, E, W, rw: float, re: float) -> None:
    """A fist to hold things, an open hand to talk with, and a hand at rest.

    The wrist is on the bone of the hand and the fingers are on the bone of
    the grip, that turns with a held item. A cover with no line joins them
    (``_joint``), so at each angle the hand is one shape that comes out of
    the sleeve or goes on from the bare arm."""
    from ..family import family_of

    g = st.p(grip_point(st.fig, side))
    k = st.k * family_of(st.spec).body.hand * (.92 if st.fig.female else 1.0)
    # The thumb is at the front of the hand. From the back it is hidden.
    way = 1.0 if st.turn > .5 else (1.0 if side == "right" else -1.0) * (1 if st.front else -1)
    down = math.atan2(g[1] - W[1], g[0] - W[0]) - math.pi / 2
    c, s = math.cos(down), math.sin(down)
    q = lambda x, y: (g[0] + (x * way * c - y * s) * k, g[1] + (x * way * s + y * c) * k)
    line = lambda pts: "M " + " L ".join(f"{a:.2f},{b:.2f}" for a, b in (q(*pt) for pt in pts))

    knuckles = lambda p, y0, y1: [p.line(line([(x, y1), (x * .94, y0)]), FINE) for x in (-2.3, 0, 2.2)]

    def fist(p):
        """A hand hangs with its thumb to the front and its palm to the leg. So
        the near hand shows its back, the far hand its palm with the thumb over
        the fingers, and a hand from the front its thumb."""
        if st.turn < .1:
            p.shape(path([q(*v) for v in ((-3.0, -4.9), (2.9, -4.9), (4.2, -1.4), (4.1, 2.6), (2.2, 5.0), (-2.2, 5.0), (-4.1, 2.6), (-4.2, -1.4))], True), w.hand, OUT * .92, (-1.8, -.6), LIT)
            if st.front:
                p.line(line([(-3.7, 2.4), (-1.2, 3.3), (3.4, 2.7)]), FINE)
                p.shape(path([q(*v) for v in ((-1.0, -4.3), (1.5, -4.2), (2.2, -.8), (1.9, 1.7), (.4, 2.6), (-1.1, 1.6), (-1.4, -1.0))], True), w.hand, IN * .8, 0, 0)
            else:
                for y in (.4, 2.7):
                    p.line(line([(-2.9, y + .3), (0, y + .8), (2.9, y + .2)]), FINE)
            return
        thumb = lambda pts, ink: p.shape(path([q(*v) for v in pts], True), w.hand, ink, 0, 0)
        if depth == "near":
            thumb(((1.2, -3.9), (4.9, -3.6), (7.5, -.8), (7.4, 1.9), (5.6, 2.9), (3.0, 1.2)), OUT * .85)
        p.shape(path([q(*v) for v in ((-3.2, -4.7), (2.2, -4.7), (4.3, -1.8), (4.4, 2.1), (2.7, 4.7), (-2.4, 4.8), (-4.6, 2.5), (-4.7, -1.2))], True), w.hand, OUT * .92, (-1.8, -.6), LIT)
        knuckles(p, 1.5, 4.4)
        if depth == "far":
            thumb(((1.9, -4.3), (4.5, -3.0), (4.7, -.2), (2.6, 1.7), (-.7, 1.9), (-1.7, .5), (.3, -.7), (1.2, -2.2)), IN * .8)

    def rest(p):
        p.shape(path([q(*v) for v in ((-2.9, -5.0), (2.4, -5.0), (3.9, -1.2), (3.6, 3.4), (2.2, 6.4), (-1.2, 6.6), (-3.4, 3.2), (-3.9, -1.0))], True), w.hand, OUT * .92, (-1.6, -.4), LIT)
        p.shape(path([q(*v) for v in ((1.6, -3.6), (4.6, -1.4), (5.6, 1.8), (4.4, 2.9), (2.6, .8), (1.0, -1.0))], True), w.hand, IN, 0, 0)
        for x in (-1.5, .7):
            p.line(line([(x, 3.0), (x + .2, 6.0)]), FINE)

    def open_(p):
        for x, y, a in ((-3.4, 7.0, -.16), (-1.1, 8.6, -.05), (1.2, 8.4, .06), (3.4, 6.6, .2)):
            p.shape(limb(st, q(x * .7, 1.0), q(x + a * 3, y), (1.75 * k, 1.6 * k)), w.hand, OUT * .85, 0, 0)
        p.shape(limb(st, q(2.2, -1.6), q(7.2, 1.0), (1.9 * k, 1.6 * k)), w.hand, OUT * .85, 0, 0)
        p.shape(path([q(*v) for v in ((-3.0, -5.0), (2.8, -5.0), (4.4, -1.0), (3.6, 2.8), (0, 3.6), (-3.8, 2.8), (-4.2, -1.0))], True), w.hand, 0, (-1.6, 0), 0)

    calm = st.spec.body.rest_hand_style == "graceful"
    bone = f"{depth}_grip"
    r, thin = rw * 1.05, OUT * .5 - .1
    wrist = f"{depth}_wrist"
    st.part(wrist, bone, z - .05, lambda p: p.shape(limb(st, W, g, (r, r * 1.08), start=-.2, end=.8, round_end=False, round_start=False), w.hand, OUT, shade_of(re * 2), 0))

    def cover(p):
        # As ``_joint``, and as wide as the hand where it goes into the hand.
        piece = lambda t0, t1: limb(st, W, g, (r - thin, 3.3 * k - thin, 3.7 * k - thin), start=t0, end=t1, round_end=False, round_start=t0 == 0)
        p.fill(piece(0, .88), w.hand)
    st.part(f"{wrist}_below", bone, .1, cover, layer="joint")
    if w.lower <= .5:
        _joint(st, wrist, f"{depth}_arm_l", bone, E, W, g, (r, lerp(r, re * 1.06, .6)), (r, r), re * 2, w.hand, half="above")
    st.on_hand.update((wrist, f"{wrist}_below"))
    st.part(f"{depth}_hand", bone, z, fist, channel=f"{depth}_hand_vis", shown=int(not calm))
    st.part(f"{depth}_hand_open", bone, z, open_, channel=f"{depth}_hand_open_vis", shown=0)
    if calm:
        st.part(f"{depth}_hand_relaxed", bone, z, rest, channel=f"{depth}_hand_relaxed_vis", shown=1)


def legs(st: Stage, w: Clothes, z) -> None:
    fig = st.fig
    rt, rk, rc, ra = fig.leg_r
    # Under a long skirt the leg has the cloth of the skirt: a knee that goes
    # out through it, when a person sits, is then the skirt over the knee.
    draped = (w.legs.hang or 0) > .6
    bare = bool(w.legs.bare) and not draped
    boots = bool(w.feet.shaft)
    for depth, side, _ in SIDES:
        H, K, A = (st.joint(f"{side}_{n}") for n in ("hip", "knee", "ankle"))
        tone = w.skin if bare else w.bottom
        if depth == "far" and st.turn > .5:
            tone = mix(tone, (84, 40, 104), FAR)
        e = 0 if bare else 1.2 * st.k
        # A thigh starts at the edge of the seat, or wide hips stand on thin
        # legs. A bare leg goes in at the knee and out at the calf. Cloth only
        # gets narrower: with a calf in it, trousers are tights.
        a, b = st.span(fig.y_hipw, 1.4 * st.k)
        mid, whole = (a + b) / 2, st.turn > .9
        knee = rk * (.98 if bare else 1.05) + e

        def thigh_sides(more=0.0, H=H):
            tops = (max(rt + e, H[0] - a), max(rt + e, b - H[0]))
            form = lambda top: (top + more, lerp(top, rt + e, .48) + more, lerp(rt, rk, .55) + e + more, knee + more)
            inner = form(rt + e)
            left, right = H[0] < mid or whole, H[0] >= mid or whole
            return form(tops[0]) if left else inner, form(tops[1]) if right else inner

        def thigh(p, H=H, K=K, tone=tone):
            left, right = thigh_sides(H=H)
            p.shape(limb(st, H, K, left, other=right), tone, OUT, shade_of(rt * 2), LIT)
            if w.legs.bare and not w.legs.hang:
                left, right = thigh_sides(1.6, H=H)
                p.shape(limb(st, H, K, (*left[:2], left[2] + 2.0), other=(*right[:2], right[2] + 2.0), end=.82, round_end=False), w.bottom, OUT, shade_of(rt * 2), LIT)

        def shin(p, K=K, A=A, tone=tone):
            hem = 1.0 * st.k if not bare and not boots else 0
            calf = lambda k: (knee, rc * k + e, lerp(rc, ra, .55) + e, ra * .96 + e + hem) if bare else (knee, lerp(knee, ra + e + hem, .30), lerp(knee, ra + e + hem, .68), ra + e + hem)
            # The calf is on the outside, and from the side at the back.
            left, right = (calf(1.10), calf(1.0)) if whole or K[0] < mid else (calf(1.0), calf(1.10))
            p.shape(limb(st, K, A, left, other=right, end=1.02, round_end=False), tone, OUT, shade_of(rc * 2), LIT)
            if boots:
                b = ra + 2.4 * st.k
                p.shape(limb(st, K, A, (rc + 1.6 * st.k, rc + 1.0 * st.k, b), start=.36, end=1.06, round_end=False, round_start=False), w.shoe, OUT, shade_of(b * 2), LIT)
                p.shape(limb(st, K, A, (rc + 2.4 * st.k,) * 2, start=.34, end=.42, round_end=False, round_start=False), mix(w.shoe, (255, 250, 234), .22), IN, (-1.6, 0), 0)
        st.part(f"{depth}_leg_u", f"{depth}_leg_u", z[f"{depth}_leg_u"], thigh)
        st.part(f"{depth}_leg_l", f"{depth}_leg_l", z[f"{depth}_leg_l"], shin)
        _joint(st, f"{depth}_knee", f"{depth}_leg_u", f"{depth}_leg_l", H, K, A, (knee, lerp(knee, lerp(rt, rk, .55) + e, .7)), (knee, lerp(knee, ra + e, .25) if not bare else rc), rc * 2, tone)
        (w.feet.foot or foot)(st, w, depth, side, z[f"{depth}_leg_foot"])


def foot(st: Stage, w: Clothes, depth: str, side: str, z: float) -> None:
    """A shoe with a round toe, larger than life."""
    A = st.joint(f"{side}_ankle")
    toe = st.fig.joints[f"{side}_toe"]
    long = (toe[2] - st.fig.joints[f"{side}_ankle"][2]) * st.view.s
    drop = st.fig.sole_y - st.fig.joints[f"{side}_ankle"][1]
    half, ground = st.fig.leg_r[3] + 3.4 * st.k, A[1] + drop
    out = (1.4 * st.k * (-1 if side == "right" else 1)) * st.view.c
    x0, x1 = A[0] - half * lerp(1.02, 1.08, st.turn) + min(0, out), A[0] + half * lerp(1.02, .92, st.turn) + long * .62 + max(0, out)
    top = A[1] - 1.6 * st.k
    skin = w.skin if w.barefoot else w.shoe
    tone = skin if depth == "near" or st.turn < .5 else mix(skin, (84, 40, 104), FAR)

    def draw(p):
        nose = min(drop * 1.25, 10.5 * st.k)
        body = (f"M {x0 + 1.4},{top} C {x0 - .8},{top + drop * .4} {x0 - .6},{ground - 3} {x0},{ground - 1} Q {x0},{ground} {x0 + 1.6},{ground} "
                f"L {x1 - 2},{ground} Q {x1 + .6},{ground} {x1 + .4},{ground - nose * .42} C {x1},{ground - nose} {x1 - 5},{ground - nose * 1.02} {lerp(x1 - 5, A[0] + half * .9, .55)},{ground - nose * 1.02} "
                f"C {A[0] + half * .9},{top + drop * .35} {A[0] + half * .8},{top + 1} {A[0] + half * .72},{top} Z")
        if w.barefoot:
            p.shape(body, tone, OUT, (-2.4, 0), LIT)
            # The leg goes on into the foot, so no line is across the ankle.
            r = st.fig.leg_r[3] - OUT * .5
            p.fill(oval(A[0], top + .4 * st.k, r, 2.2 * st.k), tone)
            dark = mix(tone, (42, 20, 40), .55)
            for i in range(3 if st.turn > .1 else 4):
                x = x1 - (1.9 + 1.9 * i) * st.k if st.turn > .1 else lerp(x0, x1, (i + 1) / 5)
                p.line(f"M {x},{ground - .5} q {-.9 * st.k * st.turn},{-1.4 * st.k} {-.2 * st.k * st.turn},{-2.7 * st.k}", FINE, dark)
            return
        p.shape(body, tone, OUT, (-2.4, 0), LIT, lambda: p.fill(box(x0 - 3, ground - 2.6 * st.k, x1 + 3, ground + 2), mix(tone, (42, 20, 40), .5)))
        if st.turn > .5 and w.feet.laces:
            for i in range(2):
                a = A[0] + half * .75 + i * 2.6
                p.line(f"M {a},{ground - nose * 1.15 + i * 1.2} l 2.4,2.6", FINE, mix(tone, (255, 250, 234), .55))
    st.part(f"{depth}_foot", f"{depth}_leg_foot", z, draw)


def hoof(st: Stage, w: Clothes, depth: str, side: str, z: float) -> None:
    """A polished hoof with an iron shoe, under a white sock of long hair."""
    k = st.k
    A, toe = st.joint(f"{side}_ankle"), st.fig.joints[f"{side}_toe"]
    ahead = (toe[2] - st.fig.joints[f"{side}_ankle"][2]) * st.view.s
    drop = st.fig.sole_y - st.fig.joints[f"{side}_ankle"][1]
    half, ground = st.fig.leg_r[3] + 3.6 * k, A[1] + drop
    dim = lambda tone: tone if depth == "near" or st.turn < .5 else mix(tone, (84, 40, 104), FAR)
    horn, sock, iron = dim(w.shoe), dim((250, 240, 222)), dim((176, 188, 204))
    mid = A[0] + ahead * .10
    top, a, b = ground - 12.5 * k, mid - half * .92, mid + half * .92 + ahead * .10
    c0, c1 = mid - half * 1.16, mid + half * 1.16 + ahead * .42

    def horn_(p):
        def shine():
            p.fill(box(c0 - 4, ground - 2.7 * k, c1 + 4, ground + 3), iron)
            p.line(f"M {c0 - 4},{ground - 2.7 * k} H {c1 + 4}", IN)
            x = lerp(a, b, .74)
            p.line(f"M {x},{lerp(top, ground, .40)} L {lerp(x, lerp(c0, c1, .74), .6)},{ground - 5.0 * k}", FINE * 1.8, mix(horn, (255, 250, 234), .55))
        p.shape(f"M {a},{top} L {c0},{ground - 1.5} Q {c0},{ground} {c0 + 1.6},{ground} L {c1 - 1.6},{ground} Q {c1},{ground} {c1},{ground - 1.5} L {b},{top} Z", horn, OUT, (-2.4, 0), 0, shine)

    def feather(p):
        y0, y1 = top - 7.5 * k, top + 2.0 * k
        n, left, right = 3, a - 1.8 * k, b + 1.8 * k
        tips = []
        for i in range(n):
            x = lerp(left, right, (i + .5) / n)
            tips += [(lerp(left, right, i / n), y1 - 1.0 * k), (x - .8 * k * st.turn, y1 + (3.4 if i % 2 else 2.0) * k)]
        p.shape(poly([(A[0] - half * .74, y0), (left + .6 * k, lerp(y0, y1, .55)), *tips, (right, y1 - 1.0 * k), (right - .4 * k, lerp(y0, y1, .55)), (A[0] + half * .74, y0)]), sock, OUT * .85, (-2.0, 0), 0)
    st.part(f"{depth}_foot", f"{depth}_leg_foot", z, lambda p: (horn_(p), feather(p)))
    # On the shin too: from behind, a foot is under the trousers.
    shin = next(q for q in st.parts if q.name == f"{depth}_leg_l")
    under = poly([(a - 1.4 * k, top - 3 * k), (b + 1.4 * k, top - 3 * k), (b + 1.8 * k, ground - 3.2 * k), (a - 1.8 * k, ground - 3.2 * k)])
    st.part(f"{depth}_feather", shin.bone, shin.z + .3, lambda p: (p.fill(under, horn) if st.back else None, feather(p)))


add("shoes", "hooves", foot=hoof)


# The trunk.

def _sides(st: Stage, ys, ease):
    spans = [(y, *st.span(y, e)) for y, e in zip(ys, ease)]
    return [(a, y) for y, a, _ in spans], [(b, y) for y, _, b in spans]


def trunk_outline(st: Stage, bottom: float, ease: float, flare: float = 0.0, top: float | None = None) -> str:
    """The outline of a garment on the trunk, from the neck to ``bottom``."""
    fig = st.fig
    y0 = fig.y_nb if top is None else top
    ys = [y0, fig.y_sh + .4 * st.k, fig.y_sh + 4.5 * st.k, fig.y_chest, lerp(fig.y_chest, fig.y_under, .5), fig.y_under, lerp(fig.y_under, fig.y_waist, .35), fig.y_waist, lerp(fig.y_waist, bottom, .55), bottom]
    ys = [y for i, y in enumerate(ys) if y >= y0 and y <= bottom and (i == 0 or y > ys[i - 1])]
    es = [0.6 * st.k if y <= fig.y_nb else ease + flare * max(0.0, (y - fig.y_waist) / max(1e-6, bottom - fig.y_waist)) for y in ys]
    left, right = _sides(st, ys, es)
    if top is None:
        # The neck of a garment goes round the neck, and lower at the front.
        a, b = st_neck(st, y0)
        left[0], right[0] = (min(left[0][0], a - .3 * st.k), y0), (max(right[0][0], b + .3 * st.k), y0)
        dip = y0 + (3.2 if st.front else 1.2) * st.k
        return path(left[::-1]) + f" Q {(left[0][0] + right[0][0]) / 2},{dip} {right[0][0]},{right[0][1]} " + path(right)[path(right).index("C"):] + " Z"
    return path(left[::-1]) + " L " + path(right)[2:] + " Z"


def _chest(st: Stage, p, tone, ease: float = 1.0) -> None:
    """The shade under a woman's chest: one soft fold of the cloth, the same on
    both sides. It has no ink: a line there is a drawing of the body, and two
    lines that do not match are worse."""
    fig = st.fig
    if not st.front or not fig.female or not st.spec.body.bust:
        return
    size = .55 + .45 * st.spec.body.bust
    y, deep = lerp(fig.y_chest, fig.y_under, .88), 2.7 * st.k * size
    at = lambda a, v: st.at(a, y + v * deep, ease)
    over = [at(-66, -1.5), at(-52, -.45), at(-32, 0), at(-13, -.40), at(0, -.72), at(13, -.40), at(32, 0), at(52, -.45), at(66, -1.5)]
    under = [at(54, .70), at(33, 1.45), at(14, .95), at(0, .45), at(-14, .95), at(-33, 1.45), at(-54, .70)]
    p.fill(path([*over, *under], True), mix(tone, (84, 40, 104), .26))


def _collar(st: Stage, p, tone, wide=26.0, long=6.5) -> None:
    y = st.fig.y_nb - .6 * st.k
    for s in (-1, 1):
        if not st.sees(s * 20):
            continue
        a, b = st.at(s * 74, y, 1.2), st.at(s * 3, y + 3.0 * st.k, .8)
        tip = st.at(s * wide, y + long * st.k, .8)
        p.shape(path([(a[0], a[1] - 2.0 * st.k), (lerp(a[0], b[0], .5), a[1] - .4 * st.k), b, tip, (lerp(a[0], tip[0], .3), a[1] + 3.4 * st.k)], True), tone, IN, 0, 0)


def _buttons(st: Stage, p, x_of, y0, y1, n, tone):
    if st.sees(0):
        for i in range(n):
            y = lerp(y0, y1, (i + .5) / n)
            p.shape(oval(x_of(y), y, 1.45 * st.k * max(.55, st.view.c), 1.25 * st.k), tone, FINE, 0, 0)


def trunk(st: Stage, w: Clothes, z) -> None:
    fig, o, k = st.fig, w.o, st.k
    belt = fig.y_belt
    shirt = w.top

    def folds(p, tone):
        if st.spec.body.belly > .5:
            return
        # At the waist and at the edge, and the same on both sides: a curve in
        # the middle of a shirt is read as a chest.
        a, b = st.span(fig.y_waist, .5)
        d = mix(tone, (42, 20, 40), .30)
        for x, s in ((a, 1), (b, -1)):
            p.line(f"M {x},{fig.y_waist + 1.5 * k} q {s * 2.6 * k},{-.2 * k} {s * 5.2 * k},{-2.2 * k}", FINE, d)

    def shirt_marks(p):
        folds(p, shirt)
        _chest(st, p, shirt)
        if w.bare:
            if st.front and st.sees(0):
                x, y = st.at(0, lerp(fig.y_waist, belt, .55))
                p.line(f"M {x - 1.0 * k},{y} q {1.0 * k},{1.3 * k} {2.0 * k},0", FINE, mix(shirt, (42, 20, 40), .5))
        elif st.front and o.neckline != "collar":
            deep = {"v": 9.0, "scoop": 6.0, "crew": 2.0}.get(o.neckline, 2.0) * k
            y = fig.y_nb - 2 * k
            p.shape(path([st.at(-52, y), st.at(-24, y + deep * (.75 if o.neckline != "v" else .5)), st.at(0, y + deep + 2 * k), st.at(24, y + deep * (.75 if o.neckline != "v" else .5)), st.at(52, y), (st.at(0, y)[0], y - 6 * k)], True), w.skin, IN, 0, 0)
        elif st.sees(0) and w.shirt.placket:
            x = lambda y: st.at(0, y)[0]
            p.line(path([(x(y), y) for y in (fig.y_nb + 3 * k, fig.y_chest, fig.y_waist, belt + 6)]), FINE, mix(shirt, (42, 20, 40), .4))
            _buttons(st, p, x, fig.y_chest - 2 * k, belt, 3, mix(shirt, (42, 20, 40), .35))

    def body(p):
        top_ends = belt + 5 * k
        if w.coat.tail:
            _to_the_waist(st, p, top_ends, 1.0 * k, 0.0, shirt, shade_of(20 * k), lambda: shirt_marks(p))
        else:
            p.shape(trunk_outline(st, top_ends, 1.0 * k), shirt, OUT, shade_of(20 * k), LIT, lambda: shirt_marks(p))
        if w.shirt.ribs and not w.over:
            tone = mix(shirt, (42, 20, 40), .28)
            for y in (top_ends - 4.2 * k,):
                a, b = st.span(y, 1.0 * k)
                p.line(f"M {a},{y} Q {(a + b) / 2},{y + 1.6 * k} {b},{y}", IN, tone)
                for i in range(1, 9):
                    x = lerp(a, b, i / 9)
                    p.line(f"M {x},{y + 1.4 * k} V {top_ends - .6 * k}", FINE, tone)
        if w.coat.draw:
            w.coat.draw(st, p, w, top_ends)
        for a in w.worn:
            if a.trunk:
                a.trunk(st, p, w)

    if w.coat.tail:
        # The coat goes on below the waist as a part of its own, over this one.
        # What fills the joint when the body bends is under that part, and it
        # is narrower, so it has no corner outside the coat.
        seam = belt - .2 * k
        a, b = st.span(seam, 0)
        st.part("coat_join", "torso", 23.9, lambda p: p.within(box(a + 1.5 * k, seam - 2 * k, b - 1.5 * k, belt + 5 * k, 2), lambda: body(p)))
        st.part("torso", "torso", z["torso"], lambda p: p.within(box(a - 60 * k, fig.y_nb - 40 * k, b + 60 * k, seam, 0), lambda: body(p)))
    else:
        st.part("torso", "torso", z["torso"], body)

    def neck(p):
        nk = fig.neck
        r = lambda y: st_neck(st, y)
        ys = [fig.chin - .34 * fig.hh, fig.chin, fig.y_nb + 2 * k]
        # It ends inside the garment, so its corners do not show at the collar.
        inside = (0, 0, 2.2 * k)
        l, rr = [(r(y)[0] + i, y) for y, i in zip(ys, inside)], [(r(y)[1] - i, y) for y, i in zip(ys, inside)]
        p.shape(path(l[::-1]) + " L " + path(rr)[2:] + " Z", w.skin, OUT, shade_of(14 * k), 0,
                lambda: p.fill(box(-60, fig.chin - 40, 60, fig.chin + .10 * fig.hh), mix(w.skin, (84, 40, 104), .34)))
        del nk
    st.part("neck", "torso", z["neck"], neck)
    # The top of the neck again, on the head: a turn of the head opens no gap.
    st.part("neck_upper", "head", 34.5, lambda p: p.fill(
        poly([(st_neck(st, fig.chin - .3 * fig.hh)[0] + 1.4, fig.chin - .3 * fig.hh), (st_neck(st, fig.chin)[0] + 1.4, fig.chin + .05 * fig.hh),
              (st_neck(st, fig.chin)[1] - 1.4, fig.chin + .05 * fig.hh), (st_neck(st, fig.chin - .3 * fig.hh)[1] - 1.4, fig.chin - .3 * fig.hh)]), mix(w.skin, (84, 40, 104), .34)))

    def hips(p):
        tone = w.bottom
        a, b = st.span(fig.y_hipw, 1.4 * k)
        low = fig.y_crotch + 1.0 * k
        l, r = st.span(low, .4 * k)
        t0, t1 = st.span(belt - 3 * k, .6 * k)
        d = path([(t0, belt - 3 * k), (a, fig.y_hipw), (l, low), (lerp(l, r, .5), low + 1.5 * k), (r, low), (b, fig.y_hipw), (t1, belt - 3 * k)]) + " Z"
        if st.turn <= .5:
            p.shape(d, tone, OUT, shade_of(20 * k), LIT)
            return
        # Over the legs: a line at the back and at the front, and none across.
        p.shape(d, tone, 0, shade_of(20 * k), 0)
        # The thigh is as wide as the seat and goes on from it.
        for one in ([(t0, belt - 3 * k), (a, fig.y_hipw)], [(t1, belt - 3 * k), (b, fig.y_hipw)]):
            p.line(path(one), OUT)
    if not w.legs.hang:
        # Under the thighs the seat keeps its contour; over them it is only cloth.
        st.part("pelvis", "pelvis", z["pelvis"] if st.turn > .5 else z["far_leg_l"] - .5, hips)
        if st.turn <= .5:
            r = fig.leg_r[0]
            st.part("pelvis_front", "pelvis", z["near_leg_u"] + .4, lambda p: p.fill(
                box(st.span(belt)[0] + 1.8, belt - 3 * k, st.span(belt)[1] - 1.8, fig.y_crotch - r * .1, 4), w.bottom))


def st_neck(st: Stage, y: float):
    r, c, s = st.fig.neck.section(y), st.view.c, st.view.s
    mid = r.cl * c + r.cz * s
    k = 1.02 + .22 * st.turn
    return mid - math.hypot(r.rx * c, r.rzb * s) * k, mid + math.hypot(r.rx * c, r.rzf * s) * k


def _suspenders(st, p, w):
    k, fig = st.k, st.fig
    if w.coat.draw:
        return
    for s in (-1, 1):
        a = s * (28 if st.front else 150)
        if st.sees(a):
            pts = path([st.at(a, y, 1.4) for y in (fig.y_sh, fig.y_chest, fig.y_belt)])
            p.line(pts, 2.6 * k + RIM)
            p.line(pts, 2.6 * k, w.accent)


def _belt(st, p, w):
    if w.coat.hides_belt:
        return
    y, h = st.fig.y_belt + 1.5 * st.k, (2.6 if w.over else 1.6) * st.k
    a, b = st.span(y, 2.2 * st.k)
    tone = w.coat.belt or mix(w.accent, (74, 40, 34), .72)
    m = lerp(a, b, .5)
    p.shape(f"M {a},{y - h} Q {m},{y - h + 2.4} {b},{y - h} L {b},{y + h} Q {m},{y + h + 2.4} {a},{y + h} Z", tone, IN, (-2, 0), 0)
    if st.sees(0):
        x = st.at(0, y, 2.2 * st.k)[0]
        wide = 3.0 * st.k * max(.5, st.view.c)
        p.shape(box(x - wide, y - h - .8, x + wide, y + h + 1.2, 1), (240, 190, 84), IN * .9, 0, 0)
        if w.coat.belt:
            # A frame, with the belt in it.
            p.shape(box(x - wide * .48, y - h * .42, x + wide * .48, y + h * .60, .6), tone, FINE, 0, 0)


def _front_edges(st, y, half, ease):
    return st.at(-half, y, ease), st.at(half, y, ease)


def _coat(st: Stage, p, w: Clothes, bottom: float) -> None:
    """A garment with sleeves over the shirt: its body, what shows in its
    opening, and its lapels, by the facts of the part."""
    fig, k, tone = st.fig, st.k, w.outer
    ease = 2.2 * k
    button = lerp(fig.y_under, fig.y_waist, .7)
    is_open = w.is_open

    # The opening: from the neck, by the chest, to the button or to the edge.
    ys = [fig.y_nb - 3 * k, fig.y_sh + 4 * k, fig.y_chest, button] + ([bottom + 3] if is_open else [])
    half = [36, 25, 16, 10 if is_open else 6] + ([13] if is_open else [])

    def lapel(p, s):
        """Large, and lighter than the coat, so it reads."""
        if not st.sees(s * 30):
            return
        flap = mix(tone, (255, 250, 234), .20)
        a = [st.at(s * h, y, ease + .3) for h, y in zip(half[:4], ys[:4])]
        notch, tip = st.at(s * 60, fig.y_sh + 5.5 * k, ease + .4), st.at(s * 47, fig.y_chest + 1.5 * k, ease + .4)
        top = [a[0], (st.at(s * 62, fig.y_nb + 1 * k, ease)[0], fig.y_nb + 1 * k)]
        if .1 < st.turn < .9 and s < 0:
            # Half turned, the near lapel rolls round the neck. As a flat piece
            # its top is a point that stands up into the chin.
            n0, n1 = st_neck(st, fig.y_nb)
            # On the wide neck of a horse the roll is a spike.
            lift = (1.6 if n1 - n0 < 15 * k else -1.2) * k
            top = [(lerp(n0, n1, .52), fig.y_nb + 2.6 * k), (lerp(n0, n1, .16), fig.y_nb + .8 * k), (n0 - .6 * k, fig.y_nb - lift), (n0 - 2.6 * k, fig.y_nb + .6 * k)]
            a = [top[0], *a[1:]]
        p.shape(f"M {' L '.join(f'{x},{y}' for x, y in top)} L {notch[0]},{notch[1]} L {st.at(s * 45, fig.y_sh + 6.4 * k, ease)[0]},{fig.y_sh + 6.4 * k} "
                f"L {tip[0]},{tip[1]} L {a[3][0]},{a[3][1]} L {a[2][0]},{a[2][1]} L {a[1][0]},{a[1][1]} Z", flap, IN, 0, 0)

    def opening():
        if not st.front:
            p.line(path([(st.at(180, y)[0], y) for y in (fig.y_sh + 4 * k, fig.y_waist, bottom)]), FINE, mix(tone, (42, 20, 40), .35))
            return
        _chest(st, p, tone, ease)
        if w.coat.closed:
            # A small neck, and the left side goes over the right down to the belt.
            neck = [st.at(a, y, ease) for a, y in ((-40, ys[0]), (-26, fig.y_nb + 2.5 * k), (-4, fig.y_sh + 6 * k), (20, fig.y_nb + 2.5 * k), (40, ys[0]))]
            p.shape(path(neck) + " Z", w.top if not w.bare else w.skin, IN, (-2.0, 0), 0)
            p.line(path([st.at(a, y, ease) for a, y in ((20, fig.y_nb + 2.5 * k), (-4, fig.y_sh + 6 * k), (-20, fig.y_under), (-30, bottom + 3))]), IN)
            return
        low = bottom + 3 if is_open else button
        left, right = [st.at(-a, y, ease) for a, y in zip(half, ys)], [st.at(a, y, ease) for a, y in zip(half, ys)]
        p.shape(path(left) + " L " + path(right[::-1])[2:] + " Z", w.top, IN, (-2.2, 0), 0)
        if w.o.neckline == "collar" and st.sees(0):
            x = lambda y: st.at(0, y, ease)[0]
            _buttons(st, p, x, fig.y_chest, low, 2, mix(w.top, (42, 20, 40), .35))
        if not is_open:
            p.line(path([(st.at(4, y, ease)[0], y) for y in (button, bottom + 3)]), IN)
            _buttons(st, p, lambda y: st.at(12, y, ease)[0], button, fig.y_belt, 2, (240, 190, 84))
        if not w.coat.lapels:
            return
        for s in (-1, 1):
            lapel(p, s)
        if w.coat.pocket:
            y = fig.y_chest + 6 * k
            if st.sees(-52):
                q = st.at(-52, y, ease)
                p.shape(poly([(q[0] - 4 * k, y), (q[0] + 3.4 * k, y - .8 * k), (q[0] + 3.4 * k, y + 1.4 * k), (q[0] - 4 * k, y + 2.2 * k)]), w.accent, FINE, 0, 0)
    if w.coat.tail:
        _to_the_waist(st, p, bottom, ease, 1.2 * k, tone, shade_of(26 * k), opening)
    else:
        p.shape(trunk_outline(st, bottom, ease, 1.2 * k), tone, OUT, shade_of(26 * k), LIT, opening)
    if st.front:
        for s in (-1, 1):
            st.opening[s] = [st.at(s * a, y, ease) for a, y in zip(half, ys)]
            if w.coat.lapels:
                st.lapels[s] = lambda q, s=s: lapel(q, s)


for _name, _facts in {
    "coat": dict(lapels=True), "jacket": dict(lapels=True, pocket=True), "field_jacket": dict(lapels=True, pocket=True), "cardigan": dict(),
    "robe": dict(closed=True, full=True),
}.items():
    add("outer", _name, _coat, sleeves=True, tail=True, **_facts)
add("outer", "none")


@part("outer", "vest", armholes=True, hides_belt=True)
def _vest(st, p, w, bottom):
    fig, k, tone = st.fig, st.k, w.outer
    ease, button = 1.8 * k, fig.y_under

    def marks():
        if not st.front:
            return
        _chest(st, p, tone, ease)
        a = [st.at(-h, y, ease) for h, y in ((36, fig.y_nb - 2 * k), (24, fig.y_sh + 6 * k), (2, button))]
        b = [st.at(h, y, ease) for h, y in ((36, fig.y_nb - 2 * k), (24, fig.y_sh + 6 * k), (2, button))]
        p.shape(path(a) + " L " + path(b[::-1])[2:] + " Z", w.top, IN, (-2, 0), 0)
        if st.sees(0):
            x = lambda y: st.at(0, y, ease)[0]
            p.line(path([(x(y), y) for y in (button, fig.y_waist, bottom + 3)]), IN)
            _buttons(st, p, lambda y: x(y) - 2.4 * k, button, bottom - 1 * k, 3, (240, 190, 84))
    # As a coat: the shoulders are its own, and the arms go out of it.
    p.shape(trunk_outline(st, bottom, ease), tone, OUT, shade_of(24 * k), LIT, marks)


@part("outer", "apron", hides_belt=True, skirt=True)
def _bib(st, p, w, bottom):
    """The upper half of an apron, and its straps."""
    fig, k, tone = st.fig, st.k, w.outer
    if st.back:
        y = fig.y_belt - 1 * k
        x = st.at(180, y, 1.5)[0]
        for s in (-1, 1):
            p.shape(path([(x, y), (x + s * 6 * k, y - 3.4 * k), (x + s * 7 * k, y + 2 * k)], True), tone, IN, 0, 0)
        return
    y0, y1 = fig.y_chest - 2 * k, fig.y_belt + 6 * k
    for s in (-1, 1):
        if st.sees(s * 40):
            q = path([st.at(s * 46, fig.y_nb + 1 * k, 1.2), st.at(s * 38, fig.y_sh + 5 * k, 1.6), st.at(s * 34, y0 + 1.5 * k, 1.6)])
            p.line(q, 2.6 * k + RIM)
            p.line(q, 2.6 * k, tone)
    ys = (y0, lerp(y0, y1, .5), y1)
    left, right = [st.at(-a, y, 1.8 * k) for a, y in zip((38, 46, 70), ys)], [st.at(a, y, 1.8 * k) for a, y in zip((38, 46, 70), ys)]
    p.shape(path(left[::-1]) + " L " + path(right)[2:] + " Z", tone, OUT * .9, (-3, 0), LIT, lambda: _chest(st, p, tone, 1.8 * k))


# What hangs from the waist.

def _hem(st: Stage, y0: float, y1: float, a0: float, a1: float, flare: float, ease: float):
    """The two edges of a piece of cloth that hangs from ``y0`` to ``y1``
    between the angles ``a0`` and ``a1``, and the curve of its lower edge."""
    ring = st.fig.torso.section(max(st.fig.y_hipw, y0))

    def at(alpha, t):
        y = lerp(y0, y1, t)
        base = st.fig.torso.section(min(y, st.fig.y_hipw))
        e = ease + flare * t ** 1.25
        return st.at(alpha, y, e, base if y < st.fig.y_hipw else ring)
    ts = (0.0, .2, .45, .75, 1.0)
    left, right = [at(a0, t) for t in ts], [at(a1, t) for t in ts]
    if left[-1][0] > right[-1][0]:
        left, right = right, left
    return left, right


def _cloth(left, right, sag: float, waves: int = 3) -> str:
    """A hanging cloth with a hem that has folds."""
    (x0, y0), (x1, y1) = left[-1], right[-1]
    hem = [(lerp(x1, x0, i / (2 * waves)), lerp(y1, y0, i / (2 * waves)) + sag * (.55 + (.45 if i % 2 else -.3)) * math.sin(math.pi * min(1, max(0, i / (2 * waves))) ) ** .4 if 0 < i < 2 * waves else (y1 if i == 0 else y0)) for i in range(2 * waves + 1)]
    return path(left) + " L " + path(hem[::-1])[2:] + " L " + path(right[::-1])[2:] + " Z"


HANGS = dict(channel=SEATED_VIS[0], shown=1)

#: The knees and the ankles of a body that goes down to a chair and of one that sits on
#: it, from the pelvis, in lengths of the leg (``motion``: ``chair_sit_down`` and
#: ``chair_sit_idle``): near knee, far knee, near ankle, far ankle.
SEATED = (
    ("half_sits", SEATED_VIS[1], (.325, .19), (.555, .135), (.16, .69), (.44, .65)),
    ("sits", SEATED_VIS[2], (.36, -.09), (.555, -.135), (.285, .43), (.55, .39)),
)


def lap_hem(st: Stage, hang: float, near, far, near_foot, far_foot, up: float = 0.0):
    """The back and the front end of the hem of a skirt in the lap, or of a line
    that is ``up`` cm over it."""
    fig, k, s = st.fig, st.k, 1.0 if st.view.s >= 0 else -1.0
    hip, leg = st.p((0.0, fig.y_hip, 0.0)), fig.sole_y - fig.y_hip
    down = max(.10, (hang - .47) / .53) - up * k / leg / max(.1, near_foot[1] - near[1])
    return [(hip[0] + s * (lerp(a[0], b[0], down) * leg + dx * k), hip[1] + lerp(a[1], b[1], down) * leg) for a, b, dx in ((near, near_foot, -7.5), (far, far_foot, 8.5))]


def _lap(st: Stage, p, tone, hang: float, near, far, near_foot, far_foot, *, front: bool = False, marks=None) -> None:
    """The cloth of a skirt over bent legs: over the lap, over the knees and down
    the shins to its hem. ``front``: an apron, which does not go under the legs.
    ``marks``: what is drawn on the cloth, for its folds."""
    fig, k, s = st.fig, st.k, 1.0 if st.view.s >= 0 else -1.0
    hip, leg = st.p((0.0, fig.y_hip, 0.0)), fig.sole_y - fig.y_hip
    # A joint of the pose, on the screen.
    at = lambda q, dx=0.0, dy=0.0: (hip[0] + s * (q[0] * leg + dx * k), hip[1] + q[1] * leg + dy * k)
    down = max(.10, (hang - .47) / .53)
    along = lambda a, b, dx: at((lerp(a[0], b[0], down), lerp(a[1], b[1], down)), dx)
    thigh, calf = 7.0, 6.0
    x0, x1 = sorted(st.span(fig.y_belt, 1.6 * k), key=lambda x: x * s)
    y = fig.y_belt - 1.0 * k
    knee_top, knee_front = at(far, .5, -thigh), at(far, calf + 1.5, .5)
    hem_front, hem_back = along(far, far_foot, calf + 2.5), along(near, near_foot, -calf - 1.5)
    if front:
        inner = lerp(x0, x1, .42)
        edge = [(inner, y), at(near, -2.0, -thigh * .4), at(near, 1.0, 2.0), along(near, near_foot, 1.0)]
    else:
        seat = at((-.13, .02), -thigh * .8, 0.0)
        edge = [(x0, y), (seat[0], lerp(y, seat[1], .6)), at((-.10, .10), -thigh * .5, thigh * .5), at((near[0] * .55, lerp(.05, near[1], .55)), 0, thigh * 1.05),
                at(near, -calf, thigh * .9), hem_back]
    lap = [(x1, y), at((far[0] * .55, lerp(-.02, far[1], .6)), 0, -thigh * .95), knee_top, knee_front, hem_front]

    def folds():
        dark = mix(tone, (42, 20, 40), .30)
        p.line(path([(lerp(x0, x1, .65), y + 3 * k), at((near[0] * .6, near[1] * .6), 0, -1.0), at(near, 1.5, -1.5)]), FINE, dark)
        for t in (.3, .62):
            a, b = at(near, calf * .6, 1.0), at(far, calf * .2, 2.0)
            c, d = hem_back, hem_front
            p.line(path([(lerp(a[0], b[0], t), lerp(a[1], b[1], t) + 2 * k), (lerp(c[0], d[0], t), lerp(c[1], d[1], t) - 1)]), FINE, dark)
    p.shape(path(edge) + " L " + path(lap[::-1])[2:] + " Z", tone, OUT, shade_of(20 * k), LIT, marks or folds)


def _to_the_waist(st: Stage, p, bottom: float, ease: float, flare: float, tone, shade, marks) -> None:
    """The upper part of a coat or a jacket. It is one cloth with the lower
    part, so the edge where they meet has no ink, and the ink of its sides
    stops where the ink of the lower part starts."""
    fig, seam = st.fig, st.fig.y_belt - .6 * st.k
    p.shape(trunk_outline(st, bottom, ease, flare), tone, 0, shade, LIT, marks)
    side = trunk_outline(st, seam, ease, flare * (seam - fig.y_waist) / (bottom - fig.y_waist))
    p.line(side.rstrip().removesuffix("Z"), OUT)


def _from_the_waist(p, d: str, tone, shade, lit, marks) -> None:
    """The lower part of it, with no ink and no light on its upper edge."""
    p.shape(d, tone, 0, shade, (lit[0], 0) if lit else lit, marks)
    p.line(d.rstrip().removesuffix("Z"), OUT)


def hanging(st: Stage, w: Clothes, z) -> None:
    fig, o, k = st.fig, w.o, st.k
    leg = fig.sole_y - fig.y_hip
    wide = (-90.0 - st.view.yaw, 90.0 - st.view.yaw)
    pivot = lambda: ("pelvis", (st.at(0, fig.y_belt)[0] * .3, fig.y_belt))

    def creases(p, left, right, tone, n=3):
        d = mix(tone, (42, 20, 40), .30)
        for i in range(1, n + 1):
            t = i / (n + 1)
            a, b = (lerp(left[2][0], right[2][0], t), lerp(left[2][1], left[3][1], .4)), (lerp(left[-1][0], right[-1][0], t + (t - .5) * .1), left[-1][1] - 1)
            p.line(f"M {a[0]},{a[1]} Q {a[0]},{lerp(a[1], b[1], .5)} {b[0]},{b[1]}", FINE, d)

    if w.legs.hang:
        end = fig.y_hip + leg * w.legs.hang
        left, right = _hem(st, fig.y_belt - 2 * k, end, *wide, 9.0 * k, 1.4 * k)
        st.part("skirt", SKIRT_BONE, 20.0, lambda p: p.shape(_cloth(left, right, 2.6 * k, 4), w.bottom, OUT, shade_of(34 * k), LIT, lambda: creases(p, left, right, w.bottom, 4)), attachment=pivot(), **HANGS)
        for name, *pose in SEATED:
            st.part(f"skirt_{name}", "pelvis", 20.0, lambda p, pose=pose: _lap(st, p, w.bottom, w.legs.hang, *pose[1:]), channel=pose[0], shown=0)
    if w.shirt.hem and (not w.over or o.outer_length in ("hip", "waist")):
        # A tunic goes past the belt, and past a short coat that is over it.
        left, right = _hem(st, fig.y_belt - 2 * k, fig.y_hip + leg * (w.shirt.hem + (.17 if w.over else 0)), *wide, 3.6 * k, 1.6 * k)
        st.part("tunic", "pelvis", 21.0, lambda p: p.shape(_cloth(left, right, 1.6 * k, 3), w.top, OUT, shade_of(28 * k), LIT, lambda: creases(p, left, right, w.top, 3)))
    if w.coat.skirt and not st.back:
        end = fig.y_hip + leg * LENGTHS["knee"]
        left, right = _hem(st, fig.y_belt - 1 * k, end, -74, 74, 3.4 * k, 3.0 * k)

        def skirt(p):
            def pocket():
                creases(p, left, right, w.outer, 1)
                y = lerp(fig.y_belt, end, .32)
                if st.sees(0):
                    x, h = st.at(0, y, 4)[0], 8.5 * k * max(.6, st.view.c)
                    p.shape(box(x - h, y, x + h, y + 10 * k, 2), mix(w.outer, (255, 250, 234), .16), IN, 0, 0)
            p.shape(_cloth(left, right, 2.0 * k, 2), w.outer, OUT, (-4, 0), LIT, pocket)
            a, b = st.span(fig.y_belt, 3.0 * k)
            p.shape(box(a, fig.y_belt - 2.2 * k, b, fig.y_belt + 2.0 * k, 1.6), mix(w.outer, (42, 20, 40), .22), IN, 0, 0)
        st.part("apron_skirt", SKIRT_BONE if w.legs.hang else "pelvis", 22.0, skirt, attachment=pivot() if w.legs.hang else None,
                **(HANGS if w.legs.hang else {}))
        if w.legs.hang:
            for name, *pose in SEATED:
                st.part(f"apron_{name}", "pelvis", 22.0, lambda p, pose=pose: _lap(st, p, w.outer, .62, *pose[1:], front=True), channel=pose[0], shown=0)
    if not w.coat.tail:
        return
    end = fig.y_hip + leg * LENGTHS[o.outer_length]
    tone = w.outer
    short = o.outer_length in ("hip", "waist")
    flare = (3.0 if short else 11.0) * k
    # Its sides start on the sides of the upper part.
    start = fig.y_belt - 1.0 * k
    is_open = w.is_open
    if short:
        left, right = _hem(st, start, end, *wide, flare, 3.0 * k)

        def tail(p):
            def split():
                if st.sees(0) and st.front:
                    p.line(path([st.at(9 if is_open else 4, y, 2.2 * k) for y in (start, lerp(start, end, .5), end + 2)]), IN)
                elif st.back:
                    p.line(path([(st.at(180, y)[0], y) for y in (lerp(start, end, .3), end + 2)]), IN)
            _from_the_waist(p, _cloth(left, right, 1.4 * k, 2), tone, shade_of(28 * k), LIT, split)
        st.part("coat_tail", "pelvis", 24.0, tail)
        return
    # A long coat: a lining behind the legs, and the front over them.
    left, right = _hem(st, start, end, *wide, flare, 3.0 * k)
    lining = mix(tone, (42, 20, 40), .45)
    st.part("coat_lining", PANEL_BONES[1], 4.0 if st.front else 21.0, lambda p: p.shape(
        _cloth(left, right, 2.6 * k * (w.coat.hem or 1), 4), lining if st.front else tone, OUT, 0 if st.front else shade_of(34 * k), 0 if st.front else (LIT[0], 0),
        None if st.front else (lambda: w.coat.back(st, p, w, left, right, start, end)) if w.coat.back else (lambda: creases(p, left, right, tone, 3))), attachment=pivot())
    if st.back:
        return

    def fronts(p):
        if w.coat.closed:
            # A wrapped robe is one cloth in front, and its edge goes down it.
            l, r = _hem(st, start, end, *wide, flare, 2.4 * k)

            def wrap():
                creases(p, l, r, tone, 3)
                # A coat with buttons goes on straight down from them.
                a, turn = (w.coat.closes_at, 0) if w.coat.closes_at else (-20, -10)
                if st.sees(a):
                    p.line(path([st.at(a + turn * t, min(lerp(start, end, t), fig.y_hipw), flare * t)[:1] + (lerp(start, end, t),) for t in (0, .35, .7, 1.02)]), IN)
            _from_the_waist(p, _cloth(l, r, 2.6 * k, 4), tone, shade_of(34 * k), LIT, wrap)
            return
        gap = w.coat.gap or (16.0 if is_open else 5.0)
        spread = w.coat.spread or (22 if is_open else 12)
        for s in (1, -1):
            if s > 0 and st.turn > .9:
                continue
            a0, a1 = (gap, wide[1]) if s > 0 else (wide[0], -gap)
            l, r = _hem(st, start, end, a0, a1, flare, 2.4 * k)
            # The opening widens to the hem.
            edge = l if s > 0 else r
            far = _hem(st, start, end, s * (gap + spread), s * (gap + spread), flare, 2.4 * k)[0]
            edge[:] = [(lerp(e[0], f[0], (i / 4) ** 1.3), e[1]) for i, (e, f) in enumerate(zip(edge, far))]
            if r[-1][0] - l[-1][0] < 2.0:
                continue
            _from_the_waist(p, _cloth(l, r, 2.4 * k * (w.coat.hem or 1), 2), tone, shade_of(30 * k) if s < 0 or st.turn < .5 else (-2, 0), LIT,
                    (lambda l=l, r=r, edge=edge: w.coat.panel(st, p, w, l, r, edge)) if w.coat.panel else (lambda l=l, r=r: creases(p, l, r, tone, 2 if s < 0 else 1)))
    st.part("coat_front", PANEL_BONES[0], 24.0, fronts, attachment=pivot())


def _scarf(st, p, w):
    fig, k = st.fig, st.k
    y = fig.y_nb - .5 * k
    a, b = st.span(y, 3.4 * k)
    if st.front:
        x, yy = st.at(-16, y + 4 * k, 3)
        tail = [(x - 3.4 * k, yy), (x - 6.4 * k, yy + 24 * k), (x + 1.2 * k, yy + 26 * k), (x + 3.6 * k, yy)]
        p.shape(path(tail) + " Z", w.accent, OUT * .8, (-2.2, 0), 0, lambda: [p.line(f"M {x - 9 * k},{yy + d * k} h {16 * k}", 1.8 * k, mix(w.accent, (255, 250, 234), .55)) for d in (17, 20.5)])
    m = lerp(a, b, .5)
    p.shape(path([(a - .6 * k, y - 2.8 * k), (m, y - 1.0 * k), (b + .6 * k, y - 2.8 * k), (b + 1.6 * k, y + 2 * k), (m, y + 7.0 * k), (a - 1.6 * k, y + 2 * k)], True), w.accent, OUT * .9, (-3, 0), LIT,
            lambda: p.line(f"M {lerp(a, b, .2)},{y + 1.6 * k} Q {m},{y + 4.6 * k} {lerp(a, b, .84)},{y + 1.2 * k}", FINE, mix(w.accent, (42, 20, 40), .4)))


def tie_at(st):
    """The knot of a bow tie. The long face of Will Force hides the collar
    from the front, so there it is lower."""
    low = (8.0 if st.turn < .1 else 6.5) if st.spec.head.portrait == "will_force" else 3.0
    return st.at(0, st.fig.y_nb + low * st.k, 2)


def _bow_tie(st, p, w):
    if not st.front:
        return
    k = st.k
    x, y = tie_at(st)
    if st.turn > .9:
        # From the side: the knot at the front, and one wing on this side.
        p.shape(path([(x, y), (x - 2.6 * k, y - 3.4 * k), (x - 5.0 * k, y - 3.0 * k), (x - 5.0 * k, y + 3.2 * k), (x - 2.6 * k, y + 3.2 * k)], True), w.accent, IN, (-1.4, 0), 0)
        p.shape(oval(x + .4 * k, y, 1.6 * k, 2.2 * k), w.accent, IN * .9, 0, 0)
        return
    h = 6.6 * k * max(.62, st.view.c)
    for s in (-1, 1):
        p.shape(path([(x, y), (x + s * h * .55, y - 3.6 * k), (x + s * h, y - 3.4 * k), (x + s * h * 1.02, y + 3.4 * k), (x + s * h * .55, y + 3.4 * k)], True), w.accent, IN, (-1.4, 0), 0)
    p.shape(oval(x, y, 1.9 * k, 2.3 * k), w.accent, IN * .9, 0, 0)


def _necklace(st, p, w):
    if st.front:
        pts = [st.at(a, st.fig.y_nb + d * st.k, 1.6) for a, d in ((-44, 2), (-22, 6), (0, 8), (22, 6), (44, 2))]
        p.puffs([(x, y, 1.5 * st.k) for x, y in pts], w.accent, 1.2, 0)


# ``neck`` is drawn over the collar and ``trunk`` on the trunk.
add("accessory", "scarf", neck=_scarf, muffles=True)
add("accessory", "bow_tie", neck=_bow_tie)
add("accessory", "necklace", neck=_necklace)
add("accessory", "belt", trunk=_belt)
add("accessory", "suspenders", trunk=_suspenders)


def neckwear(st: Stage, w: Clothes) -> None:
    fig, k = st.fig, st.k
    tone = mix(w.outer if w.coat.closed else w.top, (255, 250, 234), .25)

    def draw(p):
        if w.o.neckline == "collar" and not w.muffled:
            if st.front:
                _collar(st, p, tone)
            else:
                a, b = st.span(fig.y_nb, .8 * k)
                p.shape(box(a, fig.y_nb - 3.4 * k, b, fig.y_nb + 2.4 * k, 2.4), tone, IN, (-2, 0), 0)
        for a in w.worn:
            if a.neck and not (a.name == "scarf" and w.coat.scarf):
                a.neck(st, p, w)
    st.part("neckwear", "torso", 35.0, draw)
    if w.muffled and w.coat.scarf:
        w.coat.scarf(st, w)


def draw(st: Stage) -> None:
    w = Clothes(st)
    z = zmap_for(st.view, tucked=False)
    legs(st, w, z)
    trunk(st, w, z)
    if w.o.outer == "kimono":
        from . import kimono

        kimono.collar(st, w)
        kimono.skirt(st, w)
        kimono.sleeves(st, w, z)
        if any(a.knot for a in w.worn):
            kimono.knot(st, w, z)
    else:
        hanging(st, w, z)
    arms(st, w, z)
    neckwear(st, w)
    st.clothes = w


__all__ = ["Clothes", "LENGTHS", "draw"]
