"""The head and the face.

A head has a front outline and a side outline, each of the same points, in
parts of the head's height (0 is the crown and 1 the chin; x to the front). A
view between them is between them. The features stand on an egg inside the
outline (``Head.on``), so they turn together.

The nose, the brows and the mouth are large: a face must read when the person
is 110 pixels tall. An eye is an oval with a dark pupil, never a large iris.
"""

from __future__ import annotations

import math
from dataclasses import replace

from ...authoring.toon_pen import blend, oval, path, poly
from ..face import FACES, NEUTRAL, TALKING, VISEMES, brows_part, eyes_part, mouth_part, with_viseme
from .stage import FINE, IN, INK, LIT, OUT, Stage, lerp, mix, rgb, vivid

FRONT = ((0, 0), (.25, .035), (.40, .17), (.435, .38), (.42, .58), (.375, .76), (.235, .94), (0, 1.0),
         (-.235, .94), (-.375, .76), (-.42, .58), (-.435, .38), (-.40, .17), (-.25, .035))
SIDE = ((-.02, 0), (.20, .035), (.335, .15), (.365, .31), (.345, .46), (.36, .70), (.335, .92), (.18, .985),
        (.0, .92), (-.13, .79), (-.25, .71), (-.43, .56), (-.48, .30), (-.30, .07))
#: What a jaw does to (the cheek, the corner, the chin): wider or narrower.
JAWS = {"round": (1.0, 1.0, 0.0), "square": (1.07, 1.24, 0.0), "pointed": (.93, .74, .03), "long": (.93, .90, .09), "wide": (1.14, 1.20, -.02)}
#: (length out of the face, height, width, how far the tip hangs, the hump of
#: its bridge, how round its tip is)
NOSES = {"straight": (.19, .22, .078, .02, .0, .6), "broad": (.17, .20, .125, .01, .0, 1.0), "long": (.27, .25, .078, .03, .006, .5), "hooked": (.24, .25, .085, .075, .030, .6),
         "button": (.12, .14, .095, -.01, -.016, .9), "upturned": (.18, .17, .08, -.055, -.020, .7)}
#: The neutral brow of a person: (raise, inner end, outer end, weight).
BROWS = {"straight": (0, 0, 0, 1.0), "arched": (.45, -.1, -.15, .85), "angled": (-.1, -.55, .3, 1.05), "soft": (.15, .4, -.25, .9), "heavy": (-.3, -.12, 0, 1.6)}
MOUTHS = {"neutral": (0.0, 0.0), "smile": (.62, 0.0), "frown": (-.62, 0.0), "smirk": (.30, .75)}


class Head:
    """Where the head is, and its outline, in one view."""

    def __init__(self, st: Stage):
        fig, f = st.fig, st.spec.face
        self.st, self.hh = st, fig.hh
        r = fig.head.section(fig.fy(.45))
        self.cx = st.p((0.0, fig.fy(.5), r.cz * .5))[0]
        heavy = min(1.0, st.spec.body.belly)
        cheek, corner, chin = JAWS[f.jaw]
        cheek, corner = cheek * (1 + .10 * heavy), corner * (1 + .34 * heavy)
        self.wide = {"slim": .93, "heavy": 1.10}.get(st.spec.base.split("_")[0], 1.0) * f.jaw_width ** .5 * 1.05
        self.t = {0: 0.0, 1: .52, 2: 1.0}[round(st.turn * 2 - .15)]
        points = []
        for i, (a, b) in enumerate(zip(FRONT, SIDE)):
            x, y = lerp(a[0], b[0], self.t), lerp(a[1], b[1], self.t)
            low = i in (4, 5, 9, 10)
            if low:
                x *= cheek if i in (4, 10) else (cheek + corner) / 2
            if i in (6, 8):
                x *= corner
            if i in (6, 7, 8):
                y += chin * f.chin
            points.append((x * self.wide, y))
        self.points = points
        self.heavy, self.jaw = heavy, JAWS[f.jaw]

    def nose(self):
        """(length, height, width, hang, hump, roundness) of this nose."""
        f = self.st.spec.face
        long, tall, wide, hang, hump, tip = NOSES[f.nose]
        size = f.nose_size
        return long * size * f.nose_projection_scale, tall * size * f.nose_length_scale, wide * size * f.nose_width_scale, hang * size, hump * size, tip

    def profile(self):
        """The outline from the side: one line over the forehead, the nose,
        the lips and the chin, and back under the jaw."""
        f, (cheek, corner, drop) = self.st.spec.face, self.jaw
        long, tall, wide, hang, hump, tip = self.nose()
        lip = .5 + .5 * f.lips
        chin_x, chin_y = .325 + .16 * (corner - 1) + .035 * (f.chin - 1), .915 + drop * f.chin
        root_y, base_y = .665 - tall, .665
        x = .350 + long * .68
        r = .030 + wide * .30 * (.5 + tip)
        y = min(base_y - .012, base_y - .045 + hang)
        nose = [(.338, root_y), (lerp(.338, x, .48) + hump, lerp(root_y, y - r, .52) - hump * .5), (x - r * .25, y - r * .95), (x + r * .45, y - r * .10), (x - r * .15, y + r * .72), (.352, base_y)]
        mouth = [(.352 + .034 * lip, .722), (.340, .757), (.348 + .020 * lip, .797), (.318, .842)]
        jaw = [(chin_x + .012, chin_y - .035), (chin_x - .010, chin_y + .050), (chin_x - .11, chin_y + .072 + .05 * self.heavy), (.06, .915 + drop * .7 + .10 * self.heavy),
               (-.11 - .04 * (corner - 1), .80 + drop * .6 + .06 * (corner - 1) + .05 * self.heavy), (-.245, .71)]
        skull = [(-.43, .56), (-.48, .30), (-.30, .07), (-.02, 0), (.20, .035), (.325, .14), (.358, .28)]
        self.lips = self.at(mouth[1][0] * self.wide, mouth[1][1])
        return [self.at(a * self.wide, b) for a, b in [*skull, *nose, *mouth, *jaw]]

    def at(self, x: float, y: float):
        """A place in head heights, on the screen (cm)."""
        return (self.cx + x * self.hh, self.st.fig.crown + y * self.hh)

    def outline(self, grow: float = 0.0, points=None):
        out = []
        for x, y in points or self.points:
            d = math.hypot(x, y - .45) or 1.0
            out.append(self.at(x * (1 + grow / d), .45 + (y - .45) * (1 + grow / d)))
        return out

    def edge(self, y: float):
        """The back and the front of the head's outline at the height ``y``."""
        xs = [a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) for a, b in zip(self.points, self.points[1:] + self.points[:1])
              if (a[1] - y) * (b[1] - y) <= 0 and a[1] != b[1]]
        return min(xs), max(xs)

    def on(self, alpha: float, v: float, out: float = 0.0):
        """A place on the face: ``alpha`` degrees to the character's left, at
        the height ``v``, ``out`` head heights off the skin."""
        a = math.radians(alpha)
        # A face is flatter than an egg: its eyes and the corners of its mouth
        # are well behind the root of the nose. Its far side is drawn rounder,
        # or the far brow has no length.
        flat = lerp(1.25 if alpha > 0 and .1 < self.st.turn < .9 else 2.4, 1.0, max(0.0, min(1.0, (abs(alpha) - 45) / 45)))
        l, z = (.40 + out) * self.wide * math.sin(a), (.385 + out) * (1 - (1 - math.cos(a)) * flat)
        return self.at(l * self.st.view.c + z * self.st.view.s, v)

    def seen(self, alpha: float) -> float:
        """How much of a feature at ``alpha`` faces the eye, 0 to 1."""
        return max(0.0, math.cos(math.radians(alpha + self.st.view.yaw)))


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
        x, y = h.on(alpha, .50, .015) if st.turn < .9 else h.at(-.075, .50)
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
                    x, y = h.on(s * 40, .66)
                    p.fill(oval(x, y, hh * .085 * h.seen(s * 42), hh * .055), mix(skin, (226, 70, 80), .34))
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
                p.fill(path([h.on(-88, .60), h.on(-50, .70), h.on(-22, .70), h.on(0, .685), h.on(22, .70), h.on(50, .70), h.on(88, .60), h.at(.5, 1.2), h.at(-.5, 1.2)]) + " Z", mix(skin, st.spec.palette.hair, .42), .8)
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
    if st.front:
        st.part("nose", "head", 55.0, lambda p: nose(p, h, skin, line))
        faces(st, h, skin, line)


def nose(p, h: Head, skin, line) -> None:
    f, hh, st = h.st.spec.face, h.hh, h.st
    long, tall, wide, hang, hump, _ = h.nose()
    if st.turn > .9:
        # The nose is in the profile. Its wing and a little colour are here.
        x, y = h.at((.350 + wide * .10) * h.wide, .650)
        p.line(f"M {x - hh * .012},{y - hh * .062} C {x - hh * .062},{y - hh * .045} {x - hh * .058},{y + hh * .012} {x - hh * .006},{y + hh * .002}", IN * .9)
        return
    root, out = h.on(0, .665 - tall, -.02), long * st.view.s
    x, y = root
    base = h.on(0, .665)
    w = wide * lerp(1.0, .72, st.turn)
    tip = (base[0] + out * hh, base[1] - hh * (.035 - hang))
    if st.turn < .1:
        # From the front: a ball with two wings, and one line of a bridge.
        d = path([(x + w * .34 * hh, y + tall * .30 * hh), (x + w * .62 * hh, base[1] - hh * .085), (x + w * 1.12 * hh, base[1] - hh * .02), (x + w * .5 * hh, base[1] + hh * (.022 + hang * .5)),
                  (x - w * .5 * hh, base[1] + hh * (.022 + hang * .5)), (x - w * 1.12 * hh, base[1] - hh * .02), (x - w * .62 * hh, base[1] - hh * .085), (x - w * .34 * hh, y + tall * .30 * hh)])
        p.fill(d + " Z", mix(skin, (226, 70, 80), .16))
        p.line(path([(x + w * .62 * hh, base[1] - hh * .085), (x + w * 1.12 * hh, base[1] - hh * .02), (x + w * .5 * hh, base[1] + hh * (.022 + hang * .5)), (x - w * .5 * hh, base[1] + hh * (.022 + hang * .5)),
                     (x - w * 1.12 * hh, base[1] - hh * .02), (x - w * .62 * hh, base[1] - hh * .085)]), IN)
        return
    bridge = (lerp(x, tip[0], .50), lerp(y, tip[1], .46) - hh * hump * .8)
    r = wide * hh * .62
    ridge = [(x - hh * .015, y), bridge, (tip[0] - r * .1, tip[1] - r * .85), (tip[0] + r * .62, tip[1]), (tip[0] - r * .2, tip[1] + r * .82)]
    foot = (base[0] - w * .55 * hh, base[1] + hh * .018)
    wing = (base[0] - w * 1.0 * hh, base[1] - hh * .045)
    p.fill(path([*ridge, foot, wing]) + " Z", mix(skin, (226, 70, 80), .13))
    p.line(path([*ridge, foot, wing]), IN * 1.15)


def neutral_of(st: Stage):
    """The face a person has at rest, from the record."""
    f = st.spec.face
    raised, inner, outer, _ = BROWS[f.brow]
    smile, skew = MOUTHS[f.mouth]
    age = st.spec.body.age
    return replace(NEUTRAL, brow_raise=raised, brow_inner=inner, brow_outer=outer, smile=smile, skew=skew, lid=.10 + .16 * age)


def faces(st: Stage, h: Head, skin, line) -> None:
    rest = neutral_of(st)
    hair = st.spec.palette.hair
    brow = mix(hair, INK, .45) if sum(rgb(hair)) > 330 else mix(hair, INK, .25)
    weight = BROWS[st.spec.face.brow][3] * (.9 if st.fig.female else 1.15)
    for name, e in FACES.items():
        if name == "neutral" or name.startswith("look_"):
            e = replace(rest, gaze=e.gaze, lid=max(rest.lid, e.lid), brow_raise=rest.brow_raise + e.brow_raise)
        shown = int(name == "neutral")
        st.part(eyes_part(name), "head", 54.2, lambda p, e=e: eyes(p, h, e, skin), channel=eyes_part(name) + "_vis", shown=shown)
        st.part(brows_part(name), "head", 55.4, lambda p, e=e: brows(p, h, e, brow, weight), channel=brows_part(name) + "_vis", shown=shown)
    for name in TALKING:
        e = rest if name == "neutral" else FACES[name]
        for vis in VISEMES:
            st.part(mouth_part(name, vis), "head", 54.0, lambda p, e=with_viseme(e, vis): mouth(p, h, e, skin, line),
                    channel=mouth_part(name, vis) + "_vis", shown=int((name, vis) == ("neutral", "rest")))
    st.part("face_blink", "head", 55.2, lambda p: blink(p, h, skin), channel="face_blink_vis", shown=0)


def _sockets(h: Head):
    """(side, x, y, half width, half height) of each eye that shows."""
    f, hh = h.st.spec.face, h.hh
    for s in (-1, 1):
        a = s * 25 * f.eye_spacing
        see = h.seen(a)
        if see < .2:
            continue
        x, y = h.on(a, .475)
        yield s, x, y, hh * .082 * f.eye_size * lerp(.5, 1.0, see), hh * .088 * f.eye_size


def eyes(p, h: Head, e, skin) -> None:
    f = h.st.spec.face
    for s, x, y, w, t in _sockets(h):
        t *= 1 - .35 * min(0, e.lid)
        d = oval(x, y, w, t)
        p.shape(d, (255, 252, 244), 0, 0, 0)
        key = p._key()
        p.out.append(f'<clipPath id="{key}"><path d="{d}"/></clipPath><g clip-path="url(#{key})">')
        look = (e.gaze[0] * h.st.view.c + .42 * h.st.view.s) * w * .62
        r = h.hh * .040 * e.pupil * f.eye_size
        px, py = x + look, y - e.gaze[1] * t * .42 + t * .06
        p.fill(oval(px, py, r * 1.02, r * 1.28), INK)
        p.fill(oval(px + r * .36, py - r * .62, r * .26), (255, 255, 255))
        lid = max(0.0, e.lid)
        if lid:
            p.fill(poly([(x - w * 1.3, y - t * 1.3), (x + w * 1.3, y - t * 1.3), (x + w * 1.3, y - t + 2 * t * lid * .78), (x - w * 1.3, y - t + 2 * t * lid * .78)]), mix(skin, (84, 40, 104), .22))
        if e.squint:
            p.fill(oval(x, y + t * (1.75 - .62 * e.squint), w * 1.5, t * .95), skin)
        p.out.append("</g>")
        top = y - t + 2 * t * lid * .78
        if lid:
            q = w * math.sqrt(max(0.0, 1 - ((top - y) / t) ** 2))
            p.line(f"M {x - q},{top} L {x + q},{top}", IN)
        p.line(d, FINE)
        p.line(f"M {x - w},{y - t * .1} C {x - w * .9},{y - t * 1.15} {x + w * .9},{y - t * 1.15} {x + w},{y - t * .1}", IN if not lid else FINE)
        if h.st.fig.female:
            # Two lashes at the outer corner.
            o = (-1 if s < 0 else 1) * (1 if h.st.view.c > .3 or s < 0 else -1)
            for k, (dx, dy) in enumerate(((.42, -.34), (.50, -.02))):
                p.line(f"M {x + o * w * .86},{y - t * (.46 - k * .3)} l {o * w * dx},{t * dy}", IN * .85)


def blink(p, h: Head, skin) -> None:
    for _s, x, y, w, t in _sockets(h):
        p.fill(oval(x, y, w + .7, t + .7), mix(skin, (84, 40, 104), .16))
        p.line(f"M {x - w},{y + t * .15} Q {x},{y + t * .75} {x + w},{y + t * .15}", IN)


def brows(p, h: Head, e, colour, weight) -> None:
    hh, f = h.hh, h.st.spec.face
    for s in (-1, 1):
        inner, outer = s * 11, s * 44
        if h.seen(s * 24) < .2:
            continue
        skew = e.skew * .02 if s > 0 else 0
        y = .335 - f.brow_height - e.brow_raise * .050 - skew
        a, b, c = h.on(inner, y - e.brow_inner * .052, .012), h.on(s * 28, y - .028, .012), h.on(outer, y + .012 - e.brow_outer * .045, .012)
        t = hh * .027 * weight * f.brow_weight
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
