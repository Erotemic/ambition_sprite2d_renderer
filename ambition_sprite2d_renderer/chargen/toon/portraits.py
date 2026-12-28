"""Heads that only one character has.

A main character does not share a head with the other animals of the species.
A record names its own head (``head.portrait``); ``PORTRAITS`` has them all.
"""

from __future__ import annotations

import math
from typing import Dict, Type

from ...authoring.toon_pen import path
from .beast import CREAM, Beast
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


PORTRAITS: Dict[str, Type[Beast]] = {"will_force": WillForce}

__all__ = ["PORTRAITS", "WillForce"]
