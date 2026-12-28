"""Heads that only one character has.

A main character does not share a head with the other animals of the species.
A record names its own head (``head.portrait``); ``PORTRAITS`` has them all.
"""

from __future__ import annotations

import math
from typing import Dict, Type

from ...authoring.toon_pen import path
from .beast import CREAM, Beast, Pigeon
from .solid import both, cone, outline, thin
from .stage import COOL, FINE, IN, INK, OUT, lerp, mix


class WillForce(Beast):
    """The Science Horse. A long straight face: a deep round jaw behind, a
    narrow bridge, and a broad square muzzle in front with its lips and chin.
    He has a blaze, a moustache, a swept quiff, a mane and a tail."""
    COMBED = True
    EYE_FORM = "almond"
    EYE = (30.0, (.262, .20, .455), 1.20)
    MOUTH = (.175, .70, .40, 1.075, .035)
    PHILTRUM = False
    #: The crest of the neck, from the poll to the withers: (front, down).
    CREST = ((-.10, .04), (-.30, .14), (-.41, .34), (-.44, .58), (-.43, .82), (-.44, 1.04))

    @property
    def fall(self):
        """How far the muzzle is under that of a short face."""
        return .30 * (self.spec.face_length - 1.0)

    def skull(self):
        return [[(0, -.07, .33, .36)], both((.115, .05, .46, .285)), both((.115, .02, .66, .285))]

    def snout(self):
        d = self.fall
        far = .16 + .40 * self.reach
        return [cone((0, .14, .50, .27), (0, far - .06, .90 + d, .185)),
                *(cone((s * .10, far - .02, .92 + d, .165), (s * .085, far + .02, 1.02 + d, .165)) for s in (-1, 1)),
                cone((0, far - .16, 1.10 + d, .12), (0, far - .06, 1.13 + d, .115))]

    def horns_up(self):
        # A leaf: narrow at its root, wide in the middle, and its tip goes in.
        return [[(.165, -.10, .10, .060), (.205, -.10, -.03, .088), (.225, -.09, -.15, .080), (.215, -.07, -.27, .046), (.190, -.05, -.36, .010)]]

    def ear_tone(self):
        return mix(self.fur, INK, .06)

    def inner_ear(self):
        return mix(self.fur, (92, 40, 48), .55)

    def on_face(self, l: float, t: float, out: float = 0.0):
        """A place on the front of the face: ``t`` is 0 at the brow and 1 on
        the end of the nose."""
        far = .16 + .40 * self.reach
        return self.put(l, lerp(.27, far + .13, t) + out, lerp(.22, .92 + self.fall, t))

    def marks(self, p):
        super().marks(p)
        dark = mix(self.fur, INK, .30)
        for s in (-1, 1):
            if self.depth(s * .5, .25) < .10:
                continue
            # The round edge of the jaw, and the bone from the eye to the nose.
            if self.st.turn > .1 and self.st.front:
                jaw = [(.32, .10, .50), (.36, .17, .64), (.36, .13, .80), (.32, -.02, .90)]
                p.line(path([self.put(s * l, z, v) for l, z, v in jaw]), FINE * 1.3, dark)
            bone = [(.255, .30, .60), (.215, .40, .72), (.175, .47, .83 + self.fall)]
            p.line(path([self.put(s * l, z, v) for l, z, v in bone]), FINE * 1.2, dark)

    def muzzle_patch(self, p):
        d, far = self.fall, .16 + .40 * self.reach
        # A bay's muzzle is dusky.
        self.pale = mix(self.fur, (84, 46, 52), .42)
        p.fill(self.round([cone((s * .08, far + .02, .93 + d, .20), (s * .08, far, 1.14 + d, .21)) for s in (-1, 1)], .06), self.pale)
        blaze = [(0, -.10), (-.075, .0), (-.100, .13), (-.052, .30), (-.036, .52), (-.056, .74), (-.030, .88), (0, .92), (.030, .88), (.056, .74), (.036, .52), (.052, .30), (.100, .13), (.075, .0)]
        p.fill(path([self.on_face(l, t) for l, t in blaze], True), CREAM)

    def front(self):
        d, far = self.fall, .16 + .40 * self.reach

        def nostrils(p):
            for s in (-1, 1):
                if self.depth(s * .6, 1) < .05:
                    continue
                # A comma, wide at the front, with a lit rim over it.
                x, y = self.put(s * .155, far + .10, .925 + d)
                w = self.hh * .050 * lerp(1.0, .85, self.st.turn)
                way = s if self.st.turn < .1 else -1
                p.fill(path([(x - way * w * .9, y - w * .1), (x - way * w * .1, y - w * 1.05), (x + way * w * 1.0, y - w * .45), (x + way * w * .9, y + w * .45), (x + way * w * .1, y + w * .75)], True), mix(self.fur, INK, .82))
                p.line(f"M {x - way * w * 1.2},{y - w * .6} Q {x - way * w * .1},{y - w * 2.5} {x + way * w * 1.3},{y - w * .8}", FINE * 1.1, mix(self.pale, (255, 226, 200), .40))
        self.st.part("nose", "head", 55.0, nostrils)
        self.st.part("facial_hair", "head", 55.1, self.moustache)

    def moustache(self, p) -> None:
        """Between the nostrils and the lip, and its ends turn up."""
        v, z0 = .985 + self.fall, .16 + .40 * self.reach + .17
        for s in (1, -1):
            if self.depth(s * .5, 1) < -.05:
                continue
            half = [(0, 0, .020), (.07, -.005, -.014), (.15, -.03, .000), (.225, -.09, .020), (.290, -.15, -.010), (.325, -.19, -.075), (.345, -.20, -.060), (.330, -.18, .035), (.265, -.12, .090), (.16, -.04, .098), (.06, 0, .078), (0, 0, .060)]
            p.shape(path([self.put(s * l, z0 + z, v + dv) for l, z, dv in half], True), mix(self.mark, INK, .30), IN, 0, 0)
            a, b = self.put(s * .06, z0, v + .036), self.put(s * .24, z0 - .10, v + .052)
            p.line(f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2},{(a[1] + b[1]) / 2 + self.hh * .012} {b[0]},{b[1]}", FINE * 1.2, mix(self.mark, (176, 92, 50), .45))

    # The hair of a horse: locks that taper, as one mass with lines in it.

    def lock(self, root, tip, wide, bow):
        """The balls of a lock from ``root`` to ``tip``, (l, z, v) each, that
        goes out by ``bow`` on its way."""
        out = []
        for i in range(10):
            t = i / 9
            l, z, v = (lerp(a, b, t) + c * math.sin(math.pi * t) for a, b, c in zip(root, tip, bow))
            out.append((l, z, v, max(.008, wide * (.72 + .55 * math.sin(math.pi * min(1.0, t * 1.25 + .08))) * (1 - t ** 2.6))))
        return out

    def hair_mass(self, name, z, locks) -> None:
        d = self.round(locks, .05, .032)
        lit, dark = mix(self.mark, (190, 104, 58), .42), mix(self.mark, INK, .50)

        def strands(p):
            for i, lock in enumerate(locks):
                for side, tone, wide in ((-.42, dark, 1.2), (.34, lit, 1.6)):
                    run = [self.put(l + side * r * .7, z_ + side * r * (.7 if self.st.turn > .1 else 0), v) for l, z_, v, r in lock[1:-1]]
                    p.line(path(run[1 if side > 0 else 0:7 if side > 0 else None]), FINE * wide, tone)
        self.st.part(name, "head", z, lambda p: p.shape(d, self.mark, OUT, (-self.hh * .045, 0), 0, lambda: strands(p)))

    def mane(self) -> None:
        crest = self.CREST
        locks = []
        for i, ((z, v), (dz, dv)) in enumerate(zip(crest, ((-.34, .20), (-.32, .32), (-.27, .40), (-.24, .42), (-.20, .42), (-.14, .40)))):
            # It falls to his right, more at each lock: over the neck where the
            # three-quarter view sees it. The quiff goes to the other side.
            locks.append(self.lock((0, z + .05, v), (-.24 - .05 * i, z + dz, v + dv), .125, (-.10, -.05, -.05)))
        self.hair_mass("mane", 49.0 if self.st.front else 52.0, locks)

    #: The forelock of a news anchor, as its upper and its lower edge from the
    #: brow to the tip: (to the right on the screen, down). From the front it
    #: goes to his left, and from the side it goes back over the poll.
    QUIFF = {
        "front": (((-.03, .20), (-.13, .06), (-.16, -.12), (-.08, -.29), (.09, -.37), (.27, -.35), (.41, -.23), (.47, -.07)),
                  ((-.03, .20), (.05, .10), (.09, .00), (.13, -.08), (.20, -.13), (.29, -.14), (.38, -.12), (.47, -.07))),
        "turned": (((.31, .20), (.36, .06), (.34, -.12), (.22, -.27), (.04, -.34), (-.15, -.31), (-.30, -.20), (-.40, -.03)),
                   ((.31, .20), (.20, .15), (.12, .10), (.04, .06), (-.06, .02), (-.18, -.06), (-.29, -.06), (-.40, -.03))),
        "side": (((.36, .21), (.44, .05), (.41, -.13), (.27, -.27), (.07, -.32), (-.13, -.27), (-.30, -.14), (-.41, .06)),
                 ((.36, .21), (.24, .14), (.13, .08), (.03, .03), (-.08, .0), (-.19, -.01), (-.30, .01), (-.41, .06)))}

    def quiff(self) -> None:
        """One mass with lines that are combed from the brow to the tip."""
        turn = self.st.turn
        up, low = self.QUIFF["front" if turn < .1 else "side" if turn > .9 else "turned"]
        way = -1 if self.st.back and turn < .1 else 1
        at = lambda q: self.at(way * q[0] * self.wide, q[1])
        d = path([at(q) for q in (*up, *low[-2:0:-1])], True)
        lit, dark = mix(self.mark, (190, 104, 58), .42), mix(self.mark, INK, .50)

        def combed(p):
            for t, tone, wide, ends in ((.22, lit, 2.2, (1, 7)), (.46, dark, 1.4, (1, 8)), (.70, lit, 1.6, (2, 7))):
                p.line(path([at((lerp(a[0], b[0], t), lerp(a[1], b[1], t))) for a, b in list(zip(up, low))[ends[0]:ends[1]]]), FINE * wide, tone)
        self.st.part("quiff", "head", 56.4, lambda p: p.shape(d, self.mark, OUT, (-self.hh * .05, 0), 0, lambda: combed(p)))

    def tail(self) -> None:
        """Out from under the coat, and at the back out of its vent."""
        st, k = self.st, self.st.k
        fig, c, s = st.fig, st.view.c, st.view.s
        root = fig.y_hip - 2 * k
        low = fig.sole_y - 15 * k
        locks = []
        for out, back, end, wide in ((25, 25, 0, 5.6), (34, 21, -13, 4.8), (16, 21, -8, 5.0)):
            balls = []
            for i in range(26):
                t = i / 25
                l = out * k * t ** 1.4 + 3 * k * math.sin(t * math.pi * 1.6)
                z = -(8 + back * math.sin(min(1.0, t * 1.7) * math.pi / 2) - 5 * t ** 2) * k
                y = lerp(root, low + end * k, t) - 9 * k * math.sin(math.pi * min(1.0, t * 2.2)) * (t < .455)
                r = wide * k * (.62 + .62 * math.sin(math.pi * min(1.0, t * 1.1))) * (1 - t ** 3.4) + .5
                balls.append((l, z, y, r))
            locks.append(balls)
        place = lambda l, z: l * c + z * s
        discs = [[(place(l, z) / 40, y / 40, r / 40) for l, z, y, r in one] for one in locks]
        d = path([(x * 40, y * 40) for x, y in thin(outline(discs, .06), .07)], True)
        lit, dark = mix(self.mark, (190, 104, 58), .42), mix(self.mark, INK, .50)

        def strands(p):
            for one in locks:
                p.line(path([(place(l, z) - r * .35, y) for l, z, y, r in one[4:-3]]), FINE * 1.3, dark)
                p.line(path([(place(l, z) + r * .35, y) for l, z, y, r in one[3:17]]), FINE * 1.7, lit)
        coat = next((q for q in st.parts if q.name == "coat_lining"), None)
        z = 24.5 if st.back else 3.5
        st.part("tail", coat.bone if coat else "pelvis", z, lambda p: p.shape(d, self.mark, OUT, (-2.4 * k, 0), 0, lambda: strands(p)), attachment=coat.attachment if coat else None)

    def neck(self) -> None:
        """It is deep and it arches: the crest is at its back."""
        d = self.round([cone((0, -.06, .52, .30), (0, -.16, .92, .27)), cone((0, -.16, .92, .27), (0, -.14, 1.45, .29))], .05)
        # It has the place of a person's neck.
        self.st.parts[:] = [q for q in self.st.parts if q.name != "neck_upper"]
        self.st.part("horse_neck", "head", 26.5, lambda p: p.shape(d, mix(self.fur, COOL, .16), OUT, (-self.hh * .06, 0), 0))

    def paint(self):
        self.neck()
        self.tail()
        self.mane()
        self.quiff()
        super().paint()


class Crow(Pigeon):
    """Edgar Allan Crow, a raven. A heavy beak with a hook, bristles over it
    that are the moustache of the poet, a shaggy throat, and feathers that are
    combed to one side from a part."""
    HORN = (92, 86, 108)
    EYE_TONE = (238, 190, 104)
    BEAK = ((.26, .575, .155), (.66, .690, .030))
    LOWER = ((.26, .665, .085), (.58, .735, .024))

    def on_beak(self, p):
        # The upper line of the beak has the light.
        a, b = self.put(.02, .34 + .10 * self.reach, .50), self.put(.02, .28 + .26 * self.reach, .585)
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", FINE * 1.6, mix(self.HORN, (214, 210, 236), .55))

    def feather(self, p, root, tip, wide, tone, ink=IN * .8):
        """One feather from ``root`` to ``tip``: (l, z, v) each."""
        a, b = self.put(*root), self.put(*tip)
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = max(1e-6, math.hypot(dx, dy))
        nx, ny = -dy / n * wide * self.hh, dx / n * wide * self.hh
        m = (lerp(a[0], b[0], .45), lerp(a[1], b[1], .45))
        p.shape(path([a, (m[0] + nx, m[1] + ny), b, (m[0] - nx, m[1] - ny)], True), tone, ink, 0, 0)

    def marks(self, p):
        """The throat: rows of long feathers, blue over violet."""
        blue, violet = mix(self.fur, (84, 112, 196), .55), mix(self.fur, (140, 88, 184), .50)
        for row, (v, tone) in enumerate(((.96, violet), (.86, mix(blue, violet, .5)), (.76, blue))):
            for i in range(-5, 6):
                a = math.radians((i + .5 * (row % 2)) * 26)
                l, z = .34 * math.sin(a), -.07 + .34 * math.cos(a)
                if self.depth(l, z) > -.06:
                    self.feather(p, (l * .92, z, v - .10), (l * 1.06, z + .02, v + .125), .052, tone, FINE)

    def front(self):
        def bristles(p):
            tone = mix(self.fur, INK, .35)
            for s in (-1, 1):
                if self.depth(s * .5, .3) < -.05:
                    continue
                for tip in ((.24, .33, .72), (.27, .27, .655), (.20, .42, .655)):
                    self.feather(p, (s * .045, .30, .52), (s * tip[0], tip[1], tip[2]), .040, tone, FINE)
        self.st.part("facial_hair", "head", 55.0, bristles)

    #: Feathers from the part over his left eye: (root, tip, half width),
    #: with the one that lies on top last.
    COMBED_FEATHERS = (((.15, -.20, .06), (.10, -.62, .40), .095), ((.18, -.02, .06), (.50, -.16, .46), .080), ((.18, .10, .08), (.46, .08, .30), .070),
                       ((.15, -.14, .04), (-.30, -.52, .44), .120), ((.17, .00, .03), (-.55, -.16, .42), .125), ((.18, .12, .06), (-.52, .10, .30), .110), ((.18, .20, .11), (-.36, .30, .20), .080))

    def crest(self):
        """Feathers that are combed over the crown to his right, from a part."""
        tone, rib = mix(self.fur, INK, .22), mix(self.fur, (176, 182, 236), .45)

        def comb(p):
            rows = self.COMBED_FEATHERS if self.st.front else self.COMBED_FEATHERS[::-1]
            for root, tip, wide in rows:
                self.feather(p, root, tip, wide, tone, IN)
                a, b = self.put(*(lerp(m, n, .22) for m, n in zip(root, tip))), self.put(*(lerp(m, n, .80) for m, n in zip(root, tip)))
                p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", FINE, rib)
        self.st.part("quiff", "head", 56.4, comb)

    def paint(self):
        super().paint()
        self.crest()


PORTRAITS: Dict[str, Type[Beast]] = {"will_force": WillForce, "edgar_crow": Crow}

__all__ = ["PORTRAITS", "Crow", "WillForce"]
