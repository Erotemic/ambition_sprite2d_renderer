"""Hats that go round a head.

A hat is a solid, and each view is a picture of that solid. It has a crown (a
profile that is turned round the head) and a brim, whose width and lift are
functions of the angle round the head (0 is over the brow, 90 the left ear).
``Fit`` puts the solid on a head: its band goes round the head AND the hair that
is on it, low on the brow and lower on the nape, and its crown is always as
tall as the skull that is in it. The far half of a brim is behind the head.

So one definition fits each head (a person, an animal, any haircut) in each
view, and a new hat is a profile, a brim and what is on it::

    @hat("bowler", crown=((0, 1.02), (.18, 1.06), (.33, .86), (.42, .40)), brim=Brim(.17, lambda a: .07 * side(a)))
    def _bowler(p, f, tone, accent): ...  # the ribbon

Heights are in head heights, and widths of a crown in half widths of the band.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Optional, Tuple

from ...authoring.toon_pen import oval, path, poly
from .library import Piece, add
from .stage import FINE, IN, INK, LIT, OUT, RIM, lerp, mix

#: How far down the eye looks on a head: the near edge of a ring is lower.
PITCH = .150
#: Where a band sits: on the nape and on the brow.
BAND = (.315, .250)
#: Air between the head and the hat.
EASE = .024


def side(a: float) -> float:
    """1 over the ears, 0 over the brow and the nape."""
    return math.sin(math.radians(a)) ** 2


def corner(a: float, n: int, at: float = 0.0) -> float:
    """1 at each of ``n`` corners, 0 between them. One corner is at ``at``."""
    return (1 + math.cos(math.radians(n * (a - at)))) / 2


@dataclass(frozen=True)
class Brim:
    """``out`` past the band and ``up`` over it, each a number or a function of
    the angle. ``reach`` is how far to each side of the brow a peak goes; a brim
    goes all round."""

    out: object
    up: object = 0.0
    reach: float = 180.0
    #: The colour, from the hat's: how much ink is in it.
    dark: float = 0.0
    #: A braid on the edge, in the second colour of the hat.
    braid: float = 0.0

    def at(self, a: float) -> Tuple[float, float]:
        a = (a + 180) % 360 - 180
        out, up = (v(a) if callable(v) else v for v in (self.out, self.up))
        return out, up


@dataclass(frozen=True)
class Solid:
    crown: tuple
    brim: Optional[Brim] = None
    #: How far the crown falls back (or to its left) for one head height up.
    back: object = 0.0
    left: float = 0.0
    #: How much taller the crown is over the brow than over the nape.
    rise: float = 0.0
    #: A flat top shows as a disc.
    flat: bool = False
    #: The ring of the crown at its lower edge: (height, how dark, wide).
    marks: Optional[Callable] = None
    over: Optional[Callable] = None


class Fit:
    """One hat on one head in one view."""

    def __init__(self, st, h, solid: Solid, ends):
        self.st, self.h, self.solid, self.ends = st, h, solid, ends
        (x0, y0), (x1, y1) = ends
        self.cx, self.r = (x0 + x1) / 2, (x1 - x0) / 2
        self.yaw, c = h.yaw, st.view.c
        self.lean = (y1 - y0) / (x1 - x0)
        tilt = 0.0 if h.hat_seat() else (BAND[0] - BAND[1]) / 2
        #: How much lower the near edge of the band is than its two ends.
        self.near = PITCH * self.r - .5 * tilt * c
        # The crown is as tall as what is in it.
        need = (y0 + y1) / 2 - h.skull_top() + .045
        tall = max(up for up, _k in solid.crown) * h.HAT_TALL
        self.tall = h.HAT_TALL * max(1.0, need / tall)

    def line(self, x: float) -> float:
        """The level of the band's ends at ``x``."""
        (x0, y0), (x1, y1) = self.ends
        return lerp(y0, y1, (x - x0) / (x1 - x0))

    def ring(self, phi: float, out: float = 0.0, up: float = 0.0):
        """The place on the screen at the angle ``phi`` from the eye."""
        r, t = self.r + out, math.radians(phi)
        x = self.cx + r * math.sin(t)
        return self.h.at(x, self.line(x) + self.near * r / self.r * math.cos(t) - up)

    def on(self, a: float, up: float, k: float = 1.0):
        """A place on the crown at the angle ``a`` round the head."""
        return self.ring(a + self.yaw, self.r * (k - 1), up * self.tall)

    def sees(self, a: float) -> float:
        return math.cos(math.radians(a + self.yaw))

    def q(self, u: float, v: float):
        """As ``hair.on_band``: along the band, and up from it."""
        x = self.cx + u * self.r
        return self.h.at(x, self.line(x) + v * self.tall)

    # The crown.

    def shift(self, up: float) -> float:
        s, st = self.solid, self.st
        back = s.back(up) if callable(s.back) else s.back * up
        return -back * st.view.s + s.left * up * st.view.c

    def edge_of(self, s: int, up: float, k: float):
        """One side of the outline of the crown."""
        lift = up * (1 + self.solid.rise * math.cos(math.radians(s * 90 - self.yaw))) * self.tall
        x = self.cx + s * self.r * k
        y = self.line(x) - lift
        # The skull is in it, at each height.
        skull = self.h.skull_edge(y)
        if skull and up > 0:
            x = s * max(s * x, s * skull[(s + 1) // 2] + .030)
        # The crown stands square on its band, also when the band is not level.
        return self.h.at(x + self.lean * lift + self.shift(up), y)

    def width(self, up: float) -> float:
        crown = self.solid.crown
        for (u0, k0), (u1, k1) in zip(crown, crown[1:]):
            if up <= u1:
                return lerp(k0, k1, (up - u0) / max(1e-6, u1 - u0))
        return crown[-1][1]

    def belt(self, up: float, n: int = 12):
        """The near half of the ring of the crown at a height."""
        k = self.width(up)
        dx = self.shift(up) * self.h.hh
        out = []
        for i in range(n + 1):
            phi = -90 + 180 * i / n
            lift = up * (1 + self.solid.rise * math.cos(math.radians(phi - self.yaw)))
            x, y = self.ring(phi, self.r * (k - 1), lift * self.tall)
            out.append((x + dx, y))
        return out

    def crown(self) -> str:
        s = self.solid
        left = [self.edge_of(-1, up, k) for up, k in s.crown]
        right = [self.edge_of(1, up, k) for up, k in s.crown]
        base = path(self.belt(0.0)[::-1])
        if s.flat:
            a, b = left[-1], right[-1]
            disc = PITCH * self.r * self.h.hh * .8
            top = path(left) + f" Q {(a[0] + b[0]) / 2},{(a[1] + b[1]) / 2 - disc * 1.6} {b[0]},{b[1]} L " + path(right[::-1])[2:]
        else:
            top = path([*left, *right[::-1]])
        return top + " L " + base[2:] + " Z"

    def strap(self, p, low: float, high: float, tone, ink=IN) -> None:
        """A strip round the crown from ``low`` to ``high``."""
        a, b = self.belt(low), self.belt(high)
        p.shape(path(a) + " L " + path(b[::-1])[2:] + " Z", tone, ink, 0, 0)

    # The brim.

    def edge(self, phis, brim: Brim, inset: float = 0.0):
        pts = []
        for phi in phis:
            out, up = brim.at(phi - self.yaw)
            pts.append(self.ring(phi, out - (inset if out > .06 else 0), up * self.h.HAT_TALL - inset * (1 if up > .12 else 0)))
        return pts

    def brim_near(self, p, tone, accent) -> None:
        b = self.solid.brim
        if b.reach < 180:
            return self._peak(p, tone)
        phis = [-90 + 7.5 * i for i in range(25)]
        d = path(self.edge(phis, b)) + " L " + path([self.ring(phi, -.012, .012) for phi in reversed(phis)])[2:] + " Z"
        p.shape(d, mix(tone, INK, b.dark), OUT, (-self.h.hh * .07, 0), 0)
        self._braid(p, phis, accent)

    def brim_far(self, p, tone, accent) -> None:
        b = self.solid.brim
        phis = [90 + 7.5 * i for i in range(25)]
        p.shape(path(self.edge(phis, b)) + " Z", mix(tone, INK, .34 + b.dark * .5), OUT, 0, 0)
        self._braid(p, phis, accent)

    def _braid(self, p, phis, accent) -> None:
        b, hh = self.solid.brim, self.h.hh
        if not b.braid:
            return
        line = path(self.edge(phis, b, .024))
        p.line(line, hh * b.braid + RIM * .8)
        p.line(line, hh * b.braid, accent)

    def _peak(self, p, tone) -> None:
        """A peak over the brow. Only its part that faces the eye shows."""
        b = self.solid.brim
        phis = [a + self.yaw for a in (-b.reach + 2 * b.reach * i / 20 for i in range(21))]
        phis = [phi for phi in phis if -100 <= phi <= 100]
        if len(phis) < 4:
            return
        outer = []
        for phi in phis:
            a = phi - self.yaw
            grow = max(0.0, math.cos(math.pi / 2 * a / b.reach)) ** .55
            out, up = b.at(a)
            outer.append(self.ring(phi, out * grow, up * grow))
        inner = [self.ring(phi, -.01, .004) for phi in reversed(phis)]
        p.shape(path(outer) + " L " + path(inner)[2:] + " Z", mix(tone, INK, b.dark), OUT * .9, 0, 0)


def ends_of(st, h, stand: float):
    """The two ends of the band on this head: over its outline and its hair."""
    if h.hat_seat():
        return h.hat_seat()
    mid, tilt = (BAND[0] + BAND[1]) / 2, (BAND[0] - BAND[1]) / 2
    x, y = h.crown_at()
    out = []
    for s in (-1, 1):
        a = math.radians(s * 90 - h.yaw)
        level = mid - tilt * math.cos(a) - h.HAT_UP
        # There is no hair in front of the brow.
        room = EASE + .62 * stand * min(1.0, 1 - math.cos(a))
        out.append((h.skull_edge(level)[(s + 1) // 2] + s * room + x, level + y))
    return tuple(out)


def draw(st, h, piece, ends, tone, accent) -> None:
    solid = piece.solid
    tone, accent = piece.tones or (tone, accent)
    f = Fit(st, h, solid, ends)

    def crown(p):
        p.shape(f.crown(), tone, OUT, (-h.hh * .11, 0), LIT, (lambda: solid.marks(p, f, tone, accent)) if solid.marks else None)
        if solid.over:
            solid.over(p, f, tone, accent)
    z = 57.0 if not h.hat_seat() else 57.4
    if solid.brim and solid.brim.reach >= 180:
        # Behind the head, its hair and what hangs from it.
        st.part("hat_behind", "head", 2.6, lambda p: f.brim_far(p, tone, accent))
    st.part("hat", "head", z, crown)
    if solid.brim:
        # The ears of an animal come out between the crown and the brim.
        st.part("hat_brim", "head", z + .95, lambda p: f.brim_near(p, tone, accent))


def hat(name: str, crown, brim: Optional[Brim] = None, over=None, marks=None, **how) -> None:
    add("hat", name, band=BAND, solid=Solid(tuple(crown), brim, marks=marks, over=over, **how))


# What is on a hat.

def ribbon(low, high, dark=None):
    def draw_(p, f, tone, accent):
        f.strap(p, low, high, accent if dark is None else mix(tone, INK, dark))
    return draw_


def _seams(*angles, top=.36):
    def draw_(p, f, tone, accent):
        for a in angles:
            if f.sees(a) > .1:
                p.line(path([f.on(a, up, f.width(up)) for up in (.02, .12, .22, .30, top)]), FINE, mix(tone, INK, .42))
    return draw_


def _button(p, f, tone, accent):
    x, y = f.h.at(f.cx + f.shift(f.solid.crown[-1][0]), f.line(f.cx) - f.solid.crown[-1][0] * f.tall - .012)
    p.shape(oval(x, y, f.h.hh * .042, f.h.hh * .026), mix(tone, INK, .42), IN, 0, 0)


hat("brimmed", ((0, .99), (.20, .97), (.34, .84), (.42, .60), (.445, .30)), Brim(.30, lambda a: .055 * side(a)), over=ribbon(.035, .125),
    marks=lambda p, f, tone, accent: [p.line(path([f.on(a, .42, .52), f.on(a, .33, .62), f.on(a * 1.1, .24, .90)]), FINE * 1.3, mix(tone, INK, .42)) for a in (-26, 26) if f.sees(a) > .1])
hat("campaign", ((0, 1.0), (.20, .99), (.36, .78), (.47, .46), (.52, .18)), Brim(.36, .0), over=ribbon(.035, .105, .5),
    marks=lambda p, f, tone, accent: [p.shape(path([f.on(a, .44, .30), f.on(a - 9, .30, .80), f.on(a, .17, .99), f.on(a + 9, .30, .80)], True), mix(tone, INK, .22), FINE, 0, 0) for a in (-35, 35, 145, -145) if f.sees(a) > .25])
hat("bowler", ((0, 1.01), (.17, 1.04), (.31, .90), (.40, .64), (.445, .30)), Brim(.165, lambda a: .015 + .075 * side(a)), over=ribbon(.03, .115, .45))


def _shine(p, f, tone, accent):
    p.line(path([f.edge_of(1, up, f.width(up) * .62) for up in (.54, .36, .20)]), IN * 1.6, mix(tone, (255, 255, 255), .45))


hat("top_hat", ((0, .97), (.30, .93), (.62, 1.07)), Brim(.20, lambda a: .01 + .085 * side(a)), over=ribbon(.035, .150), marks=_shine, flat=True)


def _rivets(p, f, tone, accent):
    x, y = f.edge_of(-1, .30, f.width(.30) * .62)
    p.line(f"M {x},{y} q {-f.h.hh * .08},{f.h.hh * .04} {-f.h.hh * .10},{f.h.hh * .12}", IN * 1.4, (255, 255, 255), .75)
    _seams(0, top=.40)(p, f, tone, accent)


hat("kettle_helm", ((0, 1.0), (.15, 1.02), (.29, .90), (.39, .64), (.435, .30)), Brim(.22, -.045), marks=_rivets)
hat("cap", ((0, 1.0), (.14, 1.04), (.27, .92), (.36, .66), (.405, .30)), Brim(.32, -.022, 62, .22), marks=_seams(-60, 0, 60, 120, -120, 180, top=.40), over=_button)
hat("flat_cap", ((0, 1.0), (.07, 1.10), (.19, 1.09), (.29, .80), (.345, .36)), Brim(.17, -.022, 58, .42), rise=-.16, marks=_seams(-50, 0, 50, 130, -130, 180, top=.31))


def _officer(p, f, tone, accent):
    f.strap(p, 0, .115, mix(tone, INK, .50))
    a = f.belt(.022)
    p.line(path(a), IN, accent)
    if f.sees(0) > .2:
        x, y = f.on(0, .215, 1.16)
        p.shape(oval(x, y, f.h.hh * .062 * max(.5, f.sees(0)), f.h.hh * .068), accent, IN * .9, 0, 0)


OFFICER, OFFICERS_PEAK = ((0, 1.0), (.115, 1.0), (.20, 1.27), (.29, 1.20), (.36, .62)), Brim(.22, -.045, 64, .62)
hat("peaked_cap", OFFICER, OFFICERS_PEAK, rise=.16, over=_officer)


def _ribs(p, f, tone, accent):
    f.strap(p, 0, .125, tone, OUT * .9)
    for phi in range(-75, 90, 25):
        a, b = f.ring(phi, .012, .112 * f.tall), f.ring(phi, .012, .016)
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", FINE, mix(tone, INK, .42))


hat("beanie", ((0, 1.02), (.125, 1.04), (.26, .98), (.37, .74), (.435, .34)), over=_ribs, back=.12)


def _stem(p, f, tone, accent):
    f.strap(p, 0, .062, mix(tone, INK, .42))
    up = f.solid.crown[-1][0]
    x, y = f.h.at(f.cx + f.shift(up), f.line(f.cx) - up * f.tall)
    p.line(f"M {x},{y} q {-f.h.hh * .02},{-f.h.hh * .06} {f.h.hh * .03},{-f.h.hh * .09}", IN * 1.6)


hat("beret", ((0, 1.0), (.05, 1.13), (.17, 1.21), (.30, 1.00), (.385, .46)), over=_stem, back=.55, left=-.55)
hat("toque", ((0, 1.0), (.16, 1.0), (.30, 1.22), (.50, 1.20), (.62, .84), (.67, .40)), over=lambda p, f, tone, accent: (f.strap(p, 0, .17, tone, OUT * .9), p.line(path(f.belt(.045)), f.h.hh * .05, accent)),
    marks=_seams(-60, -20, 20, 60, 100, -100, 140, -140, 180, top=.52), back=.16)


def _hard(p, f, tone, accent):
    for a in (-32, 0, 32, 148, 180, -148):
        if f.sees(a) > .15:
            d = path([f.on(a, up, f.width(up)) for up in (.05, .16, .29, .40)])
            p.line(d, f.h.hh * .05 + RIM, mix(tone, INK, .40), .8)
            p.line(d, f.h.hh * .05, mix(tone, (255, 250, 234), .25))


for _name in ("helmet", "hard_hat"):
    hat(_name, ((0, 1.04), (.15, 1.07), (.29, .92), (.39, .64), (.435, .30)), Brim(.17, -.022, 66), marks=_hard,
        over=lambda p, f, tone, accent: (p.line(path(f.belt(.0)), f.h.hh * .062 + RIM), p.line(path(f.belt(.0)), f.h.hh * .062, tone)))


def _folds(p, f, tone, accent):
    for up in (.36, .60):
        k = f.width(up)
        p.line(path([(x, y) for x, y in f.belt(up)[2:9]]), FINE * 1.1, mix(tone, INK, .42))


def _own(tone, solid: Solid) -> Piece:
    """A hat of gear. It can have its own two colours."""
    return Piece("hat", "gear", None, dict(band=BAND, solid=solid, tones=tone))


#: A tall cone whose tip has given up, a band and a wide brim that is not level.
WIZARD = _own(((72, 78, 176), (232, 188, 74)), Solid(((0, .97), (.24, .80), (.50, .52), (.74, .32), (.92, .18), (1.02, .05)),
              Brim(.36, lambda a: .03 + .045 * math.sin(math.radians(a * 2 + 40))), back=lambda up: 1.5 * max(0.0, up - .52) ** 1.6, left=-.16, marks=_folds, over=ribbon(.035, .135)))
#: A tall cap of felt whose tip falls back, with a rolled edge.
GNOME = _own(None, Solid(((0, 1.04), (.22, 1.0), (.46, .74), (.70, .44), (.90, .20), (.98, .05)), back=lambda up: 2.1 * max(0.0, up - .45) ** 1.5, left=-.18, marks=_folds,
             over=lambda p, f, tone, accent: f.strap(p, 0, .125, mix(tone, INK, .16), OUT * .85)))


__all__ = ["BAND", "Brim", "Fit", "Solid", "corner", "draw", "ends_of", "hat", "ribbon", "side"]
