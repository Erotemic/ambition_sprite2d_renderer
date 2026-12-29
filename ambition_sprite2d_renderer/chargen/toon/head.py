"""The head and the face.

There is one head, and the views are of it: a feature has one place in three
dimensions, and each view turns it (``Head``). Never give a view its own place
for a thing: then the views are of different people.

The nose, the brows and the mouth are large: a face must read when the person
is 110 pixels tall. An eye is an opening between two lids with a dark iris (``eyes``).
"""

from __future__ import annotations

import math
from dataclasses import replace

from ...authoring.toon_pen import blend, oval, path, poly
from ..face import FACES, NEUTRAL, TALKING, VISEMES, brows_part, eyes_part, mouth_part, with_viseme
from .stage import FINE, IN, INK, LIT, OUT, Stage, lerp, mix, rgb, vivid

#: What a jaw does to (the cheek, the corner, the chin): wider or narrower.
JAWS = {"round": (1.0, 1.0, 0.0), "square": (1.07, 1.24, 0.0), "pointed": (.93, .74, .03), "long": (.93, .90, .09), "wide": (1.14, 1.20, -.02)}
#: (length out of the face, height, width, how far the tip hangs, the hump of
#: its bridge, how round its tip is)
#: They are small and round, as most noses are. A person who is to have a large
#: nose says so in the record (``face.nose_projection_scale``, 1.6 or more).
NOSES = {"straight": (.115, .20, .080, .008, .0, .9), "broad": (.105, .19, .125, .005, .0, 1.0), "long": (.145, .23, .080, .018, .003, .8), "hooked": (.140, .23, .085, .045, .016, .8),
         "button": (.092, .15, .086, -.006, -.010, 1.0), "upturned": (.105, .16, .080, -.032, -.012, .9)}
#: The white face of a mime.
MIME = (250, 248, 246)
#: The neutral brow of a person: (raise, inner end, outer end, weight).
BROWS = {"straight": (0, 0, 0, 1.0), "arched": (.45, -.1, -.15, .85), "angled": (-.1, -.55, .3, 1.05), "soft": (.15, .4, -.25, .9), "heavy": (-.3, -.12, 0, 1.6)}
#: An eye: how far its outer corner is over the inner one, the height of the
#: upper and of the lower lid over and under its middle, and where the upper
#: lid is highest (+ is out).
EYES = {"almond": (.16, .92, .74, .06), "round": (.06, 1.0, .84, 0), "narrow": (.16, .80, .62, .10), "hooded": (.04, .82, .74, .16),
        "downturned": (-.14, .92, .72, -.06), "upturned": (.34, .90, .70, .14)}
MOUTHS = {"neutral": (0.0, 0.0), "smile": (.62, 0.0), "frown": (-.62, 0.0), "smirk": (.30, .75)}


class Head:
    """One head, and where each place of it is in one view.

    A level ``v`` of the head has a half width, a front and a back
    (``section``). Every outline and every feature is a place on these
    sections, turned to the view, so the views are of the same head. Lengths
    are in head heights: ``l`` to the character's left, ``z`` to the front.
    """

    #: The white of the eye. Some animals have a colour here.
    EYE_TONE = (255, 252, 244)
    #: A form of ``EYES`` in the place of the one of the record, and the size
    #: of the iris: an animal's eye is round and dark.
    EYE_FORM = None
    IRIS_SIZE = 1.0

    def iris(self):
        """Dark at its colour, or on a small screen it is a pale eye."""
        return mix(rgb(self.st.spec.palette.eyes), INK, .12)

    def __init__(self, st: Stage):
        fig, f = st.fig, st.spec.face
        self.st, self.hh = st, fig.hh
        r = fig.head.section(fig.fy(.45))
        self.cx = st.p((0.0, fig.fy(.5), r.cz * .5))[0]
        self.wide = {"slim": .93, "heavy": 1.10}.get(st.spec.base.split("_")[0], 1.0) * f.jaw_width ** .5 * 1.05
        # A three-quarter face is drawn a little nearer to the front than the
        # body, so that its far eye has room.
        yaw = st.view.yaw if not .1 < st.turn < .9 else 38.0 if st.front else 142.0
        self.yaw, self.c, self.s = yaw, math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        self.t = {0: 0.0, 1: .52, 2: 1.0}[round(st.turn * 2 - .15)]
        heavy = min(1.0, st.spec.body.belly)
        cheek, corner, drop = JAWS[f.jaw]
        cheek, corner, drop = cheek * (1 + .10 * heavy), corner * (1 + .34 * heavy), drop * f.chin
        self.heavy, self.corner, self.drop = heavy, corner, drop
        self.chin = (.325 + .16 * (JAWS[f.jaw][1] - 1) + .035 * (f.chin - 1), .915 + drop)
        self.low = 1.0 + drop
        self._w = ((0, 0), (.012, .16), (.035, .25), (.09, .335), (.17, .40), (.27, .428), (.38, .435), (.48, .432), (.58, .42 * cheek), (.76, .375 * (cheek + corner) / 2), (.94 + drop, .235 * corner), (self.low, 0))
        x, y = self.chin
        self._f = ((0, -.02), (.012, .11), (.035, .20), (.08, .275), (.14, .325), (.28, .358), (.42, .345), (.665, .350), (.757, .340), (.842, .322), (y - .035, x + .012), (y + .050, x - .010), (self.low, .08))
        self._b = ((0, -.02), (.012, -.14), (.035, -.23), (.08, -.325), (.17, -.425), (.30, -.48), (.43, -.478), (.56, -.43), (.71, -.245), (.80 + drop * .6, -.12 - .04 * (corner - 1)), (.93 + drop, .02), (self.low, .08))
        self.points = self.outline_points()

    #: How tall a hat is on this head.
    HAT_TALL = 1.0

    def hat_seat(self):
        """The two ends of the edge of a hat, where the outline of this head
        does not give them (``hair.seat``)."""
        return None

    # The solid.

    def section(self, v: float):
        """(half width, front, back) at the level ``v``."""
        v = max(0.0, min(self.low, v))

        def read(table):
            for a, b in zip(table, table[1:]):
                if v <= b[0]:
                    return lerp(a[1], b[1], (v - a[0]) / (b[0] - a[0]))
            return table[-1][1]
        return read(self._w), read(self._f), read(self._b)

    def ring(self, a: float, v: float, grow: float = 1.0, level=None):
        """The place at the angle ``a`` round the head (0 is forward, 90 the
        left), on the screen in head heights. ``grow`` is for what stands off
        the skull; ``level`` puts it at another height than its section."""
        w, front, back = self.section(v)
        r, mid = math.radians(a), (front + back) / 2
        n = 2 / 2.5 if math.cos(r) > 0 else 1.0  # a face is flatter than the back of a head
        l = w * math.copysign(abs(math.sin(r)) ** n, math.sin(r))
        z = mid + (front - back) / 2 * math.copysign(abs(math.cos(r)) ** n, math.cos(r))
        l, z = l * grow, -.06 + (z + .06) * grow
        return self.turned(l, z), .45 + (v - .45) * grow if level is None else level

    def turned(self, l: float, z: float) -> float:
        return (l * self.c + z * self.s) * self.wide

    def off(self, l: float, z: float) -> float:
        """As ``turned``, for a nose: what stands off the face is turned more
        in the three-quarter view, or a long nose there has no length."""
        face = min(z, .35)
        return self.turned(l, face) + (z - face) * self.wide * (.88 if .1 < abs(self.s) < .9 and self.st.front else self.s)

    def rim(self, v: float, grow: float = 1.0, level=None):
        """The two edges of the head at a level: (x, y, angle), back and front."""
        found = [(*self.ring(a, v, grow, level), a) for a in range(-180, 180, 6)]
        return min(found), max(found)

    def outline_points(self, grow: float = 1.0):
        levels = [.035, .15, .30, .46, .58, .70, .80 + self.drop * .5, .90 + self.drop, .965 + self.drop]
        rims = [self.rim(v, grow) for v in levels]
        far = [(x, y) for _, (x, y, _a) in rims]
        if self.st.front and .1 < self.st.turn < .9:
            # The far side of a face goes in at the eye and out at the cheek.
            far[3], far[4] = (far[3][0] - .016, far[3][1]), (far[4][0] + .010, far[4][1])
        near = [(x, y) for (x, y, _a), _ in rims]
        return [self.ring(0, 0, grow), *far, self.ring(0, self.low, grow), *reversed(near)]

    def face(self, l: float, v: float, out: float = 0.0):
        """A place on the face ``l`` to the left, on the screen (cm)."""
        w, front, back = self.section(v)
        mid, depth = (front + back) / 2, (front - back) / 2
        # The eyes and the corners of the mouth are well behind the nose.
        z = mid + depth * (1 - min(.98, abs(l) / max(w, .01)) ** 1.7) ** .59
        return self.at(self.turned(l, z + out), v)

    def on(self, alpha: float, v: float, out: float = 0.0):
        return self.face(.40 * math.sin(math.radians(alpha)), v, out)

    def eye(self, s: int):
        """(angle, x, y, size) of the eye on the side ``s``."""
        a = s * 25 * self.st.spec.face.eye_spacing
        return a, *self.on(a, .482, -.04), 1.0

    def brow(self, alpha: float, v: float):
        return self.on(alpha, v, .012)

    def mouth(self, p, e, skin, line) -> None:
        mouth(p, self, e, skin, line)

    #: The side of an eye that is drawn behind the head, or 0.
    behind = 0
    #: How far over their usual place the eyes are painted.
    eye_up = 0.0

    def eyes(self, p, e, skin, sides=(-1, 1)) -> None:
        eyes(p, self, e, skin)

    def blink(self, p, skin, sides=(-1, 1)) -> None:
        blink(p, self, skin)

    # The features.

    def nose(self):
        """(length, height, width, hang, hump, roundness) of this nose."""
        f = self.st.spec.face
        long, tall, wide, hang, hump, tip = NOSES[f.nose]
        size = f.nose_size
        return long * size * f.nose_projection_scale, tall * size * f.nose_length_scale, wide * size * f.nose_width_scale, hang * size, hump * size, tip

    def ridge(self):
        """The nose from its root over its tip to the lip: (z, v, half width).
        The side view shows z, the front the half width, and the others both.
        The bridge is short and the tip is a ball: a small tip is a spike from
        the side."""
        long, tall, wide, hang, hump, tip = self.nose()
        root, base = .665 - tall * .92, .665
        r = .040 + wide * .20 + .016 * tip
        x = .350 + max(long * .74 - r * .55, r * .35)
        y = min(base - r * .62, base - .052 + hang * .8)
        return [(.340, root, .010), (lerp(.340, x, .42) + hump, lerp(root, y - r, .55) - hump * .5, .020), (x - r * .10, y - r * .92, r * .42), (x + r * .66, y - r * .62, r * .62),
                (x + r * .92, y + r * .10, r * .72), (x + r * .52, y + r * .74, r * .62), (x - r * .35, y + r * .90, r * .40), (.352, base + .008, .0)]

    def profile(self):
        """The outline from the side: one line over the forehead, the nose,
        the lips and the chin, and back under the jaw."""
        lip, heavy = .5 + .5 * self.st.spec.face.lips, self.heavy
        x, y = self.chin
        mouth = [(.352 + .034 * lip, .722), (.340, .757), (.348 + .020 * lip, .797), (.318, .842)]
        jaw = [(x + .012, y - .035), (x - .010, y + .050), (x - .11, y + .072 + .05 * heavy), (.06, .915 + self.drop * .7 + .10 * heavy),
               (-.11 - .04 * (self.corner - 1), .80 + self.drop * .6 + .06 * (self.corner - 1) + .05 * heavy), (-.245, .71)]
        skull = [(-.43, .56), (-.48, .30), (-.30, .07), (-.02, 0), (.20, .035), (.325, .14), (.358, .28)]
        self.lips = self.at(mouth[1][0] * self.wide, mouth[1][1])
        return [self.at(a * self.wide, b) for a, b in [*skull, *[(z, v) for z, v, _ in self.ridge()], *mouth, *jaw]]

    def at(self, x: float, y: float):
        """A place in head heights, on the screen (cm)."""
        return (self.cx + x * self.hh, self.st.fig.crown + y * self.hh)

    def outline(self):
        return [self.at(*q) for q in self.points]

    def crown_at(self):
        """How far the top of this head is from that of a person, on the screen."""
        return 0.0, 0.0

    def edge(self, y: float):
        """The back and the front of the head's outline at the height ``y``."""
        xs = [a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) for a, b in zip(self.points, self.points[1:] + self.points[:1])
              if (a[1] - y) * (b[1] - y) <= 0 and a[1] != b[1]]
        return min(xs), max(xs)

    # What a hat goes over.

    #: How far over a person's the band of a hat is on this head.
    HAT_UP = 0.0

    def skull_edge(self, y: float):
        """The two sides of the skull at the height ``y``, or None over it."""
        return self.edge(y) if self.skull_top() < y < self.low else None

    def skull_top(self) -> float:
        return min(y for _x, y in self.points)

    def seen(self, alpha: float) -> float:
        """How much of a feature at ``alpha`` faces the eye, 0 to 1."""
        return max(0.0, math.cos(math.radians(alpha + self.yaw)))


def skin_of(st: Stage):
    return vivid(st.spec.palette.skin, 1.12)


def draw(st: Stage) -> None:
    h, f, skin = Head(st), st.spec.face, skin_of(st)
    st.head = h
    hh = h.hh
    age = st.spec.body.age
    line = mix(skin, INK, .55)

    def ear(p, alpha):
        if h.seen(alpha) < .1 and st.turn > .1:
            return
        x, y = h.at(h.turned(math.copysign(h.section(.50)[0] + .012, alpha), -.075), .50)
        w, t = hh * .072 * f.ears * lerp(.8, 1.0, st.turn), hh * .105 * f.ears
        p.shape(oval(x, y, w, t), skin, OUT * .85, 0, 0)
        p.line(f"M {x + w * .1},{y - t * .5} q {-w * .75},{t * .45} 0,{t * .95}", FINE, line)

    def head(p):
        if st.turn < .9:
            ear(p, 90)
        if st.turn < .1:
            ear(p, -90)

        def marks():
            if not st.front:
                return
            for s in (-1, 1):
                if h.seen(s * 42) > .25:
                    x, y = h.on(s * 40, .66, -.07)
                    if f.cheek_color:
                        p.fill(oval(x, y, hh * .085 * h.seen(s * 42), hh * .055), mix(skin, (226, 70, 80), f.cheek_color))
                    if age > .55:
                        a = h.on(s * 33, .535)
                        p.line(f"M {a[0] - hh * .05 * h.seen(s * 33)},{a[1]} q {hh * .05 * h.seen(s * 33)},{hh * .035} {hh * .10 * h.seen(s * 33)},0", FINE, line, .7)
                    if age > .45 or st.spec.body.belly > .5:
                        a, b = h.on(s * 19, .68), h.on(s * 27, .79)
                        p.line(f"M {a[0]},{a[1]} Q {b[0]},{lerp(a[1], b[1], .35)} {b[0]},{b[1]}", FINE, line, .8)
            if st.spec.body.belly > .55:
                a, b = h.on(-24, .965), h.on(24, .965)
                p.line(f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2},{a[1] + hh * .045} {b[0]},{b[1]}", FINE, line)
            if st.spec.hair.facial == "stubble":
                p.fill(path([h.at(*h.ring(a, v)) for a, v in ((-86, .60), (-50, .70), (-22, .70), (0, .685), (22, .70), (50, .70), (86, .60))] + [h.at(.6, .8), h.at(.5, 1.2), h.at(-.5, 1.2), h.at(-.3, .95)]) + " Z", mix(skin, st.spec.palette.hair, .42), .8)
        side = st.front and st.turn > .9

        def lips():
            marks()
            if side and st.fig.female:
                x, y = h.lips
                p.fill(oval(x + hh * .02, y, hh * .052, hh * .056), mix(skin, (196, 40, 70), .62))
        p.shape(path(h.profile() if side else h.outline(), True), skin, OUT, (-hh * .13, 0), LIT, lips)
        if st.turn > .1:
            ear(p, -90 if st.turn > .9 else -86)
    st.part("head", "head", 50.0, head)
    if f.makeup == "mime":
        # The paint covers the nose and the lids too.
        skin, line = MIME, mix(MIME, INK, .55)
    if st.front:
        st.part("nose", "head", 55.0, lambda p: nose(p, h, skin, line))
        faces(st, h, skin, line)


def nose(p, h: Head, skin, line) -> None:
    hh, wide = h.hh, h.nose()[2]
    if h.st.turn > .9:
        # The nose is in the profile. Its wing and a little colour are here.
        x, y = h.at((.350 + wide * .10) * h.wide, .650)
        p.line(f"M {x - hh * .020},{y - hh * .050} C {x - hh * .060},{y - hh * .038} {x - hh * .056},{y + hh * .010} {x - hh * .016},{y + hh * .004}", FINE * 1.1)
        return
    put = lambda l, z, v: h.at(h.off(l, z), v)
    ridge = h.ridge()
    under = ridge[6][1] + .008
    near = [put(-wide * .38, .352, max(.672, under)), put(-wide * .98, .335, .650), put(-wide * .80, .345, .598)]
    if h.st.turn < .1:
        # From the front: a ball with two wings.
        far = [put(wide * .80, .345, .598), put(wide * .98, .335, .650), put(wide * .38, .352, max(.672, under))]
        top = [put(s * wide * .36, .34, lerp(ridge[0][1], .60, .45)) for s in (-1, 1)]
        p.fill(path([top[1], *far, *near, top[0]]) + " Z", mix(skin, (226, 70, 80), .16))
        p.line(path([*far, *near]), IN)
        return
    # The far side of the ridge from under the eye, the tip, and the near wing.
    line_ = [put(w, z, v) for z, v, w in ridge[1:7]] + near
    p.fill(path(line_) + " Z", mix(skin, (226, 70, 80), .13))
    # A small nose with a heavy line is a blot.
    p.line(path(line_[1:]), IN * .9)


def neutral_of(st: Stage):
    """The face a person has at rest, from the record."""
    f = st.spec.face
    raised, inner, outer, _ = BROWS[f.brow]
    smile, skew = MOUTHS[f.mouth]
    age = st.spec.body.age
    return replace(NEUTRAL, brow_raise=raised, brow_inner=inner, brow_outer=outer, smile=smile, skew=skew, lid=.02 + .16 * age)


def faces(st: Stage, h: Head, skin, line) -> None:
    rest = neutral_of(st)
    near = tuple(s for s in (-1, 1) if s != h.behind)
    hair = st.spec.palette.hair
    brow = mix(hair, INK, .45) if sum(rgb(hair)) > 330 else mix(hair, INK, .25)
    weight = BROWS[st.spec.face.brow][3] * (.9 if st.fig.female else 1.15)
    for name, e in FACES.items():
        if name == "neutral" or name.startswith("look_"):
            e = replace(rest, gaze=e.gaze, lid=max(rest.lid, e.lid), brow_raise=rest.brow_raise + e.brow_raise)
        shown = int(name == "neutral")
        st.part(eyes_part(name), "head", 54.2 + h.eye_up, lambda p, e=e: h.eyes(p, e, skin, near), channel=eyes_part(name) + "_vis", shown=shown)
        if h.behind:
            st.part(eyes_part(name) + "_far", "head", 49.7, lambda p, e=e: h.eyes(p, e, skin, (h.behind,)), channel=eyes_part(name) + "_vis", shown=shown)
        st.part(brows_part(name), "head", 55.4, lambda p, e=e: brows(p, h, e, brow, weight), channel=brows_part(name) + "_vis", shown=shown)
    for name in TALKING:
        e = rest if name == "neutral" else FACES[name]
        for vis in VISEMES:
            st.part(mouth_part(name, vis), "head", 54.0, lambda p, e=with_viseme(e, vis): h.mouth(p, e, skin, line),
                    channel=mouth_part(name, vis) + "_vis", shown=int((name, vis) == ("neutral", "rest")))
    st.part("face_blink", "head", 55.2 + h.eye_up, lambda p: h.blink(p, skin, near), channel="face_blink_vis", shown=0)
    if h.behind:
        st.part("face_blink_far", "head", 49.8, lambda p: h.blink(p, skin, (h.behind,)), channel="face_blink_vis", shown=0)


def _sockets(h: Head):
    """(side, x, y, half width, half height) of each eye that shows."""
    f, hh = h.st.spec.face, h.hh
    for s in (-1, 1):
        a, x, y, size = h.eye(s)
        see = h.seen(a)
        if see < .2:
            continue
        yield s, x, y, hh * .082 * size * f.eye_size * lerp(.5, 1.0, see), hh * .088 * size * f.eye_size


def eyes(p, h: Head, e, skin) -> None:
    """An eye is an opening between two lids, not a ball on the face.

    The upper lid lies over the top of the iris and the lower lid is at its
    foot, so white shows only at its sides. White all round an iris, or an
    outline all round the eye, is a stare."""
    f = h.st.spec.face
    tilt, up, down, peak = EYES[h.EYE_FORM or f.eye_shape]
    for s, x, y, w, t in _sockets(h):
        w *= 1.14
        rise = t * up * (1 - 1.35 * max(0.0, e.lid) - .30 * min(0, e.lid))
        fall = t * down * (1 - .90 * e.squint)
        inner, outer = (x - s * w, y + t * (.10 + tilt * .5)), (x + s * w, y - t * (tilt - .04))
        # The control points of the two lids. The upper one is highest at ``peak``.
        a, b = x - s * w * (.80 - peak), x + s * w * (.80 + peak)
        top = f"C {a},{y - rise * 1.36} {b},{y - rise * 1.36} {outer[0]},{outer[1]}"
        low = f"C {x + s * w * .62},{y + fall * 1.36} {x - s * w * .52},{y + fall * 1.36} {inner[0]},{inner[1]}"
        d = f"M {inner[0]},{inner[1]} {top} {low} Z"
        r = t * .66 * f.iris_scale * (.45 + .55 * e.pupil) * h.IRIS_SIZE
        px = x + (e.gaze[0] * h.c + .55 * h.s) * w * .42
        # It looks out from under the lid.
        py = y - t * .02 - e.gaze[1] * t * .34

        def ball():
            p.fill(oval(px, py, r * .94, r * 1.10), h.iris())
            p.fill(oval(px, py, r * .60, r * .74), INK)
            # The lid throws a shade on the ball.
            p.fill(f"M {inner[0]},{inner[1]} {top} L {outer[0]},{outer[1] + t * .16} C {b},{y - rise * 1.36 + t * .22} {a},{y - rise * 1.36 + t * .22} {inner[0]},{inner[1] + t * .10} Z", (84, 40, 104), .30)
            p.fill(oval(px + r * .34, py - r * .34, r * .27), (255, 255, 255))
        p.shape(d, h.EYE_TONE, 0, 0, 0, ball)
        # The lower lid is a soft line on its outer half. The upper one is the
        # line of the lashes, and it goes past the corner of the eye.
        p.line(f"M {x - s * w * .30},{y + fall * .92} Q {x + s * w * .55},{y + fall * 1.02} {outer[0]},{outer[1]}", FINE * .85, mix(skin, INK, .46))
        p.line(f"M {inner[0]},{inner[1]} {top}", IN * (1.15 if h.st.fig.female else 1.0))
        if h.EYE_FORM is None:
            crease = y - t * up * 1.02 - h.hh * .010
            p.line(f"M {x - s * w * .62},{crease + t * .16} Q {x + s * w * .2},{crease - t * .10} {x + s * w * .86},{crease + t * (.30 - tilt)}", FINE * .75, mix(skin, INK, .45), .8)
        if h.st.fig.female and not (s > 0 and h.st.turn > .1):
            # One lash, that goes on from the lid and ends in a point.
            (x0, y0), (x1, y1) = outer, (outer[0] + s * w * .40, outer[1] - t * .34)
            p.fill(path([(x0 - s * w * .34, y0 - t * .44), (x0 - s * w * .02, y0 - t * .24), (x1, y1), (x0 + s * w * .10, y0 + t * .10), (x0 - s * w * .10, y0 + t * .06)]) + " Z", INK)


def blink(p, h: Head, skin) -> None:
    lid = mix(skin, (84, 40, 104), .06)
    for s, x, y, w, t in _sockets(h):
        w *= 1.14
        p.fill(oval(x + s * w * .06, y - t * .04, w * 1.16, t * 1.16), lid)
        d = f"M {x - w},{y + t * .18} Q {x},{y + t * .86} {x + w},{y + t * .18}"
        p.line(d, IN * 1.15)


def brows(p, h: Head, e, colour, weight) -> None:
    hh, f = h.hh, h.st.spec.face
    for s in (-1, 1):
        # The heaviest brows meet over the nose.
        inner, outer = s * (2 if f.brow_weight >= 1.8 else 11), s * 47
        if h.seen(s * 24) < .2 or s == h.behind:
            continue
        skew = e.skew * .02 if s > 0 else 0
        y = .335 - f.brow_height - e.brow_raise * .050 - skew
        a, b, c = h.brow(inner, y - e.brow_inner * .052), h.brow(s * 28, y - .028), h.brow(outer, y + .012 - e.brow_outer * .045)
        t = hh * .027 * weight * min(1.7, f.brow_weight)
        d = path([(a[0], a[1] - t), (b[0], b[1] - t * 1.05), (c[0], c[1] - t * .1), (b[0], b[1] + t), (a[0], a[1] + t * 1.1)], True)
        p.shape(d, colour, FINE * .8, 0, 0)


def mouth(p, h: Head, e, skin, line) -> None:
    f, hh = h.st.spec.face, h.hh
    span = 21 * f.mouth_width * (1 + e.wide) * (1 - .45 * e.round)
    v = .800
    left, right = h.on(-span, v - e.smile * .030), h.on(span, v - e.smile * .030 - e.skew * .038)
    mid = h.on(0, v + e.smile * .026)
    yaw = h.st.view.yaw
    if yaw > 80:
        # From the side the mouth goes from between the lips to one corner.
        right = (h.lips[0] - OUT * .3, h.lips[1])
        left = (right[0] - hh * .135 * f.mouth_width * (1 + e.wide) * (1 - .4 * e.round), right[1] - e.smile * hh * .042 + hh * .004)
        mid = ((left[0] + right[0]) / 2, right[1] + e.smile * hh * .012)
    gap = e.open * hh * .150
    if gap < hh * .012:
        p.line(f"M {left[0]},{left[1]} Q {mid[0]},{2 * mid[1] - (left[1] + right[1]) / 2} {right[0]},{right[1]}", IN * 1.25, INK)
        if yaw > 80:
            return
        if h.st.fig.female:
            # The lower lip.
            p.line(f"M {lerp(left[0], right[0], .3)},{mid[1] + hh * .036} Q {mid[0]},{mid[1] + hh * .052} {lerp(left[0], right[0], .7)},{mid[1] + hh * .036}", IN * f.lips, mix(skin, (196, 40, 70), .55))
        elif f.lips:
            p.line(f"M {lerp(left[0], right[0], .34)},{mid[1] + hh * .046} L {lerp(left[0], right[0], .66)},{mid[1] + hh * .046}", FINE * (.4 + .6 * f.lips), line, .6)
        return
    top = f"M {left[0]},{left[1]} Q {mid[0]},{mid[1] - gap * .30} {right[0]},{right[1]}"
    if yaw > 80:
        # Open from the side: a wedge that is widest at the lips.
        gap *= .72
        d = f"M {left[0]},{left[1]} Q {mid[0]},{mid[1] - gap * .5} {right[0]},{right[1] - gap * .42} L {right[0]},{right[1] + gap * .62} Q {mid[0]},{mid[1] + gap * .85} {left[0]},{left[1]} Z"
        p.shape(d, (112, 26, 44), IN, 0, 0, lambda: p.fill(poly([(left[0], left[1] - gap), (right[0] + 2, right[1] - gap), (right[0] + 2, right[1] - gap * .16), (left[0], left[1])]), (255, 252, 240)) if e.teeth > .2 else None)
        return
    d = f"{top} C {right[0]},{right[1] + gap * .85} {lerp(mid[0], right[0], .5)},{mid[1] + gap} {mid[0]},{mid[1] + gap} C {lerp(mid[0], left[0], .5)},{mid[1] + gap} {left[0]},{left[1] + gap * .85} {left[0]},{left[1]} Z"

    def inside():
        if e.teeth > .2:
            p.fill(f"{top} L {right[0]},{right[1] + gap * .36} Q {mid[0]},{mid[1] + gap * .16} {left[0]},{left[1] + gap * .36} Z", (255, 252, 240))
        p.fill(oval(mid[0], mid[1] + gap * .98, abs(right[0] - left[0]) * .30, gap * .42), (226, 92, 100))
    p.shape(d, (112, 26, 44), IN, 0, 0, inside)


__all__ = ["Head", "blend", "draw", "skin_of"]
