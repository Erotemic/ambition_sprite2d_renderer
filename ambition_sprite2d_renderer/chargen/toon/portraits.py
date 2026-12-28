"""Heads that only one character has.

A main character does not share a head with the other animals of the species.
A record names its own head (``head.portrait``); ``PORTRAITS`` has them all.
"""

from __future__ import annotations

import math
from typing import Dict, Type

from ...authoring.toon_pen import path, poly
from .beast import CREAM, Bear, Beast, Finch, Pigeon
from .solid import both, cone, outline, thin
from .stage import COOL, FINE, IN, INK, LIT, OUT, lerp, mix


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


class AgathaGrizzly(Bear):
    """A grizzly of a great age, who writes murder mysteries: white in the
    muzzle and round the eyes, and a set of white curls between her ears."""
    #: Her ears come out through her curls.
    COMBED = True

    def horns_up(self):
        return [[(.325, -.05, .095, .125), (.355, -.05, .045, .135), (.372, -.05, .010, .130)]]

    def marks(self, p):
        self.pale = mix(self.fur, (238, 228, 214), .74)
        if self.st.front:
            for s in (-1, 1):
                if self.depth(s * .3, .3) > .05:
                    p.fill(self.round([[(s * .20, .26, .44, .135)]], 0), mix(self.fur, (238, 228, 214), .36))
        super().marks(p)

    def curls(self) -> None:
        rows = (((-.23, .00), (-.12, -.07), (0, -.10), (.12, -.07), (.23, .00)), ((-.19, .09), (-.07, .06), (.07, .06), (.19, .09)))
        spots = []
        for i, row in enumerate(rows):
            for j, (l, v) in enumerate(row):
                for z in ((.17, .05, -.07, -.19, -.30) if i == 0 else (.26,)):
                    if i and not self.st.front:
                        continue
                    x, y = self.put(l, z, v - .04 * (1 - abs(z + .07) / .25))
                    spots.append((x, y, self.hh * (.088 + .012 * (j % 2))))
        self.st.part("quiff", "head", 56.4, lambda p: p.puffs(spots, self.mark, OUT * .5, FINE * 1.2, shine=.4))

    def paint(self):
        super().paint()
        self.curls()


class StanleyCubrick(Beast):
    """A man whose head is a cube: a face on its front, his curls as a slab on
    its top, and his beard round its lower half. Its edges are sharp."""
    HALF, TOP, LOW = .43, .06, .97
    EYE = (24.0, (.19, .43, .43), 1.0)
    TICKS = ()
    PHILTRUM = False

    def vertex(self, l, z, v):
        """A corner of the cube. A turn shows two faces, and the eye is a
        little over them, so the top shows."""
        return self.at(self.turned(l, z), v + .11 * self.depth(l, z) * (1 if v < .5 else .35))

    def skull(self):
        # What a hat, a band and the glasses need: the size of the cube.
        n = self.HALF
        return [[(l, z, v, .02) for l in (-n, n) for z in (-n, n) for v in (self.TOP, self.LOW)]]

    def brow(self, alpha, v):
        s = 1 if alpha > 0 else -1
        return self.put(s * (.19 + (abs(alpha) - 27) / 18 * .085), .43, .43 + (v - .475))

    def faces_(self):
        """(name, its four corners) of the sides that the eye sees, far first."""
        n, a, b = self.HALF, self.TOP, self.LOW
        sides = {"front": ((-n, n), (n, n)), "right": ((-n, -n), (-n, n)), "left": ((n, n), (n, -n)), "back": ((n, -n), (-n, -n))}
        out = []
        for name, (p, q) in sides.items():
            see = self.depth((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if see > .04:
                out.append((see, name, [(*p, a), (*q, a), (*q, b), (*p, b)]))
        return [(name, quad) for _see, name, quad in sorted(out)]

    def band(self, quad, v0, v1, wave=0.0):
        """A part of a side, from the height ``v0`` to ``v1``. ``wave`` is how
        much its upper edge goes up and down."""
        (l0, z0, _), (l1, z1, _) = quad[0], quad[1]
        n = 12
        top = [self.vertex(lerp(l0, l1, i / n), lerp(z0, z1, i / n), v0 + (wave if i % 2 else 0)) for i in range(n + 1)]
        return top + [self.vertex(l1, z1, v1), self.vertex(l0, z0, v1)]

    def paint(self):
        st, n = self.st, self.HALF
        hair, dark = self.mark, mix(self.mark, INK, .35)

        def cube(p):
            for name, quad in self.faces_():
                shade = 0 if name == "front" or st.turn < .1 or name == "back" else .16
                skin = mix(self.fur, COOL, shade)
                p.shape(poly([self.vertex(*q) for q in quad]), skin, OUT, 0, 0)
                beard = mix(hair, COOL, shade)
                if name == "front":
                    # Round the mouth, and up to the ears.
                    (l0, z, _), (l1, _, _) = quad[0], quad[1]
                    edge = [(l0, .54), (lerp(l0, l1, .10), .60), (lerp(l0, l1, .24), .67), (lerp(l0, l1, .5), .645), (lerp(l0, l1, .76), .67), (lerp(l0, l1, .90), .60), (l1, .54)]
                    p.shape(poly([*[self.vertex(l, z, v) for l, v in edge], self.vertex(l1, z, self.LOW), self.vertex(l0, z, self.LOW)]), beard, IN, 0, 0)
                elif name == "back":
                    p.shape(poly(self.band(quad, self.TOP, .74)), hair, OUT, 0, 0)
                else:
                    ahead = quad[0] if quad[0][1] > 0 else quad[1]
                    behind = quad[1] if ahead is quad[0] else quad[0]
                    at = lambda t, v: self.vertex(ahead[0], lerp(ahead[1], behind[1], t), v)
                    p.shape(poly([at(0, .54), at(.30, .50), at(.36, .30), at(.40, self.TOP), at(1, self.TOP), at(1, .74), at(.62, .74), at(.52, self.LOW), at(0, self.LOW)]), beard, IN, 0, 0)
                    # An ear, which is a small square.
                    p.shape(poly([at(.36, .42), at(.54, .42), at(.54, .62), at(.36, .62)]), skin, IN, 0, 0)
                p.line(poly([self.vertex(*q) for q in quad]), OUT)
        st.part("head", "head", 50.0, cube)

        def slab(p):
            # The curls: a slab on the top that hangs a little over each side.
            m = n * 1.10
            spots = []
            for i in range(6):
                for j in range(6):
                    l, z = lerp(-m, m, i / 5), lerp(-m, m, j / 5)
                    # Each row is half a curl from the next one.
                    l += (j % 2 - .5) * m * .18
                    z += (i % 2 - .5) * m * .18
                    x, y = self.vertex(l, z, self.TOP - .10 - .025 * ((i + 2 * j) % 3))
                    spots.append((x, y, self.hh * (.112 + .012 * ((i + j) % 2))))
                    if (i in (0, 5) or j in (0, 5)) and self.depth(l, z) > -.05:
                        x, y = self.vertex(l, z, self.TOP + .02 + .035 * ((i + j) % 2))
                        spots.append((x, y, self.hh * (.095 + .014 * ((i + j) % 3))))
            p.puffs(spots, hair, OUT * .5, FINE, shine=.10)
        st.part("hair", "head", 55.5, slab)
        if st.front:
            self.front()

    def front(self):
        def features(p):
            # A nose that is a wedge, and a moustache in two halves.
            hh = self.hh
            a, b, c = self.put(0, .43, .47), self.put(0, .58, .615), self.put(0, .43, .645)
            if self.st.turn < .1:
                w = hh * .058
                p.shape(poly([(a[0] - w * .4, a[1]), (a[0] + w * .4, a[1]), (b[0] + w, b[1] + hh * .02), (b[0] - w, b[1] + hh * .02)]), mix(self.fur, (226, 70, 80), .12), IN, 0, 0)
            else:
                p.shape(poly([a, b, c, (c[0] - hh * .05 * self.c, c[1])]), mix(self.fur, (226, 70, 80), .12), IN, 0, 0)
            for s in (-1, 1):
                if self.depth(s * .2, .43) > .02:
                    q = [self.put(s * l, .45, v) for l, v in ((0, .665), (.10, .655), (.225, .735), (.10, .735), (0, .715))]
                    p.shape(poly(q), self.mark, IN * .9, 0, 0)
        self.st.part("nose", "head", 55.0, features)

    def mouth(self, p, e, skin, line):
        """An opening in the beard. It has corners too."""
        w = .115 * self.st.spec.face.mouth_width * (1 + .3 * e.wide)
        up, gap = .775, max(.030, e.open * .15)
        lift = .030 * e.smile
        q = [self.put(-w, .44, up - lift), self.put(0, .44, up + lift * .4), self.put(w, .44, up - lift), self.put(w * .8, .44, up + gap), self.put(-w * .8, .44, up + gap)]
        p.shape(poly(q), (112, 34, 48) if e.open > .05 else mix(self.fur, (190, 70, 80), .45), IN * .8, 0, 0)


class SweptFinch(Finch):
    """A finch whose cap is combed back: ribs along it, and the ends of the
    feathers stand off the nape."""
    #: The ends: (front, down, radius) from the root to the tip.
    ENDS = (((-.26, .15, .19), (-.62, .17, .025)), ((-.30, .30, .18), (-.60, .40, .020)))
    RIBS = (-.24, -.12, 0, .12, .24)

    def skull(self):
        # The throat goes into a collar, so it is short.
        return [[(0, -.05, .42, .42)], cone((0, -.05, .56, .365), (0, -.04, .80, .265), 5), *(cone(*((0, *q) for q in end), 8) for end in self.ENDS)]

    def marks(self, p):
        super().marks(p)
        tone = mix(mix(self.mark, INK, .08), INK, .36)
        for l in self.RIBS:
            line = []
            for i in range(13):
                a = math.radians(lerp(52, 158 if self.st.turn > .9 or self.st.back else 96, i / 12))
                r = math.sqrt(.40 ** 2 - l * l)
                line.append((l, -.05 + r * math.cos(a), .42 - r * math.sin(a)))
            seen = [self.put(*q) for q in line if self.depth(q[0], q[1]) - .5 * (q[2] - .42) > -.12]
            if len(seen) > 3:
                p.line(path(seen), FINE, tone)


class KenSparrow(SweptFinch):
    """A sparrow of the seminar room. His brown crown goes back at the temples
    as an old man's hair does, and he has broad brows."""
    CAP_EDGE = ((0, .215), (13, .195), (30, .115), (48, .15), (66, .30), (100, .47), (140, .62), (180, .66))
    HORN = (150, 146, 156)
    EYE = (27.0, (.210, .245, .465), 1.02)

    def marks(self, p):
        super().marks(p)
        if self.st.front:
            for s in (-1, 1):
                # The dark stroke behind the eye.
                q = [(.36, .10, .50), (.42, -.04, .52), (.40, -.18, .60), (.41, -.06, .60)]
                if self.depth(s * .41, -.04) > .02:
                    p.fill(path([self.put(s * l, z, v) for l, z, v in q], True), mix(self.fur, self.mark, .62))


class DennisFinch(SweptFinch):
    """Scout's maker: a sturdy house finch with an auburn crown that no comb
    can hold, and the red of it on his cheeks and throat."""
    CAP_EDGE = ((0, .275), (24, .215), (52, .27), (80, .38), (110, .50), (140, .62), (180, .67))
    HORN = (176, 170, 172)
    BEAK = ((.29, .585, .155), (.56, .700, .030))
    ENDS = (((-.20, .19, .19), (-.58, .06, .022)), ((-.27, .26, .19), (-.66, .24, .022)), ((-.30, .34, .17), (-.60, .44, .020)))

    def marks(self, p):
        red = mix(self.mark, (232, 96, 70), .42)
        if self.st.front:
            p.fill(self.round([cone((s * .10, .24, .72, .14), (s * .06, .16, .99, .17), 6) for s in (-1, 1)], .05), red)
        super().marks(p)


def _hull(points):
    """The outline round points on the screen."""
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in points))

    def half(run):
        out = []
        for q in run:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (q[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(q)
        return out[:-1]
    return half(pts) + half(pts[::-1])


class Spotlight(Beast):
    """A theatre lamp for a head: a can on a yoke, a lens where a face would
    be, and four barn doors round the lens."""
    FACE = False
    CENTRE, WIDE, BEHIND_, AHEAD = .47, .40, -.50, .34
    LAMP, GLASS, METAL = (62, 68, 84), (255, 214, 96), (136, 146, 164)

    def skull(self):
        return [cone((0, self.BEHIND_, self.CENTRE, .32), (0, self.AHEAD, self.CENTRE, self.WIDE), 8)]

    def lens(self, z, r, n=32):
        return [self.put(r * math.cos(t), z, self.CENTRE + r * math.sin(t)) for t in (i * math.tau / n for i in range(n))]

    def doors(self, p):
        for nx, ny in sorted(((0, -1), (1, 0), (-1, 0), (0, 1)), key=lambda q: self.depth(q[0], 0)):
            tx, ty, quad = -ny, nx, []
            for along, out in ((-.60, 0), (.60, 0), (.80, 1), (-.80, 1)):
                r = self.WIDE * (.98 + .42 * out)
                quad.append(self.put(nx * r + tx * along * self.WIDE, self.AHEAD + .30 * out, self.CENTRE + ny * r + ty * along * self.WIDE))
            lit = .9 * self.c > nx * self.s and self.st.front
            p.shape(poly(quad), mix(self.GLASS, (176, 120, 60), .45) if lit else mix(self.LAMP, INK, .3), IN, 0, 0)

    def paint(self):
        st, hh, mid = self.st, self.hh, self.CENTRE

        def yoke(p):
            for s in sorted((-1, 1), key=lambda s: self.depth(s, 0)):
                arm = path([self.put(0, -.06, 1.16), self.put(s * .47, -.06, .98), self.put(s * .47, -.06, mid)])
                p.line(arm, hh * .10 + OUT)
                p.line(arm, hh * .10 - OUT * .2, self.METAL)
        st.part("yoke", "head", 49.0, yoke)

        def can(p):
            if not st.front:
                self.doors(p)

            def fins():
                for i in range(4):
                    z = self.BEHIND_ + .16 + .12 * i
                    ring = [q for q in ((self.WIDE * math.cos(t), self.WIDE * math.sin(t)) for t in (j * math.tau / 40 for j in range(41))) if self.depth(q[0], 0) > (.02 if st.turn > .1 else 9)]
                    for side in (1, -1):
                        run = [self.put(l, z, mid + v) for l, v in ring if v * side >= 0]
                        if len(run) > 2:
                            p.line(path(run), FINE * 1.8, mix(self.LAMP, INK, .55))
            body = _hull([*self.lens(self.BEHIND_, .30), *self.lens(self.BEHIND_ + .14, self.WIDE), *self.lens(self.AHEAD, self.WIDE)])
            p.shape(poly(body), self.LAMP, OUT, (-hh * .10, 0), LIT, fins)
            x, y = self.put(0, -.10, mid - self.WIDE)
            p.shape(path([(x - hh * .07, y + hh * .02), (x - hh * .06, y - hh * .07), (x + hh * .06, y - hh * .07), (x + hh * .07, y + hh * .02)], False) + " Z", self.METAL, IN, 0, 0)
            if st.front:
                self.doors(p)
                if self.c > .1:
                    for r, tone, ink in ((1.0, mix(self.LAMP, INK, .35), IN), (.85, self.GLASS, IN), (.60, (255, 238, 164), FINE), (.33, (255, 252, 232), FINE)):
                        p.shape(poly(self.lens(self.AHEAD + .005, r * self.WIDE)), tone, ink, 0, 0)
            else:
                p.shape(poly(self.lens(self.BEHIND_, .30)), mix(self.LAMP, INK, .2), IN, 0, 0)
                p.shape(poly(self.lens(self.BEHIND_, .085)), (206, 66, 58), FINE, 0, 0)
        st.part("head", "head", 50.0, can)


PORTRAITS: Dict[str, Type[Beast]] = {"will_force": WillForce, "edgar_crow": Crow, "agatha_grizzly": AgathaGrizzly, "stanley_cubrick": StanleyCubrick,
                                     "ken_sparrow": KenSparrow, "dennis_finch": DennisFinch, "spotlight": Spotlight}

__all__ = ["PORTRAITS", "AgathaGrizzly", "Crow", "DennisFinch", "KenSparrow", "Spotlight", "StanleyCubrick", "WillForce"]
