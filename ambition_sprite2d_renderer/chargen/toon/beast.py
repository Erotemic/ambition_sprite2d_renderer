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

from ...authoring.toon_pen import oval, path, poly
from .head import Head, faces, skin_of
from .solid import both, cone, outline, thin
from .stage import FINE, IN, INK, LIT, OUT, Stage, lerp, mix, rgb, vivid

CREAM, PINK, MAW, TONGUE, TOOTH = (255, 247, 230), (236, 150, 150), (112, 26, 44), (226, 92, 100), (255, 252, 240)


class Beast(Head):
    #: The eye: the angle round the head, its place (out, front, down), its size.
    EYE = (25.0, None, 1.0)
    #: The mouth: how wide it is, where its front is, how far back it goes,
    #: its height, and how far its corner is over that.
    MOUTH = (.17, .66, .34, .82, .06)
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

    def __init__(self, st: Stage):
        super().__init__(st)
        self.spec = st.spec.head
        self.fur = skin_of(st)
        self.mark = vivid(st.spec.palette.hair, 1.12)
        self.pale = mix(self.fur, CREAM, self.PALE)
        self.reach = self.spec.muzzle
        self._forms = self.skull() + self.snout()
        # From behind, only the end of a muzzle shows, and its corner is soft.
        self.whole = self.round(self._forms, self.SOFT if st.front else self.BEHIND)

    # The forms, in head heights.

    def skull(self) -> List[list]:
        return [[(0, -.06, .42, .42)], cone((0, -.05, .55, .37), (0, .02, .74, .24), 5)]

    def snout(self) -> List[list]:
        return []

    def ears(self) -> List[list]:
        """The outline of the left ear: from its base down or up its front (and
        inner) edge, and back along its outer edge."""
        return []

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
        hat = st.spec.outfit.hat != "none"
        for i, ear in enumerate(self.ears()):
            for s in (1, -1):
                l, z = (sum(q[i] for q in ear) / len(ear) for i in (0, 1))
                near = self.depth(s * l, z - .10) > 0
                up = min(q[2] for q in ear) < 0
                xs = [self.turned(s * q[0], q[1]) for q in ear]
                if not up and max(xs) - min(xs) < .12 and st.back:
                    continue  # edge on, it is only a line
                # An ear that hangs is over the arm of a pair of glasses.
                z_ = 58.0 if hat and up else (50.6 if up else 55.2) if near else 49.4
                st.part(f"ear_{'left' if s > 0 else 'right'}{i or ''}", "head", z_, lambda p, s=s, ear=ear, near=near: self.ear(p, s, ear, near))
        st.part("head", "head", 50.0, lambda p: p.shape(self.whole, self.fur, OUT, (-hh * .11, 0), LIT, lambda: self.marks(p)))
        if st.front:
            self.front()

    def ear(self, p, s, ear, near) -> None:
        pts = [self.put(s * l, z, v) for l, z, v in ear]
        tone = self.ear_tone()
        p.shape(path(pts, True), tone, OUT * .9, (-1.6, 0), LIT)
        inner = self.inner_ear()
        if inner and self.st.front:
            mx, my = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
            p.fill(path([(lerp(x, mx, .42), lerp(y, my, .36) + self.hh * .015) for x, y in pts], True), inner)

    def ear_tone(self):
        return self.fur

    def inner_ear(self):
        return None

    def marks(self, p) -> None:
        """What is on the coat. It is cut by the outline of the head."""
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
        p.shape(d, MAW, FINE, 0, 0, lambda: p.fill(oval(mid[0] - hh * .04 * self.s, mid[1] + gap * .10, hh * .10, gap * .45), TONGUE))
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


class Dog(Beast):
    MOUTH = (.17, .74, .22, .80, .07)
    NOSE = (.74, .615, .085, .06)

    def snout(self):
        r = self.reach
        return [cone((0, .16, .70, .215), (0, .30 + .30 * r, .72, .155)), cone((0, .16, .82, .13), (0, .30 + .22 * r, .845, .085))]

    def ears(self):
        k = self.spec.ear_length
        if self.spec.ears == "pointed":
            return [[(.06, .10, .10), (.16, .08, -.12), (.30, .02, -.27 * k), (.42, -.10, -.02), (.42, -.18, .22), (.24, -.06, .14)]]
        d = lambda v: .14 + (v - .14) * k
        return [[(.27, .06, .10), (.37, .13, d(.30)), (.38, .13, d(.56)), (.44, .04, d(.74)), (.56, -.10, d(.68)), (.60, -.18, d(.42)), (.46, -.18, .12)]]

    def ear_tone(self):
        return self.mark if self.spec.marking in ("mask", "blaze") and self.spec.ears == "pointed" else mix(self.fur, INK, .24)

    def inner_ear(self):
        return mix(self.fur, PINK, .55) if self.spec.ears == "pointed" else None

    def marks(self, p):
        kind = self.spec.marking
        if not self.st.front:
            return
        if kind == "mask":
            self.pale = mix(self.mark, self.fur, .14)
            p.fill(self.round([[(0, .30, .66, .26)], cone((0, .2, .7, .24), (0, .6, .74, .2))], .1), self.pale)
        elif kind == "blaze":
            p.fill(self.round([cone((0, .30, .10, .045), (0, .33, .50, .075)), [(0, .30, .68, .16)]], .12), self.mark)
            self.pale = self.mark
        super().marks(p)


class Cat(Beast):
    EYE_TONE = (222, 236, 130)
    MOUTH = (.15, .435, .20, .775, .05)
    NOSE = (.44, .665, .052, .036)
    PALE = .55

    def snout(self):
        return [both((.085, .32, .745, .125))[:1] + both((.085, .32, .745, .125))[1:], [(0, .30, .845, .10)]]

    def skull(self):
        fluff = self.spec.cheek_fluff
        out = [[(0, -.06, .42, .42)], both((.13, -.02, .64, .30))]
        if fluff:
            out += [both((.34 + .10 * fluff, -.06, .74, .07)), both((.36 + .10 * fluff, -.08, .62, .07))]
        return out

    def ears(self):
        k = self.spec.ear_size
        return [[(.06, .17, .07), (.18, .10, -.10 * k), (.35, .0, -.30 * k), (.44, -.16, -.02), (.43, -.26, .20), (.24, -.04, .12)]]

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

    def skull(self):
        return [[(0, -.06, .43, .41)], both((.15, .02, .68, .27))]

    def ears(self):
        k, lop = self.spec.ear_length, self.spec.ear_lop
        up = [(.05, .07, .07), (.07, .10, -.34), (.13, .06, -.68), (.22, -.02, -.76), (.29, -.10, -.42), (.27, -.12, .06)]
        # A lop ear leans out and back as it goes up.
        return [[(l + lop * .34 * max(0, .07 - v), z - lop * .20 * max(0, .07 - v), .07 + (v - .07) * k * (1 - .18 * lop)) for l, z, v in up]]

    def marks(self, p):
        Beast.marks(self, p)

    def teeth(self, p, up, gap):
        _t, x, y = min(up, key=lambda q: abs(q[0]))
        w, t = self.hh * .036, self.hh * .075
        for s in (-1, 1) if self.st.turn < .9 else (0,):
            p.shape(poly([(x + s * w - w * .95, y), (x + s * w + w * .95, y), (x + s * w + w * .8, y + t), (x + s * w - w * .8, y + t)]), TOOTH, FINE, 0, 0)


class Horse(Beast):
    EYE = (24.0, (.195, .20, .43), 1.08)
    MOUTH = (.15, .515, .26, .985, .05)
    PHILTRUM = False
    PALE = .30

    def skull(self):
        return [[(0, -.10, .36, .36)], cone((0, .0, .46, .30), (0, .14, .70, .22), 5)]

    def snout(self):
        k = self.spec.face_length
        return [cone((0, .16, .62, .22), (0, .16 + .24 * self.reach, .66 + .24 * k, .185)), cone((0, .16, .84, .12), (0, .36, .82 + .22 * k, .10))]

    def ears(self):
        return [[(.09, .04, .08), (.13, .05, -.12), (.21, .0, -.27), (.30, -.07, -.10), (.29, -.12, .10), (.18, -.04, .13)]]

    def inner_ear(self):
        return mix(self.fur, INK, .35)

    def muzzle_patch(self, p):
        k = .66 + .24 * self.spec.face_length
        p.fill(self.round([cone((0, .30, k - .02, .20), (0, .46, k + .08, .20))], .06), self.pale)
        if self.st.turn < .1:
            for s in (-1, 1):
                a, b, c = self.put(s * .26, .2, .50), self.put(s * .205, .3, .74), self.put(s * .20, .4, .92)
                p.line(path([a, b, c]), FINE * 1.1, mix(self.fur, INK, .55))
        if self.spec.face_mark in ("star", "blaze", "stripe"):
            low = {"star": .30, "stripe": .72, "blaze": .80}[self.spec.face_mark]
            p.fill(self.round([cone((0, .27, .24, .055), (0, .30 + .2 * (low - .3), low, .05))], .02), CREAM)

    def front(self):
        def nostrils(p):
            for s in (-1, 1):
                if self.depth(s * .6, 1) > .05:
                    x, y = self.put(s * .085, .54 if self.st.turn < .1 else .56, .66 + .21 * self.spec.face_length)
                    p.fill(oval(x, y, self.hh * .030 * lerp(1, .8, self.st.turn), self.hh * .040), mix(self.fur, INK, .75))
        self.st.part("nose", "head", 55.0, nostrils)
        self.st.part("forelock", "head", 56.0, lambda p: self.locks(p, [(0, .30, .02), (.02, .34, .16), (0, .33, .30), (-.05, .32, .15)], .055) if self.st.spec.outfit.hat == "none" else None)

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
    EYE_TONE = (255, 186, 104)
    EYE = (28.0, (.190, .21, .455), .92)
    HORN = (150, 138, 146)
    BEAK = ((.30, .57, .088), (.52, .675, .028))
    LOWER = ((.29, .635, .05), (.43, .685, .018))

    def skull(self):
        return [[(0, -.06, .42, .40)], cone((0, -.06, .56, .33), (0, -.08, .92, .25), 5)]

    def on_beak(self, p):
        k = self.spec.cere
        if k:
            p.shape(self.round([both((.034, .335, .515, .060 * k))], .03), (246, 240, 236), FINE * .8, 0, 0)

    def marks(self, p):
        # The neck shines green, and purple under it.
        if self.spec.sheen:
            for v0, tone in ((.76, (74, 158, 128)), (.90, (140, 84, 160))):
                a, b = self.at(-.7, v0), self.at(.7, v0)
                n = 7
                edge = [(lerp(a[0], b[0], i / n), a[1] + (self.hh * .035 if i % 2 else 0)) for i in range(n + 1)]
                p.fill(path(edge) + f" L {b[0]},{b[1] + self.hh} L {a[0]},{a[1] + self.hh} Z", mix(self.fur, tone, .75 * min(1, self.spec.sheen)))


class Owl(Bird):
    EYE_TONE = (255, 214, 92)
    EYE = (27.0, (.195, .31, .46), 1.22)
    BEAK = ((.33, .57, .070), (.42, .735, .020))
    LOWER = ((.31, .64, .045), (.36, .735, .016))

    def skull(self):
        return [[(0, -.05, .42, .43)], cone((0, -.04, .58, .40), (0, -.02, .74, .335), 5)]

    def ears(self):
        return [[(.10, .14, .08), (.24, .10, -.12), (.42, .02, -.24), (.44, -.08, .02), (.38, -.12, .20), (.20, .04, .16)]]

    def ear_tone(self):
        return mix(self.fur, INK, .22)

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
    """A long flat snout, the eyes on two bumps on the top of the head, and
    teeth along a jaw that is shut (Jon, 2026-10-24: it must not be a lizard)."""
    EYE = (22.0, (.165, .12, .445), .98)
    MOUTH = (.17, .955, .04, .835, .10)
    PHILTRUM = False
    PALE = .42
    SOFT = .09
    BEHIND = .12
    HAT = .84

    def skull(self):
        return [cone((0, -.14, .60, .33), (0, .08, .68, .27), 5), [(0, -.10, .42, .29)], both((.165, .08, .455, .14)), both((.17, -.02, .82, .17))]

    def snout(self):
        w = self.spec.snout_width
        tip = .30 + .58 * self.reach
        half = .10 * w
        return [[q for l in (-half, 0, half) for q in cone((l, .16, .70, .17), (l * .8, tip, .765, .105))],
                [q for l in (-half, 0, half) for q in cone((l, .12, .88, .13), (l * .8, tip - .08, .89, .070))],
                both((.055, tip + .02, .69, .070))]

    def muzzle_patch(self, p):
        # The jaw and the throat are pale.
        tip = .30 + .58 * self.reach
        half = .10 * self.spec.snout_width
        p.fill(self.round([[q for l in (-half, half) for q in cone((l, -.05, .97, .13), (l, tip - .05, .925, .075))]], 0), self.pale)

    def marks(self, p):
        super().marks(p)
        dark = mix(self.fur, INK, .40)
        if self.st.front:
            for i, z in enumerate((.36, .52, .68)):
                for s in (-1, 1):
                    if self.depth(s * .5, .5) > 0:
                        x, y = self.put(s * .10, .30 + (z - .30) * self.reach, .675 + .02 * i)
                        p.line(f"M {x - self.hh * .022},{y} q {self.hh * .022},{self.hh * .02} {self.hh * .044},0", FINE, dark)

    def paint(self):
        # The scutes: two rows of ridges down the back of the head.
        rows = [(l, z, v) for z, v in ((-.40, .36), (-.47, .50), (-.49, .64), (-.46, .78), (-.42, .92)) for l in (-.07, .07)]
        if self.st.spec.hair.style != "nihongami":
            def scutes(p):
                for l, z, v in rows:
                    if self.st.turn > .9:
                        pts = [(l, z + .12, v - .08), (l, z - .035, v + .02), (l, z + .12, v + .085)]
                    else:
                        pts = [(l, z + .06, v - .075), (l + .062, z + .02, v), (l, z + .02, v + .075), (l - .062, z + .02, v)]
                    p.shape(poly([self.put(*q) for q in pts]), mix(self.fur, INK, .25), IN * .9, 0, 0)
            self.st.part("scutes", "head", 49.0 if self.st.front else 52.0, scutes)
        super().paint()

    def front(self):
        def nostrils(p):
            tip = .30 + .58 * self.reach
            for s in (-1, 1):
                if self.depth(s * .5, 1) > .05:
                    x, y = self.put(s * .058, tip + .055, .665)
                    p.fill(oval(x, y, self.hh * .022, self.hh * .016), INK)
            if self.st.turn < .1:
                # The end of the snout, that comes at the eye.
                p.line(path([self.at(l, v) for l, v in ((-.215, .80), (-.205, .70), (-.13, .615), (0, .60), (.13, .615), (.205, .70), (.215, .80))]), IN)
        self.st.part("nose", "head", 53.6, nostrils)

    def lip(self, t, e):
        l, z, v, see = super().lip(t, e)
        a = abs(t)
        # The jaw line of an alligator goes in waves, and up behind the eye.
        return l * self.spec.snout_width ** .5, z, v + .016 * math.sin(a * 13), see

    def teeth(self, p, up, gap):
        hh = self.hh
        for t, x, y in up:
            i = round(abs(t) * 14)
            if (i in (2, 5) if self.st.turn < .1 else i % 2 and .12 < abs(t) < .86):
                h = hh * (.062 if i % 4 == 1 else .046)
                p.shape(poly([(x - hh * .026, y - .3), (x + hh * .026, y - .3), (x, y + h)]), TOOTH, FINE * .8, 0, 0)


BEASTS: Dict[str, Type[Beast]] = {"dog": Dog, "cat": Cat, "rabbit": Rabbit, "horse": Horse, "ram": Ram, "pigeon": Pigeon, "owl": Owl, "alligator": Alligator}


def draw(st: Stage) -> None:
    h = BEASTS[st.spec.head.species](st)
    st.head = h
    h.paint()
    if st.front:
        faces(st, h, h.fur, mix(h.fur, INK, .55))


__all__ = ["BEASTS", "Beast", "draw", "rgb"]
