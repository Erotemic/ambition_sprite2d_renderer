"""The heads of the animals.

An animal has a person's body, and its head is a ``Beast``: the skull that a
person has (so each hat, each pair of glasses and each expression fits it),
with a muzzle or a beak, ears and a nose of its own. They are places in the
space of the head, so there is one head and the views are of it (``solid``).

A species states its forms and draws what only it has. ``BEASTS`` has them all.
"""

from __future__ import annotations

import math
from typing import Dict, List, Type

from ...authoring.toon_pen import box, oval, path, poly
from ..species import ALBINO
from ..face import NEUTRAL
from .head import Head, faces, skin_of
from .solid import both, cone, outline, thin
from .stage import FINE, IN, INK, LIT, OUT, Stage, lerp, mix, rgb, vivid

CREAM, PINK, MAW, TONGUE, TOOTH = (255, 247, 230), (236, 150, 150), (78, 18, 38), (226, 92, 100), (255, 252, 240)


class Beast(Head):
    EYE_FORM = "round"
    IRIS_SIZE = 1.06
    #: How wide the shade on its side is.
    SIDE = .11
    #: Whether it has eyes and a mouth. A lamp has none.
    FACE = True

    def iris(self):
        """Where the white of the eye has a colour, that is the iris."""
        return mix(self.EYE_TONE, INK, .30) if self.EYE_TONE != Head.EYE_TONE else super().iris()

    #: The eye: the angle round the head, its place (out, front, down), its size.
    EYE = (25.0, None, 1.0)
    #: The mouth: how wide it is, where its front is, how far back it goes,
    #: its height, and how far its corner is over that.
    MOUTH = (.17, .66, .34, .82, .06)
    #: Tufts of the coat, on the cheeks and the nape: (out, front, down).
    TICKS: tuple = ()
    #: The nose: (front, down, half width, half height).
    NOSE = (.72, .60, .075, .055)
    #: The colour of the muzzle, as a part of the way to cream.
    PALE = .5
    SOFT = .07
    BEHIND = .14
    #: How wide a hat is on this skull, as a part of a person's.
    HAT = 1.0
    #: A line from the nose down to the lip.
    PHILTRUM = True
    #: Whether it has a haircut, that its ears come out through.
    COMBED = False

    def __init__(self, st: Stage):
        super().__init__(st)
        self.spec = st.spec.head
        self.fur = skin_of(st)
        self.mark = vivid(st.spec.palette.hair, 1.12)
        self.pale = mix(self.fur, CREAM, self.PALE)
        self.reach = self.spec.muzzle
        self.hatted = st.spec.outfit.hat != "none"
        self._forms = self.skull() + self.snout()
        if not self.hatted:
            self._forms += [self.stalk(ear, s) for ear in self.horns_up() for s in (-1, 1)]
        # From behind, only the end of a muzzle shows, and its corner is soft.
        self.whole = self.round(self._forms, self.SOFT if st.front else self.BEHIND)

    # The forms, in head heights.

    def skull(self) -> List[list]:
        return [[(0, -.06, .42, .42)], cone((0, -.05, .55, .37), (0, .02, .74, .24), 5)]

    def snout(self) -> List[list]:
        return []

    def ears(self) -> List[list]:
        """The outline of a left ear that hangs: from its base down its front
        (and inner) edge, and back along its outer edge."""
        return []

    def horns_up(self) -> List[list]:
        """A left ear that stands up: balls from its base to its tip. It is a
        part of the skull, so it has no line at its base."""
        return []

    def stalk(self, ear, s, wide=1.0, forward=0.0):
        balls = [(s * l, z + forward, v, rad * wide) for l, z, v, rad in ear]
        return [q for a, b in zip(balls, balls[1:]) for q in cone(a, b, 7)]

    # Places.

    def depth(self, l: float, z: float) -> float:
        """How far to the eye of the person who looks this place is."""
        return z * self.c - l * self.s

    def put(self, l: float, z: float, v: float):
        return self.at(self.turned(l, z), v)

    def round(self, forms, soft=None, every=.05):
        """The outline of forms in this view, on the screen (cm)."""
        discs = [[(self.turned(l, z), v, r) for l, z, v, r in form] for form in forms]
        return path([self.at(*q) for q in thin(outline(discs, self.SOFT if soft is None else soft), every)], True)

    def eye(self, s: int):
        a, place, size = self.EYE
        a *= s * self.st.spec.face.eye_spacing
        if place is None:
            return a, *self.on(a, .475, -.04), size
        l, z, v = place
        return a, *self.put(s * l, z, v), size

    def edge(self, y: float):
        a, b = super().edge(y)
        mid = -.04 * self.s
        return mid + (a - mid) * self.HAT, mid + (b - mid) * self.HAT

    def discs(self):
        return [(self.turned(l, z), v, r) for form in self.skull() for l, z, v, r in form]

    def skull_edge(self, y: float):
        cut = [(x, math.sqrt(r * r - (y - v) ** 2)) for x, v, r in self.discs() if abs(y - v) < r]
        return (min(x - w for x, w in cut), max(x + w for x, w in cut)) if cut else None

    def skull_top(self) -> float:
        return min(v - r for _x, v, r in self.discs())

    def brow(self, alpha: float, v: float):
        if self.EYE[1] is None:
            return self.on(alpha, v, .012)
        s = 1 if alpha > 0 else -1
        _a, x, y, size = self.eye(s)
        wide = size * lerp(.6, 1.0, self.seen(s * self.EYE[0]))
        return x + s * (abs(alpha) - 27) / 18 * self.hh * .085 * wide, y + (v - .475) * self.hh * (.5 + .5 * size)

    # The drawing.

    def paint(self) -> None:
        st, hh = self.st, self.hh
        for ear in self.ears():
            for s in (1, -1):
                l, z = (sum(q[i] for q in ear) / len(ear) for i in (0, 1))
                near = self.depth(s * l, z - .10) > (-.25 if st.back else 0)
                xs = [self.turned(s * q[0], q[1]) for q in ear]
                if st.back and (not near or max(xs) - min(xs) < .20):
                    continue  # it is behind the head
                # An ear that hangs is over the arm of a pair of glasses.
                st.part(f"ear_{'left' if s > 0 else 'right'}", "head", 55.2 if near else 49.4, lambda p, s=s, ear=ear: self.ear(p, s, ear))
        if self.hatted or self.COMBED:
            # They come out through the hat, or through the hair.
            for ear in self.horns_up():
                for s in (1, -1):
                    st.part(f"ear_{'left' if s > 0 else 'right'}", "head", 58.0 - .1 * (self.depth(s, 0) < 0), lambda p, s=s, ear=ear: self.upright(p, s, ear))
        st.part("head", "head", 50.0, lambda p: p.shape(self.whole, self.fur, OUT, (-hh * self.SIDE, 0), LIT, lambda: self.marks(p)))
        if st.front:
            self.front()

    def ear(self, p, s, ear) -> None:
        pts = [(self.turned(s * l, z), v) for l, z, v in ear]
        xs = [x for x, _v in pts]
        mid, wide = (min(xs) + max(xs)) / 2, max(xs) - min(xs)
        # An ear is a flap with a thickness, so edge on it is not a line.
        k = max(1.0, .20 / max(wide, 1e-3))
        pts = [self.at(mid + (x - mid) * k, v) for x, v in pts]
        p.shape(path(pts, True), self.ear_tone(), OUT * .9, (-1.6, 0), LIT)

    def upright(self, p, s, ear) -> None:
        draw = lambda: p.shape(self.round([self.stalk(ear, s)], 0, .04), self.ear_tone(), OUT * .9, (-1.6, 0), LIT, lambda: self.hollow(p, s, ear))
        if not self.hatted:
            return draw()
        # It comes up out of a slot in the hat: the near lip is over its base.
        l, z, v, r = ear[0]
        x, y = self.put(s * l, z, v)
        w, t = r * self.hh * lerp(1.0, .80, self.st.turn) + 1.6, r * self.hh * .30
        p.fill(oval(x, y, w, t), INK)
        lip = f"L {x - w},{y} A {w} {t} 0 0 0 {x + w},{y}"
        far = 3 * self.hh
        p.within(f"M {x - far},{y - far} L {x - far},{y} {lip} L {x + far},{y} L {x + far},{y - far} Z", draw)
        p.line(f"M {x - w},{y} A {w} {t} 0 0 0 {x + w},{y}", OUT * .8)

    def hollow(self, p, s, ear) -> None:
        """The inside of an ear, that is open to the front."""
        inner = self.inner_ear()
        if inner and self.st.front:
            p.fill(self.round([self.stalk([(l, z, lerp(ear[-1][2], v, .82), rad * (.55 if i else .34)) for i, (l, z, v, rad) in enumerate(ear)], s, 1.0, .045)], 0, .04), inner)

    def ear_tone(self):
        return self.fur

    def inner_ear(self):
        return None

    def marks(self, p) -> None:
        """What is on the coat. It is cut by the outline of the head."""
        if not self.hatted and not self.COMBED:
            for ear in self.horns_up():
                for s in (-1, 1):
                    self.hollow(p, s, ear)
        for l, z, v in self.TICKS:
            for s in (-1, 1) if l else (0,):
                if self.depth(s * l, z) > .08:
                    x, y = self.put(s * l, z, v)
                    w = self.hh * .042
                    way = 0 if not l or self.st.turn < .1 else (-1 if self.st.front else 1)
                    p.line(f"M {x - w},{y - w * .3} L {x + way * w * .5},{y + w} L {x + w},{y - w * .3}", FINE, mix(self.fur, INK, .38))
        if self.st.front and self.snout():
            self.muzzle_patch(p)

    def muzzle_patch(self, p) -> None:
        forms = self.snout()
        d = self.round(forms, .04)
        p.fill(d, self.pale)

    def front(self) -> None:
        self.st.part("nose", "head", 55.0, self.nose_pad)

    def nose_pad(self, p) -> None:
        z, v, w, t = self.NOSE
        z = .30 + (z - .30) * self.reach
        if self.depth(0, 1) < -.1:
            return
        x, y = self.put(0, z, v)
        hh = self.hh
        w = w * hh * lerp(1.0, .78, self.st.turn)
        p.shape(path([(x - w, y - t * hh * .5), (x, y - t * hh * .95), (x + w, y - t * hh * .5), (x + w * .72, y + t * hh * .5), (x, y + t * hh), (x - w * .72, y + t * hh * .5)], True), self.nose_tone(), IN * .8, 0, 0)
        p.fill(oval(x - w * .25, y - t * hh * .45, w * .30, t * hh * .20), (255, 255, 255), .7)

    def nose_tone(self):
        return (58, 34, 48)

    # The mouth. It is a line round the front of the muzzle.

    def lip(self, t: float, e):
        """The place on the lip at ``t``: 0 is the front, 1 the left corner.
        With it, how much it is to the eye."""
        w, front, back, v, rise = self.MOUTH
        front = .30 + (front - .30) * self.reach
        w *= self.st.spec.face.mouth_width ** .5 * (1 + .3 * e.wide)
        a, s = abs(t), 1 if t >= 0 else -1
        bend = .42
        if a < bend:
            phi = a / bend * math.pi / 2
            l, z, n = w * math.sin(phi), front - w + w * math.cos(phi), (math.sin(phi), math.cos(phi))
        else:
            l, z, n = w, lerp(front - w, back, (a - bend) / (1 - bend)), (1.0, 0.0)
        # The lips of an animal hang on each side of the middle.
        sag = .030 * math.sin(math.pi * min(1.0, a / .62))
        v += sag - rise * a ** 2 - e.smile * .045 * a ** 2 - (e.skew * .03 * a if s > 0 else 0)
        return s * l, z, v, n[1] * self.c - s * n[0] * self.s

    def lips(self, e, n: int = 14):
        pts = [(t, *self.lip(t, e)) for t in (i / n for i in range(-n, n + 1))]
        least = .16 if self.st.turn < .1 else -.12
        return [(t, *self.put(l, z, v)) for t, l, z, v, see in pts if see > least]

    def mouth(self, p, e, skin, line) -> None:
        hh, gap = self.hh, e.open * self.hh * .24
        up = self.lips(e)
        top = [(x, y) for _t, x, y in up]
        z, v, _w, t = self.NOSE
        if self.PHILTRUM and self.st.turn < .9:
            # From the nose to the lip.
            a = self.put(0, .30 + (z - .30) * self.reach, v + t)
            b = min(up, key=lambda q: abs(q[0]))
            p.line(f"M {a[0]},{a[1]} L {b[1]},{b[2]}", IN * .8)
        if gap < hh * .012:
            p.line(path(top), IN * 1.2)
            self.teeth(p, up, 0)
            return
        # The far side of the jaw goes out of sight round the muzzle.
        turn = {len(up) - 1: .30, len(up) - 2: .72, len(up) - 3: .92} if self.st.turn > .1 else {}
        ease = [(1 - abs(t)) ** .7 * turn.get(i, 1.0) for i, (t, _x, _y) in enumerate(up)]
        low = [(x - gap * .30 * self.s * q, y + gap * q) for (t, x, y), q in zip(up, ease)]
        jaw = [(x - (hh * .02 if i in turn else 0), y + hh * .115 * q) for i, ((x, y), q) in enumerate(zip(low, ease))]
        p.shape(path(top) + " L " + path(jaw[::-1])[2:] + " Z", self.pale, OUT * .8, (-2.0, 0), 0)
        d = path(top) + " L " + path(low[::-1])[2:] + " Z"
        mid = low[len(low) // 2]
        p.shape(d, MAW, FINE, 0, 0, lambda: p.fill(oval(mid[0] - hh * .05 * self.s, mid[1] + gap * .22, hh * .085, gap * .40), TONGUE) if gap > hh * .05 else None)
        self.teeth(p, up, gap)

    def teeth(self, p, up, gap) -> None:
        pass

    def whiskers(self, p, z, v, long=.30) -> None:
        for s in (-1, 1):
            if self.depth(s, .35) < -.05:
                continue
            for i in (-1, 0, 1):
                a, b = self.put(s * .14, z - .03, v + i * .035), self.put(s * (.13 + long), z - .32, v + i * .085 - .02)
                p.line(f"M {a[0]},{a[1]} Q {lerp(a[0], b[0], .5)},{lerp(a[1], b[1], .5) - self.hh * .02} {b[0]},{b[1]}", FINE * .8, None, .85)


FUR = ((.36, -.06, .60), (.34, -.10, .74), (.14, -.46, .50), (.14, -.44, .74), (0, -.47, .62))


class Dog(Beast):
    TICKS = FUR
    MOUTH = (.17, .74, .22, .80, .07)
    NOSE = (.74, .615, .085, .06)

    def snout(self):
        r = self.reach
        # The flews of a hound hang under its jaw.
        flews = self.spec.flews if self.spec.flews > .4 else 0
        out = [cone((0, .16, .70, .215), (0, .30 + .30 * r, .72, .155)), cone((0, .16, .82, .13), (0, .30 + .22 * r, .845, .085))]
        if flews:
            out += [cone((s * .09, .20, .84, .14), (s * .10, .34 + .14 * r, .84 + .11 * flews, .10 + .05 * flews), 6) for s in (-1, 1)]
        return out

    def ears(self):
        k = self.spec.ear_length
        if self.spec.ears == "pointed":
            return []
        d = lambda v: .14 + (v - .14) * k
        return [[(.27, .06, .10), (.37, .13, d(.30)), (.38, .13, d(.56)), (.44, .04, d(.74)), (.56, -.10, d(.68)), (.60, -.18, d(.42)), (.46, -.18, .12)]]

    def horns_up(self):
        k = self.spec.ear_length
        return [[(.225, -.05, .12, .14), (.295, -.05, -.06, .095), (.35, -.03, -.25 * k, .016)]] if self.spec.ears == "pointed" else []

    def ear_tone(self):
        return self.fur if self.spec.ears == "pointed" else mix(self.fur, INK, .24)

    def inner_ear(self):
        return mix(self.fur, PINK, .55) if self.spec.ears == "pointed" else None

    def marks(self, p):
        kind = self.spec.marking
        if kind == "saddle":
            # A dark cap, from the brow to the nape.
            p.fill(self.round([cone((0, .16, .06, .24), (0, -.24, .20, .36)), cone((0, -.24, .20, .36), (0, -.44, .80, .26))], .1), self.mark)
        if not self.st.front:
            super().marks(p)
            return
        if kind == "mask":
            self.pale = mix(self.mark, self.fur, .14)
            p.fill(self.round([[(0, .30, .66, .26)], cone((0, .2, .7, .24), (0, .6, .74, .2))], .1), self.pale)
        elif kind == "blaze":
            p.fill(self.round([cone((0, .30, .10, .045), (0, .33, .50, .075)), [(0, .30, .68, .16)]], .12), self.mark)
            self.pale = self.mark
        super().marks(p)


class Bear(Beast):
    """A broad low skull with heavy cheeks, small round ears set wide, and a
    short thick muzzle with a large nose."""
    TICKS = ((.40, -.06, .66), (.36, -.12, .80), (.14, -.46, .56), (.14, -.44, .78), (0, -.47, .66))
    EYE = (26.0, (.185, .275, .445), .88)
    MOUTH = (.150, .60, .26, .825, .055)
    NOSE = (.60, .620, .108, .075)
    PALE = .42

    def skull(self):
        return [[(0, -.06, .41, .43)], both((.17, -.02, .63, .315)), cone((0, .10, .30, .28), (0, .20, .50, .24), 4)]

    def snout(self):
        r = self.reach
        return [cone((0, .20, .70, .215), (0, .30 + .16 * r, .695, .165)), cone((0, .16, .82, .17), (0, .28 + .14 * r, .835, .110))]

    def horns_up(self):
        k = self.spec.ear_size
        return [[(.315, -.08, .10, .125 * k), (.365, -.08, .015, .130 * k), (.385, -.08, -.030, .105 * k)]]

    def inner_ear(self):
        return mix(self.fur, (92, 48, 52), .45)


class Cat(Beast):
    TICKS = FUR
    EYE_TONE = (222, 236, 130)
    MOUTH = (.15, .435, .20, .775, .05)
    NOSE = (.44, .665, .052, .036)
    PALE = .55

    def snout(self):
        return [both((.085, .32, .745, .125))[:1] + both((.085, .32, .745, .125))[1:], [(0, .30, .845, .10)]]

    def skull(self):
        fluff = self.spec.cheek_fluff
        out = [[(0, -.06, .42, .42)], both((.13, -.02, .64, .30))]
        # The hair of the cheeks ends in two points.
        for s in (-1, 1):
            out += [cone((s * .33, -.05, .60, .09), (s * .49, -.13, .70, .012), 6), cone((s * .30, -.05, .72, .09), (s * .43, -.13, .845, .012), 6)]
        if fluff:
            out += [both((.34 + .10 * fluff, -.06, .74, .07)), both((.36 + .10 * fluff, -.08, .62, .07))]
        return out

    def horns_up(self):
        k = self.spec.ear_size
        return [[(.235, -.05, .10, .135), (.31, -.05, -.06 * k, .095), (.385, -.04, -.25 * k, .016)]]

    def inner_ear(self):
        return mix(self.fur, PINK, .62)

    def nose_tone(self):
        return (214, 104, 116)

    def marks(self, p):
        super().marks(p)
        if self.spec.stripes and self.st.front:
            dark = mix(self.fur, INK, .30 + .22 * self.spec.stripes)
            for l in (-.13, 0, .13):
                a, b = self.on(l * 180, .07), self.on(l * 130, .24)
                if self.seen(l * 180) > .2:
                    p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", self.hh * .042, dark)
            for s in (-1, 1):
                for v in (.60, .70):
                    if self.depth(s, .2) > 0:
                        a, b = self.put(s * .40, .02, v - .02), self.put(s * .27, .26, v + .01)
                        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", self.hh * .034, dark)

    def front(self):
        super().front()
        self.st.part("whiskers", "head", 54.9, lambda p: self.whiskers(p, .34, .745))


class Rabbit(Cat):
    EYE_TONE = Head.EYE_TONE
    MOUTH = (.13, .435, .20, .79, .04)
    TICKS = FUR

    def skull(self):
        return [[(0, -.06, .43, .41)], both((.15, .02, .68, .27))]

    def horns_up(self):
        # A lop ear bends over at its tip.
        k, lop = self.spec.ear_length, self.spec.ear_lop
        up = [(.15, -.07, .08, .080), (.175, -.07, -.12 * k, .110), (.20, -.07, -.40 * k, .122)]
        if lop > .2:
            return [[*up, (.24, -.06, -.58 * k, .115), (.36, -.03, -.62 * k, .095), (.45, 0, -.50 * k, .055), (.475, .01, -.40 * k, .022)]]
        return [[*up, (.21, -.07, -.62 * k, .095), (.23, -.07, -.78 * k, .035)]]

    def marks(self, p):
        Beast.marks(self, p)

    def teeth(self, p, up, gap):
        _t, x, y = min(up, key=lambda q: abs(q[0]))
        w, t = self.hh * .036, self.hh * .075
        for s in (-1, 1) if self.st.turn < .9 else (0,):
            p.shape(poly([(x + s * w - w * .95, y), (x + s * w + w * .95, y), (x + s * w + w * .8, y + t), (x + s * w - w * .8, y + t)]), TOOTH, FINE, 0, 0)


class Horse(Beast):
    EYE_FORM = "almond"
    EYE = (26.0, (.240, .20, .465), 1.26)
    TICKS = ((.27, -.02, .66), (.25, .06, .78))
    MOUTH = (.185, .535, .26, .985, .05)
    PHILTRUM = False
    PALE = .30

    def skull(self):
        # Wide between the eyes and deep in the cheek: a narrow one is a wedge.
        return [[(0, -.08, .36, .39)], both((.10, .02, .50, .335)), both((.075, .10, .70, .25))]

    def snout(self):
        k = self.spec.face_length
        return [*(cone((s * .055, .16, .62, .24), (s * .060, .16 + .24 * self.reach, .66 + .24 * k, .205)) for s in (-1, 1)), cone((0, .16, .84, .14), (0, .36, .82 + .22 * k, .13))]

    def horns_up(self):
        return [[(.16, -.05, .10, .075), (.195, -.04, -.06, .078), (.215, -.02, -.17, .050), (.22, -.01, -.27, .014)]]

    def inner_ear(self):
        return mix(self.fur, INK, .35)

    def muzzle_patch(self, p):
        k = .66 + .24 * self.spec.face_length
        p.fill(self.round([cone((s * .06, .30, k - .02, .21), (s * .06, .46, k + .08, .21)) for s in (-1, 1)], .06), self.pale)
        if self.st.turn < .1:
            for s in (-1, 1):
                a, b, c = self.put(s * .335, .2, .56), self.put(s * .275, .3, .74), self.put(s * .262, .4, .88)
                p.line(path([a, b, c]), FINE * 1.1, mix(self.fur, INK, .55))
        if self.spec.face_mark in ("star", "blaze", "stripe"):
            low, wide = {"star": (.30, .055), "stripe": (.72, .045), "blaze": (.70, .085)}[self.spec.face_mark]
            p.fill(self.round([cone((0, .27, .24, wide), (0, .30 + .2 * (low - .3), low, wide * .55))], .02), CREAM)

    def front(self):
        def nostrils(p):
            for s in (-1, 1):
                if self.depth(s * .6, 1) > .05:
                    x, y = self.put(s * .115, .555 if self.st.turn < .1 else .575, .645 + .21 * self.spec.face_length)
                    p.fill(oval(x, y, self.hh * .036 * lerp(1, .8, self.st.turn), self.hh * .042), mix(self.fur, INK, .75))
        self.st.part("nose", "head", 55.0, nostrils)
        self.st.part("forelock", "head", 56.0, lambda p: self.locks(p, [(0, .30, .02), (.02, .34, .16), (0, .33, .30), (-.05, .32, .15)], .055) if not self.hatted else None)

    def locks(self, p, places, r):
        p.shape(self.round([[(l, z, v, r * (1 if i % 2 else .8)) for i, (l, z, v) in enumerate(places)]], .06), self.mark, OUT * .85, (-1.4, 0), 0)

    def paint(self):
        # The mane is on the neck, behind the skull.
        mane = [(0, -.10, .02, .10), (0, -.28, .08, .12), (0, -.42, .24, .12), (0, -.48, .42, .12), (0, -.46, .60, .12), (0, -.42, .78, .11), (0, -.38, .94, .09)]
        d = self.round([[q] for q in mane], .05, .035)
        self.st.part("mane", "head", 49.0 if self.st.front else 52.0, lambda p: p.shape(d, self.mark, OUT, (-self.hh * .05, 0), LIT))
        super().paint()


class Ram(Beast):
    EYE = (27.0, (.215, .20, .48), .95)
    MOUTH = (.12, .56, .28, .90, .05)
    NOSE = (.565, .745, .075, .050)
    PALE = .16

    def skull(self):
        return [[(0, -.06, .40, .36)], cone((0, .0, .55, .29), (0, .12, .74, .20), 5)]

    def snout(self):
        return [cone((0, .16, .64, .20), (0, .20 + .20 * self.reach, .80, .155)), [(0, .30, .92, .09)]]

    def ears(self):
        return [[(.30, .0, .40), (.46, .04, .37), (.62, .02, .46), (.64, -.03, .54), (.48, -.06, .56), (.32, -.06, .50)]]

    def inner_ear(self):
        return mix(self.fur, PINK, .5)

    def paint(self):
        super().paint()
        st, hh, wool = self.st, self.hh, self.mark
        if st.spec.outfit.hat == "none":
            spots = [(0, .20, .10, .13), (0, -.05, .0, .15), (.18, .12, .10, .13), (-.18, .12, .10, .13), (.28, -.05, .12, .14), (-.28, -.05, .12, .14), (.14, -.28, .10, .15), (-.14, -.28, .10, .15)]
        else:
            spots = []
        spots += [(0, -.42, .32, .15), (.26, -.30, .36, .14), (-.26, -.30, .36, .14), (0, -.42, .54, .14), (.22, -.32, .60, .13), (-.22, -.32, .60, .13)]
        for name, z_, keep in (("wool_back", 49.2, lambda d: d <= 0), ("wool", 52.0, lambda d: d > 0)):
            mine = [q for q in spots if keep(self.depth(q[0], q[1]))]
            if mine:
                d = self.round([[q] for q in mine], .02, .035)
                st.part(name, "head", z_, lambda p, d=d: p.shape(d, wool, OUT, (-hh * .05, 0), LIT))
        for s in (-1, 1):
            if self.spec.horn_style != "none" and self.depth(s * .4, -.05) > -.25:
                st.part(f"horn_{'left' if s > 0 else 'right'}", "head", 56.5 if self.depth(s, 0) > -.1 else 49.6, lambda p, s=s: self.horn(p, s))

    def horn(self, p, s):
        k, hh = self.spec.horns, self.hh
        turns = [(i / 22) for i in range(23)]
        pts, wide = [], []
        for t in turns:
            a, r = math.radians(-70 - 400 * t), (.25 - .17 * t) * k
            pts.append(self.put(s * (.36 + .16 * t), -.10 + math.cos(a) * r, .36 + math.sin(a) * r))
            wide.append(hh * (.17 - .11 * t) * k)
        horn = (226, 200, 150)
        for grow, tone in ((OUT * 2, None), (0, horn)):
            for (a, b), w in zip(zip(pts, pts[1:]), wide):
                p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", w + grow, tone)
        for i in range(2, 21, 3):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            n = max(1e-6, math.hypot(x1 - x0, y1 - y0))
            nx, ny = -(y1 - y0) / n * wide[i] * .46, (x1 - x0) / n * wide[i] * .46
            p.line(f"M {x0 - nx},{y0 - ny} L {x0 + nx},{y0 + ny}", FINE, mix(horn, INK, .5))


class Bird(Beast):
    """A beak in the place of a muzzle, and its two halves are the mouth."""
    BEAK = ((.30, .60, .095), (.62, .70, .022))
    LOWER = ((.28, .70, .065), (.50, .735, .018))
    HORN = (226, 160, 70)
    PALE = .4

    def front(self):
        pass

    def half(self, ends, drop=0.0):
        (z0, v0, r0), (z1, v1, r1) = ends
        z1 = z0 + (z1 - z0) * self.reach
        return self.round([cone((0, z0, v0 + drop * .3, r0), (0, z1 - drop * .5, v1 + drop, r1), 12)], 0, .03)

    def mouth(self, p, e, skin, line):
        gap = e.open * .16
        if gap > .012:
            p.fill(self.half(((self.BEAK[0][0], .66, .06), (self.LOWER[1][0] - .06, .70 + gap * .5, .02))), MAW)
        p.shape(self.half(self.LOWER, gap), mix(self.HORN, INK, .16), OUT * .55, 0, 0)
        p.shape(self.half(self.BEAK), self.HORN, OUT * .60, (-1.0, .6), 0)
        self.on_beak(p)

    def on_beak(self, p):
        pass


class Pigeon(Bird):
    @property
    def EYE_TONE(self):
        return (255, 142, 58) if self.white else (255, 186, 104)

    EYE = (28.0, (.200, .21, .455), 1.12)
    BEAK = ((.27, .575, .110), (.49, .670, .036))
    LOWER = ((.27, .65, .062), (.42, .700, .026))

    def skull(self):
        return [[(0, -.06, .42, .40)], cone((0, -.06, .56, .33), (0, -.08, .92, .25), 5)]

    @property
    def white(self):
        """A white bird has a pink beak and a red-orange eye."""
        return sum(self.fur) > 660

    @property
    def HORN(self):
        return (232, 142, 132) if self.white else (150, 138, 146)

    def on_beak(self, p):
        k = self.spec.cere
        if k:
            p.shape(self.round([both((.036, .325, .500, .056 * k)), [(0, .375, .535, .040 * k)]], .03), (246, 240, 236), FINE * .8, 0, 0)

    def marks(self, p):
        # The feathers of the neck shine green, and purple under that. Each
        # row lies over the row below it.
        k = min(1.0, self.spec.sheen)
        if k:
            green, purple = mix(self.fur, (74, 158, 128), .75 * k), mix(self.fur, (140, 84, 160), .75 * k)
            rows = ((1.16, purple), (1.055, mix(purple, INK, .12)), (.955, mix(green, purple, .45)), (.86, green), (.77, self.fur))
            step = .15
            for i, (v, tone) in enumerate(rows):
                x0 = -.60 - (step / 2 if i % 2 else 0)
                (ax, ay), (_x, top) = self.at(x0, v), self.at(x0, rows[i + 1][0] if i + 1 < len(rows) else .62)
                w, h = self.hh * step, self.hh * .075
                edge = f"M {ax},{ay} " + " ".join(f"q {w / 2},{h * 1.6} {w},0" for _ in range(9))
                p.fill(f"{edge} L {ax + 9 * w},{top} L {ax},{top} Z", tone)
                p.line(edge, FINE * .8, mix(tone, INK, .42))
        if self.white and self.st.front:
            for s in (-1, 1):
                if self.depth(s * .3, .2) > .10:
                    x, y = self.put(s * .27, .20, .625)
                    p.fill(oval(x, y, self.hh * .075, self.hh * .048), (244, 160, 160), .6)


class Owl(Bird):
    EYE_TONE = (255, 214, 92)
    EYE = (27.0, (.195, .31, .46), 1.22)
    BEAK = ((.33, .57, .070), (.42, .735, .020))
    LOWER = ((.31, .64, .045), (.36, .735, .016))

    def skull(self):
        return [[(0, -.05, .42, .43)], cone((0, -.04, .58, .40), (0, -.02, .74, .335), 5)]

    def horns_up(self):
        return [[(.23, .0, .14, .14), (.33, .0, -.06, .07), (.41, .0, -.22, .014)]]

    def marks(self, p):
        if not self.st.front:
            for i in range(9):
                x, y = self.at((-.26 + .26 * (i % 3)), .30 + .17 * (i // 3))
                p.line(f"M {x - self.hh * .05},{y} q {self.hh * .05},{self.hh * .06} {self.hh * .10},0", FINE, mix(self.fur, INK, .4))
            return
        face = mix(self.mark, CREAM, .3)
        # A pale throat, and a dark line down between the eyes.
        p.fill(self.round([cone((0, .20, .86, .20), (0, .10, 1.02, .22))], 0), mix(self.fur, face, .55))
        for i in (-1, 0, 1):
            a = self.on(i * 16, .10 + .02 * abs(i))
            if self.seen(i * 16) > .2:
                p.line(f"M {a[0] - self.hh * .035},{a[1]} l {self.hh * .035},{self.hh * .05} l {self.hh * .035},{-self.hh * .05}", FINE, mix(self.fur, INK, .42))
        for s in (-1, 1):
            see = self.seen(s * 27)
            if see < .2:
                continue
            _a, x, y, _size = self.eye(s)
            r = self.hh * .255
            p.shape(oval(x + self.hh * .01 * s, y + self.hh * .02, r * lerp(.55, 1.0, see), r), face, FINE * 1.2, 0, 0)
            for i in range(14):
                a = math.tau * i / 14
                p.line(f"M {x + math.cos(a) * r * .70 * lerp(.55, 1, see)},{y + math.sin(a) * r * .70} L {x + math.cos(a) * r * .90 * lerp(.55, 1, see)},{y + self.hh * .01 + math.sin(a) * r * .90}", FINE * .8, mix(face, self.fur, .7))


class Alligator(Beast):
    """A long wedge with a flat top: the head is low, the jaw goes back past
    the eyes, and the eyes are two hooded domes on the top of it. It must not
    be a lizard (Jon, 2026-10-24) and it must not be a person with a snout
    (Jon, 2026-12-27)."""
    SIZE = 1.30
    #: The skull along its length: (front, top, bottom, half width).
    #: It dips behind the nose, and it has a jowl under the eyes.
    WEDGE = ((-.30, .50, 1.00, .29), (-.12, .455, 1.045, .335), (.10, .47, 1.05, .335), (.30, .55, 1.01, .285), (.50, .635, .975, .235), (.66, .645, .955, .225), (.76, .655, .945, .215))
    TIP = .76
    #: The eye: (out, front, down, half width, half height).
    DOME = (.195, .10, .455, .165, .150)
    eye_up = 3.1
    PHILTRUM = False
    PALE = .52
    SOFT = .03
    BEHIND = .03
    HAT = .80
    HAT_TALL = .72
    #: How far the brim of a hat goes down under its band.
    BRIMS = {"brimmed": .10, "helmet": .08, "hard_hat": .08}
    #: Where the wig sits: back, down, and its size.
    WIG = (-.13, .20, .80)
    IRIS = (238, 190, 62)

    def __init__(self, st):
        self.crown = st.fig.chin - st.fig.hh * self.SIZE
        super().__init__(st)
        self.hh = st.fig.hh * self.SIZE
        # From the front and the back the wedge is a box, so it has its own
        # outline there: narrow at the eyes, wide at the jowls, a round chin.
        self.ahead = st.turn < .1
        self.whole = self.round([both((.13, 0, .57, .150)), both((.205, 0, .80, .175)), [(l / 100, 0, .90, .145) for l in range(-10, 11, 4)]], .12) if self.ahead else self.round(self._forms)
        # In three-quarters the far eye is on the other side of the head.
        self.behind = 1 if st.front and .1 < st.turn < .9 else 0
        if st.spec.palette.skin.lower() == ALBINO:
            self.IRIS = (226, 84, 98)

    def at(self, x, y):
        return self.cx + x * self.hh, self.crown + y * self.hh

    def crown_at(self):
        return -.21 * self.s, .235

    def hat_seat(self):
        """A hat lies on the nape and on the two domes, and the eyes look out
        from under it: the top of this head is flat, so a hat that goes round
        it as round a person's has nothing under it at the back."""
        mid, long, wide = -.10 + .09 * abs(self.c * self.s), .285, .345
        reach = math.hypot(wide * self.c, long * self.s)
        x = self.turned(0, mid)
        nape, domes = .535, .300 - self.BRIMS.get(self.st.spec.outfit.hat, 0)
        if self.ahead:
            v = domes if self.st.front else nape
            return (x - reach, v), (x + reach, v)
        lean = (nape - domes) / 2 * abs(self.s)
        v = (nape + domes) / 2 - (.105 * self.c if self.st.front else -.04)
        way = 1 if self.turned(0, 1) > 0 else -1
        return (x - reach, v + way * lean), (x + reach, v - way * lean)

    def station(self, z):
        """(top, bottom, half width) of the wedge at ``z``."""
        z = .30 + (z - .30) / self.reach if z > .30 else z
        rows = self.WEDGE
        for a, b in zip(rows, rows[1:]):
            if z <= b[0]:
                t = max(0.0, (z - a[0]) / (b[0] - a[0]))
                return tuple(lerp(p, q, t) for p, q in zip(a[1:], b[1:]))
        return rows[-1][1:]

    def rail(self, part: float, z0=-.30, z1=.76, n=24):
        """The balls along the head from ``z0`` to ``z1``: at its top (0), at its
        jaw (1), or between them."""
        out = []
        for i in range(n):
            z = lerp(z0, z1, i / (n - 1))
            top, low, half = self.station(z)
            r = min(.13, (low - top) * .42)
            v = lerp(top + r, low - r, part)
            half *= self.spec.snout_width ** (.5 if z > .3 else 0)
            z = .30 + (z - .30) * self.reach if z > .30 else z
            out += [(l * (half - r), z, v, r) for l in (-1, -.5, 0, .5, 1)]
        return out

    def skull(self):
        return [[q for i in range(6) for q in self.rail(i / 5)]]

    def snout(self):
        return []

    # Its lip goes along the wedge, in waves, and curls up behind the eye.

    def lip(self, t, e):
        a, s = abs(t), 1 if t >= 0 else -1
        tip = .30 + (self.TIP - .30) * self.reach + .115
        half = self.station(.74)[2]
        bend = .20
        if a < bend:
            phi = a / bend * math.pi / 2
            l, z, n = half * math.sin(phi), tip - half + half * math.cos(phi), (math.sin(phi), math.cos(phi))
        else:
            z = lerp(tip - half, -.26, (a - bend) / (1 - bend))
            l, n = self.station(z)[2], (1.0, 0.0)
        # Down round the jowl and up behind the eye: a smile that it always has.
        v = .800 + .075 * math.sin(math.pi * min(1.0, a * 1.15)) - .150 * a ** 3 - e.smile * .035 * a ** 2 + .007 * math.sin(a * 23)

        return s * l, z, v, n[1] * self.c - s * n[0] * self.s

    def lips(self, e, n=26):
        return super().lips(e, n)

    def marks(self, p):
        # The jaw is pale, from a little under the lip.
        if self.st.front:
            under = [(x, y + self.hh * .035) for _t, x, y in self.lips(NEUTRAL)]
            way = -1 if under[0][0] < under[-1][0] else 1
            under = [(under[0][0] + way * self.hh * .10, under[0][1] + self.hh * .22), *under, (under[-1][0] - way * self.hh * .6, under[-1][1])]
            if self.ahead:
                under = [self.at(l, v) for l, v in ((-.6, .74), (-.33, .775), (0, .84), (.33, .775), (.6, .74))]
        else:
            # Behind the jaw the hide of the neck is green.
            way = 1 if self.turned(0, 1) > 0 else -1
            under = [self.at(way * l, v) for l, v in ((1.6, .80), (.62, .83), (.34, .90), (.22, 1.3))]
        if self.st.front or self.st.turn > .1:
            p.fill(path(under) + f" L {under[-1][0]},{self.at(0, 1.3)[1]} L {under[0][0]},{self.at(0, 1.3)[1]} Z", self.pale)
        dark = mix(self.fur, INK, .36)
        line = lambda pts: p.line(path([self.put(*q) for q in pts]), FINE, dark)
        if self.st.front and self.st.turn > .1:
            # The edge of the snout, from the eye to the nose.
            line([(-.24, .33, .60), (-.215, .42, .685), (-.21, .52, .72), (-.20, .62, .725)])
        if self.st.front:
            for i in range(5):
                z = .33 + .075 * i
                l = (-.08, .03)[i % 2]
                x, y = self.put(l, z, self.station(z)[0] + (.05 if self.st.turn > .1 else .02 + .03 * i))
                if self.st.turn > .1:
                    p.fill(oval(x, y, self.hh * .017, self.hh * .013), dark, .8)
        elif self.st.spec.hair.style != "nihongami":
            for l in (-.19, -.07, .07, .19):
                for v in (.60, .72, .84):
                    if self.depth(l * .5, -.4) > 0:
                        x, y = self.put(l, -.42, v)
                        w = self.hh * .042 * lerp(1.0, .6, self.st.turn)
                        p.shape(box(x - w, y - self.hh * .040, x + w, y + self.hh * .040, self.hh * .014), mix(self.fur, INK, .30), 0, 0, 0)

    # The eyes.

    def eye(self, s):
        l, z, v, _w, _t = self.DOME
        return s * 12.0, *self.put(s * l, z, v), 1.0

    def brow(self, alpha, v):
        x, y = self.eye(1 if alpha > 0 else -1)[1:3]
        out = 1 if alpha > 0 else -1
        return x + out * (abs(alpha) - 27) / 18 * self.hh * .10 * lerp(1, .8, self.st.turn), y - self.hh * (.098 + (.335 - v) * .4)

    def dome(self, p, s):
        w, t = (q * self.hh for q in self.DOME[3:])
        x, y = self.eye(s)[1:3]
        w *= lerp(1.0, .92, self.st.turn)
        over = f"M {x - w},{y + t * .55} C {x - w * 1.08},{y - t * .75} {x - w * .5},{y - t} {x},{y - t} C {x + w * .5},{y - t} {x + w * 1.08},{y - t * .75} {x + w},{y + t * .55}"
        # It grows out of the head: there is no line at its base.
        p.shape(f"{over} Q {x},{y + t * 1.15} {x - w},{y + t * .55} Z", self.fur, 0, (-1.4, 0), 0)
        p.line(over, OUT * .9)

    def opening(self, s, lid):
        """The part of the eye that the hood leaves open."""
        w, t = self.DOME[3] * self.hh * .68, self.DOME[4] * self.hh
        x, y = self.eye(s)[1:3]
        return x, y, w * lerp(1.0, .92, self.st.turn), y - t * .62 + t * .86 * lid, y + t * .46

    def eyes(self, p, e, skin, sides=(-1, 1)):
        hood = .16 if self.st.spec.face.brow == "heavy" else 0.0
        for s in sides:
            if self.st.turn > .9 and s > 0:
                continue
            x, y, w, top, low = self.opening(s, max(0.0, min(.9, e.lid * .8 + .4 * e.squint + hood)))
            side = lerp(top, low, .42)
            bow = top - (side - top) * .55
            lid = f"M {x - w},{side} Q {x},{bow} {x + w},{side}"
            d = f"{lid} C {x + w * .9},{low} {x + w * .4},{low} {x},{low} C {x - w * .4},{low} {x - w * .9},{low} {x - w},{side} Z"
            look = (e.gaze[0] * self.c + .30 * self.s) * w * .45

            def slit(look=look):
                h = (low - top) * .56
                cx, cy, r = x + look, (top + low) / 2 + (low - top) * .02 - e.gaze[1] * h * .2, w * .20 * e.pupil
                p.fill(path([(cx, cy - h), (cx + r, cy), (cx, cy + h), (cx - r, cy)], True), INK)
                p.fill(oval(cx - w * .34, lerp(top, low, .34), w * .13), (255, 255, 255))
            p.shape(d, self.IRIS, FINE, 0, 0, slit)
            p.line(lid, IN * 1.3)
            if self.st.fig.female:
                for o in ((-1,) if self.st.turn > .1 else (s,)):
                    for k in (0, 1):
                        p.line(f"M {x + o * w * (1 - .12 * k)},{side - k * w * .22} l {o * w * .36},{-w * (.16 + .20 * k)}", IN * .85)

    def blink(self, p, skin, sides=(-1, 1)):
        for s in sides:
            if self.st.turn > .9 and s > 0:
                continue
            x, _y, w, top, low = self.opening(s, 0)
            p.fill(box(x - w * 1.1, top - w * .12, x + w * 1.1, low + 1.0, w * .4), self.fur)
            p.line(f"M {x - w},{lerp(top, low, .55)} Q {x},{low + w * .22} {x + w},{lerp(top, low, .55)}", IN)

    def paint(self):
        st = self.st
        for s in (-1, 1):
            hidden = st.turn > .9 and s > 0
            if not hidden:
                far = self.behind == s or (st.back and (st.turn < .1 or s > 0))
                st.part(f"dome_{'left' if s > 0 else 'right'}", "head", 49.6 if far else 57.2, lambda p, s=s: self.dome(p, s))
        if self.hatted and st.front and st.turn < .9:
            # Between the domes one looks up into the hat.
            st.part("hat_under", "head", 49.5, lambda p: p.fill(oval(*self.put(0, -.02, .41), self.hh * .19, self.hh * .10), mix(vivid(st.spec.outfit.hat_color), INK, .62)))
        if st.spec.hair.style != "nihongami" and st.turn > .9:
            def ridge(p):
                for v in (.60, .72, .84):
                    x, y = self.put(0, -.425, v)
                    p.shape(box(x - self.hh * .05, y - self.hh * .040, x + self.hh * .05, y + self.hh * .040, self.hh * .016), mix(self.fur, INK, .20), IN * .9, 0, 0)
            st.part("scutes", "head", 49.0, ridge)
        super().paint()

    #: From the front: the edge of the upper jaw, from its top at the left down
    #: to its middle. The snout is under it, and comes at the eye.
    MUZZLE = ((.125, .50), (.140, .60), (.195, .70), (.262, .785), (.262, .850), (.195, .893), (.10, .893), (0, .878))

    def muzzle(self, p):
        """The upper jaw from the front, over the mouth: its nose, its teeth and
        the paint of its lip."""
        hh, half = self.hh, self.MUZZLE
        edge = [self.at(l, v) for l, v in half] + [self.at(-l, v) for l, v in half[-2::-1]]
        for s in (-1, 1):
            for l, v, h in ((.195, .885, .085), (.075, .885, .058)):
                x, y = self.at(s * l, v)
                p.shape(poly([(x - hh * .036, y - .6), (x + hh * .036, y - .6), (x + s * hh * .004, y + hh * h)]), TOOTH, FINE * .65, 0, 0)
        p.fill(path(edge) + " Z", self.fur)
        p.fill(path([self.at(-l, v) for l, v in ((.125, .52), (.140, .60), (.195, .70), (.262, .785), (.262, .850), (.20, .88), (.215, .80), (.15, .70), (.105, .60))], True), mix(self.fur, (84, 40, 104), .22))
        p.line(path([self.at(l, v) for l, v in ((.170, .665), *half[2:])] + [self.at(-l, v) for l, v in (*half[-2:1:-1], (.170, .665))]), OUT * .85)
        for s in (-1, 1):
            # A dome for each nostril, and the crease from the jaw to the jowl.
            x, y = self.at(s * .070, .665)
            w, t = hh * .058, hh * .052
            over = f"M {x - w},{y + t} C {x - w},{y - t * .8} {x - w * .5},{y - t} {x},{y - t} C {x + w * .5},{y - t} {x + w},{y - t * .8} {x + w},{y + t}"
            p.fill(over + " Z", self.fur)
            p.line(over, IN * .8)
            p.fill(oval(x, y + t * .10, hh * .021, hh * .025), INK)
            for l, v in ((.13, .765), (.185, .790), (.150, .825)):
                a, b = self.at(s * l, v)
                p.fill(oval(a, b, hh * .012), mix(self.fur, INK, .36), .8)
        if self.st.spec.face.makeup == "geisha":
            p.line(path([self.at(l, v) for l, v in ((-.085, .892), (-.04, .886), (0, .878), (.04, .886), (.085, .892))]), OUT * 1.15, (206, 38, 56))

    def ahead_mouth(self, p, e) -> None:
        """What is under the upper jaw from the front: the corners of the smile,
        and the lower jaw when it opens."""
        hh, up = self.hh, .035 * e.smile + .02
        gap = e.open * .15
        ends = [[self.at(s * l, v) for l, v in ((.225, .862), (.285, .835), (.335, .765 - up))] for s in (-1, 1)]
        if gap > .012:
            jaw = [(-.24, .84), (-.235, .90 + gap * .8), (-.13, .955 + gap), (0, .965 + gap), (.13, .955 + gap), (.235, .90 + gap * .8), (.24, .84)]
            p.shape(path([self.at(*q) for q in jaw]) + " Z", self.pale, OUT * .85, (-2.0, 0), 0)
            maw = [(-.205, .85), (-.19, .875 + gap * .75), (-.10, .895 + gap), (0, .90 + gap), (.10, .895 + gap), (.19, .875 + gap * .75), (.205, .85)]
            x, y = self.at(0, .90 + gap)
            p.shape(path([self.at(*q) for q in maw]) + " Z", MAW, FINE, 0, 0, lambda: p.fill(oval(x, y, hh * .11, hh * gap * .45), TONGUE))
        for end in ends:
            p.line(path(end), IN * 1.2)

    def front(self):
        if self.ahead:
            self.st.part("nose", "head", 54.6, self.muzzle)
            return

        def nostrils(p):
            tip = .30 + (self.TIP - .30) * self.reach
            x, y = self.put(0, tip + .01, .655)
            w, t = self.hh * lerp(.125, .095, self.st.turn), self.hh * .066
            over = f"M {x - w},{y + t * .8} C {x - w},{y - t * .9} {x - w * .5},{y - t} {x},{y - t} C {x + w * .5},{y - t} {x + w},{y - t * .9} {x + w},{y + t * .8}"
            p.fill(f"{over} Q {x},{y + t * 1.3} {x - w},{y + t * .8} Z", self.fur)
            p.line(over, IN)
            for s in (-1, 1) if self.st.turn < .9 else (0,):
                p.fill(oval(x + s * w * .45 + w * .2 * self.s, y - t * .05, self.hh * .020, self.hh * .017), INK)
        self.st.part("nose", "head", 55.0, nostrils)

    def mouth(self, p, e, skin, line):
        if self.ahead:
            self.ahead_mouth(p, e)
            return
        super().mouth(p, e, skin, line)
        if self.st.spec.face.makeup == "geisha":
            # The paint is on the middle of the lip only.
            up = [(x, y) for t, x, y in self.lips(e) if abs(t) < .13]
            if len(up) > 1:
                p.line(path(up), IN * 1.05, (206, 38, 56))

    def teeth(self, p, up, gap):
        hh = self.hh
        for t, x, y in up:
            i = round(abs(t) * 26)
            some = i in (4, 8, 11, 14, 17)
            if some:
                h, w = hh * (.078 if i in (3, 4, 11) else .056), hh * .036
                p.shape(poly([(x - w, y - .4), (x + w, y - .4), (x + w * .1, y + h)]), TOOTH, FINE * .65, 0, 0)


class Elephant(Beast):
    """A high round skull, ears as wide as the head, a trunk that hangs over
    the mouth and curls, and two tusks."""
    EYE = (28.0, (.265, .225, .430), .90)
    TICKS = ()
    MOUTH = (.13, .40, .24, .90, .04)
    PHILTRUM = False
    PALE = .12
    TRUNK = ((0, .26, .60, .165), (0, .37, .74, .155), (0, .43, .92, .136), (0, .45, 1.10, .118), (0, .46, 1.28, .100), (0, .53, 1.41, .088), (0, .65, 1.44, .078), (0, .74, 1.36, .066))

    def skull(self):
        return [[(0, -.08, .38, .43)], both((.12, .06, .22, .27)), cone((0, .02, .60, .33), (0, .10, .88, .20), 5)]

    def ears(self):
        return [[(.32, .02, .22), (.56, -.26, .08), (.84, -.56, .20), (.94, -.70, .46), (.86, -.62, .76), (.66, -.40, .96), (.50, -.16, .84), (.34, .02, .60)]]

    def ear(self, p, s, ear):
        super().ear(p, s, ear)
        if self.st.front or self.st.turn > .1:
            # The inside is pink, and it has a fold.
            inner = [self.at(self.turned(s * lerp(.62, l, .74), lerp(-.16, z, .74)), lerp(.50, v, .74)) for l, z, v in ear]
            if self.st.front:
                p.fill(path(inner, True), mix(self.fur, PINK, .34))

    def front(self):
        far = lambda q: (q[0], .24 + (q[1] - .24) * self.reach, *q[2:])
        balls = [far(q) for q in self.TRUNK]
        line = [q for a, b in zip(balls, balls[1:]) for q in cone(a, b, 7)]
        d = self.round([line], 0, .04)

        def tusks(p):
            for s in (1, -1):
                if self.depth(s * .3, .3) > -.12:
                    spots = [(s * .19, .28, .78, .062), (s * .30, .42, .96, .060), (s * .38, .58, 1.02, .048), (s * .42, .72, .94, .030), (s * .43, .78, .84, .010)]
                    p.shape(self.round([[q for a, b in zip(spots, spots[1:]) for q in cone(a, b, 6)]], 0, .03), (250, 238, 206), OUT * .8, (-1.0, 0), LIT)

        def trunk(p):
            def rings():
                for i in range(4, len(line) - 6, 4):
                    l, z, v, r = line[i]
                    x, y = self.put(l, z, v)
                    w = r * self.hh * .92
                    tilt = (line[i + 1][1] - line[i - 1][1]) / max(.02, line[i + 1][2] - line[i - 1][2]) * self.s
                    p.line(f"M {x - w},{y + w * .16 - w * .5 * tilt} Q {x},{y + w * .42} {x + w},{y + w * .16 + w * .5 * tilt}" if abs(tilt) < 2 else f"M {x},{y - w} L {x},{y + w}", FINE, mix(self.fur, INK, .42))
            p.shape(d, self.fur, OUT, (-self.hh * .05, 0), LIT, rings)
        self.st.part("tusks", "head", 54.7, tusks)
        self.st.part("trunk", "head", 55.0, trunk)


class Cephalopod(Beast):
    """An octopus: a tall soft mantle that leans back, large gold eyes, and
    eight arms where a person has a beard."""
    EYE_TONE = (255, 200, 90)
    EYE = (28.0, (.250, .250, .520), 1.25)
    TICKS = ()
    PHILTRUM = False
    PALE = .2
    #: A hat sits on the mantle, which is over a person's crown.
    HAT_UP = .30

    def skull(self):
        return [cone((0, -.02, .44, .42), (0, -.16, .14, .50), 7), cone((0, -.16, .14, .50), (0, -.30, -.04, .42), 6), cone((0, .02, .56, .36), (0, .06, .78, .28), 4)]

    def marks(self, p):
        # Large pale spots on the mantle.
        for l, z, v, r in ((.16, .18, .02, .10), (-.20, .10, .16, .08), (.02, .22, .22, .06), (-.10, .0, -.22, .09), (.24, -.14, -.10, .07), (-.26, -.30, .10, .09), (.10, -.46, .05, .09), (-.12, -.50, .28, .08)):
            if self.depth(l, z) > .02:
                x, y = self.put(l, z, v)
                p.fill(oval(x, y, r * self.hh * .8, r * self.hh * .66), mix(self.fur, (240, 214, 230), .42))

    def mouth(self, p, e, skin, line):
        """Under the arms. They lift a little when it speaks."""
        x, y = self.put(0, .24, .80)
        p.fill(oval(x, y, self.hh * .09, self.hh * (.012 + .07 * e.open)), MAW)

    def arm(self, i):
        """The balls of an arm: out, down and round at its tip."""
        a = math.radians(-157.5 + 45 * i)
        l, z = math.sin(a), math.cos(a)
        long = .60 + .10 * (i % 3)
        out = []
        for k in range(15):
            t = k / 14
            r = .20 + .16 * math.sin(math.pi * t * .9)
            curl = max(0.0, t - .68) / .32
            out.append((l * r + .10 * curl * (1 if l > 0 else -1), z * r + .08 + .10 * curl, .74 + long * t - .20 * curl ** 2, .088 * (1 - t ** 1.7) + .014))
        return out

    def paint(self):
        super().paint()
        arms = sorted((self.arm(i) for i in range(8)), key=lambda q: self.depth(q[6][0], q[6][1]))
        for name, z_, mine in (("arms_back", 49.2, arms[:4]), ("arms", 55.0, arms[4:])):
            def draw(p, mine=mine):
                for arm in mine:
                    d = self.round([arm], 0, .03)

                    def suckers(arm=arm):
                        for q in arm[2:12:2]:
                            x, y = self.put(q[0] * 1.02, q[1], q[2])
                            p.fill(oval(x + self.hh * q[3] * .35, y, self.hh * q[3] * .26), mix(self.fur, (250, 206, 214), .62))
                    p.shape(d, self.fur, OUT * .85, (-self.hh * .025, 0), 0, suckers)
            self.st.part(name, "head", z_, draw)

    def front(self):
        pass


class Tortoise(Beast):
    """A flat old head with a horn beak, folds in its neck, and its shell on
    its back, over its clothes."""
    EYE = (26.0, (.235, .235, .465), .86)
    TICKS = ()
    PHILTRUM = False
    MOUTH = (.20, .56, .10, .715, .035)
    PALE = .22

    def skull(self):
        return [[(0, -.10, .40, .37)], cone((0, .02, .44, .34), (0, .22, .54, .27), 5), cone((0, -.04, .66, .28), (0, .20, .74, .20), 4)]

    def snout(self):
        return [cone((0, .24, .56, .24), (0, .24 + .20 * self.reach, .62, .155))]

    def marks(self, p):
        scale = mix(self.fur, INK, .30)
        for l, z, v, r in ((0, .22, .08, .10), (.17, .12, .10, .085), (-.17, .12, .10, .085), (.08, -.04, .05, .09), (-.10, -.06, .05, .09), (.26, -.06, .20, .08), (-.26, -.06, .20, .08), (-.16, -.30, .16, .09), (.16, -.30, .16, .09), (0, -.40, .24, .09), (-.24, -.24, .36, .07), (.24, -.24, .36, .07)):
            if self.depth(l, z) > .04:
                x, y = self.put(l, z, v)
                w = r * self.hh * .72
                p.line(poly([(x + math.cos(math.tau * i / 6) * w, y + math.sin(math.tau * i / 6) * w * .8) for i in range(6)]), FINE, scale)
        super().marks(p)

    def front(self):
        def nostrils(p):
            for s in (-1, 1):
                if self.depth(s * .5, 1) > .05:
                    x, y = self.put(s * .05, .24 + .34 * self.reach, .555)
                    p.fill(oval(x, y, self.hh * .016), INK)
            if self.st.turn > .1 or self.st.front:
                for s in (-1, 1):
                    if self.depth(s, .2) > 0:
                        a, b = self.put(s * .27, .16, .56), self.put(s * .25, .06, .66)
                        p.line(f"M {a[0]},{a[1]} Q {b[0]},{a[1]} {b[0]},{b[1]}", FINE * 1.2, mix(self.fur, INK, .5))
        self.st.part("nose", "head", 55.0, nostrils)

    def paint(self):
        super().paint()
        self.shell()

    def shell(self) -> None:
        st, k, fig = self.st, self.st.k, self.st.fig
        horn, rim = (150, 104, 62), (206, 160, 98)
        y0, y1 = fig.y_sh - 5 * k, fig.y_hip + 4 * k
        a, b = st.span(fig.y_waist, 0)
        back = st.at(180, fig.y_waist, 0)[0]
        deep, mid = 19 * k, (a + b) / 2
        # Its half width: as a shield from the front, and as a dome from the side.
        wide = lerp((b - a) / 2 + 9 * k, deep * .70, st.turn)
        x = lerp(mid, back - (deep * .30 if st.view.s > 0 else -deep * .30), min(1.0, abs(st.view.s) * 1.1))

        def draw(p):
            y, tall = (y0 + y1) / 2, (y1 - y0) / 2

            def scutes():
                for i in range(-1, 2):
                    yy = y + i * tall * .62
                    for u in (-.92, 0, .92) if st.turn < .9 else (-.35,):
                        cx, w = x + u * wide * .66, wide * (.46 if st.turn < .9 else .60)
                        p.line(poly([(cx + math.cos(math.tau * (j + .5) / 6) * w, yy + math.sin(math.tau * (j + .5) / 6) * tall * .34) for j in range(6)]), IN, mix(horn, INK, .45))
            p.shape(oval(x, y, wide * 1.08, tall * 1.05), rim, OUT, (-2, 0), LIT)
            p.shape(oval(x, y, wide * .90, tall * .90), horn, IN, (-3, 0), LIT, scutes)
        st.part("shell", "torso", 1.2 if st.front else 36.4, draw)


class Goose(Bird):
    """A smooth small skull on a long neck, and a broad flat bill."""
    EYE = (30.0, (.225, .20, .455), .92)
    BEAK = ((.27, .575, .110), (.66, .690, .074))
    LOWER = ((.26, .665, .075), (.60, .745, .050))
    HORN = (238, 146, 58)
    #: Half of the width of the bill, at its root and at its end.
    BROAD = (.055, .070)

    def skull(self):
        return [[(0, -.05, .40, .37)], cone((0, -.04, .52, .335), (0, -.12, .96, .225), 6)]

    def half(self, ends, drop=0.0):
        (z0, v0, r0), (z1, v1, r1) = ends
        z1, (w0, w1) = z0 + (z1 - z0) * self.reach, self.BROAD
        return self.round([[q for s in (-1, 1) for q in cone((s * w0, z0, v0 + drop * .3, r0), (s * w1, z1 - drop * .4, v1 + drop, r1), 12)]], .02, .03)

    def on_beak(self, p):
        # The nail at the end of the bill, and a nostril.
        z1, v1, _r = self.BEAK[1]
        z1 = self.BEAK[0][0] + (z1 - self.BEAK[0][0]) * self.reach
        p.shape(self.round([both((.030, z1 + .045, v1 + .012, .034))], .02), mix(self.HORN, CREAM, .45), FINE, 0, 0)
        for s in (-1, 1):
            if self.depth(s, .3) > -.1:
                x, y = self.put(s * .055, lerp(self.BEAK[0][0], z1, .48), .575)
                p.fill(oval(x, y, self.hh * .020, self.hh * .013), mix(self.HORN, INK, .7))

    def marks(self, p):
        if self.st.front:
            for s in (-1, 1):
                if self.depth(s * .3, .2) > .10:
                    x, y = self.put(s * .27, .16, .60)
                    p.fill(oval(x, y, self.hh * .070, self.hh * .046), (244, 160, 150), .55)
        # The feathers of the neck lie in furrows.
        for i, l in enumerate((-.20, -.08, .06, .19)):
            a, b = self.at(l - .04 * self.s, .90 + .02 * (i % 2)), self.at(l * .86 - .02 * self.s, 1.10)
            p.line(f"M {a[0]},{a[1]} Q {a[0] + self.hh * .03},{(a[1] + b[1]) / 2} {b[0]},{b[1]}", FINE, mix(self.fur, INK, .30))


class Finch(Bird):
    """A round head with a cap of its own colour, and a short thick cone of a
    beak that opens seeds."""
    EYE = (27.0, (.210, .245, .455), 1.12)
    BEAK = ((.29, .585, .140), (.55, .680, .026))
    LOWER = ((.28, .675, .085), (.46, .705, .024))
    HORN = (232, 184, 116)
    #: The lower edge of the cap: (degrees from the front, height).
    CAP_EDGE = ((0, .335), (27, .255), (60, .33), (100, .46), (140, .60), (180, .64))

    def skull(self):
        return [[(0, -.05, .42, .42)], cone((0, -.05, .58, .365), (0, -.05, .90, .28), 5)]

    def marks(self, p):
        crown, k = mix(self.mark, INK, .08), self.hh
        # The cap comes down to the eye and goes round to the nape.
        knots = self.CAP_EDGE

        def low(a):
            a = abs((a + 180) % 360 - 180)
            for (a0, v0), (a1, v1) in zip(knots, knots[1:]):
                if a <= a1:
                    return lerp(v0, v1, (a - a0) / (a1 - a0))
        # From one side of what shows to the other, in this order.
        edge = [self.on(a, low(a)) for a in range(round(-self.yaw) - 84, round(-self.yaw) + 85, 7)]
        (x0, y0), (x1, y1) = edge[0], edge[-1]
        far = k * 1.2
        d = path(edge) + f" L {x1 + far},{y1} L {x1 + far},{y1 - k} L {x0 - far},{y0 - k} L {x0 - far},{y0} Z"
        p.fill(d, crown)
        p.line(path(edge), FINE, mix(crown, INK, .4))
        # A pale breast, and two bars on the cheek.
        if self.st.front:
            p.fill(self.round([cone((0, .20, .88, .20), (0, .06, 1.05, .24))], 0), self.pale)
            for s in (-1, 1):
                for i in (0, 1):
                    if self.depth(s * .33, .1) > .08:
                        x, y = self.put(s * .335, .10 - .04 * i, .64 + .075 * i)
                        p.line(f"M {x - k * .035},{y - k * .012} q {k * .035},{k * .045} {k * .07},0", FINE, mix(self.fur, INK, .38))


class Walrus(Beast):
    """A heavy low skull with no ears, two full pads of bristles that hang
    over the mouth, and two long tusks."""
    EYE = (26.0, (.205, .275, .458), .84)
    MOUTH = (.120, .56, .30, .885, .03)
    NOSE = (.545, .590, .085, .048)
    PALE = .34
    PHILTRUM = False
    TICKS = ((.37, -.12, .60), (.38, -.10, .74), (.16, -.46, .60), (.14, -.44, .80), (0, -.47, .70))
    PAD = (.150, .40, .735, .165)

    def skull(self):
        return [[(0, -.06, .42, .41)], both((.15, -.02, .70, .325)), cone((0, -.02, .80, .34), (0, -.02, 1.02, .30), 4)]

    def snout(self):
        return [both(self.pad()), cone((0, .22, .62, .19), (0, .30 + .16 * self.reach, .640, .115))]

    def pad(self):
        l, z, v, r = self.PAD
        return l, .22 + (z - .22) * self.reach, v, r

    def muzzle_patch(self, p):
        pass

    def front(self):
        l, z, v, r = self.pad()

        def tusks(p):
            for s in (1, -1):
                if self.depth(s * .3, .5) > -.10:
                    spots = [(s * .115, z + .05, .82, .058), (s * .125, z + .08, 1.00, .052), (s * .13, z + .06, 1.16, .036), (s * .13, z + .02, 1.27, .010)]
                    p.shape(self.round([[q for a, b in zip(spots, spots[1:]) for q in cone(a, b, 6)]], 0, .03), (250, 240, 214), OUT * .8, (-1.0, 0), LIT)

        def pads(p):
            order = sorted((-1, 1), key=lambda s: self.depth(s * l, z))
            for s in order:
                if self.st.turn > .9 and s == order[0]:
                    continue
                d = self.round([cone((s * .06, z + .05, v - .055, r * .78), (s * l * 1.12, z, v + .015, r), 6)], .02, .03)
                x, y = self.put(s * l * 1.1, z + r * .7, v)

                def bristles():
                    for i in range(7):
                        a = (i - 3) / 3
                        px, py = x + a * self.hh * r * .78, y - self.hh * .045 + self.hh * .035 * (i % 2)
                        p.line(f"M {px},{py} q {a * self.hh * .02},{self.hh * .05} {a * self.hh * .035},{self.hh * .095}", FINE * 1.1, mix(self.mark, INK, .52))
                p.shape(d, mix(self.mark, self.fur, .18), OUT * .9, (-1.4, 0), LIT, bristles)
        self.st.part("tusks", "head", 54.7, tusks)
        self.st.part("pads", "head", 54.95, pads)
        super().front()


BEASTS: Dict[str, Type[Beast]] = {"goose": Goose, "finch": Finch, "walrus": Walrus, "elephant": Elephant, "cephalopod": Cephalopod, "tortoise": Tortoise, "dog": Dog, "bear": Bear, "cat": Cat, "rabbit": Rabbit, "horse": Horse, "ram": Ram, "pigeon": Pigeon, "owl": Owl, "alligator": Alligator}


def draw(st: Stage) -> None:
    from .portraits import PORTRAITS

    h = (PORTRAITS.get(st.spec.head.portrait) or BEASTS.get(st.spec.head.species))(st)
    st.head = h
    h.paint()
    if st.front and h.FACE:
        faces(st, h, h.fur, mix(h.fur, INK, .55))


__all__ = ["BEASTS", "Beast", "draw", "rgb"]
