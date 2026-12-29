"""Haircuts, beards, glasses and hats.

A haircut is a shell over the head (``Shell``) with one edge round it: the
hairline, the sideburns and the nape. Each view shows the part of that edge
that faces it, so no view has a haircut of its own. Heights are in head heights
from the crown, as the head's are (``head``).
"""

from __future__ import annotations

import math

from ...authoring.toon_pen import box, oval, path
from .. import extras
from .head import Head
from .library import Piece, add, get, part
from .solid import cone, outline, thin
from .stage import COOL, FINE, IN, INK, LIT, OUT, RIM, WARM, Stage, lerp, mix, vivid

# A cut is its edge: (degrees round the head, height), from the forehead (0)
# past the ear (90) to the nape (180). Both sides are the same. ``stand`` is how
# far the hair is off the skull. One edge gives all the views.
SHORT = ((0, .165), (22, .195), (45, .265), (64, .30), (70, .50), (78, .52), (84, .42), (100, .40), (109, .52), (120, .66), (150, .73), (180, .76))
#: A ball of hair that stands off the head all round.
AFRO = ((0, .150), (30, .175), (54, .27), (68, .44), (90, .52), (112, .60), (140, .68), (180, .70))
#: Pulled back from the face.
SWEPT = ((0, .125), (22, .13), (45, .20), (66, .28), (84, .40), (100, .41), (110, .53), (124, .65), (150, .72), (180, .76))
#: A point of hair in the middle of the brow, and none at the temples.
PEAK = ((0, .275), (16, .20), (34, .115), (54, .16), (68, .30), (76, .48), (84, .42), (100, .40), (109, .52), (120, .66), (150, .73), (180, .76))
#: To the jaw, with a straight fringe. It hangs from the ear back, so the face
#: shows from the side.
BOB = ((0, .275), (25, .280), (48, .305), (74, .40), (87, .80), (93, .86), (104, .88), (130, .90), (180, .91))
#: Past the shoulders, parted in the middle.
LONG = ((0, .150), (20, .165), (42, .26), (66, .38), (84, .90), (90, 1.14), (100, 1.22), (130, 1.28), (180, 1.30))
#: Round the back only: its upper edge and its lower edge.
OVER = ((78, .37), (84, .33), (98, .27), (125, .25), (180, .29))
FRINGE = ((78, .49), (81, .47), (85, .42), (100, .40), (109, .52), (120, .70), (145, .84), (180, .90))
for _name, _facts in {
    "bald": {}, "short": dict(cut=SHORT, stand=.115), "side_part": dict(cut=SHORT, stand=.115, wave=True), "buzz": dict(cut=SHORT, stand=.045), "curly": dict(cut=SHORT, stand=.10, curls=True),
    "afro": dict(cut=AFRO, stand=.20, curls=True, round=True),
    "swept_waves": dict(cut=SHORT, stand=.16, waves=True),
    "center_part": dict(cut=SWEPT, stand=.085, parted=True),
    "bun": dict(cut=SWEPT, stand=.09, tail="bun"), "ponytail": dict(cut=SWEPT, stand=.09, tail="ponytail"), "bob": dict(cut=BOB, stand=.25, fringe=True, hangs=True),
    "braid": dict(cut=SWEPT, stand=.09, tail="braid"), "long": dict(cut=LONG, stand=.17, hangs=True),
    "balding": dict(cut=FRINGE, over=OVER, stand=.065),
    "pompadour": dict(cut=SHORT, stand=.07, tail="pompadour"), "flame": dict(cut=PEAK, stand=.075, tail="flame"),
    "tufts": dict(cut=FRINGE, over=OVER, stand=.05, tail="tufts"),
}.items():
    add("hair", _name, **_facts)
for _name, _facts in {"none": {}, "stubble": {}, "mustache": dict(lip=True), "goatee": dict(lip=True, chin=True), "full_beard": dict(lip=True, jaw=True), "boxed_beard": dict(lip=True, jaw=True), "fan_beard": dict(lip=True, jaw=True, fan=.34),
                      "braided_beard": dict(lip=True, jaw=True, braids=True), "chops": dict(lip=True, cheeks=True)}.items():
    add("beard", _name, **_facts)
add("hat", "none")
#: Long hair hangs down the back. In front of the neck it is a hood.
BEHIND_THE_NECK = 3.0
#: The hair that is a wig, so an animal can wear it.
WIGS = ("nihongami",)


class Shell:
    """What is over a part of the head: hair, or a scarf. It is over the skull
    from the edge ``low`` up to ``over``, or to the crown."""

    def __init__(self, h: Head, low, stand: float, over=None, hangs=False):
        self.h, self.low, self.over, self.stand, self.hangs = h, low, over, stand, hangs
        front = -h.yaw
        (_, _, a), (_, _, b) = h.rim(.30)
        #: The angles that show, from the back edge of the picture to its front.
        self.a0, self.a1 = front - (front - a) % 360, front + (b - front) % 360

    def read(self, table, a: float) -> float:
        a = abs((a + 180) % 360 - 180)
        for p, q in zip(table, table[1:]):
            if a <= q[0]:
                return lerp(p[1], q[1], max(0.0, (a - p[0]) / (q[0] - p[0])))
        return table[-1][1]

    def how(self, v: float):
        """(the section, how much it grows, the height) of the shell at ``v``."""
        if self.hangs and v > .42:
            # It goes out over the ears and in again at its hem.
            t = (v - .42) / .49
            return .42, (1 + self.stand) * (1 + .05 * math.sin(t * math.pi) - .11 * t * t), v
        less = max(.30, min(1.0, 1 - (v - .32) / .26))
        grow = 1 + self.stand * (1.0 if self.over or self.hangs else less)
        dome = .035 * (1 - v / .42) if self.hangs else 0.0
        return v, grow, .45 + (v - .45) * grow - dome

    def hem(self, a: float):
        """The lower edge at an angle."""
        v = self.read(self.low, a)
        if self.hangs:
            x, y = self.at(a, v)
            if v > .6:
                # Round, as a hem round a head is, and cut in locks.
                y += .045 * math.cos(math.radians(a + self.h.yaw)) - .022 * abs(math.sin(math.radians(a * 4.5)))
            return x, y
        # Over the forehead the hair comes down to the skin.
        section, grow, y = self.how(v)
        near = max(0.0, min(1.0, (abs((a + 180) % 360 - 180) - 15) / 50))
        grow = lerp(1.02, grow, near)
        return self.h.ring(a, section, grow)

    def at(self, a: float, v: float):
        return self.h.ring(a, *self.how(v))

    def rim(self, v: float, side: int):
        return self.h.rim(*self.how(v))[side][:2]

    def spans(self):
        """The runs of angles where there is something, from front to back."""
        # From behind, a cut that hangs starts at its long part.
        first = self.low[5][0] if self.hangs and self.h.st.back else self.low[0][0]
        angles = [self.a1 + (self.a0 - self.a1) * i / 44 for i in range(45)]
        runs, run = [], []
        for a in angles:
            if abs((a + 180) % 360 - 180) >= first - .01:
                run.append(a)
            elif run:
                runs, run = [*runs, run], []
        return [r for r in [*runs, run] if len(r) > 2]

    def edges(self):
        """(the upper line, the lower line) of each piece that shows."""
        for run in self.spans():
            low = [self.hem(a) for a in reversed(run)]
            if self.over:
                # Flat to the skull at its upper edge, and full under it.
                # Its upper edge is thin hair, not a cut: it goes up and down.
                high = [self.h.ring(a, self.read(self.over, a) + .035 * abs(math.sin(math.radians(a * 5))), 1.01) for a in run]
                ends = [self.at(a, lerp(self.read(self.over, a), self.read(self.low, a), .5)) for a in (run[0], run[-1])]
                yield [ends[0], *high, ends[1]], low
                continue
            v1, v0 = self.read(self.low, run[0]), self.read(self.low, run[-1])
            levels = (.80, .66, .54, .42, .30, .18, .08, .02)
            # Both lines start at one point: two would make a barb.
            flat = v1 < .4 and not self.hangs
            up = [low[-1], *[self.rim(v, 1) for v in levels if v < v1 - (.02 if flat else .05)]]
            down = [self.rim(v, 0) for v in (*[v for v in reversed(levels) if v < v0 - .05], v0)]
            yield [*up, self.at(0, 0), *down], low


def _closed(h: Head, top, low) -> str:
    return path([h.at(*q) for q in top]) + " L " + path([h.at(*q) for q in low])[2:] + " Z"


def hat_of(st: Stage) -> Piece:
    """The hat a person wears: the hat of its gear, or that of its record."""
    for fn in extras.gear():
        if getattr(fn, "__name__", "") in HATS_OF_GEAR:
            return HATS_OF_GEAR[fn.__name__]
    return get("hat", st.spec.outfit.hat, st.spec.name)


def seat(st: Stage, h: Head, hat: Piece):
    """The two ends of the lower edge of a hat, in head heights, or None. They
    are on the outline of this head, so a hat fits each head in each view."""
    band = hat.band
    if band is None:
        return None
    if h.hat_seat():
        return h.hat_seat()
    back, front = band
    if st.turn < .1:
        # From the front the tilt goes to one side, and from the back to the other.
        mid, tilt = (back + front) / 2, (back - front) * .25 * (-1 if st.back else 1)
        back, front = mid + tilt, mid - tilt
    x, y = h.crown_at()
    return (h.edge(back)[0] - .022 + x, back + y), (h.edge(front)[1] + .022 + x, front + y)


def draw(st: Stage) -> None:
    h, spec = st.head, st.spec
    # An animal has its coat. It wears a wig, and no haircut or beard.
    person = spec.head.species == "human" and not spec.head.portrait
    style = get("hair", spec.hair.style if person or spec.hair.style in WIGS else "bald", spec.name)
    beard = get("beard", spec.hair.facial if person else "none", spec.name)
    hat = hat_of(st)
    tone = vivid(spec.palette.hair, 1.15)
    if style.wig:
        style.wig(st, h, tone)
    if style.cut and not hat.hides_hair:
        _haircut(st, h, style, tone)
    if style.tail:
        _TAILS[style.tail](st, h, tone, hat)
    if st.front and beard.facts:
        _beard(st, h, beard, tone)
    elif beard.cheeks and st.turn > .1:
        # From behind, the edge of the chop is in front of the ear, under the hair.
        full = spec.hair.beard_width
        edge = [h.rim(v, 1 + g * full)[1][:2] for v, g in ((.60, .01), (.67, .06), (.74, .10), (.81, .06), (.88, .11), (.94, .06))]
        points = [(edge[0][0] - .13, .60), *edge, (edge[-1][0] - .10, 1.0), (edge[0][0] - .36, .94)]
        st.part("facial_hair", "head", 54.6, lambda p: p.shape(path([h.at(*q) for q in points], True), tone, OUT * .9, 0, LIT))
    if hat.draw:
        st.part("hat", "head", 57.0 if not h.hat_seat() else 57.4, lambda p: hat.draw(p, st, h, vivid(spec.outfit.hat_color), vivid(spec.outfit.accent_color)))


def _haircut(st, h, style, tone):
    cut, hair = style.cut, st.spec.hair
    if style.hangs:
        # The record's ``length``: from the ear to under the jaw.
        cut = tuple((a, v + .22 * (hair.length - .5) * max(0.0, (v - .5) / .4)) for a, v in cut)
    shell = Shell(h, cut, style.stand + .13 * (hair.volume - .5), style.over, style.hangs)
    band, dark = seat(st, h, hat_of(st)), mix(tone, INK, .40)

    def held(x, y):
        """The band of a hat holds the hair in: what would be over it goes under the hat."""
        if band is None:
            return x, y
        (x0, y0), (x1, y1) = band
        t = (x - x0) / (x1 - x0)
        if y > lerp(y0, y1, t):
            return x, y
        return max(x0 + .035, min(x1 - .035, x)), lerp(y0, y1, max(0.0, min(1.0, t))) - .05

    def facing(a):
        return math.cos(math.radians(a + h.yaw))

    def locks():
        # Lines from the crown to the edge: which way the hair falls.
        for a in range(-165, 180, 30):
            edge = shell.read(cut, a)
            if facing(a) > .30 and edge > .2 and abs(a) >= cut[0][0]:
                top = shell.read(style.over, a) if style.over else .06
                p_ = [h.at(*held(*shell.at(a, lerp(top, edge, k)))) for k in ((.10, .36, .64, .90) if style.hangs else (.30, .58, .84))]
                pen.line(path(p_), FINE, dark)
        if style.fringe and st.front:
            for i, a in enumerate((-42, -28, -10, 8, 26, 42)):
                if facing(a) > .30 and band is None:
                    pen.line(path([h.at(*shell.at(a, shell.read(cut, a) - d)) for d in (.012, .16 if i % 2 else .09)]), FINE, dark)

    def cap(p):
        nonlocal pen
        pen = p
        if style.curls:
            tufts = []
            for j, v in enumerate((-.01, .07, .15, .26, .37, .48, .59, .69)):
                n = 6 if j == 0 else 14
                for i in range(n):
                    a = (i + .5 * (j % 2)) * 360 / n - 180
                    if facing(a) < -.12 or v > shell.read(cut, a) - (.02 if style.round and abs(a) < 100 else 0) - (.012 if abs(a) <= 50 else .12 if abs(a) < 80 else .055 if abs(a) < 112 else -.03):
                        continue
                    x, y = shell.at(a, max(0.0, v))
                    if abs(a) <= 60 and j:
                        # A fringe lies on the forehead. If it stands off it, it is
                        # a quiff from the side that the front does not show.
                        x = h.ring(a, v, .90)[0]
                    # The two sides of a head are the same.
                    k = min(i, (n - i - j % 2) % n)
                    x, y = h.at(x, y + (.012 if k % 2 else -.010))
                    r = h.hh * ((.128 if style.round else .108) + .012 * ((k + j) % 3))
                    if facing(a) > .4 and .1 < v < shell.read(cut, a) - .10:
                        # In the middle of the mass a tuft closes the holes.
                        r *= 1.30
                    if band is None:
                        tufts.append((x, y, r))
                        continue
                    # The hat is over the hair, so a tuft between the ends of
                    # its band goes in under it. At its side one stays below.
                    (x0, y0), (x1, y1) = (h.at(*q) for q in band)
                    edge = lerp(y0, y1, (x - x0) / max(1e-3, x1 - x0))
                    inside = x0 + r * .9 < x < x1 - r * .9
                    if y + r * .15 > edge if inside else y - r > max(y0, y1) - h.hh * .05:
                        tufts.append((x, y, r))
            if style.round and st.back:
                tufts = _ball(h, hair.volume) + tufts
            if tufts:
                _curl_mass(p, tufts, tone)
            return
        for top, low in shell.edges():
            p.shape(_closed(h, [held(*q) for q in top], [held(*q) for q in low]), tone, OUT, (-h.hh * .10, 0), LIT, locks)
        if style.parted and band is None:
            _parted(p, st, h, tone)
        if style.wave and st.front and st.turn < .9 and band is None:
            # A wave over the brow, from the part.
            a, b, c = h.on(24, .155, .03), h.on(-14, .07, .06), h.on(-58, .27, .05)
            p.shape(path([a, (lerp(a[0], b[0], .5), b[1] - h.hh * .05), b, c, h.on(-38, .285, .02), h.on(-4, .235, .02)], True), tone, IN, 0, LIT)
    pen = None
    # Over the brows: a brow never shows through the hair.
    st.part("hair", "head", 55.5, cap)
    if style.waves:
        # Locks that stand off the head all round, and point back.
        d = _waves(h, hair.volume)
        if st.front:
            st.part("hair_back", "head", 28.0, lambda p: p.shape(d, mix(tone, INK, .16), OUT, 0, 0))
        else:
            st.part("hair_locks", "head", 55.4, lambda p: p.shape(d, tone, OUT, (-h.hh * .08, 0), LIT))
    if style.round and st.front:
        # The ball is behind the face, and the cap is its part over the brow.
        st.part("hair_back", "head", 28.0, lambda p: _curl_mass(p, _ball(h, hair.volume), mix(tone, INK, .16)))
    if style.hangs and st.front:
        # The far side is behind the face.
        hem = cut[-1][1]
        levels = (hem, .72, .66, .54, .42, .30, .18, .08, .02)

        def front(v):
            # Only where there is hair at this height: not before the chin.
            return max(shell.at(a, v) for a in range(-180, 180, 6) if shell.read(cut, a) >= v - .001)
        ring = [held(*front(v)) for v in (cut[5][1], *levels[1:])] + [held(*shell.rim(v, 0)) for v in reversed(levels)]
        st.part("hair_back", "head", BEHIND_THE_NECK, lambda p: p.shape(path([h.at(*q) for q in ring]) + " Z", mix(tone, INK, .35), OUT, 0, 0))


def _ball(h, volume):
    """The tufts of an afro: a ball round the skull, that is flat in no view."""
    (cx, cy), n, hh = h.at(h.turned(0, -.24), .235), 15, h.hh
    rx, ry = hh * (.50 + .10 * volume), hh * (.44 + .10 * volume)
    out = [(cx, cy, min(rx, ry) * .98)]
    for i in range(n):
        t = math.tau * i / n - math.pi / 2
        out.append((cx + math.cos(t) * rx, cy + math.sin(t) * ry * (1 if math.sin(t) < 0 else .92), hh * (.150 + .016 * (min(i, n - i) % 3))))
    return out


def _waves(h, volume) -> str:
    """The outline of wild hair: thick locks that stand off the head all round,
    bend as they go, and point back."""
    cx, cy, back = h.turned(0, -.14), .28, -.42 * abs(h.s)
    long, n, forms = .20 + .20 * volume, 9, [[(cx, cy, .43)]]
    for i in range(n):
        t = math.radians(152 + 236 * i / (n - 1))
        c, s = math.cos(t), math.sin(t)
        way = (back or .34 * c) * long * 2
        reach = long * (1.15 if i % 2 else .80)
        forms.append([(cx + c * (.38 + reach * u) + way * u * u, cy + s * (.32 + reach * u) + .10 * u * u, max(.012, .145 * (1 - u ** 1.5))) for u in (m / 9 for m in range(10))])
    return path([h.at(*q) for q in thin(outline(forms, .015), .035)], True)


def _parted(p, st, h, tone) -> None:
    """Hair parted in the middle: a roll of it goes back from the brow on each
    side of the part, and with age the temples are grey."""
    hh, dark = h.hh, mix(tone, INK, .45)
    put = lambda l, z, v: h.at(h.turned(l, z), v)
    away = lambda l, z: z * h.c - l * h.s
    sides = sorted((-1, 1), key=lambda s: away(s * .3, 0))
    for s in sides:
        if st.turn > .9 and s > 0:
            continue
        if st.spec.body.age > .5 and away(s * .43, -.06) > .02:
            temple = [put(s * l, z, v) for l, z, v in ((.36, .12, .25), (.40, .0, .23), (.41, -.12, .28), (.40, -.17, .41), (.40, -.10, .42), (.41, -.03, .395), (.41, .02, .47), (.39, .070, .47))]
            p.fill(path(temple, True), mix(tone, (226, 226, 232), .46))
        roll = [(s * l, z, v, r) for l, z, v, r in ((.105, .25, .075, .080), (.15, .16, .025, .125), (.19, .0, .005, .155), (.19, -.18, .03, .165), (.15, -.32, .12, .15))]
        # Out over the temple, so the two rolls are one head of hair.
        side = [(s * l, z, v, r) for l, z, v, r in ((.11, .25, .070, .075), (.25, .19, .075, .095), (.345, .05, .135, .095), (.35, -.12, .17, .11))]
        discs = [(h.turned(l, z), v, r) for one in (roll, side) for a, b in zip(one, one[1:]) for l, z, v, r in cone(a, b, 6)]
        d = path([h.at(*q) for q in thin(outline([discs], 0), .05)], True)

        def combed():
            for off, tone_ in ((.10, dark), (-.06, mix(tone, (226, 226, 240), .20))):
                line = [put(l + s * off * .7, z, v + (off - .06) * .5) for l, z, v, _r in roll]
                p.line(path(line), FINE * 1.2, tone_)
        p.shape(d, tone, OUT * .85, (-hh * .05, 0), LIT, combed)


def _bun(st, h, tone, hat):
    """High on the back of the head, or under the back of a hat."""
    worn = hat.draw is not None
    if worn and st.front and st.turn < .1:
        return
    r = h.hh * (.14 if worn else .165) * (1 + .3 * (st.spec.hair.volume - .5))
    a, b = h.at(h.turned(0, -.56 if worn else -.44), .46 if worn else -.03)
    st.part("hair_bun", "head", 60.0 if st.back else 49.0, lambda p: (
        p.shape(oval(a, b, r, r * .94), tone, OUT, (-r * .35, 0), LIT),
        p.line(f"M {a - r * .5},{b - r * .2} q {r * .5},{-r * .6} {r},{r * .1} M {a - r * .4},{b + r * .4} q {r * .5},{r * .2} {r * .8},{-r * .2}", FINE, mix(tone, INK, .4))))


def _ponytail(st, h, tone, hat):
    """Tied high at the back; ``length`` is how far it hangs."""
    if st.front and st.turn < .1:
        return
    hh = h.hh
    x, y = h.at(h.turned(0, -.48), .30 if hat.draw is None else .42)
    long, fat = hh * (.55 + .75 * st.spec.hair.length), hh * (.13 + .06 * st.spec.hair.volume)
    out = -hh * .30 * h.s

    def draw_(p):
        p.shape(path([(x, y - fat * .5), (x + out * .8 - fat * .5, y - fat * .1), (x + out - fat * .9, y + long * .45), (x + out * .8, y + long), (x + out * .75 + fat * .9, y + long * .5), (x + fat * .5, y + fat * .8)], True),
                tone, OUT, (-fat * .55, 0), LIT, lambda: p.line(f"M {x + out * .5},{y + fat * .2} Q {x + out},{y + long * .4} {x + out * .82},{y + long * .82}", FINE, mix(tone, INK, .4)))
        # The tie goes across the tail: a ring on it reads as a hole.
        tx, ty, tw, tt = x + out * .10, y + fat * .15, fat * lerp(.40, .72, abs(h.c)), fat * lerp(.62, .30, abs(h.c))
        p.shape(box(tx - tw, ty - tt, tx + tw, ty + tt, min(tw, tt) * .8), vivid(st.spec.outfit.accent_color), IN, 0, 0)
    st.part("hair_tail", "head", 60.0 if st.back else 28.0, draw_)


def _braid(st, h, tone, hat):
    """One plait from the nape: a rope with a bulge for each lock, the locks
    that go over the middle from its two sides by turns, a tie and a tuft."""
    if st.front and st.turn < .1:
        return
    hh, hair = h.hh, st.spec.hair
    x, y = h.at(h.turned(0, -.40), .50)
    long, fat, n = hh * (.68 + .62 * hair.length), hh * (.105 + .05 * hair.volume), 6
    out = -hh * .18 * h.s
    dark = mix(tone, INK, .45)

    def at(t, off=0.0):
        """A place on the plait: down it, and to its side."""
        return x + out * math.sin(min(1.0, t * 1.4) * math.pi / 2) + fat * (1.04 - .42 * t) * off, y + long * t

    def edge(s, phase):
        # Full in the middle of a lock, and in at the place where two meet.
        steps = 5 * n
        return [at(i / steps, s * (.80 + .22 * abs(math.sin(math.pi * (i / 5 + phase))))) for i in range(steps + 1)]

    def draw_(p):
        (a, b), (c, d) = at(.97), at(1.24)
        w = fat * .62
        p.shape(path([(a - w * .7, b), (a + w * .7, b), (c + w * .95, d - hh * .05), (c + w * .10, d + hh * .03), (c - w * .75, d - hh * .02)], True), tone, OUT * .9, (-w * .5, 0), LIT,
                lambda: p.line(f"M {a},{b + hh * .05} L {c},{d - hh * .05}", FINE, dark))

        def locks():
            for i in range(-1, n + 1):
                for s, phase in ((-1, 0.0), (1, .5)):
                    t = (i + phase) / n
                    if -.12 < t < .98:
                        # From the notch at one side, over the middle and under the lock of the other.
                        (x0, y0), (x1, y1), (x2, y2) = at(t, s * 1.05), at(t + .42 / n, s * .30), at(t + 1.02 / n, -s * .34)
                        p.line(f"M {x0},{y0} Q {x1},{y1} {x2},{y2}", IN * .9, dark)
        p.shape(path([*edge(-1, 0.0), *reversed(edge(1, .5))], True), tone, OUT, (-fat * .55, 0), LIT, locks)
        a, b = at(.985)
        p.shape(box(a - w * .95, b - hh * .035, a + w * .95, b + hh * .035, hh * .03), vivid(st.spec.outfit.accent_color), IN, 0, 0)
    st.part("hair_tail", "head", 60.0 if st.back else 28.0, draw_)


def _curl_mass(p, spots, tone, ink=None):
    """Curly hair: one mass with a cloud's edge, and some curls drawn on it.
    A light and a shade on each tuft would make a heap of berries of it."""
    whole = " ".join(oval(x, y, r) for x, y, r in spots)
    p.fill(" ".join(oval(x, y, r + OUT * .75) for x, y, r in spots), ink or INK, turn=' fill-rule="nonzero"')
    p.fill(whole, mix(tone, COOL, .34), turn=' fill-rule="nonzero"')
    # The light is on the side of the mass, so all the tufts move together.
    p.fill(" ".join(oval(x + r * .16, y - r * .14, r * .93) for x, y, r in spots), tone, turn=' fill-rule="nonzero"')
    dark = mix(tone, INK, .48) if sum(tone) > 170 else mix(tone, WARM, .20)
    for i, (x, y, r) in enumerate(sorted(spots, key=lambda q: (round(q[1] / 5), q[0]))):
        if i % 3 == 0 and r > 2:
            w, s = r * .50, 1 if i % 2 else -1
            p.line(f"M {x - s * w},{y + w * .35} C {x - s * w * 1.1},{y - w * .9} {x + s * w * .9},{y - w * 1.1} {x + s * w * .9},{y - w * .1} C {x + s * w * .9},{y + w * .6} {x + s * w * .05},{y + w * .6} {x + s * w * .05},{y}", FINE, dark)


def _pompadour(st, h, tone, hat):
    """The front of the hair is combed up and back over itself, in a roll."""
    if hat.draw:
        return
    hh, dark = h.hh, mix(tone, INK, .45)
    rows = [((s * .20, .20, .115, .115), (s * .19, .24, -.02, .155), (s * .17, .08, -.10, .185), (s * .15, -.16, -.03, .20), (s * .12, -.34, .12, .15)) for s in (-1, 0, 1)]
    discs = [(h.turned(l, z), v, r) for row in rows for a, b in zip(row, row[1:]) for l, z, v, r in cone(a, b, 6)]
    d = path([h.at(*q) for q in thin(outline([discs], 0), .05)], True)

    def roll(p):
        def combed():
            for l in (-.24, -.10, .06, .20):
                line = [h.at(h.turned(l, z), v) for z, v in ((.30, .10), (.33, -.03), (.22, -.15), (.04, -.21), (-.18, -.17), (-.36, -.02))]
                p.line(path(line[3:] if st.back else line if st.turn > .9 else line[:4]), FINE * 1.2, dark)
        p.shape(d, tone, OUT, (-hh * .08, 0), LIT, combed)
    st.part("quiff", "head", 56.0, roll)


def _flame(st, h, tone, hat):
    """Hair that stands up like a fire: tongues from the crown, the tallest in
    the middle, that all bend back a little."""
    if hat.draw:
        return
    hh, forms, ribs = h.hh, [], []
    for l, z, top, fat in ((0, .12, .84, .17), (-.20, .06, .66, .15), (.20, .06, .66, .15), (0, -.16, .70, .19), (-.27, -.12, .44, .15), (.27, -.12, .44, .15), (0, -.34, .42, .16)):
        run = []
        for i in range(25):
            u = i / 24
            run.append((l * (1 + .30 * u), z - .20 * u * u - .06 * u, .02 - top * u, max(.008, fat * (1 - u ** 1.35))))
        forms.append([(h.turned(a, b), v, r) for a, b, v, r in run])
        ribs.append([h.at(h.turned(a, b), v) for a, b, v, _r in run[5:20:3]])
    d = path([h.at(*q) for q in thin(outline(forms, 0), .02)], True)

    def fire(p):
        p.shape(d, tone, OUT, (-hh * .08, 0), LIT, lambda: [p.line(path(r), FINE * 1.2, mix(tone, (150, 156, 190), .45)) for r in ribs[:5]])
    st.part("quiff", "head", 55.4 if st.front else 56.0, fire)


def _tufts(st, h, tone, hat):
    from .tad import tufts

    tufts(st, h, tone, hat)


_TAILS = {"bun": _bun, "ponytail": _ponytail, "braid": _braid, "pompadour": _pompadour, "flame": _flame, "tufts": _tufts}


def _chops(p, st, h, tone, full):
    """Mutton chops: from the hair at the ear, wide down the cheek and along
    the jaw, and into the moustache. The chin is bare. The outer edge stands
    off the jaw in tufts."""
    dark = mix(tone, INK, .40)
    for s in (-1, 1):
        # The angles of this side that show. The far side ends at the edge of the picture.
        limit = 88.0 if s * st.view.yaw <= 0 or st.turn < .1 else 90.0 - st.view.yaw
        if limit < 14:
            continue
        def at(a, v, grow):
            x, y = h.ring(s * min(a, limit), v, grow)[:2]
            return h.at(x, y)
        inner = [(82, .40), (75, .43), (68, .52), (60, .61), (48, .680), (34, .715), (22, .735)]
        chin = [(19, .790), (24, .850), (31, .905)]
        jaw = [(37, .955), (47, .930), (57, .900), (66, .850), (74, .790), (80, .710), (83, .620), (84, .52)]
        bush = [1 + (.085 + (.050 if i % 2 else 0)) * full for i in range(len(jaw))]
        if st.turn > .9:
            # From the side the lower edge is the jaw of the profile, up to the ear.
            under, back, corner = h.profile()[-4:-1]
            out = lambda q, dx, dy: (q[0] + dx * h.hh * full, q[1] + dy * h.hh * full)
            points = [h.at(x * h.wide, y) for x, y in ((-.02, .40), (.055, .43), (.105, .52), (.150, .61), (.205, .680), (.265, .715), (.300, .745), (.262, .795), (.225, .85), (.195, .92))]
            low = [out(under, -.015, .045), out(back, .02, .075), out(back, -.075, .030), out(corner, .010, .055), out(corner, -.035, -.010)]
            points += [*low, h.at(-.100 * h.wide, .68), h.at(-.055 * h.wide, .60)]
        else:
            points = [at(a, v, 1.02) for a, v in inner + chin] + [at(a, v, g) for (a, v), g in zip(jaw, bush)]

        def locks():
            side = [(h.at(x * h.wide, y), h.at(u * h.wide, v)) for x, y, u, v in ((.03, .52, .00, .66), (.09, .62, .05, .78), (.02, .72, -.04, .82), (.17, .72, .13, .87))]
            round_ = [(at(a, v, 1.03), at(b, u, 1.04)) for a, v, b, u in ((74, .52, 72, .66), (64, .64, 62, .80), (50, .73, 50, .87), (36, .76, 36, .88)) if a < limit - 4]
            for (x0, y0), (x1, y1) in side if st.turn > .9 else round_:
                p.line(f"M {x0},{y0} Q {x0 - (x1 - x0) * .4},{(y0 + y1) / 2} {x1},{y1}", FINE, dark)
        p.shape(path(points, True), tone, OUT * .9, (-h.hh * .045, 0), LIT, locks)


def _beard_braids(p, st, h, tone, long):
    """Two short braids under the beard, each with a ring at its end."""
    hh, n = h.hh, 3
    for s in sorted((-1, 1), key=lambda s: s * -st.view.yaw):
        if st.turn > .9 and s * st.view.yaw > 0:
            continue
        x, y = h.at(h.turned(s * .15, .30), .96 + long * .36)
        fat = hh * .085
        for i in range(n):
            w, b, k = fat * (1.05 - .10 * i), y + i * hh * .11, 1 if i % 2 else -1
            p.shape(path([(x - w, b - w * .35 * k), (x, b - w * .95), (x + w, b + w * .35 * k), (x + w * .55, b + w * .75), (x, b + w * .95), (x - w * .60, b + w * .70)], True), tone, OUT * .8, (-w * .5, 0), LIT)
        p.shape(oval(x, y + n * hh * .11 - hh * .02, fat * .62, fat * .42), vivid(st.spec.outfit.accent_color), IN, 0, 0)


def _beard(st, h, kind, tone):
    hh, hair = h.hh, st.spec.hair
    full, side = hair.beard_width, st.turn > .9

    def draw_(p):
        if kind.jaw:
            # From the edge under the cheeks to the outline of the jaw.
            edge = ((0, .735), (24, .722), (50, .68), (72, .60), (86, .48))
            shell = Shell(h, edge, .06 * full)
            ends = max(shell.a0, -86.0), min(shell.a1, 86.0)
            top = [shell.at(a, shell.read(edge, a)) for a in (lerp(*ends, i / 16) for i in range(17))]
            grow = lambda v: 1 + .11 * full * max(.2, min(1.0, (v - .50) / .28)) + (kind.fan or 0) * max(0.0, (v - .72) / .28)
            down = lambda v: hair.beard_length * .45 * max(0.0, (v - .72) / .28) ** 1.4
            levels = [.62, .74, .84 + h.drop * .5, .93 + h.drop, .98 + h.drop]
            # Its back end is at the ear, which is inside the picture from the side.
            back = []
            for i, v in enumerate(levels):
                (x0, y0, _), x1 = h.rim(v, grow(v))[0], h.ring(-86, v, grow(v))[0]
                back.append((x0 if shell.a0 > -86 else max(x0, lerp(x1, x0, min(1, i / 2))), y0))
            low = [h.rim(v, grow(v))[1][:2] for v in levels] + [h.ring(0, h.low, grow(1))] + list(reversed(back))
            low = [(x, y + down(v)) for (x, y), v in zip(low, [*levels, h.low, *reversed(levels)])]
            p.shape(path([h.at(*q) for q in top]) + " L " + path([h.at(*q) for q in low])[2:] + " Z", tone, OUT * .9, (-hh * .08, 0), LIT)
        if kind.braids:
            _beard_braids(p, st, h, tone, hair.beard_length)
        if kind.cheeks:
            _chops(p, st, h, tone, full)
        if kind.chin:
            # On the chin, which is in front of the face from the side.
            x, half = h.turned(0, .335), lerp(.10, .075, h.t)
            p.shape(path([h.at(x + dx * half, y) for dx, y in ((-1, .885), (0, .868), (1, .885), (.62, 1.0), (.1, 1.085), (-.62, 1.0))], True), tone, IN, (-1.6, 0), LIT)
        if not kind.lip:
            return
        if side:
            # One half, from under the nose to the corner of the mouth.
            p.shape(path([h.at(.375 * h.wide, .690), h.at(.405 * h.wide, .735), h.at(.30 * h.wide, .765), h.at(.17 * h.wide, .785), h.at(.24 * h.wide, .715)], True), tone, IN, 0, LIT)
            return
        # A moustache of two halves that sweep out and down.
        m = h.on(0, .715, .02)
        for s in (-1, 1):
            end = h.on(s * 36, .765, .015)
            if abs(end[0] - m[0]) < hh * .05:
                continue
            p.shape(path([(m[0], m[1] - hh * .022), (lerp(m[0], end[0], .5), m[1] - hh * .030), end, (lerp(m[0], end[0], .5), m[1] + hh * .062), (m[0], m[1] + hh * .036)], True), tone, IN, 0, LIT)
    st.part("facial_hair", "head", 54.6, draw_)
    if kind.jaw and hair.beard_length > .3 and st.turn > .1 and any(q.name == "near_shoulder" for q in st.parts):
        # What hangs to the chest is over the cover of the shoulder.
        x, y = h.at(0, .90)
        st.part("beard_fall", "head", 54.6, lambda p: p.within(box(x - 2 * hh, y, x + 2 * hh, y + 3 * hh), lambda: draw_(p)))
        st.over["beard_fall"] = ("near_shoulder", .30)


def _glasses(st, w):
    if st.front:
        # On the nose: it is in front of the lenses, and the bridge is over it.
        st.part("glasses", "head", 54.9, lambda p: _lenses(p, st, st.head))
        st.part("glasses_bridge", "head", 55.6, lambda p: _bridge(p, st, st.head))


for _name in ("glasses", "round_glasses"):
    add("accessory", _name, _glasses)


#: The colour of a wire frame, and the line of ink on each side of it.
WIRE = (240, 190, 84)


def _rims(h):
    """(centre x, centre y, half width, half height) of each lens, back to
    front. A lens is lower than the eye: it hangs from the bridge."""
    from .head import _sockets
    r = h.hh * .126
    return sorted((x, y + h.hh * .010, r * lerp(.60, 1.0, h.seen(s * 25)), r) for s, x, y, _w, _t in _sockets(h))


def _wire(p, d, width=1.0, tone=WIRE):
    p.line(d, OUT * width)
    p.line(d, FINE * width, tone)


def _lenses(p, st, h, tone=WIRE, bold=1.0):
    rims = _rims(h)
    # The arm goes from the hinge to the top of the ear.
    ear = h.at(h.turned(-h.section(.455)[0], -.02), .455)
    x, y, rx, r = rims[0]
    p.line(f"M {x - rx * .96},{y - r * .30} L {ear[0] + (0 if st.turn > .1 else 2)},{ear[1]}", IN)
    for x, y, rx, r in rims:
        _wire(p, oval(x, y, rx, r), bold, tone)
        p.line(f"M {x - rx * .62},{y + r * .1} L {x - rx * .1},{y - r * .62}", FINE, (255, 255, 255), .75)


def _bridge(p, st, h, tone=WIRE, bold=1.0):
    """The wire over the nose, from lens to lens. From the side it goes from
    the lens to the line of the nose."""
    rims = _rims(h)
    x, y, rx, r = rims[0]
    at = y - r * .30
    if len(rims) == 1:
        v = (at - h.st.fig.crown) / h.hh
        front = h.at(h.edge(v)[1], v)[0] if st.turn > .9 else x + rx
        _wire(p, f"M {x + rx * .94},{at} L {max(front, x + rx + h.hh * .012)},{at - r * .10}", .8 * bold, tone)
        return
    x1, _, rx1, _ = rims[1]
    z, v, _w = h.ridge()[1]
    over = h.at(h.off(0, z), .465)[0]
    a, b = x + rx * .95, x1 - rx1 * .95
    over = max(over, (a + b) / 2)
    _wire(p, f"M {a},{at} Q {over},{at - r * .52} {b},{at}", .8 * bold, tone)


# Hats. A hat is drawn from its seat: ``u`` goes from -1 at the back end of the
# band to 1 at its front end, and ``v`` up from the band in head heights.

def on_band(h: Head, band):
    (x0, y0), (x1, y1) = band
    return lambda u, v: h.at(lerp(x0, x1, (u + 1) / 2), lerp(y0, y1, (u + 1) / 2) + v * h.HAT_TALL)


def bow(a, b, sag) -> str:
    """A line round the head from ``a`` to ``b``."""
    return f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2},{(a[1] + b[1]) / 2 + sag} {b[0]},{b[1]}"


@part("hat", "peaked_cap", band=(.235, .205))
def _peaked_cap(p, st, h, tone, accent):
    """An officer's cap: a crown that is too large, a band and a peak."""
    hh, dark, q = h.hh, mix(tone, INK, .50), on_band(h, seat(st, h, hat_of(st)))
    sag = hh * (.05 if st.front else .02)
    crown = [q(u, v) for u, v in ((-1.0, -.11), (-1.34, -.19), (-1.12, -.35), (-.40, -.43), (.44, -.455), (1.16, -.37), (1.40, -.20), (1.0, -.11))]
    p.shape(path(crown) + " Z", tone, OUT, (-hh * .11, 0), LIT, lambda: p.line(path([q(u, v) for u, v in ((-1.18, -.19), (0, -.25), (1.22, -.195))]), FINE, dark))
    a, b, c, d = q(-1, -.12), q(1, -.12), q(1, 0), q(-1, 0)
    p.shape(bow(a, b, sag * .8) + f" L {c[0]},{c[1]} Q {(c[0] + d[0]) / 2},{(c[1] + d[1]) / 2 + sag} {d[0]},{d[1]} Z", dark, IN, 0, 0)
    e, f = q(-1, -.028), q(1, -.028)
    if st.front:
        if st.turn < .1:
            peak = [q(u, v) for u, v in ((-.90, .0), (0, .035), (.90, .0), (.78, .095), (0, .135), (-.78, .095))]
        else:
            u0, reach = lerp(-.50, .20, h.t), lerp(1.30, 1.72, h.t)
            peak = [q(u, v) for u, v in ((u0, .02), (lerp(u0, 1, .6), .012), (1.02, -.025), (reach, .055), (reach - .16, .10), (lerp(u0, 1, .55), .095))]
        p.shape(path(peak, True), (46, 30, 44), OUT * .9, 0, (-1.0, 1.2))
        if st.turn < .9:
            x, y = lerp(q(0, 0)[0], q(1, 0)[0], h.t * 1.28), q(0, -.205)[1]
            p.shape(oval(x, y, hh * .062 * max(.6, st.view.c), hh * .068), accent, IN * .9, 0, 0)
    p.line(bow((e[0] + 1, e[1]), (f[0] - 1, f[1]), sag), IN, accent)


@part("hat", "toque", band=(.225, .195))
def _toque(p, st, h, tone, accent):
    """A cook's hat: a straight band, and a puff of linen that leans back."""
    hh, dark, q = h.hh, mix(tone, INK, .30), on_band(h, seat(st, h, hat_of(st)))
    lean = 0 if st.front and st.turn < .1 else -.10
    def u(x, v):
        return q(x + lean * -v / .4, v)
    puff = [u(x, v) for x, v in ((-.96, -.16), (-1.26, -.34), (-1.20, -.55), (-.78, -.64), (-.34, -.71), (.16, -.72),
                                 (.66, -.66), (1.10, -.56), (1.24, -.35), (.96, -.16))]
    def folds():
        for x, top in ((-.62, -.50), (-.12, -.56), (.40, -.52), (.80, -.42)):
            a, b = u(x * .92, -.17), u(x * 1.12, top)
            p.line(f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2 - hh * .02},{(a[1] + b[1]) / 2} {b[0]},{b[1]}", FINE * 1.2, dark)
    p.shape(path(puff) + " Z", tone, OUT, (-hh * .12, 0), LIT, folds)
    a, b, c, d = q(-1, -.17), q(1, -.17), q(1, 0), q(-1, 0)
    sag = hh * (.05 if st.front else .02)
    p.shape(bow(a, b, sag * .8) + f" L {c[0]},{c[1]} Q {(c[0] + d[0]) / 2},{(c[1] + d[1]) / 2 + sag} {d[0]},{d[1]} Z", tone, OUT * .9, 0, 0)
    e, f = q(-1, -.05), q(1, -.05)
    p.line(bow((e[0] + 1, e[1]), (f[0] - 1, f[1]), sag), hh * .055, accent)


@part("hat", "beret", band=(.275, .165))
def _beret(p, st, h, tone, accent):
    """Pulled over to one side, and larger than it needs to be."""
    hh, q, k = h.hh, on_band(h, seat(st, h, hat_of(st))), -1 if st.back and st.turn < .1 else 1
    soft = [(-1.0, .0), (-1.52, -.10), (-1.44, -.31), (-.60, -.445), (.36, -.43), (1.02, -.28), (1.10, -.09), (1.0, .0)]
    points = [q(u * k, v) for u, v in soft]
    p.shape(path(points) + " Z", tone, OUT, (-hh * .13, 0), LIT, lambda: p.line(path([q(u * k, v) for u, v in ((-1.26, -.14), (-1.0, -.24), (-.42, -.30))]), FINE, mix(tone, INK, .4)))
    line = bow(q(-1, 0), q(1, 0), hh * (.05 if st.front else .02))
    p.line(line, hh * .062 + RIM)
    p.line(line, hh * .062, mix(tone, INK, .42))
    x, y = q(-.12 * k, -.44)
    p.line(f"M {x},{y} q {-hh * .02},{-hh * .06} {hh * .03},{-hh * .09}", IN * 1.6)


@part("hat", "headscarf", hides_hair=True)
def _headscarf(p, st, h, tone, accent):
    """Tied behind, with the ends of the knot in the air."""
    hh = h.hh
    shell = Shell(h, ((0, .225), (22, .228), (45, .265), (68, .31), (88, .385), (112, .50), (145, .59), (180, .63)), .15)
    (top, low), = shell.edges()
    if st.turn > .1 or st.back:
        x, y = h.at(h.turned(0, -.52), .55)
        for dx, dy in ((-.20, .10), (-.13, .26)):
            p.shape(path([(x, y - hh * .03), (x + hh * dx * .6, y + hh * (dy * .3 - .05)), (x + hh * dx * 1.25, y + hh * dy), (x + hh * dx * .5, y + hh * (dy + .03)), (x + hh * .02, y + hh * .05)], True), tone, IN * 1.1, 0, 0)

    def dots():
        # On the cloth, so they turn with it.
        for i in range(24):
            a, v = i * 45 % 360 - 180 + 22 * (i // 8 % 2), (.06, .19, .34)[i // 8]
            see = math.cos(math.radians(a + h.yaw))
            if see > .25 and v < shell.read(shell.low, a) - .04:
                x, y = h.at(*shell.at(a, v))
                p.fill(oval(x, y, hh * .032 * lerp(.6, 1, see), hh * .032), mix(tone, (255, 250, 234), .72))
    p.shape(_closed(h, top, low), tone, OUT, (-hh * .12, 0), LIT, dots)
    line = [h.at(*q) for q in low]
    p.line(path(line), hh * .03 + RIM)
    p.line(path(line), hh * .03, mix(tone, INK, .22))
    if st.turn > .1 or st.back:
        x, y = h.at(h.turned(0, -.52), .55)
        p.shape(oval(x, y, hh * .06), tone, IN, 0, 0)


def _band(p, q, sag, high, colour, width, up=0.0):
    """The band of a hat: a strip round the head, ``high`` over its lower edge.
    A brim hides the lower part, so a band over one starts ``up`` from it."""
    a, b, c, d = q(-1, -high - up), q(1, -high - up), q(1, -up), q(-1, -up)
    p.shape(bow(a, b, sag * .8) + f" L {c[0]},{c[1]} Q {(c[0] + d[0]) / 2},{(c[1] + d[1]) / 2 + sag} {d[0]},{d[1]} Z", colour, width, 0, 0)


def _bill(p, st, h, q, tone, reach, thick):
    """The stiff peak of a cap, in front of its band."""
    if not st.front:
        return
    if st.turn < .1:
        peak = [q(u, v) for u, v in ((-.80, -.01), (0, .025), (.80, -.01), (.70, thick), (0, thick + .045), (-.70, thick))]
    else:
        u0, end = lerp(-.45, .25, h.t), lerp(1.22, reach, h.t)
        peak = [q(u, v) for u, v in ((u0, .015), (lerp(u0, 1, .6), .005), (1.02, -.035), (end, .015), (end - .10, thick * .75), (lerp(u0, 1, .55), thick))]
    p.shape(path(peak, True), tone, OUT * .9, 0, LIT)


@part("hat", "cap", band=(.300, .215))
def _cap(p, st, h, tone, accent):
    """A work cap: a round crown of panels, a button and a long peak."""
    hh, dark, q = h.hh, mix(tone, INK, .42), on_band(h, seat(st, h, hat_of(st)))
    crown = [q(u, v) for u, v in ((-1.0, .0), (-1.10, -.14), (-.86, -.28), (-.30, -.365), (.34, -.365), (.88, -.27), (1.06, -.12), (1.0, .0))]

    def panels():
        top = q(.02, -.365)
        for u in (-.55, .05, .62):
            x, y = q(u, -.02)
            p.line(f"M {x},{y} Q {lerp(x, top[0], .30)},{lerp(y, top[1], .65)} {top[0]},{top[1]}", FINE, dark)
    p.shape(path(crown) + " Z", tone, OUT, (-hh * .11, 0), LIT, panels)
    p.line(bow(q(-1, -.012), q(1, -.012), hh * (.05 if st.front else .02)), IN, dark)
    x, y = q(.02, -.375)
    p.shape(oval(x, y, hh * .042, hh * .026), dark, IN, 0, 0)
    _bill(p, st, h, q, mix(tone, INK, .22), 1.72, .075)


@part("hat", "helmet", band=(.285, .225))
def _helmet(p, st, h, tone, accent):
    """A hard hat: a smooth dome with a ridge over it, and a short brim."""
    hh, dark, q = h.hh, mix(tone, INK, .40), on_band(h, seat(st, h, hat_of(st)))
    dome = [q(u, v) for u, v in ((-1.04, .0), (-1.10, -.15), (-.86, -.31), (-.34, -.395), (.34, -.395), (.86, -.31), (1.10, -.15), (1.04, .0))]

    def ridges():
        for u in (-.42, .0, .42) if st.turn < .9 else (0,):
            a, b = q(u * 1.5, -.02), q(u * .7, -.40)
            p.line(f"M {a[0]},{a[1]} Q {a[0]},{lerp(a[1], b[1], .7)} {b[0]},{b[1]}", hh * .05 + RIM, dark, .8)
            p.line(f"M {a[0]},{a[1]} Q {a[0]},{lerp(a[1], b[1], .7)} {b[0]},{b[1]}", hh * .05, mix(tone, (255, 250, 234), .25))
    p.shape(path(dome) + " Z", tone, OUT, (-hh * .11, 0), LIT, ridges)
    line = bow(q(-1.10, 0), q(1.10, 0), hh * (.05 if st.front else .02))
    p.line(line, hh * .060 + RIM)
    p.line(line, hh * .060, tone)
    _bill(p, st, h, q, tone, 1.46, .060)


@part("hat", "flat_cap", band=(.270, .200))
def _flat_cap(p, st, h, tone, accent):
    """Tweed: low, full at the back and pulled down over its short peak."""
    hh, dark, q = h.hh, mix(tone, INK, .42), on_band(h, seat(st, h, hat_of(st)))
    if st.turn < .1:
        crown = ((-1.0, .02), (-1.22, -.10), (-1.02, -.24), (-.45, -.31), (.45, -.31), (1.02, -.24), (1.22, -.10), (1.0, .02))
    else:
        crown = ((-1.0, .02), (-1.26, -.12), (-1.06, -.27), (-.45, -.335), (.30, -.29), (1.02, -.17), (lerp(1.14, 1.34, h.t), -.03), (1.0, .02))
    _bill(p, st, h, q, dark, 1.52, .062)

    def weave():
        for u, v in ((-.62, -.29), (.02, -.31), (.60, -.235)):
            a, b = q(u, v), q(u * 1.12 + .04, -.02)
            p.line(f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2 + hh * .02},{(a[1] + b[1]) / 2} {b[0]},{b[1]}", FINE, dark, .8)
    p.shape(path([q(*c) for c in crown]) + " Z", tone, OUT, (-hh * .11, 0), LIT, weave)


@part("hat", "beanie", band=(.265, .215))
def _beanie(p, st, h, tone, accent):
    """Knitted: a rolled edge with ribs, and a crown with some slack."""
    hh, dark, q = h.hh, mix(tone, INK, .42), on_band(h, seat(st, h, hat_of(st)))
    sag = hh * (.05 if st.front else .02)
    crown = [q(u, v) for u, v in ((-1.0, -.08), (-1.10, -.20), (-.80, -.33), (-.22, -.40), (.40, -.38), (.92, -.27), (1.04, -.16), (1.0, -.08))]
    p.shape(path(crown) + " Z", tone, OUT, (-hh * .11, 0), LIT)
    _band(p, q, sag, .115, tone, OUT * .9)
    for u in (-.72, -.42, -.10, .22, .52, .80):
        a, b = q(u, -.095), q(u, -.012)
        drop = sag * (1 - u * u) * .5
        p.line(f"M {a[0]},{a[1] + drop} L {b[0]},{b[1] + drop}", FINE, dark)


@part("hat", "brimmed", band=(.245, .205))
def _brimmed(p, st, h, tone, accent):
    """A felt or straw hat: a pinched crown, a band and a wide brim."""
    hh, dark, q = h.hh, mix(tone, INK, .42), on_band(h, seat(st, h, hat_of(st)))
    sag = hh * (.045 if st.front else .02)
    crown = [q(u, v) for u, v in ((-.96, -.02), (-.94, -.20), (-.72, -.345), (-.22, -.375), (.10, -.34), (.46, -.375), (.84, -.31), (.98, -.17), (.96, -.02))]
    p.shape(path(crown) + " Z", tone, OUT, (-hh * .11, 0), LIT)
    _band(p, q, sag, .095, accent, IN, .055)
    wide = lerp(1.62, 1.72, st.turn)
    brim = [q(u, v) for u, v in ((-wide, -.035), (-1.0, -.045), (0, -.01), (1.0, -.045), (wide, -.030), (wide - .08, .035), (.90, .075), (0, .098), (-.90, .075), (-wide + .08, .035))]
    p.shape(path(brim, True), tone, OUT, 0, LIT)
    a, b = q(-wide + .30, .022), q(wide - .30, .022)
    p.line(bow(a, b, hh * .055), FINE, dark, .8)


@part("hat", "campaign", band=(.250, .205))
def _campaign(p, st, h, tone, accent):
    """A ranger's hat: a tall crown pinched to a point, a cord with two acorns
    and a wide flat brim."""
    hh, dark, q = h.hh, mix(tone, INK, .42), on_band(h, seat(st, h, hat_of(st)))
    sag = hh * (.045 if st.front else .02)
    crown = [q(u, v) for u, v in ((-.96, -.02), (-.98, -.20), (-.74, -.38), (-.24, -.475), (.18, -.475), (.68, -.38), (.96, -.20), (.96, -.02))]

    def pinches():
        for u in (-.44, .40) if st.turn < .9 else (.30,):
            a, b, c = q(u * 1.35, -.17), q(u, -.30), q(u * .30, -.43)
            p.shape(f"M {a[0]},{a[1]} Q {b[0]},{b[1]} {c[0]},{c[1]} Q {b[0] + hh * .05},{b[1] + hh * .02} {a[0]},{a[1]} Z", mix(tone, INK, .22), FINE, 0, 0)
    p.shape(path(crown) + " Z", tone, OUT, (-hh * .11, 0), LIT, pinches)
    _band(p, q, sag, .075, dark, IN, .055)
    wide = lerp(1.74, 1.86, st.turn)
    brim = [q(u, v) for u, v in ((-wide, -.012), (-1.0, -.035), (0, -.012), (1.0, -.035), (wide, -.012), (wide - .04, .034), (.90, .062), (0, .078), (-.90, .062), (-wide + .04, .034))]
    p.shape(path(brim, True), tone, OUT, 0, LIT)
    if st.front:
        for i, u in enumerate((.10, .30)):
            x, y = q(u + .30 * h.t, .030)
            p.shape(oval(x, y + hh * .008 * i, hh * .024, hh * .034), accent, FINE, 0, 0)


@part("hat", "bowler", band=(.250, .200))
def _bowler(p, st, h, tone, accent):
    """A round hard crown, a ribbon and a short brim that curls up."""
    hh, q = h.hh, on_band(h, seat(st, h, hat_of(st)))
    sag = hh * (.045 if st.front else .02)
    crown = [q(u, v) for u, v in ((-1.0, -.02), (-1.08, -.18), (-.86, -.34), (-.32, -.425), (.32, -.425), (.86, -.34), (1.08, -.18), (1.0, -.02))]
    p.shape(path(crown) + " Z", tone, OUT, (-hh * .12, 0), LIT)
    _band(p, q, sag, .085, mix(tone, INK, .45), IN, .045)
    brim = [q(u, v) for u, v in ((-1.46, -.085), (-1.05, -.022), (0, .0), (1.05, -.022), (1.46, -.085), (1.44, -.015), (.92, .058), (0, .078), (-.92, .058), (-1.44, -.015))]
    p.shape(path(brim, True), tone, OUT, 0, LIT)


@part("hat", "top_hat", band=(.245, .200))
def _top_hat(p, st, h, tone, accent):
    """A tall silk crown that is wider at the top, a band and a curled brim."""
    hh, q = h.hh, on_band(h, seat(st, h, hat_of(st)))
    sag = hh * (.045 if st.front else .02)
    a, b, c, d = q(-1.06, -.64), q(1.06, -.64), q(.94, -.02), q(-.94, -.02)
    m, n = q(.86, -.34), q(-.86, -.34)
    crown = f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2},{(a[1] + b[1]) / 2 - hh * .05} {b[0]},{b[1]} Q {m[0]},{m[1]} {c[0]},{c[1]} L {d[0]},{d[1]} Q {n[0]},{n[1]} {a[0]},{a[1]} Z"

    def shine():
        x, y = q(.50, -.55)
        z = q(.46, -.20)
        p.line(f"M {x},{y} Q {x - hh * .05},{(y + z[1]) / 2} {z[0]},{z[1]}", IN * 1.6, mix(tone, (255, 255, 255), .45))
    p.shape(crown, tone, OUT, (-hh * .11, 0), LIT, shine)
    _band(p, q, sag, .115, accent, IN, .045)
    brim = [q(u, v) for u, v in ((-1.52, -.075), (-1.05, -.022), (0, .0), (1.05, -.022), (1.52, -.075), (1.50, -.005), (.92, .060), (0, .080), (-.92, .060), (-1.50, -.005))]
    p.shape(path(brim, True), tone, OUT, 0, LIT)


@part("hat", "garrison_cap", band=(.255, .195))
def _garrison_cap(p, st, h, tone, accent):
    """A folded cap of cloth, with a point at each end and a piped flap."""
    hh, dark, q = h.hh, mix(tone, INK, .40), on_band(h, seat(st, h, hat_of(st)))
    sag = hh * (.045 if st.front else .02)
    if st.turn < .1:
        crown = ((-1.0, .02), (-.98, -.14), (-.52, -.30), (0, -.385), (.52, -.30), (.98, -.14), (1.0, .02))
        flap = ((-1.02, .02), (-1.0, -.12), (0, -.20), (1.0, -.12), (1.02, .02))
    else:
        crown = ((-1.0, .02), (-1.14, -.20), (-.70, -.31), (.10, -.345), (.86, -.33), (1.10, -.14), (1.0, .02))
        flap = ((-1.02, .02), (-1.12, -.13), (.20, -.20), (1.12, -.165), (1.02, .02))
    p.shape("M " + " L ".join(f"{x},{y}" for x, y in (q(*c) for c in crown)) + " Z", tone, OUT, (-hh * .10, 0), LIT)
    pts = [q(*c) for c in flap]
    p.shape("M " + " L ".join(f"{x},{y}" for x, y in pts) + f" Q {(pts[0][0] + pts[-1][0]) / 2},{(pts[0][1] + pts[-1][1]) / 2 + sag * 1.4} {pts[0][0]},{pts[0][1]} Z", mix(tone, INK, .14), OUT * .85, 0, LIT)
    p.line("M " + " L ".join(f"{x},{y + hh * .028}" for x, y in pts[1:-1]), IN * 1.3, accent)
    if st.front:
        x, y = q(lerp(0, .62, h.t), -.055)
        p.shape(oval(x, y + sag * .5, hh * .038), accent, FINE * 1.2, 0, 0)


@part("hat", "sallet", band=(.300, .245))
def _sallet(p, st, h, tone, accent):
    """An open steel helmet: a ridge, a rolled edge with rivets and a tail over the nape."""
    hh, dark, q = h.hh, mix(tone, INK, .42), on_band(h, seat(st, h, hat_of(st)))
    if st.turn > .1 and st.front:
        # The tail stands off behind the neck.
        tail = [q(u, v) for u, v in ((-.70, -.05), (-1.04, -.02), (-1.42, .20), (-1.30, .245), (-.80, .15))]
        p.shape(path(tail, True), tone, OUT * .9, 0, LIT)
    dome = [q(u, v) for u, v in ((-1.0, .0), (-1.12, -.15), (-.86, -.31), (-.28, -.405), (.34, -.40), (.90, -.29), (1.10, -.13), (1.0, .0))]

    def ridge():
        a, b = (q(-1.0, -.17), q(1.0, -.15)) if st.turn > .9 else (q(lerp(0, .5, h.t * 1.4), -.40), q(lerp(0, .62, h.t * 1.4), -.03))
        lift = -hh * .22 if st.turn > .9 else 0
        p.line(f"M {a[0]},{a[1]} Q {(a[0] + b[0]) / 2 + (0 if lift else hh * .05)},{(a[1] + b[1]) / 2 + lift} {b[0]},{b[1]}", IN, dark)
        x, y = q(.42, -.27)
        p.line(f"M {x},{y} q {hh * .09},{hh * .03} {hh * .12},{hh * .11}", IN * 1.5, (255, 255, 255), .8)
    p.shape(path(dome) + " Z", tone, OUT, (-hh * .13, 0), LIT, ridge)
    sag = hh * (.05 if st.front else .02)
    _band(p, q, sag, .075, mix(tone, (255, 255, 255), .18), OUT * .85)
    for u in (-.66, -.22, .22, .66):
        x, y = q(u, -.036)
        p.fill(oval(x, y + sag * (1 - u * u) * .5, hh * .014, hh * .014), dark)


def _pointed(p, st, h, tone, accent):
    """A wizard's hat: a tall cone whose tip has given up, a band and a wide
    brim that is not level."""
    tone, accent = (72, 78, 176), (232, 188, 74)
    hh, dark, q = h.hh, mix(tone, INK, .42), on_band(h, seat(st, h, hat_of(st)))
    sag, k = hh * (.045 if st.front else .02), -1 if st.back and st.turn < .1 else 1
    cone = [q(u * k, v) for u, v in ((-.96, -.02), (-.80, -.24), (-.56, -.50), (-.42, -.74), (-.62, -.92), (-1.06, -.98), (-.66, -1.08), (-.12, -.98), (.20, -.72), (.62, -.32), (.96, -.02))]

    def folds():
        for a, b, c in (((-.46, -.62), (-.20, -.58), (.10, -.64)), ((-.66, -.38), (-.40, -.34), (-.10, -.36))):
            a, b, c = q(a[0] * k, a[1]), q(b[0] * k, b[1]), q(c[0] * k, c[1])
            p.line(f"M {a[0]},{a[1]} Q {b[0]},{b[1]} {c[0]},{c[1]}", FINE * 1.1, dark)
    p.shape(path(cone, True), tone, OUT, (-hh * .11, 0), LIT, folds)
    _band(p, q, sag, .095, accent, IN, .065)
    wide = lerp(1.72, 1.84, st.turn)
    brim = [q(u, v) for u, v in ((-wide, .010), (-1.0, -.045), (0, -.010), (1.0, -.045), (wide, -.050), (wide - .08, .020), (.90, .078), (0, .102), (-.90, .085), (-wide + .06, .078))]
    p.shape(path(brim, True), tone, OUT, 0, LIT)


@part("hat", "kettle_helm", band=(.255, .210))
def _kettle_helm(p, st, h, tone, accent):
    """An iron hat: a round skull with a ridge, and a brim that slopes down
    all round with rivets on it."""
    hh, dark, q = h.hh, mix(tone, INK, .42), on_band(h, seat(st, h, hat_of(st)))
    dome = [q(u, v) for u, v in ((-1.0, -.02), (-1.06, -.17), (-.84, -.32), (-.32, -.405), (.32, -.405), (.84, -.32), (1.06, -.17), (1.0, -.02))]

    def ridge():
        a, b = q(lerp(0, .5, h.t), -.41), q(lerp(0, .70, h.t), -.04)
        p.line(f"M {a[0]},{a[1]} Q {b[0]},{lerp(a[1], b[1], .4)} {b[0]},{b[1]}", IN, dark)
        x, y = q(-.44, -.30)
        p.line(f"M {x},{y} q {-hh * .08},{hh * .04} {-hh * .10},{hh * .12}", IN * 1.4, (255, 255, 255), .75)
    p.shape(path(dome) + " Z", tone, OUT, (-hh * .12, 0), LIT, ridge)
    brim = [q(u, v) for u, v in ((-1.02, -.06), (0, -.03), (1.02, -.06), (1.56, .065), (1.50, .105), (.90, .098), (0, .115), (-.90, .098), (-1.50, .105), (-1.56, .065))]
    p.shape(path(brim, True), tone, OUT, 0, LIT)
    for u in (-1.10, -.60, 0, .60, 1.10):
        x, y = q(u, .045 + .010 * (1 - abs(u)))
        p.fill(oval(x, y, hh * .015, hh * .013), dark)


def _gnome_cap(p, st, h, tone, accent):
    """A tall cap of felt whose tip falls back, with a rolled edge."""
    hh, dark, q, k = h.hh, mix(tone, INK, .42), on_band(h, seat(st, h, hat_of(st))), -1 if st.back and st.turn < .1 else 1
    cone = [q(u * k, v) for u, v in ((-1.0, -.02), (-.98, -.24), (-.78, -.50), (-.62, -.72), (-.90, -.86), (-1.46, -.80), (-1.02, -1.00), (-.42, -1.02), (.06, -.84), (.56, -.44), (.98, -.18), (1.0, -.02))]

    def folds():
        for a, b, c in (((-.66, -.66), (-.36, -.60), (-.02, -.70)), ((-.84, -.36), (-.50, -.30), (-.14, -.38))):
            a, b, c = q(a[0] * k, a[1]), q(b[0] * k, b[1]), q(c[0] * k, c[1])
            p.line(f"M {a[0]},{a[1]} Q {b[0]},{b[1]} {c[0]},{c[1]}", FINE * 1.1, dark)
    p.shape(path(cone, True), tone, OUT, (-hh * .11, 0), LIT, folds)
    _band(p, q, hh * (.045 if st.front else .02), .115, mix(tone, INK, .16), OUT * .85)


add("hat", "hard_hat", _helmet, band=(.285, .225))


#: Hats that a target adds as gear, by the name of the gear's function.
HATS_OF_GEAR = {"wizard_hat": Piece("hat", "pointed", _pointed, dict(band=(.255, .215))),
                "gnome_cap": Piece("hat", "gnome_cap", _gnome_cap, dict(band=(.265, .210)))}

__all__ = ["HATS_OF_GEAR", "bow", "draw", "hat_of", "on_band", "seat"]
