"""The things on the clothes that tell who a person is, in the cartoon look:
armour, pouches, badges, trim, patches and tools of a trade.

A resident names them in ``game.gear``, as it names what it carries. Each is
drawn from the body that it is on, so it fits each person in each view. A
detail belongs to a part of the figure, its carrier (``on``): it moves on the
bone of that part and is painted just over it, wherever the pose puts it.

Few and large: a detail must read when the person is 110 pixels tall.
"""

from __future__ import annotations

import math
from typing import Callable, Dict

from ...authoring.toon_pen import box, oval, path, poly
from ...gate_administration_mark import PLAIN, Mark, mark_points
from ..draw import SIDES
from ..drape import PANEL_BONES
from .figure import HANGS, SEATED, Clothes, _hem, _joint, _lap, lap_hem, limb, st_neck, tie_at, trunk_outline
from .stage import COOL, FAR, FINE, IN, INK, LIT, OUT, RIM, Stage, lerp, mix, shade_of, vivid

GOLD, STEEL, LEATHER, LINEN = (240, 190, 84), (176, 188, 204), (134, 84, 52), (248, 240, 222)
COOL = (84, 40, 104)
DETAILS: Dict[str, Callable[[Stage, Clothes], None]] = {}


def detail(fn):
    DETAILS[fn.__name__] = fn
    return fn


def on(st: Stage, carrier: str, name: str, draw, over: float = .02, **swap) -> None:
    """A part on the bone of ``carrier`` and just over it. A carrier that this
    view does not draw has no detail."""
    base = next((p for p in st.parts if p.name == carrier), None)
    if base is not None:
        st.part(name, base.bone, base.z, draw, attachment=base.attachment, **swap)
        st.over[name] = (carrier, over)


def on_shoulder(st: Stage, depth: str) -> str:
    """What carries a thing on the top of the arm. From the front and from
    behind it is the trunk's cover of the shoulder, which is over the arm."""
    return f"{depth}_shoulder" if st.turn < .1 else f"{depth}_arm_u"


def under_belt(st: Stage) -> str:
    """The part of a coat that is under the belt: one piece on a short coat."""
    return "coat_tail" if any(p.name == "coat_tail" for p in st.parts) else "coat_front" if st.front else "coat_lining"


def at_waist(st: Stage, name: str, draw, z: float = 24.6) -> None:
    """On the pelvis, over a coat and under the arms."""
    st.part(name, "pelvis", z, draw)


def shoulder_pad(st: Stage, side: str, S, E, radii, start: float, end: float) -> str:
    """The outline of a pad on the top of an arm. From the front and from
    behind it is full on its outer side and flat to the neck: a pad that is as
    wide on both sides goes over the collar."""
    if st.turn > .1:
        return limb(st, S, E, radii, start=start, end=end, round_end=False)
    inner = [r * t for r, t in zip(radii, (.42, .62, .80, .84)[-len(radii):])]
    # The right arm is on the left of the picture from the front.
    outer_left = (side == "right") == st.front
    return limb(st, S, E, radii if outer_left else inner, other=inner if outer_left else radii, start=start, end=end, round_end=False)


def far(st: Stage, depth: str, tone):
    return mix(tone, COOL, FAR) if depth == "far" and st.turn > .5 else tone


def ends(st: Stage, side: str, *names):
    return [st.joint(f"{side}_{n}") for n in names]


def across(a, b, t: float, off: float):
    """A place on the limb from ``a`` to ``b``: ``off`` cm to its side."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = max(1e-6, math.hypot(dx, dy))
    return a[0] + dx * t - dy / n * off, a[1] + dy * t + dx / n * off


def cuff(p, st, a, b, r0, r1, start, end, tone, ink=OUT * .85, marks=None):
    d = limb(st, a, b, (r0, (r0 + r1) / 2, r1), start=start, end=end, round_end=False, round_start=False)
    p.shape(d, tone, ink, shade_of(r0 * 2), LIT, marks)


def round_(st: Stage, n: int = 24):
    """The angles of the trunk that show, from the left of the picture to its
    right, with how much each faces the eye. What goes round a body is placed
    by these: an even spacing on the picture is flat, and its middle is in the
    wrong place when the body is turned."""
    for i in range(n + 1):
        t = -87 + 174 * i / n
        yield t - st.view.yaw, math.cos(math.radians(t))


def ring_line(st: Stage, y: float, ease: float, sag: float):
    """A level line round the trunk, that hangs ``sag`` at its nearest place."""
    return [(st.at(a, min(y, st.fig.y_hipw), ease)[0], y + sag * see) for a, see in round_(st, 12)]


def star(x, y, r, points=5):
    return poly([(x + math.sin(i * math.pi / points) * r * (1 if i % 2 == 0 else .46), y - math.cos(i * math.pi / points) * r * (1 if i % 2 == 0 else .46)) for i in range(2 * points)])


# Armour.

MAIL = (142, 152, 170)


def _ring(p, x, y, r, tone, wide=1.0):
    w = r * wide
    p.line(f"M {x - w:.2f},{y:.2f} q {w * .2:.2f},{r * 1.5:.2f} {w:.2f},{r * 1.5:.2f} q {w * .8:.2f},0 {w:.2f},{-r * 1.5:.2f}", FINE, tone)


@detail
def chain_mail(st, w):
    """A shirt of mail: long sleeves, a skirt to the middle of the thigh and a
    collar, all of rings, with a brass edge."""
    fig, k, (rs, re, rw) = st.fig, st.k, st.fig.arm_r
    dark, size = mix(MAIL, INK, .50), 1.75 * k

    def body_rings(p, y0, y1, e, spread=0.0, sag=2.6 * k):
        rows, step = max(2, round((y1 - y0) / (size * 2.0))), 15.0
        for i in range(-1, rows):
            y = lerp(y0, y1, (i + .5) / rows)
            for j in range(24):
                a = (j + .5 * (i % 2)) * step - 180
                see = math.cos(math.radians(a + st.view.yaw))
                if see > .16:
                    x = st.at(a, min(y, fig.y_hipw), e + spread * max(0.0, (i + .5) / rows))[0]
                    _ring(p, x, y + sag * see, size * 1.08, dark, .30 + .70 * see)

    def shirt(p):
        low = fig.y_belt + 5 * k
        p.shape(trunk_outline(st, low, 2.2 * k), MAIL, OUT, shade_of(24 * k), LIT, lambda: body_rings(p, fig.y_nb + 1 * k, low, 1.6 * k))
    on(st, "torso", "mail_shirt", shirt, .08)

    def skirt(p):
        y0, end = fig.y_belt - 2 * k, fig.y_hip + (fig.sole_y - fig.y_hip) * .30
        left, right = _hem(st, y0, end, -90.0 - st.view.yaw, 90.0 - st.view.yaw, 5.0 * k, 2.4 * k)
        (xa, ya), (xb, yb) = left[-1], right[-1]
        # The nearest place of the edge is the lowest.
        d = path(left) + f" Q {(xa + xb) / 2},{ya + 4.4 * k} {xb},{yb} L " + path(right[::-1])[2:] + " Z"
        p.shape(d, MAIL, OUT, shade_of(28 * k), LIT, lambda: (body_rings(p, y0 + 5 * k, end + 1 * k, 2.4 * k, 5.0 * k), p.line(f"M {xa},{ya - 1.2 * k} Q {(xa + xb) / 2},{ya + 3.2 * k} {xb},{yb - 1.2 * k}", 1.9 * k, GOLD)))
    st.part("mail_skirt", "pelvis", 22.5, skirt, **HANGS)

    def lap(p, pose):
        # It is short: it goes over the lap, to the knees.
        (x0, y0), (x1, y1) = lap_hem(st, .47, *pose)
        top, low = fig.y_belt - 2 * k, max(y0, y1) + 14 * k
        a, b = min(st.span(fig.y_belt, 12 * k)[0], x0, x1), max(st.span(fig.y_belt, 12 * k)[1], x0, x1)

        def marks():
            for i in range(-1, round((low - top) / (size * 2.0))):
                for j in range(round((b - a) / (size * 2.2)) + 2):
                    _ring(p, a + (j + .5 * (i % 2)) * size * 2.2, top + (i + .5) * size * 2.0, size, dark)
            p.line(path([(x0, y0 - 1.2 * k), (x1, y1 - 1.2 * k)]), OUT, GOLD)
        _lap(st, p, MAIL, .47, *pose, marks=marks)
    for name, channel, *pose in SEATED:
        st.part(f"mail_skirt_{name}", "pelvis", 22.5, lambda p, pose=pose: lap(p, pose), channel=channel, shown=0)

    for depth, side, _ in SIDES:
        S, E, W = ends(st, side, "shoulder", "elbow", "wrist")
        tone, line = far(st, depth, MAIL), far(st, depth, dark)

        def rings(p, a, b, r, t0, t1):
            long = math.dist(a, b) * (t1 - t0)
            rows = max(2, round(long / (size * 1.75)))
            for i in range(rows):
                for j in (-1, 0, 1) if i % 2 else (-.5, .5):
                    x, y = across(a, b, lerp(t0, t1, (i + .5) / rows), j * r * .92)
                    _ring(p, x, y, size, line)

        def upper(p, S=S, E=E, tone=tone):
            r = rs + 1.9 * k
            p.shape(limb(st, S, E, (rs * 1.10 + 1.8 * k, r, (re + rs) / 2 + 1.9 * k, re + 1.9 * k)), tone, OUT, shade_of(r * 2), LIT, lambda: rings(p, S, E, r, .02, 1.0))

        def lower(p, E=E, W=W, tone=tone):
            r = re + 2.0 * k
            p.shape(limb(st, E, W, (r, (r + rw) / 2 + 1.6 * k, rw + 3.0 * k), end=.80, round_end=False), tone, OUT, shade_of(r * 2), LIT, lambda: rings(p, E, W, r * .9, -.16, .76))
            cuff(p, st, E, W, rw + 3.2 * k, rw + 3.4 * k, .72, .84, far(st, depth, GOLD), IN)
        ru, rl = re + 1.9 * k, re + 2.0 * k
        _joint(st, f"{depth}_mail_elbow", f"{depth}_arm_u", f"{depth}_arm_l", S, E, W, (ru, lerp(ru, rs + 1.9 * k, .5)), (rl, rl), rl * 2, tone,
               marks=lambda p, above, S=S, E=E, W=W: rings(p, S, E, rs + 1.9 * k, .02, 1.0) if above else rings(p, E, W, rl * .9, -.16, .76))
        on(st, f"{depth}_arm_u", f"{depth}_mail_u", upper, .07)
        on(st, f"{depth}_arm_l", f"{depth}_mail_l", lower, .20)

    def collar(p):
        a, b = st.span(fig.y_nb, 2.0 * k)
        y = fig.y_nb - 4 * k
        d = f"M {a - 1.5 * k},{y + 8 * k} Q {(a + b) / 2},{y + 14 * k} {b + 1.5 * k},{y + 8 * k} L {b},{y} Q {(a + b) / 2},{y + 3.6 * k} {a},{y} Z"
        p.shape(d, MAIL, OUT * .85, (-2, 0), LIT, lambda: [
            _ring(p, (a + b) / 2 + (b - a) / 2 * math.sin(t), y + (1.6 + 3.4 * i + 3.2 * math.cos(t)) * k, size, dark, max(.35, math.cos(t)))
            for i in range(3) for t in (math.radians(24 * (j + .5 * (i % 2)) - 84) for j in range(8)) if math.cos(t) > .1])
    st.part("mail_collar", "torso", 35.2, collar)


class Cuirass:
    """The form of a plate that goes round the chest, from the shoulders to
    ``low``. ``e`` is how far it stands off the body, and ``full`` how far its
    front stands out more."""

    def __init__(self, st, low: float, e: float = 3.6, full: float = 5.2):
        self.st, self.low, self.e, self.full, self.sag = st, low, e * st.k, full * st.k, 4.0 * st.k
        # The opening is a ring round the neck, not a cut in the chest: it is
        # lowest at its near side, and lower again in front.
        n0, n1 = st_neck(st, st.fig.y_nb)
        self.nx, self.wide = (n0 + n1) / 2 + 1.4 * st.k * st.view.s, (n1 - n0) / 2 + 3.4 * st.k
        self.ring = [self.neck(t) for t in range(-88, 89, 11)]

    def deep(self, y):
        """How far the steel stands off the chest: one round form, whatever is
        under it."""
        fig = self.st.fig
        t = (y - fig.y_sh) / (fig.y_belt - fig.y_sh)
        return self.full * math.sin(math.pi * max(0.0, min(1.0, t)) ** .82)

    def at(self, a, y):
        r, t, e = self.st.fig.torso.section(y), math.radians(a), self.e
        z = (r.rzf + e + self.deep(y) if math.cos(t) > 0 else r.rzb + e) * math.cos(t)
        return ((r.rx + e) * math.sin(t) + r.cl) * self.st.view.c + (r.cz + z) * self.st.view.s, y

    def sides(self, y):
        r, c, s, e = self.st.fig.torso.section(y), self.st.view.c, self.st.view.s, self.e
        mid = r.cl * c + r.cz * s
        front, back = r.rzf + e + self.deep(y), r.rzb + e
        return mid - math.hypot((r.rx + e) * c, back * s), mid + math.hypot((r.rx + e) * c, front * s)

    def neck(self, t):
        st = self.st
        ahead = max(0.0, math.cos(math.radians(t - st.view.yaw)))
        return self.nx + self.wide * math.sin(math.radians(t)), st.fig.y_nb + 4.6 * st.k + (3.4 * math.cos(math.radians(t)) + 5.0 * ahead * math.cos(math.radians(t)) ** .5) * st.k

    def level(self, y):
        """A line round the plate at the height ``y``."""
        a, b = self.sides(y)
        return [(lerp(a, b, .5 + .5 * math.sin(math.radians(t))), y + self.sag * math.cos(math.radians(t))) for t in range(-90, 91, 15)]

    def path(self) -> str:
        st, k, fig, ring, sides, low = self.st, self.st.k, self.st.fig, self.ring, self.sides, self.low
        arm = fig.y_chest + 5 * k
        (l0, r0), strap = sides(arm), 5.0 * k
        s0, s1 = (max(l0 + 1.5 * k, ring[0][0] - strap), ring[0][1] + 1.2 * k), (min(r0 - 1.5 * k, ring[-1][0] + strap), ring[-1][1] + 1.2 * k)
        # From the side of the body the armhole does not show, only its edge.
        bend = (.16, .62 if .1 < st.turn else .16)
        hole = lambda s, x, i=0: [s, (lerp(s[0], x, bend[i]), lerp(s[1], arm, .48)), (x, arm)]
        ys = [y for y in (lerp(arm, fig.y_under, .5), fig.y_under, fig.y_waist) if y < low - 2 * k] + [low]
        return (path(ring) + " L " + path(hole(s1, r0, 1) + [(sides(y)[1], y) for y in ys])[2:] + " L " + path(self.level(low)[::-1])[2:]
                + " L " + path([(sides(y)[0], y) for y in ys[::-1]] + hole(s0, l0)[::-1])[2:] + " Z")


@detail
def breastplate(st, w):
    """A plain steel breastplate over the mail, with a cap on each shoulder
    and a sword belt."""
    fig, k = st.fig, st.k
    steel = vivid(w.outer)
    dark, form, sag = mix(steel, INK, .42), Cuirass(st, fig.y_belt + 1.0 * k), 4.0 * k
    at, ring, low = form.at, form.ring, form.low

    def plate(p):
        def marks():
            mid = 0 if st.front else 180
            top = form.neck(mid + st.view.yaw)[1] if abs(math.cos(math.radians(mid + st.view.yaw))) > .1 else fig.y_sh
            if st.turn < .9:
                p.line(path([at(mid, y) for y in (max(top, fig.y_sh + 3 * k), fig.y_chest, fig.y_under, fig.y_waist, low + sag)]), IN, dark)
            p.line(path(form.level(fig.y_under + 2 * k)), IN * .9, dark)
            if st.front:
                g = [at(a, y) for a, y in ((-40, fig.y_chest - 3 * k), (-26, fig.y_chest - 4 * k), (-20, fig.y_chest + 1 * k), (-28, fig.y_under - 5 * k), (-40, fig.y_chest + 5 * k))]
                p.fill(path(g, True), (255, 255, 255), .72)
        p.shape(form.path(), steel, OUT, shade_of(28 * k), LIT, marks)
        for x, y in (ring[0], ring[-1])[1 if st.turn > .9 else 0:]:
            # The rivet of each strap.
            p.shape(oval(x + (-2.4 if x < form.nx else 2.4) * k, y + 5.2 * k, 1.5 * k), GOLD, FINE * .8, 0, 0)
    on(st, "torso", "breastplate", plate, .20)

    def belt(p):
        y = fig.y_belt + 2.0 * k
        up, down = ring_line(st, y - 2.4 * k, 4.4 * k, sag), ring_line(st, y + 2.4 * k, 4.4 * k, sag)
        p.shape(path(up) + " L " + path(down[::-1])[2:] + " Z", LEATHER, IN * 1.1, (-2, 0), 0)
        if st.sees(0):
            see = st.view.facing(0)
            x, yy = st.at(0, y, 4.6 * k)[0], y + sag * see
            wide = 3.6 * k * max(.45, see)
            p.shape(box(x - wide, yy - 3.4 * k, x + wide, yy + 3.4 * k, 1), GOLD, IN * .9, 0, 0)
    st.part("sword_belt", "pelvis", 24.8, belt)

    rs = fig.arm_r[0]
    for depth, side, _ in SIDES:
        S, E = ends(st, side, "shoulder", "elbow")

        def cap(p, S=S, E=E, side=side, tone=far(st, depth, steel)):
            r = rs * 1.42 + 1.4 * k
            cuff(p, st, S, E, r * .96, r * .96, .20, .40, tone, OUT * .9)
            p.shape(shoulder_pad(st, side, S, E, (r * .86, r * 1.03, r), -.12, .24), tone, OUT * .9, shade_of(r * 2), LIT)
        on(st, on_shoulder(st, depth), f"{depth}_shoulder_cap", cap, .10)


@detail
def dividers(st, w):
    """A pair of brass compasses that hangs from the belt, over the hip."""
    k, y, a = st.k, st.fig.y_belt + 3.0 * st.k, 27
    if not st.sees(a):
        return
    x, near = st.at(a, y, 5.0 * k)[0], max(.6, st.view.facing(a))

    def draw(p):
        top, foot = (x, y + 2.0 * k), y + 20.0 * k
        for way in (-1, 1):
            leg = (x + way * 5.2 * k * near, foot)
            p.line(path([top, leg]), 2.6 * k, INK)
            p.line(path([top, leg]), 1.4 * k, GOLD)
        p.line(path([(x - 3.0 * k * near, y + 12.6 * k), (x, y + 13.8 * k), (x + 3.0 * k * near, y + 12.6 * k)]), 1.0 * k, INK)
        p.shape(oval(top[0], top[1], 2.5 * k), GOLD, IN, 0, 0)
    # On a chair they are under the table.
    st.part("dividers", "pelvis", 25.2, draw, **HANGS)


@detail
def plume(st, w):
    """A feather on the crown of a helmet, that goes back."""
    h, hh = st.head, st.head.hh
    side = max(st.turn, .55) * (1 if st.front or st.turn > .1 else -1)
    x, y = h.at(h.turned(0, -.06), -.10)
    tip = lambda dx, dy: (x - dx * hh * side, y + dy * hh)

    def draw(p):
        quill = [tip(*q) for q in ((0, .06), (.10, -.20), (.42, -.36), (.80, -.20), (1.00, .12), (.86, .16), (.70, .06), (.62, .16), (.46, .0), (.34, .08), (.20, .02))]
        p.shape(path(quill, True), w.accent, OUT * .9, (-hh * .05, 0), LIT, lambda: p.line(path([tip(*q) for q in ((.02, .02), (.20, -.16), (.50, -.20), (.84, .06))]), FINE, mix(w.accent, INK, .4)))
        p.shape(oval(x, y + hh * .04, hh * .055), GOLD, IN * .9, 0, 0)
    st.part("plume", "head", 56.8, draw)


# Bags, belts and tools.

@detail
def pouches(st, w):
    """Two leather pouches on the belt."""
    k, y = st.k, st.fig.y_belt + 2.5 * st.k
    hide = mix(LEATHER, w.accent, .12)

    def draw(p):
        for a, size in ((-58, 1.0), (56, .84), (-128, .9)):
            if not st.sees(a):
                continue
            x = st.at(a, y, 4.2 * k)[0]
            wide, tall = 4.8 * k * size * max(.72, st.view.facing(a)), 9.4 * k * size
            p.shape(box(x - wide, y, x + wide, y + tall, 2.4 * k), hide, OUT * .8, (-2, 0), LIT)
            p.shape(path([(x - wide, y), (x - wide * .9, y + tall * .42), (x, y + tall * .60), (x + wide * .9, y + tall * .42), (x + wide, y)]) + " Z", mix(hide, INK, .22), IN * .9, 0, 0)
            p.shape(oval(x, y + tall * .50, 1.2 * k), GOLD, FINE * .8, 0, 0)
    at_waist(st, "pouches", draw)


@detail
def satchel(st, w):
    """A bag at the right hip, and its strap over the left shoulder."""
    fig, k = st.fig, st.k
    hide = LEATHER
    e = 3.4 * k

    def strap(p):
        spots = ((50, fig.y_sh + 1 * k), (22, fig.y_chest), (-18, fig.y_under), (-62, fig.y_belt + 3 * k)) if st.front else ((130, fig.y_sh + 1 * k), (160, fig.y_chest), (202, fig.y_under), (246, fig.y_belt + 3 * k))
        line = path([st.at(a, y, e) for a, y in spots])
        p.line(line, 3.0 * k + RIM)
        p.line(line, 3.0 * k, hide)
    on(st, "torso", "satchel_strap", strap, .24)

    def bag(p):
        y = fig.y_belt + 6 * k
        x = st.at(-78, y, 6 * k)[0]
        wide = 9.5 * k * lerp(.72, 1.0, st.turn)
        p.shape(box(x - wide, y, x + wide, y + 15 * k, 3 * k), hide, OUT, (-3, 0), LIT)
        p.shape(path([(x - wide, y + .5 * k), (x - wide * .96, y + 7 * k), (x, y + 9.5 * k), (x + wide * .96, y + 7 * k), (x + wide, y + .5 * k)]) + " Z", mix(hide, (255, 250, 234), .14), IN, 0, 0)
        p.shape(box(x - 1.6 * k, y + 7 * k, x + 1.6 * k, y + 11 * k, .8 * k), GOLD, FINE, 0, 0)
    at_waist(st, "satchel", bag, 24.9)


@detail
def sheriff_star(st, w):
    """A brass star with a ball on each point."""
    k = st.k

    def draw(p, x, y, c):
        r = 8.2 * k
        for i in range(5):
            a = math.tau * i / 5
            p.shape(oval(x + math.sin(a) * r * c, y - math.cos(a) * r, 1.7 * k * c, 1.7 * k), GOLD, FINE, 0, 0)
        points = [(x + math.sin(i * math.pi / 5) * r * c * (1 if i % 2 == 0 else .50), y - math.cos(i * math.pi / 5) * r * (1 if i % 2 == 0 else .50)) for i in range(10)]
        p.shape(poly(points), GOLD, IN * .8, (-1.4, 0), LIT)
        p.line(oval(x, y, 1.9 * k * c, 1.9 * k), FINE)
    _on_breast(st, w, "sheriff_star", -40, draw, 11.0)


@detail
def dog_tags(st, w):
    """Two steel tags on a chain of beads."""
    fig, k = st.fig, st.k
    if not st.front:
        return

    def draw(p):
        x, y = st.at(0, fig.y_chest + 3 * k, 2.6 * k)
        for a in (-30, 30):
            if st.sees(a):
                q = st.at(a, fig.y_nb + 1 * k, 1.4 * k)
                p.line(f"M {q[0]},{q[1]} L {x},{y}", IN * 1.3)
                p.line(f"M {q[0]},{q[1]} L {x},{y}", FINE * .8, STEEL)
        c = max(.62, st.view.c)
        for dx, dy, tone in ((1.6, 1.4, mix(STEEL, INK, .22)), (-1.2, 0, STEEL)):
            p.shape(box(x + (dx - 2.5) * k * c, y + dy * k, x + (dx + 2.5) * k * c, y + (dy + 7.6) * k, 2.2 * k * c), tone, IN * .8, 0, 0)
        p.line(f"M {x - 2.4 * k * c},{y + 3 * k} h {2.6 * k * c} m {-2.6 * k * c},{2 * k} h {2.2 * k * c}", FINE * .8, mix(STEEL, INK, .55))
    on(st, "torso", "dog_tags", draw, .28)


@detail
def webbing(st, w):
    """A soldier's harness: two straps, a belt and pouches on it."""
    fig, k = st.fig, st.k
    web, e = (134, 126, 92), 3.2 * k
    sides = ((40, 34, 40), (-40, -34, -40)) if st.front else ((140, 158, 146), (220, 202, 214))

    def straps(p):
        for spots in sides:
            line = path([st.at(a, y, e) for a, y in zip(spots, (fig.y_sh + 1 * k, fig.y_chest, fig.y_belt))])
            p.line(line, 3.4 * k + RIM)
            p.line(line, 3.4 * k, web)
            if st.front and st.sees(spots[1]):
                x, y = st.at(spots[1], fig.y_chest + 4 * k, e)
                p.shape(box(x - 2.6 * k, y - 1.3 * k, x + 2.6 * k, y + 1.3 * k, .5 * k), GOLD, FINE, 0, 0)
    on(st, "torso", "webbing", straps, .24)

    def belt(p):
        y = fig.y_belt - 1 * k
        line = path(ring_line(st, y, 4.4 * k, 1.6 * k if st.front else .6 * k))
        p.line(line, 4.4 * k + RIM)
        p.line(line, 4.4 * k, web)
        for a in (-62, -34, 34, 62, 122, 180, 238):
            if st.sees(a):
                x, wide = st.at(a, y, 5.4 * k)[0], 4.2 * k * max(.62, st.view.facing(a))
                p.shape(box(x - wide, y - 2 * k, x + wide, y + 8.4 * k, 1.4 * k), mix(web, INK, .10), OUT * .8, (-1.6, 0), LIT)
                p.line(f"M {x - wide},{y + 2 * k} h {2 * wide}", FINE)
        if st.sees(0):
            x = st.at(0, y, 5 * k)[0]
            c = max(.62, st.view.c)
            p.shape(box(x - 3 * k * c, y - 2.6 * k, x + 3 * k * c, y + 3.4 * k, .7 * k), GOLD, IN * .9, 0, 0)
    on(st, "torso", "webbing_belt", belt, .25)


@detail
def keys(st, w):
    """A ring of keys on the belt."""
    k, y = st.k, st.fig.y_belt + 3 * st.k
    if not st.sees(8):
        return
    x = st.at(8, y, 5 * k)[0]

    def draw(p):
        for dx, lean, tone in ((-1.6, -2.6, STEEL), (1.8, 3.0, GOLD)):
            a, b = (x + dx * k, y + 5 * k), (x + (dx + lean) * k, y + 17 * k)
            for width, colour in ((2.6 * k + RIM, INK), (2.6 * k - .6, tone)):
                p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]} l {2.8 * k},{-.4 * k}", width, colour)
            p.shape(oval(a[0], a[1], 3.0 * k), tone, IN * .8, 0, 0)
        p.line(oval(x, y + 1 * k, 3.6 * k), IN * 1.9)
        p.line(oval(x, y + 1 * k, 3.6 * k), IN * .8, GOLD)
    at_waist(st, "keys", draw, 25.0)


@detail
def rope(st, w):
    """A coil of rope that hangs from the belt."""
    k, y = st.k, st.fig.y_belt + 3 * st.k
    if not st.sees(-52):
        return
    x = st.at(-52, y, 4 * k)[0]
    hemp = (222, 184, 120)

    def draw(p):
        for i, (dx, tone) in enumerate(((3.2, mix(hemp, INK, .34)), (0, hemp), (-2.6, mix(hemp, (255, 250, 234), .25)))):
            ring = oval(x + dx * k, y + 11 * k, 6.4 * k, 10.5 * k)
            p.line(ring, 3.0 * k + RIM)
            p.line(ring, 3.0 * k - .4, tone)
        p.shape(box(x - 5 * k, y - 1.5 * k, x + 5 * k, y + 3 * k, 1.6 * k), mix(hemp, INK, .2), IN * .9, 0, 0)
    at_waist(st, "rope", draw, 25.0)


@detail
def towel(st, w):
    """A cloth over the right shoulder."""
    fig, k = st.fig, st.k
    front = st.front
    a = -40 if front else 220
    x0, y0 = st.at(a, fig.y_sh - .5 * k, 3 * k)
    x1, y1 = st.at(a + (4 if front else -4), fig.y_under + 3 * k, 4 * k)
    r = 6.4 * k * lerp(1.0, .82, st.turn)

    def draw(p):
        def stripes():
            for t in (.70, .80):
                y = lerp(y0, y1, t)
                p.line(f"M {x1 - r * 1.3},{y} H {x1 + r * 1.3}", 1.7 * k, w.accent)
            p.line(f"M {lerp(x0, x1, .3)},{y0 + 3 * k} L {x1},{y1 - 8 * k}", FINE, mix(LINEN, INK, .3))
        p.shape(path([(x0 - r * .8, y0 - 1.5 * k), (x0, y0 - 3.5 * k), (x0 + r * .8, y0 - 1.2 * k), (x1 + r, y1 - 1 * k), (x1, y1 + .8 * k), (x1 - r, y1)]) + " Z", LINEN, OUT * .85, (-2.4, 0), LIT, stripes)
    on(st, "near_shoulder" if any(q.name == "near_shoulder" for q in st.parts) else "torso", "towel", draw, .10)


@detail
def bib_tools(st, w):
    """A pocket on the bib with a pencil, a rule and a price tag."""
    fig, k = st.fig, st.k
    if not (st.front and st.sees(0)):
        return
    x, y = st.at(4, fig.y_chest + 6 * k, 3 * k)
    # Larger than life, so that it reads.
    c, k = max(.62, st.view.c), k * 1.35

    def draw(p):
        p.shape(poly([(x - 4.4 * k * c, y + 4 * k), (x - 5.4 * k * c, y - 6 * k), (x - 3.8 * k * c, y - 9 * k), (x - 2.0 * k * c, y - 6.4 * k), (x - 1.4 * k * c, y + 4 * k)]), (240, 180, 60), IN * .8, 0, 0)
        p.shape(box(x + .6 * k * c, y - 8 * k, x + 4.6 * k * c, y + 4 * k), STEEL, IN * .8, 0, 0)
        for i in range(3):
            p.line(f"M {x + .8 * k * c},{y - (6 - 2 * i) * k} h {1.9 * k * c}", FINE)
        p.shape(box(x - 7.5 * k * c, y, x + 7.5 * k * c, y + 9 * k, 1.4 * k), mix(w.outer, (255, 250, 234), .16), IN, 0, LIT)
    on(st, "torso", "bib_tools", draw, .22)

    k = st.k

    def tag(p):
        yy = fig.y_belt + 12 * k
        xx = st.at(30, yy, 5 * k)[0]
        p.shape(poly([(xx - 3.4 * k, yy - 1 * k), (xx, yy - 4 * k), (xx + 3.4 * k, yy - 1 * k), (xx + 3.4 * k, yy + 7 * k), (xx - 3.4 * k, yy + 7 * k)]), LINEN, IN * .85, 0, 0)
        p.line(f"M {xx - 1.6 * k},{yy + 2 * k} h {3.2 * k} M {xx - 1.6 * k},{yy + 4.4 * k} h {2.2 * k}", FINE, (170, 50, 60))
    at_waist(st, "price_tag", tag, 25.0)


@detail
def quiver(st, w):
    """Arrows on the back, over the right shoulder, on a strap."""
    fig, k = st.fig, st.k
    back = st.back
    x0, y0 = st.at(196, fig.y_waist, 5 * k)
    x1, y1 = st.at(206 if back or st.turn < .9 else 180, fig.y_sh - 7 * k, 7 * k)
    if st.front and st.turn < .1:
        x0, x1 = -4 * k, -17 * k
    r = 5.0 * k

    def draw(p):
        for i, tone in enumerate(((214, 70, 62), LINEN, (214, 70, 62))):
            off = (i - 1) * 3.0 * k
            a, b = across((x0, y0), (x1, y1), 1.0, off), across((x0, y0), (x1, y1), 1.40 + .05 * (i == 1), off * 1.25)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", IN * 1.5)
            m = lambda t, s: across(a, b, t, s * 2.5 * k)
            p.shape(poly([m(.30, 0), m(.42, 1), m(.98, 1), m(.86, 0), m(.98, -1), m(.42, -1)]), tone, IN * .85, 0, 0)
        d = limb(st, (x0, y0), (x1, y1), (r * .86, r, r * 1.12), round_end=False)
        p.shape(d, LEATHER, OUT, shade_of(r * 2), LIT)
        a, b = across((x0, y0), (x1, y1), .84, r * 1.1), across((x0, y0), (x1, y1), .84, -r * 1.1)
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", IN * 1.2, GOLD)
    st.part("quiver", "torso", 44.0 if back else 3.0, draw)

    def strap(p):
        spots = ((-46, fig.y_sh + 1 * k), (-16, fig.y_chest), (24, fig.y_under), (62, fig.y_belt)) if st.front else ((226, fig.y_sh + 1 * k), (196, fig.y_chest), (160, fig.y_under), (118, fig.y_belt))
        line = path([st.at(a, y, 3 * k) for a, y in spots])
        p.line(line, 2.7 * k + RIM)
        p.line(line, 2.7 * k, LEATHER)
    on(st, "torso", "quiver_strap", strap, .24)


@detail
def bracers(st, w):
    """Leather on the forearms, laced."""
    k, (rs, re, rw) = st.k, st.fig.arm_r
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W, tone=far(st, depth, LEATHER)):
            def laces():
                for t in (.48, .62, .76):
                    a, b = across(E, W, t, 2.2 * k), across(E, W, t + .10, -2.2 * k)
                    p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", FINE * 1.1, LINEN)
            cuff(p, st, E, W, re + 2.2 * k, rw + 2.6 * k, .36, .94, tone, marks=laces)
        on(st, f"{depth}_arm_l", f"{depth}_bracer", draw, .03)


# Signs of office.

@detail
def badge(st, w):
    """A brass shield on the breast."""
    k = st.k
    if not (st.front and st.sees(-44)):
        return
    x, y = st.at(-40, st.fig.y_chest - 2 * k, 4 * k)
    r = 4.4 * k * max(.66, st.view.facing(-40))

    def draw(p):
        p.shape(path([(x - r, y - 4.6 * k), (x, y - 6 * k), (x + r, y - 4.6 * k), (x + r * .9, y + 1.4 * k), (x, y + 5.4 * k), (x - r * .9, y + 1.4 * k)], True), GOLD, IN, (-1.4, 0), 0)
        p.fill(star(x, y - .8 * k, 2.8 * k), mix(GOLD, INK, .5))
    on(st, "torso", "badge", draw, .26)


@detail
def cog(st, w):
    """A brass cog pinned on the breast. It turns nothing."""
    k = st.k
    if not (st.front and st.sees(-44)):
        return
    # Lower on who has a scarf, that would hide it.
    x, y = st.at(-39, st.fig.y_chest + (11 if "scarf" in st.spec.outfit.accessories else -1) * k, 4 * k)
    wide = max(.66, st.view.facing(-40))

    def draw(p):
        teeth = [(x + r * wide * math.cos(a), y + r * math.sin(a))
                 for i in range(8) for r, a in ((5.2 * k, (i - .28) * math.pi / 4), (7.8 * k, (i - .17) * math.pi / 4),
                                                (7.8 * k, (i + .17) * math.pi / 4), (5.2 * k, (i + .28) * math.pi / 4))]
        p.shape(poly(teeth), GOLD, IN * .8, 0, 0)
        p.shape(oval(x, y, 2.1 * k * wide, 2.1 * k), mix(GOLD, INK, .62), FINE, 0, 0)
    on(st, "torso", "cog", draw, .26)


@detail
def epaulettes(st, w):
    """Gold on the shoulders of a uniform, with a fringe."""
    k, (rs, _, _) = st.k, st.fig.arm_r
    for depth, side, _ in SIDES:
        S, E = ends(st, side, "shoulder", "elbow")

        def draw(p, S=S, E=E, side=side, tone=far(st, depth, GOLD)):
            r = rs * 1.30 + 1.4 * k
            for i in range(6):
                a, b = across(S, E, .12, r * (i / 2.5 - 1) * .94), across(S, E, .34, r * (i / 2.5 - 1) * 1.02)
                p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 1.5 * k + RIM)
                p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 1.5 * k, tone)
            p.shape(shoulder_pad(st, side, S, E, (r * .80, r), -.12, .16), tone, OUT * .85, shade_of(r * 2), LIT)
        on(st, on_shoulder(st, depth), f"{depth}_epaulette", draw, .10)


@detail
def cap_lamp(st, w):
    """A miner's lamp on the front of the hat."""
    h = st.head
    hh = h.hh
    if not st.front:
        return
    x, y = h.on(0, .10, .13)
    c = lerp(1.0, .62, st.turn)

    def draw(p):
        p.shape(oval(x, y, hh * .115 * c, hh * .115), DARK, OUT * .85, 0, 0)
        p.shape(oval(x, y, hh * .078 * c, hh * .078), (255, 244, 176), FINE, 0, 0)
        p.fill(oval(x - hh * .02 * c, y - hh * .025, hh * .026 * c, hh * .026), (255, 255, 255))
    st.part("cap_lamp", "head", 57.8, draw)


@detail
def rock_hammer(st, w):
    """A geologist's hammer in a loop of the belt."""
    k, y = st.k, st.fig.y_belt + 8.5 * st.k
    a = 24 if st.front else 156
    if not st.sees(a):
        return
    x = st.at(a, y, 5 * k)[0]

    def draw(p):
        p.line(f"M {x},{y} l {1.6 * k},{19 * k}", 3.0 * k + RIM)
        p.line(f"M {x},{y} l {1.6 * k},{19 * k}", 3.0 * k - .4, (178, 116, 62))
        p.shape(path([(x - 7.6 * k, y - .6 * k), (x - 2.6 * k, y - 4.4 * k), (x + 4.6 * k, y - 4.2 * k), (x + 5.6 * k, y - 3.6 * k), (x + 5.6 * k, y + .2 * k), (x + 4.6 * k, y + .8 * k), (x - 2.2 * k, y + .4 * k)]) + " Z", STEEL, IN, (-1.0, 0), 0)
    at_waist(st, "rock_hammer", draw, 25.0)


@detail
def lunch_tin(st, w):
    """A round-topped tin that hangs from the belt."""
    k, y = st.k, st.fig.y_belt + 6 * st.k
    a = 16 if st.front else 164
    if not st.sees(a):
        return
    x, wide, tin = st.at(a, y, 6 * k)[0], 7.4 * k * max(.7, st.view.facing(a)), (196, 74, 62)

    def draw(p):
        p.line(f"M {x - wide * .5},{y} Q {x},{y - 7 * k} {x + wide * .5},{y}", IN)
        p.shape(f"M {x - wide},{y + 12 * k} V {y + 3 * k} Q {x - wide},{y - .6 * k} {x},{y - .6 * k} Q {x + wide},{y - .6 * k} {x + wide},{y + 3 * k} V {y + 12 * k} Z", tin, OUT * .85, (-2, 0), LIT)
        p.line(f"M {x - wide},{y + 4.4 * k} H {x + wide}", IN * .9)
        p.shape(box(x - 1.4 * k, y + 3 * k, x + 1.4 * k, y + 6.4 * k, .6 * k), STEEL, FINE, 0, 0)
    at_waist(st, "lunch_tin", draw, 25.0)


@detail
def ore_pocket(st, w):
    """Crystals and a lump of ore in the pocket of an apron."""
    fig, k = st.fig, st.k
    if not st.front or not st.sees(0):
        return
    y = lerp(fig.y_belt, fig.y_hip + (fig.sole_y - fig.y_hip) * .42, .32)
    x, h = st.at(0, y, 4)[0], 8.5 * k * max(.6, st.view.c)

    def draw(p):
        for dx, wide, tall, tone in ((-.50, .28, 7.4, (150, 104, 214)), (.02, .30, 5.0, (232, 172, 72)), (.52, .26, 6.6, (84, 190, 190))):
            u = x + dx * h
            p.shape(poly([(u - wide * h, y + 3 * k), (u - wide * h, y - tall * .45 * k), (u - .04 * h, y - tall * k), (u + wide * h, y - tall * .5 * k), (u + wide * h, y + 3 * k)]), tone, IN * .85, (-1.0, 0), LIT)
        p.shape(box(x - h, y + 1.4 * k, x + h, y + 10 * k, 2), mix(w.outer, (255, 250, 234), .16), IN, 0, 0)
    on(st, "apron_skirt", "ore_pocket", draw, .03)


@detail
def claim_tags(st, w):
    """Three luggage tags on a string across a bib."""
    fig, k = st.fig, st.k
    if not (st.front and st.sees(0)):
        return
    y = fig.y_chest + 5.5 * k
    spots = [(st.at(a, y + d * k, 3 * k)[0], y + d * k, tone) for a, d, tone in ((-25, 0, (240, 206, 112)), (0, 1.8, (226, 118, 96)), (25, 0, (140, 186, 206)))]
    c = max(.6, st.view.c)

    def draw(p):
        p.line(path([(st.at(-38, y, 3 * k)[0], y - 2 * k), *[(x, v) for x, v, _ in spots], (st.at(38, y, 3 * k)[0], y - 2 * k)]), FINE * 1.2)
        for x, v, tone in spots:
            p.shape(poly([(x - 1.4 * k * c, v), (x + 1.4 * k * c, v), (x + 3.3 * k * c, v + 2.6 * k), (x + 3.3 * k * c, v + 10 * k), (x - 3.3 * k * c, v + 10 * k), (x - 3.3 * k * c, v + 2.6 * k)]), tone, IN * .85, 0, 0)
            p.line(f"M {x - 1.7 * k * c},{v + 5.4 * k} h {3.4 * k * c} M {x - 1.7 * k * c},{v + 7.6 * k} h {2.2 * k * c}", FINE * .9, mix(tone, INK, .6))
    on(st, "torso", "claim_tags", draw, .24)


def ga_mark(p, x, y, r, c, tone) -> None:
    """The mark of the Gate Administration (``gate_administration_mark``). ``c``
    is how much of its width shows. A very small one is only its delta."""
    for piece in mark_points((x, y + r * .20), r, PLAIN if r < 4.0 else Mark(stroke=.30, bar=.17, ground=.20), c):
        p.fill(poly(piece), tone)


def _delta(p, x, y, r, c, tone, mark):
    """A dark badge with the mark of the Gate Administration in ``tone``."""
    p.shape(oval(x, y, r * 1.12 * c, r * 1.12), mark, IN * .85, 0, 0)
    ga_mark(p, x, y, r * .92, c, tone)


@detail
def delta_badge(st, w):
    """The gold triangle of the Gate Administration on the breast."""
    k = st.k
    _on_breast(st, w, "delta_badge", -31, lambda p, x, y, c: _delta(p, x, y + 1 * k, 5.6 * k, c, GOLD, mix(w.outer, INK, .35)), 2)


@detail
def office_seal(st, w):
    """A rosette with the gold triangle, for a person who can stamp a paper."""
    k, blue = st.k, (58, 84, 164)

    def draw(p, x, y, c):
        for s in (-1, 1):
            p.shape(poly([(x, y + 2 * k), (x + s * 5.0 * k * c, y + 12 * k), (x + s * 2.4 * k * c, y + 10.8 * k), (x + s * .6 * k * c, y + 13 * k)]), blue, IN * .8, 0, 0)
        p.shape(path([(x + (5.9 if i % 2 else 4.7) * k * c * math.cos(math.tau * i / 16), y + (5.9 if i % 2 else 4.7) * k * math.sin(math.tau * i / 16)) for i in range(16)], True), blue, IN * .85, 0, 0)
        _delta(p, x, y - .2 * k, 3.6 * k, c, GOLD, blue)
    _on_breast(st, w, "office_seal", -31, draw, 1)


@detail
def piping(st, w):
    """Gold cord on the cuffs and on the edge of a short jacket."""
    cuff_trim(st, w)
    fig, k = st.fig, st.k
    y = fig.y_belt - 1.2 * k
    a, b = st.span(y, 2.6 * k)
    line = f"M {a + 1.5},{y} Q {(a + b) / 2},{y + 1.8 * k} {b - 1.5},{y}"
    on(st, "torso", "piping", lambda p: (p.line(line, IN * 1.9), p.line(line, IN * .9, GOLD)), .19)


@detail
def echo_rings(st, w):
    """Rings that go out from a dot, each paler than the last."""
    k = st.k

    def draw(p, x, y, c):
        for r, t in ((9.2, .62), (6.4, .34), (3.6, .0)):
            p.line(oval(x, y, r * k * c, r * k), 1.7 * k, mix((214, 186, 255), w.outer, t))
        p.fill(oval(x, y, 1.5 * k * c, 1.5 * k), (255, 255, 255))
    _on_breast(st, w, "echo_rings", -46, draw, 7, flat=True)


@detail
def neuron_knit(st, w):
    """A nerve cell that is knitted in a cardigan, with its branches."""
    k, wool = st.k, (255, 240, 226)

    def draw(p, x, y, c):
        for turn, long in ((-150, 8.6), (-95, 9.4), (-35, 8.4), (25, 9.0), (80, 12.5), (150, 8.8)):
            ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            q = (x + ca * long * k * c, y + sa * long * k)
            p.line(f"M {x},{y} L {q[0]},{q[1]}", 2.1 * k, wool)
            for more in (-34, 34):
                cb, sb = math.cos(math.radians(turn + more)), math.sin(math.radians(turn + more))
                p.line(f"M {q[0]},{q[1]} l {cb * 3.2 * k * c},{sb * 3.2 * k}", 1.7 * k, wool)
        p.shape(oval(x, y, 3.8 * k * c, 3.8 * k), wool, IN * .8, 0, 0)
        p.fill(oval(x, y, 1.6 * k * c, 1.6 * k), (214, 74, 120))
    _on_breast(st, w, "neuron_knit", -44, draw, 15, flat=True)


@detail
def needles(st, w):
    """Two knitting needles through a bun."""
    h, hh = st.head, st.head.hh
    if not any(q.name == "hair_bun" for q in st.parts):
        return
    flat = st.turn < .1

    def draw(p):
        for s, tone in ((-1, (232, 120, 150)), (1, (120, 190, 200))):
            a, b = (h.at(h.turned(s * .34, -.42), -.26), h.at(h.turned(-s * .22, -.42), .10)) if flat else (h.at(h.turned(0, -.74 + .14 * s), -.24 - .03 * s), h.at(h.turned(0, -.36 - .14 * s), .10))
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", hh * .042 + RIM)
            p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", hh * .042 - .3, tone)
            p.shape(oval(a[0], a[1], hh * .042, hh * .042), tone, FINE, 0, 0)
    st.part("needles", "head", 48.8 if st.front else 60.4, draw)


def _minus(p, x, y, r, c, tone, mark):
    """The sign of a negative charge. His wife has the plus."""
    p.shape(oval(x, y, r * c, r), tone, IN * .7, 0, 0)
    p.line(f"M {x - r * .52 * c},{y} H {x + r * .52 * c}", r * .42, mark)


@detail
def plain_waistcoat(st, w):
    """In the front of an open coat: a grey waistcoat with its buttons and a
    watch chain."""
    _waistcoat(st, w)


@detail
def waistcoat(st, w):
    """The waistcoat, and a minus sign on his pin and his tie."""
    _waistcoat(st, w, signs=True)


def _waistcoat(st, w, signs=False):
    fig, k = st.fig, st.k
    if not (st.front and st.sees(0)):
        return
    cloth = mix(w.outer, (150, 148, 158), .62)

    def draw(p):
        low = fig.y_belt + 7 * k
        rows = ((fig.y_chest + 1 * k, 15), (lerp(fig.y_chest, fig.y_waist, .5), 9.5), (fig.y_waist, 9), (low, 11))
        left, right = [st.at(-a, y, 2.0 * k) for y, a in rows], [st.at(a, y, 2.0 * k) for y, a in rows]
        neck = st.at(0, fig.y_chest + 9 * k, 2.0 * k)
        p.fill(path([neck, *right, (lerp(left[-1][0], right[-1][0], .5), low + 3.4 * k), *left[::-1]]) + " Z", cloth)
        p.line(path([left[0], neck, right[0]]), IN)
        p.line(path([left[-1], (lerp(left[-1][0], right[-1][0], .5), low + 3.4 * k), right[-1]]), IN)
        for t in (.16, .42, .68, .92):
            y = lerp(neck[1], low, t)
            x = st.at(0, y, 2.0 * k)[0]
            p.fill(oval(x, y, 1.1 * k, 1.1 * k), INK)
        a, b = st.at(1, fig.y_waist - 3 * k, 2 * k), st.at(-8.5, fig.y_waist + 1 * k, 2 * k)
        for width, tone in ((IN * 1.5, INK), (IN * .6, GOLD)):
            p.line(f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2},{a[1] + 7 * k} {b[0]},{b[1]}", width, tone)
        # A pin on the lapel.
        if signs and st.sees(34):
            x, y = st.at(21, fig.y_chest + 3 * k, 3.4 * k)
            _minus(p, x, y, 3.0 * k, max(.6, st.view.c), GOLD, INK)
    on(st, "torso", "waistcoat", draw, .23)
    if not signs:
        return
    # On the knot of the bow tie.
    x, y = st.at(0, fig.y_nb + 5.2 * k, 2)
    st.part("tie_clasp", "torso", 35.3, lambda p: _minus(p, x, y, 2.9 * k, max(.62, st.view.c), (92, 142, 190), LINEN))


@detail
def brass_buttons(st, w):
    """Two rows on the front of a jacket, and stripes at the cuffs."""
    fig, k = st.fig, st.k

    def draw(p):
        for a in (-36, 30):
            for y in (fig.y_chest + 7 * k, fig.y_under + 4 * k, fig.y_waist + 3 * k):
                if st.sees(a):
                    x, _ = st.at(a, y, 3.4 * k)
                    p.shape(oval(x, y, 1.9 * k * max(.6, st.view.facing(a)), 1.9 * k), GOLD, IN * .8, 0, 0)
    if st.front:
        on(st, "torso", "brass_buttons", draw, .22)
    cuff_trim(st, w)


@detail
def cuff_trim(st, w):
    """Two gold bands at the end of each sleeve."""
    k, (_, re, rw) = st.k, st.fig.arm_r
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")

        def draw(p, E=E, W=W, tone=far(st, depth, GOLD)):
            r = rw + 4.0 * k if w.coat.full else rw + 2.6 * k
            # On a thin arm a narrow band is all ink.
            wide = max(.07, 3.6 * k / max(1e-6, math.dist(E, W)))
            cuff(p, st, E, W, r, r, .83 - wide, .83, tone, IN * .9)
        on(st, f"{depth}_arm_l", f"{depth}_cuff_trim", draw, .04)


@detail
def pins(st, w):
    """Three badges on the breast, and an armband."""
    fig, k = st.fig, st.k
    if st.front:
        def draw(p):
            for a, y, r, tone in ((-46, fig.y_chest - 3 * k, 3.4, (214, 62, 70)), (-34, fig.y_chest + 3.6 * k, 2.6, GOLD), (-52, fig.y_chest + 5 * k, 2.3, LINEN)):
                if st.sees(a):
                    x, _ = st.at(a, y, 4 * k)
                    p.shape(oval(x, y, r * k * max(.7, st.view.facing(a)), r * k), tone, IN * .9, 0, 0)
                    if r > 3:
                        p.fill(star(x, y, r * .72 * k), LINEN)
        on(st, "torso", "pins", draw, .26)
    S, E = ends(st, "right", "shoulder", "elbow")
    rs = st.fig.arm_r[0]

    def band(p):
        cuff(p, st, S, E, rs + 2.4 * k, rs + 2.2 * k, .38, .64, GOLD, OUT * .8)
        x, y = across(S, E, .51, 0)
        p.fill(star(x, y, 3.4 * k), INK)
    on(st, "near_arm_u", "armband", band, .09)


@detail
def lanyard(st, w):
    """A card on a ribbon round the neck."""
    fig, k = st.fig, st.k
    if not st.front:
        return

    def draw(p):
        x, y = st.at(0, fig.y_under - 1 * k, 4 * k)
        for a in (-34, 34):
            if st.sees(a):
                q = st.at(a, fig.y_nb + 1 * k, 1.6 * k)
                p.line(f"M {q[0]},{q[1]} L {x},{y}", IN * 1.9)
                p.line(f"M {q[0]},{q[1]} L {x},{y}", IN * .9, w.accent)
        c = max(.62, st.view.c)
        p.shape(box(x - 4.6 * k * c, y, x + 4.6 * k * c, y + 11 * k, 1 * k), LINEN, IN, 0, 0)
        p.fill(box(x - 3 * k * c, y + 2 * k, x + 3 * k * c, y + 6 * k), mix(w.accent, (255, 250, 234), .3))
        p.line(f"M {x - 2.8 * k * c},{y + 8.4 * k} h {5.6 * k * c}", FINE)
    on(st, "torso", "lanyard", draw, .28)


# Cloth.

@detail
def stars(st, w):
    """Stars and moons sewn on a robe."""
    fig, k = st.fig, st.k
    ink = FINE * .8

    def moon(p, x, y, r):
        p.shape(f"M {x + r * .4},{y - r * .917} A {r},{r} 0 1 0 {x + r * .4},{y + r * .917} A {r * 1.05},{r * 1.05} 0 0 1 {x + r * .4},{y - r * .917} Z", GOLD, ink, 0, 0)

    def body(p):
        for a, y, r, kind in ((-46, fig.y_chest + 1 * k, 3.8, 0), (-64, fig.y_waist - 1 * k, 3.0, 1), (44, fig.y_under, 3.4, 0), (150, fig.y_chest + 2 * k, 4.4, 1), (204, fig.y_waist, 3.8, 0), (246, fig.y_chest + 2 * k, 3.4, 0)):
            if st.sees(a):
                x, _ = st.at(a, y, 3 * k)
                moon(p, x, y, r * k) if kind else p.shape(star(x, y, r * 1.15 * k), GOLD, ink, 0, 0)
    on(st, "torso", "stars", body, .20)
    end = fig.y_hip + (fig.sole_y - fig.y_hip) * {"ankle": .90, "calf": .66, "knee": .42}.get(w.o.outer_length, .42)

    def skirt(p):
        spots = ((-62, .30, 4.4, 0), (-84, .62, 3.8, 1), (-40, .80, 3.4, 0), (50, .46, 3.8, 0), (62, .84, 4.2, 1), (-108, .26, 3.4, 0)) if st.front else ((150, .34, 4.4, 0), (196, .58, 4.4, 1), (228, .30, 3.6, 0), (166, .84, 3.8, 0), (236, .82, 3.8, 1))
        for a, t, r, kind in spots:
            if st.sees(a):
                y = lerp(fig.y_belt + 4 * k, end, t)
                x = st.at(a, min(y, fig.y_hipw), (3 + 9 * t) * k)[0]
                moon(p, x, y, r * k) if kind else p.shape(star(x, y, r * 1.15 * k), GOLD, ink, 0, 0)
    on(st, "coat_front" if st.front else "coat_lining", "skirt_stars", skirt, .05)


@detail
def patches(st, w):
    """Mended: a patch on the near sleeve and one on the hem, with stitches."""
    fig, k = st.fig, st.k
    tone = mix(w.outer, (214, 150, 84), .62)

    def patch(p, x, y, r):
        p.shape(poly([(x - r, y - r * .8), (x + r * .9, y - r), (x + r, y + r * .8), (x - r * .9, y + r)]), tone, IN * .85, 0, 0)
        for dx, dy, hx, hy in ((-.4, -1.05, 0, .42), (.4, -1.12, 0, .42), (-.4, .72, 0, .42), (.4, .62, 0, .42), (-1.15, 0, .42, 0), (.78, -.1, .42, 0)):
            p.line(f"M {x + dx * r},{y + dy * r} l {hx * r},{hy * r}", FINE * 1.1, LINEN)
    S, E, W = ends(st, "right", "shoulder", "elbow", "wrist")
    if w.lower > .5:
        st.part("elbow_patch", "near_arm_l", 1.0, lambda p: patch(p, *across(E, W, .16, 0), 3.8 * k), layer="joint")
    else:
        # A rolled sleeve ends at the elbow, so the patch is on its upper half.
        on(st, "near_arm_u", "elbow_patch", lambda p: patch(p, *across(S, E, .60, 0), 3.6 * k), .01)
    if w.over and w.o.outer_length not in ("hip", "waist"):
        y = lerp(fig.y_hipw, fig.y_hip + (fig.sole_y - fig.y_hip) * .42, .62)
        a = -60 if st.front else 214
        on(st, "coat_front" if st.front else "coat_lining", "hem_patch", lambda p: patch(p, st.at(a, fig.y_hipw, 9 * k)[0], y, 5.0 * k), .05)


@detail
def fleece(st, w):
    """A collar of wool."""
    fig, k = st.fig, st.k

    def draw(p):
        spots = []
        for a in range(-180, 180, 26):
            if st.view.facing(a) > -.25:
                x, y = st.at(a, fig.y_nb + (4.6 if st.view.facing(a) > .3 else 2.2) * k, 3.0 * k)
                spots.append((x, y, 4.4 * k))
        p.puffs(spots, LINEN, OUT * .5, 0, shine=.5)
    st.part("fleece", "torso", 34.8, draw)


@detail
def embroidery(st, w):
    """A row of stitched diamonds along the edge of a vest, and on its breast."""
    fig, k = st.fig, st.k
    y0 = fig.y_belt + 1.2 * k

    def draw(p):
        a, b = st.span(y0, 1.8 * k)
        p.line(f"M {a + 1.5},{y0 - 3.4 * k} H {b - 1.5}", IN * .8, w.accent)
        for i, a in enumerate(range(-176, 184, 22)):
            if st.sees(a):
                x, y = st.at(a, y0, 2.6 * k)
                r, c = 2.5 * k, max(.45, st.view.facing(a))
                p.shape(poly([(x - r * c, y), (x, y - r), (x + r * c, y), (x, y + r)]), w.accent if i % 2 else LINEN, FINE * .8, 0, 0)
        for a in (-44, 44):
            if st.front and st.sees(a):
                x, y = st.at(a, fig.y_chest + 2 * k, 2.8 * k)
                for j in range(5):
                    t = j * math.tau / 5
                    p.shape(oval(x + math.cos(t) * 2.3 * k, y + math.sin(t) * 2.3 * k, 1.6 * k), LINEN, FINE * .7, 0, 0)
                p.shape(oval(x, y, 1.5 * k), w.accent, FINE * .7, 0, 0)
    on(st, "torso", "embroidery", draw, .20)


@detail
def neckerchief(st, w):
    """A square of cloth, tied at the front."""
    fig, k = st.fig, st.k
    y = fig.y_nb

    def draw(p):
        a, b = st.span(y, 2.4 * k)
        if st.front:
            x, yy = st.at(0, y + 6 * k, 3 * k)
            for s in (-1, 1):
                p.shape(path([(x, yy - 1 * k), (x + s * 4 * k, yy + 3 * k), (x + s * 5 * k, yy + 10 * k), (x + s * 1 * k, yy + 5 * k)], True), w.accent, IN, 0, 0)
        p.shape(path([(a, y - 2.6 * k), ((a + b) / 2, y - .6 * k), (b, y - 2.6 * k), (b + 1 * k, y + 2 * k), ((a + b) / 2, y + 7 * k), (a - 1 * k, y + 2 * k)], True), w.accent, OUT * .85, (-2.4, 0), LIT)
        if st.front:
            p.shape(oval(x, yy, 2.4 * k, 2.1 * k), w.accent, IN, 0, 0)
    st.part("neckerchief", "torso", 35.6, draw)


@detail
def hachimaki(st, w):
    """A band of cloth round the brow, knotted at the back of the head."""
    from . import hair
    h = st.head
    hh, q = h.hh, hair.on_band(h, ((h.edge(.300)[0] - .075, .300), (h.edge(.235)[1] + .040, .235)))
    sag = hh * (.05 if st.front else .02)

    def tails(p):
        x, y = q(-1, 0) if st.front else q(-.1, 0)
        for dx, dy in ((-.26, .16), (-.20, .32)):
            p.shape(path([(x, y - hh * .03), (x + dx * hh * .6, y + dy * hh * .35), (x + dx * hh, y + dy * hh), (x + dx * hh * .6, y + dy * hh * 1.05), (x, y + hh * .05)], True), LINEN, IN, 0, 0)

    def band(p):
        line = hair.bow(q(-1, 0), q(1, 0), sag)
        p.line(line, hh * .105 + RIM)
        p.line(line, hh * .105, LINEN)
        if st.front:
            u = lerp(0, .98, h.t)
            x, y = q(u, 0)
            p.fill(oval(x, y + sag * (1 - u * u) * .5, hh * .040 * lerp(1, .62, st.turn), hh * .040), w.accent)
        else:
            x, y = q(-.1, 0)
            p.shape(oval(x, y, hh * .055, hh * .065), LINEN, IN, 0, 0)
    if st.turn > .1 or not st.front:
        st.part("hachimaki_tails", "head", 41.0 if st.front else 58.6, tails)
    st.part("hachimaki", "head", 58.5, band)


@detail
def sash_ends(st, w):
    """The knot of a sash, with its two ends that hang on the hip."""
    k, y = st.k, st.fig.y_belt
    a = 24 if st.front else 205
    if not st.sees(a):
        return
    x = st.at(a, y, 3 * k)[0]

    def draw(p):
        for dx, long in ((3.4, 15), (-2.6, 19)):
            p.shape(path([(x - 1.2 * k, y), (x + dx * .7 * k, y + long * .5 * k), (x + (dx - 2.2) * k, y + long * k), (x + (dx + 2.4) * k, y + (long - 1.4) * k), (x + (dx * .7 + 2.6) * k, y + long * .5 * k), (x + 1.6 * k, y)], True), w.accent, IN, (-1.2, 0), 0)
        p.shape(box(x - 3 * k, y - 2.8 * k, x + 3 * k, y + 2.8 * k, 1.6 * k), w.accent, IN, 0, 0)
    at_waist(st, "sash_ends", draw, 25.0)


@detail
def crossed_collar(st, w):
    """The neck of a wrapped robe: a band goes round the neck, and its two ends
    cross on the breast, the left over the right."""
    fig, k = st.fig, st.k
    y0, y1 = fig.y_nb - 1.2 * k, fig.y_chest + 4 * k
    under = LINEN if sum(w.top) < 600 else mix(LINEN, w.accent, .16)
    band = mix(w.sleeve, INK, .42) if sum(w.sleeve) > 260 else mix(w.sleeve, LINEN, .34)

    def draw(p):
        if not st.front:
            a, b = st.span(y0, 1.6 * k)
            line = path([(a, y0), ((a + b) / 2, y0 + 1.6 * k), (b, y0)])
            p.line(line, 4.0 * k + RIM)
            p.line(line, 4.0 * k, band)
            return
        def side(top, foot, low):
            seen = [(top + (foot - top) * t, t) for t in (0, .25, .5, .75, 1)]
            return [st.at(a, lerp(y0, low, t), (1.6 + 1.0 * t) * k) for a, t in seen if st.sees(a)]
        right, left = side(-52, 6, y1), side(52, -16, fig.y_belt - 2.4 * k)
        if len(right) > 1 and len(left) > 1:
            p.fill(path([*right, *reversed(left[:3])], True), under)
        for line in (right, left):
            if len(line) > 1:
                # Cut level at its foot, where it goes under the belt.
                edge = lambda s: [(x + s * 2.3 * k, y) for x, y in line]
                p.shape(path([*edge(-1), *reversed(edge(1))], True), band, IN, 0, 0)
    on(st, "torso", "crossed_collar", draw, .16)
    _over_the_front(st, "crossed_collar", .04)
    # It is there in place of lapels.
    st.parts[:] = [q for q in st.parts if q.name not in ("near_lapel", "far_lapel")]


@detail
def beads(st, w):
    """A string of prayer beads round the neck."""
    fig, k, wood = st.fig, st.k, (150, 82, 48)
    if not st.front:
        return

    def draw(p):
        for a in range(-80, 81, 16):
            if st.sees(a):
                x, y = st.at(a, fig.y_nb + (3 + 13 * math.cos(math.radians(a)) ** 1.5) * k, 3.2 * k)
                p.shape(oval(x, y, 1.9 * k), wood, FINE, 0, .5)
    on(st, "torso", "beads", draw, .27)


@detail
def tape_measure(st, w):
    """A tailor's tape round the neck, with its ends on the breast."""
    fig, k, yellow = st.fig, st.k, (250, 214, 96)
    if not st.front:
        return

    def draw(p):
        for a, end in ((-30, fig.y_waist), (30, fig.y_under + 3 * k)):
            if not st.sees(a):
                continue
            pts = [st.at(a * t, lerp(fig.y_nb + 1 * k, end, u), 3 * k) for t, u in ((1.5, 0), (1.15, .3), (1, .65), (1, 1))]
            p.line(path(pts), 4.2 * k + RIM)
            p.line(path(pts), 4.2 * k - .4, yellow)
            for i in range(1, 8):
                x, y = pts[1][0] + (pts[3][0] - pts[1][0]) * i / 8, lerp(pts[1][1], pts[3][1], i / 8)
                p.line(f"M {x - 1.6 * k},{y} h {(2.6 if i % 2 else 1.5) * k}", FINE)
    on(st, "torso", "tape_measure", draw, .27)


@detail
def soot(st, w):
    """Charcoal on the cheek and on the front of the clothes."""
    fig, k, black = st.fig, st.k, (46, 40, 48)
    if not st.front:
        return
    h = st.head
    for i, (a, up, r) in enumerate(((-42, .62, .055), (30, .22, .040))):
        x, y = h.on(a, up, .01)
        st.part(f"soot_{i}", "head", 53.0, lambda p, x=x, y=y, r=r: p.fill(path([(x - h.hh * r * 1.6, y), (x, y - h.hh * r), (x + h.hh * r * 1.5, y - h.hh * r * .3), (x + h.hh * r * .3, y + h.hh * r)], True), black, .55))

    def marks(p):
        for a, y in ((-34, fig.y_under), (20, fig.y_waist)):
            if st.sees(a):
                x, _ = st.at(a, y, 3 * k)
                for j in range(3):
                    p.line(f"M {x + (j * 2.2 - 3) * k},{y} l {1.6 * k},{5 * k}", 1.5 * k, black)
    on(st, "torso", "soot_marks", marks, .24)


@detail
def constellation(st, w):
    """Five stars on the left breast of a waistcoat, joined by a thread."""
    if not st.front:
        return
    fig, k = st.fig, st.k
    places = ((-40, -.05), (-24, .26), (-42, .50), (-26, .78), (-44, 1.0))

    def draw(p):
        spots = [st.at(a, lerp(fig.y_chest - 5 * k, fig.y_waist + 2 * k, t), 3.6 * k) for a, t in places if st.sees(a)]
        p.line(path(spots), FINE * 1.3, (214, 206, 236))
        for i, (x, y) in enumerate(spots):
            p.shape(star(x, y, (2.6 if i % 2 else 3.3) * k), (255, 224, 130), FINE, 0, 0)
    on(st, "torso", "constellation", draw, .24)


@detail
def factor_badges(st, w):
    """Two round badges: one has two dots and the other has three."""
    if not st.front:
        return
    fig, k = st.fig, st.k

    def draw(p):
        for a, y, n, tone in ((-46, fig.y_chest - 1 * k, 2, LINEN), (-52, fig.y_under + 1 * k, 3, (96, 196, 110))):
            if not st.sees(a):
                continue
            x, r = st.at(a, y, 3.8 * k)[0], 4.6 * k
            p.shape(oval(x, y, r * max(.75, st.view.facing(a)), r), tone, IN, 0, 0)
            for i in range(n):
                t = math.tau * i / n - math.pi / 2 * (n % 2)
                p.fill(oval(x + math.cos(t) * r * .42, y + math.sin(t) * r * .42, 1.05 * k), INK)
    on(st, "torso", "factor_badges", draw, .26)


@detail
def royal_armor(st, w):
    """A prince's plate: a pale cuirass with gold bands on the belly, and gold
    wings on the shoulders."""
    fig, k = st.fig, st.k
    pale, gold = vivid(w.outer), vivid(w.accent)
    form = Cuirass(st, fig.y_belt + 3.0 * k)

    def plate(p):
        def marks():
            for i in range(3):
                y = fig.y_under + (5.0 + 4.4 * i) * k
                up, down = form.level(y - 1.9 * k), form.level(y + 1.9 * k)
                p.shape(path(up) + " L " + path(down[::-1])[2:] + " Z", gold, IN * .9, 0, 0)
            if st.front:
                # The two halves of the chest.
                p.line(path([form.at(a, y) for a, y in ((-50, fig.y_chest + 6 * k), (-26, fig.y_under + 1 * k), (0, fig.y_chest + 6 * k), (26, fig.y_under + 1 * k), (50, fig.y_chest + 6 * k))]), IN, mix(pale, INK, .42))
        p.shape(form.path(), pale, OUT, shade_of(28 * k), LIT, marks)
    on(st, "torso", "breastplate", plate, .20)
    rs = fig.arm_r[0]
    for depth, side, _ in SIDES:
        S, E = ends(st, side, "shoulder", "elbow")

        def wing(p, S=S, E=E, side=side, tone=far(st, depth, gold)):
            r = rs * 1.50 + 1.6 * k
            cuff(p, st, S, E, r * 1.08, r * 1.16, .16, .42, far(st, depth, pale), OUT * .9)
            p.shape(shoulder_pad(st, side, S, E, (r * .92, r * 1.16, r * 1.18), -.16, .20), tone, OUT * .9, shade_of(r * 2), LIT)
        on(st, on_shoulder(st, depth), f"{depth}_shoulder_cap", wing, .10)


@detail
def skinny_tie(st, w):
    """A thin straight tie with a square end."""
    fig, k = st.fig, st.k
    if not (st.front and st.sees(0)):
        return

    def draw(p):
        (x0, y0), (x1, y1) = st.at(0, fig.y_nb + 4 * k, 3 * k), st.at(0, fig.y_waist + 3 * k, 3 * k)
        c = max(.66, st.view.c)
        p.shape(poly([(x0 - 1.5 * k * c, y0), (x0 + 1.5 * k * c, y0), (x1 + 2.2 * k * c, y1), (x1 - 2.2 * k * c, y1)]), w.accent, IN, 0, 0)
        p.shape(poly([(x0 - 2.6 * k * c, y0 - 2.6 * k), (x0 + 2.6 * k * c, y0 - 2.6 * k), (x0 + 1.7 * k * c, y0 + 2.4 * k), (x0 - 1.7 * k * c, y0 + 2.4 * k)]), w.accent, IN, 0, 0)
    on(st, "torso", "skinny_tie", draw, .16)


@detail
def waistcoat_pins(st, w):
    """The pins of a tailor in a row on the breast, with coloured heads."""
    if not (st.front and st.sees(-50)):
        return
    fig, k = st.fig, st.k

    def draw(p):
        for i, tone in enumerate(((224, 70, 78), LINEN, (92, 156, 232), (96, 196, 110))):
            x, y = st.at(-54 + 3 * (i % 2), fig.y_chest + (1 + 4.6 * i) * k, 3.8 * k)
            p.line(f"M {x},{y} l {6 * k},{-1.6 * k}", IN, STEEL)
            p.shape(oval(x, y, 1.5 * k), tone, FINE, 0, 0)
    on(st, "torso", "waistcoat_pins", draw, .26)


@detail
def necktie(st, w):
    """A tie with stripes, a square in the breast pocket and a watch chain."""
    fig, k = st.fig, st.k
    if not (st.front and st.sees(0)):
        return

    def draw(p):
        x0, y0 = st.at(0, fig.y_nb + 4 * k, 3 * k)
        x1, y1 = st.at(0, fig.y_waist - 2 * k, 3 * k)
        c = max(.62, st.view.c)

        def stripes():
            for i in range(5):
                y = lerp(y0, y1, .2 + i * .19)
                p.line(f"M {x1 - 6 * k},{y + 3 * k} L {x1 + 6 * k},{y - 2 * k}", 1.5 * k, mix(w.accent, (255, 250, 234), .55))
        p.shape(poly([(x0 - 1.6 * k * c, y0 + 2 * k), (x0 + 1.6 * k * c, y0 + 2 * k), (x1 + 3.8 * k * c, y1 - 3 * k), (x1, y1 + 1.5 * k), (x1 - 3.8 * k * c, y1 - 3 * k)]), w.accent, IN, 0, 0, stripes)
        p.shape(poly([(x0 - 3 * k * c, y0 - 1.6 * k), (x0 + 3 * k * c, y0 - 1.6 * k), (x0 + 1.8 * k * c, y0 + 3 * k), (x0 - 1.8 * k * c, y0 + 3 * k)]), w.accent, IN, 0, 0)
        if st.sees(-52):
            q = st.at(-50, fig.y_chest + 5 * k, 3.4 * k)
            p.shape(poly([(q[0] - 3 * k, q[1]), (q[0] - 1.4 * k, q[1] - 4.6 * k), (q[0] + .4 * k, q[1] - 2 * k), (q[0] + 2 * k, q[1] - 4.2 * k), (q[0] + 3 * k, q[1])]), LINEN, IN * .8, 0, 0)
            a, b = st.at(-16, fig.y_waist, 3.4 * k), st.at(-58, fig.y_waist + 1 * k, 3.4 * k)
            for width, tone in ((IN * 1.5, INK), (IN * .6, GOLD)):
                p.line(f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2},{a[1] + 6 * k} {b[0]},{b[1]}", width, tone)
    on(st, "torso", "necktie", draw, .24)


@detail
def flour(st, w):
    """A hand's print in flour on the skirt of an apron, and a dab on the cheek."""
    fig, k, white = st.fig, st.k, (255, 253, 246)
    if not st.front:
        return

    def print_(p):
        y = lerp(fig.y_belt, fig.y_hip + (fig.sole_y - fig.y_hip) * .42, .80)
        x = st.at(8, fig.y_hipw, 5 * k)[0]
        p.fill(oval(x, y, 3.0 * k, 2.8 * k), white, .95)
        for i, dx in enumerate((-2.4, -.8, .8, 2.4)):
            p.line(f"M {x + dx * k},{y - 2 * k} L {x + dx * 1.35 * k},{y - (5.6 if i in (1, 2) else 4.6) * k}", 1.5 * k, white)
    if st.view.facing(8) > .5:
        on(st, "apron_skirt", "flour_print", print_, .02)
    h = st.head
    x, y = h.on(-40, .60, .01)
    st.part("flour_cheek", "head", 53.0, lambda p: p.fill(path([(x - h.hh * .09, y), (x, y - h.hh * .05), (x + h.hh * .08, y), (x + h.hh * .01, y + h.hh * .05)], True), white, .9))


@detail
def cup_print(st, w):
    """A cup on the bib of an apron: the sign of a coffee shop."""
    fig, k = st.fig, st.k
    if not (st.front and st.sees(0)):
        return
    x, y = st.at(0, fig.y_under + 1 * k, 3 * k)
    c = max(.62, st.view.c)

    def draw(p):
        p.fill(oval(x, y, 7.2 * k * c, 7.2 * k), LINEN)
        p.line(oval(x, y, 7.2 * k * c, 7.2 * k), IN * .9)
        p.fill(path([(x - 3.8 * k * c, y - 2.6 * k), (x + 2.6 * k * c, y - 2.6 * k), (x + 2.0 * k * c, y + 2.4 * k), (x - .6 * k * c, y + 3.6 * k), (x - 3.2 * k * c, y + 2.4 * k)]) + " Z", (110, 60, 44))
        p.line(f"M {x + 2.6 * k * c},{y - 1.6 * k} q {3.2 * k * c},{.6 * k} {-.4 * k * c},{3.2 * k}", FINE * 1.2, (110, 60, 44))
    on(st, "torso", "cup_print", draw, .24)


@detail
def pencil(st, w):
    """Behind the ear, or through a bun."""
    h, hh = st.head, st.head.hh
    if st.turn < .1 and st.front:
        return
    bun = any(q.name == "hair_bun" for q in st.parts)
    a, b = (h.at(h.turned(0, -.72), -.18), h.at(h.turned(0, -.14), .06)) if bun else (h.at(h.turned(-.40, -.34), .33), h.at(h.turned(-.43, .02), .455))

    def draw(p):
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", hh * .075 + RIM)
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", hh * .075, (240, 180, 60))
        q = across(a, b, .10, 0)
        p.line(f"M {a[0]},{a[1]} L {q[0]},{q[1]}", hh * .075, (232, 120, 130))
    st.part("pencil", "head", 48.8 if bun and st.front else 60.4 if bun else 56.2, draw)


@detail
def brooch(st, w):
    """A cameo at the collar, and leather on the elbows."""
    fig, k = st.fig, st.k
    if st.front and st.sees(0):
        x, y = st.at(0, fig.y_nb + 9 * k, 4 * k)
        on(st, "torso", "brooch", lambda p: (p.shape(oval(x, y, 3.2 * k * max(.7, st.view.c), 4.0 * k), GOLD, IN * .9, 0, 0), p.fill(oval(x, y, 1.9 * k * max(.7, st.view.c), 2.6 * k), (120, 170, 190))), .30)
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")
        re = fig.arm_r[1]

        def patch(p, E=E, W=W, tone=far(st, depth, LEATHER)):
            x, y = across(E, W, .10, 0)
            p.shape(oval(x, y, re * .82, re * 1.12), tone, IN * .85, 0, LIT)
        st.part(f"{depth}_elbow_leather", f"{depth}_arm_l", 1.0, patch, layer="joint")


# The instruments of the people of science.

DARK, GLASS = (62, 58, 74), (150, 206, 214)


@detail
def headset(st, w):
    """A band over the head, a cup on each ear and a microphone at the mouth.
    In three-quarters the far end of the band goes down behind the head."""
    h = st.head
    hh = h.hh
    side = lambda s, z, v: h.at(h.turned(s * .475, z), v)
    top = [h.at(h.turned(.50 * math.sin(math.radians(a)), -.06), .47 - .545 * math.cos(math.radians(a))) for a in range(-90, 91 if st.turn < .1 or st.turn > .9 else 46, 15)]

    def band(p):
        p.line(path(top), hh * .055 + RIM)
        p.line(path(top), hh * .055 - .4, DARK)
    st.part("headset", "head", 58.4, band)

    def cup(p, s):
        x, y = side(s, -.06, .50)
        wide = hh * lerp(.055, .115, st.turn if s < 0 else 0)
        p.shape(oval(x, y, wide, hh * .135), DARK, OUT * .85, (-1.0, 0), LIT)
        if s < 0 and st.front:
            m = h.at(h.turned(-.20, .36), .79)
            p.line(f"M {x},{y + hh * .09} Q {lerp(x, m[0], .30)},{m[1] + hh * .03} {m[0]},{m[1]}", FINE * 1.4)
            p.shape(oval(m[0], m[1], hh * .042, hh * .034), DARK, FINE, 0, 0)
    for s in (-1, 1):
        if s < 0 or st.turn < .1:
            st.part(f"headset_{'near' if s < 0 else 'far'}", "head", 58.5, lambda p, s=s: cup(p, s))


@detail
def goggles_up(st, w):
    """Safety goggles, pushed up on the brow."""
    from .hair import bow, on_band
    h = st.head
    hh, q = h.hh, on_band(h, ((h.edge(.235)[0] - .012, .235), (h.edge(.190)[1] + .012, .190)))
    sag = hh * (.05 if st.front else .02)

    def draw(p):
        line = bow(q(-1, 0), q(1, 0), sag)
        p.line(line, hh * .058 + RIM)
        p.line(line, hh * .058 - .2, DARK)
        if not st.front:
            return
        for a in (-19, 19):
            see = h.seen(a)
            if see < .2 or (st.turn > .9 and a > 0):
                continue
            x, y = h.on(a, .205, .03)
            p.shape(oval(x, y, hh * .140 * lerp(.45, 1, see), hh * .116), LEATHER, OUT * .85, 0, 0)
            p.shape(oval(x, y, hh * .102 * lerp(.45, 1, see), hh * .080), GLASS, FINE, 0, 0)
            p.line(f"M {x - hh * .03 * see},{y + hh * .025} l {hh * .04 * see},{-hh * .05}", FINE * 1.2, (255, 255, 255), .85)
    st.part("goggles_up", "head", 57.6, draw)


def _on_breast(st, w, name, angle, draw, down=0.0, flat=False):
    """A small thing on the breast at ``angle``: ``draw(p, x, y, c)``. What is
    ``flat`` is knitted or printed, so the outline of the clothes cuts it."""
    if st.front and st.sees(angle):
        x, y = st.at(angle, st.fig.y_chest + down * st.k, (1.5 if flat else 4) * st.k)
        put = lambda p: draw(p, x, y, max(.40 if flat else .55, st.view.facing(angle)))
        on(st, "torso", name, (lambda p: p.within(trunk_outline(st, st.fig.y_belt + 3 * st.k, 1.0 * st.k), lambda: put(p))) if flat else put, .27)


@detail
def pen_pocket(st, w):
    """Three pens in a white pocket protector."""
    k = st.k

    def draw(p, x, y, c):
        for dx, tone in ((-2.9, (222, 74, 70)), (0, (66, 116, 206)), (2.9, (244, 204, 70))):
            p.shape(box(x + (dx - 1.15) * k * c, y - 6.6 * k, x + (dx + 1.15) * k * c, y + 1 * k, .8 * k * c), tone, FINE * .7, 0, 0)
        p.shape(box(x - 5.2 * k * c, y - 1.6 * k, x + 5.2 * k * c, y + 8 * k, 1.2 * k), LINEN, IN, 0, 0)
        p.line(f"M {x - 5 * k * c},{y + .6 * k} h {10 * k * c}", FINE)
    _on_breast(st, w, "pen_pocket", -31, draw)


def _on_lapel(st, name, draw):
    """A pin on his right lapel, over the lapel."""
    if st.front and st.sees(-30):
        x, y = st.at(-30, st.fig.y_chest - 3.0 * st.k, 2.8 * st.k)
        flaps = sorted((p for p in st.parts if p.name.endswith("_lapel")), key=lambda p: p.z)
        on(st, flaps[-1].name if flaps else "torso", name, lambda p: draw(p, x, y, max(.7, st.view.facing(-30))), .27)


@detail
def atom_badge(st, w):
    """The badge of a science programme: an atom on blue. On a lapel it is a pin."""
    k = st.k * (.56 if w.coat.lapels and w.coat.pocket else 1.0)

    def draw(p, x, y, c):
        p.shape(box(x - 5.2 * k * c, y - 3 * k, x + 5.2 * k * c, y + 7.4 * k, 1.2 * k), (44, 96, 156), IN, 0, 0)
        for a in (0, 60, 120):
            u = [(math.cos(t) * 3.9 * k, math.sin(t) * 1.5 * k) for t in (math.tau * i / 14 for i in range(14))]
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            p.line(path([(x + (q * ca - r * sa) * c, y + 2.2 * k + q * sa + r * ca) for q, r in u], True), FINE * .9, LINEN)
        p.fill(oval(x, y + 2.2 * k, 1.1 * k * c, 1.1 * k), GOLD)
    _on_breast(st, w, "atom_badge", -30, draw, 5) if k == st.k else _on_lapel(st, "atom_badge", draw)


@detail
def tie_dots(st, w):
    """White dots on a bow tie."""
    k = st.k

    def draw(p):
        x, y = tie_at(st)
        c = max(.62, st.view.c)
        for dx, dy in ((-4.6, -1.4), (-3.2, 1.4), (3.2, -1.2), (4.7, 1.5)):
            p.fill(oval(x + dx * k * c, y + dy * k, .85 * k * c, .85 * k), LINEN)
    if st.sees(0):
        on(st, "neckwear", "tie_dots", draw, .05)


@detail
def flap_pockets(st, w):
    """The two patch pockets of a lab coat, low on its front."""
    k, fig = st.k, st.fig
    tone = mix(w.outer, (255, 250, 234), .14)

    def draw(p):
        y = fig.y_hip + 3 * k
        for a in (-52, 52):
            if st.sees(a):
                x, h = st.at(a, y, 6 * k)[0], 6.6 * k * max(.55, st.view.facing(a))
                p.shape(box(x - h, y, x + h, y + 14 * k, 1.6 * k), tone, IN, 0, 0)
                p.shape(box(x - h - .6 * k, y - 1.5 * k, x + h + .6 * k, y + 3.4 * k, 1.2 * k), tone, IN, 0, 0)
    on(st, "coat_front", "flap_pockets", draw, .06)


@detail
def dosimeter(st, w):
    """A round badge that counts what the machine gives off."""
    k = st.k

    def draw(p, x, y, c):
        p.shape(box(x - 1.4 * k * c, y - 5.4 * k, x + 1.4 * k * c, y - 1 * k, .6 * k), DARK, FINE, 0, 0)
        p.shape(oval(x, y + 1.4 * k, 4.2 * k * c, 4.2 * k), (244, 204, 70), IN, 0, 0)
        for a in (90, 210, 330):
            q = [(x + math.cos(math.radians(a + d)) * r * k * c, y + 1.4 * k - math.sin(math.radians(a + d)) * r * k) for d, r in ((-28, 3.2), (28, 3.2), (0, .5))]
            p.fill(path(q) + " Z", INK)
    _on_breast(st, w, "dosimeter", 40, draw)


@detail
def lapel_mic(st, w):
    """A clip and a ball of foam, and its wire goes in the coat."""
    k = st.k

    def draw(p, x, y, c):
        p.line(f"M {x},{y} q {1.5 * k},{5 * k} {-1 * k},{10 * k}", FINE)
        p.shape(box(x - 1.3 * k, y - 1 * k, x + 1.3 * k, y + 4 * k, .7 * k), DARK, FINE, 0, 0)
        p.shape(oval(x, y - 2 * k, 2.2 * k, 2.4 * k), DARK, IN * .8, 0, 0)
    _on_breast(st, w, "lapel_mic", -20, draw, -2)


@detail
def mission_patch(st, w):
    """The patch of the orbital station on the near sleeve: a planet and its
    ring, on night blue."""
    k = st.k
    S, E = ends(st, "right", "shoulder", "elbow")
    x, y = across(S, E, .44, -.4 * k if st.turn > .1 else 0)
    r = 4.7 * k * (1 if st.turn > .1 else .8)

    def draw(p):
        p.shape(oval(x, y, r, r), (52, 66, 124), IN * .85, 0, 0)
        p.fill(oval(x, y, r * .44, r * .44), (232, 138, 74))
        p.line(f"M {x - r * .78},{y + r * .30} Q {x},{y + r * .42} {x + r * .78},{y - r * .30}", FINE * 1.2, LINEN)
    on(st, "near_arm_u", "mission_patch", draw, .01)


@detail
def apple_pocket(st, w):
    """Two apples in the pocket of an apron (``figure`` draws the pocket)."""
    fig, k = st.fig, st.k
    if not st.front or not st.sees(0):
        return
    y = lerp(fig.y_belt, fig.y_hip + (fig.sole_y - fig.y_hip) * .42, .32)
    x, h = st.at(0, y, 4)[0], 8.5 * k * max(.6, st.view.c)

    def draw(p):
        for s in (-1, 1):
            p.shape(oval(x + s * h * .46, y + .4 * k, h * .47, 3.9 * k), (222, 66, 54), IN * .85, (-1.0, 0), LIT)
            p.line(f"M {x + s * h * .46},{y - 3 * k} l {.8 * k},{-2.4 * k}", FINE * 1.2)
        p.shape(box(x - h, y + 1.4 * k, x + h, y + 10 * k, 2), mix(w.outer, (255, 250, 234), .16), IN, 0, 0)
    on(st, "apron_skirt", "apple_pocket", draw, .03)


@detail
def stickers(st, w):
    """Three souvenir pins on the breast: a planet, a rocket and a smile."""
    k = st.k

    def draw(p, x, y, c):
        for dx, dy, tone in ((-2.6, -2.4, (96, 170, 226)), (3.0, .6, (244, 204, 70)), (-2.2, 4.8, (226, 92, 84))):
            p.shape(oval(x + dx * k * c, y + dy * k, 3.1 * k * c, 3.1 * k), tone, IN * .8, 0, 0)
        p.line(f"M {x - 5.2 * k * c},{y - 1.6 * k} L {x},{y - 3.3 * k}", FINE, LINEN)
        p.line(f"M {x + 1.6 * k * c},{y + 1.2 * k} q {1.4 * k * c},{1.4 * k} {2.8 * k * c},0", FINE)
        p.line(f"M {x - 2.2 * k * c},{y + 6.2 * k} v {-2.8 * k}", FINE * 1.3, LINEN)
    _on_breast(st, w, "stickers", -42, draw, -1)


@detail
def whistle(st, w):
    """On a cord round the neck."""
    fig, k = st.fig, st.k
    if not st.front:
        return

    def draw(p):
        x, y = st.at(-6, fig.y_chest + 3 * k, 4 * k)
        for a in (-34, 34):
            if st.sees(a):
                q = st.at(a, fig.y_nb + 1 * k, 1.6 * k)
                p.line(f"M {q[0]},{q[1]} L {x},{y}", IN * 1.7)
                p.line(f"M {q[0]},{q[1]} L {x},{y}", IN * .7, (212, 74, 60))
        p.shape(box(x - 1 * k, y - .6 * k, x + 6 * k, y + 2.4 * k, .8 * k), GOLD, IN * .8, 0, 0)
        p.shape(oval(x, y + 2 * k, 3.1 * k, 3.1 * k), GOLD, IN * .8, 0, 0)
        p.fill(oval(x, y + 2 * k, 1.1 * k, 1.1 * k), INK)
    on(st, "torso", "whistle", draw, .28)


@detail
def chalk(st, w):
    """Chalk on the cuffs, and where he wipes his hands."""
    k = st.k
    white = (246, 244, 236)
    for depth, side, _ in SIDES:
        E, W = ends(st, side, "elbow", "wrist")
        re = st.fig.arm_r[1]

        def dust(p, E=E, W=W):
            for t, off in ((.60, -.5), (.56, 0), (.62, .5)):
                (x, y), (x1, y1) = across(E, W, t, off * re), across(E, W, t + .24, off * re * .8)
                p.line(f"M {x},{y} L {x1},{y1}", re * .30, white, .72)
        on(st, f"{depth}_arm_l", f"{depth}_chalk", dust, .01)
    if st.front and st.sees(-50):
        x, y = st.at(-46, st.fig.y_waist + 16 * k, 3 * k)

        def wipe(p):
            for dx, dy, r in ((-3, 0, 1.6), (-.6, -1.4, 1.7), (1.9, -1.0, 1.6), (4, .8, 1.4)):
                p.line(f"M {x + dx * k},{y + dy * k} l {.6 * k},{7 * k}", r * 1.9 * k, white, .72)
        at_waist(st, "chalk_wipe", wipe)


# The dress of a lady of 1890, who likes a hat.

PLUM, ROSE, LEAF = (96, 62, 140), (238, 150, 170), (92, 150, 104)


def _plus(p, x, y, r, tone):
    for q in ((x - r, y, x + r, y), (x, y - r, x, y + r)):
        p.line(f"M {q[0]},{q[1]} L {q[2]},{q[3]}", r * .72, tone)


def _bow(p, x, y, r, tone, c=1.0, tails=True):
    for s in (-1, 1):
        if tails:
            p.shape(poly([(x, y), (x + s * r * .80 * c, y + r * 1.55), (x + s * r * .46 * c, y + r * 1.42), (x + s * r * .16 * c, y + r * 1.72)]), tone, IN * .85, 0, 0)
        p.shape(path([(x, y), (x + s * r * .6 * c, y - r * .62), (x + s * r * 1.15 * c, y - r * .45), (x + s * r * 1.1 * c, y + r * .42), (x + s * r * .55 * c, y + r * .45)], True), tone, IN * .9, 0, LIT)
    p.shape(oval(x, y, r * .28 * max(c, .6), r * .32), tone, IN * .8, 0, 0)


@detail
def hat_finery(st, w):
    """On a wide hat: an ostrich feather that curls over the crown, and three
    roses at the band. From behind, a bow."""
    from .hair import hat_of, on_band, seat
    h = st.head
    hh, q = h.hh, on_band(h, seat(st, h, hat_of(st)) or ((h.edge(.245)[0], .245), (h.edge(.205)[1], .205)))
    way = -1 if st.front or st.turn > .1 else 1

    def feather(p):
        spine = [q(u * -way, v) for u, v in ((.20, -.16), (-.02, -.36), (-.38, -.455), (-.80, -.42), (-1.16, -.27), (-1.42, -.06), (-1.38, .08))]
        n = len(spine) - 1
        edge, back = [], []
        for i, ((ax, ay), (bx, by)) in enumerate(zip(spine, spine[1:])):
            for t in (0, .5):
                x, y, dx, dy = lerp(ax, bx, t), lerp(ay, by, t), bx - ax, by - ay
                d = max(1e-6, math.hypot(dx, dy))
                u = (i + t) / n
                wide = hh * .098 * math.sin(math.pi * min(1, u * .86 + .12)) ** .7
                puff = 1.18 if t else .92
                edge.append((x - dy / d * wide * puff, y + dx / d * wide * puff))
                back.append((x + dy / d * wide * puff, y - dx / d * wide * puff))
        p.shape(path([spine[0], *edge, spine[-1], *back[::-1]], True), LINEN, OUT * .85, (-hh * .04, 0), 0)
        p.line(path(spine), FINE * 1.1, mix(LINEN, INK, .42))
    st.part("hat_feather", "head", 58.6, feather)

    def edge_(p):
        # Gold round the brim.
        a, b = q(-1.62, .0), q(1.62, .0)
        for wide, tone in ((IN * 1.6, INK), (IN * .8, GOLD)):
            p.line(f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2},{(a[1] + b[1]) / 2 + hh * .15} {b[0]},{b[1]}", wide, tone)
    if st.front:
        st.part("hat_edge", "head", 58.2, edge_)

    def roses(p):
        if not st.front:
            x, y = q(.10, -.05)
            _bow(p, x, y, hh * .17, vivid(PLUM), max(.7, abs(st.view.c)), tails=False)
            return
        for u, v in ((-.08, -.01), (.76, -.01)):
            x, y = q(u, v)
            p.shape(oval(x, y, hh * .085, hh * .042), LEAF, IN * .7, 0, 0)
        for u, v in ((.10, -.050), (.56, -.045), (.33, -.080)):
            x, y = q(u, v)
            p.shape(oval(x, y, hh * .088, hh * .082), ROSE, IN * .9, (-1.0, 0), 0)
            p.line(f"M {x - hh * .042},{y} q {hh * .02},{-hh * .06} {hh * .06},{-hh * .02} q {hh * .01},{hh * .05} {-hh * .04},{hh * .035}", FINE, mix(ROSE, INK, .45))
    st.part("hat_roses", "head", 58.4, roses)


@detail
def side_curls(st, w):
    """Two rolls of a powdered wig at each side of the head."""
    h = st.head
    hh = h.hh

    def draw(p, s):
        for v in (.52, .39):
            a, b = h.at(h.turned(s * .40, -.30), v), h.at(h.turned(s * .41, .02), v)
            if abs(b[0] - a[0]) < hh * .13:
                # Its end, that stands out beside the face.
                x = h.at(h.turned(s * .475, -.10), v)[0]
                p.shape(oval(x, a[1], hh * .098, hh * .076), LINEN, IN, 0, 0)
                p.line(f"M {x + s * hh * .055},{a[1] + hh * .010} q {-s * hh * .01},{-hh * .042} {-s * hh * .045},{-hh * .012}", FINE)
                continue
            left, right = min(a[0], b[0]), max(a[0], b[0])
            p.shape(box(left, a[1] - hh * .062, right, a[1] + hh * .062, hh * .06), LINEN, IN, (-1.0, 0), 0)
            x = b[0] + (hh * .058 if a[0] > b[0] else -hh * .058)
            p.line(f"M {x},{a[1] + hh * .034} q {-hh * .038},{-hh * .03} 0,{-hh * .062} q {hh * .044},{hh * .02} {hh * .008},{hh * .046}", FINE)
    for s in (-1, 1):
        if (s < 0 or st.turn < .1) and (st.turn > .1 or abs(st.view.c) > .5):
            st.part(f"side_curls_{'near' if s < 0 else 'far'}", "head", 55.6 if st.turn > .1 else 49.6, lambda p, s=s: draw(p, s))


@detail
def lace_collar(st, w):
    """A ruff of lace round the neck, a fall of lace under it, and a gold
    brooch with a plus."""
    fig, k, h = st.fig, st.k, st.head

    def draw(p):
        y = fig.y_nb
        if st.front and st.sees(0):
            x, y1 = st.at(0, y + 4 * k, 3 * k)
            c = max(.62, st.view.c)
            for i, r in ((2, 5.6), (1, 4.8), (0, 4.0)):
                top = y1 + (2 + 5.0 * i) * k
                p.shape(path([(x - r * .7 * k * c, top), (x - r * k * c, top + 6.4 * k), (x - r * .4 * k * c, top + 7.8 * k), (x + r * .1 * k * c, top + 6.4 * k), (x + r * .55 * k * c, top + 7.8 * k), (x + r * k * c, top + 6.4 * k), (x + r * .7 * k * c, top)]) + " Z", LINEN, IN * .9, 0, 0)
        # As wide as the neck, which on a bird is a part of the head.
        half = .30 if st.spec.head.species != "human" else .20
        a, b = [h.at(h.turned(0, -.08) + s * half, 0)[0] for s in (-1, 1)]
        n = 9
        low = [(lerp(a, b, i / n), y + (3.6 if i % 2 else 1.4) * k + 1.6 * k * math.sin(math.pi * i / n)) for i in range(n + 1)]
        top = [(lerp(a, b, i / n), y - (6.4 if i % 2 else 4.4) * k + 1.4 * k * math.sin(math.pi * i / n)) for i in range(n + 1)]
        p.shape(path(top) + " L " + path(low[::-1])[2:] + " Z", LINEN, OUT * .85, (-2.0, 0), 0)
        for i in range(1, n):
            p.line(f"M {top[i][0]},{top[i][1] + 1.4 * k} L {low[i][0]},{low[i][1] - 1.4 * k}", FINE * .8, mix(LINEN, INK, .32))
        if st.front and st.sees(0):
            p.shape(oval(x, y1, 3.4 * k * c, 3.4 * k), GOLD, IN * .85, 0, 0)
            _plus(p, x, y1, 1.9 * k * c, LINEN)
    st.part("lace_collar", "torso", 53.5, draw)
    if st.front and st.turn > .1 and any(p.name == "near_shoulder" for p in st.parts):
        # Over the top of the sleeve, or its line ends on the lace.
        st.over["lace_collar"] = ("near_shoulder", .30)


def _over_the_front(st: Stage, name: str, over: float) -> None:
    """From the front, over the trunk's cover of both shoulders."""
    if st.front and st.turn < .1 and any(p.name == "near_shoulder" for p in st.parts):
        st.over[name] = ("near_shoulder", over)


@detail
def bolero(st, w):
    """The front of a short jacket, cut away from the blouse, with a gold
    edge and a plus on each side."""
    fig, k = st.fig, st.k
    if not st.front:
        return

    def draw(p):
        ys = (fig.y_nb + 2 * k, fig.y_sh + 5 * k, fig.y_chest + 2 * k, fig.y_waist, fig.y_belt - 5.4 * k)
        rows = [st.at(-a, y, 2.4 * k) for a, y in zip((30, 36, 38, 36, 40), ys)], [st.at(a, y, 2.4 * k) for a, y in zip((30, 36, 38, 36, 40), ys)]
        p.fill(path(rows[0]) + " L " + path(rows[1][::-1])[2:] + " Z", w.top)
        for a in (-14, 0, 14):
            if st.sees(a):
                p.line(path([st.at(a, y, 2.4 * k) for y in ys[1:]]), FINE * .8, mix(w.top, INK, .28))
        for s, edge in zip((-1, 1), rows):
            if st.sees(s * 40):
                p.line(path(edge), IN * 2.1)
                p.line(path(edge), IN * 1.0, GOLD)
            if st.sees(s * 58):
                for y in (fig.y_chest + 8 * k, fig.y_waist - 2 * k):
                    x, y = st.at(s * 56, y, 2.6 * k)
                    _plus(p, x, y, 1.7 * k * max(.6, st.view.facing(s * 56)), GOLD)
    on(st, "torso", "bolero", draw, .20)
    _over_the_front(st, "bolero", .04)


@detail
def puff_sleeves(st, w):
    """A sleeve that is gathered full at the shoulder, with a gold band."""
    k, (rs, re, _) = st.k, st.fig.arm_r
    for depth, side, _ in SIDES:
        S, E = ends(st, side, "shoulder", "elbow")

        def draw(p, S=S, E=E, tone=far(st, depth, w.sleeve), gold=far(st, depth, GOLD)):
            r = rs * 1.30 + 2.0 * k

            def folds():
                for i in (-1, 0, 1):
                    a, b = across(S, E, .10, r * i * .46), across(S, E, .54, r * i * .30)
                    p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", FINE, mix(tone, INK, .38))
            p.shape(limb(st, S, E, (r * .86, r * 1.06, r * 1.0, re + 2.0 * k), start=-.04, end=.62, round_end=False), tone, OUT * .95, shade_of(r * 2), LIT, folds)
            cuff(p, st, S, E, re + 2.6 * k, re + 2.4 * k, .60, .70, gold, IN * .9)
        # It is on the arm, and over the trunk's cover of the shoulder.
        arm = next((p for p in st.parts if p.name == f"{depth}_arm_u"), None)
        if arm:
            st.part(f"{depth}_puff", arm.bone, arm.z, draw, attachment=arm.attachment, layer="fixed" if st.turn < .1 else "")
            st.over[f"{depth}_puff"] = (on_shoulder(st, depth), .08)
            _over_the_front(st, f"{depth}_puff", .08)


@detail
def buckle_sash(st, w):
    """A wide sash with a gold buckle, and its bow at the back."""
    fig, k, tone = st.fig, st.k, vivid(mix(PLUM, INK, .22))
    y0, y1 = fig.y_belt - 5.0 * k, fig.y_belt + 6.4 * k

    def draw(p):
        (a0, b0), (a1, b1) = st.span(y0, 1.6 * k), st.span(y1, 2.0 * k)
        p.shape(path([(a0, y0), ((a0 + b0) / 2, y0 + 1.6 * k), (b0, y0), (b1, y1), ((a1 + b1) / 2, y1 + 2.2 * k), (a1, y1)]) + " Z", tone, OUT * .85, (-2.4, 0), LIT)
        for t in (.36, .68):
            y = lerp(y0, y1, t)
            a, b = st.span(y, 1.8 * k)
            p.line(f"M {a + 2},{y} Q {(a + b) / 2},{y + 2.6 * k} {b - 2},{y}", FINE, mix(tone, INK, .5))
        if st.front and st.sees(0):
            x, y = st.at(0, (y0 + y1) / 2, 2.4 * k)
            c = max(.6, st.view.c)
            p.shape(box(x - 4.4 * k * c, y - 3.8 * k, x + 4.4 * k * c, y + 6.0 * k, 1.2 * k), GOLD, IN * .9, 0, 0)
            _plus(p, x, y + 1.1 * k, 2.3 * k * c, LINEN)
        elif st.sees(180):
            x, y = st.at(180, (y0 + y1) / 2, 3 * k)
            _bow(p, x, y + 1 * k, 8 * k, tone, max(.6, abs(st.view.c)))
    on(st, "torso", "buckle_sash", draw, .30)


@detail
def hem_band(st, w):
    """A gold line round a long skirt, over its hem."""
    from .figure import _hem as hem_
    if not w.legs.hang:
        return
    fig, k = st.fig, st.k
    end = fig.y_hip + (fig.sole_y - fig.y_hip) * w.legs.hang
    left, right = hem_(st, fig.y_belt - 2 * k, end, -90.0 - st.view.yaw, 90.0 - st.view.yaw, 9.0 * k, 1.4 * k)
    t = .62
    a, b = [(lerp(q[-2][0], q[-1][0], t), lerp(q[-2][1], q[-1][1], t)) for q in (left, right)]
    line = f"M {a[0] + 1},{a[1]} Q {(a[0] + b[0]) / 2},{a[1] + 5 * k} {b[0] - 1},{b[1]}"
    gold = lambda p, line: (p.line(line, IN * 2.1), p.line(line, IN * 1.0, GOLD))
    on(st, "skirt", "hem_band", lambda p: gold(p, line), .02, **HANGS)
    # On a chair the skirt is another drawing, in the lap.
    for name, channel, *pose in SEATED:
        a, b = lap_hem(st, w.legs.hang, *pose, up=4.0)
        s = math.copysign(1.0, b[0] - a[0])
        on(st, f"skirt_{name}", f"hem_band_{name}", lambda p, a=a, b=b, s=s: gold(p, f"M {a[0] + 2.2 * s},{a[1]} L {b[0] - 2.2 * s},{b[1]}"), .02, channel=channel, shown=0)


def settle(parts: list, over: dict) -> list:
    """Each detail just over its carrier, where the pose put the carrier."""
    from dataclasses import replace

    depth = {p.name: p.z for p in parts}
    return [replace(p, z=depth[over[p.name][0]] + over[p.name][1]) if p.name in over else p for p in parts]


__all__ = ["DETAILS", "settle"]

# More details, by the place that they are for. They go in ``DETAILS`` when they load.
from . import captains, garrett, studio, tad, uniform  # noqa: E402,F401
